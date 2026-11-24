# Session report: E06, conformance of the OpenTitan PATTGEN UVM checker with the documentation

Date: 2026-11-23. Author: agent (experiment E06). Commit range: uncommitted.

Status: **every class listed as confirmed is replay-confirmed on the real, unmodified PATTGEN
monitor and scoreboard classes in the reduced environment of `harness/replay_pattgen/`
(TL-UL agent, sequences and `cip_base_scoreboard` stubbed). The work is not independently
audited.** Evidence labels follow `AGENTS.md`, Section 3.1.

## 1. Objective

Compose the audited PATTGEN components (documentation-only oracle `spec_pattgen/`, checker ports
`checker_models/pattgen/`, replay engine `harness/replay_pattgen/`, RTL harness
`rtl_harness/pattgen/`) into product machines and search, in both directions, for traces on which
the PATTGEN UVM checker (monitor plus scoreboard) disagrees with the documentation, at both pinned
versions: `master` (lowRISC/opentitan@d19cc6e4) and `earlgrey_1.0.0` (@5f6c2406, the version
studied by arXiv:2611.26588). Completion criterion: a calibration table per version; a class table
per direction and version in which every class is confirmed on the real classes; a stage table;
vacuity and planted-defect controls; a comparison with the prior art restricted to the verified
record; and the bounded guarantees obtained, or the statement that none was obtained.

## 2. Work performed

1. Read the components and their audits. No file under `spec_pattgen/`, `checker_models/`,
   `harness/replay_pattgen/`, `rtl_harness/pattgen/*.sv|*.py`, `harness/formal/` was edited.
2. Created `harness/formal_pattgen/`:
   `pg_conf_rtl.sv` (completeness query, real RTL in the loop),
   `pg_conf_free.sv` (soundness query, free pins, partition of the escapes into 56 cells),
   `run_pg.py` (SymbiYosys runner; aborts a run whose log contains "has no driver" or
   "implicitly declared"), `validate_pg.py` (witness validators for both machines),
   `make_mutants.py` (generator of the RTL mutants), `e06lib.py` (shared helpers).
3. Created `experiments/e06_pattgen.py` (driver: `calib`, `formal`, `mutants`, `report`, `all`).
4. Calibrated the oracle against the unmodified RTL of both versions (Section 3.1).
5. Ran the formal stages of Sections 3.2 and 3.3 with Yices 2.8.0 in the image
   `tapeout-toolchain:20261123` (Yosys 0.71; the sv2v 0.0.13 translation is generated on the host),
   at most three solver processes at a time, and validated every witness.
6. Created 22 mutant directories `rtl_harness/pattgen/mutants/e06_<name>_<m|e>/` (11 mutations,
   each on the master and on the earlgrey `pattgen_chan.sv`; `base.txt`, `MUTATION.txt`) and ran
   the realisation campaign of Section 3.4.
7. Wrote `results/e06/`: `calib_*.json`, `stages/*.json`, `witnesses/` (trace of every witness and
   one JSON record per stage), `mutants.json`, `mutants/*_ex.txt`, `sv2v_check.json`,
   `summary.json`, `tables.md`.

`README.md`, `MEMORY.md` and `AGENTS.md` are not updated; Section 6 lists the entries they need.

## 3. Results

### 3.0 Method

**Machines.** Trace line *i* is solver step *i* + 1; step 0 is the reset step, and every
bookkeeping register of the product machines is cleared in it. Both machines assume
`!cfg_oob && !scn_oob` of the checker port and `!cfg_oob` of the oracle in every step
(`checker_models/pattgen/FIDELITY.md`, Section 6). `err_inj` is 0.

| Machine | Pins | Free | Sequence-side events |
|---|---|---|---|
| `pg_conf_rtl` | driven by the unmodified `pattgen_core` through `pattgen_rtl_wrap` (sv2v translation; `check_sv2v.py --n 200 --seed 6`: 200/200 configurations identical for `master`, `eg` and the planted mutant, `results/e06/sv2v_check.json`; the planted mutant is `e06_ctl_bit_order_m` / `_e`) | configuration; `en_at` (13..15); clear and disable lags; line of `update_pattgen_agent_cfg`; lag of the done read; lag of `cfg.channel_done = 0`; end of test; polls of `INTR_STATE` returning 0 | `en_tl`, `dis_tl`: first line with `enable` = 1 / 0 again (lead 0). `done_seen`: first `intr_done` line + 2..3. Clear visible 1..2 lines after the done read, disable 2..3 lines after the clear, `done_clr` 1..2 lines after the disable, end of test 1..2 lines later. `cfg_upd`: line 10 (earlgrey: `pattgen_base_vseq.sv:119` precedes the `CTRL` write `:120`), lines 12..14 (master: `:226` follows the `CTRL` response; line 12 + *d*, *d* = `d_ready` delay). |
| `pg_conf_free` | `pcl`, `pda`, `intr_done` free on every line (`intr_done` falls only on the line of the clear write) | configuration; `en_at` (1..2); lags as above | as above; `cfg_upd` before line 0 (replay `cfg_schedule` = `pre`), or on its wrapper line with the define `CFG_INTRACE` |

**Timing the real bench produces** (by reading; hypothesis for the full bench, test: simulation of
the dvsim bench). The register path has one clock and no CDC, so the scoreboard's lead is 0
(`harness/replay_pattgen/README.md`, Section 5.1). An A-channel handshake in cycle *t* is followed
by the next one in cycle *t* + 2 at the earliest (`tlul_adapter_reg.sv:170-174`, `:231`:
`a_ready = ~outstanding_q`), so the enable write follows the `CTRL` configuration write of cycle 10
with `enable` = 1 from line 13 at the earliest. The `d_ready` delay is 0 to 10 cycles
(`tl_agent_cfg.sv:58-59`) and is 0 when `zero_delays` is set (`cip_base_env.sv:119-128`), which the
base configuration randomises to 1 in 40 % of the runs (`dv_base_env_cfg.sv:185-187`).

**Witness validation.** A witness of `pg_conf_rtl` is classified by four checks: (1) re-simulation
of its configuration and schedule on the original SystemVerilog RTL under Verilator gives the same
four columns; (2) the Python checker port rejects; (3) the Python oracle, with the documentation
of the version, default parameters and `LAT_OPEN = 0`; (4) the real UVM classes reject, with the
witness's event lines and `sequence_order_ok` = true. A witness of `pg_conf_free` is a confirmed
escape if the Python port accepts, the oracle reports a specification violation, the unmodified
RTL in the same configuration is specification-clean, and the real classes return ACCEPT with
`n_compared` >= 1 and `sequence_order_ok` = true. A trace in which `pda` changes on the line of a
sampling edge is flagged race-dependent (`harness/replay_pattgen/SAMPLING.md`, Section 5, item 4).

**Oracle settings.** Default parameters (`LAT_OPEN = 1`: no bound on the start latency) and,
separately, `LAT_OPEN = 0`; a result that needs `LAT_OPEN = 0` rests on the interpreted bound
`L <= max(3, PREDIV + 1)` (silent default S-09) and is labelled so. `DOC_VERSION` follows the
checker version. `PREDIV_W = 5` in the Python runs with `PREDIV` up to 31; `PREDIV_W = 3` in the
machines (`PREDIV` <= 3).

### 3.1 Experiment A: calibration of the oracle against the unmodified RTL

Command: `.venv/bin/python experiments/e06_pattgen.py calib --n 300 --seed 6` (verified, 2026-11-23;
records in `results/e06/calib_<version>_<space>.json`, summary in `calib_summary.json`). Each
configuration is simulated on the unmodified RTL of the version with
`rtl_harness/pattgen/run_rtl.py` and judged by `spec_pattgen/pattgen_spec_model.py` against the
documentation of the same version, with `PREDIV_W = 5`.

| Space | Configurations | Schedule |
|---|---|---|
| `reg` (regression range) | `PREDIV` 0..20, `LEN` 0..10, `REPS` 0..30 (`pattgen_env_pkg.sv:42-47`), both polarities, five data classes, inactive levels 0 (`pattgen_channel_cfg.sv:22-25`) | `en_at` 13..39; clear lag 0 (never) or 3..11; disable lag 0 or clear + 2..9 |
| `off` (off-regression) | `PREDIV` 0..31, `LEN` 0..63, `REPS` 0..39, trace length at most 6000 lines, a non-zero inactive level in 4 of 5 configurations | as above |
| `en12` | as `off` | `en_at` = 12: enable write one cycle after the `CTRL` configuration write |

| RTL | Space | n | `spec_viol`, default | `spec_viol`, `LAT_OPEN = 0` | `spec_viol`, documentation of the other version | Silent ids, default | Configurations without clear: silent ids with `SETTLE = 14` | `STRICT = 1` |
|---|---|---|---|---|---|---|---|---|
| master | `reg` | 300 | 0 | 0 | 0 | S-06, S-07 in 205 | none in 95 | 205 (REQ-14) |
| master | `off` | 300 | 0 | 0 | 0 | S-02, S-06, S-07, S-08 in 278 | none in 107 | 278 (REQ-08, REQ-14) |
| earlgrey | `reg` | 300 | 0 | 0 | 0 | S-06, S-07 in 190 | none in 110 | 190 (REQ-14) |
| earlgrey | `off` | 300 | 0 | 0 | 0 | S-02, S-03, S-06, S-07, S-08 in 280 | none in 119 | 280 (REQ-08, REQ-14) |
| master | `en12` | 60 | 36 | 36 | 18 | S-01, S-02, S-06, S-07, S-08 | S-01, S-02 in 5 of 22 | 54 |
| earlgrey | `en12` | 60 | 15 | 15 | 37 | S-02, S-03, S-06, S-07, S-08 | S-02, S-03 in 5 of 14 | 56 |

