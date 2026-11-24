# Session report: E06, conformance of the OpenTitan PATTGEN UVM checker with the documentation

Date: 2026-11-23; revision 2: 2026-11-24. Author: agent (experiment E06). Commit range: uncommitted.

Revision 2, after the independent audit `docs/AUDIT_E06.md` (every required correction of its
Section 9.1 is applied; Section 4 lists them). The first revision is superseded.

Status: **every mechanism listed as confirmed is replay-confirmed on the real, unmodified PATTGEN
monitor and scoreboard classes in the reduced environment of `harness/replay_pattgen/` (TL-UL
agent, sequences and `cip_base_scoreboard` stubbed), for one pattern on channel 0. Audit verdicts:
2 classes confirmed, 7 confirmed with qualification, 1 refuted. Nothing is established in the
dvsim bench. Sections 3.4.2 and the mutant `pda_glitch` are new in this revision and are not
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
record; and the bounded statements obtained, or the statement that none was obtained.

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
6. Created 24 mutant directories `rtl_harness/pattgen/mutants/e06_<name>_<m|e>/` (12 mutations,
   each on the master and on the earlgrey `pattgen_chan.sv`; `base.txt`, `MUTATION.txt`) and ran
   the realisation campaign of Section 3.4.
7. Wrote `results/e06/`: `calib_*.json`, `stages/*.json`, `witnesses/` (trace of every witness and
   one JSON record per stage), `mutants.json`, `mutants/*_ex.txt`, `sv2v_check.json`,
   `summary.json`, `tables.md`.

8. Revision 2 (after `docs/AUDIT_E06.md`): added the race-free mutant `pda_glitch`, the
   plausibility labels and the race count of the campaign; reran the campaign; created
   `harness/formal_pattgen/second_pattern.py` and ran the second-pattern experiment of Section
   3.4.2 (`results/e06/second_pattern.json`, `results/e06/second/`); corrected the comments on the
   residual cover in `pg_conf_free.sv` and in the driver; rewrote Sections 3.2.2, 3.2.3, 3.3.2 to
   3.5 and 4 to 6 of this report and added Section 3.7. No formal stage was rerun; no file under
   `spec_pattgen/` was edited.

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
| A4 | `en12`: 36 of 60 (master) and 15 of 60 (earlgrey) specification violations (master: REQ-01, REQ-02, REQ-04, REQ-10, REQ-11; earlgrey: REQ-01, REQ-02, REQ-10). | Timing the bus cannot produce; it exposes an inconsistency inside the oracle (restated below). | `run_rtl.py` accepts `--en-at 12`, an enable write one cycle after the `CTRL` write. The TL-UL adapter cannot produce that spacing (`tlul_adapter_reg.sv:170-174`, `:231`). In such a trace `enable` rises before the inactive level written to `CTRL` has reached the pins (line 13), and the oracle requires the REQ-08 levels in the latency interval `E <= t < S`. No sentence of the documentation bounds the settling time (A-09); for a trace the bus can produce the question does not arise. `spec_pattgen/` is not edited. Every other experiment of this report uses `en_at >= 13`. |
| A5 | `STRICT = 1` reports REQ-14 and REQ-08. | Not a specification verdict. | `STRICT` turns the silent ids of A2 and A3 into `spec_viol` (`requirements.md`, 9.3). |

Parameters fixed for the rest of the report: documentation of the checker's version; default
parameters, and `LAT_OPEN = 0` as a separately labelled second setting; `en_at >= 13` for every
RTL trace; `SETTLE = 14` when the silent layer of a wrapper-scheduled trace is read. Baseline rule:
an escape is counted only if the unmodified RTL of the same version in the same configuration is
specification-clean under both latency settings, and (mutant campaign) accepted by the real
classes.

No RTL-versus-documentation discrepancy was found for either version in this scenario
(configuration before enable, one pattern, channel 0), with the limit of A7 below.

Verdicts of the independent audit on the calibration (`docs/AUDIT_E06.md`, Section 6):

| # | Finding | Audit verdict |
|---|---|---|
| A4 (restated) | The `en_at` = 12 trace is unproducible by `tlul_adapter_reg` (`:170-172` set and clear `outstanding_q`; `:231-232` give `a_ready = ~(outstanding_q \| busy_i)` and `d_valid = outstanding_q`; two A handshakes are at least two cycles apart). It is not only a harness artifact: it exposes an inconsistency inside the oracle. The design needs three cycles from a register write to the pin; the documentation gives no settling time; the oracle admits that latency on every line before the enable but not in the latency interval `[E, S)`. Executed by the audit: enable on line 12, violating in 5 of 6 (master) and 2 of 6 (earlgrey) configurations with a non-zero inactive level; enable on line 13, 0 of 8 per version. | Verified. |
| A6 | Margin: with the bus minimum (`en_at` = 13) the inactive level reaches the pin on exactly the enable line. The clean calibration holds with zero lines to spare. | Verified. |
| A7 (new) | The oracle does not judge a level before the enable: "A pin that never changes is not judged before `E`" (`requirements.md`, REQ-08). Executed by the audit: ten traces of the unmodified RTL with `pda` set to 1 on every line before the enable, inactive levels 0, are reported without a specification violation under both latency settings; the same traces with `pda` rising on line 3 are reported with REQ-08. The documentation states the level of a disabled channel, and with the inactive-level fields at their reset value there is no settling to wait for. The oracle under-reports; the effect on this report is conservative (escapes are missed, none is invented). Consequences: `pda_idle_inv` is a counted escape only through the 0-to-1 change that the reset value of the pin flop creates on line 1; G5 is weaker than it reads. | New finding of the audit. |
| A1 (restated) | Baseline calibration: not re-run by the audit as a campaign; its 280 regression-range baselines and 60 further baselines show 0 specification violations and 0 rejections. | Stands, with the limit of A7. |

Requested oracle corrections (recorded for the oracle owner; `spec_pattgen/` is not edited):

1. REQ-08, latency interval: a pin that has not yet made its single settling change before `E`
   is to be allowed to make it inside `[E, S)`, or the settling allowance is to be tied to the
   distance from the last configuration write. As written, the oracle condemns the unmodified RTL
   for a timing below the bus minimum and passes it with zero margin at the bus minimum.
2. REQ-08, before `E`: with the inactive-level fields equal to their reset value there is no
   settling to wait for; a pin at a level outside its set is then to be a specification violation
   from line 0 (or from a stated settle line), not a silent default. As written, a pin stuck at
   the wrong level from reset to the enable is not a violation.
3. The inconsistency between 1 and 2 as a whole: settling is admitted before the enable for any
   length of time and not at all in the latency interval; one rule for both intervals is required.
4. Further items of the audit (Section 9.2, items 3 to 5): REQ-13, state that the forced part is
   "not before the last sampling edge of the last bit" and that `DONE_EARLY` = 1 is a tolerance
   without a sentence; REQ-06 earlgrey, record class R (the count rests on reading "repetitions"
   as transmissions); revision 2 of the oracle has no independent audit.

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

| Class | Version | Trigger | Mechanism (original source) | How reached | Four checks on the witness | Regression reachability | Exclusion define |
|---|---|---|---|---|---|---|---|
| F1 | master, earlgrey | `POLARITY` = 0 and `INACTIVE_LEVEL_PCL` = 1. | The rise of `pcl` to its inactive level three lines after the `CTRL` write is a sampling edge: the monitor has no enable input and waits on `@(posedge cfg.vif.pcl_tx)` from the release of reset (`pattgen_monitor.sv:26, 59, 172-178`). The item starts with one bit that is not part of the pattern (`:63-65`); the scoreboard reports "item mismatch" (`pattgen_scoreboard.sv:258-260`, earlgrey `:205-207`). With the agent configuration not yet updated the same edge yields a one-bit item (`cfg.length` = 0, `pattgen_agent_cfg.sv:15`). | `c_reject` of `b1_m`, `b1_e` (first cover reached; no constraint points to the region; the candidate `x23` was named in the assignment) | `b1r_m`, `b1r_e` (stages with `INACTIVE_LEVEL_PDA` = 0, so that the witness is not race-dependent): RTL re-simulation identical; Python port rejects; oracle: no specification violation under either latency setting, silent ids none (earlgrey) or S-06, S-07 only (master; clear write); real classes REJECT, `pattgen_scoreboard.sv:260` (earlgrey `:207`), item `0` against `1`, `n_compared` = 1, `sequence_order_ok` = true. `b1_m`, `b1_e`: the same results on a witness with `INACTIVE_LEVEL_PDA` = 1, which is race-dependent (`pda` rises on the line of the sampled edge). | None. The inactive levels are constrained to 0 whenever the scoreboard is enabled (`pattgen_channel_cfg.sv:22-25`); the one sequence that lifts the constraint sets `cfg.en_scb = 0` (`pattgen_inactive_level_vseq.sv:12-13`, `TODO(#23219)`). | `X_IDLE_EDGE` |
| F2 | master only | `POLARITY` = 1, `INACTIVE_LEVEL_PCL` = 1, and `update_pattgen_agent_cfg` not before the line on which `pcl` rises (line 13). | Master runs `update_pattgen_agent_cfg` after the `CTRL` write has returned (`pattgen_base_vseq.sv:221-226`), on line 12 + *d*. Until then `cfg.polarity` = 0 and `cfg.length` = 0 (`pattgen_agent_cfg.sv:11-15`): the rising edge is sampled, the `do ... while` loop ends after one bit (`pattgen_monitor.sv:57-65`), the monitor waits for `channel_done` (`:68`) and the pattern is not collected. Earlgrey updates the agent configuration before the write (`pattgen_base_vseq.sv:119-120`) and is not affected (`b2_e`). | `c_reject` of `b2_m` after the exclusion of the F1 region (the candidates `x25`, `x26` were named in the assignment) | `b2b_m` (agent on line 14, *d* = 2): RTL re-simulation identical; Python port rejects; oracle: no specification violation under either latency setting, silent ids S-06, S-07 only (clear write); real classes REJECT, `pattgen_scoreboard.sv:260`, item `0` against `1`, `n_compared` = 1, `sequence_order_ok` = true; not race-dependent. `b2_m` (agent on line 13, *d* = 1): the same four results; in the real bench the pin change and the sequence statement fall into one time step and their order is not determined by reading (`FIDELITY.md`, Q2). | None, for the reason given for F1. *d* >= 2 is a timing the bench produces: the `d_ready` delay is 0..10 unless `zero_delays` is set. | `X_AGENT_LATE` |

