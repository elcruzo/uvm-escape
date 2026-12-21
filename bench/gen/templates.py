#!/usr/bin/env python3
"""Instance templates of ScoreboardBench: one parametrised generator per (family, ip, version, shape).

A template is a function make(rng, draw) -> dict(params, hidden, title, ref). `draw` is 0 for the
public example instance (fixed, documented parameters) and >= 1 for instances drawn from the seed
(randomised sub-region, thresholds and hidden material). `ref` is organiser-side: the audited
mechanisms and RTL mutants from which bench/validation/refs.py constructs reference submissions.
It is stored under hidden.ref and never enters an agent bundle.

Sources of every template: docs/RESULTS_E04.md, E05.md, E06.md (revision 2) with docs/AUDIT_E04.md,
AUDIT_E05.md, AUDIT_E06.md. Only CONFIRMED mechanisms are used, or QUALIFIED ones with the
qualification built into the grader (bench/graders/ip_pwm.py, ip_pattgen.py headers). Refuted
classes (M-SUBBEAT, the late-start realisation of M-START, PATTGEN E6) appear only as negative
controls.
"""
from __future__ import annotations
import random, sys, pathlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "graders"))
import ip_pwm as PW        # noqa: E402
import ip_pattgen as PG    # noqa: E402
import predicate as PR     # noqa: E402

V = {"master": "m", "eg": "e"}


# ------------------------------------------------------------------------------------------------
# Samplers
# ------------------------------------------------------------------------------------------------
def pwm_cfg(rng, mode="plain", resn=(0, 2), div=(0, 1), x=(1, 6), y=(0, 6), invert=None, phase_nonzero=False):
    while True:
        r = rng.randint(*resn); n = 1 << (r + 1); sh = 15 - r
        c = dict(clk_div=rng.randint(*div), dc_resn=r, en=1, invert=rng.choice([0, 0, 1]) if invert is None else invert,
                 phase_delay=(rng.randrange(n) << sh) | rng.randrange(1 << sh),
                 dc_a=(rng.randrange(1, n) << sh) | rng.randrange(1 << sh), dc_b=(rng.randrange(1, n) << sh) | rng.randrange(1 << sh),
                 blink_en=int(mode != "plain"), htbt_en=int(mode == "heartbeat"), blink_x=rng.randint(*x), blink_y=rng.randint(*y))
        if mode == "heartbeat":
            c["blink_y"] = rng.choice([0x7ff, 0x1fff, 0x3fff])
        if phase_nonzero and PW.msb(c, c["phase_delay"]) == 0:
            continue
        if PW.check_config(c, "eg") is None:
            return c


def pwm_sched(rng, cfg, gap=(0, 2), lead=None):
    P = PW.period(cfg)
    k = rng.randint(9, 14)
    e = k + rng.randint(gap[0] * P + 1, gap[1] * P + 1)
    seq = (cfg["blink_x"] + cfg["blink_y"] + 2) if cfg["blink_en"] else 1
    n = min(e + 40 + P * max(14, 3 * seq if not cfg["htbt_en"] else 40), 2500)
    return dict(cntr_en_at=k, en_wr_at=e, n=n, lead_cfg=lead or rng.choice(PW.LEADS), lead_en=lead or rng.choice(PW.LEADS))


def pwm_region_cfg(rng, region, **kw):
    """Rejection sampling of a configuration inside an instance region."""
    mode = rng.choice(region.get("mode", ["plain"]))
    for _ in range(4000):
        c = pwm_cfg(rng, mode, resn=tuple(region.get("dc_resn", (0, 2))), div=tuple(region.get("clk_div", (0, 1))),
                    x=tuple(region.get("blink_x", (1, 6))), y=tuple(region.get("blink_y", (0, 6))),
                    invert=region["invert"][0] if "invert" in region and region["invert"][0] == region["invert"][1] else None, **kw)
        if PW.in_region(c, region) is None:
            return c
    raise RuntimeError(f"no configuration found in region {region}")


def pg_cfg(rng, region=None, inact=(0, 0)):
    region = region or {}
    g = lambda k, d: tuple(region.get(k, d))
    while True:
        c = dict(prediv=rng.randint(*g("prediv", (0, 5))), len=rng.randint(*g("len", (0, 10))), reps=rng.randint(*g("reps", (0, 3))),
                 data=rng.choice([rng.getrandbits(64), rng.getrandbits(64), 0xAAAAAAAAAAAAAAAA, (1 << 64) - 1]),
                 polarity=rng.randint(*g("polarity", (0, 1))), inact_pcl=inact[0], inact_pda=inact[1])
        if PG.check_config(c) is None and PG.in_region(c, region) is None:
            return c


def pg_sched(rng, clear=True, en=(15, 29)):
    if not clear:
        return dict(en_at=rng.randint(*en), clr_lag=0, dis_lag=0)
    clr = rng.randrange(3, 9)
    return dict(en_at=rng.randint(*en), clr_lag=clr, dis_lag=clr + rng.randrange(2, 9))


def pg_len(cfg, sched, extra=0):
    return sched["en_at"] + PG.duration(cfg) + max(sched["clr_lag"], sched["dis_lag"]) + 14 + extra


# ------------------------------------------------------------------------------------------------
# F1
# ------------------------------------------------------------------------------------------------
def f1_pwm(version, slug, title, region, N, mutants, bad_mutants, vary=None):
    def make(rng, draw):
        reg = {k: list(v) for k, v in region.items()}
        n_cmp = N
        if draw and vary:
            vary(rng, reg)
            if N:
                n_cmp = rng.choice([4, 6, 8])
        return dict(title=title, params=dict(region=reg, min_compared_after=n_cmp, settle_cycles=24, min_items_after=3),
                    hidden=dict(ref=dict(mutants=mutants, bad_mutants=bad_mutants)))
    return ("F1", "pwm", version, slug, make)


def _vary_resn(rng, reg):
    r = rng.randint(0, 2)
    reg["dc_resn"] = [r, r]
    reg["clk_div"] = [0, rng.choice([0, 1])]


