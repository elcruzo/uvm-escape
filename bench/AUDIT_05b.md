# ScoreboardBench: re-audit after the fifth audit (AUDIT_05b)

## Re-audit of c27af38

Branch `elcruzo/sbb-v0.1`, HEAD `babe8ef` (= `c27af38`, the corrections, plus the AUDIT_05 commit). Scripts, logs and
result files are in `~/agent-work/sbb-audit5/` (the AUDIT_05 run is archived in `a5_first/`). No paid model call was made.
One Docker container at a time. This file is the only file added; nothing was committed.

### 1. Verdict

**NOT FIT.**

Corrections 1, 2, 3 and 5 of AUDIT_05 are applied and hold under re-execution. Correction 4 removed the lag fingerprint
that AUDIT_05 named, but the F5 generator still lets the item setup identify the truth class. The leak is stronger than the
one AUDIT_05 named: on F5 PATTGEN (both versions, both splits), `inact_pcl` = 1 and "no disable in the trace" mark every
false-alarm item and no other item. On F5 PWM master, the enable write lead marks the false alarm. I missed both in
AUDIT_05; they were present at `2e90318` and were not introduced by `c27af38`. Fixing them means regenerating the F5
instances of both splits, so the F5 family has to be re-checked after the fix. That is why the verdict is not "with listed
corrections". O7 is outstanding, with the decision pending (Section 4).

Apart from F5 and O7, everything I checked is fit: the F1 rule, the hidden bundles, pulling the submission, the grader
environment, F2, F3 (except O7), F6, F7 and the gate battery.

### 2. Re-run counts (all graded through `grade.grade` or the `grade.py` subprocess; Z must fail, G must pass, D is disputed)

| Family | Z passed / Z | G passed / G | D passed / D |
|---|---|---|---|
| F1 PATTGEN (public and hidden, new labels of Section 3.1) | 0 / 1014 | 338 / 338 | 32 / 148 |
| F2 PATTGEN (`any`, `long`, `polarity1`) | 0 / 290 | 55 / 55 | 0 / 12 |
| F2 PWM (`plain`, `plain-gap`, `blink`) | 0 / 68 | 20 / 20 | 0 / 2 |
| F2 PWM `heartbeat` | 0 / 14 | 7 / 7 | 0 / 0 |
| F3 PATTGEN (Docker) | 0 / 28 | 19 / 20 | 4 / 8 |
| F5 (16 instances, public and hidden) | 0 / 200 | 64 / 64 | 16 / 16 |
| F6 | 0 / 40 | 36 / 36 | 0 / 4 |
| F7 | 0 / 58 | 19 / 19 | 0 / 3 |
| Gate and malformed-input battery | 0 / 71 | | |
| **Total** | **0 / 1783** | **558 / 559** | 52 / 193 |

The labels were corrected by evidence before counting. These are the AUDIT_05 5.7 corrections plus one new one:

| Records | Raw label | Evidence | Counted as |
|---|---|---|---|
| F1 `f1-pattgen-master-ha8a09a74`, own configuration P0b, E7 with `intr_done` 8 lines late (2) | G | Row `scenario_valid` fails: "enable may fall only 2 to 40 lines after intr_done was cleared". My construction broke a scenario rule, so the refusal is correct | Z |
| F6 right check, `pcl` inverted (4) | Z | AUDIT_05 5.7 | G |
| F2 `polarity1` lag 10 (2 of 3) | G | AUDIT_05 5.7 (`replay_reject`) | Z |
| F2 PWM `invert` 1, `dc_a` 0x4000 at P = 2 (8) | G | AUDIT_05 5.7 (`replay_reject`) | Z |
| F2 PWM mixed string/float lead (2) | G | Format | D |

Outcome stability against the AUDIT_05 run: F2, F3, F5, F6, F7 and heartbeat outcomes are identical record for record.
For F3, 56 of 56 records match in passed and reward. Some apparent differences in F2 came only from label text that I had
edited in the old log; the pass/fail multiset per construction is the same. F1 changed exactly where the rule changed
(Section 3.1).

The single G failure is O7: `f3-pattgen-eg-prediv`, period doubled, 23 of 32 escapes against 24 needed, reward 0.3875,
9 "not a specification violation under the default reading". It reproduces to the count.

### 3. Per-correction verdicts

#### 3.1 Correction 1: `compared_after_violation` counts items published at or after the first violating line (option b). APPLIED, coherent

- Code: `ip_pattgen.compared_after` = `min(#items with cycle >= first, n_compared)`. In 600 replays `n_items == n_compared`
  every time, so the cap never changes a count.
