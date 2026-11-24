#!/usr/bin/env python3
"""Cross-check pattgen_checker_model.py (Python port) against pattgen_checker_{master,eg}.sv.

  python3 checker_models/pattgen/xcheck/xcheck.py [--n N] [--seed S] [--sim iverilog|verilator]

Every trace is run through ten SV instances (see xcheck_tb.sv) and through the Python port with
the matching options.  Compared per (trace, instance): every event line, i.e. for each step with
an item, a compare, or a change of chk_err / cfg_oob / scn_oob, and for the final step:
  chk_err, item_valid, item_len, item_bits, item_match, cmp_valid, cmp_match, n_compared,
  n_ignored, n_mon_dropped, cfg_oob, scn_oob, exp_len, exp_pat.
Hence the final verdict, the first-error step, the item stream and the compare stream are all
compared.  After cfg_oob (queue bound of the SV port exceeded) the remaining lines of that
(trace, instance) are not compared.

Stimulus classes:
  ideal   : waveform generated from the scoreboard's own expectation (S:275-279) with a
            regression-like event order; the Python port must ACCEPT with one compare
  mutant  : an ideal trace with 1..3 random mutations (pin flips, stretched or deleted lines,
            moved/removed/duplicated events, early disable with error injection, cfg changes)
  random  : every column random
  derived : ideal/mutant pins written as 4- and 6-column canonical traces to a file, read back,
            and expanded with expand() (replay plan; exercises the reader and the pre-line-0
            position of cfg_upd)

LIMIT OF THIS CHECK: both ports were written by one author from one reading of the UVM sources.
Agreement shows that the streamed SV abstraction equals the literal Python queues; it cannot
detect a misreading that the two ports share.
"""
import argparse
import pathlib
import random
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import pattgen_checker_model as PM  # noqa: E402

COLS = ["pcl", "pda", "done_seen", "eot", "en_tl", "dis_tl", "cfg_upd", "done_clr", "err_inj", "rd0_seen"]
# instance k -> (version, pda_prev, seq_first, en_scb, debug)
INST = [("master", k & 1, (k >> 1) & 1, 1, 1) for k in range(4)] + \
       [("eg", k & 1, (k >> 1) & 1, 1, 1) for k in range(4)] + \
       [("master", 0, 0, 0, 1), ("eg", 0, 0, 1, 0)]


def blank(**kw):
    r = dict(enable=0, intr_done=0, pcl=0, pda=0, done_seen=0, eot=0, en_tl=0, dis_tl=0,
             cfg_upd=0, done_clr=0, err_inj=0, rd0_seen=0)
    r.update(kw)
    return r


def rand_cfg(rng, small=False):
    if small or rng.random() < 0.75:
        ln, reps = rng.randint(0, 5), rng.randint(0, 3)
    else:
        ln, reps = rng.choice([0, 7, 15, 31, 62, 63, rng.randint(0, 63)]), rng.choice([0, 1, 9, rng.randint(0, 20)])
    data = rng.choice([rng.getrandbits(64), rng.getrandbits(64), 0, (1 << 64) - 1, 0x5555555555555555])
    return dict(prediv=0, len=ln, reps=reps, data=data, polarity=rng.randint(0, 1),
                inact_pcl=0, inact_pda=0)


def ideal(rng, cfg=None):
    """Regression-like single pattern, generated from the expectation S:275-279."""
    cfg = cfg or rand_cfg(rng)
    h = rng.randint(1, 3)
    pol = cfg["polarity"]
    rows = [blank() for _ in range(rng.randint(2, 5))]
    rows[rng.randrange(1, len(rows))]["cfg_upd"] = 1
    rows += [blank() for _ in range(rng.randint(1, 3))]
    rows[-1]["en_tl"] = 1
    rows += [blank() for _ in range(rng.randint(0, 2))]
    exp = [(cfg["data"] >> l) & 1 for _ in range(cfg["reps"] + 1) for l in range(cfg["len"] + 1)]
    for b in exp:
        # first half period: pcl at its pre-sampling level; second: after the sampling edge
        rows += [blank(enable=1, pcl=pol, pda=b) for _ in range(h)]
        rows += [blank(enable=1, pcl=1 - pol, pda=b) for _ in range(h)]
    lag_i = rng.randint(0, 2)
    lag_d = lag_i + rng.randint(0, 3)
    fall = lag_d + rng.randint(1, 4)
    tail = fall + rng.randint(1, 4)
    for t in range(tail):
        r = blank(enable=1 if t < fall else 0, intr_done=1 if t >= lag_i else 0)
        if t == lag_d:
            r["done_seen"] = 1
        if t == fall:
            r["dis_tl"] = 1
            r["done_clr"] = 1
        rows.append(r)
    rows[-1]["eot"] = 1
    return cfg, rows


