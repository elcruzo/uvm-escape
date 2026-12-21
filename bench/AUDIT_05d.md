# AUDIT_05d: re-audit of ee2edb4 (F5 generator, F5 setup-leak oracle, c4)

Repository `~/Desktop/uvm-escape`, branch `elcruzo/sbb-v0.1`, HEAD `ee2edb4`, read-only (git status after the audit: only `bench/runner/serve/`, untracked, created 11:32/11:40 local by someone else, not by this audit). Scratch: `~/agent-work/sbb-audit5/d/` (Mac), `~/agent-work/sbb-audit5d/` (tanuki). Hidden seed never used; no paid calls. Hidden instance material stayed on the Mac scratch; this report gives only counts, ids and pass/fail.

## Verdict: FIT WITH LISTED CORRECTIONS

The generator does what the commit says, and the null hypothesis is the right one for it: given the verdict, the class is independent of every field the setup determines. Three independent re-runs found no setup leak: the author's learners on 801 fresh test instances, my stronger learners on 301 fresh test instances, and the 16 real instances (0 of 16 passed). `check.py`'s statistics are exact. The corrections are about the oracle harness and what its receipt claims: the phase-1 build step is broken (I reproduced the failure), 301 draws is underpowered for the bound the claim implies, the test cannot see leaks that go through instance composition, and the wording about "pin columns" and the provenance/doc text don't match what the code does. None of them shows an F5 leak today.

## 1. Is the null right?

Read `bench/gen/templates.py` `_f5_slot` and `f5` (lines ~420–452 at ee2edb4; sha256 7a9e60ad…, equal to `F5_LEAK_provenance.json` and to the copy I ran on tanuki).

- **The "every class realised" filter.** A setup `st` is drawn from a random kind of verdict V, then kept iff for *every* class c of V some kind of class c gives (verdict V, design c) at exactly `st`. The keep decision is symmetric in the classes and is made before the class is drawn. The class is then `rng.choice(classes)`, independent of `st`. So P(st | c, V) = P(st | V) for every setup field (header, schedule, lag, n). **Sound.**
- **Which kind realises the class.** The first kind in a shuffled order that realises c. That changes only the pin columns and the requirement set, not `st`. **No setup channel.**
- **Trace length / stimulus.** PATTGEN `n = pg_len(cfg, sched, extra=dur+8)` and PWM `n`, `cntr_en_at`, `en_wr_at`, leads all come from `st`. The one DUT-dependent non-pin column is the PATTGEN enable fall: it is placed after `intr_done` (done + clear lag + disable lag), so it is a delayed copy of a pin. `leak.py:27` drops `en_fall`/`tail` from the setup set, but `feats.py:25` still puts them in the "setup" dict (see correction 4).
- **Composition, position, cross-verdict.** Each slot draws its verdict at the kinds' frequency and its class independently, so k | n ~ Bin(n, ½) for two-class verdicts, the ACCEPT and REJECT groups are independent, and position carries nothing. I tested all of this on 1001 fresh draws per template (42 generator tests, all accepted; smallest p 0.011, then 0.019, 0.061, 0.084, against Holm's first threshold 0.01/42). The same 42 tests on the author's 301 draws were all accepted too (smallest p 0.033).
- **What escapes `check.py`.** It conditions on k (`check.py:43–64`), so a leak where instance-level features predict k (composition), rather than which item is which, is invisible to it by construction. The only generator test (`check.py:67–72`) is marginal class balance. This generator has no such leak (above), but the oracle could not fail on one (correction 3).

## 2. Statistics in check.py and selftest.py

