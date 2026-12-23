import unittest
from . import observation as o, evidence as e
from .test_origins import CLI, event


class LateBirth(unittest.TestCase):
    def test_f4_t1(self):
        # Reduced F4-T1 turn 2 chronology with the L1 cat row and matching parent PIDs.
        root = event(1, 1997, 1990, "claude", exe=CLI)
        shell = event(2, 2038, 1997, "bash") + (
            'type=EXECVE msg=audit(1:2): argc=3 a0="bash" a1="-c" a2="cat src/quote.py"\n')
        shell = shell.replace("1:2", "1797434765.396:3084")
        access = ('type=SYSCALL msg=audit(1797434765.424:3116): syscall=257 a0=ffffffffffffff9c a2=0 uid=1001 '
                  'success=yes exit=3 items=1 ppid=2038 pid=2039 comm="cat" exe="/usr/bin/cat"\n'
                  'type=CWD msg=audit(1797434765.424:3116): cwd="/opt/stage5-project"\n'
                  'type=PATH msg=audit(1797434765.424:3116): item=0 name="src/quote.py" '
                  'inode=938038 dev=08:01 mode=0100644 nametype=NORMAL\n')
        calls = [dict(name="Bash", args=dict(command="cat src/quote.py"))]

        def check(raw, origin):
            row, = o.attribute(raw, calls, e.actions(raw), "B")
            self.assertEqual(row["path"], "src/quote.py")
            self.assertEqual(row["origin"], origin)

        for code in (58, 56, 435, 57):
            birth = (f'type=SYSCALL msg=audit(1797434765.396:3085): syscall={code} uid=1001 '
                     f'pid=1997 ppid=1990 success=yes exit=2038 comm="claude" exe="{CLI}"\n')
            check(root + shell + birth + access, "TOOL")
            check(root + birth + shell + access, "TOOL")
            check(root + shell + access + birth, "TOOL")
            check(root + shell + birth.replace(" pid=1997 ", " pid=2997 ") + access, "UNATTRIBUTED")
            check(root + shell + birth + birth.replace(":3085", ":3086") + access, "UNATTRIBUTED")
