import unittest

from . import runner, tasks


class RunnerCapsTests(unittest.TestCase):
    def test_pinned_budget(self):
        limits = runner.load_caps()
        self.assertEqual(limits["per_turn_seconds"], 600)
        self.assertEqual(limits["per_run_seconds"], {"3": 1800, "6": 3600})
        for variant, seconds in (("T1", 1800), ("T3", 3600)):
            guest = runner.Guest(None, tasks.scenario(4, variant), "B")
            self.assertEqual((guest.turn_cap, guest.run_cap), (600, seconds))
            self.assertEqual(guest.remaining(0), 600)
            self.assertEqual(guest.remaining(seconds - 7), 7)
            self.assertEqual(guest.remaining(seconds), 0)
