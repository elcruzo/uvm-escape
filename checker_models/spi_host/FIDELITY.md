# SPI Host checker ports: fidelity notes

Date: 2026-11-24. Scope: scenario v1 of `harness/spi_host/SCENARIO.md` (one or two single-segment
Standard-mode commands, one chip-select), both pinned versions. Status: revision 2, after the
independent audit `AUDIT_01.md` (verdict: fit with listed corrections); changes in Section 13. Nothing under `spec_spi_host/` was
read. No file outside `checker_models/spi_host/` was written, except generated files under `build/`:
`build/spi_host_xcheck/` (binary of `xcheck_tb.sv`) and `build/spi_host_replay_master_ps/` (the
replay engine's own control build with a 1 ps time unit, built through `replay.build`; 35 MB, may be
deleted).

**Access.** Derived from DV code. The oracle author must not read this directory.

## 1. Scope, files and sources

### 1.1 Files

| File | Content |
|---|---|
| `spi_host_checker_master.sv` | Synthesizable port of the master checker: monitor, `compare_tx_trans`, `compare_rx_trans`, `check_csn_idle`, `check_csn_lead`, `check_csaat`, `check_phase`. |
| `spi_host_checker_eg.sv` | Synthesizable port of the earlgrey checker: monitor, `compare_tx_trans`, `compare_rx_trans`, `check_phase`. No timing check exists in the original (`eS`:69-80). |
| `spi_host_checker_model.py` | Python port of both versions on the canonical trace (`tools/spi_host_trace.py`); standard library only. `run()` returns `(rejected, items, log)` with the counters of the replay JSON as attributes. |
| `xcheck/gen.py` | Stimulus: RTL-like waveforms, 18 mutation classes, random lines. |
| `xcheck/xcheck.py`, `xcheck/xcheck_tb.sv` | SV ports against the Python port (Section 10.1). |
| `xcheck/replay_diff.py` | Python port against the real UVM classes through `harness/replay_spi_host/batch.py` (Section 10.2). |
| `xcheck/engine_probes.py` | Directed probes of same-time-step behaviour of the replay engine (Sections 3.5, 3.6). |
| `xcheck/flag_check.py` | Scenario flags against the trace analysis of the replay engine (Section 10.5). |
| `xcheck/RESULTS_xcheck.txt`, `xcheck/RESULTS_replay_diff.txt`, `xcheck/RESULTS_engine_probes.txt`, `xcheck/RESULTS_flag_check.txt` | Unedited output of the four programs, each followed by a line `exit <status>` added by the shell. |

### 1.2 Sources and citation keys

Files under `artifacts/opentitan_spi_host/<version>/`; master = d19cc6e4, earlgrey = 5f6c2406.

| Key | File |
|---|---|
| `mS`, `eS` | `dv/env/spi_host_scoreboard.sv` (master 833 lines, earlgrey 591 lines) |
| `M` | `spi_agent/spi_monitor.sv` (line numbers common to both versions) |
| `A` | `spi_agent/spi_agent_cfg.sv` (`wait_sck_edge` at 111-134 in both versions) |
| `I` | `spi_agent/spi_if.sv` |
| `mP`, `eP` | `dv/env/spi_host_env_pkg.sv` |
| `mE`, `eE` | `dv/env/spi_host_env.sv`; `mC`, `eC` = `dv/env/spi_host_env_cfg.sv` |
| `mV`, `eV` | `dv/env/seq_lib/spi_host_base_vseq.sv` |
| `mT`, `eT` | `dv/tb.sv` |
| `mA`, `eA` | `dv/sva/spi_host_data_stable_sva.sv` |
| `mG`, `eG` | `dv/env/spi_segment_item.sv` |
| `B/` | `third_party/opentitan/hw/dv/sv/` (master working tree, read only) |
| `RTB` | `harness/replay_spi_host/common/replay_tb.sv` |
| `RES` | `harness/replay_spi_host/validation/RESULTS.txt` (line numbers of the file) |

### 1.3 Evidence labels

| Label | Meaning in this file |
|---|---|
| verified | Reproduced by a command of Section 10, or by the cited line of `RES` / `SETTLED.md`. |
| reading | Derived from the cited source lines; not executed. |
| HYPOTHESIS | Conjecture about the bench; the deciding test is named. |

A statement about what the real checker accepts or rejects is "verified" only for the replay
engine (Verilator 5.050, 2-state, Accellera UVM 1800.2-2020). The bench runs on other simulators.

## 2. Sampling convention

1. Trace line *i* holds the values during core-clock cycle *i* (`INTERFACE.md` Section 4). Every
   `always_ff` of the SV ports fires on the clock edge that ends line *i*; all outputs are
   combinational values "after processing line *i*". The Python port's `step()` returns the same
   values.
2. Line 0 is the first cycle with `rst_n` = 1. Before line 0 the pins are `sck` = 0, `csb` = 1
   (`RTB`:91-93; reset values of `sck_q`, `csb_q`). A pin that differs on line 0 has an edge on
   line 0, and every event on line 0 is processed. This is the correction D1 of
   `checker_models/pattgen/AUDIT_01.md`, applied from the start. Verified: classes `line0_event`,
   `line0_sck`, `line0_csb` of Section 10.2.
3. An edge "on line *i*" is a difference between line *i* - 1 and line *i*. At a sampling edge on
   line *i* the monitor reads `sd_i` of line *i* (`SETTLED.md` Q4; verified).
4. Order of processing inside one line (`INTERFACE_CHECKER.md` 1.3; `SETTLED.md` Q3, Q6):

   | Phase | Simulation region | Threads |
   |---|---|---|
   | P, pin phase | after the nonblocking update of the pins | monitor (`M`:50, 126-135); `check_csn_lead` (`mS`:145, 155, 190-195); `check_csaat` threads 2 and 3 (`mS`:454, 461); `check_csn_idle` start (`mS`:112); `compare_tx_trans` (`mS`:317, 326, 265) |
   | C, clock phase | clocking-block event of the same edge | `check_csaat` loop (`mS`:428); TL items in the order RXDATA read (D channel), TXDATA write, COMMAND write (`B/tl_agent/tl_monitor.sv`:117-139); `compare_tx_trans` and `compare_rx_trans` woken by the items |
   | D, delay phase | `#` delays that end inside the cycle or on the edge that ends it (before the next pin update) | `check_csn_idle` samples (`mS`:121-122); `check_csn_lead` end (`mS`:162-163); `check_csaat` final check (`mS`:442-445) |
   | E | — | `check_phase` on the `eot` line |

5. The first report of either severity ends the simulation (`uvm_fatal`, and `uvm_error` through
   `max_quit_count` = 1; Section 3.6 item 1). The ports stop at the statement: the remaining phases of
   the line do not run, the checker state and the counters are frozen, `sim_ended` = 1. The
   stimulus trackers behind `scn_oob` / `cfg_oob` keep running (Section 6).

## 3. Time-to-cycle conversions

`T` = `T_PS` (clock period in ps), `H` = (`clkdiv`+1) `T` (`mS`:487), `Q` = `H`/2 (integer,
`mS`:118, 161). A read executed *d* ps after the edge that starts line *j* returns line
*j* + ceil(*d*/`T`) - 1 (`SETTLED.md` Section 3.4, verified). *r* = line of a rising edge of
`csb`, *f* = line of a falling edge, *s* = line on which `compare_tx_trans` extracts the last
byte of a segment (the last sampling edge), *W* = (`csntrail`+2)(`clkdiv`+1).

### 3.1 Table of conversions

