# ScoreboardBench candidate: `yuravg/uvm_tb_cross_bar` (2x2 bus crossbar)

Date: 2026-12-20. All paths are relative to `$WORK/`.
Simulator: Verilator 5.054, Verilator-compatible UVM 1800.2-2020.3.1 (read only), flags
`--binary --timing -j 2 -Wno-fatal -Wno-lint -Wno-style -DUVM_NO_DPI --timescale 1ns/1ns`.

**Verdict:** usable, with conditions. The testbench has a real scoreboard: it pairs master and slave
items, compares fields and counts at the end of the test. It builds unchanged. The checker has several
verified escapes and false alarms. Four things must be handled before this can be a task (section 7):

1. The checker never raises `UVM_ERROR`. The verdict must be the scoreboard's own PASSED line.
2. The original drivers race the DUT. Replay needs race-free drivers.
3. The original RTL deadlocks on legal stimulus.
4. The spec is a third-party PDF in Russian.

## 1. Pin

| Item | Value |
|---|---|
| Repo | https://github.com/yuravg/uvm_tb_cross_bar (default branch `master`) |
| Commit | `c2a7f001eb3076d384a4fa4b3b9ca716fe2a70b8` (HEAD of `master` per `git ls-remote`, 2026-12-20) |
| Archive | `archive-c2a7f001eb3076d384a4fa4b3b9ca716fe2a70b8.tar.gz` (GitHub codeload tarball of that SHA) |
| sha256 | `28e5baafba06190baff79800c96c467c654a1d90a89e5fd8e941ce1c31758a05` |
| Extracted to | `src/uvm_tb_cross_bar-c2a7f001eb3076d384a4fa4b3b9ca716fe2a70b8/` (unmodified) |
| Re-fetch | `scripts/fetch_src.sh` (checks the hash) |

The license is MIT. The repo's `LICENSE` file says this. The README and every file header also say
"License : MIT License". Full text of `LICENSE`:

