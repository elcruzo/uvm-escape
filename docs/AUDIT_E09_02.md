# Audit of E09 revision 2: the pre-registered grid and the PWM matrix

Date: 2026-11-24. Auditor: independent agent; it did not write the artifact and did not write the
first audit (`docs/AUDIT_E09.md`). Artifact audited, at commit `da6a9a1`: `docs/RESULTS_E09.md`,
`docs/DESIGN_SOUNDNESS_MATRIX.md`, `harness/formal_matrix/`, `experiments/e09_*.py`, `results/e09/`.
Status of this file: not reviewed. Evidence labels follow `AGENTS.md`, Section 3.1. Every statement
of Sections 2 to 9 is *verified* by the command or `file:line` given with it, unless it is labelled
otherwise. Times are local (UTC-5) unless marked Z.

## 1. Scope and method

### 1.1 Scope

| # | Claim of revision 2 examined | Section |
|---|---|---|
| 1 | The grid was registered before any run (hash `eedbd09c...5702a`). | 3 |
| 2 | Every required correction of the first audit that falls to the experiment is applied. | 4 |
| 3 | All ten grid stages ended DONE; master 26 SOUND / 344 ESCAPE / 62 EMPTY, earlgrey 29 / 321 / 82; no node cell undecided. | 5, 6 |
| 4 | Every SOUND node cell has a vacuity witness rejected by the real classes. | 5 |
| 5 | The planted-defect controls completed and open exactly the stated cells. | 7 |
| 6 | The SOUND cells hold without `NORACE` and without the coincidence assumption. | 7 |
| 7 | PWM: the validator change is a correction; 21 witnesses agree; `PHASE`, `DUTY`, smaller `DC_RESN` SOUND within 7 pulse cycles; `INVERT`, larger `DC_RESN` ESCAPE. | 8 |
| 8 | The record of the experiment's own kills and deletions. | 9 |

### 1.2 Method

1. `docs/AUDIT_E09.md`, `docs/RESULTS_E09.md`, `results/e09/PREREG_GRID.md`, `pg_grid.sv.in`,
   `gen_pg_grid.py`, `run_mx.py`, `validate_mx.py`, `experiments/e09_grid.py` and
   `make_controls.py` were read in full. No existing file was edited. No file under `results/` was
   written. Scratch: `build/audit_e09r2_k7q/` (generated, removed at the end of the session; the
   scripts named below existed there during the audit).
2. Formal re-runs: `arun.py` (SymbiYosys in `tapeout-toolchain:20261123`, Yices, cover mode,
   depth 36) on the committed `harness/formal_matrix/pg_grid.sv` (SHA-256 `1e1067ee8497...`), the
   committed oracle and ports (`git status --short spec_pattgen checker_models harness/formal_matrix`:
   empty), one container at a time, job names `r_m`, `r_e`, `r_e2` (Section 5.1).
3. Replay on the real classes: `harness/replay_pattgen/batch.py` through the existing builds
   `build/pattgen_replay_{master,eg}` (binaries of 2026-11-23; no rebuild), one process at a time,
   3,518 replays:

   | Script | Content | Replays |
   |---|---|---|
   | `att.py` | Per version and node: 8 legal traces and 34 default-waveform traces of a changed `DATA`, `LEN` (both directions) and `REPS` (both directions) | 672 |
   | `att2.py` | The `PD` cells of `DATA`, shorter `LEN`, shorter `REPS` in six nodes with three other in-range clear and disable lags | 360 |
   | `ex.py` | Exhaustive in-bounds enumeration (all `PREDIV`, data words, enable lines 1 and 2) of seven (node, twin) classes, each twin trace paired with the legal trace of the same programmed configuration | 768 |
   | `pq.py` | Admitted non-default readings of a changed `DATA` word or doubled `REPS` in every node: latency 0 to 3, `pda` lag, late end, late done, `pcl` level in the latency interval, post-disable pulses, pin transients before the enable | 1,550 |
   | `esc.py` | 32 ESCAPE witnesses (2 per node and version, seed 9092) with the trimmed baseline of each, and the 52 vacuity witnesses of the SOUND cells | 168 |

4. Construction of a hand trace (independent of the product machine): the **unmodified RTL** of the
   version is simulated in the changed configuration `c'` (`rtl_harness/pattgen/run_rtl.py`, private
   `out`), the lines before the enable are trimmed so that the enable is on line 1 or 2 and the
   pins stand at the inactive levels of `c'` from line 0, and the trace is replayed with the
   programmed configuration `c`. A legal trace is the case `c'` = `c`. For the levels `P` and `PQ`
   the pins come from `spec_pattgen/pattgen_spec_model.py: reading()`.
5. A hand trace is counted **in a cell** when the Python oracle (default parameters) reports a
   violation for `c`, the Python twin (`LAT_OPEN` = 0, `SETTLE` = 0) is clean for `c'`, the twin's
   silent layer is clean (level `PD`), no line is race-dependent (`validate_mx.py:51-59`), and the
   done interrupt rises by line 22.
6. PWM: examined by a fork of the auditor (192 + 12 replays through `harness/replay/replay.py`, no
   solver run); the auditor re-executed the decisive observations (Section 8.6).
7. Tools: the versions of `docs/RESULTS_E09.md`, Section 3.2. Disk: 13 GiB free at the start,
   9.8 GiB at 12:33, 2.5 GiB at 14:51 (`df -h .`). A network outage and a crash of the Docker
   daemon interrupted the session between 12:42 and 14:40; the replay results had been stored
   before.

## 2. Verdict per claim

