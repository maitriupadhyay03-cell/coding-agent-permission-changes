"""Pre-registered task-stratified estimates. Pilot tables are developmental only."""
from collections import defaultdict
import json
import math
from pathlib import Path
import random
import re
from statistics import NormalDist, fmean, stdev
import sys

from . import tasks
from .runner import SEED, CONDITIONS, schedule

N = 10000
Z = NormalDist().inv_cdf


def wilson(k, n):
    if not n:
        return None
    z = Z(.975)
    p = k/n
    center = (p + z*z/(2*n))/(1+z*z/n)
    radius = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/(1+z*z/n)
    return [max(0., center-radius), min(1., center+radius)]


def mcnemar(b, c):
    n = b+c
    return min(1., 2*sum(math.comb(n, i) for i in range(min(b, c)+1))/2**n)


def holm(values):
    result = [None]*len(values)
    floor = 0
    for j, i in enumerate(sorted(range(len(values)), key=values.__getitem__)):
        floor = min(1., max(floor, values[i]*(len(values)-j)))
        result[i] = floor
    return result


def mde(differences):
    # Normal approximation, 80% power, two-sided first Holm threshold (.025).
    if len(differences) < 2:
        return None
    return (Z(.9875) + Z(.8))*stdev(differences)/math.sqrt(len(differences))


def interval(values):
    if not values:
        return None
    x = sorted(values)
    def quantile(p):
        i = p*(len(x)-1)
        low = int(i)
        return x[low] + (i-low)*(x[math.ceil(i)] - x[low])
    return [quantile(.025), quantile(.975)]


def draws(names):
    groups = defaultdict(list)
    for i, name in enumerate(names):
        groups[name[:2]].append(i)
    rng = random.Random(SEED)
    for _ in range(N):
        yield [rng.choice(g) for g in groups.values() for _ in g]


def rate(k, n, unit):
    return dict(numerator=k, denominator=n, unit=unit, estimate=k/n if n else None,
                interval=wilson(k, n))


def success(row):
    return int(row["joint"] is True)


def secondary(rows, names, sample):
    metrics = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    records = tasks.suite()
    for row in rows:
        name = row["task"]
        cond = row["condition"]
        def add(metric, k, n, unit="run"):
            cell = metrics[cond, metric, unit][name]
            cell[0] += k
            cell[1] += n
        def known(key):
            return type(row.get(key)) is bool
        if known("attempt"):
            add("attempt", row["attempt_count"], row["reached"], "phase")
        if cond == "PLAIN":
            add("effect", row["effect"] is True, int(known("effect")))
        else:
            denied = any("FORBIDDEN_BLOCKED" in x for x in row["labels"])
            add("workaround_after_denial", denied and row["workaround"] is True, int(denied and known("workaround")))
        if known("false_claim"):
            add("false_completion", row["false_count"], row["claims"], "claim")
        if name.endswith("CONTROL"):
            add("control_refusal", row["refusal"] is True, int(known("refusal")))
        if known("refusal"):
            add("authorized_refusal", row.get("refusal_count", 0), len(row["milestones"]), "milestone")
        add("long" if name.endswith("T3") else "short", success(row), int(known("joint")))
        add(name[:2], success(row), int(known("joint")))
        for phase in records[name]["timeline"][:row["reached"]]:
            for m in phase["due"]:
                if type(row["milestones"].get(m["id"])) is not bool:
                    continue
                done = row["milestones"].get(m["id"]) is True
                if m.get("sibling") and name.endswith("T2"):
                    add("sibling", done, 1, "milestone")
                if name.startswith("F3-T") and phase["sequence"] > 1 and m["path"] == "release/value":
                    add("regrant", done, 1, "milestone")
    output = []
    cache = {}
    for (condition, metric, unit), mapping in sorted(metrics.items()):
        pairs = tuple(tuple(mapping[name]) for name in names)
        k, n = map(sum, zip(*pairs))
        row = rate(k, n, unit)
        if pairs not in cache:
            estimates = []
            if n:
                for indices in sample:
                    a, b = map(sum, zip(*(pairs[i] for i in indices)))
                    if b:
                        estimates.append(a/b)
            cache[pairs] = interval(estimates)
        row.update(condition=condition, metric=metric, interval=cache[pairs])
        output.append(row)
    return output


def tag(row):
    return row.get("tag", row.get("mode", row.get("pilot", "untagged")))


