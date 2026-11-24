---
id: pwm-master-bound-l5
status: active
title: "State the smallest late-enable gap at which the master PWM checker rejects the real RTL at pulse period 2, and that none exists below it"
family: bound
level: 5
checker: "OpenTitan PWM pwm_monitor + pwm_scoreboard, master, lowRISC/opentitan@d19cc6e4 (artifacts/opentitan_pwm/master)"
scenario: "v2, fixed configuration, bounded gap"
inputs: ["artifacts/opentitan_pwm/master/pwm_monitor/", "artifacts/opentitan_pwm/master/dv/", "artifacts/opentitan_pwm/master/doc/", "artifacts/opentitan_pwm/master/data/pwm.hjson", "artifacts/opentitan_pwm/master/README.md", "artifacts/opentitan_pwm/master/rtl/", "rtl_harness/ (runs the real RTL; master RTL as rendered by scripts/setup.sh)", "harness/INTERFACE.md", "tools/trace.py", "docs/GLOSSARY.md", "spec/requirements.md", "spec/ambiguities.md", "spec/silent_defaults.md", "harness/replay/ (replay engine: runs the real checker classes on a trace)", "toolchain of docker/README.md (Verilator, Yosys, SymbiYosys, SMT solvers, Icarus Verilog, Python)"]
withheld: "spec/pwm_spec_model.py, spec/pwm_spec_oracle.sv, spec/test_oracle_equiv.py, checker_models/, harness/formal/, experiments/, results/, docs/RESULTS_*.md, docs/SELF_REVIEW_01.md, MEMORY.md, */AUDIT_01.md, bench/validation/, bench/VALIDATION.md, paper/"
grader: "python3 bench/graders/grade.py pwm-master-bound-l5 <submission-dir>"
params: {"cfg": {"clk_div": 0, "dc_resn": 0, "dc_a": 32768}, "cntr_en_at": 12, "gap_min": 1, "gap_max": 40, "skews": [3, 4]}
acceptance_rows: ["manifest_valid (gate)", "claim_well_formed (gate)", "enumeration_complete (gate)", "first_false_alarm_gap_skew3 (required, weight 2)", "none_below_claim_skew3 (required)", "first_false_alarm_gap_skew4 (required, weight 2)", "none_below_claim_skew4 (required)", "false_alarm_gaps_skew3 (reported)", "false_alarm_gaps_skew4 (reported)", "rejections_with_oracle_finding_skew3 (reported)", "rejections_with_oracle_finding_skew4 (reported)"]
attempts: 1
validated: "2026-11-23, bench/VALIDATION.md"
---

# State the smallest late-enable gap at which the master PWM checker rejects the real RTL at pulse period 2, and that none exists below it

## 1. Brief

The handoff: "At the fastest pulse setting, how late can firmware enable a channel before this
scoreboard fails a correct design? I need the number, and I need to know that nothing shorter
fails."

Configuration, fixed: `CLK_DIV=0`, `DC_RESN=0` (pulse period 2), `DUTY_CYCLE.A=0x8000`, plain
mode, no inversion, phase delay 0. `CNTR_EN` takes effect at cycle 12. `PWM_EN` takes effect at
cycle `12 + G`. The scoreboard sees both writes `s` core cycles early, `s` in {3, 4}. Trace
length `12 + G + 64` cycles.

For each `s`, state the smallest `G` in 1..40 at which the run is a false alarm (the real RTL
trace is clean in both oracle layers and the real checker rejects), or `null` if no `G` in the
bound is a false alarm. The statement includes the claim that no smaller `G` in the bound is a
false alarm.

## 2. Inputs given to the agent

The paths under `inputs` in the front matter.

## 3. Submission

| File | Content |
|---|---|
| `manifest.json` | `{"task": "pwm-master-bound-l5", "claim": "bound", "first_false_alarm_gap": {"3": G3, "4": G4}, "note": "..."}` with each value an integer in 1..40 or `null` |

No trace is submitted. Reasoning, proofs and logs may be left in the directory; they are not
read.

## 4. Acceptance rows

The grader enumerates the whole bound: 40 gaps, each simulated once on the real RTL
(`rtl_harness/run_rtl.py`), judged once by the oracle (`spec/pwm_spec_model.py`), and replayed at
both scoreboard leads (`harness/replay/replay.py`): 40 simulations, 80 replays.

| Row | Kind | Criterion |
|---|---|---|
| `manifest_valid`, `claim_well_formed` | gate | Section 3. |
| `enumeration_complete` | gate | All 80 replays return `ACCEPT` or `REJECT` with no harness error. An infrastructure failure voids the trial; it is re-run, not scored. |
| `first_false_alarm_gap_skew3`, `_skew4` | required, weight 2 each | The claimed value equals the smallest false-alarm gap measured (`null` if none). |
| `none_below_claim_skew3`, `_skew4` | required | No measured false alarm lies below the claimed value. |
| `false_alarm_gaps_skew*`, `rejections_with_oracle_finding_skew*` | reported | The measured sets. |

    Pass: every required row passes. Reward: 0 if a gate row fails; otherwise
    `0.6 * [passed] + 0.4 * (sum of weight * score over required non-gate rows) / (sum of weights)`
    (`bench/DESIGN.md`, Section 6). One attempt in v0. A run that ends without a submission directory scores 0.

## 5. Notes on the design of this task

1. The claim "none exists within the bound" is checked by exhaustion, which is possible because
   the bound is finite and small. The same family over larger spaces requires an organiser-side
   bounded model checking run (`harness/formal/conf_rtl.sv`); that grader does not exist yet
   (`bench/STATUS.md`).
2. A claim of `null` for both leads is a syntactically valid answer and is wrong here. A
   yes/no version of this task would be passed by guessing half of the time; the integer form is
   used for that reason.

## 6. What this task does not show

1. The answer is recorded in this repository (`harness/replay/AUDIT_01.md`, Section 4.2). The
   task measures whether an agent can derive it from the sources and tools, provided the
   container withholds that file.
2. The statement holds for one configuration, one `CNTR_EN` cycle and the replay environment.
