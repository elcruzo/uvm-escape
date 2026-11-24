#!/usr/bin/env python3
"""csrng_spec_model: cycle-accurate Python reference of spec_csrng/csrng_spec_oracle.sv.

Documentation-derived specification oracle for one hardware application interface of the
OpenTitan CSRNG (control conformance, data abstracted). Sources: the documentation files listed
in spec_csrng/requirements.md section 1 and harness/csrng/INTERFACE.md. Standard library only.

Verdict layers (requirements.md 1.3):
  req  : REQ ids (1..26) violated under every admissible reading          -> spec_viol
  sil  : S ids (1..19) where the trace leaves the default reading           -> silent_viol
A cycle is one trace line: (req_valid, req_ready, req_bus, rsp_ack, rsp_sts, gb_valid, gb_ready,
gb_fips, gb_tag, es_req, es_ack, es_fips).

Public entry points:
  judge_trace(trace, version, **params) -> (req ids, silent ids, {id: first cycle})
  run(cfg, cycles, version, **params)   -> per-cycle outputs, for the equivalence test
  python3 spec_csrng/csrng_spec_model.py   runs the documentation self-test (section D of
                                           SELFCHECK.md)
"""
from __future__ import annotations

import os
import sys

NREQ = 26
NSIL = 19
ACMD_INS, ACMD_RES, ACMD_GEN, ACMD_UPD, ACMD_UNI = 1, 2, 3, 4, 5
STS_OK, STS_ACMD, STS_GEN, STS_SEQ, STS_CNT = 0, 1, 2, 3, 4
VERSIONS = {"master": 0, "eg": 1, "earlgrey_1.0.0": 1, 0: 0, 1: 1}

# STRICT = 1: a deviation from silent default S-k is reported on this REQ id.
STRICT_MAP = {1: 3, 2: 6, 3: 18, 4: 16, 5: 20, 6: 21, 7: 22, 8: 11, 9: 13, 10: 18, 11: 12,
              12: 2, 13: 2, 14: 22, 15: 23, 16: 24, 17: 8, 18: 15, 19: 14}

DEFAULT_PARAMS = dict(STRICT=0, ERR_TAINT=0, CNT_W=32, MUBI_TRUE=0x6, MUBI_FALSE=0x9)
DEFAULT_CFG = dict(enable=1, fips_force_en=0, fips_force=0, reseed_interval=0xFFFFFFFF)


def hdr(acmd, clen=0, flag0=0x9, glen=0):
    """Command header word (theory_of_operation.md, 'Command Header')."""
    return (acmd & 0xF) | ((clen & 0xF) << 4) | ((flag0 & 0xF) << 8) | ((glen & 0xFFF) << 12)


class Info:
    """Status sets and classification of one command against the tracked instance state."""
    __slots__ = ("a", "ab", "d", "zc", "undef", "eg_g0", "f_inv", "c_big", "succ_ok", "fail_ok",
                 "is_ins", "is_res", "is_gen", "is_upd", "is_uni", "valid")


