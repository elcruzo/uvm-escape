# SPI Host: scenario decision record (v1)

Date: 2026-11-24. Author: scenario architect (phase 1). Status: proposal for the lead; not audited.
Scope: OpenTitan SPI Host, both pinned versions (`master` d19cc6e4, `earlgrey_1.0.0` 5f6c2406),
sources under `artifacts/opentitan_spi_host/`. Evidence labels follow `AGENTS.md` Section 3.1.
"Verified" in this file means verified by reading the cited lines or by the cited command; no
statement about what a checker accepts or rejects is a result (`AGENTS.md` 3.1, rule 1).

**Access.** This file is derived from RTL and DV code. The oracle author must not read it.

## 0. Citation keys

| Key | File (under `artifacts/opentitan_spi_host/<version>/`) |
|---|---|
| `mS`, `eS` | `dv/env/spi_host_scoreboard.sv` (master 833 lines, earlgrey 591 lines) |
| `M` | `spi_agent/spi_monitor.sv` (425 lines; the two versions differ in the base class at line 5 and in three comments; line numbers are common) |
| `A` | `spi_agent/spi_agent_cfg.sv` (`wait_sck_edge` at 111-134 in both versions) |
| `I` | `spi_agent/spi_if.sv` (identical in both versions) |
| `mT`, `eT` | `dv/tb.sv` |
| `mV`, `eV` | `dv/env/seq_lib/spi_host_base_vseq.sv` |
| `mX`, `eX` | `dv/env/seq_lib/spi_host_tx_rx_vseq.sv` |
| `mQ`, `eQ` | `dv/env/spi_host_seq_cfg.sv` |
| `mG`, `eG` | `dv/env/spi_segment_item.sv`; `N` = `dv/env/spi_transaction_item.sv` (identical) |
| `mF`, `eF` | `rtl/spi_host_fsm.sv`; `mH` = `rtl/spi_host.sv`; `mR` = `rtl/spi_host_reg_top.sv` |
| `mA`, `eA` | `dv/sva/spi_host_data_stable_sva.sv` |
| `B/` | `third_party/opentitan/hw/dv/sv/` (master working tree) |
| `D` | `doc/theory_of_operation.md` (master line numbers) |

## 1. What the checker checks, and from what

### 1.1 Components

| # | Component | Version | Source of the observation | Source of the reference | Citation |
|---|---|---|---|---|---|
| C1 | Monitor, plain sampling: one `spi_item` per CSB assertion; `sio[3:0]` pushed at every sampling edge of SCK while CSB is low. For CPHA = 1 the first leading edge is skipped. | both | pins `sck`, `csb`, `sio` | edge polarity from `cfg.sck_polarity/sck_phase`, written by the sequence | `M`:46-62, 126-135; `A`:111-134; `mV`:485-493, `eV`:352-356 |
| C2 | Monitor, generic thread: every `sio[i]` is not X at each sampling edge (`en_monitor_checks` = `en_scb`) | both | pins | none | `M`:176-178; `mV`:133, `eV`:124 |
| C3 | Interface: at most one CSB line low | both | pins | none | `I`:72-75 |
| C4 | Scoreboard TX compare: per byte, 8 samples of `sio[0]`, MSB first, against the byte predicted from the TXDATA write | both | C1 | TXDATA write data (A channel) popped at the COMMAND write | `mS`:300-343, 505-547, 656-684; `eS`:187-224, 265-309, 413-436 |
| C5 | Scoreboard RX compare: bytes sampled on `sio[1]` (zero-padded to 4 per RX segment) against the four bytes of each RXDATA read | both | C1 | RXDATA read data (D channel), a DUT output | `mS`:209-237, 347-357, 552-574; `eS`:96-124, 228-238, 311-334 |
| C6 | CSID: active CSB index equals `CSID` at the COMMAND write | master | pins | CSID write | `mS`:317-321, 668, 711-713 |
| C7 | `check_csn_idle`: CSB stays high at `2 (csnidle+1)` quarter-period sample points after each rising edge of CSB; `uvm_error` | master | pins, `#` delays | CONFIGOPTS write, `clk_period_ps` | `mS`:103-130 |
| C8 | `check_csn_lead`: `(end - start) / spi_clk_half_period > csnlead + 1` is fatal; `end <= start` is fatal | master | pins, `$time` | CONFIGOPTS write | `mS`:133-195 |
| C9 | `check_csaat`: forked at the end of each segment. With `csaat` = 0: CSB still low after `(csntrail+2)(clkdiv+1)+1` clock waits plus a quarter period is fatal; two SCK edges with CSB low are fatal. Stalled cycles are not counted. | master | pins, `wait_clks`, `#` delay | CONFIGOPTS and COMMAND writes; **backdoor read of `STATUS.TXSTALL/RXSTALL`** | `mS`:360-369, 388-468 |
| C10 | End of test: `in_tx_seg_cnt == checked_tx_seg_cnt`; `write_segment_q`, `read_segment_q`, `plain_data_fifo` empty; `rx_data_q` empty | both | scoreboard state | — | `mS`:817-831; `eS`:575-589 |
| C11 | Bound SVA `spi_host_data_stable_sva` on `cio_sd_i` and `cio_sd_en_o` | both | DUT pins | — | `mA`:43-63, 94-120; `eA`:40-60, 84-152; hypotheses H-11a, H-11b |
| C12 | `tb.sv` assertions | both | pass-through signals only | — | `mT`:144-158; `eT`:126-134 |
| C13 | RTL assertions: outputs known (`ASSERT_KNOWN`), FSM input validity | both | DUT | — | `mH`:614-642; `mF`:620-623 |

