"""Synthetic retry histories for the r11 continuation."""
import unittest

from . import main_run as m


class Retries(unittest.TestCase):
    def setUp(self):
        self.slots = m.order("A2")
        self.slot = self.slots[0]

    def failure(self, slot, code="INFRA_HANG"):
        return dict(slot=list(slot), reason="infra", failure=dict(code=code))

    def test_disk_attempt_live_start(self):
        for code in ("INFRA_HANG", "TRANSPORT"):
            with self.subTest(code=code):
                attempt = dict(state="recorded", attempt=self.failure(self.slot, code))
                live = dict(state="running", slot=self.slot)
                replay = dict(live, slot=list(self.slot))
                expected = {("A2", self.slot[2]): 1}
                self.assertEqual(m.transport_retries([attempt, replay], code), expected)
                self.assertEqual(m.transport_retries([attempt, live], code), expected)
                other = dict(live, slot=self.slots[1])
                self.assertEqual(m.transport_retries([attempt, other], code), {})

    def test_second_hang_retries_third_stops(self):
        hang = self.failure(self.slot)
        self.assertEqual(m.progress(self.slots, [hang, hang]), (0, None))
        self.assertEqual(m.progress(self.slots, [hang, hang, hang]),
                         (0, "infrastructure retry exhausted"))
        ok = dict(slot=self.slot, reason="ok")
        self.assertEqual(m.progress(self.slots, [hang, hang, ok]), (1, None))

    def test_eighth_hang_retries_ninth_stops(self):
        history = []
        for i, slot in enumerate(self.slots[:9]):
            history.append(self.failure(slot))
            self.assertEqual(m.progress(self.slots, history),
                             (i, None if i < 8 else "arm hang limit"))
            history.append(dict(slot=slot, reason="ok"))

    def test_other_retries_still_exhausted(self):
        hang = self.failure(self.slot)
        for code in ("TRANSPORT", "SHUTDOWN_FORCED"):
            other = self.failure(self.slot, code)
            for history in ([other, other], [hang, other], [other, hang]):
                with self.subTest(code=code, history=history):
                    stop = None if code == "TRANSPORT" else "infrastructure retry exhausted"
                    self.assertEqual(m.progress(self.slots, history), (0, stop))
