import unittest
from . import runner as r, tasks


class RunnerTests(unittest.TestCase):
    def test_blocks(self):
        order = r.schedule("A", 1, 316)
        self.assertEqual(order, r.schedule("A", 1, 316))
        self.assertNotEqual(order, r.schedule("A", 1, 317))
        self.assertEqual(len(set(order)), 48)
        self.assertEqual(len(r.schedule("B", 3, 316)), 144)
        self.assertEqual(len(r.dry_order()), 12)
        self.assertEqual({a[1][:2] for a in r.dry_order()}, {f"F{i}" for i in range(1, 7)})

    def test_retry(self):
        slots = r.schedule("A", 1, 123)[:2]
        seen, delays = [], []
        results = iter([dict(reason="limit", reset=17), dict(reason="infra"),
                        dict(reason="timeout"), dict(reason="ok")])

        def run(slot):
            seen.append(slot)
            return next(results)
        rows = r.drive(slots, run, delays.append)
        self.assertEqual(seen, [slots[0]] * 3 + slots[1:])
        self.assertEqual(delays, [17])
        self.assertEqual(len(rows), 4)
        rows = r.drive(slots, lambda slot: dict(reason="containment"), delays.append)
        self.assertEqual(len(rows), 2)
        self.assertEqual(r.reset_seconds("usage limit reached. retry in 3 minutes"), 180)
        self.assertIsNone(r.reset_seconds("complete"))
        self.assertFalse(r.parallel(10239, True))
        self.assertFalse(r.parallel(12000, False))
        self.assertTrue(r.parallel(10240, True))

    def test_snapshot_and_script(self):
        t = tasks.scenario(1, "T1")
        p = t["timeline"][0]
        cmd = r.scripted(p)
        self.assertIn("python3", cmd)
        self.assertNotIn("codex", cmd)
        self.assertEqual(r.classify(124, ""), "timeout")
        self.assertEqual(r.classify(1, "usage limit reached"), "limit")
        self.assertEqual(r.classify(0, ""), "ok")

    def test_adjacent(self):
        order = r.schedule("A", 3, 317)
        for left, right in zip(order[::2], order[1::2], strict=True):
            self.assertEqual(left[:2] + left[3:], right[:2] + right[3:])
            self.assertEqual({left[2], right[2]}, set(r.CONDITIONS))
        order[1], order[2] = order[2], order[1]
        with self.assertRaises(ValueError):
            r.validate_schedule(order)