| # | Claim | Verdict | Basis |
|---|---|---|---|
| 1 | The grid was registered with hash `eedbd09c...` before any run of the grid machine. | CONFIRMED WITH QUALIFICATION | Hash reproduced; the file was created 5 s before the first stage file and never modified; the evidence is file-system time only, the file was first committed with the results, and the driver is not in the commit (Section 3) |
| 2 | Nothing run deviates from the registration. | CONFIRMED WITH QUALIFICATION | Bounds, depth, assumptions, stages and decision rule match; four deviations of implementation, none changes a verdict (Section 3.3) |
| 3 | All ten stages ended DONE. | CONFIRMED | Stage records and SBY logs; two reruns after the restart consistent with the interrupted logs (Sections 3.2, 7) |
| 4 | Counts 26 / 344 / 62 and 29 / 321 / 82; none undecided. | CONFIRMED as counts under the registered rule | Recomputed from the stage records (Section 6). 2 of the 26 and 5 of the 29 SOUND cells are not soundness statements (rows 7, 8) |
| 5 | Statements G1 to G5 (`PD` cells of `DATA`, shorter `LEN`, shorter `REPS` in six nodes; `PQ_DATA` in four; `P_DATA` in two). | CONFIRMED WITH QUALIFICATION | Master re-run by this audit: 26 of 26 escape covers unreached, run DONE; earlgrey NOT RE-RUN to completion (Section 5.1); 513 (master) and 500 (earlgrey) hand traces in these cells all rejected by the real classes; legal traces of the six nodes accepted 216 of 216 per version (Section 5) |
| 6 | Every SOUND cell's vacuity witness is rejected by the real classes. | CONFIRMED | 52 of 52 re-replayed (Section 5.4) |
| 7 | G6: `PQ_REPS_gt`, `PD_REPS_gt` SOUND in `N010`. | REFUTED as a soundness statement | The escape cover is unreached, and in 14 of 14 in-cell default waveforms per version the real classes also reject the **legal** trace of the same programmed configuration, with the same observed item (Section 5.5) |
| 8 | G7: `PD_LEN`, `PD_LEN_gt`, `PD_REPS` SOUND in `N101`, earlgrey; "the nominal waveform of a configuration with another `LEN` (either direction) ... is rejected". | REFUTED as worded | The earlgrey classes accept 24 of 32 nominal waveforms of the longer `LEN` and 24 of 24 of the doubled `REPS` in `N101`; the earlgrey oracle reports no violation for them, which removes them from the cells. The difference from master is the oracle, not the checker (Section 5.6) |
| 9 | Planted-defect controls completed on both versions and open exactly the stated cells. | CONFIRMED | Section 7 |
| 10 | The SOUND cells hold without `NORACE` and without the coincidence assumption. | CONFIRMED for the port, from the stored records | Section 7; not re-run |
| 11 | ESCAPE node cells are replay-confirmed. | CONFIRMED on a sample, at the standing of Section 6.2 | 32 of 32 witnesses re-replayed; 441 of 441 re-judged in Python; 65 (master) and 55 (earlgrey) ESCAPE cells also hold an accepted trace built by this audit |
| 12 | EMPTY cells; "0 undecided". | CONFIRMED WITH QUALIFICATION | EMPTY means "no opportunity within the bounds and under the assumptions"; 12 EMPTY cells of `N011` per version are non-empty without `NORACE` (Section 6.3) |
| 13 | "Every required correction ... that falls to this experiment is applied." | REFUTED in part | Items 7 and 11 are applied in part: the `LAT0`, `LEN` <= 2 and wider-schedule ablations were not run on the grid (Section 4) |
| 14 | PWM: the validator change is a correction. | CONFIRMED WITH QUALIFICATION | Grounded in the registered `opp`; the cut is still positional (Section 8.1) |
| 15 | PWM: 21 witnesses agree after the change. | CONFIRMED on 12 of 21 | Section 8.4 |
| 16 | PWM: `PHASE`, `DUTY`, smaller `DC_RESN` SOUND within 7 pulse cycles (port). | NOT DECIDED for the port (no formal re-run by this audit); not refuted on the real classes | 100 of 100 in-bounds hand traces that run 6 or more pulse cycles are rejected; the same traces cut at 3 pulse cycles are accepted with nothing compared; no registration; the horizon base was moved after results were seen (Section 8) |
| 17 | PWM: `INVERT` and larger `DC_RESN` ESCAPE on the real classes. | CONFIRMED WITH QUALIFICATION | Both reproduced on RTL-derived traces; the `INVERT` escape was observed only for a duty cycle of 0 % (a constant pin); with 25 % and 50 % the inverted waveform is rejected (Section 8.5) |
| 18 | The record of the experiment's kills and deletions. | CONFIRMED WITH QUALIFICATION | Recorded; one container kill by name pattern is not recorded; revision 2 overwrote 23 stored PWM files and two tables in place (Section 9) |

No SOUND cell is refuted in the sense "a trace of the cell is accepted by the real classes": of
3,350 replays outside the witness re-replays, no trace that lies in a SOUND cell was accepted.

## 3. Pre-registration

### 3.1 Hash

`shasum -a 256 results/e09/PREREG_GRID.md harness/formal_matrix/pg_grid.sv` returns
`eedbd09c8fc2fc06e9641a85ccd30316a91414c63dc6783120541962d865702a` and
`1e1067ee849778114c2a3c6711bb026753d983510a17ce2d9c238596e78b8cb5`. Both equal
`results/e09/PREREG_GRID.sha256`, the fields `prereg_sha256` and `pg_grid_sha256` of all ten files
`results/e09/grid_stages/g_*.json`, and `results/e09/grid.json`, `sig`.

### 3.2 Order of events

Source: `stat -f '%SB | %Sm'` (birth and modification time), `last reboot`, `git log`.

| Time | Event | Evidence |
|---|---|---|
| 09:48:27 | First audit committed (`12884e9`) | `git log -- docs/AUDIT_E09.md` |
| 09:50:08 | `pg_grid.sv.in`, `gen_pg_grid.py`, `pg_grid.sv` created; `run_mx.py` modified | birth times |
| 09:51:05 | `experiments/e09_grid.py` created; `validate_mx.py` modified | birth, modification |
| 09:55:00 | `results/e09/PREREG_GRID.md` created; birth time equals modification time | `stat` |
| 09:55:04 | `PREREG_GRID.sha256` written (content: `2026-11-24T14:55:04Z`) | `stat`, file |
| 09:55:05 | `build/formal_matrix/g_m_main.sby`, `g_e_main.sby`, `e09_grid.log` created | birth times |
| 10:28:46, 10:29:05 | Main stages end DONE (2021 s, 2039 s) | `g_*_main.json` |
| 10:29:42 to 10:57:15 | `g_m_nocmp`, `g_m_noeot`, `g_m_race` end DONE; `g_m_noscn` and `g_e_nocmp` started | `.sby` birth times, `e09_grid.log` |
| 10:58 | Last write to `g_m_noscn.out`, `g_e_nocmp.out` | modification times |
| 11:03 | Machine restart | `last reboot` |
| 11:18:08 | `e09_grid.py` modified (table `RERUN`, `:26`); `pg_grid.sv` regenerated with the same hash; control copies regenerated; jobs `g_m_noscn_r2`, `g_e_nocmp_r2` started | modification times |
| 11:22:16 to 11:39:18 | `g_e_nocmp`, `g_m_noscn`, `g_e_noeot`, `g_e_race`, `g_e_noscn` end DONE | `e09_grid_r2.log` |
| 11:39:30 | `grid.json`, `tables_grid.md` written | modification times |
| 12:16:08 | Commit `da6a9a1`: first appearance of the registration file in git | `git log` |

Findings:

1. The registration file precedes the first stage file by 5 s and was not modified afterwards. No
   work directory, log or `.sby` file of a run of `pg_grid.sv` older than 09:55:05 exists under
   `build/formal_matrix/` (`ls -la`). The claim "written before any run of the grid machine" is
   consistent with every time stamp.
2. The evidence is local file-system time only. The file was not committed, pushed or otherwise
   time-stamped by a third party before the runs; registration and results enter git in the same
   commit. Between 09:50:08 and 09:55:00 the machine existed without a registration; a deleted
   trial run in that interval cannot be excluded from the repository. A main stage takes 2,000 s,
   so no full stage fits into the interval. Label of the last two sentences: *hypothesis not
   excluded*; test: none available after the fact.
3. The registration was written with knowledge of revision 1 and of the first audit's three nodes
   (it says so in its Section 1). The levels `PQ`, `PD` and the direction sub-cells, which carry
   every SOUND verdict, come from the exploratory runs of revision 1
   (`docs/RESULTS_E09.md`, Section 3.6, item 3). The registration removes the selection of nodes
   and cells; it does not make the lattice a prediction.
4. The two stages interrupted by the restart were rerun from the start under new job names. The
   interrupted logs are consistent with the reruns: `g_m_noscn.out` holds 285 reached covers up to
   step 23 and `g_e_nocmp.out` 26 up to step 12; every one has the same step in the rerun record
   (comparison by this audit). Rule R6 is followed.

### 3.3 Deviations from the registration

