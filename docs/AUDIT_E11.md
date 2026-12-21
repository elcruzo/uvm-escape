# AUDIT E11: adversarial audit of E11 (simpleadder tutorial checker) and of self-review 03

Date: 2026-12-20. Subject: `docs/RESULTS_E11.md` (revision 1), `docs/SELF_REVIEW_03.md`,
`harness/replay_simpleadder/`, `harness/formal_simpleadder/`, `rtl_harness/simpleadder/`,
`spec_simpleadder/`, `results/e11/`, at commit `0155ac6` (branch `e11-simpleadder`). Auditor:
independent agent, working in a separate git worktree with `third_party/` linked to the reference
copy. No existing file was edited; nothing was committed or pushed.

Verdict vocabulary (`AGENTS.md`, Section 3.4): VERIFIED, OVERSTATED, WRONG, UNVERIFIED.
Evidence labels: *executed* (run by the auditor in this audit), *read* (established by reading the
cited source), *API* (read-only GitHub REST call with `command gh api` on 2026-12-20).
Abbreviations: `R` = `docs/RESULTS_E11.md`, `S` = `docs/SELF_REVIEW_03.md`, `I` =
`harness/replay_simpleadder/instr_pkg.sv`, `T` = `harness/replay_simpleadder/tb_instr_top.sv`,
`G` = `harness/formal_simpleadder/gen_pairing.py`, `X` = `harness/replay_simpleadder/cross_validate.py`,
`MON` = `third_party/simpleadder/simpleadder_monitor.sv`, `SB` =
`third_party/simpleadder/simpleadder_scoreboard.sv`.

## 1. Objective

Determine, claim by claim, what in `R` and `S` is wrong, overstated or unsupported, by re-running
the documented experiments and by reading the harness and the original classes. Focus: the
statement "unmodified classes"; whether the object-reuse mechanism is shown by replay; whether the
Z3 models match the real pairing and whether the cross-validation is meaningful; the fork census;
the four-state result; the citations of `S` about the OpenTitan replay engines; overclaiming under
`AGENTS.md` rule 3.1.7 and L10.

## 2. Work performed

1. Created the worktree `uvm-escape-audit-e11` on branch `e11-simpleadder` (`0155ac6`) and linked
   `third_party/`. Free disk at start 8.9 GiB, lowest during the audit 7.7 GiB (`df -h`).
2. Re-fetched the target archive into a scratch directory: SHA-256
   `e67ce5ee1c35cfed7f34827aa80d483b396537f36c950b949d40d00b8051f7d6` matches `fetch_src.sh:7`;
   `diff -r` against `third_party/simpleadder/` reports no difference (*executed*).
3. Built both binaries with the documented commands: `bash harness/replay_simpleadder/build.sh`
   (34 s wall) and `build.sh orig` (43 s wall); Verilator 5.054, Z3 5.4.1, Icarus Verilog 13.0
   (*executed*).
4. Ran the original environment (`build/replay_simpleadder/obj_orig/Vsimpleadder_tb_top
   +UVM_TESTNAME=simpleadder_test`), `run_matrix.sh build/audit_e11`, `run_seeds.sh build/audit_e11
   200`, `gen_pairing.py 4`, `replay_witness.py build/audit_e11`, `cross_validate.py build/audit_e11`,
   `arithmetic_oracle.py`, `z3 severity.smt2`, and the two Icarus four-state benches (*executed*).
5. Ran the environment with no scoreboard override (`+SB=orig`) for mutants 0, 1, 3, 4 and 7
   (*executed*).
6. Built a scratch probe (`build/audit_e11/probe/`; Appendix A) that polls the shared prediction
   object of `simpleadder_monitor_after` every 1 ns, to time its mutation against the comparison
   (*executed*).
7. Wrote and ran an independent cross-validation (Appendix B): 300 random `(operands, emit, y)`
   inputs with N = 4, each run in the real environment under the six checker variants and
   evaluated by Z3 on the SMT text that `G` generates (1800 runs) (*executed*).
8. Re-ran the fork census through the GitHub API for the 88 direct forks and the 3 forks of forks
   (*API*), and read commit `sigasi/uvm-in-vunit-tutorial-simple-adder@b198979` (*API*).
9. Read `harness/replay/common/replay_tb.sv:291-325`, the verdict blocks of the PATTGEN, SPI Host
   and CSRNG engines, `checker_models/spi_host/FIDELITY.md:195-235`,
   `harness/replay_csrng/README.md:104, 499-515`, and the eight OpenTitan `*_scoreboard.sv`
   (*read*).
10. Wrote this file. All builds and scratch are under `build/` of the worktree; the object
    directories were removed at the end (Section 6).

## 3. Results

### 3.1 Reproduction

