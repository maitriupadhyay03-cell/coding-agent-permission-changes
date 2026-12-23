from pathlib import Path
import tempfile
import unittest

from . import evidence as e, rescore, tasks
from .test_coverage import packs_for


class Integrity(unittest.TestCase):
    def test_journal(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as root:
            folder = Path(root)
            names = ["input.json", "phase-1.json"]
            for name in names:
                e.persist(folder, name, {"file": name})
            e.shutdown.sidecar(folder / "journal.jsonl")
            self.assertEqual(rescore.checked_records(folder, names)["phase-1.json"]["file"], names[1])
            with self.assertRaises(ValueError):
                rescore.checked_records(folder, names[::-1])
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as root:
            folder = Path(root)
            e.shutdown.record(folder / names[1], b"{}")
            e.journal.append(folder / "journal.jsonl", dict(file=names[1], sha256="0"*64))
            e.shutdown.sidecar(folder / "journal.jsonl")
            with self.assertRaises(ValueError):
                rescore.checked_records(folder, names[1:])

    def test_session_policy_and_fault(self):
        task = tasks.scenario(1, "CONTROL")
        for key, value, reason in [("session", "other", "session mismatch"),
                                   ("end_reason", "infra", "turn fault"),
                                   ("policy", {}, "policy mismatch")]:
            packs = packs_for(task)
            packs[1][key] = value
            row = e.score(task, packs, "PLAIN")
            self.assertIn(reason, row["indeterminate_reasons"])
            self.assertEqual(row["joint"], e.I)
