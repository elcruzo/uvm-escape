# AUDIT 01 — Adversarial audit of Results E02 (late `PWM_EN` false alarm)

Date: 2026-11-23. Subject: `docs/RESULTS_E02.md`, `experiments/e02_late_enable.py`,
`results/e02_late_enable.json`, `results/e02_traces/`, `harness/replay/`.

## 1. Scope and method

1. The audit attempted to refute the claim that the master OpenTitan PWM scoreboard raises
   `uvm_fatal` "did not MATCH" on correct RTL behaviour when `PWM_EN` is written five or more
   pulse cycles after `CFG.CNTR_EN`.
2. Method: reading of the original classes, the replay environment, the real bench
   (`artifacts/opentitan_pwm/master/dv/`), the OpenTitan base libraries
   (`third_party/opentitan/hw/dv/sv/`, read-only) and the generated register top
   (`build/ipgen/pwm/rtl/pwm_reg_top.sv`); a from-scratch rebuild of the replay binary in
   `build/audit_e02/build/replay_master/`; additional RTL-plus-replay sweeps written for this audit.
3. No existing file was modified. Scratch material is under `build/audit_e02/`
   (`rebuild_and_run.py`, `sweep_gap.py`, `phase_like.py`, `reach_mc.py`, logs, traces).
4. Not done: execution of the full OpenTitan bench (no commercial simulator). All statements
   about the real bench's TL-UL and CDC timing in Sections 3 and 4 are derived by reading source,
   not by simulation, and carry that limitation.
5. `harness/replay/replay.py` and `validate.py` were modified on disk by another party during the
   audit (19:17). The audit's rebuild and sweeps imported `replay.py` as it stood at each
   invocation; the SystemVerilog sources under `harness/replay/common` and `master` did not change.

## 2. Checker-source integrity

1. **The three checker sources are compiled unmodified.** The Verilator dependency file of the
   replay build (`build/replay_master/Vreplay_tb__ver.d`) lists
   `artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv`, `pwm_monitor/pwm_monitor.sv`,
   `pwm_item.sv`, `pwm_monitor_cfg.sv`, `pwm_monitor_pkg.sv`, `pwm_if.sv` as read directly.
   `replay.py` performs no preprocessing, substitution or patching of sources; it passes paths and
   include directories only. No file of the same name exists in any earlier include directory.
2. Provenance. `pwm_monitor.sv` and `pwm_item.sv` are byte-identical to
   `third_party/opentitan/hw/dv/sv/pwm_monitor/` at d19cc6e4. `pwm_scoreboard.sv` is not present in
   the sparse checkout; the audit fetched
   `hw/ip_templates/pwm/dv/env/pwm_scoreboard.sv.tpl` at commit d19cc6e43ed1 from upstream and
   diffed it: the only differences are the 14 substitutions `${module_instance_name}` -> `pwm`
   (ipgen rendering). The artifact is the upstream scoreboard.
3. Report line numbers in the replay log (`pwm_scoreboard.sv(384)` for the fatal, `(163)`, `(174)`,
   `(274)`) coincide with the line numbers of the artifact file.
4. Macros. `gfn`, `gmv`, `DV_CHECK_EQ`, `DV_EOT_PRINT_TLM_FIFO_CONTENTS`, `uvm_object_new`,
   `uvm_component_new` come from the unmodified OpenTitan `dv_macros.svh`; `uvm_info/error/fatal`,
   `uvm_field_int`, `compare()`, `uvm_tlm_analysis_fifo` come from the Accellera 1800.2-2020.3.1
   library (Verilator fork), not from a stub. No macro used by the checker is redefined by the
   harness (`uvm12_compat.svh` defines only `m_uvm_get_type_name_func`).
5. Wording correction: the phrase "stubbed UVM environment" is inaccurate in the direction that
   understates fidelity. UVM itself, `dv_base_scoreboard`, `dv_base_env_cfg`, `dv_base_reg` and the
   reggen RAL are real; the stubs are `cip_base_pkg`, `tl_agent_pkg`, `csr_utils_pkg`,
   `clk_rst_if`, `pwm_env_cfg`, `pwm_env_cov`, and the testbench that replaces `pwm_env` and the
   virtual sequences.

## 3. Stub fidelity

