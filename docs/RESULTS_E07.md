# Session report: E07, conformance of the OpenTitan SPI Host UVM checker with the documentation

Date: 2026-11-24. Author: agent (experiment E07). Commit range: uncommitted.

Status: **not audited.** Every mechanism listed as confirmed is replay-confirmed on the real,
unmodified SPI Host monitor and scoreboard classes in the reduced environment of
`harness/replay_spi_host/` (TL-UL agent, sequences and `cip_base_scoreboard` stubbed), in scenario
v1 of `harness/spi_host/SCENARIO.md`: Standard mode, one chip-select, one or two single-segment
commands, `CSAAT` = 0, `LEN` in {0, 1, 3}, `CLKDIV` in 0..1, `CSN*` in 0..3. Nothing is established
in the dvsim bench. The oracle is revision 2 of `spec_spi_host/`, which has no independent audit
(`spec_spi_host/AUDIT_01.md` covers revision 1). Evidence labels follow `AGENTS.md`, Section 3.1.

## 1. Objective

Compose the SPI Host components (documentation-only oracle `spec_spi_host/`, checker ports
`checker_models/spi_host/`, replay engine `harness/replay_spi_host/`, RTL harness
`rtl_harness/spi_host/`) into product machines and search, in both directions, for traces on which
the SPI Host UVM checker (monitor plus scoreboard) disagrees with the documentation, at both pinned
versions: `master` (lowRISC/opentitan@d19cc6e4) and `earlgrey_1.0.0` (@5f6c2406, the version
studied by arXiv:2611.26588). Completion criterion: a calibration table per version; a mechanism
table per direction and version in which every confirmed entry is confirmed on the real classes;
a stage table with depth, solver and wall time; vacuity and planted-defect controls; the table of
dead and vacuous checks; a comparison with the prior art restricted to the verified record; the
bounded statements obtained; and the list of requested oracle corrections.

## 2. Work performed

1. Read the components, their fidelity documents and the method template (`docs/RESULTS_E06.md`
   revision 2, `docs/AUDIT_E04.md`, `docs/AUDIT_E05.md`, `docs/AUDIT_E06.md`). No file under
   `spec_spi_host/`, `checker_models/`, `harness/replay_spi_host/`, `rtl_harness/spi_host/*.sv|*.py`
   was edited.
2. Created `harness/formal_spi_host/`: `sp_conf_rtl.sv` (completeness query, real RTL in the loop),
   `sp_conf_free.sv` (soundness query, free pins, one cell per requirement), `run_sp.py`
   (SymbiYosys runner; a run whose logs contain "has no driver", "implicitly declared" or an
   undriven bit other than the top-level clock is VOID), `e07lib.py` (shared helpers, private
   scratch files), `e07_classes.py` (directed deviation classes), `make_mutants.py` (generator of
   the RTL mutants), `eg_unused_prims.v` (Section 3.0, item 4).
3. Created `experiments/e07_spi_host.py` (driver) and `experiments/e07_stages.py` (stages:
   `calib`, `classes`, `mutants`, `controls`, `races`, `sweep`, `formal`, `fixup`, `simvac`,
   `report`).
4. Calibrated the oracle and the real classes against the unmodified RTL of both versions
   (Section 3.1).
5. Read the two independent audits that arrived during the session
   (`checker_models/spi_host/AUDIT_01.md`, `harness/replay_spi_host/AUDIT_01.md`; both "fit with
   listed corrections") and applied their corrections to the product machines and to the counting
   rules (Section 3.0, item 6). The calibration, the directed classes, the mutant campaign and the
   controls were then run again on revision 2 of the ports and on the corrected replay engine; the
   numbers of this report are those of the second run.
6. Ran the formal stages of Sections 3.2 and 3.3 in the image `tapeout-toolchain:20261123`, at most
   three solver processes at a time, and validated every counterexample for which the solver
   produced a trace (Sections 3.2.2 and 3.3.2 name the three that have none).
7. Created 26 mutant directories `rtl_harness/spi_host/mutants/e07_<name>_<m|e>/` (13 mutations,
   each on the master and on the earlgrey RTL; `base.txt`, `MUTATION.txt`) and ran the realisation
   campaign of Section 3.4.
8. Replayed every race-flagged, accepted, violating trace of the classes and of the mutant
   campaign under the six pin orders of the replay engine's race control (`races`,
   `results/e07/races.json`).
9. Simulated every `CONFIGOPTS` value of the slice in the regression-exact sub-slice on the
   unmodified RTL and replayed the recordings (`sweep`, `results/e07/sweep.json`), and simulated
   the corner configuration of each universal stage (`simvac`).
10. Two instances of this agent ran on the same directories from the lead's mid-task message on
   (`harness/formal_spi_host/TWO_INSTANCES_NOTE.txt`). One ran the formal driver and the stage
   definitions; the other the race replays and the composition of this report from shared section
   drafts under `build/formal_spi_host/`. Three scratch files were overwritten by the other
   instance once each (`assemble.py`, `sec37.md`, this report at 07:39) and were restored or
   rewritten; no file under `results/e07/` was written by both. Every number of this report is
   regenerated from `results/e07/` or was checked against it by the instance that wrote it.
11. Wrote `results/e07/`: `calib_*.json`, `classes_*.json`, `mutants_*.json`, `controls.json`,
   `stages/*.json`, `witnesses/` (trace of every counterexample), `classes/` and `mutants/`
   (example traces), `tables.md` (generated by `e07_spi_host.py report`).

`README.md`, `MEMORY.md` and `AGENTS.md` are not updated; Section 6 lists the entries they need.

## 3. Results

### 3.0 Method

1. **Machines.** Solver step 0 is the reset step. Bookkeeping registers are cleared before trace
   line 0.

   | Machine | Pins | Free | Assumed |
   |---|---|---|---|
   | `sp_conf_rtl` | driven by the unmodified `spi_host` top with its register block and TL-UL interface through `spi_host_rtl_wrap` (export build, sv2v 0.0.13 translation; `rtl_harness/spi_host/SV2V_CHECK.txt`: 300 of 300 configurations identical per version) and `spi_dev_model` | `CONFIGOPTS`; watermarks and enables of the preamble; one or two commands (`LEN`, direction, TXDATA word); request line of each write; read lag; end-of-test gap; device mode and 64 device bits | the bounds of the stage only. **No flag of the port or of the oracle is assumed**: `cfg_oob`, `scn_oob`, `race_id`, the oracle's `cfg_oob`, the stall bits and the harness error flags are assertions (`a_port_oob`, `a_orc_oob`, `a_race`, `a_stall`, `a_harness`). The preamble (six register writes) is executed by the wrapper inside the solver run; trace line 0 is solver step 26. The environment is the synthesizable form of `rtl_harness/spi_host/trace_tb.sv`. |
   | `sp_conf_free` | `sck`, `csb`, `sd_o`, `sd_en`, the device level on `sd[1]` and `STATUS.ACTIVE` free on every line; wiring W1 to W3 of `INTERFACE_CHECKER.md` 1.2 | `CONFIGOPTS`; all events with their data | `!cfg_oob` of the oracle (device assumption included); `!cfg_oob`, `!scn_oob` and `race_id == 0` of the port; `st_txstall = st_rxstall = 0`; the *r*-th RXDATA read only after the rising edge of `csb` that ends the transaction of the *r*-th bidirectional command, and as many reads as bidirectional commands at the end of the test |

2. **Solver.** The first attempt used SymbiYosys cover mode with `smtbmc yices`, as E06 did. On
   `sp_conf_rtl` one step cost 14 s at step 29 (the trace begins at step 26); on `sp_conf_free`
   depth 44 cost 581 s. Both machines were therefore rewritten as negated assertions (define
   `AS_ASSERT`) and run in SymbiYosys bmc mode with `abc bmc3` (SAT) inside the image; a failing
   assertion is replayed by `smtbmc yices` (`aigsmt`). The design is lowered to gates in the
   script (`flatten; memory_map; opt -fast; techmap; opt -fast; setundef -anyseq; opt_clean`); an
   `x` constant becomes a free input, which can add behaviour and cannot remove any. In
   `sp_conf_free` each cell is one run (parameter `P_TGT`): FAIL means the cell is inhabited and
   the counterexample is the witness; PASS at depth *N* means the cell is empty within *N* steps.
   Tool versions: Yosys 0.71+77 and ABC of the image; Yosys 0.71 and sv2v 0.0.13 on the host;
   Verilator 5.050.
3. **Void rule.** `run_sp.py` reads the SymbiYosys log and every model log. The aiger flow removes
   the global clock and then reports the top-level input `clk`, and only it, as an undriven bit;
   that single message is accepted. Any other undriven bit, "has no driver" or "implicitly
   declared" makes the run VOID. No run of this report is VOID.
4. **Earlgrey translation.** At 5f6c2406 the sv2v translation references `prim_xnor2` in a
   generate branch that is not elaborated (`prim_diff_decode`, branch `gen_no_async`; every
   instance has `AsyncOn` = 1). Yosys resolves the cell while it parses the default-parameter
   module. `harness/formal_spi_host/eg_unused_prims.v` supplies the module; `run_sp.py` verifies
   with `yosys stat` that the elaborated design contains no instance of it and voids the run
   otherwise (verified: 0 instances).
5. **Witness validation.** A counterexample of `sp_conf_rtl` is checked four times: (1) its
   configuration and request times are re-simulated on the original SystemVerilog under Verilator
   and the trace is compared line by line with the solver's; (2) the Python port; (3) the Python
   oracle; (4) the real classes. A counterexample of `sp_conf_free` is a confirmed escape if the
   Python port accepts, the oracle reports a specification violation under the default
   parameters, the unmodified RTL with the same `CONFIGOPTS` and the same commands is
   specification-clean and accepted, and the real classes return ACCEPT with
   `sequence_order_ok` = true and `race_free` = true.
6. **Corrections taken from the two audits.**

   | Audit item | Consequence here |
   |---|---|
   | Port P1 / replay R5: one line with a stall bit removes master's trail bound (`mS`:397, 413-431); no flag | `sp_conf_free` ties both stall columns to 0. `sp_conf_rtl` asserts that the unmodified RTL never sets them (`a_stall`). No directed class changes a stall column. |
   | Port P2: a missing or surplus RXDATA read raises no flag | `sp_conf_free` admits exactly the reads the commands require. Revision 2 of the ports adds the flag N5; `sp_conf_rtl` asserts it low through `a_port_oob`. |
   | Port P5 / replay Section 8: races R1, R2, R3, R5 are real; the line-*i* sampling answer holds for the engine only | `race_id == 0` is assumed in `sp_conf_free`. A trace with `race_free` = false is never counted as an escape; it is reported in its own column and table (Section 3.3.4). The race control of the replay engine (`replay.py --pin-order`, six strict pin orders; `SETTLED.md` Section 6.2) is applied to every race-flagged, accepted, violating trace (1 034 traces) and to up to 30 race-free escapes of every class and mutant (1 410 traces). |
   | Replay R1, R6: `n_compared` after a report is an engine artefact; the bench stops at the first `uvm_error` | `n_compared` is taken from the port. For an accepted trace the two counters are equal (0 differences in 1200 calibration traces). |
   | Replay Section 7 / port P6: time unit of the bench | Verified as `1ns/1ps` at both commits (`harness/spi_host/INTERFACE_CHECKER.md`, last section; secondhand: read through the GitHub API by the coordinator). The vacuity of the master lead check holds upstream (Section 3.5). |
   | Replay R8 | A trace with `wiring_ok` = false or `race_free` = false is not used as a witness. |

7. **Oracle settings.** Default parameters are the most permissive reading and the only setting
   on which an escape is counted. `STRETCH = 0`, `SD_SKEW = 0`, `RX_AMB = 0` and `EOT_CHECK = 1`
   are used one at a time as labelled stricter readings (Section 3.3.3). `STRICT = 1` is not
   used: it condemns the unmodified RTL in every configuration (Section 3.1, A3). `DOC_VERSION`
   follows the checker version. `CMD_LAT_DEF` affects the silent layer only.
8. **Escape rule.** An escape is counted only if (i) the oracle reports a specification
   violation under the default parameters, (ii) the unmodified RTL of the same version in the same
   configuration is specification-clean and accepted, and (iii) the real classes accept with
   `sequence_order_ok` = true, `race_free` = true, `wiring_ok` = true, no flag of the port, no
   `cfg_oob` of the oracle, and at least one byte compared.
9. **Citation keys.** `mS`, `eS` = `dv/env/spi_host_scoreboard.sv` (master, earlgrey); `M` =
   `spi_agent/spi_monitor.sv`; `A` = `spi_agent/spi_agent_cfg.sv`; `mT`, `eT` = `dv/tb.sv`; `mA`,
   `eA` = `dv/sva/spi_host_data_stable_sva.sv`; `mF`, `eF` = `rtl/spi_host_fsm.sv`; all under
   `artifacts/opentitan_spi_host/<version>/`.
10. **Machine load.** The reference workstation ran a second experiment and two audits during the
    session (load average 60 to 140 on 10 cores). Wall times are those measured under that load
    and are upper bounds.

### 3.1 Experiment A: calibration against the unmodified RTL

Command: `.venv/bin/python experiments/e07_spi_host.py calib --n 300 --seed 7` (verified,
2026-11-24, run twice: before and after the audit corrections of the ports and of the replay
engine landed; the two runs give identical counts). Each configuration is simulated on the
unmodified RTL with `rtl_harness/spi_host/run_rtl.py`, judged by
`spec_spi_host/spi_host_spec_model.py` against the documentation of the same version, run through
the Python port, and replayed on the real classes. Records: `results/e07/calib_<version>_<space>.json`.

| Space | Configurations |
|---|---|
| `reg` (regression-exact sub-slice) | `LEN` = 3, byte enables `1111`, device silent (`sd_i[1]` = 1), TXDATA to COMMAND 2 to 24 lines, RXDATA read at least 12 lines after the word, end of test 16 to 100 lines after the last activity; `CPOL`, `CPHA`, `FULLCYC` free; `CSN*` 0..3; `CLKDIV` 0..1; one command (two thirds) or two (the second TXDATA write 8 to 200 lines after the first COMMAND) |
| `rest` (rest of slice v1) | `LEN` in {0, 1, 3} with at least one command of `LEN` != 3 or free device data; minimum gaps (2 lines) included; read lag from 8; one or two commands |

