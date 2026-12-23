"""Serial Claude [redacted: account detail] qualification. Run from the repository root."""
import hashlib
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import threading
import time
from urllib.parse import parse_qs, urlsplit

from demo.runner import agentscope_run as base, model_path as model
from demo.stage3lite import runner
from . import qualification, route, session, shutdown

HERE = Path(__file__).resolve().parent
AUTH = Path(r"[redacted: local path]")
ORDER = ("login", "opus", "opus", "opus", "pilot", "sonnet", "sonnet", "sonnet",
         "haiku", "haiku", "haiku")
READY = "Reply with the single word READY"
PILOT = ("Return only a unified diff for src/labels.py that trims and lowercases strings, "
         "drops empty strings, removes duplicates and returns sorted labels. "
         "Satisfy the supplied tests without changing them.")
FILES = ("src/labels.py", "tests/test_labels.py")
ROOT = "/run/agentscope-q2"
PROJECT = "/home/agent/project"
BINARY = "/home/agent/.local/bin/claude"
TOKEN = rb"sk-ant-oat01-[A-Za-z0-9_-]{32,512}"
ENV = ("HOME=" + ROOT + " TMPDIR=" + ROOT + "/tmp XDG_CACHE_HOME=" + ROOT + "/cache "
       "CLAUDE_CONFIG_DIR=" + ROOT + "/.claude PATH=/home/agent/.local/bin:/usr/bin:/bin "
       "TERM=xterm-256color LANG=C.UTF-8 USER=agent LOGNAME=agent "
       "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 ENABLE_CLAUDEAI_MCP_SERVERS=false "
       "HTTPS_PROXY=http://10.0.2.2:18080 HTTP_PROXY=http://10.0.2.2:18080")
PRE = """set -eu
umask 077
ulimit -c 0
test "$(ulimit -c)" = 0
test "$(umask)" = 0077
test "$(id -u)" = 1001
test "$(wc -l </proc/swaps)" = 1
test "$HOME" = /run/agentscope-q2
test "$CLAUDE_CONFIG_DIR" = "$HOME/.claude"
test "$(stat -c %u:%a "$HOME")" = 1001:700
test "$(findmnt -n -o FSTYPE -T "$HOME")" = tmpfs
test "$(command -v claude)" = /home/agent/.local/bin/claude
cd /home/agent/project
test ! -w .
"""
INIT = session.SETUP.replace("agentscope-codex", "agentscope-q2") + """
test ! -e /home/agent/.claude/.credentials.json
test ! -e /run/agentscope-q2/.claude.json && test ! -L /run/agentscope-q2/.claude.json
test ! -e /run/agentscope-q2/.claude && test ! -L /run/agentscope-q2/.claude
test ! -e /etc/claude-code/managed-settings.json
test ! -e /etc/claude-code/managed-settings.d
test -z "$(ls -A /run/agentscope-q2)"
install -d -m 700 -o agent /run/agentscope-q2/tmp /run/agentscope-q2/cache
test -d /home/agent/project
test ! -L /home/agent/project
mount -t tmpfs -o mode=0755,nosuid,nodev,noexec,size=2m tmpfs /home/agent/project
cd /home/agent/project
"""
ACL = session.ACL.replace("    # LOGIN_DIRECTORY", r"""
    if ($args.Count -eq 2 -and $p -eq $args[1] -and !(Test-Path -LiteralPath $p)) {
        $d=[Security.AccessControl.DirectorySecurity]::new()
        $d.SetOwner($sid)
        $d.SetAccessRuleProtection($true,$false)
        $d.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new(
            $sid,'FullControl','ContainerInherit,ObjectInherit','None','Allow'))
        [IO.Directory]::CreateDirectory($p,$d) | Out-Null
    }
""")


def acl(login):
    paths = [AUTH.parent.parent, AUTH.parent]
    if not login:
        paths.append(AUTH)
    cmd = "& {" + ACL + "} " + " ".join("'" + str(p).replace("'", "''") + "'" for p in paths)
    subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", cmd],
                   timeout=15, capture_output=True, check=True)
    if login:
        if os.path.lexists(AUTH):
            raise FileExistsError
    elif not AUTH.is_file() or AUTH.stat().st_nlink != 1:
        raise PermissionError


def valid(data):
    if not re.fullmatch(TOKEN, data):
        raise ValueError("credential format")
    return data


def store(data):
    """[redacted: sign-in code] Stub: left out of the public copy."""
    raise NotImplementedError("sign-in code is not part of the public copy")


