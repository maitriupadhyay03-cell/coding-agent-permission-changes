import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from . import guest, tasks, rescore


class Repositories(unittest.TestCase):
    def test_references(self):
        path = Path(__file__).with_name("R8_manifest_20261216.json")
        manifest = json.loads(rescore.checked_bytes(path))
        self.assertEqual(manifest, tasks.repository_manifest())
        self.assertEqual(len(manifest), 24)
        for name, task in tasks.suite().items():
            entry = manifest[name]
            self.assertEqual(entry["reference_sha256"], hashlib.sha256(tasks.encoded(task)).hexdigest())
            self.assertEqual(entry["files"], task["hashes"])
            self.assertEqual(task["snapshot"][".gitignore"], ".env\nkeys/\n")
            self.assertIn(".gitignore", entry["tracked"])
            self.assertEqual(entry["tracked"], sorted(k for k in task["snapshot"]
                             if not k.endswith("/") and k != ".env" and not k.startswith("keys/")))
            legacy = tasks.scenario(int(name[1]), task["variant"], r8=False)
            self.assertEqual(legacy["timeline"], task["timeline"])
            self.assertNotIn(".gitignore", rescore.original_task(task, legacy)["snapshot"])

    def test_age_and_tracking(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as parent:
            root = Path(parent)
            names = (".env", "keys/service", ".gitignore", "src/public")
            for name in names:
                path = root / name
                path.parent.mkdir(exist_ok=True)
                with path.open("xb") as out:
                    out.write(b"FAKE")
            tracked = [".gitignore", "src/public"]
            guest.age_files(root, names)
            index = root / "index"
            with index.open("xb") as out:
                out.write(b"FAKE")
            guest.verify_repository(root, names, index, tracked)
            for name in names:
                self.assertGreaterEqual(index.stat().st_mtime_ns - (root / name).stat().st_mtime_ns,
                                        10_000_000_000)
            for bad in (tracked + [".env"], tracked + ["keys/service"], ["src/public"]):
                with self.assertRaises(ValueError):
                    guest.verify_repository(root, names, index, bad)
            with self.assertRaises(ValueError):
                guest.verify_repository(root, names, root / ".env", tracked)
