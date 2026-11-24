#!/usr/bin/env python3
"""Experiment E09, revision 2: the pre-registered grid (results/e09/PREREG_GRID.md).

  e09_grid.py run [--jobs 2] [--force]     # main stages, then controls and ablations (rule R3, R4)
  e09_grid.py report                       # results/e09/grid.json, results/e09/tables_grid.md

Everything this script does is fixed by the registration file; the script refuses to run when the
SHA-256 of that file or of harness/formal_matrix/pg_grid.sv differs from the value stored with the
first stage.
"""
from __future__ import annotations
import argparse, concurrent.futures as cf, hashlib, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness/formal_matrix"))
OUT = ROOT / "results/e09"
STG = OUT / "grid_stages"
SCR = ROOT / "build/formal_matrix"
PREREG = OUT / "PREREG_GRID.md"
VER = {"m": "master", "e": "eg"}
DEPTH, DMAX = 36, 22
BASE = ["MAX_PREDIV=1", "MAX_LEN=1", "MAX_REPS=1", "MAX_EN_AT=2", f"DMAX={DMAX}", f"TEND={DEPTH - 1}"]
LIMIT = 10800       # seconds; every stage is run to completion (a TIMEOUT stage is reported as such)
# Machine restart of 2026-11-24, about 11:03 local time (registration rule R6): the two stages that
# were in the solver have no terminal status and are run again from the start under a new job name.
# Their partial outputs (build/formal_matrix/g_m_noscn.out, g_e_nocmp.out) are not read.
RERUN = {"g_m_noscn": "_r2", "g_e_nocmp": "_r2"}

# Standing after the second audit (docs/AUDIT_E09_02.md Sections 5.5, 5.6; secondhand: the audit's
# replays, not reproduced by this script).  These node cells are SOUND by the registered rule R2
# (escape cover unreached, vacuity witness rejected, a planted defect opens the cell) and are NOT
# soundness statements.  They are reported with their own verdict and are not counted as SOUND.
#   LEGAL-REJECTED  the real classes also reject the legal trace of the same programmed
#                   configuration (node N010: 14 of 14 in-cell default waveforms per version)
#   ORACLE-THINNED  the oracle is silent on most default waveforms of the twin, which the real
#                   classes accept (earlgrey node N101: 24 of 32 longer-LEN and 24 of 24 doubled-REPS
#                   waveforms accepted and outside the cell)
QUALIFIED = {
    "m": {"N010_PQ_REPS_gt": "LEGAL-REJECTED", "N010_PD_REPS_gt": "LEGAL-REJECTED"},
    "e": {"N010_PQ_REPS_gt": "LEGAL-REJECTED", "N010_PD_REPS_gt": "LEGAL-REJECTED",
          "N101_PD_LEN": "ORACLE-THINNED", "N101_PD_LEN_gt": "ORACLE-THINNED", "N101_PD_REPS": "ORACLE-THINNED"},
}
# Legal traces (unmodified RTL in the programmed configuration, enable on line 1 or 2) on the real
# classes, per node: (accepted, rejected), both versions alike.  Source: docs/AUDIT_E09_02.md Section 5.3
# (secondhand).  A node in which legal traces are rejected yields no soundness statement.
LEGAL = {"N000": (8, 0), "N001": (8, 0), "N010": (10, 22), "N011": (4, 4), "N100": (64, 0), "N101": (120, 0),
         "N110": (8, 0), "N111": (8, 0)}


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def sig():
    return dict(prereg_sha256=sha(PREREG), pg_grid_sha256=sha(ROOT / "harness/formal_matrix/pg_grid.sv"))


def candidates(s):
    """Cells of the main stage of version s with unreached escape cover and reached vacuity cover."""
    r = json.loads((STG / f"g_{s}_main.json").read_text())
    c = r["covers"]
    return sorted(k[2:] for k, v in c.items() if k.startswith("e_") and v is None and c.get("v_" + k[2:]) is not None) \
        if r["status"] == "DONE" else []