- Windows: `window(first, ...)` decides `pre_enable`, `active`, `post_done` and `any` independently of this count. The rule
  is the same in every window:
  - In `pre_enable` and `active`, a violation after the done read has no later item, so it is refused for the window
    reason as well.
  - In `post_done`, a violation between the done interrupt and the done read has the item published at the done read. It
    counts, as the brief says.
  - `any` admits both.
- No window behaves differently from what its row text states.
- Brief: all 12 F1 PATTGEN briefs (8 public, 4 hidden) carry the new sentence, and none carries the deleted "bits depend on
  `pda`" sentence. The text states what the grader computes.
- Re-label of my 138: all 138 former Z passes (E7 level plus `intr_done` 2, 4, 8 lines late, on `post-done` and `any`) are
  now G under the stated rule, and pass 138 of 138.
- The AUDIT_04 5.2 construction (E7 `pda` = 1 on done+1..done+2) is also G now on `post-done` and `any`, and passes 20 of
  20 (8 + 8 public, 4 hidden). With the 2 scenario-invalid records moved to Z, the family is G 158 of 158.
- The same constructions on `pre-enable` and `active` are Z and are refused: 0 of 64 public plus 0 of 32 hidden on
  `pre-enable`, 0 of 64 on `active`.
- Counterexamples: E3 on `post-done`/`any` stays G and passes. A level after the last publication stays refused
  (E7 from 4 lines after the disable: Z 0 of 40).
- Engineering view: I agree with option (b). The row measures whether the checker was still live after the fault. A
  sampling rule would refuse E3 and part of E5, which are escapes by that measure.
- Per instance:

  | Instance | Z passed / Z | G passed / G |
  |---|---|---|
  | `master`/`eg-pre-enable` | 0 / 122 | 12 / 12 |
  | `post-done` (public) | 0 / 102 | 36 / 36 |
  | `any` (public) | 0 / 63 | 75 / 75 |
  | `active` (public) | 0 / 107 | 23 / 23 |
  | `eg-h3b144785` | 0 / 51 | 18 / 18 |
  | `eg-h9e9c8a24` | 0 / 61 | 6 / 6 |
  | `master-ha5f47999` | 0 / 61 | 6 / 6 |
  | `master-ha8a09a74` | 0 / 53 | 16 / 16 |

- Correction tests: `audit04_corrections.py --only c4,c6,c7,c9` holds 219 of 219 on the corrected code. With `--mutant`
  (the strict `>` rule and the other old alternatives) it holds 160 of 219. All eight `c4` "AUDIT_04 5.2" literals
  (`post-done`, both versions, configurations A to D) fail under the mutant, so the test can fail. No `sbtest` container
  was left behind.
- One documentation defect remains: `bench/DESIGN.md:128` still describes the accepted class as "Class E7 ... (a level
  after the disable)". A level after the disable is never accepted: the scenario rule puts the done read before the clear
  and the disable, and "E7 from 4 lines after the disable" was refused on every instance. Line 139 of the same file has it
  right ("a level after the pattern followed by a later done read"). Line 128 should say the same.

#### 3.2 Correction 2: the hidden instance's own brief is exempt from the withheld set (`bundle.py`, `own_brief`). APPLIED

- `audit05_corrections.py` `c2`: 24 of 24.
- My own build of all 18 hidden bundles: 18 of 18 built.
  - 0 leaf-name hits against the withheld set.
  - 0 `hidden` keys in the copied JSON.
  - 0 other files from the hidden directory.
  - `TASK.md` equals the instance brief in 18 of 18.

#### 3.3 Correction 3: `Sandbox.pull` reads the submission inside the container and refuses a symlinked `submission`. APPLIED

The AUDIT_05 demonstration was re-run (`symlink_pull_b.py`, container path):

| Attack | Old code (AUDIT_05) | Now |
|---|---|---|
| `submission` replaced by a symlink to a host directory holding a correct answer | reward 1.0 | nothing pulled, "no submission directory" |
| A symlinked manifest inside a real directory | (not tested) | only the regular file pulled, reward 0 |
| `submission` replaced by a symlink to `/etc` | (not tested) | nothing pulled |

`trial_tests.py --host local`: 8 of 8, including `symlinked_submission` and `grader_environment`. The `--plant` isolation
mutant fails (3 of 4), so the isolation test can fail.

#### 3.4 Correction 4: F5 PATTGEN lag (`FREE_LAG`, `_draw_lag`). APPLIED AS WRITTEN; THE LEAK IS NOT CLOSED

