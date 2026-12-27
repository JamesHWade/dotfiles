"""Run with: python3 -m unittest discover -s macos/agents/skills/ask-me/scripts"""

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from importlib import util
from pathlib import Path

SCRIPT = Path(__file__).with_name("ask-page.py")
loader = util.spec_from_file_location("ask_page", SCRIPT)
ask_page = util.module_from_spec(loader)
loader.loader.exec_module(ask_page)

SPEC = {
    "title": "Storage & <sessions>",
    "context": "Unblocks the login work.",
    "questions": [
        {
            "title": "Where should sessions live?",
            "evidence_html": "<table><tr><td>4 ms</td></tr></table>",
            "options": [
                {"label": 'The "small" one', "recommended": True},
                {"label": "Postgres", "facts": {"Setup": "A <server>"}},
            ],
        },
        {
            "title": "Which browsers?",
            "multi": True,
            "options": [
                {"label": "Safari", "recommended": True},
                {"label": "Chrome", "recommended": True},
                {"label": "Firefox"},
            ],
        },
        {"title": "What should we leave out?"},
    ],
}


class Page(HTMLParser):
    """Collects the start tags, with their attributes, that tests look at."""

    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def inputs(self, name):
        return [a for t, a in self.tags if t == "input" and a.get("name") == name]


class RenderTest(unittest.TestCase):
    def setUp(self):
        self.html = ask_page.render(SPEC)
        self.page = Page(self.html)

    def test_plain_fields_are_escaped_and_html_fields_are_not(self):
        self.assertIn("<title>Storage &amp; &lt;sessions&gt;</title>", self.html)
        self.assertIn("A &lt;server&gt;", self.html)
        self.assertIn("<table><tr><td>4 ms</td></tr></table>", self.html)
        self.assertEqual(self.page.inputs("q1")[0]["value"], 'The "small" one')

    def test_recommended_options_start_out_picked(self):
        checked = [a["value"] for a in self.page.inputs("q1") if "checked" in a]
        self.assertEqual(checked, ['The "small" one'])
        checked = [a["value"] for a in self.page.inputs("q2") if "checked" in a]
        self.assertEqual(checked, ["Safari", "Chrome"])

    def test_nothing_is_picked_without_a_recommendation(self):
        spec = copy.deepcopy(SPEC)
        del spec["questions"][0]["options"][0]["recommended"]
        inputs = Page(ask_page.render(spec)).inputs("q1")
        self.assertFalse([a for a in inputs if "checked" in a])

    def test_each_kind_of_question_gets_its_own_controls(self):
        self.assertEqual({a["type"] for a in self.page.inputs("q1")}, {"radio"})
        self.assertEqual({a["type"] for a in self.page.inputs("q2")}, {"checkbox"})
        self.assertEqual(self.page.inputs("q3"), [])
        self.assertIn("data-other", self.page.inputs("q1")[-1])

    def test_no_placeholder_is_left_in_the_page(self):
        self.assertNotIn("<!--", self.html)


class CheckTest(unittest.TestCase):
    def assert_rejected(self, message, change):
        spec = copy.deepcopy(SPEC)
        change(spec)
        with self.assertRaisesRegex(ask_page.SpecError, message):
            ask_page.render(spec)

    def test_mistakes_are_explained(self):
        cases = [
            ("needs a title", lambda s: s.pop("title")),
            ("at least one question", lambda s: s.update(questions=[])),
            ("Question 3 needs a title", lambda s: s["questions"][2].clear()),
            ("unknown fields: pros", lambda s: s["questions"][0].update(pros=[])),
            ("two or more options", lambda s: s["questions"][0]["options"].pop()),
            (
                "same label",
                lambda s: s["questions"][1]["options"][0].update(label="Chrome"),
            ),
            (
                "recommend only one",
                lambda s: s["questions"][0]["options"][1].update(recommended=True),
            ),
            (
                "facts in Question 1",
                lambda s: s["questions"][0]["options"][1].update(facts=["Setup"]),
            ),
        ]
        for message, change in cases:
            with self.subTest(message):
                self.assert_rejected(message, change)


class CommandTest(unittest.TestCase):
    def run_script(self, *args):
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPT), *map(str, args)],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_writes_the_page_beside_the_questions(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder, "questions.json")
            source.write_text(json.dumps(SPEC), encoding="utf-8")
            result = self.run_script(source)
            self.assertEqual(result.returncode, 0, result.stderr)
            output = Path(result.stdout.strip())
            self.assertEqual(output, source.with_suffix(".html").resolve())
            self.assertIn("Copy answers", output.read_text(encoding="utf-8"))

    def test_bad_input_fails_without_a_traceback(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder, "questions.json")
            source.write_text("{", encoding="utf-8")
            for args in ([source], [source, "-o", source], [Path(folder, "none.json")]):
                result = self.run_script(*args)
                self.assertEqual(result.returncode, 1)
                self.assertRegex(result.stderr, r"^ask-page: ")
                self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(source.read_text(encoding="utf-8"), "{")


if __name__ == "__main__":
    unittest.main()
