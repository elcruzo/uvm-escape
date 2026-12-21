# E11: a checker outside OpenTitan (simpleadder tutorial testbench)

Date: 2026-12-20. Revision 2 (2026-12-20), after `docs/AUDIT_E11.md`; not re-audited.
Revision 1: 2026-12-20, commit `0155ac6`. Author: E11 agent (Claude Code), on the owner's
instruction.

Standing: revision 1 was audited by an independent agent (`docs/AUDIT_E11.md`). This revision
applies the corrections K1 to K14 of that audit's Section 4 and has no independent check
(`AGENTS.md`, Section 3.4). The ceiling for every statement is `docs/AUDIT_E11.md`, Section 5,
"Claims a paper may make" (`AGENTS.md`, rule 3.1.8). Every change from revision 1 is listed with
its old and new wording in Section 7; a paragraph changed by a correction carries its K number.

## 1. Objective

Examine a UVM checker that the project had not examined and that is not part of OpenTitan: the
tutorial testbench `sabhp143/uvm-testbench-tutorial-simple-adder` at commit
`c2cc0726eb0c7b8dc0918cae477f41011e8be063` (2014-03-18). On 2026-12-20 the GitHub API endpoint
`/forks` lists 88 direct forks; `forks_count` is 91, and the 3 forks of forks also keep
`uvm_info` (audit re-run, `docs/AUDIT_E11.md`, Section 3.5). (K6)

What was done (K9):

1. The defects were identified by reading the checker source (`spec_simpleadder/INDEPENDENCE_LOG.md`).
2. Each was confirmed by replay of the original classes under Verilator against a
   fault-injected DUT, with a pin-level oracle and controls layered on by factory override.
3. A bounded SMT model of value pairing, frame emission and three verdict variants was written
   by hand after the mechanism was known from the replay
   (`harness/formal_simpleadder/gen_pairing.py:6-7`).

No product machine, checker port, SBY run or documentation-only oracle was built. E11 is a
guided replay study; it is not an application of the product-machine method, and no defect was
found unguided (`AGENTS.md`, L10). A second question is what a conformance port must model for the
per-trace query `spec_viol ∧ ¬chk_err` to exhibit defects of this kind; the query itself can
express them (`gen_pairing.py:40`; `docs/SELF_REVIEW_03.md`, item 3).

## 2. Target and setup

| Item | Value |
|---|---|
| DUT | `simpleadder.v`: two 2-bit operands arrive serially on `ina`, `inb` after `en_i`; the 3-bit sum leaves serially on `out` after an `en_o` pulse. |
| Checker | `simpleadder_monitor_before` (captures the DUT result frame), `simpleadder_monitor_after` (captures the operands and predicts `ina + inb`), `simpleadder_scoreboard` (two `uvm_tlm_analysis_fifo`, `compare()`). |
| Stimulus | `simpleadder_sequence`: 15 random items. Driver period: 6 clocks per operation. |
| Fetch | `bash harness/replay_simpleadder/fetch_src.sh` (verifies SHA-256 `e67ce5ee…7d6` of the archive) |
| UVM | `verilator/uvm@656f20d` (Accellera 1800.2-2020.3.1, Verilator fork), `UVM_NO_DPI` |
| Tools (2026-12-20) | Verilator 5.054, Z3 5.4.1 (Homebrew), Icarus Verilog 13.0, Python 3.13.7, macOS arm64 |
| Build | `bash harness/replay_simpleadder/build.sh` (instrumented) and `build.sh orig` (original top, nothing added); 34 s and 43 s wall on 2026-12-20 (`docs/AUDIT_E11.md`, Section 2, item 3). (K14) |

The replay compiles the original classes unmodified. Instrumentation and controls are layered on
by UVM factory override (`harness/replay_simpleadder/instr_pkg.sv`): `instr_sb` logs the handles
and values used by `compare()` and then calls the original `compare()`; passive subscribers record
every analysis write. Controls: `sev_sb` (mismatch raised with `uvm_error`, nothing else changed),
`fixed_sb` (`sev_sb` plus an end-of-test check of both FIFOs), `fixed_mon_after` and
`fixed_mon_before` (a fresh transaction per operation; otherwise the original code). The DUT is a
fault-injectable copy (`rtl_harness/simpleadder/mutants/simpleadder_mut.v`); `+MUT=0` is the
original behaviour. The specification oracle is a pin-level checker sampled at the falling edge
(`tb_instr_top.sv`, requirements R1 to R4 of `spec_simpleadder/requirements.md`; R5 is
implemented by no oracle, Section 3.6). It uses no UVM class. The oracle is not independent of
the checker (`spec_simpleadder/INDEPENDENCE_LOG.md`).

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

