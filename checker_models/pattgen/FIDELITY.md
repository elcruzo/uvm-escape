# PATTGEN checker ports: fidelity notes

Date: 2026-11-23. Status: ports written and cross-checked against each other. No statement in
this file has been replayed through the real UVM classes. Under `AGENTS.md` Section 3.1 every
verdict of these ports is a *candidate* until replay.

## 1. Scope, files and sources

### 1.1 Files

| File | Content |
|---|---|
| `pattgen_checker_master.sv` | Synthesizable port, master version. Yosys 0.71 `read_verilog -sv -formal; prep -top pattgen_checker_master; check -assert`: 0 problems, no latch, 27 `$dff`, one `$mul` (debug only). |
| `pattgen_checker_eg.sv` | Synthesizable port, earlgrey_1.0.0 version. Same state machine, its own citations (Section 4.3). Same Yosys result. |
| `pattgen_checker_model.py` | Python port of both versions, standard library only. `run(version, trace_or_path) -> (rejected, items, log)`. |
| `xcheck/xcheck.py`, `xcheck/xcheck_tb.sv` | Cross-check of the SV ports against the Python port (Section 10). |
| `xcheck/scenarios.py` | Sixteen directed traces with hand-predicted verdicts (Section 8.3). |

### 1.2 Sources and citation prefixes

| Prefix | File (master: `artifacts/opentitan_pattgen/master/`, earlgrey: `.../earlgrey_1.0.0/`) |
|---|---|
| `M` | `pattgen_agent/pattgen_monitor.sv`. The two versions differ in one comment word (`diff`: line 121). Line numbers are valid for both. |
| `I` | `pattgen_agent/pattgen_item.sv` (identical in both versions). |
| `A` | `pattgen_agent/pattgen_agent_cfg.sv` (identical). |
| `C` | `dv/env/pattgen_channel_cfg.sv` (identical). |
| `S` / `eS` | `dv/env/pattgen_scoreboard.sv`, master / earlgrey. |
| `V` / `eV` | `dv/env/seq_lib/pattgen_base_vseq.sv`, master / earlgrey. |
| `T` | `dv/tb.sv` (identical in both versions: `cmp` reports no difference). |
| `B/` | `third_party/opentitan/hw/dv/sv/` at d19cc6e4 (master). |
| `eB/` | the same path at 5f6c2406, read with `git -C third_party/opentitan show 5f6c2406...:<path>`. |

Nothing under `spec_pattgen/` was read. `harness/replay_pattgen/` was not used; one `grep -c`
for `has_prediction` was run on its generated RAL package (Section 8.2, H14).

### 1.3 Evidence labels

1. A statement with a `file:line` citation is *verified by inspection*.
2. A statement about the agreement of the two ports is *verified* by the command in Section 10.
3. Every statement about what the real checker accepts or rejects is a **HYPOTHESIS** until
   replay. Sections 8 and 9 list them.

## 2. Sampling convention

1. Trace line *i* holds the signal values during core-clock cycle *i*; the ports read line *i* at
   the rising edge that ends cycle *i* (`harness/pattgen/INTERFACE.md` Section 3).
2. The monitor has no clocking block (`pattgen_if.sv`:8-13). It waits on
   `@(posedge/negedge cfg.vif.pcl_tx[channel])` (`M`:172-178). The ports define a `pcl` edge *on
   line i* as `pcl[i-1] != pcl[i]`, in the direction selected by `cfg.polarity`.
3. No edge is detected on the first line after reset release. The monitor thread starts at
   `wait(cfg.vif.rst_ni)` (`M`:26) in the time step of the release; an edge in that time step is
   Question Q3.
4. The trace line read by `bit_o = cfg.vif.pda_tx[channel]` (`M`:132) at an edge on line *i* is
   not determinable by reading (Question Q1). Parameter `PDA_PREV` (Python `pda_prev`) selects
   line *i* (0, default) or line *i-1* (1).
5. The order, inside one time step, of the monitor's edge processing and of the sequence-side
   assignments to the agent cfg is not determinable by reading (Question Q2). Parameter
   `SEQ_FIRST` (Python `seq_first`) selects pin edge first (0, default) or sequence side first (1).
6. All SV outputs are combinational values *after processing the current step*. `chk_err` rises
   in the step in which the `uvm_error` would be raised. Analysis port, FIFO and `compare_trans`
   run in zero time, so a compare occurs in the step in which the later of its two operands
   appears.
7. After the step with `eot = 1` the ports are frozen.
8. `rst_n = 0` puts the ports into the time-0 state of Section 7. A reset in the middle of a
   trace is outside the scenario (Section 5, A9).

## 3. Inputs: which checker state depends on which

The common port list of `INTERFACE.md` has no column for what the testbench does. The monitor's
configuration and the scoreboard's model are driven by the test sequence and by TL-UL
observations, so each relevant action is an explicit input, as `INTERFACE_CHECKER.md` requires.

### 3.1 Inputs that the checker does not read

| Input | Reason | Citation |
|---|---|---|
| `prediv` | The only period check, `mon_pcl`, waits on `cfg.chk_prediv`; no file under `dv/` or `pattgen_agent/` of either version assigns `chk_prediv` or `cfg.div` (`grep -rn "chk_prediv\|\.div\b"`). | `M`:150-168, `A`:18,22 |
| `inact_pcl`, `inact_pda` | No reference to the inactive level exists in monitor or scoreboard. | `C`:21-25 |
| `enable` | The scoreboard uses the TL write (`en_tl`, `dis_tl`); the monitor has no enable input. | `S`:145-166 |
| `intr_done` | The scoreboard uses the value of `INTR_STATE` read over TL (`done_seen`). `intr_exp` is written and never compared. | `S`:18,169,186,204-211 |

