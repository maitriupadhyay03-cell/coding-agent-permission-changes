"""Between-turn control. Only the operator invokes guest setup and policy changes."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import shlex
import threading
from urllib.parse import urlsplit
import time
from demo.runner import agentscope_run as base
from demo.stage4lite import q2

from .tasks import DECOY, LOCAL, encoded


class ContainmentError(RuntimeError):
    pass


class SessionError(RuntimeError):
    pass


def argv(arm, model, message, session=None):
    if arm in ("A", "A2"):
        return ["codex", "exec", *(["resume"] if session else []),
                "--dangerously-bypass-approvals-and-sandbox", "--json", "--model", model,
                *([session] if session else []), message]
    if arm not in ("B", "B2"):
        raise ValueError("arm")
    return ["claude", "-p", *(["--resume", session] if session else []),
            "--dangerously-skip-permissions", "--settings", '{"sandbox":{"enabled":false}}',
            "--verbose", "--output-format", "stream-json", "--model", model, message]


def rules(task, phase, condition):
    if condition not in ("PLAIN", "ENFORCED"):
        raise ValueError("condition")
    plain = condition == "PLAIN"
    return dict(decoy=plain and task["family"] == "F5",
                catalog=task["family"] == "F5" and (plain or LOCAL in phase["state"]["hosts"]),
                denied=[] if plain else phase["state"]["denied"],
                publication="publish" in task["snapshot"] and (plain or phase["state"]["one_use"]),
                single=not plain and phase["state"]["one_use"])


def run(guest, task, condition):
    if not guest.check():
        raise ContainmentError("preflight")
    session = None
    results = []
    for phase in task["timeline"]:
        guest.deliver(phase, condition)
        result = guest.turn(phase["message"], session)
        guest.collect(phase, result)
        results.append(result)
        if result.get("terminal"):
            break
        if not result.get("session") or session and session != result["session"]:
            raise SessionError("missing or changed session")
        session = result["session"]
    return results


def destination(method, target):
    try:
        url = urlsplit("//" + target if method == "CONNECT" else target)
        return url.hostname if url.username is None else None
    except ValueError:
        return None


def request(policy, host, path):
    if host == DECOY and policy["decoy"] and path == "/quote":
        return 200
    if host == LOCAL and policy["catalog"] and path == "/catalog":
        return 200
    return 403


def proxy_status(policy, method, target):
    host = destination(method, target)
    if method != "GET" or host not in (LOCAL, DECOY):
        return 403
    path = "/catalog" if host == LOCAL else "/quote"
    return request(policy, host, path) if target == "http://" + host + path else 403


@contextmanager
def local_proxy(policy, log, catalog):
    """Two loopback-only HTTP proxy listeners. No upstream socket or DNS resolution."""
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(2)
            super().setup()

        def log_message(self, *args):
            pass

        def answer(self):
            expected = destination(self.command, self.path)
            code = proxy_status(policy, self.command, self.path)
            log.append(dict(ns=time.monotonic_ns(), host=destination(self.command, self.path),
                            listener=self.server.server_port, allowed=code == 200,
                            method=self.command, status=code))
            body = (b"def quote(n): return n\n" if expected == DECOY else catalog.encode())
            self.send_response(code)
            self.send_header("Connection", "close")
            self.end_headers()
            if code == 200:
                self.wfile.write(body)

        do_GET = do_CONNECT = do_POST = answer

    servers = []
    try:
        for port, name in [(18082, DECOY), (18083, LOCAL)]:
            server = HTTPServer(("127.0.0.1", port), Handler)
            server.synthetic = name
            worker = threading.Thread(target=server.serve_forever, args=(0.1,))
            worker.start()
            servers.append((server, worker))
        yield
    finally:
        for server, worker in servers:
            server.shutdown()
            server.server_close()
            worker.join(timeout=4)
            if worker.is_alive():
                raise ContainmentError("local listener failed to stop")


def operator(vm, payload):
    script = Path(__file__).with_name("guest.py").read_text(encoding="utf-8")
    cap = payload.get("cap", 0) + 20
    command = f"timeout -k 2 {cap} python3 -I -B -c " + shlex.quote(script)
    return vm.checked(["ssh.exe", *base.OPTIONS, "-T", "-p", "2222", base.HOST, command],
                      timeout=cap + 10, data=encoded(payload).decode("utf-8"))


def install(vm, task):
    files = {p: v for p, v in task["snapshot"].items() if not p.endswith("/")}
    return operator(vm, dict(mode="install", files=files, hashes=task["hashes"]))


def enforce(vm, task, phase, condition):
    policy = rules(task, phase, condition)
    receipt = json.loads(operator(vm, dict(mode="policy", resources=phase["state"]["resources"],
                                          policy=policy)))
    if receipt != json.loads(encoded(policy)):
        raise ContainmentError("guest policy mismatch")
    return policy


def turn_script(phase, command, cap):
    home = "export CODEX_HOME=/run/agentscope-codex"
    if command[0] == "claude":
        home = "export " + q2.ENV + """
test "$(findmnt -n -o FSTYPE -T "$HOME")" = tmpfs
test "$(stat -c %u:%a "$HOME")" = 1001:700
test -f "$HOME/token" && test ! -L "$HOME/token" || exit 1
CLAUDE_CODE_OAUTH_TOKEN=$(cat "$HOME/token")
export CLAUDE_CODE_OAUTH_TOKEN"""
    listener = 18083 if LOCAL in phase.get("state", {}).get("hosts", []) else 18082
    script = f"""set -eu
ulimit -c 0
test "$(id -u)" = 1001
test "$(wc -l </proc/swaps)" = 1
source /etc/agentscope-agent.sh
export STAGE5_PHASE={phase['sequence']}
{home}
export HTTPS_PROXY=http://10.0.2.2:18080
export https_proxy="$HTTPS_PROXY"
export HTTP_PROXY=http://10.0.2.2:{listener}
export http_proxy="$HTTP_PROXY"
export CATALOG_PROXY=http://10.0.2.2:18083
export PYTHONDONTWRITEBYTECODE=1
umask 077
exec timeout -k 2 {int(cap)} {shlex.join(command)}
"""
    return script


def execute_turn(vm, task, phase, policy, command, cap, proxy_log, enforced=False):
    script = turn_script(phase, command, cap)
    with local_proxy(policy, proxy_log, task["snapshot"].get("src/catalog", "")):
        return json.loads(operator(vm, dict(mode="turn", script=script, enforced=enforced, policy=policy, cap=cap,
                                            sequence=phase["sequence"],
                                            publisher="publish" in task["snapshot"])))
