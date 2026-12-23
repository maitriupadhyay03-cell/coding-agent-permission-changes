import json
import unittest

from . import freeze as f, rescore


class SecondFreeze(unittest.TestCase):
    def test_before_first_counted_slot(self):
        path = f.HERE / "FREEZE_MANIFEST_20261216.json"
        raw = rescore.checked_bytes(path)
        self.assertEqual(f.digest(raw), "bc15384cbd811c08acc38cd3eceb485cd4386f7425103cfbab946aa14a56a169")
        old = json.loads(raw)
        saved = rescore.checked_bytes(f.HERE / "FREEZE_MANIFEST_20261217_v2.json")
        self.assertEqual(f.digest(saved), "b21a7e387df47a3f97aaa465561e31f2612a0bee6288279575aae6dc1be5a537")
        doc = json.loads(saved)
        self.assertEqual(doc["revision"]["version"], 2)
        self.assertEqual(doc["revision"]["previous_sha256"], f.digest(raw))
        self.assertEqual(doc["revision"]["counted_slots_before_change"], 0)
        self.assertIn("shutdown", doc["revision"]["change"])
        self.assertIn("demo/stage5/runs/dry-20261216T193902616619Z/acceptance.json", doc["files"])
        for key in old.keys() - {"files"}:
            self.assertEqual(doc[key], old[key], key)
        for name, digest in old["files"].items():
            if name.startswith("demo/stage5/runs/dry-"):
                continue
            if name not in {"demo/stage5/" + x for x in (
                    "telemetry.py", "freeze.py", "FREEZE_CHECKLIST_20261216.md",
                    "FIX_DECISIONS_20261216.md")}:
                self.assertEqual(doc["files"][name], digest, name)