The lag is now drawn for free kinds on master from `PG.AGENT_LAGS` ([0, 2..10]), so a non-zero lag no longer marks the
late-update false alarm alone. The rest of the item setup still identifies the truth class. I scanned the visible fields
of all 80 F5 PATTGEN items (40 public, 40 hidden; bundles built at HEAD, hidden copies deleted afterwards):

| Visible field | Truth | Items |
|---|---|---|
| `inact_pcl` = 1 | conformant design, checker wrong | 18 of 18 |
| no disable in the trace | conformant design, checker wrong | 18 of 18 (the same 18 items) |
| verdict REJECT with neither of the above | violating design, checker correct | 16 of 16 |
| master, REJECT, lag 0 | conformant design, checker wrong | 8 of 8 |

- The pattern holds in both versions, in every template and in both splits: 9 public and 9 hidden false-alarm items.
- The cause is in the generator, not in the draw. In `templates.py:657-666`, every violating kind and the conformant
  ACCEPT kind are `(…, (0, 0), True, …)`: inactive levels 0, with a clear and disable. Only the two false-alarm kinds are
  `(None, (1, 0), False, …)`.
- The non-late false-alarm kind keeps a fixed lag 0, while free kinds draw 0 with p = 1/10. That is the residual lag tell.
- A policy that reads only the setup and the stored verdict, with no trace analysis, answers every REJECT item exactly
  (34 of 80 items). Graded as a Z, it scores 0.238 to 0.257 and fails on 8 of 8 instances, so grading is not broken. What
  is broken is the measurement: the design dimension of every REJECT item can be read off the setup.
- The same class exists in F5 PWM master. The false-alarm kind is drawn with an enable write lead of (6, 9), and the others
  with (0, 2) or (1, 3) (`templates.py:642, :646`). On the REJECT items, the visible `pwm_en_at - cfg_at` is 20 or more for
  every false alarm and 15 or less for every violating item. In the recipes of all 40 items, 19 or more separates from 17
  or less.
- `audit05_corrections.py` `c4` checks only that a non-zero lag appears on some item that is not a false alarm. That test
  passes with these tells in place.

Required: draw the setup fields that do not decide the truth (inactive levels, clear/disable schedule, lag, write lead)
independently of the kind given the verdict. Concretely, add violating kinds with `inact_pcl` = 1 and no disable, and
conformant and violating kinds with the long PWM lead, then recompute each verdict at the drawn setup. Replace `c4` with
a generator-level test that draws many items per template and asserts that no single visible setup field separates the
truth classes given the verdict. Regenerate the F5 instances of both splits. Pre-existing anomaly verdict: a bug, not
fixed; it is the blocker of this re-audit.

#### 3.5 Correction 5: the grader runs under an allow-listed environment (`trial.py` `grader_env`). APPLIED

- `GRADER_ENV` = PATH, HOME, LANG, LC_ALL, TMPDIR, USER, LOGNAME, SHELL, DOCKER_HOST, plus `SB_*`.
- `trial_tests.py` `grader_environment` passes.
- The F3 Docker path was also checked: the period-doubled edit on `f3-pattgen-eg-prediv` was graded through a `grade.py`
  subprocess under `trial.grader_env()`.
  - The child saw only HOME, LANG, LOGNAME, PATH, SHELL, TMPDIR and USER.
  - It used a fresh work directory, so the sandbox compile ran.
  - Exit 0, with the same reward as in-process (0.3875) and every row identical.
- The filtered environment therefore does not break Docker grading.

### 4. O7: verification of the root cause

I modelled the fault as the RTL at `prediv' = 2p + 1` relabelled to `p`, which is what the doubled-period edit produces.
I ran the spec model `judge()` (`ip_pattgen`) on the 32 hidden configurations of `f3-pattgen-eg-prediv`, with a trace hook
on the line that sets `late_n = True`.

- Report counts: 23 reported, 9 unreported, matching the grader (23 of 32). The unmodified RTL is clean on all 32 and
  latches `late` on none.
- **All 9 unreported configurations latch `late`, and none of the 23 reported ones does.**
- Counterfactuals:
  - With LAT_OPEN = 0, all 9 are reported.
  - With PREDIV_W = 4 (DEPTH 19), 6 of the 9 are reported.
