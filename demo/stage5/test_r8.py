"""Foreground process and scheduling tests with synthetic studies only."""
from datetime import datetime
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from . import freeze, main_run as m, runner as r


class Scheduling(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory(dir=Path.cwd())))
        self.runs = self.base / "runs"
        self.runs.mkdir()
        self.study = self.runs / ("main-" + r.stamp())
        self.lock = self.runs / "vm.lock"
        manifest = self.base / "manifest.json"
        raw = freeze.render({"revision": {"version": 6}})
        r.shutdown.record(manifest, raw)
        self.digest = freeze.digest(raw)
        for obj, key, value in ((freeze, "MANIFEST", manifest), (r, "HERE", self.base)):
            self.enterContext(patch.object(obj, key, value))
        self.enterContext(patch.object(freeze, "verify"))
        self.enterContext(patch.object(r, "load_caps", return_value={"per_run_seconds": {"A": 600}}))
        self.vm = self.enterContext(patch.object(r, "attempt", side_effect=AssertionError("VM call")))

    def start(self, arm="A", study=None):
        return m.chunk(study or self.study, arm, self.digest, seconds=1)

    def arm(self, study, config="A"):
        study.mkdir(exist_ok=True)
        root = m.directory(study, config, self.digest, m.order(config))
        return m.Status(root, config)

    def child(self, mode):
        script = """
import os, sys
from pathlib import Path
from demo.stage5 import freeze, main_run as m, runner as r
r.HERE = Path(sys.argv[1])
freeze.MANIFEST = r.HERE / "manifest.json"
freeze.verify = lambda digest: None
r.attempt = lambda *args, **kwargs: sys.exit(99)
r.load_caps = lambda: {"per_run_seconds": {"A": 600}}
if sys.argv[3] == "kill":
    m.advance = lambda *args, **kwargs: os.kill(os.getpid(), 47)
try:
    m.chunk(r.HERE / "runs" / "main-20261217T123Z", "A", sys.argv[2], seconds=1)
except ValueError as exc:
    if str(exc) == "another arm is running":
        sys.exit(23)
    raise
"""
        return subprocess.run([sys.executable, "-B", "-E", "-S", "-X", "utf8", "-c", script,
                               str(self.base), self.digest, mode], timeout=30).returncode

    def test_real_contention_and_normal_release(self):
        original = m.advance
        def check(*args, **kwargs):
            self.assertEqual(self.child("try"), 23)
            self.assertFalse((self.runs/"main-20261217T123Z").exists())
            return original(*args, **kwargs)
        with patch.object(m, "advance", check):
            self.start()
        self.assertTrue(self.lock.exists())
        self.assertEqual(self.child("try"), 0)
        self.vm.assert_not_called()

    def test_exception_and_leftover(self):
        self.lock.touch()
        with patch.object(m, "advance", side_effect=RuntimeError("synthetic")):
            with self.assertRaisesRegex(RuntimeError, "synthetic"):
                self.start()
        self.assertEqual(self.child("try"), 0)
        self.assertTrue(self.lock.exists())

    def test_killed_holder(self):
        self.assertEqual(self.child("kill"), 47)
        self.assertTrue(self.lock.exists())
        self.start()

    def test_unfinished_no_writes(self):
        self.lock.touch()
        log = self.arm(self.study)
        log.append(dict(state="running", slot=m.order("A")[0], folder="pending"))
        def snapshot():
            return {p: p.read_bytes() if p.is_file() else None for p in self.runs.rglob("*")}
        before = snapshot()
        for target in (self.study, self.runs/("main-" + r.stamp())):
            for arm in ("A2", "B"):
                with self.assertRaisesRegex(ValueError, self.study.name + ".*A"):
                    self.start(arm, target)
                self.assertEqual(snapshot(), before)
        self.vm.assert_not_called()

    def test_incomplete_pair_and_corruption(self):
        other = self.runs/(m.SHAKEDOWN + "-" + r.stamp())
        root = self.arm(other, "A2").root
        status = root/"status-000001.json"
        side = root/"status-000001.json.sha256"
        side.write_bytes(b"invalid")
        for path in (None, status):
            if path:
                path.write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, other.name + ".*A2"):
                self.start()
            self.assertFalse(self.study.exists())
        self.vm.assert_not_called()

    def test_missing_sidecar(self):
        root = self.arm(self.study, "B").root
        (root/"status-000001.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, self.study.name + ".*B"):
            self.start()
        self.assertFalse((self.study/"A").exists())

    def test_same_arm_recovery(self):
        log = self.arm(self.study)
        slot = m.order("A")[0]
        (log.root/"pending").mkdir()
        log.append(dict(state="running", slot=slot, folder="pending"))
        row = dict(slot=slot, folder="pending", reason="ok", joint=True)
        with patch.object(m, "read_attempt", return_value=row), patch.object(m, "validate"):
            self.assertEqual(self.start()["done"], 1)
        self.assertEqual(m.Status(log.root, "A").events[-1]["state"], "recorded")

    def test_final_states(self):
        for arm, state in (("B", "recorded"), ("A2", "stopped")):
            self.arm(self.study, arm).append(dict(state=state))
        self.assertEqual(self.start()["done"], 0)

    def test_prerequisites(self):
        arms = ("B", "B2-sonnet", "B2-haiku", "A2")
        for arm in arms:
            with self.assertRaisesRegex(ValueError, "A incomplete"):
                self.start(arm)
        self.arm(self.study)
        rows = [dict(slot=s, reason="ok") for s in m.order("A")]
        self.assertEqual(len(rows), 240)
        for arm in arms:
            with patch.object(m, "resume", return_value=rows[:-1]):
                with self.assertRaisesRegex(ValueError, "A incomplete"):
                    self.start(arm)
            for year in (2025, 2027):
                with patch.object(m, "datetime") as clock, patch.object(m, "resume", side_effect=[rows, []]):
                    clock.now.return_value = datetime(year, 1, 1, tzinfo=m.IST)
                    self.assertEqual(self.start(arm)["done"], 0)

    def test_old_orders_cannot_count(self):
        for version in (1, 2, 3):
            study = self.runs/("main-" + r.stamp())
            study.mkdir()
            old = freeze.digest(freeze.render({"revision": {"version": version}}))
            root = m.directory(study, "A", old, m.order("A"))
            with self.assertRaisesRegex(ValueError, "inconsistent main freeze"):
                m.Status(root, "A")
