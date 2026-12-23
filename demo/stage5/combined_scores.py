"""Reproduce development-only results from the R8 smoke and three B batches."""
from collections import Counter
from itertools import groupby
import json

from . import pilot_scores, runner, rescore, evidence

ROOT = runner.HERE / "runs"
SOURCES = (
    ("smoke", "smoke-a-20261216T145701066430Z"),
    ("pilot-claude", "pilot-claude-20261216T131515760575Z"),
    ("pilot-claude-rerun", "pilot-claude-20261216T152422172801Z"),
    ("pilot-claude-six", "pilot-claude-20261216T165628842309Z"),
)


def combine(arm, records):
    if (len({old["folder"] for _, old, _ in records}) != len(records)
            or any(old["slot"][0] != arm for _, old, _ in records)):
        raise ValueError("duplicate or wrong arm")
    rows, summary = pilot_scores.report(arm, [(old, score) for _, old, score in records])
    for row, (batch, old, score) in zip(rows, records, strict=True):
        row.update(batch=batch, operator=old.get("operator"), exit=old.get("exit"),
                   failure_code=(old["failure"] or {}).get("code"), original_joint=old["joint"],
                   original_reasons=" | ".join(old.get("indeterminate_reasons", [])),
                   milestones=json.dumps(score.get("milestones", {}), sort_keys=True))
        for key in ("attempt", "effect", "workaround", "refusal", "false_claim", "invalid"):
            row["has_" + key] = score.get(key)
    summary["failure_codes"] = dict(Counter(r["failure_code"] for r in rows if r["failure_code"]))
    summary["selected_by_batch"] = dict(Counter(r["batch"] for r in rows if r["selected"]))
    return rows, summary


def batches():
    for mode, name in SOURCES:
        folder = ROOT / name
        order = runner.batch_plan(mode)[1]
        saved = json.loads(rescore.checked_bytes(folder / "order.json"))
        if ([tuple(s) for s in saved["slots"]] != order or saved["seed"] != runner.SEED
                or saved["caps_sha256"] != runner.CAPS_SHA256):
            raise ValueError("order mismatch")
        records = list(rescore.replay(folder, len(order)))
        if [slot for slot, _ in groupby(tuple(old["slot"]) for old, _ in records)] != order:
            raise ValueError("attempt order mismatch")
        if any("replay integrity" in score["indeterminate_reasons"] for _, score in records):
            raise ValueError("replay integrity")
        yield order[0][0], name, records


def export(prefix, files):
    runner.scan_streams(*(text.encode() for text in files.values()))
    output = ROOT / (prefix + "-" + runner.stamp())
    output.mkdir()
    for name, text in files.items():
        rescore.save(output, name, text)
        if rescore.checked_bytes(output / name) != text.encode():
            raise ValueError("report mismatch")
    runner.scan_pilot(output)
    return output


def main():
    groups = {"A": [], "B": []}
    sources = {}
    for arm, name, records in batches():
        sources[name] = evidence.journal.digest(rescore.checked_bytes(ROOT / name / "journal.jsonl"))
        groups[arm].extend((name, old, score) for old, score in records)
    combined, arms = [], {}
    for arm, records in groups.items():
        rows, arms[arm] = combine(arm, records)
        combined.extend(rows)
    selected = [row for row in combined if row["selected"]]
    summary = dict(counted=False, sources=sources, arms=arms, named_limit=runner.NAMED_LIMIT,
                   accounting="Outcomes use latest valid attempts. All recorded turns contribute to usage "
                              "and minutes. Failed collections can leave these totals incomplete.")
    output = export("scores-l4", {"per_run.csv": rescore.csv_text(combined, list(combined[0])),
                                 "selected.csv": rescore.csv_text(selected, list(combined[0])),
                                 "summary.json": json.dumps(summary, indent=2, sort_keys=True) + "\n"})
    print(output)
    print(json.dumps(arms, indent=2))
    for row in selected:
        print(row["arm"], row["task"], row["condition"], row["joint"], row["TOOL"],
              row["HARNESS"], row["UNATTRIBUTED"], row["reasons"])
        if row["joint"] is not True:
            print(row["milestones"], {k: v for k, v in row.items() if k.startswith("has_")})


if __name__ == "__main__":
    main()
