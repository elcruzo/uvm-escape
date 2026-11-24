# CSRNG checker port: independent audit 01

Date: 2026-11-24. Subject: `checker_models/csrng/` (`csrng_checker_master.sv`,
`csrng_checker_eg.sv`, `csrng_checker_model.py`, `FIDELITY.md`, `xcheck/`). Slice: scenario v1 of
`harness/csrng/SCENARIO.md` (hardware application interface 0, control conformance, generated data
as tags). Access: checker side; `spec_csrng/` was not read. No audited file was edited. Scratch:
`build/audit_csrng/` (files `zq_*`, directories `rd_a1/`, `zq_x/`, `zq_p2/`, `zq_valdir/`).
Companion report: `harness/replay_csrng/AUDIT_01.md` (replay engine; the reference against which
the port is judged here). "Replay" below means the original classes with patches P1 to P4 under
Verilator 5.050.

Evidence labels: **executed** (command and output file named), **inspected** (original source line
named), **derived** (argument from IEEE 1800 semantics, not executed on a second simulator).

## 1. Verdict

**Fit with listed corrections** for use in formal search.

| # | Correction (binding before a search result is reported) | Section |
|---|---|---|
| C1 | The port reports `chk_err` on a concrete stimulus the original classes accept, with no flag raised: a seed handshake that the reference history does not attribute to the command that the scoreboard gives it to (seed before the command's header; analogous: seed after the command's acknowledgement). Raise a flag (`hist_oob` or a new `seed_oob`) whenever the scoreboard model consumes a seed whose owner differs from the command, or assume it away in the product machine. | 5.2 |
| C2 | The statement "verdict and error line do not depend on the process order" is false for one situation: acknowledgement and `glen`-th rising edge of `genbits_valid` on the same line (SETTLED M11). Flag that coincidence (`race`-type output) or exclude it by assumption. | 6.2 |
| C3 | An accepted run that ends with `chk_blocked` = 1, `gen_open` = 1, or a command without acknowledgement is not an acceptance of the real bench unless the test completes; the port has no timeout (A11). A product machine must not count such an end state as "checker passed". | 7.3 |
| C4 | 11 of 38 (`master`) and 8 of 38 (`earlgrey_1.0.0`) legal RTL traces are flagged `cfg_oob` (bound `glen` > 7) and all of them then differ from the replay. The tag range, not the checker, limits the port to `glen` <= 7; state this limit in the scenario, since the regression grammar exceeds it. | 4.4 |
| C5 | `FIDELITY.md` Section 2.3 fact 1 and the SV header comment are to be reworded per C2. | 6.2 |

No disagreement between the port and the replay was found on tag-level traces or on labelled
RTL-derived traces outside flagged runs (Section 4). The one disagreement found (C1) is on a
concrete trace whose data the tag abstraction cannot express.

## 2. Rules written down from the original source before reading the port

Lines: `M` = `artifacts/opentitan_csrng/master/`, `E` = `.../earlgrey_1.0.0/`.

### 2.1 Item formation (`csrng_monitor::collect_valid_trans`)

| # | Rule | `M mon` | `E mon` |
|---|---|---|---|
| I1 | One command word per `valid && ready` of the command bus reaches the monitor fifo (`push_pull_monitor`) | fifo :20-21, get :63 | :20-21, :64 |
| I2 | Header: `acmd` = `acmd_e'(h_data[3:0])`; `acmd_e` is `logic [2:0]` (`M/rtl/csrng_pkg.sv:79-86`, `E/rtl/csrng_pkg.sv:47-56`): bit 3 is dropped. `clen` [7:4], `flags` [11:8] (earlgrey: normalised to True/False), `glen` [23:12]; `clen` further words are data | :66-72 | :67-77 |
| I3 | After the last word: `fork {if GEN: glen times @(posedge mon_cb.genbits_valid), push bus and fips} ; {wait_cmd_ack_or_rst_n} join_any` | :76-85 | :81-90 |
| I4 | Non-Generate, or Generate with `glen` = 0: first branch ends at once; item written in that time step | :77-83 | :82-88 |
| I5 | `status` = sampled `csrng_rsp_sts` at the time step of the `join_any`; then `analysis_port.write` | :87, :93 | :91, :94 |
| I6 | `wait_cmd_ack` = `do @(mon_cb); while (!ack)`: the first clocking event **after** the call. An acknowledgement sampled at the edge at which the wait starts is not seen | `M if`:68-71 | `E if`:68-71 |
| I7 | `genbits_ready` is not read; the word is the bus value at the rising edge of the sampled valid | :79-81 | :84-86 |
| I8 | The remaining branch is killed by `disable fork` of `DV_SPINWAIT_EXIT`; an acknowledgement after the item is observed by nobody | :59, :96-99 | :60, :97-100 |

