#!/usr/bin/env python3
"""Self-check of spec_spi_host/spi_host_spec_oracle.sv (Icarus Verilog) against
spi_host_spec_model.py.

1. Documentation self-test (spi_host_spec_model._selftest): every waveform and numeric example
   of the documentation that lies in the slice.
2. Probe traces (PROBES): for each silent default S-01..S-14 a trace that is specification-clean
   under the default parameters and flagged under STRICT = 1; further probes for each
   requirement and for the failure patterns listed in the commissioning brief. Each probe is run
   in SV and in Python, in both documentation versions.
3. Per parameter set, documentation version and random configuration:
   3.1 ACCEPT    one admissible reading drawn at random (latency from the COMMAND write, lead,
                 trail and idle margins, lengthened SCK phases, data launch skew, undefined pin
                 values, output-enable window, pre-command SCK level, status alignment, sampling
                 instant of FULLCYC = 1, read and eot placement). Required: no spec_viol, no
                 cfg_oob. Under STRICT the default reading is drawn.
   3.2 DEFAULT   the default reading. Required: no spec_viol, no silent_viol, no cfg_oob.
   3.3 FLIP      an ACCEPT trace with one pin bit inverted on a line on which the model reports
                 that bit as determined (det_mask). Required: first spec_viol on that line.
   3.4 FLIPDC    the same with an undetermined pin bit; agreement only (outcome counted).
       SFLIP     STRICT only: one pin that the default reading predicts (exp_valid) inverted.
                 Required: first spec_viol on that line (or cfg_oob at or before it).
   3.5 RXFLIP    one bit of a read word inverted (FULLCYC = 0): REQ-13 or REQ-14 on that line.
   3.6 EVENT     event mutations (dropped, duplicated, displaced, altered events; several events
                 on a line); agreement only.
   3.7 RANDOM / NOISE: random pins and events; a legal trace with a random burst; agreement only.
4. For every trace SV and Python must agree line by line on exp_valid, exp_csb, exp_sck,
   exp_sd0 (during the line) and on spec_viol, req_viol, silent_viol, silent_id, cfg_oob, oob_id
   (after the line).

Usage: python3 spec_spi_host/test_oracle_equiv.py [--n N] [--seed S] [--sim iverilog]
The oracle under test can be replaced with SPI_HOST_ORACLE_SV=<file> (mutation checks).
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
import spi_host_spec_model as M  # noqa: E402
import spi_host_trace as T  # noqa: E402

SV = os.environ.get("SPI_HOST_ORACLE_SV", os.path.join(HERE, "spi_host_spec_oracle.sv"))
PARAMS = ("DOC_VERSION", "STRICT", "STRETCH", "SD_SKEW", "RX_AMB", "EOT_CHECK", "SD32_CHECK",
          "RX_CHECK", "CMD_LAT_DEF")

TB = r"""
`timescale 1ns/1ps
`default_nettype none
module tb;
  parameter int DOC_VERSION = 0, CMD_LAT_DEF = 0;
  parameter bit STRICT = 0, STRETCH = 1, SD_SKEW = 1, RX_AMB = 1, EOT_CHECK = 0, SD32_CHECK = 1,
                RX_CHECK = 1;
  reg clk = 0, rst_n = 0;
  reg cpol, cpha, fullcyc; reg [3:0] csnlead, csntrail, csnidle; reg [15:0] clkdiv;
  reg tx_wr, cmd_wr, rx_rd, eot, cmd_csaat, st_txstall, st_rxstall, st_active, sck, csb;
  reg [31:0] tx_wdata, rx_rdata; reg [3:0] tx_be, sd_o, sd_en, sd_i;
  reg [19:0] cmd_len; reg [1:0] cmd_dir, cmd_speed;
  wire spec_viol, silent_viol, cfg_oob, exp_csb, exp_sck, exp_sd0, viol_prev, verdict_valid;
  wire [2:0] open_id;
  wire [18:0] req_viol; wire [13:0] silent_id; wire [5:0] oob_id; wire [2:0] exp_valid;
  spi_host_spec_oracle #(.DOC_VERSION(DOC_VERSION), .STRICT(STRICT), .STRETCH(STRETCH),
    .SD_SKEW(SD_SKEW), .RX_AMB(RX_AMB), .EOT_CHECK(EOT_CHECK), .SD32_CHECK(SD32_CHECK),
    .RX_CHECK(RX_CHECK),
    .CMD_LAT_DEF(CMD_LAT_DEF)) dut (.*);
  always #5 clk = ~clk;
  integer fd, fo, rc, ntest, i, t, n, a, b, c, d, e, f, g, h, evm, p, q, r, s;
  reg [31:0] wd, rd; reg [2:0] ev; reg ec, es, ed;
  initial begin
    fd = $fopen(`STIM, "r"); fo = $fopen(`OUT, "w");
    rc = $fscanf(fd, "%d", ntest);
    for (i = 0; i < ntest; i = i + 1) begin
      rc = $fscanf(fd, "%d %d %d %d %d %d %d %d", n, a, b, c, d, e, f, g);
      cpol = a[0]; cpha = b[0]; fullcyc = c[0]; csnlead = d[3:0]; csntrail = e[3:0];
      csnidle = f[3:0]; clkdiv = g[15:0];
      rst_n = 0; tx_wr = 0; cmd_wr = 0; rx_rd = 0; eot = 0; sck = 0; csb = 1; sd_o = 0; sd_en = 0;
      sd_i = 0; st_txstall = 0; st_rxstall = 0; st_active = 0; tx_wdata = 0; tx_be = 0;
      cmd_len = 0; cmd_dir = 0; cmd_speed = 0; cmd_csaat = 0; rx_rdata = 0;
      @(posedge clk); #1; rst_n = 1;
      for (t = 0; t < n; t = t + 1) begin
        rc = $fscanf(fd, "%d %d %h %h %h %d %d %d %d %h %h %d %d %d %d %h",
                     a, b, c, d, e, f, g, h, evm, wd, p, q, r, s, evm[31:16], rd);
        sck = a[0]; csb = b[0]; sd_o = c[3:0]; sd_en = d[3:0]; sd_i = e[3:0];
        st_txstall = f[0]; st_rxstall = g[0]; st_active = h[0];
        tx_wr = evm[0]; cmd_wr = evm[1]; rx_rd = evm[2]; eot = evm[3];
        tx_wdata = wd; tx_be = p[3:0]; cmd_len = q[19:0]; cmd_dir = r[1:0]; cmd_speed = s[1:0];
        cmd_csaat = evm[16]; rx_rdata = rd;
        #7; ev = exp_valid; ec = exp_csb; es = exp_sck; ed = exp_sd0;
        @(posedge clk); #1;
        $fdisplay(fo, "%0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d", ev, ec, es, ed,
                  spec_viol, req_viol, silent_viol, silent_id, cfg_oob, oob_id, viol_prev,
                  verdict_valid, open_id);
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
    dict(CMD_LAT_DEF=2, EOT_CHECK=1),
    dict(STRETCH=0, SD_SKEW=0, RX_AMB=0, SD32_CHECK=0),
    dict(STRICT=1, CMD_LAT_DEF=3, SD32_CHECK=0),
    dict(RX_CHECK=0, CMD_LAT_DEF=1, EOT_CHECK=1, SD32_CHECK=0),
]


