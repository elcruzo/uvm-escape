# AUDIT_01: independent examination of the PATTGEN replay engine

Date: 2026-11-23. Examiner: independent. Subject: `harness/replay_pattgen/` (`replay.py`,
`common/`, `master/`, `eg/`, `gen/`, `patches/`, `validation/`, `SAMPLING.md`, `README.md`) and
its use of `rtl_harness/pattgen/`. Companion audit of the checker ports:
`checker_models/pattgen/AUDIT_01.md` (scenario table, differential test, Q1 to Q13). Nothing
under `spec_pattgen/` was read. No audited file was modified; `validate.py` was run with its
output directory redirected to `build/audit_pattgen/valout/`. Scratch: `build/audit_pattgen/`.

## 1. Scope and method

1. Source integrity from the Verilator file list of each build.
2. The monitor patch: argument from the original source, and seven directed traces.
3. Each stub against the base classes in `third_party/opentitan/hw/dv/sv` (read only).
4. Action order and timing against `pattgen_base_vseq.sv` of each version.
5. Reproduction of the validation; assessment of the author's observations without an oracle.

Disclosure: one `git grep` on the tree objects of `third_party/opentitan` was run. The clone is
blobless (`partialclonefilter = blob:none`), so the command fetched blobs into the object store
before it was stopped. `HEAD` (d19cc6e4) and the working tree are unchanged
(`git diff --quiet HEAD -- hw/dv/sv`: 0).

## 2. Source integrity

| Check | Result |
|---|---|
| Checker and agent files read by the build (`Vreplay_tb__ver.d`) | 13 files per version, each read from `artifacts/opentitan_pattgen/<version>/` by path; no copy exists. |
| `pattgen_monitor.sv` | One file read: `build/pattgen_replay_<version>/patched/pattgen_monitor.sv`; `diff` against the artifact: one line changed, two added (Section 3). |
| Earlgrey base classes (`third_party/opentitan_eg_pattgen/`) | 53 files, each byte-identical to `git show 5f6c2406:<path>`. |
| Master base classes | Read from the checkout at d19cc6e4; `top_pkg.sv` copy identical to `HEAD`. |
| `pattgen_env_pkg.sv` replicas | Master: three `include` lines removed, nothing else. Earlgrey: the same three lines removed, `LIST_OF_ALERTS[]` given the size `NUM_ALERTS`, and the typedef `channel_status_e` moved up by eight lines (not mentioned in the README; no effect). |
| Not compiled | `pattgen_env.sv`, `pattgen_virtual_sequencer.sv`, all sequences, `dv/tb.sv`, the RTL. |

## 3. The monitor patch

### 3.1 Argument from the original source

Original (`M`:122-143): `get_pattgen_bit(uint channel, output bit bit_o)`; inside
`while (!stop_thread)` a `fork ... join_any` races thread 1
(`get_pcl_edge; bit_o = cfg.vif.pda_tx[channel]; stop_thread = 1;`) against thread 2
(`@(cfg.polarity[channel])`), followed by `disable fork`.

| Interleaving the original admits | Original | Patched | Same |
|---|---|---|---|
| Edge, no polarity event | Thread 1 resumes, reads `pda_tx`, sets `stop_thread`; loop ends; `bit_o` is copied out at return. | Reads into `bit_v`; `bit_o = bit_v` after the loop, in the same time step, before return. | yes |
| Polarity event, no edge | Thread 2 ends; thread 1 is killed while waiting; no assignment; loop repeats with the new polarity. | Identical; `bit_v`, like `bit_o`, is not written. | yes |
| Edge and polarity event in one time step, thread 1 first | The three statements of thread 1 contain no timing control and run to completion; `stop_thread` = 1. | Identical. | yes |
| The same, thread 2 first | Thread 1 is killed before it resumes; the bit of this edge is lost; the next call waits for the next edge. | Identical. | yes |
| The caller is killed (`disable fork` at `M`:84 on reset or after `error_channel_process`) | The task never returns; no copy-out. | The task never reaches `bit_o = bit_v`; no copy-out. | yes |
| Two consecutive calls | `bit_o` is a new automatic variable per call, default 0; it is assigned before every exit of the loop. | The same holds for `bit_v`. | yes |