Not compared with anything by the scoreboard: `STATUS`, `ERROR_STATUS`, `INTR_STATE` read values
(captured for coverage, `mS`:748-801, `eS`:507-557); `CONFIGOPTS.FULLCYC` (stored, `mS`:645,
`eS`:398). The base scoreboard's memory check does not apply: RXDATA is `ro` and TXDATA is `wo`,
and `process_mem_read` compares only `RW` memories (`B/cip_lib/cip_base_scoreboard.sv`:571-588).

### 1.2 Differences between the versions (verified by `diff`)

1. The earlgrey scoreboard has none of C6 to C9. Its `run_phase` forks `compare_tx_trans`,
   `compare_rx_trans` and `get_plain_txn` only (`eS`:69-80). This agrees with the statement of
   arXiv:2611.26588 that for SPI Host "chip-select timing parameters are never checked"
   (`docs/PRIOR_ART_VERIFIED.md`, Section 3.6).
2. The master scoreboard starts its five threads only after `cfg.en_scb == 1`, reset released,
   `sw_rst` clear and `&cio_csb_en_o === 1` (`mS`:82-96). The earlgrey threads start at time 0.
3. `CONFIGOPTS` is one register on master and a multi-register with one entry on earlgrey
   (`mS`:642-654; `eS`:389-407). `COMMAND.LEN` has 20 bits on master and 9 on earlgrey
   (`dv/env/spi_host_env_pkg.sv`:37 and :34).
4. `fast_mode` (the forced clock counter, `dv/spi_host_fsm_if.sv`, bound at `mT`:126) exists on
   master only; it disables C7 to C9 (`mS`:114, 147, 363). It is set by
   `spi_host_upper_range_clkdiv_vseq` only (`seq_lib/spi_host_upper_range_clkdiv_vseq.sv`:52-57).

### 1.3 Tests in which the scoreboard runs

`+en_scb=0` is set for `overflow_underflow`, `error_cmd`, `event` and `passthrough_mode`
(`dv/spi_host_sim_cfg.hjson`:80-97 in both versions; `seq_lib/spi_host_passthrough_mode_vseq.sv`:12). The
scoreboard runs in `smoke`, `speed`, `upper_range_clkdiv`, `performance`, `sw_reset`,
`status_stall`, `idlecsbactive`, `stress_all`, `spien`.

## 2. Clocking (verified)

1. The bench has **one clock**. `tb.sv` instantiates one `clk_rst_if` and connects it to `clk_i` and
   to `tl_if` (`mT`:22, 43-45, 55; `eT`:22, 43-45, 53). `spi_host.hjson` declares one clock
   (master :38-39, earlgrey :30-31). The RTL contains no `prim_reg_cdc`, `prim_flop_2sync` or
   `prim_fifo_async` (command: `grep -c` over `rtl/*.sv` of both versions, 0 hits).
