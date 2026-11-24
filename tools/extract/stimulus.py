#!/usr/bin/env python3
"""Stimulus classes for the differential tests of the derived PATTGEN models.

gen_jobs(version, seed, work, scale) returns a list of (class, group, trace, plan options,
chk_prediv). The six groups A to F are the classes of the independent audit
(docs/AUDIT_EXTRACTION.md Section 3.2; taken from the examiner's scratch script
build/audit_extract/aud_diff.py with the examiner's class definitions unchanged, here with seeds
chosen by the author of the study and a scale factor on the run counts):
  A  the 19 classes of checker_models/pattgen/xcheck/replay_diff.py on fresh configurations
  B  cfg.chk_prediv set (mon_pcl active): clean, stretched, shortened, random pcl
  C  events on the first trace line
  D  per-event action lines: monotone in sequence order, and arbitrary (some twice, some absent)
  E  random pins with random plans
  F  outside the hand port's scenario (N1, N2, B1, B2, A2 of FIDELITY.md Section 6)
CFG_CAP = (L, R) draws 85 % of the configurations with len <= L and reps <= R (the bounds of the
lowered model); the remaining 15 % keep the examiner's ranges and exercise the bound flag.
Base traces come from the cached RTL trace binary build/pattgen_rtl_<version>/trace_tb, which is
executed and never built here.
"""
import os, pathlib, random, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "checker_models/pattgen/xcheck"))
import replay_diff as RD   # noqa: E402
RP, VAL, T = RD.RP, RD.VAL, RD.T


def rtl(version, cfg, rng, work):
    """Run the cached RTL trace binary directly (no build)."""
    exe = ROOT / f"build/pattgen_rtl_{version}/trace_tb"
    full = dict(T.CFG_DEFAULT); full.update(cfg)
    clr_lag, dis_lag = rng.randint(3, 8), rng.randint(9, 14)
    n = VAL.EN_AT + 2 * (full["prediv"] + 1) * (full["len"] + 1) * (full["reps"] + 1) + 1 + max(clr_lag, dis_lag) + 12
    raw = work / f"raw_{os.getpid()}.txt"
    args = [str(exe)] + [f"+{k}={full[k]}" for k in T.CFG_KEYS if k != "data"] + [f"+data={full['data']:x}"] + \
           [f"+n_cycles={n}", f"+en_at={VAL.EN_AT}", f"+clr_lag={clr_lag}", f"+dis_lag={dis_lag}", f"+out={raw}"]
    subprocess.run(args, check=True, capture_output=True)
    cyc = [tuple(int(x) for x in l.split()) for l in raw.read_text().splitlines() if l.strip()]
    raw.unlink()
    return T.Trace(full, cyc)


def _small_cfg(rng):
    return dict(prediv=rng.randint(0, 2), len=rng.randint(0, 5), reps=rng.randint(0, 1), data=rng.getrandbits(64),
                polarity=rng.randint(0, 1))


def _my_cfg(rng):
    c = dict(prediv=rng.choice([0, 0, 1, 2, 3, 6, 9]), len=rng.choice([0, 1, 2, 7, 31, 32, 33, 62, 63, rng.randint(0, 63)]),
             reps=rng.choice([0, 0, 1, 2, 5]), data=rng.choice([0, (1 << 64) - 1, rng.getrandbits(64)]),
             polarity=rng.randint(0, 1))
    if rng.random() < 0.15:
        c["inact_pcl"], c["inact_pda"] = rng.randint(0, 1), rng.randint(0, 1)
    return c


CFG_CAP = None      # (max len, max reps): 85 % of the configurations are drawn inside these bounds


def _cap(c, rng):
    if CFG_CAP is not None and rng.random() < 0.85:
        c["len"], c["reps"] = c["len"] % (CFG_CAP[0] + 1), c["reps"] % (CFG_CAP[1] + 1)
    return c


def small_cfg(rng):
    return _cap(_small_cfg(rng), rng)


def my_cfg(rng):
    return _cap(_my_cfg(rng), rng)


def setc(c, col, v):
    return VAL.setcol(c, col, v)