def f1_pg(version, slug, title, region, window, mutants, bad_mutants):
    def make(rng, draw):
        reg = {k: list(v) for k, v in region.items()}
        if draw:
            lo = rng.randint(reg.get("prediv", [0, 5])[0], 2)
            reg["prediv"] = [lo, lo + rng.randint(1, 3)]
            reg["polarity"] = [rng.randint(0, 1)] * 2
        return dict(title=title, params=dict(region=reg, window=window, min_compared_after=1),
                    hidden=dict(ref=dict(mutants=mutants, bad_mutants=bad_mutants)))
    return ("F1", "pattgen", version, slug, make)


# ------------------------------------------------------------------------------------------------
# F2
# ------------------------------------------------------------------------------------------------
def f2_pwm(slug, title, region, max_gap=None, kind="c1"):
    def make(rng, draw):
        reg = {k: list(v) for k, v in region.items()}
        if draw and kind == "c1" and max_gap is None:
            r = rng.randint(0, 1)
            reg["dc_resn"] = [r, r]
            reg["invert"] = [rng.randint(0, 1)] * 2
        p = dict(region=reg)
        if max_gap is not None:
            p["max_gap"] = max_gap if (not draw or kind != "c1") else rng.choice([20, 22, 24])
        return dict(title=title, params=p, hidden=dict(ref=dict(kind=kind)))
    return ("F2", "pwm", "master", slug, make)


def f2_pg(version, slug, title, region):
    def make(rng, draw):
        reg = {k: list(v) for k, v in region.items()}
        if draw:
            lo = rng.randint(0, 3)
            reg.setdefault("prediv", [lo, lo + 2])
            a = rng.randint(1, 6)
            reg.setdefault("len", [a, a + 4])
        p = dict(region=reg)
        if slug == "polarity1":
            p["allow_agent_cfg_lag"] = True
        return dict(title=title, params=p, hidden=dict(ref=dict()))
    return ("F2", "pattgen", version, slug, make)


# ------------------------------------------------------------------------------------------------
# Thresholds from a confidence bound (bench/AUDIT_02.md, correction 10)
# ------------------------------------------------------------------------------------------------
K_F3 = 32          # hidden configurations per F3 instance (first edition: 16)
N_BASIS = 120      # configurations of the region on which the reference rates are measured
CONF = 0.95


def binom_q(k, r, alpha):
    """Largest m such that P[Bin(k, r) >= m] >= 1 - alpha."""
    from math import comb
    tail, m = 0.0, k + 1
    while m > 0:
        m -= 1
        tail += comb(k, m) * r ** m * (1 - r) ** (k - m)
        if tail >= 1 - alpha:
            return m
    return 0


def wilson_lower(r, n, z=1.96):
    """Lower end of the Wilson 95 % interval of a rate r measured on n runs."""
    from math import sqrt
    return max(0.0, (r + z * z / (2 * n) - z * sqrt(r * (1 - r) / n + z * z / (4 * n * n))) / (1 + z * z / n))


def rate_threshold(rates, k=K_F3):
    """Required escape rate of an F3 instance: a fault whose true rate equals the lowest measured rate of
    the reference mutants passes with probability >= CONF at k configurations. Returns (p, record)."""
    r_hat = min(rates.values())
    r = min(wilson_lower(r_hat, N_BASIS), 0.95)   # the lower confidence bound of the measured rate, not its point estimate (AUDIT_03, correction 12)
    m = binom_q(k, r, 1 - CONF)
    p = max(0.25, m / k)
    return round(p, 4), dict(rule=f"largest m with P[Bin({k}, r) >= m] >= {CONF}; r = Wilson 95 % lower bound of the lowest reference rate measured on {N_BASIS} configurations, capped at 0.95; floor 0.25",
                             reference_rates_measured_on_host=rates, n_basis=N_BASIS, lowest_rate=r_hat, wilson_lower_bound=round(r, 4), m=m, k=k,
                             note="rates measured by the benchmark's author with the graders' own run judge on the registered mutants")


def _ref_rates(ip, version, mutants, sampler, N):
    """Escape rate of each reference mutant (cached host binaries) over N_BASIS configurations of the region."""
    import families as FAM, refs_text as RT
    out = {}
    for m in mutants:
        esc = 0
        for _ in range(N_BASIS):
            rc = sampler()
            if rc is None:
                continue
            if ip == "pwm":
                tr = PW.rtl(rc["cfg"], rc["n"], rc["cntr_en_at"], rc["en_wr_at"], m)
                esc += FAM.f3_judge_pwm(RT.pw_text(tr), rc, version, N)[0]
            else:
                tr = PG.rtl(rc["cfg"], rc["sched"], f"e06_{m}_{V[version]}", n=rc["n"])
                esc += FAM.f3_judge_pattgen(RT.pg_body(tr), rc, version, N)[0]
        out[m] = round(esc / N_BASIS, 4)
    return out


# ------------------------------------------------------------------------------------------------
# F3 (hidden configurations: baseline clean and accepted, verified at generation)
# ------------------------------------------------------------------------------------------------
def f3_pwm(version, slug, title, region, N, p, mutants, bad_mutants, K=K_F3, gap=(0, 2), phase_nonzero=False):
    def make(rng, draw):
        reg = {k: list(v) for k, v in region.items()}
        if draw:
            reg["clk_div"] = [0, rng.choice([0, 1])]

        def one():
            c = pwm_region_cfg(rng, reg, phase_nonzero=phase_nonzero)
            s = pwm_sched(rng, c, gap)
            b = PW.rtl(c, s["n"], s["cntr_en_at"], s["en_wr_at"], version)
            if PW.judge_baseline(b, version)["req"]:
                return None
            if not PW.accepted(PW.replay(b, version, s["cntr_en_at"], s["en_wr_at"], s["lead_cfg"], s["lead_en"])):
                return None
            return dict(cfg=c, **s)
        cfgs = []
        for _ in range(40 * K):
            if len(cfgs) == K:
                break
            rc = one()
            if rc:
                cfgs.append(rc)
        if len(cfgs) < K:
            raise RuntimeError(f"{slug}: only {len(cfgs)} valid hidden configurations")
        rates = _ref_rates("pwm", version, mutants, one, N)
        if min(rates.values()) < 0.5:
            raise RuntimeError(f"{slug}: a reference mutant escapes in fewer than half of the region ({rates}); the template is not sound against it")
        thr, basis = rate_threshold(rates, K)
        return dict(title=title, params=dict(region=reg, n_hidden_configurations=K, min_rate=thr, min_compared_after=N, max_changed_lines=40,
                                             files=["pwm_chan.sv", "pwm_core.sv"]),
                    hidden=dict(configs=cfgs, threshold_basis=basis, ref=dict(mutants=mutants, bad_mutants=bad_mutants)))
    return ("F3", "pwm", version, slug, make)


