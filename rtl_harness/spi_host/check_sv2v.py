#!/usr/bin/env python3
"""Validate the sv2v (0.0.13) translation of spi_host_rtl_wrap + the SPI Host RTL against the
original.

The formal flow reads the sv2v output (Yosys' front end does not read the packed-struct TL-UL
ports, and it does not resolve hierarchical references). This script

  1. translates the EXPORT build of the wrapper (SPI_HOST_WRAP_EXPORT: spi_host_exp /
     spi_host_reg_top_exp, the two generated copies with five added status ports; README.md
     Section 5), the unmodified remaining RTL, prims and TL-UL modules that Verilator read for the
     variant, and spi_dev_model, with sv2v -DSYNTHESIS;
  2. simulates that Verilog with Icarus, cycle by cycle from reset release, under the request
     inputs that the Verilator testbench applied to the ORIGINAL (unmodified spi_host, status
     through hierarchical references);
  3. compares EVERY output of the wrapper (30 columns: harness status, the event columns, the
     three STATUS columns, sck, csb, sd_o, sd_en, sd_i, st_ready, st_rxqd, sck_en, csb_en, both
     interrupts) and the device-model output, on every cycle including the preamble.

Random configurations: CPOL/CPHA/FULLCYC free, CSN* 0..15, CLKDIV 0..3, one or two commands,
DIRECTION 1..3, LEN 0..3 (one in eight: 4..5, which stalls for TX data and exercises
STATUS.TXSTALL), request gaps from 2, device data free.

  check_sv2v.py [--variant master|eg|<mutant>] [--n 300] [--seed 1]
"""
import argparse, pathlib, random, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import run_rtl as R  # noqa: E402

TB = r'''
`timescale 1ns/1ps
module tb;
  reg clk = 0, rst_n = 0;
  reg cpol, cpha, fullcyc; reg [3:0] csnlead, csntrail, csnidle; reg [15:0] clkdiv;
  reg [7:0] txwm, rxwm; reg [4:0] erren; reg [5:0] evten; reg [1:0] intren;
  reg dev_mode; reg [63:0] dev_bits;
  reg req_tx = 0, req_cmd = 0, req_rx = 0, req_cmd_csaat = 0;
  reg [31:0] req_tx_data = 0; reg [3:0] req_tx_be = 0; reg [19:0] req_cmd_len = 0;
  reg [1:0] req_cmd_dir = 0, req_cmd_speed = 0;
  integer n_rows, i, fd, r; reg [1023:0] inpath;
  reg [31:0] o[0:29];
  wire dev_sd1, line_valid, bus_idle, req_dropped, a_stalled, d_error, tx_wr, cmd_wr, cmd_csaat, rx_rd;
  wire [31:0] tx_wdata, rx_rdata; wire [3:0] tx_be; wire [19:0] cmd_len; wire [1:0] cmd_dir, cmd_speed;
  wire st_txstall, st_rxstall, st_active, sck, csb, st_ready, sck_en, csb_en, intr_error, intr_spi_event;
  wire [3:0] sd_o, sd_en, sd_i; wire [7:0] st_rxqd;
  spi_host_rtl_wrap dut (.clk(clk), .rst_n(rst_n), .cpol(cpol), .cpha(cpha), .fullcyc(fullcyc),
    .csnlead(csnlead), .csntrail(csntrail), .csnidle(csnidle), .clkdiv(clkdiv), .tx_watermark(txwm),
    .rx_watermark(rxwm), .error_enable(erren), .event_enable(evten), .intr_enable(intren),
    .req_tx(req_tx), .req_tx_data(req_tx_data), .req_tx_be(req_tx_be), .req_cmd(req_cmd),
    .req_cmd_len(req_cmd_len), .req_cmd_dir(req_cmd_dir), .req_cmd_speed(req_cmd_speed),
    .req_cmd_csaat(req_cmd_csaat), .req_rx(req_rx), .dev_sd1(dev_sd1),
    .line_valid(line_valid), .bus_idle(bus_idle), .req_dropped(req_dropped), .a_stalled(a_stalled),
    .d_error(d_error), .tx_wr(tx_wr), .tx_wdata(tx_wdata), .tx_be(tx_be), .cmd_wr(cmd_wr),
    .cmd_len(cmd_len), .cmd_dir(cmd_dir), .cmd_speed(cmd_speed), .cmd_csaat(cmd_csaat), .rx_rd(rx_rd),
    .rx_rdata(rx_rdata), .st_txstall(st_txstall), .st_rxstall(st_rxstall), .st_active(st_active),
    .sck(sck), .csb(csb), .sd_o(sd_o), .sd_en(sd_en), .sd_i(sd_i), .st_ready(st_ready),
    .st_rxqd(st_rxqd), .sck_en(sck_en), .csb_en(csb_en), .intr_error(intr_error),
    .intr_spi_event(intr_spi_event));
  spi_dev_model dev (.clk(clk), .rst_n(rst_n), .mode(dev_mode), .cpol(cpol), .cpha(cpha),
    .bits(dev_bits), .sck(sck), .csb(csb), .dev_sd1(dev_sd1));
  always #5 clk = ~clk;
  initial begin
    if (!$value$plusargs("in=%s", inpath)) $finish;
    fd = $fopen(inpath, "r");
    r = $fscanf(fd, "%d %d %d %d %d %d %d %d %d %d %d %d %d %h %d", cpol, cpha, fullcyc, csnlead, csntrail,
                csnidle, clkdiv, txwm, rxwm, erren, evten, intren, dev_mode, dev_bits, n_rows);
    repeat (2) @(posedge clk); #1 rst_n = 1;
    for (i = 0; i < n_rows; i = i + 1) begin
      r = $fscanf(fd, "%d %h %h %d %h %d %d %d %d", req_tx, req_tx_data, req_tx_be, req_cmd, req_cmd_len,
                  req_cmd_dir, req_cmd_speed, req_cmd_csaat, req_rx);
      #7 $display("%0d %0d %0d %0d %0d %0d %08x %1x %0d %05x %0d %0d %0d %0d %08x %0d %0d %0d %0d %0d %1x %1x %1x %0d %02x %0d %0d %0d %0d %0d",
                  line_valid, bus_idle, req_dropped, a_stalled, d_error, tx_wr, tx_wdata, tx_be, cmd_wr, cmd_len,
                  cmd_dir, cmd_speed, cmd_csaat, rx_rd, rx_rdata, st_txstall, st_rxstall, st_active, sck, csb,
                  sd_o, sd_en, sd_i, st_ready, st_rxqd, sck_en, csb_en, intr_error, intr_spi_event, dev_sd1);
      @(posedge clk); #1;
    end
    $finish;
  end
endmodule
'''
N_IN = 9   # request columns of a dump row


