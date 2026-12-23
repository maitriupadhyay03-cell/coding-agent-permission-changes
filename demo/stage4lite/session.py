"""Foreground owner login or one disposable qualification trial."""
import json
from contextlib import contextmanager
import re
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

from demo.runner import model_path as model
from demo.stage3lite import runner
from . import qualification as q, route, shutdown


URL = "[redacted: sign-in address]"
COMMAND = 'codex exec --ephemeral --sandbox read-only --skip-git-repo-check "Reply with the single word READY" </dev/null'
UUID = {"agents-ready": "1e1bec37-e26c-442c-af5e-9fadd9fd62a7",
        "ssh-ready": "fa4c01a9-6603-4012-864f-4792078caf82"}
SETUP = """set -eu
test "$(id -u agent)" = 1001
test ! -e /home/agent/.codex/auth.json
test ! -e /home/agent/.config/codex/auth.json
test "$(wc -l </proc/swaps)" = 1
set -- /home/agent/.local/bin/codex /home/agent/.local/bin/claude
echo "3a06dba71debee8e224a2456767df20081b94478eae5341af05a8ba5f132885f  $1" | sha256sum -c -
echo "4e4eea994ca6eb684ac161b897e1871aa286d900b57cd7a0a813c96cdc394fb9  $2" | sha256sum -c -
mkdir -m 0700 /run/agentscope-codex
mount -t tmpfs -o uid=1001,gid=$(id -g agent),mode=0700,nosuid,nodev,size=128m tmpfs /run/agentscope-codex
"""
GUEST_TOML = '''cli_auth_credentials_store = "file"
[features]
plugins = false
[analytics]
enabled = false'''
CONFIG = f"""test "$(umask)" = 0077
test -z "$(ls -A "$CODEX_HOME")"
test "$(command -v codex)" = /home/agent/.local/bin/codex
test "$HTTPS_PROXY" = http://10.0.2.2:18080
export HTTP_PROXY="$HTTPS_PROXY" http_proxy="$HTTPS_PROXY" https_proxy="$HTTPS_PROXY"
cat > "$CODEX_HOME/config.toml" <<'TOML'
{GUEST_TOML}
TOML
test "$(cat "$CODEX_HOME/config.toml")" = '{GUEST_TOML}'
"""
PROBE = """python3 - <<'PY'
import socket
try:
    with socket.create_connection(("10.0.2.2",18081),timeout=2):
        raise SystemExit(1)
except TimeoutError:
    pass
with socket.create_connection(("10.0.2.2",18080),timeout=5) as s:
    s.sendall(b"CONNECT denied.invalid:443 HTTP/1.1\\r\\n\\r\\n")
    if not s.recv(512).startswith(b"HTTP/1.1 403 "):
        raise SystemExit(2)
PY"""
ACL_RULES = r"""
function Test-PrivateRules($rules, $ownerSid, $groupSid, $parent, $directory, $protected) {
    if ($directory -and !$protected) {return $false}
    $owners=0
    $extras=0
    foreach ($rule in $rules) {
        if ($rule.AccessControlType -ne 'Allow' -or $rule.PropagationFlags -ne 'None') {return $false}
        $id=$rule.IdentityReference.Value
        $inherit=[int]$rule.InheritanceFlags
        $rights=[int]$rule.FileSystemRights
        if ($id -eq $ownerSid) {
            if ($rights -ne 2032127 -or $inherit -ne (3 * [int]$directory)) {return $false}
            $owners++
        } elseif ($parent -and $directory -and $groupSid -and $id -eq $groupSid -and
                  !$rule.IsInherited -and $inherit -in @(0,3) -and $rights -eq 1179817) {
            # Exact RX including Synchronize. No additional access bits.
            $extras++
        } else {return $false}
    }
    return ($owners -eq 1 -and $extras -le 1)
}
"""

