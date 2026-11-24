#!/usr/bin/env python3
"""Experiment E09: requirement-by-requirement soundness matrix (design:
docs/DESIGN_SOUNDNESS_MATRIX.md; report: docs/RESULTS_E09.md).

  e09_matrix.py run   [--only PREFIX ...] [--force] [--jobs 2] [--solver yices]
  e09_matrix.py report

run:    executes the stages below (at most --jobs solver processes), validates every witness on the
        real UVM classes (harness/formal_matrix/validate_mx.py) and stores one JSON per stage in
        results/e09/stages/, the witness traces in results/e09/witnesses/.
report: computes the verdict of every cell (design Section 8.6) from the stored stages and writes
        results/e09/matrix.json and results/e09/tables.md.

Stages, per version v in {m (master), e (earlgrey_1.0.0)}:
  mx_<v>_full   the space of the design: PREDIV, LEN, REPS <= 1, en_at 1..2, both polarities, both
                inactive levels free, intr_done by line 22, depth 37.
  mx_<v>_reg    the same with inactive levels 0 (REG_RANGE: the values of the scoreboard-enabled
                regression tests).
  ct_<v>_<space>_<defect>   planted-defect controls: the same space and depth with a COPY of the
                checker port from build/formal_matrix/ctl_<defect>/ (make_controls.py).  A control
                only has to reach covers; it runs with a time limit and its unreached covers are
                not used.
"""
from __future__ import annotations
import argparse, concurrent.futures as cf, hashlib, json, pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness/formal_matrix"))
OUT = ROOT / "results/e09"
SCR = ROOT / "build/formal_matrix"
VER = {"m": "master", "e": "eg"}
DEFECTS = ("nocmp", "noeot", "both")
LAGS = dict(done_lag=[2, 3], dis_gap=[3, 4], cd0_lag=[1, 2], eot_lag=[1, 2])
LAG_SUM = 3 + 4 + 2 + 2
TWIN_LAT = 3          # largest latency of the twin's bounded reading at PREDIV <= 2: max(LAT_MAX, N) = 3


def space(defines, prediv=1, len_max=1, reps=1, en_max=2, msel=(0, 10), timeout=3000, versions=("m", "e")):
    """Bounds and the depth derived from them (design Section 8.3)."""
    t_max = 2 * (prediv + 1) * (len_max + 1) * (reps + 1)
    dmax = en_max + TWIN_LAT + t_max - 1 + 2          # longest legal completion of the twin, plus two lines
    depth = dmax + LAG_SUM + 3                        # eot line <= dmax + LAG_SUM; fin one step later; step = line + 1
    params = [f"MAX_PREDIV={prediv}", f"MAX_LEN={len_max}", f"MAX_REPS={reps}", f"MAX_EN_AT={en_max}",
              f"DMAX={dmax}", f"TEND={depth - 1}", f"MSEL_MIN={msel[0]}", f"MSEL_MAX={msel[1]}"]
    return dict(defines=list(defines), params=params, depth=depth, timeout=timeout, versions=versions,
                bounds=dict(prediv_max=prediv, len_max=len_max, reps_max=reps, en_at=[1, en_max], msel=list(msel),
                            t_max=t_max, dmax=dmax, depth=depth, **LAGS))


SPACES = {
    # the space of the design: both polarities, both inactive levels free
    "full":   space([]),
    # inactive levels 0: the values of the scoreboard-enabled regression tests (pattgen_channel_cfg.sv:22-25)
    "reg":    space(["REG_RANGE"]),
    # inactive levels 0 and POLARITY = 0
    "reg_p0": space(["REG_RANGE", "POL0"]),
}
BOUNDS = {k: v["bounds"] for k, v in SPACES.items()}
CTL_TIMEOUT = 300


def stages():
    st = []
    for sp, x in SPACES.items():
        for s in x["versions"]:
            d = x["defines"] + (["CHECKER_EG"] if s == "e" else [])
            st.append(dict(name=f"mx_{s}_{sp}", version=VER[s], space=sp, defines=d, params=x["params"],
                           depth=x["depth"], checker_dir=None, timeout=x["timeout"], control=None))
    return st


