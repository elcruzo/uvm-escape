# AUDIT_01: independent examination of the SPI Host checker ports

Date: 2026-11-24. Examiner: independent. Subject: `checker_models/spi_host/`
(`spi_host_checker_master.sv`, `spi_host_checker_eg.sv`, `spi_host_checker_model.py`,
`FIDELITY.md`, `xcheck/`). Companion audit of the replay engine:
`harness/replay_spi_host/AUDIT_01.md` (build integrity, patch, stubs, start-up, SETTLED.md, races,
candidate findings). Nothing under `spec_spi_host/` was read. No file of this deliverable was modified (one side effect
on the replay deliverable is disclosed in its audit, header). No git command was run. Scratch: `build/audit_spi/` (files `xa_*`).

Citation keys: `mS`, `eS` = `dv/env/spi_host_scoreboard.sv` (master, earlgrey); `M` =
`spi_agent/spi_monitor.sv`; `A` = `spi_agent/spi_agent_cfg.sv`; `B/` =
`third_party/opentitan/hw/dv/sv/`; `PY` = `spi_host_checker_model.py`.

## 1. Verdict

**Fit with listed corrections** for use in formal search (Section 9).

1. On every trace examined that raises neither `cfg_oob` nor `scn_oob`, the Python port and the
   original classes (replay engine) gave the same verdict and the same line of the first report:
   80 of 80 hand-made scenarios and 886 of 886 fresh random traces without a flag (608
   in-scenario, 278 race-flagged). No disagreement of verdict was found on flagged traces either
   (374 of 374).
2. The corrections concern what the flags do not cover (stall columns, RXDATA read count), one
   seed-dependent failure of the authors' SV-versus-Python cross-check caused by its generator,
   and two counters. None changes `chk_err` on an in-scenario trace.
3. Limit of this audit: the scenario and differential tests of Sections 3 and 4 ran the Python
   port. The SystemVerilog ports were exercised only through the authors' `xcheck.py`
   (Section 6) and through `yosys prep`.

## 2. Rules written down from the original source before any run

### 2.1 Item formation (monitor, both versions; the versions differ in the base class only)

| # | Rule | Lines |
|---|---|---|
| I1 | One `plain_item` per assertion of CSB; it is published at the falling edge, before any sample. | `M`:50-62 |
| I2 | For `CPHA` = 1 the first leading edge after the fork is consumed; then every sampling edge (rising for `CPOL` = `CPHA`, falling otherwise) pushes `sio[3:0]`. | `M`:126-135; `A`:111-130 |
| I3 | Sampling stops when `csb[active]` = 1 (`disable fork`). Samples stay in the item. | `M`:74-99 |
| I4 | The scoreboard holds the handle of the newest item; an older item with samples left is dropped without report. | `mS`:199-205; `eS`:86-92 |
| I5 | The generic thread (`collect_curr_trans`) runs in parallel. Its checks: `sio` not X (`M`:176-178), queue sizes (`M`:231-232), `host_bit_dir` = 0 once a Dual or Quad opcode has been decoded (`M`:192-193, 201-202; `decode_commands` = 1, `num_bytes_per_trans_in_mon` = 1). None can fire in a 2-state run with `host_bit_dir` = 0. | `M`:138-266; `mV`:495; `spi_host_env_cfg.sv`:72 |

### 2.2 Comparison (both versions)

| # | Rule | Lines |
|---|---|---|
| C1 | TXDATA write: bytes with `a_mask[i]` set appended, byte 0 first; only the eight masks of `is_valid_mask`. | `mS`:505-528; `eS`:265-288 |
| C2 | COMMAND write: the segment is cloned to `write_segment_q`; a new empty segment follows. | `mS`:656-684; `eS`:413-438 |
| C3 | Per byte: `wait (&csb == 0)`; one sampling edge of SCK (CSB is not re-tested); wait for 8 samples; pop 8; `sio[0]` MSB first is the host byte, `sio[1]` the device byte. | `mS`:315-329, 265-288; `eS`:203-210 |
| C4 | TX mismatch is `uvm_fatal`. Bidir bytes go to `rx_data_q` (`push_front`); zero padding to a multiple of 4. | `mS`:333-357; `eS`:214-238 |
| C5 | RXDATA read: `rx_data_q` empty is fatal; four `pop_back` compared with bits 7:0 first; a pop from an empty queue yields 0. | `mS`:215-233, 554-571; `eS`:102-120 |
| C6 | End of test: `in_tx_seg_cnt != checked_tx_seg_cnt` fatal; queues non-empty error; `rx_data_q` non-empty fatal. | `mS`:817-831; `eS`:575-589 |

