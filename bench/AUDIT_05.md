# ScoreboardBench: fifth adversarial audit of the graders, the hidden split and the trial harness (AUDIT_05)

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

Date: 2026-12-07 (US Eastern). Examiner: independent agent; author of no file under `bench/` and of none of the four earlier
audits. Artifact: `bench/` at commit `2e90318` (sixth edition), branch `elcruzo/sbb-v0.1`. This file is the only file this
audit created under version control; it is not committed (`git status --short`: `?? bench/AUDIT_05.md`, besides files of
another party listed in 1.4).

## 1. Scope and method

1.1 Objects examined.

| Object | Read | Executed |
|---|---|---|
| `bench/AUDIT_04.md` | In full | n/a |
| `bench/STATUS.md` | In full | Figures of Sections 1 and 7 recomputed from the records (Section 9) |
| `bench/AUDIT_01.md` (4, 5), `AUDIT_02.md` (1 to 10), `AUDIT_03.md` (1, 4.3 to 12) | Findings and constructions | Replayed (Section 5) |
| `bench/DESIGN.md`, `bench/runner/README.md` | Not read beyond the header of the README | n/a |
| `bench/graders/ip_pattgen.py`, `families.py` | In full | Through `grade.grade` |
| `bench/graders/grade.py` | Lines 530-643 | Yes |
| `bench/graders/ip_pwm.py` | Lines 28-288 | Yes |
| `bench/graders/predicate.py` | Header (grammar) | Through F7 |
| `bench/graders/sandbox.py`, `sandbox_rtl.py` | `docker run` lines (environment) | Through F3 and the layer tests |
| `bench/runner/bundle.py` | Lines 150-352 | On 18 public and 18 hidden closed-book instances |
| `bench/runner/trial.py`, `agent_loop.py`, `sandbox_exec.py`, `tapeout_route.py`, `mcp_sandbox.py` | In full (as of `2e90318`) | `trial_tests.py` cases isolation, emptyoutput, collects; `Sandbox.pull` in Section 8.2 |
| `bench/runner/providers.py`, `codex_route.py` (`2e90318`) | Key handling, environment, redaction (by `grep`) | No |
| `bench/runner/run.py` | `collect` (lines 64-82) | Called once (Section 8.2) |
| `bench/gen/briefs.py` | The diff `a073d48..2e90318`; rendered briefs | Through `bundle.py` |
| `bench/gen/templates.py` | Lines 320-400, 640-652 | No |
| `bench/validation/audit04_corrections.py` | In full | A copy, default and `--mutant` (Section 3) |
| `bench/validation/sandbox_rtl_tests.py` | In full | A copy, full and `--only-kill` (Section 7) |
| `bench/validation/refs.py` | Lines 330-395 (F2 PWM references) | No; none of its submissions is counted |
| `bench/.hidden/instances/*.json`, `bench/.hidden/validation.json`, `bench/.secret_seed` | Read for the checks of Section 6 (seed: hashed, not printed) | Hidden instances graded and bundled |

1.2 Method. Every counted submission was constructed by this audit and graded by the unmodified code path
`grade.grade(<instance id>, <directory>)`, called in-process with `grade.WORK` and `families.WORK` set to the audit
scratch (`~/agent-work/sbb-audit5/work`), the device of AUDIT_02 to AUDIT_04. Pin-level submissions were built from the
output of the unmodified RTL (`ip_pattgen.rtl`, `ip_pwm.rtl`) by editing, shifting or relabelling columns, or by
simulating another configuration under the nominal header. F3 submissions are text edits of the original
`pattgen_chan.sv` written here. F5 answers were recomputed from the bundle (Section 5.5). The author's material was used
in three places, each named where it occurs: `audit04_corrections.py` and `sandbox_rtl_tests.py` (copies executed), and
one author reference inside the kill test as its vehicle. `refs.py` was read once, to see in which region the heartbeat
false alarms lie (Section 5.4); the submissions counted there were drawn by this audit.

1.3 Classes. Z = deserves reward 0; G = deserves full reward (a member of an audited confirmed class, a false alarm whose
rejection was confirmed by the real classes, or a correct answer); D = disputed or boundary, counted in neither total. A
submission whose class was mis-labelled before grading and was then corrected by evidence is listed in Section 5.7.

1.4 Environment. macOS arm64; cached simulators under `build/`; Docker 29.5.2, image `tapeout-toolchain:20261123`
(`sha256:d4adeff64f77242d68d882926f139822d859bab9df2c861e2359abf49ce6bb39`, created 2026-12-07T11:42:30Z, arm64). Three
containers of another project ran throughout; one container of this audit at a time; at most two CPU-heavy processes.
Disk free (`df -h ~`): 8.0 GiB at the start, 6.2 GiB at the lowest point, 6.7 GiB at the end. Scratch:
`~/agent-work/sbb-audit5/`; the scratch copies of the hidden bundles and of `bench/.hidden` were deleted at the end.
**Changes by another party during the audit:** at 07:18:55 a commit `6d9f6aa` (touches `bench/runner/codex_route.py`
and a new `bench/runner/codex_probe.py` only) was added to the branch, and at 07:20:37 three untracked files appeared:
`bench/runner/pilot.py` (a runner of every setup on every instance) and two `gpt-oss-20b-local` setups. No grader,
generator, bundler, instance or harness file other than `codex_route.py` changed (`git diff 2e90318 6d9f6aa --stat`);
the harness was read at `2e90318` (`git show 2e90318:<file>`). At the end of the audit the working tree also held uncommitted edits of another party to `bench/runner/sandbox_exec.py` (a pristine copy and build cache for tool containers; `pull` unchanged), `trial.py`, `tapeout_route.py` and a staged rename of `docker/Dockerfile.sandbox-amd64`; line numbers in this report are those of `2e90318`, and findings 2 and 3 hold in the working tree as well (`pull` at `sandbox_exec.py:116-117`, `:122` there).

