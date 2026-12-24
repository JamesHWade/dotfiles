"""Claude Code status line.

Line 1 is where I am: repository, branch, changes, stack position, PR, session.
Line 2 is what's left: model, context, usage limits, and a cold prompt cache.

Segments with nothing to say are left out. In a narrow window the least
important ones are dropped first. Runs on macOS's built-in Python.
"""

import json
import os
import re
import subprocess
import sys
import time
import unicodedata

RESET, BOLD, DIM = "\033[0m", "\033[1m", "\033[2m"
# Basic colors, so the terminal theme decides how they look in light and dark.
RED, GREEN, YELLOW, BLUE, MAGENTA, CYAN = (f"\033[3{n}m" for n in range(1, 7))
ESCAPES = re.compile(r"\033\[[\d;]*m|\033\]8;;.*?\033\\")


def paint(text, *styles):
    # Branch and session names can hold control characters; never print those.
    text = "".join(ch for ch in str(text) if unicodedata.category(ch) != "Cc")
    return "".join(styles) + text + RESET


def width(text):
    plain = ESCAPES.sub("", text)
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in plain)


def clip(text, limit):
    return text if len(text) <= limit else text[: limit - 1] + "…"


def tokens(n):
    if n >= 999_500:
        return f"{n / 1_000_000:.1f}M".replace(".0M", "M")
    return f"{n / 1000:.0f}k" if n >= 1000 else str(n)


def span(seconds):
    minutes = max(0, int(seconds)) // 60
    days, hours = minutes // 1440, minutes // 60 % 24
    if days:
        return f"{days}d {hours}h"
    return f"{hours}h {minutes % 60:02d}m" if hours else f"{max(1, minutes)}m"


def level(pct, warn, critical):
    return RED if pct >= critical else YELLOW if pct >= warn else GREEN


