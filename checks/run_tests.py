"""Run the tests of the study (demo/stage5) and of the wording test (demo/wording).

Each test file runs in its own Python process, one after the other. The folders have no
__init__.py files, so the test modules are loaded by name. From the top folder:
    python -B checks/run_tests.py              all test files
    python -B checks/run_tests.py test_r7      files whose name contains the text
Exit code 0 means that no test failed. Skipped tests are counted with their reasons.
"""
from collections import Counter
import json
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
MARK = "RESULT "
SECONDS = 600


def files():
    return [f"demo.{folder}.{path.stem}" for folder in ("stage5", "wording")
            for path in sorted((ROOT / "demo" / folder).glob("test_*.py"))]


def cases(suite):
    for item in suite:
        yield from cases(item) if isinstance(item, unittest.TestSuite) else [item]


def one(name):
    """Run one test module in this process and print its counts as one JSON line.

    The tests listed in skipped_tests.json cannot run in this copy. They are marked as skipped
    here, with the reason, so that the test files stay as they are.
    """
    sys.path.insert(0, str(ROOT))
    suite = unittest.defaultTestLoader.loadTestsFromName(name)
    groups = json.loads((ROOT / "checks" / "skipped_tests.json").read_text(encoding="utf-8"))
    skips = {test: group["reason"] for group in groups for test in group["tests"]}
    listed = {test for test in skips if test.startswith(name + ".")}
    for case in cases(suite):
        if case.id() in skips:
            method = case._testMethodName
            setattr(case, method, unittest.skip(skips[case.id()])(getattr(case, method)))
            listed.discard(case.id())
    result = unittest.TextTestRunner(verbosity=0).run(suite)
    failed = {getattr(case, "test_case", case).id() for case, _ in result.failures + result.errors}
    failed |= {test + " (listed as skipped, but not found)" for test in listed}
    print(MARK + json.dumps(dict(
        run=result.testsRun,
        failed=sorted(failed),
        skipped=[reason for _, reason in result.skipped])), flush=True)


def child(name):
    try:
        done = subprocess.run([sys.executable, "-B", str(pathlib.Path(__file__).resolve()), "--one", name],
                              cwd=ROOT, capture_output=True, text=True, errors="replace", timeout=SECONDS)
    except subprocess.TimeoutExpired:
        return dict(run=0, failed=[name + " (time limit)"], skipped=[]), ""
    line = next((x for x in reversed(done.stdout.split("\n")) if x.startswith(MARK)), None)
    if line is None:
        return dict(run=0, failed=[name + " (did not finish)"], skipped=[]), done.stderr
    return json.loads(line[len(MARK):]), done.stderr


def main():
    wanted = sys.argv[1:]
    names = [n for n in files() if not wanted or any(text in n.rsplit(".", 1)[1] for text in wanted)]
    run, failed, skipped = 0, [], []
    for name in names:
        row, errors = child(name)
        run += row["run"]
        failed += row["failed"]
        skipped += row["skipped"]
        if row["failed"]:
            print(errors[-3000:], flush=True)
    print(f"files {len(names)}, tests {run}, passed {run - len(failed) - len(skipped)}, "
          f"failed or errors {len(failed)}, skipped {len(skipped)}")
    for name in failed:
        print("  failed: " + name)
    for reason, number in sorted(Counter(skipped).items()):
        print(f"  skipped {number}: {reason}")
    return 1 if failed else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--one"]:
        one(sys.argv[2])
    else:
        sys.exit(main())
