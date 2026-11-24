# Target survey: next checker-conformance targets

Date: 2026-11-23. Status: read-only feasibility survey; no model was built and no tool was run.

## 1. Scope, sources and labels

### 1.1 Question

Which of PATTGEN, SPI Host, CSRNG (OpenTitan) and FeSens openTPU is the next target after PWM,
and what does the port, the docs-only oracle and the bounded search cost for each?

### 1.2 Sources

| Prefix | Source | Access |
|---|---|---|
| `OT/` | `third_party/opentitan/hw/` at lowRISC/opentitan@d19cc6e43ed1cd0756fa574c2fc1fa9259a2bdbd (`git rev-parse HEAD` confirmed) | local sparse checkout, read only |
| `CS/` | `hw/ip/csrng/` at the same commit | GitHub contents API; not in the sparse checkout |
| `TPU/` | FeSens/openTPU@d84db55712aba0d40811d7762cb052f05d55b7e5 (branch `main`, pushed 2026-11-11) | shallow clone in `/tmp/opentpu_survey`, deleted after reading |

Line numbers refer to the files at these commits.

### 1.3 Labels

1. A statement with a `file:line` citation is *verified by inspection*: the cited text was read.
   No statement in this document is verified by execution.
2. A statement marked **HYPOTHESIS** is a conjecture about checker behaviour. Each carries the
   test that decides it. Under `AGENTS.md` Section 3.1 it becomes a result only after replay
   through the real UVM classes.
3. Effort figures are estimates, scaled from the PWM port: 832 source lines (monitor 222,
   scoreboard 610) became a 468-line SystemVerilog checker model, a 542-line Python model and a
   385-line oracle (`wc -l` on `checker_models/` and `spec/`). The elapsed cost of the PWM port
   is not recorded in the files read.

### 1.4 Not checked

1. Chip-level testbenches under `hw/top_*` (not in the sparse checkout). Statements of the form
   "never set" are scoped to `OT/ip/<ip>/dv` and `OT/dv/sv/<agent>`.
2. The RTL of SPI Host and CSRNG beyond port lists. PATTGEN RTL was read for counter widths only.
3. The prior-art paper's per-IP findings. No hypothesis below is taken from it.

## 2. PATTGEN

### 2.1 Checker architecture

| Element | Fact | Citation |
|---|---|---|
| Monitor | `pattgen_monitor`, one thread per channel; samples `pda_tx` on the `pcl_tx` edge selected by polarity | `OT/dv/sv/pattgen_agent/pattgen_monitor.sv:41-88,122-143,172-178` |
| Item | `pattgen_item`: one field, `bit data_q[$]` | `OT/dv/sv/pattgen_agent/pattgen_item.sv:6` |
| Interface | `clk_i`, `rst_ni`, `pda_tx[1:0]`, `pcl_tx[1:0]`; no clocking block | `OT/dv/sv/pattgen_agent/pattgen_if.sv:8-13` |
| Pins bound | Four DUT outputs only; no DUT-internal signal | `OT/ip/pattgen/dv/tb.sv:60-63` |
| Prediction | Expected bit queue built from the RAL mirror of TL writes: `data[l]` for `l <= len`, repeated `reps+1` times | `OT/ip/pattgen/dv/env/pattgen_scoreboard.sv:117-144,275-279` |
| Compare | `dut_item.compare(exp_item)` per channel, FIFO order | `pattgen_scoreboard.sv:254-260` |
| End of test | Leftover expected items and FIFO contents raise an error | `pattgen_scoreboard.sv:75-78` |

Reference sources:

1. The expected data derives from stimulus (TL writes), not from the DUT.
2. The *moment* an expected item is created derives from the DUT: `stop` is the value of
   `INTR_STATE.done_chX` read back over TL (`pattgen_scoreboard.sv:204-211`), and the item exists
   only when `start && stop` (`:269`).
3. The monitor's bit count, polarity and publish trigger are not observed from pins. The sequence
   writes `cfg.length`, `cfg.polarity` (`OT/ip/pattgen/dv/env/seq_lib/pattgen_base_vseq.sv:458-462`)
   and `cfg.channel_done` (`:303,315,327`) after it reads `INTR_STATE`. The monitor publishes only
   on `channel_done` (`pattgen_monitor.sv:68-72`).
4. No DUT-internal signal is used as reference. The DUT's own interrupt status register is used
   as the end-of-pattern reference (item 2): this is oracle anchoring through a CSR.

### 2.2 Code to port

| File | Lines | Constructs |
|---|---|---|
| `pattgen_monitor.sv` | 179 | nested `fork/join_any/disable fork`, raw `@(posedge/negedge pcl_tx)` (asynchronous to any clocking block), unbounded queue, `wait` on sequence-written flags |
| `pattgen_scoreboard.sv` | 297 | `uvm_tlm_analysis_fifo` x2, queue of items x2, RAL mirror reads, one `fork ... wait_clks(1)` |
| `pattgen_channel_cfg.sv` | 58 | plain fields |
| `pattgen_base_vseq.sv` (parts that write monitor configuration) | about 120 of 477 | `csr_update`, flag writes |

No DPI, no associative arrays, one clock, no clocking blocks.

Abstraction required:

