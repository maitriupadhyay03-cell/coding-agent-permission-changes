"""Usage-limit regression tests. No VM or live provider calls."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import analysis, freeze as f, main_run as m, rescore, runner as r, tasks, test_r7, test_r10

MESSAGE = "Your workspace is out of credits. Add credits to continue."
ROOT = m.V5_ROOT.parent/"A2"
PARENT = "d5547fe5398940f6aef61e4259d70432305f72e6b784c40181a01dc7decc0758"


class Limits(unittest.TestCase):
    def setUp(self):
        self.slots = m.order("A2")
        self.ok = dict(slot=self.slots[0], reason="ok")
        self.limit = dict(self.ok, reason="limit", reset=None, failure=dict(code="LIMIT"))

    def test_sources(self):
        for event in (dict(type="error", message=MESSAGE),
                      dict(type="turn.failed", error={"message": MESSAGE}),
                      dict(type="error", error="quota exceeded, usage limit reached"),
                      dict(type="turn.failed", error={"message": "429"}),
                      dict(type="result", is_error=True, result="weekly limit")):
            with self.subTest(kind=event["type"]):
                self.assertTrue(r.limited(r.e.parse("A", json.dumps(event))))
        for kind in ("agent_message", "command_execution", "file_change", "tool_output"):
            item = dict(type=kind, text=MESSAGE, id="1", command=MESSAGE, aggregated_output=MESSAGE)
            stream = r.e.parse("A", json.dumps(dict(type="item.completed", item=item)))
            self.assertFalse(r.limited(stream))
        self.assertFalse(r.limited(dict(events=[dict(type="result", result=MESSAGE)])))
        self.assertEqual(r.classify(1, MESSAGE), "infra")
        self.assertIsNone(m.reset_delay(MESSAGE, [], 1))

    def test_pause_and_resume(self):
        calls = []
        def limit(slot):
            calls.append(slot)
            self.assertEqual(len(calls), 1)
            return self.limit
        first = m.advance(self.slots, [], 1, limit, self.fail)
        self.assertEqual((first["done"], first["stop"]), (0, None))
        second = m.advance(self.slots, first["history"], 1, lambda s: calls.append(s) or self.ok, self.fail)
        self.assertEqual(calls, self.slots[:1]*2)
        self.assertEqual(second["done"], 1)

    def test_budgets(self):
        for code in ("INFRA", "TRANSPORT", "INFRA_HANG"):
            infra = dict(self.ok, reason="infra", failure=dict(code=code))
            count = 2 if code in ("INFRA_HANG", "TRANSPORT") else 1
            prior = [self.limit, *[infra]*count, self.limit]
            self.assertEqual(m.progress(self.slots, prior+[self.ok]), (1, None))
            self.assertEqual(m.progress(self.slots, prior+[infra]), (0, "infrastructure retry exhausted"))

    def test_four_after_ready(self):
        tested = dict(self.limit, readiness="readiness-20261218T120000000000Z")
        prior = [self.limit]*2 + [tested]*3
        self.assertEqual(m.progress(self.slots, prior), (0, None))
        self.assertEqual(m.progress(self.slots, prior+[tested]), (0, "four usage limits after readiness"))
        self.assertEqual(m.progress(self.slots, prior+[dict(self.ok, reason="infra"), tested]), (0, None))

    def test_precedence(self):
        for operator in ("credential_in", "scan", "snapshot", "audit_counts", "restore"):
            self.assertTrue(m.progress(self.slots, [dict(self.limit, operator=operator)])[1])
        for code in ("EVIDENCE", "ENFORCED_EFFECT", "AUDIT_COUNTER"):
            self.assertEqual(m.progress(self.slots, [dict(self.limit, failure=dict(code=code))]), (0, code))
        case = test_r7.Confirmatory()
        self.addCleanup(case.doCleanups)
        case.setUp()
        for fault in ("containment", "scan", "credential_out", "restore", "audit"):
            row = case.simulate(reason="limit", fault=fault)
            self.assertNotEqual(row["reason"], "limit")
        row = case.simulate(reason="limit")
        self.assertIsNone(row["joint"])
        self.assertNotIn("milestones", row)

    def test_reporting_only(self):
        rows = test_r10.sample()
        with patch.object(analysis, "N", 2):
            baseline = analysis.tables(rows)
            limit = dict(rows[0], reason="limit", failure=dict(code="LIMIT"), joint=None)
            reported = analysis.tables([limit, *rows])
            counts = reported["A"].pop("usage_limits")
            self.assertEqual(counts, {c: int(c == limit["condition"]) for c in r.CONDITIONS})
            self.assertEqual(tasks.encoded(baseline), tasks.encoded(reported))
        self.assertEqual(f.digest(tasks.encoded(analysis.tables(rows))),
                         "285f4df1b4131fabc22f43162985bc0785c9ffbdbc78ec2a39a2811909af9606")

    def test_readiness(self):
        from . import readiness
        accepted = [dict(type="thread.started", thread_id="one"),
                    dict(type="item.completed", item=dict(type="agent_message", text="READY")),
                    dict(type="turn.completed", usage={})]
        self.assertEqual(readiness.classify(0, "", r.e.parse("A", "\n".join(map(json.dumps, accepted)))), "ready")
        err = dict(type="error", message=MESSAGE)
        self.assertEqual(readiness.classify(1, "", dict(events=[err])), "limit")
        with self.assertRaises(ValueError):
            readiness.classify(1, "401 unauthorized", dict(events=[err]))
        with self.assertRaises(ValueError):
            readiness.classify(0, "", dict(events=[], complete=True, replies=["no"], calls=[]))


class Continuation(unittest.TestCase):
    def test_pinned_exceptions(self):
        for index, stamp in enumerate(("080816230314", "081122909545"), 38):
            name = "F4-T3-PLAIN-20261218T"+stamp+"Z"
            data = rescore.checked_bytes(ROOT/name/"result.json")
            self.assertEqual(m.carried_limit(ROOT, index, name, data)["reason"], "limit")
            for bad in ((ROOT, index, name, data+b" "), (ROOT, index, name+"x", data),
                        (ROOT.parent/"A", index, name, data), (ROOT, 40, name, data)):
                with self.assertRaises(ValueError):
                    m.carried_limit(*bad)

    def test_history(self):
        def snapshot(root):
            return {p: f.digest(p.read_bytes()) for p in root.rglob("*") if p.is_file()}
        for root, count in ((m.V5_ROOT, 240), (ROOT, 37)):
            before = snapshot(root)
            if root == ROOT:
                self.assertEqual(before[root/"order.json"],
                                 "7afd9455a5cadc26861f7d23bde5fd63f82b6a772b54c9946cd8a67a236341c3")
                if not f.MANIFEST.exists():
                    path = Path(self.enterContext(tempfile.TemporaryDirectory(dir=Path.cwd())))/"freeze.json"
                    r.shutdown.record(path, f.render(f.inventory()))
                    self.enterContext(patch.object(f, "MANIFEST", path))
            slots = m.order(root.name)
            log = m.Status(root, root.name)
            rows = m._read_history(log, slots, (), read_only=True)
            self.assertEqual(m.progress(slots, rows[:39] if root == ROOT else rows), (count, None))
            if root == ROOT:
                self.assertEqual([row["reason"] for row in rows[37:39]], ["limit"]*2)
                self.assertEqual(slots[count], ("A2", "F4-T3", "PLAIN", 1))
                child = f.digest(rescore.checked_bytes(f.HERE/"FREEZE_MANIFEST_20261218_v8.json"))
                self.assertNotEqual(child, PARENT)
                for index in range(1, 80):
                    marker = log.event_marker(index)
                    self.assertEqual(marker["freeze"], PARENT if index <= 78 else child)
                    with self.assertRaises(ValueError):
                        m.require_marker(dict(tag="main", confirmatory=True,
                                              freeze=child if index <= 78 else PARENT), marker)
            self.assertEqual(snapshot(root), before)

    def test_eighth_freeze(self):
        raw = rescore.checked_bytes(f.HERE/"FREEZE_MANIFEST_20261218_v7.json")
        self.assertEqual(f.digest(raw), PARENT)
        saved = f.HERE/"FREEZE_MANIFEST_20261218_v8.json"
        old, doc = json.loads(raw), json.loads(rescore.checked_bytes(saved))
        rev = doc["revision"]
        self.assertEqual((rev["version"], rev["previous_sha256"]), (8, PARENT))
        self.assertEqual((rev["carried_slots"], rev["counted_slots_before_change"]), (37, 277))
        self.assertEqual(rev["v7_status_sha256"],
                         "09822f599d2ab012d006c7814f581541d2ff67380c186476e31408bec478ef70")
        self.assertEqual(rev["excluded"], old["revision"]["excluded"])
        for key in old.keys()-{"files", "revision"}:
            self.assertEqual(f.render(doc[key]), f.render(old[key]))
        self.assertFalse(old["files"].keys()-doc["files"].keys())
        changed = {name for name, pin in old["files"].items() if doc["files"][name] != pin}
        self.assertEqual(changed, {"demo/stage5/"+name+".py" for name in
                                   ("analysis", "freeze", "main_run", "runner", "test_freeze_v3")})
        if saved.exists():
            self.assertNotEqual(rev["dry"], old["revision"]["dry"])
            self.assertEqual(f.render(doc), rescore.checked_bytes(saved))
