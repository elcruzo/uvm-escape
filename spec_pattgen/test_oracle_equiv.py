#!/usr/bin/env python3
"""Self-check of spec_pattgen/pattgen_spec_oracle.sv (Icarus Verilog) against pattgen_spec_model.py.

1. Documentation self-test (pattgen_spec_model._selftest): every waveform and numeric example.
2. Per parameter set, documentation version and random configuration:
   2.1 ACCEPT: a trace that follows one admissible reading drawn at random (start latency in
       LAT_MIN..LAT_MAX, register or FSM inactive levels where the version admits both, disable
       latency in 0..DIS_MAX, intr_done offset inside the admitted range, random pins in the
       settle window). Required: spec_viol == 0 in SV and Python.
   2.2 FLIP: an ACCEPT trace with one pin inverted in a cycle where the model reports that pin as
       determined. Required: first spec_viol cycle == flipped cycle in SV and Python.
   2.3 FLIPDC: the same with a pin that is not determined (don't-care window or several live
       readings); the outcome is counted, SV and Python must agree.
   2.4 DONE: intr_done forced high before any reading admits it. Required: REQ-13 at that cycle.
       intr_done never raised after completion: required REQ-14 at the deadline (DONE_MAX > 0).
   2.5 RANDOM / NOISE: random pins, or a legal trace with a random burst. Agreement only.
   2.6 EXCL: enable rises a second time, or prediv exceeds PREDIV_W. Required: no verdict after.
3. For every trace SV and Python must agree cycle by cycle on (exp_valid, exp_pcl, exp_pda),
   spec_viol, req_viol, silent_viol and silent_id.

Usage: python3 spec_pattgen/test_oracle_equiv.py [--n N] [--seed S] [--sim iverilog]
"""
from __future__ import annotations

import argparse
import os
import random
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pattgen_spec_model as M  # noqa: E402

SV = os.environ.get("PATTGEN_ORACLE_SV", os.path.join(HERE, "pattgen_spec_oracle.sv"))
SV_PARAMS = ("DOC_VERSION", "LAT_MIN", "LAT_MAX", "LAT_DEF", "DIS_MAX", "DIS_DEF", "SETTLE",
             "DONE_EARLY", "DONE_MAX", "PREDIV_W")

TB = r"""
`timescale 1ns/1ps
`default_nettype none
module tb;
  parameter int DOC_VERSION = 0, LAT_MIN = 0, LAT_MAX = 3, LAT_DEF = 1, DIS_MAX = 3, DIS_DEF = 1,
                SETTLE = 2, DONE_MAX = 8, PREDIV_W = 8;
  parameter bit DONE_EARLY = 1;
  reg clk = 0, rst_n = 0;
  reg [31:0] prediv; reg [5:0] len; reg [9:0] reps; reg [63:0] data;
  reg polarity, inact_pcl, inact_pda, enable, intr_done, pcl, pda;
  wire spec_viol, silent_viol, exp_pcl, exp_pda, exp_valid;
  wire [13:0] req_viol; wire [7:0] silent_id;
  pattgen_spec_oracle #(.DOC_VERSION(DOC_VERSION), .LAT_MIN(LAT_MIN), .LAT_MAX(LAT_MAX),
    .LAT_DEF(LAT_DEF), .DIS_MAX(DIS_MAX), .DIS_DEF(DIS_DEF), .SETTLE(SETTLE),
    .DONE_EARLY(DONE_EARLY), .DONE_MAX(DONE_MAX), .PREDIV_W(PREDIV_W)) dut (.*);
  always #5 clk = ~clk;
  integer fd, fo, rc, ntest, i, t, n, a, b, c, d, e0, e1, e2;
  initial begin
    fd = $fopen(`STIM, "r"); fo = $fopen(`OUT, "w");
    rc = $fscanf(fd, "%d", ntest);
    for (i = 0; i < ntest; i = i + 1) begin
      rc = $fscanf(fd, "%d %h %d %d %h %d %d %d", n, prediv, a, b, data, c, d, e0);
      len = a[5:0]; reps = b[9:0]; polarity = c[0]; inact_pcl = d[0]; inact_pda = e0[0];
      rst_n = 0; enable = 0; intr_done = 0; pcl = 0; pda = 0;
      @(posedge clk); #1; rst_n = 1;
      for (t = 0; t < n; t = t + 1) begin
        rc = $fscanf(fd, "%d %d %d %d", a, b, c, d);
        enable = a[0]; intr_done = b[0]; pcl = c[0]; pda = d[0];
        #7; e0 = exp_valid; e1 = exp_pcl; e2 = exp_pda;
        @(posedge clk); #1;
        $fdisplay(fo, "%0d %0d %0d %0d %0d %0d %0d", e0, e1, e2, spec_viol, req_viol,
                  silent_viol, silent_id);
      end
    end
    $fclose(fo); $finish;
  end
endmodule
`default_nettype wire
"""