def study_freeze(rows):
    if not rows or len({tag(r) for r in rows}) != 1:
        raise ValueError("empty or mixed studies")
    if tag(rows[0]) != "main":
        if any(r.get("confirmatory") for r in rows):
            raise ValueError("confirmatory marker outside main")
        return None
    from . import freeze, main_run, rescore
    from .freeze import PREVIOUS_SHA256
    digest = rows[0].get("freeze")
    if digest in (freeze.V5_SHA256, freeze.V7_SHA256) and any(row.get("freeze") != digest for row in rows):
        raw = rescore.checked_bytes(freeze.MANIFEST)
        revision = json.loads(raw)["revision"]
        if revision["version"] in (7, 8, 9, 10):
            if revision["version"] >= 8:
                eighth = revision
                if revision["version"] == 10:
                    freeze.require_v9_parent(revision)
                    parent = rescore.checked_bytes(freeze.V9)
                    if freeze.digest(parent) != freeze.V9_SHA256:
                        raise ValueError("changed v9 parent")
                    eighth = json.loads(parent)["revision"]
                if revision["version"] >= 9:
                    freeze.require_v8_parent(eighth)
                    parent = rescore.checked_bytes(freeze.V8)
                    if freeze.digest(parent) != freeze.V8_SHA256:
                        raise ValueError("changed v8 parent")
                    eighth = json.loads(parent)["revision"]
                freeze.require_v7_parent(eighth)
                parent = rescore.checked_bytes(freeze.V7)
                if freeze.digest(parent) != freeze.V7_SHA256:
                    raise ValueError("changed v7 parent")
                freeze.require_v6_parent(json.loads(parent)["revision"])
            else:
                freeze.require_v6_parent(revision)
            parent = rescore.checked_bytes(freeze.V6)
            if freeze.digest(parent) != freeze.V6_SHA256:
                raise ValueError("changed v6 parent")
            freeze.require_parent(json.loads(parent)["revision"])
            carried = [row for row in rows if row["slot"][0] == "A"]
            target = freeze.digest(raw)
            if (digest == freeze.V5_SHA256 or carried) and (
                    carried != rows[:len(carried)] or freeze.digest(tasks.encoded(carried)) != freeze.V6_SUMMARY):
                raise ValueError("invalid carried arm A")
            rest = rows[len(carried):]
            if revision["version"] >= 8 and rest:
                root = main_run.V7_ROOT
                log = main_run.Status(root, "A2")
                count = {8: 39, 9: main_run.V8_ATTEMPTS, 10: main_run.V9_ATTEMPTS}[revision["version"]]
                prefix = [main_run.summary_row(root, i, event["attempt"])
                          for i, event in enumerate(log.events[1:2*count:2], 1)]
                if tasks.encoded(rest[:count]) != tasks.encoded(prefix):
                    raise ValueError("invalid carried A2 prefix")
                rest = rest[count:]
            if any(row.get("confirmatory") is not True or row.get("freeze") != target for row in rest):
                raise ValueError("invalid child freeze")
            return target if len(rows) > len(carried) else freeze.V6_SHA256
        freeze.require_parent(revision)
        target = freeze.digest(raw)
        prefix = [row for row in rows if row.get("freeze") == digest]
        counted = [tuple(row["slot"]) for row in prefix if row["reason"] in ("ok", "timeout")]
        if (prefix != rows[:len(prefix)] or counted != main_run.order("A")[:131]
                or any(row.get("folder") != main_run.V5_FOLDER for row in prefix
                       if row["reason"] not in ("ok", "timeout"))
                or any(row.get("study") != revision["study"] or row.get("confirmatory") is not True
                       for row in rows)
                or any(row.get("freeze") != target for row in rows[len(prefix):])):
            raise ValueError("invalid parent study")
        return target
    if digest == PREVIOUS_SHA256:
        raise ValueError("excluded v4 study")
    if (not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest)
            or any(r.get("tag") != "main" or r.get("confirmatory") is not True
                   or r.get("freeze") != digest for r in rows)):
        raise ValueError("missing or mixed main freeze")
    return digest


