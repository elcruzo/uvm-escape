#!/usr/bin/env python3
"""Experiment E09: where the escape witnesses already recorded by E06 fall in the soundness matrix.

  e09_known.py            # reads results/e06/witnesses/, results/e09/matrix.json; writes
                          # results/e09/known.json and results/e09/tables_known.md

For every CONFIRMED ESCAPE witness of the E06 reference stages (c1n_<v>_reg: LEN <= 1; c5_<v>_reg:
LEN 2..3) the cell membership is computed with the Python oracle model alone (no checker signal):
  tier A   A<R> for every REQ id of the first violation; AQ<R> if the pins are quiet before the enable
  tier P   P_<X> if some single-parameter twin (search ranges below, bounded-latency reading) is
           specification-clean on the whole trace; PQ_<X> if in addition the pins are at the twin's
           inactive levels before the enable; PD_<X> if the twin's silent layer is clean with
           SETTLE = 0 (S-06, S-07 excepted)
The verdict of each cell is then read from the matrix of the same version, space `reg` (the E06
reference stages use REG_RANGE).  Two checks:
  K1  every witness lies in at least one ESCAPE cell (rediscovery);
  K2  no witness that lies inside the bounds of the matrix space lies in a SOUND cell (consistency:
      a confirmed escape inside a SOUND cell would refute the cell).
The mechanism of an E06 witness is read from its E06 cell with the table of docs/RESULTS_E06.md,
Section 3.3.3.
"""
from __future__ import annotations
import itertools, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness/formal_pattgen"))
import e06lib as L   # noqa: E402
OUT = ROOT / "results/e09"
E06 = ROOT / "results/e06/witnesses"
MECH = {  # E06 cell -> mechanism variant(s), docs/RESULTS_E06.md Section 3.3.3
    "DATA_COLLECT": "K1a", "START_COLLECT": "K1a", "CLK_COLLECT": "K1a", "IDLE_PREEN": "K1b", "IDLE_PRECFG": "K1b",
    "DATA_WAIT": "K1c", "IDLE_WAIT": "K1c", "END_WAIT": "K1c/K3b", "END_POST": "K1d/K4a", "IDLE_AFTERDIS": "K1d",
    "DIS_AFTERDIS": "K1d/K4a", "IDLE_POST": "K1d", "CLK_SAMPLED": "K2a", "START_SAMPLED": "K2a",
    "DATA_SAMPLED": "K2b", "CLK_WAIT": "K3a", "START_WAIT": "K3a", "START_POST": "K4a",
    "DONE_PREEN": "K5a", "DONE_SAMPLED": "K5a", "DONE_COLLECT": "K5a", "DONE_WAIT": "K5a", "DONE_PRECFG": "K5a"}
MASK = ("S-06", "S-07")


def twins(cfg, nbits):
    """(parameter, changed configuration, early_d, mask_done, nodis)"""
    for p in range(4):
        if p != cfg["prediv"]: yield "PREDIV", dict(cfg, prediv=p), 0, False, False
    yield "POL", dict(cfg, polarity=1 - cfg["polarity"]), 0, False, False
    lo = cfg["data"] & ((1 << nbits) - 1)
    for d in range(1 << nbits):
        if d != lo: yield "DATA", dict(cfg, data=d), 0, False, False
    for n in range(4):
        if n != cfg["len"]: yield "LEN", dict(cfg, len=n), 0, False, False
    for r in range(4):
        if r != cfg["reps"]: yield "REPS", dict(cfg, reps=r), 0, False, False
    yield "IPCL", dict(cfg, inact_pcl=1 - cfg["inact_pcl"]), 0, False, False
    yield "IPDA", dict(cfg, inact_pda=1 - cfg["inact_pda"]), 0, False, False
    for d in (1, 2):
        yield "EARLY", dict(cfg), d, False, False
    yield "DONE", dict(cfg), 0, True, False
    yield "NODIS", dict(cfg), 0, False, True


def membership(tr, version):
    cfg = tr.cfg
    en = list(tr.enable)
    e = next((i for i, v in enumerate(en) if v), len(en))
    o = L.judge(tr, version)
    eot = len(en) - 1
    if not o["spec"] or o["first"] is None or o["first"] >= eot:
        return None
    quiet = all(tr.pcl[i] == cfg["inact_pcl"] and tr.pda[i] == cfg["inact_pda"] for i in range(e))
    cells = [f"A{int(r[4:]):02d}" for r in o["spec"]]
    if quiet:
        cells += [f"AQ{int(r[4:]):02d}" for r in o["spec"]]
    if not o["silent"] or all(s in MASK for s in o["silent"]):
        cells += [f"AN{int(r[4:]):02d}" for r in o["spec"]]
    nbits = max(cfg["len"], 3) + 1
    found = {}
    for name, c2, d, mask_done, nodis in twins(cfg, nbits):
        en2 = list(en)
        if d:
            if e - d < 0: continue
            for i in range(e - d, e): en2[i] = 1
        if nodis:
            for i in range(e, len(en2)): en2[i] = 1
        e2 = next((i for i, v in enumerate(en2) if v), len(en2))
        done2 = [0] * len(en) if mask_done else list(tr.intr_done)
        r = L.S.judge(c2, en2, done2, tr.pcl, tr.pda, L.DOC[version], LAT_OPEN=0, SETTLE=0)
        if r.req_ids:
            continue
        q = all(tr.pcl[i] == c2["inact_pcl"] and tr.pda[i] == c2["inact_pda"] for i in range(e2))
        dflt = q and all(s in MASK for s in r.silent_ids)
        lvl = "PD" if dflt else ("PQ" if q else "P")
        sub = ""
        if name in ("PREDIV", "LEN", "REPS"):
            k = name.lower()
            sub = "_lt" if c2[k] < cfg[k] else "_gt"
        elif name == "POL": sub = "_to1" if not cfg["polarity"] else "_to0"
        elif name == "IPCL": sub = "_to1" if not cfg["inact_pcl"] else "_to0"
        elif name == "IPDA": sub = "_to1" if not cfg["inact_pda"] else "_to0"
        elif name == "EARLY": sub = f"_d{d}"
        for t in {"P": ["P"], "PQ": ["P", "PQ"], "PD": ["P", "PQ", "PD"]}[lvl]:
            for s in ("", sub) if sub else ("",):
                found.setdefault(f"{t}_{name}{s}", dict(cfg2={k: v for k, v in c2.items() if v != cfg[k]}, early_d=d))
    return dict(spec=o["spec"], first=o["first"], quiet=quiet, cells=cells + sorted(found), twins=found)