1. The patch adds no timing control and does not move the read of `pda_tx`: it is the same
   statement, in the same process, directly after `get_pcl_edge` returns.
2. The race named in the README (`pda_tx` changing in the time step of the `pcl_tx` edge) is a
   race of the original between the continuous assignment of `tb.sv`:62 and the resumption of
   the process waiting on `pcl_tx`. The patch does not touch it.

**Status: behaviour-preserving in every interleaving the original admits.**

### 3.2 Directed traces

`build/audit_pattgen/patch.py`; `len=3 reps=0`, done read on line 14, 18 lines. Each trace was
replayed with both textual orders of the two pin-flop assignments (`--drv-pda-first`). Both
versions and both orders gave the same items.

| Trace | Stress | Required by the unpatched source | Replay item, verdict |
|---|---|---|---|
| P1 polarity 0 | pcl toggles on every line 3..10; pda changes exactly on the rise lines | bits `pda` at the rises: 1010 (line *i*), 0101 if the pre-edge value were read | 1010, ACCEPT |
| P2 polarity 1 | pda changes exactly on the fall lines 4, 6, 8, 10; values at the rises are the complement | 1010; 0101 would show sampling on the wrong edge | 1010, ACCEPT |
| P3 polarity 0 | rise on line 0 (pda = 1), then rises on 3, 5, 7 | the monitor waits since reset release (`M`:26): four bits 1011 | 1011, ACCEPT |
| P4 polarity 1 | pcl = 1 on line 0, fall on line 1 with pda changing on that line, falls on 3, 5, 7 | 1010; the rise on line 0 is not a sampling edge because the configuration precedes line 0 | 1010, ACCEPT |
| P5 polarity 1 | polarity set on line 2 (thread 2 wins, wait restarts); rise on line 3; falls on 4, 6, 8, 10 | 1010 from the falls; no bit from the rise, none lost, none doubled | 1010, ACCEPT |
| P6' polarity 0 | configuration on line 3, the line of the first rise; enable from line 6 | the edge is processed with `cfg.length` = 0 (the action follows the edge): one-bit item 1 | 1, REJECT (`:260 / :207`) |
| P7 polarity 0 | pda is 1 only on the rise lines (one line wide) | 1111 | 1111, ACCEPT |

All seven agree with the prediction. P3 also shows that the ports and the replay differ on a
line-0 edge (ports audit, D1).

### 3.3 Limit

The value read when `pda` changes on the edge line is decided by the simulator. The 16 runs of
`SAMPLING.md` and the 16 runs of P1, P2, P4, P7 give line *i* under Verilator 5.050. For an
event-driven simulator the same answer is expected when both pins are flops updated in one NBA
region (the assignment to `pda_tx` is scheduled before the waiting process is woken); this is a
HYPOTHESIS. Traces with a pda change on a sampling line stay race-dependent, as `SAMPLING.md`
Section 5 states.

## 4. Stubs

| Stub | Difference from the real bench | Can it create or mask a mismatch? |
|---|---|---|
| `cip_base_pkg` (scoreboard part) | Same call sequence as `cip_base_scoreboard.sv`:181-224 for a legal access with `en_scb` = 1: `process_tl_access(AddrChannel)`, master `do_read_check`, `process_tl_access(DataChannel)`. Absent: `predict_tl_err`, integrity, memory, alert checks. A and D items in one time step. | No for the pattern check. `do_read_check` is vacuous: 0 occurrences of `has_prediction` in the generated RAL, default 0 (`dv_base_reg_field.sv`:40). The absent checks are not pin-level. The pattern scoreboard acts on a write only in the A phase and on a read only in the D phase. |
| `cip_base_pkg` (env cfg, cov) | `en_scb` from the real `dv_base_env_cfg`; coverage objects are no-ops with `en_cov` = 0. | No. |
| `tl_agent_pkg` | Item with the six members read; `is_write()` body as original. | No. |
| `csr_utils_pkg` | Three bookkeeping functions. | No: no register sequence runs. |
| `clk_rst_if` | Passive; `rst_n` starts at 0, not X; `wait_clks` only. | No for a single reset. The X to 0 transition of the real bench (earlgrey `DV_SPINWAIT_EXIT` restart, `monitor_reset` else-branch) is not exercised. `wait_clks(1)` is used only for `intr_exp`, which is never compared. |
| `pattgen_env_pkg` replica | Section 2. | No: neither checker class refers to the removed files. |
| `replay_env` | Same `create`, `config_db::set`, `connect`; one extra subscriber on `item_port[0]`. | No. |
| `dv_lib_pkg` (reduced) | Real `dv_base_scoreboard` (with `monitor_reset`, `pre_abort`), `dv_base_env_cfg`, `dv_base_env_cov`. | No. |
| Sequences (`do_actions`) | Section 5. | Yes, through the placement of the agent-cfg update (5.1) and through orders the sequences cannot produce. |
| End of test | `check_phase` called directly, then `$finish`; the run phase is never left. | The two end-of-test macros execute as in the real flow. The monitor's `phase_ready_to_end` watchdog and any test timeout are absent. |

