# Session report: E10, lowering of the derived PATTGEN checker model to a transition system (stage 1)

Date: 2026-11-24. Author: agent (extraction study). Commit range: uncommitted.

Status: **stage 1 fails at test T3.** The lowered model is generated mechanically, passes Yosys
(T1) and agrees with the real classes on every unflagged run of 1,800 fresh runs per version
(T2), but the bounded equivalence check against the hand port does not reach depth 40 within one
hour (T3: 4 of 40 steps). No counterexample was found up to the depth reached. Tests T4
and T5 were evaluated and are reported; the end-to-end demonstration, which is conditional on
stage 1 passing, was not run. Not audited. Evidence labels follow `AGENTS.md` Section 3.1.
Nothing under `spec*/` was read. No file outside `tools/extract/`, `docs/EXTRACTION_STUDY.md`,
`docs/RESULTS_E10.md`, `results/extraction/` and `build/extract_*` was written; the cached
binaries `build/pattgen_replay_<v>/replay_tb` and `build/pattgen_rtl_<v>/trace_tb` were executed
and not rebuilt.

## 1. Objective

1. Part A: apply the corrections required by `docs/AUDIT_EXTRACTION.md` to
   `docs/EXTRACTION_STUDY.md` and to the binding of the derived model, and re-measure the
   agreement claim. Criterion: every required correction recorded in a dated section; agreement
   restated with the numbers before and after the correction.
2. Part B: lower the derived PATTGEN model to a synthesizable transition system by a second,
   mechanical back end and apply the amended go/no-go tests T1 to T5 in order, stopping at the
   first failure. Criterion: an outcome per test with measurements; on failure the test, a
   reproducer and the change of design that would be needed.

## 2. Work performed

1. Read `docs/AUDIT_EXTRACTION.md` in full.
2. Part A. Corrected the binding (`tools/extract/derived_pattgen.py`: `line_actions`, one process
   slice per trace line; `scenario_flags`). Added `tools/extract/stimulus.py` (the audit's
   stimulus classes A to F, class definitions taken unchanged from the examiner's scratch script,
   own seeds) and `tools/extract/diff_models.py`. Corrected `docs/EXTRACTION_STUDY.md` in place
   and added its Section 9 (corrections) and Section 8 (design of the lowering).