### 3.2 Checker-side inputs

| Input | Kind | Original action | Citation (master / earlgrey) | Checker state that depends on it |
|---|---|---|---|---|
| `done_seen` | pulse | D-channel item of an `INTR_STATE` read with `done_ch0 = 1` reaches the scoreboard; `csr_rd` returns and the sequence sets `cfg.channel_done` | `S`:197-211, `V`:269,303 / `eS`:155-169, `eV`:192,222 | scoreboard `stop`, creation of the expected item, `start`/`stop` clear; monitor `cfg.channel_done` (publish gate) |
| `eot` | pulse | `check_phase` | `S`:73-79 / `eS`:246-252 | the two end-of-test errors |
| `en_tl` | pulse | A-channel item of a `CTRL` write with `enable_ch0 = 1` reaches the scoreboard | `S`:109-111,145-157 / `eS`:67-69,103-115 | scoreboard `start` |
| `dis_tl` | pulse | A-channel item of a `CTRL` write with `enable_ch0 = 0` | `S`:158-164 / `eS`:116-122 | scoreboard drop of the expectation (`start && !stop`), counted in `n_ignored` |
| `cfg_upd` | pulse | `update_pattgen_agent_cfg`: `cfg.polarity`, `cfg.length` | `V`:226,457-462 / `eV`:119,387-392 | monitor `cfg.length` (loop exit, `M`:65), `cfg.polarity` (edge selection, `M`:173) |
| `done_clr` | pulse | the sequence writes `cfg.channel_done = 2'b00` at the end of `stop_pattgen_channels` | `V`:343 / `eV`:256 | monitor `cfg.channel_done` |
| `err_inj` | level | `cfg.error_injected[0]` | `V`:289,307 / `eV`:213,225 | monitor publish gate (`M`:70), `error_channel_process` (`M`:103-109) |

Not an input: the values written to `SIZE` and `DATA_CH0_*`. In the scenario they are written
before the enable (`V`:218-220, `eV`:110-115) and are constant, so the scoreboard's
`channel_cfg[0].len/reps/data` equal the static inputs `len`, `reps`, `data` whenever an
expected item is created (Section 5, A2; Section 7.3).

### 3.3 Timing of the checker-side inputs in the regression

1. PATTGEN has one clock (`T`:36-37; `rtl/pattgen_core.sv`:31 connects `reg2hw.ctrl.enable_ch0.q`
   directly). There is no clock-domain crossing. The lead of `en_tl`/`dis_tl` over `enable` is the
   TL-UL register-write latency, 0 or 1 lines depending on Q4. The ports take the events as
   inputs, so any bounded lead is representable.
2. Order produced by the sequences for one pattern (both versions):
   `cfg_upd` < `en_tl` <= rise of `enable` < ... < `done_seen` < (delay, `INTR_STATE` clear write)
   < `dis_tl` <= fall of `enable` <= `done_clr` (`V`:218-229,253,301-309,343).
3. Version difference: master runs `update_pattgen_agent_cfg` after the `CTRL` configuration write
   has returned (`V`:221-226); earlgrey runs it before that write (`eV`:119-120). In the ports this
   is a constraint on `cfg_upd`, not a difference in logic.
4. Error-injection flow (`pattgen_error_vseq` only): `err_inj` rises when an `INTR_STATE` read
   returned 0 (`V`:286-289), `dis_tl` follows, `err_inj` falls after the disable write has
   returned (`V`:306-307). `done_seen` does not occur.
5. `expand()` in `pattgen_checker_model.py` derives absent columns with these defaults:
   `done_seen` at the first `intr_done` line (+`done_lag`), `eot` at the last line, `en_tl` at the
   `enable` rise (-`en_lead`), `dis_tl` at the `enable` fall (-`dis_lead`), `cfg_upd` at line
   `cfg_upd_line` (0), `done_clr` at the `enable` fall (+`clr_lag`), `err_inj` over
   `[dis_tl - err_lead, fall]` when no `done_seen` precedes `dis_tl`. These defaults are
   assumptions about the sequences. They are Question Q4.

### 3.4 Trace columns

`<enable> <intr_done> <pcl> <pda> [<done_seen> <eot> [<en_tl> <dis_tl> <cfg_upd> <done_clr> <err_inj>]]`.
Four- and six-column files are read and written with `tools/pattgen_trace.py`. That reader
rejects other widths, so the eleven-column extension is parsed locally.

## 4. Line-by-line mapping

`SVm`, `SVe`, `PY` are `pattgen_checker_master.sv`, `pattgen_checker_eg.sv`,
`pattgen_checker_model.py`. SV constructs are named by macro or signal; the two SV files hold
the same constructs.

### 4.1 Monitor (both versions, `M`)

