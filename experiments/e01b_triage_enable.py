#!/usr/bin/env python3
"""Experiment 01b — attribute each E01 disagreement (RTL vs oracle) to documented ambiguities.

For every failing run in results/e01_<variant>_<order>.json, search the smallest set of
ambiguity settings under which the RTL trace is accepted from two pulse periods after PWM_EN:
  shift=1      : the partial pulse cycle in which PWM_EN arrives counts as the first pulse cycle
                 of the blink/heartbeat sequence (ambiguities A-08/A-21)
  WRAP_MODE=1  : the tail of a pulse that wraps into the next pulse cycle may follow the duty of
                 the cycle in which the pulse started (A-07)
  HB_EQ_MODE=1 : heartbeat with A == B holds A (A-09)
  FALL_MODE=1  : alternative fall-point rounding (A-06)
Runs that no combination explains are written to results/e01b_<variant>_<order>_unexplained.json.
"""
import argparse, collections, itertools, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "spec"), str(ROOT / "tools"), str(ROOT / "rtl_harness")]
import pwm_spec_model as S, run_rtl as R  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--variant", default="master"); ap.add_argument("--order", default="v2")
a = ap.parse_args()
d = json.load(open(ROOT / f"results/e01_{a.variant}_{a.order}.json"))
base = d["summary"].get("oracle_params", {})
combos = sorted(itertools.product((0, 1), repeat=4), key=lambda c: (sum(c), c[3], c[2], c[1]))   # fewest deviations first; FALL_MODE tried last
out, rest = collections.Counter(), []
for f in d["failures"]:
    cfg = f["cfg"]; P = (cfg["clk_div"] + 1) << (cfg["dc_resn"] + 1)
    tr = R.run(cfg, f["n_cycles"], f["cntr_en_at"], a.variant, en_wr_at=f["en_wr_at"])
    ce = [c[0] for c in tr.cycles]; en = [c[3] for c in tr.cycles]; pwm = [c[2] for c in tr.cycles]
    t_en = en.index(1) if 1 in en else 0
    t0 = max(t_en, f["cntr_en_at"]) + 2 * P
    ok = None
    for k, w, hb, fm in combos:
        en_k = en[k * P:] + [en[-1]] * (k * P)
        ev = S.evaluate(dict(tr.cfg, **base, WRAP_MODE=w, HB_EQ_MODE=hb, FALL_MODE=fm), ce, en_k)
        if not any(v is not None and v != pwm[t] for t, (v, _) in enumerate(ev) if t >= t0):
            ok = "+".join(n for n, x in zip(("shift", "WRAP_MODE", "HB_EQ_MODE", "FALL_MODE"), (k, w, hb, fm)) if x) or "steady state already agrees (start-up only)"
            break
    out[ok or "UNEXPLAINED"] += 1
    if ok is None:
        rest.append(f)
print(json.dumps(dict(variant=a.variant, order=a.order, n_failing=len(d["failures"]), attribution=dict(out.most_common())), indent=1))
json.dump(rest, open(ROOT / f"results/e01b_{a.variant}_{a.order}_unexplained.json", "w"), indent=1)
