#!/usr/bin/env python3
"""Cycle-accurate documentation-only model of OpenTitan PATTGEN channel 0 (stdlib only).

Same semantics as spec_pattgen/pattgen_spec_oracle.sv, formulated in closed form (cycle index
arithmetic) instead of counters. Requirements: requirements.md; readings: ambiguities.md;
defaults: silent_defaults.md.

API
  expected(cfg, enable_seq, version, **params)  -> per-cycle default reading and admissible sets
  reading(cfg, enable_seq, version, ...)        -> pins and intr_done under one named reading
  judge(cfg, enable, intr_done, pcl, pda, version, **params) -> Result (per-cycle verdicts)
  judge_trace(trace, version, **params)         -> (REQ ids, silent ids, {id: first cycle})

Run as a script for the documentation self-test.
"""
from __future__ import annotations

import dataclasses
import os
import sys

VERSIONS = {"master": 0, "earlgrey": 1, "earlgrey_1.0.0": 1, 0: 0, 1: 1}
PARAM_DEFAULT = dict(LAT_MIN=0, LAT_MAX=3, LAT_DEF=1, DIS_MAX=3, DIS_DEF=1, SETTLE=2,
                     DONE_EARLY=1, DONE_MAX=8, PREDIV_W=8)
CFG_DEFAULT = dict(prediv=0, len=0, reps=0, data=0, polarity=0, inact_pcl=0, inact_pda=0)
NR, NSI = 14, 8
IDLE, ACT, END = 0, 1, 2


def R(i: int) -> int:
    return 1 << (i - 1)


def req_names(mask: int) -> list[str]:
    return [f"REQ-{i + 1:02d}" for i in range(NR) if mask >> i & 1]


def sid_names(mask: int) -> list[str]:
    return [f"S-{i + 1:02d}" for i in range(NSI) if mask >> i & 1]


def _cfg(cfg: dict) -> dict:
    c = dict(CFG_DEFAULT)
    c.update(cfg)
    c["prediv"] &= 0xFFFFFFFF
    c["len"] &= 0x3F
    c["reps"] &= 0x3FF
    c["data"] &= (1 << 64) - 1
    for k in ("polarity", "inact_pcl", "inact_pda"):
        c[k] &= 1
    return c


def _params(kw: dict) -> dict:
    p = dict(PARAM_DEFAULT)
    for k, v in kw.items():
        if k not in p:
            raise KeyError(k)
        p[k] = int(v)
    assert p["LAT_MAX"] >= 1 and 0 <= p["LAT_MIN"] <= p["LAT_DEF"] <= p["LAT_MAX"]
    assert 0 <= p["DIS_DEF"] <= p["DIS_MAX"] and p["SETTLE"] >= 0 and p["DONE_MAX"] >= 0
    return p


def _events(en) -> tuple:
    """E: first cycle with enable = 1; F: first later cycle with enable = 0; X: re-enable."""
    E = F = X = None
    for t, e in enumerate(en):
        if E is None:
            if e:
                E = t
        elif F is None:
            if not e:
                F = t
        elif X is None and e:
            X = t
    return E, F, X


def total_cycles(cfg: dict) -> int:
    """REQ-01, REQ-05, REQ-06: active duration 2 (PREDIV+1) (LEN+1) (REPS+1) clock cycles."""
    c = _cfg(cfg)
    return 2 * (c["prediv"] + 1) * (c["len"] + 1) * (c["reps"] + 1)


def active_point(cfg: dict, k: int):
    """Pins in active cycle k (0 <= k < total_cycles): (pcl, pda, bit index, repetition)."""
    c = _cfg(cfg)
    n = c["prediv"] + 1
    h = k // n                       # half-period index, REQ-01
    pint = h & 1                     # internal clock starts low
    slot = h // 2                    # REQ-03: one bit per internal clock period
    b = slot % (c["len"] + 1)        # REQ-05
    rep = slot // (c["len"] + 1)     # REQ-06
    return pint ^ c["polarity"], (c["data"] >> b) & 1, b, rep   # REQ-02, REQ-04


