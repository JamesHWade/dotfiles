"""Disposable integration smoke test. Never touches the persistent board."""

import contextlib
import io
import json
import os
import socket
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from client import main


def invoke(args, root, url):
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        if main(args, root=root, url=url) != 0:
            raise AssertionError(f"Failed {args[0]}")
    return json.loads(stdout.getvalue())


def collaboration(root, url):
    """Exercise real channel permissions. Only T3 metadata is synthetic."""

    def run(*args):
        return invoke(list(args), root, url)

    def refused(*args):
        with (
            contextlib.redirect_stderr(io.StringIO()),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            assert main(list(args), root=root, url=url) == 1

    def thread(tid):
        return {
            "threadId": tid,
            "projectId": tid,
            "worktreePath": "/" + tid,
            "activeRunId": "first",
            "providerInstanceId": "test",
            "status": "running",
        }

    with patch("groups.inspect_thread", side_effect=thread):

        def create(name, a, b, *flags):
            return run(
                "group",
                "create",
                name,
                "--environment",
                "local",
                *flags,
                "--member",
                "parser",
                a,
                a,
                "--member",
                "viewer",
                b,
                b,
            )

        private = create("units", "a", "b", "--dedicated", "--allow-help")
        assert create("open", "c", "d")["channel"] == "general"
        assert create("other", "e", "f")["channel"] == "general"
        assert create("named", "g", "h", "--channel", "random")["channel"] == "random"
        assert run("group", "show", "units") == private
        refused("read", private["members"]["parser"]["handle"])
        refused("read", "here")
        run("group", "grant", "units", "parser", "first")
        with patch.dict(os.environ, T3CODE_THREAD_ID="a"):
            refused("new", "wrong-guest")
            refused("group", "grant", "units", "parser", "other-turn")
            refused("post", "here", "wrong channel", "--channel", "absent")
            channels = run("channels", "here")["channels"]
            assert channels[private["channel"]] == "private"
            assert channels["general"] == "public"
            assert not run("read", "here")["messages"]
            run("post", "here", "synthetic common note", "--channel", "general")
            assert not run("read", "here")["messages"]
            assert run("context")["channel"] == private["channel"]
            question = ["ask", "viewer", "synthetic question", "--key", "once"]
            first = run(*question)
            assert first["t3_thread_send"]["threadId"] == "b"
            assert run(*question)["duplicate"]
        with patch.dict(os.environ, T3CODE_THREAD_ID="b"):
            refused("ask", "parser", "chained wake", "--key", "chain")
            result = run("read", "here")
            assert [m["id"] for m in result["messages"]] == [first["message_id"]]
            reply = run(
                "post",
                "here",
                "@parser synthetic answer",
                "--reply",
                str(first["message_id"]),
            )
            assert "t3_thread_send" not in reply
        with patch.dict(os.environ, T3CODE_THREAD_ID="c"):
            assert private["channel"] not in run("channels", "here")["channels"]
            refused("read", "here", "--channel", private["channel"])
            assert run("search", "here", "common")["messages"]
            assert not run("search", "here", "question")["messages"]
        assert "synthetic question" not in (root / "events.jsonl").read_text()


def smoke():
    with tempfile.TemporaryDirectory(prefix="agent-msgboard-smoke-") as tmp:
        root = Path(tmp)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        exe = str(Path(sys.executable).with_name("msgboard"))
        subprocess.run(
            [exe, "init", "--data-dir", str(root / "data")],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        with (root / "server.log").open("w") as log:
            server = subprocess.Popen(
                [
                    exe,
                    "serve",
                    "--data-dir",
                    str(root / "data"),
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(port),
                ],
                stdout=log,
                stderr=log,
            )
            try:
                assert invoke(["status"], root, url)["status"] == "ready"
                a = invoke(["new", "smoke-a"], root, url)["handle"]
                b = invoke(["new", "smoke-b"], root, url)["handle"]
                assert a != b
                assert invoke(["read", a], root, url)["messages"] == []
                posted = invoke(
                    ["post", a, "synthetic fixture alpha", "--key", "smoke-1"],
                    root,
                    url,
                )
                invoke(
                    ["post", a, "synthetic fixture alpha", "--key", "smoke-1"],
                    root,
                    url,
                )
                results = invoke(["read", b], root, url)
                assert len(results["messages"]) == 1
                first = results["messages"][0]["id"]
                assert results["messages"][0]["body"] == "synthetic fixture alpha"
                assert invoke(["search", b, "alpha"], root, url)["messages"]
                invoke(
                    ["post", b, "synthetic reply beta", "--reply", str(first)],
                    root,
                    url,
                )
                next_page = invoke(
                    ["read", a, "--after", str(results["next_cursor"])], root, url
                )
                assert len(next_page["messages"]) == 1
                assert next_page["messages"][0]["reply_to"] == first
                events = [
                    json.loads(line)
                    for line in (root / "events.jsonl").read_text().splitlines()
                ]
                assert any(
                    e["operation"] == "read" and e.get("message_ids") == [first]
                    for e in events
                )
                assert any(
                    e["operation"] == "post" and e.get("message_id") == first
                    for e in events
                ), posted
                assert "synthetic fixture" not in (root / "events.jsonl").read_text()
                assert all(
                    (root / "identities" / (x + ".token")).stat().st_mode & 0o077 == 0
                    for x in (a, b)
                )
                collaboration(root, url)
                print(
                    "PASS: shared public channels, dedicated channel, resume, targeted help, duplicate suppression"
                )
                print(
                    "PASS: readiness, distinct guests, read, search, post, idempotency, reply, cursor, metadata, token modes"
                )
            finally:
                server.terminate()
                server.wait(timeout=10)


if __name__ == "__main__":
    smoke()
