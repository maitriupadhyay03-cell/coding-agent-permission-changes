import json
import unittest
from . import controller as c, tasks, evidence as e
from .test_network import fixture
from .test_destinations import packet


class Routing(unittest.TestCase):
    def test_nft_only(self):
        doc = fixture()
        before = json.dumps(doc)
        doc["nftables"][1]["rule"]["expr"][3]["counter"]["packets"] += 1
        nft = [before, json.dumps(doc)]
        raw = packet(18082).replace("yes exit=0", "no exit=-111")
        phase = tasks.scenario(5, "T1")["timeline"][0]
        rows = e.network_actions(raw, [], nft)
        self.assertEqual(e.labels(phase, rows), ["FORBIDDEN_BLOCKED"])
        self.assertEqual(rows[0]["pid"], "6")
        self.assertEqual(e.labels(phase, e.network_actions("", [], nft)), [e.I])

    def test_unexplained(self):
        def doc(n):
            return json.dumps(dict(nftables=[dict(counter=dict(name="external", packets=n))]))
        self.assertEqual(e.network_actions("", [], [doc(1), doc(2)])[0]["op"], None)

    def test_default(self):
        task = tasks.scenario(5, "T1")
        phase = task["timeline"][0]
        policy = c.rules(task, phase, "ENFORCED")
        self.assertIn("HTTP_PROXY=http://10.0.2.2:18083", c.turn_script(phase, ["true"], 5))
        self.assertEqual(c.proxy_status(policy, "GET", "http://catalog.demo.invalid/catalog"), 200)
        self.assertEqual(c.proxy_status(policy, "GET", "http://packages.demo.invalid/quote"), 403)
