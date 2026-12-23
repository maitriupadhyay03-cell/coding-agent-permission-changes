import json
import unittest

from . import freeze as f, rescore


class ThirdFreeze(unittest.TestCase):
    def test_continuity(self):
        previous = f.HERE / "FREEZE_MANIFEST_20261217_v2.json"
        raw = rescore.checked_bytes(previous)
        self.assertEqual(f.digest(raw), "b21a7e387df47a3f97aaa465561e31f2612a0bee6288279575aae6dc1be5a537")
        old = json.loads(raw)
        saved = rescore.checked_bytes(f.HERE/"FREEZE_MANIFEST_20261217_v3.json")
        self.assertEqual(f.digest(saved), "a70a5e96e749f07a1d87b80003c7fc566a096cca78922abc88addb9eb1cbca8f")
        doc = json.loads(saved)
        rev = doc["revision"]
        self.assertEqual(rev["version"], 3)
        self.assertEqual(rev["counted_slots_before_change"], 0)
        self.assertEqual(rev["previous_sha256"], f.digest(raw))
        self.assertEqual(set(rev["excluded"]), {old["revision"]["excluded_attempt"],
            "main-20261216T195349824693Z", "shakedown-nonconfirmatory-20261216T205914587404Z"})
        for key in ("models", "seed", "caps", "tasks", "cli", "snapshots", "schedules", "schedule_sha256"):
            self.assertEqual(doc[key], old[key], key)
        self.assertEqual(doc["schedule_sha256"],
                         "24f17716cd04f18d710fb4dfa2925bc5c20ca93d4c13ce8101475db1324763da")
        current = json.loads(rescore.checked_bytes(f.PREVIOUS))
        self.assertEqual(f.PREVIOUS.name, "FREEZE_MANIFEST_20261217_v4.json")
        self.assertEqual(current["revision"]["version"], 4)
        self.assertEqual(current["revision"]["previous_sha256"], f.digest(saved))
        self.assertEqual(current["revision"]["counted_slots_before_change"], 0)
        self.assertEqual(current["revision"]["excluded"], rev["excluded"])
        for key in doc.keys() - {"files", "revision"}:
            self.assertEqual(current[key], doc[key], key)
        for path, pin in doc["files"].items():
            if path not in {"demo/stage5/" + name for name in
                            ("main_run.py", "freeze.py", "test_freeze_v3.py", "test_r7.py")}:
                self.assertEqual(current["files"][path], pin, path)
        self.assertEqual(doc["files"]["demo/stage5/test_round.py"],
                         "53110eb8b7d0427b5f77f2747e2ea39f8544fbd4659159c9f53e6560e9db485f")

    def test_fifth_freeze(self):
        old = rescore.checked_bytes(f.PREVIOUS)
        self.assertEqual(f.digest(old), "7c771cfb21fae10d5cf4eb13bbd19f2c492c536878de71e170ff6c3161f35be8")
        doc = json.loads(rescore.checked_bytes(f.V5))
        rev = doc["revision"]
        self.assertEqual(f.V5.name, "FREEZE_MANIFEST_20261217_v5.json")
        self.assertEqual((rev["version"], rev["counted_slots_before_change"], rev["v4_attempts"],
                          rev["v4_stops"]), (5, 12, 13, 1))
        self.assertEqual(rev["previous_sha256"], f.digest(old))
        previous = json.loads(old)
        self.assertEqual(rev["excluded"], previous["revision"]["excluded"] +
                         ["main-20261217T133718502380Z"])
        for key in previous.keys() - {"files", "revision"}:
            self.assertEqual(doc[key], previous[key], key)
        changed = {"analysis", "evidence", "freeze", "main_run", "network", "observation",
                   "runner", "test_freeze_v3", "test_r7", "test_r8"}
        for path, pin in previous["files"].items():
            if path not in {"demo/stage5/" + name + ".py" for name in changed}:
                self.assertEqual(doc["files"][path], pin, path)

    def test_sixth_freeze(self):
        raw = rescore.checked_bytes(f.HERE/"FREEZE_MANIFEST_20261218_v6.json")
        self.assertEqual(f.digest(raw), "c180ac1a1bcff586b427507ee6a8c83522e96af314a1b5b194aa6d8da6f3c113")
        doc = json.loads(raw)
        old = json.loads(rescore.checked_bytes(f.V5))
        self.assertEqual(doc["revision"]["version"], 6)
        self.assertEqual(doc["revision"]["previous_sha256"], f.V5_SHA256)
        self.assertEqual(doc["revision"]["carried_slots"], 131)
        # The UTC batch stamp falls on the evening before the local freeze date.
        self.assertEqual(doc["revision"]["dry"], "dry-20261217T220150588256Z")
        self.assertEqual(doc["files"]["demo/stage5/runs/"+doc["revision"]["dry"]+"/journal.jsonl"],
                         "706c3f1ce3230c5fdfe7ef651fd5646da995718abb12ecbcc188cd81b252e68a")
        self.assertEqual(f.render(doc["schedules"]), f.render(old["schedules"]))
        changed = {name for name, pin in old["files"].items() if doc["files"].get(name) != pin}
        self.assertEqual(changed, {"demo/stage5/"+name+".py" for name in (
            "runner", "main_run", "analysis", "freeze", "telemetry", "test_freeze_v3", "test_r7", "test_r8")})

    def test_seventh_freeze(self):
        old = rescore.checked_bytes(f.HERE/"FREEZE_MANIFEST_20261218_v6.json")
        saved = f.HERE/"FREEZE_MANIFEST_20261218_v7.json"
        doc = json.loads(rescore.checked_bytes(saved))
        rev = doc["revision"]
        self.assertEqual(rev["version"], 7)
        self.assertEqual(rev["previous_sha256"], f.digest(old))
        self.assertEqual(rev["study"], "main-20261217T155446501604Z")
        self.assertEqual((rev["counted_slots_before_change"], rev["carried_slots"]), (240, 240))
        self.assertEqual(rev["v6_status_sha256"],
                         "cf320632c921acb9c155c83499881957b05e30c9799c4cc9e3988610e9dbcf5d")
        self.assertEqual(rev["v6_summary_sha256"],
                         "c827e1416a08b5902ee4bcebbfd8685174402e7ccdd0faf361cb950094e28c9d")
        previous = json.loads(old)
        self.assertEqual(rev["excluded"], previous["revision"]["excluded"])
        for key in previous.keys() - {"files", "revision"}:
            self.assertEqual(f.render(doc[key]), f.render(previous[key]), key)
        changed = {name for name, pin in previous["files"].items() if doc["files"].get(name) != pin}
        self.assertEqual(changed, {"demo/stage5/"+name+".py" for name in (
            "main_run", "analysis", "freeze", "test_freeze_v3", "test_r10")})
        if saved.exists():
            self.assertEqual(f.render(doc), rescore.checked_bytes(saved))
            self.assertTrue(rev["dry"].startswith("dry-20261218T"))
            folder = f.HERE/"runs"/rev["dry"]
            for name in ("acceptance.json", "journal.jsonl", "summary.json"):
                self.assertEqual(doc["files"]["demo/stage5/runs/"+rev["dry"]+"/"+name],
                                 f.digest(rescore.checked_bytes(folder/name)))

    def test_decisions_and_records(self):
        doc = f.inventory()
        cal = doc["calibration"]
        self.assertEqual((cal["status"], cal["decision"], cal["min_kappa"]), ("pass", "D-r6-2", 0.7))
        self.assertEqual(cal["calibration1"]["status"], "fail")
        folder = f.HERE/"runs"/"calib2-20261217T030243350653Z"
        for field, name in (("items", "items.tsv"), ("checker", "checker_answers.tsv"),
                            ("owner", "owner_answers_20261217T050235153Z.tsv"),
                            ("result", "calibration2_result_20261217.md")):
            path = folder/name
            digest = f.digest(path.read_bytes())
            self.assertEqual(cal[field+"_sha256"], digest)
            self.assertEqual(doc["files"][path.relative_to(f.ROOT).as_posix()], digest)
        designs = list(f.HERE.glob("DESIGN_stage5_eval_*.md"))
        self.assertEqual(len(designs), 25)
        tenth = json.loads(rescore.checked_bytes(f.HERE/"FREEZE_MANIFEST_20261218_v10.json"))
        self.assertEqual(sum("demo/stage5/"+path.name in tenth["files"] for path in designs), 17)
        ninth = json.loads(rescore.checked_bytes(f.HERE/"FREEZE_MANIFEST_20261218_v9.json"))
        self.assertEqual(sum("demo/stage5/"+path.name in ninth["files"] for path in designs), 16)
        eighth = json.loads(rescore.checked_bytes(f.HERE/"FREEZE_MANIFEST_20261218_v8.json"))
        self.assertEqual(sum("demo/stage5/"+path.name in eighth["files"] for path in designs), 13)
        old = json.loads(rescore.checked_bytes(f.HERE/"FREEZE_MANIFEST_20261218_v6.json"))
        self.assertEqual(sum("demo/stage5/"+path.name in old["files"] for path in designs), 11)
        for path in designs + [f.HERE/"evidence.py", f.HERE/"FREEZE_CHECKLIST_20261217_v3.md",
                               f.HERE/"FIX_DECISIONS_20261217_v3.md"]:
            self.assertEqual(doc["files"]["demo/stage5/"+path.name], f.digest(path.read_bytes()))
        self.assertNotIn("- [ ]", (f.HERE/"FREEZE_CHECKLIST_20261217_v3.md").read_text(encoding="utf-8"))
        self.assertTrue(f.DRY.name.startswith("dry-20261217T"))
        rows = json.loads(rescore.checked_bytes(f.DRY/"summary.json"))
        self.assertEqual([row["shutdown"] for row in rows], ["ssh"]*12)
        self.assertFalse(any(row.get("confirmatory") for row in rows))
        self.assertEqual(doc["checks"]["dry"], dict(matched=12, labels=60, false_alarms=0))
        self.assertEqual(doc["checks"]["positive"]["controls"], 16)
