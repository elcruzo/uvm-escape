# AUDIT_E07: independent examination of `docs/RESULTS_E07.md`

Date: 2026-11-24. Examiner: independent audit agent (did not produce E07). Object: commit 91df755
(`docs/RESULTS_E07.md`, `results/e07/`, `experiments/e07_spi_host.py`, `experiments/e07_stages.py`,
`harness/formal_spi_host/`, `rtl_harness/spi_host/mutants/e07_*`). No audited file was edited. No
commit was made. Verdict vocabulary: CONFIRMED, CONFIRMED WITH QUALIFICATION, REFUTED. Evidence
labels follow `AGENTS.md`, Section 3.1.

## 1. Scope and method

1.1 Standing scope of every statement below: the unmodified SPI Host monitor and scoreboard
classes in the reduced environment of `harness/replay_spi_host/`, Verilator 5.050, 2-state, slice
v1 (Standard mode, one chip-select, one or two single-segment commands, `CSAAT` = 0, `LEN` in
{0, 1, 3}, `CLKDIV` 0..1, `CSN*` 0..3). Nothing is established in the dvsim bench. The oracle is
revision 2 of `spec_spi_host/`, which has no independent audit; for every mechanism the
documentation text of the relevant version was read by the examiner (Section 3).

1.2 Scratch directory: `build/audit_e07/` (generated, not committed). The examiner's scripts
there import the author's helpers (`e07lib.py`, `e07_classes.py`, `e07_stages.py`) with the scratch
paths redirected and with `run_rtl.build` and `replay.build` replaced by functions that return the
cached binaries and never rebuild. No file under `results/`, `build/formal_spi_host/` or any
other component's cache was written.

1.3 Work performed (all verified, 2026-11-24).

| # | Step | Script in `build/audit_e07/` | Size |
|---|---|---|---|
| 1 | Recount of the report's tables from the stored records; comparison of every stage record with its SymbiYosys log | inline | 1200 calibration records, 12 994 class records, 5600 mutant records, 18 stage records |
| 2 | Regeneration of the `CONFIGOPTS` sweep from its seed; replay of a sample | `aud_sweep.py` | 6144 recordings regenerated (RTL, oracle, port); 384 replayed on the real classes |
| 3 | Re-simulation of the simulated-vacuity corners and of the solver vacuity witnesses | inline | 8 + 2 traces |
| 4 | Fresh calibration sample, seed `audit-e07/calib/<version>/<space>` | `aud_run.py classes:<v>` | 100 configurations per version (50 `reg`, 50 `rest`) |
| 5 | Fresh class traces on those recordings, each under the engine order and all six pin orders | `aud_run.py classes:<v>` | 24 classes, 5 traces per class and version, 7 replays each |
| 6 | STATUS reads delivered to the scoreboard for the two `ACTIVE` classes (`status_read`) | `aud_run.py` | 5 traces per class and version |
| 7 | Mutant re-measurement, seed `audit-e07/mutants/<version>/<space>` | `aud_run.py mutants:<v>` | 13 mutants per version, 60 fresh configurations each; six pin orders on 5 escapes and 5 race-flagged acceptances per mutant |
| 8 | Stored witnesses and example traces under all six pin orders | `aud_run.py stored` | 142 files |
| 9 | Re-simulation of stored mutant records and example traces | inline | 84 records, 15 example traces |
| 10 | Dead-check controls on fresh recordings, seed `audit-e07/dead/<version>` | `aud_dead.py` | 16 recordings per version |
| 11 | Constructed traces for `csb` asserted without a command | `aud_k8c.py` | 5 per variant and version |
| 12 | Rerun of stage `b1` (both versions) on the committed port, oracle and product machine, model logs kept | `aud_b1.py`, `aud_run_sp.py` (copy of `run_sp.py` with private paths) | Section 6 |
| 13 | Reading: both scoreboards, both `spi_host_data_stable_sva.sv`, `dv/tb.sv`, `spi_host_event_vseq.sv`, `spi_host_tx_rx_vseq.sv`, the documentation of both versions, `spec_spi_host/requirements.md`, `ambiguities.md`, `AUDIT_01.md`; a delegated reader surveyed `dv/env/seq_lib/`, `spi_agent/` and the replay engine's documentation, and the lines used below were checked by the examiner where marked "read" | - | - |

1.4 Not done: no run in the dvsim bench; no rerun of stages `b2` to `b4` or of the free-pin
cells; no audit of oracle revision 2 beyond the passages quoted in Section 3; six pin orders on
five traces per class and mutant, not on all.

## 2. Integrity of the jointly written parts

2.1 Summary. The three parts that the reporting instance did not rerun are real, are consistent
with the files on disk, and reproduce. No duplicated or conflicting result file was found. Six
defects of record-keeping were found (2.5).

2.2 The `CONFIGOPTS` sweep (Section 3.2.1 of the report).

| Check | Result | Evidence |
|---|---|---|
| Stored data | `results/e07/sweep.json` holds two aggregate records (294 bytes): `n` 3072, `not_ok` 0, `real_accept` 3072, `spec_clean` 3072 per version. **No per-recording record is stored**; the table cannot be recounted, only regenerated. | verified: file read |
| Provenance | Written 07:03:01; absent from the work-in-progress commit d41e9e3 (06:01:54); the driver code `sweep()` is in the committed `e07_stages.py`. | verified: `git show d41e9e3:results/e07/sweep.json` fails |
| Regeneration | The job list is deterministic (`random.Random("7/sweep/<variant>")`). All 3072 recordings per version were regenerated: 1024 distinct `CONFIGOPTS` values; 0 with a specification violation under the default or any of the four stricter settings, 0 without verdict, 0 `cfg_oob`, 0 port reject or flag, 0 with `n_compared` different from the expected count. Two-command gaps 2, 8, 30 occur 337/338/349 times (master) and 347/317/360 (earlgrey). | verified: `aud_sweep.py` |
| Real classes | 192 of the 3072 per version (every 16th) replayed: 192 of 192 ACCEPT with every expected byte compared, `n_ignored` 0, `sequence_order_ok`, `race_free`, regression sub-slice, both versions. | verified: `aud_sweep.py` |

Verdict: the sweep numbers are real and reproducible. Qualification: the replay half of the
6144 figure rests on the author's run and on a 6.25 % sample here.

2.3 The simulated-vacuity code (`simvac`, stages `b2` to `b4`).

| Check | Result |
|---|---|
| Code | `e07_stages.py::simvac` simulates one fixed configuration per stage (`CPOL` = `CPHA` = 1, `FULLCYC` = 0, maximum `CSN*`, `CLKDIV`, `LEN`, number of commands, bidirectional) and stores it in the stage record and in `witnesses/<stage>_simvac.txt`. |
| Reproduction | All eight corner traces re-simulate identically to the stored traces; lines 82/111/79, `n_compared` 5/8/10, oracle clean with verdict, real classes ACCEPT, both versions: the report's figures (verified, inline script). The reported "last step" 108/137/105 uses a wrong offset (Section 6.3); the bound `P_END` is respected either way. |
| Within the stage bounds | Yes: `tx1_at` 2, `cmd1_gap` 3, second TXDATA 3 lines after the first COMMAND, `rx_lag` 9 or 13, `rx_gap` 4, `eot_gap` 17, device silent for `REG_ONLY`. |
| What it is worth | One simulated trace per stage. It is not a solver witness and does not exercise the assumptions of the product machine. The report says so. Since `b2` to `b4` did not reach `a_few`, no universal statement depends on it. |