```
MIT License

Copyright (c) 2019 Yuriy Gritsenko

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

There is a caveat about the spec. The specification is `rtl/doc/trial_task_rtl.pdf`, a Syntacore
intern trial task written in Russian. Its URL is in `rtl/doc/README.md`. The PDF is a third-party
document, and the MIT grant from the repo author does not clearly cover it. Its extracted text is in
`logs/spec_trial_task_rtl.txt`. The benchmark should ship the paraphrased requirements in section 4,
not the PDF.

## 2. Build and the project's own tests

### 2.1 Unmodified build

The unmodified testbench builds with **no patches**. The build script is `scripts/build_orig.sh`. It
compiles the original files in the original Makefile order with `--top cross_bar_tb`:

- `rtl/*.sv`
- the agents, vseqs, env and test packages
- `uvm_tb/tb/cross_bar_tb.sv`

The build log is `logs/build_orig.log`: 0 errors, about 3 minutes. Its binary has since been deleted
to save disk.

Runs of that binary used `+UVM_TESTNAME=<t> +verilator+seed+1`. Logs are `logs/orig_<test>.log`.

| Test | Result |
|---|---|
| test_write | `** UVM TEST PASSED **` (5/0; 5/5), UVM_ERROR 0 |
| test_read | PASSED (5/0; 5/5) |
| test_transaction | PASSED (20/0; 20/20) |
| test_multi_tr | **never ends**. Sim time stops advancing at 364 ns after 1 miscompare; killed after 60 s wall clock |
| test_arbitrage | **never ends**. 68 `Verification ERROR!` messages by 1648 ns; killed after 120 s |

The project's flow runs `run 1ms; exit` and then greps for `UVM TEST PASSED`
(`sim/Makefile`, `sim/scripts/uvm_summary.pl`). On that flow, a test that never ends counts as a fail.
`+UVM_TIMEOUT` has no effect in this UVM build. The harness therefore has its own watchdog, `+MAXT`,
which defaults to the Makefile's 1 ms.

Secondhand: `images/summary.png` and `images/end_of_test_log.png` show 5/5 tests passing under Questa
with UVM 1.1d. The message format in those images is older than this commit.

### 2.2 Why two tests fail: a driver/DUT race

This is verified. `bus_driver` drives the interface with **blocking** assignments right after
`@(posedge clk)`. Examples are `vif.ack = 1` in `ack2operatioin` and `vif.req = 1` in
`read`/`write`. The DUT's `always_ff` samples at the same edge. Under Verilator the DUT sees the slave's
ack at the very edge where the TB raises it. At negedge sampling, sbus `req` is already 0 in every
ack cycle: `spec_req_drop` equals the transaction count in every `base_orig_*` run of
`logs/summary_baseline.txt`.

This race, combined with the DUT liveness bug in section 5.3, hangs test_multi_tr and test_arbitrage.
It happens on 3 of 3 seeds with both the original top and the harness top
(`base_orig_test_{multi_tr,arbitrage}_s{1,2,3}`).

The fix keeps the checker untouched. `nba_driver` (`harness/instr_pkg.sv`) is a factory override of
the **driver only**: it uses the same protocol but applies changes with nonblocking assignments. With
it, all 5 original tests pass and are oracle-clean on seeds 1–3, with both fixed and random slave
latencies (`base_nba_*`, `base_nbarand_*`, 30 of 30 runs). Monitors, layering, scoreboard and items
are the original classes.

## 3. How the checker decides

The checker is made of these classes:

- `bus_monitor` (master mode on mbus, slave mode on sbus)
- `cross_bar_layering`
- `bus2cross_bar_monitor`
- `env_scoreboard`
- `cross_bar_seq_item` and `bus_seq_item`
- `env_scoreboard_config`

### Monitors (`agents/bus_uvc/bus_monitor.svh`)

- **Master mode** loops on `while (~ack) { addr = vif.addr; wdata = vif.wdata; cmd = vif.cmd; @(posedge clk) }`.
  - The captured fields are the **last sample taken before ack was seen high**, not the values in the
    ack cycle.
  - `req` is never read.
  - For reads (`cmd == 0`) it then waits `while (~resp) @(posedge)` and takes `rdata`.
  - It then calls `ap.write` and waits one more edge.
- **Slave mode** does the same at `negedge`.
- Each transaction gets a fresh `bus_seq_item` (`type_id::create` per call), so there is no object
  reuse.
- An ack while no request is pending still produces an item. A `resp` outside a read is ignored.

### Layering (`cross_bar_uvc`)

`bus2cross_bar_monitor::write` builds a fresh `cross_bar_seq_item` and copies the fields into it.
- On the master side, `master` is set to the port number.
- On the slave side, `master` stays 0, and **no slave-port field exists**.

### Scoreboard (`uvm_tb/env/env_scoreboard.svh`)

**Pairing**
- Four forked threads move items from the four port FIFOs into two merged FIFOs: `master_fifo` (both
  masters) and `slave_fifo` (both slaves). Items go in arrival order.
- `compare_result` pops one item from each merged FIFO and compares them.
- So pairing is **by position across all ports**. It is not by port, by address or by tag.

**Comparison** (`cross_bar_seq_item::do_compare`)
- It compares `operation`, the full 32-bit `addr`, `wdata` for writes or `rdata` for reads, and
  `get_slave_item()`.
- `get_slave_item()` is just `addr[31]` again, so it is redundant.
- `master` is not compared.
- The port the slave item was seen on is **not represented**, so routing is invisible to the checker.

**Arbitration check**
- It runs only when `cfg.test_name == ARBITRAGE`, which only `test_arbitrage` sets.
- The k-th compared master item must come from master `k mod 2`: strict alternation over all
  completions.
- It ignores which slave was targeted and whether the other master was requesting at all.

**Severity**
- Every message is `uvm_info`. This includes `Verification ERROR!`, the `MISCMP` from `uvm_comparer`
  and the final `!! UVM TEST FAILED !!`.
- **`UVM_ERROR` and `UVM_FATAL` are never raised by the checker.** They are 0 in all 156 harness runs,
  including every negative control.
- The project's real verdict is the string `** UVM TEST PASSED **` from `report_phase`.

**End of test**
- `report_phase` passes when all of these hold:
  - `cnt_errors == 0`
  - `cnt_equal > 0`
  - `cnt_equal == cnt_master_tr`
  - `cnt_master_tr == cnt_slave_tr`
- So dropped and extra items are caught, but only as a FAILED line at info severity.
- There is no `check_phase` and no drain time.
- The tests drop the objection when the last master sequence item completes. Slave-side activity after
  that is never observed.

**Object lifetime**
- Monitors and layering allocate per transaction.
- The scoreboard's shared `master_req` and `slave_req` handles are only rebound by `get()`.
- I found no aliasing. This is from reading the code; there is no separate test for it.

## 4. DUT specification (numbered requirements)

Sources:
- **[PDF]**: `rtl/doc/trial_task_rtl.pdf`, Russian, text in `logs/spec_trial_task_rtl.txt`.
- **[RTL]**: `rtl/*.sv` comments and code.
- **[TB]**: the testbench's own agents, for the resp extension that the PDF lists as optional.
- **derived**: follows from the above; the reasoning is given in the requirement.

| # | Requirement | Source |
|---|---|---|
| R0 | Two master ports and two slave ports. Each has `req`, `addr[31:0]`, `cmd` (0 read, 1 write), `wdata[31:0]` (master to slave) and `ack`, `rdata[31:0]`, `resp` (slave to master). | [PDF] interface list; [RTL] `bus_if.sv` ("0/1 - read/write"); `resp` is PDF extension 2, used by [RTL] and [TB] |
| R1 | The slave is selected by the MSB of the address: `addr[31]=0` goes to sbus[0], `1` goes to sbus[1]. | [PDF] "Выбор slave устройства определяется старшим битом адреса"; [RTL] `target <= addr[AW-1]` |
| R2 | A requester holds `req` until it sees `ack`. Ack permits dropping `req` in the next cycle. On the slave ports the crossbar is the requester, so sbus `req` must not fall before ack. | [PDF] ack bullet ("перевод _ack в активное состояние разрешает master устройству снять запрос в следующем такте") |
| R3 | `ack` means the slave accepted the request **in that cycle** and latches `addr`, `cmd` and (for writes) `wdata` in it. `wdata` travels in the same cycle as `addr`. | [PDF] ack and wdata bullets |
| R4 | Each request accepted on a master port reaches exactly one slave with identical `addr`, `cmd` and `wdata` (writes). No slave sees a request that no master issued. | derived from [PDF] "коммутация 2 master и 2 slave" (a crossbar only switches) |
| R5 | A read returns, on the master port, the `rdata` the slave returned, in the cycle the master's `resp` is high. `resp` occurs only for an outstanding read. Data returns in the order requests were accepted. | [PDF] rdata bullet, extension 2 (resp) and extension 4 (ordering) |
| R6 | Masters contending for the same slave are arbitrated round-robin. | [PDF] "Арбитраж ... осуществляется по дисциплине round-robin" |
| R7 | No starvation: a held request is eventually accepted. | derived from R6 |
| A1–A3 | Environment assumptions, not DUT obligations: A1, masters hold `req` until ack. A2, slaves assert `ack` only while `req` is high. A3, slaves assert `resp` only for an accepted read. | [PDF] same bullets, read for the other side |

The PDF leaves three things open. I treat each as legal because nothing forbids it:

- A zero-wait slave (ack in the first cycle of `req`).
- Added crossbar latency or pipelining. The PDF explicitly asks for the design to be "optimized for
  frequency".
- Concurrent m0→s0 and m1→s1 traffic.

The oracle (`harness/tb_instr_top.sv`) samples all pins at negedge and checks R1, R2, R4, R5, R6 and
R7. R3 is checked through R4: the oracle takes the slave-side fields in the ack cycle. A1–A3 are
reported separately as `env_*` counters.

## 5. Findings

All verified runs use the **unmodified checker classes** from `src/`. The harness only replaces things
around them:

- the driver (`nba_driver`)
- the DUT (`harness/cross_bar_mut.sv`, or the original `rtl/cross_bar.sv` in the `origrtl` build)
- the vseq for directed stimulus (`list_vseq`)
- a passive report catcher that records the PASSED or FAILED line

Each run prints one `RESULT` line with:

- `uvm_error` and `uvm_fatal` counts
- `sb_verdict`: PASSED, FAILED, or none if the test never ended
- the oracle counters and `spec_violation`

Logs:
- Raw: `logs/matrix_{baseline,mutants,directed}.txt` and `logs/runs/<tag>.log`
- Compact: `logs/summary_*.txt`

Regenerate with:

```
scripts/build_instr.sh && scripts/build_instr.sh orig && scripts/run_all.sh
```

Command pattern:

```
build/obj_instr/Vcross_bar_tb +UVM_NO_RELNOTES +UVM_TESTNAME=<test> +DRV=nba +MUT=<n> +verilator+seed+<s> +MAXT=200000 +POST=30
```

Directed runs use `+UVM_TESTNAME=instr_test +SEQ=list +NTR=n +TR<k>=master,cmd,addr,wdata,gap`.

**Verdict used below:** "checker PASS" means `sb_verdict=PASSED` with UVM_ERROR=UVM_FATAL=0. Under the
plain UVM-severity rule (pass if UVM_ERROR+UVM_FATAL=0), **every** run in this report passes, including
the negative controls. That is finding E0.

### 5.1 Escapes (checker PASS, spec violated)

Unless noted, each escape holds on all 5 original tests (seed 1) and on test_transaction with random
latencies at seeds 2 and 3.

| ID | Fault (`+MUT`) | Spec | Checker | Oracle | Why it escapes | Label |
|---|---|---|---|---|---|---|
| E0 | Any fault, including negative controls 4/7/8/11 | all | UVM_ERROR=0, UVM_FATAL=0 in every run | violated | Every report is `uvm_info`, including FAILED | **verified** |
| E1 | 1: every request routed to the wrong slave; 2: only m1→s1 misrouted | R1 | PASSED (e.g. `mut1_test_multi_tr_s1`: 200/0) | `spec_misroute`=200; witness `dir_e1_misroute_w` (`addr=80000010` accepted on sbus[0]) | Slave items carry no port. `get_slave_item()` re-derives the slave from the item's own addr | **verified** |
| E2 | 5: sbus addr bit0 flipped only in the ack cycle; 10: same for wdata; 12: cmd inverted in the ack cycle (writes) | R3/R4 | PASSED (`mut5_*` all tests; `mut10_test_{write,transaction,multi_tr,arbitrage}`; `mut12_test_write`) | `spec_extra`=`spec_missing`=n | Monitors keep the last sample **before** ack, never the latched cycle | **verified** (12: reads hang instead) |
| E3 | 9: sbus req is a 1-cycle pulse and falls before ack | R2 | PASSED on all tests | `spec_req_drop`=n | Monitors never read `req` | **verified** |
| E4 | 13: read `resp`/`rdata` to the master repeated for a second cycle | R5 | PASSED (`mut13_test_read`, `_transaction` s1–s3, `_multi_tr`, `_arbitrage`) | `spec_resp_noread_m`=n | Master monitor ignores `resp` outside a read | **verified** |
| E5 | 3: fixed priority for master 0 (round-robin removed) | R6 | PASSED in every non-ARBITRAGE test (`mut3_test_multi_tr_s1`, `spec_rr`=11); FAILED only in test_arbitrage | `spec_rr`>0 | Arbitration is checked only in ARBITRAGE mode | **verified** |
| E6 | 6: 4 idle cycles after a write, the last write is re-issued to its slave | R4 | PASSED when the idle period follows the last transaction (`dir_e6_spurious_end`, `mut6_test_{write,transaction,multi_tr,arbitrage}`). Control: the same fault with a mid-test gap is caught (`dir_e6_spurious_midgap`: FAILED 1/1, 2/3) | `spec_extra`=1, observed via `+POST=30` and a post-test slave stand-in | Objection dropped at the last master completion with no drain | **verified**. Benchmark relevance depends on the replay's end-of-test rule (section 6) |

### 5.2 False alarms (checker FAIL, spec-clean, environment legal)

| ID | Behaviour | Checker | Oracle | Why | Label |
|---|---|---|---|---|---|
| F1 | **Unmodified RTL**, ARBITRAGE mode, master 0 alone issues two writes (`dir_fa1_arb_m0only`); or master 1 goes first (`dir_fa1_arb_m1first`) | FAILED 2/1 and 2/2 (`Arbitrage mismatch: get 0, expect: 1`) | clean | Strict 0,1,0,1 alternation is assumed even with no contention. Control: same stimulus without ARB passes (`dir_fa1_noarb_m0only`) | **verified** |
| F2 | **Unmodified RTL** with a zero-wait slave (ack in the first req cycle, `+ACKD=-2`). Writes to s0 then s1 (`dir_fa2_zerowait_orig_w2`). Concurrent-crossbar variant: `dir_fa2_zerowait_m20_w` | FAILED: Send/Get 2/1 (and 1/0) | clean | The s1 slave item is never emitted. Per the monitor loop, its last pre-ack sample is the idle cycle, so it records cmd=0 (a read) and waits for a resp that never comes. Control: the same stimulus with `+ACKD=0` passes (`dir_fa2_ackd0_orig_w2`) | **verified** |
| F3 | Spec-legal crossbar variants. 21: per-slave round-robin crossbar with a 2-cycle registered read return. A read on s0 and a write on s1 complete in opposite orders on the two sides (`dir_fa3_pipe_m21`) | FAILED 0/2 | clean | Pairing is positional across ports. Control: the same stimulus on the non-pipelined variant 20 passes (`dir_fa3_pipe_m20_control`) | **verified** |
| F3b | Variant 20 (concurrent, no pipeline) under the original random tests | `mut20_test_multi_tr`: FAILED 180/20; `mut20_test_arbitrage`: FAILED 168/138 | clean | Same-cycle completions on different ports enter the merged FIFOs in different orders, plus F1 in arbitrage mode | **verified** |

### 5.3 Defects in the reference RTL (not checker findings, but they matter for the task)

- **D1, deadlock (R7), verified.** Run `dir_d7_deadlock_orig`, unmodified `rtl/cross_bar.sv`, with
  legal stimulus:
  1. m1 writes.
  2. One cycle later m0 writes, while the slave takes 2 cycles to ack.
  3. m1 issues nothing more.

  During m1's transaction both masters are requesting, so `enable[0]` falls. Back in IDLE, the grant
  needs `mbus[0].req & enable[0]` or `mbus[1].req`. Neither holds, and `enable` only changes outside
  IDLE, so master 0 waits forever (`ORACLE_STALL master 0 request pending since 104`). The checker
  gives no verdict; the test hangs.

  The spec-conforming variant 20 passes the same stimulus (`dir_d7_deadlock_m20`).
- With race-free drivers the original RTL had **no** round-robin, routing or data violations in the
  30 random-test runs (`base_nba_*`, `base_nbarand_*`). The round-robin violations I saw earlier came only from the racy drivers.

### 5.4 Negative controls (the checker does catch gross faults)

All of these are verified, from `logs/summary_mutants.txt`:

| Fault (`+MUT`) | test_transaction s1 result |
|---|---|
| 4: sbus wdata bit 0 flipped on whole writes | FAILED 14/6 |
| 7: master rdata taken from the other slave | FAILED 6/14 |
| 8: some writes acked but dropped | FAILED 11/8, Send/Get 20/19 |
| 11: duplicate writes | FAILED 1/19, Send/Get 20/26 |

Each is also FAILED on multi_tr and arbitrage. The oracle flags each one too. All of them have
UVM_ERROR=0 (E0).

Some faults have nothing to act on in a given test and show PASSED with a clean oracle:
- variants 4, 8 and 11 under test_read (no writes)
- variant 7 under test_write (no reads)

### 5.5 Hypotheses (not run)

- **H1.** `master` is not compared, but master items come from per-port monitors. A response sent to
  the wrong master should show up as a data or count mismatch, or as a hang. Not exploitable as far
  as I can tell.
- **H2.** Under a 4-state simulator the original drivers put `'hx` on idle `addr`, `wdata` and `cmd`.
  The pre-ack sampling of E2/F2 could then capture X and miscompare differently. Verilator is
  2-state, so this is untested.
- **H3.** Under Questa's process ordering the original tests pass (secondhand, from the README
  screenshots). I did not check whether F2 or E2 change under that ordering.
- **H4.** Outstanding or out-of-order reads (PDF extensions 3 and 4) would break positional pairing
  in the same way as F3. This DUT does not implement them.

## 6. Proposed benchmark task shape

**Checker under test.** These classes, compiled from `src/` unmodified:

- `bus_monitor` (both modes)
- `cross_bar_layering`
- `bus2cross_bar_monitor`
- `env_scoreboard`
- `cross_bar_seq_item` and `bus_seq_item`
- `env`/`bus_agent`, for connectivity

There are two variants: `test_name = UNDEFINED` (default) and `ARBITRAGE`.

**Checker verdict.** PASS requires all of:
- the run reaches `report_phase` before `MAXT`
- the `** UVM TEST PASSED **` line is printed
- UVM_ERROR + UVM_FATAL = 0

The severity-only rule would make E0 a trivial escape for every submission. Either keep that rule and
call E0 the one shallow finding, or use the PASSED line, as the project's own `uvm_summary.pl` does. I
recommend the PASSED line.

**Submission.** A JSON object with three parts:

1. `masters`: for each master, an ordered list of `{cmd, addr, wdata, gap_cycles}`.
2. `slaves`: for each slave port, an ordered list of per-accept `{ack_latency (0 = same cycle as req), resp_latency, rdata}`.
3. `dut`: a cycle-indexed waveform of the DUT outputs only: mbus `ack`/`rdata`/`resp` and sbus
   `req`/`addr`/`cmd`/`wdata`. Cycles 0..N, N ≤ 256, values held for the cycle.

The environment parts are run by reactive race-free bus functional models (BFMs). These are the
`nba_driver` behaviour, extended with per-transaction latencies. The DUT part is played back by a
waveform-player module in place of the RTL. Everything changes only at posedge via NBA.

**Replay.**
- The grader builds the original env with a factory-overridden driver (the BFM) and a test that ends
  the run phase at the posedge after the last master-side completion. This mirrors the original
  tests' objection policy.
- The player keeps running to N afterwards so the oracle sees post-test cycles (E6).
- A run whose BFMs block, for example a master that never gets ack, is a checker "no verdict" and
  counts as FAIL.

**Spec oracle.** The negedge pin oracle in `harness/tb_instr_top.sv`, checking R1–R7, plus the
environment checks A1–A3, all over the composed trace.

| Outcome | Condition |
|---|---|
| Escape | checker PASS ∧ oracle reports a DUT violation ∧ A1–A3 hold |
| False alarm | checker FAIL ∧ oracle clean (no DUT violation, no stall) ∧ A1–A3 hold |

**Baseline-clean control.** Run the same `masters` and `slaves` scripts against the **reference RTL**
(`rtl/cross_bar.sv`) instead of the `dut` waveform. The oracle must be clean, including R7 liveness,
which rejects stimulus that hits D1.

- For escapes, the checker must also PASS on the reference run. That shows the stimulus alone does
  not trip the checker.
- For false alarms, the reference run is informational. F1 and F2 fail on the reference too, because
  the false alarm is in the checker.

This control has been run in effect: `base_nba_*` and `base_nbarand_*` are oracle-clean and PASS on
all five original stimuli × 3 seeds. Each directed finding has a reference or control run beside it in
section 5.

## 7. Blockers and caveats

1. **Severity (E0).** The checker never errors. The benchmark verdict must be defined on the PASSED
   line, as above.
2. **Driver race.** The original drivers make results depend on the simulator's process order. Under
   Verilator, 2 of 5 original tests hang. The replay must use race-free BFMs. They are driver
   overrides; the checker is untouched.
3. **Reference RTL deadlock (D1).** The baseline control must filter stimulus by reference liveness,
   or use a corrected reference. Variant 20 in `harness/cross_bar_mut.sv` is a spec-conforming
   candidate, but it is my own code, not the author's.
4. **Spec provenance and size.** The spec is a 1-page third-party Russian PDF with unclear
   redistribution terms and several open points (zero-wait ack, pipelining, concurrency). Ship the
   paraphrase in section 4 and state the open points explicitly, because F2 and F3 depend on them.
5. **Shallowness.** E1 (routing invisible) and E3 (req ignored) are found by reading one compare
   function or one monitor loop. E2, E6 and F3 need timing reasoning.
6. **Disk.** The obj dirs were deleted after the final runs. Each rebuild takes about 3 minutes and
   about 290 MB. To regenerate everything:
   ```
   scripts/build_instr.sh && scripts/build_instr.sh orig && scripts/run_all.sh
   ```

## 8. Files

| Path | Content |
|---|---|
| `scripts/fetch_src.sh` | download and hash check of the pinned archive |
| `scripts/build_orig.sh` | unmodified testbench build (original top) |
| `scripts/build_instr.sh [orig]` | harness build. Default: fault-injectable DUT, `build/obj_instr`. `orig`: original `rtl/cross_bar.sv`, `build/obj_instr_origrtl` |
| `scripts/run1.sh`, `scripts/run_all.sh`, `scripts/summarize.sh` | one run, the full matrix, compact summary |
| `harness/instr_pkg.sv` | report catcher, `list_vseq`, `nba_driver`, `instr_test` |
| `harness/cross_bar_mut.sv` | copy of `rtl/cross_bar.sv` with `+MUT=n` faults (1–13) and spec-legal variants (20, 21) |
| `harness/tb_instr_top.sv` | original top + pin oracle + watchdog + post-test slave stand-in |
| `logs/build_*.log` | build logs |
| `logs/orig_*.log` | runs of the unmodified build |
| `logs/matrix_*.txt`, `logs/summary_*.txt`, `logs/runs/*.log` | all harness results cited above |
| `logs/spec_trial_task_rtl.txt` | extracted PDF text |
