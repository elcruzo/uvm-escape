### Description

#### Summary

The PWM DV scoreboard can raise `uvm_fatal` "PWM :: Channel = [n] did not MATCH" although the DUT output is correct, when a channel is enabled through `PWM_EN` after the scoreboard has already processed five idle pulse cycles for that channel since `CFG.CNTR_EN` was set.
The fifth idle item sets `synchronized[channel]`; the later `PWM_EN` write re-arms `ignore_state_change` but leaves `synchronized` set, so the settle window intended for a newly enabled channel is bypassed and pulse cycles that precede the DUT-side enable are compared against the enabled-channel expectation.
This was found by analysis and confirmed by running the unmodified monitor and scoreboard classes in a reduced Verilator environment; it has **not** been reproduced in the full dvsim bench, and by our estimate the existing regression reaches it only rarely (details and limitations below).

#### Affected code

- Commit: `d19cc6e43ed1cd0756fa574c2fc1fa9259a2bdbd` (master, 2026-11-23).
- File: `hw/ip_templates/pwm/dv/env/pwm_scoreboard.sv.tpl`.
  All line numbers below refer to this template file. They are identical in the rendered `pwm_scoreboard.sv` (the two differ only in 17 substitutions of `${module_instance_name}`, none of which adds or removes a line), so they also match the `pwm_scoreboard.sv(NNN)` locations in simulation logs.