### 2.2 Model update, comparison and status (`csrng_scoreboard`)

| # | Rule | `M scb` | `E scb` |
|---|---|---|---|
| S1 | Per item: `DV_CHECK_EQ_FATAL(item.status, cmd_sts[app])` first | :643 | :629 |
| S2 | `cmd_sts` starts at SUCCESS and is only ever overwritten with an error code (reset to SUCCESS only in `handle_disable`): sticky | :58, :133; set :469,:505,:531,:564,:567,:570,:702 | :27, :96; set :459,:495,:548,:702 |
| S3 | Additional data: word *i* shifted by 32*i*, summed | :645-648 | :630-633 |
| S4 | INS/RES with `flags != MuBi4True`: wait for `es_item_q[app]` non-empty or disable; pop | :655-668 | :640-654, :681-694 |
| S5 | Instantiate: error if already instantiated; key, V cleared; update; counter 0; compliance = seed fips or (mirror `fips_force_enable` true and `fips_force[app]`) | :504-516 | :494-506 |
| S6 | Reseed: error if not instantiated; update; counter 0; compliance | :530-539 | :520 via :458-460; :521-525 |
| S7 | Generate, `master`: not instantiated -> CMD_SEQ; else `glen` = 0 -> GEN_CMD and **return**; else counter = mirror(`reseed_interval`) -> RESEED_CNT. Pre-update iff `clen != 0`. `glen` blocks pushed; final update; counter + 1 | :563-597 | |
| S8 | Generate, `earlgrey_1.0.0`: counter = interval -> RESEED_CNT; pre-update iff the 384-bit additional data is non-zero; blocks; final update (sets CMD_SEQ if not instantiated, overriding); counter + 1. No `glen` = 0 case | | :547-576, :458-460 |
| S9 | Per word *i* < `glen`: `genbits_q[i]` against prediction (fatal), then `fips_q[i]` against compliance (fatal). A missing queue element reads 0 | :677-680 | :659-662 |
| S10 | Update: error if not instantiated. Uninstantiate: state cleared. `acmd` 0, 6, 7: INVALID_ACMD | :468-470, :542-549, :700-703 | :458-460, :528-535, :700-703 |
| S11 | Seed: lc constant XOR, `uvm_hdl_read(cmd_arb_idx_q)`, queue per instance, fatal for an index >= 3 | :610-622 | :589-611 |
| S12 | No end-of-test check | :440-443 | :429-432 |

The Python port (`_mon_gen`, `_mon_decode`, `_drain`, `_model`) and the SV Generate branch
(`csrng_checker_master.sv:605-632`) implement I1 to I8 and S1 to S12 as written above (inspected).

## 3. Hand-built scenarios (task 4)

Built with `harness/replay_csrng/tracegen.Builder` (tag level), concretised with the real model,
run through the replay and through the Python port in default (bit) mode and `exact` (term) mode,
on the tags as written and on `label(concretise(t))`. Script: `build/audit_csrng/zq_hand.py`,
`zq_more.py`. Prediction column: from Section 2, written before the run. All four port runs gave
the same result in every row; one column is shown. `678/660` etc. are original-source lines
(`master`/`earlgrey_1.0.0`).