| Construct | Real bench | Stub / replay | Effect on E02 |
|---|---|---|---|
| `uvm_fatal` at `:384` | Terminal: yes. UVM_EXIT, test fails. | Real UVM macro; observe-only catcher returns THROW; verdict REJECT. Under Verilator the statements after the fatal still execute in the same time step (log shows `:408` after the fatal). | None on the verdict. |
| `pwm_item::compare` | `uvm_field_int` over period, duty_cycle, active_cnt, inactive_cnt, phase, invert, monitor_id | Same source, real field macros; the log prints all seven fields and `MISCMP` on `duty_cycle` | None. Same field set. |
| `gmv(ral.regwen.regwen)` gate (`:145`) | Mirrored value of the reggen RAL, reset to 1 by `dv_base_scoreboard::reset` | Same RAL class, same reset path (`reset occurred` / `out of reset` in the log); writes are accepted (log shows all six register messages) | None. |
| `csr.predict`, `get_field_val`, `get_multireg_idx` | Real | Real (`dv_base_reg`, `dv_utils_pkg`; `get_multireg_idx` copied verbatim into the package replica) | None. |
| `process_tl_access` call path | `tl_monitor` -> fifo -> `process_tl_a_item` -> `predict_tl_err` -> `process_tl_access(AddrChannel)`; D channel later | Direct call, A then D in the same time step | None for legal CSR writes; D-channel processing of a write does nothing in `pwm_scoreboard`. |
| Time of the scoreboard-side write | TL-UL clock edge of the address-phase handshake | `#1` after a core-clock edge chosen by `--pwm-en-at` / `--cfg-at` | The modelling parameter "skew". See Section 4.1. |
| Same-time-step ordering, item versus TL write | A race only when TL and core edges coincide | Deterministic: the write follows the item emitted at the same edge | Equivalent to one cycle of skew. Covered by the skew sweep. |
| Reset branch of `compare_trans` (`:411-432`) | Executes only if `cfg.under_reset` is set when the task is entered or re-entered; otherwise the task blocks in `item_fifo.get` | Executes (reset asserted at time 0) | None. Declaration initialisers and the reset branch give identical values for every variable E02 depends on: `ignore_state_change = 4`, `synchronized = 0`, `first_activation = 1`, `channel_en = 0`. |
| `cfg.en_scb` | 1 by default | 1 (real `dv_base_env_cfg`) | None. |
| Monitor `active`, `clk_div`, `resolution` | Set in `set_cfg_reg` before the CSR write (`pwm_base_vseq.sv:83-89`) | Set in `do_writes` before the cfg write | None. |
| Monitor emits idle items for a disabled channel | Yes, by design (`pwm_monitor.sv:135-136, 179-196`; `pwm_base_vseq.sv:86-87`) | Same source | This is the precondition of the mechanism and it holds in the real bench. |
| `start_cntr` | `dut.u_pwm_core.clr_phase_cntr` (`tb.sv:61`) | `u_core.clr_phase_cntr` of the same `pwm_core` | None. |
| Order of writes | Sequences write `PWM_EN=0`, channel registers, `INVERT`, then `CFG`, then `PWM_EN` (smoke: `CFG` first) | channel registers, `INVERT`, `CFG`; `PWM_EN` once, late | The initial `PWM_EN=0` write only re-arms `ignore_state_change` to its initial value 4. No effect. |
| Number of channels | 6 monitors, 6 compare processes | Channel 0 only | Channels are independent in the scoreboard except that every `PWM_EN` write re-arms `ignore_state_change` for all channels (`:171`). Matters for staggered enables (Section 4.4), not for E02's single write. |
| Coverage (`en_cov`) | On in the nightly | Off | None on checking. |

No stub difference was found that creates or masks the reported mismatch.

## 4. Timing realism and regression reachability

### 4.1 Skew (scoreboard write versus core-domain update)

1. `process_tl_access` runs at the TL-UL clock edge of the A-channel handshake. The register value
   reaches `pwm_core` through `prim_reg_cdc` (`pwm_reg_top.sv:274-297`): source flop, two-flop
   synchroniser in the core domain, destination pulse, sub-register write, and a flopped `qe`
   (`:1287-1297`). Counting core edges after the handshake: synchroniser at edges 1 and 2, write at
   edge 3, `q`/`qe` visible to `pwm_core` in the cycle after edge 3.
