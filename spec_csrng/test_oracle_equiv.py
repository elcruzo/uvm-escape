#!/usr/bin/env python3
"""Self-check of spec_csrng/csrng_spec_oracle.sv (Icarus Verilog) against csrng_spec_model.py.

1. Documentation self-test (csrng_spec_model.doc_traces): every waveform and numeric example.
2. Probe table (PROBES): one trace per silent default S-01..S-19. Required: no specification
   violation and the listed silent id under the default parameters; a specification violation
   on the mapped REQ id under STRICT = 1.
3. Per parameter set and documentation version, random scenario traces written by a behavioural
   generator (class Gen) that plays CSRNG and its environment:
   3.1 DEFAULT : the default reading. Required: no specification violation and no silent id.
   3.2 ACCEPT  : one admissible reading drawn at random per trace (reseed-interval reading,
                 status alternatives, compliance-flag reading, handshake freedom, undefined
                 commands). Required: no specification violation (default parameters).
   3.3 Mutations of DEFAULT traces, each with the cycle and id the text forbids, or with the
       statement that the text tolerates it:
         DUPACK   second acknowledgement / acknowledgement with no command  REQ-05 / REQ-04
         NOACK    acknowledgement removed: next header accepted             REQ-03 (none if last)
         BADSTS   status outside the admissible set                         at the ack cycle
         ALTSTS   other status inside the admissible set                    tolerated at the ack
         FEWER    last genbits word removed                                 REQ-16 at the ack
         MORE     extra genbits_valid after glen words                      REQ-17
         TAGX     wrong tag in a transfer cycle with a defined stream       REQ-21
         TAGW     tag changed while valid waits for ready                   tolerated, S-06
         FIPSX    genbits_fips flipped in a transfer cycle, flag known      REQ-22
         FIPSW    genbits_fips flipped while valid waits                    tolerated, S-07
         GBIDLE   genbits_valid with no command in progress                 REQ-18
         ESIDLE   es_req with no command in progress                        REQ-23
         ESDROP   es_req dropped before es_ack              REQ-24 (master) / S-16 (earlgrey)
         NOSEED   entropy handshake removed                                 REQ-25 at the ack
   3.4 NOISE / RANDOM: agreement only.
   3.5 OOB: enable = 0: cfg_oob = 1 and no verdict.
4. For every trace SV and Python must agree cycle by cycle on spec_viol, req_viol, silent_viol,
   silent_id, cfg_oob, exp_sts_valid, exp_sts, exp_fips_valid, exp_fips.

Usage: python3 spec_csrng/test_oracle_equiv.py [--n N] [--seed S]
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
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import csrng_spec_model as M  # noqa: E402
import csrng_trace  # noqa: E402

SV = os.environ.get("CSRNG_ORACLE_SV", os.path.join(HERE, "csrng_spec_oracle.sv"))
T4, F4 = 0x6, 0x9
L, COL = M.L, M.COL

TB = r"""
`timescale 1ns/1ps
`default_nettype none
module tb;
  parameter int DOC_VERSION = 0, CNT_W = 32, MUBI_TRUE = 6;
  parameter bit STRICT = 0, ERR_TAINT = 1, FIPS_CONST = 0, INST_SEQ_ONLY = 0;
  reg clk = 0, rst_n = 0;
  reg enable, fips_force_en, fips_force; reg [31:0] reseed_interval;
  reg req_valid, req_ready; reg [31:0] req_bus; reg rsp_ack; reg [2:0] rsp_sts;
  reg gb_valid, gb_ready, gb_fips; reg [2:0] gb_tag; reg es_req, es_ack, es_fips;
  wire spec_viol, silent_viol, cfg_oob, exp_sts_valid, exp_fips, exp_fips_valid;
  wire [25:0] req_viol; wire [23:0] silent_id; wire [2:0] exp_sts;
  csrng_spec_oracle #(.DOC_VERSION(DOC_VERSION), .STRICT(STRICT), .ERR_TAINT(ERR_TAINT),
                      .FIPS_CONST(FIPS_CONST), .INST_SEQ_ONLY(INST_SEQ_ONLY), .CNT_W(CNT_W),
                      .MUBI_TRUE(MUBI_TRUE[3:0])) dut (.*);
  always #5 clk = ~clk;
  integer fd, r, rst;
  reg [1023:0] fn;
  initial begin
    if (!$value$plusargs("stim=%s", fn)) $finish;
    fd = $fopen(fn, "r");
    enable = 1; fips_force_en = 0; fips_force = 0; reseed_interval = 0;
    req_valid = 0; req_ready = 0; req_bus = 0; rsp_ack = 0; rsp_sts = 0; gb_valid = 0;
    gb_ready = 0; gb_fips = 0; gb_tag = 0; es_req = 0; es_ack = 0; es_fips = 0;
    while (!$feof(fd)) begin
      r = $fscanf(fd, "%d %d %d %d %h %d %d %h %d %d %d %d %d %d %d %d %d\n", rst, enable,
                  fips_force_en, fips_force, reseed_interval, req_valid, req_ready, req_bus,
                  rsp_ack, rsp_sts, gb_valid, gb_ready, gb_fips, gb_tag, es_req, es_ack,
                  es_fips);
      if (r != 17) begin
        if (!$feof(fd)) $display("STIM ERROR");
        $finish;
      end
      if (rst != 0) begin
        rst_n = 0; @(posedge clk); #1; rst_n = 1; $display("R");
      end else begin
        @(posedge clk); #1;
        $display("%b %h %b %h %b %b %0d %b %b", spec_viol, req_viol, silent_viol, silent_id,
                 cfg_oob, exp_sts_valid, exp_sts, exp_fips_valid, exp_fips);
      end
    end
    $finish;
  end