class _Ref:
    """Reference tuple x0(u) at start latency 0."""

    def __init__(self, cfg: dict, en, p: dict):
        self.c, self.en, self.p = cfg, en, p
        self.E, self.F, self.X = _events(en)
        self.T = total_cycles(cfg)

    def x0(self, u: int):
        """(ph, pcl, pda, okd, first, wrap)"""
        c = self.c
        idle = (IDLE, c["polarity"], c["data"] & 1, 0, 0, 0)
        if u < 0 or self.E is None or u < self.E:
            return idle
        if self.F is not None and u >= self.F + self.p["DIS_MAX"]:
            return idle
        k = u - self.E
        if k >= self.T:
            return (END, c["polarity"], c["data"] & 1, 1, 0, 0)
        pcl, pda, b, rep = active_point(c, k)
        okd = 1 if (self.p["DONE_EARLY"] and k == self.T - 1) else 0
        return (ACT, pcl, pda, okd, int(b == 0 and rep == 0), int(b == 0 and rep != 0))


def _sets(c: dict, eg: bool):
    ip = {c["inact_pcl"], c["polarity"]}                       # REQ-08, A-03
    idd = {c["inact_pda"]} | ({0} if eg else set())            # A-04
    ep = {c["inact_pcl"]} | ({c["polarity"]} if eg else set())  # REQ-07, A-05
    return ip, idd, ep


def _hyp(tp, pph, pcl, pda, pclp, pdap, ip, idd, ep, settled, settled2, seen):
    """Admissible pin sets, acceptance and cause mask of one latency hypothesis."""
    ph, e_pcl, e_pda, _okd, first, wrap = tp
    if ph == ACT:
        ps, ds, lvl = {e_pcl}, {e_pda}, True
    elif ph == END:
        ps, ds = set(ep), set(idd)
        lvl = pcl in ps and pda in ds
        if pph == END:
            ps &= {pclp}
            ds &= {pdap}
    else:
        lvl = pcl in ip and pda in idd
        if not settled:
            ps, ds = {0, 1}, {0, 1}
        else:
            ps, ds = set(ip), set(idd)
            if pph == IDLE and settled2:
                ps &= {pclp}
                ds &= {pdap}
    ok = pcl in ps and pda in ds
    c = 0
    if ph == ACT:
        if pcl != e_pcl:
            c |= R(1) | R(2) | (R(10) if first else 0)
        if pda != e_pda:
            c |= (R(4) | R(10) | R(11)) if first else ((R(5) | R(6)) if wrap else (R(3) | R(4)))
    elif ph == END:
        c = R(9) if lvl else R(7)
    elif seen:
        c = R(10) | (R(9) if lvl else 0)
    else:
        c = R(9) if lvl else R(8)
    return ps, ds, ok, c


@dataclasses.dataclass
class Result:
    exp: list            # per cycle (exp_valid, exp_pcl, exp_pda), visible during the cycle
    det: list            # per cycle (pcl determined, pda determined)
    spec: list           # per cycle: spec_viol after the cycle (sticky)
    req: list            # per cycle: req_viol mask after the cycle
    sid: list            # per cycle: silent_id mask after the cycle
    first: dict          # id -> first cycle

    @property
    def req_ids(self):
        return req_names(self.req[-1]) if self.req else []

    @property
    def silent_ids(self):
        return sid_names(self.sid[-1]) if self.sid else []

    @property
    def first_viol(self):
        for t, v in enumerate(self.spec):
            if v:
                return t
        return None


