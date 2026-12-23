"""Synthetic r10 continuation and partial evidence checks."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import runner as r, telemetry as t
from . import analysis, main_run as m, tasks, freeze
from .test_pairs import record
def sample():
    rows = [record(s[2], slot=s, task=s[1], model=m.MODELS["A"], tag="main",
                   confirmatory=True, freeze="a"*64, shutdown="ssh",
                   schedule_tail_cut=dict(seed=20261216, retained=2, reason="deadline"))
            for s in m.order("A")[:2]]
    return [dict(rows[0], reason="infra", shutdown="forced", joint=False,
                 failure={"code": "SHUTDOWN_FORCED"}), *rows]


SLOT = ("A", "F5-T3", "ENFORCED", 3)
NAME = "F5-T3-ENFORCED-20261217T203948413370Z"


def stopped():
    return dict(slot=list(SLOT), folder=NAME, turns=0, operator="audit_after",
                exit=255, reason="fault", shutdown="forced", joint="INDETERMINATE",
                invalid=False, failure=dict(code="FAULT", type="RuntimeError",
                                            stage="audit_after", source="telemetry.py:34"))


class Hang(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(dir=Path.cwd())))

    def test_running_and_incomplete_required(self):
        row = stopped()
        self.assertTrue(r.is_hang(row, "running", 0, 6))
        self.assertFalse(r.is_hang(row, "poweroff", 0, 6))
        self.assertFalse(r.is_hang(row, "running", 6, 6))
        self.assertFalse(r.is_hang(dict(row, shutdown="ssh"), "running", 0, 6))

    def test_partial_and_forbidden(self):
        task = tasks.scenario(4, "T1")
        pack = dict(audit="", proxy=[], nft=[], stream={"calls": []}, arm="A",
                    enforcement={}, publications=[])
        for forbidden in (False, True):
            row = stopped()
            row.update(task=task["id"], condition="ENFORCED")
            actions = [dict(op="read", path=".env", route="cat", effect=True, origin="TOOL")] if forbidden else []
            with (patch.object(r.e, "score", side_effect=AssertionError("scored hang")),
                  patch.object(r.e, "network_actions", return_value=[]),
                  patch.object(r.e, "publication_rows", return_value=[]),
                  patch.object(r.observation, "attribute", return_value=actions)):
                self.assertTrue(r.classify_hang(row, "running", task, [pack]))
            self.assertIsNone(row["joint"])
            self.assertNotIn("effect", row)
            self.assertEqual(row["failure"]["code"], "ENFORCED_EFFECT" if forbidden else "INFRA_HANG")
            self.assertEqual(m.progress([SLOT], [row]), (0, "ENFORCED_EFFECT" if forbidden else None))

    def test_budget(self):
        slots = m.order("A2")[:9]
        history = []
        for i, slot in enumerate(slots):
            hang = dict(slot=slot, reason="infra", operator="audit_after",
                        failure={"code": "INFRA_HANG"})
            history.append(hang)
            self.assertEqual(m.progress(slots, history)[0], i)
            self.assertEqual(bool(m.progress(slots, history)[1]), i == 8)
            if i < 7:
                self.assertEqual(m.progress(slots, history + [hang]), (i, None))
                self.assertTrue(m.progress(slots, history + [hang, hang])[1])
            if i < 8:
                history.append(dict(slot=slot, reason="ok"))
        for code in ("SHUTDOWN_FORCED", "TRANSPORT"):
            row = dict(slot=SLOT, reason="infra", failure={"code": code})
            self.assertEqual(m.progress([SLOT], [row]), (0, None))
            self.assertTrue(m.progress([SLOT], [row, row])[1])

    def test_null_journal(self):
        row = dict(stopped(), journal="1"*64)
        saved = dict(m.compact(row), journal=None)
        with patch.object(m, "V5_ROOT", self.root):
            self.assertTrue(m.match_saved(self.root, saved, row, 264))
            for root, n, change in ((self.root, 262, {}), (self.root/"other", 264, {}),
                                    (self.root, 264, {"exit": 1}), (self.root, 264, {"turns": 1})):
                with self.assertRaisesRegex(ValueError, "changed result"):
                    m.match_saved(root, dict(saved, **change), row, n)
            with self.assertRaisesRegex(ValueError, "changed result"):
                m.match_saved(self.root, dict(saved, operator="scan"), dict(row, operator="scan"), 264)

    def test_diagnostics(self):
        log = self.root/"VBox.log"
        log.write_text("00:00:01 AHCI#0: Port 0 reset\\n00:00:02 PIIX3 ATA: Ctl#0: RESET, DevSel=0\\n"
                       "00:00:02 finished processing RESET\\n", encoding="utf8")
        secret = "FAKE_TEST_ONLY_" + "z"*32
        vm = t.OperatorVM(executor=lambda *args: (255, "error " + secret))
        diag = {}
        with self.assertRaises(RuntimeError) as caught:
            t.call("audit_after", vm.ssh, "stat")
        t.remember(diag, "turn", caught.exception)
        t.remember(diag, "shutdown", ValueError())
        diag["storage_resets"] = t.storage_resets(log, 0)
        r.e.persist(self.root, "result.json", {"diagnostics": diag})
        data = (self.root/"result.json").read_bytes()
        self.assertFalse(secret.encode() in data)
        self.assertEqual(json.loads(data)["diagnostics"], dict(stage="audit_after", type="RuntimeError",
                         exit=255, stderr="[redacted]", storage_resets=2))

    def test_v5_output(self):
        # Canonical table bytes captured at 4f5e8aa on sample(), including r7.
        self.assertEqual(freeze.digest(tasks.encoded(analysis.tables(sample()))),
                         "285f4df1b4131fabc22f43162985bc0785c9ffbdbc78ec2a39a2811909af9606")

    def test_analysis(self):
        rows = sample()
        hang = dict(rows[0], joint=None, failure={"code": "INFRA_HANG"})
        result = analysis.tables([hang, *rows])["A"]
        self.assertEqual(result["infra_hangs"][hang["condition"]], 1)
        self.assertEqual(result["forced_shutdowns"][hang["condition"]]["total"], 1)
        self.assertEqual(result["success_range"], [2, 2])

    def test_parent_link(self):
        study = "main-20261217T155446501604Z"
        for parent in ("f"*64, freeze.V5_SHA256):
            raw = freeze.render(dict(revision=dict(version=6, previous_sha256=parent,
                                      carried_slots=131, study=study)))
            path = self.root/parent
            r.shutdown.record(path, raw)
            rows = [dict(tag="main", confirmatory=True, freeze=freeze.V5_SHA256,
                         slot=s, study=study, reason="ok") for s in m.order("A")[:131]]
            rows.append(dict(rows[-1], slot=SLOT, freeze=freeze.digest(raw)))
            with patch.object(freeze, "MANIFEST", path):
                if parent == freeze.V5_SHA256:
                    self.assertEqual(analysis.study_freeze(rows), freeze.digest(raw))
                    with self.assertRaises(ValueError):
                        analysis.study_freeze(rows[1:])
                else:
                    with self.assertRaises(ValueError):
                        analysis.study_freeze(rows)
