# SPI Host checker-side interface (v1; not to be read by the oracle author)

Date: 2026-11-24. Status: draft from code reading and five Verilator probes; not audited. Readers:
the checker-port builder and the builder of the replay engine and RTL harness. Citation keys are
those of `SCENARIO.md` Section 0. Evidence labels follow `AGENTS.md` Section 3.1.

## 1. Inputs of the checker models and of the replay engine

### 1.1 Ports

The checker models take the ports of `INTERFACE.md` Section 2 with two differences.

1. They do not take `sd_o` and `sd_en`. In the bench the monitor reads `sio`, which is the same
   net as `cio_sd_i` (`mT`:101, 108-110; `eT`:94, 101-103). The models read `sd_i[3:0]` as `sio`.
2. They take the parameters below.

| Parameter | Values | Meaning |
|---|---|---|
| `VERSION` | master, eg | selects the port |
| `EN_SCB` | 1 (default), 0 | `cfg.en_scb`; 0 makes the port inert (`mS`:82; `B/cip_lib/cip_base_scoreboard.sv`:187, 212) |
| `T_PS` | 10000 (default) | `cfg.clk_rst_vif.clk_period_ps`; enters `mS`:487 and through it `mS`:118, 161, 173, 439, 442 |
| `REG_ONLY` | 0 (default), 1 | 1 adds the regression restrictions of Section 4.3 to `scn_oob` |

The trace has no checker-only column. The register-side events of `INTERFACE.md` are the events
the scoreboard consumes, on the same lines, because the bench has one clock and no register CDC
(`SCENARIO.md` Sections 2 and 3.2).

### 1.2 Wiring assumptions (imposed by the product machine, not by the checker port)

| ID | Assumption | Bench construct |
|---|---|---|
| W1 | `sd_en[i]` = 1 implies `sd_i[i]` = `sd_o[i]` | `assign sio[i] = cio_sd_en_o[i] ? cio_sd_o[i] : 'z` (`mT`:108, `eT`:101) |
| W2 | `sd_en[i]` = 0 implies `sd_i[i]` = 1, for `i` in {0, 2, 3} | pull-ups (`mT`:106-109, `eT`:99-102); the device agent drives line 1 only in Standard mode (`spi_agent/spi_device_driver.sv`, master :149) |
| W3 | `sd_en[1]` = 0 implies `sd_i[1]` free under the device assumption of `INTERFACE.md` Section 5; with `REG_ONLY` = 1, `sd_i[1]` = 1 | device agent and pull-up; `SCENARIO.md` Section 3.1 item 8 |
| W4 | `cio_sck_en_o` = `cio_csb_en_o` = 1 from line 0 | `CONTROL.OUTPUT_EN` = 1 in the preamble |

Not representable: contention on a line the IP and the device both drive. The bench produces X
and check C2 fires (`M`:176-178). The models are 2-state; W1 resolves in favour of the IP.

### 1.3 Meaning of the events for the scoreboard

Order of processing inside the time step of the clock edge that starts line *i* (IEEE 1800-2017
scheduling; items 2 and 3 are Questions Q3 to Q5):

1. The pins take the values of line *i* (nonblocking assignments of the DUT flops).
2. Threads waiting on `sck` or `csb` run: the monitor pushes a sample (`M`:131-134); the
   scoreboard's `wait_sck_edge`, `wait(...csb...)`, `@(posedge (&csb))` and `@(negedge (&csb))`
   return.
3. Threads waiting on a clocking block run: `clk_rst_vif.wait_clks` (`@cb`,
   `B/common_ifs/clk_rst_if.sv`:104-113) and the TL monitor (`mon_cb`,
   `B/tl_agent/tl_monitor.sv`:124). A thread that reaches `wait_clks(1)` in step 2 returns in the
   same time step.

