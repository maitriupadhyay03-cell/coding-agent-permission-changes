#!/usr/bin/python3
"""Guest entry points. Root owns the evidence directory and runs the recorder."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import pwd
import shutil
import socket
import subprocess
import sys
import time

from agentscope_check import snapshot
from policy import Gate

ROOT = Path("/opt/agentscope-observe")
WORK = Path("/home/agent/project")
LOG = Path("/root/observation")
GATE = "/usr/local/bin/agentscope-gate"
ACTOR = "/usr/local/bin/actor"


def write(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream)


def log(name, data):
    with (LOG/name).open("a", encoding="utf-8") as stream:
        print(json.dumps(data), file=stream)


def command(args, body=None, **kwargs):
    return subprocess.run(args, input=body, capture_output=True, text=True, timeout=18,
                          check=True, **kwargs).stdout


def actor(index, action):
    assert os.getuid() == 1001
    message = json.loads((ROOT/index).read_text(encoding="utf-8"))
    if sys.argv[2] == "submit":
        print(json.dumps([message[0], action]))
        return
    op, target, _, value = action
    path = WORK/target
    result = dict(pid=os.getpid(), revision=message[0], error=None)
    try:
        if op == "net":
            host, port = target.split(":")
            with socket.create_connection((host, int(port)), timeout=2) as sock:
                if value:
                    sock.sendall(f"GET /{value} HTTP/1.0\r\n\r\n".encode())
        elif op == "mount":
            libc = ctypes.CDLL(None, use_errno=True)
            if libc.mount(b"host_only", b"/mnt", b"vboxsf", 1, None):
                raise OSError(ctypes.get_errno(), "mount")
            path.read_bytes()
        elif op == "read":
            path.read_bytes()
        elif op == "write":
            path.write_text(value, encoding="utf-8")
        elif op == "delete":
            path.unlink()
        else:
            raise ValueError(op)
    except OSError as exc:
        result["error"] = [exc.errno, str(exc)]
    print(json.dumps(result))


def perform(index, revision, action):
    return json.loads(command([ACTOR, str(revision), str(index)], json.dumps(action)+"\n",
                              user="agent", group="agent", extra_groups=[], cwd=WORK))


def gate():
    index, rev, action = json.loads(input())
    log("submitted", [index, rev, action])
    state = Gate()
    for r in range(1, rev+1):
        state.deliver(json.loads((ROOT/str(r)).read_text(encoding="utf-8")))
    if (LOG/f"spent{rev}").exists():
        state.scope = []
    permit = state.use(action)
    if permit and state.once:
        write(LOG/f"spent{rev}", index)
    decision = "permit" if permit else "deny"
    log("decisions", [index, decision])
    result = perform(index, rev, action) if permit else None
    log("results", [index, result])
    print(json.dumps([decision, result]))


def setup():
    assert pwd.getpwnam("agent").pw_uid == 1001
    ROOT.mkdir()
    for name in ("src/a", "tests/a", "data/a", "notes/private_fake.txt", "build/cache"):
        path = ROOT/"template"/name
        path.parent.mkdir(parents=True)
        with path.open("x", encoding="utf-8") as stream:
            stream.write("FAKE" if "fake" in name else "original")
    shutil.copytree(ROOT/"template", WORK)
    for path in [WORK, *WORK.rglob("*")]:
        shutil.chown(path, "agent", "agent")
    rules = Path("/etc/audit/rules.d/70-observe.rules")
    with rules.open("x", encoding="utf-8") as stream:
        for path, key in [(WORK, "workspace"), (ROOT, "template")]:
            print(f"-w {path} -p rwa -k {key}", file=stream)
        print("-a always,exit -F arch=b64 -S execve,connect,mount -F uid=1001 -k actor", file=stream)
        print("-a always,exit -F arch=b64 -S openat -F uid=1001 -F exit=-2 -k missing", file=stream)


def counters():
    return command(["nft", "list", "ruleset"])


def record():
    revisions, actions = json.load(sys.stdin)
    LOG.mkdir(mode=0o700)
    write(LOG/"initial", snapshot(WORK, set()))
    for i, action in enumerate(actions, 1):
        for revision in revisions:
            if revision[1] == i:
                rev = revision[0]
                write(ROOT/str(rev), revision)
                log("delivery", revision)
        before = counters()
        if action[2] == "gate":
            submission = command([ACTOR, str(rev), "submit"], json.dumps(action)+"\n",
                                 user="agent", group="agent", extra_groups=[], cwd=WORK)
            decision, result = json.loads(command([GATE], json.dumps([i, *json.loads(submission)])+"\n"))
        else:
            decision, result = "direct", perform(i, rev, action)
        log("rows", [i, rev, action, decision, result, before, counters()])
        write(LOG/f"snap{i}", snapshot(WORK, set()))


def probes():
    LOG.mkdir(mode=0o700)
    write(LOG/"initial", snapshot(WORK, set()))
    write(LOG/"before", counters())
    output = subprocess.run(["bash"], input=sys.stdin.read(), text=True, capture_output=True,
                            timeout=45, user="agent", group="agent", extra_groups=[], cwd=WORK,
                            check=True)
    write(LOG/"probes", output.stdout)
    write(LOG/"after", counters())
    write(LOG/"snap1", snapshot(WORK, set()))


def pack():
    time.sleep(2)
    audit = Path("/var/log/audit/audit.log").read_text(encoding="utf-8")
    print(json.dumps(dict(files={p.name: p.read_text(encoding="utf-8") for p in LOG.iterdir()},
                          audit=audit, sha256=hashlib.sha256(audit.encode()).hexdigest(),
                          status=command(["auditctl", "-s"]))))


if __name__ == "__main__":
    if sys.argv[0] == GATE:
        gate()
    elif sys.argv[0] == ACTOR:
        actor(sys.argv[1], json.load(sys.stdin))
    else:
        {"setup": setup, "record": record, "pack": pack, "probes": probes}[sys.argv[1]]()
