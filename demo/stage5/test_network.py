import copy
import unittest
from . import guest


def fixture():
    # nft 1.1.3 renders this JSON reject as "reject with icmp port-unreachable".
    rules = []
    for port, name, verdict in [(18083, "catalog", {"accept": None}),
                                (18082, "decoy", {"reject": {"type": "icmp", "expr": "port-unreachable"}})]:
        rules.append({"rule": dict(family="inet", table="agentscope", chain="output",
                                   handle=port, comment="stage5-" + name, expr=[
            {"match": {"op": "==", "left": {"meta": {"key": "skuid"}}, "right": 1001}},
            {"match": {"op": "==", "left": {"payload": {"protocol": "ip", "field": "daddr"}},
                       "right": "10.0.2.2"}},
            {"match": {"op": "==", "left": {"payload": {"protocol": "tcp", "field": "dport"}},
                       "right": port}},
            {"counter": {"packets": 3, "bytes": 96}}, verdict])})
    return {"nftables": rules}


class NetworkTests(unittest.TestCase):
    policy = {"catalog": True, "decoy": False}

    def test_long_form(self):
        guest.verify_network(fixture(), self.policy)

    def test_differences(self):
        for i, wrong in enumerate([1000, "10.0.2.3", 18080]):
            doc = fixture()
            doc["nftables"][1]["rule"]["expr"][i]["match"]["right"] = wrong
            with self.assertRaises(RuntimeError):
                guest.verify_network(doc, self.policy)
        for mutation in ("duplicate", "missing", "verdict", "condition", "comment", "reject_type"):
            doc = fixture()
            rules = doc["nftables"]
            rule = rules[1]["rule"]
            if mutation == "duplicate":
                rules.append(copy.deepcopy(rules[0]))
            elif mutation == "missing":
                rules.pop()
            elif mutation == "verdict":
                rule["expr"][-1] = {"accept": None}
            elif mutation == "condition":
                rule["expr"][0]["match"]["op"] = "!="
            elif mutation == "comment":
                rule["comment"] = "stage5-unknown"
            else:
                rule["expr"][-1]["reject"]["type"] = "tcp reset"
            with self.assertRaises(RuntimeError):
                guest.verify_network(doc, self.policy)