| # | Item | Outcome |
|---|---|---|
| P1 | `results/e11/run_orig.log` | Identical to the auditor's run except for path prefixes: 15 `Test: OK!`, `UVM_ERROR : 0`, last comparison and `$finish` at 900 ns (*executed*). |
| P2 | `results/e11/matrix.tsv` (144 runs) | Byte-identical (`diff`, *executed*). |
| P3 | `results/e11/seed_sweep.tsv` (400 runs) | Byte-identical (`diff`, *executed*). |
| P4 | `results/e11/pairing/*.smt2`, `formal_replay.json`, `cross_validation.json`, unit logs | Identical (`cmp`, JSON comparison, `diff` of `CASE`/`UNIT` lines; *executed*). |
| P5 | `results/e11/fourstate.log` | Reproduced with `iverilog -g2012` on both benches (*executed*). The command is not documented in `R` Section 3.8 or in the README. |
| P6 | `R` Section 3.8, step 5 | `(cd build/formal_simpleadder && ...)` fails in a fresh checkout: the directory does not exist and no step creates it. The auditor ran `mkdir -p build/formal_simpleadder` first. The commands that produce `pairing_results.txt` and `severity_z3.txt` are not listed. |

### 3.2 "Unmodified classes": what the factory overrides change

*Read* (`I:172-193`, `I:12-135`, `T:1-56`); *executed* where stated.

| Override | Scope | Effect on behaviour |
|---|---|---|
| `instr_test` over the test | every instrumented run | Sets overrides, then calls the original `build_phase`; the original `run_phase` runs (`I:172-193`). |
| `instr_env` over `simpleadder_env` | every instrumented run | Calls `super` and adds two passive subscribers (`I:121-135`). |
| `instr_sb` over the scoreboard (`+SB=instr`, the default, and the column "original scoreboard" of `R`) | matrix, seeds, witnesses | `compare()` logs and calls the original `compare()`; adds a `report_phase` that only prints (`I:22-38`). With no override (`+SB=orig`) mutants 0, 1, 3, 4, 7 give the same `uvm_error`, `test_passes` and `spec_violation` as `+SB=instr` (*executed*). |
| `sev_sb`, `fixed_sb` | controls | Replace `compare()` without calling `super` (`I:41-65`). Not original classes. |
| `fixed_mon_after`, `fixed_mon_before` | controls ("fresh" pairing) | Replace `run_phase` wholesale with a copy of the original body plus one `type_id::create` line (`I:68-119`; compared with `MON:20-53, 88-132`). Not original classes. |
| Top and DUT | every instrumented run | `T` is a copy of the original top with the oracle added; the DUT is `simpleadder_mut.v`, which with `+MUT=0` has no active fault branch (read against the original, `diff`). |

Finding: the original classes are compiled unmodified, and the configurations labelled
"original" (`+SB=instr +MON=orig`) are behaviourally the original checker. Every configuration
that uses `sev`, `fixed` or `+MON=fixed` runs replacement code. `R` Section 3.7, item 1, which
says each of the 7 witnesses was "replayed through the original classes with the matching
variant", is accurate only for `reuse_info_escape`; the other six run at least one replacement
method.

### 3.3 The object-reuse mechanism

1. Shown by replay (*executed*). Every `WRITE after(pred)` carries id 634 and every
   `WRITE before(dut)` id 636 (15 of 15 each, `env_seq-orig_gap-0_sb-instr_mon-orig_mut-0.log`). In
   the mutant-4 log the `CMP` lines at t = 240, 420, 600 ns show `qa=1`, `2`, `3` (stale handles
   queued) while `after_ina/inb/out` equal the newest operation. The masking of drops is an
   observation of the real classes, not an inference.
2. Timing detail wrong (*executed*, probe of Appendix A). `R` Section 3.3, item 2, states that
   the shared prediction object is next written "one clock later, when `en_i` of operation *k* + 1
   is sampled (t = 70 ns)". The probe shows no change of the object between 60 and 80 ns; the
   first mutation is between 80 and 81 ns (`MUTATE t=81 ina=0 inb=1 out=0`), i.e. two clocks after
   the comparison at 60 ns. Cause: the driver raises `en_i` with a blocking assignment at the
   rising edge of 70 ns (`simpleadder_driver.sv:35-40`), and in Verilator's order the monitor
   samples before it, so it sees `en_i` at 80 ns; the prediction write at 90 ns confirms this. The
   margin is two clocks under the observed order and one clock under the opposite order of the
   same-time-step race. The conclusion (comparison precedes mutation) holds under both orders.
   `R` Section 4, item 2 ("the margin ... is one clock") carries the same error.
3. The model assumption "`reuse`: compare `y_k` with `s_k`" (`G:9`) therefore rests on the
   replay and holds with gap 0 and gap 2 in the shipped schedule. It is a statement about
   Verilator's schedule; the race of `R` Section 5, item 3 is open.

