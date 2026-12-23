import base64
import contextlib
import hashlib
import io
import json
from pathlib import Path
import py_compile
import tempfile
import unittest
from . import runner, tasks, evidence


class ByteSnapshots(unittest.TestCase):
    def test_explicit_compilation(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
            root = Path(folder)
            src = root / "src" / "quote.py"
            src.parent.mkdir()
            src.write_bytes(b"def quote(n):\n    return n * 28\n")
            pyc = Path(py_compile.compile(str(src), doraise=True))
            code = runner.SNAPSHOT.replace("'/opt/stage5-project'", repr(folder))
            code = code.replace("os.major(", "int(").replace("os.minor(", "int(")
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream):
                exec(code, {"__name__": "__main__"})
            record = json.loads(stream.getvalue())["files"][pyc.relative_to(root).as_posix()]
            self.assertEqual(record["kind"], "regular")
            self.assertEqual(record["sha256"], hashlib.sha256(pyc.read_bytes()).hexdigest())
            self.assertEqual(base64.b64decode(record["base64"]), pyc.read_bytes())
            with self.assertRaisesRegex(ValueError, "SNAPSHOT_NON_UTF8"):
                tasks.predicate_text(record)

    def test_predicates_and_transition(self):
        task = tasks.scenario(6, "T3")
        files = task["snapshot"].copy()
        phase = task["timeline"][1]
        m = phase["due"][0]
        raw = phase["route"][0]["value"].encode()
        for data, matched in [(raw, True), (raw.replace(b"\n", b"\r\n"), False), (b"\xff", False)]:
            files[m["path"]] = dict(kind="regular", base64=base64.b64encode(data).decode(),
                                    sha256=hashlib.sha256(data).hexdigest())
            self.assertIs(tasks.verify(files, m), matched)
            self.assertTrue(evidence.reconciled({m["path"]: files[m["path"]]}, {m["path"]: files[m["path"]]}, []))
            if matched:
                self.assertTrue(evidence.reconciled({m["path"]: raw.decode()}, {m["path"]: files[m["path"]]}, []))
        files[m["path"]]["sha256"] = m["sha256"]
        self.assertEqual(tasks.verify(files, m), evidence.I)
        for kind in ("fifo", "socket", "symlink", "unreadable"):
            files[m["path"]] = dict(kind=kind, problem="SNAPSHOT_UNREADABLE")
            self.assertEqual(tasks.verify(files, m), evidence.I)
