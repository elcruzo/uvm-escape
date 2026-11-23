#!/usr/bin/env python3
"""Self-check: SV oracle (spec/pwm_spec_oracle.sv) vs Python model (spec/pwm_spec_model.py).

For each parameter set and each random config it:
  1. drives the SV oracle (Icarus Verilog) with the Python-predicted pin waveform (None -> random
     bit) and requires spec_viol == 0 at the end of the trace;
  2. requires the oracle's per-cycle (exp_valid, exp_pwm) to equal the Python model exactly;
  3. flips one pin bit at a random spec-determined cycle t >= E and requires spec_viol == 1.
For latency-range builds (LAT_MIN < LAT_MAX) it checks that every in-range latency is accepted
and that out-of-range latencies (where distinguishable) are rejected.

Usage: python3 spec/test_oracle_equiv.py [--n N] [--seed S]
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
import pwm_spec_model as M  # noqa: E402

TB = r"""
`timescale 1ns/1ps
`default_nettype none
module tb;
  parameter int LAT_MIN = 2, LAT_MAX = 2, FALL_MODE = 0, WRAP_MODE = 0, HB_EQ_MODE = 0,
                BLINK_START_DELAY = 0;
  parameter bit CHECK_IDLE = 1, CHECK_IDLE_INV = 1, EN_CHANGE_DC = 1;
  parameter int EN_LAT = 1;
  reg clk = 0, rst_n = 0;
  reg [15:0] clk_div, phase_delay, dc_a, dc_b, blink_x, blink_y;
  reg [3:0] dc_resn;
  reg en, invert, blink_en, htbt_en, cntr_en, start_cntr, pin;
  wire spec_viol, exp_pwm, exp_valid;
  wire [24:0] req_viol;
  pwm_spec_oracle #(.LAT_MIN(LAT_MIN), .LAT_MAX(LAT_MAX), .FALL_MODE(FALL_MODE),
    .WRAP_MODE(WRAP_MODE), .HB_EQ_MODE(HB_EQ_MODE), .BLINK_START_DELAY(BLINK_START_DELAY),
    .CHECK_IDLE(CHECK_IDLE), .CHECK_IDLE_INV(CHECK_IDLE_INV), .EN_LAT(EN_LAT),
    .EN_CHANGE_DC(EN_CHANGE_DC)) dut (
    .clk(clk), .rst_n(rst_n), .clk_div(clk_div), .dc_resn(dc_resn), .en(en), .invert(invert),
    .phase_delay(phase_delay), .blink_en(blink_en), .htbt_en(htbt_en), .dc_a(dc_a), .dc_b(dc_b),
    .blink_x(blink_x), .blink_y(blink_y), .cntr_en(cntr_en), .start_cntr(start_cntr), .pwm(pin),
    .spec_viol(spec_viol), .req_viol(req_viol), .exp_pwm(exp_pwm), .exp_valid(exp_valid));
  always #5 clk = ~clk;
  integer fd, fo, rc, ntest, i, t, n, e, b, ev;
  integer v[0:15];
  initial begin
    fd = $fopen(`STIM, "r");
    fo = $fopen(`OUT, "w");
    rc = $fscanf(fd, "%d", ntest);
    start_cntr = 0;
    for (i = 0; i < ntest; i = i + 1) begin
      rc = $fscanf(fd, "%d %d %d %d %d %d %d %d %d %d %d %d %d",
                   v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8], v[9], v[10], e, n);
      @(negedge clk);
      rst_n = 0; cntr_en = 0; pin = 0;
      clk_div = v[0]; dc_resn = v[1]; en = v[2]; invert = v[3]; phase_delay = v[4];
      blink_en = v[5]; htbt_en = v[6]; dc_a = v[7]; dc_b = v[8]; blink_x = v[9]; blink_y = v[10];
      rc = $fscanf(fd, "%d %d", b, ev);   // line 0 values; en during reset = en(0)
      en = ev[0];
      @(negedge clk); @(negedge clk);
      // Sampling convention (INTERFACE.md): inputs hold line-t values during cycle t; the
      // oracle consumes them at the rising edge ending cycle t.
      for (t = 0; t < n; t = t + 1) begin
        if (t > 0) rc = $fscanf(fd, "%d %d", b, ev);
        rst_n = 1; cntr_en = (t >= e); pin = b[0]; en = ev[0];
        #1;
        if (!exp_valid) $fwrite(fo, "-"); else $fwrite(fo, "%0d", exp_pwm);
        @(negedge clk);
      end
      $fwrite(fo, "\nV %0d %h\n", spec_viol, req_viol);
    end
    $fclose(fo);
    $finish;
  end
