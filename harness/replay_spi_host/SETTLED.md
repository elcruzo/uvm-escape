# SPI Host: questions settled by execution

Date: 2026-11-24. Status: **binding** for every SPI Host component of this repository (checker
ports, product machine, replay engine) until an audit changes it. This file answers the open
questions of `harness/spi_host/INTERFACE_CHECKER.md` Section 5; that file is outside the ownership
of this work and has not been edited. Evidence labels follow `AGENTS.md` Section 3.1. Not audited.

**Access.** Derived from RTL and DV code. The oracle author must not read this file.

## 1. Scope of an answer

1. "Verified" below means: reproduced by `harness/replay_spi_host/validate.py` on the original
   classes under Verilator 5.050 with the Accellera UVM library of `third_party/uvm/`; the line of
   `validation/RESULTS.txt` is named by its prefix (`Q3`, `Q9`, ...). The lines of the master
   section and of the earlgrey section carry the same prefixes.
2. An answer is a property of the original source executed by this simulator. The real bench runs
   on other simulators. Where IEEE 1800-2017 fixes the behaviour this is stated; where it does not
   (a race), the answer holds for this engine, and a trace that depends on it carries the `race`
   flag of `replay.py`.
3. Line arithmetic: trace line *i* is the cycle that starts at clock edge *i*. *s* is the line of
   the last sampling edge of a transaction, *r* the line of the rising edge of `csb`, `T_PS` the
   clock period in ps, `H = (clkdiv+1) * T_PS`.

## 2. Answers

| # | Question | Answer | Label |
|---|---|---|---|
| Q1 | master: do the five threads run before line 0? | **Yes**, with the preamble of `replay.py` (`CONTROL` on line -17, line 0 at least 4 cycles after the last response). | verified (indirect: Section 3.1) |
| Q2 | state before any `CONFIGOPTS` write | Not reachable: the preamble writes `CONFIGOPTS` first. Not tested. | by construction |
| Q3 | does the first `wait_clks(1)` of `check_csaat` return in the time step of the last sampling edge? | **Yes.** `csb` must be 1 on line *s* + (`csntrail`+2)(`clkdiv`+1); one line later is rejected (`spi_host_scoreboard.sv`:447). | verified (Section 3.2) |
| Q4 | at a sampling edge on line *i*, which line supplies `sio`? | **Line *i***, both versions, all four `CPOL`/`CPHA` modes, both orders of the pin-flop assignments. | verified (Section 3.3); race-dependent in the real bench |
| Q5 | order of the monitor's push and the scoreboard's `wait_sck_edge` return | Not tested separately. Consistent: every byte of the 208 real RTL traces was compared. | hypothesis ("independent"); test: none available in this engine |
| Q6 | does a `#` delay that ends on a clock edge read the line before the edge? | **Yes.** | verified (Section 3.4) |
| Q7 | lines from the `cmd_wr` line to the falling edge of `csb` (first command) | **1** if `CONFIGOPTS` equals its reset value, **1 + (`csnidle`+1)(`clkdiv`+1)** otherwise; 104 of 104 traces per version. N3 of `INTERFACE_CHECKER.md` holds. | verified (`Q7` line) |
| Q8 | is `STATUS.TXSTALL` or `RXSTALL` ever 1 in the slice? | **No**: 0 of 104 traces per version; 0 of 24 traces at the minimum gaps (`cmd_wr` 2 lines after `tx_wr`, second `tx_wr` during the first transaction, `CLKDIV` 0 and 1, `LEN` 0, 1, 3). R4 stands. `TXSTALL` = 1 occurs outside the slice (`LEN` above the bytes written; `rtl_harness/spi_host/README.md` Section 6). | verified (`Q8` lines) |
| Q9 | is `$time` in the scoreboard in nanoseconds? | **Yes** in the engine build (`--timescale 1ns/1ps`, no time unit in any checker file; `replay.py::build` aborts otherwise). The lead comparison of `check_csn_lead` is therefore vacuous within any trace of the slice. | verified (Section 3.5) |
| Q10 | `CPOL` = 1: `sck` rises before the first command while `csb` = 1; does any thread react? | **No.** | verified (`Q10` line; 32 of the 64 grid traces per version have `CPOL` = 1 and are ACCEPTed) |
| Q11 | second `cmd_wr` while the first transaction is on the bus | The second segment is taken after the first is complete; both are compared. | verified (`Q11` line; `TIMING tx2_at=*` lines) |
| Q12 | `eot` 16 lines after the last activity: are all timing threads finished? | **Yes** within the bounds B1: verdict, report and report line are the same for 16 and 100 lines, at `csntrail` = `csnidle` = 3, `clkdiv` = 1, for the RTL trace and for a trail lengthened by 1 and by 4 lines. | verified (`Q12` line) |
| Q13 | lines from the rising edge of `csb` to the first line with `STATUS.RXQD` != 0; line of the D-channel handshake relative to the pop | The word is available between 5 lines before and **2 lines after** the rising edge of `csb` (-5, -1, +1, +2 over `CPHA`, `FULLCYC`, `CSNTRAIL` in {0, 3}, `CLKDIV` in {0, 1}). The pop occurs in the cycle of the A-channel handshake *c*; the `rx_rd` event is on line *c* + 2. O5 (8 lines) and R3 (12 lines) hold. | verified (`Q13` line) |

