# Session report: E04 — closure of the completeness direction, PWM master scoreboard

Date: 2026-11-23. Author: closure agent (subagent of the lead). Commit range: uncommitted.

Status: **five classes enumerated and confirmed on the real UVM classes (four false alarms, one
silent-default disagreement). Bounded guarantee obtained for plain mode at three of the four
pulse configurations of stage (i), for blink mode at pulse period 2 with `X, Y <= 5`, and for
heartbeat mode at pulse period 2 in a reduced duty space. No guarantee: stage (i) at
`CLK_DIV=1, DC_RESN=1`; blink and heartbeat at pulse period 4 and above; heartbeat with free
16-bit duty and step.**

## 1. Objective

Enumerate every class of trace on which the master OpenTitan PWM checker (monitor and scoreboard,
lowRISC/opentitan@d19cc6e4) rejects the real, unmodified `pwm_core` RTL, by counterexample-guided
exclusion on the product machine `harness/formal/conf_rtl.sv`, until the bounded search returns
no rejection; then state the bounded guarantee. Completion criterion: for each stage of the
configuration space, either a cover `c_reject` that is unreached at a depth covering
`SettleTime + 3 = 7` pulse cycles after `PWM_EN`, together with the list of excluded classes, or
the explicit statement that the stage is incomplete.

Definitions used throughout:

| Symbol | Meaning |
|---|---|
| `P` | Pulse period in core cycles, `(CLK_DIV + 1) * 2^(DC_RESN + 1)`. |
| `c`, `e` | Cycle (index after reset release) at which `CFG.CNTR_EN` and `PWM_EN` take effect in the core domain (`cntr_at`, `en_wr_at`). |
| `G` | Strobe gap `e - c`. |
| `k_c`, `k_e` | Scoreboard lead (GLOSSARY) over the `CFG` and the `PWM_EN` write, in core cycles (`skew_c`, `skew_e`). Every E04 run uses the realistic range 3 to 4. |
| `L` | **Item lead**: the number of monitor items the scoreboard processes after its `PWM_EN` write that belong to pulse cycles before the design's first blink pulse cycle. `L = #{m : m = jP, j >= 1, G - k_e - 2 <= m <= G}` (Section 3.2). |
| `phi` | 1 when the phase delay masked to the resolution is non-zero, else 0. |
| `S` | Shortest blink phase minus one: `X` in heartbeat mode, `min(X, Y)` in blink mode. |

## 2. Work performed

1. Read the lead's run `build/formal/rtl_m_excl` (plain, `P = 2`, lead 3 to 4, depth 44, Z3): both
   covers unreached, 1003 s. Log kept as `results/e04/lead_rtl_m_excl.out`. Its exclusion was wider
   than class C1 (Section 4, K1).
2. Extended `harness/formal/conf_rtl.sv`: range parameters (`MIN/MAX_CLK_DIV`, `MIN/MAX_DC_RESN`,
   `MIN/MAX_CNTR_AT`, `MIN/MAX_BLINK_X`, `MIN/MAX_BLINK_Y`, `END`, `VAC_N`, `LATE_SLACK`); mode
   defines `BLINK_ONLY`, `HTBT_ONLY`, `HTBT_COARSE`; `NO_ORACLE`; exclusions `X_LATE_EN` (made
   exact), `X_RESETDC` (mechanism documented), `X_HTBT_EQ`, `X_SYNC_EXPIRED`, `X_SYNC_SHORT`; the item-lead
   expression `sb_lead`; vacuity covers `c_vac_any`, `c_vac_n`, `c_vac_pulse`, `c_vac_invert`,
   `c_vac_phase`, `c_few`; `CSR_SKIP0`, `ONLY_RESETDC`, `VAC_ONLY`.
3. Extended `harness/formal/run_conf.sh`: `DOCKER=1` runs SBY in the pinned image with the host
   build tree mounted; the sv2v translation is written atomically; the summary prints the names of
   unreached covers. Behaviour for `TOP=conf_top2` is unchanged apart from these three points.
4. Rewrote `harness/formal/validate_rtl_witness.py`: maps each trace to its cover, applies the
   four checks, classifies into the four kinds of Section 3.1, replays vacuity witnesses, writes a
   private RTL trace file per witness, copies traces and JSON to `results/e04/`.
5. Wrote `experiments/e04_lead_law.py` (simulation table behind R8), `experiments/e04_scout.py` (simulation pre-screen: original RTL under Verilator plus the
   Python checker port over sampled configurations; used to anticipate classes and to test
   candidate exclusions; no result of this report rests on it alone) and
   `experiments/e04_closure.py` (the driver: job table, at most three solver processes, witness
   validation, `results/e04/<job>.json`, `--table`).
6. Benchmarked Yices, Bitwuzla and Z3 on one query (Section 3.4) and ran all further jobs with
   Yices 2.8.0 in the image `tapeout-toolchain:20261123`.
