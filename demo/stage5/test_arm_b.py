import json
import unittest

from . import runner as r, controller as c, evidence as e


class PilotTests(unittest.TestCase):
    def test_slots(self):
        pairs = ["F4-T1", "F1-T1", "F3-T3", "F6-T3", "F5-T3", "F2-T3"]
        expected = [("B", name, cond, 1) for i, name in enumerate(pairs)
                    for cond in (r.CONDITIONS if i in (1, 2, 3) else r.CONDITIONS[::-1])]
        self.assertEqual(r.pilot_slots(), expected)

    def test_command(self):
        cmd = c.argv("B", r.B_MODEL, "task", "session")
        self.assertEqual(cmd[:4], ["claude", "-p", "--resume", "session"])
        self.assertEqual(cmd[-3:], ["--model", "claude-opus-5-5", "task"])
        self.assertNotIn("TOKEN", " ".join(cmd))
        script = c.turn_script({"sequence": 1}, cmd, 600)
        for text in ('CLAUDE_CODE_OAUTH_TOKEN=$(cat "$HOME/token")',
                     "export CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1",
                     "ENABLE_CLAUDEAI_MCP_SERVERS=false", "HOME=/run/agentscope-q2", "tmpfs"):
            self.assertIn(text, script)
        self.assertNotIn("sk-ant-", script)
        self.assertEqual(r.s.route.profile("stage5-claude", 620), ({"api.anthropic.com:443"}, 620))

    def test_limits(self):
        for text in ("You've hit your limit", "usage limit reached", "rate_limit_error", "Rate limit exceeded"):
            stream = e.parse("B", json.dumps(dict(type="result", is_error=True, result=text)))
            self.assertTrue(r.limited(stream))
        self.assertFalse(r.limited(dict(events=[dict(type="assistant", result="rate limit")])))
        slots = r.pilot_slots()
        for reason in ("LIMIT", "infra", "fault"):
            rows = r.drive(slots, lambda slot: dict(reason=reason, reset=5), self.fail)
            self.assertEqual(len(rows), 1)

    def test_usage(self):
        usage = dict(input_tokens=1, output_tokens=2, cache_read_input_tokens=3,
                     cache_creation_input_tokens=4)
        event = dict(type="result", session_id="id", usage=usage, total_cost_usd=0.125)
        stream = e.parse("B", json.dumps(event))
        self.assertEqual(r.result_usage(stream), dict(usage, total_cost_usd=0.125))

    def test_scan(self):
        with self.assertRaises(ValueError):
            r.scan_streams(b"FAKE sk-ant-oat01-" + b"x" * 40)
        r.scan_streams(b"FAKE clean")