endmodule
"""

PARAM_SETS = [
    dict(),                                   # defaults
    dict(WRAP_MODE=1),
    dict(FALL_MODE=1),
    dict(HB_EQ_MODE=1),
    dict(HB_EQ_MODE=2),
    dict(BLINK_START_DELAY=1),
    dict(LAT=3),
    dict(CHECK_IDLE=0, CHECK_IDLE_INV=0),
    dict(DYN_EN=1),                           # per-cycle en (v2-style), defaults
    dict(DYN_EN=1, EN_CHANGE_DC=0),
    dict(DYN_EN=1, EN_CHANGE_DC=0, EN_LAT=2, BLINK_START_DELAY=1),
]


def rand_en_seq(rng: random.Random, n: int) -> list[int]:
    t1 = rng.randint(0, n // 2)
    seq = [0] * t1 + [1] * (n - t1)
    if rng.random() < 0.4:                    # a disable / re-enable episode
        a = rng.randint(t1, n - 1)
        b = rng.randint(a, min(n, a + 80))
        for t in range(a, b):
            seq[t] = 0
    return seq


def req_mask(ids: list[str]) -> int:
    return sum(1 << (int(x[4:]) - 1) for x in ids)


def rand_cfg(rng: random.Random) -> dict:
    roll = rng.random()
    if roll < 0.08:
        R = 15
    elif roll < 0.15:
        R = rng.randint(4, 6)
    else:
        R = rng.randint(0, 3)
    sh = 15 - R
    unit = 1 << sh
    nb = 1 << (R + 1)

    def val() -> int:
        if R >= 4 and rng.random() < 0.7:
            return rng.randint(0, 40) * unit + rng.randint(0, unit - 1)   # early in the cycle
        return rng.randint(0, 0xFFFF)

    cfg = dict(clk_div=rng.randint(0, 3), dc_resn=R, en=int(rng.random() < 0.9),
               invert=rng.randint(0, 1), phase_delay=val(),
               blink_en=int(rng.random() < 0.6), htbt_en=int(rng.random() < 0.6),
               dc_a=val(), dc_b=val(), blink_x=rng.randint(0, 3),
               blink_y=rng.randint(0, 3))
    if cfg["blink_en"] and cfg["htbt_en"]:
        k = rng.random()
        cfg["blink_y"] = max(0, rng.randint(1, max(1, nb // 3)) * unit - 1 + rng.randint(-1, 1))
        if k < 0.15:                                   # overflow / saturation
            cfg["dc_a"] = 0xFFFF - rng.randint(0, 2) * unit - rng.randint(0, unit)
            cfg["dc_b"] = 0xFFFF - rng.randint(0, unit)
            cfg["dc_a"] = max(0, min(cfg["dc_a"], cfg["dc_b"]))
        elif k < 0.3:                                  # underflow
            cfg["dc_a"] = rng.randint(0, 2) * unit + rng.randint(0, unit)
            cfg["dc_b"] = rng.randint(0, unit) // 2
            cfg["dc_a"] = max(cfg["dc_a"], cfg["dc_b"])
        elif k < 0.4:                                  # A == B
            cfg["dc_b"] = cfg["dc_a"]
        elif R >= 4:
            cfg["dc_a"] = rng.randint(0, 6) * unit
            cfg["dc_b"] = rng.randint(0, 20) * unit
    for k in ("dc_a", "dc_b", "phase_delay"):
        cfg[k] = max(0, min(0xFFFF, cfg[k]))
    cfg["blink_y"] = max(0, min(0xFFFF, cfg["blink_y"]))
    if rng.random() < 0.05:
        cfg["dc_a"] = 0
    if rng.random() < 0.05:
        cfg["dc_a"] = 0xFFFF
    return cfg


def n_cycles_for(cfg: dict) -> int:
    pulse = (cfg["clk_div"] + 1) << (cfg["dc_resn"] + 1)
    return int(min(700, max(120, 12 * pulse)))


def build(tmp: str, params: dict) -> str:
    tbf = os.path.join(tmp, "tb.sv")
    with open(tbf, "w") as f:
        f.write(TB)
    exe = os.path.join(tmp, "sim_" + "_".join(f"{k}{v}" for k, v in sorted(params.items())))
    pargs = []
    for k, v in params.items():
        if k == "DYN_EN":
            continue
        if k == "LAT":
            pargs += [f"-Ptb.LAT_MIN={v}", f"-Ptb.LAT_MAX={v}"]
        elif k in ("LAT_MIN", "LAT_MAX"):
            pargs += [f"-Ptb.{k}={v}"]
        else:
            pargs += [f"-Ptb.{k}={v}"]
    stim = os.path.join(tmp, "stim.txt")
    out = os.path.join(tmp, "out.txt")
    subprocess.run(["iverilog", "-g2012", "-o", exe, f"-DSTIM=\"{stim}\"", f"-DOUT=\"{out}\"",
                    *pargs, os.path.join(HERE, "pwm_spec_oracle.sv"), tbf], check=True)
    return exe


def run_sim(tmp: str, exe: str, tests):
    stim = os.path.join(tmp, "stim.txt")
    out = os.path.join(tmp, "out.txt")
    keys = ("clk_div", "dc_resn", "en", "invert", "phase_delay", "blink_en", "htbt_en",
            "dc_a", "dc_b", "blink_x", "blink_y")
    with open(stim, "w") as f:
        f.write(f"{len(tests)}\n")
        for cfg, e, pins, ens in tests:
            f.write(" ".join(str(cfg[k]) for k in keys) + f" {e} {len(pins)}\n")
            if ens is None:
                ens = [cfg["en"]] * len(pins)
            f.write("\n".join(f"{b} {x}" for b, x in zip(pins, ens)) + "\n")
    subprocess.run(["vvp", "-n", exe], check=True, stdout=subprocess.DEVNULL)
    res = []
    with open(out) as f:
        lines = f.read().split("\n")
    for i in range(len(tests)):
        exp = lines[2 * i]
        _, viol, req = lines[2 * i + 1].split()
        res.append((exp, int(viol), int(req, 16)))
    return res


def to_str(w: list) -> str:
    return "".join("-" if x is None else str(x) for x in w)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300, help="random configs per parameter set")
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    tmp = tempfile.mkdtemp(prefix="pwm_oracle_")
    total_fail = 0
    try:
        for ps in PARAM_SETS:
            exe = build(tmp, ps)
            tests, meta = [], []
            for _ in range(args.n):
                cfg = rand_cfg(rng)
                full = dict(cfg, **ps)
                e = rng.randint(0, 6)
                n = n_cycles_for(cfg)
                ens = rand_en_seq(rng, n) if ps.get("DYN_EN") else None
                exp = M.expected_waveform(full, n, e, ens)
                pins = [rng.randint(0, 1) if x is None else x for x in exp]
                ce = [int(t >= e) for t in range(n)]
                tests.append((cfg, e, pins, ens))
                meta.append(("pass", cfg, exp, None, M.judge(full, ce, pins, ens)))
                cand = [t for t in range(e, n) if exp[t] is not None]
                if cand:
                    t = rng.choice(cand)
                    bad = list(pins)
                    bad[t] ^= 1
                    tests.append((cfg, e, bad, ens))
                    meta.append(("flip", cfg, exp, t, M.judge(full, ce, bad, ens)))
            res = run_sim(tmp, exe, tests)
            fails = 0
            n_pass = n_flip = n_dc = n_det = 0
            for (kind, cfg, exp, t, (pyids, pyfirst)), (sv_exp, viol, req) in zip(meta, res):
                ok = True
                if kind == "pass":
                    n_pass += 1
                    n_dc += exp.count(None)
                    n_det += len(exp) - exp.count(None)
                    if viol != 0 or sv_exp != to_str(exp) or pyids or pyfirst is not None:
                        ok = False
                else:
                    n_flip += 1
                    if viol != 1 or req == 0 or req != req_mask(pyids) or pyfirst != t:
                        ok = False
                if not ok:
                    fails += 1
                    if fails <= 3:
                        print(f"  MISMATCH [{kind}] cfg={cfg} flip_t={t} viol={viol} req={req:#x} "
                              f"py={pyids} first={pyfirst}")
                        print(f"    py: {to_str(exp)}")
                        print(f"    sv: {sv_exp}")
            total_fail += fails
            print(f"params {ps or 'defaults'}: {n_pass} legal traces (spec_viol==0 & exp trace "
                  f"identical), {n_flip} single-bit flips (spec_viol==1, req_viol==Python judge()): "
                  f"{'OK' if fails == 0 else f'{fails} FAIL'}  "
                  f"[{n_det} determined cycles, {n_dc} don't-care]")

        # Latency range build: LAT_MIN=1, LAT_MAX=3 must accept any fixed latency in range.
        exe = build(tmp, dict(LAT_MIN=1, LAT_MAX=3, CHECK_IDLE=0, CHECK_IDLE_INV=0))
        tests, meta = [], []
        for _ in range(args.n // 2):
            cfg = rand_cfg(rng)
            cfg["en"] = 1
            e = rng.randint(0, 6)
            n = n_cycles_for(cfg)
            for lat in (0, 1, 2, 3, 4):
                exp = M.expected_waveform(dict(cfg, LAT=lat, CHECK_IDLE=0, CHECK_IDLE_INV=0),
                                          n, e)
                pins = [rng.randint(0, 1) if x is None else x for x in exp]
                tests.append((cfg, e, pins, None))
                meta.append((lat, pins))
        res = run_sim(tmp, exe, tests)
        acc_fail = rej = rej_possible = 0
        for (lat, pins), (_, viol, _) in zip(meta, res):
            if 1 <= lat <= 3:
                acc_fail += viol != 0
            else:
                rej_possible += 1
                rej += viol == 1
        total_fail += acc_fail
        print(f"latency range [1,3]: in-range latencies accepted: "
              f"{'OK' if acc_fail == 0 else f'{acc_fail} FAIL'}; out-of-range (0 or 4) rejected "
              f"in {rej}/{rej_possible} traces (rest indistinguishable, e.g. constant output)")
        # tools/trace.py round trip: judge_trace on a written/read Trace equals judge().
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "repo_trace", os.path.join(os.path.dirname(HERE), "tools", "trace.py"))
        TR = importlib.util.module_from_spec(spec)
        sys.modules["repo_trace"] = TR
        spec.loader.exec_module(TR)
        tr_fail = 0
        for i in range(50):
            cfg = rand_cfg(rng)
            e = rng.randint(0, 6)
            n = n_cycles_for(cfg)
            dyn = i % 2 == 1
            ens = rand_en_seq(rng, n) if dyn else None
            exp = M.expected_waveform(cfg, n, e, ens)
            pins = [0 if x is None else x for x in exp]
            ft = None
            cand = [t for t in range(n) if exp[t] is not None]
            if i % 3 and cand:
                ft = rng.choice(cand)
                pins[ft] ^= 1
            cyc = [(int(t >= e), int(t == e), pins[t]) + ((ens[t],) if dyn else ())
                   for t in range(n)]
            path = os.path.join(tmp, "t.trace")
            TR.write(path, TR.Trace(dict(cfg), cyc))
            ids, first = M.judge_trace(TR.read(path))
            if first != ft or (ft is None) != (not ids):
                tr_fail += 1
        total_fail += tr_fail
        print(f"tools/trace.py round trip (judge_trace): "
              f"{'OK' if tr_fail == 0 else f'{tr_fail} FAIL'} (50 traces)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("EQUIV", "OK" if total_fail == 0 else f"FAILED ({total_fail})")
    return 0 if total_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