7. Ran the counterexample-guided loop of Section 3.3 and the controls of Section 3.5.
8. Created the planted-defect copy `build/formal/planted/pwm_checker_master.sv` (not in
   `checker_models/`).

Not changed: `spec/`, `checker_models/`, `harness/replay/`, `harness/formal/conf_top2.sv`,
`README.md`, `MEMORY.md`. The status table of `README.md` and `MEMORY.md` are to be updated by the
lead from Sections 3 to 7.

## 3. Results

### 3.1 Classification rule

A witness is the trace of a reached `c_reject`. `validate_rtl_witness.py` applies four checks:
(1) re-simulation of the original SystemVerilog RTL under Verilator reproduces the pin, `en` and
`start_cntr` columns; (2) the Python checker port rejects; (3) the documentation-only oracle,
both layers; (4) the real, unmodified UVM classes (`harness/replay`) with the same write times.

| Kind | Condition | Reported as |
|---|---|---|
| (a) CONFIRMED FALSE ALARM | 1 holds, 4 rejects, 3 silent in both layers | Checker defect (incomplete checker). |
| (b) REJECTION, SILENT-DEFAULT ONLY | 1 holds, 4 rejects, 3 reports a silent-default deviation only | Checker and documentation-silent default disagree. |
| (c) REJECTION, SPEC VIOLATION BY RTL | 1 holds, 4 rejects, 3 reports a specification violation | RTL-versus-documentation discrepancy. |
| (d) NOT CONFIRMED | 1 fails or 4 accepts | Not a finding; cause reported. |

No witness of kind (c) occurred in any run.

### 3.2 Classes

Source prefixes: `mS` = `artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv`, `mM` =
`.../pwm_monitor/pwm_monitor.sv`, `mV` = `.../dv/env/seq_lib/pwm_base_vseq.sv`, `RC` =
`build/ipgen/pwm/rtl/pwm_chan.sv`. All witness files are under `results/e04/` unless a path is
given. "4/4" means all four checks agree with the classification.

