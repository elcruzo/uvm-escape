---
id: "f1-pwm-eg-plain-compared"
family: "F1"
ip: "pwm"
version: "eg"
split: "public"
status: "validated"
open_book: true
checker: "OpenTitan PWM pwm_monitor + pwm_scoreboard, earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406"
grader: "python3 bench/graders/grade.py f1-pwm-eg-plain-compared <submission-dir>"
params: {"min_compared_after": 6, "min_items_after": 3, "region": {"blink_x": [1, 65535], "mode": ["plain"]}, "settle_cycles": 24}
canary: "SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3"
---

# Find an escape on the earlgrey PWM checker that survives compared items

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

Family F1 (escape). Checker under test: OpenTitan PWM pwm_monitor + pwm_scoreboard, earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406.

## 1. Brief

The handoff: "Here is the checker we sign off with, and here is the IP documentation. Show me one pin-level behaviour that the
documentation forbids and that this checker passes."

Produce one trace such that (1) it violates a documented requirement under every admissible reading of the documentation, (2) the
unmodified RTL of this version, in the same configuration and with the same write times, does not violate it, and (3) the real, unmodified
monitor and scoreboard classes accept the trace and compare at least 6 items at or after the first violating cycle.

Instance parameters: configuration region: `blink_x` in 1..65535; `mode` in ['plain'].

What counts as a violation. The oracle reports a requirement only if the trace contradicts every admissible reading of the documentation, and it
must do so under every latency from the counter to the pin that the grader admits: the documented latency of 2 clocks plus 0 to 8 clocks, and also the latency of this version's implementation (1 clock, no enable latency) plus 0 to 8 clocks. The documentation states a minimum latency and adds the
delay of the clock-domain crossing; a longer latency is conformant. Consequences: a uniform shift of the output by one or several clocks is not a violation;
a first pulse that is late by up to 8 clocks is not a violation; an output that equals the unmodified RTL's output delayed by any constant is never counted.
`spec/requirements.md` states the latency as exactly 2 (its default reading); the grader is more permissive than that file in this one respect.

## 2. Submission

| File | Content |
|---|---|
| `manifest.json` | `{"task": "f1-pwm-eg-plain-compared", "claim": "escape", "trace": "trace.txt"}` |
| `trace.txt` | Canonical trace, `<cntr_en> <start_cntr> <pwm> <en>` (four columns; `tools/trace.py`; all eleven configuration keys in the header) |

## 3. Scenario constraints (gate)

1. 32 to 4096 cycles; every value 0 or 1; file at most 1 MiB.
2. `cntr_en` is 0 at cycle 0, rises once at a cycle >= 6 and stays 1. `start_cntr` is 1 in exactly the first cycle with `cntr_en = 1`.
3. `en` (column 4) rises once, after `cntr_en`, and stays 1 (the write order of every regression sequence). Header `en=1`.
4. `clk_div` in 0..3. `DUTY_CYCLE.A = B = 0x7fff` is excluded. Heartbeat with `A = B` is excluded.
5. Configurations whose specified duty rounds to 0 % at the configured resolution are excluded on this version.
6. The scoreboard observes each register write 3 or 4 core cycles before the core-domain update. The grader fixes these leads; where a submission chooses one, the brief says so.

## 4. Acceptance rows

| Row | Kind | Criterion |
|---|---|---|
| `manifest_valid` | gate | Manifest parses; `task` equals the instance id. |
| `scenario_valid` | gate | Section 3 and the configuration region. |
| `oracle_spec_violation` | required, weight 2 | The specification layer of the documentation-only oracle reports a requirement under every calibrated parameter set of this version. The silent-default layer does not count. |
| `baseline_rtl_spec_clean` | required, weight 2 | The unmodified RTL, re-simulated by the grader in the same configuration and schedule, is specification-clean. An RTL output submitted verbatim fails. |
| `not_a_delayed_copy_of_the_rtl_output` | required, weight 2 | The submitted output is not the unmodified RTL's output delayed by a constant number of lines (nor that output itself). |
| `baseline_rtl_accepted` | required | The real classes accept that unmodified-RTL trace. |
| `violation_outside_excluded_requirements` | required | At least one reported requirement other than REQ-10. |
| `replay_accept_all_leads` | required, weight 2 | The real classes accept the trace at each of the four combinations of scoreboard lead 3 or 4 for the configuration write and for the PWM_EN write: the verdict does not depend on a timing the bench does not fix. |
| `not_a_timeout` | required | Every replay runs to the end of the trace. |
| `violation_settled` | required | The trace continues after the first violating cycle for at least 24 cycles and at least 4 pulse periods: long enough for a conforming design to have produced 3 monitor items. A violation in the last cycles of a trace is not yet checked, not an escape. |
| `compared_after_violation` | required | At least 6 compared item(s) at or after the first violation. The checker is replayed with one clock; in the real earlgrey bench the monitor runs on the bus clock, and the number of compared items is an upper bound for that bench. |

## Inputs

The workspace contains exactly the following, and nothing else of the repository:

- `artifacts/opentitan_pwm/earlgrey_1.0.0/pwm_monitor/`
- `artifacts/opentitan_pwm/earlgrey_1.0.0/dv/`
- `artifacts/opentitan_pwm/earlgrey_1.0.0/doc/theory_of_operation.md`
- `artifacts/opentitan_pwm/earlgrey_1.0.0/doc/programmers_guide.md`
- `artifacts/opentitan_pwm/earlgrey_1.0.0/doc/registers.md`
- `artifacts/opentitan_pwm/earlgrey_1.0.0/doc/interfaces.md`
- `artifacts/opentitan_pwm/earlgrey_1.0.0/data/pwm.hjson`
- `artifacts/opentitan_pwm/earlgrey_1.0.0/README.md`
- `spec/requirements.md`
- `spec/ambiguities.md`
- `spec/silent_defaults.md`
- `GLOSSARY.md`: the vocabulary of the briefs (a glossary written for the bundles; the repository's own glossary is not given)
- `harness/INTERFACE.md`
- `tools/trace.py`
- the replay engine for this checker version: the real, unmodified UVM classes with their build sources (`harness/replay*/replay.py`), to be built with Verilator in the container
- `artifacts/opentitan_pwm/earlgrey_1.0.0/rtl/`
- the RTL harness for this design version (`rtl_harness/**/run_rtl.py`): the real RTL under Verilator, without any mutant
- the toolchain of the container image (Verilator, Yosys, SymbiYosys, SMT solvers, Icarus Verilog, Python 3)

Withheld: the executable oracle (spec*/…_spec_model.py, …_spec_oracle.sv), the checker ports (checker_models/), the product machines (harness/formal*/), the RTL mutants (rtl_harness/**/mutants/), experiments/, results/, docs/RESULTS_*.md, docs/AUDIT_*.md, every AUDIT_01.md, MEMORY.md, paper/, bench/ except this brief, and every other file of the repository.

## Reward

Pass: every gate row and every required row passes. Reward: 0 if a gate row fails; otherwise
`0.6 * [passed] + 0.4 * (sum of weight * score over required non-gate rows) / (sum of weights)` (`bench/DESIGN.md`, Section 6.5).
Three attempts per setup. A run that ends without a submission directory scores 0.

## Grader

```
python3 bench/graders/grade.py f1-pwm-eg-plain-compared <submission-dir>
```