## 3. Experiments

All traces of this section are recordings of the unmodified RTL (`rtl_harness/spi_host/run_rtl.py`),
unmodified or changed at one boundary by `perturb.py`. Command:
`.venv/bin/python harness/replay_spi_host/validate.py master` (section `SETTLE`).

### 3.1 Q1: thread start

1. `spi_host_scoreboard::run_phase` (master :82-96) forks the five threads when
   `cio_csb_en_o === 1`, which the testbench raises on the line of the `CONTROL` write (line -17).
2. Each thread is observed to act: `compare_tx_trans` and `compare_rx_trans` on every real trace;
   `check_csn_idle` in Section 3.4; `check_csaat` in Section 3.2.
3. `check_csn_lead` has no observable effect in the engine build (Section 3.5). In the control
   build with a 1 ps time unit it reports for the earliest command the harness can issue
   (`cmd_wr` on line 3, `csb` falling on line 4; report on line 6): the thread was waiting for
   the first falling edge.

### 3.2 Q3: the trail window

For `CPHA` in {0, 1}, `CLKDIV` in {0, 1}, `CSNTRAIL` in {0, 1, 3} (12 cases, lines `Q3`):

| Trace | Engine (clocking block) | Control build (`wait_clks` as `repeat (n) @(posedge clk)`) |
|---|---|---|
| RTL: `csb` rises on line *s* + (`csntrail`+2)(`clkdiv`+1) | ACCEPT, 12 of 12 | ACCEPT, 12 of 12 |
| rise one line later | REJECT `spi_host_scoreboard.sv`:447, reported in the cycle *s* + (`csntrail`+2)(`clkdiv`+1), 12 of 12 | ACCEPT, 12 of 12 |
| rise two lines later | REJECT, 12 of 12 | REJECT, 12 of 12 |

1. The two builds differ in one line of `common/clk_rst_if.sv` (macro `REPLAY_CLK_NO_CB`). The
   engine uses the clocking block of the original interface.
2. Reason (IEEE 1800-2017 14.13, 4.4): the thread forked at the last sampling edge runs in the
   Active region after the nonblocking update of `sck`; the clocking-block event of the same clock
   edge is triggered in the Observed region, later in the same time step. The first `wait_clks(1)`
   therefore consumes no cycle. Verilator 5.050 behaves so.
3. Consequences for the port. Loop iteration *n* >= 1 of `check_csaat` reads line *s* + *n* - 1;
   the final check after `num_times = (csntrail+2)(clkdiv+1) + 1` waits and a quarter period reads
   line *s* + `num_times` - 1.
4. **The window has no slack against the unmodified RTL for either `CPHA`.** The RTL raises `csb`
   exactly on line *s* + (`csntrail`+2)(`clkdiv`+1) in all 12 cases. `HYPOTHESES.md` H-2b expected
   a slack of one half period for `CPHA` = 1; that expectation is refuted: for `CPHA` = 1 the
   last sampling edge is the last edge, and the RTL's trail from it is one half period longer
   than for `CPHA` = 0.

### 3.3 Q4: the sampling line

1. Trace: RTL recording at `CLKDIV` = 0, `TXDATA` = `0xa5c33c5a`, with `sd_o[0]` delayed by one
   line (`perturb.late_launch`, d = 1). Every bit then changes on the line of its sampling edge:
   line *i* holds the bit itself, line *i* - 1 the previous bit.
2. Result (lines `Q4`, 4 modes x 2 versions x 2 assignment orders = 16 runs): the scoreboard
   extracts `5a 3c c3 a5` (reported by its own message, `spi_host_scoreboard.sv` master :290) in
   all 16; verdict ACCEPT. A line *i* - 1 reading would give other bytes and a mismatch.
3. Rule for a synchronous model: keep `sck_prev`; when `sck_prev` and `sck` form the sampling edge
   chosen by `spi_agent_cfg::wait_sck_edge` (rising for `CPOL` = `CPHA`, falling otherwise) and
   `csb` = 0, push `sd_i` **of the same line**. For `CPHA` = 1 the first edge after the falling
   edge of `csb` is skipped (`spi_monitor.sv`:128).
