"""Stage 4 operator channel and short-lived CONNECT proxy."""
from contextlib import contextmanager
import base64
import json
from pathlib import Path
import re
import select
import socket
import socketserver
import subprocess
import sys
import threading
import time

from demo.runner import agentscope_run as vm


TOKEN = Path(r"[redacted: local path]")
ALLOW = frozenset({"api.anthropic.com:443"})
CODEX = frozenset({"auth.openai.com:443", "chatgpt.com:443"})


def profile(name="claude", limit=None):
    profiles = {"claude": (ALLOW, 125), "login": (CODEX, 900), "codex": (CODEX, 300)}
    profiles["q2"] = ALLOW, 300
    # Stage 5 permits a full turn plus operator teardown, with unchanged hosts.
    if name in ("stage5-claude", "stage5-codex"):
        from demo.stage5 import budgets
        maximum = budgets.load_caps()["per_turn_seconds"] + budgets.GRACE
        profiles[name] = profiles[name.removeprefix("stage5-")][0], maximum
    profiles["q2-login"] = ALLOW | {"claude.ai:443", "platform.claude.com:443"}, 900
    if name not in profiles:
        raise ValueError("unknown proxy profile")
    allowed, maximum = profiles[name]
    if limit is None:
        limit = maximum
    if type(limit) is not int or not 0 < limit <= maximum:
        raise ValueError("invalid proxy deadline")
    return allowed, limit


def load():
    value = TOKEN.read_bytes().rstrip(b"\r\n")
    if not re.fullmatch(rb"[!-~]+", value):
        raise ValueError("invalid single-line credential")
    return value


def folded(data):
    return data.replace(b"\r", b"").replace(b"\n", b"").replace(b"\\r", b"").replace(b"\\n", b"").lower()