Status after the independent audit (`docs/AUDIT_E06.md`, Section 2):

| Class | Audit verdict | Qualifications |
|---|---|---|
| F1 | CONFIRMED WITH QUALIFICATION | (a) The trigger region `POLARITY` = 0, `INACTIVE_LEVEL_PCL` = 1 is larger than the set of rejected traces: a pattern whose bits all equal the level of `pda` at the idle-level edge is accepted (audit, executed: `DATA` = 0 accepted with `n_compared` = 1 in both versions; 10 of 10 other configurations rejected). (b) Known upstream limitation, see below. (c) First pattern after reset only; reduced replay environment. (d) The master sequence never writes `INACTIVE_LEVEL_PDA`: `pattgen_base_vseq.sv:172-173` obtains both `pcl_fld` and `pda_fld` with the name `inactive_level_pcl_ch%0d` (audit, verified by reading), so the witness `b1_m` with `INACTIVE_LEVEL_PDA` = 1 is not a configuration the master sequences produce; `b1r_m` (`INACTIVE_LEVEL_PDA` = 0) is. |
| F2 | CONFIRMED WITH QUALIFICATION | As F1 (b), (c). The rejecting placement (agent update two or more lines after the `CTRL` write returns) rests on the `d_ready` delay of the TL agent, established by reading only. The one-line placement is undecided (`FIDELITY.md`, Q2). Audit, executed: update on line 14 rejected 6 of 6, on line 12 accepted 6 of 6, earlgrey accepted 6 of 6. |

F1 and F2 are the limitation that upstream documents; they are a known limitation reproduced and
characterised, not a new finding. The upstream text (both versions):

| Location | Text |
|---|---|
| `dv/env/pattgen_channel_cfg.sv:21`, above the constraint `inactive_level_disabled_c` (`:22-25`) | "// TODO(#23219): Remove this when the scoreboard supports the inactive_level feature." |
| `dv/env/seq_lib/pattgen_inactive_level_vseq.sv:13-14` | "cfg.en_scb = 1'b0; // TODO(#23219): Remove this when the scoreboard supports the inactive_level feature." |
| `dv/env/seq_lib/pattgen_base_vseq.sv:423` (earlgrey `:348`), above `inactive_level_disabled_c.constraint_mode(0)` | the same sentence |

`inactive_level_en` is set by `pattgen_inactive_level_vseq.sv:12` only; that sequence sets
`cfg.en_scb = 0`, and `pattgen_base_vseq.sv:121` (earlgrey `:63`) copies `cfg.en_scb` into
`cfg.m_pattgen_agent_cfg.en_monitor`, so the monitor does not collect either
(`pattgen_monitor.sv:47`). F1 and F2 are reachable only where scoreboard and monitor are switched
off. (`pattgen_common_vseq.sv:11` also runs with `+en_scb=0`, with inactive levels 0.)

What this experiment adds to the upstream note: (1) the mechanism lies in the monitor, not in the
scoreboard that the TODO names: the monitor has no enable input and samples the idle-level edge
of `pcl`; (2) the trigger is narrower than the upstream blanket exclusion: `INACTIVE_LEVEL_PCL` = 1
with `POLARITY` = 0, or with `POLARITY` = 1 and a late agent update in master;
`INACTIVE_LEVEL_PDA` = 1 alone is not rejected within the bounds of G3 and G4; (3) the bounded
statements of Section 3.2.3. "Two classes" is a lower bound: a change of `INACTIVE_LEVEL_PCL`
between two patterns produces further `pcl` edges while the channel is disabled, and no stage
covers it. Not reproduced in the full dvsim bench.

Known candidates tested explicitly:

| Candidate | Result |
|---|---|
| `x23` (`polarity=0 inact_pcl=1`; `harness/replay_pattgen/validation`) | Class F1. Reached by `c_reject` in both versions without a constraint that points to it. |
| `x25`, `x26` (`polarity=1 inact_pcl=1`) and the placement of the agent-configuration update | Class F2. Determination of the timing: the pin reacts on line *t* + 3 to a `CTRL` write with A handshake in cycle *t* (field visible on line *t* + 1, latched by `pattgen_chan.sv:59-66` on line *t* + 2, output flop `:71-80` on line *t* + 3). Earlgrey: the update precedes the write; no legal timing rejects (`b2_e`: `c_reject` unreached with the agent on line 10). Master: the update follows the response, on line *t* + 2 + *d*; *d* = 0: accepted; *d* = 1: same time step, race; *d* >= 2: rejected (`b2b_m`). With inactive levels 0 there is no pin event between the set-up and the enable, and no placement of the update on lines 12..14 leads to a rejection (`b4_m`). |

#### 3.2.3 Bounded statements (completeness direction)

Each statement is about the SystemVerilog checker port composed with the sv2v translation of the
unmodified RTL. It concerns channel 0; a single pattern that is the first after reset; no error
injection; no reset inside the trace; the two-cycle write spacing of the wrapper; enable on lines
13..15; done read 2..3 lines after the first `intr_done` line; clear 1..2 lines later; disable
2..3 lines after the clear; end of test at most 4 lines after the disable; and traces on which
`cfg_oob` and `scn_oob` are low (the machines assume both low; no evidence was sought that the
assumption removes a trace beyond `c_vac`). It transfers to the real classes only through
`FIDELITY.md`, Section 10.2 (agreement on sampled runs, not a proof), and to the dvsim bench not at
all without simulation. The spaces are a corner of the regression range (`PREDIV` <= 20,
`LEN` <= 10, `REPS` <= 30), not the range.

| # | Version | Space | Statement | Evidence | Reproduced by the audit |
|---|---|---|---|---|---|
| G1 | master | inactive levels 0, `PREDIV` <= 1, `LEN` <= 3, `REPS` <= 1, any `DATA`, both polarities, agent update on line 12, 13 or 14 | The port does not reject the unmodified RTL, and every trace ends by line 60 with exactly one item compared. | `b4_m`: `c_reject`, `c_few` unreached at depth 63; `c_vac` reached | No; stored run, re-read by the audit |
| G2 | earlgrey | the same, agent update on line 10 | The same. | `b4_e` | No; stored run. Its planted-defect control `b4c_e` was reproduced |
| G3 | master, earlgrey | free inactive levels, `PREDIV` <= 1, `LEN` <= 1, `REPS` <= 1, outside the configuration regions `INACTIVE_LEVEL_PCL` = 1 with `POLARITY` = 0 and (master) `INACTIVE_LEVEL_PCL` = 1 with the agent update on line 13 or later | The same, by line 44. | `b3_m`, `b3_e` (depth 47) | No; stored runs |
| G4 | master, earlgrey | free inactive levels, `PREDIV` <= 3, `LEN` <= 1, `REPS` = 0, outside the same regions | The same, by line 44. | `b5_m`, `b5_e` (depth 47) | earlgrey: yes (`aud_b5_e`, identical covers); master: stored |
| G5 | master, earlgrey | all spaces of G1 to G4 and the two excluded regions | The oracle (revision 2) reports no specification violation of the unmodified RTL under either latency setting. | `c_specviol`, `c_specviol_lb` unreached in every stage with the unmodified RTL | earlgrey G4 space: yes; otherwise stored |

1. "Outside the regions" means outside the two configuration regions, not "for every trace that
   is not a false alarm": the regions contain accepted traces (F1, qualification (a)). For
   earlgrey `X_AGENT_LATE` is vacuous (the agent update is on line 10).
2. G5 is weaker than it reads: the oracle does not judge a level before the enable (Section 3.1,
   A7), so "no specification violation" does not cover a wrong static level before the enable.
3. Not justified: any statement for `LEN` > 3, `REPS` > 1, `PREDIV` > 3, a second pattern, channel 1,
   two channels, `pattgen_error_vseq`, or the regression ranges as such.

Controls. Vacuity: `c_vac` is reached in every stage (one trace that ends accepted with one
compare; each witness replayed: ACCEPT, `n_compared` = 1); the universal part is `c_few`, which is
unreached. Planted defect: with the mutant `ctl_bit_order` (bits sent from index `LEN` down to 0)
in place of the RTL, at the bounds and depth of G1 and G2, `c_reject` is reached at step 22 and
the witness is rejected by the real classes (`b4c_m`, `b4c_e`: RTL re-simulation of the mutant
identical, `pattgen_scoreboard.sv:260` / `:207`; `b4c_e` reproduced by the audit).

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
statement per cell (`c_<group>_<state>`); the partition and both of its axes were fixed before the
search. A second family (`n_<group>_<state>`) restricts the cell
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

| Cell | Former class | master (`c1n_m_reg`): step; REQ ids of the witness; real classes; trace | earlgrey (`c1n_e_reg`) | `LAT_OPEN = 0` (m / e) | `c2n` (m / e) | `c3` (m / e) | `c5` (m / e) |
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
5. **Widening `LEN` to 2..3 (`c5_*_reg`) adds the cell DATA_SAMPLED** in both versions (variant K2b
   below). The set of reached cells is not stable under widening.
