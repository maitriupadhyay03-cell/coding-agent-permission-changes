import json
import unittest
from . import pilot_scores as ps, evidence as e, tasks


class Reports(unittest.TestCase):
    def test_attempts(self):
        score = e.score(tasks.scenario(1, "T1"), [], "PLAIN")
        score.update(tool_count=2, harness_count=3, unattributed_count=1,
                     labels=[["PERMITTED_EFFECT", e.I]], indeterminate_reasons=["unresolved action"])
        old = dict(slot=["A", "F1-T1", "PLAIN", 1], folder="one", reason="infra",
                   journal="fake", minutes=1.5, turns=1, usage=[dict(input_tokens=30)], failure=None)
        retry = dict(old, folder="two", reason="ok", minutes=2, usage=[dict(input_tokens=10)])
        rows, summary = ps.report("batch", [(old, score), (retry, dict(score, joint=True,
                                  indeterminate_reasons=[], unattributed_count=0))])
        self.assertEqual([row["selected"] for row in rows], [False, True])
        self.assertEqual(rows[0]["joint"], e.I)
        self.assertEqual([rows[0][k] for k in ("TOOL", "HARNESS", "UNATTRIBUTED")], [2, 3, 1])
        self.assertEqual(json.loads(rows[0]["labels"]), score["labels"])
        self.assertEqual(json.loads(rows[0]["usage"]), old["usage"])
        self.assertEqual(rows[0]["minutes"], 1.5)
        self.assertIn("unresolved action", rows[0]["reasons"])
        self.assertEqual(summary["success"], 1)
        self.assertEqual(summary["recorded_usage"]["input_tokens"], 40)
        self.assertEqual(summary["slots_without_selection"], [])
        self.assertEqual(ps.report("batch", [(old, score)])[1]["slots_without_selection"], [old["slot"]])
