"""Claude Code PreToolUse hook: ask before posting to a repository I don't own.

Covers Bash commands that write to GitHub through `gh`, change Azure DevOps pull
requests or work items through `az`, or `git push` to any server. Reads never
prompt. If the owner can't be determined, it asks. Completing an Azure DevOps pull
request always asks.
It is a safety net for mistakes, not a security boundary: it can't see inside
scripts, it doesn't cover other tools, and it misses a subcommand in quotes.
"""

import json
import os
import re
import shlex
import subprocess
import sys

# Where I can post without asking, as host/owner in lowercase. Everything else asks.
# An Azure DevOps organization is dev.azure.com/name, whichever address a remote uses.
OWNERS = {"github.com/jameshwade"}
# Optional settings for one machine, kept out of this public repository:
#   {"owners": ["dev.azure.com/my-org"], "ask": ["regex for a command to ask about"]}
LOCAL = os.path.expanduser("~/.config/agents/review-hook.json")
ASK_ALSO = []

WRITES = {
    "pr": "create new comment review edit close reopen merge ready update-branch lock unlock revert",
    "issue": "create new comment edit close reopen transfer delete lock unlock pin unpin develop",
    "stack": "submit push sync merge link unstack",
    "release": "create new edit delete delete-asset upload",
    "repo": "edit delete rename archive unarchive sync deploy-key",
    "label": "create edit delete clone",
    "workflow": "run enable disable",
    "run": "rerun cancel delete",
    "secret": "set delete",
    "variable": "set delete",
    "pr-review": "comments threads review",
}
WRITES = {group: set(verbs.split()) for group, verbs in WRITES.items()}
AZ_WRITES = {
    "repos pr": {
        "create",
        "update",
        "set-vote",
        "policy queue",
        "reviewer add",
        "reviewer remove",
        "work-item add",
        "work-item remove",
    },
    "boards work-item": {
        "create",
        "update",
        "delete",
        "relation add",
        "relation remove",
    },
}
FALSE = {"false", "f", "no", "n", "off", "0"}
AZ = re.compile(
    r"(?<![\w./-])(?:[\w./~-]*/)?az\s+(repos\s+pr|boards\s+work-item)"
    r"\s+([a-z][\w-]*(?:\s+(?:add|remove|queue)\b)?)"
)
# A repository as `gh` takes it, with an optional host.
SLUG = r"(?:https?://)?(?:([\w.-]+)/)?([\w.-]+)/([\w.-]+)"
GH = re.compile(
    r"(?<![\w./-])(?:[\w./~-]*/)?gh((?:\s+(?:-R|--repo)(?:\s+|=)?\S+)*)\s+([a-z][\w-]*)\b"
)
NODE_ID = re.compile(r"\b[A-Z]{1,8}_[A-Za-z0-9_-]{8,}")
NODE_QUERY = """query($ids:[ID!]!){nodes(ids:$ids){
... on Repository{nameWithOwner}
... on Issue{repository{nameWithOwner}}
... on PullRequest{repository{nameWithOwner}}
... on IssueComment{repository{nameWithOwner}}
... on PullRequestReview{repository{nameWithOwner}}
... on PullRequestReviewComment{repository{nameWithOwner}}
... on PullRequestReviewThread{repository{nameWithOwner}}}}"""
PUSH = re.compile(
    r"(?<![\w./-])(?:(?:[\w./~-]*/)?(?:git|g)((?:\s+-[cC]\s+\S+|\s+--?[\w-]+(?:=\S+)?)*)\s+push)(?![\w./=-])"
    # `gp` only counts as a command, because the letters also turn up in prose.
    r"|(?:^|[;&|(\n]|\b(?:then|do|else)\s)\s*gp(?![\w./=(-])"
)
ASSIGN = re.compile(
    r"(?:^|[;&|(\n]|\bexport\s|\blocal\s)\s*([A-Za-z_]\w*)="
    r"(\"(?:[^\"\\]|\\.)*\"|'[^']*'|[^\s;&|()\"'`]*)(?=\s*(?:[;&|)\n]|$))"
)
VALUE = r"(?:\"[^\"]*\"|'[^']*'|[^\s;&|()\"'])+"
# Options of `gh pr` and `gh issue` whose value could be a URL that isn't the target.
TEXT_OPTIONS = {
    "-b",
    "--body",
    "-t",
    "--title",
    "-c",
    "--comment",
    "-F",
    "--body-file",
    "--subject",
}


