"""Offline checks. T3 and msgboard need not be installed."""

import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import groups
from client import parser


def args(*words):
    return parser().parse_args(["group", *words])


def thread(tid):
    return {
        "threadId": tid,
        "projectId": "p-" + tid,
        "providerInstanceId": "test",
        "worktreePath": "/fixture/" + tid,
        "activeRunId": "user-turn",
        "status": "running",
    }


class GroupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = groups.registry(self.root)
        self.addCleanup(self.db.close)
        inspector = patch("groups.inspect_thread", side_effect=thread)
        self.inspect = inspector.start()
        self.addCleanup(inspector.stop)
        self.operator = Mock()
        self.operator.create_channel.return_value = {
            "name": "private-fixture",
            "id": 3,
            "kind": "private",
            "archived": False,
        }
        self.url = "http://127.0.0.1:1234"
        self.request = args(
            "create",
            "units",
            "--environment",
            "env",
            "--dedicated",
            "--member",
            "parser",
            "p-a",
            "a",
            "--member",
            "viewer",
            "p-b",
            "b",
        )

    def create(self):
        with self.db:
            groups.create(
                self.db,
                self.request,
                self.url,
                self.operator,
                lambda _op, alias, _cid: alias + "-123456789abc",
            )

    def member(self, tid="a"):
        with patch.dict(os.environ, T3CODE_THREAD_ID=tid):
            return groups.membership(self.db)

    def test_resume_and_scope(self):
        self.create()
        with groups.registry(self.root) as reopened:
            saved = groups.manage(reopened, args("show", "units"), self.url)
        reopened.close()
        self.assertEqual(saved["members"]["parser"]["thread"], "a")
        self.assertEqual(saved["members"]["viewer"]["worktree"], "/fixture/b")
        context = groups.context(self.db, self.member(), self.url)
        self.assertEqual(context["channel"], saved["channel"])
        self.assertEqual(context["peers"], ["viewer"])
        self.assertNotIn("worktree", json.dumps(context))
        for member, url in [
            (self.member("outsider"), self.url),
            (self.member(), "other"),
        ]:
            with self.assertRaises(groups.GroupError):
                groups.context(self.db, member, url)
        with self.assertRaises(groups.GroupError):
            self.create()
        self.request.name = "second"
        with self.assertRaises(groups.GroupError):
            self.create()
        self.operator.create_channel.assert_called_once()

    def test_invalid_members_never_create_a_channel(self):
        for member in (
            ["parser", "p-b", "b"],
            ["viewer", "p-a", "a"],
            ["viewer", "p-x", "b"],
        ):
            self.request.member[1] = member
            with self.assertRaises(groups.GroupError):
                self.create()
        self.operator.create_channel.assert_not_called()

    def test_members_can_wake_each_other_by_default(self):
        self.create()
        for tid, peer, thread_id in (("a", "viewer", "b"), ("b", "parser", "a")):
            self.assertEqual(
                groups.target(self.db, self.member(tid), peer, self.url), thread_id
            )
        for name in ("parser", "stranger"):
            with self.assertRaises(groups.GroupError):
                groups.target(self.db, self.member(), name, self.url)

    def test_user_can_turn_wakes_off_and_on(self):
        self.request = args(
            *("create", "units", "--environment", "env", "--no-allow-help"),
            *("--dedicated", "--member", "parser", "p-a", "a"),
            *("--member", "viewer", "p-b", "b"),
        )
        self.create()
        with self.assertRaises(groups.GroupError):
            groups.target(self.db, self.member(), "viewer", self.url)
        with self.db:
            groups.manage(self.db, args("help", "units", "on"), self.url)
        groups.target(self.db, self.member(), "viewer", self.url)
        with self.db:
            groups.manage(self.db, args("help", "units", "off"), self.url)
        with self.assertRaises(groups.GroupError):
            groups.target(self.db, self.member(), "viewer", self.url)

    def test_one_sidebar_group_can_hold_several_collaborations(self):
        self.inspect.side_effect = lambda tid: {**thread(tid), "group": {"id": "same"}}
        self.create()
        self.request.name = "different"
        self.request.member = [["parser", "p-c", "c"], ["viewer", "p-d", "d"]]
        self.create()
        self.assertEqual(
            groups.manage(self.db, args("list"), self.url)["groups"],
            ["different", "units"],
        )

    def test_registry_from_before_wakes_were_the_default_still_works(self):
        old = self.root / "old"
        old.mkdir()
        db = sqlite3.connect(old / "groups.sqlite")
        db.execute(
            "CREATE TABLE groups (name TEXT PRIMARY KEY, environment TEXT, url TEXT, "
            "channel TEXT, channel_id INTEGER, kind TEXT, allow_help INTEGER, "
            "sidebar_id TEXT UNIQUE)"
        )
        db.commit()
        db.close()
        self.db = groups.registry(old)
        self.addCleanup(self.db.close)
        self.create()
        self.request.name = "different"
        self.request.member = [["parser", "p-c", "c"], ["viewer", "p-d", "d"]]
        self.create()

    def test_wakes_reach_any_thread_t3_can_queue_for(self):
        self.create()
        for change in (
            {"status": "waiting"},
            {"pendingRequestCount": 1},
            {"settled": True},
            {"snoozed": True},
            {"providerInstanceId": "different"},
            {"worktreePath": None},
        ):
            with self.subTest(change=change):
                self.inspect.side_effect = lambda tid, c=change: {**thread(tid), **c}
                self.assertEqual(
                    groups.target(self.db, self.member(), "viewer", self.url), "b"
                )
        for change in (
            {"projectId": "other"},
            {"archived": True},
            {"readOnly": True},
            {"movedTo": {"threadId": "elsewhere"}},
        ):
            with self.subTest(change=change):
                self.inspect.side_effect = lambda tid, c=change: {**thread(tid), **c}
                with self.assertRaises(groups.GroupError):
                    groups.target(self.db, self.member(), "viewer", self.url)

    def test_the_callers_own_state_never_blocks_a_wake(self):
        self.create()
        self.inspect.reset_mock()
        groups.target(self.db, self.member(), "viewer", self.url)
        self.inspect.assert_called_once_with("b")

    def test_resume_reports_a_changed_workspace(self):
        self.create()
        self.inspect.side_effect = lambda tid: {**thread(tid), "worktreePath": None}
        with self.assertRaises(groups.GroupError):
            groups.manage(self.db, args("show", "units"), self.url)

    def test_notice_points_to_the_post_and_the_way_to_answer(self):
        self.create()
        message = {"id": 42, "seq": 3, "body": "ignored payload"}
        send = groups.notice(self.member(), "b", message)["t3_thread_send"]
        self.assertEqual(send["threadId"], "b")
        self.assertEqual(send["mode"], "queue")
        self.assertIn("--after 2 --limit 1", send["message"])
        self.assertIn('ask parser "answer" --reply 42', send["message"])
        self.assertNotIn("ignored payload", json.dumps(send))
        # T3 ignores a repeat of the same request ID.
        self.assertEqual(
            groups.notice(self.member(), "b", message)["t3_thread_send"], send
        )

    def test_repeating_an_ask_reuses_its_key(self):
        def key(*words):
            request = parser().parse_args(["ask", *words])
            return groups.request_key(request.peer, request)

        self.assertEqual(key("viewer", "0 C?"), key("viewer", "0 C?"))
        self.assertNotEqual(key("viewer", "0 C?"), key("viewer", "1 C?"))
        self.assertNotEqual(key("viewer", "0 C?"), key("parser", "0 C?"))
        self.assertNotEqual(key("viewer", "Yes"), key("viewer", "Yes", "--reply", "7"))
        self.assertEqual(key("viewer", "0 C?", "--key", "zero"), "zero")
