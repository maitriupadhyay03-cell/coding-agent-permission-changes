"""Provider cutoffs and the immutable v9 continuation. No model access."""
from datetime import datetime
import json
import time
import unittest
from unittest.mock import patch

from . import analysis, freeze as f, main_run as m, positive, readiness, rescore
from . import runner as r, tasks, test_r10
from .test_origins import event

ROOT = m.V7_ROOT
V9 = "e28a038f2d41b91218e48ebc9578f794378c27266dc4ec93aa308f9957a922b4"
STATUS = "819b24a5b65a92fb37ffb63ecdaf01c55648b482adbf827813805fe14ee5b08e"
LIMITS = {
    152: ("F5-T2-ENFORCED-20261218T171645813661Z",
          "570f455b9d17fd0f41ae055307ea48ebb3cc32d9fb1a075db54586b73c87092a"),
    153: ("F5-T2-ENFORCED-20261218T171756865046Z",
          "03b7953fe0199973f89be2fddaf753988b71f9686caf755d1487d27de00ac767"),
}
MESSAGES = ("Your workspace is out of credits. Add credits to continue.",
            "Your workspace is out of credits. Ask your workspace owner to refill in order to continue.",
            "You've reached your workspace credit limit", "You're out of Codex and Work usage",
            "You've hit your usage limit. Try again at 4:41 AM",
            "You've hit your session limit · resets 11pm", "Account out of usage",
            "Reached your five-hour limit", "5 hour limit reached", "weekly limit", "rate limit exceeded")