def judge(cfg: dict, enable, intr_done, pcl, pda, version="master", **params) -> Result:
    c, p = _cfg(cfg), _params(params)
    eg = bool(VERSIONS[version])
    ref = _Ref(c, enable, p)
    E, F, X = ref.E, ref.F, ref.X
    lmin, lmax, nh = p["LAT_MIN"], p["LAT_MAX"], p["LAT_MAX"] - p["LAT_MIN"] + 1
    jd = p["LAT_DEF"] - lmin
    ip, idd, ep = _sets(c, eg)
    unsupp = (c["prediv"] >> p["PREDIV_W"]) != 0
    alive = [True] * nh
    viol, reqm, sidm = False, 0, 0
    allow = seen = False
    dl = 0
    res = Result([], [], [], [], [], {})

    def out(ev=(0, 0, 0), det=(0, 0)):
        res.exp.append(ev)
        res.det.append(det)
        res.spec.append(int(viol))
        res.req.append(reqm)
        res.sid.append(sidm)

    for t in range(len(enable)):
        done, pc, pd = intr_done[t], pcl[t], pda[t]
        pclp = pcl[t - 1] if t else 0
        pdap = pda[t - 1] if t else 0
        if unsupp or (X is not None and t >= X) or viol:
            out()
            continue
        fell = F is not None and t >= F
        fa = t - F if fell else 0
        in_win = fell and fa < p["DIS_MAX"]
        seen_en = E is not None and t >= E
        settled, settled2 = t >= p["SETTLE"], t >= p["SETTLE"] + 1
        tps = [ref.x0(t - lmin - j) for j in range(nh)]
        alive_n = list(alive)
        pin_viol, cause = False, 0
        ups, uds = {0, 1}, {0, 1}
        if not fell:
            ups, uds = set(), set()
            for j in range(nh):
                pph = ref.x0(t - lmin - j - 1)[0]
                ps, ds, ok, cj = _hyp(tps[j], pph, pc, pd, pclp, pdap, ip, idd, ep,
                                      settled, settled2, seen_en)
                if alive[j]:
                    ups |= ps
                    uds |= ds
                    cause |= cj
                alive_n[j] = alive[j] and ok
            pin_viol = not any(alive_n)
        elif not in_win:
            ups, uds = set(ip), set(idd)
            if fa >= p["DIS_MAX"] + 1:
                ups &= {pclp}
                uds &= {pdap}
            pin_viol = not (pc in ups and pd in uds)
            cause = R(9) if (pc in ip and pd in idd) else R(12)
        det = (int(len(ups) == 1), int(len(uds) == 1))
        ev = (det[0] & det[1], int(ups == {1}), int(uds == {1}))
        # intr_done
        allow_now = allow or any(alive_n[j] and tps[j][3] for j in range(nh))
        early = bool(done) and not allow_now
        cnt_end = ref.x0(t - lmax)[0] == END and not fell
        late = p["DONE_MAX"] > 0 and cnt_end and dl == p["DONE_MAX"] and not (seen or done)
        viol_now = pin_viol or early or late
        # silent layer
        td = ref.x0(t - p["LAT_DEF"])
        d_ph = td[0] if (not fell or fa < p["DIS_DEF"]) else IDLE
        d_pcl = td[1] if d_ph == ACT else c["inact_pcl"]
        d_pda = td[2] if d_ph == ACT else c["inact_pda"]
        pm, dm = pc != d_pcl, pd != d_pda
        s = 0
        if pm or dm:
            lv = (R(2) if pm else 0) | (R(3) if dm else 0)
            if fell:
                s |= R(5) if in_win else lv
            elif not alive_n[jd]:
                s |= R(1)
            elif d_ph == END:
                s |= (R(4) if pm else 0) | (R(3) if dm else 0)
            elif not settled:
                s |= R(8)
            else:
                s |= lv
        if not fell and bool(done) != (td[0] == END):
            s |= R(6)
        if seen and not done:
            s |= R(7)
        # exp is visible during the cycle, verdicts after it
        res.exp.append(ev)
        res.det.append(det)
        alive, allow, seen = alive_n, allow_now, seen or bool(done)
        if cnt_end and dl != p["DONE_MAX"]:
            dl += 1
        if viol_now:
            viol = True
            reqm = (cause if pin_viol else 0) | (R(13) if early else 0) | (R(14) if late else 0)
            for n in req_names(reqm):
                res.first[n] = t
        else:
            for n in sid_names(s & ~sidm):
                res.first[n] = t
            sidm |= s
        res.spec.append(int(viol))
        res.req.append(reqm)
        res.sid.append(sidm)
    return res


def judge_trace(trace, version="master", **params):
    """trace: tools/pattgen_trace.Trace. Returns (REQ ids, silent ids, {id: first cycle})."""
    r = judge(trace.cfg, trace.enable, trace.intr_done, trace.pcl, trace.pda, version, **params)
    return r.req_ids, r.silent_ids, dict(r.first)


