# CSRNG checker ports: fidelity notes

Date: 2026-11-24. Scope: scenario v1 of `harness/csrng/SCENARIO.md` Section 6 (hardware
application interface 0, CSRNG enabled throughout, control conformance; generated data as tags).
Subject: the ports of the OpenTitan CSRNG UVM checker (monitor and scoreboard, layer L1) for the
two pinned versions. Access: checker side; **not to be read by the oracle author**. Nothing under
`spec_csrng/` was read for this work.

Revision 2 (2026-11-24, after `AUDIT_01.md`): Sections 2.3, 2.5, 5.7, 6.2 (B5), 6.5 and 13 are
new or changed; Section 11 reports the reruns.

**Scope limit (audit correction C4).** The tag range limits the ports to Generates of at most 7
words (`glen` <= `GL` <= 7; SV default `GL` = 4). The regression draws `glen` from 1..4095, 75 %
of the draws in 1..32 (`M item`:35-44, `E item`:35-44). 11 of 38 `master` and 8 of 38
`earlgrey_1.0.0` grammar RTL traces of the audit contain a Generate with `glen` > 7; each raises
`cfg_oob` (B2) and differs from the replay under canonical tags. A formal search with these ports
covers the regression's Generates of at most `GL` words and no others.

## 1. Scope, files and sources

### 1.1 Files

| File | Content |
|---|---|
| `csrng_checker_master.sv` | Synthesizable port, `master`. Yosys 0.71: `read_verilog -sv -formal; prep -top csrng_checker_master`: 0 warnings, 0 latches, 0 problems; 6448 cells, no multiplier, no variable shift (default bounds `NC` 6, `GL` 4, `NS` 3). |
| `csrng_checker_eg.sv` | Synthesizable port, `earlgrey_1.0.0`. Same text below the header except the module name and `IS_MASTER = 0` (6163 cells). |
| `csrng_checker_model.py` | Python port of both versions, standard library only, on canonical traces (`tools/csrng_trace.py`). `check(trace, version) -> (rejected, items, log)`. |
| `xcheck/scenarios.py` | Stimulus: ideal streams, mutants, random columns, 50 directed traces. |
| `xcheck/xcheck.py`, `xcheck/xcheck_tb.sv` | SV ports against the Python port, every output on every line. |
| `xcheck/replay_diff.py` | Python port against the original classes (`harness/replay_csrng/batch.py`). |
| `xcheck/formal_smoke.sv` | SymbiYosys smoke test (Section 11.3). |
| `xcheck/results/` | Unedited outputs of the two cross-checks (Section 11). |

### 1.2 Sources and citation prefixes

| Prefix | File (`M` = `artifacts/opentitan_csrng/master/`, `E` = `artifacts/opentitan_csrng/earlgrey_1.0.0/`) |
|---|---|
| `M mon`, `E mon` | `csrng_agent/csrng_monitor.sv` |
| `M if`, `E if` | `csrng_agent/csrng_if.sv` |
| `M item`, `E item` | `csrng_agent/csrng_item.sv` |
| `M ppm`, `E ppm` | `push_pull_agent/push_pull_monitor.sv` |
| `M scb`, `E scb` | `dv/env/csrng_scoreboard.sv` |
| `M cfg`, `E cfg` | `dv/env/csrng_env_cfg.sv` |
| `M env`, `E env` | `dv/env/csrng_env.sv` |
| `M pkg`, `E pkg` | `rtl/csrng_pkg.sv` |
| `B/` | `third_party/opentitan/hw/dv/sv/` (master checkout d19cc6e4, read only) |
| `Be/` | `third_party/opentitan_eg_csrng/hw/dv/sv/` (files at 5f6c2406, written by `harness/replay_csrng/fetch_base.sh` with `git show`) |
| SETTLED, RESULTS | `harness/replay_csrng/SETTLED.md`, `harness/replay_csrng/validation/RESULTS.txt` (line numbers of that file) |

### 1.3 Evidence labels

1. A statement with a `file:line` citation is *verified by inspection*.
2. A statement marked *executed* was reproduced on the original classes with the replay engine
   (`harness/replay_csrng/`, Verilator 5.050, original classes with the four patches of its
   `README.md` Section 3): by a SETTLED row, by a RESULTS row, or by `xcheck/replay_diff.py`
   (class and trace named).
3. A statement about the agreement of the SV ports with the Python port is *verified* by
   `xcheck/xcheck.py` (Section 11.1).
4. Every other statement about what the real checker accepts or rejects is a **HYPOTHESIS**.

## 2. Sampling convention

### 2.1 Lines

1. Trace line *i* holds the pin values during clock cycle *i*. Every monitor reads line *i*
   through a clocking block at the rising edge that ends cycle *i* (`M if`:52-55, `M ppm`:57,65;
   SETTLED Section 2, executed in both drive modes). The ports read line *i* at that edge. No
   input has a delay register.
2. One clock. There is no second time base in the slice (`SCENARIO.md` Section 3.1).
3. "Rising edge of `genbits_valid` on line *j*" is `gb_valid[j-1] = 0` and `gb_valid[j] = 1`
   (`M mon`:79, SETTLED Section 3 rows M3 to M7). The value before line 0 is irrelevant: a
   collection starts on the line of a command word, and only edges on later lines are counted.

### 2.2 Events per line

| Event on line *i* | Port reaction at the edge ending line *i* | Source | Evidence |
|---|---|---|---|
| `req_valid && req_ready` | one command word enters the monitor fifo | `M ppm`:57-61, `E ppm`:56-60 | executed, SETTLED Section 8 item 1 |
| last word of a command other than Generate (or Generate with `glen` = 0), monitor idle | item written; status = `rsp_sts` of line *i* | `M mon`:62-93, `E mon`:63-94 | executed, SETTLED M1, M14 |
| last word of a Generate with `glen` > 0, monitor idle | collection starts; edges on lines > *i* count | `M mon`:76-85 | executed, SETTLED M2, M5, M6 |
| rising edge of `gb_valid`, collection open | `gb_tag`, `gb_fips` of line *i* appended; `gb_ready` not read | `M mon`:79-81, `E mon`:84-86 | executed, SETTLED M3, M4, M7 |
| `glen`-th rising edge, or `rsp_ack`, collection open (line > start line) | item written with the words captured, including one captured on this line; status = `rsp_sts` of line *i* | `M mon`:76-93, `M if`:68-71 | executed, SETTLED M8, M9, M11, M12; `replay_diff` `rise_on_ack_line` |
| `rsp_ack` in any other situation | nothing | `M mon`:84-85 (the waiting process is killed by `disable fork`) | executed, SETTLED M10, Section 3 consequence 1 |
| command words while a collection is open | queued; decoded on the line on which the Generate item is written; each queued non-Generate command produces an item on that line with the status of that line | `M mon`:20-21,63 | executed, SETTLED M13; `replay_diff` `order_three_items_one_line_*` |
| `es_req && es_ack` | entropy item; the scoreboard reads the arbiter index (Section 2.4) and queues the seed for instance 0, drops it for instance 1 or 2, or stops with a fatal report for index 3 | `M ppm`:65-68; `M scb`:610-622, `E scb`:589-611 | executed, SETTLED Section 5 |
| item written, scoreboard thread not blocked | status comparison, model step, word and flag comparisons, in zero time | `M scb`:634-704, `E scb`:623-704 | executed, SETTLED Section 8 item 4 |
| item of a seeded Instantiate or Reseed, seed queue empty | status comparison executes; the thread then blocks until a seed is queued for instance 0; later items wait | `M scb`:643,655-667; `E scb`:629,640-654,681-694 | executed, SETTLED Section 5 (`S3_no_seed_blocks`) |
| `eot` | nothing (Section 8) | `M scb`:440-443, `E scb`:429-432 | executed, SETTLED Section 7 item 3 |

### 2.3 Order inside one line

The real bench has four processes that can act on one line: the entropy monitor with
`collect_seeds`, the command-bus monitor, `csrng_monitor`, and `process_csrng_cmd_fifo`. The
source text does not order them.

1. For every pair of processes except one, the verdict and the line of the first report do not
   depend on the order: each process runs to its blocking point within the line, and each report
   is fatal. The exception is Section 2.5 (acknowledgement and `glen`-th rising edge on one
   line): there the verdict itself depends on the order, and the ports raise `order_dep`.
2. The counters at a fatal report (`n_items`, `n_compared`), the kind of that report and the
   state left behind depend on the order in the other cases too.

**Exact order** (Python port, default; the order of the original classes under Verilator
5.050, settled by the directed traces below):

| Step | Process |
|---|---|
| 1 | The open Generate collection: capture at a rising edge; if it closes (at the `glen`-th rising edge, or else at the acknowledgement), the item is written and the commands queued on **earlier** lines are decoded (items, or a new collection). |
| 2 | If the collection closed at the `glen`-th rising edge and the scoreboard is not in the seed wait: the scoreboard runs until it blocks. |
| 3 | The seed of the line: arbiter index read, queue push or fatal report. |
| 4 | If the collection closed at the acknowledgement and the scoreboard is not in the seed wait: the scoreboard runs until it blocks. |
| 5 | The command completed by the command word of **this** line is decoded; the scoreboard runs until it blocks (also when a seed of step 3 ends its wait). |

**Canonical order** (SV ports; Python port with `defer=True`): seed; every item of the line;
scoreboard until it blocks. By fact 1 the SV ports give the verdict and the report line of the
real bench under Verilator, and under every other legal order while `order_dep` is 0. On a trace without a fatal report every output is equal in both orders. On the line
of a fatal report the SV counters and `err_kind` are those of the canonical order. Verified on
every trace of `xcheck` (Section 11.1, "SV order against exact order").

| Directed trace (`xcheck/scenarios.py`) | Result on the original classes (both versions) | Step order shown |
|---|---|---|
| `order_three_items_one_line_status`, `_word` | three items on the acknowledgement line (one Generate, two commands queued earlier), the first fails: `n_items` counts all three | 1 before 4 |
| `order_close_queued_and_new_word`, `order_last_word_on_close_line` | as above, with a command completed by a word of the same line: that item is **not** written | 4 before 5 |
| `order_rise_close_new_word_bad_status` | Generate closed at its last rising edge, failing status; the item of the same line's command word is not written | 2 before 5 |
| `order_arb3_before_item`, `order_arb3_item_ok` | seed with index 3 on the line of a command word: `n_items` = 0 | 3 before 5 |
| `order_ack_close_and_arb3` | Generate closed at the acknowledgement on a line with a seed of index 3: the item is written and not compared | 1, 3 before 4 |
| `order_rise_close_and_arb3` | Generate closed at its last rising edge on such a line: the item is compared (status and word) before the seed report | 2 before 3 |
| `order_seed_unblocks_then_item`, `order_blocked_close_seed_word` | scoreboard in the seed wait; the seed and a command word (and a closing Generate) on one line: every item of the line is written before the scoreboard resumes | 1, 3, 5 |
| `queued_gen_does_not_see_same_line_ack` | superseded by Section 2.5 item 5: with the canonical tags the run ends in a fatal report before the queued Generate can be observed; with the scoreboard's data the queued Generate **is** closed by the acknowledgement of the closing line when the predecessor closed at its last rising edge | `order_dep` |
| `seed_on_last_word_line`; SETTLED `Q10a` | seed and last word of its command on one line: the command executes on that line | 3, 5 |

The order is a property of Verilator 5.050 scheduling. The replay flag `race` marks only the
seed cases; the cases of steps 1, 2, 4 against 5 are not flagged by the replay engine.

### 2.4 The arbiter index and the one-line deferral of the SV ports

1. The scoreboard reads `cmd_arb_idx_q` in the time step of the entropy item (`M scb`:617,
   `E scb`:597). For a handshake on line *i* the value is trace column `c1` of line *i* + 1, and
   of line *i* on the last line (SETTLED Section 5; derived for the real bench, executed for the
   replay stub).
2. The Python port reads the next line directly.
3. A synchronous model does not have line *i* + 1 at the edge ending line *i*. The SV ports
   register the seed of line *i* and attribute it at the edge ending line *i* + 1 ("phase A"),
   before they process line *i* + 1 ("phase B"). A seed on the `eot` line is attributed at once
   with the index of that line.