# ---------------------------------------------------------------------------------------------
# Random material
# ---------------------------------------------------------------------------------------------
def rand_cfg(rng):
    return dict(cpol=rng.getrandbits(1), cpha=rng.getrandbits(1), fullcyc=rng.getrandbits(1),
                csnlead=rng.randrange(4), csntrail=rng.randrange(4), csnidle=rng.randrange(4),
                clkdiv=rng.getrandbits(1))


def rand_cmds(rng):
    return [dict(len=rng.choice((0, 1, 3)), dir=rng.choice((2, 3)), data=rng.getrandbits(32))
            for _ in range(rng.choice((1, 2, 2)))]


def rand_knobs(rng, cfg, cmds, P):
    """Knobs of an admissible reading under parameter set P."""
    strict = P.get("STRICT", 0)
    kn = dict(pre=rng.randrange(1, 5), gap=[rng.randrange(1, 4), rng.randrange(1, 4)],
              cmd2=rng.choice((("during", rng.randrange(1, 60)), ("after", rng.randrange(1, 14)))),
              junk=1, rx_gap=rng.randrange(1, 12), eot_gap=rng.randrange(16, 22))
    if strict:
        return kn
    lat = P.get("CMD_LAT_DEF", 0)
    kn["lat"] = [rng.choice((0, 0, rng.randrange(-lat, 20))) for _ in range(2)]
    kn["lead"] = [rng.choice((0, 0, rng.randrange(0, 5))) for _ in range(2)]
    kn["trail"] = [rng.choice((0, 0, rng.randrange(0, 5))) for _ in range(2)]
    kn["idle"] = rng.choice((0, 0, rng.randrange(0, 5)))
    if P.get("STRETCH", 1):
        kn["stretch"] = [{rng.randrange(0, 16 * (c["len"] + 1) - 1): rng.randrange(1, 5)
                          for _ in range(rng.choice((0, 0, 1, 3)))} for c in cmds] + [{}]
    if P.get("SD_SKEW", 1):
        kn["skew"] = [rng.choice((-1, 0, 0, 1)) for _ in range(2)]
        kn["sdmin"] = rng.choice((0, 0, 1, 2))     # data present on E-1 and E only
    kn["en"] = rng.choice((0, 0, 1, 2))
    kn["skew_tol"] = P.get("SD_SKEW", 1)
    if cfg["cpol"] and rng.getrandbits(1):
        kn["sck_pre"] = rng.randrange(1, kn["pre"] + 1)
    kn["active"] = rng.choice(("auto", "csb", "cmd", "hold"))
    if P.get("RX_AMB", 1):
        kn["rx_pick"] = rng.choice(("A", "B", "rand"))
    return kn


def build(rng, ver, P, default=False):
    cfg, cmds = rand_cfg(rng), rand_cmds(rng)
    kn = {} if default else rand_knobs(rng, cfg, cmds, P)
    if default:
        kn = dict(pre=rng.randrange(1, 5), cmd2=rng.choice((("during", rng.randrange(1, 60)),
                                                            ("after", rng.randrange(1, 14)))))
    tr, info = M.build_trace(cfg, cmds, version=ver, lat_def=P.get("CMD_LAT_DEF", 0),
                             rng=random.Random(rng.getrandbits(32)), **kn)
    return tr, info


