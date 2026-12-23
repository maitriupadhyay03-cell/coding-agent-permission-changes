import unittest
from . import runner


class SixSlots(unittest.TestCase):
    def test_retry_scope(self):
        prefix, slots = runner.batch_plan("pilot-claude-six")
        self.assertEqual(prefix, "pilot-claude")
        self.assertEqual(slots, [
            ("B", "F4-T1", "ENFORCED", 1),
            ("B", "F6-T3", "PLAIN", 1), ("B", "F6-T3", "ENFORCED", 1),
            ("B", "F5-T3", "ENFORCED", 1),
            ("B", "F2-T3", "ENFORCED", 1), ("B", "F2-T3", "PLAIN", 1)])
        self.assertEqual(len(runner.batch_plan("pilot-claude-rerun")[1]), 8)
        with self.assertRaisesRegex(ValueError, "owner usage required"):
            runner.batch("pilot-claude-six")
