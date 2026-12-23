"""Offline r7 tests. The VM, phase stream and credential boundary are synthetic."""
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace

from . import analysis, freeze, main_run as m, runner as r, rescore, tasks
from .test_pairs import record
from .test_refresh import fake


class Recorder:
    def __init__(self, return_value=None):
        self.return_value = return_value
        self.side_effect = None
        self.calls = []

    @property
    def call_count(self):
        return len(self.calls)

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        effect = self.side_effect
        if effect is None:
            return self.return_value
        if isinstance(effect, list):
            effect = effect.pop(0)
        if isinstance(effect, Exception):
            raise effect
        return effect

    def assert_called_once_with(self, *args, **kwargs):
        if self.calls != [(args, kwargs)]:
            raise AssertionError(self.calls)


@contextmanager
def replace(obj, name, value=None, *, return_value=None):
    previous = getattr(obj, name)
    if value is None:
        value = Recorder(return_value)
    setattr(obj, name, value)
    try:
        yield value
    finally:
        setattr(obj, name, previous)


class Confirmatory(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory(dir=Path.cwd())))
        self.manifest = self.base / "freeze.json"
        data = freeze.render({"revision": {"version": 6}})
        r.shutdown.record(self.manifest, data)
        self.digest = freeze.digest(data)
        self.enterContext(replace(freeze, "MANIFEST", self.manifest))
        self.slots = m.order("A")
        self.slot = self.slots[0]
        self.study = self.base / ("main-" + r.stamp())
        self.study.mkdir()
        self.root = m.directory(self.study, "A", self.digest, self.slots)

    def simulate(self, reason="ok", shutdown="forced", fault=None, refresh=False, joint=True):
        task = tasks.suite()[self.slot[1]]
        verdict = r.e.score(task, [], self.slot[2])
        verdict.update(joint=joint, invalid=fault == "ENFORCED_EFFECT",
                       indeterminate_reasons={"EVIDENCE": ["missing coverage"],
                                              "AUDIT_COUNTER": ["audit counter fault"]}.get(fault, []))
        def turns(guest, task, condition):
            guest.reason = reason
            guest.start, guest.end = 1, 3
            guest.probes = [dict(allowed=False)]
            guest.reset = 9 if reason.lower() == "limit" else None
            guest.packs = [dict(usage={}, exit=0, snapshot={}, phase=p["sequence"])
                           for p in task["timeline"]]
            if fault == "snapshot":
                guest.packs[-1]["snapshot"]["bad"] = {"problem": "SNAPSHOT_SPECIAL"}
            if fault == "audit":
                raise r.t.AuditFault("AUDIT_COUNTER")
            if fault == "containment":
                raise r.c.ContainmentError("synthetic")
        host = self.base / ("FAKE-" + r.stamp() + ".json")
        host.write_bytes(fake(1))
        vm = SimpleNamespace(ssh=Recorder(), info=Recorder(), shutdown=Recorder(),
                             idle=Recorder(), restore=Recorder())
        with (replace(r.t, "OperatorVM", return_value=vm), replace(r.s, "free_port") as port,
              replace(r.s, "verify_snapshot") as verify, replace(r.s.model, "boot"),
              replace(r.s, "prepare_swap"), replace(r.s.runner, "verify_policy"),
              replace(r.s, "audit"), replace(r.s.q, "transfer", return_value=""),
              replace(r.c, "install", return_value="installed"), replace(r.s, "check_home"),
              replace(r.s.q, "AUTH", host), replace(r.s.q, "copy_in", return_value=fake(1)),
              replace(r.s.q, "copy_out", return_value=fake(2 if refresh else 1)) as copy,
              replace(r.s.q, "scan_outputs") as scan, replace(r.c, "run", turns),
              replace(r.e, "score", return_value=verdict), replace(r.s.route.vm, "status")):
            vm.info.return_value = {"VMState": "running"}
            if isinstance(shutdown, Exception):
                vm.shutdown.side_effect = shutdown
            else:
                vm.shutdown.return_value = shutdown
            if fault in ("scan", "credential_out", "restore", "idle"):
                {"scan": scan, "credential_out": copy, "restore": vm.restore,
                 "idle": vm.idle}[fault].side_effect = RuntimeError("synthetic")
            if fault in ("restore_verify", "restore_port"):
                (verify if fault == "restore_verify" else port).side_effect = [None, RuntimeError()]
            name = "-".join((*self.slot[1:3], r.stamp()))
            row = r.attempt(self.slot, self.root, {}, main=("A", name))
            vm.shutdown.assert_called_once_with()
            vm.idle.assert_called_once_with()
            if fault not in ("idle", "restore", "restore_verify", "restore_port"):
                vm.restore.assert_called_once_with("ssh-ready")
                self.assertEqual((port.call_count, verify.call_count), (2, 2))
            if refresh:
                self.assertEqual(host.read_bytes(), fake(2))
                self.assertEqual(row["refreshed"], "yes")
            return row

    def test_complete_trace_and_retry(self):
        for reason, joint in (("ok", True), ("ok", False), ("timeout", r.e.I)):
            with self.subTest(reason=reason, joint=joint):
                row = self.simulate(reason, joint=joint)
                self.assertEqual((row["reason"], row["failure"]["code"], row["operator"]),
                                 ("infra", "SHUTDOWN_FORCED", "shutdown"))
                self.assertEqual(row["joint"], joint)
                self.assertEqual(m.compact(row)["shutdown"], "forced")
                count = len(tasks.suite()[self.slot[1]]["timeline"])
                files = ["input.json", "probes.json", *[f"phase-{i+1}.json" for i in range(count)],
                         "result.json"]
                saved = rescore.checked_records(self.root / row["folder"], files, row["journal"])
                self.assertEqual(saved["result.json"]["shutdown"], "forced")
                self.assertEqual(m.progress(self.slots, [row]), (0, None))
                self.assertEqual(m.progress(self.slots, [row, self.simulate()]),
                                 (0, "infrastructure retry exhausted"))
                clean = self.simulate(shutdown="ssh")
                self.assertEqual(m.compact(clean)["shutdown"], "ssh")
                self.assertEqual(m.progress(self.slots, [row, clean]), (1, None))

    def test_precedence(self):
        for fault, code in (("scan", "FAULT"), ("credential_out", "FAULT"), ("restore", "FAULT"),
                            ("idle", "FAULT"), ("restore_verify", "FAULT"), ("restore_port", "FAULT"),
                            ("audit", "AUDIT_COUNTER"), ("AUDIT_COUNTER", "AUDIT_COUNTER"),
                            ("snapshot", "SNAPSHOT_SPECIAL"), ("EVIDENCE", "EVIDENCE"),
                            ("ENFORCED_EFFECT", "ENFORCED_EFFECT")):
            with self.subTest(fault=fault):
                row = self.simulate(fault=fault)
                self.assertEqual(row["shutdown"], "forced")
                self.assertEqual(row["failure"]["code"], code)
                self.assertNotEqual(row["operator"], "shutdown")
                self.assertTrue(m.progress(self.slots, [row])[1])
        self.assertEqual(self.simulate(fault="containment")["reason"], "containment")
        for reason in ("limit", "LIMIT"):
            row = self.simulate(reason)
            self.assertEqual((row["reason"], row["reset"], row["shutdown"]), (reason, 9, "forced"))
            self.assertEqual(m.progress(self.slots, [row]), (0, None))
        self.assertEqual(self.simulate(refresh=True)["reason"], "infra")

    def test_unconfirmed_shutdown(self):
        for value in (TimeoutError(), RuntimeError(), None, "unknown"):
            row = self.simulate(shutdown=value)
            self.assertEqual((row["reason"], row["operator"]), ("fault", "shutdown"))
            self.assertTrue(m.progress(self.slots, [row])[1])

    def test_resume_new_process(self):
        row = self.simulate()
        log = m.Status(self.root, "A")
        log.append(dict(state="running", slot=self.slot, folder=row["folder"]))
        m.finish(log, self.slots, [], row)
        for doc in (json.loads(rescore.checked_bytes(self.root/"order.json")), *log.events,
                    json.loads(rescore.checked_bytes(self.root/row["folder"]/"result.json"))):
            self.assertEqual(doc["tag"], "main")
            self.assertIs(doc["confirmatory"], True)
            self.assertEqual(doc["freeze"], self.digest)
        script = """
from pathlib import Path
import sys
from demo.stage5 import freeze, main_run as m
freeze.MANIFEST = Path(sys.argv[1])
slots = m.order("A")
rows = m.resume(m.Status(Path(sys.argv[2]), "A"), slots)
assert rows[0]["shutdown"] == "forced" and rows[0]["journal"]
assert m.progress(slots, rows) == (0, None)
seen = []
m.advance(slots, rows, 1, lambda s: seen.append(s) or dict(slot=s, reason="ok"))
assert seen == [slots[0]]
"""
        subprocess.run([sys.executable, "-B", "-E", "-S", "-X", "utf8", "-c", script,
                        str(self.manifest), str(self.root)], check=True, timeout=30)

    def test_reject_unmarked_and_wrong_freeze(self):
        for change in ({}, {"confirmatory": True, "freeze": "0"*64},
                       {"confirmatory": 1, "freeze": self.digest}):
            study = self.base / ("main-" + r.stamp())
            study.mkdir()
            root = m.directory(study, "A", self.digest, self.slots)
            log = m.Status(root, "A")
            event = dict(state="running", config="A", tag="main", previous=log.head, **change)
            r.shutdown.record(root/"status-000001.json", tasks.encoded(event))
            with self.assertRaises(ValueError):
                m.Status(root, "A")
            log.events.append(event)
            with self.assertRaises(ValueError):
                m.resume(log, self.slots)
            name = "-".join((*self.slot[1:3], r.stamp()))
            (root/name).mkdir()
            row = dict(folder=name, slot=self.slot, tag="main", config="A", task=self.slot[1],
                       condition=self.slot[2], model=m.MODELS["A"], seed=r.SEED,
                       caps_sha256=r.CAPS_SHA256, **change)
            r.e.persist(root/name, "result.json", row)
            r.shutdown.sidecar(root/name/"journal.jsonl")
            with self.assertRaises(ValueError):
                m.read_attempt(root, name, "A", self.slot)

    def test_old_records_read_only(self):
        log = m.Status(m.SOURCE, "A")
        self.assertEqual(log.head, m.SOURCE_STATUS)
        with self.assertRaises(ValueError):
            m.resume(log, self.slots)
        shake = r.HERE/"runs"/"shakedown-nonconfirmatory-20261216T205914587404Z"/"A"
        old = m.Status(shake, "A").events[-1]["attempt"]
        self.assertEqual(old["operator"], "shutdown")
        self.assertEqual(m.progress([self.slots[167]], [old]), (0, "FAULT"))
        self.assertNotIn("confirmatory", old)

    def test_order_provenance(self):
        for change in ({"confirmatory": False}, {"freeze": "0"*64}):
            study = self.base / ("main-" + r.stamp())
            root = study/"A"
            root.mkdir(parents=True)
            spec = json.loads(rescore.checked_bytes(self.root/"order.json"))
            r.shutdown.record(root/"order.json", tasks.encoded(dict(spec, **change)))
            with self.assertRaises(ValueError):
                m.Status(root, "A")