`uvm_fatal`: no trace can reach one (`M`:125 has a constant in range; the CSR-address fatals
need an address outside the RAL). By reading: the default action exits through `die()`;
`dv_base_scoreboard::pre_abort` (compiled verbatim) runs `check_phase`; the `final` block prints
REJECT because `n_chk_err > 0` is tested before `!finished`. Terminal, as in the real bench. Not
executed.

Verified by execution (`misc.py` (a), both versions): "reset occurred" at time 0, "out of reset"
once at the release, both channel threads of the monitor start at the release, one "item
match!".

## 5. Actions against the real sequences

| Action | Real sequence | Replay | Finding |
|---|---|---|---|
| Register writes of the set-up | `csr_update(size)`, `csr_wr(prediv)`, `csr_wr(data)` twice, `csr_update(ctrl)`; `csr_update` omits a write equal to the mirror | always issued, same order | Same scoreboard state (the predicted values are equal). |
| Agent-cfg update | master after the CTRL write has returned, earlgrey before it | same textual order, all in one time step | 5.1 |
| EN | CTRL write, scoreboard at the A phase, core one cycle later | first line with `enable` = 1 | Consistent with a lead of 0 (reading). |
| RD1 | scoreboard at the D phase; then `channel_done = 2'b01` | same time step, read first | Order is immaterial: the compare waits for both operands (S15, timing grid). |
| CLR, DIS | `short_delay`, W1C write, CTRL write | at the falls of `intr_done` and `enable` | Consistent. |
| CD0 | last statement of `stop_pattgen_channels`, after the DIS response | one line after DIS | Lower bound of the real delay; a later CD0 only helps publication. |
| `cfg.chk_prediv`, `cfg.div` | not set by any block-level sequence | only with `--chk-prediv` | Section 7.3. |
| `cfg.error_injected` | `pattgen_error_vseq` | never | Out of scope, stated in the README. |

### 5.1 R1. Placement of the agent-cfg update relative to the pins. Severity: major for inactive-level traces, none otherwise

1. `do_actions` executes the CTRL configuration write and `update_pattgen_agent_cfg` in one time
   step. `tl_write` consumes no time, so the `ifdef REPLAY_EG` order has no observable effect.
   README 4.1 ("the testbench follows each") describes a distinction that the engine cannot show.
2. `replay.py` places CFG before line 0 by default. In an RTL trace the CTRL configuration write
   has its handshake in cycle 10 and the pin responds on line 13 (`pattgen_chan.sv`:61, 76-77).
3. Real order by reading. Earlgrey: update before the write, hence before the pin edge. Master:
   update after `csr_update` returns, that is at the D handshake, line 12 at the earliest;
   `d_ready` is delayed by 0 to 10 cycles (`tl_agent_cfg.sv`:58-59). Delay 0: before the pin
   edge. Delay 1: same time step (race). Delay 2 or more: after the pin edge.