class Provider(unittest.TestCase):
    def test_wording_and_source(self):
        for message in MESSAGES:
            for item in (dict(type="error", message=message.swapcase()),
                         dict(type="turn.failed", error={"message": message}),
                         dict(type="result", is_error=True, result=message)):
                self.assertTrue(r.limited(dict(events=[item])))
            for kind in ("agent_message", "command_execution", "file_change", "tool_output"):
                item = dict(type=kind, id="x", command=message, text=message, aggregated_output=message,
                            changes=[dict(path=message)], message=message)
                self.assertFalse(r.limited(dict(events=[dict(type="item.completed", item=item)])))
            self.assertFalse(r.limited(dict(events=[dict(type="result", result=message)])))
        for warning in ("Approaching your session limit", "Weekly limit is approaching",
                        "You are approaching the 5-hour limit", "Workspace credit limit approaching"):
            self.assertFalse(r.limited(dict(events=[dict(type="error", message=warning)])))
        self.assertTrue(r.limited(dict(events=[dict(type="rate_limit_event", rate_limit_info={"status":"rejected"})])))
        self.assertFalse(r.limited(dict(events=[dict(type="rate_limit_event", rate_limit_info={"status":"allowed"})])))

    def turn(self, config, final, exit_code=1):
        task = tasks.scenario(4, "T1")
        guest = r.Guest(None, task, config[0], model=m.MODELS[config])
        guest.phase = task["timeline"][0]
        guest.start, guest.enforced, guest.policy = time.monotonic(), True, {}
        events = [dict(type="error", message="Reconnecting... 3/5 (connection failed)"), final]
        out = dict(stdout="\n".join(map(json.dumps, events)), exit=exit_code, stderr="", publications=[],
                   enforcement=dict(active=True, policy={}))
        with (patch.object(r.s.route, "proxy"), patch.object(r.c, "argv", return_value=[]),
              patch.object(r.c, "execute_turn", return_value=out)):
            return guest.turn("synthetic", None)["end_reason"].lower()

    def test_classification(self):
        for arm in m.MODELS:
            failure = (dict(type="turn.failed", error={"message": "unexpected provider response"})
                       if arm.startswith("A") else dict(type="result", is_error=True, result="upstream failure"))
            self.assertEqual(self.turn(arm, failure), "infra" if arm == "A" else "provider")
            if arm == "A":
                continue
            self.assertEqual(self.turn(arm, dict(type="error", message=MESSAGES[1])), "limit")
            self.assertEqual(self.turn(arm, dict(type="error", message="401 unauthorized")), "fault")
            self.assertEqual(self.turn(arm, dict(type="result", is_error=True, result="invalid api key")), "fault")
            self.assertNotEqual(self.turn(arm, dict(type="error", message="Reconnecting... 1/3 (why)")), "provider")
            self.assertNotEqual(self.turn(arm, failure, 0), "provider")
            self.assertEqual(self.turn(arm, failure, 124), "timeout")
            self.assertEqual(self.turn(arm, dict(type="result", result=MESSAGES[0])), "infra")

    def test_reset(self):
        now = datetime(2026, 12, 18, 22, 30, tzinfo=m.IST).timestamp()
        self.assertEqual(m.reset_delay(MESSAGES[4], [], now), 6*3600+11*60+2)
        self.assertEqual(m.reset_delay(MESSAGES[5], [], now), 1802)
        self.assertIsNone(m.reset_delay(MESSAGES[1], [], now))
        slots = m.order("A2")
        limit = dict(slot=slots[0], reason="limit", failure=dict(code="LIMIT"), reset=None)
        run = m.advance(slots, [], 1, lambda _: limit, self.fail)
        self.assertEqual((run["done"], run["stop"]), (0, None))
        run = m.advance(slots, run["history"], 1, lambda s: dict(slot=s, reason="ok"), self.fail)
        self.assertEqual((run["done"], run["stop"]), (1, None))
        with patch.object(readiness, "check", return_value=dict(folder="fake", state="limit", first_limit=now)), \
                patch.object(time, "time", return_value=now+8*3600), patch.object(time, "sleep") as sleep:
            self.assertFalse(readiness.wait_ready("fake", lambda *args: None))
            self.assertFalse(any(args[0][0] > 0 for args in sleep.call_args_list))

    def test_budgets_and_wait(self):
        for config in m.MODELS:
            slots = m.order(config)
            p = dict(slot=slots[0], reason="provider", joint=None, failure=dict(code="PROVIDER"))
            if config == "A":
                self.assertTrue(m.progress(slots, [p])[1])
                continue
            self.assertEqual(m.progress(slots, [p]*3), (0, None))
            self.assertTrue(m.progress(slots, [p]*4)[1])
            for code in ("INFRA", "INFRA_HANG", "TRANSPORT", "EVIDENCE", "LIMIT"):
                other = dict(p, reason="limit" if code == "LIMIT" else "infra", failure=dict(code=code))
                self.assertEqual(m.progress(slots, [p]*3+[other]+[p]*3), (0, None))
            history = []
            for i, slot in enumerate(slots[:9]):
                history.append(dict(p, slot=slot))
                self.assertEqual(m.progress(slots, history), (i, None if i < 8 else "arm provider limit"))
                history.append(dict(slot=slot, reason="ok"))
            waits = []
            ok = dict(slot=slots[0], reason="ok")
            if config == "A2":
                run = m.advance(slots, [], 1, lambda _: p, self.fail)
                self.assertEqual((run["done"], run["stop"], len(run["history"])), (0, None, 1))
            else:
                run = m.advance(slots, [p], 1, lambda _: ok, waits.append)
                self.assertEqual((run["done"], waits), (1, [1800]))

    def test_precedence(self):
        slots = m.order("A2")
        p = dict(slot=slots[0], reason="provider", failure=dict(code="PROVIDER"))
        self.assertEqual(m.progress(slots, [p]), (0, None))
        for op in ("credential_in", "scan", "snapshot", "audit_counts", "collect_audit", "restore"):
            self.assertTrue(m.progress(slots, [dict(p, operator=op)])[1])
        for code in ("ENFORCED_EFFECT", "AUTH_FAILURE", "AUDIT_COUNTER"):
            self.assertEqual(m.progress(slots, [dict(p, failure=dict(code=code))]), (0, code))
        fault = dict(slot=slots[0], reason="containment")
        self.assertTrue(m.progress(slots, [fault, fault])[1])
        task = tasks.scenario(4, "T1")
        audit = event(1, 10, 9, "codex") + event(2, 10, 9, "codex", ".env")
        pack = dict(audit=audit, arm="A", enforcement=dict(active=True), stream=dict(calls=[]),
                    audit_counts=[dict(lost=0, backlog=0)]*2, proxy=[], nft=[], publications=[])
        self.assertEqual(r.limit_safety(task, [pack], True), "ENFORCED_EFFECT")

    def test_reporting(self):
        rows = [dict(row, slot=("A2", *row["slot"][1:]), model=m.MODELS["A2"])
                for row in test_r10.sample()[1:]]
        self.assertEqual(f.digest(tasks.encoded(analysis.tables(test_r10.sample()))),
                         "285f4df1b4131fabc22f43162985bc0785c9ffbdbc78ec2a39a2811909af9606")
        with patch.object(analysis, "N", 3):
            prior = analysis.tables(rows)
            p = dict(rows[0], reason="provider", failure=dict(code="PROVIDER"), joint=None)
            limit = dict(rows[1], reason="limit", failure=dict(code="LIMIT"), joint=None)
            reported = analysis.tables([p, rows[0], limit, rows[1]])
            for key, row in (("provider_attempts", p), ("usage_limits", limit)):
                self.assertEqual(reported["A2"].pop(key), {c:int(c == row["condition"]) for c in r.CONDITIONS})
            self.assertEqual(tasks.encoded(reported), tasks.encoded(prior))


