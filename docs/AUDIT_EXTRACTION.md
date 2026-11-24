# AUDIT_EXTRACTION: independent examination of the extraction study

Date: 2026-11-24. Examiner: an agent that did not produce the deliverable (`AGENTS.md`
Section 3.4, rule 1). Deliverable under audit: `docs/EXTRACTION_STUDY.md` (commit 47d58d8), the
prototype `tools/extract/` and the stored outputs `results/extraction/`. Evidence labels follow
`AGENTS.md` Section 3.1: a statement with a command or a `file:line` is *verified*; a statement
marked HYPOTHESIS names the test that decides it. Verdict vocabulary of Section 9: CONFIRMED,
CONFIRMED WITH QUALIFICATION, REFUTED.

## Contents

1. Scope and method
2. What is and is not mechanically derived
3. Reproduction and fresh differential
4. Out-of-scenario behaviour and the `mon_pcl` check
5. Coverage and what it implies
6. The rejected routes
7. The gap to a transition system and the go/no-go test
8. Generality
9. Verdict on each claim and on the recommendation
10. Sentences that a paper or a disclosure may use today

## 1. Scope and method

### 1.1 Claims examined

| # | Claim of the study | Study section |
|---|---|---|
| R1 | The four checkers share one small process vocabulary (construct inventory). | 2 |
| R2 | A model of the PATTGEN monitor and scoreboard was derived mechanically from Verilator's JSON syntax tree: 784 statements in 66 functions, none by hand, with a 232-line hand-written binding; it agrees with the real classes on 1,500 of 1,500 master runs and 570 of 570 earlgrey runs, including the check `mon_pcl` that the hand port omits. | 5.2 |
| R3 | The derived model is executable Python, not a transition system. | 5.2.7 |
| R4 | The learning route was tried and is rejected with measurements. | 5.3 |
| R5 | Coverage of the original classes by the validation traces: monitor 91 of 127 points, scoreboard 135 of 215; five groups of statements never executed. | 5.4 |
| R6 | Model checking of the Verilated C++ was not tested; no feasibility evidence exists. | 3.2, 5.5 |
| R7 | A bounded check of the derived model against the hand port. | 5.6 |
| Rec | Route E1 with the five-part go/no-go test T1 to T5 after stage 1 (4 to 6 agent-days). | 6 |

### 1.2 Method

| Step | Action | Where |
|---|---|---|
| 1 | The translator, the kernel, the stubs and the binding were read in full. | `tools/extract/sv2py.py`, `astlib.py`, `rt.py`, `derived_pattgen.py` |
| 2 | The pipeline was re-run in a private copy (`build/audit_extract/priv/`, a copy of `tools/extract/` with symbolic links to `harness/`, `checker_models/`, `rtl_harness/`, `artifacts/`); both versions were dumped and translated twice. | Section 3.1 |
| 3 | A fresh differential of 450 runs per version was generated with the examiner's seeds and classes and run against the real classes. The cached binaries `build/pattgen_replay_<version>/replay_tb` and `build/pattgen_rtl_<version>/trace_tb` were executed; no build of a shared cache was started (both were checked to be newer than every dependency). | Section 3.2; `build/audit_extract/aud_diff.py` |
| 4 | The coverage measurement was repeated. | Section 5 |
| 5 | The SPI Host and CSRNG checker sources were spot-checked against the translator's node handlers. | Section 8 |

Scratch (not versioned): `build/audit_extract/`. No existing file of the repository was edited.
Not done: a re-run of the automata-learning experiments (R4), of the explicit-state enumeration
(R7), of the study's 930-run set and of any formal tool. Their stored outputs were read.

Machine rule. The private coverage build was started with the study's documented command, which
passes `-j 2` to Verilator; it therefore ran two compiler processes. While it ran, one
sequential stream of short replay runs was executed beside it. This exceeds the limit of one
heavy process and is recorded here as a fact of the audit.

## 2. What is and is not mechanically derived

### 2.1 Result

