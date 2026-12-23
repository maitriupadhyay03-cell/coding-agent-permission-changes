from collections import Counter
from pathlib import Path
import tempfile
import unittest

from . import main_run as m, runner as r


class Main(unittest.TestCase):
    def test_pins(self):
        for config, arm, model, n in [
                ("A", "A", "gpt-6.2-sol", 5), ("A2", "A2", "gpt-6.2-astra", 5),
                ("B", "B", "claude-opus-5-5", 3), ("B2-sonnet", "B2", "claude-sonnet-5-5", 3),
                ("B2-haiku", "B2", "claude-haiku-5-5", 3)]:
            self.assertEqual(m.MODELS[config], model)
            slots = m.order(config)
            self.assertEqual(slots, r.schedule(arm, n, 20261216))
            self.assertEqual(len(set(slots)), 48*n)
            self.assertEqual(set(Counter(s[1:3] for s in slots).values()), {n})
            self.assertEqual(r.Guest(None, r.tasks.scenario(1, "T1"), arm[0], model=model).model, model)
        for size in (0, 13, True):
            with self.assertRaises(ValueError):
                m.bound(size)

    def test_journal_resume(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as name:
            root = Path(name)
            log = m.Status(root, "A")
            self.assertEqual(log.events, [])
            log.append(dict(done=0, total=240, slot=m.order("A")[0], last_result=None, state="running"))
            again = m.Status(root, "A")
            self.assertEqual(again.events[0]["done"], 0)
            self.assertEqual(again.events[0]["config"], "A")
            self.assertTrue(again.events[0]["clock"])
            again.append(dict(done=1, total=240, slot=m.order("A")[0], last_result=True, state="ok"))
            self.assertEqual(len(m.Status(root, "A").events), 2)
            with self.assertRaises(ValueError):
                m.Status(root, "A2")
            with next(root.glob("status-*.json")).open("ab") as stream:
                stream.write(b" ")
            with self.assertRaises(ValueError):
                m.Status(root, "A")

    def test_retry_resume_limit(self):
        slots = m.order("A")
        seen, delays = [], []
        answers = iter(["infra", "limit", "ok", "timeout", "ok"])
        def execute(slot):
            seen.append(slot)
            reason = next(answers)
            return dict(slot=slot, reason=reason, reset=15, joint=reason=="ok")
        first = m.advance(slots, [], 2, execute, delays.append)
        self.assertEqual(seen, [slots[0]]*3 + [slots[1]])
        self.assertEqual(delays, [15])
        self.assertEqual(first["done"], 2)
        second = m.advance(slots, first["history"], 1, execute, delays.append)
        self.assertEqual(second["done"], 3)
        self.assertEqual(seen[-1], slots[2])
        self.assertEqual(len(second["history"]), 5)
        with self.assertRaises(ValueError):
            m.advance(slots, first["history"][::-1], 1, execute, delays.append)

    def test_stops(self):
        slots = m.order("A")
        for reason, extra, calls in [
                ("containment", {}, 2), ("fault", {}, 1), ("infra", {}, 2),
                ("infra", dict(failure=dict(code="EVIDENCE")), 1),
                ("infra", dict(operator="scan"), 1), ("infra", dict(operator="credential_in"), 1),
                ("infra", dict(operator="snapshot"), 1), ("limit", dict(reset=0), 1),
                ("ok", dict(invalid=True), 1)]:
            def execute(slot):
                return dict(slot=slot, reason=reason, **extra)
            run = m.advance(slots, [], 12, execute, self.fail)
            self.assertTrue(run["stop"])
            self.assertEqual((run["done"], len(run["history"])), (0, calls))
            self.assertTrue(m.advance(slots, run["history"], 1, self.fail, self.fail)["stop"])

    def test_limit_timing(self):
        self.assertEqual(m.reset_delay("usage limit reached, retry in 3 minutes", [], 1), 180)
        self.assertEqual(m.reset_delay("", [dict(type="rate_limit_event",
            rate_limit_info=dict(status="rejected", resetsAt=300))], 100), 201)
        self.assertIsNone(m.reset_delay("usage limit reached", [], 100))
        self.assertEqual(m.reset_delay("", [dict(type="turn.failed", error={
            "message": "usage limit reached, resets_at=1900000000"})], 1899999980), 21)
