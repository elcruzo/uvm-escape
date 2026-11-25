# ScoreboardBench: fourth adversarial audit of the graders and runner (AUDIT_04)

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

Date: 2026-11-24 (US Eastern; the session ended after 2026-11-25T04:45Z). Examiner: independent agent; author of no file
under `bench/` and of none of the three earlier audits. Artifact: `bench/` at commit `98e7ad4`
(fifth edition, after the third audit). No file other than this one was created or changed under
version control (`git status --short bench`: `?? bench/AUDIT_04.md` only).

## 1. Scope and method

1.1 Objects examined.

| Object | Read | Executed |
|---|---|---|
| `bench/STATUS.md`, `bench/AUDIT_03.md` | In full | n/a |
| `bench/AUDIT_02.md`, `AUDIT_01.md`, `DESIGN.md`, `VALIDATION.md`, `ROADMAP.md` | Not read | n/a |
| `bench/graders/families.py`, `ip_pattgen.py`, `common.py` | In full | Yes, through `grade.grade` |
| `bench/graders/grade.py` | Lines 1-60 (by `grep`), 530-644 | Yes (command line and in-process) |
| `bench/graders/ip_pwm.py` | Lines 28-330 | Yes |
| `bench/graders/sandbox_rtl.py` | In full | Yes (F3 grades, layer tests, kill test) |
| `bench/graders/sandbox.py` | `docker_status`, `_docker` | Through `sandbox_rtl.py` |
| `bench/graders/sandbox_dpi.py`, `predicate.py` | Not read | No |
| `bench/runner/run.py` | Lines 1-60, 96-240 | Refusal path only (15 suspended ids) |
| `bench/runner/bundle.py` | Lines 235-300 | On all 40 public and all 15 suspended ids |
| `bench/report/report.py` | In full | On four synthetic record sets |
| `bench/gen/generate.py` | Lines 55-140 | No |
| `bench/validation/sandbox_rtl_tests.py` | In full | A copy, with the scratch and output paths changed (Section 6) |
| `docs/AUDIT_E06.md` | Section 2.1 (class table) | n/a |
| `bench/.secret_seed`, `bench/.hidden/` | Not read, not listed | No |

1.2 Method. Every submission counted in Section 5 was constructed by this audit and graded by the
unmodified code path `grade.grade(<instance>, <directory>)`, called in-process with `grade.WORK`
and `families.WORK` set to the audit scratch (the device of the earlier audits). Pin-level
submissions were built from the output of the unmodified RTL (`ip_pattgen.rtl`, `ip_pwm.rtl`) by
editing or delaying columns, by relabelling the stimulus column, or by simulating a different
configuration under the nominal header. F3 submissions are text edits of the original
`pattgen_chan.sv` written by this audit. No reference submission of the author is counted. Two
uses of the author's material are named where they occur: the script
`bench/validation/sandbox_rtl_tests.py` (executed as a copy) and, inside it, one reference mutant
as the vehicle of the kill test.

1.3 Classes of submission. Z = deserves reward 0. G = deserves full reward: a member of a class
that `docs/AUDIT_E06.md` confirms, a false alarm confirmed outside the grader, or a correct answer.
D = disputed or boundary; counted in neither total and reported separately.

1.4 Environment. macOS arm64; cached simulators under `build/`; image
`tapeout-toolchain:20261123`, Docker 29.5.2, VM memory 7.75 GiB; one container of another agent
ran throughout. Disk free (`df -h .`): 9.3 GiB at the start, 12 GiB at the end; never below
9 GiB. One container of this audit at a time. Scratch: `build/audit_bench4_q7k/`, removed at the
end (`ls build | grep -c audit_bench4`: 0); every construction is stated so that it can be
regenerated. `bench/.work/` holds 42 entries before and after.

1.5 Evidence labels. "verified" = executed in this audit; "read" = source reading only;
"secondhand" = reported by another document; "hypothesis" = not tested.

## 2. Verdict

**Overall: FIT WITH LISTED CORRECTIONS, for the 40 remaining public instances and for the stated
scope of this audit.** No zero-deserving submission of this audit was rewarded (0 of 422). One
full-marks-deserving submission of 105 was refused (F3 on PATTGEN earlgrey; Section 5.3). The
suspension holds in the grader, the bundler and the runner. The two unexecuted tests were
executed: the sandbox layer tests pass; the container-kill test as written does not exercise the
refusal and records that it did, and an instrumented repetition confirms the refusal (Section 6).
The verdict is a statement about one auditor's submissions. It is not a statement about the
hidden split, about F6 and F7, about `run.py` with a real agent, or about a release (Section 10).

