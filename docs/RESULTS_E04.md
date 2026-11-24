# Session report: E04 — false-alarm classes of the PWM master scoreboard and bounded statements under listed assumptions

Date: 2026-11-23. Author: E04 agent (subagent of the lead). Commit range: uncommitted.
Revision 2, after the adversarial audit `docs/AUDIT_E04.md`. Revision 1 is kept as
`results/e04/run1/RESULTS_E04_revision1.md.txt`; every change is listed in Section 4.

Status: **five trigger classes found and reproduced on the real UVM classes; they reduce to two
root causes (C1; C2 with C3), one initialisation defect conditional on a start-up reading (C4),
and one disagreement on an input the documentation leaves undefined (S1). Bounded statements
G1 to G5 hold under the assumptions listed in Section 7. The search is not a closure: it does not
establish that these are all classes. In blink and heartbeat mode the assumptions remove every
trace whose `PWM_EN` takes effect 6 or more core cycles after `CNTR_EN` at pulse period 2.**

## 1. Objective

Find classes of trace on which the master OpenTitan PWM checker (monitor and scoreboard,
lowRISC/opentitan@d19cc6e4) rejects the real, unmodified `pwm_core` RTL, by counterexample-guided
exclusion on the product machine `harness/formal/conf_rtl.sv`; confirm each on the real UVM
classes; and state, for each explored configuration space, the bounded statement that the
remaining search justifies, together with every assumption under which it was obtained.

The assignment asked for a closure ("every class"). That objective is not met and is not claimed:
an unreached cover is a statement about the complement of the assumptions used, not about the
complement of the classes (Section 7), and the assumptions used for C2 and C3 are much broader
than those classes.

Symbols:

| Symbol | Meaning |
|---|---|
| `P` | Pulse period in core cycles, `(CLK_DIV + 1) * 2^(DC_RESN + 1)`. |
| `c`, `e` | Cycle (index after reset release) at which `CFG.CNTR_EN` and `PWM_EN` take effect in the core domain. |
| `G` | Gap `e - c`. |
| `k_c`, `k_e` | Scoreboard lead (GLOSSARY) over the `CFG` and the `PWM_EN` write, in core cycles. Every E04 run uses 3 to 4. |
| `L` | `#{m : m = jP, j >= 1, G - k_e - 2 <= m <= G}`: the number of idle monitor items between the scoreboard's `PWM_EN` write and the cycle `e + 2`. |
| `phi` | 1 when the phase delay masked to the resolution is non-zero, else 0. |
| `D` | **Item lag**: the number of monitor items by which the scoreboard's blink expectation runs ahead of the design. Measured as (index, counted from the scoreboard's `PWM_EN` write, of the first item that shows the second blink phase) minus `(X + 1)`. At `P = 2`: `D = L + phi - 1` (Section 3.3). |
| `lo`, `hi` | `min(X, Y)`, `max(X, Y)` in blink mode; both `X` in heartbeat mode. |

Source prefixes: `mS` = `artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv`, `mM` =
`.../pwm_monitor/pwm_monitor.sv`, `mV` = `.../dv/env/seq_lib/pwm_base_vseq.sv`, `RC` =
`build/ipgen/pwm/rtl/pwm_chan.sv`, ToO = `doc/theory_of_operation.md`.

## 2. Work performed

Revision 1 (19:40 to 22:45):

1. Read the lead's run `build/formal/rtl_m_excl` (log kept as `results/e04/lead_rtl_m_excl.out`).
2. Extended `harness/formal/conf_rtl.sv` (range parameters, mode defines, exclusion defines
   `X_LATE_EN`, `X_RESETDC`, `X_HTBT_EQ`, `X_SYNC_EXPIRED`, `X_SYNC_SHORT`, vacuity covers,
   `CSR_SKIP0`, `ONLY_RESETDC`, `VAC_ONLY`), `harness/formal/run_conf.sh` (`DOCKER=1`, atomic sv2v
   output, names of unreached covers) and `harness/formal/validate_rtl_witness.py` (cover-to-trace
   mapping, four checks, classification, private files).
3. Wrote `experiments/e04_closure.py` (driver), `experiments/e04_scout.py` and
   `experiments/e04_lead_law.py` (simulation pre-screens).
4. Benchmarked three solvers; ran the exclusion loop and the controls (run 1, Section 3.4).

Revision 2 (23:00 onwards), in response to `docs/AUDIT_E04.md`:

5. Froze `harness/formal/conf_rtl.sv` (sha256 prefix `081f262caa7e81ea`; the changes since run 1
   are comments and the cover `c_cfg_oob`) and archived the records of run 1 under
   `results/e04/run1/`. `e04_closure.py` now stores the SBY script that was run and the hashes of
   `conf_rtl.sv`, `run_conf.sh`, the checker port and the flattened RTL in each job record.
6. Reran the jobs behind G1 to G5, the vacuity jobs and the controls with the frozen file (run 2,
   Section 3.4).
