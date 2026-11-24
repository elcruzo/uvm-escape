# CSRNG replay engine: independent audit 01

Date: 2026-11-24. Subject: `harness/replay_csrng/` (`README.md`, `SETTLED.md`, `replay.py`,
`batch.py`, `ctrace.py`, `tracegen.py`, `validate.py`, `validation/`, `patches/`) with
`rtl_harness/csrng/`. Slice: scenario v1 of `harness/csrng/SCENARIO.md`, both versions. Access:
checker side; `spec_csrng/` was not read. No audited file was edited; the reduced validation was
run with its write sites redirected to `build/audit_csrng/zq_valdir/`. Scratch:
`build/audit_csrng/` (`zq_*`, `rd_a1/`, `zq_x/`, `zq_p2/`). Companion report:
`checker_models/csrng/AUDIT_01.md` (port; scenario table, differentials, tag abstraction, process
order). Tools: Verilator 5.050, the cached engine binaries `build/csrng_replay_{master,eg}/`.

Evidence labels: **executed**, **inspected**, **derived** (IEEE 1800 argument, no second simulator).
`M` = `artifacts/opentitan_csrng/master/`, `E` = `.../earlgrey_1.0.0/`.

## 1. Verdict

**Fit with listed corrections** as the reference for the checker port and as an executor of the
original classes on canonical traces of scenario v1.

| # | Correction | Section |
|---|---|---|
| R1 | `ctrace.monitor_twin` reads a 4-bit `acmd` (`ctrace.py:331`); the original monitor casts to the 3-bit `acmd_e`. A header nibble 0xB with `glen` > 0 yields a false `INVALID`. Mask with 7. | 4.3 |
| R2 | The `race` flag does not cover an acknowledgement on the line of the `glen`-th rising edge of `genbits_valid` (SETTLED M11); the verdict there depends on the simulator's process order. Add it; amend `README` Section 10 item 8. | 5.3 |
| R3 | `README` Section 3.2 item 6 ("the unpatched behaviour itself cannot be executed for comparison") is superseded: Section 3.3.3 of this audit executes the unpatched text. Record the result and the miniature. | 3.3 |
| R4 | `SETTLED` Section 6.1 hypothesis (the hazard is tied to a parameterised virtual-interface specialisation) is too narrow: the same loss of a sampled clocking-block input occurs with an unparameterised interface whose input is read only inside an interface task called through a virtual interface. The containment (static readers plus liveness) covers it; the description is to be widened. | 4.3 |
| R5 | An `ACCEPT` with `seq_pending` set, with `n_ignored` > 0, or with a Generate open at the end is not an acceptance of the real bench when the test cannot complete (test timeout 200 ms; seed wait 1 s). Report it as a separate verdict value, not as `ACCEPT` plus a side key. | 6.2 |
| R6 | `--concretise` cannot produce data that equals the scoreboard's prediction where the scoreboard's history differs from the reference history; such tags become junk words. State this limit in `README` Section 6.2 (it hides disagreement D1 of the port audit from every tag-level differential). | 5.2 |
| R7 | `validate.py` takes the mutant list from the current content of `rtl_harness/csrng/mutants/`; that directory now holds mutants (`e08_*`) that `README` Section 9.5 does not list. Pin the list. | 7 |
| R8 | The per-run liveness check compares the number of `csrng_monitor` items with the twin, not their lines, statuses and word counts. Compare the full tuples per run. | 4.3 |

No patch was found to alter behaviour within the slice. No verdict of the engine was found to
contradict a prediction made from the original source (port audit Section 3, 32 traces per version).

## 2. Scope of what was examined

| Task | Method | Section |
|---|---|---|
| Patches P1 to P4 | diff read against the artifact; mechanical check; miniature bench executing the unpatched and the patched interface task; directed traces | 3 |
| Stubs, liveness, DPI, start-up | inspection; directed traces; independent AES-256 CTR_DRBG | 4 |
| Settled questions | re-derivation from source; directed traces | 5 |
| Unfiltered observations | 3 fresh RTL traces per version, 18 perturbation classes; 6 out-of-grammar RTL streams | 6 |
| Reproduction | reduced `validate.py`; RTL traces | 7 |

## 3. Patches (task 1)

