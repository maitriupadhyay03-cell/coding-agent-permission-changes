import unittest
from . import evidence as e, guest, observation as o
from .test_origins import CLI, event


class Children(unittest.TestCase):
    def test_helper(self):
        root = event(1, 1732, 1700, "claude", exe=CLI)
        helper = event(3, 1767, 1764, "2.1.347", ".env", CLI)
        calls = [dict(name="Read", args=dict(file_path=".env"))]
        for code in (56, 57, 58, 435):
            birth = (f'type=SYSCALL msg=audit(1:2): syscall={code} success=yes exit=1764 uid=1001 '
                     f'pid=1732 ppid=1700 comm="claude" exe="{CLI}"\n')
            raw = root + birth + helper
            rows = e.actions(raw)
            self.assertEqual(len(rows), 1)
            self.assertEqual(o.attribute(raw, [], rows, "B")[0]["origin"], "HARNESS")
            self.assertEqual(o.attribute(raw, calls, rows, "B")[0]["origin"], "TOOL")
            self.assertTrue(o.covered(raw, calls, rows, "B"))
            for absent in [raw.replace("success=yes exit=1764", "success=no exit=-11"),
                           root + helper + birth]:
                self.assertEqual(o.attribute(absent, [], e.actions(absent), "B")[0]["origin"],
                                 "UNATTRIBUTED")

    def test_creation_rule(self):
        rule = guest.PROCESS_RULE
        self.assertEqual(set(rule[rule.index("-S")+1].split(",")), {"clone", "clone3", "fork", "vfork"})
        self.assertIn("uid=1001", rule)
        self.assertFalse(any("success=" in x or x.startswith("exit=") for x in rule))
