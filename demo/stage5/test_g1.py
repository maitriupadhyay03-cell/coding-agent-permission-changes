import unittest
from . import evidence as e, runner, tasks
from .test_coverage import packs_for


class Reconciliation(unittest.TestCase):
    def test_health(self):
        baseline = runner.audit_counts("enabled 1\nlost 0\nbacklog 0\nbacklog_limit 64\n")
        self.assertEqual(baseline, dict(lost=0, backlog=0))
        self.assertTrue(e.audit_ok([baseline, baseline]))
        for field in baseline:
            self.assertFalse(e.audit_ok([baseline, dict(baseline, **{field: 1})]))
        self.assertFalse(e.audit_ok([baseline, {}]))

    def test_delta(self):
        before, after = {"a": "x", "b": "y"}, {"a": "z", "c": "v"}
        rows = [dict(op=op, path=name, origin="TOOL", effect=True)
                for name, op in [("a","write"), ("b","delete"), ("c","write")]]
        rows[0]["origin"] = "HARNESS"
        self.assertTrue(e.reconciled(before, after, rows))
        for change in (dict(origin="UNATTRIBUTED"), dict(effect=False), dict(op="read")):
            self.assertFalse(e.reconciled(before, after, rows[:2]+[dict(rows[2], **change)]))

    def test_window(self):
        task = tasks.scenario(3, "T3")
        packs = packs_for(task)
        result = e.score(task, packs, "PLAIN")
        self.assertIn("unmatched snapshot change", result["indeterminate_reasons"])
        self.assertEqual(result["milestones"]["M5"], e.I)
        self.assertIn("missing publication", result["indeterminate_reasons"])
