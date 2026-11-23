# PWM checker ports: fidelity notes

Files:

* `pwm_checker_master.sv` and `pwm_checker_eg.sv` are the synthesizable ports (Yosys 0.71
  `read_verilog -sv -formal; prep`).
* `pwm_checker_model.py` is the stdlib Python port of the same checkers. Use
  `run(version, cfg, trace)` or `run(version, Trace|path)`.
* `xcheck/xcheck.py` and `xcheck/xcheck_tb.sv` cross-check the Python port against the SV
  port, using Verilator 5.

Sources (citations below use these prefixes):

| prefix | file |
|---|---|
| `mM` / `eM` | `artifacts/opentitan_pwm/{master,earlgrey_1.0.0}/pwm_monitor/pwm_monitor.sv` |
| `mI` / `eI` | `.../pwm_monitor/pwm_item.sv` |
| `mS` / `eS` | `.../dv/env/pwm_scoreboard.sv` |
| `mV` / `eV` | `.../dv/env/seq_lib/pwm_base_vseq.sv` |
| `mT` / `eT` | `.../dv/tb.sv` |
| `CU` | `third_party/opentitan/hw/dv/sv/csr_utils/csr_utils_pkg.sv` (master) |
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

| item | master | earlgrey |
|---|---|---|
| `cfg.clk_div`, `cfg.resolution` | `set_cfg_reg` (`mV`:83-89), equal to CFG | `resolution` only (`eV`:32-34) |
| `cfg.invert` | `set_ch_invert` (`mV`:108-110) | `eV`:46-48 |
| `cfg.active` | **CNTR_EN** (`mV`:88) | **PWM_EN bit** (`eV`:51-56) |
| `start_cntr` | DUT-internal `clr_phase_cntr` (`mT`:61) | none: `pwm_if` has no `start_cntr` (`eT`:55) |
| monitor clock | `clk_core` (`mT`:61) | **TL bus clock `clk`** (`eT`:55) |

The ports read the monitor's `clk_div`, `resolution` and `invert` from the static config inputs.

`cfg.active` is controlled by the parameter `ACTIVE_FROM_RESET`:

* 1 (default): active from the first post-reset cycle.
* 0: active from the first cycle with `cntr_en=1`, which is the latest point consistent with
  "writes strictly before `cntr_en` rises".
* For earlgrey, `active` is also gated by `en`.

## 3. TL writes (INTERFACE v1 order) and the scoreboard initial state

The order is duty_cycle, blink_param, pwm_param, invert, pwm_en, cfg. These writes run after
the scoreboard's reset branch (`mS`:410-431). Earlgrey has no reset branch; it uses the field
initialisers at `eS`:28-43.

**master**

| write | effect | modelled |
|---|---|---|
| duty_cycle (`mS`:223-228), `csr_update` | `duty_cycle.A/B` | read from `dc_a`/`dc_b` |
| blink_param (`mS`:231-236), `csr_update` | `blink.X/Y` | read from `blink_x`/`blink_y` |
| pwm_param (`mS`:210-220), `csr_update` | `PhaseDelay`, `HtbtEn`, `BlinkEn` | inputs |
| invert (`mS`:201-207), `csr_wr` | `invert` | input |
| pwm_en (`mS`:158-175), `csr_wr` | if `en` rises: `blink_cnt=X`, `blink_state=A`, `int_dc=A`; always `ignore_state_change=4` | **separate step** `tl_pwm_en_wr`, applied in the first post-reset cycle (`en_wr_done_q`); Python `tl_write_pwm_en()` |
| cfg (`mS`:177-199), `csr_update`, never skipped because CntrEn goes 0 to 1 | `phase_cfg <= (ClkDiv, DcResn)` (gated by CntrEn rising, `mS`:182); `first_activation=1`; `synchronized=0`; `prev_item=null` | reset values |

* The pwm_en write and the cfg write touch disjoint state. Applying pwm_en after the folded cfg
  write is therefore equivalent to the v1 order, and it can be moved for v2.
* `csr_update` skips a write whose value equals the mirror (`CU`:137). For master, every
  skippable value equals the scoreboard's reset-branch value, so skipping changes nothing.

**earlgrey**

| write | effect | notes |
|---|---|---|
| duty_cycle (`eS`:160-171) | A, B | **Skipped when `{B,A}` equals the RAL reset value `0x7fff7fff` (`CSR_UPDATE_SKIP=1`).** The scoreboard then keeps its uninitialised `0/0`. |
| blink_param (`eS`:173-185) | X, Y; `blink_cnt = X` | A skipped write (X=Y=0) is equivalent |
| pwm_param (`eS`:142-158) | | A skipped write (all 0) is equivalent |
| invert (`eS`:134-140) | | |
| pwm_en (`eS`:106-123) | if `en`: `blink_state = CycleA` | separate step |
| cfg (`eS`:125-132) | `channel_cfg <= ClkDiv, DcResn` (not gated) | |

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
9. **`ACTIVE_FROM_RESET`** (see §2). With `ACTIVE_FROM_RESET=1`, earlgrey's monitor `resolution`
   already equals `dc_resn`. In the original, it is still 0 between the pwm_en write and the cfg
   write (`eV`:32-34). This only matters if `pwm` toggles before the counter is enabled.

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

## 7. Cross-check (Python vs SV)

Run with:
`python3 checker_models/xcheck/xcheck.py --n 1000 --rtl 150 --seed 7 [--afr 0|1]`

The script needs Verilator 5. It compares, per trace and per version:

* final `chk_err`
* the cycle of the first error
* `n_compared` and `n_ignored`
* the full item stream: cycle, all item fields, all expectation fields, and the checked flag

Stimulus classes:

* ideal: a closed loop driven by the scoreboard's own expectation
* mutant: ideal traces with bit flips, stretches and extra `start_cntr` pulses
* random
* real master and eg RTL traces, plus mutants of them

Results:

| run | trace-runs | items | disagreements |
|---|---|---|---|
| seed 7, `ACTIVE_FROM_RESET=1` | 6894 | 275,397 | 0 |
| seed 11, `ACTIVE_FROM_RESET=0` | 2646 | 104,220 | 0 |

In the seed 7 run, the earlgrey debug duty_cycle differed in 3 items, where the double-precision
rounding differs from exact rounding. This field is not used by `chk_err`.