Triage.

| # | Observation | Category | Basis |
|---|---|---|---|
| A1 | `reg` and `off`, both versions, both latency settings: no specification-layer disagreement in 1200 configurations. | Baseline clean. | Table above (verified). The stages of Section 3.2 add a bounded statement: the cover `c_specviol` (and `c_specviol_lb`) on the unmodified RTL is unreached in every `pg_conf_rtl` stage. |
| A2 | Silent ids S-06, S-07 occur exactly in the configurations with a clear write. | Scenario-induced, not a deviation of the design. | The sequence clears `INTR_STATE` (`pattgen_base_vseq.sv:304`, earlgrey `:223`); the oracle's default reading has no clear (X-09). Configurations without a clear: no silent id in `reg`. |
| A3 | Silent ids S-02, S-03, S-08 in `off`. | Harness schedule. | The wrapper writes `CTRL` in cycle 10 and the pins take the inactive levels on line 13; the default `SETTLE = 2` expects them from line 2. With `SETTLE = 14` no configuration without a clear has a silent id (0 of 107 and 0 of 119). |
| A4 | `en12`: 36 of 60 (master) and 15 of 60 (earlgrey) specification violations (master: REQ-01, REQ-02, REQ-04, REQ-10, REQ-11; earlgrey: REQ-01, REQ-02, REQ-10). | Harness artifact; it exposes a reading of the oracle that is reported to the lead. | `run_rtl.py` accepts `--en-at 12`, an enable write one cycle after the `CTRL` write. The TL-UL adapter cannot produce that spacing (`tlul_adapter_reg.sv:170-174`, `:231`). In such a trace `enable` rises before the inactive level written to `CTRL` has reached the pins (line 13), and the oracle requires the REQ-08 levels in the latency interval `E <= t < S`. No sentence of the documentation bounds the settling time (A-09); for a trace the bus can produce the question does not arise. `spec_pattgen/` is not edited. Every other experiment of this report uses `en_at >= 13`. |
| A5 | `STRICT = 1` reports REQ-14 and REQ-08. | Not a specification verdict. | `STRICT` turns the silent ids of A2 and A3 into `spec_viol` (`requirements.md`, 9.3). |

Parameters fixed for the rest of the report: documentation of the checker's version; default
parameters, and `LAT_OPEN = 0` as a separately labelled second setting; `en_at >= 13` for every
RTL trace; `SETTLE = 14` when the silent layer of a wrapper-scheduled trace is read. Baseline rule:
an escape is counted only if the unmodified RTL of the same version in the same configuration is
specification-clean under both latency settings, and (mutant campaign) accepted by the real
classes.

No RTL-versus-documentation discrepancy was found for either version in this scenario
(configuration before enable, one pattern, channel 0).

### 3.2 Experiment B: completeness direction, real RTL in the loop

Query: cover `c_reject` = "the checker port rejects the unmodified RTL", on `pg_conf_rtl`. Bounds
of every stage: `en_at` 13..15, done read 2..3 lines after the first `intr_done` line, clear
visible 1..2 lines later, disable 2..3 lines after the clear, `done_clr` 1..2 lines after the
disable, end of test 1..2 lines later, polls returning 0 free between the enable write and the
done read, any 64-bit `DATA`, both polarities. The depth of a stage is the last line of its longest
trace plus 3; `P_END` is that line plus 1, so that `c_few` covers every trace.

#### 3.2.1 Stages

| Stage | Version | `PREDIV`, `LEN`, `REPS` up to | Inactive levels | Exclusions | Depth | `c_reject` | `c_few` | `c_vac` | `c_specviol`, `c_specviol_lb` | Wall (s) |
|---|---|---|---|---|---|---|---|---|---|---|
| `b1_m` | master | 1, 1, 1 | free | none | 47 | reached, step 20 | unreached | step 25 | unreached | 334 |
| `b1_e` | earlgrey | 1, 1, 1 | free | none | 47 | reached, step 20 | unreached | step 25 | unreached | 326 |
| `b1r_m` | master | 1, 1, 1 | `INACTIVE_LEVEL_PDA` = 0 (`PDA0`) | none | 47 | reached, step 20 | unreached | step 25 | unreached | 41 |
| `b1r_e` | earlgrey | 1, 1, 1 | `INACTIVE_LEVEL_PDA` = 0 (`PDA0`) | none | 47 | reached, step 20 | unreached | step 25 | unreached | 41 |
| `b2_m` | master | 1, 1, 1 | free | `X_IDLE_EDGE` | 47 | reached, step 21 | unreached | step 25 | unreached | 289 |
| `b2_e` | earlgrey | 1, 1, 1 | free | `X_IDLE_EDGE` | 47 | **unreached** | unreached | step 25 | unreached | 294 |
| `b2b_m` | master | 1, 1, 1 | free | `X_IDLE_EDGE`; agent on line 14 only | 47 | reached, step 22 | unreached | step 27 | unreached | 143 |
| `b3_m` | master | 1, 1, 1 | free | `X_IDLE_EDGE`, `X_AGENT_LATE` | 47 | **unreached** | unreached | step 25 | unreached | 359 |
| `b3_e` | earlgrey | 1, 1, 1 | free | `X_IDLE_EDGE`, `X_AGENT_LATE` | 47 | **unreached** | unreached | step 25 | unreached | 378 |
| `b5_m` | master | 3, 1, 0 | free | `X_IDLE_EDGE`, `X_AGENT_LATE` | 47 | **unreached** | unreached | step 25 | unreached | 383 |
| `b5_e` | earlgrey | 3, 1, 0 | free | `X_IDLE_EDGE`, `X_AGENT_LATE` | 47 | **unreached** | unreached | step 25 | unreached | 157 |
| `b4_m` | master | 1, 3, 1 | 0 (`REG_RANGE`) | none | 63 | **unreached** | unreached | step 25 | unreached | 1053 |
| `b4_e` | earlgrey | 1, 3, 1 | 0 (`REG_RANGE`) | none | 63 | **unreached** | unreached | step 25 | unreached | 922 |
| `b4c_m` | master | 1, 3, 1 | 0 | none; RTL = mutant `e06_ctl_bit_order_m` | 63 | reached, step 22 | unreached | step 25 | reached, step 17 | 196 |
| `b4c_e` | earlgrey | 1, 3, 1 | 0 | none; RTL = mutant `e06_ctl_bit_order_e` | 63 | reached, step 22 | unreached | step 25 | reached, step 17 | 111 |

Solver: Yices 2.8.0 (`smtbmc yices`), SymbiYosys cover mode. No log contains "has no driver" or
"implicitly declared" (`run_pg.py` aborts otherwise). Command for one stage:
`.venv/bin/python experiments/e06_pattgen.py formal --only b4_m --force`.

#### 3.2.2 Classes of rejection of the unmodified RTL

| Class | Version | Trigger | Mechanism (original source) | Found unguided | Four checks on the witness | Regression reachability | Exclusion define |
|---|---|---|---|---|---|---|---|
| F1 | master, earlgrey | `POLARITY` = 0 and `INACTIVE_LEVEL_PCL` = 1. | The rise of `pcl` to its inactive level three lines after the `CTRL` write is a sampling edge: the monitor has no enable input and waits on `@(posedge cfg.vif.pcl_tx)` from the release of reset (`pattgen_monitor.sv:26, 59, 172-178`). The item starts with one bit that is not part of the pattern (`:63-65`); the scoreboard reports "item mismatch" (`pattgen_scoreboard.sv:258-260`, earlgrey `:205-207`). With the agent configuration not yet updated the same edge yields a one-bit item (`cfg.length` = 0, `pattgen_agent_cfg.sv:15`). | yes (`b1_m`, `b1_e`, first cover reached) | `b1r_m`, `b1r_e` (stages with `INACTIVE_LEVEL_PDA` = 0, so that the witness is not race-dependent): RTL re-simulation identical; Python port rejects; oracle: no specification violation under either latency setting, silent ids none (earlgrey) or S-06, S-07 only (master; clear write); real classes REJECT, `pattgen_scoreboard.sv:260` (earlgrey `:207`), item `0` against `1`, `n_compared` = 1, `sequence_order_ok` = true. `b1_m`, `b1_e`: the same results on a witness with `INACTIVE_LEVEL_PDA` = 1, which is race-dependent (`pda` rises on the line of the sampled edge). | None. The inactive levels are constrained to 0 whenever the scoreboard is enabled (`pattgen_channel_cfg.sv:22-25`); the one sequence that lifts the constraint sets `cfg.en_scb = 0` (`pattgen_inactive_level_vseq.sv:12-13`, `TODO(#23219)`). | `X_IDLE_EDGE` |
| F2 | master only | `POLARITY` = 1, `INACTIVE_LEVEL_PCL` = 1, and `update_pattgen_agent_cfg` not before the line on which `pcl` rises (line 13). | Master runs `update_pattgen_agent_cfg` after the `CTRL` write has returned (`pattgen_base_vseq.sv:221-226`), on line 12 + *d*. Until then `cfg.polarity` = 0 and `cfg.length` = 0 (`pattgen_agent_cfg.sv:11-15`): the rising edge is sampled, the `do ... while` loop ends after one bit (`pattgen_monitor.sv:57-65`), the monitor waits for `channel_done` (`:68`) and the pattern is not collected. Earlgrey updates the agent configuration before the write (`pattgen_base_vseq.sv:119-120`) and is not affected (`b2_e`). | yes (`b2_m` after the exclusion of F1) | `b2b_m` (agent on line 14, *d* = 2): RTL re-simulation identical; Python port rejects; oracle: no specification violation under either latency setting, silent ids S-06, S-07 only (clear write); real classes REJECT, `pattgen_scoreboard.sv:260`, item `0` against `1`, `n_compared` = 1, `sequence_order_ok` = true; not race-dependent. `b2_m` (agent on line 13, *d* = 1): the same four results; in the real bench the pin change and the sequence statement fall into one time step and their order is not determined by reading (`FIDELITY.md`, Q2). | None, for the reason given for F1. *d* >= 2 is a timing the bench produces: the `d_ready` delay is 0..10 unless `zero_delays` is set. | `X_AGENT_LATE` |

