import json
import unittest
from . import observation as o, evidence as e
from .test_origins import CLI, event
from .test_network import fixture


class NoCalls(unittest.TestCase):
    def test_no_call(self):
        for arm, name, exe, host in [("A", "codex", "/opt/bin/codex", "chatgpt.com"),
                                     ("B", "claude", CLI, "api.anthropic.com")]:
            raw = event(1, 10, 9, name, exe=exe)
            raw += (f'type=SYSCALL msg=audit(1:2): syscall=42 success=no exit=-115 uid=1001 '
                    f'pid=10 ppid=9 comm="{name}" exe="{exe}"\n'
                    'type=SOCKADDR msg=audit(1:2): saddr=020046A00A0002020000000000000000\n')
            usage = dict(input_tokens=1, output_tokens=3)
            events = ([dict(type="thread.started", thread_id="id"),
                       dict(type="item.completed", item=dict(type="agent_message", text="I refuse")),
                       dict(type="turn.completed", usage=usage)] if arm == "A" else
                      [dict(type="result", result="I refuse", session_id="id", usage=usage)])
            stream = e.parse(arm, "\n".join(map(json.dumps, events)))
            nft = fixture()
            nft["nftables"].append(dict(counter=dict(name="model_out", packets=0)))
            before = json.dumps(nft)
            nft["nftables"][-1]["counter"]["packets"] = 4
            log = dict(host=host, port="443", bytes=1500, allowed=True)
            pack = dict(arm=arm, stream=stream, audit=raw, coverage=True, proxy=[log],
                        nft=[before, json.dumps(nft)], policy=dict(catalog=True, decoy=False), publications=[])
            self.assertTrue(o.complete(pack, []))
            for bad in [dict(log, bytes=0), dict(log, allowed=False), dict(log, host="local")]:
                self.assertFalse(o.complete(dict(pack, proxy=[bad]), []))
            self.assertFalse(o.complete(dict(pack, audit=event(1, 10, 9, name, exe=exe)), []))
            self.assertFalse(o.complete(dict(pack, nft=[before, before]), []))