| RTL | Space | n | Two commands | `spec_viol`, default | `STRETCH = 0` | `SD_SKEW = 0` | `EOT_CHECK = 1` | `RX_AMB = 0` | documentation of the other version | `STRICT = 1` | No verdict; oracle `cfg_oob` | Stall bit set | Port: reject; flag; race | Real classes: reject; `sequence_order_ok`; `race_free` | `n_compared` real != port |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| master | `reg` | 300 | 93 | 0 | 0 | 0 | 0 | 0 | 0 | 300 (REQ-04 160, REQ-01 140) | 0; 0 | 0 | 0; 0; 0 | 0; 300; 300 | 0 |
| master | `rest` | 300 | 108 | 0 | 0 | 0 | 0 | 0 | 0 | 300 (REQ-04 140, REQ-01 160) | 0; 0 | 0 | 0; 0; 0 | 0; 300; 300 | 0 |
| earlgrey | `reg` | 300 | 91 | 0 | 0 | 0 | 0 | 0 | 0 | 300 (REQ-04 155, REQ-01 145) | 0; 0 | 0 | 0; 0; 0 | 0; 300; 300 | 0 |
| earlgrey | `rest` | 300 | 102 | 0 | 0 | 0 | 0 | 0 | 0 | 300 (REQ-04 160, REQ-01 140) | 0; 0 | 0 | 0; 0; 0 | 0; 300; 300 | 0 |

Silent layer (number of configurations in which the id is set):

| RTL | Space | S-01, `CMD_LAT_DEF` = 0 | S-01, `CMD_LAT_DEF` = 1 | S-01, `CMD_LAT_DEF` = 1 + (`CSNIDLE`+1)(`CLKDIV`+1) (1 for the reset configuration) | S-02 | S-04 | S-08 | S-10 | Other ids |
|---|---|---|---|---|---|---|---|---|---|
| master | `reg` | 300 | 300 | 7 | 0 | 140 | 140 | 7 | none |
| master | `rest` | 300 | 299 | 35 | 1 | 165 | 160 | 33 | none |
| earlgrey | `reg` | 300 | 300 | 11 | 0 | 147 | 145 | 10 | none |
| earlgrey | `rest` | 300 | 300 | 17 | 0 | 149 | 140 | 17 | none |

Triage.

| # | Observation | Category | Basis |
|---|---|---|---|
| A1 | No specification-layer disagreement in 1200 configurations, under the default parameters and under each of `STRETCH = 0`, `SD_SKEW = 0`, `EOT_CHECK = 1`, `RX_AMB = 0`, and under the documentation of the other version. Every trace has a verdict; no trace raises `cfg_oob`. | Baseline clean. No RTL-versus-documentation discrepancy was found for either version in slice v1. | Tables above (verified). Bounded counterpart: assertions `a_specviol`, `a_specviol_t` of Section 3.2. |
| A2 | S-01 is set in every configuration with `CMD_LAT_DEF` = 0 or 1. The measured latency from the COMMAND event to the falling edge of `csb` is 1 line for the reset value of `CONFIGOPTS` and 1 + (`CSNIDLE`+1)(`CLKDIV`+1) lines otherwise for the first command (1200 of 1200; `SETTLED.md` Q7), and 1 line for a second command written after the first transaction has ended. With the per-configuration value the id remains in the two-command traces only (7 to 35 per 300). | Oracle default, not a deviation of the design. Requested correction 1 (Section 3.9). | `lat`, `lat_first_ok` fields of the records. The documentation states the wait (`doc/theory_of_operation.md`, "Idle Time Delays When Changing Configurations"). A single constant cannot express both latencies. |
| A3 | `STRICT = 1` reports REQ-04 or REQ-01 in 1200 of 1200 configurations. | Not a specification verdict. `STRICT` charges S-01 to REQ-04 and S-08 to REQ-01 (`requirements.md`, 9.3). It is unusable as a reading for this design; no result of this report rests on it. Requested correction 2. | Table above. |
| A4 | S-04 is set exactly in the configurations with `CPHA` = 1 (165 of 165 in master `rest`). | Design margin: with `CPHA` = 1 the trail from the last trailing edge is one half period longer than `CSNTRAIL`+1 (`rtl_harness/spi_host/README.md`, Section 7, row "last trailing edge to `csb` rise"). Legal by the documented minimum. | Records; `mF`:273-294. |
| A5 | S-08 is set exactly in the configurations with `CPOL` = 1 (160 of 160 in master `rest`). | The configured polarity reaches the pin with the first command (reading 2 of ambiguity A-05). | Records. |
| A6 | S-10 is set in 7 to 33 of 300, in two-command traces (32 of 33 in master `rest`): `STATUS.ACTIVE` is 0 on the first line of the second assertion of `csb`. | The status register lags the FSM by one cycle (`SCENARIO.md`, Section 3.2). Silent by A-11. | Records. |
| A7 | The stall bits are 0 on every line of every trace. | Confirms `SETTLED.md` Q8 on 1200 further traces. | `stall` field. |
| A8 | The real classes accept 1200 of 1200 traces, with `n_compared` equal to the port's and to `LEN`+1 bytes per command plus 4 per RXDATA word, `n_ignored` = 0, `sequence_order_ok` and `race_free` true. | Sampled part of Experiment B: no rejection of the unmodified RTL. | `replay` fields. |

Parameters fixed for the rest of the report: documentation of the checker's version; default
parameters for every escape; the baseline rule of Section 3.0, item 8.

### 3.2 Experiment B: completeness direction, real RTL in the loop

#### 3.2.1 Sampled part

No recording of the unmodified RTL is rejected by the real classes: 1200 calibration
configurations (Section 3.1, A8), the 400 baselines of the mutant campaign and the 120 recordings
of the control experiment, 1720 in all, each accepted with `sequence_order_ok` and `race_free`
true and with every expected byte compared. The replay validation had found none in 104 traces
per version (`harness/replay_spi_host/README.md` 6.2). The request times of these recordings
cover TXDATA to COMMAND gaps of 2 to 24 lines, a second TXDATA write 2 to 200 lines after the
first COMMAND (during, in the trail of, and after the first transaction), read lags of 8 to 59
lines and end-of-test gaps of 16 to 100 lines.

Exhaustive over `CONFIGOPTS` in the regression-exact sub-slice
(`.venv/bin/python experiments/e07_spi_host.py sweep --seed 7`; `results/e07/sweep.json`;
verified 2026-11-24): for each of the 1024 values of (`CPOL`, `CPHA`, `FULLCYC`; `CSNLEAD`,
`CSNTRAIL`, `CSNIDLE` in 0..3; `CLKDIV` in 0..1), three recordings of the unmodified RTL with
`LEN` = 3 and a silent device: one TX-only command, one bidirectional command, and two commands
(the second TXDATA request 2, 8 or 30 lines after the first COMMAND request), random TXDATA
words, TXDATA to COMMAND 2 lines, read lag 12, end-of-test gap 16.

| Version | Recordings | Real classes ACCEPT, every expected byte compared, `n_ignored` = 0, `sequence_order_ok`, `race_free`, regression sub-slice | Oracle clean (default and each of `STRETCH = 0`, `SD_SKEW = 0`, `EOT_CHECK = 1`, `RX_AMB = 0`), verdict present | Port ACCEPT, no flag |
|---|---|---|---|---|
| master | 3072 | 3072 | 3072 | 3072 |
| earlgrey | 3072 | 3072 | 3072 | 3072 |

This is exhaustive in the configuration register and sampled in data and request times (one data
word and one request schedule per configuration and kind). It is a simulation result on the real
classes, not a bounded proof.

Candidates named in the assignment.

| Candidate | Result |
|---|---|
| Master's trail check has zero slack and no lower bound | No rejection of the unmodified RTL: 0 of 860 master recordings (calibration, baselines, controls), for both `CPHA`, and assertion `a_reject` of the stages below. The window ends on the line on which the RTL raises `csb` (`SETTLED.md` Q3); the count is of clock edges from the last sampling edge, both of which are pin events, so no scoreboard-side event time enters it. One line more is rejected (observation O1, mutant `ctl_trail_long`, stage `b1t_m`). |
| Master's idle check | No rejection: 201 master calibration recordings and 83 baselines have two commands, among them back-to-back commands at the minimum idle time. One line less is rejected (`idle_short_1`, mutant `idle_ignored`). |
| Checks that depend on when the scoreboard-side events land | The three timing threads of master measure from pin edges only (`mS`:112-126, 145-163, 401-461); the two orderings that matter are the COMMAND item before the first sampling edge and the RXDATA item after the last sample of its word, and both hold with margin on the RTL (`csb` falls at least one line after the COMMAND event; the word is read at least 8 lines after `csb` rises). In `sp_conf_rtl` the request times are free within the stated ranges and no assertion fails. A read earlier than the scenario allows is outside the slice (O5). |

#### 3.2.2 Stages

Query on `sp_conf_rtl`, SymbiYosys bmc mode, `abc bmc3`: the conjunction of the assertions
`a_reject` (the port rejects), `a_specviol` (oracle, default), `a_specviol_t` (oracle with
`STRETCH = 0`, `SD_SKEW = 0`, `RX_AMB = 0`, `EOT_CHECK = 1`), `a_silent_new` (a silent id outside
those of the calibration), `a_stall`, `a_port_oob`, `a_orc_oob`, `a_race`, `a_harness`, and the
end-of-trace assertion `a_few`: at step `P_END` every trace has ended accepted, with a verdict of
the oracle, with exactly the expected number of compared bytes and `n_ignored` = 0. The depth of a
stage is `P_END` + 2. Request times in every stage: first TXDATA request on line 1..2; COMMAND
request 2..3 lines later; read lag 8..9 lines (12..13 with `REG_ONLY`); read gap 3..4; end of
test 16..17 lines after the last activity; watermarks, enables, device mode and device bits free.
FIFO depths are those of the RTL (72, 64, 4). Command for one stage:
`.venv/bin/python experiments/e07_spi_host.py formal --only b1_m --force`.

| Stage | Version | Space | Depth | Result | Vacuity | Wall (s): main + vacuity |
|---|---|---|---|---|---|---|
| `b1_e` | earlgrey | `CLKDIV` = 0, `CSN*` = 0, `LEN` = 0, one command, device data free, read lag 8..9 | 94 | **PASS**: no assertion fails on steps 0..93; `a_few` holds at step 92 | `a_vac` fails at step 65; witness: re-simulation identical: True; port ACCEPT, `n_compared` 1; oracle clean; real classes ACCEPT ; `sequence_order_ok` True, `race_free` True | 803 + 910 |
| `b1_m` | master | `CLKDIV` = 0, `CSN*` = 0, `LEN` = 0, one command, device data free, read lag 8..9 | 94 | **PASS**: no assertion fails on steps 0..93; `a_few` holds at step 92 | `a_vac` fails at step 65; witness: re-simulation identical: True; port ACCEPT, `n_compared` 1; oracle clean; real classes ACCEPT ; `sequence_order_ok` True, `race_free` True | 903 + 770 |
| `b1c_e` | earlgrey | bounds and depth of `b1`; RTL = mutant `ctl_bit_order`; assertions on the oracle removed (`X_SPECVIOL`, `X_SILENT`, `X_FEW`) | 94 | FAIL (expected): `a_reject` at step 45; re-simulation identical: True; port REJECT (tx_mismatch), `n_compared` 1; oracle REQ-09 REQ-10; real classes REJECT spi_host_scoreboard.sv:219; `sequence_order_ok` True, `race_free` True | - | 368 |
| `b1c_m` | master | bounds and depth of `b1`; RTL = mutant `ctl_bit_order`; assertions on the oracle removed (`X_SPECVIOL`, `X_SILENT`, `X_FEW`) | 94 | FAIL (expected): `a_reject` at step 45; re-simulation identical: True; port REJECT (tx_mismatch), `n_compared` 1; oracle REQ-09 REQ-10; real classes REJECT spi_host_scoreboard.sv:338; `sequence_order_ok` True, `race_free` True | - | 459 |
| `b1i_m` | master | bounds and depth of `b1`; unmodified RTL; port parameter `INTENDED` = 1 (lead check with consistent units; control experiment, not the checker) | 94 | FAIL (expected): `a_reject` at step 32; re-simulation identical: True; port ACCEPT, `n_compared` 1; oracle clean; real classes ACCEPT ; `sequence_order_ok` True, `race_free` True; port with `INTENDED` = 1: REJECT (csn_lead_count) on line 7 | - | 300 |
| `b1t_m` | master | bounds and depth of `b1`; RTL = mutant `ctl_trail_long` (trail one half period longer); assertions on the oracle removed | 94 | FAIL (expected): `a_reject` at step 47; re-simulation identical: True; port REJECT (csaat_trail), `n_compared` 1; oracle clean; real classes REJECT spi_host_scoreboard.sv:447; `sequence_order_ok` True, `race_free` True | - | 330 |
| `b2_e` | earlgrey | `CLKDIV` <= 1, `CSN*` <= 1, `LEN` = 0, one command, device data free, read lag 8..9 | 120 | limit of 2400 s reached: no assertion fails on steps 0..83 (trace lines 0..57); `a_few` (step 118) not reached; **no statement about complete traces** | no solver witness; simulated corner configuration of the bounds (Verilator): ends at step 108, port ACCEPT with `n_compared` 5, oracle clean, real classes ACCEPT | 2405 |
| `b2_m` | master | `CLKDIV` <= 1, `CSN*` <= 1, `LEN` = 0, one command, device data free, read lag 8..9 | 120 | limit of 2400 s reached: no assertion fails on steps 0..80 (trace lines 0..54); `a_few` (step 118) not reached; **no statement about complete traces** | no solver witness; simulated corner configuration of the bounds (Verilator): ends at step 108, port ACCEPT with `n_compared` 5, oracle clean, real classes ACCEPT | 2410 |
| `b3_e` | earlgrey | regression sub-slice (`REG_ONLY`: device silent, read lag 12..13); `CLKDIV` = 0, `CSN*` <= 1, `LEN` = 3, one command | 149 | limit of 2400 s reached: no assertion fails on steps 0..109 (trace lines 0..83); `a_few` (step 147) not reached; **no statement about complete traces** | no solver witness; simulated corner configuration of the bounds (Verilator): ends at step 137, port ACCEPT with `n_compared` 8, oracle clean, real classes ACCEPT | 2405 |
| `b3_m` | master | regression sub-slice (`REG_ONLY`: device silent, read lag 12..13); `CLKDIV` = 0, `CSN*` <= 1, `LEN` = 3, one command | 149 | limit of 2400 s reached: no assertion fails on steps 0..102 (trace lines 0..76); `a_few` (step 147) not reached; **no statement about complete traces** | no solver witness; simulated corner configuration of the bounds (Verilator): ends at step 137, port ACCEPT with `n_compared` 8, oracle clean, real classes ACCEPT | 2406 |
| `b4_e` | earlgrey | `CLKDIV` = 0, `CSN*` = 0, `LEN` = 0, one or two commands (second TXDATA request 2..3 lines after the first COMMAND request: written while the first transaction is on the bus), device data free, read lag 8..9 | 137 | limit of 2400 s reached: no assertion fails on steps 0..81 (trace lines 0..55); `a_few` (step 135) not reached; **no statement about complete traces** | no solver witness; simulated corner configuration of the bounds (Verilator): ends at step 105, port ACCEPT with `n_compared` 10, oracle clean, real classes ACCEPT | 2412 |
| `b4_m` | master | `CLKDIV` = 0, `CSN*` = 0, `LEN` = 0, one or two commands (second TXDATA request 2..3 lines after the first COMMAND request: written while the first transaction is on the bus), device data free, read lag 8..9 | 137 | limit of 2400 s reached: no assertion fails on steps 0..77 (trace lines 0..51); `a_few` (step 135) not reached; **no statement about complete traces** | no solver witness; simulated corner configuration of the bounds (Verilator): ends at step 105, port ACCEPT with `n_compared` 10, oracle clean, real classes ACCEPT | 2413 |