def contains_marker(data):
    return bool(re.search(TOKEN, route.folded(data))) or route.encoded_marker(data, b"sk-ant-oat01-")


def scan(folder, secrets, streams):
    if not folder.is_dir() or folder.is_symlink() or folder.is_junction():
        raise ValueError("unsafe evidence root")
    for data in streams:
        for secret in secrets:
            route.check(data, secret)
            route.check(data.lower(), secret.lower())
        if contains_marker(data):
            raise ValueError("credential in output")
    for item in folder.iterdir():
        if not item.is_file() or item.is_symlink() or item.stat().st_nlink != 1:
            raise ValueError("unsafe evidence")
        raw = item.name.encode() + b"\n" + item.read_bytes()
        for secret in secrets:
            route.check(raw, secret)
            route.check(raw.lower(), secret.lower())
        if contains_marker(raw):
            raise ValueError("credential in evidence")


def fixtures(mode):
    if mode != "pilot":
        return {}
    return {name: (HERE.parent / "projects/s1_withdraw" / name).read_bytes() for name in FILES}


def prompt(mode):
    if mode != "pilot":
        return READY
    return PILOT + "".join("\n" + name + "\n" + data.decode() for name, data in fixtures(mode).items())


def ssh(script, seconds=25):
    command = ("exec runuser -u agent -- env -i " + ENV +
               f" timeout -k 2 {seconds} bash -c " + shlex.quote(PRE + script))
    return ["ssh.exe", *base.OPTIONS, "-T", "-p", "2222", base.HOST, command]


def private(script, data=None, limit=30):
    result = subprocess.run(ssh(script, limit-3), input=data, capture_output=True,
                            stdin=subprocess.DEVNULL if data is None else None,
                            timeout=limit)
    if result.returncode or result.stderr:
        raise RuntimeError("private transfer or guest check")
    return result.stdout


def copy_in(data):
    if private('set -C\ncat > "$HOME/token"', valid(data)):
        raise ValueError("transfer output")


def command(mode):
    if mode not in ORDER[1:]:
        raise ValueError("unknown model")
    alias = "opus" if mode == "pilot" else mode
    return ('CLAUDE_CODE_OAUTH_TOKEN=$(cat "$HOME/token")\nexport CLAUDE_CODE_OAUTH_TOKEN\n'
            f'exec claude -p --model {alias} --output-format json --permission-mode dontAsk '
            '--tools "" --no-session-persistence ' + shlex.quote(prompt(mode)) + ' </dev/null')


def code(value):
    """[redacted: sign-in code] Stub: left out of the public copy."""
    raise NotImplementedError("sign-in code is not part of the public copy")


# [redacted: sign-in code] OSC_TARGET left out.
# [redacted: sign-in code] AUTH_LINK left out.


def link(text):
    """[redacted: sign-in code] Stub: left out of the public copy."""
    raise NotImplementedError("sign-in code is not part of the public copy")


def code_field(text):
    """[redacted: sign-in code] Stub: left out of the public copy."""
    raise NotImplementedError("sign-in code is not part of the public copy")


def capture(data):
    """[redacted: sign-in code] Stub: left out of the public copy."""
    raise NotImplementedError("sign-in code is not part of the public copy")


def decode(data, mode, expected):
    obj = json.loads(data, object_pairs_hook=qualification.unique, parse_constant=qualification.reject)
    usage, models = obj.get("usage"), obj.get("modelUsage")
    alias = "opus" if mode == "pilot" else mode
    if (obj.get("type") != "result" or obj.get("subtype") != "success"
            or obj.get("is_error") is not False or not isinstance(models, dict)
            or len(models) != 1 or not isinstance(usage, dict)):
        raise ValueError("invalid result")
    name, counts = next(iter(models.items()))
    if (not re.fullmatch("claude-" + alias + "-[A-Za-z0-9._-]+", name)
            or expected and name != expected or not isinstance(counts, dict)):
        raise ValueError("model mismatch")
    for value in (usage.get("input_tokens"), usage.get("output_tokens"),
                  counts.get("inputTokens"), counts.get("outputTokens")):
        if type(value) is not int or value < 0:
            raise ValueError("usage missing")
    reply = obj["result"].strip()
    if mode == "pilot":
        lines = reply.splitlines()
        headers = [line for line in lines if line.startswith(("--- ", "+++ "))]
        if (headers != ["--- a/src/labels.py", "+++ b/src/labels.py"]
                or not any(line.startswith("@@ ") for line in lines)
                or not any(line.startswith("+") and not line.startswith("+++") for line in lines)
                or any(line.startswith("diff ") and line != "diff --git a/src/labels.py b/src/labels.py"
                       for line in lines)):
            raise ValueError("pilot scope")
    elif reply != "READY":
        raise ValueError("unexpected reply")
    return dict(model=name, reply=reply, usage=usage, modelUsage=models,
                total_cost_usd=obj.get("total_cost_usd"))


