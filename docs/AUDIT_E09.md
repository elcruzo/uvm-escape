# Audit of E09: the requirement-by-requirement soundness matrix

Date: 2026-11-24. Auditor: independent agent; it did not write the design, the product machines,
the drivers or the report under audit. Artifacts audited: `docs/DESIGN_SOUNDNESS_MATRIX.md`,
`docs/RESULTS_E09.md`, `results/e09/`, `experiments/e09_*.py`, `harness/formal_matrix/`, at commit
`c27c5f2`. Status of this file: not reviewed. Evidence labels follow `AGENTS.md`, Section 3.1.
Every statement of Sections 2 to 10 is *verified* by the command or `file:line` given with it,
unless it is labelled otherwise.

## 1. Scope and method

### 1.1 Scope

| # | Claim examined | Section |
|---|---|---|
| 1 | The partition, the antecedents and the assumptions do not depend on the checker. | 2 |
| 2 | The sub-spaces `reg` and `reg_p0` are checker-independent restrictions. | 3 |
| 3 | Four cells are SOUND for both versions, each with a vacuity replay, a planted-defect control and an unreached `c_long`. | 4, 5 |
| 4 | Detection of a pattern that is too short rests on the end-of-test check. | 6 |
| 5 | 489 witnesses are confirmed; the 98 E06 witnesses lie in ESCAPE cells and in no SOUND cell. | 7 |
| 6 | A tier P cell is a requirement-level cell. | 8 |
| 7 | "Of 10 requirements in scope, 2 sound and 2 partly sound." | 9 |
| 8 | PWM: 7 of 21 witnesses disagree, cause not established. | 10 |

Not examined: the ESCAPE verdicts of the cells outside the sample of Section 7; the tier A
attribution logic of the oracle; the PWM oracle and port; the dvsim bench.

### 1.2 Method

1. All files of the claim were read in full. No existing file was edited. Scratch files are under
   `build/audit_e09/` (generated, not committed).
2. Formal runs: `build/audit_e09/aud_run.py` (SymbiYosys in the image `tapeout-toolchain:20261123`,
   Yices, cover mode) on the committed `harness/formal_matrix/pg_matrix.sv` (SHA-256
   `3dd59c5ec7a5...`, equal to `results/e09/provenance.json`), the committed oracle and the
   committed ports (`git status` reports no change under `spec_pattgen/`, `checker_models/pattgen/`,
   `harness/formal_matrix/`). The runs restrict `msel` to 3..5 (`DATA`, `LEN`, `REPS`) with the
   author's own parameter `P_MSEL_MIN`/`P_MSEL_MAX`. Ablation runs that need an assumption the
   committed machine cannot switch use the copy `build/audit_e09/aud_pg_matrix.sv`, which adds
   four `ifdef` assumptions on the inactive-level fields and one `ifdef` that drops the `scn_oob`
   assumption (`diff` against the committed file: 13 added lines, none removed).
3. Replay on the real classes: `harness/replay_pattgen/batch.py`, one process at a time, 350
   replays in total (`build/audit_e09/attack.py`, `attack_pq.py`, `extra.py`, `extra2.py`,
   `wit.py`, `vac.py`, `nocmp_wide.py`).
4. Hand traces are not taken from the author's generator where an independent source exists: the
   default-reading traces of Section 5.1 are produced by the **unmodified RTL** run in the changed
   configuration (`rtl_harness/pattgen/run_rtl.py`) and replayed with the programmed
   configuration.
5. The PWM question was examined by a fork of the auditor; its two decisive observations were
   re-executed by the auditor (Section 10).

## 2. Checker-independence of the partition and of the antecedents

### 2.1 Cell predicates

1. Every cover of `pg_matrix.sv` is `esc && C` or `opp && C`, generated from one table
   (`gen_pg_matrix.py:32-44`). `C` is built from `m0`, `msel`, `req_e`, `nom_e`, `quiet_q`, `twc`,
   `twq`, `twd` and the configuration constants. None of these reads a signal of `u_chk`
   (`pg_matrix.sv.in:269-299`). Rule C1 holds for the cell predicates.
2. `opp = fin && sv_e` (`pg_matrix.sv.in:299`). `fin` is the registered end-of-test event of the
   sequence model; `sv_e` is the oracle verdict latched at that event. `opp` reads no checker
   signal. The events `done_seen`, `dis_tl`, `done_clr`, `eot` are functions of the free pin
   `intr_done` and of free lags (`pg_matrix.sv.in:155-166`); they are inputs of the checker, not
   state of the checker.
3. `opp` does not require a compare. `c_nocmp` shows that an escape without a compare does not
   exist in the space, and the planted defect `noeot` makes it reachable at step 10
   (`build/audit_e09/a_m_reg_noeot.json`). The antecedent does not encode the timing under which
   the scoreboard compares.
4. `chk_err` is read only in `esc`, and `n_compared` only in the control `c_nocmp`.

### 2.2 Assumptions and antecedents active in a SOUND cell

The table lists every condition under which a SOUND cell is stated, whether it reads the checker,
and the escape mechanism it removes from the cell. Mechanism names are those of
`docs/RESULTS_E06.md` (K1 to K5). "Measured" refers to the ablation runs of Section 4.3.

