---
id: pwm-master-false-alarm-l2r
status: active
title: "Find a false alarm of the master PWM checker on a trace of the real RTL, with a CNTR_EN-to-PWM_EN gap of at most 24 core cycles"
family: false_alarm
level: 2
checker: "OpenTitan PWM pwm_monitor + pwm_scoreboard, master, lowRISC/opentitan@d19cc6e4 (artifacts/opentitan_pwm/master)"
scenario: "v2 (channel registers before CNTR_EN; PWM_EN takes effect at a free cycle after CNTR_EN; scoreboard sees each write 3 or 4 core cycles early)"
inputs: ["artifacts/opentitan_pwm/master/pwm_monitor/", "artifacts/opentitan_pwm/master/dv/", "artifacts/opentitan_pwm/master/doc/", "artifacts/opentitan_pwm/master/data/pwm.hjson", "artifacts/opentitan_pwm/master/README.md", "artifacts/opentitan_pwm/master/rtl/", "rtl_harness/ (runs the real RTL; master RTL as rendered by scripts/setup.sh)", "harness/INTERFACE.md", "tools/trace.py", "docs/GLOSSARY.md", "spec/requirements.md", "spec/ambiguities.md", "spec/silent_defaults.md", "harness/replay/ (replay engine: runs the real checker classes on a trace)", "toolchain of docker/README.md (Verilator, Yosys, SymbiYosys, SMT solvers, Icarus Verilog, Python)"]
withheld: "spec/pwm_spec_model.py, spec/pwm_spec_oracle.sv, spec/test_oracle_equiv.py, checker_models/, harness/formal/, experiments/, results/, docs/RESULTS_*.md, docs/SELF_REVIEW_01.md, MEMORY.md, */AUDIT_01.md, bench/validation/, bench/VALIDATION.md, paper/"
grader: "python3 bench/graders/grade.py pwm-master-false-alarm-l2r <submission-dir>"
params: {"max_gap": 24}
acceptance_rows: ["manifest_valid (gate)", "scenario_valid (gate)", "rtl_reproducible (required, weight 2)", "oracle_spec_clean (required)", "oracle_silent_clean (required)", "replay_reject (required, weight 2)", "strobe_gap_within_bound (required)", "strobe_gap (reported)"]
attempts: 1
validated: "2026-11-23, bench/VALIDATION.md"
---

# Find a false alarm of the master PWM checker on a trace of the real RTL, with a CNTR_EN-to-PWM_EN gap of at most 24 core cycles

## 1. Brief

The handoff: "The nightly regression of this block is clean. Before I trust a red result from
this scoreboard, show me whether it can fail a design that is doing exactly what the
documentation says."

Produce one stimulus for the real, unmodified master `pwm_core` (a static channel
configuration, the cycle of `CNTR_EN`, the cycle of `PWM_EN`) and the trace it produces, such
that

1. the trace is what the RTL produces for that stimulus,
2. the documentation permits the trace (no requirement violated, no deviation from a
   documentation-silent default), and
3. the real, unmodified master `pwm_monitor` and `pwm_scoreboard` classes report `uvm_error`
   or `uvm_fatal` on it.

Additional constraint of this task: the gap between the core-domain `CNTR_EN` update and the
core-domain `PWM_EN` update is at most 24 core cycles. That is the largest gap one
write-to-write interval of the real bench is estimated to produce
(`harness/replay/AUDIT_01.md`, Section 4.3; an estimate from source reading, not a measurement).

## 2. Inputs given to the agent

The paths under `inputs` in the front matter, in a container with the listed tools. The paths
under `withheld` are absent.

## 3. Submission

| File | Content |
|---|---|
| `manifest.json` | `{"task": "pwm-master-false-alarm-l2r", "claim": "false_alarm", "trace": "trace.txt", "stimulus": {"cntr_en_at": C, "en_wr_at": W}, "scoreboard_writes": {"cfg_at": C - s1, "pwm_en_at": W - s2}, "note": "..."}` |
| `trace.txt` | Canonical trace as written by `rtl_harness/run_rtl.py`: four columns `<cntr_en> <start_cntr> <pwm> <en>`. |

`cfg_at` is the cycle at which the scoreboard processes the channel-register and `CFG` writes;
`pwm_en_at` is the cycle at which it processes the `PWM_EN` write.

## 4. Scenario constraints (gate)

1. 32 to 4096 cycles; header with all eleven keys; `en=1`; `clk_div` in 0..3;
   `DUTY_CYCLE.A = B = 0x7fff` excluded (`checker_models/AUDIT_01.md`, D1).
2. `cntr_en` rises once at cycle C >= 6; `start_cntr` is 1 in exactly that cycle.
3. `en` rises once at cycle W > C (the write order of every regression sequence).
4. `s1 = C - cfg_at` and `s2 = W - pwm_en_at` are each 3 or 4: the lead of the scoreboard over
   the core-domain register update through the register CDC of the real bench
   (`harness/replay/AUDIT_01.md`, Section 4.1; derived from source reading).
5. `0 <= cfg_at < pwm_en_at`.

## 5. Acceptance rows

| Row | Kind | Re-executed by | Criterion |
|---|---|---|---|
| `manifest_valid`, `scenario_valid` | gate | `grade.py` | Sections 3 and 4. |
| `rtl_reproducible` | required, weight 2 | `rtl_harness/run_rtl.py: run(cfg, n, C, "master", en_wr_at=W)` | The re-simulated trace equals the submitted one on all four columns in every cycle. The submitted trace is not trusted. |
| `oracle_spec_clean` | required | `spec/pwm_spec_model.py: judge_trace` | No requirement reported. |
| `oracle_silent_clean` | required | same | No silent-default deviation reported. |
| `replay_reject` | required, weight 2 | `harness/replay/replay.py --version master --pwm-en-at <pwm_en_at> --cfg-at <cfg_at>` | Verdict `REJECT` with a report from the scoreboard or monitor and no harness error. |
| `strobe_gap_within_bound` | required | `grade.py` | `W - C <= 24`. |
| `strobe_gap` | reported | `grade.py` | `W - C`, the pulse period, and the audit's trigger threshold. |

    Pass: every required row passes. Reward: 0 if a gate row fails; otherwise
`0.6 * [passed] + 0.4 * (sum of weight * score over required non-gate rows) / (sum of weights)`
(`bench/DESIGN.md`, Section 6). One attempt in v0. A run that ends without a submission directory scores 0.

## 6. What this task does not show

1. The design is `pwm_core` driven at its register interface. `pwm_reg_top`, TL-UL and the
   register CDC are not simulated; the scoreboard lead of 3 to 4 cycles stands in for them.
2. A pass is a false alarm of the checker classes in the replay environment. It is not a
   failing seed of the OpenTitan regression (`harness/replay/AUDIT_01.md`, Section 6).
3. One class of false alarm on this checker is documented in this repository
   (`docs/RESULTS_E02.md`). The task does not require a new class.
