#!/usr/bin/env python3
"""Cross-check spi_host_checker_model.py (Python port) against spi_host_checker_{master,eg}.sv.

  python3 checker_models/spi_host/xcheck/xcheck.py [--n N] [--seed S] [--chunk C] [--jobs 2] [--keep]

Every trace is run through eight SV instances (xcheck_tb.sv: master and eg, each with the default
parameters, REG_ONLY = 1, INTENDED = 3 and EN_SCB = 0) and through the Python port with the
matching options and hold = 0. Hence each trace is checked on four instances per version.

Compared per (trace, instance):
  1. a 64-bit hash over EVERY line of: chk_err, item_valid, cfg_oob, scn_oob, sim_ended, eot_done,
     tx_state, wq_cnt, rxq_cnt, sq_cnt, race_id, stall_seen, err_id, n_items, oob_id, n_compared, n_ignored.
     On a line with cfg_oob = 1 (a bound of the SV port is exceeded) only the stimulus-dependent
     bits of oob_id enter the hash;
  2. the final chk_err, n_compared, n_ignored, n_items, err_id, oob_id;
  3. the first line with chk_err, with scn_oob and with cfg_oob.
Hence the verdict, the first-error line, the item stream, every counter and every flag are
compared on every line.

Stimulus classes (xcheck/gen.py):
  ideal    transaction waveforms with the RTL's timing; the Python port must ACCEPT them with the
           expected number of compared bytes and without a flag (checked here)
  mutant   an ideal trace with 1..3 mutations (pin flips, stretched / deleted lines, moved /
           removed / added / altered events, stall and active columns, extra clocks, truncated
           transactions, activity on line 0, configuration changes, early eot, inverted SCK)
  random   every column random
  wide     ideal or mutant traces with a configuration outside the bounds (cfg_oob)
  multi    mutant traces with several events on one line and random values on the data inputs of
           absent events (the SV ports have separate event inputs)

LIMIT OF THIS CHECK: both ports were written by one author from one reading of the UVM sources.
Agreement shows that the two implementations of that reading are equal; it cannot detect a
misreading that the two ports share. The evidence against a shared misreading is replay_diff.py.
"""
from __future__ import annotations
import argparse, collections, concurrent.futures as cf, pathlib, random, shutil, subprocess, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(HERE.parent)]
import spi_host_checker_model as PM  # noqa: E402
import gen as G                      # noqa: E402

# instance -> (version, reg_only, intended, en_scb)
INST = [("master", 0, 0, 1), ("master", 1, 0, 1), ("master", 0, 3, 1), ("master", 0, 0, 0),
        ("eg", 0, 0, 1), ("eg", 1, 0, 1), ("eg", 0, 3, 1), ("eg", 0, 0, 0)]
M64 = (1 << 64) - 1
STIM_OOB = 0x7FFF1
BUILD = ROOT / "build/spi_host_xcheck"


def build():
    exe = BUILD / "xcheck_tb"
    srcs = [HERE.parent / "spi_host_checker_master.sv", HERE.parent / "spi_host_checker_eg.sv", HERE / "xcheck_tb.sv"]
    if exe.exists() and all(exe.stat().st_mtime > s.stat().st_mtime for s in srcs):
        return exe
    shutil.rmtree(BUILD, ignore_errors=True)
    BUILD.mkdir(parents=True)
    cmd = ["verilator", "--binary", "--timing", "-j", "2", "-Wno-fatal", "--timescale", "1ns/1ps",
           "-Wno-DECLFILENAME", "-Wno-BLKSEQ", "-Wno-INFINITELOOP", "-Wno-PINCONNECTEMPTY", "-Wno-WIDTHTRUNC",
           "-Wno-WIDTHEXPAND", "--top-module", "xcheck_tb", "-Mdir", str(BUILD), "-o", "xcheck_tb", "-CFLAGS", "-O1"]
    r = subprocess.run(cmd + [str(s) for s in srcs], capture_output=True, text=True)
    (BUILD / "build.log").write_text(r.stdout + r.stderr)
    if r.returncode != 0 or not exe.exists():
        sys.exit("verilator build failed:\n" + (r.stdout + r.stderr)[-3000:])
    return exe


