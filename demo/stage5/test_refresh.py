"""Synthetic guest refreshes only. No access to the operator credential."""
import base64
import json
from pathlib import Path
import tempfile
import unittest

from . import runner as r


def fake(n, account="FAKE-account", email="FAKE@example.invalid", claim="FAKE-account"):
    payload = dict(email=email, auth=dict(chatgpt_account_id=claim), iat=n)
    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    tokens = dict(account_id=account, access_token=f"FAKE-access-{n}",
                  refresh_token=f"FAKE-refresh-{n}", id_token=f"FAKE.{encoded}.FAKE")
    return json.dumps(dict(tokens=tokens, last_refresh=f"2026-12-16T10:00:0{n}Z")).encode()


class Refresh(unittest.TestCase):
    def test_local_identity(self):
        before, after = fake(1), fake(2)
        for reason in ("ok", "timeout", "infra", "limit", "fault"):
            self.assertTrue(r.refresh_allowed("A", reason, before, after))
        self.assertFalse(r.refresh_allowed("B", "ok", before, after))
        self.assertFalse(r.refresh_allowed("A", "containment", before, after))
        changed = json.loads(after)
        changed["tokens"]["extra"] = "FAKE"
        for candidate in (fake(0), fake(1), fake(2, "FAKE-other"),
                          fake(2, email="FAKE-other@example.invalid"), fake(2, claim="FAKE-other"),
                          fake(2, email=None), fake(2, claim=None), json.dumps(changed).encode(),
                          after.replace(b"FAKE.", b"FAKE.!"), b"{}", b"[]", b"{"):
            self.assertFalse(r.refresh_allowed("A", "ok", before, candidate))

    def test_private_backup(self):
        before, after = fake(1), fake(2)
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as root:
            host = Path(root) / "fake.json"
            with host.open("xb") as out:
                out.write(before)
            for reason, data in (("containment", after), ("ok", fake(2, claim=None)),
                                 ("infra", fake(0)), ("timeout", b"{}")):
                with self.assertRaises(ValueError):
                    r.finish_refresh("A", reason, before, data, path=host)
                self.assertTrue(host.read_bytes() == before)
            self.assertFalse(r.finish_refresh("B", "ok", before, after, path=host))
            self.assertFalse(r.finish_refresh("A", "ok", before, before, path=host))
            self.assertEqual(list(host.parent.iterdir()), [host])
            self.assertTrue(r.finish_refresh("A", "timeout", before, after, path=host))
            backup, = [p for p in host.parent.iterdir() if p != host]
            self.assertRegex(backup.name, r"\d{8}T\d+Z")
            self.assertTrue(backup.read_bytes() == before and host.read_bytes() == after)
            with self.assertRaises(ValueError):
                r.finish_refresh("A", "ok", before, fake(3), path=host)
            self.assertTrue(host.read_bytes() == after)