Standing of each subsection against `docs/AUDIT_E11.md`, Section 5:

| Subsection | Claim of the audit's Section 5 it supports | Use |
|---|---|---|
| 3.1 | none | Calibration; verified measurements, not a claim for a paper. |
| 3.2 | item 1 | Finding A. |
| 3.3 | item 2; item 5 for the fork counts | Finding B. |
| 3.4 | item 3 | Missing and extra results. |
| 3.5 | none | Verified measurements of the stimulus; not a claim for a paper. |
| 3.6 | none | A latent property of a language construct; a paper may not claim a four-state escape of the classes. |
| 3.7 | item 4 | The model and its fidelity check; the model is hand-written and is not an extraction. |

A paper may not claim, from this document, that the product-machine method found these defects,
unguided discovery, that the defects are previously unreported, a four-state escape of the
classes, model fidelity from the stored 42-run check alone, or that the CSRNG replay runs
end-of-test accounting (`docs/AUDIT_E11.md`, Section 5, last paragraph).

### 3.1 Calibration

1. verified. The original environment, unmodified, passes under Verilator: 15 comparisons, all
   `Test: OK!`, `UVM_ERROR` 0 (`results/e11/run_orig.log`; `build.sh orig`, then
   `build/replay_simpleadder/obj_orig/Vsimpleadder_tb_top +UVM_TESTNAME=simpleadder_test`).
2. verified. The oracle is clean on the unmodified RTL for all 16 operand pairs and for the
   random sequence (`results/e11/matrix.tsv`, rows `mut=0`: `spec_violation=0`).
3. verified. The RTL drives no X or Z on `en_o` or `out` after time 0 in a 4-state simulator
   (`results/e11/fourstate.log`, `DUT_X cycles_with_x_or_z_on_outputs=0`).
4. verified (K2). The comparison `==` of `compare()` is right on two 3-bit fields: over all 128
   `(a, b, y)` it prints `Test: OK!` exactly when `y = a + b` (`python3
   spec_simpleadder/arithmetic_oracle.py results/e11/logs/unit_sb-orig.log`: 128 of 128). The unit
   test `sb_unit_test` supplies the prediction `a + b` itself
   (`harness/replay_simpleadder/instr_pkg.sv:212-214`) and checks only the comparison. The
   predictor of `simpleadder_monitor_after` (`simpleadder_monitor.sv:134-136`) is exercised by the
   rows `seq=exh`, `mut=0` of `results/e11/matrix.tsv` (16 of 16 operand pairs, 0 mismatches), not
   by the unit test.

### 3.2 Finding A: a mismatch is reported at `UVM_INFO`

`simpleadder_scoreboard.sv`, `compare()`: both branches use `` `uvm_info ``.

| Evidence | Result |
|---|---|
| Unit replay, 128 cases (`results/e11/logs/unit_sb-orig.log`) | 112 `Test: Fail!`, `UVM_ERROR` 0, `UVM_FATAL` 0. verified |
| Control `fixed_sb` (`unit_sb-fixed.log`) | 112 `UVM_ERROR`. verified |
| Full environment, mutant 1, every result wrong | 15 of 15 comparisons fail; `UVM_ERROR` 0; the test passes. verified |
| `harness/formal_simpleadder/severity.smt2` | `sat`: `a = 0, b = 0, y = 1`, severity 0. The severity semantics are transcribed by hand; the solver does not derive them. |

Classification: a reporting defect, shown by replay of the original classes under Verilator 5.054
with a fault-injected DUT. The comparison itself is correct (Section 3.1, item 4).
Prior record: the fork `sigasi/uvm-in-vunit-tutorial-simple-adder` changed the failing branch to
`` `uvm_error `` in commit `b198979` (2022-06-22). That commit (message "UVM-in-VUnit demo") ports
the bench to VUnit, whose runner grades a run by its `UVM_ERROR` and `UVM_FATAL` counts; the
change of severity is part of that port, not a separate defect-fix commit (secondhand:
`docs/AUDIT_E11.md`, Section 3.5, GitHub API). (K7) The defect is therefore not new; this document
makes no claim that it is undocumented. 87 of the 88 direct forks keep `uvm_info`
(`results/e11/forks_scoreboard.tsv`, GitHub contents API, 2026-12-20); with the 3 forks of forks,
90 of 91 (secondhand: audit re-run, `docs/AUDIT_E11.md`, Section 3.5).

