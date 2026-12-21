# F5 setup-leak oracle

Written by the fifth independent auditor for `bench/AUDIT_05c.md` (`feats.py`, `gen.py`, `leak.py`), adopted with `check.py` and
corrected after `bench/AUDIT_05d.md`. It tests that an F5 item's class cannot be told without reading what the DUT produced: the
pin columns, and the PATTGEN enable fall, which the scenario places after the DUT's `intr_done` and so copies it.

1. `build_sims.py` builds every simulator the F5 kinds can evaluate (a draw builds only the variants it happens to use).
2. `gen.py` draws fresh F5 instances (seeds `f5leak|<generator>|<template>|<draw>`, never the hidden seed) and writes each item's
   setup fields and, separately, its outputs (`feats.py`): the header, trace length, the stimulus fixed before the run, the replay
   setup, the stored verdict and the position are setup; the pins and the enable fall with its tail are outputs.
3. `leak.py` fits gradient boosting, a random forest, k-nearest neighbours, the best lookup table and a prior-only constant on draws
   0..199 of each template, answers every later draw, and records per instance and verdict how many items there are (n), how many
   are conformant (k), how many the policy called conformant (a) and how many of those were right (tp), plus every draw's (n, k).
4. `check.py` tests the null that, given the verdict, each item's class is an independent fair choice. Learner tests (items: tp is
   hypergeometric given n, k, a; instances: all-right count is Poisson-binomial) are one-sided; generator tests (class balance;
   composition k | n ~ Bin(n, 1/2) by its dispersion; independence of the two verdicts' compositions) are two-sided, because the
   learner tests condition on k and cannot see a leak through it. Holm's step-down keeps the family-wise error rate at 0.01.
5. `selftest.py` checks `check.py` on reports simulated from first principles: FFT sums against plain convolution; false rejections
   in 1000 null reports within the 0.01 level; power of at least 80% against a learner right on 55% of items, and against one
   that gets 2% more instances fully right; a 60/40 skew, a fixed composition and an instance-level tell found as generator failures.

`run_tanuki.sh` runs steps 1 to 3 in the agent sandbox image on the repository's generator and on two mutants that must fail,
the generators of commits `2e90318` and `8fc7a57`, which the audits found leaking. It draws 1001 instances per template (801
tested): at 101 test instances the tests could miss item lifts up to about 0.10 and pass-rate leaks of 3 to 5%; at 801, about
0.05 and 1% (`bench/AUDIT_05d.md`, section 3). `outputs/F5_LEAK_provenance.json` records the sha256 of the generator, of these
scripts and of the mutants' `templates.py` as they ran, and the image by its ID; case c4 of `audit05_corrections.py` refuses
receipts of other bytes, another image or other draw counts.

The first `check.py` compared each learner with the prior-only policy's own test score under fixed margins (0.05, 0.03); both
scores are noisy, and with 64 comparisons it flagged chance on this generator (a lookup-table lift of 0.056, raw p 0.095).