3. Part B. Wrote the design (study Section 8), then `tools/extract/sym.py` (symbolic values),
   `tools/extract/lower.py` (extraction of transitions by symbolic execution of the generated
   coroutines), `tools/extract/emit.py` (SystemVerilog back end with the hand-written schedule),
   `tools/extract/svsim.py` (Verilator harness), `tools/extract/sv/pgd_port.sv` (adapter to the
   hand port's ports), `tools/extract/sv/pgd_miter.sv` and `tools/extract/t3_miter.py` (T3).
   Changes to the first back end and the kernel, all generic: comparisons are emitted through
   `rt.b2i` so that they accept symbolic operands; processes carry a slot name; frames carry the
   name of their creator; the mirrored value of a register is composed with OR.
4. Ran T1, T2 (both versions), T3 (master, two configurations), T4, T5.

## 3. Results

### 3.1 Part A: the agreement claim before and after the correction of the binding

Commands: `.venv/bin/python tools/extract/diff_models.py --version master --seed 5150001 --orig
20261123:110 --orig 4711001:200 --tag partA`; the same with `--version eg --seed 5150002`.
Outputs: `results/extraction/dm_master_partA.json`, `dm_eg_partA.json`. Stimulus per version: 450
fresh runs of the audit's classes A to F, the 570-run set and the 930-run set of the study.
Compared with the replay of the real classes: verdict, item count, compare count, drop count,
first-error line, every item.

| # | Result | Label | Evidence |
|---|---|---|---|
| A1 | Binding as first delivered (one process per action): 1,940 of 1,950 runs agree in all quantities, for each version. The 10 disagreements per version are the class "done read with `channel_done = 1` and `channel_done = 0` on one line"; in all 10 the model accepts and the real classes reject. | verified | `dm_<v>_partA.json`, model `py_split` |
| A2 | Corrected binding (all actions of a line in one slice): 1,950 of 1,950 per version, under both kernel orders. | verified | same files, models `py`, `py_lifo` |
| A2b | A1 and A2 were repeated after the changes that Part B made to the kernel and the translator: the same counts. | verified | the stored files are those of the repetition |
| A3 | On the study's original 1,500 runs per version both bindings agree on every run: that stimulus could not separate them. On the examiner's own 900 runs the first binding agreed on 875 (audit Section 3.2). | verified (first sentence); secondhand (audit) | groups `orig_*` of the files; `docs/AUDIT_EXTRACTION.md` Section 3.2 |
| A4 | The executable model now reports an out-of-scenario flag (`oos`: `order`, `coincident`, `repeated`); 869 (master) and 844 (earlgrey) of the 1,950 runs carry it. | verified | `py_flagged` in the files |
| A5 | Hand-written lines at the state the audit examined: 318 specific to PATTGEN (binding 232, imported plan and order tables 77, entry points 9); 523 of semantic models (scheduler kernel 228, library stubs 295). "None by hand" applies to the 784 (master) and 849 (earlgrey) translated statements only. | secondhand (audit Section 2.2), adopted | study Section 9.2 |

### 3.2 Part B: design of the scheduler, in brief

Full text: `docs/EXTRACTION_STUDY.md` Section 8.

1. Every process has a static slot (root, or parent slot, fork location and branch); a slot has
   one program counter whose values are its suspension points; at most one instance of a slot is
   alive, and a second request raises a flag. PATTGEN master: 35 slots, 75 program-counter
   values; earlgrey: 32 and 76.
2. One clock cycle is a fixed sequence of phases taken from `replay_tb.sv`: clock edge, pin
   flops, all actions of the line as one slice, release of `#1` delays, end-of-test check,
   falling edge. This order is hand-written (133 lines) and is the order the IEEE standard and
   the testbench fix.
3. Inside a phase a micro-step module is instantiated a fixed number of times (4, 18, 20, 4, 2,
   2: 50 per cycle; measured maxima of slices on 1,640 traces: 2, 14, 15, 1, 0, 0). One
   micro-step examines all suspended slots, selects the first ready slot in creation order and
   runs its slice; a phase that is still busy in its last micro-step raises `flag_sched`.
4. The order of simultaneously ready processes is not fixed by the standard: the module has a
   second priority order (`REV = 1`), and the testbench raises `order_dep` when the two differ.

Transitions are not written and not re-translated: the generated coroutines of the first back
end are executed on symbolic state, slice by slice, with path forking; 278 (master) and 301
(earlgrey) slice paths and 236 paths of environment steps result, in four fixed-point rounds of
constant and range propagation, in about 11 s per version.

### 3.3 T1: Yosys

Command, per version, in `build/extract_sv/t1/`: `yosys -q -l t1_<v>.log -p "read_verilog -sv
-formal ../pg_derived_<v>.sv; prep -top pg_derived_<v>; check -assert; stat"` (Yosys 0.71).

| Version | Exit | `check -assert` | Latches | Cells after `prep` | State | Time |
|---|---|---|---|---|---|---|
| master | 0 | "Found and reported 0 problems." | 0 (3,388 "No latch inferred") | 128,163 (micro-step module: 2,528, 50 instances) | 621 bits in one register, plus 1 bit | 52 s |
| earlgrey | 0 | 0 problems | 0 (3,273) | 127,766 | 613 bits, plus 1 | 25 s |

T1: **pass**. Generated file: 13,814 lines (master), 13,648 (earlgrey), of which 133 are the
hand-written schedule.

### 3.4 T2: agreement of the generated SystemVerilog with the real classes

Simulation: Verilator 5.050, testbench of `tools/extract/svsim.py` (two instances, `REV` = 0 and
1). Commands: `.venv/bin/python tools/extract/diff_models.py --version master --seed 9100001
--scale 4 --cap 3,3 --models sv --tag T2`; `--version eg --seed 9100002`. Stimulus: the audit's
classes A to F, four times the audit's counts, fresh seeds; 85 % of the configurations inside the
model's input bounds (`len` <= 3, `reps` <= 3), 15 % with the examiner's ranges. Ground truth:
`harness/replay_pattgen/batch.py`. Compared: verdict, item count, compare count, drop count,
first-error line, every item.

| Version | Runs | Replay ACCEPT / REJECT | Unflagged runs | Unflagged, all quantities agree | Unflagged, disagree | Flagged runs | of them input bound (`len`, `reps`) | underived path (`flag_unmod` without a bound violation) | `flag_ovf` | `order_dep` | `repeated` | `flag_sched` / `flag_slot` | Flagged runs that differ from the real classes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| master | 1800 | 886 / 914 | 1565 | **1565** | 0 | 235 | 132 | 0 | 84 | 24 | 5 | 0 / 0 | 79 |
| earlgrey | 1800 | 902 / 898 | 1546 | **1546** | 0 | 254 | 140 | 0 | 85 | 29 | 9 | 0 / 0 | 71 |

A run can carry several flags. Raw results: `results/extraction/dm_master_T2.json`, `dm_eg_T2.json`.

1. Every unflagged run agrees with the real classes in all compared quantities, for both
   versions. T2: **pass**.
2. The flags are honoured and necessary: among the flagged runs, 79 of 235 (master) and 71 of 254 (earlgrey) differ from the
   real classes.
3. `order_dep` is raised in one stimulus class only, `l0_rd1_at_0` (a done read on line 0 with
   `pcl` activity on lines 0 and 1): the creation-order priority agrees with the replay on all of
   these runs, the reverse priority does not. The executable model's `fifo`/`lifo` comparison
   found no order dependence on the same classes (Section 3.1); the two instruments permute
   different things.
4. Group F (outside the hand port's scenario) includes the audit's class N2 (done read and
   `channel_done = 0` on one line): the generated model agrees with the real classes on it,
   unflagged.
5. Scope: as for every PATTGEN validation, no run executes reset handling, error injection,
   channel 1 or a register read other than `INTR_STATE` (study Section 5.4.3).

### 3.5 T3: bounded equivalence with the hand port

Miter: `tools/extract/sv/pgd_miter.sv` (free pins and free checker-side inputs; static
configuration; assumptions: the hand port's `cfg_oob` and `scn_oob` low, the generated model's
flags low, which includes `len` <= 3 and `reps` <= 3; assertions after every line: `chk_err`,
`n_compared`, `n_ignored` equal). Engine: `smtbmc yices` in the image `tapeout-toolchain:20261123`.
Command: `.venv/bin/python tools/extract/t3_miter.py master --depth 40 --docker --timeout 3600
--solver yices --name master_d40`.

| Micro-steps per phase A..F | Outcome | Steps completed of 40 | Start of the assertion check of each step | Counterexample |
|---|---|---|---|---|
| 4, 18, 20, 4, 2, 2 (50; as generated) | stopped by the one-hour limit | 4 (assertions of step 4 were being checked) | step 0 after 24 s; step 1 after 71 s; step 2 after 121 s; step 3 after 563 s; step 4 after 1668 s | none |
| 2, 14, 15, 1, 1, 1 (34; the measured maxima) | stopped by the author after 1,073 s to free a process slot | 3 (assertions of step 3 were being checked) | step 0 after 19 s; step 1 after 43 s; step 2 after 88 s; step 3 after 323 s | none |

Logs: `build/extract_sv/t3_master_d40/miter/logfile.txt`, `t3_master_d40_k34/...` (not versioned). A completed step k means that no trace of k + 1 lines after reset separates the two models under the assumptions.

T3: **fail** (tractability). The audit's hypothesis (its Section 7.4) is confirmed: the unrolled
step relation is too large for the solver at this depth.

1. Minimal reproducer: the command above; it needs `build/extract_sv/pg_derived_master.sv`
   (`tools/extract/dump_ast.py master`, `sv2py.py master`, `lower.py master`).
2. No counterexample was produced up to the step reached, so no finding about the hand port
   results from T3. Findings about the hand port from simulation remain those already recorded:
   it omits the `mon_pcl` check and has no input for the audit's classes B1 and B2.
3. Cause, by construction of the model: one clock cycle contains 50 chained instances of a
   micro-step module of 2,528 cells, each a priority selection among 35 slots followed by a
   two-level case over 75 program-counter values. The solver receives this chain once per BMC
   step; the hand port has 26 `$dff` cells after `prep` (`checker_models/pattgen/FIDELITY.md` Section 1.1).
4. Change of design that would be needed: the scheduler must be evaluated at generation time and
   not in the solver. The extraction would have to continue symbolically through examine,
   select and the next slice until the phase is quiescent, and emit one guarded update per
   phase instead of one per slice. This needs a case split over the program counters of the
   slots that an event can reach, hence an independence analysis between process subtrees (which
   slots can be woken by which state variables) so that the split does not range over the
   product of all slots. It is a compiler pass that does not exist in `tools/extract/`. Cheaper
   measures that were tried or sized: fewer micro-steps (34 instead of 50: Section 3.5 table);
   Yosys `flatten; opt -full` before a bit-level engine (`abc bmc3`): the optimisation did not
   finish within 7 minutes and was stopped.

5. Scratch measurement beside the test list (not a go/no-go test): a reachability query on the
   generated model alone, without the hand port (`build/extract_sv/cover_m/pgd_cover.sv`: cover
   "one compare and no error" for `len` = 3, `reps` = 1, which needs about 18 lines; `mode cover`,
   yices). Steps 0 to 2 were decided in 109 s; step 3 was undecided after a further 10 min 52 s,
   when the run was stopped. The intractability is therefore not a property of the equivalence
   miter; a search of the kind of E06 (covers at steps 11 to 16) is out of reach with the model
   as generated.

### 3.6 T4 and T5 (evaluated although T3 failed; reported for completeness)

| # | Result | Label | Evidence |
|---|---|---|---|
| T4 | Earlgrey was generated, passed T1 and T2 with no edit to the generator between the master and the earlgrey generation: the SHA-256 prefixes of `lower.py`, `emit.py`, `sym.py`, `sv2py.py`, `rt.py` are equal before and after. **Pass.** The first back end had needed five additions for earlgrey in the study (Section 5.2.6); they predate this test. | verified | `build/extract_sv/generator_hashes_before_eg.txt`; `shasum -a 256` of the five files |
| T5 | Hand-written lines of the lowered model: binding 507; scheduler 372 (kernel of the executable model 239, within-cycle schedule 133); library stubs 299; total **1,178**. Budget: the hand ports that the model would replace for PATTGEN, 1,250 lines (`pattgen_checker_master.sv` 389, `pattgen_checker_eg.sv` 397, `pattgen_checker_model.py` 464). Within the budget by 72 lines. Generic tools, hand-written and not counted in the budget: 2,585 lines. | verified | `wc -l`; study Section 8.6 |

Reading of T5. The budget is the artefact replaced, counted in the same unit; it is the only
budget for which the repository holds a number. The result shows no saving for PATTGEN alone:
the hand-written model parts are as large as the hand ports, and the tools are twice that. A
saving can only come from reuse of the scheduler (372), the stubs (299) and the tools for
further IPs, which is a HYPOTHESIS (test: a third IP; the audit's Section 8 lists the constructs
that would break first).

### 3.7 End-to-end demonstration

Not run: it is conditional on stage 1 passing. The files of `harness/formal_pattgen/` were not
copied or used.

### 3.8 Measured cost

| Step | Wall-clock time of the agent session |
|---|---|
| Part A (binding, stimulus, 3,900 runs, corrections) | about 0.3 h |
| Part B to the first passing T2 on master (design, `sym.py`, `lower.py`, `emit.py`, harness) | about 1.2 h |
| T3 | 1 h limit per configuration, two configurations in parallel |

No effort of a hand port is recorded in the repository; no ratio is stated.

## 4. Corrections to earlier claims

| # | Earlier claim (where it was made) | Correction | Evidence |
|---|---|---|---|
| 1 | The derived model agrees with the real classes on 1,500 of 1,500 master runs and 570 of 570 earlgrey runs (`docs/EXTRACTION_STUDY.md` 5.2.5; final report R2). | Refuted as a general statement by the audit; the binding was faulty. Corrected binding: 1,950 of 1,950 per version on stimulus that includes the audit's classes; the first binding: 1,940. | Section 3.1 |
| 2 | "232-line binding"; "none by hand" (study 5.2.4; final report). | 318 hand-written lines specific to PATTGEN and 523 of scheduler and stubs at the audited state; "none by hand" applies to the translated statements only. | Study Section 9.2 |
| 3 | Stage 1 "4 to 6 agent-days" (study 6.3). | Withdrawn; measured times in Section 3.8. | Study Section 9.3, C4 |
| 4 | Fault classes "eliminated"; trusted base "shrinks to the binding and annotations" (study 3.1). | Relocated into kernel, stubs and binding. | Study Section 9.3, C3 |
| 5 | Learning "does not converge" (study 3.3, 6.1). | No correct model with random-walk equivalence testing; a complete conformance test was not tried. | Study Section 9.3, C7 |
| 6 | Go/no-go tests T2, T3, T5 (study 6.3). | Amended as the audit requires. | Study Section 9.3, C10 |

## 5. Open items

1. T3 fails; the design change of Section 3.5, item 4, is not started.
2. The lowered model is validated by simulation only (T2). Its range invariants (study Section
   8.4) are fixed points of the generator and are not checked by a solver.
3. `order_dep` compares two priority orders, not all admissible orders.
4. The adapter `pgd_port.sv` (end of test on the last line, without the further clock edge of the
   replay) was not simulated against the real classes; T2 used the testbench of `svsim.py`.
5. Not detected by the lowering: an assignment to a member of a library class behind the
   boundary; an alias between two holders of one item that is written through one of them.
6. Reset after line 0, error injection, channel 1 and register reads other than `INTR_STATE`
   remain without any execution evidence (study Section 9.3, C9).
7. This report and the code of Part B are not audited (`AGENTS.md` Section 3.5, L6).
8. Not updated (outside the ownership of this work): `README.md` Section 4, `MEMORY.md`.

## 6. Next steps

1. Decide whether to build the phase-level extraction of Section 3.5, item 4. Its go/no-go test
   is T3 unchanged.
2. Independently of T3: the generated model, simulated, is a second reference for the hand ports
   that needs no simulator of UVM classes at run time and covers `mon_pcl` and the audit's
   classes B1, B2 and N2 within its bounds.
3. Independent audit of Part B.

## 7. Claims a paper may make

Each sentence is supported by a command of this document. No sentence claims novelty.

1. "For one checker (OpenTitan PATTGEN, two versions) a synthesizable single-clock model of the
   monitor and scoreboard was generated by a program from the statements of the original
   classes (784 translated statements for the master version, none of them written by hand),
   together with hand-written parts: an environment binding of 507 lines, a scheduler of 372
   lines and library stubs of 299 lines."
2. "The generated model is accepted by Yosys without latches or undriven signals and has 621
   state bits."
3. "Simulated on 1,800 fresh traces per version, which include perturbed traces, first-line
   events, a period check that the hand-written port omits, and traces outside the scenario of
   the regression's sequences, the generated model agrees with the unmodified UVM classes in
   verdict, item count, compare count and first-error line on every trace on which it raises no
   flag (3,111 of 3,600 traces); on the remaining traces it raises a flag."
4. "The model is bounded: patterns of at most 16 bits (`len` <= 3, `reps` <= 3), at most 3
   queued items and 2 queued expectations, one live instance per process; each bound has a
   flag."
5. "The order of simultaneously ready processes is a fixed choice of the hand-written scheduler;
   a second order is compared in simulation and differs in one class of traces, which is
   flagged."
6. "A bounded equivalence check between the generated model and the hand-written port did not
   complete: it reached 4 of 40 steps in one hour. The generated model is therefore not
   usable in the project's bounded model checking flow as generated."
7. "The first version of the hand-written binding contained a fault of process ordering that an
   independent examination found; with the corrected binding the executable model agrees with
   the real classes on 3,900 traces including the examiner's classes."
8. "No validation of any PATTGEN model executes the checker's reset handling, error-injection
   path, second channel or register read check."

Sentences that may not be used: "the checker model is derived automatically" without the
hand-written line counts of sentence 1 in the same sentence; any statement of equivalence with
the hand port or with the real classes; any statement that the generated model was used in a
formal search; any statement about effort saved; any statement about another IP.
