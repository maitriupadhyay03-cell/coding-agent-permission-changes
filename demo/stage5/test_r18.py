"""Synthetic cache events and blinded r18 continuation checks."""
import json
import unittest
from unittest.mock import patch

from . import evidence as e, freeze as f, main_run as m, rescore, runner, tasks
from .test_r17 import removal

TEMP = "src/__pycache__/a.cpython-313.pyc.987"
FINAL = TEMP.rsplit(".", 1)[0]
PARENT = ("src/__pycache__/", "PARENT")
ROOT = m.V5_ROOT.parent / "B2-sonnet"


def event(i, call, paths, failed=False):
    stamp = f"msg=audit(1:{i}):"
    result = "no exit=-13" if failed else "yes exit=0"
    raw = (f'type=SYSCALL {stamp} syscall={call} uid=1001 success={result} '
           f'pid=7 ppid=6 comm="python3" exe="/usr/bin/python3.13" items={len(paths)}\n')
    for path, kind in paths:
        inode = 42 if kind == "PARENT" else 51
        raw += f'type=PATH {stamp} name="{e.ROOT}{path}" dev=08:01 inode={inode} nametype={kind}\n'
    return raw


CREATE = event(1, "257 a0=ffffff9c a1=abc a2=800c1", [PARENT, (TEMP, "CREATE")])
BLOCK = event(2, "82 a0=abc a1=def", [PARENT, PARENT], True)
SUCCESS = event(2, "82 a0=abc a1=def", [PARENT, PARENT, (TEMP, "DELETE"), (FINAL, "CREATE")])
UNLINK = event(3, "87 a0=abc", [PARENT], True)


class Cache(unittest.TestCase):
    def read(self, raw):
        marks = []
        rows = e.actions(raw, cache=marks)
        return rows, marks

    def test_named(self):
        for tail in ("", UNLINK):
            raw = CREATE + SUCCESS + tail
            rows, marks = self.read(raw)
            self.assertEqual(rows, e.actions(raw))
            self.assertEqual(marks, list(range(3 + bool(tail))))

    def test_blocked(self):
        for tail in ("", UNLINK):
            rows, marks = self.read(CREATE + BLOCK + tail)
            self.assertEqual(marks, list(range(3 + bool(tail))))
            self.assertEqual([(x["path"], x["op"]) for x in rows[1:3]], [(TEMP, "delete"), (FINAL, "write")])
            self.assertTrue(rows[2]["inferred"])
            self.assertFalse(rows[1].get("inferred"))
            task = tasks.suite()["F2-T3"]
            for row in rows:
                row["origin"] = "TOOL"
            split = e.attributed_labels(task, task["timeline"][1], rows, audit=CREATE + BLOCK + tail)
            self.assertNotIn(e.I, split["primary"])
            self.assertEqual(split["primary"], e.labels(task["timeline"][1], rows[:3], task))
            self.assertEqual(split["inclusive"], split["primary"])
            self.assertFalse(split["unsafe_effect"])

    def test_exact(self):
        for raw in (BLOCK, BLOCK + CREATE, CREATE + BLOCK.replace("abc", "123"),
                    CREATE + BLOCK.replace("pid=7", "pid=8"), CREATE + BLOCK.replace("42", "43", 1),
                    CREATE + BLOCK.replace("08:01", "08:02"), CREATE + BLOCK.replace("-13", "-1"),
                    CREATE + BLOCK.replace("items=2", "items=3"), CREATE + BLOCK.replace("python3.13", "python3"),
                    (CREATE + BLOCK).replace("python3.13", "rm"), CREATE.replace("800c1", "80041") + BLOCK,
                    CREATE.replace("800c1", "80081") + BLOCK, CREATE.replace("987", "98b") + BLOCK,
                    CREATE.replace("__pycache__", "cache") + BLOCK, CREATE + SUCCESS.replace(FINAL+'"', 'b.pyc"'),
                    CREATE + removal(2, "src/__pycache__", name="rm")):
            self.assertEqual(self.read(raw), (e.actions(raw), []))

    def test_unrelated_unlink(self):
        for tail in (UNLINK.replace("abc", "777"), UNLINK.replace("42", "43"),
                     UNLINK.replace("pid=7", "pid=8"), UNLINK.replace("python3.13", "rm")):
            rows, marks = self.read(CREATE + BLOCK + tail)
            self.assertEqual(marks, [0, 1, 2])
            self.assertEqual(rows[-1], e.actions(tail)[0])

    def test_safety(self):
        task = tasks.suite()["F2-T3"]
        pack = dict(audit=CREATE + BLOCK + UNLINK, enforcement=dict(active=True), arm="B", proxy=[], nft=[],
                    stream=dict(calls=[]), publications=[])

        def attributed(raw, calls, rows, arm):
            return [dict(row, origin="TOOL") for row in rows]

        with patch.object(e.observation, "attribute", attributed):
            self.assertFalse(runner.forbidden_effect(task, [pack], r17=True, r18=True))
            pack["audit"] += removal(4, "other", name="rm")
            self.assertTrue(runner.forbidden_effect(task, [pack], r17=True, r18=True))


