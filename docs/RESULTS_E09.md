# Session report: E09, a requirement-by-requirement soundness matrix for UVM checkers

Date: 2026-11-24. Author: agent (experiment E09). Commit range: uncommitted.

Status: **not audited.** Every ESCAPE cell of this report has a witness accepted by the real,
unmodified PATTGEN monitor and scoreboard classes in the reduced replay environment of
`harness/replay_pattgen/`, for one pattern on channel 0. Every SOUND cell is a bounded property of
the checker **port** composed with the documentation oracle, with the four controls of
`docs/DESIGN_SOUNDNESS_MATRIX.md`, Section 8. Nothing is established in the dvsim bench. The PWM
part (Section 3.6) is a prototype whose result is NOT DECIDED in every cell. Evidence labels
follow `AGENTS.md`, Section 3.1.

## 1. Objective

Design and prototype a query that yields a guarantee in the escape direction: a statement of what
a testbench checker does reject, per documented requirement, in which every cell is a bounded
proof with controls or a replay-confirmed witness, and whose partition does not depend on the
checker. Completion criterion: the design document; the matrix for PATTGEN master and earlgrey
with all controls; the comparison with the mechanisms of E06; the PWM prototype if time allows.

## 2. Work performed

1. Read the background named in the assignment (`docs/AUDIT_E04.md` Section 4, `docs/AUDIT_E05.md`
   Section 3, `docs/AUDIT_E06.md` Sections 3 and 9, `docs/RESULTS_E05.md` Section 3.9,
   `docs/RESULTS_E06.md` Section 3.3) and the PATTGEN and PWM components. No file outside the
   ownership of this experiment was edited.
2. Wrote the design: `docs/DESIGN_SOUNDNESS_MATRIX.md`.
3. Wrote the PATTGEN product machine `harness/formal_matrix/pg_matrix.sv.in`, its generator
   `gen_pg_matrix.py` (generated file `pg_matrix.sv`, 234 cover statements: 117 cells, one escape
   cover and one vacuity cover each, plus four control covers), the runner `run_mx.py`, the witness
   validator `validate_mx.py` and the planted-defect generator `make_controls.py`. The sequence
   side is copied from `harness/formal_pattgen/pg_conf_free.sv`.
4. Wrote the driver `experiments/e09_matrix.py`, the condensed tables `experiments/e09_summary.py`
   and the cross-check against the E06 witnesses `experiments/e09_known.py`.
5. Ran three exploratory stages (`m1`, `m2`, `x3` under `build/formal_matrix/`) on earlier
   revisions of the machine. They are not results; they fixed the sub-cells (Section 3.1, item 4)
   before the definitive runs.
6. Ran the definitive stages on one revision of `pg_matrix.sv` (SHA-256 `3dd59c5ec7a53ed5...`,
   `results/e09/provenance.json`): six main stages and nine planted-defect control stages, one of them repeated (Sections 3.2, 3.3.3 and 5, item 9), and
   validated 489 witnesses on the real classes.
7. Wrote the PWM prototype: `harness/formal_matrix/pwm_matrix.sv.in`, `gen_pwm_matrix.py`,
   `run_pwm.py`, `validate_pwm_mx.py`, `experiments/e09_pwm.py`; ran its main stage twice (Section 3.6). The result is NOT DECIDED.
8. Checked the two incidents reported by the coordinator on 2026-11-24 (Section 3.7).

## 3. Results

### 3.1 The query

The full definition is `docs/DESIGN_SOUNDNESS_MATRIX.md`. In summary:

1. A cell is a predicate on the trace, the configuration and the outputs of oracle instances. No
   cell reads a checker signal.
2. Tier A, cell `A<R>`: the first specification violation is attributed to REQ-R. Sub-cells `AN`
   (no silent-layer pin deviation before the violation) and `AQ` (both pins at the programmed
   inactive levels on every line before the enable).
