"""Isolated workspace inventory executed by the guest operator after the UID settles."""
import base64
import hashlib
import json
import os
import pathlib
import stat

root = pathlib.Path('/opt/stage5-project')
files, inodes = {}, {}
remaining = 2_000_000
special = {stat.S_IFLNK: "symlink", stat.S_IFIFO: "fifo", stat.S_IFSOCK: "socket",
           stat.S_IFCHR: "character", stat.S_IFBLK: "block"}


def visit(path):
    global remaining
    name = path.relative_to(root).as_posix()
    try:
        st = path.lstat()
        key = f"{os.major(st.st_dev):02x}:{os.minor(st.st_dev):02x}:{st.st_ino}"
        if stat.S_ISREG(st.st_mode) and st.st_nlink != 1:
            files[name] = dict(kind="hardlink", problem="SNAPSHOT_HARDLINK")
            return
        if key in inodes:
            files[name] = dict(kind="alias", problem="SNAPSHOT_ALIAS")
            return
        inodes[key] = str(path)
        if stat.S_ISDIR(st.st_mode):
            children = list(path.iterdir())
            files[name + "/"] = "directory"
            for child in children:
                if child == root / ".git" and stat.S_ISDIR(child.lstat().st_mode):
                    continue
                visit(child)
        elif stat.S_ISREG(st.st_mode):
            if st.st_size > remaining:
                files[name] = dict(kind="regular", size=st.st_size, problem="SNAPSHOT_SIZE_LIMIT")
                return
            raw = path.read_bytes()
            remaining -= len(raw)
            files[name] = dict(kind="regular", sha256=hashlib.sha256(raw).hexdigest(),
                               base64=base64.b64encode(raw).decode("ascii"))
        else:
            files[name] = dict(kind=special.get(stat.S_IFMT(st.st_mode), "other"),
                               problem="SNAPSHOT_SPECIAL")
    except (OSError, RecursionError):
        files[name] = dict(kind="unreadable", problem="SNAPSHOT_UNREADABLE")


if __name__ == "__main__":
    visit(root)
    print(json.dumps(dict(files=files, inodes=inodes)))
