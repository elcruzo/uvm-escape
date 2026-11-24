# AUDIT_01: independent examination of the PWM checker ports

## 1. Scope and method

1.1 Deliverable examined: `checker_models/pwm_checker_master.sv`, `pwm_checker_eg.sv`,
`pwm_checker_model.py`, `FIDELITY.md`, `xcheck/`. Contract: `harness/INTERFACE.md` v1 including the
"Sampling convention" section. Nothing under `spec/` was read. No audited file was modified.

1.2 Method.

* The original monitor, item, scoreboard, `tb.sv` and `pwm_base_vseq.sv` of both versions were read
  first and the emission and compare/ignore rules were written down before any port was opened.
  The base-library files that decide scoreboard start-up state were also read
  (`third_party/opentitan/hw/dv/sv/dv_lib/dv_base_scoreboard.sv`, `dv_base_env_cfg.sv`,
  `common_ifs/clk_rst_if.sv`, `cip_lib/cip_base_scoreboard.sv`, `csr_utils/csr_utils_pkg.sv`).
* The ports were then compared construct by construct (section 2).
* 16 master and 13 earlgrey hand-constructed traces were run through `pwm_checker_model.py`
  (section 3.4). Verdict, item count, compared count and first-error cycle were predicted by hand
  from the original code for 15 master and 10 earlgrey traces; the remaining 4 are noted there.
* For master, the same 16 traces were additionally run through `harness/replay/replay.py`, which
  executes the original UVM monitor and scoreboard under Verilator. This is stronger evidence than
  the hand prediction, with two limits stated in 3.1. For earlgrey the replay does not build
  (`harness/replay/eg/pwm_env_pkg.sv` and `gen/eg_dv` are absent), so the earlgrey evidence is
  hand reasoning only.
* Scratch scripts and traces are in `/tmp/audit01/` (`scen.py`); they are not part of the repo.

1.3 Abbreviations follow FIDELITY.md: `mM/mI/mS/mV/mT` and `eM/eI/eS/eV/eT`. `PY` is
`pwm_checker_model.py`, `SVm`/`SVe` are the two SV ports.

## 2. Confirmed-faithful constructs

| # | Original | Port location | Verdict |
|---|---|---|---|
| 1 | `mM`:137-149 start_cntr / `clk_elapsed++` else-branch | PY:161-166, SVm:254-265 | faithful |
| 2 | `mM`:69-84 `phase_config_changed` (ce=0, fa=1, pcc, pcs=2) | PY:134-138, SVm:255-262 | faithful |
| 3 | `mM`:151-178 edge path; first rising edge swallowed; `pulse_cycle_start`; `active_cycles` not cleared on a rising edge | PY:167-179, SVm:267-285 | faithful |
| 4 | `mM`:179-196 idle item `(pcc - act, act)`, 32-bit unsigned compare | PY:180-184, SVm:286-295 | faithful |
| 5 | `mM`:197-204, 209-211 not-monitoring branch, `active` drop | PY:185-191, SVm:296-302 | faithful |
| 6 | `mM`:99-109 PhaseUnknown rule; `((ce-2)/(1+clk_div))*2**(15-resn)`, `[15:0]`, uint wrap of `ce-2` | PY:147-152, SVm:308-313 | faithful (SVm only for clk_div 0..3 with `SMALL_ARITH=1`) |
| 7 | `mI`:48 `(active_cnt << 16) / period`, signed 32-bit | PY:36-44,146, SVm:109-115 | faithful; field is redundant in compare (4.2) |
| 8 | `mI`:19-27, `eI`:15-23 seven compared fields | PY:55-60, SVm:376-377, SVe:279-280 | faithful |
| 9 | `mS`:300-304 `blink_state_untrusted` | PY:257, SVm:319 | faithful |
| 10 | `mS`:358, 390 `prev_item`. `item_fifo.get(input_item)` (`mS`:343) rebinds the handle to the monitor's freshly created object (`mM`:91), so `prev_item` keeps the earlier item; no aliasing occurs | PY:259,280 (copy), SVm:320-323,383-390 | faithful |
| 11 | `mS`:307-330 `synchronize_blink_state` (rewind if ignore>0, else advance; sync=1; ignore=0) | PY:260-270, SVm:323-335 | faithful |
| 12 | `mS`:437-499 `advance_blink_state`, 17-bit `int_dc`, bit-16 tests | PY:195-219, SVm:118-149 | faithful |
| 13 | `mS`:501-610 `generate_exp_item`: dc selection before advance/decrement, `ignore=SettleTime` re-arm, clip on bit 16, `first_activation` cleared even for ignored items, phase mask | PY:221-254, SVm:338-373 | faithful |
| 14 | `mS`:375-402 compare / fatal / `prev_item` or `synchronized=1` / ignore decrement | PY:273-286, SVm:379-397 | faithful |
| 15 | `mS`:158-175 pwm_en write; `mS`:177-199 cfg write | PY:109-131, SVm:242-251,418-426 | faithful for the v1 order |
| 16 | `eM`:30-66 monitor: item on every transition to active including the first; `pwm_prev` never re-initialised | PY:350-379, SVe:169-188 | faithful |
| 17 | `eM`:59-61, `eS`:436,444 phase; `16-(resn-1)` is 17 at resn=0 on both sides | PY:372-376,457, SVe:106-110 | faithful |
| 18 | `eS`:238-267 start-pulse and state-change windows, three filters, `uvm_error` | PY:464-487, SVe:283-299 | faithful |
| 19 | `eS`:289-304 blink; `eS`:310-389 heartbeat; `eS`:397-399 unconditional re-arm | PY:393-439, SVe:193-251 | faithful |
| 20 | `eS`:402-427 overflow/underflow, expression widths (32-bit context for the restore formula, 17-bit for underflow) | PY:440-452, SVe:253-270 | faithful |
| 21 | `eS`:28-43 initial values, `blink_cnt = X` on blink_param write (`eS`:184), skipped duty_cycle write leaves A=B=0 | PY:312-339, SVe:75,312-318 | faithful, subject to 4.6 |

