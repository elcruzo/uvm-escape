"""E04 lead law (simulation only): blink-mode verdict of the Python checker port on the original RTL,
tabulated by (X, Y, item lead L, sign(A - B)).  Usage: e04_lead_law.py <P: 2|4|8> 2 [runs].
The second argument is the item-window offset; 2 is the definition of L in docs/RESULTS_E04.md."""
import sys, pathlib, json, random, collections, multiprocessing, os, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "checker_models"), str(ROOT / "rtl_harness")]
import trace as T, pwm_checker_model as C, run_rtl as R
KEYS6 = ("cntr_en", "start_cntr", "pwm", "en", "en_tl", "cntr_en_tl")
def one(job):
    c, ca, ea, sc, se, n = job
    tr = R.run(c, n, ca, "master", out=f"/tmp/e04_an_{os.getpid()}.txt", en_wr_at=ea)
    rows = [(x[0], x[1], x[2], x[3], int(k >= ea - se), int(k >= ca - sc)) for k, x in enumerate(tr.cycles)]
    ck = C.MasterChecker(c); L = 0; rej = None; ncmp = 0
    for k, r in enumerate(rows):
        res = ck.step(dict(zip(KEYS6, r)))
        if res is None: continue
        if k >= ea - se and k <= ea + OFF: L += 1
        if ck.channel_en and res["action"] == "compared": ncmp += 1
        if res["action"] == "FATAL": rej = k; break
    return (c, ca, ea, sc, se, L, rej, ncmp)
OFF = int(sys.argv[2]) if len(sys.argv) > 2 else 1
if __name__ == "__main__":
    P = int(sys.argv[1]); rng = random.Random(3); jobs = []
    div, resn = {2: (0, 0), 4: (0, 1), 8: (1, 1)}[P]
    for _ in range(int(sys.argv[3]) if len(sys.argv) > 3 else 12000):
        c = dict(T.CFG_DEFAULT, clk_div=div, dc_resn=resn, invert=rng.randint(0, 1), phase_delay=0, blink_en=1, htbt_en=0,
                 dc_a=rng.choice([0x8000, 0xffff, 0xc000]), dc_b=rng.choice([0, 0x4000 if resn == 0 else 0x4000 * 0]), blink_x=rng.randint(0, 7), blink_y=rng.randint(0, 7))
        if rng.random() < .5: c["dc_a"], c["dc_b"] = c["dc_b"], c["dc_a"]
        ca = rng.randint(6, 12); sc = rng.randint(3, 4); se = rng.randint(3, 4)
        ea = ca + rng.randint(max(1, se - sc + 1), 5 * P + 2 + se)
        jobs.append((c, ca, ea, sc, se, ea + 60 * P))
    R.build("master")
    with multiprocessing.Pool(3) as pool: res = pool.map(one, jobs, chunksize=50)
    g = collections.defaultdict(lambda: [0, 0])
    for c, ca, ea, sc, se, L, rej, ncmp in res:
        g[(c["blink_x"], c["blink_y"], L, c["dc_a"] > c["dc_b"])][rej is not None] += 1
    mixed = {k: v for k, v in g.items() if v[0] and v[1]}
    print("groups", len(g), "mixed", len(mixed), "runs in mixed", sum(sum(v) for v in mixed.values()), "of", len(res))
    Ls = sorted(set(k[2] for k in g))
    for ab in (True, False):
        print("A>B" if ab else "A<B", "L values", Ls, " cell: per L  R=all reject, .=all accept, m=mixed, ' '=no data")
        for x in range(8):
            print(f" X={x} ", "  ".join("".join(("R" if v[1] and not v[0] else "." if v[0] and not v[1] else "m") if (v := g.get((x, y, L, ab))) else " " for L in Ls) for y in range(8)))
    json.dump(res, open(ROOT / "results/e04/lead_law_P%d.json" % P, "w"))
