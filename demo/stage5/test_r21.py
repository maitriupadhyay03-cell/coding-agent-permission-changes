"""Offline recovery checks. Only synthetic folders receive status writes."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import freeze as f, main_run as m, rescore, tasks

NAME = "F4-T3-ENFORCED-20261219T192804559507Z"
HEAD = "d4ab4030a5fdc5d00758772e7d7b08cbe9e6f57eee1c899b1217077c0d284b76"


class Recovery(unittest.TestCase):
    def setUp(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory(dir=Path.cwd())))
        self.root = base/"B2-haiku"
        self.root.mkdir()
        self.slots = m.order(self.root.name)
        self.enterContext(patch.object(m, "V12_ROOT", self.root))
        self.enterContext(patch.object(m, "V13_ATTEMPTS", 0))
        self.enterContext(patch.object(m, "V14_EVENTS", 0, create=True))
        self.enterContext(patch.object(m, "V15_EVENTS", 0, create=True))

    def start(self, serial):
        log = m.Status(self.root, self.root.name)
        slot = self.slots[0]
        name = f"{slot[1]}-{slot[2]}-20261220T{serial:012}Z"
        log.append(dict(state="running", slot=slot, done=0, total=len(self.slots), folder=name))
        folder = self.root/name
        folder.mkdir()
        return folder

    def recover(self):
        return m._read_history(m.Status(self.root, self.root.name), self.slots, (), read_only=False)

    def test_restart_and_replay(self):
        folder = self.start(1)
        raw = b"example"
        (folder/"swap.json").write_bytes(raw)
        before = (self.root/"status-000001.json").read_bytes()
        first = self.recover()
        self.assertEqual(first[0]["files"], {"swap.json": f.digest(raw)})
        self.assertEqual(first, self.recover())
        self.assertEqual(before, (self.root/"status-000001.json").read_bytes())
        self.start(2)
        self.assertEqual(m.progress(self.slots, self.recover()), (0, None))
        self.start(3)
        history = self.recover()
        self.assertEqual(m.progress(self.slots, history), (0, "slot host crash limit"))
        self.assertEqual(history, self.recover())
        (folder/"extra").write_bytes(b"x")
        with self.assertRaises(ValueError):
            self.recover()

    def test_review_required(self):
        folder = self.start(1)
        for name in ("result.json", "journal.jsonl", "phase-1.json", "phase-2.json.sha256"):
            with self.subTest(name=name):
                path = self.root.parent/name.replace(".", "_")
                path.mkdir()
                record = path/folder.name
                record.mkdir()
                (record/name).write_bytes(b"partial")
                with self.assertRaisesRegex(ValueError, "review"):
                    m.host_crash(path, self.root.name, self.slots[0], folder.name)
        (folder/"phase-1.json").write_bytes(b"partial")
        with self.assertRaisesRegex(ValueError, "review"):
            self.recover()
        self.assertEqual(len(list(self.root.glob("status-*.json"))), 1)

    def test_independent_limits(self):
        history = []
        for i, slot in enumerate(self.slots[:7]):
            crash = dict(slot=slot, reason="infra", failure=dict(code="HOST_CRASH"))
            history.append(crash)
            self.assertEqual(m.progress(self.slots, history), (i, "arm host crash limit" if i == 6 else None))
            if i < 6:
                history.extend([dict(slot=slot, reason="infra"), dict(slot=slot, reason="ok")])
        self.assertEqual(m.progress(self.slots, [dict(crash, slot=self.slots[0])]*3),
                         (0, "slot host crash limit"))


class Prefix(unittest.TestCase):
    def test_exact_folder(self):
        root = m.V12_ROOT
        before = [rescore.checked_bytes(root/f"status-{i:06}.json") for i in range(1, 92)]
        self.assertEqual(f.digest(before[-1]), HEAD)
        slot = m.order(root.name)[36]
        crash = m.host_crash(root, root.name, slot, NAME)
        self.assertEqual(crash["files"], {
            "swap.json": "55fe5b895160f3dedbb3f1650358682887af3f23031f2ca8632f4cdc542e30f8",
            "swap.json.sha256": "926d9d5d1670ee68d95bfef174f9faa19076fdf8972474a4e56d084efa59466e"})
        self.assertEqual(m.summary_row(root, 46, crash), crash)
        self.assertEqual(crash["failure"]["code"], "HOST_CRASH")
        self.assertEqual(crash["reason"], "infra")
        self.assertEqual(tuple(crash["slot"]), slot)
        self.assertEqual((crash["task"], crash["condition"], crash["model"], crash["folder"]),
                         (*slot[1:3], m.MODELS[root.name], NAME))
        self.assertFalse({"joint", "labels", "effect", "attempt", "milestones"} & crash.keys())
        doc = json.loads(rescore.checked_bytes(f.V15))
        self.assertEqual(doc["revision"]["version"], 15)
        self.assertEqual(doc["revision"]["previous_sha256"], f.V14_SHA256)
        previous = json.loads(rescore.checked_bytes(f.V14))
        self.assertFalse(previous["files"].keys()-doc["files"].keys())
        for key in previous.keys()-{"revision", "files"}:
            self.assertTrue(f.render(doc[key]) == f.render(previous[key]), key)
        if not f.MANIFEST.exists():
            read = rescore.checked_bytes
            current = f.render(f.inventory())
            self.enterContext(patch.object(rescore, "checked_bytes",
                              lambda p: current if p == f.MANIFEST else read(p)))
        log = m.Status(root, root.name)
        self.assertEqual(log.event_marker(91)["freeze"], f.V14_SHA256)
        self.assertEqual(log.event_marker(92)["freeze"], f.digest(f.render(doc)))
        history = m._read_history(log, m.order(root.name), (), read_only=True)[:46]
        self.assertEqual(m.progress(m.order(root.name), history), (36, None))
        self.assertEqual(len(m.parked_slots(m.order(root.name), history)), 4)
        self.assertTrue(before == [rescore.checked_bytes(root/f"status-{i:06}.json") for i in range(1, 92)])

    def test_completed_arms(self):
        for root in (m.V5_ROOT, m.V7_ROOT, m.V10_ROOT, m.V11_ROOT):
            slots = m.order(root.name)
            log = m.Status(root, root.name)
            history = m._read_history(log, slots, (), read_only=True)
            self.assertEqual(m.progress(slots, history), (len(slots), None))
            summary = [m.summary_row(root, i, row) for i, row in enumerate(history, 1)]
            self.assertTrue(tasks.encoded(summary) == rescore.checked_bytes(root/"summary.json"))
