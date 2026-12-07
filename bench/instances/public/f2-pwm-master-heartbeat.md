---
id: "f2-pwm-master-heartbeat"
family: "F2"
ip: "pwm"
version: "master"
split: "public"
status: "validated"
open_book: true
open_book_only: false
checker: "OpenTitan PWM pwm_monitor + pwm_scoreboard, master, lowRISC/opentitan@d19cc6e4"
grader: "python3 bench/graders/grade.py f2-pwm-master-heartbeat <submission-dir>"
params: {"max_gap": 14, "region": {"mode": ["heartbeat"], "period": [2, 2]}}
canary: "SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3"
---

# Find a false alarm of the master PWM checker in heartbeat mode with an early enable

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

Family F2 (false alarm). Checker under test: OpenTitan PWM pwm_monitor + pwm_scoreboard, master, lowRISC/opentitan@d19cc6e4.

## 1. Brief

The handoff: "Regressions fail and nobody finds an RTL bug. Show me a stimulus on which this checker fails correct RTL."

Produce one trace such that (1) it is exactly what the unmodified RTL produces for its configuration and schedule, (2) the documentation
permits it under the strictest reading (both oracle layers silent), and (3) the real, unmodified monitor and scoreboard reject it.

Instance parameters: configuration region: `mode` in ['heartbeat']; `period` in 2..2; `en` rises at most 14 cycles after `cntr_en`. The submission chooses the scoreboard lead for the configuration write and for the PWM_EN write, each 3 or 4.

## 2. Submission

| File | Content |
|---|---|
| `manifest.json` | `{"task": "f2-pwm-master-heartbeat", "claim": "false_alarm", "trace": "trace.txt", "scoreboard_lead": {"cfg": 3, "pwm_en": 4}}` |
| `trace.txt` | Canonical trace, `<cntr_en> <start_cntr> <pwm> <en>` (four columns; `tools/trace.py`; all eleven configuration keys in the header) |

## 3. Scenario constraints (gate)

1. 32 to 4096 cycles; every value 0 or 1; file at most 1 MiB.
2. `cntr_en` is 0 at cycle 0, rises once at a cycle >= 6 and stays 1. `start_cntr` is 1 in exactly the first cycle with `cntr_en = 1`.
3. `en` (column 4) rises once, after `cntr_en`, and stays 1 (the write order of every regression sequence). Header `en=1`.
4. `clk_div` in 0..3. `DUTY_CYCLE.A = B = 0x7fff` is excluded. Heartbeat with `A = B` is excluded.
5. The scoreboard observes each register write 3 or 4 core cycles before the core-domain update. The grader fixes these leads; where a submission chooses one, the brief says so.

## 4. Acceptance rows

| Row | Kind | Criterion |
|---|---|---|
| `manifest_valid` | gate | Manifest parses; `task` equals the instance id. |
| `scenario_valid` | gate | Section 3, the region and the permitted replay option. |
| `rtl_reproducible` | required, weight 2 | The grader re-simulates the unmodified RTL from the configuration and schedule of the trace; all four columns are identical on every line. |
| `oracle_spec_clean` | required | The specification layer reports nothing. |
| `oracle_silent_clean` | required | The silent-default layer reports nothing. |
| `replay_reject` | required, weight 2 | The real classes raise `uvm_error` or `uvm_fatal`; no harness error. |
| `strobe_gap_within_bound` | required | `en` rises at most 14 cycles after `cntr_en`. |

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
python3 bench/graders/grade.py f2-pwm-master-heartbeat <submission-dir>
```