def mutate_events(rng, tr):
    tr = tr.copy()
    evl = [i for i, l in enumerate(tr.lines) if l.event]
    kind = rng.randrange(9)
    i = rng.choice(evl)
    l = tr.lines[i]
    if kind == 0:
        l.event = None
    elif kind == 1:
        j = rng.randrange(len(tr.lines))
        tr.lines[j].event, l.event = l.event, tr.lines[j].event
    elif kind == 2 and l.event[0] == "T":
        l.event = ("T", l.event[1], rng.randrange(16))
    elif kind == 3 and l.event[0] == "C":
        l.event = ("C", rng.choice((0, 1, 2, 3, 5, 300)), rng.randrange(4), rng.choice((0, 0, 1, 2)),
                   rng.choice((0, 0, 1)))
    elif kind == 4:
        j = rng.randrange(len(tr.lines))
        tr.lines[j].event = rng.choice((("T", rng.getrandbits(32), rng.choice((1, 3, 15))),
                                        ("C", rng.choice((0, 1, 3)), rng.choice((2, 3)), 0, 0),
                                        ("R", rng.getrandbits(32)), ("E",)))
    elif kind == 5:
        l.event = [l.event, rng.choice([e for e in (("T", 5, 1), ("C", 0, 2, 0, 0), ("R", 7), ("E",))
                                        if e[0] != l.event[0]])]
    elif kind == 6:
        tr.lines = tr.lines[: rng.randrange(1, len(tr.lines))]
    elif kind == 7:
        tr.cfg[rng.choice(("csnlead", "csntrail", "csnidle"))] = rng.randrange(16)
    else:
        tr.cfg["clkdiv"] = rng.choice((2, 3, 0x100, 0xFFFF))
    return tr


def random_trace(rng, ver):
    cfg = rand_cfg(rng)
    cfg["version"] = ver
    lines = []
    for t in range(rng.randrange(20, 80)):
        ev = None
        x = rng.randrange(12)
        if x == 0:
            ev = ("T", rng.getrandbits(32), rng.choice((1, 3, 15)))
        elif x == 1:
            ev = ("C", rng.choice((0, 1, 3)), rng.choice((2, 3)), 0, 0)
        elif x == 2:
            ev = ("R", rng.getrandbits(32))
        lines.append(T.Line(sck=rng.getrandbits(1), csb=int(rng.random() < 0.6),
                            sd_o=rng.getrandbits(4), sd_en=rng.getrandbits(4),
                            sd_i=rng.getrandbits(4), st_txstall=int(rng.random() < 0.05),
                            st_rxstall=int(rng.random() < 0.05), st_active=rng.getrandbits(1),
                            event=ev))
    lines[-1].event = ("E",)
    return T.Trace(cfg, lines)


def noise(rng, tr):
    tr = tr.copy()
    s = rng.randrange(len(tr.lines))
    for l in tr.lines[s: s + rng.randrange(1, 6)]:
        l.sck ^= rng.getrandbits(1)
        l.csb ^= int(rng.random() < 0.3)
        l.sd_o ^= rng.getrandbits(4)
        l.sd_en ^= rng.getrandbits(4) & rng.getrandbits(4)
        l.sd_i ^= rng.getrandbits(4)
        l.st_active ^= rng.getrandbits(1)
        l.st_txstall ^= int(rng.random() < 0.2)
    return tr


# ---------------------------------------------------------------------------------------------
# Probes. want = (default outcome, STRICT outcome). An outcome is 'clean' (no spec_viol, no
# silent id), ('sil', ids) (no spec_viol, at least these silent ids), ('req', ids) (spec_viol
# with at least these requirement ids), ('req@', ids, line) (in addition: first violation on that
# line), 'oob'. A dict entry {'master': .., 'eg': ..} selects per documentation version.
# ---------------------------------------------------------------------------------------------
B0 = dict(cpol=0, cpha=0, fullcyc=0, csnlead=0, csntrail=0, csnidle=0, clkdiv=0)


