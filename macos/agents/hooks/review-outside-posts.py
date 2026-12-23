"""Claude Code PreToolUse hook: ask before posting to a repository I don't own.

Covers Bash commands that write to GitHub through `gh`, and `git push` to
github.com. Reads never prompt. If the owner can't be determined, it asks.
It is a safety net for mistakes, not a security boundary: it can't see inside
scripts, and it doesn't cover other tools.
"""

import json
import os
import re
import subprocess
import sys

OWNERS = {"jameshwade"}

WRITES = {
    "pr": "create comment review edit close reopen merge ready update-branch lock unlock revert",
    "issue": "create comment edit close reopen transfer delete lock unlock pin unpin develop",
    "stack": "submit push sync merge link unstack",
    "release": "create edit delete delete-asset upload",
    "repo": "edit delete rename archive unarchive sync deploy-key",
    "label": "create edit delete clone",
    "workflow": "run enable disable",
    "run": "rerun cancel delete",
    "secret": "set delete",
    "variable": "set delete",
    "pr-review": "comments threads review",
}
WRITES = {group: set(verbs.split()) for group, verbs in WRITES.items()}
SLUG = r"(?:https?://)?(?:github\.com/)?([\w.-]+)/([\w.-]+)"
GH = re.compile(r"(?<![\w./-])(?:[\w./~-]*/)?gh\s+([a-z][\w-]*)\b")
PUSH = re.compile(
    r"(?<![\w./-])(?:(?:[\w./~-]*/)?(?:git|g)((?:\s+-[cC]\s+\S+|\s+--?[\w-]+(?:=\S+)?)*)\s+push|gp)(?![\w./=-])"
)


def run(args, cwd):
    result = subprocess.run(
        args, check=False, cwd=cwd, capture_output=True, text=True, timeout=8
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def owned(slug, cwd):
    """Return True if I own the repository a post would reach."""
    args = ["gh", "repo", "view"] + ([slug] if slug else [])
    if slug and slug.split("/")[0].lower() not in OWNERS:
        return False
    info = json.loads(run(args + ["--json", "owner,isFork"], cwd) or "{}")
    # A fork's pull requests go to its parent, so treat forks as someone else's.
    return (
        info.get("owner", {}).get("login", "").lower() in OWNERS and not info["isFork"]
    )


def segment(text):
    """Return text up to the first separator that isn't quoted."""
    quote, i = "", 0
    while i < len(text):
        c = text[i]
        if c == "\\" and quote != "'":
            i += 2
            continue
        if quote:
            quote = "" if c == quote else quote
        elif c in "'\"":
            quote = c
        elif c in ";|\n)" or (c == "&" and text[i - 1 : i] != ">"):
            return text[:i]
        i += 1
    return text


def workdir(before, cwd):
    """Follow the last `cd` before the command. None means it can't be known."""
    moves = re.findall(r"(?:^|[;&|(\n])\s*cd\s+(\"[^\"]*\"|'[^']*'|[^\s;&|)]+)", before)
    for move in moves:
        path = move.strip("\"'")
        if "$" in path or "`" in path or path == "-":
            return None
        cwd = os.path.join(cwd, os.path.expanduser(path))
    return cwd if os.path.isdir(cwd) else None


def explicit_repos(args, before):
    """Return repositories named in the command, or None if one is a variable."""
    named = re.findall(r"(?:^|\s)(?:-R|--repo)(?:\s+|=)?(\S+)", args)
    named += re.findall(r"\bGH_REPO=(\S+)", before)
    if not named and os.environ.get("GH_REPO"):
        named = [os.environ["GH_REPO"]]
    url = re.match(r"\s*\S+\s+[\"']?(https://github\.com/[\w.-]+/[\w.-]+)", args)
    named += [url.group(1)] if url else []
    slugs = []
    for name in named:
        match = re.fullmatch(SLUG, name.strip("\"';&"))
        if not match:
            return None
        slugs.append("/".join(match.groups()))
    return slugs


def api_target(args):
    """Return (writes, slugs) for `gh api`; slugs is None if it can't be known."""
    method = re.search(r"(?:-X|--method)[\s=]*[\"']?([A-Za-z]+)", args)
    fields = re.search(r"(?:^|\s)(?:-f|-F|--field|--raw-field|--input)", args)
    if re.search(r"(?:^|\s)[\"']?/?graphql\b", args):
        # Mutations name objects by ID, so fall back to the current repository.
        # A query read from a file or variable could be a mutation.
        hidden = re.search(r"query=[\"']?[@$]|--input", args)
        return bool(re.search(r"\bmutation\b", args) or hidden), []
    if not (method and method.group(1).upper() != "GET") and not (
        fields and not method
    ):
        return False, []
    path = re.search(r"\brepos/([^/\s\"']+)/([^/\s\"'?]+)", args)
    if not path or path.group(1) in ("{owner}", ":owner"):
        return True, []
    if "$" in path.group(0):
        return True, None
    return True, ["/".join(path.groups())]


def check(command, cwd):
    """Return a reason to ask, or None."""
    for match in GH.finditer(command):
        group, before = match.group(1), command[: match.start()]
        args = segment(command[match.end() :])
        if group == "api":
            writes, slugs = api_target(args)
        else:
            verb = re.match(r"(?:\s+(?:-R|--repo)[\s=]+\S+)*\s+([\w-]+)", args)
            writes = bool(verb) and verb.group(1) in WRITES.get(group, ())
            if re.search(r"\s(?:--help|--dry-run)\b", args):
                writes = False
            slugs = explicit_repos(args, before) if writes else []
        if not writes:
            continue
        where = workdir(before, cwd)
        what = "gh " + group
        if slugs is None or (not slugs and where is None):
            return f"{what} posts to GitHub, but the target repository can't be determined."
        for slug in slugs or [""]:
            if not owned(slug, where or cwd):
                return f"{what} posts to {slug or 'a repository'} you don't own (or a fork)."

    for match in PUSH.finditer(command):
        args = segment(command[match.end() :])
        if re.search(r"\s(?:--dry-run|-n|--help)\b", args):
            continue
        where = workdir(command[: match.start()], cwd)
        moved = re.search(r"-C\s+(\S+)", match.group(1) or "")
        if where and moved:
            where = workdir("cd " + moved.group(1), where)
        if where is None:
            return "git push runs in a folder that can't be determined."
        words = [w.strip("\"'") for w in args.split() if not w.startswith("-")]
        branch = run(["git", "branch", "--show-current"], where)
        remote = (
            words[0]
            if words
            else (
                run(["git", "config", f"branch.{branch}.pushRemote"], where)
                or run(["git", "config", "remote.pushDefault"], where)
                or run(["git", "config", f"branch.{branch}.remote"], where)
                or "origin"
            )
        )
        url = run(["git", "remote", "get-url", "--push", remote], where) or remote
        if "$" in url:
            return "git push goes to a remote that can't be determined."
        slug = re.search(r"github\.com[:/]([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", url)
        if slug and not owned("/".join(slug.groups()), where):
            return f"git push goes to {'/'.join(slug.groups())}, which you don't own (or is a fork)."
    return None


def main():
    try:
        event = json.load(sys.stdin)
        reason = check(event["tool_input"]["command"], event.get("cwd") or os.getcwd())
    except Exception as error:  # noqa: BLE001 - asking is safer than letting a post through.
        reason = (
            f"The review hook couldn't check this command ({type(error).__name__})."
        )
    if reason:
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": "ask",
                        "permissionDecisionReason": reason
                        + " Check the exact title, body and diff before approving.",
                    }
                }
            )
        )


if __name__ == "__main__":
    main()