4. Executed, RTL traces of both versions (`misc.py` (c)):

   | Trace | CFG before line 0 or on line 12 | CFG on line 13 or 14 |
   |---|---|---|
   | `x23` (`polarity=0 inact_pcl=1`) | REJECT, item 01001100 (shifted) | REJECT, item 0 (one bit) |
   | `x26` (`polarity=1 inact_pcl=1`) | ACCEPT, item 11011 | REJECT, item 0 (one bit, sampled with the default polarity 0) |
   | one-bit patterns with `inact_pcl=1` | ACCEPT | ACCEPT (coincidence of one bit) |

5. Consequence: README 6.2 item 5 ("`x26` ... accepted") holds for the earlgrey order and for
   master only with a zero response delay. For master with a delay of 2 or more the original
   checker rejects `x26` as well, and the mechanism of `x23` is the one-bit item, not the shift.
   HYPOTHESIS for the real bench (the delay is derived by reading); the two replay outcomes are
   verified.
6. Traces with inactive levels 0 have no pin event between the set-up and the enable; their
   verdicts do not depend on the placement (timing grid, 180 of 180).

### 5.2 Other points

| ID | Point | Severity |
|---|---|---|
| R2 | A CFG placed after EN contains a CTRL write with enable 0 and drops the expectation. The engine warns; such a run must not be reported as a checker verdict. | minor |
| R3 | `n_ignored` is fixed at 0 and the docstring says the scoreboard "has no ignore path". It has one (`S`:158-164, 283-284); S10 exercises it (`n_items` = 1, `n_compared` = 0). | minor (documentation, missing counter) |
| R4 | `pcl[-1]` = 0 is an assumption about the pin under reset. Correct for the RTL; the trace format does not carry it. `idle_before_pcl` rejections for polarity 0 exist only through the rise on line 0. | note |
| R5 | One channel, one EN per trace, no reset, no error injection: FIDELITY Q10, Q12, Q13 cannot be answered with this engine. | scope |

## 6. Reproduction

| Check | Command | Result |
|---|---|---|
| Validation, master and earlgrey | `validate.py` (full; it has no count option), output directory redirected | 964 output lines identical to `validation/RESULTS.txt` after removal of object ids; the 11 differing lines are the file header. Per version: RTL 25 ACCEPT, 1 REJECT (`x23`); with `--chk-prediv` 25 / 1; 645 sampling edges, 0 with a pda change; 165 accepted perturbations. |
| `check_sv2v.py --n 40 --seed 99` | master, eg | 40 of 40 configurations identical on all four columns; duration formula holds in 33 of 33 completed runs; exit 0 |
| Replay against the examiner's reference rules | 320 random traces per version, 28 directed rows, 7 patch traces | verdict and `n_compared` equal in all |

## 7. The author's observations as candidate findings (no oracle)

### 7.1 (i) Real-RTL rejection with a non-zero inactive `pcl` level

1. Reproduced: `x23` REJECT in both versions (`pattgen_scoreboard.sv`:260 / :207, item 01001100
   against 10011001); a second instance in the random test (`r0264`, `polarity=0 inact_pcl=1`).
   Mechanism confirmed: the idle-level rise on line 13 is a sampling edge (`M`:172-178, 131-132);
   the monitor has no notion of enable.
2. Extent, corrected by 5.1: with the master update order and a response delay of 2 or more the
   rise is taken with `cfg.length` = 0 and `cfg.polarity` = 0, so configurations with
   `polarity=1 inact_pcl=1` are rejected too.
3. The upstream claim is verified in the sequences. Non-zero inactive levels require
   `inactive_level_en` (`pattgen_base_vseq.sv` master :24, 422; earlgrey :19, 347); otherwise
   `inactive_level_disabled_c` forces both to 0 (`pattgen_channel_cfg.sv`:22-25). Only
   `pattgen_inactive_level_vseq::pre_start` sets it (:12), and the next statement is
   `cfg.en_scb = 1'b0` with `TODO(#23219)` (:13), before `super.pre_start()`, which copies it to
   `cfg.m_pattgen_agent_cfg.en_monitor` (master :121, earlgrey :63). Effect: the monitor blocks
   at `M`:47 and `cip_base_scoreboard` returns before `process_tl_access`. Exactly one test per
   version uses that sequence: `pattgen_inactive_level` (`dv/pattgen_sim_cfg.hjson`:76-77). The
   stress sequence lists four other sequences and not this one. The feature is therefore
   unchecked in both versions.