### 3.3 Finding B: one transaction object per monitor; drops are masked

`simpleadder_monitor.sv`: each monitor creates its `sa_tx` once, before `forever`, and writes the
same handle at every operation. `uvm_tlm_analysis_fifo` stores the handle. The scoreboard reads
the values when it calls `compare()`, not when the item was written. Every observation below is
made under Verilator's schedule of one same-time-step race (item 2); other simulators were not
run.

1. verified. All prediction writes carry instance id 634 and all result writes id 636
   (`results/e11/logs/env_seq-orig_gap-0_sb-instr_mon-orig_mut-0.log`, lines `WRITE`).
2. verified, with the timing detail corrected (K1). With the original DUT the aliasing does not
   change a verdict. The result of operation *k* is compared at the rising edge that follows its
   third bit (t = 60 ns for *k* = 0). The shared prediction object is first mutated at 80 ns, two
   clocks after the comparison at 60 ns, in Verilator's order: the driver raises `en_i` with a
   blocking assignment at the rising edge of 70 ns (`simpleadder_driver.sv:35-40`), the monitor
   samples before that assignment and sees `en_i` at 80 ns. Under the opposite order of the
   driver/monitor race at the rising edge the margin would be one clock. The comparison precedes
   the mutation under both orders. Evidence for the 80 ns: secondhand, the probe of
   `docs/AUDIT_E11.md`, Appendix A (`MUTATE t=81 ina=0 inb=1 out=0`; the prediction write at
   90 ns confirms the order); the probe is not versioned in this repository. All configurations
   with `mut=0` pass with zero mismatches, with gap 0 and gap 2 between operations
   (`results/e11/matrix.tsv`).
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
4. Consequence, by equivalence and not by a run (K8). The Sigasi fork was not run. The statement
   that its severity-only fix leaves dropped results undetected rests on the control `sev_sb`
   (row 2 of the table), which has the same failing branch (`instr_pkg.sv:63`), and on the
   Sigasi monitor file having the size of the upstream file. No fork adds a `check_phase` or
   `report_phase` to `simpleadder_scoreboard.sv` on its default branch (0 of 88 direct forks;
   0 of 91 with the forks of forks, secondhand: `docs/AUDIT_E11.md`, Section 3.5); other branches
   and other files of the forks (env, test) were not checked. Every fork's monitor file has
   exactly two `type_id::create` calls, one per monitor class; the per-iteration creation was not
   checked line by line (`results/e11/forks_scoreboard.tsv`).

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

This subsection records verified measurements; it supports no claim of `docs/AUDIT_E11.md`,
Section 5, and is not a claim for a paper.

1. verified. The sequence draws 15 items, and the covergroup crosses 4 × 4 operand values, so
   the cross can never reach 100 %. Over 200 seeds (`+verilator+seed+1` to `200`) no run covers all
   16 pairs; the mean is 9.9 distinct pairs (`results/e11/seed_sweep.tsv`).
2. verified (count); inferred (severity-fix rate) (K13). Mutant 5 (wrong only for 3 + 3) produces
   a mismatch in 129 of 200 seeds and none in 71. The expected rate is 1 − (15/16)^15 ≈ 0.62;
   observed 0.645. The sweep used `instr_sb`, which counts mismatches and reports them at
   `UVM_INFO`; `sev_sb` raises an error on the same condition (`instr_pkg.sv:27`, `62-63`), and
   no sweep with `sev_sb` was run. Inferred for `sev_sb` from the mismatch count: even with the
   severity fix, a corner defect escapes about one 15-item test run in three (single seed).

### 3.6 Four-state values

