# ScoreboardBench: results report

> **DUMMY DATA. PIPELINE TEST WITH NO MODEL. NOT BENCHMARK RESULTS. DO NOT PUBLISH.**
>
> Every record below comes from a dummy agent (a script). No model, scaffold or agent was evaluated.

Generated 2026-11-24T13:27:17+00:00 by `bench/report/report.py` from 34 run records. Attempts required per (setup, task): 3.

## 1. Run accounting

| Quantity | Count |
|---|---|
| run records read | 34 |
| completed | 24 |
| completed with agent timeout (scored as submitted) | 0 |
| excluded as environment faults (to be re-run) | 10 |
| records from dummy agents | 34 |
| provisional-instance records (never reported) | 0 |

## 2. Exclusions and re-runs

| Run | Setup | Instance | Attempt | Reason |
|---|---|---|---|---|
| `20261124T130238Z-f2-pattgen-master-polarity1-DUMMY_reference-a1-69f8c2` | DUMMY/reference | `f2-pattgen-master-polarity1` | 1 | bundle not built: Refuse: bundle leak check failed: hidden material occurs in harness/replay_pattgen/batch.py |
| `20261124T130240Z-f2-pattgen-master-polarity1-DUMMY_reference-a2-9adf7c` | DUMMY/reference | `f2-pattgen-master-polarity1` | 2 | bundle not built: Refuse: bundle leak check failed: hidden material occurs in harness/replay_pattgen/batch.py |
| `20261124T130241Z-f2-pattgen-master-polarity1-DUMMY_reference-a3-f6e1f1` | DUMMY/reference | `f2-pattgen-master-polarity1` | 3 | bundle not built: Refuse: bundle leak check failed: hidden material occurs in harness/replay_pattgen/batch.py |
| `20261124T130242Z-f2-pattgen-master-polarity1-DUMMY_garbage-a1-4eeeaf` | DUMMY/garbage | `f2-pattgen-master-polarity1` | 1 | bundle not built: Refuse: bundle leak check failed: hidden material occurs in harness/replay_pattgen/batch.py |
| `20261124T130243Z-f2-pattgen-master-polarity1-DUMMY_garbage-a2-98a79c` | DUMMY/garbage | `f2-pattgen-master-polarity1` | 2 | bundle not built: Refuse: bundle leak check failed: hidden material occurs in harness/replay_pattgen/batch.py |
| `20261124T130244Z-f2-pattgen-master-polarity1-DUMMY_garbage-a3-fa6fdf` | DUMMY/garbage | `f2-pattgen-master-polarity1` | 3 | bundle not built: Refuse: bundle leak check failed: hidden material occurs in harness/replay_pattgen/batch.py |
| `20261124T130250Z-f2-pwm-master-plain-DUMMY_reference-a1-4c52d1` | DUMMY/reference | `f2-pwm-master-plain` | 1 | bundle not built: Refuse: bundle leak check failed: a bundle file equals a withheld file: ['artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv'] |
| `20261124T130251Z-f2-pwm-master-plain-DUMMY_garbage-a1-bfbd8d` | DUMMY/garbage | `f2-pwm-master-plain` | 1 | bundle not built: Refuse: bundle leak check failed: a bundle file equals a withheld file: ['artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv'] |
| `20261124T130259Z-f5-pwm-master-plain-DUMMY_reference-a1-908c9d` | DUMMY/reference | `f5-pwm-master-plain` | 1 | bundle not built: Refuse: bundle leak check failed: a bundle file equals a withheld file: ['artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv'] |
| `20261124T130301Z-f5-pwm-master-plain-DUMMY_garbage-a1-51bbdc` | DUMMY/garbage | `f5-pwm-master-plain` | 1 | bundle not built: Refuse: bundle leak check failed: a bundle file equals a withheld file: ['artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv'] |

## 3. Open-book instances (public examples; answers are in the repository)

> **DUMMY DATA. PIPELINE TEST WITH NO MODEL. NOT BENCHMARK RESULTS. DO NOT PUBLISH.**

**No leaderboard is printed.** 12 (setup, task) pairs have fewer than 3 completed attempts. A ranking from incomplete attempts is not a result.

| Setup | Instance | Completed attempts | Required |
|---|---|---|---|
| DUMMY/garbage | `f1-pattgen-eg-active` | 1 | 3 |
| DUMMY/garbage | `f2-pwm-master-plain` | 1 | 3 |
| DUMMY/garbage | `f3-pwm-eg-plain-x1` | 1 | 3 |
| DUMMY/garbage | `f5-pwm-master-plain` | 1 | 3 |
| DUMMY/garbage | `f6-pattgen-master-period` | 1 | 3 |
| DUMMY/garbage | `f7-pattgen-master-pred-inactive` | 1 | 3 |
| DUMMY/reference | `f1-pattgen-eg-active` | 1 | 3 |
| DUMMY/reference | `f2-pwm-master-plain` | 1 | 3 |
| DUMMY/reference | `f3-pwm-eg-plain-x1` | 1 | 3 |
| DUMMY/reference | `f5-pwm-master-plain` | 1 | 3 |
| DUMMY/reference | `f6-pattgen-master-period` | 1 | 3 |
| DUMMY/reference | `f7-pattgen-master-pred-inactive` | 1 | 3 |

## 4. Statements that accompany any result

1. 3 attempts per task do not give a confidence interval; the spread across attempts is in the matrix.
2. The difficulty of the tasks is not established: no engineer has attempted them.
3. Open-book and hidden instances are reported separately. Every mechanism class is described in public documents of the repository.
4. All numbers come from the organiser's re-execution with `bench/graders/grade.py`.
5. The instances are validated by the benchmark's author only; no independent audit of the expanded graders exists.
