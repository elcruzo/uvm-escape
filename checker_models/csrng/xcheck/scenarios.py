"""Stimulus for the CSRNG checker-port cross-checks (xcheck.py: SV against Python; replay_diff.py:
Python against the real UVM classes).  Standard library only; tag-level canonical traces
(tools/csrng_trace.py).

Classes:
  ideal     a stream as a conformant design answers it: the status pin is a register holding the
            status of the previous acknowledgement, each Generate delivers glen words with tags
            0..glen-1 and a low line between words, seeds are requested for seeded commands only.
            In-grammar (csrng_cmds_vseq) or out-of-grammar command lists.
  mutant    an ideal trace with 1 to 3 random edits of pins, checker-side columns or lines.
  random    every column random, biased so that commands and words occur.
  directed  hand-written traces; each names the behaviour it settles (FIDELITY.md Section 2.3
            and Section 5).
"""
from __future__ import annotations

import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "tools"))
import csrng_trace as CT  # noqa: E402

INS, RES, GEN, UPD, UNI = 1, 2, 3, 4, 5
MUBI_T, MUBI_F = 0x6, 0x9
COLS = ("rv", "rr", "bus", "ack", "sts", "gv", "gr", "gf", "tag", "er", "ea", "ef", "arb", "eot")
IDX = {k: i for i, k in enumerate(COLS)}


def hdr(acmd, clen=0, flag0=MUBI_F, glen=0):
    return ((glen & 0xFFF) << 12) | ((flag0 & 0xF) << 8) | ((clen & 0xF) << 4) | (acmd & 0xF)


class B:
    """Line-by-line builder.  Persistent pins: status, FIPS flag, ready levels, arbiter index."""

    def __init__(self, version="master", **cfg):
        self.cfg = dict(CT.CFG_DEFAULT, version=version, **cfg)
        self.rows = []
        self.sts, self.gf, self.gr, self.rr, self.arb = 0, 0, 1, 1, 0

    def l(self, **kw):
        r = dict(rv=0, rr=self.rr, bus=0, ack=0, sts=self.sts, gv=0, gr=self.gr, gf=self.gf, tag=0,
                 er=0, ea=0, ef=0, arb=self.arb, eot=0)
        r.update(kw)
        self.rows.append(r)
        return len(self.rows) - 1

    def idle(self, n=1, **kw):
        for _ in range(n):
            self.l(**kw)
        return self

    def word(self, bus, wait=0, **kw):
        for _ in range(wait):
            self.l(rv=1, rr=0, bus=bus)
        return self.l(rv=1, rr=1, bus=bus, **kw)

    def cmd(self, acmd, clen=0, flag0=MUBI_F, glen=0, data=None, wait=0, **kw):
        data = list(data) if data is not None else [(0x10000001 * (i + 1)) & 0xFFFFFFFF for i in range(clen)]
        i = self.word(hdr(acmd, clen, flag0, glen), wait, **({} if data else kw))
        for k, d in enumerate(data):
            i = self.word(d, wait, **(kw if k == len(data) - 1 else {}))
        return i

    def ack(self, sts=0, hold=True, **kw):
        i = self.l(ack=1, **dict(kw, sts=sts))
        if hold:
            self.sts = sts
        return i

    def seed(self, fips=1, lead=1, **kw):
        for _ in range(lead):
            self.l(er=1)
        return self.l(er=1, ea=1, ef=fips, **kw)

    def gword(self, tag, fips=None, wait=0, **kw):
        fips = self.gf if fips is None else fips
        for _ in range(wait):
            self.l(gv=1, gr=0, tag=tag, gf=fips)
        return self.l(gv=1, gr=1, tag=tag, gf=fips, **kw)

    def build(self, tail=2):
        self.idle(tail)
        return self.cfg, finish(self.rows)


def finish(rows):
    """Canonical qualifier conventions and the eot mark on the last line."""
    out = []
    for r in rows:
        r = dict(r)
        if not r["rv"]: r["bus"] = 0
        if not r["gv"]: r["tag"] = 0
        if not r["ea"]: r["ef"] = 0
        r["eot"] = 0
        out.append(r)
    if out:
        out[-1]["eot"] = 1
    return out


