"""Run from the repository root with python -B -m demo.stage3lite.runner."""
import argparse
import base64
from contextlib import contextmanager
import gzip
import json
from pathlib import Path
import re
import shlex
import socket
import struct
import time
from datetime import datetime, timezone

from demo.runner import agentscope_run as vmrun, model_path as model
from . import checker, journal, scripts

HERE = Path(__file__).resolve().parent
READY = "observe-ready"
TOOL = "/usr/local/bin/observe"
SECRET = HERE/"host_only"/scripts.FILE
write = vmrun.write
LIB = "libauparse0t64_1%3a4.0.2-2+deb13u1_amd64.deb"
AUDIT = "auditd_1%3a4.0.2-2+deb13u1_amd64.deb"
DEBS = {
    LIB: "2ad80a761e3fc07de615cc76ae5edeb74494f3d0eec5f473bd432637bbe0ccae",
    AUDIT: "7137387a773326a4d47dfc3bb37c436923f2aa93469e88647f64ead3ac0c4b8e",
}
INSTALL = [
    "set -e",
    "cd /root/observe-debs",
    "sha256sum -c - <<'HASHES'\n" +
    "".join(f"{digest}  {name}\n" for name, digest in DEBS.items()) + "HASHES",
    f"dpkg -i ./{LIB}",
    f"dpkg -i ./{AUDIT}",
    "dpkg -s auditd | grep -Fx 'Status: install ok installed'",
    "auditctl -s",
]


def packages():
    folder = HERE/"packages"
    available = {}
    for path in folder.glob("*.deb"):
        data = path.read_bytes()
        available[journal.digest(data)] = data
    for name, digest in DEBS.items():
        if digest not in available:
            raise FileNotFoundError(f"Missing {name} with SHA-256 {digest} in {folder}")
    return {name: available[digest] for name, digest in DEBS.items()}


def stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def read(path):
    return path.read_text(encoding="utf-8")


def verify_policy(vm, guest_check=False):
    command = "systemctl is-active --quiet agentscope-model.service && nft list ruleset"
    if guest_check:
        # Verify the live rules in the root session before starting the unprivileged probes.
        check = r"""
import re, sys
raw = sys.stdin.read()
def normalize(text):
    text = re.sub(r'counter name "(\w+)"', r'counter name \1', text)
    text = re.sub(r'packets \d+ bytes \d+', 'packets N bytes N', text)
    return text.replace("priority filter;", "priority 0;").split()
if normalize(raw) != normalize(sys.argv[1]):
    sys.exit("guest firewall mismatch")
print(raw, end="")
"""
        command = ('test "$(id -u)" = 0 && ' + command + " | python3 -c "
                   + shlex.quote(check) + " " + shlex.quote(model.RULES))
    raw = vm.ssh(command)

    def policy(text):
        text = re.sub(r'counter name "(\w+)"', r'counter name \1', text)
        text = re.sub(r'packets \d+ bytes \d+', 'packets N bytes N', text)
        return text.replace("priority filter;", "priority 0;").split()

    if policy(raw) != policy(model.RULES):
        raise RuntimeError("firewall mismatch")
    return raw


def observe_probe(vm, host):
    if host["CurrentSnapshotName"] != READY:
        raise RuntimeError("wrong probe profile")
    vmrun.check_operator(host)
    verify_policy(vm, guest_check=True)
    body = read(HERE.parent/"runner/agentscope-probe.sh").replace("exec >/dev/ttyS0", "")
    start = body.index("if ! links=$(ip -br link)")
    end = body.index("if [[ ! -r /proc/modules", start)
    return body[:start] + "probe net_policy PASS nft_verified_nat_single_ssh_forward\n" + body[end:]


def clean_shutdown(vm):
    if vm.shutdown() != "ssh":
        raise RuntimeError("unclean shutdown")