def reading(cfg: dict, enable_seq, version="master", lat=1, idle_pcl="reg", idle_pda="reg",
            end_pcl="reg", end_pda="reg", dis_lat=1, done_delta=0):
    """Pins and intr_done under one fully specified reading.

    lat: start latency; idle_*/end_*: 'reg' (INACTIVE_LEVEL fields) or 'fsm' (pcl = polarity,
    pda = 0); dis_lat: cycles the pattern continues after enable falls; done_delta: intr_done
    rises done_delta cycles after the first END cycle (only if END is reached before the fall).
    Returns (pcl, pda, intr_done).
    """
    c = _cfg(cfg)
    eg = bool(VERSIONS[version])
    assert eg or (idle_pda == "reg" and end_pcl == "reg" and end_pda == "reg")
    E, F, X = _events(enable_seq)
    T = total_cycles(c)
    lv = lambda sel, reg, fsm: reg if sel == "reg" else fsm
    i_pcl = lv(idle_pcl, c["inact_pcl"], c["polarity"])
    i_pda = lv(idle_pda, c["inact_pda"], 0)
    e_pcl = lv(end_pcl, c["inact_pcl"], c["polarity"])
    e_pda = lv(end_pda, c["inact_pda"], 0)
    pcl, pda, done = [], [], []
    for t in range(len(enable_seq)):
        d = 0
        if E is None or t < E + lat or (F is not None and t >= F + dis_lat):
            a, b = i_pcl, i_pda
        else:
            k = t - E - lat
            if k < T:
                a, b = active_point(c, k)[:2]
            else:
                a, b = e_pcl, e_pda
        if E is not None and (F is None or E + lat + T <= F) and t >= E + lat + T + done_delta:
            d = 1
        pcl.append(a)
        pda.append(b)
        done.append(d)
    return pcl, pda, done


def expected(cfg: dict, enable_seq, version="master", **params) -> list:
    """Per cycle: default reading and the a-priori admissible value sets over all readings.

    Each entry: dict(pcl, pda, done, pcl_adm, pda_adm). pcl/pda/done are the default reading
    (silent_defaults.md); *_adm are the sets admitted by at least one reading (before any pin
    has been observed; REQ-09 and the hypothesis history narrow them further in judge()).
    """
    c, p = _cfg(cfg), _params(params)
    eg = bool(VERSIONS[version])
    ref = _Ref(c, enable_seq, p)
    ip, idd, ep = _sets(c, eg)
    dp, dd, dn = reading(c, enable_seq, version, lat=p["LAT_DEF"], dis_lat=p["DIS_DEF"])
    out = []
    for t in range(len(enable_seq)):
        fell = ref.F is not None and t >= ref.F
        if (c["prediv"] >> p["PREDIV_W"]) or (ref.X is not None and t >= ref.X):
            ps, ds = {0, 1}, {0, 1}
        elif fell:
            ps, ds = ({0, 1}, {0, 1}) if t - ref.F < p["DIS_MAX"] else (set(ip), set(idd))
        else:
            ps, ds = set(), set()
            for j in range(p["LAT_MIN"], p["LAT_MAX"] + 1):
                ph, a, b = ref.x0(t - j)[:3]
                if ph == ACT:
                    ps |= {a}
                    ds |= {b}
                elif ph == END:
                    ps |= ep
                    ds |= idd
                elif t < p["SETTLE"]:
                    ps |= {0, 1}
                    ds |= {0, 1}
                else:
                    ps |= ip
                    ds |= idd
        out.append(dict(pcl=dp[t], pda=dd[t], done=dn[t], pcl_adm=ps, pda_adm=ds))
    return out


# =================================================================================================
# Documentation self-test: every waveform and numeric example in the documentation
# =================================================================================================
def _wave(w: str) -> list:
    """Expand a wavejson string; 'x' and data symbols other than 0/1/l/h become None."""
    out, cur = [], None
    for ch in w:
        if ch in ".|":
            out.append(cur)
            continue
        cur = {"0": 0, "l": 0, "1": 1, "h": 1}.get(ch, None)
        out.append(cur)
    return out


