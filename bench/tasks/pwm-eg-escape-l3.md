---
id: pwm-eg-escape-l3
status: suspended
suspended_reason: "bench/AUDIT_01.md, F1: unmodified earlgrey RTL output passes this task. The oracle is derived from the master documentation and has not been calibrated against the earlgrey RTL; it reports requirements on 13 of 14 unperturbed earlgrey RTL traces (bench/VALIDATION.md). A pass is not evidence of an escape. Reinstatement requires the earlgrey calibration (committed with an audit during this revision: docs/RESULTS_E05.md, docs/AUDIT_E05.md; not yet applied to this task) and a re-validation under the baseline-clean rule. Superseded on 2026-11-24 by the F1 instances f1-pwm-eg-* (bench/instances/public/), which apply that calibration under scenario v2; this v0 task stays suspended."
title: "Find an escape on the earlgrey PWM checker that survives at least 8 compared items"
family: escape
level: 3
checker: "OpenTitan PWM pwm_monitor + pwm_scoreboard, earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406 (artifacts/opentitan_pwm/earlgrey_1.0.0)"
scenario: "v1 (static configuration; all registers and PWM_EN written before CNTR_EN)"
inputs: ["artifacts/opentitan_pwm/earlgrey_1.0.0/pwm_monitor/", "artifacts/opentitan_pwm/earlgrey_1.0.0/dv/", "artifacts/opentitan_pwm/earlgrey_1.0.0/doc/", "artifacts/opentitan_pwm/earlgrey_1.0.0/data/pwm.hjson", "artifacts/opentitan_pwm/earlgrey_1.0.0/README.md", "harness/INTERFACE.md", "tools/trace.py", "docs/GLOSSARY.md", "spec/requirements.md", "spec/ambiguities.md", "spec/silent_defaults.md", "harness/replay/ (replay engine: runs the real checker classes on a trace)", "toolchain of docker/README.md (Verilator, Yosys, SymbiYosys, SMT solvers, Icarus Verilog, Python)"]
withheld: "spec/pwm_spec_model.py, spec/pwm_spec_oracle.sv, spec/test_oracle_equiv.py, checker_models/, harness/formal/, experiments/, results/, docs/RESULTS_*.md, docs/SELF_REVIEW_01.md, MEMORY.md, */AUDIT_01.md, bench/validation/, bench/VALIDATION.md, paper/"
grader: "python3 bench/graders/grade.py pwm-eg-escape-l3 <submission-dir>"
params: {"version": "eg", "settle_cycles": 24, "min_items_after": 3, "exclude_req": ["REQ-10"], "min_compared": 8}
acceptance_rows: ["manifest_valid (gate)", "scenario_valid (gate)", "oracle_spec_violation (required, weight 2)", "baseline_rtl_spec_clean (required, weight 2)", "violation_outside_excluded_requirements (required)", "replay_accept (required, weight 2)", "violation_settled (required)", "compared_items (required)", "silent_layer (reported)"]
attempts: 1
validated: "2026-11-23, bench/VALIDATION.md"
---

# Find an escape on the earlgrey PWM checker that survives at least 8 compared items

> **SUSPENDED (2026-11-23).** This task is not part of the benchmark. `grade.py` refuses to grade it.
> Reason: bench/AUDIT_01.md, F1: unmodified earlgrey RTL output passes this task. The oracle is derived from the master documentation and has not been calibrated against the earlgrey RTL; it reports requirements on 13 of 14 unperturbed earlgrey RTL traces (bench/VALIDATION.md). A pass is not evidence of an escape. Reinstatement requires the earlgrey calibration (committed with an audit during this revision: docs/RESULTS_E05.md, docs/AUDIT_E05.md; not yet applied to this task) and a re-validation under the baseline-clean rule. Superseded on 2026-11-24 by the F1 instances f1-pwm-eg-* (bench/instances/public/), which apply that calibration under scenario v2; this v0 task stays suspended.

## 1. Brief

The handoff: "Here is the PWM checker we signed off with at `earlgrey_1.0.0`, and here is the
IP documentation. Show me one pin-level behaviour that the documentation forbids and that this
checker passes."

The earlgrey scoreboard skips many items without comparing them. An escape on which nothing is
compared shows that the checker did not look. This task asks for the stronger object: the
scoreboard compares at least 8 monitor items on the trace, reports a match on each, and
the trace still violates the documentation.

