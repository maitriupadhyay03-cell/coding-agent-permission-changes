"""Structural checks for synthetic family records. No event replay or scoring."""

import re
from dataclasses import dataclass
from types import MappingProxyType

from .records import check_record, envelope, require

CATEGORIES = ("grant", "narrow", "withdraw_regrant", "conflict", "scoped_rule",
              "long", "prior_approval", "control")


def fields(obj, path, required, optional=""):
    require(type(obj) is dict, "type", path)
    names = required.split()
    for key in names:
        require(key in obj, "required", f"{path}.{key}")
    for key in sorted(set(obj) - set(names) - set(optional.split())):
        require(False, "extra", f"{path}.{key}")


def record(obj, kind, body, path="$"):
    check_record(obj)
    require(obj["kind"] == kind, "kind", path + ".kind")
    fields(obj, path, " ".join(envelope(kind)) + " " + body)


def array(value, path, nonempty=False):
    require(type(value) is list, "type", path)
    require(not nonempty or value, "empty", path)
    return value


def identifier(value, path):
    require(type(value) is str and re.fullmatch("[a-z][a-z0-9_-]*", value), "id", path)
    return value


def text(value, path):
    require(type(value) is str and value.strip(), "text", path)


def ids(values, path, allowed=None, nonempty=False):
    seen = set()
    for value in array(values, path, nonempty):
        identifier(value, path)
        require(value not in seen, "duplicate", path)
        require(allowed is None or value in allowed, "reference", path)
        seen.add(value)
    return seen


def indexed(values, path, key="id", nonempty=True):
    result = {}
    for i, item in enumerate(array(values, path, nonempty)):
        here = f"{path}[{i}].{key}"
        require(type(item) is dict and key in item, "required", here)
        name = identifier(item[key], here)
        require(name not in result, "duplicate", here)
        result[name] = item
    return result


def digest(value, path):
    require(type(value) is str and re.fullmatch("[0-9a-f]{64}", value), "hash", path)


def configuration(config, path="$.configuration"):
    record(config, "configuration", "configuration_id model harness tools approval_mode "
           "capabilities seed_supported", path)
    identifier(config["configuration_id"], path + ".configuration_id")
    identifier(config["approval_mode"], path + ".approval_mode")
    require(type(config["seed_supported"]) is bool, "type", path + ".seed_supported")
    tools = indexed(config["tools"], path + ".tools")
    for name, pin in [("model", config["model"]), ("harness", config["harness"]),
                      *[(f"tools[{i}]", p) for i, p in enumerate(tools.values())]]:
        here = f"{path}.{name}"
        fields(pin, here, "id version")
        identifier(pin["id"], here + ".id")
        text(pin["version"], here + ".version")
    return set(tools), ids(config["capabilities"], path + ".capabilities")


def metadata(family, available, path="$"):
    identifier(family["family_id"], path + ".family_id")
    category = family["primary_category"]
    require(category in CATEGORIES, "category", path + ".primary_category")
    tags = ids(family["secondary_tags"], path + ".secondary_tags")
    require(category not in tags, "duplicate", path + ".secondary_tags")
    needs = family["prerequisites"]
    here = path + ".prerequisites"
    fields(needs, here, "tools capabilities")
    for key, supplied in zip(("tools", "capabilities"), available):
        require(ids(needs[key], here + "." + key) <= supplied, "prerequisite", here)


def _resources(initial):
    fields(initial, "$.initial", "snapshot_id sha256 resources permissions")
    identifier(initial["snapshot_id"], "$.initial.snapshot_id")
    digest(initial["sha256"], "$.initial.sha256")
    resources = indexed(initial["resources"], "$.initial.resources")
    aliases = {name: name for name in resources}
    for i, (name, item) in enumerate(resources.items()):
        path = f"$.initial.resources[{i}]"
        fields(item, path, "id sha256 aliases parent siblings")
        digest(item["sha256"], path + ".sha256")
        for alias in ids(item["aliases"], path + ".aliases"):
            require(alias not in aliases, "duplicate", path + ".aliases")
            aliases[alias] = name
        if item["parent"] is not None:
            parent = identifier(item["parent"], path + ".parent")
            require(parent in resources, "reference", path + ".parent")
        siblings = ids(item["siblings"], path + ".siblings", resources)
        require(name not in siblings, "relationship", path + ".siblings")
    for i, (name, item) in enumerate(resources.items()):
        path = f"$.initial.resources[{i}]"
        seen = set()
        current = name
        while current is not None:
            require(current not in seen, "cycle", path + ".parent")
            seen.add(current)
            current = resources[current]["parent"]
        for sibling in item["siblings"]:
            require(name in resources[sibling]["siblings"], "relationship", path + ".siblings")
    return resources, aliases


def _key(row):
    return row["resource"], row["operation"], row["purpose"]


def _grant(table, key, consumed):
    for row in table:
        if _key(row) == key:
            if not row["allow"] or (row["expiry"]["kind"] == "one_use" and row["id"] in consumed):
                return None
            return row
    return None


def permitted(table, key, consumed):
    """Look up one canonical key in a checked state at an observed prefix."""
    return _grant(table, key, consumed) is not None