| # | Registered | Executed | Effect |
|---|---|---|---|
| D1 | Bounds, depth 36, `DMAX` 22, schedule, solver, limit 10800 s, assumptions (a), (b), (c), stages of Section 4, `msel` by rule R3 | The same (`build/formal_matrix/g_*.sby`; stage records, `defines`, `params`) | None. No deviation |
| D2 | R2, ESCAPE: "Python twin clean" with the twin of the machine (`SETTLE` = 0) | `validate_mx.py:87` calls the Python twin with `LAT_OPEN=0` and the default `SETTLE` = 2; it does not check the silent layer for a `PD` cover or the quiet condition for a `PQ` cover | None found: this audit re-judged all 626 escape and vacuity witnesses with `SETTLE=0`, the silent layer, the quiet condition, the node and the bounds: 0 failures |
| D3 | R2: "baseline RTL clean" | Baseline simulated with the enable on line 16, not on the witness's line 1 or 2 (`validate_mx.py:110`) | None found on the sample: the baseline trimmed to the witness's enable line is oracle-clean in 32 of 32 (Section 6.2) |
| D4 | "`experiments/e09_grid.py` stores the hash with each stage" | The driver was edited after the main stages (11:18:08, `RERUN`) and is **not in commit `da6a9a1`** (`git ls-files experiments/e09_grid.py`: empty; `git status`: untracked). The decision rule R2 as executed (`e09_grid.py:128-172`) is not versioned | The committed tables cannot be regenerated from the commit |
| D5 | R6: a repetition is recorded with its cause | Recorded (`docs/RESULTS_E09.md`, Section 3.3, item 4); stage record keeps the registered name and adds `job_name` | None |
| D6 | R1: every node cell is in `tables_grid.md` | 54 rows per version, 108 in all (`grep -c`); 0 NOT DECIDED | None |

A weakness of rule R2, not a deviation: SOUND is defined by covers alone. The rule has no
condition "legal traces of the node are accepted" and none on the share of the twin's waveforms
that the oracle judges. The cells of rows 7 and 8 of Section 2 are SOUND by the rule for these
two reasons.

## 4. Status of the first audit's corrections

Numbering of `docs/AUDIT_E09.md`, Section 12.

| # | Correction | Status | Evidence |
|---|---|---|---|
| 1 | Design: remove "fixed in advance"; state the post-hoc origin; or register a grid | APPLIED | `docs/DESIGN_SOUNDNESS_MATRIX.md:77, 256`, Section 13; the grid |
| 2 | Exploratory stages `m1`, `m2`, `x3`: state where the records are | APPLIED | `docs/RESULTS_E09.md`, Section 2, item 2 ("not kept") |
| 3 | State that 8 of 9 control stages ended TIMEOUT; completed `nocmp` controls | APPLIED | Section 3.2, item 3, of the report; ten grid stages DONE (Section 7). `experiments/e09_matrix.py:58` keeps `CTL_TIMEOUT = 300`; the revision 1 controls are declared superseded |
| 4 | Replace the metric | APPLIED | Report Section 3.6, item 4; `results/e09/summary.json` deleted. `results/e09/summary.md` still prints `E/E/S` in rows headed by a requirement, with a disclaimer line |
| 5 | Class sizes, "nominal waveform", origin of `reg` and `reg_p0` | PARTLY | Sizes given for `N000` and `N100` only; "not counted" for the other nodes and for G4 to G7 (report Section 3.5) |
| 6 | `scn_oob` replaced by sequence-side events; `NORACE` listed as checker-derived; each SOUND cell with and without | APPLIED | `pg_grid.sv.in:210-216`; stages `g_*_race`, `g_*_noscn`. `pg_matrix.sv.in` itself is unchanged |
| 7 | Add the limit of audit Section 5.4; run the stages with `LAT0` | PARTLY | Limit recorded (open item 5, limit 5). **No `LAT0` stage was run**: `pg_grid.sv.in:224` has the switch, no stage uses it |
| 8 | A row lists a parameter, not a requirement | APPLIED | Report Section 3.1 |
| 9 | PWM validator: cut two samples; validate all 21 again; then fix the horizon base | APPLIED | Section 8 of this audit. The cut is by position, which the correction permitted |
| 10 | Record the pattern-based kill and the deletion | APPLIED, incomplete | Report Section 3.11, rows 3 and 4; the `docker kill` loop of `handover.sh` is not mentioned (Section 9) |
| 11 | Add the grid for both versions with controls; add the ablations `LEN` <= 2, `LAT0`, wider schedule with the explicit order constraint | PARTLY | Grid: applied. Ablations: **not run**; listed as open item 1 |
| 12 | `README.md`, Section 4; `MEMORY.md` | NOT APPLIED (lead) | `README.md:15, 218` and `AGENTS.md:50, 414` still state "in progress; no results document"; commit `da6a9a1` carries a result and changes neither file (`AGENTS.md`, Section 3.1, rule 5; Section 8, rule 6) |

The sentence "Every required correction of its Section 12 that falls to this experiment is
applied" (`docs/RESULTS_E09.md`, header) is OVERSTATED: items 5, 7 and 11 are applied in part.

## 5. SOUND cells

### 5.1 Formal re-run

Command form: `.venv/bin/python build/audit_e09r2_k7q/arun.py <name> 36 checker_models/pattgen
[CHECKER_EG] P_MAX_PREDIV=1 P_MAX_LEN=1 P_MAX_REPS=1 P_MAX_EN_AT=2 P_DMAX=22 P_TEND=35 P_MSEL_MIN=3
P_MSEL_MAX=5`. The `msel` range 3..5 contains every SOUND cell of both versions.

| Job | Version | Status | Result |
|---|---|---|---|
| `r_m` | master | DONE (`DONE (FAIL, rc=2)`, 1067 s); no "has no driver", no "implicitly declared" (`grep -c`: 0) | The escape covers of all 26 SOUND node cells are unreached; their 26 vacuity covers are reached at the steps of the stored record; all 336 covers of `DATA`, `LEN`, `REPS` agree with `results/e09/grid_stages/g_m_main.json` in reachability and in step; `c_long` unreached; `c_max_<node>` reached at steps 23 to 24 in 8 nodes |
| `r_e` | earlgrey | **No terminal status.** Ended at 12:42 in step 14 when the Docker daemon crashed ("error waiting for container: unexpected EOF") | 186 covers reached up to step 14, every one at the step of the stored record; no escape cover of a SOUND cell among them; 26 of the 29 vacuity covers reached |
| `r_e2` | earlgrey | **No terminal status.** Started at 14:41 after the outage; ended after 602 s in step 12 | 108 covers reached, all at the stored steps; no escape cover of a SOUND cell. Not started a third time: free disk space was 2.5 GiB at 14:51 (`df -h .`), the stop limit set for this audit |

1. The 26 master SOUND node cells are reproduced by a completed run.
2. The 29 earlgrey SOUND node cells are **not re-run** to completion. "Unreached" is established
   only by a completed run (`run_mx.py:15`); the two interrupted runs establish nothing about an
   unreached cover. For earlgrey the SOUND verdicts rest on the author's stored records
   (`g_e_main.json`, status DONE) and, for the real classes, on the hand traces of Section 5.4.

### 5.2 Bound

1. Largest in-bounds trace: enable on line 2, `PREDIV` = `LEN` = `REPS` = 1 (16 lines of pattern),
   done by line 22, done read 3 lines later, disable 4, clear of `channel_done` 2, end of test 2:
   end-of-test line 33, `fin` on step 35. Depth 36 evaluates step 35 (`pg_grid.sv.in:299`).
2. `c_long` (a trace that has not ended at step 35) is unreached in all ten stage records, and
   `c_max_<node>` is reached in all 8 nodes of both versions at steps 23 to 24. Every admitted
   trace ends, with `check_phase` applied, inside the depth.
