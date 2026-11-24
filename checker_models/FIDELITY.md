# PWM checker ports: fidelity notes

Files:

* `pwm_checker_master.sv` and `pwm_checker_eg.sv` are the synthesizable ports (Yosys 0.71
  `read_verilog -sv -formal; prep`).
* `pwm_checker_model.py` is the stdlib Python port of the same checkers. Use
  `run(version, cfg, trace)` or `run(version, Trace|path)`.
* `xcheck/xcheck.py` and `xcheck/xcheck_tb.sv` (generated) cross-check the Python port against
  the SV port, using Verilator 5. `xcheck/v1ref/` holds the frozen v1 ports used for the v1
  equivalence proof.
* `xcheck/v2_rtl_sweep.py` runs the Python ports on real-RTL v2 traces.

Ports:

* SV parameters: `SMALL_ARITH`, `DEBUG_DC`, `CSR_UPDATE_SKIP` (default 1, 1, 1).
* Inputs: the INTERFACE.md port list plus `en_tl` and `cntr_en_tl` (v2). `en` and `cntr_en`
  are per-cycle core-domain signals that the checker does not read.

Sources (citations below use these prefixes):

| prefix | file |
|---|---|
| `mM` / `eM` | `artifacts/opentitan_pwm/{master,earlgrey_1.0.0}/pwm_monitor/pwm_monitor.sv` |
| `mI` / `eI` | `.../pwm_monitor/pwm_item.sv` |
| `mS` / `eS` | `.../dv/env/pwm_scoreboard.sv` |
| `mV` / `eV` | `.../dv/env/seq_lib/pwm_base_vseq.sv` |
| `mT` / `eT` | `.../dv/tb.sv` |
| `CU` | `third_party/opentitan/hw/dv/sv/csr_utils/csr_utils_pkg.sv` (master; the earlgrey commit has the same skip at :135) |
| `DM` | `hw/dv/sv/dv_utils/dv_macros.svh` (both commits) |

Nothing under `spec/` was read.

---------------------------------------------------------------------------------------------

## 1. Timing and sampling

This follows the binding "Sampling convention" in `harness/INTERFACE.md`.

* Trace line *i* (and the SV inputs in step *i*) is exactly what `cfg.vif.cb.pwm` and
  `cfg.vif.cb.start_cntr` return after the *i*-th `@(cfg.vif.cb)`. The clocking block uses the
  default `#1step` input skew (master `pwm_if.sv`:16-19), so it reads the pre-edge value of the posedge
  that ends cycle *i*.
* The port therefore has **no extra delay register** on `pwm` or `start_cntr`. The DUT's own
  output flop already provides the "one cycle late" relationship.
* All `always_ff` blocks fire on that same edge. The outputs `item_valid`, `item_*`, `exp_*`,
  `chk_err`, `n_*` are combinational: they show the values after the sample of the current step.
  So `chk_err` rises in the same step as the item that triggers `uvm_fatal` / `uvm_error`.
* The analysis port, `uvm_tlm_analysis_fifo` and `compare_trans` path runs in zero time. The
  monitor writes at most one item per `@(cb)`, and the scoreboard's `get()` unblocks in the same
  time step. The port processes the item in the step that produced it. The FIFO never holds
  more than 0 items, so it is not modelled.
* End of test: `DV_EOT_PRINT_TLM_FIFO_CONTENTS` (`DM`:297-305) would raise `uvm_error` for
  leftover items. The FIFO is always drained in zero time, so this can never fire. It is not
  modelled.
* Reset:
  * `rst_n=0` puts each port into its post-reset and post-TL-write state.
  * The master monitor's `wait(rst_n)` then `@(cb)` (`mM`:122-133) is modelled as "the first
    step with `rst_n=1` is a normal sample".
  * The task locals `count_cycles`, `active_cycles` and `pwm_prev` (`mM`:118-119) are not reset
    by the monitor. The port sets them to their time-0 values (0).
  * This only matters if `start_cntr` is high in the very first post-reset cycle. In that case
    the original's `pwm_prev` would hold whatever was sampled before reset.
  * The earlgrey monitor only waits for reset once, at time 0 (`eM`:30). Mid-run resets are out
    of scope.

## 2. Monitor configuration comes from the testbench

The monitor's configuration is set by the sequence, not by the DUT. The table lists each
monitor cfg field, which register write sets it, and when.