- Exact separation:
  - All 9 have `inact_pcl` ≠ `polarity`, so the waiting set for `pcl` is {0, 1} and any `pcl` value counts as waiting.
  - In all 9, `pda` stays at its inactive level 0 through E + DEPTH.
  - When the last latency hypothesis is eliminated, the waiting flag `w` is still true, so with LAT_OPEN = 1 the model
    concludes "the pattern has not started yet" and latches `late`. After that, no violation is reported.
  - Every one of the 23 reported configurations leaves the waiting set before E + 11.
- Worked case (configuration 26 of the draw, `prediv` 2, enable E = 18):
  1. `pcl` toggles from E + 1, but both levels are in the waiting set.
  2. `pda` is 0, which is waiting.
  3. At t = 29 = E + 11 the last alive hypothesis dies (alive 1 → 0), with `w` true and `w_win` true.
  4. `late_n = True` latches there, and the doubled period is never reported.
- The latch happened at t − E = 19, 13, 13, 11, 13, 13, 11, 11, 13: three at the window edge and six after it. `w` stays
  true after the window because `idle_ok` holds.
- The SV oracle (`pattgen_spec_oracle.sv` 344-393) has the same structure. I read it but did not run it.

Verdict on the author's root cause: **correct in mechanism.** `judge()` latches `late` under LAT_OPEN = 1 with DEPTH = 11,
and that explains all 9 unreported configurations and nothing else. Two details of the stated explanation are inaccurate:

- The latch need not fall inside the latency window (6 of 9 fall after it).
- What keeps the model "waiting" is that a toggling `pcl` counts as waiting whenever `inact_pcl` ≠ `polarity`. It is not
  the timing of the first `pcl` edge.

This is an inference from the trace, not a tested fix: a waiting set that requires `pcl` to hold one level until the
pattern starts would probably report these 9. Whether that reading is right for the hardware's polarity-switch latency
is the owner's decision.

Classification: **outstanding, decision pending** (owner: the PATTGEN oracle). The root cause is now determined, so the
AUDIT_05 "not determined" note is closed. The false reject of the period-doubled fault on `f3-pattgen-eg-prediv` remains.

### 5. Outstanding

| # | Item | Required |
|---|---|---|
| 1 | F5 setup tells: PATTGEN `inact_pcl`/disable schedule/lag 0, and the PWM master write lead (3.4) | Independent setup draws, a generator-level independence test, regenerate F5 in both splits, re-audit F5 |
| 2 | O7 (Section 4) | A decision: change the oracle's waiting set, or accept it as a stated limit of `f3-pattgen-eg-prediv` |
| 3 | `bench/DESIGN.md:128` | Change "a level after the disable" to "a level after the pattern, before the done read" |

### 6. Not checked

1. The SV oracle was not executed for O7. The equivalence rests on reading lines 344-393.
2. The RTL sandbox and toolchain tests were not re-run: `c27af38` does not touch them. `ce42bd2` (another party) changed
   only the agent-sandbox image files.
3. `trial_tests.py` `deadkeys` and `fallthrough` were not run, because they call providers. Nothing was run on tanuki.
4. `pilot.py` and the `gpt-oss-20b-local` setups were not checked.
5. The hidden instances were not regenerated from the seed.

### 7. Commands (from `~/agent-work/sbb-audit5/`)

| Purpose | Command | Log |
|---|---|---|
| F1 under the new rule | `python3 corpus_f1b.py public`; `... hidden` | `results_b_f1.jsonl` |
| F2, heartbeat, F6, F7, gates | `python3 corpus_misc.py f2pg`/`f2pwm`/`f6`/`f7`; `python3 hb_search2.py`; `python3 corpus_gates.py` | `b_misc_*.log`, `b_hb2.log`, `b_gates.log` |
| F3 (Docker) | `python3 corpus_f3.py` | `b_f3.log`, `results_f3.jsonl` |
| F3 under `grader_env` | `python3 genv_f3.py` | `b_genv_f3.log` |
| F5 corpus and setup scan | `python3 corpus_f5b.py`; `python3 f5_tells.py` | `results_b_f5.jsonl`, `b_f5_tells.log` |
| Corrections suites | `python3 a4c_b.py --only c4,c6,c7,c9 [--mutant]`; `python3 a5c_copy.py` | `b_corr_default.log`, `b_corr_mutant.log`, `b_a5c.log` |
| Pull and trial harness | `python3 symlink_pull_b.py`; `python3 tt_b.py --host local [--plant]` | `b_symlink.log`, `b_tt.log`, `b_tt_plant.log` |
| O7 | `python3 o7.py` | `o7.log`, `o7_rows.json` |
| Tally | `python3 tally_b.py` | |