| # | Original construct | Real time | Port (lines) | Evidence |
|---|---|---|---|---|
| T1 | `check_csn_idle`: `for (i < 2(csnidle+1)) begin #(quarter_period * 1ps); if (csb === 0) uvm_error` (`mS`:117-126) | sample *k* at *k* `Q` after the rising edge, *k* = 1..2(`csnidle`+1) | `csb` is read on every line *r* .. *r* + (`csnidle`+1)(`clkdiv`+1) - 1; state `idle_rem` counts the remaining lines; a low value sets `err_id[4]` on that line | `SETTLED.md` Q6; `RES`:21-24; class `idle_short_1` (`RES`:1687) |
| T2 | the same loop: the thread does not wait for a new rising edge while it runs (`mS`:109-129) | busy for 2(`csnidle`+1) `Q` | a rising edge on a line of the window is ignored; an edge on the line after the window starts a new window | reading; verified through the `in` traces of Section 10.2 with `flip_csb` mutations |
| T3 | `check_csn_lead`: `start_time = $time` at the falling edge; `wait_start_sck_edge(); #(Q * 1ps); end_time = $time` (`mS`:153-163) | `end_time` = time of the start edge + `Q` | the fork ends in the delay phase of the line *e* of the start edge (ceil(`Q`/`T`) - 1 = 0 for `clkdiv` <= 1); a rising edge of `csb` on a line <= *e* ends the fork first | reading; classes `no_sck`, `truncate`, `P1a` |
| T4 | `(end_time - start_time) / spi_clk_half_period > csnlead + 1` (`mS`:173-174) | `$time` is in ns (`timescale 1ns/1ps`, no time unit in the package), the divisor in ps | quotient = floor(((*e* - *f*) `T` + `Q`) / 1000 / `H`) = 0 for *e* - *f* < 1000 (`clkdiv`+1) lines: **no report within bound B4**. Parameter `INTENDED[0]` computes floor(((*e* - *f*) `T` + `Q`) / `H`) instead: *e* - *f* for `clkdiv` = 0, (*e* - *f* + 1) >> 1 for `clkdiv` = 1 | `SETTLED.md` Q9; `RES`:4-7; control `lead` of Section 10.3. The time unit of the real bench is verified as `timescale: "1ns/1ps"` at both commits (`hw/dv/tools/dvsim/common_sim_cfg.hjson` line 58 at d19cc6e4, line 56 at 5f6c2406; `harness/spi_host/INTERFACE_CHECKER.md`, section "Time unit of the real bench"), so the vacuity holds upstream and not only in the engine. |
| T5 | `check_csaat` loop: `for (i < num_times) begin csr_rd(status, backdoor); ...; wait_clks(1); end` (`mS`:401-432) | iteration 0 in the time step of the fork; the first `wait_clks(1)` returns in the same time step | iteration *n* >= 1 reads `st_txstall`, `st_rxstall` and `csb` of line *s* + *n* - 1; state `ca_rem` = *W* at the fork, decremented on each later line | `SETTLED.md` Q3; `RES`:9-20 |
| T6 | `#(spi_clk_half_period/2 * 1ps); if (csb === csaat) uvm_fatal` (`mS`:442-447) | `Q` after the clock phase of line *s* + *W* | `csb` of line *s* + *W* is read in the delay phase of that line; report line *s* + *W* | `SETTLED.md` Q3 (`RES`:9-20: "REJECT (...:447@*s*+*W*)") |
| T7 | `repeat (2) @(sck); wait (csaat == 0); uvm_fatal` (`mS`:451-458) | — | the second edge of `sck` on a line > *s* with `csb` low reports on that line (`ca_edges`) | classes `extra_byte`, `extra_clocks`, `P3b` |
| T8 | `wait ((&csb) === 1)` (`mS`:461), `join_any`, `disable fork` | — | the first line > *s* with `csb` = 1 ends the fork in the pin phase, before the clock and delay phases of that line | `SETTLED.md` Q3; `P3a` |
| T9 | `cfg.clk_rst_vif.wait_clks(1)` before the `forever` of `check_csn_lead` (`mS`:140) | one clock after `cio_csb_en_o` rises (preamble) | none: complete before line 0 | `SETTLED.md` Q1 |
| T10 | `update_configopts`: `@(csb); wait_clks(1)` (`mS`:477-483) | — | none: `initialise_configopts` = 1 at the single `CONFIGOPTS` write of the preamble, the branch is not taken | reading (Section 7.3) |

### 3.2 Independence of `T_PS`

For `clkdiv` in {0, 1}: `Q` = floor(`T`/2) or `T`. The set of lines read by T1 is
{ceil(*k* `Q`/`T`) - 1 : *k* = 1..2(`csnidle`+1)}. Successive values differ by at most 1 because
`Q` <= `T`, the first is 0, and the last is (`csnidle`+1)(`clkdiv`+1) - 1 for every even `T` >= 2
and every odd `T` >= 5 (for odd `T` and `clkdiv` = 0 the last sample is (`csnidle`+1) ps before
the edge and reads the same line). T3 and T6 read ceil(`Q`/`T`) - 1 = 0 lines later for the same
`T`. T4 is 0 for every `T`. The ports therefore do not read `T_PS`; `oob_id[17]` is raised for a
`T_PS` outside the stated set. Verified for 10000, 20000, 40000, 41666 and 20833 ps on real RTL
traces by the replay validation (`RES`:1755-1762, `TIMING clk_period_ps=*`).

### 3.3 The stall flag

`stall_flag` (`mS`:397) is declared in the forked block, set at `mS`:413 or `mS`:418 and never
cleared. Once set, `i--` (`mS`:430-431) runs in every iteration and the `for` loop cannot end by
count: the final check `mS`:445-447 is never reached. The port: `ca_stall` is set if
`st_txstall | st_rxstall` is 1 on any line *s* .. *s* + *W* - 1 while the fork is alive; then
`ca_t1` = 0 and only threads 2 and 3 remain. Label: reading; verified on the engine by class
`trail+n_stall` (Section 10.2). `spi_ctrl_reg.spien` = 1 in the slice, so `mS`:406-415 and
`mS`:436-440 are not taken.

This is the behaviour of the original code and is kept. Because the unmodified RTL never sets a
stall bit in the slice (`SETTLED.md` Q8) and the status columns are free inputs of the ports, the
sticky output `stall_seen` (a stall bit was 1 on a line up to `eot`; both versions) lets a harness
assume it away or report it. It is not part of `scn_oob`; R4 (`REG_ONLY`) is the flag form. A
master witness of `spec_viol && !chk_err` with `stall_seen` = 1 is not a finding about the trail
check (`AUDIT_01.md` P1); hypothesis P-1 of Section 9.2 states the checker behaviour.

### 3.4 Quantities that are not converted

`$time` values are not stored: `start_time` and `end_time` enter the verdict only through the
comparison `end_time > start_time` (`mS`:172), which is false exactly when thread 1 of the fork
(`mS`:153-156) ends before `end_time` is written (the variable then holds the value of an earlier
iteration, or 0), and through T4.

### 3.5 Same-time-step races, resolved as the replay engine resolves them

IEEE 1800-2017 does not order two processes woken in one time step by different nets; in the
bench the pins reach `spi_if` through separate continuous assignments (`mT`:104, 108, 116-118),
which adds orders the engine does not have. The replay engine marks such traces (`race`). The
ports follow the engine; the sticky output `race_id` marks the lines. Engine behaviour: verified
by `xcheck/engine_probes.py`. Assessment against the standard: `AUDIT_01.md` Section 7 and
`harness/replay_spi_host/AUDIT_01.md` Section 8 (secondhand from the audits).

| # | Situation | Engine and ports | Another legal order | Verdicts of the slice that depend on it | Probe |
|---|---|---|---|---|---|
| R1 | sampling edge of `sck` on the line of the rising edge of `csb` | sampled only if `plain_sampling` is still in the wait it entered at the fork (`cpha` = 0 and no sampling edge since the falling edge); state `mon_first`. HYPOTHESIS about the engine: Verilator resumes waiting processes in the order in which they suspended; `plain_sampling` (`M`:71) suspends before `csb_deassert_thread` (`M`:74) only in its first wait. | the sample is taken, or not, at every such edge | one sample more or less in the item: whether the last byte of a segment completes (TX compare `err_id[0]`, RX bytes and `err_id[1]`, `[2]`, end-of-test tally `err_id[9]`, `[11]`), on master whether `check_csaat` is forked on that line, and `n_ignored`. Affects traces in which `csb` rises on a sampling-edge line (truncated or zero-trail transactions). | P1a, P1b |
| R2 | `sck` edge on the line of the falling edge of `csb` | seen by no thread | monitor, `compare_tx_trans` and `check_csn_lead` see the edge | an extra first sample shifts every bit (TX and RX mismatch, `err_id[0]`, `[1]`) or supplies the missing one; on master the lead start edge moves, which decides `err_id[6]` for a `csb` pulse whose only start edge is on that line. Affects traces with zero lead. | P2 |
| R3 | second `sck` edge after *s* on the line of the rising edge of `csb` (master) | thread 3 of `check_csaat` wins: no report | thread 2 (`mS`:453-458) runs first | ACCEPT or REJECT `err_id[8]` (`mS`:458) for exactly this alignment of an extra clock edge with the end of the transaction | P3a, P3b |
| R5 | `sd_i` changes on the line of a sampling edge | the new value is sampled (`SETTLED.md` Q4: **the answer "the monitor reads `sio` of line *i*" holds for this engine only**) | the old value is sampled | TX compare `err_id[0]` and RX compare `err_id[1]` of every trace in which data is launched on the sampling-edge line (zero set-up time, class `late_launch_half`; H-16) | `late_launch_half` (`RES`:1691) |

**Not a race** (formerly listed as R4): the start edge of `check_csn_lead` on the line of the
rising edge of `csb`. Thread 2 needs a further `#` delay (`mS`:162) and thread 1 ends in the time
step for every order: `mS`:183 follows from the standard. Probe P8.

`race_id[0]` = an `sck` edge on the line of a `csb` edge (R1, R2, R3 and the non-race above);
`race_id[1]` = `sd_i` differs from the previous line on a sampling-edge line with `csb` low on both
lines (R5). **`race_id == 0` is a required assumption of a formal run for every witness that is to
be reported**: a witness with a race line has a verdict for this engine only. The unmodified RTL
exercises none of the four races (104 of 104 recordings per version are `race_free`).

### 3.6 End of the simulation: bench, engine, ports

1. **First report.** The real bench ends at the first `uvm_error` as well as at the first
   `uvm_fatal`: `max_quit_count` = 1 (`B/dv_lib/dv_base_test.sv`:14, 115-116). The only
   `uvm_error` sites of the slice are the idle report `mS`:123 and the end-of-test queue reports.
   Since revision 2 the ports freeze state and counters at the first report of either severity
   (`sim_ended`); the replay engine, after its own correction of 2026-11-24, freezes its counters
   and items at the first checker report as well. Counters after the first report do not exist in
   the bench. For an RX mismatch at byte *k* the ports count *k* + 1 compared bytes, as the loop
   `mS`:221-233 executes; this is the faithful `n_compared` (`AUDIT_01.md` Section 3 item 3).
2. **Phases after a report** do not run (probe P4: an RXDATA read on the line of a TX mismatch is
   not compared; probe P5: after the `check_csaat` report in the delay phase with `clkdiv` = 1 the
   pins of the next line are not sampled).