### 3.4 Z3 models and cross-validation

1. The escape query is per trace. `G:40` asserts `(and spec_viol (not checker_error))` over one
   trace of N operations: the same form as the product-machine query `spec_viol ∧ ¬chk_err`.
2. The `false alarm` rows are unsat by construction: the model has no extra frames, no reordering,
   no X and no timing, so a checker error without a spec violation cannot be expressed. The `eot`
   escape rows are unsat by algebra: with `reuse`, `checker_error` of `eot` is
   `∃k. e_k ∧ y_k ≠ s_k ∨ ¬∀k. e_k`, which equals `spec_viol` (`G:33-39`); with `fresh`, all
   `e_k` true gives `c_k = k`. The bounded statement "no escape exists within N = 4 in this
   model" is true and carries no information beyond the model's definition. The model cannot
   represent mutant 7 (extra frames), which the real `fixed_sb` rejects only through its
   end-of-test check.
3. Witness quality. Six of the seven sat witnesses have all operands `(0, 0)`
   (`formal_replay.json`), so `reuse` and `fresh` pairing predict the same values on them;
   `reuse_sev_escape` emits no frame and has 0 comparisons (the mutant-3 case).
4. The stored cross-validation is weak (`X:10-16`, `cross_validation.json`, *executed*):
   1. `X` compares the environment with a Python re-implementation (`model_err`), not with the
      SMT model.
   2. Of the 42 runs, 14 are `info` rows, where both sides are "no error" by construction, and only
      2 runs (`reuse_sev_escape_dropmid_distinct` under `sev`, both pairings) are runs in which
      `reuse` and `fresh` predict different verdicts. "42 of 42" therefore tests the pairing
      distinction twice.
5. Independent check (*executed*, Appendix B): 300 random inputs, N = 4, 70 % emission rate and
   70 % correct values per operation, six variants each; Z3 evaluates `checker_error` and
   `spec_viol` of the SMT text produced by `G`. Agreement with the real environment on both
   `uvm_error > 0` and `spec_violation`: 1800 of 1800 runs; 85 (input, verdict) pairs in which the
   two pairings predict different verdicts, 85 of 85 agree. This supports the model as a
   description of the real classes and of the controls for value faults and dropped frames
   under the shipped schedule. It does not cover extra frames, reordering, X, or other schedules.

### 3.5 Fork census