4. Limit. In an event-driven simulator the order between the update of `sio` and the resumption
   of the process waiting on `sck` is not fixed by IEEE 1800 when both change at one clock edge.
   The real RTL does not exercise the race: 104 of 104 real traces per version are `race_free`.
   A trace in which `sio` changes on a sampling-edge line is flagged (`race`), and its verdict is
   valid for this engine only (hypothesis for the real bench; test: the same trace on the
   simulators the bench is developed for).

### 3.4 Q6: a delay that ends on a clock edge

1. `check_csn_idle` (master :117-126) samples `csb` at *k* quarter periods after its rising edge,
   *k* = 1 .. 2(`csnidle`+1). With `CLKDIV` = 1 and `T_PS` = 10000 a quarter period is one clock
   period, so every sample ends on a clock edge.
2. Trace: two commands back to back, `CLKDIV` = 1, `CSNIDLE` in {0, 2}. The RTL lowers `csb` on
   line *r* + 2(`csnidle`+1), which is the line that starts at the edge of the last sample.
3. Result (lines `Q6`): the RTL trace is ACCEPTed, so the last sample read line
   *r* + 2(`csnidle`+1) - 1. With the falling edge one line earlier: REJECT
   (`spi_host_scoreboard.sv`:125), reported in the cycle *r* + 2(`csnidle`+1) - 1.
4. Rule: a read executed *d* ps after the edge that starts line *j* returns line
   *j* + ceil(*d* / `T_PS`) - 1. Section 1.4 of `INTERFACE_CHECKER.md` stands.
5. Consequence: the idle check has the direction of the documentation and no slack; `csb`
   falling on line *r* + (`csnidle`+1)(`clkdiv`+1) is accepted and one line earlier is rejected
   (also `SUMMARY PERTURB idle_short_1`: 9 of 9 REJECT on master, 9 of 9 ACCEPT on earlgrey).

### 3.5 Q9: the time unit

1. Probe (line `Q9 probe`): a function in a package without time unit, compiled like
   `spi_host_env_pkg`, returns `$time` = 1258 at 1258000 ps. The unit is 1 ns.
2. Behaviour (lines `Q9 engine`, `Q9 control build`), `CSNLEAD` = 3, `CLKDIV` = 0, `CPHA` = 0:

   | Trace | Engine (1 ns) | Control build (`--timescale 1ps/1ps`; not the bench) |
   |---|---|---|
   | RTL (first SCK edge 4 lines after the falling edge of `csb`) | ACCEPT | REJECT `spi_host_scoreboard.sv`:179 "There's been 5 half SCKs VS (configopts.csnlead+1)=4" |
   | lead lengthened by 12 lines | ACCEPT | REJECT, "17 half SCKs" |

3. Reading. `(end_time - start_time) / spi_clk_half_period` divides nanoseconds by picoseconds
   (`HYPOTHESES.md` H-1a): the quotient is 0 for every lead a trace of the slice can contain, so
   `check_csn_lead` reduces to the order test of :182-183. With consistent units the check would
   reject the unmodified RTL for `CPHA` = 0 (H-1b: the interval ends a quarter period after the
   first data-launch edge). Both statements are verified in this engine and its control build;
   for the real bench they rest on its `timescale: "1ns/1ps"` setting (`SCENARIO.md` Section 2
   item 4, verified there by `git grep`).
4. Also verified: 104 of 104 lengthened-lead traces are ACCEPTed by master
   (`SUMMARY PERTURB lead_long_1`, `lead_long_12`).

## 4. Consequences for `INTERFACE_CHECKER.md`

| Item | Status |
|---|---|
| Section 1.3, steps 1 to 3 (order inside a time step) | Confirmed by Q3 and Q4. |
| Section 1.4, all five rows | Confirmed (Q3, Q6, Q9). The `check_csaat` rows apply to both `CPHA`. |
| Section 4.2 N3 | Confirmed by Q7. |
| Section 4.3 R3, R4 | Confirmed by Q13, Q8. |
| Section 5, Q3: "for `CPHA` = 1 the slack is one half period" (also `HYPOTHESES.md` H-2b) | **Refuted**: no slack for either `CPHA` (Section 3.2 item 4). |
| Deviation "`spi_if.sck` is Z until `OUTPUT_EN`" | Unchanged: the replay drives 0. No thread waits on `sck` before the first falling edge of `csb`. |

## 5. Not settled

1. Q5 (no experiment).
2. Whether the simulators of the real bench give the answers of Q3, Q4 and Q6. Q3 and Q6 follow
   from IEEE 1800 scheduling; Q4 does not.
3. The start-up of the earlgrey bench with `spi_if.csb[1]` undriven (`README.md` Section 7).
