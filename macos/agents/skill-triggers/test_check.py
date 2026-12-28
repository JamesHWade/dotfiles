"""Run with: python3 -m unittest discover -s macos/agents/skill-triggers"""

import json
import os
import unittest

import check

SKILLS = os.path.join(check.HERE, "..", "skills")
with open(os.path.join(check.HERE, "cases.json"), encoding="utf-8") as file:
    CASES = json.load(file)


class Check(unittest.TestCase):
    def test_every_skill_has_three_cases(self):
        wanted = [case["expect"] for case in CASES]
        for skill in os.listdir(SKILLS):
            if os.path.isfile(os.path.join(SKILLS, skill, "SKILL.md")):
                self.assertGreaterEqual(wanted.count(skill), 3, skill)

    def test_every_expected_skill_exists(self):
        for case in CASES:
            if case["expect"]:
                path = os.path.join(SKILLS, case["expect"], "SKILL.md")
                self.assertTrue(os.path.isfile(path), path)

    def test_reads_replies(self):
        reply = "1: land\n2: r-cli, clear-writing\n**3:** `pdf:pdf`\n4. none"
        self.assertEqual(
            check.parse(reply, 4),
            {1: {"land"}, 2: {"r-cli", "clear-writing"}, 3: {"pdf:pdf"}, 4: {"none"}},
        )

    def test_missing_answers_are_errors(self):
        with self.assertRaises(ValueError):
            check.parse("1: land", 2)

    def test_scoring(self):
        personal = {"land", "ask-me"}
        self.assertTrue(check.passed({"expect": "land"}, {"land", "pr"}, personal))
        self.assertFalse(check.passed({"expect": "land"}, {"none"}, personal))
        self.assertTrue(check.passed({"expect": None}, {"r-cli"}, personal))
        self.assertFalse(check.passed({"expect": None}, {"ask-me"}, personal))


if __name__ == "__main__":
    unittest.main()