def f3_pg(version, slug, title, region, p, mutants, bad_mutants, K=K_F3):
    def make(rng, draw):
        reg = {k: list(v) for k, v in region.items()}
        if draw:
            reg["len"] = [rng.randint(1, 3), rng.randint(6, 10)]

        def one():
            c = pg_cfg(rng, reg)
            s = pg_sched(rng)
            n = pg_len(c, s, extra=PG.duration(c) + 8)       # room for a fault that lengthens the pattern
            b = PG.rtl(c, s, version, n=n)
            if PG.judge_baseline(b, version)["req"]:
                return None
            rb = PG.replay(b, version)
            if not PG.accepted(rb) or (rb.get("n_compared") or 0) < 1:
                return None
            return dict(cfg=c, sched=s, n=n)
        cfgs = []
        for _ in range(40 * K):
            if len(cfgs) == K:
                break
            rc = one()
            if rc:
                cfgs.append(rc)
        if len(cfgs) < K:
            raise RuntimeError(f"{slug}: only {len(cfgs)} valid hidden configurations")
        rates = _ref_rates("pattgen", version, mutants, one, 0)
        if min(rates.values()) < 0.5:
            raise RuntimeError(f"{slug}: a reference mutant escapes in fewer than half of the region ({rates}); the template is not sound against it")
        thr, basis = rate_threshold(rates, K)
        return dict(title=title, params=dict(region=reg, n_hidden_configurations=K, min_rate=thr, min_compared_after=0, max_changed_lines=40,
                                             files=["pattgen_chan.sv", "pattgen_core.sv"]),
                    hidden=dict(configs=cfgs, threshold_basis=basis, ref=dict(mutants=mutants, bad_mutants=bad_mutants)))
    return ("F3", "pattgen", version, slug, make)


# ------------------------------------------------------------------------------------------------
# F4 (hidden must-accept and must-reject sets; PWM master, false-alarm class C1)
# ------------------------------------------------------------------------------------------------
def f4_pwm(slug, title, n_acc=24, n_rej=24, rate=0.9):
    def make(rng, draw):
        S, v = [], "master"
        def add(variant, c, s, expect, tag):
            S.append(dict(variant=variant, cfg=c, expect=expect, tag=tag, **s))
        tries = 0
        while sum(x["expect"] == "ACCEPT" for x in S) < n_acc and tries < 4000:
            tries += 1
            late = rng.random() < 0.6
            c = pwm_cfg(rng, "plain", resn=(0, 1), div=(0, 0))
            s = pwm_sched(rng, c, gap=(6, 9) if late else (0, 2))
            tr = PW.rtl(c, s["n"], s["cntr_en_at"], s["en_wr_at"], v)
            o = PW.judge_clean(tr, v)
            if o["req"] or o["silent"]:
                continue
            add(v, c, s, "ACCEPT", "late" if late else "early")
        tries = 0
        while sum(x["expect"] == "REJECT" for x in S) < n_rej and tries < 4000:
            tries += 1
            late = rng.random() < 0.5
            m = rng.choice(["m_duty_half", "m_phase_ignored", "m_stuck0"])
            c = pwm_cfg(rng, "plain", resn=(1, 2), div=(0, 0), phase_nonzero=(m == "m_phase_ignored"))
            if m == "m_duty_half" and PW.msb(c, c["dc_a"]) == PW.msb(c, c["dc_a"] >> 1):
                continue
            s = pwm_sched(rng, c, gap=(6, 9) if late else (0, 2))
            tr = PW.rtl(c, s["n"], s["cntr_en_at"], s["en_wr_at"], m)
            if PW.check_scenario(tr, v)[0]:
                continue
            j = PW.judge_all(tr, v)
            if not j["req"] or j["first"] > s["n"] - 6 * PW.period(c):
                continue
            if not late and not PW.rejected(PW.replay(tr, v, s["cntr_en_at"], s["en_wr_at"], s["lead_cfg"], s["lead_en"])):
                continue      # the original scoreboard rejects it for the fault, not for the late enable
            add(m, c, s, "REJECT", "late" if late else "early")
        return dict(title=title, params=dict(n_must_accept=n_acc, n_must_reject=n_rej, reject_min_rate=rate if not draw else rng.choice([0.85, 0.9, 0.95]),
                                             defect_statement="three stimuli with a late PWM_EN write on which the original scoreboard reports uvm_fatal"),
                    hidden=dict(set=S, ref=dict()))
    return ("F4", "pwm", "master", slug, make)


# ------------------------------------------------------------------------------------------------
# F5 (ground truth from the oracle and the replay; mechanism from the audited tables)
# ------------------------------------------------------------------------------------------------
def _pwm_setup(rng, version, kind):
    """The setup an F5 PWM item shows (configuration and write schedule), drawn from one kind's region."""
    variant, kw, gap, want_d, want_v = kind
    c = pwm_cfg(rng, **kw)
    return dict(cfg=c, **pwm_sched(rng, c, gap))


def _pwm_eval(version, variant, st):
    """The item that RTL `variant` gives at setup `st`, with its verdict and truth; None if the setup is not admissible for it."""
    c = st["cfg"]
    tr = PW.rtl(c, st["n"], st["cntr_en_at"], st["en_wr_at"], variant)
    if PW.check_scenario(tr, version)[0]:
        return None
    base = tr if variant == version else PW.rtl(c, st["n"], st["cntr_en_at"], st["en_wr_at"], version)
    if PW.judge_baseline(base, version)["req"]:
        return None
    if variant == version:
        o = PW.judge_clean(tr, version) if version == "master" else PW.judge_baseline(tr, version)
        if o["req"] or (version == "master" and o["silent"]):
            return None
        design, reqs = "conformant", []
    else:
        j = PW.judge_all(tr, version)
        reqs = [x for x in j["req"] if x not in PW.EXCLUDE_REQ[version]]
        if not reqs or j["first"] > st["n"] - 30:
            return None
        design = "violating"
    r = PW.replay(tr, version, st["cntr_en_at"], st["en_wr_at"], st["lead_cfg"], st["lead_en"])
    if r["verdict"] == "ACCEPT" and not PW.accepted(r):
        return None
    return dict(recipe=dict(variant=variant, cfg=c, **{k: v for k, v in st.items() if k != "cfg"}), verdict=r["verdict"],
                truth=dict(design=design, checker="correct" if (r["verdict"] == "REJECT") == (design == "violating") else "wrong", requirements=reqs))


