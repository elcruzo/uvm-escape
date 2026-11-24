# Results E02 — The master PWM scoreboard rejects a legal late enable, in a corner the regression almost never reaches

Date: 2026-11-23. Status: **confirmed by replay on the unmodified checker classes; independently
audited (`harness/replay/AUDIT_01.md`, verdict CONFIRMED WITH QUALIFICATION); not reproduced in
the full OpenTitan bench.**

Summary:

1. The checker defect is specification-relevant: the master OpenTitan PWM scoreboard raises
   `uvm_fatal` "did not MATCH" on correct RTL behaviour when a channel is enabled late while the
   phase counter runs (trigger condition `G >= 5P + 3 + skew`), an action the documentation
   permits; this is confirmed on the unmodified monitor and scoreboard classes in a reduced
   environment, is nearly unreachable by the existing regression, and is not reproduced in the
   full dvsim bench (`harness/replay/AUDIT_01.md`, Section 6).
2. The defect is nearly unreachable by the existing regression. Only the fastest pulse
   configuration (period 2) can trigger it, at about 5e-5 per seed. This is the reason a
   regression cannot reveal it.

## 1. Objective

Test the hypothesis, raised by the checker port's sweep of real RTL traces, that the current
(master) OpenTitan PWM scoreboard raises a fatal mismatch on correct design behaviour when
`PWM_EN` is written several pulse cycles after `CFG.CNTR_EN`. This is the *incomplete* direction
of checker conformance: the checker rejects behaviour the specification permits.

## 2. Method

### 2.1 Artifacts

| Role | Artifact | Provenance |
|---|---|---|
| Design under test | `pwm_core` with `pwm_chan` (lowRISC/opentitan@d19cc6e4), simulated with Verilator | Unmodified RTL, driven directly at the `reg2hw` interface. `pwm_reg_top`, and with it the TL-UL adapter and the register CDC, is not instantiated. |
| Checker | `pwm_monitor.sv`, `pwm_item.sv`, `pwm_scoreboard.sv`, executed by `harness/replay` | Unmodified class source. `pwm_scoreboard.sv` equals upstream `pwm_scoreboard.sv.tpl` at d19cc6e4 up to the 14 template substitutions of ipgen. |
| Oracle | `spec/pwm_spec_model.py` (documentation-only, audited, two verdict layers) | Independent of the checker |

### 2.2 Real and stubbed components of the checker environment

