# ScoreboardBench: second re-audit, scoped to what AUDIT_05b left open (AUDIT_05c)

## Re-audit of 8fc7a57

Branch `elcruzo/sbb-v0.1`, HEAD `0e53ca8` (= `8fc7a57`, the F5 regeneration, plus the AUDIT_05b commit). Scope: the F5 setup
leak (PATTGEN and PWM, both splits, fresh draws), the new `audit05_corrections.py` `c4`, the F5 corpus on the regenerated
instances, `DESIGN.md` E7 and O7 (restated). Scripts, logs and draws are in `~/agent-work/sbb-audit5/` (prefix `c_`). No paid model
call. This file is the only file added; nothing was committed. Hidden instances appear below only as ids, counts and pass/fail.

### 1. Verdict

**NOT FIT.**

F5 is still answerable without reading the trace. A policy that sees only what an agent sees outside the pin columns (header,
trace length, stimulus columns, replay setup, stored verdict, position), trained on fresh draws of the public templates, **passes 4
of the 16 F5 instances with reward 1.0 (2 of 8 public, 2 of 8 hidden), mean reward 0.474**. On 101 held-out fresh draws per template it
passes 18.9% of instances against 2.6% for a composition-aware guess. One template is answered almost outright: on
`f5-pwm-master-mixed` the header alone identifies the conformant ACCEPT item every time (1515 of 1515 items), and the policy passes
71% of fresh instances. The shipped `c4` passes 8 of 8 on this code: it cannot see this leak (Section 3).

The correction of 8fc7a57 removed the specific tells of AUDIT_05b (the AUDIT_05b tell policy now scores mean 0.150, maximum 0.214,
and fails everywhere), the F5 corpus is clean (Section 4), and `DESIGN.md` is fixed (Section 5). O7 is unchanged:
**outstanding, decision pending** (Section 6). Everything outside F5 keeps the AUDIT_05b result (fit); this re-audit did not
re-run it.

I missed the PWM master `mixed` ACCEPT tell in AUDIT_05 and AUDIT_05b (AUDIT_05b looked at PWM master REJECT items only). It
predates 8fc7a57: the commit did not touch that kind's region.

### 2. Setup-only policies (question 1)

#### 2.1 What the policy sees

Features are computed the way `bundle.py` `_f5_items` renders an item, from the recipe: every header key (PATTGEN: `prediv`,
`len`, `reps`, `data` and its popcount, `polarity`, `inact_pcl`, `inact_pda`; PWM: all eleven keys), the trace length, the stimulus
columns (PATTGEN `enable` rise; PWM `cntr_en` and `en` rises and the gap in cycles and in pulse periods), the replay setup
(PATTGEN `agent_cfg_lag`; PWM `cfg_at`, `pwm_en_at`, their gap and leads), the stored verdict, the item position, and derived
values (`duration`, `n - en_at - duration`). On the 8 public instances these features equal the bundle's files field for field
(80 of 80 items; `c_real.py`). Pin columns are excluded: PATTGEN `pcl`, `pda` and `intr_done`, PWM `pwm`. The PATTGEN `enable`
fall line is excluded from the main set: the scenario places it after the DUT's `intr_done` (done + clear lag + disable lag), so
it carries the DUT's done line, and reading it is reading the design (it is reported separately as "stimulus" in 2.4).

The policy also uses the public template source: in `f5()` the kinds cycle over the ten positions before the shuffle, so the
number of conformant items among an instance's ACCEPT and REJECT items is fixed per template (checked: one value across all 301
draws of each template). Per verdict group it scores P(conformant) and calls the k most likely items conformant; the checker
answer follows from design and verdict; a violating item gets the requirement most often present in training items of its
template and verdict.

#### 2.2 Fresh draws

301 draws per template (8 templates, 24,080 items), seeds `audit05c|<template>|<draw>` (neither the hidden seed nor the `c4`
seeds `leaktest|...`), generated on tanuki inside the benchmark's sandbox image (`localhost/scoreboardbench-sandbox:20261123-amd64`,
Verilator 5.055). The host Verilator (5.020) cannot build the replay. Equivalence with the Mac: 170 items from draws generated
on both machines are byte-identical (170 of 170). Draws 0..199 train, 200..300 test. Learners: gradient boosting, random forest,
15-nearest-neighbours, and the best lookup table on up to three fields (inner two-fold choice). The best learner per template was
picked on the test draws, then refitted on all 301 draws for the real instances, so the simulated rate is slightly optimistic. The
16 real instances were not used in any choice.

