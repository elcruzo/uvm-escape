# PATTGEN checker ports: fidelity notes

Date: 2026-11-23. Revision 2, after the independent audit `AUDIT_01.md` (corrections D1, D2, G1,
G2 applied; Section 12 lists them). Status: ports cross-checked against each other (Section 10.1)
and the Python port compared with the original UVM classes through
`harness/replay_pattgen/` (Section 10.2). The `error_injected` logic and every item of Section 9
marked open have no execution evidence.

## 1. Scope, files and sources

### 1.1 Files

| File | Content |
|---|---|
| `pattgen_checker_master.sv` | Synthesizable port, master version. Yosys 0.71 `read_verilog -sv -formal; prep -top pattgen_checker_master; check -assert`: 0 problems, no latch, 26 `$dff`, one `$mul` (debug only). |
| `pattgen_checker_eg.sv` | Synthesizable port, earlgrey_1.0.0 version. Same state machine, its own citations (Section 4.3). Same Yosys result. |
| `pattgen_checker_model.py` | Python port of both versions, standard library only. `run(version, trace_or_path) -> (rejected, items, log)`. |
| `xcheck/xcheck.py`, `xcheck/xcheck_tb.sv` | Cross-check of the SV ports against the Python port (Section 10). |
| `xcheck/scenarios.py` | Sixteen directed traces with hand-predicted verdicts (Section 8.3). |
| `xcheck/replay_diff.py` | Differential test of the Python port against the original classes (Section 10.2). |
| `AUDIT_01.md` | Independent audit (not written by the port author). |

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
3. A statement marked *executed* was reproduced on the original classes with
   `harness/replay_pattgen/replay.py` (Verilator 5.050, UVM 1800.2-2020), by `AUDIT_01.md`
   (row cited) or by `xcheck/replay_diff.py`. The replay engine stubs the TL-UL agent, the
   sequences and `cip_base_scoreboard` (`harness/replay_pattgen/README.md` Section 2); an
   executed statement is a statement about the monitor and scoreboard classes under that bench.
4. Every other statement about what the real checker accepts or rejects is a **HYPOTHESIS**.

## 2. Sampling convention

1. Trace line *i* holds the signal values during core-clock cycle *i*; the ports read line *i* at
   the rising edge that ends cycle *i* (`harness/pattgen/INTERFACE.md` Section 3).
2. The monitor has no clocking block (`pattgen_if.sv`:8-13). It waits on
   `@(posedge/negedge cfg.vif.pcl_tx[channel])` (`M`:172-178). The ports define a `pcl` edge *on
   line i* as `pcl[i-1] != pcl[i]`, in the direction selected by `cfg.polarity`.
3. `pcl[-1] = 0`: the pin value before line 0 is the reset value of the output flop (binding:
   `harness/replay_pattgen/SAMPLING.md` Section 2). The monitor waits for an edge from the
   release of reset (`M`:26, 176) and has no first-line exemption, so a `pcl` that is 1 on line 0
   is a rising edge on line 0. Executed: audit rows S18, P3, S06b. Revision 1 of the ports ignored
   that edge (audit D1); the ports now reset `pcl_prev` to 0.
4. At an edge on line *i* the monitor reads `pda` of line *i* (binding:
   `INTERFACE_CHECKER.md`, "Settled by execution", item 1). `PDA_PREV = 0` (Python `pda_prev = 0`)
   is the binding setting; the value 1 is kept for sensitivity runs only.
5. Sequence-side events placed on line *i* take effect after the monitor has processed the pins
   of line *i* (`SAMPLING.md` Section 2). `SEQ_FIRST = 0` implements this and is the setting
   under which the ports were compared with the replay. Whether the real bench has this order in
   a coinciding time step is open (Q2); `SEQ_FIRST = 1` is kept for sensitivity runs.
6. All SV outputs are combinational values *after processing the current step*. `chk_err` rises
   in the step in which the `uvm_error` would be raised. Analysis port, FIFO and `compare_trans`
   run in zero time, so a compare occurs in the step in which the later of its two operands
   appears.
7. After the step with `eot = 1` the ports are frozen.
8. `rst_n = 0` puts the ports into the time-0 state of Section 7. A reset in the middle of a
   trace is outside the scenario (Section 5, A9).
