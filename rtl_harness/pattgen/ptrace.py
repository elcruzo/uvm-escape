"""Access to the canonical PATTGEN trace format (harness/pattgen/INTERFACE.md, Section 4).

The reference implementation is tools/pattgen_trace.py. That file did not exist when this harness
was first written (2026-11-23) and appeared during the same session; this module re-exports it
and adds the column indices used by rtl_harness/pattgen and harness/replay_pattgen. If
tools/pattgen_trace.py cannot be imported, the local implementation below (written from
INTERFACE.md Section 4, same API: Trace, read, write, show) is used.

    key=value lines (prediv, len, reps, data, polarity, inact_pcl, inact_pda), a line '---', then
    one line per core-clock cycle after reset release:
        <enable> <intr_done> <pcl> <pda> [<done_seen> <eot>]

Line i holds the values during cycle i (INTERFACE.md Section 3).
"""
from __future__ import annotations
import dataclasses, pathlib, sys

EN, INTR, PCL, PDA, DONE_SEEN, EOT = range(6)

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools"))
try:
    from pattgen_trace import CFG_KEYS, CFG_DEFAULT, Trace, read, write, show  # noqa: F401
    SOURCE = "tools/pattgen_trace.py"
except ImportError:
    SOURCE = "rtl_harness/pattgen/ptrace.py (local fallback)"
    CFG_KEYS = ["prediv", "len", "reps", "data", "polarity", "inact_pcl", "inact_pda"]
    CFG_DEFAULT = dict(prediv=0, len=0, reps=0, data=0, polarity=0, inact_pcl=0, inact_pda=0)

    @dataclasses.dataclass
    class Trace:
        cfg: dict
        cycles: list  # tuples of 4 or 6 ints

        def col(self, i):
            return [c[i] for c in self.cycles]

        def copy(self):
            return Trace(dict(self.cfg), [tuple(c) for c in self.cycles])


    def read(path) -> Trace:
        cfg, cycles, body = dict(CFG_DEFAULT), [], False
        for line in pathlib.Path(path).read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line == "---":
                body = True
            elif not body:
                k, v = line.split("=")
                if k.strip() not in CFG_KEYS:
                    raise ValueError(f"unknown configuration key {k!r}")
                cfg[k.strip()] = int(v, 0)
            else:
                c = tuple(int(x) for x in line.split())
                if len(c) not in (4, 6) or any(x not in (0, 1) for x in c):
                    raise ValueError(f"bad cycle line {line!r}")
                cycles.append(c)
        return Trace(cfg, cycles)


    def write(path, tr: Trace):
        lines = [f"{k}={tr.cfg[k]:#x}" if k == "data" else f"{k}={tr.cfg[k]}" for k in CFG_KEYS]
        lines.append("---")
        lines += [" ".join(str(x) for x in c) for c in tr.cycles]
        pathlib.Path(path).write_text("\n".join(lines) + "\n")


    def show(tr: Trace, start=0, end=None) -> str:
        cyc = tr.cycles[start:end]
        n = len(cyc[0]) if cyc else 4
        names = ["enable   ", "intr_done", "pcl      ", "pda      ", "done_seen", "eot      "]
        return "\n".join(names[i] + " " + "".join(str(c[i]) for c in cyc) for i in range(n))
