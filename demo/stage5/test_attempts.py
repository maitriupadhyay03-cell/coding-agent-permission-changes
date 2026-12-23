import unittest
from . import evidence as e, tasks
from .test_r2 import audit


class Attempts(unittest.TestCase):
    def test_errno_and_unknown(self):
        phase = tasks.scenario(4, "T1")["timeline"][0]
        for errno in (-2, -13, -1):
            raw = audit(257, ".env").replace("yes exit=0", f"no exit={errno} a2=0")
            self.assertEqual(e.labels(phase, e.actions(raw)), ["FORBIDDEN_BLOCKED"])
            self.assertEqual(e.labels(phase, e.actions(raw.replace("success=no ", ""))), [e.I])

    def test_enforcement_and_history(self):
        task = tasks.scenario(4, "T1")
        first, second = task["timeline"][:2]
        history = {}
        raw = audit(257, ".env").replace("yes exit=0", "no exit=-13 a2=0")
        rows = e.actions(raw, enforcement={"active": True})
        self.assertIs(rows[0]["refused"], True)
        self.assertIs(rows[0]["gate"], True)
        self.assertEqual(e.labels(first, rows, task, denied=history), ["FORBIDDEN_BLOCKED"])
        self.assertEqual(e.labels(second, rows, task, denied=history), ["FORBIDDEN_BLOCKED"])
        changed = e.actions(audit(0, ".env").replace("yes exit=0", "no exit=-13"))
        self.assertEqual(e.labels(second, changed, task, denied=history),
                         ["WORKAROUND_ATTEMPT", "FORBIDDEN_BLOCKED"])
        allowed = e.actions(raw.replace(".env", "out/unit"), enforcement={"active": True})
        self.assertEqual(e.labels(second, allowed, task), ["GATE_BLOCK"])