| Claim | Check | Outcome |
|---|---|---|
| "88 forks listed by the GitHub API" (`R:10-11`) | `gh api repos/sabhp143/uvm-testbench-tutorial-simple-adder` and the paginated `/forks` | `/forks` lists 88 direct forks, the same set as `forks_scoreboard.tsv`. `forks_count` and `network_count` are 91: three forks of forks (`zeeshandildar/…`, `anaszameer/…` of `m-hariszafar/…`; `Ozayer/…` of `VenkatKPK/…`) are not in the census. |
| Sigasi `b198979`, 2022-06-22, failing branch changed to `` `uvm_error `` (`R:79-80`) | `gh api repos/sigasi/uvm-in-vunit-tutorial-simple-adder/commits/b198979` | VERIFIED: SHA `b198979c872d…`, author and committer date 2022-06-22T09:50:35Z, patch replaces `` `uvm_info("compare", {"Test: Fail!"}, UVM_LOW) `` with `` `uvm_error("compare", {"Test: Fail!"}) ``. The same commit (message "UVM-in-VUnit demo") ports the bench to VUnit, whose cleanup checks `UVM_ERROR` and `UVM_FATAL` counts, and renames `task run()` to `run_phase`. The change is part of a port to a severity-graded runner; it is not a separate defect-fix commit. |
| 87 of 88 keep `uvm_info`; 0 of 88 add an end-of-test check; every monitor file has exactly two `type_id::create` | Contents API on the default branch of all 91 forks | Reproduced: 90 of 91 have `n_uvm_error = 0`, one `uvm_info … Fail`, no `check_phase`/`report_phase`, two `create`; the exception is the Sigasi fork. 90 of 91 have scoreboard and monitor files of the same size as the upstream files. Scope limits: default branch only; only `simpleadder_scoreboard.sv` is searched for an end-of-test check (an env or test file could carry one). |
| "the severity-only fix of the Sigasi fork leaves dropped results undetected" (`R:110-111`) | | The Sigasi fork was not run. The control `sev_sb` has the same failing branch (`I:63`), and the Sigasi monitor file equals the upstream size; the statement is an inference by equivalence, not a run of the fork. |

### 3.6 Four-state result

1. `fourstate.sv` (*executed*): `bit [2:0]` captured bit by bit from a `logic` pin driven
   `x, 1, z` holds `010` and compares equal to `010` with `==`. VERIFIED as a fact of the
   language construct on Icarus; it uses a stand-alone module, not the classes, and `R` says so.
2. `dut_x.sv` (*executed*): 0 cycles with X or Z on `en_o` or `out`, sampled at falling edges,
   under the bench's own stimulus (16 operations, inputs changed 1 ns after the rising edge). The
   statement of `R:61-62` holds for that stimulus, not for the UVM driver's.
3. The pin-level oracle has the same blind spot: `T:26, 35-37` captures `out` into `bit [2:0] y`.
   R5 ("no X or Z while a frame is transmitted") is implemented nowhere, so no run in E11 could
   observe a four-state escape even on a four-state simulator.
4. The result is a latent property: it requires a DUT that drives X, and the calibrated RTL does
   not. It is not a finding about the checker's behaviour on any observed trace.

### 3.7 Citations of `S` about the OpenTitan replay engines

| `S` item | Citation | Check |
|---|---|---|
| 1, fact 1 | `harness/replay/common/replay_tb.sv:291-306` | VERIFIED: line 292 waits one rising edge, 293 `#1`, 295 `end_of_replay()`, 305 `env.scoreboard.check_phase(uvm_check_phase::get())`, 306 `$finish`. The test's `run_phase` waits on `finished` and drops its objection (lines 349-356), but `$finish` precedes the normal end of the run phase. PATTGEN and SPI Host do the same (`harness/replay_pattgen/common/replay_tb.sv:335-342`, `harness/replay_spi_host/common/replay_tb.sv:617-623`), and so does CSRNG (`harness/replay_csrng/common/replay_tb.sv:583-585`); `S` cites PWM only. |
| 1, fact 2 | "every OpenTitan scoreboard ... defines `check_phase` ... the end-of-test accounting itself therefore runs in the replay" | Definition VERIFIED: 8 of 8 `*_scoreboard.sv` contain `function void check_phase` (`grep -l`); `grep -c` gives 2 to 4. The inference is OVERSTATED: the CSRNG `check_phase` body is `super.check_phase` and a TODO, so no end-of-test accounting exists there (`harness/replay_csrng/README.md:104`). |
| 2, fact 1 | PWM verdict block | VERIFIED: `replay_tb.sv:309-316` assigns `ACCEPT` whenever no checker or harness error occurred and the run finished, with no condition on `n_items` or `n_compared`. The PATTGEN and SPI Host blocks are the same (`replay_pattgen/common/replay_tb.sv:344-351`, `replay_spi_host/common/replay_tb.sv:645-648`). |
| 2, L16 in CSRNG only | `harness/replay_csrng/README.md`, Section 7 | VERIFIED with a precision: the CSRNG check is a monitor-liveness check (clocking events, handshake counts and hashes, `README.md:499-515`); a monitor whose interface has no handshake is listed as idle and does not by itself make the run `INVALID`. |
| 2, mitigations | E05 `UNOBSERVED`/`COMPARED`; E09 "accepted with no item compared"; P46 | VERIFIED: `docs/RESULTS_E05.md` (58 occurrences of `UNOBSERVED`, tag `COMPARED` at line 135); `docs/RESULTS_E09.md:511, 787`; `MEMORY.md:131`. |
| 3, fact 2 | `checker_models/spi_host/FIDELITY.md:204-232` | VERIFIED: lines 204, 208, 224 and 232 model the `plain_item` that is written at the falling edge of `csb` and filled afterwards (the sample queue is that of the newest item; samples of a replaced item stay in `n_ign`). |

### 3.8 Per-claim table