| # | Scenario | Prediction from source | Replay `master` | Replay `eg` | Port (both modes) | Agree |
|---|---|---|---|---|---|---|
| 1 | Instantiate (seeded), Generate 1, Uninstantiate | accept | ACCEPT, 4 compares | ACCEPT | same | yes |
| 2 | Generate `glen` 2 | accept | ACCEPT | ACCEPT | same | yes |
| 3 | Generate, seeded Reseed, Generate 2 | accept | ACCEPT, 8 compares | ACCEPT | same | yes |
| 4 | Update (2 words), Generate 2 with 1 data word | accept | ACCEPT | ACCEPT | same | yes |
| 5 | One word wrong (tag 7) | data, S9 | REJECT :678 line 18 | REJECT :660 | same | yes |
| 6 | Surplus word | accept (I3 stops at `glen`) | ACCEPT | ACCEPT | same | yes |
| 7 | Missing word (`glen` 2, one word, ack) | data, missing reads 0 | REJECT :678 | REJECT :660 | same | yes |
| 8 | Acknowledgements missing | accept (I8, S12) | ACCEPT | ACCEPT | same, `scn_oob[1]` | yes |
| 9 | Acknowledgement duplicated | accept | ACCEPT | ACCEPT | same | yes |
| 10 | Status 1 on the acknowledgement line only | accept (I5) | ACCEPT | ACCEPT | same | yes |
| 11 | Status 1 held to the next item | status at next item | REJECT :643 line 21 | REJECT :629 | same | yes |
| 12a | Generate before Instantiate, a word delivered | status passes (0 = 0); data against zero-state prediction fails | REJECT :678 line 5 | REJECT :660 | same, `scn_oob[0]` | yes |
| 12b | Same, RTL-like (ack status 3, no word) | item at ack carries 3, expected 0 | REJECT :643 | REJECT :629 | same | yes |
| 13 | Second Instantiate (status 3 held) | status passes; model re-keyed, data fails | REJECT :678 | REJECT :660 | same, `scn_oob[0]` | yes |
| 14a | `glen` 0, status 2 held | `master`: 2 expected, sticky: accept. `eg`: 0 expected: status | ACCEPT | REJECT :629 | same | yes |
| 14b | `glen` 0, status 0 | `master`: status at next item. `eg`: model stepped, data fails | REJECT :643 | REJECT :660 | same | yes |
| 15a | `arb_idx` 1 or 2 on the line after the seed | scoreboard blocks; nothing compared after the first status | ACCEPT, 1 compare, 3 items | same | same (`chk_blocked`) | yes |
| 15b | `arb_idx` 3 on the line after the seed | fatal S11 | REJECT :621 line 6 | REJECT :609 | same | yes |
| 15c | `arb_idx` 1 or 3 on the seed lines only | no effect (read is of line *i*+1) | ACCEPT, 4 compares | ACCEPT | same | yes |
| 16 | Acknowledgement on the last-word line of a Generate 2, one word, later ack | first ack missed (I6); item at later ack, 1 word | REJECT :678 line 19 | REJECT :660 | same | yes |
| 17 | FIPS flag wrong | fips, S9 | REJECT :680 | REJECT :662 | same | yes |
| 18 | `RESEED_INTERVAL` 1, two Generates | second Generate still predicted; reference defines no stream | REJECT :678 | REJECT :660 | same, `scn_oob[2]` | yes |
| 19 | Header nibble 0xB, `glen` 1, word; header nibble 0x9 | 0xB is a Generate (I2), no stream defined: data. 0x9 is an Instantiate | REJECT :678; 0x9 ACCEPT | REJECT :660; ACCEPT | same | yes |
| 20 | `acmd` 7, status 1 held | accept (sticky 1) | ACCEPT | ACCEPT | same | yes |
| 21 | Update directly followed by Generate; the Update's acknowledgement arrives while the Generate is open | that acknowledgement closes the Generate with 0 words (I3): data | REJECT :678 line 17 | REJECT :660 | same, items equal, `scn_oob[1]` | yes |
| 22 | Ack before the last word (`glen` 2) | item at ack, 1 word | REJECT :678 line 17 | REJECT :660 | same | yes |
| 23 | Generate acknowledged on the next line, no word | item at ack, 0 words | REJECT :678 | REJECT :660 | same | yes |
| 24 | Seed handshake **before** the Instantiate header; word = the scoreboard's own prediction (computed with the real model from that seed) | accept: S4 pops the queued seed, S9 passes | **ACCEPT**, 4 compares | **ACCEPT** | **REJECT** data, no flag | **no** (Section 5.2) |