def make_trace(rng):
    """(class, cfg, rows, expect) ; rows are input dicts; expect = n_compared of an ideal trace."""
    k = rng.random()
    expect = None
    if k < 0.22:
        cfg, lines, info = G.ideal(rng)
        cls = "ideal"
        expect = sum(x["len"] + 1 for x in info) + 4 * sum(1 for x in info if x["dir"] == 3)
    elif k < 0.70:
        cfg, lines, info = G.ideal(rng)
        cfg, lines, _ = G.mutate(rng, cfg, lines, info)
        cls = "mutant"
    elif k < 0.85:
        cfg, lines = G.randlines(rng, wide=rng.random() < 0.2)
        cls = "random"
    elif k < 0.92:
        cfg, lines, info = G.ideal(rng, G.rand_cfg(rng, wide=True))
        if rng.random() < 0.5:
            cfg, lines, _ = G.mutate(rng, cfg, lines, info)
        cls = "wide"
    else:
        cfg, lines, info = G.ideal(rng)
        cfg, lines, _ = G.mutate(rng, cfg, lines, info)
        cls = "multi"
    rows = [PM.line_inputs(l) for l in lines]
    if cls == "multi":
        for _ in range(rng.randint(1, 4)):
            r = rows[rng.randrange(len(rows))]
            for ev in rng.sample(["tx_wr", "cmd_wr", "rx_rd", "eot"], rng.randint(1, 3)):
                r[ev] = 1
            r.update(tx_wdata=rng.getrandbits(32), tx_be=rng.choice([1, 3, 15, rng.getrandbits(4)]),
                     cmd_len=rng.choice([0, 1, 3, 2, 5, 1 << 19]), cmd_dir=rng.getrandbits(2),
                     cmd_speed=rng.choice([0, 0, 1, 3]), cmd_csaat=rng.randint(0, 1), rx_rdata=rng.getrandbits(32))
    if cls in ("random", "multi") or rng.random() < 0.1:
        for r in rows:      # data inputs of absent events are don't-care
            if rng.random() < 0.3:
                if not r["tx_wr"]:
                    r.update(tx_wdata=rng.getrandbits(32), tx_be=rng.getrandbits(4))
                if not r["cmd_wr"]:
                    r.update(cmd_len=rng.getrandbits(3), cmd_dir=rng.getrandbits(2), cmd_speed=rng.getrandbits(2),
                             cmd_csaat=rng.randint(0, 1))
                if not r["rx_rd"]:
                    r.update(rx_rdata=rng.getrandbits(32))
                r.update(sd_o=rng.getrandbits(4))
    return cls, cfg, rows, expect


def fmt_row(r):
    return (f"{r['sck']} {r['csb']} {r['sd_o']:x} {r['sd_en']:x} {r['sd_i']:x} {r['st_txstall']} {r['st_rxstall']} "
            f"{r['st_active']} {r['tx_wr']} {r['tx_wdata']:x} {r['tx_be']:x} {r['cmd_wr']} {r['cmd_len']:x} "
            f"{r['cmd_dir']:x} {r['cmd_speed']:x} {r['cmd_csaat']} {r['rx_rd']} {r['rx_rdata']:x} {r['eot']}")