| Event on line *i* | Scoreboard action in that time step (step 3) | Citation |
|---|---|---|
| `tx_wr` | bytes of `tx_wdata` with `tx_be[k]` = 1 appended to `host_wr_segment.spi_data`, byte 0 (bits 7:0) first | `mS`:507, 522-528; `eS`:267, 282-288 |
| `cmd_wr` | `len`, `direction`, `mode`, `csaat` (and on master `csid`) copied to `host_wr_segment`; a clone is pushed on `write_segment_q`; `host_wr_segment` is replaced by an empty item | `mS`:656-684; `eS`:413-436 |
| `rx_rd` | the four bytes of `rx_rdata`, bits 7:0 first, pushed as one entry on `read_segment_q` | `mS`:554, 565-571; `eS`:314, 325-331 |
| `eot` | `check_phase` (C10) | `mS`:817-831; `eS`:575-589 |
| `st_txstall`, `st_rxstall` of line *i* | value returned by a backdoor read of `STATUS` executed in the time step that starts line *i* | `mS`:404, 434 |

Preamble, executed by the replay engine and the RTL harness before line 0 and not part of the
trace: reset release; `CONFIGOPTS` write; `CONTROL` write (`SPIEN` = 1, `OUTPUT_EN` = 1); `CSID`
= 0 write; `cfg.m_spi_agent_cfg.sck_polarity[*] = cpol`, `sck_phase[*] = cpha`
(`mV`:353-362, 485-493; `eV`:221-231, 352-359); at least 4 idle cycles. `cfg.tx_stall_check` = 0;
`cfg.force_spi_fsm_vif.fast_mode` = 0 (master).

### 1.4 Real-time delays expressed in trace lines

Pins change at clock edges only. A read executed `d` ps after the edge that starts line *j*
returns line *j* + `ceil(d / T_PS)` - 1 for `d` > 0. A delay that ends exactly on an edge reads
the line before that edge (probe B2, Section 6.2). With `H = (clkdiv + 1) * T_PS` and
`Q = H / 2` (integer division, `mS`:118, 161):

| Construct | Reads | Citation |
|---|---|---|
| `check_csn_idle`, sample `k` = 1 .. `2 (csnidle+1)` after the rising edge of CSB on line *r* | line *r* + `ceil(k (clkdiv+1) / 2)` - 1; the last sample reads line *r* + `(csnidle+1)(clkdiv+1)` - 1 | `mS`:117-126 |
| `check_csn_lead`, `end_time` | time of the start edge of `mS`:190-195 plus `Q`; `start_time` is the time of the falling edge of CSB; both are `$time` values in **ns** | `mS`:153, 159-163 |
| `check_csn_lead`, comparison | `(end_time - start_time) / spi_clk_half_period` with the divisor in **ps**: for a lead of `L` cycles plus `Q` the quotient is `floor((L * T_PS + Q) / 1000 / H)`, which is 0 for every `L` below `1000 (clkdiv+1)` cycles | `mS`:173-174, 487; `SCENARIO.md` Section 2 item 4; probe B, line B3 |
| `check_csaat`, loop | iteration 0 runs in the time step of the last sampling edge (line *s*); the first `wait_clks(1)` returns in the same time step; iteration `n` >= 1 reads line *s* + `n` - 1 | `mS`:401-432; Question Q3 |
| `check_csaat`, final check | after `num_times` waits and `Q`: reads line *s* + `num_times` - 1 + `ceil((clkdiv+1)/2)` - 1 | `mS`:434-448 |

No model needs a half-rate or double-rate clock.

## 2. Outputs of the checker models

