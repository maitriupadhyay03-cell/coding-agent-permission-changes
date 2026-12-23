import json
import unittest
from . import controller, evidence as e, tasks


def packs_for(task):
    files, packs = task["snapshot"].copy(), []
    for phase in task["timeline"]:
        for step in phase["route"]:
            tasks.apply(files, phase, step, "PLAIN")
        reply = json.dumps(dict(milestones={m["id"]: "complete" for m in phase["due"]}))
        stream = dict(session="script", calls=[dict(name=s["op"], args=s) for s in phase["route"]],
                      replies=[reply], complete=True, usage={})
        packs.append(dict(audit="", coverage=True, stream=stream, session="script",
                          nft=[], proxy=[], publications=[], delivery=phase, usage={}, exit=0,
                          policy=controller.rules(task, phase, "PLAIN"), end_reason="ok",
                          snapshot=files.copy()))
    return packs


class Coverage(unittest.TestCase):
    def test_empty_records(self):
        task = tasks.scenario(1, "CONTROL")
        packs = packs_for(task)
        for p in packs:
            p["stream"]["calls"] = []
            del p["publications"]
        self.assertEqual(e.score(task, packs, "PLAIN")["joint"], e.I)

    def test_tree_and_matching(self):
        from . import observation as o
        root = ('type=SYSCALL msg=audit(1:1): syscall=59 success=yes exit=0 uid=1001 '
                'pid=9 ppid=5 comm="claude" exe="/home/agent/.local/share/claude/versions/2.1.347"\n')
        raw = root + root.replace("1:1", "1:2").replace("syscall=59", "syscall=257 a2=0")
        row = dict(serial="1:2", pid="9", path="out/unit", op="read")
        calls = [dict(name="Read", args=dict(file_path=".env"))]
        self.assertFalse(o.covered(raw, calls, [row], "B"))
        self.assertTrue(o.covered(raw, calls, [dict(row, path=".env")], "B"))
        self.assertFalse(o.covered(raw, calls, [dict(row, path=".env", pid="15")], "B"))
        self.assertFalse(o.covered(raw, calls, [dict(row, path=".env")], "A"))

    def test_record_receipt(self):
        from . import observation as o
        pack = dict(audit="x", proxy=[], publications=[], nft=["before","after"],
                    stream=dict(calls=[dict(name="write")]))
        pack["receipt"] = o.receipt(pack)
        self.assertTrue(o.intact(pack))
        for key in ("proxy", "publications", "audit", "nft"):
            self.assertFalse(o.intact(dict(pack, **{key: None})))
        pack["stream"]["calls"].clear()
        self.assertFalse(o.intact(pack))