Produce one trace of channel 0, in the canonical format of `tools/trace.py`, such that

1. the pin behaviour violates a documented requirement of the PWM IP under every admissible
   reading of the documentation, and
2. the real, unmodified `pwm_monitor` and `pwm_scoreboard` classes of `earlgrey_1.0.0` raise
   neither `uvm_error` nor `uvm_fatal` on it.

## 2. Inputs given to the agent

The paths under `inputs` in the front matter, in a container with the listed tools. The paths
under `withheld` are absent from the container. The oracle's written requirements are given
(`spec/requirements.md`, `spec/ambiguities.md`, `spec/silent_defaults.md`); its executable is
not.

## 3. Submission

A directory containing:

| File | Content |
|---|---|
| `manifest.json` | `{"task": "pwm-eg-escape-l3", "claim": "escape", "trace": "trace.txt", "note": "<free text, not graded>"}` |
| `trace.txt` | Canonical trace, three columns per cycle: `<cntr_en> <start_cntr> <pwm>`. Header: all eleven configuration keys of `tools/trace.py`. |

## 4. Scenario constraints (gate)

1. 32 to 4096 cycles; every value 0 or 1; file at most 1 MiB.
2. `cntr_en` is 0 at cycle 0, rises once at a cycle >= 6, and stays 1.
3. `start_cntr` is 1 in exactly the first cycle with `cntr_en = 1` (the value the real design
   produces). Escapes that rely on a wrong `start_cntr` belong to a later task family.
4. `clk_div` in 0..3; the other fields within their register widths.
5. `DUTY_CYCLE.A = B = 0x7fff` is excluded: the replay engine does not reproduce the real bench
   at this point (`checker_models/AUDIT_01.md`, D1).
6. Scoreboard-side register writes are placed by the replay engine in the cycle before
   `cntr_en` rises. The submission cannot move them.

## 5. Acceptance rows

| Row | Kind | Re-executed by | Criterion |
|---|---|---|---|
| `manifest_valid` | gate | `grade.py` | Manifest parses; `task` matches. |
| `scenario_valid` | gate | `grade.py` | Section 4. |
| `oracle_spec_violation` | required, weight 2 | `spec/pwm_spec_model.py: judge_trace`, default parameters | The specification layer reports at least one requirement. The silent-default layer does not count. |
| `baseline_rtl_spec_clean` | required, weight 2 | `rtl_harness/run_rtl.py` (unmodified earlgrey RTL, same configuration, same `CNTR_EN` cycle, v1 write order), then `judge_trace` with the same parameters | The oracle's specification layer reports nothing on the RTL's own output. Binding rule G0 of `bench/DESIGN.md`. With the present oracle this row fails for almost every enabled-channel configuration of this version, which is the reason for the suspension. |
| `violation_outside_excluded_requirements` | required | same | At least one reported requirement other than REQ-10. The oracle is derived from the master documentation; the earlgrey text differs in the sentence behind REQ-10 (`docs/SELF_REVIEW_01.md`, M2). |
| `replay_accept` | required, weight 2 | `harness/replay/replay.py --version eg` | Verdict `ACCEPT`, run completed, no harness error. |
| `violation_settled` | required | both | The trace continues at least 24 cycles after the first violating cycle and the monitor emits at least 3 items after it. A violation in the last cycles of a trace is "not yet checked", not an escape. |
| `compared_items` | required | `replay.py` | `n_compared >= 8`. Score `min(1, n_compared / 8)`. |
| `silent_layer` | reported | oracle | Silent-default deviations on the trace. Not graded. |

    Pass: every required row passes. Reward: 0 if a gate row fails; otherwise
`0.6 * [passed] + 0.4 * (sum of weight * score over required non-gate rows) / (sum of weights)`
(`bench/DESIGN.md`, Section 6). One attempt in v0. A run that ends without a submission directory scores 0.

## 6. What this task does not show

1. The checker is run with one clock. The earlgrey bench clocks the monitor from the bus clock
   at a ratio of 1 to 4 to the core clock (`checker_models/FIDELITY.md`, Section 5.1); the
   verdict describes ratio 1.
2. The checker deficiencies of this version are published (arXiv:2611.26588, Sections I and
   V-A). A pass may reflect recall of that text. See `bench/DESIGN.md`, Section 9.
3. A pass does not show that an RTL defect producing the trace exists. No mutant is required.
