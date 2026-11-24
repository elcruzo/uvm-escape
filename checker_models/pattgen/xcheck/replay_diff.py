#!/usr/bin/env python3
"""Differential test of the Python checker port against the REAL UVM classes.

  .venv/bin/python checker_models/pattgen/xcheck/replay_diff.py [--n-cfg N] [--seed S]
                                                  [--versions master eg] [--jobs 2] [--keep]

For each version:
  1. Real RTL traces are produced with rtl_harness/pattgen/run_rtl.py for the 26 configurations
     of harness/replay_pattgen/validate.py and for N random configurations (prediv 0..5,
     len 0..63, reps 0..3, random data, both polarities, 8 % non-zero inactive levels,
     clr_lag 3..8, dis_lag 9..14).
  2. Each RTL trace is used unchanged and with perturbations: every class of
     harness/replay_pattgen/validate.py PERTURBATIONS and the classes defined below.
  3. Each trace runs through harness/replay_pattgen/replay.py (original pattgen_monitor and
     pattgen_scoreboard under Verilator) and through pattgen_checker_model.py, with the SAME
     checker-side events on the SAME lines: the replay plan (replay.plan, a list of
     (line, action)) is converted to the port's inputs:
        agent        -> cfg_upd (line -1: cfg_pre)
        ctrl         -> dis_tl  (a CTRL write with enable_ch0 = 0; scoreboard :158-164)
        en           -> en_tl
        rd1 + cd1    -> done_seen (always planned on one line here)
        rd0          -> rd0_seen
        dis          -> dis_tl
        cd0          -> done_clr
        ie, size, prediv, data0, data1, clr -> none (static configuration, FIDELITY.md A2;
                        intr_exp is never compared).  The plans used here keep these writes
                        before the enable write, as A2 requires.
        end of test  -> eot on the last driven line;  err_inj = 0 (the replay has no such action)
     About 70 % of the runs use a non-default plan (done_lag 2..6, the configuration block
     shifted by cfg_at -1..4, the agent-cfg update moved to any of lines 0..E+12, a CTRL
     configuration write after the enable, en_lead 1, a poll returning 0, no disable).
  4. Compared: verdict, number of monitor items, n_compared, n_ignored, the line of the first
     checker report (first-error cycle), and each item (line, length, bits).
     Line stamps: replay_tb.sv advances its line counter 1 ns after the clock edge, so an item or
     report caused by a pin edge of line i is printed with cycle = i-1, and one caused by a
     sequence-side action of line i with cycle = i.  The port's line numbers are converted to
     that stamp before the comparison (pattgen_checker_model.py, `stamp`, `first_err_stamp`).

A run in which the port raises scn_oob or cfg_oob is outside the modelled scenario
(FIDELITY.md Section 6); it is counted separately and its agreement is still reported.
The class 'pcl_stretch+chk_prediv' sets cfg.chk_prediv, which no sequence does and which the
ports do not model (FIDELITY.md Section 3.1); it is run and reported separately.

Exit code 0 iff every in-scenario run agrees.
"""
import argparse
import collections
import json
import pathlib
import random
import shutil
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(ROOT / "harness/replay_pattgen"))
sys.path.insert(0, str(ROOT / "rtl_harness/pattgen"))
import pattgen_checker_model as PM  # noqa: E402
import replay as RP                 # noqa: E402
import batch as BATCH               # noqa: E402
import validate as VAL              # noqa: E402
import run_rtl as RTL               # noqa: E402
import ptrace as T                  # noqa: E402

EN_AT = VAL.EN_AT


# ---- additional perturbation classes (g = (E, P, N, D) of validate.geometry) ----------------
def p_last_bit_removed(tr, g, rng):
    E, P, N, D = g; t = tr.copy(); s = E + 1 + (N - 1) * P
    del t.cycles[s:s + P]
    return t, {}


def p_pulse_before_enable(tr, g, rng):
    E, P, N, D = g; t = tr.copy(); i = rng.randint(1, E - 3)
    t.cycles[i] = VAL.setcol(VAL.setcol(t.cycles[i], T.PCL, 1 - t.cycles[i][T.PCL]), T.PDA, rng.randint(0, 1))
    return t, {}


