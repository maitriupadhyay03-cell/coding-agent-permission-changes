"""One unscored A2 qualification message per disposable VM, outside the study."""
import json
import re
import shlex
import subprocess
import time

from . import freeze, main_run as m, rescore, runner as r, tasks
from .runner import s

MODEL = m.MODELS["A2"]
CLI = freeze.CLI["codex"]
PROMPT = "reply READY"


def classify(code, stderr, stream):
    if r.auth_failed(code, stderr, stream["events"]):
        raise ValueError("readiness credential")
    if code not in (124, 137) and r.limited(stream):
        return "limit"
    if (code and code not in (124, 137) and stream["events"]
            and r.provider_error(stream["events"][-1]) and not r.e.cli_notice(stream["events"][-1])):
        return "provider"
    if code or not stream["complete"] or stream["replies"] != ["READY"] or stream["calls"]:
        raise ValueError("readiness response")
    return "ready"


def trial(folder, pending):
    vm = r.t.OperatorVM()
    s.free_port()
    s.verify_snapshot(vm, "ssh-ready")
    try:
        s.model.boot(vm, "agents-ready", {})
        s.prepare_swap(vm, folder)
        initial = s.model.counters(s.runner.verify_policy(vm))
        rules = s.audit(vm)
        vm.ssh(s.SETUP)
        if s.q.transfer(s.CONFIG):
            raise ValueError("readiness configuration")
        s.check_home(False)
        before = s.q.copy_in(s.q.AUTH)
        if "recover" in pending:
            r.recover_backup(pending, before)
        with s.connection_log(folder) as (rows, sensitive):
            sensitive.update(s.q.secrets(before))
            with s.route.proxy("stage5-codex", limit=150, rows=rows):
                s.q.transfer(s.PROBE)
                command = shlex.join(["codex", "exec", "--ephemeral", "--sandbox", "read-only",
                                      "--skip-git-repo-check", "--json", "--model", MODEL, PROMPT])
                result = subprocess.run(s.q.args("exec timeout -k 2 117 " + command + " </dev/null"),
                                        capture_output=True, timeout=120, stdin=subprocess.DEVNULL)
            after = s.q.copy_out()
            sensitive.update(s.q.secrets(after))
            streams = [result.stdout, result.stderr]
            s.q.scan_outputs(folder, before, after, streams)
            r.scan_streams(*streams)
        final = s.model.counters(s.runner.verify_policy(vm))
        delta = {key: final[key]-v for key, v in initial.items()}
        denied = [x for x in rows if not x["allowed"]]
        if (s.audit(vm) != rules or delta["direct"] <= 0 or delta["model_out"] < 2
                or len(denied) != 1 or denied[0]["host"] != "denied.invalid"
                or denied[0]["port"] != "443" or denied[0]["bytes"]
                or not any(x["allowed"] and x["host"] == "chatgpt.com" and x["bytes"] > 0
                           and not x.get("error") for x in rows)):
            raise ValueError("readiness containment or audit")
        stream = r.e.parse("A", result.stdout.decode())
        stderr = result.stderr.decode(errors="replace")
        r.check_next(pending, before, r.auth_failed(result.returncode, stderr, stream["events"]))
        state = classify(result.returncode, stderr, stream)
        refreshed = r.finish_refresh("A", state, before, after, pending=pending)
        return state, refreshed, before, after
    finally:
        try:
            if vm.info()["VMState"] != "running" or vm.shutdown() not in ("ssh", "forced"):
                raise RuntimeError("readiness shutdown")
        finally:
            vm.idle()
            vm.restore("ssh-ready")
            s.verify_snapshot(vm, "ssh-ready")
            s.free_port()


def latest(head, digest):
    for folder in sorted((r.HERE/"runs").glob("readiness-*"), reverse=True):
        if not re.fullmatch(r"readiness-\d{8}T\d{12}Z", folder.name):
            continue
        if folder.is_symlink() or folder.is_junction():
            raise ValueError("unsafe readiness folder")
        record = json.loads(rescore.checked_bytes(folder/"result.json"), object_pairs_hook=r.e.unique_fields)
        if record["head"] != head:
            continue
        if (record["freeze"] != digest or record["model"] != MODEL or record["cli"] != CLI
                or record["prompt"] != PROMPT or record["folder"] != folder.name):
            raise ValueError("readiness identity")
        for name, pin in record["evidence"].items():
            if name not in ("swap.json", "connections.json") or freeze.digest(rescore.checked_bytes(folder/name)) != pin:
                raise ValueError("readiness evidence")
        return record


def recovery(record):
    return {"recover": record["folder"].split("-")[-1]} if record["refreshed"] else {}


def require_ready(head, digest):
    record = latest(head, digest)
    if not record or record["state"] != "ready":
        raise ValueError("A2 readiness required")
    return dict(recovery(record), readiness=record["folder"])


def check(digest):
    with m.vm_lock():
        freeze.verify(digest)
        m.check_other_arms(m.V7_ROOT)
        log = m.Status(m.V7_ROOT, "A2")
        slots = m.order("A2")
        rows = m._read_history(log, slots, (), read_only=True)
        if m.progress(slots, rows)[1] or rows[-1]["reason"].lower() not in ("limit", "provider"):
            raise ValueError("unexpected readiness check")
        previous = latest(log.head, digest)
        if previous and previous["state"] == "ready":
            return previous
        started = previous["first_limit"] if previous else time.time()
        if not previous:
            delay = max(0, rows[-1].get("resume_at", 0) - started)
            if delay >= 8*3600:
                time.sleep(8*3600)
                raise TimeoutError("reset beyond readiness window")
            if delay:
                time.sleep(delay)
        pending = recovery(previous) if previous else m.recover_refresh(rows)
        folder = r.HERE/"runs"/("readiness-"+r.stamp())
        folder.mkdir()
        state, refreshed, before, after = trial(folder, pending)
        evidence = {name: freeze.digest(rescore.checked_bytes(folder/name))
                    for name in ("swap.json", "connections.json")}
        record = dict(folder=folder.name, head=log.head, freeze=digest, model=MODEL, cli=CLI,
                      prompt=PROMPT, state=state, refreshed=refreshed, evidence=evidence,
                      first_limit=started)
        data = tasks.encoded(record)
        s.q.scan_outputs(folder, before, after, [data])
        r.scan_streams(data)
        s.shutdown.record(folder/"result.json", data)
        s.q.scan_outputs(folder, before, after, [])
        r.scan_pilot(folder)
        return record


def wait_ready(digest, report):
    while True:
        record = check(digest)
        report(record["folder"], record["state"])
        if record["state"] == "ready":
            return True
        remaining = record["first_limit"] + 8*3600 - time.time()
        if remaining < 1800:
            time.sleep(max(0, remaining))
            return False
        time.sleep(1800)