4. Consequences:

   | Property | Statement |
   |---|---|
   | Outputs on the `eot` line | `chk_err`, `err_line` and the flags equal those of the real checker at the end of the trace. Without a fatal report every output does. With a fatal report the counters and `err_kind` are those of the canonical order (Section 2.3). Verified: the Python port in `defer` mode (the SV order) against the exact order on every trace of `xcheck` (Section 11.1). |
   | Outputs before `eot` | An effect of the seed of line *i* (model step, comparisons, `chk_err`, counters) appears on line *i* + 1. `err_line` carries the true line *i*. No effect is lost or reordered. |
   | Index 3 | The real run ends before the items of line *i* are written. The SV ports restore the counters and the scoreboard state to their values before line *i* (snapshot registers `sn_*`). `item_valid` of line *i* has already been asserted and is not retracted. |
   | Formal use | A product machine evaluates `chk_err` at the step with `eot`. A property over `chk_err` before `eot` must allow one line of latency after a seed handshake. |

### 2.5 Acknowledgement and `glen`-th rising edge on one line: `order_dep`

Audit correction C2 (`AUDIT_01.md` Section 6.2; derived from IEEE 1800-2017 4.7, not executed
on a second simulator).

1. Situation: a collection is open, the sampled `genbits_valid` rises for the `glen`-th time on
   line *j*, and `rsp_ack` is 1 on line *j*. Both branches of the monitor's `fork ... join_any`
   (`M mon`:76-85, `E mon`:81-90) become runnable at the same edge: the word branch by the update
   of the sampled value, the acknowledgement branch by the clocking event (`M if`:68-71).

   | Legal order | Item | Scoreboard |
   |---|---|---|
   | word branch first (Verilator 5.050; SETTLED M11, `V5_ack_with_last_rise`) | `glen` words, status of line *j* | compares `glen` words |
   | acknowledgement branch and the parent first, the word branch killed by `disable fork` or run after the scoreboard | `glen` - 1 words | reads the missing word as 0: `uvm_fatal` at `M scb`:678 / `E scb`:660 (if the earlier comparisons pass) |
   | acknowledgement branch first, word branch before the scoreboard thread (the item is passed by handle) | `glen` words | as the first row |

2. The ports implement the first row and raise the sticky output `order_dep` on line *j*
   (Python: `log["order_dep"]`). The flag is raised on exactly that coincidence and on nothing
   else. It is not part of `cfg_oob`.
3. **A verdict with `order_dep` = 1 is scheduling dependent.** `chk_err` = 0 then means "accepted
   under the Verilator order"; another simulator can reject the same pins. A product machine
   reports results with `order_dep` = 1 separately or assumes `!order_dep`. A design that
   acknowledges in the cycle in which its last word becomes valid reaches the coincidence.
4. Deciding test: `settle_V5_ack_with_last_rise` on an event-driven simulator.
5. Second effect of the same coincidence, found in the rerun (class `scb_data`, trace
   `queued_gen_does_not_see_same_line_ack`): if a Generate was queued before line *j*, the
   monitor starts its collection in the time step of line *j*, and its acknowledgement wait
   returns on the acknowledgement of line *j* itself; the original monitor wrote that item on
   line *j* with no word. (When the first collection closes at the acknowledgement instead, the
   queued Generate does not see that acknowledgement: `order_close_*` traces.) The ports
   reproduce this (`ack_live`). The replay's liveness twin prescribes the item later and
   returns `INVALID` for such a run, so the evidence is the item printed in the liveness
   message, not a replay verdict. The earlier directed-trace name is kept; its statement holds
   only for a close at the acknowledgement.

## 3. Inputs

### 3.1 Inputs that the checker reads

| Input | Read by | Source |
|---|---|---|
| `req_valid`, `req_ready`, `req_bus` | command-bus monitor; header fields `acmd` [3:0] (the item stores 3 bits, Section 5.6), `clen` [7:4], `flag0` [11:8], `glen` [23:12]; data words | `M ppm`:59-60, `M mon`:66-72 |
| `rsp_ack` | only while a Generate collection is open | `M mon`:84, `M if`:68-71 |
| `rsp_sts` | on the line on which an item is written | `M mon`:87, `E mon`:91 |
| `gb_valid`, `gb_tag`, `gb_fips` | only while a collection is open, at rising edges | `M mon`:79-81 |
| `es_req`, `es_ack`, `es_fips` | entropy monitor; bit 384 of the item is the seed FIPS bit | `M ppm`:67; `M scb`:667, `E scb`:653 |
| `arb_idx` | at each seed (Section 2.4) | `M scb`:617-622, `E scb`:597-611 |
| `fips_force_en`, `fips_force` | at each Instantiate and Reseed model step (UVM mirror) | `M scb`:513-515,536-538; `E scb`:503-505,522-524 |
| `reseed_interval` | at each Generate model step (UVM mirror), all 32 bits | `M scb`:569, `E scb`:547 |
| `eot` | freezes the port; raises nothing | `M scb`:440-443 |

### 3.2 Inputs that the checker does not read

| Input | Reason |
|---|---|
| `gb_ready` | `csrng_monitor` reads `genbits_valid`, `genbits_bus`, `genbits_fips` through `csrng_if.mon_cb` and never `genbits_ready` (`M mon`:79-81). The genbits `push_pull_monitor`, which detects `valid && ready`, is connected to nothing in host mode (`M env`:70-76 connects only `m_edn_agent[i].monitor` and the entropy monitor). Executed: SETTLED Section 8 item 2. |
| `enable` | Constant 1 in v1. `enable = 0` raises `cfg_oob`. The scoreboard polls the mirror of `CTRL.ENABLE` (`M scb`:148-152; `E scb`:79-101,113-116); with the enable constant the poll never ends. |
| `clk` domain of `rsp_sts` outside item lines, `req_bus` outside `req_valid && req_ready`, `gb_tag`/`gb_fips` outside rising edges of a collection | Not sampled (Section 2.2). |

### 3.3 Inputs of the scenario flags only

`scn_oob` is computed from `req_valid`, `req_ready`, `req_bus`, `rsp_ack` (as the time reference of
obligation E2), `es_req`, `es_ack` and `reseed_interval`. It keeps running after `chk_err`.

## 4. Line-by-line mapping

Port constructs are named as in `csrng_checker_master.sv` (identical in `csrng_checker_eg.sv`)
and, in brackets, as in `csrng_checker_model.py`.

### 4.1 Command-bus and entropy monitors (`push_pull_monitor`)

| `M ppm` | `E ppm` | Original | Port construct |
|---|---|---|---|
| 23-24 | 23-24 | `@(posedge cfg.vif.rst_n)` before any collection | State at line 0 (Section 7) |
| 55-62 | 54-61 | Push agent: item per `ready && valid` at a clocking event | `if (req_valid && req_ready)`: parser step [`_pin`] |
| 63-76 | 62-75 | Pull agent: item per `req && ack`; the four-phase wait is not taken (`pull_handshake_type` keeps its default, two-phase, for the entropy agent) | `if (es_req && es_ack)`: seed event [`_seed`]; an acknowledgement two lines wide gives two seeds |
| 136-145 | 135-144 | `create_and_write_item`: `h_data`, `d_data` of the clocking block | Data words: `c_add_n`; seed: FIPS bit and identity (Section 5.2) |

### 4.2 `csrng_monitor::collect_valid_trans`

| `M mon` | `E mon` | Original | Port construct |
|---|---|---|---|
| 33-36 | 33-36 | Start after the first rising edge of `rst_n` | State at line 0 |
| 57 | 58 | `wait (cfg.in_reset == 0)` / `cfg.under_reset` | No reset after line 0 (A9) |
| 62-63 | 63-64 | `for (i = 0; i <= cs_item.clen; i++) csrng_cmd_fifo.get(item)` | Parser `p_open`, `p_need`, `p_k`; the monitor takes command `m_next` when `m_next < n_cplt` and no collection is open [`while self.gen is None and self.m_next < self.n_cplt`] |
| 66 | 67 | `acmd = acmd_e'(h_data[3:0])`, 3-bit enum (`M pkg`:29,79-86; `E pkg`:47-56) | `t_a3 = c_a4[2:0]` (Section 5.6) |
| 67 | 68 | `clen = h_data[7:4]` | `p_need_n = clen` |
| 68 | 69-73 | `flags`: raw 4 bits (`M`); `MuBi4True`/`MuBi4False` (`E`) | `c_ft = (req_bus[11:8] == 4'h6)`; the scoreboard reads only `flags != MuBi4True` in both versions |
| 69 | 74 | `glen = h_data[23:12]` | `c_glen`, table `t_gl` |
| 72 | 77 | `cmd_data_q.push_back` | `c_add_n[32k +: 32]` (the scoreboard packs the words, `M scb`:645-648) |
| 76-85 | 81-90 | `fork` Generate collection / `wait_cmd_ack_or_rst_n()` `join_any` | `gen_open`; closing condition `nw == glen || rsp_ack` |
| 77 | 82 | `if (acmd == GEN)`; with `glen` = 0 the loop body never runs | `(t_a3 == GEN) && (t_gl != 0)` opens a collection; every other command writes its item at once |
| 78-79 | 83-84 | `@(posedge mon_cb.cmd_rsp.genbits_valid)`, `glen` times | `gb_valid && !gv_prev_q` |
| 80-81 | 85-86 | `genbits_q.push_back(genbits_bus)`, `fips_q.push_back(genbits_fips)` | `i_wok` (tag form, Section 5), `i_wf`, count `i_nw` |
| 84; `M if`:68-71,73-85 | 89; `E if`:68-71,73-82 | `wait_cmd_ack_or_rst_n`: first clocking event *after* the call with `csrng_rsp_ack` | `rsp_ack` read only on lines after the start line (the collection is opened after the capture code of the line) |
| 87 | 91 | `cs_item.status = mon_cb.cmd_rsp.csrng_rsp_sts` | `i_sts = rsp_sts` of the line of the write |
| 90-93 | 94 | `analysis_port.write(cs_item)` (`M`: unless `cfg.in_reset`) | `item_valid`, `n_items`; the item is available to the scoreboard on the same line |
| 94 | 95 | coverage sample | not modelled (`en_cov`; no check) |
| 99 | 100 | exit on reset | A9 |
| 110-161 | 111-162 | `collect_request`: device mode only | not instantiated (`if_mode = Host`, `M env`:43) |

### 4.3 Scoreboard, `master` (`M scb`)

