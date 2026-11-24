#!/usr/bin/env python3
"""Experiment 05 (revision after docs/AUDIT_E05.md): earlgrey bus-to-core clock ratio.

  e05_eg_clockratio.py [--n 20] [--seed 5] [--out results/e05/eg_clockratio.json]

The earlgrey monitor is clocked by the bus clock (dv/tb.sv:55); the DUT runs on the core clock,
which the bench draws between bus/4 and bus (pwm_env_cfg.sv:24-25,46-59). The replay engine has
one clock. An integer ratio k is emulated by repeating every core-clock line of a trace k times,
so that the monitor counts k samples per core cycle; register-write times are scaled by k.
For n configurations of the control region (plain, BLINK_PARAM.X != 0, halved duty still a
pulse) and k in 1, 2, 3: replay the unmodified earlgrey RTL and the mutant eg_duty_half through
the real earlgrey classes; record verdict and n_compared.
"""
import argparse, json, pathlib, random, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "experiments"), str(ROOT / "tools"), str(ROOT / "rtl_harness"), str(ROOT / "harness/replay")]
import e05_mutants as MU, run_rtl as RTL, trace as T, replay as R  # noqa: E402


def stretch(tr, k):
    return T.Trace(dict(tr.cfg), [c for c in tr.cycles for _ in range(k)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20); ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--out", default=str(ROOT / "results/e05/eg_clockratio.json"))
    a = ap.parse_args()
    rng = random.Random(f"clockratio:{a.seed}")
    tmp = tempfile.mkstemp(suffix=".txt")[1]
    rows = []
    for i in range(a.n):
        cfg = MU.reg_duty_differs(rng)
        period = (cfg["clk_div"] + 1) << (cfg["dc_resn"] + 1)
        cntr_at = rng.randint(9, 14); en_at = cntr_at + rng.randint(1, 2 * period + 1); lead = rng.choice([3, 4])
        n_cyc = en_at + 40 + 14 * period
        for variant in ("eg", "eg_duty_half"):
            tr = RTL.run(cfg, n_cyc, cntr_at, variant, out=tmp + ".rtl", en_wr_at=en_at)
            for k in (1, 2, 3):
                T.write(tmp, stretch(tr, k))
                r = R.run(tmp, "eg", pwm_en_at=(en_at - lead) * k, cfg_at=(cntr_at - lead) * k)
                rows.append(dict(i=i, cfg=cfg, variant=variant, ratio=k, verdict=r["verdict"],
                                 n_items=r.get("n_items"), n_compared=r.get("n_compared")))
    summ = {}
    for variant in ("eg", "eg_duty_half"):
        for k in (1, 2, 3):
            sel = [r for r in rows if r["variant"] == variant and r["ratio"] == k]
            nc = sorted(r["n_compared"] or 0 for r in sel)
            summ[f"{variant}@ratio{k}"] = dict(runs=len(sel), accepted=sum(r["verdict"] == "ACCEPT" for r in sel),
                                               n_compared_min=nc[0], n_compared_max=nc[-1])
            print(f"{variant:13s} ratio {k}: accepted {summ[f'{variant}@ratio{k}']['accepted']}/{len(sel)}  n_compared {nc[0]}..{nc[-1]}")
    pathlib.Path(a.out).write_text(json.dumps(dict(summary=summ, rows=rows), indent=1))


if __name__ == "__main__":
    main()