9. `cfg_upd` sampled while `rst_n = 0` means that `update_pattgen_agent_cfg` ran before line 0
   (Python: `cfg_pre`). The replay plan uses this position when `enable` rises before line 12.
   In a real bench the update cannot precede the register writes; the position exists so that
   port and replay can be given the same plan (audit G2).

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
| `rd0_seen` | pulse | D-channel item of an `INTR_STATE` read with `done_ch0 = 0` | `S`:205 / `eS`:163 | scoreboard `stop` is cleared. Added in revision 2 (audit D2). The sequences poll `INTR_STATE` while a channel is started (`V`:267-269), so such reads occur in every regression run; they change state only after a done read that found `start = 0`. |

Not an input: the values written to `SIZE` and `DATA_CH0_*`. In the scenario they are written
before the enable (`V`:218-220, `eV`:110-115) and are constant, so the scoreboard's
`channel_cfg[0].len/reps/data` equal the static inputs `len`, `reps`, `data` whenever an
expected item is created (Section 5, A2; Section 7.3).

### 3.3 Timing of the checker-side inputs

1. Lead of `en_tl` / `dis_tl` over `enable`: 0 lines (binding, `INTERFACE_CHECKER.md` item 2;
   derived from source in `harness/replay_pattgen/README.md` Section 5.1: one clock, no register
   CDC, `rtl/pattgen_core.sv`:31). `en_tl` is the first line with `enable = 1`, `dis_tl` the first
   line on which `enable` has fallen. The ports keep the events as inputs.
2. `done_seen` is at least 2 lines after the first line with `intr_done = 1` (binding, item 3).
3. Order produced by the sequences for one pattern (both versions):
   `cfg_upd` < `en_tl` < `done_seen` < (`INTR_STATE` clear write) < `dis_tl` < `done_clr`
   (`V`:218-229,253,301-309,343). `done_clr` follows `dis_tl` by at least one line (the sequence
   resumes after the D-channel response).
4. Version difference: master runs `update_pattgen_agent_cfg` after the `CTRL` configuration write
   has returned (`V`:221-226); earlgrey runs it before that write (`eV`:119-120). In the ports this
   is a constraint on `cfg_upd`, not a difference in logic.
5. Error-injection flow (`pattgen_error_vseq` only): `err_inj` rises when an `INTR_STATE` read
   returned 0 (`V`:286-289), `dis_tl` follows, `err_inj` falls after the disable write has
   returned (`V`:306-307). `done_seen` does not occur. Not executable in the replay engine.
6. `expand()` derives absent columns with the plan of `replay.py` (audit G1): `done_seen` at the
   first `intr_done` line + 2, `eot` at the last line, `en_tl` at the `enable` rise, `dis_tl` at
   the `enable` fall, `done_clr` one line later, `cfg_upd` before line 0 (`cfg_pre`),
   `err_inj = 0`, `rd0_seen = 0`. `replay.py` places the agent-cfg update on line 10 (earlgrey) or
   12 (master) when `enable` rises at line 12 or later; `expand()` does not reproduce that
   placement, and `xcheck/replay_diff.py` therefore converts the replay plan itself.

### 3.4 Trace columns

`<enable> <intr_done> <pcl> <pda> [<done_seen> <eot> [<en_tl> <dis_tl> <cfg_upd> <done_clr> <err_inj> [<rd0_seen>]]]`.
Four- and six-column files are read and written with `tools/pattgen_trace.py`. That reader
rejects other widths, so the eleven- and twelve-column extensions are parsed locally.

## 4. Line-by-line mapping

`SVm`, `SVe`, `PY` are `pattgen_checker_master.sv`, `pattgen_checker_eg.sv`,
`pattgen_checker_model.py`. SV constructs are named by macro or signal; the two SV files hold
the same constructs.

### 4.1 Monitor (both versions, `M`)