7. Re-derived the trigger of C2 and C3 from the scoreboard source and verified it on fresh traces
   with the real classes: `experiments/e04_c2_trigger.py` (3500 runs), `e04_c2_directed.py`
   (16 runs, including the audit's counterexamples) (Section 3.3).
8. Reproduced the evaluation of the change suggested in lowRISC/opentitan#32615 on every E04
   witness with a private build: `experiments/e04_fix_eval.py` (Section 3.10).
9. Reproduced S1 on `pwm_perf_vseq` configurations at `P` = 2, 4 and 6:
   `experiments/e04_s1_perf.py` (Section 3.9).

Not changed: `spec/`, `checker_models/`, `harness/replay/`, `harness/formal/conf_top2.sv`,
`upstream/`, `README.md`, `MEMORY.md`. Nothing was posted anywhere.

## 3. Results

### 3.1 Classification rule

A witness is the trace of a reached `c_reject`. `validate_rtl_witness.py` applies four checks:
(1) re-simulation of the original SystemVerilog RTL reproduces the pin, `en` and `start_cntr`
columns; (2) the Python checker port rejects; (3) the documentation-only oracle, both layers;
(4) the real, unmodified UVM classes (`harness/replay`, default mode: bench start-up and
`csr_update` rule) with the same write times.

| Kind | Condition | Meaning |
|---|---|---|
| (a) CONFIRMED FALSE ALARM | 1 holds, 4 rejects, 3 silent in both layers | The checker rejects behaviour the documentation permits. |
| (b) REJECTION, SILENT-DEFAULT ONLY | 1 holds, 4 rejects, 3 reports a silent-default deviation only | Description of the oracle output only. It does not mean that the RTL deviates from a norm: a silent default is a choice of the oracle where the documentation sets none. The standing of each such class is decided by reading the documentation (S1: Section 3.9). |
| (c) REJECTION, SPEC VIOLATION BY RTL | 1 holds, 4 rejects, 3 reports a specification violation | RTL-versus-documentation discrepancy. |
| (d) NOT CONFIRMED | 1 fails or 4 accepts | Not a finding. |

No witness of kind (c) or (d) remains. All 84 witness traces of run 1 and all 84 of run 2 (rejection, vacuity and `c_few` traces)
are reproduced by re-simulation of the original RTL.

### 3.2 Classes and root causes

| Root cause | Class | Standing | Mechanism (original source) | Trigger region | Witnesses (`results/e04/` unless a path is given) |
|---|---|---|---|---|---|
| **R-A.** `synchronized` is set by idle items before the enable. | **C1** late enable | False alarm. ToO 135-136 permits enabling while the counter runs. | The monitor emits one idle item per pulse cycle for a disabled channel (`mM`:135-136, 179-196). The scoreboard ignores `SettleTime = 4` (`mS`:29, 375, 400), compares the fifth and sets `synchronized` (`mS`:391-393). The `PWM_EN` write re-arms `ignore_state_change` (`mS`:171) and does not clear `synchronized` (only `CFG` does, `mS`:192); the settle window after the enable is void (`mS`:375); `uvm_fatal` at `mS`:384. `synchronized` is 1 before `PWM_EN`. | `e - k_e >= c + 5P + 3`, and an observable pulse. Necessary, not sufficient (E02: 247 of 363 runs meeting the timing condition are rejected). | `results/e03/rtl_m_real_trace0.txt`; `rtl_ctl_tight_trace1.txt` (boundary, cycle 20) |
| **R-B.** The blink expectation starts at the bus write and runs ahead of the design. The scoreboard initialises its blink state at its `PWM_EN` write (`mS`:165-167) and counts one expected pulse cycle per monitor item, compared or ignored (`mS`:568-574), including idle items that precede the design-side enable (`RC`:92-102). The expectation is `D` items ahead. `synchronized` is 0 at the failing item, or is set by it. | **C2** lag reaches the settle window (blink and heartbeat, phases of any length) | False alarm. ToO 166-167, 196-197: the sequence starts when the channel is enabled. | On an expected phase change `ignore_state_change` is re-armed to 4 (`mS`:571); the changing item and the next three are ignored (`mS`:375, 400). *Expiry* (`D >= 4`): the window ends while the design is still in the old phase; that item equals `prev_item` or `prev_item` is null, no synchronisation runs (`mS`:358), and it is compared against the new-phase expectation (`mS`:384). *Wrong advance* (`D = 3`): the design's first new-phase item arrives with the counter at 0 and `blink_cnt = lo - 3 < SettleTime` (untrusted, `mS`:303); `synchronize_blink_state` selects "advance" from `ignore_state_change > 0` being false (`mS`:310, 322-324) and moves an expectation that is already ahead (`mS`:384 on the same item). | `hi >= 4`, observably different duty in consecutive phases, and `D >= 4` (any `lo >= 3`), or `D = 3` and `3 <= lo <= 6`. Section 3.3. | Blink: `rtl_s2_p2_b_trace1.txt` (cycle 22, expiry). Heartbeat: `rtl_s3_p2_b_trace2.txt` (cycle 26, expiry) |
| R-B | **C3** short phase overrun (blink; heartbeat with `X <= 2` compares nothing) | False alarm. ToO 167: `X = 0` and `Y = 0` are legal. | A phase of `lo + 1 <= D` pulse cycles has been passed by the expectation before the design enters it. "Rewind" reloads the counter of the phase the expectation is in (`mS`:314-321), which is not the phase the design has entered; or the window expires as in C2 with the expectation one phase further. | `hi >= 4`, `lo <= 2`, `D >= lo + 1`, different duty. Not sufficient at the margin (Section 3.3). | `rtl_s2_p2_c_trace2.txt` (`X=0, Y=4`, cycle 25, rewind); `rtl_s2_p2_a_trace0.txt` (`X=0, Y=4`, `L = 4`, cycle 18: this witness fails through expiry of the window, not through the rewind) |
| **R-C.** Initialisation, conditional on the start-up reading. | **C4** `DUTY_CYCLE` left at its reset value | False alarm if the reset branch does not execute in the full bench. `0x7fff` is the documented reset value. | This is exactly `checker_models/AUDIT_01.md` D1. Every sequence writes `DUTY_CYCLE` through `set_duty_cycle` (`mV`:118-124): `set` followed by `csr_update`; none uses `csr_wr`. `csr_update` issues no write when the value equals the mirrored reset value (`csr_utils_pkg.sv`:137). The scoreboard's `duty_cycle` keeps its declaration value 0 (`mS`:50; `mS`:223-225 not executed); the only assignment of `0x7fff` is in the reset branch (`mS`:422-423), which does not execute in a single-reset run. Expected active count 0 (`mS`:584); `mS`:384. | `A = B = 0x7fff`, `DC_RESN >= 1`. | `rtl_s1_d0r1_a_trace1.txt` (cycle 28) |
| **R-D.** Scoreboard and RTL disagree on an input the documentation leaves undefined. | **S1** heartbeat with `DUTY_CYCLE.A = B` | Operationally a false alarm; not a documentation-backed checker defect of the standing of C1 to C3 (Section 3.9). | The scoreboard takes `dc_mod = LargeB` when `A = B` (`mS`:440, 535) and predicts one step to `A + Y + 1` (`mS`:446-448, clamped at `mS`:546-551); `pwm_chan` holds `A` (`pattern_repeat`, `RC`:137, 170-171). | Heartbeat, `A = B`, the step `A + Y + 1` observably different from `A` at the resolution, `X >= 4`. | `rtl_s3_p2_a_trace2.txt`, `rtl_s3_p2_c_trace2.txt` (cycle 26); `directed_htbt_eq_perf_like.txt` |

C2 and C3 are one defect for the purpose of a fix (three failure branches of R-B: expiry, wrong
advance, rewind in the wrong phase) and are distinct from C1. They are kept as two trigger regions
because the assumptions `X_SYNC_EXPIRED` and `X_SYNC_SHORT` were introduced separately.

Qualification of C4. The verdict depends on the start-up model of the replay engine. Its owner
changed that model during the session (21:50 to 21:57); the implementation is validated in
`harness/replay/validation/startup_fidelity_compare.json`. The reading that the reset branch does
not execute has never been executed in the full bench.

| Replay mode | Verdict on `rtl_s1_d0r1_a_trace1.txt` |
|---|---|
| Default: bench start-up (reset branch not executed), `csr_update` rule | REJECT, `uvm_fatal` at cycle 28, `duty_cycle_0` write skipped |
| `--force-writes` | ACCEPT |
| `--legacy-reset` | ACCEPT |

### 3.3 Trigger of C2 and C3, re-derived

Derivation from `mS`. Let the expectation be `D` items ahead and let the design change phase.
The expectation changed phase `D` items earlier, at item `n0`, and re-armed the window
(`mS`:571): items `n0 .. n0+3` are ignored (`mS`:375, 400).

| Lag | State when the design's first new-phase item arrives | Branch | Outcome |
|---|---|---|---|
| `D <= 2`, `lo >= D` | Window open (`ignore_state_change > 0`), expectation in the same phase | "Rewind" (`mS`:310-321) if `prev_item` is set, else ignored | Accepted; synchronised by rewind |
| `D >= lo + 1`, `lo <= 2` | Expectation has passed through the short phase and is in the next one | Rewind reloads the counter of the wrong phase (`mS`:314-321), or the window expires in the wrong phase | `uvm_fatal` (C3) |
| `D = 3`, `3 <= lo <= 6` | `ignore_state_change = 0`, `blink_cnt = lo - 3 < 4`: untrusted (`mS`:303) | "Advance" (`mS`:322-324) | `uvm_fatal` on the same item (C2, wrong advance) |
| `D = 3`, `lo >= 7` | `ignore_state_change = 0`, `blink_cnt >= 4`: trusted, no synchronisation; the item is compared against the correct phase | Compared, matched | Accepted; synchronised by rewind at the next transition |
| `D >= 4`, `lo >= 3` | The item `n0 + 4` is an old-phase item and is compared against the new-phase expectation (`mS`:375) | none (`mS`:358 false) | `uvm_fatal` (C2, expiry), for phases of any length |

Rule: with `hi >= 4` and observably different duty in consecutive phases, the trace is rejected
if and only if `D >= min(lo + 1, 3)` and not (`D = 3` and `lo >= 7`). With `hi <= 3` no item is
compared.

Lag as a function of the write timing, `P = 2`: `D = L + phi - 1` for `G >= 2`. A non-zero masked
phase delay adds one because the design defers its duty update by one pulse cycle
(`RC`:58-63). Consequently, at `P = 2`:

| Lag | Timing | Rejected configurations |
|---|---|---|
| `D >= 4` | `phi = 1`, `k_e = 4`, `G` even and at least 8 | Every blink or heartbeat configuration with `hi >= 4` and an observable phase change, **for phases of any length** (`pwm_phase_vseq`-style 7/11, 15/23; 1000/3000) |
| `D = 3` | `phi = 1` and `G >= 6` otherwise; or `phi = 0`, `k_e = 4`, `G` even and at least 8 | `lo <= 6` |
| `D = 2` | `phi = 0` and `G >= 6` otherwise; `phi = 1`, `G` in 4..5 | `lo <= 1` |
| `D = 1` | `phi = 0`, `G` in 4..5; `phi = 1`, `G` in 2..3 | `lo = 0` |

Revision 1 stated the trigger as `L + phi >= 3` (`D >= 2`) with a short phase. That was not
sufficient (`D = 2` rejects only `lo <= 1`; the audit's trace `X = 4, Y = 5`, `G = 7`, `k_e = 3`,
`phi = 0` has `D = 2` and is accepted) and wrongly limited to short phases (`D >= 4` rejects every
phase length). The item count used by `e04_lead_law.py` (R8 of revision 1) was a measured count
of items up to cycle `e + 2`; it equals `L` of Section 1, and the shift "plus one when the first
phase is inactive" reported there was an artefact of that count. The lag `D` removes it: the
verdict does not depend on which phase is active.

For `P >= 4` no closed form of `D` is given; `D` is measured. Observed range in 4000 port runs
each: `D <= 3` at `P = 4` and at `P = 8` (for `X >= 1`); `D = 3` occurs in 0.75 % and 0.3 % of the
sampled runs.

Verification on fresh traces (original RTL, real UVM classes in the default replay mode,
`k_c, k_e in {3, 4}`, `c` in 6..12, all gaps admitted by `X_LATE_EN`, `X`, `Y` in 0..9 and a fifth
of the runs with `X` in {7, 11, 15, 20, 30}, `Y` in {11, 17, 23, 30}). Each run writes its own
trace file (process id and job index); 0 `HARNESS_ERROR`, 0 disagreements between the Python
port and the real classes, **0 spurious results** in 3500 runs.

| Sweep | Runs | Rule and real classes agree | Rejected without a predicted branch | Predicted and accepted | Rejections by branch (expiry / wrong advance / overrun) |
|---|---|---|---|---|---|
| Blink, `P = 2` | 1500 | 1499 | 0 | 1 (overrun) | 70 / 170 / 306 |
| Heartbeat, `P = 2` | 700 | 700 | 0 | 0 | 38 / 73 / 0 |
| Blink, `P = 4` (`DC_RESN = 1`) | 800 | 800 | 0 | 0 | 0 / 0 / 91 |
| Blink, `P = 8` | 500 | 498 | 0 | 2 (overrun, `X = 0`) | 0 / 0 / 27 |
| Total | 3500 | 3497 | 0 | 3 | |

The lag formula equals the measured lag in 1363 of 1379 (blink) and 641 of 645 (heartbeat) runs
at `P = 2`, `X >= 1`; every difference is at `G = 1` (measured -1 or 0). The three over-predictions
are `X = 5, Y = 0, D = 4` and `X = 0` at `P = 8`, where the measured lag is not meaningful because
the first phase is the partial pulse cycle alone. Command:
`python3 experiments/e04_c2_trigger.py --mode blink --P 2 --n 1500 --seed 101 --replay --out results/e04/c2_trigger_blink_P2.json`
(and `htbt 2 700 102`, `blink 4 800 103`, `blink 8 500 104`).

Directed runs, including the audit's counterexamples (`python3 experiments/e04_c2_directed.py`,
sequential; `results/e04/c2_directed.json`): 16 of 16 verdicts of the real classes equal the
prediction.