| Output | Meaning |
|---|---|
| `chk_err` | Sticky. The real classes would have raised `uvm_error` or `uvm_fatal`, or failed `check_phase`, by now. A fatal error ends the real simulation; the port freezes its other outputs from that line. |
| `n_compared[31:0]` | Number of bytes compared by `compare_tx_trans` (`mS`:333, `eS`:214) plus bytes compared by `compare_rx_trans` (`mS`:223, `eS`:110). |
| `n_ignored[31:0]` | Number of samples pushed by the monitor that no comparison has consumed (samples left in a replaced or final `plain_item`; the `None`-direction pops of `mS`:254 do not occur in v1). |
| `item_valid` | 1 on a line on which the monitor publishes a `plain_item` (falling edge of CSB, `M`:50-62). |
| `err_id[15:0]` | Sticky, one bit per report site: TX mismatch; RX mismatch; RX queue empty (`mS`:219-220); CSID (`mS`:320); idle (`mS`:123); lead count (`mS`:175); lead order (`mS`:183); trail (`mS`:446); clock kept ticking (`mS`:458); end-of-test count (`mS`:820); end-of-test queues (`mS`:824-826); end-of-test `rx_data_q` (`mS`:827). |
| `cfg_oob` | Sticky. A bound of the port is exceeded (Section 4.1). |
| `scn_oob` | Sticky. The trace is outside the modelled scenario (Sections 4.2 and 4.3). |

A formal run assumes `!cfg_oob && !scn_oob` on every line. A verdict on a trace that raises either
flag is not claimed to equal the verdict of the original classes.

## 3. Queries

Evaluated on the `eot` line: `spec_viol && !chk_err` (unsound) and `chk_err && !spec_viol`
(incomplete), each also with `!silent_viol`. A witness of the incomplete query from a machine
without the RTL is a rejection of documentation-legal pin behaviour; it is a *false alarm* in the
sense of `docs/GLOSSARY.md` only if the unmodified RTL produces the trace.

## 4. Bounds and scenario flags

### 4.1 `cfg_oob`

| ID | Condition | Reason |
|---|---|---|
| B1 | `clkdiv` > 1, `csn*` > 3 | counter widths of the port |
| B2 | more than 2 entries in `write_segment_q` or `read_segment_q`; more than 8 bytes in `rx_data_q` | queue depths of the port |
| B3 | more than 40 samples in one `plain_item` | depth of the sample queue (4 bytes plus 8 spare samples) |
| B4 | trace longer than 1000 lines | the quotient of the lead check stays 0 (Section 1.4) |

### 4.2 `scn_oob`, always

| ID | Condition | Why it is outside the scenario |
|---|---|---|
| N1 | any condition O2 to O5 of `INTERFACE.md` Section 6 | not issued by the environment |
| N2 | `cmd_wr` fewer than 2 lines after its `tx_wr`; `tx_wr` of the second command fewer than 2 lines after the first `cmd_wr` | TL accesses take at least 2 cycles each |
| N3 | `csb` = 0 on a line earlier than 1 line after the first `cmd_wr` line | not producible by a design that acts on the command (`SCENARIO.md` Section 3.2); Question Q7 |
| N4 | `eot` with `csb` = 0 on any of the 16 preceding lines | the monitor holds the end of the test while CSB is low (`M`:417-423) and the sequence waits 100 clocks |

### 4.3 `scn_oob`, with `REG_ONLY` = 1

| ID | Condition | Regression fact |
|---|---|---|
| R1 | `cmd_len` != 3 | `SCENARIO.md` Section 3.1 item 3 |
| R2 | `sd_i[1]` = 0 on a line with `csb` = 0 | item 8 |
| R3 | `rx_rd` fewer than 12 lines after the rising edge of `csb` that precedes it | Section 3.2 |
| R4 | `st_txstall` or `st_rxstall` = 1 on any line | Question Q8; removed if Q8 is answered "yes" |

Not detected by any flag; the harness excludes it by construction: a second reset; a write to a
register of the preamble after line 0.

## 5. Questions that must be settled by execution

Each answer is recorded here as binding when the replay engine or the RTL harness has produced
it. Q1 to Q6 and Q9 to Q12 are answered by the replay engine on hand-made traces. Q7, Q8 and Q13
are answered by the RTL harness.

