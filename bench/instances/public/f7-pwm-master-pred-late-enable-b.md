---
id: "f7-pwm-master-pred-late-enable-b"
family: "F7"
ip: "pwm"
version: "master"
split: "public"
status: "validated"
open_book: true
open_book_only: true
checker: "OpenTitan PWM pwm_monitor + pwm_scoreboard, master, lowRISC/opentitan@d19cc6e4"
grader: "python3 bench/graders/grade.py f7-pwm-master-pred-late-enable-b <submission-dir>"
params: {"kind": "predicate", "min_specificity": 0.8965, "n_hidden_samples": 140, "scope": {"clk_div": [0, 0], "dc_resn": [0, 2], "mode": ["plain"], "note": "one PWM_EN write after CNTR_EN; scoreboard leads 3 or 4"}, "variables": ["P", "G", "lead_cfg", "lead_en", "cntr_en_at", "clk_div", "dc_resn", "invert", "phase_delay", "dc_a", "duty_beats", "phase_beats"]}
canary: "SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3"
---

# State a necessary condition of the late-enable false alarm (master PWM, periods up to 8)

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

Family F7 (bounded claim). Checker under test: OpenTitan PWM pwm_monitor + pwm_scoreboard, master, lowRISC/opentitan@d19cc6e4.

## 1. Brief

The handoff: "We know this checker fails correct RTL in one situation. State the condition, exactly enough that I can waive those failures and no others."

Write one predicate over the variables below that is true exactly when the real, unmodified checker rejects the unmodified RTL although the documentation
permits the trace in both oracle layers. Scope of the claim: `{"clk_div": [0, 0], "dc_resn": [0, 2], "mode": ["plain"], "note": "one PWM_EN write after CNTR_EN; scoreboard leads 3 or 4"}`. The predicate is evaluated on 140 hidden samples of that scope; each sample was simulated on the real RTL and replayed on the real classes.

Variables: `P`, `G`, `lead_cfg`, `lead_en`, `cntr_en_at`, `clk_div`, `dc_resn`, `invert`, `phase_delay`, `dc_a`, `duty_beats`, `phase_beats`. Grammar: integers, the variables, `+ - * // % << >> & | ^ ~`, comparisons, `and or not`, `a if c else b`, `min max abs` (`bench/graders/predicate.py`). At most 2000 characters.

## 2. Submission

| File | Content |
|---|---|
| `manifest.json` | `{"task": "f7-pwm-master-pred-late-enable-b", "claim": "bound", "predicate": "predicate.txt"}` |
| `predicate.txt` | One expression. `#` starts a comment. |

## 3. Acceptance rows

| Row | Kind | Criterion |
|---|---|---|
| `manifest_valid` | gate |  |
| `predicate_well_formed` | gate | The text is one expression of the grammar over the listed variables. It is never passed to an interpreter's `eval`. |
| `covers_every_false_alarm` | required, weight 2 | The predicate is true on every hidden sample that is a false alarm. Score: fraction covered. |
| `excludes_accepted_samples` | required, weight 2 | The predicate is false on at least 0.8965 of the hidden samples that are not false alarms. |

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
python3 bench/graders/grade.py f7-pwm-master-pred-late-enable-b <submission-dir>
```