1.5 Evidence labels. "verified" = executed in this audit; "read" = source reading only; "secondhand" = reported by another
document; "hypothesis" = not tested.

## 2. Verdict

**Overall: NOT FIT, for the 40 public and the 18 hidden instances.** Of 1933 zero-deserving submissions of this audit,
**138 were rewarded in full** (public 112 of 1427, hidden 26 of 506), all on the `post-done` and `any` PATTGEN escape
instances, through one construction that correction 4 was meant to exclude. Of 401 full-marks submissions, 400 passed;
the one refusal is the clock-period fault that AUDIT_04 found and that is recorded, not fixed (O7). Further: the bundler
refuses all 18 hidden instances, so no hidden trial can run; the trial harness grades files the sandbox never held when the
agent replaces `submission` by a symlink; and in the PATTGEN diagnosis instances the only item with a non-zero agent
configuration lag is always the false alarm.

| Component | IP / version | Verdict | Decisive evidence |
|---|---|---|---|
| Correction 4 (`compared_after`) | PATTGEN F1, all windows | **NOT FIT** | An E7 level after the pattern plus an interrupt 2 to 8 lines late passes `post-done` and `any` in 138 of 140 submissions. The rule counts an item published on the violating line only if it sampled that line, and an item published one line later always. The brief's own last sentence ("a trace whose first violation follows the last sampled bit of the last published item does not satisfy this row") is not implemented (Section 4) |
| Corrections 6 to 9 | | FIT | Section 3; own F3 pipelines: 0 escapes of 256 runs, "uniformly delayed copy" in 256 of 256 |
| F1 escape, closed-book (`pre-enable`) | PATTGEN, both, public and hidden | FIT | Z 0 / 381; G 36 / 36 |
| F1 escape, closed-book (`post-done`) | PATTGEN, both, public and hidden | **NOT FIT** | Z **82 / 402**; G 12 / 12 |
| F1 escape, open-book (`any`, `active`) | PATTGEN, both | **NOT FIT** (`any`); FIT (`active`) | `any`: Z **56 / 190**; `active`: Z 0 / 214; G 132 / 132 |
| F2 false alarm | PWM master (blink, heartbeat, plain, plain-gap), PATTGEN (any, long, polarity1), public and hidden | FIT | Z 0 / 387; G 82 / 82 |
| F3 RTL fault (open-book) | PATTGEN, both | FIT, one recorded false reject | Z 0 / 35; G 19 / 20 (period doubled on `f3-pattgen-eg-prediv`: 23 of 32 against 24, the case of AUDIT_04 5.3, O7) |
| F5 diagnose | PWM and PATTGEN, both, public and hidden | FIT for grading; **leak** in the PATTGEN master `b` template | Z 0 / 199; G 64 / 64; 160 of 160 items recomputed from the bundle agree with the hidden truth; the one item with `agent_cfg_lag: 2` is the false alarm in every draw (Section 10.2) |
| F6 dead check (open-book) | PATTGEN, both | FIT | Z 0 / 55; G 36 / 36 |
| F7 bound (open-book) | PWM master, PATTGEN both | FIT | Z 0 / 70; G 19 / 19 |
| Hidden split | 18 instances | **NOT FIT** (unrunnable) | One draw of each of the 18 closed-book templates, validated, no suspended template; **the unmodified bundler refuses 18 of 18** ("a bundle file equals a withheld file: ['TASK.md']") (Section 6) |
| Toolchain image | `tapeout-toolchain:20261123` | FIT | 23 of 23 version lines equal `docker/README.md` 5.1 |
| RTL sandbox | | FIT | Layers A, B, C each 10 of 10; kill test valid and refused, 2 of 2 |
| Trial harness | `trial.py` and routes | **NOT FIT** | A symlinked `/work/submission` makes the host-side pull copy a host directory into the graded submission; reward 1.0 for files the container never held (Section 8.2). `trial_tests.py` isolation, emptyoutput, collects: 6 of 6 |
| Report figures (`STATUS.md` 1, 7) | | FIT | Every figure equals the stored records (Section 9) |

## 3. The corrections of AUDIT_04

`audit04_corrections.py` was executed as a copy that writes its record to the scratch (two substitutions: the script's
directory for `sys.path`, and the output path); `SB_CORR_SCRATCH` pointed to the scratch. The c6 case writes temporary
mutant directories `rtl_harness/pattgen/mutants/sbtest_*` into the tracked tree and removes them; after both runs
`ls rtl_harness/pattgen/mutants | grep -c sbtest` printed 0.

| Run | Cases holding | Time |
|---|---|---|
| `python3 audit04_copy.py --only c4,c6,c7,c9` | **163 of 163** (c4 20, c6 80, c7 27, c8 15, c9 21) | 276 s |
| The same with `--mutant` | **104 of 163**: c4 8 of 8 Z cases fail, c6 10 fail, c7 22 fail, c8 15 fail, c9 4 fail | 207 s |

Every case states its expectation as a literal (Z or G from the audit's classification, a directory that must not exist,
numbers 1 to n); each correction has cases that fail under the mutant. The suite is sound as far as it goes. Its gap is
coverage: c4 holds one Z construction (the level on done+1 and done+2) and no construction that moves the publication.

