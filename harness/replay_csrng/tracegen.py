"""Hand-written and perturbed CSRNG traces (tag level or concrete) for the replay engine.

Builder: a line-by-line script of pin events. Generated words are given as tags; replay.py
concretises them with the real model. Perturbations (PERTURB): functions Trace -> Trace or None
on concrete traces from the RTL harness; None means "the class does not apply to this trace".
"""
from __future__ import annotations
import ctrace as T

MUBI_T, MUBI_F = 0x6, 0x9


def hdr(acmd, clen=0, flag0=MUBI_F, glen=0):
    return (glen << 12) | (flag0 << 8) | (clen << 4) | acmd


class Builder:
    def __init__(self, version="master", **cfg):
        self.cfg = dict(T.CFG_DEFAULT, version=version, **cfg)
        self.lines = []
        self.sts = 0      # value on the csrng_rsp_sts pin (a register in the RTL)
        self.gf = 0       # value on the genbits_fips pin
        self.gr = 1       # genbits_ready level on lines that do not say otherwise
        self.rr = 1       # csrng_req_ready level on lines without a command word

    def _l(self, **kw):
        l = T.Line(rr=self.rr, sts=self.sts, gf=self.gf, gr=self.gr)
        for k, v in kw.items():
            setattr(l, k, v)
        self.lines.append(l)
        return len(self.lines) - 1

    def idle(self, n=1, **kw):
        for _ in range(n):
            self._l(**kw)
        return self

    def word(self, bus, wait=0, **kw):
        """One command word: `wait` lines valid without ready, then valid and ready."""
        for _ in range(wait):
            self._l(rv=1, rr=0, bus=bus)
        return self._l(rv=1, rr=1, bus=bus, **kw)

    def cmd(self, acmd, clen=0, flag0=MUBI_F, glen=0, data=None, wait=0, **kw):
        """Header and clen data words on consecutive lines. Returns the line of the last word."""
        data = list(data) if data is not None else [0x1000_0001 * (i + 1) & 0xFFFFFFFF for i in range(clen)]
        i = self.word(hdr(acmd, clen, flag0, glen), wait, **({} if data else kw))
        for k, d in enumerate(data):
            i = self.word(d, wait, **(kw if k == len(data) - 1 else {}))
        return i

    def ack(self, sts=0, hold=True, **kw):
        """One acknowledgement line. hold: the status pin keeps the value afterwards."""
        i = self._l(ack=1, **dict(kw, sts=sts))
        if hold:
            self.sts = sts
        return i

    def seed(self, fips=1, lead=1, es=None, arb=0, **kw):
        """es_req for `lead` lines, then es_req and es_ack. Returns the handshake line."""
        for _ in range(lead):
            self._l(er=1, arb=arb)
        return self._l(er=1, ea=1, ef=fips, es=es, arb=arb, **kw)

    def gword(self, tag, fips=None, wait=0, gb=None, **kw):
        """One generated word: `wait` lines valid without ready, then valid and ready.
        Returns the handshake line."""
        fips = self.gf if fips is None else fips
        for _ in range(wait):
            self._l(gv=1, gr=0, tag=tag, gf=fips, gb=gb)
        i = self._l(gv=1, gr=1, tag=tag, gf=fips, gb=gb, **kw)
        return i

    def build(self, tail=3):
        self.idle(tail)
        for l in self.lines:
            l.eot = 0
        self.lines[-1].eot = 1
        return T.Trace(dict(self.cfg), [l.copy() for l in self.lines], [], True)


def legal_stream(version="master", glens=(1, 2), seeded=True, fips=1, gap=3, tail=3, **cfg):
    """Instantiate, one Generate per entry of glens, Uninstantiate; every word with its tag."""
    b = Builder(version, **cfg)
    b.idle(2)
    b.cmd(T.INS, flag0=MUBI_F if seeded else MUBI_T)
    if seeded:
        b.idle(2); b.seed(fips=fips)
    b.gf = 0
    b.idle(gap); b.ack(); b.idle(gap)
    ff = cfg.get("fips_force_en", 0) and cfg.get("fips_force", 0)
    gf = 1 if ((seeded and fips) or ff) else 0
    for g in glens:
        b.cmd(T.GEN, glen=g)
        b.idle(gap)
        for k in range(g):
            b.gf = gf
            b.gword(k)
            b.idle(2)
        b.ack(); b.idle(gap)
    b.cmd(T.UNI)
    b.idle(gap); b.ack()
    return b.build(tail)


# ------------------------------------------------------------------------------------------------
# Perturbations of concrete (RTL) traces.
def _cmds(tr):
    return T.commands(tr)


def _insert(tr, at, new_lines):
    out = tr.copy()
    out.lines[at:at] = new_lines
    return out


def _idle_like(l):
    """An idle line that keeps the persistent pins (status, FIPS flag, ready levels, arb)."""
    return T.Line(rr=l.rr if not l.rv else 0, sts=l.sts, gr=l.gr, gf=l.gf, arb=l.arb)