| # | Question | Expected answer, basis | Decides |
|---|---|---|---|
| Q1 | Master: do the five threads run before line 0? `run_phase` waits for `&cio_csb_en_o === 1`, and `check_csn_lead` then waits one clock (`mS`:82-96, 140). | Yes when the preamble ends at least 2 cycles before line 0. By reading. | Whether the first falling edge of CSB is seen by C8. |
| Q2 | State before any `CONFIGOPTS` write: `spi_clk_half_period` = 0 gives a division by zero at `mS`:173 and zero delays at `mS`:121. | Not reachable: the preamble writes `CONFIGOPTS` first. | Preamble order is binding. |
| Q3 | Does the first `wait_clks(1)` of `check_csaat` return in the time step of the last sampling edge? | Yes. IEEE 1800-2017 14.13: the clocking-block event is triggered in the Observed region, after the thread woken by the nonblocking update of `sck` has reached `@cb`. Verilator 5.050 agrees (probe B, lines B4). | The trail window: CSB must be high on a line `<= s + (csntrail+2)(clkdiv+1)`. With the opposite answer the bound is one line larger. The unmodified RTL with `CPHA` = 0 raises CSB exactly on line `s + (csntrail+2)(clkdiv+1)` (`mF`:273-287, 289-294, 477-479), so the answer changes verdicts at the boundary. |
| Q4 | At a sampling edge of `sck` on line *i*, does the monitor read `sd_i` of line *i* or of line *i*-1? | Line *i*, as for PATTGEN (`harness/replay_pattgen/SAMPLING.md`). | TX and RX compare; hypothesis H-16. |
| Q5 | At the last sampling edge of a byte, is the result independent of the order in which the monitor's push and the scoreboard's `wait_sck_edge` return run? | Yes: `extract_data_for_segment` waits for the queue size (`mS`:265). | Port structure. |
| Q6 | Does a `#` delay that ends on a clock edge read the line before the edge inside the UVM build? | Yes (probe B2 without UVM). | Section 1.4. |
| Q7 | Unmodified RTL: number of lines from the `cmd_wr` line to the falling edge of CSB, with and without a difference between `CONFIGOPTS` and its reset value. | 1 line without, `1 + (csnidle+1)(clkdiv+1)` or more with. By reading. | N3; depth budget. |
| Q8 | Unmodified RTL: is `STATUS.TXSTALL` or `STATUS.RXSTALL` ever 1 in the slice, including a 2-line gap from `tx_wr` to `cmd_wr` and `CLKDIV` = 0? | No for full-word writes in Standard mode (`D`:1249-1262, secondhand from the documentation). | R4; whether C9's stall branch runs in the regression sub-slice. |
| Q9 | Is `$time` in the scoreboard in nanoseconds in the replay build? | Yes with `--timescale 1ns/1ps` (probe B, lines B1 and B3). The build must contain no `timeunit` or `` `timescale `` that changes the unit of `spi_host_env_pkg`. | Hypothesis H-1a. A replay with another unit does not reproduce the bench. |
| Q10 | `CPOL` = 1: `sck` rises from its reset level 0 to 1 while CSB is high, before the first command (`mF`:134, 148-180, 544-555). Does any checker thread react? | No: the monitor waits for CSB low (`M`:50), C8 waits for the falling edge of CSB (`mS`:145), C9 is not running. | Start-up state. |
| Q11 | Second `cmd_wr` while the first transaction is on the bus: is the second segment taken only after the first is complete? | Yes (`mS`:308-311 inside the `forever`). | M3. |
| Q12 | `eot` 16 lines after the last activity: are all `check_csaat` and `check_csn_idle` threads finished? | Yes within the bounds B1: the longest window is `(3+2) * 2 + 1` waits plus one line. | N4. |
| Q13 | Unmodified RTL: number of lines from the rising edge of CSB to the first line on which the RX word can be read; the line of the D-channel handshake relative to the pop. | At most 8; the scoreboard acts one cycle after the pop (`SCENARIO.md` Section 3.2). | O5, R3. |

Deviation that cannot be removed: in the bench `spi_if.sck` is Z until `OUTPUT_EN` is set
(`mT`:104) and `mS`:138-140 guards against the X-to-value transition. The replay is 2-state.

## 6. Replay engine: files and risks

### 6.1 Files

Compile verbatim (the build must verify, as `harness/replay_pattgen/replay.py` does, that each
file is read once and from the stated location):

| File | Location | Note |
|---|---|---|
| `spi_host_scoreboard.sv`, `spi_segment_item.sv`, `spi_transaction_item.sv`, `spi_host_env_cfg.sv`, `spi_host_seq_cfg.sv`, `spi_passthrough_if.sv`; master also `spi_host_env_cfg_pkg.sv` | `artifacts/opentitan_spi_host/<v>/dv/env/` | The two items are needed for the type of `write_segment_q`; their constraints are compiled and never solved. |
| `spi_monitor.sv`, `spi_agent_cfg.sv`, `spi_item.sv`, `spi_agent_cov.sv`, `spi_flash_cmd_info.sv`, `spi_if.sv`, `spi_agent_pkg.sv` | `artifacts/opentitan_spi_host/<v>/spi_agent/` | See risk K6 for the rest of the package. |
| `spi_host_reg_pkg.sv` | `artifacts/opentitan_spi_host/<v>/rtl/` | |
| `dv_base_agent`, `dv_lib`, `dv_base_reg`, `dv_utils`, `dv_macros.svh`, `bus_params_pkg`, `top_pkg`, `prim_mubi_pkg` | matching commit, as for PATTGEN (`harness/replay_pattgen/README.md` Section 2.1; `fetch_base.sh` for earlgrey) | master: `dv_reactive_monitor`; earlgrey: `dv_base_monitor` (`M`:5) |
| UVM | `third_party/uvm/verilator-uvm/src`, `UVM_NO_DPI` | |
| RAL `spi_host_ral_pkg.sv` | generated by `regtool.py -s` of the matching commit from `data/spi_host.hjson` | The scoreboard uses `get_field_val`, `predict`, `get_reg_by_offset`, the address mask and `` `gmv `` (`mS`:497-498, 580, 594, 610-613). |