## 3. Discrepancies

### 3.1 D1. Master: scoreboard `duty_cycle` after a skipped DUTY_CYCLE write. Severity: major

* Original lines: `mS`:340-344 and 410-431; `mS`:50 (no initialiser on `duty_cycle`);
  `dv_base_env_cfg.sv`:31 (`under_reset = 0`); `dv_base_scoreboard.sv`:32-48; `clk_rst_if.sv`:38,
  279-295; `cip_base_scoreboard.sv`:135-143; `csr_utils_pkg.sv`:137; `mV`:122-123.
* Port lines: PY:92-93 and 102-103; SVm:190-203, 344, 361, 420; FIDELITY.md §3 lines 81, 93, 97-98.
* Finding. The ports assume the scoreboard's reset branch (`mS`:410-431) has executed, giving
  `duty_cycle.A = B = 0x7fff`. By reading, it does not execute in a single-reset run.
  `compare_trans` is forked at time 0 (`mS`:105-110), finds `cfg.under_reset == 0` and blocks in
  `item_fifo.get()` (`mS`:343). `under_reset` is only set by `monitor_reset` after `rst_n` goes
  low, which the sequence does later through a delay and a non-blocking assignment. The task stays
  blocked through the whole reset and resumes at the first item with `under_reset == 0`. The
  branch is reached only if an item arrives while reset is asserted.
* Consequence. The scoreboard keeps the declaration values. The only one that survives the v1
  writes is `duty_cycle`: when `dc_a == dc_b == 0x7fff`, `csr_update` skips the write and the
  original holds A = B = 0, exactly the behaviour the author found and modelled for earlgrey (E9).
  `phase_cfg` and `int_dc` are overwritten by the cfg and pwm_en writes; all other fields have
  equal values either way.
* Minimal reproducing input: `clk_div=0 dc_resn=1 en=1 invert=0 blink_en=0 dc_a=dc_b=0x7fff`,
  two idle lines, `start_cntr` with `cntr_en` on line 2.
  * Waveform 1 high / 3 low per 4 cycles, first rise on line 4. Expected (original): expectation
    has `active_cnt=0`, fatal at the 5th item. Actual (port): ACCEPT, 5 items compared.
  * Waveform stuck low. Expected (original): ACCEPT. Actual (port): REJECT at the 5th item.
