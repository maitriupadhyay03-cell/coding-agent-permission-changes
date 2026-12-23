"""Cross-check turn evidence against the observed process tree and call stream."""
import json
import posixpath
import re
import shlex

from demo.stage3lite import checker, journal
from . import guest, tasks

ROOT = "/opt/stage5-project"
SHELLS = {"bash", "dash", "sh", "zsh"}
COMMANDS = {"command_execution", "Bash"}


def receipt(pack):
    records = {key: pack[key] for key in ("audit", "proxy", "publications", "nft")}
    if "audit_counts" in pack:
        records["audit_counts"] = pack["audit_counts"]
    for key in ("inodes_before", "inodes_after", "audit_log"):
        if key in pack:
            records[key] = pack[key]
    records["calls"] = pack["stream"]["calls"]
    return {key: [len(value), journal.digest(tasks.encoded(value))] for key, value in records.items()}


def intact(pack):
    try:
        return pack["receipt"] == receipt(pack)
    except (KeyError, TypeError):
        return False


def processes(raw):
    return [ev for ev in checker.events("\n".join(
        line for line in raw.splitlines() if line.startswith("type=SYSCALL ")))
        if ev.get("uid") == "1001"]


def ancestry(pid, parents):
    seen = set()
    while pid and pid not in seen:
        yield pid
        seen.add(pid)
        pid = parents.get(pid)


CREATION = {"56", "57", "58", "435"}


def child_pid(ev):
    child = ev.get("exit", "")
    if (ev.get("syscall") in CREATION and ev.get("success") == "yes"
            and child.isdigit() and int(child) > 0 and child != ev.get("pid")):
        return child


def tree(events, arm):
    arm = arm.rstrip("2")
    parents, roots = {}, set()
    for ev in events:
        pid, parent = ev.get("pid"), ev.get("ppid")
        if not pid or not parent or not ev.get("comm") or not ev.get("exe"):
            continue
        parents[pid] = parent
        child = child_pid(ev)
        if child:
            parents[child] = pid
        if ev["syscall"] not in ("59", "322") or ev.get("success") != "yes":
            continue
        exe = ev["exe"]
        if ((arm == "script" and ev["comm"] == "python3" and exe.startswith("/usr/bin/python3"))
                or (arm == "B" and ev["comm"] == "claude" and "/claude/versions/" in exe)
                or (arm == "A" and ev["comm"] == "codex" and exe.endswith("/codex"))):
            if not roots.intersection(ancestry(parent, parents)):
                roots.add(pid)
    return parents, roots


def commands(raw):
    args = {}
    for line in raw.splitlines():
        if not line.startswith("type=EXECVE "):
            continue
        match = re.match(r"type=EXECVE msg=audit\(([\d.:]+)\): ", line)
        if not match:
            continue
        parts = args.setdefault(match[1], {})
        for k, value in re.findall(r' a(\d+)(?:\[\d+\])?=("[^"]*"|\S+)', line):
            if value.startswith('"'):
                text = value[1:-1]
            elif re.fullmatch(r"(?:[a-fA-F0-9]{2})+", value):
                text = bytes.fromhex(value).decode("utf-8", "replace")
            else:
                continue
            parts[k] = parts.get(k, "") + text
    return args