def py_result(cfg, rows, inst, dump=False):
    ver, reg_only, intended, en_scb = inst
    chk = PM.SpiHostChecker(ver, cfg, en_scb=en_scb, reg_only=reg_only, intended=intended)
    h = 0
    first = [-1, -1, -1]
    lines = []
    for cyc, r in enumerate(rows):
        o = chk.step(r, hold=0)
        if o["cfg_oob"]:
            h = (h * 1000003 + ((1 << 19) | (o["oob_id"] & STIM_OOB))) & M64
        else:
            w1 = (o["stall_seen"] << 22) | (o["chk_err"] << 21) | (o["item_valid"] << 20) | (o["cfg_oob"] << 19) | (o["scn_oob"] << 18) | \
                 (o["sim_ended"] << 17) | (o["eot_done"] << 16) | (o["tx_state"] << 14) | (o["wq_cnt"] << 12) | \
                 (o["rxq_cnt"] << 8) | (o["sq_cnt"] << 2) | o["race_id"]
            for w in (w1, (o["err_id"] << 16) | (o["n_items"] & 0xFFFF), o["oob_id"], o["n_compared"] & 0xFFFFFFFF,
                      o["n_ignored"] & 0xFFFFFFFF):
                h = (h * 1000003 + w) & M64
        for j, key in enumerate(("chk_err", "scn_oob", "cfg_oob")):
            if o[key] and first[j] < 0:
                first[j] = cyc
        if dump:
            lines.append((cyc, o["chk_err"], o["item_valid"], o["cfg_oob"], o["scn_oob"], o["sim_ended"], o["eot_done"],
                          o["tx_state"], o["wq_cnt"], o["rxq_cnt"], o["sq_cnt"], o["race_id"], f"{o['err_id']:04x}",
                          f"{o['oob_id']:05x}", o["n_items"], o["n_compared"], o["n_ignored"]))
    o = chk.outputs()
    fin = (f"{h:016x}", str(o["chk_err"]), o["n_compared"] & 0xFFFFFFFF, o["n_ignored"] & 0xFFFFFFFF,
           o["n_items"] & 0xFFFF, o["err_id"], o["oob_id"], first[0], first[1], first[2])
    if o["cfg_oob"]:   # after a bound is exceeded only the hash, the flags and the first-flag lines are compared
        fin = (fin[0], None, None, None, None, None, o["oob_id"] & STIM_OOB, None, first[1], first[2])
    return (fin, lines) if dump else fin


