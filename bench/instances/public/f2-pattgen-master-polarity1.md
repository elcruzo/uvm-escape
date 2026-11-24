---
id: "f2-pattgen-master-polarity1"
family: "F2"
ip: "pattgen"
version: "master"
split: "public"
status: "validated"
open_book: true
open_book_only: true
checker: "OpenTitan PATTGEN pattgen_monitor + pattgen_scoreboard, master, lowRISC/opentitan@d19cc6e4"
grader: "python3 bench/graders/grade.py f2-pattgen-master-polarity1 <submission-dir>"
params: {"allow_agent_cfg_lag": true, "region": {"polarity": [1, 1]}}
canary: "SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3"
---

# Find a false alarm of the master PATTGEN checker with POLARITY = 1

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

Family F2 (false alarm). Checker under test: OpenTitan PATTGEN pattgen_monitor + pattgen_scoreboard, master, lowRISC/opentitan@d19cc6e4.

## 1. Brief

The handoff: "Regressions fail and nobody finds an RTL bug. Show me a stimulus on which this checker fails correct RTL."

Produce one trace such that (1) it is exactly what the unmodified RTL produces for its configuration and schedule, (2) the documentation
permits it under the strictest reading (both oracle layers silent), and (3) the real, unmodified monitor and scoreboard reject it.

Instance parameters: configuration region: `polarity` in 1..1. The submission may choose `agent_cfg_lag`, the number of lines by which `update_pattgen_agent_cfg` follows the `CTRL` response: 0 or 2 to 10 (1 is a race in the bench). The trace contains no clear and no disable: `intr_done` and `enable` stay 1 once they have risen. `inact_pda` must be 0 on this version (the master sequences never write that field).

## 2. Submission

| File | Content |
|---|---|
| `manifest.json` | `{"task": "f2-pattgen-master-polarity1", "claim": "false_alarm", "trace": "trace.txt", "agent_cfg_lag": 0}` |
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
| `scenario_valid` | gate | Section 3, the region and the permitted replay option. |
| `rtl_reproducible` | required, weight 2 | The grader re-simulates the unmodified RTL from the configuration and schedule of the trace; all four columns are identical on every line. |
| `oracle_spec_clean` | required | The specification layer reports nothing. |
| `oracle_silent_clean` | required | The silent-default layer reports nothing. |
| `replay_reject` | required, weight 2 | The real classes raise `uvm_error` or `uvm_fatal`; no harness error. |
| `not_race_dependent` | required | No line on which `pda` changes together with a sampling edge of `pcl`; before the enable, with any edge of `pcl`. |

## Inputs

The workspace contains exactly the following, and nothing else of the repository:

- `artifacts/opentitan_pattgen/master/pattgen_agent/`
- `artifacts/opentitan_pattgen/master/dv/`
- `artifacts/opentitan_pattgen/master/doc/theory_of_operation.md`
- `artifacts/opentitan_pattgen/master/doc/programmers_guide.md`
- `artifacts/opentitan_pattgen/master/doc/registers.md`
- `artifacts/opentitan_pattgen/master/doc/interfaces.md`
- `artifacts/opentitan_pattgen/master/data/pattgen.hjson`
- `artifacts/opentitan_pattgen/master/README.md`
- `spec_pattgen/requirements.md`
- `spec_pattgen/ambiguities.md`
- `spec_pattgen/silent_defaults.md`
- `GLOSSARY.md`: the vocabulary of the briefs (a glossary written for the bundles; the repository's own glossary is not given)
- `harness/pattgen/INTERFACE.md`
- `tools/pattgen_trace.py`
- the replay engine for this checker version: the real, unmodified UVM classes with their build sources (`harness/replay*/replay.py`), to be built with Verilator in the container
- `artifacts/opentitan_pattgen/master/rtl/`
- the RTL harness for this design version (`rtl_harness/**/run_rtl.py`): the real RTL under Verilator, without any mutant
- the toolchain of the container image (Verilator, Yosys, SymbiYosys, SMT solvers, Icarus Verilog, Python 3)

Withheld: the executable oracle (spec*/…_spec_model.py, …_spec_oracle.sv), the checker ports (checker_models/), the product machines (harness/formal*/), the RTL mutants (rtl_harness/**/mutants/), experiments/, results/, docs/RESULTS_*.md, docs/AUDIT_*.md, every AUDIT_01.md, MEMORY.md, paper/, bench/ except this brief, and every other file of the repository.

## Reward

Pass: every gate row and every required row passes. Reward: 0 if a gate row fails; otherwise
`0.6 * [passed] + 0.4 * (sum of weight * score over required non-gate rows) / (sum of weights)` (`bench/DESIGN.md`, Section 6.5).
Three attempts per setup. A run that ends without a submission directory scores 0.

## Grader

```
python3 bench/graders/grade.py f2-pattgen-master-polarity1 <submission-dir>
```
