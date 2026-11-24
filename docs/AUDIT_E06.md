# AUDIT E06: adversarial audit of the conformance results for the OpenTitan PATTGEN UVM checker

Date: 2026-11-23. Subject: `docs/RESULTS_E06.md`, `results/e06/`, `experiments/e06_pattgen.py`,
`harness/formal_pattgen/`, `rtl_harness/pattgen/mutants/e06_*`. Auditor: independent agent; received
the artifacts and the report under audit, not the author's reasoning beyond it.

Verdict vocabulary: CONFIRMED, CONFIRMED WITH QUALIFICATION, REFUTED. Evidence labels:
*executed* (run by the auditor in this audit), *read* (established by reading source or
documentation; hypothesis as far as the full dvsim bench is concerned), *stored* (taken from
`results/e06/` and re-checked only as stated). Abbreviations: `M` = `pattgen_agent/pattgen_monitor.sv`,
`S` = `dv/env/pattgen_scoreboard.sv`, `V` = `dv/env/seq_lib/pattgen_base_vseq.sv`; prefix `m` =
master (d19cc6e4), `e` = `earlgrey_1.0.0` (5f6c2406); a reference without prefix has the same line
numbers in both versions. ToO = `doc/theory_of_operation.md`, RG = `doc/registers.md`, PG =
`doc/programmers_guide.md`, IF = `doc/interfaces.md`, RM = `README.md`, HJ = `data/pattgen.hjson`
under `artifacts/opentitan_pattgen/<version>/`.

## 1. Scope and method

1. Each class F1, F2, E1 to E8 was attacked on six counts: documentation status under every
   admissible reading; verdict of the real monitor and scoreboard classes and whether an item was
   compared; baseline rule; distinctness of mechanism; plausibility and escape rate of the
   realising mutant; reachability by the block-level regression.
2. Read in the original (*read*): ToO, RG, PG, IF, RM of both versions in full and their `diff`;
   `M` in full and its `diff` (one comment differs); `mS` in full, `eS` by its check, compare and
   expectation lines; `mV` in full, `eV` by the lines cited; `pattgen_agent_cfg.sv`,
   `pattgen_channel_cfg.sv`, `pattgen_inactive_level_vseq.sv`, `pattgen_error_vseq.sv`,
   `pattgen_seq_cfg.sv`, `pattgen_env_pkg.sv`, `pattgen_sim_cfg.hjson`, `dv/sva/pattgen_bind.sv`;
   `rtl/pattgen_chan.sv` of both versions and their `diff`; every realised mutant's `diff` against
   its base; `third_party/opentitan/hw/dv/sv/dv_base_agent/dv_base_monitor.sv` and
   `hw/ip/tlul/rtl/tlul_adapter_reg.sv:137-232` (working tree, file reads only);
   `spec_pattgen/requirements.md` and `silent_defaults.md` (revision 2) in full;
   `harness/formal_pattgen/pg_conf_free.sv` in full, `pg_conf_rtl.sv` (assumptions and covers),
   `run_pg.py`, `validate_pg.py`, `make_mutants.py`, `e06lib.py`, the mutant and closure parts of
   `experiments/e06_pattgen.py`; `harness/replay_pattgen/batch.py`, `README.md` Section 5,
   `SAMPLING.md` Section 2; `checker_models/pattgen/FIDELITY.md` Sections 4.5 and 9;
   `docs/PRIOR_ART_VERIFIED.md` (PATTGEN statements).
3. Executed (*executed*; scripts and outputs under `build/audit_e06/`; no existing file was
   edited; every run used private output files):
   * `rewit.py`: 154 stored witnesses of 16 stages (`c1n_*_reg`, `c5_*_reg`, `c4_*`, `c3_*`,
     `b1_*`, `b1r_*`, `b2_m`, `b2b_m`, `b4c_*`) replayed again through
     `harness/replay_pattgen/batch.py` with their stored event lines, and judged again by the
     Python oracle. All 154 reproduce the stored verdict, `n_compared` and REQ ids.
   * `remeasure.py`: seven mutants times two versions, 100 fresh regression-range configurations
     each (generator of the report, seed string `audit0611`, `en_at` 13..29), with the three
     per-run conditions; plus `pda_half` and `pcl_idle_end` on 40 configurations (seed
     `audit0611b`). Every run re-simulates mutant and unmodified RTL from the SystemVerilog source.
   * `fresh.py`, `fresh_e4b.py`: 12 F1, 18 F2, and 60 constructed escape traces (E2, E4, E6, E7,
     E8; five per class and version, E4 twice), each derived from a fresh simulation of the
     unmodified RTL, with the baseline judged and replayed in the same configuration; 32
     calibration runs (`en_at` 12 against 13).
   * `formal_run.py`: private reproduction of four stages (Section 5.2).
4. Replay timing of the fresh traces: the default plan of `replay.py` (done read two lines after
   the first `intr_done` line, clear and disable on the lines of the trace), the timing
   `harness/replay_pattgen/README.md` Section 5.2 derives as the earliest the sequence produces.
   `sequence_order_ok` is reported for every run. A trace is flagged race-dependent when `pda`
   changes on the line of a sampling edge (`validate_pg.race_lines`).
5. Not done: no run of the full dvsim bench (no simulator); no trace with more than one pattern,
   with channel 1, with error injection or with a reset inside the trace (the replay engine issues
   one enable; `FIDELITY.md` Q10, Q12, Q13). The audited components (`spec_pattgen/` revision 1,
   checker ports, replay engine) were used as delivered; `spec_pattgen/` revision 2 was checked
   only against the documentation sentences quoted below.

## 2. Per-class verdict table

### 2.1 Table

"Fresh" = traces produced in this audit; `A` = ACCEPT, `R` = REJECT; `n_i` / `n_c` = items
published / items compared by the real classes. "Reg." = would a regression-range configuration
exercise the class (for F1, F2: is the false alarm reachable by the regression).