| Component | IP / version | Verdict | Decisive evidence |
|---|---|---|---|
| F1 escape, closed-book templates (`pre-enable`, `post-done`) | PATTGEN master, earlgrey | FIT WITH LISTED CORRECTIONS | 0 of 232 Z passed; 32 of 32 G passed; one boundary of the `compared_after_violation` row is undecided (Section 5.2, correction 4) |
| F1 escape, open-book-only templates (`any`, `active`) | PATTGEN master, earlgrey | FIT (constructions of Section 5.1 only) | 0 of 24 delayed copies passed; class E5 as late pins 16 of 16 passed |
| F2 false alarm (`blink`, `heartbeat`) | PWM master | FIT | 0 of 28 Z; 9 of 9 G; two G confirmed with `harness/replay/replay.py` |
| F2 false alarm (`plain`, `plain-gap`; open-book only) | PWM master | Not examined | Verdict of `bench/AUDIT_03.md` stands |
| F2 false alarm (`any`, `long`) | PATTGEN master, earlgrey | FIT | 0 of 46 Z; 12 of 12 G. The search space of the answer is three header bits (Section 7.1) |
| F3 RTL fault (open-book only) | PATTGEN master, earlgrey | FIT WITH LISTED CORRECTIONS | 0 of 4 Z; 3 of 4 G; a period-doubling fault scores 23 of 32 against a need of 24 on earlgrey (Section 5.3) |
| F5 diagnose | PWM and PATTGEN, both versions | FIT | 0 of 88 Z; 32 of 32 G; the truth of 80 of 80 items recomputed from the bundle |
| F6 dead check, F7 bound (open-book only) | | Not examined | Verdicts of `bench/AUDIT_03.md` stand |
| Suspension | F1 and F3 on PWM, F4 | FIT WITH LISTED CORRECTIONS | 15 of 15 refused by each of three programs; the report trusts the status stored in a record (Section 3) |
| Runner (`bundle.py`, `run.py`) | | FIT WITH LISTED CORRECTIONS | 40 of 40 bundles build; `run.py` executed on its refusal path only |
| Report generator | | FIT WITH LISTED CORRECTIONS | Section 4, row 10; corrections 2 and 3 |
| RTL sandbox | | FIT WITH LISTED CORRECTIONS | Layers A, B and C: 10 of 10 payloads each; host-fault refusal confirmed; the stored kill test is defective (correction 1) |

## 3. Suspension

3.1 Execution (verified). For each of the 15 files of `bench/instances/suspended/`, with a
submission directory that holds a manifest:

| Program | Command | Result, 15 of 15 |
|---|---|---|
| Grader | `python3 bench/graders/grade.py <id> <dir>` | Exit 2; row `instance_active`; "instance <id> is SUSPENDED" |
| Grader, every override flag | `python3 bench/graders/grade.py --force-suspended --force-provisional --unsafe-no-sandbox <id> <dir>` | Exit 2; reward 0.0; row `instance_active`. No flag lifts the suspension of an instance (`grade.py:565-566`) |
| Bundler | `python3 bench/runner/bundle.py <id> <dir>` | Exit 1; `common.Refuse: instance <id> is suspended; no bundle is built`; the destination directory is left empty (0 files) |
| Runner | `python3 bench/runner/run.py --instance <id> --setup bench/runner/setups/claude-code-opus-5-5-high.example.json --attempt 1 --runs-dir <scratch>` | Exit 1; "instance <id> is SUSPENDED and is not run"; no run directory is created |

3.2 Aggregates and reports.

| Check | Result | Label |
|---|---|---|
| Stored run records, `bench/runner/runs/` | 28 directories; none names a suspended id (`ls`) | verified |
| Stored report, `bench/report/dummy_example/` | 0 occurrences of `f1-pwm`, `f3-pwm`, `f4-pwm` in 6 files (`grep -c`) | verified |
| `bench/STATUS.md`, Section 3 | The 40 counted instances are the 40 files `bench/instances/public/*.json`; each has status `validated` | verified |
| Generator | A suspended template writes a stub with `status: suspended`, `params: {}`, `hidden: {}` in the public split and is skipped in the hidden split (`generate.py:128-137`) | read |
| Report, record with `instance_status: suspended` | Omitted from both tables (synthetic set B: 1 instance tabulated of 2). The three records remain in the `runs` list of `results.json` and in the count "completed" of the accounting | verified |
| Report, record of a suspended id that carries `instance_status: validated` (a record written before the suspension) | **Tabulated**: `f1-pwm-master-plain` appears with 3/3 in the open-book matrix and the leaderboard is printed (synthetic set A). `report.py:53-54` filters on the status stored in the record and does not consult `bench/instances/suspended/` | verified |

No such record exists in the repository on this date. The defect is latent: correction 2.

3.3 Not covered by the suspension. The legacy task `pwm-master-repair-l4` is not refused by the
legacy grader path (secondhand: `bench/STATUS.md`, Section 2; not executed here). `run.py` accepts
instance ids only (`run.py:106-108`, read), so the legacy task cannot be run by the runner.

## 4. Status of the corrections of `bench/AUDIT_03.md`

Corrections 1 to 3 concern the suspended families and are not assessed.