def control_stages(only_needed=True):
    """Planted-defect controls for the spaces that hold a cell with an unreached escape cover and a
    reached vacuity cover.  nocmp and noeot first; `both` only where a cell is opened by neither."""
    st = []
    for sp, x in SPACES.items():
        for s in x["versions"]:
            f = OUT / "stages" / f"mx_{s}_{sp}.json"
            if not f.exists():
                continue
            cov = json.loads(f.read_text())["covers"]
            cand = [c[2:] for c, v in cov.items() if c.startswith("e_") and v is None and cov.get("v_" + c[2:]) is not None]
            if only_needed and not cand:
                continue
            d = x["defines"] + (["CHECKER_EG"] if s == "e" else [])
            ks = ["nocmp", "noeot"]
            got = set()
            for k in ks:
                g = OUT / "stages" / f"ct_{s}_{sp}_{k}.json"
                if g.exists():
                    got |= {c for c in cand if json.loads(g.read_text())["covers"].get("e_" + c) is not None}
            if all((OUT / "stages" / f"ct_{s}_{sp}_{k}.json").exists() for k in ks) and set(cand) - got:
                ks.append("both")
            for k in ks:
                st.append(dict(name=f"ct_{s}_{sp}_{k}", version=VER[s], space=sp, defines=d, params=x["params"],
                               depth=x["depth"], checker_dir=f"build/formal_matrix/ctl_{k}", timeout=CTL_TIMEOUT, control=k))
    return st


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def provenance():
    files = ["harness/formal_matrix/pg_matrix.sv", "harness/formal_matrix/pg_matrix.sv.in",
             "harness/formal_matrix/gen_pg_matrix.py", "harness/formal_matrix/run_mx.py",
             "harness/formal_matrix/validate_mx.py", "harness/formal_matrix/make_controls.py",
             "spec_pattgen/pattgen_spec_oracle.sv", "spec_pattgen/pattgen_spec_model.py",
             "checker_models/pattgen/pattgen_checker_master.sv", "checker_models/pattgen/pattgen_checker_eg.sv",
             "checker_models/pattgen/pattgen_checker_model.py"]
    files += [f"build/formal_matrix/ctl_{k}/pattgen_checker_{x}.sv" for k in DEFECTS for x in ("master", "eg")]
    tools = subprocess.run(["docker", "run", "--rm", "tapeout-toolchain:20261123", "bash", "-c",
                            "yices --version | head -1; sby --version; yosys -V"], capture_output=True, text=True).stdout
    return dict(sha256={f: sha(ROOT / f) for f in files}, tools=tools.strip().splitlines(),
                image="tapeout-toolchain:20261123")


def run_stage(st, solver, force):
    import run_mx as RM, validate_mx as VM
    sig = dict(depth=st["depth"], defines=st["defines"], params=st["params"],
               checker_dir=st["checker_dir"] or "live", pg_matrix_sha256=sha(ROOT / "harness/formal_matrix/pg_matrix.sv"))
    jf = OUT / "stages" / f"{st['name']}.json"
    res = json.loads(jf.read_text()) if jf.exists() else None
    if not force and res and all(res.get(k) == v for k, v in sig.items()) and res.get("status") in ("DONE", "TIMEOUT"):
        print(f"[{st['name']}] stored result kept", flush=True)
        return res
    res = RM.run(st["name"], st["depth"], "pg_matrix", st["checker_dir"] and str(ROOT / st["checker_dir"]), solver,
                 st["timeout"], st["defines"], st["params"])
    if res["status"] == "VOID":
        raise SystemExit(f"{st['name']}: VOID run (undriven or implicit wire): {res['void_reason']}")
    res.update(sig, version=st["version"], space=st["space"], control=st["control"])
    if st["control"] is None:
        wit = VM.main(SCR / st["name"], st["version"], out=OUT / "witnesses", quiet=True)
        res["witnesses"] = [
            {k: w[k] for k in ("witness", "covers", "kind", "why_not", "cfg", "events", "uvm_verdict", "uvm_n_compared",
                               "sequence_order_ok", "race_dependent", "trace_file", "lines", "twin")} |
            dict(spec=w["oracle_default"]["spec"], first=w["oracle_default"]["first"],
                 silent=w["oracle_default"]["silent"], port_rejects=w["python_port"]["rejects"],
                 baseline=w["baseline_spec"], items=w.get("uvm_items"),
                 report=(w.get("uvm_reports") or [""])[0][:160]) for w in wit]
    (OUT / "stages").mkdir(parents=True, exist_ok=True)
    jf.write_text(json.dumps(res, indent=1))
    kinds = sorted({w["kind"] for w in res.get("witnesses", [])})
    print(f"[{st['name']}] {res['status']} wall={res['wall_s']}s reached={res['n_reached']} unreached={res['n_unreached']} "
          f"kinds={kinds}", flush=True)
    return res


