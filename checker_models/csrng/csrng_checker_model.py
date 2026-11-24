#!/usr/bin/env python3
"""Python port of the OpenTitan CSRNG UVM checker (csrng_monitor + csrng_scoreboard), scenario v1
(harness/csrng/SCENARIO.md Section 6: hardware application interface 0, enabled throughout),
both pinned versions.  Standard library only.

  rejected, items, log = check(trace, version=None)

`trace` is a tools/csrng_trace.py Trace (canonical format, harness/csrng/INTERFACE.md Section 6) or
any object with the same columns as harness/replay_csrng/ctrace.Trace.  `rejected` is True exactly
when the real checker would raise uvm_error / uvm_fatal (every report of the slice is a
uvm_fatal).  `items` are the monitor items (line, acmd, clen, flags, glen, status, n_words) and
`log` carries the counters of harness/replay_csrng/replay.py: n_items, n_compared,
n_status_compared, n_words_compared, n_ignored, first_err_line, err, err_orig_line, model.

Sources ("M mon" = artifacts/opentitan_csrng/master/csrng_agent/csrng_monitor.sv, "E mon" =
.../earlgrey_1.0.0/..., "M scb" / "E scb" = .../dv/env/csrng_scoreboard.sv, "ppm" =
push_pull_agent/push_pull_monitor.sv, "if" = csrng_agent/csrng_if.sv).  Binding timing:
harness/replay_csrng/SETTLED.md.  Mapping table, abstractions, start-up state and hypotheses:
checker_models/csrng/FIDELITY.md.

FIDELITY: the behaviour of the UVM code is reproduced as-is, including apparent defects.

Order inside one line (the edge that ends trace line i).  The verdict and the line of the first
report do not depend on it; the counters at a fatal report and the kind of that report do.
Exact order (default), settled by execution on the real classes under Verilator 5.050
(FIDELITY.md Section 2.3):
  1. the open Generate collection: capture at a rising edge; if it closes (glen-th rising edge,
     or acknowledgement) the item is written and the commands queued on EARLIER lines are
     decoded (M mon:55-101);
  2. if it closed at the glen-th rising edge and the scoreboard is not in the seed wait:
     process_csrng_cmd_fifo runs until it blocks (M scb:632-706);
  3. the entropy item of the line reaches collect_seeds (M scb:610-622): the arbiter index is
     read (trace column c1 of line i+1; of line i on the last line), the seed is queued or the
     fatal report is raised;
  4. if the collection closed at the acknowledgement and the scoreboard is not in the seed
     wait: process_csrng_cmd_fifo runs until it blocks;
  5. the command completed by the word of THIS line is decoded; process_csrng_cmd_fifo runs
     until it blocks.
Canonical order (`defer=True`, the SV ports): seed, every item of the line, scoreboard.

The data comparison is kept in tag form.  Two realisations of "the scoreboard's prediction
equals the block the tag names" are computed side by side:
  bit mode   one bit hist_eq plus the per-command reference attributes (the SV ports use it);
  term mode  the working states of the scoreboard model and of the reference history as
             hash-consed terms over Update / Advance; exact under assumptions A1, A2 of
             FIDELITY.md Section 5.
They differ only where the bit mode raises hist_oob (FIDELITY.md Section 5.4); `exact=True`
selects the term mode for the verdict.

`defer=True` reproduces the timing of the synchronous SV ports, which learn the arbiter index
of a seed one line late (FIDELITY.md Section 2.4); `steps=True` records every port output
after every line (used by xcheck/xcheck.py).
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools"))
import csrng_trace as CT  # noqa: E402  canonical reader / writer

INS, RES, GEN, UPD, UNI = 1, 2, 3, 4, 5
MUBI4_TRUE, MUBI4_FALSE = 0x6, 0x9
STS_SUCCESS, STS_INVALID_ACMD, STS_INVALID_GEN_CMD, STS_INVALID_CMD_SEQ, STS_RESEED_CNT = 0, 1, 2, 3, 4
M384 = (1 << 384) - 1
M32 = 0xFFFFFFFF
RESEED_RESET = 0xFFFFFFFF

# original-source line of each report, per version (csrng_scoreboard.sv)
ORIG = {"master": {"status": 643, "data": 678, "fips": 680, "arb": 621},
        "eg": {"status": 629, "data": 660, "fips": 662, "arb": 609}}
ERR_CODE = {"": 0, "status": 1, "data": 2, "fips": 3, "arb": 4}


def rows_of(tr):
    """Per line: (rv, rr, bus, ack, sts, gv, gr, gf, tag, er, ea, ef, arb, eot), up to and
    including the first line with eot = 1.  Missing c1/c2 columns read as 0."""
    out = []
    if hasattr(tr, "cycles"):
        for i, c in enumerate(tr.cycles):
            arb = eot = 0
            if tr.extra is not None and tr.extra[i]:
                arb, eot = int(tr.extra[i][0]), int(tr.extra[i][1])
            out.append(tuple(c) + (arb, eot))
            if eot:
                break
    else:  # typed view of harness/replay_csrng/ctrace.py
        for l in tr.lines:
            out.append((l.rv, l.rr, l.bus, l.ack, l.sts, l.gv, l.gr, l.gf, l.tag, l.er, l.ea, l.ef,
                        l.arb, l.eot))
            if l.eot:
                break
    return out


class _Cmd:
    """One command as transferred on the command bus (pin time)."""
    __slots__ = ("idx", "a4", "a3", "clen", "flag0", "glen", "add", "hdr_line", "last_line", "ok", "want",
                 "ref_T", "seeded")

    def __init__(self, idx, bus, line):
        self.idx = idx
        self.a4 = bus & 0xF                 # 4-bit field of the header
        self.a3 = bus & 0x7                 # acmd_e is 3 bits wide: the cast truncates (M mon:66)
        self.clen = (bus >> 4) & 0xF
        self.flag0 = (bus >> 8) & 0xF
        self.glen = (bus >> 12) & 0xFFF
        self.add = 0
        self.hdr_line = line
        self.last_line = None
        self.ok = False                     # reference attribute, bit mode (FIDELITY 5.3)
        self.want = None                    # command whose reference seed makes the materials equal
        self.ref_T = None                   # term mode: reference state the blocks are drawn from
        self.seeded = self.a3 in (INS, RES) and self.flag0 != MUBI4_TRUE   # M scb:655, E scb:640,681


class Checker:
    def __init__(self, cfg, version=None, *, exact=False, xtag=None, nc=None, gl=7, ns=None,
                 defer=False, steps=False):
        self.version = version or cfg.get("version", "master")
        if self.version not in ("master", "eg"):
            raise ValueError(f"version must be master or eg: {self.version!r}")
        self.master = self.version == "master"
        self.cfg = cfg
        self.exact, self.xtag, self.nc, self.gl, self.ns = exact, xtag, nc, gl, ns
        self.defer, self.want_steps = defer, steps
        self.interval = cfg["reseed_interval"] & M32
        self.force = bool(cfg["fips_force_en"] and cfg["fips_force"])   # M scb:514-515, E scb:504-505
        # ---- flags
        self.bound_oob = False                 # a bound of the port is exceeded (sticky)
        self.hist_oob = False                  # bit mode not exact from here on (sticky)
        self.tag_oob = False                   # a data verdict that no tag can express (sticky)
        self.tag_amb = None                    # first such comparison: (capture line, G op index, word)
        self.order_dep = False                 # acknowledgement and glen-th rising edge on one line
        self.cur_acked = False                 # the last header transferred has seen an acknowledgement
        self.at_eot = False
        self.s_ops = []                        # operations the scoreboard model executed (replay_diff)
        self.scn = [False, False, self.interval != RESEED_RESET]
        # ---- pin-time command parser (same grammar as M mon:62-74)
        self.cmds = []                         # every command whose header was transferred
        self.p_open = None                     # command whose data words are outstanding
        self.p_need = 0
        self.n_cplt = 0                        # complete commands
        # ---- scenario flags (replay.py::scn_oob in synchronous form)
        self.seen_uni = False
        self.prev = None                       # previous line
        self.had_ack = False                   # an acknowledgement since the current command was presented
        self.ack_latch = False                 # had_ack of the previous command when this header was presented
        # ---- reference history (ctrace.reference_ops in synchronous form)
        self.r_inst = False
        self.r_dead = False
        self.r_rsd = 0
        self.r_fresh = False                   # reference state is exactly Instantiate(material)
        self.r_fidx = None                     # index, additional data, seededness of that Instantiate
        self.r_fadd = 0
        self.r_fseeded = False
        self.w_got = False                     # a seed handshake lies in the window of the current command
        self.w_seed_line = None
        self.w_closed = False                  # the window of the current command is closed
        self.w_need = False                    # the current command executes in the reference with a seed
        self.g_idx = None                      # request in progress (INTERFACE.md 5 item 2)
        # ---- term mode
        self._terms = {}
        self.Z = self._t("Z")
        self.r_term = None
        self.r_pend = None                     # seeded reference operation waiting for its seed
        # ---- seeds
        self.es_q = []                         # es_item_q[0]: (fips, owner, line)
        self.pd = None                         # defer mode: seed of the previous line
        self.snap = None                       # defer mode: counters before the line of that seed
        # ---- monitor
        self.m_next = 0                        # commands the monitor has taken from its fifo
        self.gen = None                        # Generate being collected: dict(cmd, start, words)
        self.gv_prev = 0
        self.items = []
        # ---- scoreboard
        self.fifo = []                         # csrng_cmd_fifo[0]
        self.s_wait = None                     # item blocked in wait_es_item_or_disable
        self.cmd_sts = STS_SUCCESS             # M scb:58, E scb:27
        self.st = False                        # cfg.status[0]
        self.rc = 0                            # cfg.reseed_counter[0]
        self.compl = False                     # cfg.compliance[0]
        self.eq = False                        # bit mode: model state equals reference state
        self.s_term = self.Z
        self.n_status = 0
        self.n_words = 0
        self.model = []
        self.eq_disagree = 0                   # Generates on which bit mode and term mode differ
        self.eq_disagree_unflagged = 0
        # ---- verdict
        self.err = ""
        self.err_line = None
        self.steps = []
        self.item_valid = False

    # --------------------------------------------------------------------------------------------
    def _t(self, *key):
        return self._terms.setdefault(key, len(self._terms))

    def _fatal(self, kind, line):
        if not self.err:
            self.err, self.err_line = kind, line

    @property
    def n_items(self):
        return len(self.items)

    # --------------------------------------------------------------------------------------------
    # Pin time: command parser, scenario flags, reference history.
    def _pin(self, i, row):
        rv, rr, bus, ack, sts, gv, gr, gf, tag, er, ea, ef, arb, eot = row
        p = self.prev
        # scn_oob[1]: E1, E4 (replay.py::scn_oob)
        if p is not None:
            if p[0] and not p[1] and (not rv or bus != p[2]):
                self.scn[1] = True
            if ea and p[10]:
                self.scn[1] = True
        if ea and not er:
            self.scn[1] = True
        # scn_oob[1]: E2 as the sequence produces it (replay.py::seq_acks): a header is presented
        # only after an acknowledgement that follows the presentation of the previous header.
        starts = rv and not (p is not None and p[0] and not p[1])
        if starts and self.p_open is None:
            self.ack_latch, self.had_ack = self.had_ack, False
        if ack:
            self.had_ack = True
            self.cur_acked = True
        if arb > 3 or arb < 0:
            self.bound_oob = True

        if rv and rr:
            if self.p_open is None:
                # ---- header
                if self.cmds and not self.ack_latch:
                    self.scn[1] = True
                self.cur_acked = self.had_ack  # replay.py::seq_acks: first acknowledgement at or after
                                               # the line on which this header was first presented
                if self.w_need and not self.w_got:
                    self.r_dead = True         # ctrace.reference_ops: the history ends here
                    self.r_pend = None
                    self.r_term = None
                c = _Cmd(len(self.cmds), bus, i)
                if self.nc is not None and c.idx >= self.nc:
                    self.bound_oob = True
                # scn_oob[0] (replay.py::scn_oob; 4-bit acmd)
                if c.idx == 0 and c.a4 != INS: self.scn[0] = True
                if c.idx > 0 and c.a4 == INS: self.scn[0] = True
                if self.seen_uni: self.scn[0] = True
                if c.a4 not in (1, 2, 3, 4, 5): self.scn[0] = True
                if c.a4 == GEN and c.glen == 0: self.scn[0] = True
                if c.clen > 12: self.scn[0] = True
                if c.a4 == UNI and c.clen != 0: self.scn[0] = True
                if c.a4 == UNI: self.seen_uni = True
                self.cmds.append(c)
                self.p_open, self.p_need = c, c.clen
                self.w_got, self.w_seed_line, self.w_closed, self.w_need = False, None, False, False
                if c.a4 == GEN:
                    self.g_idx = c.idx
            else:
                # ---- data word i of the command at bits [32i+31:32i] (M scb:645-648, E scb:630-633);
                # words 12..14 are shifted out of the 384-bit value
                c = self.p_open
                k = c.clen - self.p_need
                c.add |= (bus << (32 * k)) & M384
                self.p_need -= 1
            if self.p_need == 0:
                c = self.p_open
                c.last_line = i
                self.p_open = None
                self.n_cplt += 1
                self._ref_complete(c)
        # ---- seed handshake: which command's reference seed is it (ctrace.commands)
        self.seed_owner = None
        if er and ea:
            if self.cmds and not self.w_got and not self.w_closed:
                self.w_got, self.w_seed_line = True, i
                self.seed_owner = self.cmds[-1].idx
                if self.r_pend is not None and self.r_pend[1] == self.seed_owner:
                    kind, _, add, base = self.r_pend
                    self.r_term = self._t("U", base, (i, add))
                    self.r_pend = None
        # ---- the window closes after the first acknowledgement on a line after the last word
        if ack and self.cmds and self.p_open is None and self.cmds[-1].last_line < i:
            self.w_closed = True
        self.prev = row

    def _pin_frozen(self, i, row):
        """After the fatal report: only the scenario flags (requester-side pins) keep running."""
        b, h = self.bound_oob, self.hist_oob
        self._pin(i, row)
        self.bound_oob, self.hist_oob = b, h

    def _ref_complete(self, c):
        """Reference attributes of a command at the line of its last word, and the reference step."""
        master = self.master
        dead, inst = self.r_dead, self.r_inst
        seeded4 = c.a4 in (INS, RES) and c.flag0 != MUBI4_TRUE
        ref_exec = False
        sdef = False
        if not dead:
            if c.a4 == INS:
                ref_exec = not inst
            elif c.a4 in (RES, UPD):
                ref_exec = inst
            elif c.a4 == GEN:
                ref_exec = sdef = inst and c.glen > 0 and self.r_rsd < self.interval
        # ---- attributes read by the scoreboard model (3-bit acmd)
        if c.a3 == INS:
            if ref_exec and c.a4 == INS:
                c.ok, c.want = True, c.idx
            elif (not dead and inst and self.r_fseeded == c.seeded and self.r_fadd == c.add):
                # the reference keeps its state; the scoreboard re-keys (M scb:507-511, E scb:497-501)
                if self.r_fresh:
                    c.ok, c.want = True, self.r_fidx
                else:
                    self.hist_oob = True       # FIDELITY 5.4: the states may meet again later
        elif c.a3 == RES:
            c.ok, c.want = (ref_exec and c.a4 == RES), c.idx
        elif c.a3 == GEN:
            c.ok = sdef
        elif c.a3 == UPD:
            c.ok = ref_exec and c.a4 == UPD
        if c.a3 == GEN and self.gl is not None and c.glen > self.gl:
            self.bound_oob = True
        # ---- reference step (term mode in parallel)
        if dead:
            return
        if c.a4 == INS and ref_exec:
            self.r_inst, self.r_rsd = True, 0
            self.r_fresh, self.r_fidx, self.r_fadd, self.r_fseeded = True, c.idx, c.add, seeded4
            self._ref_seeded_op(c, self.Z, seeded4)
        elif c.a4 == RES and ref_exec:
            self.r_rsd, self.r_fresh = 0, False
            self._ref_seeded_op(c, self.r_term, seeded4)
        elif c.a4 == GEN and ref_exec:
            t = self.r_term
            if (c.clen != 0) if master else (c.add != 0):
                t = self._t("U", t, (None, c.add))
            c.ref_T = t
            t = self._t("A", t, c.glen)
            self.r_term = self._t("U", t, (None, c.add))
            self.r_rsd += 1
            self.r_fresh = False
        elif c.a4 == UPD and ref_exec:
            self.r_term = self._t("U", self.r_term, (None, c.add))
            self.r_fresh = False
        elif c.a4 == UNI:
            self.r_inst, self.r_rsd, self.r_fresh = False, 0, False
            self.r_term = None

    def _ref_seeded_op(self, c, base, seeded4):
        if not seeded4:
            self.r_term = self._t("U", base, (None, c.add))
            return
        self.w_need = True
        if self.w_seed_line is not None:
            self.r_term = self._t("U", base, (self.w_seed_line, c.add))
        else:
            self.r_term, self.r_pend = None, ("U", c.idx, c.add, base)

    # --------------------------------------------------------------------------------------------
    # collect_seeds: M scb:609-629, E scb:588-618
    def _seed(self, line, fips, owner, arb):
        arb &= 3
        if arb == 3:                           # M scb:618-622 (m_num_apps = 3), E scb:608-610
            self._fatal("arb", line)
            return
        if arb == 0:
            if self.ns is not None and len(self.es_q) >= self.ns:
                self.bound_oob = True
            else:
                self.es_q.append((fips, owner, line))
        # arb 1, 2: queued for another instance; never read in the slice

    # --------------------------------------------------------------------------------------------
    # csrng_monitor::collect_valid_trans: M mon:55-101, E mon:56-102; SETTLED.md Section 3
    def _write_item(self, i, c, sts, words):
        flags = c.flag0 if self.master else (MUBI4_TRUE if c.flag0 == MUBI4_TRUE else MUBI4_FALSE)
        it = dict(line=i, acmd=c.a3, clen=c.clen, flags=flags, glen=c.glen, status=sts,
                  n_words=len(words), fips="".join(str(w[1]) for w in words), cmd=c, words=words)
        self.items.append(it)
        self.fifo.append(it)
        self.item_valid = True

    def _mon_gen(self, i, row):
        """The open Generate collection on this line.  Returns how it closed: None, 'rise' (the
        glen-th rising edge) or 'ack' (wait_cmd_ack_or_rst_n returned first)."""
        rv, rr, bus, ack, sts, gv, gr, gf, tag, er, ea, ef, arb, eot = row
        g = self.gen
        if g is None or i <= g["start"]:
            return None
        if gv and not self.gv_prev:            # @(posedge mon_cb.cmd_rsp.genbits_valid), M mon:79
            j = len(g["words"])
            t = self.xtag[i] if self.xtag is not None else (tag if tag < 7 else -1)
            att = self.g_idx == g["cmd"].idx   # the tag refers to the Generate being collected
            g["words"].append((t == j and att, gf, att, i))   # M mon:80-81; genbits_ready is not read
        full = len(g["words"]) == g["cmd"].glen
        if full and ack:
            # Both branches of the fork (M mon:76-85) end on this line.  The source does not order
            # them: word first (Verilator, SETTLED M11) gives glen words; acknowledgement first
            # gives glen - 1 words and a data mismatch.  FIDELITY.md Section 2.5.
            self.order_dep = True
        if full or ack:                        # join_any, M mon:76-85; if:68-71
            self._write_item(i, g["cmd"], sts, g["words"])   # status of this line, M mon:87
            self.gen = None
            return "rise" if full else "ack"
        return None

    def _mon_decode(self, i, row, n_cplt, ack_live=False):
        """Commands the monitor takes from its fifo on this line (complete commands below n_cplt).
        ack_live: the previous collection closed at its glen-th rising edge on a line with
        rsp_ack (order_dep).  Under Verilator the word branch runs before the clocking event of
        that edge is delivered, so the acknowledgement wait of a queued Generate started in the
        same time step returns at once: its item is written on this line with no word
        (observed on the real classes, FIDELITY.md Section 2.5 item 5)."""
        sts = row[4]
        while self.gen is None and self.m_next < n_cplt:
            c = self.cmds[self.m_next]
            self.m_next += 1
            if c.a3 == GEN and c.glen > 0 and not ack_live:
                self.gen = dict(cmd=c, start=i, words=[])
            else:
                self._write_item(i, c, sts, [])

    def _monitor(self, i, row, n_cplt_prev):
        closed = self._mon_gen(i, row)
        if closed:
            self._mon_decode(i, row, n_cplt_prev, closed == "rise" and bool(row[3]))
        self._mon_decode(i, row, self.n_cplt)

    # --------------------------------------------------------------------------------------------
    # process_csrng_cmd_fifo: M scb:632-706, E scb:621-706
    def _drain(self, line, limit=None):
        while not self.err:
            if self.s_wait is not None:
                if not self.es_q:
                    return                     # wait_es_item_or_disable blocks (M scb:140-160)
                it, self.s_wait = self.s_wait, None
                self._model(line, it, self.es_q.pop(0))
            else:
                if not self.fifo or (limit is not None and self.n_status >= limit):
                    return
                it = self.fifo.pop(0)
                self.n_status += 1
                if it["status"] != self.cmd_sts:          # M scb:643, E scb:629
                    self._fatal("status", line)
                    return
                c = it["cmd"]
                if c.seeded:
                    self.s_wait = it
                else:
                    self._model(line, it, None)

    def _model(self, line, it, seed):
        c = it["cmd"]
        master = self.master
        a = c.a3
        mat = (seed[2] if seed else None, c.add)
        if a == INS:
            self.model.append((line, "Instantiate"))
            if self.st:                                   # M scb:504-506, E scb:494-496
                self.cmd_sts = STS_INVALID_CMD_SEQ
            self.st, self.rc = True, 0
            self.compl = bool(seed and seed[0]) or self.force
            self.eq = c.ok and (seed[1] == c.want if seed else True)
            self.s_term = self._t("U", self.Z, mat)
            self.s_ops.append(("I", seed[2] if seed else None, c.add, seed[0] if seed else 0))
        elif a == RES:
            self.model.append((line, "Reseed"))
            if not self.st:                               # M scb:530-532 and :468-470; E scb:458-460
                self.cmd_sts = STS_INVALID_CMD_SEQ
            self.rc = 0
            self.compl = bool(seed and seed[0]) or self.force
            self.eq = self.eq and c.ok and (seed[1] == c.want if seed else True)
            self.s_term = self._t("U", self.s_term, mat)
            self.s_ops.append(("R", seed[2] if seed else None, c.add, seed[0] if seed else 0))
        elif a == GEN:
            self.model.append((line, "Generate"))
            skip = False
            if master:
                if not self.st:                           # M scb:563-564
                    self.cmd_sts = STS_INVALID_CMD_SEQ
                elif c.glen == 0:                         # M scb:565-568: return before any step
                    self.cmd_sts = STS_INVALID_GEN_CMD
                    skip = True
                elif self.rc == self.interval:            # M scb:569-571
                    self.cmd_sts = STS_RESEED_CNT
            else:
                if self.rc == self.interval:              # E scb:547-549
                    self.cmd_sts = STS_RESEED_CNT
                if not self.st:                           # E scb:575 -> :458-460
                    self.cmd_sts = STS_INVALID_CMD_SEQ
            if not skip:
                t = self.s_term
                if (c.clen != 0) if master else (c.add != 0):   # M scb:572, E scb:550
                    t = self._t("U", t, (None, c.add))
                gate_t = c.ref_T is not None and c.ref_T == t
                gate_b = c.ok and self.eq
                if c.glen > 0 and gate_t != gate_b:
                    self.eq_disagree += 1
                    if not self.hist_oob:
                        self.eq_disagree_unflagged += 1
                gate = gate_t if self.exact else gate_b
                if c.glen > 0:
                    t = self._t("A", t, c.glen)
                self.s_term = self._t("U", t, (None, c.add))
                self.rc = (self.rc + 1) & M32             # M scb:597, E scb:576
                self.eq = self.eq and c.ok
                self.s_ops.append(("G", c.glen, c.clen, c.add))
                words = it["words"]
                for k in range(c.glen):                   # M scb:677-680, E scb:659-662
                    self.n_words += 1
                    if not (k < len(words) and words[k][0] and gate):
                        if k < len(words) and not (gate and words[k][2]):
                            # The prediction is not a block of the request the tag refers to: no
                            # tag value says "equals the prediction".  The port rejects (the word
                            # of the canonical concretisation differs); real data equal to the
                            # prediction passes.  FIDELITY.md Section 5.7.
                            if not self.tag_oob:
                                self.tag_amb = (words[k][3], sum(1 for o in self.s_ops if o[0] == "G") - 1, k)
                            self.tag_oob = True
                        self._fatal("data", line)         # a missing word reads as 0 (SETTLED Q8)
                        return
                    if bool(words[k][1]) != self.compl:
                        self._fatal("fips", line)
                        return
        elif a == UPD:
            self.model.append((line, "Update"))
            if not self.st:                               # M scb:468-470, E scb:458-460
                self.cmd_sts = STS_INVALID_CMD_SEQ
            self.eq = self.eq and c.ok
            self.s_term = self._t("U", self.s_term, (None, c.add))
            self.s_ops.append(("U", c.add))
        elif a == UNI:
            self.model.append((line, "Uninstantiate"))
            self.st, self.rc, self.compl, self.eq = False, 0, False, False   # M scb:544-548
            self.s_term = self.Z
            self.s_ops.append(("X",))
        else:
            self.cmd_sts = STS_INVALID_ACMD               # M scb:700-703, E scb:700-703

    # --------------------------------------------------------------------------------------------
    def run(self, rows):
        n = len(rows)
        for i, row in enumerate(rows):
            last = i == n - 1
            self.at_eot = last
            self.item_valid = False
            er, ea, ef, arb = row[9], row[10], row[11], row[12]
            if self.err and not (self.defer and self.pd is not None):
                self._pin_frozen(i, row)           # uvm_fatal: the run is over (SETTLED.md Section 7)
            elif not self.defer:
                # Order of the real bench under Verilator 5.050 (FIDELITY.md Section 2.3).
                n_cplt_prev = self.n_cplt
                self._pin(i, row)
                closed = self._mon_gen(i, row)
                if closed:
                    self._mon_decode(i, row, n_cplt_prev)          # words queued on earlier lines
                if closed == "rise" and self.s_wait is None:
                    self._drain(i)
                if (not self.err and closed == "rise" and row[3] and self.gen is not None
                        and self.gen["start"] == i):
                    # order_dep: the acknowledgement wait of the queued Generate just started
                    # returns on the clocking event of this same edge, which is delivered after
                    # the scoreboard has processed the first item (FIDELITY.md Section 2.5 item 5)
                    g, self.gen = self.gen, None
                    self._write_item(i, g["cmd"], row[4], [])
                    self._mon_decode(i, row, n_cplt_prev)
                    closed = "ack"
                if not self.err and er and ea:
                    nxt = rows[i + 1][12] if not last else arb     # SETTLED.md Section 5
                    self._seed(i, ef, self.seed_owner, nxt)
                if not self.err and closed == "ack" and self.s_wait is None:
                    self._drain(i)
                if not self.err:
                    self._mon_decode(i, row, self.n_cplt)          # the command word of this line
                    self._drain(i)
            else:
                self._step_deferred(i, row, last)
            self.gv_prev = row[5]
            if self.want_steps:
                self.steps.append(self.outputs())
        return self

    def _step_deferred(self, i, row, last):
        """The same events in the order of the SV ports: the seed of line i-1 is attributed with
        the arbiter index of line i (phase A), then line i is processed (phase B)."""
        er, ea, ef, arb = row[9], row[10], row[11], row[12]
        if self.pd is not None:
            fips, owner = self.pd
            self.pd = None
            if (arb & 3) == 3:
                # the fatal report precedes everything of line i-1: restore the counters
                self.err, self.err_line = "arb", i - 1
                (n_items, self.n_status, self.n_words, self.gen, self.s_wait, self.cmd_sts, self.st,
                 self.compl, self.eq) = self.snap                   # the flags are not retracted
                del self.items[n_items:]
            elif not self.err:
                self._seed(i - 1, fips, owner, arb)
                self._drain(i - 1, limit=len(self.items))
        if self.err:
            self._pin_frozen(i, row)
            return
        n_cplt_prev = self.n_cplt
        self._pin(i, row)
        if er and ea:
            if last:
                self._seed(i, ef, self.seed_owner, arb)
            else:
                self.pd = (ef, self.seed_owner)
                self.snap = (len(self.items), self.n_status, self.n_words, self.gen, self.s_wait,
                             self.cmd_sts, self.st, self.compl, self.eq)
        if not self.err:
            self._monitor(i, row, n_cplt_prev)
            self._drain(i)

    def outputs(self):
        cfg_oob = (self.cfg.get("enable", 1) != 1) or self.bound_oob or self.hist_oob or self.tag_oob
        seq_pending = bool(self.cmds) and not self.cur_acked
        pending = self.at_eot and not self.err and (
            self.s_wait is not None or self.gen is not None or self.n_items != self.n_status
            or self.p_open is not None or seq_pending)
        return dict(chk_err=int(bool(self.err)), item_valid=int(self.item_valid), n_items=self.n_items,
                    n_compared=self.n_status + self.n_words, n_words=self.n_words, n_status=self.n_status,
                    n_ignored=self.n_items - self.n_status, chk_blocked=int(self.s_wait is not None),
                    gen_open=int(self.gen is not None), cfg_oob=int(cfg_oob),
                    scn_oob=sum(int(b) << k for k, b in enumerate(self.scn)),
                    bound_oob=int(self.bound_oob), hist_oob=int(self.hist_oob), tag_oob=int(self.tag_oob),
                    order_dep=int(self.order_dep), pending_eot=int(pending), seq_pending=int(seq_pending),
                    err_kind=ERR_CODE[self.err], err_line=(self.err_line if self.err else 0) or 0,
                    exp_sts=self.cmd_sts, sb_inst=int(self.st), sb_compl=int(self.compl),
                    hist_eq=int(self.eq))


def check(tr, version=None, *, exact=False, xtag=None, nc=None, gl=7, ns=None, defer=False, steps=False):
    """Run the port on a trace.  Returns (rejected, items, log).

    exact   verdict from the term mode instead of the bit mode (FIDELITY.md Section 5)
    xtag    per-line block index (or -1) replacing the 3-bit gb_tag column: for requests longer
            than the tag range (replay_diff.py); then pass gl=None
    nc, gl, ns  bounds of the SV ports (commands, glen, queued seeds); None = unbounded
    """
    rows = rows_of(tr)
    ck = Checker(tr.cfg, version, exact=exact, xtag=xtag, nc=nc, gl=gl, ns=ns, defer=defer, steps=steps)
    ck.run(rows)
    o = ck.outputs()
    items = [{k: it[k] for k in ("line", "acmd", "clen", "flags", "glen", "status", "n_words", "fips")}
             for it in ck.items]
    log = dict(o, version=ck.version, n_status_compared=ck.n_status, n_words_compared=ck.n_words,
               first_err_line=ck.err_line if ck.err else None, err=ck.err or None,
               err_orig_line=ORIG[ck.version][ck.err] if ck.err else None,
               model=list(ck.model), scn_oob_bits=[int(b) for b in ck.scn],
               eq_disagree=ck.eq_disagree, eq_disagree_unflagged=ck.eq_disagree_unflagged,
               n_lines=len(rows), steps=ck.steps,
               pending_items=len(ck.fifo), n_seeds_queued=len(ck.es_q), tag_amb=ck.tag_amb,
               s_ops=list(ck.s_ops))
    return bool(ck.err), items, log


if __name__ == "__main__":
    import argparse
    import json
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("trace")
    ap.add_argument("--version", choices=["master", "eg"])
    ap.add_argument("--exact", action="store_true")
    a = ap.parse_args()
    rej, items, log = check(CT.read(a.trace), a.version, exact=a.exact)
    log.pop("steps")
    print(json.dumps(dict(verdict="REJECT" if rej else "ACCEPT", items=items, **log), indent=1))