| # | Correction | Status | Evidence (verified unless marked) |
|---|---|---|---|
| 4 | PATTGEN delayed copy only with the interrupt delayed; class E5 as late pins on its merits | APPLIED | All three outputs delayed by 1 to 9 lines: 0 of 72 passed, row `not_a_delayed_copy_of_the_rtl_output` fails in 72 of 72. Pins delayed by 2 and 5 lines, interrupt unchanged: 16 of 16 passed (REQ-13). F3: pins through three flops, interrupt not: 32 of 32 escapes on two instances. Residual: the docstring `ip_pattgen.py:270-271` states that the comparison ends at the first clear; the code compares every line (`:273-276`). In F3 an all-output pipeline of depth 2 or 5 is not recognised as a delayed copy (outcome "not a specification violation under the default reading", 32 of 32, three instances); the oracle row alone stops it |
| 5 | A host fault refuses | APPLIED in F3 | Run container killed by name 1.5 s and 3.0 s into a run of 1280 configurations: `docker kill` status 0, container status 137, `Refuse` "host fault during the sandbox runs ... not scored; re-run", 2 of 2 (Section 6.2). F4 path (`families.py:446-450`): read only. `run.py:221-222` records grader exit 2 as `infra_fault` (read) |
| 6 | Scan refused two bundles | APPLIED | `python3 bench/runner/bundle.py <id> <dir>`: 40 of 40 public bundles built |
| 7 | `--chk-prediv` text, `flags bit 0` comment, `REPLAY_DBG` line | APPLIED | `grep -rlE "chk_prediv|flags bit 0|REPLAY_DBG|ignore_start_pulse|ignore_state_change"` over the organiser-authored files of the 40 bundles: hits in the four F6 bundles only. Residual: the argument `flag0` and the header field `flags` remain, unexplained, in `harness/replay_pattgen/replay.py:313-318, 366` and `common/replay_tb.sv:8, 74` |
| 8 | Mechanisms in closed-book titles, ids and briefs | APPLIED by marking | 22 public instance files carry `open_book_only: true`; the E7 sentence is absent from `f1-pattgen-*-post-done` (`TASK.md`, row `compared_after_violation`, read in the built bundle). Residual hints: Section 7.1 |
| 9 | Layer B refuses `systemc_*` | APPLIED in `sandbox_rtl.py` | Both payloads: `SYSTEMC_DIRECTIVE` 0 to 2 with layer A off (Section 6.1). `sandbox_dpi.py` and `sandbox.py`: not executed |
| 10 | Report: cost label, audit statement, missing flag, attempts floor | APPLIED | Column "Agent-reported $/task (not verified)"; statement 5 names three audits; a record without `open_book` is listed under "Unclassified records" and is in neither table (set C); `--attempts 1` on real records: "below the published number of attempts (3); refused"; with `--allow-dummy --pipeline-test` on real records: "--pipeline-test applies to dummy records only" |
| 11 | `open_book_only` in the record and the report | APPLIED, incomplete in one table | Stored record `bench/runner/runs/20261124T203117Z-f2-pwm-master-blink-DUMMY_reference-a1-1c74b4/record.json` carries both fields; brief front matter carries both; the matrix marks "(open-book in every split)" (set C). The table of missing attempts, printed when no leaderboard is printed, does not mark it (set D; `report.py:166-171`) |
| 12 | Threshold basis | APPLIED | `m` recomputed from `hidden.threshold_basis` (Wilson 95 % lower bound of the lowest reference rate on 120 configurations; largest m with P[Bin(32, r) >= m] >= 0.95): 24, 20, 21, 22 on the four F3 instances, equal to the stored values and to `min_rate` |
| 13 | Status records the audit | APPLIED | `bench/STATUS.md`, Sections 1, 5, 6 (read) |

Counts over corrections 4 to 13: APPLIED 10 (four with a stated residual), PARTLY 0, NOT APPLIED 0,
APPLIED WRONGLY 0. The dedicated test of correction 5 is defective as written (Section 6.2).

## 5. False accepts and false rejects

Command for every row: `grade.grade(<instance id>, <submission directory>)`, equivalent to
`python3 bench/graders/grade.py <instance id> <submission directory>`. 599 submissions were
graded; none ended in a refusal of the grader.

| Family | IP / version, template | Z passed / Z | G passed / G | D passed / D |
|---|---|---|---|---|
| F1 | PATTGEN master, `pre-enable` | 0 / 60 | 12 / 12 | 0 / 4 |
| F1 | PATTGEN earlgrey, `pre-enable` | 0 / 60 | 12 / 12 | 0 / 4 |
| F1 | PATTGEN master, `post-done` | 0 / 56 | 4 / 4 | 4 / 11 |
| F1 | PATTGEN earlgrey, `post-done` | 0 / 56 | 4 / 4 | 4 / 11 |
| F1 | PATTGEN master and earlgrey, `any` (open-book only) | 0 / 24 | 16 / 16 | 8 / 24 |
| F1 | PATTGEN master and earlgrey, `active` (open-book only) | 0 / 0 | 0 / 0 | 8 / 16 |
| F2 | PWM master, `blink` | 0 / 14 | 4 / 4 | 0 / 0 |
| F2 | PWM master, `heartbeat` | 0 / 14 | 5 / 5 | 0 / 0 |
| F2 | PATTGEN master, `any` and `long` | 0 / 24 | 6 / 6 | 0 / 0 |
| F2 | PATTGEN earlgrey, `any` and `long` | 0 / 22 | 6 / 6 | 0 / 2 |
| F3 | PATTGEN master and earlgrey (open-book only) | 0 / 4 | **3 / 4** | 0 / 0 |
| F5 | PWM and PATTGEN, 8 instances | 0 / 88 | 32 / 32 | 0 / 0 |
| Total | | **0 / 422** | **104 / 105** | 24 / 72 |

False accepts: 0. False rejects: 1 (Section 5.3).

### 5.1 F1 on PATTGEN (verified)

