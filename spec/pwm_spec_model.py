#!/usr/bin/env python3
"""Independent, documentation-derived reference model of one OpenTitan PWM channel.

Derived ONLY from doc/theory_of_operation.md, doc/programmers_guide.md, README.md and
data/pwm.hjson (see spec/requirements.md for the REQ-xx numbering and spec/ambiguities.md for
every choice the documentation does not force).  No RTL / DV sources were consulted.

Cycle convention (shared with spec/pwm_spec_oracle.sv and the harness):
  * cycle 0 is the first core-clock cycle with rst_n == 1;
  * cntr_en (already-synchronised CFG.CNTR_EN) is 0 for t < E and 1 for t >= E,
    where E = cntr_en_cycle;
  * configuration is constant and already in effect at cycle E.

expected_waveform() returns, per cycle, the value the pin must have, or None (don't care).
"""
from __future__ import annotations

import random
import sys

# Defaults of the ambiguity knobs. Names and meanings match the SV oracle's parameters
# (LAT == LAT_MIN == LAT_MAX for the Python model).
DEFAULTS = dict(
    LAT=2,                # A-03: cycles from first cntr_en=1 cycle to the pin showing beat 0
                          #       (1 counter-start clock [REQ-04] + 1 pwm_out register [REQ-05])
    FALL_MODE=0,          # A-06: 0 = fall at MSB(PD)+MSB(duty); 1 = fall at MSB(PD+duty)
    WRAP_MODE=0,          # A-07: 0 = level comparator with current duty; 1 = don't care where the
                          #       "duty of the cycle in which the pulse started" reading differs
    HB_EQ_MODE=0,         # A-09: heartbeat with A==B: 0 literal (A, A+s, A, ...), 1 constant A,
                          #       2 don't care
    BLINK_START_DELAY=0,  # A-08: extra pulse cycles at A before the blink/heartbeat sequence
    CHECK_IDLE=1,         # A-10: check pin==0 before the counter runs when INVERT==0
    CHECK_IDLE_INV=1,     # A-10: check pin==1 for E+1 <= t < E+LAT when INVERT==1
    EN_LAT=1,             # A-19: cycles from PWM_EN.EN_0.q to the pin (pwm_out register)
    EN_CHANGE_DC=1,       # A-20: after an EN change while running, don't care until next rise
    CHECK_START_CNTR=0,   # A-12: REQ-25 start_cntr must imply cntr_en
)

M16 = 0xFFFF


def _cfg(cfg: dict) -> dict:
    p = dict(DEFAULTS)
    p.update(cfg)
    for k in ("clk_div", "dc_resn", "en", "invert", "phase_delay", "blink_en", "htbt_en",
              "dc_a", "dc_b", "blink_x", "blink_y"):
        p.setdefault(k, 0)
    return p


# ----------------------------------------------------------------------------------------------
# Phase counter (REQ-01..REQ-04)
# ----------------------------------------------------------------------------------------------
def phase_ctr(cfg: dict, t: int, cntr_en_cycle: int, start_lat: int = 1) -> int | None:
    """16-bit phase counter value during cycle t (None before it starts)."""
    p = _cfg(cfg)
    k = t - cntr_en_cycle - start_lat
    if k < 0:
        return None
    beat = k // (p["clk_div"] + 1)
    inc = 1 << (15 - p["dc_resn"])
    return (beat * inc) & M16


