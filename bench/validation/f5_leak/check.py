#!/usr/bin/env python3
"""Hypothesis tests over leak.py's report: does a setup-only policy know anything about F5 item classes beyond chance?

The null is what "the setup says nothing about the class" means for this generator: given the verdict, each item's class is an
independent fair choice between the verdict's design classes. Its consequences, each tested per template:
  items        within an instance's items of one verdict, the classes are exchangeable given how many are conformant (k), so a
               policy that calls a of the n items conformant has a hypergeometric number of true positives (tp); the item test
               is one-sided on tp summed over the test instances, per verdict and learner;
  instance     the number of test instances with every class right is Poisson-binomial, prod over groups [a=k] / C(n, k);
               one-sided, per learner;
  balance      the conformant count over all items of a two-class verdict is Bin(N, 1/2); two-sided;
  composition  k | n is Bin(n, 1/2) in every instance: D = sum (2k - n)^2 over the instances' groups of a two-class verdict,
               two-sided (a fixed composition makes D small; instance-level features that predict k make it large);
  independence the two verdicts' compositions are independent: S = sum (2k_A - n_A)(2k_R - n_R) over instances, two-sided.
The item and instance tests condition on k, so composition and independence are what a leak through k would fail
(bench/AUDIT_05d.md, correction 3). Holm's step-down keeps the family-wise error rate of all tests at ALPHA; a rejected
learner test is a leak, a rejected generator test is a generator that does not do what it states.
With --expect-leak the report is of a mutant generator, and at least one learner test must be rejected: the oracle can fail.

Sums of independent integer variables are computed from their exact laws (identical laws grouped, combined by FFT powers);
tail probabilities are accurate to about 1e-12, far below the Holm thresholds (about 1e-4 and above).

  check.py REPORT.json [--expect-leak]
"""
import collections
from functools import lru_cache
import json
import sys
import math
from math import comb

import numpy as np

ALPHA = 0.01