2.4 The larger-stage records.

| Check | Result |
|---|---|
| Record against log | For each of the 12 `b*` stages the fields `status`, `fail_step`, `last_frame`, `wall_s`, `defines`, `params`, `depth` of `results/e07/stages/<n>.json` equal those of `build/formal_spi_host/<n>.json`, and `last_frame` equals the last frame line of `<n>.out`. The four `b2`..`b4` pairs end in `DONE (TIMEOUT` with limit 2400 s; last frames 83/80, 109/102, 81/77 as reported. |
| Timestamps | `b2_e`, `b3_m` 06:18 to 06:58; `b3_e` 06:26 to 07:06; `b4_m`, `b4_e` 06:58 to 07:38; `b2_m` 07:06 to 07:46 (the rerun of note 3). The port (03:52:15), the oracle (01:19:56) and `sp_conf_rtl.sv` (03:28:53) predate every run of the final table. `run_sp.py` was edited at 06:21:20 while `b2_e`, `b3_m` (started 06:18) were running; Python loads a module once, so those runs are not affected. |
| Reading of a time-limited run | The frame line of `abc bmc3` for frame *N* is printed before a failure in frame *N* is reported (`b3_m_vac.out` lines 129, 133) and is the last line of a PASS at depth *N* + 1. "No assertion fails on steps 0..last frame" is the correct reading. |
| Abandoned vacuity runs | `b3_m_vac`: `a_vac` asserted in frame 113 after 248.82 s (log line 133); record status ERROR after 1238.7 s (counterexample replay failed). `b4_m_vac`: first plan (`MAX_CSN=1`, `END=141`), frame 65, ERROR. Both as described in note 2 of the report. |
| First and second `c1_m` run | The first run is preserved in d41e9e3; status and failing step are equal in all 31 cells (verified: `git show d41e9e3:results/e07/stages/c1_m.json`). |

2.5 Record-keeping defects found.

| # | Defect | Evidence |
|---|---|---|
| I1 | `harness/formal_spi_host/TWO_INSTANCES_NOTE.txt`, cited in Section 2, item 10 of the report as the coordination record, does not exist in the working tree or in the commit. | verified: `find . -name "TWO_INSTANCES*"` returns nothing |
| I2 | The sweep keeps no per-recording record (2.2). | verified |
| I3 | Note 1 of Section 3.2.2 states a 3000 s limit for the `b1` runs. `b1c_m` was rerun at 06:18 with 2400 s, and the committed driver uses 2400 s for every `b` stage (`e07_stages.py`:429). The command printed in the report reproduces `b1` with 2400 s. | verified: `.sby` files |
| I4 | The report header says "Commit range: uncommitted"; the report is committed as 91df755. | verified: `git log` |
| I5 | `MUTATION.txt` of `sd_o_late` names mechanism "K7" and of `active_stuck0` "K8"; the report numbers them K9 and K7b. | verified: `make_mutants.py`:43, 45 |
| I6 | Section 3.0, item 7 states that the default parameters are the most permissive reading. `SD32_CHECK` defaults to 1 and `requirements.md` Section 10 lists 0 as the value that admits every supported reading. Every REQ-12 count of the report is therefore not a count under the most permissive reading (Section 3, K6c). | verified: `requirements.md`:474 |

2.6 Recounts. `calib_summary.json` equals the summaries inside the four `calib_*.json` files and
the recount of their 1200 records; the class totals (6 499 and 6 495 records, 0 port/real
disagreements), the escape counts of nine classes recounted from the records, the race totals
(1 034 = 847 + 187) and the 26 mutant rows equal the report. The stage table of the report equals
the generated `build/formal_spi_host/btable.md`. The free-pin cell table equals the six `c*`
stage records (three discarded witnesses included). (verified, inline scripts.)

## 3. Per-mechanism verdicts

3.1 Bench layers. "Executed" means run by the replay binary on each trace; the component list of
every replay result is `scb`, `agent`, `spi_if`, `sva`, `tb_assert` (verified on 200 fresh
recordings).

| Layer | Status in the replay | Source |
|---|---|---|
| `spi_host_scoreboard`, all threads, `check_phase` | executed | `harness/replay_spi_host/README.md`:44, 70 (secondhand: delegated reading); component `scb` |
| `spi_monitor`, `spi_if` | executed; the X check cannot fire in a 2-state engine | README:45, 343 |
| bound `spi_host_data_stable_sva` | executed and dead (Section 5) | component `sva` |
| `dv/tb.sv` assertions | executed, vacuous (`passthrough_en` = 0) | README:341 |
| `dv/tb.sv` tri-state and pull-ups | **not executed**: the resolved level of `sio` is computed in Python | README:66; `master/dv/tb.sv`:106-109, `earlgrey_1.0.0/dv/tb.sv`:99-102 (read) |
| `spi_device_driver` and its sequences | **not executed** (built, idle) | README:58, 68 |
| virtual sequences, `csr_spinwait` time-outs, `csr_rd_check` | **not executed** | README:69 |
| `cip_base_scoreboard`, TL-UL checks, coverage, interrupts, alerts, RTL assertions | **not executed** (stubs or absent) | README:59-63, 72 |

Every mechanism below is a statement about the executed layers. The column "other layers" names
candidates found by reading; none was executed.

3.2 Fresh replays. Column "fresh" gives, for 5 fresh traces per version in the trigger region,
the verdicts under the engine order and the six pin orders (A = ACCEPT under all seven, R =
REJECT under all seven), the range of `n_compared`, and the race flag. Every stored witness and
example trace named by the report for the mechanism was also replayed under the six orders
(142 files): every stored escape witness is ACCEPT under all seven orders with
`sequence_order_ok`; the four stored `late_launch` examples are REJECT under three of the six
orders; the ten `x*` witnesses are REJECT under all (verified, `aud_run.py stored`). Baseline
rule: every fresh class trace is a change of one of the 200 fresh calibration recordings, all of
which are specification-clean and accepted (Section 8.1); the 120 mutant baselines are clean and
accepted (Section 4.2); every inhabited free-pin cell of the six `c*` records carries a baseline
with no violation and verdict ACCEPT.

3.3 Documentation classes are those of `spec_spi_host/AUDIT_01.md`, table 2.2 (F forced, R
reasonable reading, I interpretation). Quotations are from the files read by the examiner; line
numbers are `doc/theory_of_operation.md` (ToO) and `doc/registers.md` (RG), master / earlgrey.