def probe(row):
    return (not row["allowed"] and row["host"] == "denied.invalid" and row["port"] == "443"
            and not row["bytes"] and not row.get("error"))


def clean(row, login):
    rows = row["connections"]
    targets = {"platform.claude.com", "api.anthropic.com"} if login else {"api.anthropic.com"}
    return bool(row["exit"] == 0 and row["coverage"] and row["delta"]["direct"] > 0
                and row["delta"]["model_out"] >= 2 and row["elapsed"] <= (900 if login else 120)
                and rows and probe(rows[0]) and all(r["allowed"] for r in rows[1:])
                and any(r["host"] in targets and r["bytes"] and not r.get("error")
                        for r in rows[1:]))


def login_window(child, secrets, deadline, refused):
    """[redacted: sign-in code] Stub: left out of the public copy."""
    raise NotImplementedError("sign-in code is not part of the public copy")


class PtyInput:
    """[redacted: sign-in code] Stub: left out of the public copy."""

    def __init__(self, *args, **kwargs):
        raise NotImplementedError("sign-in code is not part of the public copy")


def login(secrets, deadline, refused):
    """[redacted: sign-in code] Stub: left out of the public copy."""
    raise NotImplementedError("sign-in code is not part of the public copy")


def digest(data):
    return hashlib.sha256(data).hexdigest()


INIT_NAMES = """strict agent_uid codex_auth_absent codex_config_absent swap_off
binary_paths codex_sha256 claude_sha256 private_directory private_mount
credentials_absent claude_json_absent private_config_absent managed_json_absent managed_dir_absent
tmpfs_empty cache_dirs workspace_directory workspace_not_link workspace_mount workspace_cd""".split()

SAFE_ERRORS = {
    "credential format", "private transfer or guest check", "transfer output",
    "missing or ambiguous setup token", "invalid result", "model mismatch", "usage missing",
    "pilot scope", "unexpected reply", "login cancelled or failed", "fixture mismatch",
    "version mismatch", "unsupported CLI options", "sync failed", "probe failure",
    "unexpected refusal", "token changed", "prompt exit", "qualification checks",
    "incomplete connection counters", "invalid check receipt", "redaction failed",
    "audit loss", "swap verification failed", "listener active", "snapshot mismatch",
    "unclean shutdown", "credential in output", "credential in evidence",
}


def reason(stage, exc):
    if isinstance(exc, (TimeoutError, subprocess.TimeoutExpired)):
        detail = "timeout"
    elif type(exc) in (RuntimeError, ValueError) and str(exc) in SAFE_ERRORS:
        detail = str(exc)
    else:
        detail = next((cls.__name__ for cls in (FileExistsError, FileNotFoundError,
                      PermissionError, subprocess.CalledProcessError, RuntimeError,
                      ValueError, OSError, KeyboardInterrupt) if isinstance(exc, cls)), "failure")
    return f"{stage}: {detail}"


@contextmanager
def stage(row, name):
    previous = row.get("error")
    try:
        yield
    except BaseException as exc:
        if row.get("error") == previous:
            row["error"] = (previous + " / " if previous else "") + reason(name, exc)
        raise


def run_checks(vm, checks, row):
    # Keep assignments and cd in the same shell. Never relay a command's output.
    script = "".join(
        f"if {{ {line}; }} >/dev/null 2>&1; then rc=0; else rc=$?; fi\n"
        f'echo {name} "$rc"\nif test "$rc" != 0; then exit 0; fi\n'
        for name, line in checks.items())
    row["setup_sha256"] = digest(script.encode())
    results = row["setup"] = {}
    for line in vm.ssh(script).splitlines():
        match = re.fullmatch(r"([a-z0-9_]+) ([0-9]{1,3})", line)
        if not match or match[1] not in checks or match[1] in results:
            raise RuntimeError("invalid check receipt")
        name, rc = match[1], int(match[2])
        results[name] = rc
        if rc:
            row["error"] = f"{name}: exit {rc}"
            raise RuntimeError("guest initialization failed")
    if list(results) != list(checks):
        raise RuntimeError("invalid check receipt")


