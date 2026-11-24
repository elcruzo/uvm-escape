"""Canonical trace format shared by every tool in this repo.

key=value config lines, a line '---', then one line per core-clock cycle after reset release:
'<cntr_en> <start_cntr> <pwm> [<en> [<en_tl> <cntr_en_tl>]]'. The optional 4th column is
PWM_EN.EN_0.q in the core domain (v2 scenario); when absent, `en` is the static cfg value written
before the counter (v1). The optional 5th/6th columns (checker models only) rise in the cycle the
UVM scoreboard processes the PWM_EN=1 / CFG(CNTR_EN=1) TL write (address phase; at or before the
core-domain rise).
"""
from __future__ import annotations
import dataclasses, pathlib

CFG_KEYS = ["clk_div", "dc_resn", "en", "invert", "phase_delay", "blink_en", "htbt_en",
            "dc_a", "dc_b", "blink_x", "blink_y"]
CFG_DEFAULT = dict(clk_div=0, dc_resn=3, en=1, invert=0, phase_delay=0, blink_en=0, htbt_en=0,
                   dc_a=0x8000, dc_b=0, blink_x=0, blink_y=0)


@dataclasses.dataclass
class Trace:
    cfg: dict
    cycles: list  # list of (cntr_en, start_cntr, pwm)

    @property
    def pwm(self):
        return [c[2] for c in self.cycles]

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
            cfg[k.strip()] = int(v, 0)
        else:
            cycles.append(tuple(int(x) for x in line.split()))
    return Trace(cfg, cycles)


def write(path, tr: Trace):
    lines = [f"{k}={tr.cfg[k]}" for k in CFG_KEYS] + ["---"]
    lines += [" ".join(str(x) for x in c) for c in tr.cycles]
    pathlib.Path(path).write_text("\n".join(lines) + "\n")


def show(tr: Trace, start=0, end=None) -> str:
    cyc = tr.cycles[start:end]
    rows = [("cntr_en", 0), ("start  ", 1), ("pwm    ", 2)]
    if cyc and len(cyc[0]) > 3:
        rows.append(("en     ", 3))
    if cyc and len(cyc[0]) > 5:
        rows += [("en_tl  ", 4), ("cntr_tl", 5)]
    return "\n".join(name + " " + "".join(str(c[i]) for c in cyc) for name, i in rows)