| Lines | Code | Role |
|---|---|---|
| [29](https://github.com/lowRISC/opentitan/blob/d19cc6e43ed1cd0756fa574c2fc1fa9259a2bdbd/hw/ip_templates/pwm/dv/env/pwm_scoreboard.sv.tpl#L29), 46 | `SettleTime = 4`; `ignore_state_change` initialised to it | Four items are ignored before checking starts |
| [158-175](https://github.com/lowRISC/opentitan/blob/d19cc6e43ed1cd0756fa574c2fc1fa9259a2bdbd/hw/ip_templates/pwm/dv/env/pwm_scoreboard.sv.tpl#L158-L175) | `"pwm_en"` case of `process_tl_access` | Sets `channel_en` (160), re-arms `ignore_state_change` (171); does not touch `synchronized` |
| [192](https://github.com/lowRISC/opentitan/blob/d19cc6e43ed1cd0756fa574c2fc1fa9259a2bdbd/hw/ip_templates/pwm/dv/env/pwm_scoreboard.sv.tpl#L192) | `synchronized = '0;` in the `"cfg"` case | The only place where `synchronized` is cleared |
| [375](https://github.com/lowRISC/opentitan/blob/d19cc6e43ed1cd0756fa574c2fc1fa9259a2bdbd/hw/ip_templates/pwm/dv/env/pwm_scoreboard.sv.tpl#L375) | `if (synchronized[channel] \|\| ignore_state_change[channel] <= 0)` | Decides whether an item is compared |
| [384](https://github.com/lowRISC/opentitan/blob/d19cc6e43ed1cd0756fa574c2fc1fa9259a2bdbd/hw/ip_templates/pwm/dv/env/pwm_scoreboard.sv.tpl#L384) | `` `uvm_fatal(`gfn, ... "did not MATCH" ...) `` | The reported failure |
| [387-393](https://github.com/lowRISC/opentitan/blob/d19cc6e43ed1cd0756fa574c2fc1fa9259a2bdbd/hw/ip_templates/pwm/dv/env/pwm_scoreboard.sv.tpl#L387-L393) | `if (channel_en[channel] && channel_param[channel].BlinkEn) ... else synchronized[channel] = 1'b1;` | Sets `synchronized` for a channel that is disabled (or not blinking) |

Related code: `hw/dv/sv/pwm_monitor/pwm_monitor.sv` lines 135-136 and 179-196 (the monitor emits one idle item per pulse cycle for a disabled channel once the phase counter runs; `pwm_base_vseq.sv.tpl` lines 86-88 activate the monitors on `CNTR_EN`, by design).

#### Mechanism

1. `CFG` is written with `CNTR_EN=1` while the channel is disabled. Line 192 clears `synchronized`; `ignore_state_change[ch]` is 4.
2. The monitor emits one idle item per pulse cycle (`active_cnt=0`, phase unknown). The scoreboard ignores the first four (line 375 false; line 400 decrements).
3. The fifth idle item is compared against the disabled-channel expectation (lines 521-524) and matches. Because `channel_en[ch]` is 0, the `else` branch at line 392 sets `synchronized[ch] = 1`.
4. `PWM_EN` is written with the channel's bit set. Line 160 sets `channel_en[ch]`, lines 165-167 initialise the prediction state, line 171 sets `ignore_state_change[ch] = SettleTime`. `synchronized[ch]` remains 1.
5. For the next item, line 375 is true through `synchronized[ch]`, so the re-armed settle window has no effect. The expectation is now that of an enabled channel.
6. The scoreboard processes the `PWM_EN` write at the TL-UL address phase, whereas the DUT's `pwm_en` field changes only after the register CDC. Any pulse cycle that completes in between is still idle at the pin. It is compared against the enabled expectation, mismatches on `duty_cycle`/`active_cnt`, and line 384 fires.

When `PWM_EN` is written before the fifth item (the case in the existing sequences for all but the fastest counter settings), step 3 does not happen, `synchronized` stays 0, and the four items after the enable are ignored as intended.

#### Trigger condition

All of:

1. The phase counter is running and the channel is disabled.
2. The scoreboard processes five items for that channel since reset or the last `PWM_EN` write (four are ignored, the fifth is compared and sets `synchronized`), with no `CFG` write after the fifth. In the existing sequences the monitors start with `CNTR_EN`, so this means five items after the `CFG` write.
3. It then processes a `PWM_EN` write that enables the channel.
4. The enabled channel's expected item differs from an idle item, for example plain mode with a non-zero active count (`DUTY_CYCLE.A >= 0x8000` when `DC_RESN=0`). With an expected active count of zero no mismatch arises.
5. At least one item that does not yet show the enabled output is processed after the write.

In terms of timing, with `P = (CLK_DIV+1) * 2^(DC_RESN+1)` core cycles per pulse cycle and `L` the latency in core cycles from a TL-UL address phase to the core-domain register update, condition 2 requires the `PWM_EN` address phase to follow the `CFG` address phase by at least `5P + 3 + L` core cycles. From reading `prim_reg_cdc` and the generated `pwm_reg_top` we derive `L = 3`, or `3..4` with `+cdc_instrumentation_enabled=1`; this has not been simulated. For `P = 2` this gives 16 to 17 core cycles, and since `L` exceeds one pulse cycle, condition 5 always holds. For larger `P`, whether a rejection follows above the threshold depends on where in the pulse cycle the enable lands.

#### Minimal scenario in the block-level bench

`CLK_DIV=0`, `DC_RESN=0` (pulse cycle of 2 core clocks), channel 0 in plain mode with `DUTY_CYCLE_0.A=0x8000`, not inverted, phase delay 0. Write `CFG` with `CNTR_EN=1`, wait at least about 17 core clock cycles (40 below, for margin), then write `PWM_EN=1`.

The following directed sequence expresses this in the style of `pwm_smoke_vseq`, using only tasks of `pwm_base_vseq`. **It is untested: we do not have access to a simulator that runs the dvsim bench, so it has been neither compiled nor run there.** It would also need the usual entries in `pwm_vseq_list.sv.tpl`, `pwm_env.core.tpl` and `pwm_sim_cfg.hjson.tpl`. Class names are shown as rendered with `module_instance_name=pwm`.

```systemverilog
// UNTESTED in the dvsim bench (not compiled, not run). Directed late-enable scenario.
class pwm_late_enable_vseq extends pwm_base_vseq;
  `uvm_object_utils(pwm_late_enable_vseq)

  extern function new (string name="");
  extern virtual task body();
endclass : pwm_late_enable_vseq

function pwm_late_enable_vseq::new (string name = "");
  super.new(name);
endfunction

task pwm_late_enable_vseq::body();
  // plain mode: no blinking, no heartbeat, no phase delay
  param_reg_t pwm_param = '0;

  // disable all channels
  set_ch_enables(32'h0);

  // channel 0: 50% duty cycle
  set_duty_cycle(.channel(0), .A(16'h8000), .B(16'h8000));
  set_blink(.channel(0), .X(0), .Y(0));
  set_param(0, pwm_param);
  set_ch_invert('0);

  // fastest phase counter: one pulse cycle = (CLK_DIV+1) * 2^(DC_RESN+1) = 2 core clock cycles
  set_cfg_reg(.ClkDiv(0), .DcResn(0), .CntrEn(1));

  // Leave channel 0 disabled for well over five pulse cycles, so that the scoreboard has
  // compared at least one idle item for it (the threshold is about 17 core clock cycles).
  cfg.clk_rst_core_vif.wait_clks(40);

  // enable channel 0
  set_ch_enables(32'h1);

  // add some run time so we get some pulses
  cfg.clk_rst_vif.wait_clks(1000);
  shutdown_dut();
endtask
```

#### Expected and actual behaviour

- Expected: the test passes. The DUT output is idle until the enable reaches the core domain and is then a 50% pulse train with a period of 2 core clocks, aligned to the shared phase counter. `hw/ip_templates/pwm/doc/theory_of_operation.md` allows enabling a channel while the counter runs (line 135: changes to `PWM_EN` "have no effect on the *timing* of the pulses"; lines 169-171 describe re-enabling outputs with a single `PWM_EN` write) and, at line 137, leaves at most the shape of the following pulse unspecified.
- Actual (in the reduced environment described below; predicted, not observed, for the dvsim bench): `UVM_FATAL pwm_scoreboard.sv(384) ... PWM :: Channel = [0] did not MATCH`, raised on the first item after the `PWM_EN` write. That item is a wholly idle pulse cycle that ended before the enable took effect in the DUT; the comparison fails on `duty_cycle` (0 observed, 0x8000 expected).

#### How this was found and what has / has not been verified

Found by:

- Bounded model checking of a formal port of this scoreboard and monitor against the unmodified `pwm_core`/`pwm_chan` RTL, searching for a rejection of the design. The port is our own re-implementation and is not part of the evidence below.

Verified:

- The **unmodified** `pwm_monitor.sv`, `pwm_item.sv` and `pwm_scoreboard.sv` (rendered from the template at the commit above by substitution only) were compiled with Verilator 5.050 and the Accellera IEEE 1800.2-2020 UVM library, and driven with pin traces of channel 0 produced by simulating the unmodified `pwm_core`. They raise the fatal at line 384 in the scenario above. A reproducer with exact commands and its output is at https://gist.github.com/elcruzo/157f6af56a69a8cf09173caa1521e1f0.
- In that environment the following are the real OpenTitan sources: `dv_base_scoreboard`, `dv_base_env_cfg`, `dv_base_reg` and the rest of `dv_base_reg_pkg`, `dv_utils_pkg`, `dv_macros.svh`, and the reggen-generated RAL.
- In a sweep of 990 runs (six configurations, enable delays of 0 to 10 pulse cycles, `L` from 0 to 4), all 247 rejections occurred in runs meeting the `5P + 3 + L` condition and none in the 627 runs not meeting it. At `P = 2` with `L` of 3 or 4, all 8 runs meeting the condition were rejected. Every trace is the output of the unmodified `pwm_core`; a reference model that we wrote from the documentation reports no specification violation in any of them.
- The step-by-step mechanism above was checked against the UVM log of a failing run.

Not verified, and limitations:

- **Not reproduced in the full dvsim bench.** No commercial simulator was available to us.
- The reduced environment replaces `cip_base_pkg`, `tl_agent_pkg`, `csr_utils_pkg`, `clk_rst_if`, `pwm_env_cfg`, `pwm_env_cov`, `pwm_env` and the virtual sequences with small stand-ins. There is no TL-UL traffic: the testbench calls `process_tl_access` for the address and data channel of each write directly, at a chosen clock cycle. It instantiates one monitor (channel 0) and issues one `PWM_EN` write.
- The traces come from `pwm_core` driven at its `reg2hw` port. `pwm_reg_top`, the TL-UL adapter and the register CDC are not simulated. The value of `L`, and therefore the 16 to 17 cycle threshold, comes from reading the source.
- We have not seen this failure in any upstream regression result, and have not looked for one.
- The reproducer's testbench holds reset from time zero, so the scoreboard's reset branch in `compare_trans` executes, and it issues every register write. With the start-up we believe the real bench has (that branch not executed in a single-reset run; `csr_update` skipping writes that leave the mirror unchanged), the verdict of every one of the 990 runs is unchanged.

#### Reachability by the existing regression (estimate)

By reading the sequences, the TL agent delay settings and the clock ratio constraint (`clk_scale`), the gap between the `CFG` and `PWM_EN` address phases appears to be at most about 24 core cycles and typically about 7. On that basis only `CLK_DIV=0, DC_RESN=0` can reach the threshold, and only in the upper tail of the write-to-write latency. Our estimate is about 5e-5 per seed, or about 0.01 expected false failures per nightly run (range 0.002 to 0.03, that is one per roughly 30 to 500 nightly runs). `pwm_smoke_vseq` (`P = 44`) does not reach it.

This is an order-of-magnitude figure. Its constants were read from source and not measured, and it may be wrong in either direction. The staggered-enable branch of `pwm_phase_vseq` (`sync_start=0`, six consecutive `PWM_EN` writes) may be more exposed, because a channel that is still disabled becomes `synchronized` if five items fall within one of the gaps between those writes; we assessed that path by reading only.

The practical consequence, if the analysis holds, is an occasional seed-dependent false failure at the fastest counter setting, and a false failure in any future directed test that enables a channel late.

#### Suggested fix (a suggestion only)

Clear `synchronized` for a channel when a `PWM_EN` write enables it, so that the re-armed settle window applies:

```diff
--- a/hw/ip_templates/pwm/dv/env/pwm_scoreboard.sv.tpl
+++ b/hw/ip_templates/pwm/dv/env/pwm_scoreboard.sv.tpl
@@ -165,6 +165,7 @@
             blink_cnt[ii] = blink[ii].X;
             blink_state[ii] = CycleA;
             int_dc[ii] = duty_cycle[ii].A;
+            synchronized[ii] = 1'b0;
           end
           // Alas we presently must ignore the first couple of items because the PWM configuration
           // is set up with an arbitrary phase relationship to the shared phase counter.
```

**This change is untested in the dvsim bench.** We evaluated it only in the reduced environment, by replaying the same 990 runs with the unmodified and the changed scoreboard:

| Runs (unmodified scoreboard) | Count | With the change |
|---|---|---|
| Rejected; our reference model reports nothing | 217 | 217 accepted |
| Rejected; blink mode; our reference model flags blink alignment that the documentation leaves unspecified | 30 | 30 accepted |
| Accepted, trigger condition not met | 627 | 627 accepted, number of compared items unchanged in every run |
| Accepted, trigger condition met, plain mode | 96 | 96 accepted, exactly 4 fewer items compared per run (the settle window after the enable) |
| Accepted, trigger condition met, blink mode (`X=3, Y=3`) | 20 | 20 accepted, 21 fewer items compared per run (see caveat 1) |

No previously accepted run is rejected. In four spot checks in plain mode (one pulse removed or stretched in the trace, well after a late enable) the changed scoreboard reported the mismatch in three. The fourth, a stretched pulse at `P = 2`, is not reported by the unmodified scoreboard either when the channel is enabled early, so we do not attribute it to the change.

Caveats:

1. In the one blink configuration we ran (`BLINK_PARAM.X=3, Y=3`), the changed scoreboard compares no item after a late enable. This is what the unmodified scoreboard does for that configuration whenever the trigger condition is not met (0 items compared in 115 of 115 such runs; `ignore_state_change` appears to be re-armed at line 571 in every blink phase before it reaches zero). So for blink mode with small `X`/`Y`, the change removes the rejection by returning to that existing behaviour, not by checking the late-enabled pulses. This applies to all 65 blink runs that meet the trigger condition: 15 of the 217, the 30, and the 20 of the last row.
2. The evaluation uses one channel and one `PWM_EN` write. Multi-channel behaviour, including the staggered enables of `pwm_phase_vseq`, was not exercised.
3. The change does not address the scoreboard/DUT skew on *disabling* a channel that the comment in `pwm_base_vseq::shutdown_dut` describes.

The maintainers will know better whether clearing `synchronized` here fits the intended synchronisation scheme, or whether the settle window should instead be tied to the DUT-side enable.

#### Minor observation

The comment above `SettleTime` (lines 25-28) already notes that the monitors respond to the phase counter rather than to the channel enable, and that with `ClkDiv=0, dcResn=0` "the first blink phase can be up to 4 pulse cycles out". This report may therefore describe a known limitation of the environment rather than an oversight; the specific point added here is that after five idle items the four-item window is not applied at all, because `synchronized` is still set.

---

Disclosure: this analysis was carried out with AI assistance (Claude). The reproducer output and the numbers above come from actual tool runs, and the line references were checked against the commit cited.

Reported by Ayomide Caleb Adekoya. Reproducer (Verilator >= 5.0 and Python 3 only): https://gist.github.com/elcruzo/157f6af56a69a8cf09173caa1521e1f0.