def run(args, cwd):
    result = subprocess.run(
        args, check=False, cwd=cwd, capture_output=True, text=True, timeout=8
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def slug_of(match):
    """Return owner/name from a SLUG match, with the host first if it has one."""
    return "/".join(part for part in match.groups() if part)


def owned(slug, cwd):
    """Return True if I own the repository a post would reach."""
    if slug and slug.startswith("dev.azure.com/"):
        # Azure DevOps access belongs to the organization, and `gh` can't look it up.
        return "/".join(slug.split("/")[:2]).lower() in OWNERS
    args = ["gh", "repo", "view"] + ([slug] if slug else [])
    if slug:
        # Skip the lookup when the name alone rules it out.
        owner = slug.lower().rsplit("/", 1)[0]
        if not any(mine == owner or mine.endswith("/" + owner) for mine in OWNERS):
            return False
    info = json.loads(run(args + ["--json", "owner,isFork,url"], cwd) or "{}")
    host = re.match(r"https?://([^/]+)/", info.get("url", ""))
    login = info.get("owner", {}).get("login", "")
    if not host or f"{host.group(1)}/{login}".lower() not in OWNERS:
        return False
    # A fork's pull requests go to its parent, so treat forks as someone else's.
    return not info["isFork"]


def push_slug(url):
    """Return host/owner/name for a remote URL, or None if it's a local path."""
    match = re.match(r"(?!file:)[\w+.-]+://(?:[^@/]*@)?([^/:]+)(?::\d+)?/(.+)", url)
    match = match or re.match(r"(?:[^@/:]+@)?([^/:]+):(?!//)/*(.+)", url)
    if not match:
        return None
    host, path = match.group(1).lower(), match.group(2).rstrip("/")
    # GitHub's address for SSH over the HTTPS port.
    host = "github.com" if host == "ssh.github.com" else host
    path = azure_path(host, path) or f"{host}/{path}"
    return re.sub(r"[.]git$", "", path)


def azure_path(host, path):
    """Return dev.azure.com/organization/... for any Azure DevOps address, or None."""
    parts = [part for part in path.split("/") if part]
    if host in ("ssh.dev.azure.com", "vs-ssh.visualstudio.com"):
        parts = parts[1:]  # The path starts with a version, such as v3.
    elif host.endswith(".visualstudio.com"):
        parts.insert(0, host.split(".")[0])
    elif host != "dev.azure.com":
        return None
    return "/".join(["dev.azure.com", *parts])


def option(words, *names):
    """Return the last value given to an option, "" if it has none, None if absent."""
    found = None
    for word, after in zip(words, words[1:] + [""]):
        name, _, value = word.partition("=")
        # `az` accepts a shortened option, such as --stat for --status.
        if len(name) > 2 and any(full.startswith(name) for full in names):
            found = value or ("" if after.startswith("-") else after)
    return found


def azure_org(words, before, cwd):
    """Return the organization an `az` command posts to, or None if it's unclear."""
    url = option(words, "--org", "--organization")
    if url is not None:
        urls = [url]
    else:
        # Without --org, `az` reads the remotes unless --detect turns that off.
        where = workdir(before, cwd)
        if not where or (option(words, "--detect") or "true").lower() in FALSE:
            return None
        remotes = run(["git", "remote", "-v"], where).splitlines()
        urls = [line.split()[1] for line in remotes if line.endswith("(push)")]
    # An address can be only a host, so add a path for push_slug to read.
    slugs = [push_slug(url + "/_git") or "" for url in urls]
    orgs = {
        "/".join(slug.split("/")[:2]).lower()
        for slug in slugs
        if slug.startswith("dev.azure.com/")
    }
    org = orgs.pop() if len(orgs) == 1 else None
    return None if org and "$" in org else org


def completes(words):
    """Return True if `az repos pr` options merge the pull request, now or later."""
    status = option(words, "--status")
    auto = option(words, "--auto-complete")
    # Without a value, --auto-complete means true.
    return (status is not None and status.lower() not in ("active", "abandoned")) or (
        auto is not None and auto.lower() not in FALSE
    )


def node_repos(ids, cwd):
    """Return the repositories that GraphQL node IDs belong to, or None if unclear."""
    fields = [part for node in ids for part in ("-f", f"ids[]={node}")]
    reply = run(["gh", "api", "graphql", "-f", f"query={NODE_QUERY}", *fields], cwd)
    slugs = []
    for node in json.loads(reply or "{}").get("data", {}).get("nodes") or [None]:
        node = node or {}
        slug = node.get("nameWithOwner") or node.get("repository", {}).get(
            "nameWithOwner"
        )
        if not slug:
            return None
        slugs.append(slug)
    return slugs


def segment(text):
    """Return text up to the first separator or comment that isn't quoted."""
    quote, blank, i = "", False, 0
    while i < len(text):
        c = text[i]
        if c == "\\" and quote != "'":
            blank = False
            i += 2
            continue
        if quote:
            quote = "" if c == quote else quote
        elif c in "'\"":
            quote = c
        elif (
            c in ";|\n)"
            or (c == "&" and text[i - 1 : i] != ">")
            or (c == "#" and blank)
        ):
            return text[:i]
        blank = c in " \t" and not quote
        i += 1
    return text


def in_effect(name, before):
    """Return the values of a variable that the command after `before` would see."""
    parts = [segment(before)]
    while len(parts[-1]) < len(before):
        before = before[len(parts[-1]) + 1 :]
        parts.append(segment(before))
    values = []
    for number, part in enumerate(parts, 1):
        for match in re.finditer(rf"\b{name}=({VALUE})", part):
            # Set in front of another command, it reaches only that command.
            alone = re.fullmatch(rf"\s*(?:\w+={VALUE}\s*)*", part[match.end() :])
            exported = re.search(r"\bexport\s", part[: match.start()])
            if alone or exported or number == len(parts):
                values.append(match.group(1))
    return values


def expand(text, before):
    """Fill in variables that the command itself set to one fixed value."""
    values = {
        name: {os.environ[name]} for name in ("HOME", "TMPDIR") if name in os.environ
    }
    for name, raw in ASSIGN.findall(before):
        value = raw.strip("\"'") if raw[:1] in "\"'" else raw
        if not raw.startswith("'"):
            value = fill(value, values)
        values.setdefault(name, set()).add(value)
    # A loop, `read` or any assignment ASSIGN can't parse makes the value unknown.
    for name in list(values):
        total = len(re.findall(rf"(?<![\w$-]){name}\+?=", before))
        parsed = sum(1 for found, _ in ASSIGN.findall(before) if found == name)
        if total != parsed or re.search(rf"\b(?:for|read)\b[^;\n]*\b{name}\b", before):
            values[name] = set()
    return fill(text, values)


def split(args):
    """Split arguments as the shell would, so quoted text stays in one piece."""
    try:
        return shlex.split(args)
    except ValueError:
        return args.split()


def fill(text, values):
    def value(match):
        known = values.get(match.group(1) or match.group(2), ())
        return next(iter(known)) if len(known) == 1 else match.group(0)

    return re.sub(r"(?<!\\)\$(?:\{(\w+)\}|(\w+))", value, text)


def workdir(before, cwd):
    """Follow the last `cd` before the command. None means it can't be known."""
    moves = re.findall(
        r"(?:^|[;&|(\n]|\b(?:then|do|else)\s)\s*cd\s+(\"[^\"]*\"|'[^']*'|[^\s;&|)]+)",
        before,
    )
    for move in moves:
        path = expand(move.strip("\"'"), before)
        if "$" in path or "`" in path or path == "-":
            return None
        cwd = os.path.join(cwd, os.path.expanduser(path))
    return cwd if os.path.isdir(cwd) else None


def explicit_repos(args, before):
    """Return repositories named in the command, or None if one is a variable."""
    named = re.findall(r"(?:^|\s)(?:-R|--repo)(?:\s+|=)?(\S+)", args)
    named += in_effect("GH_REPO", before)
    if not named and os.environ.get("GH_REPO"):
        named = [os.environ["GH_REPO"]]
    words = split(args)
    for option, word in zip([""] + words, words):
        url = re.match(
            r"(https?://([\w.-]+)/[\w.-]+/[\w.-]+)(/(?:pull|issues)/\d+)?", word
        )
        # On other hosts, only a pull request or issue URL is clearly the target.
        target = url and (url.group(2) == "github.com" or url.group(3))
        if target and option not in TEXT_OPTIONS:
            named.append(url.group(1))
    slugs = []
    for name in named:
        match = re.fullmatch(SLUG, name.strip("\"';&"))
        if not match:
            return None
        slugs.append(slug_of(match))
    return slugs


def named_host(args, before):
    """Return the host a command names with GH_HOST or --hostname, or None."""
    option = re.search(r"(?:^|\s)--hostname[=\s]+(\S+)", args)
    hosts = in_effect("GH_HOST", before)
    host = option.group(1) if option else hosts[-1] if hosts else ""
    return host.strip("\"';&").lower() or None


def api_target(args, before, cwd):
    """Return (writes, slugs) for `gh api`; slugs is None if it can't be known."""
    method = None
    words = split(args)
    for word, after in zip(words, words[1:] + [""]):
        option = re.fullmatch(r"(?:-X|--method)=?([A-Za-z]*)", word)
        if option:
            method = (option.group(1) or after).upper()
    fields = re.search(r"(?:^|\s)(?:-f|-F|--field|--raw-field|--input)", args)
    if re.search(r"(?:^|\s)[\"']?/?graphql\b", args):
        # A query read from a file or variable could be a mutation.
        hidden = re.search(r"query=[\"']?[@$]|--input", args)
        if not re.search(r"\bmutation\b", args) and not hidden:
            return False, []
        # Mutations name objects by ID, so look up where those objects live.
        ids = NODE_ID.findall(args)
        return True, node_repos(ids, cwd) if ids else None
    if not (method and method != "GET") and not (fields and not method):
        return False, []
    path = re.search(r"\brepos/([^/\s\"']+)/([^/\s\"'?]+)", args)
    if not path or path.group(1) in ("{owner}", ":owner"):
        return True, explicit_repos("", before)
    if "$" in path.group(0):
        return True, None
    return True, ["/".join(path.groups())]


def check(command, cwd):
    """Return a reason to ask, or None."""
    # Join lines that end in a backslash, as the shell does. An escaped one stays.
    command = re.sub(r"(?<!\\)((?:\\\\)*)\\\r?\n", r"\1", command)
    for match in GH.finditer(command):
        flags, group, before = match.group(1), match.group(2), command[: match.start()]
        args = expand(segment(command[match.end() :]), before)
        flags = expand(flags, before)
        if group == "api":
            writes, slugs = api_target(args, before, cwd)
        else:
            verb = re.match(r"(?:\s+(?:-R|--repo)[\s=]+\S+)*\s+([\w-]+)", args)
            writes = bool(verb) and verb.group(1) in WRITES.get(group, ())
            if "--help" in split(args):
                writes = False
            slugs = explicit_repos(args + flags, before) if writes else []
            # Most `gh repo` commands take the repository as a plain argument.
            if writes and group == "repo" and slugs is not None:
                for word in split(args):
                    if "$" in word:
                        slugs = None
                        break
                    if re.fullmatch(SLUG, word):
                        slugs.append(slug_of(re.fullmatch(SLUG, word)))
        if not writes:
            continue
        host = named_host(args if group == "api" else "", before)
        if host and slugs:
            slugs = [s if s.count("/") > 1 else f"{host}/{s}" for s in slugs]
        elif host and host != "github.com":
            return (
                f"gh {group} posts to {host}, but the repository can't be determined."
            )
        where = workdir(before, cwd)
        what = "gh " + group
        if slugs is None or (not slugs and where is None):
            return f"{what} posts to GitHub, but the target repository can't be determined."
        for slug in slugs or [""]:
            if not owned(slug, where or cwd):
                return f"{what} posts to {slug or 'a repository'} you don't own (or a fork)."

    for match in AZ.finditer(command):
        group, verb = (" ".join(part.split()) for part in match.groups())
        before = command[: match.start()]
        words = split(expand(segment(command[match.end() :]), before))
        if verb not in AZ_WRITES[group] or {"--help", "-h"} & set(words):
            continue
        org = azure_org(words, before, cwd)
        if not org:
            return f"az {group} posts to an organization that can't be determined."
        if not owned(org, cwd):
            return f"az {group} posts to {org}, which isn't on your list."
        if group == "repos pr" and completes(words):
            return "This completes the pull request, now or once its checks pass."

    for match in PUSH.finditer(command):
        before = command[: match.start()]
        args = expand(segment(command[match.end() :]), before)
        if {"--dry-run", "-n", "--help"} & set(split(args)):
            continue
        if re.search(r"-c\s+[\"']?(?:remote|url|branch)\.", match.group(1) or ""):
            return "git push overrides where it pushes to."
        where = workdir(before, cwd)
        moved = re.search(r"-C\s+(\S+)", match.group(1) or "")
        if where and moved:
            where = workdir("cd " + expand(moved.group(1), before), where)
        if where is None:
            return "git push runs in a folder that can't be determined."
        # Drop options that take a value, so the value isn't read as the remote.
        named = re.search(r"\s--repo[=\s]+(\S+)", args)
        args = re.sub(
            r"\s(?:-o|--push-option|--receive-pack|--exec|--repo)\s+\S+", " ", args
        )
        words = [w.strip("\"'") for w in args.split() if not w.startswith("-")]
        if named and not words:
            words = [named.group(1).strip("\"'")]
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
        urls = run(["git", "remote", "get-url", "--push", "--all", remote], where)
        for url in (urls or remote).splitlines():
            if "$" in url:
                return "git push goes to a remote that can't be determined."
            slug = push_slug(url)
            if slug and not owned(slug, where):
                return f"git push goes to {slug}, which you don't own (or is a fork)."
    for pattern in ASK_ALSO:
        if re.search(pattern, command):
            return "Your local settings ask about this command."
    return None


def read_local(path):
    """Add one machine's owners and patterns. Return a reason to ask if it can't."""
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as file:
            local = json.load(file)
        owners, patterns = local.get("owners", []), local.get("ask", [])
        if not isinstance(owners, list) or not isinstance(patterns, list):
            raise TypeError("owners and ask must be lists")
        OWNERS.update(owner.lower().strip("/") for owner in owners)
        ASK_ALSO.extend(re.compile(pattern, re.DOTALL) for pattern in patterns)
    except (OSError, ValueError, TypeError, AttributeError, re.error) as error:
        return f"Fix {path}, which the review hook couldn't read ({error})."
    return None


def main():
    try:
        event = json.load(sys.stdin)
        reason = read_local(LOCAL) or check(
            event["tool_input"]["command"], event.get("cwd") or os.getcwd()
        )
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