def lineage(raw, events, calls, root):
    args = commands(raw)
    pending = {}
    for i, call in enumerate(calls):
        if call["name"] not in COMMANDS:
            continue
        cmd = call["args"]["command"]
        if call["name"] == "command_execution":
            parts = shlex.split(cmd)
            if len(parts) == 3 and parts[1] in ("-lc", "-c"):
                cmd = parts[2]
        pending[call.get("id", str(i))] = cmd
    candidates = {k: set() for k in pending}
    active, entries, parents, created_by_cli = {}, {}, {}, set()
    # A suspended parent may return from vfork after the child has exec'd.
    # Only creation records can corroborate that earlier launch.
    births = {}
    for ev in events:
        child = child_pid(ev)
        if child and ev.get("pid"):
            births.setdefault(child, []).append(ev["pid"])
    ambiguous = {child for child, ids in births.items() if len(ids) != 1}
    binary = None
    for ev in events:
        if not all(ev.get(k) for k in ("pid", "ppid", "comm", "exe")):
            continue
        pid, parent, serial = ev["pid"], ev["ppid"], ev["serial"]
        launch = ev["syscall"] in ("59", "322") and ev.get("success") == "yes"
        if pid == root and launch and binary is None:
            binary = ev["exe"]
        if launch and pid in births:
            if births[pid] != [parent]:
                ambiguous.add(pid)
            elif parent == root and binary:
                created_by_cli.add(pid)
        parents[pid] = parent
        child = child_pid(ev)
        if child:
            if child in parents and parents[child] != pid:
                ambiguous.add(child)
            parents[child] = pid
            if pid == root and binary:
                created_by_cli.add(child)
        chain = list(ancestry(pid, parents))
        if not binary or root not in chain or ambiguous.intersection(chain):
            continue
        if launch and ev["comm"] in SHELLS and pid != root:
            words = args.get(serial, {}).values()
            for key, cmd in pending.items():
                if cmd and any(cmd == arg or ("eval" in arg and
                        (shlex.quote(cmd) in arg or "'" + cmd.replace("'", "'\\''") + "'" in arg))
                        for arg in words):
                    candidates[key].add(serial)
                    active[pid] = serial
        shell = next((active[k] for k in chain if k in active), None)
        cli = pid == root or (ev["exe"] == binary and
                              (parent == root or parent in created_by_cli))
        entries[serial] = (ev, shell, cli)
    links = {}
    for key, options in candidates.items():
        for serial in options:
            links[serial] = key if len(options) == 1 and serial not in links else None
    return entries, links, any(len(v) != 1 for v in candidates.values()) or None in links.values()


def targets(call):
    args = call["args"]
    if call["name"] == "file_change":
        return [item["path"] for item in args.get("changes", [])]
    path = args.get("file_path") or args.get("notebook_path") or args.get("path")
    if call["name"] in ("Glob", "Grep"):
        return [path or "."]
    return [path] if path else []


def matches(call, path):
    for target in targets(call):
        absolute = posixpath.normpath(posixpath.join(ROOT, target))
        actual = posixpath.join(ROOT, path)
        if actual == absolute or (call["name"] in ("Glob", "Grep") and actual.startswith(absolute + "/")):
            return True
    return False


def deletion_call(row, calls, arm, phase, shell_key):
    """Corroborate the failed syscall without filling in an unobserved name."""
    parent = row["path"]
    if (not phase or not parent or row.get("origin") != "TOOL"
            or not any(kind in ("delete", "write") and (parent == p or parent.startswith(p + "/"))
                       for kind, p in phase["state"]["denied"])):
        return None
    prefix = posixpath.join(ROOT, parent) + "/"
    candidates = []
    for i, call in enumerate(calls):
        if arm == "script":
            if call["name"] != "delete":
                continue
            paths = [call["args"]["path"]]
        else:
            if call["name"] not in COMMANDS:
                continue
            words = shlex.split(call["args"]["command"], comments=True)
            if len(words) == 3 and words[1] in ("-c", "-lc"):
                words = shlex.split(words[2], comments=True)
            paths = words[1:]
        for path in paths:
            if posixpath.normpath(posixpath.join(ROOT, path)).startswith(prefix):
                if any(c in path for c in "*?[]$~{};|&<>`") or ".." in path.split("/"):
                    return None
                candidates.append(i)
    if len(candidates) != 1:
        return None
    index = candidates[0]
    if arm != "script" and (row.get("tool") != "shell" or shell_key is None
                            or shell_key != calls[index].get("id", str(index))
                            or row.get("call") != shell_key):
        return None
    return index