### 3.1 Summary

| Patch | Verdict | Basis |
|---|---|---|
| P1 type spelling, `push_pull_agent` | **behaviour-preserving** | inspected and checked mechanically |
| P2 fork-free `wait_cmd_ack_or_rst_n` | **behaviour-preserving while `rst_n` = 1** (the slice); not with a reset | derived; executed against the unpatched text |
| P3 scoreboard `disabled` output | **behaviour-preserving** | inspected; both return values executed |
| P4 (`master`) fifo `get` through a local | **behaviour-preserving** | inspected; executed by every `master` item |
| P5 package shell (`csrng_env_pkg.sv`) | no checker statement changed | inspected |

### 3.2 P1

| Check | Result |
|---|---|
| Lines removed / added per version (`patches/push_pull_agent.<v>.patch`) | 61 / 61 |
| Occurrences of `#(HostDataWidth, DeviceDataWidth)` in the removed lines | 61 (one per line) |
| Removed lines with that string replaced by `#(HostDataWidth)`, compared byte for byte with the added lines (`cmp`) | identical, both versions |
| Declarations of `DeviceDataWidth` in the unchanged class and interface headers | default `HostDataWidth` in every one (`push_pull_agent.sv:7`, `_agent_cfg.sv:6`, `_monitor.sv:6`, `_item.sv:6`, `_sequencer.sv:6`, `_agent_cov.sv:27`, `_driver_lib.sv:18,80,102,142,188,229`, `push_pull_if.sv:8`) |
| Uses of `DeviceDataWidth` in `csrng_agent/` and `dv/` of both versions (`grep`) | none: every CSRNG specialisation leaves the default |
| Widths that depend on the parameter (`d_data`, `d_user_data_q`) | declarations unchanged; with the default the two spellings denote the same specialisation (IEEE 1800-2017 8.25) |

Nothing other than a type name changes: no width, default, statement or timing control. 61 lines is
the number of places at which the package names its own classes.

### 3.3 P2

#### 3.3.1 Reading of the original

`wait_cmd_ack_or_rst_n` (`M if`:73-85, `E if`:73-82): return at once if `rst_n !== 1`; otherwise
`fork wait_cmd_ack(); do @(clk); while (rst_n === 1'b1); join_any; disable fork;` (`master` inside
an isolating `fork begin ... end join`). With `rst_n` constant 1 the second branch never ends. The
task returns in the time step of the first `mon_cb` event after the call at which the sampled
acknowledgement is 1. The replacement `do @(mon_cb); while (!mon_cb.cmd_rsp.csrng_rsp_ack && rst_n
=== 1'b1);` has the same first statement, the same wake-up event and, for `rst_n` = 1, the same
exit condition. Neither form has an output or a side effect.

#### 3.3.2 Is "an acknowledgement on the last-word line is missed" original behaviour?

**Yes; it is not an artefact of the patch.**

| Basis | Content |
|---|---|
| Derived | The task is called in the time step in which the command-bus monitor, woken by `cmd_push_if.mon_cb`, delivers the last word (`M mon`:63, :84). The clocking events of that edge have fired (IEEE 1800-2017 14.13); `do @(mon_cb)` waits for the next one. The original `wait_cmd_ack` (`M if`:68-71) has the same `do`-`while` form |
| Executed, unpatched text | `build/audit_csrng/zq_p2/zq_d.sv +define+SAME`: the unpatched `wait_cmd_ack_or_rst_n` is started at the edge at which the sampled acknowledgement is 1 (25 ns); it wakes with 0 at 35 to 65 ns and returns at the second acknowledgement (75 ns). The patched task returns at the same time |
| Executed, engine | port audit Section 3 row 16: the item is written at the later acknowledgement with one word, both versions |

The classes `ack_duplicated`, `ack_widened`, `sts_wrong_at_ack`, `cmd_without_ack` and
`ack_missing_last` do not depend on this point (they follow from `M mon`:84-99, Section 6.1). The
rows M10 and M13 of `SETTLED` do, and stand.

#### 3.3.3 Execution of the unpatched text (new evidence)