4. Status: confirmed candidate false alarm of the checker classes, off-regression. Related, by
   inspection only: master `update_ctrl_for_channel` fetches the pda field under the name
   `inactive_level_pcl_ch%0d`, so the test never writes `INACTIVE_LEVEL_PDA` (FIDELITY H15
   confirmed in the source).

### 7.2 (ii) Perturbation classes accepted with `n_compared` = 1

Three fresh configurations (`prediv=2 len=5 reps=1 data=0x2d polarity=0`;
`prediv=0 len=11 reps=0 data=0xa5c polarity=1`; `prediv=4 len=1 reps=2 data=0x1 polarity=1`),
both versions, identical results (`misc.py` (d)); 96 further accepted instances per version in the random test (all with `n_compared` = 1).

| Class | Fresh traces accepted, `n_items` = `n_compared` = 1 | Responsible original lines |
|---|---|---|
| off-edge pda glitch | 3 of 3 | `M`:131-132: `pda_tx` is read once, at the edge |
| stretched pcl period | 3 of 3; with `--chk-prediv` 3 of 3 REJECT (`pattgen_monitor.sv`:167 of the patched file, :165 original) | `M`:153 `wait(cfg.chk_prediv)`; no block-level assignment |
| extra bit | 3 of 3 | `M`:65-68: after `cfg.length` bits the monitor waits for `channel_done` |
| idle pda after done, before enable | 3 of 3 each | no reference to the inactive level in `M`, `S`; `pattgen_channel_cfg.sv`:21-25 |
| idle pcl after done | 3 of 3 | `M`:68; the changed level creates no later sampling edge |
| idle pcl before enable | 2 of 3 (polarity 1); the polarity-0 trace is rejected through the rise on line 0 | `M`:173-177 |

Status: each class confirmed as a candidate escape of the replayed classes on synthetic traces.
Whether a class is a specification violation is for the oracle. Further accepted classes found
by this audit: done never read (S09), done read after the disable (S10b), both with 0 compares.

### 7.3 (iii) "No sequence in either version sets `cfg.chk_prediv`"

1. True for the block-level PATTGEN DV of both versions: under `artifacts/opentitan_pattgen/`
   the only occurrences are the declaration (`pattgen_agent_cfg.sv`:18, 22) and the monitor
   (:153, 165).
2. False as written in README 4.1 item 1 for earlgrey: at 5f6c2406 the chip-level sequence
   `hw/top_earlgrey/dv/env/seq_lib/chip_sw_patt_ios_vseq.sv` sets `cfg.m_pattgen_agent_cfg.div[i]`
   (:61) and `chk_prediv = chan_en` (:113). The file is absent from the sparse working tree, so
   the README's `grep` could not find it. At d19cc6e4 no file of that name exists in the tree
   (`git ls-tree`); a content search of the whole master tree was not completed.
3. Required wording: "no block-level PATTGEN sequence sets `cfg.chk_prediv`; the earlgrey
   chip-level test `chip_sw_patt_ios` does". The period check is inactive in the block-level
   regression, which is the bench this engine replays.

## 8. Verdict

**Deliverable B (replay engine): fit with listed corrections.**

| # | Correction |
|---|---|
| 1 | R1: for a trace with a pin event between the set-up and the enable, place CFG relative to that event per version (earlgrey before; master both placements, reported separately). Correct README 4.1 and 6.2 item 5. |
| 2 | 7.3: reword the `chk_prediv` claim. |
| 3 | R3: report the dropped-expectation count or correct the docstring. |
| 4 | R2: mark runs with an order warning as not being checker verdicts. |
| 5 | Record in the README: `rst_n` starts at 0; `pcl[-1]` = 0 is an assumption; the typedef move in the earlgrey package replica. |

The monitor patch is behaviour-preserving. On regression-range traces (inactive levels 0) no
defect was found: the engine's verdict, `n_compared` and items equal the examiner's independent
reading of the original source on every trace run.