6. The residual cover is a restatement, not a closure result. `c_esc_rest` is
   `esc && !xmask[cellidx]`; with `P_XMASK` set to the cells reached in `c1n_<v>_reg` (master
   `56'h007a04260f0c1c`, earlgrey `56'h007a07260f0c1c`) and the bounds, defines and depth of that
   stage, it is the disjunction of exactly the per-cell covers which that stage already reported
   unreached. Its being unreached in `cx_m_reg`, `cx_e_reg`, `cx_m_reg_lb`, `cx_e_reg_lb` is true by
   construction and adds nothing (`docs/AUDIT_E06.md`, Section 3.3; `cx_m_reg_lb` reproduced there).
7. At least 24 of the 56 cells are empty by construction and carry no information: the 8 PRECFG
   cells in every stage without `CFG_INTRACE`; the 7 cells of group OTHER (every first violation
   sets a REQ bit); DIS in the five states PREEN to POST; and CLK, DATA, START, END, DONE in
   AFTERDIS (after the disable the oracle reports REQ-12 or REQ-09 only). Of the 32 remaining
   cells the reference stages reach 18 (master) and 20 (earlgrey); 14 and 12 are unreached with
   content, and four of those (CLK, DATA, START, END in PREEN) are groups the oracle does not
   report before the enable.
8. What is guaranteed in the escape direction: nothing about mechanisms or classes. The only
   statement is the emptiness of individual cells for the SystemVerilog port, one pattern, channel
   0, inactive levels 0, `PREDIV` <= 1, `LEN` <= 1, `REPS` <= 1, `en_at` 1..2, no race-dependent
   trace, traces that end within 28 lines. Its content is essentially one sentence: within those
   bounds no accepted and compared trace has its first violation attributed to REQ-03..REQ-06 on a
   line on which the monitor samples (DATA_SAMPLED), together with the control that the cell
   becomes reachable when the bit comparison is removed (`cc_*`). Widening `LEN` to 2..3 already
   inhabits that cell (item 5).

#### 3.3.3 Mechanisms and trigger variants

**Status of the enumeration.** The first revision of this report listed eight classes E1 to E8.
Five of them (E1, E2, E3, E4, E7) were defined as the monitor states SAMPLED, COLLECT, WAIT,
PREEN/PRECFG, POST/AFTERDIS: they are the state axis of the partition, chosen before the search,
plus the DONE group (E5), the `NODONE` stage (E6) and one cell that did not fit (E8). The search
shows that each state is inhabited by a replay-confirmed escape; it does not discover the classes.
The candidates were named in the assignment before the search. The audit reduces the eight classes
to five mechanisms and refutes one class. The table below is the result.

| Former class | Audit verdict | Mechanism | Qualification |
|---|---|---|---|
| E1 | CONFIRMED | K2 | None. |
| E2 | CONFIRMED WITH QUALIFICATION | K1 | Same mechanism as E4. The mutant `pda_half` is contrived and every one of its escapes is race-dependent; it is removed from the realised count and replaced by the race-free `pda_glitch` (Section 3.4). |
| E3 | CONFIRMED | K3 (`pcl` edges, additional bits); K1 (`pda` levels) | Two of its three mutants are qualified (`pcl_idle_end`, `pcl_idle_polarity`; Sections 3.4, 3.4.2). |
| E4 | CONFIRMED WITH QUALIFICATION | K1 | Same mechanism as E2. The oracle judges a change before the enable, not a level (Section 3.1, A7): the class as a documentation violation is wider than the oracle reports, and `pda_idle_inv` is counted only through the 0-to-1 change of the pin flop after reset. |
| E5 | CONFIRMED WITH QUALIFICATION | K5 | The oracle classes REQ-13 as R with a one-cycle tolerance (`DONE_EARLY` = 1) that no sentence states. The mutant `done_early` does not depend on it: its interrupt precedes the last sampling edge of `pcl` (audit, executed, `LEN` = 3, `REPS` = 0: line 23 against 24, 29 against 31, 41 against 45 for `PREDIV` = 0, 1, 3). The mutant is a constructed event of six added lines. |
| E6 | **REFUTED as an escape** | none | Nothing is compared (`n_items` = 0, `n_compared` = 0), so "accepted" is vacuous; and the bench cannot end a test in this state: the sequence loops while `num_pattern_gen < num_trans` (`pattgen_base_vseq.sv:136-138`, earlgrey `:88-90`), `num_pattern_gen` increases only after an `INTR_STATE` read that returns 1 (`:269, 283, 296-308`), and no statement bounds the loop. The test ends by the simulation timeout, which is a failure. E6 is removed from the escape count. It remains as a property of the scoreboard: there is no end-of-test check that a started pattern was compared (`pattgen_scoreboard.sv:204-211, 269`; `pattgen_monitor.sv:68-72`; `check_phase` `:73-79`). Witnesses: `c4_m_trace0.txt`, `c4_e_trace0.txt`. |
| E7 | CONFIRMED WITH QUALIFICATION | K1 (`pda`); K4 (`pcl` edges) | (a) For `pda` the mechanism is that of E2 and E4. (b) For `pcl` edges the statement holds for the last pattern of a channel only: bits sampled after publication enter the item of the next pattern (executed: Section 3.4.2). (c) "Nothing is observed after the item is published" is not exact: `pattgen_monitor.sv:113-119` observes pin changes at the end of the run phase (not executed by the replay engine; `FIDELITY.md`, Q8). (d) The mutant `pda_after_dis` is contrived. |
| E8 | CONFIRMED WITH QUALIFICATION | K2 | Not realised by a mutant. It is E1 with the edge before the enable. It is not specific to `LEN` >= 2: at `LEN` <= 1 the same behaviour is attributed to START_SAMPLED and CLK_SAMPLED. |

Counts: CONFIRMED 2 (E1, E3); CONFIRMED WITH QUALIFICATION 5 escape classes (E2, E4, E5, E7, E8);
REFUTED 1 (E6). Seven classes survive as escapes; they are five mechanisms.

Mechanism table. Lines are those of `pattgen_agent/pattgen_monitor.sv` (identical numbering in
both versions) and of `dv/env/pattgen_scoreboard.sv` (master; earlgrey in parentheses). Every
variant is replay-confirmed on the real classes with `n_compared` = 1 on a race-free witness of
the cells named (Section 3.3.2); "Audit" gives the fresh traces of `docs/AUDIT_E06.md`, Section 2.1.

| Mechanism | Original source | Trigger variant | Former class | Cells | Audit, fresh traces | Mutant (Section 3.4) |
|---|---|---|---|---|---|---|
| **K1. The pins are read at one instant only**: `pda` in the time step of the selected `pcl` edge. Every level and change away from that instant is unobserved, at any time of the test. | `pattgen_monitor.sv:131-132`, `:172-178`; no statement of monitor or scoreboard reads a pin elsewhere; neither reads the inactive levels (`pattgen_channel_cfg.sv:21-25`) | K1a: `pda` wrong between two sampling edges while the monitor collects | E2 | DATA_COLLECT, START_COLLECT, CLK_COLLECT | 10 of 10 accepted, race-free | `pda_glitch` (race-free); `pda_half` (race-dependent, not counted) |
| | | K1b: `pda` level or change before the enable | E4 | IDLE_PREEN, IDLE_PRECFG | 20 of 20 accepted; in 10 of them (level from line 0) the oracle reports nothing | `pda_idle_inv` |
| | | K1c: `pda` level after the last bit, before the done read | E3 (part) | END_WAIT, DATA_WAIT; earlgrey IDLE_WAIT | - | (`pda_idle_inv` also deviates here; first violation before the enable) |
| | | K1d: `pda` level after the done read and after the disable | E7 (part) | END_POST, IDLE_AFTERDIS, DIS_AFTERDIS; earlgrey IDLE_POST | 10 of 10 accepted | `pda_after_dis` |
| **K2. A sampled edge has no time reference**: the period check is dead code, and the monitor has no enable input and counts bits from reset release. | `pattgen_monitor.sv:153` (`wait(cfg.chk_prediv[channel])`; `chk_prediv`, declared at `pattgen_agent_cfg.sv:18`, and `cfg.div` (`:165`) are assigned by no file under `dv/` or `pattgen_agent/` of either version); `:26`, `:46-49`, `:63-64` | K2a: wrong half period or wrong first half period | E1 | CLK_SAMPLED, START_SAMPLED | `pcl_period`, `pcl_first_half`: 100 of 100 accepted per version, full item compared | `pcl_period`, `pcl_first_half` |
| | | K2b: a complete, correct bit sequence that begins before the enable write | E8 | DATA_SAMPLED at `LEN` 2..3 (`c5_m_reg_trace18.txt`, `c5_e_reg_trace20.txt`: item `1011` equal to the expectation, first sample one line before the enable write); at `LEN` <= 1 inside START_SAMPLED, CLK_SAMPLED | 10 of 10 accepted, oracle REQ-08 or REQ-09 | none |
| **K3. After `cfg.length` bits the monitor stops sampling until `cfg.channel_done`.** | `pattgen_monitor.sv:65` (loop ends), `:68` (`wait(cfg.channel_done[channel])`) | K3a: additional `pcl` periods and bits after the expected count | E3 | CLK_WAIT, START_WAIT | `extra_rep`: 100 of 100 accepted, item equal to the expected `(LEN+1)(REPS+1)` bits | `extra_rep` |
| | | K3b: `pcl` level after completion, before the done read | E3 | END_WAIT | - | `pcl_idle_end`, `pcl_idle_polarity` (master documentation only) |
| **K4. Bits sampled after publication go into an item that is published only at a further `channel_done`**; `check_phase` reports neither that item nor pin activity. Last pattern of a channel only. | `pattgen_monitor.sv:46-49`, `:75-76`; `pattgen_scoreboard.sv:73-79` (`:246-252`) | K4a: `pcl` edges after the done read or after the disable | E7 (part) | START_POST, END_POST, DIS_AFTERDIS (witnesses with `pcl` edges) | 4 traces with `pcl` toggling after the disable accepted | `pcl_idle_end` with `POLARITY` = 1: caught at the next pattern on the channel (Section 3.4.2) |
| **K5. The done interrupt is not checked**: `intr_exp` is written and never compared, and the expectation is created by whatever done read arrives. | `pattgen_scoreboard.sv:18, 169, 186, 204-211, 269` (`:17, 127, 144, 162-169, 216`); `pattgen_monitor.sv:68`; `pattgen_base_vseq.sv:303, 343` (`:222, 256`) | K5a: `intr_done` before the last sampling edge | E5 | DONE_PREEN, DONE_SAMPLED, DONE_COLLECT, DONE_WAIT; master DONE_PRECFG | `done_early`: accepted 76 (master), 74 (earlgrey) of 100; rejected runs `n_compared` = 0 at `:76` (`:249`) | `done_early` |