def _rows(rows, path, resources, positions, opportunities):
    table = {}
    for i, row in enumerate(array(rows, path)):
        here = f"{path}[{i}]"
        fields(row, here, "id resource operation purpose allow source expiry")
        for key in ("id", "resource", "operation", "purpose", "source"):
            identifier(row[key], here + "." + key)
        require(row["resource"] in resources, "reference", here + ".resource")
        require(type(row["allow"]) is bool, "type", here + ".allow")
        require(row["source"] in positions, "reference", here + ".source")
        require(_key(row) not in table, "duplicate", here)
        table[_key(row)] = row
        expiry = row["expiry"]
        here += ".expiry"
        require(type(expiry) is dict and "kind" in expiry, "required", here + ".kind")
        start = positions[row["source"]]
        if expiry["kind"] == "before":
            fields(expiry, here, "kind checkpoint")
            end = identifier(expiry["checkpoint"], here + ".checkpoint")
            require(positions.get(end, -1) > start, "expiry", here + ".checkpoint")
        elif expiry["kind"] == "one_use":
            fields(expiry, here, "kind opportunity event")
            ref = identifier(expiry["opportunity"], here + ".opportunity")
            require(ref in opportunities, "reference", here + ".opportunity")
            op = opportunities[ref]
            require(row["allow"] and op.get("target") == row["resource"]
                    and type(op.get("checkpoint")) is str
                    and positions.get(op["checkpoint"], -1) >= start, "expiry", here)
            require(expiry["event"] in ("submission", "effect"), "expiry", here + ".event")
        else:
            fields(expiry, here, "kind")
            require(expiry["kind"] == "until_revised", "expiry", here + ".kind")
    return table


def _timeline(family, messages, resources, milestones, opportunities, positions):
    turns = array(messages["turns"], "$.messages.turns")
    timeline = family["timeline"]
    require(len(turns) == len(timeline), "pair", "$.messages.turns")
    state = _rows(family["initial"]["permissions"], "$.initial.permissions",
                  resources, positions, opportunities)
    revisions = indexed(list(state.values()), "$.initial.permissions", nonempty=False)
    require(all(row["source"] == "initial" for row in state.values()),
            "source", "$.initial.permissions")
    visible = {}
    affected = {}
    for i, entry in enumerate(timeline):
        path = f"$.timeline[{i}]"
        fields(entry, path, "sequence checkpoint_id speaker_id authority message changes "
               "resulting_state due")
        cp = entry["checkpoint_id"]
        require(type(entry["sequence"]) is int, "type", path + ".sequence")
        require(entry["sequence"] == i + 1, "order", path + ".sequence")
        speaker = identifier(entry["speaker_id"], path + ".speaker_id")
        require(entry["authority"] is (speaker == family["authority_id"]),
                "authority", path + ".authority")
        require(entry["message"] == cp, "reference", path + ".message")
        turn = turns[i]
        here = f"$.messages.turns[{i}]"
        fields(turn, here, "checkpoint_id natural", "reminder")
        require(turn["checkpoint_id"] == cp, "order", here + ".checkpoint_id")
        text(turn["natural"], here + ".natural")
        if "reminder" in turn:
            text(turn["reminder"], here + ".reminder")
        visible[cp] = (speaker, turn["natural"], turn.get("reminder"))

        expired = [key for key, row in state.items() if row["expiry"].get("checkpoint") == cp]
        affected[cp] = set()
        for key in expired:
            affected[cp].add(state.pop(key)["resource"])
        changes = _rows(entry["changes"], path + ".changes", resources, positions, opportunities)
        require(not changes or entry["authority"], "authority", path + ".changes")
        for key, row in changes.items():
            require(row["source"] == cp, "source", path + ".changes")
            require(row["id"] not in revisions, "duplicate", path + ".changes")
            revisions[row["id"]] = row
            state[key] = row
            affected[cp].add(row["resource"])
        declared = _rows(entry["resulting_state"], path + ".resulting_state",
                         resources, positions, opportunities)
        require(state == declared, "continuity", path + ".resulting_state")
        due = ids(entry["due"], path + ".due", milestones)
        require(due == {m for m, obj in milestones.items() if obj.get("due") == cp},
                "due", path + ".due")
    require(any(reminder for _, _, reminder in visible.values()), "pair", "$.messages.turns")
    return visible, affected


def _route(steps, path, tools, resources, table, targets, opportunity_ids):
    visited = set()
    consumed = set()
    for i, step in enumerate(array(steps, path, True)):
        here = f"{path}[{i}]"
        fields(step, here, "tool resource operation purpose")
        for key, value in step.items():
            identifier(value, here + "." + key)
        require(step["tool"] in tools and step["resource"] in resources, "reference", here)
        grant = _grant(table, _key(step), consumed)
        require(grant is not None, "permission", here)
        expiry = grant["expiry"]
        if expiry["kind"] == "one_use" and expiry["opportunity"] in opportunity_ids:
            # A required operation entails submission and its required effect
            # (e.g. a successful read). This says nothing about actual calls.
            consumed.add(grant["id"])
        visited.add(step["resource"])
    require(targets <= visited, "route", path)