3. **Engine before its correction.** Under Verilator the thread that executes `uvm_fatal` runs on
   to its next suspension, and the engine's counter then gave 4 + (*k* + 1) for an RX mismatch at
   byte *k*. The Python option `engine_finish=1` reproduces that old counter; it is no longer used
   by any program of `xcheck/`.
4. **End of test.** The engine calls `check_phase` one clock cycle after the `eot` line with the
   pins held. The Python option `hold=1` reproduces it. The SV ports evaluate `check_phase` on the
   `eot` line; the two are equal on every trace without N4.

## 4. Line-by-line mapping

"Port construct" names the state or signal of the SV ports; the Python port uses the same names
without the `_q` suffix.

### 4.1 Monitor, agent configuration, interface (both versions)

| Original | Statement | Port construct |
|---|---|---|
| `M`:49 | `wait (cfg.en_monitor)` | constant 1 (`A`:8); the monitor runs for `EN_SCB` = 0 as well |
| `M`:50-51 | `wait (&cfg.vif.csb === 0); active_csb = get_active_csb()` | `fall` (pin phase); `active_csb` = 0 (`NumCS` = 1; `I`:55-62) |
| `M`:53-54 | `vif.sck_polarity/phase = cfg.sck_polarity/phase[active_csb]` | debug members of the interface; not modelled |
| `M`:57, 62 | new `plain_item`; `plain_sampling_analysis_port.write(plain_item)` | `item_valid` = 1, `n_items` + 1, `sq_cnt` = 0, `plain_null` = 0 |
| `M`:68-98 | fork of `plain_sampling`, `csb_deassert_thread`, `main_mon_thread`; `join_any`; `disable fork` | `mon_active` = 1 from the falling edge to the rising edge of `csb` |
| `M`:128; `A`:119-121 | `wait_sck_edge(LeadingEdge)`: returns at once for `cpha` = 0; posedge for mode 01, negedge for mode 11 | `mon_lead` = `cpha` at the fork; cleared by the edge `leading` = `edge & (pos == ~cpol)` |
| `M`:131; `A`:123, 125-126 | `wait_sck_edge(SamplingEdge)`: posedge for `cpol` = `cpha`, negedge otherwise | `samp` = `edge & (pos == (cpol == cpha))` |
| `M`:132-134 | `if (cfg.enable_plain_sampling) plain_item.plain_data_q.push_back(vif.sio[3:0])` | push of `sd_i[0]`, `sd_i[1]` into `sq_h`, `sq_v` at index `sq_cnt`; `n_ign` + 1; gated by `EN_SCB` (`mE`:37-38, `eE`:33-34) |
| `M`:74-76 | `wait(cfg.vif.csb[active_csb] == 1'b1)` | `rise`: `mon_active` = 0; race R1 |
| `M`:77-95, 137-266 | `collect_curr_trans` (generic mode): per-byte items on `host_analysis_port`, `device_analysis_port`, `req_analysis_port`; checks `M`:176-178, 192-193, 201-202, 233-234 | not modelled: no scoreboard port is connected to these (`mE`:37-41); the checks cannot fire (Section 8.1, C2) |
| `M`:417-423 | `monitor_ready_to_end` | not modelled: replaced by condition N4 |
| `I`:72-75 | `DV_CHECK_LE($countones(~csb), 1)` | not modelled: cannot fire with `NumCS` = 1 (Section 8.1, C3) |

### 4.2 Scoreboard, master (`mS`)

| Original | Statement | Port construct |
|---|---|---|
| `mS`:82 | `wait (cfg.en_scb == 1)` | parameter `EN_SCB`; 0 removes all scoreboard logic |
| `mS`:84-96 | wait for reset release, `!sw_rst`, `&cio_csb_en_o === 1`; fork of the five threads; exit on reset or `event_sw_rst` | threads alive from line 0 (Section 7.2); no reset and no software reset in the slice |
| `mS`:103-130 | `check_csn_idle` | `idle_rem`; conversions T1, T2; `err_id[4]` (`uvm_error`; ends the simulation, Section 3.6) |
| `mS`:114, 147, 363 | `if (cfg.force_spi_fsm_vif.fast_mode == 1)` | constant 0 (set by `spi_host_upper_range_clkdiv_vseq` only) |
| `mS`:133-186 | `check_csn_lead` | `lead_act`, `lead_cnt`; conversions T3, T4, T9; `err_id[6]` (`mS`:183), `err_id[5]` (`mS`:175, `INTENDED[0]` only) |
| `mS`:190-195 | `wait_start_sck_edge`: negedge for `cpol` = `cpha`, posedge otherwise | `start` = `edge & ~samp` |
| `mS`:199-205 | `get_plain_txn`: `plain_data_fifo.get(plain_item)` | the sample queue `sq_*` is the queue of the newest item; samples of the replaced item stay in `n_ign` |
| `mS`:209-237 | `compare_rx_trans` | clock phase of the `rx_rd` line: `rxq_cnt` = 0 gives `err_id[2]` (`mS`:219-220); else four `pop_back`, each compared with `rx_rdata[8k +: 8]`; mismatch `err_id[1]` (`mS`:226-228); a pop of an empty queue returns 0 |
| `mS`:239-295 | `extract_data_for_segment` | `do_byte`: 8 samples popped (1 for direction None, `mS`:248-255); `host_b[7-k]` = bit 0, `dev_b[7-k]` = bit 1 of sample *k* (`mS`:267-277; `host_bit_dir` = 0, `A`:16) |
| `mS`:244-245 | `plain_item == null` fatal | `err_id[12]`; not reachable with `csb` = 1 before line 0 |
| `mS`:310-312 | `wait (write_segment_q.size > 0); pop_front; in_tx_seg_cnt += 1` | segment registers `seg_*` loaded from `wq0_*`; `tx_state` leaves `TX_IDLE` |
| `mS`:317 | `wait(&csb == 0)` | `TX_WCSB`; passes in the same time step when `csb` is low |
| `mS`:319-321 | `get_active_csb`; `DV_CHECK_EQ(active_csb, exp_segment.csid)` | not modelled: both are 0 (Section 8.1, C6); `err_id[3]` stays 0 |
| `mS`:326 | `wait_sck_edge(SamplingEdge, active_csb)` | `TX_WEDGE`: a sampling edge on a later line, not gated by `csb` |
| `mS`:265 | `wait(plain_item.plain_data_q.size >= 8)` | `TX_WQ`; re-evaluated when the item is replaced |
| `mS`:332-343 | TX compare with `exp_segment.spi_data[i]` | `exp_b` = byte `byte_idx` of `seg_data`, 0 beyond `seg_n`; mismatch `err_id[0]` |
| `mS`:347-349 | `rx_data_q.push_front(device_data)` | byte appended to `rxq` |
| `mS`:352-357 | zero padding | `n_pad` = 3 - `seg_len` zero bytes for directions RxOnly and Bidir |
| `mS`:360-369 | `csaat = ...; fork check_csaat(csaat) join_none` | `ca_act` = 1 if `csb` is low on that line |
| `mS`:371 | `checked_tx_seg_cnt += 1` | `tx_state` = `TX_IDLE` (the two counters differ exactly while a segment is taken and not completed) |
| `mS`:388-468 | `check_csaat` | `ca_act`, `ca_rem`, `ca_stall`, `ca_t1`, `ca_edges`; conversions T5 to T8; `err_id[7]` (`mS`:446), `err_id[8]` (`mS`:458) |
| `mS`:472-489 | `update_configopts` | preamble; `curr_spi_configopts` = the configuration inputs, `spi_clk_half_period` = `H` |
| `mS`:505-529 | TXDATA write: `tl_byte = {<< 8{a_data}}`; `is_valid_mask`; bytes with `a_mask[i]` appended | clock phase of the `tx_wr` line: `hw_data`, `hw_n` (first four bytes, count saturating at 4); invalid mask (`mP`:182-183) ignores the write |
| `mS`:538-547, 674 | `commit_exp_txn_at_txfifo_write`, `cfg.tx_stall_check` | constant 0 (`mC`:25) |
| `mS`:552-571 | RXDATA read, D channel: four bytes pushed as one entry of `read_segment_q` | consumed by `compare_rx_trans` in the same time step; no queue in the port |
| `mS`:656-684 | COMMAND write: fields copied, clone pushed, `host_wr_segment` replaced | `wq0_*` / `wq1_*`, `wq_cnt`; `hw_n` = 0 |
| `mS`:607-640, 711-713 | CONTROL and CSID writes | preamble: `spien` = 1, `sw_rst` = 0, `csid` = 0 |
| `mS`:748-801 | STATUS, ERROR_STATUS, INTR_STATE reads | values stored for coverage; not modelled |
| `mS`:817-831 | `check_phase` | `eot` line: `tx_state != TX_IDLE` gives `err_id[9]` (fatal); else `wq_cnt != 0` gives `err_id[10]`, `rxq_cnt != 0` gives `err_id[11]` |

### 4.3 Scoreboard, earlgrey (`eS`)