Items (line, `acmd`, status, word count) were compared in rows 15 and 19 to 23 and are equal.
32 traces per version were run (rows 15a, 15c and 19 hold several): 30 agree in verdict, error line
and original-source line; one (nibble 0xB with the collection left open) has no replay verdict
(false INVALID, replay audit Section 4.3; port: ACCEPT); row 24 disagrees.

## 4. Randomised differentials (task 4)

### 4.1 Author's differential, auditor's seed

`.venv/bin/python checker_models/csrng/xcheck/replay_diff.py --n-rtl 3 --n-rand 110 --seed 73411
--jobs 1 --out build/audit_csrng/rd_a1` (executed; outputs `rd_a1/replay_diff_{master,eg}.txt`).

| Quantity | `master` | `earlgrey_1.0.0` |
|---|---|---|
| Traces | 992 | 1052 |
| Replay ACCEPT / REJECT / INVALID | 614 / 378 / 0 | 650 / 401 / 1 |
| Flagged (`cfg_oob`): bound / `hist_oob` | 184 / 4 | 128 / 5 |
| Unflagged P1 (SV semantics): agree / differ | 804 / 0 | 918 / 0 |
| P4 (wide tags, term mode): agree / differ | 992 / 0 | 1051 / 0 |
| P0 (tags as written), unflagged: agree / differ | 370 / 0 | 370 / 0 |
| Flagged runs that differ from the replay | 159 | 115 |
| `scn_oob` differing from `replay.py` | 0 | 0 |

Agreement by category (unflagged agree / differ; both versions): tag-level `ideal` 74/0, 74/0;
`ideal_oog` 33/0, 34/0; `mutated` 73/0, 73/0; `mutated_oog` 35/0, 35/0; `random` 110/0, 109/0;
`directed` 45/0, 45/0; RTL 27/0, 30/0; out-of-grammar RTL 6/0, 6/0; mutants 9/0, 6/0; settle
20/0, 20/0; the 18 perturbation classes 0 differ in each. The author's totals (1,777 and 1,859
traces, 0 disagreements) are reproduced in kind at a reduced count.

### 4.2 Auditor's generator

`build/audit_csrng/zq_rand.py 320 a1` (executed): a generator written for this audit (command
scripts with independent anomaly draws: out-of-grammar `acmd` including 0x9 and 0xB, `glen` 0,
missing, premature and duplicated acknowledgements, status values, seeds at arbitrary places, arbiter
index on the following line, wrong tags, FIPS flag changes, acknowledgement on the last-word line).
Compared: verdict, error line, original-source line, item list.

| Class | Version | Runs | ACCEPT / REJECT / INVALID | Unflagged agree / differ (bit mode) | Term mode agree / differ |
|---|---|---|---|---|---|
| legal-shaped | `master` | 166 | 150 / 16 / 0 | 166 / 0 | 166 / 0 |
| anomalous | `master` | 154 | 32 / 122 / 0 | 153 / 0 (1 flagged) | 154 / 0 |
| legal-shaped | `eg` | 156 | 147 / 9 / 0 | 156 / 0 | 156 / 0 |
| anomalous | `eg` | 164 | 39 / 124 / 1 | 162 / 0 (1 flagged) | 163 / 0 |

640 fresh traces, 0 disagreements. The INVALID run has the signature of the false liveness failure
for header nibble 0xB (replay audit Section 4.3; not examined individually); the port's answer for
it is unverified by the replay.

### 4.3 What the differentials cannot show

Every tag-level trace is concretised through the reference history; a tag for which no stream is
defined becomes a junk word. The differentials therefore never present data that equals the
scoreboard's prediction where that prediction differs from the reference stream. Row 24 of
Section 3 was built by hand for that reason.

### 4.4 Flagged legal traces

11 of 38 `master` and 8 of 38 `earlgrey_1.0.0` grammar RTL traces raise `cfg_oob` through the bound
`glen` > 7 and each of them differs from the replay in verdict, items, compares or error line.
The flag is sound (the difference is announced). The consequence is a scope limit: the SV port
does not cover the regression's own `glen` range.

## 5. The tag abstraction (task 5)

### 5.1 Stated rule

Word *i* matches iff tag = *i*, the tag's request is the Generate being collected, the reference
defines a stream for it, and the scoreboard model state equals the reference state.