| # | Mechanism | Version | Documentation sentence; class | Fresh, all resolutions | Original source (read) | Other layers (read, not executed) | Regression-reachable, as far as the slice shows | Verdict | Qualification |
|---|---|---|---|---|---|---|---|---|---|
| K1 | Lead time has no lower bound | both | ToO 256 / 262: "T<sub>LEAD</sub>: The minimum time between each falling edge of `CSB` and the first leading edge of `SCK`."; RG 225 / 230: "Indicates the number of half sck cycles, CSNLEAD+1". F. The shortened lead is below (`CSNLEAD`+1) half periods of the SCK the same trace emits, so the verdict does not depend on the period formula. | `lead_short`: A, 5 of 5, `n_compared` 6..8 (master), 4..12 (earlgrey), race-free. `lead_short_2nd`: A, 5..16. | master `spi_host_scoreboard.sv`:133-186 (upper bound only, and vacuous: Section 5); earlgrey :69-82 (no timing thread) | none found: `csn_lead` is copied to the agent configuration and not read (secondhand) | yes: `LEN` = 3 single-segment transactions are producible (`num_segments` = 1); `CLKDIV` and `CSN*` of the slice are inside the regression ranges. Multi-segment `CSAAT` = 1 traffic not examined. | **CONFIRMED** | Standing scope (1.1). |
| K2 | Trail time has no lower bound | both | ToO 258 / 264: "T<sub>TRAIL</sub>: The minimum time between the last trailing edge of `SCK` and the following rising edge of `CSB`."; RG 231 / 236. F. | `trail_short`: A, 5 of 5, 6..8 / 4..12, race-free. `trail_short_2nd`: A. | master :388-468 (ends when `csb` is high; reports only `csb` still low, :445-447, and a second further edge, :450-459); earlgrey :69-82 | none found | yes, as K1 | **CONFIRMED** | In a single TX-only command no byte comparison follows the violation; the acceptance is that of the executed trail thread (master) and of `check_phase`. |
| K3 | Idle time not checked | earlgrey | ToO 260: "T<sub>IDLE</sub>: The minimum time between each rising edge of `CSB` and the following falling edge."; RG 243-245. F. | `idle_short_1`: A, 5 of 5, 6..13, race-free | earlgrey :69-82 | none found | yes; needs two transactions back to back | **CONFIRMED** | Standing scope. |
| K3 | the same | master | the same | R at `:125` under all seven orders, 5 of 5 | master :103-130 | - | - | **CONFIRMED** (not an escape) | - |
| K4a | SCK phases shorter than `CLKDIV`+1 | both | RG 243 / 248: "Core clock divider. Slows down subsequent SPI transactions by a factor of (CLKDIV+1)". **Class R**: four mutually contradictory period statements (`ambiguities.md` A-03; `AUDIT_01.md` 4.10). ToO 232 / 238 and the figure foot (ToO 276 / 282) give other values; the only sentence without a rival, ToO 227 / 233 "the maximum `SCK` frequency is at most one half the SPI_HOST core frequency", is satisfied by the escape. At `CLKDIV` = 1, the only trigger in the slice, a half period of one core clock is the value of the figure-foot formula. | `sck_fast`: A, 5 of 5, 4..12, race-free | `spi_agent_cfg.sv`:129-130 edge-only (secondhand); master :118, 161, 439-442, 487 | none found: `CLKDIV` scales the sequence time-outs upward only (secondhand) | yes at `CLKDIV` = 1 | **REFUTED** as a documentation violation under every admissible reading | Survives as: both checkers accept a deviation from the register description of `CLKDIV` (class R). The mutant `clkdiv_ignored` is counted through REQ-05 only (31 of 31, 30 of 30 here), which inherits the same unit. A trigger at `CLKDIV` >= 2, where the figure-foot value is also violated, is outside the slice. |
| K4b | SCK phases longer than `CLKDIV`+1 | both | default reading: no violation; `STRETCH = 0` only | `sck_stretch`: A (clean by default). Mutant `clkdiv_plus1`: master R 60 of 60 at `:447`; earlgrey A 60 of 60 | master :434-448 | - | - | **CONFIRMED WITH QUALIFICATION** | Stricter reading; not an escape. The report classifies it so. |
| K5a | SCK level not read while `csb` is high | both | RG 199 / 204: "The polarity of the sck clock signal. When CPOL is 0, sck is low when idle" (REQ-01 (a), (c)). F. | `sck_idle_level`: A, 5 of 5, 6..8 / 4..12, race-free | `spi_monitor.sv`, `spi_agent_cfg.sv`:129-130 (secondhand) | passthrough sequence checks `cio_sck_o == 0` with passthrough off, in a test with `en_scb` = 0 (secondhand) | yes | **CONFIRMED WITH QUALIFICATION** | The only race-free realisation is the mutant `sck_idle_inv`, which the report declares contrived; the plausible fault `sck_idle_csb` is race-flagged in every activated configuration (29 and 35 of 60 here) and resolution-dependent on master. In 27 of 56 and 35 of 59 escapes of that mutant the first violating line follows the last byte comparison. |
| K5b | SCK inverted, TXDATA all zeros or all ones | both | as K5a. F. | master: 2 of 5 A race-free, 3 rejected or resolution-dependent; earlgrey: 0 of 5 fresh accepted race-free; stored examples A under all orders | as K5a | - | two data values | **CONFIRMED WITH QUALIFICATION** | Data-dependent; no mutant. |
| K6a | `sd[0]` not driven while the bit is 1 | both | ToO 29: "for Standard-mode commands `SD[0]` is always configured as an output and `SD[1]` is always an input." F (REQ-11). | `oe_off_on_ones`: A, 5 of 5, 6..12 / 2..12, race-free. Mutant `oe_open_drain`: 52 of 52, 53 of 53 | scoreboard decodes the resolved line; pull-ups and tri-state `dv/tb.sv`:106-109 / 99-102 | none: the pull-up hides it in the bench as well (read) | yes | **CONFIRMED WITH QUALIFICATION** | The tri-state and pull-up layer of `tb.sv` is not executed; the resolved level is computed by the engine. The bound assertions on `cio_sd_en_o` that could see it are dead (Section 5). |
| K6b | `sd[1]` driven in a TX-only command | both | the same sentence. F. | `oe_sd1_on`: A, 5 of 5, 4..9 / 2..12 | as K6a | monitor X check if the device drives (`spi_monitor.sv`:176-178, secondhand); the device is silent in TX-only | off-regression (contention not representable) | **CONFIRMED WITH QUALIFICATION** | No mutant; 2-state engine. |
| K6c | `sd[3:2]` driven in Standard mode | both | No sentence. Three figures draw `z`. **Class R** (REQ-12; `AUDIT_01.md` 4.9). | `oe_sd32_on`: A, 5 of 5; mutant 60 of 60 both | as K6a | none: the device drives `sio[1]` only (secondhand, inference) | yes | **REFUTED** as a documentation violation under every admissible reading | Rests on `SD32_CHECK = 1`, which is not the permissive setting (I6). Survives as: neither checker observes `sd_en[3:2]`. |
| K7a | `STATUS.ACTIVE` = 1 before the first command | both | RG 157 / 156: "When high, indicates the SPI host is processing a previously issued command."; reset value 0x0. F (REQ-17). | A, 5 of 5. **With a STATUS read delivered to the scoreboard on the violating line: A, 5 of 5, both versions.** | master :781 and following, earlgrey :539-557 (fields captured, sampled for coverage, never compared) (read) | none found | constructed; no fault realised | **CONFIRMED WITH QUALIFICATION** | `ACTIVE` is a register value, not a pin. The report's replays contain no STATUS read, so in them the scoreboard had no opportunity to observe the bit; the acceptance was established by execution only in this audit. One-line constructed deviation; no mutant. |
| K7b | `STATUS.ACTIVE` never set | both | ToO 366 / 373: "once the command has started `STATUS.ACTIVE` will go high." **Class R** (REQ-18; window chosen by the oracle author, `AUDIT_01.md` 4.8). | `active0`: A, 5 of 5; with a STATUS read during the transaction: A, 5 of 5. Mutant `active_stuck0`: 25 of 25, 22 of 22 two-command configurations | as K7a | **`spi_host_event_vseq.sv`:43 `check_event(ral.status.active, 1, 1)`, which is `csr_rd_check(.ptr(fld), .compare_value(state_value))` (`spi_host_tx_rx_vseq.sv`:107 earlgrey), in test `spi_host_event` (`spi_host_sim_cfg.hjson`:90-91), both versions (read).** Also `csr_spinwait` on `active == 0` in several sequences returns early (secondhand). | **no**: a design with `ACTIVE` stuck at 0 fails a sequence-level check of the regression, by reading | **REFUTED** as an escape of the bench | Survives as: the scoreboard captures `STATUS` and compares nothing. Class R, register value, and a regression test checks the bit directly. |
| K8a | `csb` high between two bytes of one segment | both | ToO 94: "The IP will automatically control the chip-select for each segment, by asserting it at the start of a segment and desasserting it at the end." F (REQ-03). | `csb_gap`: A, 5 of 5, 6..8 / 2..12, 2 to 3 monitor items, race-free | earlgrey :201-207 (waits for `csb` low before each byte); master :317 | the device sequence restarts at the rise of `csb` and decodes the next byte as an opcode (secondhand, inference) | constructed; no fault realised | **CONFIRMED WITH QUALIFICATION** | No mutant. The device agent, which reacts to `csb`, is not executed. |
| K8b | additional byte clocked after the commanded bytes | earlgrey | RG 324: "The number of bytes (or dummy cycles) in the segment will be" equal to `COMMAND.LEN` + 1. F. | `extra_byte`: A, 5 of 5, 2..12, race-free | earlgrey :187-247, :575-589 (`check_phase` does not examine left-over samples) | none found | constructed | **CONFIRMED WITH QUALIFICATION** | No mutant (the report explains why). No comparison follows the violation in single-command traces. |
| K8b | the same | master | the same | R at `:458`, 5 of 5, all orders | master :450-459 | - | - | **CONFIRMED** (not an escape) | - |
| K8c | `csb` asserted with no command pending | both | ToO "The assertion and deassertion of the target device's chip-select mark the beginning and end of each command." F (REQ-04; quotation carried by `requirements.md`, confirmed by `spec_spi_host/AUDIT_01.md` 2.1, not re-read here). | constructed here, 5 traces per variant and version, all seven orders (`sequence_order_ok` true in 3 of 5): earlgrey A, 10 of 10; **master: no SCK edge in the spurious assertion: R, 5 of 5 (`:183` three times, `:125` twice); one SCK pulse inside it: A, 3 of 5, and R at `:125` (idle time) twice** | master :182-183, :103-130 | not examined | constructed | **CONFIRMED WITH QUALIFICATION** | Witness-only in the report; the solver witnesses are unconstrained after the first violation. On master the acceptance needs an SCK edge inside the assertion. |
| - | Late data launch is not an escape (default reading) | both | REQ-09, REQ-10. F on lines `E_n - 1`, `E_n`. | `late_launch_1`, `late_launch_half`: engine A; **R under `sck<csb<sio`, `sck<sio<csb`, `csb<sck<sio`; A under the other three**; 10 of 10 per version, all race-flagged. Mutant `sd_o_late`: the same pattern, 5 of 5 per version; 23 and 26 default-violating configurations of 60, all race-flagged. | `spi_monitor.sv`:131-133 (secondhand) | - | - | **CONFIRMED** | The totals 626 and 171 are stored aggregates (`races.json`); 34 traces were re-replayed here. |
| K9 | Data line read at one instant per bit | both | violation only with `SD_SKEW = 0` | mutant `sd_o_late`, default-clean and violating with `SD_SKEW = 0`: A race-free 29 of 29 (master), 27 of 27 (earlgrey) | as above | - | - | **CONFIRMED WITH QUALIFICATION** | Stricter reading; not an escape. The report classifies it so. |

