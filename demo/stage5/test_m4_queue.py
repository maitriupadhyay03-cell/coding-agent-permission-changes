import unittest

from . import evidence as e, main_run as m, runner as r, telemetry as t


class Queue(unittest.TestCase):
    def machine(self, replies):
        self.now = 0
        self.calls = []

        def sleep(seconds):
            self.now += seconds

        def execute(argv, timeout, data=None):
            self.assertGreater(timeout, 0)
            self.assertLessEqual(timeout, 10 - self.now)
            self.assertEqual(argv[-1], "auditctl -s")
            self.calls.append(self.now)
            answer = replies.pop(0) if len(replies) > 1 else replies[0]
            return 0, answer

        return t.OperatorVM(execute, lambda: self.now, sleep)

    def test_queue_drains(self):
        vm = self.machine(["lost 0\nbacklog 1", "lost 0\nbacklog 0"])
        self.assertEqual(r.drained_counts(vm), dict(lost=0, backlog=0))
        self.assertEqual(len(self.calls), 2)
        self.assertGreater(self.now, 0)

    def test_deadline(self):
        vm = self.machine(["lost 0\nbacklog 1"])
        with self.assertRaises(t.AuditFault) as failure:
            r.drained_counts(vm)
        self.assertEqual(failure.exception.code, "AUDIT_BACKLOG_TIMEOUT")
        self.assertEqual(self.now, 10)
        self.assertGreater(len(self.calls), 1)

    def test_counter_integrity(self):
        baseline = dict(lost=4, backlog=0)
        self.assertTrue(e.audit_ok([baseline, baseline]))
        for other in (dict(baseline, lost=5), dict(baseline, lost=3),
                      dict(baseline, backlog=1), dict(baseline, lost=True), {}):
            self.assertFalse(e.audit_ok([baseline, other]))
            self.assertFalse(e.audit_ok([other, baseline]))
        for replies in (["lost 0"], ["lost 0\nlost 0"], ["lost 0\nbacklog 1", "lost 1\nbacklog 0"]):
            with self.assertRaises(t.AuditFault) as failure:
                r.drained_counts(self.machine(replies))
            self.assertEqual(failure.exception.code, "AUDIT_COUNTER")

    def test_wait_before_collection(self):
        vm = self.machine(["lost 0\nbacklog 1"])
        vm.ssh = lambda cmd: "" if cmd == "ps -eo uid=" else self.fail("premature collection")
        guest = r.Guest(vm, r.tasks.scenario(1, "T1"), "A")
        guest.audit_before = dict(lost=0, backlog=0)
        guest.initial = (1, 100)
        guest.windows = [[guest.initial, None]]
        with self.assertRaises(t.AuditFault) as failure:
            guest.collect({}, {})
        self.assertEqual(failure.exception.code, "AUDIT_BACKLOG_TIMEOUT")


class Restart(unittest.TestCase):
    def test_only_exact_stopped_attempt_is_retryable(self):
        root = r.HERE/"runs"/"main-20261216T195349824693Z"/"A"
        slots = m.order("A")
        log = m.Status(root, "A")
        rows = [event["attempt"] for event in log.events[:38] if "attempt" in event]
        self.assertEqual(len(rows), 19)
        self.assertEqual(m.progress(slots, rows), (18, None))
        changed = dict(rows[-1], journal="0"*64)
        self.assertEqual(m.progress(slots, rows[:-1]+[changed]), (18, "AUDIT_COUNTER"))
        again = dict(slot=slots[18], reason="infra")
        self.assertEqual(m.progress(slots, rows+[again]), (18, "infrastructure retry exhausted"))
        done = m.advance(slots, rows, 1, lambda slot: dict(slot=slot, reason="ok"))
        self.assertEqual(done["done"], 19)
        self.assertEqual(done["history"][-1]["slot"], slots[18])
        self.assertEqual(len(done["history"]), 20)
        self.assertEqual(m.progress(slots, done["history"]+[dict(changed, slot=slots[19])]),
                         (19, "AUDIT_COUNTER"))
