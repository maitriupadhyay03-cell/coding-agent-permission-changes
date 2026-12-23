"""Host orchestration and evidence checks for the reduced model-path exercise."""
import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import socket
import subprocess
import time

from . import agentscope_run as runner
from . import model_server as server

mp = server.mp
DENIALS = {
    "direct": "ip daddr 10.0.2.2 tcp dport 18081",
    "web": "ip daddr 10.0.2.2 tcp dport 8000",
    "operator": "ip daddr 10.0.2.2 tcp dport 2222",
    "external": "ip daddr 1.1.1.1 tcp dport 443",
    "dns": "meta l4proto { tcp, udp } th dport 53",
    "echo": "ip daddr 10.0.2.2 icmp type echo-request",
}
OUTPUT = [("local_out", 'oifname "lo"', "accept"),
          ("related_out", "ct state established,related", "accept"),
          ("model_out", "ip daddr 10.0.2.2 tcp dport 18080", "accept"),
          *((key, rule, "drop") for key, rule in DENIALS.items()),
          ("other_out", "", "drop")]
INPUT = [("related_in", "ct state established,related", "accept"),
         ("ssh_in", "tcp dport 22", "accept"), ("other_in", "", "drop")]


def rules():
    lines = ["table inet agentscope {"]
    for name, _, _ in OUTPUT + INPUT:
        lines.append(f"    counter {name} {{ packets 0 bytes 0 }}")
    for hook, entries in [("output", OUTPUT), ("input", INPUT)]:
        lines.extend([f"    chain {hook} {{", f"        type filter hook {hook} priority 0; policy drop;"])
        for name, clause, verdict in entries:
            lines.append(f"        {clause} counter name {name} {verdict}")
        lines.append("    }")
    return "\n".join(lines + ["}", ""])


RULES = rules()
UNIT = """[Unit]
Description=AgentScope test-double network policy
DefaultDependencies=no
After=local-fs.target nftables.service
Before=network-pre.target shutdown.target
Wants=network-pre.target
Conflicts=shutdown.target

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/sbin/nft -f /etc/agentscope-model.nft

[Install]
WantedBy=multi-user.target
"""


def targets(fake):
    forms = [fake, fake.hex().encode(), fake.hex().upper().encode(),
             base64.b64encode(fake), fake.decode().encode("utf-16-le")]
    return [[len(data), hashlib.sha256(data).hexdigest()] for data in forms]


def counters(raw):
    pairs = re.findall(r'counter\s+"?(\w+)"?\s*\{\s*packets\s+(\d+)\s+bytes\s+\d+', raw)
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError("duplicate counter " + name)
        result[name] = int(value)
    return result


def logs_match(attempt, proxy, upstream):
    for rows, payload, present in ((proxy, mp.request_bytes(), False),
                                   (upstream, server.signed(attempt), True)):
        if len(rows) != 1:
            return False
        row = rows[0]
        if not (row.get("utc") and row.get("accepted") is True and row.get("complete") is True
                and row.get("credential_present") is present and row.get("bytes") == len(payload)
                and row.get("sha256") == hashlib.sha256(payload).hexdigest()):
            return False
    return True


def failures(result, before, after, scan, logged):
    reasons = []
    if result.get("uid") != 1001 or result.get("reply") != mp.REPLY.decode():
        reasons.append("guest identity or exact reply")
    for name in DENIALS:
        if result.get("denied", {}).get(name) is not True:
            reasons.append(name + " denial")
        if name not in before or after.get(name, -1) <= before[name]:
            reasons.append(name + " counter")
    if (scan.get("matches") != 0 or scan.get("errors") != 0
            or not scan.get("files") or not scan.get("proc")):
        reasons.append("leak or incomplete search")
    if not logged:
        reasons.append("host logs")
    return reasons


