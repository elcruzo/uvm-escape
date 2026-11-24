#!/usr/bin/env python3
"""Differential test of derived PATTGEN models against the real UVM classes on the stimulus
classes of tools/extract/stimulus.py (groups A to F of docs/AUDIT_EXTRACTION.md) and, with
--orig, on the two trace sets of the study (tools/extract/diff_derived.py: make_jobs).

  .venv/bin/python tools/extract/diff_models.py --version master|eg --seed S [--scale K]
        [--orig SEED:NCFG ...] [--models py,py_lifo,py_split,sv] [--jobs 2] --tag T

Models:
  py        executable derived model, corrected binding, kernel order fifo
  py_lifo   the same, kernel order lifo
  py_split  the same with the faulty binding of the first version (one process per action)
  sv        the generated SystemVerilog micro-step model, simulated (tools/extract/svsim.py)
  svp       the generated phase-level model (tools/extract/lower_phase.py), simulated
Ground truth: harness/replay_pattgen/batch.py (cached replay binary).
Compared per run: verdict, n_items, n_compared, n_ignored, first-error line stamp, every item.
A run is "flagged" for a model if the model raises an out-of-scenario or bound flag; flagged
runs are counted separately and their agreement is still reported.
Output: results/extraction/dm_<version>_<tag>.json.
"""
import argparse, collections, json, pathlib, sys, tempfile, time
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import stimulus as ST          # noqa: E402
import diff_derived as DD      # noqa: E402
import derived_pattgen as DP   # noqa: E402
RD, BATCH = ST.RD, ST.RD.BATCH
KEYS = ("verdict", "n_items", "n_compared", "n_ignored", "first_err", "items")