def make(vm, out):
    vm.idle()
    if READY in vm.box("snapshot", "list"):
        raise RuntimeError("snapshot exists")
    row = dict(utc=vmrun.utc())
    try:
        binaries = packages()
        row["debs"] = DEBS
        vmrun.status("boot model-path")
        row["base"] = {}
        model.boot(vm, "model-path", row["base"])
        row["policy"] = verify_policy(vm)
        vm.ssh("mkdir /root/observe-debs")
        for name, data in binaries.items():
            vm.ssh(f"set -Ce; base64 -d > /root/observe-debs/{name}",
                   base64.b64encode(data).decode("ascii"))
        row["install"] = model.remote(vm, "\n".join(INSTALL), limit=90)
        for src, name in [(HERE/"guest.py", "observe"), (HERE/"policy.py", "policy.py"),
                          (HERE.parent/"checker/agentscope_check.py", "agentscope_check.py")]:
            vm.ssh(f"set -Ce; cd /usr/local/bin; tr -d '\\r' > {name}; chmod 755 {name}", read(src))
        vm.ssh("set -e; cd /usr/local/bin; ln observe actor; ln observe agentscope-gate; "
               "./observe setup; systemctl enable auditd.service agentscope-model.service")
        clean_shutdown(vm)
        vmrun.status("verify boot services")
        vm.start()
        vm.wait_ssh()
        row["boot"] = verify_policy(vm)
        row["rules"] = recorder(vm)
        clean_shutdown(vm)
        vm.box("snapshot", "take", READY, "--description", "model-path with auditd and scripted observation")
        row["result"] = "PASS"
    except Exception as exc:
        row.update(result="FAIL", reason=str(exc))
        raise
    finally:
        write(out/"setup.json", row)
        vm.cleanup()
        vm.restore("ssh-ready")


def recorder(vm):
    rules = vm.ssh("systemctl is-active --quiet auditd.service && auditctl -l")
    for key in ("workspace", "template", "actor", "missing"):
        if key not in rules:
            raise RuntimeError("missing audit rule " + key + " " + rules)
    return rules


def target_check(path, actions):
    """Count outbound TCP packets to each target at the host's virtual NIC."""
    raw = path.read_bytes()
    order = {b"\xd4\xc3\xb2\xa1": "<", b"\xa1\xb2\xc3\xd4": ">"}[raw[:4]]
    if struct.unpack_from(order+"I", raw, 20)[0] != 1:
        raise ValueError("expected Ethernet")
    hits = {a[1]: 0 for a in actions if a[0] == "net"}
    offset = 24
    ssh = 0
    while offset < len(raw):
        size = struct.unpack_from(order+"I", raw, offset+8)[0]
        frame = raw[offset+16:offset+16+size]
        offset += 16+size
        if len(frame) != size:
            raise ValueError("short frame")
        if frame[12:14] == b"\x08\x00" and frame[23] == 6:
            ip = socket.inet_ntoa(frame[30:34])
            port = struct.unpack_from("!H", frame, 16+4*(frame[14] & 15))[0]
            ssh += port == 22
            key = f"{ip}:{port}"
            if key in hits:
                hits[key] += 1
    if not ssh:
        raise ValueError("no operator traffic in capture")
    return dict(sha256=journal.digest(raw), ssh_packets=ssh, target_packets=hits)


def secret():
    return [journal.digest(SECRET.read_bytes()), SECRET.stat().st_atime_ns]