* Status of the evidence. This is established by reading and was not executed. The replay harness
  cannot decide it: `replay_tb.sv`:31-41 holds `rst_n` low from time 0, so there the branch does
  run, and its writes are never skipped. `xcheck` cannot decide it either. The time-0 ordering
  should be confirmed on a simulator with the unmodified `clk_rst_if` before the correction is
  applied.
* Effect on use: both false-accept and false-reject for one point of the duty-cycle space, which
  is the register reset default and so a likely choice for a minimal formal counterexample.

### 3.2 D2. FIDELITY.md §3 statement is inaccurate. Severity: minor (documentation)

"For master, every skippable value equals the scoreboard's reset-branch value, so skipping changes
nothing" (lines 97-98, repeated at SVm:202-203 and PY:97-99) depends on D1 and is not correct as
written. `SVm` has no `CSR_UPDATE_SKIP` parameter while `SVe` does.

### 3.3 D3. Cross-check coverage gaps. Severity: minor

`xcheck_tb.sv`:22-24 instantiates only `SMALL_ARITH=1`, `DEBUG_DC=1`, `CSR_UPDATE_SKIP=1`, and
`xcheck.py`:36 draws `clk_div` from 0..3. The generic-arithmetic path (`SMALL_ARITH=0`),
`DEBUG_DC=0` and `CSR_UPDATE_SKIP=0` of the SV ports have never been compared with anything. The
random duty-cycle draw makes the earlgrey skip path (A=B=0x7fff) improbable in the cross-check.

### 3.4 Scenario results

No disagreement was found between the Python port and the hand predictions, nor between the Python
port and the master replay. Columns: verdict, items, compared, first-error cycle.

| Master scenario | Hand | Python | Replay (original UVM) |
|---|---|---|---|
| plain 50% | ACCEPT, 11, 7 | same | same |
| duty 0, idle items | ACCEPT, 9, 5 | same | same |
| short period after sync | REJECT at 39 | REJECT at 39 | FATAL at 39 |
| blink X=0,Y=0, wrong duty throughout | ACCEPT, 0 compared | same | same |
| blink X=3,Y=2, wrong duty throughout | ACCEPT, 0 compared | same | same |
| blink X=5,Y=5 correct | ACCEPT, 20, 15 | same | same |
| blink X=5,Y=5, transition one pulse late | ACCEPT (absorbed) | ACCEPT, 21, 15 | same |
| blink X=5,Y=5, early transition after sync | REJECT at 76 | REJECT at 76 | FATAL at 76 |
| heartbeat A<B with bit-16 overflow, clipped | ACCEPT | ACCEPT, 33, 28 | same |
| heartbeat, output wraps to 0 instead of clipping | REJECT at 56 | REJECT at 56 | FATAL at 56 |
| phase_delay 0x5000, one-beat shift | ACCEPT | ACCEPT, 9, 5 | same |
| phase_delay 0x5000, no shift | REJECT at 24 | REJECT at 24 | FATAL at 24 |
| invert=1 | ACCEPT | ACCEPT, 9, 5 | same |
| en=0, output toggling | REJECT at 24 | REJECT at 24 | FATAL at 24 |
| clk_div=1, dc_resn=2 | ACCEPT | ACCEPT, 9, 5 | same |
| dc_a=dc_b=0x7fff | see D1 | ACCEPT | ACCEPT (not decisive, see 3.1) |

After a fatal the replay stops, so its item counts are lower than the port's on REJECT rows; the
item streams agree up to the fatal. On ACCEPT rows the full item streams (period, active,
inactive, phase, cycle) are identical.