#### 2.3 Results (setup features only)

Composition-aware chance: choosing k of n items at random gives instance success 1 / C(n, k) per group, and expected item
accuracy 1 − 2k(n − k)/n².

| Template | Conformant among ACCEPT / REJECT | Chance pass | Policy pass (101 fresh draws) | Item accuracy ACCEPT (chance) | Item accuracy REJECT (chance) | Best table fields |
|---|---|---|---|---|---|---|
| `pattgen-master-a` | 1 of 5 / 2 of 5 | 0.020 | 0.109 | 0.695 (0.68) | 0.774 (0.52) | REJECT: `disable`, `inact_pcl`, `polarity` |
| `pattgen-master-b` | 1 of 5 / 2 of 5 | 0.020 | 0.069 | 0.687 (0.68) | 0.659 (0.52) | REJECT: `data`, `reps` |
| `pattgen-eg-a` | 1 of 5 / 2 of 5 | 0.020 | 0.109 | 0.687 (0.68) | 0.818 (0.52) | REJECT: `data`, `inact_pcl`, `polarity` |
| `pattgen-eg-b` | 1 of 5 / 2 of 5 | 0.020 | 0.139 | 0.703 (0.68) | 0.766 (0.52) | REJECT: `disable`, `inact_pcl`, `polarity` |
| `pwm-master-plain` | 1 of 5 / 1 of 5 | 0.040 | 0.139 | 0.671 (0.68) | 0.857 (0.68) | REJECT: `gap_per`, `invert`, scoreboard gap |
| `pwm-master-mixed` | 1 of 5 / 1 of 5 | 0.040 | **0.713** | **1.000** (0.68) | 0.885 (0.68) | ACCEPT: `blink_en`, `blink_y`; REJECT: `invert`, length, scoreboard gap |
| `pwm-eg-plain` | 2 of 8 / 0 of 2 | 0.036 | 0.099 | 0.671 (0.625) | 1.000 (structural) | ACCEPT: `invert`, lead, length |
| `pwm-eg-mixed` | 4 of 8 / 0 of 2 | 0.014 | 0.139 | 0.725 (0.50) | 1.000 (structural) | ACCEPT: gap in periods, `blink_en`, `htbt_en` |
| **Mean** | | **0.026** | **0.189** | | | |

On the 16 instances, graded by `grade.grade` (`c_grade.py`):

| Split | Passed (reward 1.0) | Mean reward |
|---|---|---|
| public | 2 of 8 (`f5-pwm-master-mixed`, `f5-pwm-master-plain`) | 0.485 |
| hidden | 2 of 8 (one PATTGEN eg, one PWM master) | 0.463 |
| both | **4 of 16** | **0.474** |

For comparison, the Z battery of the F5 corpus (Section 4) scores at most 0.387 and passes nothing.

#### 2.4 What identifies the class

These rules were checked on all draws plus the 16 instances:

1. **PWM master `mixed`, ACCEPT, deterministic.** `blink_en` = 1 with `blink_x` and `blink_y` ≥ 5 ⇔ conformant: 303 of 303
   conformant items, and 0 of 1212 violating items. Cause, `templates.py:654-656` (the `mixed` kinds): the conformant ACCEPT kind is
   `("master", dict(mode="blink", resn=(0, 2), x=(5, 9), y=(5, 9)), …)`, and the violating ACCEPT kinds are
   `m_duty_half` blink `x=(0, 3), y=(0, 3)` and `m_fullcycle` plain. The regions do not overlap.
2. **PATTGEN, REJECT, one-way.** A REJECT item whose setup is not a false-alarm setup is violating in every case:
   `inact_pcl` = 1, `inact_pda` = 0, no disable, and `polarity` 0, or on master `polarity` 1 with lag ≥ 2.
   - `master-a`: 460 of 460 such items are violating.
   - `master-b`: 215 of 215.
   - `eg-a`: 556 of 556.
   - `eg-b`: 532 of 532.

   Among the false-alarm setups, the classes are mixed (606 false alarms against 353 to 694 violating). The pairing of 8fc7a57
   gives each false alarm one violating twin, but the free kinds put most violating items elsewhere. So the setup still splits the
   REJECT group: P(false-alarm setup | violating) is 0.4 to 0.76, against 1.0 for a false alarm.
