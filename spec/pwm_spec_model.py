#!/usr/bin/env python3
"""Documentation-derived reference model of one OpenTitan PWM channel (Python 3, stdlib only).

Sources: doc/theory_of_operation.md, doc/programmers_guide.md, README.md, data/pwm.hjson,
harness/INTERFACE.md, tools/trace.py (format only). Requirement ids: spec/requirements.md;
silent defaults: spec/silent_defaults.md; readings: spec/ambiguities.md.

1. Semantics are identical to spec/pwm_spec_oracle.sv, but the heartbeat and blink duty sequences
   are computed here in closed form from the sequence position, not by a state machine.
2. Cycle t = trace line t = values during core-clock cycle t (INTERFACE.md sampling convention);
   cycle 0 is the first cycle after reset release.
3. Two verdict layers: `spec` (contradicts every admissible reading) and `silent` (deviates from
   a default adopted where the documentation is silent).

Public API:
  judge(cfg, cntr_en, pwm, en=None, start_cntr=None) -> dict
  judge_trace(trace, **params) -> (req_ids, silent_ids, first_req_cycle, first_silent_cycle)
  hypothesis_waveform(cfg, cntr_en, en, h) -> list[int|None]   (hypothesis h, latency LAT_MIN)
  default_waveform(cfg, cntr_en, en) -> list[int|None]           (the oracle's default reading)
  expected_waveform(cfg, n_cycles, cntr_en_cycle, en_seq=None)   (default reading, v1 wrapper)
"""
from __future__ import annotations

import sys

DEFAULTS = dict(
    LAT_MIN=2,            # REQ-04/05 latency range (A-03)
    LAT_MAX=2,
    FALL_MODE=0,          # A-06
    EN_LAT=1,             # REQ-12b
    EN_CHANGE_DC=1,       # REQ-12b excused following pulse
    HB_DWELL2=1,          # REQ-20: admit the 2(X+1) return-dwell hypotheses
    ALIGN_FREE_RUN=1,     # REQ-12d: admit the free-running alignment hypotheses
    CHECK_CFG_STABLE=1,   # X-01..X-04 (configuration is static in this model; no effect)
    CHECK_START_CNTR=0,   # REQ-25
    STRICT=0,             # single default reading for both layers
)

M16 = 0xFFFF
NH = 10                   # h = 2*alignment + dwell; alignment 0 F0, 1 F1, 2 P0, 3 R0, 4 R1
ALIGN_NAMES = ["F0", "F1", "P0", "R0", "R1"]


def _cfg(cfg: dict) -> dict:
    p = dict(DEFAULTS)
    p.update(cfg)
    if "LAT" in p:                        # convenience: single latency
        p["LAT_MIN"] = p["LAT_MAX"] = p["LAT"]
    for k in ("clk_div", "dc_resn", "en", "invert", "phase_delay", "blink_en", "htbt_en",
              "dc_a", "dc_b", "blink_x", "blink_y"):
        p.setdefault(k, 0)
    return p


