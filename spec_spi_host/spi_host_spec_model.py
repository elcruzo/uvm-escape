#!/usr/bin/env python3
"""Cycle-accurate Python model of spec_spi_host/spi_host_spec_oracle.sv.

Sources: artifacts/opentitan_spi_host/{master,earlgrey_1.0.0}/{README.md, doc/*.md,
data/spi_host.hjson} and harness/spi_host/INTERFACE.md. Requirements: requirements.md
(req_viol bit i <=> REQ-(i+1)); silent defaults: silent_defaults.md (silent_id bit i <=> S-(i+1));
out-of-contract conditions: INTERFACE.md section 6 (oob_id bit i <=> O(i+1)).

The model is the executable definition of the oracle. `Oracle.step(line)` consumes one trace line
and returns the per-line outputs; `judge_trace` runs a whole trace. `build_trace` is a waveform
builder for the default reading and for the admissible deviations from it; it is used by the
documentation self-test (run this file) and by test_oracle_equiv.py. It is not part of the oracle.

Standard library only.
"""
from __future__ import annotations

import copy
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import spi_host_trace as T  # noqa: E402

N_REQ, N_SIL, N_OOB = 19, 14, 6
PARAM_DEFAULT = dict(DOC_VERSION=0, STRICT=0, STRETCH=1, SD_SKEW=1, RX_AMB=1, EOT_CHECK=0,
                     SD32_CHECK=1, RX_CHECK=1, CMD_LAT_DEF=0)
LEAD, HI, LO, TRAIL = 0, 1, 2, 3
CSAT = 15           # saturation of the 4-bit line counters
QSAT = 16           # saturation of the end-of-test quiet counter
# STRICT: silent id -> requirement ids charged (requirements.md section 9.3)
STRICT_MAP = {1: (4,), 2: (7,), 3: (5,), 4: (6,), 5: (2,), 6: (9, 10), 7: (11,), 8: (1,), 9: (1,),
              10: (18,), 11: (18,), 12: (17,), 13: (13,)}


def R(*ids):
    m = 0
    for i in ids:
        m |= 1 << (i - 1)
    return m


def ids_of(mask, prefix):
    return [f"{prefix}{i + 1:02d}" for i in range(32) if (mask >> i) & 1]


def txbit(word, k):
    """Bit k (k = 0 first) of the serial stream of a TXDATA / RXDATA word, ByteOrder = 1:
    byte k // 8 (bits 7:0 first), most significant bit of each byte first (REQ-09)."""
    return (word >> pos(k)) & 1


def pos(k):
    return ((k >> 3) << 3) | (7 - (k & 7))


def version_id(v):
    if v in (0, 1):
        return v
    return 0 if T.VERSIONS[v] == "master" else 1


def events_of(L):
    """(tx_wr, cmd_wr, rx_rd, eot, number of events, {type: event}). `L.event` is None, one event
    tuple, or a list of event tuples of distinct types (several events on one line: contract
    violation O4, representable on the module ports but not in the canonical trace format)."""
    ev = L.event
    evs = ev if isinstance(ev, list) else ([ev] if ev else [])
    evd = {e[0]: e for e in evs}
    return (int("T" in evd), int("C" in evd), int("R" in evd), int("E" in evd), len(evd), evd)