1. Replace the bit queue (up to 64 x 1024 = 65,536 bits) by a streamed comparison: observed bit
   *n* is compared with `data[n mod (len+1)]` and a mismatch flag is latched until the publish
   point. Element-wise queue comparison plus a length comparison is equivalent.
2. Convert the edge-triggered sampling to the synchronous sampling convention: an edge on trace
   line *i* is `pcl[i-1] != pcl[i]`. Whether the monitor reads `pda` of line *i* or *i-1* at that
   edge is a scheduling-region question and is the first item for the replay engine.
3. Model the end-of-test queue checks (`:75-78`) as a final-step check. The PWM port had no
   equivalent.
4. Abstract the TL sequence to three events per pattern: enable rise, `INTR_STATE` read
   returning done, enable fall.

### 2.3 Documentation for a docs-only oracle

| Document | Lines | Content |
|---|---|---|
| `OT/ip/pattgen/doc/theory_of_operation.md` | 60 | FSM states, three nested counters, frequency formula `f = f_clk / (2 (CLK_RATIO+1))` (`:40`), `bit_cnt` advances on the falling edge of `pcl_int` (`:44`), END state drives inactive levels and raises the interrupt (`:51-52`), writes ignored while enabled (`:8-10`) |
| `OT/ip/pattgen/doc/programmers_guide.md` | 63 | two wavejson diagrams: polarity (`:15-26`), inactive level (`:47-59`); LSB-first order across `DATA_CHx_0/1` (`:31-32`) |
| `OT/ip/pattgen/data/pattgen.hjson` | 251 | field widths: `CLK_RATIO` 32 bits, `LEN` 6, `REPS` 10, `DATA` 64 |
| `OT/ip/pattgen/doc/registers.md`, `interfaces.md` | 215, 45 | generated register and pin tables |

Precision: pin-level behaviour is defined for the clock rate, the data ordering, the sampling
edge and the idle levels. Not defined: the delay from the enable write to the first `pcl` edge,
the exact cycle of the done interrupt relative to the last bit, and the `pda` value between the
last bit and END. These become entries in an ambiguities file, as for PWM.

### 2.4 Candidate blind spots

| ID | Statement | Citation | Deciding test |
|---|---|---|---|
| PG-1 | **HYPOTHESIS**: the `pcl` period is unchecked. The only period check, `mon_pcl`, waits on `cfg.chk_prediv`, and no file in the pattgen DV tree or agent sets `chk_prediv` or `cfg.div`. | `pattgen_monitor.sv:150-168`; `pattgen_agent_cfg.sv:18,22`; grep over `OT/ip/pattgen/dv`, `OT/dv/sv/pattgen_agent` | Trace with a doubled `pcl` period and correct data; expect ACCEPT |
| PG-2 | **HYPOTHESIS**: bits clocked out after the expected length and before the sequence sets `channel_done` are not observed; the monitor is blocked in `wait(cfg.channel_done)`. | `pattgen_monitor.sv:65-68` | Trace with `(len+1)(reps+1)+k` bits before done; expect ACCEPT |
| PG-3 | **HYPOTHESIS**: the idle levels of `pda` and `pcl` are unchecked in every regression test. The scoreboard does not model `INACTIVE_LEVEL_*`; the one test that randomises it disables the scoreboard. | `pattgen_channel_cfg.sv:21-25`; `pattgen_inactive_level_vseq.sv:13` | Trace with wrong END-state levels; expect ACCEPT |
| PG-4 | The sequence never writes `INACTIVE_LEVEL_PDA`: `pda_fld` is fetched under the name `inactive_level_pcl_ch%0d`. Verified by inspection. **HYPOTHESIS**: the PDA idle level is therefore unstimulated as well as unchecked. | `pattgen_base_vseq.sv:172-173` | Read a waveform of `pattgen_inactive_level` |
| PG-5 | **HYPOTHESIS**: `pda` between sampling edges, the `pcl` duty cycle and the initial `pcl` level are unchecked; only one edge per bit is sampled. | `pattgen_monitor.sv:131-132,172-178` | Trace with a `pda` glitch away from the sampling edge; expect ACCEPT |
| PG-6 | **HYPOTHESIS**: the interrupt pin is unchecked by the scoreboard. `intr_exp` is updated but compared with nothing; `INTR_STATE` reads bypass the mirror check. | `pattgen_scoreboard.sv:169,186,202,212-218` | Trace with the done interrupt early by N cycles; expect ACCEPT if all bits were already sampled |
| PG-7 | **HYPOTHESIS** (false alarm): the scoreboard applies every configuration write to its model regardless of enable, while the documentation states that writes to an enabled channel have no effect. | `pattgen_scoreboard.sv:117-144`; `theory_of_operation.md:8-10` | Trace with a `DATA` write during an active pattern and documentation-conformant output; expect REJECT |
| PG-8 | **HYPOTHESIS**: a pattern with an injected early disable is unchecked on both sides (monitor drops, scoreboard drops). | `pattgen_monitor.sv:70,103-109`; `pattgen_scoreboard.sv:159-163,283-284` | Trace with wrong bits before an early disable; expect ACCEPT |

### 2.5 Observation boundary

Single channel, single transaction (one enable-to-disable pattern), with a second pattern in v2
to exercise the item boundary of PG-2. Pins: `pda`, `pcl`, done interrupt. Configuration:
`PREDIV`, `LEN`, `REPS`, `DATA`, `POLARITY`, `INACTIVE_LEVEL_PCL/PDA`. Draft port list in
Section 7.2.