def py_model(version, t, kw, chkp, order="fifo", split=False):
    DP.SPLIT_ACTIONS = split
    try:
        r = DP.run(version, t, kw, chkp, order)
    except Exception as e:
        return dict(verdict="MODEL_ERROR", error=f"{type(e).__name__}: {e}", flags=["error"])
    finally:
        DP.SPLIT_ACTIONS = False
    r["items"] = [(c, n, b[:64]) for c, n, b in r["items"]]
    r["flags"] = r.pop("oos")
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="master")
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--scale", type=int, default=1)
    ap.add_argument("--orig", action="append", default=[], help="SEED:NCFG of diff_derived.make_jobs")
    ap.add_argument("--models", default="py,py_lifo,py_split")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--k", help="micro-steps per phase for the model sv (A,B,C,D,E,F)")
    ap.add_argument("--cap", help="L,R: draw 85 %% of the configurations with len <= L, reps <= R")
    ap.add_argument("--tag", required=True)
    a = ap.parse_args()
    models = a.models.split(",")
    if a.cap:
        ST.CFG_CAP = tuple(int(v) for v in a.cap.split(","))
    work = pathlib.Path(tempfile.mkdtemp(prefix="extract_dm_", dir=ROOT / "build"))
    jobs = [(c, g, t, kw, chkp) for c, g, t, kw, chkp in ST.gen_jobs(a.version, a.seed, work, a.scale)] if a.scale else []
    for o in a.orig:
        seed, ncfg = (int(x) for x in o.split(":"))
        jobs += [(c, f"orig_{seed}", t, kw, chkp) for _n, c, t, kw, chkp in DD.make_jobs(a.version, seed, ncfg, 3, work)]
    t0 = time.time()
    reps = [RD.digest(r) for r in BATCH.run_many([dict(trace=j[2], chk_prediv=j[4], **j[3]) for j in jobs],
                                                 version=a.version, jobs=a.jobs, items=True)]
    t_replay = time.time() - t0
    sv = svp = None
    if "sv" in models:
        import svsim
        sv = svsim.run_many(a.version, jobs, k=[int(v) for v in a.k.split(",")] if a.k else None)
    if "svp" in models:
        import svsim
        svp = svsim.run_many(a.version, jobs, model="phase")
    stats, dis, timing, flagsets = collections.OrderedDict(), [], collections.Counter(), collections.Counter()
    flagcls, clsn, clsu = collections.Counter(), collections.Counter(), collections.Counter()
    for i, ((cname, grp, t, kw, chkp), rr) in enumerate(zip(jobs, reps)):
        s = stats.setdefault(grp, collections.Counter())
        s["n"] += 1
        if rr["verdict"] not in ("ACCEPT", "REJECT"):
            s["harness_error"] += 1
            continue
        rr = dict(rr, items=[tuple(x) for x in rr["items"]])
        s["acc" if rr["verdict"] == "ACCEPT" else "rej"] += 1
        for m in models:
            tm = time.time()
            d = sv[i] if m == "sv" else svp[i] if m == "svp" else py_model(a.version, t, kw, chkp, "lifo" if m == "py_lifo" else "fifo", m == "py_split")
            timing[m] += time.time() - tm
            flagged = bool(d.get("flags"))
            keys = [k for k in KEYS if k in d] if m in ("sv", "svp") else KEYS
            full = all(d.get(k) == rr[k] for k in keys)
            vd = d.get("verdict") == rr["verdict"]
            s[f"{m}_flagged"] += flagged
            if m in ("sv", "svp"):
                clsn[f"{cname}{'+chk_prediv' if chkp else ''}"] += 1
                if not flagged:
                    clsu[f"{cname}{'+chk_prediv' if chkp else ''}"] += 1
                flagsets[",".join(sorted(d.get("flags") or [])) or "none"] += 1
                for fl in d.get("flags") or []:
                    flagcls[f"{fl}:{cname}{'+chk_prediv' if chkp else ''}"] += 1
            s[f"{m}_verdict"] += vd
            s[f"{m}_full"] += full
            s[f"{m}_unflagged_full"] += full and not flagged
            s[f"{m}_unflagged_bad"] += (not full) and not flagged
            if (not vd) and rr["verdict"] == "REJECT":
                s[f"{m}_accepts_rejected"] += 1
            if not full:
                dis.append(dict(i=i, model=m, cls=cname, grp=grp, chk_prediv=chkp, plan=kw, flags=d.get("flags"),
                                replay={k: rr[k] for k in KEYS if k != "items"}, replay_files=rr.get("files"),
                                model_out={k: d.get(k) for k in KEYS if k != "items"}, error=d.get("error"),
                                items_equal=d.get("items") == rr["items"]))
    tot = collections.Counter()
    for s in stats.values():
        tot.update(s)
    print(f"== {a.version} seed {a.seed} scale {a.scale} orig {a.orig}: {len(jobs)} runs; replay {t_replay:.0f} s ==")
    cols = ["n", "acc", "rej"] + [f"{m}_{x}" for m in models for x in ("verdict", "full", "flagged", "unflagged_bad", "accepts_rejected")]
    print("{:14}".format("group") + " ".join(f"{c[-22:]:>22}" for c in cols))
    for g, s in list(stats.items()) + [("TOTAL", tot)]:
        print(f"{g:14}" + " ".join(f"{s[c]:22d}" for c in cols))
    if flagsets:
        print("flags of the SystemVerilog model:", dict(flagsets))
    for d in dis[:6]:
        print("  DISAGREE", json.dumps(d)[:500])
    out = ROOT / f"results/extraction/dm_{a.version}_{a.tag}.json"
    out.write_text(json.dumps(dict(version=a.version, seed=a.seed, scale=a.scale, orig=a.orig, runs=len(jobs), models=models,
                                   stats={g: dict(s) for g, s in stats.items()}, total=dict(tot), disagreements=dis[:400],
                                   n_disagreements=len(dis), replay_seconds=round(t_replay, 1), sv_flag_sets=dict(flagsets), sv_flag_classes=dict(flagcls), class_runs=dict(clsn), class_unflagged=dict(clsu),
                                   model_seconds={m: round(v, 1) for m, v in timing.items()}), indent=1) + "\n")
    for f in work.iterdir():
        f.unlink()
    work.rmdir()


if __name__ == "__main__":
    main()