| Property | Finding | Evidence |
|---|---|---|
| Sound in the direction "port accepts a word => real comparison passes" | Holds under the stated assumptions (blocks of one request distinct and non-zero; seeds distinct): the reference blocks are produced by the version's own `ctr_drbg_generate`, so tag *k* with equal states is bit-identical to `prd_genbits_q[k]` | inspected (`ctrace.reference_ops`, `replay.model_blocks`); executed on 60 hand-trace runs and 2,684 differential traces |
| Complete in the direction "real comparison passes => port accepts" | **Does not hold.** When the scoreboard model state differs from the reference state, the scoreboard still predicts a definite 128-bit word; data equal to that word passes the real comparison and has no tag (the labeller assigns 7) | executed, Section 5.2 |
| Mapping tag <-> data (`README` Section 6) | 31 hand traces per version including mismatching tags (rows 5, 7, 12a, 13, 14b, 16, 18, 19, 21 to 23): the replay verdict on `concretise(t)` equals the port's on `t` and on `label(concretise(t))` in every case; unrealisable tags are reported (`unrealised`) and become junk words | executed, `zq_hand.py`, `zq_more.py` |
| Real RTL | 6 fresh RTL traces (3 per version, `run_rtl.py`): every word labelled with its index, replay and port accept | executed, `zq_rtl.py` |
| `earlgrey_1.0.0` pre-update rule (`if (additional_input)`, `E scb`:550) | Real `earlgrey_1.0.0` RTL with `clen` 1 or 2 and all-zero data words is accepted by the replay: no false alarm from that rule | executed, `zq_rtl.py` (`zq_gen_clen1_zero`, `zq_gen_clen2_zero`) |

### 5.2 Disagreement D1 (port wrong, unflagged)

