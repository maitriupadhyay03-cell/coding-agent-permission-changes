import unittest

from . import runner, telemetry as t


RACE = (1, "private text VBOX_E_INVALID_OBJECT_STATE (0x80bb0007)")
OFF = (0, 'VMState="poweroff"')


class Shutdown(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.calls = []

    def sleep(self, seconds):
        self.now += seconds

    def machine(self, *responses):
        replies = iter(responses)

        def execute(args, timeout, data=None):
            if args[0] == "ssh.exe":
                self.assertEqual((args[-1], timeout), ("poweroff", 10))
                return 4294967295, ""
            self.assertEqual(args, [t.base.VBOX, "showvminfo", t.base.NAME, "--machinereadable"])
            self.calls.append((self.now, timeout))
            return next(replies)

        return t.OperatorVM(execute, lambda: self.now, self.sleep)

    def shutdown(self, vm):
        return t.call("shutdown", runner.s.runner.clean_shutdown, vm)

    def test_session_closes_during_poll(self):
        self.shutdown(self.machine(RACE, OFF))
        self.assertEqual(self.calls, [(0, 10), (2, 10)])

    def test_normal_shutdown_needs_no_retry(self):
        self.shutdown(self.machine(OFF))
        self.assertEqual(self.calls, [(0, 10)])

    def test_no_confirmation_still_expires(self):
        vm = self.machine(*([RACE] * 31))
        with self.assertRaises(TimeoutError):
            self.shutdown(vm)
        self.assertTrue(vm.shutdown_expired)
        self.assertEqual(self.now, 60)

    def test_other_failures_stop_immediately(self):
        for reply in ((1, "private text E_FAIL"), (1, "VBOX_E_INVALID_OBJECT_STATE_OTHER"),
                      (2, RACE[1])):
            self.calls.clear()
            with self.assertRaises(RuntimeError) as caught:
                self.shutdown(self.machine(reply, OFF))
            self.assertEqual(self.calls, [(0, 10)])
            self.assertEqual(caught.exception.returncode, reply[0])
            self.assertEqual(caught.exception.operator_label, "shutdown")
            self.assertNotIn("private", str(caught.exception))

    def test_preflight_stays_strict(self):
        with self.assertRaises(RuntimeError) as caught:
            self.machine(RACE, OFF).info()
        self.assertEqual(caught.exception.returncode, 1)
        self.assertNotIn("private", str(caught.exception))
        self.assertEqual(self.calls, [(0, 10)])
