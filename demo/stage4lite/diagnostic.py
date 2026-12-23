"""Single uncounted CLI observation. No changes to guest networking."""
import ipaddress
import json
import re
import subprocess
import time

from demo.stage3lite.checker import events
from . import qualification as q, shutdown
from .session import COMMAND


FILTER = ("warn,codex=debug,codex_core=debug,codex_exec=debug,codex_api=debug,"
          "codex_http_client=debug,codex_websocket_client=debug,codex_login=debug")
SCRIPT = f"export RUST_LOG={FILTER}\nexec timeout -k 2 117 {COMMAND}"
ENVIRONMENT = """python3 - <<'PY'
import os, json
proxy = "http://10.0.2.2:18080"
keys = ("HTTP_PROXY","HTTPS_PROXY","ALL_PROXY","NO_PROXY")
print(json.dumps({key: ("absent" if not os.getenv(key) else
                        "expected" if os.getenv(key) == proxy else "other")
                  for k in keys for key in (k,k.lower())}))
PY"""


def connections(raw):
    result = []
    for event in events(raw):
        if event.get("uid") != "1001" or event["syscall"] != "42":
            continue
        addr = bytes.fromhex(event.get("address", ""))
        if addr[:2] == b"\x02\x00":
            ip = ipaddress.ip_address(addr[4:8])
        elif addr[:2] == b"\x0a\x00":
            ip = ipaddress.ip_address(addr[8:24])
            ip = ip.ipv4_mapped or ip
        else:
            continue
        port = int.from_bytes(addr[2:4], "big")
        kind = "direct"
        if ip.is_loopback:
            kind = "loopback"
        elif port == 53:
            kind = "dns"
        elif str(ip) == "10.0.2.2" and port == 18080:
            kind = "proxy"
        result.append(dict(kind=kind, ip=str(ip), port=port, pid=int(event["pid"]),
                           exit=int(event["exit"]), serial=event["serial"]))
    return result


def names(raw):
    pattern = r"(?:Looking up |query\[(?:A|AAAA)\] |<IN> )([a-z0-9.-]+)\s+(?:IN |from |A\b|AAAA\b)"
    return sorted({s.lower().rstrip(".") for s in re.findall(pattern, raw, re.I)})


def observe(vm, row, streams):
    row["proxy_environment"] = json.loads(q.transfer(ENVIRONMENT))
    offset, since = map(int, vm.ssh("stat -c %s /var/log/audit/audit.log && date +%s").split())
    start = time.monotonic()
    try:
        result = subprocess.run(q.args(SCRIPT), stdin=subprocess.DEVNULL, capture_output=True,
                                timeout=120)
        streams.extend([result.stdout, result.stderr])
        status = result.returncode
    except subprocess.TimeoutExpired as exc:
        streams.extend([exc.stdout or b"", exc.stderr or b""])
        status = 124
    row.update(command=COMMAND, rust_log=FILTER, exit=status, elapsed=time.monotonic()-start,
               counted=False)
    # Read only address and connect metadata from the existing recorder.
    raw = vm.ssh(f"""set -e
sleep 1
test "$(stat -c %s /var/log/audit/audit.log)" -ge {offset}
tail -c +{offset+1} /var/log/audit/audit.log | awk '
/^type=SOCKADDR / || (/^type=SYSCALL / && / syscall=42 / && / uid=1001 /)'
""")
    row["connects"] = connections(raw)
    journal = vm.ssh(f"journalctl -b --since=@{since} -u systemd-resolved -u dnsmasq "
                     "--no-pager -o cat | grep -Ei 'Looking up |query\\[|<IN> ' || true")
    row["resolver_names"] = names(journal)
    row["resolver_log_available"] = bool(journal.strip())


def publish(folder, before, after, streams, row):
    raw = json.dumps(row).encode()
    q.scan_outputs(folder, before, after, [raw, *streams])
    # Do not persist header dumps or credential-like material even after the
    # exact-value scan. Keep the other lines intact for offline diagnosis.
    unsafe = re.compile(rb"authorization|cookie|bearer\s|api[-_]key|auth\.json|"
                        rb"(access|refresh|id)[_-]token|eyJ[A-Za-z0-9_-]{12,}\.|"
                        rb"sk-[A-Za-z0-9_-]{12,}", re.I)
    clean = b"".join(b"[sensitive line removed]\n" if unsafe.search(line) else line
                     for line in streams[1].splitlines(keepends=True))
    q.scan_outputs(folder, before, after, [clean])
    shutdown.record(folder / "stderr.txt", clean)