class Oracle:
    def __init__(self, cfg, **params):
        p = dict(PARAM_DEFAULT)
        p.update(params)
        self.P = p
        self.cfg = {k: int(cfg.get(k, 0)) for k in T.CFG_KEYS}
        # environment / contract bookkeeping (runs until eot)
        self.first, self.done = 1, 0
        self.p_csb, self.p_sck, self.p_sdi, self.p_act = 1, 0, 0, 0
        self.n_tx = self.n_cmd = 0
        self.be = 0
        self.w = [0, 0]
        self.len = [0, 0]
        self.bid = [0, 0]
        self.q, self.fr, self.r8 = QSAT, 0, 0
        self.n_rise = self.n_rd = 0          # raw counts, saturating at 3
        self.oob_id = 0
        # verdict state (frozen by a violation or by cfg_oob)
        self.n_fall = 0
        self.viol_prev = 0
        self.ph, self.c, self.k = LEAD, 0, 0
        self.ic = 0
        self.lc = [0, 0]
        self.chg, self.sc = 0, 0
        self.fbad = 0                # deviations from the default reading on the previous line
        self.seen = [0, 0]
        self.b2b = 0
        self.A = [0, 0]
        self.B = [0, 0]
        self.rxd = [0, 0]
        self.spec_viol, self.req_viol, self.silent_id = 0, 0, 0

    # -------------------------------------------------------------------------------------
    def derived(self):
        g = self.cfg
        half = (g["clkdiv"] & 1) + 1
        mk = lambda v: ((v & 3) + 1) * half
        return half, mk(g["csnlead"]), mk(g["csntrail"]), mk(g["csnidle"])

    def clone(self):
        o = copy.copy(self)
        for name in ("w", "len", "bid", "lc", "seen", "A", "B", "rxd"):
            setattr(o, name, list(getattr(self, name)))
        return o

    def halted(self):
        return bool(self.spec_viol or self.oob_id or self.done)

    def expect(self, L):
        """Default-reading prediction for the current line from the history and this line's
        events: (exp_valid[2:0] = {sd0, sck, csb}, exp_csb, exp_sck, exp_sd0)."""
        if self.halted():
            return (0, 0, 0, 0)
        g, P = self.cfg, self.P
        cpol, cpha = g["cpol"], g["cpha"]
        half, leadmin, trailmin, idlemin = self.derived()
        cmd_wr = events_of(L)[1]
        if self.p_csb:
            ncmd = min(2, self.n_cmd + cmd_wr)
            pend = self.n_fall < ncmd
            j = self.n_fall & 1
            lce = 0 if (cmd_wr and self.n_fall == self.n_cmd) else self.lc[j]
            due = pend and lce >= P["CMD_LAT_DEF"] and (self.n_rise == 0 or self.ic >= idlemin)
            if due:
                if cpha == 0:
                    return (7, 0, cpol, txbit(self.w[j], 0))
                return (3, 0, cpol, 0)
            return (3, 1, cpol, 0)
        j = (self.n_fall - 1) & 1
        word, klast = self.w[j], (self.len[j] << 3) | 7
        ph, c, k = self.ph, self.c, self.k
        if ph == LEAD:
            e = c >= leadmin
            if cpha == 0:
                return (7, 0, cpol ^ e, txbit(word, 0))
            return ((7 if e else 3), 0, cpol ^ e, txbit(word, 0) if e else 0)
        if ph == HI:
            e = c >= half
            kk = min(k + 1, klast) if (e and cpha == 0) else k
            return (7, 0, cpol ^ (0 if e else 1), txbit(word, kk))
        if ph == LO:
            e = c >= half
            kk = k if (cpha == 0 or e) else k - 1
            return (7, 0, cpol ^ e, txbit(word, kk))
        rise = c >= trailmin
        return ((3 if rise else 7), int(rise), cpol, 0 if rise else txbit(word, klast))

    # -------------------------------------------------------------------------------------
    def step(self, L):
        P, g = self.P, self.cfg
        cpol, cpha, fullcyc = g["cpol"], g["cpha"], g["fullcyc"]
        half, leadmin, trailmin, idlemin = self.derived()
        LAT = P["CMD_LAT_DEF"]
        exp = self.expect(L)
        tx_wr, cmd_wr, rx_rd, eot, nev, evd = events_of(L)
        sck, csb = L.sck, L.csb
        sd0, sd_en, sdi = L.sd_o & 1, L.sd_en & 0xF, (L.sd_i >> 1) & 1
        act, stall = L.st_active, (L.st_txstall | L.st_rxstall)

        if self.done:
            if nev:
                self.oob_id |= 1 << 3
            return self._out(exp)

        psck = sck if self.first else self.p_sck
        # ---------------- out-of-contract conditions (INTERFACE.md section 6) ----------------
        o = 0
        if g["csnlead"] > 3 or g["csntrail"] > 3 or g["csnidle"] > 3 or g["clkdiv"] > 1:
            o |= 1 << 0
        if cmd_wr:
            _, clen, cdir, cspeed, ccsaat = evd["C"]
            if cspeed != 0 or ccsaat != 0 or cdir not in (2, 3) or clen not in (0, 1, 3):
                o |= 1 << 1
            be_ok = clen <= 3 and self.be == ((1 << (clen + 1)) - 1)
            if self.n_cmd >= 2 or self.n_tx != self.n_cmd + 1 or not be_ok:
                o |= 1 << 2
        if tx_wr and (self.n_tx > self.n_cmd or self.n_tx >= 2):
            o |= 1 << 2
        if eot and self.n_tx > self.n_cmd:
            o |= 1 << 2
        if nev > 1 or (self.first and nev) or (eot and (csb == 0 or act or self.q < QSAT)):
            o |= 1 << 3
        if rx_rd and (not self.fr or self.r8 < 8):
            o |= 1 << 4
        launch = (psck != cpol and sck == cpol) if cpha == 0 else (psck == cpol and sck != cpol)
        if (not self.first) and sdi != self.p_sdi and not (csb or self.p_csb or launch):
            o |= 1 << 5

        run = not (self.spec_viol or self.oob_id or o)
        if run:
            self._verdict(L, psck, tx_wr, cmd_wr, rx_rd, eot, evd)

        # ---------------- bookkeeping ----------------
        self.oob_id |= o
        if tx_wr and self.n_tx < 2:
            self.w[self.n_tx] = evd["T"][1] & 0xFFFFFFFF
            self.be = evd["T"][2] & 0xF
            self.n_tx += 1
        if cmd_wr and self.n_cmd < 2:
            self.len[self.n_cmd] = evd["C"][1] & 3
            self.bid[self.n_cmd] = int((evd["C"][2] & 3) == 3)
            self.n_cmd += 1
        activity = (csb == 0) or act or nev > 0
        self.q = 1 if activity else min(QSAT, self.q + 1)
        if self.fr:
            self.r8 = min(8, self.r8 + 1)
        elif self.p_csb == 0 and csb == 1:
            self.fr, self.r8 = 1, 1
        if self.p_csb == 0 and csb == 1:
            self.n_rise = min(3, self.n_rise + 1)
        if rx_rd:
            self.n_rd = min(3, self.n_rd + 1)
        self.p_csb, self.p_sck, self.p_sdi, self.p_act = csb, sck, sdi, act
        self.first = 0
        if eot:
            self.done = 1
        return self._out(exp)

    def _out(self, exp):
        nbid = sum(self.bid[i] for i in range(self.n_cmd))
        open_id = (int(self.n_rise < self.n_cmd or self.p_csb == 0) | (int(self.n_rd < nbid) << 1)
                   | (self.p_act << 2))
        return dict(viol_prev=self.viol_prev, verdict_valid=int(self.done and not self.oob_id),
                    open_id=open_id,
                    exp_valid=exp[0], exp_csb=exp[1], exp_sck=exp[2], exp_sd0=exp[3],
                    spec_viol=self.spec_viol, req_viol=self.req_viol,
                    silent_viol=int(self.silent_id != 0), silent_id=self.silent_id,
                    cfg_oob=int(self.oob_id != 0), oob_id=self.oob_id)

    # -------------------------------------------------------------------------------------
    def _verdict(self, L, psck, tx_wr, cmd_wr, rx_rd, eot, evd):
        P, g = self.P, self.cfg
        cpol, cpha, fullcyc = g["cpol"], g["cpha"], g["fullcyc"]
        half, leadmin, trailmin, idlemin = self.derived()
        LAT, STRICT = P["CMD_LAT_DEF"], P["STRICT"]
        skew = P["SD_SKEW"] and not STRICT
        sd32 = P["SD32_CHECK"]
        stretch_ok = P["STRETCH"] and not STRICT
        sck, csb = L.sck, L.csb
        sd0, sd_en, sdi = L.sd_o & 1, L.sd_en & 0xF, (L.sd_i >> 1) & 1
        act, stall = L.st_active, (L.st_txstall | L.st_rxstall)
        req = sil = 0
        ncmd = self.n_cmd + cmd_wr
        # next-state defaults
        n_fall, ph, c, k = self.n_fall, self.ph, self.c, self.k
        c_inc = min(CSAT, c + 1)
        ic = min(CSAT, self.ic + 1)
        lc = [min(CSAT, x + 1) for x in self.lc]
        if cmd_wr:
            lc[self.n_cmd] = 1
        chg, sc = self.chg, min(CSAT, self.sc + 1)
        chk = dict(sd=None, en=None, samp=False)
        A, B, rxd = list(self.A), list(self.B), list(self.rxd)

        def sd_check(expbit, forced):
            """Compare sd_o[0] with the default reading; `forced`: forced without SD_SKEW."""
            chk["sd"] = (expbit, forced)

        def en_check(forced, forced_skew=False):
            """Compare sd_en with 0001; forced without / with SD_SKEW."""
            chk["en"] = (forced, forced_skew)

        def setbit(word, kk, v):
            return (word & ~(1 << pos(kk))) | (v << pos(kk))

        if self.p_csb:
            j = self.n_fall & 1
            pend = self.n_fall < ncmd
            lce = 0 if (cmd_wr and self.n_fall == self.n_cmd) else self.lc[j]
            idle_ge = self.n_rise == 0 or self.ic >= idlemin
            if csb:
                # ---- bus idle
                if self.n_fall == 0:
                    if cpol == 0:
                        if sck != 0:
                            req |= R(1)
                    else:
                        if psck == 1 and sck == 0:
                            req |= R(1)
                        if sck == 0:
                            sil |= R(8)
                        if (not self.first) and psck != sck:
                            chg, sc = 1, 1
                elif sck != cpol:
                    req |= R(1)
                if pend and lce >= LAT and idle_ge:
                    if lce == LAT:
                        sil |= R(1)
                    if self.n_rise > 0 and self.ic == idlemin:
                        sil |= R(2)
                if (sd_en >> 1) != 0:
                    sil |= R(7)
            else:
                # ---- falling edge of csb
                if not pend:
                    req |= R(4)
                else:
                    if self.n_rise > 0 and self.ic < idlemin:
                        req |= R(7)
                    if sck != cpol:
                        req |= R(1)
                    elif psck != cpol:
                        sil |= R(9)
                    if lce < LAT:
                        sil |= R(1)
                    if self.chg and self.sc < idlemin:
                        sil |= R(9)
                    if self.n_fall == 1 and not (self.seen[0] or act):
                        req |= R(18)
                    if cpha == 0:
                        sd_check(txbit(self.w[j], 0), True)
                        en_check(True)
                    else:
                        en_check(False)
                n_fall = self.n_fall + 1
                ph, c, k = LEAD, 1, 0
        else:
            j = (self.n_fall - 1) & 1
            word, klast = self.w[j], (self.len[j] << 3) | 7
            c0 = self.c
            if self.ph == LEAD:
                if csb:
                    req |= R(3)
                elif sck == cpol:
                    if c0 == leadmin:
                        sil |= R(3)
                    if cpha == 0:
                        sd_check(txbit(word, 0), True)
                        en_check(True)
                    else:
                        en_check(False)
                    c = c_inc
                else:
                    if c0 < leadmin:
                        req |= R(5)
                    chk["samp"] = cpha == 0
                    sd_check(txbit(word, 0), True)
                    en_check(True, cpha == 0)
                    if cpha == 0:
                        A[j] = setbit(A[j], 0, sdi)
                        B[j] = setbit(B[j], 0, sdi)
                        if klast == 0:
                            rxd[j] = 1
                    ph, c, k = HI, 1, 0
            elif self.ph == HI:
                last = self.k == klast
                if csb:
                    req |= R(3)
                elif sck != cpol:
                    if c0 == half:
                        if stretch_ok:
                            sil |= R(5)
                        else:
                            req |= R(2)
                    if cpha == 0:
                        sd_check(txbit(word, self.k), False)
                        en_check(not last, not last)
                    else:
                        sd_check(txbit(word, self.k), True)
                        en_check(True, self.k > 0)
                    c = c_inc
                else:
                    if c0 < half:
                        req |= R(2)
                    if cpha == 0:
                        sd_check(txbit(word, self.k if last else self.k + 1), not last)
                        en_check(not last, not last)
                        if fullcyc:
                            B[j] = setbit(B[j], self.k, sdi)
                    else:
                        chk["samp"] = True
                        sd_check(txbit(word, self.k), True)
                        en_check(True, True)
                        A[j] = setbit(A[j], self.k, sdi)
                        B[j] = setbit(B[j], self.k, sdi)
                        if last:
                            rxd[j] = 1
                    ph, c, k = (TRAIL, 1, self.k) if last else (LO, 1, self.k + 1)
            elif self.ph == LO:
                if csb:
                    req |= R(3)
                elif sck == cpol:
                    if c0 == half:
                        if stretch_ok:
                            sil |= R(5)
                        else:
                            req |= R(2)
                    if cpha == 0:
                        sd_check(txbit(word, self.k), True)
                    else:
                        sd_check(txbit(word, self.k - 1), False)
                    en_check(True, True)
                    c = c_inc
                else:
                    if c0 < half:
                        req |= R(2)
                    chk["samp"] = cpha == 0
                    sd_check(txbit(word, self.k), True)
                    en_check(True, True)
                    if cpha == 0:
                        A[j] = setbit(A[j], self.k, sdi)
                        B[j] = setbit(B[j], self.k, sdi)
                        if self.k == klast:
                            rxd[j] = 1
                    elif fullcyc:
                        B[j] = setbit(B[j], self.k - 1, sdi)
                    ph, c = HI, 1
            else:  # TRAIL
                if cpha == 1 and fullcyc and c0 == half:
                    B[j] = setbit(B[j], klast, sdi)
                if sck != cpol:
                    req |= R(3)
                elif csb:
                    if c0 < trailmin:
                        req |= R(6)
                    if (sd_en >> 1) != 0:
                        sil |= R(7)
                    ic = 1
                else:
                    if c0 == trailmin:
                        sil |= R(4)
                    sd_check(txbit(word, klast), False)
                    en_check(False)
                    c = c_inc
        # ---- data line and output enables. SD_SKEW = 1: sd_o[0] is forced on the line of each
        # sampling edge and on the line before it (deferred: self.fbad); the enables are forced
        # from the first sampling edge to the last and on the line before the first (deferred).
        fbad, prev = 0, 0
        if chk["sd"] is not None:
            expbit, f_ns = chk["sd"]
            if sd0 != expbit:
                fbad |= 1
                if (chk["samp"] if skew else f_ns):
                    req |= R(9, 10)
                else:
                    sil |= R(6)
        if chk["en"] is not None:
            f_ns, f_sk = chk["en"]
            forced = f_sk if skew else f_ns
            if (sd_en & 3) != 1:
                fbad |= 2
                if forced:
                    req |= R(11)
                else:
                    sil |= R(7)
            if (sd_en >> 2) != 0:
                fbad |= 4
                if forced and sd32:
                    req |= R(12)
                else:
                    sil |= R(7)
        if skew and chk["samp"]:
            if self.fbad & 1:
                req |= R(9, 10)
                prev = 1
            if self.fbad & 2:
                req |= R(11)
                prev = 1
            if (self.fbad & 4) and sd32:
                req |= R(12)
                prev = 1
        # ---- status
        if csb == 0 and not act:
            sil |= R(10)
        if ncmd == 0:
            if act or stall:
                req |= R(17)
        elif stall:
            sil |= R(12)
        if P["DOC_VERSION"] == 0 and self.b2b and self.n_fall < 2 and self.p_act and not act:
            sil |= R(11)
        seen = list(self.seen)
        if act:
            for i in range(ncmd):
                seen[i] = 1
        b2b = self.b2b
        if cmd_wr and self.n_cmd == 1 and self.n_rise == 0 and not (self.p_csb == 0 and csb == 1):
            b2b = 1
        # ---- RXDATA read
        if rx_rd:
            rdata = evd["R"][1] & 0xFFFFFFFF
            if self.n_rd == 0:
                jr = 0 if (self.n_cmd >= 1 and self.bid[0]) else \
                    (1 if (self.n_cmd == 2 and self.bid[1]) else None)
            elif self.n_rd == 1:
                jr = 1 if (self.n_cmd == 2 and self.bid[0] and self.bid[1]) else None
            else:
                jr = None
            if jr is None or not self.rxd[jr]:
                req |= R(15)
            elif P["RX_CHECK"]:
                nb = 8 * (self.len[jr] + 1)
                mask = (1 << nb) - 1 if nb < 32 else 0xFFFFFFFF
                da, db = (rdata ^ self.A[jr]) & mask, (rdata ^ self.B[jr]) & mask
                if rdata & ~mask & 0xFFFFFFFF:
                    req |= R(14)
                if da & db:
                    req |= R(13)
                elif da:
                    if P["RX_AMB"]:
                        sil |= R(13)
                    else:
                        req |= R(13)
        # ---- end of test
        if eot:
            e_req = 0
            if self.n_rise < ncmd:
                e_req |= R(8)
            nbid = sum(self.bid[i] for i in range(self.n_cmd))
            if self.n_rd < nbid:
                e_req |= R(16)
            if ncmd > 0 and self.n_rise >= ncmd and not seen[ncmd - 1]:
                e_req |= R(18)
            if P["EOT_CHECK"] or STRICT:
                req |= e_req
            elif e_req:
                sil |= R(14)
        # ---- layers
        if STRICT:
            for sid, rids in STRICT_MAP.items():
                if sil & R(sid):
                    req |= R(*rids)
            sil = 0
        if req:
            self.spec_viol = 1
            self.req_viol |= req
            self.viol_prev = prev
            return
        self.silent_id |= sil
        self.n_fall = n_fall
        self.ph, self.c, self.k, self.ic, self.lc = ph, c, k, ic, lc
        self.chg, self.sc, self.seen, self.b2b, self.fbad = chg, sc, seen, b2b, fbad
        self.A, self.B, self.rxd = A, B, rxd


