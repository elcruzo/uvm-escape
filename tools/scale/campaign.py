#!/usr/bin/env python3
"""ESCAPE corpus: one campaign = one IP, one version, one generator (docs/SCALE_PLAN.md). Revision 2.

  campaign.py --ip pwm|pattgen|spi_host|csrng --version master|eg --gen src|yosys|planted --name NAME
              [--n 300] [--configs 24] [--seed 20261124] [--jobs 3] [--planted NAME ...]
              [--cfg-strata plain ...]

Stages: (0) private hashed copy of the sources, (1) configurations, (2) baseline, (3) mutant
generation and build, (4) RTL simulation, ONE SIMULATOR PROCESS PER RUN, executed twice per design
in two different orders (order-permutation control: the trace of a configuration must not depend
on the order), (5) oracle and checker port, (6) replay through the real UVM classes, (7) labels,
(8) storage. Stages 5 and 6 are evaluated once per distinct (configuration, trace).

Scratch: build/scale_<NAME>/<campaign>/ (private). Output: <data dir>/<NAME>/<campaign>/
  runs.jsonl.gz, traces.jsonl.gz, mutants.jsonl, configs.json, campaign.json
"""
from __future__ import annotations
import argparse, concurrent.futures as cf, json, os, pathlib, random, shutil, subprocess, sys, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scale_lib as SL, gen_src, gen_yosys, label as LB  # noqa: E402

_IP = None   # adapter; inherited by forked workers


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


