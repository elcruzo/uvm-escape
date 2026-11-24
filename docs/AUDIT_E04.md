# Audit report: E04 — closure of the completeness direction, PWM master scoreboard

Date: 2026-11-23. Auditor: independent examiner (subagent). Audited document:
`docs/RESULTS_E04.md` with `results/e04/`, `experiments/e04_closure.py`,
`harness/formal/conf_rtl.sv`, `run_conf.sh`, `validate_rtl_witness.py`.
No existing file was edited. Scratch: `build/audit_e04/`.

Summary verdict: **the five classes exist and are reproduced on the real UVM classes; the claim of
a closure of the false-alarm direction is not supported outside plain mode; the blink and
heartbeat guarantees cover only a strobe gap of at most 5 core cycles; the regression estimate of
C2 is too low by about two orders of magnitude; the filed issue is not contradicted, but it is
incomplete and its suggested change does not remove four of the five classes.**

## 1. Scope and method

1.1 Symbols as in `RESULTS_E04.md` Section 1: `P`, `c`, `e`, `G = e - c`, `k_c`, `k_e`, `L`, `phi`.
Source prefixes `mS`, `mM`, `mV`, `RC` as in its Section 3.2. ToO = `doc/theory_of_operation.md`.

1.2 Work performed.

| # | Check | Tool | Volume |
|---|---|---|---|
| 1 | Re-simulation of the stored class witnesses from the original RTL (`rtl_harness/run_rtl.py --variant master`, private `--out`) and comparison of the `cntr_en`, `start_cntr`, `pwm`, `en` columns | `build/audit_e04/stored.py` | 8 witnesses and the directed perf-like trace: 9 of 9 identical |
| 2 | Replay of stored witnesses on the real classes (`harness/replay/replay.py`, default start-up, lead 3 to 4) | same | 8 of 8 REJECT, counts as recorded |
| 3 | Fresh traces per class from the original RTL, replay, documentation oracle | `fresh.py`, `perf.py`, `small.py` | 39 class traces, 11 perf-style traces, 10 vacuity traces |
| 4 | Sweeps: blink and heartbeat, `P` = 2, 4, 8, gaps 1 to 24, lead 3 and 4 | `sweep_c2.py`, `sweep_c3.py` | 6672 runs (4 x 672 + 3984); a fifth 672-run sweep (`X/Y` = 300/500) failed to start and is not used |
| 5 | Hand trace of one rejection per class through `pwm_scoreboard.sv` and `pwm_monitor.sv`, checked against the UVM log | `vlog.py` | 7 traces |
| 6 | Reading of the seven sequences, `pwm_env_pkg.sv`, `pwm_env_cfg.sv`, `pwm_sim_cfg.hjson`, `csr_utils_pkg.sv`, ToO | — | — |
| 7 | End-to-end rerun of the smallest closed stage and of the planted-defect control with the current `conf_rtl.sv`, private SBY directory, Yices in the pinned image | `build/audit_e04/formal/` | 2 jobs |
| 8 | Python port against the real classes on fresh traces | `portx.py` | 2832 traces |
| 9 | Private build of the replay with the scoreboard of `upstream/fix_eval/patched/` (one added line) and the current replay sources | `fixbuild.py`, `fixtest.py` | 18 traces |

1.3 Limits of this audit.

1. The full OpenTitan bench was not run. Every statement on regression rates is an estimate from
   source reading.
2. Jobs `rtl_s1_d1r0_a`, `rtl_s1_d0r1_b`, `rtl_s2_p2_d`, `rtl_s3_p2_e` and the `rtl_v_*` jobs were
   not rerun (62 to 93 min each); their logs were read.
3. The sweeps of item 4 ran two threads; two jobs that differ only in `k_e` wrote the same trace
   file. Two of 2832 cross-checked runs returned a spurious ACCEPT from a partially written file
   (both REJECT on rerun). The sweep counts of rejections are therefore lower bounds; the error
   is of the order of 0.1 %. `fresh.py`, `perf.py` and `fixtest.py` ran sequentially and are not
   affected.
4. Oracle revision 2 was used as a secondary indication only; the documentation status in
   Section 2 is from reading ToO.

## 2. Per-class verdicts

2.1 Verdict table. "Fresh" = traces generated in this audit, `k_c, k_e in {3, 4}`, default
replay mode. `n_items / n_compared` are the replay counters at the `uvm_fatal`
(`PWM :: Channel = [0] did not MATCH`, `mS`:384); the failing comparison is included in
`n_compared`.

