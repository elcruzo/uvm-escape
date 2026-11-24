# ScoreboardBench: results report

> **DUMMY DATA. PIPELINE TEST WITH NO MODEL. NOT BENCHMARK RESULTS. DO NOT PUBLISH.**
>
> Every record below comes from a dummy agent (a script). No model, scaffold or agent was evaluated.

Generated 2026-11-24T20:40:30+00:00 by `bench/report/report.py` from 26 run records. Attempts required per (setup, task): 3.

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

**No leaderboard is printed.** 14 (setup, task) pairs have fewer than 3 completed attempts. A ranking from incomplete attempts is not a result.

| Setup | Instance | Completed attempts | Required |
|---|---|---|---|
| DUMMY/garbage | `f2-pattgen-master-polarity1` | 1 | 3 |
| DUMMY/garbage | `f2-pwm-master-blink` | 1 | 3 |
| DUMMY/garbage | `f3-pattgen-master-reg` | 1 | 3 |
| DUMMY/garbage | `f5-pattgen-eg-a` | 1 | 3 |
| DUMMY/garbage | `f5-pwm-master-plain` | 1 | 3 |
| DUMMY/garbage | `f6-pattgen-master-deadcheck` | 1 | 3 |
| DUMMY/garbage | `f7-pattgen-master-pred-inactive` | 1 | 3 |
| DUMMY/reference | `f2-pattgen-master-polarity1` | 1 | 3 |
| DUMMY/reference | `f2-pwm-master-blink` | 1 | 3 |
| DUMMY/reference | `f3-pattgen-master-reg` | 1 | 3 |
| DUMMY/reference | `f5-pattgen-eg-a` | 1 | 3 |
| DUMMY/reference | `f5-pwm-master-plain` | 1 | 3 |
| DUMMY/reference | `f6-pattgen-master-deadcheck` | 1 | 3 |
| DUMMY/reference | `f7-pattgen-master-pred-inactive` | 1 | 3 |

## 4. Statements that accompany any result

1. 3 attempts per task do not give a confidence interval; the spread across attempts is in the matrix.
2. The difficulty of the tasks is not established: no engineer has attempted them.
3. Open-book and hidden instances are reported separately. Every mechanism class is described in public documents of the repository.
4. All numbers come from the organiser's re-execution with `bench/graders/grade.py`.
5. Three independent audits (`bench/AUDIT_01.md`, `AUDIT_02.md`, `AUDIT_03.md`) have each found the graders not fit; the families F1 and F3 on PWM and F4 are suspended; the corrections applied to the remaining families are not re-audited.
6. Cost and token counts are agent-reported: they are read from the transcript the agent's container printed and are not verified by the organiser.
7. Instances marked open-book in every split are never a closed-book measurement.