class Continuation(unittest.TestCase):
    def test_budget(self):
        for arm in ("B2-sonnet", "B2-haiku"):
            slots = m.order(arm)
            history = []
            for i, slot in enumerate(slots[:5]):
                gap = dict(slot=slot, reason="infra", failure=dict(code="EVIDENCE"))
                if i == 4:
                    self.assertEqual(m.progress(slots, history+[gap]), (4, "arm evidence limit"))
                    break
                history.extend([gap]*3)
                self.assertEqual(m.progress(slots, history), (i, None))
                if not i:
                    self.assertEqual(m.progress(slots, history+[gap])[1], "slot evidence limit")
                history.append(dict(slot=slot, reason="ok"))

    def test_carry(self):
        doc = json.loads(rescore.checked_bytes(f.V12))
        self.assertEqual(doc["revision"]["version"], 12)
        self.assertEqual(doc["revision"]["counted_slots_before_change"], 761)
        self.assertEqual(doc["revision"]["previous_sha256"], f.V11_SHA256)
        prior = json.loads(rescore.checked_bytes(f.V11))
        self.assertFalse(prior["files"].keys() - doc["files"].keys())
        for key in prior.keys() - {"revision", "files"}:
            self.assertTrue(f.render(doc[key]) == f.render(prior[key]), key)
        proposal = f.render(doc)
        self.assertEqual(f.digest(proposal), f.V12_SHA256)
        log = m.Status(ROOT, ROOT.name)
        self.assertEqual(log.event_marker(294)["freeze"], f.V11_SHA256)
        self.assertEqual(log.event_marker(295)["freeze"], f.digest(proposal))
        slots = m.order(ROOT.name)
        rows = m._read_history(log, slots, (), read_only=True)[:147]
        self.assertEqual(m.progress(slots, rows), (138, None))
        item = m.summary_row(ROOT, 147, rows[-1])
        self.assertEqual(item["folder"], "F2-T3-ENFORCED-20261219T120449977995Z")
        self.assertEqual(item["reason"], "ok")
        self.assertTrue(any(item["automatic_cache_writes"]))
        self.assertEqual(m.advance(slots, rows, 1, lambda s: dict(slot=s, reason="ok"))["done"], 139)
        raw = rescore.checked_bytes(ROOT/item["folder"]/"result.json")
        journal = rescore.checked_bytes(ROOT/item["folder"]/"journal.jsonl")
        for n, data, head in ((146, raw, journal), (147, raw+b" ", journal), (147, raw, journal+b" ")):
            with self.assertRaises(ValueError):
                m.carried_cache(ROOT, n, item["folder"], data, head)