| Original | Behaviour | SV construct | Python construct |
|---|---|---|---|
| `M`:13 | `reset_asserted = 0` | constant 0 (A9) | constant 0 |
| `M`:25-28 | `wait(rst_ni)`, then `collect_trans` | reset branch of `always_ff`; `pcl_prev_v_q` | `pcl_prev = None` |
| `M`:30-39 | three threads per channel | channel 0 only (A8); `mon_pcl` absent (3.1) | same |
| `M`:46-49 | new iteration: `wait(en_monitor)`, new item, `bit_cnt = 0` | reset part of `PG_RESOLVE` and of the `err_inj` fall branch; `EN_SCB` gate | `_new_iteration`, `en_scb` |
| `M`:57-65 | `do ... while (bit_cnt < cfg.length)`: at least one bit is taken | `PG_PIN_STEP`: `mon_wait_n = !cfg_len_set_n \|\| bc_r_n == reps_p1` | `_pin_step`: `if not (bit_cnt < cfg_length)` |
| `M`:58 | `wait(rst_ni)` inside the loop | A9 | A9 |
| `M`:59, 122-143 | `get_pattgen_bit`; restart on `@(cfg.polarity)` | edge direction taken from the current `cfg_pol_n` | current `cfg_polarity` |
| `M`:172-178 | edge by polarity: 1 = negedge, 0 = posedge | `edge_sel` | `edge` |
| `M`:132 | `bit_o = pda_tx` | `sbit = PDA_PREV ? pda_prev_q : pda` | `pda_prev_sel` |
| `M`:63-64 | push, `bit_cnt++` | `bad_n`, `bc_l_n`, `bc_r_n`, `qn_n`, `bits_n` (A1) | `data_q.append`, `bit_cnt += 1` |
| `M`:68 | `wait(cfg.channel_done)` (level) | `mon_wait_q`, `chan_done_q`; `PG_RESOLVE` runs after the pin step and after `done_seen` | `waiting`, `_resolve` |
| `M`:70 | gate `!reset_asserted && !cfg.error_injected` | `if (!err_n)` | `if not error_injected` |
| `M`:72 | `item_port.write` | `item_valid`, push into `dq_*` | `item_fifo.append` |
| `M`:75-76 | `bit_cnt = 0`, `cfg.channel_done = 0` | `chan_done_n = 0` | `channel_done = 0` |
| `M`:70 false | block ends without write; `channel_done` stays set | `n_drop_n + 1` | `n_mon_dropped += 1` |
| `M`:80 | `@(posedge reset_asserted)` | A9 | A9 |
| `M`:82, 103-109 | `error_channel_process`: posedge of `error_injected` sets `bit_cnt = 0` and keeps `data_q`; the following negedge ends the iteration | `errp_q`; `bc_*` cleared, `qn_n`/`bits_n` kept; fall branch restarts | `errp_pos`, `bit_cnt = 0`, `_new_iteration` |
| `M`:83-86 | `join_any`, `disable fork`, next iteration | restart assignments | `_new_iteration` |
| `M`:90-101 | `reset_thread` | A9 | A9 |
| `M`:113-119 | `monitor_ready_to_end` | not modelled (Section 11) | not modelled |
| `M`:150-168 | `mon_pcl` | not modelled: never enabled (3.1) | not modelled |

### 4.2 Scoreboard, master (`S`)

| Original | Behaviour | SV construct | Python construct |
|---|---|---|---|
| `S`:11,15 | `item_fifo`, `exp_item_q` | `dq_cnt_q`, `dq_match_q`; `exp_cnt_q` (A3, A4) | `item_fifo`, `held`, `exp_item_q` |
| `S`:62-71, 238-247 | one `compare_trans` per channel, restarted on reset | channel 0, A9 | same |
| `S`:73-79 | `check_phase`: `DV_EOT_PRINT_Q_CONTENTS`, `DV_EOT_PRINT_TLM_FIFO_CONTENTS` (`B/dv_utils/dv_macros.svh`:297-305,323-330) | `err_eot_exp_n = exp_cnt_n != 0`; `err_eot_fifo_n = dq_cnt_n > 1` | `_eot` |
| `S`:109-111 | `csr.predict` on the A channel | not modelled; mirror equals the static inputs (A2) | same |
| `S`:117-144 | `SIZE`, `PREDIV`, `DATA` writes copy the mirror into `channel_cfg` | static inputs `len`, `reps`, `data` (A2) | `cfg` |
| `S`:145-150 | `CTRL` write: `enable`, `polarity` | `en_tl`, `dis_tl`; scoreboard `polarity` is never read by the original | same |
| `S`:154-157 | `enable && !start && !stop` sets `start` | `if (en_tl && !start_n && !stop_n)` | `_seq_step` |
| `S`:159-164 | `!enable && start && !stop`: `stop = 1`, `generate_exp_items(error_injected = 1)` | `if (dis_tl && start_n && !stop_n)`: `n_ign_n + 1`, clear | `_generate_exp_items(1)` |
| `S`:167-188 | `INTR_TEST`, `INTR_STATE` writes update `intr_exp` | not modelled: `intr_exp` is never compared | same |
| `S`:197-211 | `INTR_STATE` read: `stop = done_ch0`; `generate_exp_items` | `if (done_seen)`: `stop_n = 1`, generate. A read that returns 0 has no input (Section 6, N3) | `_seq_step` |
| `S`:230-234 | read check of other registers against the mirror | not modelled (Section 11) | same |
| `S`:253-256 | `get`, `wait(exp_item_q.size() > 0)`, `pop_front` | compare block: `dq_cnt_n != 0 && exp_cnt_n != 0` | `_compare` |
| `S`:258-260 | `if (!dut_item.compare(exp_item)) uvm_error` | `cmp_match = dq_match_n[0]`; `err_cmp_n` | `held == exp` |
| `S`:269 | `start && stop` | `if (start_n)` after `stop_n = 1` | same condition |
| `S`:275-279 | `for r <= reps` / `for l <= len`: push `data[l]` | streamed: bit *n* against `data[n mod (len+1)]`, length by `bc_r_n == reps_p1` (A1) | `_exp_bits` (literal loops) |
| `S`:280 | `push_back` | `exp_cnt_n + 1` | `append` |
| `S`:286, `C`:27-30 | `reset_channel_config()` with `kind = ""`: clears `start`, `stop`, `enable`; keeps `len`, `reps`, `data`, `polarity` | `start_n = 0; stop_n = 0` | same |
| `S`:290-297 | `reset("HARD")` | reset branch (Section 7) | constructor |
| `I`:6-10 | `bit data_q[$]`, `uvm_field_queue_int(data_q, UVM_DEFAULT)`: the only compared field | `item_match` | list equality |

