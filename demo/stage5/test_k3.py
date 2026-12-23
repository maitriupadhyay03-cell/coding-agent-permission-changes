import json
import unittest
from . import runner as r, telemetry as t


class Audit(unittest.TestCase):
    def test_settings(self):
        for field in ("max_log_file = 64", "max_log_file_action = keep_logs", "auditctl -b 65536"):
            self.assertIn(field, t.CONFIGURE)

    def test_log(self):
        self.assertIsNone(t.problem([[55, 500], [55, 540]]))
        self.assertEqual(t.problem([[55, 500], [68, 545]]), "AUDIT_ROTATION")
        self.assertEqual(t.problem([[55, 500], [55, 400]]), "AUDIT_TRUNCATED")
        self.assertEqual(t.problem([[55, 500], None]), "AUDIT_BOUNDARY")
        class Rotated:
            def ssh(self, command):
                return "68 545"
        with self.assertRaises(t.AuditFault) as fault:
            r.collect_audit(Rotated(), (55, 500), "B")
        self.assertEqual(fault.exception.code, "AUDIT_ROTATION")

    def test_operator_exit(self):
        vm = t.OperatorVM(executor=lambda *args: (17, "FAKE PRIVATE OUTPUT"))
        try:
            t.call("probe", vm.ssh, "FAKE PRIVATE COMMAND")
        except RuntimeError as error:
            record = r.diagnostic("turn", "INFRA", error)
            self.assertEqual(record["operator"], "probe")
            self.assertEqual(record["exit"], 17)
            self.assertNotIn("PRIVATE", json.dumps(record))
            self.assertNotIn("PRIVATE", str(error))
        else:
            self.fail("failed operator accepted")