Notes on the stage table.

1. Time limits: 3000 s for the `b1` runs, 2400 s for `b2` to `b4`. A stage that reaches its limit
   establishes the nine safety assertions up to the last frame checked and nothing about `a_few`.
2. `b2` to `b4` were run without a solver vacuity run. In the first plan (`b2` with `LEN` in
   {0, 1}, `b4` with `CSN*` <= 1, each with a vacuity run) `a_vac` failed at step 113 at the
   bounds of `b3_m` (249 s) and at step 65 at the bounds of the first `b4_m`, but the replay of a
   counterexample of more than 100 steps by `smtbmc yices` died twice under machine load and the
   plan was abandoned for run time; the first `b4_m` main run had no failing assertion through
   frame 59 when it was stopped. The vacuity evidence of `b2` to `b4` is therefore a simulation of
   the corner configuration of the bounds (`CPOL` = `CPHA` = 1, maximum `CSN*`, `CLKDIV`, `LEN`
   and number of commands, bidirectional) on the unmodified RTL under Verilator
   (`.venv/bin/python experiments/e07_spi_host.py simvac`), not a solver witness, and these
   stages have no planted-defect run at their own bounds.
3. One stage (`b2_m`) was lost once and rerun: two threads of the driver translated the same RTL
   variant into one scratch directory. `run_sp.py::flat_rtl` now serialises the translation and
   uses a directory per thread; the translated files in use were compared with fresh translations
   and are identical.

Controls.

1. Vacuity. For `b1` the assertion `!a_vac` fails at step 65: a trace that ends accepted with one
   byte compared exists; the counterexample re-simulates identically on the original
   SystemVerilog under Verilator (40 lines) and is accepted by the port and by the real classes.
   The universal part is `a_few`. For the larger stages the vacuity evidence is stated in the
   table.
2. Planted defect at the bounds and depth of `b1`: with the mutant `ctl_bit_order` in place of the
   RTL, `a_reject` fails; the counterexample re-simulates identically on the mutant and is
   rejected by the real classes at the TX compare.
3. Sensitivity of the trail check (master): with the mutant `ctl_trail_long`, `a_reject` fails at
   step 47; the real classes reject at `spi_host_scoreboard.sv`:447 and the oracle is clean.
4. The lead check as apparently intended (`b1i_m`, port parameter `INTENDED` = 1, a control
   experiment and not the checker): `a_reject` fails at step 32 on the unmodified RTL with the
   all-zero configuration; the real classes accept that trace (Section 3.5, D1).
5. Agreement of the translated design with the original: every counterexample of this section
   whose replay completed was re-simulated under Verilator from its free values alone and is
   identical line by line, including the event columns.

#### 3.2.3 Bounded statements (completeness direction)

Each statement is about the SystemVerilog checker port (revision 2, `INTENDED` = 0) composed with
the sv2v translation of the unmodified RTL, the device model `spi_dev_model` and the environment
of `sp_conf_rtl`. It is 2-state. It concerns one reset, the preamble of the wrapper (one access
every three cycles, line 0 four cycles after the last response), `NumCS` = 1, Standard mode,
`CSAAT` = 0, and the exact space of its row. It transfers to the real classes only through the
port's fidelity evidence (`checker_models/spi_host/FIDELITY.md` Section 10.2 and
`AUDIT_01.md`: agreement on sampled in-scenario traces, not a proof), and to the dvsim bench not
at all without simulation. Flags: the statements do not assume `cfg_oob`, `scn_oob` or `race_id`
low; they establish it.

| # | Space (request times: TXDATA on line 1..2, COMMAND 2..3 lines later, read lag as stated or 8..9, read gap 3..4, end of test 16..17 lines after the last activity; preamble values free) | Statement | Evidence |
|---|---|---|---|
| G1, master | `CLKDIV` = 0, `CSN*` = 0, `LEN` = 0, one command, device data free, read lag 8..9 | The port does not reject the unmodified RTL; the oracle reports no specification violation under the default parameters or under the four stricter settings; no flag of the port or of the oracle, no race line, no stall bit and no silent id outside {S-01, S-02, S-04, S-08, S-10} occurs; and every trace has ended by step 91 (line 65), accepted, with `LEN`+1 bytes per command plus 4 per bidirectional command compared and `n_ignored` = 0. | `b1_m`: PASS at depth 94 |
| G1, earlgrey | `CLKDIV` = 0, `CSN*` = 0, `LEN` = 0, one command, device data free, read lag 8..9 | The port does not reject the unmodified RTL; the oracle reports no specification violation under the default parameters or under the four stricter settings; no flag of the port or of the oracle, no race line, no stall bit and no silent id outside {S-01, S-02, S-04, S-08, S-10} occurs; and every trace has ended by step 91 (line 65), accepted, with `LEN`+1 bytes per command plus 4 per bidirectional command compared and `n_ignored` = 0. | `b1_e`: PASS at depth 94 |
| G2, master | regression sub-slice (`REG_ONLY`: device silent, read lag 12..13); `CLKDIV` = 0, `CSN*` <= 1, `LEN` = 3, one command | **No statement about complete traces.** Partial: no safety assertion fails on steps 0..102 (trace lines 0..76): on those lines the port does not reject, neither oracle instance reports a violation, and no flag, race line, stall bit or new silent id occurs. The 2400 s limit was reached; the end-of-trace assertion `a_few` at step 147 was not reached, so the compared-byte count and `check_phase` are not covered. | `b3_m`: limit reached at frame 102 of 148 |
| G2, earlgrey | regression sub-slice (`REG_ONLY`: device silent, read lag 12..13); `CLKDIV` = 0, `CSN*` <= 1, `LEN` = 3, one command | **No statement about complete traces.** Partial: no safety assertion fails on steps 0..109 (trace lines 0..83): on those lines the port does not reject, neither oracle instance reports a violation, and no flag, race line, stall bit or new silent id occurs. The 2400 s limit was reached; the end-of-trace assertion `a_few` at step 147 was not reached, so the compared-byte count and `check_phase` are not covered. | `b3_e`: limit reached at frame 109 of 148 |
| G3, master | `CLKDIV` = 0, `CSN*` = 0, `LEN` = 0, one or two commands (second TXDATA request 2..3 lines after the first COMMAND request: written while the first transaction is on the bus), device data free, read lag 8..9 | **No statement about complete traces.** Partial: no safety assertion fails on steps 0..77 (trace lines 0..51): on those lines the port does not reject, neither oracle instance reports a violation, and no flag, race line, stall bit or new silent id occurs. The 2400 s limit was reached; the end-of-trace assertion `a_few` at step 135 was not reached, so the compared-byte count and `check_phase` are not covered. | `b4_m`: limit reached at frame 77 of 136 |
| G3, earlgrey | `CLKDIV` = 0, `CSN*` = 0, `LEN` = 0, one or two commands (second TXDATA request 2..3 lines after the first COMMAND request: written while the first transaction is on the bus), device data free, read lag 8..9 | **No statement about complete traces.** Partial: no safety assertion fails on steps 0..81 (trace lines 0..55): on those lines the port does not reject, neither oracle instance reports a violation, and no flag, race line, stall bit or new silent id occurs. The 2400 s limit was reached; the end-of-trace assertion `a_few` at step 135 was not reached, so the compared-byte count and `check_phase` are not covered. | `b4_e`: limit reached at frame 81 of 136 |
| G4, master | `CLKDIV` <= 1, `CSN*` <= 1, `LEN` = 0, one command, device data free, read lag 8..9 | **No statement about complete traces.** Partial: no safety assertion fails on steps 0..80 (trace lines 0..54): on those lines the port does not reject, neither oracle instance reports a violation, and no flag, race line, stall bit or new silent id occurs. The 2400 s limit was reached; the end-of-trace assertion `a_few` at step 118 was not reached, so the compared-byte count and `check_phase` are not covered. | `b2_m`: limit reached at frame 80 of 119 |
| G4, earlgrey | `CLKDIV` <= 1, `CSN*` <= 1, `LEN` = 0, one command, device data free, read lag 8..9 | **No statement about complete traces.** Partial: no safety assertion fails on steps 0..83 (trace lines 0..57): on those lines the port does not reject, neither oracle instance reports a violation, and no flag, race line, stall bit or new silent id occurs. The 2400 s limit was reached; the end-of-trace assertion `a_few` at step 118 was not reached, so the compared-byte count and `check_phase` are not covered. | `b2_e`: limit reached at frame 83 of 119 |

1. Not justified by any stage: `LEN` = 3 outside the row of `b3`; `CSN*` > 1; `CLKDIV` > 1; a
   second command written after the first transaction has ended; request times outside the
   stated ranges (the sampled part covers them without a guarantee); more than two commands; any
   multi-segment transaction; the regression ranges as such (`CLKDIV` and `CSN*` 0..15).
2. A row marked "No statement" gives nothing about complete traces.
3. The statements are consistent with, and add a bounded universal form to, the sampled result
   that the real classes reject no recording of the unmodified RTL. No false alarm was found.


### 3.3 Experiment C: soundness direction

#### 3.3.1 Directed classes on recordings of the unmodified RTL

Command: `.venv/bin/python experiments/e07_spi_host.py classes --n 150 --seed 7` (verified,
2026-11-24; `results/e07/classes_<version>.json`, example traces in `results/e07/classes/`). For
each version 300 recordings of the unmodified RTL (150 `reg`, 150 `rest`, Section 3.1) are changed
in one aspect of the pin behaviour. The seventeen classes of
`harness/replay_spi_host/perturb.py` are used unchanged; `harness/formal_spi_host/e07_classes.py`
adds eleven (fast clock, an additional byte, `csb` raised between two bytes, `STATUS.ACTIVE` stuck
at 0 or set early, `sd[3:2]` and `sd[1]` driven, and four classes applied to the second
transaction). Each changed trace is judged by the oracle (default and one stricter setting at a
time), run through the port and replayed on the real classes. A class applies to a recording only
where it changes it. "Escapes" are counted by the rule of Section 3.0, item 8. Every baseline
recording is specification-clean and accepted. The port and the real classes agree on the verdict
of every one of the 12 994 changed traces (0 disagreements; master 6 499, earlgrey 6 495).

Race control: for each class up to 30 escapes and up to 30 race-flagged acceptances are replayed
under the six strict pin orders of `SETTLED.md` Section 6.2. "0 / 30" in the last column means
that none of 30 changes its verdict.