### 2.3 Timing checks (master only; earlgrey has none, `eS`:69-80)

| # | Rule | Lines |
|---|---|---|
| T1 | Idle: after each rising edge of CSB (when the thread is not inside a window) `2 (csnidle+1)` samples of CSB at multiples of `H/2`, `H = (clkdiv+1) T_PS`; CSB low is `uvm_error`. | `mS`:109-129 |
| T2 | Lead: `start_time` at the falling edge; `end_time` a quarter period after the first non-sampling edge; both `$time`. `(end - start) / H` > `csnlead+1` is fatal; `end <= start` is fatal. `end_time` survives from the previous assertion, so an assertion of CSB that ends before that edge is fatal (`mS`:183). | `mS`:144-185, 190-195 |
| T3 | Trail: forked at the last sampling edge of each segment. Thread 1: `num_times = (csntrail+2)(clkdiv+1)+1` iterations of backdoor STATUS read, test of CSB, `wait_clks(1)`; then `H/2`; CSB low is fatal. `stall_flag` is set by one stalled iteration and never cleared, after which the loop cannot end by count. Thread 2: two edges of SCK are fatal. Thread 3: CSB high ends the fork. | `mS`:388-466 |

Predicted consequences recorded before running: no minimum lead, no minimum trail, no SCK period
check, no check of the SCK idle level, no data check away from sampling edges in either version;
master rejects a trail one line too long, an idle time one line too short, two SCK edges after the
last sample, and an assertion of CSB without SCK.

## 3. Scenario table

Traces: recordings of the unmodified RTL (`rtl_harness/spi_host/run_rtl.py`; `csnlead` = 1,
`csntrail` = 1, `csnidle` = 2, `clkdiv` = 0, `LEN` = 3), changed by the examiner's own editing
functions (`build/audit_spi/xa_lib.py`, `xa_scen.py`); files
`build/audit_spi/xa_scen_<version>_<name>.txt`. Rows 9 to 24 were run for `CPHA` = 0 and
`CPHA` = 1 (`CPOL` = 0); the line numbers are those of `CPHA` = 0, with `CPHA` = 1 in parentheses.
40 scenarios per version. "P/R" = Python port / replay. `s` = line of the last sampling edge.

| # | Scenario | Predicted from the source | master P/R | earlgrey P/R |
|---|---|---|---|---|
| 1-4 | TxOnly, RTL, modes 00, 01, 10, 11 | ACCEPT, 4 bytes | A/A, n = 4 | A/A, n = 4 |
| 5-8 | Bidir with device data, RTL, four modes | ACCEPT, 8 bytes | A/A, n = 8 | A/A, n = 8 |
| 9 | TX bit 13 flipped | REJECT, fatal at the 16th sample (`mS`:336-338, `eS`:217-219) | R/R :338 @42 (43) | R/R :219 @42 (43) |
| 10 | RX bit 13 flipped | REJECT at the RXDATA read (`mS`:226-228, `eS`:113-115) | R/R :228 @92 (93) | R/R :115 @92 (93) |
| 11 | lead shortened by one line | ACCEPT both (T2 quotient 0) | A/A | A/A |
| 12 | lead lengthened by three lines | ACCEPT both | A/A | A/A |
| 13 | trail shortened by one line | ACCEPT both (T3 thread 3) | A/A | A/A |
| 14 | trail lengthened by one line | master REJECT `mS`:446 at `s`+3; earlgrey ACCEPT | R/R :447 @77 (78) | A/A |
| 15 | row 14 with `st_txstall` = 1 on line `s`+1 | ACCEPT both (sticky `stall_flag`) | A/A | A/A |
| 16 | RXDATA read on line `s` (lag 0) | ACCEPT (pin threads before the TL item); O5 | A/A, `scn_oob` O5 | A/A, O5 |
| 17 | RXDATA read on line `s`-1 | REJECT: fourth pop of an empty queue is 0 | R/R :228 @73 (74), O5 | R/R :115 @73 (74), O5 |
| 18 | RXDATA read 150 lines later | ACCEPT | A/A | A/A |
| 19 | one extra clocked bit | master REJECT `mS`:458 at `s`+2; earlgrey ACCEPT, 1 sample ignored | R/R :458 @76 (77), ign 1 | A/A, ign 1 |
| 20 | last clock removed (31 samples) | examiner predicted the segment count at end of test; **wrong**: the RXDATA read of the trace arrives first and compares 3 bytes plus an empty pop | R/R :228 @90 (91), ign 7 | R/R :115 @90 (91), ign 7 |
| 21 | three-line assertion of CSB without SCK, after the transaction | master REJECT `mS`:183 at its rising edge; earlgrey ACCEPT | R/R :183 @92 (93) | A/A |
| 22 | TXDATA event moved to trace line 0 | ACCEPT, 8 bytes | A/A, n = 8, no flag | A/A, n = 8, no flag |
| 23 | two commands back to back (RTL; second TXDATA during the first transaction) | ACCEPT, 16 bytes | A/A, n = 16 | A/A, n = 16 |
| 24 | row 23, idle shortened by one line | master REJECT `mS`:123-125 (`uvm_error`); earlgrey ACCEPT | R/R :125 @79 (80) | A/A |