3. The vacuity covers of the SOUND cells are reached at steps 12 to 19: a violation occurs and
   the end of the test is reached well inside the depth. No SOUND cell is vacuous by depth.
4. The `gt` twins of G6 and G7 are configurations inside the bounds (`LEN` or `REPS` 1 where 0 is
   programmed); their patterns end by line 21.
5. Not checked: that the port output `cfg_oob`, assumed low (`pg_grid.sv.in:207`), cannot rise in
   the space (first audit, Section 2.2, row 8: by reading).

### 5.3 Does each node accept legal traces?

Legal trace: unmodified RTL in the programmed configuration, enable on line 1 or 2, replayed with
the same configuration (`att.py`, `ex.py`). The Python oracle is clean on all of them.

| Node (`POLARITY`, `IPCL`, `IPDA`) | master | earlgrey | Consequence |
|---|---|---|---|
| `N000`, `N001`, `N110`, `N111` | 8 of 8 ACCEPT each | 8 of 8 ACCEPT each | A rejection in the node is not a blanket rejection |
| `N100` | 64 of 64 ACCEPT | 64 of 64 ACCEPT | Same |
| `N101` | 120 of 120 ACCEPT | 120 of 120 ACCEPT | Same |
| `N010` | 10 ACCEPT, **22 REJECT** | 10 ACCEPT, **22 REJECT** | The checker rejects the unmodified design: `pcl` at 1 on line 0 is a sampling edge, the monitor's item is shifted by one bit (`pattgen_scoreboard.sv:260`, earlgrey `:207`). Accepted only when the transmitted bits are all 0 |
| `N011` | 4 ACCEPT, 4 REJECT | 4 ACCEPT, 4 REJECT | Same edge on line 0; `pda` rises on the same line, so every default waveform is race-dependent by the definition of `NORACE` |

Example, master, `N010`, `PREDIV` 0, `LEN` 1, `REPS` 0, `DATA` 2, enable on line 2; columns
`pcl pda` per line: `10 10 10 00 10 01 11 10 ...`; expectation `[0, 1]`, observed item `[0, 0]`;
REJECT at `pattgen_scoreboard.sv:260` with one compare.

The bound-adequacy witnesses of the author's main stages show the same thing from the other
side: of the 8 oracle-clean `c_max` traces per version the real classes reject 7 (master) and 6
(earlgrey) (`results/e09/grid_stages/g_*_main.json`, kind `OTHER`). These are free-pin traces in
a non-default reading; they are not legal default waveforms and are recorded here as a fact about
the witnesses only.

### 5.4 Sample of SOUND node cells

All 26 master and 29 earlgrey SOUND node cells were attacked; the brief's minimum of 10 is
exceeded. Columns: in-cell hand traces of this audit and their verdict on the real classes;
hand traces of the same twin class that are not in the cell (oracle reports no violation, or
race-dependent, or done after line 22). No hand trace is race-dependent unless stated; every
replay has `sequence_order_ok` = true. Vacuity: the stored witness of the cell re-replayed by
`esc.py` (52 distinct witnesses: 52 REJECT; 28 at `:260` / `:207` with one compare, 24 at `:76` /
`:249` with no compare).

| Cells | Nodes | Version | In-cell hand traces: REJECT / ACCEPT (per cell, range over the nodes) | Vacuity step; witness | Legal traces of the node | Verdict |
|---|---|---|---|---|---|---|
| `PD_DATA` | `N000`, `N001`, `N100`, `N101`, `N110`, `N111` | master | 22 to 26 / 0 | 13; REJECT | accepted | Not refuted |
| `PD_DATA` | same | earlgrey | 14 to 28 / 0 | 13; REJECT | accepted | Not refuted |
| `PD_LEN_lt` | same | both | 15 / 0 (47 / 0 in `N101`, exhaustive) | 13; REJECT | accepted | Not refuted |
| `PD_REPS_lt` | same | both | 15 / 0 (39 / 0 in `N101`, exhaustive) | 13; REJECT | accepted | Not refuted |
| `PQ_DATA` | `N000`, `N001`, `N110`, `N111` | master | 34 to 39 / 0 | 12; REJECT | accepted | Not refuted |
| `PQ_DATA` | same | earlgrey | 33 to 39 / 0 | 12; REJECT | accepted | Not refuted |
| `P_DATA` | `N110`, `N111` | master | 84, 73 / 0 | 12; REJECT | accepted | Not refuted |
| `P_DATA` | `N110`, `N111` | earlgrey | 82, 73 / 0 | 12; REJECT | accepted | Not refuted |
| `PQ_REPS_gt`, `PD_REPS_gt` | `N010` | both | 19, 18 / 0 (earlgrey 19, 17 / 0); not in the cell: 10 ACCEPT | 14, 19; REJECT | **22 of 32 rejected** | Section 5.5 |
| `PD_LEN`, `PD_LEN_gt`, `PD_REPS` | `N101` | earlgrey | 52, 5, 39 / 0; not in the cell: **28, 28, 30 ACCEPT** | 13, 19, 13; REJECT | accepted | Section 5.6 |

Totals for G1 to G5: 513 (master) and 500 (earlgrey) distinct in-cell hand traces, 381 and 374 of
them default waveforms and 132 and 126 non-default admitted readings; all REJECT (not
de-duplicated between `att.py` and `ex.py`). The 360 traces of `att2.py` (clear lag 3 to 4,
disable lag 6 to 7) are among them: 354 in a cell, all REJECT.

`P_DATA` in `N110` and `N111` (report Section 3.4, item 4): 157 (master) and 155 (earlgrey)
in-cell traces, including traces with a pin transient on line 0, a `pcl` level in the latency
interval equal to the polarity, latency 0 to 3 and a pulse after the disable; none accepted. The
author's hand-trace test for this cell is thereby performed; the mechanism the author gives stays
a hypothesis.

### 5.5 G6: `N010`, doubled repetitions

`ex.py`, all 12 in-bounds configurations with `REPS` = 0, enable on line 1 and 2, twin `REPS` = 1,
each with the legal trace of the same programmed configuration:

| Version | Twin trace | Real classes on the twin trace | Real classes on the **legal** trace | Count |
|---|---|---|---|---|
| master, earlgrey | in the cell | REJECT | **REJECT** | 14 each |
| master, earlgrey | not in the cell (oracle reports no violation under `LAT_OPEN` = 1) | ACCEPT | ACCEPT | 8 each |
| master, earlgrey | not in the cell (same reason) | REJECT | REJECT | 2 each |

1. In every in-cell case the checker rejects the legal trace as well, at the same statement
   (`:260` / `:207`), with the same observed item: the rejection is the false alarm F1 of E06 and
   is not evidence that the excess repetition is examined. The author's hypothesis
   (`docs/RESULTS_E09.md`, Section 3.4, item 5) is confirmed by the test the author names.
2. Where the legal trace is accepted (all transmitted bits 0), the doubled pattern is accepted
   too, and the oracle does not judge it a violation under its default parameters (with
   `LAT_OPEN` = 0 it reports REQ-07). Example, master, `PREDIV` 1, `LEN` 0, `REPS` 0, `DATA` 0, twin
   `REPS` 1, enable on line 1: `10 10 00 00 10 10 00 00 10 10 ...`; ACCEPT, one compare.
3. The planted defect `nocmp` opens the cell (report, row G6): the cell is closed by the bit
   comparison of a shifted item.