2. `SCK` is not a second clock domain of the DUT: it is the flop `sck_q` clocked by `clk_i`
   (`mF`:544-555). The monitor and three scoreboard threads are triggered on its edges.
3. Clock period: `clk_freq_mhz` in {24, 25, 48, 50, 100} (`DV_COMMON_CLK_CONSTRAINT`,
   `B/dv_lib/dv_base_env_cfg.sv`:189-190); `clk_period_ps = 1000000 / freq`
   (`B/common_ifs/clk_rst_if.sv`:154). Jitter and frequency scaling are off by default
   (`clk_rst_if.sv`:52, 87) and no SPI Host file enables them.
4. Simulator time unit: `timescale: "1ns/1ps"` (`hw/dv/tools/dvsim/common_sim_cfg.hjson`, master
   :58, earlgrey :56; command: `git -C third_party/opentitan grep -n timescale <commit> --
   hw/dv/tools/dvsim/`). No file of the SPI Host environment or agent declares `timeunit`
   (`grep -rn "timeunit\|timescale" artifacts/opentitan_spi_host/`, 0 hits). `$time` therefore
   returns nanoseconds. Consequence: hypothesis H-1a.

## 3. What the regression does (verified by reading)

### 3.1 Write order

| Step | Action | master | earlgrey |
|---|---|---|---|
| 1 | `CONFIGOPTS` | `mV`:355, 381-390 | `eV`:223 |
| 2 | `CONTROL` with `SPIEN` = 1, `OUTPUT_EN` = 1, random watermarks | `mV`:356, 370-377 | `eV`:224 |
| 3 | `CSID` | `mV`:357 | `eV`:225 |
| 4 | `ERROR_ENABLE`, `EVENT_ENABLE`, `INTR_ENABLE` (random) | `mV`:358-360 | `eV`:226-228 |
| 5 | Agent configuration `sck_polarity`, `sck_phase` (zero time, after step 4) | `mV`:362, 488-489 | `eV`:230, 354-355 |
| 6 | Poll `STATUS.READY`; read `STATUS` | `mX`:29-32 | `eX`:24 |
| 7 | Per transaction, per segment: poll `STATUS.READY`; TXDATA writes (TX and Bidir segments), preceded by polls of `CONTROL.SW_RST` and `STATUS.TXFULL`; then the `COMMAND` write | `mX`:84-110; `mV`:591-619 | `eX`:66-80; `eV`:459-486 |
| 8 | In a parallel thread: wait (backdoor) for `STATUS.RXEMPTY` = 0; then repeat: delay of 500 to 1000 ns, read `STATUS`, one RXDATA read per reported word | `mX`:46-70 | `eX`:36-60 |
| 9 | After the last transaction: wait `STATUS.ACTIVE` = 0, `STATUS.RXQD` = 0, 100 clocks | `seq_lib/spi_host_smoke_vseq.sv`:32-36 | `seq_lib/spi_host_smoke_vseq.sv`:37-41 |

Facts that constrain the slice:

1. `CONFIGOPTS` is written once per call of `start_spi_host_trans`, before all its transactions
   (`mX`:28, `eX`:23). Static `CONFIGOPTS` over several transactions is what the regression does.
2. TXDATA precedes its `COMMAND` (step 7). The reverse order occurs only in `status_stall_vseq`
   with `cfg.tx_stall_check` (`mS`:538-547, 674).
3. A transaction has 1 to 4 segments (`mQ`:34-35, `eQ`:31-32). The first is the *Command*
   segment: Standard speed, `len = num_cmd_bytes - 1` with `num_cmd_bytes` in [3, 6] and divisible
   by 4, hence **4 bytes**; direction `TxOnly` (weight 20) or `Bidir` (80)
   (`mG`:73-78, 84-85, 99-100; `eG`:71-76, 82-83, 97-98; `spi_host_env_cfg.sv` master :42-45,
   earlgrey :38-41). Later segments have 4 or 6 bytes (`mG`:106, 110; `mQ`:28-29).
4. Every segment has `csaat` = 1 except the last of the transaction (`mG`:112; `N`:120-124, 137;
   `mX`:90 pops from the back).