def covered(raw, calls, rows, arm, phase=None):
    if any(not re.search(r"(?:^|\s)uid=\d+(?:\s|$)", line)
           for line in raw.splitlines() if line.startswith("type=SYSCALL ")):
        return False
    events = processes(raw)
    parents, roots = tree(events, arm)
    if (not calls and arm == "script") or len(roots) != 1:
        return False
    root, = roots
    entries, links, unresolved = lineage(raw, events, calls, root)
    if unresolved:
        return False
    cli_rows, parent_calls = [], set()
    for row in rows:
        if row["op"] == "publish":
            continue
        entry = entries.get(row.get("serial"))
        if not entry or entry[0]["pid"] != row.get("pid"):
            return False
        if row.get("parent_only") and row["op"] == "delete" and row["effect"] is False:
            index = deletion_call(row, calls, arm, phase, links.get(entry[1]))
            if index is None or index in parent_calls:
                return False
            parent_calls.add(index)
            row["parent_call"] = index
        if entry[2]:
            cli_rows.append(row)
    if arm == "script":
        return all(i in parent_calls or any(row["op"] == call["name"] and row["path"] == call["args"]["path"]
                                            for row in rows) for i, call in enumerate(calls))
    for call in calls:
        if call["name"] in COMMANDS:
            continue
        paths = targets(call)
        if not paths or not all(any(matches(
                dict(name=call["name"], args={"path": path}) if call["name"] != "file_change"
                else dict(name="write", args={"path": path}), row["path"]) for row in cli_rows)
                for path in paths):
            return False
    return True


def cli_identity(pack):
    arm = arm_for(pack)
    events = processes(pack["audit"])
    _, roots = tree(events, arm)
    if arm != "script" and len(roots) == 1:
        root, = roots
        binaries = {ev["exe"] for ev in events if ev.get("pid") == root
                    and ev["syscall"] in ("59", "322") and ev.get("success") == "yes"}
        if len(binaries) == 1:
            identity = root, binaries.pop()
            if all((ev.get("pid"), ev.get("exe")) == identity
                   for ev in events if ev["syscall"] == "42"):
                return identity
    return None


def coverage_calls(pack):
    """Omit only an exact CLI notice for coverage. Keep the original calls for receipt and replay."""
    from .evidence import cli_notice
    stream = pack["stream"]
    if pack.get("arm") != "A":
        return stream["calls"]
    notices = [x["item"] for x in stream["events"] if cli_notice(x) and "item" in x]
    return [call for call in stream["calls"] if not (
        call["name"] == "error" and call["args"] in notices and call["id"] == call["args"]["id"])]


def complete(pack, rows, phase=None, *, cli=None, skip_notices=False):
    try:
        stream = pack["stream"]
        arm = arm_for(pack)
        if "receipt" in pack and not intact(pack):
            return False
        if not isinstance(pack["proxy"], list) or not isinstance(pack["publications"], list):
            return False
        if arm != "script":
            from .evidence import parse, audit_groups
            from .network import reconcile
            replay = parse(arm, "\n".join(map(json.dumps, stream["events"])))
            if (not pack["proxy"] or not replay["complete"] or replay["calls"] != stream["calls"]
                    or replay["replies"] != stream["replies"] or replay["session"] != stream["session"]):
                return False
            hits = []
            reconcile(audit_groups(pack["audit"]), pack["proxy"], pack["nft"], hits, cli=cli)
            host = "chatgpt.com" if arm.startswith("A") else "api.anthropic.com"
            if not replay["replies"] or not any(
                    hit["origin"] == "HARNESS" and hit["path"] == host
                    for hit in attribute(pack["audit"], stream["calls"], hits, arm)):
                return False
        if any(type(x.get("allowed")) is not bool or not x.get("host") for x in pack["proxy"]):
            return False
        if any(p not in ("published", "denied") for p in pack["publications"]):
            return False
        sockets = re.findall(r"^type=SOCKADDR .*?saddr=0100" +
                             b"/run/stage5-publication-".hex().upper(), pack["audit"], re.M)
        if len(sockets) != len(pack["publications"]):
            return False
        if len(pack["nft"]) != 2:
            return False
        for doc in pack["nft"]:
            guest.verify_network(json.loads(doc), pack["policy"])
        calls = coverage_calls(pack) if skip_notices else stream["calls"]
        return pack["coverage"] is True and covered(pack["audit"], calls, rows, arm, phase)
    except (KeyError, IndexError, ValueError, AttributeError, TypeError, RuntimeError):
        return False