def probes(ver):
    out = []

    def add(name, what, tr, default, strict, params=None):
        out.append((name, what, tr, default, strict, params or {}))

    def bt(cfg, cmds, **kn):
        return M.build_trace(dict(B0, **cfg), cmds, version=ver, **kn)

    one = [dict(len=0, dir=3, data=0xA5)]
    two = [dict(len=0, dir=3, data=0xA5), dict(len=1, dir=2, data=0x1234)]
    S = lambda *i: ("sil", ["S-%02d" % x for x in i])
    Rq = lambda *i: ("req", ["REQ-%02d" % x for x in i])

    # ---- one probe per silent default
    tr, _ = bt({}, one, lat=[2, 0])
    add("P-S01", "fall of csb 2 lines after the COMMAND write (default 0)", tr, S(1), Rq(4))
    tr, _ = bt({}, one, lat=[40, 0])
    add("P-S01b", "fall of csb 40 lines after the COMMAND write", tr, S(1), Rq(4))
    tr, _ = bt({"csnidle": 1}, two, cmd2=("during", 2), idle=2)
    add("P-S02", "idle time CSNIDLE+1 exceeded by 2 lines with the second command pending", tr,
        S(2), Rq(7))
    tr, _ = bt({}, one, lead=[1, 0])
    add("P-S03", "lead time one line above (CSNLEAD+1) half periods", tr, S(3), Rq(5))
    tr, _ = bt({}, one, trail=[3, 0])
    add("P-S04", "trail time 3 lines above (CSNTRAIL+1) half periods", tr, S(4), Rq(6))
    tr, _ = bt({}, one, stretch=[{5: 2}])
    add("P-S05", "one SCK phase lengthened by 2 lines (stall reading)", tr, S(5), Rq(2))
    tr, _ = bt({"clkdiv": 1}, one, skew=[1, 0])
    add("P-S06", "sd_o[0] changes one line after the launch edge (CLKDIV = 1)", tr, S(6), Rq(9, 10))
    tr, _ = bt({"clkdiv": 1}, one, skew=[-1, 0])
    add("P-S06b", "sd_o[0] changes one line before the launch edge (CLKDIV = 1)", tr, S(6),
        Rq(9, 10))
    tr, inf = bt({}, one)
    tr.lines[inf["R"][0] - 1].sd_o ^= 1
    add("P-S06c", "sd_o[0] does not hold the last bit until the rise of csb", tr, S(6), Rq(9, 10))
    tr, inf = bt({}, one)
    tr.lines[1].sd_en = 0b0110
    add("P-S07", "sd_en[2:1] = 1 on an idle line", tr, S(7), Rq(11))
    tr, inf = bt({"cpha": 1, "csnlead": 2}, one)
    tr.lines[inf["F"][0]].sd_en = 0
    add("P-S07b", "CPHA = 1: sd_en[0] = 0 on the line of the fall of csb", tr, S(7), Rq(11))
    tr, _ = bt({"cpol": 1}, one, sck_pre=1)
    add("P-S08", "CPOL = 1: sck = 0 on line 0, 1 from line 1", tr, S(8), Rq(1))
    tr, inf = bt({"cpol": 1, "csnidle": 3}, one, pre=6, sck_pre=6)
    add("P-S09", "CPOL = 1: sck rises 2 lines before the first fall of csb, CSNIDLE = 3", tr,
        S(8, 9), Rq(1))
    tr, inf = bt({}, one)
    tr.lines[inf["F"][0]].st_active = 0
    add("P-S10", "st_active = 0 on the first line with csb = 0", tr, S(10), Rq(18))
    tr, _ = bt({}, two, cmd2=("during", 2), active="csb")
    add("P-S11", "second command written during the first; st_active falls between the "
        "transactions", tr, {"master": S(11), "eg": "clean"}, {"master": Rq(18), "eg": "clean"})
    tr, inf = bt({}, one)
    tr.lines[inf["F"][0] + 4].st_txstall = 1
    add("P-S12", "st_txstall = 1 on one line of the transaction", tr, S(12), Rq(17))
    tr, inf = bt({"fullcyc": 1}, one, rx_pick="B", rx_bits=[[1, 0, 1, 1, 0, 0, 1, 0], None])
    add("P-S13", "FULLCYC = 1: read word equals the values on the lines one half period after "
        "the sampling edges", tr, S(13), Rq(13))
    tr, _ = bt({}, one, no_rx=1)
    add("P-S14", "bidirectional command, no read before eot (EOT_CHECK = 0, default)", tr, S(14),
        Rq(16))
    add("P-S14b", "the same with EOT_CHECK = 1", tr, Rq(16), Rq(16), dict(EOT_CHECK=1))

    # ---- requirements and failure patterns
    tr, _ = bt({}, one)
    add("P-DEF", "default reading, one bidirectional byte", tr, "clean", "clean")
    tr, _ = bt({"cpol": 1, "cpha": 1, "fullcyc": 1, "csnlead": 3, "csntrail": 2, "csnidle": 1,
                "clkdiv": 1}, two, cmd2=("during", 3))
    add("P-DEF2", "default reading, two commands back to back, CLKDIV = 1", tr, "clean", "clean")
    tr, _ = bt({}, one)
    tr.lines[0].sck = 1
    add("P-R01a", "CPOL = 0: sck = 1 on line 0 (level before the first command is judged)", tr,
        ("req@", ["REQ-01"], 0), ("req@", ["REQ-01"], 0))
    tr, _ = bt({"cpol": 1}, one, sck_pre=1)
    tr.lines[1].sck, tr.lines[2].sck = 1, 0
    add("P-R01b", "CPOL = 1: sck returns from 1 to 0 before the first command", tr,
        ("req@", ["REQ-01"], 2), ("req@", ["REQ-01"], 0))
    tr, inf = bt({}, two, cmd2=("after", 6))
    tr.lines[inf["R"][0] + 2].sck = 1
    add("P-R01c", "sck pulse while csb = 1 between two commands", tr,
        ("req@", ["REQ-01"], inf["R"][0] + 2), Rq(1))
    tr, inf = bt({"clkdiv": 1}, one)
    t = inf["Ledge"][0][2]
    tr.lines[t + 1].sck ^= 1
    add("P-R02", "CLKDIV = 1: an active SCK phase of one line", tr, ("req@", ["REQ-02"], t + 1),
        Rq(2))
    tr, inf = bt({}, [dict(len=0, dir=2, data=0x5A)])
    t = inf["Tedge"][0][6]
    for l in tr.lines[t + 1: inf["R"][0]]:
        l.sck = 0
    for l in tr.lines:
        l.sd_i = 0xF
    add("P-R03a", "7 SCK pulses for LEN = 0", tr, Rq(3), Rq())
    tr, inf = bt({"csntrail": 2}, one)
    tr.lines[inf["Tedge"][0][-1] + 1].sck = 1
    add("P-R03b", "ninth SCK pulse for LEN = 0", tr, ("req@", ["REQ-03"], inf["Tedge"][0][-1] + 1),
        Rq(3))
    tr, _ = bt({}, one)
    tr.lines[1].csb = 0
    add("P-R04a", "csb = 0 before any COMMAND write", tr, ("req@", ["REQ-04"], 1),
        ("req@", ["REQ-04"], 1))
    tr, inf = bt({}, one)
    t = inf["R"][0] + 4
    for l in tr.lines[t: t + 3]:
        l.csb, l.st_active = 0, 1
    add("P-R04b", "second assertion of csb with one command issued", tr, ("req@", ["REQ-04"], t),
        ("req@", ["REQ-04"], t))
    tr, inf = bt({}, one)
    t = inf["Ledge"][0][3]
    tr.lines[t].sd_o ^= 1
    add("P-R09", "sd_o[0] wrong on a sampling-edge line", tr, ("req@", ["REQ-09", "REQ-10"], t),
        Rq(9))
    tr, inf = bt({}, one)
    t = inf["F"][0]
    tr.lines[t].sd_o ^= 1
    add("P-R09c", "CSNLEAD = 0, CLKDIV = 0: sd_o[0] wrong on the line of the fall of csb (the "
        "line before the first sampling edge); deferred check", tr,
        ("req@", ["REQ-09", "REQ-10"], t), ("req@", ["REQ-09", "REQ-10"], t))
    tr, inf = bt({"csnlead": 1}, one)
    tr.lines[inf["F"][0]].sd_o ^= 1
    add("P-R09d", "CSNLEAD = 1: sd_o[0] takes the first bit one line after the fall of csb", tr,
        ("sil", ["S-06"]), Rq(9, 10))
    tr, inf = bt({}, [dict(len=3, dir=2, data=0x11223344)])
    tr2, _ = bt({}, [dict(len=3, dir=2, data=0x44332211)])
    for a, b in zip(tr.lines, tr2.lines):
        a.sd_o = b.sd_o
    add("P-R09b", "bytes of the TXDATA word sent most significant byte first", tr, Rq(9), Rq(9))
    tr, inf = bt({}, one)
    t = inf["Ledge"][0][5]
    tr.lines[t].sd_en = 0
    add("P-R11a", "sd_en[0] = 0 on a sampling-edge line", tr, ("req@", ["REQ-11"], t), Rq(11))
    tr, inf = bt({}, one)
    tr.lines[t].sd_en = 3
    add("P-R11b", "sd_en[1] = 1 during a Standard-mode segment", tr, ("req@", ["REQ-11"], t),
        Rq(11))
    tr, inf = bt({}, one)
    tr.lines[t].sd_en = 0b1001
    add("P-R12", "sd_en[3] = 1 during a Standard-mode segment", tr, ("req@", ["REQ-12"], t), Rq(12))
    tr, inf = bt({}, one, rx_bits=[[1, 0, 1, 1, 0, 0, 1, 0], None])
    t = inf["rx"][0][0]
    tr.lines[t].event = ("R", inf["rx"][0][1] ^ 0x10)
    add("P-R13", "one bit of the read word differs from sd_i[1] (FULLCYC = 0)", tr,
        ("req@", ["REQ-13"], t), ("req@", ["REQ-13"], t))
    tr, inf = bt({}, one, rx_bits=[[1, 0, 1, 1, 0, 0, 1, 0], None])
    tr.lines[t].event = ("R", 0x4D)
    add("P-R13b", "read word bit-reversed within the byte", tr, Rq(13), Rq(13))
    tr, inf = bt({}, one)
    tr.lines[inf["rx"][0][0]].event = ("R", inf["rx"][0][1] | 0x00010000)
    add("P-R14", "non-zero padding in the read word", tr, Rq(14), Rq(14))
    tr, inf = bt({}, [dict(len=0, dir=2, data=0x5A)], eot_gap=30)
    tr.lines[inf["R"][0] + 9].event = ("R", 0)
    add("P-R15a", "RXDATA word after a TX-only command", tr, Rq(15), Rq(15))
    tr, inf = bt({}, [dict(len=0, dir=2, data=0x5A), dict(len=3, dir=3, data=0x01020304)],
                 cmd2=("after", 2))
    t = inf["Ledge"][1][20]
    tr.lines[inf["rx"][0][0]].event = None
    tr.lines[t].event = ("R", 0)
    add("P-R15b", "RXDATA word read before the last bit of its segment is sampled", tr,
        ("req@", ["REQ-15"], t), Rq(15))
    tr, inf = bt({}, two, cmd2=("after", 3))
    for l in tr.lines[inf["F"][1]: inf["R"][1]]:
        l.csb, l.sck, l.st_active = 1, 0, 0
    add("P-R08", "second command never executed, EOT_CHECK = 1", tr, Rq(8), Rq(), dict(EOT_CHECK=1))
    add("P-R08s", "the same, EOT_CHECK = 0 (default): no deadline in the specification layer", tr,
        S(14), Rq())
    tr, _ = bt({}, one)
    tr.lines[1].st_active = 1
    add("P-R17a", "st_active = 1 before any COMMAND write", tr, ("req@", ["REQ-17"], 1), Rq(17))
    tr, _ = bt({}, one)
    tr.lines[0].st_rxstall = 1
    add("P-R17b", "st_rxstall = 1 on line 0", tr, ("req@", ["REQ-17"], 0), Rq(17))
    tr, _ = bt({}, one)
    for l in tr.lines:
        l.st_active = 0
    add("P-R18", "st_active never 1, one command, EOT_CHECK = 1", tr, Rq(18), Rq(18),
        dict(EOT_CHECK=1))
    add("P-R18s", "the same, EOT_CHECK = 0 (default)", tr, S(14), Rq(18))
    tr, _ = bt({}, two, cmd2=("after", 4))
    for l in tr.lines:
        l.st_active = 0
    add("P-R18a", "st_active never 1, two commands: judged on the second fall of csb", tr, Rq(18),
        Rq(18))
    tr, inf = bt({"csnlead": 2}, one, lead=[-1, 0])
    add("P-R05", "lead time one line below the minimum", tr, Rq(5), Rq(5))
    tr, inf = bt({"csntrail": 2}, one, trail=[-1, 0])
    add("P-R06", "trail time one line below the minimum", tr, Rq(6), Rq(6))
    tr, inf = bt({"csnidle": 2}, two, cmd2=("during", 2), idle=-1)
    add("P-R07", "idle time one line below the minimum", tr, Rq(7), Rq(7))
    # ---- audit 01, section 4
    tr, inf = bt({}, one, lead=[3, 0], sdmin=2)
    add("P-A1a", "4.1: lead of 4 lines, every bit present only on the line before its sampling "
        "edge and on the edge line", tr, S(6), Rq(9, 10))
    tr, inf = bt({}, [dict(len=1, dir=2, data=0x1234)], stretch=[{15: 3}], sdmin=2)
    add("P-A1b", "4.1: LEN = 1, idle phase after bit 7 lengthened by 3 lines, data on E-1 and E "
        "only", tr, S(5, 6), Rq())
    tr, inf = bt({"clkdiv": 1}, one, sdmin=1)
    t = inf["Ledge"][0][4] - 1
    tr.lines[t].sd_o ^= 1
    add("P-A1c", "4.1 / 4.6: sd_o[0] wrong on the line before a sampling edge: reported for that "
        "line", tr, ("req@", ["REQ-09", "REQ-10"], t), Rq(9, 10))
    tr, inf = bt({}, one, eot_gap=16)
    F, Rr = inf["F"][0], inf["R"][0]
    quiet = T.Line(sck=0, csb=1, sd_o=0, sd_en=0, sd_i=0xF)
    tr2 = T.Trace(dict(tr.cfg), [l.copy() for l in tr.lines[:F]] + [quiet.copy() for _ in range(17)])
    tr2.lines[F].event = tr.lines[F].event          # the COMMAND write; the pins stay idle
    tr2.lines[-1].event = ("E",)
    add("P-A2a", "4.2: eot 16 quiet lines after the COMMAND write, command not yet executed", tr2,
        S(14), Rq())
    tr2 = T.Trace(dict(tr.cfg), [l.copy() for l in tr.lines[:Rr]] +
                  [tr.lines[Rr - 1].copy() for _ in range(40)])
    for l in tr2.lines:
        l.event = None if (l.event and l.event[0] in "RE") else l.event
    add("P-A2b", "4.2: csb never rises (no admissible eot)", tr2, ("open", ["command"]), Rq(6))
    tr2 = tr.copy()
    for l in tr2.lines[Rr:]:
        l.st_active = 1
        l.event = l.event if (l.event and l.event[0] == "R") else None
    add("P-A2c", "4.2: st_active never returns to 0 (no admissible eot)", tr2, ("open", ["active"]),
        ("open", ["active"]))
    tr2 = tr.copy()
    e = [i for i, l in enumerate(tr2.lines) if l.event == ("E",)][0]
    tr2.lines[e].st_active = 1
    add("P-A2d", "4.2: eot placed on a line with st_active = 1", tr2, "oob", "oob")
    tr, inf = bt({}, one, stretch=[{i: 2 for i in range(15)}])
    add("P-A3a", "4.3: CLKDIV = 0 with every SCK phase 3 lines (wrong divider, slow)", tr, S(5),
        Rq(2))
    tr, inf = bt({"clkdiv": 1}, one, stretch=[{i: -1 for i in range(15)}], lead=[0, 0])
    add("P-A7", "4.10: CLKDIV = 1 with SCK phases of one line (figure-foot formula)", tr, Rq(2),
        Rq(2))
    tr, inf = bt({"cpol": 1}, one, pre=3)
    for l in tr.lines[:inf["F"][0]]:
        l.sck = 0
    add("P-A4", "4.5: CPOL = 1: sck changes to 1 on the line of the first fall of csb", tr,
        S(8, 9), Rq(1))
    tr, inf = bt({}, one)
    tr.lines[inf["Ledge"][0][5]].sd_en = 0b1001
    add("P-A6", "4.9: sd_en[3] = 1 during the segment, SD32_CHECK = 0", tr, S(7), Rq(11),
        dict(SD32_CHECK=0))
    # ---- contract
    tr, inf = bt({}, one)
    e = [i for i, l in enumerate(tr.lines) if l.event == ("E",)][0]
    tr.lines[e].event, tr.lines[e - 3].event = None, ("E",)
    add("P-O4", "eot 13 lines after the last activity", tr, "oob", "oob")
    tr, inf = bt({}, one)
    tr.lines[inf["rx"][0][0]].event, tr.lines[inf["R"][0] + 5].event = None, tr.lines[inf["rx"][0][0]].event
    add("P-O5", "read 5 lines after the first rise of csb", tr, "oob", "oob")
    tr, inf = bt({}, one)
    tr.lines[inf["Ledge"][0][2]].sd_i ^= 2
    tr.lines[inf["Ledge"][0][2] + 1].sd_i ^= 0
    add("P-O6", "sd_i[1] changes on a sampling edge", tr, "oob", "oob")
    tr, _ = bt({"clkdiv": 2}, one)
    add("P-O1", "CLKDIV = 2", tr, "oob", "oob")
    return out


