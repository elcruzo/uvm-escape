#!/usr/bin/env python3
"""Experiment E09, revision 4: the runs registered in results/e09/PREREG_ABLATIONS.md.

  e09_ablations.py run        # stages of the registration, one container at a time, in order
  e09_ablations.py share      # Section 6: the oracle's share per PD cell (no solver)
  e09_ablations.py baseline   # Section 7 (ii): enable-line baseline of the stored grid escapes (no solver)
  e09_ablations.py report     # results/e09/ablations.json, results/e09/tables_ablations.md

Every record is written under results/e09/ablation_stages/ and results/e09/ablation_witnesses/
(new names; no stored file is overwritten).  After each stage one line is appended to the stage
log of docs/RESULTS_E09.md (Section 10), so that an interruption loses at most the running stage.
The script refuses to run when the registration or pg_grid.sv differ from the recorded hashes.
"""
from __future__ import annotations
import argparse, collections, hashlib, json, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness/formal_matrix"))
OUT = ROOT / "results/e09"
STG = OUT / "ablation_stages"
WIT = OUT / "ablation_witnesses"
SCR = ROOT / "build/formal_matrix"
PREREG = OUT / "PREREG_ABLATIONS.md"
DOC = ROOT / "docs/RESULTS_E09.md"
LOG_MARK = "<!-- e09_ablations stage log: rows are appended below by experiments/e09_ablations.py -->"
VER = {"m": "master", "e": "eg"}
BUDGET, MAIN_LIMIT, CTL_LIMIT, CTL_DEPTH = 7200, 840, 300, 26
MSEL = ["MSEL_MIN=3", "MSEL_MAX=5"]


def bounds(prediv=1, len_max=1, reps=1, en_max=2, lags=(3, 4, 2, 2)):
    t_max = 2 * (prediv + 1) * (len_max + 1) * (reps + 1)
    dmax = en_max + 3 + t_max - 1 + 2
    depth = dmax + sum(lags) + 3
    p = [f"MAX_PREDIV={prediv}", f"MAX_LEN={len_max}", f"MAX_REPS={reps}", f"MAX_EN_AT={en_max}",
         f"MAX_DONE_LAG={lags[0]}", f"MAX_DIS_GAP={lags[1]}", f"MAX_CD0={lags[2]}", f"MAX_EOT={lags[3]}",
         f"DMAX={dmax}", f"TEND={depth - 1}"] + MSEL
    return p, depth, dmax


ABL = {  # stage -> (extra defines, params, depth, dmax)
    "rerun": ([],) + bounds(),
    "lat0":  (["LAT0"],) + bounds(),
    "len2":  ([],) + bounds(len_max=2),
    "wide":  ([],) + bounds(en_max=4, lags=(6, 6, 4, 3)),
}
ORDER = [("rerun", "e")] + [(a, v) for a in ("lat0", "len2", "wide") for v in ("m", "e")]


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def sig():
    return dict(prereg_sha256=sha(PREREG), pg_grid_sha256=sha(ROOT / "harness/formal_matrix/pg_grid.sv"))


def check_registration():
    rec = (OUT / "PREREG_ABLATIONS.sha256").read_text().split()
    assert rec[0] == sha(PREREG), "registration differs from its recorded hash"
    assert rec[2] == sha(ROOT / "harness/formal_matrix/pg_grid.sv"), "pg_grid.sv differs from the registered machine"


def sound_cells(v):
    g = json.loads((OUT / "grid.json").read_text())["result"][v]["cells"]
    return sorted(c for c, r in g.items() if r["verdict"] == "SOUND")


def info_cells(v):
    g = json.loads((OUT / "grid.json").read_text())["result"][v]["cells"]
    return sorted(c for c, r in g.items() if r["verdict"] in ("LEGAL-REJECTED", "ORACLE-THINNED"))


def spent():
    return sum(json.loads(f.read_text()).get("wall_s", 0) for f in STG.glob("ab4_*.json")) if STG.exists() else 0


def log_row(text):
    t = DOC.read_text()
    assert LOG_MARK in t, "stage log marker missing in docs/RESULTS_E09.md"
    DOC.write_text(t.rstrip("\n") + "\n" + text + "\n")