| Class | Documentation status of the RTL behaviour | Stored witness (re-simulated, replayed) | Fresh traces in the trigger region | Mechanism lines (hand-traced) | Regression reachability (this audit) | Verdict |
|---|---|---|---|---|---|---|
| C1 late enable | Permitted. ToO 135-136: enabling `PWM_EN` while the counter runs is acceptable; ToO 94: a disabled channel emits no pulse. | `rtl_ctl_tight_trace1`: identical; REJECT, 6 / 2, cycle 20 | 6 of 6 REJECT (`P` = 2, 2, 4, 4, 2, 6; 6..9 items, 2..5 compared). Control one cycle below the bound (`G = 15`, `k_e = 3`): ACCEPT, 34 / 26 | `mM`:135-136, 179-196; `mS`:375, 400 (four ignored); 391-393 (fifth sets `synchronized`); 171 (re-arm), 192 (only clear); 375 true through `synchronized`; 384 | About 5e-5 per seed (E02; not re-derived) | **CONFIRMED** |
| C2 item lead (blink, heartbeat) | Permitted. ToO 166-167 (blink), 196-197 (heartbeat); the sequence starts when the channel is enabled; oracle silent in both layers on all fresh traces. | `rtl_s2_p2_b_trace1`: identical; REJECT, 7 / 1, cycle 22. `rtl_s3_p2_b_trace2`: identical; REJECT, 9 / 1, cycle 26 | 7 of 10 REJECT: four blink with long phases (`X/Y` = 7/11, 15/23, 11/17 with the `pwm_phase_vseq` duties and phase delay; 1000/3000 with 1006 / 997), one blink 5/6, two heartbeat (`X` = 4, 9). 3 of 10 ACCEPT although `L + phi >= 3` (Section 2.3) | `mS`:165-167 (start at the TL write); 568-574 (one count per item); 571 (re-arm); 375, 400 (window consumed while the design is in the old phase); 358 (no synchronisation: `prev_item` null or equal); 384 | `pwm_rand_output`: order 1e-4 per seed. `pwm_phase`: order 1e-3 per seed. `pwm_heartbeat_wrap`: order 1e-4 to 1e-3. Only `P = 2`. (Section 2.4) | **CONFIRMED WITH QUALIFICATION** |
| C3 short phase overrun | Permitted. ToO 167: `X + 1` pulses at A, `Y + 1` at B; `X = 0` and `Y = 0` are legal values. | `rtl_s2_p2_c_trace2`: identical; REJECT, 8 / 2, cycle 25. `rtl_s2_p2_a_trace0`: identical; REJECT, 5 / 1, cycle 18 | 2 of 6 REJECT in `fresh.py` (`X = 0, Y = 9`: 13 / 7; `X = 7, Y = 0`: 10 / 4); 4 ACCEPT inside the stated trigger. Sweep, `min(X, Y) = 0`: `P = 2` 200 of 240 REJECT (`X = 0`: all 8 configurations at every `G >= 4`); `P = 4` 510 of 704; `P = 8` 170 of 384. `X = 1, Y = 6`: `P = 2` 88 of 120; `P = 4` 88 of 352; `P = 8` 0 of 192 | `mS`:165 (`blink_cnt = X = 0`); 568-571 (expectation leaves A on the first item after the write); 358-363 with 310-321 ("rewind" reloads the counter of the phase the expectation is in); 384 | About 1e-6 per `pwm_rand_output` seed. The author's range is accepted | **CONFIRMED WITH QUALIFICATION** |
| C4 `DUTY_CYCLE` at reset value | Permitted. `0x7fff` is the documented reset value; no sentence forbids running at it. | `rtl_s1_d0r1_a_trace1`: identical; REJECT, 5 / 1, cycle 28; `duty_cycle_0` write skipped. ACCEPT with `--force-writes`; ACCEPT with `--legacy-reset` | 6 of 6 REJECT (`P` = 4, 8, 8, 16, 1536, and 4 in blink mode), each 5 / 1. Controls: `DC_RESN = 0` ACCEPT 55 / 51; `B = 0x7ffe` ACCEPT 26 / 22 | `mV`:122-123 (`set` + `csr_update`); `csr_utils_pkg.sv`:137 (`if (!csr.needs_update()) return;`); `mS`:50 (no initialiser); 223-225 not executed; 422-423 not executed; 584 (active count 0); 384 | Below 1e-9 per seed | **CONFIRMED WITH QUALIFICATION** |
| S1 heartbeat `A == B` | Undefined. ToO 199-201 scopes the heartbeat description to `B > A` and `B < A`. | `rtl_s3_p2_a_trace2`, `rtl_s3_p2_c_trace2`: identical; REJECT, 9 / 1, cycle 26 | 5 of 5 REJECT where the first step is observable (`P` = 2, 2, 8, 8, 48; 11..25 items, 3..17 compared); 2 of 2 ACCEPT where it is not. Perf-style: Section 3 | `mS`:440, 535 (`dc_mod = LargeB`); 446-448 (`A + Y + 1`); 546-551 (clamp); `RC`:137, 170-171 (`pattern_repeat` holds A); 571, 375, 384 | About 3e-3 per `pwm_perf` seed (Section 3) | **CONFIRMED WITH QUALIFICATION** |

2.2 Timing and write order. The replay issues `DUTY_CYCLE`, `BLINK_PARAM`, `PWM_PARAM`,
`INVERT`, `CFG` in one cycle and `PWM_EN` later. This is the order of `pwm_rand_output_vseq`,
`pwm_perf_vseq`, `pwm_phase_vseq` and `pwm_heartbeat_wrap_vseq` (`set_ch_enables(0)`, per-channel
registers, `set_ch_invert`, `rand_pwm_cfg_reg`, `set_ch_enables`). `pwm_smoke_vseq` writes `CFG`
first; that order is not modelled. Producibility by the real sequences:

| Class | Producible | Remark |
|---|---|---|
| C1 | Yes, in the upper tail of the write-to-write latency at `P = 2` only (E02). | |
| C2 | Yes. A gap of 8 to 14 core cycles lies inside the E02 range ("at most about 24, typically 7"). `k_e = 4` requires the CDC instrumentation delay, which `pwm_sim_cfg.hjson` enables. | Neither value has been measured in the full bench. |
| C3 | Yes, at any gap of 4 cycles or more at `P = 2`. | Needs `X = 0` or `Y = 0` from a uniform 16-bit draw. |
| C4 | Order and timing: yes. Value: only by a 2^-32 draw. | Rests on AUDIT_01 D1. |
| S1 | Yes. `pwm_perf_vseq` generates the configuration. | |

2.3 Qualifications.