3.4 Count over the 19 rows: CONFIRMED 6 (K1, K2, K3 on each version, K8b on master, late
launch); CONFIRMED WITH QUALIFICATION 10; REFUTED 3 (K4a, K6c, K7b).

3.5 Common ground of the three refutations. The report counts an escape whenever revision 2 of
the oracle sets a requirement bit under its default parameters. Three of those bits belong to
requirements that the oracle's own audit classes R: REQ-02 (resolution of contradictory
formulas), REQ-12 (figures only) and REQ-18 (author-chosen window). `docs/GLOSSARY.md` admits a
specification violation only under every admissible reading. The checker facts are not in
dispute: all three behaviours are accepted on fresh traces under all six resolutions.

## 4. Mutant re-measurement

4.1 Diffs. Each of the 26 mutant files differs from its base RTL in one line (two changed diff
lines), except `sd_o_late` (three lines added for one). Each cached binary is newer than its
mutant source and lists it in its dependency file. Three stored records per mutant and baseline
(84) re-simulate to identical oracle and port data; the 15 stored example traces equal a fresh
simulation; two configurations per mutant simulated twice are identical (verified).

| Mutant | Examiner's reading of the fault |
|---|---|
| `lead_ignored`, `trail_ignored`, `idle_ignored` | plausible: a counter reload constant in place of the field |
| `clkdiv_ignored`, `clkdiv_plus1` | plausible: reload value of the divider |
| `oe_sd32_on` | plausible: enable constant of an unused pair |
| `oe_open_drain` | single line, but shaped to the bench: the enable is removed exactly where the pull-up restores the level |
| `active_stuck0` | plausible; caught by a sequence-level check by reading (K7b) |
| `sck_idle_inv`, `sd_o_late` | contrived, as the report states |
| `sck_idle_csb` | plausible; race-flagged only |
| `ctl_bit_order`, `ctl_trail_long` | plausible controls |

4.2 Rates on 60 fresh configurations per version (30 `reg`, 30 `rest`). Baseline clean in 60 of
60, both versions. Conditions per escape: specification violation under the default reading;
baseline clean and accepted; real classes ACCEPT, `sequence_order_ok`, `wiring_ok`, race-free, at
least one byte compared; five escapes per mutant replayed under the six pin orders. "Later
comparison" counts escapes in which a byte sampled by the monitor is compared at or after the
first violating line; the comparison of an RXDATA word at its read is not counted, so the column
is a lower bound.