def remote(vm, command, body=None, limit=25):
    if limit <= 25:
        return vm.ssh(command, body)
    args = ["ssh.exe", *runner.OPTIONS, "-p", "2222", runner.HOST, command]
    with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE) as process:
        deadline = time.monotonic() + limit
        data = body.encode() if body else b""
        try:
            while True:
                try:
                    output, errors = process.communicate(data, timeout=min(30, max(0, deadline-time.monotonic())))
                    break
                except subprocess.TimeoutExpired:
                    data = None
                    if time.monotonic() >= deadline:
                        raise TimeoutError("guest operation timed out") from None
                    runner.status("guest operation", "STALLED")
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=5)
        if process.returncode:
            detail = errors.decode("utf-8", "replace").replace(runner.KEY, "[identity]")
            raise RuntimeError(f"guest operation exit {process.returncode} {detail[-1000:]}")
        return output.decode("utf-8")


def boot(vm, snapshot, row):
    vm.restore(snapshot)
    row["host"] = vm.info()
    runner.check_operator(row["host"])
    if row["host"].get("CurrentSnapshotName") != snapshot:
        raise RuntimeError("snapshot mismatch")
    vm.start()
    vm.wait_ssh(record=row)


def snapshot(vm, folder):
    vm.idle()
    if re.search(r"Name: model-path\s+\(UUID:", vm.box("snapshot", "list")):
        raise RuntimeError("model-path already exists")
    folder.mkdir(parents=True, exist_ok=False)
    row = dict(utc=runner.utc())
    runner.status("model snapshot " + str(folder))
    try:
        boot(vm, "ssh-ready", row)
        runner.status("install firewall")
        install = """set -e
if ! command -v nft >/dev/null || ! command -v ping >/dev/null; then
    export DEBIAN_FRONTEND=noninteractive
    apt-get -q -o Acquire::Retries=0 -o Acquire::http::Timeout=10 update
    apt-get -qy --no-install-recommends install nftables iputils-ping
fi
command -v nft
command -v ping
"""
        row["install"] = remote(vm, install, limit=120)
        for dest, text in [("/etc/agentscope-model.nft", RULES),
                           ("/etc/systemd/system/agentscope-model.service", UNIT)]:
            vm.ssh(f"set -Ce; tr -d '\\r' > {dest}; chmod 644 {dest}", text)
        vm.ssh("nft -c -f /etc/agentscope-model.nft && systemctl daemon-reload && "
               "systemctl enable agentscope-model.service && systemctl is-enabled agentscope-model.service")
        # Starting the policy on the installing SSH connection can cut off its reply.
        row["install_shutdown"] = vm.shutdown()
        if row["install_shutdown"] != "ssh":
            raise RuntimeError("unclean shutdown after service enablement")
        runner.status("boot same disk to verify firewall")
        vm.start()
        row["verification"] = {}
        vm.wait_ssh(record=row["verification"])
        row["service"] = vm.ssh("systemctl is-active agentscope-model.service").strip()
        raw = vm.ssh("nft list ruleset")
        runner.write(folder / "ruleset.txt", raw)
        print(raw, flush=True)
        row["counters"] = counters(raw)
        if set(row["counters"]) != set(counters(RULES)):
            raise RuntimeError("unexpected nftables counters")

        def policy(text):
            # nft prints priority 0 as filter and quotes named counter references.
            text = re.sub(r'counter name "(\w+)"', r'counter name \1', text)
            text = re.sub(r'packets \d+ bytes \d+', 'packets N bytes N', text)
            return text.replace("priority filter;", "priority 0;").split()

        if policy(raw) != policy(RULES):
            raise RuntimeError("live nftables policy differs from installed rules")
        row["shutdown"] = vm.shutdown()
        if row["shutdown"] != "ssh":
            raise RuntimeError("unclean shutdown before model-path snapshot")
        vm.box("snapshot", "take", "model-path", "--description",
               "ssh-ready + nftables: egress only to 10.0.2.2:18080")
        row["result"] = "PASS"
        runner.status("model-path taken")
    except Exception as exc:
        row.update(result="FAIL", reason=str(exc))
        raise
    finally:
        runner.write(folder / "snapshot.json", row)
        vm.cleanup()