| Case (`P = 2`) | `L` | `phi` | Lag `D` (formula / measured) | Predicted | Real classes | Port |
|---|---|---|---|---|---|---|
| pwm_phase-like X=7 Y=11, k_e=4, G=8 | 4 | 1 | 4 / 4 | C2-expiry | REJECT (4 compared) | REJECT |
| pwm_phase-like X=15 Y=23, k_e=4, G=10 | 4 | 1 | 4 / 4 | C2-expiry | REJECT (12 compared) | REJECT |
| pwm_phase-like X=11 Y=17, k_e=4, G=14 | 4 | 1 | 4 / 4 | C2-expiry | REJECT (8 compared) | REJECT |
| pwm_phase-like X=7 Y=11, k_e=4, G=9 (odd gap) | 3 | 1 | 3 / 3 | accept | ACCEPT (45 compared) | ACCEPT |
| pwm_phase-like X=7 Y=11, k_e=3, G=8 | 3 | 1 | 3 / 3 | accept | ACCEPT (45 compared) | ACCEPT |
| pwm_phase-like X=7 Y=11, k_e=4, G=8, phase delay 0x5555 (channels 1, 4) | 4 | 0 | 3 / 3 | accept | ACCEPT (45 compared) | ACCEPT |
| X=1000 Y=3000, phase 0x8000, k_e=4, G=12 | 4 | 1 | 4 / 4 | C2-expiry | REJECT (997 compared) | REJECT |
| X=4 Y=5, phase 0, k_e=3, G=7 (audit: L=3, accepted) | 3 | 0 | 2 / 2 | accept | ACCEPT (39 compared) | ACCEPT |
| X=4 Y=5, phase 0, k_e=4, G=8 | 4 | 0 | 3 / 3 | C2-advance | REJECT (3 compared) | REJECT |
| X=4 Y=5, phase 0x8000, k_e=3, G=6 | 3 | 1 | 3 / 3 | C2-advance | REJECT (3 compared) | REJECT |
| X=7 Y=7, phase 0, k_e=4, G=8 (lag 3, both phases >= 8) | 4 | 0 | 3 / 3 | accept | ACCEPT (31 compared) | ACCEPT |
| X=7 Y=7, phase 0x8000, k_e=4, G=8 (lag 4) | 4 | 1 | 4 / 4 | C2-expiry | REJECT (4 compared) | REJECT |
| X=20 Y=30, phase 0x8000, k_e=4, G=5 (lag 2) | 2 | 1 | 2 / 2 | accept | ACCEPT (165 compared) | ACCEPT |
| X=0 Y=9, phase 0, k_e=3, G=4 | 2 | 0 | 1 / 1 | C3-overrun | REJECT (7 compared) | REJECT |
| X=7 Y=0, phase 0, k_e=3, G=4 | 2 | 0 | 1 / 1 | C3-overrun | REJECT (4 compared) | REJECT |
| X=7 Y=0, phase 0, k_e=3, G=3 (lag 0) | 1 | 0 | 0 / 0 | accept | ACCEPT (37 compared) | ACCEPT |

C2 at `P = 4`. The port sweep at `P = 4` (4000 runs) contains 12 runs with `D = 3` and
`3 <= lo <= 6`; all 12 are rejected by the real classes (`results/e04/c2_p4_advance.json`). All
have phase delay `0xC000`, `k_e = 4`, `G = 2 mod 4` and a first-phase duty of at least 75 %. The
audit found no C2 rejection at `P = 4` in 1632 runs; the two results differ because the region is
narrow (0.3 % of the sampled runs). No lag of 4 was observed at `P >= 4`, so phases longer than 7
are not affected there.

### 3.4 Stage tables

Common to every job: checker port `CHECKER_MASTER` (default parameters), `NO_ORACLE`, scoreboard
lead 3 to 4 on both writes, `PWM_EN` after `CNTR_EN`, `INVERT`, 16-bit `PHASE_DELAY` and
`DUTY_CYCLE.A/B` free within the mode. Excluded classes are named by class: `X_LATE_EN` (C1),
`X_SYNC_EXPIRED` (C2), `X_SYNC_SHORT` (C3), `X_RESETDC` (C4), `X_HTBT_EQ` (S1). A run of depth
`D_sby` decides trace cycles 0 to `D_sby - 3` (a cover in a clocked block reports the previous
step; confirmed by the audit). `CNTR_EN` cycle: 6 to 12 in stage (i), 6 to 7 in stages (ii),
(iii). Solver: Yices 2.8.0 in the image `tapeout-toolchain:20261123`, except the benchmark rows.

Run 1 (19:45 to 22:35; `conf_rtl.sv` was edited between jobs: the logs show `c_reject` at source
lines 266, 271 and 272; the edits added parameters, covers and comments). Records:
`results/e04/run1/`. In run 1 the jobs started before 20:35 passed `P_END = D_sby - 1`, so their
own `c_few` is void (K3); the `command` field of those records was regenerated later and shows
`END = D_sby - 2`; the script actually run is the `.sby` text in the log directory.

