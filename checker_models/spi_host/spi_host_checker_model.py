#!/usr/bin/env python3
"""Python port of the OpenTitan SPI Host UVM checker for scenario v1 (harness/spi_host/SCENARIO.md).

Versions: "master" (lowRISC/opentitan d19cc6e4) and "eg" (earlgrey_1.0.0, 5f6c2406).
Standard library only. Mapping table, abstractions, start-up analysis: FIDELITY.md.

The port reproduces the checker as it behaves, apparent defects included. Citations:
  mS / eS  dv/env/spi_host_scoreboard.sv (master / earlgrey)
  M        spi_agent/spi_monitor.sv        A  spi_agent/spi_agent_cfg.sv      I  spi_agent/spi_if.sv
  P        dv/env/spi_host_env_pkg.sv      mA / eA  dv/sva/spi_host_data_stable_sva.sv

API
    run(trace_or_path, version=None, **options) -> Result
        Result is the tuple (rejected, items, log) with the attributes verdict, n_items,
        n_compared, n_ignored, n_tx_bytes, n_rx_bytes, first_err_line, err_id, errors, cfg_oob,
        scn_oob, oob_id, oob, race_id, stall_seen, bytes, reports (the counters of
        harness/replay_spi_host/replay.py).
    SpiHostChecker(version, cfg, **options).step(inputs) -> dict of the per-line outputs
        (the outputs of the SystemVerilog ports after the same line).

Options
    en_scb    cfg.en_scb (default 1). 0: the scoreboard is inert; the monitor still publishes items.
    reg_only  1 adds the regression restrictions R1-R4 to scn_oob (INTERFACE_CHECKER.md 4.3).
    intended  CONTROL EXPERIMENTS ONLY. Bit mask; each bit replaces the behaviour of one dead or
              vacuous check by the behaviour its source text apparently intends (FIDELITY.md
              Section 8). 0 (default) is the checker as it behaves.
                bit 0  check_csn_lead with consistent time units (mS:173); master only
                bit 1  bound stability checker live (master: mA:95, 100 with the disable condition
                       inverted; eg: eA:43, 54 clocked by cio_sck_o); reads sd_i and sd_en
    engine_finish  COUNTER OF THE REPLAY ENGINE BEFORE ITS CORRECTION, or with its option
              --continue-after-report (default 0; not used by replay_diff.py any more). Under Verilator a thread that executes
              `uvm_fatal keeps running until it suspends, and replay_tb.sv counts 4 bytes for every
              RXDATA word that reaches the message at mS:234 plus the bytes listed in each
              mismatch message. With 1, n_compared / n_rx_bytes of a trace that ends in an RX
              report follow that count. Verdict, first-error line, items and n_ignored are the
              same for both values.
    hold      lines simulated with held pins between the eot line and check_phase. The replay
              engine calls check_phase one full clock cycle after the eot line (replay_tb.sv,
              drive_trace); hold = 1 reproduces it. The SystemVerilog ports evaluate check_phase
              on the eot line (hold = 0). The two are equal for every trace without scn_oob (N4).

Order of processing inside one line (INTERFACE_CHECKER.md 1.3, SETTLED.md Q3, Q4, Q6):
    P  pin phase     threads waiting on sck or csb (monitor, check_csn_lead, check_csaat threads 2
                     and 3, check_csn_idle start, compare_tx_trans)
    C  clock phase   threads waiting on the clocking block: check_csaat loop iterations, TL items
                     (rx_rd, tx_wr, cmd_wr), compare_tx_trans woken by the COMMAND item
    D  delay phase   `#` delays that end inside the line or on the edge that ends it
                     (check_csn_idle samples, check_csn_lead end, check_csaat final check)
    E  end of test   check_phase
The first report (`uvm_error or `uvm_fatal; max_quit_count = 1 in the bench) ends the simulation:
the remaining phases of the line do not run and state and counters are frozen.
Before line 0 the pins are sck = 0, csb = 1 (replay_tb.sv:91-93; reset values of the design).
"""
from __future__ import annotations

import pathlib
import sys

VERSIONS = {"master": "master", "eg": "eg", "earlgrey_1.0.0": "eg", "earlgrey": "eg"}

# Bounds of the SystemVerilog ports (INTERFACE_CHECKER.md 4.1). The Python port applies the same
# bounds so that the two ports are equal on every stimulus.
MAX_CLKDIV, MAX_CSN, MAX_LEN = 1, 3, 3
WQ_DEPTH, RXQ_DEPTH, SQ_DEPTH, MAX_LINES = 2, 8, 40, 1000

TX_IDLE, TX_WCSB, TX_WEDGE, TX_WQ = 0, 1, 2, 3
D_NONE, D_RX, D_TX, D_BIDIR = 0, 1, 2, 3