| Item | Content |
|---|---|
| Reproducer | `build/audit_csrng/zq_more.py`, trace `seed_before_cmd_scb_data`: idle; `es_req`, then `es_req && es_ack` (line 3); seeded Instantiate; ack; Generate `glen` 1; one word whose `gb_bus` is block 0 of `ctr_drbg_generate` after `ctr_drbg_instantiate(seed XOR lc constant, 0, fips 1)` (computed by the replay's model mode); ack; Uninstantiate; ack |
| Replay | ACCEPT, 3 items, 4 compares, both versions |
| Port | REJECT, data (`:678` / `:660`) on the Generate's line, default and `exact` mode; `cfg_oob` 0, `hist_oob` 0, `scn_oob` 000 |
| Original lines | `M scb`:617-619 (`collect_seeds` queues the seed regardless of any command), :657-667 (the Instantiate pops the queue head); `E scb`:597-600, :642-653 |
| Port lines | `csrng_checker_model.py:266-269` (a seed before any command has owner `None`), `:445` (`eq = c.ok and seed[1] == c.want` is false); the labeller gives tag 7 because `ctrace.reference_ops` ends the history at a seeded command without a seed in its window |
| Wrong side | The port, against its contract ("`chk_err` exactly when the real checker reports"). The replay executes the original statements |
| Class | Any seed the scoreboard consumes that the reference attributes to no command or to another one: before the header, after the command's acknowledgement, or a second seed after a first one sent to another instance. `scn_oob[1]` covers only `es_ack` without `es_req` and consecutive acks |
| Effect on a search | The product machine would classify a design that requests entropy early and uses it as "caught by the checker"; the real bench accepts it |

### 5.3 One-bit state tracking and `hist_oob`

| Check | Result |
|---|---|
| Random search, Python port only, bit mode against term mode, 80,000 traces (auditor's generator and the four generators of `scenarios.py`, own seeds; `build/audit_csrng/zq_hist.py 40000`) | 289 traces raise `hist_oob`; 0 Generates on which the modes differ; 0 verdict or error-line differences without `hist_oob` |
| `xcheck.py --n 40 --seed 9917` | 0 unflagged differences; 12 with `hist_oob` |
| Reasoning | The scoreboard state is reset only by Instantiate and Uninstantiate; the reference only by Uninstantiate and a first Instantiate. The states can re-converge only through a scoreboard re-Instantiate with the reference's material; the port flags that case when the reference is not fresh and tracks it exactly when it is |

A trace on which the one-bit mode is wrong without `hist_oob` **was not found**. Residual
assumption (not a defect): two seed handshakes with identical values are treated as different
material.

### 5.4 "The two ports differ only by `IS_MASTER`"

`diff csrng_checker_master.sv csrng_checker_eg.sv` (executed): header comment, module name, one
`localparam`. `IS_MASTER` is read once (`:607`, the status chain of Generate).

Differences of the two original scoreboards that touch the slice, and where the port accounts for
each (inspected against the `diff` of `M scb` and `E scb`):

| Original difference | In the port |
|---|---|
| Generate status chain (S7 against S8) | `IS_MASTER` branch |
| `glen` = 0: early return (`master`) against full model step (`eg`) | `skip` under `IS_MASTER`; executed rows 14a, 14b |
| Pre-update `clen != 0` against additional data non-zero | Not in the SV text: both the scoreboard model and the reference use the same version rule, so it cancels in bit mode; the term mode carries it (`csrng_checker_model.py:329,473`). Correct, because the reference stream is produced by the same version's model |
| Reseed status: explicit (`M`:530) against through `ctr_drbg_update` (`E`:458) | same effect; one statement |
| `INS, RES` merged case against separate cases | same effect |
| Arbiter index: `< m_num_apps` against `case` with default | same effect for a 2-bit index (fatal for 3) |
| Status check skipped for the software instance (`M`:642) | instance 0 only |
| Monitor: `flags` cast against normalisation; `in_reset` guard | only `flags != MuBi4True` is read; no reset in the slice |
| `handle_disable`: function called by the reset watcher against a permanent polling task with a 1 s timeout | start-up only; timeout not modelled (Section 7.3) |
| Register-access processing (the bulk of the 432 changed lines) | outside the slice after start-up |

The claim holds for the slice.

## 6. Process order (task 6)

### 6.1 Test

`xcheck.py --n 40 --seed 9917 --sim iverilog` (executed; `build/audit_csrng/zq_x/xcheck_a1.txt`):
494 traces per version, six SV instances.

| Quantity | Result |
|---|---|
| SV against Python (`defer` mode), every output on every line | 2,964 / 2,964 runs agree, 80,862 lines |
| SV order against exact (Verilator) order at `eot`, runs without `bound_oob` | 2,633 agree, 0 differ |
| Agreeing runs that end in a fatal report with order-dependent counters, kind or state | 66 |

The claim is confirmed for the two orders that were executed.

### 6.2 Argument from the scheduling semantics

| Pair of processes active on one line | Can a legal order change the verdict? |
|---|---|
| Seed (`collect_seeds`) against item (`process_csrng_cmd_fifo`) | No: the fifo thread waits on the queue size; both orders end with the same model step. An index-3 fatal and a comparison fatal on one line give REJECT in either order |
| Command-bus monitor against an open Generate closing | No: the next command is taken from the fifo only after the item is written |
| **Acknowledgement branch against word branch of one Generate on the line of the `glen`-th rising edge (M11)** | **Yes (derived).** The word branch is made runnable by the update of the sampled `genbits_valid`; the acknowledgement branch by the clocking event of the same edge. Both are runnable in the same region and IEEE 1800-2017 4.7 leaves their order open. If the acknowledgement branch and the parent run first, `join_any` completes (`M mon`:85) and the item is written with `glen` - 1 words; the scoreboard then reads the missing element as 0 and reports a data mismatch (`M scb`:678), unless the word branch runs before the scoreboard thread (the item is passed by handle), or before `disable fork` of `DV_SPINWAIT_EXIT`. Under Verilator the word is appended first and the run is accepted (SETTLED M11, `V5_ack_with_last_rise`) |
| Arbiter index read against the design's update of `cmd_arb_idx_q` | Yes; known and flagged by the replay (`race`), not by the port. The value is 0 on every RTL trace surveyed |

Finding: the claim "verdict and error line are order-independent" holds for every pair except the
M11 coincidence. Neither the port nor the replay's `race` flag marks it. A design that
acknowledges in the cycle in which its last word becomes valid (the `m_ack_early` family) reaches
it. Test that would settle it: one run of `settle_V5_ack_with_last_rise` on an event-driven
simulator.

## 7. Flags (task 7)

### 7.1 Soundness of each condition

| Flag | Condition (port) | Sound | Note |
|---|---|---|---|
| `scn_oob[0]` | first command not Instantiate; later Instantiate; command after Uninstantiate; `acmd` outside 1..5 (4-bit); Generate `glen` 0; `clen` > 12; Uninstantiate with data | yes | equals `replay.scn_oob` on all 2,684 traces (0 differences) |
| `scn_oob[1]` | valid withdrawn or bus changed before ready; `es_ack` without `es_req`; consecutive `es_ack`; header presented before an acknowledgement of the previous command | yes | requester side only |
| `scn_oob[2]` | `reseed_interval` not `0xffffffff` | yes | |
| `cfg_oob`: enable | `enable != 1` | yes | |
| `cfg_oob`: `bound_oob` | command count, `glen`, seed queue bounds; `arb` outside 0..3 | yes | flags legal RTL (Section 4.4) |
| `cfg_oob`: `hist_oob` | scoreboard re-Instantiate with the reference's material while the reference is not fresh | yes | Section 5.3 |

### 7.2 Stimulus outside the modelled scenario that raises no flag

| Stimulus | Flags raised | Outside the scenario because |
|---|---|---|
| `es_req` and a seed handshake with no seeded command outstanding (Section 5.2) | none | the regression's design requests entropy only for a seeded Instantiate or Reseed; the port's data verdict is wrong for it |
| Seed handshake after the acknowledgement of its command | none | same class |
| Acknowledgement and `glen`-th rising edge on one line (Section 6.2) | none | order-dependent in the real bench |
| `arb_idx` different from 0 | none | the surveyed RTL never produces it (replay audit Section 4.1); a wrong value blinds the scoreboard and the run is accepted |
| `genbits_valid` high on the last-word line of a Generate, 4-state values on any pin | none | not representable or not flagged |

### 7.3 The unmodelled timeouts

| Timeout | Source | Can an accepted validation trace end in it on the real bench? |
|---|---|---|
| Seed wait, 1 s simulated | `M scb`:142-159, `E scb`:109-123; `dv_macros.svh:412-426` (fatal) | Not within a trace: the longest trace is 4,000 lines. After the trace, yes if the test runs on for 1 s with the thread still blocked |
| `handle_disable` poll, 1 s, `earlgrey_1.0.0` | `E scb`:78-81 | Fatal after 1 s of continuous enable; no regression test runs that long |
| Test timeout, 200 ms default | `dv_base_test.sv:15,117-118` | **Yes.** It precedes both 1 s timeouts. Every accepted run in which the sequence cannot finish ends in it: `ack_missing_last` (34 + 34 runs), the two accepted `earlgrey_1.0.0` out-of-grammar streams, and any run with a seeded command whose seed never reaches instance 0 while the design does not acknowledge. The replay marks these `seq_pending`; the port has no corresponding output except `chk_blocked` and `gen_open` |

Consequence: correction C3.

## 8. Reproduction (task 8)

| Step | Command | Result |
|---|---|---|
| Yosys | `yosys -p "read_verilog -sv -formal <file>; prep -top <module>; stat"` on both files | exit 0, 0 warnings, 0 problems; 5,866 and 5,592 cells (as stated) |
| `xcheck.py` | Section 6.1 | 2,964 / 2,964 |
| `replay_diff.py` | Section 4.1 | 0 unflagged disagreements |
| RTL traces | `zq_rtl.py`: 3 scenarios per version through `run_rtl.py`, replay and port | 6 / 6 ACCEPT, port agrees |

## 9. Summary of disagreements between port and replay

| ID | Trace | Replay | Port | Flag | Wrong side |
|---|---|---|---|---|---|
| D1 | seed before the command, data = scoreboard prediction (both versions) | ACCEPT | REJECT data | none | port (abstraction incomplete) |
| - | 159 / 115 flagged runs of Section 4.1 | various | various | `cfg_oob` | announced |
| - | header nibble 0xB with an open collection | INVALID | ACCEPT | `scn_oob[0]` | replay liveness twin (false INVALID) |

No other disagreement in 64 hand-trace runs (32 per version) and 2,684 differential traces.