PARAM_SETS = [
    dict(),
    dict(LAT_MIN=1, LAT_MAX=1, LAT_DEF=1, DIS_MAX=1, DIS_DEF=1, SETTLE=0, DONE_EARLY=0, DONE_MAX=2),
    dict(LAT_MIN=0, LAT_MAX=1, LAT_DEF=0, DIS_MAX=0, DIS_DEF=0, SETTLE=1, DONE_MAX=1),
    dict(LAT_MIN=1, LAT_MAX=2, LAT_DEF=2, DIS_MAX=2, DIS_DEF=2, SETTLE=3, DONE_MAX=0),
    dict(LAT_MIN=2, LAT_MAX=4, LAT_DEF=3, DIS_MAX=4, DIS_DEF=0, SETTLE=2, DONE_MAX=5, PREDIV_W=2),
]


def rand_cfg(rng: random.Random, pw: int) -> dict:
    while True:
        cfg = dict(prediv=rng.choice([0, 0, 1, 1, 2, 3]),
                   len=rng.choice([0, 0, 1, 2, 3, 5, 7, 15, 31, 63, rng.randrange(64)]),
                   reps=rng.choice([0, 0, 1, 2, 3]),
                   data=rng.choice([rng.getrandbits(64), rng.getrandbits(64), 0, (1 << 64) - 1,
                                    0x5555555555555555, 1]),
                   polarity=rng.getrandbits(1), inact_pcl=rng.getrandbits(1),
                   inact_pda=rng.getrandbits(1))
        if cfg["prediv"] >> pw == 0 and M.total_cycles(cfg) <= 260:
            return cfg


def rand_enable(rng: random.Random, cfg: dict, p: dict):
    """Enable sequence: low, one rise, optionally one fall. Returns (enable list, E, F)."""
    T = M.total_cycles(cfg)
    E = rng.randrange(0, 8)
    tail = rng.randrange(4, 24)
    kind = rng.random()
    if kind < 0.55:                      # runs to completion, stays enabled
        n = E + p["LAT_MAX"] + T + p["DONE_MAX"] + tail
        F = None
    elif kind < 0.8:                     # disabled in mid-pattern
        F = E + 1 + rng.randrange(0, T + p["LAT_MAX"])
        n = F + p["DIS_MAX"] + tail
    else:                                # disabled around or after completion
        F = E + T + rng.randrange(0, p["LAT_MAX"] + p["DONE_MAX"] + 6)
        n = F + p["DIS_MAX"] + tail
    en = [1 if (t >= E and (F is None or t < F)) else 0 for t in range(n)]
    return en, E, F


def legal(rng: random.Random, cfg: dict, en, E, F, ver: str, p: dict):
    """One admissible reading drawn at random; returns (pcl, pda, done, description)."""
    eg = ver != "master"
    lat = rng.randrange(p["LAT_MIN"], p["LAT_MAX"] + 1)
    sel = lambda both: rng.choice(["reg", "fsm"]) if both else "reg"
    kw = dict(lat=lat, idle_pcl=sel(True), idle_pda=sel(eg), end_pcl=sel(eg), end_pda=sel(eg),
              dis_lat=rng.randrange(0, p["DIS_MAX"] + 1))
    hi = (p["LAT_MAX"] - lat + p["DONE_MAX"]) if p["DONE_MAX"] > 0 else rng.choice([0, 3, 10 ** 6])
    kw["done_delta"] = rng.randrange(-p["DONE_EARLY"], hi + 1)
    pc, pd, dn = M.reading(cfg, en, ver, **kw)
    for t in range(min(p["SETTLE"], E + lat, len(en))):     # settle window: unconstrained pins
        pc[t], pd[t] = rng.getrandbits(1), rng.getrandbits(1)
    return pc, pd, dn, kw


