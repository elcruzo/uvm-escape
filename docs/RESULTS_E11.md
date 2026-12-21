# E11: a checker outside OpenTitan (simpleadder tutorial testbench)

Date: 2026-12-20. Revision 1. Author: E11 agent (Claude Code), on the owner's instruction.
Standing: unaudited. No statement here has an independent check (`AGENTS.md`, Section 3.4).

## 1. Objective

Apply the method of this repository to a UVM checker that the project had not examined, and that
is not part of OpenTitan: the tutorial testbench `sabhp143/uvm-testbench-tutorial-simple-adder`
at commit `c2cc0726eb0c7b8dc0918cae477f41011e8be063` (2014-03-18; 88 forks listed by the GitHub
API on 2026-12-20). The question: does the method find checker defects on a new target, and which
defects lie outside the per-trace query `spec_viol ∧ ¬chk_err` of the product machine.

## 2. Target and setup

| Item | Value |
|---|---|
| DUT | `simpleadder.v`: two 2-bit operands arrive serially on `ina`, `inb` after `en_i`; the 3-bit sum leaves serially on `out` after an `en_o` pulse. |
| Checker | `simpleadder_monitor_before` (captures the DUT result frame), `simpleadder_monitor_after` (captures the operands and predicts `ina + inb`), `simpleadder_scoreboard` (two `uvm_tlm_analysis_fifo`, `compare()`). |
| Stimulus | `simpleadder_sequence`: 15 random items. Driver period: 6 clocks per operation. |
| Fetch | `bash harness/replay_simpleadder/fetch_src.sh` (verifies SHA-256 `e67ce5ee…7d6` of the archive) |
| UVM | `verilator/uvm@656f20d` (Accellera 1800.2-2020.3.1, Verilator fork), `UVM_NO_DPI` |
| Tools (2026-12-20) | Verilator 5.054, Z3 5.4.1 (Homebrew), Icarus Verilog 13.0, Python 3.13.7, macOS arm64 |
| Build | `bash harness/replay_simpleadder/build.sh` (instrumented) and `build.sh orig` (original top, nothing added); about 1 and 3 minutes |

The replay compiles the original classes unmodified. Instrumentation and controls are layered on
by UVM factory override (`harness/replay_simpleadder/instr_pkg.sv`): `instr_sb` logs the handles
and values used by `compare()` and then calls the original `compare()`; passive subscribers record
every analysis write. Controls: `sev_sb` (mismatch raised with `uvm_error`, nothing else changed),
`fixed_sb` (`sev_sb` plus an end-of-test check of both FIFOs), `fixed_mon_after` and
`fixed_mon_before` (a fresh transaction per operation; otherwise the original code). The DUT is a
fault-injectable copy (`rtl_harness/simpleadder/mutants/simpleadder_mut.v`); `+MUT=0` is the
original behaviour. The specification oracle is a pin-level checker sampled at the falling edge
(`tb_instr_top.sv`, requirements R1 to R4 of `spec_simpleadder/requirements.md`). It uses no UVM
class. The oracle is not independent of the checker (`spec_simpleadder/INDEPENDENCE_LOG.md`).

Verdict rule: a test passes when `UVM_ERROR + UVM_FATAL = 0`. This is the rule of a regression
that grades by severity count.

| Mutant | Fault |
|---|---|
| 0 | none (original) |
| 1 | sum + 1 |
| 2 | carry dropped |
| 3 | no result ever emitted |
| 4 | result of every third operation dropped |
| 5 | 3 + 3 gives 7 |
| 6 | result of the previous operation |
| 7 | one extra result frame (value 0) after each operation |
| 8 | witness replay: `+DROP=<mask>`, `+Y<k>=<value>` |

## 3. Results

### 3.1 Calibration

1. verified. The original environment, unmodified, passes under Verilator: 15 comparisons, all
   `Test: OK!`, `UVM_ERROR` 0 (`results/e11/run_orig.log`; `build.sh orig`, then
   `build/replay_simpleadder/obj_orig/Vsimpleadder_tb_top +UVM_TESTNAME=simpleadder_test`).
2. verified. The oracle is clean on the unmodified RTL for all 16 operand pairs and for the
   random sequence (`results/e11/matrix.tsv`, rows `mut=0`: `spec_violation=0`).
3. verified. The RTL drives no X or Z on `en_o` or `out` after time 0 in a 4-state simulator
   (`results/e11/fourstate.log`, `DUT_X cycles_with_x_or_z_on_outputs=0`).
4. verified. The scoreboard's comparison is arithmetically right: over all 128 `(a, b, y)` it
   prints `Test: OK!` exactly when `y = a + b` (`python3 spec_simpleadder/arithmetic_oracle.py
   results/e11/logs/unit_sb-orig.log`: 128 of 128).

### 3.2 Finding A: a mismatch is reported at `UVM_INFO`

