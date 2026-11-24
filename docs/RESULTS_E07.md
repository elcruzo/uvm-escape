# Session report: E07, conformance of the OpenTitan SPI Host UVM checker with the documentation

Date: 2026-11-24; revision 2: 2026-11-24. Author: agent (experiment E07). Commit range: revision 1 is
commit 91df755; revision 2 is uncommitted.

Revision 2, after the adversarial audit `docs/AUDIT_E07.md` (27 ruled items: 9 confirmed, 15
confirmed with qualification, 3 refuted). Every required correction of its Section 11 is applied;
Section 4 lists them (C6 to C21). The first revision is superseded.

Status: **audited once (`docs/AUDIT_E07.md`); revision 2 is not re-audited.** Every mechanism
listed as confirmed is replay-confirmed on the real, unmodified SPI Host monitor and scoreboard
classes in the reduced environment of `harness/replay_spi_host/` (Verilator 5.050, 2-state), in
scenario v1 of `harness/spi_host/SCENARIO.md`: Standard mode, one chip-select, one or two
single-segment commands, `CSAAT` = 0, `LEN` in {0, 1, 3}, `CLKDIV` in 0..1, `CSN*` in 0..3. The
replay executes the scoreboard, the monitor, the interface check and the bound assertions; it
does not execute the pull-ups of `dv/tb.sv` (modelled), the device agent or the sequences
(Section 3.0, item 11). Three entries that revision 1 listed as escapes are refuted (SCK faster
than `CLKDIV`, `sd[3:2]` driven, `STATUS.ACTIVE` never set; Section 3.3.3). Nothing is established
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
10. Incident: after the lead's process was interrupted, two instances of this agent ran on the
   same directories from about 06:00 to 08:05 local time. They overwrote each other's section
   drafts under `build/formal_spi_host/` and, once, the report, until they coordinated through a
   note file in `harness/formal_spi_host/`; from then on one instance ran the formal driver, the
   sweep and the simulated vacuity evidence and the other the race re-validation and the review
   of the assembled report. The note file was deleted at the end of the session by agreement and
   was never committed; no record of it exists. The audit examined the jointly written parts
   (sweep, simulated vacuity, larger-stage records) and found them real, reproducible and
   consistent with the files on disk (`docs/AUDIT_E07.md`, Section 2). Revision 2 was written by
   one instance, after a check that no other instance was running.
11. Revision 2: applied the corrections of `docs/AUDIT_E07.md`, Section 11; added the stage
   `followup` to `experiments/e07_stages.py` (comparisons on or after the violation; replays
   with a STATUS read; `results/e07/followup.json`); `sweep()` now stores per-recording records;
   corrected the mechanism labels in `make_mutants.py` and regenerated the 26 `MUTATION.txt`
   files (no RTL file of a mutant changed). No formal stage was rerun; no file under
   `spec_spi_host/`, `checker_models/` or `harness/replay_spi_host/` was edited.

`README.md`, `MEMORY.md` and `AGENTS.md` are not updated; Section 6 lists the entries they need.

## 3. Results

### 3.0 Method

1. **Machines.** Solver step 0 is the reset step. Bookkeeping registers are cleared before trace
   line 0. In `sp_conf_rtl` trace line 0 is solver step 24 (`line_valid` is first 1 in the sample
   with `t` = 24 of every stored counterexample; corrected in revision 2, revision 1 said 26). An
   assertion written in the clocked block is reported one frame after its condition holds: a run
   to depth *N* + 1 covers frames 0..*N* and establishes the conditions on steps 0..*N* - 1,
   which are trace lines 0..*N* - 25.

   | Machine | Pins | Free | Assumed |
   |---|---|---|---|
   | `sp_conf_rtl` | driven by the unmodified `spi_host` top with its register block and TL-UL interface through `spi_host_rtl_wrap` (export build, sv2v 0.0.13 translation; `rtl_harness/spi_host/SV2V_CHECK.txt`: 300 of 300 configurations identical per version) and `spi_dev_model` | `CONFIGOPTS`; watermarks and enables of the preamble; one or two commands (`LEN`, direction, TXDATA word); request line of each write; read lag; end-of-test gap; device mode and 64 device bits | the bounds of the stage only. **No flag of the port or of the oracle is assumed**: `cfg_oob`, `scn_oob`, `race_id`, the oracle's `cfg_oob`, the stall bits and the harness error flags are assertions (`a_port_oob`, `a_orc_oob`, `a_race`, `a_stall`, `a_harness`). The preamble (six register writes) is executed by the wrapper inside the solver run; trace line 0 is solver step 24. The environment is the synthesizable form of `rtl_harness/spi_host/trace_tb.sv`. |
   | `sp_conf_free` | `sck`, `csb`, `sd_o`, `sd_en`, the device level on `sd[1]` and `STATUS.ACTIVE` free on every line; wiring W1 to W3 of `INTERFACE_CHECKER.md` 1.2 | `CONFIGOPTS`; all events with their data | `!cfg_oob` of the oracle (device assumption included); `!cfg_oob`, `!scn_oob` and `race_id == 0` of the port; `st_txstall = st_rxstall = 0`; the *r*-th RXDATA read only after the rising edge of `csb` that ends the transaction of the *r*-th bidirectional command, and as many reads as bidirectional commands at the end of the test |

2. **Solver.** The first attempt used SymbiYosys cover mode with `smtbmc yices`, as E06 did. On
   `sp_conf_rtl` one step cost 14 s at step 29 (the trace begins at step 24); on `sp_conf_free`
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

7. **Oracle settings.** An escape is counted only under the oracle's default parameters and only
   for a requirement of class F (forced by the documentation). The default parameters are the
   most permissive reading in `STRETCH`, `SD_SKEW`, `RX_AMB` and `EOT_CHECK`; **they are not the
   most permissive reading in `SD32_CHECK`** (default 1; `requirements.md` Section 10 names 0 as
   the value that admits every supported reading), and three requirements that the defaults
   enforce are of class R: REQ-02 (lower bound), REQ-12 and REQ-18 (`spec_spi_host/AUDIT_01.md`,
   table 2.2). Revision 1 stated that the defaults are the most permissive reading; that was
   false (Section 4, C9), and the three entries that rested on class-R bits are refuted (Section
   3.3.3). `STRETCH = 0`, `SD_SKEW = 0`, `RX_AMB = 0` and `EOT_CHECK = 1` are used one at a time as
   labelled stricter readings (Section 3.3.4). `STRICT = 1` is not used: it condemns the
   unmodified RTL in every configuration (Section 3.1, A3). `DOC_VERSION` follows the checker
   version. `CMD_LAT_DEF` affects the silent layer only.
8. **Escape rule.** An escape is counted only if (i) the oracle reports a violation of a class-F
   requirement under the default parameters, (ii) the unmodified RTL of the same version in the same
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
11. **Bench layers executed by the replay** (added in revision 2; `docs/AUDIT_E07.md`, Section
    3.1). "Executed" means run by the replay binary on each trace. Every statement of this report
    about what the checker accepts or rejects is a statement about the executed layers.

    | Layer | Status in the replay | Source |
    |---|---|---|
    | `spi_host_scoreboard`, all threads, `check_phase` | **executed** | `harness/replay_spi_host/README.md` 2.1; component `scb` |
    | `spi_monitor`, `spi_if` (one-hot check of `csb`) | **executed**; the X check cannot fire in a 2-state engine | components `agent`, `spi_if` |
    | bound `spi_host_data_stable_sva` | **executed**, and dead (Section 3.5) | component `sva` |
    | `dv/tb.sv` assertions | executed, vacuous (`passthrough_en` = 0) | component `tb_assert` |
    | `dv/tb.sv` tri-state glue and pull-ups | **not executed; modelled**: the resolved level of `sio` is computed in Python (`replay.py::resolve_sio`) | README 2.2; `mT`:106-109, `eT`:99-102 |
    | `spi_device_driver` and its sequences | **not executed** (built, idle) | README 2.2 |
    | virtual sequences, `csr_spinwait` time-outs, `csr_rd_check` | **not executed** | README 2.2 |
    | `cip_base_scoreboard`, TL-UL checks, coverage, interrupts, alerts, RTL assertions | **not executed** (stubs or absent) | README 2.2 |

    The layers that were only read, by the audit, for candidates that could catch a mechanism are
    named per mechanism in Section 3.3.3 (column "Non-executed layers").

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