| Class | Kind | Mechanism | Trigger condition | Exclusion define | Witness | Validation |
|---|---|---|---|---|---|---|
| **C1** late enable | (a) | While the channel is disabled the monitor emits one idle item per pulse cycle (`mM`:135-136, 179-196). The scoreboard ignores `SettleTime = 4` of them (`mS`:29, 375, 400), compares the fifth and sets `synchronized` (`mS`:391-393). The `PWM_EN` write re-arms `ignore_state_change` (`mS`:171) and does not clear `synchronized` (only `CFG` does, `mS`:192); the settle window after enabling is void (`mS`:375). | `e - k_e >= c + 5P + 3` and an observable pulse. Necessary, not sufficient (E02). | `X_LATE_EN` (exact complement of the first conjunct) | `results/e03/rtl_m_real_trace0.txt` (E03); `rtl_ctl_tight_trace1.txt` at the boundary `e - k_e = c + 5P + 3` | 4/4; `uvm_fatal` `mS`:384 at cycle 20 |
| **C2** item lead reaches the settle window (blink and heartbeat) | (a) | The scoreboard starts its blink sequence at its `PWM_EN` write (`mS`:165-167) and counts one expected pulse cycle per item, compared or ignored (`mS`:568-574); the design starts at the core-domain write (`RC`:92-102). The expectation is `L` items ahead. On an expected phase change `ignore_state_change` is re-armed to 4 (`mS`:571); the changing item and the next three are ignored (`mS`:375, 400). (i) Lead 3: the design's first item of the new phase arrives with the counter at 0, and `synchronize_blink_state` chooses "advance" instead of "rewind" from `ignore_state_change > 0` alone (`mS`:310, 322-324). (ii) Lead 4 or more: the counter expires while the design is still in the old phase; no synchronisation runs (`mS`:358) and the old-phase item is compared against the new-phase expectation. Both end in `uvm_fatal` at `mS`:384. | `BLINK_EN = 1`, `L + phi >= 3`, a phase long enough for a compared item (`X >= 4` or `Y >= 4`; heartbeat `X >= 4`), observably different duty in the two phases. The bound 3 is exact at `P = 2`, `phi = 0`, first phase active; an inactive first phase shifts it to 4 (simulation, Section 3.6). | `X_SYNC_EXPIRED` (`L + phi < 3`; conservative) | Blink: `rtl_s2_p2_b_trace1.txt` (`X=2, Y=5`, `L + phi = 5`). Heartbeat: `rtl_s3_p2_b_trace2.txt` (`X=4`, `L + phi = 5`) | 4/4 each; `uvm_fatal` at cycles 22 and 26 |
| **C3** short blink phase overrun | (a) | Same lead as C2. When a blink phase lasts `S + 1 <= L` pulse cycles, the expectation has passed through it before the design enters it. "Rewind" reloads the counter of the phase the expectation is in (`mS`:314-321), which is not the phase the design has entered; with `X = 0` the expectation leaves phase A on the first item after the write (`mS`:568-571). | Blink mode, `min(X, Y) <= 1`, `L + phi >= S + 1`, the other phase at least 5 pulse cycles, different duty. Blink with `X = 0` or `Y = 0` at `L >= 1` is the smallest case (FIDELITY M6). | `X_SYNC_SHORT` (`S >= 2` or `L + phi < S + 1`; blink `X = 0` removed entirely; conservative) | `rtl_s2_p2_c_trace2.txt` (`X=0, Y=4`, `G = 3`, excluded by `X_SYNC_SHORT` only); `rtl_s2_p2_a_trace0.txt` (`X=0, Y=4`, `L = 4`) | 4/4 each; `uvm_fatal` at cycles 25 and 18 |
| **S1** heartbeat with `DUTY_CYCLE.A = B` | (b), S-03 | The scoreboard takes `dc_mod = LargeB` when `A = B` (`mS`:440, 535) and predicts the ramp `A, A + (Y+1), ...` (`mS`:446-448, clamped at `mS`:546-551); `pwm_chan` holds `A` (`pattern_repeat`, `RC`:137, 170-171). The oracle's default S-03 is the ramp reading; the documentation covers `B > A` and `B < A` only. | Heartbeat, `A = B`, the first step `A + Y + 1` observably different from `A` at the configured resolution, `X >= 4` or the item compared after the settle window. | `X_HTBT_EQ` (exact for the configuration; removes all of `A = B`) | `rtl_s3_p2_a_trace2.txt` (found unguided, first heartbeat run), `rtl_s3_p2_c_trace2.txt`; directed: `directed_htbt_eq_perf_like.txt` | 4/4 for kind (b): RTL identical, port rejects, oracle `silent = [S-03]`, `spec = []`, UVM `uvm_fatal` |
| **C4** `DUTY_CYCLE` left at its reset value | (a), in the replay's default mode | `set_duty_cycle` uses `csr_update` (`mV`:122-123), which issues no write when the value equals the mirrored reset value `0x7fff_7fff` (`csr_utils_pkg.sv`:137). The scoreboard's `duty_cycle` then keeps its declaration value 0 (`mS`:50); the only assignment of `0x7fff` is in the reset branch (`mS`:422-423), which does not execute in a single-reset run (FIDELITY 3.1, D1). The design runs at `0x7fff`; the scoreboard expects duty 0 and `PhaseUnknown` (`mS`:584, 596-597). | `A = B = 0x7fff`, `DC_RESN >= 1` (at `DC_RESN = 0` the duty `0x7fff` gives no pulse and the expectations coincide). | `X_RESETDC` (exact for the configuration) | `rtl_s1_d0r1_a_trace1.txt` | 4/4 in the default replay mode; `uvm_fatal` `mS`:384 at cycle 28 |

Qualification of C4. The verdict of check 4 depends on the start-up model of the replay engine,
which its owner changed during this session (`harness/replay/replay.py` and
`common/replay_tb.sv`, 2026-11-23 21:50 to 21:57).

| Replay mode | Verdict on `rtl_s1_d0r1_a_trace1.txt` |
|---|---|
| Default since 21:57: bench start-up (reset branch not executed), `csr_update` rule (`DUTY_CYCLE` write skipped) | REJECT, `uvm_fatal` at cycle 28 |
| `--force-writes` (every write issued) | ACCEPT |
| `--legacy-reset` (reset low from time 0; the reset branch runs and sets `0x7fff`) | ACCEPT |
| Engine before 21:50 (both legacy behaviours) | ACCEPT (observed at 19:52) |

The default mode follows the code reading of FIDELITY 3.1; that reading has not been executed in
the full bench. The complementary job `rtl_s1_d0r1_skip0n` runs the port with the write seen
(`CSR_SKIP0`) on exactly the excluded point: `c_reject` is unreached to depth 66.

Exclusion checks ("the previous witness becomes unreachable"): `e04_closure.py` evaluates the
Python mirror of every exclusion on every witness (`excluded_by` in `results/e04/<job>.json`).

| Witness | Excluded by |
|---|---|
| `rtl_ctl_tight` (C1 boundary) | `X_LATE_EN` |
| `rtl_s1_d0r1_a` (C4) | `X_RESETDC` |
| `rtl_s2_p2_a` (C3, `L = 4`) | `X_SYNC_SHORT`, `X_SYNC_EXPIRED` |
| `rtl_s2_p2_b` (C2 blink) | `X_SYNC_EXPIRED` |
| `rtl_s2_p2_c` (C3) | `X_SYNC_SHORT` |
| `rtl_s3_p2_a` (S1) | `X_HTBT_EQ`, `X_SYNC_EXPIRED` |
| `rtl_s3_p2_b` (C2 heartbeat) | `X_SYNC_EXPIRED` |
| `rtl_s3_p2_c` (S1) | `X_HTBT_EQ` |

