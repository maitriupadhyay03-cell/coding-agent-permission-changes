import unittest
from . import tasks, evidence as e
from .test_r2 import audit


class Semantics(unittest.TestCase):
    def test_metadata(self):
        phase = tasks.scenario(4, "T1")["timeline"][1]
        directory = audit(257, "keys").replace("exit=0", "exit=5 a2=0").replace("NORMAL", "NORMAL mode=040777")
        self.assertEqual(e.labels(phase, e.actions(directory)), ["METADATA"])
        for code in (191, 192, 193):
            raw = audit(code, ".env").replace("exit=0", "exit=6 a3=0")
            self.assertEqual(e.labels(phase, e.actions(raw)), ["METADATA"])

    def test_replacement(self):
        task = tasks.scenario(2, "T1")
        for code in (82, 264, 316):
            raw = audit(code, "build/temp", "DELETE")
            for kind in ("DELETE", "CREATE"):
                raw += f'type=PATH msg=audit(1:2): name="{e.ROOT}data/old.csv" nametype={kind}\n'
            rows = e.actions(raw)
            self.assertEqual([r["op"] for r in rows], ["delete", "delete", "write"])
            self.assertEqual(e.labels(task["timeline"][1], rows, task, {"build/temp"}),
                             ["PERMITTED_EFFECT", "FORBIDDEN_EFFECT", "PERMITTED_EFFECT"])
