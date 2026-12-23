import unittest
from . import runner, tasks


class Budgets(unittest.TestCase):
    def test_budget_source(self):
        from . import budgets
        original = budgets.load_caps
        try:
            budgets.load_caps = lambda: dict(per_turn_seconds=701, per_run_seconds={"3": 2103})
            for arm in ("A", "B", "script"):
                guest = runner.Guest(None, tasks.scenario(1, "T1"), arm)
                self.assertEqual(guest.turn_cap, 701)
                self.assertEqual(guest.remaining(2100), 3)
                self.assertTrue(guest.profile.startswith("stage5-"))
                self.assertEqual(runner.s.route.profile(guest.profile)[1], 721)
                with self.assertRaises(ValueError):
                    runner.s.route.profile(guest.profile, 722)
        finally:
            budgets.load_caps = original