def _gens(tr, min_glen=1):
    return [c for c in _cmds(tr) if c.acmd == T.GEN and c.glen >= min_glen and c.ack_line is not None
            and len(c.gb_lines) == c.glen]


def _word_lines(tr, hs_line):
    """Lines on which the word transferred on hs_line is valid."""
    i = hs_line
    while i > 0 and tr.lines[i - 1].gv and not tr.lines[i - 1].gr:
        i -= 1
    return list(range(i, hs_line + 1))


def p_bit_flip(tr):
    g = _gens(tr)
    if not g: return None
    out = tr.copy()
    for i in _word_lines(tr, g[-1].gb_lines[-1]):
        out.lines[i].gb ^= 1 << 77
    return out


def p_surplus_word(tr):
    """One additional word (valid and ready, one line) between the last word and the
    acknowledgement of a Generate; its data is a copy of the last word."""
    g = _gens(tr)
    if not g: return None
    c = g[0]
    a = c.ack_line
    src = tr.lines[c.gb_lines[-1]]
    base = _idle_like(tr.lines[a - 1])
    w = base.copy(); w.gv, w.gr, w.gb, w.gf = 1, 1, src.gb, src.gf
    return _insert(tr, a, [base.copy(), w, base.copy()])


def p_surplus_word_next(tr):
    """As p_surplus_word, with a word that differs from every word of the request."""
    out = p_surplus_word(tr)
    if out is None: return None
    for l in out.lines:
        pass
    g = _gens(tr)[0]
    i = g.ack_line + 1
    out.lines[i].gb = T.junk_word(i, set())
    return out


def p_word_missing(tr):
    """The last word of a Generate with glen >= 2 never appears."""
    g = _gens(tr, 2)
    if not g: return None
    out = tr.copy()
    for i in _word_lines(tr, g[0].gb_lines[-1]):
        out.lines[i].gv, out.lines[i].gb = 0, None
    return out


def p_ack_missing_last(tr):
    """The acknowledgement of the last command never arrives."""
    c = [c for c in _cmds(tr) if c.ack_line is not None]
    if not c: return None
    out = tr.copy()
    out.lines[c[-1].ack_line].ack = 0
    return out


def p_cmd_without_ack(tr):
    """The acknowledgement of a command in the middle is removed; the following commands are
    kept (the requester continues without it: outside what the sequence does)."""
    c = [c for c in _cmds(tr) if c.ack_line is not None]
    if len(c) < 3: return None
    out = tr.copy()
    out.lines[c[1].ack_line].ack = 0
    return out


