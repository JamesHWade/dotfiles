#!/usr/bin/env python3
"""Check that Codex and Claude Code pick the right personal skill for sample requests.

Usage: check.py [codex] [claude] [--runs N]

Each run is one model call that covers every request in cases.json, using the skills
installed on this Mac. It asks which skill the agent would open, so it tests the names
and descriptions, not the instructions inside. A case passes when most runs get it right.
Exit codes: 0 all passed, 1 some failed, 2 could not check.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
TIMEOUT = 180  # A run usually takes well under a minute. This only stops a hung one.
ASK = """Do not run commands, open files or use tools. For each request below, name the
skills you would open before starting, using their exact listed names, or "none". Judge
each request on its own. Reply only with one line per request, like "1: name" or
"2: name, other-name".
"""
AGENTS = {
    "codex": [
        "codex", "exec", "--ephemeral", "--skip-git-repo-check",
        "--sandbox", "read-only", "-",
    ],
    "claude": ["claude", "-p", "--no-session-persistence", "--strict-mcp-config"],
}  # fmt: skip


def parse(reply, count):
    """Map request number to the set of skills named, or raise if any are missing."""
    found = {}
    line = r"^\W*(\d+)\s*[:.]\s*(.+)$"
    for number, names in re.findall(line, reply, re.MULTILINE):
        found[int(number)] = set(re.findall(r"[\w:-]+", names))
    missing = [n for n in range(1, count + 1) if n not in found]
    if missing:
        raise ValueError(f"no answer for requests {missing}")
    return found


def passed(case, picked, personal):
    if case["expect"]:
        return case["expect"] in picked
    return not picked & personal


def ask(agent, prompt, count):
    # An empty folder, so no project's own instructions or skills affect the answer.
    with tempfile.TemporaryDirectory() as folder:
        done = subprocess.run(
            AGENTS[agent], input=prompt, cwd=folder, timeout=TIMEOUT,
            capture_output=True, text=True, check=False,
        )  # fmt: skip
    if done.returncode:
        raise ValueError((done.stderr or done.stdout).strip()[-500:])
    return parse(done.stdout, count)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("agents", nargs="*", help="codex, claude (default: both)")
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args()
    agents = args.agents or list(AGENTS)
    if set(agents) - set(AGENTS) or args.runs < 1:
        parser.error("choose from codex and claude, with at least one run")

    with open(os.path.join(HERE, "cases.json"), encoding="utf-8") as file:
        cases = json.load(file)
    personal = {case["expect"] for case in cases if case["expect"]}
    lines = [f"{n}. {case['prompt']}" for n, case in enumerate(cases, 1)]
    prompt = ASK + "\n" + "\n".join(lines) + "\n"

    failed = False
    with ThreadPoolExecutor(len(agents) * args.runs) as pool:
        jobs = {
            agent: [
                pool.submit(ask, agent, prompt, len(cases)) for _ in range(args.runs)
            ]
            for agent in agents
        }
        for agent, runs in jobs.items():
            try:
                answers = [run.result() for run in runs]
            except (OSError, ValueError, subprocess.TimeoutExpired) as error:
                print(f"{agent}: could not check: {error}", file=sys.stderr)
                return 2
            wrong = []
            for n, case in enumerate(cases, 1):
                good = sum(passed(case, answer[n], personal) for answer in answers)
                if good * 2 <= args.runs:
                    picks = [", ".join(sorted(a[n])) for a in answers]
                    wrong.append(
                        f"  {case['prompt']}\n    wanted "
                        f"{case['expect'] or 'no personal skill'}, got {picks}"
                    )
            print(f"{agent}: {len(cases) - len(wrong)} of {len(cases)} passed")
            print("\n".join(wrong), end="\n" if wrong else "")
            failed = failed or bool(wrong)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
