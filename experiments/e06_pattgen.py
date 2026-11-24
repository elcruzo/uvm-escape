#!/usr/bin/env python3
"""Experiment E06: conformance of the OpenTitan PATTGEN UVM checker with the documentation.

  e06_pattgen.py calib   [--n 300] [--seed 6]      oracle against the unmodified RTL (Section 3.1)
  e06_pattgen.py formal  [--only NAME ...]         product-machine stages (Sections 3.2-3.4)
  e06_pattgen.py mutants [--n 200]                 realisation of the escape classes as RTL mutants
  e06_pattgen.py second                         second pattern on the same channel, replay-only (Section 3.4.2)
  e06_pattgen.py report                         tables (results/e06/tables.md, summary.json)
  e06_pattgen.py all

Outputs: results/e06/. Report: docs/RESULTS_E06.md.
"""
from __future__ import annotations
import argparse, concurrent.futures as cf, json, os, pathlib, random, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness/formal_pattgen"))
import e06lib as L  # noqa: E402
OUT = ROOT / "results/e06"
SCR = ROOT / "build/formal_pattgen"

PARAM_SETS = {
    "default": {},                         # open-ended latency (documentation only)
    "lat_bound": {"LAT_OPEN": 0},          # interpreted bound L <= max(3, PREDIV+1)
    "strict": {"STRICT": 1},               # single default reading (information only)
    "settle14": {"SETTLE": 14},            # settle bound after the CTRL write of the wrapper (line 13)
}


def _calib_one(job):
    variant, space, i, cfg, sch = job
    tr = L.R.run(cfg, 0, sch["en_at"], sch["clr_lag"], sch["dis_lag"], variant,
                 out=SCR / f"calib/{variant}_{space}_{os.getpid()}.txt")
    rec = dict(i=i, cfg=cfg, sched=sch, lines=len(tr.cycles))
    for name, p in PARAM_SETS.items():
        rec[name] = L.judge(tr, variant, PREDIV_W=5, **p)
    # the other version's documentation, for the comparison of the two documents
    rec["other_doc"] = L.judge(tr, "eg" if variant == "master" else "master", PREDIV_W=5)
    return rec


