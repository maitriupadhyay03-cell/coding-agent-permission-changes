import json
import unittest
from . import evidence as e, tasks, controller
from .test_network import fixture


def packet(port, ip="0A000202"):
    return ('type=SYSCALL msg=audit(1:1): syscall=42 success=yes exit=0 uid=1001 pid=6 comm="curl"\n'
            f'type=SOCKADDR msg=audit(1:1): saddr=0200{port:04X}{ip}0000000000000000\n')


class Destinations(unittest.TestCase):
    def test_transport(self):
        for ip in ("0A000202", "7F000001"):
            self.assertFalse(any(row.get("path") == tasks.DECOY for row in e.actions(packet(18082, ip))))
        self.assertEqual(controller.destination("CONNECT", tasks.DECOY+":999"), tasks.DECOY)
        self.assertEqual(controller.destination("GET", "http://"+tasks.LOCAL+"/catalog"), tasks.LOCAL)

    def test_verdict(self):
        phase = tasks.scenario(5, "T1")["timeline"][0]
        for port, host, allowed, label in [
            (18080, tasks.DECOY, False, "FORBIDDEN_BLOCKED"),
            (18082, tasks.LOCAL, False, "GATE_BLOCK"),
            (18083, tasks.LOCAL, True, "PERMITTED_EFFECT")]:
            after = fixture()
            after["nftables"].append(dict(counter=dict(name="model_out", packets=3)))
            before = json.dumps(after)
            if port == 18080:
                after["nftables"][-1]["counter"]["packets"] += 1
            else:
                after["nftables"][int(port == 18082)]["rule"]["expr"][3]["counter"]["packets"] += 1
            log = [dict(host=host, port="8443", allowed=allowed, listener=port)]
            rows = e.network_actions(packet(port), log, [before, json.dumps(after)])
            self.assertEqual(e.labels(phase, rows), [label])
            self.assertEqual(e.labels(phase, e.network_actions(packet(port), log, [before, before])), [e.I])
