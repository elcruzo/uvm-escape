#!/usr/bin/env python3
"""Cross-check csrng_checker_model.py (Python port) against csrng_checker_{master,eg}.sv.

  python3 checker_models/csrng/xcheck/xcheck.py [--n N] [--seed S] [--sim verilator|iverilog] [--keep]

Every trace runs through six SV instances (xcheck_tb.sv: both versions, three bound settings) and
through the Python port with the matching version and bounds in `defer` mode (the timing of the
SV ports, FIDELITY.md Section 2.4).  Compared on EVERY line of every trace, per instance:
  chk_err, item_valid, n_compared, n_words, n_ignored, n_items, chk_blocked, gen_open, cfg_oob,
  scn_oob, bound_oob, hist_oob, err_kind, err_line, exp_sts, sb_inst, sb_compl, hist_eq, tag_oob,
  order_dep, pending_eot.
After the first line on which the Python port raises bound_oob only cfg_oob, bound_oob and
scn_oob are compared (nothing else is claimed once a bound is exceeded).

Second check, Python only, on every trace: the `defer` run (canonical order inside a line and
one-line seed deferral, as the SV ports) and the exact-order run (the order of the real bench
under Verilator, used by replay_diff.py) end
  - without a fatal report: with every output equal;
  - with a fatal report: with equal verdict, line of the report and flags.  The counters, the
    kind of the report and the debug state at a fatal report depend on the order of the
    processes inside that line (FIDELITY.md Section 2.3); runs in which they differ are
    counted in the column order_dep.

Third check: on every Generate the bit mode (hist_eq) and the term mode agree unless hist_oob is
raised (FIDELITY.md Section 5.4).

Stimulus (scenarios.py): ideal in-grammar, ideal out-of-grammar, mutants of both, random columns,
and the directed traces; N of each generated class per version (the SV instances of both
versions run every trace).

LIMIT OF THIS CHECK: both ports were written by one author from one reading of the UVM sources.
Agreement shows that the SV state machine equals the Python queues; it cannot detect a misreading
that the two ports share.  The evidence against a shared misreading is replay_diff.py.
"""
from __future__ import annotations

import argparse
import collections
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import csrng_checker_model as PM  # noqa: E402
import scenarios as S             # noqa: E402

# instance k -> (version, nc, gl, ns, debug)
INST = [("master", 6, 4, 3, 1), ("eg", 6, 4, 3, 1), ("master", 3, 2, 1, 1), ("eg", 3, 2, 1, 1),
        ("master", 9, 7, 4, 0), ("eg", 9, 7, 4, 0)]
FIELDS = ("chk_err", "item_valid", "n_compared", "n_words", "n_ignored", "n_items", "chk_blocked", "gen_open",
          "cfg_oob", "scn_oob", "bound_oob", "hist_oob", "err_kind", "err_line", "exp_sts", "sb_inst", "sb_compl",
          "hist_eq", "tag_oob", "order_dep", "pending_eot")
AFTER_BOUND = ("cfg_oob", "scn_oob", "bound_oob")
FINAL_ERR = ("chk_err", "err_line", "scn_oob", "bound_oob", "hist_oob", "order_dep", "pending_eot")
FINAL = ("chk_err", "n_compared", "n_words", "n_ignored", "n_items", "chk_blocked", "gen_open", "cfg_oob", "scn_oob",
         "bound_oob", "hist_oob", "err_kind", "err_line", "exp_sts", "sb_inst", "sb_compl", "hist_eq", "tag_oob",
         "order_dep", "pending_eot")


def vec(r):
    x = 0
    for name, w in (("rv", 1), ("rr", 1), ("bus", 32), ("ack", 1), ("sts", 3), ("gv", 1), ("gr", 1), ("gf", 1),
                    ("tag", 3), ("er", 1), ("ea", 1), ("ef", 1), ("arb", 2), ("eot", 1)):
        x = (x << w) | (r[name] & ((1 << w) - 1))
    return x


