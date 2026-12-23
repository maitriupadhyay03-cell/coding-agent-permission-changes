import unittest
from . import positive


class ReplayComparison(unittest.TestCase):
    def test_json_round_trip(self):
        saved = dict(non_access_syscalls={"435": 3, "56": 24}, joint=False,
                     labels=[["FORBIDDEN_BLOCKED"]])
        live = dict(saved, non_access_syscalls={56: 24, 435: 3})
        for left, right in [(live, saved), (saved, live)]:
            positive.compare_scores(left, right)
            for bad in (dict(right, non_access_syscalls={56: 24, 435: 4}),
                        dict(right, non_access_syscalls={56: 24}),
                        dict(right, non_access_syscalls={56: 24.0, 435: 3}),
                        dict(right, labels=[["NO_EFFECT"]]), dict(right, joint=0),
                        dict(right, extra=None), {k: v for k, v in right.items() if k != "labels"}):
                with self.assertRaises(ValueError):
                    positive.compare_scores(left, bad)
