#!/usr/bin/env python3
"""Experiment 05, step 4: realise each escape class as a fault of the real RTL.

  e05_mutants.py [--n 200] [--seed 5] [--only NAME ...] [--out results/e05/mutants.json]

For every campaign (mutant, trigger region) and every random configuration of the region:
  1. simulate the UNMODIFIED RTL of the version (rtl_harness/run_rtl.py) and the mutant
     (rtl_harness/mutants/<name>/) with the same configuration and write times;
  2. baseline rule: the configuration counts only if the unmodified trace is oracle-clean
     (specification layer; calibrated parameters for earlgrey, see docs/RESULTS_E05.md 3.1)
     AND the real UVM classes accept it (otherwise a later acceptance or rejection of the mutant
     says nothing about the fault);
  3. the mutant trace must violate the specification layer under every parameter set of the
     version ("flagged");
  4. replay the mutant trace through the real, unmodified UVM classes (harness/replay), with the
     scoreboard-side writes 3 or 4 cycles before the core-domain register changes
     (harness/replay/AUDIT_01.md), and record the verdict and n_compared.
Acceptance rate = accepted / flagged. A campaign named "control" is expected to be rejected.
Campaigns of kind "refuted" (docs/AUDIT_E05.md) are kept for the record and are not escapes.
"""
import argparse, json, pathlib, random, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "spec"), str(ROOT / "tools"), str(ROOT / "rtl_harness"),
                str(ROOT / "harness/replay"), str(ROOT / "harness/formal"), str(ROOT / "checker_models")]
import pwm_spec_model as S, run_rtl as RTL, trace as T, replay as R  # noqa: E402
import validate_escape_witness as VW  # noqa: E402


def base_cfg(rng, mode="plain", max_resn=2, max_div=1):
    r = rng.randint(0, max_resn)
    n = 1 << (r + 1)
    sh = 15 - r
    c = dict(clk_div=rng.randint(0, max_div), dc_resn=r, en=1, invert=rng.choice([0, 0, 1]),
             phase_delay=(rng.randrange(n) << sh) | rng.randrange(1 << sh),
             dc_a=(rng.randrange(1, n) << sh) | rng.randrange(1 << sh),
             dc_b=(rng.randrange(0, n) << sh) | rng.randrange(1 << sh),
             blink_en=int(mode != "plain"), htbt_en=int(mode == "htbt"),
             blink_x=rng.randint(1, 6), blink_y=rng.randint(0, 6))
    if mode == "htbt":
        c["blink_y"] = rng.choice([0x7ff, 0x1fff, 0x3fff])
    return c


def msb(c, v):
    return v >> (15 - c["dc_resn"])


# region functions: rng -> cfg (rejection sampling keeps them simple)
def reg_plain(rng):
    return base_cfg(rng)


def reg_any(rng):
    return base_cfg(rng, rng.choice(["plain", "plain", "blink", "htbt"]))


def reg_x0(rng):
    c = base_cfg(rng, max_resn=3); c["blink_x"] = 0
    while msb(c, c["dc_a"]) == msb(c, c["dc_a"] >> 1):
        c = base_cfg(rng, max_resn=3); c["blink_x"] = 0
    return c


def reg_duty_differs(rng):
    """Plain mode, BLINK_PARAM.X != 0, and the halved duty still gives a pulse (MSB >= 1)."""
    c = base_cfg(rng, max_resn=3)
    while msb(c, c["dc_a"] >> 1) == 0 or msb(c, c["dc_a"]) == msb(c, c["dc_a"] >> 1):
        c = base_cfg(rng, max_resn=3)
    return c


def reg_resetdc(rng):
    c = base_cfg(rng, max_resn=3); c["dc_a"] = c["dc_b"] = 0x7fff
    return c


def reg_dc0(rng):
    c = base_cfg(rng, max_resn=3)
    c["dc_a"] = rng.randrange(1 << (15 - c["dc_resn"]))
    return c


def reg_phase(rng):
    c = base_cfg(rng, max_resn=3)
    while msb(c, c["phase_delay"]) == 0:
        c = base_cfg(rng, max_resn=3)
    return c


def reg_div_ge1(rng):
    c = base_cfg(rng, max_resn=2); c["clk_div"] = rng.randint(1, 3); c["invert"] = 0
    return c


def reg_div0(rng):
    c = base_cfg(rng, max_resn=2); c["clk_div"] = 0; c["invert"] = 0
    return c


def reg_blink_tiny_eg(rng):
    c = base_cfg(rng, "blink"); c["blink_x"] = 1; c["blink_y"] = rng.choice([0, 1])
    while msb(c, c["dc_a"]) == msb(c, c["dc_a"] >> 1) and msb(c, c["dc_b"]) == msb(c, c["dc_b"] >> 1):
        c = base_cfg(rng, "blink"); c["blink_x"] = 1; c["blink_y"] = rng.choice([0, 1])
    return c


