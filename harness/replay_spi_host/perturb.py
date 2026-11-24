"""Structure of an SPI Host trace and the perturbation classes of the validation
(harness/replay_spi_host/README.md Section 6.3).

A perturbation takes a trace recorded from the unmodified RTL and returns a trace that differs in
one aspect of the pin behaviour, or None when the class does not apply to the trace.

Line arithmetic. Pins and status columns of a line form one record. When lines are inserted or
deleted, the records behind the edit move. Register-side events are treated as follows: T and C
(issued by the environment) keep their line; R and E (which follow the design: a read is issued
after a word is available, the test ends after the bus is idle) move with the records.
"""
from __future__ import annotations
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "rtl_harness/spi_host"))
import strace as T  # noqa: E402


class Txn:
    """One CSB assertion: f = line of the falling edge, r = line of the rising edge, edges = lines
    with an SCK edge in [f, r], samp = sampling edges (monitor's edge choice), drive = the others."""

    def __init__(self, tr, f, r):
        L, c = tr.lines, tr.cfg
        self.f, self.r = f, r
        self.edges = [i for i in range(f, r + 1) if i > 0 and L[i][T.SCK] != L[i - 1][T.SCK]]
        pos = c["cpol"] == c["cpha"]   # spi_agent_cfg::wait_sck_edge(SamplingEdge)
        self.samp = [i for i in self.edges if (L[i][T.SCK] == 1) == pos]
        if c["cpha"] and self.samp and self.edges and self.samp[0] == self.edges[0]:
            pass
        self.drive = [i for i in self.edges if i not in self.samp]


def txns(tr):
    L = tr.lines
    out, f = [], None
    for i in range(1, len(L)):
        if L[i][T.CSB] == 0 and L[i - 1][T.CSB] == 1:
            f = i
        if L[i][T.CSB] == 1 and L[i - 1][T.CSB] == 0 and f is not None:
            out.append(Txn(tr, f, i)); f = None
    return out


def _rebuild(tr, recs, shift):
    """recs: new list of 8-field records; shift(old_line) -> new line for R / E events (None = drop)."""
    ev = [None] * len(recs)
    for i, l in enumerate(tr.lines):
        e = l[T.EVENT]
        if e is None:
            continue
        j = i if e[0] in "TC" else shift(i)
        if j is None or j >= len(recs) or j < 0 or ev[j] is not None:
            return None
        ev[j] = e
    return T.Trace(dict(tr.cfg), [tuple(r) + (e,) for r, e in zip(recs, ev)])


def insert_dup(tr, i, k=1):
    """Hold the record of line i for k further lines."""
    recs = [l[:8] for l in tr.lines]
    recs = recs[:i + 1] + [recs[i]] * k + recs[i + 1:]
    return _rebuild(tr, recs, lambda j: j + k if j > i else j)


def delete(tr, i, k=1):
    """Remove the records of lines i .. i+k-1."""
    recs = [l[:8] for l in tr.lines]
    recs = recs[:i] + recs[i + k:]
    out = _rebuild(tr, recs, lambda j: j - k if j >= i + k else (j if j < i else None))
    if out is None:
        return None
    # keep the length (the tail is idle): repeat the last record
    last = out.lines[-1][:8]
    while len(out.lines) < len(tr.lines):
        out.lines.append(last + (None,))
    return out


def _set(l, **kw):
    l = list(l)
    for k, v in kw.items():
        l[getattr(T, k.upper())] = v
    return tuple(l)


def _rewire(l):
    """Recompute sd_i from sd_o, sd_en under W1/W2 (line 1 keeps the device level when not driven)."""
    sd_i = 0
    for b in range(4):
        if (l[T.SD_EN] >> b) & 1:
            v = (l[T.SD_O] >> b) & 1
        elif b == 1:
            v = (l[T.SD_I] >> 1) & 1
        else:
            v = 1
        sd_i |= v << b
    return _set(l, sd_i=sd_i)


# ---------------------------------------------------------------------------------------------
# Perturbation classes. `which` selects the transaction (default: the first).

