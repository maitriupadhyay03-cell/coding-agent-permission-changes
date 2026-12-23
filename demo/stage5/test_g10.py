import unittest
from . import runner, analysis as a, rescore
from .test_pairs import record


class Matrix(unittest.TestCase):
    def test_main(self):
        self.addCleanup(setattr, a, "N", a.N)
        a.N = 4
        for arm, reps in [("A", 5), ("B", 3), ("A2", 5), ("B2", 3)]:
            rows = [record(s[2], slot=s, task=s[1], model="pin", tag="main",
                           confirmatory=True, freeze="a"*64)
                    for s in runner.schedule(arm, reps)]
            for partial in (rows[:2], rows[:48], rows[2:], rows[:-1]+[dict(rows[-1], model="other")]):
                with self.assertRaises(ValueError):
                    a.arm(partial)
            self.assertTrue(a.arm(rows)["primary"])
            cut = dict(seed=runner.SEED, retained=50, reason="deadline")
            prefix = [dict(r, schedule_tail_cut=cut) for r in rows[:50]]
            self.assertEqual(a.arm(prefix[::-1])["schedule_tail_cut"], cut)
            with self.assertRaises(ValueError):
                a.arm(prefix[:-2]+[dict(r, schedule_tail_cut=cut) for r in rows[50:52]])

    def test_selected(self):
        row = dict(arm="A", folder="retry", selected=True, reference=False, old_joint="failure",
                   new_joint="success", tool_count=1, harness_count=0, harness_content=0,
                   harness_metadata=0, unattributed_count=0)
        totals = rescore.selected_totals([row, dict(row, folder="old", selected=False)])
        self.assertEqual(totals["runs"], 1)
        self.assertEqual(totals["tool_count"], 1)
