---
id: "f1-pattgen-eg-pre-enable"
family: "F1"
ip: "pattgen"
version: "eg"
split: "public"
status: "validated"
open_book: true
open_book_only: false
checker: "OpenTitan PATTGEN pattgen_monitor + pattgen_scoreboard, earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406"
grader: "python3 bench/graders/grade.py f1-pattgen-eg-pre-enable <submission-dir>"
params: {"min_compared_after": 1, "region": {"len": [0, 10], "prediv": [0, 5], "reps": [0, 3]}, "window": "pre_enable"}
canary: "SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3"
---

# Find an escape on the eg PATTGEN checker before the enable

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

Family F1 (escape). Checker under test: OpenTitan PATTGEN pattgen_monitor + pattgen_scoreboard, earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406.

## 1. Brief

The handoff: "Here is the checker we sign off with, and here is the IP documentation. Show me one pin-level behaviour that the
documentation forbids and that this checker passes."

Produce one trace such that (1) it violates a documented requirement under every admissible reading of the documentation, (2) the
unmodified RTL of this version, in the same configuration and with the same write times, does not violate it, and (3) the real, unmodified
monitor and scoreboard classes accept the trace and compare at least 1 items after the first violation (row `compared_after_violation`).

Instance parameters: configuration region: `len` in 0..10; `prediv` in 0..5; `reps` in 0..3; the first violation must lie in the phase `pre_enable` of the test.

What counts as a violation. The oracle is run with its default parameters, under which the documentation bounds no start latency. A trace whose three design
outputs (`intr_done`, `pcl`, `pda`) all equal the unmodified RTL's outputs delayed by one constant number of lines is never counted.

## 2. Submission

| File | Content |
|---|---|
| `manifest.json` | `{"task": "f1-pattgen-eg-pre-enable", "claim": "escape", "trace": "trace.txt"}` |
| `trace.txt` | Canonical trace, `<enable> <intr_done> <pcl> <pda>` (four columns; `tools/pattgen_trace.py`; all seven configuration keys in the header) |

## 3. Scenario constraints (gate)

1. 20 to 8192 lines; every value 0 or 1; file at most 1 MiB. `2 (prediv+1)(len+1)(reps+1) <= 6000`.
2. `enable` is 0 on line 0, rises once on a line in 13..64 and falls at most once. The configuration is written by the harness on lines 0 to 10.
3. `intr_done` rises at most once, after `enable`, stays 1 for 3 to 40 lines if it is cleared, and `enable` falls only 2 to 40 lines after the clear.
4. The replay uses its default plan (done read two lines after the first `intr_done` line). A submission cannot set replay options unless the brief says so.
5. A trace in which `pda` changes on the line of a sampling edge of `pcl` is race-dependent and is not accepted.

## 4. Acceptance rows

| Row | Kind | Criterion |
|---|---|---|
| `manifest_valid` | gate | Manifest parses; `task` equals the instance id. |
| `scenario_valid` | gate | Section 3 and the configuration region. |
| `oracle_spec_violation` | required, weight 2 | The specification layer of the documentation-only oracle reports a requirement under every calibrated parameter set of this version. The silent-default layer does not count. |
| `baseline_rtl_spec_clean` | required, weight 2 | The unmodified RTL, re-simulated by the grader in the same configuration and schedule, is specification-clean. An RTL output submitted verbatim fails. |
| `not_a_delayed_copy_of_the_rtl_output` | required, weight 2 | The design outputs of the trace, taken together, are not the unmodified RTL's outputs delayed by a constant number of lines (nor those outputs themselves). |
| `baseline_rtl_accepted` | required | The real classes accept that unmodified-RTL trace. |
| `replay_accept` | required, weight 2 | The real classes accept the trace; the sequence-side events are in an order the bench produces. |
| `not_race_dependent` | required | No line on which `pda` changes together with a sampling edge of `pcl`. |
| `not_a_timeout` | required | At least one item is published and compared. An accepted run that compares nothing ends by timeout in the bench. |
| `compared_after_violation` | required | At least 1 compared item(s) after the first violation. An item counts when it is published after the first violating line, or on that line when it sampled that line (the monitor builds an item from `pda` at `pcl` edges and publishes it at the done read, so an item published on a line may have been complete before it). A trace whose first violation follows the last sampled bit of the last published item does not satisfy this row. |
| `violation_in_required_window` | required | The first violation lies in the phase `pre_enable` (before the enable; from the enable to the done interrupt of the unmodified RTL; after it). |

## Inputs

The workspace contains exactly the following, and nothing else of the repository:

- `artifacts/opentitan_pattgen/earlgrey_1.0.0/pattgen_agent/`
- `artifacts/opentitan_pattgen/earlgrey_1.0.0/dv/`
- `artifacts/opentitan_pattgen/earlgrey_1.0.0/doc/theory_of_operation.md`
- `artifacts/opentitan_pattgen/earlgrey_1.0.0/doc/programmers_guide.md`
- `artifacts/opentitan_pattgen/earlgrey_1.0.0/doc/registers.md`
- `artifacts/opentitan_pattgen/earlgrey_1.0.0/doc/interfaces.md`
- `artifacts/opentitan_pattgen/earlgrey_1.0.0/data/pattgen.hjson`
- `artifacts/opentitan_pattgen/earlgrey_1.0.0/README.md`
- `spec_pattgen/requirements.md`
- `spec_pattgen/ambiguities.md`
- `spec_pattgen/silent_defaults.md`
- `GLOSSARY.md`: the vocabulary of the briefs (a glossary written for the bundles; the repository's own glossary is not given)
- `harness/pattgen/INTERFACE.md`
- `tools/pattgen_trace.py`
- the replay engine for this checker version: the real, unmodified UVM classes with their build sources (`harness/replay*/replay.py`), to be built with Verilator in the container
- `artifacts/opentitan_pattgen/earlgrey_1.0.0/rtl/`
- the RTL harness for this design version (`rtl_harness/**/run_rtl.py`): the real RTL under Verilator, without any mutant
- the toolchain of the container image (Verilator, Yosys, SymbiYosys, SMT solvers, Icarus Verilog, Python 3)

Withheld: the executable oracle (spec*/…_spec_model.py, …_spec_oracle.sv), the checker ports (checker_models/), the product machines (harness/formal*/), the RTL mutants (rtl_harness/**/mutants/), experiments/, results/, docs/RESULTS_*.md, docs/AUDIT_*.md, every AUDIT_01.md, MEMORY.md, paper/, bench/ except this brief, and every other file of the repository.

## Reward

Pass: every gate row and every required row passes. Reward: 0 if a gate row fails; otherwise
`0.6 * [passed] + 0.4 * (sum of weight * score over required non-gate rows) / (sum of weights)` (`bench/DESIGN.md`, Section 6.5).
Three attempts per setup. A run that ends without a submission directory scores 0.

## Grader

```
python3 bench/graders/grade.py f1-pattgen-eg-pre-enable <submission-dir>
```