| Stage | Job | Space | Excluded classes | Depth | Wall time (s) | Outcome | `c_vac_*` covers reached (cover@step) |
|---|---|---|---|---|---|---|---|
| bench | `rtl_bench_yices` (yices) | plain, CLK_DIV=0, DC_RESN=0 | C1 | 47 | 112 | c_reject unreached to depth 47 | any@21, n@25, pulse@25, invert@25, phase@26 |
| bench | `rtl_bench_bitwuzla` (bitwuzla) | plain, CLK_DIV=0, DC_RESN=0 | C1 | 47 | 202 | c_reject unreached to depth 47 | any@21, invert@25, n@25, pulse@25, phase@26 |
| bench | `rtl_bench_z3` (z3) | plain, CLK_DIV=0, DC_RESN=0 | C1 | 47 | 1724 | c_reject unreached to depth 47 | any@21, n@25, invert@25, pulse@25, phase@26 |
| i | `rtl_s1_d0r0` | plain, CLK_DIV=0, DC_RESN=0 (P=2) | C1 | 47 | 274 | c_reject unreached to depth 47 | any@21, n@25, pulse@25, invert@25, phase@26 |
| i | `rtl_s1_d1r0_a` | plain, CLK_DIV=1, DC_RESN=0 (P=4) | C1 | 71 | 616 | c_reject unreached to depth 71 | any@31, n@39, pulse@39, invert@39, phase@41 |
| i | `rtl_s1_d0r1_a` | plain, CLK_DIV=0, DC_RESN=1 (P=4) | C1 | 71 | 155 | c_reject reached at step 30: CONFIRMED FALSE ALARM | any@29, n@37, phase@37, pulse@37, invert@37 |
| i | `rtl_s1_d0r1_b` | plain, CLK_DIV=0, DC_RESN=1 (P=4) | C1 C4 | 71 | 3719 | c_reject unreached to depth 71 | any@29, n@37, phase@37, pulse@37, invert@37 |
| i | `rtl_s1_d1r1_b` | plain, CLK_DIV=1, DC_RESN=1 (P=8), CNTR_EN at 6..7 | C1 C4 | 113 | | not run | |
| i | `rtl_s1_d0r1_skip0` | plain, CLK_DIV=0, DC_RESN=1, DUTY_CYCLE = reset value, DUTY_CYCLE write seen by the scoreboard | C1 ONLY_RESETDC CSR_SKIP0 | 71 | stopped | STOPPED before depth 71: c_reject unreached through step 55 (trace cycles 0..53) | any@31, invert@39, n@39, pulse@39, phase@40 |
| i | `rtl_s1_d0r1_skip0n` | as rtl_s1_d0r1_skip0, CNTR_EN at 6..7 | C1 ONLY_RESETDC CSR_SKIP0 | 66 | 771 | c_reject unreached to depth 66 | any@31, invert@39, n@39, pulse@39, phase@40 |
| control | `rtl_ctl_tight` | as rtl_s1_d0r0, C1 bound relaxed by one cycle | C1 | 47 | 51 | c_reject reached at step 22: CONFIRMED FALSE ALARM | any@21, invert@25, n@25, pulse@25, phase@26 |
| control | `rtl_ctl_planted` | as rtl_s1_d0r0, planted defect in a copy of the checker port | C1 | 47 | 113 | c_reject reached at step 20 | any@21, n@25, pulse@25, phase@26 |
| ii | `rtl_s2_p2_a` | blink, P=2, X,Y<=5 | C1 C4 | 71 | 128 | c_reject reached at step 20: CONFIRMED FALSE ALARM | any@21, n@27, invert@29, pulse@29, phase@30 |
| ii | `rtl_s2_p2_b` | blink, P=2, X,Y<=5 | C1 C4 C3 | 71 | 328 | c_reject reached at step 24: CONFIRMED FALSE ALARM | any@21, n@27, invert@29, pulse@29, phase@30 |
| ii | `rtl_s2_p2_c` | blink, P=2, X,Y<=5 | C1 C4 C2 | 71 | 434 | c_reject reached at step 27: CONFIRMED FALSE ALARM | any@21, n@27, invert@29, pulse@29, phase@30 |
| ii | `rtl_s2_p2_d` | blink, P=2, X,Y<=5 | C1 C4 C2 C3 | 71 | 5600 | c_reject unreached to depth 71 | any@21, n@27, invert@29, pulse@29, phase@30 |
| ii | `rtl_s2_p4_d` | blink, CLK_DIV=0, DC_RESN=1 (P=4), X,Y<=5 | C1 C4 C2 C3 | 107 | | not run | |
| ii | `rtl_s2_small` | blink, P=2, X,Y<=3 (FIDELITY M1) | C1 C4 | 61 | stopped | STOPPED before depth 61: c_reject unreached through step 50 (trace cycles 0..48) | none |
| iii | `rtl_s3_p2_a` | heartbeat, P=2, X<=5 | C1 C4 | 67 | 518 | c_reject reached at step 28: REJECTION, SILENT-DEFAULT ONLY | any@21, n@27, invert@29, pulse@29, phase@30 |
| iii | `rtl_s3_p2_b` | heartbeat, P=2, X<=5 | C1 C4 S1 | 67 | 449 | c_reject reached at step 28: CONFIRMED FALSE ALARM | any@21, n@27, invert@29, pulse@29, phase@30 |
| iii | `rtl_s3_p2_c` | heartbeat, P=2, X<=5 | C1 C4 C2 C3 | 67 | 232 | c_reject reached at step 28: REJECTION, SILENT-DEFAULT ONLY | any@21, n@27, pulse@29, invert@29, phase@30 |
| iii | `rtl_s3_p2_d` | heartbeat, P=2, X<=5, A, B, Y free (16 bit) | C1 C4 S1 C2 C3 | 67 | stopped | STOPPED before depth 67: c_reject unreached through step 32 (trace cycles 0..30) | any@21, n@27, invert@29, pulse@29, phase@30 |
| iii | `rtl_s3_p2_e` | heartbeat, P=2, X<=5, A,B in {0,0x4000,0x8000,0xC000}, Y in {0x3FFF,0x7FFF} | C1 C4 S1 C2 C3 | 67 | 5440 | c_reject unreached to depth 67 | any@21, n@27, invert@29, pulse@29, phase@30 |
| iii | `rtl_s3_p4_d` | heartbeat, CLK_DIV=0, DC_RESN=1 (P=4), X<=5 | C1 C4 S1 C2 C3 | 99 | | not run | |
| vacuity | `rtl_v_s1_d0r0` | plain, P=2 | C1 | 47 | 47 | c_few unreached to depth 47: every trace has at least N compared items | n/a |
| vacuity | `rtl_v_s1_d1r0` | plain, CLK_DIV=1, DC_RESN=0 (P=4) | C1 | 71 | 84 | c_few unreached to depth 71: every trace has at least N compared items | n/a |
| vacuity | `rtl_v_s1_d0r1` | plain, CLK_DIV=0, DC_RESN=1 (P=4) | C1 C4 | 71 | 129 | c_few unreached to depth 71: every trace has at least N compared items | n/a |
| vacuity | `rtl_v_s2_p2` | blink, P=2, X,Y<=5 | C1 C4 C2 C3 | 71 | 82 | c_few reached at step 70: some trace has fewer than N compared items | n/a |
| vacuity | `rtl_v_s2_p2_x4` | blink, P=2, X in 4..5, Y<=5 | C1 C4 C2 C3 | 71 | 167 | c_few unreached to depth 71: every trace has at least N compared items | n/a |
| vacuity | `rtl_v_s3_p2` | heartbeat (reduced), P=2, X<=5 | C1 C4 S1 C2 C3 | 67 | 60 | c_few reached at step 66: some trace has fewer than N compared items | n/a |
| vacuity | `rtl_v_s3_p2_x4` | heartbeat (reduced), P=2, X in 4..5 | C1 C4 S1 C2 C3 | 67 | 71 | c_few unreached to depth 67: every trace has at least N compared items | n/a |

Notes. `rtl_s1_d0r1_skip0`, `rtl_s3_p2_d` and `rtl_s2_small` were stopped; `rtl_s3_p2_d` (heartbeat
with free 16-bit `A`, `B`, `Y`) decides trace cycles 0 to 30 only and supports no statement.
`rtl_s1_d1r1_b`, `rtl_s2_p4_d`, `rtl_s3_p4_d` were not run. The `rtl_v_*` rows evaluate `c_few`
alone with `N = 3` (`N = 1` for the rows over `X in 4..5`).

Run 2: reproduction with the frozen `conf_rtl.sv` (sha256 prefix `081f262caa7e81ea`), same
solver and image, at most three solver processes. Each record in `results/e04/<job>.json`
carries the SBY script and the file hashes.

| Job | Run 1 | Run 2 (frozen file) | `c_vac_*` steps equal | `c_cfg_oob` | Wall time run 1 / run 2 (s) | Reproduces |
|---|---|---|---|---|---|---|
| `rtl_ctl_planted` | c_reject reached at step 20 | c_reject reached at step 20 | yes | unreached | 113 / 69 | **yes** |
| `rtl_ctl_tight` | c_reject reached at step 22: CONFIRMED FALSE ALARM | c_reject reached at step 22: CONFIRMED FALSE ALARM | yes | unreached | 51 / 63 | **yes** |
| `rtl_s1_d0r0` | c_reject unreached to depth 47 | c_reject unreached to depth 47 | yes | unreached | 274 / 143 | **yes** |
| `rtl_s1_d0r1_b` | c_reject unreached to depth 71 | c_reject unreached to depth 71 | yes | unreached | 3719 / 1700 | **yes** |
| `rtl_s1_d0r1_skip0n` | c_reject unreached to depth 66 | c_reject unreached to depth 66 | yes | unreached | 771 / 293 | **yes** |
| `rtl_s1_d1r0_a` | c_reject unreached to depth 71 | c_reject unreached to depth 71 | yes | unreached | 616 / 543 | **yes** |
| `rtl_s2_p2_d` | c_reject unreached to depth 71 | c_reject unreached to depth 71 | yes | unreached | 5600 / 2870 | **yes** |
| `rtl_s3_p2_e` | c_reject unreached to depth 67 | c_reject unreached to depth 67 | yes | unreached | 5440 / 2499 | **yes** |
| `rtl_v_s1_d0r0` | c_few unreached to depth 47: every trace has at least N compared items | c_few unreached to depth 47: every trace has at least N compared items | yes | n/a | 47 / 33 | **yes** |
| `rtl_v_s1_d0r1` | c_few unreached to depth 71: every trace has at least N compared items | c_few unreached to depth 71: every trace has at least N compared items | yes | n/a | 129 / 98 | **yes** |
| `rtl_v_s1_d1r0` | c_few unreached to depth 71: every trace has at least N compared items | c_few unreached to depth 71: every trace has at least N compared items | yes | n/a | 84 / 101 | **yes** |
| `rtl_v_s2_p2` | c_few reached at step 70: some trace has fewer than N compared items | c_few reached at step 70: some trace has fewer than N compared items | yes | n/a | 82 / 58 | **yes** |
| `rtl_v_s2_p2_x4` | c_few unreached to depth 71: every trace has at least N compared items | c_few unreached to depth 71: every trace has at least N compared items | yes | n/a | 167 / 117 | **yes** |
| `rtl_v_s3_p2` | c_few reached at step 66: some trace has fewer than N compared items | c_few reached at step 66: some trace has fewer than N compared items | yes | n/a | 60 / 33 | **yes** |
| `rtl_v_s3_p2_x4` | c_few unreached to depth 67: every trace has at least N compared items | c_few unreached to depth 67: every trace has at least N compared items | yes | n/a | 71 / 42 | **yes** |

