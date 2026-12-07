#!/usr/bin/env python3
"""check.py on SYNTHETIC reports simulated from first principles (no generator, no learner): its size, its power at the effects
the design claims to detect, and its generator tests. Reports have the shape of run_tanuki.sh's (8 templates, 5 learners, 1001
draws of 10 items, the last 801 tested; each item's verdict a coin; two-class verdicts).

  sums     the FFT sums of check.sum_law equal sequential convolution on random laws (max abs difference < 1e-12)
  size     1000 null reports (classes fair coins, policies blind): false rejections <= B, the least B with
           P(Bin(1000, 0.01) > B) < 0.005, so a family-wise error of 0.01 passes and one of 0.025 fails
  power    one learner right on each item with probability 0.55, on one template, is a leak in >= 80% of 200 reports;
           one learner that gets 2% more instances fully right than chance is a leak in >= 80% of 200
  generator classes conformant with probability 0.6 (skew), every instance's composition fixed at n // 2 (the earlier generators'
           shape), and an instance-level tell (each instance all conformant or all violating per verdict with probability 0.2)
           are each reported as a generator failure in >= 95% of 100 reports

  python3 selftest.py [workers]
"""
import multiprocessing as mp
import random
import sys
from math import comb

import numpy as np

import check as LK

LEARNERS = ("hgb", "rf", "knn", "table", "prior")
DRAWS, TEST_FROM, ITEMS = 1001, 200, 10


def _classes(rng, n, mode, q):
    if mode == "fixed":
        k = n // 2
        return [True] * k + [False] * (n - k)
    if mode == "tell" and rng.random() < 0.2:
        return [rng.random() < 0.5] * n
    return [rng.random() < q for _ in range(n)]


def _instance(rng, mode, q):
    verdicts = [rng.choice(("ACCEPT", "REJECT")) for _ in range(ITEMS)]
    return {v: _classes(rng, verdicts.count(v), mode, q) for v in ("ACCEPT", "REJECT") if v in verdicts}


def _policy(rng, truth, right, all_right):
    """A call per item: right with probability `right`; with probability `all_right` every call of the instance is right."""
    if rng.random() < all_right:
        return {v: list(t) for v, t in truth.items()}
    return {v: [c if rng.random() < right else not c for c in t] for v, t in truth.items()}


def _draw_record(d, truth, calls):
    groups = [[v, len(t), sum(t), sum(calls[v]), sum(a and b for a, b in zip(t, calls[v]))] for v, t in truth.items()]
    return [d, all(calls[v] == t for v, t in truth.items()), groups]


def report(seed, mode="fair", q=0.5, leaky=None, right=0.55, all_right=0.0):
    rng, rep = random.Random(seed), {}
    for ti in range(8):
        name = f"SYNTHETIC-{ti}"
        inst = [_instance(rng, mode, q) for _ in range(DRAWS)]
        learners = {}
        for key in LEARNERS:
            lk = (name, key) == leaky
            learners[key] = {"draws": [_draw_record(d, inst[d], _policy(rng, inst[d], right if lk else 0.5, all_right if lk else 0.0))
                                       for d in range(TEST_FROM, DRAWS)]}
        counts = {v: [sum(sum(i[v]) for i in inst if v in i), sum(len(i[v]) for i in inst if v in i)] for v in ("ACCEPT", "REJECT")}
        comps = [[d, [[v, len(t), sum(t)] for v, t in i.items()]] for d, i in enumerate(inst)]
        rep[name] = {"learners": learners, "class_counts": counts, "compositions": comps}
    return rep


def judge(args):
    seed, kind, kw = args
    rep = report(seed, **kw)
    found, skew = LK.judgement(rep)
    return kind, bool(found), bool(skew)


def sums_agree():
    rng, worst = random.Random(11), 0.0
    for _ in range(200):
        laws = [(0, LK.hypergeom(n, rng.randint(0, n), rng.randint(0, n))) if rng.random() < 0.5 else LK._product_law(rng.randint(1, 6), rng.randint(1, 6))
                for n in [rng.randint(1, 10) for _ in range(rng.randint(1, 60))]]
        off, law = LK.sum_law(laws)
        ref, roff = np.ones(1), 0
        for o, p in laws:
            ref, roff = np.convolve(ref, p), roff + o
        assert off == roff and len(law) == len(ref)
        worst = max(worst, float(np.abs(law - ref).max()))
    return worst


def size_bound(n=1000, alpha=0.01, tail=0.005):
    return next(b for b in range(n + 1) if sum(comb(n, i) * alpha ** i * (1 - alpha) ** (n - i) for i in range(b + 1, n + 1)) < tail)


CASES = [("null", 1000, {}), ("power_items", 200, {"leaky": ("SYNTHETIC-3", "rf"), "right": 0.55}),
         ("power_instances", 200, {"leaky": ("SYNTHETIC-5", "table"), "right": 0.5, "all_right": 0.02}),
         ("skew", 100, {"q": 0.6}), ("fixed", 100, {"mode": "fixed"}), ("tell", 100, {"mode": "tell"})]


def main():
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else mp.cpu_count()
    jobs = [(20261207 + 100_000 * c + i, kind, kw) for c, (kind, n, kw) in enumerate(CASES) for i in range(n)]
    with mp.Pool(workers) as pool:
        got = pool.map(judge, jobs, chunksize=4)
    tally = {kind: [0, 0, 0] for kind, _, _ in CASES}
    for kind, leak, gen in got:
        tally[kind][0] += 1; tally[kind][1] += leak; tally[kind][2] += gen
    b, worst = size_bound(), sums_agree()
    false = tally["null"][1] + sum(1 for k, l, g in got if k == "null" and g and not l)
    checks = [(f"sums: FFT equals sequential convolution (max abs difference {worst:.1e})", worst < 1e-12),
              (f"size: false rejections in 1000 null reports {false} <= {b}", false <= b),
              (f"power: 0.55-accurate learner found in {tally['power_items'][1]} of 200 (>= 160)", tally["power_items"][1] >= 160),
              (f"power: +2% instances fully right found in {tally['power_instances'][1]} of 200 (>= 160)", tally["power_instances"][1] >= 160)]
    checks += [(f"generator: {k} found in {tally[k][2]} of 100 (>= 95)", tally[k][2] >= 95) for k in ("skew", "fixed", "tell")]
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name, flush=True)
    return 0 if all(ok for _, ok in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