def calib(n, seed):
    (SCR / "calib").mkdir(parents=True, exist_ok=True)
    summary = {}
    for variant in ("master", "eg"):
        L.R.build(variant)
        # "en12": off-regression configurations with the enable write one cycle after the CTRL
        # configuration write (en_at = 12), a spacing the TL-UL adapter cannot produce.
        for space in ("reg", "off", "en12"):
            rng = random.Random(f"{seed}/{variant}/{space}")
            jobs = [(variant, space, i, L.rand_cfg(rng, "off" if space == "en12" else space),
                     dict(L.rand_sched(rng), en_at=12) if space == "en12" else L.rand_sched(rng))
                    for i in range(n if space != "en12" else max(20, n // 5))]
            t0 = time.time()
            with cf.ProcessPoolExecutor(3) as ex:
                recs = list(ex.map(_calib_one, jobs, chunksize=8))
            key = f"{variant}_{space}"
            s = dict(n=len(jobs), seed=seed, wall_s=round(time.time() - t0, 1),
                     n_no_clear=sum(r["sched"]["clr_lag"] == 0 for r in recs),
                     silent_no_clear=sorted({x for r in recs if r["sched"]["clr_lag"] == 0 for x in r["default"]["silent"]}),
                     silent_no_clear_settle14=sorted({x for r in recs if r["sched"]["clr_lag"] == 0 for x in r["settle14"]["silent"]}),
                     n_silent_no_clear_settle14=sum(bool(r["settle14"]["silent"]) for r in recs if r["sched"]["clr_lag"] == 0))
            for name in list(PARAM_SETS) + ["other_doc"]:   # other_doc: the other version's documentation
                s[name] = dict(spec_viol=sum(bool(r[name]["spec"]) for r in recs),
                               silent_viol=sum(bool(r[name]["silent"]) for r in recs),
                               cfg_oob=sum(r[name]["oob"] for r in recs),
                               done_missing=sum(r[name]["done_missing"] for r in recs),
                               spec_ids=sorted({x for r in recs for x in r[name]["spec"]}),
                               silent_ids=sorted({x for r in recs for x in r[name]["silent"]}))
            summary[key] = s
            (OUT / f"calib_{key}.json").write_text(json.dumps(dict(summary=s, records=recs), indent=1))
            print(key, json.dumps(s))
    (OUT / "calib_summary.json").write_text(json.dumps(summary, indent=1))



# ------------------------------------------------------------------------------------------------
# Formal stages
# ------------------------------------------------------------------------------------------------
def maxline(en_max, pd, ln, rp, done=3, clr=2, dis=3, cd0=2, eot=2):
    """Last line of the longest trace of pg_conf_rtl within the bounds."""
    return en_max + 2 * (pd + 1) * (ln + 1) * (rp + 1) + 1 + done + clr + dis + cd0 + eot


def b_stage(name, v, pd, ln, rp, defines=(), rtl=None, extra=()):
    ml = maxline(15, pd, ln, rp)
    return dict(name=name, top="pg_conf_rtl", version=v, rtl=rtl or v, depth=ml + 3, timeout=1800 if ln > 1 else 900,
                defines=list(defines) + (["CHECKER_EG"] if v == "eg" else []),
                params=[f"MAX_PREDIV={pd}", f"MAX_LEN={ln}", f"MAX_REPS={rp}", f"END={ml + 1}"] + list(extra))


def c_stage(name, v, depth, defines=(), params=(), checker_dir=None, timeout=600):
    return dict(name=name, top="pg_conf_free", version=v, rtl=None, depth=depth, checker_dir=checker_dir, timeout=timeout,
                defines=list(defines) + (["CHECKER_EG"] if v == "eg" else []),
                params=list(params) + [f"END={depth - 2}"])


def stages():
    st = []
    for v, s in (("master", "m"), ("eg", "e")):
        mut = f"e06_ctl_bit_order_{s}"
        st += [
            # B: real RTL in the loop
            b_stage(f"b1_{s}", v, 1, 1, 1),
            b_stage(f"b1r_{s}", v, 1, 1, 1, ["PDA0"]),                         # race-free witness of F1
            b_stage(f"b2_{s}", v, 1, 1, 1, ["X_IDLE_EDGE"]),
            b_stage(f"b3_{s}", v, 1, 1, 1, ["X_IDLE_EDGE", "X_AGENT_LATE"]),
            # F2 without the same-time-step position: agent on line 14 (d_ready delay 2); master order only
            *([b_stage("b2b_m", v, 1, 1, 1, ["X_IDLE_EDGE"], extra=["MIN_AGENT=14"])] if v == "master" else []),
            b_stage(f"b4_{s}", v, 1, 3, 1, ["REG_RANGE"]),
            b_stage(f"b5_{s}", v, 3, 1, 0, ["X_IDLE_EDGE", "X_AGENT_LATE"]),
            b_stage(f"b4c_{s}", v, 1, 3, 1, ["REG_RANGE"], rtl=mut),            # planted RTL defect
            # C: free pins
            c_stage(f"c1_{s}_reg", v, 28, ["REG_RANGE"], timeout=900),
            c_stage(f"c1_{s}_reg_lb", v, 28, ["REG_RANGE", "LAT0"], timeout=900),
            c_stage(f"c1n_{s}_reg", v, 30, ["REG_RANGE", "NORACE"], timeout=900),
            c_stage(f"c1n_{s}_reg_lb", v, 30, ["REG_RANGE", "NORACE", "LAT0"], timeout=900),
            c_stage(f"c2_{s}", v, 28, []),
            c_stage(f"c2n_{s}", v, 28, ["NORACE"]),
            c_stage(f"c3_{s}", v, 34, ["CFG_INTRACE", "NO_NOMINAL"], ["MAX_REPS=0"]),
            c_stage(f"c4_{s}", v, 16, ["NODONE", "REG_RANGE"]),
            c_stage(f"c5_{s}_reg", v, 44, ["REG_RANGE", "NORACE", "NO_NOMINAL"], ["MAX_LEN=3", "MIN_LEN=2"], timeout=1500),
            c_stage(f"cc_{s}", v, 28, ["REG_RANGE", "NORACE", "NO_NOMINAL"], checker_dir=str(SCR / "ctl_models")),  # planted checker defect
        ]
    st.sort(key=lambda x: (x["name"][0] != "b", x["name"][:2]))    # stage families in order, versions interleaved
    return st


def make_control_models():
    """Planted-defect COPY of the checker ports: the per-bit data comparison is removed."""
    d = SCR / "ctl_models"; d.mkdir(parents=True, exist_ok=True)
    for f in ("pattgen_checker_master.sv", "pattgen_checker_eg.sv"):
        src = (ROOT / "checker_models/pattgen" / f).read_text()
        old = "if (sbit != data[bc_l_n]) bad_n = 1'b1;"
        assert src.count(old) == 1
        (d / f).write_text(src.replace(old, "/* E06 planted defect: bit comparison removed */"))
    return d


def run_stage(st, timeout, solver, force):
    import run_pg as RP, validate_pg as VP
    sig = dict(depth=st["depth"], defines=st["defines"], params=st["params"], rtl=st["rtl"], top=st["top"])
    jf = SCR / f"{st['name']}.json"
    res = json.loads(jf.read_text()) if jf.exists() else None
    if force or not res or any(res.get(k) != v for k, v in sig.items()) or res.get("status") not in ("DONE", "TIMEOUT"):
        res = RP.run(st["name"], st["depth"], st["top"], st["rtl"], st.get("checker_dir"), solver, min(timeout, st["timeout"]),
                     st["defines"], st["params"])
    if res["status"] == "VOID":
        raise SystemExit(f"{st['name']}: VOID run (undriven or implicit wire): {res['void_reason']}")
    wit = VP.main(SCR / st["name"], st["version"], out=OUT / "witnesses", quiet=True)
    res["version"] = st["version"]
    res["witnesses"] = [{k: w[k] for k in ("witness", "covers", "kind", "cfg", "events", "uvm_verdict", "uvm_n_compared",
                                           "sequence_order_ok", "race_dependent", "trace_file", "lines")} |
                        dict(spec=w["oracle_default"]["spec"], spec_lb=w["oracle_lat_bound"]["spec"],
                             first=w["oracle_default"]["first"], silent=w["oracle_default"]["silent"],
                             port_rejects=w["python_port"]["rejects"], rtl_ok=w.get("rtl_resimulation_identical"),
                             agent_at=w.get("agent_at"), items=w.get("uvm_items"), report=(w.get("uvm_reports") or [""])[0][:160])
                        for w in wit]
    (OUT / "stages").mkdir(parents=True, exist_ok=True)
    (OUT / "stages" / f"{st['name']}.json").write_text(json.dumps(res, indent=1))
    reached = {k: v for k, v in res["covers"].items() if v is not None}
    print(f"[{st['name']}] {res['status']} wall={res['wall_s']}s depth={st['depth']} reached={len(reached)} "
          f"unreached={sum(v is None for v in res['covers'].values())} kinds={sorted({w['kind'] for w in wit})}", flush=True)
    return res


def formal(only, timeout, solver, force):
    import make_mutants as MM, run_pg as RP
    MM.make()
    make_control_models()
    sv2v = {}
    for variant in ("master", "eg", "e06_ctl_bit_order_m", "e06_ctl_bit_order_e"):
        f = SCR / f"sv2v_{variant}.log"
        if force or not f.exists():
            r = subprocess.run([sys.executable, str(ROOT / "rtl_harness/pattgen/check_sv2v.py"), "--variant", variant,
                                "--n", "200", "--seed", "6"], capture_output=True, text=True)
            f.write_text(r.stdout + r.stderr + f"exit={r.returncode}\n")
        sv2v[variant] = f.read_text().strip().splitlines()[-2:]
        if "exit=0" not in sv2v[variant][-1]:
            raise SystemExit(f"sv2v check failed for {variant}: {sv2v[variant]}")
        RP.flat_rtl(variant)                       # generated once, before the parallel stages
    (OUT / "sv2v_check.json").write_text(json.dumps(sv2v, indent=1))
    todo = [s for s in stages() if not only or any(s["name"].startswith(o) for o in only)]
    with cf.ThreadPoolExecutor(3) as ex:
        list(ex.map(lambda s: run_stage(s, timeout, solver, force), todo))
    # Residual cover: every cell reached in c1n_<v>_reg[_lb] is removed (P_XMASK).  c_esc_rest is then the
    # disjunction of the cell covers that stage reported unreached, so its being unreached is true by
    # construction (docs/AUDIT_E06.md Section 3.3); the stages are kept as a consistency check only.
    todo = [s for s in closure_stages() if not only or any(s["name"].startswith(o) for o in only)]
    with cf.ThreadPoolExecutor(3) as ex:
        list(ex.map(lambda s: run_stage(s, timeout, solver, force), todo))


def closure_stages():
    st = []
    for v, s in (("master", "m"), ("eg", "e")):
        for suf, extra in (("", []), ("_lb", ["LAT0"])):
            f = OUT / "stages" / f"c1n_{s}_reg{suf}.json"
            if not f.exists():
                continue
            cov = json.loads(f.read_text())["covers"]
            mask = sum(1 << (7 * g + m) for g, gn in enumerate(GROUPS) for m, mn in enumerate(MSTATES)
                       if cov.get(f"c_{gn}_{mn}") is not None)
            st.append(c_stage(f"cx_{s}_reg{suf}", v, 30, ["REG_RANGE", "NORACE", "REST_ONLY"] + extra,
                              [f"XMASK=56'h{mask:014x}"], timeout=900))
    return st


# ------------------------------------------------------------------------------------------------
# Realisation of the escape classes as RTL mutants
# ------------------------------------------------------------------------------------------------
def _mut_one(job):
    name, v, i, cfg, sch = job
    variant = f"e06_{name}_{'m' if v == 'master' else 'e'}"
    n = sch["en_at"] + 2 * L.R.duration(cfg) + sch["dis_lag"] + 40
    tag = f"{variant}_{os.getpid()}"
    mut = L.R.run(cfg, n, sch["en_at"], sch["clr_lag"], sch["dis_lag"], variant, out=SCR / f"mut/{tag}_m.txt")
    base = L.R.run(cfg, n, sch["en_at"], sch["clr_lag"], sch["dis_lag"], v, out=SCR / f"mut/{tag}_b.txt")
    return dict(i=i, cfg=cfg, sched=sch, activated=mut.cycles != base.cycles,
                mut=L.judge(mut, v, PREDIV_W=5), mut_lb=L.judge(mut, v, PREDIV_W=5, LAT_OPEN=0),
                base=L.judge(base, v, PREDIV_W=5, LAT_OPEN=0), cycles=mut.cycles, base_cycles=base.cycles)


def mutants(n, seed, only=None):
    import make_mutants as MM, batch as BATCH
    MM.make()
    (SCR / "mut").mkdir(parents=True, exist_ok=True)
    (OUT / "mutants").mkdir(parents=True, exist_ok=True)
    mj = OUT / "mutants.json"
    # rows of mutants that are not rerun are kept; class labels are refreshed from make_mutants.py
    table = [r for r in (json.loads(mj.read_text()) if mj.exists() and only else []) if r["mutant"] not in only]
    for r in table:
        r["cls"] = MM.MUTANTS[r["mutant"]][0]
    for name, (cls, desc, _) in MM.MUTANTS.items():
        if only and name not in only:
            continue
        for v in ("master", "eg"):
            L.R.build(f"e06_{name}_{'m' if v == 'master' else 'e'}")
            rng = random.Random(f"{seed}/mut/{v}")              # the same configurations for every mutant
            jobs = []
            for i in range(n):
                cfg = L.rand_cfg(rng, "reg")
                clr = rng.randrange(3, 9)
                jobs.append((name, v, i, cfg, dict(en_at=rng.randrange(15, 30), clr_lag=clr, dis_lag=clr + rng.randrange(2, 9))))
            with cf.ProcessPoolExecutor(2) as ex:
                recs = list(ex.map(_mut_one, jobs, chunksize=8))
            T = L.PT.Trace
            lags = (0, 2) if v == "master" else (0,)
            rep = {}
            for lag in lags:
                rep[lag] = BATCH.run_many([dict(trace=T(r["cfg"], r["cycles"]), agent_cfg_lag=lag) for r in recs], v, jobs=2)
            base_rep = BATCH.run_many([T(r["cfg"], r["base_cycles"]) for r in recs], v, jobs=2)
            row = dict(mutant=name, cls=cls, plausibility=MM.PLAUSIBILITY[name], description=desc, version=v, n=n,
                       activated=sum(r["activated"] for r in recs),
                       spec_viol=sum(bool(r["mut"]["spec"]) for r in recs),
                       spec_viol_lat_bound=sum(bool(r["mut_lb"]["spec"]) for r in recs),
                       baseline_spec_viol=sum(bool(r["base"]["spec"]) for r in recs),
                       baseline_uvm_reject=sum(b["verdict"] != "ACCEPT" for b in base_rep),
                       req_ids=sorted({x for r in recs for x in r["mut"]["spec"]}))
            ex_saved = False
            for lag in lags:
                acc = [x["verdict"] == "ACCEPT" and (x.get("n_compared") or 0) >= 1 and x.get("sequence_order_ok") for x in rep[lag]]
                ok = lambda r, a, b, key: bool(r[key]["spec"]) and not r["base"]["spec"] and a and b["verdict"] == "ACCEPT"
                esc = [ok(r, a, b, "mut") for r, a, b in zip(recs, acc, base_rep)]
                esc_lb = [ok(r, a, b, "mut_lb") for r, a, b in zip(recs, acc, base_rep)]
                import validate_pg as VP
                race = [bool(VP.race_lines(r["cfg"], [c[2] for c in r["cycles"]], [c[3] for c in r["cycles"]])) for r in recs]
                row[f"lag{lag}"] = dict(uvm_accept=sum(acc), uvm_reject=sum(x["verdict"] == "REJECT" for x in rep[lag]),
                                        harness_error=sum(x["verdict"] not in ("ACCEPT", "REJECT") for x in rep[lag]),
                                        escape=sum(esc), escape_lat_bound=sum(esc_lb),
                                        race_dependent_escapes=sum(a and b for a, b in zip(esc_lb, race)),
                                        caught_violation=sum(bool(r["mut"]["spec"]) and x["verdict"] == "REJECT"
                                                             for r, x in zip(recs, rep[lag])),
                                        reject_reports=sorted({(x.get("reports") or [" file=? "])[0].split("file=")[1].split(" ")[0]
                                                               for x in rep[lag] if x["verdict"] == "REJECT"}))
                if not ex_saved and any(esc):
                    k = esc.index(True)
                    L.PT.write(OUT / "mutants" / f"{name}_{v}_ex.txt", T(recs[k]["cfg"], recs[k]["cycles"]))
                    row["example"] = dict(file=f"mutants/{name}_{v}_ex.txt", cfg=recs[k]["cfg"], sched=recs[k]["sched"],
                                          spec=recs[k]["mut"]["spec"], first=recs[k]["mut"]["first"], agent_cfg_lag=lag,
                                          n_compared=rep[lag][k].get("n_compared"))
                    ex_saved = True
            table.append(row)
            print(json.dumps({k: row[k] for k in row if k not in ("description",)}), flush=True)
            order = list(MM.MUTANTS)
            table.sort(key=lambda r: (order.index(r["mutant"]), r["version"] != "master"))
            (OUT / "mutants.json").write_text(json.dumps(table, indent=1))


# ------------------------------------------------------------------------------------------------
# Tables
# ------------------------------------------------------------------------------------------------
GROUPS = ["CLK", "DATA", "START", "END", "IDLE", "DIS", "DONE", "OTHER"]
MSTATES = ["PRECFG", "PREEN", "SAMPLED", "COLLECT", "WAIT", "POST", "AFTERDIS"]


def report():
    out = []
    st = {f.stem: json.loads(f.read_text()) for f in sorted((OUT / "stages").glob("*.json"))}
    summary = dict(stages={}, cells={})
    out.append("## Stage table\n\n| Stage | Top | Version | RTL | Defines | Parameters | Depth | Solver | Status | Wall (s) | Covers reached / unreached | Witness kinds |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
    for n, r in st.items():
        reached = {k: v for k, v in r["covers"].items() if v is not None}
        unre = [k for k, v in r["covers"].items() if v is None]
        kinds = {}
        for w in r["witnesses"]:
            kinds[w["kind"]] = kinds.get(w["kind"], 0) + 1
        status = r["status"] + (f" (last step started {r.get('last_step_started')})" if r["status"] == "TIMEOUT" else "")
        out.append(f"| `{n}` | `{r['top']}` | {r['version']} | {r['rtl'] or '-'} | {' '.join(r['defines']) or '-'} | {' '.join(r['params'])} | "
                   f"{r['depth']} | {r['solver']} | {status} | {r['wall_s']} | {len(reached)} / {len(unre)} | "
                   f"{'; '.join(f'{k}: {v}' for k, v in sorted(kinds.items())) or '-'} |")
        summary["stages"][n] = dict(status=r["status"], last_step_started=r.get("last_step_started"), depth=r["depth"], wall_s=r["wall_s"],
                                    reached=reached, unreached=unre, kinds=kinds)
    out.append("\n## B stages: covers\n\n| Stage | c_reject | c_reject_clean | c_vac | c_few | c_specviol | c_specviol_lb | Rejection witness |\n|---|---|---|---|---|---|---|---|")
    for n, r in st.items():
        if r["top"] != "pg_conf_rtl":
            continue
        c = r["covers"]
        f = lambda k: ("step %d" % c[k]) if c.get(k) is not None else "unreached"
        w = next((w for w in r["witnesses"] if "c_reject" in w["covers"]), None)
        wd = "-" if not w else (f"{w['kind']}; cfg polarity={w['cfg']['polarity']} inact_pcl={w['cfg']['inact_pcl']} inact_pda={w['cfg']['inact_pda']} "
                                f"len={w['cfg']['len']} reps={w['cfg']['reps']} prediv={w['cfg']['prediv']} data={w['cfg']['data']:#x}; agent line {w['agent_at']}; "
                                f"RTL identical={w['rtl_ok']}; port rejects={w['port_rejects']}; UVM {w['uvm_verdict']} n_compared={w['uvm_n_compared']} "
                                f"order_ok={w['sequence_order_ok']}; spec={w['spec']}; `{w['trace_file']}`")
        out.append(f"| `{n}` | {f('c_reject')} | {f('c_reject_clean')} | {f('c_vac')} | {f('c_few')} | {f('c_specviol')} | {f('c_specviol_lb')} | {wd} |")
    for n, r in st.items():
        if r["top"] != "pg_conf_free" or "NODONE" in r["defines"]:
            continue
        lim = r["depth"] - 1 if r["status"] == "DONE" else (r.get("last_step_started") or 1) - 1
        out.append(f"\n## C stage `{n}` ({r['version']}; {' '.join(r['defines'])}; {r['status']}; unreached cells are empty up to step {lim})\n\n"
                   "| Cell | Reached (step) | Witness kind | REQ ids | First violating line | n_compared | order ok | race | Nominal-prefix witness (step, kind, race) | Trace |\n|---|---|---|---|---|---|---|---|---|---|")
        cells = {}
        for g in GROUPS:
            for m in MSTATES:
                cn = f"{g}_{m}"
                step = r["covers"].get("c_" + cn)
                w = next((w for w in r["witnesses"] if "c_" + cn in w["covers"]), None)
                nw = next((w for w in r["witnesses"] if "n_" + cn in w["covers"]), None)
                ns = r["covers"].get("n_" + cn)
                cells[cn] = dict(step=step, kind=w and w["kind"], n_step=ns, n_kind=nw and nw["kind"], race=w and w["race_dependent"],
                                 n_race=nw and nw["race_dependent"], spec=w and w["spec"], n_spec=nw and nw["spec"],
                                 trace=w and w["trace_file"], n_trace=nw and nw["trace_file"])
                if step is None and ns is None:
                    continue
                nom = "-" if ns is None else f"step {ns}, {nw['kind'] if nw else '?'}, race={nw['race_dependent'] if nw else '?'}, `{nw['trace_file'] if nw else ''}`"
                out.append(f"| {cn} | {step} | {w['kind'] if w else '?'} | {' '.join(w['spec']) if w else ''} | {w['first'] if w else ''} | "
                           f"{w['uvm_n_compared'] if w else ''} | {w['sequence_order_ok'] if w else ''} | {w['race_dependent'] if w else ''} | {nom} | `{w['trace_file'] if w else ''}` |")
        emp = [c for c, v in cells.items() if v["step"] is None]
        out.append(f"\nUnreached cells ({len(emp)}): {', '.join(emp)}.")
        ctl = {k: r["covers"].get(k) for k in ("c_clean", "c_few", "c_esc_rest")}
        out.append(f"\nControls: {ctl}.")
        summary["cells"][n] = cells
    if (OUT / "mutants.json").exists():
        mt = json.loads((OUT / "mutants.json").read_text())
        out.append("\n## Mutants\n\n| Mutant | Mechanism | Version | n | Activated | Spec-violating (default) | Spec-violating (LAT_OPEN=0) | Baseline spec-violating | Baseline rejected | UVM accept / reject (lag 0) | Escapes (default) | Escapes (LAT_OPEN=0) | master lag 2: accept / reject / escapes | REQ ids |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for r in mt:
            l0 = r["lag0"]; l2 = r.get("lag2")
            out.append(f"| `{r['mutant']}` | {r['cls']} | {r['version']} | {r['n']} | {r['activated']} | {r['spec_viol']} | {r['spec_viol_lat_bound']} | "
                       f"{r['baseline_spec_viol']} | {r['baseline_uvm_reject']} | {l0['uvm_accept']} / {l0['uvm_reject']} | {l0['escape']} | {l0['escape_lat_bound']} | "
                       f"{'-' if not l2 else '%d / %d / %d' % (l2['uvm_accept'], l2['uvm_reject'], l2['escape'])} | {' '.join(r['req_ids'])} |")
        summary["mutants"] = mt
    if (OUT / "calib_summary.json").exists():
        summary["calibration"] = json.loads((OUT / "calib_summary.json").read_text())
    (OUT / "tables.md").write_text("\n".join(out) + "\n")
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))
    print("\n".join(out))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["calib", "formal", "mutants", "second", "report", "all"])
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--seed", type=int, default=6)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--timeout", type=int, default=2400)
    ap.add_argument("--solver", default="yices")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.cmd in ("calib", "all"):
        calib(a.n, a.seed)
    if a.cmd in ("formal", "all"):
        formal(a.only, a.timeout, a.solver, a.force)
    if a.cmd in ("mutants", "all"):
        mutants(min(a.n, 200), a.seed, a.only)
    if a.cmd in ("second", "all"):       # second pattern on the same channel, replay-only (Section 3.4.2)
        subprocess.run([sys.executable, str(ROOT / "harness/formal_pattgen/second_pattern.py"), "--n", "100",
                        "--seed", str(a.seed)], check=True)
    if a.cmd in ("report", "all"):
        report()