def build(tmp: str, params: dict) -> str:
    tag = "_".join(f"{k}{v}" for k, v in sorted(params.items())) or "default"
    exe = os.path.join(tmp, f"sim_{tag}.vvp")
    stim, out = os.path.join(tmp, "stim.txt"), os.path.join(tmp, "out.txt")
    tb = os.path.join(tmp, "tb.sv")
    with open(tb, "w") as f:
        f.write(TB)
    cmd = ["iverilog", "-g2012", "-o", exe, f"-DSTIM=\"{stim}\"", f"-DOUT=\"{out}\""]
    cmd += [f"-Ptb.{k}={v}" for k, v in params.items()]
    cp = subprocess.run(cmd + [tb, SV], capture_output=True, text=True)
    if cp.returncode or cp.stderr.strip():
        print(cp.stdout, cp.stderr)
        raise SystemExit("iverilog failed")
    return exe


def run_sim(tmp: str, exe: str, tests: list) -> list:
    stim, out = os.path.join(tmp, "stim.txt"), os.path.join(tmp, "out.txt")
    with open(stim, "w") as f:
        f.write(f"{len(tests)}\n")
        for cfg, en, dn, pc, pd in tests:
            f.write(f"{len(en)} {cfg['prediv']:x} {cfg['len']} {cfg['reps']} {cfg['data']:x} "
                    f"{cfg['polarity']} {cfg['inact_pcl']} {cfg['inact_pda']}\n")
            f.writelines(f"{en[t]} {dn[t]} {pc[t]} {pd[t]}\n" for t in range(len(en)))
    subprocess.run(["vvp", "-n", exe], check=True, stdout=subprocess.DEVNULL)
    res, it = [], iter(open(out).read().split("\n"))
    for cfg, en, *_ in tests:
        res.append([tuple(int(x) for x in next(it).split()) for _ in en])
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    if shutil.which("iverilog") is None:
        raise SystemExit("iverilog not found")
    print("== 1. documentation self-test ==")
    if M._selftest():
        return 1
    rng = random.Random(args.seed)
    tmp = tempfile.mkdtemp(prefix="pattgen_equiv_")
    bad = 0
    cov_req, cov_sid = set(), set()
    print("== 2/3. SV vs Python ==")
    for pset in PARAM_SETS:
        for ver in ("master", "earlgrey"):
            p = M._params(pset)
            svp = dict(pset, DOC_VERSION=M.VERSIONS[ver])
            exe = build(tmp, svp)
            tests, meta = [], []

            def add(kind, cfg, en, dn, pc, pd, want=None):
                tests.append((cfg, list(en), list(dn), list(pc), list(pd)))
                meta.append((kind, want))

            for _ in range(args.n):
                cfg = rand_cfg(rng, p["PREDIV_W"])
                en, E, F = rand_enable(rng, cfg, p)
                pc, pd, dn, kw = legal(rng, cfg, en, E, F, ver, p)
                n = len(en)
                add("ACCEPT", cfg, en, dn, pc, pd, ("clean", kw))
                r0 = M.judge(cfg, en, dn, pc, pd, ver, **pset)
                # 2.2 / 2.3 pin flips
                for want_det in (1, 0):
                    cand = [(t, k) for t in range(n) for k in (0, 1) if r0.det[t][k] == want_det
                            and not (X_cycle(en) is not None)]
                    if cand:
                        t, k = rng.choice(cand)
                        pc2, pd2 = list(pc), list(pd)
                        (pc2 if k == 0 else pd2)[t] ^= 1
                        add("FLIP" if want_det else "FLIPDC", cfg, en, dn, pc2, pd2,
                            ("viol_at", t) if want_det else None)
                # 2.4 intr_done
                if E > 0:
                    t = rng.randrange(0, E)
                    dn2 = list(dn)
                    dn2[t] = 1
                    add("DONE_EARLY", cfg, en, dn2, pc, pd, ("req_at", "REQ-13", t))
                T = M.total_cycles(cfg)
                t_dead = E + p["LAT_MAX"] + T + p["DONE_MAX"]
                if p["DONE_MAX"] > 0 and (F is None or F > t_dead) and t_dead < n:
                    add("DONE_LATE", cfg, en, [0] * n, pc, pd, ("req_at", "REQ-14", t_dead))
                # 2.5 random and noise
                add("RANDOM", cfg, en, [int(rng.random() < 0.1) for _ in en],
                    [rng.getrandbits(1) for _ in en], [rng.getrandbits(1) for _ in en])
                pc2, pd2, dn2 = list(pc), list(pd), list(dn)
                s = rng.randrange(n)
                for t in range(s, min(n, s + rng.randrange(1, 6))):
                    pc2[t], pd2[t] = rng.getrandbits(1), rng.getrandbits(1)
                    dn2[t] ^= int(rng.random() < 0.2)
                add("NOISE", cfg, en, dn2, pc2, pd2)
                # mixture of two readings
                pcb, pdb, dnb, _ = legal(rng, cfg, en, E, F, ver, p)
                s = rng.randrange(n)
                add("MIX", cfg, en, dn[:s] + dnb[s:], pc[:s] + pcb[s:], pd[:s] + pdb[s:])
                # 2.6 exclusions
                if F is not None:
                    x = rng.randrange(F + 1, n + 1)
                    en2 = en + [0] * (x - n) if x >= n else list(en)
                    en2 = en2[:x] + [1] * 6
                    m = len(en2)
                    add("EXCL_REEN", cfg, en2, [rng.getrandbits(1) for _ in range(m)],
                        (pc + [0] * m)[:x] + [rng.getrandbits(1) for _ in range(m - x)],
                        (pd + [0] * m)[:x] + [rng.getrandbits(1) for _ in range(m - x)], ("excl", x))
                if p["PREDIV_W"] < 32 and rng.random() < 0.3:
                    cfg2 = dict(cfg, prediv=cfg["prediv"] | (1 << rng.randrange(p["PREDIV_W"], 32)))
                    add("EXCL_PREDIV", cfg2, en, [rng.getrandbits(1) for _ in en],
                        [rng.getrandbits(1) for _ in en], [rng.getrandbits(1) for _ in en],
                        ("silent_all",))

            sv = run_sim(tmp, exe, tests)
            stat = {}
            for (cfg, en, dn, pc, pd), (kind, want), rows in zip(tests, meta, sv):
                r = M.judge(cfg, en, dn, pc, pd, ver, **pset)
                st = stat.setdefault(kind, [0, 0, 0])      # traces, spec violations, failures
                st[0] += 1
                st[1] += r.spec[-1]
                cov_req.update(r.req_ids)
                cov_sid.update(r.silent_ids)
                err = None
                for t, row in enumerate(rows):
                    py = (*r.exp[t], r.spec[t], r.req[t], int(r.sid[t] != 0), r.sid[t])
                    if row != py:
                        err = f"cycle {t}: SV {row} != PY {py}"
                        break
                if err is None and want is not None:
                    fv = r.first_viol
                    if want[0] == "clean" and fv is not None:
                        err = f"legal reading {want[1]} rejected at {fv}: {r.req_ids}"
                    elif want[0] == "viol_at" and fv != want[1]:
                        err = f"flip at {want[1]} gave first violation {fv}"
                    elif want[0] == "req_at" and not (fv == want[2] and want[1] in r.req_ids):
                        err = f"expected {want[1]} at {want[2]}, got {r.req_ids} at {fv}"
                    elif want[0] == "excl" and any(r.spec[t] != r.spec[want[1] - 1] or r.exp[t][0]
                                                   or r.sid[t] != r.sid[want[1] - 1]
                                                   for t in range(want[1], len(en))):
                        err = "verdict changed after re-enable"
                    elif want[0] == "silent_all" and (fv is not None or r.sid[-1] or any(e[0] for e in r.exp)):
                        err = "verdict produced for unsupported prediv"
                if err:
                    st[2] += 1
                    bad += 1
                    if bad <= 10:
                        print(f"  FAIL {kind} {ver} {pset} cfg={cfg} en={''.join(map(str, en))}: {err}")
            line = ", ".join(f"{k} {v[0]} (viol {v[1]}, fail {v[2]})" for k, v in stat.items())
            print(f"[{ver:8s}] {pset or 'default'}\n    {line}")
    shutil.rmtree(tmp, ignore_errors=True)
    print("REQ ids observed:   ", " ".join(sorted(cov_req)))
    print("silent ids observed:", " ".join(sorted(cov_sid)))
    print("EQUIV OK" if not bad else f"EQUIV FAILED ({bad})")
    return 1 if bad else 0


def X_cycle(en):
    return M._events(en)[2]


if __name__ == "__main__":
    sys.exit(main())