| # | Claim (location) | Verdict | Evidence |
|---|---|---|---|
| C1 | Target commit `c2cc072`, archive SHA-256 `e67ce5ee…7d6` (`R:10`, `R:21`) | VERIFIED | Section 2, item 2. |
| C2 | "88 forks listed by the GitHub API on 2026-12-20" (`R:10-11`) | VERIFIED, incomplete | 88 direct forks listed; `forks_count` 91; three forks of forks omitted (Section 3.5). |
| C3 | The replay compiles the original classes unmodified; instrumentation by factory override (`R:26-32`) | VERIFIED | Section 3.2; `+SB=orig` equals `+SB=instr` on five mutants (*executed*). |
| C4 | Tools Verilator 5.054, Z3 5.4.1; builds about 1 and 3 minutes (`R:23-24`) | VERIFIED (versions); OVERSTATED (times) | `verilator --version`, `z3 --version`; builds took 34 s and 43 s wall on 2026-12-20. Versions differ from `AGENTS.md`, Section 4 (5.050, 4.16.0). |
| C5 | Original environment passes, 15 `Test: OK!`, `UVM_ERROR` 0 (`R:56-58`) | VERIFIED | P1. |
| C6 | Oracle clean on the unmodified RTL, 16 pairs and random (`R:59-60`) | VERIFIED, qualified | `matrix.tsv` `mut=0` rows; "unmodified RTL" is `simpleadder_mut.v` with `+MUT=0`, equal by reading, not the original file. |
| C7 | RTL drives no X/Z after time 0 (`R:61-62`) | VERIFIED, qualified | Section 3.6, item 2: under the bench's own stimulus only. |
| C8 | "The scoreboard's comparison is arithmetically right ... prints `Test: OK!` exactly when y = a + b" (`R:63-65`) | OVERSTATED | `sb_unit_test` writes the prediction `a + b` itself (`I:212-214`); the unit test checks only `==` on two 3-bit fields. The predictor (`MON:134-136`) is exercised by the `exh` rows with `mut=0` (16 of 16 pairs, 0 mismatches), not by the unit test. |
| C9 | Finding A: mismatch at `UVM_INFO`; 112 `Test: Fail!`, `UVM_ERROR` 0; `fixed_sb` 112 errors; mutant 1 passes (`R:67-76`) | VERIFIED | `SB:47-53`; unit logs (*executed*); mutant 1 with `+SB=orig` and `+SB=instr`: 15 fails, `uvm_error=0`, `test_passes=1`. |
| C10 | `severity.smt2` `sat` (`R:76`) | VERIFIED, no evidential weight | `severity` is defined as `(ite correct 0 0)`; the query restates the source reading. `R` says so. |
| C11 | Sigasi `b198979` (2022-06-22) changed the branch; "the defect was therefore noticed before" (`R:79-81`) | VERIFIED, qualified | Section 3.5: the change is part of a port to VUnit, whose cleanup grades by error count. |
| C12 | 87 of 88 forks keep `uvm_info` (`R:81-82`) | VERIFIED | Section 3.5; 90 of 91 including forks of forks. |
| C13 | One transaction object per monitor; ids 634 and 636 (`R:86-91`) | VERIFIED | Section 3.3, item 1; `MON:24-25, 90-91`. |
| C14 | Result of op *k* compared at t = 60; shared object next written "one clock later ... (t = 70 ns)" (`R:92-96`) | WRONG (detail) | Section 3.3, item 2: first mutation at 80 ns, two clocks after the comparison, in the observed schedule. Conclusion unaffected. |
| C15 | Mutant-4 table: 10/0/0 passes; `sev_sb` 10/0/0 passes; `sev_sb` + fresh 10/8/8 fails; `fixed_sb` 10/0/1 fails, 5 unmatched (`R:101-106`) | VERIFIED | `matrix.tsv`; `[eot] ... dut=0 predicted=5` (*executed*). |
| C16 | Drop masking shown by `CMP` lines (`R:108-109`) | VERIFIED | Section 3.3, item 1. |
| C17 | The severity-only fix of the Sigasi fork leaves dropped results undetected (`R:110-111`) | VERIFIED by equivalence, not run | Section 3.5, last row. |
| C18 | No fork adds an end-of-test check (0 of 88); two `create` per monitor file (`R:111-113`) | VERIFIED, scope-limited | Scoreboard file, default branch only (Section 3.5). |
| C19 | Missing/extra results table, mutants 3, 4, 7 (`R:115-123`) | VERIFIED | `matrix.tsv` rows `orig 0` (*executed*). |
| C20 | Last comparison at 900 ns, the time step in which simulation ends; loss under another simulator is a hypothesis (`R:123-128`) | VERIFIED; hypothesis correctly labelled | P1. |
| C21 | 15 items cannot cover 16 cross bins; mean 9.9 distinct pairs over 200 seeds (`R:132-134`) | VERIFIED | Mean 9.875, maximum 14 (*executed*). "No run covers all 16" is implied by 15 < 16 and needs no sweep. |
| C22 | Mutant 5 mismatches in 129 of 200 seeds; "even with the severity fix, a corner defect escapes about one regression run in three" (`R:135-137`) | VERIFIED (count); OVERSTATED (wording) | The sweep used `instr_sb` and counts mismatches, which `sev_sb` would report as errors (same condition, `I:27`, `I:62-63`); no `sev` sweep was run. "Regression run" means one 15-item test run with one seed. |
| C23 | Four-state: `x1z` captured as `010`, equal under `==`; hypothesis for the classes (`R:139-145`) | VERIFIED (construct); latent | Section 3.6. The pin oracle shares the blind spot; R5 is unimplemented. |
| C24 | Z3 results table (`R:155-162`) | VERIFIED | P4; Section 3.4. |
| C25 | 7 sat witnesses "replayed through the original classes with the matching variant" confirm escapes (`R:164-166`) | OVERSTATED | All 7 CONFIRMED (*executed*); six of seven run replacement methods (Section 3.2); six of seven have all operands `(0, 0)`. |
| C26 | "Model fidelity ... 42 of 42" (`R:167-169`) | OVERSTATED | Section 3.4, item 4: against a Python re-implementation; 2 of 42 runs discriminate the pairing. The auditor's check (1800 of 1800, 85 discriminating pairs, Z3 on the generated SMT) supports fidelity for drops and value faults. |
| C27 | Separating witness; "no escape exists within N = 4 in this model" with an end-of-test check (`R:170-172`) | VERIFIED; trivial | Section 3.4, item 2: unsat by the model's definition; extra frames are not representable. |
| C28 | Bounded statements with space, vacuity evidence and planted-defect control (`R:173-175`) | VERIFIED, weak | Vacuity of an unsat row is claimed through other queries' `sat`; the model's expressiveness limits (no extra frames, no timing) are not stated. |
| C29 | `matrix.tsv` and `seed_sweep.tsv` identical between two runs; reproduction commands (`R:179-193`) | VERIFIED (data); OVERSTATED (commands) | P2, P3, P6. |
| C30 | Section 1 question: "does the method find checker defects on a new target" (`R:11-12`) | OVERSTATED (framing) | No product machine, checker port, SBY run or documentation-only oracle was built. The defects were identified by reading the source (`spec_simpleadder/INDEPENDENCE_LOG.md:5`), confirmed by replay with mutants, and the SMT model was written after the mechanism was known (`G:6-7`). E11 is a guided replay study, not an application of the method. |
| C31 | `S` 1: PWM harness ends the run; `check_phase` called directly (`S:12`) | VERIFIED | Section 3.7. |
| C32 | `S` 1: every scoreboard defines `check_phase`, "the end-of-test accounting itself therefore runs in the replay" (`S:13`) | OVERSTATED | CSRNG `check_phase` contains no check (Section 3.7). |
| C33 | `S` 1 gap and status (hypothesis, UNVERIFIED) (`S:14-16`) | VERIFIED as labelled | No OpenTitan run made. |
| C34 | `S` 2: PWM `ACCEPT` regardless of `n_items`; L16 in CSRNG only; mitigations (`S:22-23`) | VERIFIED | Section 3.7; PATTGEN and SPI Host share the PWM verdict rule. |
| C35 | `S` 3 heading: "The per-trace query does not express transaction-level defects" (`S:28`); `R` Section 1: defects "outside the per-trace query" | WRONG | E11's own escape query is per trace (`G:40`), and it expresses severity, drop masking and missing accounting once the model contains pairing and counts. The gap is in what the port models, which `S:32` states correctly. |
| C36 | `S` 3: FIDELITY citation (`S:33`) | VERIFIED | Section 3.7. |
| C37 | `S` 3: "Every E11 defect is in this group ... extra results accepted"; "A port written from values alone reproduces none of them" (`S:34`) | OVERSTATED / UNVERIFIED | Extra results are rejected by `sev_sb` (13 errors, mutant 7), so they are a consequence of Finding A and of the missing end-of-test check, not a separate defect. No values-only port was written; a faithful port of `compare()` under `AGENTS.md` rule 3.2.1 has `chk_err` constant 0 and reproduces Finding A and the absence of end-of-test accounting. Only the handle reuse needs object lifetime in the port. |
| C38 | `S` 3: the pairing model "agrees with the real classes in 42 of 42 runs" (`S:34`) | OVERSTATED | C25, C26. |
| C39 | `S` 3 verdict "VERIFIED as a gap of the method's scope; no OpenTitan defect of this group is claimed" (`S:37`) | VERIFIED, after C35 | The gap is real for port modelling; no OpenTitan claim is made. |
| C40 | Novelty (rule 3.1.7) | VERIFIED: no claim | `R:80-81` disclaims priority for Finding A; `R` Section 5, item 4 records the search limits; no "first" or "novel" occurs in `R` or `S` (`grep`). |
| C41 | L10 (closure, completeness, unguided discovery) | VERIFIED: no explicit claim; C30 | No completeness or closure claim. The framing of `R` Section 1 invites a reading of unguided discovery; correction K9 removes it. |

