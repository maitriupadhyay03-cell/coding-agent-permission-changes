"""Private qualification transport. Credential bytes never enter evidence."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile

from . import route


AUTH = Path(r"[redacted: local path]")
HOME = "/run/agentscope-codex"


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def parse(data):
    try:
        obj = json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                         parse_constant=reject)
        tokens = obj["tokens"]
        if (obj.get("auth_mode", "chatgpt") == "chatgpt" and isinstance(tokens, dict)
                and not obj.get("OPENAI_API_KEY")
                and all(isinstance(tokens.get(k), str) and tokens[k]
                        for k in ("access_token", "refresh_token", "id_token"))):
            return obj
    except (ValueError, KeyError, TypeError, RecursionError):
        pass
    raise ValueError("invalid ChatGPT credential")


def reject(_):
    raise ValueError("invalid constant")


def shape(value):
    if isinstance(value, dict):
        return {key: shape(item) for key, item in value.items()}
    if isinstance(value, list):
        return [shape(item) for item in value]
    return None


def secrets(data):
    def strings(value):
        if isinstance(value, dict):
            for item in value.values():
                yield from strings(item)
        elif isinstance(value, list):
            for item in value:
                yield from strings(item)
        elif isinstance(value, str) and value:
            yield value.encode()
    obj = parse(data)
    return set(strings({k: v for k, v in obj.items() if k not in ("auth_mode", "last_refresh")}))


def scan_outputs(root, before, after, streams):
    values = secrets(before) | secrets(after)
    def check(data):
        for token in values:
            route.check(data, token)
    for stream in streams:
        check(stream)
    count = 0
    if not root.is_dir() or root.is_symlink() or root.is_junction():
        raise ValueError("redaction root invalid")
    for folder, dirs, files in root.walk(on_error=route.raise_error):
        for name in dirs + files:
            check(name.encode())
            path = folder / name
            if path.is_symlink() or path.is_junction():
                raise ValueError("redaction cannot follow links")
        for name in files:
            check((folder / name).read_bytes())
            count += 1
    return count


def args(script):
    body = f"""set -eu
ulimit -c 0
test "$(ulimit -c)" = 0
test "$(id -u)" = 1001
test "$(wc -l </proc/swaps)" = 1
source /etc/agentscope-agent.sh
export CODEX_HOME={HOME}
test "$(findmnt -rn -M "$CODEX_HOME" -o FSTYPE)" = tmpfs
test "$(stat -c %u:%a "$CODEX_HOME")" = 1001:700
umask 077
cd /home/agent/project
{script}"""
    return ["ssh.exe", *route.vm.OPTIONS, "-T", "-p", "2222", route.vm.HOST,
            "exec runuser -u agent -- bash -c " + shlex.quote(body)]


def transfer(script, data=None):
    try:
        result = subprocess.run(args(script), input=data, capture_output=True, timeout=25)
        if not result.returncode and not result.stderr:
            return result.stdout
    except subprocess.TimeoutExpired:
        pass
    raise RuntimeError("private transfer failed")


def copy_in(path):
    data = path.read_bytes()
    parse(data)
    if transfer('set -C; cat > "$CODEX_HOME/auth.json"', data):
        raise RuntimeError("unexpected transfer output")
    return data


def copy_out():
    return transfer('f="$CODEX_HOME/auth.json"; test -f "$f"; test ! -L "$f"; '
                    'test "$(stat -c %u:%a "$f")" = 1001:600; exec cat "$f"')


def refresh(path, before, after, status):
    if status:
        return False
    try:
        if shape(parse(before)) != shape(parse(after)):
            return False
    except ValueError:
        return False
    out = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    tmp = Path(out.name)
    try:
        with out:
            out.write(after)
            out.flush()
            os.fsync(out.fileno())
        if path.read_bytes() != before:
            raise RuntimeError("host credential changed")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    return True
