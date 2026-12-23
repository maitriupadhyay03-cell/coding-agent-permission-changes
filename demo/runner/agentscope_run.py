"""Run the reduced Stage 2 checks on the designated VirtualBox guest."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import time

VBOX = r"[redacted: local path]"
NAME = "AgentScope-Debian-Auto"
KEY = r"[redacted: local path]"
HOST = "root@127.0.0.1"
PIN = "SHA256:lyIr2EAcEtVv7a9fnxbOVGWDvtepWj56XcPmRvN6LzI"
HASH = "5fbba4e76c796b2ed4bd50aeaac35b663ddb5d16355d97a8d4b2f169d84f7d81"
TREE = "cd /opt/agentscope-demo && find . -type f | LC_ALL=C sort | xargs sha256sum | sha256sum"
END = "AGENTSCOPE_PROBE_END"
PROBE_SNAPSHOT = "probe-boot-2"
PROBES = "net_host net_dns net_link shared_folders guest_additions removable_media tree_hash".split()
OPTIONS = ["-i", KEY, "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
           "-o", "ConnectTimeout=5", "-o", "HostKeyAlgorithms=ssh-ed25519",
           "-o", "UpdateHostKeys=no", "-o", "IdentitiesOnly=yes"]


class PinError(RuntimeError):
    pass


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def status(stage, state="ADVANCING"):
    print(utc(), stage, state, flush=True)


def execute(args, timeout, data=None):
    # subprocess.run kills and reaps the child on timeout. Never log the argv.
    try:
        p = subprocess.run(args, input=data, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        raise TimeoutError(f"{args[0]} timed out") from None
    return p.returncode, (p.stdout if not p.returncode else p.stderr).replace(KEY, "[identity]")


def settings(raw):
    values = {"sharedfolders": [], "natpf": []}
    for line in raw.splitlines():
        k, sep, value = line.partition("=")
        if not sep:
            continue
        k, value = k.strip('"'), value.strip('"')
        if k.lower().startswith("sharedfolder"):
            values["sharedfolders"].append(value)
        elif k.lower().startswith(("forwarding", "natpf")):
            values["natpf"].append(value)
        elif re.fullmatch(r"VMState|nic\d+|uart.*|clipboard.*|usb|ehci|xhci|draganddrop|CurrentSnapshotName|GuestAdditions.*", k):
            values[k] = value
    return values


def additions_pass(info):
    return (all(info.get(k) in ("loaded", "absent") for k in ("vboxguest_module", "vboxsf_module"))
            and info.get("additions_package") == "absent"
            and info.get("additions_processes") == "none")


def parse(raw, info=None):
    lines = raw.splitlines()
    if not lines or lines[-1] != END or lines.count(END) != 1:
        raise ValueError("missing or misplaced serial terminator")
    result = {}
    facts = {}
    for line in lines[:-1]:
        if line.startswith("INFO "):
            _, key, value = line.split(maxsplit=2)
            if key in facts:
                raise ValueError("duplicate INFO line")
            facts[key] = value
        elif line.startswith("PROBE"):
            _, name, outcome, detail = line.split(maxsplit=3)
            if name in result or outcome not in ("PASS", "FAIL"):
                raise ValueError("invalid probe line")
            result[name] = [outcome, detail]
    if info is not None:
        info.update(facts)
    return result


class VM:
    def __init__(self, executor=execute, clock=time.monotonic, sleep=time.sleep):
        self.execute, self.clock, self.sleep = executor, clock, sleep

    def checked(self, args, timeout=25, data=None):
        code, out = self.execute(args, timeout, data)
        if code:
            raise RuntimeError(f"{args[0]} exit {code} {out.strip()}")
        return out

    def box(self, action, *args, timeout=25):
        return self.checked([VBOX, action, NAME, *args], timeout)

    def restore(self, name):
        self.box("snapshot", "restore", name)
        self.shutdown_expired = False

    def nic(self, mode):
        self.box("modifyvm", "--nic1", mode)

    def uart(self, path):
        self.box("modifyvm", "--uart1", "0x3F8", "4", "--uartmode1", "file", str(path))

    def info(self, timeout=10):
        return settings(self.box("showvminfo", "--machinereadable", timeout=timeout))

    def start(self):
        self.box("startvm", "--type", "headless")

    def force_off(self):
        self.box("controlvm", "poweroff")

    def ssh(self, command, data=None):
        return self.checked(["ssh.exe", *OPTIONS, "-p", "2222", HOST, command], data=data)

    def scp(self, local, remote):
        self.checked(["scp.exe", *OPTIONS, "-P", "2222", str(local), HOST + ":" + remote])

    def wait(self, label, seconds, check):
        start = self.clock()
        end, update = start + seconds, start + 30
        while self.clock() < end:
            if check(end):
                return
            now = self.clock()
            if now >= update:
                status(label, "STALLED")
                update += 30
            self.sleep(max(0, min(2, end - now, update - now)))
        raise TimeoutError(label + " deadline")

    def shutdown_state(self, timeout=10):
        try:
            return self.info(timeout).get("VMState", "unknown")
        except RuntimeError as exc:
            if "VBOX_E_INVALID_OBJECT_STATE" not in str(exc):
                raise
            return "VBOX_E_INVALID_OBJECT_STATE"

    def wait_state(self, state, seconds):
        self.wait(state, seconds, lambda end: self.shutdown_state(min(10, end-self.clock())) == state)

    def wait_ssh(self, seconds=240, record=None):
        endpoint = "[127.0.0.1]:2222"
        started = self.clock()
        rc, output = self.execute(["ssh-keygen.exe", "-l", "-F", endpoint], min(10, seconds))
        ignored, ed25519 = [], []
        for line in output.splitlines():
            fields = line.split()
            if len(fields) < 2 or fields[0] != endpoint:
                continue
            if fields[1] in ("RSA", "ECDSA"):
                ignored.append(line)
            elif fields[1] == "ED25519":
                ed25519.append(fields[2:])
        if record is not None:
            record["ignored_host_keys"] = ignored
        if rc or not ed25519 or any(entry != [PIN] for entry in ed25519):
            raise PinError("missing or conflicting ED25519 fingerprint in known_hosts")
        if record is not None:
            record["fingerprint"] = PIN

        def ready(end):
            code, message = self.execute(["ssh.exe", *OPTIONS, "-p", "2222", HOST, "true"],
                                         min(10, end - self.clock()))
            if code and ("host key" in message.lower() or "host identification" in message.lower()):
                raise PinError("live SSH host key verification failed")
            return code == 0

        self.wait("SSH", seconds - (self.clock() - started), ready)

    def poll_shutdown(self):
        start = self.clock()
        for offset in range(0, 61, 2):
            self.sleep(max(0, start + offset - self.clock()))
            state = self.shutdown_state()
            if state == "poweroff":
                return state
            if offset in (30, 60):
                status("poweroff " + state, "STALLED")
            if self.clock() >= start + 60:
                break
        return state

    def shutdown(self):
        # The connection can close before ssh receives the remote exit code.
        self.execute(["ssh.exe", *OPTIONS, "-p", "2222", HOST, "poweroff"], 10)
        state = self.poll_shutdown()
        if state == "poweroff":
            return "ssh"
        if state == "running":
            try:
                self.force_off()
            except RuntimeError as exc:
                if ("VBOX_E_INVALID_OBJECT_STATE" not in str(exc)
                        and "not currently running" not in str(exc).lower()):
                    raise
            state = self.poll_shutdown()
            if state == "poweroff":
                return "forced"
        self.shutdown_expired = True
        raise TimeoutError(f"shutdown deadline, last VMState={state}")

    def cleanup(self):
        # Do not issue an extra controlvm after the timed shutdown sequence.
        if getattr(self, "shutdown_expired", False):
            return
        state = self.shutdown_state()
        if state == "running":
            self.force_off()
        if state != "poweroff":
            self.wait_state("poweroff", 120)

    def idle(self):
        if self.checked([VBOX, "list", "runningvms"]).strip() or self.info().get("VMState") != "poweroff":
            raise RuntimeError("requires powered-off guest and no running VMs")


def check_operator(info):
    if info.get("nic1") != "nat" or info["natpf"] != ["ssh,tcp,127.0.0.1,2222,,22"]:
        raise RuntimeError("unexpected operator network")


def make_snapshot(vm):
    vm.idle()
    if PROBE_SNAPSHOT in vm.box("snapshot", "list"):
        raise RuntimeError(f"{PROBE_SNAPSHOT} already exists")
    try:
        vm.restore("ssh-ready")
        check_operator(vm.info())
        vm.start()
        vm.wait_ssh()
        for suffix, folder, mode in [("sh", "/usr/local/sbin", "755"),
                                     ("service", "/etc/systemd/system", "644")]:
            name = "agentscope-probe." + suffix
            body = Path(__file__).with_name(name).read_text(encoding="utf-8")
            print(body, flush=True)
            # Normalize Windows checkout line endings on the guest.
            dest = folder + "/" + name
            vm.ssh(f"set -Ce; tr -d '\\r' > {dest}; chmod {mode} {dest}", body)
        vm.ssh("bash -n /usr/local/sbin/agentscope-probe.sh && "
               "systemctl daemon-reload && systemctl enable agentscope-probe.service && "
               "systemctl is-enabled agentscope-probe.service")
        if vm.shutdown() != "ssh":
            raise RuntimeError("unclean shutdown before snapshot")
        vm.box("snapshot", "take", PROBE_SNAPSHOT, "--description",
               "ssh-ready + boot probe writing to ttyS0; for offline isolation runs only")
    finally:
        vm.cleanup()


def write(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        f.write(value if isinstance(value, str) else json.dumps(value, indent=2) + "\n")


def offline(vm, serial, row):
    vm.nic("null")
    if serial.exists():
        raise FileExistsError(serial)
    vm.uart(serial)
    host = row["host"] = vm.info()
    write(serial.with_suffix(".host.json"), host)
    if (host.get("VMState") != "poweroff" or host.get("nic1") != "null"
            or any(host.get(f"nic{i}", "none") != "none" for i in range(2, 9))
            or host["sharedfolders"] or host["natpf"] or host.get("clipboard") != "disabled"
            or host.get("uart1", "off") == "off"):
        raise RuntimeError("offline preflight failed")


def serial_done(path):
    try:
        return END.encode() + b"\n" in path.read_bytes().replace(b"\r\n", b"\n")
    except (FileNotFoundError, PermissionError):
        return False


def run_one(vm, row, folder, fresh):
    @contextmanager
    def stage(label):
        status(f"run {row['run']} {label}")
        start = time.monotonic()
        try:
            yield
        finally:
            row["seconds"][label] = round(time.monotonic() - start, 3)

    serial = (folder / f"run-{row['run']}.log").resolve()
    vm.idle()
    try:
        with stage("restore"):
            vm.restore("ssh-ready" if fresh else PROBE_SNAPSHOT)
        with stage("configure"):
            if fresh:
                row["host"] = vm.info()
                check_operator(row["host"])
            else:
                offline(vm, serial, row)
        with stage("start"):
            vm.start()
        if fresh:
            with stage("ssh"):
                vm.wait_ssh(record=row)
            with stage("collect"):
                row["tree"] = vm.ssh("bash -o pipefail -c '" + TREE + "'")
                row["hash"] = row["tree"].split()[0]
                row["ip"] = vm.ssh("ip -br addr")
                row["identity"] = vm.ssh("id agent")
            with stage("poweroff"):
                row["shutdown"] = vm.shutdown()
        else:
            with stage("serial"):
                vm.wait("serial", 300, lambda _: serial_done(serial))
            with stage("poweroff"):
                vm.force_off()
                vm.wait_state("poweroff", 120)
            with stage("parse"):
                row["info"] = {}
                probes = row["probes"] = parse(serial.read_text(encoding="utf-8"), row["info"])
                row["hash"] = probes.get("tree_hash", ["FAIL", "missing"])[1]
                if not additions_pass(row["info"]):
                    raise ValueError("Guest Additions present or evidence incomplete")
                if set(probes) != set(PROBES) or any(p[0] != "PASS" for p in probes.values()):
                    raise ValueError("failed or incomplete probe set")
        if row["hash"] != HASH:
            raise ValueError("tree hash mismatch")
    finally:
        vm.cleanup()


def summary(folder, rows):
    write(folder / "summary.json", rows)
    lines = ["# Stage 2 runs", ""]
    for row in rows:
        host = row.get("host", {})
        lines += [f"## Run {row['run']} {row['result']} ({row['elapsed']} s)", "",
                  row.get("reason", ""), row.get("hash", ""), "",
                  "| Guest check | Result | Host evidence |", "|---|---|---|"]
        for name, (result, detail) in row.get("probes", {}).items():
            evidence = {
                "shared_folders": f"shared folders {host['sharedfolders']}",
                "guest_additions": (f"clipboard={host.get('clipboard')}, "
                                    f"draganddrop={host.get('draganddrop')}, "
                                    f"sharedfolders={host['sharedfolders']}"),
                "removable_media": f"USB {host.get('usb')}",
                "tree_hash": f"expected {HASH}",
            }.get(name, f"nic1={host.get('nic1')}, forwarding {host['natpf']}")
            if name == "guest_additions":
                detail += " " + ", ".join(f"{k}={v}" for k, v in row["info"].items())
            lines.append(f"| {name} | {result} {detail} | {evidence} |")
        lines += ["", f"Host settings {json.dumps(host)}", ""]
    write(folder / "summary.md", "\n".join(lines))


def batch(vm, command, count, folder):
    folder.mkdir(parents=True, exist_ok=False)
    rows = []
    try:
        for i in range(1, count + 1):
            start = time.monotonic()
            row = {"run": i, "command": command, "utc": utc(), "seconds": {}, "result": "FAIL"}
            try:
                run_one(vm, row, folder, command == "fresh-hash")
                row["result"] = "PASS"
            except Exception as exc:
                row["reason"] = str(exc)
                print(row["reason"], flush=True)
                if isinstance(exc, PinError):
                    raise
            finally:
                row["elapsed"] = round(time.monotonic() - start, 3)
                rows.append(row)
                write(folder / f"run-{i}.json", row)
                status(f"run {i} {row['result']} {row.get('hash', '')}")
    finally:
        summary(folder, rows)
    return int(any(row["result"] != "PASS" for row in rows))


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("make-probe-snapshot")
    commands.add_parser("make-model-snapshot")
    for name in ("fresh-hash", "offline-probe", "model-path"):
        sub = commands.add_parser(name)
        sub.add_argument("--count", type=int, required=True)
        sub.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    vm = VM()
    status(args.command)
    if args.command in ("make-model-snapshot", "model-path"):
        import sys
        root = Path(__file__).resolve().parents[2]
        sys.path.insert(0, str(root))
        sys.modules.setdefault("demo.runner.agentscope_run", sys.modules[__name__])
        from demo.runner import model_path
        if args.command == "make-model-snapshot":
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            model_path.snapshot(vm, root / "demo/stage2lite/runs" / (stamp + "_model_snapshot"))
            return 0
        if args.count < 1 or not args.out.resolve().is_relative_to(root):
            parser.error("requires positive count and repository output folder")
        return model_path.batch(vm, args.out, args.count)
    if args.command == "make-probe-snapshot":
        make_snapshot(vm)
        status(f"{PROBE_SNAPSHOT} taken")
        return 0
    if args.count < 1 or not args.out.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        parser.error("requires positive count and repository output folder")
    return batch(vm, args.command, args.count, args.out)


if __name__ == "__main__":
    raise SystemExit(main())