| Lines | Original | Port construct |
|---|---|---|
| 51-62 | Arrays sized `cfg.m_num_apps` (= 3: two hardware instances and the software instance); `cmd_sts` all `CMD_STS_SUCCESS` | Instance 0 only (A8); `cmd_sts_q <= 0` |
| 83-104 | `run_phase`: `collect_seeds`, reset watcher, one `process_csrng_cmd_fifo` per instance | The three phases of a line (Section 2.3) |
| 88-93, 121-136 | `handle_disable` on reset: flush, uninstantiate, `cmd_sts = SUCCESS` | Runs once before line 0 (Section 7) |
| 140-160 | `wait_es_item_or_disable`: `wait(es_item_q[app].size() > 0)` against a backdoor poll of `CTRL.ENABLE`; 1 s timeout | `s_wait`; the poll never ends (A10); the timeout is not modelled (A11) |
| 162-432 | `process_tl_access` | Start-up writes only: the static configuration inputs (A12) |
| 440-443 | `check_phase`: `super.check_phase` and a TODO | `eot` raises nothing (Section 8) |
| 446-458 | `block_encrypt` (AES DPI) | Not modelled: tags (Section 5) |
| 460-491 | `ctr_drbg_update`: `if (!cfg.status[app]) cmd_sts[app] = INVALID_CMD_SEQ`; then the update | `if (!st_n) cmd_sts_n = STS_INVALID_CMD_SEQ` in the `RES`, `GEN`, `UPD` branches; state: `eq` (Section 5.3) |
| 493-517 | `ctr_drbg_instantiate`: `if (cfg.status) cmd_sts = INVALID_CMD_SEQ`; key and V cleared; `status = 1`; update; `reseed_counter = 0`; `compliance = fips || (mirror(fips_force_enable) == MuBi4True && fips_force[app])` | `INS` branch: `cmd_sts_n`, `st_n = 1`, `rc_n = 0`, `compl_n = (sd & sf) \| force_c`, `eq_n` |
| 519-540 | `ctr_drbg_reseed`: `if (!cfg.status) cmd_sts = INVALID_CMD_SEQ`; update; `reseed_counter = 0`; `compliance` as above | `RES` branch |
| 542-549 | `ctr_drbg_uninstantiate` | `UNI` branch: `st_n`, `rc_n`, `compl_n`, `eq_n` cleared |
| 563-571 | Generate: `if (!status) INVALID_CMD_SEQ; else if (glen == 0) {INVALID_GEN_CMD; return;} else if (reseed_counter == mirror(reseed_interval)) RESEED_CNT_EXCEEDED` | `GEN` branch, `IS_MASTER`: same chain; `skip` for the early return |
| 572-596 | optional update (`clen != 0`), `glen` blocks pushed to `prd_genbits_q`, update | No state bits: both the model and the reference stream use this function (Section 5.5) |
| 597 | `cfg.reseed_counter[app] += 1` (also when uninstantiated) | `rc_n = rc_n + 1` |
| 600-630 | `collect_seeds` | Seed event; `E_ARB` |
| 608 | `DV_CHECK_FATAL(uvm_hdl_check_path(...))` at time 0 | Passes in the real bench and in the replay stub; not modelled |
| 611-615 | seed XOR life-cycle constant | Data only (Section 5.5) |
| 617 | `uvm_hdl_read(cmd_arb_idx_q_path, cmd_arb_idx)` | `arb_idx` of the next line (Section 2.4) |
| 618-622 | `if (cmd_arb_idx < cfg.m_num_apps) es_item_q[idx].push_back else uvm_fatal` | index 0: push `q_*`; 1, 2: dropped (never read in the slice); 3: `err_kind = 4` |
| 623-628 | coverage | not modelled |
| 634-637 | `csrng_cmd_fifo[app].get(cs_item[app])`; clear `cs_data`, `es_data`, `fips` | take item `s_next`; `sd`, `sf` default 0 |
| 642-644 | `DV_CHECK_EQ_FATAL(cs_item.status, cmd_sts[app])` for hardware instances | `i_sts != cmd_sts_n`: `err_kind = 1`; counted in `n_compared` |
| 645-648 | `cs_data` from `cmd_data_q` | `c_add` (384 bits; used for the comparison of Section 5.3 only) |
| 649 | coverage sample (the replay counts status comparisons here) | `s_next` is the number of status comparisons |
| 652-668 | `INS`, `RES`: `if (flags != MuBi4True)`: wait for a seed, `pop_front`, seed data and FIPS bit | `!t_ft`: `s_wait` or pop of `q_*[0]` |
| 659-664 | disabled path of the wait | never taken (A10) |
| 669-673 | `ctr_drbg_instantiate` / `ctr_drbg_reseed` | `INS` / `RES` branch |
| 676 | `ctr_drbg_generate(app, glen, clen, cs_data)` | `GEN` branch |
| 677-680 | `for (i < glen)`: `DV_CHECK_EQ_FATAL(genbits_q[i], prd_genbits_q[app][i])`, `DV_CHECK_EQ_FATAL(fips_q[i], cfg.compliance[app])` | loop over `w < gl3`: `!(w < nw && wok[w] && gate)`: `err_kind = 2`; `wfl[w] != compl_n`: `err_kind = 3`; each word reached counts in `n_words` |
| 681-688 | coverage | not modelled |
| 691 | `prd_genbits_q[app].delete()` | no state |
| 693-696 | `UPD`: `ctr_drbg_update` | `UPD` branch |
| 697-699 | `UNI` | `UNI` branch |
| 700-703 | `default: cmd_sts = INVALID_ACMD` | `default` branch (`acmd` 0, 6, 7 after truncation) |

### 4.4 Scoreboard, `earlgrey_1.0.0` (`E scb`)

Rows that differ from Section 4.3; every other row maps to the same construct with the line
numbers given in the code comments.

| Lines | Original | Port construct |
|---|---|---|
| 12-27 | Fixed arrays of `NUM_HW_APPS + 1` = 3; `cmd_sts` initialised in the declaration | as `master` |
| 61-64, 76-103 | `handle_disable` is a permanent task: waits for the mirror of `CTRL.ENABLE` to equal `MuBi4False` (1 s timeout), clears the scoreboard, waits for `MuBi4True` | Runs once before the `CTRL` write (Section 7); never afterwards (A10, A11) |
| 107-124 | `wait_es_item_or_disable`, poll for `MuBi4False` | `s_wait` |
| 449-481 | `ctr_drbg_update` with the status rule at :458-460 | as `master` |
| 509-526 | `ctr_drbg_reseed` has no status statement of its own; `ctr_drbg_update` at :520 applies :458-460 | `RES` branch: `if (!st_n) cmd_sts_n = INVALID_CMD_SEQ` (same effect as `M scb`:530-532) |
| 546-549 | Generate: `if (reseed_counter == mirror(reseed_interval)) RESEED_CNT_EXCEEDED`; no test of `cfg.status`, no early return for `glen` = 0 | `!IS_MASTER`: `RESEED_CNT_EXCEEDED` first |
| 550-552 | optional update if `additional_input` is non-zero (data value) | Section 5.5 |
| 575 | final `ctr_drbg_update`, executed for every Generate: applies :458-460 | `if (!st_n) cmd_sts_n = INVALID_CMD_SEQ` after the reseed test, overriding it |
| 576 | `reseed_counter += 1` for every Generate, `glen` = 0 included | `rc_n + 1`, no `skip` |
| 581, 598-611 | `bit [1:0] cmd_arb_idx`; `case`: 0, 1, 2 push; `default` fatal | as `master` |
| 621 | `process_csrng_cmd_fifo(bit [NUM_HW_APPS-1:0] app)` | instance 0 |
| 629 | status comparison for every instance of the loop (hardware only: `:66`) | as `master` |
| 637-656 | `INS` | `INS` branch |
| 657-674 | `GEN`; comparisons at :660, :662 | `GEN` branch |
| 669-670 | `genbits_fips_previous[SW_APP]`, `genbits_fips_received[SW_APP]` written for every instance | coverage only; not modelled |
| 675-677, 678-696, 697-699 | `UNI`, `RES`, `UPD` | branches |

Correction of `harness/csrng/INTERFACE_CHECKER.md` Section 2, version table, rows 2 and 3: the
table states that in `earlgrey_1.0.0` a Reseed or Generate on an uninstantiated instance has no
status effect. Both set `CMD_STS_INVALID_CMD_SEQ` through `ctr_drbg_update` (`E scb`:458-460,
called at :520 and :575). Executed: `replay_diff` directed traces `res_uninst_sets_3` and
`gen0_uninst_sets_3` are accepted by the original `earlgrey_1.0.0` scoreboard with status 3 on
the following item. The version difference that remains is `glen` = 0 on an instantiated
instance: `master` expects status 2 and does not step the model; `earlgrey_1.0.0` expects no
status change and steps the model (`gen0_inst_then_gen_sts2`, `gen0_inst_then_gen_sts0`).

### 4.5 Base classes

| Lines | Original | Port |
|---|---|---|
| `B/dv_lib/dv_base_scoreboard.sv`:24-48 | `monitor_reset`: `cfg.reset_asserted()`, at the rising edge `reset()` (RAL reset) and `cfg.reset_deasserted()` | Section 7 |
| `B/dv_lib/dv_base_env_cfg.sv`:15,31 | `en_scb = 1`, `under_reset = 0` | scoreboard connected (A13) |
| `B/dv_base_agent/dv_base_monitor.sv`:30-35 | `run_phase` forks `collect_trans` | overridden by `csrng_monitor::run_phase` (`M mon`:32-43) |
| `B/dv_base_agent/dv_base_agent_cfg.sv`:36 | `bit in_reset` | 0 after reset release |
| `B/dv_utils/dv_macros.svh`:371-387 | `DV_SPINWAIT_EXIT`: `WAIT_` against `EXIT_`, `disable fork` | the monitor body runs to its end; the second branch is `wait (cfg.in_reset)` (A9) |
| `B/dv_utils/dv_macros.svh`:412-426 | `DV_SPINWAIT`, `DV_WAIT_TIMEOUT`: fatal after `TIMEOUT_NS_` | A11 |
| `B/csr_utils/csr_utils_pkg.sv`:543-627 | `csr_spinwait`: backdoor poll every 1 ns, fatal after `timeout_ns` | A10, A11 |
| `uvm_tlm_analysis_fifo` | unbounded fifo, `get` blocks when empty | SV: tables indexed by command number (bound B1); Python: lists |

## 5. The tag abstraction

### 5.1 Definition used by the ports (binding mapping: `harness/replay_csrng/README.md` Section 6)

1. *Reference history* of a trace (`ctrace.reference_ops`): the commands in order of their last
   word, with the 4-bit `acmd`. Instantiate executes if the reference instance is
   uninstantiated; Reseed, Update, and Generate with `glen` > 0 and fewer than
   `reseed_interval` Generates since the last (re)seed, if instantiated; Uninstantiate always;
   every other header is ignored. A seeded Instantiate or Reseed that executes takes the first
   seed handshake between its header line and its acknowledgement line (the first
   acknowledgement after its last word and before the next header; without one, the line before
   the next header). If there is none, the history ends at that command.
2. *Request in progress* on a line: the most recent command with 4-bit `acmd` = 3 whose header
   was transferred on or before the line.
3. Blocks `B0..B7` of a Generate that executes in the reference history: computed by the
   **real scoreboard functions of the same version** (`ctr_drbg_*`, AES DPI model) applied to
   the reference history.
4. `gb_tag = k` (`k` in 0..6): the word equals `Bk` of the request in progress. `gb_tag = 7`:
   it equals none of `B0..B7`. A tag 0..6 on a line whose request in progress has no stream is
   not realisable; concretisation writes a junk word there, and labelling returns 7.

### 5.2 What each tag value stands for, for the checker

The scoreboard compares captured word *i* of an item with its own prediction *i*
(`M scb`:678, `E scb`:660). Under the mapping:

| Situation at the capture | Real data comparison of word *i* | Port |
|---|---|---|
| tag = *i*; the request in progress is the Generate being collected; that Generate has a stream; the scoreboard model has the reference state when it processes the item | equal | pass |
| tag = *k* != *i*, *k* in 0..6 | `Bk` against prediction *i*: unequal (A1) | fail |
| tag = 7 | junk word: unequal (A1) | fail |
| the request in progress is a later Generate than the one being collected (a Generate header was transferred while the collection was open) | block of another request: unequal (A1) | fail (`g_idx != c`) |
| the Generate being collected has no stream in the reference (instance not instantiated, `glen` = 0, reseed count reached, history ended, `acmd` with bit 3 set) | junk word: unequal | fail (`t_ok = 0`) |
| the scoreboard model state differs from the reference state | prediction from another key or counter: unequal (A1) | fail (`eq = 0`) |
| word *i* not captured (`i >= genbits_q.size()`) | queue read past the end returns 0 (SETTLED Q8) against a non-zero block (A1) | fail |

The FIPS flag, the status, the header fields, the seed FIPS bit and the arbiter index are
concrete; no abstraction applies to them.

### 5.3 State comparison in one bit (`hist_eq`, bit mode)

The scoreboard model and the reference history process the same command list in the same order;
the scoreboard possibly later (seed wait). They differ in which commands they execute: the
scoreboard executes every command (`M scb`:651-703); the reference only those of Section 5.1.
The port computes, when a command's last word is transferred, the reference attributes of that
command (`t_ok`, `t_want`) and, when the scoreboard processes the item, the bit `eq`:

| Scoreboard step | `eq` after the step |
|---|---|
| Instantiate, executed by the reference | 1 if unseeded; if seeded: the seed popped is the reference seed of this command (`owner == want`) |
| Instantiate, not executed by the reference, reference instantiated and *fresh* (no operation since its own Instantiate), same additional data (384 bits) and same seededness | 1 if unseeded; if seeded: the seed popped is the reference seed of the reference's Instantiate |
| Instantiate, any other case | 0 |
| Reseed | `eq` and executed by the reference and (unseeded or the seed popped is the reference seed) |
| Update | `eq` and executed by the reference |
| Generate, executed by the model | `eq` and stream defined; the comparison uses `eq` before the step |
| Generate with `glen` = 0 on an instantiated model, `master` | unchanged (`M scb`:565-568 returns) |
| Uninstantiate | 0 |
| other `acmd` | unchanged |

Seed identity: each seed handshake is labelled, on its line, with the command whose reference
seed it is (the command with the latest header, if the handshake is the first one in that
command's window and the window is open), or with no command. A queue entry carries that label
and the FIPS bit.

### 5.4 Soundness argument

Assumptions, stated with every result:

| ID | Assumption | Violation |
|---|---|---|
| A1 | The AES-256 outputs involved are generic: two blocks are equal only if they are produced from the same key and counter value; no block is zero; no block equals a junk word. | probability about 2^-128 per comparison |
| A2 | Seeds are generic: seeds of different handshake lines differ, and `seed ^ additional data` of one command equals that of another only if seed line and additional data are equal. | holds for `ctrace.default_seed` and, with probability 1 - 2^-384 per pair, for the RTL harness seeds |
| A3 | Control of the checker does not depend on data values other than those the port keeps concrete (header fields, seed FIPS bit, zero/non-zero and equality of additional data). | by inspection: Sections 4.2 to 4.4 |

Argument.

1. *Terms.* The model state (key, V) after any command sequence is a term over
   `Z` (zero state), `U(s, m)` (`ctr_drbg_update` with material `m`) and `A(s, g)` (`g` counter
   increments): Instantiate is `U(Z, m)` (`M scb`:507-511), Reseed and Update are `U(s, m)`,
   Generate is an optional `U(s, add)`, `A(., glen)`, `U(., add)` (`M scb`:572-596). Material
   is `(seed, additional data)`; an unseeded command has seed 0 (`M scb`:636,665-667). Under A1
   and A2 two terms denote the same state iff they are identical, and block *i* of one state
   equals block *k* of another iff the terms are identical and *i* = *k*.
2. *Term mode.* The Python port computes both terms (hash-consed) and takes "stream defined and
   terms equal" as the data-match condition. By item 1 this is exact under A1, A2.
3. *Bit mode.* Let `j` be the last Instantiate the reference executed and `c2` the last
   Instantiate the scoreboard executed. If `c2 = j`, both terms start from `U(Z, m_j)` (equal
   iff the seeds are identical: `owner == want`) and stay equal exactly as long as every later
   command is executed by both or by neither: the rules of Section 5.3. If `c2` is later than
   `j`, the scoreboard term restarts at `U(Z, m_c2)`. If the materials differ the terms differ
   until the next Instantiate. If they are equal and the reference is fresh, the terms are
   equal: the "fresh" rule. If they are equal and the reference is **not** fresh, the terms
   differ now, and can become equal later if the scoreboard executes commands that the reference
   ignores and that repeat the reference's operations. Bit mode does not follow that case: it
   sets `eq = 0` and raises `hist_oob` (bound B4).
4. Therefore: bit mode equals term mode on every Generate of every trace without `hist_oob`.
   Verified: `eq_disagree_unflagged = 0` on every Generate of `xcheck` and of `replay_diff`
   (Section 11).
5. *Against real data.* `replay_diff` runs every trace through the real classes with real data
   (concretised, or as simulated on the RTL) and through the port on tags (as written, and as
   labelled from the real data). Result: Section 11.2.

Executed witnesses of the non-obvious cases (`replay_diff`, class `directed`, both versions):

| Trace | Real scoreboard | Mechanism |
|---|---|---|
| `second_ins_identical`, `second_ins_clen1_zero` | data comparison passes after a second identical unseeded Instantiate | fresh rule, unseeded |
| `second_ins_other_data` | data comparison fails | materials differ |
| `stale_seed_then_second_ins` | data comparison passes | a seed queued before the first Instantiate shifts the queue; the second Instantiate pops the reference seed (fresh rule, seeded) |
| `third_ins_after_gen0` (`earlgrey_1.0.0`) | data comparison passes | the model steps on `glen` = 0, the reference stays fresh, a third Instantiate meets it again |
| `hist_oob_reinstantiate` | data comparison fails | reference not fresh; port flags `hist_oob` |
| `hist_oob_states_meet` | data comparison **passes** | after the re-instantiation the scoreboard executes `acmd` 0xC as an Update that the reference ignores; term mode agrees with the real classes, bit mode rejects and is flagged |
| `gen_header_while_open` | data comparison fails | tag refers to the new request |
| `spurious_seed_used_by_reseed` | data comparison fails | queue order (H10) |

### 5.5 What the abstraction hides

1. Every defect in the arithmetic of the scoreboard's CTR_DRBG or of the AES model, in either
   direction: the reference stream is computed by the same functions.
2. The condition for the additional-data update before the blocks of a Generate: `clen != 0`
   (`M scb`:572) against "additional data non-zero" (`E scb`:550). The reference of each
   version follows its own scoreboard, so the tag of a correct RTL word is the same in both
   cases only if the RTL agrees with that scoreboard. On the RTL traces of the validation every
   word carries its index (RESULTS:`RTL labeller` lines).
3. Byte and word order of seed, additional data and generated words; the life-cycle constant
   (`M scb`:611-615).
4. Defects that need a specific data value: a block collision, an all-zero block against a
   missing queue entry.
5. The width of `cs_data`: data words 12 to 14 of a command with `clen` > 12 fall outside the
   384-bit value (`M scb`:645-648). The port reproduces this in the additional-data comparison;
   `replay_diff` `clen_13` is accepted by the real classes.

### 5.6 `acmd` is stored in 3 bits

`cs_item.acmd = acmd_e'(item.h_data[3:0])` (`M mon`:66, `E mon`:67) casts 4 bits to an enum of
3 bits (`M pkg`:29,79-86: `CmdWidth = 3`; `E pkg`:47-56). Executed: `replay_diff`
`acmd_b_is_generate` (header nibble 0xB: the item carries `acmd` = 3 and the monitor collects a
word) and `acmd_9_is_instantiate`. The ports use bits [2:0] for the monitor and the scoreboard
and bits [3:0] for the reference history and for `scn_oob[0]`, as `ctrace.py` and `replay.py` do.
`ctrace.monitor_twin`, the liveness reference of the replay engine, uses 4 bits: for a header
0xB with `glen` > 0 it prescribes an item on the line of the last word, while the original
monitor opens a collection. A replay of such a trace that does not end in a fatal report fails
the liveness check and returns `INVALID`. This is the cause of both `INVALID` runs of
`replay_diff` (`master` `random_91`, `random_105`, Section 11.2); in both the items the original
monitor wrote equal the items of the port.

### 5.7 The abstraction is sound and not complete: `tag_oob`

Audit disagreement D1 (`AUDIT_01.md` Section 5.2), reproduced here (`replay_diff` class
`scb_data`, Section 11.2).

1. *Sound*: if the port passes a word comparison, the real comparison of every real-data trace
   with that label passes (Section 5.4).
2. *Not complete*: the scoreboard always predicts a definite 128-bit word
   (`prd_genbits_q[app][i]`, `M scb`:590, `E scb`:569). The tag alphabet names blocks of the
   **reference** stream of the request in progress and "none of them". When the prediction is
   not one of those blocks, real data equal to the prediction passes `M scb`:678 / `E scb`:660,
   and every such word has tag 7. The port, like the canonical concretisation, takes tag 7 as a
   word that differs from the prediction, and rejects.
3. D1 itself: seed handshake before the Instantiate header. `collect_seeds` queues the seed
   whatever command is outstanding (`M scb`:617-619, `E scb`:597-600); the Instantiate pops the
   queue head (`M scb`:657-667, `E scb`:642-653). The reference history gives that command no
   seed and ends (`ctrace.reference_ops`), so no stream is defined and no tag names the
   scoreboard's block. Real classes: ACCEPT with the scoreboard's block on the bus; port: REJECT.
   The port was wrong against its contract and raised no flag.
4. The class is wider than D1. It is every word comparison in which the scoreboard's prediction
   is not a block the tag can name:

   | Cause (port condition at the comparison of a captured word) | Example |
   |---|---|
   | model state differs from the reference state (`hist_eq` = 0) | seed consumed that the reference attributes to no command or to another one (before the header, after the acknowledgement, queue shifted); second Instantiate with other data; any command the model executes and the reference does not |
   | the reference defines no stream for the Generate (`t_ok` = 0) | Generate on an uninstantiated instance (prediction from the zero state); reseed count reached; `glen` = 0 history; header nibble 0xB; history ended |
   | the tag refers to a later request (`g_idx != c`) | Generate header transferred while a collection is open |

5. Decision: **flag, not model.** Exact modelling needs a tag value "equals the scoreboard's
   prediction", which `INTERFACE.md` Section 5 does not have and which the oracle could not
   judge (the prediction is checker-internal). The ports raise the sticky bound `tag_oob` (B5,
   part of `cfg_oob`) at the comparison: a captured word fails the data comparison while one of
   the three conditions holds. The flag is raised at the comparison rather than at the
   precondition "seed before the Instantiate header" because the precondition covers one row of
   the table only. A missing word, and a wrong tag while the prediction is nameable, are
   definite mismatches and raise no flag.
6. Meaning of `chk_err` with `tag_oob`: the canonical concretisation of the trace is rejected;
   the real-data trace that carries the scoreboard's prediction on that word passes that
   comparison. Executed: Section 11.2, class `scb_data`.
7. Real-data behaviours that no tag-level trace can express (complete list for the slice):
   a. a word equal to the scoreboard's prediction where the prediction is not a reference
      block of the request in progress (item 4);
   b. a word equal to block *k* >= 7 of the request (hence the bound `glen` <= 7);
   c. a word equal to a block of another request, to zero, or to another specific non-reference
      value (all are tag 7; they differ in the real comparison only through a or through the
      collisions excluded by A1);
   d. seed and additional-data values other than: seed identity by handshake line, the seed
      FIPS bit, and the data words as transferred (Section 5.5).

## 6. Abstractions, bounds and flags

### 6.1 Abstractions

| ID | Abstraction | Justification |
|---|---|---|
| A4 | Data as tags; state comparison in one bit. | Section 5 |
| A5 | Per-command tables instead of the two fifos (`csrng_monitor.csrng_cmd_fifo`, `scoreboard.csrng_cmd_fifo[0]`). Entry *c* holds the fields and reference attributes of command *c* and its item; `m_next` and `s_next` are the read pointers. | Both fifos are first-in first-out and each element is written once. The Python port keeps lists. |
| A6 | Zero-time path from the command word to the item, and from the item to the comparisons. | `uvm_tlm_analysis_fifo`, `get`, the model functions contain no time-consuming statement; executed (SETTLED Section 8 item 4). |
| A7 | The loop "until the scoreboard blocks" is unrolled `NC` times per phase; the monitor's "decode queued commands" loop `NC` times. | Each iteration finishes one item or blocks. |
| A8 | Instance 0 only; instance 1 and the software instance idle. | Per-instance state is disjoint except for seeds and disable (`M scb`:17-35, `E scb`:12-27); `SCENARIO.md` X1, X2. Seeds attributed to instance 1 or 2 are never read. |
| A9 | No reset after line 0. `cfg.in_reset` / `cfg.under_reset` constant 0. | `SCENARIO.md` Section 6.1 item 4. Excludes `M mon`:45-53,90,99; `M scb`:88-93. |
| A10 | `CTRL.ENABLE` constant true: the "disabled" return of `wait_es_item_or_disable` and (`E`) the clearing branch of `handle_disable` never execute after line 0. | `SCENARIO.md` Section 6.1; executed for the opposite case (SETTLED `Q11_ctrl_write_late`). |
| A11 | No timeout. A seed wait longer than 1 s of simulated time ends in `uvm_fatal` in the real bench (`M scb`:142-159, `E scb`:109-123; `B/dv_utils/dv_macros.svh`:412-426). In `earlgrey_1.0.0`, `handle_disable` waits for the enable to become false with a 1 s timeout (`E scb`:79-82; `B/csr_utils/csr_utils_pkg.sv`:617-623). | The trace carries no clock period. Scenario bound T1 (Section 6.4). The replay stub does not model the timeout (`harness/replay_csrng/common/csr_utils_pkg.sv`:11). HYPOTHESIS D3 (Section 10.2). |
| A12 | Static configuration: `fips_force_en`, `fips_force`, `reseed_interval` stand for the UVM mirrors after the start-up writes. | Mirror updated in the address phase (`M scb`:183-185, `E scb`:150-152); no TL access after line 0. Executed: SETTLED `Q7_fips_force_mirror`, `Q7_fips_force_mirror_off`. |
| A13 | `cfg.en_scb = 1`. | Default (`B/dv_lib/dv_base_env_cfg.sv`:15); the monitors are connected only then (`M env`:70-76, `E env`:76-82). With `en_scb = 0` (`csrng_intr`, `csrng_alert`, `csrng_err`) the checker is inert; not a port parameter. |
| A14 | 2-state. `csrng_rsp_sts` is `'z` when undriven (`M if`:33-34, `M pkg`:64); buses are X outside valid in the real bench. | `SCENARIO.md` X13; SETTLED Section 10 item 1. |
| A15 | `eot` freezes the port. | No end-of-test check exists (Section 8). |
| A16 | Order inside a line: exact order in the Python port, canonical order in the SV ports (Section 2.3). | Verdict and report line are order independent; the exact order is executed on Verilator only. |
| A17 | Order of the two fork branches when the acknowledgement and the `glen`-th rising edge fall on one line: the word is captured before the item is written. | Executed (SETTLED M11). The source leaves the order to the scheduler (D4, Section 10.2). |

### 6.2 `cfg_oob`: bounds of the port (sticky)

| ID | Raised on the line on which | SV default | Python default |
|---|---|---|---|
| B0 | `enable = 0` (every line) | | |
| B1 | a header is transferred while `NC` headers have been transferred | `NC = 6` | none |
| B2 | the last word of a Generate (3-bit `acmd`) with `glen > GL` is transferred | `GL = 4`; at most 7 (tag range) | 7 |
| B3 | a seed is queued for instance 0 while `NS` seeds are queued | `NS = 3` | none |
| B5 (`tag_oob`) | the scoreboard reports a data mismatch on a captured word whose prediction no tag can name (Section 5.7) | | same |
| B4 (`hist_oob`) | the last word of an Instantiate (3-bit `acmd`) is transferred that the reference does not execute, while the reference is instantiated and **not fresh**, with the additional data and seededness of the reference's Instantiate | | same |

1. No bound on `reseed_interval`: the comparison `reseed_counter == mirror` is on all 32 bits and
   the counter cannot exceed `NC`; the 32-bit wrap of `cfg.reseed_counter` (`M cfg`:85) needs 2^32
   Generates.
2. No bound on `clen` (0..15), on the number of lines, on any delay, or on the number of words a
   design presents.
3. After B1, B2 or B3 the port's verdict is not claimed. B1 to B3 and the scenario flags are not
   changed by `chk_err`: after the fatal report the bounds freeze and the scenario flags keep
   running.
4. `bound_oob` (B1 to B3), `hist_oob` (B4) and `tag_oob` (B5) are separate debug outputs. A formal run assumes
   `!cfg_oob` on every line.
5. The Python port also raises `bound_oob` for a `c1` value above 3 (the SV input has two bits).

### 6.3 `scn_oob`: outside the scenario of the regression (sticky; the port stays faithful)

Same conditions as `replay.py::scn_oob` (`SCENARIO.md` Section 6.3), in synchronous form.
Verified equal to the replay's `scn_oob` on every trace of `replay_diff` (Section 11.2).

| Bit | Raised on the line on which |
|---|---|
| 0 | a header is transferred that is: the first header and not Instantiate; a later header that is Instantiate; any header after an Uninstantiate header; 4-bit `acmd` outside 1..5; Generate with `glen` = 0; `clen` > 12; Uninstantiate with `clen` != 0 |
| 1 | `req_valid` was high without `req_ready` on the previous line and is now low or `req_bus` changed (E1); a header is transferred and no `rsp_ack` occurred between the first line on which the previous header was presented and the line before this header was presented (E2); `es_ack` without `es_req`; `es_ack` on two consecutive lines (E4) |
| 2 | `reseed_interval != 0xFFFFFFFF` (every line) |

The six out-of-grammar streams of the replay validation (Generate first, second Instantiate,
command after Uninstantiate, reseed interval 1, invalid `acmd`, `glen` 0) are rejected by the
real scoreboard on real RTL (RESULTS:610-615, 1606-1611). The ports reproduce each rejection
(verdict, item count, `n_compared`, report line: `replay_diff` class `oog`) and raise
`scn_oob[0]` or `scn_oob[2]` on each.

### 6.4 Out-of-scenario conditions that no flag detects

| ID | Condition | Why undetected |
|---|---|---|
| U1 | Activity on hardware interface 1 or on the software instance | not in the trace |
| U2 | A reset, a disable, or any TL access after line 0 | not in the trace (A9, A10, A12) |
| U3 | T1: more than 1 s of simulated time in a seed wait (both versions) or with CSRNG enabled (`earlgrey_1.0.0`) | no clock period in the trace (A11) |
| U4 | X or Z on a sampled pin | 2-state (A14) |
| U5 | A value of `arb_idx` that the RTL cannot present with one active instance | free checker-side input; assumption switch `A_ARB` of `INTERFACE_CHECKER.md` Section 1 belongs to the product machine. In the 68 RTL survey traces the index is 0 on every line (SETTLED Section 5). |
| U6 | Pin behaviour that no design reaches (a `genbits_valid` rise during a seed wait, a status change without an acknowledgement, ...) | free pins; `SCENARIO.md` X12 |
| U7 | `cfg.en_scb = 0`, coverage enabled | A13 |
| U8 | `gb_tag` not following the conventions of `INTERFACE.md` Section 5 (for example a tag 0..6 where no stream is defined) | the port takes the tag as written; the real data of such a line is a junk word, which the port also rejects (Section 11.2, column `unrealised`) |
| U9 | A trace in which the order of Section 2.3 matters on a simulator other than Verilator | `race` is a flag of the replay engine, not of the ports |
| U10 | Life-cycle debug enable and data values | data only |
| U11 | `arb_idx` 1 or 2 at a seed: the scoreboard is blinded for the rest of the trace and the run is accepted (Section 13 item 4). Visible as `chk_blocked` and `pending_eot`, not as a scenario flag | the product machine's switch `A_ARB` |
| U12 | `genbits_valid` high on the last-word line of a Generate | not flagged; the rising edge is missed as in the real monitor (SETTLED M4, M5) |

### 6.5 Outputs

| Output | Meaning |
|---|---|
| `chk_err` | Sticky. The real scoreboard has raised `uvm_fatal` (no `uvm_error` exists in the slice). Exact on the `eot` line; Section 2.4 before it. |
| `item_valid` | `csrng_monitor` wrote at least one item at the edge ending this line. |
| `n_items` | Items written. SV ports: as `n_compared` on the line of a fatal report. |
| `n_compared` | Status comparisons plus word comparisons executed, the failing one included (the replay's `n_compared`). SV ports: on the line of a fatal report the value is that of the canonical order (Section 2.3). |
| `n_words` | Word comparisons executed (a word whose data comparison fails counts once). |
| `n_ignored` | `n_items` minus status comparisons (the replay's `n_ignored`). |
| `chk_blocked`, `gen_open` | Scoreboard in the seed wait; monitor collecting. |
| `cfg_oob`, `scn_oob`, `bound_oob`, `hist_oob`, `tag_oob` | Sections 6.2, 6.3, 5.7. |
| `order_dep` | Sticky; not in `cfg_oob`. Section 2.5: the verdict is scheduling dependent from this line on. |
| `pending_eot` | On the `eot` line and after: no report, and the run is not complete: scoreboard in the seed wait, a collection open, an item not taken, a command with outstanding words, or the last command without an acknowledgement since its header was presented. On the real bench such a run ends in the test timeout (Section 13 item 3); `chk_err = 0 && pending_eot = 1` is **not** an acceptance. The last condition equals the replay's `seq_pending` (verified, Section 11.2). |
| `err_kind` | 1 status (`M scb`:643, `E scb`:629), 2 data (:678, :660), 3 FIPS flag (:680, :662), 4 arbiter index (:621, :609). |
| `err_line` | Line of the report (16 bits, `DEBUG`). |
| `exp_sts`, `sb_inst`, `sb_compl`, `hist_eq` | `cmd_sts[0]`, `cfg.status[0]`, `cfg.compliance[0]`, `eq`. |

`sva_err`, `seq_err`, `seq_pending` of `INTERFACE_CHECKER.md` Section 3 belong to layers L2 and
L3; they are not part of these ports.

## 7. Start-up state

### 7.1 Before line 0

| Step | Real bench | Source | State on line 0 |
|---|---|---|---|
| Build | `cmd_sts` = `CMD_STS_SUCCESS` for every instance | `M scb`:58; `E scb`:27 | `cmd_sts_q = 0` |
| Build | model state: `compliance`, `status`, `key`, `v`, `reseed_counter` are class members without initialiser: 0 | `M cfg`:82-85; `E cfg`:60-63 | `st_q = 0`, `rc_q = 0`, `compl_q = 0` |
| Run phase start | `collect_seeds` checks the HDL path once; `process_csrng_cmd_fifo` blocks in `get` | `M scb`:86-103,608,634; `E scb`:61-73,587,623 | queues empty, `s_wait_q = 0` |
| Reset asserted | `dv_base_scoreboard::monitor_reset` sets `cfg.under_reset` | `B/dv_lib/dv_base_scoreboard.sv`:32-36; `Be/dv_lib/dv_base_scoreboard.sv`:32 | |
| | `master`: `handle_disable()` (flush, uninstantiate, `cmd_sts = SUCCESS`) | `M scb`:88-93,121-136 | no change of the values above |
| Reset released | RAL reset; `under_reset = 0` | `B/dv_lib/dv_base_scoreboard.sv`:37-39,54-57 | mirrors at reset values |
| | monitors start: `@(posedge cfg.vif.rst_n)` | `M mon`:33; `M ppm`:23-24 | no collection open; no word in the fifo |
| | `earlgrey_1.0.0`: `handle_disable` sees the mirror of `CTRL.ENABLE` at its reset value (false) and clears the scoreboard once; then waits for true | `E scb`:76-101; SETTLED Section 4 last row | no change |
| `csrng_init` | writes `REGWEN`, `FIPS_FORCE`, `CTRL` (enable true), ...; the mirror follows in the address phase | `SCENARIO.md` Section 3.2; `M scb`:183-185, `E scb`:150-152 | static inputs |
| Line 0 | enable in effect, no command presented | `SCENARIO.md` Section 6.1 | |

Binding statement of SETTLED Section 4, reproduced by the ports: line 0 is reached with expected
status 0, model uninstantiated, seed queues empty, no Generate open, `gb_valid` history 0.

### 7.2 Executed start-up facts

| Fact | Evidence |
|---|---|
| The expected status of the first item is 0 | SETTLED `Q5_initial_status` (RESULTS:22, 967); `replay_diff` class `settle` |
| The model is uninstantiated with key 0 and V 0; a first Generate is processed against that state and sets the expected status 3 | SETTLED `Q6_generate_first` (RESULTS:25, 970); `replay_diff` `gen0_uninst_sets_3` |
| A seed handshake before the first command is queued and used by the first seeded command | SETTLED `Q10b_seed_before_command` (RESULTS:55, 1000); `replay_diff` `stale_seed_then_second_ins` |
| A pin event on line 0 is seen: a command word on line 0 produces an item on line 0; a seed handshake on line 0 is queued | `replay_diff` directed `command_on_line_0`, `seed_on_line_0` |

### 7.3 Differences from the PATTGEN start-up finding

`checker_models/pattgen/AUDIT_01.md` D1 was a pin edge on line 0 measured against a pre-trace
level. No such dependency exists here: the only edge detector (`genbits_valid`) is armed by a
command word and compares two trace lines (Section 2.1 item 3).

## 8. End of test

`csrng_scoreboard::check_phase` is `super.check_phase(phase)` followed by a TODO comment
(`M scb`:440-443, `E scb`:429-432). Verified by inspection in both versions; executed: the replay
engine calls it after the last line (`harness/replay_csrng/README.md` Section 2.3, last row) and
every trace with unprocessed items is accepted (SETTLED Section 7 item 3; RESULTS:59-60,
`S3_no_seed_blocks`, `n_ignored` = 1). `cip_base_scoreboard::check_phase` is stubbed in the
replay; its real body checks TL fifos and alert state, which v1 does not exercise. The ports raise
nothing at `eot`. Left unreported, by construction: items in the scoreboard fifo, an item held
in the seed wait, a Generate collection still open, queued seeds, command words in the monitor
fifo, a command without acknowledgement.

## 9. The four patches of the replay and what the ports model

The ports model the **original** source text. The replay runs the classes with four patches
(`harness/replay_csrng/README.md` Sections 3.1 to 3.4; the fifth entry there, the package shell, contains no checker code).

| Patch | Changed | Port models | Condition under which replay evidence transfers to the original |
|---|---|---|---|
| Patch 1 (README 3.1): type spelling in `push_pull_agent` (61 lines, type names) | no statement | the original | none (same specialisation in IEEE 1800) |
| Patch 2 (README 3.2): `csrng_if::wait_cmd_ack_or_rst_n` without `fork` | `fork { wait_cmd_ack(); do @(clk); while (rst_n === 1'b1); } join_any; disable fork` becomes `do @(mon_cb); while (!ack && rst_n === 1'b1)` | the original for `rst_n = 1`: return at the first clocking event after the call with the acknowledgement sampled (`M if`:68-71) | **Scenario bound: `rst_n` = 1 from line 0 to `eot`** (A9). With a reset the original returns at the first `clk` edge of either polarity with `rst_n !== 1` (`M if`:81), the patched task at the next rising edge; the ports model neither. |
| Patch 3 (README 3.3): `wait_es_item_or_disable`, output argument through a local | when `disabled` is copied to the caller (at return in both) | the original; in v1 the task returns `disabled = 0` or does not return | none in v1 (A10: the enable is constant, so the `disabled = 1` path is not taken after line 0) |
| Patch 4 (README 3.4): (`master`) `csrng_cmd_fifo[app].get` into a local handle | the handle is assigned to `cs_item[app]` in the same time step | the original | none |

Additional conditions of the replay evidence that are not patches: the order of Section 2.3 and
A17 are Verilator's; backdoor reads return the mirror; the timeouts are absent (A11); the
`cip_base_scoreboard` checks are stubbed (no TL traffic after start-up).

## 10. Checker behaviours that look like defects

Every entry is a **HYPOTHESIS** about the real regression bench: no oracle verdict exists for any
trace, and reachability by a design is shown only where a mutant is named. "Replay" columns cite
RESULTS rows (`master` line / `earlgrey_1.0.0` line of `validation/RESULTS.txt`). Status
vocabulary: *supported* (the replay shows the checker behaviour the hypothesis predicts),
*refuted*, *untested*.

### 10.1 Hypotheses of `harness/csrng/HYPOTHESES.md` after the replay validation

| ID | HYPOTHESIS (checker behaviour) | Status | Replay evidence | Port |
|---|---|---|---|---|
| H1 | Surplus generated words are not observed | supported | `surplus_word_copy`, `surplus_word_other`: 0 of 25 / 0 of 29 rejected (RESULTS:635-636 / 1628-1629) | reproduced (`replay_diff` same classes; `surplus_word`) |
| H2a | Acknowledgement two cycles wide accepted | supported | `ack_widened`: 32 of 32 / 34 of 34 accepted (RESULTS:640 / 1633) | reproduced |
| H2b | Duplicated acknowledgement accepted | supported | `ack_duplicated`: 32 / 34 accepted (RESULTS:639 / 1632) | reproduced |
| H2c | Missing acknowledgement not reported by L1 | supported | `ack_missing_last`: 34 / 34 accepted, all `seq_pending` (RESULTS:638 / 1631); `cmd_without_ack`: 28 / 29 accepted (RESULTS:650 / 1643) | reproduced |
| H2d | Acknowledgement of a Generate before the last transfer accepted | supported, with an RTL mutant | `m_ack_early`: 3 of 3 accepted, 8 compares (RESULTS:616-618); no `earlgrey_1.0.0` mutant | reproduced (`replay_diff` class `mutant_m_ack_early`) |
| H3a | Wrong status in one acknowledgement cycle only is invisible | supported | `sts_wrong_at_ack`: 32 / 34 accepted, all flagged by L3 (RESULTS:641 / 1634); status lag: `Q1_status_lag` (RESULTS:19-21 / 964-966) | reproduced |
| H3b | The status of the last command is never read | supported | follows from `Q1_status_lag` and `ack_missing_last`; `m_sts_wrong`/`e_sts_wrong` are caught at the *second* item (RESULTS:622-624 / 1615-1617) | reproduced |
| H3c | Non-zero status on a sampled non-acknowledgement line is rejected (false alarm, free-pin) | supported | `sts_outside_ack_sampled`: 29 of 29 / 32 of 32 rejected (RESULTS:643 / 1636); `sts_wrong_held`: 28 / 29 rejected (RESULTS:642 / 1635); `Q5_initial_status` | reproduced |
| H4 | Expected status wrong after the first error (off-regression) | supported for the cases run | OOG rows: `invalid_acmd` and `glen_0` (`master`) rejected at the last item with a stale expectation; `gen_before_ins`, `reseed_interval_1` rejected at once (RESULTS:610-615 / 1606-1611). The statement of H4 that `earlgrey_1.0.0` never sets an error for Reseed or Generate on an uninstantiated instance is **refuted** (Section 4.4). | reproduced (`replay_diff` class `oog`; directed `res_uninst_sets_3`, `gen0_uninst_sets_3`, `upd_uninst_sets_3`, `gen0_inst_then_gen_sts*`, `reseed_interval_1_*`) |
| H5a | Data change between the rising edge and the handshake accepted by L1 | supported | `data_change_late`: 25 / 29 accepted, all flagged by the L2 equivalent (RESULTS:645 / 1638) | reproduced |
| H5b | `genbits_valid` withdrawn before `genbits_ready` accepted by L1 | untested | no perturbation class withdraws valid | reproduced by construction (`gb_ready` is not an input of any state); `xcheck` random traces |
| H6 | FIPS flag change while a word waits accepted by all layers | supported | `fips_change_late`: 25 / 29 accepted, none flagged (RESULTS:647 / 1640) | reproduced |
| H7 | Nothing is checked at the end of the test | supported | `S3_no_seed_blocks` (RESULTS:58-60 / 1003-1005); `ack_missing_last`; `check_phase` body | reproduced (`gen_incomplete_at_eot`) |
| H8 | Two words without a low cycle count as one (false alarm, free-pin) | supported | `V4_no_low_line_between_words`: rejected at :678 / :660, missing word (RESULTS:46-48 / 991-993). RTL reachability: not shown; in the RTL survey `genbits_valid` is low on the line after every handshake (0 of 274 / 0 of 396 words, `rtl_harness/csrng/README.md` Section 6) | reproduced (class `settle`) |
| H9 | A wrong arbiter index blinds the checker; index 3 is fatal | supported for the replay stub | `Q9_arb_next_line`: accepted with `n_compared` = 1, `n_ignored` = 1 (RESULTS:61-63 / 1006-1008). Index 3: `replay_diff` `order_arb3_*`, `seed_on_last_line_arb3`. RTL reachability: untested (index 0 on every RTL line) | reproduced (`arb_2_blinds`) |
| H10 | Seeds are matched by queue order | supported | `Q10b_seed_before_command` (RESULTS:55-57 / 1000-1002); `replay_diff` `spurious_seed_unused` (accepted), `spurious_seed_used_by_reseed` (rejected at the data comparison of a later Generate) | reproduced |
| C1 | Expected FIPS flag follows the seed of the last Instantiate **or Reseed** | supported: scoreboard and unmodified RTL agree | not decided by RESULTS (the stored `dir_flags` traces reseed with FIPS bit 0, RESULTS:93-94 / 1038-1039). Decided here: RTL trace `rtlnew_c1_det_ins_seeded_res` (`replay_diff.py::collect`: Instantiate with `flag0` true, Generate, seeded Reseed with FIPS bit 1, Generate 2, Uninstantiate; `FIPS_FORCE` off): the RTL of both versions drives `genbits_fips` = 0, 1, 1 on the three transferred words, and the real scoreboard accepts the trace (class `rtl`). A literal reading of the sentence quoted in `HYPOTHESES.md` C1 ("non-FIPS compliant until it is re-instantiated") expects 0, 0, 0: calibration item for the oracle, not a checker defect | reproduced (`c1_det_ins_seeded_res`) |

### 10.2 Additional hypotheses from this port

| ID | **HYPOTHESIS** | Citations | Evidence | Deciding test |
|---|---|---|---|---|
| D1 | The scoreboard re-keys its model on every Instantiate, also when the instance is instantiated. After a second Instantiate that the design answers with `INVALID_CMD_SEQ` the model state differs from the design's unless the second Instantiate repeats the first on a fresh instance. Direction: false alarm; reach: off-regression (`scn_oob[0]`). | `M scb`:504-511; `E scb`:494-501 | executed: `second_ins_other_data` (rejected), `second_ins_identical` (accepted) on the real classes with reference-history data; RTL: `oog second_ins` rejected earlier, at the status (RESULTS:611) | RTL trace of Instantiate, Instantiate with other data, Generate with a held status |
| D2 | `acmd` is truncated to 3 bits by the monitor: a header with bit 3 set is processed as the command of its low bits. Direction: false alarm or escape depending on the design's answer; reach: off-regression. | `M mon`:66; `M pkg`:29,79-86; `E mon`:67; `E pkg`:47-56 | executed: `acmd_b_is_generate`, `acmd_9_is_instantiate` | RTL simulation with header nibble 9 and 0xB; a second simulator for the cast |
| D3 | A blocked seed wait ends in `uvm_fatal` after 1 s of simulated time; in `earlgrey_1.0.0` a test in which CSRNG stays enabled for 1 s of simulated time ends in `uvm_fatal` of `csr_spinwait` in `handle_disable`. The blinding of H9 and H7 is therefore bounded in time, and `earlgrey_1.0.0` has a test-length limit unrelated to the design. | `M scb`:142-159; `E scb`:79-82,109-123; `B/dv_utils/dv_macros.svh`:412-426; `B/csr_utils/csr_utils_pkg.sv`:617-623 | inspection only; the replay stub has no timeout | replay with the original `csr_utils_pkg` and a trace longer than 1 s of simulated time |
| D4 | When the acknowledgement and the `glen`-th rising edge of `genbits_valid` fall in one cycle, two processes of the monitor's `fork ... join_any` wake in the same time step; the source does not order them. If the acknowledgement branch runs first the item is written with `glen - 1` words and the scoreboard reports a data mismatch. Direction: false alarm, simulator dependent. | `M mon`:76-93; `E mon`:81-94; `M if`:68-71 | Verilator: word captured first (SETTLED M11) | the same trace on an event-driven simulator |
| D5 | `cfg.reseed_counter` is incremented for a Generate on an uninstantiated instance (both versions) and for `glen` = 0 (`earlgrey_1.0.0`); `master` skips the increment for `glen` = 0 only when instantiated. The expected status `RESEED_CNT_EXCEEDED` then depends on commands the documentation gives an error status. Reach: off-regression (`scn_oob[2]`). | `M scb`:563-571,597; `E scb`:546-549,576 | port and replay agree on the traces run (class `ideal_oog`, `mutated_oog` with `reseed_interval` 0..3) | RTL traces with `RESEED_INTERVAL` 1 to 3 and erroneous Generates |
| D6 | With `RESEED_INTERVAL` reached the scoreboard still generates predictions and compares `glen` words, while the RTL delivers none. The item is written at the acknowledgement with the new status, so the status comparison fails first. | `M scb`:569-598,677-680; `E scb`:547-577 | executed: RESULTS:613 / 1609; `reseed_interval_1_no_word`, `reseed_interval_1_word` | none needed for the checker; an oracle verdict for the classification |
| D7 | The expected status is never returned to `SUCCESS` except by a disable or a reset: after any erroneous command every later item of a conformant design fails or passes by the two cancelling lags only. | `M scb`:134,469,505,531,564-570,702; `E scb`:96,459,495,548,702 | executed: RESULTS:614-615; directed `res_uninst_sets_3`, `upd_uninst_sets_3` | covered by H4 |
| D8 | Seeds attributed to instance 1 or 2 while only instance 0 is active are never consumed and never reported. | `M scb`:618-619; `E scb`:598-607 | executed: `arb_2_blinds`, SETTLED `Q9_arb_next_line` | RTL reachability of a non-zero index |

### 10.3 Statements of the interface documents corrected by this work

| Document | Statement | Correction |
|---|---|---|
| `INTERFACE_CHECKER.md` Section 2, version table | `earlgrey_1.0.0`: Reseed / Generate on an uninstantiated instance has no status effect | Both set status 3 (Section 4.4); executed |
| `INTERFACE_CHECKER.md` Section 4 item 3 | `hist_ok := 1` after Uninstantiate; a second Instantiate sets `hist_ok := 0` | The state comparison is recomputed at every Instantiate; a second Instantiate with the reference's material on a fresh reference keeps the states equal (Section 5.3); executed |
| `SCENARIO.md` Section 6.3, `scn_oob[0]` | `acmd` outside 1..5 | The flag uses the 4-bit field; the checker uses 3 bits (Section 5.6) |

## 11. Evidence by execution

### 11.0 Rerun after `AUDIT_01.md` (revision 2; authoritative)

Same commands as Sections 11.1 and 11.2, on the revised ports, with the replay engine as
corrected by its owner (liveness twin with 3-bit `acmd`). Outputs: `xcheck/results/xcheck.txt`,
`replay_diff_master.txt`, `replay_diff_eg.txt` (these files now hold the rerun). The tables of
Sections 11.1 and 11.2 are those of revision 1 and are kept for the record; the figures below
replace them.

| Check | Result |
|---|---|
| Yosys 0.71, both ports | 0 warnings, 0 latches, 0 problems |
| SV against Python, every line, 21 outputs (now with `tag_oob`, `order_dep`, `pending_eot`) | 21,100 traces per version; 126,600 of 126,600 runs agree; 3,624,390 lines |
| SV order against exact order at `eot` (verdict, report line, `scn_oob`, `bound_oob`, `hist_oob`, `order_dep`, `pending_eot`; every output without a fatal report) | 111,290 agree, 0 differ; 532 runs with order-dependent counters at a fatal report |
| Bit mode against term mode without `hist_oob` | 0 Generates differ |

| `replay_diff` | `master` | `earlgrey_1.0.0` |
|---|---|---|
| Traces (class `scb_data` included) | 1,820 | 1,905 |
| Replay ACCEPT / REJECT / `INVALID` | 1,126 / 692 / 2 | 1,160 / 744 / 1 |
| P1 (SV semantics) unflagged: agree / differ | 1,558 / **0** | 1,689 / **0** |
| P1 flagged: B2 `glen` > 7 / B4 `hist_oob` / B5 `tag_oob` | 186 / 2 / 39 | 131 / 4 / 42 |
| Flagged P1 runs that differ from the replay | 159 | 115 |
| P4 (wide tags, term mode): agree / differ | 1,782 / **0** | 1,864 / **0** |
| P0 (tags as written) unflagged: agree / differ | 610 / 0 | 606 / 0 |
| `scn_oob` / `seq_pending` different from `replay.py` | 0 / 0 | 0 / 0 |
| Runs with `order_dep` / with `pending_eot` (P4) | 5 / 195 | 5 / 191 |
| Class `scb_data`: runs / flagged comparison passes on the real classes / still fails | 38 / 36 / 0 | 41 / 40 / 0 |

1. `tag_oob` runs agree with the replay of the canonical concretisation (they are part of the
   P4 agreement). Class `scb_data` replays the same pins with the scoreboard's prediction on the
   flagged word: in every run with a replay verdict the real comparison that the port flagged
   passes (76 of 76). This is D1 and its class, reproduced: `d1_seed_before_header` is REJECT
   with canonical data and ACCEPT with the scoreboard's block, both versions.
2. `INVALID` runs, all in class `scb_data` (no replay verdict; excluded and counted): `master`
   `queued_gen_does_not_see_same_line_ack`, `random_112`; `earlgrey_1.0.0`
   `queued_gen_does_not_see_same_line_ack`. Cause: Section 2.5 item 5 (`order_dep`): the original
   monitor writes the queued Generate's item on the closing line with no word; the replay's
   liveness twin prescribes it later. The item the original monitor wrote equals the port's.
   The two false `INVALID` runs of revision 1 (header nibble 0xB) have a verdict now and agree.
3. Disagreements outside flagged runs: **none**. History of this revision: the first rerun had
   three disagreeing traces (item count only, verdict and `n_compared` equal), all in the
   situation of Section 2.5 item 5 with a fatal report on the first item: the port wrote the
   queued Generate's item before the scoreboard's report; the original writes it after. The
   port was wrong; the exact order was corrected and the run repeated.
4. One author's two ports agreeing cannot detect a shared misreading; D1 was such a case for
   the abstraction and was found by the audit, not by these checks.

### 11.1 SV ports against the Python port

Command: `python3 checker_models/csrng/xcheck/xcheck.py --n 2100 --seed 1 --sim iverilog`
(Icarus Verilog 12). Output: `xcheck/results/xcheck.txt`. Second simulator:
`... --n 150 --seed 2 --sim verilator` (Verilator 5.050): 1,594 traces, 9,564 of 9,564 runs
agree on 268,620 lines (output not stored).

1. Stimulus: 21,094 traces (per version of the generator: 47 directed, 2,100 each of ideal
   in-grammar, ideal out-of-grammar, mutants of both, random columns). Every trace runs through
   the three SV instances of **each** version (bounds `NC`/`GL`/`NS` = 6/4/3, 3/2/1, 9/7/4 with
   `DEBUG = 0`) and through the Python port with the same version and bounds in `defer` mode:
   21,094 traces per version, 126,564 runs.
2. Compared on every line of every run (3,623,610 lines): all 18 outputs of Section 6.5. After
   the first line with `bound_oob`: `cfg_oob`, `bound_oob`, `scn_oob` only.

| Quantity | Result |
|---|---|
| Runs in which every compared line agrees | 126,564 of 126,564 (`master` 63,282, `earlgrey_1.0.0` 63,282) |
| Verdicts, default bounds (`master` instance 0): accept / reject | ideal 4,200 / 0; ideal out-of-grammar 1,802 / 2,398; mutants 2,970 / 1,230; mutants out-of-grammar 1,824 / 2,376; random 2,043 / 2,157; directed 36 / 58 |
| Comparisons executed by the port, default bounds, `master` | 58,341 (20,852 on ideal traces) |
| Runs that raise `bound_oob` (default / small / large bounds, `master`) | 966 / 6,440 / 212 |
| SV order against exact order at `eot` (Python, runs without `bound_oob`): verdict, report line, flags; and every output when there is no fatal report | 111,254 agree, 0 differ |
| of these, runs ending in a fatal report whose counters, kind or debug state depend on the order inside the line (Section 2.3) | 508 |
| Generates on which bit mode and term mode differ without `hist_oob` | 0 (with `hist_oob`: 12) |

**Limit of this check.** Both ports were written by one author from one reading of the UVM
sources. Agreement shows that the SV state machine equals the Python queues and that the
deferral of Section 2.4 is harmless; it cannot detect a misreading that the two ports share.
The evidence against a shared misreading is Section 11.2.

### 11.2 Python port against the original classes

Command: `python3 checker_models/csrng/xcheck/replay_diff.py --n-rtl 40 --n-rand 200 --seed 1
--jobs 2` (system `python3`; replay binaries `build/csrng_replay_{master,eg}`, RTL binaries
`build/csrng_rtl_{master,eg}`). Outputs: `xcheck/results/replay_diff_master.txt`,
`replay_diff_eg.txt`. Exit status 0.

1. Traces: 1,777 (`master`) and 1,859 (`earlgrey_1.0.0`). Real RTL: the 34 stored grammar
   traces, 40 new grammar runs and the C1 run (class `rtl`), the six out-of-grammar streams
   (`oog`), the mutant traces. Every perturbation class of `tracegen.PERTURB` on every RTL trace
   to which it applies. The stored `settle` traces. 47 directed, 200 ideal, 200 mutated and 200
   random tag-level traces.
2. Mapping. A concrete trace is replayed as it is and the port reads `replay.label(trace)`. A
   tag-level trace is replayed as `replay.concretise(trace)`; the port reads the tags as written
   (P0) and `label(concretise(trace))` (P1 to P4). In 211 / 213 tag-level traces the two differ
   (a tag 0..6 where no stream is defined): the port's result is the same for both readings.
3. Port runs: P1 canonical tags, bit mode (the SV semantics; `glen` bound 7); P2 canonical tags,
   term mode; P3 wide tags (block index 0..31 from the real model), bit mode; P4 wide tags, term
   mode. Requests with `glen` > 7 are outside the canonical tag range (`INTERFACE.md` Section 5
   item 5): P1 flags them (B2) and P3/P4 decide them.
4. Compared with the replay: verdict, item count, `n_compared`, line of the first report; also
   `n_status_compared`, `n_words_compared`, every item (line, `acmd`, status, words), the
   original-source line of the report, and `scn_oob`.

| Quantity | `master` | `earlgrey_1.0.0` |
|---|---|---|
| Traces | 1,777 | 1,859 |
| `INVALID` replay runs (excluded) | 2 | 0 |
| Replay verdicts ACCEPT / REJECT | 1,107 / 668 | 1,142 / 717 |
| P1 unflagged: agree / differ | 1,587 / **0** | 1,724 / **0** |
| P1 flagged (`cfg_oob`): B2 (`glen` > 7) / B4 (`hist_oob`) | 186 / 2 | 131 / 4 |
| P3 (wide tags, bit mode) unflagged: agree / differ; flagged (`hist_oob`) | 1,773 / 0; 2 | 1,855 / 0; 4 |
| P4 (wide tags, term mode): agree / differ | 1,775 / **0** | 1,859 / **0** |
| P2 (canonical tags, term mode, without B2): agree / differ | 1,589 / 0 | 1,728 / 0 |
| P0 (tags as written), unflagged: agree / differ | 638 / 0 | 639 / 0 |
| `scn_oob` different from `replay.py::scn_oob` | 0 | 0 |
| Generates on which bit mode and term mode differ without `hist_oob` | 0 | 0 |
| Traces with the replay flag `race` | 51 | 46 |

Per class (runs / replay accept / replay reject; P1 flagged; P1 unflagged agree / differ; P4
agree / differ):

| Class | `master` runs | flagged | P1 | P4 | `earlgrey_1.0.0` runs | flagged | P1 | P4 |
|---|---|---|---|---|---|---|---|---|
| `rtl` | 75 / 75 / 0 | 11 | 64 / 0 | 75 / 0 | 75 / 75 / 0 | 8 | 67 / 0 | 75 / 0 |
| `oog` | 6 / 0 / 6 | 0 | 6 / 0 | 6 / 0 | 6 / 2 / 4 | 0 | 6 / 0 | 6 / 0 |
| `mutant_m_ack_early` | 3 / 3 / 0 | 0 | 3 / 0 | 3 / 0 | n/a |  |  |  |
| `mutant_m_gen_short` | 3 / 0 / 3 | 0 | 3 / 0 | 3 / 0 | n/a |  |  |  |
| `mutant_m_sts_wrong` | 3 / 0 / 3 | 0 | 3 / 0 | 3 / 0 | n/a |  |  |  |
| `mutant_e_fips_inv` | n/a |  |  |  | 3 / 0 / 3 | 0 | 3 / 0 | 3 / 0 |
| `mutant_e_sts_wrong` | n/a |  |  |  | 3 / 0 / 3 | 0 | 3 / 0 | 3 / 0 |
| `settle` | 20 / 9 / 11 | 0 | 20 / 0 | 20 / 0 | 20 / 9 / 11 | 0 | 20 / 0 | 20 / 0 |
| `bit_flip` | 53 / 0 / 53 | 11 | 42 / 0 | 53 / 0 | 58 / 0 / 58 | 8 | 50 / 0 | 58 / 0 |
| `surplus_word_copy` | 53 / 53 / 0 | 11 | 42 / 0 | 53 / 0 | 58 / 58 / 0 | 8 | 50 / 0 | 58 / 0 |
| `surplus_word_other` | 53 / 53 / 0 | 11 | 42 / 0 | 53 / 0 | 58 / 58 / 0 | 8 | 50 / 0 | 58 / 0 |
| `word_missing` | 49 / 0 / 49 | 6 | 43 / 0 | 49 / 0 | 55 / 0 / 55 | 3 | 52 / 0 | 55 / 0 |
| `ack_missing_last` | 75 / 75 / 0 | 11 | 64 / 0 | 75 / 0 | 75 / 75 / 0 | 8 | 67 / 0 | 75 / 0 |
| `ack_duplicated` | 67 / 67 / 0 | 11 | 56 / 0 | 67 / 0 | 71 / 71 / 0 | 8 | 63 / 0 | 71 / 0 |
| `ack_widened` | 67 / 67 / 0 | 11 | 56 / 0 | 67 / 0 | 71 / 71 / 0 | 8 | 63 / 0 | 71 / 0 |
| `sts_wrong_at_ack` | 67 / 67 / 0 | 11 | 56 / 0 | 67 / 0 | 71 / 71 / 0 | 8 | 63 / 0 | 71 / 0 |
| `sts_wrong_held` | 56 / 0 / 56 | 11 | 45 / 0 | 56 / 0 | 62 / 0 / 62 | 7 | 55 / 0 | 62 / 0 |
| `sts_outside_ack_sampled` | 60 / 0 / 60 | 9 | 51 / 0 | 60 / 0 | 69 / 0 / 69 | 3 | 66 / 0 | 69 / 0 |
| `sts_outside_ack_unsampled` | 75 / 75 / 0 | 11 | 64 / 0 | 75 / 0 | 75 / 75 / 0 | 8 | 67 / 0 | 75 / 0 |
| `data_change_late` | 53 / 53 / 0 | 11 | 42 / 0 | 53 / 0 | 58 / 58 / 0 | 8 | 50 / 0 | 58 / 0 |
| `data_change_early` | 53 / 0 / 53 | 4 | 49 / 0 | 53 / 0 | 58 / 0 / 58 | 3 | 55 / 0 | 58 / 0 |
| `fips_change_late` | 53 / 53 / 0 | 11 | 42 / 0 | 53 / 0 | 58 / 58 / 0 | 8 | 50 / 0 | 58 / 0 |
| `fips_change_early` | 53 / 0 / 53 | 4 | 49 / 0 | 53 / 0 | 58 / 0 / 58 | 3 | 55 / 0 | 58 / 0 |
| `fips_wrong` | 53 / 0 / 53 | 11 | 42 / 0 | 53 / 0 | 58 / 0 / 58 | 8 | 50 / 0 | 58 / 0 |
| `cmd_without_ack` | 56 / 56 / 0 | 11 | 45 / 0 | 56 / 0 | 62 / 62 / 0 | 8 | 54 / 0 | 62 / 0 |
| `cmds_swapped` | 24 / 4 / 20 | 4 | 20 / 0 | 24 / 0 | 30 / 4 / 26 | 4 | 26 / 0 | 30 / 0 |
| `directed` | 47 / 19 / 28 | 2 | 45 / 0 | 47 / 0 | 47 / 19 / 28 | 2 | 45 / 0 | 47 / 0 |
| `ideal` | 134 / 134 / 0 | 0 | 134 / 0 | 134 / 0 | 134 / 134 / 0 | 0 | 134 / 0 | 134 / 0 |
| `ideal_oog` | 66 / 25 / 41 | 1 | 65 / 0 | 66 / 0 | 66 / 27 / 39 | 1 | 65 / 0 | 66 / 0 |
| `mutated` | 134 / 100 / 34 | 0 | 134 / 0 | 134 / 0 | 134 / 95 / 39 | 1 | 133 / 0 | 134 / 0 |
| `mutated_oog` | 66 / 28 / 38 | 2 | 64 / 0 | 66 / 0 | 66 / 25 / 41 | 3 | 63 / 0 | 66 / 0 |
| `random` | 200 / 91 / 107 (2 INVALID) | 2 | 196 / 0 | 198 / 0 | 200 / 95 / 105 | 1 | 199 / 0 | 200 / 0 |
| `TOTAL` | 1777 / 1107 / 668 (2 INVALID) | 188 | 1587 / 0 | 1775 / 0 | 1859 / 1142 / 717 | 135 | 1724 / 0 | 1859 / 0 |

Flagged runs.

1. B2: 186 / 131 runs contain a Generate with `glen` > 7; in 158 / 114 of them P1 differs from
   the replay, as expected (word 7 carries tag 7). All of them agree under P3 and P4.
2. B4: 2 / 4 runs raise `hist_oob`. One of them per version differs from the replay under P1
   and P3: `directed hist_oob_states_meet` (real verdict ACCEPT, bit mode REJECT; Section 5.4).
   It agrees under P2 and P4.

`INVALID` runs (no replay verdict; excluded and counted).

| Run | Reason given by the replay | Cause | Port against the items the real monitor wrote |
|---|---|---|---|
| `master` `random_91` | liveness: `csrng_monitor` wrote 1 item, `monitor_twin` prescribes 2 | header nibble 0xB with `glen` 3: the original monitor opens a collection (3-bit `acmd`), `monitor_twin` reads 4 bits (Section 5.6) | equal (1 item) |
| `master` `random_105` | liveness: 0 items, `monitor_twin` prescribes 1 | same | equal (0 items) |

Disagreements outside flagged runs: **none**. History: the first complete run (1,598 / 1,680
traces) had four disagreeing traces (`master` `random_18`, `random_56`, `random_134`; `earlgrey_1.0.0`
`random_3`), all with equal verdict, report line and `n_compared` and an item count higher by one in
the port. Each was traced to the source: a Generate closed by the acknowledgement
(`M mon`:84-93) on a line that also carries a command word (`M ppm`:59-60, `M mon`:63); under
Verilator the scoreboard's fatal report (`M scb`:643 or :678) precedes the decoding of that
word. The port was wrong (it used one fixed order for all cases); the order of Section 2.3 was
then settled with the `order_*` traces and the run repeated.

What this evidence does not show: behaviour on a simulator other than Verilator 5.050; the
original classes without the four patches; data values (Section 5.5); traces longer than those
run (at most 3,165 lines, 24 words per request, 13 data words).

### 11.3 Formal smoke test

`xcheck/formal_smoke.sv` instantiates a port with free pins and asserts that no in-grammar trace
is accepted with three items and two word comparisons. SymbiYosys (`mode bmc`, `abc bmc3`,
depth 30): the assertion fails in frame 6 after 0.9 s for both versions, i.e. such a trace
exists and the SAT engine finds it. With `smtbmc z3` the same search as a cover statement did
not pass step 4 in 3 minutes on the reference workstation. This is a usability check of the
ports, not a result (open question O8).

## 12. Open questions that need execution

| # | Question | Deciding test |
|---|---|---|
| O1 | Q9 on an event-driven simulator: which value does `uvm_hdl_read` return in the time step of the entropy item? | The scoreboard on a commercial simulator with an RTL whose arbiter index changes at the seed edge |
| O2 | The order of Section 2.3 and A17 on another simulator | `order_*`, `V5_ack_with_last_rise` traces on a second simulator |
| O3 | D3: the two 1 s timeouts | Replay with the original `csr_utils_pkg` |
| O4 | Reachability by the unmodified RTL of every free-pin trace class (non-zero arbiter index, two words without a low cycle, status changes outside acknowledgements) | RTL simulation; `SCENARIO.md` Section 9 |
| O5 | The `earlgrey_1.0.0` RTL after an erroneous command (two OOG runs end with a command outstanding, `harness/replay_csrng/README.md` Section 10 item 9) | RTL debug |
| O6 | Behaviour with a reset or disable after line 0 (replay patch 2 is not equivalent there) | v2 replay engine |
| O7 | X/Z dependence of any verdict | 4-state simulator |
| O8 | The SV ports in a product machine at the reference bounds (`SCENARIO.md` Section 6.4): run time and depth. Section 11.3: a witness in 0.9 s with `abc bmc3`; `smtbmc z3` is slow on free pins | first product machine |
| O10 | Whether the SV ports should reproduce the Verilator order of Section 2.3 for the counters on the line of a fatal report (three scoreboard passes per line instead of two) | decision of the lead; the verdict does not depend on it |
| O9 | An independent audit of these ports (`AGENTS.md` Section 3.4 rule 1) | `AUDIT_01.md` by an examiner who did not write them |

## 13. Findings of `AUDIT_01.md` recorded here

| # | Finding | Source | Consequence for the ports |
|---|---|---|---|
| 1 | The acknowledgement missed on the last-word line (SETTLED M10) is the behaviour of the **original** code, not of replay patch 2: a UVM-free miniature executing the unpatched text of `wait_cmd_ack_or_rst_n` and of the monitor's fork gave the same events as the patched text, 0 mismatches in 10,168 compared events, both versions | `harness/replay_csrng/AUDIT_01.md` Section 3.3.3 (executed by the examiner; secondhand here) | The accepted perturbation classes that rest on it (acknowledgement missing, duplicated, widened, early; status wrong at the acknowledgement only; Section 10.1 H2, H3) are properties of the real checker. The ports keep rule I6: `rsp_ack` is read only on lines after the collection starts |
| 2 | Replay patch 2 is behaviour preserving only while `rst_n` = 1 | same, Sections 3.3.1, 3.3.4; Section 9 here | Scenario bound: no reset after line 0 (A9). The ports model no reset |
| 3 | An accepted run with a pending command is not an acceptance: the test timeout is 200 ms (`B/dv_lib/dv_base_test.sv`:15,117-118) and precedes both 1 s timeouts (A11). Affected: `ack_missing_last`, the two accepted `earlgrey_1.0.0` out-of-grammar streams, every run with a blocked seed wait and no acknowledgement | `AUDIT_01.md` Section 7.3 (C3) | Output `pending_eot` (Section 6.5). A product machine counts "checker passed" only with `!chk_err && !pending_eot` |
| 4 | A wrong arbiter index of 1 or 2 blinds the scoreboard (accepted, one comparison); 3 is fatal; a wrong value on the seed line only has no effect | `AUDIT_01.md` Section 3 rows 15a to 15c | Reproduced before the audit (`arb_2_blinds`, `order_arb3_*`); U11 |
| 5 | D1: port rejects a concrete stimulus the real classes accept, unflagged | `AUDIT_01.md` Section 5.2 (C1) | Section 5.7: `tag_oob` |
| 6 | Order independence fails for one coincidence | `AUDIT_01.md` Section 6.2 (C2, C5) | Section 2.5: `order_dep`; Section 2.3 and the SV header reworded |
| 7 | Legal RTL traces with `glen` > 7 are flagged | `AUDIT_01.md` Section 4.4 (C4) | Scope limit stated at the head of this file and in the SV headers |
| 8 | Header nibble 0xB: the replay's `INVALID` is false (the liveness twin reads 4 bits) | `harness/replay_csrng/AUDIT_01.md` R1 | Section 5.6; Section 11.2 states whether the correction had landed at the rerun |

## 14. Not modelled

1. Layers L2 (interface assertions) and L3 (sequence self-check, test timeout).
2. Coverage sampling (`cov_vif`, `cfg.en_cov`).
3. The software instance, hardware instance 1, TL accesses, interrupts, alerts, the
   internal-state comparison of `csrng_env_cfg` (`M cfg`:309-373), the AES-halt agent
   (`earlgrey_1.0.0`).
4. Device-mode code of the agents (`M mon`:110-161).
5. The AES model and the CTR_DRBG arithmetic.