Record (revision 2). `results/e07/sweep.json` holds the two aggregate records only; no
per-recording record of this run is stored, so the table cannot be recounted from disk. The 6144
recordings regenerate deterministically: the job list is produced by
`random.Random("7/sweep/<variant>")` over the 1024 `CONFIGOPTS` values in a fixed order
(`e07_stages.py::sweep`), and the RTL simulation, the oracle and the port have no other source of
variation. The audit regenerated all 6144 (0 oracle violations under the five settings, 0 without
verdict, 0 port rejections or flags, 0 wrong byte counts) and re-replayed 384 on the real classes
(384 accepted) (`docs/AUDIT_E07.md`, 2.2). The replay of the remaining recordings rests on this
experiment's run. From revision 2 on `sweep()` writes `results/e07/sweep_<variant>.json` with one
record per recording; that file does not exist for the run reported here.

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
| `b1_e` | earlgrey | `CLKDIV` = 0, `CSN*` = 0, `LEN` = 0, one command, device data free, read lag 8..9 | 94 | **PASS**: no assertion is reported in frames 0..93; the conditions hold on steps 0..92 (trace lines 0..68); the end-of-trace condition `a_few` holds at step 92 | `a_vac` fails at step 65; witness: re-simulation identical: True; port ACCEPT, `n_compared` 1; oracle clean; real classes ACCEPT ; `sequence_order_ok` True, `race_free` True | 803 + 910 |
| `b1_m` | master | `CLKDIV` = 0, `CSN*` = 0, `LEN` = 0, one command, device data free, read lag 8..9 | 94 | **PASS**: no assertion is reported in frames 0..93; the conditions hold on steps 0..92 (trace lines 0..68); the end-of-trace condition `a_few` holds at step 92 | `a_vac` fails at step 65; witness: re-simulation identical: True; port ACCEPT, `n_compared` 1; oracle clean; real classes ACCEPT ; `sequence_order_ok` True, `race_free` True | 903 + 770 |
| `b1c_e` | earlgrey | bounds and depth of `b1`; RTL = mutant `ctl_bit_order`; assertions on the oracle removed (`X_SPECVIOL`, `X_SILENT`, `X_FEW`) | 94 | FAIL (expected): `a_reject` at step 45; re-simulation identical: True; port REJECT (tx_mismatch), `n_compared` 1; oracle REQ-09 REQ-10; real classes REJECT spi_host_scoreboard.sv:219; `sequence_order_ok` True, `race_free` True | - | 368 |
| `b1c_m` | master | bounds and depth of `b1`; RTL = mutant `ctl_bit_order`; assertions on the oracle removed (`X_SPECVIOL`, `X_SILENT`, `X_FEW`) | 94 | FAIL (expected): `a_reject` at step 45; re-simulation identical: True; port REJECT (tx_mismatch), `n_compared` 1; oracle REQ-09 REQ-10; real classes REJECT spi_host_scoreboard.sv:338; `sequence_order_ok` True, `race_free` True | - | 459 |
| `b1i_m` | master | bounds and depth of `b1`; unmodified RTL; port parameter `INTENDED` = 1 (lead check with consistent units; control experiment, not the checker) | 94 | FAIL (expected): `a_reject` at step 32; re-simulation identical: True; port ACCEPT, `n_compared` 1; oracle clean; real classes ACCEPT ; `sequence_order_ok` True, `race_free` True; port with `INTENDED` = 1: REJECT (csn_lead_count) on line 7 | - | 300 |
| `b1t_m` | master | bounds and depth of `b1`; RTL = mutant `ctl_trail_long` (trail one half period longer); assertions on the oracle removed | 94 | FAIL (expected): `a_reject` at step 47; re-simulation identical: True; port REJECT (csaat_trail), `n_compared` 1; oracle clean; real classes REJECT spi_host_scoreboard.sv:447; `sequence_order_ok` True, `race_free` True | - | 330 |
| `b2_e` | earlgrey | `CLKDIV` <= 1, `CSN*` <= 1, `LEN` = 0, one command, device data free, read lag 8..9 | 120 | limit of 2400 s reached: no assertion is reported in frames 0..83: the safety conditions hold on steps 0..82 (trace lines 0..58); `a_few` (step 118) not reached; **no statement about complete traces** | no solver witness; simulated corner configuration of the bounds (Verilator): ends at step 105, port ACCEPT with `n_compared` 5, oracle clean, real classes ACCEPT | 2405 |
| `b2_m` | master | `CLKDIV` <= 1, `CSN*` <= 1, `LEN` = 0, one command, device data free, read lag 8..9 | 120 | limit of 2400 s reached: no assertion is reported in frames 0..80: the safety conditions hold on steps 0..79 (trace lines 0..55); `a_few` (step 118) not reached; **no statement about complete traces** | no solver witness; simulated corner configuration of the bounds (Verilator): ends at step 105, port ACCEPT with `n_compared` 5, oracle clean, real classes ACCEPT | 2410 |
| `b3_e` | earlgrey | regression sub-slice (`REG_ONLY`: device silent, read lag 12..13); `CLKDIV` = 0, `CSN*` <= 1, `LEN` = 3, one command | 149 | limit of 2400 s reached: no assertion is reported in frames 0..109: the safety conditions hold on steps 0..108 (trace lines 0..84); `a_few` (step 147) not reached; **no statement about complete traces** | no solver witness; simulated corner configuration of the bounds (Verilator): ends at step 134, port ACCEPT with `n_compared` 8, oracle clean, real classes ACCEPT | 2405 |
| `b3_m` | master | regression sub-slice (`REG_ONLY`: device silent, read lag 12..13); `CLKDIV` = 0, `CSN*` <= 1, `LEN` = 3, one command | 149 | limit of 2400 s reached: no assertion is reported in frames 0..102: the safety conditions hold on steps 0..101 (trace lines 0..77); `a_few` (step 147) not reached; **no statement about complete traces** | no solver witness; simulated corner configuration of the bounds (Verilator): ends at step 134, port ACCEPT with `n_compared` 8, oracle clean, real classes ACCEPT | 2406 |
| `b4_e` | earlgrey | `CLKDIV` = 0, `CSN*` = 0, `LEN` = 0, one or two commands (second TXDATA request 2..3 lines after the first COMMAND request: written while the first transaction is on the bus), device data free, read lag 8..9 | 137 | limit of 2400 s reached: no assertion is reported in frames 0..81: the safety conditions hold on steps 0..80 (trace lines 0..56); `a_few` (step 135) not reached; **no statement about complete traces** | no solver witness; simulated corner configuration of the bounds (Verilator): ends at step 102, port ACCEPT with `n_compared` 10, oracle clean, real classes ACCEPT | 2412 |
| `b4_m` | master | `CLKDIV` = 0, `CSN*` = 0, `LEN` = 0, one or two commands (second TXDATA request 2..3 lines after the first COMMAND request: written while the first transaction is on the bus), device data free, read lag 8..9 | 137 | limit of 2400 s reached: no assertion is reported in frames 0..77: the safety conditions hold on steps 0..76 (trace lines 0..52); `a_few` (step 135) not reached; **no statement about complete traces** | no solver witness; simulated corner configuration of the bounds (Verilator): ends at step 102, port ACCEPT with `n_compared` 10, oracle clean, real classes ACCEPT | 2413 |

Notes on the stage table.

1. Time limits: the committed driver sets 2400 s for every `b` stage, and the printed command
   reproduces `b1` with that limit. The recorded runs of `b1_m`, `b1_e`, `b1c_e`, `b1i_m` and `b1t_m`
   had a limit of 3000 s and ended inside 2400 s (at most 910 s); `b1c_m` and `b2` to `b4` ran with
   2400 s. A stage that reaches its limit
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

1. Vacuity. For `b1` the assertion `!a_vac` is reported in frame 65 (condition at step 64; the
   `eot` line is line 39): a trace that ends accepted with one byte compared exists; the counterexample re-simulates identically on the original
   SystemVerilog under Verilator (40 lines) and is accepted by the port and by the real classes.
   The universal part is `a_few`. For the larger stages the vacuity evidence is stated in the
   table. In the audit's rerun of both vacuity runs the replay of the counterexample by
   `smtbmc yices` failed again (broken pipe, truncated or missing VCD); the audit reconstructed
   the two witnesses from the solver's constants in the Yosys witness file and simulated them:
   40 lines, accepted, one byte compared, on both versions. The line-by-line identity of solver
   trace and simulation rests on this experiment's two stored, complete VCDs (67 samples each).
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

#### 3.2.3 The bounded statement (completeness direction; revision 2)

One bounded statement is closed. It is stated exactly as `docs/AUDIT_E07.md`, Section 6.5,
justifies it (audit verdict: CONFIRMED WITH QUALIFICATION: a single corner; the port, not the
real classes).

