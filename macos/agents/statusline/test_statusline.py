"""Run with: python3 -m unittest discover -s macos/agents/statusline"""

import json
import os
import subprocess
import tempfile
import unittest

import statusline as sl

NOW = 1_000_000
FULL = {
    "model": {"display_name": "Opus 5.6"},
    "effort": {"level": "high"},
    "session_name": "Tidy the parser",
    "pr": {
        "number": 44,
        "url": "https://github.com/a/b/pull/44",
        "review_state": "pending",
    },
    "context_window": {"used_percentage": 34, "current_usage": {"input_tokens": 68000}},
    "rate_limits": {
        "five_hour": {"used_percentage": 72, "resets_at": NOW + 4800},
        "seven_day": {"used_percentage": 31, "resets_at": NOW + 300000},
    },
    "prompt_cache": {
        "caching_observed": True,
        "warm": False,
        "recache_tokens_if_cold": 68000,
    },
}


def plain(text):
    return sl.ESCAPES.sub("", text)


class StatusLineTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = os.path.join(os.path.realpath(tmp.name), "demo")
        os.mkdir(self.repo)
        self.git("init", "-q", "-b", "two")
        self.git(
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@t",
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            "x",
        )

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, check=True)

    def show(self, data=None, limit=200, cwd=None):
        data = {**(data or {}), "workspace": {"current_dir": cwd or self.repo}}
        return plain(sl.render(data, limit, NOW)).split("\n")

    def test_everything(self):
        open(os.path.join(self.repo, "new"), "w").close()
        branches = [{"branch": name} for name in ("one", "two", "three")]
        with open(os.path.join(self.repo, ".git", "gh-stack"), "w") as file:
            json.dump({"stacks": [{"branches": branches}]}, file)
        first, second = self.show(FULL)
        self.assertEqual(
            first,
            "demo  ·  \ue0a0 two ?1  ·  stack 2/3  ·  #44 in review  ·  Tidy the parser",
        )
        self.assertEqual(
            second,
            "Opus 5.6 high  ·  ━━━━━━━━━━ 34% 68k  ·  5h 72% resets in 1h 20m"
            "  ·  7d 31%  ·  cache cold, 68k to reload",
        )

    def test_empty_and_null_fields(self):
        nulls = {
            "context_window": {"used_percentage": None, "current_usage": None},
            "pr": None,
        }
        for data in (
            {},
            nulls,
            {"rate_limits": {}, "prompt_cache": {"caching_observed": True}},
        ):
            self.assertEqual(self.show(data)[1], "Claude")

    def test_narrow_windows_fit(self):
        for limit in (30, 50, 76, 100):
            for line in self.show(FULL, limit):
                self.assertLessEqual(sl.width(line), limit)
        self.assertIn("34%", self.show(FULL, 30)[1])

    def test_leaves_room_for_the_pet(self):
        self.assertEqual([sl.usable(n) for n in (99, 100, 150)], [95, 82, 132])

    def test_bad_stack_file(self):
        for content in ("", "[]", '{"stacks": [1]}', '{"stacks": null}'):
            with open(os.path.join(self.repo, ".git", "gh-stack"), "w") as file:
                file.write(content)
            self.assertNotIn("stack", self.show()[0])

    def test_detached_subfolder_and_no_repo(self):
        self.git("checkout", "-q", "--detach")
        os.mkdir(os.path.join(self.repo, "R"))
        self.assertRegex(
            self.show(cwd=os.path.join(self.repo, "R"))[0],
            r"^demo/R  ·  detached \w{7}",
        )
        self.assertEqual(
            self.show(cwd=os.path.expanduser("~"))[0].split("  ·  ")[0], "~"
        )

    def test_worktree_shows_the_repository_name(self):
        path = os.path.join(os.path.dirname(self.repo), "elsewhere")
        self.git("worktree", "add", "-q", "-b", "side", path)
        self.assertEqual(
            self.show(cwd=path)[0], "demo  ·  worktree elsewhere  ·  \ue0a0 side"
        )

    def test_control_characters_are_removed(self):
        self.assertNotIn(
            "\033[2J",
            sl.render({"session_name": "a\033[2Jb", "cwd": self.repo}, 200, NOW),
        )


if __name__ == "__main__":
    unittest.main()