def mutate(rng, cfg, rows):
    cfg = dict(cfg)
    rows = [dict(r) for r in rows]
    n = len(rows)
    for _ in range(rng.randint(1, 3)):
        m = rng.randrange(18)
        i = rng.randrange(len(rows))
        if m == 0:
            for _ in range(rng.randint(1, 3)):
                rows[rng.randrange(len(rows))]["pda"] ^= 1
        elif m == 1:
            for _ in range(rng.randint(1, 2)):
                rows[rng.randrange(len(rows))]["pcl"] ^= 1
        elif m == 2:
            j = min(len(rows), i + rng.randint(1, 6))
            if len(rows) - (j - i) > 2:
                del rows[i:j]
        elif m == 3:
            rows[i:i] = [dict(rows[i]) for _ in range(rng.randint(1, 4))]
        elif m == 4:    # move done_seen
            for r in rows:
                r["done_seen"] = 0
            rows[i]["done_seen"] = 1
        elif m == 5:    # remove done_seen
            for r in rows:
                r["done_seen"] = 0
        elif m == 6:    # extra done_seen
            rows[i]["done_seen"] = 1
        elif m == 7:    # move / remove cfg_upd
            for r in rows:
                r["cfg_upd"] = 0
            if rng.random() < 0.8:
                rows[i]["cfg_upd"] = 1
        elif m == 8:    # move / remove en_tl
            for r in rows:
                r["en_tl"] = 0
            if rng.random() < 0.7:
                rows[i]["en_tl"] = 1
        elif m == 9:    # early disable with error injection window
            a = max(0, i - rng.randint(0, 3))
            b = min(len(rows) - 1, i + rng.randint(0, 3))
            for t in range(a, b + 1):
                rows[t]["err_inj"] = 1
            rows[i]["dis_tl"] = 1
        elif m == 10:   # move done_clr
            for r in rows:
                r["done_clr"] = 0
            rows[i]["done_clr"] = 1
        elif m == 11:   # early or missing eot
            if rng.random() < 0.5:
                rows[i]["eot"] = 1
            else:
                rows[-1]["eot"] = 0
        elif m == 12:
            cfg["data"] ^= 1 << rng.randrange(0, cfg["len"] + 2 if cfg["len"] < 63 else 64)
        elif m == 13:
            cfg["len"] = max(0, min(63, cfg["len"] + rng.choice([-1, 1])))
        elif m == 14:
            cfg["reps"] = max(0, min(1023, cfg["reps"] + rng.choice([-1, 1])))
        elif m == 15:
            cfg["polarity"] ^= 1
        elif m == 16:   # INTR_STATE read returning 0
            rows[i]["rd0_seen"] = 1
        elif m == 17:   # activity on line 0
            rows[0]["pcl"] ^= 1
            rows[0]["pda"] = rng.randint(0, 1)
    return cfg, rows


def rand_trace(rng):
    cfg = rand_cfg(rng, small=True)
    if rng.random() < 0.5:
        cfg["len"], cfg["reps"] = rng.randint(0, 1), rng.randint(0, 1)
    n = rng.randint(5, 120)
    rows, pcl, err = [], 0, 0
    p_done = rng.choice([0.02, 0.08, 0.2])
    p_en = rng.choice([0.03, 0.1, 0.3])
    for _ in range(n):
        if rng.random() < 0.45:
            pcl ^= 1
        if rng.random() < 0.04:
            err ^= 1
        rows.append(blank(pcl=pcl, pda=rng.randint(0, 1), done_seen=int(rng.random() < p_done),
                          eot=int(rng.random() < 0.004), en_tl=int(rng.random() < p_en),
                          dis_tl=int(rng.random() < 0.03), cfg_upd=int(rng.random() < 0.06),
                          done_clr=int(rng.random() < 0.04), err_inj=err,
                          rd0_seen=int(rng.random() < 0.05)))
    if rng.random() < 0.9:
        rows[-1]["eot"] = 1
    return cfg, rows


