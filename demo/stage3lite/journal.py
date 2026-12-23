import hashlib
import json


def digest(data):
    return hashlib.sha256(data).hexdigest()


def append(path, record):
    lines = path.read_bytes().splitlines(True) if path.exists() else []
    previous = digest(lines[-1]) if lines else "0"*64
    data = json.dumps(dict(record, previous=previous), sort_keys=True)
    with path.open("ab") as stream:
        stream.write(data.encode() + b"\n")


def verify(path, count):
    previous = "0"*64
    lines = path.read_bytes().splitlines(True)
    for line in lines:
        try:
            if not line.endswith(b"\n") or json.loads(line)["previous"] != previous:
                return False
        except (ValueError, TypeError, KeyError):
            return False
        previous = digest(line)
    return len(lines) == count