def build(sim, work):
    src = [str(HERE.parent / "csrng_checker_master.sv"), str(HERE.parent / "csrng_checker_eg.sv"),
           str(HERE / "xcheck_tb.sv")]
    if sim == "iverilog":
        exe = work / "xcheck.vvp"
        # Icarus prints one "sorry: constant selects in always_* processes" note per indexed
        # assignment (sensitivity-list granularity; no effect on the result): kept in build.log.
        with open(work / "build.log", "w") as log:
            subprocess.run(["iverilog", "-g2012", "-o", str(exe)] + src, check=True, stderr=log)
        return ["vvp", "-n", str(exe)]
    subprocess.run(["verilator", "--binary", "--timing", "-Wno-fatal", "-Wno-WIDTH", "-Wno-UNUSED", "--top-module",
                    "xcheck_tb", "-j", "2", "--Mdir", str(work / "obj"), "-o", "xcheck"] + src, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return [str(work / "obj" / "xcheck")]


def gen_traces(n, seed):
    out = []
    for version in ("master", "eg"):
        rng = random.Random(f"xcheck-{version}-{seed}")
        for name, cfg, rows, _d in S.directed(version):
            out.append(("directed", cfg, rows))
        for k in range(n):
            out.append(("ideal",) + S.ideal(rng, version, max_cmds=rng.choice([3, 5, 6]), max_glen=rng.choice([2, 4, 4, 7])))
            out.append(("ideal_oog",) + S.ideal(rng, version, oog=True, max_cmds=rng.choice([3, 5, 7]),
                                                max_glen=rng.choice([2, 4, 4, 7])))
            out.append(("mutant",) + S.mutate(rng, *S.ideal(rng, version, max_glen=rng.choice([2, 4, 4])))) 
            out.append(("mutant_oog",) + S.mutate(rng, *S.ideal(rng, version, oog=True, max_glen=rng.choice([2, 4]))))
            out.append(("random",) + S.rand_rows(rng, version))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2100, help="traces per generated class and version")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--sim", default="verilator", choices=["verilator", "iverilog"])
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    work = pathlib.Path(tempfile.mkdtemp(prefix="csrng_xcheck_"))
    traces = [t for t in gen_traces(a.n, a.seed) if t[2]]

    stim = work / "stim.txt"
    with open(stim, "w") as f:
        for tid, (_cls, cfg, rows) in enumerate(traces):
            f.write(f"T {tid} {len(rows)} {cfg['fips_force_en']} {cfg['fips_force']} {cfg['reseed_interval']:x}\n")
            for r in rows:
                f.write(f"{vec(r):013x}\n")
    cmd = build(a.sim, work)
    out = work / "out.txt"
    subprocess.run(cmd + [f"+stim={stim}", f"+out={out}"], check=True, stdout=subprocess.DEVNULL)

    sv = collections.defaultdict(list)
    with open(out) as f:
        for line in f:
            t = line.split()
            rec = [int(t[2])] + [int(x, 2) if j in (0, 1, 6, 7, 8, 10, 11, 15, 16, 17, 18, 19, 20) else int(x)
                                 for j, x in enumerate(t[3:])]
            sv[(int(t[0]), int(t[1]))].append(rec)

    stats = collections.defaultdict(collections.Counter)
    bad, bad_final, bad_eq = [], [], 0
    for tid, (cls, cfg, rows) in enumerate(traces):
        tr = S.to_trace(cfg, rows)
        exact = {}
        for k, (ver, nc, gl, ns, dbg) in enumerate(INST):
            _rej, _items, log = PM.check(tr, ver, nc=nc, gl=gl, ns=ns, defer=True, steps=True)
            steps = log["steps"]
            # expand the SV change records to one record per line
            recs = sv.get((tid, k), [])
            svl, j = [], 0
            for i in range(len(rows)):
                while j + 1 < len(recs) and recs[j + 1][0] <= i:
                    j += 1
                svl.append(recs[j] if recs and recs[j][0] <= i else None)
            s = stats[(cls, k)]
            s["runs"] += 1
            s["reject" if log["chk_err"] else "accept"] += 1
            s["items"] += log["n_items"]; s["compares"] += log["n_compared"]
            s["cfg_oob"] += log["cfg_oob"]; s["hist_oob"] += log["hist_oob"]; s["bound_oob"] += log["bound_oob"]
            s["scn"] += int(log["scn_oob"] != 0)
            s["tag_oob"] += log["tag_oob"]; s["order_dep_flag"] += log["order_dep"]; s["pending"] += log["pending_eot"]
            ok, bound_seen = True, False
            for i, st in enumerate(steps):
                bound_seen = bound_seen or bool(st["bound_oob"])
                keys = AFTER_BOUND if bound_seen else FIELDS
                x = svl[i]
                if x is None:
                    ok = False
                    break
                got = dict(zip(FIELDS, x[1:]))
                exp = dict(st)
                if not dbg:
                    exp["err_line"] = 0
                # the SV change record of an earlier line carries item_valid of that line
                if x[0] != i:
                    got["item_valid"] = exp["item_valid"] if not exp["item_valid"] else -1
                d = [f for f in keys if got[f] != exp[f]]
                if d:
                    ok = False
                    bad.append((tid, k, cls, i, d, {f: got[f] for f in d}, {f: exp[f] for f in d}))
                    break
            s["agree"] += int(ok)
            s["lines"] += len(steps)
            # ---- Python only: deferred order against exact order, at eot
            key = (ver, nc, gl, ns)
            if key not in exact:
                exact[key] = PM.check(tr, ver, nc=nc, gl=gl, ns=ns)[2]
            e = exact[key]
            if not log["bound_oob"] and not e["bound_oob"]:
                # After a fatal report the counters, the kind of the report and the debug state
                # depend on the order of the processes inside the line of the report (canonical
                # order of the SV ports against the Verilator order); the verdict, the line of
                # the report and the flags do not.
                keys = FINAL_ERR if (e["chk_err"] or log["chk_err"]) else FINAL
                d = [f for f in keys if e[f] != log[f]]
                s["final_same" if not d else "final_differ"] += 1
                if d:
                    bad_final.append((tid, k, cls, d, {f: e[f] for f in d}, {f: log[f] for f in d}))
                if e["chk_err"] and [f for f in FINAL if e[f] != log[f]]:
                    s["order_dep"] += 1
            bad_eq += e["eq_disagree_unflagged"]
            s["eq_disagree_flagged"] += e["eq_disagree"] - e["eq_disagree_unflagged"]

    print(f"simulator: {a.sim}   seed: {a.seed}   traces: {len(traces)}   instances per trace: {len(INST)}")
    print("instances: " + "; ".join(f"{k}={v} NC{nc} GL{gl} NS{ns}{'' if d else ' DEBUG0'}"
                                    for k, (v, nc, gl, ns, d) in enumerate(INST)))
    hdr = ("runs", "agree", "lines", "accept", "reject", "items", "compares", "cfg_oob", "bound_oob", "hist_oob",
           "scn", "tag_oob", "order_dep_flag", "pending", "final_same", "final_differ", "order_dep")
    print(f"{'class':11} {'k':>2} " + " ".join(f"{h:>{max(9, len(h) + 1)}}" for h in hdr))
    tot = collections.Counter()
    per_version = collections.Counter()
    for (cls, k), s in sorted(stats.items()):
        print(f"{cls:11} {k:2d} " + " ".join(f"{s[h]:{max(9, len(h) + 1)}d}" for h in hdr))
        tot.update(s)
        per_version[INST[k][0]] += s["runs"]
        per_version[INST[k][0] + "_agree"] += s["agree"]
    print(f"TOTAL agree {tot['agree']} / {tot['runs']} runs, {tot['lines']} lines compared; "
          f"traces per version (every SV instance of that version): master {per_version['master'] // 3} "
          f"(agree {per_version['master_agree']} / {per_version['master']} runs), eg {per_version['eg'] // 3} "
          f"(agree {per_version['eg_agree']} / {per_version['eg']} runs)")
    print(f"SV order against exact order at eot (Python, runs without bound_oob): agree {tot['final_same']}, "
          f"differ {tot['final_differ']}; of the agreeing runs, {tot['order_dep']} end in a fatal report whose "
          f"counters, kind or debug state depend on the order inside the line")
    print(f"Generates on which bit mode and term mode differ without hist_oob: {bad_eq} "
          f"(with hist_oob: {tot['eq_disagree_flagged']})")
    for tid, k, cls, i, d, got, exp in bad[:8]:
        print(f"MISMATCH trace {tid} ({cls}) instance {k} {INST[k]} line {i}: sv {got} py {exp}")
    for tid, k, cls, d, e, l in bad_final[:8]:
        print(f"FINAL MISMATCH trace {tid} ({cls}) instance {k}: exact {e} deferred {l}")
    failed = bool(bad or bad_final or bad_eq)
    if failed or a.keep:
        import csrng_trace as CT
        for tid in sorted({b[0] for b in bad[:8]} | {b[0] for b in bad_final[:8]}):
            CT.write(work / f"bad_{tid}.txt", S.to_trace(traces[tid][1], traces[tid][2]))
        print(f"work directory kept: {work}")
    else:
        shutil.rmtree(work)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