def py_lines(cfg, rows, inst, pre=False):
    version, pda_prev, seq_first, en_scb, debug = inst
    chk = PM.PattgenChecker(version, cfg, pda_prev=pda_prev, seq_first=seq_first, en_scb=en_scb,
                            cfg_pre=pre)
    exp_len = (cfg["len"] + 1) * (cfg["reps"] + 1) if debug else 0
    exp_pat = cfg["data"] & ((2 << cfg["len"]) - 1) if debug else 0
    out, prev = [], (0, 0, 0)
    for i, r in enumerate(rows):
        ev = chk.step(r)
        cur = (ev["chk_err"], ev["cfg_oob"], ev["scn_oob"])
        it = ev.get("item")
        if it or "cmp" in ev or cur != prev or i == len(rows) - 1:
            out.append((i, ev["chk_err"], int(bool(it)),
                        it["len"] if it and debug else 0, it["bits"] if it and debug else 0,
                        it["match"] if it else 0, int("cmp" in ev), ev.get("cmp", 0),
                        ev["n_compared"], ev["n_ignored"], ev["n_mon_dropped"],
                        ev["cfg_oob"], ev["scn_oob"], exp_len, exp_pat))
        prev = cur
    return out, chk


def build(sim, work):
    srcs = [str(HERE.parent / "pattgen_checker_master.sv"), str(HERE.parent / "pattgen_checker_eg.sv"),
            str(HERE / "xcheck_tb.sv")]
    if sim == "iverilog":
        exe = work / "xcheck.vvp"
        subprocess.run(["iverilog", "-g2012", "-o", str(exe), "-s", "xcheck_tb"] + srcs, check=True)
        return ["vvp", "-n", str(exe)]
    obj = work / "obj_dir"
    subprocess.run(["verilator", "--binary", "--timing", "-Wno-fatal", "-Wno-WIDTH", "-Wno-UNUSED", "-Wno-TIMESCALEMOD",
                    "--top-module", "xcheck_tb", "--Mdir", str(obj), "-j", "2", "-o", "xcheck"] + srcs,
                   check=True, stdout=subprocess.DEVNULL)
    return [str(obj / "xcheck")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1500, help="traces per class (derived: n/3)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--sim", default="verilator", choices=["iverilog", "verilator"])
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    work = pathlib.Path(tempfile.mkdtemp(prefix="pattgen_xcheck_"))

    traces = []   # (class, cfg, rows)
    n_ideal_ok = 0
    for _ in range(a.n):
        cfg, rows = ideal(rng)
        traces.append(("ideal", cfg, rows, False))
    for _ in range(a.n):
        cfg, rows = mutate(rng, *ideal(rng))
        traces.append(("mutant", cfg, rows, rng.random() < 0.3))
    for _ in range(a.n):
        traces.append(("random",) + rand_trace(rng) + (rng.random() < 0.3,))
    for j in range(a.n // 3):
        cfg, rows = ideal(rng)
        if j % 2:
            cfg, rows = mutate(rng, cfg, rows)
        width = 4 if j % 4 < 2 else 6
        cyc = [(r["enable"], r["intr_done"], r["pcl"], r["pda"]) +
               ((r["done_seen"], r["eot"]) if width == 6 else ()) for r in rows]
        p = work / "t.trace"
        PM.write_trace(p, PM.Trace(cfg, cyc))
        tr = PM.read_trace(p)
        assert tr.cfg == cfg and tr.cycles == cyc
        opts = dict(done_lag=rng.randint(0, 3), en_lead=rng.randint(0, 2), dis_lead=rng.randint(0, 2),
                    cfg_upd_line=rng.randint(-1, 2), clr_lag=rng.randint(0, 2),
                    poll_at=[rng.randint(0, 20)] if rng.random() < 0.3 else [])
        traces.append(("derived", cfg) + PM.expand(tr, **opts))

    stim = work / "stim.txt"
    with open(stim, "w") as f:
        for tid, (_cls, cfg, rows, pre) in enumerate(traces):
            f.write(f"T {tid} {cfg['len']} {cfg['reps']} {cfg['data']:x} {cfg['polarity']} {int(pre)} {len(rows)}\n")
            for r in rows:
                f.write("".join(str(r[c]) for c in COLS) + "\n")
    cmd = build(a.sim, work)
    out = work / "out.txt"
    subprocess.run(cmd + [f"+stim={stim}", f"+out={out}"], check=True, stdout=subprocess.DEVNULL)

    sv = {}
    for line in out.read_text().splitlines():
        t = line.split()
        key = (int(t[0]), int(t[1]))
        rec = (int(t[2]), int(t[3]), int(t[4]), int(t[5]), int(t[6], 16), int(t[7]), int(t[8]),
               int(t[9]), int(t[10]), int(t[11]), int(t[12]), int(t[13]), int(t[14]), int(t[15]),
               int(t[16], 16))
        sv.setdefault(key, []).append(rec)

    stats = {}
    bad = []
    for tid, (cls, cfg, rows, pre) in enumerate(traces):
        for k, inst in enumerate(INST):
            pl, chk = py_lines(cfg, rows, inst, pre)
            sl = sv.get((tid, k), [])
            # truncate after the first cfg_oob line
            cut = next((j for j, x in enumerate(pl) if x[11]), None)
            if cut is not None:
                pl = pl[:cut + 1]
                sl = [x for x in sl if x[0] <= pl[-1][0]]
            s = stats.setdefault((cls, inst[0]), dict(runs=0, agree=0, reject=0, accept=0, items=0,
                                                    compares=0, oob=0, scn=0))
            s["runs"] += 1
            s["reject" if chk.chk_err else "accept"] += 1
            s["items"] += len(chk.items)
            s["compares"] += chk.n_compared
            s["oob"] += int(chk.cfg_oob)
            s["scn"] += int(chk.scn_oob)
            if pl == sl:
                s["agree"] += 1
            else:
                bad.append((tid, k, cls, pl, sl))
            if cls == "ideal" and inst[3] == 1:
                assert not chk.chk_err and chk.n_compared == 1 and len(chk.items) == 1, \
                    (tid, k, chk.log)
                n_ideal_ok += 1
            if inst[3] == 0:
                assert not chk.chk_err and not chk.items
    print(f"simulator: {a.sim}   seed: {a.seed}   traces: {len(traces)}   instances per trace: {len(INST)}")
    print(f"{'class':8} {'version':7} {'runs':>7} {'agree':>7} {'accept':>7} {'reject':>7} "
          f"{'items':>7} {'compares':>8} {'cfg_oob':>7} {'scn_oob':>7}")
    tot = [0, 0]
    for (cls, ver), s in sorted(stats.items()):
        print(f"{cls:8} {ver:7} {s['runs']:7d} {s['agree']:7d} {s['accept']:7d} {s['reject']:7d} "
              f"{s['items']:7d} {s['compares']:8d} {s['oob']:7d} {s['scn']:7d}")
        tot[0] += s["runs"]
        tot[1] += s["agree"]
    print(f"TOTAL agree {tot[1]} / {tot[0]}   ideal traces accepted with exactly one compare: {n_ideal_ok}")
    for tid, k, cls, pl, sl in bad[:5]:
        print(f"MISMATCH trace {tid} ({cls}) instance {k} {INST[k]}")
        for x, y in zip(pl, sl):
            if x != y:
                print("  py:", x)
                print("  sv:", y)
                break
        else:
            print(f"  line counts differ: py {len(pl)} sv {len(sl)}")
        _cls, cfg, rows, _pre = traces[tid]
        PM.write_trace(work / f"bad_{tid}.trace", PM.Trace(cfg, [
            (r["enable"], r["intr_done"], r["pcl"], r["pda"], r["done_seen"], r["eot"], r["en_tl"],
             r["dis_tl"], r["cfg_upd"], r["done_clr"], r["err_inj"], r["rd0_seen"]) for r in rows]))
    if bad or a.keep:
        print(f"work directory kept: {work}")
    else:
        import shutil
        shutil.rmtree(work)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