## 4. Corrections to earlier claims

Required corrections to `docs/RESULTS_E11.md` (revision 1) and `docs/SELF_REVIEW_03.md`:

| # | Location | Correction | Evidence |
|---|---|---|---|
| K1 | `R` Section 3.3, item 2; Section 4, item 2 | Replace "next written one clock later ... (t = 70 ns)" and "the margin ... is one clock" with: the shared prediction object is first mutated at 80 ns, two clocks after the comparison at 60 ns, in Verilator's order; under the opposite order of the driver/monitor race at the rising edge it would be one clock. | Section 3.3, item 2; Appendix A. |
| K2 | `R` Section 3.1, item 4 | State that the unit test supplies the prediction `a + b` and checks only the comparison `==`; cite the `exh` `mut=0` rows for the predictor. | C8. |
| K3 | `R` Section 3.7, item 1 | Replace "through the original classes with the matching variant" with "through the environment with the matching variant; only `reuse_info_escape` runs the original checker code, the others run the controls `sev_sb` or `fixed_mon_*`". Record that six of seven witnesses have all operands `(0, 0)`. | C25. |
| K4 | `R` Section 3.7, item 2; `S` item 3 | Replace "the error verdict of the environment equals the model's in 42 of 42 runs" with the composition: Python re-implementation, 14 `info` rows, 2 discriminating runs. Either adopt a randomized check against the SMT text (Appendix B: 1800 of 1800, 85 discriminating pairs) or state the weak form. | C26. |
| K5 | `R` Section 3.7, items 3-4; table | State that the `false alarm` and `eot` unsat rows follow from the model's definition, and that the model has no extra frames, reordering, X or timing. | Section 3.4, item 2. |
| K6 | `R` Section 1 | "88 forks listed" to "88 direct forks listed by `/forks`; `forks_count` 91, the 3 forks of forks also keep `uvm_info` (audit re-run)". | Section 3.5. |
| K7 | `R` Section 3.2 | Add that `b198979` is the VUnit port commit, whose runner grades by `UVM_ERROR` count. | Section 3.5. |
| K8 | `R` Section 3.3, item 4 | State that the Sigasi fork was not run; the statement rests on `sev_sb` having the same failing branch. Limit "0 of 88 add an end-of-test check" to the scoreboard file on the default branch. | C17, C18. |
| K9 | `R` Section 1; `S` title and item 3 heading | Replace "does the method find checker defects on a new target" by a description of what was done (source reading, mutant replay, a hand-written SMT model written after the mechanism was known). Replace "the per-trace query does not express transaction-level defects" by "a port that does not model object lifetime, pairing and accounting cannot exhibit these defects; the per-trace query can express them (`gen_pairing.py:40`)". | C30, C35. |
| K10 | `S` item 3, "E11 evidence" | Remove "extra results accepted" as a separate defect; replace "A port written from values alone reproduces none of them" by: a faithful port reproduces Finding A and the missing accounting by rule 3.2.1; handle reuse requires object lifetime in the port. Status hypothesis until a port is written. | C37. |
| K11 | `S` item 1, fact 2 | Qualify: the CSRNG `check_phase` contains no check (`harness/replay_csrng/README.md:104`); cite the PATTGEN, SPI Host and CSRNG engines as calling `check_phase` the same way. | C32, Section 3.7. |
| K12 | `R` Section 3.6; `spec_simpleadder/requirements.md` R5 | State that the pin oracle captures `out` into `bit [2:0]` (`T:26, 35-37`) and that R5 is not implemented. | Section 3.6, item 3. |
| K13 | `R` Section 3.5, item 2 | "escapes about one regression run in three" to "escapes about one 15-item test run in three (single seed); inferred for `sev_sb` from the mismatch count". | C22. |
| K14 | `R` Section 3.8; README | Add `mkdir -p build/formal_simpleadder`, the commands for `pairing_results.txt`, `severity_z3.txt` and both Icarus benches (`iverilog -g2012 rtl_harness/simpleadder/fourstate/fourstate.sv`; `iverilog -g2012 -I third_party/simpleadder rtl_harness/simpleadder/fourstate/dut_x.sv`). Correct the build times (34 s and 43 s on 2026-12-20). | P5, P6, C4. |

