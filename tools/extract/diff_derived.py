#!/usr/bin/env python3
"""Differential test of the mechanically derived PATTGEN model against the real UVM classes,
and line coverage of the real classes under the same traces.

  .venv/bin/python tools/extract/diff_derived.py [--seed S] [--n-cfg N] [--version master]
                                                 [--jobs 2] [--cov] [--tag NAME]

The trace set is that of checker_models/pattgen/xcheck/replay_diff.py: its classes, its random
configurations and its random plans are imported and its job loop is repeated statement for
statement, so that --seed 20261123 --n-cfg 110 reproduces the 570 runs of
checker_models/pattgen/FIDELITY.md Section 10.2. Any other seed gives fresh traces.

Each run goes through
  R  harness/replay_pattgen/batch.py   (real classes; ground truth)
  D  tools/extract/derived_pattgen.py  (generated model), kernel order "fifo" and "lifo"
  H  checker_models/pattgen/pattgen_checker_model.py (hand port; for reference)
Compared with R: verdict, n_items, n_compared, n_ignored, first-error line stamp, every item.

--cov additionally runs every trace through the coverage-instrumented private copy of the
replay binary (tools/extract/build_cov.py) and writes one coverage file per run under
build/extract_cov/<version>/dat_<tag>/ (merged by tools/extract/cov_report.py).

Output: results/extraction/diff_<version>_<tag>.json and a table on stdout.
"""
import argparse, collections, concurrent.futures as cf, json, pathlib, random, subprocess, sys, tempfile, time, os
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "checker_models/pattgen/xcheck"))
import replay_diff as RD       # noqa: E402  (also puts replay, batch, validate, run_rtl on the path)
import derived_pattgen as DP   # noqa: E402
RP, BATCH, VAL, RTL, T = RD.RP, RD.BATCH, RD.VAL, RD.RTL, RD.T


def make_jobs(version, seed, n_cfg, per_cfg, work):
    """The job loop of replay_diff.main (lines 270-298), unchanged in order of random draws."""
    rng = random.Random(seed)
    cfgs = [dict(c) for _n, c, _r in VAL.CONFIGS] + [RD.rand_cfg(rng) for _ in range(n_cfg)]
    jobs, k = [], 0
    for ci, cfg in enumerate(cfgs):
        base = RTL.run(cfg, en_at=RD.EN_AT, clr_lag=rng.randint(3, 8), dis_lag=rng.randint(9, 14),
                       variant=version, out=work / f"{version}_base.txt")
        g = VAL.geometry(base.cfg)
        picks = [RD.CLASSES[0]]
        for _ in range(per_cfg):
            k += 1
            picks.append(RD.CLASSES[1 + k % (len(RD.CLASSES) - 1)])
        for cname, fn in picks:
            t, opts = fn(base, g, rng)
            plan_kw = dict(RD.rand_plan(rng, t, g))
            plan_kw.update(opts)
            jobs.append((f"{version}_{ci:03d}_{cname}_{len(jobs)}", cname, t, plan_kw, False))
        if ci < len(VAL.CONFIGS):
            for cname, fn in RD.CHK_PREDIV:
                jobs.append((f"{version}_{ci:03d}_chk_prediv", cname, fn(base, g), {}, True))
    return jobs


def cov_run(exe, version, job, datdir):
    name, _cname, t, plan_kw, chkp = job
    text, meta = RP.prepare(t, version, chkp, **plan_kw)
    with tempfile.NamedTemporaryFile("w", suffix=".rtr", delete=False) as f:
        f.write(text)
        tp = f.name
    dat = datdir / f"{name}.dat"
    r = subprocess.run([str(exe), f"+trace={tp}", "+UVM_VERBOSITY=UVM_MEDIUM", "+UVM_NO_RELNOTES",
                        f"+verilator+coverage+file+{dat}"], capture_output=True, text=True, cwd=exe.parent)
    os.unlink(tp)
    return RP.parse_output(r.stdout + r.stderr, meta)["verdict"]


def derived(version, t, plan_kw, chkp, order):
    try:
        r = DP.run(version, t, plan_kw, chkp, order)
    except Exception as e:  # a model failure is a disagreement, not a crash of the test
        return dict(verdict="MODEL_ERROR", error=f"{type(e).__name__}: {e}", n_items=None, n_compared=None,
                    n_ignored=None, first_err=None, items=None, multi_wake=None)
    r["items"] = [(c, n, b[:64]) for c, n, b in r["items"]]
    return r