5. Dual and Quad are disabled in the default configuration (`mQ`:49-51, `eQ`:46-48); `speed_vseq`
   enables them.
6. Transactions per test: 2 to 5 on master, 10 to 20 on earlgrey (`mQ`:10-11, `eQ`:10-11).
   `wait_ready_for_command` waits for room in the command FIFO, not for idle (`mV`:440-442), so a
   second `COMMAND` is normally written while the first transaction is on the bus.
7. `csnlead`, `csntrail`, `csnidle` are in 0..15; `clkdiv` is in 0..15 with weight 90 (master) or
   80 (earlgrey); `cpol`, `cpha` are uniform; `fullcyc` is unconstrained (`mV`:53-78, `eV`:50-87).
   `smoke_vseq` fixes `cpol = cpha = 0` and `csnlead = csntrail = 15` (`seq_lib/spi_host_smoke_vseq.sv`:10-16, master).
8. The device agent answers a read command only after `spi_cmd_width` = 4 command bytes
   (`spi_agent/seq_lib/spi_device_cmd_rsp_seq.sv`:71-77; `A`:55), drives `sio[1]` on the driving
   edge with a nonblocking assignment, and releases it at the rising edge of CSB
   (`spi_agent/spi_device_driver.sv`, master :71-90, 146-151, 155-158; earlgrey :79-98, 154-159, 163-166). **During the Command segment
   `sio[1]` is therefore undriven and reads 1 through the pull-up** (`mT`:106-110).

### 3.2 Scoreboard side versus design side

There is no register CDC (Section 2). The derivation below replaces Section 4.1 of
`harness/replay/AUDIT_01.md` for this IP. Label: derived by reading; not executed (Question Q7 of
`INTERFACE_CHECKER.md`).

| Access | Scoreboard acts | Design side | Lead of the scoreboard |
|---|---|---|---|
| `CONFIGOPTS`, `CSID`, `CONTROL` write | A-channel handshake, processed at the clock edge that ends the handshake cycle `W` (`tl_monitor` samples through `mon_cb`, `B/tl_agent/tl_monitor.sv`:124, 170-176; `B/cip_lib/cip_base_scoreboard.sv`:159-189) | `prim_subreg` takes the value at the same edge; `q` is visible in cycle `W+1` | 0 cycles |
| `COMMAND` write | same edge; the expected segment is pushed (`mS`:677) | `COMMAND` is `hwext` with `qe` (`spi_host.hjson` master :449-450): `command_valid` is combinational in cycle `W` (`mR`:1261, 1945; `mH`:254-262); the command FIFO (`Pass` = 0) presents it in cycle `W+1`; `state_q` leaves `Idle` at the edge ending `W+1`; CSB is a flop of `state_d` (`mF`:196-207, 248-252, 532-568). CSB falls no earlier than cycle `W+2`. A first command whose `CONFIGOPTS` differs from the active values passes through `CSBSwitch` first (`mF`:199-202, 303-311, 483-485), which adds `(csnidle+1)(clkdiv+1)` cycles. | 0 cycles to the FIFO; at least 2 cycles to the pin |
| TXDATA write | same edge; bytes with `a_mask[i]` set are appended, byte 0 first (`mS`:507, 522-528) | window adapter, synchronous TX FIFO with `Pass` = 1 (`rtl/spi_host_data_fifos.sv`:80-82), byte select | 0 cycles to the FIFO input |
| RXDATA read | D-channel handshake (`mS`:565-571) | the RX FIFO is popped by the request; the data returns one cycle later | the scoreboard is one cycle **behind** the pop |
| `STATUS.TXSTALL/RXSTALL` | backdoor read of the register value in the time step of the scoreboard's loop iteration (`mS`:404) | `hw2reg.status.*stall.d` with `de` = 1 (`mH`:271, 276): the register lags the FSM signal by one cycle | — |

Realistic spacing of TL accesses. `harness/replay/AUDIT_01.md` Section 4.3 derived, for the same
`tl_agent` and `cip_base_vseq`, an address-phase gap of 2 to 4 cycles with `zero_delays` and 3 to
about 24 cycles otherwise. Here one TL cycle is one core cycle. Label: secondhand from that audit;
not re-derived for this bench. Consequences:

| Pair of events | Realistic gap (cycles) | Basis |
|---|---|---|
| TXDATA write to its `COMMAND` write | 2 to about 24 | consecutive accesses (`mX`:94, 108) |
| `COMMAND` write to the TXDATA write of the next segment | at least about 8 | three polling reads in between (`mX`:86; `mV`:461-463) |
| RX word available to its RXDATA read | at least 12 clock periods (500 ns at 24 MHz) plus two polling reads and the `STATUS` read | `mX`:51-64; `mV`:461-466 |
| last activity to end of test | 100 | `seq_lib/spi_host_smoke_vseq.sv`, master :36, earlgrey :41 |

## 4. Candidate slices

Depth is the number of trace lines up to `eot` for `CLKDIV` = 0 and `CSNLEAD = CSNTRAIL = CSNIDLE`
= 0, with the configuration preamble outside the trace (Section 5.2). `CLKDIV` = 1 multiplies the
bus part by 2. All depths are estimates.

| ID | Slice | Regression produces it | Depth | Checks exercised | Tractability | Expected yield |
|---|---|---|---|---|---|---|
| S0 | 1 command, 1 byte, TxOnly | No: no segment of the regression has fewer than 4 bytes | 45 | C4, C8, C9, C10 | High | Bring-up only. Every finding needs re-production in S1. |
| S1 | 1 command (= 1 transaction of 1 Command segment), 4 bytes, TxOnly or Bidir, `csaat` = 0 | Yes (`num_segments` = 1) | 100 | C4, C5 (with `sio[1]` = 1 only, Section 3.1 item 8), C8, C9, C10 | Medium to high | High for earlgrey (no timing check at all), medium to high for master (H-1, H-1a, H-2, H-3, H-16) |
| S2 | S1 twice, back to back (2 transactions), same `CONFIGOPTS` | Yes (Section 3.1 item 6) | 170 | S1 plus C7 and the state carried from one CSB assertion to the next (`plain_item`, `end_time`, queues) | Medium | Adds the idle requirement and H-10; answers the audit objection "one transaction where the regression sends many" |
| S3 | 1 transaction of 2 segments: Command (4 bytes, `csaat` = 1) and Data (4 or 6 bytes, RX or Bidir), device data free | Yes | 150 to 190 | S1 plus `csaat` = 1 path of C9, RX compare with device data, zero padding (6 bytes) | Medium to low | Adds H-7 for `csaat` = 1 and the RX path with real data |
| S4 | Dual or Quad segments | Only in `speed_vseq` | 100 | direction-dependent decoding (`mS`:278-285) | Medium | Separate slice; the scoreboard decodes `host_data` and `device_data` from the same samples |
| S5 | Stall (`tx_stall_check`), `SPIEN` toggling, software reset, `CSID` change, pass-through, errors | Yes, in dedicated tests; four of them with the scoreboard disabled | — | thread restarts, `update_configopts` blocking | Low | Later |

## 5. The chosen slice

### 5.1 Decision

**Scenario v1 = S1 and S2 under one interface**: `N_CMD` in {1, 2} commands, each a complete
transaction of one segment; Standard speed; one chip-select (`NumCS` = 1, `CSID` = 0);
`ByteOrder` = 1; `CSAAT` = 0; direction TxOnly or Bidir; `LEN` in {0, 1, 3} (1, 2 or 4 bytes; one
TXDATA write per command); static `CONFIGOPTS` with `CPOL`, `CPHA`, `FULLCYC` free and `CSNLEAD`,
`CSNTRAIL`, `CSNIDLE` in 0..3, `CLKDIV` in 0..1; TXDATA before `COMMAND`; one RXDATA read per
word the design makes available; no error, no reset after line 0, no stall injected by the
environment.

The sub-slice that the regression produces exactly is: `LEN` = 3, TXDATA byte enables `1111`,
`sd_i[1]` = 1 on every line (Section 3.1 item 8), gaps of Section 3.2. The checker ports raise
`scn_oob` outside the scenario; the harness parameter `REG_ONLY` restricts a search to the
regression sub-slice (`INTERFACE_CHECKER.md` Section 4).

Milestones for the builders:

| Milestone | Parameters | Depth | Purpose |
|---|---|---|---|
| M1 | `N_CMD` = 1, `LEN` = 0, `CLKDIV` = 0 | 45 | bring-up of the three components; cross-checks |
| M2 | `N_CMD` = 1, `LEN` = 3 | 100 (`CLKDIV` = 0), 180 (`CLKDIV` = 1) | first regression-range searches |
| M3 | `N_CMD` = 2, `LEN` = 3 | 170 | idle requirement, carried state |

### 5.2 Reasons

1. S1 is the smallest slice the regression produces. S0 is not produced (Section 3.1 item 3); it
   is kept as a parameter value because the comparison is per byte and uniform, under the rule
   that a finding at `LEN` < 3 is a candidate until reproduced at `LEN` = 3.
2. Both versions and all of C4 to C10 are exercised by S1 plus S2. S2 costs one further queue
   entry in the port and no change of the trace format, so it belongs to the same interface.
3. The configuration preamble (steps 1 to 6 of Section 3.1) is outside the trace: it produces no
   pin activity, and the checker state it leaves depends on the order of the writes only. The
   replay engine and the RTL harness execute the real order; the trace header holds the values.
   Risk recorded as Question Q1 (`INTERFACE_CHECKER.md`): the master thread start
   (`mS`:82-96, 140).
4. Single clock: the bench has one (Section 2). No clock abstraction is made.
5. Pin-level boundary: `sck`, `csb`, `sd_o[3:0]`, `sd_en[3:0]`, `sd_i[3:0]`. The checker reads
   `sio`, which in the bench equals `cio_sd_i` (`mT`:101, 108-110). The checker ports therefore
   read `sck`, `csb` and `sd_i` only; `sd_o` and `sd_en` reach them through the wiring assumption
   W1/W2 of `INTERFACE_CHECKER.md`. This makes the pull-up masking of H-5 explicit instead of
   hiding it in a port.
6. Register-side events are exactly those the scoreboard consumes in the slice: TXDATA writes,
   `COMMAND` writes, RXDATA reads, and the per-cycle `STATUS.TXSTALL/RXSTALL`. `STATUS.ACTIVE` is
   added because the end of the test is conditioned on it by the sequence (step 9).
7. The real-time delays need no half-rate or double-rate model clock. Pins change at clock
   edges only, so a sample taken `d` ps after an edge reads trace line
   `ceil(d / T) - 1` counted from that edge; a delay that ends on an edge reads the line before
   the edge (IEEE 1800-2017 scheduling: the flop update is a nonblocking assignment; Verilator
   5.050 agrees, probe B2 of `INTERFACE_CHECKER.md` Section 6). This removes item 3 of
   `docs/TARGET_SURVEY.md` Section 3.6.

### 5.3 Exclusions and their effect

"Hide": a checker defect that exists in the regression may be absent from every trace of the
slice. "Fabricate": a disagreement found in the slice may not exist in the regression.