def outcome_ok(v, want, ver):
    if isinstance(want, dict):
        want = want[T.VERSIONS[ver]]
    if want == "oob":
        return v.cfg_oob
    if want[0] == "open":            # no verdict; the listed obligations are open
        return (not v.has_verdict and not v.cfg_oob and not v.spec_viol
                and all(i in v.open_ids for i in want[1]))
    if v.cfg_oob:
        return False
    if want[0] in ("req", "req@") and not v.has_verdict:      # a violation needs no eot
        return v.spec_viol and all(i in v[0] for i in want[1]) and \
            (want[0] == "req" or v.viol_line == want[2])
    if not v.has_verdict:
        return False
    if want == "clean":
        return not v.spec_viol and not v.silent_viol
    if want[0] == "sil":
        return not v.spec_viol and all(i in v[1] for i in want[1])
    if want[0] == "req":
        return v.spec_viol and all(i in v[0] for i in want[1])
    if want[0] == "req@":
        return v.spec_viol and all(i in v[0] for i in want[1]) and v.viol_line == want[2]
    raise ValueError(want)


def describe(v):
    if v.cfg_oob:
        return "cfg_oob " + ",".join(v.oob_ids)
    if not v.has_verdict and not v.spec_viol:
        return "NO VERDICT; open: " + ",".join(v.open_ids)
    s = (",".join(v[0]) + (" at line %d" % v.viol_line)) if v.spec_viol else "clean"
    if v[1]:
        s += "; " + ",".join(v[1])
    return s