| monitor cfg field | master: set by / when | earlgrey: set by / when |
|---|---|---|
| `clk_div` | `set_cfg_reg` **before** the CFG `csr_update` (`mV`:83-95) | (no such field) |
| `resolution` | same (`mV`:84) | `set_cfg_reg` **after** the CFG `csr_update` returns (`eV`:31-34) |
| `active` | same, `= CntrEn` (`mV`:88) | `set_ch_enables`, **after** the PWM_EN `csr_wr` returns, `= enables[ii]` (`eV`:52-55) |
| `invert` | `set_ch_invert`, after the INVERT `csr_wr` (`mV`:107-110) | after the INVERT `csr_wr` (`eV`:45-48) |
| `start_cntr` | DUT-internal `clr_phase_cntr` (`mT`:61) | none: `pwm_if` has no `start_cntr` (`eT`:55) |
| monitor clock | `clk_core` (`mT`:61) | **TL bus clock `clk`** (`eT`:55) |

* The master monitor never sees PWM_EN. `set_ch_enables` only performs the `csr_wr`
  (`mV`:113-116).
* The earlgrey monitor's only link to PWM_EN is `cfg.active`.
* In the ports, every monitor cfg field that a TL write sets is updated at the rise of the
  corresponding `*_tl` input:
  * master `clk_div`, `resolution` and `active` at `cntr_en_tl`;
  * earlgrey `resolution` at `cntr_en_tl` and `active` at `en_tl`.
* `invert` is static, because INVERT is written before the counter.
* Approximation: in the original these assignments come a few TL cycles before (master) or after
  (earlgrey) the scoreboard sees the address phase.
  * master: `active`, `clk_div` and `resolution` are only consumed when `start_cntr` fires.
    That happens after the core-domain CFG change, which is later than the TL address phase.
  * earlgrey: the late `active` only shortens the first, ignored item (`eS`:238).
  * earlgrey: the late `resolution` only affects items emitted between the two moments, and
    there are none unless `pwm` toggles before the PWM_EN write.

## 3. Scoreboard start-up state and TL writes

### 3.1 The reset branch never runs (audit D1): accepted

This conclusion rests on code reading. It has not been executed: the replay engine holds
`rst_n` low from time 0, so it cannot decide this.

The reading:

1. `rst_n` starts as X.
   * `clk_rst_if` drives `rst_n` from `o_rst_n`. `o_rst_n` is an uninitialised `logic`
     (`hw/dv/sv/common_ifs/clk_rst_if.sv`:38).
   * `set_active` only sets `drive_rst_n` (:183-191).
2. Reset is first asserted with a nonblocking assignment.
   * The first assertion comes from the test sequence: `dv_base_vseq::pre_start` →
     `dut_init` → `apply_reset` (`hw/dv/sv/dv_lib/dv_base_vseq.sv`:61-64,76-100).
   * In `clk_rst_if.apply_reset` (:279-311) this is `o_rst_n <= 1'b0`, after a random
     `#(0..clk_period)` delay.
   * So `rst_n` is X for the whole active region of time 0, and goes to 0 at the earliest in
     the NBA region of time 0.
3. `cfg.under_reset` is still 0 at time 0.
   * Its declared value is 0 (`dv_base_env_cfg.sv`:31).
   * It only becomes 1 in `reset_asserted()` (:265-268), which is called by
     `dv_base_scoreboard::monitor_reset` (`dv_base_scoreboard.sv`:32-48).
   * `monitor_reset` first sees `!rst_n` as X, takes the `else @(rst_n)` branch, and only sets
     `under_reset` after `rst_n` has changed.
   * The same holds at the earlgrey commit (`git show 5f6c2406:hw/dv/sv/dv_lib/dv_base_scoreboard.sv`:27-36).
4. `compare_trans` is already blocked before reset is asserted.
   * It is forked from `pwm_scoreboard::run_phase` at time 0 (`mS`:97-113).
   * It evaluates `if (!cfg.under_reset)` (`mS`:341) in the time-0 active region, sees 0, and
     blocks in `item_fifo[channel].get()` (`mS`:343).
5. Nothing wakes it during reset.
   * The master monitor produces no item while `rst_n` is low (`mM`:122-124).
   * The scoreboard's `reset()` (`mS`:272-279) only flushes the FIFO and does not unblock `get`.
   * After reset, the first item arrives with `under_reset == 0`, and the task takes the normal
     path for the rest of the test.
   * **So `mS`:410-431 (the else-branch) never executes in a single-reset test.**