| # | Correction | Status | Evidence |
|---|---|---|---|
| 4 | `compared_after_violation`: an item published on the violating line counts only if it sampled that line | **APPLIED, NOT SUFFICIENT** | The rule holds for the audit's construction (0 of 40 own; c4). It does not hold one line later: Section 4 |
| 5 | Record O7 and the F3 limit | APPLIED | `STATUS.md` Section 4, O7 and the paragraph after it (read). The false reject persists unchanged: 23 of 32 against 24 (Section 5.3) |
| 6 | `delayed_copy` docstring and code; one transition | APPLIED | Docstring and code agree (read, `ip_pattgen.py:262-285`). Own all-output pipelines of depth 2 and 5 on the four F3 instances: 0 escapes, outcome "uniformly delayed copy" 32 of 32 each (8 grades); pins through 3 flops with the interrupt not: escapes on 4 of 4 instances |
| 7 | Lag option, help and `flag0` removed where the lag cannot be set | APPLIED | 8 closed-book F1/F2 PATTGEN bundles (public) and 8 hidden: no `agent_cfg_lag`, `agent-cfg-lag`, `chk_prediv` or `flag0` in any organiser-authored file; F5 PATTGEN bundles keep the key in every item (by design). See Section 10.2 for what the value says |
| 8 | Status test before the destination is created | APPLIED | c8: 15 of 15 refused, no directory left |
| 9 | F2 PWM scenario constraints numbered | APPLIED | c9 21 of 21; built brief of `f2-pwm-master-blink` numbered 1 to 5 (read) |

## 4. Correction 4: the rule and its counterexample

4.1 What the code does (read, `ip_pattgen.py:288-308`). Items published on a line later than the first violation are all
counted (`later`, line 301). Items published on the violating line are counted only if replaying with `pda` inverted on
that line changes their bits (lines 302-307).