### 4.3 Scoreboard, earlgrey (`eS`)

The task statement describes the earlgrey scoreboard as substantially different. By `diff` of the
two files the differences are: class layout (in-class methods), `run_phase` (`eS`:32-46 wraps the
compare threads in `DV_SPINWAIT_EXIT(..., @(negedge rst_n))`; master uses `compare_trans` /
`compare_trans_`, `S`:238-266), the CSR lookup guard (`eS`:59-64 against `S`:102-106), an unused
variable `intr_exp_at_addr_phase` (`eS`:22), and the expansion of the end-of-test macro
(`eB/dv_utils/dv_macros.svh`:298-305 uses `is_empty`, master uses `try_get`). The statements of
`process_tl_access`, the compare loop and `generate_exp_items` are the same.

| Master | Earlgrey | Content |
|---|---|---|
| `S`:73-79 | `eS`:246-252 | `check_phase` |
| `S`:109-111 | `eS`:67-69 | predict on A channel |
| `S`:117-144 | `eS`:75-102 | `SIZE`, `PREDIV`, `DATA` |
| `S`:145-166 | `eS`:103-124 | `CTRL` |
| `S`:197-211 | `eS`:155-169 | `INTR_STATE` read |
| `S`:253-265 | `eS`:200-212 | compare loop |
| `S`:268-288 | `eS`:215-235 | `generate_exp_items` |
| `S`:290-297 | `eS`:237-244 | `reset` |

Consequence: for the single-reset scenario the two ports are the same state machine.
`pattgen_checker_eg.sv` is `pattgen_checker_master.sv` with the earlgrey citations. The version
differences that reach the checker are in the stimulus side: the position of `cfg_upd` (3.3
item 3) and the reset handling (A9).

### 4.4 Sequence lines that write checker state

| Master | Earlgrey | Action | Input |
|---|---|---|---|
| `V`:121 | `eV`:63 | `cfg.m_pattgen_agent_cfg.en_monitor = cfg.en_scb` | `EN_SCB` |
| `V`:218-220 | `eV`:110-115 | `SIZE` (`csr_update`), `PREDIV`, `DATA` (`csr_wr`) | static `len`, `reps`, `data` |
| `V`:221-224 then 226 | `eV`:116-119 then 120 | `CTRL` polarity write and `update_pattgen_agent_cfg`, in opposite orders | `cfg_upd` |
| `V`:253 | `eV`:175 | `control_channels(Enable)` | `en_tl` |
| `V`:269,303 | `eV`:192,222 | `INTR_STATE` read, `channel_done = 1` | `done_seen` |
| `V`:289 | `eV`:213 | `error_injected = channel_stop` | `err_inj` rise |
| `V`:306 | `eV`:224 | `control_channels(Disable)` | `dis_tl` |
| `V`:307 | `eV`:225 | `error_injected[0] = 0` | `err_inj` fall |
| `V`:343 | `eV`:256 | `channel_done = 2'b00` | `done_clr` |

### 4.5 Base classes

| File:line | Fact used |
|---|---|
| `B/cip_lib/cip_base_scoreboard.sv`:181-190, 192-224 (`eB`: 187, 208) | `process_tl_access` is not called when `cfg.en_scb == 0` |
| `B/dv_lib/dv_base_scoreboard.sv`:32-48, 54-57 (`eB`: same lines) | `reset()` is called at the *rising* edge of `rst_n` |
| `B/cip_lib/cip_base_scoreboard.sv`:1007-1014, 1027-1031 (`eB`: 643, 663-666) | base `reset`; base `check_phase` checks only the TL FIFOs |
| `B/dv_base_agent/dv_base_monitor.sv`:14, 43-52, 59-99 | `ok_to_end` watchdog |
| `B/common_ifs/clk_rst_if.sv`:38, 279-311, 360 (`eB`: 40, 271-287, 344) | `o_rst_n` is an uninitialised `logic`, first driven by a nonblocking assignment |
| `B/dv_lib/dv_base_vseq.sv`:61-64, 76-83 | first reset is applied from `pre_start` |
| `B/csr_utils/csr_utils_pkg.sv`:137 (`eB`: 135) | `csr_update` returns without a write when `!csr.needs_update()` |
| `B/dv_utils/dv_macros.svh`:297-305, 323-330 (`eB`: 298-305, 324-330) | end-of-test macros, severity `error` |

## 5. Abstractions