The statement "784 statements in 66 functions translated, none by hand" is *verified* for the
statements of the checker classes (Section 3.1: regenerated, 0 untranslated, byte-identical to
the author's output after removal of the checkout path). The translator contains no
PATTGEN-specific translation rule: no function name, signal name or lookup table keyed on a
PATTGEN identifier occurs in any statement or expression handler
(`grep -n "pattgen" tools/extract/sv2py.py tools/extract/rt.py tools/extract/astlib.py` finds
only `sv2py.py:25-31` and `:809-810`). No conditional on the design version exists in
`sv2py.py` or `rt.py`.

The statement is incomplete as a description of the model. Every part of the model in which the
four hand ports had their recorded faults (study Section 1.2: start-up state, same-time-step
order, first-line events, time base, scenario) is hand-written in the derived model as well:
in the kernel, in the stubs and in the binding. The fresh differential of Section 3.2 found a
fault in exactly that part (Section 4.1).

### 2.2 Line counts

`wc -l tools/extract/*.py`; part boundaries of `rt.py` at `:25`, `:133`, `:361`.

| Part | File and lines | Lines | Kind | Content |
|---|---|---|---|---|
| Translator, generic | `sv2py.py` (822) less the 9 lines below; `astlib.py` (85) | 898 | Hand-written, no PATTGEN identifier | Tree access; expression, statement, timing-control and function handlers; class emission. |
| Translator, PATTGEN-specific | `sv2py.py:25-31` (`ROOTS`, 16 entry points); `:809-810` (class names of the state inventory) | 9 | Hand-written, PATTGEN | Entry points. The second item affects only the statistics file. |
| Value helpers | `rt.py:25-132` | 108 | Hand-written, generic | Sign extension, bit insertion, `$sformatf`, queue methods. |
| Kernel | `rt.py:133-360` | 228 | Hand-written, generic in identifiers | **The scheduler model**: rules K1 to K5, the wake-up order, the event-detection rule, the join rules, the time wheel. |
| Library stubs | `rt.py:361-656` | 295 | Hand-written; UVM and OpenTitan knowledge | TLM FIFO, analysis port, `uvm_reg` mirror and `predict`, `uvm_object::compare`, report functions, `uvm_config_db`. |
| Binding | `derived_pattgen.py` | 232 | Hand-written, PATTGEN | Section 2.4. |
| Binding, imported | `harness/replay_pattgen/replay.py:74-92` (`CODE`, `ORDER`, `WRAP_LINES`), `:221-278` (`plan`) | 77 | Hand-written, PATTGEN, not counted by the study | The line of every sequence-side action and the order of actions within one line, per version. |
| Generated | `build/extract_ast/gen_master.py` | 2,147 | Mechanical | 66 functions, 784 statements (445 of them in the five checker classes). |

Totals: 1,529 hand-written lines shared by all IPs in intent (898 + 108 + 228 + 295), of which
523 (kernel and stubs) are semantic models and not translation; 9 + 232 + 77 = 318 hand-written
lines specific to PATTGEN. The study's figure "232-line binding" omits the 77 imported lines and
the 9 lines in the translator. The acceptance limit T5 of the study (300 lines) is already
exceeded when they are counted.

### 2.3 Special cases in the shared files

None is keyed on a PATTGEN identifier. Each encodes knowledge of UVM, of OpenTitan's DV library
or of Verilator's tree, and each is a place where a further IP can fail.

| # | `file:line` | Special case | Scope of the knowledge | Failure mode |
|---|---|---|---|---|
| 1 | `sv2py.py:33-34` (`BOUNDARY`) | Owners not translated: `uvm_*`, `dv_base_reg*`, `dv_base_env_cfg`, `dv_base_agent_cfg`, `dv_utils_pkg`, `csr_utils_pkg`, `csr_excl`, `$unit`. | OpenTitan | Loud (missing stub). |
| 2 | `sv2py.py:36-37` (`SKIP_FUNCS`) | `randomize`, `__V*`, `__m_uvm*`, `create`, `get_type*`, `*_setup_constraint` are not translated. | UVM, Verilator | Silent if a checker calls one of them for effect. |
| 3 | `sv2py.py:459-464` | A statement that contains a `CEXPR` node or refers to `constraint` or `__Vrandmode` is replaced by `pass`. | Verilator 5.050 | Silent. 2 statements in master, 22 in earlgrey (`translate_<version>.json`, `skipped_randomization_statements`). |
| 4 | `sv2py.py:421-422`, `:491-501` | `type_id::create` becomes construction of the declared class of the assignment target; arguments are truncated to the constructor's arity. | UVM | Silent with a factory override or a base-class handle as target. |
| 5 | `sv2py.py:742-752` | The fields of `compare()` are all member variables referenced by `__m_uvm_execute_field_op`. | UVM | Silent: a field registered with `UVM_NOCOMPARE` is compared. PATTGEN has one field, `data_q`, `UVM_DEFAULT` (`pattgen_item.sv:9`). |
| 6 | `sv2py.py:250-260` | `x`, `z`, `?` digits of a constant become 0; `===` and `==?` become `==` (`:40`). | 2-state model | Silent. SPI Host uses `===` and `!==` in 11 places (Section 8). |
| 7 | `sv2py.py:716-740` | Member initialisers of boundary base classes that call a function are not evaluated (12); 701 base-class data members receive the default of their type. | UVM | Silent. |
| 8 | `rt.py:128-130` | `$cast` always succeeds. | Generic | Silent. |
| 9 | `rt.py:489-498` (`Tolerant`) | Any method not defined on a register, field, block or configuration stub returns nothing and is counted. 18 distinct calls are ignored in one PATTGEN run, among them `dv_base_env_cfg::reset_asserted` and `reset_deasserted` (measured: `sim.ignored_calls`). | Stubs | **Silent.** The study's statement that tool and stub gaps are loud (Section 5.2.6) does not hold for these classes. |
| 10 | `rt.py:552-553` | `get_predicted_mask` returns 0. | PATTGEN register block (the study lists it as an annotation) | Silent for an IP with predicted fields. |
| 11 | `rt.py:570-571` | `add_reg` appends to `csr_addrs` if the block has such a list. | `dv_base_reg_block`, added for earlgrey | Silent approximation (offsets, not addresses). |
| 12 | `rt.py:654-655` | `csr_utils_pkg::clear_outstanding_access` is a no-operation. | OpenTitan | None for a verdict. |
| 13 | `rt.py:511-530` | `predict` by access type for ten access types; others raise. | UVM | Loud. Only RW and W1C are exercised (study Section 7, question 10). |
| 14 | `rt.py:253-284` (K2) | An event control fires on a difference between two examinations. | Kernel | Silent loss of a pulse within one slice. Section 4.1 shows the complementary fault in the binding. |

### 2.4 Content of the binding and of the kernel: what remains hand-written

| Hard part (fault classes of study Section 1.2) | Where it is decided in the derived model | Mechanical |
|---|---|---|
| Start-up state (F-a) | `derived_pattgen.py:56-59` (clock, reset and both pins 0), `:64-69` (`en_monitor = en_scb`, as `pattgen_base_vseq::pre_start`), `:77` (`monitor.cfg`, as `dv_base_agent::build_phase`), `:175-190` (four reset cycles, release 1 ns after the fourth edge, four idle cycles); special case 7 of Section 2.3. | No. `dv_base_scoreboard::monitor_reset` and `pattgen_scoreboard::reset` are translated and run; their inputs are set by hand. |
| Process scheduling, order within one time step (F-b) | `rt.py:213-319` (K1 to K5); `derived_pattgen.py:95-116`: clock waiters, then the pin flops, then the actions at +1 ns minus 1 ps, then the checker's `#1` resumptions; `:124-164`: one process and one settle per action. | No. The third item was changed after a disagreement in the author's differential (study 5.2.6, row 3); the last item is wrong (Section 4.1). |
| First-line events (F-c) | `derived_pattgen.py:59` (pins 0 before line 0); `rt.py:224` (the reference value of an event control is sampled when the process suspends). | No. |
| The monitor's sampling rule | The statements `get_pcl_edge` and `bit_o = pda_tx` are translated. The resolution of the `pcl`/`pda` race (both flops updated before any process runs) is `derived_pattgen.py:99-102`. | Statements yes; race resolution no. |
| Sequence-side configuration updates | `derived_pattgen.py:118-164` (fourteen actions, a transcription of `replay_tb.sv:249-298`); `replay.py:221-278` (lines), `:83-88` (order). | No. |
| End of test | `derived_pattgen.py:201-202`: one further edge, then `check_phase`. The body of `check_phase` with both `DV_EOT_PRINT` macros is translated. | Call no; body yes. |
| Verdict and counters | `derived_pattgen.py:205-215`: `n_compared` and `n_ignored` are counted from message texts ("item match!", "drop exp_item"), as `replay_tb.sv:171-176` does. | No. |
| Time base (F-d) | `derived_pattgen.py:24`, `:96`, `:107`, `:112`, `:115`: 10 ns period, actions 1 ns after the edge. | No. |
| TL-UL observation | The translated `tl_write` and `tl_read` are those of the replay engine's stub of `cip_base_scoreboard` (`harness/replay_pattgen/<version>/cip_base_pkg.sv`), not of the original base class. | Translated from a hand-written stub. |

The binding is a second transcription of `harness/replay_pattgen/common/replay_tb.sv` (408
lines) into Python. Agreement of the derived model with the replay therefore tests two things
together: the translation of the checker statements, and the fidelity of that transcription.

### 2.5 The five earlgrey additions

| Addition | Place | General or version-specific |
|---|---|---|
| Node type `TOSTRINGN` | `sv2py.py:290-291` | General (a tree node). |
| Verilator's `__Vrandmode` set-up | `sv2py.py:191`, `:460` | General for Verilator 5.050; widens special case 3. |
| `dv_base_reg_block::csr_addrs` | `rt.py:570-571` | General in intent; an approximation. |
| `inside` on a queue | `rt.py:110` | General. |
| `uvm_tlm_fifo::is_empty` | `rt.py:485-486` | General. |

None is a version-specific patch. All five are coverage growth of the shared tool. The
observation that follows is the study's own (5.2.6): a second version of the same checker
needed five additions, so the claim "written once for all IPs" for the 1,529 shared lines is a
HYPOTHESIS (test: stage 2 of the study's plan), and test T4 failed at its first application.

## 3. Reproduction and fresh differential

### 3.1 Regeneration from the pinned sources

Commands, run in `build/audit_extract/priv/` (2026-11-24):

```
.venv/bin/python tools/extract/dump_ast.py master      # exit 0, 15.0 s
.venv/bin/python tools/extract/dump_ast.py eg          # exit 0, 15.0 s
PYTHONHASHSEED=1  .venv/bin/python tools/extract/sv2py.py master ; shasum -a 256 build/extract_ast/gen_master.py
PYTHONHASHSEED=77 .venv/bin/python tools/extract/sv2py.py master ; shasum -a 256 build/extract_ast/gen_master.py
(the same two commands for eg)
```

| Quantity | master | earlgrey |
|---|---|---|
| Generated lines | 2,147 | 2,209 |
| Functions; statements; suspension points; untranslated | 66; 784; 33; 0 | 64; 849; 32; 0 |
| SHA-256 of the generated file, two runs with different hash seeds | `213abf12...2d5e80`, equal | `40c1b0b9...a015b2`, equal |
| SHA-256 after removal of the prefix `build/audit_extract/priv/` from the embedded paths | `e300e904...e931ad` | `719eb0cf...b30f75` |
| SHA-256 of the author's file `build/extract_ast/gen_<version>.py` | `e300e904...e931ad` | `719eb0cf...b30f75` |
| `results/extraction/translate_<version>.json` against the regenerated file | equal (parsed JSON) | equal |

1. The pipeline runs from the pinned sources to the model with the documented commands.
2. The output is deterministic for a fixed checkout path.
3. Qualification: the generated file contains the absolute path of the checkout (28 report calls carry `filename=`), so its hash is not portable, and variable names carry Verilator's
   node identifiers. Both dumps made here and the author's dump gave the same identifiers; the
   stability of the tree across Verilator versions is not established (study Section 7,
   question 5).
4. `python3 tools/extract/inventory.py` in the private copy reproduces
   `results/extraction/inventory.json` byte for byte (`cmp`).
5. Not backed by a stored output: the study's statement that the master set was repeated
   after the earlgrey additions (5.2.5, item 1). `diff_master_fidelity_set.json` (06:52) and
   `diff_master_fresh_4711001.json` (06:56) predate the last change of `rt.py` and `sv2py.py`
   (07:19). The statement is confirmed by this audit for the 570-run set (Section 5.1, item 2);
   the 930-run set was not repeated.

### 3.2 Fresh differential against the real classes

Command: `.venv/bin/python -B build/audit_extract/aud_diff.py <version> <seed> <out.json>`;
seeds 7301977 (master) and 7301978 (earlgrey); outputs `build/audit_extract/fresh_master.json`,
`fresh_eg.json`. Base traces come from the RTL binary of the version with configurations drawn
by the examiner (boundary values of `len`, `prediv` up to 9, `reps` up to 5, all-zero and
all-one data). Compared per run, as in the study: verdict, number of monitor items,
`n_compared`, `n_ignored`, line of the first checker report, every item.

| Group | Runs per version | Content |
|---|---|---|
| A | 120 | The 19 classes of `replay_diff.py` (the unperturbed trace, the 8 perturbation classes of the replay validation, the 10 classes of the hand port's differential) with its random plans, on fresh configurations. |
| B | 60 | `cfg.chk_prediv` set (`mon_pcl` active): clean, stretched at bit N/2, stretched at a random bit by 1 to 3 lines, shortened by one line, random `pcl` flips; in 30 % the agent update is placed while `pcl` runs. |
| C | 50 | Events on the first trace line: `pcl` high on line 0; the pattern starting on line 0; agent update and enable write on line 0; a done read on line 0; a `pcl` pulse on lines 0 and 1 with `chk_prediv`. |
| D | 100 | Per-event write cycles: 50 runs with all thirteen actions on random lines in sequence order; 50 runs with every action on an arbitrary line, some twice, some absent. |
| E | 50 | Random pins (5 %, 20 %, 50 % of the lines redrawn) with random plans; 20 % with `chk_prediv`. |
| F | 70 | Outside the hand port's scenario (Section 4). |

Result, master (verified; 450 runs, 207 ACCEPT, 243 REJECT, 0 harness errors):

| Group | Runs | Replay ACCEPT / REJECT | Verdict agrees | Item count agrees | `n_compared` agrees | First-error line agrees | All quantities agree (`fifo`) | Same, `lifo` |
|---|---|---|---|---|---|---|---|---|
| A | 120 | 80 / 40 | 120 | 120 | 120 | 120 | 120 | 120 |
| B | 60 | 13 / 47 | 60 | 60 | 60 | 60 | 60 | 60 |
| C | 50 | 21 / 29 | 50 | 50 | 50 | 50 | 50 | 50 |
| D | 100 | 43 / 57 | 100 | 98 | 100 | 100 | 98 | 98 |
| E | 50 | 10 / 40 | 50 | 50 | 50 | 50 | 50 | 50 |
| F | 70 | 40 / 30 | 60 | 60 | 60 | 60 | 60 | 60 |
| Total | 450 | 207 / 243 | 440 | 438 | 440 | 440 | 438 | 438 |

Result, earlgrey (verified; 450 runs, 206 ACCEPT, 244 REJECT, 0 harness errors):

| Group | Runs | Replay ACCEPT / REJECT | Verdict agrees | Item count agrees | `n_compared` agrees | First-error line agrees | All quantities agree (`fifo`) | Same, `lifo` |
|---|---|---|---|---|---|---|---|---|
| A | 120 | 77 / 43 | 120 | 120 | 120 | 120 | 120 | 120 |
| B | 60 | 15 / 45 | 60 | 60 | 60 | 60 | 60 | 60 |
| C | 50 | 23 / 27 | 50 | 50 | 50 | 50 | 50 | 50 |
| D | 100 | 46 / 54 | 99 | 97 | 99 | 99 | 97 | 97 |
| E | 50 | 5 / 45 | 50 | 50 | 50 | 50 | 50 | 50 |
| F | 70 | 40 / 30 | 60 | 60 | 60 | 60 | 60 | 60 |
| Total | 450 | 206 / 244 | 439 | 437 | 439 | 439 | 437 | 437 |

Disagreements, master: 12. All 12 have one cause (Section 4.1): `cfg.channel_done` is set to 1
and to 0 by two actions of one line.

| Run | Class | Actions on the line | Real classes | Derived model |
|---|---|---|---|---|
| 265 | D, arbitrary | line 41: `cd1`, `cd0` | ACCEPT, 0 items | ACCEPT, 1 item |
| 325 | D, arbitrary | line 25: `rd1`, `cd1`, `cd0` | ACCEPT, 0 items, 1 ignored | ACCEPT, 1 item, 1 ignored |
| 383, 390, 397, 404, 411, 418, 425, 432 and two more | F, `rd1` and `cd0` on one line | `rd1`, `cd1`, `cd0` | **REJECT** (`pattgen_scoreboard.sv:76`), 0 items | **ACCEPT**, 1 item, 1 compare |

Disagreements, earlgrey: 13, all with `cd1` and `cd0` on one line (checked for each run from its
plan): 10 runs of the class "`rd1` and `cd0` on one line" (real classes REJECT at
`pattgen_scoreboard.sv:249` of that version, derived model ACCEPT with one item and one
compare); 3 runs of group D, one of them with a different verdict (run 275: real classes REJECT,
derived model ACCEPT) and two with one item too many.

Sum over both versions: 900 runs; verdict agrees on 879; all quantities agree on 875; 25
disagreements, of which 21 are verdict disagreements, every one in the direction "derived model
accepts, real classes reject".

No run depends on the kernel's wake-up order (`fifo` against `lifo`: 0 of 900).

Reading:

1. On groups A, B, C and E (280 runs per version) the derived model agrees with the real
   classes in every quantity. These groups contain the perturbation classes of the replay
   validation, first-line events and the period check.
2. On per-event timing (group D) and outside the scenario (group F) it does not: the model
   publishes an item that the real monitor never publishes, and in the ten runs of one class per
   version it accepts a trace that the real classes reject.
3. The study's result "2,070 of 2,070" is confirmed as a count and is a property of its
   stimulus: no trace of `replay_diff.py` places `cd1` and `cd0` on one line.

## 4. Out-of-scenario behaviour and the `mon_pcl` check

### 4.1 The fault: the binding splits one time step of the testbench

1. Real bench: `replay_tb.sv:300-305` executes all actions of a line in one loop of one process.
   `tl_write`, `tl_read` and the two assignments to `cfg.channel_done` consume no time, so no
   other process runs between two actions of a line. With `cd1` and `cd0` on one line the
   monitor's `wait(cfg.channel_done[channel])` (`pattgen_monitor.sv:68`) never observes the
   value 1. No item is published; the expectation stays in `exp_item_q`; the end-of-test check
   reports it (`pattgen_scoreboard.sv:76`).
2. Derived model: `derived_pattgen.py:124-164` runs each action as a process of its own and
   calls `sim.settle()` after it (`:148`, `:155`, `:160`; `rt.py:316-319`). The monitor runs
   between `cd1` and `cd0`, observes 1 and publishes.
3. Confirmation by experiment (`aud_diff.py`, option built into the script: the actions of a
   line are queued and executed as one process, followed by one settle; the generated model and
   the kernel are unchanged): with this change the
   model agrees with the real classes in every quantity on 450 of 450 master runs and 450 of 450
   earlgrey runs, under both wake-up orders (`build/audit_extract/fresh_master2.json`,
   `fresh_eg.json`, key `one_slice_disagreements`: empty). The 25 disagreements disappear and
   none is introduced. The change is an experiment in the examiner's scratch script; the file
   `tools/extract/derived_pattgen.py` is unchanged and still has the fault.
4. Class of the fault: F-b (order within one time step), silent, in the hand-written binding.
   It is the second fault of this class in the binding (the first: study 5.2.6, row 3). It was
   not detectable by the study's differential and it is not detectable by the kernel's
   `fifo`/`lifo` comparison, which permutes wake-ups and not slice boundaries.
5. Relevance for the real regression: the sequences separate `channel_done = 2'b01` and
   `channel_done = 2'b00` by at least two TL-UL writes (`checker_models/pattgen/FIDELITY.md`
   Section 6.2, N2). The coincidence is outside the scenario. A formal search over free action
   inputs reaches it at once unless it is excluded by an assumption; the hand port flags it
   (`scn_oob`), the derived model has no flag.

### 4.2 Stimulus outside the hand port's scenario (group F)

Conditions from `checker_models/pattgen/FIDELITY.md` Section 6 (B1, B2, N1, N2) and Section 5
(A2). 70 runs per version; master:

| Class | Runs | Real classes ACCEPT / REJECT | Derived model, all quantities agree | Hand port |
|---|---|---|---|---|
| N1: enable write and done read on one line | 10 | 10 / 0 | 10 | flags `scn_oob` in 10; agrees in 10 |
| N1: done read and disable on one line | 10 | 10 / 0 | 10 | flags 10; agrees in 10 |
| N1: read of 0 and read of 1 on one line | 10 | 10 / 0 | 10 | flags 10; agrees in 10 |
| N2: done read (with `channel_done = 1`) and `channel_done = 0` on one line | 10 | 0 / 10 | **0** | flags 10; agrees in 0 |
| B1: six to eight bursts, one expectation at most (more than 4 uncompared items) | 10 | 0 / 10 (`S`:77) | 10 | no input (`channel_done = 1` without a done read; `replay_diff.py:216`) |
| B2: 16 to 19 expectations, no pin activity | 10 | 0 / 10 (`S`:76) | 10 | no input (done reads without `channel_done = 1`; `replay_diff.py:216` requires both on the same lines) |
| A2 violated: `SIZE`, `PREDIV` or `DATA` written after the enable write | 10 | 10 / 0 | 10 | no flag; agrees in 10 |

Earlgrey: the same counts in every row (N1: 30 of 30; N2: 0 of 10; B1, B2, A2: 30 of 30).

1. Where the hand port is silent or has no input (B1, B2, A2: 30 runs per version) the derived
   model agrees with the real classes. Limit of class A2: the replay engine carries one
   configuration per trace, so a late write changes the time of a write and not its value; the
   class does not separate the models (the hand port agrees on it as well). This is the advantage that the study claims for unbounded
   containers, and it is confirmed.
2. Where the hand port raises a flag, the derived model agrees in the three N1 classes and is
   wrong in the N2 class. The derived model carries no scenario flag of any kind; "Reduced" for
   fault class F-f (study Section 3.1) is not supported for the executable model.

### 4.3 The `mon_pcl` check

1. Original source: `artifacts/opentitan_pattgen/master/pattgen_agent/pattgen_monitor.sv:150-169`.
   The task waits for `cfg.chk_prediv[channel]` (`:153`) and for one sampling edge (`:154`), then
   forks a counter of `clk_i` edges (`:158-161`) and a loop that, 1 ns after each sampling edge,
   checks `free_run_cnt == cfg.div[channel]` with `DV_CHECK_EQ` and clears the counter
   (`:162-167`). It is a check of the `pcl` period in core-clock cycles.
2. The hand port omits it, by its own record: `checker_models/pattgen/FIDELITY.md:92` ("The only
   period check, `mon_pcl`, waits on `cfg.chk_prediv`; no file ... assigns `chk_prediv`"),
   `:157` ("`mon_pcl` absent"), `:175` ("not modelled: never enabled"), `:533` (23 of 26 runs
   rejected by the real classes, 22 of them accepted by the port).
3. Qualification already recorded by the replay audit: the earlgrey chip-level sequence
   `chip_sw_patt_ios_vseq` sets `chk_prediv` (`harness/replay_pattgen/AUDIT_01.md` Section 7.3,
   secondhand there). The check is inactive in the block-level regression only.
4. Generated code: `gen_master.py`, function `mon_pcl` (28 statements, 4 suspension points); it
   contains the wait, the two loops, the `#1` delay and the check, statement for statement
   (read).
5. Execution, fresh traces (master): group B, 60 runs with `chk_prediv`, 47 rejected by the real
   classes, 37 of them through the check (`pattgen_monitor.sv:167` of the patched copy, `:165`
   of the artifact); group C, 10 further rejections through the check with a `pcl` pulse on
   lines 0 and 1; group E, 6. The derived model agrees in all quantities, first-error line
   included, on all 60 + 50 + 50 runs under both wake-up orders. The hand port agrees on 25 of
   the 60 runs of group B and on 0 of the 10 first-line runs. Earlgrey: 35 + 10 + 16
rejections through the check in groups B, C and E; the derived model agrees on all 160 runs;
the hand port on 26 of 60 in group B and on 0 of the 10 first-line runs.
6. The agreement rests on the hand-placed order of the `#1` resumptions
   (`derived_pattgen.py:103-112`). It holds for the classes run here, including agent updates
   placed during the pattern.

The claim is CONFIRMED and is extended by this audit from 78 runs on 26 fixed configurations
with the default plan to 120 further runs per version with random configurations, stretches and
plans.

## 5. Coverage and what it implies

### 5.1 Reproduction

Commands, in the private copy (2026-11-24):

```
.venv/bin/python tools/extract/build_cov.py master                                   # exit 0, 992 s
.venv/bin/python tools/extract/diff_derived.py --cov --tag fidelity_set --jobs 1     # 570 runs
.venv/bin/python tools/extract/cov_report.py fidelity_set
.venv/bin/python -B build/audit_extract/aud_diff.py master 7301977 fresh_master2.json audfresh
.venv/bin/python tools/extract/cov_report.py audfresh
```

| File | Points | Study, 570-run set | Private build, the same 570-run set | Private build, the examiner's 450-run set |
|---|---|---|---|---|
| `pattgen_monitor.sv` | 127 | 91 | 91 | 91 |
| `pattgen_scoreboard.sv` | 215 | 135 | 135 | 138 |
| `pattgen_channel_cfg.sv` | 35 | 27 | 27 | 27 |
| `pattgen_item.sv` | 79 | 29 | 29 | 29 |
| `pattgen_agent_cfg.sv` | 136 | 2 | 2 | 2 |

1. R5 is reproduced exactly: the same counts per file and per category, and the same set of
   lines with uncompleted points as `results/extraction/coverage_master_fidelity_set.json`
   (set difference empty in both directions).
2. The same run reproduces the differential of the study on its own set with the regenerated
   model and the final tool: 570 of 570 in all quantities under both orders, hand port 547 of
   570 (`build/audit_extract/priv/results/extraction/diff_master_fidelity_set.json`). This
   closes item 5 of Section 3.1 for the 570-run set.
3. The examiner's set, which adds arbitrary action lines, several patterns per trace and
   out-of-scenario classes, completes three further points, all on one line: the failing arm of
   `DV_EOT_PRINT_TLM_FIFO_CONTENTS` (`pattgen_scoreboard.sv:77`). It completes no other point.
   The study's statement that the reached set is a property of the scenario classes is
   confirmed and sharpened: apart from `S`:77, the unreached set is a property of the replay
   engine's action alphabet and cannot be reduced by any trace generator.
4. The study's reading rule for a count of 0 (a block that suspends and never resumes is not
   counted) was not re-derived from the generated C++; the list of Section 5.2 uses the study's
   classification of each zero, checked against the source lines.
5. The size figures of study Section 3.2 were reproduced on the private build: 3,045 `.cpp`
   files, 434,515 lines with headers, 671 `co_await` in 106 files.

### 5.2 Consequence for every PATTGEN port-validation claim made so far

The replay engine has fourteen actions (`replay_tb.sv:273-292`). It has no action for a reset
after line 0, for `cfg.error_injected`, for channel 1, for a register read other than
`INTR_STATE`, or for a write of `INTR_TEST`. Every validation set of the project for PATTGEN is
a set of traces of this engine: the replay validation (`harness/replay_pattgen/validate.py`),
the hand port's differential (`FIDELITY.md` Section 10.2, 570 runs per version), the hand port's
audit (320 random traces and directed rows per version), the study's 2,070 runs, and the 900
runs of this audit. The following original statements have therefore never been executed to
completion by any validation trace, and for these behaviours neither the hand port nor the
derived model has execution evidence. Line numbers: artifact, master.

| Original lines | Behaviour | Affected claims |
|---|---|---|
| `M`:70, else arm | The monitor drops an item when `reset_asserted` or `error_injected` is set. | Hand port: `n_mon_dropped` and the `err_inj` input are unvalidated. Derived model: translated, never run. |
| `M`:93-99 | `reset_thread`: clearing of `error_injected`, `length`, `channel_done` at a reset. | Hand port abstraction A9 (single reset) is a scope limit, not a tested equivalence. |
| `M`:105-108 | `error_channel_process` after `posedge error_injected`. | Hand port rows for `err_inj`; `checker_models/pattgen/AUDIT_01.md` states this by reading. |
| `M`:113-119 | `monitor_ready_to_end`. | None for a verdict of the replay; the end-of-test watchdog of the real bench is absent from all evidence. |
| `S`:77, failing arm | Report of an item left in `item_fifo` at the end of test. | Not reached by the 570-run and 930-run sets of the study or by the hand port's differential (study 5.4.3). **Reached by this audit**: 13 runs of the fresh master set are rejected at `S`:77 (3 in group D, 10 in class B1) and the derived model agrees on all of them; the hand port has no input for the 10 B1 runs. |
| `S`:136-144 | Writes to `PREDIV_CH1`, `DATA_CH1_*`. | Channel 1 is outside every port and every validation (A8). |
| `S`:167-177 | `INTR_TEST` write. | None for a verdict (`intr_exp` is never compared). |
| `S`:220-233 | Read of a register other than `INTR_STATE` and `DV_CHECK_EQ(csr.get_mirrored_value(), item.d_data)`. | **The scoreboard's register read check is a check of the real checker that no port models and no trace exercises.** A statement that a port "reproduces the checker" excludes it; a formal search with either model cannot find an escape or a false alarm through it. |
| `S`:245 | `disable fork` of `compare_trans` at a reset. | As `M`:93-99. |
| `S`:104-105, 189-190, 225-226; `M`:125 failing arm | `uvm_fatal` arms. | Unreachable in the trace format. |

Statements about the two ports that remain supported: accept/reject agreement on the pattern
compare (`S`:249-266), the expectation generation (`S`:268-288), the enable, disable and done
handling (`S`:145-166, 199-211), the monitor's bit capture (`M`:41-88, 122-143), the first
end-of-test check (`S`:76) and, for the derived model only, `mon_pcl` (`M`:150-169) and the
second end-of-test check (`S`:77).

Not measured by the study and not by this audit: coverage of the earlgrey classes; coverage of
the base classes inside the translation boundary (`dv_base_scoreboard`, `dv_base_monitor`), for
which coverage was switched off (`tools/extract/build_cov.py`, `cov.vlt`).

## 6. The rejected routes

### 6.1 Learning (R4)

The measurements are real and the stored outputs are consistent with the text
(`results/extraction/learned_*.json`, `conf_*.json`); one counterexample was re-run here: the
word `EN DONE CD0 11 00 10` is rejected by the real classes of both versions at the first
end-of-test check and by the derived model on the same line. The experiment was not set up to
fail in its scenario (the smallest one), in its alphabet (9 letters) or in its membership
oracle; the 8,000-run budget of the replay-oracle run is small, and the study covers that by
the sizing runs with the hand port (up to 778,683 queries). Two choices limit what the result
shows. First, the equivalence oracle is the study's own random-walk test (`learn_pattgen.py`,
`BatchEq`): no conformance test with a completeness bound (W-method or Wp with a stated number
of extra states) was tried, although the cheap oracles would have permitted it; what is
measured is that L* and KV with random-walk equivalence return wrong models, not that learning
"does not converge". Second, the output function (the end-of-test verdict of every prefix, as
a Moore machine) and the sink for a second enable enlarge the target, and the size of the
minimal machine is unknown because the enumeration of study Section 5.6 did not converge. The
conclusion that learning is not a source of models for formal use is sound for a different
reason, which the study also gives: the guarantee is that of the equivalence test, and the
data (pattern bits, `len`, `reps`) requires one automaton per configuration. The wording
"reached its scalability limit at the first scenario" is OVERSTATED; "no correct model was
obtained with random-walk equivalence testing at up to 7.8 x 10^5 queries" is what was shown.

### 6.2 Model checking of the Verilated C++ (R6)

Nothing was run, and the study says so in three places (3.2, 5.5, 6.4). The route is therefore
untested, not rejected, and the study's table labels it correctly ("no evidence for or
against"). The size figures were reproduced on the private coverage build of this audit (Section 5.1,
item 5). The
reason given for not testing (no tool installed, no global install permitted) is a constraint
of the session and not a property of the route; a container or a private prefix was not tried.
The structural obstacles listed (coroutines, the dynamic scheduler, the UVM library start-up
before the first checker statement) are by inspection and are plausible; none is evidence of
infeasibility. One point favours the route and is absent from the study's comparison: route B is
the only one in which the scheduling within a time step is not hand-written, and Section 4.1
shows that this is where the derived model fails. Recommendation 6.4, item 2 of the study (a
one-day probe that first shows a tool accepting one Verilated coroutine) is proportionate.

## 7. The gap to a transition system and the go/no-go test

### 7.1 What the executable model uses that has no direct synthesizable counterpart

Counts: `grep -c` on the regenerated `gen_master.py`; run-time maxima:
`build/audit_extract/aud_bounds.py` over the 450 fresh runs per version.

| Construct of the Python model | Measured | Needed for a synthesizable transition system |
|---|---|---|
| Coroutines: `yield` at 33 suspension points in 201 statements; `yield from` through nested task calls | 33 points | One program counter per process slot; every task with a timing control inlined into its callers or given a call stack of fixed depth. |
| Dynamic process creation: 11 `fork` statements, three inside loops (`pattgen_monitor.sv:52`, `:127`; `pattgen_scoreboard.sv:183`) | Up to 1,199 processes created in one run; up to 32 alive at once | A static process tree; a bound per `fork` in a loop; `disable fork` as a reset of a subtree of counters. |
| The settle loop (`rt.py:286-297`): processes run until none is ready | Up to 30 process slices in one clock cycle (master), 22 (earlgrey); the source states no bound | A bound *k* on slices per cycle and a combinational unrolling of *k* scheduler steps, or *k* micro-cycles per clock cycle with a stalled environment. An overflow flag. |
| Sub-cycle phases of the binding: edge, flops, +1 ns minus 1 ps, +1 ns, falling edge | 5 phases | A fixed phase order inside the step function; the `#1` of `mon_pcl` as a phase, not as time. |
| Closures and frames: 77 frame objects, 27 closures, 6 accessor pairs for `ref` and `output` arguments | - | Flattening of every frame that lives across a suspension into state registers; `ref` arguments resolved statically. |
| Object handles: `pattgen_item` created per pattern and per expectation; handles held in queues and in task locals | - | An object pool sized by the queue bounds, or value semantics for items. |
| Unbounded queues: `data_q` (up to 65,536 bits per item), `exp_item_q`, the TLM FIFO | Observed here: 19 expectations, 7 queued items (out-of-scenario classes) | Bounds with overflow flags. A stored `data_q` of 65,536 bits per item times the queue depths is not usable; a bound on `(len+1)(reps+1)` is a scenario restriction that the hand port does not have (its streamed comparison, A1, is not derivable by lowering, as the study states). |
| Strings: 39 `$sformatf` calls; two `case` statements on `csr.get_name()`; an associative array indexed by a string (`cfg.ral_models[ral_name]`) | - | Partial evaluation of the register model to constants; register identity as an enumeration; messages removed. |
| Counters derived from message texts (`derived_pattgen.py:209-213`) | - | An annotation that marks the statements which count as a compare and as a drop. |
| Integers | Masked to the declared width wherever the tree gives one | None beyond checking that every state variable has a width. |
| Exceptions for `break` and `return` (3 jump blocks) | 3 | Structured control flow. |

### 7.2 Assessment of the recommendation

1. Route E1 is the right direction for the statements of the checker: the regenerated model
   reproduces the real classes on every in-scenario class run here and on the period check, and
   it removed a class of port faults that the audits of the hand ports did not record but that
   exists (the omitted `mon_pcl`, the unreached `S`:77).
2. The trusted base did not shrink to "the binding and the annotations". It is the kernel (228
   lines), the stubs (295), the binding (232 + 77) and the replay engine's testbench that the
   binding transcribes. The one silent fault found by the study and the one found by this audit
   are both in this base.
3. The effort figure "4 to 6 agent-days" for stage 1 is not supported by evidence in the
   repository. No effort figure for any hand port is recorded (study Section 1.2). The spike
   obtained its result in one session because Python supplies generators, closures, garbage
   collection, unbounded lists and strings; each row of Section 7.1 is a compiler pass that
   does not exist. The reusable part of `sv2py.py` is the front end and the expression
   translation (about 450 lines); the statement and function back end is to be rewritten for a
   state-record form. Stage 1 also asks for two back ends (Python record and SystemVerilog), two
   versions and five tests. HYPOTHESIS of this audit: stage 1 costs more than the PATTGEN hand
   port did (389 lines of SystemVerilog); the test is stage 1 itself, with the hours recorded.
   The return, if any, begins with the third IP, where Section 8 lists constructs that need new
   kernel rules.

### 7.3 The go/no-go test

| Test | Assessment |
|---|---|
| T1 | Adequate. |
| T2 | Uses the 1,500 runs on which the binding was developed and which cannot detect the fault of Section 4.1. Required addition: the fresh classes of Section 3.2 (per-event action lines, several actions per line, first-line events, `chk_prediv`), and a rule for traces outside the scenario (a flag, or agreement). |
| T3 | The miter against the hand port under `!cfg_oob && !scn_oob` excludes the region where the derived model is wrong and, because the hand port has no `chk_prediv` input, the check that distinguishes the two models. T3 measures tractability; it gives no fidelity evidence beyond the hand port's own. Required addition: every counterexample and a sample of non-counterexamples replayed (rule L3 covers the first half only). |
| T4 | Adequate; failed once. |
| T5 | The 300-line limit is exceeded today if the imported plan and the entry points are counted (318 lines, Section 2.2). The limit should count them, and the lowered binding. |
| Missing | A criterion on the kernel and stubs (they are per-IP risk, not per-IP lines); a coverage criterion (study Section 7, question 8). The no-go rule "more than two kernel rules beyond K1 to K5" counts rules, not their faults: the fix of Section 4.1 changes no rule and changes a verdict. |

### 7.4 The single most likely point of failure

The lowering of the scheduler: the bounded unrolling of the settle loop inside one clock cycle.
The executable model needs up to 30 process slices per cycle, each slice able to resume any of
33 suspension points, with process creation and `disable fork` inside the loop, and the order
of the slices is what decides the verdict in every disagreement found so far (study 5.2.6, row
3; Section 4.1). A lowered model must reproduce that order exactly to pass T2, and its
unrolled step relation, multiplied by the depth of 40, is what the solver receives in T3.
HYPOTHESIS: T3 does not terminate within one hour without bounds on `len` and `reps` that the
hand port does not need; test: T3.

## 8. Generality

R1 was reproduced as a text count (`inventory.py`, Section 3.1, item 4). The observation "one
small set of process constructs" is true of the keywords and understates the differences that
matter to this translator. Spot-check against the sources (`grep`, 2026-11-24):

| Checker | Construct | `file:line` | What the translator and kernel do today |
|---|---|---|---|
| SPI Host | Computed delay in picoseconds: `#(quarter_period * 1ps)`, `#(spi_clk_half_period/2 * 1ps)` | `spi_host_scoreboard.sv:121`, `:162`, `:439`, `:442` | `s_DELAY` (`sv2py.py:607-612`) emits the delay expression in the owner's time unit. Real-valued arithmetic has no expression handler: translation stops with `Unsupported`. The binding's clock (`derived_pattgen.py:96`) has no sub-cycle pin events. |
| SPI Host | `$time` differences | `spi_host_scoreboard.sv:153`, `:163`, `:173` | No handler: `Unsupported`. |
| SPI Host | Named event: `->event_sw_rst`, `@(negedge rst_n or event_sw_rst)` | `spi_host_scoreboard.sv:638`, `:95` | No statement handler for the trigger. Rule K2 detects value changes; an event trigger is not a value change. A new kernel rule. |
| SPI Host | 4-state comparison of interface nets, `===`, `!==` | 11 occurrences in the monitor and scoreboard | Translated as `==` with X and Z read as 0 (special case 6): **silent**. |
| SPI Host | Backdoor read: `csr_rd(.ptr(ral.status), .value(status), .backdoor(1'b1))` | `spi_host_scoreboard.sv:404`, `:434`, `:518`, `:558`, `:609` | `csr_utils_pkg` is behind the boundary and has no stub for `csr_rd`: loud at run time; then a bound input per register. |
| CSRNG | Clocking block: `@(posedge cfg.vif.mon_cb.cmd_rsp.genbits_valid)`, 12 event controls on clocking blocks | `csrng_monitor.sv:79`, `:114` | K2 compares current values. A clocking-block input is a sampled value that changes at the clock event; the kernel has no sampling region. A new kernel rule, and a new place for a same-time-step fault. |
| CSRNG | DPI: `sv_dpi_aes_crypt_block` | `csrng_scoreboard.sv:452` | Boundary call without a stub: loud. In Python the function can be called or reimplemented; in the lowered form it needs the abstraction that the hand port already designed. |
| CSRNG | `uvm_hdl_read` | `csrng_scoreboard.sv:617` | As the SPI Host backdoor read. |
| CSRNG | `DV_SPINWAIT` (7), `disable fork` inside the macro argument | `csrng_scoreboard.sv:142-156` | `dv_utils_pkg` is behind the boundary; the macro expands in place to a fork with a time-out delay, which the kernel supports. The time-out value needs the time base. |
| CSRNG | Process handle or `disable <label>` | none | The inventory's single entry (`csrng_scoreboard.sv:661`) is a false positive of its regular expression (`inventory.py:60`): the line is a message string containing the words "disable during". |

What breaks first:

1. SPI Host: the translation, at the first computed delay or `$time` (loud). Behind it stands
   the larger change: a time base finer than the clock in kernel and binding, and the named
   event. The silent risk is the 4-state comparison.
2. CSRNG: the first event control on a clocking block, either as an unknown node or, worse, as a
   translated change detection without sampling semantics. Then the DPI call.

Not checked: how Verilator 5.050 represents these constructs in the JSON tree; no tree of SPI
Host or CSRNG was dumped in this audit.

## 9. Verdict on each claim and on the recommendation

| # | Verdict | Basis |
|---|---|---|
| R1 | CONFIRMED WITH QUALIFICATION | Inventory reproduced byte for byte. It is a count of regular-expression matches in the text, with at least one false positive (Section 8, last row); Section 8 lists five constructs outside the kernel's rules. |
| R2, derivation | CONFIRMED WITH QUALIFICATION | 784 statements in 66 functions are generated, deterministically, with no PATTGEN-specific rule and none written by hand (Sections 2.1, 3.1). Hand-written: 228 lines of scheduler model, 295 lines of library stubs, 318 lines specific to PATTGEN (the study states 232). Every hard part of a port is in the hand-written lines (Section 2.4). |
| R2, agreement | CONFIRMED for the stimulus of the study and for 280 fresh in-scenario runs per version; **REFUTED as a general statement about the model**: on 25 of 900 fresh runs, all with two assignments to `cfg.channel_done` on one line, the model differs from the real classes, and on 21 of them it accepts a trace that the real classes reject (Sections 3.2, 4.1). The cause is in the binding. |
| R2, `mon_pcl` | CONFIRMED | Section 4.3. |
| R3 | CONFIRMED | The study states the limit itself; Section 7.1 gives the list. |
| R4 | CONFIRMED WITH QUALIFICATION | Measurements stand. "Does not converge" is OVERSTATED: only random-walk equivalence testing was tried (Section 6.1). |
| R5 | CONFIRMED | Reproduced exactly in a private build (Section 5.1). Master only; base classes excluded from the instrumentation. The consequence drawn in the study (five unexecuted groups) is correct and is extended in Section 5.2 to every PATTGEN validation claim. |
| R6 | CONFIRMED | Correctly labelled as untested. |
| R7 | CONFIRMED WITH QUALIFICATION | Stored outputs read (`cover_enumerated_len1_data1_fifo2_vs_hand.json`: 56,737 of 56,737; `..._vs_replay.json`: 2,000 of 2,000); not re-run. One configuration (`len` = 1, `data` = 1), one enable, pins held on event letters, enumeration not converged, soundness of the fingerprint assumed. The alphabet places one event per line, so it cannot reach the fault of Section 4.1. |
| Rec | CONFIRMED WITH QUALIFICATION | Direction supported. Conditions: (1) the binding fault of Section 4.1 is corrected and the classes of Section 3.2 join the acceptance set before any lowering; (2) T2, T3 and T5 are amended as in Section 7.3; (3) the effort figure is carried as a hypothesis and the hours of stage 1 are recorded; (4) hybrid E2 (the derived model as a second reference for the hand ports) is used only inside the scenario until (1) is done. |

Open items of this audit: the enumeration and learning runs were not repeated; no earlgrey
coverage; no tree of a third IP.

## 10. Sentences that a paper or a disclosure may use today

Each sentence is supported by a command of this document or of the study. No sentence claims
novelty (`AGENTS.md` Section 3.1, rule 7).

1. "For one checker (OpenTitan PATTGEN, two versions), every statement of the monitor,
   scoreboard, item and configuration classes, 784 statements in 66 functions for the master
   version, is translated by a program from Verilator's elaborated syntax tree into an
   executable Python model; none is written by hand."
2. "The model additionally consists of a hand-written scheduler model (228 lines), hand-written
   stubs of the UVM library (295 lines) and a hand-written environment binding (about 320
   lines for PATTGEN, including the action schedule)."
3. "On replayed traces inside the scenario of the regression's sequences the executable model
   agrees with the unmodified UVM classes in verdict, item count, compare count and first-error
   line: 2,070 runs of the study and 560 fresh runs of an independent examination."
4. "The model reproduces a period check of the original monitor that the hand-written port
   omits, on 78 runs of the study and on 120 further runs per version."
5. "An independent examination found one class of traces, outside the sequences' scenario (two
   sequence-side assignments in one time step), on which the executable model accepts and the
   real classes reject; the cause lies in the hand-written binding, not in a translated
   statement."
6. "Line coverage of the original classes shows that no validation trace of any PATTGEN model
   executes the reset handling, the error-injection path, the monitor's drop path or the
   scoreboard's register read check."
7. "The model is an executable model. No transition system was generated and no model checking
   was run on a derived model."

Sentences that may not be used today:

1. "The checker model is derived mechanically" without sentence 2.
2. "The derived model agrees with the real classes on all traces" or any wording without the
   scenario restriction and without sentence 5.
3. Any statement that the derivation removes the start-up, scheduling or first-line fault
   classes; it relocates them into the kernel and the binding.
4. Any statement about SPI Host, CSRNG or PWM, about a synthesizable form, or about effort per
   IP; these are hypotheses with named tests.
5. "Verified translation", "equivalent", or any statement of independence from the simulator's
   scheduling (the study's own Section 6.4, item 5).