3. **PWM master, REJECT, one-way.** Every false alarm has `dc_resn` ≤ 1, `clk_div` 0, plain mode and an enable gap of 6 to 9
   periods. Every REJECT item outside that set is violating: 812 of 812 (`plain`) and 858 of 858 (`mixed`).
4. **PWM earlgrey, REJECT, structural.** The earlgrey templates have no false-alarm kind, so every REJECT item is violating, and
   the public template says so (606 of 606 per template). The requirement row still needs the trace.

With the stimulus feature set (adding the PATTGEN `enable` fall line, which encodes the DUT's done line), the same policy passes 6
of 16 (4 of 8 public, 2 of 8 hidden), mean reward 0.568. PATTGEN ACCEPT accuracy rises to 0.72–0.85, because the late done of
`extra_rep` and the early done of `done_early` show in the enable fall. I count that as reading the design, not as a leak.

### 3. Is the new `c4` a sound oracle? (question 2)

No. Run on HEAD (scratch copy `a5c_new.py`): 8 of 8 cases hold, with best accuracy 0.62 to 0.85 against baselines 0.60 to 0.80.
That is the same code on which the setup-only policy passes 4 of 16 instances. It can pass a leak because:

- **It looks at REJECT items only.** The deterministic tell of 2.4 rule 1 is among ACCEPT items, and `c4` never sees it.
- **Its fields are a hand-picked subset.** PATTGEN: `inact_*`, `polarity`, clear, disable, lag. PWM: mode, `dc_resn`,
  `clk_div`, the gap in 5-cycle buckets, leads. It omits `blink_x`/`blink_y`, `invert`, `data`, `reps`, `prediv`, `len`, the
  trace length, the gap in pulse periods and the position. It does not read what the bundle shows.
- **The threshold is absolute accuracy below 0.9, not lift over chance.** 0.85 against a 0.80 majority passes. So does a
  one-way rule that makes every non-false-alarm setup certain: rules 2 and 3 of 2.4 are exactly that, and `c4` reports 0.73 to
  0.85 for them.
- **It measures items, not what is graded.** F5 passes only when all ten items are right. The composition each template fixes
  turns a partial per-item signal into whole-instance passes (2.3).
- **The sample is small.** 24 draws, 60 REJECT rows fitted.

A sound oracle, for the same file:

1. Render items through `bundle._f5_items`. Take every header key, the stimulus-column edges that do not follow a DUT output,
   the replay setup, the verdict and the position, for both verdict groups.
2. Fit a flexible learner (gradient boosting, plus lookup tables of up to three fields) on ≥ 200 fresh draws per template. Then
   apply the composition-aware assignment.
3. Assert the instance pass rate of that policy on held-out draws is within a small margin of composition-aware chance (for
   example ≤ chance + 0.03), and that item accuracy per verdict group is within 0.05 of its chance value, with a binomial bound.
4. Keep two mutants that must fail: the 2e90318 PATTGEN kinds (fixed false-alarm setup), and the current `mixed` regions. The
   second fails rule 1.

`c_leak.py` is that procedure, minus the assertions. It takes about 10 minutes on this Mac for 8 × 301 draws once they exist; the
draws take about 6 minutes on tanuki.

### 4. F5 corpus on the regenerated instances (question 3)

`corpus_f5b.py` at HEAD, all 16 instances:

| Class | Passed / total |
|---|---|
| G (answers recomputed from the bundle; case and id variants) | 64 / 64 |
| Z (13 policies including the AUDIT_05b setup tell, the lag tell, random, inversions, single-item errors) | 0 / 200 |
| D (UTF-8 BOM) | 16 / 16 |

- Answers recomputed from the bundle alone (oracle on the trace plus an own replay with the item's setup) agree with the
  hidden truth on 16 of 16 instances (160 of 160 items).
- Highest Z reward: 0.387 ("one checker answer wrong").
- The AUDIT_05b setup-tell policy scores mean 0.150 (before 8fc7a57: 0.238 to 0.257).

The corpus is clean. The leak of Section 2 is a policy the corpus did not contain; it is now kept as `c_leak.py` plus
`c_grade.py`.

### 5. `DESIGN.md` (question 4)

`bench/DESIGN.md:128-131` now reads: "Class E7 … (a level after the pattern; confirmed with qualification) satisfies
`compared_after_violation` on PATTGEN when the level lies before the done read, so that the item is published at or after it; a
level after the only publication (after the done read, or after the disable) does not." This matches the grader and line 140.
The only other non-audit use of "a level after the disable" is `bench/validation/refs.py:278`, which labels an invalid
reference (a level on the last six lines, which is refused). That use is correct. **Confirmed.**

### 6. O7 (restated, unchanged)

`f3-pattgen-eg-prediv` refuses the period-doubled fault: 23 of 32 escapes against 24 needed, reward 0.3875. The root cause was
verified in AUDIT_05b Section 4. With LAT_OPEN = 1 and DEPTH = 11, `judge()` latches `late` when the last latency hypothesis
dies while the pins are still in the waiting set. When `inact_pcl` ≠ `polarity`, both `pcl` levels count as waiting. All 9
unreported configurations latch, and none of the 23 reported ones does. **Outstanding, decision pending** (owner: the PATTGEN
oracle): change the waiting set, or accept it as a stated limit of `f3-pattgen-eg-prediv`.

### 7. Required corrections and outstanding items

| # | Item | Required |
|---|---|---|
| 1 | F5 generator, both IPs (2.4 rules 1 to 3) | Within each verdict group, draw every visible setup field from one distribution shared by both truth classes. A false-alarm kind needs a fixed setup (PATTGEN `inact_pcl` 1, no disable, its polarity and lag; PWM `dc_resn` ≤ 1, `clk_div` 0, late enable), so every violating REJECT kind of that template has to be drawn from the same setup distribution, not just one paired twin. The same goes for ACCEPT: the conformant and violating ACCEPT kinds of PWM master `mixed` need the same blink region. Then regenerate F5 in both splits |
| 2 | `audit05_corrections.py` `c4` | Replace it with the oracle of Section 3: both verdict groups, rendered fields, flexible learner, instance-level bound, two mutants |
| 3 | PWM earlgrey REJECT items (2.4 rule 4) | Concern, not blocking alone. Their design answer follows from the public template. Either add an earlgrey REJECT-conformant kind, if the earlgrey checker has one, or say in the brief that REJECT items there are graded for the requirement |
| 4 | O7 | Decision pending |

### 8. Not checked

1. Families other than F5 were not re-run. Their status is AUDIT_05b's.
2. The hidden instances were not regenerated from the seed. I checked that all 8 hidden F5 instances carry the new kinds (paired
   `ctl_bit_order` / `ctl_short` / `m_stuck0` counts).
3. No language model was tried on the leak. The policies of Section 2 are trained classifiers, which are a lower bound on what a
   reader of the template source could do.

### 9. Commands (from `~/agent-work/sbb-audit5/`)

| Purpose | Command | Output |
|---|---|---|
| Fresh draws (tanuki, sandbox image) | `tanuki_gen.sh` → `c_gen.py <template> <template> <end> <start>` | `c_out/c_draws_*.jsonl` (24,080 items) |
| Mac/tanuki equivalence | `SB_SCR=c_eq python3 c_gen.py 0 7 1 0`, compared line by line | 170 of 170 identical |
| Real-instance features, bundle check | `python3 c_real.py` | `c_real.jsonl`; 0 mismatches |
| Policies | `FEATSET=setup python3 c_leak.py c_out`; `FEATSET=stim ...` | `c_leak_report_{setup,stim}.json`, `c_answers_*` |
| Grading the policies | `python3 c_grade.py c_answers_setup`; `... c_answers_stim` | `grades.json` |
| Shipped `c4` | `python3 a5c_new.py` (copy, output to `corr_out/`) | `c_c4.log` |
| F5 corpus | `python3 corpus_f5b.py` | `results_b_f5.jsonl`, `c_f5corpus.log` |