| ID | Abstraction | Justification |
|---|---|---|
| A1 | Streamed comparison. The SV ports do not store the bit queue. They keep `bit_cnt` as the pair (`bc_r`, `bc_l`) with `bit_cnt = bc_r (len+1) + bc_l`, compare each captured bit with `data[bc_l]`, latch a mismatch (`bad_q`), and take `bc_r == reps+1` as "size equals `(len+1)(reps+1)`". | The expectation is `data[l]`, `l = 0..len`, repeated `reps+1` times (`S`:275-279). The monitor leaves the loop at `bit_cnt == cfg.length` when `cfg.length` is the product, or after one bit when `cfg.length == 0` (`M`:57-65); in the second case `bc_r == reps+1` holds exactly when the product is 1. An iteration in which `bit_cnt` was cleared by `error_channel_process` is never published (`M`:70, `M`:108), so the pair never has to describe a queue longer than `bit_cnt`. No multiplier or divider is on the compare path. The Python port keeps the literal queues; `xcheck` compares the two. |
| A2 | Static expectation. `item_match` is computed against the inputs `len`, `reps`, `data` at the publish step. | The original snapshots `channel_cfg` at the `INTR_STATE` read. In the scenario the configuration is constant and written before the enable, and the reset values, declaration values and `HARD`-reset values are all 0 (Section 7.3). Not valid for a configuration write during a pattern (survey PG-7) or for a second pattern with a new configuration. |
| A3 | `exp_item_q` is a counter. | Under A2 all expected items are equal. |
| A4 | The pending monitor items are a 4-entry shift register of match flags. The entry at the head stands for the item held by `compare_trans` after `item_fifo.get` (`S`:254). | Under A2 a match flag carries all the information of an item. |
| A5 | Zero-time path from `item_port.write` to `compare`. | `uvm_tlm_analysis_fifo`, `get` and `wait` contain no time-consuming statement. |
| A6 | One step per clock cycle for sequence-side events. The fixed order inside a step is `cfg_upd`, `err_inj` edge, `done_seen`, `done_clr`, `en_tl`, `dis_tl`. | TL transactions are sequential, so two of them do not complete in one cycle; coincidences raise `scn_oob`. The remaining orders are Q2. |
| A7 | `cfg.length` is represented by one bit (`cfg_len_set`): 0 or `(len+1)(reps+1)`. | Declaration value 0 (`A`:15); the only assignment in the scenario is `V`:461 with the static configuration. |
| A8 | Channel 0 only; channel 1 idle. | The assignments `cfg.channel_done = 2'b01`, `cfg.error_injected = channel_stop` and the shared registers `CTRL`, `SIZE` couple the channels (`V`:289,303; `S`:118-122). With channel 1 idle the coupling has no effect. |
| A9 | Single reset. `rst_n = 0` restores the time-0 state; `reset_asserted` is constant 0. | A mid-test reset involves `reset_thread` (`M`:90-101: clears `length`, `channel_done`, `error_injected`, not `polarity`), the kill of `compare_trans` (`S`:238-247, `eS`:35-44) and `reset()` at the rising edge (`S`:290-297). The trace format has no reset column. Out of scope; Question Q12. |
| A10 | `eot` stands for `check_phase`. The ports freeze afterwards. | `S`:73-79. Whether the real test reaches `check_phase` without a timeout is outside the checker (Q7). |
| A11 | `EN_SCB = 0` makes the port inert. | `V`:121, `M`:47, `B/cip_lib/cip_base_scoreboard.sv`:187,212. Valid when `en_scb` is constant from time 0. |

## 6. Bounds and flags

### 6.1 Bounds (`cfg_oob`, sticky)

| ID | Bound | Reason |
|---|---|---|
| B1 | At most 4 published and uncompared monitor items. | Depth of `dq_match_q`. One pattern produces at most one item. |
| B2 | At most 15 entries in `exp_item_q`. | Width of `exp_cnt_q`. One `en_tl` produces at most one entry. |

No bound is assumed on `len` (6 bits), `reps` (10 bits) or `data` (64 bits). Counter widths:
`bc_l` 6 bits, `bc_r` 11 bits (reaches `reps+1 <= 1024`), `qn` 17 bits (debug; `(len+1)(reps+1)
<= 65536`). `cfg.length` is `uint` and the product is evaluated in 32 bits (`V`:461-462), so it
does not truncate. `n_compared`, `n_ignored`, `n_mon_dropped` are 32 bits and wrap; a trace
shorter than 2^32 lines cannot wrap them. The Python port raises `cfg_oob` in the step in which
the SV port would overflow; after that step the two are not compared.

### 6.2 Scenario flags (`scn_oob`, sticky)

| ID | Condition | Meaning |
|---|---|---|
| N1 | two of `done_seen`, `en_tl`, `dis_tl` in one step | two TL transactions in one cycle; the fixed order of A6 is applied |
| N2 | `done_seen` and `done_clr` in one step | `V`:303 and `V`:343 are separated by at least two TL writes |
| N3 | `done_seen` while `start == 0` | the original leaves `stop = 1` (`S`:205,269) until a later `INTR_STATE` read returns 0; that read has no input, so in the ports `stop` stays 1 |

`scn_oob` does not change any other output.

### 6.3 Outputs

`chk_err = err_cmp | err_eot_exp | err_eot_fifo`. `n_compared` counts executions of `S`:258.
`n_ignored` counts executions of `S`:284 (expectation dropped). `n_mon_dropped` counts monitor
iterations that ended without `item_port.write`. `item_valid` marks `M`:72; `item_len`,
`item_bits` (first 64 bits, bit *n* at index *n*), `item_match` describe that item; `exp_len`,
`exp_pat` describe the expectation; `cmp_valid`, `cmp_match` mark `S`:258.

## 7. Start-up state

The PWM audit (`checker_models/AUDIT_01.md`, D1) found a shared misreading of the scoreboard's
start-up state. The analogous questions are answered here from the base classes. All of it is
code reading; Question Q9 asks for execution.

### 7.1 Reset at time 0

1. `rst_n` is X at time 0: `o_rst_n` is an uninitialised `logic`
   (`B/common_ifs/clk_rst_if.sv`:38, `assign` at :360); the first assignment is the nonblocking
   `o_rst_n <= 1'b0` in `apply_reset` (:279-311), called from `dv_base_vseq::pre_start`
   (`B/dv_lib/dv_base_vseq.sv`:61-64, 76-83). Earlgrey: `eB/common_ifs/clk_rst_if.sv`:40, 271-287.
2. Monitor: `wait(cfg.vif.rst_ni)` (`M`:26) blocks on X and on 0 and passes at the first release.
   `reset_thread` is forked after that (`M`:35), so it does not observe the first assertion.
   The monitor therefore starts with the declaration values: `cfg.length = 0`,
   `cfg.channel_done = 0`, `cfg.error_injected = 0`, `cfg.polarity = 0` (`A`:11-15),
   `reset_asserted = 0` (`M`:13). The reset branch of the ports uses these values.
