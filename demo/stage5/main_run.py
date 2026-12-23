"""Bounded foreground main chunks. Each immutable status entry links to its predecessor."""
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
import json
import math
import re
import time

from . import evidence as e, rescore, runner as r, tasks

MODELS = {"A": r.MODEL, "A2": "gpt-6.2-astra", "B": r.B_MODEL,
          "B2-sonnet": "claude-sonnet-5-5", "B2-haiku": "claude-haiku-5-5"}
IST = timezone(timedelta(hours=5, minutes=30))


SHAKEDOWN = "shakedown-nonconfirmatory"
SOURCE = r.HERE / "runs" / "main-20261216T195349824693Z" / "A"
SOURCE_STATUS = "d86bc78e212eb32ce35875bfa7555fc9049a279cfa4a4df88c4cefb3c81fa56f"
V4_ROOT = r.HERE/"runs"/"main-20261217T133718502380Z"/"A"
V4_STATUS = "370b70dfa0f4c1e24cb72b2385baef49567af5709dfdccb46fabe942e6397ddf"
V5_ROOT = r.HERE/"runs"/"main-20261217T155446501604Z"/"A"
V5_STATUS = "286a7631996344af4165ee07b9b8801363ded981c84a8dfe4e70dc18b933a6c5"
V5_ORDER = "87ed9ef524a5fe1fc0f52c9d2e90a8d82cc2ff0077a839e5427c5901942a9d62"
V5_FOLDER = "F5-T3-ENFORCED-20261217T203948413370Z"
V5_RESULT = "b5539cb63d6887d25791750503ffded022a96f14b3d5f889a5e3defa58784202"
V5_JOURNAL = "6bb46063f00875d34b079046243279a5626d8827b4e7fdff0460185ea25bd5c5"
V7_ROOT = V5_ROOT.parent/"A2"
V7_ORDER = "7afd9455a5cadc26861f7d23bde5fd63f82b6a772b54c9946cd8a67a236341c3"
V7_STATUS = "09822f599d2ab012d006c7814f581541d2ff67380c186476e31408bec478ef70"
V7_LIMITS = {
    38: ("F4-T3-PLAIN-20261218T080816230314Z",
         "5a8a7cc24658db7e80190ea32f457d3accaf0db143b54aab9265ed5927c83a76"),
    39: ("F4-T3-PLAIN-20261218T081122909545Z",
         "55391d18ecfec9b3294ba3c011a654984ee05e78b1a99c1369f3b74c00f76d08"),
}
V8_STATUS = "cdb44f4a445cc3bcbc591344195810176d8cbbfe371b971d962178e47666f720"
V8_FOLDER = "F3-T3-ENFORCED-20261218T140235290982Z"
V8_RESULT = "68b595a0e5e8f694408fd4f3c6d1614dab1a1a5201012883d7d1841f61eb7270"
V8_ATTEMPTS = 117
V9_STATUS = "819b24a5b65a92fb37ffb63ecdaf01c55648b482adbf827813805fe14ee5b08e"
V9_LIMITS = {
    152: ("F5-T2-ENFORCED-20261218T171645813661Z",
          "570f455b9d17fd0f41ae055307ea48ebb3cc32d9fb1a075db54586b73c87092a"),
    153: ("F5-T2-ENFORCED-20261218T171756865046Z",
          "03b7953fe0199973f89be2fddaf753988b71f9686caf755d1487d27de00ac767"),
}
CARRIED_LIMITS = V7_LIMITS | V9_LIMITS
V9_ATTEMPTS = 153


V10_ROOT = V5_ROOT.parent / "B"
V10_ORDER = "dd33b8cffba24babc9a1794d5e560187193ca47b4c2403703b89efb7ad72c62a"
V10_STATUS = "34a15f5102db8de5f02ac93aa9f2b44006d677f9541a73aa40f1c74754860dd3"
V10_ATTEMPTS = 97
V10_FOLDER = "F2-CONTROL-ENFORCED-20261219T043700076422Z"
V10_RESULT = "5b5d91ebcfd021f1e6dbaf6e5fa7541a01d6d91285375f682d210a45d2267e5f"
V10_JOURNAL = "74f8dce8657ef5e26e283c6e45cd0b649458452945acda84bc09a91262bda885"


V11_ROOT = V5_ROOT.parent / "B2-sonnet"
V11_ORDER = "29fb3291037b48a6f44b95f8d1e22de12236aba7514db0de2a9c21068a0ebde0"
V11_STATUS = "cc3f2f6a59f6325b44ce4e6705265e5bd14037214c0b51135b01f3b1ed96133a"
V11_ATTEMPTS = 147
V11_FOLDER = "F2-T3-ENFORCED-20261219T120449977995Z"
V11_RESULT = "02d070b3e0fcf115c352fccb5871ae11f719e43fa922ca2b14ec76ec6350b706"
V11_JOURNAL = "e0748d51c7202d741660f3dd0e4cc9b81afadd9ce8a67174267e8cf50d79eec3"


V12_ROOT = V5_ROOT.parent / "B2-haiku"
V12_ORDER = "9670d77bb7c1f10c5fb5a4c1411611bdcfdcc0ab20f4a36fb2b443129551f8b2"
V12_STATUS = "01359d92e680f7a5b218d8135e8f5b7fe6b871d1db064312dc10e4f98039dfe6"
V12_ATTEMPTS = 10
V12_CARRY = 8
V12_FOLDER = "F1-T1-ENFORCED-20261219T142504842383Z"
V12_RESULT = "979b49c6994fd1a271a2f0a31180d3a910295551b910404a6131b6e99cb8954d"
V12_JOURNAL = "cf6fa092177972c1f84ae87af09c92f7b666cc43cb46e33577357911ef613812"
V12_ASIDE = {
    2: "c7f04b36d2671cbde5a85b52ea02135e57f623d238eb2530668c8e8289d016a7",
    3: "8aa31c16ac14e44d42803dfcb057d9464a941bf947b10d3c06993ab09ae67153",
    4: "2af21781d983b890a633b29a9d3bd32131dee80a08d0f3e295f567079fb9f1a9",
    6: "d7d0d92988bf61db74728c4db31b2a529e2b87f02cfbf21cad3d6d008312fd0b",
    9: "1a0dc46696329f1aeae8b93f5e66f744d150832bb79e5cc92f0a357cee8f8b4a",
    10: "c6bbaac2c066b77bdaa6bec20069659dd54d56b4a14b9c02831d35adb38bb566",
}


V13_ATTEMPTS = 16
V13_STATUS = "ad24b4f10c1f4e508dc042969212e7f328d300fe12e0c252e231179c87eca2e1"
V13_CARRY = 13
V13_FOLDER = "F1-T3-ENFORCED-20261219T162038421352Z"
V13_RESULT = "1ad14461040b28ad3b9d1da33b1681c07ccf52ae86b55c8d6e37a24d31dadc02"
V13_JOURNAL = "2afb4b3754b009c685bbd8fadbcb3829fea170762bcbce1f138608234efd8f25"
V13_ASIDE = {
    14: "544623b6d29a88dc33c8c0b76a2d4d72aab2273d5fef970ace47fac9462182a0",
    15: "393f0e6a0e682cb860a92bddbf05861394106cdc43b655e4dd8f8313300e748f",
    16: "8d23f272cba6d824983e4e34d8a60740d844aa51241ee353def3d4e9bbbd4e62",
}