def run(only, force, jobs, solver):
    import gen_pg_matrix, make_controls
    cur = (ROOT / "harness/formal_matrix/pg_matrix.sv").read_text()
    gen_pg_matrix.main()
    if (ROOT / "harness/formal_matrix/pg_matrix.sv").read_text() != cur:
        print("pg_matrix.sv regenerated: stored stages of the previous revision are rerun", flush=True)
    for k in DEFECTS:
        make_controls.make(k)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "provenance.json").write_text(json.dumps(provenance(), indent=1))
    sel = lambda L: [s for s in L if not only or any(s["name"].startswith(o) for o in only)]
    with cf.ThreadPoolExecutor(jobs) as ex:
        list(ex.map(lambda s: run_stage(s, solver, force), sel(stages())))
    for _ in range(2):          # second pass adds `both` where nocmp and noeot leave a cell closed
        with cf.ThreadPoolExecutor(jobs) as ex:
            list(ex.map(lambda s: run_stage(s, solver, force), sel(control_stages())))


# ---------------------------------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------------------------------
def cell_names():
    import gen_pg_matrix as G
    return [n for n, _ in G.cells()]


def verdicts(s, sp):
    """Verdict of every cell of version s in space sp (design Section 8.6)."""
    main = json.loads((OUT / "stages" / f"mx_{s}_{sp}.json").read_text())
    ctl = {}
    for k in DEFECTS:
        f = OUT / "stages" / f"ct_{s}_{sp}_{k}.json"
        if f.exists():
            ctl[k] = json.loads(f.read_text())
    cov, wit = main["covers"], main.get("witnesses", [])
    done = main["status"] == "DONE"
    long_ok = done and cov.get("c_long", 0) is None and cov.get("c_clean_max") is not None
    out = {}
    for c in cell_names():
        e, v = cov.get("e_" + c, "absent"), cov.get("v_" + c, "absent")
        rec = dict(e_step=e if isinstance(e, int) else None, v_step=v if isinstance(v, int) else None)
        if isinstance(e, int):
            ws = [w for w in wit if "e_" + c in w["covers"]]
            ok = [w for w in ws if w["kind"] == "CONFIRMED ESCAPE"]
            w = (ok or ws or [None])[0]
            rec["verdict"] = "ESCAPE" if ok else "NOT DECIDED (candidate not confirmed)"
            if w:
                rec["witness"] = dict(trace=w["trace_file"], cfg=w["cfg"], events=w["events"], spec=w["spec"],
                                      first=w["first"], uvm=w["uvm_verdict"], n_compared=w["uvm_n_compared"],
                                      order_ok=w["sequence_order_ok"], race=w["race_dependent"], twin=w["twin"],
                                      baseline=w["baseline"], why_not=w["why_not"])
        elif not done:
            rec["verdict"] = "NOT DECIDED (run %s)" % main["status"]
        elif e is None and isinstance(v, int):
            ws = [w for w in wit if "v_" + c in w["covers"]]
            det = [w for w in ws if w["kind"] == "DETECTED"]
            opened = sorted(k for k, r in ctl.items() if isinstance(r["covers"].get("e_" + c), int))
            rec["controls"] = dict(vacuity_step=v, vacuity_replay=(det[0]["uvm_verdict"] if det else None),
                                   vacuity_trace=(det[0]["trace_file"] if det else None),
                                   planted_defect_opens=opened,
                                   planted_steps={k: ctl[k]["covers"].get("e_" + c) for k in opened},
                                   bound_adequacy=long_ok, void=False)
            ok = bool(det) and bool(opened) and long_ok
            rec["verdict"] = "SOUND" if ok else "NOT DECIDED (control missing)"
        elif e is None and v is None:
            rec["verdict"] = "EMPTY"
        else:
            rec["verdict"] = "NOT DECIDED (cover absent)"
        out[c] = rec
    meta = dict(stage=main["name"], status=main["status"], wall_s=main["wall_s"], depth=main["depth"],
                defines=main["defines"], params=main["params"],
                c_long=cov.get("c_long", "absent"), c_clean=cov.get("c_clean"), c_clean_max=cov.get("c_clean_max"),
                c_nocmp=cov.get("c_nocmp", "absent"),
                controls={k: dict(status=r["status"], wall_s=r["wall_s"], last_step=r.get("last_step_started"))
                          for k, r in ctl.items()},
                witness_kinds={k: sum(w["kind"] == k for w in wit) for k in sorted({w["kind"] for w in wit})})
    return meta, out


SHORT = {"SOUND": "SOUND", "ESCAPE": "ESCAPE", "EMPTY": "EMPTY"}


def fmt(rec):
    v = rec["verdict"]
    if v == "ESCAPE":
        return f"ESCAPE@{rec['e_step']}"
    if v == "SOUND":
        c = rec["controls"]
        return f"SOUND (v@{c['vacuity_step']}; {'+'.join(c['planted_defect_opens'])})"
    return SHORT.get(v, v)


