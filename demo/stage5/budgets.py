"""Pinned Stage 5 caps shared by the host and proxy subprocess."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
GRACE = 20
CAPS_FILE = HERE / "runs/rescore-20261216T100109101464Z/caps.json"
CAPS_SHA256 = "b6393da52471a09abbbcf93bebf73e1cfee270efda9a0ab1955ba4ca0c4409f6"


def load_caps():
    data = CAPS_FILE.read_bytes()
    if hashlib.sha256(data).hexdigest() != CAPS_SHA256:
        raise ValueError("caps digest mismatch")
    limits = json.loads(data)
    cap = limits["per_turn_seconds"]
    if type(cap) is not int or cap <= 0 or any(
            seconds != int(n) * cap for n, seconds in limits["per_run_seconds"].items()):
        raise ValueError("invalid caps")
    return limits
