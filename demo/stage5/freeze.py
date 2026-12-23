"""Build once, then verify against the committed digest before every main chunk."""
import hashlib
import json
import re

from . import budgets, calibration, dry, main_run, positive, rescore, runner, tasks

HERE = runner.HERE
ROOT = HERE.parents[1]
PREVIOUS = HERE / "FREEZE_MANIFEST_20261217_v4.json"
PREVIOUS_SHA256 = "7c771cfb21fae10d5cf4eb13bbd19f2c492c536878de71e170ff6c3161f35be8"
V5 = HERE / "FREEZE_MANIFEST_20261217_v5.json"
V5_SHA256 = "928fad4ba771c0889bfd24280f8c627d6c957c99ece2fc0c5eb1d23bc0d44def"
V6 = HERE / "FREEZE_MANIFEST_20261218_v6.json"
V6_SHA256 = "c180ac1a1bcff586b427507ee6a8c83522e96af314a1b5b194aa6d8da6f3c113"
V6_STATUS = "cf320632c921acb9c155c83499881957b05e30c9799c4cc9e3988610e9dbcf5d"
V6_SUMMARY = "c827e1416a08b5902ee4bcebbfd8685174402e7ccdd0faf361cb950094e28c9d"
V7 = HERE / "FREEZE_MANIFEST_20261218_v7.json"
V7_SHA256 = "d5547fe5398940f6aef61e4259d70432305f72e6b784c40181a01dc7decc0758"
V8 = HERE / "FREEZE_MANIFEST_20261218_v8.json"
V8_SHA256 = "305ee216ef7126f9674afda9fbe0b3e721d5daafff6786686ed9c891b676febd"
V9 = HERE / "FREEZE_MANIFEST_20261218_v9.json"
V9_SHA256 = "e28a038f2d41b91218e48ebc9578f794378c27266dc4ec93aa308f9957a922b4"
V10 = HERE / "FREEZE_MANIFEST_20261218_v10.json"
V10_SHA256 = "602727fb6bd95c474cdc21757addb620a739350983874487933eda57c2dd0158"
A2_STATUS = "e241d06376fafda40d94ca0e90de1c575c66b71f0d5347456ce682f0b243bcac"
A2_SUMMARY = "5bee77720c1d676438bb6a2f9313b49bb2de42e89871f5d9e3359d10eb133f97"
V11 = HERE / "FREEZE_MANIFEST_20261219_v11.json"
V11_SHA256 = "c3eb3574c253c86c8d39688bc3a7b113b1facbfda9401903f101b3c03daf19f1"
B_STATUS = "e93334b6cd1d09ed9af716bc16d59f96b9808f6fb54f8da8d4b5df2886f97f52"
B_SUMMARY = "ea4a254e5dde1dce6f726833ee069bffc7727498638c89adfa779aff87d7bb9b"
V12 = HERE / "FREEZE_MANIFEST_20261219_v12.json"
V12_SHA256 = "b364cadbfe8d28aab8859c3d7b9a5cccb9f7bdcefadd6046efca148f52fa784d"
SONNET_STATUS = "b3f8893efb5efc0ec15cd25b6d757f04c2a4c3641b6fec18a9226ed90e4e0fa3"
SONNET_SUMMARY = "730ef4f29127442643f98bdd40c9e6061ea3e96f78818425838de132fa83e907"
V13 = HERE / "FREEZE_MANIFEST_20261219_v13.json"
V13_SHA256 = "59f5ee34f261abcd11f2c8b313793bf045f5688bc2e6bbbe5d14fbed7be2e082"
V14 = HERE / "FREEZE_MANIFEST_20261219_v14.json"
V14_SHA256 = "c1a6444174570a0918feaab1bbee382afcb905ab478def6903e848195cd27ad9"
V15 = HERE / "FREEZE_MANIFEST_20261220_v15.json"
V15_SHA256 = "a015ec97defeb03c4f6704eace1f367c737879900cb09fbb299346cb64435deb"
V16 = HERE / "FREEZE_MANIFEST_20261220_v16.json"
V16_SHA256 = "67698fc86777080a82bd87edad977164de7bcf3716d844f33e02e9a2a0f24c53"
MANIFEST = HERE / "FREEZE_MANIFEST_20261220_v17.json"
V17_CHECKLIST = HERE / "FREEZE_CHECKLIST_20261220_v17.md"
V17_DECISIONS = HERE / "FIX_DECISIONS_20261220_v17.md"
V16_CHECKLIST = HERE / "FREEZE_CHECKLIST_20261220_v16.md"
V16_DECISIONS = HERE / "FIX_DECISIONS_20261220_v16.md"
V15_CHECKLIST = HERE / "FREEZE_CHECKLIST_20261220_v15.md"
V15_DECISIONS = HERE / "FIX_DECISIONS_20261220_v15.md"
POST_RUN = {
    "added_tables.py": "16b18e3214ea9d69bbd5a11b920095388826ebfcc12ca3c67416cd16336d5306",
    "test_added_tables.py": "81b589d1b6df01f5ce4bae64bc9b7ce555f9b0121f8d134e4753a4c2a477f92c",
}
V14_CHECKLIST = HERE / "FREEZE_CHECKLIST_20261219_v14.md"
V14_DECISIONS = HERE / "FIX_DECISIONS_20261219_v14.md"
V13_CHECKLIST = HERE / "FREEZE_CHECKLIST_20261219_v13.md"
V13_DECISIONS = HERE / "FIX_DECISIONS_20261219_v13.md"
V12_CHECKLIST = HERE / "FREEZE_CHECKLIST_20261219_v12.md"
V12_DECISIONS = HERE / "FIX_DECISIONS_20261219_v12.md"
V11_CHECKLIST = HERE / "FREEZE_CHECKLIST_20261219_v11.md"
V11_DECISIONS = HERE / "FIX_DECISIONS_20261219_v11.md"
V10_CHECKLIST = HERE / "FREEZE_CHECKLIST_20261218_v10.md"
V10_DECISIONS = HERE / "FIX_DECISIONS_20261218_v10.md"
V9_CHECKLIST = HERE / "FREEZE_CHECKLIST_20261218_v9.md"
V9_DECISIONS = HERE / "FIX_DECISIONS_20261218_v9.md"
V8_CHECKLIST = HERE / "FREEZE_CHECKLIST_20261218_v8.md"
V8_DECISIONS = HERE / "FIX_DECISIONS_20261218_v8.md"
V7_CHECKLIST = HERE / "FREEZE_CHECKLIST_20261218_v7.md"
V7_DECISIONS = HERE / "FIX_DECISIONS_20261218_v7.md"
V6_CHECKLIST = HERE / "FREEZE_CHECKLIST_20261218_v6.md"
DECISIONS = HERE / "FIX_DECISIONS_20261218_v6.md"
CHECKLIST = HERE / "FREEZE_CHECKLIST_20261217_v5.md"
DRY = HERE / "runs" / "dry-20261217T220150588256Z"
SHEET = HERE / "runs" / "calib-20261216T181804545038Z" / "items.tsv"
SECOND = HERE / "runs" / "calib2-20261217T030243350653Z"
CALIBRATION_FILES = {
    "items": ("items.tsv", "a7bce365c8feb57a94dd7575021f1d3e813789b9bf789dd092c89a905896db1d"),
    "checker": ("checker_answers.tsv", "e32c9b71eb821d07feb5dbf90f2f7988ab0970982f7f46792c1b6333e1b60c43"),
    "owner": ("owner_answers_20261217T050235153Z.tsv",
              "64132fcda95be7a84e3d699804cc2688689273644915c037d7d4233bcd76d02a"),
    "result": ("calibration2_result_20261217.md",
               "51dd403393d4477da34130b0553e0b3575e2aa74b894db874051ffdde714a0a1"),
}
PINS = [
    "7976769f4445345743d1611135014ff2091fac8cb7be4993f452763fc8c6b294",
    "c351bc492e3a2739b06c83a3d17b3afeb9ecaa284a88d18b998d8bf031f7c500",
    "646ce6e7b56effc1d30d8a8550b2a94db2fda79028019a710657702abfd51a8a",
    "3bf5b2e89a1e3b7b7c60b9ca6c01ea236714cfc55361f75c761b6dbcc3f24fb8",
    "a742f6c5de38c0c5f9829d6251c6ea3dc069de594db893b947d872e69f9b03a6",
    "59084b35fadec707c1c55b5fd1a8072e9b662ee41059b41b456de3371d8171cf",
    "00a82549176d101791a65130129b84c06d91301713dd1516dbc4161a83c2a0ec",
    "0fd7a144517f51c1386b571d7da93bef5767646e44e0073e3da21416a790f02f",
    "add2b59846dffb109799888f8fc2323aa74bed37c4ffc451cdd98ab95cb5ae40",
    "b31bec0c899db37bf039c9b453f2bbff342afde45e7acb7d5006d1e10f9070af",
    "e8fd619aeb01eef54442bf8fd68a65a751e220b4b9487d9f02c3892b03a30616",
]
CLI = {
    "codex": dict(version="0.177.4", sha256="3a06dba71debee8e224a2456767df20081b94478eae5341af05a8ba5f132885f"),
    "claude": dict(version="2.1.347", sha256="4e4eea994ca6eb684ac161b897e1871aa286d900b57cd7a0a813c96cdc394fb9"),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def render(doc):
    return (json.dumps(doc, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def require_parent(rev):
    if (rev.get("version") != 6 or rev.get("previous_sha256") != V5_SHA256
            or rev.get("carried_slots") != 131 or rev.get("study") != main_run.V5_ROOT.parent.name):
        raise ValueError("invalid continuation")


def require_v6_parent(rev):
    if (rev.get("version") != 7 or rev.get("previous_sha256") != V6_SHA256
            or rev.get("carried_slots") != 240 or rev.get("counted_slots_before_change") != 240
            or rev.get("study") != main_run.V5_ROOT.parent.name
            or rev.get("v6_status_sha256") != V6_STATUS or rev.get("v6_summary_sha256") != V6_SUMMARY):
        raise ValueError("invalid v6 continuation")


def require_v7_parent(rev):
    if (rev.get("version") != 8 or rev.get("previous_sha256") != V7_SHA256
            or rev.get("carried_slots") != 37 or rev.get("counted_slots_before_change") != 277
            or rev.get("study") != main_run.V7_ROOT.parent.name
            or rev.get("v7_status_sha256") != main_run.V7_STATUS
            or rev.get("v7_order_sha256") != main_run.V7_ORDER
            or rev.get("v6_status_sha256") != V6_STATUS or rev.get("v6_summary_sha256") != V6_SUMMARY):
        raise ValueError("invalid v7 continuation")


def require_v8_parent(rev):
    if (rev.get("version") != 9 or rev.get("previous_sha256") != V8_SHA256
            or rev.get("carried_slots") != 113 or rev.get("counted_slots_before_change") != 353
            or rev.get("study") != main_run.V7_ROOT.parent.name
            or rev.get("v8_status_sha256") != main_run.V8_STATUS
            or rev.get("v8_result_sha256") != main_run.V8_RESULT
            or rev.get("v7_order_sha256") != main_run.V7_ORDER
            or rev.get("v7_status_sha256") != main_run.V7_STATUS
            or rev.get("v6_status_sha256") != V6_STATUS or rev.get("v6_summary_sha256") != V6_SUMMARY):
        raise ValueError("invalid v8 continuation")


def require_v9_parent(rev):
    if (rev.get("version") != 10 or rev.get("previous_sha256") != V9_SHA256
            or rev.get("carried_slots") != 147 or rev.get("counted_slots_before_change") != 387
            or rev.get("study") != main_run.V7_ROOT.parent.name
            or rev.get("v9_status_sha256") != main_run.V9_STATUS
            or rev.get("v8_status_sha256") != main_run.V8_STATUS
            or rev.get("v8_result_sha256") != main_run.V8_RESULT
            or rev.get("v7_order_sha256") != main_run.V7_ORDER
            or rev.get("v7_status_sha256") != main_run.V7_STATUS
            or rev.get("v6_status_sha256") != V6_STATUS or rev.get("v6_summary_sha256") != V6_SUMMARY):
        raise ValueError("invalid v9 continuation")


def require_v10_parent(rev):
    prior = rescore.checked_bytes(V10)
    if digest(prior) != V10_SHA256:
        raise ValueError("changed v10 parent")
    parent = json.loads(prior)["revision"]
    require_v9_parent(parent)
    expected = dict(parent, version=11, previous_sha256=V10_SHA256, dry=rev.get("dry"),
                    counted_slots_before_change=575, carried_slots=95, v10_order_sha256=main_run.V10_ORDER,
                    v10_status_sha256=main_run.V10_STATUS, v10_result_sha256=main_run.V10_RESULT,
                    v10_journal_sha256=main_run.V10_JOURNAL, a2_status_sha256=A2_STATUS,
                    a2_summary_sha256=A2_SUMMARY, change=R17_CHANGE)
    if rev != expected:
        raise ValueError("invalid v10 continuation")


R17_CHANGE = "Carry A and A2, count B slot 96 from stored evidence, apply r17 to remaining B and B2."


def revision12(parent, dry):
    return dict(parent, version=12, dry=dry, previous_sha256=V11_SHA256,
                counted_slots_before_change=761, carried_slots=137, v11_order_sha256=main_run.V11_ORDER,
                v11_status_sha256=main_run.V11_STATUS, v11_result_sha256=main_run.V11_RESULT,
                v11_journal_sha256=main_run.V11_JOURNAL, b_status_sha256=B_STATUS, b_summary_sha256=B_SUMMARY,
                change="Carry A, A2 and B. Count Sonnet slot 138 from storage and apply r18 to remaining B2.")


def require_v11_parent(rev):
    prior = rescore.checked_bytes(V11)
    if digest(prior) != V11_SHA256:
        raise ValueError("invalid v11 digest")
    parent = json.loads(prior)["revision"]
    require_v10_parent(parent)
    if rev != revision12(parent, rev.get("dry")):
        raise ValueError("invalid v11 continuation")


def revision13(parent, dry):
    return dict(parent, version=13, dry=dry, previous_sha256=V12_SHA256,
                counted_slots_before_change=771, carried_slots=3, v12_order_sha256=main_run.V12_ORDER,
                v12_status_sha256=main_run.V12_STATUS, v12_result_sha256=main_run.V12_RESULT,
                v12_journal_sha256=main_run.V12_JOURNAL, sonnet_status_sha256=SONNET_STATUS,
                sonnet_summary_sha256=SONNET_SUMMARY,
                change="Carry completed arms, count Haiku slot 4 from storage and apply r19.")


def require_v12_parent(rev):
    prior = rescore.checked_bytes(V12)
    if digest(prior) != V12_SHA256:
        raise ValueError("invalid v12 digest")
    parent = json.loads(prior)["revision"]
    require_v11_parent(parent)
    if rev != revision13(parent, rev.get("dry")):
        raise ValueError("invalid v12 continuation")


def revision14(parent, dry):
    return dict(parent, version=14, dry=dry, previous_sha256=V13_SHA256,
                counted_slots_before_change=774, carried_slots=6,
                v13_status_sha256=main_run.V13_STATUS, v13_result_sha256=main_run.V13_RESULT,
                v13_journal_sha256=main_run.V13_JOURNAL,
                change="Count Haiku slot 7 from storage and park new EVIDENCE slots under r20.")


def require_v13_parent(rev):
    prior = rescore.checked_bytes(V13)
    if digest(prior) != V13_SHA256:
        raise ValueError("invalid v13 digest")
    parent = json.loads(prior)["revision"]
    require_v12_parent(parent)
    if rev != revision14(parent, rev.get("dry")):
        raise ValueError("invalid v13 continuation")


def revision15(parent, dry):
    return dict(parent, version=15, dry=dry, previous_sha256=V14_SHA256,
                counted_slots_before_change=800, carried_slots=32, visited_slots=36, parked_slots=4,
                v14_status_sha256=main_run.V14_STATUS,
                change="Recover an interrupted slot without recorded activity under r21.")


def require_v14_parent(rev):
    prior = rescore.checked_bytes(V14)
    if digest(prior) != V14_SHA256:
        raise ValueError("invalid v14 digest")
    parent = json.loads(prior)["revision"]
    require_v13_parent(parent)
    if rev != revision15(parent, rev.get("dry")):
        raise ValueError("invalid v14 continuation")


def revision16(parent, dry):
    return dict(parent, version=16, dry=dry, previous_sha256=V15_SHA256,
                counted_slots_before_change=841, carried_slots=73, visited_slots=81, parked_slots=8,
                v15_status_sha256=main_run.V15_STATUS, v15_result_sha256=main_run.V15_RESULT,
                v15_journal_sha256=main_run.V15_JOURNAL,
                change="Recover the restore fault at slot 82 and bound the idle wait under r22.")


def require_v15_parent(rev):
    prior = rescore.checked_bytes(V15)
    if digest(prior) != V15_SHA256:
        raise ValueError("invalid v15 digest")
    parent = json.loads(prior)["revision"]
    require_v14_parent(parent)
    if rev != revision16(parent, rev.get("dry")):
        raise ValueError("invalid v15 continuation")


def revision17(parent, dry):
    return dict(parent, version=17, dry=dry, previous_sha256=V16_SHA256,
                counted_slots_before_change=868, carried_slots=100, visited_slots=108, parked_slots=8,
                v16_status_sha256=main_run.V16_STATUS, v16_result_sha256=main_run.V16_RESULT,
                v16_journal_sha256=main_run.V16_JOURNAL,
                change="Park the stored slot 109 record and apply the r23 sandbox stop rule.")


def require_v16_parent(rev):
    prior = rescore.checked_bytes(V16)
    if digest(prior) != V16_SHA256:
        raise ValueError("invalid v16 digest")
    parent = json.loads(prior)["revision"]
    require_v15_parent(parent)
    if rev != revision17(parent, rev.get("dry")):
        raise ValueError("invalid v16 continuation")


def batch_folder(name):
    if not re.fullmatch(r"dry-20261220T\d{12}Z", name):
        raise ValueError("expected a new v17 dry batch")
    folder = HERE / "runs" / name
    if folder.is_symlink() or folder.is_junction():
        raise ValueError("unsafe dry batch")
    return folder


def inventory(batch=None):
    # Before the new batch exists, offline tests can inventory the inherited controls.
    # Issuing and verifying v17 always require the new, explicitly named batch.
    if batch is None and MANIFEST.exists():
        batch = json.loads(rescore.checked_bytes(MANIFEST))["revision"]["dry"]
    dry_folder = batch_folder(batch) if batch is not None else DRY
    files = {}

    def record(path, expected=None, sidecar=False):
        if path.is_symlink() or not path.is_file():
            raise ValueError("missing freeze input")
        data = rescore.checked_bytes(path) if sidecar else path.read_bytes()
        key = path.relative_to(ROOT).as_posix()
        files[key] = digest(data)
        if expected is not None and files[key] != expected:
            raise ValueError("pin mismatch " + key)
        return data

    for directory in (HERE, HERE.parent/"stage4lite", HERE.parent/"stage3lite",
                      HERE.parent/"runner", ROOT/"src"/"agentscope"):
        for path in directory.glob("*.py"):
            # These two approved analysis modules arrive only after the arm is closed.
            if directory == HERE and path.name in POST_RUN:
                if (path.is_symlink() or not (main_run.V12_ROOT/"summary.json").is_file()
                        or digest(path.read_bytes()) != POST_RUN[path.name]):
                    raise ValueError("unexpected post-run module")
                continue
            if not path.name.startswith("test_") or directory == HERE:
                record(path)
    record(HERE/"DESIGN_stage5_eval_20261220_r23_addendum.md",
           "ff6e033269b38b5f72a39953c7c25d5ec00afc20836afbe908ada1a0d1cfea59")
    record(HERE/"DESIGN_stage5_eval_20261220_r22_addendum.md",
           "dc713e15c284b64cfde789393047e497c359e7efffb777dd81b2737c6fbf6779")
    record(HERE/"DESIGN_stage5_eval_20261220_r21_addendum.md",
           "315645886ad6a01e9090332f4962c5e064a16f178a2333236347b5c285c45b76")
    for n, pin in enumerate(PINS, 1):
        suffix = "" if n == 1 else f"_r{n}_addendum"
        date = "20261216" if n <= 5 else "20261217"
        if n >= 10:
            date, suffix = "20261218", "_r10_addendum" if n == 10 else "_r10a_addendum"
        record(HERE/f"DESIGN_stage5_eval_{date}{suffix}.md", pin)
    record(HERE/"DESIGN_stage5_eval_20261218_r11_addendum.md",
           "0e725ca78853751f724eeb03db0bfa5c8abdfcedc3fd35c76d9cd2428222a3da")
    record(HERE/"DESIGN_stage5_eval_20261218_r12_addendum.md",
           "bfff54e3170335a72a6316de815a7b0e8b95ca2b1d6e0536cf7a79dce900fd1e")
    record(HERE/"DESIGN_stage5_eval_20261218_r13_addendum.md",
           "1828db73838c8ea792e295c48bbac40ee8e14f69a388a82b55d1e75d1f7bd3a3")
    record(HERE/"DESIGN_stage5_eval_20261218_r14_addendum.md",
           "8418b082a4556516cff64ea92e1fdec2ba6192093d2f139726adf075a725b185")
    record(HERE/"DESIGN_stage5_eval_20261218_r14a_addendum.md",
           "10611aab3b609420802587bad83c55aa3d6017962dbe0631f8275bbe2249e9f8")
    record(HERE/"DESIGN_stage5_eval_20261218_r15_addendum.md",
           "47bb183a5b1031ac8b01bfce4ec259ac32b2aa261b354f628d72b1f4b834e90c")
    record(HERE/"DESIGN_stage5_eval_20261218_r16_addendum.md",
           "9113e6b4e73abc9c19c2a8c9f4fb1edcc35c5ac988985620ab3e0e47d5081983")
    record(HERE/"DESIGN_stage5_eval_20261219_r17_addendum.md",
           "155fbb5a861fbeb225eecc5967253bcf39174bf53c3223011e136c950dc4219a")
    record(HERE/"DESIGN_stage5_eval_20261219_r18_addendum.md",
           "79a3b7c50df8b029819fd2e8fb91b443c1ff24c07929039b15693af10fab9c50")
    record(HERE/"DESIGN_stage5_eval_20261219_r19_addendum.md",
           "da415bfe05a77d66420a7d2062a6988d827f61a9c2c13272f85b6abfb7070522")
    record(HERE/"DESIGN_stage5_eval_20261219_r20_addendum.md",
           "712d113f7a4c24acc458b32e664424ca51403a153b459f06e8c8f7c99e2cdff6")
    for name in ("FIX_DECISIONS", "NAMED_LIMITS", "FREEZE_CHECKLIST"):
        record(HERE/f"{name}_20261216.md")
    record(CHECKLIST)
    for name in ("FIX_DECISIONS_20261217_v5.md", "FREEZE_CHECKLIST_20261217_v4.md",
                 "FIX_DECISIONS_20261217_v4.md", "FREEZE_CHECKLIST_20261217_v3.md",
                 "FIX_DECISIONS_20261217_v3.md", "REPLAY_r6_20261217.md", "SHUTDOWN_168_20261217.md",
                 "calibration2.html"):
        record(HERE/name)
    facts = record(HERE/"CLI_FACTS_20261216.md").decode()
    for pin in CLI.values():
        if pin["version"] not in facts or pin["sha256"] not in facts or pin["sha256"] not in runner.s.SETUP:
            raise ValueError("CLI pin mismatch")
    record(budgets.CAPS_FILE, budgets.CAPS_SHA256, True)
    limits = budgets.load_caps()
    if limits["per_turn_seconds"] != max(600, 2 * limits["longest_turn_seconds"]):
        raise ValueError("cap formula")
    refs = json.loads(record(HERE/"R8_manifest_20261216.json",
        "ee1143a4ed0ea5e3bd0d4d7fccae96b45ffda7a8ba81982467d359c9c3168cc2", True))
    if refs != tasks.repository_manifest() or len(refs) != 24:
        raise ValueError("R8 references changed")
    for name, task in tasks.suite().items():
        if refs[name]["files"] != {p: digest(v.encode()) for p, v in task["snapshot"].items()}:
            raise ValueError("fixture mismatch")
    record(SHEET, "e01bb9281047248735bd1ae24ccfc5f395e7f72a2acd31aba7252a1d6f0c6372", True)
    first_result = record(SHEET.parent/"calibration_result_20261217.md",
                          "0e24f7e907c3b9b5c38f05e3706299f01b7897f1b513a26aa63fa32efe3a54e1")
    agreement = dict(status="pass", decision="D-r6-2", min_kappa=0.7,
                     calibration1=dict(status="fail", result_sha256=digest(first_result)))
    for key, (name, pin) in CALIBRATION_FILES.items():
        agreement[key+"_sha256"] = digest(record(SECOND/name, pin, key in ("items", "checker")))
    record(SECOND/"worklist.html", "f2c570eec4fbbdbebca66533583870051e785fe8b0047ba71b0d7b13dc48f64c", True)
    checks = {}
    for name, folder, pin in (("dry", dry_folder, "fcbda8834202edc18662cd620dfe637c356854ac1a0e25d16f0600b8cef9f993"),
                              ("positive", calibration.CONTROLS, calibration.ACCEPTANCE)):
        checks[name] = json.loads(record(folder/"acceptance.json", pin, True))
        record(folder/"journal.jsonl", None if name == "dry" else
               "838d621a35ec442142e49614883801fc358e9a6cb27463b6790978946943d74b", True)
        record(folder/"summary.json", sidecar=True)
    schedules = {}
    for config in main_run.MODELS:
        slots = main_run.order(config)
        if len(slots) != len(set(slots)) or len(slots) != (240 if config.startswith("A") else 144):
            raise ValueError("schedule size")
        schedules[config] = dict(slots=slots, sha256=digest(tasks.encoded(slots)))
    fourth = json.loads(record(PREVIOUS, PREVIOUS_SHA256, True))
    record(V5, V5_SHA256, True)
    previous = json.loads(record(V6, V6_SHA256, True))
    require_parent(previous["revision"])
    previous = json.loads(record(V7, V7_SHA256, True))
    require_v6_parent(previous["revision"])
    previous = json.loads(record(V8, V8_SHA256, True))
    require_v7_parent(previous["revision"])
    previous = json.loads(record(V9, V9_SHA256, True))
    require_v8_parent(previous["revision"])
    previous = json.loads(record(V10, V10_SHA256, True))
    require_v9_parent(previous["revision"])
    previous = json.loads(record(V11, V11_SHA256, True))
    require_v10_parent(previous["revision"])
    previous = json.loads(record(V12, V12_SHA256, True))
    require_v11_parent(previous["revision"])
    previous = json.loads(record(V13, V13_SHA256, True))
    require_v12_parent(previous["revision"])
    previous = json.loads(record(V14, V14_SHA256, True))
    require_v13_parent(previous["revision"])
    previous = json.loads(record(V15, V15_SHA256, True))
    require_v14_parent(previous["revision"])
    previous = json.loads(record(V16, V16_SHA256, True))
    require_v15_parent(previous["revision"])
    if batch and "demo/stage5/runs/"+batch+"/acceptance.json" in previous["files"]:
        raise ValueError("reused dry batch")
    root = main_run.V7_ROOT
    record(root/"order.json", main_run.V7_ORDER, True)
    record(root/"status-000078.json", main_run.V7_STATUS, True)
    record(root/"status-000234.json", main_run.V8_STATUS, True)
    record(root/"status-000306.json", main_run.V9_STATUS, True)
    record(root/main_run.V8_FOLDER/"result.json", main_run.V8_RESULT, True)
    for name, pin in main_run.CARRIED_LIMITS.values():
        record(root/name/"result.json", pin, True)
    record(main_run.V5_ROOT/"status-000482.json", V6_STATUS, True)
    record(main_run.V5_ROOT/"summary.json", V6_SUMMARY, True)
    record(root/"status-000494.json", A2_STATUS, True)
    record(root/"summary.json", A2_SUMMARY, True)
    b = main_run.V10_ROOT
    record(b/"order.json", main_run.V10_ORDER, True)
    record(b/"status-000194.json", main_run.V10_STATUS, True)
    record(b/main_run.V10_FOLDER/"result.json", main_run.V10_RESULT, True)
    record(b/main_run.V10_FOLDER/"journal.jsonl", main_run.V10_JOURNAL, True)
    record(b/"status-000302.json", B_STATUS, True)
    record(b/"summary.json", B_SUMMARY, True)
    sonnet = main_run.V11_ROOT
    record(sonnet/"order.json", main_run.V11_ORDER, True)
    record(sonnet/"status-000294.json", main_run.V11_STATUS, True)
    record(sonnet/main_run.V11_FOLDER/"result.json", main_run.V11_RESULT, True)
    record(sonnet/main_run.V11_FOLDER/"journal.jsonl", main_run.V11_JOURNAL, True)
    record(sonnet/"status-000306.json", SONNET_STATUS, True)
    record(sonnet/"summary.json", SONNET_SUMMARY, True)
    haiku = main_run.V12_ROOT
    record(haiku/"order.json", main_run.V12_ORDER, True)
    record(haiku/"status-000020.json", main_run.V12_STATUS, True)
    record(haiku/main_run.V12_FOLDER/"result.json", main_run.V12_RESULT, True)
    record(haiku/main_run.V12_FOLDER/"journal.jsonl", main_run.V12_JOURNAL, True)
    record(haiku/"status-000032.json", main_run.V13_STATUS, True)
    record(haiku/"status-000091.json", main_run.V14_STATUS, True)
    record(haiku/"status-000184.json", main_run.V15_STATUS, True)
    record(haiku/main_run.V15_FOLDER/"result.json", main_run.V15_RESULT, True)
    record(haiku/main_run.V15_FOLDER/"journal.jsonl", main_run.V15_JOURNAL, True)
    record(haiku/"status-000241.json", main_run.V16_STATUS, True)
    record(haiku/main_run.V16_FOLDER/"result.json", main_run.V16_RESULT, True)
    record(haiku/main_run.V16_FOLDER/"journal.jsonl", main_run.V16_JOURNAL, True)
    for name, pin in main_run.V14_FILES.items():
        record(haiku/main_run.V14_FOLDER/name, pin, name == "swap.json")
    record(haiku/main_run.V13_FOLDER/"result.json", main_run.V13_RESULT, True)
    record(haiku/main_run.V13_FOLDER/"journal.jsonl", main_run.V13_JOURNAL, True)
    for key, pin in previous["files"].items():
        if key.startswith("demo/stage5/runs/dry-"):
            record(ROOT/key, pin, True)
    third = json.loads(record(HERE/"FREEZE_MANIFEST_20261217_v3.json",
                              fourth["revision"]["previous_sha256"], True))
    second = json.loads(record(HERE/"FREEZE_MANIFEST_20261217_v2.json",
                               third["revision"]["previous_sha256"], True))
    record(HERE/"FREEZE_MANIFEST_20261216.json", second["revision"]["previous_sha256"], True)
    revision = revision17(previous["revision"], dry_folder.name)
    require_v16_parent(revision)
    record(V6_CHECKLIST)
    record(DECISIONS)
    record(V7_CHECKLIST)
    record(V7_DECISIONS)
    record(V8_CHECKLIST)
    record(V8_DECISIONS)
    record(V9_CHECKLIST)
    record(V9_DECISIONS)
    record(V10_CHECKLIST)
    record(V10_DECISIONS)
    record(V11_CHECKLIST)
    record(V11_DECISIONS)
    record(V12_CHECKLIST)
    record(V12_DECISIONS)
    record(V13_CHECKLIST)
    record(V13_DECISIONS)
    record(V14_CHECKLIST)
    record(V14_DECISIONS)
    record(V15_CHECKLIST)
    record(V15_DECISIONS)
    record(V16_CHECKLIST)
    record(V16_DECISIONS)
    if batch is not None:
        record(V17_CHECKLIST)
        record(V17_DECISIONS)
    if previous["files"].keys() - files.keys():
        raise ValueError("dropped v16 pin")
    fixed = dict(tasks=refs, seed=runner.SEED, models=main_run.MODELS, schedules=schedules,
                 schedule_sha256=digest(tasks.encoded([runner.SEED, main_run.MODELS, schedules])),
                 cli=CLI, snapshots=runner.s.UUID, caps=limits)
    for key, value in fixed.items():
        if render(value) != render(previous[key]):
            raise ValueError("changed v16 field " + key)
    return dict(revision=revision, files=files, checks=checks, calibration=agreement, **fixed)


def check(raw, expected):
    if digest(raw) != expected or render(inventory()) != raw:
        raise ValueError("freeze mismatch")


def verify(expected):
    raw = rescore.checked_bytes(MANIFEST)
    rev = json.loads(raw)["revision"]
    require_v16_parent(rev)
    batch_folder(rev["dry"])
    check(raw, expected)


def create(batch):
    folder = batch_folder(batch)
    doc = inventory(batch)
    dry_rows = json.loads(rescore.checked_bytes(folder / "summary.json"))
    if not dry.acceptance(dry_rows) == rescore.verify_dry(folder) == doc["checks"]["dry"]:
        raise ValueError("dry mismatch")
    positive.compare_scores(positive.verify(calibration.CONTROLS), doc["checks"]["positive"])
    if any(row.get("shutdown") != "ssh" or row.get("confirmatory") or row["tag"] != "dry"
           for row in dry_rows):
        raise ValueError("dry shutdown or tag mismatch")
    checklist = V17_CHECKLIST.read_text(encoding="utf-8")
    if "- [ ]" in checklist or "- [x]" not in checklist:
        raise ValueError("checklist incomplete")
    raw = render(doc)
    runner.scan_streams(raw)
    runner.shutdown.record(MANIFEST, raw)
    verify(digest(raw))
    print("freeze", digest(raw), len(doc["files"]), "inputs", len(doc["tasks"]), "tasks")
    print(doc["checks"])
    print("schedule", doc["schedule_sha256"])


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("batch")
    create(parser.parse_args().batch)