def _selftest() -> int:
    fails = []
    n_chk = [0]

    def check(cond: bool, msg: str) -> None:
        n_chk[0] += 1
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fails.append(msg)

    # D1. README (master) "Pre-divider" figure: pcl period 2*(div+1), one row per div.
    rows = {0: "1.0.1.0.1.0.1.0.1.0.", 1: "1...0...1...0...1...",
            2: "1.....0.....1.....0.", 3: "1.......0.......1..."}
    for div, w in rows.items():
        fig = _wave(w)[0::2]                      # one sample per clk cycle (clk = '10' per cycle)
        cfg = dict(prediv=div, len=63, reps=3, polarity=1, inact_pcl=1)
        got = reading(cfg, [1] * 10, "master", lat=0)[0]
        check(got == fig, f"D1 README pre-divider figure, div={div}: {got}")
        inv = reading(dict(cfg, polarity=0, inact_pcl=0), [1] * 10, "master", lat=0)[0]
        check(inv == [1 - v for v in fig], f"D1 same period and duty with POLARITY=0, div={div}")

    # D2. Frequency formula f_pcl = f_clk / (2 (CLK_RATIO+1)); "minimum ratio: 2".
    for ratio in (0, 1, 2, 5, 9):
        cfg = dict(prediv=ratio, len=63, reps=0, data=0)
        pc = reading(cfg, [1] * 400, "master", lat=0)[0][: 2 * (ratio + 1) * 16]
        rises = [t for t in range(1, len(pc)) if pc[t] and not pc[t - 1]]
        per = {b - a for a, b in zip(rises, rises[1:])}
        check(per == {2 * (ratio + 1)} and sum(pc) * 2 == len(pc),
              f"D2 pcl period 2*(CLK_RATIO+1) and 50% duty, CLK_RATIO={ratio}")

    # D3. Programmer's guide polarity figure (both versions). One tick = one pcl half period.
    f_en = _wave("lh......")
    f_pcl0, f_pcl1 = _wave("0.hlhlhl"), _wave("1.lhlhlh")
    f_pda = [None, 0, 0, 1, 1, 2, 2, 3]            # DATA index per tick ('x' at tick 0)
    data = 0b1011_0110_1101
    for ver in ("master", "earlgrey"):
        for n in (1, 2, 3):
            en = [v for v in f_en for _ in range(n)]
            for pol, fp in ((0, f_pcl0), (1, f_pcl1)):
                cfg = dict(prediv=n - 1, len=11, reps=0, data=data, polarity=pol)
                pc, pd, dn = reading(cfg, en, ver, lat=0, idle_pcl="fsm")
                e_pcl = [v for v in fp for _ in range(n)]
                e_pda = [None if i is None else (data >> i) & 1 for i in f_pda for _ in range(n)]
                ok = pc == e_pcl and all(e is None or e == g for e, g in zip(e_pda, pd))
                check(ok, f"D3 polarity figure reproduced, {ver}, POLARITY={pol}, half period {n}")
                r = judge(cfg, en, dn, pc, pd, ver, SETTLE=0)
                check(not r.spec[-1] and "S-01" in r.silent_ids,
                      f"D3 figure accepted; silent {r.silent_ids} (latency 0 is not the default)")
                # pda changes only on the falling (POLARITY=0) / rising (POLARITY=1) pcl edge
                edge_ok = all(pd[t] == pd[t - 1] or (pc[t - 1], pc[t]) == ((1, 0) if pol == 0 else (0, 1))
                              for t in range(n + 1, len(pd)))
                check(edge_ok, f"D3 pda changes only on the documented pcl edge, POLARITY={pol}")

    # D4. Programmer's guide inactive-level figure, columns 2..13 (static part), prediv = 0.
    f_en = _wave("0..|1.........|0")
    f_pda = _wave("0.1|.0.1.0.1..|.")
    f_pcl = _wave("0.1|.01010101.|.")
    sl = slice(2, 14)
    cfg = dict(prediv=0, len=3, reps=0, data=0b1010, polarity=0, inact_pcl=1, inact_pda=1)
    for ver in ("master", "earlgrey"):
        pc, pd, dn = reading(cfg, f_en[sl], ver, lat=1)
        check(pc == f_pcl[sl] and pd == f_pda[sl], f"D4 inactive-level figure reproduced, {ver}")
        ex = expected(cfg, f_en[sl], ver)
        check([e["pcl"] for e in ex] == f_pcl[sl] and [e["pda"] for e in ex] == f_pda[sl],
              f"D4 default reading equals the figure, {ver}")
        r = judge(cfg, f_en[sl], dn, pc, pd, ver, SETTLE=0)
        check(not r.spec[-1] and not r.silent_ids, f"D4 figure accepted with no silent id, {ver}")
    # tail of the figure: enable low again, pins stay at the inactive levels
    en = f_en[sl] + [1, 1, 0, 0, 0, 0, 0]
    pc, pd, dn = reading(cfg, en, "master", lat=1)
    check(pc[-7:] == [1] * 7 and pd[-7:] == [1] * 7 and not judge(cfg, en, dn, pc, pd).spec[-1],
          "D4 pins stay at the inactive levels after completion and after disable")

    # D5. Numeric examples: LEN=15 -> 16-bit pattern; REPS=29 -> 30 times; 0 -> once;
    #     10'h3ff -> 1024 times; "MSB of a pattern is immediately followed by its LSB".
    def slots(cfg, n_cyc):
        pc, pd, _ = reading(dict(cfg, inact_pcl=cfg.get("polarity", 0)), [1] * n_cyc, "master", lat=0)
        n = cfg["prediv"] + 1
        t_act = total_cycles(cfg)
        return [pd[k] for k in range(0, t_act, 2 * n)], pc, pd, t_act

    pat16 = 0xB38F
    for reps, times in ((0, 1), (29, 30), (0x3FF, 1024)):
        cfg = dict(prediv=0, len=15, reps=reps, data=pat16, inact_pda=0)
        bits, pc, pd, t_act = slots(cfg, 2 * 16 * times + 8)
        one = [(pat16 >> i) & 1 for i in range(16)]
        check(len(bits) == 16 * times and bits == one * times,
              f"D5 LEN=15 gives a 16-bit pattern sent {times} time(s) without gaps (REPS={reps})")
        check(pc[t_act:] == [0] * 8 and pd[t_act:] == [0] * 8 and sum(pc[:t_act]) == 16 * times,
              f"D5 exactly {16 * times} pcl pulses, then inactive (REPS={reps})")

    # D6. "The first 32 bits to be transmitted are programmed into the lower half"; LSB first.
    d0, d1 = 0x89ABCDEF, 0x01234567
    cfg = dict(prediv=1, len=63, reps=0, data=(d1 << 32) | d0)
    bits = slots(cfg, 300)[0]
    check(bits[:32] == [(d0 >> i) & 1 for i in range(32)]
          and bits[32:] == [(d1 >> i) & 1 for i in range(32)],
          "D6 DATA_CH0_0 is sent first, then DATA_CH0_1, each LSB first")

    # D7. Version difference at completion (theory_of_operation.md, END state).
    cfg = dict(prediv=0, len=1, reps=0, data=0b01, polarity=0, inact_pcl=1, inact_pda=1)
    en = [0, 0, 0] + [1] * 14
    for ver, sel, want in (("master", "reg", True), ("earlgrey", "reg", True),
                           ("earlgrey", "fsm", True)):
        pc, pd, dn = reading(cfg, en, ver, lat=1, end_pcl=sel, end_pda=sel)
        r = judge(cfg, en, dn, pc, pd, ver)
        check((not r.spec[-1]) == want, f"D7 END levels '{sel}' accepted under {ver}; silent {r.silent_ids}")
    pc, pd, dn = reading(cfg, en, "earlgrey", lat=1, end_pcl="fsm", end_pda="fsm")
    r = judge(cfg, en, dn, pc, pd, "master")
    check(r.spec[-1] and r.req_ids == ["REQ-07"] and r.first_viol == 3 + 1 + 4,
          f"D7 pda = 0, pcl = POLARITY after completion violates master only: {r.req_ids} @ {r.first_viol}")

    # D8. Canonical trace round trip (tools/pattgen_trace.py); checker columns are preserved.
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
    import pattgen_trace as PT
    extra = [(i % 2, (i // 3) % 2) for i in range(len(en))]
    pc, pd, dn = reading(cfg, en, "master", lat=1)
    tr = PT.make(cfg, en, dn, pc, pd, extra)
    tr2 = PT.parse(PT.dumps(tr))
    check(tr2.cfg == tr.cfg and tr2.cycles == tr.cycles and tr2.extra == extra,
          "D8 trace round trip preserves configuration, pins and the two opaque columns")
    check(judge_trace(tr2, "master") == ([], [], {}), "D8 judge_trace on a default-reading trace")

    print(f"{n_chk[0] - len(fails)}/{n_chk[0]} checks passed")
    print("SELFTEST OK" if not fails else f"SELFTEST FAILED ({len(fails)})")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(_selftest())
