"""Stimulus for the SPI Host checker cross-checks (xcheck.py, replay_diff.py). Standard library only.

A trace is (cfg, lines); a line is the 9-tuple of rtl_harness/spi_host/strace.py:
    (sck, csb, sd_o, sd_en, sd_i, st_txstall, st_rxstall, st_active, event)
with event None | ("T", data, be) | ("C", len, dir, speed, csaat) | ("R", data) | ("E",).

ideal()    a transaction waveform with the timing the unmodified RTL shows in the replay validation
           (harness/replay_spi_host/SETTLED.md): csb falls after the COMMAND write, first SCK edge
           (csnlead+1)(clkdiv+1) lines later, SCK half period clkdiv+1 lines, csb rises
           (csntrail+2)(clkdiv+1) lines after the last sampling edge, idle at least
           (csnidle+1)(clkdiv+1) lines. It is a stimulus generator, not a model of the design.
mutate()   one of the mutation classes MUTATIONS applied to a trace.
randlines() every column random.
rewire()   sd_i recomputed from sd_o, sd_en and the pull-ups (wiring W1, W2), line 1 keeping the
           device level; replay.py drives this resolved level, so both sides read the same sio.
"""
from __future__ import annotations

SCK, CSB, SD_O, SD_EN, SD_I, TXS, RXS, ACT, EV = range(9)


def rand_cfg(rng, wide=False):
    c = dict(cpol=rng.randint(0, 1), cpha=rng.randint(0, 1), fullcyc=rng.randint(0, 1),
             csnlead=rng.randint(0, 3), csntrail=rng.randint(0, 3), csnidle=rng.randint(0, 3),
             clkdiv=rng.randint(0, 1))
    if wide and rng.random() < 0.5:
        k = rng.choice(["csnlead", "csntrail", "csnidle", "clkdiv"])
        c[k] = rng.choice([2, 4, 5, 15]) if k == "clkdiv" else rng.choice([4, 7, 15])
    return c


def rewire_line(l):
    sd_i = 0
    for b in range(4):
        if (l[SD_EN] >> b) & 1:
            v = (l[SD_O] >> b) & 1
        elif b == 1:
            v = (l[SD_I] >> 1) & 1
        else:
            v = 1
        sd_i |= v << b
    return l[:SD_I] + (sd_i,) + l[SD_I + 1:]


def rewire(lines):
    return [rewire_line(l) for l in lines]


def _setc(l, col, v):
    return l[:col] + (v,) + l[col + 1:]