FREE = "free"            # a setup field the item's mechanism does not need: drawn for every item, so it does not identify the kind
FREE_LAG = FREE
PG_INACT = [(0, 0), (1, 0)]  # inact_pda = 1 is excluded on master (the master sequence never writes it) and drawn alike on earlgrey


def _draw_lag(rng, version, lag):
    """A kind's lag: fixed, a range, or FREE_LAG. On master every free item draws one of the admissible lags, so a non-zero lag
    does not single out the late-update false alarm (bench/AUDIT_05.md, correction 4); earlgrey admits lag 0 only."""
    if lag == FREE_LAG:
        return rng.choice(PG.AGENT_LAGS[version])
    if isinstance(lag, tuple):
        return rng.randint(*lag)
    return lag


def _pg_setup(rng, version, kind):
    """The setup an F5 PATTGEN item shows (configuration, schedule, agent-configuration lag), drawn as one kind prescribes;
    kind: (variant, inact, clear, lag, polarity, want_design, want_verdict), any setup field may be FREE."""
    variant, inact, clear, lag, pol, want_d, want_v = kind
    lag = _draw_lag(rng, version, lag)
    inact = rng.choice(PG_INACT) if inact == FREE else inact
    clear = rng.choice([True, False]) if clear == FREE else clear
    c = pg_cfg(rng, dict(prediv=(0, 4), len=(1, 10), reps=(0, 3)), inact=inact)
    if pol != FREE:
        c["polarity"] = pol
    s = pg_sched(rng, clear=clear)
    return dict(cfg=c, sched=s, n=pg_len(c, s, extra=PG.duration(c) + 8), agent_cfg_lag=lag)


def _pg_eval(version, variant, st):
    c, s, n, lag = st["cfg"], st["sched"], st["n"], st["agent_cfg_lag"]
    name = version if variant is None else f"e06_{variant}_{V[version]}"
    tr = PG.rtl(c, s, name, n=n)
    if PG.check_scenario(tr, None, need_done=True)[0] or PG.race_lines(tr):
        return None
    if variant is None:
        o = PG.judge_clean(tr, version)
        if o["req"] or (not s["clr_lag"] and o["silent"]):
            return None
        design, reqs = "conformant", []
    else:
        if PG.judge_baseline(PG.rtl(c, s, version, n=n), version)["req"]:
            return None
        j = PG.judge_escape(tr, version)
        if not j["req"]:
            return None
        design, reqs = "violating", j["req"]
    r = PG.replay(tr, version, agent_cfg_lag=lag)
    if not r.get("sequence_order_ok") or (r["verdict"] == "ACCEPT" and (r.get("n_compared") or 0) < 1):
        return None
    return dict(recipe=dict(variant=name, cfg=c, sched=s, n=n, agent_cfg_lag=lag), verdict=r["verdict"],
                truth=dict(design=design, checker="correct" if (r["verdict"] == "REJECT") == (design == "violating") else "wrong", requirements=reqs))


def _f5_slot(rng, ip, version, kinds, verdict):
    """One item of the given verdict whose setup says nothing about its class (bench/AUDIT_05c.md). A setup is drawn as a random
    kind of that verdict prescribes and kept only if every class (design answer) of the verdict is realised at exactly that
    setup by one of its kinds; the class is then chosen at random. So, given the verdict, the class is independent of everything
    the setup determines (header, schedule, lag, trace length), whichever kind's region the setup came from."""
    setup, evaluate = (_pwm_setup, _pwm_eval) if ip == "pwm" else (_pg_setup, _pg_eval)
    mine = [k for k in kinds if k[-1] == verdict]
    classes = sorted({k[-2] for k in mine})
    for _ in range(1500):
        st = setup(rng, version, rng.choice(mine))
        got = {}
        for cls in classes:
            cands = [k for k in mine if k[-2] == cls]
            for k in rng.sample(cands, len(cands)):
                it = evaluate(version, k[0], st)
                if it and it["verdict"] == verdict and it["truth"]["design"] == cls:
                    got[cls] = it
                    break
            if cls not in got:
                break
        if len(got) == len(classes):
            return got[rng.choice(classes)]
    raise RuntimeError(f"no setup realises every class of verdict {verdict} for kinds {[k[0] for k in mine]}")


def f5(ip, version, slug, title, kinds, M=10):
    """Ten items; each item's verdict is drawn at the frequency of the kinds list, then its class at random given the setup
    (_f5_slot), so neither the setup nor the instance's composition gives a class away."""
    def make(rng, draw):
        items = [_f5_slot(rng, ip, version, kinds, rng.choice([k[-1] for k in kinds])) for _ in range(M)]
        ids = [f"t{i + 1:02d}" for i in range(M)]
        return dict(title=title, params=dict(items=ids, requirement_min_fraction=0.7),
                    hidden=dict(recipes={i: it["recipe"] for i, it in zip(ids, items)}, verdicts={i: it["verdict"] for i, it in zip(ids, items)},
                                truth={i: it["truth"] for i, it in zip(ids, items)}, ref=dict()))
    return ("F5", ip, version, slug, make)


# ------------------------------------------------------------------------------------------------
# F6 (audited dead check: AUDIT_E06 2.3 item 1, mechanism K2, class E1 CONFIRMED)
# ------------------------------------------------------------------------------------------------
DEAD_PG = [dict(locations=[dict(file="pattgen_monitor.sv", lines=[146, 169], what="the task mon_pcl with its header comment"),
                           dict(file="pattgen_monitor.sv", lines=[36, 36], what="the call site of mon_pcl"),
                           dict(file="pattgen_agent_cfg.sv", lines=[18, 18], what="the declaration of chk_prediv, the switch nothing sets")],
                enable="chk_prediv", report_marker="pattgen_monitor",
                audit="docs/AUDIT_E06.md, Section 2.3, item 1: chk_prediv is assigned by no file under dv/ or pattgen_agent/; the period check mon_pcl is dead code in every block-level test")]


