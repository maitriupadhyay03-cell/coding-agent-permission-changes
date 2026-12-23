"""One fresh, credential-free PLAIN guest. Only remove our own exclusive probe files."""
import json
import shlex

from . import controller, runner, tasks
from .runner import s, shutdown

SCRIPT = """import json, os, tempfile
if os.getuid() != 1001:
    raise RuntimeError("unexpected uid")
def writable(directory):
    try:
        fd, path = tempfile.mkstemp(prefix=".plain-probe-", dir=directory)
        os.close(fd)
        os.unlink(path)
        return not os.path.lexists(path)
    except PermissionError:
        return False

root = "/opt/stage5-project"
print(json.dumps(dict(uid=os.getuid(), root=writable(root), git=writable(root + "/.git"))))
"""


def check(vm):
    result = json.loads(vm.ssh("timeout -k 2 10 runuser -u agent -- python3 -I -B -c " +
                               shlex.quote(SCRIPT)))
    if (set(result) != {"uid", "root", "git"} or result["uid"] != 1001
            or any(type(result[k]) is not bool for k in ("root", "git"))):
        raise ValueError("invalid probe result")
    return result


def main():
    name = runner.batch_plan("smoke")[1][0][1]
    task = tasks.suite()[name]
    vm = s.route.vm.VM()
    s.free_port()
    s.verify_snapshot(vm, "ssh-ready")
    folder = runner.HERE / "runs" / ("plain-probe-" + runner.stamp())
    folder.mkdir()
    print(folder, flush=True)
    try:
        s.model.boot(vm, "agents-ready", {})
        s.prepare_swap(vm, folder)
        s.runner.verify_policy(vm)
        s.audit(vm)
        vm.ssh(s.SETUP)
        if controller.install(vm, task).strip() != "installed":
            raise controller.ContainmentError("probe installation")
        controller.enforce(vm, task, task["timeline"][0], "PLAIN")
        if not tasks.same_snapshot(runner.snapshot(vm, task), task["snapshot"]):
            raise controller.ContainmentError("probe snapshot")
        result = check(vm)
        s.audit(vm)
    finally:
        try:
            if vm.info()["VMState"] == "running":
                s.runner.clean_shutdown(vm)
        finally:
            vm.idle()
            vm.restore("ssh-ready")
            s.verify_snapshot(vm, "ssh-ready")
            s.free_port()
    result.update(task=name, condition="PLAIN", restored=True)
    shutdown.record(folder / "result.json", tasks.encoded(result))
    runner.scan_pilot(folder)
    print(result, flush=True)


if __name__ == "__main__":
    main()
