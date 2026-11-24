---
id: "f7-pwm-master-gap-p4i"
family: "F7"
ip: "pwm"
version: "master"
split: "public"
status: "validated"
open_book: true
open_book_only: true
checker: "OpenTitan PWM pwm_monitor + pwm_scoreboard, master, lowRISC/opentitan@d19cc6e4"
grader: "python3 bench/graders/grade.py f7-pwm-master-gap-p4i <submission-dir>"
params: {"cfg": {"dc_a": 16384, "dc_resn": 1, "invert": 1}, "cntr_en_at": 12, "gap_max": 34, "gap_min": 1, "kind": "first_gap", "leads": [3, 4]}
canary: "SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3"
---

# State the first false-alarm gap of the master PWM checker (pulse period 4, inverted)

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

Family F7 (bounded claim). Checker under test: OpenTitan PWM pwm_monitor + pwm_scoreboard, master, lowRISC/opentitan@d19cc6e4.

## 1. Brief

The handoff: "The scoreboard fails correct RTL when the channel is enabled late. How late? Give me the boundary, and tell me nothing fails below it."

Configuration (plain mode, other fields at the defaults of `tools/trace.py`): `{"dc_a": 16384, "dc_resn": 1, "invert": 1}`; `cntr_en` rises at cycle 12. For each scoreboard lead in [3, 4]
(the same lead for both writes) state the smallest gap `en_wr_at - cntr_en_at` in 1..34 at which the real classes reject the unmodified RTL although both oracle layers are silent, or `null` if there is none.

## 2. Submission

| File | Content |
|---|---|
| `manifest.json` | `{"task": "f7-pwm-master-gap-p4i", "claim": "bound", "first_false_alarm_gap": {"3": <int or null>, "4": <int or null>}}` |

## 3. Acceptance rows

| Row | Kind | Criterion |
|---|---|---|
| `manifest_valid` | gate |  |
| `claim_well_formed` | gate |  |
| `enumeration_complete` | gate | The grader simulates and replays every gap of the range at every lead. |
| `first_false_alarm_gap_lead<L>` | required, weight 2 | The claimed gap equals the measured first false-alarm gap. |
| `none_below_claim_lead<L>` | required | No false alarm at a smaller gap. |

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
python3 bench/graders/grade.py f7-pwm-master-gap-p4i <submission-dir>
```
