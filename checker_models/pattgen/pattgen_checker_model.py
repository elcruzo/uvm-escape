#!/usr/bin/env python3
"""Python port of the OpenTitan PATTGEN UVM checker (monitor + scoreboard), channel 0.

Versions: "master" (lowRISC/opentitan d19cc6e4) and "eg" (earlgrey_1.0.0, 5f6c2406).
Standard library only.  Mapping table, abstractions and open questions: FIDELITY.md.

This port is LITERAL: the monitor keeps the real bit queue `data_q`, `bit_cnt` is an integer,
`cfg.length` is the product (len+1)*(reps+1), the scoreboard builds the expected bit queue with the
two nested loops of generate_exp_items and compares the queues element-wise.  The SystemVerilog
ports use a streamed comparison instead (FIDELITY.md Section 5, A1); xcheck/ compares the two.

Citations: M = pattgen_agent/pattgen_monitor.sv (same line numbers in both versions),
S = master dv/env/pattgen_scoreboard.sv, eS = earlgrey dv/env/pattgen_scoreboard.sv,
V / eV = dv/env/seq_lib/pattgen_base_vseq.sv (master / earlgrey).

API
    run(version, trace_or_path, **options) -> (rejected, items, log)
    read_trace(path) / write_trace(path, trace) / expand(trace, **derive_options)

Canonical trace (harness/pattgen/INTERFACE.md Section 4), one line per cycle after reset release:
    <enable> <intr_done> <pcl> <pda> [<done_seen> <eot>
                                      [<en_tl> <dis_tl> <cfg_upd> <done_clr> <err_inj> [<rd0_seen>]]]
Columns 7..12 are an extension local to checker_models/pattgen (FIDELITY.md Section 3).  Columns
that are absent are derived by expand() with the plan of harness/replay_pattgen/replay.py.  4- and 6-column files are read
and written with tools/pattgen_trace.py.
"""
from __future__ import annotations

import dataclasses
import pathlib
import sys

VERSIONS = ("master", "eg")
CFG_KEYS = ["prediv", "len", "reps", "data", "polarity", "inact_pcl", "inact_pda"]
CFG_DEFAULT = dict(prediv=0, len=0, reps=0, data=0, polarity=0, inact_pcl=0, inact_pda=0)
EVENT_COLS = ["done_seen", "eot", "en_tl", "dis_tl", "cfg_upd", "done_clr", "err_inj", "rd0_seen"]

# Queue bounds of the SystemVerilog ports (FIDELITY.md Section 6).  The Python port has unbounded
# queues; it raises cfg_oob in the cycle in which the SV port would overflow.
DUT_Q_DEPTH = 4   # published-but-uncompared DUT items (1 held by compare_trans + 3 in the FIFO)
EXP_Q_DEPTH = 15  # exp_item_q entries


# ------------------------------------------------------------------------------------------------
# Trace reader / writer
#   4- and 6-column traces: tools/pattgen_trace.py (the canonical reader/writer).
#   11- and 12-column traces (extension of this directory): the local parser below, because the canonical
#   reader rejects any width other than 4 or 6.
# ------------------------------------------------------------------------------------------------
_TOOLS = pathlib.Path(__file__).resolve().parents[2] / "tools"
if str(_TOOLS) not in sys.path:
    sys.path.insert(0, str(_TOOLS))
try:
    import pattgen_trace as _PT          # canonical format
except ImportError:                      # stand-alone use of this file
    _PT = None


@dataclasses.dataclass
class Trace:
    cfg: dict
    cycles: list  # tuples of 4, 6, 11 or 12 ints

    def copy(self):
        return Trace(dict(self.cfg), [tuple(c) for c in self.cycles])


def _parse_local(text) -> Trace:
    cfg, cycles, body = dict(CFG_DEFAULT), [], False
    for line in text.splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        if line == "---":
            body = True
        elif not body:
            k, v = line.split("=")
            cfg[k.strip()] = int(v, 0)
        else:
            row = tuple(int(x) for x in line.split())
            if len(row) not in (4, 6, 11, 12):
                raise ValueError(f"trace line must have 4, 6, 11 or 12 columns: {line!r}")
            cycles.append(row)
    return Trace(cfg, cycles)