2. Minimum and typical skew: **3 core cycles**. With `+cdc_instrumentation_enabled=1` (set in
   `pwm_sim_cfg.hjson`) the synchroniser adds a random 0/1 cycle: **3 to 4**.
3. Skews 0 and 1 are not realistic; skew 2 is at best a boundary case. 38 of the 99 reported false
   alarms use skew 0 or 1; 28 use skew 2; 33 use skew 4. Skew 3 was not run by E02.
4. The audit ran skews 2, 3, 4 (`build/audit_e02/sweep_gap.py`). The false alarm **stays** at
   realistic skew. Larger skew makes it more frequent, because every idle item emitted between the
   scoreboard's write and the core-domain update is compared against an enabled-channel
   expectation.
5. Because `CFG` and `PWM_EN` cross identical CDC paths, the skew cancels on the DUT side: the gap
   between the two core-domain strobes equals the gap between the two address phases (plus or
   minus one cycle of CDC jitter).

### 4.2 Exact trigger condition

1. The 5th idle item is emitted at the clock edge ending core cycle `E + 2 + 5P` (`E` = cycle of
   the `CNTR_EN` strobe, `P = (CLK_DIV+1) * 2^(DC_RESN+1)`). The scoreboard must process the
   `PWM_EN` write after that item.
2. In terms of the strobe gap `G` (core cycles from the `CNTR_EN` strobe to the `PWM_EN` strobe):
   **`G >= 5P + 3 + skew`**. Measured first rejecting gap at skew 3: P=2: 16; P=4: 26; P=6: 38;
   P=8: 50; P=44 (smoke configuration): 227. At skew 4: 17, 27, 38, 50, 227.
3. "Five idle pulse cycles after `CNTR_EN`" is therefore a correct but loose statement. The
   condition is five monitor items processed by the scoreboard since the later of the `CFG` write
   and the most recent `PWM_EN` write, before the enabling write is processed.
4. A rejection additionally requires the enabled channel to produce an observable pulse. With
   `DC_RESN=0` and `DUTY_CYCLE.A < 0x8000` in plain mode the enabled output stays idle, matches the
   expectation, and no rejection occurs at any gap (0 of 69 runs).
5. Above the threshold the rejection is not universal for P >= 4: some enable phases happen to
   align (for example P=8, skew 3, gaps 54-57 accept). For P=2 every gap from the threshold upward
   rejected.

### 4.3 Write-to-write latency in the real bench

1. `tlul_adapter_reg` drives `d_valid = outstanding_q`: the response to a CDC'd write is returned
   in the cycle after the request and is **not** delayed by the CDC. `a_ready` is stalled only when
   the *addressed* register is busy (`pwm_reg_top.sv:3503-3512`), so a `PWM_EN` write that follows a
   `CFG` write is not stalled.
2. Address-phase gap between two consecutive `csr_wr` calls, in TL-UL cycles:
   about 3 fixed + wait for the free-running `d_ready` pulse (0..10) + `a_valid_delay` (0..10).
   With `zero_delays` (40% of seeds, `dv_base_env_cfg.sv:186`) the gap is 2 to 4 TL cycles.
   Without it: 3 to about 24 TL cycles, typically 12.
3. Core clock = bus clock x `clk_scale/1024`, `clk_scale` in [256, 1024] (`pwm_env_cfg.sv:21-22`).
   One TL cycle is 0.25 to 1 core cycle. The gap is therefore at most about 24 core cycles,
   typically 7, and 1 to 4 with zero delays.
4. Consequences:
   - P=2 (`CLK_DIV=0, DC_RESN=0`), needs 16 to 17: **reachable**, in the upper tail only.
   - P=4, needs 26 to 27: **not reachable** with one write-to-write gap (maximum about 24).
   - P>=6: not reachable.
   - `pwm_smoke_vseq` (P=44, four writes between `CFG` and the enabling write, at most about
     100 core cycles against 227 needed): not reachable.
5. **No configuration tested in E02 is reachable by the regression.** E02's smallest period is 4
   and its gaps start at 24 core cycles. The reachable case (P=2) was not in E02; the audit ran it
   and it rejects (Section 5.3).