def report():
    import gen_pg_matrix as G
    M = {}
    lines = ["# E09 tables (generated by experiments/e09_matrix.py report; do not edit)", ""]
    for s, v in VER.items():
        for sp in SPACES:
            if s not in SPACES[sp]["versions"] or not (OUT / "stages" / f"mx_{s}_{sp}.json").exists():
                continue
            meta, cells = verdicts(s, sp)
            M[f"{s}_{sp}"] = dict(meta=meta, cells=cells)
    (OUT / "matrix.json").write_text(json.dumps(dict(bounds=BOUNDS, matrix=M), indent=1))
    keys = list(M)
    lines += ["## 1. Stages", "", "| Stage | Status | Wall (s) | Depth | Defines | c_long | c_clean | c_clean_max | c_nocmp | Witness kinds | Controls |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k in keys:
        m = M[k]["meta"]
        lines.append(f"| `{m['stage']}` | {m['status']} | {m['wall_s']} | {m['depth']} | {' '.join(m['defines']) or '-'} | "
                     f"{m['c_long']} | {m['c_clean']} | {m['c_clean_max']} | {m['c_nocmp']} | {m['witness_kinds']} | "
                     + "; ".join(f"{d}: {c['status']} {c['wall_s']} s" for d, c in m["controls"].items()) + " |")
    lines += ["", "## 2. Tier A (attribution cells)", "", "| Cell | " + " | ".join(keys) + " |", "|---|" + "---|" * len(keys)]
    for r in G.REQS:
        for t in ("A", "AN", "AQ"):
            c = f"{t}{r:02d}"
            lines.append(f"| `{c}` | " + " | ".join(fmt(M[k]["cells"][c]) for k in keys) + " |")
    lines += ["", "## 3. Tier P (single-parameter cells)", "", "| Cell | Requirement | " + " | ".join(keys) + " |",
              "|---|---|" + "---|" * len(keys)]
    for _, name, req in G.MUT:
        for suf in [""] + ["_" + x for x, _ in G.SUB.get(name, [])]:
            for t in ("P", "PQ", "PD"):
                c = f"{t}_{name}{suf}"
                lines.append(f"| `{c}` | {req} | " + " | ".join(fmt(M[k]["cells"][c]) for k in keys) + " |")
    lines += ["", "## 4. Witnesses of the ESCAPE cells", "",
              "| Space | Cell | Step | Configuration | REQ ids (Python oracle) | First line | Real classes | n_compared | Trace |", "|---|---|---|---|---|---|---|---|---|"]
    for k in keys:
        for c, rec in M[k]["cells"].items():
            w = rec.get("witness")
            if rec["verdict"] == "ESCAPE" and w:
                cfg = " ".join(f"{a}={b}" for a, b in w["cfg"].items())
                lines.append(f"| {k} | `{c}` | {rec['e_step']} | {cfg} | {' '.join(x[4:] for x in w['spec'])} | {w['first']} | "
                             f"{w['uvm']} | {w['n_compared']} | `{w['trace']}` |")
    lines += ["", "## 5. Controls of the SOUND cells", "",
              "| Space | Cell | Vacuity step | Vacuity witness on the real classes | Planted defect that opens the cell (step) | c_long unreached and c_clean_max reached | Vacuity trace |",
              "|---|---|---|---|---|---|---|"]
    for k in keys:
        for c, rec in M[k]["cells"].items():
            if "controls" in rec:
                x = rec["controls"]
                lines.append(f"| {k} | `{c}` | {x['vacuity_step']} | {x['vacuity_replay']} | "
                             + (", ".join(f"{d} ({s})" for d, s in x["planted_steps"].items()) or "none") +
                             f" | {x['bound_adequacy']} | `{x['vacuity_trace']}` |")
    lines += ["", "## 6. Counts", "", "| Space | Tier | SOUND | ESCAPE | EMPTY | NOT DECIDED |", "|---|---|---|---|---|---|"]
    for k in keys:
        for t, pre in (("A", ("A0", "A1")), ("AN", ("AN",)), ("AQ", ("AQ",)), ("P", ("P_",)), ("PQ", ("PQ_",)), ("PD", ("PD_",))):
            cs = [r["verdict"] for c, r in M[k]["cells"].items() if c.startswith(pre)]
            lines.append(f"| {k} | {t} | {cs.count('SOUND')} | {cs.count('ESCAPE')} | {cs.count('EMPTY')} | "
                         f"{sum(x.startswith('NOT') for x in cs)} |")
    (OUT / "tables.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "report"])
    ap.add_argument("--only", nargs="*"); ap.add_argument("--force", action="store_true")
    ap.add_argument("--jobs", type=int, default=2); ap.add_argument("--solver", default="yices")
    a = ap.parse_args()
    if a.cmd == "run":
        run(a.only, a.force, a.jobs, a.solver)
    else:
        report()