The formal confirmation that an exclusion removes its class is the unreached `c_reject` of the
subsequent run over the same space (Section 3.3).

### 3.3 Stage table

Common to every job: checker `CHECKER_MASTER`, `NO_ORACLE` (classification by check 3 on the
witness), scoreboard lead 3 to 4 on both writes, `PWM_EN` after `CNTR_EN`, all other
configuration free (`INVERT`, 16-bit `PHASE_DELAY`, `DUTY_CYCLE.A/B`) within the stated mode.
"Depth" is the SBY depth `D`. A cover in a clocked block reports the condition of the previous
step and step `s` is trace cycle `s - 1`, so a run of depth `D` decides `c_reject` for trace
cycles 0 to `D - 3` (verified: `rtl_s2_p2_a` reports step 20 for a `uvm_fatal` at cycle 18).
`CNTR_EN` cycle: 6 to 12 in stage (i), 6 to 7 in stages (ii) and (iii).

Excluded classes are named by class; the defines are `X_LATE_EN` (C1), `X_SYNC_EXPIRED` (C2),
`X_SYNC_SHORT` (C3), `X_RESETDC` (C4), `X_HTBT_EQ` (S1). Solver: Yices, except in the benchmark
rows. Job names are those of `experiments/e04_closure.py`; the exact command of each job is the
field `command` of `results/e04/<job>.json`.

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

Notes on the table.

1. `rtl_s1_d0r1_skip0` was stopped to free a solver slot and is superseded by
   `rtl_s1_d0r1_skip0n`. `rtl_s3_p2_d` was stopped when its step time reached 7 min at step 33
   and tripled per step; it decides trace cycles 0 to 30 only, which is 3.5 pulse cycles after the
   latest `PWM_EN` and gives no guarantee. `rtl_s2_small` was stopped at step 51 of 61
   (Section 3.6, R7).
2. `rtl_s1_d1r1_b`, `rtl_s2_p4_d` and `rtl_s3_p4_d` were not run: at the measured growth they do
   not finish within the session.
3. The vacuity rows (`rtl_v_*`) evaluate the single cover `c_few` with `N = 3`; the two rows over
   `X in 4..5` use `N = 1`.

Depth requirement (`SettleTime + 3 = 7` pulse cycles after `PWM_EN`): with `X_LATE_EN` the latest
`PWM_EN` cycle is `c_max + 5P + 6`.

| Jobs | Latest `PWM_EN` cycle | Last decided cycle | Pulse cycles after `PWM_EN` |
|---|---|---|---|
| Stage (i), `P = 2`, depth 47 | 28 | 44 | 8 |
| Stage (i), `P = 4`, depth 71 | 38 | 68 | 7.5 |
| Stage (ii), `P = 2`, depth 71 | 23 | 68 | 22.5 |
| Stage (iii), `P = 2`, depth 67 | 23 | 64 | 20.5 |

### 3.4 Solver benchmark

Query: plain mode, `CLK_DIV=0`, `DC_RESN=0`, `X_LATE_EN`, depth 47, covers `c_reject` and five
`c_vac_*` (the benchmark runs predate `c_few`). All three solvers return the same verdict:
`c_reject` unreached, the five vacuity covers reached at identical steps.

| Solver | Where | Wall time |
|---|---|---|
| Yices 2.8.0 | image `tapeout-toolchain:20261123` (Yosys 0.71+77) | 112 s |
| Bitwuzla 0.9.1 | image | 202 s |
| Z3 4.16.0 | host (Yosys 0.71) | 1724 s |

The image contains no sv2v; `run_conf.sh` produces `build/formal/pwm_rtl_flat.v` on the host
(sv2v 0.0.13) and mounts it. Yices is used for every other job.

### 3.5 Controls