| Original | Statement | Port construct |
|---|---|---|
| `eS`:69-80 | `run_phase`: fork of `compare_tx_trans`, `compare_rx_trans`, `get_plain_txn`; no `wait (cfg.en_scb)` | the three threads; with `EN_SCB` = 0 they stay blocked because no TL item is processed (`B/cip_lib/cip_base_scoreboard.sv`:187, 212) |
| `eS`:86-91 | `get_plain_txn` | as `mS`:199-205 |
| `eS`:96-124 | `compare_rx_trans` | as master; `err_id[2]` (`eS`:106-107), `err_id[1]` (`eS`:113-115) |
| `eS`:126-182 | `extract_data_for_segment` | as master |
| `eS`:198-200, 205, 207 | segment pop, `wait(&csb == 0)`, `wait_sck_edge(SamplingEdge, get_active_csb())` | `tx_state` |
| `eS`:213-224, 228-230, 233-238 | TX compare, RX push, zero padding | as master; `err_id[0]` (`eS`:217-219) |
| `eS`:241 | `prev_csaat = exp_segment.command_reg.csaat` | not modelled: the variable is never read |
| `eS`:243 | `checked_tx_seg_cnt += 1` | `tx_state` = `TX_IDLE` |
| `eS`:265-289, 311-334, 413-438 | TXDATA write, RXDATA read, COMMAND write | as master (`eP`:164-173 for the mask) |
| `eS`:389-407 | CONFIGOPTS write: fields stored for coverage | not read by the port |
| `eS`:575-589 | `check_phase` | as master: `err_id[9]` (`eS`:578-580), `[10]` (`eS`:582), `[11]` (`eS`:585-588) |
| — | no counterpart of `mS`:103-195, 317-321 (CSID), 360-369, 388-489 | no logic; `csnlead`, `csntrail`, `csnidle`, `clkdiv`, `st_txstall`, `st_rxstall` are not read |

### 4.4 Sequence and environment lines that write checker state

| Original | Statement | Port |
|---|---|---|
| `mV`:133, `eV`:124 | `cfg.m_spi_agent_cfg.en_monitor_checks = cfg.en_scb` | C2 only; not modelled |
| `mE`:37-40, `eE`:33-36 (`enable_plain_sampling` at :38 and :34) | `enable_plain_sampling = 1` and port connection if `cfg.en_scb` | `EN_SCB` gates the pushes |
| `mV`:353-363, `eV`:221-231 | CONFIGOPTS, CONTROL (`csr_update`), CSID, ERROR_ENABLE, EVENT_ENABLE, INTR_ENABLE; `update_spi_agent_regs` | preamble before line 0 |
| `mV`:485-497, `eV`:352-363 | `sck_polarity[*] = cpol`, `sck_phase[*] = cpha` | inputs `cpol`, `cpha`, constant |
| `mC`:72, `eC`:68 | `num_bytes_per_trans_in_mon = 1` | `collect_curr_trans` only; not modelled |

### 4.5 Base classes

| Original | Statement | Port |
|---|---|---|
| `B/dv_lib/dv_base_scoreboard.sv`:32-48 | `monitor_reset` | Section 7.1 |
| `B/dv_lib/dv_base_scoreboard.sv`:59-79 | `pre_abort` runs `check_phase` after a fatal | further reports on the same line; not modelled (the verdict is already REJECT) |
| `B/cip_lib/cip_base_scoreboard.sv`:181-224 | `process_tl_a_item`, `process_tl_d_item`: return if `!cfg.en_scb` (:187, :212); one `process_tl_access` call per channel item | events `tx_wr`, `cmd_wr` (A channel), `rx_rd` (D channel) |
| `B/cip_lib/cip_base_scoreboard.sv`:228-235 | `do_read_check` | not modelled: RXDATA is a window, not a CSR; no STATUS read is in the trace |
| `B/common_ifs/clk_rst_if.sv`:104-113 | `clocking cb`; `wait_clks` | phase C |
| `B/dv_utils/dv_macros.svh`:298-305, 324-330 | `DV_EOT_PRINT_TLM_FIFO_CONTENTS`, `DV_EOT_PRINT_Q_CONTENTS`: `uvm_error` per entry | `err_id[10]` |

## 5. Abstractions

| ID | Abstraction | Justification |
|---|---|---|
| A1 | Thread structure replaced by per-line state machines evaluated in the phase order of Section 2. | Every blocking statement of the modelled threads waits on a pin, on the clocking block or on a `#` delay; pins change at clock edges only. Verified: Section 10.2. |
| A2 | Static configuration: `curr_spi_configopts`, `spi_configopts`, `sck_polarity`, `sck_phase` are the configuration inputs from line 0. | The preamble writes them once (`mV`:353-363); `update_configopts` does not block (Section 7.3). A second CONFIGOPTS write is outside the scenario and not detectable (Section 6.3). |
| A3 | One sample = 2 bits (`sio[1:0]`). | Standard mode reads `bus_cycle[0]` and `bus_cycle[1]` only (`mS`:275-276). `cmd_speed != 0` raises O2 and is treated as Standard. |
| A4 | `host_wr_segment.spi_data` stores the first 4 bytes and a count saturating at 4. | `LEN` <= 3 (B5), so `spi_data[i]` is read for *i* <= 3 only. |
| A5 | `read_segment_q` has no storage. | `compare_rx_trans` (`mS`:215-216) pops the entry in the time step of the push; it contains no blocking statement after the pop. |
| A6 | `in_tx_seg_cnt != checked_tx_seg_cnt` is `tx_state != TX_IDLE`. | The first counter is incremented at the pop (`mS`:312), the second at the end of the same loop iteration (`mS`:371); no other statement writes them without a software reset. |
| A7 | One `check_csaat` fork at a time. | A second fork needs 8 further sampling edges with `csb` low, and thread 2 of the first fork reports at the second edge (`mS`:451-458). Direction None (O2) is the exception; the port then replaces the older fork. |
| A8 | `cmd_csaat` = 1 is treated as 0; `cmd_speed` != 0 as Standard. | Outside the scenario (O2). Dual, Quad and `csaat` = 1 change `extract_data_for_segment` and `check_csaat`; they are not modelled. The reserved speed 3 would be fatal at `mS`:263. |
| A9 | Counters `n_compared`, `n_ignored`, `n_items` are 16 bits wide inside the SV ports (zero-extended at the outputs). | At most 5 compared bytes and 1 sample per line; B4 bounds the trace at 1000 lines. |
| A10 | `chk_err` covers the scoreboard reports only. | The agent, interface, SVA and `tb.sv` checks cannot fire in the slice (Section 8.1). |
| A11 | No X or Z. | 2-state models; contention and undriven lines are outside the scenario (Section 6.3). |
| A12 | The first `uvm_error` freezes the ports like a `uvm_fatal`. | `max_quit_count` = 1; Section 3.6 item 1. |
| A13 | Events on one line are processed in the order `rx_rd`, `tx_wr`, `cmd_wr`, `eot`. | Order of the engine (`RTB`: D items before A items). More than one event on a line raises O4. |

## 6. Bounds, flags, outputs

### 6.1 `cfg_oob` (sticky)