1. **C2, trigger.** The stated trigger (`L + phi >= 3`, a phase of at least 5 pulse cycles,
   different duty) is necessary and not sufficient. Measured on the real classes at `P = 2`:

   | Phases | Rejected when | Evidence |
   |---|---|---|
   | `X, Y` in 4..6 | masked phase delay non-zero at every `G >= 6`; or masked phase delay zero with `k_e = 4` and even `G >= 8` (`L + phi >= 4`) | `sweep_c3.json`, `X/Y` = 4/5, 5/4, 6/6: 144 of 360 |
   | `X, Y >= 7` (7/11, 20/30, 1000/3000) | masked phase delay non-zero, `k_e = 4`, even `G >= 8` (`L + phi = 5`) | `sweep_c2_P2_*`: 32 of 320 runs with `G` in 6..15 in each of the two blink sweeps; 16 of the 160 heartbeat runs with an observable ramp |

   At `P = 4` (both configurations) and `P = 8` no C2 rejection occurred (0 of 1632 with
   `min(X, Y) >= 4`; 0 of 672 with 20/30 at `P = 4`). A fresh trace with `L = 3` by the formula of
   Section 1, `phi = 0`, first phase active, `X = 4, Y = 5` (`G = 7`, `k_e = 3`) is accepted with 50 compared
   items; R8 ("rejection if and only if `L >= min(S + 1, 3)`") uses a measured item count in
   `e04_lead_law.py`, not the formula. The two definitions of `L` are not shown to be equal.
2. **C2, reachability.** The statement "Requires the counted phase short enough to be untrusted
   at the transition (`X` or `Y` in about 4..6)" is refuted: phases of any length are rejected at
   `L + phi = 5`. The statement that `pwm_phase_vseq` "is outside the trigger" is refuted: three
   fresh traces with its duties (`0x4000`, `0xC000`), its phase delay for channels 2 and 5
   (`0xAAAA`, masked to `0x8000` at `DC_RESN = 0`) and `X`, `Y` in its ranges are rejected.
3. **C3.** The stated trigger is not sufficient (4 fresh traces inside it are accepted). The second
   witness (`rtl_s2_p2_a_trace0`, `L = 4`) fails through expiry of the window, not through the
   rewind.
4. **C4.** The rejection is the start-up behaviour of `checker_models/AUDIT_01.md` D1, exactly.
   It exists only if the scoreboard's reset branch (`mS`:410-431) does not execute in the full
   bench, which remains a code reading. Every sequence writes `DUTY_CYCLE` through
   `set_duty_cycle` (`mV`:118-124), that is `set` followed by `csr_update`; none uses `csr_wr`.
5. **S1.** Classification: Section 3.

2.4 Are C2 and C3 distinct? They share one cause and differ from C1.

| | Cause | `synchronized` at the failing item |
|---|---|---|
| C1 | Idle items before the enable set `synchronized` (`mS`:391-393); the settle window after the enable is void. | 1, set before `PWM_EN` |
| C2, C3 | The expectation starts at the TL write (`mS`:165-167) and counts every item (`mS`:568-574), so it runs ahead of the design by the item lead. | 0, or set by the failing item itself |

C2 and C3 are three failure branches of that one cause: (a) expiry of the four-item window
(`mS`:375 with no synchronisation at 358); (b) synchronisation in the wrong direction
(`mS`:310, 322-324; described by the author, not hand-traced here); (c) rewind inside a phase the
design has not entered (`mS`:314-321). They are reported correctly as separate triggers; they are
one defect for the purpose of a fix.

C2 estimate. `P = 2` is 1 of 240 `CFG` values. Let `q` be the probability that `k_e = 4` and the
gap is even and at least 8; `q` is not known and is taken as 0.1 to 0.3.

| Sequence | Per-channel factors | Estimate per seed |
|---|---|---|
| `pwm_rand_output` | enabled 1/2, `BlinkEn` 1/2, masked phase delay non-zero 1/2, observable duty difference about 1/2; one of six channels: 0.32 | (1/240) x 0.32 x q = 1e-4 to 4e-4 |
| `pwm_phase` | all enabled, all blinking; channels 2 and 5 qualify | (1/240) x q = 4e-4 to 1.2e-3 |
| `pwm_heartbeat_wrap` | enabled 1/2, `BlinkEn` 1/2, phase delay 1/2; one of six: 0.55 | (1/240) x 0.55 x q = 2e-4 to 7e-4 |
| `pwm_perf`, `pwm_smoke` | `A = B` (no observable phase); `X = Y = 0` (nothing compared) | not reachable |

The author's figure is 1e-6.

## 3. S1 and the perf-test question

3.1 Documentation. ToO 177: "the duty cycle gradually transitions from A to B and back". ToO
196-198: `X + 1` pulses at A, then an increase by `Y + 1`, repeated "until the duty cycle >= B".
ToO 199-201: "(This all assumes that B > A. If B < A, the cycle is similar but with all the signs
reversed.)". ToO 203: the duty cycle "may slightly exceed B on the last step if the step-size
does not evenly divide the difference between duty cycles".

3.2 Finding. The case `A == B` is outside the stated assumption: **undefined**. Of the two
readings, the RTL's (hold A) is the more faithful: a transition from A to A is constant, and
every step size divides a difference of zero, so by ToO 203 the duty cycle should not exceed B.
The scoreboard's reading (one unconditional step to `A + Y + 1`, then back) exceeds B by up to
the full scale. The RTL implements the case deliberately (`pattern_repeat`, `RC`:137, 170-171).

3.3 Classification.

| Candidate | Decision |
|---|---|
| RTL defect | No. No sentence is violated. |
| "Deviation from a specification-silent default only" | Correct as a description of the oracle output. The default S-03 of the oracle is the less faithful reading; the label makes the RTL appear to deviate from a norm that the documentation does not set. |
| False alarm | Yes, in the operational sense: the bench fails on the unmodified design for an input that its own sequence generates, and the documentation does not support the checker's prediction. |

Required wording: "the scoreboard and the RTL disagree on an input the documentation leaves
undefined; the RTL's reading is the more natural one; the oracle default S-03 follows the
scoreboard's reading and should be made neutral or reversed". S1 is not a documentation-backed
checker defect of the same standing as C1 to C3.