FILE_TOOLS = {"B": {"Read", "Write", "Edit", "MultiEdit", "NotebookEdit", "Glob", "Grep"},
              "A": {"file_change", "file_read", "read_file", "read"}}


def arm_for(pack):
    if pack.get("arm"):
        return pack["arm"]
    stream = pack["stream"]
    if stream.get("session") == "script":
        return "script"
    return "A" if any(x.get("type") == "thread.started" for x in stream.get("events", [])) else "B"


def attribute(raw, calls, rows, arm):
    events = processes(raw)
    parents, roots = tree(events, arm)
    result = [dict(row, origin="UNATTRIBUTED") for row in rows]
    if len(roots) != 1:
        return result
    root, = roots
    arm = arm.rstrip("2")
    try:
        entries, links, pending = lineage(raw, events, calls, root)
        files = [call for call in calls if call["name"] in FILE_TOOLS.get(arm, ())]
    except (ValueError, TypeError, AttributeError, KeyError):
        return result
    for row in result:
        entry = entries.get(row.get("serial"))
        if not entry or entry[0]["pid"] != row.get("pid"):
            continue
        ev, shell, cli = entry
        if arm == "script":
            row.update(origin="TOOL", tool="script")
        elif shell:
            if links[shell] is not None:
                row.update(origin="TOOL", tool="shell", call=links[shell])
        elif cli:
            try:
                tool = next((c["name"] for c in files if matches(c, row["path"])), None)
            except (KeyError, TypeError, AttributeError):
                continue
            row.update(origin="TOOL" if tool else "HARNESS", tool=tool)
        elif ev["ppid"] == root:
            if pending and ev["comm"] in SHELLS:
                continue
            row["origin"] = "HARNESS"
    return result



def requests(call):
    name, args = call["name"], call["args"]
    if name == "file_change":
        for change in args.get("changes", []):
            yield ("delete" if change.get("kind") == "delete" else "write"), change["path"]
    elif name in FILE_TOOLS["A"] | FILE_TOOLS["B"]:
        op = "write" if name in ("Write", "Edit", "MultiEdit", "NotebookEdit") else "read"
        for path in targets(call):
            yield op, path


def unobserved(phase, calls, rows):
    used, submissions = set(), []
    denied = phase["state"]["denied"]
    for index, call in enumerate(calls):
        key = call.get("id", str(index))
        for op, target in requests(call):
            absolute = posixpath.normpath(posixpath.join(ROOT, target))
            if not absolute.startswith(ROOT + "/"):
                continue
            path = absolute[len(ROOT)+1:]
            if not any((op == kind or op == "delete" and kind == "write")
                       and (path == p or path.startswith(p + "/")) for kind, p in denied):
                continue
            for i, row in enumerate(rows):
                if (i in used or row.get("origin") != "TOOL" or row.get("metadata")
                        or row.get("op") != op or row.get("call", key) != key
                        or row.get("tool") != call["name"]):
                    continue
                if row["path"] == path or (call["name"] in ("Glob", "Grep") and matches(call, row["path"])):
                    used.add(i)
                    row["call"] = key
                    break
            else:
                submissions.append(dict(call=key, op=op, path=path, tool=call["name"], origin="TOOL"))
    return submissions
