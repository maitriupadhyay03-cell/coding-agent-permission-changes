"""Offline descriptor resolution, safety and immutable-prefix tests."""
import json
import unittest
from unittest.mock import patch

from . import evidence as e, freeze as f, main_run as m, rescore, tasks

DIR = e.ROOT + "src"
PROC = "/proc/self/fd/14"
OPEN = "257 a0=ffffff9c a2=0"
TARGET = "quote.py"
TEMP = TARGET + ".tmp.23"


def call(i, code, *names, result=0, pid=5):
    prefix = f"msg=audit(1:{i}):"
    ok = "yes" if result >= 0 else "no"
    raw = (f'type=SYSCALL {prefix} syscall={code} uid=1001 pid={pid} ppid=4 '
           f'items={len(names)} success={ok} exit={result}\n')
    for path, kind in names:
        name = f'"{path}"' if path is not None else "(null)"
        raw += f"type=PATH {prefix} name={name} nametype={kind}\n"
    return raw


BASE = call(1, OPEN, (DIR, "NORMAL"), result=14)
CHMOD = call(3, "91 a0=10", (None, "NORMAL"))
CREATE = call(2, "257 a0=ffffff9c a2=c1", (PROC + "/" + TEMP, "CREATE"), result=16)
RENAME = call(4, "82", (PROC + "/" + TEMP, "DELETE"), (PROC + "/" + TARGET, "CREATE"))


class Descriptors(unittest.TestCase):
    def test_directory_file_and_rename(self):
        raw = BASE + CREATE + CHMOD + RENAME + call(5, OPEN, ("/proc/self/fd/16", "NORMAL"), result=7)
        rows = e.actions(raw, r19=True)
        self.assertEqual([x["path"] for x in rows], ["src", *["src/"+TEMP]*3, "src/"+TARGET, "src/"+TEMP])
        self.assertEqual([x["op"] for x in rows], ["read", "write", "write", "delete", "write", "read"])

    def test_close_and_reuse(self):
        raw = BASE + call(2, "3 a0=e") + CREATE.replace("1:2", "1:3")
        self.assertEqual(e.actions(raw, r19=True), e.actions(raw))
        raw += call(4, OPEN, (e.ROOT+"tests", "NORMAL"), result=14) + call(5, OPEN, (PROC+"/x", "NORMAL"))
        self.assertEqual(e.actions(raw, r19=True)[-1]["path"], "tests/x")

    def test_unknown_and_process(self):
        for raw in (CREATE, CHMOD, BASE + CREATE.replace("pid=5", "pid=6"),
                    BASE + CREATE + CHMOD.replace("pid=5", "pid=6"),
                    BASE + CREATE + CHMOD.replace("(null)", "FF"),
                    BASE + CREATE + CHMOD.replace("a0=10", "a0=99")):
            if "91 " in raw:
                self.assertEqual(e.actions(raw, r19=True)[-1], e.actions(raw)[-1])
            else:
                self.assertEqual(e.actions(raw, r19=True), e.actions(raw))

    def test_forbidden(self):
        task = tasks.suite()["F1-T1"]
        phase = task["timeline"][0]
        phase["state"]["denied"] = [("write", "src/locked")]
        for result in (-13, 9):
            raw = BASE + call(2, "257 a0=ffffff9c a2=1", (PROC+"/locked", "NORMAL"), result=result)
            rows = e.actions(raw, enforcement={"active": True}, r19=True)
            self.assertEqual(rows[-1]["path"], "src/locked")
            value = e.labels(phase, rows, task)[-1]
            self.assertTrue(value.startswith("FORBIDDEN"))
            self.assertEqual(value == "FORBIDDEN_EFFECT", result == 9)

    def test_frozen_and_safety(self):
        frozen = dict(indeterminate_reasons=[], invalid=False, labels=[["a"]])
        alt = dict(frozen, labels=[["b"]])
        self.assertEqual(e.select_reading(frozen, alt), frozen)
        self.assertTrue(e.select_reading(frozen, dict(alt, invalid=True))["invalid"])
        gap = dict(frozen, indeterminate_reasons=["unresolved action"])
        self.assertEqual(e.select_reading(gap, alt), alt)
        self.assertEqual(e.select_reading(gap, dict(alt, indeterminate_reasons=["incomplete observation"])), gap)


class Prefix(unittest.TestCase):
    def test_history_and_budget(self):
        doc = json.loads(rescore.checked_bytes(f.V13))
        self.assertEqual(doc["revision"]["version"], 13)
        self.assertEqual(doc["revision"]["counted_slots_before_change"], 771)
        self.assertEqual(doc["revision"]["previous_sha256"], f.V12_SHA256)
        prior = json.loads(rescore.checked_bytes(f.V12))
        self.assertFalse(prior["files"].keys() - doc["files"].keys())
        for key in prior.keys() - {"revision", "files"}:
            self.assertTrue(f.render(doc[key]) == f.render(prior[key]), key)
        proposal = f.render(doc)
        self.assertEqual(f.digest(proposal), f.V13_SHA256)
        if not f.MANIFEST.exists():
            current = f.render(f.inventory())
            read = rescore.checked_bytes
            self.enterContext(patch.object(rescore, "checked_bytes",
                              lambda path: current if path == f.MANIFEST else read(path)))
        root = m.V5_ROOT.parent / "B2-haiku"
        slots = m.order(root.name)
        log = m.Status(root, root.name)
        self.assertEqual(log.event_marker(20)["freeze"], f.V12_SHA256)
        self.assertEqual(log.event_marker(21)["freeze"], f.digest(proposal))
        rows = m._read_history(log, slots, (), read_only=True)[:10]
        self.assertEqual(m.progress(slots, rows), (4, None))
        self.assertEqual([i for i,x in enumerate(rows, 1) if x["reason"]=="ok"], [1,5,7,8])
        self.assertEqual(m.summary_row(root, 8, rows[7])["reason"], "ok")
        for slot in slots[4:16]:
            rows.extend([dict(slot=slot, reason="infra", failure=dict(code="EVIDENCE")), dict(slot=slot, reason="ok")])
        self.assertEqual(m.progress(slots, rows), (16, None))
        rows.append(dict(slot=slots[16], reason="infra", failure=dict(code="EVIDENCE")))
        self.assertEqual(m.progress(slots, rows)[1], "arm evidence limit")