6. The skip is real in both commits. `csr_update` returns without writing when
   `!csr.needs_update()`:
   * master: `CU`:137;
   * earlgrey: `git show 5f6c2406:hw/dv/sv/csr_utils/csr_utils_pkg.sv`:135.

   `set_duty_cycle` uses `csr_update` (`mV`:122-123).

The ports now default to `CSR_UPDATE_SKIP=1` in both versions (SV parameter, and Python
`csr_update_skip=True`). The master ports previously assumed the reset-branch value 0x7fff.

**True initial values of every master scoreboard variable** (declarations `mS`:31-51), and
whether the reset branch would have produced something different:

| variable | declaration (true start-up value) | reset branch | differs observably? |
|---|---|---|---|
| `regwen` | 0 (:32) | 1 | no. Write gating uses the RAL mirror `gmv(ral.regwen.regwen)` (:145), reset 1; the variable is only updated (:154) and never read for gating |
| `next_cfg`, `phase_cfg` | `'0` (ClkDiv 0, DcResn 0, CntrEn 0) | ClkDiv 0x8000, DcResn 7, CntrEn untouched | no. The CFG write loads ClkDiv/DcResn because CntrEn goes 0→1 in both cases (:182). Before that write no item can arrive, since the monitor is inactive (§2) |
| `channel_en` | 0 | 0 | no |
| `invert` | 0 | 0 | no (written before the counter) |
| `first_activation` | 1 | 1 | no |
| `synchronized` / `prev_item` | 0 / null | not touched | no |
| `blink_state` | CycleA | CycleA | no |
| `blink_cnt` | 0 | 0 | no |
| `ignore_state_change` | 4 (SettleTime) | 4 | no |
| `int_dc` | 0 | 0x7fff | no. Overwritten with `duty_cycle.A` by the PWM_EN write (:167) before any use; it is only read when `channel_en && BlinkEn && HtbtEn` (:525-542) |
| `channel_param` | 0 (no initialiser, packed `bit` struct) | 0 | no. A skipped PWM_PARAM write means all fields are 0 |
| `duty_cycle` | **A = B = 0** (no initialiser) | 0x7fff / 0x7fff | **yes, when DUTY_CYCLE is skipped (`dc_a == dc_b == 0x7fff`)** |
| `blink` | 0 | 0 | no. A skipped BLINK_PARAM write means X = Y = 0 |

### 3.2 Static writes (before the counter, v1 and v2)

DUTY_CYCLE, BLINK_PARAM and PWM_PARAM use `csr_update` and are skipped when equal to the
mirror. INVERT uses `csr_wr`. Their scoreboard copies are taken directly from the static inputs:

* master: `mS`:223-228, 231-236, 210-220, 201-207.
* earlgrey: `eS`:160-185, 142-158, 134-140, including `blink_cnt = X` at `eS`:184.

With `CSR_UPDATE_SKIP=1`, both ports use A = B = 0 when `dc_a == dc_b == 0x7fff`. A skipped
BLINK_PARAM or PWM_PARAM write equals the declaration values, so those need no special handling.

### 3.3 CFG and PWM_EN writes: `cntr_en_tl` / `en_tl` (INTERFACE v2)

The rise of each TL-side input marks the cycle in which the scoreboard processes the TL write in
`process_tl_access` (address phase). The core-domain inputs `en` and `cntr_en` are **not read by
either checker port**: they belong to the DUT model.

| trigger | master scoreboard state | master monitor state | earlgrey scoreboard state | earlgrey monitor state |
|---|---|---|---|---|
| rise of `cntr_en_tl` (CFG, CNTR_EN=1) | `phase_cfg` ← (ClkDiv, DcResn) if `phase_cfg.CntrEn` was 0; `first_activation=1`; `synchronized=0`; `prev_item=null` (`mS`:177-199) | cfg `clk_div`, `resolution`, `active=1` (`mV`:83-89) | `channel_cfg` ← (ClkDiv, DcResn) (`eS`:125-132) | cfg `resolution` (`eV`:32-34) |
| rise of `en_tl` (PWM_EN=1) | `channel_en=1`; if it was 0: `blink_cnt=X`, `blink_state=CycleA`, `int_dc=A`; `ignore_state_change=4` (`mS`:158-175) | **none** (`mV`:113-116) | `channel_en` (**never read by the predictor**), `blink_state=CycleA` (`eS`:106-123) | cfg `active=1` (`eV`:54) |
| `en`, `cntr_en` (core domain) | none | none | none | none |