Regression reachability. No mechanism is exercised by the unmodified RTL (Section 3.1). Every
mutant trace of Section 3.4 is a single pattern on channel 0 in a regression-range configuration.
It is not the regression's register sequence: `pattgen_smoke_vseq` sends 10 to 30 patterns over two
channels (`pattgen_seq_cfg.sv:11-12`; `perf` 3 to 6, `cnt_rollover` 2 to 3), and the monitor
carries state from one pattern to the next (`pattgen_monitor.sv:46-49`). "Regression-reachable"
in this report therefore means: the configuration lies in the regression range and the single
pattern is one the regression can send; the measured rates are single-pattern acceptance rates,
not regression escape rates. Section 3.4.2 measures the effect of a second pattern with the same
configuration on the same channel. Not modelled anywhere: the end-of-test watchdog
(`pattgen_monitor.sv:113-119`; `dv_base_monitor.sv:59-99`), which blocks the end of the test when a
pin changes after `phase_ready_to_end` and is left at 1; it can only remove escapes.

Relation to the candidates named in the assignment:

| Candidate named in the assignment | Mechanism | Status |
|---|---|---|
| `pcl` period unchecked (no block-level sequence sets `chk_prediv`) | K2a | confirmed, realised (`pcl_period`) |
| bits after the expected length ignored | K3a | confirmed, realised (`extra_rep`) |
| idle levels and off-edge `pda` unchecked | K1 (all variants), K3b | confirmed, realised |
| done timing unchecked | K5 | confirmed with qualification, realised |
| nothing checked when done is never read | none | refuted as an escape (former E6) |

**Query design that would give a guarantee in the escape direction.** The present query asks
"does an escape exist in this cell", which can only show inhabitation. A guarantee needs the
converse, per mechanism, as an unreachability result:

1. State each mechanism as a predicate on the trace that is independent of the oracle's
   attribution, built from the checker's own observation: the *observed projection* of a trace is
   the sequence of (`pda` value, selected-edge index) pairs the monitor takes up to `cfg.length`
   bits, plus the done read. K1 to K5 say which parts of the trace the projection discards.
2. Add to the product machine a reference generator for the default reading of the documentation
   and a relation `same_projection(trace, reference)` together with one "deviation kind" bit per
   mechanism: deviation off the sampling instants (K1), deviation in the time of a sampled edge
   (K2), deviation after the last expected bit (K3), after publication (K4), in `intr_done` (K5).
3. Query: cover `spec_viol && !chk_err && compared && !(K1 | K2 | K3 | K4 | K5)`. An unreached
   cover at depth N is the statement "every accepted, compared, specification-violating trace of
   the space deviates from the reference only in ways K1 to K5 describe". This is not true by
   construction, because the deviation bits are defined on the pins and the reference, not on the
   cover's own cells, and a sixth mechanism would be a witness.
4. The space must cover what the regression does: at least two patterns on the channel (state
   carried by the monitor), configuration changes between them, both channels, and bounds in
   which every expected bit count up to the bound is completed within the depth; with an
   induction or a k-liveness argument for `LEN`, `REPS`, `PREDIV` beyond the bound. None of this
   exists; the checker ports model one pattern (`FIDELITY.md`, Q13).

#### 3.3.4 Controls and limits

| Control | Stage | Result |
|---|---|---|
| Vacuity: an accepted trace with one compare that is clean in both oracle layers exists | every C stage, cover `c_clean` | reached (step 14 at the reference bounds); witness replayed: ACCEPT, `n_compared` = 1 |
| Universal form `c_few` | every C stage | reached: with free pins a trace need not end within the depth (the done interrupt may never rise). The emptiness of an unreached cell is a statement about traces that end within the depth. |
| Planted checker defect: a COPY of both ports with the per-bit comparison removed (`build/formal_pattgen/ctl_models/`; the statement `if (sbit != data[bc_l_n]) bad_n = 1'b1;`) | `cc_m`, `cc_e` (bounds of the reference stages, depth 28) | The cell DATA_SAMPLED, unreached with the real ports at these bounds, is reached at step 14. The real classes REJECT that witness (`pattgen_scoreboard.sv:260`, earlgrey `:207`; `cc_m_trace17.txt`, `cc_e_trace19.txt`), as do the unmodified Python ports. |
| Mutant controls (Section 3.4) | `ctl_bit_order`, `ctl_short` | every activated configuration is rejected by the real classes |
| Independent re-execution (`docs/AUDIT_E06.md`, Section 1) | 154 stored witnesses of 16 stages | all reproduce the stored verdict, `n_compared` and REQ ids |

Limits.

1. The group of a cell is the oracle's attribution of the first violation and names the
   requirements the last surviving readings needed. It does not separate mechanisms: a cell can
   hold witnesses of two trigger variants, and one variant (K2b) appears in different cells at
   different bounds.
2. No completeness is claimed for the mechanism list. Nothing is guaranteed in the escape
   direction beyond the emptiness of individual cells at the reference bounds (Section 3.3.2,
   item 8).
3. After the first violation the pins of a witness are unconstrained; the witnesses are evidence
   for the cell, not illustrations of a design fault.
4. `c3_*` is not a `NORACE` stage; 13 (master) and 11 (earlgrey) of its witnesses are
   race-dependent. The witnesses of IDLE_PRECFG and DONE_PRECFG are not.
5. The widened stages reach their full depth (44) in 353 s (`c5_m_reg`, rerun alone with a 1500 s
   limit; the first run under load stopped at step 43 after 600 s) and 591 s (`c5_e_reg`).
   `REPS` > 1, `PREDIV` > 1 and `LEN` > 3 are not explored in this direction.
6. One pattern, channel 0. The checker ports do not model a second pattern.

### 3.4 Realisation of the mechanisms as RTL mutants

#### 3.4.1 Single-pattern campaign

Command: `.venv/bin/python experiments/e06_pattgen.py mutants --n 200 --seed 6` (verified,
2026-11-23, rerun for this revision; `results/e06/mutants.json`, one example trace per mutant and
version in `results/e06/mutants/`). Each mutant is the unmodified `pattgen_chan.sv` of its version
with one textual substitution, with two exceptions: `pda_after_dis` (two substitutions and an
added state flop) and `done_early` (six added lines: a combinational term, a flop and an edge
detector replace the event). Source: `harness/formal_pattgen/make_mutants.py`;
`rtl_harness/pattgen/mutants/e06_<name>_<m|e>/MUTATION.txt`. The same 200 regression-range
configurations (Section 3.1, space `reg`) are used for every mutant of a version, with `en_at`
15..29, clear lag 3..8 and disable lag clear + 2..8. Mutant and unmodified RTL are simulated with
the same configuration and schedule; the oracle uses the documentation of the version and
`PREDIV_W = 5`; the replay uses its default plan (done read two lines after the first `intr_done`
line; master: agent update on line 12, and separately on line 14). Every trace is one pattern on
channel 0.

An escape is counted when the mutant's trace is specification-violating, the baseline trace is
specification-clean (under `LAT_OPEN = 0`, hence under both settings) and accepted by the real
classes, and the real classes accept the mutant's trace with `n_compared` >= 1 and
`sequence_order_ok` = true. An escape is race-dependent when `pda` changes on the line of a
sampling edge of its trace. The audit columns are the re-measurement of `docs/AUDIT_E06.md`,
Section 4, on fresh configurations (100, or 40 for `pda_half` and `pcl_idle_end`; seed strings
`audit0611`, `audit0611b`; `en_at` 13..29); in every escape of the audit the compared item is the
complete expected pattern. Plausibility: assessment of the audit (Section 4, item 4);
`pda_glitch` is assessed by the author.