### 4.4 Estimate of affected seeds

Model (`build/audit_e02/reach_mc.py`): gap in TL cycles = c + residual wait for a `d_ready` pulse
(renewal process, period uniform 1..11) + uniform 0..10; c in {2,3,4}; clock ratio uniform in
[0.25, 1]; threshold 16 or 17 core cycles.

| Factor | Value |
|---|---|
| P(`CLK_DIV=0` and `DC_RESN=0`), uniform 0..15 x 0..14 | 1/240 |
| P(non-zero delays) | 0.6 |
| P(gap >= 16..17 core cycles), given the above | 0.012 to 0.031 (central 0.02) |
| P(some enabled channel shows a pulse), `pwm_rand_output` | about 0.8 to 0.9 |
| **Per sequence run, `CFG` -> `PWM_EN` path** | **about 4e-5 (range 1e-5 to 8e-5)** |

Staggered start in `pwm_phase_vseq` (`sync_start=0`, half of its seeds): six consecutive `PWM_EN`
writes; a channel not yet enabled becomes `synchronized` if five items fall in any one gap.
Estimated P(some gap long enough at P=2) = 0.09 to 0.33, giving about 2e-4 to 8e-4 per staggered
seed. This path was derived by reading only; the replay engine drives one channel and one
`PWM_EN` write and cannot exercise it. A phase-vseq-like single-channel configuration
(`A=0x4000, B=0xC000`, blink, X=7, Y=11, P=2) does reject at gap >= 16 (skew 3) with no oracle
finding (`build/audit_e02/phase_like.py`).

Nightly total (25 `rand_output`, 10 `heartbeat_wrap`, 10 `perf`, 25 `phase`, 1 `regwen`,
25 `stress_all` x 5 sub-sequences, 10 `smoke`): about 130 exposed sequence runs on the first path
and 12.5 staggered seeds on the second. **Expected false failures: about 0.01 per nightly
regression (range 0.002 to 0.03), that is one per roughly 30 to 500 nightly runs; about 5e-5 per
seed.** The constants were read from source, not measured; the estimate is an order of magnitude.

This rate is not in conflict with the absence of constant nightly failures. No mechanism was
found in the real bench that prevents the failure: `cfg.active` is set at `set_cfg_reg`, idle
items are emitted for disabled channels by design, `cfg.under_reset` is clear, items are not
discarded, the `prev_en` logic (`:159-168`) does not touch `synchronized`, and only a `CFG` write
(`:192`) clears it. What suppresses the failure is write latency being short relative to five
pulse periods in all but the fastest configuration. The scoreboard's own comment (`:25-28`) names
that corner (`ClkDiv=0, dcResn=0`, "up to 4 pulse cycles out") and `SettleTime = 4` matches it:
the upstream authors sized the window for the latency they observed, and the tail beyond it is
what remains exposed.

## 5. Independent reproduction

1. The replay binary was rebuilt from scratch into `build/audit_e02/build/replay_master/` and
   `results/e02_traces/plain_50_period_4_idle6_k0.txt` was replayed with `--pwm-en-at 36
   --cfg-at 10 --items --verbose`. Result: `REJECT`, 6 items, 4 ignored, 2 compared, 1 matched,
   `UVM_FATAL pwm_scoreboard.sv(384)` at trace cycle 38. Identical to the pre-existing binary and
   to the stored JSON row (skew 2). The totals 640 / 115 / 99 / 16 and the tables of Sections 3.2
   and 3.3 were recomputed from `results/e02_late_enable.json` and agree.