Details:

* Both TL events of a cycle are applied **before** that cycle's monitor sample.
* When both rise in the same cycle, CFG is applied first. The two writes touch disjoint
  scoreboard state, so the order does not matter.
* Only the first rise counts. There are no later writes in v1 or v2.
* Master items arriving before `cntr_en_tl` are impossible, because the monitor is inactive.
* The earlgrey predictor never consults PWM_EN (hypothesis E5). The earlgrey checker sees the
  write only through `blink_state=CycleA` and through the monitor becoming active.

**v1 tie-offs.** These are implemented by `pwm_checker_model.v1_tl_columns()` and proven
equivalent to the frozen v1 ports in `xcheck/v1ref/` (§7):

| v1 port setting | `en_tl` | `cntr_en_tl` |
|---|---|---|
| master `ACTIVE_FROM_RESET=1` | cfg `en`, constant from cycle 0 | 1 from cycle 0 |
| master `ACTIVE_FROM_RESET=0` | cfg `en`, constant from cycle 0 | `= cntr_en` |
| eg `ACTIVE_FROM_RESET=1` | cfg `en`, constant from cycle 0 | 1 from cycle 0 |
| eg `ACTIVE_FROM_RESET=0` | cfg `en` & (`cntr_en` seen so far) | 1 from cycle 0 |

For master, this equivalence holds with `CSR_UPDATE_SKIP=0`, because the v1 master port
predates D1. The `ACTIVE_FROM_RESET` parameter has been removed from the ports.

**Trace format.** `tools/trace.py` rows are
`<cntr_en> <start_cntr> <pwm> [<en> [<en_tl> <cntr_en_tl>]]`. In the Python port:

* 3-column rows are v1 and use `v1_tl_columns`.
* 4-column rows (`run_rtl.py` v2 output) use `add_tl_columns(rows, en_skew, cntr_skew)`. The
  TL-side rise is placed `skew` cycles before the core-domain rise; the default skew is 0.

## 4. Line-by-line mapping

### master monitor (`pwm_checker_master.sv`, `MasterChecker._mon_step`)

| original | port |
|---|---|
| `mM`:17 `output_delay=2` | `OUTPUT_DELAY` |
| `mM`:69-84 `phase_config_changed` | in `if (mon_active && start_cntr)`. Also the reset values: `m_pcc=(1+0x8000)<<8` |
| `mM`:79 `(1+clk_div)*2**(dc_resn+1)` | `({16'd0,clk_div}+1) << (dc_resn+1)`, 32-bit wrap |
| `mM`:87-114 `send_item` | `if (iv)` block. `send_fa` / `send_ce` capture `first_activation` / `clk_elapsed` at the call |
| `mM`:99-108 phase | `PHASE_UNKNOWN` (`32'hFFFFFFFF`), or `div_cdp1(ce-2, cd) << (15-res)`, then `[15:0]`. `ce-2` wraps as uint |
| `mM`:122-131 reset | `always_ff` reset branch |
| `mM`:137-149 | `if (mon_active && start_cntr) ... else m_ce_n = m_ce_q + 1` |
| `mM`:151-196 | `if (m_mon_n)` edge path / idle path (`else if (m_ce_n >= m_pcs_n + m_pcc_n)`, 32-bit wrap) |
| `mM`:197-204 | `else` branch: clear counters, `pwm_prev = pwm`, `first_activation = 1` |
| `mM`:209-211 | `if (!mon_active) m_mon_n = 0` |
| `mI`:44-49 `get_duty_cycle` | `get_dc`: signed 32-bit `(act<<16)/period`. Overflow is reproduced. `/0` gives 0 (2-state) |

### master scoreboard