3.4 `pwm_perf_vseq`. `set_duty_cycle(i, rand_dc, rand_dc)` and `set_blink(i, rand_blink,
rand_blink)` for every channel; `rand_dc`, `rand_blink` in {0, 0xFFFF} with equal weight
(`pwm_perf_vseq.sv`:53-59, 69-70). `pwm_param` is `rand param_reg_t [5:0]`
(`pwm_rand_output_vseq.sv`:10); `pwm_perf_vseq` constrains `PhaseDelay` only (47-51).
`BlinkEn` and `HtbtEn` are free bits: a channel is in heartbeat mode with probability 1/4, and
at least one of six with probability 0.82. `rand_chan` is all ones or zero (35-37).

3.5 Why the test does not fail on every heartbeat seed. Heartbeat with `A == B` occurs in 41 % of
perf seeds (all channels enabled, at least one in heartbeat mode). It is rejected only when the
scoreboard's first step is observable and is reached:

| `rand_dc` | `rand_blink` | Scoreboard's step | Result (fresh trace, `P = 2`) |
|---|---|---|---|
| 0 | 0xFFFF | `0 + 0x10000`, bit 16 set, clamped to `0xFFFF` after 65536 pulse cycles | REJECT, 65540 / 65532, cycle 131090 |
| 0xFFFF | 0xFFFF | clamped to `0xFFFF` = A | ACCEPT, 65573 / 65565 |
| 0 | 0 | 1 LSB, not observable at `DC_RESN <= 14`; `X = 0` re-arms the window on every item | ACCEPT, 65574 / 0 |
| 0xFFFF | 0 | clamped to `0xFFFF` = A | ACCEPT, 65573 / 0 |

What limits the rate is the observability of the step (1 of 4 value pairs) and the test length
(65545 pulse cycles within 1 049 000 bus cycles at a core clock of 0.25 to 1.0 times the bus
clock). The settle logic, the low-power branch and the phase delay do not prevent the rejection:
`monitor_dut_outputs` only waits, and the scoreboard keeps comparing.

3.6 Reproduction. The stored trace `directed_htbt_eq_perf_like.txt` is the RTL's output
(re-simulation identical, `c = 8`, `e = 14`). Fresh perf-style traces, `c = 8`, `e = 15`,
`k = 3`:

| Configuration (heartbeat, `A = B = 0`, `X = Y = 0xFFFF` unless stated) | Verdict | `n_items / n_compared` | Fatal at cycle |
|---|---|---|---|
| stored trace, `P = 2` | REJECT | 65540 / 65532 | 131090 |
| `P = 2`, `INVERT = 1`, phase delay `0xFFFF` | REJECT | 65540 / 65532 | 131090 |
| `P = 2`, phase delay `0xFFFF` | REJECT | 65540 / 65532 | 131090 |
| `P = 4` (`CLK_DIV = 1`) | REJECT | 65540 / 65532 | 262170 |
| `P = 4` (`DC_RESN = 1`), phase delay `0xFFFF` | REJECT | 65540 / 65532 | 262170 |
| `P = 6` (`CLK_DIV = 2`) | REJECT | 65540 / 65532 | 393250 |
| `P = 16`, 300 000 cycles (step not reached) | ACCEPT | 18749 / 18745 | — |
| blink without heartbeat | ACCEPT | 65574 / 65566 | — |
| `HtbtEn = 1`, `BlinkEn = 0` | ACCEPT | 65574 / 65570 | — |

3.7 Rate. The author's factor "`P` in {2, 4, 8}: about 4.5/240" omits `P` = 6, 10, 12 and 14.
With the fraction of clock ratios that leave `65545 P` core cycles: `P = 2` 1 x 1; `P = 4`
2 x 1; `P = 6` 1 x 0.83; `P = 8` 3 x 0.67; `P = 10` 1 x 0.50; `P = 12` 2 x 0.33; `P = 14`
1 x 0.17; sum 7.2 of 240. Rate = 0.030 x 1/4 x 1/2 x 0.82 = **3.1e-3 per `pwm_perf` seed**
(author: 2e-3; same order).

3.8 Consequence, stated plainly. `pwm_perf` runs 10 seeds per regression
(`pwm_sim_cfg.hjson`:98-100); `pwm_stress_all` runs 25 seeds of five sub-sequences, one third of
which are `pwm_perf_vseq`. If the replay is faithful, the upstream regression shows a
`pwm_scoreboard.sv(384)` fatal in `pwm_perf` in about 3 % of regression runs, and more often in
`pwm_stress_all` (up to about 13 % if each sub-run is as exposed as a `pwm_perf` seed; not
analysed). **This estimate implies that the upstream nightly visibly fails, about once in
5 to 30 runs.** Either that record exists, or the replay or the estimate is wrong. The report
must not present S1 as reproduced "on a configuration `pwm_perf_vseq` generates" without this
consequence.

3.9 Evidence that would settle it.

1. One run of the full bench: `pwm_perf` with `rand_dc == 0`, `rand_blink == 16'hFFFF`,
   `rand_chan` all ones, `CLK_DIV = 0`, `DC_RESN = 0`, one channel with `BlinkEn = HtbtEn = 1`.
   Predicted: `UVM_FATAL pwm_scoreboard.sv(384)` about 131 090 core cycles after `CNTR_EN`.
2. The upstream nightly history of `pwm_perf` and `pwm_stress_all` at commits that contain the
   current scoreboard: failure signature, `CFG` value and time of failure of each failing seed.