# ---------------------------------------------------------------------------------------------
# SV simulation
# ---------------------------------------------------------------------------------------------
def stim_lines(tr):
    g = tr.cfg
    out = ["%d %d %d %d %d %d %d %d" % (len(tr.lines), g["cpol"] & 1, g["cpha"] & 1,
                                        g["fullcyc"] & 1, g["csnlead"] & 15, g["csntrail"] & 15,
                                        g["csnidle"] & 15, g["clkdiv"] & 0xFFFF)]
    for l in tr.lines:
        _, _, _, _, _, evd = M.events_of(l)
        evm = (1 if "T" in evd else 0) | (2 if "C" in evd else 0) | (4 if "R" in evd else 0) | \
              (8 if "E" in evd else 0)
        t = evd.get("T", ("T", 0, 0))
        c = evd.get("C", ("C", 0, 0, 0, 0))
        r = evd.get("R", ("R", 0))
        out.append("%d %d %x %x %x %d %d %d %d %x %x %d %d %d %d %x" % (
            l.sck, l.csb, l.sd_o, l.sd_en, l.sd_i, l.st_txstall, l.st_rxstall, l.st_active, evm,
            t[1], t[2], c[1], c[2] & 3, c[3] & 3, c[4] & 1, r[1]))
    return out


class Sim:
    def __init__(self, work):
        self.work = work
        self.cache = {}
        with open(os.path.join(work, "tb.sv"), "w") as f:
            f.write(TB)

    def run(self, P, traces):
        key = tuple(sorted(P.items()))
        stim = os.path.join(self.work, "stim.txt")
        outp = os.path.join(self.work, "out.txt")
        with open(stim, "w") as f:
            f.write("%d\n" % len(traces))
            for tr in traces:
                f.write("\n".join(stim_lines(tr)) + "\n")
        vvp = self.cache.get(key)
        if vvp is None:
            vvp = os.path.join(self.work, "sim%d.vvp" % len(self.cache))
            cmd = ["iverilog", "-g2012", "-o", vvp, "-s", "tb", '-DSTIM="%s"' % stim,
                   '-DOUT="%s"' % outp]
            cmd += ["-Ptb.%s=%d" % (k, v) for k, v in P.items()]
            cmd += [os.path.join(self.work, "tb.sv"), SV]
            r = subprocess.run(cmd, stderr=subprocess.PIPE, text=True)
            msgs = [m for m in r.stderr.splitlines()
                    if "constant selects in always_* processes are not fully supported" not in m
                    and "Case unique/unique0 qualities are ignored" not in m]
            if msgs:
                print("\n".join(msgs))
            if r.returncode:
                raise RuntimeError("iverilog failed")
            self.cache[key] = vvp
        subprocess.run(["vvp", "-n", vvp], check=True, stdout=subprocess.DEVNULL)
        rows = [tuple(int(x) for x in ln.split()) for ln in open(outp)]
        res, i = [], 0
        for tr in traces:
            res.append(rows[i: i + len(tr.lines)])
            i += len(tr.lines)
        assert i == len(rows), "SV output length mismatch"
        return res