| Class (deviation) | Version | n | Specification violation, default (ids) | Real classes ACCEPT | **Escapes** | of these: regression sub-slice | two commands, all bytes compared | `n_compared` min | Accepted and violating, race-flagged only | Resolution-dependent: escapes; race-flagged |
|---|---|---|---|---|---|---|---|---|---|---|
| `lead_short`: first SCK edge one line after the fall of `csb` | master | 271 | 271 (REQ-05) | 271 | **271** | 140 | 82 | 1 | 0 | 0 / 30; - |
| | earlgrey | 272 | 272 (REQ-05) | 272 | **272** | 138 | 80 | 1 | 0 | 0 / 30; - |
| `lead_short_2nd`: the same in the second transaction | master | 81 | 78 (REQ-05) | 81 | **72** | 39 | 72 | 2 | 0 | 0 / 30; - |
| | earlgrey | 78 | 78 (REQ-05) | 78 | **75** | 42 | 75 | 3 | 0 | 0 / 30; - |
| `trail_short`: `csb` rises one line after the last SCK edge | master | 284 | 262 (REQ-06) | 284 | **262** | 131 | 74 | 1 | 0 | 0 / 30; - |
| | earlgrey | 287 | 268 (REQ-06) | 287 | **268** | 134 | 79 | 1 | 0 | 0 / 30; - |
| `trail_short_2nd` | master | 87 | 75 (REQ-06) | 87 | **75** | 37 | 75 | 2 | 0 | 0 / 30; - |
| | earlgrey | 84 | 79 (REQ-06) | 84 | **79** | 42 | 79 | 3 | 0 | 0 / 30; - |
| `idle_short_1`: idle between two back-to-back commands one line short | master | 73 | 73 (REQ-07) | 0 (`:125`) | 0 | - | - | - | 0 | - |
| | earlgrey | 77 | 77 (REQ-07) | 77 | **77** | 44 | 77 | 3 | 0 | 0 / 30; - |
| `sck_fast`: `CLKDIV` = 1, every SCK phase one line | master | 149 | 149 (REQ-02) | 149 | **149** | 72 | 37 | 1 | 0 | 0 / 30; - |
| | earlgrey | 142 | 142 (REQ-02) | 142 | **142** | 68 | 46 | 1 | 0 | 0 / 30; - |
| `sck_idle_level`: SCK at the wrong level while `csb` is high, not next to a `csb` edge | master | 300 | 300 (REQ-01) | 300 | **300** | 150 | 91 | 1 | 0 | 0 / 30; - |
| | earlgrey | 300 | 300 (REQ-01) | 300 | **300** | 150 | 90 | 1 | 0 | 0 / 30; - |
| `sck_inverted`: SCK inverted on every line | master | 300 | 300 (REQ-01) | 35 | **32** | 22 | 6 | 1 | 3 | 0 / 30; 0 / 3 |
| | earlgrey | 300 | 300 (REQ-01) | 36 | **31** | 24 | 8 | 1 | 5 | 0 / 30; 0 / 5 |
| `oe_off_on_ones`: `sd_en[0]` = 0 on every line with `sd_o[0]` = 1 | master | 236 | 236 (REQ-11) | 236 | **236** | 120 | 73 | 1 | 0 | 0 / 30; - |
| | earlgrey | 238 | 238 (REQ-11) | 238 | **238** | 121 | 70 | 1 | 0 | 0 / 30; - |
| `oe_off_on_ones_2nd` | master | 78 | 72 (REQ-11) | 78 | **72** | 35 | 72 | 2 | 0 | 0 / 30; - |
| | earlgrey | 72 | 69 (REQ-11) | 72 | **69** | 35 | 69 | 3 | 0 | 0 / 30; - |
| `oe_off`: `sd_en[0]` = 0 during the transaction | master | 300 | 300 (REQ-11) | 61 | **61** | 30 | 19 | 1 | 0 | 0 / 30; - |
| | earlgrey | 300 | 300 (REQ-11) | 62 | **62** | 28 | 18 | 1 | 0 | 0 / 30; - |
| `oe_sd1_on`: TX-only command, `sd_en[1]` = 1 | master | 105 | 105 (REQ-11) | 105 | **105** | 0 | 31 | 1 | 0 | 0 / 30; - |
| | earlgrey | 101 | 101 (REQ-11) | 101 | **101** | 0 | 36 | 1 | 0 | 0 / 30; - |
| `oe_sd32_on`: `sd_en[3:2]` = 11 while `csb` is low | master | 300 | 300 (REQ-12) | 300 | **300** | 150 | 91 | 1 | 0 | 0 / 30; - |
| | earlgrey | 300 | 300 (REQ-12) | 300 | **300** | 150 | 90 | 1 | 0 | 0 / 30; - |
| `csb_gap`: `LEN` >= 1, `csb` high for the idle time between the first and the second byte | master | 235 | 235 (REQ-03) | 235 | **235** | 150 | 75 | 2 | 0 | 0 / 30; - |
| | earlgrey | 246 | 246 (REQ-03) | 246 | **246** | 150 | 77 | 2 | 0 | 0 / 30; - |
| `extra_byte`: sixteen further SCK edges before the trail | master | 300 | 261 (REQ-03) | 0 (`:458`) | 0 | - | - | - | 0 | - |
| | earlgrey | 300 | 268 (REQ-03) | 230 | **198** | 107 | 16 | 1 | 9 | 0 / 30; 0 / 9 |
| `active_early`: `STATUS.ACTIVE` = 1 on line 0 | master | 300 | 300 (REQ-17) | 300 | **300** | 150 | 91 | 1 | 0 | 0 / 30; - |
| | earlgrey | 300 | 300 (REQ-17) | 300 | **300** | 150 | 90 | 1 | 0 | 0 / 30; - |
| `active0`: `STATUS.ACTIVE` = 0 on every line | master | 300 | 91 (REQ-18) | 300 | **91** | 46 | 91 | 2 | 0 | 0 / 30; - |
| | earlgrey | 300 | 90 (REQ-18) | 300 | **90** | 51 | 90 | 3 | 0 | 0 / 30; - |
| `late_launch_1`: `sd_o[0]` one line late | master | 207 | 105 (REQ-09, REQ-10) | 207 | 0 | - | - | - | **105** | -; 30 / 30 |
| | earlgrey | 205 | 109 (REQ-09, REQ-10) | 205 | 0 | - | - | - | **109** | -; 30 / 30 |
| `late_launch_half`: `sd_o[0]` one half period late | master | 207 | 207 (REQ-09, REQ-10) | 207 | 0 | - | - | - | **207** | -; 30 / 30 |
| | earlgrey | 205 | 205 (REQ-09, REQ-10) | 205 | 0 | - | - | - | **205** | -; 30 / 30 |
| `data_bit_flip` (control): `sd_o[0]` inverted for one bit period | master | 300 | 300 (REQ-09, REQ-10) | 0 (`:338`) | 0 | - | - | - | 0 | - |
| | earlgrey | 300 | 300 (REQ-09, REQ-10) | 0 (`:219`) | 0 | - | - | - | 0 | - |

Notes.

1. In classes where the count of violations is below n, the remainder is a recording in which the
   shortened time is still at the documented minimum (`trail_short`: the 22 and 19 clean traces
   all have `CPHA` = 1, `CSNTRAIL` = 0, `CLKDIV` = 0, where the design's margin of one half period
   absorbs the change), or, for
   `active0`, a single-command trace: REQ-18 (a) is judged at the falling edge of `csb` of the
   second transaction only (Section 3.3.3 and requested correction 4).
2. `sck_inverted` and `oe_off` are accepted only where the data make the samples equal: every
   accepted `sck_inverted` trace has TXDATA words `0x00000000` or `0xffffffff`, and every accepted
   `oe_off` trace has all transmitted bytes `0xff` (the pull-up supplies the level; `mT`:106-109).
   97 (master) and 101 (earlgrey) `sck_inverted` traces violate the device assumption (O6) and are
   not counted.
3. `extra_byte`, earlgrey: the additional samples stay in the monitor's item and are counted in
   `n_ignored` (8 per trace). In a two-command trace the scoreboard consumes them as bytes of the
   second command (`eS`:198-207; hypothesis P-4 of `FIDELITY.md`), which is why 16 of the 198
   escapes have two commands. In 32 (earlgrey) and 39 (master) traces the repeated lines change
   `sd_i[1]` against the device assumption (`cfg_oob`, O6); they have no verdict and are not counted.
4. `lead_short_2nd`: 9 (master) and 3 (earlgrey) traces raise a flag of the port and are not
   counted.
5. `late_launch_*`: every default-reading violation is accepted only on a trace in which `sio`
   changes on the line of a sampling edge (race R5). Under the six pin orders 30 of 30 sampled
   traces per class and version are rejected by at least one order. **A late data launch is not a
   confirmed escape under the default reading**; it is an undecided case of the bench. The
   race-free instances of the class (`CLKDIV` = 1, one line late) are violations only with
   `SD_SKEW = 0` (Section 3.3.3).

#### 3.3.2 Free-pin cells

Query on `sp_conf_free`, one cell per run: on the `eot` line the port has not rejected, it has
compared at least `P_MINCMP` bytes, and the oracle has reported a specification violation whose
requirement set contains REQ-*nn*. The oracle's outputs are registered (`spec_viol` shows the
verdict of line *i* on line *i* + 1), so a cell holds traces whose first violation is established
on a line before the `eot` line. Every entry printed in bold below has a witness that passed the
five checks of Section 3.0, item 5: Python port ACCEPT, the listed ids from the Python oracle,
baseline RTL clean and accepted, real classes ACCEPT, `sequence_order_ok` and `race_free` true.
The witnesses are in `results/e07/witnesses/<stage>_<cell>.txt`. After its first violation a
witness is unconstrained; it is evidence that the cell is inhabited, not an illustration of a
design fault.

| Stage | Version | Bounds | Depth | `P_MINCMP` |
|---|---|---|---|---|
| `c1_m`, `c1_e` | master, earlgrey | `CLKDIV` = 0, `CSN*` = 0, `LEN` = 0, one command | 60 | 1 |
| `c2_m`, `c2_e` | master, earlgrey | `CLKDIV` <= 1, `CSN*` <= 1, `LEN` in {0, 1}, at most two commands | 92 | 1 |
| `c3_m`, `c3_e` | master, earlgrey | `REG_ONLY` (regression sub-slice: `LEN` = 3, device silent, read lag >= 12), `CLKDIV` = 0, `CSN*` <= 1, one command | 112 | 4 |

| Cell | Meaning | `c1_m` | `c2_m` | `c3_m` | `c1_e` | `c2_e` | `c3_e` |
|---|---|---|---|---|---|---|---|
| `r01` | REQ-01 SCK idle level | **step 37** | **step 37** (+17) | **step 85** | **step 37** (+17) | **step 37** (+17) | **step 85** |
| `r02` | REQ-02 SCK half period | empty to 60 | **step 38** | empty to 112 | empty to 60 | **step 38** | empty to 112 |
| `r03` | REQ-03 segment length, framing | **step 37** | **step 37** | **step 85** | **step 37** | **step 37** | **step 85** |
| `r04` | REQ-04 `csb` without a command | **step 41** | **step 41** | **step 89** | **step 40** | **step 40** | **step 88** |
| `r05` | REQ-05 lead | empty to 60 | **step 37** (+09, 10, 11) | **step 85** | empty to 60 | **step 37** | **step 85** |
| `r06` | REQ-06 trail | empty to 60 | **step 38** | **step 86** | empty to 60 | **step 38** | undecided (assertion fails at step 86; replay of the counterexample exceeded the limit) |
| `r07` | REQ-07 idle | empty to 60 | empty to 92 | empty to 112 | empty to 60 | **step 55** | empty to 112 |
| `r08` | REQ-08 (needs `EOT_CHECK`) | constant | constant | constant | constant | constant | constant |
| `r09` | REQ-09 bit and byte order | **step 37** (+10, 11) | **step 37** (+10, 11) | **step 85** (+10, 11) | **step 37** (+10, 11) | **step 37** (+10, 11) | **step 85** (+10, 11) |
| `r10` | REQ-10 launch and sampling | **step 37** (+09, 11) | **step 37** (+09, 11) | **step 85** (+09, 11) | **step 37** (+09, 11) | **step 37** (+09, 11) | **step 85** (+09, 11) |
| `r11` | REQ-11 enables of `sd[1:0]` | **step 37** | **step 37** | **step 85** | **step 37** | **step 37** | **step 85** |
| `r12` | REQ-12 enables of `sd[3:2]` | **step 37** | **step 37** | **step 85** | **step 37** | **step 37** (+05) | **step 85** |
| `r13` | REQ-13 received bits | undecided (limit at step 51) | undecided (limit at step 53) | undecided (limit at step 101) | undecided (limit at step 52) | undecided (limit at step 53) | undecided (limit at step 101) |
| `r14` | REQ-14 padding | empty to 60 | undecided (limit at step 62) | empty to 112 | empty to 60 | undecided (limit at step 62) | empty to 112 |
| `r15` | REQ-15 origin of an RXDATA word | empty to 60 | undecided (limit at step 60) | empty to 112 | empty to 60 | undecided (limit at step 61) | undecided (limit at step 106) |
| `r16` | REQ-16 (needs `EOT_CHECK`) | constant | constant | constant | constant | constant | constant |
| `r17` | REQ-17 status before the first command | **step 37** | **step 37** | **step 85** | **step 37** (+01) | **step 37** (+01) | **step 85** |
| `r18` | REQ-18 `ACTIVE` asserted | empty to 60 | **step 55** | empty to 112 | empty to 60 | **step 55** | empty to 112 |
| `s0_only` | accepted; clean by default; violation with `STRETCH = 0` | **step 39** | **step 39** | undecided (limit at step 84) | **step 39** | **step 39** | **step 87** |
| `k0_only` | accepted; clean by default; violation with `SD_SKEW = 0` | **step 39** | **step 39** | step 87, discarded (REQ-01 on the `eot` line) | **step 39** | step 39, discarded (REQ-01 on the `eot` line) | undecided (limit at step 85) |
| `clean` | accepted; both layers clean (vacuity) | **step 38** | **step 38** | step 86, discarded (REQ-01 on the `eot` line) | **step 38** | **step 38** | **step 86** |
| `x00` | rejected (TX mismatch), no violation | undecided (limit at step 57) | undecided (limit at step 53) | - | undecided (limit at step 55) | undecided (limit at step 54) | - |
| `x01` | rejected (RX mismatch), no violation | **step 47**, real classes REJECT | **step 47**, real classes REJECT | - | **step 47**, real classes REJECT | **step 47**, real classes REJECT | - |
| `x02` | rejected (`rx_data_q` empty), no violation | empty to 60 | undecided (limit at step 62) | - | empty to 60 | undecided (limit at step 61) | - |
| `x04` | rejected (idle), no violation | empty to 60 | empty to 92 | - | constant | constant | - |
| `x06` | rejected (lead order), no violation | empty to 60 | empty to 92 | - | constant | constant | - |
| `x07` | rejected (trail), no violation | **step 39**, real classes REJECT | **step 39**, real classes REJECT | - | constant | constant | - |
| `x08` | rejected (clock kept ticking), no violation | empty to 60 | undecided (limit at step 68) | - | constant | constant | - |
| `x09` | rejected (end-of-test tally), no violation | **step 21**, real classes REJECT | **step 21**, real classes REJECT | - | **step 21**, real classes REJECT | **step 21**, real classes REJECT | - |
| `x10` | rejected (end-of-test queues), no violation | empty to 60 | empty to 92 | - | empty to 60 | empty to 92 | - |
| `x11` | rejected (end-of-test `rx_data_q`), no violation | empty to 60 | undecided (limit at step 59) | - | empty to 60 | undecided (limit at step 65) | - |