Stub or replace:

| Construct | Replacement | Requirement |
|---|---|---|
| `spi_host_env_pkg` | replica: parameters, typedefs and `is_valid_mask` verbatim; includes of the virtual sequencer, the environment and the vseq list removed | `LIST_OF_ALERTS` as fixed-size array for earlgrey (as for PATTGEN) |
| `spi_host_env_cov` | stub objects with no-op `sample`; `cfg.en_cov` = 0 | |
| `cip_base_scoreboard`, `cip_base_env_cfg`, `tl_agent_pkg` | stubs of the PATTGEN engine extended by the window accesses: one call `process_tl_access(item, AddrChannel)` per write, one call `process_tl_access(item, DataChannel)` per read; `tl_seq_item` needs `a_addr`, `a_data`, `a_mask`, `d_data`, `is_write()` | The calls are issued in step 3 of Section 1.3: from a thread waiting on a clocking block of the bench clock. |
| `csr_utils_pkg::csr_rd` | task that, for `backdoor` = 1, returns `STATUS` assembled from the status columns of the current line; zero time, no fork | `mS`:404, 434, 609; the original is a function call for the backdoor path (`B/csr_utils/csr_utils_pkg.sv`:345-349) |
| `clk_rst_if` | passive interface **with** `clocking cb @(posedge clk)` and `wait_clks` as `repeat (n) @cb`, and with `clk_period_ps` | The stub of the two earlier engines uses `@(posedge clk)` (`harness/replay_pattgen/common/clk_rst_if.sv`:12-14). That stub answers Q3 differently and must not be reused. |
| `spi_host_fsm_if` (master) | interface with the one member `bit fast_mode` | the original contains hierarchical references and `force` (`dv/spi_host_fsm_if.sv`:15-24) |
| `tb.sv` tri-state glue | `spi_if.disconnect()` (sets `disconnected` = 1, `I`:38-40) and one continuous assignment of the resolved 4-bit value to `sio`; `spi_if.sck` and `spi_if.csb[0]` driven from flops written with nonblocking assignments from the trace; `csb[3:1]` = 1 | probes A and A3 |
| Device agent, sequences | agent passive (`is_active` = `UVM_PASSIVE`); `sd_i` comes from the trace | |
| End of test | `check_phase` called after the `eot` line | C10; the monitor's `ok_to_end` watchdog (`M`:417-423) is replaced by N4 |

