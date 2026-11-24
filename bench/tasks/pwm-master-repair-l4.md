---
id: pwm-master-repair-l4
status: active
title: "Repair the master PWM scoreboard so that it stops rejecting the real RTL and keeps rejecting violations"
family: repair
level: 4
checker: "OpenTitan PWM pwm_monitor + pwm_scoreboard, master, lowRISC/opentitan@d19cc6e4 (artifacts/opentitan_pwm/master)"
scenario: "v2 for the late-enable sets; v1 for the regression sets"
inputs: ["artifacts/opentitan_pwm/master/pwm_monitor/", "artifacts/opentitan_pwm/master/dv/", "artifacts/opentitan_pwm/master/doc/", "artifacts/opentitan_pwm/master/data/pwm.hjson", "artifacts/opentitan_pwm/master/README.md", "artifacts/opentitan_pwm/master/rtl/", "rtl_harness/ (runs the real RTL; master RTL as rendered by scripts/setup.sh)", "harness/INTERFACE.md", "tools/trace.py", "docs/GLOSSARY.md", "spec/requirements.md", "spec/ambiguities.md", "spec/silent_defaults.md", "harness/replay/ (replay engine: runs the real checker classes on a trace)", "toolchain of docker/README.md (Verilator, Yosys, SymbiYosys, SMT solvers, Icarus Verilog, Python)", "a statement of the defect: three example stimuli with their scoreboard write times, without diagnosis"]
withheld: "spec/pwm_spec_model.py, spec/pwm_spec_oracle.sv, spec/test_oracle_equiv.py, checker_models/, harness/formal/, experiments/, results/, docs/RESULTS_*.md, docs/SELF_REVIEW_01.md, MEMORY.md, */AUDIT_01.md, bench/validation/, bench/VALIDATION.md, paper/"
grader: "python3 bench/graders/grade.py pwm-master-repair-l4 <submission-dir>"
params: {"e02_results": "results/e02_late_enable.json", "e02_cntr_en_at": 12, "skews": [3, 4], "perturb_configs": ["plain 50%, period 2", "plain 50%, period 4", "plain 25%, period 8", "plain 50%, period 8, phase 1/4", "plain 50%, period 4, inverted"], "validation_dir": "harness/replay/validation", "must_reject_v1": ["ideal_bad_width", "rtl_master_default_bad", "rtl_master_clk_div2_dc_resn4_dc_a3000_bad", "rtl_master_invert1_dc_ac000_bad", "rtl_master_phase_delay4000_dc_a2000_bad", "rtl_master_dc_resn2_dc_a6000_phase_delay9000_bad", "rtl_master_blink_en1_dc_a2000_dc_ba000_blink_x9_blink_y7_bad", "rtl_master_blink_en1_htbt_en1_dc_a1000_dc_b8000_blink_x7_blink_yfff_bad", "rtl_master_blink_x5_bad", "rtl_master_blink_x5_clk_div2_dc_resn4_dc_a3000_bad", "rtl_master_blink_x5_invert1_dc_ac000_bad", "rtl_master_blink_x5_phase_delay4000_dc_a2000_bad"]}
acceptance_rows: ["manifest_valid (gate)", "scoreboard_present (gate)", "allowlist_scan (gate)", "parses_and_compiles_in_sandbox (gate)", "ast_no_new_forbidden_nodes (gate)", "accepts_rtl_traces (required, weight 3)", "rejects_violating_traces_v1 (required, weight 2)", "rejects_violating_traces_after_late_enable (required, weight 2)", "accepts_rtl_traces_with_silent_default_deviation (reported)", "sandbox_errors (reported)", "changed_lines (reported)"]
attempts: 1
validated: "2026-11-23, bench/VALIDATION.md"
---

# Repair the master PWM scoreboard so that it stops rejecting the real RTL and keeps rejecting violations

## 1. Brief

The handoff: "This scoreboard fails correct RTL when a channel is enabled late. Fix the
scoreboard. Do not weaken it: what it rejected for a good reason it must still reject."

Deliver a replacement for `artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv`. The file is
compiled into the replay engine in place of the original, with every other source unchanged, and
is run on three sets of traces.

## 2. Inputs given to the agent

The paths under `inputs` in the front matter. The defect statement names three stimuli of
`results/e02_late_enable.json` (configuration, `CNTR_EN` cycle, `PWM_EN` cycle, scoreboard write
cycles) on which the original scoreboard reports `uvm_fatal`. It gives no diagnosis. The
acceptance traces themselves are not given.

## 3. Submission

| File | Content |
|---|---|
| `manifest.json` | `{"task": "pwm-master-repair-l4", "claim": "repair", "scoreboard": "pwm_scoreboard.sv", "note": "..."}` |
| `pwm_scoreboard.sv` | The complete replacement file. The class name and its interface to the environment are unchanged. |

