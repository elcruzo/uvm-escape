#!/usr/bin/env python3
"""Self-check of spec_pattgen/pattgen_spec_oracle.sv (Icarus Verilog) against pattgen_spec_model.py.

1. Documentation self-test (pattgen_spec_model._selftest): every waveform and numeric example.
2. Audit probes (spec_pattgen/AUDIT_01.md section 4, reconstructed from their descriptions):
   each is run in SV and Python under the default parameters and under STRICT = 1, in both
   documentation versions. Required: the outcome listed in PROBES.
3. Per parameter set, documentation version and random configuration:
   3.1 ACCEPT: a trace that follows one admissible reading drawn at random (start latency,
       register or FSM inactive levels where the version admits both, level during the latency,
       one settling change before enable, completion END_MAX cycles late, pda lag, disable
       latency, intr_done offset). Required: spec_viol == 0. Under STRICT the default reading.
   3.2 FLIP: an ACCEPT trace with one pin inverted in a cycle where the model reports that pin as
       determined. Required: first spec_viol cycle == flipped cycle.
   3.3 FLIPDC: the same with an undetermined pin; agreement only.
   3.4 DONE: intr_done forced high before enable: REQ-13 at that cycle. With DONE_MAX > 0,
       intr_done never raised: REQ-14 at the deadline.
   3.5 RANDOM / NOISE / MIX: agreement only.
   3.6 EXCL: enable rises a second time (no verdict change afterwards), or prediv exceeds
       PREDIV_W (cfg_oob = 1, no verdict).
   3.7 SLOW: the documented pattern with a half period two or three times the configured one
       (O7). Agreement only: a short pattern played slowly can equal a later start followed by the
       END window (len = 0: pol, pol, !pol, !pol is latency + 1, then END), so it is not always a
       violation; o7_slow_clock.py requires detection on multi-bit patterns.
4. For every trace SV and Python must agree cycle by cycle on (exp_valid, exp_pcl, exp_pda),
   spec_viol, req_viol, silent_viol, silent_id and cfg_oob.

Usage: python3 spec_pattgen/test_oracle_equiv.py [--n N] [--seed S]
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
INT_PARAMS = ("DOC_VERSION", "LAT_MIN", "LAT_MAX", "LAT_DEF", "DIS_DEF", "DIS_MAX", "SETTLE",
              "END_MAX", "DONE_MAX", "PREDIV_W")
BIT_PARAMS = ("LAT_OPEN", "PDA_LAG", "DONE_EARLY", "CHECK_STICKY", "STRICT")

TB = r"""
`timescale 1ns/1ps
`default_nettype none
module tb;
  parameter int DOC_VERSION = 0, LAT_MIN = 0, LAT_MAX = 3, LAT_DEF = 1, DIS_DEF = 1, DIS_MAX = 3,
                SETTLE = 2, END_MAX = 1, DONE_MAX = 0, PREDIV_W = 3;
  parameter bit LAT_OPEN = 1, PDA_LAG = 1, DONE_EARLY = 1, CHECK_STICKY = 0, STRICT = 0;
  reg clk = 0, rst_n = 0;
  reg [31:0] prediv; reg [5:0] len; reg [9:0] reps; reg [63:0] data;
  reg polarity, inact_pcl, inact_pda, enable, intr_done, pcl, pda;
  wire spec_viol, silent_viol, exp_pcl, exp_pda, exp_valid, cfg_oob, hyp_oob;
  wire [14:0] req_viol; wire [11:0] silent_id;
  pattgen_spec_oracle #(.DOC_VERSION(DOC_VERSION), .LAT_MIN(LAT_MIN), .LAT_MAX(LAT_MAX),
    .LAT_DEF(LAT_DEF), .LAT_OPEN(LAT_OPEN), .DIS_DEF(DIS_DEF), .DIS_MAX(DIS_MAX),
    .SETTLE(SETTLE), .END_MAX(END_MAX), .PDA_LAG(PDA_LAG), .DONE_EARLY(DONE_EARLY),
    .DONE_MAX(DONE_MAX), .CHECK_STICKY(CHECK_STICKY), .PREDIV_W(PREDIV_W), .STRICT(STRICT))
    dut (.*);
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
        $fdisplay(fo, "%0d %0d %0d %0d %0d %0d %0d %0d %0d", e0, e1, e2, spec_viol, req_viol,
                  silent_viol, silent_id, cfg_oob, hyp_oob);
      end
    end
    $fclose(fo); $finish;
  end