| original | port |
|---|---|
| `mS`:29 `SettleTime=4` | `SETTLE` |
| `mS`:300-304 `blink_state_untrusted` | `untrusted` |
| `mS`:358 `prev_item != null && !input_item.compare(prev_item)` | `s_prev_v_q && !prev_eq`. `prev_item` holds a handle to a distinct monitor object, so there is no aliasing; it is stored by value |
| `mS`:307-330 `synchronize_blink_state` | `synced` block |
| `mS`:437-499 `advance_blink_state` | function `advance`. `int_dc` is 17-bit and wraps mod 2^17 |
| `mS`:501-610 `generate_exp_item` | `generate_exp_item` block. `dc` defaults to 0 for a disabled channel (`mS`:508,521-524) |
| `mS`:579-585 | `e_per = (cd+1) << (r+1)`, `e_act = (dc[15:0] >> (15-r))*(cd+1)` |
| `mS`:596-609 | `s_fa` / `PHASE_UNKNOWN` / `pd & ~((1<<(15-r))-1)` |
| `mS`:372 `compare` | `mt` |
| `mS`:375-393 | `chk`. `!mt` sets `err` (`uvm_fatal`). Then `prev` is stored, or `sync=1` |
| `mS`:394-402 | `ign--`, `n_ignored++` |
| `mS`:158-175 pwm_en write | `if (en_tl && !en_tl_q)` block; Python `tl_write_pwm_en` |
| `mS`:177-199 cfg write | `if (cntr_en_tl && !cntr_en_tl_q)` block, `pc_*` registers; Python `tl_write_cfg` |
| `mS`:31-51 declarations | `always_ff` reset branch (the reset branch `mS`:410-431 is not modelled, §3.1) |

### earlgrey monitor and scoreboard (`pwm_checker_eg.sv`, `EarlgreyChecker`)

| original | port |
|---|---|
| `eM`:32-36 | `if (!mon_active) clear cnt/act` |
| `eM`:39-65 | edge logic. An item is produced only on a transition to the active level |
| `eM`:59-61, `eS`:436,444 | `phase_of(per, r) = ((per>>(r+1)) << (17-r))[15:0]`. `16-(r-1)` is 17 for r=0 (unsigned wrap) |
| `eI`:40-45 real `get_duty_cycle` | Python: IEEE double, then SV real-to-int rounding (ties away from zero). SV: exact rational round-half-up, debug only (see §5) |
| `eS`:238-240 | `s_isp in {1,2}`: generate, do not compare |
| `eS`:246-249 | `!(isc in {1,2})` and `E.act!=0` and `E.inact!=0` and `I.period==E.period` |
| `eS`:251 `uvm_error` | `err_n=1` (sticky; the sim would continue) |
| `eS`:265, 267 | saturating 2-bit decrements (only `==1` / `==2` is ever tested) |
| `eS`:280 `dc_mod` | `la = A > B` |
| `eS`:289-304 blink | as written |
| `eS`:310-389 heartbeat | as written. `initial_dc` is reduced to a nonzero flag (only its truth value is read at `eS`:313; it would wrap after 2^32 items) |
| `eS`:397-399 | `if (sub == X+1) isc = 2` (unconditional) |
| `eS`:402-417 overflow | 32-bit context for `A+1+((0xFFFF-A)/(Y+1))*Y`, truncated to `[15:0]` |
| `eS`:419-427 underflow | 17-bit `int_dc + Y + 1'b1`, then bit 16 cleared |
| `eS`:429-433 | `e_per`, `e_act` (= `high_cycles`), `e_inact` |

## 5. Abstractions and approximations

1. **Single channel, single clock.**
   * Earlgrey's monitor runs on the bus clock (`eT`:55), while the DUT runs on `clk_core`, with
     a ratio of 1 to 4 (earlgrey `dv/env/pwm_env_cfg.sv`:24-25,46-58).
   * The port assumes clk equals clk_core.
2. **`duty_cycle` is excluded from the comparison logic.**
   * Both items compute it as a pure function of fields that are also compared:
     * master: `(active_cnt, period)`
     * earlgrey: `(invert, active, inactive, period)`
   * So the 7-field `uvm_compare` equals the comparison of the other 6 fields. The SV still
     includes `dc` in `mt` and `prev_eq`.
   * The SV `item_dc`/`exp_dc` for earlgrey approximates the double-precision rounding. This
     affects debug output only.
   * `DEBUG_DC=0` ties the dc fields to 0 to remove the dividers.
3. **`invert` and `monitor_id` are always equal on both sides.** Monitor `cfg.invert` and
   scoreboard `invert` come from the same write; `monitor_id` is 0 on both sides.
4. **`SMALL_ARITH=1` (default).**
   * Division and multiplication by `clk_div+1` are specialised for `clk_div` from 0 to 3.
   * The `cfg_oob` output flags a violation.
   * `SMALL_ARITH=0` uses generic 32-bit operators.
   * All other arithmetic uses the original widths: int and uint are 32-bit wrap, int_dc is
     17-bit, and the SV context-width rules are applied per expression (see comments).