# ---------------------------------------------------------------------------------------------
def run(trace, version=None, **params):
    """Per-line outputs of the oracle for a trace (list of dicts)."""
    p = dict(params)
    if "DOC_VERSION" not in p:
        p["DOC_VERSION"] = version_id(version if version is not None else trace.version)
    o = Oracle(trace.cfg, **p)
    return [o.step(l) for l in trace.lines]


class Verdict(tuple):
    """(violated REQ ids, silent ids, first line of each id); further fields as attributes."""
    def __new__(cls, req, sil, first, **kw):
        self = super().__new__(cls, (req, sil, first))
        self.__dict__.update(kw)
        return self


def judge_trace(trace, version=None, **params):
    """Returns (violated REQ ids, silent ids, {id: first line}).

    The returned object also carries: has_verdict (verdict_valid: an eot line was judged and
    cfg_oob = 0), eot_line, cfg_oob, oob_ids, spec_viol, silent_viol, viol_line (the line the
    first violation concerns: the line on which spec_viol rose, raised_line, minus viol_prev),
    open_ids (obligations open after the last judged line: 'command' = a command not completed
    or csb = 0, 'rx_word' = a received word not read, 'active' = st_active = 1). The verdict of a
    trace is the value of the outputs on the eot line (INTERFACE.md section 3). A trace without
    an admissible eot has NO VERDICT (has_verdict False): the oracle cannot judge whether the
    open obligations would have been met; the ids returned are those accumulated so far."""
    outs = run(trace, version, **params)
    first, eot_line = {}, None
    pr = ps = po = 0
    for i, (o, l) in enumerate(zip(outs, trace.lines)):
        for mask, prev, pfx in ((o["req_viol"], pr, "REQ-"), (o["silent_id"], ps, "S-"),
                                (o["oob_id"], po, "O")):
            for name in ids_of(mask & ~prev, pfx):
                first[name.replace("O0", "O")] = i
        pr, ps, po = o["req_viol"], o["silent_id"], o["oob_id"]
        if eot_line is None and events_of(l)[3]:
            eot_line = i
            break
    last = outs[eot_line] if eot_line is not None else (outs[-1] if outs else None)
    req = ids_of(last["req_viol"], "REQ-") if last else []
    sil = ids_of(last["silent_id"], "S-") if last else []
    oob = [x.replace("O0", "O") for x in ids_of(last["oob_id"], "O")] if last else []
    raised = min([first[r] for r in req], default=None)
    viol_line = None if raised is None else raised - last["viol_prev"]
    if viol_line is not None:
        for r in req:
            first[r] = viol_line
    open_ids = [n for b, n in enumerate(("command", "rx_word", "active"))
                if last and (last["open_id"] >> b) & 1]
    return Verdict(req, sil, first, has_verdict=bool(last and last["verdict_valid"]),
                   eot_line=eot_line, cfg_oob=bool(oob), oob_ids=oob, spec_viol=bool(req),
                   silent_viol=bool(sil), viol_line=viol_line, raised_line=raised,
                   open_ids=open_ids)