Miniature without UVM (`build/audit_csrng/zq_p2/zq_p7.sv`): an interface with the **verbatim**
`wait_cmd_ack`, the `master` and the `earlgrey_1.0.0` body of `wait_cmd_ack_or_rst_n` and the
patched body; a class that reproduces `collect_valid_trans` (fifo `get`, inner `fork` of the word
loop and the task, `join_any`, status sample, outer `fork ... join_any; disable fork` of
`DV_SPINWAIT_EXIT`); a second clocking block that delivers the "last word"; pseudo-random
acknowledgement, `genbits_valid` and status on every cycle; `glen` 0 to 3. Each variant runs in its
own process on identical stimulus; every item event (time, words, status) is printed as it occurs.
Comparison: `zq_cmp.py`.

| Stimulus | Runs | Unpatched `master` text: completed / events identical to the patch / mismatching events | Unpatched `earlgrey_1.0.0` text | Patched |
|---|---|---|---|---|
| One command per run (ack in the same cycle, one later, many later, before and after the words) | 400 | 400 / 400 / 0 | 400 / 400 / 0 | 400 complete |
| Two commands on consecutive lines (back to back; queued behind an open Generate) | 400 | 373 / 800 events, 0 mismatches | 385 / 800, 0 | 400 complete |
| Two commands six lines apart | 400 | 390 / 800, 0 | 398 / 800, 0 | 400 complete |
| Free-running, 300 cycles, commands at random | 300 | 7 / 3,087 events before the crash, 0 mismatches | 6 / 3,081, 0 | 300 complete |

Findings:

1. Wherever the unpatched text runs, it produces the same event at the same time with the same
   word count and status as the patch: 0 mismatches in 10,168 compared events. The interleavings
   asked for (same cycle, one cycle later, many cycles later, back-to-back, acknowledgement while
   words are pending) are all in the first three rows.
2. The unpatched text ends in signal 11 in 98 % of the free-running runs, also without UVM. The
   necessity of P2 is confirmed independently of the engine.
3. Limit: one simulator. The equivalence on another simulator rests on Section 3.3.1.

#### 3.3.4 With a reset

Not equivalent (the original returns at any edge of `clk` with `rst_n !== 1`; the patch at a rising
edge, and only if the acknowledgement or the reset is sampled). Out of the slice; `README` says so.

### 3.4 P3

| Check | Result |
|---|---|
| Diff | a local `bit disabled_v` written inside the fork; `disabled = disabled_v` after the macro; `disabled = 0` on entry kept |
| Semantics | an `output` is copied out at return (IEEE 1800-2017 13.5.1); the local is automatic, initial 0, written by the same statement; the copy executes in the time step of the `join_any`, before the return. No caller reads `disabled` before the return (`M scb`:657-658) |
| Return value 0 | `PATCH scb_seed_after_item`, `scb_seed_same_step` in the reduced validation: AGREE with the source reading, both versions |
| Return value 1 | auditor's trace (`zq_more.py`, `ctrl` write moved after a seeded Instantiate): "Aborting wait for entropy due to CSRNG disable during INS of app 0" (`master`), "Stopping to wait for entropy due to disable - Instantiate of app 0" (`earlgrey_1.0.0`); the Instantiate is skipped (`continue`), the following Generate is processed |

### 3.5 P4

`csrng_cmd_fifo[app].get(cs_item_v); cs_item[app] = cs_item_v;` replaces a `get` into the array
element. The assignment follows the `get` in the same time step with no intervening blocking
statement; `cs_item[app]` is read first at `M scb`:643, after it; no other process writes
`cs_item[app]` (one `process_csrng_cmd_fifo` thread per instance, `M scb`:96-103). Every `master`
replay run of this audit that has an item (hand traces, 992 and 320 differential runs) passes
through the statement, and the
status reports quote the item just received.

## 4. Stubs and the liveness check (task 2)

### 4.1 Trace-supplied `arb_idx`