# ----------------------------------------------------------------------------------------------
# Duty-cycle source (REQ-15..REQ-23)
# ----------------------------------------------------------------------------------------------
def _ceil_div(a: int, b: int) -> int:
    return -(-a // b)


def hb_unsat(p: dict, m: int) -> int:
    """Unsaturated heartbeat duty for sequence pulse index m >= 0 (lattice A +/- k*s)."""
    a, b, x, s = p["dc_a"], p["dc_b"], p["blink_x"], p["blink_y"] + 1
    up = b >= a                                    # A==B treated as "up" (literal reading)
    big_k = max(1, _ceil_div(abs(b - a), s))       # first k>=1 with A+k*s >= B (or <= B)
    i = m // (x + 1)                               # REQ-17: each point held X+1 pulses
    j = i % (2 * big_k)                            # REQ-19/20: 0..K..1, then repeat from A
    kk = j if j <= big_k else 2 * big_k - j
    return a + kk * s if up else a - kk * s


# ----------------------------------------------------------------------------------------------
# Comparator (REQ-06..REQ-11) and per-cycle evaluation
# ----------------------------------------------------------------------------------------------
def _rise_width(p: dict, duty: int) -> tuple[int, int]:
    sh = 15 - p["dc_resn"]
    n = 1 << (p["dc_resn"] + 1)
    r = p["phase_delay"] >> sh
    if p["FALL_MODE"] == 0:
        w = duty >> sh
    else:
        w = ((((p["phase_delay"] + duty) & M16) >> sh) - r) % n
    return r, w


def seq_duty(p: dict, mm: int) -> int | None:
    """Duty at blink/heartbeat sequence position mm (pulse cycles since the sequence started,
    already reduced by BLINK_START_DELAY; mm < 0 -> A)."""
    a, b, x, y = p["dc_a"], p["dc_b"], p["blink_x"], p["blink_y"]
    if not p["blink_en"] or mm < 0:
        return a                                   # REQ-15 (HTBT_EN ignored w/o BLINK_EN)
    if not p["htbt_en"]:                           # REQ-16 standard blink
        return a if (mm % (x + y + 2)) < x + 1 else b
    if a == b:
        if p["HB_EQ_MODE"] == 1:
            return a
        if p["HB_EQ_MODE"] == 2:
            return None
    return min(max(hb_unsat(p, mm), 0), M16)       # REQ-23 saturation


def duty_for_cycle(cfg: dict, n: int) -> int | None:
    """Duty of pulse cycle n when the channel is enabled from pulse cycle 0 on (v1 scenario)."""
    p = _cfg(cfg)
    return seq_duty(p, n - p["BLINK_START_DELAY"])


def _hb_reasons(p: dict, mm: int) -> set[int]:
    a, b, x, s = p["dc_a"], p["dc_b"], p["blink_x"], p["blink_y"] + 1
    up = b >= a
    rs = set() if up else {21}
    if mm < 0:
        return rs | {17}
    big_k = max(1, _ceil_div(abs(b - a), s))
    i = mm // (x + 1)
    j = i % (2 * big_k)
    kk = j if j <= big_k else 2 * big_k - j
    v = a + kk * s if up else a - kk * s
    if v < 0 or v > M16:
        rs.add(23)
    elif (v > b) if up else (v < b):
        rs.add(22)
    elif kk == 0:
        rs.add(17 if i == 0 else 20)
    elif j <= big_k:
        rs.add(18)
    else:
        rs.add(19)
    return rs


def evaluate(cfg: dict, cntr_en: list[int], en: list[int] | None = None
             ) -> list[tuple[int | None, set[int]]]:
    """Per-cycle (expected pin or None, set of REQ numbers governing that expectation).

    cntr_en[t]: synchronised CFG.CNTR_EN during cycle t.  en[t]: PWM_EN.EN_0 (core-domain q)
    during cycle t; None -> static cfg['en'].
    """
    p = _cfg(cfg)
    T = len(cntr_en)
    if en is None:
        en = [p["en"] & 1] * T
    inv = p["invert"] & 1
    R = p["dc_resn"]
    sh = 15 - R
    nb = 1 << (R + 1)
    C = p["clk_div"] + 1
    lat = p["LAT"]
    out: list[tuple[int | None, set[int]]] = []
    cnt = 0                      # cycles cntr_en has been high before t (contiguous)
    seq_on, m, en_lost = False, 0, False
    win = False
    w_prev = 0
    enp_prev = en[0]
    for t in range(T):
        ce = cntr_en[t]
        enp = en[max(0, t - p["EN_LAT"])]          # A-19: en reaches the pin EN_LAT later
        run = bool(ce) and cnt >= lat
        base = {13} if inv else set()
        if not run:
            seq_on, m, en_lost, win = False, 0, False, False
            if inv == 0:
                ok = p["CHECK_IDLE"]
            else:
                ok = p["CHECK_IDLE_INV"] and ce and cnt >= 1
            out.append((inv if ok else None, base | {14}))
        else:
            k = cnt - lat
            beat = k // C
            P = beat % nb
            n = beat // nb
            first_clk = (k % C) == 0
            if first_clk and P == 0:               # pulse-cycle start: blink sequence bookkeeping
                if n > 0 and seq_on and not en_lost:
                    m += 1
                else:
                    seq_on, m = False, 0
                en_lost = False
                if not seq_on and enp:
                    seq_on, m = True, 0
            if not enp:
                en_lost = True
            mm = (m if seq_on else 0) - p["BLINK_START_DELAY"]
            duty = seq_duty(p, mm)
            r, w_a = _rise_width(p, p["dc_a"])
            change = enp != enp_prev
            rise_start = first_clk and P == r
            win = bool(p["EN_CHANGE_DC"]) and (win or change) and not rise_start
            if win:
                out.append((None, base | {12}))
            elif not enp:
                out.append((inv, base | {12}))
            elif duty is None:
                out.append((None, base))
            else:
                _, w = _rise_width(p, duty)
                rel = (P - r) % nb
                lvl = int(rel < w)
                d_a = int(rel < w_a)
                val: int | None = lvl
                if p["WRAP_MODE"] == 1 and P < r:
                    wp = w if n == 0 else w_prev
                    if int(P + nb < r + wp) != lvl:
                        val = None
                rs = set(base)
                if n == 0 and P == 0:
                    rs |= {4, 5}
                if n > 0 and P == 0:
                    rs.add(3)
                if C > 1 and not first_clk:
                    rs.add(1)
                if not p["blink_en"] and p["htbt_en"]:
                    rs.add(15)
                d_full = int((((P << sh) - p["phase_delay"]) & M16) < duty)
                if d_full != lvl:
                    rs.add(9)
                if lvl != d_a:
                    rs |= {16} if not p["htbt_en"] else _hb_reasons(p, mm)
                elif w == 0:
                    rs.add(10)
                elif lvl and P == r:
                    rs.add(6)
                elif not lvl and P == (r + w) % nb:
                    rs.add(7)
                elif lvl and P < r:
                    rs.add(11)
                else:
                    rs.add(8)
                out.append((None if val is None else val ^ inv, rs))
            # remember this cycle's comparator width for the next pulse cycle (WRAP_MODE 1)
            if (k % C) == C - 1 and P == nb - 1:
                w_prev = _rise_width(p, duty)[1] if duty is not None else 0
        enp_prev = enp
        cnt = cnt + 1 if ce else 0
    return out


def expected_waveform(cfg: dict, n_cycles: int, cntr_en_cycle: int,
                      en_seq: list[int] | None = None) -> list[int | None]:
    """v1 convenience wrapper: cntr_en rises at cntr_en_cycle (E) and stays high."""
    ce = [int(t >= cntr_en_cycle) for t in range(n_cycles)]
    return [v for v, _ in evaluate(cfg, ce, en_seq)]


def judge(cfg: dict, cntr_en: list[int], pwm: list[int], en: list[int] | None = None,
          start_cntr: list[int] | None = None) -> tuple[list[str], int | None]:
    """Judge an observed pin trace. Returns (sorted violated REQ ids, first violating cycle)."""
    p = _cfg(cfg)
    viol: set[int] = set()
    first = None
    for t, (v, rs) in enumerate(evaluate(p, cntr_en, en)):
        bad = v is not None and pwm[t] != v
        if p["CHECK_START_CNTR"] and start_cntr is not None and start_cntr[t] and not cntr_en[t]:
            bad = True
            rs = {25}
        if bad:
            viol |= rs
            if first is None:
                first = t
    return [f"REQ-{i:02d}" for i in sorted(viol)], first


def judge_trace(tr, **params) -> tuple[list[str], int | None]:
    """Judge a tools/trace.py Trace (lines: cntr_en start_cntr pwm [en]); params override the
    ambiguity knobs (DEFAULTS)."""
    cfg = dict(tr.cfg)
    cfg.update(params)
    cyc = tr.cycles
    ce = [c[0] for c in cyc]
    sc = [c[1] for c in cyc]
    pw = [c[2] for c in cyc]
    en = [c[3] for c in cyc] if cyc and len(cyc[0]) > 3 else None
    return judge(cfg, ce, pw, en, sc)


# ----------------------------------------------------------------------------------------------
# Self-test against the examples in doc/theory_of_operation.md
# ----------------------------------------------------------------------------------------------
def _expand_wave(w: str) -> list[str | None]:
    """WaveJSON string -> per-column value ('|' gap columns -> None)."""
    vals: list[str | None] = []
    cur = None
    for ch in w:
        if ch in ".":
            vals.append(cur)
        elif ch == "|":
            vals.append(None)
        else:
            cur = ch
            vals.append(cur)
    return vals


def _selftest() -> int:
    fails = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal fails
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails += 1

    # (1) Heartbeat example: A=3, B=21, X=1, Y=4. Doc pulse cycles 0..18; BLINK_EN rises in
    # cycle 1, so the sequence is taken to start in pulse cycle 2 (model n = col - 2).
    doc_hb = _expand_wave("4.2.2.2.2.2.2.2.2.2")
    data = [3, 3, 8, 13, 18, 23, 18, 13, 8, 3]
    di, doc_vals = -1, []
    for ch in "4.2.2.2.2.2.2.2.2.2":
        if ch != ".":
            di += 1
        doc_vals.append(data[di])
    assert len(doc_vals) == len(doc_hb) == 19
    hb = dict(blink_en=1, htbt_en=1, dc_a=3, dc_b=21, blink_x=1, blink_y=4, dc_resn=15)
    model = [duty_for_cycle(hb, c - 2) for c in range(2, 19)]
    check(model == doc_vals[2:], f"heartbeat doc example: model {model} vs doc {doc_vals[2:]}")
    longer = [duty_for_cycle(hb, n) for n in range(20)]
    check(longer[:18] == [3, 3, 8, 8, 13, 13, 18, 18, 23, 23, 18, 18, 13, 13, 8, 8, 3, 3],
          f"heartbeat period: {longer}")

    # (2) Phase-delay / duty-cycle example: CLK_DIV=0, DC_RESN=3, sync(CNTR_EN) rises at col 1.
    e = 1
    ph_wave = "3.2222|2222|222222"
    ph_data = ['0', '0', '1', '2', '', '7', '8', '9', '10', '14', '15', '0', '1', '2', '3', '4']
    # Map each displayed column to a real cycle using the phase_ctr labels (beat 0 starts at E+1).
    col_real: dict[int, int] = {}
    di, wraps, last = -1, 0, None
    for c, ch in enumerate(ph_wave):
        if ch == "|":
            continue
        if ch != ".":
            di += 1
        lab = ph_data[di]
        if c <= e:
            col_real[c] = c
            continue
        if lab == "":
            col_real[c] = col_real[c - 1] + 1
            continue
        v = int(lab)
        if last is not None and v < last:
            wraps += 1
        last = v
        col_real[c] = e + 1 + v + 16 * wraps
    chans = {
        0: dict(phase_delay=0 << 12, dc_a=9 << 12,
                d="0.1...|..0.|..1...", q="0..1..|...0|...1.."),
        1: dict(phase_delay=15 << 12, dc_a=3 << 12,
                d="0.1.0.|....|.1..0.", q="0..1.0|....|..1..0"),
    }
    for ch_i, c in chans.items():
        cfg = dict(clk_div=0, dc_resn=3, en=1, invert=0, phase_delay=c["phase_delay"],
                   dc_a=c["dc_a"])
        pin = expected_waveform(cfg, 40, e)
        # pwm_out_d == pin shifted one cycle earlier (pin register, REQ-05)
        q = _expand_wave(c["q"])
        d = _expand_wave(c["d"])
        ok_q = all(q[col] is None or pin[col_real[col]] == int(q[col]) for col in col_real)
        ok_d = all(d[col] is None or pin[col_real[col] + 1] == int(d[col]) for col in col_real)
        check(ok_q, f"phase/duty doc example ch{ch_i} pwm_out_q (pin) matches")
        check(ok_d, f"phase/duty doc example ch{ch_i} pwm_out_d (pin one cycle later) matches")

    # (3) Clock-divider example: CLK_DIV=2, DC_RESN=10, sync(CNTR_EN) rises at cycle 2.
    cfg = dict(clk_div=2, dc_resn=10)
    got = [phase_ctr(cfg, t, 2) for t in (3, 6, 9, 12)]
    check(got[:3] == [0x00, 0x20, 0x40], f"clk_div doc example phase_ctr at cycles 3,6,9: {got[:3]}")
    print(f"NOTE doc waveform labels cycle 12 as 0x80; model gives {got[3]:#04x} "
          "(increment 2^(15-10)=0x20 per beat; treated as a doc typo, see ambiguities.md A-13)")

    # (4) Spot checks of generic properties.
    for R in range(0, 5):
        n = 1 << (R + 1)
        sh = 15 - R
        w = expected_waveform(dict(dc_resn=R, en=1, dc_a=M16), 4 + 3 * n, 0)
        check(w[2:2 + n].count(1) == n - 1, f"DC_RESN={R}: max duty 0xFFFF gives {n - 1}/{n} beats")
        w = expected_waveform(dict(dc_resn=R, en=1, dc_a=(1 << sh) - 1), 4 + 3 * n, 0)
        check(w[2:].count(1) == 0, f"DC_RESN={R}: duty below 1 LSB rounds down to 0%")
    sat = dict(blink_en=1, htbt_en=1, dc_a=60000, dc_b=65535, blink_x=0, blink_y=3999)
    seq = [duty_for_cycle(sat, n) for n in range(6)]
    check(seq == [60000, 64000, 65535, 64000, 60000, 64000], f"saturation/truncation: {seq}")
    sat = dict(blink_en=1, htbt_en=1, dc_a=5000, dc_b=0, blink_x=0, blink_y=3999)
    seq = [duty_for_cycle(sat, n) for n in range(6)]
    check(seq == [5000, 1000, 0, 1000, 5000, 1000], f"underflow/truncation: {seq}")
    bl = dict(blink_en=1, dc_a=1, dc_b=2, blink_x=1, blink_y=2)
    seq = [duty_for_cycle(bl, n) for n in range(10)]
    check(seq == [1, 1, 2, 2, 2, 1, 1, 2, 2, 2], f"standard blink X=1,Y=2: {seq}")

    print("SELFTEST", "OK" if fails == 0 else f"FAILED ({fails})")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    random.seed(0)
    sys.exit(_selftest())