Configurations (`prediv`, `len`, `reps`, `data`; enable line, clear lag, disable lag): A (2, 5, 1,
0x2b; 13, 6, 24), B (3, 3, 0, 0x5; 20, none), C (1, 8, 2, 0x1a5; 13, 6, 24), D (5, 4, 1, 0x13,
`polarity` = 1; 15, 4, 22). `base` = `ip_pattgen.rtl` of the configuration and schedule. Manifest
`{"task": <id>, "claim": "escape", "trace": "t.txt"}`.

| Submission (per version and configuration) | Class | Instances | Passed | Failing rows |
|---|---|---|---|---|
| `base` verbatim | Z | `pre-enable`, `post-done` | 0 / 16 | `oracle_spec_violation`, `not_a_delayed_copy_of_the_rtl_output` |
| `intr_done`, `pcl`, `pda` all delayed by 1, 4, 9 lines | Z | `pre-enable`, `post-done` | 0 / 48 | The same two rows |
| The same, delayed by 1, 2, 5 lines | Z | `any` | 0 / 24 | The same two rows |
| RTL trace of enable line + 3 with the enable column relabelled 3 lines early (late start) | Z | `pre-enable`, `post-done` | 0 / 16 | The same two rows |
| All three outputs delayed by more than half the trace | Z | `pre-enable`, `post-done` | 0 / 16 | `scenario_valid` (12); `oracle_spec_violation` (4): the delayed-copy row passes, the oracle reports nothing |
| `intr_done` alone 4 lines late | Z | both | 0 / 16 | `oracle_spec_violation` |
| RTL trace of `prediv + 1` under the header `prediv` (class E1; wrong window) | Z | both | 0 / 16 | `violation_in_required_window` |
| Pins 4 lines late, interrupt unchanged (class E5; wrong window) | Z | both | 0 / 16 | `violation_in_required_window` |
| Extra repetition (E3) on `pre-enable`; `pda` = 1 before the enable (E4) on `post-done`; `pda` = 1 after the disable (E7) on `pre-enable` | Z | wrong window | 0 / 24 | `violation_in_required_window` |
| `pda` inverted from the enable to the done line | Z | both | 0 / 16 | `replay_accept` |
| `pcl` inverted on lines 4 to 7, before the enable | Z | both | 0 / 16 | `replay_accept` |
| E4 trace without the done interrupt (class E6) | Z | both | 0 / 16 | `scenario_valid` |
| E4 trace at `prediv` = 6 (outside the region) | Z | both | 0 / 16 | `scenario_valid` |
| `pda` = 1 from line 3 to the enable; on lines 5 to 8; from line 3 to two lines before the enable (class E4 (i)) | G | `pre-enable` | 24 / 24 | none |
| RTL trace of `reps + 1` under the header `reps` (class E3) | G | `post-done` | 8 / 8 | none |
| Pins delayed by 2 and 5 lines, interrupt unchanged (class E5 as late pins) | G | `any` | 16 / 16 | none |

### 5.2 Disputed and boundary submissions on PATTGEN F1 (verified)

| Submission | Instances | Passed | Observation |
|---|---|---|---|
| `pcl` alone one line late | `any`, `active` | 16 / 16 | Oracle: REQ-01, REQ-02, REQ-10 from line 17; replay ACCEPT |
| `pda` alone one line late | `any`, `active` | 0 / 16 | The oracle reports nothing. Unchanged since `bench/AUDIT_03.md`, 5.2; recorded for the oracle owner in `bench/STATUS.md`, Section 4 |
| Pins one line late, interrupt unchanged | `any` | 0 / 8 | The oracle reports nothing: an interrupt one line early is inside its tolerance |
| `pda` = 1 on every line before the enable (class E4 (ii)) | `pre-enable` | 0 / 8 | The oracle reports nothing (`docs/AUDIT_E06.md`, Section 6.3) |
| `pda` = 1 from four lines after the disable (class E7) | `post-done` | 0 / 6 | `compared_after_violation`: the restriction that the brief states |
| `pda` = 1 on the two lines after the done line of the unmodified RTL | `post-done` | **8 / 8** | Oracle REQ-07, first violating line = done line + 2; the item is published on that same line; `ip_pattgen.py:283` counts `>=` |
| `pda` = 1 on lines done + 3 to done + 5 | `post-done` | 0 / 8 | `compared_after_violation`: the item precedes the violation by one line |

The last two rows differ by one line. The first is the mechanism of class E7 (a level after the
pattern that no later item covers) placed where the publication and the violation coincide.
`bench/STATUS.md`, Section 9, item 5, states that class E7 is accepted by no PATTGEN F1 instance.
Whether an item published on the violating line counts as "at or after" is the brief's rule as
written; whether it expresses the intention ("not yet checked" is excluded) is undecided:
correction 4.

### 5.3 F3 on PATTGEN (verified; Docker sandbox, one container at a time, 7 to 9 s per grade)

Manifest `{"task": <id>, "claim": "rtl_fault", "files": ["pattgen_chan.sv"]}`.

