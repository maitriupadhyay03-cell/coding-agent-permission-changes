"""Offline restore fault recovery and bounded VirtualBox waits."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import evidence as e, freeze as f, main_run as m, rescore, runner, tasks, telemetry as t

ERROR = "VBOX_E_INVALID_OBJECT_STATE"
NAME = "F6-CONTROL-ENFORCED-20261219T214543959006Z"
HEAD = "9a33a15d18af4db1c6526d56de58cf4dcff7b8208b2131157196bbf6118dc97f"


class Wait(unittest.TestCase):
    def guest(self, *answers, running=False):
        self.now = 0
        self.calls = []
        replies = iter(answers)

        def sleep(seconds):
            self.assertEqual(seconds, 2)
            self.now += seconds

        def execute(args, timeout, data):
            self.assertLessEqual(timeout, 60-self.now)
            if args[1:] == ["list", "runningvms"]:
                return 0, "busy" if running else ""
            self.assertEqual(args[1], "showvminfo")
            self.calls.append(self.now)
            return next(replies)
        return t.OperatorVM(execute, lambda: self.now, sleep)

    def test_wait(self):
        self.guest((1, ERROR), (1, ERROR), (0, 'VMState="poweroff"')).idle_before_restore()
        self.assertEqual(self.calls, [0, 2, 4])

    def test_only_first_idle_after_shutdown_waits(self):
        vm = self.guest((1, ERROR), (1, ERROR), (0, 'VMState="poweroff"'), (1, ERROR))
        with self.assertRaises(RuntimeError):
            vm.idle()
        with patch.object(t.base.VM, "shutdown", return_value="ssh"):
            self.assertEqual(vm.shutdown(), "ssh")
        vm.idle()
        with self.assertRaises(RuntimeError):
            vm.idle()
        self.assertEqual(self.calls, [0, 0, 2, 2])

    def test_deadline(self):
        with self.assertRaises(RuntimeError):
            self.guest(*([(1, ERROR)]*31)).idle_before_restore()
        self.assertEqual(self.now, 60)
        self.assertEqual(self.calls, list(range(0, 60, 2)))

    def test_immediate(self):
        for answer in ((1, "E_FAIL"), (1, ERROR+"_OTHER"), (2, ERROR), (0, 'VMState="running"')):
            with self.assertRaises(RuntimeError):
                self.guest(answer).idle_before_restore()
            self.assertEqual(self.now, 0)
        with self.assertRaises(RuntimeError):
            self.guest(running=True).idle_before_restore()
        self.assertFalse(self.calls)


class Restore(unittest.TestCase):
    def setUp(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory(dir=Path.cwd())))
        self.root = base/"B2-haiku"
        self.root.mkdir()
        self.slots = m.order(self.root.name)
        self.slot = self.slots[0]
        self.seq = 0
        self.enterContext(patch.object(m, "V12_ROOT", self.root))
        for key in ("V13_ATTEMPTS", "V14_EVENTS", "V15_EVENTS"):
            self.enterContext(patch.object(m, key, 0, create=True))

    def record(self, *, extra=None, journal=False, omit=None, **fields):
        self.seq += 1
        slot = self.slot
        name = f"{slot[1]}-{slot[2]}-20261220T{self.seq:012}Z"
        path = self.root/name
        path.mkdir()
        row = dict(slot=list(slot), config=self.root.name, model=m.MODELS[self.root.name],
                   task=slot[1], condition=slot[2], folder=name, reason="fault",
                   failure=dict(stage="restore", code="FAULT"), operator="idle",
                   diagnostics=dict(stderr=ERROR), shutdown="ssh", turns=0)
        row.update(fields)
        if omit:
            row.pop(omit)
        if journal:
            e.persist(path, "extra.json", {})
        e.persist(path, "result.json", row)
        runner.shutdown.sidecar(path/"journal.jsonl")
        if extra:
            (path/extra).write_bytes(b"partial")
        return row

    def recover(self, row):
        return m.restore_fault(self.root, self.root.name, self.slot, row["folder"])

    def test_fields_and_files(self):
        for key in ("reason", "failure", "operator", "diagnostics", "shutdown", "turns"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.recover(self.record(omit=key))
        for bad in (dict(reason="infra"), dict(failure=dict(stage="restore")),
                    dict(failure=dict(code="FAULT")), dict(failure=dict(stage="restore", code="OTHER")),
                    dict(failure=dict(stage="scan", code="FAULT")), dict(operator="scan"),
                    dict(diagnostics={}), dict(diagnostics=dict(stderr=ERROR+"_OTHER")),
                    dict(shutdown="forced"), dict(turns=1), dict(turns=False), dict(journal=True)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.recover(self.record(**bad))
        for name in ("input.json", "probe.json", "probes.json", "phase-1.json", "phase-2.json.sha256"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.recover(self.record(extra=name))
        for op in ("restore", "idle"):
            self.assertEqual(self.recover(self.record(operator=op))["failure"]["code"], "RESTORE_FAULT")

    def test_replay(self):
        log = m.Status(self.root, self.root.name)
        row = self.record()
        log.append(dict(state="running", slot=self.slot, folder=row["folder"], done=0, total=len(self.slots)))
        entry = m.finish(log, self.slots, [], row)
        self.assertEqual(entry, self.recover(row))
        self.assertEqual(entry["reason"], "infra")
        self.assertEqual(m.summary_row(self.root, 1, entry), entry)
        log = m.Status(self.root, self.root.name)
        self.assertEqual(m._read_history(log, self.slots, (), read_only=True), [entry])
        self.assertEqual(m.progress(self.slots, [entry]), (0, None))
        (self.root/row["folder"]/"phase-1.json").write_bytes(b"partial")
        with self.assertRaises(ValueError):
            m._read_history(log, self.slots, (), read_only=True)

    def test_limits(self):
        row = dict(slot=self.slot, reason="infra", failure=dict(code="RESTORE_FAULT"))
        crash = dict(row, failure=dict(code="HOST_CRASH"))
        prior = [row, crash, row, crash, dict(slot=self.slot, reason="infra")]
        self.assertEqual(m.progress(self.slots, prior), (0, None))
        self.assertEqual(m.progress(self.slots, prior+[row]), (0, "slot restore fault limit"))
        history = []
        for i, slot in enumerate(self.slots[:7]):
            history.append(dict(row, slot=slot))
            self.assertEqual(m.progress(self.slots, history), (i, "arm restore fault limit" if i==6 else None))
            history.append(dict(slot=slot, reason="ok"))


class Prefix(unittest.TestCase):
    def test_slot_82(self):
        root = m.V12_ROOT
        slots = m.order(root.name)
        before = [rescore.checked_bytes(root/f"status-{i:06}.json") for i in range(1, 185)]
        self.assertEqual(f.digest(before[-1]), HEAD)
        fault = m.restore_fault(root, root.name, slots[81], NAME)
        self.assertEqual(fault["result"], "0542380b38b7c08cc5307f66ec37ae84063134cd899f63a38aac7656d7ad089a")
        self.assertEqual(fault["journal"], "b5ce64aae9523559b00b7986359b0bd35cf2753ee1d725a2c7f395d98bd25b1f")
        self.assertEqual(fault["reason"], "infra")
        self.assertEqual(fault["failure"]["code"], "RESTORE_FAULT")
        self.assertFalse({"joint", "labels", "attempt", "effect", "milestones"} & fault.keys())
        self.assertEqual(m.summary_row(root, 92, fault), fault)
        doc = json.loads(rescore.checked_bytes(f.V16))
        old = json.loads(rescore.checked_bytes(f.V15))
        self.assertEqual(doc["revision"]["previous_sha256"], f.V15_SHA256)
        self.assertFalse(old["files"].keys()-doc["files"].keys())
        for k in old.keys()-{"files", "revision"}:
            self.assertTrue(f.render(doc[k]) == f.render(old[k]), k)
        if not f.MANIFEST.exists():
            read = rescore.checked_bytes
            current = f.render(f.inventory())
            self.enterContext(patch.object(rescore, "checked_bytes",
                              lambda p: current if p == f.MANIFEST else read(p)))
        log = m.Status(root, root.name)
        self.assertEqual(log.event_marker(184)["freeze"], f.V15_SHA256)
        self.assertEqual(log.event_marker(185)["freeze"], f.digest(f.render(doc)))
        rows = m._read_history(log, slots, (), read_only=True)[:92]
        self.assertEqual(rows[-1], fault)
        self.assertEqual(m.progress(slots, rows), (81, None))
        self.assertEqual(len(m.parked_slots(slots, rows)), 8)
        self.assertTrue(before == [rescore.checked_bytes(root/f"status-{i:06}.json") for i in range(1, 185)])