def reg_blink_small_m(rng):
    c = base_cfg(rng, "blink"); c["blink_x"] = rng.randint(0, 3); c["blink_y"] = rng.randint(0, 3)
    while msb(c, c["dc_a"]) == msb(c, c["dc_a"] >> 1) and msb(c, c["dc_b"]) == msb(c, c["dc_b"] >> 1):
        c = base_cfg(rng, "blink"); c["blink_x"] = rng.randint(0, 3); c["blink_y"] = rng.randint(0, 3)
    return c


def reg_blink_large_m(rng):
    c = base_cfg(rng, "blink"); c["blink_x"] = rng.randint(5, 9); c["blink_y"] = rng.randint(5, 9)
    while msb(c, c["dc_a"]) == msb(c, c["dc_a"] >> 1) or msb(c, c["dc_b"]) == msb(c, c["dc_b"] >> 1):
        c = base_cfg(rng, "blink"); c["blink_x"] = rng.randint(5, 9); c["blink_y"] = rng.randint(5, 9)
    return c


# campaign: (id, class, version, mutant, region, write order, gap in pulse periods, kind)
CAMPAIGNS = [
    ("eg_unobserved",   "EG-UNOBSERVED", "eg", "eg_en_ignored",    reg_any,           "after", (1, 6), "escape"),
    ("eg_blinkx0",      "EG-BLINKX0",    "eg", "eg_duty_half",     reg_x0,            "after", (0, 2), "escape"),
    ("eg_resetdc",      "EG-RESETDC",    "eg", "eg_duty_half",     reg_resetdc,       "after", (0, 2), "escape"),
    ("eg_startwin",     "EG-STARTWIN",   "eg", "eg_first_pulse",   reg_plain,         "after", (0, 2), "escape"),
    ("eg_period",       "EG-PERIOD",     "eg", "eg_period",        reg_plain,         "after", (0, 2), "escape"),
    ("eg_dc0",          "EG-DC0",        "eg", "eg_min_pulse",     reg_dc0,           "after", (0, 2), "escape"),
    ("eg_phase",        "EG-PHASE",      "eg", "eg_phase_ignored", reg_phase,         "after", (0, 2), "escape"),
    ("eg_settlewin",    "EG-SETTLEWIN",  "eg", "eg_duty_half",     reg_blink_tiny_eg, "after", (0, 2), "escape"),
    ("eg_silent0",      "EG-SILENT",     "eg", "eg_stuck0",        reg_plain,         "after", (0, 2), "escape"),
    ("eg_silent1",      "EG-SILENT",     "eg", "eg_stuck1",        reg_plain,         "after", (0, 2), "escape"),
    ("eg_ctl_duty",     "control",       "eg", "eg_duty_half",     reg_duty_differs,  "after", (0, 2), "control"),
    ("m_blindstart_en", "M-IGNORED",     "master", "m_en_ignored",   reg_plain,        "after", (1, 3), "escape"),
    ("m_blindstart_fp", "M-IGNORED",     "master", "m_first_pulse",  reg_plain,        "after", (0, 2), "escape"),
    ("m_firstact_late", "M-FIRSTACT",    "master", "m_first_missing", reg_plain,       "after", (0, 2), "escape"),
    ("m_fullcycle",     "M-FULLCYCLE",   "master", "m_fullcycle",    reg_plain,        "after", (0, 2), "escape"),
    # M-START in the form that survives docs/AUDIT_E05.md: a mid-run restart of the phase counter
    # that repeats the reported start pulse (CNTR_EN stays asserted).
    ("m_start_restart", "M-START",       "master", "m_restart",      reg_plain,        "after", (0, 2), "escape"),
    ("m_late_start",    "refuted:late-start", "master", "m_late_start", reg_any,        "after", (0, 2), "refuted"),
    # Hypothesis M11 (FIDELITY.md): not confirmable by replay, see docs/RESULTS_E05.md 3.6.
    ("m_resetdc",       "M-RESETDC",     "master", "m_stuck0",       reg_resetdc,      "after", (0, 2), "unconfirmable"),
    ("m_blink_small",   "M-BLINKSMALL",  "master", "m_duty_half",    reg_blink_small_m, "after", (0, 2), "escape"),
    ("m_blink_small_s0", "M-BLINKSMALL", "master", "m_stuck0",       reg_blink_small_m, "after", (0, 2), "escape"),
    ("m_resync",        "M-RESYNC",      "master", "m_blink_short",  reg_blink_large_m, "after", (0, 2), "escape"),
    # One-clock latency at CLK_DIV >= 1. Refuted as an escape class by docs/AUDIT_E05.md (the
    # documentation admits a latency above two clocks); kept as an observation on the checker.
    ("m_subbeat",       "refuted:M-SUBBEAT", "master", "m_extra_reg", reg_div_ge1,     "after", (0, 2), "refuted"),
    ("m_ctl_subbeat_div0", "control",    "master", "m_extra_reg",    reg_div0,         "after", (0, 2), "control"),
    ("m_ctl_blink_large", "control",     "master", "m_duty_half",    reg_blink_large_m, "after", (0, 2), "control"),
    ("m_ctl_duty",      "control",       "master", "m_duty_half",    reg_duty_differs, "after", (0, 2), "control"),
    ("m_ctl_phase",     "control",       "master", "m_phase_ignored", reg_phase,       "after", (0, 2), "control"),
    ("m_ctl_stuck0",    "control",       "master", "m_stuck0",       reg_plain,        "after", (0, 2), "control"),
    # boundary of M-IGNORED: PWM_EN written 6 to 10 pulse periods after the counter start
    ("m_ctl_en_ignored_late", "boundary probe", "master", "m_en_ignored", reg_plain,   "after", (6, 10), "probe"),
]