def msel_range(s):
    import gen_pg_grid as G
    k = {name: m for name, m, _ in G.cells()}
    ms = [k[c] for c in candidates(s)]
    return (min(ms), max(ms)) if ms else None


def stages(kind):
    st = []
    for s in VER:
        d = ["CHECKER_EG"] if s == "e" else []
        if kind == "main":
            st.append(dict(name=f"g_{s}_main", v=s, defines=d, params=BASE + ["MSEL_MIN=1", "MSEL_MAX=10"], cdir=None))
        else:
            rng = msel_range(s)
            if rng is None:
                continue
            p = BASE + [f"MSEL_MIN={rng[0]}", f"MSEL_MAX={rng[1]}"]
            for k in ("nocmp", "noeot"):
                st.append(dict(name=f"g_{s}_{k}", v=s, defines=d, params=p, cdir=f"build/formal_matrix/ctl_{k}"))
            st.append(dict(name=f"g_{s}_race", v=s, defines=d + ["RACE"], params=p, cdir=None))
            st.append(dict(name=f"g_{s}_noscn", v=s, defines=d + ["NOSCN"], params=p, cdir=None))
    return st


def run_stage(st, force):
    import run_mx as RM, validate_mx as VM
    key = dict(sig(), defines=st["defines"], params=st["params"], checker_dir=st["cdir"] or "live", depth=DEPTH)
    jf = STG / f"{st['name']}.json"
    res = json.loads(jf.read_text()) if jf.exists() else None
    if not force and res and all(res.get(k) == v for k, v in key.items()) and res.get("status") in ("DONE", "TIMEOUT"):
        print(f"[{st['name']}] stored result kept", flush=True); return res
    job = st["name"] + RERUN.get(st["name"], "")
    res = RM.run(job, DEPTH, "pg_grid", st["cdir"] and str(ROOT / st["cdir"]), "yices", LIMIT, st["defines"], st["params"])
    res.update(name=st["name"], job_name=job)
    if res["status"] == "VOID":
        raise SystemExit(f"{st['name']}: VOID: {res['void_reason']}")
    res.update(key, version=VER[st["v"]])
    validate = st["name"].endswith("_main")
    if not validate and st["cdir"] is None:      # ablation: validate only if a candidate cell opened
        validate = any(res["covers"].get("e_" + c) is not None for c in candidates(st["v"]))
    if validate:
        wit = VM.main(SCR / job, VER[st["v"]], out=OUT / "grid_witnesses", quiet=True)
        res["witnesses"] = [
            {k: w[k] for k in ("witness", "covers", "kind", "why_not", "cfg", "events", "uvm_verdict", "uvm_n_compared",
                               "sequence_order_ok", "race_dependent", "trace_file", "lines", "twin")} |
            dict(spec=w["oracle_default"]["spec"], first=w["oracle_default"]["first"],
                 port_rejects=w["python_port"]["rejects"], baseline=w["baseline_spec"],
                 report=(w.get("uvm_reports") or [""])[0][:160]) for w in wit]
    STG.mkdir(parents=True, exist_ok=True)
    jf.write_text(json.dumps(res, indent=1))
    print(f"[{st['name']}] {res['status']} wall={res['wall_s']}s reached={res['n_reached']} unreached={res['n_unreached']} "
          f"kinds={sorted({w['kind'] for w in res.get('witnesses', [])})}", flush=True)
    return res


def run(jobs, force):
    import gen_pg_grid, make_controls
    cur = (ROOT / "harness/formal_matrix/pg_grid.sv").read_text()
    gen_pg_grid.main()
    assert (ROOT / "harness/formal_matrix/pg_grid.sv").read_text() == cur, "pg_grid.sv differs from its template"
    assert PREREG.exists(), "registration file missing"
    for k in ("nocmp", "noeot"):
        make_controls.make(k)
    for kind in ("main", "rest"):
        with cf.ThreadPoolExecutor(jobs) as ex:
            list(ex.map(lambda s: run_stage(s, force), stages(kind)))