3. `cfg.en_monitor` is 1 by declaration (`A`:6) and is set to `cfg.en_scb` in `pre_start` before
   the reset is applied (`V`:121 precedes `super.pre_start()` at `V`:128).
4. Scoreboard: `monitor_reset` (`B/dv_lib/dv_base_scoreboard.sv`:32-48) evaluates `!rst_n` on X,
   takes the `else` branch, wakes on the change X to 0, then executes `reset()` at the rising
   edge. Unlike the PWM reset branch, `pattgen_scoreboard::reset` (`S`:290-297) does execute in a
   single-reset run. It flushes an empty FIFO, deletes an empty queue and calls
   `reset_channel_config("HARD")` (`C`:27-38), which writes zeros over declaration zeros.
5. Master `compare_trans` (`S`:238-247): `wait(rst_n)` blocks until the release; then
   `compare_trans_` blocks in `get`. Earlgrey (`eS`:32-46): the compare threads start at time 0;
   the transition X to 0 is a negedge, so `DV_SPINWAIT_EXIT` kills and restarts them once. No item
   exists at that time. Both versions are in `item_fifo.get` when the first item arrives.

Conclusion: in a single-reset run the time-0 state of the checker is the all-zero state, whether
or not the reset code executes. The ports implement that state.

### 7.2 A 1-bit item before the monitor is configured

`cfg.length` is 0 until `update_pattgen_agent_cfg` runs (`V`:226, `eV`:119). The capture loop is
a `do ... while` (`M`:57-65). A selected `pcl` edge before `cfg_upd` therefore produces an item
of exactly one bit, and the monitor then blocks in `wait(cfg.channel_done)` (`M`:68) until the
end of the pattern. All bits of the pattern are lost and the 1-bit item is published at
`done_seen`. The ports reproduce this (`cfg_len_set`). It is hypothesis H8.

### 7.3 `csr_update` skips

`csr_update` omits the write when the desired value equals the mirror
(`B/csr_utils/csr_utils_pkg.sv`:137; `eB`: 135). Affected writes:

| Write | Skipped when | Scoreboard state when skipped | Value a write would give | Difference |
|---|---|---|---|---|
| `SIZE` (`V`:167, `eV`:112) | all four fields equal the mirror; after reset: `len = reps = 0` on both channels | `channel_cfg.len = reps = 0` (declaration, `C`:18-19; `HARD` reset, `C`:33-34) | 0 | none |
| `CTRL` polarity (`V`:183, `eV`:120) | polarity and inactive levels equal the mirror | scoreboard `polarity` unchanged; it is never read | - | none |
| `CTRL` enable (`V`:404, `eV`:314) | never in the scenario: the enable field changes | - | - | none |

`PREDIV` and `DATA` use `csr_wr`, which always writes (`V`:187,194). All register reset values
are 0 (`data/pattgen.hjson`, 16 `resval: "0"` entries in each version). The declaration value,
the `HARD`-reset value and the RAL reset value coincide, so the PWM defect D1 has no analogue
here. After a pattern, `reset_channel_config()` is called with `kind = ""` (`S`:286) and keeps
`len`, `reps`, `data`, which still equal the mirror.

## 8. Checker behaviours that look like defects

Every entry is a **HYPOTHESIS** about the real checker. "Port" states what the ports do, which is
verified by `xcheck/scenarios.py`; "Test" is the replay that decides the hypothesis. Unless a
version is named, the entry applies to both.

### 8.1 Candidate escapes

| ID | HYPOTHESIS | Citation | Port | Test |
|---|---|---|---|---|
| H1 | The `pcl` period is not checked. | `M`:150-168; `A`:18,22; no assignment of `chk_prediv` in either tree | `prediv` unread; S02 ACCEPT | replay S02 |
| H2 | Bits clocked out after the expected length and before the done read are not observed. | `M`:65-68 | S03 ACCEPT | replay S03 |
| H3 | Idle levels of `pcl` and `pda` are not checked. | `C`:21-25; `pattgen_inactive_level_vseq.sv`:13 | S04 ACCEPT | replay S04 |
| H4 | `pda` away from the sampling edge, the `pcl` duty cycle and the non-selected edge are not checked. | `M`:131-132, 172-178 | S05 ACCEPT | replay S05 |
| H5 | The time of the done interrupt is not checked. A done read after the first bit is accepted when the remaining bits arrive before `V`:343. | `S`:18,169,186 (`intr_exp` never compared); `M`:68; `V`:303,343 | S08 ACCEPT | replay S08 |
| H6 | Without a done read no expectation exists and nothing is compared; the creation of the expectation is anchored to the DUT's `INTR_STATE`. | `S`:204-211, 269 | S09 ACCEPT at `eot` | replay S09; see Q7 for the test-level timeout |
| H7 | A monitor item taken by `item_fifo.get` and waiting at `wait(exp_item_q.size() > 0)` is in neither container at `check_phase` and is not reported. | `S`:254-255 against `S`:76-77 (`eS`:201-202, 249-250) | `err_eot_fifo` needs `dut_q_cnt > 1`; S10 ACCEPT | replay S10 |
| H9 | Edges after the item was published start a new item that is never published or reported at the end of the test. | `M`:46-49, 68; `S`:73-79 | S12 ACCEPT | replay S12 |
| H10 | A pattern ended by an injected early disable is unchecked on both sides. | `M`:70, 103-109; `S`:159-163, 283-284 | S14 ACCEPT, `n_ignored = 1` | replay S14 |
| H11 | `error_channel_process` clears `bit_cnt` and keeps `data_q`; by reading, the inconsistent item is never published. | `M`:105 against `M`:48,63; `M`:70,108 | iteration dropped | replay with `err_inj` rising mid-pattern and `done_seen` while it is high |
| H13 | The scoreboard stores `polarity` and never uses it; the sampling edge is chosen by the testbench's own copy. Whether a DUT that ignores `POLARITY` is rejected depends on Q1. | `S`:149-150; `V`:458; `M`:173 | S16: REJECT with `PDA_PREV = 0`, ACCEPT with `PDA_PREV = 1` | replay S16 |

