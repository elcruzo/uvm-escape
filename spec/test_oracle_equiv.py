#!/usr/bin/env python3
"""Self-check of spec/pwm_spec_oracle.sv (Icarus Verilog) against spec/pwm_spec_model.py.

1. Per parameter set and random configuration, the following traces are generated:
   1.1 ACCEPT: for every enabled hypothesis h, a pin trace that follows h's determined values
       (don't-care cycles filled from the default reading or at random). Required: spec_viol == 0.
   1.2 FLIP: an ACCEPT trace with one bit inverted at a cycle the envelope determines.
       Required: spec_viol == 1 with first violating cycle == the flipped cycle.
   1.3 MIX: a trace that follows hypothesis h1 up to the first cycle where h1 and h2 disagree and
       h2 afterwards (matches neither as a whole); the result is counted.
   1.4 RANDOM: a uniformly random pin trace.
2. For every trace, SV and Python must agree on: the per-cycle (exp_valid, exp_pwm) sequence,
   spec_viol, req_viol, silent_viol and silent_id.
3. A tools/trace.py round trip checks judge_trace().

Usage: python3 spec/test_oracle_equiv.py [--n N] [--seed S]
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import random
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pwm_spec_model as M  # noqa: E402

SV_PARAMS = ("LAT_MIN", "LAT_MAX", "FALL_MODE", "EN_LAT", "EN_CHANGE_DC", "HB_DWELL2",
             "ALIGN_FREE_RUN", "CHECK_CFG_STABLE", "STRICT")

TB = r"""
`timescale 1ns/1ps
`default_nettype none
module tb;
  parameter int LAT_MIN = 2, LAT_MAX = 2, FALL_MODE = 0, EN_LAT = 1;
  parameter bit EN_CHANGE_DC = 1, HB_DWELL2 = 1, ALIGN_FREE_RUN = 1, CHECK_CFG_STABLE = 1,
                STRICT = 0;
  reg clk = 0, rst_n = 0;
  reg [15:0] clk_div, phase_delay, dc_a, dc_b, blink_x, blink_y;
  reg [3:0] dc_resn;
  reg en, invert, blink_en, htbt_en, cntr_en, start_cntr, pin;
  wire spec_viol, silent_viol, exp_pwm, exp_valid;
  wire [25:0] req_viol;
  wire [6:0] silent_id;
  pwm_spec_oracle #(.LAT_MIN(LAT_MIN), .LAT_MAX(LAT_MAX), .FALL_MODE(FALL_MODE),
    .EN_LAT(EN_LAT), .EN_CHANGE_DC(EN_CHANGE_DC), .HB_DWELL2(HB_DWELL2),
    .ALIGN_FREE_RUN(ALIGN_FREE_RUN), .CHECK_CFG_STABLE(CHECK_CFG_STABLE), .STRICT(STRICT)) dut (
    .clk(clk), .rst_n(rst_n), .clk_div(clk_div), .dc_resn(dc_resn), .en(en), .invert(invert),
    .phase_delay(phase_delay), .blink_en(blink_en), .htbt_en(htbt_en), .dc_a(dc_a), .dc_b(dc_b),
    .blink_x(blink_x), .blink_y(blink_y), .cntr_en(cntr_en), .start_cntr(start_cntr), .pwm(pin),
    .spec_viol(spec_viol), .req_viol(req_viol), .silent_viol(silent_viol),
    .silent_id(silent_id), .exp_pwm(exp_pwm), .exp_valid(exp_valid));
  always #5 clk = ~clk;
  integer fd, fo, rc, ntest, i, t, n, b, ev, cv;
  integer v[0:15];
  initial begin
    fd = $fopen(`STIM, "r");
    fo = $fopen(`OUT, "w");
    rc = $fscanf(fd, "%d", ntest);
    start_cntr = 0;
    for (i = 0; i < ntest; i = i + 1) begin
      rc = $fscanf(fd, "%d %d %d %d %d %d %d %d %d %d %d %d",
                   v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8], v[9], v[10], n);
      rc = $fscanf(fd, "%d %d %d", cv, b, ev);
      @(negedge clk);
      rst_n = 0; cntr_en = 0; pin = 0; en = ev[0];
      clk_div = v[0]; dc_resn = v[1]; invert = v[3]; phase_delay = v[4];
      blink_en = v[5]; htbt_en = v[6]; dc_a = v[7]; dc_b = v[8]; blink_x = v[9]; blink_y = v[10];
      @(negedge clk); @(negedge clk);
      // INTERFACE.md sampling: line t is applied during cycle t and consumed at its ending edge.
      for (t = 0; t < n; t = t + 1) begin
        if (t > 0) rc = $fscanf(fd, "%d %d %d", cv, b, ev);
        rst_n = 1; cntr_en = cv[0]; pin = b[0]; en = ev[0];
        #1;
        if (!exp_valid) $fwrite(fo, "-"); else $fwrite(fo, "%0d", exp_pwm);
        @(negedge clk);
      end
      $fwrite(fo, "\nV %0d %h %0d %h\n", spec_viol, req_viol, silent_viol, silent_id);
    end
    $fclose(fo);
    $finish;
  end
