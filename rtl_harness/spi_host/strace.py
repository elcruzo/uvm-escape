"""Access to the canonical SPI Host trace format (harness/spi_host/INTERFACE.md Section 7).

The reference implementation is tools/spi_host_trace.py (written by another agent). It did not
exist when this harness was first written (2026-11-24) and appeared during the same session.
Files are now read and written through it (SOURCE names the implementation in use); this module
converts between its `Line` objects and the tuples used by rtl_harness/spi_host and
harness/replay_spi_host, and adds the column indices. Checker-side extra tokens and unknown header
keys of the reference format are not carried. If tools/spi_host_trace.py cannot be imported, the
local implementation of INTERFACE.md Section 7 below is used. `strace.py --selfcheck <trace>...`
compares the two implementations on given files.

    # comment
    version=master|eg
    cpol= cpha= fullcyc= csnlead= csntrail= csnidle= clkdiv=      (decimal or 0x hexadecimal)
    ---
    <sck> <csb> <sd_o> <sd_en> <sd_i> <st_txstall> <st_rxstall> <st_active> [<event>]

Events: T:<data 8 hex>:<be 1 hex> | C:<len>:<dir>:<speed>:<csaat> (decimal) | R:<data 8 hex> | E.
Line i holds the values during core-clock cycle i (INTERFACE.md Section 4).
"""
from __future__ import annotations
import dataclasses, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools"))
try:
    import spi_host_trace as _ref
    SOURCE = "tools/spi_host_trace.py"
except ImportError:
    _ref = None
    SOURCE = "rtl_harness/spi_host/strace.py (local fallback)"
CFG_KEYS = ["version", "cpol", "cpha", "fullcyc", "csnlead", "csntrail", "csnidle", "clkdiv"]
CFG_DEFAULT = dict(version="master", cpol=0, cpha=0, fullcyc=0, csnlead=0, csntrail=0, csnidle=0, clkdiv=0)
SCK, CSB, SD_O, SD_EN, SD_I, TXSTALL, RXSTALL, ACTIVE, EVENT = range(9)


@dataclasses.dataclass
class Trace:
    cfg: dict
    lines: list  # tuples (sck, csb, sd_o, sd_en, sd_i, st_txstall, st_rxstall, st_active, event)
    #              event: None | ("T", data, be) | ("C", len, dir, speed, csaat) | ("R", data) | ("E",)

    def col(self, i):
        return [l[i] for l in self.lines]

    def copy(self):
        return Trace(dict(self.cfg), [tuple(l) for l in self.lines])

    def events(self, kind=None):
        return [(i, l[EVENT]) for i, l in enumerate(self.lines)
                if l[EVENT] is not None and (kind is None or l[EVENT][0] == kind)]

    @property
    def eot(self):
        e = self.events("E")
        return e[0][0] if e else None


def parse_event(tok):
    f = tok.split(":")
    if f[0] == "T" and len(f) == 3:
        return ("T", int(f[1], 16), int(f[2], 16))
    if f[0] == "C" and len(f) == 5:
        return ("C",) + tuple(int(x) for x in f[1:])
    if f[0] == "R" and len(f) == 2:
        return ("R", int(f[1], 16))
    if f == ["E"]:
        return ("E",)
    raise ValueError(f"bad event token {tok!r}")


def fmt_event(ev):
    if ev is None:
        return ""
    if ev[0] == "T":
        return f"T:{ev[1]:08x}:{ev[2]:x}"
    if ev[0] == "C":
        return "C:" + ":".join(str(x) for x in ev[1:])
    if ev[0] == "R":
        return f"R:{ev[1]:08x}"
    return "E"


def parse_line(line):
    f = line.split()
    if len(f) not in (8, 9):
        raise ValueError(f"bad trace line {line!r}")
    v = (int(f[0], 2), int(f[1], 2), int(f[2], 16), int(f[3], 16), int(f[4], 16), int(f[5], 2), int(f[6], 2),
         int(f[7], 2))
    if any(x not in (0, 1) for x in (v[0], v[1], v[5], v[6], v[7])) or any(len(x) != 1 for x in f[:8]):
        raise ValueError(f"bad trace line {line!r}")
    return v + (parse_event(f[8]) if len(f) == 9 else None,)