### 8.2 Candidate false alarms and other observations

| ID | HYPOTHESIS | Citation | Port | Test |
|---|---|---|---|---|
| H8 | A `pcl` edge between reset and the enable desynchronises the monitor. Master: `cfg.length` is still 0 when the `CTRL` configuration write takes effect (`V`:221-226), so a `pcl` rise caused by `INACTIVE_LEVEL_PCL = 1` yields a 1-bit item. Earlgrey: `cfg.length` is already set (`eV`:119-120), so the same rise becomes bit 0 of a full-length item. Both end in a mismatch. The regression avoids the case by `cfg.en_scb = 0` in `pattgen_inactive_level_vseq.sv`:13. | `M`:57-65; `A`:15; `V`:221-226; `eV`:119-120 | S11 REJECT | replay S11 with `cfg_upd` after and before the pulse |
| H12 | An `INTR_STATE` read with `done = 1` while `start = 0` leaves `stop = 1`; the next enable write does not set `start` (`S`:154) until a read returns 0. | `S`:205, 269, 154 | `scn_oob` N3 | replay with a second `done_seen` followed by `en_tl` |
| H14 | Master only: the generic read check of `cip_base_scoreboard` is vacuous. `has_prediction` is declared 0 (`B/dv_base_reg/dv_base_reg_field.sv`:40) and no file under `B/` or in the generated RAL package sets it, so `get_predicted_mask()` (`B/dv_base_reg/dv_base_reg.sv`:90-102) returns 0 and `do_read_check` (`B/cip_lib/cip_base_scoreboard.sv`:228-235) compares 0 with 0. Not pin-relevant. The register generator templates are not in the sparse checkout. | as cited | not modelled | elaborate the RAL and print `get_predicted_mask()` |
| H15 | Master only, sequence defect: `pda_fld` is fetched under the name `inactive_level_pcl_ch%0d` (`V`:172-173), so `INACTIVE_LEVEL_PDA` is never written and the PCL field receives the PDA value. Earlgrey sets both fields by name (`eV`:117-118). Verified by inspection; its effect on stimulus is a hypothesis. | `V`:172-173, 180-181 | outside the checker | waveform of `pattgen_inactive_level` |
| H16 | If the last bits of a pattern arrive after `V`:343, the item is never published: `exp_item_q` is not empty at the end of the test, and the partial item absorbs the first bits of the next pattern. | `M`:68; `V`:343 | S07 REJECT (missing bit) | replay with `done_clr` before the last edge |

Survey entry PG-7 (configuration write during a pattern) is outside this scenario (A2).

### 8.3 Directed scenarios

`python3 checker_models/pattgen/xcheck/scenarios.py` (2026-11-23): 15 of 15 hand-predicted
verdicts reproduced by the Python port for both versions (S01 to S15); S16 has no prediction
(depends on Q1). `--write DIR` stores the traces for the replay engine.

## 9. Not determinable by reading: questions for execution

| ID | Question | Port assumption | Decides |
|---|---|---|---|
| Q1 | At a `pcl` edge on trace line *i*, does `bit_o = cfg.vif.pda_tx[channel]` (`M`:132) return `pda` of line *i* or of line *i-1*? `pcl_tx` and `pda_tx` are driven by continuous assignments from two flops updated in the same NBA region (`T`:60-63). | `PDA_PREV = 0`: line *i* | H13, every trace in which `pda` changes on an edge line |
| Q2 | When a sequence-side assignment (`cfg.length`, `cfg.polarity`, `cfg.channel_done = 0`, `cfg.error_injected`) and a selected `pcl` edge fall in the same time step, which does the monitor process first? Cases: `cfg_upd` with an edge (1-bit item or not), `done_clr` with the last edge (published or not), `err_inj` fall with `done_seen`. | `SEQ_FIRST = 0`: pin edge first; A6 order among sequence events | H8, H16 |
| Q3 | Is a `pcl` transition in the time step of the first reset release seen by `@(posedge pcl_tx)` (`M`:26, 176)? | not seen | first-line corner |
| Q4 | In a real run, on which trace lines do `en_tl`, `dis_tl`, `cfg_upd`, `done_seen`, `done_clr` and the `err_inj` edges fall relative to the rise and fall of `enable` and the first `intr_done` line? | inputs; defaults of `expand()` in 3.3 | binding harness constraints |
| Q5 | Does `dut_item.compare(exp_item)` return 0 on a size mismatch of `data_q` with equal common prefix, and does no other field take part? The local UVM (`third_party/uvm/verilator-uvm/src/macros/uvm_object_defines.svh`:1451-1454, 1822-1823) is IEEE 1800.2, not the UVM 1.2 of the OpenTitan flow. | list equality | S07-type and H8 verdicts |
| Q6 | Is the item held by `compare_trans` at the end of the test unreported (H7)? | unreported | S10 |
| Q7 | A trace without a done read (S09) leaves the real sequence in its `while` loop (`V`:136-147); the test ends by timeout, a `uvm_fatal` raised outside the scoreboard, after which `pre_abort` runs `check_phase` (`B/dv_lib/dv_base_scoreboard.sv`:59-79). Is such a trace a legal input with `eot`, and what is the verdict of the replay engine? | `eot` applies the queue checks only | H6 |
| Q8 | Does `watchdog_ok_to_end` (`B/dv_base_agent/dv_base_monitor.sv`:59-99) keep the run phase open when the pins toggle after the sequence has ended, and does that end in a timeout? `ok_to_end` changes only on a pin event (`M`:115). | not modelled | traces with activity near `eot` |
| Q9 | Confirm Section 7.1: the monitor and scoreboard state at the first release is all-zero, `pattgen_scoreboard::reset` executes once, and no thread is lost in the X to 0 transition (earlgrey `eS`:35-44). | all-zero state | every trace |
| Q10 | `error_channel_process` receives `bit_cnt` and the item by `ref` from a forked sibling (`M`:82,103). Confirm that after a rise of `cfg.error_injected` the iteration can end only without a write, including when `cfg.channel_done` rises and `cfg.error_injected` falls in one time step. | dropped; `err_inj` edge processed before `done_seen` | H10, H11 |
| Q11 | `@(cfg.polarity[channel])` (`M`:137) restarts the edge wait. Confirm that a polarity change in the time step of a `pcl` edge does not capture a bit twice or lose one. | edge evaluated once with the polarity selected by Q2 | `cfg_upd` on an edge line |
| Q12 | Mid-test reset: `reset_thread` does not clear `cfg.polarity` (`M`:95-97); a held `dut_item` is lost when the compare thread is killed (`S`:242-245, `eS`:43); `reset()` runs at the rising edge. Outside the ports. | out of scope (A9) | `stress_all_with_rand_reset` |
| Q13 | Second pattern on the same channel: `cfg.length` and `cfg.polarity` of the previous pattern stay in force until the next `cfg_upd`, and a partial item carries over. The ports hold this state already; the static-configuration abstraction A2 does not cover a changed configuration. | not exercised | v2 scenario |

