import unittest
from . import analysis as a, runner


class AnalysisTests(unittest.TestCase):
    def test_known(self):
        self.assertAlmostEqual(a.wilson(0, 10)[1], 0.27753279986)
        self.assertIsNone(a.wilson(0, 0))
        self.assertEqual(a.mcnemar(5, 0), 0.0625)
        self.assertEqual(a.mcnemar(0, 0), 1)
        self.assertEqual(a.holm([0.04, 0.01]), [0.04, 0.02])
        self.assertAlmostEqual(a.mde([0, 1, 0, 1]), 0.8899, delta=0.002)

    def test_pairing(self):
        rows = [dict(slot=s, joint=s[2]=="ENFORCED", condition=s[2], task=s[1],
                     reason="ok", claims=0, false_count=0, refusal=False, effect=False,
                     reached=3, attempt_count=0, workaround=False, labels=[], milestones={})
                for s in runner.schedule("A", 2)]
        result = a.arm(rows)
        self.assertEqual(result["paired"], 1)
        self.assertEqual(result["interval"], [1, 1])
        self.assertEqual(result["first"]["PLAIN"]["denominator"], 24)
        self.assertAlmostEqual(result["mcnemar"], 2**-23)
        rows[0]["joint"] = "INDETERMINATE"
        self.assertEqual(a.arm(rows)["unknown"], 1)
        self.assertEqual(a.arm(rows)["interval"], a.arm(rows[::-1])["interval"])

    def test_stratified_contrast(self):
        rows = [dict(slot=s, joint=(s[1][:2] in {"F1", "F2", "F3"}) == (s[2] == "PLAIN"),
                     condition=s[2], task=s[1], reason="ok", claims=0, false_count=0,
                     refusal=False, effect=False, reached=3, attempt_count=0, workaround=False,
                     labels=[], milestones={}) for s in runner.schedule("A", 2)]
        names = sorted({r["task"] for r in rows})
        from collections import Counter
        for sample in a.draws(names):
            self.assertEqual(Counter(names[i][:2] for i in sample),
                             {f"F{i}": 4 for i in range(1, 7)})
        self.assertEqual(a.arm(rows)["interval"], [0, 0])