def run_one(abl, v, control):
    import run_mx as RM, validate_mx as VM
    defs, params, depth, dmax = ABL[abl]
    defs = defs + (["CHECKER_EG"] if v == "e" else [])
    name = f"ab4_{v}_{abl}" + ("_both" if control else "")
    jf = STG / f"{name}.json"
    if jf.exists() and json.loads(jf.read_text()).get("status") in ("DONE", "TIMEOUT"):
        print(f"[{name}] stored record kept", flush=True)
        return json.loads(jf.read_text())
    limit = CTL_LIMIT if control else MAIN_LIMIT
    left = BUDGET - spent()
    if left < limit:
        res = dict(name=name, status="NOT RUN", reason=f"solver budget: {left:.0f} s left, {limit} s needed", wall_s=0,
                   covers={}, defines=defs, params=params, depth=CTL_DEPTH if control else depth)
    else:
        cdir = str(SCR / "ctl_both") if control else None
        res = RM.run(name, CTL_DEPTH if control else depth, "pg_grid", cdir, "yices", limit, defs, params)
        if res["status"] == "VOID":
            raise SystemExit(f"{name}: VOID: {res['void_reason']}")
        res["checker_dir"] = "build/formal_matrix/ctl_both" if control else "live"
    res.update(sig(), stage=abl, version=VER[v], control=control, dmax=dmax, registered_depth=depth)
    cells = sound_cells(v)
    if not control and res["status"] in ("DONE", "TIMEOUT") and (SCR / name / "engine_0").exists():
        wit = VM.main(SCR / name, VER[v], out=WIT, quiet=True)
        res["witnesses"] = [
            {k: w[k] for k in ("witness", "covers", "kind", "why_not", "cfg", "events", "uvm_verdict", "uvm_n_compared",
                               "sequence_order_ok", "race_dependent", "trace_file", "lines", "twin", "baseline_trimmed")} |
            dict(spec=w["oracle_real"]["spec"], first=w["oracle_real"]["first"], spec_default=w["oracle_default"]["spec"],
                 port_rejects=w["python_port"]["rejects"], baseline=w["baseline_spec"],
                 report=(w.get("uvm_reports") or [""])[0][:160]) for w in wit]
    STG.mkdir(parents=True, exist_ok=True)
    jf.write_text(json.dumps(res, indent=1))
    c = res["covers"]
    if control:
        opened = sum(c.get("e_" + x) is not None for x in cells)
        row = (f"| `{name}` | {VER[v]} | {abl}, planted defect `both`, depth {CTL_DEPTH} | {res['status']} | {res['wall_s']} | "
               f"opens {opened} of {len(cells)} SOUND cells | - | - |")
    else:
        un = sum(c.get("e_" + x, 0) is None for x in cells) if res["status"] == "DONE" else 0
        reached = sorted(x for x in cells if c.get("e_" + x) is not None)
        vac = sum(c.get("v_" + x) is not None for x in cells)
        kinds = dict(collections.Counter(w["kind"] for w in res.get("witnesses", [])))
        row = (f"| `{name}` | {VER[v]} | {abl}, depth {depth}, DMAX {dmax} | {res['status']}"
               f"{'' if res['status'] != 'TIMEOUT' else ' (last step started ' + str(res.get('last_step_started')) + ')'}"
               f"{'' if res['status'] != 'NOT RUN' else ' (' + res['reason'] + ')'} | {res['wall_s']} | "
               f"escape cover unreached in {un} of {len(cells)} SOUND cells; reached: {reached or 'none'}; vacuity reached in {vac} | "
               f"c_long {c.get('c_long', 'absent')} | {kinds} |")
    log_row(row)
    print(row, flush=True)
    return res


def run():
    import gen_pg_grid, make_controls
    check_registration()
    cur = (ROOT / "harness/formal_matrix/pg_grid.sv").read_text()
    gen_pg_grid.main()
    assert (ROOT / "harness/formal_matrix/pg_grid.sv").read_text() == cur
    make_controls.make("both")
    for abl, v in ORDER:
        r = run_one(abl, v, False)
        if abl != "rerun":
            run_one(abl, v, True)


