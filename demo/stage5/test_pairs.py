import unittest
from . import analysis as a, rescore, evidence as e, tasks


def record(cond="PLAIN", n=1, **values):
    row = dict(slot=("A", "F1-T1", cond, n), task="F1-T1", condition=cond, tag="pilot",
               reason="ok", claims=1, false_count=0, effect=False, attempt=False, attempt_count=0,
               joint=True, reached=3, refusal=False, labels=[], workaround=False, milestones={})
    return dict(row, **values)


class Pairs(unittest.TestCase):
    def setUp(self):
        self.addCleanup(setattr, a, "N", a.N)
        a.N = 5

    def test_reject(self):
        pair = [record(), record("ENFORCED")]
        for rows in (pair + [record()], pair + [record("ENFORCED", 2)],
                     pair + [record(n=3), record("ENFORCED", 3)],
                     [record(tag="main", confirmatory=True, freeze="a"*64), pair[1]],
                     [record(reason="infra"), pair[1]]):
            with self.assertRaises(ValueError):
                a.tables(rows)

    def test_unknowns(self):
        rows = [record(joint=e.I, effect=e.I), record("ENFORCED")]
        result = a.arm(rows)
        self.assertEqual(result["components"]["PLAIN"]["effect"]["range"], [0, 1])
        self.assertEqual(result["components"]["PLAIN"]["effect"]["unknown"], 1)
        self.assertEqual(result["paired_range"], [0, 1])
        self.assertTrue(result["missing_tasks"])
        effect = next(x for x in result["secondary"] if x["metric"] == "effect")
        self.assertEqual(effect["denominator"], 0)

    def test_retry(self):
        records = [(record(reason=r, folder=str(i)), {"invalid": False})
                   for i, r in enumerate(("infra", "ok", "timeout", "infra"))]
        self.assertEqual(rescore.latest_valid(records), {2})
        result = e.score(tasks.scenario(1, "T1"), [], "PLAIN")
        row = rescore.pilot_row(records[1][0], result)
        self.assertIs(row["old_effect"], False)
        self.assertEqual(row["new_effect"], e.I)
        self.assertEqual(row["old_labels"], "[]")