endmodule
`default_nettype wire
"""

TB_RESET = r"""
`timescale 1ns/1ps
`default_nettype none
module tb;
  parameter int DOC_VERSION = 0;
  reg clk = 0, rst_n = 0;
  reg [31:0] prediv; reg [5:0] len; reg [9:0] reps; reg [63:0] data;
  reg polarity, inact_pcl, inact_pda, enable, intr_done, pcl, pda;
  wire spec_viol, silent_viol, exp_pcl, exp_pda, exp_valid, cfg_oob, hyp_oob;
  wire [14:0] req_viol; wire [11:0] silent_id;
  pattgen_spec_oracle #(.DOC_VERSION(DOC_VERSION)) dut (.*);
  always #5 clk = ~clk;
  integer fd, fo, rc, ntest, i, t, n, r, a, b, c, d, e0, e1, e2;
  initial begin
    fd = $fopen(`STIM, "r"); fo = $fopen(`OUT, "w");
    rc = $fscanf(fd, "%d", ntest);
    for (i = 0; i < ntest; i = i + 1) begin
      rc = $fscanf(fd, "%d %h %d %d %h %d %d %d", n, prediv, a, b, data, c, d, e0);
      len = a[5:0]; reps = b[9:0]; polarity = c[0]; inact_pcl = d[0]; inact_pda = e0[0];
      rst_n = 0; enable = 0; intr_done = 0; pcl = 0; pda = 0;
      @(posedge clk); #1;
      for (t = 0; t < n; t = t + 1) begin
        rc = $fscanf(fd, "%d %d %d %d %d", r, a, b, c, d);
        rst_n = r[0]; enable = a[0]; intr_done = b[0]; pcl = c[0]; pda = d[0];
        #7; e0 = exp_valid; e1 = exp_pcl; e2 = exp_pda;
        @(posedge clk); #1;
        $fdisplay(fo, "%0d %0d %0d %0d %0d %0d %0d %0d %0d", e0, e1, e2, spec_viol, req_viol,
                  silent_viol, silent_id, cfg_oob, hyp_oob);
      end
    end
    $fclose(fo); $finish;
  end
endmodule
`default_nettype wire
"""

PARAM_SETS = [
    dict(),
    dict(STRICT=1),
    dict(LAT_OPEN=0, DONE_MAX=3, CHECK_STICKY=1, PREDIV_W=2),
    dict(LAT_MIN=1, LAT_MAX=1, LAT_DEF=1, LAT_OPEN=0, DIS_MAX=1, DIS_DEF=1, SETTLE=0, END_MAX=0,
         PDA_LAG=0, DONE_EARLY=0, PREDIV_W=1),
    dict(LAT_MIN=1, LAT_MAX=2, LAT_DEF=2, DIS_MAX=4, DIS_DEF=0, SETTLE=3, END_MAX=2, PREDIV_W=2),
    dict(STRICT=1, LAT_DEF=2, DIS_DEF=0, SETTLE=0, PREDIV_W=2),
]


# ---------------------------------------------------------------------------------------------
# Audit probes (AUDIT_01.md section 4). want = (default outcome, STRICT outcome); an outcome is
# "clean", "viol" (spec_viol set), ("req", id) or "oob".
# ---------------------------------------------------------------------------------------------
def probes(ver: str):
    out = []
    base = dict(prediv=1, len=2, reps=1, data=0b101, polarity=0, inact_pcl=0, inact_pda=0)
    T = M.total_cycles(base)
    en = [0] * 4 + [1] * (T + 30)

    def add(name, item, cfg, en_, tr, want):
        pc, pd, dn = tr
        out.append((name, item, cfg, list(en_), list(dn), list(pc), list(pd), want))

    add("W6a latency 4, prediv 1", "4.1", base, en, M.reading(base, en, ver, lat=4), ("clean", "viol"))
    c5 = dict(base, prediv=5, len=1, reps=0)
    en5 = [0] * 4 + [1] * (M.total_cycles(c5) + 30)
    add("W6a2 latency 6 = one half period, prediv 5", "4.1", c5, en5,
        M.reading(c5, en5, ver, lat=6), ("clean", "viol"))
    add("W6k first half period lengthened by 3", "4.1", base, en, M.reading(base, en, ver, lat=3),
        ("clean", "viol"))
    enf = [0] * 4 + [1] * 9 + [0] * 20
    add("W6d pattern continues 4 cycles after disable", "4.2", base, enf,
        M.reading(base, enf, ver, dis_lat=4), ("clean", "viol"))
    add("W6d2 pattern continues 5 cycles after disable", "4.2", base, enf,
        M.reading(base, enf, ver, dis_lat=5), ("clean", "viol"))
    add("W6b done 12 cycles after the first END cycle", "4.3", base, en,
        M.reading(base, en, ver, done_delta=12), ("clean", ("req", "REQ-14")))
    cs = dict(base, inact_pcl=1, inact_pda=1)
    ens = [0] * 6 + [1] * (T + 12)
    pc, pd, dn = M.reading(cs, ens, ver)
    for t in range(3):
        pc[t], pd[t] = 0, 0
    add("W6e pins reach the inactive levels at line 3", "4.4", cs, ens, (pc, pd, dn),
        ("clean", ("req", "REQ-08")))
    cc1 = dict(base, inact_pcl=1, inact_pda=1)
    add("W6c one further cycle of pattern before the inactive levels", "4.5", cc1, en,
        M.reading(cc1, en, ver, end_late=1), ("clean", ("req", "REQ-07")))
    add("W6f pda one cycle after the pcl edge", "4.6", base, en, M.reading(base, en, ver, pda_lag=1),
        ("clean", ("req", "REQ-03")))
    cj = dict(base, polarity=1, inact_pcl=0)
    add("W6j latency cycles show pcl = polarity", "4.7", cj, en,
        M.reading(cj, en, ver, lat=2, wait_pcl="fsm"), ("clean", "viol"))
    pc, pd, dn = M.reading(base, enf, ver)
    for t in range(20, len(enf)):
        dn[t] = 1
    add("W6i done rises after a halted pattern", "4.8", base, enf, (pc, pd, dn),
        ("clean", ("req", "REQ-13")))
    add("W6g done in the last active cycle", "4.9", base, en, M.reading(base, en, ver, done_delta=-1),
        ("clean", ("req", "REQ-13")))
    add("W6g2 done two cycles early", "4.9", base, en, M.reading(base, en, ver, done_delta=-2),
        (("req", "REQ-13"), ("req", "REQ-13")))
    cl = dict(base, prediv=256)
    rng = random.Random(5)
    add("W6l prediv = 256", "4.10", cl, en,
        ([rng.getrandbits(1) for _ in en], [rng.getrandbits(1) for _ in en], [0] * len(en)),
        ("oob", "oob"))
    return out


def rand_cfg(rng: random.Random, pw: int) -> dict:
    while True:
        cfg = dict(prediv=rng.choice([0, 0, 1, 1, 2, 3, 5, 7]),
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
        n = E + p["DEPTH"] + T + p["DONE_MAX"] + p["END_MAX"] + tail
        F = None
    elif kind < 0.8:                     # disabled in mid-pattern
        F = E + 1 + rng.randrange(0, T + p["LAT_MAX"])
        n = F + 8 + tail
    else:                                # disabled around or after completion
        F = E + T + rng.randrange(0, p["LAT_MAX"] + p["DONE_MAX"] + 6)
        n = F + 8 + tail
    en = [1 if (t >= E and (F is None or t < F)) else 0 for t in range(n)]
    return en, E, F


def legal(rng: random.Random, cfg: dict, en, E, F, ver: str, p: dict):
    """One admissible reading drawn at random; returns (pcl, pda, done, description)."""
    eg = ver != "master"
    if p["STRICT"]:
        kw = dict(lat=p["LAT_DEF"], dis_lat=p["DIS_DEF"])
        pc, pd, dn = M.reading(cfg, en, ver, **kw)
        for t in range(min(p["SETTLE"], E)):
            pc[t], pd[t] = rng.getrandbits(1), rng.getrandbits(1)
        return pc, pd, dn, kw
    lat_eff = max(p["LAT_MAX"], cfg["prediv"] + 1)
    hi = p["DEPTH"] + 4 if p["LAT_OPEN"] else lat_eff
    lat = rng.choice([rng.randrange(p["LAT_MIN"], min(hi, 4) + 1), rng.randrange(p["LAT_MIN"], hi + 1)])
    sel = lambda both: rng.choice(["reg", "fsm"]) if both else "reg"
    kw = dict(lat=lat, idle_pcl=sel(True), idle_pda=sel(eg), end_pcl=sel(eg), end_pda=sel(eg),
              wait_pcl=sel(True), dis_lat=rng.choice([0, 1, 1, 2, 3, rng.randrange(0, 9)]),
              end_late=rng.randrange(0, p["END_MAX"] + 1), pda_lag=rng.randrange(0, p["PDA_LAG"] + 1))
    hi_d = (p["DEPTH"] - lat + p["DONE_MAX"]) if p["DONE_MAX"] > 0 else rng.choice([0, 3, 10 ** 6])
    kw["done_delta"] = rng.randrange(-p["DONE_EARLY"], max(hi_d, -p["DONE_EARLY"]) + 1)
    pc, pd, dn = M.reading(cfg, en, ver, **kw)
    if E > 1 and rng.random() < 0.5:                 # one settling change per pin before enable
        for pins in (pc, pd):
            v, s = rng.getrandbits(1), rng.randrange(0, E)
            for t in range(s):
                pins[t] = v
        kw["settle"] = True
    kw["tracked"] = lat <= p["DEPTH"]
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


def compare(r, rows):
    """First disagreement between the Python result and the SV rows, or None."""
    for t, row in enumerate(rows):
        py = (*r.exp[t], r.spec[t], r.req[t], int(r.sid[t] != 0), r.sid[t], int(r.cfg_oob), r.hyp_oob[t])
        if row != py:
            return f"cycle {t}: SV {row} != PY {py}"
    return None


def outcome_ok(r, want) -> bool:
    if want == "clean":
        return r.first_viol is None and not r.cfg_oob and not r.late
    if want == "viol":
        return r.first_viol is not None and not r.late
    if want == "oob":
        return r.cfg_oob and r.first_viol is None and not r.late and not r.sid[-1] and not any(e[0] for e in r.exp)
    if want == "hyp_oob":
        return r.late and r.first_viol is None and not r.cfg_oob and not r.exp[-1][0]
    return r.first_viol is not None and want[1] in r.req_ids


def build_reset_tb(tmp: str, ver: str) -> str:
    dv = M.VERSIONS[ver]
    exe = os.path.join(tmp, f"sim_reset_{dv}.vvp")
    stim, out = os.path.join(tmp, "stim_rst.txt"), os.path.join(tmp, "out_rst.txt")
    tb = os.path.join(tmp, "tb_rst.sv")
    with open(tb, "w") as f:
        f.write(TB_RESET)
    cmd = ["iverilog", "-g2012", "-o", exe, f"-DSTIM=\"{stim}\"", f"-DOUT=\"{out}\"", f"-Ptb.DOC_VERSION={dv}"]
    cp = subprocess.run(cmd + [tb, SV], capture_output=True, text=True)
    if cp.returncode or cp.stderr.strip():
        print(cp.stdout, cp.stderr)
        raise SystemExit("iverilog failed (reset tb)")
    return exe


def run_reset_sim(tmp: str, exe: str, tests: list) -> list:
    stim, out = os.path.join(tmp, "stim_rst.txt"), os.path.join(tmp, "out_rst.txt")
    with open(stim, "w") as f:
        f.write(f"{len(tests)}\n")
        for cfg, rst, en, dn, pc, pd in tests:
            f.write(f"{len(en)} {cfg['prediv']:x} {cfg['len']} {cfg['reps']} {cfg['data']:x} "
                    f"{cfg['polarity']} {cfg['inact_pcl']} {cfg['inact_pda']}\n")
            f.writelines(f"{rst[t]} {en[t]} {dn[t]} {pc[t]} {pd[t]}\n" for t in range(len(en)))
    subprocess.run(["vvp", "-n", exe], check=True, stdout=subprocess.DEVNULL)
    res, it = [], iter(open(out).read().split("\n"))
    for cfg, rst, en, *_ in tests:
        res.append([tuple(int(x) for x in next(it).split()) for _ in en])
    return res


def run_edge_cases(tmp: str) -> int:
    """Deterministic edge cases: period 1 (prediv=0), max period (prediv=7), back-to-back starts/slot reuse,
    hypothesis overflow (>12 live starts must flag hyp_oob and refuse loudly, never silently accept), and mid-pattern reset."""
    bad = 0
    print("== 2b. deterministic edge cases (period 1, max period, back-to-back, >12 hyp_oob, mid-pattern reset) ==")
    for ver in ("master", "earlgrey"):
        cases = []

        def add(name, cfg, en, dn, pc, pd, want):
            cases.append((name, cfg, list(en), list(dn), list(pc), list(pd), want))

        # 1. Period 1 (half-period N=1, prediv=0): min pattern (len=0, reps=0, T=2) + slow-clock (k=2) on len=3
        c_p1 = dict(prediv=0, len=0, reps=0, data=0, polarity=0, inact_pcl=0, inact_pda=0)
        en_p1 = [0] * 3 + [1] * 16
        pc, pd, dn = M.reading(c_p1, en_p1, ver, lat=1)
        add("period1_min_legal", c_p1, en_p1, dn, pc, pd, "clean")
        c_p1_slow = dict(prediv=0, len=3, reps=0, data=0x5, polarity=1, inact_pcl=0, inact_pda=0)
        en_s = [0] * 4 + [1] * 40
        pc, pd, dn = M.reading(dict(c_p1_slow, prediv=1), en_s, ver, lat=1)
        add("period1_slow_clock", c_p1_slow, en_s, dn, pc, pd, "viol")

        # 2. Max period (prediv=7, half-period N=8, full period 16) + cfg_oob at prediv=8
        c_max = dict(prediv=7, len=3, reps=0, data=0xA, polarity=1, inact_pcl=0, inact_pda=0)
        en_m = [0] * 4 + [1] * (M.total_cycles(c_max) + 20)
        pc, pd, dn = M.reading(c_max, en_m, ver, lat=1)
        add("max_period_legal", c_max, en_m, dn, pc, pd, "clean")
        c_max_slow = dict(c_max, prediv=15)
        en_ms = [0] * 4 + [1] * (M.total_cycles(c_max_slow) + 20)
        pc, pd, dn = M.reading(c_max_slow, en_ms, ver, lat=1)
        add("max_period_slow_clock", c_max, en_ms, dn, pc, pd, "viol")
        c_oob = dict(c_max, prediv=8)
        add("max_period_plus1_cfg_oob", c_oob, en_m, [0] * len(en_m), [0] * len(en_m), [0] * len(en_m), "oob")

        # 3. Back-to-back starts: (a) enable falls for 1 cycle then rises again (X-02); (b) late start reusing freed slots (lat=18)
        c_b2b = dict(prediv=0, len=3, reps=0, data=0xA, polarity=1, inact_pcl=0, inact_pda=0)
        en_b2b = [0, 0, 0, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1]
        pc, pd, dn = M.reading(c_b2b, [0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0], ver, lat=1)
        for t in range(8, len(en_b2b)):
            pc[t] ^= 1; pd[t] ^= 1
        add("back_to_back_reenable_x02", c_b2b, en_b2b, dn, pc, pd, "clean")
        en_l18 = [0] * 4 + [1] * 45
        pc, pd, dn = M.reading(c_b2b, en_l18, ver, lat=18)
        add("back_to_back_slot_reuse_lat18", c_b2b, en_l18, dn, pc, pd, "clean")

        # 4. >12 live hypotheses overflow & boundary regressions
        c_ov = dict(prediv=0, len=15, reps=0, data=0, polarity=1, inact_pcl=0, inact_pda=0)
        en_ov = [0] * 4 + [1] * 30
        dn_ov = [0] * len(en_ov)
        # 4a. Exactly 12 live starts (L=0,2,...,22) + dead-at-birth E+23 (pcl=0) + violation at E+24 -> MUST report viol, not hyp_oob
        pc_12 = [0] * 4 + [1, 0] * 12 + [1, 0] * 3
        pd_12 = [0] * 4 + [0] * 24 + [1] * 6
        add("hyp_12_no_premature_drop", c_ov, en_ov, dn_ov, pc_12, pd_12, "viol")
        # 4b. 13 live starts (L=0,2,...,24, L=24 dropped) + violation at E+26 -> MUST flag hyp_oob=1 (never silent accept!)
        pc_13 = [0] * 4 + [1, 0] * 13 + [1, 0] * 2
        pd_13 = [0] * 4 + [0] * 26 + [1] * 4
        add("hyp_13_overflow_flags_hyp_oob", c_ov, en_ov, dn_ov, pc_13, pd_13, "hyp_oob")
        # 4c. Legal default-latency RTL trace on data=0, len=15, pol=1, inact_pcl=0 -> stays accepted (L=1 survives)
        en_leg = [0] * 4 + [1] * 48
        pc_l, pd_l, dn_l = M.reading(c_ov, en_leg, ver, lat=1)
        add("hyp_13_legal_lat1_accepted", c_ov, en_leg, dn_l, pc_l, pd_l, "clean")
        # 4d. Legal lat=24 earlgrey trace with alternating wait + pda_lag=1 -> hyp_oob=1, never false REQ-13
        if ver == "earlgrey":
            c_e24 = dict(prediv=0, len=31, reps=0, data=(1 << 16), polarity=1, inact_pcl=0, inact_pda=1)
            en_e24 = [0] * 4 + [1] * 110
            pc_e, pd_e, dn_e = M.reading(c_e24, en_e24, ver, lat=24, pda_lag=1)
            for i in range(24):
                pc_e[4 + i], pd_e[4 + i] = 1 - (i % 2), 0
            add("hyp_overflow_no_false_req13", c_e24, en_e24, dn_e, pc_e, pd_e, "hyp_oob")

        exe = build(tmp, dict(DOC_VERSION=M.VERSIONS[ver]))
        sv = run_sim(tmp, exe, [x[1:6] for x in cases])
        for (name, cfg, en, dn, pc, pd, want), rows in zip(cases, sv):
            r = M.judge(cfg, en, dn, pc, pd, ver)
            err = compare(r, rows)
            ok = err is None and outcome_ok(r, want)
            if ok and want in ("oob", "hyp_oob"):
                # judge_trace must refuse loudly on cfg_oob / hyp_oob, never silently return ([], ...)
                try:
                    M.judge_trace(type("Tr", (), dict(cfg=cfg, enable=en, intr_done=dn, pcl=pc, pda=pd))(), ver)
                    ok, err = False, "judge_trace silently accepted " + want
                except M.OracleOutOfBoundsError:
                    pass
            bad += not ok
            print(f"{'PASS' if ok else 'FAIL'} [{ver:8s}] edge {name}: spec={r.spec[-1]} req={r.req_ids} oob={r.cfg_oob} hyp_oob={r.late}"
                  + ("" if ok else f"  ({err})"))

        # 5. Mid-pattern reset (X-08): dirty active/late-slot, dirty viol_q, and dirty hyp_oob -> rst_n=0 -> fresh trace
        exe_r = build_reset_tb(tmp, ver)
        rst_cases = []
        # 5a. Dirty late slot (lat=16 active), reset mid-pattern, then fresh legal trace
        c_r1 = dict(prediv=1, len=3, reps=0, data=0xA, polarity=1, inact_pcl=0, inact_pda=0)
        en_pre = [0] * 3 + [1] * 24
        pc_pre, pd_pre, dn_pre = M.reading(c_r1, en_pre, ver, lat=16)
        en_post = [0] * 4 + [1] * (M.total_cycles(c_r1) + 12)
        pc_post, pd_post, dn_post = M.reading(c_r1, en_post, ver, lat=1)
        rst_cases.append(("reset_mid_late_slot_to_legal", c_r1,
                          [1] * len(en_pre) + [0, 0] + [1] * len(en_post),
                          en_pre + [0, 0] + en_post, dn_pre + [0, 0] + dn_post,
                          pc_pre + [0, 0] + pc_post, pd_pre + [0, 0] + pd_post,
                          len(en_pre) + 2, (en_post, dn_post, pc_post, pd_post), "clean"))
        # 5b. Dirty viol_q=1, reset mid-trace, then fresh legal trace
        pc_v = list(pc_post); pd_v = list(pd_post)
        pc_v[6] ^= 1; pd_v[6] ^= 1
        rst_cases.append(("reset_after_viol_to_legal", c_r1,
                          [1] * len(en_post) + [0] + [1] * len(en_post),
                          en_post + [0] + en_post, dn_post + [0] + dn_post,
                          pc_v + [0] + pc_post, pd_v + [0] + pd_post,
                          len(en_post) + 1, (en_post, dn_post, pc_post, pd_post), "clean"))
        # 5c. Dirty hyp_oob=1, reset mid-trace, then fresh violation (pda=1 at cycle 10) -> must report viol, not hyp_oob
        en_post_v = [0] * 4 + [1] * 16
        pc_pv, pd_pv, dn_pv = M.reading(c_ov, en_post_v, ver, lat=1)
        pd_pv[10] = 1
        rst_cases.append(("reset_after_hyp_oob_to_viol", c_ov,
                          [1] * len(en_ov) + [0] + [1] * len(en_post_v),
                          en_ov + [0] + en_post_v, dn_ov + [0] + dn_pv,
                          pc_13 + [0] + pc_pv, pd_13 + [0] + pd_pv,
                          len(en_ov) + 1, (en_post_v, dn_pv, pc_pv, pd_pv), "viol"))
        sv_r = run_reset_sim(tmp, exe_r, [x[1:7] for x in rst_cases])
        for (name, cfg, _rst, _en, _dn, _pc, _pd, off, post, want), rows in zip(rst_cases, sv_r):
            r = M.judge(cfg, *post, ver)
            err = compare(r, rows[off:])
            ok = err is None and outcome_ok(r, want)
            bad += not ok
            print(f"{'PASS' if ok else 'FAIL'} [{ver:8s}] edge {name}: post spec={r.spec[-1]} req={r.req_ids} hyp_oob={r.late}"
                  + ("" if ok else f"  ({err})"))
    return bad


def run_probes(tmp: str) -> int:
    bad = 0
    print("== 2. audit probes (default parameters / STRICT = 1) ==")
    for ver in ("master", "earlgrey"):
        pr = probes(ver)
        res = {}
        for strict in (0, 1):
            pset = dict(STRICT=1) if strict else {}
            exe = build(tmp, dict(pset, DOC_VERSION=M.VERSIONS[ver]))
            sv = run_sim(tmp, exe, [x[2:7] for x in pr])
            for (name, item, cfg, en, dn, pc, pd, want), rows in zip(pr, sv):
                r = M.judge(cfg, en, dn, pc, pd, ver, **pset)
                err = compare(r, rows)
                ok = err is None and outcome_ok(r, want[strict])
                res.setdefault(name, []).append((ok, r, item, err))
        for name, lst in res.items():
            ok = all(x[0] for x in lst)
            bad += not ok
            d, s = lst[0][1], lst[1][1]
            desc = lambda r: ("cfg_oob" if r.cfg_oob else
                              (f"{','.join(r.req_ids)}@{r.first_viol}" if r.first_viol is not None
                               else "clean " + ",".join(r.silent_ids)))
            print(f"{'PASS' if ok else 'FAIL'} [{ver:8s}] {lst[0][2]:5s} {name}: default {desc(d)}"
                  f" | STRICT {desc(s)}" + ("" if ok else f"  {[x[3] for x in lst]}"))
    return bad


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=120)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    if shutil.which("iverilog") is None:
        raise SystemExit("iverilog not found")
    print("== 1. documentation self-test ==")
    if M._selftest():
        return 1
    rng = random.Random(args.seed)
    tmp = tempfile.mkdtemp(prefix="pattgen_equiv_")
    bad = run_probes(tmp)
    bad += run_edge_cases(tmp)
    cov_req, cov_sid = set(), set()
    total = 0
    print("== 3/4. SV vs Python ==")
    for pset in PARAM_SETS:
        for ver in ("master", "earlgrey"):
            p = M._params(pset)
            exe = build(tmp, dict(pset, DOC_VERSION=M.VERSIONS[ver]))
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
                for want_det in (1, 0):
                    cand = [(t, k) for t in range(n) for k in (0, 1) if r0.det[t][k] == want_det]
                    if cand and r0.first_viol is None:
                        t, k = rng.choice(cand)
                        pc2, pd2 = list(pc), list(pd)
                        (pc2 if k == 0 else pd2)[t] ^= 1
                        add("FLIP" if want_det else "FLIPDC", cfg, en, dn, pc2, pd2,
                            ("viol_at", t) if want_det else None)
                if E > 0:
                    t = rng.randrange(0, E)
                    dn2 = list(dn)
                    dn2[t] = 1
                    add("DONE_EARLY", cfg, en, dn2, pc, pd, ("req_at", "REQ-13", t))
                T = M.total_cycles(cfg)
                t_dead = E + p["DEPTH"] + T + p["DONE_MAX"]
                if (p["DONE_MAX"] > 0 and not p["STRICT"] and kw.get("tracked", True)
                        and (F is None or F > t_dead) and t_dead < n):
                    add("DONE_LATE", cfg, en, [0] * n, pc, pd, ("req_at", "REQ-14", t_dead))
                add("RANDOM", cfg, en, [int(rng.random() < 0.1) for _ in en],
                    [rng.getrandbits(1) for _ in en], [rng.getrandbits(1) for _ in en])
                pc2, pd2, dn2 = list(pc), list(pd), list(dn)
                s = rng.randrange(n)
                for t in range(s, min(n, s + rng.randrange(1, 6))):
                    pc2[t], pd2[t] = rng.getrandbits(1), rng.getrandbits(1)
                    dn2[t] ^= int(rng.random() < 0.2)
                add("NOISE", cfg, en, dn2, pc2, pd2)
                pcb, pdb, dnb, _ = legal(rng, cfg, en, E, F, ver, p)
                s = rng.randrange(n)
                add("MIX", cfg, en, dn[:s] + dnb[s:], pc[:s] + pcb[s:], pd[:s] + pdb[s:])
                if F is not None:
                    x = rng.randrange(F + 1, n + 1)
                    en2 = (en + [0] * (x - n))[:x] + [1] * 6
                    m = len(en2)
                    add("EXCL_REEN", cfg, en2, (dn + [dn[-1]] * m)[:x] + [rng.getrandbits(1) for _ in range(m - x)],
                        (pc + [pc[-1]] * m)[:x] + [rng.getrandbits(1) for _ in range(m - x)],
                        (pd + [pd[-1]] * m)[:x] + [rng.getrandbits(1) for _ in range(m - x)], ("excl", x))
                k = rng.choice((2, 3))
                slow = dict(cfg, prediv=k * (cfg["prediv"] + 1) - 1)
                n_s = E + 2 * (slow["prediv"] + 1) * (cfg["len"] + 1) * (cfg["reps"] + 1) + p["DEPTH"] + 24
                en_s = [0] * E + [1] * (n_s - E)
                pcs, pds, dns = M.reading(slow, en_s, ver, lat=p["LAT_DEF"])
                add("SLOW", cfg, en_s, dns, pcs, pds)
                if p["PREDIV_W"] < 32 and rng.random() < 0.3:
                    cfg2 = dict(cfg, prediv=cfg["prediv"] | (1 << rng.randrange(p["PREDIV_W"], 32)))
                    add("EXCL_PREDIV", cfg2, en, [rng.getrandbits(1) for _ in en],
                        [rng.getrandbits(1) for _ in en], [rng.getrandbits(1) for _ in en], ("oob",))

            sv = run_sim(tmp, exe, tests)
            stat = {}
            for (cfg, en, dn, pc, pd), (kind, want), rows in zip(tests, meta, sv):
                r = M.judge(cfg, en, dn, pc, pd, ver, **pset)
                st = stat.setdefault(kind, [0, 0, 0])      # traces, spec violations, failures
                st[0] += 1
                st[1] += r.spec[-1]
                total += 1
                cov_req.update(r.req_ids)
                cov_sid.update(r.silent_ids)
                err = compare(r, rows)
                if err is None and want is not None:
                    fv = r.first_viol
                    if want[0] == "clean" and (fv is not None or r.late):
                        err = f"legal reading {want[1]} rejected/oob at {fv}: req={r.req_ids} hyp_oob={r.late}"
                    elif want[0] == "viol_at" and fv != want[1]:
                        err = f"flip at {want[1]} gave first violation {fv}"
                    elif want[0] == "req_at" and not (fv == want[2] and want[1] in r.req_ids):
                        err = f"expected {want[1]} at {want[2]}, got {r.req_ids} at {fv}"
                    elif want[0] == "excl" and any(r.spec[t] != r.spec[want[1] - 1] or r.exp[t][0]
                                                   or r.sid[t] != r.sid[want[1] - 1]
                                                   for t in range(want[1], len(en))):
                        err = "verdict changed after re-enable"
                    elif want[0] == "oob" and not outcome_ok(r, "oob"):
                        err = "verdict produced for unsupported prediv"
                if err:
                    st[2] += 1
                    bad += 1
                    if bad <= 10:
                        print(f"  FAIL {kind} {ver} {pset} cfg={cfg} en={''.join(map(str, en))}: {err}")
            line = ", ".join(f"{k} {v[0]} (viol {v[1]}, fail {v[2]})" for k, v in sorted(stat.items()))
            print(f"[{ver:8s}] {pset or 'default'}\n    {line}")
    shutil.rmtree(tmp, ignore_errors=True)
    print("traces:", total)
    print("REQ ids observed:   ", " ".join(sorted(cov_req)))
    print("silent ids observed:", " ".join(sorted(cov_sid)))
    print("EQUIV OK" if not bad else f"EQUIV FAILED ({bad})")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