| Question | Finding | Evidence |
|---|---|---|
| Values | The column is 2 bits. The design register indexes three applications; 3 is not a value an arbiter over three requesters produces. For a seed that serves interface 0 the correct value is 0; the survey found 0 on every line of 68 RTL traces | inspected (`M scb`:610-622, `E scb`:589-611); author's survey (secondhand) |
| Timing | The stub returns the column of line *i* + 1 for a handshake on line *i*. Confirmed for the stub: index 1, 2 or 3 on the seed lines only has no effect; on the following line it has | executed, port audit rows 15a to 15c |
| Real bench timing | derived only (clocking event in the Observed region, backdoor read after the design's nonblocking update). Not executed on a second simulator; flagged `race` when the value changes at that edge | derived |
| Effect of 1 or 2 | The seed is queued for another instance; the thread of instance 0 stays in the seed wait; no later item is compared. Run: `ACCEPT`, 3 items, 1 compare. The hypothesis "a wrong value blinds the scoreboard" is confirmed | executed |
| Effect of 3 | `uvm_fatal` at `M scb`:621 / `E scb`:609 | executed |
| Consequence | In a product machine the column must be the design model's register, not a free input; a free input produces "escapes" that are properties of the stub | |

### 4.2 Backdoor = mirror

| Read | Original statement | Real bench source | Replay | Can they differ |
|---|---|---|---|---|
| `CTRL.ENABLE`, polled every 1 ns | `M scb`:148-152; `E scb`:78-81, :98-101, :113-116 (`csr_spinwait`, `backdoor(1)`) | design register by HDL path | UVM mirror | Yes: the mirror changes in the address phase of a write, the register one cycle later; a write blocked by `REGWEN`, a design fault or an invalid MuBi value would differ. In v1 the value is constant after line 0: not observable |
| `FIPS_FORCE`, `CTRL.FIPS_FORCE_ENABLE`, `RESEED_INTERVAL` | `M scb`:513-515, :536-538, :569 (`gmv`) | UVM mirror | UVM mirror (real `dv_base_reg`) | No: mirror in both |
| `cmd_arb_idx_q` | `M scb`:617 (`uvm_hdl_read`) | design register | trace column | Section 4.1 |

Only the enable poll is answered differently from the real bench.

### 4.3 Liveness

| Question | Finding | Evidence |
|---|---|---|
| Starved build | Not rebuilt in this audit (one engine build is 2 to 9 minutes; the author's `BARE` and `NOSTATIC` results, 20 of 20 `INVALID` and 20 of 20 live, are recorded in `PATCH_EXPERIMENTS_<v>.txt` and were read). Instead the hazard was reproduced independently: in the miniature of Section 3.3.3 built **without** live static readers, 196 of 400 single-command runs lose the acknowledgement on two of three interface instances (the item is written only at the last word). The generated code has one update `mon_cb__DOT__ack = __Vsampled_TOP__zq_tb__DOT__i2__ack` for the interface type. A plain `wait_cmd_ack()` without any fork fails the same way; a live static reader of each instance's `mon_cb` inputs removes the failure (400 of 400) | executed (`zq_p2.sv`, `zq_p3.sv`, `zq_p4.sv`, `zq_p7.sv`) |
| Consequence | The hazard is not specific to the command-bus `push_pull_if` or to parameterised specialisations (correction R4): it can affect `csrng_if.mon_cb.cmd_rsp`. The engine has static readers for it and compares `acks_sampled`, `genbits_valid_rises` and the status hash per run | inspected (`liveness` JSON of a run) |
| Does the check catch every starvation | Observation A reads the same sampled variables as the monitors and is compared with the trace, so a wrong sampled value is caught. A monitor that receives correct samples but is not woken on `@(posedge mon_cb.cmd_rsp.genbits_valid)` is caught only through the item **count** of `csrng_monitor`; an item with the right line and too few words has the right count. In practice the comparison then fails in the scoreboard (REJECT, not a false ACCEPT), but the check should compare line, status and word count per run (correction R8) | inspected |
| The two `INVALID` `master` runs with header nibble 0xB | **False `INVALID`.** `acmd_e` is `logic [2:0]` (`M/rtl/csrng_pkg.sv:79-86`, `E/rtl/csrng_pkg.sv:47-56`); the monitor's cast (`M mon`:66) makes 0xB a Generate; `monitor_twin` uses `w & 0xF` (`ctrace.py:331`) and prescribes a non-Generate item. Reproduced: `acmdB_glen2_open` (Instantiate; header 0xB with `glen` 2; no word, no ack) gives "csrng_monitor wrote 1 items; the original source prescribes 2" in both versions. Two further `INVALID` runs with the same signature (fewer items than the twin prescribes) occurred in the differentials (`earlgrey_1.0.0`, random traces); they were not examined individually. With one word delivered the counts coincide and the run is valid | executed (`zq_more.py`) |
| Direction | The defect withholds a verdict; it cannot turn a starved run into `ACCEPT` | |

### 4.4 The reference model

| Check | Result |
|---|---|
| Build command (`build/csrng_replay_master/build.log` line 1) | compiles `aes_model_dpi.c`, `aes.c`, `crypto.c` from `third_party/opentitan_master_csrng/hw/ip/aes/`, `aes_model_dpi_pkg.sv` from the same tree; links `-lcrypto`; no stub of the model |
| Provenance | The files are produced by `fetch_base.sh` with `git show` at the pinned commit. They are not under `artifacts/` and not in the `third_party/opentitan` working tree, so they could not be compared with a checked-out copy in this audit (no git command was run). Residual: provenance rests on `fetch_base.sh` |
| Reference vector | `replay.model_blocks`: `ctr_drbg_instantiate(seed, 0)`, `ctr_drbg_generate(glen 2)` with the engine's model mode, against an independent AES-256 CTR_DRBG (update and generate written for this audit, block cipher `openssl enc -aes-256-ecb`): both blocks equal, both versions (block 0 = `c694415591e6466d0a8d8cb627c4a040`) |
| Real RTL | 6 fresh RTL traces replay with every word accepted (Section 7) |

The linked model is the AES model; the scoreboard's CTR_DRBG on top of it is the original text.

### 4.5 Start-up

| Item | Finding |
|---|---|
| Reset | `replay_tb.sv:73,81,84`: `rst_n` 1 at time 0, 0 at 1 ns, 1 after the fourth rising edge: a falling edge after the start of the run phase, as `apply_reset` produces. The scoreboard's reset handling message appears once before line 0 (inspected in a verbose run by the author; not re-run here) |
| `csr_update` skipping | `n_skipped_writes` = 1 in every JSON of this audit; `CTRL` is written (reset value differs), `INT_STATE_READ_ENABLE` is skipped |
| Initial expectation | status 0, model uninstantiated: port audit rows 12a, 12b |
| Not verified here | the equivalence of the stubbed `tl_agent` access sequence (address and data item in one time step) with the real bus timing; irrelevant after line 0 in v1 |

## 5. Settled questions (task 3)

### 5.1 Re-derivation

The item-formation rules were written from `csrng_monitor.sv`, `csrng_if.sv` and
`csrng_agent.sv`/`csrng_env.sv` before `SETTLED.md` was compared (port audit Section 2.1, rules
I1 to I8).

| Reported | Re-derived | Agreement |
|---|---|---|
| Non-Generate item on the last-word line with that line's status | I4, I5 | yes |
| Generate item at the `glen`-th rising edge of the sampled `genbits_valid` | I3, I5 | yes |
| Never at the acknowledgement, except for an open, incomplete Generate | I3, I8 | yes |
| Acknowledgement on the last-word line missed | I6 | yes |
| No component observes a genbits handshake | `csrng_monitor` reads `mon_cb.cmd_rsp.genbits_valid`, `_bus`, `_fips` only (`M mon`:79-81); `csrng_agent.sv:72` connects only the command-bus `push_pull_monitor`; `csrng_env.sv:71-74` connects the entropy monitor and `csrng_monitor`; the genbits `push_pull_monitor` has no subscriber | yes |
| `genbits_fips` is outside the L2 data-stability assertion | `M if`:49-50: only `genbits_bus` is assigned to `genbits_push_if.h_data` in host mode | yes |

### 5.2 Experiments

| Rule | Trace (port audit Section 3) | Observed items (line, `acmd`, status, words) |
|---|---|---|
| M1 | rows 1, 8, 20 | on the last-word line |
| M8 | rows 2, 5 | on the line of the last rising edge |
| M9 | rows 7, 22, 23 | at the acknowledgement with the words so far (0 or 1) |
| M10 | row 16 | first acknowledgement missed |
| M13 | row 21 | Update item on its line; Generate closed by the Update's acknowledgement |
| Surplus word, late data change | row 6; Section 6.1 | not read |
| Status lag | rows 10, 11 | status on the acknowledgement line only is not seen; a held status is seen at the next item |

Limit of `--concretise` (correction R6): a tag is realised only against the reference history. A
word equal to the scoreboard's own prediction after a seed that the reference does not attribute
to the command is accepted by the engine (port audit Section 5.2, `ACCEPT`, 4 compares) and cannot
be written as a tag.

### 5.3 Process order

`README` Section 10 item 8 and the `race` flag cover the seed cases. Not covered: acknowledgement
and `glen`-th rising edge on one line (M11). The word branch and the acknowledgement branch of
`M mon`:76-85 are both runnable in that time step; IEEE 1800-2017 4.7 does not order them; the
item carries `glen` or `glen` - 1 words accordingly, and the verdict is ACCEPT or a data mismatch
(port audit Section 6.2; derived). `PATCH if_ack_and_last_rise_same_line` and
`SETTLE V5_ack_with_last_rise` show the Verilator order only.

## 6. Unfiltered observations (task 9)

### 6.1 Perturbation classes on fresh RTL traces

Three RTL scenarios per version written for this audit (`build/audit_csrng/zq_rtl.py`; traces
`zq_rtl_<v>_*.txt`; deterministic and seeded Instantiate, `glen` 1 to 3, Reseed, Update, zero and
non-zero additional data), simulated with `rtl_harness/csrng/run_rtl.py`, perturbed with
`tracegen.PERTURB`. The oracle was not consulted.

| Class | `master` | `eg` | Original lines responsible |
|---|---|---|---|
| Surplus word (copy; other data) | 3 / 3 ACCEPT each | 3 / 3 | the word loop ends at `glen` (`M mon`:78-82, `E mon`:83-87); the comparison loop runs to `glen` (`M scb`:677, `E scb`:659) |
| Last acknowledgement missing | 3 / 3 ACCEPT | 3 / 3 | the acknowledgement wait is killed once the item is written (`M mon`:84-85, :96-99); no end-of-test check (`M scb`:440-443, `E scb`:429-432). Real bench: test timeout (Section 6.2) |
| Middle acknowledgement missing, stream continues | 3 / 3 ACCEPT | 3 / 3 | same; not producible by the sequence, which waits for the acknowledgement (`scn_oob[1]`) |
| Acknowledgement duplicated; widened | 3 / 3 ACCEPT each | 3 / 3 | same lines: no process waits for an acknowledgement after the item |
| Wrong status on the acknowledgement line only | 3 / 3 ACCEPT | 3 / 3 | status is sampled when the item is written (`M mon`:87, `E mon`:91), which precedes the acknowledgement. The sequence's own check (L3) reads that cycle and is not executed here |
| Status changed on an idle line | 3 / 3 ACCEPT | 3 / 3 | same |
| `genbits_bus` changing after the first valid line | 3 / 3 ACCEPT | 3 / 3 | capture at the rising edge only (`M mon`:79-81); L2 data-stability assertion not evaluated under Verilator |
| `genbits_fips` changing after the first valid line | 3 / 3 ACCEPT | 3 / 3 | same; in addition `genbits_fips` is not part of `genbits_push_if.h_data` (`M if`:49-50), so no layer reads it after the first line |
| Controls: bit flip; missing word | 3 / 3 and 2 / 2 REJECT `:678` | REJECT `:660` | |
| Controls: status held; status on a sampled line | 3 / 3 REJECT `:643` each | REJECT `:629` | |
| Controls: data wrong on the first line; FIPS wrong on the first line; FIPS inverted | 3 / 3 REJECT `:678`, `:680`, `:680` | `:660`, `:662`, `:662` | |
| Commands swapped | 2 / 2 REJECT `:678` | 2 / 2 REJECT `:660` | |

Every accepted class of `README` Section 9.3 is confirmed. The port agrees on each of the 104 runs.
The same classes over 38 RTL traces per version in the author's differential with the auditor's
seed: same accept/reject split, no exception (port audit Section 4.1).

Candidate escapes that no layer marks (confirmed as checker behaviour; not judged by an oracle):
surplus word; duplicated or widened acknowledgement; status on an idle line; `genbits_fips`
changing while valid waits. Candidate escapes that another layer marks: wrong status on the
acknowledgement line (L3), late `genbits_bus` change (L2), missing acknowledgement (timeout).

### 6.2 Timeouts

`dv_base_test.sv:15,117-118` sets a 200 ms test timeout; the scoreboard's seed wait and the
`earlgrey_1.0.0` enable poll have 1 s timeouts (`M scb`:142-159, `E scb`:78-81, :109-123). No
trace of the validation spans 200 ms of simulated time. Runs whose command stream cannot complete
on the real bench (`ack_missing_last`, 34 + 34; the two accepted `earlgrey_1.0.0` out-of-grammar
streams) end in the test timeout there. The engine marks them `seq_pending` and still prints
`ACCEPT` (correction R5).

### 6.3 Rejections of real RTL outside the grammar

Reduced validation (Section 7), unmodified RTL, both versions.

| Stream | `master` | `eg` |
|---|---|---|
| Generate before Instantiate | REJECT `:643` at line 3 (item written at the status-3 acknowledgement) | REJECT `:629` at line 3 |
| Second Instantiate | REJECT `:643` | ACCEPT, 2 compares, pending |
| Command after Uninstantiate | REJECT `:643` | ACCEPT, 4 compares, pending |
| `RESEED_INTERVAL` 1, two Generates | REJECT `:643` | REJECT `:629` |
| Invalid `acmd` 7 | REJECT `:643` (last item: status 0, stale expectation 1) | REJECT `:629` |
| Generate `glen` 0 | REJECT `:643` (stale expectation 2) | REJECT `:660` (data of the next Generate; `E scb`:547-576 steps the model for `glen` 0) |

Six of six (`master`) and four of six (`earlgrey_1.0.0`) are rejected, on the lines the `README`
states. The stale expectation follows from the absence of any statement that returns `cmd_sts` to
SUCCESS outside `handle_disable` (`M scb`:133; `E scb`:96). All carry `scn_oob`.

## 7. Reproduction (task 8)

| Step | Command | Result |
|---|---|---|
| `validate.py master`, reduced (`--n 3 --runs 5`; write sites redirected by `build/audit_csrng/zq_val.py`; stopped at the mutant builds) | log `zq_val_master.log` | G1 stream 5 of 5 ACCEPT, flipped bit 10 of 10 REJECT; 18 of 18 `SETTLE` rows `drive_mid_identical=True`; 8 `PATCH` rows AGREE, 0 differ; 7 of 7 RTL traces ACCEPT, 34 words, 0 mislabelled; 99 perturbed runs; 6 of 6 out-of-grammar REJECT `:643`; 0 INVALID |
| `validate.py eg`, reduced (`--only smoke,settle,patch,rtl,oog`) | `zq_val_eg.log` | 5 of 5 and 10 of 10; 18 of 18; 8 AGREE; 7 of 7 ACCEPT, 20 words, 0 mislabelled; out-of-grammar as Section 6.3; 71 runs, 0 INVALID |
| Mutants | the `master` run began to build `e08_*` mutants that `README` Section 9.5 does not list (the directory changed after the author's validation); stopped; the three `m_ack_early`-type rows produced before the stop are ACCEPT with 8 compares | correction R7 |
| Three RTL traces through `run_rtl.py` and the replay | `zq_rtl.py` | 3 of 3 ACCEPT per version, 5, 6 and 11 compares |
| Author's differential, auditor's seed | port audit Section 4.1 | 2,044 replay runs, 1 INVALID (liveness, item count), 0 unflagged disagreements |
| Audited files after the audit | `find harness/replay_csrng checker_models/csrng harness/csrng -newer <first scratch file>` | none changed |

## 8. Residual risks not removed by this audit

| # | Risk |
|---|---|
| 1 | One simulator. Every statement on timing inside a time step (Sections 3.3, 4.1, 5.3) is executed under Verilator 5.050 only |
| 2 | 2-state: X and Z on the pins (the status pin is `'z` when undriven, `M if`:33-34) are not represented |
| 3 | The compiler-internal cause of the clocking hazard is not established; containment rests on the static readers and the per-run comparison |
| 4 | Provenance of the fetched base files (Section 4.4) |
| 5 | L2 and L3 are hand-written equivalents; this audit did not test them |