def _from_ref(rt) -> Trace:
    cfg = dict(CFG_DEFAULT)
    cfg.update({k: rt.cfg[k] for k in CFG_KEYS if k in rt.cfg})
    cfg["version"] = _ref.VERSIONS[rt.cfg.get("version", "master")]
    return Trace(cfg, [(l.sck, l.csb, l.sd_o, l.sd_en, l.sd_i, l.st_txstall, l.st_rxstall, l.st_active, l.event)
                       for l in rt.lines])


def _to_ref(tr: Trace):
    return _ref.Trace(dict(tr.cfg), [_ref.Line(*l[:8], event=l[8]) for l in tr.lines])


def loads(text) -> Trace:
    if _ref is not None:
        return _from_ref(_ref.parse(text))
    return loads_local(text)


def loads_local(text) -> Trace:
    cfg, lines, body = dict(CFG_DEFAULT), [], False
    for line in text.splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        if line == "---":
            body = True
        elif not body:
            k, v = (x.strip() for x in line.split("="))
            if k not in CFG_KEYS:
                raise ValueError(f"unknown header key {k!r}")
            cfg[k] = v if k == "version" else int(v, 0)
        else:
            lines.append(parse_line(line))
    if cfg["version"] not in ("master", "eg"):
        raise ValueError(f"bad version {cfg['version']!r}")
    return Trace(cfg, lines)


def read(path) -> Trace:
    return loads(pathlib.Path(path).read_text())


def fmt_line(l):
    s = f"{l[0]} {l[1]} {l[2]:x} {l[3]:x} {l[4]:x} {l[5]} {l[6]} {l[7]}"
    return s + (" " + fmt_event(l[8]) if l[8] is not None else "")


def dumps(tr: Trace, comment=None) -> str:
    if _ref is not None:
        return "".join(f"# {c}\n" for c in (comment or [])) + _ref.dumps(_to_ref(tr))
    return dumps_local(tr, comment)


def dumps_local(tr: Trace, comment=None) -> str:
    out = [f"# {c}" for c in (comment or [])]
    out += [f"{k}={tr.cfg[k]}" for k in CFG_KEYS] + ["---"] + [fmt_line(l) for l in tr.lines]
    return "\n".join(out) + "\n"


def write(path, tr: Trace, comment=None):
    pathlib.Path(path).write_text(dumps(tr, comment))


def show(tr: Trace, start=0, end=None) -> str:
    ls = tr.lines[start:end]
    rows = [("line/10 ", "".join(str(((start + i) // 10) % 10) for i in range(len(ls)))),
            ("line%10 ", "".join(str((start + i) % 10) for i in range(len(ls)))),
            ("sck     ", "".join(str(l[SCK]) for l in ls)), ("csb     ", "".join(str(l[CSB]) for l in ls)),
            ("sd_o[0] ", "".join(str(l[SD_O] & 1) for l in ls)), ("sd_en[0]", "".join(str(l[SD_EN] & 1) for l in ls)),
            ("sd_i[0] ", "".join(str(l[SD_I] & 1) for l in ls)), ("sd_i[1] ", "".join(str((l[SD_I] >> 1) & 1) for l in ls)),
            ("txstall ", "".join(str(l[TXSTALL]) for l in ls)), ("rxstall ", "".join(str(l[RXSTALL]) for l in ls)),
            ("active  ", "".join(str(l[ACTIVE]) for l in ls)),
            ("event   ", "".join((l[EVENT][0] if l[EVENT] else ".") for l in ls))]
    return "\n".join(a + " " + b for a, b in rows)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--selfcheck":
        for p in sys.argv[2:]:
            text = pathlib.Path(p).read_text()
            a, b = loads_local(text), _from_ref(_ref.parse(text))
            assert a == b, f"{p}: the two parsers differ"
            assert loads_local(_ref.dumps(_to_ref(a))) == a and _from_ref(_ref.parse(dumps_local(a))) == a, p
        print(f"{len(sys.argv) - 2} files: local and reference implementation agree (parse, and write/parse both ways)")
    else:
        for p in sys.argv[1:]:
            print(show(read(p)))