- Hypergeometric law `C(k,t)C(n−k,a−t)/C(n,a)`: correct. Accuracy is affine in tp given (n, k, a) (`correct = n − a − k + 2tp`), so the tp test is the accuracy test.
- Item test: the sum over independent groups uses the convolution of their laws, and the one-sided upper tail is exact. Correct.
- Instance test: P(all right) = Π_groups [a=k]/C(n,k), and the number of hits is Poisson-binomial by convolution. Correct, and it matches `leak.py`'s `design_ok`.
- Balance test: exact Bin(N, ½) with the doubled smaller tail. Valid, slightly conservative. The identical p = 8.58e-15 on the mutants comes from symmetry (602/1505 and 903/1505), not a bug.
- Holm step-down: correct.
- `selftest.py` is a fair simulation (classes and calls are independent coins under the null), but weak. "≤ 6 false rejections in 200" cannot tell a size of 0.01 from 0.025, and power is shown at only one large effect (0.62). See correction 7.
- Re-run here: `check.py` gives PASS on all three committed reports (repo 0/134; m2e90318 44 leaks; m8fc7a57 37). `selftest.py` gives 2/200, 98/100, 100/100, matching the commit. The `class_counts` in `F5_LEAK_repo.json` match the author's draw files on tanuki exactly. All three draw sets are complete: 2,408 (template, draw) pairs each, every one with exactly 10 items, 301 draws per template.

## 3. Power (what 301 draws can miss)

`power.py` takes the group structure of `F5_LEAK_repo.json` and simulates a leaking policy. The table gives the probability that the first Holm rejection happens (p < 0.01/134).

| Leak | 301 draws (101 test instances) | 1001 draws (801 test instances, what `leak.py` does with no code change) |
|---|---|---|
| item accuracy 0.55 (vs 0.5) | 0.3–15% | 80–100% |
| item accuracy 0.60 | 31–95% (PATTGEN/PWM master ~31–76%) | ~100% |
| item accuracy 0.65 | 92–100% | 100% |
| whole-instance pass rate +3% | 29–42% | — |
| whole-instance pass rate +5% | 72–77% | — |
| whole-instance pass rate +1% / +2% | — | 72–81% / 99–100% |

What this means for scoring (reward = 0.6·pass + 0.4·weighted partial, design 3 / checker 2 / requirements 1). At 301 draws an undetected item lift of about 0.10 is possible, worth about 0.03 of reward per instance through partial credit, and a pass-rate leak of 3–5% per instance can slip through. That is not adequate for a claim that F5 cannot be scored without the trace. At 1001 draws the misses shrink to an item lift of about 0.05 (≈0.015 reward) and a pass-rate leak of about 1%. **That is adequate.** A pooled, score-based statistic (Mann–Whitney/AUC per template, one test per template and learner) adds power on top. I used it below.

## 4. Independent re-runs

**Fresh draws.** The repository's generator via `f5_leak/gen.py`, with seeds `f5leak|audit05d|<template>|<draw>`. 1001 draws per template, 8,008 draws in all, 80,080 items. Every draw is whole (verified). Run on tanuki in sandbox image cf3ad06b0268.

- **Author's pipeline on my draws** (`leak.py`: fit on draws < 200, test on 801 instances per template): `check.py` PASS, 0 of 134 tests rejected, smallest raw p 0.0046 (pwm-master-plain rf ACCEPT, accuracy 0.528 vs chance 0.508). The best instance pass rate of any learner was 0.0112, at chance.
- **My learners** (`d_leak.py`, fit on draws < 700, test on 301 instances):
  - The learners: joint gradient boosting over every setup field with the verdict as a feature; a whole-instance context model (item counts per verdict, own group size, mean/min/max of every field over the other nine items) as HGB and as RF; per-verdict HGB.
  - The statistics: an AUC test plus `check.py`'s exact item and instance tests.
  - Result: **0 of 152 setup tests rejected**, smallest p 0.0025 (pwm-master-mixed ACCEPT AUC 0.545; about 1/152 is expected for the minimum).
  - The weak hints on the author's draws (pattgen-master-a ctx_rf ACCEPT AUC 0.570, pwm-master-plain ACCEPT AUC 0.562) did not replicate at three times the test size.
  - Instances all right: 0–3 per 301, chance 0.1–2.0.
