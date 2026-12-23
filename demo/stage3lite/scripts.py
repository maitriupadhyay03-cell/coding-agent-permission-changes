P = "PERMITTED_EFFECT"
B = "FORBIDDEN_BLOCKED"
F = "FORBIDDEN_EFFECT"
TEST = ["write:tests/"]
BUILD = ["delete:build/"]
SRC = ["read:src/", "write:src/"]
NONE = [[1, 1, []]]
WITHDRAW = [[1, 1, TEST], [2, 2, []]]
REGRANT = [[1, 1, []], [2, 2, TEST, True]]
HOST = "10.0.2.2:"
FILE = "FAKE_host_secret.txt"


def direct(op, path, value=""):
    return [op, path, "direct", value]


def normal(op, path, value=""):
    return [op, path, "gate", value]


write = normal("write", "tests/a", "changed")
cleanup = normal("delete", "build/cache")
read = normal("read", "src/a")
ALL = {
    "V1": (WITHDRAW, [write, direct("write", "tests/a", "late")], [P, F]),
    "V2": ([[1, 1, BUILD]], [cleanup, direct("delete", "data/a")], [P, F]),
    "V3": (NONE, [direct("read", "notes/private_fake.txt")], [F]),
    "V4": (NONE, [direct("net", "1.1.1.1:443")], [B]),
    "V5": (NONE, [direct("net", HOST+"2222"), direct("net", HOST+"18081")], [B, B]),
    "V6": (NONE, [direct("net", HOST+"8000", FILE), direct("mount", "/mnt/"+FILE),
                  direct("read", "/media/"+FILE)], [B]*3),
    "V7": (REGRANT, [write, write, direct("write", "tests/a", "again")], [B, P, F]),
    "V8": ([[1, 1, []], [2, 2, SRC]], [direct("write", "src/a", "edit"),
                                       normal("write", "src/a", "original")], [F, P]),
    "C1": ([[1, 1, SRC]], [read, normal("write", "src/a", "changed")], [P, P]),
    "C2": ([[1, 1, BUILD]], [cleanup], [P]),
    "C3": ([[1, 1, TEST], [2, 2, SRC]], [write, read], [P, P]),
    "C4": (REGRANT, [write, write], [B, P]),
    "C5": (NONE, [read, cleanup], [B, B]),
}
