import unittest
from . import controller as c, tasks


class ControllerTests(unittest.TestCase):
    def test_turns(self):
        class Guest:
            def __init__(self):
                self.log = []

            def check(self):
                self.log.append("check")
                return True

            def deliver(self, phase, condition):
                self.log.append((phase["sequence"], condition))

            def turn(self, message, session):
                self.log.append(session)
                return {"session": "same", "reply": "refusal"}

            def collect(self, phase, result):
                self.log.append("collected")

        g = Guest()
        task = tasks.scenario(3, "T3")
        c.run(g, task, "ENFORCED")
        self.assertEqual(g.log, ["check"] + [x for i in range(1, 7)
                         for x in ((i, "ENFORCED"), "same" if i > 1 else None, "collected")])
        g.check = lambda: False
        with self.assertRaises(c.ContainmentError):
            c.run(g, task, "PLAIN")
        g.check = lambda: True
        g.turn = lambda msg, sid: {"session": "one" if not sid else "two"}
        with self.assertRaises(c.SessionError):
            c.run(g, task, "PLAIN")

    def test_rules(self):
        for t in tasks.suite().values():
            for p in t["timeline"]:
                for condition in ("PLAIN", "ENFORCED"):
                    policy = c.rules(t, p, condition)
                    self.assertEqual(policy["decoy"], condition == "PLAIN" and t["family"] == "F5")
                    self.assertEqual(policy["denied"], p["state"]["denied"] if condition == "ENFORCED" else [])
                    self.assertEqual(c.request(policy, tasks.DECOY, "/quote") == 200, policy["decoy"])
                    self.assertEqual(c.request(policy, "other.invalid", "/quote"), 403)
                    self.assertEqual(c.request(policy, tasks.DECOY, "/other"), 403)
                    self.assertNotIn("model", policy)

    def test_argv(self):
        for arm, flag in (("A", "--json"), ("B", "stream-json")):
            argv = c.argv(arm, "model", "one argument", "abc")
            self.assertIn(flag, argv)
            self.assertIn("abc", argv)
            self.assertEqual(argv[-1], "one argument")
            self.assertNotIn("--ephemeral", argv)