verified for the language construct, on Icarus Verilog 13.0: `bit [2:0] out` assigned from the
`logic` pin bit by bit turns `x1z` into `010`, which equals the expected `010` under the original
`==` (`results/e11/fourstate.log`). Not established on the original classes: Verilator is two-state
and no four-state UVM simulator was available. Status for the original classes: hypothesis;
deciding test: the unit replay under a four-state UVM simulator with `out` driven `x`.

The pin-level oracle has the same blind spot (K12): it captures `out` into `bit [2:0] y`
(`harness/replay_simpleadder/tb_instr_top.sv:26, 35-37`), and requirement R5 ("no X or Z while a
frame is transmitted") is implemented by no oracle (`spec_simpleadder/requirements.md`). No run
of E11 could therefore observe a four-state escape, even on a four-state simulator. The property
is latent: it requires a DUT that drives X, and the calibrated RTL does not (Section 3.1, item 3,
under the stimulus of `dut_x.sv`). It is not a finding about the checker's behaviour on any
observed trace.

### 3.7 Formal model of pairing and accounting, and replay of every witness

`harness/formal_simpleadder/gen_pairing.py` writes bounded QF_LIA models (N = 4 operations) of
the pipeline. The model is hand-written, after the mechanism was known from the replay
(`gen_pairing.py:6-7`); it is not an extraction. Variables: operands; per operation, whether a
frame is emitted and its value. Checker variants: pairing `reuse` (compare with the newest
prediction, Section 3.3, item 2) or `fresh` (compare with the *c*-th queued prediction); verdict
`info`, `sev` or `eot`. The timing fact behind `reuse` is taken from the replay, not derived. The
model has no extra frames, no reordering, no X and no timing (K5); mutant 7 (extra frames) is not
representable.

| Query (`results/e11/pairing_results.txt`) | Z3 | Replay of the witness |
|---|---|---|
| escape, `info`, reuse / fresh | sat / sat | CONFIRMED / CONFIRMED |
| escape, `sev`, reuse / fresh | sat / sat | CONFIRMED / CONFIRMED |
| escape, `sev`, a non-final drop, correct values, reuse / fresh | sat / sat | CONFIRMED / CONFIRMED |
| same, pairwise-distinct sums, reuse / fresh | sat / **unsat** | CONFIRMED / – |
| escape, `eot`, reuse / fresh | unsat / unsat (by the model's definition, K5) | – |
| false alarm, every variant | unsat (not expressible in the model, K5) | – |

1. verified (K3). Each of the 7 sat witnesses, replayed through the environment with the matching
   variant (`harness/replay_simpleadder/replay_witness.py`), gives a passing test on a trace that
   violates the oracle (`results/e11/formal_replay.json`, `results/e11/witnesses/`). Only
   `reuse_info_escape` runs the original checker code; the others run the controls `sev_sb` or
   `fixed_mon_*`, which replace methods of the original classes (`docs/AUDIT_E11.md`,
   Section 3.2). Six of the seven witnesses have all operands `(0, 0)`, on which `reuse` and
   `fresh` pairing predict the same values (`formal_replay.json`); `reuse_sev_escape` emits no
   frame and has 0 comparisons.
2. Model fidelity (K4).
   1. Stored check, weak form; verified. `harness/replay_simpleadder/cross_validate.py` runs every
      sat witness under all six variants and compares the environment's error verdict with a
      Python re-implementation of the model (`model_err`, `cross_validate.py:10-16`), not with
      the SMT text. 42 of 42 runs agree (`results/e11/cross_validation.json`). Of the 42 runs,
      14 are `info` rows, where both sides are "no error" by construction, and only 2 runs
      (`reuse_sev_escape_dropmid_distinct` under `sev`, both pairings) are runs in which `reuse`
      and `fresh` predict different verdicts. This check alone does not establish fidelity.
   2. Randomized check against the SMT text; the evidence adopted in this revision. Secondhand:
      executed by the auditor on 2026-12-20 (`docs/AUDIT_E11.md`, Section 3.4, item 5, and
      Appendix B); its script is not versioned in this repository. Inputs: 300 (seed 7), N = 4;
      operands uniform in 0..3; each operation emitted with probability 0.7; each emitted value
      `a + b` with probability 0.7, otherwise uniform in 0..7. Each input is run in the real
      environment (`+SEQ=list +MUT=8 +NOPS=4 +DROP=<mask> +A<k> +B<k> +Y<k>`) under the six
      variants (`+MON=orig|fixed`) × (`+SB=instr|sev|fixed`): 1800 runs. For each run the SMT text
      `gen_pairing.model(pairing, verdict, "escape")` is taken with its goal assertion removed,
      the variables are fixed to the input, and Z3 evaluates `checker_error` and `spec_viol`. A
      run agrees when `checker_error = (uvm_error > 0)` and `spec_viol = spec_violation`.
      Outcome: 1800 of 1800 runs agree; in 85 (input, verdict) pairs the two pairings predict
      different verdicts, and 85 of 85 agree. Versioned and re-run by the author on 2026-12-20
      (verified): `python3 harness/formal_simpleadder/random_check.py 300 1 results/e11/random_check.json`
      (seed 1): 1800 of 1800 runs agree; 74 discriminating (input, verdict) pairs, 74 of 74 agree. Scope: the check supports the model as a
      description of the real environment and its controls for value faults and dropped frames
      under Verilator's schedule. It does not cover extra frames, reordering, X or other
      schedules.
3. The separating witness: operands (0,0), (0,1), (0,2), (0,3); results of the first three dropped;
   the fourth correct. With reused objects and the severity fix the test passes; with fresh objects
   it fails. With an end-of-test check no escape exists within N = 4 in this model. That `unsat`
   result follows from the model's definition (K5): with `reuse`, `checker_error` of `eot` is
   `∃k. e_k ∧ y_k ≠ s_k ∨ ¬∀k. e_k`, which equals `spec_viol` (`gen_pairing.py:33-39`); with
   `fresh` and every frame emitted, `c_k = k`. The `false alarm` rows are `unsat` because the
   model cannot express a checker error without a spec violation: it has no extra frames, no
   reordering, no X and no timing. These rows carry no information beyond the model's
   definition.
4. Bounded statements are about the model only (L11): space N = 4, operands 0..3, values 0..7;
   vacuity evidence: the `sat` rows of the same model; planted-defect control: the `info` and `sev`
   rows. Expressiveness limits: no extra frames, no reordering, no X, no timing (item 3).

### 3.8 Reproduction

On 2026-12-20 the whole pipeline was run twice: first in a scratch workspace, then from this
repository on branch `e11-simpleadder` into `build/e11_run`. `matrix.tsv` (144 runs) and
`seed_sweep.tsv` (400 runs) are identical between the two; every other number above is from the
second run. The audit reproduced both files byte for byte (`docs/AUDIT_E11.md`, Section 3.1).
Commands, in order (K14: the `mkdir`, the commands for `pairing_results.txt` and
`severity_z3.txt`, and the two Icarus benches were missing in revision 1):

```
bash harness/replay_simpleadder/fetch_src.sh
bash harness/replay_simpleadder/build.sh && bash harness/replay_simpleadder/build.sh orig
bash harness/replay_simpleadder/run_matrix.sh build/e11_run
bash harness/replay_simpleadder/run_seeds.sh build/e11_run 200
mkdir -p build/formal_simpleadder
(cd build/formal_simpleadder && python3 ../../harness/formal_simpleadder/gen_pairing.py 4)
(cd build/formal_simpleadder && for f in pairing/*.smt2; do printf '%-46s%s\n' "$(basename "$f" .smt2)" "$(z3 "$f" | head -1)"; done) > build/e11_run/pairing_results.txt
z3 harness/formal_simpleadder/severity.smt2 > build/e11_run/severity_z3.txt
python3 harness/replay_simpleadder/replay_witness.py build/e11_run
python3 harness/replay_simpleadder/cross_validate.py build/e11_run
python3 spec_simpleadder/arithmetic_oracle.py build/e11_run/logs/unit_sb-orig.log
iverilog -g2012 -o build/e11_run/fourstate.vvp rtl_harness/simpleadder/fourstate/fourstate.sv && vvp build/e11_run/fourstate.vvp
iverilog -g2012 -I third_party/simpleadder -o build/e11_run/dut_x.vvp rtl_harness/simpleadder/fourstate/dut_x.sv && vvp build/e11_run/dut_x.vvp
```

Checked for this revision on 2026-12-20, in a scratch directory outside the repository
(verified): the `gen_pairing.py` and `z3` loop gives the same 16 lines as
`results/e11/pairing_results.txt`, in a different line order (the stored order is not that of
`sort` or of the shell glob; the order carries no information); the `severity.smt2` command gives
output identical to `results/e11/severity_z3.txt`; the two Icarus benches print the three
`FOURSTATE`/`DUT_X` lines of `results/e11/fourstate.log`. The other commands were not re-run for
this revision.

## 4. Corrections to earlier claims

The handoff that started this work (an external agent's notes, not in this repository) stated
two hypotheses that the replay corrects:

1. "The retained expected value could change before comparison." Refuted for Verilator's
   schedule (Section 3.3, item 2). The effect of the aliasing is the reverse: it masks dropped
   results (item 3).
2. "The driver spaces transactions six clock cycles apart, so the hazard may be unreachable." The
   period is six clocks. The margin between the comparison and the first mutation of the shared
   object is two clocks in Verilator's order and would be one clock under the opposite order of
   the driver/monitor race at the rising edge (K1). Revision 1 stated "the margin between
   comparison and next mutation is one clock"; that was wrong for the observed order.

Corrections to revision 1 of this document: Section 7.

## 5. Open items

1. Revision 1 was audited (`docs/AUDIT_E11.md`); this revision 2 has no independent check (L6).
2. The oracle is not documentation-only (`spec_simpleadder/INDEPENDENCE_LOG.md`).
3. Not run: a four-state UVM simulator (Section 3.6); a commercial simulator for the end-of-test
   timing (Section 3.4); the scheduling races of the driver's blocking assignments at the clock
   edge against the DUT and the monitors (only Verilator's order was observed).
4. Not checked: whether any tutorial or course text reports the aliasing or accounting defects.
   The search covered the repository's issues and pull requests (none), its three commits and its
   88 direct forks; it did not cover the tutorial site, course material or literature.
5. Not run: the Sigasi fork itself (Section 3.3, item 4). Not checked: branches other than the
   default of each fork; files of the forks other than `simpleadder_scoreboard.sv` and
   `simpleadder_monitor.sv`.
6. The probe of the shared object (Section 3.3, item 2) is not versioned in this repository; it is
   secondhand from `docs/AUDIT_E11.md`, Appendix A. The randomized cross-validation is versioned
   as `harness/formal_simpleadder/random_check.py` and re-run (Section 3.7, item 2.2). R5 is implemented by no oracle (Section 3.6).

## 6. Next steps

1. Re-audit this revision 2 independently.
2. Replace `cross_validate.py` by a versioned randomized check against the SMT text
   (`docs/AUDIT_E11.md`, Section 7, item 2).
3. Run the replay under a second simulator to fix the order of the race at the rising edge.
4. For each OpenTitan port, record whether it models object lifetime, pairing order and
   end-of-test accounting (`docs/SELF_REVIEW_03.md`, item 3). No OpenTitan defect of this kind is
   claimed.

## 7. Corrections to revision 1

Revision 1 is commit `0155ac6`. Each row gives the correction of `docs/AUDIT_E11.md`, Section 4
(K number), or the reason for a change that has no K number ("ceiling": `docs/AUDIT_E11.md`,
Section 5; "standing": the audit's existence). Old wording is quoted from revision 1.

| # | K | Location | Old wording (revision 1) | New wording (revision 2) |
|---|---|---|---|---|
| 1 | standing | Header | "Revision 1. … Standing: unaudited. No statement here has an independent check (`AGENTS.md`, Section 3.4)." | "Revision 2 (2026-12-20), after `docs/AUDIT_E11.md`; not re-audited." Standing paragraph: revision 1 audited, revision 2 has no independent check, ceiling is the audit's Section 5. |
| 2 | K6 | Section 1 | "88 forks listed by the GitHub API on 2026-12-20" | "the GitHub API endpoint `/forks` lists 88 direct forks; `forks_count` is 91, and the 3 forks of forks also keep `uvm_info` (audit re-run …)" |
| 3 | K9 | Section 1 | "Apply the method of this repository to a UVM checker … The question: does the method find checker defects on a new target, and which defects lie outside the per-trace query `spec_viol ∧ ¬chk_err` of the product machine." | "Examine a UVM checker …"; a list of what was done (source reading, replay with a fault-injected DUT, a hand-written SMT model written after the mechanism was known, `gen_pairing.py:6-7`); "No product machine, checker port, SBY run or documentation-only oracle was built. E11 is a guided replay study …"; second question: what a port must model for the per-trace query to exhibit these defects; "the query itself can express them (`gen_pairing.py:40`)". |
| 4 | K14 | Section 2, row "Build" | "about 1 and 3 minutes" | "34 s and 43 s wall on 2026-12-20 (`docs/AUDIT_E11.md`, Section 2, item 3)" |
| 5 | K12 | Section 2, oracle sentence | "requirements R1 to R4 of `spec_simpleadder/requirements.md`)" | adds "R5 is implemented by no oracle, Section 3.6" |
| 6 | ceiling | Section 3, preamble | (none) | Table mapping each subsection to `docs/AUDIT_E11.md`, Section 5, and the list of claims a paper may not make. |
| 7 | K2 | Section 3.1, item 4 | "verified. The scoreboard's comparison is arithmetically right: over all 128 `(a, b, y)` it prints `Test: OK!` exactly when `y = a + b` (…: 128 of 128)." | "The comparison `==` of `compare()` is right on two 3-bit fields: …. The unit test `sb_unit_test` supplies the prediction `a + b` itself (`instr_pkg.sv:212-214`) and checks only the comparison. The predictor … is exercised by the rows `seq=exh`, `mut=0` of `results/e11/matrix.tsv` (16 of 16 operand pairs, 0 mismatches), not by the unit test." |
| 8 | ceiling | Section 3.2, classification | "Classification: a reporting defect." | "Classification: a reporting defect, shown by replay of the original classes under Verilator 5.054 with a fault-injected DUT." |
| 9 | K7 | Section 3.2, prior record | "changed the failing branch to `` `uvm_error `` in commit `b198979` (2022-06-22). The defect was therefore noticed before; …" | adds: "That commit (message "UVM-in-VUnit demo") ports the bench to VUnit, whose runner grades a run by its `UVM_ERROR` and `UVM_FATAL` counts; the change of severity is part of that port, not a separate defect-fix commit"; "The defect is therefore not new; …" |
| 10 | ceiling | Section 3.2, fork count | "87 of the 88 forks keep `uvm_info`" | "87 of the 88 direct forks keep `uvm_info` (…); with the 3 forks of forks, 90 of 91 (secondhand: audit re-run …)" |
| 11 | ceiling | Section 3.3, preamble | (none) | "Every observation below is made under Verilator's schedule of one same-time-step race (item 2); other simulators were not run." |
| 12 | K1 | Section 3.3, item 2 | "The shared prediction object is next written one clock later, when `en_i` of operation *k* + 1 is sampled (t = 70 ns)." | "The shared prediction object is first mutated at 80 ns, two clocks after the comparison at 60 ns, in Verilator's order …. Under the opposite order of the driver/monitor race at the rising edge the margin would be one clock. The comparison precedes the mutation under both orders." Evidence cited: `docs/AUDIT_E11.md`, Appendix A. |
| 13 | K8 | Section 3.3, item 4 | "Consequence: the severity-only fix of the Sigasi fork (row 2) leaves dropped results undetected. No fork adds an end-of-test check (0 of 88)." | "Consequence, by equivalence and not by a run. The Sigasi fork was not run. The statement … rests on the control `sev_sb` …, which has the same failing branch (`instr_pkg.sv:63`) …. No fork adds a `check_phase` or `report_phase` to `simpleadder_scoreboard.sv` on its default branch (0 of 88 direct forks; 0 of 91 …); other branches and other files of the forks (env, test) were not checked." |
| 14 | ceiling | Section 3.5, preamble | (none) | "This subsection records verified measurements; it supports no claim of `docs/AUDIT_E11.md`, Section 5, and is not a claim for a paper." |
| 15 | K13 | Section 3.5, item 2 | "Even with the severity fix, a corner defect escapes about one regression run in three." | "The sweep used `instr_sb` …; no sweep with `sev_sb` was run. Inferred for `sev_sb` from the mismatch count: even with the severity fix, a corner defect escapes about one 15-item test run in three (single seed)." |
| 16 | K12 | Section 3.6 | (none) | New paragraph: the pin oracle captures `out` into `bit [2:0] y` (`tb_instr_top.sv:26, 35-37`); R5 is implemented by no oracle; no E11 run could observe a four-state escape; the property is latent and is not a finding on any observed trace. |
| 17 | ceiling | Section 3.7, preamble | (none) | "The model is hand-written, after the mechanism was known from the replay (`gen_pairing.py:6-7`); it is not an extraction." |
| 18 | K5 | Section 3.7, preamble and table | Table rows "escape, `eot`, reuse / fresh: unsat / unsat" and "false alarm, every variant: unsat", without qualification | Preamble: "The model has no extra frames, no reordering, no X and no timing; mutant 7 (extra frames) is not representable." Rows marked "by the model's definition" and "not expressible in the model". |
| 19 | K3 | Section 3.7, item 1 | "replayed through the original classes with the matching variant" | "replayed through the environment with the matching variant …. Only `reuse_info_escape` runs the original checker code; the others run the controls `sev_sb` or `fixed_mon_*` …. Six of the seven witnesses have all operands `(0, 0)` …; `reuse_sev_escape` emits no frame and has 0 comparisons." |
| 20 | K4 | Section 3.7, item 2 | "verified. Model fidelity: each witness was run under all six variants; the error verdict of the environment equals the model's in 42 of 42 runs (`cross_validate.py`, `results/e11/cross_validation.json`)." | Item 2.1: the stored check compares with a Python re-implementation, not the SMT text; 14 of 42 runs are `info` rows; 2 runs discriminate the pairing; "This check alone does not establish fidelity." Item 2.2: the randomized check against the SMT text (`docs/AUDIT_E11.md`, Appendix B; 1800 of 1800 runs, 85 of 85 discriminating pairs), adopted as the evidence, labelled secondhand, with its scope. |
| 21 | K5 | Section 3.7, items 3 and 4 | "With an end-of-test check no escape exists within N = 4 in this model." (no further text); item 4 without expressiveness limits | Adds: the `unsat` result follows from the model's definition (`gen_pairing.py:33-39`); the `false alarm` rows are not expressible; "These rows carry no information beyond the model's definition." Item 4 adds the expressiveness limits. |
| 22 | K14 | Section 3.8 | Command list without `mkdir -p build/formal_simpleadder`, without the commands for `pairing_results.txt` and `severity_z3.txt`, and without the Icarus benches | Those five commands added; a record of which were re-checked for this revision; the audit's byte-for-byte reproduction cited. |
| 23 | K1 | Section 4, item 2 | "The period is six clocks, but the margin between comparison and next mutation is one clock." | "The margin between the comparison and the first mutation of the shared object is two clocks in Verilator's order and would be one clock under the opposite order of the driver/monitor race at the rising edge." The old wording is retained in the item as a recorded error. Item 1: "for the shipped schedule" to "for Verilator's schedule". |
| 24 | standing | Section 5, item 1 | "No independent audit (L6)." | "Revision 1 was audited (`docs/AUDIT_E11.md`); this revision 2 has no independent check (L6)." |
| 25 | ceiling | Section 5, items 4 to 6 | "its 88 forks"; items 5 and 6 absent | "its 88 direct forks"; item 5: the Sigasi fork not run, branches and other files not checked; item 6: the probe and the randomized check are not versioned, R5 unimplemented. |
| 26 | ceiling | Section 6 | "1. Audit this document and its harness independently. 2. Add transaction-level queries (pairing order, count accounting) to the product machines of the OpenTitan targets, where the ports model values only (`docs/SELF_REVIEW_03.md`)." | 1. re-audit revision 2; 2. a versioned randomized check; 3. a second simulator; 4. record for each OpenTitan port whether it models object lifetime, pairing order and end-of-test accounting; "No OpenTitan defect of this kind is claimed." The statement "where the ports model values only" is withdrawn: the SPI Host port models the aliasing of `plain_item` (`docs/SELF_REVIEW_03.md`, item 3). |
| 27 | standing | Section 7 | (none) | This section. |
