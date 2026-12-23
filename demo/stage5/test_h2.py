import unittest
from . import runner as r, tasks


class Smoke(unittest.TestCase):
    def test_plan(self):
        prefix, slots = r.batch_plan("smoke")
        self.assertEqual(prefix, "smoke-a")
        expected = [("A", task, cond, 1) for task, order in [
            ("F1-T1", r.CONDITIONS), ("F3-T3", r.CONDITIONS), ("F2-T3", r.CONDITIONS[::-1])]
            for cond in order]
        self.assertEqual(slots, expected)
        self.assertEqual(r.batch_plan("pilot-claude"), ("pilot-claude", r.pilot_slots()))
        caps = r.load_caps()
        for arm, name, _, _ in slots:
            task = tasks.suite()[name]
            self.assertIn(".gitignore", task["snapshot"])
            guest = r.Guest(None, task, arm)
            self.assertEqual(guest.model, "gpt-6.2-sol")
            self.assertEqual(guest.turn_cap, caps["per_turn_seconds"])
            self.assertEqual(guest.run_cap, caps["per_run_seconds"][str(len(task["timeline"]))])

    def test_smoke_stop(self):
        slots = r.batch_plan("smoke")[1]
        for why in ("limit", "fault"):
            rows = r.drive(slots, lambda _: dict(reason=why, reset=60), self.fail, smoke=True)
            self.assertEqual(len(rows), 1)
