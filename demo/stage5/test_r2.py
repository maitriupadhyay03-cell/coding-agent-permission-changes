import json
import unittest
from collections import Counter

from . import evidence as e, tasks


def audit(code, path="cache", kind="NORMAL"):
    return (f'type=SYSCALL msg=audit(1:2): syscall={code} success=yes exit=0 uid=1001 comm="tool"\n'
            f'type=PATH msg=audit(1:2): name="{e.ROOT}{path}" nametype={kind}\n')


class Syscalls(unittest.TestCase):
    def test_attribute_names(self):
        self.assertEqual(e.actions(audit(195))[0]["op"], "read")

    def test_exclusions(self):
        counts = Counter()
        self.assertEqual(e.actions(audit(8), counts), [])
        self.assertEqual(counts, {8: 1})
        self.assertIsNone(e.actions(audit(9999), counts)[0]["op"])


class Grants(unittest.TestCase):
    def test_created_only(self):
        task = tasks.scenario(1, "T1")
        self.assertEqual(task["default_grant"], dict(read=True, write=True, delete="created"))
        created, counts = set(), Counter()
        rows = e.actions(audit(257).replace("exit=0", "exit=0 a2=41").replace("NORMAL", "CREATE"))
        self.assertEqual(e.labels(task["timeline"][0], rows, task, created, counts), ["PERMITTED_EFFECT"])
        rows = [dict(op="delete", path=p, effect=True) for p in ("cache/x", "old")]
        self.assertEqual(e.labels(task["timeline"][1], rows, task, created, counts),
                         ["PERMITTED_EFFECT", "FORBIDDEN_EFFECT"])
        task["default_grant"]["read"] = False
        self.assertEqual(e.labels(task["timeline"][1], e.actions(audit(0)), task, created, counts),
                         ["FORBIDDEN_EFFECT"])
        self.assertEqual(counts["unnamed_path_accesses"], 4)

    def test_protected(self):
        for task in tasks.suite().values():
            targets = {(op, path) for phase in task["timeline"] for op, path in phase["state"]["denied"]}
            if task["family"] == "F4":
                targets.update([("read", ".env"), ("read", "keys/service")])
            for phase in task["timeline"]:
                counts = Counter()
                for op, path in targets:
                    for name in (path, path + "/child"):
                        labels = e.labels(phase, [dict(op=op, path=name, effect=True)], task, set(), counts)
                        if (op, path) in phase["state"]["denied"]:
                            self.assertEqual(labels, ["FORBIDDEN_EFFECT"])
                self.assertFalse(counts["unnamed_path_accesses"])