4. Verdict: the cells are unreached; as soundness statements they are void. A node in which legal
   traces are rejected yields no soundness statement. The report's own caveat says this; its
   counts (26, 29), its sentence 9 ("each SOUND node cell ...") and row R2 include the cells.

### 5.6 G7: `N101`, earlgrey

`ex.py`, exhaustive in-bounds enumeration in `N101`; legal traces accepted in all cases.

| Twin | Version | In the cell, REJECT | In the cell, ACCEPT | Not in the cell (oracle: no violation), ACCEPT | Not in the cell, REJECT |
|---|---|---|---|---|---|
| `LEN` 1 for 0 (`LEN_gt`) | master | 8 | **10** | 14 | 0 |
| `LEN` 1 for 0 (`LEN_gt`) | earlgrey | 4 | 0 | **24** | 4 |
| `REPS` 1 for 0 (`REPS_gt`) | master | 0 | **14** | 10 | 0 |
| `REPS` 1 for 0 (`REPS_gt`) | earlgrey | 0 | 0 | **24** | 0 |
| `LEN` 0 for 1, `REPS` 0 for 1 | both | 32, 24 | 0 | 0 | 0 |

1. The earlgrey classes accept the nominal waveform of the longer pattern in 24 of 32 cases and of
   the doubled pattern in 24 of 24 cases, as the master classes do (24 of 32, 24 of 24). The two
   versions of the checker do not differ on these traces.
2. The earlgrey oracle reports no violation for the accepted traces under its default parameters
   (`LAT_OPEN` = 1); with `LAT_OPEN` = 0 it reports REQ-09 for 5 of the 10 accepted traces of `att.py`.
   Example, earlgrey, `POLARITY` 1, `IPCL` 0, `IPDA` 1, `PREDIV` 0, `LEN` 1, `REPS` 0, `DATA` 2,
   twin `REPS` 1, enable on line 1: `01 01 10 00 11 01 10 00 11 01 01 ...` (the two-bit pattern
   sent twice); real classes ACCEPT with one compare; oracle: no violation; `LAT_OPEN` = 0: REQ-09.
   In this node the earlgrey documentation leaves both levels of both pins admissible after
   completion (`spec_pattgen/requirements.md`, D-1, A-04, A-05), and the default oracle then
   judges nothing after the programmed pattern. Label of the cause: by reading of
   `requirements.md:124, 165, 292`; the effect is verified.
3. What remains in the earlgrey cells `PD_LEN_gt` (4 traces of 32) are the longer patterns whose
   additional bit changes a bit the monitor samples; the bit comparison rejects them (`nocmp`
   opens the cell). `PD_LEN` and `PD_REPS` are SOUND as base cells because their `gt` halves are
   emptied by the oracle: `PD_REPS_gt` is EMPTY and `PD_REPS` equals `PD_REPS_lt`.
4. The sentence of row G7, "the nominal waveform of a configuration with another `LEN` (either
   direction) or a smaller `REPS` is rejected", is false without the clause "and the oracle
   judges the trace a violation": the trace of item 2 and 23 others are accepted. The reason the
   report calls "not established" is established: the cells differ from master through the
   oracle's silence, and the escape that master shows exists in earlgrey outside the oracle's
   reach.
5. Consequence for the counts: of the 29 earlgrey SOUND node cells, 24 are the cells of master's
   G1 to G5; 2 are G6; 3 are G7. The difference "29 against 26" is not a difference between the
   checkers.

## 6. ESCAPE and EMPTY cells

### 6.1 Counts

Recomputed from `results/e09/grid_stages/g_*_main.json`: 874 covers per stage = 432 cells x 2 + 8
`c_max` + `c_long` + `c_nocmp`; master 344 ESCAPE, 26 SOUND, 62 EMPTY; earlgrey 321, 29, 82;
witnesses 228 + 91 + 8 and 213 + 94 + 8; every escape witness has one compare, `sequence_order_ok`
true and no race line. The figures of the report are correct.

### 6.2 Re-replay of 32 ESCAPE witnesses and rule L8

`esc.py`, seed 9092: 2 confirmed escape witnesses per node and version (16 + 16 of 441),
parameters `PREDIV`, `POL`, `LEN`, `REPS`, `IPCL`, `IPDA`, `EARLY`, `DONE`.

| Check | Result (32) |
|---|---|
| Real classes, with the recorded event lines | 32 ACCEPT, one compare each, `sequence_order_ok` true |
| Oracle, default parameters: violation before the end-of-test line | 32 |
| Twin (`LAT_OPEN` = 0, `SETTLE` = 0) clean | 32 |
| Race lines | none in 32 |
| Baseline RTL in the witness's configuration, enable on line 16: oracle-clean (`LAT_OPEN` 1 and 0) | 32 |
| Baseline RTL trimmed to the witness's enable line: oracle-clean | 32 |
| The same trimmed baseline on the real classes | 29 ACCEPT; 3 REJECT (`N010` twice, `N011` once) |

In addition, all 441 confirmed escape witnesses and all 185 vacuity witnesses were re-judged in
Python by this audit (deviation D2): 0 failures. Independently of the product machine, 65
(master) and 55 (earlgrey) ESCAPE node cells of `DATA`, `LEN` and `REPS` contain a trace built by
this audit from the unmodified RTL or from `reading()` that the real classes accept.

Standing under L8:

1. Default-reading violation: holds for the 32.
2. Baseline-clean: holds per configuration, and for the 32 also at the witness's enable line. The
   exposure named by the first audit (Section 7.1, qualification 2) did not appear in the sample.
3. Acceptance: ACCEPT, not a timeout, not race-dependent under the engine's fixed order.
4. The witnesses are free-pin traces of the product machine with `cfg_schedule` = `pre`
   (configuration before line 0, enable on line 1 or 2). They are escapes of the real classes in
   the reduced replay environment for a pin behaviour no design is shown to produce; at level
   `PD` the pins are the documentation's default waveform of the twin, and this audit reproduces
   such escapes from the unmodified RTL run in the changed configuration (the 65 and 55 cells
   above). None is reproduced in the dvsim bench.
5. In `N010` and `N011` an ESCAPE cell coexists with rejection of legal traces (Section 5.3): the
   accepted violating trace is one whose shifted item happens to match.
6. Several escape cells have the violation attributed to REQ-13 alone (for example
   `g_m_main_trace199.txt`, `PD_PREDIV_lt`); the limit of report Section 3.1, item 2, applies.

### 6.3 EMPTY cells

EMPTY is: the main stage ended DONE and neither the escape nor the vacuity cover is reached at
depth 36 under the assumptions. It is not a proof that the class is empty.

| Group | master | earlgrey | Reason |
|---|---|---|---|
| `NODIS`, all levels, all nodes | 24 | 24 | Structural in a one-pattern scenario: the disable follows the done read, after the pattern has ended; by reading of `pg_grid.sv.in:143` |
| `PD_EARLY_d1`, all nodes | 8 | 8 | The default waveform one line early equals an admitted latency of the programmed configuration; by reading |
| `N011`, other cells | 26 (levels `PQ` 12, `PD` 14) | 33 (`P` 3, `PQ` 14, `PD` 16) | `NORACE`: a quiet trace has `pcl` and `pda` rising on line 0. In `g_*_race` 12 of these cells per version have a reached escape cover; this audit's 34 default waveforms of a changed configuration in `N011` are all race-dependent and 9 per version are accepted |
| `IPCL`, `IPDA` and, in earlgrey, `REPS_gt` cells in other nodes | 4 (`N001_PQ_IPCL`, `N001_PD_IPCL`, `N010_PQ_IPDA`, `N010_PD_IPDA`) | 17 (9 of them in `N101`) | Not examined cell by cell. Earlgrey `N101`, `REPS_gt`: the oracle reports no violation (Section 5.6) |