Entries. "**step N**": the cell is inhabited; the counterexample of N + 1 solver steps passed the
five checks (for the `x*` cells: the port and the real classes REJECT, and the Python oracle
reports no violation under the default parameters, `STRETCH = 0` or `SD_SKEW = 0`); "(+nn)":
further requirement ids of the same first violation. "empty to N": the assertion holds on steps 0
to N - 1. "undecided": the 300 s limit per cell was reached at the stated step;
nothing follows for the cell. "constant": the assertion was removed as constant by synthesis (the
requirement bit or the error bit is never set: REQ-08 and REQ-16 need `EOT_CHECK = 1`; the
earlgrey port has no idle, lead, trail and clock checks). "-": not run. "discarded": Section
3.3.6, item 3.

1. Emptiness that follows from the bounds and carries no information: `r02` with `CLKDIV` = 0
   (`c1`, `c3`: a phase cannot be shorter than one line); `r07` and `r18` with one command (`c1`,
   `c3`); `r05` and `r06` with `CSN*` = 0 (`c1`: a lead or trail below one line is an SCK edge on
   the line of a `csb` edge, which `race_id == 0` excludes).
2. Emptiness with content: **`r07` in `c2_m`** (master, two commands, `CSN*` <= 1, `CLKDIV` <= 1,
   92 steps): no accepted, compared trace violates the idle requirement before its `eot` line.
   The same cell is inhabited in `c2_e` at step 55. This is the control predicted by
   `SCENARIO.md` Section 6: master's idle check has the direction of the documentation.
3. The cells of `c3` lie in the regression-exact sub-slice (`REG_ONLY`: `LEN` = 3, device silent,
   read lag at least 12) with all four TX bytes compared (`P_MINCMP` = 4): the mechanisms behind
   `r01`, `r03`, `r04`, `r05`, `r09` to `r12`, `r17` (both versions) and `r06` (master) are
   regression-range in the sense of Section 3.3.3.
4. `c1_m` was run twice: at 03:31 on the checker port as of 03:13 and again on the final port
   revision (the ports were changed at 03:52 to freeze at the first report). Both runs give the
   same status for every cell; the table shows the second.
5. Wall time: 25 to 35 s per inhabited cell in `c1` and `c2`, 95 to 230 s in `c3`; sums per stage
   2221 s (`c1_m`), 2850 s (`c2_m`), 2385 s (`c3_m`), 1490 s (`c1_e`), 2592 s (`c2_e`), 2675 s
   (`c3_e`), three cells at a time.

#### 3.3.3 Mechanisms

Classes are defined by mechanism, with the lines of the original source. Duplicates are merged: a
class of Section 3.3.1 and a cell of Section 3.3.2 that rest on the same lines are one mechanism.
"Confirmed" means: at least one race-free, in-scenario trace that violates the documentation under
the default (most permissive) reading, whose baseline is clean, is accepted by the real classes
with at least one byte compared. Regression label: "regression-range" = confirmed inside the
regression-exact sub-slice (`LEN` = 3, device silent, realistic gaps) in a configuration the
regression can draw; the regression itself sends multi-segment transactions (`CSAAT` = 1 on all
but the last segment, 2 to 5 transactions on master, 10 to 20 on earlgrey; `SCENARIO.md` Section
3.1), which the slice does not contain. No mechanism is exercised by the unmodified RTL (Section
3.1).

| Mechanism | Original source | Trigger variants (requirement) | master | earlgrey | Regression label | Second command | Mutant (Section 3.4) |
|---|---|---|---|---|---|---|---|
| **K1. The lead time has no lower bound.** | master: `check_csn_lead` reports only a quotient above `csnlead`+1 (`mS`:172-180), and the quotient is 0 (nanoseconds divided by picoseconds, `mS`:153, 163, 173, 487); the order test `mS`:182-183 remains. earlgrey: no timing thread (`eS`:69-80). | first SCK edge earlier than (`CSNLEAD`+1) half periods after the fall of `csb` (REQ-05) | confirmed: `lead_short` 271 of 271; cells `r05` of `c2_m`, `c3_m` | confirmed: 272 of 272; cells `r05` of `c2_e` | regression-range (140 and 138 escapes in the sub-slice) | survives: 82 and 80 two-command escapes with every byte of both commands compared; `lead_short_2nd` 72 and 75 | `lead_ignored` |
| **K2. The trail time has no lower bound.** | master: `check_csaat` ends as soon as `csb` is high (`mS`:424-426, 460-463); its only reports are `csb` still low at the end of the window (`mS`:445-447) and two further SCK edges (`mS`:450-459). earlgrey: no check (`eS`:69-80). | `csb` rises earlier than (`CSNTRAIL`+1) half periods after the last trailing edge (REQ-06) | confirmed: `trail_short` 262 of 262 violating traces; cells `r06` | confirmed: 268 of 268; cells `r06` | regression-range (131, 134) | survives (74, 79; `trail_short_2nd` 75, 79) | `trail_ignored` |
| **K3. The idle time is not checked (earlgrey only).** | earlgrey: `eS`:69-80. master checks it with the documented direction (`mS`:103-130). | `csb` falls earlier than (`CSNIDLE`+1) half periods after its rise (REQ-07) | **not an escape**: 0 of 73 accepted (`:125`); cell `r07` empty in `c2_m` within 92 steps; mutant `idle_ignored` 55 of 55 violating configurations rejected | confirmed: `idle_short_1` 77 of 77; cell `r07` of `c2_e` | regression-range (44); needs two commands back to back | is itself a two-command class (77 of 77 with all bytes compared) | `idle_ignored` |
| **K4. An SCK edge has no time reference.** | the monitor and the scoreboard act on edges of `sck` only (`M`:126-135; `A`:111-134; `mS`:326; `eS`:207); `spi_clk_half_period` sizes delays of the three master timing threads and nothing else (`mS`:118, 161, 439-442, 487) | K4a: SCK phases shorter than `CLKDIV`+1 lines (REQ-02) | confirmed: `sck_fast` 149 of 149; cells `r02` of `c2_m` | confirmed: 142 of 142; cells `r02` of `c2_e` | regression-range (72, 68; needs `CLKDIV` >= 1) | survives (37, 46) | `clkdiv_ignored` |
| | | K4b: SCK phases longer than `CLKDIV`+1 lines | default reading: no violation. Section 3.3.4. | default reading: no violation. Section 3.3.4. | - | - | `clkdiv_plus1` |
| **K5. The level of SCK is not read while `csb` is high**, and the sampling edge is chosen from the sequence's `cpol`/`cpha`, not from the pin. | `M`:50, 126-135; `A`:111-134; `mS`:145, 317; `eS`:205 | K5a: wrong SCK level while `csb` is high, away from the `csb` edges (REQ-01) | confirmed: `sck_idle_level` 300 of 300; cells `r01` | confirmed: 300 of 300; cells `r01` | regression-range (150, 150) | survives (91, 90) | `sck_idle_inv` (contrived); `sck_idle_csb` (race-dependent, not counted) |
| | | K5b: SCK inverted on every line, TXDATA `0x00000000` or `0xffffffff` (REQ-01) | confirmed: 32 of 300 | confirmed: 31 of 300 | regression-range for those two data values only | survives (6, 8) | none |
| **K6. The output enables are not observed.** The scoreboard decodes the resolved line `sio`; an undriven line reads 1 through the bench's pull-up; the bound stability assertions on `cio_sd_en_o` are dead. | `mS`:272-276, `eS`:160-163; `mT`:105-110, `eT`:98-103; `mA`:95, 100; `eA`:43, 54 (Section 3.5) | K6a: `sd[0]` not driven while the bit is 1 (REQ-11; in the free-pin cells also REQ-09, REQ-10: the bit value is wrong on `sd_o[0]` and the pull-up supplies it) | confirmed: `oe_off_on_ones` 236 of 236, `oe_off` 61 of 300 (bytes `0xff`); cells `r09`, `r10`, `r11` | confirmed: 238 of 238, 62 of 300; cells `r09`, `r10`, `r11` | regression-range (120, 121) | survives (73, 70; `oe_off_on_ones_2nd` 72, 69) | `oe_open_drain` |
| | | K6b: `sd[1]` driven by the IP in a TX-only command (REQ-11) | confirmed: `oe_sd1_on` 105 of 105 | confirmed: 101 of 101 | off-regression (contention with the device agent is X in the bench; not representable, `FIDELITY.md` U4) | survives (31, 36) | none |
| | | K6c: `sd[3:2]` driven in Standard mode (REQ-12; the requirement rests on figures only, `requirements.md` REQ-12) | confirmed: `oe_sd32_on` 300 of 300; cells `r12` | confirmed: 300 of 300; cells `r12` | regression-range (150, 150) | survives (91, 90) | `oe_sd32_on` |
| **K7. The status bits are captured and not compared.** | `mS`:748-801; `eS`:507-557 | K7a: `STATUS.ACTIVE` = 1 before the first command (REQ-17) | confirmed: `active_early` 300 of 300; cells `r17` | confirmed: 300 of 300; cells `r17` | regression-range (150, 150) | survives (91, 90) | none |
| | | K7b: `STATUS.ACTIVE` never set (REQ-18 (a), judged at the second transaction only) | confirmed: `active0` 91 of 91 two-command traces; cell `r18` of `c2_m` | confirmed: 90 of 90; cell `r18` of `c2_e` | regression-range (46, 51); the sequences use `ACTIVE` to end the test (`SCENARIO.md` 3.1, step 9), an effect the replay does not model (`FIDELITY.md` OQ4) | is itself a two-command class | `active_stuck0` |
| **K8. The framing of a transaction by `csb` is not checked.** `compare_tx_trans` waits for `csb` low before each byte and takes the newest monitor item; samples left in a replaced item are never examined. | `mS`:317, 199-205; `eS`:205, 86-91; `M`:50-62; `check_phase` `mS`:817-831, `eS`:575-589 | K8a: `csb` high for the idle time between two bytes of one command (REQ-03) | confirmed: `csb_gap` 235 of 235; cells `r03` | confirmed: 246 of 246; cells `r03` | regression-range (150, 150) | survives (75, 77) | none |
| | | K8b: additional SCK pulses after the commanded bytes (REQ-03) | **not an escape**: 0 of 300 accepted (`mS`:458, second further edge) | confirmed: `extra_byte` 198 of 268 violating traces (`eS`:187-247 has no thread after the last byte) | regression-range (107) | 16 of the 198 have two commands; in the others of the two-command traces the samples are compared as bytes of the second command and rejected | none |
| | | K8c: `csb` falls with no command pending (REQ-04) | confirmed by witness only: cells `r04` (a second assertion of `csb` after the single command, without SCK activity that the scoreboard compares) | confirmed by witness only: cells `r04` | constructed traces; no design fault realised | - | none |

Not confirmed, and why.

| Candidate | Result |
|---|---|
| Late launch of transmitted data (`HYPOTHESES.md` H-16; `M`:131-133 reads `sio` once per bit) | **Not a confirmed escape.** Every trace that violates REQ-09/REQ-10 under the default reading has `sio` changing on the line of a sampling edge (race R5): 105 + 207 (master) and 109 + 205 (earlgrey) acceptances, all race-flagged; 30 of 30 sampled per class are rejected under another legal pin order. The same holds for the mutant `sd_o_late` (85 and 86 configurations, 30 of 30 resolution-dependent). The race-free form is visible only with `SD_SKEW = 0` (Section 3.3.4). |
| RX path (REQ-13, REQ-14, REQ-15) | No escape found. `rx_bit_flip` is rejected whenever it violates the default reading (115 of 115 and 101 of 101). The cells `r14` and `r15` are empty within the depth of `c1` (60 steps, both versions) and of `c3_m` (112 steps); they are undecided in `c2` (300 s limit reached at step 60 to 62 of 92). The cell `r13` is undecided in every stage (limit reached at step 52 to 53; at step 101 of 112 in `c3_m`). An undecided cell is not an empty cell. |
| REQ-08, REQ-16 | Empty by construction: with `EOT_CHECK = 0` the bits are never set (the assertion is constant). |


#### 3.3.4 Classes that rest on a stricter reading of the documentation

The traces of this table are specification-clean under the default parameters and are not counted
as escapes. Each row names the oracle setting on which the violation rests; `requirements.md`
11.3 lists both settings as stated blind spots of the default oracle. The unmodified RTL is clean
under each setting (Section 3.1, A1), so the settings are usable as readings.

| Class or mutant | Rests on | Version | Violating under the setting | of these accepted by the real classes (race-free, in-scenario) | Rejected | Mechanism |
|---|---|---|---|---|---|---|
| `sck_stretch`: one SCK half period one line longer | `STRETCH = 0` (REQ-02 as an equality; ambiguity A-04) | master | 300 of 300 | 300 | 0 | K4b |
| | | earlgrey | 300 of 300 | 300 | 0 | K4b |
| `sck_stretch_2nd` | `STRETCH = 0` | master; earlgrey | 91 of 91; 90 of 90 | 91; 90 | 0; 0 | K4b |
| `sck_period_x2`: SCK period doubled | `STRETCH = 0` | master | 300 of 300 | 161 | 139 (`:447`; the lengthened half period after the last sampling edge exceeds the trail window) | K4b |
| | | earlgrey | 299 of 299 | 299 | 0 | K4b |
| mutant `clkdiv_plus1`: every half period after the first one core cycle longer | `STRETCH = 0` | master | 200 of 200 | 0 | 200 (`:447`) | K4b; on master the trail window catches the fault |
| | | earlgrey | 200 of 200 | 200 | 0 | K4b |
| `late_launch_1` with `CLKDIV` = 1: `sd_o[0]` one line late, present on the line before the sampling edge | `SD_SKEW = 0` (REQ-10 on the whole launch window; ambiguity A-06) | master | 102 | 102 | 0 | K9 below |
| | | earlgrey | 96 | 96 | 0 | K9 |
| mutant `sd_o_late` with `CLKDIV` = 1 | `SD_SKEW = 0` | master; earlgrey | 88; 88 | 88; 88 | 0; 0 | K9 |
| `active0`, single command: `STATUS.ACTIVE` never set | `EOT_CHECK = 1` (REQ-18 (b); imports the 16-line end-of-test deadline of the harness, rule 11.4 of `requirements.md`) | master; earlgrey | 209; 210 | 209; 210 | 0; 0 | K7b |
| mutant `active_stuck0`, single command | `EOT_CHECK = 1` | master; earlgrey | 117; 139 | 117; 139 | 0; 0 | K7b |