| Original | Behaviour | SV construct | Python construct |
|---|---|---|---|
| `M`:13 | `reset_asserted = 0` | constant 0 (A9) | constant 0 |
| `M`:25-28 | `wait(rst_ni)`, then `collect_trans`; the edge wait starts from the pin level at release | reset branch of `always_ff`: `pcl_prev_q <= 0` | `pcl_prev = 0` |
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
| `S`:62-71, 238-247 | one `compare_trans` per channel. It runs once: it returns after the first falling edge of `rst_n` and `run_phase` has no loop, contrary to the comment at `S`:34-36 (audit 8.4; reading only). Earlgrey restarts (`eS`:32-46). | channel 0, single reset (A9) | same |
| `S`:73-79 | `check_phase`: `DV_EOT_PRINT_Q_CONTENTS`, `DV_EOT_PRINT_TLM_FIFO_CONTENTS` (`B/dv_utils/dv_macros.svh`:297-305,323-330) | `err_eot_exp_n = exp_cnt_n != 0`; `err_eot_fifo_n = dq_cnt_n > 1` | `_eot` |
| `S`:109-111 | `csr.predict` on the A channel | not modelled; mirror equals the static inputs (A2) | same |
| `S`:117-144 | `SIZE`, `PREDIV`, `DATA` writes copy the mirror into `channel_cfg` | static inputs `len`, `reps`, `data` (A2) | `cfg` |
| `S`:145-150 | `CTRL` write: `enable`, `polarity` | `en_tl`, `dis_tl`; scoreboard `polarity` is never read by the original | same |
| `S`:154-157 | `enable && !start && !stop` sets `start` | `if (en_tl && !start_n && !stop_n)` | `_seq_step` |
| `S`:159-164 | `!enable && start && !stop`: `stop = 1`, `generate_exp_items(error_injected = 1)` | `if (dis_tl && start_n && !stop_n)`: `n_ign_n + 1`, clear | `_generate_exp_items(1)` |
| `S`:167-188 | `INTR_TEST`, `INTR_STATE` writes update `intr_exp` | not modelled: `intr_exp` is never compared | same |
| `S`:197-211 | `INTR_STATE` read: `stop = done_ch0`; `generate_exp_items` | `if (done_seen)`: `stop_n = 1`, generate; `if (rd0_seen) stop_n = 0` | `_seq_step` |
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
| A6 | One step per clock cycle for sequence-side events. The fixed order inside a step is the statement order of the sequence: `cfg_upd`, `err_inj` edge, `en_tl`, `rd0_seen`, `done_seen`, `dis_tl`, `done_clr`. | TL transactions are sequential, so two of them do not complete in one cycle; coincidences raise `scn_oob`. The order equals `ORDER` of `replay.py` except that the replay places a `CTRL` configuration write before `en`. |
| A7 | `cfg.length` is represented by one bit (`cfg_len_set`): 0 or `(len+1)(reps+1)`. | Declaration value 0 (`A`:15); the only assignment in the scenario is `V`:461 with the static configuration. |
| A8 | Channel 0 only; channel 1 idle. | The assignments `cfg.channel_done = 2'b01`, `cfg.error_injected = channel_stop` and the shared registers `CTRL`, `SIZE` couple the channels (`V`:289,303; `S`:118-122). With channel 1 idle the coupling has no effect. |
| A9 | Single reset. `rst_n = 0` restores the time-0 state; `reset_asserted` is constant 0. | A mid-test reset involves `reset_thread` (`M`:90-101: clears `length`, `channel_done`, `error_injected`, not `polarity`), the kill of `compare_trans` (`S`:238-247, `eS`:35-44) and `reset()` at the rising edge (`S`:290-297). The trace format has no reset column. Out of scope; Question Q12. |
| A10 | `eot` stands for `check_phase`. The ports freeze afterwards. | `S`:73-79. Whether the real test reaches `check_phase` without a timeout is outside the checker (Q7). |
| A11 | `EN_SCB = 0` makes the port inert. | `V`:121, `M`:47, `B/cip_lib/cip_base_scoreboard.sv`:187,212. Valid when `en_scb` is constant from time 0. |

## 6. Bounds and flags

A formal run must assume `!cfg_oob` and `!scn_oob` in every step. A verdict of the ports in a
trace that raises either flag is outside the contract: it is not claimed to equal the verdict of
the original classes. Both flags are sticky and neither changes any other output. The two
tables are the complete lists of conditions.

### 6.1 `cfg_oob`: bounds of the port

| ID | Raised in the step in which | Reason for the bound |
|---|---|---|
| B1 | the monitor publishes an item while 4 published items are uncompared (`dut_q_cnt == 4`) | depth of `dq_match_q`; one pattern produces at most one item |
| B2 | an expectation is created while `exp_item_q` holds 15 entries (`exp_q_cnt == 15`) | width of `exp_cnt_q`; one enable write produces at most one entry |