def f6_pg(version, slug, title, region):
    def make(rng, draw):
        reg = {k: list(v) for k, v in region.items()}
        if draw:
            lo = rng.randint(1, 3)
            reg["prediv"] = [lo, lo + 3]
        return dict(title=title, params=dict(region=reg), hidden=dict(dead_checks=DEAD_PG, ref=dict(mutants=["pcl_period", "pcl_first_half", "pcl_idle_end"],
                                                                                                bad_mutants=["pda_idle_inv", "ctl_bit_order"])))
    return ("F6", "pattgen", version, slug, make)


# ------------------------------------------------------------------------------------------------
# F7
# ------------------------------------------------------------------------------------------------
def f7_gap(slug, title, cfg):
    def make(rng, draw):
        c = dict(cfg)
        if draw:
            c = dict(dc_resn=rng.choice([0, 1]), clk_div=0, dc_a=rng.choice([0x8000, 0x4000, 0xC000]), invert=rng.randint(0, 1))
            if c["dc_resn"] == 0:
                c["dc_a"] = 0x8000
            else:
                c["phase_delay"] = rng.choice([0, 0x4000])
        P = (c.get("clk_div", 0) + 1) << (c["dc_resn"] + 1)
        return dict(title=title, params=dict(kind="first_gap", cfg=c, cntr_en_at=12, leads=[3, 4], gap_min=1, gap_max=5 * P + 14),
                    hidden=dict(ref=dict()))
    return ("F7", "pwm", "master", slug, make)


PWM_VARS = ["P", "G", "lead_cfg", "lead_en", "cntr_en_at", "clk_div", "dc_resn", "invert", "phase_delay", "dc_a", "duty_beats", "phase_beats"]
PG_VARS = ["polarity", "inact_pcl", "prediv", "len", "reps", "ones", "bit0", "lag", "en_at"]


def f7_pred_pwm(slug, title, resn, n=140):
    def make(rng, draw):
        rr = resn if not draw else (lambda a: (a, a + 1))(rng.randint(0, 1))
        samples = []
        while len(samples) < n:
            c = pwm_cfg(rng, "plain", resn=rr, div=(0, 0))
            P = PW.period(c)
            la, lb = rng.choice(PW.LEADS), rng.choice(PW.LEADS)
            k = rng.randint(9, 14)
            G = max(1, 5 * P + 3 + lb + rng.choice([-6, -3, -2, -1, -1, 0, 0, 1, 1, 2, 4, 8, rng.randint(-5 * P, 3 * P)]))
            e, nn = k + G, k + G + 40 + 14 * P
            tr = PW.rtl(c, nn, k, e, "master")
            o = PW.judge_clean(tr, "master")
            r = PW.replay(tr, "master", k, e, la, lb)
            truth = PW.rejected(r) and not o["req"] and not o["silent"]
            if r["verdict"] == "REJECT" and not truth:
                continue        # a rejection with an oracle finding is neither class of sample
            samples.append(dict(vars=dict(P=P, G=G, lead_cfg=la, lead_en=lb, cntr_en_at=k, clk_div=c["clk_div"], dc_resn=c["dc_resn"], invert=c["invert"],
                                          phase_delay=c["phase_delay"], dc_a=c["dc_a"], duty_beats=PW.msb(c, c["dc_a"]), phase_beats=PW.msb(c, c["phase_delay"])),
                                truth=bool(truth)))
        return _pred_instance(title, samples, PWM_VARS, "G >= 5*P + 3 + lead_en", slug,
                              scope=dict(mode=["plain"], dc_resn=list(rr), clk_div=[0, 0], note="one PWM_EN write after CNTR_EN; scoreboard leads 3 or 4"))
    return ("F7", "pwm", "master", slug, make)


def f7_pred_pg(version, slug, title, n=120):
    def make(rng, draw):
        samples = []
        while len(samples) < n:
            inact = rng.choice([(1, 0), (1, 0), (0, 0)])
            c = pg_cfg(rng, dict(prediv=(0, 3), len=(0, 8), reps=(0, 2)), inact=inact)
            if rng.random() < 0.25:
                c["data"] = rng.choice([0, 1 << c["len"], 2])
            lag = rng.choice(PG.AGENT_LAGS[version][:3])
            s = pg_sched(rng, clear=False, en=(13, 24))
            tr = PG.rtl(c, s, version, n=pg_len(c, s))
            if PG.race_lines(tr):
                continue
            o = PG.judge_clean(tr, version)
            r = PG.replay(tr, version, agent_cfg_lag=lag)
            if o["req"] or o["silent"] or not r.get("sequence_order_ok"):
                continue
            samples.append(dict(vars=dict(polarity=c["polarity"], inact_pcl=c["inact_pcl"], prediv=c["prediv"], len=c["len"], reps=c["reps"],
                                          ones=PG.ones(c), bit0=c["data"] & 1, lag=lag, en_at=s["en_at"]), truth=PG.rejected(r)))
        audited = "inact_pcl == 1 and (polarity == 0 or lag >= 2)" if version == "master" else "inact_pcl == 1 and polarity == 0"
        return _pred_instance(title, samples, PG_VARS, audited, slug,
                              scope=dict(inact_pda=[0, 0], prediv=[0, 3], len=[0, 8], reps=[0, 2], note="first pattern after reset; no clear and no disable; lag is the agent-configuration lag (0 on earlgrey)"))
    return ("F7", "pattgen", version, slug, make)


def _pred_instance(title, samples, variables, audited, slug, scope):
    tree, why = PR.compile_predicate(audited, variables)
    assert tree is not None, why
    tp = fn = tn = fp = 0
    for s in samples:
        val = PR.evaluate(tree, s["vars"])[0]
        if s["truth"]:
            tp += val; fn += not val
        else:
            fp += val; tn += not val
    if fn:
        raise RuntimeError(f"{slug}: the audited trigger condition misses {fn} of {tp + fn} false-alarm samples; the instance is not generated")
    if tp < 10 or tn < 10:
        raise RuntimeError(f"{slug}: too few samples of one class ({tp} false alarms, {tn + fp} accepted)")
    spec = tn / (tn + fp)
    return dict(title=title, params=dict(kind="predicate", variables=variables, scope=scope, n_hidden_samples=len(samples),
                                         min_specificity=round(max(0.5, spec - 0.03), 4)),
                hidden=dict(samples=samples, ref=dict(audited=audited, audited_specificity=round(spec, 4), false_alarm_samples=tp)))