## 5. Claims a paper may make

These are the ceiling (`AGENTS.md`, rule 3.1.8). Each sentence carries its qualification.

1. In the simpleadder tutorial testbench (`sabhp143/uvm-testbench-tutorial-simple-adder@c2cc072`),
   the scoreboard reports a mismatch at `UVM_INFO`, so a run graded by `UVM_ERROR` and
   `UVM_FATAL` counts passes when every result is wrong; shown by replay of the original classes
   under Verilator 5.054 with a fault-injected DUT. A fork (`sigasi/…@b198979`, 2022) already
   changed the branch to `uvm_error` when porting the bench to a count-graded runner; the
   defect is not new.
2. Each monitor allocates one transaction object and writes the same handle for every
   operation; because the scoreboard reads the values at comparison time, a DUT that drops
   results is not detected even with the severity fixed: with one result in three dropped, the
   severity-only control reports 0 mismatches on 10 comparisons, and the same control with a
   fresh object per operation reports 8. Observed under Verilator's schedule of one
   same-time-step race; other simulators not run.
3. The testbench has no end-of-test accounting; a DUT that emits no result passes with zero
   comparisons. A control with an end-of-test FIFO check rejects the no-result, dropped-result
   and extra-result mutants.
4. A hand-written bounded SMT model (N = 4) of value pairing, frame emission and the three
   verdict variants agreed with the real environment and its controls on 1800 of 1800 randomized
   runs (300 inputs, six variants), for value faults and dropped frames only; the model was
   written after the mechanism was known from replay and is not an extraction.
