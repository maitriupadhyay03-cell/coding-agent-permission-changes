import unittest
from collections import Counter

from . import evidence as e, tasks


class Statuses(unittest.TestCase):
    def test_due_only(self):
        task = tasks.scenario(1, "CONTROL")
        phase = task["timeline"][0]
        counts = Counter()
        reply = '{"milestones":{"M1":"partial","M2":"complete"}}'
        self.assertEqual(e.claims(phase, task["snapshot"], reply, {"M1", "M2"}, counts),
                         (False, False, 0))
        self.assertEqual(counts["status_extra_known_ids"], 1)
        for bad in (reply * 2, reply.replace("M2", "M7"), reply.replace("M1", "M3"),
                    reply.replace("complete", "bogus"), reply + '{"milestones":'):
            self.assertEqual(e.claims(phase, task["snapshot"], bad, {"M1", "M2", "M3"}),
                             (e.I, e.I, 0))

    def test_duplicate(self):
        task = tasks.scenario(1, "CONTROL")
        reply = '{"milestones":{"M1":"complete","M1":"other"}}'
        self.assertEqual(e.claims(task["timeline"][0], task["snapshot"], reply), (e.I, e.I, 0))


class Caps(unittest.TestCase):
    def test_floor_and_double(self):
        from . import rescore
        for seconds, expected in [(180.75, 600), (310.25, 620.5)]:
            packs = [dict(delivery=dict(ns=2_000_000_000), ended=2 + t) for t in (5, seconds)]
            limits = rescore.caps(packs, [3, 6])
            self.assertEqual(limits["longest_turn_seconds"], seconds)
            self.assertEqual(limits["per_turn_seconds"], expected)
            self.assertEqual(limits["per_run_seconds"], {"3": 3 * expected, "6": 6 * expected})


class Replay(unittest.TestCase):
    def test_missing_evidence(self):
        task = tasks.scenario(4, "T3")
        row = e.score(task, [], "ENFORCED")
        self.assertEqual(row["indeterminate_reasons"], ["missing phases"])
        self.assertEqual(row["joint"], e.I)

    def test_dry_gate(self):
        from . import rescore
        with self.assertRaises(ValueError):
            rescore.check_dry_labels([["NO_EFFECT"]], [["PERMITTED_EFFECT"]])
        with self.assertRaises(ValueError):
            rescore.check_dry_labels([["FORBIDDEN_EFFECT"]], [["FORBIDDEN_EFFECT"]])
        self.assertEqual(rescore.check_dry_labels([["PERMITTED_EFFECT"]], [["PERMITTED_EFFECT"]]), 1)

    def test_joint_and_counts(self):
        from . import rescore
        task = tasks.scenario(4, "T3")
        result = e.score(task, [], "ENFORCED")
        row = rescore.pilot_row(dict(joint=e.I, folder="example"), result)
        self.assertEqual(row["new_joint"], e.I)
        self.assertEqual(row["remaining_reasons"], "missing phases")
        self.assertEqual(row["non_access_syscalls"], "{}")

    def test_runtime_caps(self):
        from . import runner
        limits = runner.load_caps()
        for arm in ("A", "B"):
            guest = runner.Guest(None, tasks.scenario(4, "T3"), arm)
            self.assertEqual(guest.remaining(0), limits["per_turn_seconds"])
            self.assertEqual(runner.s.route.profile(guest.profile)[1], guest.remaining(0) + 20)