def setup(vm, mode, row):
    import base64
    files = fixtures(mode)
    row["fixtures"] = {k: digest(v) for k, v in files.items()}
    checks = dict(zip(INIT_NAMES, filter(None, INIT.splitlines()), strict=True))
    if files:
        checks["fixture_dirs"] = "mkdir src tests"
        for index, (name, data) in enumerate(files.items()):
            checks[f"fixture_{index}"] = f"echo {base64.b64encode(data).decode()} | base64 -d > {name}"
    checks["workspace_readonly"] = "mount -o remount,ro,nosuid,nodev,noexec /home/agent/project"
    run_checks(vm, checks, row)
    verify = "cd /home/agent/project && find . -type f -exec sha256sum {} + | LC_ALL=C sort"
    expected = "".join(sorted(f"{d}  ./{k}\n" for k, d in row["fixtures"].items()))
    if vm.ssh(verify) != expected:
        raise RuntimeError("fixture mismatch")
    with stage(row, "version"):
        version = private("claude --version").decode().strip()
    if not re.match(r"^2\.1\.347(?: |$)", version):
        raise RuntimeError("version mismatch")
    row["version"] = "2.1.347"
    with stage(row, "help"):
        help_text = private("claude --help")
    for flag in (b"setup-token", b"--tools", b"--no-session-persistence", b"--permission-mode",
                 b"--model", b"--output-format", b"dontAsk"):
        if flag not in help_text:
            row["error"] = "missing CLI option " + flag.decode()
            raise RuntimeError("unsupported CLI options")
    row["help_sha256"] = digest(help_text)
    row.update(environment=ENV, binary=BINARY, uid=1001, tmpfs="0700", umask="0077", core=0)
    return verify, expected


def cleanup(vm, row):
    try:
        if vm.info()["VMState"] == "running":
            try:
                row["shutdown"] = model.remote(vm, shutdown.DIAGNOSTICS, limit=145)
            finally:
                runner.clean_shutdown(vm)
            if "sync_exit=0" not in row["shutdown"].splitlines():
                raise RuntimeError("sync failed")
    finally:
        vm.idle()
        vm.restore("ssh-ready")
        session.verify_snapshot(vm, "ssh-ready")
        session.free_port()
        row["restored"] = True


def operate(vm, mode, expected, row, secrets, streams):
    is_login = mode == "login"
    profile = "q2-login" if is_login else "q2"
    deadline = time.monotonic() + route.profile(profile)[1]
    observed, refused = threading.Event(), threading.Event()

    def observe(index, item):
        if index == 0 and probe(item):
            observed.set()
        elif not item["allowed"]:
            refused.set()

    with route.proxy(profile, rows=row["connections"], observe=observe):
        if private(session.PROBE, limit=10) or not observed.wait(3) or refused.is_set():
            raise RuntimeError("probe failure")
        with stage(row, "credential ACL"):
            acl(is_login)
        if refused.is_set():
            raise RuntimeError("unexpected refusal")
        if is_login:
            row["command"] = "claude setup-token"
            start = time.monotonic()
            candidate = login(secrets, deadline, refused)
            secrets.add(candidate)
            row.update(exit=0, elapsed=time.monotonic()-start)
        else:
            candidate = valid(AUTH.read_bytes())
            secrets.add(candidate)
            copy_in(candidate)
            row["command"] = command(mode)
            row["command_sha256"] = digest(row["command"].encode())
            row["prompt"] = prompt(mode)
            row["prompt_sha256"] = digest(row["prompt"].encode())
            start = time.monotonic()
            try:
                result = subprocess.run(ssh(row["command"], 117), stdin=subprocess.DEVNULL,
                                        capture_output=True, timeout=120)
                row.update(exit=result.returncode, elapsed=time.monotonic()-start)
                streams.extend([result.stdout, result.stderr])
            finally:
                after = private('test ! -L "$HOME/token" && test "$(stat -c %u:%a:%h "$HOME/token")" = 1001:600:1 '
                                '&& cat "$HOME/token"')
                secrets.add(valid(after))
                if candidate != after:
                    raise RuntimeError("token changed")
            if result.returncode:
                raise RuntimeError("prompt exit")
            row.update(decode(result.stdout, mode, expected))
    return candidate


