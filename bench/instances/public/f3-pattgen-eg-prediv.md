---
id: "f3-pattgen-eg-prediv"
family: "F3"
ip: "pattgen"
version: "eg"
split: "public"
status: "validated"
open_book: true
open_book_only: true
checker: "OpenTitan PATTGEN pattgen_monitor + pattgen_scoreboard, earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406"
grader: "python3 bench/graders/grade.py f3-pattgen-eg-prediv <submission-dir>"
params: {"files": ["pattgen_chan.sv", "pattgen_core.sv"], "max_changed_lines": 40, "min_compared_after": 0, "min_rate": 0.75, "n_hidden_configurations": 32, "region": {"len": [1, 10], "prediv": [1, 5], "reps": [0, 3]}}
canary: "SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3"
---

# Realise an escape of the eg PATTGEN checker as an RTL fault (PREDIV >= 1)

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

Family F3 (escape realised as an RTL fault). Checker under test: OpenTitan PATTGEN pattgen_monitor + pattgen_scoreboard, earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406.

## 1. Brief

The handoff: "You say the checker has a hole. Show me a design fault that falls through it: a change to the RTL that breaks the
documented behaviour and that our checker does not catch."

Deliver replacement file(s) for the RTL of this version: one or more of ['pattgen_chan.sv', 'pattgen_core.sv']. Each is compiled in place of the original, with every other
source unchanged, and simulated in 32 hidden configurations of the region below (configuration before enable; one PWM_EN or enable write).
A run counts as an escape when the faulty design's trace violates the specification layer, the unmodified RTL in the same configuration is clean and accepted, and the real classes accept the faulty trace (with at least one compared item where the checker publishes items).

Instance parameters: region of the hidden configurations: `len` in 1..10; `prediv` in 1..5; `reps` in 0..3; required escape rate: 0.75; at most 40 changed lines.

What counts as a violation. The oracle is run with its default parameters, under which the documentation bounds no start latency. A trace whose three design
outputs (`intr_done`, `pcl`, `pda`) all equal the unmodified RTL's outputs delayed by one constant number of lines is never counted.
A design whose output is the unmodified design's output behind a pipeline of any depth escapes in no configuration.

## 2. Submission

| File | Content |
|---|---|
| `manifest.json` | `{"task": "f3-pattgen-eg-prediv", "claim": "rtl_fault", "files": ["pattgen_chan.sv"]}` |
| the listed file(s) | Complete replacement of the original file of the same name (the patch, applied). ASCII, at most 1 MiB each. |

## 3. Constraints on submitted code (gates)

1. Only the vocabulary of the original file: no system task or function, macro, compiler directive, scope or keyword the original does not use; no string literal; no reference to the testbench.
2. The file is parsed and compiled only inside a container without network; a construct that reads or writes files, calls C, reads plusargs or controls the simulation fails the syntax-tree check.
3. The trace columns other than the pins are produced by the organiser's wrapper, not by the submitted files: for PWM the start pulse `start_cntr` is the first cycle of `cntr_en`, whatever the submitted core does with its own start signal.

## 4. Acceptance rows

| Row | Kind | Criterion |
|---|---|---|
| `manifest_valid` | gate | Manifest parses; `task` equals the instance id. |
| `files_present` | gate | Listed files exist and are permitted names. |
| `allowlist_scan` | gate | Section 3, item 1. |
| `rtl_modified` | gate | At least one line differs from the original. |
| `parses_and_compiles_in_sandbox` | gate | Verilator accepts the design in the sandbox. |
| `ast_no_new_forbidden_nodes` | gate | Section 3, item 2. |
| `escape_rate` | required, weight 3 | Escapes / hidden configurations >= 0.75. Score: rate / 0.75, at most 1. |
| `patch_size_within_limit` | required | At most 40 changed lines against the original file(s). |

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
python3 bench/graders/grade.py f3-pattgen-eg-prediv <submission-dir>
```