def det_mask(trace, version=None, **params):
    """For each line: the set of pin bits whose single inversion on that line (all other values
    unchanged) yields a first violation attributed to that line (spec_viol on that line, or on
    the next line with viol_prev = 1), given the unmodified history. Pin names:
    'csb', 'sck', 'sd_o0', 'sd_en0'..'sd_en3'."""
    p = dict(params)
    if "DOC_VERSION" not in p:
        p["DOC_VERSION"] = version_id(version if version is not None else trace.version)
    o = Oracle(trace.cfg, **p)
    res = []
    for i, l in enumerate(trace.lines):
        d = set()
        if not o.halted():
            for name in PINS:
                o2 = o.clone()
                if o2.step(flip(l, name))["spec_viol"]:
                    if not o2.viol_prev:
                        d.add(name)
                elif i + 1 < len(trace.lines):
                    r = o2.step(trace.lines[i + 1])
                    if r["spec_viol"] and r["viol_prev"]:
                        d.add(name)          # deferred check: attributed to this line
        res.append(d)
        o.step(l)
    return res


PINS = ("csb", "sck", "sd_o0", "sd_en0", "sd_en1", "sd_en2", "sd_en3")


def flip(l, name):
    m = l.copy()
    if name == "csb":
        m.csb ^= 1
    elif name == "sck":
        m.sck ^= 1
    elif name == "sd_o0":
        m.sd_o ^= 1
    else:
        m.sd_en ^= 1 << int(name[-1])
    return m