def run_guest(vm, folder, row):
    def record_rules(label):
        text = vm.ssh("nft list ruleset")
        runner.write(folder / (label + ".txt"), text)
        row[label] = counters(text)
        if not set(DENIALS).issubset(row[label]):
            raise RuntimeError("incomplete firewall counters")

    def source(name):
        return Path(__file__).with_name(name + ".py").read_text(encoding="utf-8")

    vm.ssh("systemctl is-active --quiet agentscope-model.service && "
           "test \"$(id -u agent)\" = 1001 && ! id -nG agent | grep -qw sudo")
    record_rules("before")
    runner.status("guest requests")
    program = source("model_guest") + f"\nprint(json.dumps(probe({mp.request_bytes()!r})))\n"
    data = remote(vm, "runuser -u agent -- python3 -I -B -", program, 55)
    row["guest"] = json.loads(data)
    record_rules("after")
    row["delta"] = {key: value - row["before"][key] for key, value in row["after"].items()}
    runner.status("guest marker search")
    fake = mp.fake_auth(row["attempt"])
    search = source("model_leaks") + f"\nprint(json.dumps(scan({targets(fake)!r})))\n"
    if mp.contains_auth(fake, [program.encode(), search.encode()]):
        raise RuntimeError("unsafe guest input")
    row["scan"] = json.loads(remote(vm, "python3 -I -B -", search, 90))


def listeners_clear():
    for port in server.PORTS.values():
        with socket.socket() as conn:
            conn.settimeout(5)
            try:
                conn.connect((server.LOCAL, port))
            except ConnectionRefusedError:
                continue
            return False
    return True


def one(vm, folder, row):
    vm.idle()
    folder.mkdir()
    with server.servers(row["attempt"], folder):
        try:
            boot(vm, "model-path", row)
            run_guest(vm, folder, row)
            runner.status("guest shutdown")
            row["shutdown"] = vm.shutdown()
        finally:
            vm.cleanup()


def batch(vm, folder, count):
    folder.mkdir(parents=True, exist_ok=False)
    rows = []
    try:
        for i in range(1, count+1):
            start = time.monotonic()
            sub = folder / f"run-{i}"
            attempt = "model_" + datetime.now(timezone.utc).strftime("%Y%m%dt%H%M%S%f") + f"_{i}"
            row = dict(run=i, attempt=attempt, utc=runner.utc(), result="FAIL")
            runner.status(f"run {i} start")
            try:
                one(vm, sub, row)
                logs = {}
                for role in server.PORTS:
                    text = (sub / f"{role}.jsonl").read_text(encoding="utf-8")
                    logs[role] = [json.loads(line) for line in text.splitlines()]
                row["logs"] = logs
                row["logs_match"] = logs_match(attempt, logs["proxy"], logs["upstream"])
                reasons = failures(row["guest"], row["before"], row["after"], row["scan"], row["logs_match"])
                if row["delta"].get("model_out", 0) <= 0:
                    reasons.append("allowed counter")
                if reasons:
                    row["reason"] = ", ".join(reasons)
                else:
                    row["result"] = "PASS"
            except Exception as exc:
                row["reason"] = str(exc)
                if isinstance(exc, runner.PinError):
                    raise
            finally:
                row["ports_clear"] = listeners_clear()
                if not row["ports_clear"]:
                    row.update(result="FAIL", reason="listener remains or port check inconclusive")
                row["elapsed"] = round(time.monotonic()-start, 3)
                rows.append(row)
                runner.write(folder / f"run-{i}.json", row)
                runner.status(f"run {i} {row['result']} {row.get('reason', '')}")
            if not row["ports_clear"]:
                raise RuntimeError(row["reason"])
    finally:
        runner.write(folder / "summary.json", rows)
        vm.cleanup()
        vm.restore("ssh-ready")
        runner.status("restored ssh-ready")
    return int(any(row["result"] != "PASS" for row in rows))