endmodule
`default_nettype wire
"""


def fmt(o):
    return (f"{o['spec_viol']} {o['req_viol']:07x} {o['silent_viol']} {o['silent_id']:06x} "
            f"{o['cfg_oob']} {o['exp_sts_valid']} {o['exp_sts']} {o['exp_fips_valid']} "
            f"{o['exp_fips']}")


# =====================================================================================
# Behavioural generator: CSRNG under one admissible reading, plus its environment
# =====================================================================================
class Gen:
    """Writes a legal trace. default=True: the default reading of silent_defaults.md."""

    def __init__(self, rng, version, default=True, err_taint=False, cfg=None, fips_const=False,
                 seq_only=False):
        self.r, self.eg, self.default, self.err_taint = rng, version == "eg", default, err_taint
        r = rng
        self.cfg = dict(M.DEFAULT_CFG)
        self.cfg["reseed_interval"] = r.choice([0, 1, 2, 3, 5, 0xFFFFFFFF, 0xFFFFFFFF])
        self.cfg["fips_force_en"] = int(r.random() < 0.3)
        self.cfg["fips_force"] = int(r.random() < 0.4)
        if cfg:
            self.cfg.update(cfg)
        nd = not default
        # readings
        self.k_off = r.choice([-1, 0, 1]) if nd else 0
        self.uni_sts = r.choice([0, 3]) if nd else 3
        self.bad_sts = r.choice([1, 3]) if nd else 1
        self.prio_rand = nd and r.random() < 0.5
        self.fips_res = r.choice(["replace", "and", "or"]) if nd else "replace"
        self.fips_res_t = r.choice(["zero", "keep"]) if nd else "zero"
        self.fips_upd = r.choice(["keep", "zero"]) if nd else "keep"
        self.eg_fips_inv = nd and self.eg and r.random() < 0.3
        self.ready_free = nd and r.random() < 0.5
        self.hold_free = nd and r.random() < 0.5
        self.early = nd and r.random() < 0.4
        self.seeds2 = nd and r.random() < 0.3
        self.es_drop = nd and self.eg and r.random() < 0.4
        self.undef_free = nd and r.random() < 0.6
        self.eg_sts2 = nd and self.eg and r.random() < 0.15
        self.ins2_sts = r.choice([3, 1]) if (nd and not seq_only) else 3
        self.es_spont = nd and r.random() < 0.3      # entropy requests outside seeded commands
        self.offer = nd and r.random() < 0.3         # a word offered after glen, never taken
        self.fips_flip = nd and not fips_const and r.random() < 0.3
        self.true_as_false = nd and r.random() < 0.3  # flag0 = 0x6 not read as "true"
        self.es_hold = nd and r.random() < 0.5       # request of a rejected command held on
        # design state
        self.inst, self.cnt, self.c, self.taint = 0, 0, 0, 0
        self.cyc = []
        self.open = False
        # meta for mutations
        self.acks, self.idle, self.gb_x, self.gb_w = [], [], [], []
        self.more, self.es_w, self.seeded, self.busy_plain = [], [], [], []
        self.upd_busy = []

    # ---- cycle emission
    def emit(self, **kw):
        if "gb_ready" not in kw:
            kw["gb_ready"] = int(self.r.random() < 0.6)
        self.cyc.append(L(**kw))
        return len(self.cyc) - 1

    def idle_cycle(self, **kw):
        if self.es_spont and self.r.random() < 0.3 and "es_req" not in kw:
            ack = self.r.getrandbits(1)
            kw.update(es_req=1, es_ack=ack, es_fips=ack & self.r.getrandbits(1))
        t = self.emit(req_ready=int(self.r.random() < 0.8), **kw)
        return t

    def busy_ready(self, gen):
        if gen or self.ready_free:
            return int(self.r.random() < 0.5)
        return 0

    # ---- one command
    def command(self):
        r = self.r
        for _ in range(r.choice([0, 0, 1, 2])):
            self.idle.append(self.idle_cycle())
        # choose the command
        x = r.random()
        if not self.inst:
            acmd = M.ACMD_INS if x < 0.6 else r.choice([2, 3, 4, 5, 5, 0, 7, 15])
        else:
            acmd = (M.ACMD_GEN if x < 0.5 else M.ACMD_RES if x < 0.62 else M.ACMD_UPD
                    if x < 0.72 else M.ACMD_UNI if x < 0.82 else M.ACMD_INS if x < 0.9
                    else r.choice([0, 6, 9, 15]))
        clen = 0 if r.random() < 0.55 else r.randint(1, 12)
        if r.random() < 0.03:
            clen = r.randint(13, 15)
        flag0 = r.choice([T4, F4])
        if r.random() < 0.04:
            flag0 = r.choice([0, 1, 5, 0xA, 0xF])
        glen = r.choice([0, 1, 1, 2, 2, 3, 4, 7, 8, 9]) if r.random() < 0.97 else r.randint(10, 40)
        is_ins, is_res, is_gen = acmd == 1, acmd == 2, acmd == 3
        is_upd, is_uni = acmd == 4, acmd == 5
        valid = 1 <= acmd <= 5
        f_inv = (is_ins or is_res) and flag0 not in (T4, F4)
        undef = f_inv or clen > 12 or (self.eg and is_gen and glen == 0)

        # ---- outcome under the reading
        n = self.cfg["reseed_interval"]
        k = n + self.k_off
        errs = []
        if not valid:
            errs = [1] if self.inst else [self.bad_sts]
        elif is_ins:
            errs = [self.ins2_sts] if self.inst else []
        elif is_res or is_upd:
            errs = [] if self.inst else [3]
        elif is_uni:
            errs = [] if self.inst or self.uni_sts == 0 else [3]
        else:
            if not self.inst:
                errs.append(3)
            if glen == 0:
                errs.append(2)       # default reading in earlgrey as well (S-11)
            if self.cnt >= k:
                errs.append(4)
        sts = 0 if not errs else (r.choice(errs) if self.prio_rand else errs[0])
        nwords = glen if (is_gen and sts == 0) else 0
        legal = sts == 0
        anomaly = False
        if self.taint:
            sts = r.choice([0, 0, 1, 2, 3, 4, 5, 7])
            if is_uni:
                sts = r.choice([0, 3])
            nwords = glen if (is_gen and sts == 0) else 0
        elif undef and self.undef_free:
            sts = r.choice([0, 0, 1, 2, 3, 4, 6])
            if self.eg and is_gen and glen == 0:
                nwords = r.choice([0, 0, 1, 3])
            else:
                nwords = glen if (is_gen and sts == 0) else 0
        elif self.eg_sts2 and not is_gen and r.random() < 0.3:
            sts, anomaly = 2, True
        as_false = flag0 == T4 and self.true_as_false and (is_ins or is_res)
        want_seed = (is_ins or is_res) and (flag0 != T4 or as_false) and (
            sts == 0 or (not self.default and r.random() < 0.3))
        if f_inv and sts == 0 and not self.default and r.random() < 0.5:
            want_seed = False       # an invalid flag0 encoding read as "true"

        # ---- command words
        h = M.hdr(acmd, clen, flag0, glen)
        early_ack = (self.early and not want_seed and nwords == 0 and r.random() < 0.5
                     and not (self.eg and is_gen and glen == 0 and nwords))
        first_t = None
        if early_ack and self.cyc and self.cyc[-1][3]:
            self.idle_cycle()             # two adjacent acknowledgements are not two pulses
        for w in range(clen + 1):
            bus = h if w == 0 else r.getrandbits(32)
            for _ in range(r.choice([0, 0, 0, 1, 2])):
                t = self.emit(req_valid=1, req_ready=0, req_bus=bus)
                if w == 0:
                    self.idle.append(t)
            kw = {}
            if early_ack and w == clen:
                kw = dict(rsp_ack=1, rsp_sts=sts)
            t = self.emit(req_valid=1, req_ready=1, req_bus=bus, **kw)
            if w == 0:
                first_t = t
        rdy = lambda: self.busy_ready(is_gen)  # noqa: E731
        es_seen, es_fips_last = 0, 0
        cmd = dict(acmd=acmd, clen=clen, flag0=flag0, glen=glen, sts=sts, hdr_t=first_t,
                   nwords=nwords)
        if not early_ack:
            for _ in range(r.choice([0, 1, 1, 2])):
                t = self.emit(req_ready=rdy())
                self.busy_plain.append(t)
                if is_upd:
                    self.upd_busy.append(t)
            # ---- entropy
            hold = False
            if want_seed:
                es_cycles = []
                for s in range(2 if (self.seeds2 and r.random() < 0.5) else 1):
                    wait = r.choice([0, 1, 2, 3, 5])
                    for q in range(wait):
                        if self.es_drop and q > 0 and r.random() < 0.3:
                            es_cycles.append(self.emit(req_ready=rdy()))
                        else:
                            t = self.emit(req_ready=rdy(), es_req=1)
                            es_cycles.append(t)
                            if q >= 1 and s == 0:
                                self.es_w.append(t)
                    if sts != 0 and self.es_hold and s == 0:
                        hold = True           # acknowledged before the seed arrives
                        break
                    es_fips_last = r.getrandbits(1)
                    es_cycles.append(self.emit(req_ready=rdy(), es_req=1, es_ack=1,
                                               es_fips=es_fips_last))
                    es_seen += 1
                    for _ in range(r.choice([0, 1, 1])):
                        self.emit(req_ready=rdy())
                cmd["es_cycles"] = es_cycles
            # ---- compliance flag for the words of this command (state before the command,
            #      updated below for Instantiate / Reseed / Update only)
            # ---- genbits
            last_x = None
            force_now = self.cfg["fips_force_en"] and self.cfg["fips_force"]
            spurious = anomaly and r.random() < 0.5
            if spurious:
                self.emit(req_ready=rdy(), gb_valid=1, gb_ready=1, gb_tag=7, gb_fips=0)
            for j in range(nwords):
                tag = j if j <= 6 else r.choice([7, 7, 0, 3])
                if self.fips_flip and not force_now and r.random() < 0.3:
                    self.c = 1 - self.c
                for _ in range(r.choice([0, 0, 1, 2])):
                    self.emit(req_ready=rdy())
                waits = r.choice([0, 0, 1, 2, 3])
                q = 0
                while q < waits:
                    if self.hold_free and r.random() < 0.25:
                        v = r.random()
                        if v < 0.4:
                            self.emit(req_ready=rdy(), gb_ready=0)          # valid dropped
                        elif v < 0.7:
                            self.emit(req_ready=rdy(), gb_valid=1, gb_ready=0,
                                      gb_tag=r.randint(0, 7), gb_fips=self.c)
                        else:
                            self.emit(req_ready=rdy(), gb_valid=1, gb_ready=0, gb_tag=tag,
                                      gb_fips=1 - self.c)
                    else:
                        t = self.emit(req_ready=rdy(), gb_valid=1, gb_ready=0, gb_tag=tag,
                                      gb_fips=self.c)
                        self.gb_w.append((t, j))
                    q += 1
                same = (self.early and j == nwords - 1 and r.random() < 0.4)
                kw = dict(rsp_ack=1, rsp_sts=sts) if same else {}
                last_x = self.emit(req_ready=rdy(), gb_valid=1, gb_ready=1, gb_tag=tag,
                                   gb_fips=self.c, **kw)
                self.gb_x.append((last_x, j, len(self.acks)))
                if same:
                    early_ack = True
            if not early_ack:
                gap = []
                for _ in range(r.choice([1, 1, 2, 3])):
                    kw = {}
                    if hold:
                        kw = dict(es_req=1)
                    elif is_gen and self.offer and r.random() < 0.4 and not self.taint \
                            and not (self.eg and glen == 0):
                        kw = dict(gb_valid=1, gb_ready=0, gb_tag=r.randint(0, 7))
                    gap.append(self.emit(req_ready=rdy(), **kw))
                if is_gen and nwords == glen and sts == 0:
                    self.more += gap
                kw = dict(es_req=1) if hold else {}
                ack_t = self.emit(req_ready=rdy(), rsp_ack=1, rsp_sts=sts, **kw)
                if hold:
                    for _ in range(r.choice([0, 1, 2])):
                        self.emit(req_ready=int(r.random() < 0.8), es_req=1)
                    self.emit(req_ready=int(r.random() < 0.8), es_req=1, es_ack=1,
                              es_fips=r.getrandbits(1))
            else:
                ack_t = len(self.cyc) - 1
            cmd["last_x"] = last_x
        else:
            ack_t = len(self.cyc) - 1
        cmd["ack_t"] = ack_t
        cmd["es_seen"] = es_seen
        self.acks.append(cmd)
        if want_seed and sts == 0 and es_seen == 1 and flag0 == F4:
            self.seeded.append(len(self.acks) - 1)

        # ---- state effects
        force = self.cfg["fips_force_en"] and self.cfg["fips_force"]
        was_inst = self.inst
        if self.taint:
            if is_uni and sts in (0, 3):
                self.inst, self.cnt, self.taint = 0, 0, 0
            elif sts == 0 and (is_ins or is_res or is_upd):
                self.c = r.getrandbits(1)
            return
        if anomaly:
            self.taint = 1
            return
        if sts == 0:
            eff = legal or (undef and (self.inst or is_ins))
            if not eff:
                pass
            elif is_ins or is_res:
                e = es_fips_last if es_seen else 0
                if self.eg_fips_inv and es_seen:
                    e = 1 - e
                if force:
                    self.c = 1
                elif f_inv and not self.default:
                    self.c = r.getrandbits(1)
                elif flag0 == T4 and not as_false:
                    self.c = 0 if (is_ins or self.fips_res_t == "zero") else self.c
                elif is_ins or self.fips_res == "replace":
                    self.c = e
                elif self.fips_res == "and":
                    self.c &= e
                else:
                    self.c |= e
                if es_seen > 1:
                    self.c = r.getrandbits(1) if not force else 1
                self.inst, self.cnt = 1, 0
            elif is_gen:
                if not (self.eg and glen == 0) or r.random() < 0.5:
                    self.cnt += 1
            elif is_upd:
                if self.fips_upd == "zero":
                    self.c = 0
            elif is_uni:
                self.inst, self.cnt, self.c = 0, 0, 0
        elif self.err_taint and not (is_uni and sts == 3):
            self.taint = 1

    def run(self, ncmd):
        self.idle.append(self.idle_cycle())
        for _ in range(ncmd):
            self.command()
        for _ in range(self.r.choice([1, 2, 3])):
            self.idle.append(self.idle_cycle())
        return self.cfg, self.cyc


def gen_trace(rng, version, default=True, err_taint=False, ncmd=None, cfg=None, **kw):
    g = Gen(rng, version, default, err_taint, cfg, **kw)
    g.run(ncmd if ncmd is not None else rng.randint(3, 10))
    return g


def state_before(cfg, cycles, version, params, t):
    o = M.Oracle(cfg, version, **params)
    for c in cycles[:t]:
        o.step(c)
    return o


def mutate(cycles, t, **kw):
    c = list(cycles)
    row = list(c[t])
    for k, v in kw.items():
        row[COL[k]] = int(v)
    c[t] = tuple(row)
    return c


# =====================================================================================
# Probe table: one trace per silent default
# =====================================================================================
def probes():
    """[(silent id, name, version or None, cfg, cycles, params)]"""
    B, P = M.Builder, []
    INS, RES, GEN, UPD, UNI = 1, 2, 3, 4, 5

    def inst_t():
        return B().idle(1).cmd(INS, 0, T4).busy(1).ack(0).idle(1)

    # S-01 req_ready high between the last word and the acknowledgement (non-Generate)
    b = B().idle(1).cmd(INS, 0, T4).busy(1).busy(1, req_ready=1).ack(0).idle(2)
    P.append((1, "req_ready high while an Instantiate is in progress", None, {}, b.c, {}))
    # S-02 acknowledgement in the cycle of the header
    b = B().idle(1).cmd(UNI, 0, F4, rsp_ack=1, rsp_sts=3).idle(2)
    P.append((2, "acknowledgement in the header cycle", None, {}, b.c, {}))
    # S-03 genbits_valid before the last command word
    b = inst_t()
    b.c.append(L(req_valid=1, req_ready=1, req_bus=M.hdr(GEN, 1, F4, 1), gb_valid=1, gb_ready=1,
                 gb_tag=0))
    b.c.append(L(req_valid=1, req_ready=1, req_bus=0x1234))
    b.busy(1).ack(0).idle(2)
    P.append((3, "genbits word in the header cycle of a Generate with clen 1", None, {}, b.c,
              {}))
    # S-04 acknowledgement in the cycle of the last genbits transfer
    b = inst_t().cmd(GEN, 0, F4, 1).busy(1)
    b.c.append(L(gb_valid=1, gb_ready=1, gb_tag=0, rsp_ack=1))
    b.idle(2)
    P.append((4, "acknowledgement in the cycle of the last genbits transfer", None, {}, b.c,
              {}))
    # S-05 genbits_valid dropped before the transfer
    b = inst_t().cmd(GEN, 0, F4, 1).busy(1)
    b.c += [L(gb_valid=1, gb_tag=0), L(), L(gb_valid=1, gb_ready=1, gb_tag=0)]
    b.busy(1).ack(0).idle(2)
    P.append((5, "genbits_valid dropped while genbits_ready is low", None, {}, b.c, {}))
    # S-06 tag changes while valid waits
    b = inst_t().cmd(GEN, 0, F4, 1).busy(1)
    b.c += [L(gb_valid=1, gb_tag=5), L(gb_valid=1, gb_ready=1, gb_tag=0)]
    b.busy(1).ack(0).idle(2)
    P.append((6, "gb_tag differs in a waiting cycle", None, {}, b.c, {}))
    # S-07 fips changes while valid waits
    b = inst_t().cmd(GEN, 0, F4, 1).busy(1)
    b.c += [L(gb_valid=1, gb_tag=0, gb_fips=1), L(gb_valid=1, gb_ready=1, gb_tag=0, gb_fips=0)]
    b.busy(1).ack(0).idle(2)
    P.append((7, "genbits_fips differs in a waiting cycle", None, {}, b.c, {}))
    # S-08 Uninstantiate of a fresh instance acknowledged with SUCCESS
    b = B().idle(1).cmd(UNI, 0, F4).busy(1).ack(0).idle(2)
    P.append((8, "Uninstantiate without Instantiate: SUCCESS", None, {}, b.c, {}))
    # S-09 reseed interval 1: second Generate succeeds (K = N + 1)
    b = inst_t()
    for _ in range(2):
        b.cmd(GEN, 0, F4, 1).busy(1).word(0, 0).busy(1).ack(0).idle(1)
    P.append((9, "RESEED_INTERVAL = 1: two Generates succeed", None, dict(reseed_interval=1),
              b.c, {}))
    # S-10 earlgrey: INVALID_GEN_CMD for an Update
    b = inst_t().cmd(UPD, 0, F4).busy(1).ack(2).idle(2)
    P.append((10, "earlgrey: Update acknowledged with INVALID_GEN_CMD", "eg", {}, b.c, {}))
    # S-11 earlgrey: Generate with glen 0 acknowledged with SUCCESS
    b = inst_t().cmd(GEN, 0, F4, 0).busy(1).ack(0).idle(2)
    P.append((11, "earlgrey: Generate with glen 0: SUCCESS", "eg", {}, b.c, {}))
    # S-12 invalid flag0 encoding: Instantiate rejected
    b = B().idle(1).cmd(INS, 0, 0x3).busy(1).ack(1).idle(2)
    P.append((12, "Instantiate with flag0 = 0x3 acknowledged with an error", None, {}, b.c, {}))
    # S-13 clen 13: Update rejected
    b = inst_t().cmd(UPD, 13, F4).busy(1).ack(1).idle(2)
    P.append((13, "Update with clen 13 acknowledged with an error", None, {}, b.c, {}))
    # S-14 compliance flag after an Update differs from the flag before it
    b = B().idle(1).cmd(INS, 0, F4).busy(1).seed(1, 1).busy(1).ack(0).idle(1)
    b.cmd(UPD, 0, F4).busy(1).ack(0).idle(1)
    b.cmd(GEN, 0, F4, 1).busy(1).word(0, 0).busy(1).ack(0).idle(2)
    P.append((14, "genbits_fips 0 after seed with es_fips 1 and an Update", None, {}, b.c, {}))
    # S-15 second entropy request inside one command
    b = B().idle(1).cmd(INS, 0, F4).busy(1).seed(1, 1).seed(1, 1).busy(1).ack(0).idle(2)
    P.append((15, "two seeds for one Instantiate", None, {}, b.c, {}))
    # S-16 earlgrey: es_req dropped before es_ack
    b = B().idle(1).cmd(INS, 0, F4).busy(1)
    b.c += [L(es_req=1), L()]
    b.seed(1, 1).busy(1).ack(0).idle(2)
    P.append((16, "earlgrey: es_req dropped before es_ack", "eg", {}, b.c, {}))
    # S-17 reserved acmd on a fresh instance acknowledged with INVALID_CMD_SEQ
    b = B().idle(1).cmd(0x7, 0, F4).busy(1).ack(3).idle(2)
    P.append((17, "reserved acmd without Instantiate: INVALID_CMD_SEQ", None, {}, b.c, {}))
    # S-18 ERR_TAINT = 1: status after an error does not follow the unchanged state
    b = inst_t().cmd(0x7, 0, F4).busy(1).ack(1).idle(1).cmd(UPD, 0, F4).busy(1).ack(3).idle(2)
    P.append((18, "Update rejected after an INVALID_ACMD error", None, {}, b.c,
              dict(ERR_TAINT=1)))
    # S-19 Generate with glen 0 on a fresh instance: INVALID_GEN_CMD instead of INVALID_CMD_SEQ
    b = B().idle(1).cmd(GEN, 0, F4, 0).busy(1).ack(2).idle(2)
    P.append((19, "master: glen 0 without Instantiate: INVALID_GEN_CMD", "master", {}, b.c, {}))
    # S-20 flag0 = MUBI_TRUE (0x6) and an entropy request: the value is not read as "true"
    b = B().idle(1).cmd(INS, 0, T4).busy(1).seed(1, 0).busy(1).ack(0).idle(2)
    P.append((20, "Instantiate with flag0 = 0x6 requests entropy", None, {}, b.c, {}))
    # S-21 wrong tag in a transfer cycle (block order rests on the standard, not on the text)
    b = B().idle(1).cmd(INS, 0, F4).busy(1).seed(1, 0).busy(1).ack(0).idle(1)
    b.cmd(GEN, 0, F4, 2).busy(1).word(1, 0).word(0, 0).busy(1).ack(0).idle(2)
    P.append((21, "words of a Generate in swapped order", None, {}, b.c, {}))
    # S-22 entropy request with no command in progress, and during a Generate
    b = B().idle(1)
    b.c.append(L(req_ready=1, es_req=1, es_ack=1))
    b.idle(2)
    P.append((22, "es_req while idle", None, {}, b.c, {}))
    b = B().idle(1).cmd(INS, 0, F4).busy(1).seed(1, 0).busy(1).ack(0).idle(1)
    b.cmd(GEN, 0, F4, 1).busy(1)
    b.c.append(L(es_req=1, es_ack=1))
    b.word(0, 0).busy(1).ack(0).idle(2)
    P.append((22, "es_req during a Generate", None, {}, b.c, {}))
    # S-23 a word offered and never taken (audit trace H7b), and genbits_valid while idle
    b = B().idle(1).cmd(INS, 0, F4).busy(1).seed(1, 0).busy(1).ack(0).idle(1)
    b.cmd(GEN, 0, F4, 2).busy(1).word(0, 0).word(1, 0)
    b.c += [L(gb_valid=1, gb_tag=2), L(gb_valid=1, gb_tag=2), L()]
    b.ack(0).idle(2)
    P.append((23, "third word offered for glen 2, never taken", None, {}, b.c, {}))
    b = B().idle(1)
    b.c.append(L(req_ready=1, gb_valid=1))
    b.idle(2)
    P.append((23, "genbits_valid without genbits_ready while idle", None, {}, b.c, {}))
    # S-24 compliance flag changes between two words of one Generate
    b = B().idle(1).cmd(INS, 0, F4).busy(1).seed(1, 1).busy(1).ack(0).idle(1)
    b.cmd(GEN, 0, F4, 2).busy(1).word(0, 1).word(1, 0).busy(1).ack(0).idle(2)
    P.append((24, "genbits_fips 1 then 0 inside one Generate", None, {}, b.c,
              dict(FIPS_CONST=0)))
    return P


def xprobes():
    """Probes of the audit corrections: [(name, version or None, cfg, cycles, params,
    REQ ids expected, silent ids expected)]. None for the silent ids: not checked."""
    B, X = M.Builder, []
    INS, RES, GEN, UPD, UNI = 1, 2, 3, 4, 5

    def seeded_inst(fips=0):
        return B().idle(1).cmd(INS, 0, F4).busy(1).seed(1, fips).busy(1).ack(0).idle(1)

    # item 2: seeded command rejected before es_ack; es_req held (clean) or dropped
    def rejected(hold):
        b = seeded_inst().cmd(INS, 0, F4).busy(1)
        b.c.append(L(es_req=1))
        b.c.append(L(es_req=1, rsp_ack=1, rsp_sts=3))
        if hold:
            b.c += [L(req_ready=1, es_req=1), L(req_ready=1, es_req=1, es_ack=1)]
        b.idle(2)
        return b.c
    X.append(("I2 rejected Instantiate, es_req held until es_ack", None, {}, rejected(True),
              {}, [], []))
    X.append(("I2b rejected Instantiate, es_req dropped", "master", {}, rejected(False), {},
              ["REQ-24"], None))
    X.append(("I2b rejected Instantiate, es_req dropped", "eg", {}, rejected(False), {}, [],
              ["S-16"]))
    # item 7: SUCCESS before the command data; acknowledgement two cycles wide over a header
    b = B().idle(1).cmd(INS, 12, T4)
    M.setc(b.c, 1, rsp_ack=1)
    b.idle(2)
    X.append(("I7a SUCCESS in the header cycle of a command with 12 data words (audit P7)",
              None, {}, b.c, {}, ["REQ-06"], None))
    b = B().idle(1).cmd(RES, 12, F4)
    M.setc(b.c, 1, rsp_ack=1, rsp_sts=3)
    b.idle(2)
    X.append(("I7a2 error status in the header cycle (not judged: blind spot)", None, {}, b.c,
              {}, [], ["S-02"]))
    b = B().idle(1).cmd(INS, 0, F4).busy(1).seed(1, 0).busy(1).ack(0)
    b.cmd(UNI, 0, F4, rsp_ack=1)
    b.idle(2)
    X.append(("I7b acknowledgement high in the cycle before and in a header cycle (audit P8)",
              None, {}, b.c, {}, ["REQ-05"], None))
    # item 4: status after an error
    b = seeded_inst().cmd(0x7, 0, F4).busy(1).ack(1).idle(1).cmd(UPD, 0, F4).busy(1).ack(3)
    b.idle(2)
    X.append(("I4 Update rejected after an error (audit P3)", None, {}, b.c, {}, [], ["S-18"]))
    X.append(("I4 Update rejected after an error, ERR_TAINT = 0", None, {}, b.c,
              dict(ERR_TAINT=0), ["REQ-07"], None))
    # item 5: K = N after Instantiate and N - 1 after Reseed (audit P9)
    b = seeded_inst()
    for st in (0, 0, 4):
        b.cmd(GEN, 0, F4, 1).busy(1)
        if st == 0:
            b.word(0, 0)
        b.busy(1).ack(st).idle(1)
    b.cmd(RES, 0, F4).busy(1).seed(1, 0).busy(1).ack(0).idle(1)
    for st in (0, 4):
        b.cmd(GEN, 0, F4, 1).busy(1)
        if st == 0:
            b.word(0, 0)
        b.busy(1).ack(st).idle(1)
    X.append(("I5 interval 2: two Generates after Instantiate, one after Reseed", None,
              dict(reseed_interval=2), b.c, dict(ERR_TAINT=0), [], ["S-09"]))
    # item 5: a rejected Generate counted (audit P12), default and ERR_TAINT = 0
    b = seeded_inst().cmd(GEN, 0, F4, 0).busy(1).ack(2).idle(1)
    b.cmd(GEN, 0, F4, 1).busy(1).word(0, 0).busy(1).ack(0).idle(1)
    b.cmd(GEN, 0, F4, 1).busy(1).ack(4).idle(2)
    X.append(("I5b master, interval 2: rejected glen 0 Generate counted", "master",
              dict(reseed_interval=2), b.c, {}, [], None))
    X.append(("I5b the same, ERR_TAINT = 0", "master", dict(reseed_interval=2), b.c,
              dict(ERR_TAINT=0), [], ["S-09"]))
    # item 6: flag change between words under FIPS_CONST = 1
    b = seeded_inst(1).cmd(GEN, 0, F4, 2).busy(1).word(0, 1).word(1, 0).busy(1).ack(0).idle(2)
    X.append(("I6 genbits_fips 1 then 0, FIPS_CONST = 1", None, {}, b.c, dict(FIPS_CONST=1),
              ["REQ-22"], None))
    # item 9: second Instantiate acknowledged with INVALID_ACMD
    b = seeded_inst().cmd(INS, 0, F4).busy(1).ack(1).idle(2)
    X.append(("I9 Instantiate twice: status 1", None, {}, b.c, {}, [], ["S-19"]))
    X.append(("I9 Instantiate twice: status 1, INST_SEQ_ONLY = 1", None, {}, b.c,
              dict(INST_SEQ_ONLY=1), ["REQ-14"], None))
    b = seeded_inst().cmd(INS, 0, F4).busy(1).ack(0).idle(2)
    X.append(("I9b Instantiate twice: SUCCESS", None, {}, b.c, {}, ["REQ-10", "REQ-25"], None))
    # item 10a: flag0 = 0x6 handled by the design as "not true" (audit P6)
    b = B().idle(1).cmd(INS, 0, T4).busy(1).seed(1, 1).busy(1).ack(0).idle(1)
    b.cmd(GEN, 0, F4, 1).busy(1).word(0, 1).busy(1).ack(0).idle(2)
    X.append(("I10 flag0 = 0x6 seeded from the entropy source, flag 1", None, {}, b.c, {}, [],
              ["S-14", "S-20"]))
    X.append(("I10 the same, MUBI_TRUE = 0xA", None, {}, b.c, dict(MUBI_TRUE=0xA), [], []))
    # item 1: entropy request begun during an Update (kept, class R)
    b = seeded_inst().cmd(UPD, 0, F4).busy(1)
    b.c.append(L(es_req=1, es_ack=1))
    b.busy(1).ack(0).idle(2)
    X.append(("I1 es_req begun during an Update", None, {}, b.c, {}, ["REQ-23"], None))
    return X


def run_xprobes(work):
    groups, fail, total = {}, 0, 0
    for name, ver, cfg, cyc, pp, ereq, esil in xprobes():
        for v in ([ver] if ver else ["master", "eg"]):
            key = (v, tuple(sorted(pp.items())))
            groups.setdefault(key, Batch(v, pp))
            _, o = groups[key].add("X " + name, cfg, cyc)
            reqs = sorted(k for k in o.first if k.startswith("REQ"))
            sils = sorted(k for k in o.first if k.startswith("S-"))
            ok = reqs == sorted(ereq) and (esil is None or sils == sorted(esil))
            total += 1
            if not ok:
                fail += 1
                print(f"  FAIL XPROBE {v} {pp} {name}: req={reqs} silent={sils}")
    bad = 0
    for k, (key, b) in enumerate(groups.items()):
        bad += b.simulate(work, f"x{k}")
    return total, fail, bad


# =====================================================================================
# Test driver
# =====================================================================================
class Batch:
    """Collects traces for one parameter set; runs them through SV in one simulation."""

    def __init__(self, version, params):
        self.version, self.params = version, dict(params)
        self.items = []

    def add(self, label, cfg, cycles):
        outs, o = M.run(cfg, cycles, self.version, **self.params)
        self.items.append((label, cfg, cycles, outs))
        return outs, o

    def simulate(self, work, tag):
        stim = os.path.join(work, f"stim_{tag}.txt")
        with open(stim, "w") as f:
            for _, cfg, cycles, _ in self.items:
                full = dict(M.DEFAULT_CFG)
                full.update({k: v for k, v in cfg.items() if k in M.DEFAULT_CFG})
                head = (f"{full['enable']} {full['fips_force_en']} {full['fips_force']} "
                        f"{full['reseed_interval']:x}")
                f.write(f"1 {head} 0 0 0 0 0 0 0 0 0 0 0 0\n")
                for c in cycles:
                    f.write(f"0 {head} {c[0]} {c[1]} {c[2]:x} " + " ".join(str(x) for x in c[3:])
                            + "\n")
        vvp = os.path.join(work, f"sim_{tag}.vvp")
        p = self.params
        cmd = ["iverilog", "-g2012", "-o", vvp,
               f"-Ptb.DOC_VERSION={M.VERSIONS[self.version]}",
               f"-Ptb.STRICT={p.get('STRICT', 0)}", f"-Ptb.ERR_TAINT={p.get('ERR_TAINT', 1)}",
               f"-Ptb.FIPS_CONST={p.get('FIPS_CONST', 0)}",
               f"-Ptb.INST_SEQ_ONLY={p.get('INST_SEQ_ONLY', 0)}",
               f"-Ptb.MUBI_TRUE={p.get('MUBI_TRUE', 6)}",
               f"-Ptb.CNT_W={p.get('CNT_W', 32)}", os.path.join(work, "tb.sv"), SV]
        res = subprocess.run(cmd, capture_output=True, text=True)
        msgs = [m for m in (res.stdout + res.stderr).splitlines()
                if m.strip() and "sorry: constant selects" not in m]
        if res.returncode != 0 or msgs:
            print("\n".join(msgs))
            raise SystemExit("iverilog failed")
        res = subprocess.run(["vvp", "-n", vvp, f"+stim={stim}"], capture_output=True, text=True)
        lines = [x for x in res.stdout.splitlines() if x.strip() and "$finish" not in x]
        bad, k = 0, 0
        for label, _, cycles, outs in self.items:
            if k >= len(lines) or lines[k] != "R":
                print(f"  SV output out of step at {label}")
                return len(self.items)
            k += 1
            exp = [fmt(o) for o in outs]
            got = lines[k:k + len(cycles)]
            k += len(cycles)
            if exp != got:
                bad += 1
                if bad <= 3:
                    for t, (a, b) in enumerate(zip(exp, got)):
                        if a != b:
                            print(f"  MISMATCH {label} cycle {t}: python [{a}] sv [{b}]")
                            break
                    else:
                        print(f"  MISMATCH {label}: length {len(exp)} vs {len(got)}")
        if k != len(lines):
            print(f"  SV printed {len(lines)} lines, expected {k}")
            bad += 1
        return bad


def first_req(o):
    reqs = {k: v for k, v in o.first.items() if k.startswith("REQ")}
    if not reqs:
        return None, []
    t = min(reqs.values())
    return t, sorted(k for k, v in reqs.items() if v == t)


class Tally:
    def __init__(self):
        self.d, self.fail, self.seen = {}, 0, set()

    def rec(self, cls, ok, note=""):
        a = self.d.setdefault(cls, [0, 0])
        a[0] += 1
        if not ok:
            a[1] += 1
            self.fail += 1
            if a[1] <= 3:
                print(f"  FAIL {cls}: {note}")

    def show(self):
        return ", ".join(f"{k} {v[0]}/{v[1]}" for k, v in sorted(self.d.items()))


def expect_at(tally, cls, batch, cfg, cyc, t, ids, label):
    """Mutation whose first specification violation must be at cycle t with one of ids."""
    _, o = batch.add(label, cfg, cyc)
    ft, fid = first_req(o)
    ok = ft == t and any(i in fid for i in ids)
    tally.rec(cls, ok, f"{label}: expected {ids} at {t}, got {fid} at {ft}")
    tally.seen.update(o.first)


def expect_tol(tally, cls, batch, cfg, cyc, t, sid, label, strict_id=None, late=1):
    """Mutation tolerated by the text: no specification violation up to and including cycle
    t (+1 when the silent id is detected one cycle later)."""
    outs, o = batch.add(label, cfg, cyc)
    if batch.params.get("STRICT"):
        ft, fid = first_req(o)
        ok = strict_id is None or (ft is not None and ft in (t, t + 1) and strict_id in fid)
        tally.rec(cls, ok, f"{label}: STRICT expected {strict_id} at {t}, got {fid} at {ft}")
    else:
        ft, _ = first_req(o)
        ok = ft is None or ft > t + late
        if sid is not None:
            ok = ok and o.first.get(sid) in (t, t + late)
        tally.rec(cls, ok, f"{label}: expected tolerated with {sid} at {t}; first={o.first}")
    tally.seen.update(o.first)


def run_set(rng, version, params, n, work, tag):
    tally = Tally()
    batch = Batch(version, params)
    strict = bool(params.get("STRICT"))
    taint = bool(params.get("ERR_TAINT", 1))
    fconst = bool(params.get("FIPS_CONST"))
    plain = not any(k in params for k in ("STRICT", "ERR_TAINT", "FIPS_CONST", "INST_SEQ_ONLY"))

    # 1. documentation self-test (default parameters: the expectations of doc_traces)
    for name, cfg, cyc, exp in M.doc_traces():
        if len(cyc) > 2000 and tag[-1] != "0":
            continue
        _, o = batch.add("DOC " + name, cfg, cyc)
        if plain:
            reqs = sorted(k for k in o.first if k.startswith("REQ"))
            sils = sorted(k for k in o.first if k.startswith("S-"))
            e = exp[version]
            tally.rec("DOC", (reqs, sils) == (sorted(e[0]), sorted(e[1])), name)
    # 2. probes
    for sid, name, ver, cfg, cyc, pp in probes():
        if ver is not None and ver != version:
            continue
        if any(params.get(k, M.DEFAULT_PARAMS[k]) != v for k, v in pp.items()):
            continue
        _, o = batch.add(f"PROBE S-{sid:02d}", cfg, cyc)
        reqs = sorted(k for k in o.first if k.startswith("REQ"))
        sils = sorted(k for k in o.first if k.startswith("S-"))
        if strict:
            ok = f"REQ-{M.STRICT_MAP[sid]:02d}" in reqs and not sils
        else:
            ok = not reqs and f"S-{sid:02d}" in sils
        tally.rec("PROBE", ok, f"S-{sid:02d} {name}: req={reqs} silent={sils}")
        tally.seen.update(o.first)

    for it in range(n):
        # 3.1 DEFAULT
        g = gen_trace(rng, version, True, False)
        cfg, cyc = g.cfg, g.cyc
        _, o = batch.add(f"DEFAULT {it}", cfg, cyc)
        tally.rec("DEFAULT", not o.first, f"{it}: {o.first}")
        if o.first:
            continue
        # 3.2 ACCEPT (random admissible reading)
        ga = gen_trace(rng, version, False, taint, fips_const=fconst,
                       seq_only=bool(params.get("INST_SEQ_ONLY")))
        _, oa = batch.add(f"ACCEPT {it}", ga.cfg, ga.cyc)
        if not strict:
            bad = sorted(k for k in oa.first if k.startswith("REQ"))
            tally.rec("ACCEPT", not bad, f"{it}: {oa.first}")
        tally.seen.update(oa.first)

        # 3.3 mutations of the DEFAULT trace
        idle = [t for t in g.idle if not (cyc[t][0] and cyc[t][1])]
        if idle:
            t = rng.choice(idle)
            had = any(a["hdr_t"] < t for a in g.acks)
            expect_at(tally, "DUPACK", batch, cfg, mutate(cyc, t, rsp_ack=1), t,
                      ["REQ-05" if had else "REQ-04"], f"DUPACK {it}")
            t = rng.choice(idle)
            expect_at(tally, "GBIDLE", batch, cfg,
                      mutate(cyc, t, gb_valid=1, gb_ready=1, gb_tag=rng.randint(0, 7)), t,
                      ["REQ-18"], f"GBIDLE {it}")
            t = rng.choice(idle)
            expect_tol(tally, "GBIDLE-OFFER", batch, cfg,
                       mutate(cyc, t, gb_valid=1, gb_ready=0, gb_tag=rng.randint(0, 7)), t,
                       "S-23", f"GBIDLE-OFFER {it}", "REQ-18", late=0)
            t = rng.choice(idle)
            expect_tol(tally, "ESIDLE", batch, cfg, mutate(cyc, t, es_req=1), t, "S-22",
                       f"ESIDLE {it}", "REQ-23", late=0)
        if g.upd_busy:
            t = rng.choice(g.upd_busy)
            expect_at(tally, "ESUPD", batch, cfg, mutate(cyc, t, es_req=1), t, ["REQ-23"],
                      f"ESUPD {it}")
        # NOACK
        k = rng.randrange(len(g.acks))
        a = g.acks[k]
        m = mutate(cyc, a["ack_t"], rsp_ack=0, rsp_sts=0)
        _, o = batch.add(f"NOACK {it}", cfg, m)
        ft, fid = first_req(o)
        if k == len(g.acks) - 1:
            # STRICT: req_ready after the lost acknowledgement is REQ-03 through S-01
            tally.rec("NOACK-LAST", ft is None or (strict and fid == ["REQ-03"]),
                      f"{it}: {o.first}")
        elif strict:
            tally.rec("NOACK", ft is not None and ft <= g.acks[k + 1]["hdr_t"]
                      and "REQ-03" in fid, f"{it}: {o.first}")
        else:
            tally.rec("NOACK", ft == g.acks[k + 1]["hdr_t"] and "REQ-03" in fid,
                      f"{it}: expected REQ-03 at {g.acks[k + 1]['hdr_t']}, got {fid} at {ft}")
        tally.seen.update(o.first)
        # BADSTS / ALTSTS
        a = rng.choice(g.acks)
        ob = state_before(cfg, cyc, version, params, a["ack_t"])
        inf = ob.info(ob.acmd, ob.clen, ob.flag0, ob.glen)
        adm = [s for s in range(8) if (inf.a >> s) & 1]
        if strict:
            adm = [inf.d]
        out = [s for s in range(8) if s not in adm]
        if out:
            s = rng.choice(out)
            expect_at(tally, "BADSTS", batch, cfg, mutate(cyc, a["ack_t"], rsp_sts=s),
                      a["ack_t"], [f"REQ-{r:02d}" for r in range(1, 27)], f"BADSTS {it}")
        alt = [s for s in adm if s != a["sts"]]
        if alt and not strict:
            s = rng.choice(alt)
            _, o = batch.add(f"ALTSTS {it}", cfg, mutate(cyc, a["ack_t"], rsp_sts=s))
            ft, _ = first_req(o)
            # for a Generate the status also decides the word-count rules (REQ-16, REQ-19);
            # SUCCESS also brings REQ-06 and REQ-25 into play
            ok = ft is None or ft > a["ack_t"] or a["acmd"] == 3 or s == 0
            tally.rec("ALTSTS", ok, f"{it}: {o.first}")
            tally.seen.update(o.first)
        # genbits mutations
        gens = [a for a in g.acks if a["acmd"] == 3 and a["nwords"] > 0]
        if gens:
            a = rng.choice(gens)
            xs = [x for x in g.gb_x if a["hdr_t"] < x[0] < a["ack_t"]]
            ws = [w for w in g.gb_w if a["hdr_t"] < w[0] < a["ack_t"]]
            # FEWER: remove the last word (its waiting cycles and its transfer)
            last_j = a["nwords"] - 1
            m = list(cyc)
            for t, j in ws:
                if j == last_j:
                    m = mutate(m, t, gb_valid=0, gb_tag=0, gb_fips=0)
            m = mutate(m, a["last_x"], gb_valid=0, gb_tag=0, gb_fips=0)
            expect_at(tally, "FEWER", batch, cfg, m, a["ack_t"], ["REQ-16"], f"FEWER {it}")
            # MORE
            gap = [t for t in g.more if a["last_x"] < t < a["ack_t"]]
            if gap:
                t = rng.choice(gap)
                expect_at(tally, "MORE", batch, cfg,
                          mutate(cyc, t, gb_valid=1, gb_ready=1, gb_tag=7,
                                 gb_fips=cyc[a["last_x"]][7]), t, ["REQ-17"], f"MORE {it}")
                expect_tol(tally, "MORE-OFFER", batch, cfg,
                           mutate(cyc, t, gb_valid=1, gb_ready=0, gb_tag=7,
                                  gb_fips=cyc[a["last_x"]][7]), t, "S-23", f"MORE-OFFER {it}",
                           "REQ-18", late=0)
            # TAGX / FIPSX
            t, j, _ = rng.choice(xs)
            ob = state_before(cfg, cyc, version, params, t)
            tag_def = (not ob.dunk and ob.inst and j <= 6 and ob.clen <= 12)
            m = mutate(cyc, t, gb_tag=(cyc[t][8] + rng.randint(1, 7)) % 8)
            if tag_def:
                expect_tol(tally, "TAGX", batch, cfg, m, t, "S-21", f"TAGX {it}", "REQ-21",
                           late=0)
            else:
                expect_tol(tally, "TAGX-UNDEF", batch, cfg, m, t, None, f"TAGX-UNDEF {it}", late=0)
            t, j, _ = rng.choice(xs)
            ob = state_before(cfg, cyc, version, params, t)
            m = mutate(cyc, t, gb_fips=1 - cyc[t][7])
            if ob.ff or (fconst and ob.fk) or strict:
                expect_at(tally, "FIPSX", batch, cfg, m, t, ["REQ-22"], f"FIPSX {it}")
            elif ob.fk:
                expect_tol(tally, "FIPSX-CONST", batch, cfg, m, t, "S-24", f"FIPSX-CONST {it}",
                           late=0)
            else:
                expect_tol(tally, "FIPSX-LEARN", batch, cfg, m, t, None, f"FIPSX-LEARN {it}",
                           late=0)
            if ws:
                t, j = rng.choice(ws)
                expect_tol(tally, "TAGW", batch, cfg,
                           mutate(cyc, t, gb_tag=(cyc[t][8] + rng.randint(1, 7)) % 8), t,
                           "S-06", f"TAGW {it}", "REQ-21")
                t, j = rng.choice(ws)
                expect_tol(tally, "FIPSW", batch, cfg, mutate(cyc, t, gb_fips=1 - cyc[t][7]), t,
                           "S-07", f"FIPSW {it}", "REQ-22")
        # entropy mutations
        if g.es_w:
            t = rng.choice(g.es_w)
            m = mutate(cyc, t, es_req=0)
            if version == "master" and state_before(cfg, cyc, version, params, t).own_f:
                expect_at(tally, "ESDROP", batch, cfg, m, t, ["REQ-24"], f"ESDROP {it}")
            else:
                expect_tol(tally, "ESDROP-EG", batch, cfg, m, t, "S-16", f"ESDROP {it}",
                           "REQ-24")
        if g.seeded:
            a = g.acks[rng.choice(g.seeded)]
            m = list(cyc)
            for t in a["es_cycles"]:
                m = mutate(m, t, es_req=0, es_ack=0, es_fips=0)
            if state_before(cfg, cyc, version, params, a["hdr_t"]).seed_av:
                batch.add(f"NOSEED-AV {it}", cfg, m)       # an earlier seed is still unused
            else:
                expect_at(tally, "NOSEED", batch, cfg, m, a["ack_t"], ["REQ-25"],
                          f"NOSEED {it}")
        # 3.4 NOISE / RANDOM
        m = list(cyc)
        for _ in range(rng.randint(1, 4)):
            t = rng.randrange(len(m))
            col = rng.choice(["rsp_ack", "rsp_sts", "gb_valid", "gb_ready", "gb_fips", "gb_tag",
                              "es_req", "req_ready", "es_fips"])
            lim = 7 if col in ("rsp_sts", "gb_tag") else 1
            m = mutate(m, t, **{col: rng.randint(0, lim)})
        _, o = batch.add(f"NOISE {it}", cfg, m)
        tally.rec("NOISE", True)
        tally.seen.update(o.first)
        if it % 4 == 0:
            rc = []
            for _ in range(rng.randint(20, 80)):
                rc.append((int(rng.random() < 0.3), int(rng.random() < 0.7),
                           M.hdr(rng.choice([1, 1, 2, 3, 3, 4, 5, 0, 9]), rng.choice([0, 0, 1, 2]),
                                 rng.choice([T4, F4, 3]), rng.randint(0, 3)),
                           int(rng.random() < 0.2), rng.choice([0, 0, 0, 1, 2, 3, 4, 5]),
                           int(rng.random() < 0.3), int(rng.random() < 0.6), rng.getrandbits(1),
                           rng.randint(0, 7), int(rng.random() < 0.2), int(rng.random() < 0.3),
                           rng.getrandbits(1)))
            rcfg = dict(reseed_interval=rng.choice([0, 1, 2, 0xFFFFFFFF]),
                        fips_force_en=rng.getrandbits(1), fips_force=rng.getrandbits(1))
            _, o = batch.add(f"RANDOM {it}", rcfg, rc)
            tally.rec("RANDOM", True)
            tally.seen.update(o.first)
        if it % 10 == 0:
            ocfg = dict(cfg)
            ocfg["enable"] = 0
            outs, o = batch.add(f"OOB {it}", ocfg, mutate(cyc, 0, rsp_ack=1))
            tally.rec("OOB", all(x["cfg_oob"] and not x["spec_viol"] and not x["silent_viol"]
                                 for x in outs))
    bad = batch.simulate(work, tag)
    return tally, bad, len(batch.items)


def roundtrip(rng):
    """tools/csrng_trace.py: write, read, compare; opaque columns preserved."""
    ok = True
    for ver in ("master", "eg"):
        g = gen_trace(rng, ver, False)
        cfg = dict(g.cfg, version=ver, lc_hw_debug_en=1, inst=0)
        extra = [(str(rng.getrandbits(1)), str(rng.getrandbits(1))) for _ in g.cyc]
        data = [(f"{rng.getrandbits(128):032x}", "-") if c[5] else None for c in g.cyc]
        tr = csrng_trace.make(cfg, g.cyc, extra, data)
        tr.comments.append("# x_subst=0")
        text = csrng_trace.dumps(tr)
        back = csrng_trace.parse(text)
        bdata = back.data if back.data is not None else [None] * len(back.cycles)
        canon = [csrng_trace.canonical_row(c) for c in tr.cycles]
        ok &= (back.cfg == tr.cfg and back.cycles == canon and back.extra == extra
               and bdata == data and csrng_trace.dumps(back) == text)
        ok &= M.judge_trace(back) == M.judge_trace((g.cfg, g.cyc), ver)
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    if not shutil.which("iverilog"):
        raise SystemExit("iverilog not found")
    rng = random.Random(args.seed)
    work = tempfile.mkdtemp(prefix="csrng_equiv_")
    with open(os.path.join(work, "tb.sv"), "w") as f:
        f.write(TB)
    sets = [dict(), dict(STRICT=1), dict(ERR_TAINT=0), dict(FIPS_CONST=1, CNT_W=2),
            dict(INST_SEQ_ONLY=1, ERR_TAINT=0), dict(STRICT=1, CNT_W=3)]
    fail = total = 0
    seen = set()
    for si, params in enumerate(sets):
        for ver in ("master", "eg"):
            tally, bad, cnt = run_set(rng, ver, params, args.n, work, f"{ver}_{si}")
            total += cnt
            fail += tally.fail + bad
            seen |= tally.seen
            print(f"params {params or 'default'} version {ver}: {cnt} traces, "
                  f"SV/Python mismatches {bad}; classes (run/fail): {tally.show()}")
    xt, xf, xb = run_xprobes(work)
    print(f"audit-correction probes: {xt} run, {xf} failed expectations, "
          f"SV/Python mismatches {xb}")
    fail += xf + xb
    rt = roundtrip(rng)
    print("trace round-trip:", "OK" if rt else "FAILED")
    reqs = sorted(k for k in seen if k.startswith("REQ"))
    sils = sorted(k for k in seen if k.startswith("S-"))
    print("REQ ids observed:", " ".join(reqs))
    print("silent ids observed:", " ".join(sils))
    print(f"total traces {total}")
    shutil.rmtree(work, ignore_errors=True)
    if fail or not rt:
        print(f"EQUIV FAILED ({fail} failures)")
        return 1
    print("EQUIV OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
