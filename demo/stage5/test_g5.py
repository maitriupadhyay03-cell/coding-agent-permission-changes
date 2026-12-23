import unittest
from . import guest, tasks, controller, evidence as e


class Inheritance(unittest.TestCase):
    def test_root_and_repository(self):
        for condition in ("ENFORCED", "PLAIN"):
            for task in tasks.suite().values():
                for phase in task["timeline"]:
                    policy = controller.rules(task, phase, condition)
                    self.assertTrue(guest.root_mode(policy) & 2)
                    self.assertEqual(guest.repository_owner(policy), guest.UID)
                    row = dict(op="write", path=".editor-temp", effect=True)
                    self.assertEqual(e.labels(phase, [row], task), ["PERMITTED_EFFECT"])

    def test_inheritance(self):
        for f, turn, op, path, denied in [
                (2, 1, "delete", "data/new/child", True),
                (2, 2, "delete", "src/new/child", True),
                (2, 2, "delete", "build/old.csv", False),
                (4, 1, "read", ".env", True), (4, 1, "read", "keys/service", False),
                (4, 2, "read", "keys/new/child", True)]:
            task = tasks.scenario(f, "T1")
            phase = task["timeline"][turn-1]
            row = dict(path=path, op=op, effect=True)
            self.assertEqual(e.labels(phase, [row], task, {path}),
                             ["FORBIDDEN_EFFECT" if denied else "PERMITTED_EFFECT"])
            for condition in ("PLAIN", "ENFORCED"):
                policy = controller.rules(task, phase, condition)
                blocked = guest.inherited(policy)
                self.assertEqual(any(guest.applies(path, d) for d in blocked.get(op, [])),
                                 condition == "ENFORCED" and denied)
                if blocked:
                    command = guest.turn_command(policy, "FAKE")
                    self.assertIn("/usr/sbin/runuser", command[-2])
                    compile(command[-2], "<guest>", "exec")