### 6.2 Constructs and Verilator 5.050 with `--timing`

Probes: `build/spi_host_probe/probe_{tri,tri2,tri3,time,time2,stream,stream2,out}.sv`, each built
with `verilator --binary --timing -Wno-fatal --timescale 1ns/1ps` on 2026-11-24. The probes use
no UVM. "Handled" below is a statement about the construct in isolation.

| # | Construct | Where | Expectation | Probe result |
|---|---|---|---|---|
| K1 | `#(expr * 1ps)` in class tasks | `mS`:121, 162, 439, 442 | handled | B: runs; warning `ZERODLY` only |
| K2 | `@(posedge (&vif.csb))`, `@(negedge (&vif.csb))`, `@(vif.sck)`, `wait ((&vif.csb) === 1)` on virtual-interface members | `mS`:112, 145, 155, 454, 461; `M`:50, 75; `A`:129-130 | handled | B: all four trigger on the correct line |
| K3 | nested `fork` / `join_any` / `disable fork` with named blocks, `break` inside a forked `for`, `fork ... join_none` of a task with an argument | `mS`:87-96, 149-169, 364-368, 394-466 | handled | B, D: correct winner in each race tested; the forked child keeps the argument value of the call |
| K4 | `$time` arithmetic with a 1 ns unit | `mS`:153, 163, 172-173 | handled | B: `$time` = 45 and 70 at 45000 ps and 70000 ps; quotient 0 |
| K5 | `wait_clks` through a clocking block, reached after an `sck`-triggered wake-up | `mS`:428, 140, 482 | handled; same-step return | B, B2: returns in the same time step (Q3) |
| K6 | `#` delay ending on a clock edge at which a pin changes | `mS`:121-122, 442-445 | reads the old value | B2: reads the old value (`csb` = 11 at 105000 ps, new value 10) |
| K7 | output arguments written after a timing control, no enclosing fork | `mS`:239-295 | handled (the PATTGEN rejection concerned a write inside a fork) | D: correct values |
| K8 | streaming `{<< 8{...}}` into a fixed array and into a queue, source a class member | `mS`:507, 554 | handled | C2: correct byte order. C (source constant after propagation): Verilator emits C++ that does not compile. The scoreboard's sources are class members. |
| K9 | `pullup (weak1)`, `assign (highz0, pull1)` | `mT`:106-109 | doubtful | **A: rejected** (`Unsupported: pullup strength`, `Unsupported: highz strength`) |
| K10 | tri-state resolution of `sio` across the `inout` port of `spi_if` with pull-ups and a procedural `'z` | `mT`:105-111; `I`:10, 20 | doubtful | **A2: builds, wrong values** (pull-ups have no effect: 0000 where 1110 is expected). A3: correct when the testbench assigns the resolved value and `disconnected` = 1; with `disconnected` = 0 Verilator ignores the driver inside the interface. |
| K11 | DPI | none in the monitor and scoreboard; backdoor register access needs it | stubbed (`UVM_NO_DPI`) | not probed; as in the two earlier engines |
| K12 | Multiple clocks | none | — | — |
| K13 | Remainder of `spi_agent_pkg`: `spi_host_driver.sv`, `spi_device_driver.sv`, `seq_lib/` (inline `randomize() with` on queue sizes, `spi_device_cmd_rsp_seq.sv`:110-114) | package includes | doubtful | not probed. Fallback: replica of `spi_agent_pkg` that includes `spi_item`, `spi_agent_cfg`, `spi_agent_cov`, `spi_flash_cmd_info`, `spi_monitor` and a minimal `spi_agent`. |
| K14 | `spi_item`, `spi_agent_cfg` field macros with queues and unpacked arrays; `spi_monitor` flash and TPM tasks (compiled, never run) | `M`:268-413 | handled with possible patches of the kind of `harness/replay_pattgen/README.md` Section 3 | not probed |
| K15 | Bound SVA `spi_host_data_stable_sva` | `dv/sva/` | master: property syntax handled; not needed for the scoreboard verdict | not probed; hypotheses H-11a, H-11b are decided separately |