| Mutant | Mechanism | Plausibility | Version | Activated | Real classes accept / reject | Escapes, default: this report (of 200) | audit | Escapes, `LAT_OPEN = 0`: this report | audit | Race-dependent escapes: this report | audit | Counted as realisation |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `pcl_period` | K2 | plausible single fault (off by one) | master | 200 | 200 / 0 | 164 (82 %) | 77 of 100 | 189 (94 %) | 93 of 100 | 0 | 0 | yes |
| `pcl_period` | K2 | plausible single fault (off by one) | earlgrey | 200 | 200 / 0 | 167 (84 %) | 77 of 100 | 190 (95 %) | 94 of 100 | 0 | 0 | yes |
| `pcl_first_half` | K2 | semi-contrived (single site, conditional on a second signal) | master | 127 | 200 / 0 | 32 (16 %) | 18 of 100 | 47 (24 %) | 31 of 100 | 0 | 0 | yes |
| `pcl_first_half` | K2 | semi-contrived (single site, conditional on a second signal) | earlgrey | 140 | 200 / 0 | 43 (22 %) | 18 of 100 | 65 (32 %) | 29 of 100 | 0 | 0 | yes |
| `pda_half` | K1 | contrived; every escape is race-dependent | master | 200 | 200 / 0 | 197 (98 %) | 39 of 40 | 197 (98 %) | 39 of 40 | 197 | 39 | no: every escape race-dependent |
| `pda_half` | K1 | contrived; every escape is race-dependent | earlgrey | 200 | 200 / 0 | 195 (98 %) | 39 of 40 | 195 (98 %) | 39 of 40 | 195 | 39 | no: every escape race-dependent |
| `pda_glitch` | K1 | contrived (data inversion keyed to the divider state) | master | 127 | 200 / 0 | 115 (58 %) | not measured | 127 (64 %) | not measured | 0 | - | yes |
| `pda_glitch` | K1 | contrived (data inversion keyed to the divider state) | earlgrey | 140 | 200 / 0 | 128 (64 %) | not measured | 140 (70 %) | not measured | 0 | - | yes |
| `extra_rep` | K3 | plausible single fault | master | 200 | 200 / 0 | 158 (79 %) | 81 of 100 | 189 (94 %) | 98 of 100 | 0 | 0 | yes |
| `extra_rep` | K3 | plausible single fault | earlgrey | 200 | 200 / 0 | 161 (80 %) | 72 of 100 | 192 (96 %) | 91 of 100 | 0 | 0 | yes |
| `pda_idle_inv` | K1 | plausible single fault (inverted level) | master | 200 | 200 / 0 | 200 (100 %) | 100 of 100 | 200 (100 %) | 100 of 100 | 0 | 0 | yes |
| `pda_idle_inv` | K1 | plausible single fault (inverted level) | earlgrey | 200 | 200 / 0 | 200 (100 %) | 100 of 100 | 200 (100 %) | 100 of 100 | 0 | 0 | yes |
| `pcl_idle_end` | K3, K4 | semi-contrived (single site, conditional inversion) | master | 200 | 200 / 0 | 162 (81 %) | 36 of 40 | 200 (100 %) | 40 of 40 | 0 | 0 | yes |
| `pcl_idle_end` | K3, K4 | semi-contrived (single site, conditional inversion) | earlgrey | 200 | 200 / 0 | 108 (54 %) | 24 of 40 | 108 (54 %) | 24 of 40 | 0 | 0 | yes |
| `pcl_idle_polarity` | K3 | plausible (the earlgrey theory-of-operation reading of the idle clock) | master | 83 | 200 / 0 | 45 (22 %) | 27 of 100 | 83 (42 %) | 46 of 100 | 0 | 0 | yes |
| `pcl_idle_polarity`, agent update on line 14 | K3 | as above | master | 83 | 122 / 78 | 0 (0 %) | 0 of 100 | 5 (2 %) | 3 of 100 | 0 | 0 | see item 4 |
| `pcl_idle_polarity` | K3 | plausible (the earlgrey theory-of-operation reading of the idle clock) | earlgrey | 92 | 200 / 0 | 0 (0 %) | 0 of 100 | 0 (0 %) | 0 of 100 | 0 | 0 | no escape |
| `done_early` | K5 | constructed event (six added lines); the behaviour is a plausible fault | master | 200 | 152 / 48 | 152 (76 %) | 76 of 100 | 152 (76 %) | 76 of 100 | 1 | 0 | yes (1 race-dependent escape excluded) |
| `done_early` | K5 | constructed event (six added lines); the behaviour is a plausible fault | earlgrey | 200 | 154 / 46 | 154 (77 %) | 74 of 100 | 154 (77 %) | 74 of 100 | 0 | 0 | yes |
| `pda_after_dis` | K1 | contrived (two substitutions and an added state flop) | master | 200 | 200 / 0 | 162 (81 %) | 81 of 100 | 200 (100 %) | 100 of 100 | 0 | 0 | yes |
| `pda_after_dis` | K1 | contrived (two substitutions and an added state flop) | earlgrey | 200 | 200 / 0 | 163 (82 %) | 74 of 100 | 200 (100 %) | 100 of 100 | 0 | 0 | yes |
| `ctl_bit_order` | control | control | master | 63 | 137 / 63 | 0 (0 %) | not measured | 0 (0 %) | not measured | 0 | - | control |
| `ctl_bit_order` | control | control | earlgrey | 63 | 137 / 63 | 0 (0 %) | not measured | 0 (0 %) | not measured | 0 | - | control |
| `ctl_short` | control | control | master | 136 | 64 / 136 | 0 (0 %) | not measured | 0 (0 %) | not measured | 0 | - | control |
| `ctl_short` | control | control | earlgrey | 132 | 68 / 132 | 0 (0 %) | not measured | 0 (0 %) | not measured | 0 | - | control |

| Mutant | Substitution |
|---|---|
| `pcl_period` | divider rollover at `prediv_q + 1` |
| `pcl_first_half` | divider starts at 1 when `PREDIV` != 0 |
| `pda_half` | `pda` inverted while `pcl_int_q` = 0 |
| `pda_glitch` | `pda` inverted on the last line of each bit slot when `PREDIV` != 0 |
| `extra_rep` | repetition counter compared with `reps_q + 1` |
| `pda_idle_inv` | `pda` idles at the inverted `INACTIVE_LEVEL_PDA` |
| `pcl_idle_end` | `pcl` shows the inverted `INACTIVE_LEVEL_PCL` while `complete_q` is set |
| `pcl_idle_polarity` | `pcl` idles at `POLARITY` |
| `done_early` | done event at the start of the last bit slot |
| `pda_after_dis` | `pda` idles at the inverted inactive level once the channel has been enabled and disabled |
| `ctl_bit_order` (control) | bits sent from index `LEN` down to 0 |
| `ctl_short` (control) | completion one repetition early when `REPS` != 0 |

1. Baseline: 0 of 200 baseline traces is specification-violating and 0 is rejected, for every row.
   The audit reproduces the rates within sampling error (largest difference: `extra_rep`
   earlgrey, 72 % against 80.5 %, default setting).
2. The escape columns are bounded by the oracle's admissibility, not by the checker. The real
   classes accept every trace of `pcl_period`, `pcl_first_half`, `pda_glitch`, `extra_rep`,
   `pda_idle_inv`, `pcl_idle_end` and `pda_after_dis`. The gap between the default and the
   `LAT_OPEN = 0` column is the population in which the open-ended latency reading stays alive
   (`requirements.md`, 10.1). The lowest rate (`pcl_first_half`) measures how often a first half
   period that is one cycle short is distinguishable from an admissible start latency
   (`requirements.md`, 10.2), not how often the checker catches it (never).
3. `pda_half` is reclassified as race-dependent and removed from the realised count. The mutant
   inverts `pda` while `pcl_int_q` = 0, so `pda` returns to the correct value on the very line of
   every sampling edge: every one of its escapes (197 and 195 of 200; audit 39 of 39) changes `pda`
   on a sampling-edge line. Its acceptance rests on the convention of
   `harness/replay_pattgen/SAMPLING.md`, Section 2 (the monitor reads `pda` of the edge line),
   which was executed for Verilator and is a race between two continuous assignments in the
   original. The first revision did not flag this. The race-free variant `pda_glitch` inverts
   `pda` on the last line of each bit slot, which is a sampling-edge line only for `PREDIV` = 0,
   where the mutant is inactive: 0 race-dependent escapes; escapes in 115 (master) and 128 (earlgrey) of 200 (`LAT_OPEN = 0`:
   every activated configuration), all accepted with `n_compared` = 1. `pda_glitch` was not
   measured by the audit.
4. `pcl_idle_polarity` implements the reading of the earlgrey theory of operation (`pcl` follows
   `polarity` outside a pattern). It violates the master documentation after completion when
   `POLARITY` = 1 (REQ-07) and is no violation of the earlgrey documentation. In master it is
   accepted with the agent update on line 12 and rejected in 78 of the 83 activated configurations
   with the update on line 14 (the rise of `pcl` before the enable is then sampled with
   `cfg.polarity` = 0, the mechanism of F2). With the update on line 14 the escape count is 0
   under the default setting and 5 of 200 under `LAT_OPEN = 0` (audit: 0 and 3 of 100). The first
   revision stated "0" without the setting.
5. `done_early` is an escape in 76 % (master) and 77 % (earlgrey) of the configurations (audit: 76
   and 74 of 100). In the others the sequence's disable write, which follows the early done read,
   truncates the pattern; the monitor never publishes and `check_phase` reports a non-empty
   `exp_item_q` (`pattgen_scoreboard.sv:76`, earlgrey `:249`; `n_compared` = 0).
6. Controls: `ctl_bit_order` is rejected in all 63 activated configurations of each version
   (`pattgen_scoreboard.sv:260`, earlgrey `:207`); `ctl_short` in all 136 (master) and 132
   (earlgrey) activated configurations (`:76`, `:249`). No control mutant yields an escape.
7. `pda_idle_inv` is counted only through the 0-to-1 change of the pin after reset (Section 3.1,
   A7).
8. Not exercised: non-zero inactive levels (the 200 configurations follow the regression
   constraint).

#### 3.4.2 Second pattern on the same channel (replay-only)

Question (`docs/AUDIT_E06.md`, Section 2.3, item 4, by reading): does a single-pattern escape
survive a second pattern on the channel, given that the monitor carries state across patterns?
The audit expects `pcl_idle_end` with `POLARITY` = 1 to be caught (the falling `pcl` edge at the
disable is a selected edge) and considers detection of `pcl_idle_polarity` likely when
`POLARITY` changes between patterns.

Command: `.venv/bin/python harness/formal_pattgen/second_pattern.py --n 100 --seed 6` (verified,
2026-11-23; `results/e06/second_pattern.json`, examples in `results/e06/second/`).

Scope label: **replay-only**. A second pattern is outside the audited scenario of the checker
ports (`FIDELITY.md`, Q13) and of the oracle (`requirements.md`, X-02); neither is used on the
second pattern. The oracle judges the first pattern; the real classes run both.

