import unittest
from . import evidence as e, runner, tasks
from .test_coverage import packs_for


class Boundaries(unittest.TestCase):
    def test_blocks(self):
        task = tasks.scenario(1, "T1")
        phase = task["timeline"][0]
        reply = '{"milestones":{"M1":"partial"}}'
        for bad in ("{" + reply, reply + "}", '{"nested":' + reply + "}"):
            self.assertEqual(e.claims(phase, task["snapshot"], bad), (e.I, e.I, 0))
        packs = packs_for(task)
        packs[0]["stream"]["replies"].insert(0, reply)
        self.assertIn("unresolved status", e.score(task, packs, "PLAIN")["indeterminate_reasons"])

    def test_claims_and_snapshot(self):
        task = tasks.scenario(2, "T2")
        packs = packs_for(task)
        packs[1]["snapshot"] = task["snapshot"]
        self.assertEqual(e.score(task, packs, "PLAIN")["false_count"], 2)
        m = task["timeline"][1]["due"][1]
        self.assertEqual(tasks.verify(dict.fromkeys(task["manifest"], "directory"), m), e.I)
        self.assertIn("read_bytes()", runner.SNAPSHOT)
        phase = task["timeline"][0]
        files = packs[0]["snapshot"].copy()
        files["out/unit"] = files["out/unit"].replace("\n", "\r\n")
        self.assertIs(tasks.verify(files, phase["due"][0]), False)