def read_trace(path) -> Trace:
    text = pathlib.Path(path).read_text()
    if _PT is not None:
        try:
            t = _PT.parse(text)
            return Trace(dict(t.cfg), list(t.cycles))
        except ValueError:
            pass                         # 11/12-column extension
    return _parse_local(text)


def write_trace(path, tr):
    width = len(tr.cycles[0]) if tr.cycles else 4
    if _PT is not None and width in (4, 6):
        _PT.write(path, _PT.Trace(dict(tr.cfg), [tuple(c) for c in tr.cycles]))
        return
    lines = []
    for k in CFG_KEYS:
        lines.append(f"{k}={tr.cfg[k]:#x}" if k == "data" else f"{k}={tr.cfg[k]}")
    lines.append("---")
    lines += [" ".join(str(x) for x in c) for c in tr.cycles]
    pathlib.Path(path).write_text("\n".join(lines) + "\n")


def expand(tr, done_lag=2, en_lead=0, dis_lead=0, cfg_upd_line=-1, clr_lag=1, poll_at=()):
    """Return (rows, cfg_pre): one dict per cycle with every checker input, and a flag saying that
    update_pattgen_agent_cfg ran before line 0.  Absent columns are derived with the plan of
    harness/replay_pattgen/replay.py (binding: harness/pattgen/INTERFACE_CHECKER.md, "Settled by
    execution"):

    done_seen : first line with intr_done=1, plus done_lag (default 2)     (4-column traces)
    eot       : last line                                                  (4-column traces)
    en_tl     : first line with enable=1, minus en_lead (default 0)        (4/6-column traces)
    dis_tl    : first line with enable=0 after enable=1, minus dis_lead    (4/6-column traces)
    cfg_upd   : before line 0 (cfg_upd_line = -1), or on line cfg_upd_line (4/6-column traces)
    done_clr  : the enable-fall line plus clr_lag (default 1)              (4/6-column traces)
    err_inj   : 0                                                          (4/6-column traces)
    rd0_seen  : the lines of poll_at                                       (4/6/11-column traces)
    Lines after the first line with eot=1 are dropped, as replay.py does.
    An 11- or 12-column trace carries its own events; cfg_pre is then False.
    """
    cycles = list(tr.cycles)
    width = len(cycles[0]) if cycles else 4
    if width >= 6:
        e = next((i for i, c in enumerate(cycles) if c[5]), None)
        if e is not None:
            cycles = cycles[:e + 1]
    n = len(cycles)
    rows = []
    en = [c[0] for c in cycles]
    rise = next((i for i in range(n) if en[i]), None)
    fall = None
    if rise is not None:
        fall = next((i for i in range(rise + 1, n) if not en[i]), None)
    if width >= 6:
        done = [c[4] for c in cycles]
        eot = [c[5] for c in cycles]
    else:
        done, eot = [0] * n, [0] * n
        first = next((i for i in range(n) if cycles[i][1]), None)
        if first is not None and first + done_lag < n:
            done[first + done_lag] = 1
    if n and not any(eot):
        eot[n - 1] = 1
    cfg_pre = False
    rd0 = [0] * n
    for p in poll_at:
        if 0 <= p < n:
            rd0[p] = 1
    if width >= 11:
        ext = [tuple(c[6:11]) for c in cycles]
        if width >= 12:
            rd0 = [c[11] for c in cycles]
    else:
        en_tl, dis_tl, cfg_upd, done_clr, err = ([0] * n for _ in range(5))
        if rise is not None and rise - en_lead >= 0:
            en_tl[rise - en_lead] = 1
        if cfg_upd_line < 0:
            cfg_pre = True
        elif cfg_upd_line < n:
            cfg_upd[cfg_upd_line] = 1
        if fall is not None:
            if fall - dis_lead >= 0:
                dis_tl[fall - dis_lead] = 1
            if fall + clr_lag < n:
                done_clr[fall + clr_lag] = 1
        ext = list(zip(en_tl, dis_tl, cfg_upd, done_clr, err))
    for i, c in enumerate(cycles):
        rows.append(dict(enable=c[0], intr_done=c[1], pcl=c[2], pda=c[3], done_seen=done[i],
                         eot=eot[i], en_tl=ext[i][0], dis_tl=ext[i][1], cfg_upd=ext[i][2],
                         done_clr=ext[i][3], err_inj=ext[i][4], rd0_seen=rd0[i]))
    return rows, cfg_pre