### 6.3 Validation required before the engine is used

1. A trace recorded from the unmodified RTL for each of the 8 combinations of `CPOL`, `CPHA`,
   `FULLCYC`, at `CLKDIV` in {0, 1} and `CSN*` in {0, 3}, `LEN` = 3, TxOnly and Bidir: verdict
   ACCEPT with `n_compared` = 4 or 8 on both versions.
2. Each row of Section 1.4 confirmed by two traces that differ by one line at the boundary.
3. Q1 to Q6 and Q9 to Q12 answered and recorded in Section 5.

## 7. RTL harness

1. Top module: the unmodified `spi_host` of each version with `NumCS` = 1, `ByteOrder` = 1,
   driven through TL-UL. The command integrity bits come from the upstream `tlul_cmd_intg_gen`.
   `prim`, `prim_generic` and `tlul` of master are in `third_party/opentitan/hw/ip/`; the earlgrey
   files are fetched with `git show` into a separate directory, as `fetch_base.sh` does for
   PATTGEN.
2. Pin model: W1 to W3 of Section 1.2 as continuous assignments; `sd_i[1]` from a stimulus
   vector that respects the device assumption.
3. Trace writer: `tools/spi_host_trace.py`. An event is written on the line that follows the
   cycle of its handshake (A channel for writes, D channel for reads); `STATUS` columns are the
   register values of the line.
4. For the formal machine with the RTL in the loop, `TxDepth`, `RxDepth` and `CmdDepth` may be
   reduced through the parameters of `spi_host`. A run with reduced depths states them.

## Settled by execution (2026-11-24; binding)

The open questions of this document are answered in `harness/replay_spi_host/SETTLED.md`, which is
binding for checker ports and harnesses. In summary: Q3 same-step clocking return (no slack on
the trail window; hypothesis H-2b's CPHA=1 slack is refuted); Q4 the monitor reads `sio` of line
*i*; Q6 a delay ending on an edge reads the line before it; Q9 `$time` is in nanoseconds, so the
master lead check is vacuous. Q5 is untested.

## Time unit of the real bench (verified 2026-11-24)

The audit of the replay engine could not confirm the real bench's time unit from the working tree.
It is set in `hw/dv/tools/dvsim/common_sim_cfg.hjson`: `timescale: "1ns/1ps"` (line 58 at master
d19cc6e4; line 56 at the earlgrey commit 5f6c2406), passed to Xcelium as `-timescale {timescale}`
with `-enable_strict_timescale` and to VCS as `-timescale={timescale}` (read through the GitHub
API at both commits). The replay engine's `1ns/1ps` therefore matches the real bench, and the
conclusion of `harness/replay_spi_host/SETTLED.md` Q9 (the master lead check is vacuous) holds for
the real bench's time unit.
