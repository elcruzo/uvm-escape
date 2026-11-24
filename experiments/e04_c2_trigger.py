#!/usr/bin/env python3
"""E04: trigger of classes C2/C3 (expectation ahead of the design), measured on fresh traces.

For each sampled configuration the original RTL is simulated (private trace file per run), the
Python checker port is run on the trace, and with --replay the real UVM classes are run as well
(harness/replay, default mode; one private file per run; workers never share a file).

Measured per run:
  D  item lag: (index, counted from the scoreboard's PWM_EN write, of the first monitor item that
     shows the second blink phase) - (X + 1).  D = 0 means the expectation is aligned.
  verdict of the port and, with --replay, of the real classes.
Predicted per run: rule() below, derived from pwm_scoreboard.sv (docs/RESULTS_E04.md, Section 3.2).

  e04_c2_trigger.py --mode blink --n 6000 [--P 2] [--replay] [--seed 1] [--out results/e04/c2_trigger_blink_P2.json]
"""
import argparse, collections, json, multiprocessing, os, pathlib, random, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "checker_models"), str(ROOT / "rtl_harness"), str(ROOT / "harness/replay")]
import trace as T, pwm_checker_model as C, run_rtl as R  # noqa: E402
KEYS6 = ("cntr_en", "start_cntr", "pwm", "en", "en_tl", "cntr_en_tl")
WORK = pathlib.Path(tempfile.gettempdir()) / "e04_c2_trigger"


def lead_formula(P, G, ke):
    """L of RESULTS_E04 Section 1: multiples m of P, m >= P, with G - k_e - 2 <= m <= G."""
    return sum(1 for m in range(P, G + 1, P) if m + ke + 2 >= G)


def rule(X, Y, D, htbt=False):
    """Verdict predicted from the scoreboard source (docs/RESULTS_E04.md, Section 3.2) for a
    configuration with observably different duty in consecutive phases, from the item lag D.
    lo/hi: shorter/longer phase parameter (heartbeat: both X).  Returns a branch name or None."""
    lo, hi = (X, X) if htbt else (min(X, Y), max(X, Y))
    if D is None or hi < 4:
        return None                       # hi < 4: no item is ever compared (window re-armed every phase)
    if lo <= 2 and D >= lo + 1:
        return "C3-overrun"               # expectation has left the short phase: rewind (:314-321) or expiry in the wrong phase
    if D >= 4:
        return "C2-expiry"                # window of :571 expired, old-phase item compared (:375, :400, :384)
    if D == 3 and 3 <= lo <= 6:
        return "C2-advance"               # ign = 0 and blink_cnt = lo - 3 < SettleTime (:303) -> advance (:322-324)
    return None


def lag_formula_p2(G, ke, phi):
    """Item lag at P = 2 as a function of the write timing: D = L + phi - 1 (not below 0)."""
    return max(lead_formula(2, G, ke) + phi - 1, 0)