def p_edge_line0(tr, g, rng):
    E, P, N, D = g; t = tr.copy()
    for i in range(0, rng.choice([1, 1, 2, 5])):
        t.cycles[i] = VAL.setcol(VAL.setcol(t.cycles[i], T.PCL, 1), T.PDA, rng.randint(0, 1))
    return t, {}


def p_done_never(tr, g, rng):
    t = tr.copy()
    t.cycles = [VAL.setcol(c, T.INTR, 0) for c in t.cycles]
    return t, {}


def p_rand_pda(tr, g, rng):
    t = tr.copy()
    for _ in range(rng.randint(1, 4)):
        i = rng.randrange(len(t.cycles))
        t.cycles[i] = VAL.setcol(t.cycles[i], T.PDA, 1 - t.cycles[i][T.PDA])
    return t, {}


def p_rand_pcl(tr, g, rng):
    t = tr.copy()
    for _ in range(rng.randint(1, 3)):
        i = rng.randrange(len(t.cycles))
        t.cycles[i] = VAL.setcol(t.cycles[i], T.PCL, 1 - t.cycles[i][T.PCL])
    return t, {}


def p_en_drop_early(tr, g, rng):
    E, P, N, D = g; t = tr.copy(); f = rng.randint(E + 1, max(E + 1, D - 1))
    for i in range(f, len(t.cycles)):
        t.cycles[i] = VAL.setcol(t.cycles[i], T.EN, 0)
    return t, {}


def _six(t, done_lines):
    n = len(t.cycles)
    t.cycles = [tuple(c[:4]) + (int(i in done_lines), int(i == n - 1)) for i, c in enumerate(t.cycles)]
    return t


def p_early_done(tr, g, rng):
    """INTR_STATE read with done = 1 while the pattern is still running."""
    E, P, N, D = g; t = tr.copy()
    return _six(t, {rng.randint(E + 1, D)}), {}


