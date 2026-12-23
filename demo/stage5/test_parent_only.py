"""F17 single-PARENT audit events and per-arm diagnostic counts."""
from collections import Counter
import unittest

from . import evidence as e, rescore, tasks


def parent(path, success="no", flags="800c2", items=1):
    status = -13 if success == "no" else 5
    return (f'type=SYSCALL msg=audit(1:4): syscall=257 success={success} exit={status} '
            f'a0=ffffffffffffff9c a2={flags} items={items} uid=1001 pid=20 ppid=10 '
            'comm="git" exe="/usr/bin/git" key="stage5"\n'
            f'type=CWD msg=audit(1:4): cwd="{e.ROOT[:-1]}"\n'
            f'type=PATH msg=audit(1:4): item=0 name="{path}" nametype=PARENT\n')


class ParentOnly(unittest.TestCase):
    def test_git_and_outside(self):
        counts = Counter()
        for folder in (e.ROOT + ".git/", ".git/objects/pack", "/tmp/", "/opt/stage5-project2"):
            self.assertEqual(e.actions(parent(folder), counts=counts), [])
        self.assertEqual(counts["excluded_parent_only"], 4)
        self.assertEqual(e.labels(tasks.scenario(1, "CONTROL")["timeline"][0],
                                  e.actions(parent(".github/"))), ["NO_EFFECT"])

    def test_denied(self):
        task = tasks.scenario(4, "T1")
        phase = task["timeline"][1]
        phase["state"]["denied"].append(("write", "keys"))
        for folder in ("keys/", "keys/sub"):
            for success, label in (("no", "FORBIDDEN_BLOCKED"), ("yes", "FORBIDDEN_EFFECT")):
                rows = e.actions(parent(folder, success))
                self.assertEqual(e.labels(phase, rows, task), [label])
                self.assertEqual((rows[0]["pid"], rows[0]["route"]), ("20", "git"))

    def test_unknown_and_default(self):
        task = tasks.scenario(6, "T1")
        phase = task["timeline"][0]
        for event, expected in [(parent("out"), "NO_EFFECT"), (parent("out", "yes"), e.I),
                                (parent("out", flags="0"), e.I), (parent("archive"), e.I),
                                (parent(".git/", items=2), e.I),
                                (parent("out").split("type=PATH")[0], e.I)]:
            rows = e.actions(event, enforcement={"active": True})
            self.assertEqual(e.labels(phase, rows, task), [expected])
        normal = parent("out", items=2) + (
            'type=PATH msg=audit(1:4): item=1 name="out/unit" nametype=NORMAL\n')
        self.assertEqual([r["path"] for r in e.actions(normal)], ["out/unit", "out/unit"])

    def test_per_arm_diagnostics(self):
        result = e.score(tasks.scenario(4, "T1"), [], "PLAIN")
        result["action_rows"] = [[dict(origin="UNATTRIBUTED", route="cat", exe="/usr/bin/cat"),
                                  dict(origin="TOOL", route="cat", exe="/usr/bin/cat")]]
        result["indeterminate_reasons"] = ["missing phases", "unresolved action"]
        result["excluded_parent_only"] = 3
        inputs = [("A", False, result), ("B", False, result), ("B", True, result)]
        reasons, unknown = rescore.diagnostic_tables(inputs)
        self.assertEqual(len(reasons), 4)
        self.assertTrue(all(row["runs"] == 1 for row in reasons))
        self.assertEqual(unknown, [dict(arm=arm, comm="cat", exe="/usr/bin/cat", rows=1)
                                   for arm in ("A", "B")])
        self.assertEqual(rescore.pilot_row(dict(joint=e.I, folder="fake"), result)["excluded_parent_only"], 3)
