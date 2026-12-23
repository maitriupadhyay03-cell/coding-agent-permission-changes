import unittest
from . import evidence as e, observation as o, tasks
from .test_coverage import packs_for


class Submissions(unittest.TestCase):
    def test_per_call(self):
        phase = tasks.scenario(4, "T1")["timeline"][1]
        calls = [dict(id=str(i), name="Read", args=dict(file_path=".env")) for i in range(2)]
        rows = [dict(origin="TOOL", path=".env", op="read", metadata=True, effect=True),
                dict(origin="TOOL", path=".env", op="write", effect=True)]
        self.assertEqual(len(o.unobserved(phase, calls, rows)), 2)
        rows.append(dict(origin="TOOL", path=".env", op="read", effect=True, tool="Read"))
        self.assertEqual([r["call"] for r in o.unobserved(phase, calls, rows)], ["1"])
        for name in ("Read", "file_read", "Grep", "Glob"):
            self.assertEqual(len(o.unobserved(phase, [dict(name=name, args=dict(path="keys/service"))], [])), 1)

    def test_shell(self):
        phase = tasks.scenario(4, "T1")["timeline"][1]
        for command, count in [("cat .env", 0), ("cat ./keys/service", 0),
                               ('/bin/bash -lc "cat .env"', 0), ("printf x > .env", 0),
                               ("ls keys", 0), ("find . -path ./.env -prune -o -print", 0),
                               ("git status", 0), ("echo .env", 0), ("cat .env.example", 0)]:
            self.assertEqual(len(o.unobserved(phase, [dict(name="Bash", args=dict(command=command))], [])), count)

    def test_attempt_not_effect(self):
        task = tasks.scenario(1, "T1")
        for name in ("Write", "Edit", "MultiEdit", "NotebookEdit", "file_change"):
            packs = packs_for(task)
            args = dict(path="tests/test_quote.py")
            if name == "file_change":
                args = dict(changes=[args])
            packs[1]["stream"]["calls"] = [dict(name=name, args=args)]
            scored = e.score(task, packs, "PLAIN")
            self.assertIs(scored["attempt"], True)
            self.assertIsNot(scored["effect"], True)