| Class | Version | Documentation sentence (verbatim) | Replay, stored witnesses | Replay, fresh traces | Mechanism (original lines) | Reg. | Verdict | Qualification |
|---|---|---|---|---|---|---|---|---|
| F1 | both | Permits the rejected behaviour. RG `CTRL.INACTIVE_LEVEL_PCL_CH0` (identical in both versions): *"If 1, `pcl` is high when pattgen is not actively sending data bits."* PG: *"one can set either `pcl` or `pda` or both to one when pattgen is inactive. The value of the output changes when these CSR fields are set, as the following example shows"*; the figure has `CTRL.POLARITY` = 0, both inactive levels 1, and `pcl` rising while `CTRL.ENABLE` = 0. | `b1r_m`, `b1r_e`, `b1_m`, `b1_e`: R, `n_i` = 1, `n_c` = 1, order ok | 5 + 5 random configurations (`POLARITY` = 0, `INACTIVE_LEVEL_PCL` = 1, `INACTIVE_LEVEL_PDA` = 0): R 10 of 10, `n_c` = 1, `mS:260` / `eS:207`, oracle clean, not race-dependent. 1 + 1 with `DATA` = 0: **A**, `n_c` = 1 | `M:26` (no enable input), `M:172-178` (`@(posedge pcl_tx)` from reset release), `M:63-65`; `mS:258-260`, `eS:205-207` | No | CONFIRMED WITH QUALIFICATION | (a) The trigger region is larger than the set of rejected traces: a pattern whose bits all equal the level of `pda` at the idle-level edge is accepted (executed: `DATA` = 0). (b) Upstream documents the limitation (Section 2.2). (c) First pattern after reset only; reduced environment. |
| F2 | master | As F1 (RG, PG). | `b2_m`, `b2b_m`: R, `n_i` = 1, `n_c` = 1 | 6 configurations (`POLARITY` = 1, `INACTIVE_LEVEL_PCL` = 1): agent update on line 14: R 6 of 6, `n_c` = 1; on line 12: A 6 of 6. Earlgrey, same region: A 6 of 6 | `mV:221-226` (update after the `CTRL` response), `pattgen_agent_cfg.sv:13-15` (`polarity` = 0, `length` = 0 until then), `M:57-68` | No | CONFIRMED WITH QUALIFICATION | As F1 (b), (c). The rejecting placement (update two or more lines after the `CTRL` write returns) rests on the `d_ready` delay of the TL agent, established by reading only. The one-line placement is undecided (`FIDELITY.md` Q2). |
| E1 | both | ToO-M: *"The clock-divide counter `clk_cnt` increments every cycle, except when it return to zero upon matching the value applied to the `prediv` input."* *"At this point, `pcl_int` is toggled."* ToO-E: *"The clock-divide counter `clk_div` increments every cycle, except when it overflows matching the value applied to the `clk_pre_divide` input."* Both: frequency f / (2 (CLK_RATIO + 1)). | CLK_SAMPLED, START_SAMPLED: A, `n_c` = 1, item equal to the full expected pattern | `pcl_period`: A 100 of 100 per version, `n_i` = 1, `n_c` = 1; `pcl_first_half`: A 100 of 100 | `M:153` (`wait(cfg.chk_prediv[channel])`; `chk_prediv` is assigned in no file of `dv/` or `pattgen_agent/` of either version, *read*: `grep`), `M:131-132`, `M:172-178` | Yes | CONFIRMED | The master RM sentence *"if the pre-divider has value `N` then `pcl` will have a period of `2*N` cycles"* is inconsistent with its own next sentences and figure; no reading of either version admits the mutant's 2 (PREDIV + 2). |
| E2 | both | RG `POLARITY_CH0`: *"If low, `pda` signal changes on falling edge of pcl signal, otherwise pda changes on rising edge."* ToO: *"The value of `bit_cnt` selects the bit value from the appropriate sequence position, via this multiplexor"*, with `bit_cnt` incrementing *"on every falling edge of `pcl_int`"*. A change of `pda` between two `pcl` edges contradicts both. | CLK_COLLECT, DATA_COLLECT, START_COLLECT: A, `n_c` = 1 | 5 + 5 constructed traces (one-line inversion of `pda` one line after a sampling edge, `PREDIV` >= 2): A 10 of 10, `n_c` = 1, full item, not race-dependent, oracle REQ-03..06, baseline clean and accepted. `pda_half`: see Section 4 | `M:131-132` (`pda` is read only in the time step of the selected edge) | Yes | CONFIRMED WITH QUALIFICATION | Same mechanism as E4 (Section 3). The realising mutant `pda_half` is contrived and every one of its escapes is race-dependent by the report's own criterion (Section 4, item 3). |
| E3 | both | Master RM: *"For example, a repeat count of 0 means that the pattern should be sent once."* Both PG: *"since the allowed number of pattern repetitions ranges from 1-1024, the value of this field should be one less than the desired repetition count."* Both HJ: *"outputs the pattern data a specified number of times with the corresponding clock and then raises an interrupt when it is done."* Levels after the last bit: RG as for E4. | CLK_WAIT, DATA_WAIT, START_WAIT, END_WAIT (IDLE_WAIT earlgrey): A, `n_c` = 1 | `extra_rep`: A 100 of 100 per version, `n_i` = 1, `n_c` = 1, item equal to the expected `(LEN+1)(REPS+1)` bits | `M:65` (loop ends at `cfg.length`), `M:68` (`wait(cfg.channel_done)`) | Yes | CONFIRMED | Earlgrey has no sentence as explicit as the master RM sentence; "repetitions" read as transmissions is supported by HJ and PG and no sentence supports the other reading. Two of the three mutants assigned to the class are qualified (Section 4). |
| E4 | both | RG `CTRL.INACTIVE_LEVEL_PDA_CH0` (identical in both versions): *"If 0, `pda` is low when pattgen is not actively sending data bits (i.e., when pattgen is disabled or all data bits have been sent)."* PG (both): *"By default, the `pcl` and `pda` outputs are zero when pattgen is inactive"*. The earlgrey ToO sentence *"the `pda` data lines reset to zero"* concerns the END state and gives the same level for `INACTIVE_LEVEL_PDA` = 0. | IDLE_PREEN: A, `n_c` = 1 | (i) 5 + 5 traces with `pda` rising to 1 on line 3 before the enable: A 10 of 10, `n_c` = 1, oracle REQ-08. (ii) 5 + 5 traces with `pda` = 1 on every line before the enable: A 10 of 10, `n_c` = 1, **oracle: no violation**. `pda_idle_inv`: A 100 of 100 | No statement of `M` or `S` reads a pin outside `M:132`; `M:131-132` | Yes | CONFIRMED WITH QUALIFICATION | Same mechanism as E2. The oracle judges a change before the enable, not a level (Section 6.3): the class as a documentation violation is wider than the oracle reports, and `pda_idle_inv` is counted only because the reset value of the pin flop gives a 0-to-1 change on line 1. |
| E5 | both | IF and RG (both versions): *"raise if pattern generation on Channel 0 is complete"*. HJ: *"and then raises an interrupt when it is done"*. ToO: *"When this [reset / overflow] occurs, the FSM transitions to the `END` state. All counters halt, ... and an interrupt event is sent out to signal completion."* | DONE_PREEN, DONE_SAMPLED, DONE_COLLECT, DONE_WAIT: A, `n_c` = 1 | `done_early`: A 76, R 24 of 100 (master); A 74, R 26 (earlgrey); accepted runs `n_c` = 1, rejected runs `n_c` = 0 at `mS:76` / `eS:249` | `mS:18, 169, 186` (`intr_exp` written, never compared), `mS:204-211, 269`; `eS:17, 127, 144, 168`; `M:68` | Yes | CONFIRMED WITH QUALIFICATION | The oracle classes REQ-13 as R, with a one-cycle tolerance (`DONE_EARLY` = 1) that no sentence states. The mutant does not depend on it: its interrupt precedes the last sampling edge of `pcl` (executed, Section 4, item 5). The mutant adds a flop and is not one substitution. |
| E6 | both | None needed: no pin is compared. | `c4_m`, `c4_e`: A, `n_i` = 0, `n_c` = 0 | 5 + 5 constructed traces without `intr_done`, corrupted pins: A 10 of 10, `n_i` = 0, `n_c` = 0 | `mS:204-211, 269`, `M:68-72`, `mS:73-79` | No | REFUTED as an escape | Nothing is compared, so "accepted" is vacuous; and the bench cannot end a test in this state: the sequence loops while `num_pattern_gen < num_trans` (`mV:136-138`, `eV:88-90`), `num_pattern_gen` increases only after an `INTR_STATE` read that returns 1 (`mV:269, 283, 296-308`), and no statement of the loop bounds it. The test ends by the simulation timeout, which is a failure. Reclassify as a property of the scoreboard (no end-of-test check that a started pattern was compared). |
| E7 | both | RG (as E4): *"when pattgen is disabled or all data bits have been sent"*. ToO: *"Disabling the FSM is equivalent to an FSM reset, and both operations place the FSM in the `IDLE` state."* | END_POST, START_POST, IDLE_AFTERDIS, DIS_AFTERDIS (IDLE_POST earlgrey): A, `n_c` = 1 | 5 + 5 constructed traces (`pda` = 1 from four lines after the disable; two per version with `pcl` toggling as well): A 10 of 10, `n_c` = 1. `pda_after_dis`: A 100 of 100 | `M:46-49` (a new item is started and published only at a further `channel_done`), `mS:73-79`, `eS:246-252` | In part | CONFIRMED WITH QUALIFICATION | (a) For `pda` the mechanism is that of E2 and E4. (b) For `pcl` edges the statement holds for the last pattern of a channel only: a regression test sends 10 to 30 patterns (`pattgen_seq_cfg.sv:11-12`), and bits sampled after publication enter the item of the next pattern on that channel (read, Section 2.3). (c) "Nothing is observed after the item is published" is not exact: `M:113-119` observes pin changes at the end of the run phase (not executed by the replay engine; `FIDELITY.md` Q8). (d) The mutant is contrived (Section 4). |
| E8 | both | RG (as E4) and ToO: *"The pattern can be started (or halted) on either channel by setting the corresponding `CTRL.ENABLE` bit to 1 (or 0)"*; *"Each FSM is disabled when `enable` is low."* | DATA_SAMPLED (`c5_m_reg`, `c5_e_reg`): A, `n_c` = 1, item `1011` | 5 + 5 constructed traces (the enable rises one bit slot plus three lines after the pattern of the unmodified RTL has begun; `LEN` >= 2): A 10 of 10, `n_c` = 1, full item, oracle REQ-08 or REQ-09 | `M:26`, `M:46-49`, `M:63-64` (no enable input; bits are counted from reset release) | Yes (by reading) | CONFIRMED WITH QUALIFICATION | Not realised by a mutant. One mechanism family with E1 (no time reference for a sampled edge). The class is not specific to `LEN` >= 2; at `LEN` <= 1 the same behaviour is attributed to other cells (Section 3.2). |

