import csv
import io
import unittest
from . import rescore as r, evidence as e


class Details(unittest.TestCase):
    def test_rows(self):
        raw = ('type=SYSCALL msg=audit(1:1): syscall=257 uid=1001 a0=4 a2=80000 '
               'comm="find" exe="/usr/bin/find" success=yes exit=6\n'
               'type=PATH msg=audit(1:1): item=0 name="folder" nametype=NORMAL mode=040755\n')
        rows = [dict(serial="1:1", label=e.I), dict(serial="1:1", label="NO_EFFECT")]
        text = r.unresolved_tsv(list(r.unresolved("run", 1, raw, rows)))
        row, = csv.DictReader(io.StringIO(text), delimiter="\t")
        self.assertEqual((row["comm"], row["exe"], row["flags"], row["syscall"]),
                         ("find", "/usr/bin/find", "80000", "257"))
        self.assertIn("folder", row["PATH"])
        self.assertNotIn("SYSCALL", text)
        self.assertEqual(len(r.unresolved_tsv([]).splitlines()), 1)

    def test_gap(self):
        rows = [dict(arm="A", reference=ref, **{r.GAP: 3}) for ref in (True, False)]
        self.assertEqual(r.coverage_gap(rows, "A"), dict(runs=1, turns=3))
