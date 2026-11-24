#!/usr/bin/env python3
"""E04 scout: simulation pre-screen for the closure experiment (guidance only, not evidence).

Runs the original RTL (Verilator, rtl_harness/run_rtl.py) and the Python checker port over a
sampled configuration space and groups every rejection by a signature.  It is used to anticipate
classes and to test candidate exclusion predicates before solver time is spent.  No statement of
docs/RESULTS_E04.md rests on this script alone: classes are established by the bounded search
(harness/formal/conf_rtl.sv) and by replay through the real UVM classes.

  e04_scout.py <plain|blink|htbt> [--n N] [--seed S] [--max-div D] [--max-resn R] [--max-x X]
               [--max-y Y] [--pulses K] [--no-excl]
"""
import argparse, collections, json, multiprocessing, os, pathlib, random, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "checker_models"), str(ROOT / "rtl_harness")]
import trace as T, pwm_checker_model as C, run_rtl as R  # noqa: E402

KEYS6 = ("cntr_en", "start_cntr", "pwm", "en", "en_tl", "cntr_en_tl")


def period(c):
    return (c["clk_div"] + 1) << (c["dc_resn"] + 1)


def excluded(c, ca, ea, sc, se, X):
    """Python mirror of the X_* assumptions of conf_rtl.sv; returns the name of the first one hit."""
    P = period(c)
    if "X_LATE_EN" in X and ea - se >= ca + 5 * P + 3:
        return "X_LATE_EN"
    if "X_RESETDC" in X and c["dc_a"] == 0x7fff and c["dc_b"] == 0x7fff:
        return "X_RESETDC"
    if "X_HTBT_EQ" in X and c["htbt_en"] and c["blink_en"] and c["dc_a"] == c["dc_b"]:
        return "X_HTBT_EQ"
    if c["blink_en"] and ("X_SYNC_EXPIRED" in X or "X_SYNC_SHORT" in X):
        gap = ea - ca
        lead = sum(1 for m in range(P, gap + 1, P) if m + se + 2 >= gap)
        lead += int((c["phase_delay"] & ~(0x7fff >> c["dc_resn"]) & 0xffff) != 0)
        s = c["blink_x"] if c["htbt_en"] else min(c["blink_x"], c["blink_y"])
        if "X_SYNC_EXPIRED" in X and lead >= 3:
            return "X_SYNC_EXPIRED"
        if "X_SYNC_SHORT" in X and ((c["blink_x"] == 0 and not c["htbt_en"]) or (s < 2 and lead >= s + 1)):
            return "X_SYNC_SHORT"
    return None


def one(job):
    c, ca, ea, sc, se, n = job
    out = pathlib.Path(tempfile.gettempdir()) / f"e04_scout_{os.getpid()}.txt"
    tr = R.run(c, n, ca, "master", out=out, en_wr_at=ea)
    rows = [(x[0], x[1], x[2], x[3], int(k >= ea - se), int(k >= ca - sc)) for k, x in enumerate(tr.cycles)]
    ck = C.MasterChecker(c)
    n_after = n_cmp_after = 0
    for k, r in enumerate(rows):
        pre = ck.sync
        res = ck.step(dict(zip(KEYS6, r)))
        if res is None:
            continue
        if ck.channel_en:
            n_after += 1
            n_cmp_after += res["action"] == "compared"
        if res["action"] == "FATAL":
            it, e = res["item"], res["exp"]
            diff = tuple(f for f in ("period", "active_cnt", "inactive_cnt", "phase") if it[f] != e[f])
            return dict(job=job, rej=True, cycle=k, pre_sync=bool(pre), n_after=n_after, diff=diff,
                        item={f: it[f] for f in ("period", "active_cnt", "phase")},
                        exp={f: e[f] for f in ("period", "active_cnt", "phase")})
    return dict(job=job, rej=False, n_after=n_after, n_cmp_after=n_cmp_after)


