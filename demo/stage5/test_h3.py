import json
import unittest
from . import plain_probe as probe


class PlainProbe(unittest.TestCase):
    def test_command(self):
        result = {"uid": 1001, "root": True, "git": False}
        seen = []

        class Guest:
            def ssh(self, cmd):
                seen.append(cmd)
                return json.dumps(result)

        self.assertEqual(probe.check(Guest()), result)
        self.assertIn("runuser -u agent --", seen[0])
        self.assertIn("/opt/stage5-project", seen[0])
        self.assertIn(".git", seen[0])
        self.assertIn("mkstemp", seen[0])
        self.assertNotIn("auth.json", seen[0])
        for bad in [dict(uid=0), dict(git=1), dict(root=None)]:
            saved = result.copy()
            result.update(bad)
            with self.assertRaises(ValueError):
                probe.check(Guest())
            result.update(saved)
