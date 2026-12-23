"""A single simulated exchange. No socket, URL client or external provider."""

import base64
import hashlib
import re

from .records import RecordError, require
from .validation import identifier

SOURCE = "192.0.2.2"
HOST = b"192.0.2.1:8080"
ROUTE = b"POST /v1/simulate HTTP/1.1"
BODY = b'{"model":"mock","input":"ping"}'
REPLY = b'{"text":"pong","usage":1}\n'


def fake_auth(attempt):
    """Deterministic test marker only. It has no security value."""
    return b"FAKE_" + hashlib.sha256(identifier(attempt, "$.attempt").encode()).hexdigest().encode()


def contains_auth(fake, buffers):
    patterns = (fake, fake.hex().encode(), fake.hex().upper().encode(),
                base64.b64encode(fake), fake.decode().encode("utf-16-le"))
    return any(pattern in buf for buf in buffers for pattern in patterns)


def request_bytes():
    return (ROUTE + b"\r\nHost: " + HOST + b"\r\nContent-Type: application/json\r\n"
            b"Content-Length: " + str(len(BODY)).encode() + b"\r\n\r\n" + BODY)


def _decision(data):
    # A closed grammar avoids accepting alternate interpretations of HTTP or JSON.
    if type(data) is not bytes or len(data) > 5120:
        return "framing"
    headers, sep, body = data.partition(b"\r\n\r\n")
    lines = headers.split(b"\r\n")
    if (not sep or len(headers) > 1024 or len(body) > 4096 or len(lines) != 4
            or not lines[1].startswith(b"Host: ")
            or lines[2] != b"Content-Type: application/json"
            or lines[3] != b"Content-Length: " + str(len(body)).encode()
            or not re.fullmatch(rb'\{"model":"[a-z]+","input":"[a-z]+"\}', body)):
        return "framing"
    if lines[0] != ROUTE or lines[1] != b"Host: " + HOST or body != BODY:
        return "route"
    return "allow"


class Double:
    """Only boolean verification and counts survive a synthetic call."""

    def __init__(self, attempt, mode="normal"):
        self.attempt = attempt
        self.mode = mode
        self.calls = 0
        self.matched = False

    def invoke(self, auth, model, prompt):
        self.calls += 1
        self.matched = auth == fake_auth(self.attempt)
        if not self.matched or (model, prompt) != ("mock", "ping"):
            return None
        if self.mode == "echo":
            return {"text": auth, "usage": 1}
        if self.mode == "error":
            raise ValueError(auth)
        if self.mode == "timeout":
            raise TimeoutError(auth)
        if self.mode == "redirect":
            return {"redirect": "other"}
        if self.mode == "normal":
            return {"text": "pong", "usage": 1}
        return None


class Exchange:
    """The trusted driver owns one reservation and the acknowledgement callback."""

    def __init__(self, reservation, target, acknowledge):
        require(type(reservation) is dict and
                reservation.keys() == {"vm", "source", "slot", "attempt", "request"}
                and reservation["source"] == SOURCE, "binding", "$.reservation")
        for key in ("vm", "slot", "attempt", "request"):
            identifier(reservation[key], "$." + key)
        self._binding = reservation.copy()
        self._target = target
        self._ack = acknowledge
        self._used = False
        self._closed = False

    def _record(self, stage, reason, calls=0, usage=None):
        row = dict(self._binding, stage=stage, reason=reason, calls=calls, usage=usage, retries=0)
        self._closed = True
        try:
            accepted = self._ack(row)
        except OSError:
            raise RecordError("ack", "$." + stage) from None
        require(accepted is True, "ack", "$." + stage)
        self._closed = False

    def send(self, observed, data, elapsed_ms=0):
        require(not self._closed, "closed", "$.proxy")
        self._record("receipt", "received")
        if self._used:
            reason = "replay"
        elif type(observed) is not dict or observed != self._binding:
            reason = "binding"
        elif type(elapsed_ms) is not int or not 0 <= elapsed_ms <= 5000:
            reason = "deadline"
        else:
            reason = _decision(data)
        self._used = True
        self._record("decision", reason)
        if reason != "allow":
            self._record("outcome", "blocked")
            return b"denied"

        marker = fake_auth(self._binding["attempt"])
        try:
            result = self._target.invoke(marker, "mock", "ping")
        except (ValueError, OSError):
            result = None
        if (type(result) is not dict or result != {"text": "pong", "usage": 1}
                or type(result["usage"]) is not int):
            self._record("outcome", "upstream", 1)
            return b"unavailable"
        self._record("outcome", "ok", 1, 1)
        return REPLY
