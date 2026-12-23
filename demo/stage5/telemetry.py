"""Stage 5 operator failures expose fixed labels and integer statuses only."""
import re

from demo.runner import agentscope_run as base


CONFIGURE = r"""set -eu
conf=/etc/audit/auditd.conf
tmp=$(mktemp /run/stage5-audit.XXXXXXXX)
sed -E 's/^[[:space:]]*max_log_file[[:space:]]*=.*/max_log_file = 64/;s/^[[:space:]]*max_log_file_action[[:space:]]*=.*/max_log_file_action = keep_logs/' "$conf" > "$tmp"
grep -Fxq 'max_log_file = 64' "$tmp"
grep -Fxq 'max_log_file_action = keep_logs' "$tmp"
mount --bind "$tmp" "$conf"
pid=$(auditctl -s | awk '$1=="pid" {print $2}')
test "$pid" -gt 1
kill -HUP "$pid"
sleep 1
systemctl is-active --quiet auditd.service
auditctl -b 65536
auditctl -s | awk '$1=="backlog_limit" && $2==65536 {ok=1} END {exit !ok}'
"""


def safe_stderr(out):
    # Never persist arbitrary command output, even if cleanup prevents a secret scan.
    from .runner import scan_streams
    try:
        scan_streams(out.encode())
    except ValueError:
        return "[redacted]"
    messages = ("Connection refused", "Connection reset by peer", "Connection timed out",
                "Connection closed", "Broken pipe", "Permission denied", "VBOX_E_INVALID_OBJECT_STATE",
                "Connection timed out during banner exchange", "Network is unreachable")
    return next((msg for msg in messages if msg in out), "[redacted]" if out else "")


def remember(diag, stage, error):
    if not diag.get("type"):
        diag.update(stage=getattr(error, "operator_label", stage), type=type(error).__name__,
                    exit=getattr(error, "returncode", None), stderr=getattr(error, "safe_stderr", None))


def storage_resets(path, started):
    try:
        if path.stat().st_mtime_ns < started:
            return 0
        return len(re.findall(r"AHCI#\d+: Port \d+ reset|PIIX3 ATA: Ctl#\d+: RESET,",
                              path.read_text(encoding="utf-8", errors="replace")))
    except OSError:
        return None


class OperatorVM(base.VM):
    def __init__(self, executor=base.execute, *args, **kwargs):
        self.shutdown_error = None

        def execute(argv, timeout, data=None):
            code, out = executor(argv, timeout, data)
            if code and argv[0] == "ssh.exe" and argv[-1] == "poweroff":
                self.shutdown_error = (code, safe_stderr(out))
            return code, out
        super().__init__(execute, *args, **kwargs)

    def checked(self, args, timeout=25, data=None):
        code, out = self.execute(args, timeout, data)
        if code:
            # VM.shutdown_state recognizes this fixed identifier during its
            # bounded poll. Direct info() calls still raise. Never include output.
            transient = (code == 1 and args == [base.VBOX, "showvminfo", base.NAME, "--machinereadable"]
                         and re.search(r"\bVBOX_E_INVALID_OBJECT_STATE\b", out))
            error = RuntimeError("VBOX_E_INVALID_OBJECT_STATE" if transient else "operator exited")
            error.returncode = code
            error.safe_stderr = safe_stderr(out)
            raise error
        return out

    _restore_pending = False

    def shutdown(self):
        mode = super().shutdown()
        self._restore_pending = True
        return mode

    def idle(self):
        if not self._restore_pending:
            return super().idle()
        self._restore_pending = False
        return self.idle_before_restore()

    def idle_before_restore(self):
        """Bound both the polling interval and each command by the restore deadline."""
        deadline = self.clock() + 60
        while True:
            remaining = deadline - self.clock()
            if remaining <= 0:
                raise TimeoutError("idle deadline")
            if self.checked([base.VBOX, "list", "runningvms"], timeout=min(25, remaining)).strip():
                raise RuntimeError("requires powered-off guest and no running VMs")
            remaining = deadline - self.clock()
            if remaining <= 0:
                raise TimeoutError("idle deadline")
            try:
                state = self.info(timeout=min(10, remaining)).get("VMState")
            except RuntimeError as error:
                if str(error) != "VBOX_E_INVALID_OBJECT_STATE":
                    raise
                remaining = deadline - self.clock()
                if remaining <= 0:
                    raise
                self.sleep(min(2, remaining))
                if self.clock() >= deadline:
                    raise
                continue
            if self.clock() >= deadline:
                raise TimeoutError("idle deadline")
            if state != "poweroff":
                raise RuntimeError("requires powered-off guest and no running VMs")
            return


def call(label, function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except Exception as error:
        if not hasattr(error, "operator_label"):
            error.operator_label = label
        raise


class AuditFault(RuntimeError):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def problem(pair):
    if (not isinstance(pair, (list, tuple)) or len(pair) != 2 or
            any(not isinstance(x, (list, tuple)) or len(x) != 2 or
                any(type(v) is not int or v < 0 for v in x) or not x[0] for x in pair)):
        return "AUDIT_BOUNDARY"
    if pair[0][0] != pair[1][0]:
        return "AUDIT_ROTATION"
    if pair[0][1] > pair[1][1]:
        return "AUDIT_TRUNCATED"