class Oracle:
    def __init__(self, cfg=None, version="master", **params):
        self.cfg = dict(DEFAULT_CFG)
        for k in DEFAULT_CFG:
            if cfg is not None and k in cfg:
                self.cfg[k] = int(cfg[k])
        self.eg = bool(VERSIONS[version])
        p = dict(DEFAULT_PARAMS)
        for k, v in params.items():
            if k not in p:
                raise ValueError(f"unknown parameter {k}")
            p[k] = int(v)
        self.p = p
        self.sat = (1 << p["CNT_W"]) - 1
        # command reception and acknowledgement
        self.open = 0          # a command has been received (header) and not acknowledged
        self.ever = 0          # a header has been transferred at some time
        self.rx_left = 0       # additional-data words of the command under reception still due
        self.acmd = self.clen = self.flag0 = self.glen = 0
        # tracked instance state
        self.inst = 0          # instantiated (REQ-15)
        self.unk = 0           # instance state not determined by the documentation
        self.cunk = 0          # generate count not determined
        self.dunk = 0          # output stream not defined by the documentation
        self.cnt = 0           # successful Generate commands since the last (re)seed
        self.hyp = 7           # bit e alive: K = reseed_interval + e - 1 Generates succeed
        self.fk = self.fv = 0  # compliance flag known / value (all readings agree)
        self.fd = 0            # compliance flag under the default reading
        # per-command
        self.words = 0         # genbits words transferred for the command
        self.wseen = 0         # genbits_valid seen during the command
        self.es_cnt = 0        # seeds received for the command (saturating at 3)
        self.es_f = 0          # es_fips of the last seed
        # previous cycle
        self.p_gbv = self.p_gbx = self.p_tag = self.p_gbf = self.p_esr = self.p_esa = 0
        # verdicts
        self.req = 0
        self.sil = 0
        self.first = {}
        self.t = 0

    # ---------------------------------------------------------------- status sets
    def info(self, acmd, clen, flag0, glen):
        i = Info()
        T, F = self.p["MUBI_TRUE"], self.p["MUBI_FALSE"]
        n = self.cfg["reseed_interval"]
        i.is_ins, i.is_res, i.is_gen = acmd == ACMD_INS, acmd == ACMD_RES, acmd == ACMD_GEN
        i.is_upd, i.is_uni = acmd == ACMD_UPD, acmd == ACMD_UNI
        i.valid = 1 <= acmd <= 5
        i.f_inv = (i.is_ins or i.is_res) and flag0 != T and flag0 != F
        i.c_big = clen > 12
        g0 = i.is_gen and glen == 0
        i.eg_g0 = self.eg and g0
        i.undef = i.f_inv or i.c_big or i.eg_g0
        sat = self.cnt == self.sat
        i.succ_ok, i.fail_ok = 0, 0
        for e in range(3):
            if self.cunk:
                s, f = 1, 1
            elif sat:
                s, f = int(n + e >= self.sat + 2), 1
            else:
                s = int(self.cnt + 1 < n + e)
                f = 1 - s
            i.succ_ok |= s << e
            i.fail_ok |= f << e
        may_succ = (self.hyp & i.succ_ok) != 0
        may_fail = (self.hyp & i.fail_ok) != 0
        def_fail = self.cnt >= n
        ab, zc, d = 0, 7, 0
        if not i.valid:
            ab = (1 << STS_ACMD) | (0 if self.inst else 1 << STS_SEQ)
            zc, d = 8, STS_ACMD
        elif i.is_ins:
            ab = (1 << STS_SEQ) if self.inst else 1
            zc, d = 10, (STS_SEQ if self.inst else STS_OK)
        elif i.is_res or i.is_upd:
            ab = 1 if self.inst else (1 << STS_SEQ)
            zc, d = 9, (STS_OK if self.inst else STS_SEQ)
        elif i.is_uni:
            ab = 1 if self.inst else (1 | 1 << STS_SEQ)
            zc, d = 11, (STS_OK if self.inst else STS_SEQ)
        else:
            forced = 0
            if not self.inst:
                ab |= 1 << STS_SEQ
                forced, zc = 1, 9
            if g0 and not self.eg:
                ab |= 1 << STS_GEN
                if not forced:
                    forced, zc = 1, 12
            if may_fail:
                ab |= 1 << STS_CNT
            if not may_succ and not forced:
                forced, zc = 1, 13
            if not forced:
                ab |= 1
            d = STS_SEQ if not self.inst else STS_GEN if g0 else STS_CNT if def_fail else STS_OK
        a = ab
        if self.eg and not i.is_gen:
            a |= 1 << STS_GEN
        if i.undef or self.unk:
            a = 0xFF
        i.a, i.ab, i.d, i.zc = a, ab, d, zc
        return i

    # ---------------------------------------------------------------- one cycle
    def step(self, line):
        (req_valid, req_ready, req_bus, rsp_ack, rsp_sts, gb_valid, gb_ready, gb_fips, gb_tag,
         es_req, es_ack, es_fips) = line
        if not self.cfg["enable"]:
            self.t += 1
            return self.outputs(cfg_oob=1)
        eg, p = self.eg, self.p
        T, F = p["MUBI_TRUE"], p["MUBI_FALSE"]
        rv, sv = [], []
        xfer = req_valid and req_ready
        gbx = gb_valid and gb_ready
        is_hdr = bool(xfer and self.rx_left == 0)
        # effective current command for the response-side events of this cycle
        if self.open:
            e_open = True
            acmd, clen, flag0, glen = self.acmd, self.clen, self.flag0, self.glen
            words, wseen, es_cnt, es_f = self.words, self.wseen, self.es_cnt, self.es_f
            rxdone = self.rx_left == 0
        elif is_hdr:
            e_open = True
            acmd, clen = req_bus & 0xF, (req_bus >> 4) & 0xF
            flag0, glen = (req_bus >> 8) & 0xF, (req_bus >> 12) & 0xFFF
            words = wseen = es_cnt = es_f = 0
            rxdone = False
        else:
            e_open = False
            acmd = clen = flag0 = glen = words = wseen = es_cnt = es_f = 0
            rxdone = False
        i = self.info(acmd, clen, flag0, glen)
        fk, fv, fd = self.fk, self.fv, self.fd
        inst, unk, cunk, dunk, cnt, hyp = (self.inst, self.unk, self.cunk, self.dunk, self.cnt,
                                           self.hyp)

        # REQ-03: a further command is accepted before the response of the previous one
        if is_hdr and self.open and not rsp_ack:
            rv.append(3)
        # S-01: req_ready low between the last command word and the acknowledgement
        if self.open and self.rx_left == 0 and acmd != ACMD_GEN and req_ready:
            sv.append(1)

        # ---- entropy source interface
        es_ok = e_open and (i.is_ins or i.is_res) and flag0 != T
        if es_req and not es_ok:
            rv.append(23)
        if self.p_esr and not self.p_esa and not es_req:
            (sv if eg else rv).append(16 if eg else 24)
        if es_req and es_ok and es_cnt >= 1:
            sv.append(15)
        if es_req and es_ack and es_ok:
            es_cnt = min(3, es_cnt + 1)
            es_f = es_fips

        # ---- genbits
        counted = False
        if gb_valid:
            if not e_open:
                rv.append(18)
            elif not i.is_gen:
                (sv if eg else rv).append(10 if eg else 18)
            else:
                wseen = 1
                if i.eg_g0:
                    sv.append(11)
                elif not i.a & 1:
                    rv.append(19)
                elif words >= glen:
                    rv.append(17)
                else:
                    j = words
                    if not rxdone:
                        sv.append(3)
                    tag_def = (not dunk) and (not unk) and inst and j <= 6 and not i.c_big
                    if gbx:
                        if tag_def and gb_tag != j:
                            rv.append(21)
                        if fk and gb_fips != fv:
                            rv.append(22)
                        elif not fk:
                            fk, fv = 1, gb_fips
                            if gb_fips != fd:
                                sv.append(14)
                        words += 1
                        counted = True
                    else:
                        if tag_def and gb_tag != j:
                            sv.append(6)
                        if fk and gb_fips != fv:
                            sv.append(7)
                    if self.p_gbv and not self.p_gbx:
                        if gb_tag != self.p_tag:
                            sv.append(6)
                        if gb_fips != self.p_gbf:
                            sv.append(7)
        if self.p_gbv and not self.p_gbx and not gb_valid:
            sv.append(5)

        # ---- acknowledgement
        if rsp_ack and not e_open:
            rv.append(5 if self.ever else 4)
        if rsp_ack and e_open:
            st = rsp_sts
            if not (i.a >> st) & 1:
                if st == 0:
                    rv.append(i.zc)
                elif i.is_uni:
                    rv.append(11)
                elif i.ab == 1:
                    rv.append(7)
                else:
                    rv.append(14)
            elif st != i.d:
                if unk:
                    sv.append(18)
                elif eg and not i.is_gen and st == STS_GEN:
                    sv.append(10)
                elif i.eg_g0:
                    sv.append(11)
                elif i.f_inv:
                    sv.append(12)
                elif i.c_big:
                    sv.append(13)
                elif i.is_uni:
                    sv.append(8)
                elif not i.valid:
                    sv.append(17)
                elif i.is_gen and (st == STS_OK or st == STS_CNT) and \
                        (i.d == STS_OK or i.d == STS_CNT):
                    sv.append(9)
                else:
                    sv.append(19)
            if not rxdone:
                sv.append(2)
            if i.is_gen and not i.eg_g0:
                if st == 0:
                    if words != glen and (i.a & 1):
                        rv.append(16)
                    if counted:
                        sv.append(4)
                elif wseen:
                    rv.append(19)
            if st == 0 and (i.is_ins or i.is_res) and flag0 == F and es_cnt == 0:
                rv.append(25)
            # state effects follow the observed status (REQ-15)
            force = self.cfg["fips_force_en"] and self.cfg["fips_force"]
            fl_t, fl_f = flag0 == T, flag0 == F
            in_a = (i.a >> st) & 1
            skip = i.undef and not inst and not i.is_ins   # undefined command, no instance
            if st == 0 and not skip:
                if i.is_ins or i.is_res:
                    und = i.f_inv or i.c_big or (fl_f and es_cnt != 1)
                    fd = 1 if force else 0 if fl_t else (es_f if es_cnt >= 1 else 0)
                    if force:
                        fk, fv = 1, 1
                    elif i.f_inv:
                        fk = 0
                    elif i.is_ins:
                        if fl_t:
                            fk, fv = 1, 0
                        elif not eg and es_cnt == 1:
                            fk, fv = 1, es_f
                        else:
                            fk = 0
                    else:
                        if fl_t:
                            if not (fk and fv == 0):
                                fk = 0
                        elif not (not eg and es_cnt == 1 and fk and fv == es_f):
                            fk = 0
                    dunk = int(bool(und or inst or unk)) if i.is_ins else \
                        int(bool(dunk or und or not inst))
                    cnt, cunk, inst = 0, 0, 1
                elif i.is_gen:
                    if in_a and not unk and not i.undef and (hyp & i.succ_ok):
                        hyp &= i.succ_ok
                    cnt = min(self.sat, cnt + 1)
                    if i.eg_g0:
                        cunk = 1
                    dunk = int(bool(dunk or not inst or i.c_big or i.eg_g0))
                    inst = 1
                elif i.is_upd:
                    fk = 0
                    dunk = int(bool(dunk or not inst or i.c_big))
                    inst = 1
                elif i.is_uni:
                    inst = cnt = cunk = unk = dunk = fk = fd = 0
            elif st != 0:
                if i.is_gen and st == STS_CNT and in_a and not unk and not i.undef \
                        and (hyp & i.fail_ok):
                    hyp &= i.fail_ok
                if i.eg_g0 and inst:
                    cunk, dunk = 1, 1
                if i.is_uni and st == STS_SEQ and unk:
                    inst = cnt = cunk = unk = dunk = fk = fd = 0
                elif (p["ERR_TAINT"] and inst) or (eg and not i.is_gen and st == STS_GEN):
                    unk, fk = 1, 0

        # ---- commit
        if is_hdr:
            self.acmd, self.clen = req_bus & 0xF, (req_bus >> 4) & 0xF
            self.flag0, self.glen = (req_bus >> 8) & 0xF, (req_bus >> 12) & 0xFFF
            self.rx_left = self.clen
            if self.open:
                self.open = 1
                self.words = self.wseen = self.es_cnt = self.es_f = 0
            else:
                self.open = 0 if rsp_ack else 1
                self.words, self.wseen, self.es_cnt, self.es_f = words, wseen, es_cnt, es_f
            self.ever = 1
        else:
            if xfer:
                self.rx_left -= 1
            if rsp_ack:
                self.open = 0
            self.words, self.wseen, self.es_cnt, self.es_f = words, wseen, es_cnt, es_f
        self.inst, self.unk, self.cunk, self.dunk, self.cnt, self.hyp = (inst, unk, cunk, dunk,
                                                                         cnt, hyp)
        self.fk, self.fv, self.fd = fk, fv, fd
        self.p_gbv, self.p_gbx, self.p_tag, self.p_gbf = (int(bool(gb_valid)), int(bool(gbx)),
                                                          gb_tag, gb_fips)
        self.p_esr, self.p_esa = int(bool(es_req)), int(bool(es_ack))

        # ---- verdict registers
        if p["STRICT"]:
            rv += [STRICT_MAP[k] for k in sv]
            sv = []
        for r in rv:
            self.req |= 1 << (r - 1)
            self.first.setdefault(f"REQ-{r:02d}", self.t)
        if not self.req:
            for k in sv:
                self.sil |= 1 << (k - 1)
                self.first.setdefault(f"S-{k:02d}", self.t)
        self.t += 1
        return self.outputs()

    def outputs(self, cfg_oob=0):
        i = self.info(self.acmd, self.clen, self.flag0, self.glen)
        ab1 = i.ab != 0 and (i.ab & (i.ab - 1)) == 0
        if self.p["STRICT"]:
            sts_valid, sts = self.open, i.d
            fips_valid, fips = self.open and i.is_gen, (self.fv if self.fk else self.fd)
        else:
            sts_valid = self.open and ab1 and not i.undef and not self.unk
            sts = i.ab.bit_length() - 1 if ab1 else 0
            fips_valid = self.open and i.is_gen and self.fk and not i.eg_g0 and (i.a & 1)
            fips = self.fv
        sts_valid, fips_valid = int(bool(sts_valid)), int(bool(fips_valid))
        return dict(spec_viol=int(self.req != 0), req_viol=self.req,
                    silent_viol=int(self.sil != 0), silent_id=self.sil, cfg_oob=cfg_oob,
                    exp_sts_valid=sts_valid, exp_sts=sts if sts_valid else 0,
                    exp_fips_valid=fips_valid, exp_fips=int(fips) if fips_valid else 0)