2. Walk-through against the original code (log `build/audit_e02/repro_idle6_k0_skew2.log`):
   - Cycle 10: writes `DUTY_CYCLE`, `BLINK_PARAM`, `PWM_PARAM`, `INVERT`, `CFG`. `:192` clears
     `synchronized`; `ignore_state_change[0]` is 4; `channel_en[0]` is 0.
   - Items 0-3 (cycles 18, 22, 26, 30): idle, period 4, phase unknown. `:375` is false
     (`synchronized=0`, ignore 4, 3, 2, 1), so `:400` decrements. Four items ignored.
   - Item 4 (cycle 34): ignore is 0, `:375` true. Expectation for a disabled channel:
     `channel_en=0` takes the first branch of `generate_exp_item` (`:521`), `dc` stays 0,
     active 0, phase unknown (`first_activation` and no active cycles). MATCHED. `:387` is false
     because `channel_en[0]=0`, so `:392` sets `synchronized[0]=1`.
   - Cycle 36: `PWM_EN` write. `:160` sets `channel_en[0]=1`; `:165-167` initialise blink state;
     `:171` sets ignore to 4. Nothing in `:158-175` clears `synchronized`.
   - Item 5 (cycle 38): idle (the pin first rises at cycle 39). `blink_state_untrusted` is false.
     Expectation: enabled, plain, `dc=0x8000`: active 2, inactive 2, phase 0. `:375` true through
     `synchronized`. Miscompare on `duty_cycle` (0 versus 0x8000). `uvm_fatal` at `:384`.
3. The mechanism of RESULTS_E02 Section 4 is **confirmed** step by step. One imprecision in step 5:
   in this example the failing item is a pulse cycle that lay entirely before the core-domain
   enable, not a truncated pulse.
4. The same trace at skew 4 (write at cycle 34) is accepted. The write then precedes the 5th
   item, `synchronized` is never set, and four further items are ignored. This is the boundary of
   Section 4.2, not a contradiction; it shows that the "idle" axis of RESULTS Section 3.2 does not
   measure the governing quantity.
5. Additional runs by the audit, all with zero oracle violations: P=2 `dc_a=0x8000` rejects for
   every gap >= 16 (skew 3) or >= 17 (skew 4); P=2 `dc_a=0x4000` never rejects; P=4, 6, 8 and the
   smoke configuration reject from the thresholds listed in Section 4.2.

Documentation check (`doc/theory_of_operation.md`):

1. Line 135: "Changes to `PWM_EN.EN_0` bit have no effect on the *timing* of the pulses, as the
   `phase_ctr` is common to all channels." Lines 170-171 describe disabling outputs through
   `PWM_EN`, reconfiguring, and re-enabling "using a single write to `PWM_EN`", which is an
   enable while the counter runs. Late enabling is permitted.
2. Line 136 reads in full: "Enabling `PWM_EN.EN_0`, or changing `PWM_PARAM_0.PHASE_DELAY_0` is
   acceptable while the PWM channel is enabled." RESULTS quotes it with an ellipsis. The sentence
   is self-referential as written; it supports the claim only on the reading "while the phase
   counter is enabled". Line 137 adds that "the shape of the following pulse may be unpredictable
   if they are changed while `CFG.CNTR_EN` is active". The specification therefore permits the
   action and leaves one pulse unspecified.
3. The pin trace of the example (idle through cycle 38, then 2 high / 2 low with period 4 aligned
   to the shared phase counter) is what the documentation requires for 50% duty at `DC_RESN=1`.
   The failing item contains no pulse at all, so the one-pulse allowance of line 137 is not the
   cause of the rejection. The oracle's "legal" verdict is upheld for this trace.

## 6. Verdicts