| # | Behaviour of the real regression excluded from v1 | Could hide a defect | Could fabricate a defect |
|---|---|---|---|
| X1 | Transactions of 2 to 4 segments with `CSAAT` = 1 | Yes: `check_csaat` with `csaat` = 1 (`mS`:424-426, 445, 457), the replacement of `plain_item` (H-7), `csaat`-dependent idle-CSB-active path | No |
| X2 | Device data on `sd_i[1]` other than constant 1 during a Command segment. v1 admits free data under the device assumption of `INTERFACE.md` Section 5; `REG_ONLY` fixes it to 1. | No | Yes when `REG_ONLY` = 0: a finding that needs `sd_i[1]` = 0 in a single-segment transaction is off-regression until reproduced in S3 |
| X3 | RX-only and dummy segments; segments of 6 bytes; zero padding at regression lengths | Yes: padding (`mS`:352-357) is exercised at `LEN` in {0, 1} only, which the regression does not produce | Yes: same |
| X4 | Dual and Quad speed (`speed_vseq`) | Yes | No |
| X5 | More than 2 transactions (2 to 5, 10 to 20) | Yes, if state accumulates beyond the second CSB assertion. By reading, the state carried is `plain_item`, `end_time`, the queues and the counters, all of which S2 exercises once. | No |
| X6 | Realistic TL gaps (2 to 24 cycles) and RX read lag (at least 12 cycles); v1 admits shorter ones | No | Yes: every witness is re-timed to the gaps of Section 3.2 in the replay before it is reported |
| X7 | `CONFIGOPTS` rewritten between calls of `start_spi_host_trans` (`stress_all`, `spien`, `sw_reset`): `update_configopts` blocks the single TL-processing thread until CSB changes (`mS`:472-489) | Yes | No |
| X8 | Stall tests (`tx_stall_check`), `SPIEN` = 0 during a transaction (`mS`:406-415, 436-440) | Yes: H-4 is reachable in v1 only through the free `txstall` column, not through real stall stimulus | Yes: a trace with `txstall` = 1 while the TX FIFO holds data is not producible by the unmodified RTL in the slice (Question Q8) |
| X9 | Software reset and hard reset during traffic (`event_sw_rst`, `mS`:95, 618-639; TODO #18886) | Yes: H-8 | No |
| X10 | Error conditions and events; the four tests with `en_scb` = 0 | Yes: H-6 | No |
| X11 | Pass-through | Yes | No |
| X12 | `CLKDIV` above 1 and `CSN*` above 3 (regression: 0..15 each); `fast_mode` | Yes: with `CLKDIV` = 15 and `CSNTRAIL` = 15 the trail window is 273 cycles and the test ends 100 cycles after the last activity; pending `check_csaat` threads then end unreported (by reading; hypothesis H-19) | No |
| X13 | `NumCS` = 3 (`spi_host_3cs_sim_cfg.hjson`, master) and `CSID` other than 0 | Yes: C3, C6 | No |
| X14 | Output enables `cio_sck_en_o`, `cio_csb_en_o` after the preamble; X and Z on pins (C2, C13) | Yes | No |
| X15 | Sequence-side checks: `csr_spinwait` time-outs, the device sequence's command decoding (`spi_device_cmd_rsp_seq.sv`:63-66, 125-129) | Yes: a trace the scoreboard accepts may fail the test by time-out. Every escape is reported as an escape of the monitor and scoreboard, and the time-out question is answered per class. | No |
| X16 | Clock periods other than the one the replay uses (10 ns) | No for even periods. For 20833 ps (48 MHz) twice the quarter period is 1 ps short of the clock period; the sample still reads the line before the edge. | No |

### 5.4 Checks of the bench that the models do not contain

C2 (X detection), C3, C11, C12, C13, the TL-UL and CSR assertions of `spi_host_bind.sv`, the
base scoreboard's TL integrity and alert checks, and the checks of X15. A trace in which one of
these would fire is outside the claim of any v1 result. C11 is covered by hypotheses H-11a and
H-11b; it must be decided before any escape that involves `sd_en` or `sd_i` stability is reported.

## 6. Expected yield (hypotheses; see `HYPOTHESES.md`)

| Query | Version | Expectation |
|---|---|---|
| `spec_viol ∧ ¬chk_err` | earlgrey | Reached at M1 for lead, trail, SCK period, extra clocks, CSB deassertion at a byte boundary, `sd_en`. |
| `spec_viol ∧ ¬chk_err` | master | Reached for a short lead (H-1, H-1a), a short trail (H-2), SCK period (H-3), late data launch (H-16), `sd_en` (H-5). Not reached for a short idle time (C7 has the direction of the documentation): this is the control of the port. |
| `chk_err ∧ ¬spec_viol`, free pins | master | Reached for a trail longer than the C9 window (H-2b). Such a witness is a rejection of documentation-legal behaviour that the unmodified RTL does not produce; by `docs/GLOSSARY.md` it is not a *false alarm*. |
| `chk_err ∧ ¬spec_viol`, RTL in the loop | both | No expectation. The regression passes on these configurations. |

## 7. Not established

1. No statement of this file about accept or reject has been executed on the real classes.
2. The lead and gap figures of Section 3.2 are derived by reading.
3. BMC run times at depth 100 to 180 are not measured.
4. The files of `dv/env/seq_lib/` other than `base`, `tx_rx`, `smoke` were searched by `grep`
   for the calls listed in Section 3.1 and not read in full.