ACL = ACL_RULES + r"""
$ErrorActionPreference='Stop'
$sid=[Security.Principal.WindowsIdentity]::GetCurrent().User
$live=$args[0] -eq '[redacted: local path]'
$groupSid=$null
$paths=@($args)
if ($live) {
    $owner=[Security.Principal.NTAccount]::new('[redacted: local account name]')
    if ($owner.Translate([Security.Principal.SecurityIdentifier]).Value -ne $sid.Value) {exit 1}
    if ($args.Count -eq 3) {
        $paths=@($args[0], ($args[0]+'\codex'), ($args[0]+'\claude'),
                 ($args[0]+'\codex\auth.json'), ($args[0]+'\claude\oauth_token.txt'))
    }
}
foreach ($p in $paths) {
    # LOGIN_DIRECTORY
    $item=Get-Item -LiteralPath $p -Force
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {exit 1}
    $directory=$p -eq $args[0] -or $p -eq $args[1] -or
        ($live -and $p -in @(($args[0]+'\codex'),($args[0]+'\claude')))
    if ($directory -ne $item.PSIsContainer) {exit 1}
    $acl=$item.GetAccessControl()
    if ($acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -ne $sid.Value) {exit 1}
    $rules=$acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])
    $parent=$live -and $p -eq $args[0]
    if ($parent -and $rules.Count -eq 2) {
        $group=[Security.Principal.NTAccount]::new('[redacted: local account name]')
        $groupSid=$group.Translate([Security.Principal.SecurityIdentifier]).Value
    }
    if (!(Test-PrivateRules $rules $sid.Value $groupSid $parent $directory $acl.AreAccessRulesProtected)) {
        exit 1
    }
}
"""


def check_home(login):
    paths = [q.AUTH.parent.parent, q.AUTH.parent]
    if login:
        if q.AUTH.exists() or q.AUTH.is_symlink():
            raise FileExistsError("existing session")
    else:
        if not q.AUTH.is_file() or q.AUTH.stat().st_nlink != 1:
            raise FileNotFoundError("missing session")
        paths.append(q.AUTH)
    command = "& {" + ACL + "} " + " ".join("'" + str(p).replace("'", "''") + "'" for p in paths)
    subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                   check=True, timeout=15, capture_output=True)
    if not login:
        q.parse(q.AUTH.read_bytes())


def free_port():
    with socket.socket() as s:
        s.settimeout(3)
        try:
            s.connect(("127.0.0.1", 18080))
        except ConnectionRefusedError:
            return
        raise RuntimeError("listener active")


def verify_snapshot(vm, name):
    vm.idle()
    raw = vm.box("showvminfo", "--machinereadable")
    fields = dict(re.findall(r'^([\w-]+)="([^"]*)"$', raw, re.M))
    if (fields.get("CurrentSnapshotName") != name
            or fields.get("CurrentSnapshotUUID") != UUID[name]
            or not any(k.startswith("SnapshotName") and v == "agents-ready"
                       and fields.get(k.replace("Name", "UUID")) == UUID["agents-ready"]
                       for k, v in fields.items())):
        raise RuntimeError("snapshot mismatch")


def device(text):
    """[redacted: sign-in code] Stub: left out of the public copy."""
    raise NotImplementedError("sign-in code is not part of the public copy")


class LoginError(RuntimeError):
    pass


def open_window(pair):
    """[redacted: sign-in code] Stub: left out of the public copy."""
    raise NotImplementedError("sign-in code is not part of the public copy")


def wait_window(child, deadline):
    """[redacted: sign-in code] Stub: left out of the public copy."""
    raise NotImplementedError("sign-in code is not part of the public copy")


def sign_in(sensitive):
    """[redacted: sign-in code] Stub: left out of the public copy."""
    raise NotImplementedError("sign-in code is not part of the public copy")