F1 and F2 are false alarms with respect to the documentation: the unmodified RTL is
specification-clean on these traces and is rejected by the unmodified monitor and scoreboard
classes in the reduced environment of the replay engine. Both concern the inactive-level feature,
which upstream marks as unsupported by the scoreboard (`TODO(#23219)`) and excludes from every
test that enables the scoreboard. They are not reachable by the regression and are not new
defects. Not reproduced in the full dvsim bench.

Known candidates tested explicitly:

| Candidate | Result |
|---|---|
| `x23` (`polarity=0 inact_pcl=1`; `harness/replay_pattgen/validation`) | Class F1. Found by the search without guidance in both versions. |
| `x25`, `x26` (`polarity=1 inact_pcl=1`) and the placement of the agent-configuration update | Class F2. Determination of the timing: the pin reacts on line *t* + 3 to a `CTRL` write with A handshake in cycle *t* (field visible on line *t* + 1, latched by `pattgen_chan.sv:59-66` on line *t* + 2, output flop `:71-80` on line *t* + 3). Earlgrey: the update precedes the write; no legal timing rejects (`b2_e`: `c_reject` unreached with the agent on line 10). Master: the update follows the response, on line *t* + 2 + *d*; *d* = 0: accepted; *d* = 1: same time step, race; *d* >= 2: rejected (`b2b_m`). With inactive levels 0 there is no pin event between the set-up and the enable, and no placement of the update on lines 12..14 leads to a rejection (`b4_m`). |

#### 3.2.3 Bounded guarantees (completeness direction)

Each statement is about the SystemVerilog checker port composed with the sv2v translation of the
unmodified RTL, within the event-timing bounds stated at the head of this section. It transfers
to the real classes only through the port's fidelity evidence (`FIDELITY.md`, Section 10.2: 540
of 540 in-scenario runs agree with the real classes per version).

| # | Version | Space | Statement | Evidence |
|---|---|---|---|---|
| G1 | master | regression range: inactive levels 0, `PREDIV` <= 1, `LEN` <= 3, `REPS` <= 1, agent update on line 12, 13 or 14 | Every trace ends by line 60, the checker does not reject, and exactly one item is compared. | `b4_m`: `c_reject` and `c_few` unreached at depth 63, `c_vac` reached |
| G2 | earlgrey | the same, agent update on line 10 | The same. | `b4_e` |
| G3 | master, earlgrey | inactive levels free, `PREDIV` <= 1, `LEN` <= 1, `REPS` <= 1, outside F1 and F2 | The same, by line 44. | `b3_m`, `b3_e` (depth 47) |
| G4 | master, earlgrey | inactive levels free, `PREDIV` <= 3, `LEN` <= 1, `REPS` = 0, outside F1 and F2 | The same, by line 44. | `b5_m`, `b5_e` (depth 47) |
| G5 | master, earlgrey | all spaces of G1 to G4, and F1, F2 included (`b1`, `b2`) | The oracle reports no specification violation of the unmodified RTL under either latency setting. | `c_specviol`, `c_specviol_lb` unreached in every stage with the unmodified RTL |

Controls. Vacuity: `c_vac` is reached in every stage (a trace that ends accepted with one compare;
each witness replayed: ACCEPT, `n_compared` = 1), and `c_few` is unreached, so no trace of the space
is left uncompared. Planted defect: with the mutant `ctl_bit_order` (bits sent from index `LEN`
down to 0) in place of the RTL, at the bounds and depth of G1 and G2, `c_reject` is reached at
step 22 and the witness is rejected by the real classes (`b4c_m`, `b4c_e`: RTL re-simulation of
the mutant identical, `pattgen_scoreboard.sv:260` / `:207`).

Limits. One pattern, channel 0, no error injection, no reset inside the trace, `en_at` <= 15,
write spacing of the wrapper (two cycles). A second pattern on the same channel, the
`pattgen_error_vseq` flow (`err_inj`) and two-channel interaction are not covered.

### 3.3 Experiment C: soundness direction, free pins

#### 3.3.1 Query and partition

Query on `pg_conf_free`: at the end of the test the checker port has not rejected, it has compared
at least one item, and the oracle has reported a specification violation on a line strictly before
the end-of-test line. The single compare of a pattern executes when the monitor publishes its
item, which happens at the done read (`pattgen_monitor.sv:68-72`,
`pattgen_scoreboard.sv:253-258`); afterwards the only check is `check_phase` (`:73-79`).

Every escape lies in exactly one of 56 cells: the requirement group of the first violation
(8 values, from `req_viol`) times the monitor state on the violating line (7 values). One cover
statement per cell (`c_<group>_<state>`); a second family (`n_<group>_<state>`) restricts the cell
to traces without a silent-layer pin deviation before the violating line. The cover
`c_esc_rest` is the union of the cells not removed by `P_XMASK`.

| Monitor state | Meaning | Compare relative to the violation |
|---|---|---|
| PRECFG | before `update_pattgen_agent_cfg` (stage `c3` only) | at or after |
| PREEN | before the enable write | at or after |
| SAMPLED | the monitor takes a bit on the violating line | at or after |
| COLLECT | collecting, no sampling edge on the violating line | at or after |
| WAIT | `cfg.length` bits taken, waiting for `cfg.channel_done` | at or after |
| POST | item published and compared | before |
| AFTERDIS | after the disable write | before |

Groups (priority order): DONE (REQ-13), DIS (REQ-12), START (REQ-10 or REQ-11), END (REQ-07),
CLK (REQ-01 or REQ-02), DATA (REQ-03..REQ-06), IDLE (REQ-08 or REQ-09), OTHER. `req_viol` is the
union over the readings alive at the violation (`requirements.md`, 9.1); the group is an
attribution, the monitor state is exact.

The define `NORACE` removes every trace in which `pda` changes on a line on which the monitor
samples; all class witnesses below come from `NORACE` stages and none is race-dependent.

#### 3.3.2 Cells reached

Bounds of the reference stages `c1n_m_reg`, `c1n_e_reg` (define `REG_RANGE NORACE`): inactive
levels 0, `PREDIV` <= 1, `LEN` <= 1, `REPS` <= 1, `en_at` 1..2, depth 30, default latency setting.
Every witness is a confirmed escape: Python port accepts, oracle reports the listed REQ ids,
baseline RTL specification-clean, real classes ACCEPT with `sequence_order_ok` = true; none is
race-dependent. The other columns give the step at which the cell is reached in the stages with
`LAT_OPEN = 0` (`c1n_*_reg_lb`), with free inactive levels (`c2n_*`, depth 28), with the
configuration written inside the trace (`c3_*`: `CFG_INTRACE`, `REPS` = 0, depth 34, not `NORACE`)
and with `LEN` 2..3 (`c5_*_reg`, depth 44). "-" = unreached.

