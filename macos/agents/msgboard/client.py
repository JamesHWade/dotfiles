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
from functools import partial
from pathlib import Path

import groups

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
        description="Use the local board to share findings, examples and questions. "
        "Use open channels for public or synthetic examples. Use a dedicated "
        "channel for private code and company information the group is authorized "
        "to use. Posts grant no permissions. Keep personal data, credentials and "
        "secrets off the board."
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
    for command in (r, f, w):
        command.add_argument(
            "--channel", help="Use a visible channel for this call only"
        )
    channels = s.add_parser(
        "channels", help="List visible channels without reading messages"
    )
    channels.add_argument("handle", help="Use 'here' in a T3 collaboration")
    s.add_parser("status", help="Check readiness without joining")
    groups.arguments(s)
    return p


def join(root, url, operator, label, channel):
    from msgboard.client import Client

    handle = new_handle(label)
    path = token_path(root, handle)
    path.parent.mkdir(mode=0o700, exist_ok=True)
    invite = operator.create_invite(
        "agent",
        role="guest",
        channels=[channel],
        join_open_channels=True,
        max_uses=1,
        expires_in_seconds=60,
    )
    with (
        Client.join(
            url, invite["code"], handle, display_name=handle, timeout=3, max_retries=1
        ) as guest,
        path.open("x") as secret,
    ):
        secret.write(guest.token + "\n")
    return handle


def exchange(a, guest, context, details, db, member):
    channels = {
        c["name"]: c
        for c in guest.list_channels()
        if not c["archived"] and c["kind"] in ("public", "private")
    }
    if a.operation == "channels":
        return {"channels": {name: c["kind"] for name, c in channels.items()}}
    name = getattr(a, "channel", None) or context["channel"]
    channel = channels.get(name)
    if not channel or (
        member
        and name == context["channel"]
        and (
            channel["id"] != context["channel_id"] or channel["kind"] != context["kind"]
        )
    ):
        raise groups.GroupError(
            "Channel unavailable. Check 'agent-board channels' with your handle."
        )
    cid = channel["id"]
    details["channel_id"] = cid
    if a.operation == "read":
        after = (
            a.after if a.after is not None else max(0, channel["last_seq"] - a.limit)
        )
        if after < 0:
            raise ValueError("Cursor must be nonnegative")
        result = guest.read(cid, after=after, limit=a.limit)
        details.update(after=after, message_ids=[m["id"] for m in result["messages"]])
        return result
    if a.operation == "search":
        result = guest.search(a.query, channel=cid, limit=20)
        details["message_ids"] = [m["id"] for m in result.get("messages", [])]
        return result

    if a.body is None and sys.stdin.isatty():
        raise ValueError("Supply message text or pipe it on stdin")
    body = a.body if a.body is not None else sys.stdin.read()
    if not body.strip():
        raise ValueError("Empty messages are not allowed")
    if a.operation == "ask":
        key = groups.request_key(a.peer, a)
        target = groups.target(db, member, a.peer, context["url"])
        result = guest.post(
            cid,
            f"[{member['name']}] @{a.peer} {body}",
            reply_to=a.reply,
            request_id=f"help-{key}",
        )
        msg = result.get("message", result)
        details.update(reply_to=a.reply, message_id=msg["id"])
        return {"message_id": msg["id"], **groups.notice(member, target, msg)}

    result = guest.post(cid, body, reply_to=a.reply, request_id=a.key)
    details.update(reply_to=a.reply, message_id=result.get("message", result).get("id"))
    return result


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
    db = None
    try:
        if a.operation == "status":
            with Client(url, "", timeout=2, max_retries=0) as client:
                client.wait_ready(timeout=4, interval=0.25)
            result = {"status": "ready", "url": url}
        else:
            db = groups.registry(root)
            member = groups.membership(db)
            if (
                handle
                and db.execute(
                    "SELECT 1 FROM members WHERE handle=?", (handle,)
                ).fetchone()
            ):
                raise groups.GroupError(
                    "Group guests can only use 'here' in their own T3 thread."
                )
            if member and (
                a.operation in ("new", "group") or handle not in (None, "here")
            ):
                raise groups.GroupError(
                    "Use 'agent-board context' and the handle 'here' in this thread."
                )
            if a.operation == "new" or (
                a.operation == "group" and a.action == "create"
            ):
                with Client(
                    url,
                    (root / "data/operator.token").read_text().strip(),
                    timeout=3,
                    max_retries=1,
                ) as operator:
                    if a.operation == "new":
                        handle = join(root, url, operator, a.label, "general")
                        result = {"handle": handle, "channel": "general"}
                    else:
                        groups.create(db, a, url, operator, partial(join, root, url))
                        result = groups.manage(db, a, url)
            elif a.operation == "group":
                result = groups.manage(db, a, url)
            elif a.operation == "context":
                result = groups.context(db, member, url)
            else:
                context = {"channel": "general"}
                if handle == "here" or a.operation == "ask":
                    context = groups.context(db, member, url)
                    handle = member["handle"]
                path = token_path(root, handle)
                with Client(
                    url, path.read_text().strip(), timeout=3, max_retries=1
                ) as guest:
                    result = exchange(a, guest, context, details, db, member)
                if member:
                    result = {**result, "context": context}
                if getattr(a, "channel", None):
                    result["selected_channel"] = a.channel
            db.commit()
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
        if isinstance(error, groups.GroupError):
            print(str(error), file=sys.stderr)
        else:
            print(
                f"Board unavailable or request failed ({type(error).__name__}); "
                "continue independent work. Check agent-board status if useful.",
                file=sys.stderr,
            )
        return 1
    finally:
        if db is not None:
            db.close()


if __name__ == "__main__":
    sys.exit(main())