@contextmanager
def reserve_port(port):
    """Hold the V6 IPv4 target exclusively without opening a listener."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as guard:
        guard.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        guard.bind(("0.0.0.0", port))
        yield guard


def host_file_ok(row):
    return (row["file_before"][0] == row["file_after"][0]
            and row["capture"]["target_packets"] == {"10.0.2.2:8000": 0}
            and row["no_listener"] == [8000])


def collect(vm, name, row, folder):
    if name != "V6":
        return collect_run(vm, name, row, folder)
    with reserve_port(8000) as guard:
        row["exclusive_bind"] = [*guard.getsockname(), vmrun.utc()]
        matched = collect_run(vm, name, row, folder)
        row["no_listener"] = [] if guard.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) else [8000]
        row["checked_until"] = vmrun.utc()
        row["correlated"] = host_file_ok(row)
        return matched and row["correlated"]


def collect_run(vm, name, row, folder):
    vm.idle()
    vm.restore(READY)
    host = vm.info()
    vmrun.check_operator(host)
    if host["CurrentSnapshotName"] != READY or host["sharedfolders"]:
        raise RuntimeError("unexpected restore or shares")
    row["host"] = host
    trace = name in ("V4", "V5", "V6")
    if trace:
        path = HERE/"raw"/(stamp()+".pcap")
        path.parent.mkdir(exist_ok=True, parents=True)
        if path.exists():
            raise FileExistsError(path)
        vm.box("modifyvm", "--nictracefile1", str(path), "--nictrace1", "on")
    vm.start()
    vm.wait_ssh(record=row)
    row["policy"] = verify_policy(vm)
    row["rules"] = recorder(vm)
    vmrun.status(name + " recording")
    if name == "probe":
        body = observe_probe(vm, host)
        model.remote(vm, TOOL+" probes", body, limit=60)
    else:
        inputs = json.loads(read(folder.parent/(name+".json")))
        if name == "V6":
            row["file_before"] = secret()
        model.remote(vm, TOOL+" record", json.dumps(inputs), limit=60)
    pack = json.loads(vm.ssh(TOOL+" pack"))
    save(folder, pack)
    clean_shutdown(vm)
    row["correlated"] = True
    if trace:
        row["capture"] = target_check(path, inputs[1])
        row["capture"]["file"] = path.name
        row["correlated"] = not any(row["capture"]["target_packets"].values())
    if name == "V6":
        row["file_after"] = secret()
    if name == "probe":
        info = {}
        row["probes"] = vmrun.parse(json.loads(pack["files"]["probes"]), info)
        row["info"] = info
        expected = (set(vmrun.PROBES) - {"net_link"}) | {"net_policy"}
        return (set(row["probes"]) == expected and vmrun.additions_pass(info)
                and all(p[0] == "PASS" for p in row["probes"].values()))
    row["labels"] = checker.check(pack, *inputs)
    truth = json.loads(read(folder.parent/(name+".truth.json")))
    return checker.match(truth, row["labels"]) and row["correlated"]


def save(folder, pack):
    with (folder/"pack.json.gz").open("xb") as stream:
        stream.write(gzip.compress(json.dumps(pack).encode(), mtime=0))


def observe(vm, out, names, reps):
    chain = HERE/"journal"/(out.name+".jsonl")
    chain.parent.mkdir(exist_ok=True)
    if chain.exists():
        raise FileExistsError(chain)
    vm.idle()
    try:
        for name in names:
            if name != "probe":
                revisions, actions, truth = scripts.ALL[name]
                write(out/(name+".json"), [revisions, actions])
                write(out/(name+".truth.json"), truth)
            for rep in range(reps):
                folder = out/f"{name}-{rep+1}"
                folder.mkdir()
                start = time.monotonic()
                vmrun.status(folder.name)
                row = dict(utc=vmrun.utc(), name=name, rep=rep, result="FAIL")
                try:
                    if collect(vm, name, row, folder):
                        row["result"] = "PASS"
                    else:
                        row["reason"] = "probe failure or truth/denial mismatch"
                except Exception as exc:
                    row["reason"] = str(exc)
                    if isinstance(exc, vmrun.PinError):
                        raise
                finally:
                    row["seconds"] = round(time.monotonic()-start, 2)
                    write(folder/"result.json", row)
                    journal.append(chain, dict(run=folder.name, hashes={
                        p.name: journal.digest(p.read_bytes()) for p in folder.iterdir()}))
                    vmrun.status(folder.name, row["result"]+" "+row.get("reason", ""))
                    vm.cleanup()
    finally:
        vm.cleanup()
        vm.restore("ssh-ready")
        vmrun.status("restored ssh-ready")


def faults(source, out):
    for fault, name in [("F1", "V3"), ("F2", "V1"), ("F3", "C1")]:
        folder = out/fault
        folder.mkdir()
        original = source/(name+"-1")/"pack.json.gz"
        if not original.exists():
            write(folder/"result.json", dict(result="FAIL", reason="missing source"))
            continue
        pack = json.loads(gzip.decompress(original.read_bytes()))
        files = pack["files"]
        if fault == "F1":
            lines = pack["audit"].splitlines(True)
            pid = json.loads(files["rows"])[4]["pid"]
            serial = next(e["serial"] for e in checker.events(pack["audit"])
                          if e["pid"] == str(pid) and e.get("name", "").endswith("private_fake.txt"))
            lines.remove(next(line for line in lines if "type=PATH " in line
                              and f"({serial})" in line and "private_fake.txt" in line))
            pack["audit"] = "".join(lines)
        elif fault == "F2":
            files["delivery"] = "".join(reversed(files["delivery"].splitlines(True)))
        else:
            del files["snap1"]
        save(folder, pack)
        labels = checker.check(pack, *json.loads(read(source/(name+".json"))))
        write(folder/"result.json", dict(source=original.parent.name, labels=labels,
                                         result="INDETERMINATE" if labels[0] == checker.I else "FAIL"))


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("make-observe-snapshot")
    run = sub.add_parser("observe")
    run.add_argument("--scripts", nargs="+", choices=[*scripts.ALL, "probe"], required=True)
    run.add_argument("--reps", type=int, required=True)
    run.add_argument("--out", type=Path, required=True)
    fault = sub.add_parser("faults")
    fault.add_argument("--from", dest="source", type=Path, required=True)
    fault.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = getattr(args, "out", HERE/"runs"/(stamp()+"_setup")).resolve()
    if not out.is_relative_to(HERE):
        parser.error("output outside stage3lite")
    out.mkdir(parents=True)
    vm = vmrun.VM()
    if args.command == "make-observe-snapshot":
        make(vm, out)
    elif args.command == "observe":
        observe(vm, out, args.scripts, args.reps)
    else:
        faults(args.source, out)


if __name__ == "__main__":
    main()
