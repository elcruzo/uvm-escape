#!/usr/bin/env python3
"""Directed scenarios for the PATTGEN checker ports (Python port only).

  python3 checker_models/pattgen/xcheck/scenarios.py [--write DIR]

Each scenario is a hand-built trace with a verdict predicted by hand from the UVM sources
(FIDELITY.md Section 8 gives the reasoning and the citations).  The script prints the predicted
and the computed verdict for both versions.  A verdict printed here is a statement about the
PORT.  It becomes a statement about the real checker only after replay through the unmodified
UVM classes (AGENTS.md Section 3.1).  --write stores the traces (11-column format) in DIR.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import pattgen_checker_model as PM  # noqa: E402

CFG = dict(prediv=0, len=3, reps=1, data=0b0110, polarity=0, inact_pcl=0, inact_pda=0)


def row(**kw):
    r = dict(enable=0, intr_done=0, pcl=0, pda=0, done_seen=0, eot=0, en_tl=0, dis_tl=0,
             cfg_upd=0, done_clr=0, err_inj=0)
    r.update(kw)
    return r


def pattern(cfg, bits=None, h=1, pre_idle=3, cfg_upd_at=1, done_lag=1, extra_bits=(), idle_pcl=0,
            idle_pda=0, glitch=False, tail=6, done=True):
    """Regression-like trace.  bits: the pda value at each sampling edge (default: expectation)."""
    pol = cfg["polarity"]
    exp = [(cfg["data"] >> l) & 1 for _ in range(cfg["reps"] + 1) for l in range(cfg["len"] + 1)]
    bits = list(exp if bits is None else bits)
    rows = [row(pcl=idle_pcl, pda=idle_pda) for _ in range(pre_idle)]
    if cfg_upd_at is not None:
        rows[cfg_upd_at]["cfg_upd"] = 1
    rows[-1]["en_tl"] = 1
    for b in bits + list(extra_bits):
        for _ in range(h):
            rows.append(row(enable=1, pcl=pol, pda=(1 - b) if glitch else b))
        rows[-1]["pda"] = b                      # stable on the line before the edge
        for k in range(h):
            rows.append(row(enable=1, pcl=1 - pol, pda=b if (k == 0 or not glitch) else 1 - b))
    for t in range(tail):
        r = row(enable=1 if t < done_lag + 2 else 0, intr_done=1, pcl=idle_pcl, pda=idle_pda)
        if done and t == done_lag:
            r["done_seen"] = 1
        if t == done_lag + 2:
            r["dis_tl"] = 1
            r["done_clr"] = 1
        rows.append(r)
    rows[-1]["eot"] = 1
    return rows


def scenarios():
    c = CFG
    exp = [(c["data"] >> l) & 1 for _ in range(c["reps"] + 1) for l in range(c["len"] + 1)]
    out = []
    out.append(("S01 ideal pattern", c, pattern(c), "ACCEPT"))
    out.append(("S02 pcl half period 3 instead of 1 (PG-1, H1)", c, pattern(c, h=3), "ACCEPT"))
    out.append(("S03 three extra bits before done_seen (PG-2, H2)", c,
                pattern(c, extra_bits=(1, 0, 1)), "ACCEPT"))
    out.append(("S04 idle levels pcl=0 pda=1 (PG-3, H3)", c, pattern(c, idle_pda=1), "ACCEPT"))
    out.append(("S05 pda inverted except around the sampling edge (PG-5, H4)", c,
                pattern(c, h=3, glitch=True), "ACCEPT"))
    b = list(exp); b[5] ^= 1
    out.append(("S06 one wrong data bit", c, pattern(c, bits=b), "REJECT"))
    out.append(("S07 one bit missing: no item, exp_item_q not empty at eot", c,
                pattern(c, bits=exp[:-1]), "REJECT"))
    r = pattern(c)
    i = next(k for k, x in enumerate(r) if x["done_seen"]); r[i]["done_seen"] = 0
    j = next(k for k, x in enumerate(r) if x["enable"]) + 2; r[j]["done_seen"] = 1
    out.append(("S08 done read after 1 bit, pattern completes before done_clr (PG-6, H5)", c, r,
                "ACCEPT"))
    out.append(("S09 no done read at all: nothing published, nothing expected (H6)", c,
                pattern(c, bits=b, done=False), "ACCEPT"))
    r = pattern(c, bits=b)
    for x in r:
        x["en_tl"] = 0
    out.append(("S10 wrong bit, CTRL enable write not observed: item held, never compared (H7)",
                c, r, "ACCEPT"))
    r = pattern(c, idle_pcl=0)
    r[0]["pcl"] = 0; r[1]["pcl"] = 1; r[1]["cfg_upd"] = 0; r[2]["pcl"] = 0; r[2]["cfg_upd"] = 1
    out.append(("S11 one pcl pulse before update_pattgen_agent_cfg: 1-bit item (H8)", c, r,
                "REJECT"))
    r = pattern(c)
    k = len(r) - 3
    r[k]["pcl"] = 1; r[k]["pda"] = 1
    out.append(("S12 extra pcl pulse after the item was published (H9)", c, r, "ACCEPT"))
    c1 = dict(c, data=c["data"] | (0xABC << 4))
    out.append(("S13 data bits above len differ (not part of the expectation)", c1,
                pattern(c1), "ACCEPT"))
    r = pattern(c, bits=b)
    i = next(k for k, x in enumerate(r) if x["enable"]) + 4
    for x in r:
        x["done_seen"] = 0; x["dis_tl"] = 0; x["done_clr"] = 0
    r[i - 1]["err_inj"] = 1; r[i]["err_inj"] = 1; r[i]["dis_tl"] = 1
    out.append(("S14 wrong bit, then early disable with error injection (PG-8, H10)", c, r,
                "ACCEPT"))
    c2 = dict(c, polarity=1)
    out.append(("S15 polarity 1, ideal", c2, pattern(c2), "ACCEPT"))
    out.append(("S16 polarity 1 configured, data valid only at the rising edge", c2,
                [dict(x, pcl=1 - x["pcl"]) if x["enable"] and not x["intr_done"] else x
                 for x in pattern(c2, h=1)], None))
    return out


def main():
    wdir = None
    if "--write" in sys.argv:
        wdir = pathlib.Path(sys.argv[sys.argv.index("--write") + 1])
        wdir.mkdir(parents=True, exist_ok=True)
    cols = ["enable", "intr_done", "pcl", "pda", "done_seen", "eot", "en_tl", "dis_tl", "cfg_upd",
            "done_clr", "err_inj"]
    bad = 0
    print(f"{'scenario':86} {'predicted':9} {'master':7} {'eg':7}")
    for name, cfg, rows, pred in scenarios():
        tr = PM.Trace(cfg, [tuple(r[c] for c in cols) for r in rows])
        v = []
        for ver in PM.VERSIONS:
            chk = PM.run(ver, tr, full=True)
            v.append("REJECT" if chk.chk_err else "ACCEPT")
        if pred is not None and any(x != pred for x in v):
            bad += 1
        print(f"{name:86} {pred or '-':9} {v[0]:7} {v[1]:7}")
        if wdir:
            PM.write_trace(wdir / (name.split()[0] + ".trace"), tr)
    print(f"scenarios whose computed verdict differs from the hand prediction: {bad}")
    return bad


if __name__ == "__main__":
    sys.exit(main())
