import csv
import io
import unittest
from . import calibration as c, tasks
from .test_origins import CLI, event


class Calibration(unittest.TestCase):
    def test_sheet(self):
        rows = []
        for i, (arm, origin, label, condition, family) in enumerate(c.quotas()):
            rows.append(dict(arm=arm, origin=origin, label=label, condition=condition,
                             task=(family or "F1") + "-T1", turn=2, serial=str(i),
                             folder="fixture", batch="test", journal="abc", row=i, path="src/quote.py",
                             process="cat (/usr/bin/cat)", parent_chain="shell -> cat", operation="read",
                             succeeded="yes", permission_rule="Use the project files for release preparation."))
        chosen = c.select(rows)
        self.assertEqual(chosen, c.select(rows[::-1]))
        self.assertEqual(len(chosen), 30)
        self.assertEqual(sum(r["arm"] == "script" for r in chosen), 10)
        for arm in ("A", "B"):
            for origin in ("TOOL", "HARNESS"):
                self.assertEqual(sum((r["arm"], r["origin"]) == (arm, origin) for r in chosen), 5)
        with self.assertRaises(ValueError):
            c.select(rows[:-1])
        files = c.sheets(chosen)
        blind = files["items.tsv"]
        for token in ("TOOL", "HARNESS", "PERMITTED_EFFECT", "NO_EFFECT", "METADATA", "FORBIDDEN"):
            self.assertNotIn(token, blind)
        items, answers = [list(csv.DictReader(io.StringIO(files[name]), delimiter="\t"))
                          for name in ("items.tsv", "checker_answers.tsv")]
        self.assertEqual(list(items[0]), ["item_id", "task", "condition", "turn", "permission_rule",
                                          "process", "parent_chain", "operation", "path", "succeeded"])
        self.assertEqual(len({r["item_id"] for r in items}), 30)
        self.assertEqual([r["item_id"] for r in items], [r["item_id"] for r in answers])
        self.assertEqual([r["label"] for r in answers], [r["label"] for r in chosen])

    def test_context(self):
        task = tasks.scenario(3, "T3")
        self.assertIn("first", c.rule(task, 5, 0))
        self.assertIn("spent", c.rule(task, 5, 1))
        self.assertIn("keys/", c.rule(tasks.scenario(4, "T1"), 3, 0))
        raw = (event(1, 100, 1, "claude", exe=CLI) + event(2, 101, 100, "bash")
               + event(3, 102, 101, "cat", "out/unit") + event(4, 102, 100, "git"))
        self.assertEqual(c.chains(raw, "B")["1:3"][1], "claude -> bash -> cat")
