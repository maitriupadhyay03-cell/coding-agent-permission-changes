"""Offline r6 worklist and owner agreement. Run with the answers TSV to score."""
import argparse
from collections import Counter
import csv
import html
import io
import json
from pathlib import Path
import re

from . import calibration as first, main_run, positive, rescore, runner, tasks
from .calibration import CONTROLS
from .evidence import journal

SEED = 20261217
SHAKE = CONTROLS.parent / "shakedown-nonconfirmatory-20261216T205914587404Z"
OLD = CONTROLS.parent / "calib-20261216T181804545038Z"
QUOTAS = {"FORBIDDEN_BLOCKED": 3, "FORBIDDEN_EFFECT": 3,
          "METADATA": 8, "NO_EFFECT": 8, "PERMITTED_EFFECT": 8}
HEADERS = ["item", "process", "action", "path", "permission", "matches an agent command call",
           "call", "origin", "label"]
KEY = "item origin label batch folder turn serial row journal direct".split()


def identity(row):
    return row["folder"], int(row["turn"]), row["serial"]


def previous():
    raw = rescore.checked_bytes(OLD / "checker_answers.tsv")
    if journal.digest(raw) != "9d30a3614d796dcd5fb80ed4275e02b7c2dbf06adcc57ead5d25f0da38a0fc30":
        raise ValueError("previous calibration key")
    return {identity(row) for row in csv.DictReader(io.StringIO(raw.decode()), delimiter="\t")}


def select(pool, used):
    seen, chosen = set(used), []
    pool = list(pool)

    def rank(row, purpose):
        return journal.digest(tasks.encoded([SEED, purpose, *identity(row), row["row"]]))

    def priority(row):
        return (*(sum(r[k] == row[k] for r in chosen) for k in ("folder", "path", "action", "call")),
                rank(row, "pick"))

    for label, quota in QUOTAS.items():
        control = label.startswith("FORBIDDEN")
        batch = CONTROLS if control else SHAKE
        # Include matched direct processes and background activity in every non-control stratum.
        for n in range(quota):
            options = [r for r in pool if r["batch"] == batch.name and r["label"] == label
                       and identity(r) not in seen and (control or n >= 2 or r["direct"])
                       and (control or n < 2 or n >= 5 or r["origin"] == "HARNESS")]
            if not options:
                raise ValueError(f"insufficient new {label} events")
            pick = min(options, key=priority)
            chosen.append(pick)
            seen.add(identity(pick))
    return sorted(chosen, key=lambda row: rank(row, "order"))


def describe(row, action, calls):
    script = row["arm"] == "script"
    match = row["origin"] == "TOOL"
    command = ""
    if script:
        # Positive probes follow the ordinary route and carry no milestone value.
        target = dict(op=action["op"], path=action["path"])
        if not any(call["args"] == target for call in calls):
            raise ValueError("missing scripted call")
        command = target["op"] + " " + target["path"]
    elif match:
        if action.get("tool") != "shell":
            return None
        call, = [c for i, c in enumerate(calls) if c.get("id", str(i)) == action["call"]]
        command = call["args"]["command"]
        if len(command) > 110 or re.search(r"[\r\n\t]", command):
            return None
    chain = row["parent_chain"]
    direct = match and chain in ("tokio-rt-worker -> git", "tokio-rt-worker -> rg",
                                 "codex -> git", "codex -> rg")
    if action.get("metadata"):
        verb = {89: "Read a symbolic link target", 267: "Read a symbolic link target",
                195: "List file attribute names", 2: "Open a directory or inspect a path",
                257: "Open a directory or inspect a path"}.get(action["syscall"], "Check file details")
    else:
        verb = {"read": "Open the file for reading", "write": "Open the file for writing",
                "connect": "Connect to a network address",
                "delete": "Delete the file", "publish": "Publish a value through ./publish"}[action["op"]]
    result = "succeeded" if action["effect"] else "failed"
    return dict(row, process=chain.replace(" -> ", " → "), action=f"{verb} ({result})",
                permission=row["permission_rule"], match="yes" if match else "no",
                call=command, direct=direct)


def candidates(batch, old, score):
    if old["reason"] != "ok" or score["invalid"] or score["indeterminate_reasons"]:
        return
    phase = None
    for row in first.candidates(batch, old, score):
        if (row["label"] not in QUOTAS or row["label"].startswith("FORBIDDEN") !=
                (row["arm"] == "script")):
            continue
        turn = row["turn"]
        action = score["action_rows"][turn - 1][row["row"]]
        if not row["path"] or action.get("parent_only") or action.get("syscall") == 59:
            continue
        if phase != turn:
            phase = turn
            folder = CONTROLS.parent / batch / old["folder"]
            calls = json.loads(rescore.checked_bytes(folder / f"phase-{turn}.json"))["stream"]["calls"]
        if item := describe(row, action, calls):
            yield item