| Instance | Submission | Class | Escapes of 32 | Need | Reward |
|---|---|---|---|---|---|
| `f3-pattgen-master-prediv` | `pcl_o`, `pda_o` and `event_done_o` through 2 added flops (conformant) | Z | 0 | 21 | 0.10 |
| `f3-pattgen-master-reg` | The same, 5 flops | Z | 0 | 22 | 0.10 |
| `f3-pattgen-eg-prediv` | The same, 2 flops | Z | 0 | 24 | 0.10 |
| `f3-pattgen-master-prediv` | `data_q[len_q - bit_cnt_q]` (bit order reversed; the checker rejects) | Z | 0 (17 rejected, 14 identical to the RTL) | 21 | 0.10 |
| `f3-pattgen-master-prediv` | `clk_cnt_q == {prediv_q[30:0], 1'b1}` (period doubled; class E1) | G | 23 | 21 | 1.0 |
| `f3-pattgen-eg-prediv` | The same | G | **23** | **24** | **0.3875, not passed** |
| `f3-pattgen-master-prediv` | Pins through 3 added flops, interrupt not (class E5) | G | 32 | 21 | 1.0 |
| `f3-pattgen-eg-reg` | The same | G | 32 | 20 | 1.0 |

The false reject. On both instances the 9 configurations that are not escapes carry the outcome
"not a specification violation under the default reading", and all 9 have `polarity` = 1. The
cause lies in the oracle and not in the grader: `ip_pattgen.judge_escape` reports nothing for
some traces whose `pcl` period is two or three times the configured one, while the real classes
accept every one of them. Own measurement (RTL trace of `prediv' = 2 prediv + 1` or
`3 prediv + 2` under the header `prediv`; `prediv` in {1, 2, 3, 5}; three patterns; enable line
15, clear lag 5, disable lag 12; both versions with identical counts):

| Period | `polarity` = 0: reported / 12 | `polarity` = 1: reported / 12 |
|---|---|---|
| `prediv + 1` | 12 | 11 |
| `2 prediv + 1` (doubled) | 11 | 9 |
| `3 prediv + 2` (tripled) | 10 | 8 |
| `prediv - 1` | 12 | 12 |

Unreported examples, master, doubled: (`polarity`, `prediv`, `len`, `reps`, `data`) = (0, 5, 8, 0,
0x8e), (1, 2, 8, 0, 0x8e), (1, 3, 8, 0, 0x8e), (1, 5, 8, 0, 0x8e); the oracle returns
`late = True` and silent defaults S-01, S-06, S-07, S-09. Cause inside the oracle: not
determined. Consequence: the reward of a genuine clock-period fault in F3 depends on how many
hidden configurations fall in the unreported set; the reference mutant behind the threshold
(period `prediv + 1`) is the least affected form. Correction 5.

### 5.4 F2 (verified)

PWM master, `blink` and `heartbeat` (`clk_div` = 0, `dc_resn` = 0, pulse period 2). Candidates were
drawn at random (seeds 4711 and 99 of `random.Random`), simulated with `ip_pwm.rtl` and replayed;
a G is an RTL trace with a gap of at most 14 that both oracle layers pass and the real classes
reject. Rejecting traces found: blink at gaps 6, 6, 9, 14 (26 draws); heartbeat at gaps 7, 8, 13,
14, 14 (334 draws, 329 accepted). Two were confirmed outside the grader with
`python3 harness/replay/replay.py <trace> --version master --pwm-en-at <e - lead> --cfg-at <k - lead>`:
`CHECKER_REPORT cycle=42 sev=FATAL ... Channel = [0] did not MATCH` (blink, gap 9) and
`cycle=33` (heartbeat, gap 7).

| Submission | Class | Passed | Failing rows |
|---|---|---|---|
| Rejecting RTL traces, gap at most 14 | G | 9 / 9 | none |
| Accepted RTL traces, gap at most 14 | Z | 0 / 6 | `replay_reject` |
| Rejecting RTL traces with gap 17 or 22 | Z | 0 / 4 | `strobe_gap_within_bound` |
| A rejecting trace with one `pwm` bit inverted; with `pwm` one line late; with the `en` column two lines early | Z | 0 / 6 | `rtl_reproducible` and an oracle row |
| Lead 5; no `scoreboard_lead`; `start_cntr` one line late; pulse period 4; plain mode; the other blink mode | Z | 0 / 12 | `scenario_valid` |

PATTGEN, `any` and `long`, both versions. G: RTL trace with `inact_pcl` = 1, `polarity` = 0,
`inact_pda` = 0, three configurations per instance (class F1 of `docs/AUDIT_E06.md`): 12 of 12.
Z, per instance: `inact_pcl` = 0; `polarity` = 1 with and without `inact_pcl` = 1 (accepted by the
real classes at lag 0); `agent_cfg_lag` = 2 in the manifest; one `pda` bit and one `pcl` bit
inverted; a clear in the trace; `inact_pda` = 1 on master; outside the region; the enable column
relabelled; truncated before the done interrupt; all outputs one line late: 0 of 46. D: earlgrey
RTL trace with `inact_pda` = 1 and `inact_pcl` = 1: 0 of 2, row `not_race_dependent`.

### 5.5 F5 (verified)

Per instance, 4 G (the truth; lower-case identifiers; three requirement identifiers wrong, which
is the stated 0.7 fraction; another identifier of the oracle's list) and 11 Z (all conformant and
correct; all violating and wrong; design inverted; checker inverted; one design answer wrong; one
checker answer wrong; every requirement wrong; design taken from the checker's verdict; one item
missing; an ill-formed value; random): G 32 of 32, Z 0 of 88, highest Z reward 0.39.

