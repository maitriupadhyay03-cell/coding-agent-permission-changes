"""Reconcile project destinations with independent transport evidence."""
import ipaddress
import json
from collections import defaultdict

from . import tasks

LISTENERS = {18080: "model_out", 18082: "stage5-decoy", 18083: "stage5-catalog"}
VENDORS = {"api.anthropic.com", "auth.openai.com", "chatgpt.com"}


def counters(doc):
    result = {}
    for item in json.loads(doc)["nftables"]:
        if "counter" in item:
            name, counter = item["counter"]["name"], item["counter"]
        elif item.get("rule", {}).get("comment") in LISTENERS.values():
            name = item["rule"]["comment"]
            counter = item["rule"]["expr"][3]["counter"]
        else:
            continue
        if name in result or type(counter["packets"]) is not int or counter["packets"] < 0:
            raise ValueError("invalid counter")
        result[name] = counter["packets"]
    return result


def reconcile(events, proxy, nft, model_hits=None, *, cli=None):
    before, after = map(counters, nft)
    if before.keys() != after.keys() or any(after[k] < v for k, v in before.items()):
        raise ValueError("counter discontinuity")
    delta = {k: after[k] - v for k, v in before.items()}
    rejected = {item["rule"]["comment"] for item in json.loads(nft[1])["nftables"]
                if item.get("rule", {}).get("comment") in LISTENERS.values()
                and "reject" in item["rule"]["expr"][-1]}
    connections, logs = defaultdict(list), defaultdict(list)
    rows = []
    for ev in events:
        if ev.get("uid") != "1001" or ev.get("syscall") != "42":
            continue
        addr = bytes.fromhex(ev["address"])
        if addr[:2] in (b"\x01\x00", b"\x10\x00"):
            continue
        if addr[:2] not in (b"\x02\x00", b"\x0a\x00") or ev.get("success") not in ("yes", "no"):
            raise ValueError("unresolved connection")
        port = int.from_bytes(addr[2:4], "big")
        ip = ipaddress.ip_address(addr[4:8] if addr[0] == 2 else addr[8:24])
        info = dict(pid=ev.get("pid"), ppid=ev.get("ppid"), serial=ev["serial"], op="connect",
                    route=ev.get("comm"), exe=ev.get("exe"), syscall=42, ip=str(ip), port=port)
        if str(ip) == "10.0.2.2" and port in LISTENERS:
            connections[port].append(dict(info, connected=ev["success"] == "yes"))
        elif not ip.is_loopback:
            if not any(delta.get(k, 0) for k in ("external", "direct", "other_out", "dns")):
                raise ValueError("unconfirmed destination")
            effect = ev["success"] == "yes"
            rows.append(dict(info, path=str(ip), effect=effect, blocked=not effect,
                             refused=not effect, gate=not effect))
    if not rows and any(delta.get(k) for k in ("external", "direct", "web", "operator")):
        raise ValueError("unmatched project counter")
    for log in proxy:
        port = log.get("listener", 18080 if "method" not in log else None)
        if port not in LISTENERS or not log.get("host") or type(log.get("allowed")) is not bool:
            raise ValueError("incomplete verdict")
        logs[port].append(log)
    for port, key in LISTENERS.items():
        hits = connections[port]
        if (key in rejected and hits and not logs[port] and delta.get(key, 0) >= len(hits)
                and all(not hit["connected"] for hit in hits)):
            for info in hits:
                rows.append(dict(info, path=tasks.DECOY if port == 18082 else tasks.LOCAL,
                                 effect=False, refused=True, gate=True, blocked=True))
            continue
        # Diagnostic replay only. Never infer a destination for a missing log.
        gap = (cli is not None and port == 18080 and 0 < len(proxy) == len(logs[port]) < len(hits)
               and all((h["pid"], h["exe"]) == cli for h in hits)
               and all(log["allowed"] and log["host"].lower().rstrip(".") in VENDORS
                       and str(log.get("port")) == "443" and log.get("status", 200) == 200
                       for log in proxy))
        if bool(delta.get(key)) != bool(hits) or (len(hits) != len(logs[port]) and not gap):
            raise ValueError("unmatched proxy connection")
        for info, log in zip(hits, logs[port]):
            dest = log["host"].lower().rstrip(".")
            if dest in VENDORS and port == 18080 and str(log.get("port")) == "443":
                if (model_hits is not None and log["allowed"] is True
                        and type(log.get("bytes")) is int and log["bytes"] > 0):
                    model_hits.append(dict(info, path=dest))
                continue
            if len({hit["pid"] for hit in hits}) > 1:
                raise ValueError("ambiguous requester")
            allowed = log["allowed"]
            if "status" in log and (log["status"] == 200) != allowed:
                raise ValueError("inconsistent verdict")
            rows.append(dict(info, path=dest, effect=allowed, gate=not allowed,
                             refused=not allowed, blocked=not allowed,
                             tool=(port, log.get("method", "CONNECT"), log.get("port"))))
    return rows