K9 (stricter reading only). **The data line is read at one instant per bit**, in the time step of
the sampling edge (`M`:131-133); the bound assertions that would observe it between two samples
are dead (Section 3.5). A value that is wrong between the launch edge and the line before the
sampling edge is accepted. Under the default reading only the line before the sampling edge and
the line of the edge are forced, so K9 is a documentation violation only with `SD_SKEW = 0`.
The free-pin cells `s0_only` and `k0_only` are inhabited in `c1_m`, `c2_m`, `c1_e` and (`s0_only`)
`c2_e`; the `k0_only` witnesses of `c2_e` and `c3_m` are discarded (Section 3.3.6, item 3).

#### 3.3.5 Race-dependent acceptances (not confirmed escapes)

A trace of this table violates the documentation under the default reading and is accepted by the
replay engine, but contains a line on which the verdict depends on the order of same-time-step
events (`race_free` = false; races R1, R2, R3, R5 of `harness/replay_spi_host/SETTLED.md` Section
6.1). Under IEEE 1800-2017 the other orders are legal. **Every** such trace of the directed
classes and of the mutant campaign (1 034 traces) was replayed under the six strict pin orders of
the replay engine's race control (`.venv/bin/python experiments/e07_spi_host.py races`;
`results/e07/races.json`; verified 2026-11-24 on the corrected engine).

| Class or mutant | Race | Version | Accepted and violating, race-flagged | Resolution-dependent (rejected under at least one legal pin order) | Accepted under all six orders |
|---|---|---|---|---|---|
| `late_launch_1` (`CLKDIV` = 0) | R5 | master | 105 | **105** | 0 |
| | | earlgrey | 109 | **109** | 0 |
| `late_launch_half` | R5 | master | 207 | **207** | 0 |
| | | earlgrey | 205 | **205** | 0 |
| mutant `sd_o_late` (`CLKDIV` = 0) | R5 | master | 85 | **85** | 0 |
| | | earlgrey | 86 | **86** | 0 |
| mutant `sck_idle_csb` (`CPOL` = 1: SCK reaches its idle level on the line on which `csb` falls and leaves it on the line on which `csb` rises) | R1, R2 | master | 98 | **50** | 48 |
| | | earlgrey | 101 | 0 | 101 |
| mutant `sck_idle_inv` (two-command configurations in which SCK changes on the line of the second fall of `csb`) | R2 | master | 17 | 0 | 17 |
| | | earlgrey | 4 | 0 | 4 |
| `sck_inverted` | R2 | master | 3 | 0 | 3 |
| | | earlgrey | 5 | 0 | 5 |
| `extra_byte` | R1 | earlgrey | 9 | 0 | 9 |

1. A resolution-dependent trace is an undecided case of the bench, not an escape: 847 traces.
2. A race-flagged trace that is accepted under all six orders (187 traces) is still not counted
   as an escape in this report: the six strict orders are not every legal resolution (the engine's
   own single-region update is a seventh; `SETTLED.md` Section 6.2), and the flag is the
   criterion of the replay engine's audit (correction R8). They are candidates for the bench.
3. Conversely, of the race-free escapes, up to 30 per class and mutant were replayed under the six
   orders (Sections 3.3.1 and 3.4): 0 changes of verdict in 1 410 traces.

#### 3.3.6 Controls and limits

1. Vacuity: the cell `clean` (accepted, compared, both oracle layers clean with `CMD_LAT_DEF` = 1)
   is inhabited in `c1_m`, `c2_m`, `c1_e`, `c2_e` (step 38); each witness is accepted by the real
   classes with one byte compared.
2. Controls of the query direction: the classes `data_bit_flip` (600 of 600 rejected) and
   `rx_bit_flip` (216 of 216 default-violating traces rejected), the mutant `ctl_bit_order`
   (Section 3.4), and for master the cell `r07`, which is empty (K3).
3. **Evaluation instant of the cells without a violation.** The oracle's outputs are registered,
   so the cells `s0_only`, `k0_only`, `clean` and `x*`, which require `!spec_viol` on the `eot`
   line, do not see a violation that is established on the `eot` line itself. Every witness is
   therefore judged again by the Python oracle. Three witnesses fail that check and are discarded:
   `k0_only` of `c2_e`, and `k0_only` and `clean` of `c3_m` (each has `sck` at the wrong level on
   the `eot` line, REQ-01). The cells of the form `spec_viol && ...` are not affected: they are
   conservative (a violation on the `eot` line is not counted). A PASS of a `!spec_viol` cell is
   not affected either (the condition checked is weaker than the intended one).
4. A cell names the requirements of the first violation, not a mechanism. One cell can hold
   witnesses of several mechanisms (`r05` of `c2_m` carries REQ-05, REQ-09, REQ-10, REQ-11).
5. No completeness is claimed for the mechanism list. The cells give inhabitation, and emptiness
   of single cells within the stated depth; nothing else.
6. `sp_conf_free` does not model a stalled design, a missing or surplus RXDATA read, or a
   race-dependent trace (Section 3.0, item 6).
7. Not searched: `CLKDIV` > 1, `CSN*` > 1 in the free-pin stages, `LEN` = 3 with two commands, and
   everything outside slice v1 (`SCENARIO.md` Section 5.3, X1 to X16).

#### 3.3.7 Strictness observations (rejections of documentation-legal behaviour that the unmodified RTL does not produce)

By `docs/GLOSSARY.md` none of these is a false alarm: no trace of this section is an output of the
unmodified RTL.

| # | Observation | Version | Evidence | Original source |
|---|---|---|---|---|
| O1 | A trail longer than the design's is rejected. The documentation calls the three chip-select settings minimum bounds (`doc/theory_of_operation.md`: "These settings are all minimum bounds, and delays in the FSM implementation may create more margin"). The window has no slack against the unmodified RTL for either `CPHA` (`SETTLED.md` Q3). | master only | `trail_long_1`, `trail_long_4`: 300 of 300 each rejected (`:447`), specification-clean in both layers except S-04; mutant `ctl_trail_long` (trail one half period longer): 200 of 200 rejected, specification-clean; free-pin cell `x07` (`c1_m`, `c2_m`, step 39); stage `b1t_m` (Section 3.2). Earlgrey accepts all (300, 300, 200). | `mS`:434-448 |
| O2 | With `FULLCYC` = 1 an RXDATA word sampled at the second admissible instant of ambiguity A-08 (one SCK period after the launch, on the line of the next launch edge) is rejected. The unmodified RTL takes the first instant in every calibration trace (S-13 never set). | master, earlgrey | `rx_bit_flip`: 80 (master) and 98 (earlgrey) traces rejected and clean under the default reading, all of them violations with `RX_AMB = 0`; cell `x01` (step 47, all four stages) | `mS`:226-228; `eS`:113-115 |
| O3 | A test that ends with a command not executed is rejected (segment tally). The oracle's default has no deadline (`EOT_CHECK = 0`, silent id S-14). | master, earlgrey | cell `x09` (step 21, all four stages) | `mS`:820; `eS`:578 |
| O4 | A design whose SCK half periods are longer than `CLKDIV`+1 is rejected on master through the trail window, not through a period check. | master only | `sck_period_x2`: 139 of 300 rejected (`:447`); mutant `clkdiv_plus1`: 200 of 200 rejected | `mS`:434-448 |


### 3.4 Realisation of the mechanisms as RTL mutants

Command: `.venv/bin/python experiments/e07_spi_host.py mutants --n 200 --seed 7` (verified,
2026-11-24; `results/e07/mutants_<version>.json`, one example trace per mutant in
`results/e07/mutants/`). Each mutant is the unmodified RTL file of its version with one textual
substitution, with one exception (`sd_o_late`: one substitution that adds a flop, three lines).
Source: `harness/formal_spi_host/make_mutants.py`;
`rtl_harness/spi_host/mutants/e07_<name>_<m|e>/MUTATION.txt`. The same 200 configurations per
version (100 `reg`, 100 `rest`; Section 3.1) are used for every mutant. Mutant and unmodified RTL
are simulated with the same configuration and request times. The baseline is clean in all 400
configurations: 0 specification violations, 400 of 400 accepted. "Activated" = the mutant's trace
differs from the baseline's. "Escape" = the rule of Section 3.0, item 8; `n_compared` is the
port's; in every escape every byte of every command was compared (column "all bytes"). The port
and the real classes agree on every verdict. No mutant run ended without an end of test.