| Mutant | Version | Activated | Violating (ids) | Rejected (site) | **Escapes / violating** | Regression sub-slice | Later comparison | Six orders, 5 escapes | Race-flagged only |
|---|---|---|---|---|---|---|---|---|---|
| `lead_ignored` | master | 40 | 40 (REQ-05) | 0 | **40 / 40** | 20 | 40 | all A | 0 |
| | earlgrey | 44 | 44 | 0 | **44 / 44** | 24 | 44 | all A | 0 |
| `trail_ignored` | master | 45 | 38 (REQ-06) | 0 | **38 / 38** | 23 | 15 | all A | 0 |
| | earlgrey | 43 | 37 | 0 | **37 / 37** | 21 | 14 | all A | 0 |
| `idle_ignored` | master | 45 | 17 (REQ-07) | 17 (`:125`) | **0 / 17** | - | - | - | 0 |
| | earlgrey | 48 | 18 | 0 | **18 / 18** | 13 | 18 | all A | 0 |
| `clkdiv_ignored` (class R, K4a) | master | 31 | 31 (REQ-05) | 7 (`:125`) | **24 / 31** | 7 | 24 | all A | 0 |
| | earlgrey | 30 | 30 | 0 | **30 / 30** | 18 | 30 | all A | 0 |
| `oe_open_drain` | master | 52 | 52 (REQ-11) | 0 | **52 / 52** | 27 | 52 | all A | 0 |
| | earlgrey | 53 | 53 | 0 | **53 / 53** | 26 | 53 | all A | 0 |
| `oe_sd32_on` (class R, K6c) | master | 60 | 60 (REQ-12) | 0 | **60 / 60** | 30 | 60 | all A | 0 |
| | earlgrey | 60 | 60 | 0 | **60 / 60** | 30 | 60 | all A | 0 |
| `active_stuck0` (class R, K7b) | master | 60 | 25 (REQ-18) | 0 | **25 / 25** | 14 | 25 | all A | 0 |
| | earlgrey | 60 | 22 | 0 | **22 / 22** | 14 | 22 | all A | 0 |
| `sck_idle_inv` (contrived) | master | 60 | 60 (REQ-01) | 0 | **56 / 60** | 29 | 29 | all A | 4 (all A) |
| | earlgrey | 60 | 60 | 0 | **59 / 60** | 30 | 24 | all A | 1 (A) |
| `sck_idle_csb` | master | 29 | 29 (REQ-03) | 0 | 0 | - | - | - | 29 (1 of 5 resolution-dependent) |
| | earlgrey | 35 | 35 | 0 | 0 | - | - | - | 35 (0 of 5) |
| `sd_o_late` | master | 52 | 23 (REQ-09, REQ-10) | 0 | 0 | - | - | - | 23 (5 of 5 resolution-dependent) |
| | earlgrey | 53 | 26 | 0 | 0 | - | - | - | 26 (5 of 5) |
| `clkdiv_plus1` | master | 60 | 0 (60 with `STRETCH = 0`) | 60 (`:447`) | 0 | - | - | - | 0 |
| | earlgrey | 60 | 0 (60 with `STRETCH = 0`) | 0 | 0 | - | - | - | 0 |
| `ctl_bit_order` (control) | master | 54 | 54 (REQ-09, REQ-10) | **54 (`:338`)** | 0 | - | - | - | 0 |
| | earlgrey | 50 | 50 | **50 (`:219`)** | 0 | - | - | - | 0 |
| `ctl_trail_long` (control, master) | master | 60 | 0 | **60 (`:447`)** | 0 | - | - | - | 0 |
| | earlgrey | 60 | 0 | 0 | 0 | - | - | - | 0 |

4.3 Reading. The acceptance of an activated, violating configuration is 100 % for every escape
mutant except `clkdiv_ignored` on master (24 of 31; the idle check rejects 7), as the report
states. The controls are rejected wherever they violate (`ctl_bit_order`) or deviate
(`ctl_trail_long`, master). The proportions agree with the report's 200-configuration table
within sampling variation. They are acceptance counts in a one- or two-command slice and are not
regression escape rates.

## 5. Dead checks

| # | Check | Reading (examiner) | Execution, 16 fresh recordings per version | Verdict | Qualification |
|---|---|---|---|---|---|
| D1 | master `check_csn_lead`, comparison | `start_time`, `end_time` are `time` values from `$time` (`spi_host_scoreboard.sv`:153, 163); the divisor `spi_clk_half_period` is in picoseconds (:34, :487); quotient at :173, compared at :174. At `1ns/1ps` the quotient is 0 for every lead below 1000 (`CLKDIV`+1) cycles, independent of the clock period. | Engine: `lead_long_12` accepted 16 of 16; probe `realtime_ps` 3 408 000 against `$time` 3408. Control build with a 1 ps time unit: **7 of 7 recordings with `CPHA` = 0 rejected at `:179` ("4 half SCKs" at `CSNLEAD` = 2), 0 of 9 with `CPHA` = 1**; port with `INTENDED[0]`: the same 16 verdicts, and on the 100 fresh calibration recordings reject in exactly the 52 with `CPHA` = 0. | **CONFIRMED WITH QUALIFICATION** | The bench's time unit `1ns/1ps` is secondhand (`INTERFACE_CHECKER.md`, last section; the dvsim configuration file is not on disk). Claim 7 of the report states it without the label. |
| D2 | master bound stability assertions | `disable iff (rst_ni)` at `master/dv/sva/spi_host_data_stable_sva.sv`:95 and :100; `rst_ni` is active low. | Bound instance: 0 reports on 16 recordings and on 15 + 15 `late_launch_half` and `oe_off_on_ones` traces; checker clock live (129 changes for 129 of SCK). Corrected control instance: reports on 16 of 16 unmodified recordings. | **CONFIRMED** | - |
| D3 | earlgrey bound stability assertions | Both instances are connected `.sck_o (sck_o)` (`earlgrey_1.0.0/dv/sva/spi_host_data_stable_sva.sv`:43, :54); the binding module has the port `cio_sck_o` (:7) and no `sck_o`: an implicit, undriven net. | Checker clock changes once while SCK changes 65 to 130 times; 0 reports on 16 recordings and on 10 + 12 perturbed traces. Control clocked by `cio_sck_o`: reports on 8 of 16 unmodified recordings. | **CONFIRMED** | - |
| D4 | master `stall_flag` | Declared at :397 inside the forked block, set at :413 and :418, read at :430-431, never cleared: after one stalled iteration `i--` cancels every increment and the loop ends only when `csb` rises. | `trail_long_4`: REJECT (`:447`) on 8 of 8 recordings; the same traces with `TXSTALL` = 1 on one line after the last SCK edge: **ACCEPT 8 of 8**. No stall bit in the 16 recordings of this control or in the 200 fresh calibration recordings (port flag `stall_seen`). | **CONFIRMED WITH QUALIFICATION** | Not reachable in the slice, as the report states. It needs a line with `STATUS.TXSTALL` or `RXSTALL` = 1, or `CONTROL.SPIEN` = 0 after the first iteration (:406-414), inside the trail window: a segment that outruns the TX FIFO or fills the RX FIFO, or a test that toggles `SPIEN`. No escape follows from it. |
| D5 | master lead order message | `end_time` is declared outside the loop (:134) and keeps the previous value; :183 fires when `csb` rises before a data-launch edge. | Of 5 constructed traces with a `csb` assertion of five lines and no SCK edge (Section 3, K8c), 3 are rejected at `:183` with the message "SPI Clock was ticking before CSB went low" although no clock edge occurred; the other 2 are rejected earlier by the idle check (`:125`). | **CONFIRMED** | - |

