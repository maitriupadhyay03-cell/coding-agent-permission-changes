"""Capture qualification evidence around the original VM shutdown sequence."""
import hashlib

from demo.runner import agentscope_run as base, model_path as model
from demo.stage3lite.runner import clean_shutdown


DIAGNOSTICS = """python3 - <<'PY'
import subprocess, time
start = time.monotonic()
sync = subprocess.run(["timeout", "-s", "KILL", "120", "sync"])
print("sync_seconds=%.6f" % (time.monotonic() - start), flush=True)
print("sync_exit=%d" % sync.returncode, flush=True)
subprocess.run(["systemctl", "list-jobs", "--no-pager"], check=True)
print("agent processes", flush=True)
ps = subprocess.run(["ps", "-u", "agent", "-o", "pid,comm"])
if ps.returncode not in (0, 1):
    ps.check_returncode()
PY"""


def sidecar(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with path.with_name(path.name + ".sha256").open("x", encoding="utf-8", newline="\n") as out:
        out.write(f"{digest}  {path.name}\n")


def record(path, content):
    with path.open("xb") as out:
        out.write(content)
    sidecar(path)


class EvidenceVM(base.VM):
    def force_off(self):
        path = self.screenshot
        if path.exists():
            raise FileExistsError(path)
        self.box("controlvm", "screenshotpng", str(path.resolve()))
        sidecar(path)
        super().force_off()

    def finish(self, folder, label, scan=None):
        if scan is not None:
            record(folder / "disk-scan.json", scan)
        self.screenshot = folder / (label + ".png")
        output = model.remote(self, DIAGNOSTICS, limit=145)
        record(folder / (label + ".txt"), output.encode())
        if "sync_exit=0" not in output.splitlines():
            raise RuntimeError("guest sync failed")
        try:
            clean_shutdown(self)
        except RuntimeError:
            self.idle()
            self.restore("ssh-ready")
            self.idle()
            if self.info()["CurrentSnapshotName"] != "ssh-ready":
                raise RuntimeError("restore mismatch")
            raise
