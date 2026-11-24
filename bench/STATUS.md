# ScoreboardBench v0: status

Date: 2026-11-23, second edition. Repository commit at the time of writing: `f4e916a`, with
`bench/` and `paper/` modified in the working tree.

## 1. Summary

**Not release-ready.** `bench/AUDIT_01.md` (an audit by a separate agent) found the first
graders **not fit**: two critical defects (a false pass on both earlgrey escape tasks; arbitrary
code execution through the repair task) and one minor one. This edition records the response.
No re-audit has been made.

| Item | State |
|---|---|
| Tasks specified | 6 (`bench/tasks/`) |
| Tasks active | 4: `pwm-master-false-alarm-l2`, `pwm-master-false-alarm-l2r`, `pwm-master-repair-l4`, `pwm-master-bound-l5` |
| Tasks **suspended** | 2: `pwm-eg-escape-l1`, `pwm-eg-escape-l3`. `grade.py` refuses to grade them. |
| **Agents run on the benchmark** | **None. No model, scaffold or agent has attempted any task.** |
| Results per setup, cost per task | None exist |
| Engineers who attempted a task | None. No human baseline exists. |
| Audit of the grader | One, of the first version: not fit. The revision is unaudited. |
| Hidden acceptance sets | None |
| Release | None |

## 2. Response to the audit

| Finding | Response | Evidence |
|---|---|---|
| F1 (critical). Unmodified earlgrey RTL output passed both earlgrey escape tasks. | Both tasks suspended (front matter `status: suspended`; refusal in `grade.py`; this file). Rule G0, baseline-clean, made binding for every escape task and implemented as the row `baseline_rtl_spec_clean`. The audit's four RTL-output submissions are permanent negative controls. | `bench/VALIDATION.md`, Section 3 |
| F2 (critical). A submitted scoreboard executed native code during grading. | The blacklist is replaced by `bench/graders/sandbox.py`: allow-list scan, syntax-tree check, container per build and per trace with no network, read-only filesystem and no organiser material, resource limits. Without the sandbox a repair is refused; `--unsafe-no-sandbox` is labelled UNSAFE. The audit's submissions are permanent negative controls. | `bench/DESIGN.md`, Section 7.2; `bench/VALIDATION.md`, Section 4 |
| F3 (minor). Traceback on a non-JSON `EB_HIDDEN_SET`. | The grader returns its JSON schema with a `notes` field on every failure; 33 malformed inputs and environments tested. | `bench/VALIDATION.md`, Section 5 |
| F4 (gap). False-reject rate unmeasured. | First measurement with several valid submissions per task and one mutant per required row, all written by the grader's author. It found and removed one false-reject defect. | `bench/VALIDATION.md`, Section 6 |

## 3. Tasks

| Id | Family | State | Reason or condition |
|---|---|---|---|
| `pwm-eg-escape-l1` | Escape | **Suspended** | The oracle is derived from the master documentation and is not calibrated against the earlgrey RTL; it reports 13 of 14 unperturbed earlgrey RTL traces. Reinstatement after the calibration is applied, with rule G0 and new valid submissions. The calibration was committed during this revision, with an audit (`docs/RESULTS_E05.md`, Section 3.1; `docs/AUDIT_E05.md`). It has not been applied to these tasks. |
| `pwm-eg-escape-l3` | Escape, at least 8 compared items | **Suspended** | The same. No valid submission is known under rule G0. |
| `pwm-master-false-alarm-l2` | False alarm | Active | |
| `pwm-master-false-alarm-l2r` | False alarm, gap at most 24 | Active | |
| `pwm-master-repair-l4` | Repair | Active, sandbox only | Graded only with Docker and the image `tapeout-toolchain:20261123` present. |
| `pwm-master-bound-l5` | Bounded claim | Active | |

## 4. What is validated and what is not

Stated in full in `bench/VALIDATION.md`, Section 10. In short:

| Validated on author-written submissions | Not validated |
|---|---|
| Each active grader passes its valid submissions and fails every mutant on the targeted row (`bench/VALIDATION.md`, Sections 2 and 6, which also list any submission that could not be run). | Any grader on a submission by another author. |
| The audit's F1 and F2 submissions fail, each for the stated reason. | The sandbox against an attacker with more than the audit's cases. |
| Each sandbox layer stops the inline-C submission with the earlier layers off. | The repair allow-list on legitimate repairs that need a new construct. |
| The grader never prints a traceback on the malformed inputs tried. | The earlgrey tasks; the whole set end to end in one container; grading time on an idle machine. |

## 5. Files

| File | Content |
|---|---|
| `bench/DESIGN.md` | Design, including rule G0 (Section 7.1) and the handling of submitted code (Section 7.2) |
| `bench/ROADMAP.md` | What v0.1 requires, in the audit's priority order |
| `bench/AUDIT_01.md` | The audit of the first graders (not edited by the grader's author) |
| `bench/tasks/*.md` | Six task files; front matter carries `status` |
| `bench/graders/grade.py` | Entry point; refuses suspended tasks; JSON on every failure |
| `bench/graders/sandbox.py` | The four layers for submitted SystemVerilog |
| `bench/validation/make_submissions.py` | 67 submissions: valid, mutant, control, bad |
| `bench/validation/run_validation.py` | Grades all and measures false rejects and mutation kills |
| `bench/validation/robustness.py` | Malformed inputs and environments |
| `bench/validation/sandbox_tests.py` | The sandbox layer by layer |
| `bench/validation/make_report.py` | Generates `bench/VALIDATION.md` from the outputs |
| `bench/validation/outputs/` | Grader outputs, `SELF_AUDIT.json`, `ROBUSTNESS.json`, `SANDBOX_TESTS.json` |
| `bench/NAMING.md` | The name and what keeps the old prefix |
| `bench/.work/` | Sandbox scratch and cached binaries; generated, not versioned |

## 6. Known defects and limits

1. All active tasks are public-answer tasks (`bench/DESIGN.md`, Section 9).
2. One IP, one channel, a replay environment in place of the OpenTitan bench.
3. The oracle in use (revision 2) is unaudited.
4. Every component, grader and audit was produced by AI agents under one lead. No verification
   engineer has reviewed any of it.
5. Families A, B and C run on the host; only family D runs in the container. The image is
   `linux/arm64` only and lacks `sv2v`.
6. A sandboxed repair grade needs a build of the UVM testbench that uses several GiB of memory.
   On the shared Docker VM used for validation (7.75 GiB, other jobs running) builds were killed
   by the memory limit more than once; the grader reports such a failure as an infrastructure
   error and does not score it.
7. The replay engine depends on `third_party/uvm/` and `third_party/regtool-venv/`, which
   `scripts/setup.sh` does not create.
8. Only `pwm-master-bound-l5` is a control whose answer includes "none below".
9. The reward gives up to 0.36 to a well-formed non-solution (`bench/DESIGN.md`, Section 6.5).
10. No canary strings; no hidden sets; no collision check of the name.

## 7. Requirements for a release

`bench/ROADMAP.md`.