5. **Saturating counters.**
   * Earlgrey `ignore_start_pulse` and `ignore_state_change` are 2-bit saturating.
   * Earlgrey `initial_dc` is a 1-bit flag.
   * Master `ignore_state_change` is 3-bit (range 0 to 4).
   * These are exact for fewer than 2^31 items.
6. **Behaviour after `uvm_fatal`** (master) is don't-care. The port keeps processing, and
   `chk_err` stays 1.
7. **Not modelled:**
   * TL reads and the `DV_CHECK_EQ` read check (`mS`:263-269).
   * Alert checks in `cip_base_scoreboard`.
   * Coverage.
   * End-of-test `shutdown_dut` writes (`mV`:206-216). The trace is a prefix that ends before
     shutdown.
   * `regwen`.
8. **Earlgrey item phase with `int` period ≥ 2^31** (signed division in `eM`:59) is treated as
   unsigned. This is unreachable in practice.
9. **TL timing** (§2, §3.3).
   * A TL write's effect on the scoreboard is applied as a single event in the core-clock
     cycle given by the `*_tl` input. The harness chooses the skew relative to the core-domain
     signals.
   * The monitor-cfg assignments the sequence makes around that write are applied in the same
     cycle.
   * The TL clock domain itself is not modelled.

## 6. Behaviours that look like defects (HYPOTHESES, not findings)

Evidence key: [x] means it was reproduced with the Python port on real `pwm_core` RTL traces
(`rtl_harness/run_rtl.py`) or on a hand-made bad waveform.

### master

* **M1 (vacuity, small blink counts).**
  * While the scoreboard is not synchronized, every blink-phase change re-arms
    `ignore_state_change = SettleTime` (`mS`:568-571).
  * Items are ignored while it is above 0 (`mS`:375,394-402).
  * Synchronization needs a compared, matched `prev_item` (`mS`:358,387-390), and that never
    exists.
  * With `BLINK_EN=1` and X, Y ≤ about 1 to 3, the checker never compares anything and accepts
    a stuck or arbitrary output. [x] For blink X=Y=0 and X=Y=1: n_compared = 0, and a
    stuck-at-inactive or square-wave output is accepted.
* **M2 (blind start window).**
  * The first `SettleTime` (4) items after enable are ignored outright (`mS`:171,375,400).
  * Ignored items are not checked at all, not even the period.
* **M3 (resync absorbs deviations).** During the untrusted phase, any item that differs from the
  previous one is taken as a DUT blink transition. The scoreboard then rewinds or advances its
  state (`mS`:355-364, 307-330) instead of flagging it.
* **M4 (DUT-referenced start).**
  * Monitoring and all phase measurement start at the DUT-internal `clr_phase_cntr`
    (`mT`:61, `mM`:137). The phase constant `output_delay = 2` (`mM`:17) assumes the DUT's
    internal latency.
  * A DUT that never pulses `start_cntr` produces no items and is never checked.
  * A DUT that pulses it at the wrong time moves the checker's phase reference with it.
* **M5 (heartbeat with A == B, false alarm).** `dc_mod` is `LargeB` when `A == B`
  (`mS`:440,535), so the scoreboard predicts a ramp. [x] The real RTL trace (A=B=0x4000, htbt)
  hits `uvm_fatal`.
* **M6 (blink Y = 0 / short B phase, false alarm).** The expectation advances one item before
  the DUT (`mS`:568-574, comments `mS`:352-354). [x] A real RTL trace with X=5, Y=0 and
  clk_div=3 failed in random sampling. This shows up only for some configurations.
* **M7.** In the idle path (`mM`:179-196), the reported pulse cycle starts at
  `pulse_cycle_start + pulse_cycle_clks`. That point is relative to the last rising edge, not to
  the phase counter, so phase drift is only caught through the `phase` field at the next rising
  edge.
* **M8.** `get_duty_cycle` overflows the 32-bit signed `int` when `active_cnt ≥ 2^15`
  (`mI`:48). This is harmless because the field is redundant in the comparison (§5.2).
* **M9.** The scoreboard's `first_activation` clears on the first *expected* item with nonzero
  active time (`mS`:596-599). The monitor's clears on the first *observed* rising edge
  (`mM`:165-168). They can disagree on PhaseUnknown, but only inside the ignore window.