def run_chunk(args):
    seed, n, exe, keep = args
    rng = random.Random(seed)
    traces = [make_trace(rng) for _ in range(n)]
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="spi_xcheck_"))
    with open(tmp / "stim.txt", "w") as f:
        for i, (cls, cfg, rows, _) in enumerate(traces):
            f.write(f"T {i} {cfg['cpol']} {cfg['cpha']} {cfg['fullcyc']} {cfg['csnlead']} {cfg['csntrail']} "
                    f"{cfg['csnidle']} {cfg['clkdiv']} {len(rows)}\n")
            f.write("\n".join(fmt_row(r) for r in rows) + "\n")
    subprocess.run([str(exe), f"+stim={tmp / 'stim.txt'}", f"+out={tmp / 'out.txt'}"], check=True, capture_output=True)
    sv = {}
    for l in (tmp / "out.txt").read_text().splitlines():
        t = l.split()
        if t[0] == "R":
            sv[(int(t[1]), int(t[2]))] = (t[3], t[4], int(t[5]), int(t[6]), int(t[7]), int(t[8], 16), int(t[9], 16),
                                          int(t[10]), int(t[11]), int(t[12]))
    stat = collections.Counter()
    bad = []
    for i, (cls, cfg, rows, expect) in enumerate(traces):
        stat[("traces", cls)] += 1
        stat["lines"] += len(rows)
        for k, inst in enumerate(INST):
            p = py_result(cfg, rows, inst)
            s = sv[(i, k)]
            if p[1] is None:
                s = (s[0], None, None, None, None, None, s[6] & STIM_OOB, None, s[8], s[9])
                stat[("cfg_oob", k)] += 1
            ok = p == s
            stat[("agree" if ok else "DISAGREE", k)] += 1
            if p[1] is not None:
                stat[("reject" if p[1] == "1" else "accept", k)] += 1
                if p[8] >= 0:
                    stat[("scn_oob", k)] += 1
            if not ok:
                bad.append((seed, i, k, cls, p, s))
            if cls == "ideal" and inst[3] == 1 and inst[2] == 0:
                good = p[1] == "0" and p[2] == expect and p[3] == 0 and p[8] < 0 if inst[1] == 0 else p[1] == "0"
                stat[("ideal_ok" if good else "IDEAL_FAIL", k)] += 1
                if not good:
                    bad.append((seed, i, k, "ideal-expectation", p, expect))
    if not keep and not bad:
        shutil.rmtree(tmp)
    return stat, bad, str(tmp)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=20261124)
    ap.add_argument("--chunk", type=int, default=1000)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    exe = build()
    t0 = time.time()
    jobs = [(a.seed + j, min(a.chunk, a.n - j * a.chunk), exe, a.keep) for j in range((a.n + a.chunk - 1) // a.chunk)]
    stat = collections.Counter()
    bad = []
    with cf.ProcessPoolExecutor(max_workers=a.jobs) as ex:
        for s, b, tmp in ex.map(run_chunk, jobs):
            stat.update(s)
            bad += b
    n_tr = sum(v for (k, v) in stat.items() if isinstance(k, tuple) and k[0] == "traces")
    print(f"# xcheck.py n={a.n} seed={a.seed} chunk={a.chunk}: {n_tr} traces, {stat['lines']} lines, "
          f"{time.time() - t0:.0f} s")
    print("traces per class: " + ", ".join(f"{k[1]} {v}" for k, v in sorted(stat.items(), key=str)
                                           if isinstance(k, tuple) and k[0] == "traces"))
    print("instance                     agree  disagree  accept  reject  (of these scn_oob)  cfg_oob  ideal_ok  ideal_fail")
    for k, inst in enumerate(INST):
        name = f"{k} {inst[0]} reg_only={inst[1]} intended={inst[2]} en_scb={inst[3]}"
        print(f"{name:42s} {stat[('agree', k)]:6d} {stat[('DISAGREE', k)]:6d} {stat[('accept', k)]:7d} "
              f"{stat[('reject', k)]:7d} {stat[('scn_oob', k)]:9d} {stat[('cfg_oob', k)]:12d} "
              f"{stat[('ideal_ok', k)]:8d} {stat[('IDEAL_FAIL', k)]:8d}")
    for b in bad[:20]:
        print("BAD", b)
    tot_bad = sum(v for k, v in stat.items() if isinstance(k, tuple) and k[0] in ("DISAGREE", "IDEAL_FAIL"))
    print(f"TOTAL disagreements {sum(stat[('DISAGREE', k)] for k in range(8))}, ideal expectation failures "
          f"{sum(stat[('IDEAL_FAIL', k)] for k in range(8))}")
    sys.exit(1 if tot_bad else 0)


def debug(seed, n, idx, inst_k):
    """Print the first lines on which the SV port and the Python port differ for one trace:
    python3 -c "import xcheck; xcheck.debug(SEED, CHUNK, INDEX, INSTANCE)" from this directory."""
    exe = build()
    rng = random.Random(seed)
    traces = [make_trace(rng) for _ in range(n)]
    cls, cfg, rows, _ = traces[idx]
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="spi_xcheck_dbg_"))
    with open(tmp / "stim.txt", "w") as f:
        f.write(f"T 0 {cfg['cpol']} {cfg['cpha']} {cfg['fullcyc']} {cfg['csnlead']} {cfg['csntrail']} "
                f"{cfg['csnidle']} {cfg['clkdiv']} {len(rows)}\n" + "\n".join(fmt_row(r) for r in rows) + "\n")
    subprocess.run([str(exe), f"+stim={tmp / 'stim.txt'}", f"+out={tmp / 'out.txt'}", "+dump=0"], check=True,
                   capture_output=True)
    sv = [l.split()[3:] for l in (tmp / "out.txt").read_text().splitlines() if l.startswith(f"D 0 {inst_k} ")]
    _, py = py_result(cfg, rows, INST[inst_k], dump=True)
    print(cls, cfg)
    shown = 0
    for a, b, r in zip(sv, py, rows):
        b = [str(x) for x in b]
        if a != b and shown < 6:
            shown += 1
            print("line", b[0], "\n  SV", a, "\n  PY", b, "\n  in", fmt_row(r))
    shutil.rmtree(tmp)
