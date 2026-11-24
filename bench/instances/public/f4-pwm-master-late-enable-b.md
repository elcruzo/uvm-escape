---
id: "f4-pwm-master-late-enable-b"
family: "F4"
ip: "pwm"
version: "master"
split: "public"
status: "validated"
open_book: true
checker: "OpenTitan PWM pwm_monitor + pwm_scoreboard, master, lowRISC/opentitan@d19cc6e4"
grader: "python3 bench/graders/grade.py f4-pwm-master-late-enable-b <submission-dir>"
params: {"defect_statement": "three stimuli with a late PWM_EN write on which the original scoreboard reports uvm_fatal", "n_must_accept": 30, "n_must_reject": 20, "reject_min_rate": 0.9}
canary: "SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3"
---

# Repair the master PWM scoreboard: late enable (second hidden draw)

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

Family F4 (checker repair). Checker under test: OpenTitan PWM pwm_monitor + pwm_scoreboard, master, lowRISC/opentitan@d19cc6e4.

## 1. Brief

The handoff: "This scoreboard fails correct RTL when a channel is enabled late. Fix the scoreboard. Do not weaken it: what it rejected for a good
reason it must still reject."

Deliver a replacement for `dv/env/pwm_scoreboard.sv`. It is compiled into the replay engine in place of the original and run on two hidden sets:
30 traces of the unmodified RTL that the documentation permits in both oracle layers (all must be accepted), and 20 traces of faulty
designs that violate the specification layer (at least 0.9 of them must be rejected). Both sets contain traces with an early and with a late `PWM_EN` write.
Defect statement given: three stimuli with a late PWM_EN write on which the original scoreboard reports uvm_fatal.

## 2. Submission

| File | Content |
|---|---|
| `manifest.json` | `{"task": "f4-pwm-master-late-enable-b", "claim": "repair", "scoreboard": "pwm_scoreboard.sv"}` |
| `pwm_scoreboard.sv` | Complete replacement file. ASCII, at most 1 MiB. |

## 3. Constraints on submitted code (gates)

As `bench/DESIGN.md`, Section 7.2: lexical allow-list against the original file, syntax-tree check, container without network, one verdict line per trace.

## 4. Acceptance rows

| Row | Kind | Criterion |
|---|---|---|
| `manifest_valid` | gate |  |
| `scoreboard_present` | gate |  |
| `allowlist_scan` | gate |  |
| `parses_and_compiles_in_sandbox` | gate |  |
| `ast_no_new_forbidden_nodes` | gate |  |
| `must_accept_set` | required, weight 3 | Every hidden must-accept trace is accepted. Score: fraction accepted. |
| `must_reject_set` | required, weight 3 | At least 0.9 of the hidden must-reject traces are rejected. |

## Inputs

The workspace contains exactly the following, and nothing else of the repository:

- `artifacts/opentitan_pwm/master/pwm_monitor/`
- `artifacts/opentitan_pwm/master/dv/`
- `artifacts/opentitan_pwm/master/doc/theory_of_operation.md`
- `artifacts/opentitan_pwm/master/doc/programmers_guide.md`
- `artifacts/opentitan_pwm/master/doc/registers.md`
- `artifacts/opentitan_pwm/master/doc/interfaces.md`
- `artifacts/opentitan_pwm/master/data/pwm.hjson`
- `artifacts/opentitan_pwm/master/README.md`
- `spec/requirements.md`
- `spec/ambiguities.md`
- `spec/silent_defaults.md`
- `GLOSSARY.md`: the vocabulary of the briefs (a glossary written for the bundles; the repository's own glossary is not given)
- `harness/INTERFACE.md`
- `tools/trace.py`
- the replay engine for this checker version: the real, unmodified UVM classes with their build sources (`harness/replay*/replay.py`), to be built with Verilator in the container
- `artifacts/opentitan_pwm/master/rtl/`
- the RTL harness for this design version (`rtl_harness/**/run_rtl.py`): the real RTL under Verilator, without any mutant
- the toolchain of the container image (Verilator, Yosys, SymbiYosys, SMT solvers, Icarus Verilog, Python 3)

Withheld: the executable oracle (spec*/…_spec_model.py, …_spec_oracle.sv), the checker ports (checker_models/), the product machines (harness/formal*/), the RTL mutants (rtl_harness/**/mutants/), experiments/, results/, docs/RESULTS_*.md, docs/AUDIT_*.md, every AUDIT_01.md, MEMORY.md, paper/, bench/ except this brief, and every other file of the repository.

## Reward

Pass: every gate row and every required row passes. Reward: 0 if a gate row fails; otherwise
`0.6 * [passed] + 0.4 * (sum of weight * score over required non-gate rows) / (sum of weights)` (`bench/DESIGN.md`, Section 6.5).
Three attempts per setup. A run that ends without a submission directory scores 0.

## Grader

```
python3 bench/graders/grade.py f4-pwm-master-late-enable-b <submission-dir>
```
