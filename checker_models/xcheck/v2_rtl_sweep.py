#!/usr/bin/env python3
"""Run the Python master (and eg) checker ports on real-RTL v2 traces (PWM_EN written while the
counter runs) across modes and TL skews; tabulate acceptance and classify every rejection.

  python3 checker_models/xcheck/v2_rtl_sweep.py [--per-cell N] [--seed S] [--variant master|eg]
"""
import argparse, collections, pathlib, random, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE.parent), str(ROOT / "tools"), str(ROOT / "rtl_harness")]
import pwm_checker_model as PM  # noqa: E402
import run_rtl  # noqa: E402

KEYS6 = ("cntr_en", "start_cntr", "pwm", "en", "en_tl", "cntr_en_tl")
FIELDS = ("period", "active_cnt", "inactive_cnt", "phase")


def mode_cfg(mode, rng):
    c = dict(clk_div=rng.randint(0, 3), dc_resn=rng.randint(0, 3), en=1, invert=rng.randint(0, 1),
             phase_delay=rng.choice([0, rng.randint(0, 0xFFFF)]), blink_en=0, htbt_en=0,
             dc_a=rng.randint(0, 0xFFFF), dc_b=rng.randint(0, 0xFFFF), blink_x=0, blink_y=0)
    if mode == "blink":
        c.update(blink_en=1, blink_x=rng.randint(0, 12), blink_y=rng.randint(0, 12))
    elif mode == "htbt":
        c.update(blink_en=1, htbt_en=1, blink_x=rng.randint(0, 6),
                 blink_y=rng.choice([0x0FFF, 0x1FFF, 0x3FFF, rng.randint(0, 0xFFFF)]))
    return c


def classify(ver, cfg, rows):
    ck = (PM.MasterChecker if ver == "master" else PM.EarlgreyChecker)(cfg)
    n_after_en = 0
    for k, r in enumerate(rows):
        s = dict(zip(KEYS6, r))
        pre_sync = getattr(ck, "sync", None)
        res = ck.step(s)
        if res is None:
            continue
        if ck.channel_en:
            n_after_en += 1
        if res["action"] in ("FATAL", "ERROR"):
            it, e = res["item"], res["exp"]
            diff = [f for f in FIELDS if it[f] != e[f]]
            line = "mS:384 uvm_fatal" if ver == "master" else "eS:251 uvm_error"
            why = []
            if ver == "master":
                if not pre_sync and ck.sync and n_after_en <= 1:
                    why.append("first item after PWM_EN write")
                why.append("synchronized" if pre_sync else "unsynchronized")
                if res["synced"]:
                    why.append("resynced on this item")
            if "phase" in diff and e["phase"] == PM.PHASE_UNKNOWN:
                why.append("exp PhaseUnknown")
            if "phase" in diff and it["phase"] == PM.PHASE_UNKNOWN:
                why.append("obs PhaseUnknown")
            return dict(cycle=k, line=line, diff=diff, why=why, item={f: it[f] for f in FIELDS},
                        exp={f: e[f] for f in FIELDS}, n_after_en=n_after_en)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-cell", type=int, default=25)
    ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--variant", default="master")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    ver = "master" if a.variant == "master" else "eg"
    modes, skews = ("plain", "blink", "htbt"), (0, 2, 4, 8)
    table = collections.OrderedDict()
    rej = []
    out = ROOT / "build/xcheck"
    out.mkdir(parents=True, exist_ok=True)
    for mode in modes:
        for sk in skews:
            acc = tot = 0
            for i in range(a.per_cell):
                cfg = mode_cfg(mode, rng)
                ce_at = rng.randint(6, 14)
                en_at = rng.randint(ce_at + 1, ce_at + 80)
                tr = run_rtl.run(cfg, n_cycles=1500, cntr_en_at=ce_at, variant=a.variant,
                                 out=out / "sweep.txt", en_wr_at=en_at)
                rows = PM.add_tl_columns([tuple(x[:4]) for x in tr.cycles], en_skew=sk, cntr_skew=sk)
                r = classify(ver, tr.cfg, rows)
                tot += 1
                if r is None:
                    acc += 1
                else:
                    rej.append((mode, sk, cfg, ce_at, en_at, r))
            table[(mode, sk)] = (acc, tot)
    print(f"variant={a.variant} checker={ver}  acceptance (accepted/total)")
    print("mode   " + "".join(f" skew={s:<4d}" for s in skews))
    for mode in modes:
        print(f"{mode:6s} " + "".join(f" {table[(mode, s)][0]:3d}/{table[(mode, s)][1]:<4d}" for s in skews))
    print(f"\n{len(rej)} rejections:")
    causes = collections.Counter()
    for mode, sk, cfg, ce_at, en_at, r in rej:
        key = (mode, r["line"], tuple(r["diff"]), tuple(r["why"]))
        causes[key] += 1
        print(f"  {mode:5s} skew={sk} cntr_en_at={ce_at} en_wr_at={en_at} cyc={r['cycle']} "
              f"{r['line']} diff={r['diff']} {r['why']} item#{r['n_after_en']} after en "
              f"obs={r['item']} exp={r['exp']} cfg={cfg}")
    print("\nrejection causes:")
    for k, v in causes.most_common():
        print(f"  {v:4d}  {k}")


if __name__ == "__main__":
    main()