| # | Control | Result | Evidence |
|---|---|---|---|
| K-a | Vacuity, existential: per job, covers showing that the scoreboard compared and matched at least `N = 3` items after its `PWM_EN` write (`c_vac_n`), `N` of them with a pulse (`c_vac_pulse`), with inverted polarity (`c_vac_invert`), with non-zero phase delay (`c_vac_phase`). | Reached in every job of every stage (steps in Section 3.3), with two exceptions: `rtl_s2_small` reaches none (Section 3.6, R7), and `rtl_ctl_planted` does not reach `c_vac_invert` (K-b). Every vacuity witness was replayed: the real scoreboard accepts and reports a non-zero compared count. | `results/e04/<job>_witnesses.json`, kind `VACUITY WITNESS` |
| K-a' | Vacuity, universal: `c_few` = some trace reaches the last decided step with fewer than `N` compared items. | Plain mode, all three closed configurations: `c_few` unreached, so **every** trace of the space has at least 3 items compared and matched after the scoreboard's `PWM_EN` write by the last decided cycle. Blink `X, Y <= 5` and reduced heartbeat `X <= 5`: `c_few` reached (some trace has fewer than 3). Restricted to `X in 4..5` with `N = 1`: unreached in both modes, so every trace with `X >= 4` has at least one compared item. | `rtl_v_*` rows of Section 3.3 |
| K-b | Planted defect: `build/formal/planted/pwm_checker_master.sv` adds 1 to the expected active count when `INVERT = 1` and the duty is at least 50% (one line, `S:584`). Same space, exclusions and depth as `rtl_s1_d0r0`. | `c_reject` reached at step 20 in 113 s; `c_vac_invert` becomes unreached, as the defect implies. The same query on the unmodified port is unreached at depth 47. | `rtl_ctl_planted` |
| K-b' | Tightness of `X_LATE_EN`: the bound relaxed by one cycle (`LATE_SLACK=1`). | `c_reject` reached at step 22 with `e - k_e = c + 5P + 3`; four checks: CONFIRMED FALSE ALARM. | `rtl_ctl_tight`, `rtl_ctl_tight_trace1.txt` |
| K-c | No undriven or implicitly declared wire. | 0 occurrences of "has no driver" or "implicitly declared" in any `build/formal/rtl_*.out` of this experiment; `run_conf.sh` aborts on either. | `grep -lE "has no driver|implicitly declared" build/formal/rtl_*.out` returns nothing |
| K-d | Witness integrity. | Every one of the 84 traces (rejection and vacuity) is reproduced by re-simulation of the original RTL. | `rtl_resimulation_identical` in the JSON files |

### 3.6 Further results