def to_trace(cfg, rows) -> CT.Trace:
    cyc = [tuple(r[c] for c in COLS[:12]) for r in rows]
    extra = [(str(r["arb"]), str(r["eot"])) for r in rows]
    return CT.make(cfg, cyc, extra)


# ------------------------------------------------------------------------------------------------
def rand_cfg(rng, version, oog=False):
    cfg = dict(CT.CFG_DEFAULT, version=version, fips_force_en=rng.getrandbits(1),
               fips_force=rng.getrandbits(1), lc_hw_debug_en=rng.getrandbits(1))
    if oog and rng.random() < 0.5:
        cfg["reseed_interval"] = rng.choice([0, 1, 1, 2, 3])
    return cfg


def rand_cmds(rng, oog=False, max_cmds=5, max_glen=4, max_clen=3):
    """Command list.  In-grammar: Instantiate; 0..n of {Generate, Reseed, Update}; optional
    Uninstantiate (csrng_cmds_vseq:22-65).  Out-of-grammar: any header."""
    def clen():
        return rng.choice([0, 0, 0, 1, 2, rng.randint(0, max_clen)])
    cmds = []
    if not oog:
        cmds.append(dict(acmd=INS, flag0=rng.choice([MUBI_T, MUBI_F]), clen=clen()))
        for _ in range(rng.randint(0, max_cmds - 2)):
            a = rng.choice([GEN, GEN, GEN, RES, UPD])
            c = dict(acmd=a, clen=clen(), flag0=rng.getrandbits(4))
            if a == GEN: c["glen"] = rng.randint(1, max_glen)
            if a == RES: c["flag0"] = rng.choice([MUBI_T, MUBI_F])
            cmds.append(c)
        if rng.random() < 0.5:
            cmds.append(dict(acmd=UNI, clen=0, flag0=rng.getrandbits(4)))
    else:
        for _ in range(rng.randint(1, max_cmds + 1)):
            a = rng.choice([INS, INS, RES, GEN, GEN, GEN, UPD, UNI, UNI, rng.randint(0, 15)])
            c = dict(acmd=a, clen=clen(), flag0=rng.choice([MUBI_T, MUBI_T, MUBI_F, rng.getrandbits(4)]),
                     glen=rng.choice([0, 1, 1, 2, rng.randint(0, max_glen + 1)]))
            cmds.append(c)
    for c in cmds:
        c.setdefault("glen", 0)
        zero = rng.random() < 0.3      # equal additional data makes re-instantiation meet the reference
        c["data"] = [0 if zero else rng.choice([0, 5, rng.getrandbits(32)]) for _ in range(c["clen"])]
    return cmds


def ideal(rng, version, oog=False, max_cmds=5, max_glen=4, cmds=None, cfg=None):
    """Trace of a design that answers `cmds` as the documentation and the RTL traces of
    harness/replay_csrng/validation show: status register, glen words, seeds on request."""
    cfg = cfg or rand_cfg(rng, version, oog)
    cmds = cmds if cmds is not None else rand_cmds(rng, oog, max_cmds, max_glen)
    b = B(version, **{k: v for k, v in cfg.items() if k != "version"})
    force = cfg["fips_force_en"] and cfg["fips_force"]
    inst, compl, rsd = False, 0, 0
    b.gr = rng.choice([1, 1, 0])
    b.idle(rng.randint(1, 3))
    for c in cmds:
        a, a3 = c["acmd"], c["acmd"] & 7
        b.cmd(a, c["clen"], c["flag0"], c["glen"], c["data"], wait=rng.choice([0, 0, 1]))
        seeded = a in (INS, RES) and c["flag0"] != MUBI_T
        err = 0
        if a not in (1, 2, 3, 4, 5): err = 1
        elif a == INS and inst: err = 3
        elif a in (RES, GEN, UPD) and not inst: err = 3
        elif a == GEN and c["glen"] == 0: err = 2 if version == "master" else 0
        elif a == GEN and rsd >= cfg["reseed_interval"]: err = 4
        if err:
            b.idle(rng.randint(1, 2)); b.ack(sts=err); b.idle(rng.randint(1, 3))
            continue
        fips = rng.getrandbits(1)
        if seeded:
            b.idle(rng.randint(0, 3)); b.seed(fips=fips, lead=rng.randint(0, 2))
        if a == INS:
            inst, rsd, compl = True, 0, int((seeded and fips) or force)
        elif a == RES:
            rsd, compl = 0, int((seeded and fips) or force)
        elif a == UNI:
            inst, rsd, compl = False, 0, 0
        elif a == GEN:
            rsd += 1
            for k in range(c["glen"]):
                b.idle(rng.randint(1, 3))
                b.gf = compl
                b.gword(min(k, 7), wait=rng.choice([0, 0, 1, 3]) if not b.gr else rng.choice([0, 0, 2]))
        b.idle(rng.randint(1, 3)); b.ack(sts=0); b.idle(rng.randint(1, 3))
    return b.build(tail=rng.randint(0, 3))