No bound is assumed on `len` (6 bits), `reps` (10 bits) or `data` (64 bits). Counter widths:
`bc_l` 6 bits, `bc_r` 11 bits (reaches `reps+1 <= 1024`), `qn` 17 bits (debug; `(len+1)(reps+1)
<= 65536`). `cfg.length` is `uint` and the product is evaluated in 32 bits (`V`:461-462), so it
does not truncate. `n_compared`, `n_ignored`, `n_mon_dropped` are 32 bits and wrap; a trace
shorter than 2^32 lines cannot wrap them. The Python port raises `cfg_oob` in the same step
(and additionally if a trace header gives `len > 63` or `reps > 1023`, which the SV port widths
exclude).

### 6.2 `scn_oob`: outside the modelled scenario

| ID | Raised in the step in which | Why it is outside the scenario |
|---|---|---|
| N1 | two or more of `done_seen`, `rd0_seen`, `en_tl`, `dis_tl` are 1 | each is one TL access; the sequences issue them one at a time. The ports apply the fixed order of A6, which is not established for the real bench. |
| N2 | `done_seen` and `done_clr` are both 1 | `V`:303 and `V`:343 are separated by at least two TL writes |

Revision 1 also raised `scn_oob` for a done read while `start = 0` (N3). With the input
`rd0_seen` that state is modelled exactly (`stop` stays 1 until a read returns 0, `S`:205,
154), so N3 is removed. Executed: audit rows S17, S17b, S17c and class `stale_stop` of
Section 10.2.

Conditions that are outside the scenario and that no flag detects (the harness must exclude
them by construction):

| ID | Condition | Reference |
|---|---|---|
| U1 | `rst_n` falls after it has been high | A9 |
| U2 | the configuration changes, or a `SIZE` / `DATA_CH0_*` write is observed after the done read that creates the expectation | A2 |
| U3 | channel 1 is used | A8 |
| U4 | `cfg.en_scb` changes during the test | A11 |
| U5 | `cfg_upd` with a configuration other than the static inputs | A7 |

### 6.3 Outputs

`chk_err = err_cmp | err_eot_exp | err_eot_fifo`. `n_compared` counts executions of `S`:258.
`n_ignored` counts executions of `S`:284 (expectation dropped). `n_mon_dropped` counts monitor
iterations that ended without `item_port.write`. `item_valid` marks `M`:72; `item_len`,
`item_bits` (first 64 bits, bit *n* at index *n*), `item_match` describe that item; `exp_len`,
`exp_pat` describe the expectation; `cmp_valid`, `cmp_match` mark `S`:258.

## 7. Start-up state

The PWM audit (`checker_models/AUDIT_01.md`, D1) found a shared misreading of the scoreboard's
start-up state. The analogous questions are answered here from the base classes. All of it is
code reading, executed in part (Q9, Section 9).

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

6. Pin history: the monitor's first edge wait starts from the level the pin has at the release.
   With the output flop at 0 under reset (`rtl/pattgen_chan.sv`:71-74) a pin that is 1 on line 0
   is an edge (Section 2 item 3; audit D1).

Conclusion: in a single-reset run the time-0 state of the checker is the all-zero state, whether
or not the reset code executes, and the pins before line 0 are 0. The ports implement that
state. Executed in part (audit Q9): `dv_base_scoreboard` reports the reset once,
`pattgen_scoreboard::reset` runs once, the first compare is correct. The transition X to 0 is
not exercised by the replay bench (`rst_n` starts at 0).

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

"Executed" names the run on the original classes that shows the behaviour (audit row of
`AUDIT_01.md` Section 4, or class of Section 10.2). An executed entry is established for the
monitor and scoreboard classes under the replay bench; whether it is a defect with respect to
the documentation is decided by the oracle, not here. Entries without execution are
**HYPOTHESIS**. Unless a version is named, an entry applies to both.

### 8.1 Candidate escapes