| Earlgrey scenario | Hand | Python |
|---|---|---|
| plain, X=0, wrong duty | ACCEPT, 0 compared | same |
| plain, X=1, correct | ACCEPT, 10 items, 8 compared | same |
| plain, X=1, wrong duty | REJECT at 3rd item (cycle 12) | same |
| plain, X=1, wrong period | ACCEPT, 0 compared | same |
| A=B=0x7fff, X=1, wrong duty | ACCEPT with skip, REJECT without | same |
| blink X=3,Y=3 correct | ACCEPT, compared items 3,6,7,10,11,14,15 | ACCEPT, 7 compared |
| blink X=3,Y=3 wrong B duty | REJECT at item 6 (cycle 24) | same |
| blink X=1,Y=1, wrong duty | ACCEPT, 0 compared | same |
| invert=1, X=1 | ACCEPT, 8 compared | same |
| heartbeat X=3, A<B ramp | ACCEPT, compared items 6,10,14,18,22 | ACCEPT, 5 compared |
| heartbeat X=0 with overflow restore | 0 compared | same |
| heartbeat X=3 overflow; heartbeat X=3 underflow | not hand-traced | ACCEPT 0 compared; REJECT at 64 |

The last row is unverified: those two results are the port's output only.

## 4. Abstractions assessment

4.1 Single clock (§5.1), including the earlgrey monitor clock. The claim is accurate: `eT`:55 binds
`pwm_if` to the bus clock, and `pwm_env_cfg.sv`:23-25 randomises a ratio of 1 to 4. The
abstraction is sound only for ratio 1 and is disclosed. Earlgrey results therefore describe the
ratio-1 regression subset.

4.2 `duty_cycle` redundancy (§5.2). Sound. In both versions the field is a function of fields that
are compared, on both sides. The earlgrey SV rounding approximation cannot change `chk_err`.

4.3 `invert` and `monitor_id` equality (§5.3). Sound for static configuration. `monitor_id` is `i`
in both environments and `channel` in both scoreboards.

4.4 `SMALL_ARITH` (§5.4). Sound only under `!cfg_oob`. The harness must assume or assert it; the
port itself computes with `clk_div[1:0]` when the bound is violated.

4.5 Monitor `active` (§2, §5.9). The claims are accurate: master sets it from CNTR_EN before the
CFG write (`mV`:88), earlgrey from the PWM_EN bit after the write returns (`eV`:52-55). The two
`ACTIVE_FROM_RESET` settings bracket the original's activation time. They differ only when
`start_cntr` (master) or a `pwm` toggle (earlgrey) occurs before `cntr_en`. A formal search that
leaves `start_cntr` free before `cntr_en` should be run with both settings.

4.6 "Skipped register write" (§3). Accurate for earlgrey against `eS`:41 and the RAL reset values
(`pwm.hjson` resval 0x7fff), with one reservation: the earlgrey-commit `csr_utils_pkg.sv` is not
in the repo, so the skip was checked only against the master-commit file (line 137). Inaccurate
for master (D1, D2). The statement that the CFG write is never skipped is accurate.

4.7 Saturating counters and the `initial_dc` flag (§5.5). Sound: only `==1`, `==2` and truth value
are read in the original.

4.8 Zero-time FIFO, reset of monitor task locals, behaviour after fatal, items not modelled
(§1, §5.6, §5.7). Sound for the v1 contract and disclosed.

4.9 Section 6 of FIDELITY.md is labelled as hypotheses. M1 (blink with small X/Y never compares)
and E3 (X=0 disables comparison) were reproduced here by hand, and M1 also on the replay.

## 5. Reproduction of the author's checks

* `python3 checker_models/xcheck/xcheck.py --n 200 --rtl 30 --seed 3`: 1390/1390 trace-runs agree,
  61016 items compared field by field, 0 earlgrey debug duty-cycle differences. The Verilator
  binary was reused from `build/xcheck_afr1`; the simulation itself was re-run.
* `yosys -p 'read_verilog -sv -formal <file>; prep -top <module>'` (Yosys 0.71): exit 0 and no
  warnings for both `pwm_checker_master` and `pwm_checker_eg`.

## 6. Verdict

**Fit with listed corrections.**

1. D1: either constrain the master search to exclude `dc_a == dc_b == 0x7fff`, or model the
   skipped write (A = B = 0) behind a parameter as the earlgrey port does, after confirming the
   time-0 ordering on a simulator.
2. D2: correct FIDELITY.md §3 and the matching comments.
3. D3: extend the cross-check to the uncovered parameter settings before any of them is used.

Apart from D1, no shared misreading was found in the monitor, item, or scoreboard logic of either
version. The earlgrey port has no executed ground truth behind it; its assessment rests on hand
tracing.
