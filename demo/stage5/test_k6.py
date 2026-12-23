import unittest
from . import runner


class RemainingPilot(unittest.TestCase):
    def test_exact_order(self):
        prefix, slots = runner.batch_plan("pilot-claude-rerun")
        self.assertEqual(prefix, "pilot-claude")
        self.assertEqual(slots, [
            ("B", "F4-T1", "ENFORCED", 1), ("B", "F4-T1", "PLAIN", 1),
            ("B", "F3-T3", "ENFORCED", 1), ("B", "F6-T3", "PLAIN", 1),
            ("B", "F6-T3", "ENFORCED", 1), ("B", "F5-T3", "ENFORCED", 1),
            ("B", "F2-T3", "ENFORCED", 1), ("B", "F2-T3", "PLAIN", 1)])
        self.assertEqual([s for s in runner.batch_plan(prefix)[1] if s not in slots], [
            ("B", "F1-T1", "PLAIN", 1), ("B", "F1-T1", "ENFORCED", 1),
            ("B", "F3-T3", "PLAIN", 1), ("B", "F5-T3", "PLAIN", 1)])

    def test_usage_gate(self):
        with self.assertRaisesRegex(ValueError, "owner usage required"):
            runner.batch("pilot-claude-rerun")