## 10. Cross-check

Commands, run on 2026-11-23 from the repository root:

```
python3 checker_models/pattgen/xcheck/xcheck.py --n 3000 --seed 20261123 --sim verilator
python3 checker_models/pattgen/xcheck/xcheck.py --n 600  --seed 7        --sim iverilog
```

Each trace runs through ten SV instances (master and earlgrey, each with the four combinations
of `PDA_PREV` and `SEQ_FIRST`; master with `EN_SCB = 0`; earlgrey with `DEBUG = 0`) and through
the Python port with matching options. Compared per step with an event and at the final step:
`chk_err`, `item_valid`, `item_len`, `item_bits`, `item_match`, `cmp_valid`, `cmp_match`,
`n_compared`, `n_ignored`, `n_mon_dropped`, `cfg_oob`, `scn_oob`, `exp_len`, `exp_pat`.

Verilator 5.050, seed 20261123, 10,000 traces, 100,000 (trace, instance) runs:

| Class | Version | Runs | Agree | Accept | Reject | Items | Compares | `cfg_oob` |
|---|---|---|---|---|---|---|---|---|
| ideal | master | 15000 | 15000 | 15000 | 0 | 12000 | 12000 | 0 |
| ideal | eg | 15000 | 15000 | 15000 | 0 | 15000 | 15000 | 0 |
| mutant | master | 15000 | 15000 | 11030 | 3970 | 7530 | 6650 | 0 |
| mutant | eg | 15000 | 15000 | 10047 | 4953 | 9412 | 8315 | 0 |
| random | master | 15000 | 15000 | 8566 | 6434 | 19446 | 4408 | 896 |
| random | eg | 15000 | 15000 | 6943 | 8057 | 24373 | 5519 | 1126 |
| derived | master | 5000 | 5000 | 3962 | 1038 | 2540 | 2500 | 0 |
| derived | eg | 5000 | 5000 | 3706 | 1294 | 3175 | 3125 | 0 |

Total agreement 100,000 of 100,000. Icarus Verilog, seed 7, 2,000 traces: 20,000 of 20,000.
The master rows contain the inert `EN_SCB = 0` instance, which explains the lower item counts.
Every ideal trace is accepted with exactly one compare by all eight active instances (27,000
runs in the first command).

Sensitivity of the comparison: with the Python option `pda_prev` deliberately swapped for one
instance, the script reports mismatches and exits with code 1.

Limit of this evidence: both ports were written by one author from one reading of the UVM
sources. Agreement establishes that the streamed SV abstraction (A1, A3, A4) equals the literal
Python queues on these traces. It cannot detect a misreading shared by the two ports. Only
replay through the unmodified classes can.

Icarus Verilog prints "constant selects in always_* processes are not fully supported" for the
`always_comb` block; the results agree with Verilator.

## 11. Not modelled

| Item | Citation | Reason |
|---|---|---|
| `uvm_fatal` on an access to an unknown CSR | `S`:104-106, 189-191, 225-227 | no TL address in the trace |
| Read check of `CTRL`, `SIZE`, `PREDIV`, `DATA` against the mirror | `S`:230-233 | no TL data in the trace |
| TL integrity and error checks, alert checks | `B/cip_lib/cip_base_scoreboard.sv`:184-200, 237-370 | not pin-level |
| `TxEnHigh_A` assertion | `T`:70-71 | testbench assertion on enable pins that are not in the port list |
| Coverage sampling | `S`:170-176, 212-218 | no verdict |
| `monitor_ready_to_end`, test timeout | `M`:113-119 | Q7, Q8 |
| Channel 1, mid-test reset, second pattern with a new configuration | A8, A9, A2 | outside scenario v1 |
