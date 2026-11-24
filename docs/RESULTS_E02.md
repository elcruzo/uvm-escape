# Results E02 — The master PWM scoreboard rejects correct RTL when a channel is enabled late

Date: 2026-11-23. Status: **replay-confirmed on the real UVM classes; under independent audit.**

## 1. Objective

Test the hypothesis, raised by the checker port's sweep of real RTL traces, that the current
(master) OpenTitan PWM scoreboard raises a fatal mismatch on correct design behaviour when
`PWM_EN` is written several pulse cycles after `CFG.CNTR_EN`. This is the *incomplete* direction
of checker conformance: the checker rejects behaviour the specification permits.

## 2. Method

| Role | Artifact | Provenance |
|---|---|---|
| Design | `pwm_core`, `pwm_chan` (lowRISC/opentitan@d19cc6e4), simulated with Verilator | Unmodified RTL |
| Checker | `pwm_monitor.sv`, `pwm_item.sv`, `pwm_scoreboard.sv` executed by `harness/replay` | Unmodified class source, compiled with the Accellera UVM library (IEEE 1800.2-2020, Verilator's maintained copy) and the OpenTitan `dv_base_*` classes of the same commit; the CIP scoreboard base, TL items, `csr_utils`, clock interface and env config are stubs |
| Oracle | `spec/pwm_spec_model.py` (documentation-only, audited, two verdict layers) | Independent of the checker |

Procedure (`experiments/e02_late_enable.py`):

1. All channel registers are written before the counter starts; `CFG.CNTR_EN` rises at cycle 12.
2. `PWM_EN` takes effect in the core domain `idle` whole pulse cycles plus `k` core cycles after
   the first pulse-cycle boundary at the pin (`idle` in {0,1,2,3,4,5,6,8}; four values of `k` per
   period).
3. The scoreboard observes each register write `skew` core cycles before the core-domain register
   changes (`skew` in {0,1,2,4}), modelling the TL-UL address phase preceding the CDC'd update.
4. Five configurations: four plain-mode and one blink-mode. 640 runs in total.
5. A run is a **false alarm** when the oracle reports neither a specification violation nor a
   deviation from a specification-silent default, and the real scoreboard reports
   `uvm_error`/`uvm_fatal`.

Command: `python3 experiments/e02_late_enable.py` (writes `results/e02_late_enable.json` and the
traces under `results/e02_traces/`).

## 3. Results

### 3.1 Totals

| Quantity | Count |
|---|---|
| Runs | 640 |
| Traces with a specification violation (oracle) | 0 |
| Traces rejected by the real scoreboard | 115 |
| of which false alarms (no violation, no silent-default deviation) | **99** |
| of which rejected with a silent-default deviation (blink alignment S-04/S-05) | 16 |

Every rejection is the same report: `uvm_fatal` "PWM :: Channel = [0] did not MATCH"
(`pwm_scoreboard.sv:384`).

### 3.2 Dependence on the enable time

False alarms per 20 runs:

| Idle pulse cycles before `PWM_EN` | skew 0 | skew 1 | skew 2 | skew 4 |
|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 |
| 1 | 0 | 0 | 0 | 0 |
| 2 | 0 | 0 | 0 | 0 |
| 3 | 0 | 0 | 0 | 0 |
| 4 | 0 | 0 | 0 | 0 |
| 5 | 3 | 3 | 2 | 1 |
| 6 | 7 | 9 | 13 | 15 |
| 8 | 7 | 9 | 13 | 17 |

### 3.3 Dependence on the configuration

| Configuration | False alarms of 128 |
|---|---|
| Plain, 50% duty, period 4 | 19 |
| Plain, 25% duty, period 8 | 14 |
| Plain, 50% duty, period 8, phase delay 1/4 | 41 |
| Plain, 50% duty, period 4, inverted | 19 |
| Blink, A = 50%, B = 25%, X = 3, Y = 3 | 6 |

### 3.4 Smallest example

`results/e02_traces/plain_50_period_4_idle6_k0.txt`: `CLK_DIV=0`, `DC_RESN=1`, `DUTY_CYCLE.A=0x8000`,
no blink; counter enabled at cycle 12; `PWM_EN` effective at cycle 38; scoreboard sees the write at
cycle 36. The pin is idle until cycle 39 and then carries the correct 2-high/2-low pulse train.
The scoreboard reports the fatal mismatch at cycle 38 after 6 items, 2 of them compared.

## 4. Mechanism

1. While the channel is disabled and the counter runs, the monitor emits one idle item per pulse
   cycle (`pwm_monitor.sv:179-196`).
2. The scoreboard ignores the first `SettleTime = 4` items (`pwm_scoreboard.sv:29, 375, 400`). The
   fifth item is compared against a disabled-channel expectation and matches.
3. Because the channel is not in blink mode *or not enabled*, the scoreboard sets
   `synchronized[channel] = 1` (`pwm_scoreboard.sv:387-393`).
4. The `PWM_EN` write re-arms `ignore_state_change` (`:171`) but does not clear `synchronized`.
   The comparison condition `synchronized || ignore_state_change <= 0` (`:375`) therefore remains
   true, so the settle window intended for a newly enabled channel does not apply.
5. The next item describes a pulse cycle that began while the channel was disabled (or contains a
   truncated first pulse). It is compared against the enabled-channel expectation and fails.

The threshold in Section 3.2 (no false alarm for up to four idle pulse cycles; onset at five)
is the value predicted by step 2.

## 5. Scope of the claim

1. **Established.** The unmodified scoreboard and monitor classes reject traces produced by the
   unmodified RTL, which the documentation-only oracle judges legal, in the 99 runs listed.
2. **Established.** The documentation permits enabling a channel at any time: "Enabling
   `PWM_EN.EN_0` ... is acceptable while the PWM channel is enabled", and changes to `PWM_EN`
   "have no effect on the *timing* of the pulses".
3. **Not established.** That the full OpenTitan regression exhibits this failure. Every regression
   sequence writes `PWM_EN` immediately after `CFG`; five idle pulse cycles elapse before the
   write lands only for very short pulse periods (for example `DC_RESN=0, CLK_DIV=0`: period 2
   core cycles). The frequency of such seeds in the nightly regression has not been measured.
4. **Not established.** Fidelity of the replay environment's stub (TL-write timing, reset
   sequencing) to the full bench. An independent audit is in progress
   (`harness/replay/AUDIT_01.md`).
5. **Not established.** That the upstream project regards this as a defect rather than a
   known limitation of the bench.

## 6. Relation to prior art

The prior-art study (arXiv:2611.26588) examines escapes — defects the scoreboard accepts — on
the earlgrey_1.0.0 commit. This result concerns the opposite direction (rejection of correct
behaviour) on current master, a scoreboard version that study did not examine.

## 7. Next steps

1. Independent adversarial audit of this result and of the replay engine.
2. Formal confirmation: the incompleteness query of the product machine in scenario v2 should
   produce this class without guidance, and after excluding it, enumerate further classes.
3. Reproduction in the full OpenTitan bench requires a commercial simulator (Xcelium or VCS),
   which is not available in this environment.