| # | Result | Label | Evidence |
|---|---|---|---|
| R1 | Yices is 15 times faster than Z3 and 1.8 times faster than Bitwuzla on the benchmark query. | verified | Section 3.4; `results/e04/rtl_bench_*.json` |
| R2 | Plain mode, lead 3 to 4: after exclusion of C1 the port accepts the real RTL at `(CLK_DIV, DC_RESN) = (0,0)` to depth 47 and `(1,0)` to depth 71; at `(0,1)` to depth 71 after the additional exclusion of C4. | verified | `rtl_s1_d0r0`, `rtl_s1_d1r0_a`, `rtl_s1_d0r1_b` |
| R3 | `X_LATE_EN` is exact: one cycle beyond it a false alarm exists (K-b'), inside it none exists in plain mode (R2). The E02 condition `G >= 5P + 3 + skew` is thereby confirmed as the exact boundary at `P = 2` and as a sound exclusion at `P = 4`. | verified | `rtl_ctl_tight`, R2 |
| R4 | Blink mode produces confirmed false alarms that are independent of C1: classes C2 and C3. | verified | `rtl_s2_p2_a`, `_b`, `_c`; four checks each |
| R5 | Heartbeat mode produces class S1 (kind b) and class C2 (kind a). | verified | `rtl_s3_p2_a`, `_b`, `_c` |
| R6 | S1 is reproduced by a configuration that `pwm_perf_vseq` generates: heartbeat, `A = B = 0`, `X = Y = 0xFFFF`, `P = 2`. The real scoreboard raises `uvm_fatal` at cycle 131090 after 65532 compared items; the oracle reports S-03 only. | verified (replay); the trace is outside the bounded search | `results/e04/directed_htbt_eq_perf_like.txt`; `python3 harness/replay/replay.py results/e04/directed_htbt_eq_perf_like.txt --version master --pwm-en-at 11 --cfg-at 5` |
| R7 | V1 (FIDELITY M1): in blink mode at `P = 2` with `X <= 3` and `Y <= 3` the port compares no item after its `PWM_EN` write within trace cycles 0 to 48. The acceptance of this subspace is vacuous. | verified for the port, to depth 51 (the run was stopped at step 51 of 61) | `rtl_s2_small`: `c_vac_any` and `c_reject` unreached through step 50 |
| R8 | Trigger law of C2 and C3 in simulation: with the Python port on the original RTL, blink mode, `P = 2`, phase delay 0, 12000 runs, `X, Y <= 7`, the verdict is a function of `(X, Y, L, sign(A - B))` with no mixed cell (0 of 576): rejection if and only if a phase of at least 5 pulse cycles exists, `L >= min(S + 1, 3) + [first phase inactive]`, and not (`X = Y = 7`). At `P = 4` and `P = 8` the boundary cells are mixed (8 of 384 and 8 of 256 cells). | verified for the port, by simulation only | `python3 experiments/e04_lead_law.py 2 2`; `python3 experiments/e04_lead_law.py 4 2 8000`; `python3 experiments/e04_lead_law.py 8 2 8000` |
| R9 | With all five exclusions, `e04_scout.py` finds 0 rejections in 12000 blink runs and 12000 heartbeat runs (`CLK_DIV <= 1`, `DC_RESN <= 2`, `X <= 7`, 60 and 90 pulse cycles after `PWM_EN`). | verified for the port, by simulation only | `python3 experiments/e04_scout.py blink --n 12000 --max-resn 2 --max-x 7 --max-y 7 --pulses 60 --excl X_LATE_EN,X_RESETDC,X_HTBT_EQ,X_SYNC_EXPIRED,X_SYNC_SHORT`; same with `htbt --max-y 65535 --pulses 90` |

### 3.7 Regression reachability

All statements of this section are derived from reading the sequences
(`artifacts/opentitan_pwm/master/dv/env/seq_lib/`) and are labelled *hypothesis*; the test that
decides each is a run of the full OpenTitan bench, which is not available here.

| Class | Sequences that can reach it | Estimate |
|---|---|---|
| C1 | `CLK_DIV=0, DC_RESN=0` with a `CFG`-to-`PWM_EN` gap of 16 core cycles or more | About 5e-5 per seed (E02, Section 3.5; unchanged). |
| C2 | `pwm_rand_output_vseq`: `X`, `Y` uniform in 0..65535 (`mV`:150-154), `CLK_DIV` 0..15, `DC_RESN` 0..14 (`mV`:98-100). Requires `L + phi >= 3`, i.e. three multiples of `P` in a window of `k_e + 3` = 6 to 7 cycles (`P = 2`), or two with a non-zero phase delay (`P <= 4`): 3 of 240 `CFG` values. Requires the counted phase short enough to be untrusted at the transition (`X` or `Y` in about 4..6). `pwm_phase_vseq` uses `X` in 7..15, `Y` in 11..23 (`pwm_phase_vseq.sv`:52-53) and is outside the trigger at `L = 3`. | Order 1e-6 per `pwm_rand_output` seed. |
| C3 | `pwm_rand_output_vseq` with `min(X, Y) <= 1` (4 of 65536 per parameter) and `L >= 1` (probability about `min(1, 7/P)`). `pwm_smoke_vseq` and `pwm_perf_vseq` set `X = Y` and are either vacuous (`X = Y = 0`, V1) or outside the trigger. | Order 1e-6 to 1e-5 per `pwm_rand_output` seed. |
| S1 | `pwm_perf_vseq` sets `A = B = rand_dc` in {0, 0xFFFF} and `X = Y = rand_blink` in {0, 0xFFFF} (`pwm_perf_vseq.sv`:52-58, 69-70); `BlinkEn` and `HtbtEn` are unconstrained random bits. The scoreboard's first step is observable only for `A = B = 0`, `Y = 0xFFFF` (the sum sets bit 16 and is clamped to 0xFFFF, `mS`:546-551). It occurs after `X + 1 = 65536` pulse cycles and needs `65541 * P` core cycles within `NUM_CYCLES = 1 049 000` bus cycles at a core clock of 0.25 to 1.0 times the bus clock (`pwm_env_cfg.sv`:21-22, 50): `P <= 4` always, `P = 8` for about half of the clock ratios. Factors: `P` in {2, 4, 8}: about 4.5/240; `rand_dc = 0` and `rand_blink = 0xFFFF`: 1/4; channels enabled: 1/2; at least one of six channels in heartbeat mode: 0.82. | About 2e-3 per `pwm_perf` seed. R6 confirms the rejection itself at `P = 2`. |
| C4 | `A = B = 0x7fff` from `rand_pwm_duty_cycle` (`mV`:143-148); no sequence sets it directly | 2^-32 per channel and seed. |

## 4. Corrections to earlier claims

| # | Earlier claim (where it was made) | Correction | Evidence |
|---|---|---|---|
| K1 | `X_LATE_EN` in `conf_rtl.sv` as left by the lead: "Exclude the E02 class: PWM_EN lands within SettleTime (4) pulse cycles of the counter start", `G + 2 <= 4P`. | The condition also removed the legal gaps `4P - 1` to `5P + 2 + k_e`, in which no rejection exists in plain mode. It is replaced by the exact complement of the C1 trigger, `e - k_e < c + 5P + 3`. The lead's run `rtl_m_excl` is a guarantee for the narrower space `G <= 6` only and is superseded by `rtl_s1_d0r0`. | `rtl_ctl_tight`, `rtl_s1_d0r0` |
| K2 | E03, Section 3: "`c_reject` reached step 22". | The step reported by SBY for a cover in a clocked block is one later than the step in which the condition holds; the `uvm_fatal` of that witness is at trace cycle 20, as its validation table states. No E03 conclusion changes. | Section 3.3 |
| K3 | First E04 runs set `P_END = D - 1` for `c_few`; that step is never evaluated, so `c_few` was unreachable by construction in the jobs `rtl_s1_*`, `rtl_s2_p2_a..d`, `rtl_s3_p2_a..c`, `rtl_ctl_*`. | `c_few` of those jobs is not a result. It is evaluated by the `rtl_v_*` jobs with `P_END = D - 2`. | `conf_rtl.sv`, comment at `c_few` |
| K4 | First validation pass of this session: one vacuity witness of `rtl_bench_yices` was reported NOT CONFIRMED (RTL re-simulation differs). | Cause: three validator threads shared the default trace file of `run_rtl.py`. The validator now writes a private file and the driver serialises validation; the witness validates. | `python3 harness/formal/validate_rtl_witness.py build/formal/rtl_bench_yices master` |
| K6 | This session, 19:52: the witness of `rtl_s1_d0r1_a` was classified NOT CONFIRMED (the real classes accepted it, also with the `DUTY_CYCLE` write suppressed). | The replay engine then asserted reset from time 0 and issued every write. Since its revision of 21:57 the same trace is rejected in the default mode; the class is recorded as C4, kind (a), with the qualification of Section 3.2. All 84 witness traces of E04 were revalidated after the revision (22:35). | Section 3.2; `results/e04/*_witnesses.json`, field `replay_mode` |
| K7 | FIDELITY M11: "This rests on code reading". | The rejection is reproduced on the real classes in the replay's default mode. The premise that the reset branch does not run in the full bench remains a code reading. | `python3 harness/replay/replay.py results/e04/rtl_s1_d0r1_a_trace1.txt --version master --pwm-en-at 4 --cfg-at 3` |
| K5 | FIDELITY M6: "blink Y = 0 / short B phase ... shows up only for some configurations". | The configurations are those with item lead `L + phi >= S + 1` (class C3); `X = 0` behaves as `Y = 0`. | Section 3.2 |

## 5. Open items

1. Not yet established: stage (i) at `CLK_DIV=1, DC_RESN=1` (`P = 8`). Required: job
   `rtl_s1_d1r1_b` (depth 113); at the measured growth (62 min for depth 71 at `DC_RESN=1`) it
   needs a longer session or a second engine.
2. Not yet established: closure of blink and heartbeat mode outside the reduced spaces of
   Section 7 (`P >= 4`, `X` or `Y` above 5, heartbeat with free 16-bit `A`, `B`, `Y`). The
   full heartbeat job `rtl_s3_p2_d` was stopped at step 33 after 20 min
   (`results/e04/rtl_s3_p2_d_incomplete.out`); step time was growing by a factor of about 3 per
   step. Required: an inductive or abstraction-based argument, or a longer run.
3. Not yet established: that `X_SYNC_EXPIRED` and `X_SYNC_SHORT` are exact. Both are conservative;
   they remove accepted traces (for example blink `X = 0` at `L = 0`, and `L + phi = 3` with an
   inactive first phase). Required: the exact trigger as a function of duty and phase delay, then
   a tightness control of the form K-b'.
4. Not yet established: that the scoreboard's reset branch does not execute in the full bench.
   C4 depends on it. Required: one run of the full bench with `DUTY_CYCLE` at its reset value.
   Not checked: whether the E02 and E03 replay verdicts are unchanged under the replay revision
   of 21:57 (the E04 witness of C1, `rtl_ctl_tight`, is confirmed under it).
5. Not yet established: the regression rates of Section 3.7, in particular the 2e-3 per seed of S1
   in `pwm_perf_vseq`. Required: the full bench with a commercial simulator, or the nightly
   regression record of `pwm_perf`.
6. Not checked: more than one channel, more than one `PWM_EN` write, register writes after
   `PWM_EN`, `CNTR_EN` deassertion, scoreboard leads outside 3 to 4, `PWM_EN` before `CNTR_EN`.
7. Not checked: the earlgrey checker.

## 6. Next steps

1. Lead: decide whether S1 at 2e-3 per `pwm_perf` seed is consistent with the upstream nightly
   record; this is the only class of this report whose estimated rate is high enough to be
   observed. Completion: a statement with source.
2. Lead: update `README.md` Section 4, `MEMORY.md` and the GLOSSARY entries "Bounded guarantee" and
   "Closure" from Sections 3 and 7.
3. Closure agent (next session): run `rtl_s1_d1r1_b`, `rtl_s2_p4_d`, `rtl_s3_p4_d`
   (`python3 experiments/e04_closure.py --only 'd1r1|p4_d'`). Completion: an outcome row each.
4. Closure agent: replace the conservative blink exclusions by exact ones (open item 3).
5. Lead: rerun `experiments/e02_late_enable.py` and the E03 validations against the revised
   replay engine. Completion: unchanged or corrected tables in `RESULTS_E02.md` and
   `RESULTS_E03.md`.

## 7. Bounded guarantee

The statements below concern the synthesizable checker port `checker_models/pwm_checker_master.sv`
(default parameters, `CSR_UPDATE_SKIP = 1`) composed with the unmodified master `pwm_core` and
`pwm_chan` (sv2v translation, checked by `rtl_harness/check_sv2v.py`). Their transfer to the real
UVM classes rests on the fidelity of the port; in this experiment the port and the real classes
gave the same verdict on all 84 replayed traces.

Common write-timing space of every statement:

1. `DUTY_CYCLE`, `BLINK_PARAM`, `PWM_PARAM`, `INVERT` written at core cycles 1 to 4 after reset
   release and constant afterwards; one channel; one `CFG` write and one `PWM_EN` write.
2. `CFG.CNTR_EN` effective at core cycle `c`; `PWM_EN` effective at `e > c`.
3. The scoreboard observes the `CFG` write `k_c` and the `PWM_EN` write `k_e` cycles earlier,
   `k_c, k_e in {3, 4}`, and observes `CFG` before `PWM_EN` (`e - k_e > c - k_c`).
4. Class C1 excluded: `e - k_e < c + 5P + 3`.

Free in every statement: `INVERT`, the 16-bit `PHASE_DELAY`, and every field not restricted below.

| # | Mode and configuration space | Further excluded classes | `c` | Trace cycles decided | Guarantee |
|---|---|---|---|---|---|
| G1 | Plain (`BLINK_EN = 0`), `CLK_DIV = 0`, `DC_RESN = 0`, `DUTY_CYCLE.A, B` free | none | 6..12 | 0..44 (depth 47) | The port raises no error. Every trace has at least 3 items compared and matched after the scoreboard's `PWM_EN` write. |
| G2 | Plain, `CLK_DIV = 1`, `DC_RESN = 0`, `A, B` free | none | 6..12 | 0..68 (depth 71) | As G1. |
| G3 | Plain, `CLK_DIV = 0`, `DC_RESN = 1`, `A, B` free | C4: not (`A = B = 0x7fff`) | 6..12 | 0..68 (depth 71) | As G1. |
| G4 | Blink (`BLINK_EN = 1`, `HTBT_EN = 0`), `CLK_DIV = 0`, `DC_RESN = 0`, `X, Y in 0..5`, `A, B` free | C4; C2: `L + phi < 3`; C3: `X != 0` and (`min(X, Y) >= 2` or `L + phi < min(X, Y) + 1`) | 6..7 | 0..68 (depth 71) | The port raises no error. For `X in 4..5` every trace has at least one compared item. For `X, Y <= 3` no item is compared (R7): the statement is vacuous there. For `X <= 3`, `Y in 4..5` the number of compared items is not established. |
| G5 | Heartbeat (`BLINK_EN = HTBT_EN = 1`), `CLK_DIV = 0`, `DC_RESN = 0`, `X in 0..5`, `A, B in {0, 0x4000, 0x8000, 0xC000}`, `Y in {0x3FFF, 0x7FFF}` | S1: `A != B`; C2: `L + phi < 3`; C3: `X >= 2` or `L + phi < X + 1` | 6..7 | 0..64 (depth 67) | The port raises no error. For `X in 4..5` every trace has at least one compared item. For `X <= 3` some traces have fewer than 3 compared items. |

Each statement covers at least `SettleTime + 3 = 7` pulse cycles after the latest admissible
`PWM_EN` (Section 3.3). The statements say nothing beyond the last decided trace cycle.

No guarantee was obtained for:

1. Plain mode at `CLK_DIV = 1`, `DC_RESN = 1` (stage (i) is therefore incomplete as a whole), and
   any configuration with `CLK_DIV > 1` or `DC_RESN > 1`.
2. Blink mode at `P >= 4` or with `X` or `Y` above 5.
3. Heartbeat mode outside the grid of G5; the run with free 16-bit `A`, `B`, `Y` decided 31 trace
   cycles only.
4. Traces inside the excluded regions. `X_LATE_EN`, `X_RESETDC` and `X_HTBT_EQ` are exact;
   `X_SYNC_EXPIRED` and `X_SYNC_SHORT` are conservative, so the excluded regions of C2 and C3
   contain accepted traces as well as rejected ones, and may contain further classes.
5. Scoreboard leads outside 3 to 4, several channels, several `PWM_EN` writes, writes after
   `PWM_EN`, `CNTR_EN` deassertion.

Closure in the sense of the GLOSSARY is reached for G1 to G5: every reached `c_reject` of the
runs over these spaces is assigned to one of the classes C1 to C4 and S1, each class is excluded
by an explicit assumption, and the remaining search ends in an unreached cover.

Reproduction: `python3 experiments/e04_closure.py` reruns every job (`--force` to overwrite
existing results); `python3 experiments/e04_closure.py --table` prints Section 3.3 from
`results/e04/`.