def mutate(rng, cfg, rows, n=None):
    rows = [dict(r) for r in rows]
    for _ in range(n or rng.randint(1, 3)):
        if not rows:
            break
        i = rng.randrange(len(rows))
        r = rows[i]
        m = rng.randrange(16)
        if m == 0: r["ack"] ^= 1
        elif m == 1: r["sts"] = rng.randrange(8)
        elif m == 2:
            j = rng.randrange(len(rows))
            for k in range(min(i, j), max(i, j) + 1): rows[k]["sts"] = r["sts"] ^ rng.randint(1, 7)
        elif m == 3: r["gv"] ^= 1; r["tag"] = rng.randrange(8)
        elif m == 4:
            cand = [k for k, x in enumerate(rows) if x["gv"]]
            if cand: rows[rng.choice(cand)]["tag"] = rng.randrange(8)
        elif m == 5:
            cand = [k for k, x in enumerate(rows) if x["gv"]]
            if cand: rows[rng.choice(cand)]["gf"] ^= 1
        elif m == 6: r["er"], r["ea"], r["ef"] = 1, 1, rng.getrandbits(1)
        elif m == 7:
            cand = [k for k, x in enumerate(rows) if x["ea"]]
            if cand:
                k = rng.choice(cand)
                if rng.random() < 0.5: rows[k]["ea"] = 0
                else: rows[k]["ef"] ^= 1
        elif m == 8:
            cand = [k for k, x in enumerate(rows) if x["ea"]]
            k = rng.choice(cand) if cand else i
            rows[min(k + rng.choice([0, 1]), len(rows) - 1)]["arb"] = rng.choice([1, 2, 3, 3])
        elif m == 9: del rows[i]
        elif m == 10: rows.insert(i, dict(r))
        elif m == 11:
            cand = [k for k, x in enumerate(rows) if x["rv"] and x["rr"]]
            if cand:
                k = rng.choice(cand)
                rows[k]["bus"] ^= 1 << rng.choice([0, 1, 2, 3, 4, 8, 9, 10, 11, 12, 13, 14, rng.randrange(32)])
        elif m == 12:
            cand = [k for k, x in enumerate(rows) if x["rv"] and x["rr"]]
            if len(cand) >= 2:
                k, j = rng.sample(cand, 2)
                rows[k]["bus"], rows[j]["bus"] = rows[j]["bus"], rows[k]["bus"]
        elif m == 13: del rows[max(2, i):]
        elif m == 14:
            cand = [k for k, x in enumerate(rows) if x["ack"]]
            if cand:
                k = rng.choice(cand)
                rows.insert(rng.randint(max(0, k - 6), k), dict(rows[k]))
        elif m == 15: r["rv"], r["rr"], r["bus"] = 1, 1, hdr(rng.choice([1, 2, 3, 4, 5]), 0, rng.choice([MUBI_T, MUBI_F]), rng.randint(0, 2))
    if rng.random() < 0.15 and len(rows) > 4:
        rows = rows[:rng.randint(2, len(rows))]
    return cfg, finish(rows)


