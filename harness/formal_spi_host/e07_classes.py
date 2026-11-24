"""Directed deviation classes of experiment E07, applied to recordings of the unmodified RTL.

The seventeen classes of harness/replay_spi_host/perturb.py are used unchanged (imported).  The
classes below add the candidates of harness/spi_host/HYPOTHESES.md that the replay validation did
not exercise (H-3 fast clock, H-6, H-7, H-10) and the output enables of sd[3:1].  Each function
returns a strace.Trace or None when the class does not apply.
"""
from __future__ import annotations
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "harness/replay_spi_host"))
import perturb as P   # noqa: E402
T = P.T


def _H(tr):
    return tr.cfg["clkdiv"] + 1


def sck_fast(tr, which=0):
    """CLKDIV = 1 only: every SCK phase between the first and the last edge lasts one line instead
    of two (the second line of each phase is removed).  sd_o[0] keeps its alignment with the edges."""
    if tr.cfg["clkdiv"] != 1:
        return None
    x = P.txns(tr)[which]
    out = tr
    for e in reversed(x.edges[:-1]):
        out = P.delete(out, e + 1, 1)
        if out is None:
            return None
    return out


def extra_byte(tr, which=0):
    """Sixteen further SCK edges (one byte) before the trail: the lines of the last byte are
    repeated after the last edge."""
    x = P.txns(tr)[which]
    h, last = _H(tr), x.edges[-1]
    start = last - 16 * h + 1
    if len(x.edges) < 16 or start <= x.f:
        return None
    recs = [l[:8] for l in tr.lines]
    block = recs[start:last + 1]
    recs = recs[:last + 1] + block + recs[last + 1:]
    k = len(block)
    return P._rebuild(tr, recs, lambda j: j + k if j > last else j)


def csb_gap(tr, which=0):
    """LEN >= 1: csb is high for (CSNIDLE+1)(CLKDIV+1) lines between the first and the second byte.
    The high interval lies inside a lengthened SCK phase; no SCK edge is on the line of a csb edge."""
    x = P.txns(tr)[which]
    if len(x.edges) < 32:
        return None
    g = (tr.cfg["csnidle"] + 1) * _H(tr)
    e = x.edges[15]
    out = P.insert_dup(tr, e, g + 2)
    if out is None:
        return None
    for i in range(e + 2, e + 2 + g):
        out.lines[i] = P._set(out.lines[i], csb=1)
    return out


def active0(tr):
    """STATUS.ACTIVE reads 0 on every line."""
    out = tr.copy()
    out.lines = [P._set(l, active=0) for l in out.lines]
    return out if out.lines != tr.lines else None


def active_early(tr):
    """STATUS.ACTIVE reads 1 on line 0 (before the first COMMAND write).  The stall columns are
    never changed by a class of this file (checker_models/spi_host/AUDIT_01.md, correction P1)."""
    out = tr.copy()
    out.lines[0] = P._set(out.lines[0], active=1)
    return out


def oe_sd32_on(tr, which=0):
    """sd_en[3:2] = 11 while csb is low (the IP drives sd[3:2] in a Standard-mode segment)."""
    x = P.txns(tr)[which]
    out = tr.copy()
    for i in range(x.f, x.r):
        out.lines[i] = P._rewire(P._set(out.lines[i], sd_en=out.lines[i][T.SD_EN] | 0xc))
    return out


def oe_sd1_on(tr, which=0):
    """TX-only command: sd_en[1] = 1 while csb is low (the IP drives its data input line)."""
    cmds = [e for _, e in tr.events("C")]
    if cmds[which][2] != 2:
        return None
    x = P.txns(tr)[which]
    out = tr.copy()
    for i in range(x.f, x.r):
        out.lines[i] = P._rewire(P._set(out.lines[i], sd_en=out.lines[i][T.SD_EN] | 0x2))
    return out


CLASSES = dict(P.CLASSES)
CLASSES.update({
    "sck_fast": sck_fast,
    "extra_byte": extra_byte,
    "csb_gap": csb_gap,
    "active0": active0,
    "active_early": active_early,
    "oe_sd32_on": oe_sd32_on,
    "oe_sd1_on": oe_sd1_on,
    "trail_short_2nd": lambda tr: P.trail_short(tr, 1) if len(P.txns(tr)) > 1 else None,
    "lead_short_2nd": lambda tr: P.lead_short(tr, 1) if len(P.txns(tr)) > 1 else None,
    "sck_stretch_2nd": lambda tr: P.sck_stretch(tr, 1) if len(P.txns(tr)) > 1 else None,
    "oe_off_on_ones_2nd": lambda tr: P.oe_off_on_ones(tr, 1) if len(P.txns(tr)) > 1 else None,
})
