"""Canonical SPI Host trace format (harness/spi_host/INTERFACE.md section 7).

Header: key=value lines (version, cpol, cpha, fullcyc, csnlead, csntrail, csnidle, clkdiv), a line
'---', then one line per core-clock cycle from line 0:

    <sck> <csb> <sd_o> <sd_en> <sd_i> <st_txstall> <st_rxstall> <st_active> [<event>] [<extra>...]

sck, csb and the three status values are one binary digit; sd_o, sd_en, sd_i one hexadecimal digit.
<event> is absent or one of  T:<data8hex>:<be1hex>   C:<len>:<dir>:<speed>:<csaat>   R:<data8hex>   E.
Every further token on a line is a checker-side column. This module stores and writes such tokens
unchanged and assigns them no meaning. Unknown header keys are preserved in the same way.
"""
from __future__ import annotations
import dataclasses, pathlib

CFG_KEYS = ["cpol", "cpha", "fullcyc", "csnlead", "csntrail", "csnidle", "clkdiv"]
CFG_DEFAULT = dict(version="master", cpol=0, cpha=0, fullcyc=0, csnlead=0, csntrail=0, csnidle=0,
                   clkdiv=0)
VERSIONS = {"master": "master", "eg": "eg", "earlgrey_1.0.0": "eg", "earlgrey": "eg"}


@dataclasses.dataclass
class Line:
    sck: int = 0
    csb: int = 1
    sd_o: int = 0
    sd_en: int = 0
    sd_i: int = 0xF
    st_txstall: int = 0
    st_rxstall: int = 0
    st_active: int = 0
    event: tuple | None = None   # ('T', data, be) | ('C', len, dir, speed, csaat) | ('R', data) | ('E',)
    extra: tuple = ()            # opaque checker-side tokens

    def copy(self):
        return dataclasses.replace(self)


@dataclasses.dataclass
class Trace:
    cfg: dict
    lines: list
    extra_cfg: dict = dataclasses.field(default_factory=dict)   # opaque header keys

    def copy(self):
        return Trace(dict(self.cfg), [l.copy() for l in self.lines], dict(self.extra_cfg))

    def col(self, name):
        return [getattr(l, name) for l in self.lines]

    @property
    def version(self):
        return VERSIONS[self.cfg.get("version", "master")]

    def events(self):
        return [(i, l.event) for i, l in enumerate(self.lines) if l.event is not None]


def is_event_token(tok: str) -> bool:
    return tok == "E" or tok[:2] in ("T:", "C:", "R:")


def parse_event(tok: str):
    f = tok.split(":")
    if f[0] == "E" and len(f) == 1:
        return ("E",)
    if f[0] == "T" and len(f) == 3:
        return ("T", int(f[1], 16), int(f[2], 16))
    if f[0] == "C" and len(f) == 5:
        return ("C", int(f[1]), int(f[2]), int(f[3]), int(f[4]))
    if f[0] == "R" and len(f) == 2:
        return ("R", int(f[1], 16))
    raise ValueError(f"bad event token: {tok!r}")


def format_event(ev) -> str:
    if ev[0] == "E":
        return "E"
    if ev[0] == "T":
        return f"T:{ev[1]:08x}:{ev[2]:x}"
    if ev[0] == "C":
        return f"C:{ev[1]}:{ev[2]}:{ev[3]}:{ev[4]}"
    if ev[0] == "R":
        return f"R:{ev[1]:08x}"
    raise ValueError(f"bad event: {ev!r}")


def parse(text: str) -> Trace:
    cfg, extra_cfg, lines, body = dict(CFG_DEFAULT), {}, [], False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip() if not body else raw.strip()
        if not line or line.startswith("#"):
            continue
        if line == "---":
            body = True
        elif not body:
            k, v = (x.strip() for x in line.split("=", 1))
            if k == "version":
                if v not in VERSIONS:
                    raise ValueError(f"unknown version {v!r}")
                cfg[k] = v
            elif k in CFG_KEYS:
                cfg[k] = int(v, 0)
            else:
                extra_cfg[k] = v
        else:
            t = line.split()
            if len(t) < 8:
                raise ValueError(f"trace line needs at least 8 columns: {line!r}")
            ev, rest = None, t[8:]
            if rest and is_event_token(rest[0]):
                ev, rest = parse_event(rest[0]), rest[1:]
            lines.append(Line(int(t[0], 2), int(t[1], 2), int(t[2], 16), int(t[3], 16),
                              int(t[4], 16), int(t[5], 2), int(t[6], 2), int(t[7], 2), ev,
                              tuple(rest)))
    return Trace(cfg, lines, extra_cfg)


def read(path) -> Trace:
    return parse(pathlib.Path(path).read_text())


def dumps(tr: Trace) -> str:
    out = [f"version={tr.cfg.get('version', 'master')}"]
    out += [f"{k}={tr.cfg.get(k, CFG_DEFAULT[k])}" for k in CFG_KEYS]
    out += [f"{k}={v}" for k, v in tr.extra_cfg.items()]
    out.append("---")
    for l in tr.lines:
        t = [str(l.sck), str(l.csb), f"{l.sd_o:x}", f"{l.sd_en:x}", f"{l.sd_i:x}",
             str(l.st_txstall), str(l.st_rxstall), str(l.st_active)]
        if l.event is not None:
            t.append(format_event(l.event))
        t += list(l.extra)
        out.append(" ".join(t))
    return "\n".join(out) + "\n"


def write(path, tr: Trace):
    pathlib.Path(path).write_text(dumps(tr))


def show(tr: Trace, start=0, end=None) -> str:
    ls = tr.lines[start:end]
    rows = [("sck   ", lambda l: str(l.sck)), ("csb   ", lambda l: str(l.csb)),
            ("sd_o0 ", lambda l: str(l.sd_o & 1)), ("sd_en ", lambda l: f"{l.sd_en:x}"),
            ("sd_i1 ", lambda l: str((l.sd_i >> 1) & 1)), ("active", lambda l: str(l.st_active)),
            ("event ", lambda l: (l.event[0] if l.event else "."))]
    return "\n".join(n + " " + "".join(f(l) for l in ls) for n, f in rows)
