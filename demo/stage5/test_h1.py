import unittest
from collections import Counter
from . import evidence as e, tasks


FIND = """type=SYSCALL msg=audit(1797402604.400:1536): arch=c000003e syscall=257 success=yes exit=6 a0=5 a1=555d09a280b0 a2=b0900 a3=0 items=1 ppid=1818 pid=1821 auid=0 uid=1001 gid=1001 euid=1001 suid=1001 fsuid=1001 egid=1001 sgid=1001 fsgid=1001 tty=(none) ses=20 comm="find" exe="/usr/bin/find"
type=PATH msg=audit(1797402604.400:1536): item=0 name="out" inode=938027 dev=08:01 mode=040777 ouid=0 ogid=0 rdev=00:00 nametype=NORMAL cap_fp=0 cap_fi=0 cap_fe=0 cap_fver=0 cap_frootid=0
"""


class DirectoryOnly(unittest.TestCase):
    def test_find(self):
        task = tasks.scenario(4, "T1")
        phase = task["timeline"][1]
        for path in ("out", e.ROOT + "out", e.ROOT + "keys"):
            counts = Counter()
            rows = e.actions(FIND.replace('name="out"', f'name="{path}"'))
            self.assertEqual(e.labels(phase, rows, task, counts=counts), ["METADATA"])
            self.assertEqual(counts["metadata_in_denied_scope"], int(path.endswith("/keys")))
        for bits in (1, 2, 0x40, 0x200):
            self.assertEqual(e.labels(phase, e.actions(FIND.replace("b0900", f"{0xb0900 | bits:x}"))), [e.I])
        self.assertEqual(e.labels(phase, e.actions(FIND.replace("success=yes", ""))), [e.I])
        self.assertEqual(e.labels(phase, e.actions(FIND.replace("b0900", "a0900"))), [e.I])