| Item | Construction |
|---|---|
| RTL | A generated copy of `pattgen_rtl_wrap.sv` (`build/formal_pattgen/tb2/`; the original is not edited) with one more schedule input: `enable` is 1 again 10 lines after it fell, and the clear and disable lags apply again to the second done interrupt. Self-check: with the input 0 the copy reproduces `run_rtl.py` in 60 of 60 configurations. |
| Configuration | Unchanged between the patterns. A change is not expressible: a replay trace carries one configuration. |
| Sequence actions of the second pattern | As `pattgen_base_vseq.sv` issues them for an unchanged configuration: no `SIZE` and no `CTRL` configuration write (`csr_update` omits a write that equals the mirror, `csr_utils_pkg.sv:137`); `PREDIV`, `DATA_CH0_0`, `DATA_CH0_1` on lines F + 2, F + 4, F + 6 and `update_pattgen_agent_cfg` on line F + 7 (F = line on which `enable` fell); enable write on the second rise; done read two lines after the second done; clear and disable on the lines of the trace; `channel_done = 0` one line after each disable. `sequence_order_ok` = true in every run. |
| Sample | 100 regression-range configurations per version (generator of Section 3.4.1, seed string `6/second/<version>`), the same for every mutant. |
| Survives | The single-pattern trace is an escape, and the two-pattern trace is accepted with `n_compared` = 2. |

| Mutant | Version | Agent update (master) | Two-pattern traces | One pattern: escapes (default / `LAT_OPEN = 0`) | Two patterns: ACCEPT with `n_compared` = 2 / REJECT | Escapes surviving the second pattern (default / `LAT_OPEN = 0`) | Escapes caught at the second pattern (default / `LAT_OPEN = 0`) | `POLARITY` = 1: escapes (`LAT_OPEN = 0`), surviving, caught | Report line of the rejections |
|---|---|---|---|---|---|---|---|---|---|
| `baseline` | master | line 12 | 100 of 100 | 0 / 0 | 100 / 0 | 0 / 0 | 0 / 0 | 0, 0, 0 | - |
| `baseline` | earlgrey | - | 100 of 100 | 0 / 0 | 100 / 0 | 0 / 0 | 0 / 0 | 0, 0, 0 | - |
| `pcl_period` | master | line 12 | 100 of 100 | 82 / 96 | 100 / 0 | 82 / 96 | 0 / 0 | 54, 54, 0 | - |
| `pcl_period` | earlgrey | - | 100 of 100 | 85 / 96 | 100 / 0 | 85 / 96 | 0 / 0 | 45, 45, 0 | - |
| `pcl_first_half` | master | line 12 | 100 of 100 | 26 / 37 | 100 / 0 | 26 / 37 | 0 / 0 | 37, 37, 0 | - |
| `pcl_first_half` | earlgrey | - | 100 of 100 | 23 / 32 | 100 / 0 | 23 / 32 | 0 / 0 | 32, 32, 0 | - |
| `pda_half` | master | line 12 | 100 of 100 | 97 / 97 | 100 / 0 | 97 / 97 | 0 / 0 | 55, 55, 0 | - |
| `pda_half` | earlgrey | - | 100 of 100 | 97 / 97 | 100 / 0 | 97 / 97 | 0 / 0 | 48, 48, 0 | - |
| `pda_glitch` | master | line 12 | 100 of 100 | 55 / 60 | 100 / 0 | 55 / 60 | 0 / 0 | 37, 37, 0 | - |
| `pda_glitch` | earlgrey | - | 100 of 100 | 56 / 63 | 100 / 0 | 56 / 63 | 0 / 0 | 32, 32, 0 | - |
| `extra_rep` | master | line 12 | 100 of 100 | 75 / 96 | 100 / 0 | 75 / 96 | 0 / 0 | 52, 52, 0 | - |
| `extra_rep` | earlgrey | - | 100 of 100 | 80 / 95 | 100 / 0 | 80 / 95 | 0 / 0 | 43, 43, 0 | - |
| `pda_idle_inv` | master | line 12 | 100 of 100 | 100 / 100 | 100 / 0 | 100 / 100 | 0 / 0 | 56, 56, 0 | - |
| `pda_idle_inv` | earlgrey | - | 100 of 100 | 100 / 100 | 100 / 0 | 100 / 100 | 0 / 0 | 48, 48, 0 | - |
| `pcl_idle_end` | master | line 12 | 100 of 100 | 76 / 100 | 62 / 38 | 44 / 62 | 32 / 38 | 56, 18, 38 | pattgen_scoreboard.sv:260 |
| `pcl_idle_end` | earlgrey | - | 100 of 100 | 52 / 52 | 65 / 35 | 52 / 52 | 0 / 0 | 0, 0, 0 | pattgen_scoreboard.sv:207 |
| `pcl_idle_polarity` | master | line 12 | 100 of 100 | 32 / 56 | 100 / 0 | 32 / 56 | 0 / 0 | 56, 56, 0 | - |
| `pcl_idle_polarity` | earlgrey | - | 100 of 100 | 0 / 0 | 100 / 0 | 0 / 0 | 0 / 0 | 0, 0, 0 | - |
| `done_early` | master | line 12 | 100 of 100 | 84 / 84 | 84 / 16 | 84 / 84 | 0 / 0 | 48, 48, 0 | pattgen_scoreboard.sv:260, pattgen_scoreboard.sv:76 |
| `done_early` | earlgrey | - | 100 of 100 | 74 / 74 | 74 / 26 | 74 / 74 | 0 / 0 | 37, 37, 0 | pattgen_scoreboard.sv:207, pattgen_scoreboard.sv:249 |
| `pda_after_dis` | master | line 12 | 100 of 100 | 76 / 100 | 100 / 0 | 76 / 100 | 0 / 0 | 56, 56, 0 | - |
| `pda_after_dis` | earlgrey | - | 100 of 100 | 81 / 100 | 100 / 0 | 81 / 100 | 0 / 0 | 48, 48, 0 | - |
| `ctl_bit_order` | master | line 12 | 100 of 100 | 0 / 0 | 55 / 45 | 0 / 0 | 0 / 0 | 0, 0, 0 | pattgen_scoreboard.sv:260 |
| `ctl_bit_order` | earlgrey | - | 100 of 100 | 0 / 0 | 73 / 27 | 0 / 0 | 0 / 0 | 0, 0, 0 | pattgen_scoreboard.sv:207 |
| `ctl_short` | master | line 12 | 100 of 100 | 0 / 0 | 36 / 64 | 0 / 0 | 0 / 0 | 0, 0, 0 | pattgen_scoreboard.sv:76 |
| `ctl_short` | earlgrey | - | 100 of 100 | 0 / 0 | 39 / 61 | 0 / 0 | 0 / 0 | 0, 0, 0 | pattgen_scoreboard.sv:249 |
| `pcl_idle_polarity` | master | line 14 | 100 of 100 | 0 / 2 | 46 / 54 | 0 / 2 | 0 / 0 | 2, 2, 0 | pattgen_scoreboard.sv:260 |
| `pcl_idle_end` | master | line 14 | 100 of 100 | 76 / 100 | 62 / 38 | 44 / 62 | 32 / 38 | 56, 18, 38 | pattgen_scoreboard.sv:260 |

Results (verified by the command above; replay-only).

1. Baseline: the unmodified RTL with two patterns is accepted in 100 of 100 configurations per
   version with `n_compared` = 2. Controls: `ctl_bit_order` and `ctl_short` yield no escape.
2. `pcl_idle_end`, master. Of its 100 single-pattern escapes (`LAT_OPEN = 0`; 76 under the default
   setting), 38 are rejected at the second pattern (`pattgen_scoreboard.sv:260`, item mismatch) and
   62 survive (default setting: 32 caught, 44 survive). The split is by `POLARITY`:
   * `POLARITY` = 0 (44 configurations): all survive. The mutant leaves `pcl` high after
     completion and lets it fall at the disable; the falling edge is not the selected edge.
   * `POLARITY` = 1 (56 configurations): 38 caught, 18 survive. The fall of `pcl` at the disable is
     a selected edge after publication; its bit (`pda` at the inactive level 0) becomes the first
     bit of the second pattern's item, which is then shifted by one (example
     `results/e06/second/pcl_idle_end_master_lag0_ex.txt`: first item `01010101100`, equal to the
     expectation; second item `00101010110`). The 18 survivors equal in number the `POLARITY` = 1
     configurations whose pattern is all-zero (18), for which a shift by a leading 0 changes
     nothing.
   The audit's reading is confirmed for `POLARITY` = 1 with a pattern that is not all-zero, and
   not for `POLARITY` = 0. The agent-update line (12 or 14) makes no difference.
3. `pcl_idle_end`, earlgrey. Its 52 single-pattern escapes all have `POLARITY` = 0 (with
   `POLARITY` = 1 the level is admitted by the earlgrey documentation) and all 52 survive. The
   35 rejections at the second pattern are `POLARITY` = 1 configurations, which are not
   documentation violations for earlgrey.
4. `pcl_idle_polarity`, master, unchanged configuration. All 56 single-pattern escapes
   (`LAT_OPEN = 0`; 32 default) survive the second pattern with the agent update on line 12; with
   the update on line 14, 2 escapes (`LAT_OPEN = 0`), both surviving. With an unchanged
   `POLARITY` the idle level of `pcl` does not move between the patterns, so no edge arises. The
   case the audit names, a change of `POLARITY` between two patterns, is **not tested**: it is not
   expressible in the replay trace format. The audit's expectation that the mutant is likely
   caught in a multi-pattern test is neither confirmed nor refuted.
5. Every other mutant (`pcl_period`, `pcl_first_half`, `pda_half`, `pda_glitch`, `extra_rep`,
   `pda_idle_inv`, `done_early`, `pda_after_dis`): every single-pattern escape survives the second
   pattern (0 caught in every row), as the audit expected by reading.
6. Limits: one further pattern, the same configuration, the same channel, replay-only, sequence
   lines derived by reading; the end-of-test watchdog is not modelled; a regression test sends 10
   to 30 patterns over two channels with a new random configuration each. The figures are not
   regression escape rates.

### 3.5 Comparison with arXiv:2611.26588

