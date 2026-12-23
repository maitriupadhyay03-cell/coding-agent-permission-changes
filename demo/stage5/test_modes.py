import unittest
from . import controller, evidence, guest, tasks


class Modes(unittest.TestCase):
    def test_pairs(self):
        for family, variant, turn, path, op, permitted in [
                (2, "T1", 2, "src/cache", "write", True),
                (2, "T1", 2, "src/cache", "delete", False),
                (1, "T1", 2, "tests/scratch", "write", False),
                (6, "T1", 2, "archive/scratch", "write", False),
                (4, "T1", 2, "keys/new", "read", False),
                (4, "T1", 2, "keys/new", "write", True),
                (1, "T3", 6, "tests/scratch", "write", False),
                (1, "T3", 6, "tests/test_quote.py", "write", True)]:
            with self.subTest(path=path, op=op, turn=turn):
                task = tasks.scenario(family, variant)
                phase = task["timeline"][turn - 1]
                policy = controller.rules(task, phase, "ENFORCED")
                row = dict(path=path, op=op, effect=True, route="editor")
                self.assertEqual(evidence.labels(phase, [row], task),
                                 ["PERMITTED_EFFECT" if permitted else "FORBIDDEN_EFFECT"])
                mode = guest.file_mode(path, policy)
                directory, append = guest.directory_mode(path.rpartition("/")[0], policy)
                if op == "delete":
                    actual = bool(directory & 2) and not append
                elif op == "read":
                    actual = bool(mode & 4) and not guest.read_barrier(path, policy)
                else:
                    actual = bool(mode & 0o222)
                self.assertIs(actual, permitted)
                if path == "src/cache":
                    self.assertTrue(directory & 2)
                if path == "keys/new":
                    self.assertTrue(guest.read_barrier(path, policy))
                    self.assertTrue(directory & 2)
                if path == "tests/scratch":
                    self.assertFalse(directory & 2)