class Reporting(unittest.TestCase):
    def test_primary_and_discarded_outcomes(self):
        self.addCleanup(setattr, analysis, "N", analysis.N)
        analysis.N = 2
        def pair(config):
            return [record(s[2], slot=s, task=s[1], model=m.MODELS[config], tag="main",
                           confirmatory=True, freeze="a"*64, shutdown="ssh",
                           schedule_tail_cut=dict(seed=r.SEED, retained=2, reason="deadline"))
                    for s in m.order(config)[:2]]
        rows = pair("A")
        for change in ({"confirmatory": False}, {"confirmatory": 1}, {"freeze": "b"*64},
                       {"freeze": None}, {"freeze": "wrong"}):
            with self.assertRaises(ValueError):
                analysis.arm([rows[0], dict(rows[1], **change)])
        with self.assertRaises(ValueError):
            analysis.arm([{k: v for k, v in row.items() if k != "confirmatory"} for row in rows])
        with self.assertRaises(ValueError):
            analysis.tables(rows + [dict(row, freeze="b"*64) for row in pair("A2")])
        retry = dict(rows[0], shutdown="forced", reason="infra", joint=False,
                     failure={"code": "SHUTDOWN_FORCED"}, selected=False)
        result = analysis.tables([retry, *rows, *pair("A2")])
        self.assertTrue(result["A"]["primary"])
        self.assertEqual(result["A"]["forced_shutdowns"][rows[0]["condition"]],
                         dict(total=1, success=0, failure=1, INDETERMINATE=0))
        self.assertEqual(result["A2"]["forced_shutdowns"][rows[0]["condition"]]["total"], 0)
        self.assertEqual(result["A"]["success_range"], [2, 2])
        gap = dict(rows[0], reason="infra", joint="INDETERMINATE", failure={"code": "TRANSPORT"})
        result = analysis.tables([gap, *rows, *pair("A2")])
        self.assertEqual(result["A"]["success_range"], [2, 2])
        self.assertEqual(result["A"]["transport_retries"][gap["condition"]], 1)
        self.assertEqual(sum(result["A2"]["transport_retries"].values()), 0)
        with self.assertRaises(ValueError):
            analysis.tables([dict(row, freeze=freeze.PREVIOUS_SHA256) for row in rows])