All 15 jobs reproduce: the same covers are reached and unreached, and every reached cover is
reached at the same step. No statement is withdrawn. In run 2 the main jobs evaluate `c_few`
themselves (`P_END = D_sby - 2`): unreached in the three plain jobs; reached in `rtl_s2_p2_d` (step
70) and `rtl_s3_p2_e` (step 66), in agreement with the vacuity rows. Run 2 is faster because fewer
jobs of other agents ran concurrently. `command`: `python3 experiments/e04_closure.py --jobs 3
--force --only '<job>'`; comparison: `python3 experiments/e04_closure.py --compare`.

Depth against the latest admissible `PWM_EN`:

| Jobs | Latest `PWM_EN` cycle | Last decided cycle | Pulse cycles after `PWM_EN` |
|---|---|---|---|
| Stage (i), `P = 2`, depth 47 | 28 (`c + 5P + 6`) | 44 | 8 |
| Stage (i), `P = 4`, depth 71 | 38 | 68 | 7.5 |
| Stage (ii), `P = 2`, depth 71 | 12 (`c + 5`, from `X_SYNC_EXPIRED`) | 68 | 28 |
| Stage (iii), `P = 2`, depth 67 | 12 | 64 | 26 |

Revision 1 gave 23 as the latest `PWM_EN` cycle of stages (ii) and (iii); that was wrong.

### 3.5 Solver benchmark

Query: plain mode, `CLK_DIV=0`, `DC_RESN=0`, `X_LATE_EN`, depth 47. Same verdict from all three.

| Solver | Where | Wall time |
|---|---|---|
| Yices 2.8.0 | image (Yosys 0.71+77) | 112 s |
| Bitwuzla 0.9.1 | image | 202 s |
| Z3 4.16.0 | host (Yosys 0.71) | 1724 s |

The image has no sv2v; `run_conf.sh` produces `build/formal/pwm_rtl_flat.v` on the host (sv2v
0.0.13). The audit regenerated it and found it identical.

### 3.6 Controls

| # | Control | Result | Evidence |
|---|---|---|---|
| K-a | Vacuity, existential (`c_vac_n`, `c_vac_pulse`, `c_vac_invert`, `c_vac_phase`) | Reached in every job, except `rtl_s2_small` (none) and `rtl_ctl_planted` (`c_vac_invert`, as the defect implies). Every vacuity witness replays as ACCEPT with a non-zero compared count. | Section 3.4 |
| K-a' | Vacuity, universal (`c_few`) | Plain mode, three configurations: every trace has at least 3 compared and matched items. Blink: at least one compared item on every trace with `X in 4..5`; none for `X, Y <= 3` (R7); not established for `X <= 3`, `Y in 4..5`. Heartbeat: at least one for `X in 4..5`; **none for `X <= 3`** (each expected step re-arms the window, `mS`:571, and `prev_item` stays null; audit Section 4.4, fresh traces 29 / 0). | `rtl_v_*` |
| K-b | Planted defect (expected active count plus one when `INVERT = 1` and duty at least 50 %, in `build/formal/planted/`) | `c_reject` at step 20; reproduced by the audit (94 s) and in run 2. | `rtl_ctl_planted` |
| K-b' | Tightness of the C1 bound at `P = 2` (`LATE_SLACK=1`) | `c_reject` at step 22, CONFIRMED FALSE ALARM. No tightness control exists at `P = 4`. | `rtl_ctl_tight` |
| K-c | No undriven or implicitly declared wire | 0 occurrences in every log of run 1 and run 2. | `grep -lE "has no driver|implicitly declared" build/formal/rtl_*.out` |
| K-d | Port fidelity limit `clk_div <= 3` | `c_cfg_oob` unreached in every run-2 job with `VACUITY`. | run 2 |
| K-e | File races | The validator and every sweep write one private file per run. Revision 1 had one race in the driver (K4). 0 spurious results in the 3500 + 16 + 12 runs of Section 3.3. | Section 3.3 |

### 3.7 Further results

| # | Result | Label | Evidence |
|---|---|---|---|
| R1 | Yices is 15 times faster than Z3 and 1.8 times faster than Bitwuzla on the benchmark query. | verified | Section 3.5 |
| R2 | The C1 bound is tight at `P = 2`: one cycle beyond it a false alarm exists; inside it the port accepts in plain mode (G1). | verified | `rtl_ctl_tight`, `rtl_s1_d0r0` |
| R3 | R7 of revision 1: in blink mode at `P = 2` with `X <= 3` and `Y <= 3` the port compares no item after its `PWM_EN` write within trace cycles 0 to 48. | verified for the port, to depth 51 | `rtl_s2_small` (stopped at step 51) |
| R4 | The trigger rule of Section 3.3 predicts the verdict of the real classes on 3497 of 3500 fresh traces, with no rejection outside a predicted branch. | verified | Section 3.3 |
| R5 | C2 occurs at `P = 4` (`CLK_DIV = 0`, `DC_RESN = 1`) through the wrong-advance branch. | verified, 12 traces | `results/e04/c2_p4_advance.json` |
| R6 | The Python port and the real classes agree on all 3500 + 16 + 12 fresh traces of Section 3.3 and on the 84 witness traces. | verified | Section 3.3; `results/e04/*_witnesses.json` |

### 3.8 Regression reachability

Every figure in this section is an estimate from reading the sequences and is labelled
*hypothesis*. No rate is a measured quantity. The deciding test is a run of the full bench.

Write order: `pwm_rand_output_vseq`, `pwm_perf_vseq`, `pwm_phase_vseq`, `pwm_heartbeat_wrap_vseq`
write the channel registers, `INVERT`, `CFG`, then `PWM_EN`, the order modelled here.
`pwm_smoke_vseq` writes `CFG` first; that order is not modelled.

C2. Only the expiry branch matters for uniformly drawn or long `X`, `Y`; it requires `P = 2`
(1 of the 240 `CFG` values of `rand_pwm_cfg_reg`, `mV`:98-100), a non-zero masked phase delay,
`k_e = 4` and an even gap of at least 8. Let `q` be the probability of (`k_e = 4` and `G` even,
`G >= 8`). `q` has not been measured.

| Sequence | Per-seed factors | Audit (`q` = 0.1 to 0.3) | This report (`q` = 0.21) | Revision 1 |
|---|---|---|---|---|
| `pwm_rand_output` | 1/240; per channel: enabled 1/2, `BlinkEn` 1/2, bit 15 of the phase delay 1/2, observable duty difference 1/2; one of six channels: 0.32 | 1e-4 to 4e-4 | 2.8e-4 | "order 1e-6" |
| `pwm_phase` (`X` in 7..15, `Y` in 11..23, duties `0x4000`/`0xC000`, phase delay `0xAAAA` on channels 2 and 5; `pwm_phase_vseq.sv`:40, 52-53, 58) | 1/240 x q | 4e-4 to 1.2e-3 | 8.8e-4 | "outside the trigger" |
| `pwm_heartbeat_wrap` | 1/240 x 0.55 x q | 2e-4 to 7e-4 | 4.8e-4 | not listed |
| `pwm_perf`, `pwm_smoke` | `A = B` or `X = Y = 0` | not reachable | not reachable | |

Derivation of `q = 0.21`: `k_e = 4` with probability 1/2 (lead 3 or 4 with the CDC
instrumentation that `pwm_sim_cfg.hjson` enables); gap uniform on 4..24 (E02: "at most about 24,
typically 7"), of which 9 of 21 values are even and at least 8. The audit leaves `q` open as
0.1 to 0.3; the two treatments agree within that range and use the same factors. If the gap
distribution is concentrated at 7, as E02 states for the typical case, `q` and all three rates
are lower. The difference between revision 1 and both current estimates is two to three orders
of magnitude; its cause is the wrong restriction of C2 to short phases (Section 3.3). The
wrong-advance branch (`lo` in 3..6) and C2 at `P = 4` add less than 1e-6 per seed for uniformly
drawn `X`, `Y`. Not analysed: `pwm_phase_vseq` with `sync_start = 0` (six `PWM_EN` writes), and
whether `rand_chan` enables channels 2 or 5.

| Class | Sequences | Estimate (hypothesis) |
|---|---|---|
| C1 | `P = 2` with a `CFG`-to-`PWM_EN` gap of 16 or more | About 5e-5 per seed (E02) |
| C2 | table above | 1e-4 to 4e-4 per `pwm_rand_output` seed; 4e-4 to 1.2e-3 per `pwm_phase` seed; 2e-4 to 7e-4 per `pwm_heartbeat_wrap` seed |
| C3 | `pwm_rand_output` with `X = 0` or `Y = 0` (2 of 65536 per channel), any gap of 4 or more at `P = 2`, also `P = 4`, 8 | About 1e-6 per seed (audit; accepted) |
| C4 | `A = B = 0x7fff` by a 2^-32 draw | Below 1e-9 per seed |
| S1 | `pwm_perf`, `pwm_stress_all` | About 3e-3 per `pwm_perf` seed (Section 3.9) |

If these estimates hold, C1, the class reported upstream, is the rarest reachable class.

### 3.9 S1 and the `pwm_perf` prediction

Documentation. ToO 177: "the duty cycle gradually transitions from A to B and back". ToO
196-198: `X + 1` pulses at A, then an increase by `Y + 1`, repeated "until the duty cycle >= B".
ToO 199-201: "(This all assumes that B > A. If B < A, the cycle is similar but with all the signs
reversed.)". ToO 203: the duty cycle "may slightly exceed B on the last step if the step-size
does not evenly divide the difference between duty cycles".