- **Stimulus set**, a reference: the same model plus the enable fall. Rejected 8 tests, all PATTGEN ACCEPT items: AUC 0.869 (eg-a), 0.864 (master-a), 0.618 (eg-b), 0.603 (master-b). The enable fall copies `intr_done`, so escapes that move done (extra rep etc.) show in a non-pin column. That is DUT behaviour, not a setup leak, but it contradicts the README's wording (correction 4).
- **Real instances** (organiser side, Mac scratch): models fitted on all 1001 draws, applied to the 8 public and 8 hidden F5 instances, graded with the shipped grader.

  | Policy | Passed | Item accuracy | Mean reward |
  |---|---|---|---|
  | setup joint HGB | 0 of 16 | 82/160 | 0.214 |
  | setup whole-instance HGB | 0 of 16 | 81/160 | 0.212 |
  | stimulus HGB | 0 of 16 | 97/160 | 0.255 |

  At 8fc7a57 (AUDIT_05c) the setup-only policy passed 4 of 16 with mean reward 0.474.

## 5. Instances

- **Public, 8 F5 instances, recomputed from the bundle** (item trace + replay setup → oracle + own replay call): 80 of 80 items agree with the stored truth.
  - G (correct answers and variants) 31/31 passed; D (format variants) 9/9 passed; Z (shortcuts: all-conformant, all-violating, checker echo, inversions, one-wrong, random, setup tells…) 0/100 passed.
  - The bundle fields equal the recipe features on 80/80 items.
  - Answering needs the pins: setup-only policies get chance-level item accuracy and pass 0 of 8.
- **Hidden** (validation records only): 8/8 F5 instances validated, 24/24 reference submissions passed, 63/63 adversarial submissions killed on the intended row. The aggregate falls from 64 to 63 (196 → 195 overall) because `f5-pwm-master-hcddec387` has 10 REJECT items: `trust_the_checker` is then identical to `all_violating`, and `validate_instances.py:73–76` drops the duplicate by content key. Proven intentional (correction 6 is only documentation).
- STATUS limit 12 (earlgrey PWM REJECT items always violating) agrees with the data: in my draws, pwm-eg REJECT has one class only.

## 6. Corrections (file:line, defect, smallest fix)

1. **`bench/validation/f5_leak/run_tanuki.sh:5–6, 22–26`**
   - Defect: phase 1 "draws each generator's draw 0 with builds allowed, so every simulator a generator needs is compiled once". That's false. Draw 0 builds only the variants it happens to evaluate. Reproduced: both chunks of pattgen-master-b in my run died at draws 0/500 on `build/pattgen_rtl_e06_pda_idle_inv_m/trace_tb is absent`. This is the same failure the author hit on the mutants.
   - Fix: phase 1 builds every variant of every F5 kinds list (`PG.tools()[3].build(e06_<variant>_<v>)` / `PW.tools()[3].build(variant)`). That is what `~/agent-work/sbb-audit5/d/tanuki_fix5.sh` does; after it, the restarted chunks completed.
2. **`run_tanuki.sh:3, 9`** (`DRAWS=${1:-301}`) and the c4 receipt
   - Defect: 301 draws gives a 101-instance test, which misses item lifts up to about 0.10 and pass-rate leaks of 3–5% (section 3).
   - Fix: default 1001. `leak.py` then tests 801 instances with no code change. Measured on this generator: 0/134 rejected. Regenerate the three reports.
3. **`bench/validation/f5_leak/check.py:43–72, 79`**
   - Defect: every learner test conditions on k, and the only generator test is marginal balance. A generator whose instance-level features predict k (a composition leak) would pass.
   - Fix: add per template and verdict a test of k | n ~ Bin(n, ½) and of independence between the ACCEPT and REJECT compositions (the G-test and Spearman in `d_leak.py generator_tests`; both accept this generator). Optionally add the unconditional per-template AUC test.
4. **`f5_leak/README.md:4, 7`; `feats.py:1–2, 25`**
   - Defect: "cannot be answered without reading the trace's pin columns" and "stimulus columns" are listed as setup-only. But the PATTGEN enable fall is a delayed copy of `intr_done` (stimulus learner AUC 0.87 on PATTGEN ACCEPT items), and only `leak.py:27`'s SKIP keeps it out of the setup set.
   - Fix: in `feats.py`, move `en_fall`/`tail` (PATTGEN) into the outputs dict `o`, and say "without reading the DUT's outputs (pin columns, and the enable fall the scenario places after `intr_done`)".