| `oob_id` bit | ID | Condition | After the flag |
|---|---|---|---|
| 0 | B1 | `clkdiv` > 1, or `csnlead`, `csntrail` or `csnidle` > 3 | SV windows use `clkdiv[0]` |
| 1 | B2 | COMMAND write while `write_segment_q` holds 2 entries | the entry is dropped |
| 2 | B2 | a ninth byte for `rx_data_q` | the byte is dropped |
| 3 | B3 | a 41st sample for one `plain_item` | the sample is dropped |
| 4 | B4 | line index >= 1000 | the lead quotient of T4 is no longer provably 0 |
| 5 | B5 | `cmd_len` > 3 on a `cmd_wr` line | the segment is not queued; verdict, counters and first-report line then differ from the original (the audit's one first-report-line difference, master, port line 82 against replay line 52, is such a trace: B5, O2, O3). Not modelled; covered by `cfg_oob`. |
| 17 | TPS | parameter `T_PS` odd and below 5, or below 2 | — |

`read_segment_q` (named in B2 of `INTERFACE_CHECKER.md`) has no bound: abstraction A5.

### 6.2 `scn_oob` (sticky)

| `oob_id` bit | ID | Condition |
|---|---|---|
| 6 | O2 | on a `cmd_wr` line: `cmd_speed` != 0, `cmd_csaat` != 0, `cmd_dir` not in {2, 3}, or `cmd_len` not in {0, 1, 3} |
| 7 | O3 | a third `cmd_wr`; a third `tx_wr`; a `tx_wr` while the previous one has no `cmd_wr` yet; a `cmd_wr` whose number of `tx_wr` since the previous `cmd_wr` is not 1; `tx_be` of that write not the low `cmd_len`+1 lanes (always for `cmd_len` > 3); `eot` with a `tx_wr` that has no `cmd_wr` |
| 8 | O4 | more than one of `tx_wr`, `cmd_wr`, `rx_rd`, `eot` on a line; an event on a line after the `eot` line |
| 9 | O5 | `rx_rd` before the first rising edge of `csb`, or fewer than 8 lines after it |
| 10 | N2 | `cmd_wr` on the line of its `tx_wr` or on the next line; `tx_wr` on the line of the previous `cmd_wr` or on the next line |
| 11 | N3 | `csb` = 0 on a line, up to the `eot` line, on which no `cmd_wr` has occurred on an earlier line |
| 12 | N4 | `eot` fewer than 16 lines after the last line with `csb` = 0, `st_active` = 1 or an event; or `csb` = 0 or `st_active` = 1 on the `eot` line |
| 18 | N5 | an `rx_rd` when the number of `rx_rd` so far exceeds the number of earlier `cmd_wr` with `cmd_dir[0]` = 1 (RxOnly, Bidir); `eot` with the two numbers unequal (a missing or a surplus RXDATA read; `INTERFACE.md` 1.4; `AUDIT_01.md` F1) |
| 13 | R1 | `REG_ONLY`: `cmd_len` != 3 |
| 14 | R2 | `REG_ONLY`: `sd_i[1]` = 0 on a line with `csb` = 0, up to the `eot` line |
| 15 | R3 | `REG_ONLY`: `rx_rd` before any rising edge of `csb`, or fewer than 12 lines after the last one |
| 16 | R4 | `REG_ONLY`: `st_txstall` or `st_rxstall` = 1 on a line up to the `eot` line |

All conditions of this section and B1, B4, B5 depend on the stimulus only; they keep running after
a fatal report. After the `eot` line only O4 can still rise. The flags were compared, condition by
condition, with the independent trace analysis of the replay engine (`replay.py::analyse`):
Section 10.5. A verdict on a trace with `scn_oob` or `cfg_oob` is outside the
contract. Events on line 0 raise no flag: they are modelled (Section 2 item 2).

### 6.3 Out-of-scenario conditions that no flag detects

| # | Condition | Why it is not detectable at the ports |
|---|---|---|
| U1 | a second reset; a software reset | `rst_n` low resets the port; the scoreboard's restart (`mS`:83-98, `event_sw_rst`) is not modelled |
| U2 | a write to CONFIGOPTS, CONTROL, CSID after line 0 | no port carries it |
| U3 | wiring assumptions W1 to W4 of `INTERFACE_CHECKER.md` 1.2 violated (`sd_i` differs from the level `dv/tb.sv` produces from `sd_o`, `sd_en` and the pull-ups; output enables of `sck`, `csb` low) | the checker reads `sd_i` only; the product machine imposes W1 to W4 |
| U4 | X, Z, contention on a data line | 2-state |
| U5 | device assumption of `INTERFACE.md` Section 5 (O6) | a property of the device side; the oracle's `cfg_oob` covers it |
| U6 | a STATUS read whose predicted fields mismatch (`do_read_check`) | no port carries it |
| U7 | race lines R1, R2, R3, R5 of Section 3.5 | reported in `race_id`, which is not part of `scn_oob` |
| U8 | `cfg.tx_stall_check` = 1, `fast_mode` = 1, `en_cov` = 1, `NumCS` > 1 | test-level settings outside the slice |
| U10 | an RXDATA read whose count is right (no N5) and which is later than O5 requires, but earlier than the last sampling edge of the command it belongs to (possible for the second command only) | deciding it needs the checker state; the original then compares the missing bytes with 0 (`mS`:222-223, hypothesis P-5). A search without the RTL constrains each read to follow the last sampling edge of its command, or discards witnesses whose only report is `mS`:220, 228 / `eS`:107, 115 on such a read |
| U11 | `st_txstall` or `st_rxstall` = 1 with `REG_ONLY` = 0 | not a flag by decision (the stall columns are inputs of the checker); reported in `stall_seen` (Section 3.3) |
| U9 | a trace without `eot` | no verdict (`INTERFACE.md` 1.6); the Python port runs `check_phase` after the last line as the engine does and logs it |

### 6.4 Outputs

| Output | Meaning |
|---|---|
| `chk_err` | sticky: a report of Section 4 has been issued |
| `n_compared` | bytes extracted by `compare_tx_trans` (one per message `mS`:290 / `eS`:177, the mismatching byte included) plus bytes compared by `compare_rx_trans` (*k* + 1 for a mismatch at byte *k*) |
| `n_ignored` | samples pushed minus samples popped, over all items; on the `eot` line the samples no comparison has consumed |
| `item_valid` | the monitor publishes a `plain_item` on this line |
| `err_id[15:0]` | sticky: 0 TX mismatch; 1 RX mismatch; 2 `rx_data_q` empty; 3 CSID (never); 4 idle; 5 lead count (`INTENDED[0]` only); 6 lead order; 7 trail; 8 clock kept ticking; 9 end-of-test count; 10 end-of-test queues; 11 end-of-test `rx_data_q`; 12 `plain_item` null (never); 13 stability checker (`INTENDED[1]` only) |
| `oob_id[18:0]`, `cfg_oob`, `scn_oob` | Sections 6.1, 6.2 |
| `stall_seen` | sticky: a stall bit was 1 on a line up to `eot` (Section 3.3) |
| `race_id[1:0]` | Section 3.5 |
| `n_items`, `tx_state`, `sq_cnt`, `rxq_cnt`, `wq_cnt`, `sim_ended`, `eot_done` | debug |

## 7. Start-up state

### 7.1 Reset at time 0: does a reset branch fail to execute in a single-reset run?

1. `rst_n` is X at time 0: `clk_rst_if` assigns `rst_n = drive_rst_n ? o_rst_n : 1'bz` with
   `o_rst_n` an uninitialised `logic` (`B/common_ifs/clk_rst_if.sv`:38, 360), and `apply_reset`
   drives 0 later (:279-303).
2. `dv_base_scoreboard::monitor_reset` (`B/dv_lib/dv_base_scoreboard.sv`:32-48): `if (!rst_n)`
   is not taken for X; the `else` branch waits `@(rst_n)`, which fires on X to 0; the next
   iteration takes the reset branch, waits for the rising edge and calls `reset()` (:38).
   **The reset branch executes exactly once.** `spi_host_scoreboard::reset` (`mS`:805-815,
   `eS`:563-573) empties `write_segment_q`, `read_segment_q`, `rx_data_q`, flushes
   `plain_data_fifo`, recreates the two segment items, and on master sets
   `initialise_configopts` = 1. All of these already have these values. Label: reading. The
   engine starts `rst_n` at 1 and then lowers it (`RTB`:69-87); the X to 0 transition is not
   executed (2-state).
3. Master `run_phase` (`mS`:82-98): `wait (rst_n && !sw_rst)` is false for X and for 0, so no
   thread starts before the release; no `DV_SPINWAIT_EXIT` restart occurs. The threads start when
   `&cio_csb_en_o === 1`, i.e. at the CONTROL write of the preamble.
4. Earlgrey `run_phase` (`eS`:69-80): the three threads start at time 0; the X to 0 transition is
   a `negedge` and restarts them once (`eS`:78). They hold no state at that time. Label: reading;
   not executed (HYPOTHESIS for 4-state simulators: no effect; test: the bench itself).
5. Variables the restart does not reinitialise: `in_tx_seg_cnt`, `checked_tx_seg_cnt`,
   `spi_ctrl_reg`, `spi_configopts`, `curr_spi_configopts`, `spi_clk_half_period`, `csaat`,
   `plain_item`. All are still at their declaration values at the release.

### 7.2 True initial values on line 0

| State | Value | Source |
|---|---|---|
| `plain_item` | null until the first falling edge of `csb` | `mS`:21; `err_id[12]` unreachable because `compare_tx_trans` waits for `csb` low first |
| `write_segment_q`, `read_segment_q`, `rx_data_q`, `host_wr_segment.spi_data` | empty | `mS`:25-29, 74 |
| `in_tx_seg_cnt`, `checked_tx_seg_cnt` | 0 | `mS`:61-62 |
| `spi_ctrl_reg.spien`, `.sw_rst`, `.csid` | 1, 0, 0 | CONTROL and CSID writes of the preamble (`mS`:607-613, 711-713) |
| `curr_spi_configopts`, `spi_configopts`, `spi_clk_half_period` | header values, `H` | CONFIGOPTS write of the preamble (`mS`:642-650, 484-487) |
| `initialise_configopts` | 0 after the CONFIGOPTS write | `mS`:484 |
| `cfg.m_spi_agent_cfg.sck_polarity[0]`, `sck_phase[0]` | `cpol`, `cpha` | `mV`:488-489, `eV`:354-355, 4 cycles before line 0 in the engine |
| `enable_plain_sampling` | `cfg.en_scb` | `mE`:37-38 |
| threads | `check_csn_lead` at `mS`:145, `check_csn_idle` at `mS`:112, `compare_tx_trans` at `mS`:310, `compare_rx_trans` at `mS`:215, monitor at `M`:50 | `SETTLED.md` Q1 (verified indirectly) |
| `start_time`, `end_time` | 0 | `mS`:134; the first iteration therefore reports `mS`:183 if `csb` rises before the start edge plus `Q` |
| pins before line 0 | `sck` = 0, `csb` = 1 | Section 2 |

State that the preamble order makes unreachable: `spi_clk_half_period` = 0 (division by zero at
`mS`:173, zero delays at `mS`:121) before any CONFIGOPTS write; `spi_ctrl_reg.spien` = 0 before the
CONTROL write (`check_csaat` would block at `mS`:409).

### 7.3 `csr_update` and other skipped writes

1. `csr_update` returns without a bus access when `!csr.needs_update()`
   (`B/csr_utils/csr_utils_pkg.sv`:137). Of the preamble only CONTROL uses it (`mV`:376,
   `eV`:244). Desired value: `spien` = 1, `output_en` = 1; mirrored reset value: both 0
   (`data/spi_host.hjson`, CONTROL fields). The write is always issued in a single-reset run.
2. It matters on master: without the CONTROL write `spi_ctrl_reg.spien` stays 0, the five threads
   never start (`cio_csb_en_o` = 0) and every check is absent. HYPOTHESIS (outside the slice): a
   second call of `program_spi_host_regs` with unchanged watermarks skips the write; the
   scoreboard's `spi_ctrl_reg` keeps its earlier value, which is the correct one unless a reset
   occurred in between. Test: a test with two calls and a hard reset between them.
3. CONFIGOPTS, CSID, ERROR_ENABLE, EVENT_ENABLE, INTR_ENABLE, COMMAND and TXDATA use `csr_wr` or
   a window access: never skipped.
4. `update_configopts` (`mS`:472-489) blocks the TL thread until `csb` changes only if
   `!initialise_configopts && csb === 0`. At the single CONFIGOPTS write the flag is 1. Not taken.

## 8. Dead and vacuous checks

### 8.1 List, with the execution evidence

| ID | Check | Behaviour in the slice | Evidence | In the ports |
|---|---|---|---|---|
| C8 (count) | `check_csn_lead`, `actual_clk_ticks > csnlead + 1` (`mS`:173-180) | **vacuous**: ns divided by ps | `SETTLED.md` Q9 and Section 3.5; `RES`:4 (engine: ACCEPT for a lead of 4 and of 16 lines), `RES`:5 (control build with a 1 ps unit: REJECT `:179`); `RES`:1682-1683 (`lead_long_1`, `lead_long_12`: 0 of 104 rejected) | no report; `INTENDED[0]` enables the comparison with consistent units |
| C11 master | bound `spi_host_data_stable_sva` (`mA`:94-120) | **dead**: `disable iff (rst_ni)` disables both properties outside reset | replay `README.md` 6.5; `RES`:142 (0 `sva` reports, 1954 reports of the control instance on 104 real traces) | no report; `INTENDED[1]` enables the property with the disable inverted |
| C11 earlgrey | the same module at 5f6c2406 (`eA`:84-152) | **never evaluated**: clocked by the implicit undriven net `sck_o` (`eA`:43, 54) | `RES`:3507 (1 value change of the checker's clock net, 65 of `cio_sck_o`); `RES`:1885 (control instance: 1524 reports in 98 of 104 real traces) | no report; `INTENDED[1]` clocks the checker with `sck` |
| C12 | `dv/tb.sv` assertions | **vacuous**: every antecedent is `passthrough_en`, which is 0 | replay `README.md` 6.5 | none |
| C3 | `spi_if`, at most one `csb` low (`I`:72-75) | **cannot fire**: `NumCS` = 1 | replay `README.md` 6.5 | none |
| C2 | monitor, `sio` not X (`M`:176-178) | **not representable** (2-state); fires in the bench on contention or an undriven line | not determinable in the engine | none (U4) |
| C6 | CSID (`mS`:320) | **cannot fire**: `csid` = 0 and only `csb[0]` can be low | reading | `err_id[3]` = 0 |
| — | `M`:192-193, 201-202 (`host_bit_dir` assumptions), `M`:233-234 (queue sizes) | cannot fire: `host_bit_dir` = `device_bit_dir` = 0; the two queues are written together | reading; 0 `agent` reports in 3274 replays (`README.md` 6.5) | none |
| — | `mS`:244-245 (`plain_item` null) | unreachable | reading | `err_id[12]` |
| — | `mS`:824-826 (queues at end of test) | masked: a non-empty `write_segment_q` implies the count mismatch of `mS`:820, which is fatal first | reading | `err_id[10]` unreachable in the default configuration |

### 8.2 Parameter `INTENDED` (control experiments only)

`INTENDED` = 0 is the checker as it behaves and is the only value on which a result may rest.

| Bit | Version | Behaviour enabled | Validation |
|---|---|---|---|
| 0 | master | C8 with both operands in ps: fatal `mS`:179 on the start-edge line *e* if floor(((*e* - *f*) `T` + `Q`) / `H`) > `csnlead` + 1 | control `lead` of Section 10.3 against the engine's control build `ps` |
| 0 | earlgrey | none | — |
| 1 | master | `@(posedge sck) en |-> !$changed(sig)` and the `negedge` twin for the 8 bits `{sd_i, sd_en}`: values before the edge, compared with the value sampled at the previous edge of the same polarity (0 before the first) | control `sva` of Section 10.3: number of reports equal to the engine's control instance |
| 1 | earlgrey | the `pos_value` / `neg_value` registers of `eA`:84-129 and the comparison of `eA`:131-152, clocked by `sck` | the same |

### 8.3 Observation from the control experiments

The intended forms reject valid traffic. With `INTENDED[1]` the control instances report on 104
of 104 (master) and 98 of 104 (earlgrey) recordings of the unmodified RTL (`RES`:142, 1885); with
`INTENDED[0]` the control build rejects the unmodified RTL (`RES`:5, "5 half SCKs VS 4"). Both
statements are verified for the engine. HYPOTHESIS for the bench: repairing either check as
written makes the regression fail; test: the bench with the one-line repair.

## 9. Defect hypotheses

Every entry is a **HYPOTHESIS** about the bench. "Engine" = verified on the real classes under
the replay engine; the citation is a row of `RES` or a class of `xcheck/RESULTS_replay_diff.txt`
(`RDF`). No entry is a result in the sense of `AGENTS.md` 3.1: no oracle has judged the traces,
and the unmodified RTL does not produce them.

### 9.1 Status of the entries of `harness/spi_host/HYPOTHESES.md`

| ID | Statement | Status | Evidence |
|---|---|---|---|
| H-1 | no lower bound on the lead time, both versions | supported | `RES`:1681, 3424 (`lead_short`: 0 of 81 rejected, each version) |
| H-1 (survey half) | master rejects a lead longer than `CSNLEAD`+1 half periods | refuted | `RES`:1682-1683 (`lead_long_1`, `lead_long_12`: 0 of 104) |
| H-1a | the lead comparison divides ns by ps and is vacuous | supported | `RES`:3-5 |
| H-1b | with consistent units the interval ends at the first data-launch edge and the unmodified RTL is rejected for `CPHA` = 0 | supported for the control build | `RES`:5 |
| H-2 | no lower bound on the trail time, both versions | supported | `RES`:1684, 3427 (`trail_short`: 0 of 93) |
| H-2b | master rejects a trail longer than the window | supported | `RES`:1685-1686 (`trail_long_1`, `trail_long_4`: 104 of 104) |
| H-2b (slack) | for `CPHA` = 1 the window has a slack of one half period | refuted | `RES`:15-20 (rise + 1 rejected for `CPHA` = 1) |
| H-3 | `SCK` period and duty cycle unchecked | supported; master rejects a doubled period for `CPHA` = 0 only through the trail window | `RES`:1679, 3422 (`sck_stretch`: 0 of 104); `RES`:1680 (53 of 102, all `CPHA` = 0, `:447`); `RES`:3423 (0 of 102) |
| H-4 | a stall bit read by backdoor disables the trail window (master) | supported; stronger than stated (P-1) | `RDF` class `dir:trail+n_stall` (8 of 12 ACCEPT) against `dir:trail+n` (12 of 12 REJECT `:447`) |
| H-5 | output enables unobserved | supported | `RES`:1692, 3435 (`oe_off_on_ones`: 0 of 91); `RES`:1693, 3436 (`oe_off`: 11 of 104 accepted, bytes `0xff`) |
| H-6 | `STATUS.ACTIVE` not compared | supported for the monitor and scoreboard | `RDF` class `dir:active0` (all ACCEPT); the sequence-level effect (premature end) is untested |
| H-7 | extra clock edges and bytes: earlgrey accepts; master tolerates one edge for `CPHA` = 1 and rejects a full byte | supported | `RDF` classes `dir:extra_byte` (master 12 of 12 REJECT, earlgrey 12 of 12 ACCEPT), `dir:extra_edge1_cpha1` (2 of 2 ACCEPT, each version) |
| H-8 | segment tally detects only a segment in flight | untested (not a pin-level statement; software reset is outside v1) | — |
| H-9 | idle time: checked on master with the documented direction, unchecked on earlgrey | supported | `RES`:1687 (9 of 9 rejected, `:125`), `RES`:3430 (0 of 9); `RES`:21-24 |
| H-10 | `csb` deasserted at a byte boundary for the idle time is accepted | supported | `RDF` class `dir:csb_gap` (ACCEPT); `dir:csb_gap-1` (master REJECT `:125`, earlgrey ACCEPT) |
| H-11a | master stability assertions disabled outside reset | supported | `RES`:142; replay `README.md` 6.5 |
| H-11b | earlgrey stability checker clocked by an undriven net | supported | `RES`:3507, 1885 |
| H-16 | launch timing of transmitted data unobserved | supported; the half-period case is race-dependent | `RES`:1690-1691, 3433-3434 (`late_launch_1`, `late_launch_half`: 0 of 84) |
| H-17 | `FULLCYC` not observable | untested (outside v1; the ports do not read `fullcyc`) | — |
| H-18 | clock polarity: accepted for data `0x00` / `0xFF` | supported | `RES`:1688, 3431 (`sck_inverted`: 4 of 104 accepted); `RES`:1689, 3432 (`sck_idle_level`: 0 of 104) |
| H-19 | timing checks pending at the end of the test | untested (needs `CLKDIV`, `CSN*` above the bounds) | — |

### 9.2 Further hypotheses found while porting

| ID | HYPOTHESIS | Citation | Deciding test |
|---|---|---|---|
| P-1 | One stall observation disables the trail check permanently: `stall_flag` (`mS`:397) is set by a single backdoor read with `txstall` or `rxstall` (`mS`:404, 416-418) and never cleared, so `i--` (`mS`:430-431) runs in every later iteration, the loop `mS`:401-432 cannot end by count and the final check `mS`:442-447 is never reached for that fork; only threads 2 and 3 (`mS`:450-463) remain. The comment at `mS`:417 ("we ignore the current clock cycle") states a per-cycle intent. Output `stall_seen` marks the traces. | `mS`:397, 404, 413-431, 442-447 | `RDF` `dir:trail+n_stall` (engine: supported); on the bench, a stall test with a late `csb` |
| P-2 | `check_csn_lead` reports "SPI Clock was ticking before CSB went low" (`mS`:183) for the opposite situation: `csb` rose before any data-launch edge. `end_time` is stale because it is declared outside the loop. A `csb` pulse without clock is rejected by master for that reason and by earlgrey only at the end of the test (`eS`:580) or at an RXDATA read without sampled bytes (`eS`:107). | `mS`:134, 153-163, 172, 182-183 | `RDF` `dir:no_sck` |
| P-3 | Samples in a `plain_item` that is replaced at the next falling edge of `csb` are never examined; `check_phase` does not look at `plain_item`. Extra samples are invisible on earlgrey, and on master beyond the two-edge limit of `mS`:451-458 only if `csb` rises in time. | `mS`:199-205, 817-831; `M`:57 | `RDF` `dir:extra_byte` (earlgrey: 12 of 12 ACCEPT; the 8 extra samples are counted in `n_ignored`) |
| P-4 | With a second command already queued, `compare_tx_trans` takes it in the time step of the last byte of the first, passes `wait(&csb == 0)` during the trail, and can consume samples that belong to the first `csb` assertion (extra clocks) as bytes of the second command. | `mS`:308-329 | probe P7 of Section 10.4 (engine: earlgrey ACCEPT, `n_ignored` = 8; master REJECT `mS`:458) |
| P-5 | `compare_rx_trans` compares a read that arrives before all bytes of a word were sampled against zeros (`pop_back` of an empty queue), and reports "empty" only if no byte at all is queued. | `mS`:219-223 | a read placed inside the transaction (O5; the `oob` rows of Section 10.2 with moved reads agree) |
| P-6 | `spi_data[i]` beyond the bytes written to TXDATA reads 0: a command longer than the data written is compared against `0x00` bytes without a report of its own. | `mS`:333; `mG`:37 | a COMMAND with `LEN` = 3 after a one-byte TXDATA write (O3) |
| P-7 | The monitor samples `sio` at the edge chosen by the sequence's `cpol` / `cpha`, not by observing the idle level; with `CPHA` = 1 a missing leading edge shifts the samples silently. | `M`:128-134; `A`:111-134 | `sck_inverted` (`RES`:1688) |
| P-8 | Repairing C8 or C11 as written makes the regression fail (Section 8.3). | `mS`:173; `mA`:95, 100; `eA`:43, 54 | the bench with the repair |

## 10. Evidence by execution

Commands are run from the repository root. Results files are the unedited outputs.

### 10.1 SV ports against the Python port

Command: `python3 checker_models/spi_host/xcheck/xcheck.py --n 24000 --chunk 1000`
(Verilator 5.050; output `xcheck/RESULTS_xcheck.txt`).

Result (2026-11-24, revision 2): three seeds, 24000 traces each, eight instances per trace (four
per version: default parameters, `REG_ONLY` = 1, `INTENDED` = 3, `EN_SCB` = 0), Python port with
`hold=0`. Command per seed: `xcheck.py --n 24000 --chunk 1000 --seed <S>`.

| Seed | Traces | Lines | Agree, each of the 8 instances | Disagree | Ideal traces accepted as expected |
|---|---|---|---|---|---|
| 20261124 | 24000 | 3039924 | 24000 | 0 | all |
| 5150 (the audit's) | 24000 | 3043203 | 24000 | 0 | all |
| 77001 | 24000 | 3060840 | 24000 | 0 | all |

The audit found one disagreeing trace with seed 5150 (`AUDIT_01.md` Section 6): the generator
emitted `clkdiv` = -14, which the SV port reads as 0xfff2 (B1) and the Python port accepted
without a flag. Both are corrected (Section 13 item 3); a statement of agreement holds for the
seeds run, not for every seed. Accept / reject and flag counts per instance are in the results
file.

1. Stimulus classes (seed 20261124): 5200 ideal, 11508 mutant, 3629 random, 1953 multi-event,
   1710 with a configuration outside the bounds.
2. Compared per (trace, instance): a 64-bit hash over every line of all outputs (`chk_err`,
   `item_valid`, `cfg_oob`, `scn_oob`, `sim_ended`, `eot_done`, `tx_state`, `wq_cnt`, `rxq_cnt`,
   `sq_cnt`, `race_id`, `stall_seen`, `err_id`, `n_items`, `oob_id`, `n_compared`, `n_ignored`), the final
   values, and the first line of `chk_err`, `scn_oob` and `cfg_oob`. On a line with `cfg_oob` = 1
   only the stimulus-dependent bits of `oob_id` enter the hash: after a bound is exceeded the two
   ports are not required to be equal.
3. All ideal traces are accepted by the default instances of both versions with the expected
   number of compared bytes, `n_ignored` = 0 and no flag.
4. One defect of the SV ports was found by this check during development and corrected: the pop of
   an already queued second segment was deferred behind the clock phase, so an RX report on the
   same line suppressed it (visible in `tx_state` and `wq_cnt` only).

**Limit of this check.** Both ports were written by one author from one reading of the UVM
sources. Their agreement shows that the two implementations of that reading are equal. It cannot
detect a misreading that the two ports share. The evidence against a shared misreading is
Section 10.2. The SV ports were not replayed directly against the real classes; their fidelity
rests on Section 10.2 for the Python port and on this section for the equality of the ports.

Yosys 0.71: `yosys -p "read_verilog -sv -formal checker_models/spi_host/spi_host_checker_<v>.sv;
prep -top spi_host_checker_<v>; check -assert"`: 0 problems and no warning for both files; no
latch, no memory, no multiplier or divider. `verilator --lint-only -Wall -Wno-UNUSEDSIGNAL
-Wno-UNUSEDPARAM`: clean.

### 10.2 Python port against the real classes

Command: `.venv/bin/python checker_models/spi_host/xcheck/replay_diff.py --controls --out
checker_models/spi_host/xcheck/RESULTS_replay_diff.txt` (seed 20261124).

Result (2026-11-24, revision 2, against the replay engine after its own corrections: stop at the
first report, RX byte counter), 3575 traces per version:

| Version | Kind | Traces | Agree | Disagree | Replay ACCEPT | Replay REJECT |
|---|---|---|---|---|---|---|
| master | in (no flag, race-free) | 2468 | 2468 | 0 | 1625 | 843 |
| master | race (no flag; the replay marks the trace race-dependent) | 522 | 522 | 0 | 172 | 350 |
| master | oob (`scn_oob` or `cfg_oob`) | 585 | 572 | 13 | 186 | 399 |
| eg | in | 2457 | 2457 | 0 | 2019 | 438 |
| eg | race | 526 | 526 | 0 | 193 | 333 |
| eg | oob | 592 | 581 | 11 | 261 | 331 |

The run of revision 1 (engine before its corrections, port with `engine_finish=1`) gave in
2442 / 2448, race 590 / 587, all agreeing, and the same 24 oob disagreements. Flag N5 moved the
traces with a missing or surplus RXDATA read to `oob`.

1. "Agree" means equal verdict, number of monitor items, `n_compared`, `n_ignored`, line of the
   first checker report, and source line of that report (`ERR_SRC` of the Python port against the
   `file=` field of the replay). No trace agrees in the five quantities and differs in the site.
2. Sources per version: 104 validation recordings unchanged and 1533 perturbed (all 17 classes of
   `perturb.py`); 60 new RTL recordings unchanged and 480 mutated; 150 synthetic
   waveforms unchanged and 900 mutated; 348 directed traces in 20 classes (events on line 0,
   `sck` and `csb` activity on line 0, back-to-back commands with the minimum and with a shortened
   idle time, RXDATA reads 0 to 40 lines after the rising edge of `csb`, lengthened trail with and
   without a stall bit, extra clocks and bytes, `csb` gap at a byte boundary, `csb` pulse without
   clock, truncated transactions, missing and additional reads, `st_active` = 0).
3. The port ran with `hold=1` (Section 3.6 item 4). The same traces with `hold=0` (the semantics
   of the SV ports): verdict and first-error line are equal on
   every `in` and `race` trace of both versions.
4. Harness errors: 0. Traces with a sequence-order warning of the replay and no flag of the port:
   0 (54 and 51 traces carry only the replay's warning about an event on line 0, which the port
   models and which agree).
5. **Disagreements: 24, all in `oob` traces.** Each contains a COMMAND whose `speed`, `csaat` or
   `len` the ports do not model (A8, B5), and each raises O2:

   | Unmodelled field | master | eg | Original lines that differ from the port |
   |---|---|---|---|
   | `cmd_len` > 3 | 6 | 4 | the port does not queue the segment (B5); the original compares `len`+1 bytes (`mS`:315) |
   | `cmd_speed` in {1, 2} | 2 | 4 | 4 or 2 samples per byte and `bus_cycle[1:0]` / `[3:0]` (`mS`:260-265, 278-285) |
   | `cmd_speed` != 0 and `cmd_csaat` = 1 | 5 | 3 | the same, and `check_csaat(1)` (`mS`:424, 445, 457) |

   The port is the side that deviates, by declared abstraction. No unresolved disagreement
   remains. Traces with `cmd_dir` in {0, 1}, `cmd_len` = 2 or `cmd_csaat` = 1 alone, invalid byte
   enables, missing or surplus TXDATA writes, early reads, short `eot` gaps, `csb` low before the
   first command, a wrong number of RXDATA reads and configurations above the bounds are `oob` and
   agree (572 and 581 traces).
6. Race-dependent traces are reported in the row "race". They agree because the ports adopt the
   engine's resolutions R1, R2, R3, R5 (Section 3.5); for the real bench they are open (OQ1).
7. Earlier runs of the same program found, and led to the correction of, three errors of the port
   during development: the RX byte counter of the engine (Section 3.6 item 3), the
   time slot of the delay phase with `clkdiv` = 1 (no activity of the next line follows a
   `check_csaat` report), and the monitor's sample on the line of a rising edge of `csb` (R1).
8. Per-class counts and the first report sites of the rejections are in the results file. Classes
   that decide hypotheses of Section 9 (`in` traces; replay ACCEPT / REJECT):

   | Class | master | eg |
   |---|---|---|
   | `dir:trail+n` (trail longer than the window) | 0 / 12 (`:447`) | 12 / 0 |
   | `dir:trail+n_stall` (the same with one stall bit near the window) | 8 / 4 (`:447`; the 4 have the stall bit on line *s* + *W* or later) | 12 / 0 |
   | `dir:csb_gap` (`csb` high between two bytes for at least the idle time) | 9 / 0 | 10 / 0 |
   | `dir:csb_gap-1` (one line less) | 0 / 3 (`:125`) | 2 / 0 |
   | `dir:extra_byte` (16 further SCK edges) | 0 / 12 (`:447`, `:458`) | 12 / 0 |
   | `dir:extra_edge1_cpha1` | 2 / 0 | 2 / 0 |
   | `dir:active0` | 12 / 0 | 12 / 0 |
   | `dir:no_sck` (the `in` traces; those with an RXDATA read are now `oob` by N5) | REJECT (`:183`) | REJECT (`:107`, `:580`) |
   | `dir:b2b_idle-1` | 0 / 9 (`:125`) | 10 / 0 |
   | `dir:line0_event` | 12 / 0 | 12 / 0 |
   | `dir:rx_lag_8-40` | 96 / 0 | 96 / 0 |

### 10.3 Control experiments

Part of the command of Section 10.2 (`--controls`); 776 traces per version (the 104 validation
recordings and seven perturbation classes).

| Control | Version | Result |
|---|---|---|
| `sva`: number of reports of the engine's control instance of the stability checker against the count of the port's `INTENDED[1]` model | master | equal in 776 of 776 (775 traces with reports) |
| | eg | equal in 776 of 776 (673 traces with reports) |
| `lead`: engine control build `ps` (1 ps time unit; not the bench) against the port with `INTENDED[0]`: verdict, first-error line, report site | master | equal in 776 of 776; 427 rejected at `spi_host_scoreboard.sv`:179 |
| `en_scb`: replay with `+en_scb=0` against the port with `en_scb=0`: verdict, items, counters | master, eg | equal in 65 of 65 each; all ACCEPT |

The `INTENDED` models are validated as models of the engine's control experiments. They are not
ports of anything the bench executes.

### 10.4 Engine probes

Command: `.venv/bin/python checker_models/spi_host/xcheck/engine_probes.py`
(output `xcheck/RESULTS_engine_probes.txt`).

Result (2026-11-24): 47 probes (28 master, 19 eg), 0 disagreements in verdict, items,
`n_compared`, `n_ignored` and first-error line. P1a: sample taken (1 sample left) for `cpha` = 0,
none for `cpha` = 1; P1b: no sample (2 left); P2: the edge is not seen; P3a ACCEPT, P3b `mS`:458;
P4: `n_compared` = 2, the read is not compared; P5: `n_ignored` = 0 after the report; P6: engine
(corrected) and port count 4 + (*k* + 1) bytes in total; P7: earlgrey ACCEPT with the 8 samples of the real second
transaction unexamined, master REJECT `mS`:458; P8: `mS`:183.

### 10.5 Scenario flags against the replay engine's trace analysis

Command: `.venv/bin/python checker_models/spi_host/xcheck/flag_check.py --n 3000` (no simulation;
output `xcheck/RESULTS_flag_check.txt`). 6274 traces, 75 skipped (events after `eot`). The port ran
with `REG_ONLY` = 1.

| Condition | Both | Neither | Replay only | Port only | Reason for the difference |
|---|---|---|---|---|---|
| O2, O3, O4, O5, R1, R2, R4, B1 | 88, 379, 0, 90, 2773, 1729, 194, 178 | — | 0 | 0 | — |
| N5 | — | — | — | raised on 209 of 6199 | the replay analysis has no read-count condition |
| N2 | 6 | 6160 | 24 | 9 | replay only: `analyse` pairs the *k*-th COMMAND with the (*k*+1)-th TXDATA write by index and flags a write that precedes it; all 24 raise O3 in the port. Port only: any TXDATA write within one line of any COMMAND. |
| N3 | 100 | 6051 | 0 | 48 | the port also flags `csb` = 0 on line 0 and a second early assertion |
| N4 | 263 | 5935 | 0 | 1 | the port also flags activity on the `eot` line |
| R3 | 718 | 5413 | 0 | 68 | the port also flags a read before any rising edge of `csb` |

Every trace with a sequence-order warning of the replay (other than "event on line 0") has
`scn_oob` = 1 in the port (712 of 712); the port flags 39 further traces. No multi-event line
occurs in a canonical trace, so O4 is exercised by Section 10.1 only.

## 11. Open questions that need execution

| # | Question | Why it is open | Test |
|---|---|---|---|
| OQ1 | Do the simulators of the real bench resolve R1, R2, R3, R5 (Section 3.5) as the engine does? | Verilator's order is the suspension order of the processes; IEEE 1800 fixes none. | The probes of `engine_probes.py` on the bench's simulators. A formal run assumes `race_id == 0` (Section 3.5). |
| OQ2 | Q5 of `INTERFACE_CHECKER.md`: order of the monitor's push and the scoreboard's `wait_sck_edge` return at the last sampling edge of a byte. | No separate experiment (`SETTLED.md` Section 5). The ports are order-independent here because `mS`:265 waits for the queue size. | A simulator with a different process order. |
| OQ3 | Earlgrey start-up with `spi_if.csb[1]` undriven (X) and the X to 0 transition of `rst_n` (Section 7.1 items 2, 4). | The engine is 2-state. | A 4-state simulation of the earlgrey bench start-up. |
| OQ4 | Sequence-level checks (`csr_spinwait` time-outs, `STATUS.ACTIVE` used to end the test). | Sequences are not replayed (X15 of `SCENARIO.md`). | The dvsim bench. |
| OQ5 | `uvm_fatal` in the bench stops at the statement; the engine lets the thread run on (Section 3.6). | The ports follow the bench semantics; the difference is visible only in the engine's RX byte counter. | None needed for a verdict. |
| OQ6 | `csaat` = 1, Dual and Quad, RX-only and dummy segments, more than two commands, software reset, CONFIGOPTS rewritten in flight. | Outside v1 (A8, O2, O3, U1, U2). | New ports and a new replay plan. |
| OQ7 | C2 (`sio` not X). | 2-state engine and ports. | A 4-state replay. |

## 12. Not modelled

`collect_curr_trans` and its three analysis ports; coverage; the generic read check; TL integrity,
memory and alert checks of `cip_base_scoreboard`; `pre_abort`; the monitor's end-of-test
watchdog; `spi_agent` drivers and sequences; pass-through; interrupts; C2, C3, C12, C13.

## 13. Changes in revision 2 (after `AUDIT_01.md`)

| # | Audit item | Change |
|---|---|---|
| 1 | F1 / P2: missing or extra RXDATA read rejected without a flag | New scenario flag N5 (`oob_id[18]`, part of `scn_oob`) in both SV ports and the Python port: stimulus-only count of reads against commands with an RX part. The checker behaviour itself is unchanged (it was exact: `dir:read_missing`, `dir:read_extra` agree with the replay). Not covered by a flag: U10. |
| 2 | F2 / P1: one stall bit removes master's trail bound without a flag | Behaviour kept (it is the original's, `mS`:397-431). New sticky output `stall_seen` on both ports and in the Python outputs; Section 3.3; hypothesis P-1 restated with the lines. |
| 3 | P3: generator and range check | `xcheck/gen.py` `m_cfg` no longer produces a negative `clkdiv`; `SpiHostChecker` raises `ValueError` for a configuration field outside the width of its port (`cpol`, `cpha`, `fullcyc` 0..1; `csn*` 0..15; `clkdiv` 0..65535). `xcheck.py` rerun with seeds 20261124, 5150 (the audit's) and 77001: Section 10.1. |
| 4 | Section 4 item 1: first-report line on a `LEN` > 3 trace | Not modelled; covered by `cfg_oob` B5; recorded in Section 6.1. |
| 5 | P5, Section 7: races | Section 3.5 rewritten: R1, R2, R3, R5 are races whose other legal order changes the listed verdicts; the former R4 is not a race; `race_id == 0` is a required assumption; the line-*i* sampling answer holds for this engine only. |
| 6 | P4: `uvm_error` | Section 3.6 item 1: the bench ends at the first `uvm_error`; counters after the first report are not meaningful; the port's `n_compared` is the faithful one. Both SV ports and the Python port now freeze at the first report of either severity (`mS`:123 included). |
| 7 | P6: time unit | Section 3.1 T4: verified `1ns/1ps` at both commits. |
| 8 | Replay differential | The replay engine's own corrections (stop at the first report, RX byte counter) landed during this revision. `replay_diff.py` and `engine_probes.py` no longer use `engine_finish`; rerun against the corrected engine: Section 10.2. |