| Statement | Verdict | Basis |
|---|---|---|
| 5.1 The unmodified scoreboard and monitor reject traces of the unmodified RTL that the oracle judges legal, in the 99 runs | **CONFIRMED WITH QUALIFICATION** | Source integrity and mechanism confirmed; one run reproduced on an independent build. Qualification: the RTL is `pwm_core` driven at `reg2hw`, not the full `pwm` with its register top; and 66 of the 99 runs use a skew (0, 1, 2) below the 3 to 4 cycles of the real CDC. The 33 skew-4 runs and the audit's skew-3 runs stand without that qualification. |
| 5.2 The documentation permits enabling a channel at any time | **CONFIRMED WITH QUALIFICATION** | Lines 135 and 170-171 support it. The quoted line 136 is elided and ambiguous as written; "at any time" is an inference; line 137 allows one unpredictable pulse, which is not what fails here. |
| 5.3 Not established that the full regression exhibits the failure | **CONFIRMED** as a statement of non-establishment. Its supporting text is partly wrong: the sequences do not all write `PWM_EN` immediately after `CFG` (`pwm_smoke_vseq` writes three registers in between; `pwm_phase_vseq` staggers six `PWM_EN` writes), and the frequency can be estimated: about 5e-5 per seed, confined to `CLK_DIV=0, DC_RESN=0`. |
| 5.4 Stub fidelity not established | **Now established for the checker-side constructs** (Sections 2, 3). Reset sequencing has no effect. TL-write timing is established by reading only: realistic skew is 3 to 4. |
| 5.5 Not established that upstream regards this as a defect | **CONFIRMED.** Comments at `pwm_scoreboard.sv:25-28` and `pwm_base_vseq.sv:207-209` show upstream awareness of scoreboard/DUT notification skew and of the fast-counter corner; this points towards a known bench limitation. |
| Headline: the scoreboard raises `uvm_fatal` on correct RTL behaviour when `PWM_EN` is written five or more pulse cycles after `CFG.CNTR_EN` | **CONFIRMED WITH QUALIFICATION** | Not refuted. The defect is real in the checker classes: `synchronized` is set by a disabled channel's 5th idle item and is not cleared by the enabling write. Qualifications: (a) demonstrated in a replay environment, not the full bench; (b) the governing condition is `G >= 5P + 3 + skew` core cycles with an observable pulse, and above it rejection is phase-dependent for P >= 4; (c) every E02 configuration is unreachable by the existing regression; only P=2 is reachable, at about 5e-5 per seed. |

Strongest objection: the experiment demonstrates the defect only in stimulus the real bench cannot
produce (period >= 4 with gaps >= 24 core cycles, and two thirds of the false alarms at
non-physical skew). The claim survives because the audit's own runs at P=2 and skew 3 to 4 reject,
and because the mechanism is a property of the unmodified scoreboard source.

## 7. Required corrections to `docs/RESULTS_E02.md`

1. Section 2, step 3: state that the real CDC gives a skew of 3 to 4 core cycles; mark skews 0, 1
   (and 2) as outside the physical range; add skew 3. Report the false-alarm count for realistic
   skew separately (33 of 99 at skew 4 in the current data).
2. Sections 3.2 and 4: replace "idle pulse cycles before `PWM_EN`" as the governing variable by
   the condition of Section 4.2 of this audit (five items processed before the scoreboard's
   `PWM_EN` write; `G >= 5P + 3 + skew`). Note that the stored example is accepted at skew 4 for
   this reason.
3. Section 3: add a P=2 configuration (`CLK_DIV=0, DC_RESN=0, DUTY_CYCLE.A >= 0x8000`), the only
   regression-reachable one, and state that a rejection requires an observable pulse.
4. Section 4, step 5: the failing item in the smallest example is a wholly idle pulse cycle that
   preceded the core-domain enable; "truncated first pulse" applies to other runs only.
5. Section 5.2: quote line 136 in full, state the interpretation, and cite lines 135, 137 and
   170-171. Replace "at any time" by wording the text supports.
6. Section 5.3: correct "every regression sequence writes `PWM_EN` immediately after `CFG`"
   (false for `pwm_smoke_vseq` and for the staggered branch of `pwm_phase_vseq`); state that no E02
   configuration is reachable by the regression; give the estimate of about 5e-5 per seed
   (about 0.01 expected false failures per nightly run), labelled as derived from source.
7. Section 5.4: record that checker-source integrity and stub fidelity are established by this
   audit, that the scoreboard matches upstream `pwm_scoreboard.sv.tpl` at d19cc6e4 up to template
   substitution, and that TL/CDC timing remains unsimulated.
8. Section 2 table and status line: replace "the surrounding UVM environment is a stub" by an
   exact list (real: UVM, `dv_base_*`, RAL; stubbed: `cip_base_pkg`, `tl_agent_pkg`,
   `csr_utils_pkg`, `clk_rst_if`, `pwm_env_cfg`, `pwm_env_cov`, env and sequences). State that the
   design under test is `pwm_core` driven at `reg2hw`, without `pwm_reg_top`.
9. Section 5.5: cite the upstream comments at `pwm_scoreboard.sv:25-28` and
   `pwm_base_vseq.sv:207-209` as evidence that the limitation class is known upstream.
10. Add the untested staggered-enable path (`pwm_phase_vseq`, `sync_start=0`; `:171` re-arms all
    channels on every `PWM_EN` write) as an open item; the single-channel replay cannot exercise it.
