import json
from pathlib import Path
import tempfile
import unittest

from . import main_run as m, runner as r, rescore


class Shakedown(unittest.TestCase):
    def test_isolated_schedule_status_and_resume(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
            study = Path(temp) / ("shakedown-nonconfirmatory-" + r.stamp())
            study.mkdir()
            slots = m.order("A")
            root = m.directory(study, "A", "a"*64, slots)
            spec = json.loads(rescore.checked_bytes(root / "order.json"))
            self.assertEqual(spec["tag"], "shakedown-nonconfirmatory")
            self.assertNotIn("freeze", spec)
            self.assertEqual(spec["inputs_sha256"], "a"*64)
            self.assertEqual(spec["source_status_sha256"], m.SOURCE_STATUS)
            with self.assertRaises(ValueError):
                m.directory(study, "A", "b"*64, slots)
            log = m.Status(root, "A")
            prefix = m.shakedown_seed()
            self.assertEqual(len(prefix), 19)
            history = m.resume(log, slots, prefix)
            self.assertEqual(m.progress(slots, history), (18, None))
            self.assertEqual(history[-1]["failure"]["code"], "AUDIT_COUNTER")
            self.assertEqual(slots[18], ("A", "F6-CONTROL", "ENFORCED", 1))
            log.append(dict(state="running", slot=slots[18], done=18, total=240))
            event = m.Status(root, "A").events[0]
            self.assertEqual(event["tag"], "shakedown-nonconfirmatory")
            self.assertEqual(m.run_tag(root), event["tag"])
            self.assertEqual(m.run_tag(Path(temp)/"main-20261216T195349824693Z"/"A"), "main")

    def test_guardrails(self):
        study = r.HERE / "runs" / ("shakedown-nonconfirmatory-" + r.stamp())
        digest = m.shakedown_inputs()
        self.assertEqual(len(digest), 64)
        with self.assertRaises(ValueError):
            m.chunk(study, "B", digest, size=1)
        with self.assertRaises(ValueError):
            m.chunk(study, "A", "0"*64, size=1)
        self.assertFalse(study.exists())