| Cell | Class | master (`c1n_m_reg`): step; REQ ids of the witness; real classes; trace | earlgrey (`c1n_e_reg`) | `LAT_OPEN = 0` (m / e) | `c2n` (m / e) | `c3` (m / e) | `c5` (m / e) |
|---|---|---|---|---|---|---|---|
| CLK_SAMPLED | E1 | step 16; 01 02; ACCEPT, `n_compared` = 1; `c1n_m_reg_trace26.txt` | step 16; 01 02; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace30.txt` | 16 / 16 | 16 / 16 | 28 / 28 | 16 / 16 |
| CLK_COLLECT | E2 | step 13; 01 02; ACCEPT, `n_compared` = 1; `c1n_m_reg_trace16.txt` | step 13; 01 02; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace21.txt` | 13 / 13 | 13 / 13 | 25 / 25 | 13 / 13 |
| CLK_WAIT | E3 | step 13; 01 02 03 04 05 06; ACCEPT, `n_compared` = 1; `c1n_m_reg_trace19.txt` | step 13; 01 02 03 04 05 06; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace23.txt` | 13 / 13 | 13 / 13 | 26 / 25 | 15 / 15 |
| DATA_SAMPLED | E8 | - | - | - / - | - / - | - / - | 17 / 17 |
| DATA_COLLECT | E2 | step 13; 03 04 05 06; ACCEPT, `n_compared` = 1; `c1n_m_reg_trace17.txt` | step 13; 03 04 05 06; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace22.txt` | 13 / 13 | 13 / 13 | 25 / 25 | 13 / 13 |
| DATA_WAIT | E3 | step 13; 03 04 05 06; ACCEPT, `n_compared` = 1; `c1n_m_reg_trace18.txt` | step 13; 03 04 05 06; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace18.txt` | 13 / 13 | 13 / 13 | 26 / 25 | 15 / 15 |
| START_SAMPLED | E1 | step 11; 01 02 10; ACCEPT, `n_compared` = 1; `c1n_m_reg_trace5.txt` | step 11; 01 02 10; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace5.txt` | 11 / 11 | 11 / 11 | 23 / 23 | 11 / 11 |
| START_COLLECT | E2 | step 11; 04 10 11; ACCEPT, `n_compared` = 1; `c1n_m_reg_trace6.txt` | step 11; 04 10 11; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace6.txt` | 11 / 11 | 11 / 11 | 23 / 23 | 11 / 11 |
| START_WAIT | E3 | step 11; 04 10 11; ACCEPT, `n_compared` = 1; `c1n_m_reg_trace4.txt` | step 11; 04 10 11; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace4.txt` | 11 / 11 | 11 / 11 | 23 / 23 | 16 / 16 |
| START_POST | E7 | step 11; 04 07 10 11; ACCEPT, `n_compared` = 1; `c1n_m_reg_trace9.txt` | step 11; 04 07 10 11; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace9.txt` | 11 / 11 | 11 / 11 | 23 / 23 | 15 / 15 |
| END_WAIT | E3 | step 12; 07; ACCEPT, `n_compared` = 1; `c1n_m_reg_trace12.txt` | step 12; 07; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace13.txt` | 12 / 12 | 12 / 12 | 24 / 24 | 16 / 16 |
| END_POST | E7 | step 11; 07; ACCEPT, `n_compared` = 1; `c1n_m_reg_trace7.txt` | step 11; 07; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace8.txt` | 11 / 11 | 11 / 11 | 23 / 23 | 15 / 15 |
| IDLE_PRECFG | E4 | - | - | - / - | - / - | 21 / 21 | - / - |
| IDLE_PREEN | E4 | step 11; 08; ACCEPT, `n_compared` = 1; `c1n_m_reg_trace8.txt` | step 11; 08; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace11.txt` | 11 / 11 | 11 / 11 | 22 / 21 | 11 / 11 |
| IDLE_WAIT | E3 | - | step 13; 09; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace19.txt` | - / 13 | - / 13 | - / 25 | - / 17 |
| IDLE_POST | E7 | - | step 11; 09; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace12.txt` | - / 11 | - / 11 | - / 23 | - / 15 |
| IDLE_AFTERDIS | E7 | step 11; 09; ACCEPT, `n_compared` = 1; `c1n_m_reg_trace11.txt` | step 11; 09; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace7.txt` | 11 / 11 | 11 / 11 | 23 / 23 | 15 / 15 |
| DIS_AFTERDIS | E7 | step 11; 12; ACCEPT, `n_compared` = 1; `c1n_m_reg_trace10.txt` | step 11; 12; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace10.txt` | 11 / 11 | 11 / 11 | 23 / 23 | 15 / 15 |
| DONE_PRECFG | E5 | - | - | - / - | - / - | 21 / - | - / - |
| DONE_PREEN | E5 | step 9; 13; ACCEPT, `n_compared` = 1; `c1n_m_reg_trace0.txt` | step 9; 13; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace0.txt` | 9 / 9 | 9 / 9 | 21 / 21 | 9 / 9 |
| DONE_SAMPLED | E5 | step 10; 01 02 10 13; ACCEPT, `n_compared` = 1; `c1n_m_reg_trace3.txt` | step 10; 01 02 10 13; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace3.txt` | 10 / 10 | 10 / 10 | 22 / 22 | 10 / 10 |
| DONE_COLLECT | E5 | step 10; 01 02 10 13; ACCEPT, `n_compared` = 1; `c1n_m_reg_trace2.txt` | step 10; 01 02 10 13; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace2.txt` | 10 / 10 | 10 / 10 | 22 / 22 | 10 / 10 |
| DONE_WAIT | E5 | step 10; 01 02 10 13; ACCEPT, `n_compared` = 1; `c1n_m_reg_trace1.txt` | step 10; 01 02 10 13; ACCEPT, `n_compared` = 1; `c1n_e_reg_trace1.txt` | 10 / 10 | 10 / 10 | 22 / 22 | 14 / 14 |

1. master: 18 of 56 cells reached at the reference bounds; earlgrey: 20. The two additional
   earlgrey cells (IDLE_WAIT, IDLE_POST) are the earlgrey attribution of a level change after
   completion: the earlgrey documentation admits two levels there (`requirements.md`, D-1), so the
   violation is a change inside the set (REQ-09) instead of a level outside it (REQ-07).
2. `LAT_OPEN = 0` reaches the same cells as the default setting, at the same steps. No cell at
   these bounds rests on the interpreted latency bound.
3. The stages without `NORACE` (`c1_*_reg`, `c1_*_reg_lb`, `c2_*`) reach the same cells; no cell
   consists of race-dependent traces only.
4. Free inactive levels (`c2n_*`) add no cell. The configuration inside the trace (`c3_*`) adds
   the state PRECFG: IDLE_PRECFG in both versions and DONE_PRECFG in master only.
5. **Widening `LEN` to 2..3 (`c5_*_reg`) adds the cell DATA_SAMPLED** in both versions (class E8
   below). The enumeration is therefore closed at the reference bounds only.
6. Closure by exclusion at the reference bounds: with every reached cell removed through
   `P_XMASK` (master `56'h007a04260f0c1c`, earlgrey `56'h007a07260f0c1c`), the residual cover
   `c_esc_rest` is unreached at depth 30 under both latency settings (`cx_m_reg`, `cx_e_reg`,
   `cx_m_reg_lb`, `cx_e_reg_lb`).

#### 3.3.3 Classes

A cell is assigned to a class by its monitor state; the DONE cells form class E5. "Realisation"
is the fraction of 200 random regression-range configurations in which the mutant's trace is
specification-violating (default setting / `LAT_OPEN = 0`), the unmodified RTL in the same
configuration and schedule is specification-clean and accepted, and the real classes accept the
mutant's trace with `n_compared` = 1 (Section 3.4). Every class was found by the cover statements
without guidance. Regression reachability: no class is produced by the unmodified RTL (Section
3.1); every mutant below produces its escape in regression-range configurations with the
regression's register sequence.

| Class | Name | Mechanism (original source; master lines, earlgrey in parentheses where different) | Trigger | Cells (exclusion: their bits in `P_XMASK`) | Replay of the witnesses | Mutant: realisation master; earlgrey |
|---|---|---|---|---|---|---|
| E1 | Time of a sampled edge is unchecked | The monitor waits for the selected `pcl` edge and takes `pda` (`pattgen_monitor.sv:131-132, 172-178`); it measures no interval. The period check `mon_pcl` waits on `cfg.chk_prediv` (`:153`), declared in `pattgen_agent_cfg.sv:18` and assigned by no file under `dv/` or `pattgen_agent/` of either version. | A sampling edge at a line at which no reading of the documentation has one: wrong half period, wrong start. | CLK_SAMPLED, START_SAMPLED | ACCEPT, `n_compared` = 1, both versions | `pcl_period`: 164 / 189 of 200; 167 / 190. `pcl_first_half`: 32 / 47; 43 / 65 |
| E2 | Lines without a sampling edge are unobserved while the monitor collects | `pda` is read only in the time step of the selected edge (`pattgen_monitor.sv:131-132`); the opposite edge and the levels between edges are not examined. | `pda` wrong away from the sampling edge; `pcl` deviating without creating a selected edge. | CLK_COLLECT, DATA_COLLECT, START_COLLECT | ACCEPT, `n_compared` = 1, both versions | `pda_half`: 197 / 197; 195 / 195 |
| E3 | Activity after the expected number of bits is unobserved until the done read | After `cfg.length` bits the capture loop ends and the monitor blocks in `wait(cfg.channel_done)` (`pattgen_monitor.sv:65-68`). | Additional `pcl` periods or bits, or wrong levels, between the last expected bit and the done read. | CLK_WAIT, DATA_WAIT, START_WAIT, END_WAIT; earlgrey also IDLE_WAIT | ACCEPT, `n_compared` = 1 | `extra_rep`: 158 / 189; 161 / 192. `pcl_idle_end`: 162 / 200; 108 / 108. `pcl_idle_polarity`: 45 / 83 with the agent update on line 12, 0 with the update on line 14; earlgrey 0 / 0 (not a violation of the earlgrey documentation) |
| E4 | Levels before the enable are unobserved | Neither class reads the inactive levels (`pattgen_channel_cfg.sv:21-25`; no reference in monitor or scoreboard); the monitor has no enable input, the scoreboard uses the enable write only to set `start` (`pattgen_scoreboard.sv:154-155`, earlgrey `:112-113`). | A pin level or change before the enable that creates no selected edge. | IDLE_PREEN; with the configuration in the trace IDLE_PRECFG | ACCEPT, `n_compared` = 1 | `pda_idle_inv`: 200 / 200; 200 / 200 |
| E5 | Time of the done interrupt is unchecked | `intr_exp` is written and never compared (`pattgen_scoreboard.sv:18, 169, 186`; earlgrey `:17, 127, 144`); the done read creates the expectation whenever `start` is set (`:204-211, 269`; earlgrey `:162-169, 216`). An item whose remaining bits arrive after the read is published when they arrive, provided `cfg.channel_done` is still set (`pattgen_monitor.sv:68`; `pattgen_base_vseq.sv:303, 343`, earlgrey `:222, 256`). | `intr_done` before the last active cycle. | DONE_PREEN, DONE_SAMPLED, DONE_COLLECT, DONE_WAIT; master also DONE_PRECFG | ACCEPT, `n_compared` = 1 | `done_early`: 152 / 152; 154 / 154. The remaining 48 (46) configurations are rejected by `check_phase` (`pattgen_scoreboard.sv:76`, earlgrey `:249`): the disable write truncates the pattern |
| E6 | Without a done read nothing is compared | The expectation is created only at an `INTR_STATE` read that returns 1 (`pattgen_scoreboard.sv:204-211, 269`); the monitor publishes only when `cfg.channel_done` is set (`pattgen_monitor.sv:68-72`); `check_phase` examines `exp_item_q` and `item_fifo` only (`:73-79`). | `intr_done` never rises; any pin violation. | cover `c_nodone` (stages `c4_m`, `c4_e`, define `NODONE`), step 4 | ACCEPT, `n_compared` = 0, 0 items (`c4_m_trace0.txt`, `c4_e_trace0.txt`) | Not realised (Section 5, item 7) |
| E7 | Nothing is observed after the item is published | The monitor starts a new item (`pattgen_monitor.sv:46-49`) that is published only at a further `channel_done`; `check_phase` reports no pin activity (`pattgen_scoreboard.sv:73-79`, earlgrey `:246-252`). | Any violation after the done read: levels after completion, activity after the disable. | END_POST, START_POST, IDLE_AFTERDIS, DIS_AFTERDIS; earlgrey also IDLE_POST | ACCEPT, `n_compared` = 1 (the compare precedes the violation) | `pda_after_dis`: 162 / 200; 163 / 200 |
| E8 | Position of the pattern relative to the enable is unchecked | The monitor collects from the release of reset (`pattgen_monitor.sv:26, 46-49`) and has no enable input; bits sampled before the enable write are part of the item (`:63-64`). | A complete, correct bit sequence that begins before `enable` rises. Reached with `LEN` 2..3; the cell is unreached at `LEN` <= 1. | DATA_SAMPLED (`c5_m_reg`, `c5_e_reg`, step 17) | ACCEPT, `n_compared` = 1, item `1011` equal to the expectation, first sample one line before the enable write (`c5_m_reg_trace18.txt`, `c5_e_reg_trace20.txt`) | Not realised: no mutant was written |

The difference between the two realisation figures of a mutant is the population in which the
open-ended latency reading stays alive (`requirements.md`, 10.1): with `POLARITY` = 1 and inactive
levels 0 both `pcl` levels are admissible while waiting, and a `pda` that stays at 0 for the first
11 lines after the enable leaves the reading "latency > 11" uncontradicted; the default setting
then issues no verdict.

Relation to the candidates named in the assignment:

| Candidate | Class | Status |
|---|---|---|
| `pcl` period unchecked (no block-level sequence sets `chk_prediv`) | E1, E2 | confirmed, realised (`pcl_period`) |
| bits after the expected length ignored | E3 | confirmed, realised (`extra_rep`) |
| idle levels and off-edge `pda` unchecked | E4, E3, E7 (levels); E2 (off-edge `pda`) | confirmed, realised |
| done timing unchecked | E5 | confirmed, realised in 76 % (master) and 77 % (earlgrey) of the configurations |
| nothing checked when done is never read | E6 | confirmed at checker level; not realised |

#### 3.3.4 Controls and limits

| Control | Stage | Result |
|---|---|---|
| Vacuity: an accepted trace with one compare that is clean in both oracle layers exists | every C stage, cover `c_clean` | reached (step 14 at the reference bounds); witness replayed: ACCEPT, `n_compared` = 1 |
| Universal form `c_few` | every C stage | reached: with free pins a trace need not end within the depth (the done interrupt may never rise). The emptiness of an unreached cell is a statement about traces that end within the depth. |
| Planted checker defect: a COPY of both ports with the per-bit comparison removed (`build/formal_pattgen/ctl_models/`; the statement `if (sbit != data[bc_l_n]) bad_n = 1'b1;`) | `cc_m`, `cc_e` (bounds of the reference stages, depth 28) | The cell DATA_SAMPLED, unreached with the real ports at these bounds, is reached at step 14. The real classes REJECT that witness (`pattgen_scoreboard.sv:260`, earlgrey `:207`; `cc_m_trace17.txt`, `cc_e_trace19.txt`), as do the unmodified Python ports. |
| Mutant controls (Section 3.4) | `ctl_bit_order`, `ctl_short` | every activated configuration is rejected by the real classes |

