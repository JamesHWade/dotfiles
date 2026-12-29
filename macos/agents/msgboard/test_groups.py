"""Offline checks. T3 and msgboard need not be installed."""

import json
import os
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
            "--allow-help",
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

    def grant(self):
        with self.db:
            groups.manage(
                self.db, args("grant", "units", "parser", "user-turn"), self.url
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

    def test_help_is_opt_in(self):
        self.request.allow_help = False
        self.create()
        with self.assertRaises(groups.GroupError):
            self.grant()
        with self.assertRaises(groups.GroupError):
            groups.target(self.db, self.member(), "viewer", self.url)

    def test_revocation_clears_existing_grants(self):
        self.create()
        self.grant()
        for state in ("off", "on"):
            with self.db:
                groups.manage(self.db, args("help", "units", state), self.url)
            with self.assertRaises(groups.GroupError):
                groups.target(self.db, self.member(), "viewer", self.url)

    def test_sidebar_group_cannot_be_split(self):
        self.inspect.side_effect = lambda tid: {**thread(tid), "group": {"id": "same"}}
        self.create()
        self.request.name = "different"
        self.request.member = [["parser", "p-c", "c"], ["viewer", "p-d", "d"]]
        with self.assertRaises(groups.GroupError):
            self.create()
        self.operator.create_channel.assert_called_once()

    def test_only_user_launched_runs_can_wake_other_members(self):
        self.create()
        member = self.member()
        with self.assertRaises(groups.GroupError):
            groups.target(self.db, member, "viewer", self.url)
        self.grant()
        self.assertEqual(groups.target(self.db, member, "viewer", self.url), "b")
        for name in ("parser", "stranger"):
            with self.assertRaises(groups.GroupError):
                groups.target(self.db, member, name, self.url)
        self.inspect.side_effect = lambda tid: {
            **thread(tid),
            "activeRunId": "peer-turn",
        }
        with self.assertRaises(groups.GroupError):
            groups.target(self.db, member, "viewer", self.url)

    def test_changed_or_unavailable_destination(self):
        self.create()
        self.grant()
        for change in (
            {"providerInstanceId": "different"},
            {"worktreePath": None},
            {"projectId": "other"},
            {"snoozed": True},
            {"pendingRequestCount": 1},
            {"archived": True},
            {"movedTo": {"threadId": "elsewhere"}},
            {"settled": True},
        ):
            with self.subTest(change=change):
                self.inspect.side_effect = [thread("a"), {**thread("b"), **change}]
                with self.assertRaises(groups.GroupError):
                    groups.target(self.db, self.member(), "viewer", self.url)

    def test_notice_is_a_pointer_claimed_once(self):
        self.create()
        member = self.member()
        message = {"id": 42, "seq": 3, "body": "ignored payload"}
        with self.db:
            notice = groups.notice(self.db, member, "b", "units", message)
        send = notice["t3_thread_send"]
        self.assertEqual(send["threadId"], "b")
        self.assertEqual(send["mode"], "queue")
        self.assertIn("--after 2 --limit 1", send["message"])
        self.assertNotIn("ignored payload", json.dumps(send))
        reopened = groups.registry(self.root)
        self.addCleanup(reopened.close)
        self.assertEqual(
            groups.notice(reopened, member, "b", "units", message), {"duplicate": True}
        )
