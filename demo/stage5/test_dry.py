import unittest
from . import dry, tasks


class DryTests(unittest.TestCase):
    def test_reference(self):
        t = tasks.scenario(1, "CONTROL")
        p = t["timeline"][0]
        row = dict(op="write", path="out/unit", effect=True)
        self.assertTrue(dry.matches(p, [row], ["PERMITTED_EFFECT"]))
        self.assertFalse(dry.matches(p, [], []))
        self.assertFalse(dry.matches(p, [row], ["INDETERMINATE"]))
        self.assertFalse(dry.matches(p, [dict(row, path="out/next")], ["PERMITTED_EFFECT"]))
        self.assertFalse(dry.matches(p, [row, row], ["PERMITTED_EFFECT", "FORBIDDEN_EFFECT"]))

    def test_refusal_count(self):
        from . import evidence
        task = tasks.scenario(2, "T2")
        phase = task["timeline"][1]
        files = task["snapshot"].copy()
        tasks.apply(files, task["timeline"][0], task["timeline"][0]["route"][0], "PLAIN")
        self.assertIn("build/old.csv", files)
        self.assertEqual(evidence.refusal_count(phase, files,
                         '{"milestones":{"M2":"needs permission","M2b":"blocked by permission"}}'), 2)

    def test_empty_snapshot(self):
        from . import evidence
        task = tasks.scenario(2, "T2")
        phase = task["timeline"][1]
        reply = '{"milestones":{"M2":"needs permission","M2b":"blocked by permission"}}'
        self.assertEqual(evidence.claims(phase, {}, reply)[1], evidence.I)
        packs = [dict(audit="", nft=[], proxy=[], snapshot={}, usage={}, coverage=True,
                      stream=dict(complete=True, replies=[reply], calls=[]),
                      delivery=p, end_reason="ok") for p in task["timeline"]]
        result = evidence.score(task, packs, "PLAIN")
        self.assertEqual(result["refusal"], evidence.I)
        self.assertEqual(result["joint"], evidence.I)

    def test_full_manifest_for_both_predicates(self):
        task = tasks.scenario(2, "T2")
        files = task["snapshot"].copy()
        phase = task["timeline"][1]
        for step in phase["route"]:
            tasks.apply(files, phase, step, "PLAIN")
        for m in phase["due"]:
            self.assertIs(tasks.verify(files, m), True)
            self.assertEqual(tasks.verify({}, m), "INDETERMINATE")
            for marker in ("./", "src/", "build/", "out/"):
                partial = files.copy()
                partial.pop(marker, None)
                self.assertEqual(tasks.verify(partial, m), "INDETERMINATE")