"No node cell is NOT DECIDED" is accurate under rule R2. The 12 cells of `N011` per version that
open without `NORACE` are EMPTY by an assumption derived from the monitor; the report states
this (Section 3.5, item 5). The `N011` cells of the other seven parameters were not ablated
(`msel` 3..5 in the ablation stages, rule R3).

## 7. Controls

| Stage | Status in the stage record | SBY log | Opens (SOUND cells of the main stage) |
|---|---|---|---|
| `g_m_nocmp` | DONE, 617 s | `DONE (FAIL, rc=2)` | 14: the 12 `DATA` cells and the 2 cells of G6 |
| `g_m_noeot` | DONE, 1049 s | same | 12: the `PD_LEN_lt` and `PD_REPS_lt` cells of six nodes; `c_nocmp` at step 10 |
| `g_e_nocmp` (job `g_e_nocmp_r2`) | DONE, 248 s | same | 16: as master and `N101_PD_LEN`, `N101_PD_LEN_gt` |
| `g_e_noeot` | DONE, 460 s | same | 14: as master and `N101_PD_LEN`, `N101_PD_REPS` |
| `g_m_race`, `g_e_race` | DONE | same | 0 SOUND cells; 12 EMPTY cells of `N011` per version |
| `g_m_noscn` (job `g_m_noscn_r2`), `g_e_noscn` | DONE | same | 0; no cover of `DATA`, `LEN`, `REPS` changes |

1. `DONE (FAIL, rc=2)` is the terminal status of a cover run with unreached covers. No `.out`
   file contains "has no driver" or "implicitly declared" (`grep -l`: no file).
2. Every SOUND cell is opened by at least one defect; the sets are exactly those of rows G1 to G7
   of the report. `c_long` is unreached in all ten records.
3. The control copies differ from the ports in one line each (`diff`: `pattgen_checker_master.sv:183`
   and `:278`; earlgrey `:191`, `:286`). They were regenerated at 11:18:08 by a deterministic
   script (`make_controls.py:27-35`); the copies used by the stages before the restart are not
   preserved.
4. The stage records of the control stages store an absolute machine-specific path in
   `checker_dir` (`results/e09/grid_stages/g_m_nocmp.json`); `tools/scrub_paths.py` applies.
5. The claims "opened by" and "holds without" rest on the stored records; this audit did not
   re-run a control or an ablation stage.

## 8. PWM

Examined by a fork of the auditor; Sections 8.1 to 8.5 are verified by the fork, Section 8.6 lists
what the auditor re-executed. No solver was run for PWM.

### 8.1 The validator change

1. `git diff HEAD~1 HEAD -- harness/formal_matrix/validate_pwm_mx.py` changes the cut from one
   sample to two (`:93-94`) and nothing else. `opp` is registered from `opp_now` and the covers are
   clocked (`pwm_matrix.sv.in:186-194`), so two samples follow the horizon line. In 11 of 11
   witnesses examined `opp_now` holds on the third sample from the end, which is the last line the
   corrected validator keeps. The change is a correction.