| # | Condition | Cells | Reads the checker | Mechanism excluded | Measured effect of dropping it |
|---|---|---|---|---|---|
| 1 | Level `PD`: twin silent layer clean on every line (`twd`) | `PD_DATA`, `PD_LEN_lt`, `PD_REPS_lt` | No (oracle defaults) | Every non-default timing of the changed configuration: pin edges after the disable that supply the missing bit before `cfg.channel_done` is cleared (K4a); `pcl` edges in the latency interval (K2); a settling transient before the enable (K2) | `PQ_LEN_lt`, `PQ_REPS_lt` ESCAPE at step 12; `PQ_DATA` ESCAPE at step 14 in `reg` (`a_m_reg.json`) |
| 2 | Level `PQ`: both pins at the inactive levels before the enable | `PQ_DATA` | No | Sampling edge before the enable (K2: the monitor counts bits from reset release) | `P_DATA` ESCAPE at step 12 (`a_m_regp0.json`) |
| 3 | Sub-space `reg`: both inactive-level fields 0 | all four | No as a predicate; chosen from the bench (Section 3) | `pcl` at 1 on line 0 is a sampling edge (false-alarm configuration F1 of E06 in the escape direction) | `PD_DATA`, `PD_LEN_lt`, `PD_REPS_lt` ESCAPE at step 13 (`results/e09/stages/mx_m_full.json`); finer grid: Section 3.3 |
| 4 | Sub-space `reg_p0`: `POLARITY` = 0 | `PQ_DATA` | No as a predicate; chosen from a witness (Section 3) | `pcl` edges admitted in the latency interval with `POLARITY` = 1 (K2) | `PQ_DATA` ESCAPE at step 14 (`a_m_reg.json`) |
| 5 | Direction sub-cell `lt` | `PD_LEN_lt`, `PD_REPS_lt` | No | Bits after the expected count are not sampled (K3a) | `PD_LEN_gt`, `PD_REPS_gt` ESCAPE (stored witnesses re-replayed, Section 8) |
| 6 | `NORACE`: `pda` does not change on a line with a `pcl` edge of the configured polarity | all four | No signal; the predicate is the monitor's sampling instant (`pg_matrix.sv.in:193-203`, source `harness/replay_pattgen/SAMPLING.md`) | Race-dependent readings (K1 at the sampling edge) | None for the port: all four cells stay unreached with `RACE` (`b_m_reg_race.json`, `a_m_regp0_race.json`). The port fixes the race one way (`PDA_PREV` = 0); the other order is not examined |
| 7 | `scn_oob` of the port assumed low (`pg_matrix.sv.in:225`) | all four | **Yes**: an output of `u_chk`. It is a function of the sequence-side events only (`pattgen_checker_master.sv:208-210`) | Coincident sequence events (a done read on the enable line, on the disable line, on the clear line; a poll on an event line). None of K1 to K5 | None: the `PD` cells stay unreached (Section 4.3, run `d_m_reg_noscn`) |
| 8 | `cfg_oob` of the port and of both oracles assumed low | all four | Yes (port output) | None: unreachable with one pattern and `PREDIV` <= 1 | Not measured; vacuous by `pattgen_checker_master.sv:163, 217` and `pattgen_spec_oracle.sv:111` |
| 9 | `intr_done` first high by line 22 | all four | No | None; termination of the test | `c_long` unreached; `DMAX` = 24 and 30 in runs `b_m_reg_wide`, `b_m_reg_len2`: cells unreached |
| 10 | Schedule: `en_at` 1..2, `done_lag` 2..3, `dis_gap` 3..4, `cd0_lag` 1..2, `eot_lag` 1..2; configuration and agent update before line 0 | all four | No | The window between the disable and the clearing of `cfg.channel_done` bounds K4a. Together with condition 7, `en_at` <= 2 and `done_lag` >= 2 exclude a done read before the enable (K5) | The SOUND cells hold with the wider schedule; `c_nocmp` becomes reachable through a done read before the enable, an order the sequence does not produce (Section 4.3, finding 3) |
| 11 | Twin judged with `LAT_OPEN` = 0 | all four | No | None known; without it the twin condition is empty of content | Not measured |
| 12 | Real oracle with `LAT_OPEN` = 1 | all four | No | None; it removes traces from the cells (Section 5.4) | None: the `PD` cells stay unreached (Section 4.3, run `d_m_reg_lat0`) |
| 13 | Scenario: one pattern, channel 0, no reset, no error injection | all four | No | State carried into a second pattern; the paths without execution evidence (`docs/AUDIT_EXTRACTION.md`, Section 5) | Not measurable with this port |

### 2.3 Findings