3. Not decisive: the one public report retrieved in this audit
   (`reports.opentitan.org/hw/ip/pwm/dv/latest`, dated 2025-02-08, revision `9f20940d49`, an
   older scoreboard with the message at line 251) lists one "did not MATCH" in 50
   `pwm_stress_all` seeds and none in `pwm_perf`. It was read through an automated page summary
   and is not attributable to any class.

## 4. Exclusions and guarantees

4.1 Exclusion defines against their classes.

| Define | Assumption | Relation to the class | Quantity |
|---|---|---|---|
| `X_LATE_EN` | `e - k_e < c + 5P + 3` | Broader than the class: it is the exact complement of the necessary timing condition, and the excluded region contains accepted traces (no observable pulse; `P >= 4` alignment). Tight at `P = 2` (K-b' and one fresh pair: `G = 16` REJECT, `G = 15` ACCEPT). No tightness control at `P = 4`. | E02: 247 of 363 runs meeting the condition are rejected |
| `X_RESETDC` | not (`A = B = 0x7fff`), all modes | Exact at `DC_RESN = 1` in plain mode. At `DC_RESN = 0` it removes one accepted point. | 2^-32 of the duty space |
| `X_HTBT_EQ` | not (heartbeat and `A = B`) | Broader: removes accepted traces whose step is not observable. | 2^-16 of the free space; **4 of 16 (A, B) pairs of the reduced grid of G5** |
| `X_SYNC_EXPIRED` | `L + phi < 3` in blink and heartbeat, for every `X`, `Y`, duty | Much broader than C2. At `P = 2` it keeps `G` in 1..5 (`phi = 0`) or 1..3 (`phi = 1`) of the 1..16 admitted by `X_LATE_EN`. | 11 of 16 gap values removed (13 of 16 with `phi = 1`). Of the sweep runs with `G` in 6..15, 90 % of the long-phase runs and 40 % of the `X, Y` in 4..6 runs are accepted |
| `X_SYNC_SHORT` | blink `X != 0`; `min(X, Y) >= 2` or `L + phi < min + 1` | Broader: blink `X = 0` removed at every gap (accepted at `G = 1`: fresh trace, 55 / 50). | With `min = 0`: `G = 1`, `phi = 0` only; with `min = 1`: `G` in 1..3 |

4.2 Effect on the guarantee statement. "No rejection with the classes excluded" is a statement
about the complement of the assumptions, not about the complement of the classes. For blink and
heartbeat the assumptions remove every trace whose `PWM_EN` takes effect 6 or more core cycles
after `CNTR_EN`. The typical regression gap is about 7 (E02). **G4 and G5 therefore say nothing
about the typical regression timing at `P = 2`.** The removed region is unexplored by the formal
search; this audit found no further class in it by simulation (Section 2.3), which is not a
proof. The sentences "a CLOSURE of the false alarm direction — every class of trace on which the
checker rejects" and "Closure ... is reached for G1 to G5" are refuted in that generality. The
table of Section 3.3 ("Latest `PWM_EN` cycle 23") is wrong for stages (ii) and (iii): with
`X_SYNC_EXPIRED` the latest `PWM_EN` cycle is `c + 5 = 12`.

4.3 Depth reading. Confirmed. In the rerun of the planted control SBY reports `c_reject` at step
20; `chk_err` first holds at `t = 19`, trace cycle 18. The last step of a depth-47 run is 46. A
run of depth `D` decides trace cycles 0 to `D - 3`.

4.4 Vacuity.

| Mode | Subspace | Compared items | Source |
|---|---|---|---|
| Blink | `X <= 3` and `Y <= 3` | none: vacuous | R7; fresh trace 3/3: 29 / 0 |
| Blink | `X` in 4..5 | at least 1 on every trace | `rtl_v_s2_p2_x4` (log read) |
| Blink | `X <= 3`, `Y` in 4..5 | not established formally; two fresh traces (3/5, 2/4) compare 21 and 22 of 29 items | `small.py` |
| Heartbeat | `X <= 3` | **none: vacuous.** Each expected step re-arms the window (`mS`:571); the changing item and the next three are ignored; with `X <= 3` the next step arrives first; `prev_item` stays null, so no synchronisation runs (`mS`:358). Fresh traces `X = 2`, `X = 3`: 29 / 0 | this audit |
| Heartbeat | `X` in 4..5 | at least 1 on every trace; fresh traces compare 19 and 20 of 29 | `rtl_v_s3_p2_x4` (log read); `small.py` |

The report's wording for G5 ("For `X <= 3` some traces have fewer than 3 compared items")
understates this: no item is compared for `X <= 3`. The reduced-grid heartbeat guarantee is
meaningful for `X` in {4, 5} only: 12 (A, B) pairs, two step sizes, gaps 1..5.

4.5 Object of the guarantees. Each statement is made for the port
`checker_models/pwm_checker_master.sv` composed with the sv2v translation of the unmodified RTL,
not for the real classes; `RESULTS_E04.md` Section 7 says so. Fidelity limits:

| Limit | Carried into the statement |
|---|---|
| One channel, one `CFG` and one `PWM_EN` write, constant configuration (v2 inputs) | Yes |
| `clk_div <= 3` (`SMALL_ARITH`, `cfg_oob`) | Satisfied (`CLK_DIV <= 1`); not stated; `cfg_oob` is neither assumed nor covered in `conf_rtl.sv` |
| Single clock (core clock = bus clock) | **Not stated.** The bench runs the core clock at 0.25 to 1.0 of the bus clock |
| Start-up of AUDIT_01 D1 (`CSR_UPDATE_SKIP = 1`) | Yes |

Port against real classes on fresh traces: 2832 traces of `sweep_c3.json` at `P` = 2 and 4,
0 disagreements (2 apparent disagreements were caused by this audit's sweep, Section 1.3).

4.6 Reruns.

| Job | Result of this audit | Recorded |
|---|---|---|
| Stage (i), `P = 2` (`rtl_s1_d0r0`), current `conf_rtl.sv`, `P_END = 45` | `c_reject` and `c_few` (`N = 3`) unreached at depth 47, 255 s; `c_vac_any`@21, `_n`@25, `_pulse`@25, `_invert`@25, `_phase`@26 | identical |
| Planted defect | `c_reject` at step 20, `c_vac_invert` unreached, 94 s | identical |
| "has no driver" / "implicitly declared" | 0 in both logs; 0 in the stored logs of `rtl_s1_d1r0_a`, `rtl_s1_d0r1_b`, `rtl_s2_p2_d`, `rtl_s3_p2_e` | as claimed |
| Flattened RTL | regenerated with sv2v: identical to `build/formal/pwm_rtl_flat.v`; `build/ipgen/pwm/rtl/pwm_chan.sv`, `pwm_core.sv` identical to `artifacts/` | — |

Two provenance defects. (1) `conf_rtl.sv` was modified at 22:33, after every closed run; the logs
show three revisions (`c_reject` at line 266 in `rtl_s2_p2_d`, 271 in `rtl_s3_p2_e`, 272 now).
G2 to G5 have not been reproduced with the current file. (2) The `command` field of
`results/e04/rtl_s2_p2_d.json` gives `END=69`; the run used `P_END=70`.

4.7 Guarantee statements that are justified. Common to all: the checker **port** (default
parameters, `CSR_UPDATE_SKIP = 1`) composed with the unmodified `pwm_core`/`pwm_chan`; one clock;
one channel; configuration constant; one `CFG` and one `PWM_EN` write; `e > c`;
`k_c, k_e in {3, 4}`; `e - k_e > c - k_c`; `INVERT` and the 16-bit `PHASE_DELAY` free. Transfer
to the real classes rests on port fidelity and on AUDIT_01 D1.

| # | Statement | Basis |
|---|---|---|
| G1 | Plain, `CLK_DIV = 0`, `DC_RESN = 0`, `A`, `B` free, `c` in 6..12, `e - k_e < c + 13`: no error in trace cycles 0..44; every trace has at least 3 items compared and matched after the scoreboard's `PWM_EN` write. | Reproduced in this audit |
| G2 | Plain, `CLK_DIV = 1`, `DC_RESN = 0`, `c` in 6..12, `e - k_e < c + 23`: as G1 for cycles 0..68. | Stored log; not rerun |
| G3 | Plain, `CLK_DIV = 0`, `DC_RESN = 1`, not (`A = B = 0x7fff`), `c` in 6..12, `e - k_e < c + 23`: as G1 for cycles 0..68. | Stored log; not rerun |
| G4 | Blink, `CLK_DIV = 0`, `DC_RESN = 0`, `X` in 1..5, `Y` in 0..5, not (`A = B = 0x7fff`), `c` in 6..7, **`e - c <= 5` (`<= 3` when bit 15 of `PHASE_DELAY` is set; `<= 3` resp. `= 1` when `min(X, Y) = 1`; `= 1` with bit 15 clear when `Y = 0`)**: no error in cycles 0..68. Non-vacuous only where an item is compared: shown for `X` in 4..5 (at least one item); vacuous for `X, Y <= 3`. | Stored log; not rerun; file since modified |
| G5 | Heartbeat, `CLK_DIV = 0`, `DC_RESN = 0`, **`X` in 4..5**, `A != B` both in {0, 0x4000, 0x8000, 0xC000}, `Y` in {0x3FFF, 0x7FFF}, `c` in 6..7, **`e - c <= 5` (`<= 3` when bit 15 of `PHASE_DELAY` is set)**: no error in cycles 0..64; at least one compared item per trace. For `X <= 3` the statement is vacuous. | Stored log; not rerun; file since modified |

Not justified: any guarantee for blink or heartbeat at `e - c >= 6`; any statement for
`P >= 4` in blink or heartbeat, for `P = 8` in plain mode, for `X` or `Y` above 5, or for more
than the decided cycles; the word "closure" without the list of assumptions.

## 5. Consistency with the filed issue (lowRISC/opentitan#32615)

5.1 No statement of `upstream/ISSUE_FILED.md` is shown to be false. The trigger condition
`5P + 3 + L` is confirmed (K-b'; fresh pair at `P = 2`: gap 16 rejected, gap 15 accepted). The
blink caveat is consistent with R7 and with Section 4.4. The statement on the start-up ("the
verdict of every one of the 990 runs is unchanged") agrees with
`harness/replay/validation/startup_fidelity_compare.json` (1024 runs, 0 verdict changes); open
item 4 of `RESULTS_E04.md` ("Not checked") is out of date.

5.2 The issue does not claim that the change removes all rejections; it reports 990 runs. E04
shows that the change addresses C1 only. Private build of the changed scoreboard with the
current replay:

| Trace | Unmodified | With the suggested change |
|---|---|---|
| C1 `rtl_ctl_tight_trace1` | REJECT 6 / 2 | ACCEPT 6 / 1 |
| C2 `rtl_s2_p2_b_trace1`, `rtl_s3_p2_b_trace2` | REJECT | REJECT, same cycle (22, 26) |
| C3 `rtl_s2_p2_c_trace2`, `rtl_s2_p2_a_trace0` | REJECT | REJECT, same cycle (25, 18) |
| S1 `rtl_s3_p2_a_trace2`, `rtl_s3_p2_c_trace2` | REJECT | REJECT, same cycle (26) |
| C4 `rtl_s1_d0r1_a_trace1` | REJECT | REJECT, same cycle (28) |
| Fresh, late enable, plain 50 %, `G = 18` | REJECT 7 / 3 | ACCEPT 54 / 46 |
| Fresh, late enable, blink 3/3 (the issue's configuration) | REJECT 8 / 4 | ACCEPT 94 / 3 |
| Fresh, late enable, blink 20/30, phase delay 0 or `k_e = 3` (2 traces) | REJECT | ACCEPT 94 / 83, 95 / 75 |
| Fresh, late enable, blink 20/30, phase delay `0x8000`, `k_e = 4`, `G = 18` | REJECT 6 / 2 | **REJECT 30 / 18, cycle 69** (C2) |
| Fresh, late enable, blink 4/5, phase delay `0x8000` | REJECT 8 / 4 | **REJECT 22 / 6, cycle 53** (C2) |
| Fresh, late enable, blink `X = 0, Y = 6` | REJECT 8 / 4 | **REJECT 18 / 7, cycle 46** (C3) |
| Fresh, late enable, heartbeat `A = B = 0x4000` | REJECT 15 / 11 | **REJECT 18 / 6, cycle 44** (S1) |
| Fresh, late enable, plain `A = B = 0x7fff`, `DC_RESN = 1` | REJECT 10 / 6 | **REJECT 13 / 5, cycle 64** (C4) |
| Fresh, early enable, `pwm_phase`-like 7/11 | REJECT 12 / 4 | REJECT 12 / 4, cycle 32 (C2) |

5.3 Statements of the issue that E04 shows to be incomplete.

| # | Exact sentence | What E04 adds |
|---|---|---|
| 1 | "When `PWM_EN` is written before the fifth item (the case in the existing sequences for all but the fastest counter settings), step 3 does not happen, `synchronized` stays 0, and the four items after the enable are ignored as intended." | True, and not the end of the matter: in that regime the unmodified design is still rejected in blink and heartbeat mode (C2, C3) at `P = 2`, and for `X = 0` or `Y = 0` also at `P = 4` and 8. |
| 2 | "The practical consequence, if the analysis holds, is an occasional seed-dependent false failure at the fastest counter setting, and a false failure in any future directed test that enables a channel late." | Covers C1 only. S1 is estimated at 3e-3 per `pwm_perf` seed at `P` up to 14; C2 at 1e-4 to 1e-3 per seed. If these hold, C1 is the rarest reachable class, not the main one. |
| 3 | "Our estimate is about 5e-5 per seed, or about 0.01 expected false failures per nightly run (range 0.002 to 0.03, that is one per roughly 30 to 500 nightly runs)." | The figure is for C1 alone and is not an estimate of the false-failure rate of the bench. |
| 4 | "Rejected; blink mode; our reference model flags blink alignment that the documentation leaves unspecified \| 30 \| 30 accepted" and "No previously accepted run is rejected." | Correct for the 990 runs, whose only blink configuration (3/3) compares nothing. For blink configurations in which items are compared, 3 of 5 fresh late-enable traces remain rejected with the change. |
| 5 | "We have not seen this failure in any upstream regression result, and have not looked for one." | Section 3.8: the S1 estimate predicts visible failures; the record should now be looked for. |

## 6. What survives, as claims a paper may make

1. Five distinct triggers on which the unmodified master scoreboard and monitor, replayed on the
   real UVM classes with a scoreboard lead of 3 to 4 core cycles and the bench start-up, raise
   `uvm_fatal` on the output of the unmodified RTL. Each is reproduced on stored and on fresh
   traces; each trace is the RTL's output; the behaviour is permitted by the documentation for
   C1 to C4 and undefined for S1.
2. Two root causes account for C1 to C3: `synchronized` set by idle items before the enable (C1),
   and an expectation that starts at the bus write and runs ahead of the design by the item lead
   (C2, C3). C4 is an initialisation defect conditional on AUDIT_01 D1. S1 is a disagreement
   between scoreboard and RTL on an input the documentation leaves undefined, on which the RTL's
   reading is the more natural.
3. Bounded guarantees G1 to G3 for plain mode at `P = 2` and two configurations of `P = 4`, for
   the port composed with the RTL, with non-vacuity shown universally (at least 3 compared items
   on every trace). G1 was reproduced independently.
4. G4 and G5 as worded in Section 4.7: a gap of at most 5 core cycles, `X` in 4..5 for
   non-vacuity, 69 and 65 decided cycles.
5. The planted-defect control and the tightness control of the C1 bound at `P = 2`.
6. The suggested one-line change removes C1 and none of C2, C3, C4, S1.

Not available as claims: "closure" or "every class"; any guarantee at the regression's typical
timing in blink or heartbeat mode; any regression rate as a measured quantity; S1 as a checker
defect established against the documentation.

## 7. Required corrections

7.1 To `docs/RESULTS_E04.md`.

| # | Location | Correction |
|---|---|---|
| 1 | Status line; Section 1; Section 7 last paragraph | Replace "closure" by "bounded guarantee under the listed assumptions". State that the assumptions of C2 and C3 remove every blink and heartbeat trace with `e - c >= 6` at `P = 2`. |
| 2 | Section 3.3, depth table, stages (ii) and (iii) | Latest `PWM_EN` cycle is 12, not 23. |
| 3 | Section 7, G4 and G5 | State the gap bound explicitly. G5: "For `X <= 3` no item is compared; the statement is vacuous there." State the single-clock limit of the port. |
| 4 | Section 3.2, C2 trigger; R8 | The trigger is necessary, not sufficient. Add the two regimes of Section 2.3 of this audit. Reconcile the measured `L` of `e04_lead_law.py` with the formula of Section 1. |
| 5 | Section 3.7, C2 | Replace "Order 1e-6" by the estimate of Section 2.4 of this audit (order 1e-4 for `pwm_rand_output`, order 1e-3 for `pwm_phase`), labelled hypothesis. Delete "is outside the trigger at `L = 3`" for `pwm_phase_vseq`, or restrict it to `L + phi <= 4`. Add `pwm_heartbeat_wrap_vseq`. |
| 6 | Section 3.7, S1 | `P` in {2, 4, 6, 8, 10, 12, 14}; 7.2/240; about 3e-3 per seed. Add `pwm_stress_all_vseq`. State the consequence of Section 3.8 of this audit. |
| 7 | Section 3.2, S1; Section 3.1 kind (b) | Adopt the wording of Section 3.3 of this audit. |
| 8 | Section 3.2, C3 | State that `rtl_s2_p2_a_trace0` fails through window expiry. State that the trigger is not sufficient. |
| 9 | Section 7, item 4 | "`X_LATE_EN`, `X_RESETDC` and `X_HTBT_EQ` are exact" is wrong in the sense of "equal to the class": each removes accepted traces. `X_HTBT_EQ` removes 4 of 16 duty pairs of the G5 grid. |
| 10 | Section 5, item 4 | The E02 and E03 verdicts under the revised replay have been checked (`startup_fidelity_compare.json`). |
| 11 | Section 2 or 3.3 | Record that `conf_rtl.sv` was edited after the closed runs, and rerun G2 to G5 with the final file or state the differences. Correct the `command` field of `rtl_s2_p2_d.json`. |
| 12 | Section 3.6 or 5 | Add: the suggested upstream change leaves C2, C3, C4 and S1 rejected (Section 5.2 of this audit). |

7.2 Proposed follow-up comment for the upstream issue. Text only; nothing has been posted. It
should not be posted before item 1 of Section 3.9 or an inspection of the nightly record, because
its third paragraph predicts failures that upstream can check at once.

> Follow-up, with the same caveats as the report above (reduced Verilator environment, unmodified
> monitor and scoreboard classes, traces from the unmodified `pwm_core`; not reproduced in the
> dvsim bench).
>
> 1. The change suggested above addresses only the late-enable case. We have since found further
>    cases in which the unmodified scoreboard raises "did not MATCH" on correct DUT output, with
>    `PWM_EN` written *before* the fifth item, and the suggested change does not affect them:
>    - Blink and heartbeat at `CLK_DIV=0, DC_RESN=0`: the scoreboard starts its blink count at
>      the `PWM_EN` address phase (lines 165-167) and counts every monitor item (568-574),
>      including idle items that precede the DUT-side enable. When it is about four or more items
>      ahead, the four-item window re-armed at line 571 expires while the DUT is still in the
>      previous blink phase, and line 384 fires. With a phase delay whose top bit is set this
>      happened in our runs for `BLINK_PARAM` values of any size (for example `X=7, Y=11`,
>      duty cycles `0x4000`/`0xC000`, phase delay `0xAAAA`, as in `pwm_phase_vseq`), when the
>      enable took effect an even number of core cycles (8 or more) after `CNTR_EN` and four
>      cycles after its address phase.
>    - Blink with `BLINK_PARAM.X = 0` or `Y = 0`: the expectation leaves the one-cycle phase on
>      an item that precedes the DUT-side enable; the later resynchronisation (lines 314-321)
>      reloads the counter of the wrong phase. Seen at `CLK_DIV`/`DC_RESN` giving 2, 4 and 8
>      core clocks per pulse cycle.
> 2. Heartbeat with `DUTY_CYCLE.A == DUTY_CYCLE.B`: the scoreboard takes `LargeB` (lines 440,
>    535) and predicts one step to `A + Y + 1`; `pwm_chan` holds `A` (`pattern_repeat`). The
>    documentation describes only `B > A` and `B < A`. `pwm_perf_vseq` generates this case
>    (`A = B`, unconstrained `BlinkEn`/`HtbtEn`). The mismatch is observable only for
>    `A = B = 0`, `X = Y = 0xFFFF`, where the prediction is clamped to `0xFFFF` after 65536
>    pulse cycles; in our environment line 384 fires about 65545 pulse cycles after the enable.
> 3. If our reading of the sequences is right, case 2 should occur in roughly 3 in 1000
>    `pwm_perf` seeds (pulse cycles of up to about 14 core clocks, so that 65545 pulse cycles
>    fit into the test), and also in the `pwm_perf_vseq` sub-sequences of `pwm_stress_all`.
>    This is an estimate from source reading; we have not checked it against regression
>    results. A failing seed would show all heartbeat channels with `A = B = 0`,
>    `X = Y = 0xFFFF` and the fatal late in the test. If no such failure has ever been seen, our
>    environment or estimate is wrong and we would like to know.
> 4. A further start-up observation, by reading only: `duty_cycle` has no initialiser (line 50),
>    and the reset branch of `compare_trans` that sets `0x7fff` (lines 422-423) appears not to
>    execute in a single-reset run, while `csr_update` skips a `DUTY_CYCLE` write equal to the
>    reset value. A channel run at `A = B = 0x7fff` would then be predicted with duty 0. The
>    existing sequences reach this only by a 2^-32 draw.
>
> None of this changes the description of the late-enable case above. The frequency estimate
> given there (about 5e-5 per seed) covers that case only.

## Appendix: scratch files (`build/audit_e04/`)

`h.py` (RTL and replay helper), `stored.py`, `fresh.py` / `fresh.out`, `perf.py`, `small.py`,
`sweep_c2.py` with `sweep_c2_P*_*.json`, `sweep_c3.py` with `sweep_c3.json` / `sweep_c3.out`,
`portx.py`, `vlog.py`, `fixbuild.py`, `fixrun.py`, `fixtest.py` / `fixtest.out`,
`patched/pwm_scoreboard.sv` (copy), `fix/replay_tb`, `formal/a_s1_d0r0.*`, `formal/a_planted.*`,
`pwm_rtl_flat.v`, `tr/` (traces).
