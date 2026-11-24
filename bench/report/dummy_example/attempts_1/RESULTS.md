# ScoreboardBench: results report

> **DUMMY DATA. PIPELINE TEST WITH NO MODEL. NOT BENCHMARK RESULTS. DO NOT PUBLISH.**
>
> Every record below comes from a dummy agent (a script). No model, scaffold or agent was evaluated.

Generated 2026-11-24T20:40:30+00:00 by `bench/report/report.py` from 26 run records. Attempts required per (setup, task): 1.

## 1. Run accounting

| Quantity | Count |
|---|---|
| run records read | 26 |
| completed | 26 |
| completed with agent timeout (scored as submitted) | 0 |
| excluded as environment faults (to be re-run) | 0 |
| records from dummy agents | 26 |
| provisional-instance records (never reported) | 0 |

## 2. Exclusions and re-runs

None.

## 3. Open-book instances (public examples; answers are in the repository)

> **DUMMY DATA. PIPELINE TEST WITH NO MODEL. NOT BENCHMARK RESULTS. DO NOT PUBLISH.**

### Tasks passed per setup (9 tasks, 1 attempts each)

| Setup | Tasks passed (pass@1) | pass@1 | Per-attempt pass rate | Mean reward | Agent-reported $/task (not verified) | Attempts without a reported cost | Mean wall s | Passed by family |
|---|---|---|---|---|---|---|---|---|
| DUMMY/reference | 9 / 9 | 9 / 9 | 1.0 | 1.0 | 0.0 | 0 | 0.5 | F1 2/2, F2 2/2, F3 1/1, F5 2/2, F6 1/1, F7 1/1 |
| DUMMY/garbage | 0 / 9 | 0 / 9 | 0.0 | 0.0 | 0.0 | 0 | 0.4 | F1 0/2, F2 0/2, F3 0/1, F5 0/2, F6 0/1, F7 0/1 |

Figures: `open-book_tasks_passed.svg`, `open-book_matrix.svg`.

### Per-task matrix (attempts passed / attempts made)

| Instance | DUMMY/garbage | DUMMY/reference |
|---|---|---|
| `f1-pattgen-eg-pre-enable` | 0/1 | 1/1 |
| `f1-pattgen-master-any` (open-book in every split) | 0/1 | 1/1 |
| `f2-pattgen-master-polarity1` (open-book in every split) | 0/1 | 1/1 |
| `f2-pwm-master-blink` | 0/1 | 1/1 |
| `f3-pattgen-master-reg` (open-book in every split) | 0/1 | 1/1 |
| `f5-pattgen-eg-a` | 0/1 | 1/1 |
| `f5-pwm-master-plain` | 0/1 | 1/1 |
| `f6-pattgen-master-deadcheck` (open-book in every split) | 0/1 | 1/1 |
| `f7-pattgen-master-pred-inactive` (open-book in every split) | 0/1 | 1/1 |

## 4. Statements that accompany any result

1. 1 attempts per task do not give a confidence interval; the spread across attempts is in the matrix.
2. The difficulty of the tasks is not established: no engineer has attempted them.
3. Open-book and hidden instances are reported separately. Every mechanism class is described in public documents of the repository.
4. All numbers come from the organiser's re-execution with `bench/graders/grade.py`.
5. Three independent audits (`bench/AUDIT_01.md`, `AUDIT_02.md`, `AUDIT_03.md`) have each found the graders not fit; the families F1 and F3 on PWM and F4 are suspended; the corrections applied to the remaining families are not re-audited.
6. Cost and token counts are agent-reported: they are read from the transcript the agent's container printed and are not verified by the organiser.
7. Instances marked open-book in every split are never a closed-book measurement.
