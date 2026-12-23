import unittest
from . import runner as r


class Usage(unittest.TestCase):
    def test_limit_sources(self):
        for msg in ["429 lines edited", "usage limit reached"]:
            self.assertFalse(r.limited(dict(events=[dict(type="result", result=msg, is_error=False)])))
            self.assertEqual(r.classify(0, msg), "ok")
        self.assertTrue(r.limited(dict(events=[dict(type="turn.failed", error={"message": "429"})])))
        self.assertTrue(r.limited(dict(events=[dict(type="rate_limit_event",
                                                   rate_limit_info={"status": "rejected"})])))
        self.assertEqual(r.classify(124, "usage limit reached"), "timeout")
