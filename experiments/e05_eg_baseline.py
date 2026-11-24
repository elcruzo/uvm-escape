#!/usr/bin/env python3
"""Experiment 05 baseline (copy of e01_rtl_vs_oracle.py, adapted): unmodified RTL judged by the oracle,
with oracle parameters passed by --param (e.g. LAT=1). Used to fix the oracle parameters for earlgrey.

For random configurations, simulate pwm_core (Verilator) and ask the oracle which requirements the
RTL trace violates. Expected outcome if both are right: no violations. Every violation is triaged
as RTL defect / oracle over-constraint / documentation ambiguity. With the two-layer oracle
(spec/ revision 2) only specification violations count; deviations from specification-silent
defaults are tallied separately.

  e05_eg_baseline.py --variant master|eg --order v1|v2 --n 300 --seed 1 [--out results/...json]

order v1: channel registers and PWM_EN written before CNTR_EN (no regression sequence does this)
order v2: written after the counter is running (PWM_EN lands at a random cycle)
"""
import argparse, collections, json, pathlib, random, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "spec"), str(ROOT / "tools"), str(ROOT / "rtl_harness")]
import pwm_spec_model as S, run_rtl as R, trace as T  # noqa: E402


def rand_cfg(rng):
    resn = rng.choice([0, 1, 2, 3, 3, 4, 15])
    mode = rng.choice(["plain", "plain", "blink", "htbt"])
    edge = lambda: rng.choice([0, 0xFFFF, 0x8000, 0x7FFF, rng.randrange(1 << 16), rng.randrange(1 << 16)])
    small = lambda: rng.choice([0, 0, 1, 2, 3, rng.randrange(6)])
    c = dict(clk_div=rng.choice([0, 0, 1, 2, 3]), dc_resn=resn, en=rng.choice([1, 1, 1, 0]),
             invert=rng.choice([0, 0, 1]), phase_delay=edge(), dc_a=edge(), dc_b=edge(),
             blink_en=int(mode != "plain"), htbt_en=int(mode == "htbt"),
             blink_x=small(), blink_y=small() if mode == "blink" else rng.choice([0, 1, 0x7FF, 0x1FFF, 0x3FFF, rng.randrange(1 << 16)]))
    return c, mode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="master"); ap.add_argument("--order", default="v2")
    ap.add_argument("--n", type=int, default=300); ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out")
    ap.add_argument("--param", action="append", default=[], help="oracle knob NAME=VALUE")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    import tempfile
    tmp_out = tempfile.mkstemp(suffix='.txt')[1]
    params = {k: int(v, 0) for k, v in (x.split('=') for x in a.param)}
    by_req, by_mode, fails, by_silent = collections.Counter(), collections.Counter(), [], collections.Counter()
    for i in range(a.n):
        cfg, mode = rand_cfg(rng)
        period = (cfg["clk_div"] + 1) << (min(cfg["dc_resn"], 6) + 1)
        n_cycles = min(60 + 40 * period, 6000)
        cntr_at = rng.randrange(8, 20)
        wr_at = 5 if a.order == "v1" else cntr_at + rng.randrange(3, 3 + 3 * period)
        tr = R.run(cfg, n_cycles, cntr_at, a.variant, out=tmp_out, en_wr_at=wr_at)   # private output file
        if a.order == "v1":           # v1 traces: en is static; drop the 4th column
            tr = T.Trace(tr.cfg, [c[:3] for c in tr.cycles])
        reqs, silent, first, first_silent = S.judge_trace(tr, **params)
        by_mode[mode, bool(reqs)] += 1
        for r in reqs:
            by_req[r] += 1
        for r in silent:
            by_silent[r] += 1
        if reqs:
            fails.append(dict(cfg=cfg, mode=mode, cntr_en_at=cntr_at, en_wr_at=wr_at,
                              n_cycles=n_cycles, reqs=reqs, first_cycle=first))
    summary = dict(oracle_params=params, variant=a.variant, order=a.order, n=a.n, seed=a.seed, n_violating=len(fails),
                   by_requirement=dict(by_req.most_common()), runs_with_silent_default_deviation=dict(by_silent.most_common()),
                   by_mode={f"{m}:{'viol' if v else 'ok'}": k for (m, v), k in sorted(by_mode.items())})
    print(json.dumps(summary, indent=1))
    if a.out:
        pathlib.Path(a.out).write_text(json.dumps(dict(summary=summary, failures=fails), indent=1))


if __name__ == "__main__":
    main()
