#!/usr/bin/env python3
"""Experiment E09, third target (prototype): soundness matrix of the PWM master scoreboard in plain
mode (design: docs/DESIGN_SOUNDNESS_MATRIX.md Sections 5.3, 12.2; report: docs/RESULTS_E09.md).

  e09_pwm.py run [--force] [--jobs 2] [--solver yices]
  e09_pwm.py report

Stages:
  pw_m_plain            CLK_DIV = 0, DC_RESN <= 1, scoreboard lead 3..4, horizon P_H = 7 pulse cycles
  ct_pw_<defect>        planted-defect controls: a COPY of checker_models/pwm_checker_master.sv with
                        part of the item comparison removed (build/formal_matrix/ctl_pwm_<defect>/)
"""
from __future__ import annotations
import argparse, concurrent.futures as cf, hashlib, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness/formal_matrix"))
OUT = ROOT / "results/e09"
SCR = ROOT / "build/formal_matrix"
# Revision of the machine and of every stored file of this script (docs/AUDIT_E09_02.md Section 8.3,
# AGENTS.md L13): a stage record, its witness directory and the tables carry the revision in their
# names, so that a later revision never writes into a stored result.  The files without a suffix
# (results/e09/stages/pw_m_plain.json, witnesses/pw_m_plain_*, matrix_pwm.json, tables_pwm.md) are
# the revision 1 stage (one-sample cut, scoreboard-side base) and are not written by this script.
REV = "rev3"
H, PC_MAX = 7, 4                      # horizon in pulse cycles; longest pulse cycle of the space (DC_RESN = 1, CLK_DIV = 0)
DEPTH = 52
PARAMS = [f"H={H}", "MAX_CLK_DIV=0", "MAX_DC_RESN=1", "MIN_SKEW=3", "MAX_SKEW=4"]
CMP = ("        mt = (i_per == e_per) && (i_dc == e_dc) && (i_act == e_act) &&\n"
       "             (i_inact == e_inact) && (i_phase == e_phase) && (invert == invert);\n")
DEFECTS = {
    "nocmp":    "        mt = 1'b1;   /* planted defect: item comparison removed */\n",
    "nophase":  "        mt = (i_per == e_per) && (i_dc == e_dc) && (i_act == e_act) &&\n"
                "             (i_inact == e_inact);   /* planted defect: phase field not compared */\n",
    "noduty":   "        mt = (i_per == e_per) && (i_phase == e_phase);   /* planted defect: duty fields not compared */\n",
    "noperiod": "        mt = (i_dc == e_dc) && (i_act == e_act) &&\n"
                "             (i_inact == e_inact) && (i_phase == e_phase);   /* planted defect: period field not compared */\n",
}


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def make_controls():
    src = (ROOT / "checker_models/pwm_checker_master.sv").read_text()
    assert src.count(CMP) == 1
    for k, new in DEFECTS.items():
        d = SCR / f"ctl_pwm_{k}"; d.mkdir(parents=True, exist_ok=True)
        (d / "pwm_checker_master.sv").write_text(src.replace(CMP, new))


def stages():
    # every stage is run to completion (docs/AUDIT_E09.md Section 12 item 3): the limit is 3 hours
    st = [dict(name="pw_m_plain", checker_dir=None, timeout=10800, control=None)]
    st += [dict(name=f"ct_pw_{k}", checker_dir=f"build/formal_matrix/ctl_pwm_{k}", timeout=10800, control=k) for k in DEFECTS]
    return st


def run_stage(st, solver, force):
    import run_pwm as RP, validate_pwm_mx as VP
    RM = RP.RM
    sig = dict(depth=DEPTH, params=PARAMS, checker_dir=st["checker_dir"] or "live",
               pwm_matrix_sha256=sha(ROOT / "harness/formal_matrix/pwm_matrix.sv"))
    jf = OUT / "stages" / f"{st['name']}_{REV}.json"
    res = json.loads(jf.read_text()) if jf.exists() else None
    if not force and res and all(res.get(k) == v for k, v in sig.items()) and res.get("status") in ("DONE", "TIMEOUT"):
        print(f"[{st['name']}] stored result kept", flush=True)
        return res
    res = RM.run(f"{st['name']}_{REV}", DEPTH, "pwm_matrix", st["checker_dir"] and str(ROOT / st["checker_dir"]), solver,
                 st["timeout"], [], PARAMS)
    res.update(name=st["name"], job_name=f"{st['name']}_{REV}")
    if res["status"] == "VOID":
        raise SystemExit(f"{st['name']}: VOID run: {res['void_reason']}")
    res.update(sig, control=st["control"])
    if st["control"] is None:
        res["witnesses"] = VP.main(SCR / f"{st['name']}_{REV}", out=OUT / f"witnesses_pwm_{REV}", quiet=True)
    (OUT / "stages").mkdir(parents=True, exist_ok=True)
    jf.write_text(json.dumps(res, indent=1, default=str))
    print(f"[{st['name']}] {res['status']} wall={res['wall_s']}s reached={res['n_reached']} unreached={res['n_unreached']} "
          f"kinds={sorted({w['kind'] for w in res.get('witnesses', [])})}", flush=True)
    return res


def run(force, jobs, solver):
    import gen_pwm_matrix
    gen_pwm_matrix.main()
    make_controls()
    with cf.ThreadPoolExecutor(jobs) as ex:
        list(ex.map(lambda s: run_stage(s, solver, force), stages()))