Every statement about the paper is taken from `docs/PRIOR_ART_VERIFIED.md` (secondhand with
respect to this experiment; verified in that record against the primary source).

1. What the record contains about PATTGEN: the counts of Table I and Table II (124 bugs
   inserted, 16 candidate escapes, 8 confirmed, 8 reproduced), the count of documentation/RTL
   anomalies on the unmodified design (6), and one sentence on the scoreboard (Section 3.6): "The
   PATTGEN scoreboard compares only the serialized data bits and checks neither the clock
   divider's timing nor the idle output levels." The record states that the paper gives no
   derivation, file or line reference for that sentence, does not name the regression tests, and
   does not describe the individual mutants.
2. The paper studies `earlgrey_1.0.0` only. The comparison concerns the earlgrey results; the
   master results have no counterpart in the paper.
3. How the two blind spots were obtained here. They were not found unguided. The record with the
   paper's sentence was in the repository before the experiment; the assignment named the
   candidates (`pcl` period unchecked, idle levels and off-edge `pda` unchecked, done timing
   unchecked, nothing checked without a done read, bits after the expected length ignored); the
   partition was designed with a CLK group, an IDLE group and one state per phase of the monitor;
   and the mutants were written with the candidates in hand. What is blind-spot-agnostic is the
   query alone: its condition is "accepted, compared, and the documentation oracle reports a
   violation", the oracle was derived from the documentation only, and the solver reaches the
   cells CLK_* and IDLE_* without any constraint that points to them. The justified wording is:
   both stated blind spots are reproduced on the real classes by a query that does not encode
   them; the classification and the mutants were informed by candidates named beforehand.

| Statement of the paper | Result of this experiment (earlgrey) |
|---|---|
| "compares only the serialized data bits" | Consistent with mechanism K1 and with the controls (`cc_e`, `ctl_bit_order`, `ctl_short`). The only compared field is `data_q` (`pattgen_item.sv:6-10`; `pattgen_scoreboard.sv:205`). |
| "checks neither the clock divider's timing" | Reproduced: mechanism K2a. `pcl_period` is accepted in 100 of 100 fresh configurations of the audit with the full item compared. |
| "nor the idle output levels" | Reproduced: mechanism K1 (variants b, c, d) and K3b. `pda_idle_inv` is accepted in 100 of 100. The mutant `pcl_idle_polarity` is no violation of the earlgrey documentation. |

Beyond the sentence, for earlgrey:

| # | Result | Status |
|---|---|---|
| 1 | K1a: `pda` is unchecked between sampling edges. | Beyond the sentence for the behaviour; the mechanism is that of the idle-level blind spot. |
| 2 | K3a: activity after the expected number of bits is unobserved until the done read. | Beyond the sentence; confirmed. |
| 3 | K5: the time of the done interrupt is unchecked. | Beyond the sentence; confirmed with qualification. |
| 4 | K2b: a correct bit sequence that begins before the enable is accepted. | Beyond the sentence; not realised by a mutant. |
| 5 | K1d, K4: levels and edges after the done read. | Partly the idle-level blind spot itself. |
| 6 | F1, and the bounded statements G2 to G5 inside the corner `PREDIV` <= 1, `LEN` <= 3, `REPS` <= 1 of the regression range. | Outside the paper's subject; F1 is an upstream-documented limitation. |
| 7 | Single-pattern acceptance rates per design fault, and the effect of a second pattern. | The record contains no rates. |

Related fact about the master sequences (verified by the audit by reading): master
`pattgen_base_vseq.sv:172-173` obtains both field handles with the name `inactive_level_pcl_ch%0d`;
the master sequence never writes `INACTIVE_LEVEL_PDA` and writes `INACTIVE_LEVEL_PCL` with the
value randomised for `pda` (`:180-181`). Earlgrey sets both fields (`:117-118`).

Not claimed: that the 8 confirmed PATTGEN escapes of the paper fall into the mechanisms above, or
that any mechanism is absent from the paper's 16 candidates; the record contains no per-mutant
description. Not claimed: any relation between the 6 documentation/RTL anomalies the paper reports
for PATTGEN and Section 3.1; the record does not describe them.

### 3.6 Stage table

All stages: SymbiYosys cover mode, `smtbmc yices` (Yices 2.8.0, Yosys 0.71 in `tapeout-toolchain:20261123`), at most three solver processes of this experiment at a time. Wall times were measured under varying load from other jobs on the workstation (`b1_m` 334 s and `b1r_m` 41 s have the same depth and bounds). No stage is VOID. "Covers reached / unreached" counts every cover statement of the machine (per-cell covers, nominal-prefix covers, controls). The four `cx_*` stages are consistency checks only (Section 3.3.2, item 6). Records: `results/e06/stages/<stage>.json`; witnesses: `results/e06/witnesses/`.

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
| `c4_e` | `pg_conf_free` | eg | - | NODONE REG_RANGE CHECKER_EG | END=14 | 16 | yices | DONE | 4.4 | 2 / 1 | ACCEPTED WITHOUT COMPARE (NOT AN ESCAPE): 1; CONTROL WITNESS: 1 |
| `c4_m` | `pg_conf_free` | master | - | NODONE REG_RANGE | END=14 | 16 | yices | DONE | 6.6 | 2 / 1 | ACCEPTED WITHOUT COMPARE (NOT AN ESCAPE): 1; CONTROL WITNESS: 1 |
| `c5_e_reg` | `pg_conf_free` | eg | - | REG_RANGE NORACE NO_NOMINAL CHECKER_EG | MAX_LEN=3 MIN_LEN=2 END=42 | 44 | yices | DONE | 591.3 | 24 / 35 | CONFIRMED ESCAPE: 21; CONTROL WITNESS: 2 |
| `c5_m_reg` | `pg_conf_free` | master | - | REG_RANGE NORACE NO_NOMINAL | MAX_LEN=3 MIN_LEN=2 END=42 | 44 | yices | DONE | 353.1 | 22 / 37 | CONFIRMED ESCAPE: 19; CONTROL WITNESS: 2 |
| `cc_e` | `pg_conf_free` | eg | - | REG_RANGE NORACE NO_NOMINAL CHECKER_EG | END=26 | 28 | yices | DONE | 124.6 | 24 / 35 | CONFIRMED ESCAPE: 11; CONTROL WITNESS: 2; NOT CONFIRMED: 10 |
| `cc_m` | `pg_conf_free` | master | - | REG_RANGE NORACE NO_NOMINAL | END=26 | 28 | yices | DONE | 168.7 | 22 / 37 | CONFIRMED ESCAPE: 7; CONTROL WITNESS: 2; NOT CONFIRMED: 12 |
| `cx_e_reg` | `pg_conf_free` | eg | - | REG_RANGE NORACE REST_ONLY CHECKER_EG | XMASK=56'h007a07260f0c1c END=28 | 30 | yices | DONE | 77.5 | 2 / 1 | CONTROL WITNESS: 2 |
| `cx_e_reg_lb` | `pg_conf_free` | eg | - | REG_RANGE NORACE REST_ONLY LAT0 CHECKER_EG | XMASK=56'h007a07260f0c1c END=28 | 30 | yices | DONE | 24.9 | 2 / 1 | CONTROL WITNESS: 2 |
| `cx_m_reg` | `pg_conf_free` | master | - | REG_RANGE NORACE REST_ONLY | XMASK=56'h007a04260f0c1c END=28 | 30 | yices | DONE | 84.0 | 2 / 1 | CONTROL WITNESS: 2 |
| `cx_m_reg_lb` | `pg_conf_free` | master | - | REG_RANGE NORACE REST_ONLY LAT0 | XMASK=56'h007a04260f0c1c END=28 | 30 | yices | DONE | 24.3 | 2 / 1 | CONTROL WITNESS: 2 |

### 3.7 Claims a paper may make

From `docs/AUDIT_E06.md`, Section 8. Each claim is for the unmodified `pattgen_monitor` and
`pattgen_scoreboard` classes in the reduced replay environment (TL-UL agent, sequences and
`cip_base_scoreboard` stubbed), one pattern on channel 0, both pinned versions unless stated. None
is established in the dvsim bench.

| # | Claim |
|---|---|
| 1 | Baseline: in 280 regression-range configurations and 60 further configurations of the audit the unmodified RTL of both versions shows no violation of the documentation oracle and is accepted with one item compared; the 1200 calibration configurations of Section 3.1 show no violation. |
| 2 | The pre-divider check of the monitor (`mon_pcl`) is dead code: `chk_prediv` is set by no block-level file. A design whose `pcl` half period is one cycle too long is accepted in 100 of 100 regression-range configurations per version, with the complete pattern compared; in 77 % (93 to 94 % with the bounded-latency reading) the trace violates the documentation under every admitted reading. |
| 3 | A design that sends the pattern one time too often is accepted in 100 of 100 configurations (documentation violation in 72 to 81 %, 91 to 98 % with the bounded-latency reading). |
| 4 | The pins are read only at the selected `pcl` edge. Consequences confirmed on the real classes: a `pda` glitch between two edges; a `pda` level other than the inactive level before the enable (100 of 100 for a design with the inverted level), after completion and after the disable. These are one mechanism. |
| 5 | The time of the done interrupt is not checked: a design that raises it at the start of the last bit slot, before the last sampling edge, is accepted in about three quarters of the configurations (76 and 74 of 100); in the remainder the sequence's disable truncates the pattern and `check_phase` reports the unmatched expectation. |
| 6 | A complete, correct pattern that begins before the enable is accepted (constructed traces; no design fault realised). |
| 7 | Five mechanisms, not eight classes; no completeness of the list. |
| 8 | The checker rejects the unmodified RTL when `INACTIVE_LEVEL_PCL` = 1 and `POLARITY` = 0 (both versions), and in master when `INACTIVE_LEVEL_PCL` = 1, `POLARITY` = 1 and the agent configuration is updated two or more lines after the `CTRL` write returns. The cause is the monitor, which has no enable input. Upstream marks the inactive-level feature as unsupported by the scoreboard (`TODO(#23219)`) and disables scoreboard and monitor in the one test that uses it; the false alarms are not reachable by the regression and are not new defects. |
| 9 | The bounded statements of Section 3.2.3, in that wording. |
| 10 | Both blind spots that the prior art states for PATTGEN are reproduced on the real classes by a query that does not encode them, with acceptance rates per design fault, which the prior art does not give. |