def rand_rows(rng, version, n=None):
    """Every column random; command words, words, seeds and acknowledgements are frequent."""
    cfg = rand_cfg(rng, version, oog=True)
    n = n or rng.randint(4, 40)
    p_cmd, p_gv, p_es, p_ack = rng.choice([0.1, 0.25]), rng.choice([0.15, 0.4]), rng.choice([0.03, 0.15]), rng.choice([0.05, 0.2])
    sts_mode = rng.choice(["zero", "zero", "rand"])
    rows = []
    for _ in range(n):
        rv = int(rng.random() < p_cmd)
        bus = 0
        if rv:
            if rng.random() < 0.8:
                bus = hdr(rng.choice([1, 1, 2, 3, 3, 3, 4, 5, rng.randint(0, 15)]),
                          rng.choice([0, 0, 0, 1, rng.randint(0, 3)]),
                          rng.choice([MUBI_T, MUBI_T, MUBI_F, rng.getrandbits(4)]),
                          rng.choice([0, 1, 1, 2, 2, 3, rng.randint(0, 6)]))
            else:
                bus = rng.choice([0, 5, rng.getrandbits(32)])
        gv = int(rng.random() < p_gv)
        ea = int(rng.random() < p_es)
        rows.append(dict(rv=rv, rr=int(rng.random() < 0.85), bus=bus, ack=int(rng.random() < p_ack),
                         sts=0 if sts_mode == "zero" and rng.random() < 0.95 else rng.choice([0, 0, 1, 2, 3, 4, 5]),
                         gv=gv, gr=rng.getrandbits(1), gf=rng.getrandbits(1),
                         tag=rng.choice([0, 0, 0, 1, 1, 2, 3, 7, rng.randrange(8)]),
                         er=int(ea or rng.random() < 0.1) if rng.random() < 0.95 else 0, ea=ea,
                         ef=rng.getrandbits(1), arb=0 if rng.random() < 0.93 else rng.randrange(4), eot=0))
    return cfg, finish(rows)