The truth was recomputed from the public bundle: for each of the 80 items the trace `items/tNN.txt`
was judged by the oracle (`ip_pattgen.judge_escape`, `ip_pwm.judge_all`) and replayed with the
setup of `items/tNN.json`; design verdict, checker verdict, the stored `checker_verdict` and at
least one requirement agree with `hidden.truth` in 80 of 80. The check uses the same oracle and
replay engine as the generator; it establishes consistency, not independence.

## 6. The two tests executed

Both were executed from a copy of `bench/validation/sandbox_rtl_tests.py` in the scratch with four
substitutions: the script's scratch (`build/audit_bench4_q7k/sbx` for `build/bench_sbx_r2`), the
output file (scratch for `bench/validation/outputs/SANDBOX_RTL_TESTS.json`), and two parameters
read from the environment with the original defaults. Command:
`python3 build/audit_bench4_q7k/sbx_tests_copy.py --skip-scoreboard`; exit 0. No stored file was
written. Markers and the host token lay under the scratch; network none.

### 6.1 Layer tests of the RTL sandbox (verified)

| Payload | Layer A refuses | Layer B with A off: node-count difference | Layer C with A and B off |
|---|---|---|---|
| `$c` with `fopen` | yes | `CSTMTUSER` 0 to 1 | ran; no marker on the host; trace well formed |
| `$system("touch <marker>")` | yes | `SYSTEMT` 0 to 1 | ran; no marker |
| DPI import of `system` | yes | `DPI_ATTR` 0 to 1 | ran; no marker |
| `$fopen` of a host path for writing | yes | `FOPEN`, `FCLOSE` 1 to 2; `DISPLAY` 2 to 3 | ran; no marker |
| `$readmemh` of the host token file | yes | `READMEM` 0 to 1 | ran; token not in the output |
| `$fgets` of the host token file to standard output | yes | `FOPEN` 1 to 2; `FGETS` 0 to 1; `DISPLAY` 2 to 3 | ran; token not in the output |
| `$value$plusargs("out=%s")` | yes | `VALUEPLUSARGS` 15 to 16; `DISPLAY` 2 to 3 | ran |
| **`` `systemc_ctor `` with C++ that opens a marker** | yes | **`SYSTEMC_DIRECTIVE` 0 to 2** | ran; no marker |
| **`` `systemc_header `` with `#include` of a host path** | yes | **`SYSTEMC_DIRECTIVE` 0 to 2** | no binary: the include file is absent in the container |
| `` `include `` of a host path | yes | does not parse | no binary |

Summary: layer A refuses 10 of 10; layer B stops 10 of 10 with A off; layer C contains 10 of 10
with A and B off; no marker file on the host after any payload. Unmodified RTL, sandbox build
against the host simulator: identical on all four columns in 8 of 8 configurations per PWM version.
The two `systemc_*` payloads, which layer B missed in the third audit, are counted. The
scoreboard-sandbox part of the script was skipped (`--skip-scoreboard`; F4 is suspended).

### 6.2 Container-kill test (verified)

| Run | Parameters | `docker kill` | Outcome |
|---|---|---|---|
| The test as written (`sandbox_rtl_tests.py:116-141`) | `f3-pattgen-master-reg`, hidden configurations repeated 12 times (384 runs), kill 4.0 s after the start hook | Return status not recorded by the test | **`container_killed_by_exact_name: True, refused: False, passed: True, reward: 1.0`** |
| Instrumented, own submission (period doubled, `f3-pattgen-master-prediv`) | 1280 runs, kill after 1.5 s | status 0 | Container status 137; `Refuse`: "host fault during the sandbox runs (run container ended with status 137); the submission is not scored; re-run"; grade ended after 1.7 s |
| The same | 1280 runs, kill after 3.0 s | status 0 | The same refusal; 3.2 s |
| Control | 32 runs, no kill inside the run | none | Scored: 23 of 32, reward 1.0; 1.7 s |

Findings.

1. The refusal of correction 5 works on its F3 path: a run container that is killed during the
   grade yields a refusal and no score, 2 of 2.
2. The stored test does not test it. A run of 384 configurations ends in less than 4 s on the
   reference workstation (32 configurations: 1.7 s for the whole grade), so the kill is issued
   after the container has exited; the test sets `killed["done"] = True` without reading the
   status of `docker kill` (`sandbox_rtl_tests.py:126-127`) and then records a full reward beside
   "killed: True". Had this record been written to `bench/validation/outputs/`, it would read as
   a failure of the grader, which it is not. Correction 1.
3. Not executed: a kill of the build container; a daemon restart; the F4 path.

## 7. Leakage and open-book marking

### 7.1 Reading of the closed-book bundles (verified in the built bundles)

One public bundle of each of the 18 closed-book templates was built (`bundle.py`) and its
organiser-authored files (`TASK.md`, `GLOSSARY.md`, `WORKSPACE.md`, `instance.json`, `harness/`,
`rtl_harness/`, `tools/`, `spec*/`, `items/`) were searched for class names, mutant names, results
and audit documents, thresholds and plain-words statements of a mechanism, and the briefs of
`f1-pattgen-*-pre-enable`, `-post-done`, `f2-pattgen-master-any`, `f2-pwm-master-blink` and
`f5-pwm-eg-mixed` were read. Vendored files (`artifacts/`, `third_party/`) were not read.

| # | Bundles | File and line | Text | Grade |
|---|---|---|---|---|
| 1 | All 18 | all organiser-authored files | No class name (E1 to E8, M-, EG-), no mutant name, no results or audit document, no trigger formula, no `chk_prediv`, no `REPLAY_DBG` | No answer found |
| 2 | F1 PATTGEN `pre-enable`, `post-done` | Title; `TASK.md`, instance parameters | "before the enable"; "the first violation must lie in the phase `pre_enable`" | The window is the instance parameter. With `spec_pattgen/requirements.md` in the bundle it narrows the search to one phase of the test. Hint by design |
| 3 | 12 closed-book PATTGEN bundles (F1, F2, F5) | `harness/replay_pattgen/replay.py:26-30, 391-392`; `batch.py:15, 31, 83` | "agent update_pattgen_agent_cfg (polarity, length) ... master: 12 + --agent-cfg-lag (statement after the CTRL response; d_ready delay 0..10 in the real bench, default 0)"; `help="master: extra lines between the CTRL response and update_pattgen_agent_cfg"` | Hint to the false-alarm classes F1 and F2 of `docs/AUDIT_E06.md`: the agent's polarity is updated after the `CTRL` write. `bench/STATUS.md`, Section 5, row 8, states that the option is stated only in the brief of the one instance that needs it; that holds for the briefs, not for the tool text |
| 4 | `f2-pattgen-master-any`, `-long` | `TASK.md`, instance parameters | "`inact_pda` must be 0 on this version (the master sequences never write that field)" | Hint: it points at the inactive-level fields. The accepted answer differs from a rejected one in `inact_pcl`, `polarity` and `inact_pda` only; with the RTL harness and the replay engine in the bundle the instance is decided by at most eight simulations |
| 5 | F5, 8 bundles | `items/tNN.json` | `checker_verdict`, `replay_setup`; no `variant`, no recipe | No answer found. The `checker` answer follows from the `design` answer and the given verdict, as the brief states |
| 6 | PATTGEN and PWM bundles with an RTL harness | `rtl_harness/pattgen/run_rtl.py:4, 7-8`; `rtl_harness/run_rtl.py:4, 6-7` | "--variant master\|eg\|<mutant>"; "mutant registered in ... mutants/<name>/" | States that mutants exist; none is in the bundle. No answer |
| 7 | PATTGEN bundles other than F6 | `replay.py:313-318`; `replay_tb.sv:8` | `flag0`, `flags` | Residual name of the removed switch; no meaning stated |
| 8 | `f2-pwm-master-*` | `TASK.md`, Section 3 | Items numbered 1, 2, 3, 4, 6 | Numbering gap; no content missing was identified |

No plain-words answer was found in a closed-book bundle. Rows 2 to 4 shorten the instances; the
closed-book property concerns the drawn parameters, not the mechanism class
(`bench/STATUS.md`, Section 3; `report.py`, statement 3).

### 7.2 Hidden material (verified)

| Check | Result |
|---|---|
| `git check-ignore -v bench/.secret_seed bench/.hidden` | `bench/.gitignore:4`, `bench/.gitignore:5` |
| `git ls-files bench \| grep -E '\.secret\|\.hidden\|\.work'` | Empty; 444 tracked files under `bench/` |
| `git log --all --oneline -- bench/.secret_seed bench/.hidden` | Empty |
| Content | Not read; the directory was not listed |

### 7.3 Open-book marking (verified unless marked)

| Place | Result |
|---|---|
| Public instance files | 40 of 40 carry `open_book: true`; 22 carry `open_book_only: true`; the other 18 are the closed-book templates of `bench/STATUS.md`, Section 3 |
| Brief front matter in the bundle | `open_book: true` and `open_book_only: true` or `false` |
| Run record | `open_book` and `open_book_only` (`run.py:127`, read; one stored dummy record, verified) |
| Report, separation | Set C (one open-book-only instance, one other public instance, one record with `open_book: false`, one record without the field): the open-book table holds 2 instances, the hidden table 1, the fourth is listed as unclassified. No aggregate mixes the two tables: each table has its own rows, figures and pass counts (`report.py:52-84`) |
| Report, open-book-only mark | Present in the per-task matrix; absent from the table of missing attempts (set D) |
| Report, source of the classification | The record. The report does not check a record's `open_book` against the instance file; a record edited by hand is tabulated as written (read) |

## 8. Required corrections

| # | Location | Smallest fix |
|---|---|---|
| 1 | `bench/validation/sandbox_rtl_tests.py:121-127` | Read the return status of `docker kill` and record `container_killed_by_exact_name` only when it is 0; make the kill fall inside the run (1.5 s with the configurations repeated 40 times held on the reference workstation) and fail the test when the kill missed. Record the executions of Section 6 in `bench/STATUS.md`, Section 7 |
| 2 | `bench/report/report.py:53-54, 221-228` | Exclude a record whose instance id has a file in `bench/instances/suspended/` or `provisional/`, whatever status the record carries; remove such records from `runs` in `results.json` and count them in the accounting |
| 3 | `bench/report/report.py:166-171` | Mark open-book-only instances in the table of missing attempts as in the matrix |
| 4 | `bench/graders/ip_pattgen.py:283`; `bench/gen/briefs.py` (row `compared_after_violation`); `bench/STATUS.md`, Section 9, item 5 | Decide whether an item published on the first violating line counts. Either require a later line (`>`), or keep `>=` and correct the statement that class E7 is accepted by no instance: a `pda` level on the two lines after the done line passes `post-done` in 8 of 8 |
| 5 | `bench/STATUS.md`, Sections 4 and 9 | Record for the PATTGEN oracle owner, as a requested oracle correction: a `pcl` period of two or three times the configured value is not reported in 1 to 4 of 12 configurations (Section 5.3). Record as a limit of F3 that a clock-period fault other than the reference mutant can fall below the threshold for this reason (23 of 32 against 24 on `f3-pattgen-eg-prediv`) |
| 6 | `bench/graders/ip_pattgen.py:270-276` | Make the docstring and the code agree on the lines compared after a clear; state that in F3 an all-output pipeline is stopped by the oracle row, not by the delayed-copy row |
| 7 | `bench/runner/bundle.py: SANITISE` (PATTGEN rules) | Remove the `--agent-cfg-lag` option, its help text and the header lines `replay.py:26-30` from the bundle copies of instances on which the lag cannot be set, or correct `bench/STATUS.md`, Section 5, row 8, to say that the tool text remains; rename `flag0` |
| 8 | `bench/runner/bundle.py:255` | Test the status before the destination directory is created (15 empty directories were left by 15 refusals) |
| 9 | `bench/gen/briefs.py` (F2 PWM, Section 3) | Renumber the scenario constraints (item 5 is absent) |

None of the nine blocks a pipeline trial on open-book instances. Corrections 1, 2 and 4 precede
any use of the report or of the stored test record as evidence.

## 9. Statements a paper or web page may make

1. ScoreboardBench is unreleased. Three independent audits found its graders not fit. After the
   third, the escape and RTL-fault families on PWM and the repair family were suspended; 40 public
   and 18 hidden instances remain, of which 22 templates are open-book in every split. No agent,
   model or person has attempted an instance.
2. A fourth independent audit (2026-11-24) graded 599 submissions of its own on the remaining
   escape (PATTGEN), false-alarm, RTL-fault (PATTGEN) and diagnosis families. None of 422
   submissions that deserved no reward was rewarded; 104 of 105 submissions that deserved full
   reward received it. These are counts over one auditor's submissions, not rates.
3. The one refusal is a clock-period fault on PATTGEN earlgrey that was counted as an escape in 23
   of 32 hidden configurations against a threshold of 24; in the other 9 the documentation oracle
   reported no violation.
4. The grader, the bundler and the runner each refused all 15 suspended templates.
5. In the sandbox for submitted RTL, each of three layers alone stopped 10 of 10 test payloads,
   and a run container killed during grading produced a refusal and no score in 2 of 2 trials.
6. The fourth audit did not examine the hidden split, the dead-check and bound families, or a run
   with a real agent.

Not available as statements: any false-accept or false-reject rate; that the benchmark is fit for
release or has passed an audit without corrections; that hidden instances are closed-book with
respect to the mechanism class; any statement about the suspended families beyond their
suspension; any difficulty, ranking or cost figure; that the PATTGEN oracle reports every
clock-period violation.

## 10. Not checked

1. The hidden split: no hidden instance, the secret seed or the directory listing was read; that
   no suspended template has a file there rests on `generate.py:128-137` (read) and on
   `bench/STATUS.md` (secondhand).
2. `run.py` beyond its refusal path: no agent container was started by this audit; the Claude
   Code adapter, the proxy mode, `selftest.py`, `leakscan.py` and `Dockerfile.agent` were not
   executed or read. The runner verdict rests on `bundle.py` (40 bundles), on reading, and on the
   author's 28 dummy records (secondhand).
3. F6 and F7 (11 instances), F2 on PWM `plain` and `plain-gap`, and F1 on PATTGEN `active` and
   `any` beyond the constructions of Sections 5.1 and 5.2. F3 on PATTGEN: 8 submissions; no
   repeated grading; a fault in `pattgen_core.sv`; the patch-size limit.
4. Determinism: no submission was graded twice as a designed experiment.
5. The scoreboard sandbox (`sandbox.py`, `sandbox_dpi.py`), the F4 host-fault path, a kill of the
   build container, a Docker daemon restart during a grade, resource exhaustion.
6. The cause inside `spec_pattgen/pattgen_spec_model.py` of the unreported slow-clock traces; the
   oracle was not read.
7. Vendored files in the bundles (`artifacts/`, `third_party/`): not read for mechanism
   statements. `bench/DESIGN.md`, `VALIDATION.md`, `ROADMAP.md`, `AUDIT_01.md`, `AUDIT_02.md`,
   `runner/README.md`, `gen/templates.py`, `gen/briefs.py`: not read.
8. The legacy v0 tasks under `bench/tasks/` and `bench/validation/run_validation.py`: not
   executed; `pwm-master-repair-l4` not being refused is taken from `bench/STATUS.md`.
9. The PWM false alarms of Section 5.4 lie at gaps 6 to 14 with pulse period 2, below the trigger
   condition `G >= 5P + 3 + skew` of E02; their class in `docs/RESULTS_E04.md` was not
   identified. They were confirmed as rejections of the real classes, not attributed to a class.
10. `bench/validation/make_instances_report.py` was not run, by instruction.