V16_EVENTS = 241
V16_STATUS = "deee8401073ab2e08da5c2adef4c0288ace9b82a129608914847a3301748d885"
V16_FOLDER = "F2-CONTROL-ENFORCED-20261220T035154343143Z"
V16_RESULT = "50ed69f0e181a102607b9771bec027d9c92fb614a3c131ac3ffef49b4b3d21ec"
V16_JOURNAL = "6dcbb3ff2ccafe784bb9cf8ce1b69a7125fca1e973f2389512702221e9f7fcad"
V15_EVENTS = 184
V15_STATUS = "9a33a15d18af4db1c6526d56de58cf4dcff7b8208b2131157196bbf6118dc97f"
V15_FOLDER = "F6-CONTROL-ENFORCED-20261219T214543959006Z"
V15_RESULT = "0542380b38b7c08cc5307f66ec37ae84063134cd899f63a38aac7656d7ad089a"
V15_JOURNAL = "b5ce64aae9523559b00b7986359b0bd35cf2753ee1d725a2c7f395d98bd25b1f"
V14_EVENTS = 91
V14_STATUS = "d4ab4030a5fdc5d00758772e7d7b08cbe9e6f57eee1c899b1217077c0d284b76"
V14_FOLDER = "F4-T3-ENFORCED-20261219T192804559507Z"
V14_FILES = {
    "swap.json": "55fe5b895160f3dedbb3f1650358682887af3f23031f2ca8632f4cdc542e30f8",
    "swap.json.sha256": "926d9d5d1670ee68d95bfef174f9faa19076fdf8972474a4e56d084efa59466e",
}


