#!/usr/bin/env python3
"""check.py on SYNTHETIC reports simulated from first principles (no generator, no learner): its size and its power.

  size   reports shaped like a real one (8 templates, 5 learners, 101 test instances of 10 items, each item's verdict a coin and
         its class a coin, every policy ignoring the class) are judged leak-free in at least 1 - ALPHA of them, up to binomial
         noise (at most 6 false rejections in 200 reports at ALPHA = 0.01: P(Bin(200, 0.01) > 6) < 0.005);
  power  one learner that gets each two-class item right with probability 0.62, on one template, is a leak in at least 95 of 100;
  skew   a generator whose classes are conformant with probability 0.6 given the verdict is reported unbalanced in at least 95 of 100.

  python3 selftest.py
"""
import random
import sys

import check as LK

LEARNERS = ("hgb", "rf", "knn", "table", "prior")


def draw(rng, right=0.5, q=0.5):
    """One test instance: [draw, all right, groups]; each item's class is conformant with probability q; the policy is right with
    probability `right` independently of the class (0.5: it knows nothing)."""
    items = []
    for _ in range(10):
        v = rng.choice(("ACCEPT", "REJECT"))
        truth = rng.random() < q
        called = truth if rng.random() < right else not truth
        items.append((v, truth, called))
    groups = []
    for v in ("ACCEPT", "REJECT"):
        its = [(t, c) for vv, t, c in items if vv == v]
        if its:
            groups.append([v, len(its), sum(t for t, _ in its), sum(c for _, c in its), sum(t and c for t, c in its)])
    return [0, all(t == c for _, t, c in items), groups]


def report(rng, leaky=None, right=0.62, q=0.5):
    rep = {}
    for t in range(8):
        name = f"SYNTHETIC-{t}"
        learners = {k: {"draws": [draw(rng, right if (name, k) == leaky else 0.5, q) for _ in range(101)]} for k in LEARNERS}
        counts = {v: [0, 0] for v in ("ACCEPT", "REJECT")}
        for _ in range(3010):
            v = rng.choice(("ACCEPT", "REJECT")); counts[v][1] += 1; counts[v][0] += rng.random() < q
        rep[name] = {"learners": learners, "class_counts": counts}
    return rep


def main():
    rng = random.Random(20261207)
    false = sum(bool(LK.leaks(r) or LK.unbalanced(r)) for r in (report(rng) for _ in range(200)))
    power = sum(bool(LK.leaks(report(rng, leaky=("SYNTHETIC-3", "rf")))) for _ in range(100))
    skew = sum(bool(LK.unbalanced(report(rng, q=0.6))) for _ in range(100))
    checks = [("size: false rejections in 200 null reports <= 6", false <= 6, false),
              ("power: a 0.62-accurate learner found in >= 95 of 100", power >= 95, power),
              ("skew: a 0.6 class rate found in >= 95 of 100", skew >= 95, skew)]
    for name, ok, n in checks:
        print(("PASS " if ok else "FAIL ") + f"{name} (got {n})")
    return 0 if all(ok for _, ok, _ in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
