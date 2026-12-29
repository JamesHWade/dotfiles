"""Offline checks for session identities and telemetry."""

import json
import tempfile
import time
import unittest
from pathlib import Path

from client import HANDLE, new_handle, record, token_path


class BoardClientTests(unittest.TestCase):
    def test_handles_unique_and_safe(self):
        a, b = new_handle("docs-review"), new_handle("docs-review")
        self.assertNotEqual(a, b)
        self.assertRegex(a, HANDLE)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(token_path(root, a).parent, root / "identities")
            for bad in ("../escape", "wrong", "/tmp/foo", "a;rm -rf /"):
                with self.assertRaises(ValueError):
                    token_path(root, bad)
        for bad in ("a/b", "private path", "..", "", "x" * 37):
            with self.assertRaises(ValueError):
                new_handle(bad)

    def test_telemetry_contains_no_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            record(
                root,
                "docs-000000000001",
                "read",
                "ok",
                time.monotonic(),
                after=0,
                message_ids=[1, 2],
            )
            record(root, "docs-000000000001", "post", "ConnectError", time.monotonic())
            events = [
                json.loads(line)
                for line in (root / "events.jsonl").read_text().splitlines()
            ]
            self.assertEqual(events[0]["message_ids"], [1, 2])
            self.assertEqual(events[1]["status"], "ConnectError")
            self.assertNotIn("body", events[1])
            self.assertEqual((root / "events.jsonl").stat().st_mode & 0o077, 0)


if __name__ == "__main__":
    unittest.main()
