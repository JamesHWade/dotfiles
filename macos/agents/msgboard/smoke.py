"""Disposable integration smoke test. Never touches the persistent board."""

import contextlib
import io
import json
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

from client import main


def invoke(args, root, url):
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        if main(args, root=root, url=url) != 0:
            raise AssertionError(f"Failed {args[0]}")
    return json.loads(stdout.getvalue())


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
                print(
                    "PASS: readiness, distinct guests, read, search, post, idempotency, reply, cursor, metadata, token modes"
                )
            finally:
                server.terminate()
                server.wait(timeout=10)


if __name__ == "__main__":
    smoke()