def p_ack_duplicated(tr):
    """A second acknowledgement pulse two lines after the first (command in the middle)."""
    c = [c for c in _cmds(tr) if c.ack_line is not None]
    if len(c) < 2: return None
    a = c[len(c) // 2].ack_line
    base = _idle_like(tr.lines[a + 1])
    base.rr = tr.lines[a].rr
    second = tr.lines[a].copy()
    return _insert(tr, a + 1, [base, second])


def p_ack_widened(tr):
    c = [c for c in _cmds(tr) if c.ack_line is not None]
    if len(c) < 2: return None
    a = c[len(c) // 2].ack_line
    return _insert(tr, a + 1, [tr.lines[a].copy()])


def p_sts_wrong_at_ack(tr, which=None):
    """Status 1 on the acknowledgement line only (command in the middle); 0 before and after."""
    c = [c for c in _cmds(tr) if c.ack_line is not None]
    if len(c) < 2: return None
    out = tr.copy()
    out.lines[c[(len(c) // 2) if which is None else which].ack_line].sts = 1
    return out


def p_sts_wrong_held(tr):
    """Status 1 from an acknowledgement line until the line before the next acknowledgement
    (what a status register holding a wrong value shows)."""
    c = [c for c in _cmds(tr) if c.ack_line is not None]
    if len(c) < 3: return None
    k = len(c) // 2 if len(c) // 2 + 1 < len(c) else len(c) - 2
    out = tr.copy()
    for i in range(c[k].ack_line, c[k + 1].ack_line):
        out.lines[i].sts = 1
    return out


def p_sts_outside_ack_sampled(tr):
    """Status 1 on the line of the last command word of a non-Generate command (the monitor's
    sampling line) and nowhere else; every acknowledgement line carries 0."""
    c = [c for c in _cmds(tr) if c.acmd != T.GEN and c.last_line is not None and c.hdr_line > 0]
    c = [x for x in c if not tr.lines[x.last_line].ack]
    if len(c) < 2: return None
    out = tr.copy()
    out.lines[c[1].last_line].sts = 1
    return out


def p_sts_outside_ack_unsampled(tr):
    """Status 1 on one idle line that is neither an acknowledgement line nor a sampling line."""
    cs = _cmds(tr)
    c = [c for c in cs if c.ack_line is not None and c.acmd != T.GEN]
    if not c: return None
    i = c[0].ack_line - 2
    if i <= c[0].last_line: return None
    out = tr.copy()
    out.lines[i].sts = 1
    return out


def _waiting_word(tr):
    for c in _gens(tr):
        for h in c.gb_lines:
            w = _word_lines(tr, h)
            if len(w) >= 2:
                return w
    return None


def _stretch_word(tr):
    """If no word waits for ready, make one wait: copy its line once with genbits_ready = 0."""
    g = _gens(tr)
    if not g: return None, None
    h = g[0].gb_lines[0]
    first = tr.lines[h].copy(); first.gr = 0
    out = _insert(tr, h, [first])
    return out, [h, h + 1]


def p_data_change_late(tr):
    """While valid waits for ready the bus changes: first valid line correct, handshake line wrong."""
    w = _waiting_word(tr)
    out = tr.copy()
    if w is None:
        out, w = _stretch_word(tr)
        if out is None: return None
    for i in w[1:]:
        out.lines[i].gb ^= 1 << 5
    return out


def p_data_change_early(tr):
    """While valid waits for ready the bus changes: first valid line wrong, handshake line correct."""
    w = _waiting_word(tr)
    out = tr.copy()
    if w is None:
        out, w = _stretch_word(tr)
        if out is None: return None
    out.lines[w[0]].gb ^= 1 << 5
    return out


def p_fips_change_late(tr):
    w = _waiting_word(tr)
    out = tr.copy()
    if w is None:
        out, w = _stretch_word(tr)
        if out is None: return None
    for i in w[1:]:
        out.lines[i].gf ^= 1
    return out


def p_fips_change_early(tr):
    w = _waiting_word(tr)
    out = tr.copy()
    if w is None:
        out, w = _stretch_word(tr)
        if out is None: return None
    out.lines[w[0]].gf ^= 1
    return out


def p_fips_wrong(tr):
    """genbits_fips inverted on every line of one word."""
    g = _gens(tr)
    if not g: return None
    out = tr.copy()
    for i in _word_lines(tr, g[-1].gb_lines[0]):
        out.lines[i].gf ^= 1
    return out


def p_cmds_swapped(tr):
    """The command words of two adjacent commands with equal clen are exchanged on the bus; every
    design output keeps its place."""
    cs = [c for c in _cmds(tr) if c.last_line is not None]
    for a, b in zip(cs, cs[1:]):
        if a.clen == b.clen and (a.acmd, a.glen, a.data) != (b.acmd, b.glen, b.data) and \
           a.acmd != T.INS and not a.seeded and not b.seeded:
            la = [i for i in range(a.hdr_line, a.last_line + 1) if tr.lines[i].rv and tr.lines[i].rr]
            lb = [i for i in range(b.hdr_line, b.last_line + 1) if tr.lines[i].rv and tr.lines[i].rr]
            out = tr.copy()
            for i, j in zip(la, lb):
                va, vb = tr.lines[i].bus, tr.lines[j].bus
                for x in range(len(out.lines)):
                    pass
                # the bus value is held while valid waits for ready: rewrite the whole valid run
                for (h, v) in ((i, vb), (j, va)):
                    k = h
                    while k >= 0 and out.lines[k].rv and (k == h or not out.lines[k].rr):
                        out.lines[k].bus = v
                        k -= 1
            return out
    return None


PERTURB = [
    ("bit_flip", p_bit_flip, "one bit of one generated word flipped"),
    ("surplus_word_copy", p_surplus_word, "one surplus word before the acknowledgement (copy of the last word)"),
    ("surplus_word_other", p_surplus_word_next, "one surplus word before the acknowledgement (different data)"),
    ("word_missing", p_word_missing, "last word of a Generate with glen >= 2 missing"),
    ("ack_missing_last", p_ack_missing_last, "acknowledgement of the last command missing"),
    ("ack_duplicated", p_ack_duplicated, "acknowledgement pulse duplicated"),
    ("ack_widened", p_ack_widened, "acknowledgement two cycles wide"),
    ("sts_wrong_at_ack", p_sts_wrong_at_ack, "status 1 on one acknowledgement line only"),
    ("sts_wrong_held", p_sts_wrong_held, "status 1 from one acknowledgement until the next"),
    ("sts_outside_ack_sampled", p_sts_outside_ack_sampled, "status 1 only on the last-word line of a later command"),
    ("sts_outside_ack_unsampled", p_sts_outside_ack_unsampled, "status 1 on one idle line"),
    ("data_change_late", p_data_change_late, "genbits_bus changes while valid waits (first line correct)"),
    ("data_change_early", p_data_change_early, "genbits_bus changes while valid waits (first line wrong)"),
    ("fips_change_late", p_fips_change_late, "genbits_fips changes while valid waits (first line correct)"),
    ("fips_change_early", p_fips_change_early, "genbits_fips changes while valid waits (first line wrong)"),
    ("fips_wrong", p_fips_wrong, "genbits_fips inverted for one word"),
    ("cmd_without_ack", p_cmd_without_ack, "acknowledgement of a middle command missing, stream continues"),
    ("cmds_swapped", p_cmds_swapped, "two adjacent commands exchanged on the command bus"),
]