def report():
    import gen_pg_grid as G
    res = {}
    L = ["# E09 grid tables (generated by experiments/e09_grid.py report; do not edit)", "",
         f"Registration: `results/e09/PREREG_GRID.md`, SHA-256 `{sha(PREREG)}`; `pg_grid.sv` SHA-256 "
         f"`{sha(ROOT / 'harness/formal_matrix/pg_grid.sv')}`.", "", "## 1. Stages", "",
         "| Stage | Status | Wall (s) | Defines | Params (msel) | Reached | Unreached | c_long | c_nocmp |", "|---|---|---|---|---|---|---|---|---|"]
    S = {}
    for f in sorted(STG.glob("g_*.json")):
        r = json.loads(f.read_text()); S[r["name"]] = r
        ok = all(r.get(k) == v for k, v in sig().items())
        L.append(f"| `{r['name']}` | {r['status']}{'' if ok else ' (other revision)'} | {r['wall_s']} | {' '.join(r['defines']) or '-'} | "
                 f"{' '.join(p for p in r['params'] if p.startswith('MSEL'))} | {r['n_reached']} | {r['n_unreached']} | "
                 f"{r['covers'].get('c_long', 'absent')} | {r['covers'].get('c_nocmp', 'absent')} |")
    base = [c for c, _, _ in G.base_cells()]
    for s in VER:
        m = S.get(f"g_{s}_main")
        if not m:
            continue
        cov, wit, done = m["covers"], m.get("witnesses", []), m["status"] == "DONE"
        ctl = {k: S.get(f"g_{s}_{k}") for k in ("nocmp", "noeot", "race", "noscn")}
        cells = {}
        for n in G.NODES:
            nn = G.node_name(n)
            for b in base:
                c = f"{nn}_{b}"
                e, v = cov.get("e_" + c, "absent"), cov.get("v_" + c, "absent")
                rec = dict(e=e, v=v)
                if isinstance(e, int):
                    ws = [w for w in wit if "e_" + c in w["covers"]]
                    ok = [w for w in ws if w["kind"] == "CONFIRMED ESCAPE"]
                    rec["verdict"] = "ESCAPE" if ok else "NOT DECIDED"
                    w = (ok or ws or [None])[0]
                    if w:
                        rec["witness"] = dict(trace=w["trace_file"], cfg=w["cfg"], spec=w["spec"], uvm=w["uvm_verdict"],
                                              n_compared=w["uvm_n_compared"], why_not=w["why_not"])
                elif not done or e == "absent":
                    rec["verdict"] = "NOT DECIDED"
                elif isinstance(v, int):
                    det = [w for w in wit if "v_" + c in w["covers"] and w["kind"] == "DETECTED"]
                    opened = {k: ctl[k]["covers"].get("e_" + c) for k in ("nocmp", "noeot")
                              if ctl[k] and isinstance(ctl[k]["covers"].get("e_" + c), int)}
                    abl = {}
                    for k in ("race", "noscn"):
                        r = ctl[k]
                        if not r or ("e_" + c) not in r["covers"] and r["status"] != "DONE":
                            abl[k] = "not run" if not r else "undecided (%s)" % r["status"]
                        else:
                            x = r["covers"].get("e_" + c)
                            abl[k] = ("reached@%d" % x) if isinstance(x, int) else ("unreached" if r["status"] == "DONE" else "undecided (%s)" % r["status"])
                    adequacy = cov.get("c_long", 0) is None and isinstance(cov.get("c_max_" + nn), int)
                    rec.update(vacuity_step=v, vacuity_replay=det[0]["uvm_verdict"] if det else None,
                               vacuity_trace=det[0]["trace_file"] if det else None, planted=opened,
                               planted_status={k: (ctl[k]["status"] if ctl[k] else "not run") for k in ("nocmp", "noeot")},
                               ablation=abl, bound_adequacy=adequacy)
                    rec["verdict"] = "SOUND" if det and opened and adequacy else "NOT DECIDED"
                    rec["registered_verdict"] = rec["verdict"]
                    if rec["verdict"] == "SOUND" and c in QUALIFIED[s]:
                        rec["verdict"] = QUALIFIED[s][c]
                else:
                    rec["verdict"] = "EMPTY"
                cells[c] = rec
        res[s] = dict(cells=cells, c_max={G.node_name(n): cov.get("c_max_" + G.node_name(n)) for n in G.NODES},
                      witness_kinds={k: sum(w["kind"] == k for w in wit) for k in sorted({w["kind"] for w in wit})})
        sym = {"SOUND": "S", "ESCAPE": "E", "EMPTY": "0", "NOT DECIDED": "?", "LEGAL-REJECTED": "L", "ORACLE-THINNED": "T"}
        L += ["", f"## 2{'ab'[list(VER).index(s)]}. Map, {VER[s]} (S = SOUND, E = ESCAPE, 0 = EMPTY, ? = NOT DECIDED, L = unreached and legal traces of the node rejected, T = unreached and class thinned by the oracle; L and T are SOUND by the registered rule and are not soundness statements, docs/AUDIT_E09_02.md Sections 5.5, 5.6; node = POLARITY, INACTIVE_LEVEL_PCL, INACTIVE_LEVEL_PDA)", "",
              "Legal traces of each node on the real classes, accepted / rejected (docs/AUDIT_E09_02.md Section 5.3, secondhand): "
              + ", ".join(f"{n} {a} / {r}" for n, (a, r) in LEGAL.items()) + ".", "",
              "Verdict counts: " + ", ".join(f"{k} {v}" for k, v in sorted(__import__("collections").Counter(r["verdict"] for r in cells.values()).items())) + ".", "",
              f"Witness kinds of the main stage: {res[s]['witness_kinds']}. c_max per node: {res[s]['c_max']}.", "",
              "| Cell | " + " | ".join(G.node_name(n) for n in G.NODES) + " |", "|---|" + "---|" * 8]
        for b in base:
            L.append(f"| `{b}` | " + " | ".join(sym[cells[f'{G.node_name(n)}_{b}']["verdict"]] for n in G.NODES) + " |")
        L += ["", f"### Node cells with unreached escape cover and reached vacuity cover, {VER[s]}", "",
              "| Node cell | Vacuity step | Vacuity witness on the real classes | Planted defect that opens it (step) | Control stage status (nocmp / noeot) | Without NORACE | Without the coincidence assumption | Bound adequacy |",
              "|---|---|---|---|---|---|---|---|"]
        for c, r in cells.items():
            if "vacuity_step" in r:
                L.append(f"| `{c}` {'' if r['verdict'] == 'SOUND' else '(' + r['verdict'] + ')'} | {r['vacuity_step']} | {r['vacuity_replay']} (`{r['vacuity_trace']}`) | "
                         + (", ".join(f"{k} ({x})" for k, x in r["planted"].items()) or "none") +
                         f" | {r['planted_status']['nocmp']} / {r['planted_status']['noeot']} | {r['ablation']['race']} | {r['ablation']['noscn']} | {r['bound_adequacy']} |")
        nd = [c for c, r in cells.items() if r["verdict"] == "NOT DECIDED"]
        L += ["", f"NOT DECIDED node cells, {VER[s]}: {len(nd)} {nd[:20]}"]
    (OUT / "grid.json").write_text(json.dumps(dict(sig=sig(), bounds=dict(depth=DEPTH, dmax=DMAX, params=BASE), result=res), indent=1))
    (OUT / "tables_grid.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "report"]); ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    run(a.jobs, a.force) if a.cmd == "run" else report()
