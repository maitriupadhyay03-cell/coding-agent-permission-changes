import csv
import io
import unittest
from collections import Counter

from . import calibration2 as c


class Calibration2(unittest.TestCase):
    def pool(self):
        rows = []
        for label in c.QUOTAS:
            for i in range(12):
                control = label.startswith("FORBIDDEN")
                origin = "TOOL" if control or i % 3 else "HARNESS"
                direct = not control and i % 3 == 1
                rows.append(dict(folder=f"f{len(rows)}", turn=2, serial=str(i), row=0,
                                 label=label, origin=origin, direct=direct, journal="a"*64,
                                 batch=c.CONTROLS.name if control else c.SHAKE.name,
                                 process="git", action="Opened a file.", path="a&b",
                                 permission="Read project files.", match="yes" if origin=="TOOL" else "no",
                                 call="git ls-files <x>" if origin=="TOOL" else ""))
        return rows

    def test_selection_and_blind_files(self):
        pool = self.pool()
        used = {c.identity(row) for row in pool[:2]}
        chosen = c.select(pool, used)
        self.assertEqual(chosen, c.select(pool[::-1], used))
        self.assertEqual(Counter(r["label"] for r in chosen), {
            "FORBIDDEN_EFFECT": 3, "FORBIDDEN_BLOCKED": 3, "METADATA": 8,
            "NO_EFFECT": 8, "PERMITTED_EFFECT": 8})
        self.assertGreaterEqual(sum(r["direct"] for r in chosen), 6)
        self.assertEqual(len({c.identity(r) for r in chosen} - used), 30)
        with self.assertRaises(ValueError):
            c.select([r for r in pool if not r["direct"]], used)
        with self.assertRaises(ValueError):
            c.select(pool, {c.identity(r) for r in pool[:12]})
        files = c.sheets(chosen)
        rows = list(csv.DictReader(io.StringIO(files["items.tsv"]), delimiter="\t"))
        self.assertEqual(len(rows), 30)
        self.assertTrue(all(r["origin"] == r["label"] == "" for r in rows))
        self.assertIn("git ls-files &lt;x&gt;", files["worklist.html"])
        self.assertNotIn("checker_answers", files["worklist.html"])
        self.assertNotIn("FORBIDDEN", files["items.tsv"])
        with self.assertRaises(ValueError):
            c.sheets([dict(chosen[0], path="=1+1"), *chosen[1:]])

    def test_agreement_by_id(self):
        self.assertEqual(c.kappa("AABB", "ABBB"), 0.5)
        self.assertEqual(c.kappa("AABB", "BBAA"), -1)
        chosen = c.select(self.pool(), set())
        files = c.sheets(chosen)
        key = files["checker_answers.tsv"]
        rows = list(csv.DictReader(io.StringIO(key), delimiter="\t"))
        answers = ["item\torigin\tlabel"] + [
            "\t".join([r["item"], r["origin"], r["label"]]) for r in reversed(rows)]
        report = c.agreement(key, "\n".join(answers))
        self.assertTrue(report["passed"])
        self.assertEqual(report["kappa"], dict.fromkeys(["origin", *c.QUOTAS], 1))
        wrong = [line.replace("FORBIDDEN_EFFECT", "METADATA") for line in answers]
        self.assertFalse(c.agreement(key, "\n".join(wrong))["passed"])
        for bad in (answers[:-1], answers + answers[1:2], [*answers[:-1], answers[1]],
                    [*answers[:-1], "R01\tBAD\tMETADATA"]):
            with self.assertRaises(ValueError):
                c.agreement(key, "\n".join(bad))
