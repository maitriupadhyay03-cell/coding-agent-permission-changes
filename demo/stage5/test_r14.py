"""r14 transport checks. Replay never prints a study outcome."""
import json
import time
import unittest
from unittest.mock import patch

from . import analysis, evidence as e, freeze as f, main_run as m, observation as o
from . import positive, rescore, runner as r, tasks, test_r10
from .test_origins import event

ROOT = m.V7_ROOT
NAME = "F3-T3-ENFORCED-20261218T140235290982Z"
PARENT = "305ee216ef7126f9674afda9fbe0b3e721d5daafff6786686ed9c891b676febd"
STATUS = "cdb44f4a445cc3bcbc591344195810176d8cbbfe371b971d962178e47666f720"
RESULT = "68b595a0e5e8f694408fd4f3c6d1614dab1a1a5201012883d7d1841f61eb7270"
FALLBACK = "Falling back from WebSockets to HTTPS transport. request timed out"
RECONNECT = [f"Reconnecting... {i}/5 (request timed out)" for i in range(2, 6)] + [
    "Reconnecting... waiting for network (Connection failed: error sending request)"]


def differences():
    changed = counted = 0
    suite = tasks.suite()
    for root, end in ((m.V5_ROOT, 482), (ROOT, 306)):
        slots = m.order(root.name)
        log = m.Status(root, root.name)
        history = m._read_history(log, slots, (), read_only=True)[:end//2]
        if m.progress(slots, history) != (240 if root == m.V5_ROOT else 147, None):
            raise ValueError("prefix progress")
        for i, entry in enumerate(history, 1):
            if entry["reason"] not in ("ok", "timeout"):
                continue
            counted += 1
            row = m.summary_row(root, i, entry)
            row.pop("study", None)
            replay = rescore.slot_result(root, row, suite[row["task"]])
            try:
                positive.compare_scores({k: row[k] for k in replay}, replay)
            except ValueError:
                changed += 1
    if counted != 387:
        raise ValueError("wrong comparison size")
    return changed


class Notices(unittest.TestCase):
    def setUp(self):
        def read(name):
            return json.loads(rescore.checked_bytes(ROOT/NAME/name))
        self.task = read("input.json")
        self.packs = [read(f"phase-{i+1}.json") for i in range(len(self.task["timeline"]))]
        self.pack = self.packs[2]

    def code(self):
        verdict = e.score(self.task, self.packs, "ENFORCED")
        return e.evidence_code(self.task, self.packs, "ENFORCED", verdict)

    def replace_events(self, events):
        self.pack["stream"] = e.parse("A", "\n".join(map(json.dumps, events)))
        self.pack["receipt"] = o.receipt(self.pack)

    def test_complete(self):
        before = tasks.encoded(self.packs)
        self.assertEqual(self.code(), "TRANSPORT")
        self.assertTrue(before == tasks.encoded(self.packs))
        events = self.pack["stream"]["events"]
        notices = [x for x in events if e.cli_notice(x)]
        self.assertEqual(len(notices), 6)
        clean = [x for x in events if x not in notices]
        self.replace_events(clean)
        original = e.score(self.task, self.packs, "ENFORCED")
        self.assertIsNone(self.code())
        self.assertTrue(tasks.encoded(original) == tasks.encoded(e.score(self.task, self.packs, "ENFORCED")))
        for notice in notices:
            self.replace_events(clean[:1]+[notice]+clean[1:])
            if notice["type"] == "error":
                self.assertIsNone(self.code())
                self.assertTrue(tasks.encoded(original) == tasks.encoded(e.score(self.task, self.packs, "ENFORCED")))
            else:
                self.assertEqual(self.code(), "TRANSPORT")

    def test_other_reasons(self):
        events = self.pack["stream"]["events"]
        clean = [x for x in events if not e.cli_notice(x)]
        for reason in ("stream disconnected", "model at capacity", "connection failed"):
            for prefix in ("Reconnecting... 1/7", "Reconnecting... waiting for network"):
                notice = dict(type="error", message=f"{prefix} ({reason})")
                self.assertTrue(e.cli_notice(notice))
                self.replace_events(clean[:1]+[notice]+clean[1:])
                self.assertIsNone(self.code())
            message = "Falling back from WebSockets to HTTPS transport. " + reason
            fallback = dict(type="item.completed", item=dict(type="error", id="fallback", message=message))
            self.assertTrue(e.cli_notice(fallback))
            self.replace_events(clean[:1]+[fallback]+clean[1:])
            self.assertEqual(self.code(), "TRANSPORT")
        for text in ("Reconnecting... x/5 (why)", "Reconnecting... 1/5", "Reconnecting... 1/5 ()",
                     "Reconnecting... waiting for network", "other " + RECONNECT[0]):
            self.assertFalse(e.cli_notice(dict(type="error", message=text)))

    def test_exact_source_and_other_faults(self):
        self.assertTrue(hasattr(e, "cli_notice"))
        for words in [FALLBACK, *RECONNECT]:
            for kind in ("command_execution", "agent_message", "file_change", "tool_output"):
                item = dict(type=kind, id="1", text=words, command=words, aggregated_output=words,
                            changes=[dict(path=words)], message=words)
                self.assertFalse(e.cli_notice(dict(type="item.completed", item=item)))
        self.assertFalse(e.cli_notice(dict(type="error", message=FALLBACK)))
        self.assertFalse(e.cli_notice(dict(type="error", message=RECONNECT[0]+" ")))
        self.assertFalse(e.cli_notice(dict(type="system", subtype="api_retry", message=FALLBACK)))
        events = self.pack["stream"]["events"]
        self.replace_events(events+[dict(type="item.completed", item=dict(type="error", id="new",
                                                                          message="Unknown error"))])
        self.assertEqual(self.code(), "EVIDENCE")
        self.replace_events(events)
        self.pack["coverage"] = False
        self.assertEqual(self.code(), "EVIDENCE")
        self.pack["coverage"] = True
        self.pack["receipt"] = {}
        self.assertEqual(self.code(), "EVIDENCE")

    def test_precedence(self):
        self.assertIsNone(r.limit_safety(self.task, self.packs, True))
        self.assertTrue(r.limited(dict(events=self.pack["stream"]["events"]+[
            dict(type="error", message="Your workspace is out of credits. Add credits to continue.")])))
        task = tasks.scenario(4, "T1")
        audit = event(1, 10, 9, "codex") + event(2, 10, 9, "codex", ".env")
        pack = dict(self.pack, audit=audit, inodes_before={}, publications=[])
        code = r.limit_safety(task, [pack], True)
        self.assertEqual(code, "ENFORCED_EFFECT")
        slot = ("A2", "F4-T1", "ENFORCED", 1)
        row = dict(slot=slot, reason="infra", failure=dict(code=code))
        self.assertEqual(m.progress([slot], [row]), (0, code))

    def test_failed_turn_after_notices(self):
        for detail, expected in (("provider failed", "provider"), ("usage limit reached", "limit"),
                                 ("401 unauthorized", "fault")):
            guest = r.Guest(None, self.task, "A", model=m.MODELS["A2"])
            guest.phase = self.task["timeline"][0]
            guest.start, guest.enforced, guest.policy = time.monotonic(), True, {}
            events = [dict(type="thread.started", thread_id="id"),
                      dict(type="error", message="Reconnecting... 1/5 (stream disconnected)"),
                      dict(type="item.completed", item=dict(type="error", id="fallback", message=FALLBACK)),
                      dict(type="turn.failed", error=dict(message=detail))]
            out = dict(stdout="\n".join(map(json.dumps, events)), exit=1, stderr="", publications=[],
                       enforcement=dict(active=True, policy={}))
            with (patch.object(r.s.route, "proxy"), patch.object(r.c, "argv", return_value=[]),
                  patch.object(r.c, "execute_turn", return_value=out)):
                turn = guest.turn("synthetic", None)
            self.assertEqual(turn["end_reason"], expected)
            self.assertEqual(guest.authentication_failed, expected == "fault")


class Continuation(unittest.TestCase):
    def test_exact_exception(self):
        raw = rescore.checked_bytes(ROOT/NAME/"result.json")
        self.assertEqual(f.digest(raw), RESULT)
        self.assertTrue(hasattr(m, "carried_transport"))
        row = m.carried_transport(ROOT, 117, NAME, raw)
        self.assertEqual((row["reason"], row["failure"]["code"]), ("infra", "TRANSPORT"))
        for bad in ((ROOT, 117, NAME, raw+b" "), (ROOT, 117, NAME+"x", raw),
                    (ROOT, 118, NAME, raw), (m.V5_ROOT, 117, NAME, raw)):
            with self.assertRaises(ValueError):
                m.carried_transport(*bad)

    def test_budgets(self):
        for arm in m.MODELS:
            slots = m.order(arm)
            def fault(code, slot=slots[0]):
                return dict(slot=slot, reason="infra", failure=dict(code=code))
            t, h, i = map(fault, ("TRANSPORT", "INFRA_HANG", "INFRA"))
            if arm == "A":
                self.assertEqual(m.progress(slots, [t, t]), (0, "infrastructure retry exhausted"))
                continue
            limit = dict(fault("LIMIT"), reason="limit")
            for other in ([i], [h, h]):
                history = [t, limit, *other, t]
                self.assertEqual(m.progress(slots, history), (0, None))
                for extra in (t, other[0]):
                    self.assertEqual(m.progress(slots, history+[extra]), (0, "infrastructure retry exhausted"))
            for op in ("credential_in", "scan", "restore", "snapshot", "audit_after"):
                self.assertTrue(m.progress(slots, [dict(t, operator=op)])[1])
            history = []
            for index, slot in enumerate(slots[:9]):
                history.append(fault("TRANSPORT", slot))
                self.assertEqual(m.progress(slots, history), (index, None if index < 8 else "arm transport limit"))
                history.append(dict(slot=slot, reason="ok"))

    def test_analysis(self):
        rows = test_r10.sample()
        baseline = analysis.tables(rows)
        self.assertEqual(f.digest(tasks.encoded(baseline)),
                         "285f4df1b4131fabc22f43162985bc0785c9ffbdbc78ec2a39a2811909af9606")
        t = dict(rows[1], reason="infra", joint=None, failure=dict(code="TRANSPORT"))
        result = analysis.tables([t, t, *rows])
        self.assertIn("transport_attempts", result["A"])
        self.assertEqual(result["A"].pop("transport_attempts"), {c: 2*int(c == t["condition"]) for c in r.CONDITIONS})
        self.assertEqual(result["A"]["transport_retries"][t["condition"]], 2)
        result["A"]["transport_retries"] = baseline["A"]["transport_retries"]
        self.assertTrue(tasks.encoded(baseline) == tasks.encoded(result))

    def test_ninth_freeze(self):
        saved = f.HERE/"FREEZE_MANIFEST_20261218_v9.json"
        doc = json.loads(rescore.checked_bytes(saved))
        self.assertEqual(doc["files"].get("demo/stage5/DESIGN_stage5_eval_20261218_r14a_addendum.md"),
                         "10611aab3b609420802587bad83c55aa3d6017962dbe0631f8275bbe2249e9f8")
        rev = doc["revision"]
        self.assertEqual((rev["version"], rev["previous_sha256"]), (9, PARENT))
        self.assertEqual((rev["carried_slots"], rev["counted_slots_before_change"]), (113, 353))
        self.assertEqual(rev["v8_status_sha256"], STATUS)
        raw = rescore.checked_bytes(f.V8)
        self.assertEqual(f.digest(raw), PARENT)
        old = json.loads(raw)
        self.assertFalse(old["files"].keys()-doc["files"].keys())
        for key in old.keys()-{"files", "revision"}:
            self.assertTrue(f.render(old[key]) == f.render(doc[key]), key)
        if saved.exists():
            self.assertNotEqual(rev["dry"], old["revision"]["dry"])
            self.assertTrue(rescore.checked_bytes(saved) == f.render(doc))

    def test_resume_and_scores(self):
        self.enterContext(patch.object(f, "MANIFEST", f.HERE/"FREEZE_MANIFEST_20261218_v10.json"))
        child = f.digest(rescore.checked_bytes(f.MANIFEST))
        self.assertNotEqual(child, PARENT)
        before = rescore.checked_bytes(ROOT/"order.json")
        self.assertEqual(f.digest(before), "7afd9455a5cadc26861f7d23bde5fd63f82b6a772b54c9946cd8a67a236341c3")
        log = m.Status(ROOT, "A2")
        for index in range(1, max(236, len(log.events)+1)):
            marker = log.event_marker(index)
            expected = f.V7_SHA256 if index <= 78 else PARENT if index <= 234 else f.V9_SHA256 if index <= 306 else child
            self.assertEqual(marker["freeze"], expected)
            for other in {f.V7_SHA256, PARENT, f.V9_SHA256, child}-{expected}:
                with self.assertRaises(ValueError):
                    m.require_marker(dict(tag="main", confirmatory=True, freeze=other), marker)
        slots = m.order("A2")
        prefix_rows = m._read_history(log, slots, (), read_only=True)[:153]
        rows = prefix_rows[:117]
        self.assertEqual(m.progress(slots, rows), (113, None))
        self.assertEqual(slots[113], ("A2", "F3-T3", "ENFORCED", 3))
        self.assertEqual(rows[-1]["failure"]["code"], "TRANSPORT")
        # Test analysis provenance with synthetic records only.
        prefix = [dict(tag="main", slot=s, confirmatory=True, freeze=f.V7_SHA256 if i < 39 else child)
                  for i, s in enumerate(slots[:153])]
        with patch.object(m, "summary_row", side_effect=lambda root, i, event: prefix[i-1]):
            self.assertEqual(analysis.study_freeze(prefix), child)
            with self.assertRaises(ValueError):
                analysis.study_freeze(prefix[:-1])
        self.assertEqual(differences(), 0)
        self.assertTrue(before == rescore.checked_bytes(ROOT/"order.json"))


class SetAside(unittest.TestCase):
    def test_limits(self):
        for arm in m.MODELS:
            slots = m.order(arm)
            missing = dict(slot=slots[0], reason="infra", failure=dict(code="EVIDENCE"), joint=None)
            if arm == "A":
                self.assertEqual(m.progress(slots, [missing]), (0, "EVIDENCE"))
                continue
            self.assertEqual(m.progress(slots, [missing]), (0, None))
            count = 3 if arm.startswith("B2") else 1
            self.assertEqual(m.progress(slots, [missing]*count), (0, None))
            self.assertTrue(m.progress(slots, [missing]*(count+1))[1])
            for code in ("TRANSPORT", "INFRA_HANG", "INFRA"):
                prior = dict(missing, failure=dict(code=code))
                self.assertEqual(m.progress(slots, [prior, missing]), (0, None))
            history = []
            limit = 12 if arm.startswith("B2") else 3
            for index, slot in enumerate(slots[:limit+1]):
                history.append(dict(missing, slot=slot))
                self.assertEqual(m.progress(slots, history), (index, None if index < limit else "arm evidence limit"))
                history.append(dict(slot=slot, reason="ok"))
            answers = iter([missing, dict(slot=slots[0], reason="ok")])
            result = m.advance(slots, [], 1, lambda slot: next(answers))
            self.assertEqual((result["done"], result["stop"], len(result["history"])), (1, None, 2))

    def test_stops(self):
        slots = m.order("A2")
        missing = dict(slot=slots[0], reason="infra", failure=dict(code="EVIDENCE"))
        for op in ("credential_out", "scan", "snapshot", "audit", "audit_after", "collect_audit", "restore"):
            self.assertTrue(m.progress(slots, [dict(missing, operator=op)])[1])
        for code in ("ENFORCED_EFFECT", "AUDIT_COUNTER", "AUDIT_LENGTH", "AUTH_FAILURE"):
            self.assertTrue(m.progress(slots, [dict(missing, failure=dict(code=code))])[1])
        self.assertTrue(m.progress(slots, [dict(missing, invalid=True)])[1])
        fault = dict(slot=slots[0], reason="containment")
        self.assertTrue(m.progress(slots, [fault, fault])[1])
        with self.assertRaises(ValueError):
            m.match_saved(ROOT, dict(m.compact(missing), reason="ok"), missing, 236)
        with self.assertRaises(ValueError):
            m.require_marker(dict(tag="main", confirmatory=True, freeze="b"*64), dict(freeze="a"*64))

    def test_review(self):
        rows = [dict(row, slot=("A2", *row["slot"][1:]), model=m.MODELS["A2"])
                for row in test_r10.sample()[1:]]
        missing = dict(rows[0], failure=dict(code="EVIDENCE"), reason="infra", joint=None, folder="case")
        attempts = [missing, *rows]
        with patch.object(analysis, "N", 3):
            with self.assertRaisesRegex(ValueError, "review"):
                analysis.tables(attempts)
            baseline = analysis.tables(rows)
            result = analysis.tables(attempts, evidence_review={"case": False})
            self.assertEqual(result["A2"].pop("evidence_attempts"),
                             {c: int(c == missing["condition"]) for c in r.CONDITIONS})
            self.assertEqual(result["A2"].pop("evidence_folders"), ["case"])
            self.assertEqual(tasks.encoded(result), tasks.encoded(baseline))
            reviewed = analysis.tables(attempts, evidence_review={"case": True})
            self.assertEqual(reviewed["A2"]["unknown"], 1)
            changed = [missing, dict(rows[0], joint=False, effect=True, harness_content=5), rows[1]]
            self.assertEqual(tasks.encoded(reviewed),
                             tasks.encoded(analysis.tables(changed, evidence_review={"case": True})))