KEYS = ("verdict", "n_items", "n_compared", "n_ignored", "first_err", "items")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="master")
    ap.add_argument("--seed", type=int, default=20261123)
    ap.add_argument("--n-cfg", type=int, default=110)
    ap.add_argument("--per-cfg", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--cov", action="store_true")
    ap.add_argument("--tag")
    a = ap.parse_args()
    tag = a.tag or f"s{a.seed}"
    work = pathlib.Path(tempfile.mkdtemp(prefix="extract_diff_", dir=ROOT / "build"))
    t0 = time.time()
    jobs = make_jobs(a.version, a.seed, a.n_cfg, a.per_cfg, work)
    specs = [dict(trace=j[2], chk_prediv=j[4], **j[3]) for j in jobs]
    t1 = time.time()
    reps = [RD.digest(r) for r in BATCH.run_many(specs, version=a.version, jobs=a.jobs, items=True)]
    t2 = time.time()
    cov_verdicts = None
    if a.cov:
        exe = ROOT / f"build/extract_cov/{a.version}/replay_tb"
        datdir = ROOT / f"build/extract_cov/{a.version}/dat_{tag}"
        datdir.mkdir(parents=True, exist_ok=True)
        with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
            cov_verdicts = list(ex.map(lambda j: cov_run(exe, a.version, j, datdir), jobs))
    t3 = time.time()
    stats, dis, order_dep, t_model = collections.OrderedDict(), [], [], 0.0
    for i, ((name, cname, t, plan_kw, chkp), rr) in enumerate(zip(jobs, reps)):
        if rr["verdict"] not in ("ACCEPT", "REJECT"):
            dis.append(dict(name=name, cls=cname, harness_error=True))
            continue
        rr = dict(rr, items=[tuple(x) for x in rr["items"]])
        tm = time.time()
        d = derived(a.version, t, plan_kw, chkp, "fifo")
        t_model += time.time() - tm
        d2 = derived(a.version, t, plan_kw, chkp, "lifo")
        hp = RD.run_port(a.version, t, plan_kw)
        key = cname + (" [chk_prediv]" if chkp else "")
        s = stats.setdefault(key, dict(n=0, acc=0, rej=0, derived_verdict=0, derived_full=0, lifo_full=0,
                                       hand_full=0, hand_oob=0, cov_same=0))
        s["n"] += 1
        s["acc" if rr["verdict"] == "ACCEPT" else "rej"] += 1
        full = all(d[x] == rr[x] for x in KEYS)
        s["derived_verdict"] += d["verdict"] == rr["verdict"]
        s["derived_full"] += full
        s["lifo_full"] += all(d2[x] == rr[x] for x in KEYS)
        s["hand_full"] += all(hp[x] == rr[x] for x in KEYS)
        s["hand_oob"] += hp["oob"]
        if cov_verdicts is not None:
            s["cov_same"] += cov_verdicts[i] == rr["verdict"]
        if any(d[x] != d2[x] for x in KEYS):
            order_dep.append(name)
        if not full:
            dis.append(dict(name=name, cls=cname, chk_prediv=chkp, plan=plan_kw,
                            replay={x: rr[x] for x in KEYS}, derived={x: d.get(x) for x in KEYS},
                            error=d.get("error")))
    tot = collections.Counter()
    print(f"== {a.version}, seed {a.seed}, {len(jobs)} runs ==")
    hdr = ("class", "n", "R acc", "R rej", "D verdict", "D full", "D lifo full", "H full", "H oob")
    print("{:34} {:>4} {:>6} {:>6} {:>9} {:>7} {:>11} {:>7} {:>6}".format(*hdr))
    for key, s in stats.items():
        print(f"{key:34} {s['n']:4d} {s['acc']:6d} {s['rej']:6d} {s['derived_verdict']:9d} {s['derived_full']:7d} "
              f"{s['lifo_full']:11d} {s['hand_full']:7d} {s['hand_oob']:6d}")
        for x, v in s.items():
            tot[x] += v
    print(f"{'TOTAL':34} {tot['n']:4d} {tot['acc']:6d} {tot['rej']:6d} {tot['derived_verdict']:9d} {tot['derived_full']:7d} "
          f"{tot['lifo_full']:11d} {tot['hand_full']:7d} {tot['hand_oob']:6d}")
    print(f"order-dependent runs (fifo vs lifo differ): {len(order_dep)}")
    for x in dis[:8]:
        print("  DISAGREE", json.dumps(x)[:600])
    timing = dict(trace_generation_s=round(t1 - t0, 1), replay_s=round(t2 - t1, 1), coverage_s=round(t3 - t2, 1),
                  derived_model_s=round(t_model, 1), runs=len(jobs))
    print("timing", timing)
    out = ROOT / f"results/extraction/diff_{a.version}_{tag}.json"
    out.write_text(json.dumps(dict(version=a.version, seed=a.seed, n_cfg=a.n_cfg, per_cfg=a.per_cfg, runs=len(jobs),
                                   stats=stats, total=dict(tot), order_dependent=order_dep, disagreements=dis,
                                   timing=timing, coverage_runs=cov_verdicts is not None), indent=1) + "\n")
    for f in work.iterdir():
        f.unlink()
    work.rmdir()
    return 0


if __name__ == "__main__":
    sys.exit(main())
