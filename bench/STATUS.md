# EscapeBench v0: status

Date: 2026-11-23. Repository commit at the time of writing: `8cb7891`, with `bench/` and `paper/`
uncommitted.

## 1. Summary

| Item | State |
|---|---|
| Tasks specified | 6 (`bench/tasks/`) |
| Tasks whose grader is validated on constructed submissions | 6 of 6 (`bench/VALIDATION.md`) |
| Validation submissions | 17: 6 known-good (all pass), 11 known-bad (all fail) |
| **Agents run on the benchmark** | **None. No model, scaffold or agent has attempted any task.** |
| Results per setup, cost per task | None exist |
| Engineers who attempted a task | None. No human baseline exists. |
| Independent audit of the grader | None |
| Hidden acceptance sets | None |
| Release | None. v0 is a design with validated graders, not a released benchmark. |

## 2. Files

| File | Content | State |
|---|---|---|
| `bench/DESIGN.md` | Families, levels, inputs, submission format, grading, reward, anti-gaming rules, contamination, reporting, cost, human baseline plan, non-claims | Written |
| `bench/tasks/*.md` | Six task specifications with machine-readable front matter | Written; read by the grader |
| `bench/graders/grade.py` | Single entry point `grade.py <task-id> <submission-dir>`; Python standard library; calls `harness/replay/replay.py`, `spec/pwm_spec_model.py`, `rtl_harness/run_rtl.py` | Written; validated as in `bench/VALIDATION.md` |
| `bench/validation/make_submissions.py` | Builds the 17 validation submissions from repository files | Written; deterministic |
| `bench/validation/run_validation.py` | Grades all 17 and checks the expected outcome | Written; exit status 0 on 2026-11-23 |
| `bench/validation/<task-id>/<name>/` | The submissions | Organiser-side; contain solutions |
| `bench/validation/outputs/*.json` | Grader output per submission | Recorded |
| `bench/VALIDATION.md` | Commands and outputs | Written |
| `bench/NAMING.md` | Name decision (ScoreboardBench), the rejected working title and alternatives | Written; GitHub repository search run for the chosen name only |
| `bench/.work/` | Replay binaries built for repair submissions | Generated; not versioned |

## 3. Tasks

| Id | Family | Checker | Known-good passes | Known-bad fail |
|---|---|---|---|---|
| `pwm-eg-escape-l1` | Escape | PWM `earlgrey_1.0.0` | Yes | 2 of 2 |
| `pwm-eg-escape-l3` | Escape, at least 8 compared items | PWM `earlgrey_1.0.0` | Yes | 1 of 1 |
| `pwm-master-false-alarm-l2` | False alarm, RTL-reproduced, physical skew | PWM master | Yes | 3 of 3 |
| `pwm-master-false-alarm-l2r` | The same with gap at most 24 | PWM master | Yes | 1 of 1 |
| `pwm-master-repair-l4` | Repair | PWM master | Yes | 2 of 2 |
| `pwm-master-bound-l5` | Bounded claim | PWM master | Yes | 2 of 2 |

## 4. Known defects and limits of v0

1. All six tasks are public-answer tasks: the mechanisms, thresholds and worked submissions are
   in this repository (`bench/DESIGN.md`, Section 9).
2. One IP, one channel, a replay environment in place of the OpenTitan bench.
3. The grader runs on the reference workstation (macOS, arm64). It has not been run in the
   container image, and the image is `linux/arm64` only.
4. The replay engine depends on `third_party/uvm/` and `third_party/regtool-venv/`, which
   `scripts/setup.sh` does not create (`AGENTS.md`, Section 4). A third party cannot yet rebuild
   the grader from a clean clone.
5. No task has a paired control whose correct answer is "none" (`bench/DESIGN.md`, Section 15,
   item 6), other than the bound task.
6. The earlgrey tasks rest on an oracle written from the master documentation and not
   calibrated against the earlgrey RTL (`bench/VALIDATION.md`, Section 9).
7. The oracle in use (revision 2) has no recorded independent audit; the audit on file examined
   revision 1 (`spec/AUDIT_01.md`).
8. Name: the benchmark is named ScoreboardBench (decided 2026-11-23, `bench/NAMING.md`). The former
   working title "EscapeBench", which collides with an existing LLM benchmark, still occurs in
   the headings and prose of `bench/` and in the prefix `EB_`; files and task identifiers are not
   renamed.
9. The repair gate against forbidden constructs is a textual check.
10. No false-reject rate of any grader has been measured: one known-good submission per task.

## 5. Requirements for a v0.1 release

A release is a set of tasks, a frozen grader, an agent-facing container, and results for a
stated list of setups. Each item below is open.

### 5.1 Infrastructure

1. Run `bench/validation/run_validation.py` inside the container image and record the output.
2. Make the replay engine reproducible from `scripts/setup.sh` (item 4 of Section 4).
3. Build the agent-facing container: the image plus exactly the `inputs` of each task, with the
   `withheld` paths absent; a check that fails the build if a withheld path is present.
4. An x86-64 image, or a statement that the release is `linux/arm64` only.
5. Freeze the grader and the task files under a tag; record the SymbiYosys commit and all tool
   versions.
6. Sandbox for grading repair submissions (no network, read-only repository, resource limits).
7. A trial runner with recorded run identifiers, wall-clock and spend limits, and the rule for
   re-running environment faults.

### 5.2 Grader qualification

1. Independent audit of `grade.py`, by a party that did not write it.
2. For each task: at least three independently produced valid submissions, to measure false
   rejection; a mutation check of each grader row (remove the row's defect from a bad
   submission and confirm the row flips).
3. Independent audit of oracle revision 2. Re-run of E01 on revision 2.
4. Triage of the earlgrey RTL observation (`bench/VALIDATION.md`, Section 9), or removal of the
   earlgrey tasks.

### 5.3 Tasks

1. A decision on the number of tasks. Six tasks on one IP are a pilot.
2. Paired controls: for each witness task, a task of the same form whose correct answer is that
   no witness exists within the bound, graded by an organiser-side bounded model checking run
   with a recorded unreached cover.
3. Tasks whose answers are not public: findings produced and withheld until after evaluation.
   This requires the planned campaign on further checkers (PATTGEN, SPI Host, CSRNG;
   `docs/TARGET_SURVEY.md`). The campaign has not been run.
4. A hidden acceptance set for each repair task (`EB_HIDDEN_SET`).
5. Canary strings in every task and validation file.
6. A master-checker escape task and a mutant-based (realised escape) task, each after a
   replay-confirmed and audited example exists (`bench/DESIGN.md`, Section 4.4).

### 5.4 Evaluation

1. The list of setups (scaffold, model, effort), fixed before the first trial.
2. The per-model price table, fixed on the first day.
3. One attempt per setup per task, with every trial, re-run and exclusion recorded.
4. A human baseline: at least three engineers per task, timed (`bench/DESIGN.md`, Section 12).
5. A report in the form of `bench/DESIGN.md`, Section 10, including its mandatory statements.

### 5.5 Naming and licence

1. Name: decided, ScoreboardBench (`bench/NAMING.md`). Open: replacement of the former working
   title in the files of `bench/` and `paper/`; the checks listed as not run in `bench/NAMING.md`,
   Section 5.
2. A statement of the licence of the task files and validation material. The repository
   licence is Apache-2.0 (`LICENSE`).