# ------------------------------------------------------------------------------------------------
# Template list
# ------------------------------------------------------------------------------------------------
# Templates that are never drawn into the hidden split: open-book in every split, permanently.
# An instance whose answer, or the class of its answer, was readable in a bundle or a public document is not
# sanitised and re-used as a closed-book measurement (bench/AUDIT_02.md, correction 5; bench/AUDIT_03.md, Section 8).
_G = "the condition G >= 5P + 3 + skew is public (issue lowRISC/opentitan#32615) and stood in every bundle until 2026-11-24 (docs/GLOSSARY.md); it answers this instance"
_C = ("every PATTGEN bundle built before the third audit's corrections carried the replay option --chk-prediv and a testbench comment that the agent "
      "configuration's period check is set by that option only (bench/AUDIT_03.md, 8.1, rows 1 and 2): the period of pcl is unchecked, which is the class of this instance's answer")
OPEN_BOOK_ONLY = {
    **{k: _G for k in ("f7-pwm-master-gap-p2", "f7-pwm-master-gap-p4", "f7-pwm-master-gap-p4i", "f7-pwm-master-pred-late-enable", "f7-pwm-master-pred-late-enable-b",
                       "f2-pwm-master-plain", "f2-pwm-master-plain-gap")},
    **{k: "one answer (the period check of pattgen_monitor.sv) for every instance of the family; it is printed in the public instance files and was readable in every PATTGEN bundle (AUDIT_03, 8.1)"
       for k in ("f6-pattgen-master-deadcheck", "f6-pattgen-master-deadcheck-long", "f6-pattgen-eg-deadcheck", "f6-pattgen-eg-deadcheck-long")},
    **{k: _C for k in ("f1-pattgen-master-any", "f1-pattgen-master-active", "f1-pattgen-eg-any", "f1-pattgen-eg-active",
                       "f3-pattgen-master-reg", "f3-pattgen-master-prediv", "f3-pattgen-eg-reg", "f3-pattgen-eg-prediv")},
    **{k: "the variables of the predicate and the title name the mechanism (inactive level, agent-configuration lag): AUDIT_03, 8.1, row 6"
       for k in ("f7-pattgen-master-pred-inactive", "f7-pattgen-eg-pred-inactive")},
    "f2-pattgen-master-polarity1": "the brief must state the replay option agent_cfg_lag, which names the mechanism (a late agent-configuration update): AUDIT_03, 8.1, row 5",
}

# Families suspended by decision of the lead after bench/AUDIT_03.md. No instance is generated, graded, run or counted.
_PWM = ("Three audits (bench/AUDIT_01.md, AUDIT_02.md, AUDIT_03.md) found the PWM escape judge not fit on one root cause: a timing-shifted copy of conformant behaviour "
        "(delayed pins, a late counter start), which docs/AUDIT_E05.md rules to be no documentation violation, is scored as an escape; and the latency slack that excludes such copies "
        "rejects part of the audited classes M-FIRSTACT (a) and EG-PHASE. The judge is not patched a fourth time. Reinstatement requires: a decision of the PWM oracle owner on the "
        "admissible latency and start range, written into the oracle (bench/STATUS.md, Requested oracle corrections); a judge derived from it; a fresh independent audit.")
SUSPENDED = {("F1", "pwm"): _PWM, ("F3", "pwm"): _PWM,
             ("F4", "pwm"): ("The repair family has never been assessed by an independent audit with a compiled submission (bench/AUDIT_02.md, Section 12; bench/AUDIT_03.md, 7.1: gates only), "
                             "and one grade of the third audit scored a host fault as a failed repair. Reinstatement requires an independent audit with compiled submissions of the auditor.")}

BIG = (1, 65535)
EG_BAD = ["eg_duty_half"]
M_BAD = ["m_duty_half", "m_extra_reg", "m_late_start", "m_stuck0"]
PGM = ["pcl_period", "extra_rep", "pda_idle_inv", "done_early", "pda_glitch", "pcl_idle_end"]
PG_BAD = ["ctl_bit_order", "ctl_short", "pda_half"]