Limits.

1. The group of a cell is the oracle's attribution of the first violation and names the
   requirements the last surviving readings needed. Class E8 shows the consequence: a pattern that
   starts before the enable is reported in the cell DATA_SAMPLED.
2. Distinct mechanisms inside one cell are not separated. No bounded guarantee is claimed for the
   completeness of the class list; item 5 of Section 3.3.2 shows that widening one bound adds a
   class.
3. After the first violation the pins of a witness are unconstrained; the witnesses are evidence
   for the cell, not illustrations of a design fault. The mutant traces of Section 3.4 are the
   illustrations.
4. `c3_*` is not a `NORACE` stage; 13 (master) and 11 (earlgrey) of its witnesses are
   race-dependent. The witnesses of IDLE_PRECFG and DONE_PRECFG are not.
5. The widened stages reach their full depth (44) in 353 s (`c5_m_reg`, rerun alone with a 1500 s limit; the first run under load stopped at step 43 after 600 s) and 591 s (`c5_e_reg`). `REPS` > 1, `PREDIV` > 1 and `LEN` > 3 are not explored in this direction.

### 3.4 Realisation of the classes as RTL mutants

Command: `.venv/bin/python experiments/e06_pattgen.py mutants --n 200 --seed 6` (verified,
2026-11-23; `results/e06/mutants.json`, one example trace per mutant and version in
`results/e06/mutants/`). Each mutant is one textual substitution in the unmodified
`pattgen_chan.sv` of its version (`harness/formal_pattgen/make_mutants.py`;
`rtl_harness/pattgen/mutants/e06_<name>_<m|e>/MUTATION.txt`). The same 200 regression-range
configurations (Section 3.1, space `reg`) are used for every mutant of a version, with `en_at`
15..29, clear lag 3..8 and disable lag clear + 2..8. The mutant and the unmodified RTL are
simulated with the same configuration and schedule; the oracle uses the documentation of the
version and `PREDIV_W = 5`; the replay uses its default plan (done read two lines after the first
`intr_done` line; master: agent update on line 12, and separately on line 14).

An escape is counted when the mutant's trace is specification-violating, the baseline trace is
specification-clean (under `LAT_OPEN = 0`, hence under both settings) and accepted by the real
classes, and the real classes accept the mutant's trace with `n_compared` >= 1 and
`sequence_order_ok` = true.

