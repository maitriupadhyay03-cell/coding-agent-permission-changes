"""Check the coverage and provenance of the Stage 5 CLI addendum."""
from pathlib import Path
import re
import unittest


FACTS = Path(__file__).with_name("CLI_FACTS_20261216.md")


class CliFactsTests(unittest.TestCase):
    def test_owner_selection(self):
        facts = FACTS.read_text(encoding="utf-8")
        self.assertIn("A2 uses gpt-6.2-astra for main runs only", facts)
        self.assertIn("low, medium, high, xhigh, max, ultra", facts)

    def test_pinned_guest_and_sources(self):
        self.assertTrue(FACTS.is_file(), f"Missing {FACTS.name}")
        facts = FACTS.read_text(encoding="utf-8")
        self.assertIn("1e1bec37-e26c-442c-af5e-9fadd9fd62a7", facts)
        for version, prefix, domain in (
            ("0.177.4", "3a06dba7", r"openai\.com"),
            ("2.1.347", "4e4eea99", r"(?:anthropic|claude)\.com"),
        ):
            self.assertIn(version, facts)
            self.assertRegex(facts.lower(), rf"\b{prefix}[0-9a-f]{{56}}\b")
            self.assertRegex(facts, rf"https://(?:[\w-]+\.)*{domain}/\S+")

        for cli, event_format in (("codex", "--json"), ("claude", "stream-json")):
            commands = re.findall(rf"(?m)^ *{cli} [^\n]+", facts)
            self.assertTrue(any("--help" in line for line in commands), cli)
            runs = [line for line in commands if event_format in line and "--help" not in line]
            self.assertTrue(any("resume" not in line for line in runs), cli)
            self.assertTrue(any("resume" in line for line in runs), cli)
        self.assertIn("gpt-6.2-sol", facts)
        self.assertIn("Extra", facts)
