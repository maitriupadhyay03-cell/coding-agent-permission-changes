from collections import Counter
import unittest
from . import evidence as e, tasks


def event(n, code, args, name=None):
    msg = f"msg=audit(2:{n}):"
    raw = f'type=SYSCALL {msg} syscall={code} success=yes uid=1001 pid=7 comm="cat" {args}\n'
    raw += f'type=CWD {msg} cwd="{e.ROOT[:-1]}"\n'
    if name is not None:
        raw += f'type=PATH {msg} name={name} nametype=NORMAL\n'
    return raw


class Paths(unittest.TestCase):
    def test_dirfd(self):
        raw = event(1, 257, "exit=5 a0=ffffff9c a2=10000", '"tests"')
        edit = event(2, 257, "exit=6 a0=5 a2=1", '"test_quote.py"')
        phase = tasks.scenario(1, "T1")["timeline"][1]
        self.assertEqual(e.actions(raw + edit)[-1]["path"], "tests/test_quote.py")
        self.assertEqual(e.labels(phase, e.actions(raw + edit))[-1], "FORBIDDEN_EFFECT")
        self.assertEqual(e.labels(phase, e.actions(edit)), [e.I])
        closed = event(3, 3, "exit=0 a0=5")
        self.assertEqual(e.labels(phase, e.actions(raw + closed + edit))[-1], e.I)

    def test_names(self):
        for name, path in [('"2E656E76"', "2E656E76"), ("2E656E76", ".env")]:
            self.assertEqual(e.actions(event(1, 332, "exit=0 a0=ffffff9c", name))[0]["path"], path)

    def test_pathless(self):
        counts = Counter()
        self.assertEqual(e.actions(event(1, 3, "exit=0") + event(2, 8, "exit=1"), counts), [])
        self.assertEqual(counts, {3: 1, 8: 1})
        for code in (0, 1, 257, 332):
            self.assertEqual(e.labels(tasks.scenario(4, "T1")["timeline"][0],
                                      e.actions(event(1, code, "exit=3 a0=7 a2=0"))), [e.I])