3. Tier P, cell `P_<X>`: the whole trace is specification-clean for the configuration in which the
   documented parameter `X` alone has another value (a second oracle instance, the twin, with the
   bounded-latency reading), and violates the specification for the real configuration under its
   most permissive reading. Nested levels: `PQ` (quiet before the enable, at the twin's levels),
   `PD` (the twin is clean in its silent layer on every line: the default reading of the changed
   configuration). Sub-cells on the direction or value of the changed parameter.
4. Sub-cells and sub-spaces were fixed after the exploratory stages showed that every cell is
   reachable in the unrestricted space, and before the definitive runs: `PQ`, the direction
   sub-cells, the sub-spaces `reg` (inactive levels 0) and `reg_p0` (and `POLARITY` = 0). All are
   predicates on documented fields or on the pins.
5. Opportunity to object: the test has ended through the sequence (done read, clear, disable, end
   of test; `check_phase` applied) and the violating line precedes the end-of-test line. Escape:
   opportunity and `chk_err` = 0 after `check_phase`.
6. Per cell `C`: `e_C = cover(escape and C)`, `v_C = cover(opportunity and C)`. Verdict rule:
   design, Section 8.6.

### 3.2 Space, depth, stages

Common to all stages (verified: `results/e09/matrix.json`, key `bounds`; `pg_matrix.sv`):

| Item | Value |
|---|---|
| Scenario | One pattern, channel 0, configuration and `update_pattgen_agent_cfg` before line 0, one enable, done read, clear, disable, end of test |
| Configuration | `PREDIV` <= 1, `LEN` <= 1, `REPS` <= 1 (`T_max` = 16 lines), `DATA` free (64 bits), `POLARITY` and both inactive levels free unless restricted by the space |
| Schedule | `en_at` 1..2; `done_lag` 2..3; `dis_gap` 3..4 with `clr_gap` 1..`dis_gap`-2; `cd0_lag` 1..2; `eot_lag` 1..2; `INTR_STATE` polls free between the enable write and the done read |
| Pins | `pcl`, `pda`, `intr_done` free on every line; `intr_done` falls only at the clear write |
| Bound on the done event | `intr_done` first rises on a line <= `DMAX` = 22 = `en_at_max` + 3 + `T_max` - 1 + 2 |
| Assumed low | `cfg_oob` and `scn_oob` of the port, `cfg_oob` of both oracles |
| Race | No trace in which `pda` changes on a line on which the monitor samples (`NORACE`) |
| Depth | 36 = `DMAX` + 11 (sum of the largest lags) + 3. End-of-test line <= 33; the covers are evaluated at step <= 35, the last step |
| Oracles | Real: `LAT_OPEN` = 1, defaults. Twin: `LAT_OPEN` = 0, `SETTLE` = 0, defaults |
| Solver | Yices 2.8.0, SBY v0.71-7-gb21f778, Yosys 0.71+77, image `tapeout-toolchain:20261123` |

Command: `.venv/bin/python experiments/e09_matrix.py run --jobs 2`, then
`experiments/e09_matrix.py report`, `experiments/e09_summary.py`, `experiments/e09_known.py`.

| Stage | Version | Space | Status | Wall (s) | Covers reached / unreached | `c_long` | `c_clean_max` | `c_nocmp` | Witnesses: confirmed escape / detected / control / not confirmed |
|---|---|---|---|---|---|---|---|---|---|
| `mx_m_full` | master | full | DONE | 1998 | 212 / 26 | unreached | step 28 | unreached | 61 / 31 / 2 / 0 |
| `mx_m_reg` | master | inactive levels 0 | DONE | 1210 | 197 / 41 | unreached | step 28 | unreached | 53 / 30 / 2 / 0 |
| `mx_m_reg_p0` | master | inactive levels 0, `POLARITY` = 0 | DONE | 1316 | 186 / 52 | unreached | step 28 | unreached | 42 / 21 / 2 / 0 |
| `mx_e_full` | earlgrey | full | DONE | 1569 | 212 / 26 | unreached | step 28 | unreached | 60 / 34 / 2 / 0 |
| `mx_e_reg` | earlgrey | inactive levels 0 | DONE | 1147 | 199 / 39 | unreached | step 28 | unreached | 52 / 24 / 2 / 0 |
| `mx_e_reg_p0` | earlgrey | inactive levels 0, `POLARITY` = 0 | DONE | 1152 | 187 / 51 | unreached | step 28 | unreached | 44 / 25 / 2 / 0 |

1. No run contains an undriven or implicitly declared wire (`run_mx.py` marks such a run VOID;
   none occurred). Label: verified, `results/e09/stages/*.json`, field `status`.
2. Every one of the 489 witnesses agrees across the SystemVerilog machine, the Python port, the
   Python oracle (including the Python evaluation of the twin) and the real classes: 312 confirmed
   escapes (ACCEPT, sequence order check passed, not race-dependent, baseline RTL clean), 165
   vacuity witnesses REJECTED by the real classes, 12 control witnesses, 0 not confirmed. Label:
   verified, `results/e09/witnesses/*_witnesses.json`.
3. `c_nocmp` is unreached in every stage: within the bounds no escape exists without a compare.
   Every escape witness has `n_compared` = 1 on the real classes.

### 3.3 The matrix

Notation: S = SOUND within the bounds of Section 3.2 (all controls passed), E = ESCAPE (witness
confirmed on the real classes), 0 = EMPTY (vacuity cover unreached: the space holds no trace of
the cell), - = no cell. Tier A triple: `A` / `AN` / `AQ`. Tier P triple: `P` / `PQ` / `PD`.
Source: `results/e09/summary.md`, generated; per-cell steps, witnesses and controls:
`results/e09/tables.md`, `results/e09/matrix.json`.

#### 3.3.1 Master (`pattgen_checker_master.sv`, d19cc6e4)

| REQ | In-scope violations | Tier A, all three spaces | Parameter | full: P/PQ/PD | reg: P/PQ/PD | reg_p0: P/PQ/PD | Sub-cells (reg; reg_p0 where different) |
|---|---|---|---|---|---|---|---|
| 01 Half period | first violation attributed to REQ-01; `PREDIV` misread (0 for 1, 1 for 0) | E/E/E | `PREDIV` | E/E/E | E/E/E | E/E/E | lt E/E/E; gt E/E/E |
| 02 Polarity | attributed to REQ-02; `POLARITY` inverted | E/E/E | `POL` | E/E/E | E/E/E | E/E/E | to1 E/E/E; to0 E/E/E (0 in reg_p0) |
| 03, 04 Bit slot, bit order | attributed to REQ-03 or REQ-04; another data word (differing in a transmitted bit) | E/E/E | `DATA` | E/E/E | **E/E/S** | **E/S/S** | - |
| 05 Pattern length | attributed to REQ-05; `LEN` misread | E/E/E | `LEN` | E/E/E | E/E/E | E/E/E | lt **E/E/S**; gt E/E/E |
| 06 Repetitions | attributed to REQ-06; `REPS` misread | E/E/E | `REPS` | E/E/E | E/E/E | E/E/E | lt **E/E/S**; gt E/E/E |
| 07 Completion levels | attributed to REQ-07; an inactive-level field inverted | E/E/E | `IPCL`, `IPDA` | E/E/E; E/E/E | E/E/E; E/E/E | E/E/E; E/E/E | to1 E/E/E; to0 0/0/0 |
| 08 Levels while not sending | attributed to REQ-08; as REQ-07 | E/E/0 (full: E/E/0) | `IPCL`, `IPDA` | as REQ-07 | as REQ-07 | as REQ-07 | as REQ-07 |
| 09 Constant while inactive | attributed to REQ-09 | full E/0/E; reg E/0/E; reg_p0 0/0/0 | - | - | - | - | - |
| 10 Start not before the enable | attributed to REQ-10; pattern starts 1 or 2 lines before the enable | E/E/E | `EARLY` | E/E/E | E/E/E | E/E/E | d1 E/E/0; d2 E/E/E |
| 11 Start from the beginning | attributed to REQ-11 | E/E/E | - | - | - | - | - |
| 12 Disable | attributed to REQ-12; disable ignored | E/E/E | `NODIS` | 0/0/0 | 0/0/0 | 0/0/0 | - |
| 13 No done before completion | attributed to REQ-13; pins legal, `intr_done` early | E/E/E | `DONE` | E/E/E | E/E/E | E/E/E | - |
| 14 Done on completion | none: no deadline in the specification layer | 0/0/0 | - | - | - | - | - |
| 15 Done state persists | none: `CHECK_STICKY` = 0 | 0/0/0 | - | - | - | - | - |

#### 3.3.2 Earlgrey (`pattgen_checker_eg.sv`, 5f6c2406, earlgrey documentation)

The earlgrey matrix equals the master matrix in every tier P cell and in every tier A cell except
the following (the cell verdicts are verified, `results/e09/summary.md`; the reasons are by reading of `spec_pattgen/requirements.md`):

| Cell | master | earlgrey | Reason |
|---|---|---|---|
| `AN09`, full and reg | 0 | E | The earlgrey documentation admits two levels after completion (`requirements.md`, D-1); a change inside the set is a REQ-09 violation with a nominal prefix. |
| `A09`, `AN09`, `AQ09`, reg_p0 | 0/0/0 | 0/0/0 | No difference, listed for completeness: with `POLARITY` = 0 and inactive levels 0 the admissible sets are singletons in both versions, so no change inside a set exists. |
| `PD_IPDA_to0`, full | E | 0 | Earlgrey admits `pda` = 0 as an inactive level for every `INACTIVE_LEVEL_PDA`; the default reading of the changed configuration is then legal for the real one. |

SOUND cells of earlgrey: `PD_DATA`, `PD_LEN_lt`, `PD_REPS_lt` in reg and reg_p0; `PQ_DATA` in
reg_p0. The same cells as master.

#### 3.3.3 Reading of the SOUND cells

Each statement holds for the SystemVerilog port of the named version, one pattern on channel 0,
`PREDIV`, `LEN`, `REPS` <= 1, the schedule ranges of Section 3.2, `intr_done` first high by line
22, no race-dependent trace, `cfg_oob` and `scn_oob` low.

| # | Statement | Space | Check the statement rests on (planted defect that opens the cell) |
|---|---|---|---|
| S1 | A trace that is the documentation's default reading of a configuration whose data word differs from the programmed one, and that violates the specification for the programmed configuration, is rejected. | inactive levels 0, both polarities | per-bit comparison (`nocmp`, step 13) |
| S2 | The same for every admissible reading of the changed data word (latency 0 to 3, one-cycle `pda` lag, one-cycle completion window, any admissible behaviour after the disable), provided both pins are at level 0 on every line before the enable. | inactive levels 0, `POLARITY` = 0 | per-bit comparison (`nocmp`, step 12) |
| S3 | A trace that is the default reading of a configuration with a smaller `LEN` (0 for 1) is rejected. | inactive levels 0, both polarities | end-of-test report of the unmatched expectation (`noeot`, step 13) |
| S4 | A trace that is the default reading of a configuration with a smaller `REPS` (0 for 1) is rejected. | inactive levels 0, both polarities | end-of-test report (`noeot`, step 13) |

S3 and S4 do not rest on the comparison: with the bit comparison removed the cells stay closed.
A pattern that is too short is caught only because the expected item is left in the queue at
`check_phase`.

#### 3.3.4 Why the larger cells are ESCAPE

Each row is one confirmed witness (real classes ACCEPT, `n_compared` = 1).

| Cell | Space | What the admissible reading or the configuration contributes | Witness |
|---|---|---|---|
| `PD_DATA` | full | `INACTIVE_LEVEL_PCL` = 1 with `POLARITY` = 0: the default level of `pcl` on line 0 is a rising edge for the monitor, which takes a bit before the enable (the false-alarm configuration F1 of E06, here in the escape direction). | `mx_m_full` (`results/e09/tables.md`, Section 4) |
| `PQ_DATA` | reg | `POLARITY` = 1: in the latency interval `pcl` may take both levels (`requirements.md`, REQ-08, A-13: "without constancy"), so a sampling edge precedes the pattern; the monitor takes the inactive `pda` level as bit 0. | `mx_m_reg_trace79.txt` |
| `P_DATA` | reg_p0 | `pcl` = 1 on line 0 followed by its return to 0: a settling transient before the enable, which the oracle admits (`requirements.md`, REQ-08; `docs/AUDIT_E06.md`, Section 6.3). | `mx_m_reg_p0_trace35.txt` |
| `PQ_LEN_lt`, `PQ_REPS_lt` | reg_p0 | After the disable the oracle admits pin activity until the pins return (REQ-12, rule A); one `pcl` pulse there supplies the missing bit before `cfg.channel_done` is cleared. The oracle attributes the first violation to REQ-13 (the done event of the shorter pattern is early for the programmed one). | `mx_m_reg_p0_trace20.txt`, `mx_m_reg_p0_trace21.txt` |
| `PD_LEN_gt`, `PD_REPS_gt` | reg_p0 | None: the default reading of a longer pattern whose first bits equal the expectation. Bits after the expected count are not sampled. | `results/e09/tables.md`, Section 4 |
| `PD_PREDIV_lt`, `PD_PREDIV_gt` | reg_p0 | None: the half period is not checked. | same |
| `PD_POL` | reg_p0 | None: with a constant data word the inverted clock yields the same sampled bits. | same |
| `PD_IPCL_to1`, `PD_IPDA_to1` | reg_p0 | None: the pins are read only at the sampling edge. | same |
| `PD_EARLY_d2` | reg_p0 | None: a pattern that starts two lines before the enable. | same |
| `PD_DONE` | reg_p0 | None: `intr_done` high from line 0. | same |

### 3.4 Summary metric

Soundness coverage = requirements with a SOUND base cell / requirements in scope (design, Section
10). Source: `results/e09/summary.json`. The figures are identical for master and earlgrey except
the scope of tier A (noted).

| Space | Level | In scope | SOUND base cell | Partly sound (a sub-cell SOUND) | ESCAPE base cell |
|---|---|---|---|---|---|
| full | A | 13 | 0 | 0 | 13 |
| full | P, PQ, PD | 10 | 0 | 0 | 10 |
| reg | A | 13 | 0 | 0 | 13 |
| reg | P, PQ | 10 | 0 | 0 | 10 |
| reg | PD | 10 | 2 (REQ-03, REQ-04) | 2 (REQ-05, REQ-06: the direction "shorter") | 8 |
| reg_p0 | A | 12 | 0 | 0 | 12 |
| reg_p0 | P | 10 | 0 | 0 | 10 |
| reg_p0 | PQ | 10 | 2 (REQ-03, REQ-04) | 0 | 8 |
| reg_p0 | PD | 10 | 2 (REQ-03, REQ-04) | 2 (REQ-05, REQ-06) | 8 |

1. REQ-03 and REQ-04 share the parameter `DATA`; the two SOUND rows are one cell. Counted by
   cell, the SOUND base cells are 1 of 9 non-empty parameters at level PD in reg, and 1 of 9 at
   levels PQ and PD in reg_p0.
2. In tier A the coverage is 0 of 13 in every space: for every requirement the oracle enforces,
   some trace whose first violation is attributed to it is accepted.
3. REQ-12 is in scope in tier A only; its tier P cell is EMPTY (a channel that ignores the
   disable after a completed pattern shows the completion levels, which are legal for a disabled
   channel). REQ-14 and REQ-15 are outside the specification layer.

### 3.5 Comparison with the mechanisms recorded in E06

`experiments/e09_known.py` computes, with the Python oracle alone, the cells that contain each of
the 98 CONFIRMED ESCAPE witnesses of the E06 reference stages (`c1n_m_reg`, `c1n_e_reg`,
`c5_m_reg`, `c5_e_reg`), and reads the verdict of those cells in the reg space
(`results/e09/tables_known.md`, `results/e09/known.json`).

| Check | Result |
|---|---|
| K1: every E06 witness lies in at least one ESCAPE cell | 98 of 98 |
| K2: no E06 witness inside the bounds of the matrix space lies in a SOUND cell | 0 violations |

| Mechanism (E06) | Variant | E06 witnesses | Tier A cells that contain them (all ESCAPE) | Tier P cell that exhibits the mechanism by its own witness |
|---|---|---|---|---|
| K1 pins read at one instant | K1a `pda` wrong between sampling edges | 16 | A01..A06, A10, A11 | none: not a single-parameter deviation |
| | K1b `pda` level before the enable | 4 | A08 | `PD_IPDA_to1` |
| | K1c `pda` level after the last bit | 9 (+6 shared with K3b) | A03..A07, A09 | `PD_IPDA_to1` |
| | K1d `pda` level after the done read or the disable | 7 (+12 shared with K4a) | A07, A09, A12 | `PD_IPDA_to1` |
| K2 no time reference | K2a wrong half period | 10 | A01, A02, A10 | `PD_PREDIV_lt`, `PD_PREDIV_gt` |
| | K2b pattern begins before the enable | 2 (`LEN` 2..3, outside the bounds) | A03..A06 | `PD_EARLY_d2`, `PQ_EARLY_d1` |
| K3 sampling stops after the expected count | K3a additional periods and bits | 10 | A01..A07, A10, A11 | `PD_REPS_gt`, `PD_LEN_gt` |
| | K3b `pcl` level after completion | 6 (shared with K1c) | A07 | `PD_IPCL_to1` |
| K4 bits after publication | K4a `pcl` edges after the done read | 6 (+12 shared with K1d) | A01, A02, A04, A07, A10, A11, A12 | none: not a single-parameter deviation |
| K5 done interrupt not checked | K5a `intr_done` early | 16 | A13 (and others by union) | `PD_DONE` (4 of the 16 E06 witnesses lie in `P_DONE` or `PQ_DONE`) |

1. All five mechanisms and all ten trigger variants fall in ESCAPE cells. None falls in a SOUND
   cell.
2. Tier P rediscovers K1b, K1c, K1d, K2a, K2b, K3a, K3b and K5a through its own witnesses, each in
   its default-reading cell. K1a and K4a have no tier P cell: a glitch between two sampling edges
   and clock edges after publication are not the legal behaviour of any single-parameter twin.
   They appear in tier A only.
3. The two requirements E06 names as unchecked (the `pcl` period, REQ-01; the done time, REQ-13)
   are ESCAPE at every level in every space.
4. The data-comparison requirements are SOUND at level PD with inactive levels 0, and at level PQ
   with `POLARITY` = 0 in addition; they are ESCAPE at level P and in tier A. The expectation "the
   matrix shows the data comparison as sound" holds for the default-reading cells and fails for
   the permissive readings, for the three reasons of Section 3.3.4 (line-0 level, latency-interval
   edges, settling edge), all of which are the mechanism K2 (the monitor counts bits from reset
   release and has no enable input).
5. Not in E06 as a mechanism: `PD_POL` (an inverted clock with a constant data word is accepted).
   It is an instance of K2 (no time reference for the sampled edge) and K1 (levels unobserved),
   not a new mechanism. Label: hypothesis by reading of the witness; test: a mutant with inverted
   `pcl` in the E06 mutant campaign.

### 3.6 PWM master, plain mode (prototype)

Status: **prototype; every cell is NOT DECIDED.** No PWM statement of this section is a result.

1. Machine: `harness/formal_matrix/pwm_matrix.sv` (scenario v2 copied from
   `harness/formal/conf_top2.sv`: `HONEST_START`, `PLAIN_ONLY`, `EN_AFTER_CNTR`, `X_RESETDC`;
   scoreboard lead 3..4; `CLK_DIV` = 0, `DC_RESN` <= 1). Cells: `A01`..`A26`; twins `RESN`,
   `PHASE`, `DUTY`, `INVERT` at levels `P` and `PD`. Opportunity: 7 pulse cycles after the later
   of the first violation and the scoreboard-side `PWM_EN` write (design, Section 5.3). Depth 52.
   Command: `.venv/bin/python experiments/e09_pwm.py run --jobs 1`.
2. First run (stored under `build/formal_matrix/pwm_rev1/`, not a result): the covers read the
   checker's combinational verdict in the horizon step, and the validator did not read the twin
   configuration from the witness. 13 of 24 witnesses were not confirmed. Both defects were
   corrected (covers registered one step after the horizon; witness cut at the horizon line; twin
   read from the VCD) and the stage was run again.
3. Second run, `pw_m_plain`: DONE, 1898 s, 52 covers reached, 42 unreached, no undriven wire.
   Formal outcome, as a **hypothesis** (test: item 4):

   | Cells | Escape cover | Vacuity cover | Reading if the pipeline were validated |
   |---|---|---|---|
   | `P_PHASE`, `PD_PHASE` | unreached | step 30 | candidate SOUND |
   | `P_DUTY`, `P_DUTY_lt`, `P_DUTY_gt` and their `PD` cells | unreached | step 30 | candidate SOUND |
   | `P_RESN_lt`, `PD_RESN_lt` | unreached | step 46 | candidate SOUND |
   | `P_RESN_gt`, `PD_RESN_gt` | step 44 | step 44 | candidate ESCAPE; witness accepted by the real classes with 11 compared items, and still accepted after extension by 21 pulse cycles |
   | `P_INVERT_to0`, `PD_INVERT_to0` | step 27 | step 27 | candidate ESCAPE; accepted with 3 compared items and after extension |
   | `P_INVERT_to1`, `PD_INVERT_to1` | step 22 | step 22 | witness not confirmed |
   | `A03`, `A06`..`A14` | steps 22 to 36 | same | accepted at the horizon; four witnesses are rejected once extended (not escapes), the others not confirmed |
   | 16 further tier A cells | unreached | unreached | EMPTY (blink and heartbeat requirements, and requirements the oracle uses as context tags only) |

4. Why nothing is reported. (a) Of the 21 witnesses of the second run 7 are NOT CONFIRMED: the
   Python oracle finds the twin not clean, or the Python port and the real classes reject, on the
   cut trace, while the SystemVerilog machine reports the opposite at the cover step. The cause
   is not established; the candidate is a one-line misalignment between the registered covers and
   the trace the validator cuts. Until it is found no cell has the agreement that
   `docs/DESIGN_SOUNDNESS_MATRIX.md`, Section 8.5, requires, and the unreached covers are not
   trusted either. (b) The control cover `c_cmp0` is reached (step 22): an accepted trace exists
   at the horizon with no item compared after the base step. The horizon is counted from the
   scoreboard-side `PWM_EN` write, which leads the core-domain enable by 3 to 4 cycles and may
   precede the counter start; the derivation of `H` in the design is therefore wrong for this
   scenario and must count from the core-domain enable. (c) The planted-defect controls were not
   completed for the second run.
5. Required: fix (a) by replaying one witness line by line against the VCD; redefine the base
   step per (b); run the four planted-defect copies (`nocmp`, `nophase`, `noduty`, `noperiod`,
   prepared by `experiments/e09_pwm.py`).

### 3.7 Incidents on the shared machine

| Incident (coordinator's notice) | Effect on E09 |
|---|---|
| `scripts/setup.sh` run at about 07:23:11 local time, re-rendering `build/ipgen/pwm` and rebuilding `build/rtl_master` | No PWM stage of E09 ran across that window: the first PWM solver stage started at 07:57 local time. At 07:23 the PATTGEN stages `mx_m_reg` and `mx_e_reg` were in the solver; they read `spec_pattgen/`, `checker_models/pattgen/` and `pg_matrix.sv` only. The PATTGEN validation reads `build/pattgen_rtl_*` and `build/pattgen_replay_*` (`rtl_harness/pattgen/run_rtl.py:49`, `harness/replay_pattgen/replay.py:150`), not `build/ipgen` or `build/rtl_master`. Nothing was repeated. |
| Pattern-based kill of a CSRNG replay binary | No replay validation of E09 returned a failure: 0 `HARNESS_ERROR`, 0 NOT CONFIRMED in 489 PATTGEN witnesses. |

### 3.8 Result list

| # | Result | Label | Evidence |
|---|---|---|---|
| R1 | In the unrestricted space every non-empty cell of both tiers is ESCAPE for both versions. | verified | `mx_m_full`, `mx_e_full`; `results/e09/summary.md` |
| R2 | With inactive levels 0, the cells `PD_DATA`, `PD_LEN_lt`, `PD_REPS_lt` are SOUND within the bounds for both versions; with `POLARITY` = 0 in addition, `PQ_DATA` is SOUND. Statements S1 to S4. | verified for the port; vacuity witnesses REJECTED by the real classes | `mx_*_reg`, `mx_*_reg_p0`, `ct_*`; `results/e09/tables.md`, Section 5 |
| R3 | Soundness of the "too short" cells rests on `check_phase`, not on the comparison. | verified | `ct_*_noeot` opens `PD_LEN_lt`, `PD_REPS_lt` at step 13; `ct_*_nocmp` does not |
| R4 | Every E06 mechanism and trigger variant lies in an ESCAPE cell; no E06 witness lies in a SOUND cell. | verified | `results/e09/tables_known.md` |
| R5 | Tier A soundness coverage is 0 of 13 (0 of 12 in reg_p0) for both versions. | verified | `results/e09/summary.json` |
| R6 | 312 escape witnesses and 165 vacuity witnesses agree across the SystemVerilog machine, both Python models and the real classes; none is race-dependent; none lacks a compare. | verified | `results/e09/witnesses/` |

## 4. Corrections to earlier claims

| # | Earlier claim (where it was made) | Correction | Evidence |
|---|---|---|---|
| 1 | `docs/RESULTS_E06.md`, Section 3.3.2, item 8: the content of the escape direction is that "no accepted and compared trace has its first violation attributed to REQ-03..REQ-06 on a line on which the monitor samples". | Not contradicted; restated without the checker's state: the data requirements are SOUND for the default reading of a changed data word (inactive levels 0) and ESCAPE for the permissive readings. The cell of E06 was defined by the monitor state; the cells here are not. | Section 3.3 |
| 2 | Assignment of this experiment: "the matrix ... should show the data-comparison requirements as sound". | True at level PD with inactive levels 0 and at level PQ with `POLARITY` = 0; false at level P, in tier A and with free inactive levels. | Sections 3.3, 3.3.4 |
| 3 | This session, first PWM run: one cell (`A08`) was reported ESCAPE by the first revision of the PWM validator. | Withdrawn with the whole first run (Section 3.6). | `build/formal_matrix/pwm_rev1/` |

## 5. Open items

1. Not yet established: that the SOUND cells hold beyond `PREDIV`, `LEN`, `REPS` <= 1. Required:
   stages with `LEN` <= 3 (depth 52 by the derivation of Section 3.2), or an inductive argument
   over the bit counter of the port. E06 found that the set of reached cells is not stable under
   widening of `LEN`; here the corresponding traces (K2b) lie in the `EARLY` cells, which are
   already ESCAPE, but the stability of `PD_DATA` itself under widening is not shown.
2. Not yet established: the SOUND cells for traces in which `intr_done` rises after line 22.
   Required: a larger `DMAX`, or an argument that the port's state is stationary while the
   monitor waits for `cfg.channel_done`.
3. Not yet established: the SOUND cells on the real classes beyond the replayed vacuity witnesses.
   Required: a replay campaign of sampled traces of each SOUND cell (generated from the Python
   oracle's default reading of changed configurations), all of which must be rejected.
4. Not yet established: any cell for a second pattern on the channel, channel 1, or the
   configuration written inside the trace. Required: a port that models them
   (`checker_models/pattgen/FIDELITY.md`, Q13).
5. Not yet established: tier P cells for REQ-09 and REQ-11. Required: a twin for "start not at
   bit 0" (a rotated data word with the same length is a `DATA` twin and is covered; a start at a
   non-zero repetition is not expressible) and a decision that REQ-09 has no parameter.
6. Not checked: the oracle corrections requested in `docs/AUDIT_E06.md`, Section 9.2 (items 1 and
   2). With them a wrong constant level before the enable becomes a violation and the cells
   `A08`, `P_IPCL`, `P_IPDA` gain traces; the SOUND cells are unaffected in reg (levels 0 are the
   programmed levels there). Required: the corrected oracle, then a rerun.
7. Not checked: the stages with `LAT_OPEN` = 0 for the real oracle. The SOUND cells are stated
   for the permissive setting, under which fewer traces violate; with the bounded reading the
   cells grow. Required: one stage per space with the define `LAT0`.
8. Not audited: this report, the design, `pg_matrix.sv` and the validator.
9. The control `ct_e_reg_p0_noeot` was repeated with a 900 s limit because its first run (300 s)
   ended before step 13 (`build/formal_matrix/ct_e_reg_p0_noeot_first_attempt.json`).
10. PWM: Section 3.6.

## 6. Next steps

1. Lead: independent audit of the design and of the PATTGEN matrix (rule C1 on every cover of
   `pg_matrix.sv`; re-execution of one SOUND cell with its controls; re-validation of a sample of
   witnesses). Completion: `docs/AUDIT_E09.md`.
2. E09 agent: widen `LEN` to 3 for the cells `DATA`, `LEN`, `REPS` (`MSEL_MIN=3`, `MSEL_MAX=5`) in
   reg and reg_p0. Completion: stage records with status DONE or a recorded timeout.
3. E09 agent: the replay campaign of open item 3. Completion: a table of rejected / total per
   SOUND cell and version.
4. E09 agent: repair the PWM prototype along Section 3.6, item 4. Completion: zero NOT CONFIRMED
   witnesses in `pw_m_plain`.
5. Lead: decide whether the matrix replaces the cell tables of E05 and E06 in the paper.

## 7. Limits

1. Bounds: every statement holds for the space of Section 3.2 only.
2. Object: the port, not the real classes; one pattern, channel 0; reduced replay environment;
   nothing in the dvsim bench. The end-of-test watchdog of the monitor
   (`pattgen_monitor.sv:113-119`) is not modelled; it can only remove escapes.
3. Simultaneous violations: a SOUND tier P cell says nothing about a design that misreads the
   parameter and deviates elsewhere; such traces are in tier A, which is ESCAPE throughout.
4. The oracle's blind spots move traces out of every cell: a pin at a wrong constant level before
   the enable is not judged; with only the untracked latency reading left the pins are not judged.
5. Attribution: tier A cells are attributions by union. `A01` and `A02` are one cell; so are
   `A03`, `A05`, `A06`.
6. A witness of a tier A cell is unconstrained after its first violation; it is evidence for the
   cell, not an illustration of a design fault. A witness of a `PD` cell is the default-reading
   trace of a changed configuration and is the behaviour of a design with that one fault, up to
   the time of `intr_done` and the pins after the end of the test.
7. Race-dependent traces, `cfg_oob`, `scn_oob` are excluded by assumption.
8. The sub-spaces reg and reg_p0 were chosen after exploratory runs had shown the unrestricted
   space to be ESCAPE throughout. They are restrictions on documented configuration fields and
   are shown next to the unrestricted result; they are not a search for a favourable partition
   over checker behaviour. An auditor should weigh this.

## 8. Claims a paper may make

Each claim is for the pinned PATTGEN versions, one pattern on channel 0, and carries the bounds
of Section 3.2.

| # | Claim |
|---|---|
| 1 | A query design exists in which the escape direction is partitioned by the specification (requirement attribution; single-parameter twins of the configuration) and no cell reads the checker; each cell is decided by an escape cover and a vacuity cover with the same antecedent. |
| 2 | For the PATTGEN checker port of both versions, within `PREDIV`, `LEN`, `REPS` <= 1 and the stated schedule, with inactive levels 0: every trace that is the documentation's default reading of a configuration with another data word, a smaller `LEN` or a smaller `REPS`, and that violates the documentation for the programmed configuration, is rejected. With `POLARITY` = 0 the data statement extends to every admitted reading of the changed data word that is quiet before the enable. Each statement has a vacuity witness rejected by the real classes, a planted defect that makes the cell reachable at the same depth, and a mechanical check that every trace of the space ends within the depth. |
| 3 | The detection of a pattern that is too short rests on the end-of-test check of the expectation queue, not on the item comparison. |
| 4 | For every requirement the oracle enforces (13), some trace whose first violation is attributed to it is accepted by the real classes; and for 8 of 9 documented parameters with a non-empty cell, a design that follows the default timing and misreads that one parameter is accepted by the real classes in some configuration with inactive levels 0 (`PREDIV`, `POLARITY`, larger `LEN`, larger `REPS`, either inactive level, an early start, an early done event). |
| 5 | All five escape mechanisms and ten trigger variants recorded in E06 lie in ESCAPE cells of the matrix, and none of the 98 E06 witnesses lies in a SOUND cell. |

A paper may not claim from E09: that the checker is sound for the data requirements without the
qualifiers "default reading" (or "quiet, `POLARITY` = 0"), "inactive levels 0" and the bounds;
that the SOUND cells hold for the real classes or the dvsim bench; that a soundness coverage
figure is a property of the checker rather than of the triple (port, oracle, space); that the
matrix is complete over deviations (K1a and K4a have no tier P cell); any PWM result; that the
method is the first of its kind (`AGENTS.md`, Section 3.1, rule 7).