def gen(mode, a, rng):
    dcs = [0, 1, 0x3fff, 0x4000, 0x7fff, 0x8000, 0xbfff, 0xc000, 0xffff]
    c = dict(clk_div=rng.randint(a.min_div, a.max_div), dc_resn=rng.randint(a.min_resn, a.max_resn), en=1, invert=rng.randint(0, 1),
             phase_delay=rng.choice([0, 0, 0x4000, 0x8000, 0xc000, rng.randint(0, 0xffff)]), blink_en=0, htbt_en=0,
             dc_a=rng.choice(dcs + [rng.randint(0, 0xffff)]), dc_b=rng.choice(dcs + [rng.randint(0, 0xffff)]),
             blink_x=0, blink_y=0)
    if mode == "blink":
        c.update(blink_en=1, blink_x=rng.randint(0, a.max_x), blink_y=rng.randint(0, a.max_y))
    elif mode == "htbt":
        c.update(blink_en=1, htbt_en=1, blink_x=rng.randint(0, a.max_x),
                 blink_y=rng.choice([rng.randint(0, a.max_y), 0x0fff, 0x1fff, 0x3fff, 0x7fff, rng.randint(0, 0xffff)]) if a.max_y > 15 else rng.randint(0, a.max_y))
    P = period(c)
    ca = rng.randint(6, 12); sc = rng.randint(3, 4); se = rng.randint(3, 4)
    gmax = 5 * P + 2 + se if not a.no_excl else 12 * P
    ea = ca + rng.randint(max(1, se - sc + 1), gmax)
    return (c, ca, ea, sc, se, ea + a.pulses * P + 8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode"); ap.add_argument("--n", type=int, default=2000); ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--min-div", type=int, default=0); ap.add_argument("--max-div", type=int, default=1)
    ap.add_argument("--min-resn", type=int, default=0); ap.add_argument("--max-resn", type=int, default=1)
    ap.add_argument("--max-x", type=int, default=3); ap.add_argument("--max-y", type=int, default=3)
    ap.add_argument("--pulses", type=int, default=12); ap.add_argument("--no-excl", action="store_true")
    ap.add_argument("--excl", default="X_LATE_EN"); ap.add_argument("--show", type=int, default=6)
    ap.add_argument("--json")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    X = set() if a.no_excl else set(a.excl.split(","))
    jobs = []
    while len(jobs) < a.n:
        j = gen(a.mode, a, rng)
        if not excluded(j[0], j[1], j[2], j[3], j[4], X):
            jobs.append(j)
    R.build("master")
    with multiprocessing.Pool(3) as pool:
        res = pool.map(one, jobs, chunksize=20)
    rej = [r for r in res if r["rej"]]
    acc = [r for r in res if not r["rej"]]
    print(f"{a.mode}: {len(res)} runs, {len(rej)} rejected by the Python port; accepted runs compared "
          f"min/median {min([r['n_cmp_after'] for r in acc] or [0])}/{sorted([r['n_cmp_after'] for r in acc] or [0])[len(acc)//2]} items after PWM_EN; "
          f"{sum(r['n_cmp_after'] == 0 for r in acc)} accepted runs compared nothing")
    groups = collections.defaultdict(list)
    for r in rej:
        groups[(r["pre_sync"], r["diff"])].append(r)
    for k, v in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        print(f"  {len(v):5d}  pre_sync={k[0]} diff={k[1]}")
        for r in v[:a.show]:
            c, ca, ea, sc, se, n = r["job"]
            print("        ", {x: (hex(y) if y > 9 else y) for x, y in c.items() if x != "en"}, f"cntr@{ca} en@{ea} lead {sc}/{se} G={ea-ca} P={period(c)}",
                  f"fatal@{r['cycle']} item#{r['n_after']} obs={r['item']} exp={r['exp']}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rej, indent=1))


if __name__ == "__main__":
    main()