# ------------------------------------------------------------------------------------------------
def directed(v):
    """Hand-written traces.  (name, cfg, rows, description)."""
    D = []

    def add(name, b, desc, tail=2):
        cfg, rows = b.build(tail)
        D.append((name, cfg, rows, desc))

    def pre(b, seeded=False, gap=2):
        b.idle(2)
        b.cmd(INS, flag0=MUBI_F if seeded else MUBI_T)
        if seeded:
            b.idle(2); b.seed(fips=1); b.gf = 1
        b.idle(gap); b.ack(); b.idle(gap)

    b = B(v); pre(b); b.cmd(GEN, glen=2); b.idle(2); b.gword(0); b.idle(1); b.cmd(UPD); b.cmd(UNI); b.idle(2)
    b.ack(sts=5, hold=False); b.idle(3)
    add("order_three_items_one_line_status", b, "commands queued behind an open Generate: three items on the "
        "acknowledgement line, the first fails the status comparison; all three are counted")
    b = B(v); pre(b); b.cmd(GEN, glen=2); b.idle(2); b.gword(0); b.idle(1); b.cmd(UPD); b.cmd(UNI); b.idle(2); b.ack(); b.idle(3)
    add("order_three_items_one_line_word", b, "same, the Generate item lacks a word")
    b = B(v); b.idle(2); b.cmd(UPD, er=1, ea=1, ef=1, sts=2); b.idle(1, arb=3); b.idle(3)
    add("order_arb3_before_item", b, "seed with arbiter index 3 on the line of an item: the seed report comes first")
    b = B(v); b.idle(2); b.cmd(UNI, er=1, ea=1, ef=1); b.idle(1, arb=3); b.idle(3)
    add("order_arb3_item_ok", b, "same with a passing item")
    b = B(v); pre(b); b.cmd(0xB, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack(); b.idle(2)
    add("acmd_b_is_generate", b, "acmd 0xB: the 3-bit enum cast makes it a Generate in the monitor")
    b = B(v); b.idle(2); b.cmd(0x9, flag0=MUBI_T); b.idle(2); b.ack(sts=1); b.idle(2); b.cmd(UNI); b.idle(2); b.ack()
    add("acmd_9_is_instantiate", b, "acmd 0x9 is an Instantiate for the scoreboard")
    b = B(v); pre(b); b.cmd(GEN, glen=3); b.idle(2); b.gword(0); b.idle(1); b.gword(1, ack=1); b.idle(3)
    add("rise_on_ack_line", b, "a rising edge on the acknowledgement line of an incomplete Generate is captured")
    b = B(v); b.idle(2); b.cmd(INS); b.idle(2); b.cmd(UPD, sts=2); b.idle(2); b.l(er=1)
    b.word(hdr(UNI), er=1, ea=1, ef=1); b.idle(4)
    add("order_seed_unblocks_then_item", b, "a seed unblocks the scoreboard, a queued item fails; the item written on "
        "the seed line is counted")
    for nm, kw, desc in (("second_ins_identical", {}, "second identical unseeded Instantiate: the model meets the reference"),
                         ("second_ins_clen1_zero", dict(clen=1, data=[0]), "second Instantiate, one zero data word: same material"),
                         ("second_ins_other_data", dict(clen=1, data=[4]), "second Instantiate with other data: mismatch")):
        b = B(v); pre(b); b.cmd(INS, flag0=MUBI_T, **kw); b.idle(2); b.ack(sts=3); b.idle(2)
        b.cmd(GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack(sts=3); b.idle(2)
        add(nm, b, desc)
    b = B(v); b.idle(1); b.seed(fips=0); b.idle(1); b.cmd(INS); b.idle(2); b.seed(fips=1); b.idle(1); b.ack(); b.idle(2)
    b.cmd(INS); b.idle(3); b.ack(sts=3); b.idle(2); b.gf = 1
    b.cmd(GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack(sts=3); b.idle(2)
    add("stale_seed_then_second_ins", b, "a seed before the first Instantiate shifts the queue; the second Instantiate "
        "takes the seed of the reference")
    b = B(v); b.idle(2); b.cmd(RES, flag0=MUBI_T); b.idle(2); b.ack(sts=3); b.idle(2); b.cmd(UNI); b.idle(2); b.ack(sts=0)
    add("res_uninst_sets_3", b, "Reseed on an uninstantiated instance: next expected status 3 (both versions)")
    b = B(v); b.idle(2); b.cmd(GEN, glen=0); b.idle(2); b.ack(sts=3); b.idle(2); b.cmd(UNI); b.idle(2); b.ack(sts=0)
    add("gen0_uninst_sets_3", b, "Generate glen 0 on an uninstantiated instance: next expected status 3")
    b = B(v); b.idle(2); b.cmd(UPD); b.idle(2); b.ack(sts=3); b.idle(2); b.cmd(UNI); b.idle(2); b.ack(sts=0)
    add("upd_uninst_sets_3", b, "Update on an uninstantiated instance")
    for s2 in (2, 0):
        b = B(v); pre(b); b.cmd(GEN, glen=0); b.idle(2); b.ack(sts=s2); b.idle(2)
        b.cmd(GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack(sts=s2); b.idle(2)
        add(f"gen0_inst_then_gen_sts{s2}", b, "Generate glen 0 while instantiated: master expects 2 and keeps the "
            "model state; earlgrey expects 0 and steps the model")
    b = B(v); b.idle(2); b.cmd(INS); b.idle(2); b.cmd(UPD, sts=2); b.idle(2); b.l(er=1); b.l(er=1, ea=1, ef=1)
    add("seed_on_last_line", b, "seed handshake on the last line: arbiter index of that line", tail=0)
    b = B(v); b.idle(2); b.cmd(INS); b.idle(2); b.cmd(UPD, sts=2); b.idle(2); b.l(er=1); b.l(er=1, ea=1, ef=1, arb=3)
    add("seed_on_last_line_arb3", b, "same with index 3", tail=0)
    b = B(v); b.idle(2); b.cmd(INS, flag0=MUBI_T, clen=13, data=[i + 1 for i in range(13)]); b.idle(2); b.ack(); b.idle(2)
    b.cmd(GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack(); b.idle(2)
    add("clen_13", b, "13 data words: word 12 falls outside the 384-bit value")
    b = B(v, reseed_interval=1); pre(b); b.cmd(GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack(); b.idle(2)
    b.cmd(GEN, glen=1); b.idle(2); b.ack(sts=4); b.idle(2); b.cmd(UNI); b.idle(2); b.ack()
    add("reseed_interval_1_no_word", b, "second Generate acknowledged with status 4 and no word")
    b = B(v, reseed_interval=1); pre(b); b.cmd(GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack(); b.idle(2)
    b.cmd(GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack(sts=4); b.idle(2); b.cmd(UNI); b.idle(2); b.ack()
    add("reseed_interval_1_word", b, "second Generate delivers a word: no stream is defined, the word is junk")
    b = B(v); pre(b); b.cmd(UPD); b.idle(2); b.ack(); b.idle(2)
    b.cmd(INS, flag0=MUBI_T); b.idle(2); b.ack(sts=3); b.idle(2)
    b.cmd(GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack(sts=3)
    add("hist_oob_reinstantiate", b, "re-instantiation with the reference material after the reference advanced "
        "(bound B4): bit mode flags hist_oob; the states differ and the data comparison fails")
    b = B(v); pre(b); b.cmd(UPD); b.idle(2); b.ack(); b.idle(2)
    b.cmd(INS, flag0=MUBI_T); b.idle(2); b.ack(sts=3); b.idle(2)
    b.cmd(0xC); b.idle(2); b.ack(sts=3); b.idle(2)
    b.cmd(GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack(sts=3); b.idle(2)
    add("hist_oob_states_meet", b, "after the re-instantiation the scoreboard executes acmd 0xC as an Update, which "
        "the reference ignores: the model repeats the reference history and the real data comparison passes; "
        "bit mode cannot follow (hist_oob), term mode does")
    b = B(v); pre(b); b.cmd(INS, flag0=MUBI_T); b.idle(2); b.ack(sts=3); b.idle(2)
    b.cmd(GEN, glen=0); b.idle(2); b.ack(sts=3); b.idle(2)
    b.cmd(INS, flag0=MUBI_T); b.idle(2); b.ack(sts=3 if v == "eg" else 2); b.idle(2)
    b.cmd(GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack(sts=3); b.idle(2)
    add("third_ins_after_gen0", b, "second Instantiate, Generate glen 0 (earlgrey steps the model, the reference "
        "does not), third identical Instantiate: the model meets the still fresh reference again")
    b = B(v); pre(b, seeded=True); b.cmd(GEN, glen=2); b.idle(2); b.gword(0); b.idle(1); b.word(hdr(GEN, glen=1)); b.idle(1)
    b.gword(1); b.idle(2); b.ack(); b.idle(2); b.gword(0); b.idle(2); b.ack()
    add("gen_header_while_open", b, "a Generate header while the previous Generate is open: the tag then refers to "
        "the new request")
    b = B(v); pre(b, seeded=True); b.cmd(GEN, glen=1); b.idle(2); b.gword(0, fips=0); b.idle(2); b.ack()
    add("fips_wrong", b, "FIPS flag 0 with a FIPS seed")
    b = B(v, fips_force_en=1, fips_force=1); pre(b); b.cmd(GEN, glen=1); b.idle(2); b.gword(0, fips=1); b.idle(2); b.ack()
    add("fips_force", b, "flag0 true, FIPS_FORCE on")
    b = B(v); pre(b); b.cmd(RES); b.idle(2); b.seed(fips=1); b.idle(2); b.ack(); b.idle(2); b.gf = 1
    b.cmd(GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack()
    add("c1_det_ins_seeded_res", b, "deterministic Instantiate, seeded Reseed with a FIPS seed: expected flag 1 (C1)")
    b = B(v); b.idle(2); b.cmd(INS); b.idle(2); b.seed(fips=1); b.idle(1); b.seed(fips=0); b.idle(2); b.ack(); b.idle(2); b.gf = 1
    b.cmd(GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack(); b.idle(2)
    b.cmd(RES); b.idle(4); b.ack(); b.idle(2); b.gf = 0; b.cmd(GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack()
    add("spurious_seed_used_by_reseed", b, "a second seed in the window of the Instantiate is taken by the Reseed "
        "(H10); the reference history ends at the Reseed")
    b = B(v); b.idle(2); b.cmd(INS, flag0=MUBI_T); b.idle(1); b.seed(fips=1); b.idle(2); b.ack(); b.idle(2)
    b.cmd(GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack()
    add("spurious_seed_unused", b, "seed although flag0 is true and no seeded command follows: silent (H10)")
    b = B(v); b.idle(2); b.cmd(INS); b.idle(2); b.seed(fips=1); b.idle(1, arb=2); b.idle(2); b.ack(); b.idle(2)
    b.cmd(GEN, glen=1); b.idle(2); b.gword(7); b.idle(2); b.ack(sts=5); b.idle(2); b.cmd(UNI)
    add("arb_2_blinds", b, "arbiter index 2 at the seed: the instance is blocked for the rest of the trace (H9)")
    b = B(v); b.idle(2); b.cmd(INS, clen=2, er=1, ea=1, ef=1); b.idle(3); b.ack(); b.idle(2); b.gf = 1
    b.cmd(GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack()
    add("seed_on_last_word_line", b, "seed on the line of the last word of a three-word Instantiate")
    b = B(v); b.idle(2); b.word(hdr(INS, clen=1), er=1, ea=1, ef=1); b.idle(1); b.word(7); b.idle(3); b.ack(); b.idle(2); b.gf = 1
    b.cmd(GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack()
    add("seed_on_header_line", b, "seed on the header line, before the last word: queued, used without waiting")
    b = B(v); pre(b, seeded=True); b.cmd(GEN, glen=2); b.idle(2); b.gword(1); b.idle(2); b.gword(0); b.idle(2); b.ack()
    add("words_swapped", b, "blocks 1 and 0 in the wrong order")
    b = B(v); pre(b, seeded=True); b.cmd(GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.gword(1); b.idle(2); b.ack(); b.idle(2)
    b.cmd(GEN, glen=1); b.idle(2); b.gword(0); b.idle(2); b.ack()
    add("surplus_word", b, "glen 1, two words (H1)")
    b = B(v); pre(b, seeded=True); b.cmd(GEN, glen=2); b.idle(2); b.gword(0); b.idle(6)
    add("gen_incomplete_at_eot", b, "one of two words, no acknowledgement, end of trace (H7)")
    # ---- order inside one line (FIDELITY.md Section 2.3)
    b = B(v); pre(b); b.cmd(GEN, glen=2); b.idle(2); b.gword(0); b.idle(1); b.l(er=1)
    b.l(ack=1, sts=5, er=1, ea=1, ef=1); b.idle(1, arb=3); b.idle(2)
    add("order_ack_close_and_arb3", b, "a Generate closes at the acknowledgement (failing status) on the line of a "
        "seed with index 3: the item is written, the seed report comes before its status comparison")
    b = B(v); pre(b); b.cmd(GEN, glen=1); b.idle(2); b.l(er=1); b.l(gv=1, gr=1, tag=0, er=1, ea=1, ef=1)
    b.idle(1, arb=3); b.idle(2)
    add("order_rise_close_and_arb3", b, "a Generate closes at its last rising edge on the line of a seed with "
        "index 3: the item is compared before the seed report")
    b = B(v); pre(b); b.cmd(GEN, glen=2); b.idle(2); b.gword(0); b.idle(1); b.cmd(UPD); b.idle(1)
    b.word(hdr(UNI), ack=1); b.idle(3)
    add("order_close_queued_and_new_word", b, "acknowledgement closes a Generate (missing word); one command queued "
        "earlier, one command word on the same line: the queued item is written, the new one is not")
    b = B(v); pre(b); b.cmd(GEN, glen=1); b.idle(2); b.cmd(UPD); b.idle(1); b.word(hdr(UNI), gv=1, gr=1, tag=0); b.idle(3)
    add("order_close_ok_queued_and_new_word", b, "same without a failure: three items on one line")
    b = B(v); pre(b); b.cmd(GEN, glen=1); b.idle(2); b.word(hdr(UPD), gv=1, gr=1, tag=0, sts=3); b.idle(3)
    add("order_rise_close_new_word_bad_status", b, "the Generate item fails the status comparison before the item of "
        "the command word of the same line is written")
    b = B(v); b.idle(2); b.cmd(INS); b.idle(1); b.cmd(GEN, glen=1); b.idle(2); b.l(er=1)
    b.word(hdr(UNI), gv=1, gr=1, tag=7, er=1, ea=1, ef=0); b.idle(3)
    add("order_blocked_close_seed_word", b, "scoreboard in the seed wait; Generate close, seed and command word on one "
        "line: all items are written before the scoreboard resumes")
    b = B(v); pre(b); b.cmd(GEN, glen=2); b.idle(2); b.gword(0); b.idle(1); b.word(hdr(UPD, clen=1)); b.idle(1)
    b.word(7, ack=1); b.idle(3)
    add("order_last_word_on_close_line", b, "the last word of a queued two-word command arrives on the closing line")
    b = B(v); pre(b); b.cmd(GEN, glen=1); b.idle(2); b.cmd(GEN, glen=1); b.idle(1); b.l(gv=1, gr=1, tag=0, ack=1)
    b.idle(2); b.l(gv=1, gr=1, tag=0); b.idle(2); b.ack(); b.idle(2)
    add("queued_gen_does_not_see_same_line_ack", b, "a queued Generate opened on the closing line of the previous one "
        "does not see the acknowledgement of that line")
    # ---- line 0
    b = B(v); b.cmd(INS, flag0=MUBI_T); b.idle(2); b.ack(); b.idle(1); b.cmd(GEN, glen=1); b.gword(0); b.idle(2); b.ack()
    add("command_on_line_0", b, "command word on line 0; a word rising on the line after the Generate header")
    b = B(v); b.l(er=1, ea=1, ef=1); b.cmd(INS); b.idle(3); b.ack(); b.idle(2); b.gf = 1
    b.cmd(GEN, glen=1); b.idle(2); b.gword(7); b.idle(2); b.ack()
    add("seed_on_line_0", b, "seed handshake on line 0, before any command: queued and used; no reference seed")
    b = B(v); b.idle(2); b.seed(fips=1, lead=1); b.idle(1); b.cmd(INS); b.idle(3); b.ack(); b.idle(2); b.gf = 1
    b.cmd(GEN, glen=1); b.idle(2); b.gword(7); b.idle(2); b.ack(); b.idle(2); b.cmd(UNI); b.idle(2); b.ack()
    add("d1_seed_before_header", b, "AUDIT_01 D1: seed handshake before the Instantiate header. The word is tag 7 "
        "(no reference stream); the port rejects and raises tag_oob; with the scoreboard's own block on the bus "
        "(replay_diff class scb_data) the real classes accept")
    b = B(v); b.idle(2); b.cmd(GEN, glen=1); b.idle(2); b.gword(7); b.idle(2); b.ack(); b.idle(2)
    add("tag_oob_generate_first", b, "Generate on the uninstantiated instance: the prediction comes from the zero "
        "state and has no tag (tag_oob)")
    b = B(v); pre(b, seeded=True); b.cmd(GEN, glen=1); b.idle(2); b.gword(0, ack=1); b.idle(3); b.cmd(UNI); b.idle(2); b.ack()
    add("order_dep_ack_with_last_rise", b, "acknowledgement on the line of the glen-th rising edge: order_dep")
    return D
