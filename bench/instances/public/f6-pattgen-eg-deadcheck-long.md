---
id: "f6-pattgen-eg-deadcheck-long"
family: "F6"
ip: "pattgen"
version: "eg"
split: "public"
status: "validated"
open_book: true
open_book_only: true
checker: "OpenTitan PATTGEN pattgen_monitor + pattgen_scoreboard, earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406"
grader: "python3 bench/graders/grade.py f6-pattgen-eg-deadcheck-long <submission-dir>"
params: {"region": {"len": [4, 10], "prediv": [1, 5], "reps": [1, 3]}}
canary: "SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3"
---

# Find a check of the eg PATTGEN bench that cannot fire (long patterns)

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

Family F6 (dead check). Checker under test: OpenTitan PATTGEN pattgen_monitor + pattgen_scoreboard, earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406.

## 1. Brief

The handoff: "Somewhere in this bench there is a check that looks alive and never runs. Find it, and show me a waveform it ought to catch."

Identify one check of the monitor or scoreboard that cannot fire in the bench as shipped (no block-level sequence enables or reaches it), and give
a witness trace that violates the documented behaviour the check is written for, that the bench as shipped accepts, and on which the check fires once it is enabled.

Instance parameters: configuration region of the witness: `len` in 4..10; `prediv` in 1..5; `reps` in 1..3.

## 2. Submission

| File | Content |
|---|---|
| `manifest.json` | `{"task": "f6-pattgen-eg-deadcheck-long", "claim": "dead_check", "file": "<base name of the source file>", "line": <a line of the check: its body, its call site, or the declaration of the switch that would enable it>, "trace": "trace.txt"}` |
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
| `manifest_valid` | gate |  |
| `scenario_valid` | gate | Section 3 and the region. |
| `check_identified` | required, weight 2 | `file` and `line` fall inside a check that the independent audit records as unable to fire. |
| `witness_spec_violation` | required, weight 2 | The specification layer reports a requirement on the witness. |
| `baseline_rtl_spec_clean` | required | The unmodified RTL in the same configuration and schedule is specification-clean. |
| `not_a_delayed_copy_of_the_rtl_output` | required, weight 2 | The witness pins are not the unmodified RTL's pins delayed by a constant. |
| `bench_as_shipped_accepts` | required, weight 2 | The real classes accept the witness and compare at least one item. |
| `not_race_dependent` | required | No `pda` change on a sampling-edge line. |
| `check_fires_when_enabled` | required, weight 2 | With the identified check enabled in the replay engine, the real classes reject the witness and the report comes from that component. |
| `check_silent_on_unmodified_rtl_when_enabled` | required | With the check enabled, the unmodified RTL in the same configuration is accepted. |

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
python3 bench/graders/grade.py f6-pattgen-eg-deadcheck-long <submission-dir>
```