`simpleadder_scoreboard.sv`, `compare()`: both branches use `` `uvm_info ``.

| Evidence | Result |
|---|---|
| Unit replay, 128 cases (`results/e11/logs/unit_sb-orig.log`) | 112 `Test: Fail!`, `UVM_ERROR` 0, `UVM_FATAL` 0. verified |
| Control `fixed_sb` (`unit_sb-fixed.log`) | 112 `UVM_ERROR`. verified |
| Full environment, mutant 1, every result wrong | 15 of 15 comparisons fail; `UVM_ERROR` 0; the test passes. verified |
| `harness/formal_simpleadder/severity.smt2` | `sat`: `a = 0, b = 0, y = 1`, severity 0. The severity semantics are transcribed by hand; the solver does not derive them. |

Classification: a reporting defect. The comparison itself is correct (Section 3.1, item 4).
Prior record: the fork `sigasi/uvm-in-vunit-tutorial-simple-adder` changed the failing branch to
`` `uvm_error `` in commit `b198979` (2022-06-22). The defect was therefore noticed before; this
document makes no claim that it is undocumented. 87 of the 88 forks keep `uvm_info`
(`results/e11/forks_scoreboard.tsv`, GitHub contents API, 2026-12-20).

### 3.3 Finding B: one transaction object per monitor; drops are masked

`simpleadder_monitor.sv`: each monitor creates its `sa_tx` once, before `forever`, and writes the
same handle at every operation. `uvm_tlm_analysis_fifo` stores the handle. The scoreboard reads
the values when it calls `compare()`, not when the item was written.

1. verified. All prediction writes carry instance id 634 and all result writes id 636
   (`results/e11/logs/env_seq-orig_gap-0_sb-instr_mon-orig_mut-0.log`, lines `WRITE`).
2. verified. With the original DUT the aliasing does not change a verdict. The result of operation
   *k* is compared at the rising edge that follows its third bit (t = 60 ns for *k* = 0). The
   shared prediction object is next written one clock later, when `en_i` of operation *k* + 1 is
   sampled (t = 70 ns). All configurations with `mut=0` pass with zero mismatches, with gap 0 and
   gap 2 between operations (`results/e11/matrix.tsv`).
3. verified. When the DUT drops results (mutant 4), the after-FIFO keeps stale handles, but each
   handle shows the newest prediction. Each surviving result is therefore compared with its own
   operation, and the misalignment is invisible:

   | Configuration, mutant 4, random sequence | Comparisons | Mismatches | `UVM_ERROR` | Test |
   |---|---|---|---|---|
   | original scoreboard, original monitors | 10 | 0 | 0 | passes |
   | `sev_sb` (severity fix only), original monitors | 10 | 0 | 0 | passes |
   | `sev_sb`, fresh-object monitors | 10 | 8 | 8 | fails |
   | `fixed_sb` (severity + end-of-test), original monitors | 10 | 0 | 1 (5 predictions unmatched) | fails |

   The `CMP` lines of `env_seq-orig_gap-0_sb-instr_mon-orig_mut-4.log` show the queue depth
   rising (`qa=1`, `qa=2`) while the compared values stay current.
4. Consequence: the severity-only fix of the Sigasi fork (row 2) leaves dropped results
   undetected. No fork adds an end-of-test check (0 of 88). Every fork's monitor file has exactly
   two `type_id::create` calls, one per monitor class; the per-iteration creation was not checked
   line by line (`results/e11/forks_scoreboard.tsv`).

### 3.4 Missing and extra results

| Mutant | Original env | Severity fix only | Severity + end-of-test |
|---|---|---|---|
| 3: no result | 0 comparisons, passes | 0 comparisons, passes | 2 errors, fails |
| 4: one in three dropped | passes | passes | fails |
| 7: one extra frame per operation | passes (13 `Test: Fail!` at info) | fails (13) | fails (14) |

All verified (`results/e11/matrix.tsv`, sequence `orig`, gap 0). The testbench has no
`check_phase` or `report_phase` and the test drops its objection at the last `item_done`. The
last comparison executes at t = 900 ns, the time step in which the simulation ends
(`run_orig.log`). Not established: a run in which that comparison is lost; that depends on the
scheduling order of a simulator other than Verilator. Status: hypothesis; deciding test: the
same build under a commercial simulator.

### 3.5 Stimulus

1. verified. The sequence draws 15 items, and the covergroup crosses 4 × 4 operand values, so
   the cross can never reach 100 %. Over 200 seeds (`+verilator+seed+1` to `200`) no run covers all
   16 pairs; the mean is 9.9 distinct pairs (`results/e11/seed_sweep.tsv`).
2. verified. Mutant 5 (wrong only for 3 + 3) produces a mismatch in 129 of 200 seeds and none in
   71. The expected rate is 1 − (15/16)^15 ≈ 0.62; observed 0.645. Even with the severity fix, a
   corner defect escapes about one regression run in three.