endmodule
"""

PARAM_SETS = [
    dict(),
    dict(STRICT=1),
    dict(FALL_MODE=1),
    dict(LAT_MIN=3, LAT_MAX=3),
    dict(LAT_MIN=1, LAT_MAX=3),
    dict(HB_DWELL2=0, ALIGN_FREE_RUN=0),
    dict(EN_CHANGE_DC=0, EN_LAT=2),
    dict(CHECK_CFG_STABLE=0),
]
SCENARIOS = ["v1", "dyn_en", "drop"]


def rand_cfg(rng: random.Random) -> dict:
    roll = rng.random()
    R = 15 if roll < 0.06 else (rng.randint(4, 6) if roll < 0.14 else rng.randint(0, 3))
    sh = 15 - R
    unit = 1 << sh
    nb = 1 << (R + 1)

    def val() -> int:
        if R >= 4 and rng.random() < 0.7:
            return rng.randint(0, 40) * unit + rng.randint(0, unit - 1)
        return rng.randint(0, 0xFFFF)

    cfg = dict(clk_div=rng.randint(0, 3), dc_resn=R, en=int(rng.random() < 0.9),
               invert=rng.randint(0, 1), phase_delay=val(),
               blink_en=int(rng.random() < 0.7), htbt_en=int(rng.random() < 0.6),
               dc_a=val(), dc_b=val(), blink_x=rng.randint(0, 3), blink_y=rng.randint(0, 3))
    if cfg["blink_en"] and cfg["htbt_en"]:
        k = rng.random()
        cfg["blink_y"] = max(0, rng.randint(1, max(1, nb // 3)) * unit - 1 + rng.randint(-1, 1))
        if k < 0.15:
            cfg["dc_b"] = 0xFFFF - rng.randint(0, unit)
            cfg["dc_a"] = min(cfg["dc_b"], 0xFFFF - rng.randint(0, 2) * unit - rng.randint(0, unit))
        elif k < 0.3:
            cfg["dc_b"] = rng.randint(0, unit) // 2
            cfg["dc_a"] = max(cfg["dc_b"], rng.randint(0, 2) * unit + rng.randint(0, unit))
        elif k < 0.38:
            cfg["dc_b"] = cfg["dc_a"]
        elif R >= 4:
            cfg["dc_a"] = rng.randint(0, 6) * unit
            cfg["dc_b"] = rng.randint(0, 20) * unit
    for key in ("dc_a", "dc_b", "phase_delay", "blink_y"):
        cfg[key] = max(0, min(0xFFFF, cfg[key]))
    if rng.random() < 0.05:
        cfg["dc_a"] = 0
    if rng.random() < 0.05:
        cfg["dc_a"] = 0xFFFF
    return cfg


def n_cycles_for(cfg: dict) -> int:
    pulse = (cfg["clk_div"] + 1) << (cfg["dc_resn"] + 1)
    return int(min(600, max(120, 12 * pulse)))


def stimulus(rng: random.Random, cfg: dict, n: int, scen: str):
    e = rng.randint(0, 6)
    ce = [int(t >= e) for t in range(n)]
    en = [cfg["en"]] * n
    if scen == "dyn_en":
        t1 = rng.randint(0, n // 2)
        en = [0] * t1 + [1] * (n - t1)
        if rng.random() < 0.4:
            a = rng.randint(t1, n - 1)
            for t in range(a, min(n, a + rng.randint(1, 80))):
                en[t] = 0
    elif scen == "drop":
        f = rng.randint(e + 3, max(e + 4, n // 2))
        g = f + rng.randint(1, 12)
        for t in range(f, min(n, g)):
            ce[t] = 0
    return ce, en


def build(tmp: str, params: dict) -> str:
    tbf = os.path.join(tmp, "tb.sv")
    with open(tbf, "w") as f:
        f.write(TB)
    exe = os.path.join(tmp, "sim_" + "_".join(f"{k}{v}" for k, v in sorted(params.items())))
    pargs = [f"-Ptb.{k}={v}" for k, v in params.items() if k in SV_PARAMS]
    stim = os.path.join(tmp, "stim.txt")
    out = os.path.join(tmp, "out.txt")
    cp = subprocess.run(["iverilog", "-g2012", "-o", exe, f"-DSTIM=\"{stim}\"",
                         f"-DOUT=\"{out}\"", *pargs, os.path.join(HERE, "pwm_spec_oracle.sv"),
                         tbf], capture_output=True, text=True)
    if cp.returncode != 0:
        print(cp.stderr)
        raise SystemExit("iverilog failed")
    return exe


KEYS = ("clk_div", "dc_resn", "en", "invert", "phase_delay", "blink_en", "htbt_en",
        "dc_a", "dc_b", "blink_x", "blink_y")


def run_sim(tmp: str, exe: str, tests: list) -> list:
    stim = os.path.join(tmp, "stim.txt")
    out = os.path.join(tmp, "out.txt")
    with open(stim, "w") as f:
        f.write(f"{len(tests)}\n")
        for cfg, ce, pins, en in tests:
            f.write(" ".join(str(cfg[k]) for k in KEYS) + f" {len(pins)}\n")
            f.write("\n".join(f"{c} {b} {x}" for c, b, x in zip(ce, pins, en)) + "\n")
    subprocess.run(["vvp", "-n", exe], check=True, stdout=subprocess.DEVNULL)
    lines = open(out).read().split("\n")
    res = []
    for i in range(len(tests)):
        _, sv, rq, si, sid = lines[2 * i + 1].split()
        res.append((lines[2 * i], int(sv), int(rq, 16), int(si), int(sid, 16)))
    return res


def to_str(w: list) -> str:
    return "".join("-" if x is None else str(x) for x in w)


def fill(rng, primary, default):
    return [x if x is not None else (d if d is not None else rng.randint(0, 1))
            for x, d in zip(primary, default)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=60, help="configs per (parameter set, scenario)")
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    tmp = tempfile.mkdtemp(prefix="pwm_oracle_")
    total_fail = 0
    try:
        for ps in PARAM_SETS:
            exe = build(tmp, ps)
            tests, meta = [], []
            for scen in SCENARIOS:
                for _ in range(args.n):
                    cfg = rand_cfg(rng)
                    full = dict(cfg, **ps)
                    n = n_cycles_for(cfg)
                    ce, en = stimulus(rng, cfg, n, scen)
                    st = M.stream(full, ce, en)
                    dflt = [e["d"][1] if e["d"][0] else None for e in st]
                    hm = M.hyp_mask(M._cfg(full))
                    hyps = [h for h in range(M.NH) if hm[h]] if not ps.get("STRICT") else [0]
                    hw = {h: [e["s"][h][1] if e["s"][h][0] else None for e in st] for h in hyps}
                    for h in hyps:
                        src = dflt if ps.get("STRICT") else hw[h]
                        pins = fill(rng, src, dflt)
                        tests.append((cfg, ce, pins, en))
                        meta.append(("accept", full, ce, pins, en, None))
                    # flip on an accepted trace
                    h = rng.choice(hyps)
                    pins = fill(rng, dflt if ps.get("STRICT") else hw[h], dflt)
                    exp = M.judge(full, ce, pins, en)["exp"]
                    cand = [t for t in range(n) if exp[t] is not None]
                    if cand:
                        t = rng.choice(cand)
                        bad = list(pins)
                        bad[t] ^= 1
                        tests.append((cfg, ce, bad, en))
                        meta.append(("flip", full, ce, bad, en, t))
                    # mixed trace: h1 then h2
                    if len(hyps) > 1:
                        h1, h2 = rng.sample(hyps, 2)
                        a1, a2 = hw[h1], hw[h2]
                        t1 = next((t for t in range(n) if a1[t] is not None and
                                   a2[t] is not None and a1[t] != a2[t]), None)
                        if t1 is not None:
                            mix = fill(rng, a1[:t1 + 1] + a2[t1 + 1:], dflt)
                            tests.append((cfg, ce, mix, en))
                            meta.append(("mix", full, ce, mix, en, None))
                    rnd = [rng.randint(0, 1) for _ in range(n)]
                    tests.append((cfg, ce, rnd, en))
                    meta.append(("random", full, ce, rnd, en, None))
            res = run_sim(tmp, exe, tests)
            cnt = {k: 0 for k in ("accept", "flip", "mix", "random")}
            mix_rej = rnd_rej = sil = 0
            fails = 0
            for (kind, full, ce, pins, en, ft), (sv_exp, sv, rq, si, sid) in zip(meta, res):
                py = M.judge(full, ce, pins, en)
                cnt[kind] += 1
                ok = (sv_exp == to_str(py["exp"]) and sv == int(py["first_req"] is not None)
                      and rq == py["req_mask"] and si == int(py["first_silent"] is not None)
                      and sid == py["silent_mask"])
                if kind == "accept" and sv != 0:
                    ok = False
                if kind == "flip" and (sv != 1 or py["first_req"] != ft):
                    ok = False
                mix_rej += kind == "mix" and sv == 1
                rnd_rej += kind == "random" and sv == 1
                sil += kind == "accept" and si == 1
                if not ok:
                    fails += 1
                    if fails <= 3:
                        cf = {k: full[k] for k in KEYS}
                        print(f"  MISMATCH [{kind}] cfg={cf} flip={ft}")
                        print(f"    sv: viol={sv} req={rq:#x} sil={si} sid={sid:#x}")
                        print(f"    py: {py['req_ids']} {py['first_req']} {py['silent_ids']}"
                              f" {py['first_silent']}")
                        print(f"    ce={to_str(ce)}\n    en={to_str(en)}\n    pin={to_str(pins)}")
                        print(f"    sv exp={sv_exp}\n    py exp={to_str(py['exp'])}")
            total_fail += fails
            print(f"params {ps or 'defaults'}: accept {cnt['accept']} (spec_viol 0; "
                  f"{sil} with silent_viol), flip {cnt['flip']} (rejected at the flipped cycle), "
                  f"mix {cnt['mix']} ({mix_rej} rejected), random {cnt['random']} "
                  f"({rnd_rej} rejected); SV==Python cycle-by-cycle: "
                  f"{'OK' if fails == 0 else f'{fails} FAIL'}")

        spec = importlib.util.spec_from_file_location(
            "repo_trace", os.path.join(os.path.dirname(HERE), "tools", "trace.py"))
        TR = importlib.util.module_from_spec(spec)
        sys.modules["repo_trace"] = TR
        spec.loader.exec_module(TR)
        tr_fail = 0
        for i in range(60):
            cfg = rand_cfg(rng)
            n = n_cycles_for(cfg)
            scen = SCENARIOS[i % 3]
            ce, en = stimulus(rng, cfg, n, scen)
            pins = [rng.randint(0, 1) for _ in range(n)] if i % 2 else \
                fill(rng, M.default_waveform(cfg, ce, en), [None] * n)
            dyn = scen == "dyn_en"
            cyc = [(ce[t], 0, pins[t]) + ((en[t],) if dyn else ()) for t in range(n)]
            path = os.path.join(tmp, "t.trace")
            TR.write(path, TR.Trace(dict(cfg), cyc))
            got = M.judge_trace(TR.read(path))
            ref = M.judge(cfg, ce, pins, en)
            if got != (ref["req_ids"], ref["silent_ids"], ref["first_req"], ref["first_silent"]):
                tr_fail += 1
        total_fail += tr_fail
        print(f"tools/trace.py round trip (judge_trace): "
              f"{'OK' if tr_fail == 0 else f'{tr_fail} FAIL'} (60 traces)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("EQUIV", "OK" if total_fail == 0 else f"FAILED ({total_fail})")
    return 0 if total_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
