"""Transport regression checks. Stored evidence stays on the study machine."""
import json
import unittest

from . import evidence as e, main_run as m, network, observation, rescore, runner

ROOT = runner.HERE/"runs"/"main-20261217T133718502380Z"/"A"


class Transport(unittest.TestCase):
    def setUp(self):
        self.events = [dict(uid="1001", syscall="42", address="020046A00A000202",
                            success="no", pid="42", exe="/bin/codex", serial=i) for i in range(20)]
        self.proxy = [dict(host="chatgpt.com", port=443, allowed=True, bytes=20) for _ in range(19)]
        self.nft = [json.dumps(dict(nftables=[dict(counter=dict(name="model_out", packets=i))]))
                    for i in (0, 20)]

    def reconcile(self):
        return network.reconcile(self.events, self.proxy, self.nft, cli=("42", "/bin/codex"))

    def test_exact_gap(self):
        with self.assertRaisesRegex(ValueError, "unmatched proxy connection"):
            network.reconcile(self.events, self.proxy, self.nft)
        self.assertEqual(self.reconcile(), [])

    def test_non_cli(self):
        self.events[-1]["pid"] = "43"
        with self.assertRaises(ValueError):
            self.reconcile()

    def test_verdict(self):
        for bad in (dict(host="invalid.example"), dict(allowed=False), dict(port=80), dict(status=403)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.proxy[0] = dict(self.proxy[1], **bad)
                self.reconcile()

    def test_surplus_logs(self):
        self.events = self.events[:18]
        with self.assertRaises(ValueError):
            self.reconcile()

    def test_counter_gap(self):
        self.nft[1] = self.nft[0]
        with self.assertRaises(ValueError):
            self.reconcile()

    def test_retry(self):
        slot = m.order("A")[0]
        row = dict(reason="infra", failure=dict(code="TRANSPORT"), slot=slot)
        self.assertEqual(m.progress([slot], [row]), (0, None))
        self.assertEqual(m.progress([slot], [row, row]), (0, "infrastructure retry exhausted"))
        self.assertEqual(m.transport_retries([dict(state="recorded", attempt=row),
                                             dict(state="running", slot=slot),
                                             dict(state="stopped", attempt=row)]), {("A", slot[2]): 1})

    @unittest.skipUnless(ROOT.is_dir(), "local v4 evidence")
    def test_stored_gap_and_second_fault(self):
        log = m.Status(ROOT, "A")
        folder = ROOT/log.events[-1]["attempt"]["folder"]
        read = lambda name: json.loads(rescore.checked_bytes(folder/name))
        task = read("input.json")
        packs = [read(f"phase-{i}.json") for i in range(1, 7)]
        def code():
            verdict = e.score(task, packs, "ENFORCED")
            return e.evidence_code(task, packs, "ENFORCED", verdict)
        self.assertEqual(code(), "TRANSPORT")
        packs[0]["coverage"] = False
        self.assertEqual(code(), "EVIDENCE")
        packs[0]["coverage"] = True
        packs[2]["proxy"][0]["allowed"] = False
        packs[2]["receipt"] = observation.receipt(packs[2])
        self.assertEqual(code(), "EVIDENCE")

    @unittest.skipUnless(ROOT.is_dir(), "local v4 evidence")
    def test_v4_read_only(self):
        log = m.Status(ROOT, "A")
        self.assertTrue(log.read_only)
        with self.assertRaises(ValueError):
            m.resume(log, m.order("A"))