> For the SystemVerilog checker port (revision 2, `INTENDED` = 0) composed with the sv2v
> translation of the unmodified RTL, `spi_dev_model` and the environment of `sp_conf_rtl`
> (2-state, one reset, the wrapper's preamble), with `CLKDIV` = 0, `CSNLEAD` = `CSNTRAIL` =
> `CSNIDLE` = 0, `LEN` = 0, one command (TX-only or bidirectional), any `CPOL`, `CPHA`, `FULLCYC`,
> TXDATA word and device data, first TXDATA request on line 1..2, COMMAND 2..3 lines later, read
> lag 8..9, read gap 3..4, end of test 16..17 lines after the last activity: within 94 solver
> steps the port does not reject, neither oracle instance reports a specification violation, no
> flag, race line, stall bit or silent id outside {S-01, S-02, S-04, S-08, S-10} occurs, and
> every trace ends by step 91 (trace line 67), accepted, with every expected byte compared. Both
> versions.

| Evidence | Result |
|---|---|
| Stage `b1_m`, `b1_e` | PASS at depth 94 (frames 0..93); reproduced by the audit on the committed port, oracle and product machine (778 s, 730 s) |
| Vacuity | `!a_vac` reported in frame 65 on both versions: a 40-line trace that ends accepted with one byte compared. This experiment: two complete counterexample VCDs, re-simulated identically under Verilator and accepted by the real classes. Audit rerun: the VCD replay failed; witnesses reconstructed from the solver's constants, simulated, accepted. |
| Planted defect at the same bounds and depth | mutant `ctl_bit_order`: `a_reject` reported in frame 45 (condition on line 20); the counterexample re-simulates identically on the mutant and the real classes reject at the TX compare. This experiment: master (`:338`) and earlgrey (`:219`). Audit rerun: master. |
| Undriven or implicit wires | none other than the top-level clock of the aiger flow, in this experiment's runs and in the audit's (12 assumptions, 10 assertions, 165 530 AND gates) |
| Flags | not assumed: `cfg_oob`, `scn_oob`, `race_id`, the oracle's `cfg_oob`, the stall bits and the harness flags are asserted low and the assertions hold |
| Registered oracle outputs | the `eot` line is at step 91 or earlier and the condition at step 92 is inside the depth; a violation on the `eot` line would be reported in frame 93. The margin is one frame. |

Fidelity limits carried by the statement: it is about the port, and transfers to the real
classes only through the port's sampled fidelity evidence
(`checker_models/spi_host/FIDELITY.md` Section 10.2 and `AUDIT_01.md`: agreement on sampled
in-scenario traces, not a proof); 2-state; one reset; one command; `LEN` = 0, which the
regression does not produce. **Nothing is established by a bounded statement for `LEN` = 3, for
any non-zero `CSN*` field, for `CLKDIV` = 1, for two commands, or for the regression-exact
sub-slice.** It does not transfer to the dvsim bench without simulation.

Stages without a statement about complete traces.

| # | Space | Result | Evidence |
|---|---|---|---|
| G2, master | regression sub-slice (`REG_ONLY`: device silent, read lag 12..13); `CLKDIV` = 0, `CSN*` <= 1, `LEN` = 3, one command | **No statement about complete traces.** Partial: no assertion is reported in frames 0..102; the nine safety conditions hold on steps 0..101, trace lines 0..77. The 2400 s limit was reached; the end-of-trace condition `a_few` (step 147) was not reached, so the compared-byte count and `check_phase` are not covered. | `b3_m`: limit reached at frame 102 of 148 |
| G2, earlgrey | regression sub-slice (`REG_ONLY`: device silent, read lag 12..13); `CLKDIV` = 0, `CSN*` <= 1, `LEN` = 3, one command | **No statement about complete traces.** Partial: no assertion is reported in frames 0..109; the nine safety conditions hold on steps 0..108, trace lines 0..84. The 2400 s limit was reached; the end-of-trace condition `a_few` (step 147) was not reached, so the compared-byte count and `check_phase` are not covered. | `b3_e`: limit reached at frame 109 of 148 |
| G3, master | `CLKDIV` = 0, `CSN*` = 0, `LEN` = 0, one or two commands (second TXDATA request 2..3 lines after the first COMMAND request) | **No statement about complete traces.** Partial: no assertion is reported in frames 0..77; the nine safety conditions hold on steps 0..76, trace lines 0..52. The 2400 s limit was reached; the end-of-trace condition `a_few` (step 135) was not reached, so the compared-byte count and `check_phase` are not covered. | `b4_m`: limit reached at frame 77 of 136 |
| G3, earlgrey | `CLKDIV` = 0, `CSN*` = 0, `LEN` = 0, one or two commands (second TXDATA request 2..3 lines after the first COMMAND request) | **No statement about complete traces.** Partial: no assertion is reported in frames 0..81; the nine safety conditions hold on steps 0..80, trace lines 0..56. The 2400 s limit was reached; the end-of-trace condition `a_few` (step 135) was not reached, so the compared-byte count and `check_phase` are not covered. | `b4_e`: limit reached at frame 81 of 136 |
| G4, master | `CLKDIV` <= 1, `CSN*` <= 1, `LEN` = 0, one command | **No statement about complete traces.** Partial: no assertion is reported in frames 0..80; the nine safety conditions hold on steps 0..79, trace lines 0..55. The 2400 s limit was reached; the end-of-trace condition `a_few` (step 118) was not reached, so the compared-byte count and `check_phase` are not covered. | `b2_m`: limit reached at frame 80 of 119 |
| G4, earlgrey | `CLKDIV` <= 1, `CSN*` <= 1, `LEN` = 0, one command | **No statement about complete traces.** Partial: no assertion is reported in frames 0..83; the nine safety conditions hold on steps 0..82, trace lines 0..58. The 2400 s limit was reached; the end-of-trace condition `a_few` (step 118) was not reached, so the compared-byte count and `check_phase` are not covered. | `b2_e`: limit reached at frame 83 of 119 |

1. A row of this table establishes its safety conditions on the stated lines and nothing about
   the end of a trace: neither the compared-byte count nor `check_phase` is covered.
2. Not examined by any stage: `CSN*` > 1; `CLKDIV` > 1; a second command written after the first
   transaction has ended; request times outside the stated ranges (the sampled part and the sweep
   cover them without a guarantee); more than two commands; any multi-segment transaction; the
   regression ranges as such.
3. No false alarm was found, in the sampled part, in the sweep, or in any frame checked.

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
| `csb_gap`: `LEN` >= 1, `csb` high for the idle time between the first and the second byte | master | 235 | 235 (REQ-03) | 235 | **235** | 150 | 75 | 2 | 0 | 0 / 30; - |
| | earlgrey | 246 | 246 (REQ-03) | 246 | **246** | 150 | 77 | 2 | 0 | 0 / 30; - |
| `extra_byte`: sixteen further SCK edges before the trail | master | 300 | 261 (REQ-03) | 0 (`:458`) | 0 | - | - | - | 0 | - |
| | earlgrey | 300 | 268 (REQ-03) | 230 | **198** | 107 | 16 | 1 | 9 | 0 / 30; 0 / 9 |
| `active_early`: `STATUS.ACTIVE` = 1 on line 0 | master | 300 | 300 (REQ-17) | 300 | **300** | 150 | 91 | 1 | 0 | 0 / 30; - |
| | earlgrey | 300 | 300 (REQ-17) | 300 | **300** | 150 | 90 | 1 | 0 | 0 / 30; - |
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

6. Revision 2. Three classes are removed from the table: `sck_fast` (149 and 142 accepted
   traces), `oe_sd32_on` (300 and 300) and `active0` (91 and 90 two-command traces). Each sets a
   requirement bit of class R and is refuted as an escape (Section 3.3.3); `sck_fast` and
   `oe_sd32_on` are listed in the class-R table of Section 3.3.4.
7. Comparison after the violation (revision 2; `.venv/bin/python experiments/e07_spi_host.py
   followup`, `results/e07/followup.json`). For each escape: whether a byte sampled by the monitor
   is compared on or after the first violating line (the comparison of an RXDATA word at its read
   is not counted: lower bound). Where the count is below the number of escapes, the acceptance
   of the remaining traces is that of the timing threads (master) and of `check_phase`, with no
   data comparison after the violation.

   | Class | master: escapes with a later comparison | earlgrey |
   |---|---|---|
   | `lead_short` | 271 of 271 | 272 of 272 |
   | `lead_short_2nd` | 72 of 72 | 75 of 75 |
   | `trail_short` | 74 of 262 | 79 of 268 |
   | `trail_short_2nd` | 0 of 75 | 0 of 79 |
   | `idle_short_1` | - | 77 of 77 |
   | `sck_idle_level` | 255 of 300 | 263 of 300 |
   | `sck_inverted` | 32 of 32 | 31 of 31 |
   | `oe_off_on_ones` | 236 of 236 | 238 of 238 |
   | `oe_off_on_ones_2nd` | 72 of 72 | 69 of 69 |
   | `oe_off` | 61 of 61 | 62 of 62 |
   | `oe_sd1_on` | 105 of 105 | 101 of 101 |
   | `csb_gap` | 235 of 235 | 246 of 246 |
   | `extra_byte` | - | 16 of 198 |
   | `active_early` | 300 of 300 | 300 of 300 |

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

The cells `r02`, `r12` and `r18` are defined by requirements of class R (REQ-02, REQ-12, REQ-18);
their witnesses are accepted traces that set a class-R bit and are not escapes (Section 3.3.3).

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
   `r01`, `r03`, `r04`, `r05`, `r09` to `r11`, `r17` (both versions) and `r06` (master) are
   regression-range in the sense of Section 3.3.3.
4. `c1_m` was run twice: at 03:31 on the checker port as of 03:13 and again on the final port
   revision (the ports were changed at 03:52 to freeze at the first report). Both runs give the
   same status for every cell; the table shows the second.
5. Wall time: 25 to 35 s per inhabited cell in `c1` and `c2`, 95 to 230 s in `c3`; sums per stage
   2221 s (`c1_m`), 2850 s (`c2_m`), 2385 s (`c3_m`), 1490 s (`c1_e`), 2592 s (`c2_e`), 2675 s
   (`c3_e`), three cells at a time.

#### 3.3.3 Mechanisms (revision 2: status after `docs/AUDIT_E07.md`)

Classes are defined by mechanism, with the lines of the original source. A class of Section
3.3.1 and a cell of Section 3.3.2 that rest on the same lines are one mechanism. The scope of
every row is the standing scope of the status paragraph and the executed layers of Section 3.0,
item 11: **the replay executes the scoreboard (all threads, `check_phase`), the monitor, the
interface check and the bound assertions; it does not execute the pull-ups and tri-state glue of
`dv/tb.sv` (the resolved level of `sio` is computed by the engine), the device agent, or any
sequence.** The column "Non-executed layers" names what was found there by reading
(`docs/AUDIT_E07.md`, Section 3.3; not executed by anyone). An escape is a race-free,
in-scenario trace that violates a requirement of class F (forced) under the default oracle
setting, whose baseline is clean, and that the real classes accept with at least one byte
compared, under the engine order and under the six pin orders on the sampled traces. Regression
label "regression-range" = confirmed inside the regression-exact sub-slice (`LEN` = 3, device
silent, realistic gaps) in a configuration the regression can draw (`num_segments` = 1 is
producible; `SCENARIO.md` 3.1). The regression's multi-segment transactions (`CSAAT` = 1), its 2
to 20 transactions per test and `CLKDIV`, `CSN*` above the slice bounds are not examined. No
mechanism is exercised by the unmodified RTL.

| Mechanism | Version | Requirement; class | Original source | Evidence of this report; fresh evidence of the audit (5 traces per version, all seven resolutions) | Non-executed layers (read) | Regression label; second command | Mutant | Audit verdict | Qualification |
|---|---|---|---|---|---|---|---|---|---|
| **K1. The lead time has no lower bound.** | both | REQ-05; F | master: `check_csn_lead` is an upper bound only (`mS`:172-180) and vacuous (Section 3.5, D1); order test `mS`:182-183. earlgrey: no timing thread (`eS`:69-80). | `lead_short` 271 of 271 and 272 of 272; `lead_short_2nd` 72, 75; cells `r05` (`c2`, `c3`). Audit: ACCEPT 5 of 5, race-free. | none found | regression-range (140, 138); survives the second command (82, 80 two-command escapes, all bytes compared) | `lead_ignored` | **CONFIRMED** | Standing scope. |
| **K2. The trail time has no lower bound.** | both | REQ-06; F | master: `check_csaat` ends when `csb` is high (`mS`:424-426, 460-463); reports only `csb` still low (`mS`:445-447) and a second further edge (`mS`:450-459). earlgrey: `eS`:69-80. | `trail_short` 262 of 262 and 268 of 268 violating traces; `trail_short_2nd` 75, 79; cells `r06`. Audit: ACCEPT 5 of 5. | none found | regression-range (131, 134); survives (74, 79) | `trail_ignored` | **CONFIRMED** | In a single TX-only command no byte comparison follows the violation (Section 3.3.1, note 6: 74 of 262 and 79 of 268 escapes have a later comparison); the acceptance is that of the executed trail thread (master) and of `check_phase`. |
| **K3. The idle time is not checked.** | earlgrey | REQ-07; F | `eS`:69-80 | `idle_short_1` 77 of 77; cell `r07` of `c2_e`. Audit: ACCEPT 5 of 5. | none found | regression-range (44); needs two transactions back to back | `idle_ignored` | **CONFIRMED** | Standing scope. |
| K3, control | master | the same | `mS`:103-130 (documented direction) | 0 of 73 accepted (`:125`); cell `r07` empty in `c2_m`; mutant: 55 of 55 violating configurations rejected. Audit: REJECT 5 of 5 under all orders. | - | - | `idle_ignored` | **CONFIRMED** (not an escape) | - |
| **K5a. The level of SCK is not read while `csb` is high.** | both | REQ-01 (a), (c); F | `M`:50, 126-135; `A`:111-134; `mS`:145, 317; `eS`:205 | `sck_idle_level` 300 of 300 each; cells `r01`. Audit: ACCEPT 5 of 5. | a passthrough sequence checks `cio_sck_o == 0` with passthrough off, in a test with `en_scb` = 0 (secondhand) | regression-range (150, 150); survives (91, 90) | `sck_idle_inv` (contrived); `sck_idle_csb` (race-flagged only) | **CONFIRMED WITH QUALIFICATION** | **No plausible race-free realisation exists**: the only race-free mutant is the contrived `sck_idle_inv`; the plausible fault `sck_idle_csb` is race-flagged in every activated configuration and resolution-dependent on master (50 of 98). In about half of the escapes of `sck_idle_inv` the first violating line follows the last byte comparison (94 of 183, 97 of 196 have a later comparison). |
| **K5b. SCK inverted, TXDATA all zeros or all ones.** | both | REQ-01; F | as K5a (the sampling edge is chosen from the sequence's `cpol`/`cpha`) | 32 of 300 and 31 of 300. Audit: master 2 of 5 fresh accepted race-free; earlgrey 0 of 5; stored examples ACCEPT under all orders. | - | two data values only; survives (6, 8) | none | **CONFIRMED WITH QUALIFICATION** | Data-dependent; no mutant. |
| **K6a. `sd[0]` not driven while the bit is 1.** | both | REQ-11; F ("for Standard-mode commands `SD[0]` is always configured as an output") | the scoreboard decodes the resolved line (`mS`:272-276, `eS`:160-163); pull-ups `mT`:105-110, `eT`:98-103; the bound assertions on `cio_sd_en_o` are dead (D2, D3) | `oe_off_on_ones` 236 of 236 and 238 of 238; `oe_off` 61 and 62 of 300 (bytes `0xff`); cells `r09`, `r10`, `r11`. Audit: ACCEPT 5 of 5. | none: the pull-up hides it in the bench as well (read) | regression-range (120, 121); survives (73, 70) | `oe_open_drain` | **CONFIRMED WITH QUALIFICATION** | **The pull-up and tri-state layer of `dv/tb.sv` is modelled, not executed**: the level 1 of an undriven line is computed by the replay engine (`replay.py::resolve_sio`). |
| **K6b. `sd[1]` driven by the IP in a TX-only command.** | both | REQ-11; F | as K6a | `oe_sd1_on` 105 of 105 and 101 of 101. Audit: ACCEPT 5 of 5. | the monitor's X check fires if the device drives the line as well (`M`:176-178, secondhand); the device is silent in a TX-only command | off-regression (contention is not representable in a 2-state engine) | none | **CONFIRMED WITH QUALIFICATION** | No mutant; 2-state engine. |
| **K7a. `STATUS.ACTIVE` = 1 before the first command is not compared.** | both | REQ-17; F (reset value 0; "indicates the SPI host is processing a previously issued command") | the scoreboard captures the `STATUS` fields and compares none (`mS`:748-801; `eS`:507-557) | `active_early` 300 of 300 each; cells `r17`. **These replays contained no STATUS read, so the scoreboard had no opportunity to observe the bit.** With a STATUS read delivered to the scoreboard on the violating lines (replay option `status_read`; `followup`, 30 traces per version): ACCEPT 30 of 30 and 30 of 30. Audit, the same construction: ACCEPT 5 of 5 per version. | none found | constructed one-line deviation; no fault realised | none | **CONFIRMED WITH QUALIFICATION** | `ACTIVE` is a register value, not a pin; the acceptance with an observed read was established by the audit and repeated here. |
| **K8a. `csb` high between two bytes of one segment.** | both | REQ-03; F | `compare_tx_trans` waits for `csb` low before each byte and takes the newest monitor item (`mS`:317, 199-205; `eS`:205, 86-91; `M`:50-62) | `csb_gap` 235 of 235 and 246 of 246; cells `r03`. Audit: ACCEPT 5 of 5, 2 to 3 monitor items. | the device sequence restarts at the rise of `csb` and decodes the next byte as an opcode (secondhand, inference) | constructed; regression-range configurations (150, 150); survives (75, 77) | none | **CONFIRMED WITH QUALIFICATION** | No mutant. The device agent, which reacts to `csb`, is not executed. |
| **K8b. An additional byte clocked after the commanded bytes.** | earlgrey | REQ-03; F | `eS`:187-247 has no thread after the last byte; `check_phase` (`eS`:575-589) does not examine left-over samples | `extra_byte` 198 of 268 violating traces. Audit: ACCEPT 5 of 5. | none found | constructed (107 in the sub-slice); 16 of the 198 have two commands | none (a design that clocks a further byte stalls for TX data in the slice) | **CONFIRMED WITH QUALIFICATION** | No mutant. No comparison follows the violation in single-command traces (16 of 198 have a later comparison). |
| K8b, control | master | the same | `mS`:450-459 | 0 of 300 accepted (`:458`). Audit: REJECT 5 of 5, all orders. | - | - | - | **CONFIRMED** (not an escape) | - |
| **K8c. `csb` asserted with no command pending.** | both | REQ-04; F | earlgrey: no check. master: order test `mS`:182-183 and idle check `mS`:103-130 | free-pin witnesses only (cells `r04`). Audit, constructed traces: earlgrey ACCEPT 10 of 10; **master: a spurious assertion without an SCK edge is REJECTED 5 of 5 (`:183` three times, `:125` twice); with one SCK pulse inside it ACCEPT 3 of 5, REJECT at `:125` twice.** | not examined | constructed; no fault realised | none | **CONFIRMED WITH QUALIFICATION** | Witness-only in this report; the solver witnesses are unconstrained after the first violation. On master the acceptance needs an SCK edge inside the assertion. |
| **Late data launch is not an escape** (default reading). | both | REQ-09, REQ-10; F on the line before the sampling edge and the line of the edge | `M`:131-133 | 626 of 626 class traces and 171 of 171 mutant configurations are resolution-dependent (Section 3.3.5). Audit: REJECT under three of the six pin orders, 10 of 10 per version. | - | - | `sd_o_late` | **CONFIRMED** | The totals are stored aggregates (`races.json`); the audit re-replayed 34 traces. |

Count over the audit's 19 rows: 6 CONFIRMED (K1, K2, K3 on each version, K8b on master, the
late-launch statement), 10 CONFIRMED WITH QUALIFICATION (K5a, K5b, K6a, K6b, K7a, K8a, K8b on
earlgrey, K8c above; K4b and K9 in Section 3.3.4), 3 REFUTED (below).

**Refuted as escapes (removed from the escape tables in revision 2).** The checker facts are not
in dispute: all three behaviours are accepted on fresh traces under all six pin orders. What is
refuted is that the trace violates the documentation under every admissible reading
(`docs/GLOSSARY.md`), or that the fault survives the bench.

| Former entry | Behaviour accepted by both versions | Reason for the refutation (`docs/AUDIT_E07.md`, Sections 3.3 and 3.5) | What survives |
|---|---|---|---|
| K4a, `sck_fast`, cells `r02`, mutant `clkdiv_ignored` | SCK half period of one core cycle at `CLKDIV` = 1 (`sck_fast` 149 of 149 and 142 of 142) | REQ-02 is **class R**: its lower bound resolves four contradictory period statements in favour of the register description (`ambiguities.md` A-03; `spec_spi_host/AUDIT_01.md` 4.10). At `CLKDIV` = 1, the only trigger in the slice, a half period of one core clock equals the value of the documentation's figure-foot formula, and the one sentence without a rival ("the maximum `SCK` frequency is at most one half the SPI_HOST core frequency") is satisfied. The mutant `clkdiv_ignored` is counted through REQ-05 only, and its lead is measured in the same disputed unit. | A class-R finding (Section 3.3.4): both checkers accept a deviation from the register description of `CLKDIV`. A trigger at `CLKDIV` >= 2, where the figure-foot value is violated as well, is outside the slice. |
| K6c, `oe_sd32_on`, cells `r12`, mutant `oe_sd32_on` | `sd[3:2]` driven in Standard mode (300 of 300 each; mutant 200 of 200 each) | REQ-12 is **class R**: no sentence, three figures draw `z` (`spec_spi_host/AUDIT_01.md` 4.9). It is active only with `SD32_CHECK = 1`, which is the oracle's default and is **not** the most permissive setting (`requirements.md` Section 10 names 0). | A class-R finding (Section 3.3.4): neither checker observes `sd_en[3:2]`. |
| K7b, `active0`, cells `r18`, mutant `active_stuck0` | `STATUS.ACTIVE` never set (91 and 90 two-command traces; mutant 83 and 61 configurations); also with a STATUS read delivered to the scoreboard during the transaction: ACCEPT 30 of 30 per version (`followup`), audit 5 of 5 | REQ-18 is **class R** with a window chosen by the oracle author (`spec_spi_host/AUDIT_01.md` 4.8); `ACTIVE` is a register value, not a pin; and, by the audit's reading, the regression checks the bit directly: `spi_host_event_vseq.sv`:43 `check_event(ral.status.active, 1, 1)`, a `csr_rd_check`, in test `spi_host_event` of both versions. Several sequences also wait for `ACTIVE` = 0 with `csr_spinwait`. A design with `ACTIVE` stuck at 0 would fail that sequence-level check. The sequences are not executed by the replay. | A statement about the scoreboard only: it captures `STATUS` and compares no field of it. No escape of the bench. |

Not confirmed, and why.

| Candidate | Result |
|---|---|
| RX path (REQ-13, REQ-14, REQ-15) | No escape found. `rx_bit_flip` is rejected whenever it violates the default reading (115 of 115 and 101 of 101). The cells `r14` and `r15` are empty within the depth of `c1` (60 frames, both versions) and of `c3_m` (112 frames); they are undecided in `c2`. The cell `r13` is undecided in every stage. An undecided cell is not an empty cell. |
| REQ-08, REQ-16 | Empty by construction: with `EOT_CHECK = 0` the bits are never set. |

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
| `active0`, single command: `STATUS.ACTIVE` never set | `EOT_CHECK = 1` (REQ-18 (b), class R; imports the 16-line end-of-test deadline of the harness, rule 11.4 of `requirements.md`) | master; earlgrey | 209; 210 | 209; 210 | 0; 0 | K7b (withdrawn as an escape; class R) |
| mutant `active_stuck0`, single command | `EOT_CHECK = 1` | master; earlgrey | 117; 139 | 117; 139 | 0; 0 | K7b (withdrawn as an escape; class R) |

K9 (stricter reading only). **The data line is read at one instant per bit**, in the time step of
the sampling edge (`M`:131-133); the bound assertions that would observe it between two samples
are dead (Section 3.5). A value that is wrong between the launch edge and the line before the
sampling edge is accepted. Under the default reading only the line before the sampling edge and
the line of the edge are forced, so K9 is a documentation violation only with `SD_SKEW = 0`.
The free-pin cells `s0_only` and `k0_only` are inhabited in `c1_m`, `c2_m`, `c1_e` and (`s0_only`)
`c2_e`; the `k0_only` witnesses of `c2_e` and `c3_m` are discarded (Section 3.3.6, item 3).

Class-R findings (revision 2). The traces of this table set a requirement bit under the oracle's
default parameters, but the requirement is of class R (a reasonable reading, not forced by the
documentation; `spec_spi_host/AUDIT_01.md`, table 2.2). They are not escapes
(`docs/AUDIT_E07.md`, R1 to R3) and are reported as resting on the stated reading. For K4a and
K6c the stated oracle setting flags the trace; K7b is recorded in Section 3.3.3 only, because its
fault does not survive the bench by reading.

| Class or mutant | Rests on | Version | Flagged under that reading | of these accepted by the real classes (race-free, in-scenario) | Mechanism |
|---|---|---|---|---|---|
| `sck_fast`: `CLKDIV` = 1, every SCK phase one line | REQ-02 lower bound, i.e. the register description "T(sck) then becomes `2*(CLK_DIV+1)*T(core)`" read as binding against the figure-foot formula (class R, A-03) | master | 149 of 149 | 149 | K4a |
| | | earlgrey | 142 of 142 | 142 | K4a |
| mutant `clkdiv_ignored` | REQ-05 with the half period of the same reading (the lead is counted in half periods of `CLKDIV`+1 core cycles) | master | 93 of 200 | 61 (32 rejected by the idle check, `:125`) | K4a |
| | | earlgrey | 91 of 200 | 91 | K4a |
| `oe_sd32_on`: `sd_en[3:2]` = 11 while `csb` is low | `SD32_CHECK = 1` (REQ-12; figures only, class R; the permissive setting is 0) | master; earlgrey | 300 of 300; 300 of 300 | 300; 300 | K6c |
| mutant `oe_sd32_on` | `SD32_CHECK = 1` | master; earlgrey | 200 of 200; 200 of 200 | 200; 200 | K6c |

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

Qualifications of the audit (`docs/AUDIT_E07.md`, Section 7; both observations CONFIRMED WITH
QUALIFICATION).

1. O1. The mutant `ctl_trail_long` is a legal alternative implementation of the same
   specification (the documentation gives a minimum and states that the implementation "may
   create more margin"), and the master bench rejects it in every configuration (200 of 200
   here; 60 of 60 in the audit). The observation therefore demonstrates an *incomplete checker*
   in the sense of `docs/GLOSSARY.md`: a specification-legal trace is rejected. It is not a
   *false alarm* in the project's sense, which requires a trace of the unmodified RTL and a clean
   silent layer (the traces carry S-04).
2. O2 rests on an interpretation (class I, ambiguities A-08 and A-18) that the oracle admits
   permissively. The traces keep the design's word and invert the device level for one bit
   period. No statement about a legal alternative implementation follows without a device model
   that separates the two sampling instants.
3. O3 and O4 were checked by the audit only through the stored witnesses (REJECT under all pin
   orders) and the mutant row of Section 3.4.

### 3.4 Realisation of the mechanisms as RTL mutants (revision 2)

Command: `.venv/bin/python experiments/e07_spi_host.py mutants --n 200 --seed 7` (verified,
2026-11-24; `results/e07/mutants_<version>.json`). Each mutant is the unmodified RTL file of its
version with one changed line, except `sd_o_late` (three lines added for one). Source:
`harness/formal_spi_host/make_mutants.py`; `rtl_harness/spi_host/mutants/e07_<name>_<m|e>/MUTATION.txt`
(mechanism labels corrected in revision 2). This report: the same 200 configurations per version
(100 `reg`, 100 `rest`) for every mutant; baseline clean and accepted in 400 of 400. Audit
re-measurement (`docs/AUDIT_E07.md`, Section 4.2): 60 fresh configurations per version (30
`reg`, 30 `rest`), baseline clean in 120 of 120, five escapes per mutant under the six pin
orders (all ACCEPT). "Escapes / violating" = configurations that violate the stated requirement,
have a clean accepted baseline and are accepted by the real classes with `sequence_order_ok`,
`wiring_ok`, race-free, at least one byte compared, over the configurations that violate.
"Later comparison" = escapes in which a byte sampled by the monitor is compared on or after the
first violating line (`followup`, `results/e07/followup.json`; the comparison of an RXDATA word at
its read is not counted: lower bound). The port and the real classes agree on every verdict
(5600 traces).

Mutants of confirmed mechanisms (class-F requirement, default reading).

| Mutant | Fault; plausibility (author / audit) | Mechanism | Version | This report: activated; violating (id) | This report: **escapes / violating**; rejected (site) | Regression sub-slice; two commands | Later comparison | Audit, 60 configurations: **escapes / violating**; rejected |
|---|---|---|---|---|---|---|---|---|
| `lead_ignored` | lead counter reloads 0 for `csnlead`; plausible / plausible | K1 | master | 154; 154 (REQ-05) | **154 / 154**; 0 | 76; 69 | 154 | **40 / 40**; 0 |
| | | | earlgrey | 156; 156 | **156 / 156**; 0 | 77; 46 | 156 | **44 / 44**; 0 |
| `trail_ignored` | trail counter reloads 0 for `csntrail`; plausible / plausible | K2 | master | 145; 111 (REQ-06) | **111 / 111**; 0 | 53; 42 | 42 | **38 / 38**; 0 |
| | | | earlgrey | 147; 124 | **124 / 124**; 0 | 55; 35 | 35 | **37 / 37**; 0 |
| `idle_ignored` | idle counter reloads 0 for `csnidle`; plausible / plausible | K3 | master | 151; 55 (REQ-07) | **0 / 55**; 55 (`:125`) | - | - | **0 / 17**; 17 (`:125`) |
| | | | earlgrey | 146; 40 | **40 / 40**; 0 | 18; 40 | 40 | **18 / 18**; 0 |
| `oe_open_drain` | `sd_en = sd_en_core & ~sd_out`; plausible / "single line, but shaped to the bench: the enable is removed exactly where the pull-up restores the level" | K6a | master | 173; 173 (REQ-11) | **173 / 173**; 0 | 88; 80 | 173 | **52 / 52**; 0 |
| | | | earlgrey | 174; 174 | **174 / 174**; 0 | 88; 60 | 174 | **53 / 53**; 0 |
| `sck_idle_inv` | `sck_d` uses `cpol ^ (state_d == Idle)`; **contrived** / contrived | K5a | master | 200; 200 (REQ-01) | **183 / 200**; 0 (17 race-flagged, not counted) | 97; 66 | 94 | **56 / 60**; 0 (4 race-flagged) |
| | | | earlgrey | 200; 200 | **196 / 200**; 0 (4 race-flagged) | 99; 57 | 97 | **59 / 60**; 0 (1 race-flagged) |

Controls.

| Mutant | Fault; plausibility | Version | This report: activated; violating | This report: rejected (site) | Audit, 60 configurations: violating or deviating; rejected |
|---|---|---|---|---|---|
| `ctl_bit_order` | Standard mode transmits `sr_q[6]` for `sr_q[7]`; plausible | master | 182; 182 (REQ-09, REQ-10) | **182** (`:338`) | 54; **54** (`:338`) |
| | | earlgrey | 173; 173 | **173** (`:219`) | 50; **50** (`:219`) |
| `ctl_trail_long` | trail one half period longer; plausible; legal by the documented minimum (observation O1) | master | 200; 0 | **200** (`:447`) | 60 deviating; **60** (`:447`) |
| | | earlgrey | 200; 0 | 0 | 60; 0 |
| `idle_ignored` on master | see above | master | 151; 55 | **55** (`:125`) | 17; **17** |

Mutants that are not escapes (relabelled or removed from the escape count in revision 2).

| Mutant | Fault; plausibility | Status | Version | This report | Audit, 60 configurations |
|---|---|---|---|---|---|
| `clkdiv_ignored` | clock counter reloads 0 for `clkdiv`; plausible | **class-R finding, not an escape** (K4a refuted; Section 3.3.4) | master | 93 flagged (REQ-05 in the disputed unit); 61 accepted, 32 rejected by the idle check (`:125`) | 31 flagged; 24 accepted, 7 rejected (`:125`) |
| | | | earlgrey | 91 flagged; 91 accepted | 30 flagged; 30 accepted |
| `oe_sd32_on` | Standard mode `sd_en_o[3:2] = 2'b11`; plausible | **class-R finding, not an escape** (K6c refuted; rests on `SD32_CHECK = 1`) | master; earlgrey | 200 flagged, 200 accepted; 200, 200 | 60, 60; 60, 60 |
| `active_stuck0` | `active_o = 1'b0`; plausible | **withdrawn** (K7b refuted: class R, and `spi_host_event_vseq.sv`:43 checks the bit, by reading) | master; earlgrey | 83 flagged (two-command configurations), 83 accepted by the replayed classes; 61, 61 | 25, 25; 22, 22 |
| `sck_idle_csb` | `sck_d` uses `cpol & ~csb_single_d`; plausible | **race-flagged only, not counted** (K5a) | master | 98 violating, all race-flagged; 50 resolution-dependent | 29, all race-flagged; 1 of 5 resolution-dependent |
| | | | earlgrey | 101, all race-flagged; 0 resolution-dependent | 35; 0 of 5 |
| `sd_o_late` | `cio_sd_o[0]` through one additional flop; **contrived** | **race-dependent under the default reading; stricter reading `SD_SKEW = 0` otherwise** (K9) | master; earlgrey | 85 and 86 default-violating, all resolution-dependent; 88 and 88 clean by default and accepted | 23 and 26, 5 of 5 resolution-dependent; 29 and 27 |
| `clkdiv_plus1` | clock counter reloads `clkdiv + 1`; plausible | **stricter reading `STRETCH = 0`** (K4b) | master | 0 violating by default; 200 rejected (`:447`) | 60 rejected |
| | | | earlgrey | 0 violating by default; 200 accepted | 60 accepted |

Reading of the tables.

1. The acceptance of an activated configuration that violates a class-F requirement is 100 % for
   every escape mutant in both measurements. The proportions of the two measurements agree
   within sampling variation (`docs/AUDIT_E07.md`, 4.3).
2. The denominators differ from 200 because a fault is activated, and violates, only in part of
   the configuration space (`CSNLEAD` > 0 for `lead_ignored`; with `CPHA` = 1 a remaining trail of
   two half periods is still at the minimum for `trail_ignored`). They are not detection rates.
3. `trail_ignored` and `sck_idle_inv`: in more than half of the escapes no byte sampled by the
   monitor is compared on or after the first violating line (later comparison 42 of 111, 35 of
   124, 94 of 183, 97 of 196). In those the acceptance is that of the timing threads and of
   `check_phase`, not of a data comparison that follows the violation.
4. No mutant exists for K5b, K6b, K7a, K8a, K8b, K8c.
5. The counts are acceptance counts in a one- or two-command slice. They are not regression
   escape rates.

### 3.5 Experiment E: dead and vacuous checks (checker defects; revision 2)

These are defects of the checker that are independent of any design fault. Execution evidence:
`harness/replay_spi_host/SETTLED.md` (Sections 3.5, 6), `harness/replay_spi_host/README.md`
Section 6.5, the audits of the port and of the replay engine, the control experiment of this
report (`.venv/bin/python experiments/e07_spi_host.py controls`; `results/e07/controls.json`; 60
regression sub-slice recordings of the unmodified RTL per version) and the re-execution of
`docs/AUDIT_E07.md`, Section 5 (16 fresh recordings per version).

**Time unit of the real bench.** Label: verified by the lead from the upstream simulation
configuration file, not from an executed bench. Record: `harness/spi_host/INTERFACE_CHECKER.md`,
last section: `hw/dv/tools/dvsim/common_sim_cfg.hjson` sets `timescale: "1ns/1ps"` (line 58 at
d19cc6e4, line 56 at 5f6c2406), passed to Xcelium as `-timescale` with
`-enable_strict_timescale` and to VCS as `-timescale=`. The file is not in the working tree of
this repository, and no bench was run; `docs/AUDIT_E07.md` therefore marks the value secondhand
for its own purposes. No file of the environment or of the agent declares a time unit (0 hits
for `timescale`, `timeunit`).

| # | Check | Version | Defect | Original source | Execution evidence (this report; audit) | Audit verdict |
|---|---|---|---|---|---|---|
| D1 | `check_csn_lead`, comparison `actual_clk_ticks > csnlead + 1` | master | **Vacuous as built.** `start_time` and `end_time` are `$time` values (nanoseconds at `1ns/1ps`); the divisor `spi_clk_half_period` is in picoseconds. The quotient is 0 for every lead below 1000 (`CLKDIV`+1) cycles, independent of the clock period. Only the order test `mS`:182-183 is live. | `mS`:34, 153, 163, 172-180, 487 | Engine: `lead_long_1`, `lead_long_12` 600 of 600 accepted; `$time` probe 2178 at 2 178 000 ps; replay audit: `start=407 end=442 half=10000 q=0`, 224 evaluations with quotient 0. Audit of E07: `lead_long_12` accepted 16 of 16; probe 3408 at 3 408 000 ps. | CONFIRMED WITH QUALIFICATION (the qualification is the label of the time unit, stated above) |
| D1, control | the same check with consistent units (a control experiment; not the bench) | master | **Rejects the unmodified RTL at every `CPHA` = 0 configuration and at no `CPHA` = 1 configuration**, for two independent reasons. (a) It measures to the wrong edge: `wait_start_sck_edge` (`mS`:190-195) selects the falling edge of SCK when `CPOL` = `CPHA` and the rising edge otherwise, which for `CPHA` = 0 is the trailing edge of the first pulse, one half period after the first leading edge; a quarter period is added (`mS`:159-163); the quotient is `CSNLEAD`+2. (b) It bounds from above (`mS`:174), whereas the documentation defines a minimum ("These settings are all minimum bounds"). A check of the documented requirement, a lower bound to the first leading edge, accepts the unmodified RTL: REQ-05 is clean in all calibration and sweep recordings. The rejection is a defect of the check as written, not a non-conformance of the design. | `mS`:159-163, 172-180, 190-195 | Replay control build with a 1 ps time unit: 31 of 31 recordings with `CPHA` = 0 rejected at `:179`, 0 of 29 with `CPHA` = 1; port with `INTENDED[0]`: the same 60 verdicts, and exactly the 295 `CPHA` = 0 configurations of the 600 master calibration configurations; stage `b1i_m`: `a_reject` reported in frame 32 (condition on line 7) for the all-zero configuration. Audit: **7 of 7 `CPHA` = 0 recordings rejected at `:179` ("4 half SCKs" at `CSNLEAD` = 2), 0 of 9 with `CPHA` = 1**; port with `INTENDED[0]`: reject in exactly the 52 `CPHA` = 0 of 100 fresh recordings. | part of D1 |
| D2 | bound `spi_host_data_stable_sva` on `cio_sd_i` and `cio_sd_en_o` | master | **Dead.** Both properties are written `disable iff (rst_ni)`; `rst_ni` is the active-low reset, so they are disabled whenever the design is out of reset. | `mA`:95, 100 | 0 reports of the bound instance on 60 recordings, 45 `late_launch_half` and 52 `oe_off_on_ones` traces; checker clock live (65 changes for 65 of `cio_sck_o`). The same module with `rst_ni` tied low reports on 60 of 60 unmodified recordings (1143 reports): the property as written rejects valid data. Audit: 0 reports on 16 + 30 traces; control instance reports on 16 of 16. | CONFIRMED |
| D3 | the same module at 5f6c2406 | earlgrey | **Dead: never evaluated.** Both checker instances are connected `.sck_o (sck_o)`; the module has the port `cio_sck_o` (`eA`:7) and no `sck_o`: an implicit, undriven net. | `eA`:43, 54 | The checker's clock net changes once while `cio_sck_o` changes 130 times; 0 reports on 60 recordings, 47 and 53 perturbed traces. Control clocked by `cio_sck_o`: reports on 40 of 60 unmodified recordings (852 reports). Audit: clock changes once for 65 to 130 of SCK; 0 reports on 16 + 22 traces; control reports on 8 of 16. | CONFIRMED |
| D4 | `stall_flag` of `check_csaat` | master | **Sticky.** Declared inside the forked block (`mS`:397), set at `mS`:413 and :418, read at :430-431, never cleared: after one stalled iteration `i--` cancels every increment and the loop ends only when `csb` rises; the final check `mS`:445-447 is not reached. | `mS`:397, 413-431 | **Confirmed by a constructed stalled line** (audit): `trail_long_4` is REJECTED (`:447`) on 8 of 8 recordings; the same traces with `TXSTALL` = 1 on one line after the last SCK edge are ACCEPTED 8 of 8. Port audit, row 15 and finding F2. **Unreachable in the slice**: the unmodified RTL sets no stall bit (0 of 1200 calibration recordings; 0 of 200 of the audit; assertion `a_stall` of stage `b1`). It needs a line with `STATUS.TXSTALL` or `RXSTALL` = 1, or `CONTROL.SPIEN` = 0, inside the trail window. No escape is claimed from it. | CONFIRMED WITH QUALIFICATION (not reachable in the slice) |
| D5 | `check_csn_lead`, message of the order test | master | **Misreports.** `end_time` is declared outside the loop (`mS`:134) and keeps the previous value; "SPI Clock was ticking before CSB went low" (`mS`:183) is issued when `csb` rises before any data-launch edge, also when no clock edge occurred. | `mS`:134, 153-163, 182-183 | `FIDELITY.md` 9.2, P-2 (`dir:no_sck` 12 of 12 at `:183`). Audit: 3 of 5 constructed `csb` assertions without an SCK edge rejected at `:183` with that message (the other 2 earlier, by the idle check). | CONFIRMED |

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
   | "compares only the transmitted and received bytes" | Confirmed with qualification (`docs/AUDIT_E07.md`, 9.3). The checker facts hold: the scoreboards do not read the SCK half period, the SCK idle level, the output enables, the status bits or the framing by `csb`. As documentation violations: K5, K6a, K6b, K7a, K8 are confirmed with the qualifications of Section 3.3.3; K4a (half period) and K6c (`sd[3:2]`) are class-R findings; K4b and K9 are violations only under a stricter reading; K7b (`ACTIVE` never set) is contradicted at the bench level by a sequence check. | 3.3.3 | Directed for the classes of the replay validation; the cells `r01`, `r02`, `r03`, `r11`, `r12`, `r17`, `r18` are defined by the requirement, not by the mechanism. |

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

### 3.8 Claims a paper may make (revision 2: `docs/AUDIT_E07.md`, Section 10)

Verdicts of the audit: 19 mechanism rows (6 CONFIRMED, 10 CONFIRMED WITH QUALIFICATION, 3
REFUTED); 5 dead-check entries (3 CONFIRMED, 2 CONFIRMED WITH QUALIFICATION); 2 strictness
observations and the bounded statement (each CONFIRMED WITH QUALIFICATION). Calibration and the
sweep: CONFIRMED.

Standing scope of every claim: the unmodified SPI Host monitor and scoreboard classes in the
reduced environment of `harness/replay_spi_host/`, Verilator 5.050, 2-state, slice v1 (Standard
mode, one chip-select, one or two single-segment commands, `CSAAT` = 0, `LEN` in {0, 1, 3},
`CLKDIV` 0..1, `CSN*` 0..3). Executed by the replay: scoreboard, monitor, interface check, bound
assertions. Not executed: the pull-ups and tri-state glue of `dv/tb.sv` (modelled), the device
agent, the sequences, `cip_base_scoreboard`, TL-UL checks. Nothing is established in the dvsim
bench. The oracle is revision 2, without an independent audit.

| # | Claim |
|---|---|
| S1 | In 1200 configurations of the slice (and 200 further in the audit) the unmodified RTL of both versions shows no violation of the documentation oracle under the default and four stricter settings, and the real classes reject none; every one of the 1024 `CONFIGOPTS` values of the slice was simulated in the regression-exact sub-slice with the same result (replay: this experiment's run; 384 recordings re-replayed by the audit). |
| S2 | No false alarm was found. One bounded statement is closed, in the wording of Section 3.2.3; nothing bounded is established for the regression-exact sub-slice. |
| S3 | Neither scoreboard bounds the lead time or the trail time from below. A design that ignores `CSNLEAD` or `CSNTRAIL` is accepted in every configuration in which it violates the documented minimum (154, 156, 111, 124 of 200; audit 40 of 40, 44 of 44, 38 of 38, 37 of 37 of 60), under all six pin orders on the sampled traces. |
| S4 | The earlgrey scoreboard does not check the idle time (40 of 40; audit 18 of 18); the master scoreboard checks it in the documented direction (55 of 55 and 17 of 17 violating configurations rejected). |
| S5 | Neither checker reads the level of SCK while `csb` is high; confirmed on constructed recordings and on a contrived mutant; the plausible fault of that kind is race-dependent and is not counted. |
| S6 | Neither checker observes `sd_en[0]`: a design that releases `sd[0]` while the bit is 1 is accepted (173, 174 of 200; audit 52 of 52, 53 of 53), given the pull-up of `tb.sv`, which the replay models and does not execute. |
| S7 | Neither scoreboard checks that `csb` stays asserted between the bytes of a segment; the earlgrey scoreboard accepts an additional clocked byte and a `csb` assertion without a command. Constructed traces; no realised fault. |
| S8 | Master's lead comparison is vacuous at `1ns/1ps` (the bench's time unit, verified by the lead from the upstream simulation configuration file at both commits, not from an executed bench) and would reject the unmodified RTL at every `CPHA` = 0 configuration with consistent units, because it measures to the wrong edge and bounds from above; the stability assertions are dead in both versions; master's stall flag is sticky and unreachable in the slice. |
| S9 | A late data launch is accepted only on race-dependent traces and is rejected under three of the six legal pin orders; it is not an escape. |
| S10 | Master rejects a design whose trail is one half period longer than the unmodified design's (200 of 200; audit 60 of 60), although the documentation gives a minimum: the master checker is incomplete against a legal alternative implementation. This is not a false alarm in the project's sense. |
| S11 | As class-R findings only, stated with the class: both checkers accept an SCK half period of one core cycle at `CLKDIV` = 1 (register description of `CLKDIV`; contradicted by other formulas of the same documentation) and `sd[3:2]` driven in Standard mode (figures only). |
| S12 | The scoreboards capture `STATUS` and compare no field of it. This is a statement about the scoreboard; a regression sequence checks `STATUS.ACTIVE` directly. |
| S13 | The prior-art sentence on chip-select timing is reproduced for earlgrey (lead, trail, idle). |

A paper may not state: that K4a, K6c or K7b are escapes under every admissible reading; that an
`ACTIVE` fault survives the bench; that any count is a regression escape rate; that any mechanism
holds in the dvsim bench; that the bench's time unit was verified by executing a bench in this
repository; that the bounded statement covers more than the corner of Section 3.2.3; that the
mechanism list is complete or closed; that any class was found unguided; that a race-flagged
trace is an escape; that master's rejection of a lengthened trail is a false alarm.

### 3.9 Requested oracle corrections (revision 2)

Recorded for the oracle owner; `spec_spi_host/` is not edited. None changes a verdict of the
specification layer under the default parameters on the unmodified RTL. The last column gives the
position of `docs/AUDIT_E07.md`, Section 8.3.

| # | Item | Observation | Request | Audit |
|---|---|---|---|---|
| 1 | S-01, `CMD_LAT_DEF` | The default 0 places the fall of `csb` on the line of the COMMAND event, which the bus path cannot produce (1200 of 1200 calibration traces have a latency of at least 1). No single constant silences S-01. | Default 1. The per-configuration value 1 + (`CSNIDLE`+1)(`CLKDIV`+1) for the first command after a configuration change is **measured on the RTL**: if adopted it is an RTL-derived default and must be entered in `spec_spi_host/INDEPENDENCE_LOG.md`. Silent layer only. | consistent |
| 2 | `STRICT = 1` | Reports REQ-04 (from S-01) or REQ-01 (from S-08) on every trace of the unmodified RTL. The cause is the two silent defaults, not the specification layer. | Correct the two defaults (items 1 and 3), or state in `requirements.md` 9.3 that `STRICT` is not a reading the unmodified design satisfies. | consistent |
| 3 | S-04, S-08, S-10 | Set by the unmodified RTL in every configuration with `CPHA` = 1, with `CPOL` = 1, and in two-command traces. | Record the three as calibrated silent ids. | consistent |
| 4 | REQ-18 (a) | Judged only at the falling edge of `csb` of the second transaction. | Evaluate at the rising edge of `csb` of the same transaction, **only while the class stays R**: no escape may be counted from a tightened class-R window (K7b is withdrawn). | conditional |
| 5 | `RX_AMB` default | **Withdrawn.** Revision 1 of this report requested `RX_AMB = 0` as the default on the ground that the unmodified RTL never takes the second instant. That ground derives the oracle from the RTL (`AGENTS.md` 3.3) and the oracle's audit holds both instants to be supported (its item 4.7). | none | refused on that ground |
| 6 | Blind spots `STRETCH = 1`, `SD_SKEW = 1` | Both stricter settings are clean on the unmodified RTL; a design with every SCK half period one cycle too long and a design with `sd_o[0]` one cycle late at `CLKDIV` = 1 are specification-clean by default. | Decide whether a lengthened SCK phase without a stall indication violates the register description; if so make `STRETCH = 0` the default when both stall bits are 0. | consistent |
| 7 | Registered outputs | `spec_viol`, `silent_viol`, `cfg_oob` show the verdict of line *i* on line *i* + 1. | State the one-line latency in `requirements.md` 1.3, or add combinational outputs. | consistent |
| 8 | Revision 2 | No independent audit. | Audit. | open |
| 9 | `SD32_CHECK` default (new) | The default is 1; `requirements.md` Section 10 names 0 as the value that admits every supported reading. The default parameters are therefore **not** the most permissive reading, and a REQ-12 bit under the defaults is a class-R bit (K6c). | Make `SD32_CHECK = 0` the default, or remove the statement that the defaults are the most permissive reading from every document that uses the oracle. | requested by the audit (8.4 b) |
| 10 | Class of a requirement bit (new) | `req_viol` does not distinguish forced (F) from reasonable-reading (R) requirements; this report counted REQ-02, REQ-12 and REQ-18 bits as violations under every admissible reading in revision 1. | Expose the class of each requirement bit beside `req_viol` (or a second output that carries class-F violations only). | requested by the audit (8.4 a) |

## 4. Corrections to earlier claims

C1 to C5 are corrections that revision 1 made to earlier documents. C6 to C21 are the corrections
of revision 2 to revision 1, each required by `docs/AUDIT_E07.md`, Section 11.

| # | Earlier claim (where it was made) | Correction | Evidence |
|---|---|---|---|
| C1 | `harness/spi_host/SCENARIO.md` Section 6: "`spec_viol ∧ ¬chk_err`, master: reached for ... late data launch (H-16)"; `HYPOTHESES.md` H-16: a trace with zero set-up time "is accepted". | Under the default reading every such acceptance is race-dependent and is rejected under another legal pin order. It is not a confirmed escape. The race-free form violates the documentation only with `SD_SKEW = 0`. | Sections 3.3.1 (note 5), 3.3.5. |
| C2 | `HYPOTHESES.md` H-6: "`st_active` = 0 during a transaction is accepted" as an escape. | Accepted by the classes in 600 of 600 traces; a specification violation under the default parameters only when two commands are issued (REQ-18 (a) is judged at the second transaction). | Section 3.3.1, `active0`; requested correction 4. |
| C3 | `HYPOTHESES.md` H-7: "Master accepts one extra edge with `CPHA` = 1". | Not tested here. Master rejects a full additional byte in 300 of 300 traces. | Section 3.3.1, `extra_byte`. |
| C4 | `harness/replay_spi_host/README.md` Section 6.3, note 1: the accepted perturbations are "candidate escapes" (913 on master, 1183 on earlgrey). | With the oracle applied, the classes `sck_stretch`, `sck_period_x2`, `lead_long_*` and (earlgrey) `trail_long_*` are not violations under the default reading; `late_launch_*` is race-dependent. The remaining classes are confirmed (Section 3.3.3). | Sections 3.3.1, 3.3.4. |
| C5 | `AGENTS.md` Section 1: "Later targets, not started: OpenTitan SPI Host and CSRNG". | SPI Host: components delivered and audited (ports, replay engine), experiment E07 recorded in this report. | This report. |
| C6 | Revision 1 of this report, Sections 3.3.1, 3.3.3, 3.4, 3.8 (claims 5, 6, 10): SCK phases shorter than `CLKDIV`+1 (K4a, `sck_fast`, mutant `clkdiv_ignored`) listed as a confirmed escape. | **Refuted as an escape.** REQ-02 is class R; at `CLKDIV` = 1, the only trigger in the slice, the behaviour equals the documentation's figure-foot formula; the mutant is counted through REQ-05 in the same unit. Moved to the class-R table (Section 3.3.4). | `docs/AUDIT_E07.md` R1; Section 3.3.3 |
| C7 | The same sections: `sd[3:2]` driven in Standard mode (K6c, `oe_sd32_on`) listed as a confirmed escape; claim 6 "the output enables of all four data lines". | **Refuted as an escape.** REQ-12 rests on figures only (class R) and on `SD32_CHECK = 1`, which is not the permissive setting. Moved to the class-R table. The confirmed statement concerns `sd_en[0]` and `sd_en[1]`. | Audit R2 |
| C8 | The same sections: `STATUS.ACTIVE` never set (K7b, `active0`, mutant `active_stuck0`) listed as a confirmed escape. | **Withdrawn.** Class R, a register value, and by the audit's reading the regression checks the bit at `spi_host_event_vseq.sv`:43; the fault would not survive the bench. The statement that remains is about the scoreboard only. | Audit R3 |
| C9 | Section 3.0, item 7: "Default parameters are the most permissive reading." | False for `SD32_CHECK` (default 1; permissive value 0). Corrected; requested oracle correction 9. | Audit I6 |
| C10 | Sections 3.3.3 and 3.8: mechanisms stated without the bench layers the replay executes; K7a and K7b stated although the replays contained no STATUS read. | Table of executed and non-executed layers added (Section 3.0, item 11); each mechanism carries the audit's verdict, its qualification and the candidates in non-executed layers; replays with a STATUS read added (30 of 30 accepted per class and version). | Audit R4, R5; `results/e07/followup.json` |
| C11 | Section 3.3.3, K8c: stated for both versions without distinction. | On master a `csb` assertion without an SCK edge is rejected (`:183` or `:125`); the acceptance needs an SCK edge inside the assertion. | Audit R6 |
| C12 | Section 3.3.3, K5a: mutant column without the statement that no plausible race-free realisation exists. | Stated in the row. | Audit R7 |
| C13 | Section 3.3.7, O1 and claim 9: "strictness observation, not a false alarm". | Kept, with the addition that it demonstrates an incomplete checker against a legal alternative implementation (`ctl_trail_long`). | Audit R8 |
| C14 | Section 3.5, D1 and claim 7: the bench time unit stated without a label; the intended-check control stated without its two causes. | Time unit labelled: verified by the lead from the upstream configuration file (record in `INTERFACE_CHECKER.md`), not from an executed bench. The control is stated precisely: wrong edge and upper bound; a correct check of the documented minimum accepts the RTL. The stall flag is recorded as confirmed by a constructed stalled line and unreachable in the slice. | Audit R9 |
| C15 | Section 3.9, item 5: `RX_AMB = 0` requested as default on the ground of the RTL's behaviour. | Withdrawn. Item 1 marked as RTL-derived; item 4 made conditional; items 9 and 10 added. | Audit R10 |
| C16 | Section 2, item 10: cited `harness/formal_spi_host/TWO_INSTANCES_NOTE.txt` as the coordination record. | The file was deleted at the end of the session by agreement of the two instances and was never committed. The citation is removed and the incident is described. | Audit I1, R11 |
| C17 | Section 3.2.1: the sweep table read as if recounted from stored records. | `results/e07/sweep.json` holds aggregates only. Stated, with the regeneration rule; `sweep()` now stores per-recording records on every run. | Audit I2, R12 |
| C18 | Section 3.2.2, note 1: "3000 s for the `b1` runs"; header "Commit range: uncommitted"; `MUTATION.txt` of `sd_o_late` and `active_stuck0` with mechanism labels K7 and K8. | The committed driver uses 2400 s for every `b` stage (the first `b1_m`, `b1_e`, `b1c_e`, `b1i_m`, `b1t_m` runs had a 3000 s limit and ended well inside it; `b1c_m` was rerun with 2400 s). Revision 1 is commit 91df755. Labels corrected (K9, K7b) by `make_mutants.py`. | Audit I3, I4, I5, R13 |
| C19 | Sections 3.3.1 and 3.4: escapes counted without stating whether a comparison follows the violation. | Column and note "later comparison" added from a new measurement. | Audit R14; `followup` |
| C20 | Section 3.8, claim 10: "Nine mechanisms (K1 to K9)". | K1, K2, K3 (earlgrey), K5, K6a, K6b, K7a, K8 under the default reading with the qualifications of Section 3.3.3; K4a, K6c as class-R findings; K4b, K9 under a stricter reading; K7b withdrawn. Section 3.8 is replaced by the claims of the audit's Section 10. | Audit R15 |
| C21 | Sections 3.0, 3.2.2, 3.2.3: "trace line 0 is solver step 26"; a time-limited run establishes "steps 0..N"; "every trace has ended by step 91 (line 65)"; simulated corners end "at step 108 / 137 / 105". | Trace line 0 is solver step 24. An assertion is reported one frame after its condition: frames 0..*N* establish the conditions on steps 0..*N* - 1, trace lines 0..*N* - 25. Step 91 is line 67. The corners end at step 105 / 134 / 102. The closed statement is not affected. | Audit R16 |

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
10. Not yet established: an independent examination of revision 2 of this report (revision 1 is
    audited: `docs/AUDIT_E07.md`).
11. Not yet established: K4a at `CLKDIV` >= 2, where the figure-foot formula is violated as well;
    required: a slice with `CLKDIV` up to 2 in the ports and the oracle.
12. Not yet established by execution: that `spi_host_event_vseq.sv`:43 rejects a design with
    `STATUS.ACTIVE` stuck at 0 (the audit's statement is by reading). Required: the dvsim bench
    with the mutant `active_stuck0` in test `spi_host_event`.

## 6. Next steps

1. Lead: have revision 2 examined against `docs/AUDIT_E07.md`, Section 11 (16 required
   corrections; Section 4, C6 to C21, maps each). Completion: a recorded verdict per correction.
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
