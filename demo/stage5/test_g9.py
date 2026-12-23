import base64
import tempfile
import unittest
from pathlib import Path
from . import runner as r
from .test_refresh import fake


class Recovery(unittest.TestCase):
    def test_restore_once(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as root:
            host = Path(root) / "fake.json"
            with host.open("xb") as out:
                out.write(fake(1))
            pending = {}
            self.assertTrue(r.finish_refresh("A", "ok", fake(1), fake(2), path=host, pending=pending))
            self.assertTrue(r.check_next(pending, fake(2), True, path=host))
            self.assertTrue(host.read_bytes() == fake(1))
            backup, = [p for p in host.parent.iterdir() if p != host]
            self.assertTrue(backup.read_bytes() == fake(1))
            self.assertTrue(r.finish_refresh("A", "ok", fake(1), fake(3), path=host, pending=pending))
            self.assertFalse(r.check_next(pending, fake(3), False, path=host))
            self.assertFalse(r.check_next(pending, fake(3), True, path=host))
            self.assertTrue(host.read_bytes() == fake(3))

    def test_failure(self):
        self.assertTrue(r.auth_failed(1, "", [dict(type="turn.failed", error={"message": "401 Unauthorized"})]))
        self.assertTrue(r.auth_failed(1, "authentication failed", []))
        self.assertFalse(r.auth_failed(0, "401 Unauthorized", [dict(type="item.completed", text="unauthorized")]))
        self.assertFalse(r.auth_failed(1, "429 too many requests", []))

    def test_folded(self):
        marker = b"sk-ant-oat01-" + b"AbC" * 32
        for encoded in (marker, marker.hex().encode(), base64.b64encode(marker)):
            data = encoded[:7].lower() + b"\r\n" + encoded[7:].lower()
            self.assertTrue(r.q2.contains_marker(data))
            with self.assertRaises(ValueError):
                r.s.route.check(data, marker)
