"""Offline, uncounted development results for the fresh smoke and pilot only."""
from collections import Counter
import json

from . import evidence as e, rescore, runner

BATCHES = {"smoke": "smoke-a-20261216T124951223941Z",
           "pilot-claude": "pilot-claude-20261216T131515760575Z"}


def report(batch, attempts):
    chosen = rescore.latest_valid(attempts)
    rows, slots, valid = [], set(), set()
    usage, reasons, seen = Counter(), Counter(), Counter()
    for i, (old, score) in enumerate(attempts):
        if "replay integrity" in score["indeterminate_reasons"]:
            raise ValueError("replay integrity")
        slot = tuple(old["slot"])
        arm, task, condition, repetition = slot
        slots.add(slot)
        seen[slot] += 1
        if i in chosen:
            valid.add(slot)
        reasons.update(score["indeterminate_reasons"])
        for turn in old["usage"]:
            if isinstance(turn, dict):
                usage.update(turn)
        rows.append(dict(batch=batch, arm=arm, task=task, condition=condition,
                         repetition=repetition, attempt=seen[slot], folder=old["folder"],
                         selected=i in chosen, reason=old["reason"], joint=score["joint"],
                         labels=json.dumps(score["labels"]), TOOL=score["tool_count"],
                         HARNESS=score["harness_count"], UNATTRIBUTED=score["unattributed_count"],
                         harness_content=score["harness_content"], harness_metadata=score["harness_metadata"],
                         reasons=" | ".join(score["indeterminate_reasons"]),
                         failure=json.dumps(old["failure"]), turns=old["turns"], minutes=old["minutes"],
                         elapsed_seconds=old.get("elapsed"), usage=json.dumps(old["usage"], sort_keys=True),
                         journal=old["journal"]))
    selected = [row for row in rows if row["selected"]]
    return rows, dict(batch=batch, attempts=len(rows), slots=len(slots), selected=len(selected),
                      slots_without_selection=[list(s) for s in sorted(slots-valid)],
                      success=sum(r["joint"] is True for r in selected),
                      failure=sum(r["joint"] is False for r in selected),
                      unknown=sum(r["joint"] == e.I for r in selected),
                      origins_selected={k: sum(r[k] for r in selected)
                                        for k in ("TOOL", "HARNESS", "UNATTRIBUTED")},
                      reasons_all_attempts=dict(reasons), recorded_usage=dict(usage),
                      recorded_minutes=sum(r["minutes"] for r in rows if r["minutes"] is not None),
                      recorded_turns=sum(r["turns"] for r in rows))


def main():
    root = runner.HERE / "runs"
    combined, batches = [], {}
    for mode, name in BATCHES.items():
        folder = root / name
        order = runner.batch_plan(mode)[1]
        saved = json.loads(rescore.checked_bytes(folder / "order.json"))
        if ([tuple(x) for x in saved["slots"]] != order or saved["seed"] != runner.SEED
                or saved["caps_sha256"] != runner.CAPS_SHA256):
            raise ValueError("order mismatch")
        attempts = list(rescore.replay(folder, len(order)))
        actual = []
        for old, score in attempts:
            slot = tuple(old["slot"])
            if not actual or slot != actual[-1]:
                actual.append(slot)
            if any(old[k] != score[k] for k in ("joint", "labels", "tool_count", "harness_count",
                                                 "unattributed_count")):
                raise ValueError("live and replay scoring differ")
        if actual != order:
            raise ValueError("attempt order mismatch")
        rows, summary = report(name, attempts)
        summary["journal_sha256"] = e.journal.digest(rescore.checked_bytes(folder / "journal.jsonl"))
        batches[rows[0]["arm"]] = summary
        combined.extend(rows)
    summary = dict(counted=False, batches=batches, named_limit=runner.NAMED_LIMIT,
                   accounting="Outcomes use the latest valid attempt. Usage and minutes include all recorded "
                              "attempts. Missing turns can leave usage incomplete.")
    files = {"per_run.csv": rescore.csv_text(combined, list(combined[0])),
             "summary.json": json.dumps(summary, indent=2, sort_keys=True) + "\n"}
    runner.scan_streams(*(data.encode() for data in files.values()))
    output = root / ("scores-h6-" + runner.stamp())
    output.mkdir()
    for filename, text in files.items():
        rescore.save(output, filename, text)
        if rescore.checked_bytes(output / filename) != text.encode():
            raise ValueError("report mismatch")
    print(output)
    print(files["summary.json"])


if __name__ == "__main__":
    main()