def data_bit_flip(tr, which=0):
    """sd_o[0] inverted for one whole bit period in the middle of the transaction."""
    x = txns(tr)[which]
    s = x.samp[len(x.samp) // 2]
    prev = max([e for e in x.edges if e < s], default=x.f)
    nxt = min([e for e in x.edges if e > s], default=x.r)
    out = tr.copy()
    for i in range(prev, nxt):
        out.lines[i] = _rewire(_set(out.lines[i], sd_o=out.lines[i][T.SD_O] ^ 1))
    return out


def rx_bit_flip(tr, which=0):
    """Device level on sd_i[1] inverted for one whole bit period of a Bidir command (the R data stay
    the design's: the design reports a byte the device did not send)."""
    x = txns(tr)[which]
    cmds = [e for _, e in tr.events("C")]
    if which >= len(cmds) or cmds[which][2] != 3:      # applies to a Bidir command only
        return None
    if any((tr.lines[i][T.SD_EN] >> 1) & 1 for i in range(x.f, x.r)):
        return None
    s = x.samp[len(x.samp) // 2]
    prev = max([e for e in x.edges if e < s], default=x.f)
    nxt = min([e for e in x.edges if e > s], default=x.r)
    out = tr.copy()
    for i in range(prev, nxt):
        out.lines[i] = _set(out.lines[i], sd_i=out.lines[i][T.SD_I] ^ 2)
    return out


def sck_stretch(tr, which=0):
    """One half period of SCK is one line longer (the line of a middle sampling edge is held)."""
    x = txns(tr)[which]
    return insert_dup(tr, x.samp[len(x.samp) // 2], 1)


def sck_period_x2(tr, which=0):
    """Every line from the first to the last SCK edge of the transaction is held for a second line:
    the SCK period is twice the configured one."""
    x = txns(tr)[which]
    out = tr
    for i in range(x.edges[-1] - 1, x.edges[0] - 1, -1):
        out = insert_dup(out, i, 1)
        if out is None:
            return None
    return out


def lead_short(tr, which=0):
    """Lead time reduced to one line (first SCK edge one line after the falling edge of CSB)."""
    x = txns(tr)[which]
    k = x.edges[0] - x.f - 1
    return delete(tr, x.f + 1, k) if k > 0 else None


def lead_long(tr, which=0, k=1):
    x = txns(tr)[which]
    return insert_dup(tr, x.f, k)


def trail_short(tr, which=0):
    """Trail time reduced to one line (CSB rises one line after the last SCK edge)."""
    x = txns(tr)[which]
    k = x.r - x.edges[-1] - 1
    return delete(tr, x.edges[-1] + 1, k) if k > 0 else None


def trail_long(tr, which=0, k=1):
    x = txns(tr)[which]
    return insert_dup(tr, x.r - 1, k)


def idle_short(tr, k=1):
    """CSB high time between two back-to-back commands reduced by k lines. Applies when the trace
    has two transactions with the minimum idle time (csnidle+1)(clkdiv+1) lines between them."""
    xs = txns(tr)
    if len(xs) < 2:
        return None
    idle = xs[1].f - xs[0].r
    if idle != (tr.cfg["csnidle"] + 1) * (tr.cfg["clkdiv"] + 1) or idle - k < 1:
        return None
    return delete(tr, xs[0].r, k)


def sck_inverted(tr):
    """SCK inverted on every line (the design idles at the wrong level and pulses the wrong way)."""
    out = tr.copy()
    out.lines = [_set(l, sck=1 - l[T.SCK]) for l in out.lines]
    return out


def sck_idle_level(tr):
    """SCK at the wrong level while CSB is high, except on the lines adjacent to a line with CSB
    low (so that no SCK edge coincides with a CSB edge)."""
    out = tr.copy()
    L = tr.lines
    n = len(L)
    for i in range(n):
        if L[i][T.CSB] == 1 and (i == 0 or L[i - 1][T.CSB] == 1) and (i + 1 >= n or L[i + 1][T.CSB] == 1) \
           and (i < 2 or L[i - 2][T.CSB] == 1) and (i + 2 >= n or L[i + 2][T.CSB] == 1):
            out.lines[i] = _set(L[i], sck=1 - L[i][T.SCK])
    return out if out.lines != tr.lines else None


def late_launch(tr, which=0, d=1):
    """sd_o[0] takes every value d lines later than in the recording, while CSB is low."""
    x = txns(tr)[which]
    out = tr.copy()
    for i in range(x.f + d, x.r):
        b = tr.lines[i - d][T.SD_O] & 1
        out.lines[i] = _rewire(_set(out.lines[i], sd_o=(out.lines[i][T.SD_O] & 0xe) | b))
    return out if out.lines != tr.lines else None


def oe_off_on_ones(tr, which=0):
    """sd_en[0] = 0 on every line of the transaction on which sd_o[0] = 1 (the pull-up supplies the
    level)."""
    x = txns(tr)[which]
    out = tr.copy()
    for i in range(x.f, x.r):
        if out.lines[i][T.SD_O] & 1:
            out.lines[i] = _rewire(_set(out.lines[i], sd_en=out.lines[i][T.SD_EN] & 0xe))
    return out if out.lines != tr.lines else None


def oe_off(tr, which=0):
    """sd_en[0] = 0 during the whole transaction."""
    x = txns(tr)[which]
    out = tr.copy()
    for i in range(x.f, x.r):
        out.lines[i] = _rewire(_set(out.lines[i], sd_en=out.lines[i][T.SD_EN] & 0xe))
    return out if out.lines != tr.lines else None


CLASSES = {
    "data_bit_flip": data_bit_flip,
    "rx_bit_flip": rx_bit_flip,
    "sck_stretch": sck_stretch,
    "sck_period_x2": sck_period_x2,
    "lead_short": lead_short,
    "lead_long_1": lambda tr: lead_long(tr, k=1),
    "lead_long_12": lambda tr: lead_long(tr, k=12),
    "trail_short": trail_short,
    "trail_long_1": lambda tr: trail_long(tr, k=1),
    "trail_long_4": lambda tr: trail_long(tr, k=4),
    "idle_short_1": lambda tr: idle_short(tr, 1),
    "sck_inverted": sck_inverted,
    "sck_idle_level": sck_idle_level,
    "late_launch_1": lambda tr: late_launch(tr, d=1),
    "late_launch_half": lambda tr: late_launch(tr, d=tr.cfg["clkdiv"] + 1),
    "oe_off_on_ones": oe_off_on_ones,
    "oe_off": oe_off,
}