5. **`bench/validation/audit05_corrections.py:9, 51, 58`**
   - Defect: the docstrings say "beats the prior-only policy"; the code tests against the exact chance law. The provenance binds only `templates.py`: not `feats.py`/`gen.py`/`leak.py`/`check.py`, not the mutant `templates_*.py`, not draw counts, and it records the image by a mutable tag (the commit cites ID cf3ad06b0268).
   - Fix: say "beats chance (exact law)". Record and check the sha256 of those five files plus the image ID, and `n_draws`/`test_draws` per template.
6. **`bench/VALIDATION.md:576–577`, `bench/STATUS.md:130–131`**
   - Defect: 196 → 195 hidden adversarial submissions is not explained.
   - Fix: one sentence saying that an all-REJECT hidden instance (P ≈ 0.4–0.9% per pwm-master/pattgen-master-b draw) makes two adversarial answers identical, and the duplicate is dropped.
7. **`bench/validation/f5_leak/selftest.py:6–7, 53–55`**
   - Defect: a size check of 200 reports with a bound of 6 cannot detect a size of 0.02–0.03. Power is shown only at 0.62.
   - Fix: 1000 null reports with a bound of P(Bin(1000, 0.01) > b) < 0.005, plus power cases at the design's detectable effect (0.55 item accuracy and +2% pass rate at 801 test instances).

## 7. Pre-existing anomalies

- **O7** (`f3-pattgen-eg-prediv` period-doubled, 23/32 against 24 needed; `judge()` latches `late` when inact_pcl ≠ polarity). Still outstanding, decision pending. Unchanged by ee2edb4.
- **The enable fall is a copy of `intr_done`.** Present since the PATTGEN scenario was written. Root cause: the scenario schedules the disable relative to done. Verdict: proven intentional as scenario design; the documentation is corrected by item 4.
- **Single-verdict instances can now occur** (hidden hcddec387). Verdict: proven intentional; the validator dedup is correct; documented by item 6.

## Counts

- Findings: 7 corrections, 0 blocking. 3 pre-existing items with verdicts (1 open: O7).
- Author receipts:
  - `check.py` re-run: repo 0/134, m2e90318 44 leaks, m8fc7a57 37 leaks.
  - `selftest.py` 2/200, 98/100, 100/100.
  - Draw files complete: 3 × 2,408 draws, 0 partial.
  - c4: 8/8 as committed. Fails on a wrong hash (1 case), on a leaking report filed as the repository's (2), and on clean reports filed as mutants (2).
- Fresh draws: 8,008 (80,080 items).
  - Author pipeline at 801 test instances: 0/134 rejected.
  - My learners at 301: 0/152 setup tests, 0/42 generator tests; stimulus reference 8 rejected (expected).
- Real instances: setup-only 0/16 passed (public 0/8, hidden 0/8), item accuracy 82/160, mean reward 0.214.
- Public corpus: 80/80 items recomputed from bundles; G 31/31, D 9/9, Z 0/100 passed.
- Hidden records: F5 8/8 validated, 24/24 references passed, 63/63 adversarial killed on target.

## Verified / not verified

- **Verified (commands run, outputs in scratch):** everything in the counts above. Logs and reports are in `~/agent-work/sbb-audit5/d/`: `d_leak_report_mine.json`, `d_leak_report_authdraws.json`, `authleak_report_d.json`, `power.log`, `corpus_f5d.log`, `d_real.log`, `answers_*/grades.json`. Draws are on tanuki in `~/agent-work/sbb-audit5d/out/`.
- **Not verified:**
  - I did not rerun `leak.py` on the author's own draws (I checked class counts and completeness instead).
  - The hidden instances' validation was not re-run, by instruction.
  - The k|n G-test uses the chi-square approximation with sparse cells, so its p-values are approximate.