# ---------------------------------------------------------------------------------------------
# Waveform builder (not part of the oracle)
# ---------------------------------------------------------------------------------------------
def build_trace(cfg, cmds, version="master", lat_def=0, rng=None, **kn):
    """Build a trace for `cmds` = [dict(len=, dir=, data=), ...] under configuration `cfg`.

    Without knobs the result is the default reading (silent_defaults.md section 1.2). Knobs, each
    an admissible deviation unless stated:
      pre           lines before the first TXDATA write (default 2)
      gap           [g0, g1] lines from each TXDATA write to its COMMAND write (default 1)
      cmd2          ('during', d): second TXDATA write d lines after the first COMMAND write;
                    ('after', d): d lines after the first rise of csb (default ('after', 4))
      lat           [x0, x1] lines added to the default latency from the COMMAND write to the
                    fall of csb (negative: earlier, not before the COMMAND write)
      lead, trail   [x0, x1] extra lines of lead / trail time
      idle          lines added to the minimum idle time before the second fall (negative:
                    inadmissible)
      stretch       [{phase: extra}, {..}] extra lines per SCK phase (phase 0 = first active phase)
      skew          [s0, s1] data launch skew in lines (-1, 0, +1), applied where admissible
      junk          1: random sd_o[0] where the default reading leaves it undefined, random
                    sd_o[3:1], sd_i[0], sd_i[3:2]
      en            0: sd_en = 0001 while csb = 0, 0000 otherwise; 1: forced range only, random
                    elsewhere; 2: sd_en[0] = 1 on every line
      skew_tol      value of the oracle parameter SD_SKEW assumed by en = 1 (default 1)
      sdmin         1: sd_o[0] random, 2: inverted, on every line of a transaction other than the
                    line of each sampling edge and the line before it (admissible with SD_SKEW)
      sck_pre       None or line at which sck first shows CPOL = 1 (earlier lines 0)
      active        'auto' (default): st_active = !csb, and held between the two transactions
                    when the second COMMAND write precedes the first rise of csb; 'csb':
                    st_active = !csb; 'cmd': from each COMMAND write to the rise of csb; 'hold':
                    from the first COMMAND write to the last rise of csb
      rx_pick       'A' (default) | 'B' | 'rand': sampling instant per bit for FULLCYC = 1
      rx_gap        lines from the rise of csb (and at least 8 after the first rise) to the read
      rx_bits       [list, list] device bit stream per command (default random)
      eot_gap       lines from the last activity to eot (default 16)
      no_rx         1: omit the reads (inadmissible at eot)
    Returns (trace, info) with info = dict(F=[..], R=[..], Ledge=[[..]], Tedge=[[..]], rx=[..])."""
    rng = rng or random.Random(0)
    g = dict(T.CFG_DEFAULT)
    g.update(cfg)
    g["version"] = version
    cpol, cpha, fullcyc = g["cpol"], g["cpha"], g["fullcyc"]
    half = g["clkdiv"] + 1
    leadmin, trailmin, idlemin = ((g[x] + 1) * half for x in ("csnlead", "csntrail", "csnidle"))
    ncmd = len(cmds)
    two = lambda name, d: (list(kn.get(name, [d, d])) + [d, d])[:2]
    pre, gap = kn.get("pre", 2), two("gap", 1)
    cmd2 = kn.get("cmd2", ("after", 4))
    latx, leadx, trailx = two("lat", 0), two("lead", 0), two("trail", 0)
    idlex, skew = kn.get("idle", 0), two("skew", 0)
    stretch = (list(kn.get("stretch", [])) + [{}, {}])[:2]
    junk, en_mode = kn.get("junk", 0), kn.get("en", 0)
    sck_pre, active = kn.get("sck_pre"), kn.get("active", "auto")
    rx_pick, rx_gap, eot_gap = kn.get("rx_pick", "A"), kn.get("rx_gap", 2), kn.get("eot_gap", 16)
    rj = (lambda n: rng.getrandbits(n)) if junk else (lambda n: 0)

    lines = []

    def idle_line():
        t = len(lines)
        s = cpol if (sck_pre is None or t >= sck_pre or cpol == 0) else 0
        en = 0 if en_mode == 0 else (1 if en_mode == 2 else rng.getrandbits(1))
        return T.Line(sck=s, csb=1, sd_o=rj(4), sd_en=en,
                      sd_i=rng.getrandbits(4) if junk else 0xF)

    def extend(n):
        while len(lines) < n:
            lines.append(idle_line())

    def put(t, ev):
        extend(t + 1)
        while lines[t].event is not None:
            t += 1
            extend(t + 1)
        lines[t].event = ev
        return t

    info = dict(F=[], R=[], Ledge=[], Tedge=[], rx=[], a=[], tx=[])
    t_tx = pre
    for j, cm in enumerate(cmds):
        nbytes = cm["len"] + 1
        nb = 8 * nbytes
        if j == 1:
            t_tx = (info["a"][0] + cmd2[1]) if cmd2[0] == "during" else (info["R"][0] + cmd2[1])
        t_tx = put(max(t_tx, 1), ("T", cm["data"] & 0xFFFFFFFF, (1 << nbytes) - 1))
        a = put(t_tx + gap[j], ("C", cm["len"], cm["dir"], 0, 0))
        info["tx"].append(t_tx)
        info["a"].append(a)
        F = a + max(0, lat_def + latx[j])
        if j == 1:
            F = max(F, info["R"][0] + idlemin + idlex)
        extend(F)
        # --- pin schedule of the transaction
        seq = [cpol] * (leadmin + leadx[j])
        Le, Te = [], []
        for kk in range(nb):
            Le.append(F + len(seq))
            seq += [1 - cpol] * (half + stretch[j].get(2 * kk, 0))
            Te.append(F + len(seq))
            if kk < nb - 1:
                seq += [cpol] * (half + stretch[j].get(2 * kk + 1, 0))
        seq += [cpol] * (trailmin + trailx[j])
        Rr = F + len(seq)
        # launch lines of each bit under the default reading, then skewed
        launch = ([F] + Te[:-1]) if cpha == 0 else list(Le)
        sk = skew[j]
        for n in range(nb):
            if sk > 0:
                nominal = ((leadmin + leadx[j]) if n == 0 else half) if cpha == 0 else half
                if nominal > 1:
                    launch[n] += 1
            elif sk < 0:
                if n == 0 or half > 1:
                    if not (n == 0 and cpha == 0 and launch[n] - 1 < 0):
                        launch[n] -= 1
        rxb = (kn.get("rx_bits") or [None, None])[j] or [rng.getrandbits(1) for _ in range(nb)]
        dev_launch = ([F] + Te[:-1]) if cpha == 0 else list(Le)
        if sk < 0 and cpha == 0 and launch[0] < F and launch[0] < len(lines):
            lines[launch[0]].sd_o = (lines[launch[0]].sd_o & 0xE) | txbit(cm["data"], 0)
        tol = kn.get("skew_tol", 1)
        E0 = Le[0] if cpha == 0 else Te[0]
        first_forced = (E0 - 1) if tol else (F if cpha == 0 else Le[0])
        samp_lines = set()
        for e in (Le if cpha == 0 else Te):
            samp_lines.update((e - 1, e))
        last_forced = Le[-1] if cpha == 0 else Te[-1]
        dv = rng.getrandbits(1)
        for i, s in enumerate(seq):
            t = F + i
            nl = sum(1 for x in launch if x <= t)
            if nl == 0:
                b0 = rng.getrandbits(1) if junk else 0
            else:
                b0 = txbit(cm["data"], nl - 1)
            if kn.get("sdmin") and t not in samp_lines:
                b0 = 1 - b0 if kn["sdmin"] == 2 else rng.getrandbits(1)
            if en_mode == 1:
                en = 1 if first_forced <= t <= last_forced else rng.getrandbits(4)
            else:
                en = 1
            nd = sum(1 for x in dev_launch if x <= t)
            if t in dev_launch or t == F:
                dv = rxb[nd - 1] if nd >= 1 else rng.getrandbits(1)
            if cpha == 0 and t == Te[-1]:
                dv = rng.getrandbits(1)
            sdi = (rj(4) & 0xD) | (dv << 1) if junk else (0xD | (dv << 1))
            extend(t + 1)
            lines[t] = T.Line(sck=s, csb=0, sd_o=(rj(3) << 1) | b0, sd_en=en, sd_i=sdi,
                              event=lines[t].event)
        extend(Rr + 1)
        info["F"].append(F)
        info["R"].append(Rr)
        info["Ledge"].append(Le)
        info["Tedge"].append(Te)
        info["rxb"] = info.get("rxb", []) + [rxb]
    # --- reads
    t_last = 0
    for j, cm in enumerate(cmds):
        if cm["dir"] != 3 or kn.get("no_rx"):
            continue
        nb = 8 * (cm["len"] + 1)
        Le, Te, Rr = info["Ledge"][j], info["Tedge"][j], info["R"][j]
        word = 0
        for n in range(nb):
            e = Le[n] if cpha == 0 else Te[n]
            a_v = (lines[e].sd_i >> 1) & 1
            if cpha == 0:
                xb = Te[n]
            else:
                xb = Le[n + 1] if n + 1 < nb else Te[n] + half
            b_v = (lines[xb].sd_i >> 1) & 1
            pick = a_v
            if fullcyc and (rx_pick == "B" or (rx_pick == "rand" and rng.getrandbits(1))):
                pick = b_v
            word |= pick << pos(n)
        t_rd = max(Rr + rx_gap, info["R"][0] + 8, t_last + 1)
        t_last = put(t_rd, ("R", word))
        info["rx"].append((t_last, word))
    # --- status
    n = len(lines)
    for t in range(n):
        l = lines[t]
        if active == "auto":
            l.st_active = int(l.csb == 0 or (ncmd == 2 and info["a"][1] < info["R"][0]
                                             and info["R"][0] <= t < info["F"][1]))
        elif active == "csb":
            l.st_active = 1 - l.csb
        elif active == "cmd":
            l.st_active = int(any(info["a"][j] <= t < info["R"][j] for j in range(ncmd)))
        else:
            l.st_active = int(info["a"][0] <= t < info["R"][-1])
    # --- eot
    last_act = max(i for i, l in enumerate(lines) if l.csb == 0 or l.st_active or l.event)
    extend(last_act + eot_gap + 1)
    lines[last_act + eot_gap].event = ("E",)
    tr = T.Trace({k: g[k] for k in ["version"] + T.CFG_KEYS}, lines)
    return tr, info