Classification.

1. The case `A = B` is outside the stated assumption: the documentation leaves it **undefined**.
2. The RTL's reading (hold A; `pattern_repeat`, implemented deliberately) is the more faithful
   one: a transition from A to A is constant, and every step size divides a difference of zero,
   so by ToO 203 the duty cycle should not exceed B. The scoreboard's reading (one unconditional
   step to `A + Y + 1`) exceeds B by up to the full scale.
3. S1 is not an RTL defect: no sentence is violated.
4. S1 is operationally a false alarm: the bench fails on the unmodified design for an input its
   own sequence generates, and the documentation does not support the checker's prediction.
5. The oracle's silent default S-03 (`A, A + s, A, ...`) sides with the less faithful reading.
   **Requested oracle correction (owner: oracle agent; `spec/` was not edited): make S-03 neutral
   for `A = B` or reverse it to "hold A".** Until then the label "silent-default deviation" for
   S1 describes the oracle output and nothing else.
6. S1 is not a documentation-backed checker defect of the standing of C1 to C3.

`pwm_perf_vseq`: `set_duty_cycle(i, rand_dc, rand_dc)` and `set_blink(i, rand_blink, rand_blink)`
for every channel, `rand_dc`, `rand_blink` in {0, 0xFFFF} with equal weight
(`pwm_perf_vseq.sv`:52-58, 69-70); `BlinkEn`, `HtbtEn` free bits (heartbeat on a channel with
probability 1/4; on at least one of six with 0.82); `rand_chan` all ones or zero. The scoreboard's
step is observable only for `rand_dc = 0`, `rand_blink = 0xFFFF` (the sum sets bit 16 and is
clamped to `0xFFFF` after 65536 pulse cycles); for the other three value pairs the trace is
accepted.

Reproduction (`python3 experiments/e04_s1_perf.py`; original RTL, real classes, `c = 8`,
`e = 15`, lead 3; the audit obtained the same verdicts and cycles):

| Configuration (heartbeat, `A = B = 0`, `X = Y = 0xFFFF` unless stated) | Verdict | `n_items / n_compared` | Fatal at cycle |
|---|---|---|---|
| P=2 | REJECT | 65540 / 65532 | 131090 |
| P=4 (CLK_DIV=1) | REJECT | 65540 / 65532 | 262170 |
| P=4 (DC_RESN=1), phase delay 0xFFFF | REJECT | 65540 / 65532 | 262170 |
| P=6 (CLK_DIV=2) | REJECT | 65540 / 65532 | 393250 |
| P=2, A=B=0xFFFF | ACCEPT | 65553 / 65545 | - |
| P=2, X=Y=0 | ACCEPT | 65554 / 0 | - |
| P=2, blink without heartbeat | ACCEPT | 65554 / 65546 | - |

Rate. Revision 1 used `P` in {2, 4, 8} (4.5 of 240 `CFG` values) and gave 2e-3. That omitted
`P` = 6, 10, 12, 14. With the fraction of clock ratios (core clock 0.25 to 1.0 of the bus clock,
`pwm_env_cfg.sv`:21-22) that leave `65545 P` core cycles within `NUM_CYCLES = 1 049 000` bus
cycles: `P = 2`: 1 x 1; `P = 4`: 2 x 1; `P = 6`: 1 x 0.83; `P = 8`: 3 x 0.67; `P = 10`: 1 x 0.50;
`P = 12`: 2 x 0.33; `P = 14`: 1 x 0.17; sum 7.2 of 240. Rate = 0.030 x 1/4 x 1/2 x 0.82 =
**3.1e-3 per `pwm_perf` seed** (audit; adopted).

Consequence. `pwm_perf` runs 10 seeds per regression (`pwm_sim_cfg.hjson`:98-100);
`pwm_stress_all` runs 25 seeds of sub-sequences, about one third `pwm_perf_vseq`. If the replay is
faithful and the estimate is right, the upstream nightly shows a `pwm_scoreboard.sv(384)` fatal
in `pwm_perf` in about 3 % of regression runs and more often in `pwm_stress_all`: **a visible
failure roughly once in 5 to 30 nightly runs.** Either that record exists, or the replay or the
estimate is wrong.

Status of the prediction (`docs/EVIDENCE_NIGHTLY.md`): **neither confirmed nor refuted.** The only
public nightly record for PWM is dated 2025-02-08 (revision `9f20940d49`, Xcelium). It predates
the scoreboard under study: its mismatch report is at line 251 of the older scoreboard, not at
line 384. It lists one scoreboard mismatch in 50 `pwm_stress_all` seeds, none in `pwm_perf`
(49 of 50, the failure being a phase timeout), and its logs are not public. It establishes that
the mismatch report occurs at a visible rate on the older version and decides nothing for
master. What would settle it: one run of the current `pwm_perf`, `pwm_phase` and
`pwm_rand_output` tests at a few hundred seeds in the dvsim bench; or access to the current
nightly dashboard; or one directed run of `pwm_perf` with `rand_dc = 0`, `rand_blink = 16'hFFFF`,
`rand_chan` all ones, `CLK_DIV = 0`, `DC_RESN = 0` and one channel with `BlinkEn = HtbtEn = 1`,
for which the prediction is `UVM_FATAL pwm_scoreboard.sv(384)` about 131 090 core cycles after
`CNTR_EN`.

### 3.10 The filed upstream issue (lowRISC/opentitan#32615)

Text: `upstream/ISSUE_FILED.md`. No statement of the issue is shown to be false by E04. The issue
describes C1 and suggests one added line, `synchronized[ii] = 1'b0;` after `mS`:167.

Measurement (`python3 experiments/e04_fix_eval.py`; private build under `build/e04_fix/`: the
unmodified scoreboard and a copy with that one line, identical to `upstream/fix_eval/patched/`;
current replay sources; sequential). Entries are verdict, `n_items / n_compared`, cycle of the
`uvm_fatal`.

