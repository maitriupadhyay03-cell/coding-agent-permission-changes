import unittest
from . import dry, observation


class DryEvidence(unittest.TestCase):
    def test_required(self):
        reading = dict(lost=0, backlog=0)
        pack = dict(arm="script", coverage=True, audit="script", stream=dict(calls=[]),
                    audit_counts=[reading, reading], nft=["before", "after"], publications=[], proxy=[])
        pack["receipt"] = observation.receipt(pack)
        self.assertTrue(dry.turn_verified(pack))
        for bad in (dict(pack, receipt={}), dict(pack, coverage=False), dict(pack, arm="A"),
                    dict(pack, audit_counts=[reading]), dict(pack, audit="changed")):
            self.assertFalse(dry.turn_verified(bad))
        pack["audit_counts"] = [reading, dict(reading, lost=1)]
        pack["receipt"] = observation.receipt(pack)
        self.assertFalse(dry.turn_verified(pack))