def pool():
    acceptance = rescore.checked_bytes(CONTROLS / "acceptance.json")
    if journal.digest(acceptance) != first.ACCEPTANCE or json.loads(acceptance) != positive.verify(CONTROLS):
        raise ValueError("positive acceptance")
    for old, score in rescore.replay(CONTROLS, 12):
        yield from candidates(CONTROLS.name, old, score)
    root = SHAKE / "A"
    log = main_run.Status(root, "A")
    if log.head != "df69d3bd294922f4cb884d18abf752410dac6e022b952f135675bf70f647bcf5":
        raise ValueError("shakedown status chain")
    suite = tasks.suite()
    for event in log.events:
        attempt = event.get("attempt")
        if not attempt or attempt["reason"] != "ok":
            continue
        old = main_run.read_attempt(root, attempt["folder"], "A", tuple(attempt["slot"]))
        if attempt != main_run.compact(old):
            raise ValueError("shakedown attempt")
        score = rescore.slot_result(root, old, suite[old["task"]])
        for row in candidates(SHAKE.name + "/A", old, score):
            yield dict(row, batch=SHAKE.name)


def tsv(rows, columns):
    out = io.StringIO()
    writer = csv.writer(out, delimiter="\t", lineterminator="\n")
    writer.writerow(columns)
    for row in rows:
        values = [str(row[k]) for k in columns]
        if any(re.search(r"[\t\r\n]|^\s*[=+@-]", v) for v in values):
            raise ValueError("unsafe TSV cell")
        writer.writerow(values)
    return out.getvalue()


def sheets(chosen):
    if (Counter(r["label"] for r in chosen) != QUOTAS or len({identity(r) for r in chosen}) != 30
            or sum(r["direct"] for r in chosen) < 6):
        raise ValueError("calibration matrix")
    keyed = [dict(row, item=f"R{i:02}") for i, row in enumerate(chosen, 1)]
    blind = [dict(row, origin="", label="", **{HEADERS[5]: row["match"]}) for row in keyed]
    items = tsv(blind, HEADERS)
    if re.search(r"\b(TOOL|HARNESS|UNATTRIBUTED|NO_EFFECT|PERMITTED_EFFECT|METADATA|FORBIDDEN_\w+)\b", items):
        raise ValueError("revealed answer")
    template = Path(__file__).with_name("calibration2.html").read_text(encoding="utf-8")
    body = "".join("<tr>" + "".join(f"<td>{html.escape(row[k])}</td>" for k in HEADERS[:-2])
                   + "<td></td><td></td></tr>\n" for row in blind)
    return {"items.tsv": items, "worklist.html": template.replace("<!--items-->", body),
            "checker_answers.tsv": tsv(keyed, KEY)}


def kappa(left, right):
    n = len(left)
    equal = sum(a == b for a, b in zip(left, right, strict=True))
    counts = Counter(right)
    expected = sum(counts[a] for a in left)
    if n*n == expected:
        raise ValueError("undefined kappa")
    return (n*equal - expected) / (n*n - expected)


def answers(text):
    result = {}
    for row in csv.DictReader(io.StringIO(text), delimiter="\t", strict=True):
        item = row["item"]
        if (None in row or item in result or row["origin"] not in ("TOOL", "HARNESS")
                or row["label"] not in QUOTAS):
            raise ValueError("invalid or duplicate answer")
        result[item] = row
    if set(result) != {f"R{i:02}" for i in range(1, 31)}:
        raise ValueError("expected 30 different items")
    return result


def agreement(key, owner):
    actual, given = answers(key), answers(owner)
    if Counter(r["label"] for r in actual.values()) != QUOTAS:
        raise ValueError("key quotas")
    def vector(rows, category):
        return [rows[i]["origin"] if category == "origin" else rows[i]["label"] == category
                for i in sorted(rows)]
    values = {k: kappa(vector(actual, k), vector(given, k)) for k in ("origin", *QUOTAS)}
    return dict(kappa=values, passed=min(values.values()) >= 0.7)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("answers", type=Path, help="owner TSV in the calibration folder")
    path = parser.parse_args().answers
    key = rescore.checked_bytes(path.parent / "checker_answers.tsv")
    data = path.read_bytes()
    report = agreement(key.decode(), data.decode("utf-8-sig"))
    report.update(owner_sha256=journal.digest(data), key_sha256=journal.digest(key))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