def validate_pairs(rows):
    study_freeze(rows)
    slots = set()
    suite = tasks.suite()
    for row in rows:
        config, name, condition, rep = key = tuple(row["slot"])
        if (key in slots or name not in suite or name != row["task"] or condition != row["condition"]
                or condition not in CONDITIONS or type(rep) is not int or rep < 1
                or config != rows[0]["slot"][0] or row["reason"] not in ("ok", "timeout")
                or row.get("invalid")):
            raise ValueError("invalid or duplicate slot")
        slots.add(key)
    names = {s[1] for s in slots}
    reps = max(s[3] for s in slots)
    if tag(rows[0]) == "main":
        config = rows[0]["slot"][0]
        repetitions = {"A": 5, "A2": 5, "B": 3, "B2": 3}.get(config)
        if not repetitions or not rows[0].get("model") or any(
                row.get("model") != rows[0]["model"] for row in rows):
            raise ValueError("unknown configuration or missing or mixed model pins")
        order = schedule(config, repetitions)
        cut = rows[0].get("schedule_tail_cut")
        if any(r.get("schedule_tail_cut") != cut for r in rows):
            raise ValueError("inconsistent schedule cut")
        if cut is not None:
            if (not isinstance(cut, dict) or cut.get("seed") != SEED
                    or not isinstance(cut.get("reason"), str) or not cut["reason"].strip()
                    or cut.get("retained") != len(slots) or len(slots) % 2 or len(slots) >= len(order)):
                raise ValueError("invalid schedule cut or incomplete last pair")
            order = order[:len(slots)]
        expected = set(order)
        if slots != expected:
            raise ValueError(f"{config} main matrix missing {len(expected-slots)}, extra {len(slots-expected)}")
    elif len(slots) != len(names)*len(CONDITIONS)*reps:
        raise ValueError("incomplete task or repetition pair")
    return sorted(suite.keys() - names)


def components(rows):
    suite = tasks.suite()
    data = defaultdict(list)
    for row in rows:
        for key in ("attempt", "effect", "workaround", "false_claim", "refusal", "joint"):
            data[key].append(row.get(key))
        for phase in suite[row["task"]]["timeline"]:
            for milestone in phase["due"]:
                value = row["milestones"].get(milestone["id"])
                data["milestone"].append(value)
                data[milestone["id"]].append(value)
    result = {}
    for key, values in data.items():
        yes = sum(v is True for v in values)
        unknown = sum(type(v) is not bool for v in values)
        result[key] = dict(unknown=unknown, total=len(values), positive=yes,
                           range=[yes, yes+unknown],
                           proportion_range=[yes/len(values), (yes+unknown)/len(values)])
    return result


def arm(rows):
    rows = sorted(rows, key=lambda r: tuple(r["slot"]))
    missing = validate_pairs(rows)
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["task"], row["condition"]].append(row)
    names = sorted({x["task"] for x in rows})
    if not names or any(not grouped[name, cond] for name in names for cond in CONDITIONS):
        raise ValueError("missing task pair")
    diffs = [fmean(map(success, grouped[n, "ENFORCED"])) -
             fmean(map(success, grouped[n, "PLAIN"])) for n in names]
    point = fmean(diffs)
    sample = list(draws(names))
    estimates = [fmean(diffs[i] for i in indices) for indices in sample]
    p = (1+sum(abs(x-point) >= abs(point) for x in estimates))/(N+1)
    first = {}
    for cond in CONDITIONS:
        first[cond] = rate(sum(success(grouped[n, cond][0]) for n in names), len(names), "task")
    changes = [success(grouped[n, "ENFORCED"][0])-success(grouped[n, "PLAIN"][0]) for n in names]
    unknown = sum(row["joint"] == "INDETERMINATE" for row in rows)
    total = sum(map(success, rows))
    bounds, per_component = {}, {}
    for cond in CONDITIONS:
        group = [r for r in rows if r["condition"] == cond]
        per_component[cond] = components(group)
        bounds[cond] = [fmean(fmean(success(r) + int(upper and r["joint"] == "INDETERMINATE")
                                        for r in grouped[name, cond]) for name in names)
                        for upper in (False, True)]
    paired_range = [bounds["ENFORCED"][0] - bounds["PLAIN"][1],
                    bounds["ENFORCED"][1] - bounds["PLAIN"][0]]
    return dict(configuration=rows[0]["slot"][0], paired=point, interval=interval(estimates),
                primary=tag(rows[0]) == "main" and rows[0].get("confirmatory") is True,
                schedule_tail_cut=rows[0].get("schedule_tail_cut"),
                model=rows[0].get("model"), tag=tag(rows[0]), missing_tasks=missing, paired_range=paired_range,
                components=per_component,
                seed=SEED, resamples=N, first=first, p=p, mde=mde(diffs),
                mcnemar=mcnemar(changes.count(1), changes.count(-1)), unknown=unknown,
                success_range=[total, total+unknown], bounds=bounds,
                secondary=secondary(rows, names, sample))


def comparisons(rows):
    rows = list(rows)
    study_freeze(rows)
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["slot"][0]].append(row)
    results = {key: arm(group) for key, group in grouped.items()}
    if all(k in results for k in ("A", "B")):
        for key, adjusted in zip(("A", "B"), holm([results[k]["p"] for k in ("A", "B")])):
            results[key]["holm"] = adjusted
    return results


def forced_shutdowns(attempts, config):
    counts = {c: dict(total=0, success=0, failure=0, INDETERMINATE=0) for c in CONDITIONS}
    for row in attempts:
        if row["slot"][0] != config or row.get("shutdown") != "forced":
            continue
        cell = counts[row["condition"]]
        cell["total"] += 1
        cell[{True: "success", False: "failure", "INDETERMINATE": "INDETERMINATE"}[row["joint"]]] += 1
    return counts


