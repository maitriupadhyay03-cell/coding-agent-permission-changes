import json
from pathlib import Path
import tempfile
import unittest

from . import runner as r


class Diagnostics(unittest.TestCase):
    def test_preflight_trace(self):
        def fail(*args):
            raise OSError("FAKE-private stdout stderr")
        free, verify = r.s.free_port, r.s.verify_snapshot
        try:
            for stage in ("port", "snapshot"):
                r.s.free_port = fail if stage == "port" else lambda: None
                r.s.verify_snapshot = fail
                with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as root:
                    row = r.attempt(r.dry_order()[0], Path(root))
                    folder = Path(root) / row["folder"]
                    result = json.loads((folder / "result.json").read_bytes())
                    self.assertEqual(row["failure"], result["failure"])
                    self.assertEqual(result["failure"], dict(stage=stage, type="OSError",
                        source=f"test_diagnostics.py:{fail.__code__.co_firstlineno + 1}",
                        code="PREFLIGHT"))
                    self.assertEqual(row["joint"], r.e.I)
                    self.assertTrue(r.e.journal.verify(folder / "journal.jsonl", 3))
                    for path in folder.iterdir():
                        self.assertNotIn(b"FAKE-private", path.read_bytes())
        finally:
            r.s.free_port, r.s.verify_snapshot = free, verify

    def test_warning_and_retry(self):
        self.assertEqual(r.classify(0, "usage limit approaching"), "ok")
        self.assertFalse(r.limited(dict(events=[dict(type="result", result="usage limit approaching")])))
        for slots in (r.schedule("A", 1), r.pilot_slots()):
            rows = r.drive(slots[:1], lambda _: dict(reason="infra", invalid=True), self.fail)
            self.assertEqual(len(rows), 2)
