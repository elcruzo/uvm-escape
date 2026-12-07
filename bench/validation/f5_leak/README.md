# F5 setup-leak oracle

Written by the fifth independent auditor for `bench/AUDIT_05c.md` (`feats.py`, `gen.py`, `leak.py`), adopted with `check.py` as
the test that F5 items cannot be answered without reading the trace's pin columns.

1. `gen.py` draws fresh F5 instances (seeds `f5leak|<generator>|<template>|<draw>`, never the hidden seed) and writes every item's
   setup-only features (`feats.py`: the header, trace length, stimulus columns, replay setup, stored verdict, position).
2. `leak.py` fits gradient boosting, a random forest, k-nearest neighbours and the best lookup table on draws 0..199, answers
   draws 200..300 with each and with a prior-only policy, and records per instance and verdict how many items there are (n), how
   many are conformant (k), how many the policy called conformant (a) and how many of those it got right (tp).
3. `check.py` tests every learner against chance with exact laws: if the setup says nothing about the class, the classes within
   an instance's items of one verdict are exchangeable given k, so tp is hypergeometric whatever the policy is. The item test is
   one-sided on the summed tp of each verdict, the instance test one-sided on the number of instances with every class right
   (Poisson-binomial). It also tests the generator's claim that the two classes are equally likely given the verdict. Holm's
   step-down keeps the family-wise error rate of all these tests at 0.01; a rejected learner test is a leak.
4. `selftest.py` checks `check.py` on reports simulated from first principles: its false-rejection rate under the null, that it
   finds a learner right on 62% of items, and that it finds a 60/40 class skew.

`run_tanuki.sh` runs steps 1 and 2 in the agent sandbox image on the repository's generator and on two mutants that must fail:
the generators of commits `2e90318` and `8fc7a57`, which the audits found leaking. It records the sha256 of the `templates.py` the
generator ran from in `outputs/F5_LEAK_provenance.json`; case c4 of `audit05_corrections.py` refuses reports of other bytes.

An earlier `check.py` compared each learner with the prior-only policy's own test score under fixed margins (0.05, 0.03). Both
scores are noisy (about 500 test items per template and verdict, so a standard deviation near 0.03 on their difference), and with
64 comparisons it flagged chance: the repository's generator failed on one lookup-table lift of 0.056 while every learner,
the prior included, scored at chance. The exact null removes the prior's noise and the multiple-comparison error.