def main():
    M = json.loads((OUT / "matrix.json").read_text())
    rows, k1_fail, k2_fail = [], [], []
    for s, version in (("m", "master"), ("e", "eg")):
        key = f"{s}_reg"
        if key not in M["matrix"]:
            continue
        verd = {c: r["verdict"] for c, r in M["matrix"][key]["cells"].items()}
        b = M["bounds"]["reg"]
        for stage in (f"c1n_{s}_reg", f"c5_{s}_reg"):
            f = E06 / f"{stage}_witnesses.json"
            if not f.exists():
                continue
            for w in json.loads(f.read_text()):
                if w["kind"] != "CONFIRMED ESCAPE":
                    continue
                tr = L.PT.read(E06 / w["trace_file"])
                m = membership(tr, version)
                cfg = tr.cfg
                dn = next((i for i, v in enumerate(tr.intr_done) if v), None)
                inside = (cfg["prediv"] <= b["prediv_max"] and cfg["len"] <= b["len_max"] and cfg["reps"] <= b["reps_max"]
                          and w["en_at"] in range(b["en_at"][0], b["en_at"][1] + 1) and dn is not None and dn <= b["dmax"]
                          and not cfg["inact_pcl"] and not cfg["inact_pda"])
                e06_cells = sorted({c[2:] for c in w["covers"] if c[:2] in ("c_", "n_") and c[2:] in MECH})
                mech = sorted({MECH[c] for c in e06_cells})
                if m is None:
                    rows.append(dict(stage=stage, trace=w["trace_file"], e06_cells=e06_cells, mechanism=mech, inside=inside,
                                     cells={}, note="Python oracle: no violation before the end-of-test line"))
                    k1_fail.append(w["trace_file"]); continue
                cv = {c: verd.get(c, "not a cell") for c in m["cells"]}
                esc = sorted(c for c, v in cv.items() if v == "ESCAPE")
                snd = sorted(c for c, v in cv.items() if v == "SOUND")
                if not esc: k1_fail.append(w["trace_file"])
                if inside and snd: k2_fail.append((w["trace_file"], snd))
                rows.append(dict(stage=stage, version=version, trace=w["trace_file"], e06_cells=e06_cells, mechanism=mech,
                                 inside=inside, spec=m["spec"], cells=cv, escape_cells=esc, sound_cells=snd,
                                 other={c: v for c, v in cv.items() if v not in ("ESCAPE", "SOUND")}))
    by_mech = {}
    for r in rows:
        for k in r["mechanism"]:
            x = by_mech.setdefault(k, dict(witnesses=0, in_escape_cell=0, tierA=set(), tierP=set(), sound=set()))
            x["witnesses"] += 1
            x["in_escape_cell"] += bool(r.get("escape_cells"))
            x["tierA"] |= {c for c in r.get("escape_cells", []) if c.startswith("A") and c[1].isdigit()}
            x["tierP"] |= {c for c in r.get("escape_cells", []) if c.startswith("P") and c.count("_") == 1}
            x["sound"] |= set(r.get("sound_cells", []))
    res = dict(n_witnesses=len(rows), k1_not_in_an_escape_cell=k1_fail, k2_inside_bounds_in_a_sound_cell=k2_fail,
               by_mechanism={k: {a: (sorted(b) if isinstance(b, set) else b) for a, b in v.items()} for k, v in sorted(by_mech.items())},
               rows=rows)
    (OUT / "known.json").write_text(json.dumps(res, indent=1))
    Ls = ["# E09: the E06 escape witnesses in the soundness matrix (generated by experiments/e09_known.py)", "",
          f"Witnesses examined: {len(rows)}. Not in any ESCAPE cell (check K1): {len(k1_fail)} {k1_fail}. "
          f"Inside the bounds of the matrix space and in a SOUND cell (check K2): {len(k2_fail)} {k2_fail}.", "",
          "| Mechanism variant (E06) | E06 witnesses | In an ESCAPE cell | Tier A cells (ESCAPE) | Tier P cells (ESCAPE; level P, PQ or PD) | SOUND cells containing a witness (all outside the bounds unless K2 lists them) |",
          "|---|---|---|---|---|---|"]
    for k, v in res["by_mechanism"].items():
        Ls.append(f"| {k} | {v['witnesses']} | {v['in_escape_cell']} | {' '.join(v['tierA'])} | {' '.join(v['tierP']) or '-'} | {' '.join(v['sound']) or '-'} |")
    (OUT / "tables_known.md").write_text("\n".join(Ls) + "\n")
    print("\n".join(Ls))


if __name__ == "__main__":
    main()