def one(job):
    idx, c, ca, ea, sc, se, n, do_replay = job
    WORK.mkdir(exist_ok=True)
    f = WORK / f"run_{os.getpid()}_{idx}.txt"                      # private file: pid and job index
    tr = R.run(c, n, ca, "master", out=str(f) + ".rtl", en_wr_at=ea)
    rows = [(x[0], x[1], x[2], x[3], int(k >= ea - se), int(k >= ca - sc)) for k, x in enumerate(tr.cycles)]
    T.write(f, T.Trace(c, rows))
    P = (c["clk_div"] + 1) << (c["dc_resn"] + 1)
    actA = (c["dc_a"] >> (15 - c["dc_resn"])) * (c["clk_div"] + 1)
    actB = (c["dc_b"] >> (15 - c["dc_resn"])) * (c["clk_div"] + 1)
    ck = C.MasterChecker(c); i = -1; seenA = actA == 0; iB = None; rej = None; ncmp = 0; n_idle = 0
    for k, r in enumerate(rows):
        res = ck.step(dict(zip(KEYS6, r)))
        if res is None or k < ea - se:
            continue
        i += 1
        a = res["item"]["active_cnt"]
        if not seenA and a == actA:
            seenA = True
        if not seenA and a == 0:
            n_idle += 1
        if iB is None and seenA and a != actA and not (actA != 0 and a == 0 and i < c["blink_x"]):
            iB = i
        ncmp += res["action"] == "compared"
        if res["action"] == "FATAL" and rej is None:
            rej = k
    out = dict(idx=idx, cfg=c, c=ca, e=ea, k_c=sc, k_e=se, G=ea - ca, L=lead_formula(P, ea - ca, se),
               phi=int((c["phase_delay"] & ~(0x7fff >> c["dc_resn"]) & 0xffff) != 0), D=None if iB is None else iB - (c["blink_x"] + 1),
               port=("REJECT" if rej is not None else "ACCEPT"), port_fatal_cycle=rej, port_compared=ncmp)
    if do_replay:
        import replay as RP
        j = RP.run(str(f), "master", ea - se, ca - sc)
        out["uvm"] = j["verdict"]; out["uvm_compared"] = j.get("n_compared")
    for g in (f, pathlib.Path(str(f) + ".rtl")):
        g.unlink(missing_ok=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="blink"); ap.add_argument("--n", type=int, default=4000); ap.add_argument("--P", type=int, default=2)
    ap.add_argument("--seed", type=int, default=1); ap.add_argument("--replay", action="store_true"); ap.add_argument("--out")
    ap.add_argument("--xmax", type=int, default=9); ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    div, resn = {2: (0, 0), 4: (0, 1), 8: (1, 1)}[a.P]
    jobs = []
    for idx in range(a.n):
        big = rng.random() < 0.2
        X = rng.choice([7, 11, 15, 20, 30]) if big else rng.randint(0, a.xmax)
        Y = rng.choice([11, 17, 23, 30]) if big else rng.randint(0, a.xmax)
        hi = rng.choice([0x8000, 0xc000, 0xffff]); lo = rng.choice([0, 0x4000] if resn else [0, 0x4000, 0x7fff])
        A, B = (hi, lo) if rng.random() < 0.5 else (lo, hi)
        c = dict(T.CFG_DEFAULT, clk_div=div, dc_resn=resn, invert=rng.randint(0, 1), phase_delay=rng.choice([0, 0, 0x4000, 0x8000, 0xaaaa, 0xc000]),
                 blink_en=1, htbt_en=0, dc_a=A, dc_b=B, blink_x=X, blink_y=Y)
        if a.mode == "htbt":                                             # first step observable at every resolution used
            A, B, Y = rng.choice([(0x4000, 0xc000, 0x3fff), (0xc000, 0x4000, 0x7fff), (0, 0x8000, 0x7fff), (0x8000, 0, 0x7fff)])
            c.update(htbt_en=1, dc_a=A, dc_b=B, blink_y=Y)
        ca = rng.randint(6, 12); sc = rng.randint(3, 4); se = rng.randint(3, 4)
        ea = ca + rng.randint(max(1, se - sc + 1), 5 * a.P + 2 + se)       # outside C1
        jobs.append((idx, c, ca, ea, sc, se, ea + (3 * (X + (X if a.mode == 'htbt' else Y) + 2) + 12) * a.P + 8, a.replay))
    R.build("master")
    if a.replay:
        import replay as RP; RP.build("master")
    with multiprocessing.Pool(a.workers) as pool:
        res = pool.map(one, jobs, chunksize=10)
    key = "uvm" if a.replay else "port"
    tab = collections.Counter(); fm = collections.Counter()
    for r in res:
        c = r["cfg"]; pred = rule(c["blink_x"], c["blink_y"], r["D"], bool(c["htbt_en"]))
        if (c["dc_a"] >> (15 - c["dc_resn"])) == (c["dc_b"] >> (15 - c["dc_resn"])) and not c["htbt_en"]:
            pred = None                   # no observable duty difference
        r["predicted"] = pred
        tab[(pred or "none", r[key])] += 1
        if a.P == 2 and r["D"] is not None and c["blink_x"] >= 1:
            fm[r["D"] == lag_formula_p2(r["G"], r["k_e"], r["phi"])] += 1
    print(f"{a.mode} P={a.P} n={len(res)} verdict source: {key}")
    for k, v in sorted(tab.items()):
        print("  predicted", k[0], "observed", k[1], v)
    agree = sum(v for k, v in tab.items() if (k[0] != "none") == (k[1] == "REJECT"))
    print(f"  rule agrees with the observed verdict on {agree} of {len(res)} runs")
    if a.P == 2:
        print(f"  lag formula D = L + phi - 1 equals the measured lag on {fm[True]} of {fm[True] + fm[False]} runs (X >= 1)")
    if a.replay:
        print("  port vs real classes disagreements:", sum(r["port"] != r["uvm"] for r in res), "| HARNESS_ERROR:", sum(r["uvm"] not in ("ACCEPT", "REJECT") for r in res))
    if a.out:
        pathlib.Path(a.out).write_text(json.dumps(res))


if __name__ == "__main__":
    main()