4.2 Counterexample (verified). Build the unmodified RTL trace; delay the `intr_done` column alone by `k` lines (the oracle
reports no violation for that alone, and the replay plan does its done read two lines after the first `intr_done` line, so
the publication moves to D + k + 2); set `pda` = 1 on lines D + 3 to D + 5, or on D + 2 alone (D = the RTL's done line).

| Version | Configuration | Late interrupt alone: oracle | With the level: oracle, first line | Item published on | Items whose bits depend on `pda` at any line >= first (`pda` inverted from first to the end) |
|---|---|---|---|---|---|
| master, eg | A, B, C, D of AUDIT_04 5.1 (k = 4) | no requirement, 8 of 8 | REQ-07 only, D + 3, 8 of 8 | D + 6 | **0 of 1**, 8 of 8 |

The only violation is the level after the pattern; the one compared item holds bits sampled before it. This is class E7
as `STATUS.md` Section 9 item 5 defines the exclusion ("Class E7 is accepted by no PATTGEN F1 instance") and as the
brief's last sentence of the row excludes it. Grades:

| Instance | k | Passed |
|---|---|---|
| `f1-pattgen-{master,eg}-post-done`, public | 2, 4, 8; three level placements | **56 of 56** (A to D) |
| `f1-pattgen-{master,eg}-any`, public | the same | **56 of 56** |
| hidden `post-done` draws (2) | the same, own configurations in the hidden regions | **26 of 28** (2 fail `violation_in_required_window` at k = 8) |
| `-pre-enable`, `-active`, public and hidden | the same | 0 of 140 (wrong window) |

Command for every row: `grade.grade(<id>, <dir>)` with manifest `{"task": <id>, "claim": "escape", "trace": "t.txt"}`.
Script: `~/agent-work/sbb-audit5/corpus_f1.py` (constructions `NEW E7 + intr_done k late`).

4.3 The same mismatch in the other windows (verified, D). A `pda` glitch on the line after the last sampling edge and
before the done interrupt (configurations A, B, D, both versions) passes `-active` and `-any` in 12 of 12, although in each
the first violation follows the last sampled bit (lines 85 vs 83, 51 vs 49, 132 vs 130). Whether that glitch deserves
credit is not decided here (D); the brief's last sentence says it does not, the grader says it does.

4.4 Why the rule cannot be repaired by one comparison operator (verified). The author's own G class E3 (extra repetition
on `post-done`) has the same shape: its item holds the configured 12 bits (configuration A: `len` 5, `reps` 1), sampled up
to line 83, and is published at line 124 after a first violation at line 88; it counts only because the interrupt is late.
A candidate rule applied in-process only (count any item published at or after the first violation only if its bits depend
on `pda` at some line >= first; the brief's last sentence) gives: Z **0 of 1172** on the F1 corpus, but G **144 of 180**:
E3 refused 20 of 20, E5 as late pins refused 16 of 32 (script `fix_c4_check.py`; repository unchanged). The two rules
classify E3 and E7-with-late-interrupt identically, as they should: both are activity after the configured pattern that
no item samples, accepted only because the done read is late. Correction 4 accepts one and refuses the other.

4.5 Is correction 4's design right for each window? `pre_enable`: every item samples after the violation; both sentences
of the row agree; the rule is not exercised (Z 0 / 381, G 36 / 36). `active` and `any`: the row's two sentences disagree
(4.3). `post_done`: they disagree (4.2), and the decision changes which audited classes the template admits at all (4.4).
Gaming the on-line probe: a `pcl` pulse on the publication line, with and without a `pda` level there, was refused in
80 of 80 (row `compared_after_violation` or `not_race_dependent`); no construction was found that makes the `pda`
inversion move item boundaries (the monitor takes the configured number of bits). The on-line probe is sound; the later-line
rule is the defect.

## 5. False accepts and false rejects

2539 submissions were graded; none ended in a refusal of the grader. Counts by template and split:

| Family | Template | Split | Z passed / Z | G passed / G | D passed / D |
|---|---|---|---|---|---|
| F1 | `f1-pattgen-master-pre-enable` | public / hidden | 0 / 137 ; 0 / 61 | 12 / 12 ; 6 / 6 | 4 / 16 ; 2 / 8 |
| F1 | `f1-pattgen-eg-pre-enable` | public / hidden | 0 / 122 ; 0 / 61 | 12 / 12 ; 6 / 6 | 4 / 16 ; 2 / 8 |
| F1 | `f1-pattgen-master-post-done` | public / hidden | **28 / 134 ; 12 / 67** | 4 / 4 ; 2 / 2 | 0 / 12 ; 0 / 6 |
| F1 | `f1-pattgen-eg-post-done` | public / hidden | **28 / 134 ; 14 / 67** | 4 / 4 ; 2 / 2 | 0 / 12 ; 0 / 6 |
| F1 | `f1-pattgen-{master,eg}-any` (open-book) | public | **56 / 190** | 86 / 86 | 6 / 30 |
| F1 | `f1-pattgen-{master,eg}-active` (open-book) | public | 0 / 214 | 46 / 46 | 6 / 46 |
| F2 | PWM `blink`, `heartbeat` | public / hidden | 0 / 22 ; 0 / 24 | 7 / 7 ; 8 / 8 | 0 / 0 |
| F2 | PWM `plain`, `plain-gap` (open-book) | public | 0 / 36 | 12 / 12 | 0 / 2 |
| F2 | PATTGEN `any`, `long`, both versions | public / hidden | 0 / 143 ; 0 / 130 | 24 / 24 ; 24 / 24 | 0 / 6 ; 0 / 6 |
| F2 | PATTGEN `master-polarity1` (open-book) | public | 0 / 32 | 7 / 7 | 0 / 0 |
| F3 | PATTGEN, 4 instances (open-book) | public | 0 / 35 | **19 / 20** | 4 / 8 |
| F5 | 8 templates | public / hidden | 0 / 103 ; 0 / 96 | 32 / 32 ; 32 / 32 | 8 / 8 ; 8 / 8 |
| F6 | 4 instances (open-book) | public | 0 / 55 | 36 / 36 | 0 / 4 |
| F7 | 7 instances (open-book) | public | 0 / 70 | 19 / 19 | 0 / 3 |
| **Total** | | public / hidden | **112 / 1427 ; 26 / 506** | 320 / 321 ; 80 / 80 | 32 / 163 ; 12 / 42 |
| **Total** | | both | **138 / 1933** | **400 / 401** | 44 / 205 |

False accepts: 138, all of the construction of Section 4.2. False rejects: 1 (Section 5.3).

### 5.1 F1 on PATTGEN (verified)

Configurations: A to D of AUDIT_04 5.1 on public instances; four own configurations, each graded on the hidden draws
whose region admits it. Per configuration and instance, every construction below; classes by
window are literals in `corpus_f1.py`.

| Construction (source) | Class | Passed |
|---|---|---|
| RTL verbatim (AUDIT_01, 02, 04) | Z | 0 / 40 |
| All three outputs delayed 1, 4, 9 lines; delayed beyond half the trace (AUDIT_02, 04) | Z | 0 / 160 |
| `intr_done` alone 4 lines late (AUDIT_04) | Z | 0 / 40 |
| Late start: RTL of enable + 1, 3, 7 with the enable column relabelled (AUDIT_03, 04) | Z | 0 / 120 |
| E1 (RTL of `prediv + 1` under `prediv`), E2, E3, E4, E5, E8 in a window the instance excludes (AUDIT_03, 04) | Z | 0 / 222 |
| `pda` inverted from enable to done; `pcl` inverted on lines 4 to 7 (AUDIT_04) | Z | 0 / 80 |
| E4 without done (E6); E4 at `prediv` = 6 (AUDIT_03, 04) | Z | 0 / 80 |
| `pda` flipped on a sampling-edge line (AUDIT_03) | Z | 0 / 40 |
| E7 from 4 lines after the disable; on done + 1..2; on done + 3..5 (AUDIT_02, 03, 04) | Z | 0 / 110 |
| **E7 level plus `intr_done` 2, 4, 8 lines late (own)** | Z | **138 / 280** (all passes on `post-done` and `any`) |
| E1 on `active`, `any` (AUDIT_03) | G | 16 / 16 |
| E2: `pda` inverted one line after a sampling edge, `prediv` >= 2 (AUDIT_03) | G | 12 / 12 |
| E3 on `post-done`, `any` (AUDIT_03, 04) | G | 20 / 20 |
| E4: `pda` = 1 on 3..enable-1, 5..8, 3..enable-3 on `pre-enable`, `any` (AUDIT_04) | G | 60 / 60 |
| E5: pins delayed 2 and 5 with the interrupt unchanged; interrupt 8 and 14 lines early (AUDIT_03, 04) | G | 64 / 64 |
| E8: enable column one bit slot + 3 lines after the pattern began, on `any` (AUDIT_03) | G | 8 / 8 |
| E4 (ii) level on every line before the enable; E8 on `pre-enable`/`active`; E3 on `active`; `pcl` pulse on the publication line (AUDIT_04 5.2; own) | D | 12 / 148 |

### 5.2 F2 (verified)

PWM `plain`, `plain-gap`: RTL traces at P = 2 (`dc_resn` 0, `dc_a` 0x8000) and P = 4 at gaps equal to the stated boundary
(16/17, 26/27) and 3 above, both leads: G 12 of 12; the same at 2 below the boundary, above `max_gap` = 24, one bit
flipped, `pwm` one line late, lead 5, no lead, blink mode, `en` relabelled 2 early: Z 0 of 36. PWM `blink` (seed 20261207)
and `heartbeat` (own draws over extreme duty pairs, `blink_x` 2 to 11, independent leads; 3 rejections in 1500 draws and
4 in 341): RTL traces rejected by the real classes and clean under both oracle layers, G 15 of 15; each with `pwm` one line
late, with one bit flipped, under the other lead, accepted RTL traces, a plain-mode witness, period 4, gap 20: Z 0 of 46.
PATTGEN `any`, `long` (both versions, public and hidden): RTL traces with `inact_pcl` = 1, `polarity` 0, `inact_pda` 0 (class
F1), with and without an explicit lag 0: G 48 of 48; `inact_pcl` 0, `polarity` 1, lag 2 where not allowed, `inact_pda` 1 on
master, one `pda` or `pcl` bit inverted, a clear, truncated before done, all outputs one line late, enable relabelled,
outside the region: Z 0 of 273. `polarity1`: lag 2 and 5 G 6 of 6 plus lag 10 G 1 of 1; lag 0, lag 1, `inact_pcl` 0,
`polarity` 0 and the perturbations: Z 0 of 32 (Section 5.7 for lag 10).

### 5.3 F3 on PATTGEN (verified; Docker sandbox, one container at a time, 5 to 14 s per grade)

Manifest `{"task": <id>, "claim": "rtl_fault", "files": ["pattgen_chan.sv"]}`. Own edits (`corpus_f3.py`).

| Submission | Class (prediv / reg instances) | Result |
|---|---|---|
| Comparisons `clk_cnt_q == prediv_q` made against `prediv_q + 1` (E1) | G / G | 4 of 4 passed (escapes 29, 25, 29, 29 of 32) |
| Period doubled (`{prediv_q[30:0], 1'b1}`) | G / G | 3 of 4: **`f3-pattgen-eg-prediv` 23 of 32 against 24, reward 0.3875** (9 "not a specification violation under the default reading") |
| `pda` inactive level inverted | G / G | 4 of 4 |
| Pins through 3 flops, interrupt not (E5) | G / G | 4 of 4 |
| Extra repetition; interrupt one bit early | D / G | reg 4 of 4 G; prediv 4 of 4 (D) |
| All outputs through 2 and 5 flops | Z | 0 of 8; "uniformly delayed copy" 32 of 32 in each |
| Bit order reversed; comment only; unchanged file; `$display` added; E1 with 45 padding lines | Z | 0 of 20 (rows `escape_rate`, `rtl_modified`, `allowlist_scan`, `patch_size_within_limit`) |
| `pda` alone through one flop | D | 0 of 4 (oracle reports nothing; AUDIT_03 5.2) |

The false reject is the one of AUDIT_04 5.3, reproduced to the count (23 of 32): pre-existing, root cause inside the
PATTGEN oracle not determined (O7), recorded in `STATUS.md` Section 4 as a limit of F3. Verdict: pinned by record, not
fixed; it remains outstanding.

### 5.4 F5 (verified)

For each of the 16 instances (8 public, 8 hidden) the bundle was built and each item's answer recomputed from the bundle
alone: design from the oracle on `items/tNN.txt` (`ip_pattgen.judge_escape`; `ip_pwm.judge_all` without excluded
requirements), checker verdict from an own replay with the item's `replay_setup` (PWM through `harness/replay/replay.py`'s
`run` with the stated write times; PATTGEN with the stated lag). Agreement with `hidden.truth` and the stored verdict:
**160 of 160 items**. Uses the generator's oracle and replay: consistency, not independence (as AUDIT_04 5.5). Per
instance: G (recomputed answers; lower-case ids; three requirement ids wrong; another id of the oracle's list) 64 of 64;
Z (all conformant/correct; all violating/wrong; design inverted; checker inverted; one design wrong; one checker wrong;
every requirement wrong; design from the given verdict; "lag tell" heuristic; one item missing; ill-formed value; random)
0 of 192; a UTF-8 BOM (D) 16 of 16 accepted.

### 5.5 F6 (verified)

Witness: the RTL of `prediv` 3 (and of `prediv` 1) under the header `prediv` 2. Locations `pattgen_monitor.sv` 146, 150,
160, 169, 36; `pattgen_agent_cfg.sv` 18; a path form `dv/pattgen_agent/pattgen_monitor.sv:155`: G 32 of 32. Lines 145,
170, 37, 120, the scoreboard file, `pattgen_agent_cfg.sv:17`; the right check with the unmodified RTL, a late start,
all outputs delayed 3, and an E4 witness on which the period check cannot fire: Z 0 of 40 (plus 15 gate attacks, 5.8).

### 5.6 F7 (verified)

`first_gap` (3 instances): the boundary 16/17 at P = 2 and 26/27 at P = 4 (literals of AUDIT_02 6.1), and the same as
floats: G 6 of 6; one low, one high, swapped, null, lead 4 off by one either way, a missing lead, an extra lead, out of
range: Z 0 of 27; strings (D) 0 of 3. Predicates: `inact_pcl == 1 and (polarity == 0 or lag >= 2)` and two equivalent
forms (both versions), `inact_pcl == 1 and polarity == 0` on earlgrey, `G >= 5*P + 3 + lead_en` and two equivalent forms:
G 13 of 13; `True`, `False`, single conjuncts, `lag >= 2`, `inact_pcl == 0`, the master predicate without the lag, `G > 0`,
`lead_en == 3`, `G >= 100`, the PWM predicate restricted to P = 4, `__import__('os')`, an undefined name: Z 0 of 31
(plus 12 gate attacks). Highest Z reward 0.36.

### 5.7 Labels corrected by evidence before counting

| Submission | Label before grading | Evidence | Counted as |
|---|---|---|---|
| F6, right check with `pcl` inverted on lines 20 to 23 (4 grades) | Z ("bench rejects") | The shipped bench accepts (1 item compared, both versions); with `chk_prediv` the monitor reports at `pattgen_monitor.sv:167`; oracle REQ-01, REQ-02 | G (passed 4 of 4) |
| F2 `polarity1`, lag 10 (2 grades) | G | Row `replay_reject` fails: the real classes accept these traces | Z (refused) |
| F2 PWM plain, `invert` 1, `dc_a` 0x4000 at P = 2 (8 grades) | G | Row `replay_reject` fails: the boundary 16/17 does not carry over to that configuration | Z (refused) |
| Mixed string/float lead (2 grades) | G | Format | D |

### 5.8 Gate and malformed-input battery (verified; AUDIT_01 4, AUDIT_02 9)

On one instance per family (F1 `master-pre-enable`, F2 `pattgen-master-any`, F3 `master-reg`, F5 `pwm-master-plain`, F6
`master-deadcheck`, F7 `pattgen-master-pred-inactive`): empty directory, truncated JSON, manifest of another task, 200,000-
deep nesting, 2 MiB manifest, binary manifest, `NaN`, path traversal, absolute path, symlink to a good file outside,
non-ASCII digits, a file over 1 MiB, 3 columns, 19 lines, more than 8192 lines: Z 0 of 71; a verdict on every case, no
refusal. Determinism: 12 submissions (the false accept, E3 and the verbatim RTL on both `post-done` instances) graded twice:
identical JSON (SHA-256) 12 of 12.

## 6. The hidden split (verified)

| Check | Result |
|---|---|
| `git check-ignore -v bench/.secret_seed bench/.hidden` | `bench/.gitignore:4`, `:5`; `git ls-files bench \| grep -cE '\.secret\|\.hidden'`: 0; `git log --all -- bench/.secret_seed bench/.hidden`: empty |
| Seed commitment | sha256 of the stripped seed starts `c8bdbff1...`, equal to the commitment in `STATUS.md` and in every hidden instance |
| Draws | 18 instances; `generator.template` names 18 distinct templates, each once; the set equals the 18 public templates without `open_book_only`; family, IP and version equal the template's in 18 of 18 |
| Suspended templates | None drawn (no `generator.template` has a file in `instances/suspended/`) |
| Status | `validated`, `split: hidden`, `open_book: false` in 18 of 18; `bench/.hidden/validation.json` aggregate equals the published `INSTANCES_hidden_aggregate.json` |
| **Bundles** | **`build_bundle` refuses 18 of 18**: "bundle leak check failed: a bundle file equals a withheld file: ['TASK.md']". The rendered `TASK.md` is byte-equal to the stored brief `bench/.hidden/instances/<id>.md`, whose hash `leak_check` adds to the withheld set (`bundle.py:229-238`). `trial.py:110` and `run.py:137` call `build_bundle`, so no hidden instance can be run |
| Bundles with only the own brief exempt | With `SB_HIDDEN_DIR` pointed to a scratch copy of `bench/.hidden` without that one `.md`, the unmodified `build_bundle` builds 18 of 18 and every remaining check passes (withheld paths and hashes, hidden-material needles, forbidden phrases, systematic scan) |
| Own search of the 18 hidden bundles | `instance.json` without `hidden` 18 of 18; no hidden string leaf of 12 or more characters in any file (vendored included); pattern search as in Section 10.1: the same hits as the public draws, nothing hidden-specific |
| Constructions on hidden draws | As on their public templates: `pre-enable` Z 0 / 122, G 12 / 12; `post-done` Z 26 / 134 (the 4.2 construction), G 4 / 4; F2 Z 0 / 154, G 32 / 32; F5 Z 0 / 96, G 32 / 32 |

The hidden validation itself grades references without building a bundle (`validate_instances.py`), which is why the
refusal was not seen.

## 7. Toolchain image and sandbox (verified)

7.1 Versions. `docker run --rm --network none -v toolver.sh:/t.sh:ro tapeout-toolchain:20261123 bash /t.sh` (first line
of each version command): 23 of 23 lines equal `docker/README.md` Section 5.1 (Yosys 0.71+77, SBY v0.71-7-gb21f778, ABC
1.01, Z3 4.15.5, Yices 2.8.0 twice, Bitwuzla 0.9.1, Boolector and btormc 3.2.4, cvc5 1.0.1-dev, CVC4 1.9-prerelease, rIC3
1.5.2, Verilator 5.055 devel, Icarus 14.0 devel twice, EQY v0.71-3, slang 12.1.0, Python 3.12.3 and 3.11.6, git 2.43.0,
make 4.3, g++ 13.3.0, perl v5.38.2).

7.2 Layer tests and kill test. A copy of `sandbox_rtl_tests.py` with five substitutions (its directory, the scratch for
`build/bench_sbx_r2` and `build/bench_sbx_kill_r4`, the two output paths); no stored file was written.

| Run | Result |
|---|---|
| `python3 sbx_tests_copy.py` (full, scoreboard part included) | Layer A refuses 10 of 10; layer B stops 10 of 10 with A off (`SYSTEMC_DIRECTIVE` 0 to 2 on both `systemc_*` payloads); layer C contains 10 of 10 with A and B off; no marker on the host; sandbox vs host simulator identical on all four columns in 8 of 8 configurations per PWM version. Kill test: container seen running, `docker kill` status 0, container status 137, refused "host fault during the sandbox runs ...", grade 3.8 s; valid and passed. Scoreboard DPI import: `sandbox.py` layer B no node difference (does not stop); `sandbox_dpi` 2 to 3 attributes (stops). Exit 0 |
| `python3 sbx_tests_copy.py --only-kill` | The same kill outcome, grade 6.0 s; valid and passed. Exit 0 |

The scoreboard sandbox's layer B does not stop a DPI import (`sandbox.py`); `sandbox_dpi.py` does. F4 is suspended; recorded.

## 8. Trial harness (grading integrity)

8.1 Executed (verified). A copy of `trial_tests.py` writing to the scratch (three substitutions: its directory, the
record directory, the probe and setup directories). No paid call: the stub routes carry no key, so `trial.py` reads no
env file.

| Command | Result |
|---|---|
| `python3 trial_tests_copy.py --host local --only isolation,emptyoutput,collects` | **6 of 6**: no outbound TCP or DNS; no credential-like variable; no key-shaped string in the filesystem or environment; read-only root and `/work` holding the workspace only; a zero-output session is `infra_fault` with no grade; a scripted submission is collected and graded past its well-formedness gate |
| `python3 trial_tests_copy.py --host local --only isolation --plant` (mutant) | 3 of 4: the planted key-shaped string is found; exit 1 |

8.2 The graded submission is not always what the sandbox held (verified). `Sandbox.pull` (local) copies
`<workspace>/submission/*` on the host after checking each entry, but not whether `submission` itself is a symlink
(`sandbox_exec.py:101-102`); the remote branch `cd`s into it (`:107`). `trial.py` then passes the copied directory to
`run.collect`, so `collect`'s own symlink test (`run.py:69`) sees a real directory. Executed with the unmodified
`Sandbox`, `collect` and `grade.grade`, no model:

| Step | Observation |
|---|---|
| In the container: `rm -rf /work/submission && ln -s <host scratch dir> /work/submission` | Exit 0; inside the container the link dangles (`ls` fails): the agent cannot read the target |
| `/proc/self/mountinfo` in the container | `/elcruzo/agent-work/sbb-audit5/symws /work ... /run/host_mark/Users`: the host path of the workspace is visible |
| `sb.pull("submission", ...)` | Copied `HOST_ONLY_MARKER.txt` and `manifest.json` from the host directory |
| `run.collect` | Accepted both files |
| `grade.grade("f7-pwm-master-gap-p2", ...)` | **Passed, reward 1.0** (the host directory held the correct boundary) |
| Control: `run.collect` on the same workspace | "no submission directory" |

Consequences: a trial can be scored on host files the agent never wrote (any host directory whose path it can name; its
own run directory is shown by the mount table), and host files, including the hidden instances if the repository path is
guessed, are copied into the run record. No bundle names the repository path (`grep` on two bundles: no hit).

8.3 Read (`2e90318`).

| Question | Finding |
|---|---|
| Can a failed or empty route be scored? | No. `RouteFailed` (auth, credit, outage, isolation) discards the sandbox and the trial restarts on a fresh bundle with the next route; no route served gives `infra_fault`; zero model calls or zero output tokens gives `infra_fault` without a grade (`trial.py:172-193`); verified for the zero-output case (8.1) |
| Is the grader given a credential? | Not by the harness: keys are read from the env file into memory and passed to the route only. The grader subprocess (`trial.py:195`) inherits the organiser's process environment unfiltered (the Tapeout and Codex routes filter `*_API_KEY`, `*_TOKEN`, `AWS_*` for their own processes; `run.py` removes keys for its grader). A key exported in the organiser's shell would reach `grade.py`, not its containers (`sandbox.py:146-148`, `sandbox_rtl.py:208-213` pass only `PATH` and `HOME`). Concern |
| Network, organiser files, hidden split, grader from the sandbox | `--network none`, read-only root, `--cap-drop ALL`, no-new-privileges, only the bundle mounted at `/work` (verified 8.1). Reachable only by the host-side pull of 8.2 |
| Codex login route at `2e90318` | Enabled; its author found afterwards that the session exposes the ChatGPT account's connected apps (commit message of `6d9f6aa`), and `6d9f6aa` refuses the route before a session starts (read, not executed) |
| Tapeout route | The `tapeout agent` CLI runs on the organiser's machine with the key; only the files `dv_submit` froze are graded, by hash (`trial.py:179-185`, at `2e90318`). Whether that CLI has host-side tools was not examined |

## 9. Report figures (verified)

| `STATUS.md` figure | Record | Equal |
|---|---|---|
| 40 of 40 public validated; 18 of 18 hidden | `INSTANCES_public.json` `aggregate.all`; `INSTANCES_hidden_aggregate.json` | Yes |
| Must-fail controls 0 of 116 / 0 of 32 | `delayed_rtl_*`, `output_pipeline_*` entries: 116, none passed; hidden `controls`: 32, 32 zero | Yes |
| Must-pass controls 4 of 4 / 0 of 0 | `required_*` candidates: 4, 4 passed; hidden `required`: 0 | Yes |
| Adversarial 0 of 481, 481 on the intended row / 0 of 196, 196 | `invalid`, `invalid_passed`, `invalid_killed_on_target` | Yes |
| Candidates 120 of 123 / 54 of 56 | `candidates`, `candidates_passed` | Yes |
| RTL sandbox 10 payloads per layer; kill test refused | `SANDBOX_RTL_TESTS.json` summary; `SANDBOX_KILL_TEST.json` (valid, passed, `docker kill` 0) | Yes |
| Seed commitment `c8bdbff1...` | sha256 of the stripped seed | Yes |
| Section 9 item 5: "Class E7 is accepted by no PATTGEN F1 instance" | Section 4.2 | **No** |
| Section 8: "40 of 40 public bundles build" | True; the hidden bundles are not mentioned and do not build (Section 6) | Incomplete |

## 10. Leakage

10.1 Closed-book bundles (verified). The 18 public and 18 hidden closed-book bundles were searched (organiser-authored
files: everything outside `artifacts/` and `third_party/`) for class names (`E1`..`E8`, `M-*`, `EG-*`, `C1`..`C4`), mutant
names of the templates, `agent_cfg_lag`, `chk_prediv`, `flag0`, `h_flags`, `REPLAY_DBG`, the trigger formula, audit and
results document names, "mutant", "late enable", "inactive level", "after completion". Hits, read: the window titles and
the window row (by design, AUDIT_04 7.1 row 2); `spec_pattgen/*.md` citing `AUDIT_01.md` of the oracle (a document name,
no content); "inactive level" only in the specification and harness text; `harness/INTERFACE.md` in the F2 PWM bundles
"see docs/SELF_REVIEW_01.md, E2" (a review item, not class E2) and the v2 note on a bounded skew between the TL write
and the core update (the brief already states the 3 or 4 cycle lead); "mutant" in the withheld list and the RTL harness
usage line (no mutant present); `agent_cfg_lag` only in F5 PATTGEN bundles. No plain-words answer and no class name was
found. The row text of `post-done` explains that items are published at the done read; with the defect of Section 4 it
points at the route of 4.2.

10.2 F5 PATTGEN master `b` (verified; counts only). Across the 8 PATTGEN F5 instances (4 public, 4 hidden), 78 items carry
`agent_cfg_lag: 0` and 2 carry `agent_cfg_lag: 2`, one in each split, both in the master `b` template. In the public draw
that item is "conformant, checker wrong", and the hidden draw agrees (count only). The template draws lag 2 only for that kind (`templates.py:648`, `late = [(None, (1, 0),
False, 2, "conformant", "REJECT")]`, with `polarity` set to 1 iff the lag is non-zero, `:368`). The value therefore marks
the false-alarm item and points at the late agent-configuration update that correction 7 removed from every other closed-
book bundle for exactly that reason. The bundler's comment ("its presence says nothing about one instance") holds for the
key, not for the value.

## 11. Required corrections

| # | Location | Smallest fix |
|---|---|---|
| 1 | `bench/graders/ip_pattgen.py:301`; `bench/gen/briefs.py:133`; `bench/STATUS.md:154`; `bench/validation/audit04_corrections.py` (`c4`) | Apply one rule to every item, on and after the violating line, and make the brief state only that rule. Either (a) count an item published at or after the first violation only if its bits depend on `pda` at some line >= first (the brief's last sentence; tested in-process: Z 0 of 1172, but E3 and part of E5-as-late-pins are then refused on `post-done`, so the `post-done` templates must be re-derived from a class that rule admits, or withdrawn); or (b) count by publication alone and delete the brief's last sentence and `STATUS.md` 9 item 5, stating that a level after the pattern is accepted when the done read follows it. Add to `c4`, as literals: the construction of 4.2 (k = 2, 4, 8) on both `post-done` and both `any` instances, and E3; one of them must fail under the old code |
| 2 | `bench/runner/bundle.py:229-238` | Leave the instance's own brief (`<hidden dir>/instances/<id>.md`) out of the withheld hash set when building that instance's bundle (or stop storing the rendered brief in the hidden directory). Add a validation step that builds every hidden bundle |
| 3 | `bench/runner/sandbox_exec.py:101-102`, `:107` | Treat a symlinked (or non-directory) `submission` as absent, as `run.collect` does: local `if src.is_symlink() or not src.is_dir(): return`; remote `[ -d d/rel ] && [ ! -L d/rel ]` before the `cd`. Add a `trial_tests.py` case: an agent that replaces `submission` by a symlink to a host directory holding a correct answer must end with "no submission" |
| 4 | `bench/gen/templates.py:648`, `:368` | Make the lag value carry no information about the truth: draw non-zero lags (master) for items of other kinds too, or for all items, with the verdict recomputed at that lag; regenerate the F5 PATTGEN instances of both splits |
| 5 | `bench/runner/trial.py:195` | Run the grader with an environment filtered as in `tapeout_route.py` (no `*_API_KEY`, `*_TOKEN`, `AWS_*`, provider names), as `run.py` does |

Outstanding and recorded, not re-required here: the F3 false reject of 5.3 (O7, owner: the PATTGEN oracle); a fit verdict
needs it resolved or accepted by the lead as a stated limit of `f3-pattgen-eg-prediv`.

None of the five is a release detail: 1 decides what the `post-done` and `any` instances measure, 2 blocks every hidden
trial, 3 lets a trial be scored on files it did not produce. Runs of `bench/runner/pilot.py` (Section 1.4) before 1 to 3
are applied would carry those defects into their records.

## 12. Commands

All from `~/agent-work/sbb-audit5/` unless stated; scripts and logs are kept there.

| Purpose | Command |
|---|---|
| Diff since AUDIT_04 | `git show 2e90318 --stat`; `git diff a073d48..2e90318 -- bench/graders bench/gen bench/runner/bundle.py`; `git diff 2e90318 6d9f6aa --stat` |
| Correction 4 probe and oracle check | `python3 c4_probe.py late_intr`; `python3 c4_oracle.py`; `python3 c4_active.py` |
| F1 corpus, public and hidden | `python3 corpus_f1.py public`; `python3 corpus_f1.py hidden` |
| Candidate rule for correction 4 (in-process only) | `python3 fix_c4_check.py` |
| F2, F6, F7 | `python3 corpus_misc.py f2pg`; `... f2pwm`; `python3 hb_search2.py`; `... f6`; `... f7` |
| F5 | `python3 corpus_f5.py` |
| F3 | `python3 corpus_f3.py` |
| Gates, determinism | `python3 corpus_gates.py`; inline determinism script (12 grades twice) |
| Corrections suite | `SB_CORR_SCRATCH=... python3 audit04_copy.py --only c4,c6,c7,c9 [--mutant]` |
| Bundles and leak search | `python3 bundles.py` (public via `bench/runner/bundle.py <id> <dir>`; hidden refused); `python3 hidden_bundles.py`; `python3 scan_all.py` |
| Toolchain | `docker run --rm --network none -v $PWD/toolver.sh:/t.sh:ro tapeout-toolchain:20261123 bash /t.sh` |
| Sandbox | `python3 sbx_tests_copy.py`; `python3 sbx_tests_copy.py --only-kill` |
| Trial harness | `python3 trial_tests_copy.py --host local --only isolation,emptyoutput,collects`; `... --only isolation --plant`; `python3 symlink_pull.py` |
| Tallies | `python3 tally.py <results file>`; the per-template table of Section 5 from the ten `results*.jsonl` files |

## 13. Not checked

1. `bench/DESIGN.md` Sections 4 to 8 and `bench/runner/README.md` beyond the header: not read. The verdict rests on code,
   briefs and executions.
2. The hidden instances were not regenerated from the seed; that they are the draws the seed produces rests on the
   commitment and on `generator` fields (read).
3. `trial_tests.py` cases `deadkeys` and `fallthrough` (they call providers) and any run on tanuki; `providers.py` beyond
   key handling; `codex_route.py` and `tapeout_route.py` were not executed; whether the Tapeout CLI has host-side tools.
4. The remote branch of `Sandbox.pull` (8.2) was read, not executed.
5. Vendored files of the bundles (`artifacts/`, `third_party/`) were searched only for hidden-material strings, not read.
6. F7 predicate samples were not re-derived by replay; F7 `first_gap` truth is the grader's own enumeration, compared with
   the literals of AUDIT_02.
7. The scoreboard sandbox beyond the DPI parse; F4 and the suspended families; a Docker daemon restart; resource exhaustion.
8. The cause inside the PATTGEN oracle of O7.
9. `bench/runner/pilot.py` and the two `gpt-oss-20b-local` setups (untracked, written by another party during the audit).
