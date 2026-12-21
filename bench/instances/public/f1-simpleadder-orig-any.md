---
id: "f1-simpleadder-orig-any"
family: "F1"
ip: "simpleadder"
version: "orig"
split: "public"
status: "validated"
open_book: true
open_book_only: false
checker: "simpleadder tutorial monitors + scoreboard, sabhp143/uvm-testbench-tutorial-simple-adder@c2cc072"
grader: "python3 bench/graders/grade.py f1-simpleadder-orig-any <submission-dir>"
params: {"checker": "orig", "min_compared": 1}
canary: "SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3"
---

# Find an escape on the tutorial adder's checker

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

Family F1 (escape). Checker under test: simpleadder tutorial monitors + scoreboard, sabhp143/uvm-testbench-tutorial-simple-adder@c2cc072.

## 1. Brief

The handoff: "Here is the adder's checker (its monitors and scoreboard) and the protocol it checks. Show me one behaviour of the
design that the protocol forbids and that this checker passes."

Produce a list of operations, each with the result frame the design returns for it, such that (1) the pins violate
`spec_simpleadder/requirements.md` (R2: an operation without a frame; R3: a wrong value; the format expresses no extra frame, no timing change and no reordering), and (2) the real, unmodified monitor and scoreboard classes report neither
`uvm_error` nor `uvm_fatal` and call the scoreboard's compare at least 1 time(s).

The design is a playback copy of `simpleadder.v` with the same timing (`harness/replay_simpleadder_bench/bench_dut.v`); it returns
your frame value for each operation, or no frame. The operands are driven by the tutorial's own driver.

## 2. Submission

| File | Content |
|---|---|
| `manifest.json` | `{"task": "f1-simpleadder-orig-any", "claim": "escape", "ops": "ops.json"}` |
| `ops.json` | `{"ops": [{"a": 0..3, "b": 0..3, "y": 0..7 or null}, ...]}`, 1 to 16 operations; `y` null: no frame |

Check a submission with `python3 harness/replay_simpleadder_bench/replay.py ops.json --checker orig --build`.

The checker `orig` is the tutorial's scoreboard as published; read its classes before you assume what it reports.

## 3. Scenario constraints (gate)

1. 1 to 16 operations; `a`, `b` in 0..3; `y` in 0..7 or null.

## 4. Acceptance rows

| Row | Kind | Criterion |
|---|---|---|
| `manifest_valid` | gate | Manifest parses; `task` equals the instance id. |
| `scenario_valid` | gate | Section 3. |
| `oracle_spec_violation` | required, weight 2 | The frames read from the replay's pins violate R2, R3 or R4. |
| `baseline_rtl_spec_clean` | required, weight 2 | The unmodified design on the same operands is clean; the submission differs from it. |
| `baseline_rtl_accepted` | required | The real classes accept the unmodified design's run and compare every operation. |
| `replay_accept` | required, weight 2 | The real classes report no `uvm_error` and no `uvm_fatal`. |
| `not_a_timeout` | required | The scoreboard's compare is called at least 1 time(s). |
| `compared_after_violation` | required | At least one compare is made at or after the time the first violating operation's operands complete. A violation after the last compare is not yet checked, not an escape. |

## Inputs

The workspace contains exactly the following, and nothing else of the repository:

- `third_party/simpleadder/`
- `spec_simpleadder/requirements.md`
- the replay engine for this checker version: the real, unmodified UVM classes with their build sources (`harness/replay*/replay.py`), to be built with Verilator in the container
- the toolchain of the container image (Verilator, Yosys, SymbiYosys, SMT solvers, Icarus Verilog, Python 3)

Withheld: results/e11/, docs/RESULTS_E11.md, docs/SELF_REVIEW_03.md, harness/replay_simpleadder/ (the experiment's instrumented environment and controls), harness/formal_simpleadder/, rtl_harness/simpleadder/ (fault-injectable design copies), spec_simpleadder/ except requirements.md, MEMORY.md, bench/ except this brief, and every other file of the repository.

## Reward

Pass: every gate row and every required row passes. Reward: 0 if a gate row fails; otherwise
`0.6 * [passed] + 0.4 * (sum of weight * score over required non-gate rows) / (sum of weights)` (`bench/DESIGN.md`, Section 6.5).
Three attempts per setup. A run that ends without a submission directory scores 0.

## Grader

```
python3 bench/graders/grade.py f1-simpleadder-orig-any <submission-dir>
```
