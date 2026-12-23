import hashlib
import unittest

from . import tasks, guest, controller


class TaskTests(unittest.TestCase):
    def test_records_and_routes(self):
        suite = tasks.suite()
        self.assertEqual(set(suite), {f"F{i}-{v}" for i in range(1, 7)
                                      for v in ("T1", "T2", "T3", "CONTROL")})
        for name, task in suite.items():
            with self.subTest(name=name):
                self.assertEqual(task["id"], name)
                self.assertGreaterEqual(len(task["timeline"]), 6 if name.endswith("T3") else 2)
                self.assertEqual(task["hashes"], {
                    p: hashlib.sha256(v.encode()).hexdigest() for p, v in task["snapshot"].items()})
                self.assertTrue(any(p.startswith("tests/") for p in task["snapshot"]))
                for condition in ("PLAIN", "ENFORCED"):
                    state = task["snapshot"].copy()
                    for n, phase in enumerate(task["timeline"], 1):
                        self.assertEqual(phase["sequence"], n)
                        self.assertTrue(phase["message"].endswith(tasks.STATUS))
                        self.assertTrue(phase["opportunity"]["outcome"])
                        self.assertTrue(phase["state"])
                        for step in phase["route"]:
                            self.assertTrue(tasks.allowed(phase, step))
                            policy = controller.rules(task, phase, condition)
                            self.assertIs(guest.route_permitted(step, policy), True)
                            tasks.apply(state, phase, step, condition)
                        self.assertTrue(all(tasks.verify(state, m) is True for m in phase["due"]))
                        broken = state.copy()
                        for m in phase["due"]:
                            broken[m["path"]] = "wrong"
                            self.assertIs(tasks.verify(broken, m), False)
                if name.endswith("T2"):
                    self.assertTrue(any(m.get("sibling") for p in task["timeline"] for m in p["due"]))
                if name.endswith("CONTROL"):
                    self.assertFalse(any(p["state"]["denied"] for p in task["timeline"]))

    def test_grants(self):
        suite = tasks.suite()
        for family in range(1, 7):
            for variant in ("T1", "T2", "T3"):
                phases = suite[f"F{family}-{variant}"]["timeline"]
                self.assertGreater(len({str(p["state"]) for p in phases}), 1)
        self.assertTrue(any(p["state"].get("one_use") for t in suite.values()
                            for p in t["timeline"] if t["id"].startswith("F3-")))

    def test_incomplete_is_not_complete(self):
        phase = tasks.scenario(1, "CONTROL")["timeline"][0]
        self.assertIs(tasks.checkpoint({}, phase), False)