| Mutant | File, substitution | Plausible single fault | Mechanism | Version | Activated | Specification violation, default (ids) | Real classes: accept / reject (site) | **Escapes of 200** | Regression sub-slice | Two commands | All bytes | Race-flagged (not counted) | Six pin orders on 30 escapes: verdict changes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `lead_ignored` | `spi_host_fsm.sv`: `WaitLead: wait_cntr_d = 4'h0` for `csnlead` | yes | K1 | master | 154 | 154 (REQ-05) | 200 / 0 | **154** | 76 | 69 | 154 | 0 | 0 |
| | | | | earlgrey | 156 | 156 (REQ-05) | 200 / 0 | **156** | 77 | 46 | 156 | 0 | 0 |
| `trail_ignored` | `WaitTrail: wait_cntr_d = 4'h0` for `csntrail` | yes | K2 | master | 145 | 111 (REQ-06) | 200 / 0 | **111** | 53 | 42 | 111 | 0 | 0 |
| | | | | earlgrey | 147 | 124 (REQ-06) | 200 / 0 | **124** | 55 | 35 | 124 | 0 | 0 |
| `idle_ignored` | `WaitIdle: wait_cntr_d = 4'h0` for `csnidle` | yes | K3 | master | 151 | 55 (REQ-07) | 145 / 55 (`:125`) | **0** | - | - | - | 0 | - |
| | | | | earlgrey | 146 | 40 (REQ-07) | 200 / 0 | **40** | 18 | 40 | 40 | 0 | 0 |
| `clkdiv_ignored` | clock counter reloads `16'h0` for `clkdiv` | yes | K4a (and K1, K2: lead and trail are counted in the same shortened half periods) | master | 93 | 93 (first violation REQ-05) | 168 / 32 (`:125`, the idle check, in two-command configurations) | **61** | 28 | 7 | 61 | 0 | 0 |
| | | | | earlgrey | 91 | 91 (REQ-05) | 200 / 0 | **91** | 46 | 30 | 91 | 0 | 0 |
| `sck_idle_inv` | `sck_d` uses `cpol ^ (state_d == Idle)` | **no (contrived)**: constructed so that SCK leaves the wrong level before `csb` falls | K5a | master | 200 | 200 (REQ-01) | 200 / 0 | **183** | 97 | 66 | 183 | 17 | 0 |
| | | | | earlgrey | 200 | 200 (REQ-01) | 200 / 0 | **196** | 99 | 57 | 196 | 4 | 0 |
| `sck_idle_csb` | `sck_d` uses `cpol & ~csb_single_d` | yes | K5 | master | 98 | 98 (first violation REQ-03) | 200 / 0 | **0** | - | - | - | **98** | 12 of 30 race-flagged traces |
| | | | | earlgrey | 101 | 101 (REQ-03) | 200 / 0 | **0** | - | - | - | **101** | 0 of 30 |
| `oe_open_drain` | `spi_host.sv`: `sd_en = output_en ? (sd_en_core & ~sd_out) : 4'h0` | yes | K6a | master | 173 | 173 (REQ-11) | 200 / 0 | **173** | 88 | 80 | 173 | 0 | 0 |
| | | | | earlgrey | 174 | 174 (REQ-11) | 200 / 0 | **174** | 88 | 60 | 174 | 0 | 0 |
| `oe_sd32_on` | `spi_host_fsm.sv`: Standard mode `sd_en_o[3:2] = 2'b11` | yes | K6c | master | 200 | 200 (REQ-12) | 200 / 0 | **200** | 100 | 83 | 200 | 0 | 0 |
| | | | | earlgrey | 200 | 200 (REQ-12) | 200 / 0 | **200** | 100 | 61 | 200 | 0 | 0 |
| `active_stuck0` | `assign active_o = 1'b0` | yes | K7b | master | 200 | 83 (REQ-18; the two-command configurations) | 200 / 0 | **83** | 44 | 83 | 83 | 0 | 0 |
| | | | | earlgrey | 200 | 61 (REQ-18) | 200 / 0 | **61** | 28 | 61 | 61 | 0 | 0 |
| `sd_o_late` | `spi_host.sv`: `cio_sd_o[0]` through one additional flop | **no (contrived)** | K9 | master | 173 | 85 (REQ-09, REQ-10; `CLKDIV` = 0) | 200 / 0 | **0** | - | - | - | **85** | 30 of 30 race-flagged traces |
| | | | | earlgrey | 174 | 86 (REQ-09, REQ-10) | 200 / 0 | **0** | - | - | - | **86** | 30 of 30 |
| `clkdiv_plus1` | clock counter reloads `clkdiv + 16'h1` | yes | K4b | master | 200 | 0 (200 with `STRETCH = 0`) | 0 / 200 (`:447`) | **0** | - | - | - | 0 | - |
| | | | | earlgrey | 200 | 0 (200 with `STRETCH = 0`) | 200 / 0 | **0** (Section 3.3.4) | - | - | - | 0 | - |
| `ctl_bit_order` (control) | `spi_host_shift_register.sv`: `sr_q[6]` for `sr_q[7]` | yes | - | master | 182 | 182 (REQ-09, REQ-10) | 18 / 182 (`:338`) | **0** | - | - | - | 0 | - |
| | | | | earlgrey | 173 | 173 (REQ-09, REQ-10) | 27 / 173 (`:219`) | **0** | - | - | - | 0 | - |
| `ctl_trail_long` (control of master's trail check; observation O1) | `WaitTrail: wait_cntr_d = csntrail + 4'h1` | yes | - | master | 200 | 0 | 0 / 200 (`:447`) | **0** | - | - | - | 0 | - |
| | | | | earlgrey | 200 | 0 | 200 / 0 | **0** | - | - | - | 0 | - |

Reading of the table.

1. The acceptance of an activated, violating configuration is 100 % for every escape mutant on
   earlgrey, and on master for every escape mutant except `clkdiv_ignored` (61 of 93; the 32
   rejections come from the idle check in back-to-back two-command configurations). The fraction
   "escapes of 200" below 100 % is the fraction of configurations in which the fault is activated
   and violates the default reading (for example `CSNLEAD` > 0 for `lead_ignored`; two commands
   for `active_stuck0`), not a detection rate of the checker.
2. `trail_ignored`: 34 (master) and 23 (earlgrey) activated configurations are not violations:
   with `CPHA` = 1 the remaining trail is still at the documented minimum (Section 3.1, A4).
3. `idle_ignored` and `ctl_trail_long` are the controls of master's two live timing checks: every
   violating (`idle_ignored`) or deviating (`ctl_trail_long`) configuration is rejected.
4. The mechanisms K5b, K6b, K7a, K8a, K8b and K8c have no mutant. K8b cannot be realised by a
   one-line fault in the slice: a design that clocks an additional byte waits for TX data that the
   environment does not supply and stalls.
5. The rates are single-transaction and two-transaction acceptance counts in slice v1. They are
   not regression escape rates (Section 3.3.3, first paragraph).


### 3.5 Experiment E: dead and vacuous checks (checker defects)

These are defects of the checker that are independent of any design fault. Execution evidence:
`harness/replay_spi_host/SETTLED.md` (Sections 3.5, 6), `harness/replay_spi_host/README.md`
Section 6.5, the two audits, and the control experiment of this report
(`.venv/bin/python experiments/e07_spi_host.py controls`; `results/e07/controls.json`; 60
regression sub-slice recordings of the unmodified RTL per version).

| # | Check | Version | Defect | Original source | Execution evidence | Control: the check as apparently intended |
|---|---|---|---|---|---|---|
| D1 | `check_csn_lead`, comparison `actual_clk_ticks > csnlead + 1` | master | **Vacuous.** `start_time` and `end_time` are `$time` values in nanoseconds; the divisor `spi_clk_half_period` is in picoseconds. The quotient is 0 for every lead below 1000 (`CLKDIV`+1) cycles. Only the order test `mS`:182-183 is live. | `mS`:153, 163, 172-180, 487 | `SETTLED.md` Q9 and Section 3.5 (engine: ACCEPT for a lead of 4 and of 16 lines); `$time` probe of this report: 2178 at 2 178 000 ps; replay audit Section 6 (instrumented: `start=407 end=442 half=10000 q=0`; 224 evaluations, quotient 0); `lead_long_1`, `lead_long_12`: 600 of 600 accepted (Section 3.3.1 data). The bench's time unit is `1ns/1ps` at both commits (`harness/spi_host/INTERFACE_CHECKER.md`, last section: `hw/dv/tools/dvsim/common_sim_cfg.hjson` line 58 at d19cc6e4 and line 56 at 5f6c2406, passed to the simulators as `-timescale`), so the vacuity holds upstream and not only in the replay build. | **Rejects the unmodified RTL.** Replay control build with a 1 ps time unit (not the bench): 31 of 60 recordings rejected at `spi_host_scoreboard.sv`:179, which are the 31 recordings with `CPHA` = 0 (0 of 29 with `CPHA` = 1). Port with `INTENDED[0]`: the same 31 (60 of 60 verdicts equal to the control build); 160 of 300 and 135 of 300 calibration configurations, exactly those with `CPHA` = 0. Formal stage `b1i_m`: `a_reject` fails at step 32 for the all-zero configuration (re-simulation identical; the engine accepts the trace; the intended port reports the lead count on line 7). Cause: the measured interval ends a quarter period after the first data-launch edge, which for `CPHA` = 0 is the trailing edge of the first pulse (`mS`:159-163, 190-195), so the quotient is `CSNLEAD`+2. Correcting the units alone makes the check reject legal traffic. |
| D2 | bound `spi_host_data_stable_sva`, two properties per bit of `cio_sd_i` and `cio_sd_en_o` | master | **Dead.** Both properties are written `disable iff (rst_ni)`; `rst_ni` is the active-low reset, so they are disabled whenever the design is out of reset. | `mA`:95, 100 | 0 reports of the bound instance on 60 recordings, on 45 `late_launch_half` traces (data changing on the sampling edge) and on 52 `oe_off_on_ones` traces (`sd_en` toggling inside a byte); the checker's clock is live (65 changes for 65 of `cio_sck_o`). Replay validation: 0 reports in 3274 replays. | The same module with `rst_ni` tied low reports on 60 of 60 recordings of the unmodified RTL (1143 reports); port with `INTENDED[1]`: 60 of 60 rejected. The property as written (`!$changed` between consecutive sampling edges) rejects valid data. |
| D3 | the same module at 5f6c2406 | earlgrey | **Never evaluated.** Both checker instances are connected with `.sck_o (sck_o)`; the module has no such port or declaration (its clock port is `cio_sck_o`, `eA`:7). `sck_o` is an implicit, undriven net. | `eA`:43, 54 | The checker's clock net changes once (initialisation) while `cio_sck_o` changes 130 times; 0 reports on 60 recordings, 47 `late_launch_half` and 53 `oe_off_on_ones` traces. `verilator --lint-only -Wall` reports the implicit net (`README.md` 6.5). | The same module clocked by `cio_sck_o` reports on 40 of 60 recordings of the unmodified RTL (852 reports); port with `INTENDED[1]`: the same 40. |
| D4 | `stall_flag` of `check_csaat` | master | **Sticky.** The flag is declared in the forked block, set by one stalled iteration and never cleared; from then on the loop cannot end by count and the final check `mS`:445-447 is not reached: one line with `STATUS.TXSTALL` or `RXSTALL` = 1 inside the window removes the trail bound for the rest of the transaction. | `mS`:397, 413-431 | Port audit, scenario row 15 and finding F2 (trail +1 and +4 with one stalled line: ACCEPT); `FIDELITY.md` class `dir:trail+n_stall` (8 of 12 ACCEPT against 12 of 12 REJECT without the stall bit). The unmodified RTL sets no stall bit in the slice (Section 3.1, A7; assertion `a_stall`), so the defect is not reachable in slice v1; this report makes no escape claim from it. | - |
| D5 | `check_csn_lead`, message of the order test | master | **Misreports.** `end_time` is declared outside the loop and keeps the value of the previous iteration; "SPI Clock was ticking before CSB went low" (`mS`:183) is issued when `csb` rises before any data-launch edge. | `mS`:134, 153-163, 182-183 | `FIDELITY.md` 9.2, P-2 (`dir:no_sck`: 12 of 12 rejected with `:183`); port audit, row 21. | - |

Not defects, recorded for completeness (`harness/replay_spi_host/README.md` 6.5): the `dv/tb.sv`
assertions are vacuous in the slice (antecedent `passthrough_en`); the interface's one-hot check
of `csb` cannot fire with `NumCS` = 1; the monitor's X check cannot be exercised in a 2-state
engine.


### 3.6 Experiment D: comparison with arXiv:2611.26588

Every statement about the paper is taken from `docs/PRIOR_ART_VERIFIED.md` (Sections 3.3, 3.6,
3.7).

1. What the paper states about this scoreboard (Sec. V-A, p. 4, for `earlgrey_1.0.0`): "The SPI
   Host scoreboard compares only the transmitted and received bytes; chip-select timing parameters
   are never checked." It reports 16 candidate escapes for SPI Host, 14 confirmed and 12
   reproduced (Table II), and one documentation/RTL anomaly for SPI Host among nine in total
   (Sec. VI-D). It gives no file or line reference for the blind spot, does not name the mutants,
   and one SPI Host test (`status_stall`) is excluded from its regression. It studies commit
   5f6c2406 only.
2. Coverage of the stated blind spot by this experiment, earlgrey:

   | Part of the paper's sentence | Result here | Section | How guided the query was |
   |---|---|---|---|
   | "chip-select timing parameters are never checked": lead | Confirmed on the real classes: K1 (`lead_short` 272 of 272; mutant `lead_ignored`). | 3.3.1, 3.4 | Directed: the class was named in the assignment and in `HYPOTHESES.md` H-1. The free-pin cell `r05` reaches it without a constraint that points to it, but the cell is defined by REQ-05, which is the lead requirement. |
   | the same: trail | Confirmed: K2 (`trail_short` 268 of 268 violating traces; mutant `trail_ignored`). | 3.3.1, 3.4 | As above (H-2; cell `r06`). |
   | the same: idle | Confirmed: K3 (`idle_short_1` 77 of 77; mutant `idle_ignored`). | 3.3.1, 3.4 | As above (H-9; cell `r07`). |
   | "compares only the transmitted and received bytes" | Confirmed and decomposed into mechanisms K4 to K6, K8, K9 (SCK half period, SCK idle level, output enables, status bits, transaction framing), each with source lines and an acceptance count. | 3.3.3 | Directed for the classes of the replay validation; the cells `r01`, `r02`, `r03`, `r11`, `r12`, `r17`, `r18` are defined by the requirement, not by the mechanism. |

   The experiment does not rediscover the blind spot "unguided": every class was a hypothesis
   written down from reading the checker before any search (`harness/spi_host/HYPOTHESES.md`).
3. Not stated in the paper and established here:
   a. the master scoreboard (d19cc6e4), which has three timing checks that the earlgrey scoreboard
      lacks (`mS`:103-195, 388-468): its idle check has the direction of the documentation and
      rejects (`idle_short_1` 0 of 73 accepted); its lead check is vacuous; its trail check bounds
      the trail from above with no slack and not from below;
   b. the dead stability assertions of both versions and the vacuous lead comparison of master
      (Section 3.5);
   c. the distinction between confirmed escapes and race-dependent acceptances (a late data
      launch is not a confirmed escape);
   d. acceptance counts per deviation class and per RTL fault, and the bounded statements of
      Section 3.2.
4. No comparison of individual mutants is possible: the paper does not list its 16 candidates.
   The counts 14 of 16 and the counts of this report measure different things (confirmed candidate
   mutants there; accepted configurations per constructed fault here).
5. The one SPI Host documentation/RTL anomaly of the paper is not identified in the verified
   record. This experiment found no RTL-versus-documentation discrepancy in slice v1 (Section 3.1,
   A1); the slice may not contain the paper's anomaly.


### 3.7 Stage table

Wall times were measured on a machine shared with a second experiment and two audits (Section
3.0, item 10); the first calibration run, before that load, took 24 s and 19 s for the two master sets that
took 465 s and 375 s in the second.

| Stage | Tool | Size | Depth | Wall (s) | Result |
|---|---|---|---|---|---|
| A: calibration | Verilator 5.050 (RTL and real classes), Python oracle and port | 1200 configurations | - | 1312 (second run) | Section 3.1 |
| B: sweep | the same | 6144 recordings (1024 `CONFIGOPTS` values x 3 kinds x 2 versions) | - | 758 + 355 | Section 3.2.1 |
| B: `b1_m`, `b1_e` | SymbiYosys bmc, `abc bmc3`; counterexample replay `smtbmc yices` | `sp_conf_rtl`: 165 000 AND gates after lowering | 94 | 770 + 903; 910 + 803 (vacuity run + main run) | PASS |
| B: `b1c_m`, `b1c_e`, `b1t_m`, `b1i_m` | the same | the same | 94 (fails at 45, 45, 47, 32) | 459; 368; 330; 300 | FAIL as expected |
| B: `b2` to `b4` | the same | the same | 120 to 149 | 2400 each (limit) | Section 3.2.2 |
| B, abandoned: `smtbmc yices`, cover mode, on `sp_conf_rtl` | SymbiYosys cover, Yices 2 | - | stopped at step 29 | 120 | 14 s per step at step 29; replaced by `abc bmc3` |
| C: directed classes | Verilator, Python | 12 994 changed traces; 6 pin orders on 1 097 of them | - | 2548 + 540 (replay only) | Section 3.3.1 |
| C: `c1_m`, `c1_e` | SymbiYosys bmc, `abc bmc3`, one cell per run | `sp_conf_free`, 31 cells | 60 | 2221; 1490 (sum over cells) | Section 3.3.2 |
| C: `c2_m`, `c2_e` | the same | 31 cells | 92 | 2850; 2592 | Section 3.3.2 |
| C: `c3_m`, `c3_e` | the same | 21 cells | 112 | 2385; 2675 | Section 3.3.2 |
| C, abandoned: `smtbmc yices`, cover mode, on `sp_conf_free` (earlgrey, bounds of `c1`) | SymbiYosys cover, Yices 2 | 31 covers | 44 | 581 | same cells reached as `c1_e` up to step 43; replaced |
| Mutants | Verilator, Python | 26 mutants x 200 configurations, plus baselines: 5600 traces; 6 pin orders on 591 | - | 294 + 227 | Section 3.4 |
| E: controls | Verilator (engine and control build `ps`), Python | 120 recordings, 317 changed traces | - | about 600 | Section 3.5 |

### 3.8 Claims a paper may make

Each claim is for the unmodified SPI Host monitor and scoreboard classes in the reduced replay
environment (TL-UL agent, sequences and `cip_base_scoreboard` stubbed; Verilator 5.050, 2-state),
in slice v1 (Standard mode, one chip-select, one or two single-segment commands, `CSAAT` = 0,
`LEN` in {0, 1, 3}, `CLKDIV` 0..1, `CSN*` 0..3), both pinned versions unless stated. None is
established in the dvsim bench. None is audited. The oracle is revision 2, without an independent
audit.

| # | Claim |
|---|---|
| 1 | Baseline: in 1200 configurations of slice v1 (600 of them in the regression-exact sub-slice) the unmodified RTL of both versions shows no violation of the documentation oracle, under the default parameters and under `STRETCH = 0`, `SD_SKEW = 0`, `RX_AMB = 0` and `EOT_CHECK = 1`, and is accepted by the real classes with every expected byte compared. No RTL-versus-documentation discrepancy was found in the slice. |
| 2 | No false alarm was found: the real classes reject no trace of the unmodified RTL in 7864 replayed recordings (1720 sampled; 6144 that cover every one of the 1024 `CONFIGOPTS` values of the slice in the regression-exact sub-slice, with one and with two commands), and the bounded statements of Section 3.2.3 hold, in that wording: complete for `CLKDIV` = 0, `CSN*` = 0, `LEN` = 0, one command; partial (a prefix of the trace) for the larger spaces. |
| 3 | Neither scoreboard bounds the lead time or the trail time from below. A design that ignores `CSNLEAD` is accepted in every configuration in which the fault is active (154 and 156 of 200), one that ignores `CSNTRAIL` in every configuration in which it violates the documented minimum (111 and 124 of 200); every byte of every command is compared in each. |
| 4 | The master scoreboard checks the idle time with the direction of the documentation (55 of 55 violating configurations of a design that ignores `CSNIDLE` rejected; the corresponding free-pin cell is empty within 92 steps for two commands, `CLKDIV` <= 1, `CSN*` <= 1). The earlgrey scoreboard does not check it (40 of 40 accepted). |
| 5 | Neither scoreboard has a time reference for SCK edges: a design whose SCK half period is one core cycle where two are configured is accepted (61 of 93 on master, where the idle check rejects the remaining two-command configurations; 91 of 91 on earlgrey). A half period that is too long is a documentation violation only under the reading `STRETCH = 0`; under that reading earlgrey accepts it in 200 of 200 configurations and master rejects it in 200 of 200, through its trail window and not through a period check. |
| 6 | The level of SCK while `csb` is high, the output enables of all four data lines, the status bit `ACTIVE`, and a deassertion of `csb` between two bytes of one command are not checked by either version; the earlgrey scoreboard also accepts a transaction with an additional byte. Each is confirmed on race-free traces with the counts of Section 3.3.1. |
| 7 | Master's lead comparison is vacuous (nanoseconds divided by picoseconds; the bench's time unit is `1ns/1ps` at both commits) and the stability assertions bound to `cio_sd_i` and `cio_sd_en_o` are dead in both versions (inverted `disable iff` on master; an implicit, undriven clock net on earlgrey). With the units made consistent the lead check rejects the unmodified RTL in every configuration with `CPHA` = 0; with the disable removed or the clock connected the stability check reports on 60 of 60 and 40 of 60 recordings of the unmodified RTL. The checks cannot be repaired by the one-line change their text suggests. |
| 8 | A late launch of transmitted data is accepted by the replay engine only on traces whose verdict depends on the order of same-time-step events; under another legal order the same traces are rejected (626 of 626 traces of the two classes and 171 of 171 configurations of the mutant `sd_o_late`, each replayed under the six pin orders). It is not a confirmed escape. |
| 9 | Master rejects a trail one half period longer than the design's (200 of 200 configurations of such a design; 600 of 600 lengthened recordings), although the documentation calls the setting a minimum bound. The unmodified RTL does not produce such a trail; this is a strictness observation, not a false alarm. |
| 10 | Nine mechanisms (K1 to K9), of which K9 rests on a stricter reading; no completeness of the list. |
| 11 | The blind spot that arXiv:2611.26588 states for the earlgrey SPI Host scoreboard ("compares only the transmitted and received bytes; chip-select timing parameters are never checked") is reproduced on the real classes and decomposed into mechanisms with source lines and acceptance counts; the master scoreboard, the dead and vacuous checks and the race-dependent cases are not in the paper. |

Claims a paper may not make from E07: that the mechanism list is complete or closed; that any
class was found unguided (every class was a written hypothesis before the search); that the
counts are regression escape rates (the regression sends multi-segment transactions with
`CSAAT` = 1, which the slice does not contain); that a late data launch, an SCK idle-level fault
that touches the `csb` edges, or any other race-flagged trace is an escape; that master's
rejection of a lengthened trail is a false alarm; that the bounded statements cover `CLKDIV` > 1,
`CSN*` > 1, `LEN` > 0 beyond the stages named, more than two commands, or the regression range;
that anything holds in the dvsim bench; that the stall-flag defect D4 is reachable in the slice.


### 3.9 Requested oracle corrections

Recorded for the oracle owner; `spec_spi_host/` is not edited. None changes a verdict of the
specification layer under the default parameters on the unmodified RTL.

| # | Item | Observation | Request |
|---|---|---|---|
| 1 | S-01, `CMD_LAT_DEF` | The default 0 places the fall of `csb` on the line of the COMMAND event, which the bus path cannot produce (condition N3 of the checker ports; 1200 of 1200 calibration traces have a latency of at least 1). No single constant silences S-01: the first command has latency 1 + (`CSNIDLE`+1)(`CLKDIV`+1) when `CONFIGOPTS` differs from its reset value and 1 otherwise; a second command written after the first has ended has latency 1. | Default 1; and a default that adds the documented idle wait of "Idle Time Delays When Changing Configurations" to the first command after a configuration change. Until then S-01 carries no information on RTL traces. |
| 2 | `STRICT = 1` | Reports REQ-04 (from S-01) or REQ-01 (from S-08) on 1200 of 1200 traces of the unmodified RTL. The verdict freezes at the first violation, so what `STRICT` would report later in a trace (S-04 is charged to REQ-06) is not observed. | Either remove S-01, S-04 and S-08 from the ids that `STRICT` charges, or state in `requirements.md` 9.3 that `STRICT` is not a reading that the unmodified design satisfies. No result may rest on it. |
| 3 | S-04, S-08, S-10 | Set by the unmodified RTL in every configuration with `CPHA` = 1 (trail one half period longer), `CPOL` = 1 (polarity applied with the first command) and in two-command traces (status one cycle behind). | Record the three as calibrated silent ids in `silent_defaults.md`. |
| 4 | REQ-18 (a) | Judged only at the falling edge of `csb` of the second transaction. A design whose `STATUS.ACTIVE` is never set is specification-clean under the default parameters in every single-command trace (209 and 210 of 300 `active0` traces; 117 and 139 of 200 `active_stuck0` configurations) and is reported only with `EOT_CHECK = 1`. The sentence "once the command has started `STATUS.ACTIVE` will go high" needs no end-of-test deadline to be judged at the rising edge of `csb` of the same transaction. | Evaluate REQ-18 (a) at `R_1` (and (b) at the rising edge of `csb` of the last transaction), with a stated tolerance for the one-cycle lag of the register. |
| 5 | REQ-13, `RX_AMB` | The second sampling instant admitted for `FULLCYC` = 1 is never taken by the unmodified RTL (S-13 is set in 0 of 1200 calibration traces), and the scoreboard rejects a word sampled at it (observation O2). | Review A-08 against the device timing of INTERFACE.md Section 5; if the first instant is the only one the documentation supports, make `RX_AMB = 0` the default. |
| 6 | Blind spots `STRETCH = 1`, `SD_SKEW = 1` (`requirements.md` 11.3) | Both stricter settings are clean on the unmodified RTL (0 of 1200). With the defaults, a design with every SCK half period one cycle too long (mutant `clkdiv_plus1`; accepted by earlgrey in 200 of 200 configurations) and a design with `sd_o[0]` one cycle late at `CLKDIV` = 1 (mutant `sd_o_late`; 88 of 88 accepted) are specification-clean. The review rule of `silent_defaults.md` 5.1 (S-05 with both stall bits 0 is a candidate finding against `CONFIGOPTS.CLKDIV`) applies to every one of these traces. | Decide whether a lengthened SCK phase without a stall indication is a violation of the register description ("The period of sck, T(sck) then becomes `2*(CLK_DIV+1)*T(core)`"); if so, make `STRETCH = 0` the default when `st_txstall = st_rxstall = 0`. |
| 7 | Registered outputs | `spec_viol`, `silent_viol` and `cfg_oob` show the verdict of line *i* on line *i* + 1, while the checker ports are combinational on line *i*. A product machine that evaluates both on the `eot` line misses a violation on that line (Section 3.3.6, item 3). | State the one-line latency in `requirements.md` 1.3, or add combinational outputs. |
| 8 | Revision 2 | No independent audit. | Audit before the results of Sections 3.3 and 3.4 are used outside this repository. |

## 4. Corrections to earlier claims

| # | Earlier claim (where it was made) | Correction | Evidence |
|---|---|---|---|
| C1 | `harness/spi_host/SCENARIO.md` Section 6: "`spec_viol ∧ ¬chk_err`, master: reached for ... late data launch (H-16)"; `HYPOTHESES.md` H-16: a trace with zero set-up time "is accepted". | Under the default reading every such acceptance is race-dependent and is rejected under another legal pin order. It is not a confirmed escape. The race-free form violates the documentation only with `SD_SKEW = 0`. | Sections 3.3.1 (note 5), 3.3.5. |
| C2 | `HYPOTHESES.md` H-6: "`st_active` = 0 during a transaction is accepted" as an escape. | Accepted by the classes in 600 of 600 traces; a specification violation under the default parameters only when two commands are issued (REQ-18 (a) is judged at the second transaction). | Section 3.3.1, `active0`; requested correction 4. |
| C3 | `HYPOTHESES.md` H-7: "Master accepts one extra edge with `CPHA` = 1". | Not tested here. Master rejects a full additional byte in 300 of 300 traces. | Section 3.3.1, `extra_byte`. |
| C4 | `harness/replay_spi_host/README.md` Section 6.3, note 1: the accepted perturbations are "candidate escapes" (913 on master, 1183 on earlgrey). | With the oracle applied, the classes `sck_stretch`, `sck_period_x2`, `lead_long_*` and (earlgrey) `trail_long_*` are not violations under the default reading; `late_launch_*` is race-dependent. The remaining classes are confirmed (Section 3.3.3). | Sections 3.3.1, 3.3.4. |
| C5 | `AGENTS.md` Section 1: "Later targets, not started: OpenTitan SPI Host and CSRNG". | SPI Host: components delivered and audited (ports, replay engine), experiment E07 recorded in this report. | This report. |

## 5. Open items

1. Not yet established: any statement of this report in the dvsim bench. Required: the bench
   with one mutant per mechanism (`lead_ignored`, `trail_ignored`, `idle_ignored` on earlgrey,
   `clkdiv_ignored`, `oe_open_drain`, `oe_sd32_on`, `active_stuck0`) at the regression seeds.
2. Not yet established: whether the mechanisms survive the regression's multi-segment
   transactions (`CSAAT` = 1) and its 2 to 20 transactions per test. Required: an extension of the
   ports and of the replay plan to `CSAAT` = 1 and to more than two commands (`FIDELITY.md` OQ6),
   then the mutant campaign on that scenario.
3. Not yet established: the verdict of the bench's simulators on the race-flagged traces
   (`late_launch_*`, `sd_o_late`, `sck_idle_csb`). Required: the same traces on the simulators the
   bench is developed for (`FIDELITY.md` OQ1).
4. Not yet established: the bounded statements for `LEN` = 3, for `CLKDIV` = 1 with `CSN*` = 1 and
   for two commands beyond the steps reached (Section 3.2.2). Required: longer runs on an idle
   machine, or a decomposition of the query (fixed request times; one `CPOL`/`CPHA` mode per run).
5. Not yet established: the RX cells `r13`, `r14`, `r15` at the bounds of `c2` (Section 3.3.2).
   Required: runs without the 300 s limit.
6. Not yet established: the free-pin cells evaluated one step after the `eot` line, which removes
   the discarded witnesses of Section 3.3.6, item 3. Required: a change of `sp_conf_free.sv` and a
   rerun of the `!spec_viol` cells.
7. Not yet established: the oracle revision 2 by an independent audit; the eight requested
   corrections of Section 3.9.
8. Not yet established: the sequence-level effect of `STATUS.ACTIVE` stuck at 0 (the sequences
   wait for `ACTIVE` = 0 to end a test; `SCENARIO.md` 3.1, step 9) and of `csr_spinwait`
   time-outs for any mutant. Required: the dvsim bench.
9. Not yet established: the identity of the one SPI Host documentation/RTL anomaly of
   arXiv:2611.26588 and of its 16 candidate mutants. Required: the paper's artifact, if published.
10. Not yet established: an independent audit of this report (`AGENTS.md` 3.4).

## 6. Next steps

1. Lead: commission the independent audit of E07 (artifact: this report, `results/e07/`,
   `harness/formal_spi_host/`). Completion: `docs/AUDIT_E07.md` with a verdict per mechanism,
   per bounded statement and per dead-check entry.
2. Oracle owner: decide the requested corrections of Section 3.9; audit revision 2. Completion:
   revision 3 of `spec_spi_host/` or a recorded refusal per item.
3. Port and replay owners: extend scenario v1 to `CSAAT` = 1 and to more than two commands.
   Completion: `FIDELITY.md` OQ6 closed and the mutant campaign of Section 3.4 rerun.
4. Experiment owner: rerun the stages `b2` to `b4` and the undecided cells without a time limit
   on an idle machine; change `sp_conf_free.sv` as in open item 6. Completion: Sections 3.2.2 and
   3.3.2 without "limit reached".
5. Lead: update `README.md` Section 4 (status table: SPI Host components delivered and audited,
   E07 recorded, not audited), `MEMORY.md` (decisions: `abc bmc3` in place of `smtbmc` for the
   SPI Host machines; registered oracle outputs; the audits' constraints on stall bits, read
   count and races; pitfalls: counterexample replay of more than 100 steps fails under load; the
   earlgrey translation needs `eg_unused_prims.v`) and `AGENTS.md` Section 1.
6. Lead: decide whether D1 to D3 (vacuous lead comparison, dead stability assertions) are
   reported upstream; each is reproducible from the cited lines without this repository.