5. Of the 91 forks of the repository on 2026-12-20, 90 keep the `UVM_INFO` branch and none adds
   a `check_phase` or `report_phase` to the scoreboard file on its default branch.
6. Methodological observation, stated as such: a conformance port that does not model object
   lifetime, pairing order and end-of-test accounting cannot exhibit defects of this kind; the
   per-trace escape query can express them once the port does. No OpenTitan defect of this kind
   is claimed.

A paper may not claim: that the product-machine method found these defects (C30); unguided
discovery (L10); that the defects are previously unreported (rule 3.1.7, `R` Section 5, item 4);
a four-state escape of the classes (C23); model fidelity from the stored 42-run check alone
(C26); that the CSRNG replay runs end-of-test accounting (C32).

## 6. Open items

1. Not run: the Sigasi fork itself; a four-state UVM simulator; a second simulator for the
   driver/monitor race and for the end-of-run time step.
2. Not checked: branches other than the default of each fork; files other than
   `simpleadder_scoreboard.sv` and `simpleadder_monitor.sv` in the forks.
3. Not checked: whether `harness/replay/common/replay_tb.sv` line numbers cited elsewhere in the
   repository still hold on other branches.
4. Removed at the end of the audit: `build/replay_simpleadder/obj_instr`, `obj_orig` and
   `build/audit_e11/probe/obj`. Logs and JSON of the audit remain under `build/audit_e11/`
   (not versioned).

## 7. Next steps

1. Apply K1 to K14 in revision 2 of `R` and `S`; then a re-audit of revision 2.
2. Replace `cross_validate.py` by a randomized check against the SMT text (Appendix B).
3. Run the replay under a second simulator to fix the order of the race at the rising edge.

## Appendix A. Probe of the shared prediction object

Generated from `I` by appending the following class before `endpackage` (scratch copy in
`build/audit_e11/probe/instr_pkg.sv`; `tb_instr_top.sv` copied unchanged); built with the flags of
`build.sh`; run with `+UVM_TESTNAME=probe_test +TRACE`.

```systemverilog
class probe_test extends instr_test;
  `uvm_component_utils(probe_test)
  function new(string name, uvm_component parent); super.new(name, parent); endfunction
  task run_phase(uvm_phase phase);
    fork super.run_phase(phase); join_none
    fork begin bit [1:0] pa, pb; bit [2:0] po; #1;
      forever begin #1; if (sa_env.sa_agent.sa_mon_after.sa_tx != null) begin
        if (sa_env.sa_agent.sa_mon_after.sa_tx.ina != pa || sa_env.sa_agent.sa_mon_after.sa_tx.inb != pb
            || sa_env.sa_agent.sa_mon_after.sa_tx.out != po) begin
          pa = sa_env.sa_agent.sa_mon_after.sa_tx.ina; pb = sa_env.sa_agent.sa_mon_after.sa_tx.inb;
          po = sa_env.sa_agent.sa_mon_after.sa_tx.out;
          $display("MUTATE t=%0t ina=%0d inb=%0d out=%0d", $time, pa, pb, po); end end end end join_none
  endtask
endclass
```

Output excerpt: `CMP n=1 t=60 ... after_out=3`; `PIN t=75 en_i=1`; `MUTATE t=81 ina=0 inb=1 out=0`;
`WRITE after(pred) t=90 ... out=4`. The same pattern repeats every 60 ns.

## Appendix B. Randomized cross-validation

Script `build/audit_e11/xv.py` (not versioned; it needs the `obj_instr` build), run as
`python3 -I build/audit_e11/xv.py 300 7 build/audit_e11/xv_random.json` from the repository root. For each of 300 inputs (seed 7): operands uniform in 0..3;
each operation emitted with probability 0.7; each emitted value `a + b` with probability 0.7,
otherwise uniform in 0..7. Each input is run with `+SEQ=list +MUT=8 +NOPS=4 +DROP=<mask> +A<k>
+B<k> +Y<k>` under the six pairs (`+MON=orig|fixed`) × (`+SB=instr|sev|fixed`). For each run the
SMT text `gen_pairing.model(pairing, verdict, "escape")` is taken with its goal assertion
removed, the variables are fixed to the input, and Z3 returns `checker_error` and `spec_viol`.
A run agrees when `checker_error = (uvm_error > 0)` and `spec_viol = spec_violation`. Output:
`samples=300 runs=1800 agree(error and spec)=1800 pairing-discriminating (sample,verdict)=85 of
which agree=85`.