* **M10 (v2: synchronized while the channel is disabled, so no settle window after PWM_EN;
  false alarm).**
  * In the regression order, CFG(CNTR_EN=1) comes first. The monitor starts at `start_cntr`
    and reports idle items for the disabled channel.
  * These match the expectation "disabled: dc = 0, PhaseUnknown" (`mS`:521-524, 596-597).
  * After 4 ignored items the next one is compared. Because `channel_en == 0`, `mS`:391-393
    sets `synchronized = 1`.
  * The later PWM_EN write sets `ignore_state_change = 4` (`mS`:171), but `mS`:375 ignores it
    once `synchronized` is 1.
  * So the first, partial pulse cycle after enabling is compared strictly and raises
    `uvm_fatal` at `mS`:384:
    * the DUT has not yet asserted the output when the scoreboard (address phase) already
      expects duty A (observed active=0 / PhaseUnknown);
    * or the item is truncated (period mismatch).
  * [x] On real master RTL v2 traces this is the dominant rejection cause (§7.2).
* **M11 (D1: DUTY_CYCLE left at its reset value).** When A = B = 0x7fff, the DUTY_CYCLE
  `csr_update` is skipped (`CU`:137, `mV`:122-123). The scoreboard then predicts duty 0
  (`mS`:50, §3.1) while the DUT runs at 0x7fff: a false alarm, and a stuck-inactive output is
  accepted. This rests on code reading (§3.1).

### earlgrey_1.0.0

* **E1 (period filter).** Items whose observed period differs from the expected period are
  silently skipped (`eS`:248-249). Wrong frequency, missing pulses and merged pulses are never
  flagged. [x] A square wave of period 6 is accepted for every configuration tried.
* **E2 (no idle items, plus 0%/100% filter).**
  * The monitor only emits an item on a transition to the active level (`eM`:40-63), so a
    stuck output produces no items.
  * Expectations with active == 0 or inactive == 0 are skipped (`eS`:248).
  * [x] A stuck output is accepted in every configuration.
* **E3 (X = 0 disables all checking).**
  * `subcycle_cnt` starts at 1 and only moves in heartbeat mode.
  * `if (subcycle_cnt == X+1) ignore_state_change = SettleTime` (`eS`:397-399) is unconditional.
  * So when `BLINK_PARAM.X == 0`, every item is "settling", in every mode, including plain PWM.
    [x] n_compared = 0 for plain mode with X=0.
* **E4 (phase not checked).** Both the monitor (`eM`:59-61) and the scoreboard (`eS`:436) derive
  `phase` from the period alone. `PHASE_DELAY` is never used. Given the period filter, the phase
  fields are always equal.
* **E5 (channel enable ignored).**
  * `generate_exp_item` never reads `channel_en` (`eS`:271-446).
  * The monitor is only active when the sequence sets the PWM_EN bit (`eV`:54).
  * A disabled channel that toggles is never observed.
* **E6 (blind windows).**
  * The first 2 items are ignored (`eS`:35,238).
  * After every expected state change, the next 2 items are ignored. Since `ignore_state_change`
    is set inside `generate_exp_item`, this includes the item that triggered the change
    (`eS`:246,299,322,335,...).
* **E7 (non-fatal).** A mismatch raises `uvm_error` (`eS`:251), not `uvm_fatal`.
* **E8 (clock domain).**
  * The monitor counts bus clocks (`eT`:55), while the DUT runs on `clk_core`, which is up to
    4x slower (`pwm_env_cfg.sv`:24-25,46-58).
  * The observed period is then larger than predicted, so E1 filters these items.
  * Hypothesis: with a clock ratio other than 1, most comparisons are vacuous.
* **E9 (reset values not modelled).**
  * The scoreboard's `duty_cycle` starts at 0 instead of the RAL reset value 0x7fff
    (`eS`:41, compare `pwm.hjson` resval).
  * `csr_update` skips the write when the configured value equals the reset value (`CU`:137).
  * With A=B=0x7fff, every expected item has active == 0 and is filtered. [x] n_compared = 0.
* **E10 (heartbeat model).**
  * The overflow branch "restores" `int_dc` with an ad-hoc formula (`eS`:408-415).
  * Overflow and underflow force `blink_state` (`eS`:416,426).
  * `initial_dc` gating (`eS`:313) differs from the master model.
  * [x] The real eg RTL triggers `uvm_error` in heartbeat configurations with A=0 or
    A=0xffff (Y=0x3fff) in random sampling. These are false-alarm candidates.
