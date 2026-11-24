#!/usr/bin/env python3
"""Validate the sv2v translation used by the formal flow against the original RTL.

The formal flow (harness/formal/run_conf.sh, TOP=conf_rtl) cannot read pwm_core's packed-struct
interface with Yosys' built-in front end, so it uses `sv2v` output, with start_cntr expressed at
the wrapper boundary instead of the hierarchical reference u_core.clr_phase_cntr. This script
simulates that exact Verilog with Icarus and compares all four trace columns, cycle by cycle,
with the Verilator simulation of the original SystemVerilog, over random configurations.

  check_sv2v.py [--n 200] [--seed 1]
"""
import argparse, pathlib, random, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "rtl_harness")]
import run_rtl as R, trace as T  # noqa: E402

B = ROOT / "build/sv2v_check"; G = ROOT / "build/ipgen/pwm/rtl"
TB = r'''
module tb;
  reg clk = 0, rst_n = 0, cntr_en = 0;
  reg [15:0] clk_div, phase_delay, dc_a, dc_b, blink_x, blink_y, en_wr_at; reg [3:0] dc_resn;
  reg invert, blink_en, htbt_en; integer n_cycles, cntr_at, i, fd;
  wire start_cntr, pwm, en_q, cfg_done;
  pwm_rtl_wrap dut(.clk(clk), .rst_n(rst_n), .clk_div(clk_div), .dc_resn(dc_resn), .en(1'b1), .invert(invert),
    .phase_delay(phase_delay), .blink_en(blink_en), .htbt_en(htbt_en), .dc_a(dc_a), .dc_b(dc_b),
    .blink_x(blink_x), .blink_y(blink_y), .cntr_en(cntr_en), .en_wr_at(en_wr_at), .en_q(en_q),
    .start_cntr(start_cntr), .pwm(pwm), .cfg_done(cfg_done));
  always #5 clk = ~clk;
  initial begin
    fd = $fopen("build/sv2v_check/in.txt", "r");
    i = $fscanf(fd, "%d %d %d %d %d %d %d %d %d %d %d %d %d", clk_div, dc_resn, invert, phase_delay, blink_en,
                htbt_en, dc_a, dc_b, blink_x, blink_y, en_wr_at, cntr_at, n_cycles);
    repeat (2) @(posedge clk); #1 rst_n = 1;
    for (i = 0; i < n_cycles; i = i + 1) begin
      cntr_en = (i >= cntr_at); #8 $display("%0d %0d %0d %0d", cntr_en, start_cntr, pwm, en_q); @(posedge clk); #1;
    end
    $finish;
  end
endmodule
'''


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=200); ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args(); B.mkdir(parents=True, exist_ok=True)
    flat = B / "pwm_rtl_flat.v"
    with open(flat, "w") as f:
        subprocess.run(["sv2v", "-DSYNTHESIS", "-DSTART_CNTR_PATH=(cntr_en & ~cntr_en_d)",
                        f"-I{ROOT}/third_party/opentitan/hw/ip/prim/rtl", str(G / "pwm_reg_pkg.sv"), str(G / "pwm_chan.sv"),
                        str(G / "pwm_core.sv"), str(ROOT / "rtl_harness/pwm_rtl_wrap.sv"), "--top", "pwm_rtl_wrap"], stdout=f, check=True)
    (B / "tb.v").write_text(TB)
    subprocess.run(["iverilog", "-g2012", "-o", str(B / "sim"), str(B / "tb.v"), str(flat)], check=True)
    rng = random.Random(a.seed); bad = 0
    for i in range(a.n):
        e = lambda: rng.choice([0, 0xFFFF, 0x8000, 0x7FFF, rng.randrange(1 << 16)])
        mode = rng.choice(["plain", "blink", "htbt"])
        cfg = dict(clk_div=rng.randrange(4), dc_resn=rng.choice([0, 1, 2, 3, 15]), invert=rng.randrange(2), phase_delay=e(),
                   blink_en=int(mode != "plain"), htbt_en=int(mode == "htbt"), dc_a=e(), dc_b=e(),
                   blink_x=rng.randrange(4), blink_y=rng.choice([0, 1, 3, 0x1FFF, rng.randrange(1 << 16)]), en=1)
        cntr_at = rng.randrange(6, 14); en_at = rng.choice([5, cntr_at + rng.randrange(1, 60)]); n = 400
        ref = R.run(cfg, n, cntr_at, "master", en_wr_at=en_at)
        (B / "in.txt").write_text(" ".join(str(x) for x in [cfg["clk_div"], cfg["dc_resn"], cfg["invert"], cfg["phase_delay"],
                                  cfg["blink_en"], cfg["htbt_en"], cfg["dc_a"], cfg["dc_b"], cfg["blink_x"], cfg["blink_y"], en_at, cntr_at, n]))
        out = subprocess.run(["vvp", str(B / "sim")], capture_output=True, text=True, cwd=ROOT).stdout.split("\n")
        got = [tuple(int(x) for x in l.split()) for l in out if l and l[0] in "01"]
        if got != [tuple(c) for c in ref.cycles]:
            bad += 1
            if bad <= 3: print("MISMATCH", cfg, cntr_at, en_at)
    print(f"sv2v equivalence: {a.n - bad}/{a.n} configurations identical on all four columns over 400 cycles")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