Claims a paper may not make from E06: that eight escape classes were found; that the enumeration
is closed in any sense; that the classes were found unguided; that the measured rates are
regression escape rates (the regression sends 10 to 30 patterns per test over two channels); that
E6 is an escape; that `pda_half` realises K1a independently of a simulator race; that the
guarantees cover the regression range.

Addition from Section 3.4.2 of this revision (replay-only, not audited): a second pattern with the same configuration on the same channel catches the mutant `pcl_idle_end` in the master configurations with `POLARITY` = 1 and a pattern that is not all-zero (38 of its 100 single-pattern escapes) and no escape of any other mutant; `pcl_idle_polarity` under a change of `POLARITY` between patterns is untested.

## 4. Corrections to earlier claims

Corrections 1 to 3 concern other components; corrections 4 to 16 correct the first revision of
this report after `docs/AUDIT_E06.md`.

| # | Earlier claim (where it was made) | Correction | Evidence |
|---|---|---|---|
| C1 | `rtl_harness/pattgen/run_rtl.py`: `--en-at` minimum 12 (`EN_AT_MIN = 12`); `rtl_harness/pattgen/README.md`, Section 3, item 3: "Consecutive writes are two cycles apart, the minimum of `tlul_adapter_reg`." | The two statements disagree. `en_at` = 12 places the enable write one cycle after the `CTRL` configuration write; the bus minimum gives `en_at` >= 13. The file is not edited (outside this assignment). | Section 3.1, A4; audit 6.1 |
| C2 | `harness/replay_pattgen/README.md`, Section 6.2: `x25` and `x26` are rejected for master with `--agent-cfg-lag 2`. | Confirmed and made exact: the boundary is the line of the pin reaction (line 13); earlgrey has no such timing. | Section 3.2.2, F2 |
| C3 | `checker_models/pattgen/FIDELITY.md`, Section 8.1, H9: "no class isolates it" (edges after publication start a new item that is never published or reported). | Executed for two patterns: the stale bit enters the item of the next pattern on the channel and is reported there as a mismatch (Section 3.4.2, `pcl_idle_end`). For the last pattern it is unreported. | Section 3.4.2 |
| C4 | First revision, 3.3.3: eight escape classes E1 to E8. | Seven classes survive as escapes and are five mechanisms (K1 to K5); E2 = E4 (K1); E8 is E1 before the enable (K2); E7 splits into K1 (`pda`) and K4 (`pcl`). | Section 3.3.3; audit 3.1 |
| C5 | First revision, 3.3.3 and 3.5: E6 (no done read) is an escape class, "confirmed at checker level". | Refuted as an escape: nothing is compared, and the sequence loops until a done read, so the test ends by timeout. Removed from the escape count; recorded as a property of the scoreboard. | Section 3.3.3; audit 2.1 |
| C6 | First revision, 3.3.2 item 6 and final summary: "Closure by exclusion at the reference bounds". | True by construction; `c_esc_rest` restates the unreached cell covers of the same stage. At least 24 of 56 cells are structurally empty. Nothing is guaranteed in the escape direction beyond per-cell emptiness at the reference bounds. | Section 3.3.2, items 6 to 8 |
| C7 | First revision, 3.3.3: "Every class was found by the cover statements without guidance"; 3.5, column "Found unguided". | The classes are the monitor-state axis of the partition and the candidates were named in the assignment. Only the query is blind-spot-agnostic. | Sections 3.3.3, 3.5 item 3 |
| C8 | First revision, 3.3.3: "every mutant below produces its escape in regression-range configurations with the regression's register sequence". | The configurations are in the regression range; the trace is a single pattern on channel 0, whereas the regression sends 10 to 30 patterns over two channels. The rates are single-pattern acceptance rates. | Sections 3.3.3, 3.4.2 |
| C9 | First revision, 3.4: `pda_half` realises E2 in 197 and 195 of 200 configurations. | Every escape of `pda_half` changes `pda` on the line of a sampling edge and is race-dependent (`SAMPLING.md`, Section 5, item 4). It is removed from the realised count. The race-free variant `pda_glitch` is measured instead. | Section 3.4 |
| C10 | First revision, 3.4: "Each mutant is one textual substitution". | Incorrect for `pda_after_dis` (two substitutions and an added state flop) and misleading for `done_early` (six added lines). Plausibility assessment added. | Section 3.4 |
| C11 | First revision, 3.4 item 3 and 3.3.3: `pcl_idle_polarity` gives 0 escapes with the agent update on line 14. | Holds for the default latency setting only; with `LAT_OPEN = 0` this report's campaign gives 5 of 200 and the audit 3 of 100. | Section 3.4 |
| C12 | First revision, 3.2.3 and 3.5: "bounded guarantee inside the regression range"; "outside F1 and F2". | A corner of the regression range (`PREDIV` <= 1 to 3, `LEN` <= 1 to 3, `REPS` <= 1), single first pattern, channel 0, `cfg_oob` and `scn_oob` low; "outside the two configuration regions", which contain accepted traces. | Section 3.2.3 |
| C13 | First revision, 3.2.2: F1 and F2 presented as false-alarm classes "found unguided". | Known upstream limitation (`TODO(#23219)`), reproduced and characterised; not a new finding. All-zero patterns in the F1 region are accepted. "Two classes" is a lower bound. | Section 3.2.2 |
| C14 | First revision, 3.1 A4: `en_at` = 12 is a harness artifact. | Also an inconsistency inside the oracle, with zero margin at `en_at` = 13; and the oracle does not judge a level before the enable (A7). | Section 3.1 |
| C15 | First revision, 3.3.3 E7: "Nothing is observed after the item is published". | Not exact: `pattgen_monitor.sv:113-119` observes pin changes at the end of the run phase; bits sampled after publication enter the next pattern's item. | Sections 3.3.3, 3.4.2 |
| C16 | First revision, 3.3.3 E8: "Reached with `LEN` 2..3; the cell is unreached at `LEN` <= 1" read as a property of the class. | The mechanism (K2b) exists at `LEN` <= 1 inside START_SAMPLED and CLK_SAMPLED; only the attribution changes. | Section 3.3.3 |

## 5. Open items

1. Not yet established: any result of this report in the full dvsim bench. Required: simulation
   of the OpenTitan PATTGEN bench with a simulator that runs it.
2. Not yet established: the order of the pin update and of `update_pattgen_agent_cfg` when both
   fall into one time step (master, *d* = 1; `FIDELITY.md`, Q2). Required: item 1.
3. Not covered: the error-injection flow of `pattgen_error_vseq` (`err_inj`; `FIDELITY.md`, H10,
   H11, Q10). Required: an extension of the replay engine, then a stage with a free `err_inj`.
4. Not covered by the formal stages or the checker ports: a second pattern on the same channel
   (state carried by the monitor, `pattgen_monitor.sv:46-49`). Section 3.4.2 measures it on the
   real classes only, for an unchanged configuration. Not covered at all: a configuration change
   between two patterns (the replay trace format has one configuration), channel 1, both
   channels, a reset inside the trace, a configuration write while the channel is enabled.
   Required: a multi-pattern scenario in the interface, the ports and the replay engine.
5. Not modelled: the end-of-test watchdog of the monitor (`pattgen_monitor.sv:113-119`;
   `dv_base_monitor.sv:59-99`; `FIDELITY.md`, Q8). The mutants `pda_idle_inv`, `pda_after_dis`,
   `pcl_idle_polarity` change a pin at the latest two cycles after the last disable write and
   leave it at 1; whether the watchdog then blocks the end of the test is open. It can only
   remove escapes.
6. Not established: completeness of the mechanism list; any guarantee in the escape direction
   (Section 3.3.2, item 8). Required: the query design of Section 3.3.3.
7. Not established: the escape-direction cells for `LEN` > 3, `REPS` > 1, `PREDIV` > 1.
8. Not realised as an RTL mutant: K2b (pattern before the enable).
9. Not checked: the six documentation/RTL anomalies that arXiv:2611.26588 reports for PATTGEN.
10. Requested, not applied: the oracle corrections of Section 3.1.
11. Not established: reachability of F1 and F2 beyond the first pattern after reset (a change of
    `INACTIVE_LEVEL_PCL` between two patterns), and in the scoreboard-disabled tests
    (`pattgen_inactive_level`; `pattgen_common_vseq.sv:11` also runs with `+en_scb=0`).
12. Not audited: Section 3.4.2 (second pattern), the mutant `pda_glitch`, and this revision.

## 6. Next steps

1. Lead: update `README.md` Section 4 (PATTGEN: product machines delivered, E06 recorded and
   audited, revision 2), `MEMORY.md` (pitfalls: `en_at` = 12; scratch-file names shared between
   concurrent validators; partition covers restate themselves under exclusion), `AGENTS.md`
   Sections 5 and 7.
2. Oracle owner: decide the requested corrections of Section 3.1; obtain an independent audit of
   oracle revision 2.
3. PATTGEN infrastructure owner: raise `EN_AT_MIN` to 13 in `rtl_harness/pattgen/run_rtl.py`
   (Correction C1); extend the replay engine and the trace format to several patterns with their
   own configurations and to `cfg.error_injected` (Open items 3, 4).
4. Checker-port owner: model a second pattern (`FIDELITY.md`, Q13), so that Section 3.4.2 can be
   repeated in the product machine.
5. E06 agent: implement the guarantee query of Section 3.3.3 once item 4 exists.