def main():
    global _IP
    ap = argparse.ArgumentParser()
    ap.add_argument("--ip", required=True); ap.add_argument("--version", default="master")
    ap.add_argument("--gen", required=True, choices=["src", "yosys", "planted"]); ap.add_argument("--name", required=True)
    ap.add_argument("--n", type=int, default=300); ap.add_argument("--configs", type=int, default=24)
    ap.add_argument("--seed", default="20261124"); ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--planted", nargs="*", default=[]); ap.add_argument("--cfg-strata", nargs="*")
    ap.add_argument("--cfg-tag", default="cfg")
    ap.add_argument("--keep-scratch", action="store_true")
    a = ap.parse_args()
    ip = _IP = SL.make_ip(a.ip, a.version)
    tag = f"{a.ip}_{a.version}_{a.gen}" + ("" if a.cfg_tag == "cfg" else f"_{a.cfg_tag}")
    work = SL.ROOT / f"build/scale_{a.name}" / tag
    shutil.rmtree(work, ignore_errors=True); work.mkdir(parents=True)
    out = SL.data_dir() / a.name / tag
    out.mkdir(parents=True, exist_ok=True)
    tm = SL.Timer(); t_start = time.time()
    code = SL.code_hashes()                       # hash of the pipeline code, taken before anything runs

    # (0) private, content-hashed copy of every RTL source, the wrapper and the testbench
    snap = work / "src"; snap.mkdir()
    paths, source_hash = {}, {}
    for n, p0 in ip.source_paths().items():
        shutil.copy2(p0, snap / n); paths[n] = snap / n; source_hash[n] = SL.sha256_file(snap / n)
    ip.use_snapshot(snap, source_hash)

    # (1) configurations
    strata = a.cfg_strata or ip.STRATA
    configs = []
    for si, st in enumerate(strata):
        rng = random.Random(f"{a.seed}/{a.ip}/{a.version}/{a.cfg_tag}/{st}")
        k = a.configs // len(strata) + (1 if si < a.configs % len(strata) else 0)
        for j in range(k):
            c = ip.sample_config(rng, st); c["id"] = f"{st}-{j:03d}"; configs.append(c)
    in_lines = [ip.sim_line(c) for c in configs]
    n_cfg = len(configs)
    order_fwd = list(range(n_cfg))
    order_perm = list(range(n_cfg)); random.Random(f"{a.seed}/order").shuffle(order_perm)
    if order_perm == order_fwd:
        order_perm.reverse()

    # (2) baseline
    t0 = time.time()
    ok, msg = sv2v_flat(ip, paths, work / "base_flat.v")
    assert ok, "sv2v failed on the unmodified sources: " + msg
    ok, msg = SL.compile_sim([work / "base_flat.v"] + ip.extra_verilog(), ip.tb, work / "base_sim")
    assert ok, "iverilog failed on the unmodified sources: " + msg
    tm.add("build_baseline", time.time() - t0)
    t0 = time.time()
    raw, _ = SL.run_sim_isolated(work / "base_sim", in_lines, work, order_fwd, timeout=600)
    t_base_sim = time.time() - t0
    tm.add("rtl_sim", t_base_sim, n_cfg)
    sim_timeout = max(30.0, 15 * t_base_sim / n_cfg * 3)      # per run; a non-terminating mutant is cut
    base_cyc = []
    for c, lines in zip(configs, raw):
        cyc, bad = ip.parse(lines, c)
        assert cyc is not None, f"baseline simulation invalid ({bad}) for {c['id']}"
        base_cyc.append(cyc)

    # (3) mutants
    mutants, gen_info, chparam = [], {}, ""
    if a.gen == "src":
        mpaths = {n: paths[n] for n in ip.mutable}
        t0 = time.time()
        mutants, by_op, total = gen_src.generate(mpaths, a.n, a.seed)
        tm.add("generate", time.time() - t0, len(mutants))
        gen_info = dict(candidates=total, candidates_by_operator=by_op, files=sorted(mpaths))
    elif a.gen == "yosys":
        import re as _re
        mods = SL.split_modules((work / "base_flat.v").read_text())
        wrap_text, chparam = gen_yosys.strip_params(mods[ip.top_wrap], ip.dut_top)
        (work / "wrap.v").write_text(wrap_text + "\n")
        (work / "dut.v").write_text("\n".join(t for n, t in mods.items() if n != ip.top_wrap) + "\n")
        t0 = time.time()
        cmds, info = gen_yosys.list_mutations("dut.v", ip.dut_top, a.n, int(str(a.seed)[-6:]), work,
                                              [pathlib.Path(n).stem for n in ip.mutable], chparam)
        tm.add("generate", time.time() - t0, len(cmds))
        gen_info = info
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

    def build_and_sim(m):
        md = work / "m" / m["id"]; md.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        res = dict(status="ok", cyc=None, bad=None, t_build=0.0, t_sim=0.0, netlist=None, order_equal=None, msg="")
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
            ok, msg = SL.compile_sim(srcs + ip.extra_verilog(), ip.tb, md / "sim")
        except subprocess.TimeoutExpired:
            res.update(status="build_timeout", t_build=time.time() - t0); return res
        res["t_build"] = time.time() - t0
        if not ok:
            res.update(status="iverilog_fail", msg=msg); return res
        t0 = time.time()
        raw1, st1 = SL.run_sim_isolated(md / "sim", in_lines, md, order_fwd, timeout=sim_timeout, tag="a")
        raw2, st2 = SL.run_sim_isolated(md / "sim", in_lines, md, order_perm, timeout=sim_timeout, tag="b")
        res["t_sim"] = time.time() - t0
        res["order_equal"] = sum(x == y for x, y in zip(raw1, raw2))
        p = [ip.parse(lines, c) for c, lines in zip(configs, raw1)]
        res["cyc"], res["bad"] = [x[0] for x in p], [x[1] if s == "ok" or x[1] is None else s for x, s in zip(p, st1)]
        if not a.keep_scratch:
            shutil.rmtree(md, ignore_errors=True)
        return res

    with cf.ThreadPoolExecutor(a.jobs) as ex:
        built = list(ex.map(build_and_sim, mutants))
    for m, b in zip(mutants, built):
        m["build_status"] = b["status"]
        m["netlist_sha256"] = b["netlist"]
        if b["cyc"] is None:
            m["build_message"] = SL.sanitize(b["msg"] or "")[-200:]
        else:
            m["order_test"] = dict(configurations=n_cfg, equal=b["order_equal"])
            tm.add("rtl_sim", b["t_sim"], 2 * n_cfg)
        tm.add("mutant_build", b["t_build"])

    # (4) run table; distinct (configuration, trace) pairs
    designs = [("base", base_cyc, [None] * n_cfg)] + [(m["id"], b["cyc"], b["bad"]) for m, b in zip(mutants, built) if b["cyc"] is not None]
    sha, uniq = {}, {}
    for d, cycs, bad in designs:
        for i, c in enumerate(configs):
            if cycs[i] is None:
                continue
            h = SL.sha256_text(ip.canonical(c, cycs[i]))
            sha[(d, i)] = h
            uniq.setdefault((i, h), cycs[i])
    keys = list(uniq)

    # (5) oracle and port
    import multiprocessing as mp
    t0 = time.time()
    with mp.get_context("fork").Pool(a.jobs) as pool:
        ev = pool.map(_eval_one, [(configs[i], uniq[(i, h)]) for i, h in keys], chunksize=4)
    tm.add("oracle_port_wall", time.time() - t0, len(keys))
    tm.add("oracle_cpu", sum(e[2] for e in ev), len(keys)); tm.add("port_cpu", sum(e[3] for e in ev), len(keys))
    oracle = {k: e[0] for k, e in zip(keys, ev)}
    port = {k: e[1] for k, e in zip(keys, ev)}

    # (6) replay
    (work / "replay").mkdir(exist_ok=True)

    def rp(args):
        j, (i, h) = args
        t0 = time.time()
        r = ip.replay(configs[i], uniq[(i, h)], work / "replay", f"r{j}")
        return r, time.time() - t0
    t0 = time.time()
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        rr = list(ex.map(rp, enumerate(keys)))
    tm.add("replay_wall", time.time() - t0, len(keys))
    tm.add("replay_proc", sum(x[1] for x in rr), len(keys))
    real = {k: x[0] for k, x in zip(keys, rr)}

    # (7) records and labels
    records, seen, base_rec = [], set(), {}
    for d, cycs, bad in designs:
        for i, c in enumerate(configs):
            rid = f"{a.ip}-{a.version}-{d}-{c['id']}"
            gen = a.gen if d != "base" else "none"
            if cycs[i] is None:
                rec = dict(run_id=rid, ip=a.ip, version=a.version, design=d, generator=gen, cfg_id=c["id"], stratum=c["stratum"],
                           trace_sha256=None, n_lines=0, activated=None, invalid=bad[i], evaluated=False,
                           flags=dict(invalid=True), oracle=None, port=None, real=dict(verdict="NONE"), covering=None)
                rec["label"] = LB.label(rec, base_rec.get(i))
                records.append(rec)
                continue
            h = sha[(d, i)]; k = (i, h)
            o, p, r = oracle[k], port[k], real[k]
            oob = ip.cfg_oob(c)
            cov = ip.covering(c, cycs[i], o["first_viol"], p, r) if (o["spec_viol"] and r["verdict"] == "ACCEPT") else None
            bt = ip.bench_timeout(c, cycs[i])
            en = ip.enable_line(c)
            flags = dict(invalid=False, cfg_oob=bool(oob or o.get("oracle_oob")), scn_oob=not r.get("sequence_order_ok", True),
                         race=bool(ip.race(c, cycs[i])), bench_timeout=bool(bt), replay_timeout=r["verdict"] == "TIMEOUT",
                         port_oob=bool(p.get("port_oob")),
                         viol_before_enable=bool(o["first_viol"] is not None and o["first_viol"] < en))
            rec = dict(run_id=rid, ip=a.ip, version=a.version, design=d, generator=gen, cfg_id=c["id"], stratum=c["stratum"],
                       trace_sha256=h, n_lines=len(cycs[i]), activated=(None if d == "base" else h != sha[("base", i)]),
                       invalid=None, evaluated=k not in seen, flags=flags,
                       oracle={x: o[x] for x in ("spec_viol", "req_ids", "first_viol", "silent_viol", "silent_ids",
                                                 "calibrated_req_ids", "sets") if x in o},
                       port={x: p[x] for x in ("reject", "n_items", "n_compared")},
                       real={x: r[x] for x in r if x != "items"}, covering=cov)
            if oob:
                rec["cfg_oob_reason"] = oob
            seen.add(k)
            if d == "base":
                base_rec[i] = rec
            rec["label"] = LB.label(rec, base_rec.get(i) if d != "base" else None)
            if d != "base":
                b = base_rec[i]
                rec["baseline"] = dict(run_id=b["run_id"], label=b["label"], trace_sha256=b["trace_sha256"])
            records.append(rec)

    # (8) storage
    t0 = time.time()
    SL.write_jsonl_gz(out / "runs.jsonl.gz", records)
    SL.write_jsonl_gz(out / "traces.jsonl.gz",
                      [dict(sha256=h, cfg_id=configs[i]["id"], n_lines=len(uniq[(i, h)]), body=ip.pack(uniq[(i, h)]),
                            real_items=real[(i, h)].get("items", []), real_items_consistent=real[(i, h)].get("items_consistent"))
                       for i, h in keys])
    by_design = {}
    for r in records:
        by_design.setdefault(r["design"], []).append(r)
    with open(out / "mutants.jsonl", "w") as f:
        for m in mutants:
            rs = by_design.get(m["id"], [])
            m["n_runs"] = len(rs)
            m["n_activated"] = sum(bool(r["activated"]) for r in rs)
            m["signature_sha256"] = SL.sha256_text("|".join(str(r["trace_sha256"]) for r in rs)) if rs else None
            m["labels"] = {}
            for r in rs:
                m["labels"][r["label"]] = m["labels"].get(r["label"], 0) + 1
            f.write(json.dumps({k: v for k, v in m.items() if not k.startswith("_")}, sort_keys=True) + "\n")
    (out / "configs.json").write_text(json.dumps(configs, indent=1, sort_keys=True))
    tm.add("store", time.time() - t0, len(records))
    ot = [m["order_test"] for m in mutants if "order_test" in m]
    meta = dict(name=a.name, ip=a.ip, version=a.version, generator=a.gen, seed=str(a.seed), cfg_tag=a.cfg_tag, strata=strata,
                n_configs=n_cfg, n_mutants=len(mutants), n_runs=len(records), n_distinct_evaluations=len(keys),
                generator_info=gen_info, jobs=a.jobs, wall_seconds=round(time.time() - t_start, 1),
                load_average_end=[round(x, 1) for x in os.getloadavg()], timing=tm.summary(),
                isolation="one simulator process per run",
                order_permutation_test=dict(order=order_perm, designs_tested=len(ot),
                                            designs_all_equal=sum(x["equal"] == x["configurations"] for x in ot),
                                            runs_compared=sum(x["configurations"] for x in ot), runs_equal=sum(x["equal"] for x in ot)),
                label_revision=2, repo_commit=SL.git_commit(), pipeline_code=code, tools=SL.tool_versions(),
                replay_binary_sha256=SL.sha256_file(ip.replay_exe), base_netlist_sha256=SL.sha256_file(work / "base_flat.v"),
                source_sha256=dict(sorted(source_hash.items())), source_snapshot="private copy at batch start",
                files={f.name: dict(sha256=SL.sha256_file(f), bytes=f.stat().st_size)
                       for f in sorted(out.iterdir()) if f.name != "campaign.json"})
    (out / "campaign.json").write_text(json.dumps(meta, indent=1, sort_keys=True))
    if not a.keep_scratch:
        shutil.rmtree(work / "m", ignore_errors=True); shutil.rmtree(work / "replay", ignore_errors=True)
    lab, st = {}, {}
    for r in records:
        lab[r["label"]] = lab.get(r["label"], 0) + 1
    for m in mutants:
        st[m["build_status"]] = st.get(m["build_status"], 0) + 1
    print(json.dumps(dict(campaign=tag, mutants=len(mutants), build_status=st, runs=len(records), distinct=len(keys),
                          order_test=meta["order_permutation_test"] | {"order": None}, labels=dict(sorted(lab.items())),
                          wall_s=meta["wall_seconds"], stage_seconds={k: v["seconds"] for k, v in meta["timing"].items()})))


if __name__ == "__main__":
    main()