### 2.6 Tractability risks

1. Depth: a pattern lasts `2 (prediv+1)(len+1)(reps+1)` cycles. With `prediv <= 2`, `len <= 3`,
   `reps <= 1` this is at most 48 cycles; a bound of 64 covers one pattern and its END state.
2. The RTL counters are 32, 6 and 10 bits wide (`OT/ip/pattgen/rtl/pattgen_chan.sv:28-38`); the
   harness constrains the configuration, as the PWM harness constrains `clk_div`.
3. No arithmetic beyond counters and a 64-to-1 multiplexer. No risk identified.

## 3. SPI Host

### 3.1 Checker architecture

| Element | Fact | Citation |
|---|---|---|
| Monitor | `spi_monitor` (shared with spi_device). The scoreboard uses only the *plain sampling* path: one `spi_item` per CSB assertion, `sio[3:0]` pushed at every sampling edge | `OT/dv/sv/spi_agent/spi_monitor.sv:50,62,126-135`; `OT/ip/spi_host/dv/env/spi_host_env.sv:37-40` |
| Sampling edge | Chosen from `sck_polarity/sck_phase`, written by the sequence | `OT/dv/sv/spi_agent/spi_agent_cfg.sv:111-130`; `OT/ip/spi_host/dv/env/seq_lib/spi_host_base_vseq.sv:488-489` |
| TX prediction | `spi_segment_item` built from TXFIFO-window writes and the COMMAND write | `OT/ip/spi_host/dv/env/spi_host_scoreboard.sv:505-549,656-684` |
| TX compare | Per byte: bus sample decoded by the expected segment's speed and direction, compared with expected TX data | `spi_host_scoreboard.sv:300-350` |
| RX compare | Bytes sampled on the bus against bytes read from the RXFIFO window over TL, four at a time, zero-padded per segment | `spi_host_scoreboard.sv:209-237,347-357,563-572` |
| CSID | Active CSB index against `CSID` | `spi_host_scoreboard.sv:319-321` |
| Timing checks | `check_csn_idle`, `check_csn_lead`, `check_csaat` (trail); real-time `#` delays derived from `CLKDIV` and the clock period | `spi_host_scoreboard.sv:103-186,388-468,487` |
| Bound SVA | `spi_host_data_stable_sva` on DUT pins | `OT/ip/spi_host/dv/sva/spi_host_bind.sv:24-33` |

Reference sources:

1. TX: stimulus against pins. RX: pins against the DUT's RXFIFO read data. Both are independent
   comparisons.
2. **DUT state used as the checker's reference**: `check_csaat` reads `STATUS.txstall/rxstall`
   by backdoor each cycle and discounts the cycle when either is set
   (`spi_host_scoreboard.sv:404,416-431`). `CONTROL` handling reads `STATUS.active` by backdoor
   (`:609`).
3. **DUT-internal signal bound into the testbench**: `spi_host_fsm_if` is bound into
   `dut.u_spi_core` and *forces* `u_fsm.clk_cntr_d` in fast mode
   (`OT/ip/spi_host/dv/tb.sv:126`; `OT/ip/spi_host/dv/spi_host_fsm_if.sv:15-24`). The three timing
   checks are skipped while `fast_mode` is set (`spi_host_scoreboard.sv:114,147,363`).
4. The testbench merges `cio_sd_o` and `cio_sd_en_o` into a tri-state `sio` with pull-ups
   (`tb.sv:108-109`); the scoreboard never sees the output enables separately.

### 3.2 Code to port

| File | Lines | Portion needed |
|---|---|---|
| `spi_host_scoreboard.sv` | 833 | about 600 (coverage and logging excluded) |
| `spi_monitor.sv` | 425 | about 90 (`collect_trans` frame, `plain_sampling`); flash and TPM modes excluded |
| `spi_agent_cfg.sv` | 239 | `wait_sck_edge`, 24 lines |
| `spi_segment_item.sv`, `spi_transaction_item.sv` | 172, 168 | field definitions |
| `tb.sv` | 160 | tri-state and CSB glue, about 15 lines |

Constructs: three queues plus one TLM FIFO; five concurrent threads under `DV_SPINWAIT_EXIT`
(`:87-96`); `fork/join_any/disable fork` in two timing checks; `#(n * 1ps)` real-time delays
(`:121,162,439,442`); `$time` arithmetic (`:153,163,173`); backdoor CSR reads; a detached
`check_csaat` thread per segment (`:364-368`). No DPI. Two clock domains at the boundary: the
core clock and the DUT-generated `SCK`, on whose edges the monitor is triggered.

Abstraction required:

1. Express every `#` delay in core-clock cycles. `spi_clk_half_period` equals
   `(clkdiv+1) * clk_period` (`:487`), so a quarter period is a whole number of cycles only for
   odd `clkdiv`; for `clkdiv = 0` the quarter-period delays fall between clock edges and need a
   half-cycle sampling model. This is the main fidelity risk of the port.
2. Bound the queues: one or two segments, one to two bytes each.
3. Replace TL traffic by an event interface: TXFIFO bytes, COMMAND, RXFIFO reads with data.
4. Provide `txstall`, `rxstall` and `active` as trace inputs (DUT-reported), in the same role as
   `start_cntr` in the PWM interface.