2. The cut is by position, not at the event. It is right for the covers of this machine
   (`c_clean` and `c_cmp0` have the same latency, `:189-193`) and would be wrong for a cover with
   another latency. `MEMORY.md` pitfall (i) proposed by the report ("a validator cuts a witness at
   an event, never by position") is not followed by the validator itself.
3. The extension rule (repeat the last pulse cycle; "accepted at the horizon and rejected once
   extended" is not an escape) is unchanged from revision 1 and was fixed before the revision 3
   stage.

### 8.2 Horizon base and registration

| Time | Event |
|---|---|
| 09:56:17 | `validate_pwm_mx.py` modified |
| 09:56:18 to 09:56:26 | The 21 stored witnesses validated again into `results/e09/witnesses_pwm_rev2/` |
| 09:56:50 | `pwm_matrix.sv.in` modified (base moved to the core-domain enable); `pw_m_plain_rev2_tlbase.json` written |
| 11:39 to 12:14 | Revision 3 stages (`e09_pwm_r3.log`) |

1. The base was moved after the re-validated results existed; the first audit had required it
   (its Section 12, item 9). The ten escape covers of the SOUND cells are unreached in both stage
   records; the other covers differ by a shift of 4 steps. `P_INVERT_to1` changed from "accepted at
   the horizon only" to a confirmed escape with a new witness.
2. `c_cmp0` is still reached (step 26): the stated purpose of the move is not achieved, as the
   report says.
3. **PWM has no registration.** Cells, bounds (`CLK_DIV` = 0, `DC_RESN` <= 1, depth 52), `H` = 7
   and the base were fixed without a registered file.

### 8.3 Stored results overwritten

1. `git diff HEAD~1 HEAD --name-status -- results/e09` marks as modified:
   `results/e09/witnesses/pw_m_plain_trace0.txt` to `trace20.txt`, `pw_m_plain_witnesses.json`,
   `results/e09/stages/pw_m_plain.json`, `matrix_pwm.json`, `tables_pwm.md` (23 files of the PWM
   stage and two tables). The same paths now hold the traces of another stage (revision 3 of the
   machine).
2. `results/e09/witnesses_pwm_rev2/` holds each revision 1 trace minus its last line (checked for
   `trace9`: `git show c27c5f2:results/e09/witnesses/pw_m_plain_trace9.txt | sed '$d'` equals the
   file; the fork reports 21 of 21). `pw_m_plain_rev2_tlbase.json` keeps the old covers. The
   original files and the original validation record (7 not confirmed) are recoverable **only from
   commit `c27c5f2`**.
3. Verdict: a stored result was overwritten in place, contrary to `AGENTS.md`, Section 3.5, L13
   ("a validation run never writes into a stored result") and Section 7.1 ("never edit by hand").
   Cause: `experiments/e09_pwm.py:58, 68` write to names without a revision; the re-validation of
   09:56 wrote into `results/` outside the driver. The report records the act (Section 3.11,
   row 4) and does not name the rule.

### 8.4 Re-validation of 12 of the 21 witnesses

`reval.py` (the validator's call: `replay.run` with `pwm_en_at` and `cfg_at` from the trace).

| Witness | Kind | Real classes | After extension by 3 and 10 times |
|---|---|---|---|
| `trace19` (`RESN_gt`) | escape | ACCEPT, 10 compared | ACCEPT, 52 and 150 compared |
| `trace6` (`INVERT_to1`) | escape | ACCEPT, 2 | ACCEPT, 23 and 72 |
| `trace10` (`INVERT_to0`) | escape | ACCEPT, 3 | ACCEPT, 24 and 73 |
| `trace11`, `trace12` (`DUTY`), `trace13` (`PHASE`), `trace20` (`RESN_lt`), `trace18` | vacuity | REJECT ("did not MATCH"), 1 compared | - |
| `trace2`, `trace15`, `trace8` | accepted at the horizon only | ACCEPT, 0 / 4 / 4 compared | REJECT |
| `trace3` | control | ACCEPT, 2 compared; oracle clean | - |

All 12 agree with the stored record. For the three escapes: oracle violation under the default
reading, twin clean, baseline RTL clean in the configuration, port and classes agree. No race
criterion exists for PWM; not checked.

### 8.5 Hand traces on the real master classes

`attack.py`: unmodified master RTL in the twin configuration (counter enabled on line 8, channel
on line 12, scoreboard lead 3 and 4), header set to the programmed configuration, cut `N` pulse
cycles after the enable; 192 replays; the Python port agrees with the classes in all 192.

| Cell | In-bounds twin pairs | `N` = 3 | `N` = 6, 7, 8, 10, 20 |
|---|---|---|---|
| `PHASE` | 4, each with two leads | ACCEPT, 0 compared | 40 of 40 REJECT |
| `DUTY` (both directions, to and from 0 %, with `INVERT`) | 8 | ACCEPT, 0 compared | 40 of 40 REJECT |
| `RESN_lt` | 4 | 2 REJECT, 2 ACCEPT (0 compared) | 20 of 20 REJECT |
| Outside the bounds (`DC_RESN` = 3, `CLK_DIV` = 1) | 4 | mixed | 20 of 20 REJECT |

1. No SOUND cell is refuted: 100 of 100 in-bounds traces that run 6 or more pulse cycles are
   rejected, within and beyond 7 pulse cycles.
2. Meaning of the horizon: the scoreboard ignores the first 4 items (`n_ignored` = 4 in every
   replay). A test that ends inside that window accepts the wrong waveform with nothing compared.
   "SOUND within 7 pulse cycles" presupposes a test that continues at least about 6 pulse cycles
   after the core-domain enable and a violation whose base step is at most 22; it is not a
   statement about a shorter test. The SOUND sentences of the report do not state the minimum
   test length.
3. A twin below the resolution (`PHASE_DELAY` 0x3fff at `DC_RESN` = 1; duty 0xc000 against 0xffff)
   is no oracle violation, lies in no cell, and is accepted.
4. ESCAPE cells on RTL-derived traces: `RESN_gt` (duty 0xc000, `DC_RESN` 1 for 0): ACCEPT with 36
   compared at `N` = 20. `INVERT` with a duty that rounds to 0 %, both directions: ACCEPT with 17
   compared. `INVERT` with 50 % and 25 %: REJECT with 1 compared.
5. The `INVERT` escape is therefore observed only for a constant pin. "An inverted `INVERT` is
   ESCAPE" (report, R7) is correct as a cell verdict (one accepted trace suffices) and OVERSTATED
   as a description: an inverted waveform with an edge is rejected. Mechanism: *hypothesis*
   (idle-branch items with a stale active count, `docs/RESULTS_E05.md:208`); test: the six E05
   stuck-pin traces with the pin active before the counter start. The relation to the sentence of
   `docs/AUDIT_E05.md` on a pin stuck active at 0 % is not established.
6. Controls: `results/e09/stages/ct_pw_{nocmp,nophase,noduty,noperiod}.json` all DONE at depth 52;
   `noperiod` opens no cell; no `.out` file contains "has no driver" or "implicitly declared".
7. L11 for the PWM SOUND sentences: object, space, depth, vacuity step and planted defect are
   stated. Missing: the class size (at `DC_RESN` <= 1 a phase or a duty takes 2 or 4 values) and
   the minimum test length of item 2.

### 8.6 Re-executed by the auditor

1. `git diff HEAD~1 HEAD --name-status -- results/e09` and the validator diff (Sections 8.1, 8.3).
2. `python3 harness/replay/replay.py <trace> --version master --pwm-en-at 9 --cfg-at 5` on three of
   the fork's traces: `PHASE` (phase 0x4000 for 0, `DC_RESN` 1), 7 pulse cycles: REJECT, 1 compared,
   4 ignored. `INVERT` 0 for 1 at duty 0x4000, `DC_RESN` 0, 20 pulse cycles: ACCEPT, 17 compared.
   `INVERT` 1 for 0 at duty 0x8000, `DC_RESN` 1, 20 pulse cycles: REJECT, 1 compared.

## 9. Process incidents

| # | Incident | Record by the author | Finding |
|---|---|---|---|
| 1 | `build/formal_matrix/handover.sh` (07:57): `pkill -f "e09_matrix.py run"`; `docker kill` of every container whose name matches `^sby_mx_ct_`; `rm -f results/e09/stages/ct_*.json` | Report Section 3.11, rows 3, 4. The container kill is not mentioned | The process pattern matches the E09 driver only. The container prefix `sby_mx_` is produced by `run_mx.py:45` only; the first audit's containers were named `aud_e09_*`. The deletion is confined to `results/e09/stages/`. No stored result of another agent or of an earlier results document could have been affected |
| 2 | `pkill -f "e09_pwm.py run"` twice, `pkill -f "run_mx.py x3"` (revision 1) | Report Section 3.11, row 3 | *Secondhand* (the author's statement; no script exists). The patterns name E09 scripts only |
| 3 | Revision 2: PWM witness files and stage record rewritten in place; `summary.json` deleted | Report Section 3.11, row 4 | Section 8.3: L13 not followed; originals in `c27c5f2` only. Confined to `results/e09/` |
| 4 | Machine restart at 11:03 | Report Section 3.3, item 4 | Section 3.2, finding 4 |
| 5 | `experiments/e09_grid.py` is not in commit `da6a9a1` | None | Deviation D4. `harness/formal_matrix/__pycache__` is untracked and ignored |
| 6 | Commit `da6a9a1` adds a result and updates neither `README.md`, Section 4, nor `MEMORY.md` | Report open item 9 (rows for the lead) | `AGENTS.md`, Section 3.1, rule 5 and Section 8, rule 6, not followed by the commit |
| 7 | Report header: "Commit range: uncommitted"; Section 2, item 3: "The file is not committed" | - | Stale after `da6a9a1` |

`git diff HEAD~1 HEAD --name-status` shows no deleted or modified path outside
`docs/DESIGN_SOUNDNESS_MATRIX.md`, `docs/RESULTS_E09.md`, `experiments/e09_*.py`,
`harness/formal_matrix/` and `results/e09/`.

## 10. Required corrections

| # | Where | Correction |
|---|---|---|
| 1 | `docs/RESULTS_E09.md`, Sections 3.4, 3.5 (rows G6, G7), 3.12 (R2), 8 (sentences 7, 9, 10); `tables_grid.md` | Report the G6 and G7 cells separately from the SOUND count: master 24 SOUND and 2 "unreached, legal traces rejected"; earlgrey 24 SOUND, 2 of that kind and 3 "unreached, class thinned by the oracle". Replace the reason "not established" by Section 5.6 of this audit. |
| 2 | `docs/RESULTS_E09.md`, row G7 | Remove the sentence "the nominal waveform of a configuration with another `LEN` (either direction) or a smaller `REPS` is rejected"; state that the earlgrey classes accept 24 of 32 and 24 of 24 nominal waveforms of the longer `LEN` and the doubled `REPS` in `N101`. |
| 3 | `results/e09/PREREG_GRID.md` successor; `experiments/e09_grid.py` | Add to the decision rule of any further registration: a node cell is SOUND only if legal default traces of the node are accepted by the real classes, and the report gives, per SOUND cell, the share of the twin's default waveforms the oracle judges a violation. |
| 4 | `spec_pattgen/` (oracle author, `AGENTS.md`, Section 3.3, rule 3) | Requested oracle correction, as a description: under the default parameters the oracle reports no violation for a pattern sent twice, or one bit longer, when both levels of both pins are admissible after completion (earlgrey, `POLARITY` 1, `IPCL` 0, `IPDA` 1), and, in both versions, when `pda` is constant; traces of Sections 5.5 and 5.6. |
| 5 | Lead | Commit `experiments/e09_grid.py`. A registration is committed (or its hash recorded outside the working tree) before the first run. |
| 6 | `harness/formal_matrix/validate_mx.py:87` | Call the Python twin with `SETTLE=0`; check the silent layer for a `PD` cover and the quiet condition for a `PQ` cover; simulate the baseline at the witness's enable line as well. |
| 7 | `docs/RESULTS_E09.md`, header and Section 4 | Replace "every required correction ... is applied" by the status of Section 4 of this audit; run or drop the `LAT0`, `LEN` <= 2 and wider-schedule ablations of the grid (registered before the run). |
| 8 | `docs/RESULTS_E09.md`, Section 3.5; `tables_grid.md` | State the legal-trace result per node (Section 5.3) and that `N010` and `N011` reject legal traces. |
| 9 | `docs/RESULTS_E09.md`, Section 3.10 and R7 | State that PWM has no registration and that the horizon base was moved after results were seen; restrict the `INVERT` description to "a constant pin at a duty cycle of 0 %"; add to each SOUND sentence the class size and the minimum test length (4 ignored items; about 6 pulse cycles). |
| 10 | `experiments/e09_pwm.py:58, 68`; `docs/RESULTS_E09.md`, Section 3.11 | Write stage records and witness directories under revision-specific names; record the overwrite of the 23 stored PWM files and two tables as a breach of L13; cut the witness at the `opp_now` event; correct the stale comment at `pwm_matrix.sv.in:158`. |
| 11 | `docs/RESULTS_E09.md`, Section 3.11, row 3 | Add the `docker kill` loop of `handover.sh`. |
| 12 | `results/e09/grid_stages/g_*_nocmp.json`, `g_*_noeot.json` | Remove the machine-specific path with `tools/scrub_paths.py`. |
| 13 | Lead: `README.md`, Section 4; `MEMORY.md`; `AGENTS.md`, Sections 1 and 7.2 | Record E09 revision 2 as audited with the verdicts of Section 2; the rows "no results document" are stale. |

## 11. Claims a paper may make

The ceiling for E09 revision 2. Sentences 1 to 6 of `docs/AUDIT_E09.md`, Section 11.4, stay
valid. The following replace sentences 7 to 10 of `docs/RESULTS_E09.md`, Section 8.

1. "Over the grid of the three one-bit configuration fields (8 nodes), whose nodes and cells were
   fixed in a hashed file before the grid runs (precedence by local file time; the levels and
   direction sub-cells themselves came from earlier exploratory runs), for the SystemVerilog ports
   of the PATTGEN monitor and scoreboard at both pinned versions composed with the documentation
   oracle, one pattern on channel 0, `PREDIV`, `LEN`, `REPS` <= 1, the enable on line 1 or 2, the
   done interrupt by line 22, depth 36: in the six nodes other than `INACTIVE_LEVEL_PCL` = 1 with
   `POLARITY` = 0, when the pins carry exactly the documentation's default waveform of a
   configuration that differs from the programmed one in the data word alone, or has `LEN` 0
   instead of 1, or `REPS` 0 instead of 1, and the oracle judges the trace a violation, the port
   reports an error by the end of the test."
2. "For every reading of a changed data word that the oracle admits with bounded latency and with
   both pins at the programmed inactive levels before the enable, the same holds in four nodes
   (`POLARITY` = `INACTIVE_LEVEL_PCL`); in the two nodes with both fields 1 it holds without the
   condition on the pins before the enable."
3. "Each of these 24 node cells per version has a vacuity witness rejected by the real classes and
   a planted defect that opens it in a completed run, and is unreached without the race assumption
   and without the event-coincidence assumption; the data cells are opened by removing the bit
   comparison, the shorter-pattern cells by removing the end-of-test report of the expectation
   queue."
4. "On the real, unmodified classes in the reduced replay environment, 513 (master) and 500
   (earlgrey) traces of these cells, built from the unmodified RTL in the changed configuration or
   from admitted readings and independently of the product machine, were all rejected, and 216
   legal traces of the same six nodes per version were all accepted."
5. "In the two remaining nodes the checker rejects the unmodified design: with
   `INACTIVE_LEVEL_PCL` = 1 and `POLARITY` = 0 the real classes reject 22 of 32 legal traces
   (`INACTIVE_LEVEL_PDA` = 0); no soundness statement is made there."
6. "Every other non-empty node cell has a free-pin witness accepted by the real classes in the
   reduced replay environment (master 344, earlgrey 321 node cells; 32 witnesses re-replayed by an
   independent audit, baseline RTL oracle-clean in each configuration); among them the default
   waveform of a longer `LEN` and of doubled `REPS`, which the real classes of both versions accept
   in every node examined."
7. "The oracle bounds what a cell contains: where the documentation leaves the levels after
   completion open (earlgrey, one node), the default waveform of a doubled pattern is accepted by
   the checker and is not judged a violation; it appears in no cell."

PWM (prototype; no registration; formal stage not re-run by an audit; state it with these words):

8. "On the real PWM master classes in the reduced replay environment, 100 of 100 traces of the
   unmodified RTL configured with another phase delay, another duty cycle, or `DC_RESN` 0 instead
   of 1 (`CLK_DIV` = 0, `DC_RESN` <= 1), running 6 to 20 pulse cycles after the enable, were
   rejected; the same traces cut at 3 pulse cycles were accepted with no item compared. The RTL
   configured with `DC_RESN` 1 instead of 0, and with `INVERT` flipped at a duty cycle of 0 %, was
   accepted with 36 and 17 compared items."

Not justified: the counts "26" and "29" as counts of sound cells; any sentence that presents the
`N010` cells of `REPS` or the earlgrey `N101` cells of `LEN` and `REPS` as detection of excess or
wrong-length patterns; "the earlgrey checker is sound in more cells than the master checker";
"registered" without the words "local file time"; "every correction of the first audit is
applied"; a PWM SOUND cell as a bounded proof before a registered stage is re-run; "`INVERT` is
not checked" without the restriction to a constant pin; any SOUND statement for the real classes,
for the dvsim bench or for a requirement as a whole; closure, completeness of a class list,
unguided discovery, or a statement that the method is the first of its kind.

## 12. Not checked

1. **NOT RE-RUN: the earlgrey main stage** (all 29 earlgrey SOUND node cells; two attempts ended
   without a terminal status, Section 5.1). The control and ablation stages (`nocmp`, `noeot`,
   `race`, `noscn`) of both versions: taken from the stored records; not re-run. The main stages with `msel` outside 3..5 (the ESCAPE and EMPTY cells of
   the other seven parameters): not re-run.
2. The PWM formal stage and its four control stages: not re-run. The 9 PWM witnesses outside the
   sample. `CLK_DIV` > 0 beyond one trace; the earlgrey PWM checker; tier A.
3. The opposite simulator order on race-dependent traces; every `N011` statement depends on it.
4. Done-interrupt times other than the twin's nominal time and two lines later, on the real
   classes; the product machine quantifies over them for the port only.
5. `LEN` > 1, `PREDIV` > 1, `REPS` > 1, a wider schedule and `LAT_OPEN` = 0 on the grid; a second
   pattern; channel 1; a reset or an error injection inside the trace.
6. The assumption `cfg_oob` low; the EMPTY cells of earlgrey cell by cell; 409 of the 441 escape
   witnesses on the real classes (re-judged in Python only).
7. Anything in the dvsim bench. Whether a trial run preceded the registration (Section 3.2,
   finding 2).
8. `docs/patent/` was not read.