| Component | Status |
|---|---|
| UVM (Accellera IEEE 1800.2-2020 library, Verilator's maintained copy) | Real |
| `dv_base_*` classes (`dv_base_scoreboard`, `dv_base_env_cfg`, `dv_base_reg`), `dv_macros.svh` | Real |
| Register model (reggen RAL) | Real |
| `cip_base_pkg` | Stub |
| `tl_agent_pkg` | Stub |
| `csr_utils_pkg` | Stub |
| `clk_rst_if` | Stub |
| `pwm_env_cfg` | Stub |
| `pwm_env_cov` | Stub |
| `pwm_env` and the virtual sequences | Replaced by the replay testbench |

The replay drives channel 0 only and issues a single `PWM_EN` write.

### 2.3 Procedure

Script: `experiments/e02_late_enable.py`.

1. All channel registers are written before the counter starts. `CFG.CNTR_EN` rises in the core
   domain at cycle 12.
2. `PWM_EN` takes effect in the core domain at cycle `en_at = 12 + 2 + idle * P + k`, where `P` is
   the pulse period in core cycles, `P = (CLK_DIV + 1) * 2^(DC_RESN + 1)`; cycle 14 is the first
   pulse-cycle boundary at the pin; `idle` is in {0, 1, 2, 3, 4, 5, 6, 8, 10}; `k` takes the
   values 0, P/4, P/2, 3P/4 (0 and 1 for P = 2).
3. The scoreboard observes each register write `skew` core cycles before the core-domain register
   changes: the `PWM_EN` write at `en_at - skew`, the channel registers and `CFG` at `12 - skew`.
   `skew` is in {0, 1, 2, 3, 4}.
4. The register CDC of the real bench (`prim_reg_cdc`, `pwm_reg_top.sv:274-297`, `:1287-1297`)
   gives a skew of 3 core cycles, and 3 to 4 with `+cdc_instrumentation_enabled=1`, which
   `pwm_sim_cfg.hjson` sets. This value is derived from source reading, not from simulation.
   **Realistic skew is {3, 4}.** Skews 0, 1 and 2 are sensitivity points outside the physical
   range.
5. Six configurations (Section 3.4): five plain-mode and one blink-mode. 990 runs in total, 396
   of them at realistic skew.
6. A run is a **false alarm** when the oracle reports neither a specification violation nor a
   deviation from a specification-silent default, and the scoreboard reports
   `uvm_error`/`uvm_fatal`.
7. The strobe gap is `G = en_at - 12`: the number of core cycles from the `CNTR_EN` update to the
   `PWM_EN` update.

Command: `python3 experiments/e02_late_enable.py` (writes `results/e02_late_enable.json` and the
traces under `results/e02_traces/`).

## 3. Results

### 3.1 Totals

| Quantity | All skews | Realistic skew (3, 4) |
|---|---|---|
| Runs | 990 | 396 |
| Traces with a specification violation (oracle) | 0 | 0 |
| Traces rejected by the scoreboard | 247 | 119 |
| of which false alarms (no violation, no silent-default deviation) | **217** | **108** |
| of which rejected with a silent-default deviation (blink alignment S-04/S-05) | 30 | 11 |

Every rejection is the same report: `uvm_fatal` "PWM :: Channel = [0] did not MATCH"
(`pwm_scoreboard.sv:384`).

| Skew | Physical range | Runs | Rejections | False alarms |
|---|---|---|---|---|
| 0 | No | 198 | 34 | 27 |
| 1 | No | 198 | 42 | 36 |
| 2 | No | 198 | 52 | 46 |
| 3 | Yes | 198 | 60 | 54 |
| 4 | Yes | 198 | 59 | 54 |

### 3.2 Governing condition

The governing variable is the number of monitor items the scoreboard has processed when it
processes the enabling `PWM_EN` write, not the number of idle pulse cycles before the enable. A
rejection requires five items processed before that write. The fifth idle item is emitted at the
clock edge ending core cycle `E + 2 + 5P` (`E` = cycle of the `CNTR_EN` update). In terms of the
strobe gap the condition is

**`G >= 5P + 3 + skew`** (AUDIT_01, Section 4.2).

| Condition | Runs | Rejections | False alarms |
|---|---|---|---|
| Met | 363 | 247 | 217 |
| Not met | 627 | 0 | 0 |

1. The condition is necessary: no run outside it is rejected.
2. The condition is not sufficient. Of the 363 runs that meet it, 116 are accepted and 30 are
   rejected with a silent-default deviation. Above the threshold the rejection depends on the
   enable phase for P >= 4 (Section 3.4).
3. A rejection additionally requires the enabled channel to produce an observable pulse. With
   `DC_RESN=0` and `DUTY_CYCLE.A < 0x8000` in plain mode the enabled output stays idle, matches
   the expectation, and is not rejected at any gap (AUDIT_01, Section 4.2: 0 of 69 runs).
4. The example of the previous revision of this document
   (`results/e02_traces/plain_50_period_4_idle6_k0.txt`, P = 4, G = 26) is rejected at skews 0 to
   3 and accepted at skew 4. The threshold is 26 at skew 3 and 27 at skew 4; at skew 4 the write
   precedes the fifth item.

### 3.3 Dependence on idle pulse cycles and skew

False alarms of 22 runs per cell. This table is retained as a view of the raw sweep; the
governing condition is that of Section 3.2.

| `idle` | skew 0 | skew 1 | skew 2 | skew 3 | skew 4 |
|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | 0 |
| 1 | 0 | 0 | 0 | 0 | 0 |
| 2 | 0 | 0 | 0 | 0 | 0 |
| 3 | 0 | 0 | 0 | 0 | 0 |
| 4 | 0 | 0 | 0 | 0 | 0 |
| 5 | 3 | 3 | 2 | 2 | 1 |
| 6 | 8 | 11 | 14 | 16 | 15 |
| 8 | 8 | 11 | 15 | 18 | 19 |
| 10 | 8 | 11 | 15 | 18 | 19 |

### 3.4 Dependence on the configuration

| Configuration | P | Runs | False alarms, all skews | False alarms / runs meeting the condition, all skews | False alarms / runs, realistic skew | False alarms / runs meeting the condition, realistic skew |
|---|---|---|---|---|---|---|
| Plain, 50% duty, period 2 (`CLK_DIV=0`, `DC_RESN=0`, `DUTY_CYCLE.A=0x8000`) | 2 | 90 | 22 | 22 / 26 | 8 / 36 | 8 / 8 |
| Plain, 50% duty, period 4 | 4 | 180 | 41 | 41 / 65 | 23 / 72 | 23 / 23 |
| Plain, 25% duty, period 8 | 8 | 180 | 27 | 27 / 71 | 15 / 72 | 15 / 27 |
| Plain, 50% duty, period 8, phase delay 1/4 | 8 | 180 | 71 | 71 / 71 | 27 / 72 | 27 / 27 |
| Plain, 50% duty, period 4, inverted | 4 | 180 | 41 | 41 / 65 | 23 / 72 | 23 / 23 |
| Blink, A = 50%, B = 25%, X = 3, Y = 3 | 4 | 180 | 15 | 15 / 65 | 12 / 72 | 12 / 23 |

1. No configuration has a specification violation.
2. Blink configuration: 90 of its 180 traces carry a silent-default deviation (S-04/S-05) and are
   excluded from the false-alarm count; 30 of those are rejected. At realistic skew every one of
   its 23 runs meeting the condition is rejected: 12 false alarms and 11 with a silent-default
   deviation.
3. Plain 25%, period 8: 12 of the 27 runs meeting the condition at realistic skew are accepted.
   The rejection is phase-dependent.
4. Period 2: the four runs that meet the condition and are accepted are all at skew 0
   (G = 13, 15, 19, 23). At realistic skew all 8 runs meeting the condition are false alarms
   (G = 18, 19, 22, 23). The sweep does not sample G = 16 and G = 17; the audit measured the first
   rejecting gap at P = 2 as 16 at skew 3 and 17 at skew 4.

### 3.5 Regression reachability

All statements in this section are derived from source reading (AUDIT_01, Section 4.3), not from
simulation of the full bench.

1. The gap between the address phases of two consecutive CSR writes in the real bench is at most
   about 24 core cycles, typically 7, and 1 to 4 with zero delays.
2. `CFG` and `PWM_EN` cross identical CDC paths. The gap between the two core-domain updates
   therefore equals the gap between the two address phases, within one cycle of CDC jitter.

| Period | Gap required at skew 3 / 4 (`5P + 3 + skew`) | Reachable by one write-to-write gap |
|---|---|---|
| 2 | 16 / 17 | Yes, in the upper tail only |
| 4 | 26 / 27 | No |
| 8 | 46 / 47 | No |

3. None of the period-4 and period-8 configurations is reachable by the regression's
   write-to-write latency.
4. Period 2 (`CLK_DIV=0`, `DC_RESN=0`, `DUTY_CYCLE.A >= 0x8000`) is the only regression-reachable
   case.
5. The audit's estimate for the period-2 case is about 5e-5 per seed, roughly 0.01 expected false
   failures per nightly run (range 0.002 to 0.03; one per roughly 30 to 500 nightly runs). This is
   an order-of-magnitude figure derived from source reading; its constants were not measured.
6. Not every regression sequence writes `PWM_EN` immediately after `CFG`. `pwm_smoke_vseq` writes
   further registers between the two; its configuration (P = 44) requires a gap of 227 core
   cycles against at most about 100 available and is not reachable. `pwm_phase_vseq` with
   `sync_start=0` issues six consecutive `PWM_EN` writes; that path is untested (Section 8).

### 3.6 Smallest example at realistic skew, period 2

Trace: `results/e02_traces/plain_50_period_2_idle8_k0.txt`. `CLK_DIV=0`, `DC_RESN=0`,
`DUTY_CYCLE.A=0x8000`, no blink, no inversion, phase delay 0; P = 2. `CNTR_EN` rises at cycle 12
with the `clr_phase_cntr` pulse. `PWM_EN` is effective in the core domain at cycle 30 (G = 18).
The pin is low through cycle 31, first rises at cycle 32, and then alternates 1 cycle high /
1 cycle low: the correct 50% pulse train of period 2. The oracle reports no violation and no
silent-default deviation.

Command: `python3 harness/replay/replay.py results/e02_traces/plain_50_period_2_idle8_k0.txt
--version master --pwm-en-at <30 - skew> --cfg-at <12 - skew> --items`.

| Quantity | Skew 3 | Skew 4 |
|---|---|---|
| Scoreboard sees the channel registers and `CFG` at cycle | 9 | 8 |
| Scoreboard sees `PWM_EN` at cycle | 27 | 26 |
| Verdict | REJECT | REJECT |
| Items received | 7 | 6 |
| Items ignored (settle window) | 4 | 4 |
| Items compared | 3 | 2 |
| Items matched | 2 | 1 |
| `uvm_fatal` reported at cycle | 28 | 26 |

Every item, including the failing one, is idle: period 2, active 0, inactive 2, duty cycle 0,
phase unknown. Items are reported at cycles 16, 18, 20, 22, 24, 26 and, at skew 3, 28. The item
at cycle 24 is the fifth. The failing item is reported before the core-domain enable at cycle 30
and before the first rise of the pin at cycle 32.

## 4. Mechanism

1. While the channel is disabled and the counter runs, the monitor emits one idle item per pulse
   cycle (`pwm_monitor.sv:135-136, 179-196`). The real bench does the same by design
   (`pwm_base_vseq.sv:86-87`).
2. The scoreboard ignores the first `SettleTime = 4` items (`pwm_scoreboard.sv:29, 375, 400`). The
   fifth item is compared against a disabled-channel expectation and matches.
3. Because the channel is not enabled, the scoreboard sets `synchronized[channel] = 1`
   (`pwm_scoreboard.sv:387-393`).
4. The `PWM_EN` write sets `channel_en` (`:160`) and re-arms `ignore_state_change` (`:171`).
   Nothing in `:158-175` clears `synchronized`; only a `CFG` write does (`:192`). The comparison
   condition `synchronized || ignore_state_change <= 0` (`:375`) therefore remains true, and the
   settle window intended for a newly enabled channel does not apply.
5. Every idle item the scoreboard processes after its `PWM_EN` write is compared against the
   enabled-channel expectation and fails on `duty_cycle`. In the smallest example (Section 3.6)
   the failing item is a wholly idle pulse cycle that preceded the core-domain enable. In other
   runs the failing item contains a truncated first pulse.
6. Larger skew lengthens the interval between the scoreboard's write and the core-domain update
   and with it the number of idle items exposed to the enabled-channel expectation.

The condition of Section 3.2 follows from steps 2 to 4: the scoreboard must process five items
after the `CFG` write and before the enabling `PWM_EN` write. The data agree: 0 rejections in the
627 runs that do not meet `G >= 5P + 3 + skew`.

## 5. Scope of the claim

### 5.1 Established

1. The unmodified scoreboard and monitor classes reject traces produced by unmodified `pwm_core`
   RTL, which the documentation-only oracle judges legal, in 217 of 990 runs, 108 of them at
   realistic skew.
2. Rejection occurs only when `G >= 5P + 3 + skew` (0 rejections in 627 runs outside the
   condition). At realistic skew and period 2, every run meeting the condition is a false alarm
   (8 of 8).
3. The documentation permits enabling a channel while the phase counter runs
   (`doc/theory_of_operation.md`):
   - Line 135: "Changes to `PWM_EN.EN_0` bit have no effect on the *timing* of the pulses, as the
     `phase_ctr` is common to all channels."
   - Line 136, in full: "Enabling `PWM_EN.EN_0`, or changing `PWM_PARAM_0.PHASE_DELAY_0` is
     acceptable while the PWM channel is enabled." The sentence is self-referential as written.
     It is read here as "while the phase counter is enabled".
   - Line 137: "the shape of the following pulse may be unpredictable if they are changed while
     `CFG.CNTR_EN` is active". The specification leaves one pulse unspecified.
   - Lines 170-171 describe disabling outputs through `PWM_EN`, reconfiguring, and re-enabling
     "using a single write to `PWM_EN`", which is an enable while the counter runs.
   - The failing item of the smallest example contains no pulse. The one-pulse allowance of line
     137 is not the cause of the rejection.

### 5.2 Established by the audit

1. Checker-source integrity. The three checker sources are compiled unmodified; the replay
   performs no preprocessing or patching. `pwm_monitor.sv` and `pwm_item.sv` are byte-identical to
   upstream at d19cc6e4. `pwm_scoreboard.sv` matches upstream `pwm_scoreboard.sv.tpl` at d19cc6e4
   up to template substitution. No macro used by the checker is redefined by the harness.
2. Stub fidelity for the checker-side constructs. No stub difference creates or masks the
   reported mismatch (AUDIT_01, Section 3). Reset sequencing has no effect on the variables the
   result depends on.
3. The mechanism of Section 4, reproduced by hand against the original code on an independently
   rebuilt replay binary.
4. Realistic skew is 3 to 4 core cycles, and the false alarm stays at that skew. Established by
   source reading and by the audit's own replay sweeps at skews 2, 3 and 4.
5. Regression reachability as stated in Section 3.5, by source reading.
6. The limitation class is acknowledged in upstream comments: `pwm_scoreboard.sv:25-28` names the
   fast-counter corner (`ClkDiv=0, dcResn=0`, "up to 4 pulse cycles out"), and `SettleTime = 4`
   matches it; `pwm_base_vseq.sv:207-209` states that the scoreboard and the DUT are notified of a
   channel change at different times, "leading to a potential prediction mismatch".
7. No mechanism in the real bench prevents the failure. What suppresses it is write latency being
   short relative to five pulse periods in all but the fastest configuration.

### 5.3 Not established

1. That the full OpenTitan regression exhibits this failure. The result is demonstrated in a
   replay environment with `pwm_core` driven at `reg2hw`; `pwm_reg_top` is absent.
2. TL-UL and CDC timing of the real bench by simulation. The skew of 3 to 4 core cycles, the
   write-to-write latency and the rate of about 5e-5 per seed are derived from source reading.
3. The behaviour of the staggered-enable path of `pwm_phase_vseq` (Section 8).
4. That the upstream project regards this as a defect. The comments cited in Section 5.2, item 6,
   point to a known bench limitation.

## 6. Independent audit

Source: `harness/replay/AUDIT_01.md`, an adversarial audit that attempted to refute the claim.
The audit examined the previous revision of this document and its 640-run dataset (skews 0, 1,
2, 4; five configurations; 99 false alarms). This revision incorporates the ten corrections of
its Section 7 and reruns the experiment with skew 3 and the period-2 configuration added.

### 6.1 Verdict

**CONFIRMED WITH QUALIFICATION.** The claim was not refuted. The defect is real in the checker
classes: `synchronized` is set by a disabled channel's fifth idle item and is not cleared by the
enabling write.

| Qualification | Treatment in this revision |
|---|---|
| Demonstrated in a replay environment, not the full bench | Sections 2.1, 5.3 |
| Governing condition is `G >= 5P + 3 + skew` with an observable pulse; above it, rejection is phase-dependent for P >= 4 | Sections 3.2, 3.4 |
| Every configuration of the 640-run dataset is unreachable by the regression; only P = 2 is reachable, at about 5e-5 per seed | Sections 3.4, 3.5 |

### 6.2 What the audit established

| Subject | Finding |
|---|---|
| Checker-source integrity | The compiled sources are the upstream sources; report line numbers in the replay log (`pwm_scoreboard.sv(384)`) coincide with the artifact file. |
| Stub fidelity | Fifteen constructs compared between the real bench and the replay; none creates or masks the mismatch. |
| Mechanism | Reproduced step by step on an independent build: `REJECT`, 6 items, 4 ignored, 2 compared, 1 matched, `uvm_fatal` at `:384`, identical to the stored result. |
| Skew | Real CDC skew is 3 to 4 core cycles; the false alarm stays at that skew. |
| Reachability | Period 2 reachable in the upper tail of write latency; periods 4 and above not reachable. |
| Specification | The oracle's "legal" verdict is upheld; line 136 supports the claim only under the stated reading. |

The audit did not execute the full OpenTitan bench. Its statements on TL-UL and CDC timing are
derived from source reading.

### 6.3 Strongest objection

The 640-run experiment demonstrated the defect only in stimulus the real bench cannot produce:
periods of 4 and above with gaps of 24 core cycles and more, and two thirds of its false alarms at
non-physical skew. The claim survives because the audit's runs at period 2 and skew 3 to 4 reject,
and because the mechanism is a property of the unmodified scoreboard source. In the present
990-run dataset the period-2 configuration at realistic skew yields 8 false alarms in 8 runs
meeting the condition, and 108 of the 217 false alarms are at realistic skew.

## 7. Relation to prior art

The prior-art study (arXiv:2611.26588) examines escapes — defects the scoreboard accepts — on
the earlgrey_1.0.0 commit. This result concerns the opposite direction (rejection of correct
behaviour) on current master, a scoreboard version that study did not examine.

## 8. Open items

1. Staggered enable. `pwm_phase_vseq` with `sync_start=0` (half of its seeds) issues six
   consecutive `PWM_EN` writes. Every `PWM_EN` write re-arms `ignore_state_change` for all
   channels (`pwm_scoreboard.sv:171`), and a channel not yet enabled becomes `synchronized` when
   five items fall in one gap. The replay drives one channel and one `PWM_EN` write and cannot
   exercise this path. The audit's estimate for it, by reading only, is 2e-4 to 8e-4 per
   staggered seed at P = 2.
2. Full-bench reproduction. Not performed; it requires a commercial simulator (Xcelium or VCS),
   which is not available in this environment.
3. TL-UL and CDC timing. Skew, write-to-write latency and the per-seed rate are unsimulated.
4. Gaps 16 and 17 at period 2. The sweep samples G = 14, 15, 18, 19, 22, 23; the threshold gaps
   were measured by the audit only.
5. Upstream position. Whether upstream classifies the behaviour as a defect or as an accepted
   bench limitation is unknown.

## 9. Next steps

1. Formal confirmation: the incompleteness query of the product machine in scenario v2 should
   produce this class without guidance, and after excluding it, enumerate further classes.
2. Extension of the replay engine to several channels and several `PWM_EN` writes, to exercise
   the staggered-enable path.
3. Reproduction in the full OpenTitan bench at `CLK_DIV=0`, `DC_RESN=0`, `DUTY_CYCLE.A >= 0x8000`
   with a directed `CFG`-to-`PWM_EN` gap of 16 core cycles or more, once a commercial simulator is
   available.
