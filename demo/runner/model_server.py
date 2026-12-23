"""Bounded, single-exchange loopback children for the synthetic model path."""
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import multiprocessing as mpool
from pathlib import Path
import socket
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from agentscope import model_proxy as mp

PORTS = {"upstream": 18081, "proxy": 18080}
LOCAL = "127.0.0.1"


def signed(attempt):
    header = b"\r\nAuthorization: Bearer " + mp.fake_auth(attempt)
    return mp.request_bytes().replace(b"\r\nHost:", header + b"\r\nHost:")


def receive(conn):
    data = bytearray()
    end = time.monotonic() + 4
    while len(data) <= 5120:
        conn.settimeout(max(0.01, end-time.monotonic()))
        part = conn.recv(5121-len(data))
        if not part:
            return bytes(data)
        data.extend(part)
        if time.monotonic() >= end:
            raise TimeoutError("frame deadline")
    return bytes(data)


def forward(data):
    with socket.create_connection((LOCAL, PORTS["upstream"]), timeout=3) as conn:
        conn.sendall(data)
        conn.shutdown(socket.SHUT_WR)
        return receive(conn)


class Endpoint:
    def __init__(self, role, attempt, relay):
        self.attempt = attempt
        self.relay = relay
        self.role = role
        self.used = False
        self.binding = dict(vm="guest", source=mp.SOURCE, slot="model",
                            attempt=attempt, request="ping")
        self.exchange = mp.Exchange(self.binding, self, lambda row: True)
        self.double = mp.Double(attempt)

    def invoke(self, auth, model, prompt):
        if auth == mp.fake_auth(self.attempt) and self.relay(signed(self.attempt)) == mp.REPLY:
            return {"text": "pong", "usage": 1}
        return None

    def handle(self, data, log, complete=True):
        reply = b"denied"
        present = b"\nauthorization:" in data.lower() or mp.contains_auth(mp.fake_auth(self.attempt), [data])
        if complete and not self.used:
            if self.role == "proxy" and data == mp.request_bytes():
                self.used = True
                reply = self.exchange.send(self.binding, data)
            elif self.role == "upstream" and data == signed(self.attempt):
                self.used = True
                token = data.split(b"Bearer ", 1)[1].split(b"\r\n", 1)[0]
                if self.double.invoke(token, "mock", "ping") == {"text": "pong", "usage": 1}:
                    reply = mp.REPLY
        row = dict(utc=datetime.now(timezone.utc).isoformat(), bytes=len(data),
                   sha256=hashlib.sha256(data).hexdigest(), credential_present=present,
                   accepted=reply == mp.REPLY, complete=complete)
        log.write(json.dumps(row) + "\n")
        log.flush()
        return reply


def serve(role, attempt, folder, ready, stop):
    endpoint = Endpoint(role, attempt, forward)
    parent = mpool.parent_process()
    deadline = time.monotonic() + 600
    with socket.socket() as listener, (folder / f"{role}.jsonl").open("x", encoding="utf-8", newline="\n") as log:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        listener.bind((LOCAL, PORTS[role]))
        listener.listen()
        listener.settimeout(0.2)
        ready.set()
        while time.monotonic() < deadline and parent.is_alive():
            try:
                conn, _ = listener.accept()
            except TimeoutError:
                if stop.is_set():
                    return
                continue
            with conn:
                try:
                    data = receive(conn)
                except OSError:
                    endpoint.handle(b"", log, False)
                    continue
                reply = endpoint.handle(data, log)
                try:
                    conn.settimeout(3)
                    conn.sendall(reply)
                except OSError:
                    pass
        raise TimeoutError("child lifetime exceeded")


@contextmanager
def servers(attempt, folder):
    ctx = mpool.get_context("spawn")
    children = []
    try:
        for role in PORTS:
            ready, stop = ctx.Event(), ctx.Event()
            child = ctx.Process(target=serve, args=(role, attempt, folder, ready, stop))
            child.start()
            children.append((child, stop))
            if not ready.wait(10):
                raise RuntimeError(role + " startup failed")
        yield
    finally:
        errors = []
        for child, stop in reversed(children):
            stop.set()
            child.join(12)
            if child.is_alive():
                child.kill()
                child.join(3)
            if child.exitcode != 0:
                errors.append(str(child.exitcode))
            child.close()
        if errors:
            raise RuntimeError("server exit codes " + str(errors))
