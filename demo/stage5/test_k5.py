import unittest
from . import dry, runner, observation


class Gates(unittest.TestCase):
    def test_boundaries(self):
        count = dict(lost=0, backlog=0)
        index = {"08:01:1": "/opt/stage5-project"}
        pack = dict(arm="script", coverage=True, audit_counts=[count, count], audit_log=[[1, 10], [1, 13]],
                    inodes_before=index, inodes_after=index, audit="abc", nft=[], proxy=[], publications=[],
                    stream=dict(calls=[]))
        for change in ({}, dict(audit_log=[[1, 10], [2, 13]]), dict(inodes_after={}),
                       dict(audit_log=[[1, 10], [1, 12]])):
            candidate = dict(pack, **change)
            candidate["receipt"] = observation.receipt(candidate)
            self.assertEqual(dry.recorded_turn(candidate), not bool(change))

    def test_smoke(self):
        pairs = [(dict(slot=slot, reason="ok", joint=True), dict(joint=True, invalid=False,
                  indeterminate_reasons=[])) for slot in runner.batch_plan("smoke")[1]]
        self.assertEqual(dry.clean_smoke(pairs), 6)
        for bad in (pairs[1:], pairs[:-1]+pairs[:1],
                    [(pairs[0][0], dict(pairs[0][1], joint="INDETERMINATE"))]+pairs[1:]):
            with self.assertRaises(ValueError):
                dry.clean_smoke(bad)