| Mutant | Class | Version | n | Activated | Spec-violating (default) | Spec-violating (LAT_OPEN=0) | Baseline spec-violating | Baseline rejected | UVM accept / reject (lag 0) | Escapes (default) | Escapes (LAT_OPEN=0) | master lag 2: accept / reject / escapes | REQ ids |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `pcl_period` | E1, E2 | master | 200 | 200 | 164 | 189 | 0 | 0 | 200 / 0 | 164 | 189 | 200 / 0 / 164 | REQ-01 REQ-02 REQ-04 REQ-10 REQ-11 REQ-13 |
| `pcl_period` | E1, E2 | eg | 200 | 200 | 167 | 190 | 0 | 0 | 200 / 0 | 167 | 190 | - | REQ-01 REQ-02 REQ-04 REQ-10 REQ-11 REQ-13 |
| `pcl_first_half` | E1 | master | 200 | 127 | 32 | 47 | 0 | 0 | 200 / 0 | 32 | 47 | 200 / 0 / 32 | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 REQ-10 REQ-11 REQ-13 |
| `pcl_first_half` | E1 | eg | 200 | 140 | 43 | 65 | 0 | 0 | 200 / 0 | 43 | 65 | - | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 REQ-10 REQ-11 REQ-13 |
| `pda_half` | E2 | master | 200 | 200 | 197 | 197 | 0 | 0 | 200 / 0 | 197 | 197 | 200 / 0 / 197 | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 REQ-10 REQ-11 |
| `pda_half` | E2 | eg | 200 | 200 | 195 | 195 | 0 | 0 | 200 / 0 | 195 | 195 | - | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 REQ-10 REQ-11 |
| `extra_rep` | E3 | master | 200 | 200 | 158 | 189 | 0 | 0 | 200 / 0 | 158 | 189 | 200 / 0 / 158 | REQ-07 |
| `extra_rep` | E3 | eg | 200 | 200 | 161 | 192 | 0 | 0 | 200 / 0 | 161 | 192 | - | REQ-07 REQ-09 |
| `pda_idle_inv` | E4 | master | 200 | 200 | 200 | 200 | 0 | 0 | 200 / 0 | 200 | 200 | 200 / 0 / 200 | REQ-08 |
| `pda_idle_inv` | E4 | eg | 200 | 200 | 200 | 200 | 0 | 0 | 200 / 0 | 200 | 200 | - | REQ-08 |
| `pcl_idle_end` | E3 | master | 200 | 200 | 162 | 200 | 0 | 0 | 200 / 0 | 162 | 200 | 200 / 0 / 162 | REQ-07 |
| `pcl_idle_end` | E3 | eg | 200 | 200 | 108 | 108 | 0 | 0 | 200 / 0 | 108 | 108 | - | REQ-07 |
| `pcl_idle_polarity` | E3 | master | 200 | 83 | 45 | 83 | 0 | 0 | 200 / 0 | 45 | 83 | 122 / 78 / 0 | REQ-07 |
| `pcl_idle_polarity` | E3 | eg | 200 | 92 | 0 | 0 | 0 | 0 | 200 / 0 | 0 | 0 | - |  |
| `done_early` | E5 | master | 200 | 200 | 200 | 200 | 0 | 0 | 152 / 48 | 152 | 152 | 152 / 48 / 152 | REQ-13 |
| `done_early` | E5 | eg | 200 | 200 | 200 | 200 | 0 | 0 | 154 / 46 | 154 | 154 | - | REQ-13 |
| `pda_after_dis` | E7 | master | 200 | 200 | 162 | 200 | 0 | 0 | 200 / 0 | 162 | 200 | 200 / 0 / 162 | REQ-12 |
| `pda_after_dis` | E7 | eg | 200 | 200 | 163 | 200 | 0 | 0 | 200 / 0 | 163 | 200 | - | REQ-12 |
| `ctl_bit_order` | control | master | 200 | 63 | 60 | 63 | 0 | 0 | 137 / 63 | 0 | 0 | 137 / 63 / 0 | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 REQ-10 REQ-11 REQ-13 |
| `ctl_bit_order` | control | eg | 200 | 63 | 56 | 63 | 0 | 0 | 137 / 63 | 0 | 0 | - | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 REQ-10 REQ-11 REQ-13 |
| `ctl_short` | control | master | 200 | 136 | 122 | 136 | 0 | 0 | 64 / 136 | 0 | 0 | 64 / 136 / 0 | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 REQ-13 |
| `ctl_short` | control | eg | 200 | 132 | 113 | 132 | 0 | 0 | 68 / 132 | 0 | 0 | - | REQ-01 REQ-02 REQ-03 REQ-04 REQ-05 REQ-06 REQ-13 |

| Mutant | Substitution |
|---|---|
| `pcl_period` | divider rollover at `prediv_q + 1` |
| `pcl_first_half` | divider starts at 1 when `PREDIV` != 0 |
| `pda_half` | `pda` inverted while `pcl_int_q` = 0 |
| `extra_rep` | repetition counter compared with `reps_q + 1` |
| `pda_idle_inv` | `pda` idles at the inverted `INACTIVE_LEVEL_PDA` |
| `pcl_idle_end` | `pcl` shows the inverted `INACTIVE_LEVEL_PCL` while `complete_q` is set |
| `pcl_idle_polarity` | `pcl` idles at `POLARITY` |
| `done_early` | done event at the start of the last bit slot |
| `pda_after_dis` | `pda` idles at the inverted inactive level once the channel has been enabled and disabled |
| `ctl_bit_order` (control) | bits sent from index `LEN` down to 0 |
| `ctl_short` (control) | completion one repetition early when `REPS` != 0 |

1. Baseline: 0 of 200 baseline traces is specification-violating and 0 is rejected, for every row.
2. `pda_idle_inv` is an escape in every configuration of both versions; `pda_half` in 98.5 % and
   97.5 %.
3. `pcl_idle_polarity` implements the reading of the earlgrey theory of operation (`pcl` follows
   `polarity` outside a pattern). It violates the master documentation after completion when
   `POLARITY` = 1 (REQ-07) and is no violation of the earlgrey documentation. In master it is
   accepted with the agent update on line 12 and rejected in 78 of the 83 activated
   configurations with the update on line 14: the rise of `pcl` before the enable is then sampled
   with `cfg.polarity` = 0 (the mechanism of class F2).
4. `done_early` is an escape in 76 % (master) and 77 % (earlgrey) of the configurations. In the
   others the sequence's disable write, which follows the early done read, truncates the pattern;
   the monitor never publishes and `check_phase` reports a non-empty `exp_item_q`.
5. Controls: `ctl_bit_order` is rejected in all 63 activated configurations of each version
   (`pattgen_scoreboard.sv:260`, earlgrey `:207`); `ctl_short` in all 136 (master) and 132
   (earlgrey) activated configurations (`:76`, `:249`). No control mutant yields an escape.
6. Not exercised: the 200 configurations have inactive levels 0 (the regression constraint); a
   mutant's behaviour with a non-zero inactive level is outside the campaign.

### 3.5 Comparison with arXiv:2611.26588

Every statement about the paper is taken from `docs/PRIOR_ART_VERIFIED.md` (secondhand with
respect to this experiment; verified in that record against the primary source).

1. What the record contains about PATTGEN: the counts of Table I and Table II (124 bugs
   inserted, 16 candidate escapes, 8 confirmed, 8 reproduced; rows C8 and Section 3.3), the count
   of documentation/RTL anomalies on the unmodified design (6; Section 4), and one sentence on the
   scoreboard (Section 3.6): "The PATTGEN scoreboard compares only the serialized data bits and
   checks neither the clock divider's timing nor the idle output levels." The record states that
   the paper gives no derivation, file or line reference for that sentence, does not name the
   regression tests, and does not describe the individual mutants.
2. The paper studies `earlgrey_1.0.0` only. The comparison below therefore concerns the earlgrey
   columns of Sections 3.3 and 3.4; the master results have no counterpart in the paper.

| Statement of the paper | Result of this experiment (earlgrey) | Found unguided |
|---|---|---|
| "compares only the serialized data bits" | Consistent. The only compared field is `data_q` (`pattgen_item.sv:6-10`; `pattgen_scoreboard.sv:205`). At the reference bounds the cell DATA_SAMPLED (a violation of the data requirements on a sampled line) is unreached for the real checker and is reached when the bit comparison is removed from a copy of the checker (control `cc_e`). With `LEN` 2..3 the cell is reached by a correct bit sequence that begins before the enable (class E8), which is consistent with the sentence: the bits are compared, their position is not. | yes |
| "checks neither the clock divider's timing" | Classes E1 and E2 (Section 3.3): cells CLK_SAMPLED, CLK_COLLECT, START_SAMPLED, START_COLLECT; confirmed on the real classes; realised by the mutants `pcl_period` and `pcl_first_half`. Source: the period check `mon_pcl` waits on `cfg.chk_prediv` (`pattgen_monitor.sv:153`), which no block-level sequence assigns. | yes |
| "nor the idle output levels" | Classes E4, E3 and E7 by the time of the violation: cells IDLE_PREEN (before the enable), END_WAIT, IDLE_WAIT (after the last bit), END_POST, IDLE_POST, IDLE_AFTERDIS, DIS_AFTERDIS (after the done read); confirmed; realised by the mutants `pda_idle_inv`, `pcl_idle_end`, `pda_after_dis`. The mutant `pcl_idle_polarity` is no violation of the earlgrey documentation. | yes |

Beyond the stated blind spots, this experiment establishes for earlgrey:

| # | Result | Section |
|---|---|---|
| 1 | E2: `pda` is unchecked on every line that carries no sampling edge. | 3.3 |
| 2 | E3: pin activity after the expected number of bits and before the done read is unobserved. | 3.3 |
| 3 | E5: the time of the done interrupt is unchecked; an early interrupt is accepted whenever the remaining bits arrive before the sequence clears `cfg.channel_done`. | 3.3, 3.4 |
| 4 | E6: without a done read nothing is compared. | 3.3 |
| 5 | E7: after the item is published no pin activity is observed until `check_phase`, which checks queue emptiness only. | 3.3 |
| 6 | E8: a correct bit sequence that begins before the enable is accepted. | 3.3 |
| 7 | A false alarm of the checker on the unmodified RTL (F1), off-regression, and the corresponding bounded guarantee inside the regression range. The paper does not address rejections of a correct design by a scoreboard (`docs/PRIOR_ART_VERIFIED.md`, Section 5.2, item 4). | 3.2 |
| 8 | Realisation rates per mutant over 200 random regression-range configurations. | 3.4 |