def git(cwd, *args):
    # Without this flag, a status check can lock the index while an agent commits.
    command = ["git", "--no-optional-locks", *args]
    try:
        result = subprocess.run(
            command, check=False, cwd=cwd, capture_output=True, text=True, timeout=2
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def place(data, cwd):
    """Return segments for the repository, its branch and its stack."""
    paths = git(
        cwd,
        "rev-parse",
        "--path-format=absolute",
        "--git-dir",
        "--git-common-dir",
        "--show-toplevel",
    ).splitlines()
    if len(paths) != 3:
        home = os.path.expanduser("~")
        inside = cwd == home or cwd.startswith(home + os.sep)
        path = "~" + cwd[len(home) :] if inside else cwd
        return [(0, paint(clip(path, 40), BOLD, CYAN))]
    git_dir, common, top = paths
    repo = (data.get("workspace") or {}).get("repo") or {}
    # A worktree's folder can have any name, so use the main checkout's.
    main = os.path.dirname(common) if os.path.basename(common) == ".git" else top
    name = repo.get("name") or os.path.basename(main)
    below = os.path.relpath(os.path.realpath(cwd), os.path.realpath(top))
    label = paint(name, BOLD, CYAN)
    if below != ".":
        label += paint("/" + clip(below, 30), CYAN)
    segments = [(0, label)]
    if git_dir != common:
        segments.append((5, paint("worktree " + clip(os.path.basename(top), 24), DIM)))

    branch, counts = "", {"↑": 0, "↓": 0, "+": 0, "~": 0, "?": 0, "!": 0}
    for line in git(cwd, "status", "--porcelain=v2", "--branch").splitlines():
        words = line.split(" ")
        if line.startswith("# branch.head "):
            branch = words[2]
        elif line.startswith("# branch.ab "):
            counts["↑"], counts["↓"] = int(words[2]), -int(words[3])
        elif words[0] == "?":
            counts["?"] += 1
        elif words[0] == "u":
            counts["!"] += 1
        elif words[0] in ("1", "2"):
            counts["+"] += words[1][0] != "."
            counts["~"] += words[1][1] != "."
    if branch == "(detached)":
        head = paint("detached " + git(cwd, "rev-parse", "--short", "HEAD"), YELLOW)
    else:
        head = paint("\ue0a0 " + clip(branch, 36), BLUE)
    colors = {"+": GREEN, "!": RED, "?": DIM}
    marks = [paint(f"{k}{n}", colors.get(k, YELLOW)) for k, n in counts.items() if n]
    segments.append((1, " ".join([head, *marks])))

    position = stack_position(common, branch)
    if position:
        segments.append((3, paint(f"stack {position}", MAGENTA)))
    return segments


def stack_position(common, branch):
    """Return "2/5" from the local file that gh-stack keeps, or None."""
    try:
        with open(os.path.join(common, "gh-stack")) as file:
            stacks = json.load(file)["stacks"]
        for stack in reversed(stacks):
            names = [item["branch"] for item in stack["branches"]]
            if branch in names and len(names) > 1:
                return f"{names.index(branch) + 1}/{len(names)}"
    except (OSError, ValueError, KeyError, TypeError):
        pass  # The format is gh-stack's own and may change.
    return None


def pull_request(data):
    pr = data.get("pr") or {}
    if not pr.get("number"):
        return []
    state = pr.get("review_state") or ""
    color = {"approved": GREEN, "changes_requested": RED}.get(state, YELLOW)
    text = paint(f"#{pr['number']}", color)
    if re.match(r"https://[^\s\x00-\x1f]+$", pr.get("url") or ""):
        text = f"\033]8;;{pr['url']}\033\\{text}\033]8;;\033\\"
    notes = {"changes_requested": "changes requested", "pending": "in review"}
    return [(2, text + (" " + paint(notes.get(state, state), DIM) if state else ""))]


def model(data):
    info = data.get("model") or {}
    text = paint(info.get("display_name") or info.get("id") or "Claude", BOLD)
    effort = (data.get("effort") or {}).get("level")
    if effort:
        text += " " + paint(effort, DIM)
    if data.get("fast_mode"):
        text += " " + paint("fast", YELLOW)
    return [(1, text)]


def context(data):
    info = data.get("context_window") or {}
    pct = info.get("used_percentage")
    if pct is None:
        return []
    filled = min(10, max(0, round(pct / 10)))
    text = paint("━" * filled, level(pct, 60, 80)) + paint("━" * (10 - filled), DIM)
    text += " " + paint(f"{pct:.0f}%", level(pct, 60, 80))
    usage = info.get("current_usage") or {}
    kinds = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
    used = sum(usage.get(kind) or 0 for kind in kinds)
    return [(0, text + (" " + paint(tokens(used), DIM) if used else ""))]


def limits(data, now):
    segments = []
    windows = (("five_hour", "5h", 2), ("seven_day", "7d", 3), ("spend_limit", "$", 3))
    for key, label, rank in windows:
        window = (data.get("rate_limits") or {}).get(key) or {}
        pct = window.get("used_percentage")
        if pct is None:
            continue
        text = paint(label, DIM) + " " + paint(f"{pct:.0f}%", level(pct, 60, 85))
        # The reset time only matters once the limit is getting close.
        if pct >= 60 and window.get("resets_at"):
            text += " " + paint(f"resets in {span(window['resets_at'] - now)}", DIM)
        segments.append((rank, text))
    return segments


def cache(data, now):
    """Warn when the next message will be slower and use more of the limits."""
    info = data.get("prompt_cache") or {}
    if not info.get("caching_observed"):
        return []
    left = (info.get("expires_at") or 0) - now
    if info.get("warm") and left > 0:
        soon = left < 300 and info.get("ttl") == "1h"
        return [(4, paint(f"cache {span(left)} left", YELLOW))] if soon else []
    size = info.get("recache_tokens_if_cold")
    return [(4, paint(f"cache cold, {tokens(size)} to reload", YELLOW))] if size else []


def fit(segments, limit):
    """Join segments, dropping the highest-numbered ones until they fit."""
    segments = list(segments)
    while True:
        line = paint("  ·  ", DIM).join(text for _, text in segments)
        if width(line) <= limit or len(segments) < 2:
            return line
        worst = max(rank for rank, _ in segments)
        segments.pop(max(i for i, (rank, _) in enumerate(segments) if rank == worst))


def usable(columns):
    """Return how much of the window a line can fill before it's cut off.

    COLUMNS doesn't subtract the /buddy pet, which sits on the right in windows
    at least 100 columns wide.
    """
    return columns - (18 if columns >= 100 else 4)


def render(data, limit, now):
    cwd = (data.get("workspace") or {}).get("current_dir") or data.get("cwd")
    first = place(data, cwd or os.getcwd()) + pull_request(data)
    if data.get("session_name"):
        first.append((6, paint(clip(data["session_name"], 40), DIM)))
    second = model(data) + context(data) + limits(data, now) + cache(data, now)
    return fit(first, limit) + "\n" + fit(second, limit)


if __name__ == "__main__":
    columns = int(os.environ.get("COLUMNS") or 120)
    print(render(json.load(sys.stdin), usable(columns), time.time()))