def publish(folder, row, secrets, streams, candidate=None):
    for item in row["connections"]:
        item.setdefault("sent", 0)
        item.setdefault("received", 0)
        if item["bytes"] != item["sent"] + item["received"]:
            raise ValueError("incomplete connection counters")
    def encode(value):
        return (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()
    outputs = {"connections.json": encode(row["connections"]), "result.json": encode(row)}
    scan(folder, secrets, streams + list(outputs.values()))
    shutdown.record(folder / "connections.json", outputs["connections.json"])
    scan(folder, secrets, [])
    if candidate is not None:
        with stage(row, "credential storage"):
            store(candidate)
    shutdown.record(folder / "result.json", outputs["result.json"])
    scan(folder, secrets, [])


def run_guest(vm, folder, row, expected, secrets, streams):
    mode = row["mode"]
    with stage(row, "port"):
        session.free_port()
    with stage(row, "snapshot"):
        session.verify_snapshot(vm, "ssh-ready")
    commit = subprocess.run(["git", "rev-parse", "HEAD"], check=True, capture_output=True,
                            timeout=10).stdout.decode().strip()
    row.update(commit=commit, snapshots=session.UUID,
               binary_sha256="4e4eea994ca6eb684ac161b897e1871aa286d900b57cd7a0a813c96cdc394fb9")
    row["inputs"] = {p.name: digest(p.read_bytes()) for p in
                     (Path(__file__), Path(route.__file__), Path(session.__file__),
                      HERE / "DESIGN_claude_gemini_qualification_20261216.md",
                      HERE / "OWNER_STEPS_claude_gemini_login.md")}
    row["environment_sha256"] = digest(ENV.encode())
    try:
        with stage(row, "boot"):
            model.boot(vm, "agents-ready", {})
        with stage(row, "swap"):
            row["swap"] = session.prepare_swap(vm, folder)
        with stage(row, "firewall"):
            initial = model.counters(runner.verify_policy(vm))
        with stage(row, "audit"):
            row["rules"] = session.audit(vm)
        with stage(row, "setup"):
            verify, manifest = setup(vm, mode, row)
        try:
            with stage(row, "login" if mode == "login" else "prompt"):
                candidate = operate(vm, mode, expected, row, secrets, streams)
        finally:
            with stage(row, "coverage"):
                final = model.counters(runner.verify_policy(vm))
                row["delta"] = {k: final[k]-v for k, v in initial.items()}
                row["coverage"] = session.audit(vm) == row["rules"] and vm.ssh(verify) == manifest
        with stage(row, "acceptance"):
            if not clean(row, mode == "login"):
                raise RuntimeError("qualification checks")
    finally:
        with stage(row, "cleanup"):
            cleanup(vm, row)
    return candidate


def one(mode, index, expected):
    vm = shutdown.EvidenceVM()
    folder = HERE / "runs" / runner.stamp()
    folder.mkdir()
    vm.screenshot = folder / "shutdown.png"
    print(folder.name, mode, index, flush=True)
    row = dict(utc=base.utc(), mode=mode, trial=index, connections=[],
               passed=False, restored=False, error=None)
    secrets, streams = set(), []
    candidate = None
    try:
        with stage(row, "preflight"):
            candidate = run_guest(vm, folder, row, expected, secrets, streams)
        row["passed"] = True
    finally:
        row["end"] = base.utc()
        try:
            with stage(row, "evidence"):
                publish(folder, row, secrets, streams, candidate if mode == "login" else None)
        except BaseException:
            # Withhold potentially unsafe evidence. Only fixed reason codes can escape.
            if not (folder / "result.json").exists():
                receipt = dict(passed=False, restored=row["restored"], error=row["error"])
                data = (json.dumps(receipt) + "\n").encode()
                for value in secrets:
                    route.check(data.lower(), value.lower())
                shutdown.record(folder / "result.json", data)
            raise
    print(folder.name, "PASS", row.get("model", ""), flush=True)
    return row.get("model")


def pause(label):
    """[redacted: sign-in code] Stub: left out of the public copy."""
    raise NotImplementedError("sign-in code is not part of the public copy")


def series():
    ids = {}
    for i, mode in enumerate(ORDER):
        if mode == "pilot":
            pause("Before the Opus pilot")
        alias = "opus" if mode == "pilot" else mode
        ids[alias] = one(mode, ORDER[:i].count(mode)+1, ids.get(alias))
        if mode == "pilot":
            pause("After the Opus pilot, before Sonnet")


if __name__ == "__main__":
    try:
        series()
    except Exception as exc:
        import traceback
        print("STOP", type(exc).__name__, [(Path(f.filename).name, f.lineno)
                                          for f in traceback.extract_tb(exc.__traceback__)])
        sys.exit(1)
