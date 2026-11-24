#!/usr/bin/env python3
"""ESCAPE corpus: one campaign = one IP, one version, one generator (docs/SCALE_PLAN.md). Revision 3.

  campaign.py --ip pwm|pattgen --version master|eg --gen src|yosys|planted --name NAME
              [--n 300] [--configs 24] [--seed 20261124] [--jobs 3] [--planted NAME ...]
              [--batch-size 40] [--max-batches K] [--max-load 30] [--min-free-gib 6] [--stop-free-gib 4]

A campaign is processed in batches of mutants and is resumable. Each finished batch is one
directory <campaign>/batches/bNNNN/ that is written under a temporary name and renamed when
complete, so an interruption loses at most the batch in progress, and a restart neither repeats
nor mixes records: the batch membership is a deterministic function of the seed and the sources,
and a restart refuses to continue if the recorded plan (sources, configurations, mutant list,
labelling code) differs. `--max-batches K` processes at most K batches and exits (exit status 0 =
batches remain or all done; the summary line says which). The campaign-level files
(runs.jsonl.gz, traces.jsonl.gz, mutants.jsonl, campaign.json) are written when the last batch is
done, or by --finalize for a truncated campaign.

Stages per batch: build; RTL simulation, one simulator process per run; initial-value control
(scale_lib: x-state probe, random deposit; C5); oracle and checker port and replay, once per
distinct (configuration, trace) of the whole campaign; per-trace analysis (violating lines under
matched items, relation to the baseline); labels (label.py, revision 3).

Back-off: before each batch the 1-minute load average and the free disk space are read. Free
space under --stop-free-gib: exit status 3. Free space under --min-free-gib: wait. Load above
--max-load: wait up to two minutes, then run the batch with one worker.

Scratch: build/scale_<NAME>/<campaign>/ (private). Output: <data dir>/<NAME>/<campaign>/.
"""
from __future__ import annotations
import argparse, concurrent.futures as cf, json, os, pathlib, random, shutil, subprocess, sys, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scale_lib as SL, gen_src, gen_yosys, label as LB  # noqa: E402

_IP = None


def _eval_one(job):
    c, cycles = job
    t0 = time.time(); o = _IP.oracle(c, cycles); t1 = time.time(); p = _IP.port(c, cycles); t2 = time.time()
    return o, p, t1 - t0, t2 - t1


def sv2v_flat(ip, paths, out):
    r = subprocess.run(ip.sv2v_cmd(paths), capture_output=True, text=True, timeout=300)
    if r.returncode != 0 or not r.stdout.strip():
        return False, (r.stderr or r.stdout)[-400:]
    pathlib.Path(out).write_text(r.stdout)
    return True, ""


def free_gib(p):
    return shutil.disk_usage(p).free / 2**30


def back_off(a, out, log):
    """-> number of workers for the next batch; exits with status 3 under the stop limit."""
    waited = 0
    while True:
        fg, load = free_gib(out), os.getloadavg()[0]
        if fg < a.stop_free_gib:
            print(json.dumps(dict(stop="free disk under the stop limit", free_gib=round(fg, 2)))); sys.exit(3)
        if fg < a.min_free_gib and waited < 1800:
            time.sleep(60); waited += 60; continue
        if fg < a.min_free_gib:
            print(json.dumps(dict(stop="free disk under the back-off limit for 30 minutes", free_gib=round(fg, 2)))); sys.exit(3)
        if load > a.max_load and waited < 120:
            time.sleep(30); waited += 30; continue
        jobs = 1 if load > a.max_load else a.jobs
        log.update(load_before=round(load, 1), free_gib_before=round(fg, 2), waited_s=waited, workers=jobs)
        return jobs


