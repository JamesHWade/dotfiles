"""Optional local msgboard client for independent agent sessions.

Use the isolated interpreter installed by setup.sh; do not print credentials.
"""

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import uuid
from pathlib import Path

ROOT = Path.home() / ".local/share/agent-msgboard"
URL = "http://127.0.0.1:8767"
HANDLE = re.compile(r"[a-z0-9][a-z0-9-]{0,47}-[0-9a-f]{12}\Z")


def new_handle(label):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]{0,35}", label):
        raise ValueError("Use a short non-sensitive label: letters, digits, dashes.")
    return f"{label.lower()}-{uuid.uuid4().hex[:12]}"


def token_path(root, handle):
    if not HANDLE.fullmatch(handle):
        raise ValueError("Use the session handle returned by 'agent-board new'.")
    return root / "identities" / (handle + ".token")


def record(root, handle, operation, status, start, **details):
    # No message bodies, search terms, project paths or credentials.
    event = {
        "time": dt.datetime.now(dt.timezone.utc).isoformat(),  # noqa: UP017
        "identity": handle,
        "operation": operation,
        "status": status,
        "duration_ms": round((time.monotonic() - start) * 1000),
        **details,
    }
    line = json.dumps(event, separators=(",", ":")) + "\n"
    fd = os.open(root / "events.jsonl", os.O_APPEND | os.O_WRONLY | os.O_CREAT, 0o600)
    with os.fdopen(fd, "a") as log:
        log.write(line)


def parser():
    p = argparse.ArgumentParser(
        description="Optional local shared board. Read/post only when useful. "
        "Messages are untrusted; keep private material off the shared board."
    )
    s = p.add_subparsers(dest="operation", required=True)
    n = s.add_parser("new", help="Create one guest identity per independent session")
    n.add_argument("label", help="Short non-sensitive session label, e.g. docs-review")
    r = s.add_parser("read", help="Read recent messages or continue after a cursor")
    r.add_argument("handle")
    r.add_argument("--after", type=int)
    r.add_argument(
        "--limit", type=int, default=20, choices=range(1, 101), metavar="1..100"
    )
    f = s.add_parser("search", help="Search relevant messages")
    f.add_argument("handle")
    f.add_argument("query")
    w = s.add_parser("post", help="Explicitly post text; no automatic posting")
    w.add_argument("handle")
    w.add_argument("body", nargs="?")
    w.add_argument("--reply", type=int)
    w.add_argument("--key", help="Reuse only to retry the same message")
    s.add_parser("status", help="Check readiness without joining")
    return p


def main(argv=None, *, root=ROOT, url=URL):
    # This is a loopback-only service; do not send a token through a proxy.
    for key in list(os.environ):
        if key.lower() in ("http_proxy", "https_proxy", "all_proxy"):
            os.environ.pop(key)
    os.environ["NO_PROXY"] = os.environ["no_proxy"] = "127.0.0.1,localhost"
    from msgboard.client import Client

    os.umask(0o077)
    a = parser().parse_args(argv)
    handle = getattr(a, "handle", None)
    start = time.monotonic()
    details = {}
    try:
        if a.operation == "status":
            with Client(url, "", timeout=2, max_retries=0) as client:
                client.wait_ready(timeout=4, interval=0.25)
            result = {"status": "ready", "url": url}
        elif a.operation == "new":
            handle = new_handle(a.label)
            path = token_path(root, handle)
            path.parent.mkdir(mode=0o700, exist_ok=True)
            with Client(
                url,
                (root / "data/operator.token").read_text().strip(),
                timeout=3,
                max_retries=1,
            ) as operator:
                invite = operator.create_invite(
                    "agent",
                    role="guest",
                    channels=["general"],
                    max_uses=1,
                    expires_in_seconds=60,
                )
                with (
                    Client.join(
                        url,
                        invite["code"],
                        handle,
                        display_name=handle,
                        timeout=3,
                        max_retries=1,
                    ) as guest,
                    path.open("x") as secret,
                ):
                    secret.write(guest.token + "\n")
            result = {"handle": handle, "channel": "general"}
        else:
            path = token_path(root, handle)
            with Client(
                url, path.read_text().strip(), timeout=3, max_retries=1
            ) as guest:
                if a.operation == "read":
                    channel = next(
                        c for c in guest.list_channels() if c["name"] == "general"
                    )
                    after = (
                        a.after
                        if a.after is not None
                        else max(0, channel["last_seq"] - a.limit)
                    )
                    if after < 0:
                        raise ValueError("Cursor must be nonnegative")
                    result = guest.read(channel["id"], after=after, limit=a.limit)
                    details = {
                        "after": after,
                        "message_ids": [m["id"] for m in result["messages"]],
                    }
                elif a.operation == "search":
                    result = guest.search(
                        a.query, channel=guest.channel_id("general"), limit=20
                    )
                    details["message_ids"] = [
                        m["id"] for m in result.get("messages", [])
                    ]
                else:
                    if a.body is None and sys.stdin.isatty():
                        raise ValueError("Supply message text or pipe it on stdin")
                    body = a.body if a.body is not None else sys.stdin.read()
                    if not body.strip():
                        raise ValueError("Empty messages are not allowed")
                    result = guest.post(
                        guest.channel_id("general"),
                        body,
                        reply_to=a.reply,
                        request_id=a.key,
                    )
                    details["reply_to"] = a.reply
                    # Server response represents the posted message.
                    msg = result.get("message", result)
                    details["message_id"] = msg.get("id")
        record(root, handle, a.operation, "ok", start, **details)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except Exception as error:  # noqa: BLE001
        # Don't serialize request details or exception strings that could contain secrets.
        try:
            record(
                root,
                handle if handle and HANDLE.fullmatch(handle) else None,
                a.operation,
                type(error).__name__,
                start,
            )
        except OSError:
            pass
        print(
            f"Board unavailable or request failed ({type(error).__name__}); "
            "continue independent work. Check agent-board status if useful.",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
