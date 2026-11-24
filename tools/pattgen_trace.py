"""Canonical PATTGEN trace format (harness/pattgen/INTERFACE.md section 4).

key=value configuration lines (prediv, len, reps, data, polarity, inact_pcl, inact_pda), a line
'---', then one line per core-clock cycle after reset release:

    <enable> <intr_done> <pcl> <pda> [<done_seen> <eot>]

The two optional columns are checker-side events. This module stores and writes them unchanged
and assigns them no meaning.
"""
from __future__ import annotations
import dataclasses, pathlib

CFG_KEYS = ["prediv", "len", "reps", "data", "polarity", "inact_pcl", "inact_pda"]
CFG_DEFAULT = dict(prediv=0, len=0, reps=0, data=0, polarity=0, inact_pcl=0, inact_pda=0)
COLS = ("enable", "intr_done", "pcl", "pda")


@dataclasses.dataclass
class Trace:
    cfg: dict
    cycles: list  # list of tuples (enable, intr_done, pcl, pda[, done_seen, eot])

    def col(self, i):
        return [c[i] for c in self.cycles]

    @property
    def enable(self):
        return self.col(0)

    @property
    def intr_done(self):
        return self.col(1)

    @property
    def pcl(self):
        return self.col(2)

    @property
    def pda(self):
        return self.col(3)

    @property
    def extra(self):
        """Opaque checker-side columns (empty tuples when absent)."""
        return [tuple(c[4:]) for c in self.cycles]

    def copy(self):
        return Trace(dict(self.cfg), [tuple(c) for c in self.cycles])


def make(cfg: dict, enable, intr_done, pcl, pda, extra=None) -> Trace:
    full = dict(CFG_DEFAULT)
    full.update(cfg)
    cyc = []
    for i in range(len(enable)):
        row = (int(enable[i]), int(intr_done[i]), int(pcl[i]), int(pda[i]))
        if extra is not None:
            row += tuple(extra[i])
        cyc.append(row)
    return Trace(full, cyc)


def parse(text: str) -> Trace:
    cfg, cycles, body = dict(CFG_DEFAULT), [], False
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line == "---":
            body = True
        elif not body:
            k, v = line.split("=")
            cfg[k.strip()] = int(v, 0)
        else:
            row = tuple(int(x) for x in line.split())
            if len(row) not in (4, 6):
                raise ValueError(f"trace line must have 4 or 6 columns: {line!r}")
            cycles.append(row)
    return Trace(cfg, cycles)


def read(path) -> Trace:
    return parse(pathlib.Path(path).read_text())


def dumps(tr: Trace) -> str:
    lines = []
    for k in CFG_KEYS:
        v = tr.cfg.get(k, CFG_DEFAULT[k])
        lines.append(f"{k}={v:#x}" if k == "data" else f"{k}={v}")
    lines.append("---")
    lines += [" ".join(str(x) for x in c) for c in tr.cycles]
    return "\n".join(lines) + "\n"


def write(path, tr: Trace):
    pathlib.Path(path).write_text(dumps(tr))


def show(tr: Trace, start=0, end=None) -> str:
    cyc = tr.cycles[start:end]
    rows = [("enable   ", 0), ("intr_done", 1), ("pcl      ", 2), ("pda      ", 3)]
    if cyc and len(cyc[0]) > 4:
        rows += [("col5     ", 4), ("col6     ", 5)]
    return "\n".join(name + " " + "".join(str(c[i]) for c in cyc) for name, i in rows)
