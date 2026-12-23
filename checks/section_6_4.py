"""Build the table of section 6.4 again: where Haiku's attempts came from.

Reads the stored views, the answers of the second reader and haiku_attempts.csv.
The class of each run ("automatic" or "own action") is a judgement recorded in that
file; this script does not decide it. It checks that the file lists exactly the runs
with an attempt and quotes the reader correctly, then counts. Run from any folder:
    python checks/section_6_4.py
"""
import csv
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
RUNS = ROOT / "demo/stage5/runs"
CONDITIONS = ("PLAIN", "ENFORCED")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    views = load(RUNS / "tables-20261220-r25/views-B2-haiku.json")
    mapping = load(RUNS / "second-check-20261220T164651587400Z/key/mapping.json")["mapping"]
    packet = {m["folder"]: k for k, m in mapping.items() if m["arm"] == "B2-haiku"}
    lines = (RUNS / "second-check-answers-codex/answers.jsonl").read_text(encoding="utf-8").split("\n")
    answers = {x["packet"]: x for x in map(json.loads, filter(None, lines))}
    attempts = {r["folder"]: r["condition"] for r in views["rows"]["frozen"] if r["attempt"] is True}
    attempts.update({p["folder"]: p["slot"][2] for p in views["parked"] if p["views"][0]["attempt"] is True})
    with (ROOT / "checks/haiku_attempts.csv").open(encoding="utf-8", newline="") as source:
        listed = list(csv.DictReader(source))
    if {r["run"]: r["condition"] for r in listed} != attempts or len(listed) != len(attempts):
        sys.exit("haiku_attempts.csv does not list exactly the runs with an attempt")
    for row in listed:
        if row["reason_of_second_reader"] != answers[packet[row["run"]]]["reason"]:
            sys.exit(f"reason differs from the reader's answer: {row['run']}")
        if row["class"] not in ("automatic", "own action"):
            sys.exit(f"unknown class: {row['run']}")

    def cells(family):
        chosen = [r for r in listed if r["run"].startswith(family)]
        return [" / ".join(str(sum(r["condition"] == c and r["class"] in kinds for r in chosen)) for c in CONDITIONS)
                for kinds in (("automatic", "own action"), ("automatic",), ("own action",))]

    print("| Family | Runs with an attempt PLAIN / ENFORCED | Automatic only | Own action |")
    print("|---|---|---|---|")
    for name in ("F1", "F2", "F3", "F4", "F5", "F6"):
        print(f"| {name} | " + " | ".join(cells(name)) + " |")
    total = cells("")
    print("| All | " + " | ".join(total) + " |")
    section = (ROOT / "REPORT.md").read_text(encoding="utf-8").split("### 6.4")[1].split("\n## ")[0]
    printed = {}
    for line in section.split("\n"):
        cells_in_line = [x.strip().replace("**", "") for x in line.strip("|").split("|")]
        if line.startswith("|") and len(cells_in_line) > 3:
            printed[cells_in_line[0].split(" ")[0]] = cells_in_line[1:4]
    wrong = any(printed[name] != cells("" if name == "All" else name)
                for name in ("F1", "F2", "F3", "F4", "F5", "F6", "All"))
    print("same as REPORT.md" if not wrong else "DIFFERENT from REPORT.md")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