# ------------------------------------------------------------------------------------------------
# The checker
# ------------------------------------------------------------------------------------------------
class PattgenChecker:
    """One instance = pattgen_monitor (channel 0) + pattgen_scoreboard (channel 0) after the first
    reset release.  step() consumes one trace line."""

    def __init__(self, version, cfg, pda_prev=0, seq_first=0, en_scb=1, cfg_pre=False):
        assert version in VERSIONS
        self.version = version
        self.cfg = dict(CFG_DEFAULT, **cfg)
        self.pda_prev_sel = pda_prev
        self.seq_first = seq_first
        self.en_scb = en_scb
        self.log = []
        self.items = []
        # ---- agent cfg (pattgen_agent_cfg.sv:11-15): declaration values --------------------
        self.cfg_length = 0          # cfg.length[0]
        self.cfg_polarity = 0        # cfg.polarity[0]
        self.channel_done = 0        # cfg.channel_done[0]
        self.error_injected = 0      # cfg.error_injected[0]
        # ---- monitor, collect_channel_trans iteration state (M:41-88) ----------------------
        self.data_q = []             # dut_item.data_q            M:48
        self.bit_cnt = 0             # M:49
        self.waiting = False         # blocked in wait(cfg.channel_done)   M:68
        self.errp_pos = False        # error_channel_process passed M:104
        # Pin values before line 0: the reset value of the output flops (binding:
        # harness/replay_pattgen/SAMPLING.md Section 2, pcl[-1] = 0).  M:26, M:176: the monitor
        # waits for an edge from the release of reset; there is no first-line exemption.
        self.pcl_prev = 0
        self.pda_prev = 0
        if cfg_pre and en_scb:
            # update_pattgen_agent_cfg before line 0 (the default position of the replay plan)
            self.cfg_polarity = self.cfg["polarity"]
            self.cfg_length = (self.cfg["len"] + 1) * (self.cfg["reps"] + 1)
        # ---- scoreboard --------------------------------------------------------------------
        self.start = 0               # channel_cfg[0].start       (pattgen_channel_cfg.sv:9)
        self.stop = 0                # channel_cfg[0].stop
        self.exp_item_q = []         # S:15
        self.item_fifo = []          # S:11
        self.held = None             # dut_item taken by item_fifo.get(), S:254
        # ---- verdict -----------------------------------------------------------------------
        self.chk_err = False
        self.first_err = None
        # Line stamp that harness/replay_pattgen/common/replay_tb.sv prints for the same event:
        # its line counter advances 1 ns after the clock edge, so an event caused by a pin edge
        # of line i carries the stamp i-1, and an event caused by a sequence-side action of
        # line i carries i.  Used by xcheck/replay_diff.py only.
        self.first_err_stamp = None
        self._in_pin = False
        self._cmp_in_step = 0
        self.n_compared = 0
        self.n_ignored = 0           # scoreboard "drop exp_item" events, S:284
        self.n_mon_dropped = 0       # monitor iterations ended without item_port.write
        self.cfg_oob = False
        self.scn_oob = False
        self.ended = False
        self.cycle = -1
        self.events = []             # per-cycle event records for the cross-check

    # ---- helpers ---------------------------------------------------------------------------
    def _err(self, msg):
        self.chk_err = True
        if self.first_err is None:
            self.first_err = self.cycle
            self.first_err_stamp = self.cycle - (1 if self._in_pin else 0)
        self.log.append(f"[{self.cycle}] ERROR {msg}")

    def _new_iteration(self):
        # M:46-49: forever begin ... dut_item = create; bit_cnt = 0; and a new
        # error_channel_process waits for a new posedge of cfg.error_injected (M:82,104)
        self.data_q = []
        self.bit_cnt = 0
        self.waiting = False
        self.errp_pos = False

    def _resolve(self):
        # M:68-77
        if self.waiting and self.channel_done:
            if not self.error_injected:          # reset_asserted is 0 after the first reset
                item = list(self.data_q)
                exp = self._exp_bits()
                rec = dict(cycle=self.cycle, stamp=self.cycle - (1 if self._in_pin else 0),
                           len=len(item),
                           bits=sum(b << k for k, b in enumerate(item[:64])),
                           match=int(item == exp))
                self.items.append(rec)
                self.ev["item"] = rec
                self.item_fifo.append(item)      # item_port.write -> analysis fifo   M:72
                # the SV port compares once at the end of the step: count this step's compares
                if len(self.item_fifo) + (self.held is not None) + self._cmp_in_step > DUT_Q_DEPTH:
                    self.cfg_oob = True
                self.channel_done = 0            # M:76
                self.log.append(f"[{self.cycle}] monitor: item published, {len(item)} bits")
            else:
                self.n_mon_dropped += 1
                self.log.append(f"[{self.cycle}] monitor: item dropped at M:70 (error_injected)")
            self._new_iteration()                # M:83-87 join_any, disable fork, loop

    def _exp_bits(self):
        # S:275-279 / eS:222-226
        c = self.cfg
        out = []
        for _r in range(c["reps"] + 1):
            for l in range(c["len"] + 1):
                out.append((c["data"] >> l) & 1)
        return out

    # ---- sub-steps -------------------------------------------------------------------------
    def _pin_step(self, pcl, pda):
        if self.en_scb and not self.waiting:
            # M:172-178 get_pcl_edge, M:131-132
            if self.cfg_polarity:
                edge = self.pcl_prev == 1 and pcl == 0
            else:
                edge = self.pcl_prev == 0 and pcl == 1
            if edge:
                bit = self.pda_prev if self.pda_prev_sel else pda
                self.data_q.append(bit)          # M:63
                self.bit_cnt += 1                # M:64
                if not (self.bit_cnt < self.cfg_length):   # M:65
                    self.waiting = True
        if self.en_scb:
            self._resolve()

    def _seq_step(self, r):
        if not self.en_scb:
            # cfg.en_monitor = cfg.en_scb (V:121): monitor blocked at M:47; scoreboard returns at
            # cip_base_scoreboard.sv:187,212 before process_tl_access.
            return
        c = self.cfg
        if r["cfg_upd"]:                          # V:457-462 update_pattgen_agent_cfg
            self.cfg_polarity = c["polarity"]
            self.cfg_length = (c["len"] + 1) * (c["reps"] + 1)
        if r["err_inj"] and not self.error_injected:      # V:289
            if not self.errp_pos:                 # M:104-105
                self.errp_pos = True
                self.bit_cnt = 0
        elif not r["err_inj"] and self.error_injected:    # V:307
            if self.errp_pos:                     # M:108 -> M:83-84
                self.n_mon_dropped += 1
                self.log.append(f"[{self.cycle}] monitor: item dropped (error_channel_process)")
                self._new_iteration()
        self.error_injected = r["err_inj"]
        rd0 = r.get("rd0_seen", 0)
        if (r["done_seen"] + rd0 + r["en_tl"] + r["dis_tl"] > 1) or \
                (r["done_seen"] and r["done_clr"]):
            self.scn_oob = True
        # TL accesses in the order of the sequence: CTRL(enable 1), INTR_STATE reads,
        # CTRL(enable 0); then the sequence's channel_done = 0.
        if r["en_tl"]:                            # S:145-157, CTRL write with enable_ch0 = 1
            if not self.start and not self.stop:
                self.start = 1
        if rd0:                                   # S:205 with done_ch0 = 0; S:210 does nothing
            self.stop = 0
        if r["done_seen"]:
            self.channel_done = 1                 # V:303
            self.stop = 1                         # S:205
            self._generate_exp_items(error_injected=0)    # S:210
        self._resolve()
        if r["dis_tl"]:                           # S:158-164, CTRL write with enable_ch0 = 0
            if self.start and not self.stop:
                self.stop = 1
                self._generate_exp_items(error_injected=1)
        if r["done_clr"]:
            self.channel_done = 0                 # V:343

    def _generate_exp_items(self, error_injected):
        # S:268-288 / eS:215-235
        if self.start and self.stop:
            if not error_injected:
                self.exp_item_q.append(self._exp_bits())
                if len(self.exp_item_q) + self._cmp_in_step > EXP_Q_DEPTH:
                    self.cfg_oob = True
                self.log.append(f"[{self.cycle}] scb: exp_item generated")
            else:
                self.n_ignored += 1
                self.log.append(f"[{self.cycle}] scb: drop exp_item")
            self.start = 0                        # reset_channel_config(), kind == ""
            self.stop = 0

    def _compare(self):
        # S:249-266 compare_trans_ / eS:196-213 compare_trans
        while True:
            if self.held is None:
                if not self.item_fifo:
                    return
                self.held = self.item_fifo.pop(0)         # S:254
            if not self.exp_item_q:                       # S:255
                return
            exp = self.exp_item_q.pop(0)                  # S:256
            self.n_compared += 1
            self._cmp_in_step += 1
            ok = self.held == exp                         # S:258 uvm compare(): data_q only
            self.ev["cmp"] = int(ok)
            if not ok:
                self._err(f"channel 0 item mismatch (dut {len(self.held)} bits, exp {len(exp)} bits)")
            else:
                self.log.append(f"[{self.cycle}] scb: item match")
            self.held = None

    def _eot(self):
        # S:73-79 check_phase / eS:246-252
        for _ in self.exp_item_q:
            self._err("exp_item_q[0] item uncompared")           # DV_EOT_PRINT_Q_CONTENTS
        for _ in self.item_fifo:
            self._err("item_fifo[0] item uncompared")            # DV_EOT_PRINT_TLM_FIFO_CONTENTS
        if self.held is not None:
            self.log.append(f"[{self.cycle}] note: one DUT item held by compare_trans at "
                            "end of test is not reported")
        self.ended = True

    # ---- one trace line --------------------------------------------------------------------
    def step(self, r):
        self.cycle += 1
        self.ev = {}
        self._cmp_in_step = 0
        if not self.ended:
            c = self.cfg
            if c["len"] > 63 or c["reps"] > 1023:
                self.cfg_oob = True
            # The compare path runs in zero time (A5); it is evaluated after each sub-step so
            # that the cause of a report (pin edge or sequence-side action) is known.
            if self.seq_first:
                self._seq_step(r)
                self._compare()
                self._in_pin = True
                self._pin_step(r["pcl"], r["pda"])
                self._compare()
                self._in_pin = False
            else:
                self._in_pin = True
                self._pin_step(r["pcl"], r["pda"])
                self._compare()
                self._in_pin = False
                self._seq_step(r)
                self._compare()
            if r["eot"]:
                self._eot()
            self.pcl_prev = r["pcl"]
            self.pda_prev = r["pda"]
        self.ev.update(chk_err=int(self.chk_err), n_compared=self.n_compared,
                       n_ignored=self.n_ignored, n_mon_dropped=self.n_mon_dropped,
                       cfg_oob=int(self.cfg_oob), scn_oob=int(self.scn_oob))
        self.events.append(self.ev)
        return self.ev