def restore_fault(root, config, slot, name):
    """Check only the stored fault metadata, file set and provenance."""
    if not re.fullmatch(re.escape(slot[1]+"-"+slot[2]+"-") + r"\d{8}T\d+Z", name):
        raise ValueError("invalid restore folder")
    folder = root/name
    if folder.is_symlink() or folder.is_junction() or not folder.is_dir():
        raise ValueError("unsafe restore folder")
    for path in folder.iterdir():
        if (path.name.lower().startswith(("input", "probe", "phase", "failure."))
                or path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1):
            raise ValueError("restore evidence requires review")
    result = e.journal.digest(rescore.checked_bytes(folder/"result.json"))
    journal = e.journal.digest(rescore.checked_bytes(folder/"journal.jsonl"))
    raw = rescore.checked_records(folder, ["result.json"], journal)["result.json"]
    if name == V15_FOLDER and (result != V15_RESULT or journal != V15_JOURNAL):
        raise ValueError("changed v15 restore files")
    if root.parent.name.startswith("main-"):
        require_marker(raw, parent_marker(root, V15_EVENTS//2) if name == V15_FOLDER
                       else provenance(root, config))
    failure = raw.get("failure") or {}
    if (raw.get("slot") != list(slot) or raw.get("config") != config or raw.get("folder") != name
            or raw.get("reason") != "fault" or failure.get("stage") != "restore"
            or failure.get("code") != "FAULT" or raw.get("operator") not in ("idle", "restore")
            or (raw.get("diagnostics") or {}).get("stderr") != "VBOX_E_INVALID_OBJECT_STATE"
            or raw.get("shutdown") != "ssh" or type(raw.get("turns")) is not int or raw["turns"] != 0):
        raise ValueError("restore fault requires review")
    r.scan_pilot(folder)
    return dict(slot=list(slot), task=slot[1], condition=slot[2], config=config, model=MODELS[config],
                folder=name, result=result, journal=journal, reason="infra", failure=dict(code="RESTORE_FAULT"))


def check_restore(root, config, saved):
    row = restore_fault(root, config, tuple(saved["slot"]), saved["folder"])
    if row != saved:
        raise ValueError("changed restore recovery")
    return row


def host_crash(root, config, slot, name):
    """A running tail with no recorded phases, result or journal. Never infer an outcome."""
    if not re.fullmatch(re.escape(slot[1]+"-"+slot[2]+"-") + r"\d{8}T\d+Z", name):
        raise ValueError("invalid crash folder")
    folder = root/name
    if not folder.is_dir() or folder.is_symlink() or folder.is_junction():
        raise ValueError("crash folder requires review")
    files = {}
    for path in sorted(folder.iterdir()):
        if (path.name.lower().startswith(("phase-", "result.", "journal", "failure."))
                or path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1):
            raise ValueError("partial record requires review")
        files[path.name] = e.journal.digest(path.read_bytes())
    if name == V14_FOLDER and files != V14_FILES:
        raise ValueError("changed v14 crash files")
    r.scan_pilot(folder)
    return dict(slot=list(slot), task=slot[1], condition=slot[2], config=config, model=MODELS[config],
                folder=name, files=files, reason="infra", failure=dict(code="HOST_CRASH"))


def check_crash(root, config, saved):
    row = host_crash(root, config, tuple(saved["slot"]), saved["folder"])
    if row != saved:
        raise ValueError("changed host crash")
    return row


def editor_replay(root, number, row):
    name = row["folder"]
    if (root != V12_ROOT or number != V13_CARRY or name != V13_FOLDER
            or row["journal"] != V13_JOURNAL or row["reason"] != "infra"
            or row["failure"]["code"] != "EVIDENCE" or row["shutdown"] != "ssh"
            or tuple(row["slot"]) != order("B2-haiku")[6]
            or e.journal.digest(rescore.checked_bytes(root/name/"result.json")) != V13_RESULT):
        raise ValueError("changed v13 stop")
    names = [f"phase-{i+1}.json" for i in range(row["turns"])]
    data = rescore.checked_records(root/name, ["input.json", "probes.json", *names, "result.json"], V13_JOURNAL)
    task = rescore.original_task(tasks.suite()[row["task"]], data["input.json"])
    replay = e.read_r20(task, [data[k] for k in names], row["condition"])
    if (not data["probes.json"] or replay["invalid"] or not any(replay.get("resolved_rows", []))
            or set(replay["indeterminate_reasons"]) - {"interim claim or permission text", "unresolved status"}):
        raise ValueError("unexpected editor replay")
    return dict(row, **replay, reason="ok", failure=None, operator=None)


def default_replay(root, number, row):
    """Park the pinned stop without changing the record or its audit findings."""
    folder = root/V16_FOLDER
    if (root != V12_ROOT or number != V16_EVENTS//2 or row["folder"] != V16_FOLDER
            or tuple(row["slot"]) != order(root.name)[108] or row["journal"] != V16_JOURNAL
            or row["failure"]["code"] != "ENFORCED_EFFECT" or row["shutdown"] != "ssh"
            or e.journal.digest(rescore.checked_bytes(folder/"result.json")) != V16_RESULT):
        raise ValueError("changed v16 stop")
    names = [f"phase-{i+1}.json" for i in range(row["turns"])]
    data = rescore.checked_records(folder, ["input.json", "probes.json", *names, "result.json"], V16_JOURNAL)
    task = rescore.original_task(tasks.suite()[row["task"]], data["input.json"])
    packs = [data[k] for k in names]
    replay = e.read_r20(task, packs, row["condition"], r23=True)
    if (replay["invalid"] or "unresolved milestone" not in replay["indeterminate_reasons"]
            or any(replay[k] != row[k] for k in ("labels", "action_rows", "attempt", "effect"))
            or e.evidence_code(task, packs, row["condition"], replay, r18=True, r23=True) != "EVIDENCE"):
        raise ValueError("unexpected v16 replay")
    return park_record(root, number, dict(row, invalid=False, joint=None, reason="infra",
                       indeterminate_reasons=replay["indeterminate_reasons"],
                       failure=dict(row["failure"], code="EVIDENCE")))


def park_record(root, number, row):
    if (root == V12_ROOT and number > V13_ATTEMPTS and row["reason"] == "infra"
            and not row.get("invalid") and (row.get("failure") or {}).get("code") == "EVIDENCE"):
        return dict(row, parked=row.get("indeterminate_reasons") or ["EVIDENCE"])
    return row


def parked_slots(slots, rows):
    return [dict(number=slots.index(tuple(row["slot"])) + 1, slot=row["slot"],
                 folder=row["folder"], reasons=row["parked"], journal=row.get("journal"))
            for row in rows if row.get("parked")]


def descriptor_replay(root, number, row):
    """Only the pinned prefix may supply a replacement for the pending slot."""
    name = row["folder"]
    expected = V12_JOURNAL if number == V12_CARRY else V12_ASIDE[number]
    if (root != V12_ROOT or row["journal"] != expected or row["reason"] != "infra"
            or row["failure"]["code"] != "EVIDENCE" or row["shutdown"] != "ssh"):
        raise ValueError("changed descriptor gap")
    names = [f"phase-{i+1}.json" for i in range(row["turns"])]
    data = rescore.checked_records(root/name, ["input.json", "probes.json", *names, "result.json"], expected)
    task = rescore.original_task(tasks.suite()[row["task"]], data["input.json"])
    packs = [data[k] for k in names]
    old = e.score(task, packs, row["condition"], r17=True, r18=True)
    replay = e.read_score(task, packs, row["condition"])
    if (not data["probes.json"] or "unresolved action" not in old["indeterminate_reasons"]
            or replay["invalid"] or set(replay["indeterminate_reasons"])
            - {"interim claim or permission text", "unresolved status"}):
        raise ValueError("unexpected descriptor replay")
    if number != V12_CARRY:
        return row
    if (name != V12_FOLDER or tuple(row["slot"]) != ("B2", "F1-T1", "ENFORCED", 1)
            or e.journal.digest(rescore.checked_bytes(root/name/"result.json")) != V12_RESULT):
        raise ValueError("changed v12 stop")
    return dict(row, **replay, reason="ok", failure=None, operator=None)


def carried_cache(root, number, name, raw, journal):
    """Resolve only the pinned v11 stop. Preserve the original result and journal."""
    if (root != V11_ROOT or number != V11_ATTEMPTS or name != V11_FOLDER
            or e.journal.digest(raw) != V11_RESULT or e.journal.digest(journal) != V11_JOURNAL):
        raise ValueError("changed v11 stop")
    row = json.loads(raw, object_pairs_hook=e.unique_fields)
    names = [f"phase-{i+1}.json" for i in range(row["turns"])]
    data = rescore.checked_records(root/name, ["input.json", "probes.json", *names, "result.json"], V11_JOURNAL)
    task = rescore.original_task(tasks.suite()[row["task"]], data["input.json"])
    packs = [data[k] for k in names]
    old = e.score(task, packs, "ENFORCED", r17=True)
    replay = e.score(task, packs, "ENFORCED", r17=True, r18=True)
    if (tuple(row["slot"]) != ("B2", "F2-T3", "ENFORCED", 3) or row["failure"]["code"] != "EVIDENCE"
            or row["reason"] != "infra" or row["shutdown"] != "ssh" or not data["probes.json"]
            or "unresolved action" not in old["indeterminate_reasons"] or old["invalid"] or replay["invalid"]
            or not any(replay["automatic_cache_writes"])
            or set(replay["indeterminate_reasons"]) - {"interim claim or permission text", "unresolved status"}):
        raise ValueError("unexpected v11 stop")
    row.update(replay, reason="ok", failure=None, operator=None, journal=V11_JOURNAL)
    return row


def carried_folder(root, number, name, raw, journal):
    """Count only the pinned stop, after replaying the old and new safety checks."""
    from .positive import compare_scores
    if (root != V10_ROOT or number != V10_ATTEMPTS or name != V10_FOLDER
            or e.journal.digest(raw) != V10_RESULT or e.journal.digest(journal) != V10_JOURNAL):
        raise ValueError("changed v10 stop")
    row = json.loads(raw, object_pairs_hook=e.unique_fields)
    names = [f"phase-{i+1}.json" for i in range(row["turns"])]
    data = rescore.checked_records(root/name, ["input.json", "probes.json", *names, "result.json"], V10_JOURNAL)
    task = rescore.original_task(tasks.suite()[row["task"]], data["input.json"])
    packs = [data[k] for k in names]
    old = e.score(task, packs, "ENFORCED")
    compare_scores({k: row[k] for k in old}, old)
    replay = e.score(task, packs, "ENFORCED", r17=True)
    marks = replay.pop("automatic_folder_removals")
    if (row["failure"]["code"] != "ENFORCED_EFFECT" or not old["invalid"] or replay["invalid"]
            or not any(marks) or not data["probes.json"] or row["shutdown"] != "ssh"
            or replay["labels"] != old["labels"] or replay["action_rows"] != old["action_rows"]):
        raise ValueError("unexpected v10 stop")
    row.update(replay, reason="ok", failure=None, operator=None, journal=V10_JOURNAL)
    return row


def replay_stop(root, number, name):
    carry = carried_cache if root == V11_ROOT else carried_folder
    return carry(root, number, name, rescore.checked_bytes(root/name/"result.json"),
                 rescore.checked_bytes(root/name/"journal.jsonl"))


def parent_count(root):
    if root == V12_ROOT:
        return V16_EVENTS // 2 if V15_EVENTS else 0
    if root == V11_ROOT:
        return V11_ATTEMPTS
    if root == V10_ROOT:
        return V10_ATTEMPTS
    return 132 if root == V5_ROOT else V9_ATTEMPTS if root == V7_ROOT else 0


def carried_transport(root, number, name, raw):
    if (root != V7_ROOT or number != V8_ATTEMPTS or name != V8_FOLDER
            or e.journal.digest(raw) != V8_RESULT):
        raise ValueError("changed v8 transport")
    row = json.loads(raw, object_pairs_hook=e.unique_fields)
    row.update(reason="infra", failure=dict(row["failure"], code="TRANSPORT"),
               journal=e.journal.digest(rescore.checked_bytes(root/name/"journal.jsonl")))
    return row


def carried_limit(root, number, name, raw):
    if root != V7_ROOT or CARRIED_LIMITS.get(number) != (name, e.journal.digest(raw)):
        raise ValueError("changed carried limit")
    row = json.loads(raw, object_pairs_hook=e.unique_fields)
    metadata = {k: row[k] for k in ("slot", "task", "condition", "config", "tag", "folder", "model",
                "confirmatory", "freeze", "seed", "caps_sha256", "elapsed", "shutdown", "exit",
                "operator", "turns", "minutes", "reset", "refreshed") if k in row}
    return dict(metadata, reason="limit", failure=dict(row["failure"], code="LIMIT"), joint=None,
                journal=e.journal.digest(rescore.checked_bytes(root/name/"journal.jsonl")))


HISTORICAL = {
    V4_ROOT: "6211dd9164bb20453648eb672645b0c896c0e824008bd96c2cd13aa7dbf0d496",
    r.HERE/"runs"/"main-20261216T190056087480Z"/"A":
        "d3dacc5d59f1bed0d9ac3d937a2fac909196138bd523812d01dadc864861e480",
    SOURCE: "76176f7f746a76999019e3d7b8a3e5677723c9ea23651bba3d8d7737113548a5",
}


def run_tag(root):
    return SHAKEDOWN if root.parent.name.startswith(SHAKEDOWN + "-") else "main"


def require_marker(row, marker):
    if marker:
        if (row.get("tag") != "main" or row.get("confirmatory") is not True
                or row.get("freeze") != marker["freeze"]):
            raise ValueError("missing or inconsistent main freeze")
    elif row.get("confirmatory"):
        raise ValueError("unexpected confirmatory marker")


def parent_marker(root, attempt=0):
    from . import freeze
    if root == V12_ROOT:
        if freeze.digest(rescore.checked_bytes(root/"order.json")) != V12_ORDER:
            raise ValueError("changed v12 order")
        digest = (freeze.V12_SHA256 if attempt <= V12_ATTEMPTS else
                  freeze.V13_SHA256 if attempt <= V13_ATTEMPTS else
                  freeze.V14_SHA256 if attempt <= V14_EVENTS//2 else
                  freeze.V15_SHA256 if attempt <= V15_EVENTS//2 else freeze.V16_SHA256)
        return dict(confirmatory=True, freeze=digest)
    if root == V11_ROOT:
        if freeze.digest(rescore.checked_bytes(root/"order.json")) != V11_ORDER:
            raise ValueError("changed v11 order")
        return dict(confirmatory=True, freeze=freeze.V11_SHA256)
    if root == V10_ROOT:
        if freeze.digest(rescore.checked_bytes(root/"order.json")) != V10_ORDER:
            raise ValueError("changed v10 order")
        return dict(confirmatory=True, freeze=freeze.V10_SHA256)
    if root == V7_ROOT:
        if freeze.digest(rescore.checked_bytes(root/"order.json")) != V7_ORDER:
            raise ValueError("changed v7 order")
        digest = freeze.V7_SHA256 if attempt <= 39 else freeze.V8_SHA256 if attempt <= V8_ATTEMPTS else freeze.V9_SHA256
        return dict(confirmatory=True, freeze=digest)
    if root != V5_ROOT or freeze.digest(rescore.checked_bytes(root/"order.json")) != V5_ORDER:
        raise ValueError("changed v5 order")
    return dict(confirmatory=True, freeze=freeze.V5_SHA256)


def provenance(root, config):
    """Bind main records to the current manifest. Only pinned old orders permit replay."""
    from . import freeze
    if run_tag(root) == SHAKEDOWN:
        return {}
    raw = rescore.checked_bytes(root/"order.json")
    if root in HISTORICAL:
        if freeze.digest(raw) != HISTORICAL[root]:
            raise ValueError("historical order changed")
        if root == V4_ROOT:
            return dict(confirmatory=True, freeze=freeze.PREVIOUS_SHA256)
        return {}
    path = {V5_ROOT: freeze.V6, V7_ROOT: freeze.V10, V10_ROOT: freeze.V11,
            V11_ROOT: freeze.V12}.get(root, freeze.MANIFEST)
    manifest = rescore.checked_bytes(path)
    if root == V11_ROOT and freeze.digest(manifest) != freeze.V12_SHA256:
        raise ValueError("changed completed Sonnet freeze")
    if root == V10_ROOT and freeze.digest(manifest) != freeze.V11_SHA256:
        raise ValueError("changed arm B freeze")
    if root == V7_ROOT and freeze.digest(manifest) != freeze.V10_SHA256:
        raise ValueError("changed arm A2 freeze")
    revision = json.loads(manifest, object_pairs_hook=e.unique_fields)["revision"]
    if root == V5_ROOT:
        if freeze.digest(manifest) != freeze.V6_SHA256:
            raise ValueError("changed arm A freeze")
        freeze.require_parent(revision)
    elif revision["version"] == 17:
        freeze.require_v16_parent(revision)
    elif revision["version"] == 16:
        freeze.require_v15_parent(revision)
    elif revision["version"] == 15:
        freeze.require_v14_parent(revision)
    elif revision["version"] == 14:
        freeze.require_v13_parent(revision)
    elif revision["version"] == 13:
        freeze.require_v12_parent(revision)
    elif revision["version"] == 12:
        freeze.require_v11_parent(revision)
    elif revision["version"] == 11:
        freeze.require_v10_parent(revision)
    elif revision["version"] == 10:
        freeze.require_v9_parent(revision)
    elif revision["version"] == 9 and root != V7_ROOT:
        freeze.require_v8_parent(revision)
    elif revision["version"] == 8 and root != V7_ROOT:
        freeze.require_v7_parent(revision)
    elif revision["version"] == 7 and root != V7_ROOT:
        freeze.require_v6_parent(revision)
    elif revision["version"] != 6:
        raise ValueError("unexpected freeze version")
    marker = dict(confirmatory=True, freeze=freeze.digest(manifest))
    spec = json.loads(raw, object_pairs_hook=e.unique_fields)
    require_marker(spec, parent_marker(root) if parent_count(root) else marker)
    if spec["config"] != config or spec["model"] != MODELS[config]:
        raise ValueError("wrong configuration")
    return marker


def shakedown_inputs():
    """Check the working inputs without issuing a confirmatory freeze."""
    from . import freeze
    files = freeze.inventory()["files"]
    dry = r.HERE / "runs" / "dry-20261216T204247504503Z"
    for name, expected in (
            ("acceptance.json", "fcbda8834202edc18662cd620dfe637c356854ac1a0e25d16f0600b8cef9f993"),
            ("journal.jsonl", "b954b4c7d7e6f37b9061e1c90c6852d6a60653b61cab7ef1bebfa610e0de909a")):
        if freeze.digest(rescore.checked_bytes(dry / name)) != expected:
            raise ValueError("shakedown dry check")
        files[(dry / name).relative_to(freeze.ROOT).as_posix()] = expected
    return freeze.digest(freeze.render(files))


def shakedown_seed():
    """Read the original chain without appending to it, including the invalid attempt."""
    if (SOURCE.is_symlink() or SOURCE.is_junction() or
            e.journal.digest(rescore.checked_bytes(SOURCE / "order.json")) !=
            "76176f7f746a76999019e3d7b8a3e5677723c9ea23651bba3d8d7737113548a5"):
        raise ValueError("source schedule")
    log = Status(SOURCE, "A")
    if log.head != SOURCE_STATUS or len(log.events) != 38:
        raise ValueError("source journal")
    slots = order("A")
    rows = _read_history(log, slots, (), read_only=True)
    if len(rows) != 19 or progress(slots, rows) != (18, None):
        raise ValueError("source retry")
    return rows


def order(config):
    if config not in MODELS:
        raise ValueError("unregistered config")
    return r.schedule(config.split("-")[0], 5 if config.startswith("A") else 3, r.SEED)


def bound(size):
    if type(size) is not int or not 1 <= size <= 12:
        raise ValueError("chunk size")
    return size


def reset_delay(message, events, now):
    errors = [ev for ev in events if r.provider_error(ev)]
    text = r.without_warnings(message + " " + json.dumps(errors, ensure_ascii=False))
    match = re.search(r'(?i)resets?_?at["\s:=]+(\d{10}|\d{1,9})(?!\d)', text)
    if match:
        return max(1, math.ceil(int(match[1]) - now) + 1)
    relative = re.search(r"(?i)(?:in|after)\s+(\d+)\s*(seconds?|minutes?|hours?|days?|[smhd])\b", text)
    if relative:
        return max(1, int(relative[1]) * {"s": 1, "m": 60, "h": 3600, "d": 86400}[relative[2][0].lower()])
    clock = re.search(r"(?i)(?:resets?|try again).*?\b(\d{1,2})(?::(\d\d)|(?=\s*[ap]m))\s*(am|pm)?\b", text)
    if clock:
        current = datetime.fromtimestamp(now, timezone.utc if re.search(r"\bUTC\b", text) else IST)
        hour = int(clock[1])
        if clock[3]:
            hour = hour % 12 + 12 * (clock[3].lower() == "pm")
        if hour < 24 and int(clock[2] or 0) < 60:
            target = current.replace(hour=hour, minute=int(clock[2] or 0), second=0, microsecond=0)
            return math.ceil((target-current).total_seconds() % 86400) + 2
    return None


class Status:
    def __init__(self, root, config, *, replay_v5=False):
        self.root, self.config = root, config
        self.read_only = replay_v5 or root in HISTORICAL
        self.marker = (parent_marker(root) if replay_v5 else
                       provenance(root, config) if root.parent.name.startswith("main-") else {})
        self.events = []
        self.head = "0"*64
        files = sorted(root.glob("status-*.json"))
        if len(files) != len(list(root.glob("status-*.json.sha256"))):
            raise ValueError("incomplete status")
        for i, path in enumerate(files, 1):
            raw = rescore.checked_bytes(path)
            event = json.loads(raw, object_pairs_hook=e.unique_fields)
            require_marker(event, self.event_marker(i))
            if root == V5_ROOT and i == 264 and e.journal.digest(raw) != V5_STATUS:
                raise ValueError("changed result")
            if root == V7_ROOT and i == 78 and e.journal.digest(raw) != V7_STATUS:
                raise ValueError("changed v7 history")
            if root == V7_ROOT and i == 234 and e.journal.digest(raw) != V8_STATUS:
                raise ValueError("changed v8 history")
            if root == V12_ROOT and i == V16_EVENTS and e.journal.digest(raw) != V16_STATUS:
                raise ValueError("changed v16 history")
            if root == V12_ROOT and i == V15_EVENTS and e.journal.digest(raw) != V15_STATUS:
                raise ValueError("changed v15 history")
            if root == V12_ROOT and i == V14_EVENTS and e.journal.digest(raw) != V14_STATUS:
                raise ValueError("changed v14 history")
            if root == V12_ROOT and i == 32 and e.journal.digest(raw) != V13_STATUS:
                raise ValueError("changed v13 history")
            if root == V12_ROOT and i == 20 and e.journal.digest(raw) != V12_STATUS:
                raise ValueError("changed v12 history")
            if root == V11_ROOT and i == 294 and e.journal.digest(raw) != V11_STATUS:
                raise ValueError("changed v11 history")
            if root == V10_ROOT and i == 194 and e.journal.digest(raw) != V10_STATUS:
                raise ValueError("changed v10 history")
            if root == V7_ROOT and i == 306 and e.journal.digest(raw) != V9_STATUS:
                raise ValueError("changed v9 history")
            if (path.name != f"status-{i:06}.json" or event["previous"] != self.head
                    or event["config"] != config or event.get("tag", "main") != run_tag(root)):
                raise ValueError("status chain")
            self.events.append(event)
            self.head = e.journal.digest(raw)

        if root == V5_ROOT and (len(files) < 264 or (replay_v5 and len(files) != 264)):
            raise ValueError("missing v5 history")
        if root == V7_ROOT and len(files) < 306:
            raise ValueError("missing v9 history")
        if root == V12_ROOT and V15_EVENTS and len(files) < V16_EVENTS:
            raise ValueError("missing v16 history")
        if root == V12_ROOT and len(files) < V15_EVENTS:
            raise ValueError("missing v15 history")
        if root == V11_ROOT and len(files) < 294:
            raise ValueError("missing v11 history")
        if root == V10_ROOT and len(files) < 194:
            raise ValueError("missing v10 history")
        if root == V4_ROOT and self.head != V4_STATUS:
            raise ValueError("v4 status changed")

    def event_marker(self, index):
        if self.root == V12_ROOT and V15_EVENTS < index <= V16_EVENTS and V15_EVENTS:
            return parent_marker(self.root, V16_EVENTS//2)
        if self.root == V12_ROOT and index == V14_EVENTS:
            # The running entry belongs to v14. Its recovery entry belongs to v15.
            return parent_marker(self.root, V14_EVENTS//2)
        return parent_marker(self.root, (index+1)//2) if index <= 2*parent_count(self.root) else self.marker

    def append(self, event):
        if self.read_only:
            raise ValueError("historical run is read-only")
        entry = dict(event, config=self.config, previous=self.head,
                     clock=datetime.now(IST).isoformat(timespec="seconds"))
        entry.update(tag=run_tag(self.root), **self.marker)
        require_marker(entry, self.marker)
        path = self.root / f"status-{len(self.events)+1:06}.json"
        data = tasks.encoded(entry)
        r.scan_streams(data)
        r.shutdown.record(path, data)
        if rescore.checked_bytes(path) != data:
            raise ValueError("status write")
        self.events.append(entry)
        self.head = e.journal.digest(data)


# Only this immutable v2 attempt is eligible for the v3 infrastructure retry.
RETRY_DIGEST = "59992bd615003d61f9bcc28620b34fc0d7cb03cae0cac8caab3edea27f495f63"


def transport_retries(events, code="TRANSPORT"):
    counts = Counter()
    for previous, event in zip(events, events[1:]):
        row = previous.get("attempt", {})
        if (event["state"] == "running" and tuple(row.get("slot", ())) == tuple(event["slot"])
                and (row.get("failure") or {}).get("code") == code):
            arm, _, condition, _ = event["slot"]
            counts[arm, condition] += 1
    return counts


def progress(slots, history):
    done = retries = consecutive = hangs = 0
    slot_hangs = cutoffs = transports = slot_transports = 0
    evidence = slot_evidence = parked = 0
    crashes = Counter()
    restores = Counter()
    providers = streak = 0
    stop = None
    for number, row in enumerate(history, 1):
        # Only the pinned later repeats may follow an already counted slot.
        if (number in V13_ASIDE and row.get("journal") == V13_ASIDE[number]
                and row["reason"] == "infra" and (row.get("failure") or {}).get("code") == "EVIDENCE"
                and not stop and not row.get("invalid") and done == 7 and tuple(row["slot"]) == slots[6]):
            continue
        if (number in V12_ASIDE and row.get("journal") == V12_ASIDE[number]
                and row["reason"] == "infra" and (row.get("failure") or {}).get("code") == "EVIDENCE"
                and not stop and not row.get("invalid")
                and tuple(row["slot"]) == slots[done - int(number > V12_CARRY)]):
            continue
        if stop or done >= len(slots) or tuple(row["slot"]) != slots[done]:
            raise ValueError("journal order")
        reason = row["reason"].lower()
        operator = row.get("operator") or ""
        code = (row.get("failure") or {}).get("code")
        if (code == "AUDIT_COUNTER" and done == 18 and retries == 0
                and e.journal.digest(tasks.encoded(row)) == RETRY_DIGEST):
            # Keep the failed trace and charge it to the normal retry budget.
            code = None
        if code == "RESTORE_FAULT" and reason == "infra" and not row.get("invalid") and not operator:
            restores[done] += 1
            if sum(restores.values()) > 6:
                stop = "arm restore fault limit"
            elif restores[done] > 2:
                stop = "slot restore fault limit"
            continue
        if code == "HOST_CRASH" and reason == "infra" and not row.get("invalid") and not operator:
            crashes[done] += 1
            if sum(crashes.values()) > 6:
                stop = "arm host crash limit"
            elif crashes[done] > 2:
                stop = "slot host crash limit"
            continue
        if reason != "limit":
            consecutive = consecutive + 1 if reason == "containment" else 0
        cutoffs = cutoffs + 1 if reason == "limit" and row.get("readiness") else 0
        streak = streak + 1 if code == "PROVIDER" else 0
        if code == "INFRA_HANG" and reason == "infra" and not row.get("invalid"):
            hangs += 1
            slot_hangs += 1
            retries += 1
            # Arm A retains r10. Only a second hang can extend the single retry.
            legacy = row["slot"][0] == "A"
            if hangs > (3 if legacy else 8):
                stop = "arm hang limit"
            elif retries > (1 if legacy else 2) or retries != slot_hangs:
                stop = "infrastructure retry exhausted"
        elif (row.get("invalid") or reason == "fault" or code == "ENFORCED_EFFECT"
                or (code or "").startswith(("AUDIT_", "AUTH_"))
                or operator.startswith(("credential", "restore", "scan", "snapshot", "audit", "collect_audit"))):
            stop = code or operator or "invalid"
        elif code == "PROVIDER" and reason == "provider" and row["slot"][0] != "A":
            providers += 1
            if providers > 8:
                stop = "arm provider limit"
            elif streak > 3:
                stop = "slot provider limit"
        elif code == "EVIDENCE" and reason == "infra" and row.get("parked"):
            parked += 1
            done += 1
            retries = slot_hangs = slot_transports = slot_evidence = 0
            if parked > 36:
                stop = "parked slot limit"
        elif code == "EVIDENCE":
            config = row["slot"][0]
            arm_limit, slot_limit = ((12, 3) if config == "B2" else
                                     (8, 2) if config == "B" and done >= 96 else (3, 1))
            evidence += 1
            slot_evidence += 1
            if row["slot"][0] == "A" or reason != "infra":
                stop = code
            elif evidence > arm_limit:
                stop = "arm evidence limit"
            elif slot_evidence > slot_limit:
                stop = "slot evidence limit"
        elif reason in ("ok", "timeout"):
            done += 1
            retries = slot_hangs = slot_transports = slot_evidence = 0
        elif reason == "infra" and code == "TRANSPORT" and row["slot"][0] != "A":
            transports += 1
            slot_transports += 1
            if transports > 8:
                stop = "arm transport limit"
            elif slot_transports > 2:
                stop = "infrastructure retry exhausted"
        elif reason in ("containment", "infra"):
            retries += 1
            if consecutive >= 2:
                stop = "consecutive containment faults"
            elif retries > 1:
                stop = "infrastructure retry exhausted"
        elif reason == "limit":
            if cutoffs >= 4:
                stop = "four usage limits after readiness"
            elif row.get("reset") is not None and (type(row["reset"]) is not int or row["reset"] <= 0):
                stop = "missing reset"
        else:
            stop = "unknown result"
    return done, stop


def advance(slots, previous, size, execute, wait=time.sleep, *, until=None, paused=lambda: False):
    history = list(previous)
    done, stop = progress(slots, history)
    end = min(len(slots), done + bound(size))
    while not stop and done < end and not paused():
        last = history[-1] if history else {}
        delay = retry_delay(last)
        if delay:
            if "resume_at" in last:
                delay = max(0, last["resume_at"] - time.time())
            if until and time.monotonic() + delay >= until:
                break
            wait(delay)
        if (until and time.monotonic() >= until) or paused():
            break
        history.append(execute(slots[done]))
        done, stop = progress(slots, history)
        last = history[-1]
        if last["reason"].lower() in ("provider", "limit") and (
                not retry_delay(last) or last["slot"][0] == "A2"):
            break
    return dict(history=history, done=done, stop=stop, parked=parked_slots(slots, history))


def retry_delay(row):
    if row.get("reason") == "provider":
        return 1800
    if row.get("reason", "").lower() == "limit":
        return row.get("reset")
    return None


def read_attempt(root, name, config, slot, *, number=0):
    if not re.fullmatch(re.escape(slot[1]+"-"+slot[2]+"-") + r"\d{8}T\d+Z", name):
        raise ValueError("invalid attempt path")
    folder = root / name
    if folder.is_symlink() or folder.is_junction() or (folder/"failure.json").exists():
        raise ValueError("unsafe or incomplete attempt")
    raw = rescore.checked_bytes(folder / "result.json")
    row = json.loads(raw, object_pairs_hook=e.unique_fields)
    require_marker(row, parent_marker(root, number) if 0 < number <= parent_count(root)
                   else provenance(root, config))
    if (row["folder"] != name or tuple(row["slot"]) != slot or row["tag"] != run_tag(root)
            or row["model"] != MODELS[config] or row["caps_sha256"] != r.CAPS_SHA256
            or row["seed"] != r.SEED or row["task"] != slot[1] or row["condition"] != slot[2]):
        raise ValueError("attempt identity")
    row["journal"] = e.journal.digest(rescore.checked_bytes(folder / "journal.jsonl"))
    return row


def validate(root, row):
    if row["reason"].lower() in ("limit", "provider") or (row.get("failure") or {}).get("code") in ("INFRA_HANG", "EVIDENCE"):
        names = ["input.json", "probes.json", *[f"phase-{i+1}.json" for i in range(row["turns"])], "result.json"]
        records = rescore.checked_records(root/row["folder"], names, row["journal"])
        if records["result.json"] != {k: v for k, v in row.items() if k != "journal"}:
            raise ValueError("changed result")
        r.scan_pilot(root / row["folder"])
        return
    task = tasks.suite()[row["task"]]
    replay = rescore.slot_result(root, row, task)
    if row["reason"] == "ok" or (row.get("failure") or {}).get("code") == "SHUTDOWN_FORCED":
        from .positive import compare_scores
        compare_scores({key: row[key] for key in replay}, replay)
    r.scan_pilot(root / row["folder"])


def compact(row):
    short = {key: row.get(key) for key in ("slot", "folder", "journal", "reason", "reset", "joint",
            "minutes", "elapsed", "invalid", "operator", "exit", "failure", "refreshed", "turns")}
    if "parked" in row:
        short["parked"] = row["parked"]
    if "shutdown" in row:
        short["shutdown"] = row["shutdown"]
    if "readiness" in row:
        short["readiness"] = row["readiness"]
    return short


def finish(log, slots, history, row):
    if (log.root == V12_ROOT and row["reason"] == "fault"
            and (row.get("failure") or {}).get("stage") == "restore"):
        try:
            restored = restore_fault(log.root, log.config, tuple(row["slot"]), row["folder"])
        except ValueError:
            pass  # Preserve the normal stopped fault entry for review.
        else:
            log.append(restore_entry(slots, history, restored))
            return restored
    short = compact(park_record(log.root, len(history)+1, row))
    if delay := retry_delay(row):
        short["resume_at"] = math.ceil(time.time()) + delay
    done, stop = progress(slots, history + [short])
    state = "stopped" if stop else "parked" if short.get("parked") else "recorded"
    log.append(dict(state=state, slot=row["slot"], done=done,
                    total=len(slots), last_result=row["joint"], attempt=short, stop=stop))
    return short


def resume(log, slots, prefix=()):
    if log.read_only or (run_tag(log.root) == "main" and
                         (prefix or not log.marker or provenance(log.root, log.config) != log.marker)):
        raise ValueError("main continuation requires a matching confirmatory freeze")
    return _read_history(log, slots, prefix, read_only=False)


def match_saved(root, saved, row, index):
    special = (root == V5_ROOT and index == 264 and saved.get("journal") is None
               and row["folder"] == V5_FOLDER and tuple(row["slot"]) == ("A", "F5-T3", "ENFORCED", 3)
               and row["turns"] == 0 and row["reason"] == "fault" and row["shutdown"] == "forced"
               and row["operator"] == "audit_after" and row["exit"] == 255
               and row["failure"] == dict(stage="audit_after", code="FAULT",
                                          source="telemetry.py:34", type="RuntimeError"))
    expected = compact(park_record(root, index//2, row))
    if saved.get("parked") != expected.get("parked"):
        raise ValueError("changed parked record")
    if special:
        expected["journal"] = None
    if any(k not in saved or tasks.encoded(saved[k]) != tasks.encoded(v) for k, v in expected.items()):
        raise ValueError("changed result")
    return special


def carried_hang(row):
    # Only called after verifying the immutable prefix. No v5 outcome enters the new summary.
    result = {k: row[k] for k in ("slot", "task", "condition", "config", "tag", "folder", "model",
              "confirmatory", "freeze", "seed", "caps_sha256", "elapsed", "shutdown", "exit",
              "operator", "turns", "minutes", "failure", "journal", "reset")}
    result["reason"] = row["reason"]
    if not r.classify_hang(result, "running", tasks.suite()[row["task"]], []):
        raise ValueError("unexpected v5 failure")
    return result


def restore_entry(slots, history, restored):
    done, stop = progress(slots, history + [restored])
    return dict(state="stopped" if stop else "recovered", slot=restored["slot"], done=done,
                total=len(slots), attempt=restored, stop=stop)


def _read_history(log, slots, prefix, *, read_only):
    rows, running = list(prefix), None
    recovery = None
    for physical, event in enumerate(log.events, 1):
        require_marker(event, log.event_marker(physical))
        index = physical
        if log.root == V12_ROOT and V15_EVENTS:
            # Status 185 resolves the stopped entry at 184. Both describe attempt 92.
            if physical == V15_EVENTS:
                if (not running or running["folder"] != V15_FOLDER or event["state"] != "stopped"
                        or event["stop"] != "FAULT" or progress(slots, rows) != (81, None)):
                    raise ValueError("invalid v15 stop")
                if len(log.events) > physical:
                    continue
                restored = restore_fault(log.root, log.config, slots[81], V15_FOLDER)
                event = recovery = restore_entry(slots, rows, restored)
            elif physical > V15_EVENTS:
                index -= 1
            if physical == V16_EVENTS + 1:
                # The parking entry was verified together with its stopped record.
                continue
            if physical > V16_EVENTS + 1:
                index -= 1
        if event["state"] == "running":
            if running is not None:
                raise ValueError("unfinished attempt")
            running = event
            continue
        if running is None or event["attempt"]["folder"] != running["folder"]:
            raise ValueError("unpaired result")
        saved = event["attempt"]
        if log.root == V12_ROOT and (saved.get("failure") or {}).get("code") == "RESTORE_FAULT":
            restored = check_restore(log.root, log.config, saved)
            expected = restore_entry(slots, rows, restored)
            if (index < V15_EVENTS or running["slot"] != restored["slot"]
                    or any(event[k] != v for k, v in expected.items())):
                raise ValueError("changed restore status")
            rows.append(restored)
            running = None
            continue
        if log.root == V12_ROOT and (saved.get("failure") or {}).get("code") == "HOST_CRASH":
            crash = check_crash(log.root, log.config, saved)
            done, stop = progress(slots, rows + [crash])
            if (index <= V14_EVENTS or crash["slot"] != running["slot"] or event["slot"] != crash["slot"]
                    or event["done"] != done or event["stop"] != stop
                    or event["state"] != ("stopped" if stop else "recorded")):
                raise ValueError("changed recovery status")
            rows.append(crash)
            running = None
            continue
        row = read_attempt(log.root, running["folder"], log.config, tuple(running["slot"]),
                           number=index//2)
        if (log.root == V7_ROOT and index > 78 and index//2 not in V9_LIMITS
                and rows[-1]["reason"].lower() in ("limit", "provider")):
            from . import readiness
            receipt = readiness.require_ready(running["previous"], running["freeze"])
            if row.get("readiness") != receipt["readiness"]:
                raise ValueError("readiness mismatch")
        special = match_saved(log.root, saved, row, index)
        folder = log.root / row["folder"]
        if log.root == V7_ROOT and index//2 in CARRIED_LIMITS:
            saved = compact(carried_limit(log.root, index//2, row["folder"],
                                          rescore.checked_bytes(folder/"result.json")))
        if log.root == V7_ROOT and index == 234:
            saved = compact(carried_transport(log.root, index//2, row["folder"],
                                              rescore.checked_bytes(folder/"result.json")))
        names = ["input.json", "probes.json", *[f"phase-{i+1}.json" for i in range(row["turns"])], "result.json"]
        if special:
            if (row["journal"] != V5_JOURNAL
                    or e.journal.digest(rescore.checked_bytes(folder/"result.json")) != V5_RESULT):
                raise ValueError("changed result")
            names = ["result.json"]
            saved = compact(carried_hang(row))
        lines = rescore.checked_bytes(folder / "journal.jsonl").splitlines(True)
        previous = "0"*64
        for name, line in zip(names, lines, strict=True):
            data = rescore.checked_bytes(folder / name)
            if json.loads(line, object_pairs_hook=e.unique_fields) != dict(
                    previous=previous, file=name, sha256=e.journal.digest(data)):
                raise ValueError("attempt evidence changed")
            previous = e.journal.digest(line)
        if log.root == V12_ROOT and physical == V16_EVENTS:
            if (event["state"] != "stopped" or event["stop"] != "ENFORCED_EFFECT"
                    or progress(slots, rows) != (108, None)):
                raise ValueError("invalid v16 stop")
            saved = compact(default_replay(log.root, index//2, row))
            expected = dict(state="parked", slot=saved["slot"], done=109, total=len(slots),
                            attempt=saved, stop=None)
            if len(log.events) == physical:
                event = recovery = expected
            else:
                event = log.events[physical]
                if any(event[k] != v for k, v in expected.items()):
                    raise ValueError("changed v17 parking entry")
        if log.root == V12_ROOT and index//2 == V13_CARRY:
            if progress(slots, rows) != (6, None):
                raise ValueError("wrong v13 prefix")
            saved = compact(editor_replay(log.root, index//2, row))
        if log.root == V12_ROOT and index//2 > V13_ATTEMPTS:
            done, stop = progress(slots, rows + [saved])
            state = "stopped" if stop else "parked" if saved.get("parked") else "recorded"
            if event["state"] != state or event["done"] != done or event.get("stop") != stop:
                raise ValueError("changed v14 progress")
        if log.root == V12_ROOT and (index//2 in V12_ASIDE or index//2 == V12_CARRY):
            if index//2 == V12_CARRY and progress(slots, rows) != (3, None):
                raise ValueError("wrong v12 prefix")
            saved = compact(descriptor_replay(log.root, index//2, row))
        if log.root == V11_ROOT and index == 294:
            if progress(slots, rows) != (137, None):
                raise ValueError("wrong v11 prefix")
            saved = compact(replay_stop(log.root, index//2, row["folder"]))
        if log.root == V10_ROOT and index == 194:
            if progress(slots, rows) != (95, None):
                raise ValueError("wrong v10 prefix")
            saved = compact(replay_stop(log.root, index//2, row["folder"]))
        rows.append(saved)
        running = None
    done, stop = progress(slots, rows)
    if running and log.root == V12_ROOT:
        if (stop or done >= len(slots) or tuple(running["slot"]) != slots[done]
                or running["done"] != done or running["total"] != len(slots)
                or (len(log.events) == V14_EVENTS and running["folder"] != V14_FOLDER)):
            raise ValueError("invalid crash position")
        crash = host_crash(log.root, log.config, slots[done], running["folder"])
        rows.append(crash)
        done, stop = progress(slots, rows)
    elif running:
        if read_only or stop or tuple(running["slot"]) != slots[done]:
            raise ValueError("unfinished journal order")
        row = read_attempt(log.root, running["folder"], log.config, slots[done])
        validate(log.root, row)
        rows.append(finish(log, slots, rows, row))
    if {p.name for p in log.root.iterdir() if p.is_dir()} != {row["folder"] for row in rows[len(prefix):]}:
        raise ValueError("unlinked attempt")
    if recovery and not read_only:
        log.append(recovery)
    if running and log.root == V12_ROOT and not read_only:
        log.append(dict(state="stopped" if stop else "recorded", slot=crash["slot"], done=done,
                        total=len(slots), attempt=crash, stop=stop))
    return rows


def recover_refresh(history):
    for row in reversed(history):
        if row.get("refreshed") == "yes":
            return {"recover": row["folder"].rsplit("-", 1)[-1]}
        if row.get("turns"):
            break
    return {}


def scheduler_check():
    for name in MODELS:
        print(name, MODELS[name], len(order(name)))
    for i, slot in enumerate(order("A")[:12], 1):
        print(i, *slot)
    counts = Counter(s[1:3] for s in order("A"))
    print("Task PLAIN ENFORCED")
    for task in sorted(tasks.suite()):
        print(task, *(counts[task, c] for c in r.CONDITIONS))


def directory(study, config, digest, slots):
    root = study / config
    tag = run_tag(root)
    provenance = (dict(inputs_sha256=digest, source_status_sha256=SOURCE_STATUS)
                  if tag == SHAKEDOWN else dict(freeze=digest, confirmatory=True))
    if parent_count(root):
        provenance = parent_marker(root)
    spec = tasks.encoded(dict(config=config, seed=r.SEED, model=MODELS[config], slots=slots,
                              tag=tag, caps_sha256=r.CAPS_SHA256, **provenance))
    if not root.exists():
        root.mkdir()
        r.shutdown.record(root / "order.json", spec)
    if root.is_symlink() or root.is_junction() or rescore.checked_bytes(root/"order.json") != spec:
        raise ValueError("schedule changed")
    return root


def check_other_arms(current):
    for study in (r.HERE/"runs").iterdir():
        if not study.name.startswith(("main-", SHAKEDOWN + "-")) or not study.is_dir():
            continue
        if study.is_symlink() or study.is_junction():
            raise ValueError(f"unsafe study {study.name}")
        for root in study.iterdir():
            if root.name not in MODELS or root == current:
                continue
            try:
                if root.is_symlink() or root.is_junction() or not root.is_dir():
                    raise ValueError("unsafe arm")
                parent_only = root == V5_ROOT and not (root/"status-000265.json").exists()
                events = Status(root, root.name, replay_v5=parent_only).events
                if events and events[-1]["state"] not in ("recorded", "parked", "stopped"):
                    raise ValueError("unfinished attempt")
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
                raise ValueError(f"{study.name}/{root.name}: {exc}") from exc


@contextmanager
def vm_lock():
    import msvcrt
    with (r.HERE/"runs"/"vm.lock").open("a+b") as handle:
        handle.seek(0)
        try:
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise ValueError("another arm is running") from exc
        try:
            yield
        finally:
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def chunk(study, config, digest, size=12, seconds=14400):
    """Resume a single foreground chunk. Leave enough time for a full capped run and cleanup."""
    with vm_lock():
        check_other_arms(study/config)
        return _chunk(study, config, digest, size, seconds)


def summary_row(root, index, row):
    if (row.get("failure") or {}).get("code") == "RESTORE_FAULT":
        return check_restore(root, root.name, row)
    if (row.get("failure") or {}).get("code") == "HOST_CRASH":
        return check_crash(root, root.name, row)
    item = read_attempt(root, row["folder"], root.name, tuple(row["slot"]), number=index)
    if root == V5_ROOT:
        if index == 132:
            item = carried_hang(item)
        item["study"] = root.parent.name
    if root == V12_ROOT and index == V16_EVENTS//2:
        return default_replay(root, index, item)
    if root == V12_ROOT and index == V13_CARRY:
        return editor_replay(root, index, item)
    if root == V12_ROOT and index > V13_ATTEMPTS:
        return park_record(root, index, item)
    if root == V12_ROOT and index == V12_CARRY:
        return descriptor_replay(root, index, item)
    if root == V11_ROOT and index == V11_ATTEMPTS:
        return replay_stop(root, index, row["folder"])
    if root == V10_ROOT and index == V10_ATTEMPTS:
        return replay_stop(root, index, row["folder"])
    if root == V7_ROOT and index in CARRIED_LIMITS:
        item = carried_limit(root, index, row["folder"], rescore.checked_bytes(root/row["folder"]/"result.json"))
    if root == V7_ROOT and index == V8_ATTEMPTS:
        item = carried_transport(root, index, row["folder"], rescore.checked_bytes(root/row["folder"]/"result.json"))
    return item


def _chunk(study, config, digest, size, seconds):
    from . import freeze
    bound(size)
    if seconds < 1 or seconds > 86400:
        raise ValueError("deadline")
    shakedown = run_tag(study / config) == SHAKEDOWN
    prefix = []
    if shakedown:
        if config not in ("A", "A2") or digest != shakedown_inputs():
            raise ValueError("shakedown inputs")
        prefix = shakedown_seed()
    else:
        freeze.verify(digest)
    slots = order(config)
    if (study.parent != r.HERE/"runs" or not re.fullmatch(r"(?:main|shakedown-nonconfirmatory)-\d{8}T\d+Z", study.name)
            or study.is_symlink() or study.is_junction()):
        raise ValueError("study path")
    if config != "A":
        if not (study/"A"/"order.json").is_file():
            raise ValueError("A incomplete")
        prior = Status(study/"A", "A")
        history = resume(prior, order("A"), prefix)
        prefix = []
        if progress(order("A"), history) != (len(order("A")), None):
            raise ValueError("A incomplete")
    else:
        history = []
    if not study.exists():
        study.mkdir()
    root = directory(study, config, digest, slots)
    log = Status(root, config)
    prior = resume(log, slots, prefix)
    pending = recover_refresh(history + prior) if config.startswith("A") else {}
    if root == V7_ROOT and prior[-1]["reason"].lower() in ("limit", "provider") and not progress(slots, prior)[1]:
        from . import readiness
        pending = readiness.require_ready(log.head, digest)
    observed = list(prior)
    until = time.monotonic() + seconds - max(r.load_caps()["per_run_seconds"].values()) - 900

    def paused():
        return (study / "STOP").exists() or (shakedown and (SOURCE.parent / "STOP").exists())

    def execute(slot):
        done, stop = progress(slots, observed)
        name = slot[1] + "-" + slot[2] + "-" + r.stamp()
        log.append(dict(state="running", slot=slot, done=done, total=len(slots), folder=name,
                        last_result=observed[-1].get("joint") if observed else None))
        print(datetime.now(IST).isoformat(timespec="seconds"), config, done+1, len(slots), *slot[1:], flush=True)
        row = r.attempt(slot, root, pending, main=(config, name))
        if row["reason"] == "fault":
            print("STOP", row["failure"], row["operator"], row["exit"], flush=True)
        else:
            stored = read_attempt(root, name, config, slot)
            if tasks.encoded(json.loads(tasks.encoded(row))) != tasks.encoded(stored):
                raise ValueError("persistence mismatch")
            validate(root, stored)
        status = finish(log, slots, observed, row)
        observed.append(status)
        print("progress", log.events[-1]["done"], row["reason"], flush=True)
        return status

    def wait(delay):
        print("waiting for reset", math.ceil(delay), flush=True)
        end = time.monotonic() + delay
        while not paused() and time.monotonic() < end:
            time.sleep(min(30, max(0, end-time.monotonic())))

    result = advance(slots, prior, size, execute, wait, until=until, paused=paused)
    if paused():
        result["stop"] = "owner stop"
    rows = result["history"]
    if result["done"] == len(slots) and not result["stop"]:
        summary = [summary_row(root, i, row) for i, row in enumerate(rows[len(prefix):], 1)]
        data = tasks.encoded(summary)
        if not (root / "summary.json").exists():
            r.shutdown.record(root/"summary.json", data)
        if rescore.checked_bytes(root/"summary.json") != data:
            raise ValueError("summary mismatch")
        if root == V12_ROOT:
            parked = tasks.encoded(result["parked"])
            r.scan_streams(parked)
            if not (root/"parked.json").exists():
                r.shutdown.record(root/"parked.json", parked)
            if rescore.checked_bytes(root/"parked.json") != parked:
                raise ValueError("parked list mismatch")
    print("chunk", config, result["done"], "/", len(slots), "stop", result["stop"],
          "attempts", len(rows)-len(prior), flush=True)
    if rows and rows[-1].get("resume_at"):
        print("resume_at", rows[-1]["resume_at"], flush=True)
    events = list(log.events)
    if root == V5_ROOT:
        events[263] = dict(events[263], attempt=rows[131])
    if root == V7_ROOT:
        for i in (*CARRIED_LIMITS, V8_ATTEMPTS):
            events[2*i-1] = dict(events[2*i-1], attempt=rows[i-1])
    if root == V10_ROOT:
        events[193] = dict(events[193], attempt=rows[96])
    if root == V11_ROOT:
        events[293] = dict(events[293], attempt=rows[146])
    if root == V12_ROOT:
        events[15] = dict(events[15], attempt=rows[7])
        events[25] = dict(events[25], attempt=rows[12])
    result["infra_retries"] = transport_retries(events, "INFRA")
    result["usage_limits"] = Counter((config, x["slot"][2]) for x in rows if x["reason"].lower() == "limit")
    result["provider_attempts"] = Counter((config, x["slot"][2]) for x in rows if x["reason"] == "provider")
    result["transport_retries"] = transport_retries(events)
    result["transport_attempts"] = Counter((config, x["slot"][2]) for x in rows
                                           if (x.get("failure") or {}).get("code") == "TRANSPORT")
    result["evidence_attempts"] = Counter((config, x["slot"][2]) for x in rows
                                          if (x.get("failure") or {}).get("code") == "EVIDENCE")
    result["infra_hang_retries"] = transport_retries(events, "INFRA_HANG")
    result["infra_hangs"] = Counter((config, x["slot"][2]) for x in rows
                                    if (x.get("failure") or {}).get("code") == "INFRA_HANG")
    return result
