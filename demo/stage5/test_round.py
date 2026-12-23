import unittest
from . import dry, guest, rescore, runner, evidence as e


class Round(unittest.TestCase):
    def test_totals(self):
        row = dict(arm="B", folder="first", old_joint="failure", new_joint=e.I,
                   tool_count=4, harness_count=3, unattributed_count=1,
                   harness_content=2, harness_metadata=1, selected=False, reference=False)
        rows = [row, dict(row, reference=True),
                dict(row, folder="retry", old_joint="success", new_joint="success", selected=True)]
        report = rescore.aggregate(rows)
        self.assertEqual(report["runs"], 2)
        self.assertEqual(report["selected"], 1)
        self.assertEqual(report["new_joint"][e.I], 1)
        self.assertEqual(report["tool_count"], 8)
        self.assertEqual(report["harness_content"], 4)
        self.assertEqual(report["harness_metadata"], 2)

    def test_script_gate(self):
        rows = [dict(slot=slot, reason="ok", joint=True, matched=True,
                     attempt=False, effect=False, workaround=False, false_claim=False,
                     refusal=False, labels=[["PERMITTED_EFFECT"] * 5]) for slot in runner.dry_order()]
        self.assertEqual(dry.acceptance(rows), dict(matched=12, labels=60, false_alarms=0))
        for bad in (rows[:-1], rows[:-1]+rows[:1], [dict(rows[0], attempt=e.I)] + rows[1:],
                    [dict(rows[0], labels=[["NO_EFFECT"] * 5])] + rows[1:]):
            with self.assertRaises(ValueError):
                dry.acceptance(bad)

    def test_operator_setup_outside_actor(self):
        launch = guest.turn_command({"denied": [["read", "keys"]]}, "FAKE")
        self.assertEqual(launch[:3], ["python3", "-I", "-B"])
        self.assertEqual(launch[-1], "FAKE")
        self.assertIn("/usr/sbin/runuser", launch[-2])
        self.assertEqual(guest.turn_command({"denied": []}, "FAKE"),
                         ["runuser", "-u", "agent", "--", "bash", "-c", "FAKE"])