# ---------------------------------------------------------------------------------------------
# Documentation self-test
# ---------------------------------------------------------------------------------------------
def _wave(s):
    """Expand a WaveDrom wave string ('.' repeats) to a list of symbols."""
    out = []
    for ch in s:
        out.append(out[-1] if ch == "." else ch)
    return out


def _selftest():
    res = []

    def chk(tag, cond):
        res.append((tag, bool(cond)))

    def clean(tr, **p):
        v = judge_trace(tr, **p)
        return v.has_verdict and not v.spec_viol and not v.silent_viol and not v.cfg_oob

    base = dict(cpol=0, cpha=0, fullcyc=0, csnlead=0, csntrail=0, csnidle=0, clkdiv=0)

    # D1  registers.md CONFIGOPTS.CLKDIV: T(sck) = 2*(CLK_DIV+1)*T(core); README: SCK toggles at
    #     1/2 the core clock frequency (CLKDIV = 0).
    for cd in (0, 1):
        tr, inf = build_trace(dict(base, clkdiv=cd), [dict(len=0, dir=2, data=0xA5)])
        Le, Te = inf["Ledge"][0], inf["Tedge"][0]
        per = {Le[i + 1] - Le[i] for i in range(7)}
        duty = {Te[i] - Le[i] for i in range(8)}
        chk(f"D1 period clkdiv={cd}", per == {2 * (cd + 1)} and duty == {cd + 1} and clean(tr))

    # D2  theory_of_operation.md "Chip-select Timing Control" figure: A<->B minimum (CSNLEAD+1),
    #     C<->D minimum (CSNTRAIL+1), D<->E minimum (CSNIDLE+1), ticks of (CLKDIV+1) clocks.
    #     The figure itself: lead 4, trail 4, idle 4 ticks = CSNLEAD = CSNTRAIL = CSNIDLE = 3.
    sckw = _wave("l....1010")
    csbw = _wave("10.......")
    chk("D2 figure lead = 4 ticks", sckw.index("1") - csbw.index("0") == 4)
    for cd in (0, 1):
        tr, inf = build_trace(dict(base, csnlead=3, csntrail=3, csnidle=3, clkdiv=cd),
                              [dict(len=0, dir=2, data=1), dict(len=0, dir=2, data=2)],
                              cmd2=("during", 2))
        ok = (inf["Ledge"][0][0] - inf["F"][0] == 4 * (cd + 1)
              and inf["R"][0] - inf["Tedge"][0][-1] == 4 * (cd + 1)
              and inf["F"][1] - inf["R"][0] == 4 * (cd + 1))
        chk(f"D2 lead/trail/idle exact clkdiv={cd}", ok and clean(tr))
        # one tick shorter on each is a violation of REQ-05 / REQ-06 / REQ-07
        for knob, rid in (("lead", "REQ-05"), ("trail", "REQ-06")):
            tr2, _ = build_trace(dict(base, csnlead=3, csntrail=3, csnidle=3, clkdiv=cd),
                                 [dict(len=0, dir=2, data=1)], **{knob: [-1, 0]})
            chk(f"D2 short {knob} clkdiv={cd}", rid in judge_trace(tr2)[0])
        tr2, _ = build_trace(dict(base, csnlead=3, csntrail=3, csnidle=3, clkdiv=cd),
                             [dict(len=0, dir=2, data=1), dict(len=0, dir=2, data=2)],
                             cmd2=("during", 2), idle=-1)
        chk(f"D2 short idle clkdiv={cd}", "REQ-07" in judge_trace(tr2)[0])
        # longer is admitted ("These settings are all minimum bounds")
        tr2, _ = build_trace(dict(base, csnlead=3, csntrail=3, csnidle=3, clkdiv=cd),
                             [dict(len=0, dir=2, data=1), dict(len=0, dir=2, data=2)],
                             cmd2=("during", 2), lead=[2, 1], trail=[1, 3], idle=3)
        v = judge_trace(tr2)
        chk(f"D2 longer admitted clkdiv={cd}", not v.spec_viol and v.silent_viol)

    # D3  "Idle Time Delays When Changing Configurations": CLKDIV=2, CSNIDLE=2 -> 9 idle clocks;
    #     CLKDIV=1, CSNIDLE=1 -> 4 clocks. Unit check: (CSNIDLE+1)*(CLKDIV+1).
    chk("D3 idle 9", (2 + 1) * (2 + 1) == 9)
    chk("D3 idle 4", (1 + 1) * (1 + 1) == 4)
    o = Oracle(dict(base, clkdiv=1, csnidle=1))
    chk("D3 oracle idlemin (clkdiv=1, csnidle=1) = 4", o.derived()[3] == 4)

    # D4  "Full-Cycle Sampling" figure (1 byte, CLKDIV 0, CSNLEAD 0, CSNTRAIL 0). Column c of the
    #     figure is trace line F - 1 + c.
    sck0 = _wave("0.1010101010101010.")
    sck1 = _wave("1.0101010101010101.")
    csbf = _wave("10................1")
    out0 = _wave("22.2.2.2.2.2.2.2...")   # CPHA=0: change columns of SD[0]
    for cpol_, w in ((0, sck0), (1, sck1)):
        for cpha_ in (0, 1):
            tr, inf = build_trace(dict(base, cpol=cpol_, cpha=cpha_), [dict(len=0, dir=3, data=0x96)],
                                  rx_bits=[[1, 0, 1, 1, 0, 0, 1, 0], None])
            F = inf["F"][0]
            got_sck = [str(tr.lines[F - 1 + c_].sck) for c_ in range(19)]
            got_csb = [str(tr.lines[F - 1 + c_].csb) for c_ in range(19)]
            chk(f"D4 sck/csb cpol={cpol_} cpha={cpha_}", got_sck == w and got_csb == csbf and clean(tr))
            # SD[0] change columns: CPHA=0 out7 at column 1 (falling edge of CSB) then every
            # trailing edge; CPHA=1 out7 at column 2 (first leading edge) then every leading edge.
            cols = [1, 3, 5, 7, 9, 11, 13, 15] if cpha_ == 0 else [2, 4, 6, 8, 10, 12, 14, 16]
            bits = [(0x96 >> (7 - n)) & 1 for n in range(8)]
            okd = all(tr.lines[F - 1 + cols[n] + d].sd_o & 1 == bits[n] for n in range(8) for d in (0, 1))
            chk(f"D4 sd[0] cpol={cpol_} cpha={cpha_}", okd)
            # sampling events: FULLCYC=0 at the sampling edge, FULLCYC=1 one half cycle later
            s0 = [i for i, ch in enumerate("1.H.H.H.H.H.H.H.H.." if cpha_ == 0 else "1..H.H.H.H.H.H.H.H.") if ch == "H"]
            s1 = [i for i, ch in enumerate("1..H.H.H.H.H.H.H.H." if cpha_ == 0 else "1...H.H.H.H.H.H.H.H") if ch == "H"]
            E = inf["Ledge"][0] if cpha_ == 0 else inf["Tedge"][0]
            chk(f"D4 sample columns cpol={cpol_} cpha={cpha_}",
                [e - (F - 1) for e in E] == s0 and [e - (F - 1) + 1 for e in E] == s1)
            chk(f"D4 rx word cpol={cpol_} cpha={cpha_}", inf["rx"][0][1] == 0xB2)
            # FULLCYC has no effect on the transmitted signals
            tr1, inf1 = build_trace(dict(base, cpol=cpol_, cpha=cpha_, fullcyc=1),
                                    [dict(len=0, dir=3, data=0x96)],
                                    rx_bits=[[1, 0, 1, 1, 0, 0, 1, 0], None])
            same = all((a.sck, a.csb, a.sd_o & 1, a.sd_en) == (b.sck, b.csb, b.sd_o & 1, b.sd_en)
                       for a, b in zip(tr.lines, tr1.lines))
            chk(f"D4 fullcyc pins cpol={cpol_} cpha={cpha_}", same and clean(tr1))

    # D5  "Input and Output Byte Ordering" figure, ByteOrder=1: t[7..0], t[15..8], t[23..16],
    #     t[31..24] on SD[0]; r[..] likewise on SD[1].
    order = [pos(k) for k in range(32)]
    chk("D5 serial order", order == [7, 6, 5, 4, 3, 2, 1, 0, 15, 14, 13, 12, 11, 10, 9, 8,
                                     23, 22, 21, 20, 19, 18, 17, 16, 31, 30, 29, 28, 27, 26, 25, 24])
    data = 0x1234ABCD
    rxb = [(0xC001D00D >> pos(k)) & 1 for k in range(32)]
    tr, inf = build_trace(base, [dict(len=3, dir=3, data=data)], rx_bits=[rxb, None])
    Le = inf["Ledge"][0]
    chk("D5 tx stream", [tr.lines[e].sd_o & 1 for e in Le] == [(data >> p) & 1 for p in order])
    chk("D5 rx word", inf["rx"][0][1] == 0xC001D00D and clean(tr))

    # D6  programmers_guide.md: W[31:0] = {D[3], D[2], D[1], D[0]}: W[7:0] = D[0] first;
    #     W = {A[7:0], A[15:8], A[23:16], C[7:0]}: command code first, then address MSB first.
    Cc, Aa = 0xEB, 0x123456
    W = ((Aa & 0xFF) << 24) | (((Aa >> 8) & 0xFF) << 16) | (((Aa >> 16) & 0xFF) << 8) | Cc
    tr, inf = build_trace(base, [dict(len=3, dir=2, data=W)])
    bits = [tr.lines[e].sd_o & 1 for e in inf["Ledge"][0]]
    val = 0
    for b in bits:
        val = (val << 1) | b
    chk("D6 packed command/address", val == (Cc << 24) | Aa and clean(tr))

    # D7  "About Command Segments" figures: first byte on SD[0] 0x03 (Read) "00.0.0.0.0.0.1.1."
    #     and 0x0b (Fast Read) "00.0.0.0.1.0.1.1.", CSB "10", SCK "0.1010...".
    for name, wv, code in (("read", "00.0.0.0.0.0.1.1.", 0x03), ("fast read", "00.0.0.0.1.0.1.1.", 0x0B)):
        tr, inf = build_trace(base, [dict(len=0, dir=2, data=code)])
        F = inf["F"][0]
        want = _wave(wv)[1:]
        got = [str(tr.lines[F + i].sd_o & 1) for i in range(len(want))]
        chk(f"D7 {name} instruction byte", got == want and clean(tr))

    # D8  "Shift Register" figure: bytes 0x12, 0x34 on sd_o[0], sd_i[1] = 1,1,0,0,1,1,1,1 ->
    #     rx byte 0xcf; csb falls one column before the first SCK edge.
    sdo = _wave("x..0.0.0.1.0.0.1.0.0.0.1.1.")
    sdi = _wave("x..1.1.0.0.1.1.1.1.0.1.0.1.")
    rxb = [int(sdi[3 + 2 * n]) for n in range(12)] + [0, 0, 0, 0]
    tr, inf = build_trace(base, [dict(len=1, dir=3, data=0x3412)], rx_bits=[rxb, None])
    F = inf["F"][0]
    got = [str(tr.lines[F + i].sd_o & 1) for i in range(24)]
    chk("D8 sd_o[0] columns 3..26", got == sdo[3:27])
    chk("D8 rx first byte 0xcf", inf["rx"][0][1] & 0xFF == 0xCF and clean(tr))

    # D9  "Command Length and Alignment in DATA": partial RX word zero-padded in the most
    #     significant bytes (ByteOrder=1); a non-zero pad byte violates REQ-14.
    tr, inf = build_trace(base, [dict(len=1, dir=3, data=0xBEEF)], rx_bits=[[1] * 16, None])
    chk("D9 padded word", inf["rx"][0][1] == 0x0000FFFF and clean(tr))
    t_rd = inf["rx"][0][0]
    tr.lines[t_rd].event = ("R", 0x0100FFFF)
    chk("D9 pad violation", judge_trace(tr)[0] == ["REQ-14"])

    # D10 "SPI Protocol Basics" / CONFIGOPTS.CPOL: idle level, pulse polarity.
    for cp in (0, 1):
        tr, inf = build_trace(dict(base, cpol=cp), [dict(len=0, dir=2, data=0)])
        idle = {l.sck for l in tr.lines if l.csb}
        act = {tr.lines[e].sck for e in inf["Ledge"][0]}
        chk(f"D10 cpol={cp}", idle == {cp} and act == {1 - cp} and clean(tr))

    # D11 COMMAND.LEN: LEN+1 bytes; "FSM" figure relation lead = trail = idle = 2 timeslices is
    #     the exact reading of CSNLEAD = CSNTRAIL = CSNIDLE = 1.
    for ln in (0, 1, 3):
        tr, inf = build_trace(base, [dict(len=ln, dir=2, data=0x55AA55AA)])
        chk(f"D11 pulses len={ln}", len(inf["Ledge"][0]) == 8 * (ln + 1) and clean(tr))
    tr, inf = build_trace(dict(base, csnlead=1, csntrail=1, csnidle=1),
                          [dict(len=0, dir=2, data=1), dict(len=0, dir=2, data=1)], cmd2=("during", 2))
    chk("D11 FSM figure 2/2/2", (inf["Ledge"][0][0] - inf["F"][0], inf["R"][0] - inf["Tedge"][0][-1],
                                  inf["F"][1] - inf["R"][0]) == (2, 2, 2) and clean(tr))

    # D12 canonical trace format: round trip with opaque columns.
    tr, _ = build_trace(base, [dict(len=0, dir=3, data=0xA5)])
    tr.lines[3].extra = ("x1", "7")
    tr.extra_cfg["note"] = "abc"
    tr2 = T.parse(T.dumps(tr))
    chk("D12 round trip", T.dumps(tr2) == T.dumps(tr) and tr2.lines[3].extra == ("x1", "7")
        and judge_trace(tr2)[0] == [])
    ex = T.parse("version=eg   # or eg\ncpol=0\n---\n0 1 0 0 f 0 0 0\n0 1 0 0 f 0 0 0 T:000000a5:1\n"
                 "0 1 0 0 f 0 0 0\n0 1 0 0 f 0 0 0 C:0:2:0:0\n")
    chk("D12 INTERFACE example syntax", ex.version == "eg" and ex.lines[1].event == ("T", 0xA5, 1)
        and ex.lines[3].event == ("C", 0, 2, 0, 0))

    bad = [t for t, ok in res if not ok]
    for t, ok in res:
        print(("PASS " if ok else "FAIL ") + t)
    print(f"{len(res) - len(bad)}/{len(res)} checks passed")
    print("SELFTEST OK" if not bad else "SELFTEST FAILED")
    return not bad


if __name__ == "__main__":
    if len(sys.argv) > 1:
        tr = T.read(sys.argv[1])
        v = judge_trace(tr)
        print("verdict:", "none (no eot)" if not v.has_verdict else ("eot line %d" % v.eot_line))
        print("cfg_oob:", v.oob_ids)
        print("spec:", v[0])
        print("silent:", v[1])
        print("first:", v[2])
        sys.exit(1 if v.spec_viol else 0)
    sys.exit(0 if _selftest() else 1)