def sum_law(laws):
    """Law of a sum of independent integer variables, each (offset, (P(offset), P(offset+1), ...)): (offset of the sum, probs)."""
    counts = collections.Counter(laws)
    size = sum((len(p) - 1) * m for (_, p), m in counts.items()) + 1
    nfft = 1 << (size - 1).bit_length()
    acc = np.ones(nfft // 2 + 1, dtype=complex)
    for (_, probs), m in counts.items():
        acc *= np.fft.rfft(np.array(probs), nfft) ** m
    law = np.clip(np.fft.irfft(acc, nfft)[:size], 0.0, None)
    return sum(off * m for (off, _), m in counts.items()), law


def upper(offset, law, x):
    return min(1.0, float(law[max(0, x - offset):].sum()))


def two_sided(offset, law, x):
    i = x - offset
    lo, hi = float(law[:i + 1].sum()), float(law[i:].sum())
    return min(1.0, 2 * min(lo, hi))


@lru_cache(maxsize=None)
def hypergeom(n, k, a):
    """P(tp = t) for t = 0..a: a items called conformant out of n, k of which are."""
    return tuple(comb(k, t) * comb(n - k, a - t) / comb(n, a) for t in range(a + 1))


@lru_cache(maxsize=None)
def binom_half(n):
    return tuple(comb(n, i) / 2 ** n for i in range(n + 1))


def item_test(draws, verdict):
    groups = [g for _, _, gs in draws for g in gs if g[0] == verdict]
    if not groups:
        return None
    offset, law = sum_law([(0, hypergeom(n, k, a)) for _, n, k, a, _ in groups])
    n_items = sum(g[1] for g in groups)
    correct = sum(n - a - k + 2 * t for _, n, k, a, t in groups)
    expected = sum(n - a - k + 2 * sum(i * p for i, p in enumerate(hypergeom(n, k, a))) for _, n, k, a, _ in groups)
    return upper(offset, law, sum(g[4] for g in groups)), dict(items=n_items, accuracy=round(correct / n_items, 4), chance=round(expected / n_items, 4))


def instance_test(draws):
    ps = []
    for _, _, gs in draws:
        p = 1.0
        for _, n, k, a, _ in gs:
            p *= (a == k) / comb(n, k)
        ps.append(p)
    offset, law = sum_law([(0, (1 - p, p)) for p in ps])
    hits = sum(ok for _, ok, _ in draws)
    return upper(offset, law, hits), dict(instances=len(draws), all_right=hits, chance=round(sum(ps), 4))


def balance_test(conformant, total):
    i = np.arange(total + 1)
    law = np.exp(_lgamma(total + 1) - _lgamma(i + 1) - _lgamma(total - i + 1) - total * np.log(2.0))   # Bin(total, 1/2)
    return two_sided(0, law, conformant), dict(conformant=conformant, items=total)


def _lgamma(x):
    return np.vectorize(math.lgamma)(x) if np.ndim(x) else math.lgamma(x)


@lru_cache(maxsize=None)
def _square_law(n):
    """Law of (2k - n)^2 for k ~ Bin(n, 1/2), on 0..n^2."""
    out = [0.0] * (n * n + 1)
    for k, p in enumerate(binom_half(n)):
        out[(2 * k - n) ** 2] += p
    return 0, tuple(out)


@lru_cache(maxsize=None)
def _product_law(na, nr):
    """Law of (2kA - nA)(2kR - nR) for independent kA ~ Bin(nA, 1/2), kR ~ Bin(nR, 1/2), on -nA*nR..nA*nR."""
    out = [0.0] * (2 * na * nr + 1)
    for ka, pa in enumerate(binom_half(na)):
        for kr, pr in enumerate(binom_half(nr)):
            out[(2 * ka - na) * (2 * kr - nr) + na * nr] += pa * pr
    return -na * nr, tuple(out)


def composition_test(compositions, verdict):
    groups = [(n, k) for _, gs in compositions for v, n, k in gs if v == verdict]
    offset, law = sum_law([_square_law(n) for n, _ in groups])
    d = sum((2 * k - n) ** 2 for n, k in groups)
    return two_sided(offset, law, d), dict(instances=len(groups), dispersion=d, expected=sum(n for n, _ in groups))


def independence_test(compositions):
    pairs = [(dict((v, (n, k)) for v, n, k in gs)) for _, gs in compositions]
    pairs = [(p["ACCEPT"], p["REJECT"]) for p in pairs if len(p) == 2]
    if not pairs:
        return None
    offset, law = sum_law([_product_law(a[0], r[0]) for a, r in pairs])
    s = sum((2 * a[1] - a[0]) * (2 * r[1] - r[0]) for a, r in pairs)
    return two_sided(offset, law, s), dict(instances=len(pairs), cross=s)


def _two_class(r):
    return {v for v, (c, n) in r["class_counts"].items() if 0 < c < n}


def generator_tests(t, r):
    out, two = [], _two_class(r)
    for v in sorted(two):
        out.append((t, f"generator: class uniform given {v}", *balance_test(*r["class_counts"][v])))
        out.append((t, f"generator: composition Bin(n, 1/2) given {v}", *composition_test(r["compositions"], v)))
    if two == {"ACCEPT", "REJECT"} and (got := independence_test(r["compositions"])):
        out.append((t, "generator: compositions independent across verdicts", *got))
    return out


def learner_tests(t, r):
    out = []
    for key, m in sorted(r["learners"].items()):
        for v in ("ACCEPT", "REJECT"):
            if (got := item_test(m["draws"], v)):
                out.append((t, f"{key}: {v} items", *got))
        out.append((t, f"{key}: instances all right", *instance_test(m["draws"])))
    return out


def tests(rep):
    """(template, what, p, detail) for every test of the report."""
    return [x for t, r in sorted(rep.items()) for x in generator_tests(t, r) + learner_tests(t, r)]


def holm(results, alpha=ALPHA):
    """The tests rejected by Holm's step-down procedure at family-wise level alpha."""
    order = sorted(range(len(results)), key=lambda i: results[i][2])
    rejected = []
    for rank, i in enumerate(order):
        if results[i][2] > alpha / (len(results) - rank):
            break
        rejected.append(results[i])
    return rejected


def judgement(rep):
    """(rejected learner tests: leaks, rejected generator tests), from one Holm procedure over every test of the report."""
    rejected = holm(tests(rep))
    return [x for x in rejected if not x[1].startswith("generator:")], [x for x in rejected if x[1].startswith("generator:")]


def leaks(rep):
    return judgement(rep)[0]


def unbalanced(rep):
    return judgement(rep)[1]


def main():
    rep = json.load(open(sys.argv[1]))
    expect_leak = "--expect-leak" in sys.argv
    found, skew = judgement(rep)
    print(f"{len(tests(rep))} tests, Holm family-wise level {ALPHA}")
    for x in found:
        print("LEAK", x[0], x[1], f"p={x[2]:.3g}", x[3])
    for x in skew:
        print("GENERATOR", x[0], x[1], f"p={x[2]:.3g}", x[3])
    ok = bool(found) if expect_leak else not (found or skew)
    print(("PASS" if ok else "FAIL") + (" (mutant: a leak was found, as it must be)" if expect_leak
                                        else " (no setup-only learner beats chance; the generator's classes are fair coins given the verdict)"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
