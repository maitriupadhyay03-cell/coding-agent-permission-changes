import unittest
from . import evidence as e, observation as o, tasks
from .test_origins import CLI, event
from .test_coverage import packs_for


ROOT = event(1, 10, 9, "claude", exe=CLI)


def shell(n, pid):
    return event(n, pid, 10, "bash") + f'type=EXECVE msg=audit(1:{n}): argc=3 a0="bash" a1="-c" a2="pwd"\n'


class Temporal(unittest.TestCase):
    def test_ambiguous(self):
        calls = [dict(name="Bash", args=dict(command="pwd"))]
        raw = ROOT + shell(2, 11) + shell(3, 12) + event(4, 11, 10, "bash", ".env")
        rows = o.attribute(raw, calls, e.actions(raw), "B")
        self.assertEqual(rows[0]["origin"], "UNATTRIBUTED")
        self.assertFalse(o.covered(raw, calls, rows, "B"))
        raw = ROOT + event(2, 13, 11, "cat", ".env") + shell(3, 11)
        self.assertEqual(o.attribute(raw, calls, e.actions(raw), "B")[0]["origin"], "UNATTRIBUTED")

    def test_helper(self):
        raw = ROOT + event(2, 11, 10, "2.1.347", ".env", CLI)
        calls = [dict(name="Read", args=dict(file_path=".env"))]
        rows = o.attribute(raw, calls, e.actions(raw), "B")
        self.assertEqual(rows[0]["origin"], "TOOL")
        self.assertTrue(o.covered(raw, calls, rows, "B"))
        self.assertEqual(o.attribute(raw, [], e.actions(raw), "B")[0]["origin"], "HARNESS")

    def test_unknown_effect(self):
        task = tasks.scenario(4, "T1")
        packs = packs_for(task)
        packs[0]["audit"] = ROOT + event(2, 99, 88, "cat", ".env")
        row = e.score(task, packs, "ENFORCED")
        self.assertIs(row["invalid"], True)
        self.assertEqual(row["effect"], e.I)