def p_stale_stop(tr, g, rng):
    """done = 1 read before the enable write (stop stale), again after the pattern; in half of
    the runs a read returning 0 in between clears stop (scoreboard :205)."""
    E, P, N, D = g; t = tr.copy()
    a = rng.randint(1, E - 6)
    opts = {"poll_at": [rng.randint(a + 1, E - 1)]} if rng.random() < 0.5 else {}
    if rng.random() < 0.4:
        k = E + 1 + (N // 2) * P
        for i in range(k, k + P):
            t.cycles[i] = VAL.setcol(t.cycles[i], T.PDA, 1 - t.cycles[i][T.PDA])
    return _six(t, {a, D + rng.randint(2, 5)}), opts


def p_cd0_early(tr, g, rng):
    """Early done read followed by an early disable: channel_done = 0 before the last bit."""
    E, P, N, D = g; t = tr.copy()
    a = rng.randint(E + 1, max(E + 1, D - 3))
    f = a + rng.randint(1, 3)
    for i in range(f, len(t.cycles)):
        t.cycles[i] = VAL.setcol(t.cycles[i], T.EN, 0)
    return _six(t, {a}), {}


def _wrap(fn):
    return lambda tr, g, rng: (fn(tr, g), {})


CLASSES = [("rtl", lambda tr, g, rng: (tr.copy(), {}))]
CLASSES += [(n, _wrap(fn)) for n, fn, opts in VAL.PERTURBATIONS if not opts]
CLASSES += [("last_bit_removed", p_last_bit_removed), ("pulse_before_enable", p_pulse_before_enable),
            ("edge_line0", p_edge_line0), ("done_never", p_done_never), ("rand_pda", p_rand_pda),
            ("rand_pcl", p_rand_pcl), ("en_drop_early", p_en_drop_early), ("early_done", p_early_done),
            ("stale_stop", p_stale_stop), ("cd0_early", p_cd0_early)]
CHK_PREDIV = [(n, fn) for n, fn, opts in VAL.PERTURBATIONS if opts.get("chk_prediv")]


def rand_cfg(rng):
    c = dict(prediv=rng.randint(0, 5), len=rng.choice([rng.randint(0, 10), rng.randint(0, 63)]),
             reps=rng.randint(0, 3), data=rng.getrandbits(64), polarity=rng.randint(0, 1))
    if rng.random() < 0.08:
        c["inact_pcl"], c["inact_pda"] = rng.randint(0, 1), rng.randint(0, 1)
    return c


def rand_plan(rng, tr, g):
    """Plan options for replay.plan.  30 %: the default plan."""
    if rng.random() < 0.3:
        return {}
    E = g[0]
    o = {}
    at = {}
    six = len(tr.cycles[0]) == 6
    if not six and rng.random() < 0.6:
        o["done_lag"] = rng.randint(2, 6)
    if rng.random() < 0.35:
        o["cfg_at"] = rng.randint(-1, 4)
    if rng.random() < 0.3:
        o["agent_cfg_lag"] = rng.randint(0, 3)
    if rng.random() < 0.25:
        at["agent"] = rng.randint(0, E + 12)        # late update_pattgen_agent_cfg
    if rng.random() < 0.06:
        at["ctrl"] = rng.randint(E + 1, E + 12)     # CTRL (enable 0) write after the enable
    if rng.random() < 0.2:
        o["en_lead"] = 1
    if rng.random() < 0.3:
        o["poll_at"] = [rng.randint(0, len(tr.cycles) - 1)]
    if rng.random() < 0.08:
        o["disable"] = False
    if at:
        o["at"] = at
    return o


def port_inputs(tr, version, plan_kw):
    """Convert the replay plan to the port's rows.  Returns (rows, cfg_pre)."""
    actions, n, _sched = RP.plan(tr, version, **plan_kw)
    rows = []
    for i in range(n):
        c = tr.cycles[i]
        rows.append(dict(enable=c[0], intr_done=c[1], pcl=c[2], pda=c[3], done_seen=0,
                         eot=int(i == n - 1), en_tl=0, dis_tl=0, cfg_upd=0, done_clr=0,
                         err_inj=0, rd0_seen=0))
    pre = False
    rd1 = sorted(l for l, k in actions if k == "rd1")
    cd1 = sorted(l for l, k in actions if k == "cd1")
    assert rd1 == cd1, "rd1 and cd1 must be planned on the same lines"
    key = dict(agent="cfg_upd", ctrl="dis_tl", en="en_tl", rd1="done_seen", rd0="rd0_seen",
               dis="dis_tl", cd0="done_clr")
    for l, k in actions:
        if k not in key:
            continue
        if l < 0:
            if k == "agent":
                pre = True
            else:
                assert k == "ctrl", f"action {k} before line 0 has no port input"
        else:
            rows[l][key[k]] = 1
    return rows, pre


def run_port(version, tr, plan_kw):
    rows, pre = port_inputs(tr, version, plan_kw)
    chk = PM.PattgenChecker(version, tr.cfg, cfg_pre=pre)
    for r in rows:
        chk.step(r)
    items = [(it["stamp"], it["len"], "".join(str((it["bits"] >> k) & 1) for k in range(min(it["len"], 64))))
             for it in chk.items]
    return dict(verdict="REJECT" if chk.chk_err else "ACCEPT", n_items=len(chk.items),
                n_compared=chk.n_compared, n_ignored=chk.n_ignored, first_err=chk.first_err_stamp,
                items=items, oob=bool(chk.scn_oob or chk.cfg_oob), log=chk.log)


def digest(r):
    if r["verdict"] not in ("ACCEPT", "REJECT"):
        return dict(verdict=r["verdict"], raw=r)
    rep = [l for l in r["reports"] if l.startswith("CHECKER_REPORT")]
    cyc = [int(l.split("cycle=")[1].split()[0]) for l in rep]
    files = sorted({l.split("file=")[1].split()[0].split("/")[-1] for l in rep})
    items = [(it["cycle"], it["n_bits"], it["bits"][:64]) for it in r["items"]]
    return dict(verdict=r["verdict"], n_items=r["n_items"], n_compared=r["n_compared"],
                n_ignored=r["n_ignored"], first_err=min(cyc) if cyc else None, items=items,
                files=files, order_ok=r.get("sequence_order_ok"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-cfg", type=int, default=110, help="random configurations per version")
    ap.add_argument("--seed", type=int, default=20261123)
    ap.add_argument("--versions", nargs="+", default=["master", "eg"])
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--per-cfg", type=int, default=3, help="perturbed copies per RTL trace")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--json", help="write raw results to this file")
    a = ap.parse_args()
    work = pathlib.Path(tempfile.mkdtemp(prefix="pattgen_replay_diff_"))
    raw = {}
    fail = 0
    for version in a.versions:
        rng = random.Random(a.seed)
        exe = ROOT / f"build/pattgen_replay_{version}/replay_tb"
        if not exe.exists():
            sys.exit(f"{exe} is missing: build it first with harness/replay_pattgen/replay.py "
                     "(this script does not start a build, to avoid colliding with another one)")
        cfgs = [dict(c) for _n, c, _r in VAL.CONFIGS] + [rand_cfg(rng) for _ in range(a.n_cfg)]
        jobs = []      # (name, class, path, trace, plan_kw, chk_prediv)
        k = 0
        for ci, cfg in enumerate(cfgs):
            base = RTL.run(cfg, en_at=EN_AT, clr_lag=rng.randint(3, 8), dis_lag=rng.randint(9, 14),
                           variant=version, out=work / f"{version}_base.txt")
            g = VAL.geometry(base.cfg)
            picks = [CLASSES[0]]
            for _ in range(a.per_cfg):
                k += 1
                picks.append(CLASSES[1 + k % (len(CLASSES) - 1)])
            for cname, fn in picks:
                t, opts = fn(base, g, rng)
                plan_kw = dict(rand_plan(rng, t, g))
                plan_kw.update(opts)
                p = work / f"{version}_{ci:03d}_{cname}_{len(jobs)}.txt"
                T.write(p, t)
                jobs.append((p.stem, cname, p, t, plan_kw, False))
            if ci < len(VAL.CONFIGS):
                for cname, fn in CHK_PREDIV:
                    t = fn(base, g)
                    p = work / f"{version}_{ci:03d}_chk_prediv.txt"
                    T.write(p, t)
                    jobs.append((p.stem, cname, p, t, {}, True))
        specs = [dict(trace=j[3], chk_prediv=j[5], **j[4]) for j in jobs]
        reps = [digest(r) for r in BATCH.run_many(specs, version=version, jobs=a.jobs, items=True)]
        stats = collections.OrderedDict()
        dis = []
        for (name, cname, p, t, plan_kw, chkp), rr in zip(jobs, reps):
            pr = run_port(version, t, plan_kw)
            if rr["verdict"] not in ("ACCEPT", "REJECT"):
                print("HARNESS_ERROR", name, rr)
                fail += 1
                continue
            key = cname + (" [oob]" if pr["oob"] else "")
            s = stats.setdefault(key, dict(n=0, verdict=0, full=0, acc=0, rej=0))
            s["n"] += 1
            s["acc" if rr["verdict"] == "ACCEPT" else "rej"] += 1
            v_ok = pr["verdict"] == rr["verdict"]
            full = v_ok and all(pr[x] == rr[x] for x in ("n_items", "n_compared", "n_ignored", "first_err", "items"))
            s["verdict"] += v_ok
            s["full"] += full
            if not full:
                dis.append(dict(name=name, cls=cname, oob=pr["oob"], chk_prediv=chkp, plan=plan_kw,
                                replay={x: rr[x] for x in ("verdict", "n_items", "n_compared", "n_ignored", "first_err", "files", "order_ok")},
                                port={x: pr[x] for x in ("verdict", "n_items", "n_compared", "n_ignored", "first_err")}))
                if not pr["oob"] and not chkp:
                    fail += 1
                    if a.keep:
                        shutil.copy(p, work / ("DISAGREE_" + p.name))
        raw[version] = dict(stats=stats, disagreements=dis)
        tot = [0, 0, 0, 0, 0]
        print(f"\n== version {version}: {len(jobs)} runs ==")
        print(f"{'class':32} {'n':>5} {'replay ACCEPT':>13} {'REJECT':>7} {'verdict agree':>13} {'full agree':>10}")
        for key, s in stats.items():
            print(f"{key:32} {s['n']:5d} {s['acc']:13d} {s['rej']:7d} {s['verdict']:13d} {s['full']:10d}")
            if "[oob]" not in key and "chk_prediv" not in key:
                for j, x in enumerate(("n", "acc", "rej", "verdict", "full")):
                    tot[j] += s[x]
        print(f"{'IN-SCENARIO TOTAL':32} {tot[0]:5d} {tot[1]:13d} {tot[2]:7d} {tot[3]:13d} {tot[4]:10d}")
        for d in dis[:12]:
            print("  DISAGREE", json.dumps(d))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(raw, indent=1))
    if a.keep or fail:
        print(f"work directory kept: {work}")
    else:
        shutil.rmtree(work)
    print(f"\nin-scenario disagreements (and harness errors): {fail}")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