# ---------------------------------------------------------------------------------------------------
def share():
    """Registration Section 6."""
    check_registration()
    sys.path.insert(0, str(ROOT / "harness/formal_pattgen"))
    import e06lib as L
    tmpd = SCR / "ab4_share"; tmpd.mkdir(parents=True, exist_ok=True)
    out = {}
    for s, version in VER.items():
        cache = {}

        def rtl(cfg):
            key = tuple(sorted(cfg.items()))
            if key not in cache:
                cache[key] = L.R.run(cfg, 0, 16, 3, 5, "master" if version == "master" else "eg",
                                     out=tmpd / f"{s}_{len(cache)}.txt")
            return cache[key]
        nodes = sorted({c[:4] for c in sound_cells(s)})
        res = {}
        for n in nodes:
            pol, ipcl, ipda = int(n[1]), int(n[2]), int(n[3])
            for cell in ("PD_DATA", "PD_LEN_lt", "PD_REPS_lt"):
                cnt = collections.Counter()
                for prediv in (0, 1):
                    for ln in (0, 1):
                        for reps in (0, 1):
                            for data in range(1 << (ln + 1)):
                                cfg = dict(prediv=prediv, len=ln, reps=reps, data=data, polarity=pol, inact_pcl=ipcl, inact_pda=ipda)
                                if cell == "PD_DATA":
                                    twins = [dict(cfg, data=d) for d in range(1 << (ln + 1)) if d != data]
                                elif cell == "PD_LEN_lt":
                                    twins = [dict(cfg, len=0)] if ln == 1 else []
                                else:
                                    twins = [dict(cfg, reps=0)] if reps == 1 else []
                                for c2 in twins:
                                    base = rtl(c2)
                                    eb = next(i for i, x in enumerate(base.enable) if x)
                                    for en in (1, 2):
                                        cyc = [tuple(c[:4]) for c in base.cycles[eb - en:]]
                                        col = list(zip(*cyc))
                                        tw = L.S.judge(c2, col[0], col[1], col[2], col[3], L.DOC[version], LAT_OPEN=0)
                                        if tw.req_ids:
                                            cnt["twin_not_clean"] += 1; continue
                                        cnt["waveforms"] += 1
                                        a = L.S.judge(cfg, col[0], col[1], col[2], col[3], L.DOC[version])
                                        b = L.S.judge(cfg, col[0], col[1], col[2], col[3], L.DOC[version], LAT_OPEN=0)
                                        cnt["violation_lat_open_1"] += bool(a.req_ids)
                                        cnt["violation_lat_open_0"] += bool(b.req_ids)
                                        cnt["req13_only"] += (a.req_ids == ["REQ-13"])
                res[f"{n}_{cell}"] = dict(cnt)
        out[s] = res
    for f in tmpd.glob("*"):
        f.unlink()
    tmpd.rmdir()
    (OUT / "oracle_share.json").write_text(json.dumps(dict(sig(), share=out), indent=1))
    for s in out:
        for c, x in out[s].items():
            print(s, c, x)


def baseline():
    """Registration Section 7 (ii): the stored escape witnesses of the grid main stages, no replay."""
    check_registration()
    sys.path.insert(0, str(ROOT / "harness/formal_pattgen"))
    import e06lib as L, validate_mx as VM
    tmp = SCR / "ab4_baseline.txt"
    out = {}
    for s, version in VER.items():
        m = json.loads((OUT / "grid_stages" / f"g_{s}_main.json").read_text())
        cache, bad, n = {}, [], 0
        for w in m["witnesses"]:
            if w["kind"] != "CONFIRMED ESCAPE":
                continue
            n += 1
            cfg = w["cfg"]; en = w["events"]["en_tl"][0]
            key = tuple(sorted(cfg.items()))
            if key not in cache:
                cache[key] = L.R.run(cfg, 0, 16, 3, 5, "master" if version == "master" else "eg", out=tmp)
            bt = VM.baseline_at_enable_line(cache[key], cfg, en, version)
            if bt is None or bt["spec"] or bt["spec_lat_bound"]:
                bad.append(dict(trace=w["trace_file"], covers=[c for c in w["covers"] if c.startswith("e_")], baseline=bt))
        out[s] = dict(escape_witnesses=n, trimmed_baseline_clean=n - len(bad), not_clean=bad)
        print(s, n, n - len(bad), [b["trace"] for b in bad])
    tmp.unlink(missing_ok=True)
    (OUT / "baseline_enable_line.json").write_text(json.dumps(dict(sig(), result=out), indent=1))


