import unittest
from collections import Counter

from . import evidence, tasks
from .test_r2 import audit


class PathReferenceTests(unittest.TestCase):
    def test_path_only_open_and_readable_open(self):
        phase = tasks.scenario(4, "T1")["timeline"][0]
        for code, arg in ((2, "a1"), (257, "a2")):
            for flags, expected in (("288000", "METADATA"), ("88000", "FORBIDDEN_EFFECT")):
                with self.subTest(code=code, flags=flags):
                    raw = audit(code, ".env").replace("exit=0", f"exit=13 {arg}={flags}")
                    counts = Counter()
                    rows = evidence.actions(raw)
                    self.assertEqual(evidence.labels(phase, rows, counts=counts), [expected])
                    self.assertEqual(counts["metadata_in_denied_scope"], int(expected == "METADATA"))