| ID | Behaviour | Citation | Port | Status |
|---|---|---|---|---|
| H1 | The `pcl` period is not checked. | `M`:150-168; `A`:18,22; no assignment of `chk_prediv` in either tree | `prediv` unread; S02 ACCEPT | Executed: audit S03; class `pcl_stretch` |
| H2 | Bits clocked out after the expected length and before the done read are not observed. | `M`:65-68 | S03 ACCEPT | Executed: audit S04; class `extra_bit` |
| H3 | Idle levels of `pda`, and of `pcl` after the pattern, are not checked. A changed `pcl` idle level before the pattern is seen only through the edge it causes (H8). | `C`:21-25; `pattgen_inactive_level_vseq.sv`:13 | S04 ACCEPT | Executed: audit S06a, S07a, S07b; classes `idle_*` |
| H4 | `pda` away from the sampling edge, the `pcl` duty cycle and the non-selected edge are not checked. | `M`:131-132, 172-178 | S05 ACCEPT | Executed: class `pda_glitch` |
| H5 | The time of the done interrupt is not checked. A done read during the pattern is accepted when the remaining bits arrive before `V`:343. | `S`:18,169,186 (`intr_exp` never compared); `M`:68; `V`:303,343 | S08 ACCEPT | Executed: audit S15; class `early_done` |
| H6 | Without a done read no expectation exists and nothing is compared. | `S`:204-211, 269 | S09 ACCEPT at `eot` | Executed: audit S09; class `done_never`. The test-level timeout is open (Q7). |
| H7 | A monitor item taken by `item_fifo.get` and waiting at `wait(exp_item_q.size() > 0)` is in neither container at `check_phase` and is not reported. | `S`:254-255 against `S`:76-77 (`eS`:201-202, 249-250) | `err_eot_fifo` needs `dut_q_cnt > 1`; S10 ACCEPT | Executed: audit S10, S10b, S17 |
| H9 | Edges after the item was published start a new item that is never published or reported at the end of the test. | `M`:46-49, 68; `S`:73-79 | S12 ACCEPT | **HYPOTHESIS**: no class isolates it; the classes `rand_pcl` and `idle_after_pcl`, which can produce such edges, agree with the replay |
| H10 | A pattern ended by a disable write before the done read is unchecked: the scoreboard drops the expectation. With `error_injected` the monitor drops its item as well. | `M`:70, 103-109; `S`:159-163, 283-284 | S14 ACCEPT, `n_ignored = 1` | Scoreboard side executed: class `en_drop_early` (`n_ignored` equal). Monitor side: **HYPOTHESIS** (Q10). |
| H11 | `error_channel_process` clears `bit_cnt` and keeps `data_q`; by reading, the inconsistent item is never published. | `M`:105 against `M`:48,63; `M`:70,108 | iteration dropped | **HYPOTHESIS** (Q10) |
| H13 | The scoreboard stores `polarity` and never uses it; the sampling edge is chosen by the testbench's own copy. | `S`:149-150; `V`:458; `M`:173 | S16 REJECT | **HYPOTHESIS**; Q1 is settled, so the port verdict of S16 is the prediction |

### 8.2 Candidate false alarms and other observations

| ID | Behaviour | Citation | Port | Status |
|---|---|---|---|---|
| H8 | A selected `pcl` edge between reset and the enable desynchronises the monitor: before `update_pattgen_agent_cfg` it yields a 1-bit item, after it the edge becomes bit 0 of a full-length item. Both end in a mismatch unless the pattern has one bit. Which case a rise caused by `INACTIVE_LEVEL_PCL = 1` falls into depends on the bench: the pin changes three lines after the A-channel handshake of the `CTRL` write (`rtl/pattgen_chan.sv`:61, 76-77); master updates the agent cfg at the D-channel response (`V`:221-226), earlgrey before the write (`eV`:119-120). With a `d_ready` delay of 0 master updates first, with 2 or more the edge comes first, 1 is a race (audit 8.3 item 4). The regression avoids the case by `cfg.en_scb = 0` in `pattgen_inactive_level_vseq.sv`:13. | `M`:57-65; `A`:15 | S11 REJECT | Executed: audit S08a, S08b, S08c; classes `pulse_before_enable`, `idle_before_pcl`, `edge_line0` |
| H12 | An `INTR_STATE` read with `done = 1` while `start = 0` leaves `stop = 1`; the next enable write does not set `start` (`S`:154) until a read returns 0. | `S`:205, 269, 154 | modelled with `rd0_seen` | Executed: audit S17, S17b, S17c; class `stale_stop` |
| H14 | Master only: the generic read check of `cip_base_scoreboard` is vacuous. `has_prediction` is declared 0 (`B/dv_base_reg/dv_base_reg_field.sv`:40) and no file under `B/` or in the generated RAL package sets it, so `get_predicted_mask()` (`B/dv_base_reg/dv_base_reg.sv`:90-102) returns 0 and `do_read_check` (`B/cip_lib/cip_base_scoreboard.sv`:228-235) compares 0 with 0. Not pin-relevant. | as cited | not modelled | Reading; stated as well in `harness/replay_pattgen/README.md` 2.2 |
| H15 | Master only, sequence defect: `pda_fld` is fetched under the name `inactive_level_pcl_ch%0d` (`V`:172-173), so `INACTIVE_LEVEL_PDA` is never written and the PCL field receives the PDA value. Earlgrey sets both fields by name (`eV`:117-118). | `V`:172-173, 180-181 | outside the checker | Verified by inspection; effect on stimulus **HYPOTHESIS** |
| H16 | If the last bits of a pattern arrive after `V`:343, the item is never published: `exp_item_q` is not empty at the end of the test. | `M`:68; `V`:343 | S07 REJECT (missing bit) | Executed: audit S05, S16; classes `last_bit_removed`, `cd0_early` |
| H17 | Master only: `compare_trans` returns after the first falling edge of `rst_n` and is not restarted (`S`:62-71, 238-247), so after a mid-test reset no item is compared again. | audit 8.4 | outside the ports (A9) | **HYPOTHESIS** (Q12) |