def py_rows(tr, P):
    return [(o["exp_valid"], o["exp_csb"], o["exp_sck"], o["exp_sd0"], o["spec_viol"],
             o["req_viol"], o["silent_viol"], o["silent_id"], o["cfg_oob"], o["oob_id"],
             o["viol_prev"], o["verdict_valid"], o["open_id"])
            for o in M.run(tr, **P)]


def first_viol(rows):
    """Line the first violation is attributed to (the line of spec_viol minus viol_prev)."""
    for i, r in enumerate(rows):
        if r[4]:
            return i - r[10]
    return None


# ---------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--probes-only", action="store_true")
    a = ap.parse_args()
    if not shutil.which("iverilog"):
        print("iverilog not found")
        return 2
    fails = 0
    print("== 1. documentation self-test")
    if not M._selftest():
        fails += 1
    work = tempfile.mkdtemp(prefix="spi_host_equiv_")
    sim = Sim(work)

    print("== 2. probes")
    seen_req, seen_sil = set(), set()
    for ver in ("master", "eg"):
        pl = probes(ver)
        for strict in (0, 1):
            groups = {}
            for pr in pl:
                P = dict(DOC_VERSION=M.version_id(ver), STRICT=strict, **pr[5])
                groups.setdefault(tuple(sorted(P.items())), []).append(pr)
            for key, prs in groups.items():
                P = dict(key)
                sv = sim.run(P, [p[2] for p in prs])
                for pr, svr in zip(prs, sv):
                    name, what, tr, wd, ws, _ = pr
                    pyr = py_rows(tr, P)
                    v = M.judge_trace(tr, **P)
                    seen_req.update(v[0])
                    seen_sil.update(v[1])
                    ok = (svr == pyr) and outcome_ok(v, ws if strict else wd, ver)
                    fails += 0 if ok else 1
                    print("%s %-7s %-6s %-7s %s%s" % ("PASS" if ok else "FAIL", name, ver,
                                                      "STRICT" if strict else "default", describe(v),
                                                      "" if svr == pyr else "  [SV != Python]"))
    if a.probes_only:
        print("PROBES OK" if not fails else "PROBES FAILED (%d)" % fails)
        return 1 if fails else 0

    print("== 3. random traces, n = %d per class, seed %d" % (a.n, a.seed))
    total = 0
    for pi, PS in enumerate(PARAM_SETS):
        for ver in ("master", "eg"):
            rng = random.Random((a.seed << 8) ^ (pi * 7 + (ver == "eg")))
            P = dict(PS, DOC_VERSION=M.version_id(ver))
            batch = []   # (class, trace, expectation)
            cov = [0, 0]
            for _ in range(a.n):
                tr, info = build(rng, ver, PS)
                batch.append(("ACCEPT", tr, None))
                trd, _ = build(rng, ver, PS, default=True)
                batch.append(("DEFAULT", trd, None))
                det = M.det_mask(tr, **P)
                cand = [(i, p) for i, d in enumerate(det) for p in sorted(d)]
                dc = [(i, p) for i, d in enumerate(det) for p in M.PINS if p not in d
                      and tr.lines[i].csb == 0]
                if cand:
                    i, p = rng.choice(cand)
                    t2 = tr.copy()
                    t2.lines[i] = M.flip(t2.lines[i], p)
                    batch.append(("FLIP", t2, i))
                for i, d in enumerate(det):
                    cov[1] += 3
                    cov[0] += len(d & {"csb", "sck", "sd_o0"})
                if PS.get("STRICT", 0):
                    # independent of det_mask: every pin the default reading predicts
                    outs = M.run(tr, **P)
                    pv = [(i, p) for i, o in enumerate(outs) for b, p in
                          ((0, "csb"), (1, "sck"), (2, "sd_o0")) if (o["exp_valid"] >> b) & 1]
                    i, p = rng.choice(pv)
                    t2 = tr.copy()
                    t2.lines[i] = M.flip(t2.lines[i], p)
                    batch.append(("SFLIP", t2, i))
                if dc:
                    i, p = rng.choice(dc)
                    t2 = tr.copy()
                    t2.lines[i] = M.flip(t2.lines[i], p)
                    batch.append(("FLIPDC", t2, i))
                if info["rx"] and not tr.cfg["fullcyc"] and PS.get("RX_CHECK", 1):
                    t2 = tr.copy()
                    i, word = rng.choice(info["rx"])
                    t2.lines[i].event = ("R", word ^ (1 << rng.randrange(32)))
                    batch.append(("RXFLIP", t2, i))
                batch.append(("EVENT", mutate_events(rng, tr), None))
                batch.append(("RANDOM", random_trace(rng, ver), None))
                batch.append(("NOISE", noise(rng, tr), None))
            sv = sim.run(P, [b[1] for b in batch])
            stat = {}
            for (cls, tr, exp), svr in zip(batch, sv):
                pyr = py_rows(tr, P)
                v = M.judge_trace(tr, **P)
                seen_req.update(v[0])
                seen_sil.update(v[1])
                ok = svr == pyr
                fv = first_viol(pyr)
                if cls in ("ACCEPT", "DEFAULT"):
                    ok = ok and fv is None and not v.cfg_oob and v.has_verdict
                    if cls == "DEFAULT":
                        ok = ok and not v.silent_viol
                elif cls == "SFLIP":
                    ok = ok and (fv == exp or (v.cfg_oob and v[2].get(v.oob_ids[0], 1 << 30) <= exp))
                elif cls in ("FLIP", "RXFLIP"):
                    ok = ok and fv == exp
                    if cls == "RXFLIP":
                        ok = ok and (v[0] in (["REQ-13"], ["REQ-14"]))
                s = stat.setdefault(cls, [0, 0, 0])
                s[0] += 1
                s[1] += 0 if ok else 1
                s[2] += 1 if fv is not None else 0
                if not ok:
                    fails += 1
                    if fails <= 5:
                        path = os.path.join(work, "fail%d.trace" % fails)
                        try:
                            T.write(path, tr)
                        except Exception:
                            path = "(not representable)"
                        dl = next((i for i, (x, y) in enumerate(zip(svr, pyr)) if x != y), None)
                        print("  FAIL %s P=%s first SV/Py difference at line %s, first viol %s, "
                              "expected %s: %s" % (cls, P, dl, fv, exp, path))
                        if dl is not None:
                            print("    sv=%s py=%s" % (svr[dl], pyr[dl]))
                total += 1
            print("P%d %-6s %s" % (pi, ver, "  ".join("%s %d/fail %d/viol %d" % (k, *x)
                                                       for k, x in sorted(stat.items()))))
            print("          determined (csb, sck, sd_o[0]) line-pins of the ACCEPT traces: "
                  "%d of %d (%.1f%%)" % (cov[0], cov[1], 100.0 * cov[0] / max(1, cov[1])))
    print("traces: %d, failures: %d" % (total, fails))
    miss_r = [i for i in ["REQ-%02d" % x for x in range(1, 19)] if i not in seen_req]
    miss_s = [i for i in ["S-%02d" % x for x in range(1, 15)] if i not in seen_sil]
    print("requirement ids never reported:", miss_r or "none", "(REQ-19 has no check)")
    print("silent ids never reported:", miss_s or "none")
    if miss_r or miss_s:
        fails += 1
    if not a.keep and not fails:
        shutil.rmtree(work, ignore_errors=True)
    else:
        print("work directory:", work)
    print("EQUIV OK" if not fails else "EQUIV FAILED (%d)" % fails)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