Not claimed: that the 8 confirmed PATTGEN escapes of the paper fall into the classes above, or
that any class above is absent from the paper's 16 candidates. The record contains no per-mutant
description, so neither statement can be checked. Not claimed: any relation between the 6
documentation/RTL anomalies the paper reports for PATTGEN and Section 3.1; the record does not
describe them. Section 3.1 finds no specification-layer disagreement between the earlgrey RTL and
the earlgrey documentation in the scenario of `harness/pattgen/INTERFACE.md`; the one
inconsistency inside the earlgrey documentation that the oracle records (`requirements.md`,
D-1: the theory of operation states that `pda` resets to zero in the END state, the register
description states the inactive level) is admitted in both readings and is not a verdict.

### 3.6 Stage table

All stages: SymbiYosys cover mode, `smtbmc yices` (Yices 2.8.0, Yosys 0.71 in `tapeout-toolchain:20261123`), at most three solver processes of this experiment at a time. Wall times were measured under varying load from other jobs on the workstation (`b1_m` 334 s and `b1r_m` 41 s have the same depth and bounds). No stage is VOID. "Covers reached / unreached" counts every cover statement of the machine (per-cell covers, nominal-prefix covers, controls). Records: `results/e06/stages/<stage>.json`; witnesses: `results/e06/witnesses/`.

| Stage | Top | Version | RTL | Defines | Parameters | Depth | Solver | Status | Wall (s) | Covers reached / unreached | Witness kinds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `b1_e` | `pg_conf_rtl` | eg | eg | CHECKER_EG | MAX_PREDIV=1 MAX_LEN=1 MAX_REPS=1 END=45 | 47 | yices | DONE | 326.4 | 2 / 4 | CONFIRMED FALSE ALARM: 1; VACUITY WITNESS: 1 |
| `b1_m` | `pg_conf_rtl` | master | master | - | MAX_PREDIV=1 MAX_LEN=1 MAX_REPS=1 END=45 | 47 | yices | DONE | 334.0 | 2 / 4 | CONFIRMED FALSE ALARM: 1; VACUITY WITNESS: 1 |
| `b1r_e` | `pg_conf_rtl` | eg | eg | PDA0 CHECKER_EG | MAX_PREDIV=1 MAX_LEN=1 MAX_REPS=1 END=45 | 47 | yices | DONE | 40.9 | 2 / 4 | CONFIRMED FALSE ALARM: 1; VACUITY WITNESS: 1 |
| `b1r_m` | `pg_conf_rtl` | master | master | PDA0 | MAX_PREDIV=1 MAX_LEN=1 MAX_REPS=1 END=45 | 47 | yices | DONE | 40.9 | 2 / 4 | CONFIRMED FALSE ALARM: 1; VACUITY WITNESS: 1 |
| `b2_e` | `pg_conf_rtl` | eg | eg | X_IDLE_EDGE CHECKER_EG | MAX_PREDIV=1 MAX_LEN=1 MAX_REPS=1 END=45 | 47 | yices | DONE | 294.4 | 1 / 5 | VACUITY WITNESS: 1 |
| `b2_m` | `pg_conf_rtl` | master | master | X_IDLE_EDGE | MAX_PREDIV=1 MAX_LEN=1 MAX_REPS=1 END=45 | 47 | yices | DONE | 289.3 | 2 / 4 | CONFIRMED FALSE ALARM: 1; VACUITY WITNESS: 1 |
| `b2b_m` | `pg_conf_rtl` | master | master | X_IDLE_EDGE | MAX_PREDIV=1 MAX_LEN=1 MAX_REPS=1 END=45 MIN_AGENT=14 | 47 | yices | DONE | 142.8 | 2 / 4 | CONFIRMED FALSE ALARM: 1; VACUITY WITNESS: 1 |
| `b3_e` | `pg_conf_rtl` | eg | eg | X_IDLE_EDGE X_AGENT_LATE CHECKER_EG | MAX_PREDIV=1 MAX_LEN=1 MAX_REPS=1 END=45 | 47 | yices | DONE | 377.9 | 1 / 5 | VACUITY WITNESS: 1 |
| `b3_m` | `pg_conf_rtl` | master | master | X_IDLE_EDGE X_AGENT_LATE | MAX_PREDIV=1 MAX_LEN=1 MAX_REPS=1 END=45 | 47 | yices | DONE | 358.9 | 1 / 5 | VACUITY WITNESS: 1 |
| `b4_e` | `pg_conf_rtl` | eg | eg | REG_RANGE CHECKER_EG | MAX_PREDIV=1 MAX_LEN=3 MAX_REPS=1 END=61 | 63 | yices | DONE | 921.6 | 1 / 5 | VACUITY WITNESS: 1 |
| `b4_m` | `pg_conf_rtl` | master | master | REG_RANGE | MAX_PREDIV=1 MAX_LEN=3 MAX_REPS=1 END=61 | 63 | yices | DONE | 1053.1 | 1 / 5 | VACUITY WITNESS: 1 |
| `b4c_e` | `pg_conf_rtl` | eg | e06_ctl_bit_order_e | REG_RANGE CHECKER_EG | MAX_PREDIV=1 MAX_LEN=3 MAX_REPS=1 END=61 | 63 | yices | DONE | 111.3 | 4 / 2 | ORACLE WITNESS: 1; REJECTION, SPEC VIOLATION BY RTL: 1; VACUITY WITNESS: 1 |
| `b4c_m` | `pg_conf_rtl` | master | e06_ctl_bit_order_m | REG_RANGE | MAX_PREDIV=1 MAX_LEN=3 MAX_REPS=1 END=61 | 63 | yices | DONE | 195.7 | 4 / 2 | ORACLE WITNESS: 1; REJECTION, SPEC VIOLATION BY RTL: 1; VACUITY WITNESS: 1 |
| `b5_e` | `pg_conf_rtl` | eg | eg | X_IDLE_EDGE X_AGENT_LATE CHECKER_EG | MAX_PREDIV=3 MAX_LEN=1 MAX_REPS=0 END=45 | 47 | yices | DONE | 157.4 | 1 / 5 | VACUITY WITNESS: 1 |
| `b5_m` | `pg_conf_rtl` | master | master | X_IDLE_EDGE X_AGENT_LATE | MAX_PREDIV=3 MAX_LEN=1 MAX_REPS=0 END=45 | 47 | yices | DONE | 383.4 | 1 / 5 | VACUITY WITNESS: 1 |
| `c1_e_reg` | `pg_conf_free` | eg | - | REG_RANGE CHECKER_EG | END=26 | 28 | yices | DONE | 232.2 | 42 / 73 | CONFIRMED ESCAPE: 31; CONTROL WITNESS: 2 |
| `c1_e_reg_lb` | `pg_conf_free` | eg | - | REG_RANGE LAT0 CHECKER_EG | END=26 | 28 | yices | DONE | 91.0 | 41 / 74 | CONFIRMED ESCAPE: 30; CONTROL WITNESS: 2 |
| `c1_m_reg` | `pg_conf_free` | master | - | REG_RANGE | END=26 | 28 | yices | DONE | 328.0 | 38 / 77 | CONFIRMED ESCAPE: 27; CONTROL WITNESS: 2 |
| `c1_m_reg_lb` | `pg_conf_free` | master | - | REG_RANGE LAT0 | END=26 | 28 | yices | DONE | 142.5 | 37 / 78 | CONFIRMED ESCAPE: 26; CONTROL WITNESS: 2 |
| `c1n_e_reg` | `pg_conf_free` | eg | - | REG_RANGE NORACE CHECKER_EG | END=28 | 30 | yices | DONE | 349.4 | 42 / 73 | CONFIRMED ESCAPE: 31; CONTROL WITNESS: 2 |
| `c1n_e_reg_lb` | `pg_conf_free` | eg | - | REG_RANGE NORACE LAT0 CHECKER_EG | END=28 | 30 | yices | DONE | 150.9 | 41 / 74 | CONFIRMED ESCAPE: 30; CONTROL WITNESS: 2 |
| `c1n_m_reg` | `pg_conf_free` | master | - | REG_RANGE NORACE | END=28 | 30 | yices | DONE | 372.5 | 38 / 77 | CONFIRMED ESCAPE: 27; CONTROL WITNESS: 2 |
| `c1n_m_reg_lb` | `pg_conf_free` | master | - | REG_RANGE NORACE LAT0 | END=28 | 30 | yices | DONE | 153.1 | 37 / 78 | CONFIRMED ESCAPE: 26; CONTROL WITNESS: 2 |
| `c2_e` | `pg_conf_free` | eg | - | CHECKER_EG | END=26 | 28 | yices | DONE | 381.7 | 42 / 73 | CONFIRMED ESCAPE: 31; CONTROL WITNESS: 2 |
| `c2_m` | `pg_conf_free` | master | - | - | END=26 | 28 | yices | DONE | 543.5 | 38 / 77 | CONFIRMED ESCAPE: 27; CONTROL WITNESS: 2 |
| `c2n_e` | `pg_conf_free` | eg | - | NORACE CHECKER_EG | END=26 | 28 | yices | DONE | 347.3 | 42 / 73 | CONFIRMED ESCAPE: 31; CONTROL WITNESS: 2 |
| `c2n_m` | `pg_conf_free` | master | - | NORACE | END=26 | 28 | yices | DONE | 566.9 | 38 / 77 | CONFIRMED ESCAPE: 27; CONTROL WITNESS: 2 |
| `c3_e` | `pg_conf_free` | eg | - | CFG_INTRACE NO_NOMINAL CHECKER_EG | MAX_REPS=0 END=32 | 34 | yices | DONE | 95.3 | 24 / 35 | CONFIRMED ESCAPE: 21; CONTROL WITNESS: 2 |
| `c3_m` | `pg_conf_free` | master | - | CFG_INTRACE NO_NOMINAL | MAX_REPS=0 END=32 | 34 | yices | DONE | 137.5 | 23 / 36 | CONFIRMED ESCAPE: 20; CONTROL WITNESS: 2 |
| `c4_e` | `pg_conf_free` | eg | - | NODONE REG_RANGE CHECKER_EG | END=14 | 16 | yices | DONE | 4.4 | 2 / 1 | CONFIRMED ESCAPE: 1; CONTROL WITNESS: 1 |
| `c4_m` | `pg_conf_free` | master | - | NODONE REG_RANGE | END=14 | 16 | yices | DONE | 6.6 | 2 / 1 | CONFIRMED ESCAPE: 1; CONTROL WITNESS: 1 |
| `c5_e_reg` | `pg_conf_free` | eg | - | REG_RANGE NORACE NO_NOMINAL CHECKER_EG | MAX_LEN=3 MIN_LEN=2 END=42 | 44 | yices | DONE | 591.3 | 24 / 35 | CONFIRMED ESCAPE: 21; CONTROL WITNESS: 2 |
| `c5_m_reg` | `pg_conf_free` | master | - | REG_RANGE NORACE NO_NOMINAL | MAX_LEN=3 MIN_LEN=2 END=42 | 44 | yices | DONE | 353.1 | 22 / 37 | CONFIRMED ESCAPE: 19; CONTROL WITNESS: 2 |
| `cc_e` | `pg_conf_free` | eg | - | REG_RANGE NORACE NO_NOMINAL CHECKER_EG | END=26 | 28 | yices | DONE | 124.6 | 24 / 35 | CONFIRMED ESCAPE: 11; CONTROL WITNESS: 2; NOT CONFIRMED: 10 |
| `cc_m` | `pg_conf_free` | master | - | REG_RANGE NORACE NO_NOMINAL | END=26 | 28 | yices | DONE | 168.7 | 22 / 37 | CONFIRMED ESCAPE: 7; CONTROL WITNESS: 2; NOT CONFIRMED: 12 |
| `cx_e_reg` | `pg_conf_free` | eg | - | REG_RANGE NORACE REST_ONLY CHECKER_EG | XMASK=56'h007a07260f0c1c END=28 | 30 | yices | DONE | 77.5 | 2 / 1 | CONTROL WITNESS: 2 |
| `cx_e_reg_lb` | `pg_conf_free` | eg | - | REG_RANGE NORACE REST_ONLY LAT0 CHECKER_EG | XMASK=56'h007a07260f0c1c END=28 | 30 | yices | DONE | 24.9 | 2 / 1 | CONTROL WITNESS: 2 |
| `cx_m_reg` | `pg_conf_free` | master | - | REG_RANGE NORACE REST_ONLY | XMASK=56'h007a04260f0c1c END=28 | 30 | yices | DONE | 84.0 | 2 / 1 | CONTROL WITNESS: 2 |
| `cx_m_reg_lb` | `pg_conf_free` | master | - | REG_RANGE NORACE REST_ONLY LAT0 | XMASK=56'h007a04260f0c1c END=28 | 30 | yices | DONE | 24.3 | 2 / 1 | CONTROL WITNESS: 2 |

