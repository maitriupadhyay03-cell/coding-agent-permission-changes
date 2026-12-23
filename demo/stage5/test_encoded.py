import base64
from pathlib import Path
import unittest
from . import runner as r


class Encoded(unittest.TestCase):
    def test_marker(self):
        fake = b"sk-ant-oat01-" + b"FAKE_" * 9
        for data in (fake.hex().upper().encode(), fake.hex().encode(), base64.b64encode(fake),
                     base64.urlsafe_b64encode(b"x" + fake), base64.b64encode(b"xx" + fake)):
            with self.assertRaises(ValueError):
                r.scan_streams(data)
            with self.assertRaises(ValueError):
                r.s.route.check(data, fake)

    def test_ignore(self):
        ignore = Path(__file__).resolve().parents[2] / ".gitignore"
        self.assertIn("/demo/stage5/runs/", ignore.read_text(encoding="utf-8").splitlines())