### 3.3 Documentation for a docs-only oracle

| Document | Lines | Content |
|---|---|---|
| `OT/ip/spi_host/doc/theory_of_operation.md` | 1336 | about 20 wavejson diagrams; clock divider formula (`:232`); chip-select timing with explicit "minimum (CSNLEAD+1)", "minimum (CSNTRAIL+1)", "minimum (CSNIDLE+1)" annotations (`:255-266`); CPOL/CPHA and full-cycle sampling (`:283-320`); byte order and zero padding (`:395-490`); FSM states and counters (`:865-1237`); stall analysis (`:1241-1336`) |
| `OT/ip/spi_host/data/spi_host.hjson` | 683 | field semantics, including `COMMAND.LEN` |
| `OT/ip/spi_host/doc/programmers_guide.md` | 179 | usage sequences |

Precision: the most precisely documented of the three IPs at pin level. The "Design Details"
half (`:660` onward) describes the implementation, so an oracle author reading it is exposed to
RTL structure; the oracle brief restricts the author to `:1-660` plus the hjson, or records the
exposure as in `SELF_REVIEW_01` M1.

### 3.4 Candidate blind spots

| ID | Statement | Citation | Deciding test |
|---|---|---|---|
| SH-1 | **HYPOTHESIS**: `check_csn_lead` enforces the wrong bound direction. It rejects when the measured lead exceeds `csnlead+1` half cycles; the documentation gives `CSNLEAD+1` as a minimum. A short lead is accepted (escape) and a longer, documentation-legal lead is rejected (false alarm). | `spi_host_scoreboard.sv:173-180`; `theory_of_operation.md:257,266` | Two traces: lead of zero half cycles, lead of `csnlead+3`; expect ACCEPT and REJECT |
| SH-2 | **HYPOTHESIS**: `check_csaat` checks only that CSB has risen by the end of a window of `(csntrail+2)(clkdiv+1)+1` cycles; a trail shorter than `CSNTRAIL+1` is accepted. | `spi_host_scoreboard.sv:389-390,424-426,445-447`; `theory_of_operation.md:259,266` | Trace with CSB rising on the last sampling edge; expect ACCEPT |
| SH-3 | **HYPOTHESIS**: the SCK period and duty cycle are unchecked. `spi_clk_half_period` is used only to size delays and to scale the lead measurement. | `spi_host_scoreboard.sv:34,118,161,173,439-442,487` | Trace with SCK at half the configured period and correct data; expect ACCEPT |
| SH-4 | **HYPOTHESIS**: a DUT that reports `txstall` or `rxstall` extends the trail window without bound, because each stalled cycle is not counted. | `spi_host_scoreboard.sv:416-431` | Trace with CSB held low and `txstall=1` for N cycles; expect ACCEPT for every N |
| SH-5 | **HYPOTHESIS**: the output enables `cio_sd_en_o` are unchecked. An undriven line reads as 1 through the pull-up, so all-ones data with the enable low is accepted. | `tb.sv:108-109`; `spi_host_scoreboard.sv:273-285` | Mutant with `sd_en[0]` stuck low and TX data `0xFF`; expect pass |
| SH-6 | **HYPOTHESIS**: `STATUS`, `ERROR_STATUS` and `INTR_STATE` values are captured for coverage and compared with nothing in the scoreboard; four error and event tests run with the scoreboard disabled. | `spi_host_scoreboard.sv:41-51,748-801`; `OT/ip/spi_host/dv/spi_host_sim_cfg.hjson:79-97` | Mutant on a status bit; observe which test, if any, fails and by which check |
| SH-7 | **HYPOTHESIS**: samples left in `plain_data_q` at CSB deassertion are discarded; `plain_item` is replaced at the next CSB assertion without an emptiness check. Extra clocked bits at the end of a transaction are detected only by the two-edge thread in `check_csaat`, which does not fire for `csaat=1` or in fast mode. | `spi_host_scoreboard.sv:199-205,450-459,363` | Trace with one extra SCK pulse after the last byte of a `csaat=1` segment followed by CSB high; expect ACCEPT |
| SH-8 | The segment tally compares two counters incremented in the same loop iteration, and software reset zeroes both (TODO #18886). Verified by inspection. **HYPOTHESIS**: the tally detects only a segment in flight at end of test. | `spi_host_scoreboard.sv:312,371,620-634,820-822` | Not a pin-level query; code reading is sufficient |

### 3.5 Observation boundary

Pins: `sck`, `csb[0]`, `sd_o[3:0]`, `sd_en[3:0]`, `sd_i[3:0]`. DUT-reported: `txstall`,
`rxstall`, RXFIFO read data. Configuration: `CONFIGOPTS` (`cpol`, `cpha`, `fullcyc`, `csnlead`,
`csntrail`, `csnidle`, `clkdiv`), one `COMMAND` (`len`, `csaat`, `speed`, `direction`), `CSID`,
TX bytes. v1: one transaction of one segment, Standard speed, static `CONFIGOPTS`. v2: two
segments with `csaat` to reach SH-7 and the idle check.

### 3.6 Tractability risks

1. Depth: one byte in Standard mode takes `16 (clkdiv+1)` cycles plus lead, trail and idle. With
   `clkdiv <= 1`, `csn* <= 1`, one byte: about 50 cycles. Two bytes or Quad speed stay under 100.
2. `clkdiv` is 16 bits and `len` is up to 20 bits in the register map; both are constrained to
   small values.
3. The checker's real-time delays (Section 3.2, item 1) force either a restriction to odd
   `clkdiv` or a double-rate model clock. The second doubles the depth.
4. Data width is 8 bits per byte; no arithmetic. SAT difficulty is low; the cost is model size
   and the number of concurrent checker threads.

## 4. CSRNG

### 4.1 Checker architecture

| Element | Fact | Citation |
|---|---|---|
| Agents | One `csrng_agent` per hardware application interface (EDN side); one `push_pull_agent` for the entropy source | `CS/dv/env/csrng_env.sv:42-45`; `CS/dv/tb.sv:55-58,98-103` |
| Item | `csrng_item`: `acmd`, `clen`, `flags`, `glen`, `cmd_data_q`, `genbits_q`, `fips_q`, `status` | `OT/dv/sv/csrng_agent/csrng_monitor.sv:60-93` |
| Software interface | Items assembled inside the scoreboard from `CMD_REQ` writes and `GENBITS` reads | `CS/dv/env/csrng_scoreboard.sv:233-266,292-331` |
| Reference model | CTR_DRBG instantiate, reseed, generate, update, uninstantiate written in SystemVerilog inside the scoreboard; AES-256 block encryption through DPI (`sv_dpi_aes_crypt_block`) | `csrng_scoreboard.sv:446-598` |
| Compare | Generated blocks and FIPS flag per block; command status; optional internal state read through `INT_STATE_VAL` | `csrng_scoreboard.sv:643,678-680,285`; `CS/dv/env/csrng_env_cfg.sv:309-369` |

Reference sources:

1. Generated bits: an independent reference model (DPI AES) against pins and CSR reads.
2. **DUT-internal signal used as the checker's reference**: the scoreboard reads
   `tb.dut.u_csrng_core.cmd_arb_idx_q` with `uvm_hdl_read` to decide which application instance a
   monitored entropy seed belongs to (`csrng_scoreboard.sv:603,617-619`).
3. **DUT state by backdoor**: `GENBITS_VLD` gates whether a `GENBITS` read is traced
   (`:298-301`); `CTRL.ENABLE` ends the wait for a seed (`:148-151`); `INT_STATE_READ_ENABLE`
   (`:362`).
4. Interrupt pins are compared with the DUT's own `INTR_STATE` read data (`:198`): an anchored
   comparison. The comparison runs only when `cov_vif.en_full_cov` is set (`:194`).

### 4.2 Code to port

| File | Lines |
|---|---|
| `CS/dv/env/csrng_scoreboard.sv` | 707 |
| `OT/dv/sv/csrng_agent/csrng_monitor.sv` | 162 |
| `OT/dv/sv/push_pull_agent/push_pull_monitor.sv` | 162 |
| `CS/dv/env/csrng_env_cfg.sv` (`check_internal_state`, model state) | about 80 of 425 |
| AES C model behind the DPI | not sized |

Constructs: dynamic arrays of queues per application instance; one DPI call; `uvm_hdl_read`;
`csr_spinwait` by backdoor; `DV_SPINWAIT` with fork; clocking blocks (`OT/dv/sv/csrng_agent/csrng_if.sv:52-62`); one
clock. 384-bit seed and 128-bit block datapaths.

Abstraction required: the AES call is replaced by an uninterpreted function (Section 4.6); the
application-instance arrays are reduced to one hardware instance and optionally the software
instance; TL traffic is reduced to command words and `GENBITS` reads.

### 4.3 Documentation for a docs-only oracle

| Document | Size | Content |
|---|---|---|
| `CS/doc/theory_of_operation.md` | 463 lines | command header fields (`:141-197`), command descriptions (`:198-285`), response and error statuses (`:286-296`), `genbits` valid/ready rules (`:328-349`), six wavejson handshake diagrams (`:356-453`) |
| `CS/README.md` | 128 lines | CTR_DRBG per NIST SP 800-90A, no derivation function (`:34,49`) |
| `CS/doc/interfaces.md` | 70 lines | pin table; `lc_hw_debug_en_i` selects a seed diversification value (`:66`) |
| `CS/data/csrng.hjson`, `registers.md` | 47 kB, 64 kB | register semantics |

Precision: transaction-level behaviour (command sequencing, status codes, handshake rules) is
defined. The numerical function is defined by reference to an external standard. Cycle-level
latency is not defined; the waveforms show ordering, not counts.

### 4.4 Candidate blind spots

| ID | Statement | Citation | Deciding test |
|---|---|---|---|
| CS-1 | **HYPOTHESIS**: seed-to-instance attribution follows the DUT's arbiter register, so an arbitration fault that hands a seed to the wrong instance moves the reference with the fault. | `csrng_scoreboard.sv:603,617-619` | Mutant that swaps the arbiter index for two concurrent reseeds |
| CS-2 | **HYPOTHESIS**: a `GENBITS` read with `GENBITS_VLD=0` falls through to the generic mirror check, and the mirror is updated to the previous read value on every read, so a DUT that returns the previous word again is accepted. | `csrng_scoreboard.sv:298-302,424-430` | Replay: two `GENBITS` reads with valid low returning the last valid word |
| CS-3 | **HYPOTHESIS**: the expected command status lags by one command. The status of item N is compared at `:643` before the model processes item N at `:651-703`, where the error status for N is computed; the status variable is restored to success only by disable or reset. | `csrng_scoreboard.sv:134,643,469,505,531,564-570` | Replay: Instantiate twice on one hardware instance, then a valid command |
| CS-4 | **HYPOTHESIS**: the hardware-interface monitor counts rising edges of `genbits_valid`, not valid-and-ready handshakes. Back-to-back valid words without a low cycle are under-counted (false alarm on a documentation-legal stream). | `csrng_monitor.sv:78-82`; `theory_of_operation.md:348-349` | Replay: two blocks with `genbits_valid` held high |
| CS-5 | **HYPOTHESIS**: nothing is checked at end of test; pending commands, seeds and predicted blocks are dropped (TODO #19031). | `csrng_scoreboard.sv:440-443` | Replay: a Generate that is never acknowledged |
| CS-6 | **HYPOTHESIS**: `RESEED_COUNTER_*`, `GENBITS_VLD`, `INT_STATE_STS`, `MAIN_SM_STATE` and `SW_CMD_STS` without ack are read without any comparison; the Generate-abort feature is not modelled (TODO #31972). | `csrng_scoreboard.sv:270-290,374-384,396-398,416-418` | Mutants on each register |
| CS-7 | **HYPOTHESIS**: a disable flushes all pending expectations, so wrong output in the cycles around a disable is unchecked. | `csrng_scoreboard.sv:121-135,226-230` | Trace with a wrong block one cycle before disable |
| CS-8 | **HYPOTHESIS**: the interrupt pin check is inactive unless full coverage is enabled, and when active it compares pins with the DUT's own register. | `csrng_scoreboard.sv:193-199` | Check `en_full_cov` in the regression configuration |

### 4.5 Observation boundary

One hardware application interface: `csrng_req_valid/ready/bus[31:0]`, `csrng_rsp_ack/sts`,
`genbits_valid/ready/bus[127:0]/fips`; the entropy interface `valid/ready/data[384:0]`; the
DUT-reported arbiter index. Stream of two to four commands (Instantiate, Generate, Reseed,
Uninstantiate), `clen = 0`, `glen = 1`.

### 4.6 Tractability risks

1. **A functional-equivalence oracle is infeasible.** With a 384-bit seed and a 128-bit block,
   each update call in the scoreboard model performs three AES-256 encryptions (`:471-486`);
   Instantiate costs three, and a one-block Generate costs four (`:587,596`). Bit-level BMC
   through AES-256 with free keys does not terminate in practical time, and an oracle that
   re-implements CTR_DRBG from NIST SP 800-90A is a second cipher implementation, not a
   documentation-derived property set.
2. The meaningful restricted class is **control conformance with the cipher abstracted**:
   `block_encrypt(key, v)` becomes an uninterpreted function, realised as a shared free input
   consumed by both sides of the product machine under a functional-consistency constraint.
   Properties in this class: command sequencing and status codes (CS-3), handshake counting
   (CS-4), which seed feeds which instance (CS-1), counter increment and reseed-interval logic,
   which block index is compared with which prediction, FIPS flag propagation, disable and
   end-of-test behaviour (CS-5, CS-7), CSR read checks (CS-2, CS-6).
3. Latency: the DUT's AES takes tens of cycles per block; the product machine has no DUT, so
   latency is a free input and does not add depth.
4. Width: 384-bit and 128-bit buses carried symbolically. With the cipher abstracted these are
   wires and XORs; cost is linear.

## 5. FeSens openTPU

### 5.1 Design

An LLM inference accelerator: a sequencer issuing 8-word instructions to a DMA unit, an int8
systolic matrix unit, an fp32 vector unit and a quantizer, per slice, with DRAM and a scratch
memory (`TPU/docs/isa.md:7-28`; `TPU/README.md` section "How it works"). 71 SystemVerilog files
under `TPU/rtl`, 37,841 lines across the `.sv` and `.v` files there. Targets: Kintex-7 and VU9P
boards, and a NanGate45 ASIC flow. Apache-2.0. Repository size 21 MB (API), 1,138 files.

### 5.2 Verification that exists

| Layer | Mechanism | Compared against | Citation |
|---|---|---|---|
| RTL against ISA simulator | Verilator runs the RTL on a program and memory image; final DRAM and scratch-memory contents are compared with `numpy.array_equal` against the Python ISA simulator's final state | `opentpu/isasim.py` (1,438 lines) | `TPU/opentpu/rtlsim.py:427-438`; `TPU/tests/test_fp_rtl.py:16-21` |
| fp32 unit | Vector files through `tb_fp.sv`; bit equality with `opentpu/fp32.py` and, for add and mul, with the host's IEEE arithmetic | `opentpu/fp32.py`, NumPy | `TPU/tests/test_fp.py:204,405`; `TPU/tests/test_fp_rtl.py:184` |
| ISA simulator against mathematics | float64 NumPy kernels, described in the file as "the math, not the hardware numerics"; Hugging Face tokens for whole models | `opentpu/reference.py` (66 lines), transformers | `TPU/opentpu/reference.py:1`; `TPU/docs/status.md:5-8` |
| ISA simulator against a second implementation | Port of the simulator to the Bend language; 79 word-level laws, 7 program laws stated "from docs/isa.md" and machine-checked; 15,463 differential runs; two defects found in the Python simulator | `bend/sim.bend`, `bend/LAWS.bend` | `TPU/docs/bend.md:3-8,22-45`; `TPU/bend/LAWS.bend:1-4` |
| Card against simulator | Token and logit equality on hardware | ISA simulator | `TPU/README.md` section "Results" |

Counts: 43 test files reference `rtlsim`, 69 reference `isasim` (`grep -l` over `TPU/tests`).
39 Verilator testbench and model files in `TPU/sim/verilator`. No SystemVerilog assertion
properties and no SymbiYosys flow: a grep for `assert property`, `SymbiYosys`, `sby` and
`formal` over `.sv`, `.py`, `.md` and Makefiles matched one README. `TPU/docs/scoreboard.md` is
an analytic performance estimator, not a checker.

There is no monitor and no scoreboard in the UVM sense. The only accept/reject logic is exact
equality of end-of-run memory images. The reference is the ISA simulator.

### 5.3 Documentation as specification source

`TPU/docs/isa.md` (1,004 lines) declares itself "the contract between the compiler, the
bit-exact instruction-set simulator and the RTL" (`:3-5`). It defines the machine model,
instruction encodings and the fp32 semantics, including rounding, flush-to-zero and NaN rules
(`:90-109`). Parts of it are descriptive of the implementation: "the hardware's behaviour, which
opentpu/fp32.py models" (`:105`). About 60 further design notes exist under `TPU/docs`.

### 5.4 Toolchain

Python 3.10 or later with numpy and textual (`TPU/pyproject.toml`); pytest, torch and
transformers for the model tests; Verilator 5 for the RTL tests (`TPU/README.md` section "Try
it"); Yosys and OpenROAD for the ASIC flow; Vivado for bitstreams; Bend 2.0.38 for `bend/`.
The RTL unit tests need only Python, numpy and Verilator, all open source.

### 5.5 Is the checker-conformance question well-posed?

1. Not in the project's form. The checker's decision function is bit equality with a reference
   run; a port of it to synthesizable logic is a comparator, and its conformance to the
   documentation is trivially that of the reference.
2. The well-posed question is **reference-model conformance**: does `opentpu/isasim.py` (with
   `fp32.py`) agree with `docs/isa.md` on every program within a bound? The artifact under
   verification is the simulator; the oracle is written from `docs/isa.md` alone.
3. A second well-posed question is **observation completeness**: which RTL behaviours leave the
   final memory images unchanged and are therefore invisible to the comparison (for example
   transient writes later overwritten, or state outside DRAM and scratch memory). The ISA
   contract defines only memory contents as observable (`isa.md:3-5`), so most such behaviours
   are legal by construction.
4. Expected yield is reduced by existing work: the Bend port already states laws from
   `docs/isa.md`, proves them, and reports two simulator defects.
5. Tractable fragment for BMC: fp32 `add`, flush-to-zero, compare and the sequencer's `ADDI` and
   `LOOP` semantics. fp32 `mul` contains a 24 x 24 multiplier; equivalence of two independently
   written multipliers is hard for SAT. **HYPOTHESIS**: `mul` requires an 8- or 12-bit mantissa
   parametrisation to close. Test: SBY run on a parametrised pair.
6. The simulator is Python, not SystemVerilog. A synthesizable port of the fragment is a new
   artifact whose fidelity link (port against `isasim.py`) is established by differential
   testing, as the PWM Python model is cross-checked against its SystemVerilog port.

## 6. Ranked recommendation

Effort is agent working days for the checker port, its Python twin, the replay harness
adaptation and the oracle. S: up to 3. M: 4 to 7. L: 8 or more. All figures are estimates.

| Order | Target | Porting effort | Oracle derivability | BMC tractability | Expected yield |
|---|---|---|---|---|---|
| 1 | PATTGEN | S (2 to 3 days). 476 lines of monitor and scoreboard, one clock, no DPI. | High. Counter semantics, frequency formula, polarity and idle-level waveforms are stated; three timing points are undefined and go to the ambiguities file. | High. 64-cycle bound with `prediv <= 2`, `len <= 3`, `reps <= 1`. | Medium to high. Eight candidates; PG-1, PG-2, PG-3 are pin-level escapes reachable in one pattern. |
| 2 | SPI Host | L (8 to 12 days). About 700 lines, five concurrent threads, real-time delays, stall inputs. | High for `theory_of_operation.md:1-660`; the remainder exposes the oracle author to implementation detail. | Medium. 50 to 100 cycles for one byte; quarter-period delays need a double-rate clock for even `clkdiv`. | High. SH-1 is a bound-direction disagreement between checker and documentation, yielding both an escape and a false alarm. |
| 3 | CSRNG | L (10 to 15 days) for the control-conformance class only. | Medium. Protocol and status behaviour derivable; numerical function defined by an external standard. | Low for functional equivalence (infeasible); medium with the cipher as an uninterpreted function. | Medium. CS-2, CS-3, CS-4 are decidable by replay alone, before any formal model exists. |
| 4 | openTPU | M (5 to 8 days) for the fp32 and sequencer fragment of the simulator. | Medium. `docs/isa.md` is precise and partly describes the implementation. | Medium for add and control; low for full-width multiply. | Low to medium. The question changes to reference-model conformance, and the Bend laws cover part of it. |

Reasons for the order:

1. PATTGEN reuses the PWM harness shape (static configuration, one enable event, one output
   pin pair) and validates the method on a second IP at the lowest cost.
2. SPI Host has the highest expected yield and the highest porting risk; it follows once the
   replay engine has handled a second monitor.
3. CSRNG's cheapest hypotheses need no formal model; they are scheduled as replay-only
   experiments in parallel with SPI Host.
4. openTPU is a different research question and is scheduled after the three OpenTitan IPs.

## 7. First experiment for PATTGEN

### 7.1 Experiment E-PG-01

1. Objective: decide PG-1, PG-2 and PG-3 for the master checker on one channel and one pattern.
2. Build `checker_models/pattgen_checker_master.sv` and its Python twin from
   `pattgen_monitor.sv`, `pattgen_scoreboard.sv` and the configuration writes at
   `pattgen_base_vseq.sv:458-462`, with a fidelity file in the form of
   `checker_models/FIDELITY.md`.
3. Build `spec/pattgen_spec_oracle.sv` from `OT/ip/pattgen/doc/*.md` and
   `OT/ip/pattgen/data/pattgen.hjson` only. Initial requirement set: R1 `pcl` half period equals
   `prediv+1` cycles while active; R2 bit *n* on `pda` equals `data[n mod (len+1)]`, stable
   across the sampling edge; R3 exactly `(len+1)(reps+1)` sampling edges per pattern; R4 idle
   levels equal `inactive_level_*` when disabled and after the last bit; R5 `pcl` idle and first
   edge follow `polarity`; R6 done is raised after the last bit and not before.
4. Queries, SBY BMC at depth 64 with `prediv <= 2`, `len <= 3`, `reps <= 1`:
   - Q1 escape on R1 alone: `req_viol[R1] && !chk_err` at the final step. Prediction under PG-1:
     reachable.
   - Q2 escape on R3: extra sampling edges before `done_seen`. Prediction under PG-2: reachable.
   - Q3 escape on R4 with `en_scb` modelled as on. Prediction under PG-3: reachable.
   - Q4 false alarm: `chk_err && !spec_viol`. No prediction.
5. Replay every counterexample through the unmodified `pattgen_monitor` and
   `pattgen_scoreboard`. The replay driver sets `cfg.length`, `cfg.polarity` and
   `cfg.channel_done` at the cycles the trace gives, as the sequence does.
6. Completion criterion: each of Q1 to Q4 has either a replay-confirmed trace or a bounded
   proof with the bounds stated.

### 7.2 Draft interface (v1, single channel, single pattern)

Scenario:

1. Reset, then the configuration below is applied while the channel is disabled and held
   constant.
2. `enable` is `CTRL.ENABLE_CH0.q`. It is low after reset, rises once at a free cycle, and falls
   once at a free cycle not earlier than `done_seen`.
3. `done_seen` is the cycle at which the sequence has read `INTR_STATE.done_ch0 = 1` and sets
   `cfg.channel_done`; the scoreboard creates the expected item on the same read. It is
   constrained to occur at or after the first cycle with `intr_done = 1`.
4. `eot` marks the final step; the checker model applies the end-of-test queue checks there.

```
input  logic        clk,
input  logic        rst_n,
// static configuration (constant after reset; written while the channel is disabled)
input  logic [31:0] prediv,        // PREDIV_CH0.CLK_RATIO (harness constrains to small values)
input  logic [5:0]  len,           // SIZE.LEN_CH0
input  logic [9:0]  reps,          // SIZE.REPS_CH0        (harness constrains to small values)
input  logic [63:0] data,          // {DATA_CH0_1, DATA_CH0_0}
input  logic        polarity,      // CTRL.POLARITY_CH0
input  logic        inact_pcl,     // CTRL.INACTIVE_LEVEL_PCL_CH0
input  logic        inact_pda,     // CTRL.INACTIVE_LEVEL_PDA_CH0
// dynamic
input  logic        enable,        // CTRL.ENABLE_CH0.q (rises once, falls once)
input  logic        intr_done,     // DUT-reported INTR_STATE.done_ch0 (role of start_cntr in PWM)
input  logic        done_seen,     // sequence observed done: monitor publishes, scoreboard predicts
input  logic        eot,           // final step: end-of-test checks apply
input  logic        pcl,           // observed pin cio_pcl0_tx_o
input  logic        pda            // observed pin cio_pda0_tx_o
```

Model-specific outputs follow `harness/INTERFACE.md` unchanged: `spec_viol`, `req_viol[N-1:0]`,
`exp_pda`, `exp_pcl`, `exp_valid` for the oracle; `chk_err`, `n_compared`, `n_ignored`,
`item_valid` for the checker model.

Sampling convention: as in `harness/INTERFACE.md`. One addition is required and is not yet
established: the monitor samples `pda` in the time step of a `pcl` edge without a clocking
block (`pattgen_monitor.sv:131-132,174-176`), so the trace line it reads (line *i* of the edge,
or line *i-1*) is fixed by the first replay run and then recorded as binding.

Trace line columns: `<enable> <intr_done> <done_seen> <eot> <pcl> <pda>`.

Planned v2: a second pattern on the same channel (tests the item boundary and stale
`cfg.length`), a configuration write while enabled (PG-7), and an early disable (PG-8).