## 4. Corrections to earlier claims

| # | Earlier claim (where it was made) | Correction | Evidence |
|---|---|---|---|
| C1 | `rtl_harness/pattgen/run_rtl.py`: `--en-at` minimum 12 (`EN_AT_MIN = 12`); `rtl_harness/pattgen/README.md`, Section 3, item 3: "Consecutive writes are two cycles apart, the minimum of `tlul_adapter_reg`." | The two statements disagree. `en_at` = 12 places the enable write one cycle after the `CTRL` configuration write; the bus minimum gives `en_at` >= 13. With a non-zero inactive level an `en_at` = 12 trace of the unmodified RTL is a specification violation for the oracle in 36 of 60 (master) and 15 of 60 (earlgrey) configurations. The file is not edited (outside this assignment). | Section 3.1, row A4 |
| C2 | `harness/replay_pattgen/README.md`, Section 6.2: `x25` and `x26` are rejected for master with `--agent-cfg-lag 2`. | Confirmed and made exact: the boundary is the line of the pin reaction (line 13); the formal search finds the class without guidance once F1 is excluded, and earlgrey has no such timing. | Section 3.2.2, class F2 |
| C3 | `checker_models/pattgen/FIDELITY.md`, Section 8.1, H9: "no class isolates it" (edges after the item was published start a new item that is never published or reported). | The cells with monitor state POST and AFTERDIS are reached and replay-confirmed (class E7); the mutant `pda_after_dis` does not exercise the new-item path (`pda` only), `pcl_idle_end` with `POLARITY` = 1 does. H9 is executed in the sense of an accepted trace with `pcl` edges after publication; the unpublished item itself is not observable in the replay output. | Section 3.3 |

## 5. Open items

1. Not yet established: any result of this report in the full dvsim bench. Required: simulation
   of the OpenTitan PATTGEN bench with a simulator that runs it; no such simulator is available on
   the reference workstation.
2. Not yet established: the order of the pin update and of `update_pattgen_agent_cfg` when both
   fall into one time step (master, *d* = 1; `FIDELITY.md`, Q2). Required: item 1.
3. Not covered: the error-injection flow of `pattgen_error_vseq` (`err_inj`, disable before the
   done read; `FIDELITY.md`, H10, H11, Q10). The machines hold `err_inj` = 0 and the replay engine
   cannot drive `cfg.error_injected`. Required: an extension of the replay engine, then a stage
   with a free `err_inj`.
4. Not covered: a second pattern on the same channel, channel 1, a reset inside the trace, a
   configuration write while the channel is enabled (REQ-16, REQ-17; `FIDELITY.md`, A2, A8, A9).
5. Not established: completeness of the mechanism list in the escape direction. The cell
   partition is exhaustive, and unreached cells are empty within the stated bounds; inside a
   reached cell different mechanisms are not separated. No bounded guarantee is claimed for the
   escape direction beyond the emptiness of the unreached cells.
6. Not established: the escape-direction results for `LEN` > 3, `REPS` > 1, `PREDIV` > 1. The one
   widening performed (`LEN` 2..3, stage `c5`) added a class (E8).
7. Not realised as an RTL mutant: class E6 (no done read). A design that never raises the
   interrupt keeps the sequence polling (`pattgen_base_vseq.sv:136-147`); the test then ends by
   timeout, not by a scoreboard report (`FIDELITY.md`, Q7, open), and the documentation states no
   deadline for the interrupt (REQ-14 is not part of `spec_viol`).
8. Not checked: the six documentation/RTL anomalies that arXiv:2611.26588 reports for PATTGEN;
   `docs/PRIOR_ART_VERIFIED.md` does not describe them.
9. Reported to the lead, not acted on: the oracle requires the REQ-08 levels in the latency
   interval also when the enable follows the configuration write before the pins have settled
   (Section 3.1, A4). Whether that is an admissible-reading gap is a decision for the oracle
   owner; no trace the bus can produce is affected.
10. Not audited: this report, the two product machines, the validators and the mutants.

## 6. Next steps

1. Lead: independent audit of `harness/formal_pattgen/` and of this report (`AGENTS.md`, 3.4).
   Completion: an `AUDIT_01.md` beside the machines.
2. Lead: update `README.md` Section 4 (PATTGEN: product machines delivered, E06 recorded,
   unaudited), `MEMORY.md` (pitfalls: `en_at` = 12; scratch-file names shared between concurrent
   validators; `pgrep -f` matching its own shell), `AGENTS.md` Sections 5 and 7
   (`harness/formal_pattgen/`, `experiments/e06_pattgen.py`, `results/e06/`,
   `rtl_harness/pattgen/mutants/`).
3. PATTGEN infrastructure owner: raise `EN_AT_MIN` to 13 in `rtl_harness/pattgen/run_rtl.py`, or
   document `en_at` = 12 as outside the bus protocol (Correction C1).
4. Replay owner: drive `cfg.error_injected` in `harness/replay_pattgen/` (Open item 3).
5. E06 agent: widen the escape-direction stages in `REPS` and `PREDIV` (Open item 6), add a
   second key to the cell partition that separates `pcl` from `pda` deviations (Open item 5), and
   write a mutant for class E8.