def run(version, trace, pda_prev=0, seq_first=0, en_scb=1, full=False, cfg_pre=None, **derive):
    """Run one trace.  Returns (rejected, items, log); with full=True returns the checker object."""
    if not hasattr(trace, "cycles"):
        trace = read_trace(trace)
    rows, pre = expand(trace, **derive)
    if cfg_pre is not None:
        pre = cfg_pre
    chk = PattgenChecker(version, trace.cfg, pda_prev=pda_prev, seq_first=seq_first, en_scb=en_scb,
                         cfg_pre=pre)
    for r in rows:
        chk.step(r)
    if full:
        return chk
    return chk.chk_err, chk.items, chk.log


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("version", choices=VERSIONS)
    ap.add_argument("trace")
    ap.add_argument("--pda-prev", type=int, default=0)
    ap.add_argument("--seq-first", type=int, default=0)
    ap.add_argument("--en-scb", type=int, default=1)
    a = ap.parse_args(argv)
    chk = run(a.version, a.trace, a.pda_prev, a.seq_first, a.en_scb, full=True)
    for line in chk.log:
        print(line)
    print(f"verdict={'REJECT' if chk.chk_err else 'ACCEPT'} first_err={chk.first_err} "
          f"items={len(chk.items)} n_compared={chk.n_compared} n_ignored={chk.n_ignored} "
          f"n_mon_dropped={chk.n_mon_dropped} cfg_oob={int(chk.cfg_oob)} scn_oob={int(chk.scn_oob)}")
    return 1 if chk.chk_err else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