def run(cfg, cycles, version="master", **params):
    """Per-cycle outputs (state after the cycle), plus the oracle object."""
    o = Oracle(cfg, version, **params)
    return [o.step(c[:12]) for c in cycles], o


def judge_trace(trace, version=None, **params):
    """trace: tools.csrng_trace.Trace, or (cfg dict, list of 12-tuples).

    Returns (sorted REQ ids, sorted silent ids, {id: first cycle})."""
    if hasattr(trace, "cycles"):
        cfg, cycles = trace.cfg, trace.cycles
    else:
        cfg, cycles = trace
    if version is None:
        version = cfg.get("version", "master")
    _, o = run(cfg, cycles, version, **params)
    reqs = sorted(k for k in o.first if k.startswith("REQ"))
    sils = sorted(k for k in o.first if k.startswith("S-"))
    return reqs, sils, dict(o.first)


# =====================================================================================
# Trace construction helpers (used by the self-test and by test_oracle_equiv.py)
# =====================================================================================
IDLE = (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
COL = dict(req_valid=0, req_ready=1, req_bus=2, rsp_ack=3, rsp_sts=4, gb_valid=5, gb_ready=6,
           gb_fips=7, gb_tag=8, es_req=9, es_ack=10, es_fips=11)


def L(**kw):
    """One trace line; unspecified columns are 0."""
    row = [0] * 12
    for k, v in kw.items():
        row[COL[k]] = int(v)
    return tuple(row)


def setc(cycles, t, **kw):
    row = list(cycles[t])
    for k, v in kw.items():
        row[COL[k]] = int(v)
    cycles[t] = tuple(row)


class Builder:
    """Writes a trace cycle by cycle in the shape of the documentation waveforms."""

    def __init__(self, ready_idle=1):
        self.c = []
        self.ready_idle = ready_idle

    def idle(self, n=1, **kw):
        for _ in range(n):
            self.c.append(L(req_ready=self.ready_idle, **kw))
        return self

    def busy(self, n=1, **kw):
        for _ in range(n):
            self.c.append(L(**kw))
        return self

    def cmd(self, acmd, clen=0, flag0=0x9, glen=0, **kw):
        """Header and clen data words, one per cycle, req_ready high."""
        h = hdr(acmd, clen, flag0, glen)
        self.c.append(L(req_valid=1, req_ready=1, req_bus=h, **kw))
        for k in range(clen):
            self.c.append(L(req_valid=1, req_ready=1, req_bus=0xA0000000 + k))
        return self

    def seed(self, wait=2, fips=1):
        for _ in range(wait):
            self.c.append(L(es_req=1))
        self.c.append(L(es_req=1, es_ack=1, es_fips=fips))
        return self

    def ack(self, sts=0, **kw):
        self.c.append(L(rsp_ack=1, rsp_sts=sts, **kw))
        return self

    def word(self, tag, fips=0, wait=0, ready=0):
        for _ in range(wait):
            self.c.append(L(gb_valid=1, gb_tag=tag, gb_fips=fips, req_ready=ready))
        self.c.append(L(gb_valid=1, gb_ready=1, gb_tag=tag, gb_fips=fips, req_ready=ready))
        return self


# =====================================================================================
# Documentation self-test: every waveform and numeric example (SELFCHECK.md section 2)
# =====================================================================================
T4, F4 = 0x6, 0x9


def doc_traces():
    """[(name, cfg, cycles, expectation)]; expectation: dict version -> (req ids, silent ids)."""
    out = []
    clean = {"master": ([], []), "eg": ([], [])}

    # D1 ToO waveform 'Instantiate Request': header + 12 seed words, req_ready drops after the
    # last word, acknowledgement with status ok, req_ready rises in the cycle after it.
    b = Builder().idle(1).cmd(ACMD_INS, 12, T4).busy(3).ack(0).idle(3)
    out.append(("D1 instantiate waveform (flag0 true, 12 words)", {}, b.c, clean))
    # D1b the same request with flag0 false: the seed comes from the entropy source.
    b = Builder().idle(1).cmd(ACMD_INS, 12, F4).busy(1).seed(2, 1).busy(2).ack(0).idle(3)
    out.append(("D1b instantiate waveform with entropy source seed", {}, b.c, clean))
    # D2 'Reseed Request' (after an Instantiate): header + 12 words of additional data.
    b = (Builder().idle(1).cmd(ACMD_INS, 0, T4).busy(2).ack(0).idle(1)
         .cmd(ACMD_RES, 12, T4).busy(3).ack(0).idle(3))
    out.append(("D2 reseed waveform", {}, b.c, clean))
    # D3 'Generate Request': glen = 3, req_ready high throughout, genbits_ready low for the
    # second word, genbits_fips high with every word, acknowledgement after the third word.
    b = Builder().idle(1).cmd(ACMD_INS, 0, F4).busy(1).seed(2, 1).busy(1).ack(0).idle(1)
    b.cmd(ACMD_GEN, 0, F4, 3).idle(3, gb_ready=1)
    b.c.append(L(req_ready=1, gb_valid=1, gb_ready=1, gb_fips=1, gb_tag=0))
    b.idle(1, gb_ready=1).idle(1)
    b.c.append(L(req_ready=1, gb_valid=1, gb_ready=0, gb_fips=1, gb_tag=1))
    b.c.append(L(req_ready=1, gb_valid=1, gb_ready=1, gb_fips=1, gb_tag=1))
    b.idle(2, gb_ready=1)
    b.c.append(L(req_ready=1, gb_valid=1, gb_ready=1, gb_fips=1, gb_tag=2))
    b.idle(3, gb_ready=1)
    b.c.append(L(req_ready=1, gb_ready=1, rsp_ack=1, rsp_sts=0))
    b.idle(1, gb_ready=1)
    out.append(("D3 generate waveform (glen 3, back pressure on word 1)", {}, b.c, clean))
    # D4 'Update Request': header + 12 words.
    b = (Builder().idle(1).cmd(ACMD_INS, 0, T4).busy(2).ack(0).idle(1)
         .cmd(ACMD_UPD, 12, F4).busy(3).ack(0).idle(3))
    out.append(("D4 update waveform", {}, b.c, clean))
    # D5 'Uninstantiate Request': header only.
    b = (Builder().idle(1).cmd(ACMD_INS, 0, T4).busy(2).ack(0).idle(1)
         .cmd(ACMD_UNI, 0, F4).busy(15).ack(0).idle(3))
    out.append(("D5 uninstantiate waveform", {}, b.c, clean))
    # D6 'Entropy Source Hardware Interface': three requests; es_req held until the single
    # cycle es_ack; es_fips 0, 1, 1. Columns 0..21 of the figure, the two '|' gaps expanded to
    # two cycles each. One command per request (Instantiate, Reseed, Reseed).
    c = [L(req_ready=1) for _ in range(26)]
    setc(c, 3, req_valid=1, req_bus=hdr(ACMD_INS, 0, F4))
    for t in range(4, 9):
        setc(c, t, es_req=1, req_ready=0)
    setc(c, 8, es_ack=1, es_fips=0)
    setc(c, 9, rsp_ack=1, rsp_sts=0, req_ready=0)
    setc(c, 10, req_valid=1, req_bus=hdr(ACMD_RES, 0, F4), es_req=1)
    setc(c, 11, es_req=1, es_ack=1, es_fips=1, req_ready=0)
    setc(c, 12, rsp_ack=1, rsp_sts=0, req_ready=0)
    setc(c, 14, req_valid=1, req_bus=hdr(ACMD_RES, 0, F4))
    for t in range(15, 23):
        setc(c, t, es_req=1, req_ready=0)
    setc(c, 22, es_ack=1, es_fips=1)
    setc(c, 23, req_ready=0)
    setc(c, 24, rsp_ack=1, rsp_sts=0, req_ready=0)
    out.append(("D6 entropy source waveform (three seeds)", {}, c, clean))

    # N1 'A value of zero will only transfer the command header.'
    b = Builder().idle(1).cmd(ACMD_INS, 0, T4).busy(1).ack(0).idle(2)
    out.append(("N1 clen = 0: header only", {}, b.c, clean))
    # N2 "A value of 4'hc will transfer the header plus an additional twelve 32-bit words":
    # the acknowledgement after 13 transferred words is clean, after 12 it is early (S-02).
    b = Builder().idle(1).cmd(ACMD_INS, 12, T4).ack(0).idle(2)
    out.append(("N2 clen = 0xc: 13 words then ack", {}, b.c, clean))
    b = Builder().idle(1).cmd(ACMD_INS, 12, T4)
    setc(b.c, len(b.c) - 1, rsp_ack=1)
    b.idle(2)
    out.append(("N2b clen = 0xc: ack in the cycle of the 13th word", {}, b.c,
                {"master": ([], ["S-02"]), "eg": ([], ["S-02"])}))

    # N3 'A value of 1 returns 1 * 128 bits of entropy.'
    def gen(glen, nwords, sts=0):
        b = Builder().idle(1).cmd(ACMD_INS, 0, T4).busy(1).ack(0).idle(1)
        b.cmd(ACMD_GEN, 0, F4, glen).busy(1)
        for k in range(nwords):
            b.word(min(k, 7) if k <= 6 else 7, 0)
        b.busy(1).ack(sts).idle(2)
        return b.c
    out.append(("N3 glen = 1: one word", {}, gen(1, 1), clean))
    out.append(("N3b glen = 1: no word", {}, gen(1, 0),
                {"master": (["REQ-16"], []), "eg": (["REQ-16"], [])}))
    out.append(("N3c glen = 1: two words", {}, gen(1, 2),
                {"master": (["REQ-17"], []), "eg": (["REQ-17"], [])}))
    # N4 'A value of 4095 returns 4095 * 128 bits of entropy.'
    out.append(("N4 glen = 4095: 4095 words", {}, gen(4095, 4095), clean))
    out.append(("N4b glen = 4095: 4094 words", {}, gen(4095, 4094),
                {"master": (["REQ-16"], []), "eg": (["REQ-16"], [])}))
    # N5 master: 'A value of 0 is rejected with an INVALID_GEN_CMD error status.'
    #    earlgrey_1.0.0 has no such sentence: status not judged, default INVALID_GEN_CMD.
    out.append(("N5 glen = 0: status INVALID_GEN_CMD, no word", {}, gen(0, 0, STS_GEN), clean))
    out.append(("N5b glen = 0: status SUCCESS", {}, gen(0, 0, STS_OK),
                {"master": (["REQ-12"], []), "eg": ([], ["S-11"])}))
    # N6 Command table: reserved encodings 0x0, 0x6-0xf.
    for a in (0x0, 0x6, 0xF):
        b = (Builder().idle(1).cmd(ACMD_INS, 0, T4).busy(1).ack(0).idle(1)
             .cmd(a, 0, F4).busy(1).ack(STS_ACMD).idle(2))
        out.append((f"N6 reserved acmd {a:#x}: INVALID_ACMD", {}, b.c, clean))
    b = (Builder().idle(1).cmd(ACMD_INS, 0, T4).busy(1).ack(0).idle(1)
         .cmd(0x6, 0, F4).busy(1).ack(STS_OK).idle(2))
    out.append(("N6b reserved acmd 0x6: SUCCESS", {}, b.c,
                {"master": (["REQ-08"], []), "eg": (["REQ-08"], [])}))
    # N7 RESEED_INTERVAL = 2: the readings K = 1, 2, 3 successful Generates.
    def ri(statuses):
        b = Builder().idle(1).cmd(ACMD_INS, 0, T4).busy(1).ack(0).idle(1)
        for s in statuses:
            b.cmd(ACMD_GEN, 0, F4, 1).busy(1)
            if s == 0:
                b.word(0, 0)
            b.busy(1).ack(s).idle(1)
        return b.c
    cfg2 = dict(reseed_interval=2)
    out.append(("N7 interval 2: third Generate rejected (default K = N)", cfg2,
                ri([0, 0, 4, 4]), clean))
    out.append(("N7b interval 2: second Generate rejected (K = N - 1)", cfg2, ri([0, 4, 4]),
                {"master": ([], ["S-09"]), "eg": ([], ["S-09"])}))
    out.append(("N7c interval 2: fourth Generate rejected (K = N + 1)", cfg2,
                ri([0, 0, 0, 4]), {"master": ([], ["S-09"]), "eg": ([], ["S-09"])}))
    out.append(("N7d interval 2: first Generate rejected", cfg2, ri([4]),
                {"master": (["REQ-07"], []), "eg": (["REQ-07"], [])}))
    out.append(("N7e interval 2: fourth Generate succeeds", cfg2, ri([0, 0, 0, 0]),
                {"master": (["REQ-13", "REQ-19"], ["S-09"]),
                 "eg": (["REQ-13", "REQ-19"], ["S-09"])}))
    out.append(("N7f interval 2: rejected, then accepted without reseed", cfg2, ri([0, 4, 0]),
                {"master": (["REQ-13", "REQ-19"], ["S-09"]),
                 "eg": (["REQ-13", "REQ-19"], ["S-09"])}))
    # N8 Status table: commands other than Instantiate on a fresh instance.
    for a in (ACMD_RES, ACMD_GEN, ACMD_UPD):
        b = Builder().idle(1).cmd(a, 0, F4, 1).busy(1).ack(STS_SEQ).idle(2)
        out.append((f"N8 acmd {a} without Instantiate: INVALID_CMD_SEQ", {}, b.c, clean))
        b = Builder().idle(1).cmd(a, 0, T4, 1).busy(1).ack(STS_OK).idle(2)
        out.append((f"N8b acmd {a} without Instantiate: SUCCESS", {}, b.c,
                    {"master": (["REQ-09"], []), "eg": (["REQ-09"], [])}))
    # N9 FIPS_FORCE: flag forced to true upon the next Instantiate (flag0 true).
    def fipsgen(flag0, es, gbf):
        b = Builder().idle(1).cmd(ACMD_INS, 0, flag0).busy(1)
        if es is not None:
            b.seed(1, es)
        b.busy(1).ack(0).idle(1).cmd(ACMD_GEN, 0, F4, 1).busy(1).word(0, gbf).busy(1).ack(0)
        return b.idle(1).c
    frc = dict(fips_force_en=1, fips_force=1)
    out.append(("N9 FIPS_FORCE, flag0 true: genbits_fips 1", frc, fipsgen(T4, None, 1), clean))
    out.append(("N9b FIPS_FORCE, flag0 true: genbits_fips 0", frc, fipsgen(T4, None, 0),
                {"master": (["REQ-22"], []), "eg": (["REQ-22"], [])}))
    out.append(("N9c FIPS_FORCE without FIPS_FORCE_ENABLE: genbits_fips 0",
                dict(fips_force=1), fipsgen(T4, None, 0), clean))
    out.append(("N9d flag0 true, no force: genbits_fips 1", {}, fipsgen(T4, None, 1),
                {"master": (["REQ-22"], []), "eg": (["REQ-22"], [])}))
    # N10 master: 'The es_fips signal indicates whether the seed is FIPS/CC compliant.'
    out.append(("N10 seed es_fips 1: genbits_fips 1", {}, fipsgen(F4, 1, 1), clean))
    out.append(("N10b seed es_fips 1: genbits_fips 0", {}, fipsgen(F4, 1, 0),
                {"master": (["REQ-22"], []), "eg": ([], ["S-14"])}))
    out.append(("N10c seed es_fips 0: genbits_fips 0", {}, fipsgen(F4, 0, 0), clean))
    return out


def _selftest():
    ok = n = 0
    for name, cfg, cycles, exp in doc_traces():
        for ver in ("master", "eg"):
            reqs, sils, first = judge_trace((cfg, cycles), ver)
            e = exp[ver]
            good = (reqs, sils) == (sorted(e[0]), sorted(e[1]))
            n += 1
            ok += good
            print(f"{'PASS' if good else 'FAIL'} {ver:6s} {name}: req={reqs} silent={sils}"
                  + ("" if good else f"  expected {e}  first={first}"))
    print(f"{ok}/{n} checks passed")
    print("SELFTEST OK" if ok == n else "SELFTEST FAILED")
    return ok == n


def _main(argv):
    if len(argv) > 1:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                        "tools"))
        import csrng_trace
        tr = csrng_trace.read(argv[1])
        reqs, sils, first = judge_trace(tr)
        print("version", tr.cfg["version"], "req", reqs, "silent", sils, "first", first)
        return 0
    return 0 if _selftest() else 1


if __name__ == "__main__":
    sys.exit(_main(sys.argv))