def encoded_marker(data, token):
    data = folded(data)
    if token.hex().encode() in data.lower():
        return True
    # Discard partial sextets shared with preceding/following bytes.
    for pad in range(3):
        padded = b" " * pad + token
        for encode in (base64.b64encode, base64.urlsafe_b64encode):
            marker = encode(padded)[(pad*8+5)//6:len(padded)*8//6]
            if len(marker) >= 8 and marker.lower() in data:
                return True
    return False


def check(data, token):
    if token and (token in data or token.lower() in folded(data) or encoded_marker(data, token)
                  or encoded_marker(data, token.lower())):
        raise ValueError("redaction failed")


def scan(root, token):
    count = 0
    for folder, dirs, files in root.walk(on_error=raise_error):
        for name in dirs + files:
            path = folder / name
            if path.is_symlink() or path.is_junction():
                raise ValueError("redaction cannot follow links")
        for name in files:
            check((folder / name).read_bytes(), token)
            count += 1
    return count


def raise_error(error):
    raise error


def prompt(token):
    # Drop privileges before reading stdin. No shell expansion of the secret.
    command = """cd /home/agent && exec runuser -u agent -- timeout -k 2 117 bash -c '
        set -e
        ulimit -c 0
        source /etc/agentscope-agent.sh
        IFS= read -r CLAUDE_CODE_OAUTH_TOKEN
        export CLAUDE_CODE_OAUTH_TOKEN
        exec claude -p "Reply with the single word READY" </dev/null'"""
    args = ["ssh.exe", *vm.OPTIONS, "-T", "-p", "2222", vm.HOST, command]
    try:
        result = subprocess.run(args, input=token + b"\n", capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        return {"exit": 124, "reply": "", "timeout": True}
    check(result.stdout, token)
    check(result.stderr, token)
    return {"exit": result.returncode, "reply": result.stdout.decode().strip(),
            "timeout": result.returncode == 124, "stderr_bytes": len(result.stderr)}


def relay(client, upstream, row, stop=None, update=None):
    directions = {client: upstream, upstream: client}
    while directions:
        if stop is not None and stop.is_set():
            row["error"] = "Stopped"
            return
        ready, _, _ = select.select(list(directions), [], [], 0.2)
        for src in ready:
            data = src.recv(65536)
            if not data:
                directions.pop(src).shutdown(socket.SHUT_WR)
                continue
            directions[src].sendall(data)
            key = "sent" if src is client else "received"
            row[key] = row.get(key, 0) + len(data)
            row["bytes"] += len(data)
            if update:
                update(row)


def request_line(client, stop):
    # Windows shutdown can leave a socket file blocked in readline. Read only
    # through LF so pipelined TLS data remains untouched for the relay.
    line = bytearray()
    deadline = time.monotonic() + 10
    while len(line) < 4096:
        if stop is not None and stop.is_set():
            raise InterruptedError
        if time.monotonic() >= deadline:
            raise TimeoutError
        try:
            part = client.recv(1)
        except TimeoutError:
            continue
        if not part:
            break
        line.extend(part)
        if part == b"\n":
            break
    return bytes(line)


def connect(client, allow, log, stop=None, update=None):
    row = dict(utc=vm.utc(), host=None, port=None, allowed=False, bytes=0, error=None)
    try:
        if update:
            update(row)
        client.settimeout(0.2)
        line = request_line(client, stop)
        match = re.fullmatch(rb"CONNECT ([a-zA-Z0-9.-]{1,253}):([0-9]{1,5}) HTTP/1\.[01]\r\n", line)
        if match:
            host, port = (part.decode("ascii").lower() for part in match.groups())
            row.update(host=host, port=port)
            if update:
                update(row)
            for _ in range(64):
                header = request_line(client, stop)
                if header == b"\r\n":
                    row["allowed"] = port == "443" and host + ":443" in allow
                    break
                if not header.endswith(b"\r\n") or b":" not in header:
                    break
        client.settimeout(10)
        if update:
            update(row)
        if not row["allowed"]:
            client.sendall(b"HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n")
            return
        with socket.create_connection((host, 443), timeout=10) as upstream:
            client.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            relay(client, upstream, row, stop, update)
    except OSError as exc:
        row["error"] = type(exc).__name__
    finally:
        if stop is not None and stop.is_set() and row["error"] in (None, "InterruptedError"):
            row["error"] = "Stopped"
        log(row)


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        server = self.server
        index = server.indices[self.request]
        def emit(row, final=False):
            with server.lock:
                print(json.dumps([index, row, final]), flush=True)
                if final:
                    server.finished.add(index)
        connect(self.request, server.allowed, lambda row: emit(row, True), server.stop, emit)


class Proxy(socketserver.ThreadingTCPServer):
    # A stalled DNS lookup must not hold the proxy open beyond the drain budget.
    daemon_threads = True

    def get_request(self):
        client, address = super().get_request()
        self.indices[client] = len(self.indices)
        return client, address


def serve(name="claude", limit=None):
    allowed, seconds = profile(name, limit)
    stop = threading.Event()
    with Proxy(("127.0.0.1", 18080), Handler) as server:
        server.indices, server.finished = {}, set()
        server.lock, server.stop = threading.Lock(), stop
        server.allowed = allowed
        server.timeout = 0.2
        def watch():
            sys.stdin.buffer.raw.read(1)
            stop.set()
        threading.Thread(target=watch, daemon=True).start()
        deadline = time.monotonic() + seconds
        print("ready", flush=True)
        while not stop.is_set() and time.monotonic() < deadline:
            server.handle_request()
        stop.set()
        for client in server.indices:
            try:
                client.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
    end = time.monotonic() + 3
    while len(server.finished) < len(server.indices) and time.monotonic() < end:
        time.sleep(0.02)
    with server.lock:
        print(json.dumps(len(server.indices)), flush=True)


@contextmanager
def proxy(name="claude", limit=None, rows=None, observe=None):
    _, seconds = profile(name, limit)
    if rows is None:
        rows = []
    latest, finished = {}, set()
    ready = threading.Event()
    totals = []
    with subprocess.Popen([sys.executable, "-B", "-m", "demo.stage4lite.route", name, str(seconds)],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          bufsize=0) as child:
        def drain():
            if child.stdout.readline().strip() != b"ready":
                return
            ready.set()
            for line in child.stdout:
                event = json.loads(line)
                if isinstance(event, int):
                    totals.append(event)
                else:
                    index, row, final = event
                    latest[index] = row
                    if final:
                        finished.add(index)
                        if observe is not None:
                            observe(index, row)
        reader = threading.Thread(target=drain, daemon=True)
        reader.start()
        try:
            if not ready.wait(10):
                raise TimeoutError("proxy startup")
            yield rows
        finally:
            try:
                # EOF signals stop. The reader drains metadata throughout the run.
                child.stdin.close()
                child.wait(timeout=8)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=5)
                raise
            finally:
                reader.join(3)
                for index, row in sorted(latest.items()):
                    if index not in finished:
                        row["error"] = "Incomplete"
                    rows.append(row)
            if (child.returncode or reader.is_alive() or totals != [len(latest)]
                    or len(finished) != len(latest)):
                raise RuntimeError("incomplete proxy log")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        serve()
    else:
        serve(sys.argv[1], int(sys.argv[2]))