5.1 D1, intended check. With consistent units the check is defective in two independent ways.
(a) It measures to the edge selected by `wait_start_sck_edge` (:190-195): the falling edge of SCK
when `CPOL` = `CPHA`, the rising edge otherwise. For `CPHA` = 0 this is the trailing edge of the
first pulse, one half period after the first leading edge, so the quotient is `CSNLEAD` + 2.
(b) It is an upper bound (:174), whereas the documentation defines a minimum ("These settings
are all minimum bounds, and delays in the FSM implementation may create more margin", ToO 281 /
287). A check of the documented requirement, a lower bound to the first leading edge, accepts
the unmodified RTL at `CPHA` = 0: REQ-05 is clean in all 1400 calibration recordings and 6144
sweep recordings. The rejection by the control build is a defect of the check as written, not a
non-conformance of the design.

## 6. The bounded statement and the stages

6.1 Reproduction of `b1` on the committed port (03:52:15), oracle and `sp_conf_rtl.sv`, in the
image `tapeout-toolchain:20261123`, depth 94, limit 3000 s (verified, `aud_b1.py`).

| Run | Result | Wall (s) |
|---|---|---|
| `b1_m` main | **PASS**, last frame 93, no assertion failed | 778 |
| `b1_e` main | **PASS**, last frame 93, no assertion failed | 730 |
| `b1_m` vacuity (`VAC`) | `a_vac` asserted in frame 65 by `abc bmc3`. The replay of the counterexample by `smtbmc yices` ended with a broken pipe and a truncated VCD (39 samples), the failure mode the report describes. The free constants were read from the Yosys witness `engine_0/trace_aiw.yw` (`ywio.ReadWitness`) and simulated on the original SystemVerilog: `CPOL` = `CPHA` = 0, TX-only, `tx1_at` 1, `cmd1_gap` 2, `rx_lag` 9, `eot_gap` 16; 40 lines; port ACCEPT with `n_compared` 1; oracle clean with verdict; real classes ACCEPT, 1 byte compared, `race_free`, `sequence_order_ok`. | 1030 |
| `b1_e` vacuity (`VAC`) | `a_vac` asserted in frame 65; counterexample replay died without a VCD; constants from the Yosys witness as above (`rx_lag` 8): 40 lines, port ACCEPT 1, oracle clean, real classes ACCEPT 1, `race_free`, `sequence_order_ok`. | 561 |
| `b1c_m` planted defect (`ctl_bit_order`) | **FAIL as expected**: `a_reject` in frame 45; counterexample VCD complete (47 samples; `chk_err` first 1 at `t` = 44); re-simulation on the mutant identical line by line (22 lines); port REJECT (`tx_mismatch`), `n_compared` 1; oracle REQ-09, REQ-10; real classes REJECT at `spi_host_scoreboard.sv`:338, `race_free`, `sequence_order_ok`. | 800 |

The vacuity result (frame 65, a 40-line accepted trace with one byte compared) equals the
report's on both versions. The line-by-line identity of the solver trace with the simulation,
which the report states for its own witnesses, was not re-established here because neither
counterexample VCD was completed; the author's two stored VCDs are complete (67 samples each).
The planted-defect control equals the report's row `b1c_m`. `b1c_e`, `b1i_m` and `b1t_m` were not
rerun; their stored records agree with their logs (Section 2.4).

6.2 Undriven and implicit wires. The model logs of both reruns were kept for inspection (and
deleted afterwards with the model directories, for disk space). The only messages are
"Treating undriven bit sp_conf_rtl.\clk like $anyseq" and its total line. No "has no driver", no
"implicitly declared". The prepared design holds 12 `$assume` cells, the twelve of
`sp_conf_rtl.sv`:103-114; the thirteenth constraint of the AIGER file is added by
`formalff -assume` in the SymbiYosys flow. 10 assertions. 165 530 AND gates. The sv2v
translations produced here are byte-identical to those in `build/formal_spi_host/flat/`.

6.3 Depth to cycle. **The report's mapping is wrong in two places, and the two errors do not
harm the statement.** (a) Trace line 0 is solver step 24, not 26: in each of the six stored
counterexample VCDs (`b1_m_vac`, `b1_e_vac`, `b1c_m`, `b1c_e`, `b1t_m`, `b1i_m`) `line_valid` is
first 1 in the sample with `t` = 24. (b) An assertion written in the clocked block is reported
one step after its condition holds: `chk_err` is first 1 at `t` = 44 (line 20) in `b1c_m` and
`b1c_e` and the failure is reported in frame 45; `t` = 46 and frame 47 in `b1t_m`; `t` = 31
(line 7) and frame 32 in `b1i_m`; `eot_done` at `t` = 64 and frame 65 in the vacuity runs
(verified, inline script on `build/formal_spi_host/<stage>/engine_0/trace.vcd`). Consequences:
depth 94 covers frames 0..93 and therefore conditions on steps 0..92, which are trace lines
0..68. `a_few` is the condition at step 92 (`P_END`), reported in frame 93, the last frame of the
depth; it requires the registered `eot_done`, so every trace has its `eot` line at step 91 or
earlier, which is line 67, not line 65. For a time-limited stage, "last frame *N*" establishes
the safety conditions on steps 0..*N* - 1, that is on trace lines 0..*N* - 25; the report states
lines 0..*N* - 26, one line fewer than is established. `p_end()` over-estimates the end by two
steps, which is harmless. The figure "ends at step 108 / 137 / 105" of the simulated corners is
computed as 26 + number of lines; the last line of those traces is at step 105 / 134 / 102.

6.4 The registered oracle outputs. The three discarded free-pin witnesses arise because
`sp_conf_free` evaluates `!spec_viol` on the `eot` line, one line before the verdict of that line
is visible. This effect does not reach the statement of `b1`: `a_specviol` and `a_specviol_t` are
asserted on every step, the `eot` line is at step 91 or earlier, and the condition at step 92 is
inside the depth (6.3); `verdict_valid`, which `a_few` requires at step 92, is the registered
flag set when the `eot` line has been judged (`spi_host_spec_oracle.sv`:749, :756). A violation
on the `eot` line would make `spec_viol` 1 at step 92 at the latest and would be reported in
frame 93. The closed statement is not affected; the margin is exactly one frame.

6.5 What the statement is worth. The space is one corner of the slice in `CLKDIV`, `CSN*` and
`LEN`, with the three mode bits, the direction, the data and four request times free. The
justified sentence:

> For the SystemVerilog checker port (revision 2) composed with the sv2v translation of the
> unmodified RTL, `spi_dev_model` and the environment of `sp_conf_rtl` (2-state, one reset, the
> wrapper's preamble), with `CLKDIV` = 0, `CSNLEAD` = `CSNTRAIL` = `CSNIDLE` = 0, `LEN` = 0, one
> command (TX-only or bidirectional), any `CPOL`, `CPHA`, `FULLCYC`, TXDATA word and device data,
> first TXDATA request on line 1..2, COMMAND 2..3 lines later, read lag 8..9, read gap 3..4, end
> of test 16..17 lines after the last activity: within 94 solver steps the port does not reject,
> neither oracle instance reports a specification violation, no flag, race line, stall bit or
> silent id outside {S-01, S-02, S-04, S-08, S-10} occurs, and every trace ends by step 91,
> accepted, with every expected byte compared. Both versions.

Nothing is established by a bounded statement for `LEN` = 3, for any non-zero `CSN*` field, for
`CLKDIV` = 1, for two commands, or for the regression-exact sub-slice. The statement transfers
to the real classes only through the port's sampled fidelity evidence.

6.6 Verdict on G1: **CONFIRMED WITH QUALIFICATION** (single corner; port, not real classes).
G2 to G4 are correctly reported as "no statement about complete traces".

## 7. Strictness observations

| # | Observation | Fresh evidence | Classification | Verdict |
|---|---|---|---|---|
| O1 | master rejects a trail longer than the design's | `trail_long_1`, `trail_long_4`: REJECT at `:447` under all seven orders, 5 of 5 each, oracle specification-clean (S-04 only); earlgrey ACCEPT. Mutant `ctl_trail_long`: 60 of 60 rejected on master, specification-clean. | The documentation gives a minimum and states that the implementation "may create more margin" (ToO 281). The mutant is a legal alternative implementation of the same specification, and the master bench rejects it in every configuration. This demonstrates an *incomplete checker* in the sense of `docs/GLOSSARY.md` (a specification-legal trace is rejected). It is not a *false alarm* in the project's sense: that term requires a trace of the unmodified RTL and a clean silent layer, and the trace carries S-04. | **CONFIRMED WITH QUALIFICATION**: the report's label "strictness observation, not a false alarm" is correct; it omits that the observation establishes incompleteness of the master checker against a legal implementation. |
| O2 | both reject an RXDATA word sampled at the second `FULLCYC` instant | `rx_bit_flip` traces that are clean by default and violating with `RX_AMB = 0`: REJECT at `:228` (master) and `:115` (earlgrey) under all seven orders, 5 of 5 each. | The traces keep the design's word and invert the device level for one bit period; they are default-clean because the oracle admits either instant per bit (A-08, A-18; class I). The monitor samples on the sampling edge irrespective of `FULLCYC` (`spi_host_scoreboard.sv` uses `fullcyc` only at :645, master). The bench implements the first reading. A legal alternative implementation is rejected only if the device changes its level between the two instants. | **CONFIRMED WITH QUALIFICATION**: rests on an interpretation that the oracle's audit admits permissively (4.7); no statement about a legal implementation follows without a device model that separates the two instants. |

O3 (`x09`) and O4 (`clkdiv_plus1`, `sck_period_x2`) were checked only through the stored
witnesses (REJECT under all orders) and the mutant row of Section 4.

## 8. Calibration and requested oracle corrections

8.1 Fresh sample: 100 configurations per version (50 `reg`, 50 `rest`; 31 and 40 with two
commands).

| Version | `spec_viol` default | `STRETCH = 0` / `SD_SKEW = 0` / `EOT_CHECK = 1` / `RX_AMB = 0` | other version's documentation | No verdict; `cfg_oob` | Port reject; flag | Real classes reject | `n_compared` = expected = port | `race_free`; `sequence_order_ok` | `STRICT = 1` |
|---|---|---|---|---|---|---|---|---|---|
| master | 0 | 0 / 0 / 0 / 0 | 0 | 0; 0 | 0; 0 | 0 | 100 | 100; 100 | 100 (REQ-01 52, REQ-04 48) |
| earlgrey | 0 | 0 / 0 / 0 / 0 | 0 | 0; 0 | 0; 0 | 0 | 100 | 100; 100 | 100 (REQ-01 45, REQ-04 55) |

Calibration (claim A): **CONFIRMED**. "No false alarm found" (claim B, sampled part):
**CONFIRMED** as a statement of absence in 1720 + 6144 recordings of the author and 200 + 384 +
120 here.

8.2 `STRICT = 1`. REQ-01 is reported in exactly the configurations with `CPOL` = 1 (52 of 52,
45 of 45; first violation on line 0) and REQ-04 in the others. `STRICT` charges S-08 to REQ-01
and S-01 to REQ-04 by design (`requirements.md` 9.3). The cause is the two silent defaults, not
the specification layer: `CMD_LAT_DEF = 0` is a latency the bus path cannot produce, and S-08
takes reading 1 of A-05. It is to be listed as a requested correction of the defaults, not as an
oracle defect that touches any verdict of the report.

8.3 The eight requested corrections of Section 3.9 of the report.

| # | Request | Consistent with `spec_spi_host/AUDIT_01.md` | Remark |
|---|---|---|---|
| 1 | `CMD_LAT_DEF` default | yes (its Section 6 notes that 0 matches no observed value) | The proposed per-configuration value 1 + (`CSNIDLE`+1)(`CLKDIV`+1) is measured on the RTL. If adopted it is an RTL-derived default and must be recorded in `spec_spi_host/INDEPENDENCE_LOG.md`. Silent layer only. |
| 2 | `STRICT` | yes | 8.2. |
| 3 | record S-04, S-08, S-10 as calibrated | yes | - |
| 4 | REQ-18 (a) at `R_1` | **only if the class stays R** | The audit calls the windows author-chosen and weak (4.8). Tightening them would turn the single-command `active0` traces (209, 210) into default-reading violations. No escape may be counted from a tightened class-R window (K7b). |
| 5 | `RX_AMB = 0` as default | **no** | The audit states that two instants are supported by the figure and by the register sentence and that the default 1 is the safe setting (4.7). The stated ground, that the unmodified RTL never takes the second instant, derives the oracle from the RTL (`AGENTS.md` 3.3). To be refused on that ground. |
| 6 | `STRETCH = 0` without a stall indication | yes (recommended item 4.3) | - |
| 7 | state the one-line latency of the outputs | yes | Section 6.4. |
| 8 | audit revision 2 | yes | Open. |

8.4 Further corrections requested by this audit: (a) expose the class of each requirement bit
(F or R) beside `req_viol`, so that a product machine or a campaign cannot count a class-R bit as
a forced violation; (b) make `SD32_CHECK = 0` the default, or drop the sentence "default
parameters are the most permissive reading" from every user of the oracle.

## 9. Prior-art comparison

9.1 `docs/PRIOR_ART_VERIFIED.md`, Section 3.6, records the sentence (Sec. V-A, p. 4): "The SPI
Host scoreboard compares only the transmitted and received bytes; chip-select timing parameters
are never checked." Table II: SPI Host 16 tested, 14 confirmed, 12 reproduced. Section 3.7: one
test (`status_stall`) excluded; one seed per test. One documentation/RTL anomaly for SPI Host.
The report quotes these accurately and takes nothing from another source.

9.2 "chip-select timing parameters are never checked", earlgrey: reproduced on the real classes
for lead (K1), trail (K2) and idle (K3), each CONFIRMED here. **CONFIRMED**.

9.3 "compares only the transmitted and received bytes": the report's decomposition into K4 to
K6, K8 and K9 is **CONFIRMED WITH QUALIFICATION**: K4a and K6c are class-R deviations (Section
3), K9 and K4b are not escapes under the default reading, and K7b is contradicted at the bench
level by a sequence check. The checker facts behind each (what the scoreboard does not read) hold.

9.4 The report claims nothing as found unguided, states that the counts of the two works measure
different things, and does not identify the paper's anomaly. These limits are appropriate.

## 10. What survives, as claims a paper may make

Verdict count of this audit: 19 mechanism rows (6 CONFIRMED, 10 CONFIRMED WITH QUALIFICATION,
3 REFUTED); 5 dead-check entries (3 CONFIRMED, 2 CONFIRMED WITH QUALIFICATION); 2 strictness
observations and the bounded statement G1 (each CONFIRMED WITH QUALIFICATION). In total 9
CONFIRMED, 15 CONFIRMED WITH QUALIFICATION, 3 REFUTED. Calibration and the sweep: CONFIRMED.

Each claim carries the standing scope of 1.1.

| # | Claim |
|---|---|
| S1 | In 1200 configurations of the slice (and 200 further here) the unmodified RTL of both versions shows no violation of the documentation oracle under the default and four stricter settings, and the real classes reject none; every one of the 1024 `CONFIGOPTS` values of the slice was simulated in the regression-exact sub-slice with the same result (replay: author's run; 384 recordings re-replayed). |
| S2 | No false alarm was found. One bounded statement is closed, in the wording of 6.5; nothing bounded is established for the regression-exact sub-slice. |
| S3 | Neither scoreboard bounds the lead time or the trail time from below. A design that ignores `CSNLEAD` or `CSNTRAIL` is accepted in every configuration in which it violates the documented minimum (report: 154, 156, 111, 124 of 200; here 40 of 40, 44 of 44, 38 of 38, 37 of 37 of 60), under all six pin orders on the sampled traces. |
| S4 | The earlgrey scoreboard does not check the idle time (40 of 40; here 18 of 18); the master scoreboard checks it in the documented direction (55 of 55 and 17 of 17 violating configurations rejected). |
| S5 | Neither checker reads the level of SCK while `csb` is high; confirmed on constructed recordings and on a contrived mutant; the plausible fault of that kind is race-dependent and is not counted. |
| S6 | Neither checker observes `sd_en[0]`: a design that releases `sd[0]` while the bit is 1 is accepted (173, 174 of 200; here 52 of 52, 53 of 53), given the pull-up of `tb.sv`, which the replay models and does not execute. |
| S7 | Neither scoreboard checks that `csb` stays asserted between the bytes of a segment; the earlgrey scoreboard accepts an additional clocked byte and a `csb` assertion without a command. Constructed traces; no realised fault. |
| S8 | Master's lead comparison is vacuous at `1ns/1ps` (bench time unit: secondhand) and would reject the unmodified RTL at every `CPHA` = 0 configuration with consistent units, because it measures to the wrong edge and bounds from above; the stability assertions are dead in both versions; master's stall flag is sticky and unreachable in the slice. |
| S9 | A late data launch is accepted only on race-dependent traces and is rejected under three of the six legal pin orders; it is not an escape. |
| S10 | Master rejects a design whose trail is one half period longer than the unmodified design's (200 of 200; here 60 of 60), although the documentation gives a minimum: the master checker is incomplete against a legal alternative implementation. This is not a false alarm in the project's sense. |
| S11 | As class-R findings only, stated with the class: both checkers accept an SCK half period of one core cycle at `CLKDIV` = 1 (register description of `CLKDIV`; contradicted by other formulas of the same documentation) and `sd[3:2]` driven in Standard mode (figures only). |
| S12 | The scoreboards capture `STATUS` and compare no field of it. This is a statement about the scoreboard; a regression sequence checks `STATUS.ACTIVE` directly. |
| S13 | The prior-art sentence on chip-select timing is reproduced for earlgrey (9.2). |

A paper may not state: that K4a, K6c or K7b are escapes under every admissible reading; that an
`ACTIVE` fault survives the bench; that any count is a regression escape rate; that any
mechanism holds in the dvsim bench; that the bench's time unit was verified in this repository;
that the bounded statement covers more than the corner of 6.5.

## 11. Required corrections to `docs/RESULTS_E07.md`

| # | Where | Correction |
|---|---|---|
| R1 | 3.3.3 K4a; 3.4 `clkdiv_ignored`; 3.8 claim 5 | State that REQ-02 is class R, that at `CLKDIV` = 1 the escape equals the figure-foot value, and that the mutant is counted through REQ-05 by the same unit. Move the entry out of the confirmed escapes into a class-R table. |
| R2 | 3.3.3 K6c; 3.4 `oe_sd32_on`; 3.8 claim 6 ("all four data lines") | Class R, `SD32_CHECK = 1` is not the permissive setting. Move to the class-R table; correct 3.0 item 7. |
| R3 | 3.3.3 K7b; 3.4 `active_stuck0`; 3.8 claim 6; 3.9 item 4 | Class R; register value; name `spi_host_event_vseq.sv`:43 as a check of the regression that rejects the fault by reading. Withdraw K7b as an escape; keep the scoreboard statement. |
| R4 | 3.3.3 K7a, K7b | State that the replays contained no STATUS read and that the scoreboard therefore did not observe the bit; add the replays with `status_read`. |
| R5 | 3.0, 3.3.3, 3.8 | Add the table of executed and non-executed bench layers (Section 3.1 here) and, per mechanism, the candidates in the non-executed layers. State for K6 that the pull-up is modelled, not executed. |
| R6 | 3.3.3 K8c | State that on master a `csb` assertion without an SCK edge is rejected at `:183`. |
| R7 | 3.3.3 K5a | State in the mechanism row that no plausible race-free realisation exists. |
| R8 | 3.3.7 O1; 3.8 claim 9 | Add that the observation demonstrates an incomplete checker against a legal alternative implementation (`ctl_trail_long`). |
| R9 | 3.5 D1; 3.8 claim 7 | Label the bench time unit secondhand in the claim; add the two causes of 5.1 and the statement that a correct check of the documented minimum accepts the RTL. |
| R10 | 3.9 item 5 | Withdraw, or restate without the RTL as ground. Item 1: mark the proposed value as RTL-derived. |
| R11 | 2, item 10 | Remove the reference to `TWO_INSTANCES_NOTE.txt` or commit the file. |
| R12 | 3.2.1 | State that `sweep.json` is an aggregate; store per-recording records on the next run. |
| R13 | 3.2.2 note 1; header; `MUTATION.txt` | I3, I4, I5 of Section 2.5. |
| R14 | 3.3.1, 3.4 | Add, per class and mutant, the number of escapes with a comparison at or after the violation (for `trail_*` and `sck_idle_inv` about half or fewer). |
| R16 | 3.0 item 1; 3.2.2; 3.2.3 | Trace line 0 is solver step 24; a failing frame is one step after the condition (Section 6.3). Correct "(line 65)" to line 67, the line ranges of the partial rows, and the "ends at step" figures. |
| R15 | 3.8 claim 10 | "Nine mechanisms" becomes: K1, K2, K3 (earlgrey), K5, K6a, K6b, K7a, K8 under the default reading with the qualifications of Section 3; K4a, K6c as class-R findings; K4b, K9 under a stricter reading; K7b withdrawn. |