* **E11.** `get_duty_cycle` uses `inactive_cnt` when `invert` is set (`eI`:42), even though the
  counts are already polarity-normalised by the monitor. This is harmless (§5.2).
* **E12.** The monitor's `pwm_prev` starts at 0 and is never re-initialised (`eM`:28). With
  invert=1, the first sample is seen as an edge. Only the first (ignored) item is affected.

## 7. Cross-check and real-RTL v2 runs

### 7.1 Python vs SV, and v1 equivalence

Run with:
`python3 checker_models/xcheck/xcheck.py --n 300 --rtl 40 --seed 21`

The script needs Verilator 5. `xcheck_tb.sv` is generated by `xcheck.py --regen-tb`.

**(a) SV vs Python**, for both versions and four SV parameter sets:

| set | `SMALL_ARITH` | `DEBUG_DC` | `CSR_UPDATE_SKIP` |
|---|---|---|---|
| P0 | 1 | 1 | 1 |
| P1 | 0 | 1 | 0 |
| P2 | 1 | 0 | 0 |
| P3 | 0 | 0 | 1 |

* `clk_div` is drawn up to 7 (15% of configs). The `SMALL_ARITH=1` sets are skipped when
  `clk_div > 3`.
* `dc_a = dc_b = 0x7fff` is drawn 12% of the time, so both skip settings are exercised.
* Compared per run: final `chk_err`, first-error cycle, `n_compared`, `n_ignored`, and the
  full item stream (cycle, item fields, expectation fields, checked flag). The earlgrey debug
  duty cycle is tallied separately.
* Stimulus: v1 and v2 closed-loop ideal, mutant and random traces, plus real master/eg RTL
  traces in v1 and v2 (TL skew 0 to 8) and their mutants.

**(b) v1 equivalence.** Each v1 trace is mapped through `v1_tl_columns` for each
(version, `ACTIVE_FROM_RESET`). Two checks:

* new SV (master P1, eg P0) equals the frozen v1 SV;
* new Python equals the frozen v1 Python.

Results:

| run | (a) agree | (a) items | (b) agree |
|---|---|---|---|
| seed 21, n=300, rtl=40 | 39604/39604 runs | 1,427,490 | 3688/3688 |

The earlgrey debug duty-cycle differed in 0 items. In earlier v1-only runs (seed 7: 6894/6894
runs, 275,397 items) it differed in 3 items, where double-precision rounding differs from
exact rounding. This field is not used by `chk_err`.

### 7.2 Python master port on real master RTL, v2

Run with:
`python3 checker_models/xcheck/v2_rtl_sweep.py --per-cell 25 --seed 5`

Setup:

* 1500 cycles per trace.
* `cntr_en_at` 6 to 14; PWM_EN written 1 to 80 cycles after `cntr_en`.
* `en_tl` and `cntr_en_tl` rise `skew` cycles before the core-domain rise.
* Configs are random within each mode: `clk_div` ≤ 3, `dc_resn` ≤ 3.

Accepted / total:

| mode | skew 0 | skew 2 | skew 4 | skew 8 |
|---|---|---|---|---|
| plain | 23/25 | 18/25 | 23/25 | 22/25 |
| blink | 23/25 | 20/25 | 18/25 | 19/25 |
| heartbeat | 19/25 | 21/25 | 21/25 | 23/25 |

All 50 rejections are `uvm_fatal` at `mS`:384 (the only master rejection point):

| count | situation at the fatal | mismatching fields |
|---|---|---|
| 38 | synchronized before enable (M10); observed PhaseUnknown / active 0 vs expected duty A. 35 of these hit the first item after enable; 3 hit items 4, 7 and 14 | active, inactive, phase |
| 8 | synchronized (M10); first item after enable is a truncated pulse cycle | period, active |
| 2 | synchronized; later item, active 0 observed vs expected nonzero | active, inactive |
| 1 | unsynchronized; resync (`mS`:358-364) on this item, then mismatch | active, inactive |
| 1 | synchronized; expected PhaseUnknown, observed a pulse (heartbeat) | active, inactive, phase |

Every one is a candidate checker false alarm or a port error; none has been filtered. The same
sweep on the earlgrey port with eg RTL (15 per cell) accepted 177/180. The 7 rejections are all
`eS`:251 `uvm_error` with active/inactive mismatches (6 heartbeat, 1 blink).