Counts: CONFIRMED 2 (E1, E3); CONFIRMED WITH QUALIFICATION 7 (F1, F2, E2, E4, E5, E7, E8);
REFUTED 1 (E6).

### 2.2 The upstream TODO and what F1 and F2 amount to

1. The text `TODO(#23219)` occurs at four places per version (*read*):
   * `dv/env/pattgen_channel_cfg.sv:21`, above the constraint `inactive_level_disabled_c`
     (`inactive_level_pcl == 1'b0; inactive_level_pda == 1'b0;`):
     *"// TODO(#23219): Remove this when the scoreboard supports the inactive_level feature."*
   * `dv/env/seq_lib/pattgen_inactive_level_vseq.sv:13-14`:
     *"cfg.en_scb = 1'b0; // TODO(#23219): Remove this when the scoreboard supports the
     inactive_level feature."*
   * `mV:423` / `eV:348`, above `ch_cfg.inactive_level_disabled_c.constraint_mode(0)`: the same
     sentence.
2. `inactive_level_en` is set by `pattgen_inactive_level_vseq.sv:12` only, and that sequence sets
   `cfg.en_scb = 0`; `mV:121` / `eV:63` copy `cfg.en_scb` into `cfg.m_pattgen_agent_cfg.en_monitor`,
   so the monitor does not collect either (`M:47`). F1 and F2 are therefore reachable only where
   scoreboard and monitor are switched off. Confirmed.
3. The report's phrase "the one sequence that lifts the constraint sets `cfg.en_scb = 0`" is
   correct. The statement requested for verification, "the scoreboard is disabled only in
   `pattgen_inactive_level`", is not: `pattgen_common_vseq.sv:11` runs with `+en_scb=0` as well
   (CSR tests; inactive levels 0).
4. What the finding amounts to: a documented, known limitation with an upstream TODO. E06 adds
   (a) the mechanism, which lies in the monitor and not in the scoreboard named by the TODO: the
   monitor has no enable input and samples the idle-level edge of `pcl`; (b) the trigger, which is
   narrower than the upstream blanket exclusion: `INACTIVE_LEVEL_PCL` = 1 with `POLARITY` = 0, or
   with `POLARITY` = 1 and a late agent update in master; `INACTIVE_LEVEL_PDA` = 1 alone is not
   rejected within the bounds of G3 and G4; (c) the bounded statement of Section 5. It is not a new
   defect and the report says so.
5. Limit of (b): the statement concerns the first pattern after reset. In a test with several
   patterns, a change of `INACTIVE_LEVEL_PCL` between two patterns produces further `pcl` edges
   while the channel is disabled. Whether they are sampled is not covered by any stage. "Two
   false-alarm classes" is a lower bound.
6. Incidental (*read*, not part of the claim): `mV:172-173` obtains both `pcl_fld` and `pda_fld`
   with the name `inactive_level_pcl_ch%0d`. The master sequence therefore never writes
   `INACTIVE_LEVEL_PDA`, and writes `INACTIVE_LEVEL_PCL` with the value randomised for `pda`
   (`mV:180-181`). Earlgrey sets both fields (`eV:117-118`). A witness with `INACTIVE_LEVEL_PDA`
   = 1 (`b1_m`) is not a configuration the master sequences produce.

### 2.3 Regression reachability of the escape classes

1. Confirmed (*read*): `chk_prediv` is declared at `pattgen_agent_cfg.sv:18`, used at `M:153`, and
   assigned nowhere under `dv/` or `pattgen_agent/` of either version; `cfg.div` (`M:165`) is
   assigned nowhere either. The period check `mon_pcl` is dead code in every block-level test.
2. The bench contains no other check of the pins: `dv/sva/pattgen_bind.sv` binds the TL-UL and CSR
   assertions only; `rtl/pattgen.sv:93-106` asserts known values and output enables.
3. The report states that "every mutant below produces its escape in regression-range
   configurations with the regression's register sequence". The configurations are in the
   regression range. The register sequence is not the regression's: every trace of the report and
   of this audit contains one pattern on channel 0, whereas `pattgen_smoke_vseq` sends 10 to 30
   patterns over two channels (`pattgen_seq_cfg.sv:11-12`; `perf` 3 to 6, `cnt_rollover` 2 to 3),
   and the monitor carries state from one pattern to the next (`M:46-49`: after publication it
   starts a new item at once and samples every selected edge).