Survey entry PG-7 (configuration write during a pattern) is outside this scenario (A2).

### 8.3 Directed scenarios

`python3 checker_models/pattgen/xcheck/scenarios.py` (2026-11-23, revision 2): 15 of 15
hand-predicted verdicts reproduced by the Python port for both versions (S01 to S15); S16 has no
hand prediction. `--write DIR` stores the traces.

## 9. Questions for execution: status after `AUDIT_01.md` Section 7

| ID | Question | Status | Answer and basis |
|---|---|---|---|
| Q1 | Which line supplies `pda` at a `pcl` edge on line *i*? | **Settled** | Line *i*, both versions, both polarities, both orders of the pin-flop assignments. Executed (`SAMPLING.md`; audit P1, P2, P4, P7). Valid for Verilator 5.050; the original has a race between two continuous assignments. Port: `PDA_PREV = 0`. |
| Q2 | Order of a pin edge and a sequence-side assignment in one time step. | **Open** | Not answerable with the replay engine: it executes every action 1 ns after the edge, so "pin first" is its construction. `SEQ_FIRST = 0` equals that convention (audit P6'). Decides H8 and H16 corners in the real bench. |
| Q3 | Is a `pcl` edge on the first line after the release seen? | **Settled; port assumption of revision 1 refuted** | Seen, with `pcl[-1] = 0`. Executed: audit S18, P3, S06b. Ports corrected (D1). The original question (a transition in the very time step of the release) is not answerable: the replay releases reset five cycles before line 0. |
| Q4 | Lines of the checker-side events relative to `enable` and `intr_done` in a real run. | **Open; bounds derived by reading** | Lead of register writes 0; done read at least 2 lines after `intr_done` (`INTERFACE_CHECKER.md`, binding; `harness/replay_pattgen/README.md` Section 5). No TL-UL bus or sequence was executed. Upper bounds not quantified. |
| Q5 | `compare()` on a size mismatch; other fields. | **Settled for UVM 1800.2-2020** | A size mismatch with equal prefix is a mismatch; no other field takes part. Executed: audit S08a, S02, S14b. UVM 1.2 not executed. |
| Q6 | Is the item held by `compare_trans` at the end of the test unreported? | **Settled** | Yes. Executed: audit S10, S10b, S17. |
| Q7 | Trace without a done read: test-level timeout. | **Open in part** | Replay verdict ACCEPT with 0 compares (audit S09). The legality of such a trace and the timeout are not answerable (no sequence, no phase timeout). |
| Q8 | `watchdog_ok_to_end` with pin activity at the end. | **Open** | The replay calls `check_phase` directly; `phase_ready_to_end` never runs. |
| Q9 | Start-up state. | **Settled in part** | Executed: reset reported once, `pattgen_scoreboard::reset` once, both monitor threads start at the release, first compare correct. The transition X to 0 is not exercised. |
| Q10 | `error_channel_process` and the publish gate. | **Open** | `error_injected` is not driven by the replay engine. The `err_inj` logic of the ports rests on reading and on the SV-Python cross-check only. |
| Q11 | Polarity change and the edge wait. | **Open in part** | A change before the first edge neither loses nor duplicates a bit (audit P5). A change in the time step of an edge or with a partial item: not answerable. |
| Q12 | Mid-test reset. | **Open** | No reset inside a trace. Reading: H17; `reset_thread` does not clear `cfg.polarity` (`M`:95-97). |
| Q13 | Second pattern on the same channel. | **Open** | The replay plan issues one enable. |
| Q14 | (new) Line stamp of the replay's reports. | Observation for the replay maintainers | `replay_tb.sv` advances its line counter 1 ns after the clock edge, so an item or report caused by a pin edge on line *i* is printed with `cycle = i-1` (example: last sampling edge on line 47, item printed with 46). `replay_diff.py` converts the port's line numbers accordingly. |

## 10. Evidence by execution

### 10.1 SV ports against the Python port

Commands, run on 2026-11-23 (revision 2) from the repository root:

```
python3 checker_models/pattgen/xcheck/xcheck.py --n 3000 --seed 20261123 --sim verilator
python3 checker_models/pattgen/xcheck/xcheck.py --n 600  --seed 7        --sim iverilog
```

Each trace runs through ten SV instances (master and earlgrey, each with the four combinations
of `PDA_PREV` and `SEQ_FIRST`; master with `EN_SCB = 0`; earlgrey with `DEBUG = 0`) and through
the Python port with matching options. Compared per step with an event and at the final step:
`chk_err`, `item_valid`, `item_len`, `item_bits`, `item_match`, `cmp_valid`, `cmp_match`,
`n_compared`, `n_ignored`, `n_mon_dropped`, `cfg_oob`, `scn_oob`, `exp_len`, `exp_pat`. The
stimulus includes `rd0_seen`, activity on line 0 and `cfg_upd` during reset.

Verilator 5.050, seed 20261123, 10,000 traces, 100,000 (trace, instance) runs:

| Class | Version | Runs | Agree | Accept | Reject | Items | Compares | `cfg_oob` | `scn_oob` |
|---|---|---|---|---|---|---|---|---|---|
| ideal | master | 15000 | 15000 | 15000 | 0 | 12000 | 12000 | 0 | 0 |
| ideal | eg | 15000 | 15000 | 15000 | 0 | 15000 | 15000 | 0 | 0 |
| mutant | master | 15000 | 15000 | 10980 | 4020 | 7784 | 6938 | 0 | 324 |
| mutant | eg | 15000 | 15000 | 9968 | 5032 | 9726 | 8672 | 0 | 405 |
| random | master | 15000 | 15000 | 7702 | 7298 | 19050 | 8040 | 690 | 7956 |
| random | eg | 15000 | 15000 | 5870 | 9130 | 23868 | 10071 | 865 | 9945 |
| derived | master | 5000 | 5000 | 4335 | 665 | 3462 | 3024 | 0 | 692 |
| derived | eg | 5000 | 5000 | 4164 | 836 | 4327 | 3780 | 0 | 865 |

Total agreement 100,000 of 100,000. Icarus Verilog, seed 7, 2,000 traces: 20,000 of 20,000.
The master rows contain the inert `EN_SCB = 0` instance, which explains the lower item counts.
Every ideal trace is accepted with exactly one compare by all eight active instances.

Limit of this evidence: both ports were written by one author from one reading of the UVM
sources. Agreement establishes that the streamed SV abstraction (A1, A3, A4) equals the literal
Python queues on these traces. It cannot detect a misreading shared by the two ports; audit D1
was such a misreading and passed this check in revision 1. Section 10.2 is the evidence against
shared misreadings.

Icarus Verilog prints "constant selects in always_* processes are not fully supported" for the
`always_comb` block; the results agree with Verilator.

### 10.2 Python port against the original classes

Command, run on 2026-11-23 from the repository root (log and raw results:
`build/pattgen_replay_diff/both.log`, `both.json`; not versioned):

```
.venv/bin/python checker_models/pattgen/xcheck/replay_diff.py --jobs 2
```

Per version: 136 real RTL traces (`rtl_harness/pattgen/run_rtl.py`; the 26 configurations of
`harness/replay_pattgen/validate.py` and 110 random ones: `prediv` 0..5, `len` 0..63, `reps`
0..3, random data, both polarities, 8 % with non-zero inactive levels), each used unchanged and
with three perturbations, 570 runs in all. Perturbation classes: the eight classes of
`validate.py` and ten further classes defined in the script. Each run goes through
`harness/replay_pattgen/batch.py` (original `pattgen_monitor` and `pattgen_scoreboard`) and
through the Python port with the replay plan converted to the port's inputs; about 70 % of the
runs use a non-default plan. Compared: verdict, number of monitor items, `n_compared`,
`n_ignored`, the line of the first checker report, and every item (line, length, bits).

| Class | n (each version) | Full agreement, master | Full agreement, eg |
|---|---|---|---|
| `rtl` (unchanged trace; varied plan) | 136 | 136 | 136 |
| `pda_flip`, `pda_glitch`, `pcl_stretch`, `extra_bit` | 21, 22, 23, 23 | all | all |
| `idle_after_pda`, `idle_after_pcl`, `idle_before_pda`, `idle_before_pcl` | 23, 23, 23, 22 | all | all |
| `last_bit_removed`, `pulse_before_enable`, `edge_line0`, `done_never` | 23, 23, 23, 23 | all | all |
| `rand_pda`, `rand_pcl`, `en_drop_early` | 23, 22, 22 | all | all |
| `early_done`, `stale_stop`, `cd0_early` | 22, 21, 22 | all | all |
| **In-scenario total** | **540** | **540** | **540** |
| runs in which the port raised `scn_oob` (N1) | 4 | 4 | 4 |
| `pcl_stretch+chk_prediv` (outside the ports) | 26 | 3 | 3 |

Replay verdicts of the 540 in-scenario runs: master 353 ACCEPT / 187 REJECT, earlgrey 358 / 182.
In-scenario disagreements: 0 in both versions. The audit's reproducers were run separately with
the same machinery: P3, S18, S06b, S17, S17b (`poll_at` 12) and S17c (`poll_at` 12) agree in
every compared quantity for both versions, with `scn_oob = 0`.

The one disagreement class:

| Class | Count per version | Replay | Port | Original lines | Reason |
|---|---|---|---|---|---|
| `pcl_stretch+chk_prediv` | 23 of 26 | REJECT, `DV_CHECK_EQ(free_run_cnt, cfg.div[channel])` | 22 ACCEPT; 1 REJECT for another reason (item mismatch, `S`:260 / `eS`:207) | `M`:150-168 (`M`:165; printed as line 167 of the patched monitor copy) | The replay option `--chk-prediv` sets `cfg.chk_prediv`, which no sequence of either version does (Section 3.1). `mon_pcl` is not modelled. The class is run to keep that exclusion measured. |

Limits of this evidence:

1. The replay engine stubs the TL-UL agent, `cip_base_scoreboard` and the sequences, and places
   every action 1 ns after the clock edge. The comparison therefore covers the monitor and
   scoreboard classes for `SEQ_FIRST = 0` only (Q2), with the event lines as inputs (Q4).
2. `err_inj` is 0 in every run (Q10). No mid-test reset, no second pattern, channel 1 idle.
3. Configuration writes precede the enable write in every plan (A2, U2).
4. Line stamps: `replay_tb.sv` prints `cycle = i-1` for an event caused by a pin edge on line
   *i* (Q14); the port's line numbers are converted before comparison.
5. The SV ports were not replayed directly; they are tied to the Python port by Section 10.1.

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

## 12. Changes in revision 2 (after `AUDIT_01.md`)

| Audit item | Change | Files |
|---|---|---|
| D1 (major) | A `pcl` edge on line 0 is detected: `pcl_prev` resets to 0 and the first-line exemption is removed. | SV: `pcl_prev_v_q` removed, `pcl_prev_q <= 0`; Python: `pcl_prev = 0` |
| G2 | Position for `update_pattgen_agent_cfg` before line 0: `cfg_upd` sampled during reset (SV), `cfg_pre` (Python). | both |
| D2 (minor) | New input `rd0_seen` (twelfth trace column): an `INTR_STATE` read returning 0 clears `stop` (`S`:205). `scn_oob` condition N3 removed; Section 6 lists every `cfg_oob` / `scn_oob` condition and states the contract. | both |
| G1 | `expand()` follows the replay plan: done read 2 lines after `intr_done`, `done_clr` one line after the disable, no automatic `err_inj`, `cfg_upd` before line 0; lines after `eot` dropped. | Python |
| A6 | Fixed order of sequence-side events changed to the statement order of the sequence (`en_tl`, `rd0_seen`, `done_seen`, `dis_tl`, `done_clr`). Affects only steps that raise `scn_oob`. | both |
| 8.3 item 4 | H8 rewritten: which case occurs depends on the `d_ready` delay. | this file |
| 8.4 | Row `S`:62-71, 238-247 of Section 4.2 corrected; H17 added. | this file |
| Section 7 | Q1, Q3, Q5, Q6 settled; Q9 settled in part; Q2, Q4, Q7, Q8, Q10, Q11, Q12, Q13 open; Q14 added. | this file |
| - | `xcheck/replay_diff.py` added (Section 10.2). The Python port records the replay line stamp of each item and of the first error (`stamp`, `first_err_stamp`) for that script only. | Python |