def report():
    import gen_pwm_matrix as G
    main = json.loads((OUT / "stages" / f"pw_m_plain_{REV}.json").read_text())
    ctl = {k: json.loads((OUT / "stages" / f"ct_pw_{k}_{REV}.json").read_text()) for k in DEFECTS
           if (OUT / "stages" / f"ct_pw_{k}_{REV}.json").exists()}
    cov, wit, done = main["covers"], main.get("witnesses", []), main["status"] == "DONE"
    cells = {}
    for c, _ in G.cells():
        e, v = cov.get("e_" + c, "absent"), cov.get("v_" + c, "absent")
        rec = dict(e_step=e if isinstance(e, int) else None, v_step=v if isinstance(v, int) else None)
        if isinstance(e, int):
            ws = [w for w in wit if "e_" + c in w["covers"]]
            ok = [w for w in ws if w["kind"] == "CONFIRMED ESCAPE"]
            w = (ok or ws or [None])[0]
            rec["verdict"] = ("ESCAPE" if ok else "NOT DECIDED (%s)" % (w["kind"].lower() if w else "no witness"))
            if w:
                rec["witness"] = {k: w.get(k) for k in ("trace_file", "cfg", "oracle_spec", "first_viol", "uvm", "twin",
                                                        "extension", "kind", "why_not", "cfg_at", "pwm_en_at", "lines")}
        elif not done:
            rec["verdict"] = "NOT DECIDED (run %s)" % main["status"]
        elif e is None and isinstance(v, int):
            ws = [w for w in wit if "v_" + c in w["covers"]]
            det = [w for w in ws if w["kind"] == "DETECTED"]
            opened = {k: r["covers"].get("e_" + c) for k, r in ctl.items() if isinstance(r["covers"].get("e_" + c), int)}
            closed = sorted(k for k, r in ctl.items() if r["status"] == "DONE" and r["covers"].get("e_" + c, 0) is None)
            rec["controls"] = dict(vacuity_step=v, vacuity_replay=((det[0]["uvm"] or {}).get("verdict") if det else None),
                                   vacuity_trace=(det[0].get("trace_file") if det else None), planted_steps=opened,
                                   planted_closed=closed, cmp0=cov.get("c_cmp0", "absent"))
            rec["verdict"] = "SOUND" if det and opened else "NOT DECIDED (control missing)"
        elif e is None and v is None:
            rec["verdict"] = "EMPTY"
        else:
            rec["verdict"] = "NOT DECIDED (cover absent)"
        cells[c] = rec
    meta = dict(stage=main["name"], status=main["status"], wall_s=main["wall_s"], depth=main["depth"], params=main["params"],
                c_clean=cov.get("c_clean"), c_cmp0=cov.get("c_cmp0", "absent"), horizon_pulse_cycles=H,
                last_base_step=DEPTH - 2 - H * PC_MAX,
                controls={k: dict(status=r["status"], wall_s=r["wall_s"], last_step=r.get("last_step_started")) for k, r in ctl.items()},
                witness_kinds={k: sum(w["kind"] == k for w in wit) for k in sorted({w["kind"] for w in wit})},
                sha256={f: sha(ROOT / f) for f in ("harness/formal_matrix/pwm_matrix.sv", "spec/pwm_spec_oracle.sv",
                                                   "checker_models/pwm_checker_master.sv")})
    (OUT / f"matrix_pwm_{REV}.json").write_text(json.dumps(dict(meta=meta, cells=cells), indent=1, default=str))
    L = ["# E09 tables, PWM master, plain mode (generated by experiments/e09_pwm.py report; do not edit)", "",
         f"Stage `{meta['stage']}`: {meta['status']}, {meta['wall_s']} s, depth {meta['depth']}, params {' '.join(meta['params'])}; "
         f"c_clean {meta['c_clean']}, c_cmp0 {meta['c_cmp0']}; witness kinds {meta['witness_kinds']}; "
         f"controls {meta['controls']}", "", "| Cell | Verdict | e step | v step | Detail |", "|---|---|---|---|---|"]
    for c, r in cells.items():
        if r["verdict"] == "EMPTY":
            continue
        det = ""
        if "witness" in r:
            w = r["witness"]; u = w.get("uvm") or {}
            x = w.get("extension") or {}
            det = (f"cfg resn={w['cfg']['dc_resn']} pd={w['cfg']['phase_delay']:#x} a={w['cfg']['dc_a']:#x} inv={w['cfg']['invert']}; "
                   f"REQ {' '.join(q[4:] for q in w['oracle_spec'])} @ {w['first_viol']}; real {u.get('verdict')}, n_compared {u.get('n_compared')}; "
                   f"extension ({x.get('lines')} lines): {x.get('status')}, real {(x.get('uvm') or {}).get('verdict')}, "
                   f"n_compared {(x.get('uvm') or {}).get('n_compared')}; `witnesses_pwm_{REV}/{w['trace_file']}`")
        elif "controls" in r:
            x = r["controls"]
            det = f"vacuity witness on the real classes: {x['vacuity_replay']} (`{x['vacuity_trace']}`); planted defects that open the cell: {x['planted_steps'] or 'none'}; completed controls that leave it closed: {x['planted_closed'] or 'none'}"
        L.append(f"| `{c}` | {r['verdict']} | {r['e_step']} | {r['v_step']} | {det} |")
    L += ["", "EMPTY cells: " + ", ".join(f"`{c}`" for c, r in cells.items() if r["verdict"] == "EMPTY")]
    (OUT / f"tables_pwm_{REV}.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "report"])
    ap.add_argument("--force", action="store_true"); ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--solver", default="yices")
    a = ap.parse_args()
    run(a.force, a.jobs, a.solver) if a.cmd == "run" else report()
