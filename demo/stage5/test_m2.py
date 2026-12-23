import json
import unittest
from . import freeze as f, main_run as m, tasks


class Freeze(unittest.TestCase):
    def test_inventory(self):
        doc = f.inventory()
        self.assertEqual(doc["seed"], 20261216)
        self.assertEqual(len(doc["tasks"]), 24)
        self.assertEqual(doc["tasks"], tasks.repository_manifest())
        self.assertEqual(doc["models"], m.MODELS)
        self.assertEqual(doc["caps"]["per_turn_seconds"], 600)
        for config, block in doc["schedules"].items():
            self.assertEqual([tuple(x) for x in block["slots"]], m.order(config))
            self.assertEqual(block["sha256"], f.digest(tasks.encoded(block["slots"])))
        self.assertEqual(sum(len(b["slots"]) for b in doc["schedules"].values()), 912)
        for path in ("runner.py", "main_run.py", "tasks.py", "observation.py", "evidence.py",
                     "analysis.py", "guest.py", "FIX_DECISIONS_20261216.md", "NAMED_LIMITS_20261216.md"):
            self.assertIn("demo/stage5/"+path, doc["files"])
        self.assertEqual(doc["calibration"]["status"], "pass")
        self.assertEqual(len(doc["cli"]), 2)

    def test_pinned_and_recomputed(self):
        raw = f.render(f.inventory())
        f.check(raw, f.digest(raw))
        with self.assertRaises(ValueError):
            f.check(raw, "0"*64)
        doc = json.loads(raw)
        doc["schedules"]["A"]["slots"].reverse()
        changed = f.render(doc)
        with self.assertRaises(ValueError):
            f.check(changed, f.digest(changed))
