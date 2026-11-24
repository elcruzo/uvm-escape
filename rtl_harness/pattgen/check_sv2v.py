#!/usr/bin/env python3
"""Validate the sv2v translation of pattgen_rtl_wrap + pattgen RTL against the original.

The formal flow reads the sv2v (0.0.13) output, because Yosys' built-in front end does not read
pattgen_core's packed-struct interface. This script translates wrapper, pattgen_core, pattgen_chan,
prim_intr_hw and prim_subreg with sv2v, simulates that Verilog with Icarus, and compares all four
trace columns (enable, intr_done, pcl, pda), cycle by cycle, with the Verilator simulation of the
original SystemVerilog over random configurations and schedules. All four columns are outputs of
pattgen_rtl_wrap (no hierarchical reference), so the comparison covers every design signal a
checker or oracle observes. It also checks the closed-form enable-to-done duration used by
run_rtl.py.

  check_sv2v.py [--variant master|eg|<mutant>] [--n 300] [--seed 1]
"""
import argparse, pathlib, random, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import run_rtl as R, ptrace as T  # noqa: E402

TB = r'''
module tb;
  reg clk = 0, rst_n = 0;
  reg [31:0] prediv; reg [5:0] len; reg [9:0] reps; reg [63:0] data;
  reg polarity, inact_pcl, inact_pda; reg [15:0] en_at, clr_lag, dis_lag;
  integer n_cycles, i, fd; reg [1023:0] inpath;
  wire enable, intr_done, pcl, pda, intr_pin;
  pattgen_rtl_wrap dut(.clk(clk), .rst_n(rst_n), .prediv(prediv), .len(len), .reps(reps), .data(data),
    .polarity(polarity), .inact_pcl(inact_pcl), .inact_pda(inact_pda), .en_at(en_at), .clr_lag(clr_lag),
    .dis_lag(dis_lag), .enable(enable), .intr_done(intr_done), .pcl(pcl), .pda(pda), .intr_pin(intr_pin));
  always #5 clk = ~clk;
  initial begin
    if (!$value$plusargs("in=%s", inpath)) $finish;
    fd = $fopen(inpath, "r");
    i = $fscanf(fd, "%d %d %d %h %d %d %d %d %d %d %d", prediv, len, reps, data, polarity, inact_pcl,
                inact_pda, en_at, clr_lag, dis_lag, n_cycles);
    repeat (2) @(posedge clk); #1 rst_n = 1;
    for (i = 0; i < n_cycles; i = i + 1) begin
      #8 $display("%0d %0d %0d %0d", enable, intr_done, pcl, pda); @(posedge clk); #1;
    end
    $finish;
  end
endmodule
'''


def translate(variant, B):
    srcs, defines, incdir = R.sources(variant)
    flat = B / f"pattgen_rtl_flat_{variant}.v"
    with open(flat, "w") as f:
        subprocess.run(["sv2v", "-DSYNTHESIS"] + [f"-D{d}" for d in defines] + [f"-I{incdir}"] +
                       [str(s) for s in srcs] + ["--top", "pattgen_rtl_wrap"], stdout=f, check=True)
    return flat


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--variant", default="master")
    ap.add_argument("--n", type=int, default=300); ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    B = ROOT / "build/pattgen_sv2v_check"; B.mkdir(parents=True, exist_ok=True)
    flat = translate(a.variant, B)
    (B / "tb.v").write_text(TB)
    sim = B / f"sim_{a.variant}"
    subprocess.run(["iverilog", "-g2012", "-o", str(sim), str(B / "tb.v"), str(flat)], check=True)
    rng = random.Random(a.seed); bad = 0; dur_bad = 0; n_done = 0
    for i in range(a.n):
        ln = rng.choice([0, 1, 2, 3, 7, 31, 32, 63, rng.randrange(64)])
        cfg = dict(prediv=rng.choice([0, 0, 1, 2, 3, rng.randrange(8)]), len=ln,
                   reps=rng.choice([0, 0, 1, 2, 3, rng.randrange(6)]),
                   data=rng.choice([0, (1 << 64) - 1, 0xAAAAAAAAAAAAAAAA, rng.getrandbits(64), rng.getrandbits(64)]),
                   polarity=rng.randrange(2), inact_pcl=rng.randrange(2), inact_pda=rng.randrange(2))
        en_at = rng.randrange(R.EN_AT_MIN, 30)
        clr_lag = rng.choice([0, 3, rng.randrange(1, 12)])
        dis_lag = rng.choice([0, 5, rng.randrange(1, 20)])
        dur = R.duration(cfg)
        n = min(en_at + dur + 30, 3000) if rng.random() < 0.8 else en_at + rng.randrange(1, dur + 1)
        ref = R.run(cfg, n, en_at, clr_lag, dis_lag, a.variant, out=B / f"ref_{a.variant}.txt")
        inp = B / f"in_{a.variant}.txt"
        inp.write_text(f"{cfg['prediv']} {cfg['len']} {cfg['reps']} {cfg['data']:x} {cfg['polarity']} "
                       f"{cfg['inact_pcl']} {cfg['inact_pda']} {en_at} {clr_lag} {dis_lag} {n}\n")
        out = subprocess.run(["vvp", str(sim), f"+in={inp}"], capture_output=True, text=True).stdout.split("\n")
        got = [tuple(int(x) for x in l.split()) for l in out if l and l[0] in "01"]
        if got != [tuple(c) for c in ref.cycles] or len(got) != n:
            bad += 1
            if bad <= 3: print("MISMATCH", cfg, en_at, clr_lag, dis_lag, n)
        intr = ref.col(T.INTR)
        if 1 in intr:
            n_done += 1
            if intr.index(1) != en_at + dur or ref.col(T.EN).index(1) != en_at:
                dur_bad += 1
                if dur_bad <= 3: print("DURATION", cfg, en_at, intr.index(1), en_at + dur)
    print(f"sv2v equivalence [{a.variant}]: {a.n - bad}/{a.n} configurations identical on all four columns; "
          f"duration formula en_at + 2(prediv+1)(len+1)(reps+1) + 1 holds in {n_done - dur_bad}/{n_done} completed runs")
    sys.exit(1 if bad or dur_bad else 0)


if __name__ == "__main__":
    main()