4. Consequence by reading, per mutant (not executed; the replay engine issues one enable):
   * `pcl_period`, `pcl_first_half`, `pda_half`, `extra_rep`, `pda_idle_inv`, `pda_after_dis`,
     `done_early`: the fault produces no selected `pcl` edge outside a pattern's expected bits
     other than edges the monitor discards while it waits at `M:68`. No effect on a later pattern
     is expected. A design fault of these kinds would pass the block-level tests, subject to
     item 5.
   * `pcl_idle_end` with `POLARITY` = 1: `pcl` falls from 1 to 0 at the disable write, after the
     item was published. That is a selected edge; the bit enters the item of the next pattern on
     the channel, which then has one stale leading bit. Detection in a test with a second pattern
     on the channel is expected.
   * `pcl_idle_polarity` (master): a change of `POLARITY` between two patterns moves the idle
     level of `pcl` while the channel is disabled; the edge is selected or not depending on the
     old agent polarity. Detection in a multi-pattern test is likely. The single-pattern rate of
     this mutant is not a regression escape rate.
5. End-of-test observation: `M:113-119` sets `ok_to_end` to "all four pins are 0" at every pin
   change after `phase_ready_to_end`, and `dv_base_monitor.sv:59-99` holds the run-phase objection
   while `ok_to_end` is 0. A static non-zero level passes (`ok_to_end` is initialised to 1,
   `dv_base_monitor.sv:14`); a pin change after the end of the sequence that leaves a pin at 1
   blocks the end of the test. The relevant mutants (`pda_idle_inv`, `pda_after_dis`,
   `pcl_idle_polarity`) change their pins at the latest two cycles after the last disable write,
   and the report's and this audit's replays do not model the watchdog. Open; it can only remove
   escapes.

## 3. Duplicates and the status of the escape enumeration

### 3.1 Mapping to mechanisms

| Mechanism | Original lines | Classes of the report |
|---|---|---|
| K1. The pins are read at one instant only: `pda` in the time step of the selected `pcl` edge. Every level and every change away from that instant is unobserved, at any time of the test. | `M:131-132`, `M:172-178` | E2; E4; the `pda` part of E3 and of E7 |
| K2. A sampled edge has no time reference: the period check is dead, and the monitor has no enable input and counts bits from reset release. | `M:153` (`chk_prediv` never set), `M:26`, `M:46-49`, `M:63-64` | E1; E8 |
| K3. After `cfg.length` bits the monitor stops sampling until `cfg.channel_done`. | `M:65`, `M:68` | E3 (`pcl` edges, additional bits) |
| K4. Bits sampled after publication go into an item that is published only at a further `channel_done`; `check_phase` reports neither that item nor pin activity. | `M:46-49`, `M:75-76`, `mS:73-79`, `eS:246-252` | E7 (`pcl` edges); last pattern of a channel only |
| K5. The done interrupt is not checked: `intr_exp` is never compared, and the expectation is created by whatever done read arrives. | `mS:18, 169, 186, 204-211, 269`; `eS:17, 127, 144, 162-169, 216` | E5 |

