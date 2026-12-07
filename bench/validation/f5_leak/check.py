#!/usr/bin/env python3
"""Hypothesis tests over leak.py's report: does any setup-only learner know more about F5 item classes than chance?

The null is what "the setup says nothing about the class" means: within each instance's items of one verdict, the true classes
are exchangeable given how many are conformant. It holds for a generator that draws classes independently given the verdict
(this tree's) and for one that fixes each instance's composition (the earlier ones), and it fixes the distribution of any
policy's score whatever the policy is. A policy that calls a of a group's n items conformant, k of which are, has a
hypergeometric number of true positives, so per template and learner:
  items    the true positives summed over the test instances of each verdict (exact: a convolution of the groups' laws);
  instance the number of test instances with every class right (exact: Poisson-binomial, prod over groups [a=k] / C(n, k)).
Each is tested one-sided. The generator's own claim that the class is uniform given the verdict is tested two-sided per
template and verdict. Holm's step-down keeps the family-wise error rate of all these tests at ALPHA; a rejection is a leak.
With --expect-leak the report is of a mutant generator, and at least one learner test must be rejected: the oracle can fail.

  check.py REPORT.json [--expect-leak]
"""
import json
import sys
from math import comb

import numpy as np

ALPHA = 0.01


def hypergeom(n, k, a):
    """P(tp = t) for t = 0..a: a items called conformant out of n, k of which are."""
    return [comb(k, t) * comb(n - k, a - t) / comb(n, a) for t in range(a + 1)]


def convolve(laws):
    """The law of a sum of independent integer variables, each given as P(0), P(1), ..."""
    out = np.ones(1)
    for law in laws:
        out = np.convolve(out, law)
    return out


def upper_tail(law, x):
    return min(1.0, float(law[x:].sum()))


def item_test(draws, verdict):
    groups = [g for _, _, gs in draws for g in gs if g[0] == verdict]
    if not groups:
        return None
    law = convolve([hypergeom(n, k, a) for _, n, k, a, _ in groups])
    tp = sum(g[4] for g in groups)
    n_items = sum(g[1] for g in groups)
    correct = sum(n - a - k + 2 * t for _, n, k, a, t in groups)
    expected = sum(n - a - k + 2 * sum(i * p for i, p in enumerate(hypergeom(n, k, a))) for _, n, k, a, _ in groups)
    return upper_tail(law, tp), dict(items=n_items, accuracy=round(correct / n_items, 4), chance=round(expected / n_items, 4))


def instance_test(draws):
    ps = []
    for _, _, gs in draws:
        p = 1.0
        for _, n, k, a, _ in gs:
            p *= (a == k) / comb(n, k)
        ps.append(p)
    law = convolve([[1 - p, p] for p in ps])
    hits = sum(ok for _, ok, _ in draws)
    return upper_tail(law, hits), dict(instances=len(draws), all_right=hits, chance=round(sum(ps), 4))


def balance_test(conformant, total):
    if total == 0 or conformant in (0, total):
        return None                        # one class only for this verdict: nothing to balance
    tail = lambda lo, hi: sum(comb(total, i) for i in range(lo, hi + 1)) / 2 ** total   # exact integers, then one division
    lo, hi = tail(0, conformant), tail(conformant, total)
    return min(1.0, 2 * min(lo, hi)), dict(conformant=conformant, items=total)


def tests(rep):
    """(template, what, p, detail) for every test of the report."""
    out = []
    for t, r in sorted(rep.items()):
        for v, (c, n) in sorted(r["class_counts"].items()):
            got = balance_test(c, n)
            if got:
                out.append((t, f"generator: class uniform given {v}", *got))
        for key, m in sorted(r["learners"].items()):
            for v in ("ACCEPT", "REJECT"):
                got = item_test(m["draws"], v)
                if got:
                    out.append((t, f"{key}: {v} items", *got))
            out.append((t, f"{key}: instances all right", *instance_test(m["draws"])))
    return out


def holm(results, alpha=ALPHA):
    """The tests rejected by Holm's step-down procedure at family-wise level alpha."""
    order = sorted(range(len(results)), key=lambda i: results[i][2])
    rejected = []
    for rank, i in enumerate(order):
        if results[i][2] > alpha / (len(results) - rank):
            break
        rejected.append(results[i])
    return rejected


def leaks(rep):
    """The rejected learner tests (a learner beats chance); a rejected generator-balance test is reported by `unbalanced`."""
    return [x for x in holm(tests(rep)) if not x[1].startswith("generator:")]


def unbalanced(rep):
    return [x for x in holm(tests(rep)) if x[1].startswith("generator:")]


def main():
    rep = json.load(open(sys.argv[1]))
    expect_leak = "--expect-leak" in sys.argv
    found, skew = leaks(rep), unbalanced(rep)
    print(f"{len(tests(rep))} tests, Holm family-wise level {ALPHA}")
    for x in found:
        print("LEAK", x[0], x[1], f"p={x[2]:.3g}", x[3])
    for x in skew:
        print("UNBALANCED", x[0], x[1], f"p={x[2]:.3g}", x[3])
    ok = bool(found) if expect_leak else not (found or skew)
    print(("PASS" if ok else "FAIL") + (" (mutant: a leak was found, as it must be)" if expect_leak
                                        else " (no setup-only learner beats chance; classes balanced as the generator states)"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