| Trace | Unmodified scoreboard | With the suggested change |
|---|---|---|
| witness: rtl_ctl_tight_trace1.txt | REJECT 6 / 2, cycle 20 | ACCEPT 6 / 1 |
| witness: rtl_s1_d0r1_a_trace1.txt | REJECT 5 / 1, cycle 28 | REJECT 5 / 1, cycle 28 |
| witness: rtl_s2_p2_a_trace0.txt | REJECT 5 / 1, cycle 18 | REJECT 5 / 1, cycle 18 |
| witness: rtl_s2_p2_b_trace1.txt | REJECT 7 / 1, cycle 22 | REJECT 7 / 1, cycle 22 |
| witness: rtl_s2_p2_c_trace2.txt | REJECT 8 / 2, cycle 25 | REJECT 8 / 2, cycle 25 |
| witness: rtl_s3_p2_a_trace2.txt | REJECT 9 / 1, cycle 26 | REJECT 9 / 1, cycle 26 |
| witness: rtl_s3_p2_b_trace2.txt | REJECT 9 / 1, cycle 26 | REJECT 9 / 1, cycle 26 |
| witness: rtl_s3_p2_c_trace2.txt | REJECT 9 / 1, cycle 26 | REJECT 9 / 1, cycle 26 |
| witness: results/e03/rtl_m_real_trace0.txt (C1, E03) | REJECT 6 / 2, cycle 20 | ACCEPT 6 / 1 |
| fresh late enable: plain 50%, P=2, G=18 | REJECT 7 / 3, cycle 24 | ACCEPT 53 / 45 |
| fresh late enable: blink X=3 Y=3, A=50% B=25%, P=4, G=30 (the issue's blink configuration) | REJECT 7 / 3, cycle 38 | ACCEPT 97 / 2 |
| fresh late enable: blink X=20 Y=30, phase delay 0, k_e=4, P=2, G=18 | REJECT 6 / 2, cycle 22 | ACCEPT 103 / 83 |
| fresh late enable: blink X=20 Y=30, phase delay 0x8000, k_e=4, P=2, G=18 | REJECT 6 / 2, cycle 22 | REJECT 30 / 18, cycle 71 |
| fresh late enable: blink X=4 Y=5, phase delay 0x8000, k_e=4, P=2, G=18 | REJECT 6 / 2, cycle 22 | REJECT 14 / 2, cycle 39 |
| fresh late enable: blink X=0 Y=6, P=2, G=18 | REJECT 7 / 3, cycle 24 | REJECT 17 / 6, cycle 46 |
| fresh late enable: heartbeat A=B=0x4000, X=4, Y=0x3fff, P=4, G=30 | REJECT 7 / 3, cycle 38 | REJECT 15 / 3, cycle 74 |
| fresh late enable: plain A=B=0x7fff, DC_RESN=1, G=30 | REJECT 8 / 4, cycle 46 | REJECT 11 / 3, cycle 58 |

Findings.

1. The suggested change removes C1 and nothing else: both C1 witnesses are accepted; the C2, C3,
   C4 and S1 witnesses are rejected at the same cycles as before.
2. Of five fresh late-enable blink traces, three remain rejected with the change (C2 twice, C3
   once); the issue's own blink configuration (`X = Y = 3`) is accepted and compares 2 items.
3. The issue's figure of about 5e-5 per seed covers C1 alone. It is not an estimate of the
   false-failure rate of the bench (Section 3.8).
4. The issue's sentence "When `PWM_EN` is written before the fifth item ..., step 3 does not
   happen, `synchronized` stays 0, and the four items after the enable are ignored as intended"
   is true and omits that in that regime the unmodified design is still rejected in blink and
   heartbeat mode (C2, C3).
5. The issue's statement that no upstream failure has been looked for is now material: Section
   3.9 predicts visible failures.

A follow-up text is proposed in `docs/AUDIT_E04.md`, Section 7.2. Nothing has been posted. It
should not be posted before the evidence of Section 3.9 is obtained.

## 4. Corrections to earlier claims

Corrections made in revision 2 to revision 1 of this document (source: `docs/AUDIT_E04.md`,
Section 7.1, items 1 to 12):

| # | Claim of revision 1 | Correction | Evidence |
|---|---|---|---|
| A1 | Title, status, Section 7: "closure"; "Closure in the sense of the GLOSSARY is reached for G1 to G5". | Refuted as worded. The document reports classes found and bounded statements under listed assumptions. The assumptions of C2 and C3 remove every blink and heartbeat trace with `e - c >= 6` at `P = 2`. | Section 7; audit 4.2 |
| A2 | Section 3.3 depth table: latest `PWM_EN` cycle 23 for stages (ii), (iii). | 12 (`c + 5`). | Section 3.4 |
| A3 | G4, G5 without a gap bound; G5: "For `X <= 3` some traces have fewer than 3 compared items". | Gap bound stated; for `X <= 3` no item is compared and G5 is vacuous there; the single-clock limit of the port is stated. | Section 7 |
| A4 | C2 trigger `L + phi >= 3` with a short phase; R8 "if and only if `L >= min(S + 1, 3) + [first phase inactive]`". | Not sufficient and not limited to short phases. Replaced by the rule of Section 3.3 in terms of the lag `D = L + phi - 1`; the "first phase inactive" shift was an artefact of the measured item count. | Section 3.3 |
| A5 | C2 reachability "order 1e-6"; `pwm_phase_vseq` "outside the trigger". | 1e-4 to 4e-4 per `pwm_rand_output` seed, 4e-4 to 1.2e-3 per `pwm_phase` seed; `pwm_heartbeat_wrap` added. `pwm_phase`-style configurations are rejected at `D = 4`. | Sections 3.3, 3.8 |
| A6 | S1 rate 2e-3 with `P` in {2, 4, 8}. | 3.1e-3 with `P` in {2, .., 14}; `pwm_stress_all` added; the consequence for the nightly stated. | Section 3.9 |
| A7 | S1 as kind (b) "checker and documentation-silent default disagree". | Undefined input; the RTL's reading is the more faithful; operationally a false alarm; S-03 follows the less faithful reading. | Sections 3.1, 3.9 |
| A8 | C3: both witnesses presented as rewind failures; trigger presented as sufficient. | `rtl_s2_p2_a_trace0` fails through window expiry. The trigger is not sufficient at the margin. | Sections 3.2, 3.3 |
| A9 | Section 7, item 4: "`X_LATE_EN`, `X_RESETDC` and `X_HTBT_EQ` are exact". | Each assumption is broader than its class: `X_LATE_EN` is the exact complement of the necessary timing condition and removes accepted traces; `X_RESETDC` removes one accepted point at `DC_RESN = 0`; `X_HTBT_EQ` removes accepted traces whose step is not observable, and 4 of the 16 `(A, B)` pairs of the G5 grid. | Section 7 |
| A10 | Open item 4: E02 and E03 verdicts under the revised replay "not checked". | Checked by the replay owner: `harness/replay/validation/startup_fidelity_compare.json` (1024 runs, 0 verdict changes). | audit 5.1 |
| A11 | Provenance: `conf_rtl.sv` edited after the closed runs; `command` field of `rtl_s2_p2_d.json` gives `END=69`, the run used `P_END=70`. | File frozen and hashed; G1 to G5 rerun (Section 3.4, run 2); records now carry the SBY script. Run-1 records are archived unchanged in `results/e04/run1/` with this caveat. | Section 3.4 |
| A12 | No statement on the suggested upstream change. | It removes C1 only. | Section 3.10 |
| A13 | Regression estimate of C1 presented beside the others without ranking. | If the estimates hold, C1 is the rarest reachable class. | Section 3.8 |
| A14 | Implicit: C2 does not occur at `P >= 4` (audit Section 2.3 states it for its sweeps). | C2 occurs at `P = 4` through the wrong-advance branch in a narrow region (12 traces on the real classes). | Section 3.3 |

Corrections recorded in revision 1 and retained:

| # | Earlier claim | Correction | Evidence |
|---|---|---|---|
| K1 | `X_LATE_EN` as left by the lead, `G + 2 <= 4P`. | Also removed the gaps `4P - 1` to `5P + 2 + k_e`. Replaced by `e - k_e < c + 5P + 3`. The lead's run `rtl_m_excl` holds for `G <= 6` only. | `rtl_ctl_tight`, `rtl_s1_d0r0` |
| K2 | E03, Section 3: "`c_reject` reached step 22". | The reported step is one later than the step in which the condition holds; the `uvm_fatal` is at trace cycle 20. No E03 conclusion changes. | Section 3.4 |
| K3 | First run-1 jobs set `P_END = D_sby - 1`. | Their own `c_few` is void; `c_few` is evaluated by the `rtl_v_*` jobs. | `conf_rtl.sv` |
| K4 | One vacuity witness reported NOT CONFIRMED in the first validation pass. | Race of three validator threads on one trace file; fixed (private files, serialised validation). | `validate_rtl_witness.py` |
| K5 | FIDELITY M6: "shows up only for some configurations". | The configurations are those of C3 (`D >= lo + 1`). | Section 3.3 |
| K6 | 19:52: the C4 witness classified NOT CONFIRMED. | Replay start-up revised at 21:57; the trace is rejected in the default mode. | Section 3.2 |
| K7 | FIDELITY M11: "This rests on code reading". | Reproduced on the real classes in the replay's default mode; the premise about the full bench remains a reading. | Section 3.2 |

## 5. Open items

1. Not yet established: that C1 to C4 and S1 are all classes. Required: a search without the
   broad assumptions of C2 and C3, that is with the rule of Section 3.3 as the assumption, over
   gaps up to `5P + 2 + k_e`.
2. Not yet established: any bounded statement for blink or heartbeat at `e - c >= 6`, at
   `P >= 4`, for `X` or `Y` above 5, for heartbeat with free 16-bit `A`, `B`, `Y`, or for plain
   mode at `CLK_DIV = 1`, `DC_RESN = 1`.
3. Not yet established: a closed form of the lag `D` for `P >= 4`.
4. Not yet established: that the scoreboard's reset branch does not execute in the full bench
   (C4). Required: one run of the full bench with `DUTY_CYCLE` at its reset value.
5. Not yet established: every regression rate of Sections 3.8 and 3.9, and the nightly prediction
   for S1. Required: Section 3.9, last paragraph.
6. Not yet established: `q`, the probability of `k_e = 4` with an even gap of at least 8.
   Required: the distribution of the `CFG`-to-`PWM_EN` gap and of the CDC latency in the full
   bench.
7. Not checked: several channels, several `PWM_EN` writes, writes after `PWM_EN`, `CNTR_EN`
   deassertion, leads outside 3 to 4, `PWM_EN` before `CNTR_EN`, the write order of
   `pwm_smoke_vseq`, a core clock slower than the bus clock, the earlgrey checker.

## 6. Next steps

1. Lead: obtain the evidence of Section 3.9 (dvsim run or current nightly record) before any
   follow-up is posted upstream. Completion: a recorded verdict on the S1 prediction.
2. Oracle agent: decide the requested correction of S-03 (Section 3.9, item 5). Completion: an
   entry in `spec/silent_defaults.md` with the reason.
3. E04 agent: replace `X_SYNC_EXPIRED` and `X_SYNC_SHORT` by the rule of Section 3.3 and rerun
   stages (ii) and (iii) over all gaps. Completion: an outcome row per job; a reached `c_reject`
   is a new class.
4. Lead: update `README.md` Section 4, `MEMORY.md` and the GLOSSARY entry "Closure" (E04 is not
   a closure) from this revision.
5. E04 agent: `rtl_s1_d1r1_b`, `rtl_s2_p4_d`, `rtl_s3_p4_d` in a longer session.

## 7. Bounded statements

Object and limits, common to G1 to G5. Each statement is made for the synthesizable checker
**port** `checker_models/pwm_checker_master.sv` (default parameters, `CSR_UPDATE_SKIP = 1`,
`SMALL_ARITH = 1`) composed with the sv2v translation of the unmodified master `pwm_core` and
`pwm_chan`. It is not a statement about the real UVM classes. Fidelity limits carried into every
statement:

1. One clock: the port and the design run on the same clock. The bench runs the core clock at
   0.25 to 1.0 of the bus clock.
2. One channel; one `CFG` write and one `PWM_EN` write; configuration constant;
   `DUTY_CYCLE`, `BLINK_PARAM`, `PWM_PARAM`, `INVERT` written before `CFG`.
3. `clk_div <= 3` (`SMALL_ARITH`); satisfied, and `c_cfg_oob` is unreached in run 2.
4. Start-up of `checker_models/AUDIT_01.md` D1 (`CSR_UPDATE_SKIP = 1`), a code reading.
5. Transfer to the real classes rests on port fidelity: 0 disagreements on the 84 witness traces,
   on the 3528 fresh traces of Section 3.3, and on the audit's 2832 traces.

Common timing: `e > c`; `k_c, k_e in {3, 4}`; `e - k_e > c - k_c`. Free: `INVERT`, the 16-bit
`PHASE_DELAY`, and every field not restricted.

| # | Statement | Basis |
|---|---|---|
| G1 | Plain, `CLK_DIV = 0`, `DC_RESN = 0`, `A`, `B` free, `c` in 6..12, `e - k_e < c + 13`: no error in trace cycles 0..44; every trace has at least 3 items compared and matched after the scoreboard's `PWM_EN` write. | Run 1; reproduced end to end by the audit (255 s); reproduced in run 2 with the frozen file (`rtl_s1_d0r0`, `rtl_v_s1_d0r0`). |
| G2 | Plain, `CLK_DIV = 1`, `DC_RESN = 0`, `c` in 6..12, `e - k_e < c + 23`: as G1 for cycles 0..68. | Run 1 (stored log); reproduced in run 2 with the frozen file (`rtl_s1_d1r0_a`, 543 s; `rtl_v_s1_d1r0`). Not rerun by the audit. |
| G3 | Plain, `CLK_DIV = 0`, `DC_RESN = 1`, not (`A = B = 0x7fff`), `c` in 6..12, `e - k_e < c + 23`: as G1 for cycles 0..68. | Run 1 (stored log); reproduced in run 2 with the frozen file (`rtl_s1_d0r1_b`, 1700 s; `rtl_v_s1_d0r1`). Not rerun by the audit. |
| G4 | Blink, `CLK_DIV = 0`, `DC_RESN = 0`, `X` in 1..5, `Y` in 0..5, not (`A = B = 0x7fff`), `c` in 6..7, **`e - c <= 5`** (`<= 3` when bit 15 of `PHASE_DELAY` is set; `<= 3`, respectively `= 1`, when `min(X, Y) = 1`; `= 1` with bit 15 clear when `Y = 0`): no error in cycles 0..68. Non-vacuous only where an item is compared: shown for `X` in 4..5 (at least one item on every trace); vacuous for `X, Y <= 3`; not established for `X <= 3`, `Y` in 4..5. | Run 1 (stored log); reproduced in run 2 with the frozen file (`rtl_s2_p2_d`, 2870 s; `rtl_v_s2_p2`, `rtl_v_s2_p2_x4`). Not rerun by the audit. |
| G5 | Heartbeat, `CLK_DIV = 0`, `DC_RESN = 0`, **`X` in 4..5**, `A != B`, both in {0, 0x4000, 0x8000, 0xC000} (12 pairs), `Y` in {0x3FFF, 0x7FFF}, `c` in 6..7, **`e - c <= 5`** (`<= 3` when bit 15 of `PHASE_DELAY` is set): no error in cycles 0..64; at least one compared item on every trace. For `X <= 3` no item is compared and the statement is vacuous. | Run 1 (stored log); reproduced in run 2 with the frozen file (`rtl_s3_p2_e`, 2499 s; `rtl_v_s3_p2`, `rtl_v_s3_p2_x4`). Not rerun by the audit. |

G4 and G5 cover a `CNTR_EN`-to-`PWM_EN` gap of at most 5 core cycles. The typical regression gap
is about 7 (E02). **G4 and G5 say nothing about the typical regression timing at `P = 2`.** By
Section 3.3 the rule predicts acceptance in part of the removed region (lag at most 2 with
`lo >= 2`: `phi = 0` and every gap except `k_e = 4` with even `G >= 8`); that is a prediction
verified by simulation on 3500 traces, not a bounded statement.

The assumptions are broader than the classes:

| Define | Assumption | Relation to the class |
|---|---|---|
| `X_LATE_EN` | `e - k_e < c + 5P + 3` | Exact complement of the necessary timing condition of C1; removes accepted traces (no observable pulse; `P >= 4` alignment). Tight at `P = 2`; no tightness control at `P = 4`. |
| `X_RESETDC` | not (`A = B = 0x7fff`) | Equal to C4 at `DC_RESN >= 1`; removes one accepted point at `DC_RESN = 0`. |
| `X_HTBT_EQ` | not (heartbeat and `A = B`) | Removes accepted traces whose step is not observable; 4 of 16 `(A, B)` pairs of the G5 grid. |
| `X_SYNC_EXPIRED` | `L + phi < 3` for every `X`, `Y`, duty | Much broader than C2 (`D >= 3`, further restricted by `lo`): keeps `G` in 1..5 (`phi = 0`) or 1..3 (`phi = 1`) of the 1..16 admitted by `X_LATE_EN`. |
| `X_SYNC_SHORT` | blink `X != 0`; `lo >= 2` or `L + phi < lo + 1` | Broader than C3: blink `X = 0` removed at every gap (accepted at `G = 1`). |

Not justified, and not claimed: any statement for blink or heartbeat at `e - c >= 6`; any
statement for `P >= 4` in blink or heartbeat, for `CLK_DIV = 1, DC_RESN = 1` in plain mode, for
`X` or `Y` above 5, or beyond the decided cycles; "closure" or "every class".

Conclusion. E04 found five trigger classes with two root causes among C1 to C3, confirmed each on
the real classes, and obtained the five bounded statements above for the port under the listed
assumptions. It does not show that no further class exists.

## 8. Claims a paper may make

From `docs/AUDIT_E04.md`, Section 6, with the results of revision 2.

1. Five distinct triggers on which the unmodified master scoreboard and monitor, replayed on the
   real UVM classes with a scoreboard lead of 3 to 4 core cycles and the bench start-up, raise
   `uvm_fatal` on the output of the unmodified RTL. Each is reproduced on stored and on fresh
   traces; each trace is the RTL's output; the behaviour is permitted by the documentation for C1
   to C4 and undefined for S1.
2. Two root causes account for C1 to C3: `synchronized` set by idle items before the enable (C1),
   and an expectation that starts at the bus write and runs ahead of the design by the item lag
   (C2, C3). C4 is an initialisation defect conditional on AUDIT_01 D1. S1 is a disagreement
   between scoreboard and RTL on an input the documentation leaves undefined, on which the RTL's
   reading is the more natural.
3. A trigger rule for C2 and C3 derived from the scoreboard source, in terms of the item lag,
   that predicts the verdict of the real classes on 3497 of 3500 fresh traces with no unpredicted
   rejection; at `P = 2` the lag is a closed form of the write timing.
4. Bounded statements G1 to G3 for plain mode at `P = 2` and two configurations of `P = 4`, for
   the port composed with the RTL, with non-vacuity shown universally. G1 was reproduced
   independently by the audit.
5. G4 and G5 as worded in Section 7: a gap of at most 5 core cycles, `X` in 4..5 for
   non-vacuity, 69 and 65 decided cycles.
6. The planted-defect control and the tightness control of the C1 bound at `P = 2`.
7. The suggested one-line change removes C1 and none of C2, C3, C4, S1.

Not available as claims: "closure" or "every class"; any guarantee at the regression's typical
timing in blink or heartbeat mode; any regression rate as a measured quantity; S1 as a checker
defect established against the documentation; any statement about the upstream nightly on
master.

Reproduction: `python3 experiments/e04_closure.py --force` (all formal jobs);
`python3 experiments/e04_c2_trigger.py ... --replay`; `python3 experiments/e04_c2_directed.py`;
`python3 experiments/e04_fix_eval.py`; `python3 experiments/e04_s1_perf.py`.