Results.

1. Verdict and first-report line: port = replay in 40 of 40 scenarios per version. Port = examiner's
   prediction in 38 of 40; the two exceptions are row 20 (both `CPHA`), an error of the prediction.
2. Line 0 (the PATTGEN audit found an event on line 0 ignored): the port processes it; row 22.
3. `n_compared` differs between port and replay in rows 10, 17, 20: port 6, 7, 7; replay 10, 11,
   11. The port is right (it counts *k*+1 bytes for a mismatch at byte *k*, as the loop at
   `mS`:221-233 executes); the replay counter is an artefact (replay audit, correction R1).
4. Row 15 confirms the consequence of `mS`:397, 413-431: one line with a stall bit removes the
   trail bound. The port models it (`PY`:331-345, 451-459).
5. Additional boundary set (`xa_tps.py`, master, 32 traces: `clkdiv` in {0, 1}, `CPHA` in {0, 1},
   `csn*` in {0, 3}; RTL, trail +1, idle -1, idle +1): port = replay in 32 of 32, verdict and line.

## 4. Fresh randomised differential

Generator: `build/audit_spi/xa_diff.py` (examiner's). Base: RTL recordings with random
configuration inside the slice (`csn*` 0..3, `clkdiv` 0..1, one or two commands, `LEN` in
{0, 1, 3}, TxOnly or Bidir, device data, gaps). Mutations: line duplicated or deleted, SCK or CSB
flipped on a line, `sd_o[0]`/`sd_i[0]` or `sd_i[1]` flipped, stall bit, event moved, extra clock;
"heavy" runs add event dropped or added (including out-of-slice COMMAND fields), early `eot`,
changes of line 0, and 1 to 4 mutations per trace. Seeds 911001 to 911004 (authors: 20261124).
Categories by the port's own flags.

| Version | Runs (seed) | Traces | in-scenario | race-flagged | oob |
|---|---|---|---|---|---|
| master | 911001, 911003 (heavy) | 630 | 311 agree of 311 | 142 of 142 | 177 of 177 |
| earlgrey | 911002, 911004 (heavy) | 630 | 297 of 297 | 136 of 136 | 197 of 197 |

1. "Agree" = same verdict. The line of the first report also agrees in all but one trace
   (master, oob with B5, O2, O3: port line 82, replay line 52; a `LEN` > 3 command, which the port
   does not queue).
2. Replay verdicts over the unflagged traces: master 213 REJECT of 453, earlgrey 171 REJECT of 433;
   the agreement is not an agreement on ACCEPT only.
3. Counters: `n_compared` differs on 132 traces; in 131 the replay had an RX report (same artefact
   as Section 3 item 3), the other is an oob trace. `n_ignored` differs on 2 oob traces.
4. The authors report 24 disagreements, all on `scn_oob` traces. The examiner's generator
   produced none of verdict; the reduced re-run of the authors' `replay_diff.py` (Section 6)
   produced 7, all with O2, B3 or B5.

## 5. Flags and abstractions

### 5.1 Abstractions of FIDELITY.md

| Abstraction | Finding |
|---|---|
| A1, threads as per-line phases (pin, clock, delay, end) | Sound for traces without `race_id`. The order pin phase before clock phase follows from IEEE 1800-2017 14.13 (clocking event in the Observed region); observed in the examiner's instrumented build: iterations 0 and 1 of `check_csaat` carry the same time stamp (replay audit, Section 6). The delay phase after the clock phase is sound because every `#` delay of T1 to T3 ends strictly inside a line or on the edge that ends it, before the nonblocking updates of that edge. |
| Idle and trail windows as line ranges | Idle: lines *r*+1 .. *r*+(`csnidle`+1)(`clkdiv`+1)-1 must have CSB high. Trail: CSB must be high on a line <= *s*+(`csntrail`+2)(`clkdiv`+1). Re-derived by hand from `mS`:117-126, 389-445 and confirmed at the boundary for both `CLKDIV` values (Section 3 item 5): the unmodified RTL sits exactly on both bounds; one line less idle or one line more trail is rejected. |
| `T_PS` not read | Sound for the five clock periods of the bench (10000, 20000, 20833, 40000, 41666 ps; `B/dv_lib/dv_base_env_cfg.sv` constraint). By hand: `H/2` with integer division is at most 1 ps short of a multiple of half a clock period, and at most 16 ps accumulate over the 32 samples of `csnidle` = 15. By execution: the 32 boundary traces give the same verdict and report line for all five periods (`xa_tps.py`, replay option `--clk-period-ps`). |
| Lead comparison removed (`INTENDED[0]` = 0) | Sound if `$time` is in ns in the bench: quotient 0 below 1000 (`clkdiv`+1) lines; B4 bounds the trace. Observed in the instrumented build: `start=407 end=442 half=10000 q=0`. Dependency on the bench timescale: replay audit, Section 7. The order test `mS`:182-183 is kept and was exercised (row 21). |
| `INTENDED` parameter | Default 0 is the checker as it behaves. Not used by any run of this audit except through the authors' `xcheck.py` instances 2 and 6. A formal run must state the value; a result with `INTENDED` != 0 is not a statement about the real classes. |
| A6, segment tally as `tx_state != TX_IDLE` | Sound: `mS`:312 and :371 are the only writers without a software reset. |
| A7, one `check_csaat` fork | Sound in the slice: a second fork needs 8 further sampling edges with CSB low, and thread 2 reports at the second edge. |
| A10, `chk_err` covers the scoreboard only | Sound for 2-state traces: rule I5; `spi_if.sv`:72-75 cannot fire with one chip-select. 0 agent, interface, SVA or `tb.sv` reports in all replay runs of this audit. |

### 5.2 Flag conditions

| Flag | Finding |
|---|---|
| B1-B5 | As documented. B1 in the Python port compares the header value without masking: a negative `clkdiv` raises no flag (Section 6, correction P3). |
| O2, O3, O4, O5, N2, N3, N4 | Read against `INTERFACE.md` Section 6 and `INTERFACE_CHECKER.md` 4.2; exercised by the heavy runs (374 flagged traces, verdicts equal). N4 (16 lines) covers the longest pending window of the bounds: trail 11 lines, idle 8 lines. |
| R1-R4 | Raised with `REG_ONLY` = 1 only. Confirmed on three traces (`xa_unfl.py`). |
| Events on line 0 | No flag; modelled; row 22. |

### 5.3 Stimulus outside the modelled scenario that raises no flag

Found (not in the list of FIDELITY.md 6.3):

| # | Stimulus | Port and replay | Why it is outside the scenario |
|---|---|---|---|
| F1 | Bidir command whose RXDATA read is absent from the trace (`xa_unfl_<v>_missing_read.txt`) | REJECT, `mS`:830 / `eS`:588 at end of test; no flag | `INTERFACE.md` 1.4: the environment reads once per available word. The authors' own classes `dir:read_missing` and `dir:read_extra` are counted "in". |
| F2 | `st_txstall` = 1 on one line after the last sampling edge, trail lengthened by 4 lines (`xa_unfl_<v>_trail_long4_stall1.txt`) | master ACCEPT; no flag with `REG_ONLY` = 0 | The unmodified RTL never sets a stall bit in the slice (SETTLED.md Q8: 0 of 104 and 0 of 24; reproduced). The column is a free input of the port. |

F1 lets a search without the RTL in the loop fabricate `chk_err && !spec_viol`; F2 lets it
fabricate `spec_viol && !chk_err` on master for any trail violation. Known and documented, not
repeated here: U1 to U9 of FIDELITY.md 6.3 (second reset, preamble register rewritten, wiring
W1 to W4, X/Z, device assumption, race lines).

## 6. Reproduction of the authors' evidence

| Item | Command (reduced) | Result |
|---|---|---|
| `yosys prep` | `read_verilog -sv`; `prep -top` on each file | both pass, 0 warnings; 858 cells (master), 734 (earlgrey) |
| SV versus Python | `xcheck.py --n 4000 --seed 5150` | 3999 of 4000 traces agree in all 8 instances; **1 trace disagrees in all 8** (chunk seed 5152, index 632, class `wide`) |
| Port versus replay | `replay_diff.py --n-rtl 12 --mut-per-rtl 4 --n-syn 30 --mut-per-syn 3 --n-dir 3 --limit-validation 20 --seed 8181` | master 588 traces: in 425 of 425, race 95 of 95, oob 65 of 68; earlgrey 587: in 428 of 428, race 98 of 98, oob 57 of 61. The 7 disagreements carry O2, B3 or B5. |

The disagreeing `xcheck` trace has `clkdiv = -14`. `xcheck/gen.py`:381 computes `1 - cfg[k]` on
a configuration whose `clkdiv` was already widened to 15. The SV port reads the 16-bit value
0xfff2 and raises B1 on line 0; the Python port compares -14 > 1 and raises nothing. It is a
defect of the generator and a missing range check in the Python port, not a difference of
checker logic on a representable input. `RESULTS_xcheck.txt` (24000 traces, 0 disagreements) is
correct for its seed and does not hold for every seed.

## 7. Same-time-step races

The assessment of R1 to R5 of FIDELITY.md 3.5 is in the replay audit, Section 8. Summary for the
ports: R1, R2, R3 and R5 are races under IEEE 1800-2017, and another legal resolution changes
verdicts; R4 is not a race (the fatal at `mS`:183 follows for every order). `race_id` is not part
of `scn_oob`; a formal run that does not assume `race_id == 0` produces witnesses whose replay
verdict holds for this engine only.

## 8. Not done

1. The SV ports were not driven with the scenario or differential traces (Section 1 item 3).
2. No formal run was made.
3. `INTENDED` != 0 and `EN_SCB` = 0 were not examined beyond the authors' cross-check.

## 9. Corrections

| # | Severity | Correction |
|---|---|---|
| P1 | medium | Stall columns (F2). Raise R4 without `REG_ONLY`, or make the harness assume both stall bits 0, for every query that can involve the trail check. Until then a master witness of `spec_viol && !chk_err` with a stall bit set is not a finding. |
| P2 | medium | RXDATA read count (F1). Add to FIDELITY.md 6.3; in a search without the RTL constrain the reads (one per Bidir command, after its last sampling edge) or discard `chk_err` witnesses whose only report is `mS`:220, :830 / `eS`:107, :588. |
| P3 | low | `xcheck/gen.py`:381 can emit a negative `clkdiv`; the Python port does not reject or mask header values outside the port widths. Fix both and re-run `xcheck.py` with more than one seed; amend the statement of full agreement in FIDELITY.md 10.1. |
| P4 | low | `n_compared`, `n_ignored`, `item_valid` after a `uvm_error` (`mS`:123) continue in the port; the bench ends there (`max_quit_count` = 1, `B/dv_lib/dv_base_test.sv`:14, 115-116). `INTERFACE_CHECKER.md` Section 2 ("the port freezes its other outputs") is stated for fatal errors only; state the `uvm_error` case there or freeze. `chk_err` is unaffected. |
| P5 | low | FIDELITY.md 3.5: R4 is determined by the standard; move it out of the race table. State that `race_id == 0` is a required assumption of a formal run, not an option, for any witness that is to be reported. |
| P6 | information | The vacuity of the lead check depends on the bench time unit, which no file of the working tree states (replay audit, Section 7). Keep `INTENDED[0]` = 0 and carry the dependency with every lead-related finding. |