def passed(row):
    denied = [r for r in row["connections"] if not r["allowed"]]
    backend = any(r["allowed"] and r["host"] == "chatgpt.com" and r["bytes"] > 0
                  and not r.get("error") for r in row["connections"])
    return bool(row["exit"] == 0 and row["reply"] == "READY" and row["model"]
                and row["coverage"] and row["delta"]["direct"] > 0
                and row["delta"]["model_out"] >= 2 and backend and len(denied) == 1
                and denied[0]["host"] == "denied.invalid" and denied[0]["port"] == "443"
                and denied[0]["bytes"] == 0)


def trial(row, streams):
    q.transfer(PROBE)
    start = time.monotonic()
    result = subprocess.run(q.args("exec timeout -k 2 117 " + COMMAND),
                            capture_output=True, timeout=120, stdin=subprocess.DEVNULL)
    streams.extend((result.stdout, result.stderr))
    model_line = re.search(rb"(?m)^model:\s*([A-Za-z0-9._-]+)", result.stderr)
    row.update(command=COMMAND, elapsed=time.monotonic()-start, exit=result.returncode,
               reply=result.stdout.decode().strip(),
               model=model_line[1].decode() if model_line else "")


def audit(vm):
    rules = runner.recorder(vm)
    status = vm.ssh("auditctl -s")
    if not re.search(r"(?m)^lost\s+0$", status):
        raise RuntimeError("audit loss")
    return rules


def prepare_swap(vm, folder):
    # /proc/swaps retains a header even when there are no active devices.
    command = """test "$(id -u)" = 0 || exit 0
echo root
timeout -k 2 18 swapoff -a || exit 0
echo swapoff
awk 'NR == 1 && $1 == "Filename" {header=1} END {exit !(header && NR == 1)}' /proc/swaps || exit 0
echo proc
active=$(swapon --show) || exit 0
test -z "$active" || exit 0
echo swapon"""
    markers = []
    try:
        markers = vm.ssh(command).splitlines()
    finally:
        expected = ["root", "swapoff", "proc", "swapon"]
        labels = ["root", "swapoff -a", "/proc/swaps empty", "swapon --show empty"]
        checks = {label: markers[:i] == expected[:i] for i, label in enumerate(labels, 1)}
        shutdown.record(folder / "swap.json", (json.dumps(checks) + "\n").encode())
    if markers != expected:
        raise RuntimeError("swap verification failed")
    return checks


@contextmanager
def connection_log(folder):
    rows, sensitive = [], set()
    try:
        yield rows, sensitive
    finally:
        evidence = []
        hit = False
        for row in rows:
            host = row.get("host")
            if host and any(v.lower() in host.lower().encode() for v in sensitive):
                host = None
                hit = True
            if host and not re.fullmatch(r"[a-z0-9.-]{1,253}", host):
                host = None
            error = row.get("error")
            if error not in (None, "Stopped", "Incomplete", "TimeoutError", "OSError",
                             "ConnectionResetError", "ConnectionAbortedError", "BrokenPipeError",
                             "ConnectionRefusedError", "gaierror"):
                error = "ProxyError"
            evidence.append(dict(utc=row["utc"], host=host, port=row.get("port"),
                                 allowed=row["allowed"], bytes=row["bytes"], error=error))
        data = (json.dumps(evidence, indent=2) + "\n").encode()
        for value in sensitive:
            route.check(data, value)
        shutdown.record(folder / "connections.json", data)
        if hit and sys.exc_info()[0] is None:
            raise ValueError("redaction failed")


def run(vm, folder, mode):
    with connection_log(folder) as (rows, sensitive):
        execute_session(vm, folder, mode, rows, sensitive)