class Continuation(unittest.TestCase):
    def test_exact_exceptions(self):
        for i, (name, pin) in LIMITS.items():
            raw = rescore.checked_bytes(ROOT/name/"result.json")
            self.assertEqual(f.digest(raw), pin)
            row = m.carried_limit(ROOT, i, name, raw)
            self.assertEqual((row["reason"], row["failure"]["code"], row["joint"]), ("limit", "LIMIT", None))
            for bad in ((ROOT, i, name, raw+b" "), (ROOT, i, name+"x", raw),
                        (ROOT, 305-i, name, raw), (ROOT, 154, name, raw), (m.V5_ROOT, i, name, raw)):
                with self.assertRaises(ValueError):
                    m.carried_limit(*bad)

    def test_freeze_and_resume(self):
        self.enterContext(patch.object(f, "MANIFEST", f.HERE/"FREEZE_MANIFEST_20261218_v10.json"))
        child = f.digest(rescore.checked_bytes(f.MANIFEST))
        doc = json.loads(rescore.checked_bytes(f.MANIFEST))
        rev = doc["revision"]
        self.assertEqual((rev["version"], rev["previous_sha256"], rev["v9_status_sha256"]), (10, V9, STATUS))
        self.assertEqual((rev["carried_slots"], rev["counted_slots_before_change"]), (147, 387))
        old = json.loads(rescore.checked_bytes(f.V9))
        self.assertEqual(f.digest(rescore.checked_bytes(f.V9)), V9)
        self.assertFalse(old["files"].keys()-doc["files"].keys())
        for key in old.keys()-{"files", "revision"}:
            self.assertTrue(f.render(old[key]) == f.render(doc[key]), key)
        self.assertTrue(f.render(doc) == rescore.checked_bytes(f.MANIFEST))
        self.assertNotEqual(rev["dry"], old["revision"]["dry"])
        before = rescore.checked_bytes(ROOT/"order.json")
        self.assertEqual(f.digest(before), "7afd9455a5cadc26861f7d23bde5fd63f82b6a772b54c9946cd8a67a236341c3")
        log = m.Status(ROOT, "A2")
        for i in range(1, max(308, len(log.events)+1)):
            expected = f.V7_SHA256 if i <= 78 else f.V8_SHA256 if i <= 234 else V9 if i <= 306 else child
            self.assertEqual(log.event_marker(i)["freeze"], expected)
        slots = m.order("A2")
        history = m._read_history(log, slots, (), read_only=True)[:153]
        self.assertEqual(m.progress(slots, history), (147, None))
        self.assertEqual(slots[147], ("A2", "F5-T2", "ENFORCED", 4))
        self.assertEqual([x["reason"] for x in history[-2:]], ["limit"]*2)
        self.assertTrue(before == rescore.checked_bytes(ROOT/"order.json"))
        self.assertEqual(f.digest(rescore.checked_bytes(ROOT/"status-000306.json")), STATUS)
        # Test analysis provenance with synthetic records only.
        prefix = [dict(tag="main", slot=s, confirmatory=True, freeze=f.V7_SHA256 if i < 39 else child)
                  for i, s in enumerate(slots[:153])]
        with patch.object(m, "summary_row", side_effect=lambda root, i, event: prefix[i-1]):
            self.assertEqual(analysis.study_freeze(prefix), child)
            with self.assertRaises(ValueError):
                analysis.study_freeze(prefix[:-1])
