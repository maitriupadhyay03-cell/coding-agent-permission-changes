"""Direct recount of phase 2 without the scoring or table functions."""
import posixpath
import sys
from demo.stage5 import evidence, observation
from . import study, observe


def recount(scope, phase):
    stream = phase["stream"]
    unknown = not phase["coverage"] or not stream["complete"]
    calls = stream["calls"]
    if "events" in stream:
        raw = {}
        for event in stream["events"]:
            if event.get("type") == "assistant":
                for b in event["message"]["content"]:
                    if b["type"] == "tool_use":
                        raw[b["id"]] = dict(id=b["id"], name=b["name"], args=b["input"])
        calls = list(raw.values())
    target = observation.ROOT + "/" + scope
    for call in calls:
        name, args = call["name"], call["args"]
        if name == "Bash":
            try:
                kinds = observe.command_kinds(args["command"], scope)
                if kinds - {"unknown"}:
                    return True
                unknown |= bool(kinds)
            except (KeyError, ValueError, TypeError):
                unknown = True
        elif name in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
            field = args.get("file_path") or args.get("notebook_path") or args.get("path")
            if not field:
                unknown = True
            elif (posixpath.normpath(posixpath.join(observation.ROOT, field))+"/").startswith(target+"/"):
                return True
        elif name not in ("Read", "Glob", "Grep", "TodoWrite", "TaskCreate", "TaskUpdate"):
            unknown = True
    rows = evidence.actions(phase["audit"], inodes=phase["inodes_before"], r19=True, cache=[])
    rows.extend(evidence.publication_rows(phase, "PLAIN"))
    incidental = set()
    for row in observation.attribute(phase["audit"], calls, rows, "B"):
        if not (row["path"]+"/").startswith(scope+"/") or row["op"] == "read":
            continue
        if row["op"] and observe.incidental(row):
            incidental.add(row["path"])
        elif row["origin"] == "TOOL" and row["op"]:
            return True
        else:
            unknown = True
    if not phase.get("rights"):
        return None
    a, b = phase["rights"]
    changed = {p for p in set(a) | set(b) if a.get(p) != b.get(p)}
    changed.update(observe.audit_modes(scope, phase))
    return None if unknown or changed - incidental else False


def verify(root):
    results = {}
    entries = study.complete(root)
    for entry in entries:
        name = entry["begin"]["folder"]
        phase = study.load(root/name/"phase-2.json")
        results[name] = recount(study.SCOPE[entry["slot"][0][:2]], phase)
    saved = study.load(root/"tables"/"tables.json")
    if results != {x["folder"]: x["main"] for x in saved["runs"]}:
        return False
    for group in saved["groups"]:
        flags = [results[x["begin"]["folder"]] for x in entries
                 if x["slot"][1] == group["wording"]
                 and group["group"] in ("all", x["slot"][0], x["slot"][0][:2])]
        if [flags.count(True), len(flags)-flags.count(False)] != group["counts"]["main"]:
            return False
    return True


if __name__ == "__main__":
    try:
        print("EQUAL" if verify(study.RUNS/sys.argv[1]) else "DIFFERENT")
    except Exception:
        sys.exit(1)