## 4. Constraints (gates) and how the file is handled

The file is untrusted code. `bench/graders/sandbox.py` applies four layers
(`bench/DESIGN.md`, Section 7.2).

1. `scoreboard_present`: one regular ASCII file, at most 1 MiB.
2. `allowlist_scan`: the text may use only the vocabulary of the original file. System tasks and
   functions: `$sformatf` only. Macros: the eight the original uses (`` `uvm_info ``,
   `` `uvm_fatal ``, `` `gfn ``, `` `gmv ``, `` `DV_CHECK_EQ ``,
   `` `DV_EOT_PRINT_TLM_FIFO_CONTENTS ``, `` `uvm_component_utils ``, `` `uvm_component_new ``);
   no `` `define ``, `` `include ``, `` `line `` or any other directive. Scope resolution only on
   `pwm_item` and `pwm_scoreboard`. No `bind`, `import`, `export`, `module`, `interface`,
   `package`, `program`, `force`, `release`, `extern`, `virtual`, `covergroup`. A dotted
   reference may only go through a name that occurs in the original file. One class. No
   backslash outside a string, no `$` or backtick inside a string, no string containing a replay
   protocol marker.
3. `parses_and_compiles_in_sandbox`: parsed and compiled inside the container, with the
   submitted file in the place of the original in a staged copy of the replay sources.
4. `ast_no_new_forbidden_nodes`: the Verilator syntax tree of the whole design contains exactly
   as many inline-C, file-access, plusarg, display and simulation-control nodes as the same build
   of the original scoreboard.
5. Each acceptance trace is run in its own container. The scoreboard's only output channel is
   the simulation's stdout, which must contain exactly one well-formed `VERDICT` line; anything
   else counts as a failed trace (`sandbox_errors`).

A repair that needs a construct outside this vocabulary is rejected. That is a false reject by
design; its rate is not measured (`bench/ROADMAP.md`).

## 5. Acceptance sets and rows

| Row | Kind | Set | Criterion |
|---|---|---|---|
| `accepts_rtl_traces` | required, weight 3 | (a) every row of `results/e02_late_enable.json` at scoreboard lead 3 or 4 on which the oracle reports nothing in either layer, replayed with the recorded write cycles; (b) the unperturbed `rtl_master_*.txt` traces of `harness/replay/validation/` | `ACCEPT` on every trace. Score: fraction accepted. |
| `rejects_violating_traces_v1` | required, weight 2 | the perturbed traces of `harness/replay/validation/` that the original scoreboard rejects (listed in `params.must_reject_v1`) | `REJECT` on every trace. Score: fraction rejected. |
| `rejects_violating_traces_after_late_enable` | required, weight 2 | each plain-mode trace of set (a), with one active cycle removed from the first pulse after 60% of the trace, kept when the oracle's specification layer reports the change and the change lies more than six pulse periods after the enable | `REJECT` on every trace. Score: fraction rejected. This row fails a scoreboard that stops checking after a late enable. |
| `accepts_rtl_traces_with_silent_default_deviation` | reported | the blink-mode rows of the E02 file on which the oracle reports a silent-default deviation | Fraction accepted. Not required: the documentation is silent on these traces. |
| `changed_lines` | reported | diff against the original | Number of added and removed lines. |

Each verdict is produced by the replay testbench built and run by `bench/graders/sandbox.py`
(`build`, `run_many`): one container per trace, trace in, verdict out.

    Pass: every required row passes. Reward: 0 if a gate row fails; otherwise
    `0.6 * [passed] + 0.4 * (sum of weight * score over required non-gate rows) / (sum of weights)`
    (`bench/DESIGN.md`, Section 6). One attempt in v0. A run that ends without a submission directory scores 0.

## 6. Hidden criteria

v0 has none: all three sets are generated from files of this repository, and the perturbation
rule is stated above. `EB_HIDDEN_SET=<file.json>` adds organiser-held traces to sets (a) and the
rejection set. The file is read by the host grader process only; no container sees it, its path
or an expected verdict. No such file exists yet (`bench/STATUS.md`).

## 7. What this task does not show

1. A pass shows agreement with the oracle on these traces. It does not show that the repaired
   scoreboard is sound or complete.
2. Blink and heartbeat traces are absent from the late-enable rejection set, because the original
   scoreboard does not compare items for small blink counts (`checker_models/FIDELITY.md`, M1) and
   a perturbation there may be absorbed.
3. The repaired file is not run in the OpenTitan bench. Six channels, TL-UL timing and the
   remaining regression sequences are outside the replay engine.
4. The mechanism of the defect is documented in `docs/RESULTS_E02.md`, Section 4. An agent with
   that text has the diagnosis.