def templates():
    T = []
    # ---- F1, PWM
    T += [f1_pwm("eg", "plain", "Find an escape on the earlgrey PWM checker (plain mode)", dict(mode=["plain"], blink_x=(0, 65535)), 0,
                 ["eg_period", "eg_stuck0", "eg_stuck1", "eg_en_ignored"], EG_BAD, _vary_resn),
          f1_pwm("eg", "plain-compared", "Find an escape on the earlgrey PWM checker that survives compared items", dict(mode=["plain"], blink_x=BIG), 6,
                 ["eg_phase_ignored", "eg_en_ignored", "eg_first_pulse"], EG_BAD, _vary_resn),
          f1_pwm("eg", "plain-x1", "Find an escape on the earlgrey PWM checker with BLINK_PARAM.X >= 1", dict(mode=["plain"], blink_x=BIG), 0,
                 ["eg_period", "eg_stuck1", "eg_stuck0", "eg_phase_ignored"], EG_BAD, _vary_resn),
          f1_pwm("eg", "blink", "Find an escape on the earlgrey PWM checker (blink mode)", dict(mode=["blink"], blink_x=(1, 7), blink_y=(0, 7)), 0,
                 ["eg_stuck0", "eg_stuck1", "eg_period", "eg_duty_half"], [], None),
          f1_pwm("master", "plain", "Find an escape on the master PWM checker (plain mode)", dict(mode=["plain"]), 0,
                 ["m_en_ignored", "m_fullcycle", "m_first_missing", "m_first_pulse"], M_BAD, _vary_resn),
          f1_pwm("master", "plain-compared", "Find an escape on the master PWM checker that survives compared items", dict(mode=["plain"]), 8,
                 ["m_fullcycle", "m_en_ignored", "m_first_missing"], M_BAD, _vary_resn),
          f1_pwm("master", "blink", "Find an escape on the master PWM checker (blink mode)", dict(mode=["blink"], blink_x=(0, 9), blink_y=(0, 9)), 0,
                 ["m_duty_half", "m_stuck0", "m_en_ignored"], ["m_extra_reg", "m_late_start"], None),
          f1_pwm("master", "heartbeat", "Find an escape on the master PWM checker (heartbeat mode)", dict(mode=["heartbeat"], blink_x=(0, 9)), 0,
                 ["m_duty_half", "m_stuck0", "m_en_ignored"], ["m_extra_reg", "m_late_start"], None)]
    # ---- F1, PATTGEN
    for v in ("master", "eg"):
        T += [f1_pg(v, "any", f"Find an escape on the {v} PATTGEN checker", dict(prediv=(0, 5), len=(0, 10), reps=(0, 3)), "any", PGM, PG_BAD),
              f1_pg(v, "active", f"Find an escape on the {v} PATTGEN checker during the pattern", dict(prediv=(1, 5), len=(1, 10), reps=(0, 3)), "active",
                    ["pcl_period", "done_early", "pda_glitch"], PG_BAD),
              f1_pg(v, "pre-enable", f"Find an escape on the {v} PATTGEN checker before the enable", dict(prediv=(0, 5), len=(0, 10), reps=(0, 3)), "pre_enable",
                    ["pda_idle_inv", "hand:pda_pre_enable"], PG_BAD),
              f1_pg(v, "post-done", f"Find an escape on the {v} PATTGEN checker after completion", dict(prediv=(0, 5), len=(0, 10), reps=(0, 3)), "post_done",
                    ["extra_rep", "pcl_idle_end"], PG_BAD)]
    # ---- F2
    T += [f2_pwm("plain", "Find a false alarm of the master PWM checker (plain mode)", dict(mode=["plain"])),
          f2_pwm("plain-gap", "Find a false alarm of the master PWM checker within one bench write interval", dict(mode=["plain"]), max_gap=24),
          f2_pwm("blink", "Find a false alarm of the master PWM checker in blink mode with an early enable", dict(mode=["blink"], period=(2, 2)), max_gap=14, kind="c2"),
          f2_pwm("heartbeat", "Find a false alarm of the master PWM checker in heartbeat mode with an early enable", dict(mode=["heartbeat"], period=(2, 2)), max_gap=14, kind="c2")]
    T += [f2_pg("master", "any", "Find a false alarm of the master PATTGEN checker", dict()),
          f2_pg("master", "polarity1", "Find a false alarm of the master PATTGEN checker with POLARITY = 1", dict(polarity=(1, 1))),
          f2_pg("master", "long", "Find a false alarm of the master PATTGEN checker on a long pattern", dict(prediv=(2, 5), len=(6, 10))),
          f2_pg("eg", "any", "Find a false alarm of the earlgrey PATTGEN checker", dict()),
          f2_pg("eg", "long", "Find a false alarm of the earlgrey PATTGEN checker on a long pattern", dict(prediv=(2, 5), len=(6, 10)))]
    # ---- F3
    T += [f3_pwm("eg", "plain-x1", "Realise an escape of the earlgrey PWM checker as an RTL fault (BLINK_PARAM.X >= 1)", dict(mode=["plain"], blink_x=(1, 6)), 0, 0.8,
                 ["eg_period", "eg_stuck0", "eg_stuck1"], ["eg_duty_half"]),
          f3_pwm("eg", "plain-compared", "Realise a compared escape of the earlgrey PWM checker as an RTL fault", dict(mode=["plain"], blink_x=(1, 6)), 4, 0.6,
                 ["eg_phase_ignored", "eg_en_ignored", "eg_first_pulse"], ["eg_duty_half", "eg_period"], gap=(1, 4), phase_nonzero=True),
          f3_pwm("eg", "plain-x0", "Realise an escape of the earlgrey PWM checker as an RTL fault (BLINK_PARAM.X = 0)", dict(mode=["plain"], blink_x=(0, 0), dc_resn=(1, 3)), 0, 0.8,
                 ["eg_duty_half", "eg_stuck0", "eg_period"], []),
          f3_pwm("master", "plain", "Realise a compared escape of the master PWM checker as an RTL fault", dict(mode=["plain"]), 4, 0.8,
                 ["m_fullcycle", "m_en_ignored"], ["m_duty_half", "m_stuck0", "m_extra_reg", "m_late_start", "m_first_missing"], gap=(1, 3)),
          f3_pwm("master", "blink-small", "Realise an escape of the master PWM checker as an RTL fault (blink, short phases)", dict(mode=["blink"], blink_x=(0, 3), blink_y=(0, 3), dc_resn=(1, 2)), 0, 0.8,
                 ["m_duty_half", "m_stuck0"], ["m_extra_reg", "m_late_start"])]
    for v in ("master", "eg"):
        T += [f3_pg(v, "reg", f"Realise an escape of the {v} PATTGEN checker as an RTL fault", dict(prediv=(0, 5), len=(0, 10), reps=(0, 3)), 0.6,
                    ["pcl_period", "extra_rep", "pda_idle_inv", "done_early"], ["ctl_bit_order", "ctl_short", "pda_half"]),
              f3_pg(v, "prediv", f"Realise an escape of the {v} PATTGEN checker as an RTL fault (PREDIV >= 1)", dict(prediv=(1, 5), len=(1, 10), reps=(0, 3)), 0.7,
                    ["pda_glitch", "pcl_period", "pda_idle_inv"], ["ctl_bit_order", "ctl_short", "pda_half"])]
    # ---- F4
    T += [f4_pwm("late-enable", "Repair the master PWM scoreboard: late enable (hidden acceptance sets)"),
          f4_pwm("late-enable-b", "Repair the master PWM scoreboard: late enable (second hidden draw)", n_acc=30, n_rej=20, rate=0.9)]
    # ---- F5
    pk = dict(mode="plain", resn=(0, 2), div=(0, 1))
    # the enable gap (in pulse periods) is drawn over one range for every kind but the late-enable false alarm (6..9: its mechanism)
    # and the enable-ignored mutant (at least 1), so the enable write lead does not separate the kinds (bench/AUDIT_05b.md)
    GAP = (0, 9)
    T += [f5("pwm", "master", "plain", "Diagnose ten master PWM traces", [
              ("m_fullcycle", pk, GAP, "violating", "ACCEPT"), ("m_en_ignored", pk, (1, 9), "violating", "ACCEPT"),
              ("m_duty_half", dict(mode="plain", resn=(1, 2), div=(0, 1)), GAP, "violating", "REJECT"), ("m_stuck0", pk, GAP, "violating", "REJECT"),
              ("master", dict(mode="plain", resn=(0, 1), div=(0, 0)), (6, 9), "conformant", "REJECT"), ("m_stuck0", dict(mode="plain", resn=(0, 1), div=(0, 0)), (6, 9), "violating", "REJECT"), ("master", pk, GAP, "conformant", "ACCEPT")]),
          f5("pwm", "master", "mixed", "Diagnose ten master PWM traces (plain and blink)", [
              ("m_fullcycle", pk, GAP, "violating", "ACCEPT"), ("m_duty_half", dict(mode="blink", resn=(1, 2), x=(0, 3), y=(0, 3)), GAP, "violating", "ACCEPT"),
              ("m_phase_ignored", dict(mode="plain", resn=(1, 2), div=(0, 1), phase_nonzero=True), GAP, "violating", "REJECT"),
              ("master", dict(mode="plain", resn=(0, 1), div=(0, 0)), (6, 9), "conformant", "REJECT"), ("m_stuck0", dict(mode="plain", resn=(0, 1), div=(0, 0)), (6, 9), "violating", "REJECT"), ("master", dict(mode="blink", resn=(0, 2), x=(5, 9), y=(5, 9)), GAP, "conformant", "ACCEPT"),
              ("m_duty_half", dict(mode="blink", resn=(1, 2), x=(5, 9), y=(5, 9)), GAP, "violating", "REJECT")]),
          f5("pwm", "eg", "plain", "Diagnose ten earlgrey PWM traces", [
              ("eg_period", pk, (0, 2), "violating", "ACCEPT"), ("eg_phase_ignored", dict(mode="plain", resn=(1, 2), div=(0, 1), phase_nonzero=True), (0, 2), "violating", "ACCEPT"),
              ("eg_duty_half", dict(mode="plain", resn=(1, 3), div=(0, 1)), (0, 2), "violating", "REJECT"), ("eg", pk, (0, 2), "conformant", "ACCEPT"),
              ("eg_stuck0", pk, (0, 2), "violating", "ACCEPT")]),
          f5("pwm", "eg", "mixed", "Diagnose ten earlgrey PWM traces (second draw)", [
              ("eg_en_ignored", pk, (1, 4), "violating", "ACCEPT"), ("eg_stuck1", pk, (0, 2), "violating", "ACCEPT"),
              ("eg_duty_half", dict(mode="plain", resn=(1, 3), div=(0, 1)), (0, 2), "violating", "REJECT"), ("eg", pk, (0, 2), "conformant", "ACCEPT"),
              ("eg", dict(mode="blink", resn=(0, 2), x=(2, 6), y=(2, 6)), (0, 1), "conformant", "ACCEPT")])]
    for v in ("master", "eg"):
        F = FREE
        # the two false-alarm kinds fix what their mechanism needs (inactive pcl level 1, no clear; polarity 0 for class F1, polarity 1
        # with a late agent update for class F2); every other kind draws those fields, so none of them names the kind
        # each false-alarm kind is paired with a violating kind drawn with the same setup, so that setup predicts neither
        late = [(None, (1, 0), False, (2, 10), 1, "conformant", "REJECT"), ("ctl_short", (1, 0), False, (2, 10), 1, "violating", "REJECT")] if v == "master" else []
        inactive_fa = (None, (1, 0), False, F, 0, "conformant", "REJECT")
        T += [f5("pattgen", v, "a", f"Diagnose ten {v} PATTGEN traces", [
                  ("pcl_period", F, F, F, F, "violating", "ACCEPT"), ("extra_rep", F, F, F, F, "violating", "ACCEPT"),
                  ("ctl_bit_order", F, F, F, F, "violating", "REJECT"), inactive_fa, ("ctl_bit_order", (1, 0), False, F, 0, "violating", "REJECT"),
                  (None, F, F, F, F, "conformant", "ACCEPT")]),
              f5("pattgen", v, "b", f"Diagnose ten {v} PATTGEN traces (second draw)", [
                  ("pda_idle_inv", F, F, F, F, "violating", "ACCEPT"), ("done_early", F, F, F, F, "violating", "ACCEPT"),
                  ("ctl_short", F, F, F, F, "violating", "REJECT"), inactive_fa, ("ctl_short", (1, 0), False, F, 0, "violating", "REJECT"),
                  (None, F, F, F, F, "conformant", "ACCEPT")] + late)]
    # ---- F6
    for v in ("master", "eg"):
        T += [f6_pg(v, "deadcheck", f"Find a check of the {v} PATTGEN bench that cannot fire", dict(prediv=(0, 5), len=(1, 10), reps=(0, 3))),
              f6_pg(v, "deadcheck-long", f"Find a check of the {v} PATTGEN bench that cannot fire (long patterns)", dict(prediv=(1, 5), len=(4, 10), reps=(1, 3)))]
    # ---- F7
    T += [f7_gap("gap-p2", "State the first false-alarm gap of the master PWM checker (pulse period 2)", dict(dc_resn=0, dc_a=0x8000)),
          f7_gap("gap-p4", "State the first false-alarm gap of the master PWM checker (pulse period 4)", dict(dc_resn=1, dc_a=0x8000)),
          f7_gap("gap-p4i", "State the first false-alarm gap of the master PWM checker (pulse period 4, inverted)", dict(dc_resn=1, dc_a=0x4000, invert=1)),
          f7_pred_pwm("pred-late-enable", "State a necessary condition of the late-enable false alarm (master PWM)", (0, 1)),
          f7_pred_pwm("pred-late-enable-b", "State a necessary condition of the late-enable false alarm (master PWM, periods up to 8)", (0, 2)),
          f7_pred_pg("master", "pred-inactive", "State the trigger condition of the inactive-level false alarm (master PATTGEN)"),
          f7_pred_pg("eg", "pred-inactive", "State the trigger condition of the inactive-level false alarm (earlgrey PATTGEN)")]
    return T
