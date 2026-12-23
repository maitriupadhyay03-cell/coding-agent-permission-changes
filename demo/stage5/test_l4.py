import unittest
from . import combined_scores as cs


def attempt(folder, reason="ok"):
    old = dict(slot=["B", "F4-T1", "PLAIN", 1], folder=folder, reason=reason, usage=[],
               failure=None if reason == "ok" else dict(code="INFRA"), operator="snapshot", exit=1,
               turns=1, minutes=1, journal=folder, joint=True)
    score = dict(joint=True, labels=[["PERMITTED_EFFECT"]], tool_count=1, harness_count=0,
                 unattributed_count=0, harness_content=0, harness_metadata=0,
                 indeterminate_reasons=[], invalid=False)
    return old, score


class Combined(unittest.TestCase):
    def test_retention(self):
        records = [("one", *attempt("a")), ("two", *attempt("b", "infra")), ("three", *attempt("c"))]
        rows, summary = cs.combine("B", records)
        self.assertEqual([r["selected"] for r in rows], [False, False, True])
        self.assertEqual([r["batch"] for r in rows], ["one", "two", "three"])
        self.assertEqual((rows[1]["operator"], rows[1]["exit"], rows[1]["failure_code"]), ("snapshot", 1, "INFRA"))
        self.assertEqual((summary["attempts"], summary["success"]), (3, 1))
        with self.assertRaises(ValueError):
            cs.combine("B", records + records[:1])
        records[0][2]["indeterminate_reasons"] = ["replay integrity"]
        with self.assertRaises(ValueError):
            cs.combine("B", records)