def ideal(rng, cfg=None, n_cmd=None, lens=(0, 1, 3), dirs=(2, 3), full=True, sck0=None, tx_at=None,
          dev_free=None, eot_gap=None, lag=None):
    """Return (cfg, lines, info). info: per command the lines f (csb fall), s (last sampling edge),
    r (csb rise), edges."""
    cfg = dict(cfg or rand_cfg(rng))
    H = cfg["clkdiv"] + 1
    cpol, cpha = cfg["cpol"], cfg["cpha"]
    n_cmd = n_cmd or rng.choice([1, 1, 2])
    dev_free = rng.random() < 0.5 if dev_free is None else dev_free
    ev, pins, info = {}, {}, []

    def place(i, e):
        while i in ev:
            i += 1
        ev[i] = e
        return i

    t = rng.randint(1, 4) if tx_at is None else tx_at
    prev_r = None
    last_act = 0
    last_r = -1
    for k in range(n_cmd):
        ln, dr = rng.choice(lens), rng.choice(dirs)
        data = rng.choice([rng.getrandbits(32), rng.getrandbits(32), 0, 0xFFFFFFFF, 0xA5C33C5A])
        be = (1 << (ln + 1)) - 1
        data &= (1 << (8 * (ln + 1))) - 1 if rng.random() < 0.7 else 0xFFFFFFFF
        t = place(t, ("T", data, be))
        c = place(t + rng.choice([2, 2, 3, 5, 9]), ("C", ln, dr, 0, 0))
        f = c + 1 + (rng.choice([0, 0, (cfg["csnidle"] + 1) * H]) if k == 0 else 0)
        if prev_r is not None:
            f = max(f, prev_r + (cfg["csnidle"] + 1) * H)
        L = (cfg["csnlead"] + 1) * H
        nb = 8 * (ln + 1)
        hb = [(data >> (8 * (j // 8))) >> (7 - j % 8) & 1 for j in range(nb)]
        db = [rng.randint(0, 1) if (dev_free and dr == 3) else 1 for _ in range(nb)]
        e = [f + L + 2 * H * j for j in range(nb)]
        if cpha == 0:
            s = e[-1]
            last = s + H
            for j in range(nb):
                a = f if j == 0 else e[j - 1] + H
                for i in range(a, e[j] + H):
                    pins[i] = [None, 0, hb[j], db[j]]
        else:
            s = e[-1] + H
            last = s
            for i in range(f, e[0]):
                pins[i] = [None, 0, 0, 1]
            for j in range(nb):
                for i in range(e[j], e[j] + 2 * H):
                    pins[i] = [None, 0, hb[j], db[j]]
        r = s + (cfg["csntrail"] + 2) * H
        for i in range(f, r):
            pins.setdefault(i, [None, 0, hb[-1], db[-1]])
        for j in range(nb):
            for i in range(e[j], e[j] + H):
                pins[i][0] = 1 - cpol
        for i in range(f, r):
            if pins[i][0] is None:
                pins[i][0] = cpol
        for i in range(c + 1, r):
            pins.setdefault(i, [cpol, 1, 0, 1])
            pins[i].append(1)                       # st_active
        if dr == 3:
            word = 0
            for b in range(ln + 1):
                byte = 0
                for j in range(8):
                    byte = (byte << 1) | db[8 * b + j]
                word |= byte << (8 * b)
            rl = place(max(r + (rng.choice([8, 9, 12, 20, 33]) if lag is None else lag), last_r + 1), ("R", word))
            last_r = rl
            last_act = max(last_act, rl)
        info.append(dict(f=f, s=s, r=r, c=c, t=t, edges=e, len=ln, dir=dr))
        last_act = max(last_act, r - 1, c)
        prev_r = r
        if k + 1 < n_cmd:
            t = rng.choice([c + rng.randint(2, 12), f + rng.randint(1, max(1, r - f)), r + rng.randint(1, 30)])
    last_act = max([last_act] + list(ev))
    eot = last_act + (rng.choice([16, 17, 20, 40]) if eot_gap is None else eot_gap)
    eot = place(eot, ("E",))
    n = eot + 1 + rng.choice([0, 0, 2])
    s0 = cpol if sck0 is None else sck0
    flip0 = rng.randint(0, 3) if (cpol and sck0 is None and rng.random() < 0.5) else 0
    lines = []
    for i in range(n):
        p = pins.get(i)
        if p is None or p[1] == 1:
            sck = 0 if i < flip0 else s0
            act = 1 if (p is not None and len(p) > 4) else 0
            l = (sck, 1, 0, 0, 0xF, 0, 0, act, ev.get(i))
        else:
            sdo = p[2]
            l = (p[0], 0, sdo, 1, 0xC | (p[3] << 1) | sdo, 0, 0, 1, ev.get(i))
        lines.append(l)
    return cfg, lines, info


# -------------------------------------------------------------------------------------------------
# Mutations. Each takes (rng, cfg, lines, info) and returns (cfg, lines).
def _lowlines(lines):
    return [i for i, l in enumerate(lines) if l[CSB] == 0]


def m_flip_sck(rng, cfg, L, info):
    L = list(L)
    for _ in range(rng.randint(1, 3)):
        i = rng.randrange(len(L))
        L[i] = _setc(L[i], SCK, 1 - L[i][SCK])
    return cfg, L


def m_flip_csb(rng, cfg, L, info):
    L = list(L)
    low = _lowlines(L)
    for _ in range(rng.randint(1, 2)):
        i = rng.choice(low) if (low and rng.random() < 0.7) else rng.randrange(len(L))
        k = rng.choice([1, 1, 2, 4])
        for j in range(i, min(len(L), i + k)):
            L[j] = _setc(L[j], CSB, 1 - L[j][CSB])
    return cfg, L


def m_flip_data(rng, cfg, L, info):
    L = list(L)
    low = _lowlines(L) or list(range(len(L)))
    for _ in range(rng.randint(1, 4)):
        i = rng.choice(low)
        if rng.random() < 0.5:
            L[i] = _setc(_setc(L[i], SD_O, L[i][SD_O] ^ 1), SD_I, L[i][SD_I] ^ 1)
        else:
            L[i] = _setc(L[i], SD_I, L[i][SD_I] ^ 2)
    return cfg, L


def m_oe(rng, cfg, L, info):
    L = list(L)
    low = _lowlines(L) or [0]
    a = rng.choice(low)
    for i in range(a, min(len(L), a + rng.randint(1, 40))):
        L[i] = rewire_line(_setc(L[i], SD_EN, L[i][SD_EN] & 0xE))
    return cfg, L


def _shift_events(L, recs, mapf, keep_tc):
    ev = [None] * len(recs)
    for i, l in enumerate(L):
        e = l[EV]
        if e is None:
            continue
        j = i if (keep_tc and e[0] in "TC") else mapf(i)
        if j is None:
            continue
        j = max(0, min(len(recs) - 1, j))
        while j < len(recs) and ev[j] is not None:
            j += 1
        if j < len(recs):
            ev[j] = e
    return [r[:8] + (e,) for r, e in zip(recs, ev)]


def m_dup(rng, cfg, L, info):
    """hold a line for k further lines (stretch)"""
    i = rng.choice(_lowlines(L)) if (_lowlines(L) and rng.random() < 0.8) else rng.randrange(len(L))
    k = rng.choice([1, 1, 2, 3, 6, 12])
    recs = L[:i + 1] + [L[i]] * k + L[i + 1:]
    return cfg, _shift_events(L, recs, lambda j: j + k if j > i else j, rng.random() < 0.7)


def m_del(rng, cfg, L, info):
    i = rng.choice(_lowlines(L)) if (_lowlines(L) and rng.random() < 0.8) else rng.randrange(len(L))
    k = rng.choice([1, 1, 2, 3, 5])
    recs = L[:i] + L[i + k:]
    if len(recs) < 4:
        return cfg, list(L)
    return cfg, _shift_events(L, recs, lambda j: j - k if j >= i + k else (j if j < i else i), rng.random() < 0.7)


def m_event_move(rng, cfg, L, info):
    L = list(L)
    evs = [i for i, l in enumerate(L) if l[EV] is not None]
    if not evs:
        return cfg, L
    i = rng.choice(evs)
    e = L[i][EV]
    j = max(0, min(len(L) - 1, i + rng.choice([-30, -9, -3, -2, -1, 1, 2, 3, 9, 30])))
    if rng.random() < 0.15:
        j = 0
    if L[j][EV] is None:
        L[i] = _setc(L[i], EV, None)
        L[j] = _setc(L[j], EV, e)
    return cfg, L


def m_event_drop(rng, cfg, L, info):
    L = list(L)
    evs = [i for i, l in enumerate(L) if l[EV] is not None and l[EV][0] != "E"]
    if evs:
        i = rng.choice(evs)
        L[i] = _setc(L[i], EV, None)
    return cfg, L


def m_event_add(rng, cfg, L, info):
    L = list(L)
    free = [i for i, l in enumerate(L) if l[EV] is None]
    if not free:
        return cfg, L
    i = rng.choice(free)
    k = rng.random()
    if k < 0.35:
        e = ("R", rng.choice([0, 0xFFFFFFFF, rng.getrandbits(32), 0xFF, 0xFFFF]))
    elif k < 0.6:
        e = ("T", rng.getrandbits(32), rng.choice([1, 3, 15, 15, 2, 5, 12]))
    elif k < 0.9:
        e = ("C", rng.choice([0, 1, 3, 3, 2]), rng.choice([2, 3, 3, 1, 0]), 0, 0)
    else:
        e = ("E",)
    L[i] = _setc(L[i], EV, e)
    return cfg, L


def m_event_field(rng, cfg, L, info, speed3=False):
    L = list(L)
    evs = [i for i, l in enumerate(L) if l[EV] is not None and l[EV][0] != "E"]
    if not evs:
        return cfg, L
    i = rng.choice(evs)
    e = L[i][EV]
    if e[0] == "T":
        e = ("T", e[1] ^ (1 << rng.randrange(32)), e[2]) if rng.random() < 0.6 else \
            ("T", e[1], rng.choice([1, 3, 15, 2, 6, 7, 0, 12]))
    elif e[0] == "C":
        k = rng.random()
        if k < 0.4:
            e = ("C", rng.choice([0, 1, 2, 3, 4, 7, 300]), e[2], e[3], e[4])
        elif k < 0.8:
            e = ("C", e[1], rng.choice([0, 1, 2, 3]), e[3], e[4])
        else:
            e = ("C", e[1], e[2], rng.choice([0, 1, 2] + ([3] if speed3 else [])), rng.randint(0, 1))
    else:
        e = ("R", e[1] ^ (1 << rng.randrange(32)))
    L[i] = _setc(L[i], EV, e)
    return cfg, L


def m_stall(rng, cfg, L, info):
    L = list(L)
    a = rng.randrange(len(L))
    if info and rng.random() < 0.8:
        x = rng.choice(info)
        a = max(0, min(len(L) - 1, x["s"] + rng.randint(-2, 12)))
    col = rng.choice([TXS, RXS])
    for i in range(a, min(len(L), a + rng.choice([1, 1, 2, 5, 30]))):
        L[i] = _setc(L[i], col, 1)
    return cfg, L


def m_active(rng, cfg, L, info):
    L = list(L)
    a = rng.randrange(len(L))
    v = rng.randint(0, 1)
    for i in range(a, min(len(L), a + rng.choice([1, 3, 20, 200]))):
        L[i] = _setc(L[i], ACT, v)
    return cfg, L


def m_extra_clocks(rng, cfg, L, info):
    """extra SCK edges between the last sampling edge and the rising edge of csb, csb held low"""
    if not info:
        return cfg, list(L)
    x = rng.choice(info)
    H = cfg["clkdiv"] + 1
    n_edges = rng.choice([1, 2, 3, 16, 17, 32])
    i = min(len(L) - 1, x["r"] - 1)
    base = L[i]
    add = []
    lvl = base[SCK]
    for _ in range(n_edges):
        lvl = 1 - lvl
        add += [_setc(base, SCK, lvl)] * rng.choice([H, H, 1])
    tail = [_setc(base, SCK, lvl)] * rng.choice([0, 1, H, 5])
    recs = L[:i + 1] + add + tail + [_setc(l, SCK, l[SCK] ^ (lvl != base[SCK])) if False else l for l in L[i + 1:]]
    k = len(add) + len(tail)
    return cfg, _shift_events(L, recs, lambda j: j + k if j > i else j, rng.random() < 0.5)


def m_truncate(rng, cfg, L, info):
    """csb rises early (inside the transaction) and stays high / or never rises"""
    L = list(L)
    if not info:
        return cfg, L
    x = rng.choice(info)
    if rng.random() < 0.8:
        a = rng.randint(x["f"] + 1, max(x["f"] + 1, x["r"] - 1))
        for i in range(a, min(len(L), x["r"])):
            L[i] = (cfg["cpol"] if rng.random() < 0.5 else L[i][SCK], 1) + L[i][2:]
    else:
        for i in range(x["r"], len(L)):
            L[i] = _setc(L[i], CSB, 0)
    return cfg, L


def m_line0(rng, cfg, L, info):
    """activity on line 0: an event, sck = 1, or csb = 0"""
    L = list(L)
    k = rng.random()
    if k < 0.5:
        evs = [i for i, l in enumerate(L) if l[EV] is not None]
        if evs and L[0][EV] is None:
            i = evs[0] if rng.random() < 0.7 else rng.choice(evs)
            L[0] = _setc(L[0], EV, L[i][EV])
            L[i] = _setc(L[i], EV, None)
    elif k < 0.8:
        for i in range(rng.choice([1, 1, 2, 3])):
            L[i] = _setc(L[i], SCK, 1 - L[i][SCK])
    else:
        for i in range(rng.choice([1, 2, 20])):
            L[i] = _setc(L[i], CSB, 0)
    return cfg, L


def m_cfg(rng, cfg, L, info):
    cfg = dict(cfg)
    k = rng.choice(["cpol", "cpha", "csnlead", "csntrail", "csnidle", "clkdiv", "csntrail", "csnidle"])
    if k in ("cpol", "cpha"):
        cfg[k] ^= 1
    elif k == "clkdiv":
        cfg[k] = rng.choice([0, 1, 1 - (cfg[k] & 1), 2])
    else:
        cfg[k] = rng.choice([0, 1, 2, 3, 3, 5])
    return cfg, list(L)


def m_eot_early(rng, cfg, L, info):
    L = list(L)
    e = [i for i, l in enumerate(L) if l[EV] == ("E",)]
    if not e:
        return cfg, L
    i = e[0]
    j = max(0, i - rng.choice([1, 2, 5, 14, 15, 16, 17, 30, 60]))
    if L[j][EV] is None:
        L[i] = _setc(L[i], EV, None)
        L[j] = _setc(L[j], EV, ("E",))
    return cfg, L


def m_sck_inv(rng, cfg, L, info):
    return cfg, [_setc(l, SCK, 1 - l[SCK]) for l in L]


MUTATIONS = dict(flip_sck=m_flip_sck, flip_csb=m_flip_csb, flip_data=m_flip_data, oe=m_oe, dup=m_dup,
                 delete=m_del, event_move=m_event_move, event_drop=m_event_drop, event_add=m_event_add,
                 event_field=m_event_field, stall=m_stall, active=m_active, extra_clocks=m_extra_clocks,
                 truncate=m_truncate, line0=m_line0, cfg=m_cfg, eot_early=m_eot_early, sck_inv=m_sck_inv)


def mutate(rng, cfg, lines, info, names=None, n=None):
    used = []
    for _ in range(n or rng.choice([1, 1, 1, 2, 3])):
        name = rng.choice(names or list(MUTATIONS))
        cfg, lines = MUTATIONS[name](rng, cfg, lines, info)
        used.append(name)
    return cfg, lines, used


def randlines(rng, n=None, wide=False):
    cfg = rand_cfg(rng, wide)
    n = n or rng.randint(20, 160)
    lines = []
    sck, csb = 0, 1
    p_s, p_c, p_e = rng.choice([0.1, 0.3, 0.5]), rng.choice([0.01, 0.03, 0.1]), rng.choice([0.02, 0.06])
    for i in range(n):
        if rng.random() < p_s:
            sck ^= 1
        if rng.random() < p_c:
            csb ^= 1
        e = None
        if rng.random() < p_e:
            k = rng.random()
            e = ("T", rng.getrandbits(32), rng.choice([1, 3, 15])) if k < 0.3 else \
                ("C", rng.choice([0, 1, 3]), rng.choice([2, 3]), 0, 0) if k < 0.6 else \
                ("R", rng.choice([0, 0xFFFFFFFF, rng.getrandbits(32)])) if k < 0.92 else ("E",)
        lines.append((sck, csb, rng.getrandbits(4), rng.getrandbits(4), rng.choice([0xF, 0xF, rng.getrandbits(4)]),
                      int(rng.random() < 0.02), int(rng.random() < 0.02), rng.randint(0, 1), e))
    if rng.random() < 0.8:
        lines[-1] = lines[-1][:8] + (("E",),)
    return cfg, lines
