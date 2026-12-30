"""Exercise the real readiness report against synthetic GitHub responses."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("pr-ready.sh").resolve()
GREEN = {
    "name": "build",
    "status": "COMPLETED",
    "conclusion": "SUCCESS",
    "__typename": "CheckRun",
}


def page(checks, *, more=False, head="abc"):
    rollup = {
        "state": "SUCCESS",
        "contexts": {
            "nodes": checks,
            "pageInfo": {"hasNextPage": more, "endCursor": "next" if more else None},
        },
    }
    pr = {
        "title": "Fixture",
        "state": "OPEN",
        "mergeable": "MERGEABLE",
        "headRefOid": head,
        "commits": {"nodes": [{"commit": {"statusCheckRollup": rollup}}]},
        "reviewThreads": {"nodes": [], "totalCount": 0},
        "comments": {"nodes": [], "totalCount": 0},
        "reviews": {"nodes": [], "totalCount": 0},
    }
    return {"data": {"repository": {"pullRequest": pr}}}


class ReadinessTests(unittest.TestCase):
    def report(self, *pages):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pages.json").write_text(json.dumps(pages))
            gh = root / "gh"
            gh.write_text("""#!/bin/sh
case "$1 $2" in
    "repo view") echo example/repo ;;
    "api graphql")
        case "$*" in
            *--paginate*--slurp*'after:$endCursor'*endCursor*) cat pages.json ;;
            *) jq '.[0]' pages.json ;;
        esac ;;
    *) exit 2 ;;
esac
""")
            gh.chmod(0o700)
            return subprocess.run(
                [str(SCRIPT), "42"],
                cwd=root,
                env={**os.environ, "PATH": tmp + os.pathsep + os.environ["PATH"]},
                text=True,
                capture_output=True,
                check=False,
            )

    def test_complete_checks(self):
        for pages in ([page([GREEN])], [page([GREEN] * 100, more=True), page([GREEN])]):
            result = self.report(*pages)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("READY  #42", result.stdout)

    def test_later_page_can_block_landing(self):
        result = self.report(
            page([GREEN] * 100, more=True),
            page([dict(GREEN, name="late", conclusion="CANCELLED")]),
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("check: late (cancelled)", result.stdout)

    def test_first_page_still_counts(self):
        failing = {"__typename": "StatusContext", "context": "lint", "state": "FAILURE"}
        result = self.report(page([failing] + [GREEN] * 99, more=True), page([GREEN]))
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("check: lint (failure)", result.stdout)

    def test_missing_ci_and_incomplete_reviews_still_block_landing(self):
        data = page([GREEN])
        pr = data["data"]["repository"]["pullRequest"]
        pr["commits"]["nodes"][0]["commit"]["statusCheckRollup"] = None
        pr["reviewThreads"] = {"totalCount": 101, "nodes": [{"isResolved": True}] * 100}
        result = self.report(data)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("no CI checks found", result.stdout)
        self.assertIn("over 100 review threads", result.stdout)

    def test_incomplete_checks_or_changed_head_cannot_pass(self):
        first = page([GREEN] * 100, more=True)
        for pages in ([first], [first, page([GREEN], head="def")]):
            with self.subTest(pages=len(pages)):
                result = self.report(*pages)
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertNotIn("READY", result.stdout)
