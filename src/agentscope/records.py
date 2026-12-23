"""Strict JSON at the byte boundary. Domain validators check record bodies."""

import json


KINDS = ("family", "messages", "configuration", "inventory", "design", "manifest")


class RecordError(ValueError):
    def __init__(self, code, path):
        self.code = code
        self.path = path
        super().__init__(f"{code} at {path}")


def require(condition, code, path):
    if not condition:
        raise RecordError(code, path)


def envelope(kind):
    return {"kind": kind, "schema_version": 1, "material": "synthetic-dev"}


def _object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate", "$")
        result[key] = value
    return result


def _bad_number(token):
    raise RecordError("number", "$")


def _check(value, path):
    if type(value) is dict:
        require(all(type(k) is str for k in value), "key", path)
        for key in sorted(value):
            _check(key, path)
            _check(value[key], f"{path}.{key}")
    elif type(value) is list:
        for i, item in enumerate(value):
            _check(item, f"{path}[{i}]")
    elif type(value) is str:
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            raise RecordError("unicode", path) from None
    else:
        require(value is None or type(value) in (int, bool), "type", path)


def check_record(record):
    require(type(record) is dict, "type", "$")
    for key, expected in envelope(None).items():
        path = "$." + key
        require(key in record, "required", path)
        actual = record[key]
        if key == "kind":
            require(actual in KINDS, "unsupported", path)
        else:
            require(type(actual) is type(expected) and actual == expected, "unsupported", path)
    try:
        _check(record, "$")
    except RecursionError:
        raise RecordError("depth", "$") from None


def decode(data):
    require(type(data) is bytes, "type", "$")
    require(not data.startswith(b"\xef\xbb\xbf"), "utf8", "$")
    try:
        record = json.loads(data.decode("utf-8"), object_pairs_hook=_object,
                            parse_float=_bad_number, parse_constant=_bad_number)
    except RecordError:
        raise
    except UnicodeDecodeError:
        raise RecordError("utf8", "$") from None
    except (ValueError, RecursionError):
        raise RecordError("json", "$") from None
    check_record(record)
    return record


def canonical_bytes(value):
    """Serialize an already checked value, including scheduling key arrays."""
    try:
        text = json.dumps(value, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False)
        return (text + "\n").encode("utf-8")
    except (ValueError, RecursionError):
        raise RecordError("json", "$") from None


def encode(record):
    check_record(record)
    return canonical_bytes(record)