# err_id bits (INTERFACE_CHECKER.md Section 2)
E_TX, E_RX, E_RXQ, E_CSID, E_IDLE, E_LEADCNT, E_LEADORD, E_TRAIL, E_TICK = 0, 1, 2, 3, 4, 5, 6, 7, 8
E_EOTCNT, E_EOTQ, E_EOTRX, E_NULL, E_SVA = 9, 10, 11, 12, 13
ERR_NAMES = {E_TX: "tx_mismatch", E_RX: "rx_mismatch", E_RXQ: "rx_data_q_empty", E_CSID: "csid",
             E_IDLE: "csn_idle", E_LEADCNT: "csn_lead_count", E_LEADORD: "csn_lead_order",
             E_TRAIL: "csaat_trail", E_TICK: "csaat_clock_ticking", E_EOTCNT: "eot_segment_count",
             E_EOTQ: "eot_queues", E_EOTRX: "eot_rx_data_q", E_NULL: "plain_item_null",
             E_SVA: "sva_intended(control)"}
# source line of the report (master, eg); None = the check does not exist in that version
ERR_SRC = {E_TX: (338, 219), E_RX: (228, 115), E_RXQ: (220, 107), E_CSID: (320, None),
           E_IDLE: (125, None), E_LEADCNT: (179, None), E_LEADORD: (183, None), E_TRAIL: (447, None),
           E_TICK: (458, None), E_EOTCNT: (822, 580), E_EOTQ: (824, 582), E_EOTRX: (830, 588),
           E_NULL: (245, 132), E_SVA: (104, 131)}

# oob_id bits (FIDELITY.md Section 6)
(O_B1, O_B2W, O_B2R, O_B3, O_B4, O_B5, O_O2, O_O3, O_O4, O_O5, O_N2, O_N3, O_N4, O_R1, O_R2, O_R3,
 O_R4, O_TPS, O_N5) = range(19)
CFG_BITS = (O_B1, O_B2W, O_B2R, O_B3, O_B4, O_B5, O_TPS)
OOB_NAMES = ["B1", "B2w", "B2r", "B3", "B4", "B5", "O2", "O3", "O4", "O5", "N2", "N3", "N4", "R1", "R2",
             "R3", "R4", "TPS", "N5"]

VALID_TX_MASKS = (0b1000, 0b0100, 0b0010, 0b0001, 0b1100, 0b0110, 0b0011, 0b1111)  # P:182-183


def blank_inputs(**kw):
    d = dict(sck=0, csb=1, sd_o=0, sd_en=0, sd_i=0xF, st_txstall=0, st_rxstall=0, st_active=0,
             tx_wr=0, tx_wdata=0, tx_be=0, cmd_wr=0, cmd_len=0, cmd_dir=0, cmd_speed=0, cmd_csaat=0,
             rx_rd=0, rx_rdata=0, eot=0)
    d.update(kw)
    return d


def line_inputs(l):
    """Inputs of one line from a tools/spi_host_trace.Line or a 9-tuple of rtl_harness strace."""
    if isinstance(l, (tuple, list)):
        sck, csb, sd_o, sd_en, sd_i, txs, rxs, act, ev = l[:9]
    else:
        sck, csb, sd_o, sd_en, sd_i, txs, rxs, act, ev = (l.sck, l.csb, l.sd_o, l.sd_en, l.sd_i,
                                                          l.st_txstall, l.st_rxstall, l.st_active, l.event)
    d = blank_inputs(sck=sck, csb=csb, sd_o=sd_o, sd_en=sd_en, sd_i=sd_i, st_txstall=txs,
                     st_rxstall=rxs, st_active=act)
    if ev is not None:
        if ev[0] == "T":
            d.update(tx_wr=1, tx_wdata=ev[1], tx_be=ev[2])
        elif ev[0] == "C":
            d.update(cmd_wr=1, cmd_len=ev[1], cmd_dir=ev[2], cmd_speed=ev[3], cmd_csaat=ev[4])
        elif ev[0] == "R":
            d.update(rx_rd=1, rx_rdata=ev[1])
        elif ev[0] == "E":
            d.update(eot=1)
    return d


