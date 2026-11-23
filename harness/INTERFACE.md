# Conformance harness interface (v1, single channel)

All formal models in this repo are **single-channel, synthesizable SystemVerilog** (Yosys/SBY
compatible: no classes, no `$display` dependence, no X-dependence; `default_nettype none`) and share
this port list so they can be composed in one product machine.

## Scenario modelled in v1

1. Reset (`rst_n` low for >=1 cycle), then all configuration below is applied and held **constant**
   for the rest of the trace (no mid-run register writes in v1).
2. `cntr_en` is the core-clock-domain, already-synchronised `CFG.CNTR_EN`. It is low after reset,
   rises exactly once at a free cycle, and then stays high.
3. The checker's "TL writes" (cfg, pwm_en, invert, pwm_param, duty_cycle, blink_param) are deemed to
   have happened in the order: duty_cycle, blink_param, pwm_param, invert, pwm_en, cfg(CNTR_EN=1)
   strictly before `cntr_en` rises.

## Common ports

```
input  logic        clk,
input  logic        rst_n,
// static configuration (constant after reset)
input  logic [15:0] clk_div,      // CFG.CLK_DIV  (harness constrains to small values)
input  logic [3:0]  dc_resn,      // CFG.DC_RESN
input  logic        en,           // PWM_EN.EN_0
input  logic        invert,       // INVERT.INVERT_0
input  logic [15:0] phase_delay,  // PWM_PARAM_0.PHASE_DELAY_0
input  logic        blink_en,     // PWM_PARAM_0.BLINK_EN_0
input  logic        htbt_en,      // PWM_PARAM_0.HTBT_EN_0
input  logic [15:0] dc_a,         // DUTY_CYCLE_0.A_0
input  logic [15:0] dc_b,         // DUTY_CYCLE_0.B_0
input  logic [15:0] blink_x,      // BLINK_PARAM_0.X_0
input  logic [15:0] blink_y,      // BLINK_PARAM_0.Y_0
// dynamic
input  logic        cntr_en,      // synchronised CFG.CNTR_EN (rises once)
input  logic        start_cntr,   // DUT-reported phase-counter start pulse (master tb: `clr_phase_cntr`)
input  logic        pwm           // observed output pin cio_pwm_o[0]
```

## Model-specific outputs

* Spec oracle (`spec/`): `output logic spec_viol` (sticky: some requirement violated so far),
  `output logic [N-1:0] req_viol` (sticky, one bit per numbered requirement), and
  `output logic exp_pwm` / `output logic exp_valid` (the spec-predicted pin value, when determined).
* Checker models (`checker_models/`): `output logic chk_err` (sticky: the real UVM scoreboard
  would have raised `uvm_error`/`uvm_fatal` by now), `output logic [31:0] n_compared`,
  `output logic [31:0] n_ignored`, `output logic item_valid` (monitor emitted an item this cycle).

## Queries (harness/)

* **Unsound (escape)**: reachable `spec_viol && !chk_err` at the final step, with the first
  violation at least K cycles before the end (so it is not just "not yet checked").
* **Incomplete (false alarm)**: reachable `chk_err && !spec_viol`.

## Sampling convention (added after self-review; binding for all components)

Trace line *i* holds the signal values **during** core-clock cycle *i*, i.e. after the rising edge
that starts cycle *i* has updated all flops (and, for `start_cntr`, after combinational settling).
A synchronous model clocked on the same clock therefore **reads line *i* at the rising edge that
ends cycle *i***. A UVM clocking block with default input skew samples exactly these values, so a
synthesizable port needs no extra delay register for `pwm`/`start_cntr`. `cntr_en` on line *i* is
`CFG.CNTR_EN.q` during cycle *i*; in the real DUT `start_cntr` (= `clr_phase_cntr`) is 1 on the
first line where `cntr_en` is 1.

## Known limitation of v1 (see docs/SELF_REVIEW_01.md, E2)

v1 writes the channel registers and PWM_EN *before* the counter is enabled. No regression sequence
does this: all of them set PWM_EN=1 after CFG.CNTR_EN=1. v1 results describe a
"config-before-enable" usage only.

## v2 (planned): free PWM_EN time

`en` becomes a per-cycle signal (`PWM_EN.EN_0.q` in the core domain) that rises once, at a free
cycle before or after `cntr_en`; the checker model additionally takes `en_tl`, the cycle at which
the scoreboard observes the TL write (earlier than or equal to the core-domain change, bounded
skew). Trace lines gain two columns: `<cntr_en> <start_cntr> <pwm> <en> <en_tl>`.