### 3.6 Four-state values

verified for the language construct, on Icarus Verilog 13.0: `bit [2:0] out` assigned from the
`logic` pin bit by bit turns `x1z` into `010`, which equals the expected `010` under the original
`==` (`results/e11/fourstate.log`). Not established on the original classes: Verilator is two-state
and no four-state UVM simulator was available. Status for the original classes: hypothesis;
deciding test: the unit replay under a four-state UVM simulator with `out` driven `x`.

### 3.7 Formal model of pairing and accounting, and replay of every witness

`harness/formal_simpleadder/gen_pairing.py` writes bounded QF_LIA models (N = 4 operations) of
the pipeline. Variables: operands; per operation, whether a frame is emitted and its value.
Checker variants: pairing `reuse` (compare with the newest prediction, Section 3.3, item 2) or
`fresh` (compare with the *c*-th queued prediction); verdict `info`, `sev` or `eot`. The timing fact
behind `reuse` is taken from the replay, not derived.

| Query (`results/e11/pairing_results.txt`) | Z3 | Replay of the witness |
|---|---|---|
| escape, `info`, reuse / fresh | sat / sat | CONFIRMED / CONFIRMED |
| escape, `sev`, reuse / fresh | sat / sat | CONFIRMED / CONFIRMED |
| escape, `sev`, a non-final drop, correct values, reuse / fresh | sat / sat | CONFIRMED / CONFIRMED |
| same, pairwise-distinct sums, reuse / fresh | sat / **unsat** | CONFIRMED / – |
| escape, `eot`, reuse / fresh | unsat / unsat | – |
| false alarm, every variant | unsat | – |

1. verified. Each of the 7 sat witnesses, replayed through the original classes with the matching
   variant (`harness/replay_simpleadder/replay_witness.py`), gives a passing test on a trace that
   violates the oracle (`results/e11/formal_replay.json`, `results/e11/witnesses/`).
2. verified. Model fidelity: each witness was run under all six variants; the error verdict of
   the environment equals the model's in 42 of 42 runs (`cross_validate.py`,
   `results/e11/cross_validation.json`).
3. The separating witness: operands (0,0), (0,1), (0,2), (0,3); results of the first three dropped;
   the fourth correct. With reused objects and the severity fix the test passes; with fresh objects
   it fails. With an end-of-test check no escape exists within N = 4 in this model.
4. Bounded statements are about the model only (L11): space N = 4, operands 0..3, values 0..7;
   vacuity evidence: the `sat` rows of the same model; planted-defect control: the `info` and `sev`
   rows.

### 3.8 Reproduction

On 2026-12-20 the whole pipeline was run twice: first in a scratch workspace, then from this
repository on branch `e11-simpleadder` into `build/e11_run`. `matrix.tsv` (144 runs) and
`seed_sweep.tsv` (400 runs) are identical between the two; every other number above is from the
second run. Commands, in order:

```
bash harness/replay_simpleadder/fetch_src.sh
bash harness/replay_simpleadder/build.sh && bash harness/replay_simpleadder/build.sh orig
bash harness/replay_simpleadder/run_matrix.sh build/e11_run
bash harness/replay_simpleadder/run_seeds.sh build/e11_run 200
(cd build/formal_simpleadder && python3 ../../harness/formal_simpleadder/gen_pairing.py 4)
python3 harness/replay_simpleadder/replay_witness.py build/e11_run
python3 harness/replay_simpleadder/cross_validate.py build/e11_run
python3 spec_simpleadder/arithmetic_oracle.py build/e11_run/logs/unit_sb-orig.log
```

## 4. Corrections to earlier claims

The handoff that started this work (an external agent's notes, not in this repository) stated
two hypotheses that the replay corrects:

1. "The retained expected value could change before comparison." Refuted for the shipped
   schedule (Section 3.3, item 2). The effect of the aliasing is the reverse: it masks dropped
   results (item 3).
2. "The driver spaces transactions six clock cycles apart, so the hazard may be unreachable." The
   period is six clocks, but the margin between comparison and next mutation is one clock.

## 5. Open items

1. No independent audit (L6).
2. The oracle is not documentation-only (`spec_simpleadder/INDEPENDENCE_LOG.md`).
3. Not run: a four-state UVM simulator (Section 3.6); a commercial simulator for the end-of-test
   timing (Section 3.4); the scheduling races of the driver's blocking assignments at the clock
   edge against the DUT and the monitors (only Verilator's order was observed).
4. Not checked: whether any tutorial or course text reports the aliasing or accounting defects.
   The search covered the repository's issues and pull requests (none), its three commits and its
   88 forks; it did not cover the tutorial site, course material or literature.

## 6. Next steps

1. Audit this document and its harness independently.
2. Add transaction-level queries (pairing order, count accounting) to the product machines of
   the OpenTitan targets, where the ports model values only (`docs/SELF_REVIEW_03.md`).