class SpiHostChecker:
    def __init__(self, version, cfg, en_scb=1, reg_only=0, intended=0, t_ps=10000, engine_finish=0):
        self.version = VERSIONS[version]
        # range check of the configuration: the widths of the ports (INTERFACE.md Section 2)
        for key, hi in (("cpol", 1), ("cpha", 1), ("fullcyc", 1), ("csnlead", 15), ("csntrail", 15),
                        ("csnidle", 15), ("clkdiv", 0xFFFF)):
            v = cfg.get(key, 0)
            if not isinstance(v, int) or not 0 <= v <= hi:
                raise ValueError(f"configuration field {key} = {v!r} is outside 0..{hi}")
        self.master = self.version == "master"
        self.cpol, self.cpha = cfg["cpol"] & 1, cfg["cpha"] & 1
        self.csnlead, self.csntrail, self.csnidle = cfg["csnlead"], cfg["csntrail"], cfg["csnidle"]
        self.clkdiv = cfg["clkdiv"]
        self.en_scb, self.reg_only, self.intended, self.t_ps = en_scb, reg_only, intended, t_ps
        self.engine = engine_finish
        # ---- sticky outputs
        self.chk_err = 0
        self.err_id = 0
        self.oob_id = 0
        self.race_id = 0          # bit 0: sck edge on the line of a csb edge; bit 1: sd_i changes
                                  # on the line of a sampling edge (csb low on both lines)
        self.fatal = 0            # a report ended the simulation: the checker state is frozen
        self.done = 0             # check_phase has run
        self.first_err_line = None
        self.n_compared = self.n_tx_bytes = self.n_rx_bytes = 0
        self.rx_words_ok = self.rx_brackets = 0
        self.n_items = 0
        self.n_pushed = self.n_popped = 0
        self.line = -1
        self.log, self.items, self.bytes, self.reports = [], [], [], []
        self.item_valid = 0
        # ---- pins of the previous line (before line 0: sck = 0, csb = 1)
        self.sck_p, self.csb_p = 0, 1
        self.sdi_p, self.sden_p = 0xF, 0
        # ---- monitor (M:46-135)
        self.mon_active = 0       # between wait(csb === 0) and the disable fork at csb = 1
        self.mon_lead = 0         # plain_sampling blocked in wait_sck_edge(LeadingEdge) (M:128)
        self.mon_first = 0        # plain_sampling is still in the first wait it entered at the fork
        self.q = []               # plain_item.plain_data_q of the scoreboard's current plain_item
        self.plain_null = 1       # scoreboard.plain_item == null
        # ---- scoreboard TL side
        self.host_wr = []         # host_wr_segment.spi_data
        self.wq = []              # write_segment_q: dicts len, dir, data
        self.rxq = []             # rx_data_q; index 0 is the entry pop_back returns
        # ---- compare_tx_trans
        self.tx_state = TX_IDLE
        self.seg = None
        self.byte_idx = 0
        self.in_tx = self.checked_tx = 0
        # ---- master timing threads
        self.idle_rem = 0         # lines of the check_csn_idle window that remain
        self.lead_act = 0         # check_csn_lead between negedge csb and the start edge
        self.lead_cnt = 0         # lines since the negedge of csb (intended mode only)
        self.ca_act = 0           # a check_csaat fork is alive
        self.ca_rem = 0           # lines until the final check
        self.ca_stall = 0         # stall_flag (never cleared, mS:397, 413-431)
        self.ca_t1 = 0            # the loop of thread 1 can still terminate by count
        self.ca_edges = 0         # sck edges seen by thread 2
        self.lead_end = self.ca_final = self.idle_new = self.ca_new = 0
        # ---- stimulus trackers for scn_oob / cfg_oob
        self.eot_seen = 0
        self.n_cmd = self.n_tx = 0
        self.pend_tx = 0          # tx_wr since the last cmd_wr (saturating at 2)
        self.pend_be = 0
        self.prev_tx = self.prev_cmd = 0        # tx_wr / cmd_wr on the previous line
        self.since_act = 15       # line - 1 - (last line with activity), saturating at 15
        self.rise_seen = 0
        self.since_rise1 = 0      # line - 1 - (line of the first rising edge of csb), saturating at 7
        self.since_rise = 0       # line - 1 - (line of the last rising edge of csb), saturating at 11
        self.n_rxcmd = 0          # cmd_wr with an RX part (direction RxOnly or Bidir), saturating at 3
        self.n_rd = 0             # rx_rd events, saturating at 3
        self.stall_seen = 0       # sticky: st_txstall or st_rxstall was 1 on a line up to eot
        # ---- intended SVA control model (not part of the checker as it behaves)
        self.sva_pos = self.sva_neg = 0      # {sd_i, sd_en} registers of the checker
        self.sva_pend = 0                    # eg: first block waiting for negedge (1) / posedge (2) of sck
        self.sva_n = 0
        if not (t_ps >= 5 or (t_ps >= 2 and t_ps % 2 == 0)):
            self.oob_id |= 1 << O_TPS

    # ------------------------------------------------------------------------------------------
    @property
    def cfg_oob(self):
        return int(any(self.oob_id >> b & 1 for b in CFG_BITS))

    @property
    def scn_oob(self):
        return int(any(self.oob_id >> b & 1 for b in range(len(OOB_NAMES)) if b not in CFG_BITS))

    @property
    def n_ignored(self):
        return self.n_pushed - self.n_popped

    def _oob(self, bit):
        if not self.oob_id >> bit & 1:
            self.log.append(f"line {self.line}: {'cfg_oob' if bit in CFG_BITS else 'scn_oob'} {OOB_NAMES[bit]}")
        self.oob_id |= 1 << bit

    def _report(self, bit, fatal, msg):
        src = ERR_SRC[bit][0 if self.master else 1]
        self.chk_err = 1
        self.err_id |= 1 << bit
        if self.first_err_line is None:
            self.first_err_line = self.line
        self.reports.append((self.line, "FATAL" if fatal else "ERROR", src, ERR_NAMES[bit]))
        self.log.append(f"line {self.line}: {'uvm_fatal' if fatal else 'uvm_error'} "
                        f"spi_host_scoreboard.sv:{src} {ERR_NAMES[bit]}: {msg}")
        # The bench ends at the first uvm_error as well as at the first uvm_fatal: max_quit_count
        # = 1 (dv_base_test.sv:14, 115-116). The control-only stability checker does not end it.
        if fatal or bit != E_SVA:
            self.fatal = 1

    # ------------------------------------------------------------------------------------------
    def _flags(self, x):
        """Stimulus trackers: scn_oob and the stimulus part of cfg_oob. Independent of the checker
        state; they keep running after a fatal report and after eot."""
        i = self.line
        csb = x["csb"]
        n_ev = x["tx_wr"] + x["cmd_wr"] + x["rx_rd"] + x["eot"]
        if self.clkdiv > MAX_CLKDIV or max(self.csnlead, self.csntrail, self.csnidle) > MAX_CSN:
            self._oob(O_B1)
        if i >= MAX_LINES:
            self._oob(O_B4)
        if n_ev > 1 or (self.eot_seen and n_ev):
            self._oob(O_O4)
        rise = int((not self.csb_p) and csb)
        # race lines (informative, not a flag of the contract): the result on such a line depends
        # on the order of same-time-step events in the real bench (SETTLED.md 3.3 item 4)
        if not self.eot_seen:
            edge = x["sck"] != self.sck_p
            if edge and csb != self.csb_p:
                self.race_id |= 1
            if edge and (bool(x["sck"]) == (self.cpol == self.cpha)) and not csb and not self.csb_p \
               and (x["sd_i"] & 0xF) != self.sdi_p:
                self.race_id |= 2
        # N3: csb low on a line earlier than 1 line after the first cmd_wr line
        if not csb and self.n_cmd == 0 and not self.eot_seen:
            self._oob(O_N3)
        if self.reg_only and not self.eot_seen:
            if not csb and not (x["sd_i"] >> 1 & 1):
                self._oob(O_R2)
            if x["st_txstall"] or x["st_rxstall"]:
                self._oob(O_R4)
        if (x["st_txstall"] or x["st_rxstall"]) and not self.eot_seen:
            self.stall_seen = 1
        # N5: number of RXDATA reads against the number of commands with an RX part
        # (INTERFACE.md 1.4: one read per word the IP makes available)
        n_rxcmd = min(3, self.n_rxcmd + 1) if (x["cmd_wr"] and x["cmd_dir"] & 1) else self.n_rxcmd
        n_rd = min(3, self.n_rd + 1) if x["rx_rd"] else self.n_rd
        if x["rx_rd"] and n_rd > self.n_rxcmd:
            self._oob(O_N5)           # a read without an earlier command that receives
        if x["eot"] and not self.eot_seen and n_rd != n_rxcmd:
            self._oob(O_N5)           # a missing (or surplus) read at the end of the test
        self.n_rxcmd, self.n_rd = n_rxcmd, n_rd
        if x["rx_rd"]:
            # O5: line - (line of the first rising edge) >= 8; R3: line - (last rising edge) >= 12
            if not self.rise_seen or self.since_rise1 < 7:
                self._oob(O_O5)
            if self.reg_only and (not self.rise_seen or rise or self.since_rise < 11):
                self._oob(O_R3)
        if x["tx_wr"]:
            if self.n_tx >= 2 or self.pend_tx >= 1:
                self._oob(O_O3)
            if self.n_cmd >= 1 and (self.prev_cmd or x["cmd_wr"]):
                self._oob(O_N2)
        pend_tx = min(2, self.pend_tx + 1) if x["tx_wr"] else self.pend_tx
        pend_be = x["tx_be"] & 0xF if x["tx_wr"] else self.pend_be
        if x["cmd_wr"]:
            ln = x["cmd_len"]
            if x["cmd_speed"] != 0 or x["cmd_csaat"] != 0 or x["cmd_dir"] not in (2, 3) or ln not in (0, 1, 3):
                self._oob(O_O2)
            if ln > MAX_LEN:
                self._oob(O_B5)
            if self.n_cmd >= 2 or pend_tx != 1 or ln > 3 or pend_be != ((1 << (ln + 1)) - 1):
                self._oob(O_O3)
            if pend_tx >= 1 and (self.prev_tx or x["tx_wr"]):
                self._oob(O_N2)
            if self.reg_only and ln != 3:
                self._oob(O_R1)
        if x["eot"] and not self.eot_seen:
            if pend_tx != 0 and not x["cmd_wr"]:
                self._oob(O_O3)
            # N4 / O4: eot at least 16 lines after the last line with csb = 0, st_active = 1 or an event
            if self.since_act < 15 or not csb or x["st_active"]:
                self._oob(O_N4)
        # ---- tracker updates ("since" counters hold line - 1 - (line of the event), saturating)
        act = (not csb) or x["st_active"] or n_ev > 0
        self.since_act = 0 if act else min(15, self.since_act + 1)
        if x["tx_wr"]:
            self.n_tx = min(3, self.n_tx + 1)
        self.pend_tx, self.pend_be = (0, pend_be) if x["cmd_wr"] else (pend_tx, pend_be)
        self.prev_tx, self.prev_cmd = x["tx_wr"], x["cmd_wr"]
        if x["cmd_wr"]:
            self.n_cmd = min(3, self.n_cmd + 1)
        if rise and not self.rise_seen:
            self.rise_seen, self.since_rise1 = 1, 0
        elif self.rise_seen:
            self.since_rise1 = min(7, self.since_rise1 + 1)
        self.since_rise = 0 if rise else min(11, self.since_rise + 1)
        if x["eot"]:
            self.eot_seen = 1

    # ------------------------------------------------------------------------------------------
    def _tx_take(self, csb):
        """compare_tx_trans: wait (write_segment_q.size > 0); pop; in_tx_seg_cnt += 1 (mS:310-312).
        Then wait(&csb == 0) (mS:317): passes in the same time step if csb is low."""
        self.seg = self.wq.pop(0)
        self.in_tx += 1
        self.byte_idx = 0
        self.tx_state = TX_WEDGE if not csb else TX_WCSB

    def _tx_byte(self, x):
        """extract_data_for_segment (mS:239-295) and the compare of one byte (mS:331-349)."""
        seg, csb = self.seg, x["csb"]
        if seg["dir"] == D_NONE:
            self.q.pop(0)                       # mS:249-254
            self.n_popped += 1
        else:
            s = self.q[:8]                      # mS:265-288, Standard: loop_jump = 1
            del self.q[:8]
            self.n_popped += 8
            host = sum(((b >> 0) & 1) << (7 - k) for k, b in enumerate(s))    # host_bit_dir = 0
            dev = sum(((b >> 1) & 1) << (7 - k) for k, b in enumerate(s))
            self.n_compared += 1                # one "Extracted byte" message (mS:290)
            self.n_tx_bytes += 1
            self.bytes.append((self.line, host, dev))
            if seg["dir"] in (D_TX, D_BIDIR):
                # spi_data[i] beyond the queue size reads the default of bit [7:0]: 0
                exp = seg["data"][self.byte_idx] if self.byte_idx < len(seg["data"]) else 0
                if host != exp:
                    self._report(E_TX, 1, f"byte {self.byte_idx}: actual {host:02x} expected {exp:02x}")
                    return
            if seg["dir"] in (D_RX, D_BIDIR):
                self._rx_push(dev)              # rx_data_q.push_front (mS:348)
        self.byte_idx += 1
        if self.byte_idx <= seg["len"]:
            self.tx_state = TX_WEDGE if not csb else TX_WCSB     # next wait(&csb == 0), mS:317
            return
        # segment complete
        if seg["dir"] in (D_RX, D_BIDIR) and (seg["len"] + 1) % 4 != 0:
            for _ in range(4 - (seg["len"] + 1) % 4):            # mS:352-357
                self._rx_push(0)
        if self.master and not csb:
            # fork check_csaat(csaat = 0) (mS:363-369). With csb = 1 thread 3 (mS:461) ends the
            # fork in the time step of the fork.
            self.ca_act, self.ca_t1, self.ca_edges = 1, 1, 0
            self.ca_rem = (self.csntrail + 2) * (self.clkdiv + 1)     # num_times - 1 (mS:389-390)
            self.ca_stall = int(bool(x["st_txstall"] or x["st_rxstall"]))   # iterations 0 and 1
            self.ca_new = 1
        self.checked_tx += 1                                      # mS:371
        self.tx_state = TX_IDLE
        if self.wq:
            self._tx_take(csb)

    def _rx_push(self, v):
        if len(self.rxq) >= RXQ_DEPTH:
            self._oob(O_B2R)
            return
        self.rxq.append(v)

    # ------------------------------------------------------------------------------------------
    def _pin_phase(self, x):
        sck, csb = x["sck"], x["csb"]
        fall = self.csb_p and not csb
        rise = (not self.csb_p) and csb
        edge = sck != self.sck_p
        pos = edge and sck
        samp = edge and (bool(pos) == (self.cpol == self.cpha))      # A:123, SamplingEdge
        leading = edge and (bool(pos) == (self.cpol == 0))            # A:119-121, cpha = 1 only
        start = edge and not samp                                     # mS:190-195
        # ---- monitor (M:46-135). It runs for en_scb = 0 as well; samples are pushed only with
        # enable_plain_sampling (spi_host_env.sv:37-38).
        push = 0
        if fall:
            self.n_items += 1
            self.item_valid = 1
            if self.items:
                self.items[-1]["samples_left"] = len(self.q)
            self.items.append({"idx": self.n_items - 1, "cycle": self.line})
            self.q = []                         # the scoreboard takes the new item (mS:199-205)
            self.plain_null = 0
            # an sck edge on this line is not seen: the threads are forked after the pins changed
            self.mon_active, self.mon_lead, self.mon_first = 1, self.cpha, 1 - self.cpha
        elif rise:
            # csb_deassert_thread, disable fork (M:74-98). RACE (IEEE 1800 does not order the two
            # wake-ups; resolution of the replay engine, FIDELITY.md 3.5): a sampling edge on this
            # line is sampled only if plain_sampling is still in the wait it entered at the fork,
            # i.e. cpha = 0 and no sampling edge since the falling edge of csb.
            push = self.mon_active and self.mon_first and samp
            self.mon_active = 0
            self.mon_first = 0
        elif self.mon_active and edge:
            if self.mon_lead:
                if leading:
                    self.mon_lead = 0
            elif samp:
                push = 1
                self.mon_first = 0
        if push and self.en_scb:
            if len(self.q) >= SQ_DEPTH:
                self._oob(O_B3)
            else:
                self.q.append(x["sd_i"] & 0xF)   # M:133, sio of this line (SETTLED.md Q4)
                self.n_pushed += 1
        if not self.en_scb:
            return
        if self.master:
            # ---- check_csn_lead (mS:133-186)
            if self.lead_act:
                if rise:
                    # thread 1 (mS:155) ends first; end_time holds the value of an earlier
                    # iteration (or 0), so end_time > start_time is false (mS:172, 182-183)
                    self.lead_act = 0
                    self._report(E_LEADORD, 1, "SPI Clock was ticking before CSB went low")
                    return
                if start:
                    self.lead_act = 0
                    self.lead_end = 1           # end_time is taken in the delay phase (mS:162-163)
                else:
                    self.lead_cnt = min(15, self.lead_cnt + 1)
            elif fall:
                self.lead_act, self.lead_cnt = 1, 0
            # ---- check_csaat threads 3 and 2 (mS:450-463)
            if self.ca_act:
                if csb:
                    self.ca_act = 0
                elif edge:
                    if self.ca_edges:
                        self.ca_act = 0         # join_any, disable fork (mS:464-465)
                        self._report(E_TICK, 1, "Clock kept ticking")
                        return
                    self.ca_edges = 1
            # ---- check_csn_idle: the rising edge starts the window (mS:112-118)
            if self.idle_rem == 0 and rise:
                self.idle_rem = (self.csnidle + 1) * (self.clkdiv + 1) - 1
                self.idle_new = 1
        # ---- compare_tx_trans (mS:300-377, eS:187-247)
        st = self.tx_state
        if st == TX_WCSB:
            if not csb:
                self.tx_state = TX_WEDGE        # the edge of this line is not seen
        else:
            if st == TX_WEDGE and samp:
                st = self.tx_state = TX_WQ      # wait_sck_edge(SamplingEdge) returns (mS:326)
            if st == TX_WQ:
                if self.plain_null:
                    self._report(E_NULL, 1, "plain_item = null")
                    return
                if len(self.q) >= (1 if self.seg["dir"] == D_NONE else 8):
                    self._tx_byte(x)

    def _clock_phase(self, x):
        csb = x["csb"]
        # ---- check_csaat thread 1, loop iteration of this line (mS:401-432)
        if self.master and self.ca_act and not self.ca_new and self.ca_t1:
            self.ca_rem -= 1
            if self.ca_rem >= 1:
                if x["st_txstall"] or x["st_rxstall"]:
                    self.ca_stall = 1
            elif self.ca_stall:
                self.ca_t1 = 0                  # i-- in every iteration: the loop never ends
            else:
                self.ca_final = 1               # the loop ended; final check in the delay phase
        # ---- TL items: D channel first (tl_monitor.sv:117-139), then A channel
        if x["rx_rd"]:
            self._rx_compare(x["rx_rdata"])
            if self.fatal:
                return
        if x["tx_wr"]:
            be = x["tx_be"] & 0xF
            if be in VALID_TX_MASKS:            # mS:509-513
                for k in range(4):              # mS:507, 522-528
                    if be >> k & 1:
                        self.host_wr.append((x["tx_wdata"] >> (8 * k)) & 0xFF)
        if x["cmd_wr"]:
            ln = x["cmd_len"]
            if ln <= MAX_LEN:
                seg = {"len": ln, "dir": x["cmd_dir"] & 3, "data": self.host_wr[:4]}
                if len(self.wq) >= WQ_DEPTH:
                    self._oob(O_B2W)
                else:
                    self.wq.append(seg)         # mS:670-677
            self.host_wr = []                   # mS:682
        if self.tx_state == TX_IDLE and self.wq:
            self._tx_take(csb)

    def _rx_compare(self, rdata):
        """compare_rx_trans (mS:209-237, eS:96-124), woken by the push at mS:570."""
        if not self.rxq:
            self._report(E_RXQ, 1, "'rx_data_q.size' is empty")
            if not self.engine:
                return
        for k in range(4):
            got = self.rxq.pop(0) if self.rxq else 0       # pop_back of an empty queue returns 0
            exp = (rdata >> (8 * k)) & 0xFF                 # mS:554
            if not self.engine:
                self.n_compared += 1
                self.n_rx_bytes += 1
            if got != exp:
                self._report(E_RX, 1, f"byte {k}: SPI bus data {got:02x} did not match TL data {exp:02x}")
                self.rx_brackets += k + 1       # entries "[i]" of the message (replay_tb.sv:367)
                if not self.engine:
                    return
        self.rx_words_ok += 1                   # message at mS:234 (replay_tb.sv:357)
        if self.engine:
            # counter of the replay engine: 4 per word that reaches mS:234 plus the listed bytes
            self.n_rx_bytes = 4 * self.rx_words_ok + self.rx_brackets
            self.n_compared = self.n_tx_bytes + self.n_rx_bytes

    def _delay_phase(self, x):
        csb = x["csb"]
        if not self.master:
            return
        # ---- check_csn_idle samples (mS:120-127): uvm_error, the simulation continues
        if self.idle_rem and not self.idle_new:
            if not csb:
                self._report(E_IDLE, 0, "CSB has just being deasserted")
                return
            self.idle_rem -= 1
        # ---- check_csn_lead: end_time, comparison (mS:162-181)
        if self.lead_end:
            if self.intended & 1:
                d = self.lead_cnt + 1           # lines from the negedge of csb to the start edge
                h = (self.clkdiv + 1) * self.t_ps
                ticks = (d * self.t_ps + h // 2) // h
                if ticks > self.csnlead + 1:
                    self._report(E_LEADCNT, 1, f"There's been {ticks} half SCKs VS (configopts.csnlead+1)="
                                               f"{self.csnlead + 1}")
                    return
            # as it behaves: (ns difference) / (ps half period) = 0 for every trace of at most
            # MAX_LINES lines; 0 > csnlead + 1 is false (SETTLED.md Q9)
        # ---- check_csaat final check (mS:434-448)
        if self.ca_final:
            self.ca_t1 = 0
            if self.ca_act and not csb:
                self.ca_act = 0
                self._report(E_TRAIL, 1, "CSB still low since last data sent")

    def _sva_intended(self, x):
        """CONTROL ONLY: the bound stability checker as apparently intended. Counts (sva_n) are
        validated against the control instances of the replay engine (FIDELITY.md Section 8.3).

        master (mA:94-120 with the disable condition inverted):
            `@(posedge sck) en |-> !$changed(sig)`; en and sig are the values before the edge
            (line i - 1); $changed compares with the value sampled at the previous edge of the
            same polarity (0 before the first).
        eg (eA:84-152 clocked by cio_sck_o instead of the undriven net sck_o):
            pos_value / neg_value registers written with nonblocking assignments at the edges of
            sck while csb is low and at the falling edge of csb; the assertion compares the two
            registers, with the values they had before the edge, at every sampling edge."""
        sck, csb = x["sck"], x["csb"]
        sig = ((x["sd_i"] & 0xF) << 4) | (x["sd_en"] & 0xF)
        pos_e = sck and not self.sck_p
        neg_e = self.sck_p and not sck
        want_pos = self.cpol == self.cpha
        n = 0
        if self.master:
            if not (pos_e or neg_e):
                return
            en = (not self.csb_p) and (bool(pos_e) == want_pos)    # sampled value of the enable
            cur = ((self.sdi_p & 0xF) << 4) | (self.sden_p & 0xF)   # sampled value of the vectors
            past = self.sva_pos if pos_e else self.sva_neg
            if pos_e:
                self.sva_pos = cur
            else:
                self.sva_neg = cur
            if en:
                n = bin(cur ^ past).count("1")
        else:
            npos, nneg = self.sva_pos, self.sva_neg
            pe, ne = (not csb) and want_pos, (not csb) and not want_pos
            chk = False
            if self.csb_p and not csb and self.sva_pend == 0:      # eA:84-96
                npos = nneg = sig
                self.sva_pend = 1 if pe else 2
            elif self.sva_pend == 1 and neg_e:
                npos, self.sva_pend = sig, 0
            elif self.sva_pend == 2 and pos_e:
                nneg, self.sva_pend = sig, 0
            if neg_e and not csb:                                  # eA:99-113
                nneg = sig
                chk = chk or ne
            if pos_e and not csb:                                  # eA:115-129
                npos = sig
                chk = chk or pe
            if chk:
                n = bin(self.sva_pos ^ self.sva_neg).count("1")   # eA:131-152, values before the edge
            self.sva_pos, self.sva_neg = npos, nneg
        if n:
            self.sva_n += n
            self._report(E_SVA, 0, f"stability checker (intended form): {n} bit(s)")

    def _check_phase(self):
        """check_phase (mS:817-831, eS:575-589)."""
        self.done = 1
        if not self.en_scb or self.fatal:
            return
        if self.in_tx != self.checked_tx:
            self._report(E_EOTCNT, 1, f"Didn't check all segments - expected {self.in_tx} actual {self.checked_tx}")
            return
        if self.wq:
            self._report(E_EOTQ, 0, "write_segment_q item uncompared")
        if self.rxq:
            self._report(E_EOTRX, 1, f"RX FIFO in DUT still has data to be read! (rx_data_q = {len(self.rxq)})")

    # ------------------------------------------------------------------------------------------
    def _checker_line(self, x):
        """One line of checker activity. A uvm_fatal ends the simulation: later phases of the
        line do not run (FIDELITY.md 3.6)."""
        self.lead_end = self.ca_final = self.idle_new = self.ca_new = 0
        self.item_valid = 0
        self._pin_phase(x)
        if self.en_scb and not self.fatal:
            self._clock_phase(x)
        if self.en_scb and not self.fatal:
            self._delay_phase(x)
        if self.intended & 2:
            self._sva_intended(x)           # an independent checker: it evaluates the fatal line too

    def step(self, x, hold=0):
        self.line += 1
        self.item_valid = 0
        self._flags(x)
        if not self.done and not self.fatal:
            self._checker_line(x)
            if x["eot"] and not self.fatal:
                held = dict(x, tx_wr=0, cmd_wr=0, rx_rd=0, eot=0)
                self.sck_p, self.csb_p = x["sck"], x["csb"]
                self.sdi_p, self.sden_p = x["sd_i"] & 0xF, x["sd_en"] & 0xF
                iv = self.item_valid
                for _ in range(hold):
                    if not self.fatal:
                        self._checker_line(held)
                self.item_valid = iv
                self._check_phase()
        if x["eot"]:
            self.done = 1
        self.sck_p, self.csb_p = x["sck"], x["csb"]
        self.sdi_p, self.sden_p = x["sd_i"] & 0xF, x["sd_en"] & 0xF
        return self.outputs()

    def outputs(self):
        return dict(chk_err=self.chk_err, n_compared=self.n_compared, n_ignored=self.n_ignored,
                    item_valid=self.item_valid, cfg_oob=self.cfg_oob, scn_oob=self.scn_oob,
                    err_id=self.err_id, oob_id=self.oob_id, race_id=self.race_id,
                    stall_seen=self.stall_seen, n_items=self.n_items,
                    tx_state=self.tx_state, sq_cnt=len(self.q), rxq_cnt=len(self.rxq),
                    wq_cnt=len(self.wq), sim_ended=self.fatal, eot_done=self.done)


class Result(tuple):
    """(rejected, items, log) with the counters of the replay JSON as attributes."""

    def __new__(cls, chk):
        self = super().__new__(cls, (bool(chk.chk_err), chk.items, chk.log))
        self.chk = chk
        self.rejected = bool(chk.chk_err)
        self.verdict = "REJECT" if chk.chk_err else "ACCEPT"
        self.n_items, self.n_compared, self.n_ignored = chk.n_items, chk.n_compared, chk.n_ignored
        self.n_tx_bytes, self.n_rx_bytes = chk.n_tx_bytes, chk.n_rx_bytes
        self.first_err_line, self.err_id = chk.first_err_line, chk.err_id
        self.cfg_oob, self.scn_oob, self.oob_id = chk.cfg_oob, chk.scn_oob, chk.oob_id
        self.race_id = chk.race_id
        self.stall_seen = chk.stall_seen
        self.oob = [OOB_NAMES[b] for b in range(len(OOB_NAMES)) if chk.oob_id >> b & 1]
        self.errors = [ERR_NAMES[b] for b in sorted(ERR_NAMES) if chk.err_id >> b & 1]
        self.bytes, self.reports = chk.bytes, chk.reports
        return self

    def as_dict(self):
        return dict(verdict=self.verdict, n_items=self.n_items, n_compared=self.n_compared,
                    n_ignored=self.n_ignored, n_tx_bytes=self.n_tx_bytes, n_rx_bytes=self.n_rx_bytes,
                    first_err_line=self.first_err_line, errors=self.errors, cfg_oob=self.cfg_oob,
                    scn_oob=self.scn_oob, oob=self.oob, race_id=self.race_id,
                    stall_seen=self.stall_seen)


def read_trace(path):
    tools = pathlib.Path(__file__).resolve().parents[2] / "tools"
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    import spi_host_trace
    return spi_host_trace.read(path)


def run(trace, version=None, en_scb=1, reg_only=0, intended=0, t_ps=10000, hold=1, engine_finish=0) -> Result:
    """Run a canonical trace. Lines after the eot line are not checker input (they raise scn_oob
    if they carry an event). A trace without eot gets check_phase after its last line, as in the
    replay engine, and the log says so."""
    tr = read_trace(trace) if isinstance(trace, (str, pathlib.Path)) else trace
    chk = SpiHostChecker(version or tr.cfg.get("version", "master"), tr.cfg, en_scb, reg_only, intended,
                         t_ps, engine_finish)
    last = None
    for l in tr.lines:
        last = line_inputs(l)
        chk.step(last, hold=hold)
    if not chk.done:
        chk.log.append("no eot event: check_phase after the last line (no verdict by INTERFACE.md 1.6)")
        if last is not None and not chk.fatal:
            held = dict(last, tx_wr=0, cmd_wr=0, rx_rd=0, eot=0)
            for _ in range(hold):
                if not chk.fatal:
                    chk._checker_line(held)
        chk._check_phase()
    if chk.items:
        chk.items[-1]["samples_left"] = len(chk.q)
    return Result(chk)


def main(argv):
    import argparse
    import json
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("trace")
    ap.add_argument("--version", choices=sorted(VERSIONS))
    ap.add_argument("--en-scb", type=int, default=1)
    ap.add_argument("--reg-only", type=int, default=0)
    ap.add_argument("--intended", type=int, default=0, help="CONTROL EXPERIMENTS ONLY (bit mask)")
    ap.add_argument("--hold", type=int, default=1)
    ap.add_argument("--log", action="store_true")
    a = ap.parse_args(argv)
    r = run(a.trace, a.version, a.en_scb, a.reg_only, a.intended, hold=a.hold)
    d = r.as_dict()
    if a.log:
        d["log"] = r[2]
    print(json.dumps(d, indent=1))
    return 1 if r.rejected else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