def hyp_mask(p: dict) -> list[bool]:
    return [(h % 2 == 0 or bool(p["HB_DWELL2"])) and (h // 2 < 3 or bool(p["ALIGN_FREE_RUN"]))
            for h in range(NH)]


def _ceil_div(a: int, b: int) -> int:
    return -(-a // b)


# ----------------------------------------------------------------------------------------------
# 1. Duty-cycle sequence in closed form (REQ-15..REQ-23)
# ----------------------------------------------------------------------------------------------
def hb_point(p: dict, m: int, dw2: bool) -> dict:
    """Heartbeat point at sequence position m >= 0 (pulse cycles since the sequence started)."""
    a, b, x, s = p["dc_a"], p["dc_b"], p["blink_x"], p["blink_y"] + 1
    up = b >= a
    big_k = max(1, _ceil_div(abs(b - a), s))
    x1 = x + 1
    if m < x1:                                     # REQ-17 first dwell at A
        kk, toward, first, pid = 0, False, True, 0
    else:
        m2 = m - x1
        run_len = (2 * big_k - 1) * x1             # points 1..K..1
        per = run_len + (2 * x1 if dw2 else x1)    # + return dwell at A (REQ-20)
        q = m2 % per
        cyc = m2 // per
        if q < run_len:
            j = q // x1 + 1
            kk = j if j <= big_k else 2 * big_k - j
            toward, first = j > big_k, False
            pid = 1 + cyc * (2 * big_k) + j
        else:
            kk, toward, first = 0, True, False
            pid = 1 + cyc * (2 * big_k) + 2 * big_k
    v = a + kk * s if up else a - kk * s
    return dict(v=v, duty=min(max(v, 0), M16), kk=kk, toward=toward, first=first, up=up,
                pid=pid)


def seq_point(p: dict, m: int, dw2: bool) -> dict:
    """Duty and bookkeeping at sequence position m (m < 0: not started, duty A)."""
    a, b, x, y = p["dc_a"], p["dc_b"], p["blink_x"], p["blink_y"]
    if not p["blink_en"]:
        return dict(duty=a, pid=0, v=a, kk=0, toward=False, first=True, up=b >= a)
    if m < 0:
        return dict(duty=a, pid=-1, v=a, kk=0, toward=False, first=True, up=b >= a)
    if not p["htbt_en"]:                           # REQ-16
        q = m % (x + y + 2)
        ph = 0 if q < x + 1 else 1
        return dict(duty=a if ph == 0 else b, pid=2 * (m // (x + y + 2)) + ph)
    return hb_point(p, m, dw2)


def duty_for_cycle(cfg: dict, n: int, dw2: bool = False) -> int:
    """Duty of pulse cycle n under the default alignment (sequence starts in pulse cycle 0)."""
    return seq_point(_cfg(cfg), n, dw2)["duty"]


# ----------------------------------------------------------------------------------------------
# 2. Comparator (REQ-06..REQ-11)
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


def phase_ctr(cfg: dict, t: int, cntr_en_cycle: int, start_lat: int = 1) -> int | None:
    """16-bit phase counter during cycle t (REQ-02/04); None before it starts."""
    p = _cfg(cfg)
    k = t - cntr_en_cycle - start_lat
    if k < 0:
        return None
    return ((k // (p["clk_div"] + 1)) * (1 << (15 - p["dc_resn"]))) & M16


# ----------------------------------------------------------------------------------------------
# 3. Per-cycle stream for latency LAT_MIN
# ----------------------------------------------------------------------------------------------
def stream(cfg: dict, cntr_en: list[int], en: list[int] | None = None) -> list[dict]:
    """Per cycle: s = [(ok, val, rsn)] * NH (envelope per hypothesis), d = default reading."""
    p = _cfg(cfg)
    T = len(cntr_en)
    if en is None:
        en = [p["en"] & 1] * T
    inv = p["invert"] & 1
    R = p["dc_resn"]
    sh = 15 - R
    nb = 1 << (R + 1)
    C = p["clk_div"] + 1
    lmin, lmax = p["LAT_MIN"], p["LAT_MAX"]
    hm = hyp_mask(p)
    a, b = p["dc_a"], p["dc_b"]
    blink, htbt = p["blink_en"], p["htbt_en"]
    hb = bool(blink and htbt)
    hb_eq = a == b
    r, w_a = _rise_width(p, a)
    lvl0 = int(((-r) % nb) < w_a)

    cnt, ce_prev, dropped, fall = 0, 0, False, 255
    enp_prev = en[0]
    win, rcnt = False, False
    st = [False] * NH
    pend = [False] * NH
    lost = [False] * NH
    s_at = [0] * NH                    # pulse-cycle index where sequence position 0 lies
    out = []
    for t in range(T):
        ce = cntr_en[t]
        enp = en[max(0, t - p["EN_LAT"])] if p["EN_LAT"] > 0 else en[t]
        run = bool(ce) and cnt >= lmin
        ce_fall = bool(ce_prev) and not ce
        recent_fall = (not ce) and (ce_fall or (dropped and fall < lmax))
        cfg_eff = dropped or (bool(ce) and cnt >= max(lmin - 1, 0))
        en_change = enp != enp_prev
        base = {13} if inv else set()
        if run:
            k = cnt - lmin
            beat = k // C
            P = beat % nb
            n = beat // nb
            first_clk = (k % C) == 0
            cyc_start = first_clk and P == 0
            rise_start = first_clk and P == r
            tail = P < r
        else:
            P = n = 0
            first_clk = cyc_start = rise_start = tail = False
        rcnt_cur = False if en_change else rcnt
        dc_win = bool(p["EN_CHANGE_DC"]) and run and (win or en_change) and \
            not (rise_start and rcnt_cur)

        # ---- pre-run rules (REQ-12a, REQ-14)
        pre_rsn = base | {14}
        pre_s01 = False
        if recent_fall:
            pre_ok = pre_dok = False
        elif not enp:
            pre_rsn = pre_rsn | {12}
            pre_ok = (not inv) or cfg_eff
            pre_dok = pre_ok
        elif cfg_eff and not (dropped and blink) and not lvl0:
            pre_ok = pre_dok = True
        else:
            pre_ok = False
            pre_dok = (not inv) or cfg_eff
            pre_s01 = True

        # ---- hypotheses
        st_set = [False] * NH
        pend_set = [False] * NH
        hy = []
        for h in range(NH):
            al, dw2 = h // 2, h % 2 == 1
            if not hm[h]:
                hy.append((False, 0, set(), False))
                continue
            if al == 0:
                st_set[h] = cyc_start and bool(enp)
            elif al == 1:
                st_set[h] = cyc_start and bool(enp) and pend[h]
                pend_set[h] = cyc_start and bool(enp) and not pend[h] and not st[h]
            elif al == 2:
                st_set[h] = bool(enp)
            elif al == 3:
                st_set[h] = cyc_start
            else:
                st_set[h] = cyc_start and pend[h]
                pend_set[h] = cyc_start and not pend[h] and not st[h]
            if not run:
                hy.append((False, 0, set(), False))
                continue
            m = (n - s_at[h]) if st[h] else -1
            pt = seq_point(p, m, dw2)
            chg = bool(blink) and st[h] and m >= 1 and \
                seq_point(p, m - 1, dw2)["pid"] != pt["pid"]
            duty = pt["duty"]
            _, w = _rise_width(p, duty)
            rel = (P - r) % nb
            lvl = int(rel < w)
            d_a = int(rel < w_a)
            ok = not (hb and hb_eq) and not (lost[h] and blink) and not (blink and chg and tail)
            rs = set(base)
            if n == 0 and P == 0:
                rs |= {4, 5}
                if dropped:
                    rs.add(26)
            if n > 0 and P == 0:
                rs.add(3)
            if C > 1 and not first_clk:
                rs.add(1)
            if not blink and htbt:
                rs.add(15)
            if int((((P << sh) - p["phase_delay"]) & M16) < duty) != lvl:
                rs.add(9)
            if lvl != d_a:
                if not htbt:
                    rs.add(16)
                elif not hb_eq:
                    up = b >= a
                    if not up:
                        rs.add(21)
                    v = pt["v"]
                    if v < 0 or v > M16:
                        rs.add(23)
                    elif (v > b) if up else (v < b):
                        rs.add(22)
                    elif pt["kk"] == 0:
                        rs.add(17 if pt["first"] else 20)
                    elif not pt["toward"]:
                        rs.add(18)
                    else:
                        rs.add(19)
            elif w == 0:
                rs.add(10)
            elif lvl and P == r:
                rs.add(6)
            elif not lvl and P == (r + w) % nb:
                rs.add(7)
            elif lvl and tail:
                rs.add(11)
            else:
                rs.add(8)
            hy.append((ok, lvl ^ inv, rs, chg))

        # ---- assemble stream entry
        s = []
        for h in range(NH):
            if not run:
                s.append((pre_ok, inv, pre_rsn))
            elif dc_win:
                s.append((False, inv, base))
            elif not enp:
                s.append((True, inv, base | {12}))
            else:
                s.append(hy[h][:3])
        d_tag: set[int] = set()
        if not run:
            d_ok = pre_dok
            if pre_s01:
                d_tag.add(1)
        elif dc_win:
            d_ok = False
        elif not enp:
            d_ok = True
        else:
            d_ok = True
            if hb and hb_eq:
                d_tag.add(3)
            if lost[0] and blink:
                d_tag.add(6)
            if blink and hy[0][3] and tail:
                d_tag.add(2)
        out.append(dict(s=s, d=(d_ok, s[0][1], s[0][2]), d_tag=d_tag))

        # ---- state update
        for h in range(NH):
            if not hm[h]:
                continue
            enb = h // 2 < 3
            if ce_fall or (run and enb and not enp and (st[h] or pend[h])):
                lost[h] = True
            if (not run) or (enb and not enp):
                st[h] = pend[h] = False
            else:
                if st_set[h] and not st[h]:
                    st[h] = True
                    s_at[h] = n
                if pend_set[h]:
                    pend[h] = True
        win = dc_win
        rcnt = dc_win and (rcnt_cur or rise_start)
        if ce_fall:
            dropped = True
            fall = 1
        elif not ce and fall != 255:
            fall += 1
        cnt = cnt + 1 if ce else 0
        ce_prev = ce
        enp_prev = enp
    return out


def hypothesis_waveform(cfg: dict, cntr_en: list[int], en: list[int] | None, h: int
                        ) -> list[int | None]:
    return [e["s"][h][1] if e["s"][h][0] else None for e in stream(cfg, cntr_en, en)]


def default_waveform(cfg: dict, cntr_en: list[int], en: list[int] | None = None
                     ) -> list[int | None]:
    return [e["d"][1] if e["d"][0] else None for e in stream(cfg, cntr_en, en)]


def expected_waveform(cfg: dict, n_cycles: int, cntr_en_cycle: int,
                      en_seq: list[int] | None = None) -> list[int | None]:
    """Default reading for the v1 scenario (cntr_en rises at cntr_en_cycle and stays high)."""
    ce = [int(t >= cntr_en_cycle) for t in range(n_cycles)]
    return default_waveform(cfg, ce, en_seq)


# ----------------------------------------------------------------------------------------------
# 4. Judging a trace
# ----------------------------------------------------------------------------------------------
def judge(cfg: dict, cntr_en: list[int], pwm: list[int], en: list[int] | None = None,
          start_cntr: list[int] | None = None) -> dict:
    p = _cfg(cfg)
    st = stream(p, cntr_en, en)
    D = p["LAT_MAX"] - p["LAT_MIN"]
    hm = hyp_mask(p)
    strict = bool(p["STRICT"])
    alive = {(j, h) for j in range(D + 1) for h in range(NH) if hm[h]}
    req: set[int] = set()
    sil: set[int] = set()
    first_req = first_sil = None
    exp: list[int | None] = []
    for t in range(len(cntr_en)):
        def cand(j: int, h: int):
            if t - j < 0:
                return (False, 0, set())
            return st[t - j]["s"][h]
        d_ok, d_val, d_rsn = st[t]["d"]
        # expectation (before this cycle's elimination)
        if strict:
            exp.append(d_val if d_ok else None)
        else:
            vals = [cand(j, h) for (j, h) in alive]
            if vals and all(v[0] for v in vals) and len({v[1] for v in vals}) == 1:
                exp.append(vals[0][1])
            else:
                exp.append(None)
        surv, rsn = set(), set()
        for (j, h) in alive:
            ok, val, rs = cand(j, h)
            if ok and pwm[t] != val:
                rsn |= rs
            else:
                surv.add((j, h))
        d_mism = d_ok and pwm[t] != d_val
        spec_now = d_mism if strict else not surv
        silent_now = (not strict) and d_mism and not spec_now
        h_tag: set[int] = set()
        if (0, 0) not in surv:
            for (j, h) in surv:
                if h % 2 == 1:
                    h_tag.add(4)
                if h // 2 != 0:
                    h_tag.add(5)
                if j != 0:
                    h_tag.add(7)
        if spec_now:
            req |= (d_rsn if strict else rsn)
            if first_req is None:
                first_req = t
        elif not strict:
            alive = surv
        if silent_now:
            sil |= st[t]["d_tag"] | h_tag
            if first_sil is None:
                first_sil = t
        if p["CHECK_START_CNTR"] and start_cntr is not None and start_cntr[t] \
                and not cntr_en[t]:
            req.add(25)
            if first_req is None:
                first_req = t
    return dict(req_ids=[f"REQ-{i:02d}" for i in sorted(req)],
                silent_ids=[f"S-{i:02d}" for i in sorted(sil)],
                first_req=first_req, first_silent=first_sil, exp=exp,
                req_mask=sum(1 << (i - 1) for i in req),
                silent_mask=sum(1 << (i - 1) for i in sil))


def judge_trace(tr, **params) -> tuple[list[str], list[str], int | None, int | None]:
    """Judge a tools/trace.py Trace (lines: cntr_en start_cntr pwm [en])."""
    cfg = dict(tr.cfg)
    cfg.update(params)
    cyc = tr.cycles
    en = [c[3] for c in cyc] if cyc and len(cyc[0]) > 3 else None
    res = judge(cfg, [c[0] for c in cyc], [c[2] for c in cyc], en, [c[1] for c in cyc])
    return res["req_ids"], res["silent_ids"], res["first_req"], res["first_silent"]


# ----------------------------------------------------------------------------------------------
# 5. Self-test against the examples in doc/theory_of_operation.md
# ----------------------------------------------------------------------------------------------
def _expand_wave(w: str) -> list[str | None]:
    vals: list[str | None] = []
    cur = None
    for ch in w:
        if ch == ".":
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

    # 5.1 Heartbeat figure: A=3, B=21, X=1, Y=4; sequence drawn from pulse cycle 2.
    data = [3, 3, 8, 13, 18, 23, 18, 13, 8, 3]
    di, doc_vals = -1, []
    for ch in "4.2.2.2.2.2.2.2.2.2":
        if ch != ".":
            di += 1
        doc_vals.append(data[di])
    hbc = dict(blink_en=1, htbt_en=1, dc_a=3, dc_b=21, blink_x=1, blink_y=4, dc_resn=15)
    for dw2 in (False, True):
        model = [duty_for_cycle(hbc, c - 2, dw2) for c in range(2, 19)]
        check(model == doc_vals[2:], f"heartbeat figure (dwell2={dw2}): {model}")
    seq1 = [duty_for_cycle(hbc, n) for n in range(20)]
    seq2 = [duty_for_cycle(hbc, n, True) for n in range(22)]
    check(seq1[:18] == [3, 3, 8, 8, 13, 13, 18, 18, 23, 23, 18, 18, 13, 13, 8, 8, 3, 3],
          f"heartbeat return dwell X+1: {seq1}")
    check(seq2[16:22] == [3, 3, 3, 3, 8, 8], f"heartbeat return dwell 2(X+1): {seq2}")

    # 5.2 Phase-delay / duty-cycle figure: CLK_DIV=0, DC_RESN=3, sync(CNTR_EN) rises at col 1.
    e = 1
    ph_wave = "3.2222|2222|222222"
    ph_data = ['0', '0', '1', '2', '', '7', '8', '9', '10', '14', '15', '0', '1', '2', '3', '4']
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
        q = _expand_wave(c["q"])
        d = _expand_wave(c["d"])
        ok_q = all(q[col] is None or pin[col_real[col]] in (None, int(q[col]))
                   for col in col_real)
        ok_q2 = all(q[col] is None or col_real[col] < 3 or pin[col_real[col]] == int(q[col])
                    for col in col_real)
        ok_d = all(d[col] is None or col_real[col] < 2 or pin[col_real[col] + 1] == int(d[col])
                   for col in col_real)
        check(ok_q and ok_q2, f"phase/duty figure ch{ch_i}: pwm_out_q equals pin from beat 0")
        check(ok_d, f"phase/duty figure ch{ch_i}: pwm_out_d equals pin one cycle later")

    # 5.3 Clock-divider figure: CLK_DIV=2, DC_RESN=10, sync(CNTR_EN) rises at cycle 2.
    cfg = dict(clk_div=2, dc_resn=10)
    got = [phase_ctr(cfg, t, 2) for t in (3, 6, 9, 12)]
    check(got[:3] == [0x00, 0x20, 0x40], f"clock-divider figure phase_ctr: {got[:3]}")
    print(f"NOTE figure labels cycle 12 as 0x80; increment 0x20 gives {got[3]:#04x} (A-13)")

    # 5.4 Generic properties.
    for R in range(0, 5):
        n = 1 << (R + 1)
        sh = 15 - R
        w = expected_waveform(dict(dc_resn=R, en=1, dc_a=M16), 4 + 3 * n, 0)
        check(w[2:2 + n].count(1) == n - 1, f"DC_RESN={R}: maximum duty gives {n - 1}/{n} beats")
        w = expected_waveform(dict(dc_resn=R, en=1, dc_a=(1 << sh) - 1), 4 + 3 * n, 0)
        check(w[2:].count(1) == 0, f"DC_RESN={R}: duty below one LSB rounds down to 0")
    sat = dict(blink_en=1, htbt_en=1, dc_a=60000, dc_b=65535, blink_x=0, blink_y=3999)
    seq = [duty_for_cycle(sat, n) for n in range(6)]
    check(seq == [60000, 64000, 65535, 64000, 60000, 64000], f"saturation: {seq}")
    sat = dict(blink_en=1, htbt_en=1, dc_a=5000, dc_b=0, blink_x=0, blink_y=3999)
    seq = [duty_for_cycle(sat, n) for n in range(6)]
    check(seq == [5000, 1000, 0, 1000, 5000, 1000], f"underflow: {seq}")
    bl = dict(blink_en=1, dc_a=1, dc_b=2, blink_x=1, blink_y=2)
    seq = [duty_for_cycle(bl, n) for n in range(10)]
    check(seq == [1, 1, 2, 2, 2, 1, 1, 2, 2, 2], f"standard blink X=1,Y=2: {seq}")

    # 5.5 AUDIT_01 probes: behaviour the documentation leaves open must not set the spec layer.
    def fill(primary, default):
        return [x if x is not None else (d if d is not None else 0)
                for x, d in zip(primary, default)]

    def probe(name, cfg, ce, pins, en=None, want_sil=None):
        res = judge(cfg, ce, pins, en)
        ok = not res["req_ids"] and (want_sil is None or want_sil in res["silent_ids"])
        check(ok, f"probe {name}: spec {res['req_ids']} silent {res['silent_ids']}")

    T = 200
    ce = [int(t >= 5) for t in range(T)]
    c1 = dict(dc_resn=3, en=1, phase_delay=0, dc_a=0x8000)
    pins = fill(default_waveform(c1, ce), [0] * T)
    pins[:7] = [1] * 7                               # active before the first beat, EN=1
    probe("P1 active pin while counter held (EN=1)", c1, ce, pins, want_sil="S-01")
    c2 = dict(dc_resn=3, en=1, blink_en=1, htbt_en=1, dc_a=0x4000, dc_b=0x4000,
              blink_x=0, blink_y=0x0FFF)
    pins = fill(default_waveform(dict(c2, blink_en=0), ce), [0] * T)   # constant A
    probe("P2 heartbeat A==B held constant", c2, ce, pins, want_sil="S-03")
    c5 = dict(dc_resn=4, en=1, blink_en=1, htbt_en=1, dc_a=3 << 11, dc_b=21 << 11,
              blink_x=1, blink_y=(5 << 11) - 1)
    T5 = 1400
    ce5 = [int(t >= 3) for t in range(T5)]
    pins = fill(hypothesis_waveform(c5, ce5, None, 1), default_waveform(c5, ce5))
    probe("P5 heartbeat return dwell 2(X+1)", c5, ce5, pins, want_sil="S-04")
    c4 = dict(dc_resn=2, en=1, blink_en=1, dc_a=0x2000, dc_b=0xC000, blink_x=1, blink_y=0)
    pins = fill(hypothesis_waveform(c4, ce, None, 2), default_waveform(c4, ce))
    probe("P4 one extra initial A pulse cycle", c4, ce, pins, want_sil="S-05")
    en6 = [0] * 37 + [1] * (T - 37)
    c6 = dict(dc_resn=3, phase_delay=0x3000, dc_a=0x6000)
    w6 = default_waveform(c6, ce, en6)
    pins = [x if x is not None else (t % 2) for t, x in enumerate(w6)]   # deformed pulse
    probe("P6 deformed pulse following an EN change", c6, ce, pins, en6)
    ce3 = [int(5 <= t < 60 or t >= 70) for t in range(T)]
    w3 = default_waveform(c1, ce3)
    pins = [x if x is not None else 1 for x in w3]
    probe("P3 pin returning to idle one cycle after CNTR_EN falls", c1, ce3, pins)

    print("SELFTEST", "OK" if fails == 0 else f"FAILED ({fails})")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(_selftest())