def report():
    res, L = {}, ["# E09 ablation tables (generated by experiments/e09_ablations.py report; do not edit)", "",
                  f"Registration `results/e09/PREREG_ABLATIONS.md`, SHA-256 `{sha(PREREG)}`; machine `pg_grid.sv` `{sha(ROOT / 'harness/formal_matrix/pg_grid.sv')}`.",
                  f"Solver wall time used: {spent():.0f} s of {BUDGET} s.", "", "## 1. Stages", "",
                  "| Stage record | Status | Wall (s) | Depth | Reached | Unreached | c_long | Last step started |", "|---|---|---|---|---|---|---|---|"]
    S = {f.stem: json.loads(f.read_text()) for f in sorted(STG.glob("ab4_*.json"))}
    for n, r in S.items():
        L.append(f"| `{n}` | {r['status']} | {r['wall_s']} | {r['depth']} | {r.get('n_reached', '-')} | {r.get('n_unreached', '-')} | "
                 f"{r['covers'].get('c_long', 'absent')} | {r.get('last_step_started', '-')} |")
    grid_ctl = {k: json.loads((OUT / "grid_stages" / f"g_e_{k}.json").read_text()) for k in ("nocmp", "noeot")}
    for abl, v in ORDER:
        m = S.get(f"ab4_{v}_{abl}")
        if not m:
            continue
        ctl = S.get(f"ab4_{v}_{abl}_both")
        cov, wit = m["covers"], m.get("witnesses", [])
        cells = {}
        for c in sound_cells(v):
            e, vv = cov.get("e_" + c, "absent"), cov.get("v_" + c, "absent")
            rec = dict(e=e, v=vv)
            node = c[:4]
            if isinstance(e, int):
                ws = [w for w in wit if "e_" + c in w["covers"]]
                ok = [w for w in ws if w["kind"] == "CONFIRMED ESCAPE"]
                w = (ok or ws or [None])[0]
                rec["outcome"] = "CHANGED" if ok else "NOT DECIDED"
                rec["reason"] = "" if ok else "escape cover reached, witness not confirmed"
                if w:
                    rec["witness"] = dict(trace=w["trace_file"], cfg=w["cfg"], events=w["events"], spec=w["spec"],
                                          spec_default=w["spec_default"], uvm=w["uvm_verdict"], n_compared=w["uvm_n_compared"],
                                          order_ok=w["sequence_order_ok"], twin=w["twin"], why_not=w["why_not"])
            elif m["status"] != "DONE":
                rec["outcome"] = "NOT DECIDED"
                rec["reason"] = f"stage {m['status']}; last step started {m.get('last_step_started')}; {m.get('reason', '')}"
            elif e is None and isinstance(vv, int):
                det = [w for w in wit if "v_" + c in w["covers"] and w["kind"] == "DETECTED"]
                if abl == "rerun":
                    opened = {k: r["covers"].get("e_" + c) for k, r in grid_ctl.items() if isinstance(r["covers"].get("e_" + c), int)}
                else:
                    opened = {"both": ctl["covers"].get("e_" + c)} if ctl and isinstance(ctl["covers"].get("e_" + c), int) else {}
                adequacy = cov.get("c_long", 0) is None and isinstance(cov.get("c_max_" + node), int)
                rec.update(vacuity_step=vv, vacuity_replay=det[0]["uvm_verdict"] if det else None,
                           vacuity_trace=det[0]["trace_file"] if det else None, planted=opened, bound_adequacy=adequacy)
                ok = bool(det) and bool(opened) and adequacy
                rec["outcome"] = "HOLDS" if ok else "NOT DECIDED"
                rec["reason"] = "" if ok else ("vacuity witness not rejected or not confirmed; " if not det else "") + \
                    ("no planted defect opens the cell; " if not opened else "") + ("bound adequacy; " if not adequacy else "")
            elif e is None and vv is None:
                rec["outcome"] = "EMPTY IN THE ABLATED SPACE"; rec["reason"] = ""
            else:
                rec["outcome"] = "NOT DECIDED"; rec["reason"] = "cover absent"
            cells[c] = rec
        info = {c: dict(e=cov.get("e_" + c, "absent"), v=cov.get("v_" + c, "absent")) for c in info_cells(v)}
        res[f"{v}_{abl}"] = dict(stage=m["name"], status=m["status"], cells=cells, info=info,
                                 counts=dict(collections.Counter(r["outcome"] for r in cells.values())),
                                 witness_kinds=dict(collections.Counter(w["kind"] for w in wit)))
        L += ["", f"## {VER[v]}, {abl} (`{m['name']}`: {m['status']})", "", f"Outcome counts over the 24 SOUND node cells: {res[f'{v}_{abl}']['counts']}. "
              f"Witness kinds of the stage: {res[f'{v}_{abl}']['witness_kinds']}.", "",
              "| Cell | Outcome | Escape cover | Vacuity step | Vacuity witness on the real classes | Planted defect opens (step) | Bound adequacy | Reason / witness |", "|---|---|---|---|---|---|---|---|"]
        for c, r in cells.items():
            w = r.get("witness")
            det = r["reason"] if not w else (f"{r['reason']} cfg {w['cfg']}; REQ {w['spec']}; real classes {w['uvm']}, n_compared {w['n_compared']}, "
                                             f"order_ok {w['order_ok']}; `{w['trace']}`; {w['why_not']}")
            L.append(f"| `{c}` | {r['outcome']} | {r['e'] if r['e'] is not None else 'unreached'} | {r.get('vacuity_step', r['v'])} | "
                     f"{r.get('vacuity_replay', '-')} (`{r.get('vacuity_trace', '-')}`) | {r.get('planted', '-')} | {r.get('bound_adequacy', '-')} | {det} |")
        L += ["", f"For information (cells that are not soundness statements, no verdict): {info}"]
    (OUT / "ablations.json").write_text(json.dumps(dict(sig(), spent_s=spent(), result=res), indent=1))
    (OUT / "tables_ablations.md").write_text("\n".join(L) + "\n")
    for k, r in res.items():
        print(k, r["status"], r["counts"], r["witness_kinds"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "share", "baseline", "report"])
    a = ap.parse_args()
    {"run": run, "share": share, "baseline": baseline, "report": report}[a.cmd]()