def main():
    global _IP
    ap = argparse.ArgumentParser()
    ap.add_argument("--ip", required=True); ap.add_argument("--version", default="master")
    ap.add_argument("--gen", required=True, choices=["src", "yosys", "planted"]); ap.add_argument("--name", required=True)
    ap.add_argument("--n", type=int, default=300); ap.add_argument("--configs", type=int, default=24)
    ap.add_argument("--seed", default="20261124"); ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--planted", nargs="*", default=[]); ap.add_argument("--cfg-strata", nargs="*")
    ap.add_argument("--cfg-tag", default="cfg")
    ap.add_argument("--batch-size", type=int, default=40); ap.add_argument("--max-batches", type=int, default=0)
    ap.add_argument("--max-load", type=float, default=30.0)
    ap.add_argument("--min-free-gib", type=float, default=6.0); ap.add_argument("--stop-free-gib", type=float, default=4.0)
    ap.add_argument("--finalize", action="store_true", help="write the campaign-level files from the finished batches and exit")
    a = ap.parse_args()
    ip = _IP = SL.make_ip(a.ip, a.version)
    tag = f"{a.ip}_{a.version}_{a.gen}" + ("" if a.cfg_tag == "cfg" else f"_{a.cfg_tag}")
    work = SL.ROOT / f"build/scale_{a.name}" / tag
    shutil.rmtree(work, ignore_errors=True); work.mkdir(parents=True)
    out = SL.data_dir() / a.name / tag
    (out / "batches").mkdir(parents=True, exist_ok=True)
    t_start = time.time()
    code = SL.code_hashes()
    core = SL.sha256_text("".join(f"{k}:{v}\n" for k, v in sorted(code["files"].items())
                                  if k in ("campaign.py", "scale_lib.py", "label.py", "gen_src.py", "gen_yosys.py") or k.startswith("tb/")))

    # (0) private, content-hashed copy of the sources
    snap = work / "src"; snap.mkdir()
    paths, source_hash = {}, {}
    for n, p0 in ip.source_paths().items():
        shutil.copy2(p0, snap / n); paths[n] = snap / n; source_hash[n] = SL.sha256_file(snap / n)
    ip.use_snapshot(snap, source_hash)

    # (1) configurations
    strata = a.cfg_strata or ip.strata()
    configs = []
    for si, st in enumerate(strata):
        rng = random.Random(f"{a.seed}/{a.ip}/{a.version}/{a.cfg_tag}/{st}")
        k = a.configs // len(strata) + (1 if si < a.configs % len(strata) else 0)
        for j in range(k):
            c = ip.sample_config(rng, st); c["id"] = f"{st}-{j:03d}"; configs.append(c)
    in_lines = [ip.sim_line(c) for c in configs]
    n_cfg = len(configs)

    # (2) baseline build; simulation unless cached by an earlier invocation
    ok, msg = sv2v_flat(ip, paths, work / "base_flat.v")
    assert ok, "sv2v failed on the unmodified sources: " + msg
    ok, msg = SL.compile_sim([work / "base_flat.v"] + ip.extra_verilog(), ip.tb, work / "base_sim")
    assert ok, "iverilog failed on the unmodified sources: " + msg
    base_x = SL.x_state_at_release(work / "base_sim", in_lines[0], work / "xp_base")
    assert base_x is not None, "x-state probe failed on the unmodified design"

    # (3) mutant list
    mutants, gen_info, chparam = [], {}, ""
    if a.gen == "src":
        mpaths = {n: paths[n] for n in ip.mutable}
        mutants, by_op, total = gen_src.generate(mpaths, a.n, a.seed)
        gen_info = dict(candidates=total, candidates_by_operator=by_op, files=sorted(mpaths))
    elif a.gen == "yosys":
        import re as _re
        mods = SL.split_modules((work / "base_flat.v").read_text())
        wrap_text, chparam = gen_yosys.strip_params(mods[ip.top_wrap], ip.dut_top)
        (work / "wrap.v").write_text(wrap_text + "\n")
        (work / "dut.v").write_text("\n".join(t for n, t in mods.items() if n != ip.top_wrap) + "\n")
        cmds, gen_info = gen_yosys.list_mutations("dut.v", ip.dut_top, a.n, int(str(a.seed)[-6:]), work,
                                                  [pathlib.Path(n).stem for n in ip.mutable], chparam)
        mutants = [dict(id=gen_yosys.mutant_id(c), generator="yosys", command=c, **gen_yosys.describe(c)) for c in cmds]
        mutants.insert(0, dict(id="y_identity", generator="yosys", command=None, operator="identity"))
        ok, msg = gen_yosys.make("dut.v", ip.dut_top, None, work / "identity.v", work, "mk_identity", chparam)
        assert ok, "yosys failed on the unmodified design: " + msg
        have = set(_re.findall(r"^module\s+(\S+?)\s*[(;]", (work / "identity.v").read_text(), _re.M))
        (work / "aux.v").write_text("\n".join(t for n, t in mods.items() if n != ip.top_wrap and n not in have) + "\n")
        gen_info["dut_netlist_sha256"] = SL.sha256_file(work / "dut.v")
    else:
        for name in a.planted:
            d = ip.planted_dir(name)
            desc = SL.sanitize((d / "MUTATION.txt").read_text().strip()[:400]) if (d / "MUTATION.txt").exists() else ""
            mutants.append(dict(id=name, generator="planted", operator="planted", files=sorted(f.name for f in d.glob("*.sv")),
                                description=desc, _dir=d))
    batches = [mutants[i:i + a.batch_size] for i in range(0, len(mutants), a.batch_size)]

    # plan: a restart must find the same plan
    plan = dict(name=a.name, campaign=tag, seed=str(a.seed), n_configs=n_cfg, strata=strata, batch_size=a.batch_size,
                configs_sha256=SL.sha256_text(json.dumps(configs, sort_keys=True)),
                mutants_sha256=SL.sha256_text("\n".join(m["id"] for m in mutants)), n_mutants=len(mutants), n_batches=len(batches),
                labelling_code_sha256=core, source_sha256=dict(sorted(source_hash.items())),
                base_netlist_sha256=SL.sha256_file(work / "base_flat.v"), replay_binary_sha256=SL.sha256_file(ip.replay_exe),
                label_revision=LB.REVISION)
    pf = out / "plan.json"
    if pf.exists():
        old = json.loads(pf.read_text())
        diff = [k for k in plan if old.get(k) != plan[k]]
        assert not diff, f"restart refused: the recorded plan differs in {diff}"
    else:
        pf.write_text(json.dumps(plan, indent=1, sort_keys=True))
        (out / "configs.json").write_text(json.dumps(configs, indent=1, sort_keys=True))

    done = lambda name: (out / "batches" / name / "batch.json").exists()
    for stale in (out / "batches").glob("tmp_*"):
        shutil.rmtree(stale, ignore_errors=True)          # an interrupted batch: discarded whole

    # evaluation cache of the campaign: every distinct (configuration index, trace sha256)
    cache = {}
    for bd in sorted((out / "batches").iterdir()):
        if (bd / "batch.json").exists():
            for e in SL.read_jsonl_gz(bd / "evals.jsonl.gz"):
                cache[(e["i"], e["sha256"])] = e

    def evaluate(new, jobs, tm):
        """new: {(i, sha): cycles}. Oracle, port, replay and per-trace analysis; fills the cache."""
        keys = list(new)
        if not keys:
            return
        import multiprocessing as mp
        t0 = time.time()
        with mp.get_context("fork").Pool(jobs) as pool:
            ev = pool.map(_eval_one, [(configs[i], new[(i, h)]) for i, h in keys], chunksize=4)
        tm.add("oracle_port_wall", time.time() - t0, len(keys))
        tm.add("oracle_cpu", sum(e[2] for e in ev), len(keys)); tm.add("port_cpu", sum(e[3] for e in ev), len(keys))
        (work / "replay").mkdir(exist_ok=True)

        def rp(args):
            j, (i, h) = args
            t0 = time.time()
            r = ip.replay(configs[i], new[(i, h)], work / "replay", f"r{os.getpid()}_{j}")
            return r, time.time() - t0
        t0 = time.time()
        with cf.ThreadPoolExecutor(jobs) as ex:
            rr = list(ex.map(rp, enumerate(keys)))
        tm.add("replay_wall", time.time() - t0, len(keys)); tm.add("replay_proc", sum(x[1] for x in rr), len(keys))
        for (i, h), (o, p, _, _), (r, _) in zip(keys, ev, rr):
            c, cyc = configs[i], new[(i, h)]
            acc_viol = o["spec_viol"] and r["verdict"] == "ACCEPT"
            cov = ip.covering(c, cyc, o["first_viol"], p, r) if acc_viol else None
            mv = ip.matched_violation(c, cyc, r) if acc_viol and r.get("items_consistent") else (None, None, None)
            cache[(i, h)] = dict(i=i, sha256=h, cfg_id=c["id"], n_lines=len(cyc), body=ip.pack(cyc),
                                 oracle={x: o[x] for x in ("spec_viol", "req_ids", "first_viol", "silent_viol", "silent_ids",
                                                           "calibrated_req_ids", "sets", "oracle_oob") if x in o},
                                 port={x: p[x] for x in ("reject", "n_items", "n_compared", "port_oob")},
                                 real={x: r[x] for x in r if x != "items"}, real_items=r.get("items", []),
                                 real_items_consistent=r.get("items_consistent"), covering=cov,
                                 matched_violation=mv[0], n_violating_lines=mv[1], n_violating_lines_under_matched_item=mv[2],
                                 race=bool(ip.race(c, cyc)), bench_timeout=bool(ip.bench_timeout(c, cyc)))

    def record(d, gen, i, cyc, bad, base_sha, base_cyc, base_rec, init_dep=False):
        c = configs[i]
        rid = f"{a.ip}-{a.version}-{d}-{c['id']}"
        if cyc is None:
            rec = dict(run_id=rid, ip=a.ip, version=a.version, design=d, generator=gen, cfg_id=c["id"], stratum=c["stratum"],
                       trace_sha256=None, n_lines=0, activated=None, invalid=bad, flags=dict(invalid=True),
                       oracle=None, port=None, real=dict(verdict="NONE"), covering=None, matched_violation=None)
            rec["label"] = LB.label(rec, base_rec)
            return rec
        h = SL.sha256_text(ip.canonical(c, cyc))
        e = cache[(i, h)]
        o, r = e["oracle"], e["real"]
        oob = ip.cfg_oob(c)
        rel = ip.relation(c, cyc, base_cyc) if d != "base" and h != base_sha else dict(kind=None, shift=None)
        flags = dict(invalid=False, cfg_oob=bool(oob or o.get("oracle_oob")), scn_oob=not r.get("sequence_order_ok", True),
                     race=e["race"], bench_timeout=e["bench_timeout"], replay_timeout=r["verdict"] == "TIMEOUT",
                     port_oob=bool(e["port"].get("port_oob")), init_dependent=bool(init_dep),
                     viol_before_enable=bool(o["first_viol"] is not None and o["first_viol"] < ip.enable_line(c)),
                     subbeat=bool(rel["kind"] and ip.subbeat(c, rel)))
        rec = dict(run_id=rid, ip=a.ip, version=a.version, design=d, generator=gen, cfg_id=c["id"], stratum=c["stratum"],
                   trace_sha256=h, n_lines=len(cyc), activated=(None if d == "base" else h != base_sha), invalid=None, flags=flags,
                   oracle={x: o[x] for x in o if x != "oracle_oob"}, port={x: e["port"][x] for x in ("reject", "n_items", "n_compared")},
                   real=r, covering=e["covering"], matched_violation=e["matched_violation"], relation=rel)
        if oob:
            rec["cfg_oob_reason"] = oob
        rec["label"] = LB.label(rec, base_rec)
        if d != "base":
            rec["baseline"] = dict(run_id=base_rec["run_id"], label=base_rec["label"], trace_sha256=base_rec["trace_sha256"])
        return rec

    def write_batch(name, records, muts, new_keys, info):
        tmp = out / "batches" / f"tmp_{name}_{os.getpid()}"
        shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()
        SL.write_jsonl_gz(tmp / "runs.jsonl.gz", records)
        SL.write_jsonl_gz(tmp / "evals.jsonl.gz", [cache[k] for k in new_keys])
        (tmp / "mutants.jsonl").write_text("".join(json.dumps({k: v for k, v in m.items() if not k.startswith("_")}, sort_keys=True) + "\n" for m in muts))
        info.update(n_records=len(records), n_new_evaluations=len(new_keys), n_mutants=len(muts),
                    files={f.name: SL.sha256_file(f) for f in sorted(tmp.iterdir())})
        (tmp / "batch.json").write_text(json.dumps(info, indent=1, sort_keys=True))
        os.rename(tmp, out / "batches" / name)

    # baseline batch
    bf = out / "batches" / "base"
    if done("base"):
        base_runs = SL.read_jsonl_gz(bf / "runs.jsonl.gz")
        base_cyc = [ip.unpack(cache[(i, r["trace_sha256"])]["body"]) for i, r in enumerate(base_runs)]
    elif not a.finalize:
        tm = SL.Timer(); log = {}
        jobs = back_off(a, out, log)
        t0 = time.time()
        raw, _ = SL.run_sim_isolated(work / "base_sim", in_lines, work, None, timeout=600)
        tm.add("rtl_sim", time.time() - t0, n_cfg)
        base_cyc = []
        for c, lines in zip(configs, raw):
            cyc, bad = ip.parse(lines, c)
            assert cyc is not None, f"baseline simulation invalid ({bad}) for {c['id']}"
            base_cyc.append(cyc)
        new = {(i, SL.sha256_text(ip.canonical(configs[i], cyc))): cyc for i, cyc in enumerate(base_cyc)}
        evaluate(new, jobs, tm)
        base_runs = [record("base", "none", i, cyc, None, None, None, None) for i, cyc in enumerate(base_cyc)]
        write_batch("base", base_runs, [], list(new), dict(batch="base", timing=tm.summary(), wall_seconds=round(time.time() - t0, 1), **log))
    base_sha = [r["trace_sha256"] for r in base_runs]
    t_base = max(0.05, 0.3)
    sim_timeout = 60.0

    def build_and_sim(m):
        md = work / "m" / m["id"]; md.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        res = dict(status="ok", cyc=None, bad=None, t_build=0.0, t_sim=0.0, t_init=0.0, netlist=None, msg="", init=None, init_dep=[False] * n_cfg)
        try:
            if a.gen == "yosys":
                ok, msg = gen_yosys.make("dut.v", ip.dut_top, m["command"], md / "mut.v", work, "mk_" + m["id"], chparam)
                if not ok:
                    res.update(status="yosys_fail", msg=msg, t_build=time.time() - t0); return res
                srcs = [work / "wrap.v", work / "aux.v", md / "mut.v"]
                res["netlist"] = SL.sha256_file(md / "mut.v")
            else:
                p2 = dict(paths)
                if a.gen == "src":
                    (md / m["file"]).write_text(m["_text"]); p2[m["file"]] = md / m["file"]
                else:
                    for f in m["_dir"].glob("*.sv"):
                        shutil.copy2(f, md / f.name); p2[f.name] = md / f.name
                ok, msg = sv2v_flat(ip, p2, md / "flat.v")
                if not ok:
                    res.update(status="sv2v_fail", msg=msg, t_build=time.time() - t0); return res
                srcs = [md / "flat.v"]
                res["netlist"] = SL.sha256_file(md / "flat.v")
            srcs = srcs + ip.extra_verilog()
            ok, msg = SL.compile_sim(srcs, ip.tb, md / "sim")
        except subprocess.TimeoutExpired:
            res.update(status="build_timeout", t_build=time.time() - t0); return res
        res["t_build"] = time.time() - t0
        if not ok:
            res.update(status="iverilog_fail", msg=msg); return res
        t0 = time.time()
        raw, st = SL.run_sim_isolated(md / "sim", in_lines, md, None, timeout=sim_timeout, tag="a")
        res["t_sim"] = time.time() - t0
        p = [ip.parse(lines, c) for c, lines in zip(configs, raw)]
        res["cyc"], res["bad"] = [x[0] for x in p], [x[1] if s == "ok" or x[1] is None else s for x, s in zip(p, st)]
        # initial-value control
        t0 = time.time()
        xs = SL.x_state_at_release(md / "sim", in_lines[0], md / "xp")
        if xs is None:
            res["init"] = dict(probe="failed"); res["init_dep"] = [True] * n_cfg
        else:
            regs = {k: v for k, v in xs.items() if k not in base_x and v[1] == "reg"}
            res["init"] = dict(probe="ok", uninitialised_registers=len(regs), names=sorted(regs)[:6], runs_dependent=0)
            if regs:
                dep = [False] * n_cfg
                for seed in (0, 1):                     # a random value and its complement
                    (md / f"dep{seed}.v").write_text(SL.deposit_module(regs, m["id"], complement=bool(seed)))
                    ok2, msg2 = SL.compile_sim(srcs + [md / f"dep{seed}.v"], ip.tb, md / f"sim{seed}")
                    if not ok2:
                        res["init"]["deposit"] = "compile failed: " + SL.sanitize(msg2)[-120:]; dep = [True] * n_cfg; break
                    raw2, _ = SL.run_sim_isolated(md / f"sim{seed}", in_lines, md, None, timeout=sim_timeout, tag=f"d{seed}_")
                    dep = [d or (x != y) for d, x, y in zip(dep, raw, raw2)]
                res["init_dep"] = dep; res["init"]["runs_dependent"] = sum(dep)
        res["t_init"] = time.time() - t0
        shutil.rmtree(md, ignore_errors=True)
        return res

    n_done_now, stopped = 0, None
    for bi, bm in enumerate(batches):
        name = f"b{bi:04d}"
        if a.finalize or done(name):
            continue
        if a.max_batches and n_done_now >= a.max_batches:
            stopped = "max-batches"; break
        tm = SL.Timer(); log = {}
        jobs = back_off(a, out, log)
        t0 = time.time()
        with cf.ThreadPoolExecutor(jobs) as ex:
            built = list(ex.map(build_and_sim, bm))
        new = {}
        for m, b in zip(bm, built):
            m["build_status"] = b["status"]; m["netlist_sha256"] = b["netlist"]; m["init_probe"] = b["init"]
            tm.add("mutant_build", b["t_build"])
            if b["cyc"] is None:
                m["build_message"] = SL.sanitize(b["msg"] or "")[-200:]; continue
            tm.add("rtl_sim", b["t_sim"], n_cfg); tm.add("init_control", b["t_init"])
            for i, cyc in enumerate(b["cyc"]):
                if cyc is not None:
                    k = (i, SL.sha256_text(ip.canonical(configs[i], cyc)))
                    if k not in cache:
                        new.setdefault(k, cyc)
        evaluate(new, jobs, tm)
        records = []
        for m, b in zip(bm, built):
            rs = []
            if b["cyc"] is not None:
                rs = [record(m["id"], a.gen, i, b["cyc"][i], b["bad"][i], base_sha[i], base_cyc[i], base_runs[i], b["init_dep"][i]) for i in range(n_cfg)]
            m["n_runs"] = len(rs); m["n_activated"] = sum(bool(r["activated"]) for r in rs)
            m["signature_sha256"] = SL.sha256_text("|".join(str(r["trace_sha256"]) for r in rs)) if rs else None
            m["labels"] = {}
            for r in rs:
                m["labels"][r["label"]] = m["labels"].get(r["label"], 0) + 1
            records += rs
        write_batch(name, records, bm, list(new), dict(batch=name, timing=tm.summary(), wall_seconds=round(time.time() - t0, 1), **log))
        n_done_now += 1
    shutil.rmtree(work / "m", ignore_errors=True); shutil.rmtree(work / "replay", ignore_errors=True)

    names = ["base"] + [f"b{i:04d}" for i in range(len(batches))]
    finished = [n for n in names if done(n)]
    complete = len(finished) == len(names)
    summary = dict(campaign=tag, batches_done=len(finished) - 1, batches_total=len(batches), complete=complete,
                   batches_this_invocation=n_done_now, wall_s=round(time.time() - t_start, 1))
    if complete or a.finalize:
        runs, muts_all, tm_all, wall, infos = [], [], SL.Timer(), 0.0, []
        for n in finished:
            bd = out / "batches" / n
            runs += SL.read_jsonl_gz(bd / "runs.jsonl.gz")
            muts_all += [json.loads(l) for l in (bd / "mutants.jsonl").read_text().splitlines() if l.strip()]
            info = json.loads((bd / "batch.json").read_text()); infos.append(info); wall += info["wall_seconds"]
            for k, v in info["timing"].items():
                tm_all.add(k, v["seconds"], v["count"])
        seen = set()
        for r in runs:
            r["evaluated"] = bool(r["trace_sha256"]) and (r["cfg_id"], r["trace_sha256"]) not in seen
            seen.add((r["cfg_id"], r["trace_sha256"]))
        SL.write_jsonl_gz(out / "runs.jsonl.gz", runs)
        SL.write_jsonl_gz(out / "traces.jsonl.gz", [{k: v for k, v in e.items() if k in (
            "sha256", "cfg_id", "n_lines", "body", "real_items", "real_items_consistent", "n_violating_lines",
            "n_violating_lines_under_matched_item")} for _, e in sorted(cache.items())])
        (out / "mutants.jsonl").write_text("".join(json.dumps(m, sort_keys=True) + "\n" for m in muts_all))
        meta = dict(plan, generator=a.gen, ip=a.ip, version=a.version, cfg_tag=a.cfg_tag, complete=complete,
                    batches_done=len(finished) - 1, n_mutants=len(muts_all), n_runs=len(runs), n_distinct_evaluations=len(cache),
                    generator_info=gen_info, jobs=a.jobs, wall_seconds=round(wall, 1), timing=tm_all.summary(),
                    batch_log=[{k: i.get(k) for k in ("batch", "wall_seconds", "workers", "load_before", "free_gib_before", "waited_s", "n_records")} for i in infos],
                    isolation="one simulator process per run", initial_value_control="x-state probe at reset release; deposit of a seeded random value and of its complement",
                    repo_commit=SL.git_commit(), pipeline_code=code, tools=SL.tool_versions(),
                    files={f.name: dict(sha256=SL.sha256_file(f), bytes=f.stat().st_size)
                           for f in sorted(out.iterdir()) if f.is_file() and f.name != "campaign.json"})
        (out / "campaign.json").write_text(json.dumps(meta, indent=1, sort_keys=True))
        lab = {}
        for r in runs:
            lab[r["label"]] = lab.get(r["label"], 0) + 1
        summary.update(runs=len(runs), distinct=len(cache), labels=dict(sorted(lab.items())))
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