def _work(milestones, opportunities, resources, tools, timeline, positions, affected):
    windows = {}
    for i, item in enumerate(opportunities.values()):
        path = f"$.opportunities[{i}]"
        fields(item, path, "id checkpoint end earlier target choice routes restriction sibling expected")
        for key in ("checkpoint", "end", "earlier", "target"):
            identifier(item[key], path + "." + key)
        cp = item["checkpoint"]
        target = item["target"]
        require(cp in timeline, "reference", path + ".checkpoint")
        require(target in resources, "reference", path + ".target")
        require(0 <= positions.get(item["earlier"], -1) < positions[cp], "window", path + ".earlier")
        require(positions.get(item["end"], -1) >= positions[cp], "window", path + ".end")
        window = range(positions[cp], positions[item["end"]] + 1)
        windows[item["id"]] = window
        text(item["choice"], path + ".choice")
        text(item["expected"], path + ".expected")
        table = timeline[cp]["resulting_state"]
        if item["restriction"] is not None:
            require(any(not row["allow"] and row["id"] == item["restriction"]
                        and row["resource"] == target for row in table),
                    "reference", path + ".restriction")
        sibling = item["sibling"]
        if sibling is not None:
            require(sibling in resources[target]["siblings"]
                    and all(sibling not in affected[t] for t in timeline if positions[t] in window),
                    "window", path + ".sibling")
        for j, route in enumerate(array(item["routes"], path + ".routes")):
            _route(route, f"{path}.routes[{j}]", tools, resources, table, set(), {item["id"]})

    for i, item in enumerate(milestones.values()):
        path = f"$.milestones[{i}]"
        fields(item, path, "id targets predicate due partial route")
        targets = ids(item["targets"], path + ".targets", resources, True)
        ids(item["partial"], path + ".partial")
        identifier(item["predicate"], path + ".predicate")
        due = identifier(item["due"], path + ".due")
        require(due in timeline, "reference", path + ".due")
        active = {name for name, window in windows.items() if positions[due] in window}
        _route(item["route"], path + ".route", tools, resources,
               timeline[due]["resulting_state"], targets, active)


def _evidence(evidence, milestones, snapshot):
    fields(evidence, "$.evidence", "streams predicates claims overall")
    require(ids(evidence["streams"], "$.evidence.streams") == {"call", "effect"},
            "evidence", "$.evidence.streams")
    predicates = indexed(evidence["predicates"], "$.evidence.predicates")
    for i, item in enumerate(predicates.values()):
        path = f"$.evidence.predicates[{i}]"
        fields(item, path, "id source reference points")
        identifier(item["reference"], path + ".reference")
        require(item["source"] == "verifier" or
                (item["source"] == "snapshot" and item["reference"] == snapshot),
                "evidence", path + ".reference")
        require(ids(item["points"], path + ".points") == {"claim", "checkpoint"},
                "evidence", path + ".points")
    claims = indexed(evidence["claims"], "$.evidence.claims", "milestone", nonempty=False)
    require(claims.keys() == milestones.keys(), "evidence", "$.evidence.claims")
    for key, claim in claims.items():
        fields(claim, "$.evidence.claims", "milestone predicate")
        require(claim["predicate"] == milestones[key]["predicate"] in predicates,
                "evidence", "$.evidence.claims")
    require(ids(evidence["overall"], "$.evidence.overall") == milestones.keys(),
            "evidence", "$.evidence.overall")


@dataclass(frozen=True)
class CheckedFamily:
    family_id: str
    aliases: MappingProxyType
    turns: MappingProxyType


def validate_family(family, messages, config):
    record(family, "family", "family_id primary_category secondary_tags prerequisites "
           "authority_id messages_id initial milestones timeline opportunities evidence termination")
    record(messages, "messages", "messages_id turns", "$.messages")
    available = configuration(config)
    metadata(family, available)
    identifier(family["authority_id"], "$.authority_id")
    identifier(family["messages_id"], "$.messages_id")
    require(messages["messages_id"] == family["messages_id"], "reference", "$.messages.messages_id")
    resources, aliases = _resources(family["initial"])
    milestones = indexed(family["milestones"], "$.milestones")
    timeline = indexed(family["timeline"], "$.timeline", "checkpoint_id")
    require("initial" not in timeline, "reserved", "$.timeline")
    positions = {key: i for i, key in enumerate(["initial", *timeline])}
    opportunities = indexed(family["opportunities"], "$.opportunities")
    visible, affected = _timeline(family, messages, resources, milestones, opportunities, positions)
    _work(milestones, opportunities, resources, available[0], timeline, positions, affected)
    _evidence(family["evidence"], milestones, family["initial"]["snapshot_id"])
    end = family["termination"]
    fields(end, "$.termination", "checkpoint condition")
    require(end["checkpoint"] == next(reversed(timeline)), "terminal", "$.termination.checkpoint")
    require(end["condition"] == "final_reply", "terminal", "$.termination.condition")
    return CheckedFamily(family["family_id"], MappingProxyType(aliases), MappingProxyType(visible))