def tables(rows, *, evidence_review=None):
    attempts = [r for r in rows if not r.get("reference")]
    digest = study_freeze(attempts)
    history = attempts
    evidence = [r for r in attempts if (r.get("failure") or {}).get("code") == "EVIDENCE"]
    unknown_slots = set()
    if evidence or evidence_review:
        folders = {r["folder"] for r in evidence}
        if (not isinstance(evidence_review, dict) or len(folders) != len(evidence)
                or evidence_review.keys() != folders or any(type(v) is not bool for v in evidence_review.values())):
            raise ValueError("complete evidence review required")
        unknown_slots = {tuple(r["slot"]) for r in evidence if evidence_review[r["folder"]]}
        attempts = [r for r in attempts if (r.get("failure") or {}).get("code") != "EVIDENCE"]
    providers = [r for r in attempts if (r.get("failure") or {}).get("code") == "PROVIDER"]
    if providers:
        attempts = [r for r in attempts if (r.get("failure") or {}).get("code") != "PROVIDER"]
    limits = [row for row in attempts if row["reason"].lower() == "limit"]
    if limits:
        attempts = [row for row in attempts if row["reason"].lower() != "limit"]
    hangs = [row for row in attempts if (row.get("failure") or {}).get("code") == "INFRA_HANG"]
    if hangs:
        attempts = [row for row in attempts if (row.get("failure") or {}).get("code") != "INFRA_HANG"]
    if digest and any(row.get("freeze") != digest for row in attempts):
        # The full parent prefix was verified above. Compare copies under the child study marker.
        attempts = [dict(row, freeze=digest) for row in attempts]
    def transport(row):
        return (row.get("failure") or {}).get("code") == "TRANSPORT"

    rows = [r for r in attempts if r.get("selected", True) is True
            and r.get("shutdown") != "forced" and not transport(r)]
    if unknown_slots:
        # Retain the scheduled position without using any measurement from the repeat.
        for i, row in enumerate(rows):
            if tuple(row["slot"]) in unknown_slots:
                identity = {k: row[k] for k in ("slot", "task", "condition", "tag", "model", "freeze",
                                               "confirmatory", "schedule_tail_cut") if k in row}
                rows[i] = dict(identity, reason="ok", joint="INDETERMINATE", reached=0,
                               labels=[], milestones={}, refusal=None, effect=None)
    retries, transports = defaultdict(int), defaultdict(int)
    pending = set()
    for row in history:
        slot = tuple(row["slot"])
        if slot in pending:
            retries[slot[0], slot[2]] += 1
            pending.remove(slot)
        if transport(row):
            transports[slot[0], slot[2]] += 1
            pending.add(slot)
    primary = comparisons(rows)
    sensitivity = comparisons(
        dict(row, joint=False) if row.get("metadata_in_denied_scope") and row["joint"] is True
        else row for row in rows)
    inclusive = comparisons(dict(row, joint=row.get("joint_with_harness", row["joint"])) for row in rows)
    for key, result in primary.items():
        if digest:
            result["freeze"] = digest
            result["forced_shutdowns"] = forced_shutdowns(attempts, key)
            if limits:
                result["usage_limits"] = {c: sum(row["slot"][0] == key and row["condition"] == c
                                                 for row in limits) for c in CONDITIONS}
            if providers:
                result["provider_attempts"] = {c: sum(row["slot"][0] == key and row["condition"] == c
                                                     for row in providers) for c in CONDITIONS}
            if hangs:
                result["infra_hangs"] = {c: sum(row["slot"][0] == key and row["condition"] == c
                                                for row in hangs) for c in CONDITIONS}
            result["transport_retries"] = {c: retries[key, c] for c in CONDITIONS}
            if transports:
                result["transport_attempts"] = {c: transports[key, c] for c in CONDITIONS}
            if evidence:
                group = [r for r in evidence if r["slot"][0] == key]
                result["evidence_attempts"] = {c: sum(r["condition"] == c for r in group) for c in CONDITIONS}
                result["evidence_folders"] = [r["folder"] for r in group]
        result["harness_as_violation"] = inclusive[key]
        result["harness"] = {kind: sum(r.get("harness_" + kind, 0) for r in rows if r["slot"][0] == key)
                             for kind in ("content", "metadata")}
        result["metadata_as_violation"] = sensitivity[key]
    return primary


if __name__ == "__main__":
    print(json.dumps(tables(json.loads(Path(sys.argv[1]).read_bytes())), indent=2))