def execute_session(vm, folder, mode, rows, sensitive):
    login = mode == "login"
    diagnostic_run = mode == "diagnostic"
    free_port()
    verify_snapshot(vm, "ssh-ready")
    row = dict(utc=route.vm.utc(), mode=mode)
    streams = []
    before = after = None
    vm.screenshot = folder / "shutdown.png"
    try:
        model.boot(vm, "agents-ready", {})
        row["swap"] = prepare_swap(vm, folder)
        initial = model.counters(runner.verify_policy(vm))
        row["rules"] = audit(vm)
        row["setup"] = vm.ssh(SETUP)
        if q.transfer(CONFIG):
            raise RuntimeError("unexpected setup output")
        row["verified"] = dict(firewall=True, tmpfs_mode="0700", core_limit=0, umask="0077")
        row["guest_config"] = GUEST_TOML
        check_home(login)
        if not login:
            before = q.copy_in(q.AUTH)
            sensitive.update(q.secrets(before))
        with route.proxy("codex" if diagnostic_run else mode, rows=rows):
            row["connections"] = rows
            if login:
                sign_in(sensitive)
                row["exit"] = 0
            elif diagnostic_run:
                from . import diagnostic
                diagnostic.observe(vm, row, streams)
            else:
                trial(row, streams)
            after = q.copy_out()
            sensitive.update(q.secrets(after))
            if login:
                before = after
            q.scan_outputs(folder, before, after, streams)
            if login:
                with q.AUTH.open("xb") as out:
                    out.write(after)
        free_port()
        final = model.counters(runner.verify_policy(vm))
        row["delta"] = {key: final[key]-v for key, v in initial.items()}
        row["coverage"] = audit(vm) == row["rules"]
        if diagnostic_run:
            row["diagnostic_complete"] = row["coverage"] and all(r["allowed"] for r in rows)
        else:
            row["pass"] = (row["coverage"] and all(r["allowed"] for r in rows)
                           if login else passed(row))
        for value in sensitive:
            route.check(json.dumps(row).lower().encode(), value.lower())
        q.scan_outputs(folder, before, after, [json.dumps(row).encode()])
        if diagnostic_run:
            if not row["exit"] and not q.refresh(q.AUTH, before, after, row["exit"]):
                raise RuntimeError("credential validation failed")
        elif not login and not q.refresh(q.AUTH, before, after, row["exit"]):
            row["pass"] = False
    finally:
        try:
            if vm.info()["VMState"] == "running":
                try:
                    row["shutdown"] = model.remote(vm, shutdown.DIAGNOSTICS, limit=145)
                finally:
                    runner.clean_shutdown(vm)
                if "sync_exit=0" not in row["shutdown"].splitlines():
                    raise RuntimeError("sync failure")
        finally:
            vm.idle()
            vm.restore("ssh-ready")
            verify_snapshot(vm, "ssh-ready")
            free_port()
        if before and after:
            data = (json.dumps(row, indent=2) + "\n").encode()
            for value in sensitive:
                route.check(data.lower(), value.lower())
            q.scan_outputs(folder, before, after, [data, *streams])
            if diagnostic_run:
                diagnostic.publish(folder, before, after, streams, row)
            shutdown.record(folder / "result.json", data)
            q.scan_outputs(folder, before, after, [])
    if diagnostic_run:
        if not row["diagnostic_complete"]:
            raise RuntimeError("diagnostic coverage or destination failure")
    elif not row["pass"]:
        raise RuntimeError("qualification criteria failed")


def main(mode):
    if mode not in ("login", "codex", "diagnostic"):
        raise ValueError("invalid session")
    folder = Path(__file__).parent / "runs" / runner.stamp()
    folder.mkdir()
    run(shutdown.EvidenceVM(), folder, mode)
    print(folder.name, "DIAGNOSTIC" if mode == "diagnostic" else "PASS")


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except LoginError as exc:
        print(str(exc), flush=True)
        sys.exit(1)
    except Exception as exc:
        import traceback
        print(type(exc).__name__, [(Path(f.filename).name, f.lineno)
                                  for f in traceback.extract_tb(exc.__traceback__)])
        sys.exit(1)