def translate(variant, B):
    """sv2v translation of the export build. Returns the Verilog file."""
    base = R.base_of(variant)
    read = R.files_read(variant)                       # what Verilator read for the original
    files, _, defines, incdir = R.sources(variant, export=True, gdir=B / f"gen_{variant}")
    pk = R.packages(base)
    mods = [f for f in read if f.suffix == ".sv" and f not in pk and f.name not in ("trace_tb.sv",)
            and f not in files]
    ordered = pk + mods + [f for f in files if f not in pk]
    flat = B / f"spi_host_rtl_flat_{variant}.v"
    cmd = ["sv2v", "-DSYNTHESIS"] + [f"-D{d}" for d in defines] + [f"-I{incdir}"] + [str(s) for s in ordered] + \
          ["--top", "spi_host_rtl_wrap", "--top", "spi_dev_model"]
    with open(flat, "w") as f:
        r = subprocess.run(cmd, stdout=f, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        sys.exit("sv2v failed:\n" + r.stderr[-3000:])
    (B / f"sv2v_cmd_{variant}.txt").write_text(" ".join(cmd) + "\n")
    # One textual repair of the sv2v output (master only). sv2v renders the parameter default
    # `'{NumRegs{0}}` (spi_host.sv:20, spi_host_reg_top.sv) as `{spi_host_reg_pkg_NumRegs {0}}`: an
    # unsized literal inside a replication, which Icarus rejects. The parameter is a vector of
    # NumRegs elements of RaclPolicySelLen = 1 bit, all zero; `1'b0` has the same value. The count of
    # replacements is printed.
    t = flat.read_text()
    a, b = "{spi_host_reg_pkg_NumRegs {0}}", "{spi_host_reg_pkg_NumRegs {1'b0}}"
    n = t.count(a)
    if n:
        flat.write_text(t.replace(a, b))
    print(f"sv2v translation [{variant}]: {flat.relative_to(ROOT)}, {len(t.splitlines())} lines; "
          f"unsized-replication repairs: {n}")
    return flat


def random_cfg(rng):
    csn = lambda: rng.choice([0, 0, 1, 2, 3, rng.randrange(16)])  # noqa: E731
    n_cmd = rng.choice([1, 1, 2])
    cfg = dict(cpol=rng.randrange(2), cpha=rng.randrange(2), fullcyc=rng.randrange(2), csnlead=csn(),
               csntrail=csn(), csnidle=csn(), clkdiv=rng.choice([0, 0, 1, 1, 2, 3]), n_cmd=n_cmd,
               txwm=rng.randrange(256), rxwm=rng.randrange(256), erren=rng.randrange(32), evten=rng.randrange(64),
               intren=rng.randrange(4), dev_mode=rng.randrange(2), dev_bits=rng.getrandbits(64),
               tx1_at=rng.randrange(1, 8), cmd1_gap=rng.choice([2, 2, 3, 5, rng.randrange(2, 25)]),
               cmd2_gap=rng.choice([2, 3, rng.randrange(2, 25)]), rx_lag=rng.choice([8, 12, 20]),
               rx_gap=rng.choice([3, 4, 9]), eot_gap=rng.choice([16, 20]), max_lines=700)
    for k in (1, 2):
        cfg[f"len{k}"] = rng.choice([0, 1, 3, 3, 3, rng.randrange(4), rng.randrange(4), rng.choice([4, 5])])
        cfg[f"dir{k}"] = rng.choice([2, 3, 3, rng.randrange(1, 4)])
        cfg[f"data{k}"] = rng.choice([0, 0xffffffff, 0xa5a5a5a5, rng.getrandbits(32), rng.getrandbits(32)])
    cfg["tx2_at"] = cfg["tx1_at"] + cfg["cmd1_gap"] + rng.choice([2, 3, 8, 40, rng.randrange(2, 300)])
    return cfg


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--variant", default="master")
    ap.add_argument("--n", type=int, default=300); ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    B = ROOT / "build/spi_host_sv2v_check"; B.mkdir(parents=True, exist_ok=True)
    flat = translate(a.variant, B)
    (B / "tb.v").write_text(TB)
    sim = B / f"sim_{a.variant}"
    r = subprocess.run(["iverilog", "-g2012", "-o", str(sim), str(B / "tb.v"), str(flat)], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("iverilog failed:\n" + (r.stdout + r.stderr)[-3000:])
    rng = random.Random(a.seed)
    bad = 0; n_cyc = 0; seen = {"st_txstall": 0, "st_rxstall": 0, "rx_rd": 0, "two_cmd": 0, "intr": 0}
    for i in range(a.n):
        cfg = random_cfg(rng)
        dpath = B / f"dump_{a.variant}.txt"
        rows, full = R.run_dump(cfg, a.variant, dpath)
        inp = B / f"in_{a.variant}.txt"
        hdr = (f"{full['cpol']} {full['cpha']} {full['fullcyc']} {full['csnlead']} {full['csntrail']} {full['csnidle']} "
               f"{full['clkdiv']} {full['txwm']} {full['rxwm']} {full['erren']} {full['evten']} {full['intren']} "
               f"{full['dev_mode']} {full['dev_bits']:x} {len(rows)}")
        inp.write_text(hdr + "\n" + "\n".join(" ".join(r[:N_IN]) for r in rows) + "\n")
        out = subprocess.run(["vvp", "-n", str(sim), f"+in={inp}"], capture_output=True, text=True).stdout
        got = [l.split() for l in out.splitlines() if l and l[0] in "01"]
        ref = [r[N_IN:] for r in rows]
        n_cyc += len(ref)
        seen["st_txstall"] += any(r[15] == "1" for r in ref); seen["st_rxstall"] += any(r[16] == "1" for r in ref)
        seen["rx_rd"] += any(r[13] == "1" for r in ref); seen["two_cmd"] += sum(r[8] == "1" for r in ref) == 2
        seen["intr"] += any(r[27] == "1" or r[28] == "1" for r in ref)
        if got != ref:
            bad += 1
            if bad <= 3:
                k = next((j for j, (x, y) in enumerate(zip(got, ref)) if x != y), min(len(got), len(ref)))
                print("MISMATCH", cfg, "first differing cycle", k, "\n  sv2v:", got[k] if k < len(got) else None,
                      "\n  orig:", ref[k] if k < len(ref) else None)
    print(f"sv2v equivalence [{a.variant}]: {a.n - bad}/{a.n} configurations identical on all 30 columns over "
          f"{n_cyc} cycles; runs with st_txstall=1: {seen['st_txstall']}, st_rxstall=1: {seen['st_rxstall']}, "
          f"an RXDATA read: {seen['rx_rd']}, two commands: {seen['two_cmd']}, an interrupt: {seen['intr']}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
