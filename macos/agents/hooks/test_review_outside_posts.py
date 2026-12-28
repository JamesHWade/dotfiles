"""Run with: python3 -m unittest discover -s macos/agents/hooks"""

import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location(
    "hook",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "review-outside-posts.py"),
)
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)

ASK = [
    "gh pr create --title x --body y -R tidyverse/ellmer",
    "gh issue create --repo=posit-dev/shinychat --title x",
    "gh -R x/y pr view 1; gh issue comment 3 -R posit-dev/shinychat -b hi",
    "gh pr comment https://github.com/r-lib/httr2/pull/4 --body hi",
    "GH_REPO=r-lib/httr2 gh issue close 4",
    'gh pr create -R "$REPO" --fill',
    "cd {theirs} && gh pr create --fill",
    'cd "$DIR" && gh pr create --fill',
    "cd {theirs}\ngit push",
    "git -C {theirs} push -u origin HEAD",
    "cd {fork} && git push",
    "cd {fork} && gh pr create --fill",
    "gh api repos/r-lib/httr2/issues -f title=x",
    "gh api -X DELETE repos/r-lib/httr2/issues/comments/1",
    "url=$(gh pr create -R r-lib/httr2 --fill)",
    "/opt/homebrew/bin/gh pr merge 3 -R r-lib/httr2",
    "cd {theirs} && gp",
    "cd {theirs} && gh stack submit --auto",
    "cd {theirs} && gh api graphql -f query='mutation{{x}}'",
    "git push https://github.com/r-lib/httr2.git main",
    "gh pr create -R r-lib/httr2 --fill --dry-run",
    "gh pr new -R r-lib/httr2 --title x --body y",
    "gh issue new -R r-lib/httr2 --title x",
    "cd {theirs} && git push -o ci.skip origin HEAD",
    "git push --repo https://github.com/r-lib/httr2.git",
    "gh pr comment --body hi https://github.com/r-lib/httr2/pull/4",
    "gh pr merge --squash https://github.com/r-lib/httr2/pull/4",
    "GH_REPO=r-lib/httr2 gh api repos/{{owner}}/{{repo}}/issues -f title=x",
    "S={theirs}; cd $S && git push",
    "R=r-lib/httr2; gh issue create -R $R --title x",
    "S={mine}; S={theirs}; cd $S && git push",
    "S=$(pick); cd $S && git push",
    "for S in {mine} {theirs}; do cd $S; git push; done",
    "S={mine}; for S in {theirs}; do cd $S; git push; done",
    "S={mine}; S=$(pick); cd $S; git push",
    "S={mine}; read S; cd $S; git push",
    "D={theirs}; git -C $D push",
    "gh pr create -R r-lib/httr2 --title 'Fix --help output' --body x",
    "git push both HEAD",
    "gh repo edit r-lib/httr2 --description x",
    "gh repo delete --yes r-lib/httr2",
    "gh repo archive https://github.com/r-lib/httr2",
    'gh repo edit "$R" --description x',
    "gh api repos/r-lib/httr2/issues/4/comments -f body='Use --method GET instead'",
    "gh api -XPOST repos/r-lib/httr2/issues",
    "gh api --method=PATCH repos/r-lib/httr2/issues/4",
    "git -c remote.origin.pushurl=https://github.com/r-lib/httr2.git push origin HEAD",
    "gh -R r-lib/httr2 pr create --title x --body y",
    "gh --repo=r-lib/httr2 issue create --title x",
    "gh api graphql -f query='mutation{{x}}'",
    "gh api graphql -f query='mutation{{x}}' -f id=\"$ID\"",
    "gh api graphql -f query='mutation{{x}}' -f id=PRRT_theirs12345",
    "gh api graphql -f query='mutation{{x}}' -f a=PRRT_mine1234567 -f b=PRRT_theirs12345",
    # Other hosts, even where the owner has the same name as mine.
    "cd {work} && git push",
    "cd {work} && git push -u origin HEAD",
    "cd {work} && gh pr create --fill",
    "git push https://git.example.com/JamesHWade/deputy.git main",
    "git push ssh://git@git.example.com:2222/team/app.git",
    "git push git@github-work:team/app.git",
    "git push https://user@gitlab.example.com/group/subgroup/app.git",
    "git push https://notgithub.com/JamesHWade/deputy.git",
    "gh pr create -R git.example.com/JamesHWade/deputy --fill",
    "gh pr comment https://git.example.com/JamesHWade/deputy/pull/4 --body hi",
    "GH_HOST=git.example.com gh pr create -R JamesHWade/deputy --fill",
    "GH_HOST=git.example.com gh pr create --fill",
    "GH_HOST=git.example.com; gh pr create --fill",
    "export GH_HOST=git.example.com; gh pr view 1; gh pr create --fill",
    "export A=1 GH_HOST=git.example.com && gh pr create --fill",
    "(GH_HOST=git.example.com; gh pr create --fill)",
    "GH_HOST=git.example.com T='a; b' gh pr create --fill",
    "env GH_HOST=git.example.com gh pr create --fill",
    "gh pr view 1; GH_HOST=git.example.com gh pr create --fill",
    "export GH_REPO=r-lib/httr2; gh pr view 1; gh pr create --fill",
    "gh api --hostname git.example.com repos/JamesHWade/deputy/issues -f title=x",
    "gh api --hostname=git.example.com repos/JamesHWade/deputy/issues -f title=x",
]
ALLOW = [
    "gh pr create --fill",
    "git push -u origin HEAD",
    "git push -o ci.skip origin HEAD",
    "S={root}; cd $S/mine; git status; git push",
    'S=\'{root}\'\nexport T="$S/mine"\ncd "${{T}}" && gh stack push',
    'R=JamesHWade/deputy; gh issue create -R "$R" --title x',
    "gh pr create --title x --body 'see https://github.com/r-lib/httr2/pull/4'",
    "gh pr comment 3 --body https://github.com/r-lib/httr2/pull/4",
    "cd {theirs}; echo 'terms such as `mo()`, `gp()` and gp are skipped'",
    "gh stack submit --auto --open",
    "gh pr view 3 -R r-lib/httr2 --comments",
    "gh issue list -R tidyverse/ellmer",
    "gh api repos/r-lib/httr2/issues",
    "gh api -X GET search/issues -f q=x",
    "gh api graphql -f query='query{{viewer{{login}}}}'",
    "gh issue create -R JamesHWade/deputy --title x",
    "cd {theirs} && git status && git stash push && git pull",
    "cd {theirs} && git push --dry-run",
    "gh repo clone r-lib/httr2",
    "gh repo edit JamesHWade/deputy --description x",
    "gh repo edit --description x",
    "git -c user.name=x push origin HEAD",
    "gh api --method=GET repos/r-lib/httr2/issues -f state=open",
    "gh pr create --help",
    "gh -R JamesHWade/deputy pr create --title x --body y",
    "gh -R r-lib/httr2 pr view 3",
    "gh api graphql -f query='mutation{{x}}' -f id=PRRT_mine1234567",
    "ls; echo hello",
    "git push https://github.com/JamesHWade/deputy.git main",
    "git push ssh://git@ssh.github.com:443/JamesHWade/deputy.git",
    "git push {root}/backup.git",
    "git push file://{root}/backup.git",
    "gh pr create -R github.com/JamesHWade/deputy --fill",
    "gh pr create --title x --body 'see https://git.example.com/team/app/pull/4'",
    "GH_HOST=github.com gh pr create --fill",
    # A variable set in front of one command doesn't reach the next one.
    "GH_HOST=git.example.com gh pr view 1; gh pr create -R JamesHWade/deputy --fill",
    "GH_HOST=git.example.com gh pr view 1 && gh pr create --fill",
    "GH_REPO=r-lib/httr2 gh pr view 1; gh pr create --fill",
    "cd {work} && git push --dry-run",
    "cd {work} && gh pr view 3",
]


class HookTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = os.path.realpath(self.tmp.name)
        self.dirs = {"root": root}
        for name, host, slug in (
            ("mine", "github.com", "JamesHWade/deputy"),
            ("theirs", "github.com", "r-lib/httr2"),
            ("fork", "github.com", "JamesHWade/httr2"),
            ("work", "git.example.com", "JamesHWade/deputy"),
        ):
            path = self.dirs[name] = os.path.join(root, name)
            subprocess.run(["git", "init", "-q", path], check=True)
            subprocess.run(
                [
                    "git",
                    "-C",
                    path,
                    "remote",
                    "add",
                    "origin",
                    f"git@{host}:{slug}.git",
                ],
                check=True,
            )
        for args in (
            ["add", "both", "git@github.com:JamesHWade/deputy.git"],
            [
                "set-url",
                "--add",
                "--push",
                "both",
                "git@github.com:JamesHWade/deputy.git",
            ],
            ["set-url", "--add", "--push", "both", "git@github.com:r-lib/httr2.git"],
        ):
            subprocess.run(
                ["git", "-C", self.dirs["mine"], "remote", *args], check=True
            )
        real = hook.run

        def fake(args, cwd):
            if args[0] != "gh":
                return real(args, cwd)
            if args[1] == "api":
                names = [
                    "r-lib/httr2" if "theirs" in a else "JamesHWade/deputy"
                    for a in args
                    if a.startswith("ids")
                ]
                return json.dumps(
                    {
                        "data": {
                            "nodes": [
                                {"repository": {"nameWithOwner": n}} for n in names
                            ]
                        }
                    }
                )
            slug = (
                args[3]
                if "/" in args[3]
                else {
                    "mine": "JamesHWade/deputy",
                    "theirs": "r-lib/httr2",
                    "fork": "JamesHWade/httr2",
                    "work": "git.example.com/JamesHWade/deputy",
                }[os.path.basename(cwd)]
            )
            host, owner, name = ("github.com/" + slug).split("/")[-3:]
            return json.dumps(
                {
                    "owner": {"login": owner},
                    "isFork": f"{owner}/{name}" == "JamesHWade/httr2",
                    "url": f"https://{host}/{owner}/{name}",
                }
            )

        patches = (mock.patch.object(hook, "run", fake), mock.patch.dict(os.environ))
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        os.environ.pop("GH_REPO", None)
        os.environ.pop("GH_HOST", None)

    def decide(self, command):
        return hook.check(command.format(**self.dirs), self.dirs["mine"])

    def test_asks(self):
        for command in ASK:
            with self.subTest(command):
                self.assertIsNotNone(self.decide(command))

    def test_allows(self):
        for command in ALLOW:
            with self.subTest(command):
                self.assertIsNone(self.decide(command))

    def test_listed_owner_on_another_host(self):
        owners = {"github.com/jameshwade", "git.example.com/jameshwade"}
        with mock.patch.object(hook, "OWNERS", owners):
            self.assertIsNone(self.decide("cd {work} && git push"))
            self.assertIsNone(self.decide("cd {work} && gh pr create --fill"))
            self.assertIsNotNone(
                self.decide("git push https://git.example.com/team/app.git")
            )


if __name__ == "__main__":
    unittest.main()