def gen_jobs(version, seed, work, scale=1):
    rng = random.Random(seed)
    jobs = []  # (class, group, trace, plan_kw, chk_prediv)

    def add(cls, grp, t, kw=None, chkp=False):
        jobs.append((cls, grp, t, dict(kw or {}), chkp))

    # A. classes of replay validation + of the hand port's differential, fresh configurations
    k = 0
    for ci in range(40 * scale):
        base = rtl(version, my_cfg(rng), rng, work)
        g = VAL.geometry(base.cfg)
        for _ in range(3):
            cname, fn = RD.CLASSES[k % len(RD.CLASSES)]; k += 1
            t, opts = fn(base, g, rng)
            kw = dict(RD.rand_plan(rng, t, g)); kw.update(opts)
            add(cname, "A_std", t, kw)
    # B. mon_pcl: chk_prediv on random configurations, with stretch / random pcl / none, varied plans
    for ci in range(60 * scale):
        base = rtl(version, my_cfg(rng) if ci % 2 else small_cfg(rng), rng, work)
        g = VAL.geometry(base.cfg)
        E, P, N, D = g
        kind = ci % 5
        if kind == 0:
            t, name = base.copy(), "chkp_clean"
        elif kind == 1:
            t, name = VAL.p_pcl_stretch(base, g), "chkp_stretch"
        elif kind == 2:
            t, _ = RD.p_rand_pcl(base, g, rng); name = "chkp_rand_pcl"
        elif kind == 3:   # stretch at a random bit, random number of duplicated lines
            t = base.copy(); i = E + 1 + rng.randrange(N) * P + rng.randrange(P)
            for _ in range(rng.randint(1, 3)):
                t.cycles.insert(i, t.cycles[i])
            name = "chkp_stretch_any"
        else:             # one line removed: a period one cycle short
            t = base.copy(); i = E + 1 + rng.randrange(N) * P + rng.randrange(P)
            del t.cycles[i]
            name = "chkp_shorten"
        kw = {}
        r = rng.random()
        if r < 0.3:
            kw["at"] = {"agent": rng.randint(0, E + N * P)}      # chk_prediv set while pcl is running
        elif r < 0.5:
            kw["cfg_at"] = rng.randint(-1, 4)
        if rng.random() < 0.3:
            kw["done_lag"] = rng.randint(2, 6)
        add(name, "B_mon_pcl", t, kw, True)
    # C. events on the first trace line
    for ci in range(50 * scale):
        base = rtl(version, small_cfg(rng) if ci % 3 else my_cfg(rng), rng, work)
        g = VAL.geometry(base.cfg); E, P, N, D = g
        t = base.copy(); kw = {}; at = {}
        kind = ci % 5
        if kind == 0:      # pcl high on line 0 only / first lines, any polarity
            for i in range(rng.choice([1, 1, 2, 3])):
                t.cycles[i] = setc(setc(t.cycles[i], T.PCL, 1), T.PDA, rng.randint(0, 1))
            name = "l0_pcl_edge"
        elif kind == 1:    # pattern shifted to start on line 0: enable before line 0, cfg pre
            t.cycles = t.cycles[E:]
            kw["cfg_at"] = -1
            name = "l0_pattern_at_0"
        elif kind == 2:    # every sequence-side action that exists placed on line 0
            t.cycles = t.cycles[E - 1:]
            kw["cfg_at"] = -1; at["agent"] = 0; at["en"] = 0
            name = "l0_agent_en_at_0"
        elif kind == 3:    # done read on line 0 (stale stop), poll on line 1
            at["rd1"] = [0, D + rng.randint(2, 5)]; kw["poll_at"] = [rng.randint(1, 3)]
            for i in range(2):
                t.cycles[i] = setc(t.cycles[i], T.PCL, rng.randint(0, 1))
            name = "l0_rd1_at_0"
        else:              # chk_prediv with agent before line 0 and a pcl edge on line 0
            t.cycles[0] = setc(t.cycles[0], T.PCL, 1 - base.cfg["polarity"])
            t.cycles[1] = setc(t.cycles[1], T.PCL, base.cfg["polarity"])
            kw["cfg_at"] = -1
            add("l0_chkp_edge", "C_line0", t, kw, True)
            continue
        if at:
            kw["at"] = at
        add(name, "C_line0", t, kw)
    # D. per-event write cycles: every action line drawn independently
    for ci in range(100 * scale):
        base = rtl(version, small_cfg(rng) if ci % 4 else my_cfg(rng), rng, work)
        g = VAL.geometry(base.cfg); E, P, N, D = g
        t = base.copy(); n = len(t.cycles); at = {}
        if ci % 2 == 0:
            # order-preserving: monotone random lines, sequence order kept
            names = [x for x in RP.ORDER[version] if x != "rd0"]
            lines = sorted(rng.randint(-1, n - 1) for _ in names)
            for a, l in zip(names, lines):
                at[a] = l
            name = "ev_monotone"
        else:
            # arbitrary: each action anywhere, some actions twice, some missing
            for a in RP.ORDER[version]:
                r = rng.random()
                if r < 0.15:
                    continue
                at[a] = [rng.randint(-1, n - 1) for _ in range(2 if r > 0.85 else 1)]
                if len(at[a]) == 1:
                    at[a] = at[a][0]
            name = "ev_arbitrary"
        # keep actions that have no "before line 0" meaning in the port harmless: the replay accepts -1
        add(name, "D_timing", t, {"at": at}, rng.random() < 0.2)
    # E. fully random pins with the default or a random plan
    for ci in range(50 * scale):
        base = rtl(version, small_cfg(rng), rng, work)
        g = VAL.geometry(base.cfg); E, P, N, D = g
        t = base.copy()
        dens = rng.choice([0.05, 0.2, 0.5])
        for i in range(len(t.cycles)):
            if rng.random() < dens:
                t.cycles[i] = setc(t.cycles[i], T.PCL, rng.randint(0, 1))
            if rng.random() < dens:
                t.cycles[i] = setc(t.cycles[i], T.PDA, rng.randint(0, 1))
        add("rand_pins", "E_randpins", t, dict(RD.rand_plan(rng, t, g)), rng.random() < 0.2)
    # F. outside the hand port's scenario (FIDELITY.md Section 6: N1, N2, B1, B2; A2 static cfg)
    for ci in range(70 * scale):
        base = rtl(version, small_cfg(rng), rng, work)
        g = VAL.geometry(base.cfg); E, P, N, D = g
        t = base.copy(); at = {}; kw = {}
        kind = ci % 7
        if kind == 0:      # N1: enable write and done read on one line
            l = rng.randint(E, D + 4); at["en"] = l; at["rd1"] = l; name = "oob_N1_en_rd1"
        elif kind == 1:    # N1: done read and disable on one line
            l = D + rng.randint(2, 5); at["rd1"] = l; at["dis"] = l; name = "oob_N1_rd1_dis"
        elif kind == 2:    # N1: read 0 and read 1 on one line
            l = D + rng.randint(2, 5); at["rd1"] = l; at["rd0"] = l; name = "oob_N1_rd0_rd1"
        elif kind == 3:    # N2: done read and channel_done = 0 on one line
            l = D + rng.randint(2, 5); at["rd1"] = l; at["cd0"] = l; name = "oob_N2_rd1_cd0"
        elif kind == 4:    # B1: six bursts, items published, one expectation only
            burst = t.cycles[E:D + 3]
            head, cyc, cd1 = t.cycles[:E], [], []
            for b in range(6 + rng.randint(0, 2)):
                cyc += burst
                cd1.append(E + len(cyc) - 1)
            t.cycles = head + cyc + [t.cycles[-1]] * 6
            at["cd1"] = cd1; at["rd1"] = [cd1[0]] if rng.random() < 0.5 else []
            at["dis"] = len(t.cycles) - 3; at["clr"] = len(t.cycles) - 4
            name = "oob_B1_items"
        elif kind == 5:    # B2: sixteen or more expectations, no pin activity
            m = 16 + rng.randint(0, 3)
            row = (0, 0, base.cfg["polarity"], 0)
            t.cycles = [row] * (E + 3 * m + 6)
            at["en"] = [E + 3 * j for j in range(m)]
            at["rd1"] = [E + 3 * j + 1 for j in range(m)]
            at["cd1"] = []; at["clr"] = len(t.cycles) - 2; at["dis"] = len(t.cycles) - 1
            name = "oob_B2_exp"
        else:              # A2 violated: configuration writes after the enable write
            for a in rng.sample(["size", "data0", "data1", "prediv"], rng.randint(1, 3)):
                at[a] = rng.randint(E + 1, D + 1)
            name = "oob_A2_late_cfg"
        kw["at"] = at
        add(name, "F_oob", t, kw)
    return jobs