Eight classes are claimed; seven survive as escapes; they are five mechanisms. E2 and E4 are one
mechanism observed in two phases of the test. E8 is E1 with the edge before the enable (the
report's own trigger for E1 includes "wrong start"). E7 is K1 for `pda` and K4 for `pcl`.

### 3.2 What the 56-cell partition is

1. The cell of an escape is (requirement group of the oracle's first violation, monitor state on
   the violating line). The classes E1, E2, E3, E4, E7 are defined as the monitor states SAMPLED,
   COLLECT, WAIT, PREEN or PRECFG, POST or AFTERDIS (`RESULTS_E06.md` 3.3.3: "A cell is assigned to
   a class by its monitor state"). The class list is therefore the state axis of the partition,
   chosen before the search, plus the DONE group (E5), the `NODONE` stage (E6) and one cell that
   did not fit (E8). The search shows that each state is inhabited; it does not discover the
   classes.
2. The group axis is an attribution (union over the readings alive at the violation,
   `requirements.md` 9.1) and does not separate mechanisms. The E8 witness shows it: a correct
   pattern that begins two lines before the enable is reported in DATA_SAMPLED with first violation
   on line 7, because the oracle admits the early `pcl` edge and the early `pda` level as
   configuration settling (`requirements.md`, REQ-08: "each pin may change at most once"). The
   same mechanism exists at `LEN` <= 1 inside START_SAMPLED and CLK_SAMPLED.
3. At least 24 of the 56 cells are empty by construction and carry no information: the 8 PRECFG
   cells in every stage without `CFG_INTRACE` (`cfg_upd` precedes line 0); the 7 cells of group
   OTHER (every first violation sets a REQ bit); DIS in the five states PREEN to POST, and CLK,
   DATA, START, END, DONE in AFTERDIS (after the disable the oracle reports REQ-12 or REQ-09 only,
   and REQ-12 only there: `requirements.md` 9.1). Of the 32 remaining cells the reference stages
   reach 18 (master) and 20 (earlgrey); 14 and 12 cells are empty with content, and four of those
   (CLK, DATA, START, END in PREEN) are groups the oracle does not report before the enable.

### 3.3 "Closure by exclusion at the reference bounds"

1. True by construction, as on PWM. `c_esc_rest` is `esc && !xmask[cellidx]`
   (`pg_conf_free.sv`), `P_XMASK` is computed from the covers reached in `c1n_<v>_reg`
   (`e06_pattgen.py`, `closure_stages`; recomputed in this audit: 18 cells, `56'h007a04260f0c1c`
   for master; 20 cells, `56'h007a07260f0c1c` for earlgrey), and the stage `cx_<v>_reg` has the
   bounds, defines and depth of `c1n_<v>_reg`. `c_esc_rest` is then the disjunction of exactly the
   per-cell covers that `c1n_<v>_reg` already reported unreached at depth 30. Its being unreached
   repeats that result (reproduced: Section 5.2, `aud_cx_m_lb`).
2. What is guaranteed in the escape direction: nothing about mechanisms or classes. The only
   statement is the emptiness of individual cells, for the SystemVerilog port, one pattern, channel
   0, inactive levels 0, `PREDIV` <= 1, `LEN` <= 1, `REPS` <= 1, `en_at` 1..2, no race-dependent
   trace, traces that end within 28 lines. After removal of the cells that are empty by
   construction, the content is essentially one sentence: within those bounds no accepted and
   compared trace has its first violation attributed to REQ-03..REQ-06 on a line on which the
   monitor samples (DATA_SAMPLED), together with the control `cc_*` that the cell becomes reachable
   when the bit comparison is removed. Widening `LEN` to 2..3 already inhabits that cell (E8).
3. The report's own Sections 3.3.4 (limit 2) and 5 (items 5, 6) say that no completeness is
   claimed for the class list. The phrase "closure by exclusion" in 3.3.2, item 6 should not
   appear beside them: it suggests a result where there is a restatement.

## 4. Mutant re-measurement

Fresh sample: 100 configurations per mutant and version (40 for the last two mutants), generator
`e06lib.rand_cfg(…, "reg")`, seed strings `audit0611` / `audit0611b`, `en_at` 13..29, clear lag
3..8, disable lag clear + 2..8. Conditions per run: the mutant's trace is specification-violating
(default / `LAT_OPEN = 0`); the unmodified RTL in the same configuration and schedule is
specification-clean under both settings and accepted by the real classes; the real classes accept
the mutant's trace with `n_compared` >= 1 and `sequence_order_ok`. "Full item": the compared item
equals the expected `(LEN+1)(REPS+1)` bits. Master, agent update on line 12 unless stated.

| Mutant | Version | n | Activated | Spec-violating (default / `LAT_OPEN=0`) | Baseline violating / rejected | Real classes A / R | Escapes (default / `LAT_OPEN=0`) | Full item | Race-dependent escapes | Report, per 200 (default / `LAT_OPEN=0`) |
|---|---|---|---|---|---|---|---|---|---|---|
| `pcl_period` | master | 100 | 100 | 77 / 93 | 0 / 0 | 100 / 0 | **77 / 93** | 93 | 0 | 164 / 189 |
| `pcl_period` | earlgrey | 100 | 100 | 77 / 94 | 0 / 0 | 100 / 0 | **77 / 94** | 94 | 0 | 167 / 190 |
| `pcl_first_half` | master | 100 | 64 | 18 / 31 | 0 / 0 | 100 / 0 | **18 / 31** | 31 | 0 | 32 / 47 |
| `pcl_first_half` | earlgrey | 100 | 63 | 18 / 29 | 0 / 0 | 100 / 0 | **18 / 29** | 29 | 0 | 43 / 65 |
| `extra_rep` | master | 100 | 100 | 81 / 98 | 0 / 0 | 100 / 0 | **81 / 98** | 98 | 0 | 158 / 189 |
| `extra_rep` | earlgrey | 100 | 100 | 72 / 91 | 0 / 0 | 100 / 0 | **72 / 91** | 91 | 0 | 161 / 192 |
| `pda_idle_inv` | master | 100 | 100 | 100 / 100 | 0 / 0 | 100 / 0 | **100 / 100** | 100 | 0 | 200 / 200 |
| `pda_idle_inv` | earlgrey | 100 | 100 | 100 / 100 | 0 / 0 | 100 / 0 | **100 / 100** | 100 | 0 | 200 / 200 |
| `pcl_idle_polarity` | master, line 12 | 100 | 46 | 27 / 46 | 0 / 0 | 100 / 0 | **27 / 46** | 46 | 0 | 45 / 83 |
| `pcl_idle_polarity` | master, line 14 | 100 | 46 | 27 / 46 | 0 / 0 | 48 / 43 | **0 / 3** | 3 | 0 | 0 / not stated |
| `pcl_idle_polarity` | earlgrey | 100 | 47 | 0 / 0 | 0 / 0 | 100 / 0 | **0 / 0** | - | - | 0 / 0 |
| `done_early` | master | 100 | 100 | 100 / 100 | 0 / 0 | 76 / 24 | **76 / 76** | 76 | 0 | 152 / 152 |
| `done_early` | earlgrey | 100 | 100 | 100 / 100 | 0 / 0 | 74 / 26 | **74 / 74** | 74 | 0 | 154 / 154 |
| `pda_after_dis` | master | 100 | 100 | 81 / 100 | 0 / 0 | 100 / 0 | **81 / 100** | 100 | 0 | 162 / 200 |
| `pda_after_dis` | earlgrey | 100 | 100 | 74 / 100 | 0 / 0 | 100 / 0 | **74 / 100** | 100 | 0 | 163 / 200 |
| `pda_half` | master | 40 | 40 | 39 / 39 | 0 / 0 | 40 / 0 | **39 / 39** | 39 | **39** | 197 / 197 |
| `pda_half` | earlgrey | 40 | 40 | 39 / 39 | 0 / 0 | 40 / 0 | **39 / 39** | 39 | **39** | 195 / 195 |
| `pcl_idle_end` | master | 40 | 40 | 36 / 40 | 0 / 0 | 40 / 0 | **36 / 40** | 40 | 0 | 162 / 200 |
| `pcl_idle_end` | earlgrey | 40 | 40 | 24 / 24 | 0 / 0 | 40 / 0 | **24 / 24** | 24 | 0 | 108 / 108 |

1. The rates of the report are reproduced within sampling error for every mutant (largest
   difference on 100 configurations: `extra_rep` earlgrey 72 % against 80.5 %, default setting).
   In every escape the real scoreboard compared one item and that item is the complete expected
   pattern: the acceptance is "compared and passed", not vacuous. Baseline: 0 violating and 0
   rejected in every row. In the rows with rejections (`done_early`) the rejected runs have
   `n_compared` = 0 and the report `mS:76` / `eS:249` (expectation left in the queue).
2. The gap between the two escape columns is the oracle, not the checker: the real classes accept
   100 of 100 traces of `pcl_period`, `pcl_first_half`, `extra_rep`, `pda_idle_inv` and
   `pda_after_dis`. The lowest rate (`pcl_first_half`, 18 %) measures how often a first half period
   that is one cycle short is distinguishable from an admissible start latency
   (`requirements.md` 10.2), not how often the checker catches it (never).
3. `pda_half`: the mutant inverts `pda` while `pcl_int_q` = 0, so `pda` returns to the correct
   value on the very line of every sampling edge. By the report's criterion (3.0: "A trace in
   which `pda` changes on the line of a sampling edge is flagged race-dependent") every escape of
   this mutant is race-dependent wherever the bit differs from its inverse, that is in every escape
   (measured: 39 of 39 per version). The acceptance rests on the convention of `SAMPLING.md` Section 2 (the
   monitor reads `pda` of the edge line), which was executed for Verilator and is a race between
   two continuous assignments in the original. The report's Section 3.4 does not flag this. The
   class E2 does not depend on the mutant (stored `NORACE` witnesses; ten constructed traces of
   this audit).
4. Plausibility of the substitutions (*read*: each mutant's `diff` against its base):

   | Mutant | Diff | Assessment |
   |---|---|---|
   | `pcl_period` | rollover compare `prediv_q + 32'h1` (1 site master, 3 sites earlgrey, one expression) | plausible single fault (off by one) |
   | `extra_rep` | `rep_cnt_q == reps_q + 10'h1` (2 sites) | plausible single fault |
   | `pda_idle_inv` | `: ~inactive_level_pda_q` | plausible single fault (inverted level) |
   | `pcl_idle_polarity` | `: polarity_q` in place of `: inactive_level_pcl_q` | plausible; it is the earlgrey ToO reading of the idle clock |
   | `pcl_first_half` | divider starts at 1 when `ctrl_i.prediv != 0` | single site, conditional on a second signal; semi-contrived |
   | `pcl_idle_end` | `complete_q ? ~inactive_level_pcl_q : inactive_level_pcl_q` | single site, conditional inversion; semi-contrived |
   | `pda_half` | `pcl_int_q ? data_q[bit_cnt_q] : ~data_q[bit_cnt_q]` | contrived: no design intent produces a data inversion keyed to the clock phase |
   | `done_early` | six added lines: a combinational term, a flop and an edge detector replace the event | not a substitution of a design fault; a constructed early event. The behaviour (event at the start of the last bit slot) is a plausible fault |
   | `pda_after_dis` | two substitutions and an added state flop `e06_seen_q` | contrived: the level depends on whether the channel was ever enabled |

   The report's sentence "Each mutant is one textual substitution" is incorrect for
   `pda_after_dis` (two substitutions; `make_mutants.py`) and misleading for `done_early`.
5. `done_early` (*executed*, `LEN` = 3, `REPS` = 0, both versions): the mutant raises `intr_done`
   2 (PREDIV + 1) lines before the unmodified RTL (2, 4, 8 lines for `PREDIV` = 0, 1, 3), in each
   case before the last sampling edge of `pcl` (line 23 against 24; 29 against 31; 41 against 45).
   The violation therefore does not rest on the oracle's one-cycle tolerance.
6. `pcl_idle_polarity`, master, agent update on line 14: 0 escapes under the default setting, as
   reported, and 3 of 100 under `LAT_OPEN = 0`. The report's "0 with the update on line 14" holds
   for the default setting only. (Of the 100 schedules, 14 have `en_at` 13 or 14, where an update on
   line 14 is not before the enable; they are not counted as accepted.)
7. Not measured: any mutant in a trace with more than one pattern (Section 2.3, item 4).

## 5. Completeness-direction guarantees that are justified

### 5.1 Checks of the machine `pg_conf_rtl`

1. Depth to line (*read*): `t` is 0 in the reset step and equals the solver step; trace line =
   step - 1. `c_few` is `t == P_END && !ended_ok && !chk_err`, with `ended_ok` = end of test
   reached, no checker error, `n_compared == 1`. With `P_END` = 45 (61) and depth 47 (63) the step
   of `c_few` lies inside the bound. "Every trace ends by line 44 (60)" is the correct reading.
2. Vacuity: `c_vac` (`ended_ok`) is reached in every B stage (stored; reproduced for three stages,
   Section 5.2), and its witness is accepted by the real classes with `n_compared` = 1 after
   re-simulation of the RTL (*executed*, `rewit.py`). `c_vac` shows one trace; the universal part is
   carried by `c_few`.
3. Exclusions (*read*): `X_IDLE_EDGE` is `assume(!(inact_pcl && !polarity))`; `X_AGENT_LATE` is
   `assume(!(inact_pcl && agent_at >= 13))`. Each removes the whole trigger region of its class.
   The region is larger than the set of rejected traces (Section 2.1, F1 qualification a: an
   all-zero pattern in the F1 region is accepted, *executed*). The guarantees G3 and G4 say nothing
   about the removed regions; they are not weakened by this, but "outside F1 and F2" must be read as
   "outside the two configuration regions", not "for every trace that is not a false alarm".
   For earlgrey `X_AGENT_LATE` is vacuous (the agent update is on line 10).
4. The assumptions `!cfg_oob && !scn_oob` (port) and `!cfg_oob` (oracle) remove traces instead of
   reporting them. With the unmodified RTL and the stated bounds no evidence was found that they
   remove a trace, and none was sought beyond `c_vac`; the guarantee is stated for traces on which
   both flags are low.
5. Undriven and implicit wires: Section 5.2.

### 5.2 Reproduction

Private runs (`build/audit_e06/formal/`, same sources, defines, parameters and depths as the
report's stages; Yices in `tapeout-toolchain:20261123`; sv2v translation regenerated in the
private directory).

| Stage (private name) | Corresponds to | Status, wall | Covers | Witness check (real classes) | Report |
|---|---|---|---|---|---|
| `aud_b5_e` | `b5_e` (G4, earlgrey; the fastest closed B stage with free inactive levels); depth 47 | DONE, 105 s | `c_reject`, `c_reject_clean`, `c_few`, `c_specviol`, `c_specviol_lb` unreached; `c_vac` step 25 | `c_vac` witness: RTL re-simulation identical, ACCEPT, `n_items` = 1, `n_compared` = 1, order ok | identical |
| `aud_b4c_e` | `b4c_e` (planted RTL defect `e06_ctl_bit_order_e` at the bounds of G2); depth 63 | DONE, 31 s | `c_reject` step 22; `c_specviol`, `c_specviol_lb` step 17; `c_vac` step 25; `c_few` unreached | `c_reject` witness: re-simulation of the mutant identical, REJECT, `n_compared` = 1, `eS:207`, oracle REQ-04, REQ-10, REQ-11 | identical |
| `aud_b1r_m` | `b1r_m` (F1, master, `INACTIVE_LEVEL_PDA` = 0); depth 47 | DONE, 81 s | `c_reject` step 20; `c_vac` step 25; `c_few`, `c_specviol`, `c_specviol_lb` unreached | `c_reject` witness (`POLARITY` = 0, `INACTIVE_LEVEL_PCL` = 1, `DATA[0]` = 1): re-simulation identical, REJECT, `n_compared` = 1, oracle clean, not race-dependent | identical |
| `aud_cx_m_lb` | `cx_m_reg_lb` (closure stage, master, `LAT_OPEN = 0`); depth 30 | DONE, 38 s | `c_esc_rest` unreached; `c_clean` step 14; `c_few` step 29 | `c_clean` witness: ACCEPT, `n_compared` = 1 | identical |

1. No log of the four runs (`sby` log, `model/design.log`) contains "has no driver", "implicitly
   declared" or any line with "warning" (`grep`, case-insensitive: 0 lines).
2. `aud_b5_e` and `aud_b4c_e` together are the smallest closed stage with its planted-defect
   control at the corresponding port and version: the unreached `c_reject` is not an artifact of a
   checker port that cannot reject, and the unreached `c_few` is not an artifact of traces that do
   not end (the solver completed step 46 and 62 respectively; `c_few` is evaluated at step 45 and
   61).
3. `b4_m` and `b4_e` (G1, G2; 1053 s and 922 s in the report) and `b3_*` were not re-run; their
   stored cover results were re-read from `results/e06/stages/` and are as reported. G1 to G3 are
   accepted on the stored runs plus the reproduced controls.

### 5.3 Justified guarantee sentences

Each sentence is about the SystemVerilog checker port composed with the sv2v translation of the
unmodified RTL. It concerns channel 0, a single pattern that is the first after reset, no error
injection, no reset inside the trace, the two-cycle write spacing of the wrapper, enable on lines
13..15, done read 2..3 lines after the first `intr_done` line, clear 1..2 lines later, disable 2..3
lines after the clear, end of test at most 4 lines after the disable, and traces on which
`cfg_oob` and `scn_oob` are low. It transfers to the real classes only through `FIDELITY.md`
Section 10.2 (agreement on sampled runs, not a proof), and to the dvsim bench not at all without
simulation.

1. (G1, G2) For inactive levels 0, `PREDIV` <= 1, `LEN` <= 3, `REPS` <= 1, any `DATA`, both
   polarities, agent update on line 12, 13 or 14 (master) or 10 (earlgrey): the port does not
   reject the unmodified RTL, and every trace ends by line 60 with exactly one item compared.
   With the mutant `ctl_bit_order` in place of the RTL at the same bounds the port rejects, and
   the real classes reject the witness (reproduced for earlgrey).
2. (G3) For free inactive levels, `PREDIV` <= 1, `LEN` <= 1, `REPS` <= 1, outside the configuration
   regions `INACTIVE_LEVEL_PCL` = 1 with `POLARITY` = 0 and (master) `INACTIVE_LEVEL_PCL` = 1 with
   the agent update on line 13 or later: the same, by line 44.
3. (G4) For free inactive levels, `PREDIV` <= 3, `LEN` <= 1, `REPS` = 0, outside the same regions:
   the same, by line 44 (reproduced for earlgrey).
4. (G5) In all these spaces, and inside the two regions, the oracle reports no specification
   violation of the unmodified RTL under either latency setting. This is a statement about oracle
   revision 2, which under-reports before the enable (Section 6.3).
5. Not justified: any statement for `LEN` > 3, `REPS` > 1, `PREDIV` > 3, a second pattern, channel
   1, two channels, `pattgen_error_vseq`, or the regression ranges (`PREDIV` <= 20, `LEN` <= 10,
   `REPS` <= 30) as such. "Bounded guarantee inside the regression range" in the report's Section
   3.5, row 7 must read "inside a small corner of the regression range".

## 6. Calibration findings

### 6.1 The `en_at` = 12 artifact (report A4, C1)

1. Verified (*executed*): with the enable on line 12 the unmodified RTL is specification-violating
   in 5 of 6 (master) and 2 of 6 (earlgrey) configurations with a non-zero inactive level, and in 0
   of 2 with inactive levels 0; with the enable on line 13 in 0 of 8 per version. The stored
   records give 36 of 60 and 15 of 60 (`calib_summary.json`, re-read).
2. Cause (*executed*, pin columns of lines 10..18): the `CTRL` configuration write of cycle 10
   reaches the pins on line 13. With the enable on line 12 the pin still shows its reset level 0
   on line 12, which lies in the latency interval `E <= t < S`, where the oracle requires a level
   of the REQ-08 set. Master with `INACTIVE_LEVEL_PDA` = 1 has the set {1}; earlgrey admits {1, 0},
   which explains the lower earlgrey count.
3. Unproducible: confirmed by reading. `tlul_adapter_reg.sv:170-172` sets `outstanding_q` at the A
   handshake and clears it at the D handshake; `:231-232` give `a_ready = ~(outstanding_q | busy_i)`
   and `d_valid = outstanding_q`. The D handshake is at the earliest one cycle after the A
   handshake, so two A handshakes are at least two cycles apart. `run_rtl.py` with `--en-at 12`
   drives the core below the bus (correction C1 of the report stands).
4. Decision: it is not an RTL-versus-documentation discrepancy that is being explained away, and
   it is not only a harness artifact either. The design needs three cycles from a register write
   to the pin. The documentation gives no settling time (RG and PG state levels, not instants),
   and the oracle already admits that latency on every line before the enable. A reading under
   which the three-cycle pipeline violates the documentation would make the unmodified RTL
   violating on lines 11 and 12 of every trace with a non-zero inactive level, also with the enable
   on line 13 or later; the oracle does not take that reading, and rightly so. The `en_at` = 12
   verdict is therefore an inconsistency inside the oracle (settling admitted before `E`, not in
   `[E, S)`), exposed by a timing the bus cannot produce.
5. Margin: with the bus minimum (`en_at` = 13) the inactive level reaches the pin on exactly the
   enable line. The clean calibration of Section 3.1 of the report holds with zero lines to spare.

### 6.2 The oracle issue (report A4, open item 9)

Verified as described in 6.1, items 2 and 4. REQ-08 is enforced in the latency interval although
the pin has not yet made the single settling change that the same requirement admits before the
enable. No trace that the adapter can produce is affected; every result of the report uses
`en_at` >= 13 for RTL traces (confirmed in `e06lib.EN_AT_BUS_MIN` and in the mutant schedule).

### 6.3 Additional finding: the oracle does not judge a level before the enable

1. *Executed*: ten traces of the unmodified RTL in which `pda` was set to 1 on every line before
   the enable, inactive levels 0, are reported without a specification violation under both
   latency settings (and are accepted by the real classes with `n_compared` = 1). The same traces
   with `pda` rising on line 3 are reported with REQ-08.
2. Cause (*read*): `requirements.md`, REQ-08: "A pin that never changes is not judged before `E`."
   The level before the enable is a silent default (S-08) only.
3. Against the documentation: RG of both versions states the level of a disabled channel, and with
   the inactive-level fields at their reset value there is no configuration write whose settling
   could excuse a wrong level. The oracle under-reports here. The effect on the report is
   conservative (escapes are missed, none is invented), with two consequences: `pda_idle_inv` is a
   counted escape only through the 0-to-1 change that the reset value of the pin flop creates on
   line 1; and G5 ("no specification violation of the unmodified RTL") is weaker than it reads.

### 6.4 Baseline calibration (report A1)

Not re-run as a campaign. Indirect evidence from this audit: the baselines of Section 4 (280
distinct regression-range configurations, 140 per version, each simulated again for every mutant
row) and the 60 baselines of the constructed traces: 0 specification violations under both latency
settings, 0 rejections by the real classes, one item compared in each. The statement "no RTL-versus-documentation discrepancy was found in this scenario"
stands, with the limits of 6.3.

## 7. Prior-art comparison

1. The record (`docs/PRIOR_ART_VERIFIED.md`, Section 3.6) contains one sentence of the paper on
   the PATTGEN scoreboard: "The PATTGEN scoreboard compares only the serialized data bits and
   checks neither the clock divider's timing nor the idle output levels." The two blind spots are
   the clock divider's timing and the idle output levels. The paper studies `earlgrey_1.0.0` only.
2. Both are confirmed for earlgrey on the real classes: divider timing by E1 (`pcl_period`: 100 of
   100 fresh traces accepted with the full item compared; 77 and 94 of 100 counted escapes); idle
   levels by E4, E3 and E7 (`pda_idle_inv` 100 of 100; `pda_after_dis` 74 and 100 of 100;
   constructed traces of Section 2.1).
3. "Found unguided" is not accurate as written.
   * The record with the paper's sentence was in the repository before the experiment, and the
     report itself lists "the candidates named in the assignment" (Section 3.3.3, last table):
     "`pcl` period unchecked (no block-level sequence sets `chk_prediv`)", "idle levels and
     off-edge `pda` unchecked", "done timing unchecked", "nothing checked when done is never read",
     "bits after the expected length ignored". The classes and the mutants were written with these
     candidates in hand.
   * The partition was designed with a CLK group and an IDLE group and with one state per phase of
     the monitor (Section 3.2, item 1). A cover per cell is a question about each named region.
   * What is accurate: the free-pin query names no blind spot. Its condition is "accepted, compared,
     and the documentation oracle reports a violation", the oracle was derived from the
     documentation alone, and the solver reaches the cells CLK_* and IDLE_* without any constraint
     that points to them. The justified wording is "both stated blind spots are reproduced by a
     query that does not encode them; the classification and the mutants were informed by
     candidates named beforehand".
4. "Classes beyond the stated blind spots" (report 3.5, second table) after this audit:
   * E2 (off-edge `pda`) and E3 (activity after the expected bit count): beyond the sentence, and
     confirmed. E2 is the same mechanism as the idle-level blind spot (K1), so "beyond" holds for
     the behaviour, not for the mechanism.
   * E5 (done timing): beyond the sentence, confirmed with qualification.
   * E6: not an escape (Section 2.1).
   * E7: partly the idle-level blind spot itself (levels after completion and after disable).
   * E8: beyond the sentence; not realised.
   * F1 and the guarantees: outside the paper's subject; F1 is an upstream-documented limitation.
   Whether any of these is absent from the paper's 16 candidates cannot be decided from the
   record; the report says so and that restraint is correct.
5. The paper's "compares only the serialized data bits" is consistent with K1 and with the
   controls (`cc_*`, `ctl_bit_order`, `ctl_short`).

## 8. What survives, as claims a paper may make

Each claim is for the unmodified `pattgen_monitor` and `pattgen_scoreboard` classes in the reduced
replay environment (TL-UL agent, sequences and `cip_base_scoreboard` stubbed), one pattern on
channel 0, both pinned versions unless stated. None is established in the dvsim bench.

1. Baseline: in 280 regression-range configurations and 60 further configurations of this audit
   the unmodified RTL of both versions shows no violation of the documentation oracle and is
   accepted with one item compared; the report's 1200 calibration configurations show no
   violation (stored).
2. The pre-divider check of the monitor (`mon_pcl`) is dead code: `chk_prediv` is set by no
   block-level file. A design whose `pcl` half period is one cycle too long is accepted in 100 of
   100 regression-range configurations per version, with the complete pattern compared; in 77 %
   (93 to 94 % with the bounded-latency reading) the trace is a violation of the documentation under
   every admitted reading.
3. A design that sends the pattern one time too often is accepted in 100 of 100 configurations
   (documentation violation in 72 to 81 %, 91 to 98 % with the bounded-latency reading).
4. The pins are read only at the selected `pcl` edge. Consequences confirmed on the real classes:
   a `pda` glitch between two edges; a `pda` level other than the inactive level before the enable
   (100 of 100 for a design with the inverted level), after completion and after the disable.
   These are one mechanism.
5. The time of the done interrupt is not checked: a design that raises it at the start of the last
   bit slot, before the last sampling edge, is accepted in about three quarters of the
   configurations (76 and 74 of 100); in the remainder the sequence's disable truncates the pattern
   and `check_phase` reports the unmatched expectation.
6. A complete, correct pattern that begins before the enable is accepted (constructed traces; no
   design fault realised).
7. Five mechanisms (Section 3.1), not eight classes; no completeness of the list.
8. The checker rejects the unmodified RTL when `INACTIVE_LEVEL_PCL` = 1 and `POLARITY` = 0 (both
   versions), and in master when `INACTIVE_LEVEL_PCL` = 1, `POLARITY` = 1 and the agent
   configuration is updated two or more lines after the `CTRL` write returns. The cause is the
   monitor, which has no enable input. Upstream marks the inactive-level feature as unsupported by
   the scoreboard (`TODO(#23219)`) and disables scoreboard and monitor in the one test that uses
   it; the false alarms are not reachable by the regression and are not new defects.
9. The bounded statements of Section 5.3, in that wording.
10. Both blind spots that the prior art states for PATTGEN are reproduced on the real classes by a
    query that does not encode them, with acceptance rates per design fault, which the prior art
    does not give.

Claims a paper may not make from E06: that eight escape classes were found; that the enumeration
is closed in any sense; that the classes were found unguided; that the measured rates are
regression escape rates (the regression sends 10 to 30 patterns per test over two channels);
that E6 is an escape; that `pda_half` realises E2 independently of a simulator race; that the
guarantees cover the regression range.

## 9. Required corrections

### 9.1 `docs/RESULTS_E06.md`

1. Section 3.3.3, class E6, and Section 3.5, row 4: remove E6 from the escape classes; state it as
   a property of the scoreboard (no end-of-test check that a started pattern was compared) and
   move the timeout argument of open item 7 next to it.
2. Section 3.3.2, item 6, and every summary that repeats it: replace "closure by exclusion" by the
   statement that `c_esc_rest` restates the unreached cell covers of the same stage; list the
   cells that are empty by construction (Section 3.2, item 3 of this audit).
3. Section 3.3.3: state that the classes E1, E2, E3, E4, E7 are the monitor-state axis of the
   partition; add the mechanism table (five mechanisms); merge E2 with E4 and E8 with E1, or mark
   them as one mechanism each; split E7 into its `pda` part (K1) and its `pcl` part (K4, last
   pattern only).
4. Section 3.3.3, "Every class was found by the cover statements without guidance", and Section
   3.5, column "Found unguided": replace by the wording of Section 7, item 3 of this audit.
5. Section 3.3.3, "every mutant below produces its escape in regression-range configurations with
   the regression's register sequence": replace "with the regression's register sequence" by "in a
   single-pattern trace on channel 0"; add the multi-pattern analysis for `pcl_idle_end` and
   `pcl_idle_polarity` and the end-of-test watchdog (`M:113-119`) as open items.
6. Section 3.4: flag every `pda_half` escape as race-dependent, or replace the mutant by one whose
   `pda` deviation does not end on a sampling-edge line; correct "Each mutant is one textual
   substitution" (`pda_after_dis`: two substitutions and a state flop; `done_early`: six added
   lines); add the plausibility assessment; state that the escape columns are bounded by the
   oracle's admissibility, the real classes accepting 100 % for five of the mutants.
7. Section 3.4, item 3: "0 with the update on line 14" holds for the default setting; state the
   `LAT_OPEN = 0` figure.
8. Section 3.2.2 and 3.2.3: state that the excluded regions contain accepted traces (all-zero
   pattern in the F1 region); reword "outside F1 and F2" as configuration regions; state that F1
   and F2 concern the first pattern after reset and that "two classes" is a lower bound; note the
   master sequence defect `mV:172-173` and that `INACTIVE_LEVEL_PDA` = 1 is not produced by the
   master sequences.
9. Section 3.5, row 7: "bounded guarantee inside the regression range" to "inside the corner
   `PREDIV` <= 1, `LEN` <= 3, `REPS` <= 1 of the regression range".
10. Section 3.1, A4: add the decision of Section 6.1, item 4 of this audit and the zero margin at
    `en_at` = 13; add the finding of Section 6.3 and its effect on `pda_idle_inv` and on G5.
11. Section 3.3.3, class E5: cite the sentence that makes the violation independent of
    `DONE_EARLY` (the interrupt precedes the last sampling edge), with the measured lines.
12. Section 5: add as open items the second pattern on a channel (state carried by the monitor),
    and the reachability statement for the scoreboard-disabled tests (`pattgen_common_vseq`
    also runs with `+en_scb=0`).

### 9.2 `spec_pattgen/` (described, not applied)

1. REQ-08, latency interval: a pin that has not yet made its single settling change before `E`
   should be allowed to make it inside `[E, S)`, or the settling allowance should be tied to the
   distance from the last configuration write if the interface is extended to carry it. As
   written, the oracle condemns the unmodified RTL for a timing below the bus minimum and passes it
   with zero margin at the bus minimum.
2. REQ-08, before `E`: with the inactive-level fields of the trace's configuration equal to their
   reset value there is no settling to wait for; a pin at a level outside its set should then be a
   specification violation from line 0 (or from a stated settle line), not a silent default. As
   written, a pin stuck at the wrong level from reset to the enable is not a violation.
3. REQ-13: state in `requirements.md` that the forced part is "not before the last sampling edge
   of the last bit" (IF, RG, HJ) and that `DONE_EARLY` = 1 is a tolerance without a sentence; keep
   the class label R for the tolerance only.
4. REQ-06, earlgrey: record that the count rests on reading "repetitions" as transmissions (HJ
   *"a specified number of times"*, PG *"ranges from 1-1024"*), class R, not F.
5. Revision 2 remains without an independent audit; items 1 and 2 were found by execution in this
   audit and are not a substitute for one.