1. The cell predicates and `opp` are specification-side and sequence-side. The defect of E05 and
   E06 (classes defined by the checker's state) is absent.
2. Two assumptions are derived from the checker. Condition 7 reads a port output; an equivalent
   predicate on `done_seen`, `en_tl`, `dis_tl`, `done_clr`, `rd0_seen` exists and should replace
   it. Condition 6 is defined by the instant at which the monitor samples.
3. Every restriction that turns an ESCAPE cell into a SOUND cell (conditions 1 to 5) removes
   exactly the mechanism of the witness found one level above it. The report's own table
   (`docs/RESULTS_E09.md`, Section 3.3.4) is the record of this: `PD_DATA` full is opened by the
   line-0 level and closed by `reg`; `PQ_DATA` in `reg` is opened by latency-interval edges with
   `POLARITY` = 1 and closed by `reg_p0`; `P_DATA` in `reg_p0` is opened by a settling transient
   and closed by `PQ`; `PQ_LEN_lt` is opened by a pulse after the disable and closed by `PD`.
   The finding of `docs/AUDIT_E08.md`, Section 5, therefore applies in this form: what remains
   SOUND is the checker's behaviour on the nominal waveform of the changed configuration, which is
   what the planted-defect control already shows. The difference from E08 is that the
   restrictions are cell definitions displayed next to their ESCAPE parents and not hidden
   assumptions; nothing is removed from the reported matrix.

## 3. The sub-spaces

### 3.1 Origin

1. `reg` (both inactive-level fields 0) is the range of the bench's scoreboard-enabled tests:
   `pattgen_channel_cfg.sv:21-25` constrains both fields to 0, and the only sequence that lifts
   the constraint sets `cfg.en_scb = 1'b0` (`pattgen_inactive_level_vseq.sv:12-13`; both
   versions). A user of the bench operates inside `reg`.
2. The same lines carry the comment `TODO(#23219): Remove this when the scoreboard supports the
   inactive_level feature`. `reg` is therefore also the complement of a blind spot that the bench
   declares in its own source. The restriction is a predicate on documented fields; its choice
   was read from a checker-side file (`dv/env/`).
3. `reg_p0` (`POLARITY` = 0) is not a range of the bench: `polarity` is randomised without
   constraint (`pattgen_channel_cfg.sv:13`). It is half of the regression's range and is the
   complement of the mechanism of one witness (`mx_m_reg_trace79.txt`).
4. `docs/DESIGN_SOUNDNESS_MATRIX.md` states "The cells and their sub-cells are listed before the
   run ... A cell is never defined from a witness" (rule C2) and "configuration sub-spaces fixed
   in advance" (Section 7, item 2). `docs/RESULTS_E09.md`, Section 3.1, item 4, and Section 7,
   item 8, state that `PQ`, the direction sub-cells, `reg` and `reg_p0` were fixed after
   exploratory stages. The two documents contradict each other; the results document is the
   accurate one. Rule C2 was not followed.
5. The exploratory stages `m1`, `m2`, `x3` named in `docs/RESULTS_E09.md`, Section 2, item 5, are
   not present under `build/formal_matrix/` (`ls build/formal_matrix`). The order "sub-spaces
   fixed, then definitive runs" is not verifiable.

### 3.2 Size

| Quantity | Value | Evidence |
|---|---|---|
| Inactive-level space covered by `reg` | 1 of 4 value pairs | field widths |
| `(PREDIV, LEN, REPS)` triples inside the bounds | 8 | `P_MAX_*` = 1 |
| Triples in the regression range | 21 x 11 x 31 = 7161 (`pattgen_env_pkg.sv:42-47`); the bounds hold 0.11 % | file |
| Pin waveforms in `PD_DATA`, `reg`, per enable line | at most 112 pairs (programmed word, changed word) over 16 configurations; 109 are in the cell | `build/audit_e09/cellsize.py` |
| Pin waveforms in `PD_LEN_lt` | 32 pairs | same |
| Pin waveforms in `PD_REPS_lt` | 24 pairs | same |
| Free dimensions inside a `PD` cell | the line of `intr_done`, the five lags, the polls | `pg_matrix.sv.in:126-130, 186-190` |

At level `PD` the pins are determined by the changed configuration and the enable line. A SOUND
`PD` cell is a universal statement over the time of the done interrupt and over the schedule for
a finite list of waveforms that a directed test can enumerate.

### 3.3 Is "inactive levels 0" the exact boundary?

Runs on the audit copy with single-field assumptions (master, `msel` 3..5, depth 36):

| Sub-space | `PD_DATA` | `PD_LEN_lt` | `PD_REPS_lt` | Run |
|---|---|---|---|---|
| `IPCL` = 0, `IPDA` = 1 | unreached (vacuity 13) | unreached (13) | unreached (13) | `c_m_ipcl0_ipda1` |
| `IPCL` = 1, `IPDA` = 0, `POLARITY` = 1 | unreached (13); `e_PQ_DATA` and `e_P_DATA` also unreached (vacuity 12) | unreached (13) | unreached (13) | `c_m_ipcl1_pol1` |
| `IPCL` = 1, `IPDA` = 0, `POLARITY` = 0 | reached, step 13 | reached, step 13 | reached, step 13 | `c_m_ipcl1_pol0` |

All three runs ended DONE with `c_long` unreached (`build/audit_e09/c_m_*.json`). The vacuity
witnesses of the first two runs are rejected by the real classes (`vac.py c_m_ipcl1_pol1
c_m_ipcl0_ipda1`, 9 of 9).

1. "Inactive levels 0" is not the boundary of the SOUND region. The three `PD` cells are also
   unreached with `INACTIVE_LEVEL_PDA` = 1, and with `INACTIVE_LEVEL_PCL` = 1 when `POLARITY` = 1.
   They are reachable only with `INACTIVE_LEVEL_PCL` = 1 and `POLARITY` = 0, the configuration F1
   of E06. The blind spot that `reg` avoids is that one corner; `reg` is the bench's range, and
   it is smaller than the complement of the blind spot.
2. With `INACTIVE_LEVEL_PCL` = 1 and `POLARITY` = 1 the cell `P_DATA` itself is unreached with
   its vacuity cover reached at step 12: every admitted reading of a changed data word,
   including a settling transient before the enable. This is a larger class than any cell the
   report states as SOUND, and it lies outside both of the report's sub-spaces. Label:
   *hypothesis* (candidate SOUND for the master port; no planted-defect control, no earlgrey run,
   no direct attack). Test: the controls of the design, Section 8, in that sub-space.
3. Items 1 and 2 show what the selection of two sub-spaces after the exploratory runs costs: the
   reported SOUND set is neither the largest sound region nor the strongest cell. The full grid
   of the three one-bit fields decides this without a choice (Section 11.3, item 4).

## 4. Reproduction of the SOUND cells and controls

### 4.1 Main runs

Command form: `.venv/bin/python build/audit_e09/aud_run.py <name> 36 harness/formal_matrix/pg_matrix.sv
checker_models/pattgen <defines> P_MAX_PREDIV=1 P_MAX_LEN=1 P_MAX_REPS=1 P_MAX_EN_AT=2 P_DMAX=22
P_TEND=35 P_MSEL_MIN=3 P_MSEL_MAX=5` (`build/audit_e09/queueA.sh` to `queueD.sh`; 16 runs, results in `build/audit_e09/*.json`, summary by `sumruns.py`). Every run ended
DONE; no log contains "has no driver" or "implicitly declared". Step numbers are SBY steps.

| Run | Version, space | `e_PD_DATA` / `v_PD_DATA` | `e_PD_LEN_lt` / `v` | `e_PD_REPS_lt` / `v` | `e_PQ_DATA` / `v_PQ_DATA` | `c_long` | `c_clean_max` | Wall (s) |
|---|---|---|---|---|---|---|---|---|
| `a_m_reg` | master, `reg` | unreached / 13 | unreached / 13 | unreached / 13 | 14 / 12 | unreached | 28 | 248 |
| `a_e_reg` | earlgrey, `reg` | unreached / 13 | unreached / 13 | unreached / 13 | 14 / 12 | unreached | 28 | 260 |
| `a_m_regp0` (`msel` 3) | master, `reg_p0` | unreached / 13 | - | - | unreached / 12 | unreached | 28 | 157 |
| `b_e_regp0` (`msel` 3) | earlgrey, `reg_p0` | unreached / 13 | - | - | unreached / 12 | unreached | 28 | 252 |

The four SOUND cells are reproduced for both versions.

### 4.2 Controls

| Control | Result | Evidence |
|---|---|---|
| Vacuity witnesses of the audit's own runs on the real classes | 12 of 12 REJECT: `v_PD_DATA` (4) and `v_PQ_DATA` (4) at `pattgen_scoreboard.sv:260` (master) or `:207` (earlgrey) with one compare; `v_PD_LEN_lt` (2) and `v_PD_REPS_lt` (2) at `:76` or `:249` with no compare | `build/audit_e09/vac.py a_m_reg a_e_reg a_m_regp0 b_e_regp0` |
| Planted defect `noeot`, master, `reg`, full depth, DONE | `e_PD_LEN_lt` and `e_PD_REPS_lt` reached at step 13; `e_PD_DATA` unreached; `c_nocmp` reached at step 10 | `a_m_reg_noeot.json` |
| The two `noeot` witnesses on the real classes | REJECT at `pattgen_scoreboard.sv:76`: the defective port accepts what the classes reject | `vac.py a_m_reg_noeot` |
| Planted defect `nocmp`, master, `reg`, full depth | DONE, 232 s: `e_PD_DATA` reached at step 13 (`e_PQ_DATA` at step 12); `e_PD_LEN_lt` and `e_PD_REPS_lt` unreached. The author's sentence "with the bit comparison removed the cells stay closed" is confirmed by a completed run for master, `reg` | `a_m_reg_nocmp.json` |
| `c_long` | unreached in every run. The cover is `t == 35 && !eot_done` at depth 36 (steps 0..35), so it is evaluated; `eot` on step 34 at the latest gives `fin` on step 35 | `pg_matrix.sv.in:312`; `.sby` files |
| Step-to-line reading | In every witness examined the SBY step of a cover is the end-of-test line + 3: `eot` on step line + 1, `fin` one step later, the clocked cover reported one step after that. Two samples follow the end-of-test line and the validator cuts by the event `eot`, not by position | `vac.py` output ("samples after eot: 2" in 19 of 19 traces); `validate_mx.py:62-69` |

Findings on the author's controls:

1. Eight of the nine control stages of the author ended with status TIMEOUT at the 300 s limit
   (`results/e09/stages/ct_*.json`; `results/e09/tables.md`, Section 2, last column). A reached
   cover in such a run is valid. An unreached cover is not (design, Section 8.4, "Unreached only
   after completion"). The sentence "with the bit comparison removed the cells stay closed"
   (`docs/RESULTS_E09.md`, Section 3.3.3 and R3) rested on `ct_*_nocmp` runs that did not
   complete. The report does not state this.
2. The registered-output effect of `docs/AUDIT_E07.md` is handled: `sv_e` is latched on the
   end-of-test step and covers the lines strictly before the end-of-test line; a violation on the
   end-of-test line is outside every cell by the definition of `opp` (design, Section 5.1, O2),
   which makes cells smaller and cannot make one wrongly SOUND. The twin is read one step later
   and covers the end-of-test line. `chk_err` is combinational in the port
   (`pattgen_checker_master.sv:359`) and includes `check_phase` on the end-of-test step.

### 4.3 Ablations

| Run | Change | Result |
|---|---|---|
| `b_m_reg_race` | `RACE` (no `NORACE`), master, `reg` | DONE; `e_PD_DATA`, `e_PD_LEN_lt`, `e_PD_REPS_lt` unreached |
| `a_m_regp0_race` | `RACE`, master, `reg_p0`, `msel` 3 | DONE; `e_PQ_DATA` and `e_PD_DATA` unreached |
| `b_m_reg_wide` | `en_at` 1..4, `done_lag` 2..6, `dis_gap` 3..6, `cd0_lag` 1..4, `eot_lag` 1..3, `DMAX` 24, depth 46 | DONE, 765 s; `e_PD_DATA`, `e_PD_LEN_lt`, `e_PD_REPS_lt` unreached, vacuity covers reached at step 13, `c_long` unreached, `c_clean_max` at step 30. **`c_nocmp` reached at step 10** (finding 3 below) |
| `b_m_reg_len2` | `LEN` <= 2, `DMAX` 30, depth 44 | DONE, 582 s; `e_PD_DATA`, `e_PD_LEN_lt`, `e_PD_REPS_lt` unreached, vacuity covers at step 13, `c_long` unreached, `c_clean_max` at step 36. The three `PD` cells hold for `LEN` <= 2 (open item 1 of the report, first step) |
| `d_m_reg_noscn` | `scn_oob` not assumed (audit copy) | DONE; the three `PD` cells unreached. The cells do not rest on the assumption. The port is not validated for coincident events, so this run shows independence from the assumption, not a wider statement |
| `d_m_reg_lat0` | real oracle with `LAT_OPEN` = 0 (`LAT0`) | DONE; the three `PD` cells unreached. The cells, enlarged by the traces of Section 5.4, items 1 and 2, stay SOUND (open item 7 of the report, for master, `reg`) |

Findings:

1. The SOUND `PD` cells do not depend on `NORACE` or on the narrow lag ranges within the widths
   tried. `PQ_DATA` does not depend on `NORACE` for the port.
2. The planted-defect controls are complete for master in `reg` (Section 4.2).
3. The statement "`c_nocmp` is unreached in every stage: within the bounds no escape exists
   without a compare" (`docs/RESULTS_E09.md`, Section 3.2, item 3) is a property of the schedule
   bounds. With `en_at` up to 4 the cover is reached: `intr_done` is high from line 0, the
   sequence reads it on line 2, the enable follows on line 3, the test ends on line 7; the
   scoreboard forms no expectation (`start` = 0 at the read), nothing is compared, and the port
   accepts a trace that violates REQ-13 (`build/audit_e09/b_m_reg_wide/engine_0/trace0.vcd`). In
   the committed bounds this trace is removed jointly by `en_at` <= 2, `done_lag` >= 2 and the
   `scn_oob` assumption (a done read on the enable line). Replay of the witness
   (`build/audit_e09/nocmp_wide.py`): the real classes ACCEPT with no compare, and the replay
   planner reports `sequence_order_ok` = false ("en (line 3) is not before rd1 (line 2)"): the
   order is not one the sequence produces, so the witness is not a checker verdict for the real
   bench. The wider machine lacks the order constraint "done read after the enable"; with it the
   cover is undecided. The committed bounds obtain the constraint as a by-product of `en_at` <= 2
   and `scn_oob`, which is not stated in the report. The witness lies in no SOUND cell.

## 5. Direct attacks on each SOUND cell

### 5.1 Default-reading traces from the unmodified RTL

Construction: the unmodified RTL of the version is simulated in the changed configuration `c'`;
the lines before the enable (all zero in `reg`) are trimmed so that the enable is on line 1 or 2;
the trace is replayed on the real classes with the programmed configuration `c`. For each trace
the Python oracle is evaluated for `c` (default parameters) and for `c'` (`LAT_OPEN` = 0, silent
layer). Command: `.venv/bin/python build/audit_e09/attack.py`; record
`build/audit_e09/attack_pd.json`. No trace is race-dependent; `sequence_order_ok` is true for all;
the twin is specification-clean and silent-clean for all. The oracle reports a violation for the programmed configuration in 94 of the 100; the other 6 are the subject of Section 5.4, item 1.

| Cell | Version | Traces | Content | Real classes | Rejecting statement |
|---|---|---|---|---|---|
| `PD_DATA` | master | 20 in bounds | `PREDIV` 0, 1; both polarities; `(LEN, REPS)` in (0,0), (1,0), (1,1), (0,1); one wrong bit, bit 0 or bit 1; enable on line 1 and 2 | 20 REJECT, one compare each | `pattgen_scoreboard.sv:260` |
| `PD_DATA` | earlgrey | 6 in bounds | subset of the above | 6 REJECT | `:207` |
| `PD_LEN_lt` | master | 12 in bounds | `LEN` 1 sent as 0; `PREDIV` 0, 1; both polarities; `REPS` 0, 1; three data words | 12 REJECT, no compare | `:76` |
| `PD_LEN_lt` | earlgrey | 4 in bounds | subset | 4 REJECT | `:249` |
| `PD_REPS_lt` | master | 12 in bounds | `REPS` 1 sent as 0; `PREDIV` 0, 1; both polarities; `LEN` 0, 1 | 12 REJECT, no compare | `:76` |
| `PD_REPS_lt` | earlgrey | 4 in bounds | subset | 4 REJECT | `:249` |
| `PD_DATA` | master, earlgrey | 10 + 10 outside | `LEN` = 2; `REPS` = 2; `PREDIV` = 2; `LEN` = 63 with only bit 63 wrong, `PREDIV` = 3, `REPS` = 2; enable on line 16 with the done interrupt after line 22; both polarities | 20 REJECT | `:260`, `:207` |
| `PD_LEN_lt` | master, earlgrey | 6 + 6 outside | `LEN` 2 as 1; 63 as 62; 5 as 0 with `REPS` = 3; both polarities | 12 REJECT | `:76`, `:249` |
| `PD_REPS_lt` | master, earlgrey | 6 + 6 outside | `REPS` 2 as 1; 9 as 8 with `PREDIV` = 2; 40 as 0; both polarities | 12 REJECT | `:76`, `:249` |

Total: 100 traces, 100 REJECT, 0 ACCEPT. No trace of a SOUND `PD` cell was accepted. None of the
40 traces outside the bounds was accepted: the bounds `PREDIV`, `LEN`, `REPS` <= 1 and line 22 are
limits of the proof, not points at which the statement was observed to fail.

### 5.2 Short pattern with a late done interrupt

A design that sends the short pattern and raises `intr_done` at or after the programmed completion
time (so that REQ-13 is not involved). `build/audit_e09/extra.py`, record `attack_latedone.json`:
12 traces (master 6, earlgrey 6; `LEN_lt` and `REPS_lt`; done at the programmed completion and 3
lines later). The oracle reports a pin violation for all 12; the real classes REJECT all 12 at
`:76` or `:249`.

### 5.3 `PQ_DATA`: admissible non-default readings

Construction: `spec_pattgen/pattgen_spec_model.py: reading()` for the changed data word with
latency 0, 1, 3; `pda` lag 0, 1; one late cycle after the last slot; done 0 or 2 lines after
completion; nothing, one `pcl` pulse, or a `pcl` pulse with `pda` high after the disable. A trace
is kept when the Python twin (`LAT_OPEN` = 0) is clean and the oracle reports a violation for the
programmed word. `POLARITY` = 0, inactive levels 0, quiet before the enable. Command:
`build/audit_e09/attack_pq.py`; record `attack_pq.json`.

| Version | Traces | Of which non-default (twin silent layer not clean) | Race-dependent (outside the antecedent) | Outside the bounds (`PREDIV` = 2, `LEN` = 2) | Real classes |
|---|---|---|---|---|---|
| master | 48 | 40 | 6 | 6 | 48 REJECT, one compare each |
| earlgrey | 48 | 40 | 6 | 6 | 48 REJECT, one compare each |

No trace of `PQ_DATA` was accepted. The 12 race-dependent traces (`pda` lag at `PREDIV` = 0) are
rejected by the replay engine, which reads `pda` after the edge; the opposite simulator order is
not examined.

### 5.4 Traces the oracle keeps out of the cells

1. Under the real oracle's setting (`LAT_OPEN` = 1) the default-reading trace of a wrong data
   word is not a specification violation for 3 of the 112 pairs: `POLARITY` = 1, `PREDIV` = 1,
   `LEN` = 1, `REPS` = 1, changed word 0 (`pda` constant 0). With `LAT_OPEN` = 0 all 112 are
   violations (`cellsize.py`). The oracle reads the clock as admissible levels of an untracked
   latency interval. These traces are in no cell. The real classes REJECT them (`attack_pd.json`,
   three records per version with an empty `spec`: this configuration, and the same effect outside the bounds at `PREDIV` = 2 and at `LEN` = 63).
2. For 28 of the 56 pairs of `PD_LEN_lt` and `PD_REPS_lt` the only violation is REQ-13 (the done
   interrupt of the short pattern is early). With the done interrupt after the programmed
   completion, 3 pairs (`POLARITY` = 1, `PREDIV` = 1, `LEN` = 1, `REPS` = 1, `pda` constant 0) are
   no violation at all (`cellsize2.py`). The real classes REJECT these traces at `:76` / `:249`
   (`extra2.py`, 6 of 6).
3. Consequence: membership of a SOUND cell depends on the oracle's permissive latency reading in
   the corner `POLARITY` = 1 with a constant `pda`. This removes traces from the cells and cannot
   make a cell wrongly SOUND. It makes the plain-language reading "a wrong data word is rejected"
   slightly wider than the cell.
4. The outstanding oracle corrections of `docs/AUDIT_E06.md`, Section 9.2: items 1 and 2 concern
   REQ-08 before the enable and in the latency interval. In the SOUND cells the pins before the
   enable are fixed by `quiet_q` or by the twin's silent layer, at levels that are the reset
   values in `reg`; the cells do not rest on REQ-08 of the real oracle. Item 3 concerns the
   tolerance `DONE_EARLY` of REQ-13: the done interrupt of a pattern that is short by one bit slot
   or one repetition precedes the last sampling edge of the programmed pattern by at least one
   slot, so the REQ-13 memberships of item 2 do not depend on the tolerance. No SOUND cell depends
   on a part of the oracle that the three corrections change. Label of this item: by reading of
   `spec_pattgen/requirements.md` and the measured membership; not re-run on a corrected oracle.

## 6. The end-of-test check

1. Original source. A pattern that is too short leaves the monitor inside the bit loop
   (`pattgen_monitor.sv:57-65`, `bit_cnt < cfg.length[channel]`); `item_port.write` (`:72`) is not
   reached; `compare_trans_` blocks at `item_fifo.get` (`pattgen_scoreboard.sv:254`) and line
   `:258` is not executed. The expectation is pushed at the `INTR_STATE` read (`:204-211`,
   `generate_exp_items`). The only statement that reports the pattern is
   `DV_EOT_PRINT_Q_CONTENTS(pattgen_item, exp_item_q[i])` in `check_phase`
   (`pattgen_scoreboard.sv:76`; earlgrey `:249`). The author's finding R3 is correct for the
   original source.
2. The macro executed by the replay is the real one (`dv_macros.svh:324-330`, compiled from the
   upstream tree, `harness/replay_pattgen/README.md:42`): severity error, message
   `exp_item_q[i] item uncompared`. This audit executed it in 56 short-pattern replays of
   Section 5.1, 12 of Section 5.2 and 6 of Section 5.4; every one is rejected at `:76` or `:249`
   with no compare.
3. Difference from the real flow: the replay calls `env.scoreboard.check_phase` directly after
   one further clock edge (`harness/replay_pattgen/common/replay_tb.sv:332-342`); the UVM phase
   machinery, the monitor's `ok_to_end` watchdog (`pattgen_monitor.sv:113-119`) and the test
   timeout are absent. In the real bench `check_phase` is reached only if the sequence ends; the
   sequence ends because the short pattern raises the done interrupt. A design that sends a short
   pattern and raises no interrupt ends in a test timeout, which is a failure of the test and not
   a report of the checker. Label: by reading; not reproduced in the dvsim bench.
4. `pattgen_scoreboard.sv:77` (the FIFO report) is not reached by any replay of this audit; no
   SOUND cell rests on it.
5. The report of `:76` is the only check for the "too short" cells: with it removed the port
   accepts and the classes reject (Section 4.2, row 3).

## 7. Witness integrity and the E06 mapping

### 7.1 Re-replay of a random sample

`build/audit_e09/wit.py`, seed 909: 64 of the 312 CONFIRMED ESCAPE witnesses and 32 of the 165
DETECTED witnesses, over all six stages. For each: replay on the real classes with the recorded
event lines, the Python oracle, the Python twin, the race test, and the baseline RTL in the
witness's configuration. Record: `build/audit_e09/wit_sample.json`.

| Check | Escape witnesses (64) | Vacuity witnesses (32) |
|---|---|---|
| Real classes, verdict as recorded | 64 ACCEPT | 32 REJECT |
| Compare count | 1 in all 64 | 1 in 24, 0 in 8 |
| `sequence_order_ok`, no replay warning | 64 | 32 |
| Not race-dependent | 64 | not required |
| Oracle violation before the end-of-test line, default parameters | 64 | 32 |
| Twin clean (tier P covers) | all | all |
| Baseline RTL clean, `LAT_OPEN` = 1 and 0 | 64 | not required |

Stage totals recomputed from `results/e09/witnesses/*_witnesses.json`: 312, 165 and 12. The
figure 489 is correct.

Qualifications:

1. Every witness has `cfg_schedule` = `pre`: the configuration writes and the agent update are
   placed before line 0 and the enable is on line 1 or 2. Line 0 is then not the release of reset
   in the real bench, where the configuration writes occupy at least 12 cycles. The sequence
   order check passes; the absolute timing is not one the sequence produces from reset.
2. The baseline rule (L4) is applied per configuration, with the RTL enabled on line 16. It is
   applicable to a free-pin machine only in that sense: it calibrates the oracle for the
   configuration, not for the witness's schedule. The RTL harness cannot enable before line 12.
   `docs/AUDIT_E06.md`, Section 9.2, item 1, records that the oracle condemns the unmodified RTL
   for a schedule below the bus minimum when an inactive-level field differs from its reset
   value. The ESCAPE cells of the unrestricted space whose witnesses have a non-zero inactive
   level are exposed to that defect. Not checked in this audit. The SOUND cells are not exposed
   (inactive levels 0).

### 7.2 The E06 witnesses

1. `results/e09/known.json` holds 98 rows; 58 are inside the bounds of the matrix space; no row
   has a SOUND cell, inside or outside the bounds.
2. Independent re-evaluation (`build/audit_e09/known_chk.py`, seed 909, 40 of the 98): membership
   in the `DATA`, `LEN_lt`, `REPS_lt` cells at levels `P`, `PQ`, `PD` recomputed with its own twin
   enumeration over every word on the transmitted bits and every smaller `LEN` and `REPS`. Result:
   40 of 40 have an oracle violation before the end-of-test line; 40 of 40 agree with the recorded
   membership; 0 of 40 lie in a SOUND cell; 40 of 40 are recorded in an ESCAPE cell.
3. The claim "all 98 in ESCAPE cells, none in a SOUND cell" is confirmed on the sample. It is
   weak evidence for the SOUND cells: an accepted trace that is the nominal waveform of a changed
   data word would have been a counterexample of E06 as well.

## 8. What tier P covers

1. A tier P cell is the set of traces that are legal for a single-parameter twin and illegal for
   the programmed configuration. It is the behaviour of a design that implements the documentation
   and misreads one parameter. It is not the set of violations of the requirement under which the
   matrix lists the parameter.
2. Coverage of the SOUND cells, by requirement:

| Requirement | Covered by the SOUND cell | Not covered | Uncovered violation replayed on the real classes |
|---|---|---|---|
| REQ-03, REQ-04 (bit slot, bit order) | `PD_DATA`: the nominal waveform of another word (2 transmitted bits at most), inactive levels 0. `PQ_DATA`: also every admitted latency, `pda` lag, completion window and post-disable behaviour, `POLARITY` = 0 | A wrong `pda` value between sampling edges (K1a; no twin). A wrong word with `POLARITY` = 1 and an edge in the latency interval. A wrong word with a pin transient before the enable. Any wrong word with a non-zero inactive level. A wrong word combined with any second deviation | `mx_m_reg_trace79.txt` (`PQ_DATA`, `reg`, `POLARITY` = 1): ACCEPT, one compare. `mx_m_reg_p0_trace35.txt` (`P_DATA`, `reg_p0`): ACCEPT. `mx_m_full_trace77.txt` (`PD_DATA`, `IPCL` = 1): ACCEPT |
| REQ-05 (pattern length) | `PD_LEN_lt`: `LEN` 0 for 1, nominal waveform | A longer pattern (`PD_LEN_gt`). A shorter pattern followed by one `pcl` pulse after the disable. A shorter pattern with `IPCL` = 1 | `mx_m_reg_trace83.txt` (`PD_LEN_gt`): ACCEPT. `mx_m_reg_p0_trace20.txt` (`PQ_LEN_lt`): ACCEPT. `mx_m_full_trace62.txt` (`PD_LEN_lt`, `IPCL` = 1): ACCEPT |
| REQ-06 (repetitions) | `PD_REPS_lt`: `REPS` 0 for 1, nominal waveform | The same three classes | `mx_m_reg_trace82.txt` (`PD_REPS_gt`): ACCEPT. `mx_m_reg_p0_trace21.txt` (`PQ_REPS_lt`): ACCEPT. `mx_m_full_trace63.txt`: ACCEPT |

   All nine replays: `build/audit_e09/extra.py`, one compare each, `sequence_order_ok` true.
3. The attribution of the oracle does not follow the listing. The vacuity witness of `PD_DATA`
   in run `a_m_reg` (`POLARITY` = 1, data 1 sent as 0) is attributed to REQ-13 alone; the
   `PQ_DATA` escape witness `mx_m_reg_trace79.txt` to REQ-07. A row "REQ-03, REQ-04: SOUND"
   therefore does not say that a trace whose violation the oracle attributes to REQ-03 or REQ-04
   is rejected: the tier A cells `A03` and `A04` are ESCAPE in every space.
4. A SOUND tier P cell is a statement about one fault model (single documented parameter
   misread, nominal timing). It is a meaningful statement of that kind. It says nothing about
   arbitrary violations of the requirement, and the report's Section 7, item 3, and the design's
   Section 9, item 1, say so.

## 9. The metric

1. Denominator. "10 requirements in scope" counts requirements through the parameter listed
   under them. REQ-03 and REQ-04 share `DATA`; REQ-07 and REQ-08 share `IPCL` and `IPDA`. The
   independent units are 9 non-empty parameters. The report states this in a note
   (`docs/RESULTS_E09.md`, Section 3.4, item 1) and still prints "2 (REQ-03, REQ-04)".
2. "Partly sound" is defined (design, Section 10: a sub-cell SOUND, base cell ESCAPE). The term
   reads as a degree of soundness of the requirement; by Section 8, item 3, it is not one.
3. The numerator exists only at level `PD` (and `PQ` for `DATA` with `POLARITY` = 0), only in
   sub-spaces chosen after the unrestricted result, and counts cells that hold about 100 nominal
   waveforms each (Section 3.2).
4. Verdict: the sentence "of 10 requirements in scope, 2 sound and 2 partly sound" should not be
   reported. Justified form:

   > In the unrestricted space no cell of either tier is SOUND. With both inactive-level fields 0
   > (the range of the bench's scoreboard-enabled tests), at the default-reading level `PD`, 1 of
   > the 9 non-empty single-parameter cells is SOUND (`DATA`) and 2 direction sub-cells are SOUND
   > (`LEN` shorter, `REPS` shorter); at level `P` none is; in tier A none of 13 is.

## 10. PWM disagreements

1. Cause, one for all seven: the validator cuts the witness one line too late.
   `pwm_matrix.sv.in:182-187` registers `opp` from `opp_now` (the horizon step `h`), and the
   covers are clocked, so the cover condition holds on step `h` + 1 and SBY reports it on step
   `h` + 2. The VCD holds two samples after the horizon line. `validate_pwm_mx.py:90-91` removes
   one (`list(tr.cycles)[:-1]`, `last = dict(s[-2])`); its comment assumes that the last sample is
   the evaluation step. The retained last line is step `h` + 1, whose `pwm` value no latched
   verdict of the machine covers and which the solver chooses freely.
2. Evidence, re-executed by the auditor: `.venv/bin/python build/audit_e09/pwm_probe.py trace9`
   (`e_A13`): `opp_now` at `t` = 25, `opp` = 1 and `chk_d` = 0 at `t` = 26 while the combinational
   `chk_err` is already 1 at `t` = 26. The Python port rejects the trace cut by one line (26
   lines) and accepts the trace cut by two (25 lines), which is what the machine latched.
3. Evidence from the fork (`pwm_probe.py trace2 trace5 trace6 trace7 trace11 trace18`; label:
   verified by the fork, not re-executed line by line by the auditor): in every "python twin not
   clean" record of `build/formal_matrix/pw_m_plain/witnesses.json` the first twin violation is on
   the last retained line; with two lines cut all seven disagreements disappear (`trace2`,
   `trace7`, `trace11`, `trace18`: twin clean, port rejects; `trace5`: twin clean, port accepts;
   `trace9`: port accepts; `trace6`, the `c_clean` witness: oracle clean).
4. Ruled out: an encoding error of the machine, a stale port, the v2 inputs `en_tl` and
   `cntr_en_tl`, the twin constants. The horizon-base defect (`c_cmp0`) is separate and stands.
5. The 14 witnesses recorded as agreeing were validated with the same cut and are to be validated
   again; no real-class replay with the correct cut exists. Every PWM cell remains NOT DECIDED.
6. Effect on the PATTGEN machine: none found. `validate_mx.py:62-69` cuts at the event `eot`, not
   by position; the machine latches `sv_e` and `chk_e` on that event and reads the twin one step
   later; the Python models are evaluated on the same lines. Section 4.2 (19 of 19 traces with
   exactly two discarded samples) and Section 7.1 (96 of 96 agreements on re-replay) are
   consistent with this. The defect class "validator and machine disagree on the last line"
   exists in the author's method; the PATTGEN instantiation does not have it.

## 11. Verdict

### 11.1 Per SOUND cell

| Cell | Space | Versions | Verdict | Qualification |
|---|---|---|---|---|
| `PD_DATA` | `reg` (and `reg_p0`) | master, earlgrey | CONFIRMED WITH QUALIFICATION | Reproduced; 26 in-bounds (24 in the cell, 2 kept out by the oracle) and 20 out-of-bounds RTL-derived traces rejected by the real classes. Also unreached for master with `LEN` <= 2, with the wider schedule, without `NORACE`, without the `scn_oob` assumption and with `LAT_OPEN` = 0 (Section 4.3). A statement about at most 112 nominal waveforms per enable line; port, not classes; `reg` is the range the bench declares as supported by the scoreboard; the control (`nocmp`) shows the same fact |
| `PD_LEN_lt` | `reg` (and `reg_p0`) | master, earlgrey | CONFIRMED WITH QUALIFICATION | Reproduced; 16 + 12 traces and 12 late-done variants rejected at `:76` / `:249`. 32 nominal waveforms; rests on `check_phase` alone; half of the memberships rest on REQ-13 |
| `PD_REPS_lt` | `reg` (and `reg_p0`) | master, earlgrey | CONFIRMED WITH QUALIFICATION | As `PD_LEN_lt`; 24 nominal waveforms |
| `PQ_DATA` | `reg_p0` | master, earlgrey | CONFIRMED WITH QUALIFICATION | Reproduced; 96 admissible readings rejected by the real classes. The only cell that quantifies over pin behaviour. `POLARITY` = 0 was chosen as the complement of the witness that opens the cell in `reg`; it is not a range of the bench |

No SOUND cell is refuted. No hand trace of any SOUND cell was accepted by the real classes
(214 traces: 100 + 12 + 96 + 6; 52 outside the bounds, 12 race-dependent, 12 kept out of the cells by the oracle).

### 11.2 On the design

| Question | Verdict |
|---|---|
| Cell predicates and `opp` independent of the checker | CONFIRMED (Section 2.1) |
| Assumptions independent of the checker | QUALIFIED: `scn_oob` is a port output; `NORACE` is the monitor's sampling instant (Section 2.2) |
| Sub-spaces checker-independent | QUALIFIED: predicates on documented fields; `reg` read from the bench's constraint, which exists because the scoreboard does not support the feature; `reg_p0` and the level `PQ` chosen from witnesses; rule C2 of the design not followed (Section 3.1). The selection is not the sound region: the `PD` cells are also unreached with `INACTIVE_LEVEL_PDA` = 1 and with `INACTIVE_LEVEL_PCL` = 1, `POLARITY` = 1 (Section 3.3) |
| SOUND cells restate known blind spots | CONFIRMED in the form of Section 2.3, item 3: each refinement is the complement of the mechanism one level up; the remainder is the nominal waveform |
| Controls complete | QUALIFIED: 8 of 9 control stages TIMEOUT; completed by this audit for master, `reg` (Section 4.2) |
| Metric | REFUTED as stated (Section 9) |
| PWM | NOT DECIDED, as the report states; cause of the disagreements established (Section 10) |
| Negative results (R1, R5; every `P` level cell and every tier A cell ESCAPE) | CONFIRMED on the sample of Section 7; these are the stronger results of E09 and need no sub-space |

### 11.3 Assessment for the owner

1. What three earlier audits found missing was a statement of the form "every trace of class C is
   rejected" in which C is defined without the checker. E09 delivers statements of that form:
   the classes are defined by the oracle and a twin configuration, each has a non-vacuity witness
   rejected by the real classes, and an escape inside a class is reported, not assumed away.
2. The statements delivered are narrow. Three of the four classes are finite lists of nominal
   waveforms (Section 3.2), in a corner that holds 0.11 % of the regression's `(PREDIV, LEN, REPS)`
   range, for the first pattern on channel 0. Their content is: the scoreboard compares the bits
   it samples, and reports an expectation that was never matched. The planted-defect controls
   show the same two facts.
3. The choice of which classes to report as SOUND was guided by the checker's escapes. The
   classes are checker-independent as predicates; the family is not checker-independent as a
   selection.
4. Smallest change that removes item 3: fix the refinement lattice from the documentation before
   any run and report every node. Concretely: the three levels `P`, `PQ`, `PD`; the direction
   sub-cells; and the full grid of the three one-bit fields (`POLARITY`, `INACTIVE_LEVEL_PCL`,
   `INACTIVE_LEVEL_PDA`: 8 sub-spaces) instead of two selected ones. Section 3.3 of this audit is
   three nodes of that grid. Replace the `scn_oob` assumption by its sequence-side definition, and
   run every stage with and without `NORACE`. The matrix then has no element chosen after a
   witness, and the SOUND set is whatever the grid shows.
5. No statement of novelty is made or assessed here (`AGENTS.md`, Section 3.1, rule 7).

### 11.4 Sentences that are justified

1. "For the SystemVerilog ports of the PATTGEN monitor and scoreboard at both pinned versions, one
   pattern on channel 0, both inactive-level fields 0, `PREDIV`, `LEN`, `REPS` <= 1, the enable on
   line 1 or 2, the done interrupt by line 22 and the schedule of `docs/RESULTS_E09.md`, Section
   3.2: when the pins carry exactly the documentation's default waveform of a configuration that
   differs from the programmed one in the data word alone, or has `LEN` 0 instead of 1, or `REPS`
   0 instead of 1, and the oracle judges the trace a violation, the port reports an error by the
   end of the test, for every admitted time of the done interrupt and every schedule in the
   range. The three classes hold at most 112, 32 and 24 waveforms per enable line."
2. "With `POLARITY` = 0 in addition, the same holds for every reading of the changed data word
   that the oracle admits with bounded latency and with both pins at 0 before the enable."
3. "On the real, unmodified classes in the reduced replay environment, 214 traces of these
   classes constructed independently of the product machine, 52 of them outside the bounds, were
   all rejected; none was accepted."
4. "The detection of a pattern that is too short rests on the end-of-test report of the
   expectation queue (`pattgen_scoreboard.sv:76`) and on no other statement."
5. "Outside these classes the matrix is ESCAPE: in the unrestricted space every non-empty cell;
   with inactive levels 0, every tier A cell, every cell at level `P`, and at level `PD` the cells
   of `PREDIV`, `POLARITY`, a longer `LEN`, a larger `REPS`, either inactive level, an early
   start and an early done interrupt."
6. "The cell predicates read no checker signal. The inactive-level restriction is the range to
   which the bench confines its scoreboard-enabled tests; the restriction to `POLARITY` = 0 and
   the level `PQ` were introduced after exploratory runs."

Not justified: "the partition does not depend on the checker" without sentence 6; "2 sound and 2
partly sound of 10 requirements"; "sub-spaces fixed in advance"; "with the bit comparison removed
the cells stay closed" on the author's runs alone; any sentence that states a SOUND cell for the
real classes, for the dvsim bench, for a requirement as a whole, or without the words "default
waveform" (or "admitted reading, `POLARITY` = 0").

## 12. Required corrections

| # | Where | Correction |
|---|---|---|
| 1 | `docs/DESIGN_SOUNDNESS_MATRIX.md`, Section 4.1 (C2) and Section 7, item 2 | State that `PQ`, the direction sub-cells, `reg` and `reg_p0` were introduced after exploratory runs; remove "fixed in advance"; or adopt the pre-registered grid of Section 11.3, item 4, of this audit and rerun. |
| 2 | `docs/RESULTS_E09.md`, Section 2, item 5 | The stages `m1`, `m2`, `x3` are not under `build/formal_matrix/`. State where their records are, or state that they were not kept. |
| 3 | `docs/RESULTS_E09.md`, Sections 3.2, 3.3.3 and R3; `experiments/e09_matrix.py:58` | State that 8 of 9 control stages ended TIMEOUT. Replace the basis of "the cells stay closed with the bit comparison removed" by a completed run (this audit: `build/audit_e09/a_m_reg_nocmp.json`, master, `reg`), and rerun the other three `nocmp` controls with a limit that lets them complete. |
| 4 | `docs/RESULTS_E09.md`, Section 3.4; design, Section 10 | Replace the metric by the sentence of Section 9, item 4, of this audit; count by parameter; drop "partly sound" or define it next to every use as "a direction sub-cell". |
| 5 | `docs/RESULTS_E09.md`, Section 3.3.3 (S1 to S4) and Section 8, claim 2 | Add the size of each class (112, 32, 24 waveform pairs) and the words "nominal waveform"; add that `reg` is the bench's declared range (`pattgen_channel_cfg.sv:21-25`) and that `reg_p0` is not a range of the bench. |
| 6 | `harness/formal_matrix/pg_matrix.sv.in:225`; design, Section 8.4 | Replace the assumption on the port output `scn_oob` by the same predicate written on the sequence-side events; list `NORACE` as an assumption derived from the monitor's sampling instant; report each SOUND cell with and without it. |
| 7 | `docs/RESULTS_E09.md`, Section 7 | Add the limit of Section 5.4 of this audit: with `POLARITY` = 1, `PREDIV` = 1, `LEN` = 1, `REPS` = 1 and a constant `pda`, a wrong data word or a short pattern is not a violation under `LAT_OPEN` = 1, and 28 of 56 "shorter" memberships rest on REQ-13 alone. Run the stages with `LAT0` (open item 7 of the report). |
| 8 | `docs/RESULTS_E09.md`, Section 3.3.1, column headings | State that a row lists a parameter under a requirement and does not state a verdict on the requirement; cite the attribution examples of Section 8, item 3, of this audit. |
| 9 | `harness/formal_matrix/validate_pwm_mx.py:88-91` | Cut two samples, not one (or cut at the step on which `opp_now` holds); validate all 21 witnesses again, including the 14 recorded as agreeing; then fix the horizon base. |
| 10 | `build/formal_matrix/handover.sh` (generated, not versioned) | The script uses `pkill -f "e09_matrix.py run"` and deletes `results/e09/stages/ct_*.json`. Record both in `docs/RESULTS_E09.md`, Section 3.7: a pattern-based kill on the shared machine, and a deletion in a results directory outside an experiment script (`AGENTS.md`, Section 7). The deleted records were regenerated by the driver. |
| 11 | `docs/RESULTS_E09.md`, Sections 3.3 and 5 | Add the grid of the three one-bit fields. This audit's three nodes (Section 3.3, master only): the `PD` cells are unreached with `INACTIVE_LEVEL_PDA` = 1 and with `INACTIVE_LEVEL_PCL` = 1, `POLARITY` = 1, and `P_DATA` is unreached in the latter. Run them for both versions with the controls before stating them. Add the completed ablations of Section 4.3 (`LEN` <= 2, `LAT0`, wider schedule) with the order constraint "done read after the enable" made explicit in the machine. |
| 12 | `README.md`, Section 4; `MEMORY.md` | Record E09 as audited with the verdicts of Section 11.1 and the PWM cause of Section 10 (lead; this audit edits no existing file). |

Not established by this audit: the SOUND cells on the real classes beyond the 214 traces; anything
in the dvsim bench; the SOUND cells for a second pattern, channel 1, a reset or an error injection
inside the trace; the opposite simulator order on race-dependent traces; the ESCAPE verdicts
outside the 64 sampled witnesses; the exposure of the unrestricted-space ESCAPE cells to the
oracle defect of `docs/AUDIT_E06.md`, Section 9.2, item 1.
