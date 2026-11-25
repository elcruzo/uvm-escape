# Session report: E10, lowering of the derived PATTGEN checker model to a transition system (stage 1; revision 2 with stage 2)

Date: 2026-11-24. Author: agent (extraction study). Revision 1 (Sections 1 to 7 as first written): commit `d2166a6`.
Revision 2 (corrections after `docs/AUDIT_E10.md`, marked "[R2]" in place and listed in Section 11; Sections 8 to 12):
uncommitted. Revision 2 is not audited.
Revision 3 (2026-11-25; Sections 13 to 16; the registered criteria completed except S8): uncommitted, not audited.
Section 13 supersedes the outcome table of Section 9.

Status of revision 2: eleven corrections applied (Section 11); stage 2 incomplete: of its eight registered
criteria two pass (S2, S5), one is incomplete (S1) and five are not run (S3, S4, S6, S7, S8) because free disk
fell below the stop limit (Section 9). Status of stage 1, unchanged: **stage 1 fails at test T3.** The lowered model is generated mechanically, passes Yosys
(T1) and agrees with the real classes on every unflagged run of 1,800 fresh runs per version
(T2), but the bounded equivalence check against the hand port does not reach depth 40 within one
hour (T3: solver steps 0 to 3 completed, which is three trace lines, step 0 being the reset cycle [R2: was "4 of 40
steps"]). No counterexample was found up to the depth reached. Tests T4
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
| A5 | Hand-written lines at the state the audit examined: 318 specific to PATTGEN (binding 232, imported plan and order tables 77, entry points 9); 523 of semantic models (scheduler kernel 228, library stubs 295). "None by hand" applies to the 784 (master) and 849 (earlgrey) translated statements only. [R2] The 784 are not all statements of the checker: the split is in Section 10.1 (445 of the five checker classes; 58 are translations of hand-written replay stubs), and checker decisions lie in hand-written code (Section 10.2). | secondhand (audit Section 2.2), adopted | study Section 9.2 |

### 3.2 Part B: design of the scheduler, in brief

Full text: `docs/EXTRACTION_STUDY.md` Section 8.

1. Every process has a static slot (root, or parent slot, fork location and branch); a slot has
   one program counter whose values are its suspension points; at most one instance of a slot is
   alive, and a second request raises a flag. PATTGEN master: 35 slots, 75 program-counter
   values; earlgrey: 32 and 76.
2. One clock cycle is a fixed sequence of phases taken from `replay_tb.sv`: clock edge, pin
   flops, all actions of the line as one slice, release of `#1` delays, end-of-test check,
   falling edge. This order is hand-written (133 lines) and is the order the IEEE standard and
   the testbench fix. [R2] "133" is the length of the template in `emit.py:26-158`; the tool
   reports 132 (`lower_master.json`, `template_lines`), and the schedule module occupies 159
   lines of the generated file.
3. Inside a phase a micro-step module is instantiated a fixed number of times (4, 18, 20, 4, 2,
   2: 50 per cycle; largest counts of slices observed on 1,640 traces: 2, 14, 15, 1, 0, 0;
   [R2] these are not maxima: the audit observed 16 slices in phase B (its Section 5.2), the
   margin of phase B is 2, and no upper bound is established). One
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
hand-written schedule. [R2] 133 is the template in `emit.py`; in the generated file the schedule
module has 159 lines (13,655 generated lines, `lower_master.json`).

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
   different things. [R2] `order_dep` is computed by the testbench from two instances
   (`svsim.py`); the generated module alone and the adapter `pgd_port.sv` do not raise it.
   Flagged share per class: Section 10.3.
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

Logs: `build/extract_sv/t3_master_d40/miter/logfile.txt`, `t3_master_d40_k34/...` (not versioned). [R2: corrected; the sentence read "a completed step k means ... k + 1 lines".] Solver step 0 is the reset cycle; step k checks trace line k - 1. Completed steps 0 to 3 mean that no trace of three lines separates the two models under the assumptions. "Steps completed" in the table counts solver steps including the reset cycle; the second configuration (2, 14, 15, ...) is below a reachable slice count of phase B (16) and relies on `flag_sched`. The adapter `pgd_port.sv` used by the miter is not validated against the real classes (`chk_prediv` tied to 0; end of test on the last line), so the absence of a counterexample carries that reservation.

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
| T5 | Hand-written lines of the lowered model: binding 507; scheduler 372 (kernel of the executable model 239, within-cycle schedule 133); library stubs 299; total **1,178**. Budget: the hand ports that the model would replace for PATTGEN, 1,250 lines (`pattgen_checker_master.sv` 389, `pattgen_checker_eg.sv` 397, `pattgen_checker_model.py` 464). Within the budget by 72 lines. Generic tools, hand-written and not counted in the budget: 2,585 lines. [R2] Not counted and hand-written: the testbench of T2, `svsim.py`, 168 lines at revision 1, which carries the `order_dep`, `repeated` and `multi_item` flags; with it the total is **1,346, above the budget of 1,250**. Also outside the count: `sv/pgd_miter.sv` (53) and the replay stubs `cip_base_pkg.sv`, `clk_rst_if.sv`, `tl_agent_pkg.sv` (122 + 19 + 43), from which 58 translated statements come. The margin of 72 lines exists only under the exclusion of the testbench. | verified | `wc -l`; study Section 8.6 |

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
   class N2 within its bounds. [R2: "B1, B2" withdrawn. Both classes carry `flag_ovf` in 40 of
   40 runs per version; no run of either class is inside the bounds.]
3. Independent audit of Part B.

## 7. Claims a paper may make

[R2] The eight sentences of revision 1 are withdrawn; sentences 1, 3, 4 and 6 were overstated or wrong
(`docs/AUDIT_E10.md` Sections 3.1, 4.3, 5.2, 5.3). The claims are in Section 12, at the ceiling of the
audit.

## 8. Stage 2: criteria registered before any stage-2 run (2026-11-24, 11:55 EST)

Written after reading `docs/AUDIT_E10.md` and before any generator change of stage 2 was
executed. At this time the only stage-2 process started is the private build of the six modified
replay benches of test T6 (`tools/extract/t6.py build`), which produces ground truth and no
result. Outcomes are recorded in Section 9; a failed criterion is reported as failed.

| # | Criterion | Pass condition |
|---|---|---|
| S1 | T6, regeneration from changed sources (the six modifications M1 to M6 of `docs/AUDIT_E10.md` Section 3.3, master). All files under `tools/extract/` are hashed before the first variant and after the last. | For every variant, with equal hashes: the regenerated executable model agrees with the real MODIFIED classes on every run in verdict, item count, compare count, drop count, first-error line and items; the regenerated SystemVerilog model agrees on every run on which it raises no flag; for M1, M2, M3, M5, M6 at least one run distinguishes the modified from the unmodified real classes. Stimulus: classes A to F of `tools/extract/stimulus.py`, seed 6600001, 450 runs, 85 % inside the input bounds. |
| S2 | Loudness: a construct that the generator cannot translate. Control variant X1 (own): the scoreboard calls a register-field method that has no stub (`ral.size.len_ch0.get_access()` in place of `get_field_val(...)` at `pattgen_scoreboard.sv:119`). | The generation stops with a non-zero exit status and names the call; no model file is produced for X1. |
| S3 | Observation counters (audit Section 5.2, item 4). A trace with 300 consecutive patterns. | The generated SystemVerilog model raises a flag on that trace, or reports 300. |
| S4 | Micro-step budget (audit Section 5.2, items 2 and 3), on the micro-step model of stage 1: simulation with 2, 8, 8, 1, 1, 1 micro-steps on the 450 runs of S1's stimulus. | `flag_sched` is raised on at least one run and no unflagged run disagrees with the real classes. |
| S5 | Phase-level model (scheduler evaluated at generation time), T1: `read_verilog -sv -formal; prep; check -assert`. | 0 problems, no latch. Cells and state bits are reported beside those of stage 1 (128,163 cells, 621 state bits, master). |
| S6 | Phase-level model, T2: 1,800 fresh runs per version (seeds 9200001 master, 9200002 earlgrey; classes A to F, scale 4, cap 3,3) against the real classes. | No unflagged run disagrees; the unflagged share is reported per class and is not below that of stage 1 in total (87 % master, 86 % earlgrey). |
| S7 | T3 unchanged: miter of the phase-level model against `pattgen_checker_master.sv`, depth 40, `smtbmc yices` in the container, one hour. | The run ends within the hour with PASS, or with counterexamples that are each replayed on the real classes and attributed. Otherwise FAIL, and the trace lines completed in the hour are reported (solver step k = trace line k - 1; step 0 is the reset cycle). |
| S8 | One escape cover in the style of E06 on the product of the documentation oracle (`spec_pattgen/`, used as a black box; not read) and the phase-level model: a private copy of `harness/formal_pattgen/pg_conf_free.sv` in which the generated model replaces the hand port, with the defines and bounds of the E06 reference stage `c1n_m_reg`, depth 30, one hour. | At least one cover of the escape family is reached, and its witness, replayed on the real unmodified classes, gives ACCEPT with at least one compare, with the oracle violation reported by the product machine, the plan in sequence order, and no dependence on the `pda` sampling race (`AGENTS.md` L3, L8). The baseline-clean condition of L8 is checked with the RTL trace of the same configuration if the oracle's Python model can be run as a black box; otherwise it is reported as not checked. |
| Limit | Solver time of S7 and S8 together | Three hours at most; no tuning beyond one alternative configuration per test. |

"Before" of the hand-written decision inventory is the table of `docs/AUDIT_E10.md` Section 3.2.

## 9. Stage 2: outcomes (2026-11-24)

Conditions. A network outage ended the session at about 14:30 and the container runtime crashed;
after the restart the coordinator limited the work to one heavy process, forbade solver runs
below 8 GiB of free disk and set a stop at 2.5 GiB. Free disk (`df -h .`) fell to 1.5 GiB and later to 186 MiB, both between 14:40 and 15:15, while one simulation build of
this work was running; that build was stopped both times, the regenerable scratch of this work was
removed (about 32 MB under `build/extract_*` remain), and no further run was started. Criteria that were not executed are recorded as NOT RUN; none is
counted as passed.

| # | Criterion | Outcome | Evidence |
|---|---|---|---|
| S1 | T6 on M1 to M6 | **Not decided: incomplete.** Five variants pass in both models; for M3 the executable model passes and the SystemVerilog model was not simulated. Table below. | `results/extraction/t6_M1.json` to `t6_M6.json`; command `.venv/bin/python tools/extract/t6.py run <variant> --sv` (seed 6600001); SHA-256 prefixes of the 24 files under `tools/extract/` equal before the first and after the last variant (`build/extract_sv/hashes_stage2_before.txt`) |
| S2 | Loudness on control X1 | **Pass.** `sv2py.py` exits non-zero with "GENERATION ERROR: call(s) across the translation boundary without a stub: uvm_reg_field::get_access"; no `gen_master_X1.py` exists. | `.venv/bin/python tools/extract/t6.py gen X1`; `build/extract_sv/t6_run.log` |
| S3 | 300 consecutive patterns | **NOT RUN.** The saturation with `flag_ovf` is implemented (`emit.py:365`) and present in the regenerated model; the test `t6.py counters 300` was not executed. The audit's observation of the silent wrap (0, 1, 44 for 256, 257, 300 patterns) therefore stands for the model of `d2166a6`, and the corrected model is untested on this point. | - |
| S4 | Micro-step budget 2, 8, 8, 1, 1, 1 | **NOT RUN.** Evidence that exists is the audit's (secondhand): `flag_sched` in 671 of 730 master runs, the 47 unflagged runs agree (`docs/AUDIT_E10.md` Section 5.2, item 3). | - |
| S5 | Phase-level model, T1 | **Pass** (master). Yosys exit 0, "Found and reported 0 problems.", no latch; 288 s. Sizes below. Earlgrey: not generated. | `yosys -q -l s5_phase_master.log -p "read_verilog -sv -formal ../pg_phase_master.sv; prep -top pg_phase_master; check -assert; stat"`; `build/extract_sv/t1/s5_phase_master.log.gz` |
| S6 | Phase-level model, T2, 1,800 runs per version | **NOT RUN.** A smaller run that is not the registered one: 450 master runs (seed 9200009): 405 unflagged, 0 unflagged disagreements with the real classes, 45 flagged (`bound` 23, `bound` with `ovf` 3, `ovf` 18, `repeated` 1), no `flag_sched`. Its output file was not kept; the numbers are from the session log. | `diff_models.py --version master --seed 9200009 --cap 3,3 --models svp` |
| S7 | T3 unchanged on the phase-level model | **NOT RUN** (free disk below 8 GiB). One run started before the outage is void: the container was killed at 890 s; before that, the assertions of solver step 4 were reached after 78 s (stage 1: 1,668 s) and step 4 was undecided for the remaining 812 s. No statement about T3 follows from a void run. | - |
| S8 | Escape cover on the product of oracle and generated model | **NOT RUN** (same reason). The drop-in wrapper exists (`t3_miter.py --e2e`); no product machine was built. | - |

T6 per variant (450 runs, 85 % inside the input bounds; "changed" = runs on which the real
modified classes differ from the real unmodified classes):

| # | Change | Changed (verdict changed) | Executable model agrees with the modified classes | SystemVerilog model: unflagged, agreeing | of the changed runs: unflagged, agreeing | Outcome |
|---|---|---|---|---|---|---|
| M1 | reversed bit order of the expectation | 44 (43) | 450 of 450 | 394; 394 | 40; 40 | followed |
| M2 | end-of-test FIFO check removed | 10 (10) | 450 of 450 | 391; 391 | 0; 0 (all 10 changed runs are flagged) | followed in the executable model; no unflagged changed run for the SystemVerilog model |
| M3 | one-bit items discarded | 169 (38) | 450 of 450 | not run | not run | executable model followed; SystemVerilog model undecided |
| M4 | rewrite through `get_mirrored_value()` | 0 (0) | 450 of 450 | 391; 391 | - | followed (at `d2166a6`: `TypeError` in every run). The stub `RegField.get_mirrored_value` was written by hand for this (`rt.py`, three lines). |
| M5 | added check on the pre-divider | 157 (91) | 450 of 450 | 392; 392 | 141; 141 | followed |
| M6 | `UVM_NOCOMPARE` on the item field | 143 (137) | 450 of 450 | 396; 396 | 134; 134 | followed (at `d2166a6`: not followed, silently) |

1. The silent gap M6 of the audit is closed on this stimulus: the field list is taken from the
   `UVM_COMPARE` arm of the syntax tree, in which Verilator has folded the flags (Section 10.2,
   row 1).
2. M4 is followed because a stub was added by hand. The general property is the one of S2: a
   register-interface call without a stub stops the generation; it is not translated.
3. Limits: master only; 450 runs per variant against the audit's 986; own stimulus, own test;
   the monitor source and timing controls were not varied.

Sizes (Yosys 0.71 after `prep`, master):

| Model | Cells | State bits | Modules; instances per clock cycle | Lines | Hand-written schedule |
|---|---|---|---|---|---|
| Micro-step model, stage 1 (`d2166a6`) | 128,163 | 621 (+1) | 1 micro-step module of 2,528 cells; 50 | 13,814 | 133 (template) |
| Micro-step model, regenerated at revision 2 (saturating counters) | not re-measured | 620 | 50 | 13,103 | 133 |
| Phase-level model (`pg_phase_master`) | **50,871** | **470** | 54 modules; 90 | 47,290 | 116 |

The phase-level model evaluates the scheduler at generation time per process group (11 groups;
3,704 paths; 71 s of generation). It is smaller for the solver by a factor of 2.5 in cells and
holds 151 fewer state bits. Whether that suffices for T3 is not established (S7 not run).

Hand-written lines at revision 2 (`wc -l`, part boundaries as in the audit's Section 6.2):
binding 507; scheduler 372 with the micro-step schedule or 355 with the phase-level schedule
(kernel 239); stubs 326 (299 at `d2166a6`; the additions are the strict stub check and one
register-field method); testbench 175. Totals: 1,205 or 1,188 without the testbench, 1,380 or
1,363 with it; budget 1,250. The budget is exceeded when the testbench is counted.

## 10. Records required by `docs/AUDIT_E10.md` (revision 2)

### 10.1 What the translated statements are (correction 1, 9)

Source: `docs/AUDIT_E10.md` Section 3.1 (secondhand, adopted; the per-function counts are those of
`results/extraction/translate_master.json`).

| Source of the translated function | Statements (master) | Origin |
|---|---|---|
| `pattgen_scoreboard.sv` | 272 | original checker class |
| `pattgen_monitor.sv` (patched copy of the replay engine; 3 lines differ) | 145 | original checker class |
| `pattgen_channel_cfg.sv`, `pattgen_item.sv`, `pattgen_agent_cfg.sv` | 28 | original classes |
| Subtotal: the five checker classes | **445** | |
| `pattgen_ral_pkg.sv` | 149 | register model generated by the upstream tool |
| `dv_base_scoreboard.sv`, `dv_base_monitor.sv`, `dv_base_reg_pkg.sv` | 44 | original base classes |
| `cip_base_pkg.sv`, `clk_rst_if.sv`, `tl_agent_pkg.sv` under `harness/replay_pattgen/` | 58 | hand-written stubs of the replay engine |
| Member initialisers | 88 | |
| Total | 784 | |

1. The count depends on the include path. With one further include directory in front (the
   private directory of a T6 variant) `sv2py.py` reports 834 statements for the same source: ten
   register classes gain five statements of a Verilator-internal loop. Verified:
   `results/extraction/translate_master_M1.json` (`statements`: 834) against
   `translate_master.json` (784). The number is a property of the tree, not of the source.
2. "None written by hand" is a statement about these statements only, and 58 of them translate
   code that the replay author wrote.

### 10.2 Inventory of hand-written checker decisions (correction 1; stage 2(a))

"Before" is the state of commit `d2166a6` as the audit recorded it (its Section 3.2). "After" is
the working tree of revision 2. Line numbers are those of the working tree.

| # | Decision of the checker | Before | After |
|---|---|---|---|
| 1 | Which fields `dut_item.compare(exp_item)` compares (`pattgen_scoreboard.sv:258`; `pattgen_item.sv:9`) | The names of the registered fields were read from the macro expansion; the flags of the macro were not read (silent on `UVM_NOCOMPARE`). | **Derived**: the member variables referenced in the `UVM_COMPARE` arm of `__m_uvm_execute_field_op` in the syntax tree (`sv2py.py:742-769`). A `do_compare` override, a missing arm or a comparison call other than the integral ones stops the generation. |
| 2 | How two field values are compared (inequality of two bit queues in length and content; walk over the class hierarchy; result 0 or 1) | hand-written: `rt.py` (`UvmObject.compare`), `lower.py` (`sv_ne`) | **hand-written, unchanged**: `rt.py:427-435`, `lower.py:67-70` |
| 3 | Blocking `get`, `try_get`, `flush`, `used` of the monitor-to-scoreboard FIFO | hand-written | **hand-written, unchanged**: `rt.py:489-523`; capacity 3 by annotation (`lower.py:39-41`) |
| 4 | Queue operations written as statements of the scoreboard (`exp_item_q`: `push_back`, `pop_front`, `size`, `delete`) and the control flow of the comparison loop | translated | translated; the primitive queue semantics are generic value code (`rt.py` Part 1; `lower.py:89`, `LazyQ`), capacity 2 by annotation |
| 5 | Body of the end-of-test check (27 statements) | translated | translated |
| 6 | Moment of the end-of-test check | hand-written | **hand-written, unchanged**: `derived_pattgen.py:301`; `emit.py:118-120`; `lower_phase.py:529`; testbench `svsim.py` |
| 7 | Register mirror and prediction (the values that become `channel_cfg`; W1C) | hand-written; a method without a stub returned nothing, silently | **hand-written**: `rt.py:541-606` (one method added, `get_mirrored_value`). A boundary call without a stub now stops the generation (`sv2py.py:771-777`, `rt.py:687`) and raises at run time (`rt.py:529-538`); nine named configuration calls are ignored and counted (`rt.py:525`). |
| 8 | Verdict and counters: recognition of an error, a comparison and a drop from report texts | hand-written | **hand-written, unchanged**: `derived_pattgen.py:233-247` |
| 9 | Order of everything within a clock cycle; choice among simultaneously ready processes | hand-written: `rt.py` kernel, `emit.py` template | **hand-written**: kernel `rt.py:154-392` (239 lines); micro-step schedule `emit.py:26-158`; phase-level schedule `lower_phase.py:314-392` and `top2` (116 lines, `phase_master.json`, `schedule_lines`). In the phase-level model the kernel is executed at generation time; the order it fixes is the same hand-written order. |
| 10 | The fourteen sequence-side actions | hand-written | **hand-written, unchanged**: `derived_pattgen.py:168-206`; register accesses reach the scoreboard through the replay stub `harness/replay_pattgen/master/cip_base_pkg.sv:99-120` |

Count: of the seven hand-written decision groups of the audit (rows 1 and 2 together, 3, 6, 7, 8,
9, 10), one part moved to derived code in stage 2 (row 1); rows 2, 3, 6, 7, 8, 9 and 10 remain
hand-written. The aim of stage 2(a) "derive the item comparison and the queue operations" is met
for the field list with its flags and not for the comparison operator nor for the analysis FIFO,
which are classes of the UVM library and lie behind the translation boundary. Two silent paths
became errors of the generation (rows 1 and 7).

### 10.3 Flagged share per stimulus class in T2 (correction 3, 8)

Source: `results/extraction/dm_master_T2.json`, `dm_eg_T2.json` (keys `stats`, `sv_flag_classes`);
verified by re-reading the stored files on 2026-11-24.

| Group | Runs per version | Flagged, master | Flagged, earlgrey |
|---|---|---|---|
| A (standard and perturbed) | 480 | 54 (11 %) | 54 (11 %) |
| B (`mon_pcl`) | 240 | 18 (8 %) | 18 (8 %) |
| C (first line) | 200 | 41 (20 %) | 42 (21 %) |
| D (timing) | 400 | 25 (6 %) | 38 (10 %) |
| E (random pins) | 200 | 7 (4 %) | 10 (5 %) |
| F (outside the hand port's scenario) | 280 | 90 (32 %) | 92 (33 %) |
| Total | 1,800 | 235 (13 %) | 254 (14 %) |

| Class inside a group | Runs per version | Flag | Master | Earlgrey |
|---|---|---|---|---|
| `oob_B1_items` (F) | 40 | `flag_ovf` | 40 (100 %) | 40 (100 %) |
| `oob_B2_exp` (F) | 40 | `flag_ovf` | 40 (100 %) | 40 (100 %) |
| `l0_rd1_at_0` (C) | 40 | `order_dep` | 24 (60 %) | 29 (73 %) |

1. The agreement of T2 is vacuous for `oob_B1_items` and `oob_B2_exp`: no run is unflagged. The
   statement that the generated model covers the first audit's classes B1 and B2 is withdrawn.
2. `order_dep` is raised by the testbench (`svsim.py`, comparison of the instances `REV` = 0 and
   1). The generated module and the adapter `pgd_port.sv` have no such output; a formal use of
   the module alone has no order-dependence flag.

### 10.4 Bounds of the micro-step model as corrected (correction 4, 6)

| Bound | Value | Flag at revision 1 | Revision 2 |
|---|---|---|---|
| Micro-steps per phase A..F | 4, 18, 20, 4, 2, 2 | `flag_sched`; the largest observed count of phase B was stated as 14 and called a maximum | Observed: 16 in phase B (audit Section 5.2). No upper bound is established. Test of the flag: criterion S4 (Section 9). |
| Observation counters `n_items`, `n_compared`, `n_ignored` | 8 bits | none: silent wrap at 256 (audit: 0, 1 and 44 reported for 256, 257 and 300 patterns) | The counters saturate at 255 and raise `flag_ovf` (`emit.py:365`). Test: criterion S3 (Section 9). |
| Pattern bits, queued items, queued expectations, one live instance per slot | 16, 3, 2, 1 | `flag_unmod`, `flag_ovf`, `flag_slot` | unchanged |

### 10.5 Go/no-go list as amended (correction 11)

T6 is added to the tests of study Section 6.3: a model that is called derived is regenerated from
changed sources, with every file of the generator and of the hand-written parts hashed before and
after, and compared with the changed real classes; the variants include one change behind the
translation boundary, and a construct that cannot be translated must stop the generation.
Implementation: `tools/extract/t6.py`; outcome at revision 2: criteria S1 and S2 (Section 9).

## 11. Corrections to earlier claims (revision 2)

Source of every row: `docs/AUDIT_E10.md`, the section named; the earlier text is kept in place
with the marker "[R2]".

| # | Audit item | Earlier claim (where) | Correction | Where recorded |
|---|---|---|---|---|
| 1 | 8.1 | The model is generated "from the statements of the original classes (784 ...)" (Section 7, sentence 1; A5) | 445 statements of the five checker classes; 58 are translations of hand-written replay stubs; item comparison, FIFO, register mirror, verdict classification and scheduling are hand-written | Sections 3.1 (A5), 10.1, 10.2 |
| 2 | 8.2 | Not stated | At `d2166a6` a change of the field-automation flags (`UVM_NOCOMPARE`) was not followed and gave no signal: the model was byte-identical and wrong on 218 of 986 runs (audit M6); a rewrite through the register field interface was not followed, loudly (M4); a stub method that did not exist returned nothing silently. Revision 2 reads the comparison arm and stops the generation on a call without a stub. | Sections 9 (S1, S2), 10.2 |
| 3 | 8.3 | The generated model "covers ... B1, B2" (Section 6, item 2; study 9.4) | Withdrawn: both classes are flagged in 40 of 40 runs per version | Sections 6, 10.3; study 9.4 |
| 4 | 8.4 | "Each bound has a flag" (Section 7, sentence 4) | Wrong for the 8-bit observation counters, which wrapped silently at 256. Revision 2 saturates them with `flag_ovf`; the test is not run (S3) | Sections 10.4, 9 |
| 5 | 8.5 | T3 reached "4 of 40 steps"; "step k means k + 1 lines" (status, Section 3.5, Section 7) | Three trace lines (solver steps 0 to 3; step 0 is the reset cycle). The adapter of the miter is not validated against the real classes | Status, Section 3.5 |
| 6 | 8.6 | "Measured maxima 2, 14, 15, 1, 0, 0" (Section 3.2; study 8.3) | Phase B reaches 16; no upper bound is established; the protection is `flag_sched`, whose own test here is not run (S4; the audit's execution stands as secondhand) | Sections 3.2, 10.4; study 8.3 |
| 7 | 8.7 | T5: 1,178 lines, within the budget by 72 (Section 3.6) | With the testbench (168 lines) 1,346, above the budget of 1,250; the replay stubs are also outside the count | Section 3.6; study 8.6, 9.4 |
| 8 | 8.8 | Flags reported in total only; `order_dep` described as a flag of the model (Section 3.4) | Share per class given; `order_dep` exists only in the testbench | Sections 3.4, 10.3 |
| 9 | 8.9 | 784 statements | 784 or 834 for the same source, depending on the include path | Section 10.1 |
| 10 | 8.10 | "Commit range: uncommitted"; "133 are the hand-written schedule" | Commit `d2166a6`; 133 is the template length in `emit.py`, the tool reports 132, the schedule module has 159 lines in the generated file | Header, Sections 3.2, 3.3 |
| 11 | 8.11 | Go/no-go list T1 to T5 | T6 added | Section 10.5 |

Open items of revision 2 (they replace nothing in Section 5; items 1 and 4 of Section 5 are
restated by rows 5 and 6 above):

1. S1 is incomplete (M3, SystemVerilog model); S3, S4, S6, S7 and S8 are not run. The commands
   are those of Section 8; S7 and S8 need more than 8 GiB of free disk by the coordinator's rule.
2. The earlgrey version was not regenerated at revision 2: no stage-2 statement concerns it.
3. The phase-level model is validated by 450 simulated runs outside the registered criterion and
   by nothing else. 223 of its 3,704 extracted paths ended in an exception during extraction
   (`phase_master.json`, `underived_paths`: a `pop` from an empty queue) and raise `flag_unmod`
   when taken. Its range invariants and its per-group independence argument are fixed
   points of the generator and are not checked by a solver.
4. The comparison operator, the analysis FIFO, the register mirror, the verdict classification,
   the scheduler and the sequence-side actions remain hand-written (Section 10.2).
5. The stored file `results/extraction/lower_master.json` was rewritten by the regeneration at
   revision 2 (620 state bits); the figures of Sections 3.2 and 3.3 are those of `d2166a6`.
6. Revision 2 is not audited (`AGENTS.md` Section 3.5, L6). It was written while its components
   were unaudited (L14).
7. For the lead (`README.md` Section 4 and `MEMORY.md` are not edited by this work): row "E10"
   or "extraction study": "revision 2 after `docs/AUDIT_E10.md`: eleven corrections applied;
   stage 2(a) partly established (T6: five of six variants in both models, M3 in the executable
   model only; generation stops on an untranslatable boundary call); stage 2(b) implemented and
   sized (50,871 cells, 470 state bits), T3 and the escape cover NOT RUN; unaudited".
   `AGENTS.md` Section 7.2: add `docs/RESULTS_E10.md` to the row of the extraction study.

## 12. Claims a paper may make

The ceiling is `docs/AUDIT_E10.md` Section 9, reproduced here without change (`AGENTS.md`
Section 3.1, rule 8). The audit examined commit `d2166a6`. The stage-2 results of Section 9 are
unaudited and incomplete, and add no sentence to this list. No sentence claims novelty.

May be written:

1. "For one checker (OpenTitan PATTGEN, two versions) a program translates the statements of
   the unmodified monitor, scoreboard, item and configuration classes (445 statements for the
   master version) and of the generated register model from Verilator's syntax tree into an
   executable model, and lowers that model to a synthesizable single-clock SystemVerilog module
   with 621 state bits."
2. "Hand-written parts of the model: an environment binding (507 lines), a scheduler (372
   lines), stubs of the UVM library (299 lines) that include the item comparison, the analysis
   FIFO and the register mirror, and a simulation testbench (168 lines) that carries the
   order-dependence flag."
3. "In simulation the generated module agrees with the unmodified UVM classes in verdict, item
   count, compare count and first-error line on every trace on which it raises no flag: 3,111 of
   3,600 traces of the authors and 2,523 of 2,728 traces of an independent examination, which
   include all 538 witness traces of the PATTGEN conformance experiment, none of them flagged."
4. "When the scoreboard source was changed in four ways (comparison data, end-of-test check,
   queue handling, an added check) and the model was regenerated without any change to the
   hand-written parts, its verdicts changed exactly as those of the changed classes did (986
   traces per change)."
5. "A change of the item's field-automation flags was not followed and gave no warning, and a
   behaviour-preserving rewrite through the register field interface stopped the generation's
   result with a flag: behaviour behind the library boundary is modelled by hand."
6. "The module is bounded (patterns of at most 16 bits, three queued items, two queued
   expectations, a fixed number of scheduler steps per clock cycle, 8-bit observation counters);
   all bounds but the last raise a flag."
7. "A bounded equivalence check against the hand-written port did not complete beyond three
   trace lines in one hour; the generated module was not used in any formal search."
8. "The first version of the hand-written binding contained a fault of process ordering that an
   independent examination found; with the corrected binding the executable model agrees with
   the real classes on 3,900 traces including the examiner's classes." "No validation of any
   PATTGEN model executes the checker's reset handling, error-injection path, second channel or
   register read check."

May not be written:

1. "Automatically extracted formal model", "extracted model used for model checking", or any
   wording that joins extraction and a formal result: no formal query deeper than one trace
   line was decided on the generated model in the audit, and none deeper than three by the
   authors.
2. "The checker model is derived automatically" or "none written by hand" without sentence 2 in
   the same paragraph; "the comparison logic is derived".
3. "Equivalent to the hand port", "equivalent up to depth 4", "agrees with the real classes" as
   a statement beyond the stated traces.
4. "The model follows changes of the checker" without sentence 5.
5. "Covers the classes B1 and B2 that the hand port cannot express."
6. Any statement about effort saved, about another IP, or about soundness of the range
   invariants and of the fixed process order.
7. Added at revision 2: any statement that the field-automation gap is closed, that the
   counters are flagged, or that the phase-level model is tractable, before Section 9 is
   completed and audited; sentences 5 and 6 above stand until then.

## 13. Revision 3: outcomes of the registered criteria (2026-11-24 and 2026-11-25)

Written as each outcome became known. The registration of Section 8 is unchanged. Outputs of
revision 3 are stored under revision-specific names; no stored file is overwritten (`AGENTS.md`
L13). Unaudited.

### 13.1 Log of outcomes

1. S1, remainder (2026-11-24, late evening). Modification M3, run under the variant name `M3r3` by the
   scratch driver `build/extract_r3/m3.py`, which calls `tools/extract/t6.py: run` with the M3
   replacement, seed 6600001, 450 runs. Real modified classes against real unmodified classes:
   169 runs changed (38 in verdict). Executable model: 450 of 450 agree. SystemVerilog model: 398
   unflagged, 398 agree; of the changed runs 162 unflagged, 162 agree. Outcome: followed.
   Evidence: `results/extraction/t6_M3_r3.json`, `lower_master_M3r3.json`,
   `translate_master_M3r3.json`. A first attempt ended without a result: the Verilator
   build of the generated model was killed by signal 9; the second attempt is the one reported.
2. S3 (night of 2026-11-24 to 2026-11-25). Scratch driver `build/extract_r3/s3.py` calling
   `tools/extract/t6.py: counters` for 300, 255, 256 and 130 consecutive one-bit patterns. Real
   classes and executable model: 300, 255, 256, 130 items and comparisons, ACCEPT. Micro-step
   model and phase-level model, both: 300 patterns give 255 with `flag_ovf`; 256 give 255 with
   `flag_ovf`; 255 and 130 are exact and unflagged. Outcome: PASS (the model raises a flag on
   the 300-pattern trace). Evidence: `results/extraction/s3_counters_r3.json`.
3. Regeneration check (same night; not a registered criterion). Both versions were
   regenerated with the unchanged tools under the names `master@r3` and `eg@r3` (an empty
   private directory in front of the include path). The regenerated `pg_phase_master_r3.sv` is
   byte-identical to the stored scratch model `pg_phase_master.sv` after renaming, and
   `pg_derived_master_r3.sv` differs from `pg_derived_master.sv` in the header comment only: the
   models tested below are those the present tools generate. Earlgrey at revision 3: 849
   statements, micro-step model 612 state bits, phase-level model 10 groups, 9,260 paths, 48
   modules, 78 instances per cycle, 470 state bits, 85,171 lines (`lower_eg_r3.json`,
   `phase_eg_r3.json`, `translate_eg_r3.json`). `translate_master_r3.json` reports 834
   statements (the include-path effect of Section 10.1).
4. S4 (same night). Command: `.venv/bin/python tools/extract/diff_models.py --version
   master --seed 6600001 --cap 3,3 --models sv --k 2,8,8,1,1,1 --jobs 1 --tag S4_r3`. 450 runs
   (replay 219 ACCEPT, 231 REJECT). `flag_sched` is raised on 411 runs (alone on 365, with
   another flag on 46); 424 runs are flagged in total; 26 runs are unflagged, and all 26 agree
   with the real classes in all compared quantities; unflagged disagreements: 0. Among the
   flagged runs 21 differ from the real classes. Outcome: PASS. Evidence:
   `results/extraction/dm_master_S4_r3.json`.
5. S6 (same night). Commands: `.venv/bin/python tools/extract/diff_models.py --version master
   --seed 9200001 --scale 4 --cap 3,3 --models svp --jobs 1 --tag S6_r3`; the same with
   `--version eg --seed 9200002`. The earlgrey model simulated is `pg_phase_eg_r3.sv` (SHA-256
   prefix `d959e8ad79e03b49`) copied to the scratch name `pg_phase_eg.sv` with the module names
   renamed, because `diff_models.py` takes a base version name.

   | Version | Runs | Replay ACCEPT / REJECT | Unflagged | Unflagged, all quantities agree | Unflagged, disagree | Flagged | Flags | Stage 1 unflagged (micro-step model, Section 3.4) |
   |---|---|---|---|---|---|---|---|---|
   | master | 1,800 | 879 / 921 | 1,568 (87.1 %) | 1,568 | 0 | 232 | `bound` 142, `bound` with `ovf` 10, `ovf` 74, `repeated` 6 | 1,565 (86.9 %) |
   | earlgrey | 1,800 | 908 / 892 | 1,571 (87.3 %) | 1,571 | 0 | 229 | `bound` 138, `bound` with `ovf` 8, `ovf` 77, `repeated` 5, `bound` with `repeated` 1 | 1,546 (85.9 %) |

   Flagged per group (master / earlgrey): A 69 / 57 of 480; B 26 / 14 of 240; C 9 / 14 of 200;
   D 29 / 31 of 400; E 11 / 13 of 200; F 88 / 100 of 280. `oob_B1_items` and `oob_B2_exp`: 40 of
   40 flagged in each version, as in stage 1. Outcome: PASS for both versions (no unflagged
   disagreement; unflagged share not below stage 1). Evidence:
   `results/extraction/dm_master_S6_r3.json`, `dm_eg_S6_r3.json`.

   Limitation found by this run: the phase-level model raises no `order_dep`. The class
   `l0_rd1_at_0`, which the two-instance testbench flagged in 24 (master) and 29 (earlgrey) of 40
   runs on the micro-step model, is unflagged in 38 and 36 of 40 runs here. The parameter `REV`
   of `pg_phase_<v>` has no effect: the order of simultaneously ready processes is fixed when the
   scheduler is evaluated at generation time. The unflagged runs of that class agree with the
   replay because the fixed order is the one Verilator chose; a run whose verdict depends on an
   order the standard leaves open is not marked by this model.
6. S7 (2026-11-25, 00:04:57 to 00:09:43). Command: `.venv/bin/python tools/extract/t3_miter.py
   master --model phase --depth 40 --docker --timeout 3600 --solver yices --name
   r3_s7_phase_d40`. The assertions of solver steps 0 to 3 hold (reached after 3, 5, 7 and 15 s);
   at solver step 4, after 191 s, the solver returned a counterexample ("BMC failed"). The
   miter's last cycle has `chk_err` = 0 in the hand port and 1 in the generated model, with equal
   counters (1 comparison, 0 drops). The counterexample was converted to a trace of 6 lines
   (`len` = 0, `reps` = 0, `data` = 0xf, `polarity` = 1; enable on line 3, done reads on lines 0,
   1, 4, 5) and replayed: the real classes REJECT with one comparison (report at
   `pattgen_scoreboard.sv:77`, the end-of-test check); the executable derived model REJECTS; the
   Python hand port REJECTS. As complete traces the three agree; the two SystemVerilog models
   differ inside the miter. Attribution: not made. Candidates, untested: the cycle in which each
   model reports the end-of-test error, and the adapter `pgd_port.sv`, which is not validated
   against the real classes (Section 3.5). Outcome: **FAIL** by the registered rule (a
   counterexample that is replayed and not attributed). Depth: no trace of three lines separates
   the models; a separating input exists at solver step 4. z3 was not run. Evidence:
   `results/extraction/s7_r3/` (`logfile.txt`, `cex_trace.txt`, `cex_plan.json`,
   `cex_replay.json`).
7. S8: **NOT RUN.** The session was closed by the owner after S7. The drop-in wrapper for the
   phase-level model was written (`t3_miter.py master --model phase --e2e`) and no product
   machine was built.

### 13.2 Outcome table

| # | Criterion | Outcome | Evidence |
|---|---|---|---|
| S1 | T6 on M1 to M6 | **PASS.** All six followed by the executable model (450 of 450 each) and by the SystemVerilog model on every unflagged run (394, 391, 398, 391, 392, 396). M1, M2, M3, M5, M6 change 44, 10, 169, 157, 143 runs of the real classes. For M2 no changed run is unflagged in the SystemVerilog model. The 24 files under `tools/extract/` have equal SHA-256 prefixes from before M1 to after M3. | `results/extraction/t6_M1.json`, `t6_M2.json`, `t6_M3_r3.json`, `t6_M4.json`, `t6_M5.json`, `t6_M6.json`; `t6_M3.json` is the earlier run of the executable model only |
| S2 | Generation stops on an untranslatable call | **PASS** (revision 2) | Section 9 |
| S3 | Counter saturation | **PASS** | `s3_counters_r3.json` |
| S4 | Micro-step budget flag | **PASS** | `dm_master_S4_r3.json` |
| S5 | Phase-level model, T1 | **PASS**, master (revision 2); earlgrey not run through Yosys | Section 9 |
| S6 | Phase-level model, T2 | **PASS**, both versions | `dm_master_S6_r3.json`, `dm_eg_S6_r3.json` |
| S7 | T3 on the phase-level model | **FAIL**: counterexample at solver step 4 after 191 s, replayed, not attributed | `s7_r3/` |
| S8 | Escape cover on oracle and generated model | **NOT RUN** | - |

## 14. Hand-written decision inventory at revision 3

Unchanged from Section 10.2; no file under `tools/extract/` was edited in revision 3. Derived:
which fields the item comparison compares, flags included; the statements of the scoreboard and
monitor (start and stop conditions, expectations, queue operations on `exp_item_q`, the body of
the end-of-test check, pin sampling, `mon_pcl`). Hand-written: the comparison operator of two
field values; the analysis FIFO; the register mirror and prediction; the moment of the
end-of-test check; the classification of reports into verdict and counters; the order within a
clock cycle and among simultaneously ready processes; the fourteen sequence-side actions.

## 15. Claims a paper may make

Section 12 stands without change: the ceiling is `docs/AUDIT_E10.md` Section 9. The following
are results of revisions 2 and 3, **unaudited**, and may not be written in a paper before an
audit:

1. Unaudited: the six source modifications of the audit, including the field-automation flag,
   are followed by the regenerated models on 450 traces each, and a boundary call without a stub
   stops the generation.
2. Unaudited: a second lowering with the scheduler evaluated at generation time has 50,871 cells
   and 470 state bits (master) and agrees in simulation with the real classes on every unflagged
   trace of 1,800 per version (1,568 and 1,571 unflagged); it has no order-dependence flag.
3. Unaudited: a bounded equivalence check of that model against the hand-written port returned
   a counterexample at solver step 4 that is not attributed.

"May not be written" of Section 12 stands; in particular no wording joins extraction with a
formal result.

## 16. Standing of the extraction line

Established (unaudited where it goes beyond `docs/AUDIT_E10.md`):

1. A program translates the statements of the PATTGEN monitor and scoreboard (445 statements of
   the checker classes, master) into an executable model and into two synthesizable
   SystemVerilog models. Hand-written parts remain: about 1,190 to 1,380 lines of binding,
   scheduler, library stubs and testbench, which contain the decisions of Section 14.
2. In simulation the generated models agree with the unmodified classes on every trace on which
   they raise no flag, on the stimuli stated. About 13 % of the traces are flagged; two stimulus
   classes are flagged entirely.
3. A change of the scoreboard or item source is followed by regeneration for the six changes
   tested; a library call without a stub stops the generation.
4. The phase-level model is accepted by Yosys and is 2.5 times smaller in cells than the
   micro-step model.

Failed:

1. T3 failed twice. On the micro-step model it did not pass three trace lines in one hour. On
   the phase-level model it produced, at solver step 4, a counterexample between the generated
   model and the hand port that is not attributed; the adapter between them is unvalidated.
2. No formal query of the project's kind was decided on a generated model. The escape cover on
   the product of oracle and generated model was not run.
3. The hand-written line count exceeds the budget of the hand ports when the testbench is
   counted. There is no saving for PATTGEN.
4. The phase-level model cannot mark order-dependent traces.

Required for a formal use, none of it built:

1. A validated adapter: the generated model behind the hand port's port list, simulated against
   the real classes on the T2 stimulus, including the cycle of the end-of-test report; then the
   attribution of the S7 counterexample.
2. T3 to depth 40 on the phase-level model, or its failure by time, after item 1.
3. One escape cover on the product of oracle and generated model, with its witness replayed on
   the real classes under L3 and L8.
4. A statement of order dependence that does not rely on a two-instance testbench, and a
   solver-checked argument for the range invariants and the per-group independence of the
   phase-level extraction.
5. An independent audit of revisions 2 and 3.

Until items 1 to 3 exist, the generated model is a simulated reference for the hand ports within
its flags, and nothing more.

Open for the lead (`README.md` Section 4, `MEMORY.md`, `AGENTS.md` Section 1): E10 revision 3:
"stage 2: S1 to S6 pass, S7 (T3 on the phase-level model) FAIL with an unattributed
counterexample at solver step 4, S8 NOT RUN; unaudited".
