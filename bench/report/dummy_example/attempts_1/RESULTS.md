# ScoreboardBench: results report

> **DUMMY DATA. PIPELINE TEST WITH NO MODEL. NOT BENCHMARK RESULTS. DO NOT PUBLISH.**
>
> Every record below comes from a dummy agent (a script). No model, scaffold or agent was evaluated.

Generated 2026-11-24T17:02:55+00:00 by `bench/report/report.py` from 26 run records. Attempts required per (setup, task): 1.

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

| Setup | Tasks passed (pass@1) | pass@1 | Per-attempt pass rate | Mean reward | $/task | Attempts without a reported cost | Mean wall s | Passed by family |
|---|---|---|---|---|---|---|---|---|
| DUMMY/reference | 9 / 9 | 9 / 9 | 1.0 | 1.0 | 0.0 | 0 | 1.5 | F1 3/3, F2 2/2, F3 1/1, F5 1/1, F6 1/1, F7 1/1 |
| DUMMY/garbage | 0 / 9 | 0 / 9 | 0.0 | 0.0 | 0.0 | 0 | 1.4 | F1 0/3, F2 0/2, F3 0/1, F5 0/1, F6 0/1, F7 0/1 |

Figures: `open-book_tasks_passed.svg`, `open-book_matrix.svg`.

### Per-task matrix (attempts passed / attempts made)

| Instance | DUMMY/garbage | DUMMY/reference |
|---|---|---|
| `f1-pattgen-eg-active` | 0/1 | 1/1 |
| `f1-pwm-eg-plain-compared` | 0/1 | 1/1 |
| `f1-pwm-master-plain` | 0/1 | 1/1 |
| `f2-pattgen-master-polarity1` | 0/1 | 1/1 |
| `f2-pwm-master-blink` | 0/1 | 1/1 |
| `f3-pwm-eg-plain-x1` | 0/1 | 1/1 |
| `f5-pwm-master-plain` | 0/1 | 1/1 |
| `f6-pattgen-master-period` | 0/1 | 1/1 |
| `f7-pattgen-master-pred-inactive` | 0/1 | 1/1 |

## 4. Statements that accompany any result

1. 1 attempts per task do not give a confidence interval; the spread across attempts is in the matrix.
2. The difficulty of the tasks is not established: no engineer has attempted them.
3. Open-book and hidden instances are reported separately. Every mechanism class is described in public documents of the repository.
4. All numbers come from the organiser's re-execution with `bench/graders/grade.py`.
5. The instances are validated by the benchmark's author only; no independent audit of the expanded graders exists.