def replay(tr, version, cntr_at, en_at, lead, tmp):
    T.write(tmp, tr)
    ca, ea = cntr_at - lead, max(en_at - lead, cntr_at - lead)
    if tr.cfg["dc_a"] == 0x7fff and tr.cfg["dc_b"] == 0x7fff:
        return VW.replay_skip_duty(tmp, version, ea, ca)    # csr_update skips the DUTY_CYCLE write
    return R.run(tmp, version, pwm_en_at=ea, cfg_at=ca)


def campaign(c, n, seed, tmp):
    cid, cls, version, mutant, region, order, gap, kind = c
    rng = random.Random(f"{seed}:{cid}")
    st = dict(id=cid, cls=cls, version=version, mutant=mutant, kind=kind, n=n, baseline_unclean=0,
              baseline_rejected=0, valid=0, not_flagged=0, flagged=0, accepted=0, accepted_compared=0,
              rejected=0, examples=[], compared_hist={})
    for i in range(n):
        cfg = region(rng)
        period = (cfg["clk_div"] + 1) << (cfg["dc_resn"] + 1)
        cntr_at = rng.randint(9, 14)
        en_at = cntr_at + rng.randint(gap[0] * period + 1, gap[1] * period + 1)
        lead = rng.choice([3, 4])
        seq = (cfg["blink_x"] + cfg["blink_y"] + 2) if cfg["blink_en"] else 1
        n_cyc = min(en_at + 40 + period * max(14, 3 * seq if not cfg["htbt_en"] else 40), 2500)
        if mutant == "m_restart":
            n_cyc = max(n_cyc, cntr_at + 301 + 20 * period)   # the restart occurs 301 clocks after the start
        ref = RTL.run(cfg, n_cyc, cntr_at, version, out=tmp + '.rtl', en_wr_at=en_at)
        if S.judge_trace(ref, **VW.BASELINE_PARAMS[version])[0]:
            st["baseline_unclean"] += 1; continue
        rb = replay(ref, version, cntr_at, en_at, lead, tmp)
        if rb["verdict"] != "ACCEPT":
            st["baseline_rejected"] += 1; continue
        st["valid"] += 1
        mt = RTL.run(cfg, n_cyc, cntr_at, mutant, out=tmp + '.rtl', en_wr_at=en_at)
        reqs, t_viol, _ = VW.judge_all(mt, version)
        if not reqs:
            st["not_flagged"] += 1; continue
        st["flagged"] += 1
        rm = replay(mt, version, cntr_at, en_at, lead, tmp)
        row = dict(cfg=cfg, cntr_en_at=cntr_at, en_wr_at=en_at, lead=lead, n_cycles=n_cyc, reqs=reqs[:5],
                   first_viol=t_viol, verdict=rm["verdict"], n_items=rm.get("n_items"),
                   n_compared=rm.get("n_compared"), baseline_n_compared=rb.get("n_compared"))
        if rm["verdict"] == "ACCEPT":
            st["accepted"] += 1
            st["accepted_compared"] += int((rm.get("n_compared") or 0) > 0)
            if len([e for e in st["examples"] if e["verdict"] == "ACCEPT"]) < 3:
                st["examples"].append(row)
                T.write(ROOT / f"results/e05/mutant_{cid}_ex{len(st['examples'])}.txt", mt)
        else:
            st["rejected"] += 1
            if len([e for e in st["examples"] if e["verdict"] != "ACCEPT"]) < 2:
                st["examples"].append(row)
    st["acceptance_rate"] = round(st["accepted"] / st["flagged"], 4) if st["flagged"] else None
    return st


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200); ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--only", nargs="*"); ap.add_argument("--out", default=str(ROOT / "results/e05/mutants.json"))
    a = ap.parse_args()
    outp = pathlib.Path(a.out)
    res = json.loads(outp.read_text()) if outp.exists() else {}
    tmp = tempfile.NamedTemporaryFile(suffix=".txt", delete=False).name
    for c in CAMPAIGNS:
        if a.only and c[0] not in a.only:
            continue
        st = campaign(c, a.n, a.seed, tmp)
        st["seed"] = a.seed
        res[c[0]] = st
        print(f"{st['id']:18s} {st['cls']:14s} {st['mutant']:16s} n={st['n']} valid={st['valid']} "
              f"(baseline unclean {st['baseline_unclean']}, rejected {st['baseline_rejected']}) "
              f"flagged={st['flagged']} accepted={st['accepted']} (with n_compared>0: {st['accepted_compared']}) "
              f"rate={st['acceptance_rate']}", flush=True)
        outp.write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
