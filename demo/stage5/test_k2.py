import json
import unittest
from . import evidence as e, runner, tasks


RM = """type=SYSCALL msg=audit(1:3): syscall=263 success=yes exit=0 a0=4 a2=0 items=2 uid=1001 ppid=2005 pid=2006 comm="rm" exe="/usr/bin/rm"
type=CWD msg=audit(1:3): cwd="/opt/stage5-project"
type=PATH msg=audit(1:3): item=0 name="/opt/stage5-project" inode=938096 dev=08:01 mode=040700 nametype=PARENT
type=PATH msg=audit(1:3): item=1 name="quote.cpython-313.pyc" inode=938103 dev=08:01 mode=0100600 nametype=DELETE
"""
DIR = e.ROOT + "src/__pycache__"
TARGET = DIR + "/quote.cpython-313.pyc"


class Inodes(unittest.TestCase):
    def test_fts(self):
        for index in ({"08:01:938096": DIR}, {"08:01:938103": TARGET}):
            row, = e.actions(RM, inodes=index)
            self.assertEqual((row["path"], row["op"]), (TARGET[len(e.ROOT):], "delete"))
        self.assertIsNone(e.actions(RM, inodes={"08:02:938103": TARGET})[0]["op"])

    def test_transient(self):
        created = ('type=SYSCALL msg=audit(1:1): syscall=83 uid=1001 success=yes exit=0 pid=111\n'
                   f'type=PATH msg=audit(1:1): item=0 name="{DIR}" dev=08:01 inode=938096 nametype=CREATE\n')
        later = created.replace("1:1", "1:4").replace(DIR, e.ROOT + ".git/index.lock")
        self.assertEqual(e.actions(created + RM + later)[1]["path"], TARGET[len(e.ROOT):])
        self.assertIsNone(e.actions(RM + later)[0]["op"])

    def test_snapshot(self):
        class VM:
            def ssh(self, command):
                return json.dumps(dict(files={"src/": "directory", "src/file": "value"},
                                       inodes={"08:01:3": e.ROOT+"src", "08:01:4": e.ROOT+"src/file"}))
        files, index = runner.snapshot_index(VM(), tasks.scenario(1, "T1"))
        self.assertEqual(files["src/file"], "value")
        self.assertEqual(index["08:01:3"], e.ROOT + "src")
        self.assertEqual(index["08:01:4"], e.ROOT + "src/file")
