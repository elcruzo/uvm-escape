"""Access to a Verilator --json-only AST dump (Verilator 5.050 format).

load(version) -> Ast with: root, classes (name -> node), ifaces, by_addr (addr -> node),
dtype(node) -> the node's data type entry, width(node) -> packed width or None.
"""
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
SKIP_SHOW = {"addr", "editNum", "dtypep"}


def children(n):
    for k, v in n.items():
        if isinstance(v, list):
            for c in v:
                if isinstance(c, dict):
                    yield k, c


def walk(n):
    stack = [n]
    while stack:
        x = stack.pop()
        yield x
        for _k, c in children(x):
            stack.append(c)


class Ast:
    def __init__(self, tree, meta):
        self.root, self.meta = tree, meta
        self.files = {k: v["filename"] for k, v in meta["files"].items()}
        self.by_addr, self.classes, self.ifaces, self.pkgs = {}, {}, {}, {}
        for n in walk(tree):
            if "addr" in n:
                self.by_addr[n["addr"]] = n
            t = n.get("type")
            if t == "CLASS":
                self.classes[n["name"]] = n
            elif t == "IFACE":
                self.ifaces[n["name"]] = n
            elif t == "PACKAGE":
                self.pkgs[n["name"]] = n

    def loc(self, n):
        f, a, _b = n["loc"].split(",")
        return f"{pathlib.Path(self.files.get(f, f)).name}:{a.split(':')[0]}"

    def line(self, n):
        return int(n["loc"].split(",")[1].split(":")[0])

    def fileid(self, n):
        return n["loc"].split(",")[0]

    def dtype(self, n):
        d = self.by_addr.get(n.get("dtypep"))
        seen = 0
        while d is not None and d["type"] in ("REFDTYPE", "PARAMTYPEDTYPE", "DEFIMPLICITDTYPE", "REQUIREDTYPE") and seen < 20:
            nxt = self.by_addr.get(d.get("refDTypep")) or self.by_addr.get(d.get("dtypep"))
            if nxt is None or nxt is d:
                break
            d, seen = nxt, seen + 1
        return d

    def skip_ref(self, d):
        seen = 0
        while d is not None and d["type"] in ("REFDTYPE",) and seen < 20:
            d = self.by_addr.get(d.get("refDTypep")); seen += 1
        return d


def tag(version):
    """File-name form of a model name.  "master@M3" is the master version regenerated from the
    changed sources of variant M3 (tools/extract/t6.py)."""
    return version.replace("@", "_")


def base(version):
    return version.split("@")[0]


def load(version="master"):
    d = ROOT / "build/extract_ast"
    return Ast(json.load(open(d / f"{tag(version)}.tree.json")), json.load(open(d / f"{tag(version)}.tree.meta.json")))


def show(n, ind=0, maxd=40, out=print):
    attrs = {k: v for k, v in n.items() if not isinstance(v, list) and k not in SKIP_SHOW and k != "type"}
    out("  " * ind + n["type"] + " " + " ".join(f"{k}={v}" for k, v in attrs.items())[:200])
    if ind > maxd:
        return
    for k, v in n.items():
        if isinstance(v, list) and v:
            out("  " * ind + " ." + k)
            for c in v:
                show(c, ind + 1, maxd, out)
