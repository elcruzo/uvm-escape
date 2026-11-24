# AUDIT_01: independent examination of the PATTGEN checker ports

Date: 2026-11-23. Examiner: independent (no authorship of the ports or of the replay engine).
Subject: `pattgen_checker_master.sv`, `pattgen_checker_eg.sv`, `pattgen_checker_model.py`,
`FIDELITY.md`, `xcheck/`. Companion audit of the replay engine:
`harness/replay_pattgen/AUDIT_01.md`. Nothing under `spec_pattgen/` was read. No audited file was
modified. Scratch: `build/audit_pattgen/` (scripts `aud.py`, `refm.py`, `scen.py`, `patch.py`,
`rand.py`, `misc.py`; traces in `traces/<version>/`; raw results `scen.json`, `rand_<version>.json`).

## 1. Scope and method

1. The original monitor (`pattgen_agent/pattgen_monitor.sv`, `M`) and scoreboard
   (`dv/env/pattgen_scoreboard.sv`, `S` master / `eS` earlgrey) were read before the ports. The
   rules of Section 2 were written down first and coded as an independent reference
   (`build/audit_pattgen/refm.py`, 70 lines) used for the hand predictions.
2. Every trace was run through the replay engine (`harness/replay_pattgen/replay.py`, original
   classes) and through the Python port with the *same* checker-side events on the *same* lines:
   the replay plan (`replay.plan`) is converted to the port's eleven columns (CFG -> `cfg_upd`,
   EN -> `en_tl`, RD1 -> `done_seen`, DIS -> `dis_tl`, CD0 -> `done_clr`, `err_inj` = 0,
   `SEQ_FIRST` = 0, `PDA_PREV` = 0). A CFG placed "before line 0" by the replay is mapped to
   `cfg_upd` on line 0 (the port's format has no earlier position) and, as a second run, to a
   preset of `cfg.length` / `cfg.polarity` before the first step. Both mappings gave the same
   verdict on every trace of this audit.
3. Compared: verdict, `n_compared`, and each monitor item (line, length, first 64 bits).
4. The SV ports were not replayed directly. Their equality with the Python port rests on the
   author's `xcheck`, reproduced in Section 7. The two SV files are identical after removal of
   comments and of the module name (`diff` of the stripped texts: only three comment-bearing
   macro lines differ).

## 2. Item-formation and compare rules (examiner's reading of the original)

| # | Rule | Lines |
|---|---|---|
| R1 | The monitor starts after `wait(rst_ni)`. Per iteration: new item, `bit_cnt = 0`. | `M`:26, 46-49 |
| R2 | A bit is `pda_tx` read in the time step of the selected `pcl_tx` edge: posedge if `cfg.polarity` = 0, negedge if 1. No clocking block. No exemption for the first edge after reset. | `M`:131-132, 172-178 |
| R3 | `do ... while (bit_cnt < cfg.length)`: at least one bit; with `cfg.length` = 0 the item has one bit. | `M`:57-65 |
| R4 | The monitor then blocks in `wait(cfg.channel_done)`; pin edges are not observed while it is blocked. | `M`:68 |
| R5 | On `channel_done` and `!reset_asserted && !error_injected`: `item_port.write`, `channel_done[ch] = 0`, next iteration. | `M`:70-77, 83-87 |
| R6 | `mon_pcl` (period check) runs only after `wait(cfg.chk_prediv)`. | `M`:153 |
| R7 | CTRL write: `start` is set if `enable && !start && !stop`; `!enable && start && !stop` drops the expectation (`stop = 1`, `generate_exp_items(error_injected = 1)`). | `S`:154-164 / `eS`:112-122 |
| R8 | Every INTR_STATE read: `stop := done_ch0`; if `start && stop`, an expected item is built from the current `len`, `reps`, `data` (`data[l]`, `l = 0..len`, `reps+1` times) and `start`, `stop`, `enable` are cleared. | `S`:205-211, 268-288 / `eS`:163-169, 215-235 |
| R9 | Compare loop: `item_fifo.get`, `wait(exp_item_q.size() > 0)`, `pop_front`, `compare`; mismatch is `uvm_error`. Only `data_q` is compared. | `S`:253-260 / `eS`:200-207; `pattgen_item.sv`:6-10 |
| R10 | End of test: `uvm_error` for each entry left in `exp_item_q` and in `item_fifo`. An item already taken by `get` is in neither. | `S`:73-79 / `eS`:246-252 |
| R11 | Nothing in either class reads the idle levels, `prediv`, `intr_exp`, or the time of any event. | `S`:18,169,186; `pattgen_channel_cfg.sv`:21-25 |

## 3. Confirmed-faithful constructs

Confirmed by execution of the original classes (Sections 4, 5) unless marked "reading".

| Construct of the ports | Evidence |
|---|---|
| Edge selection by `cfg.polarity`; `pda` of the edge line (`PDA_PREV = 0`) | P1, P2, P4, P5, P7 (replay audit Section 3), S11; 26+ RTL configurations |
| `do-while` one-bit item when `cfg.length` = 0 (FIDELITY 7.2) | S08a, S08c, P6', `x23`/`x26` with `--cfg-at 13/14` |
| Blocking at `M`:68: later edges unobserved; level-sensitive wait | S04, S07b, S15 |
| Publication gate and `channel_done` clear; item lost when `done_clr` precedes the last bit | S05, S16 |
| Expectation built only at a done read while `start`; drop on disable | S09, S10, S10b |
| Queue compare, size mismatch is a mismatch, object name not compared (Q5) | S02, S08a, S14b |
| Held item unreported at end of test (H7, Q6) | S10, S17: `n_items` = 1, `n_compared` = 0, ACCEPT |
| Streamed comparison A1, counters, 64-bit and repeated patterns | S12, S13, S14, S14b; random test (lengths 1..256) |
| `error_injected` paths (H10, H11) | reading only: the replay engine has no `error_injected` action |

## 4. Scenario table

Configuration A: `prediv=1 len=3 reps=1 data=0x9 polarity=0`; A1: the same with `polarity=1`.
"RTL" = trace of `rtl_harness/pattgen/run_rtl.py` for the same version (`clr_lag=4`,
`dis_lag=8`); other rows are perturbed copies. Master and earlgrey gave the same verdict,
`n_compared` and items in every row; the report line is given as master / earlgrey. Report
`:260 / :207` = "channel 0 item mismatch!"; `:76 / :249` = "exp_item_q[i] item uncompared".

| Scenario | Hand prediction (original source) | Replay: verdict, `n_compared`, report line | Port: verdict, `n_compared` | Agree |
|---|---|---|---|---|
| S01 correct pattern (RTL, A) | ACCEPT, 1 compare, item 10011001 | ACCEPT, 1, - | ACCEPT, 1 | yes |
| S02 one pda bit wrong | REJECT at the done read (R9) | REJECT, 1, `:260 / :207` line 51 | REJECT, 1 | yes |
| S03 pcl period stretched by one line | ACCEPT (R6) | ACCEPT, 1, - | ACCEPT, 1 | yes |
| S04 extra bit after the expected length | ACCEPT (R4) | ACCEPT, 1, - | ACCEPT, 1 | yes |
| S05 fewer bits (last bit period removed) | REJECT at end of test, 0 compares (R4, R10) | REJECT, 0, `:76 / :249` | REJECT, 0 | yes |
| S06a idle level of pda inverted before enable | ACCEPT (R11) | ACCEPT, 1, - | ACCEPT, 1 | yes |
| S06b idle level of pcl inverted before enable (pcl = 1 from line 0) | REJECT if the pin is 0 under reset: the rise on line 0 is sampled (R1, R2) | REJECT, 1, `:260 / :207`, item 01001100 | ACCEPT, 1 | **no (D1)** |
| S07a idle level of pda inverted after done | ACCEPT | ACCEPT, 1, - | ACCEPT, 1 | yes |
| S07b idle level of pcl inverted after done | ACCEPT (R4; no later sampling edge) | ACCEPT, 1, - | ACCEPT, 1 | yes |
| S08a pcl pulse on lines 5-6, configuration on line 10 | REJECT: one-bit item against 8 bits (R3) | REJECT, 1, `:260 / :207`, item 1 | REJECT, 1 | yes |
| S08b the same pulse after the configuration | REJECT: spurious first bit | REJECT, 1, `:260 / :207`, item 11001100 | REJECT, 1 | yes |
| S08c one-bit pattern, pulse before configuration with pda = data[0] | ACCEPT: the pulse bit is compared, the pattern bit is unobserved | ACCEPT, 1, - (item sent line 23) | ACCEPT, 1 | yes |
| S09 done never read (pda bit wrong) | ACCEPT, 0 compares (R5, R8) | ACCEPT, 0, - | ACCEPT, 0 | yes |
| S10 done read after the disable write | ACCEPT, 0 compares: expectation dropped (R7), item held (R10) | ACCEPT, 0, - (`n_items` = 1) | ACCEPT, 0, `scn_oob` | yes |
| S10b the same with a pda bit wrong | ACCEPT, 0 compares | ACCEPT, 0, - | ACCEPT, 0, `scn_oob` | yes |
| S11 polarity 1 (RTL, A1) | ACCEPT, 1 compare | ACCEPT, 1, - | ACCEPT, 1 | yes |
| S11b polarity 1, pda bit wrong | REJECT | REJECT, 1, `:260 / :207` | REJECT, 1 | yes |
| S12 reps > 0 (`len=2 reps=3`, RTL) | ACCEPT, 12-bit item | ACCEPT, 1, - | ACCEPT, 1 | yes |
| S13 pattern length 1 (`len=0 reps=0`, RTL) | ACCEPT | ACCEPT, 1, - | ACCEPT, 1 | yes |
| S14 pattern length 64 (`len=63`, polarity 1, RTL) | ACCEPT | ACCEPT, 1, - | ACCEPT, 1 | yes |
| S14b length 64, one bit wrong | REJECT | REJECT, 1, `:260 / :207` line 147 | REJECT, 1 | yes |
| S15 done read on line 30, bits complete before `channel_done = 0` | ACCEPT, compare on the line of the last bit | ACCEPT, 1, - (item line 46) | ACCEPT, 1 | yes |
| S16 `channel_done = 0` before the last bits | REJECT at end of test, 0 compares | REJECT, 0, `:76 / :249` | REJECT, 0 | yes |
| S17 done = 1 read before the enable write, again after the pattern | ACCEPT, 0 compares: `stop` stale, `start` never set (R7, R8) | ACCEPT, 0, - | ACCEPT, 0, `scn_oob` | yes |
| S17b the same, plus a read returning 0 on line 12 | ACCEPT, 1 compare: the read clears `stop` (R8) | ACCEPT, 1, - | ACCEPT, 0, `scn_oob` | **no (D2)** |
| S17c as S17b with a pda bit wrong | REJECT | REJECT, 1, `:260 / :207` | ACCEPT, 0, `scn_oob` | **no (D2)** |
| S18 pcl = 1, pda = 1 on line 0 only | REJECT: bit sampled on line 0 | REJECT, 1, `:260 / :207`, item 11001100 | ACCEPT, 1 | **no (D1)** |
| P3 (replay audit) rise on line 0 is the first of four bits | ACCEPT, item 1011 | ACCEPT, 1, - | REJECT, 0 (end of test) | **no (D1)** |

Withdrawn row: S19 (configuration on line 19, after the enable write). The examiner's
prediction was wrong: the replay's CFG action contains a CTRL write with enable 0, which drops
the expectation (R7). The order is not a sequence order (`replay.py` prints a warning); the port
has no input for it. Recorded as gap G3, not as a discrepancy.

Count: 28 rows per version; 23 agree; 5 disagree in two classes (D1: 3, D2: 2).

## 5. Randomised differential test

`build/audit_pattgen/rand.py 320`: per version 320 traces (seeds 141827861 + i). Each is a real
RTL trace of a random configuration (`prediv` 0..5, `len` 0..63, `reps` 0..3, random data, both
polarities, 8 % with non-zero inactive levels, `clr_lag` 3..8, `dis_lag` 9..14), used unchanged
(100) or with one perturbation (220): the eight classes of `validate.py` and seven added classes
(last bit removed, pulse before enable, edge on line 0, done never raised, random pda flips,
random pcl flips, enable dropped early). 75 % of the runs use a non-default plan (`done_lag`
2..6, `cfg_at` 0..14, `en_lead` 1, a poll returning 0).

| Version | Traces | Replay ACCEPT / REJECT | Verdict agreement port-replay | Full agreement (verdict, `n_compared`, items) | Examiner reference vs replay |
|---|---|---|---|---|---|
| master | 320 | 239 / 81 | 299 | 298 | 320 |
| eg | 320 | 239 / 81 | 299 | 298 | 320 |

| Class | n | Full agreement | Disagreement class |
|---|---|---|---|
| RTL unchanged | 100 | 100 | - |
| `pda_flip`, `pda_glitch`, `pcl_stretch`, `extra_bit` | 16, 22, 20, 12 | all | - |
| `idle_after_pda`, `idle_after_pcl`, `idle_before_pda` | 13, 13, 11 | all | - |
| last bit removed, pulse before enable, done never raised | 21, 13, 10 | all | - |
| random pda flips, random pcl flips, enable dropped early | 10, 16, 11 | all | - |
| `idle_before_pcl` | 18 | 7 | D1 (11) |
| edge on line 0 | 14 | 3 | D1 (11; one of them with equal verdict and different item) |

Every one of the 22 disagreements per version has a `pcl` rise on line 0. No other
disagreement class occurred. The two versions gave identical results on all 320 traces.

## 6. Discrepancies

### 6.1 D1. A `pcl` edge on line 0 is not seen by the ports. Severity: major

1. Original: `M`:26 `wait(cfg.vif.rst_ni)`, then `M`:131 / 176 `@(posedge cfg.vif.pcl_tx[channel])`.
   The monitor waits for an edge from the release of reset. The output flop is 0 under reset
   (`rtl/pattgen_chan.sv`:71-74). A pin that is 1 in the first cycle after release has risen and
   is sampled (R2). There is no first-line exemption in the source.
2. Replay: pins are 0 before line 0 (`common/replay_tb.sv`:57-58); `SAMPLING.md` Section 2
   declares `pcl[-1] = 0` binding for all components.
3. Ports: no edge is detected on the first line (`FIDELITY.md` Section 2 item 3;
   `pattgen_checker_model.py` `pcl_prev = None`; SV `pcl_prev_v_q` reset to 0, used in
   `edge_sel`, `pattgen_checker_master.sv`:171, 283).
4. Minimal reproducers (both versions): `build/audit_pattgen/traces/<version>/P3.txt`
   (`len=3 data=0xd polarity=0`, pcl `1001010100..`, pda `1000011100..`, done read on line 14):
   replay ACCEPT with item 1011, port REJECT. `S18.txt` (trace A with line 0 set to pcl = 1,
   pda = 1): replay REJECT (item 11001100), port ACCEPT.
5. Wrong side: the ports. They contradict the binding sampling decision and the original source
   for a design whose output is 0 under reset. The error goes in both directions (false alarm
   and escape).
6. Reach: the unmodified RTL of both versions cannot raise `pcl` on line 0 (the first register
   write lands later), so no RTL trace is affected (100 of 100 agree). A formal search over a
   mutant, an abstract design or free pins can reach it.
7. Required correction: reset `pcl_prev_v_q` to 1 with `pcl_prev_q` = 0 (Python: `pcl_prev = 0`),
   and provide a position for `cfg_upd` before line 0 (gap G2). Question Q3 is thereby closed.

### 6.2 D2. No input for an INTR_STATE read that returns 0. Severity: minor (flagged)

1. Original: `S`:205 / `eS`:163 assigns `stop` from every read. After a read with done = 1
   while `start` = 0, a later read returning 0 clears `stop` and the next enable write sets
   `start` (`S`:154).
2. Ports: `stop` stays 1 (FIDELITY 6.2, N3); `scn_oob` rises.
3. Reproducer: `traces/<version>/S17c.txt` with `--poll-at 12`: replay REJECT (`:260 / :207`),
   port ACCEPT with `n_compared` = 0 and `scn_oob` = 1.
4. Wrong side: the ports, in a state the ports themselves flag. The sequences read INTR_STATE
   only while a channel is started (`pattgen_base_vseq.sv`, `stop_pattgen_channels`), so the
   state is not regression-reachable.
5. Required correction: the formal harness must assume `!scn_oob`; a verdict with `scn_oob` = 1
   is not covered by the contract. `FIDELITY.md` 6.2 ("`scn_oob` does not change any other
   output") must state this.

### 6.3 Gaps of convention (not checker logic)

| ID | Gap | Effect |
|---|---|---|
| G1 | `expand()` defaults differ from the binding plan: `done_lag` 0 (binding: at least 2, `INTERFACE_CHECKER.md` item 3), `done_clr` on the enable-fall line (replay: one line later), automatic `err_inj` when enable falls before a done read. | Default-expanded port against default replay plan: 73 of 81 agree; 7 misses are D1, 1 is the `err_inj` derivation (`r0110_en_drop`: replay ACCEPT, port REJECT). Four- and six-column traces must not be given to the port without explicit columns. |
| G2 | The eleven-column format cannot place `cfg_upd` before line 0. | None until D1 is corrected; then an edge on line 0 would be processed with `cfg.length` = 0. |
| G3 | The replay's CFG action includes the CTRL configuration write; placed after EN it drops the expectation. The port's `cfg_upd` has no scoreboard effect (A2). | Only for orders the sequences cannot produce. |

## 7. Questions Q1 to Q13

| Q | Answer | Basis |
|---|---|---|
| Q1 | Line *i*. Both versions, both polarities, both orders of the pin-flop assignments. | Executed (author: 8 runs; audit: P1, P2, P4, P7, 16 runs). Valid for Verilator 5.050; the original has a race (replay audit 3.3). |
| Q2 | Not answerable. The replay executes every action 1 ns after the edge, so "pin first" is its construction. `SEQ_FIRST = 0` equals the replay convention. | P6' (rise on the `cfg_upd` line: one-bit item in replay and port) shows consistency only. |
| Q3 | As posed (transition in the time step of the release): not answerable; the replay releases reset five cycles before line 0. For the trace convention the edge on line 0 is seen. | Executed: S18, P3, S06b. Port assumption refuted (D1). |
| Q4 | Not answerable: no TL-UL bus, no sequences. Lower bounds are derived by reading in the replay README Section 5. | - |
| Q5 | Yes: a size mismatch with equal prefix is a mismatch; no other field takes part. | Executed with UVM 1800.2-2020 (S08a: item 1 against 10011001; all matching runs have different object names). UVM 1.2 not executed. |
| Q6 | Yes, unreported. | Executed: S10, S10b, S17. |
| Q7 | Replay verdict ACCEPT with 0 compares (S09). Legality of the trace and the test-level timeout: not answerable (no sequence, no phase timeout). | Executed in part. |
| Q8 | Not answerable: the replay calls `check_phase` and `$finish` before the run phase ends; `phase_ready_to_end` never runs. | - |
| Q9 | Confirmed in part: `dv_base_scoreboard` reports "reset occurred" at time 0 and "out of reset" once; `pattgen_scoreboard::reset` runs once; both monitor threads start at the release; first compare correct. The X to 0 transition is not exercised (`rst_n` starts at 0). | Executed (`misc.py` (a), both versions). |
| Q10 | Not answerable: `error_injected` is not driven by the replay. | - |
| Q11 | Partly: a polarity change before the first edge restarts the wait and neither loses nor duplicates a bit (P5). A change in the time step of an edge, or with a partial item, is not answerable (one CFG per trace, executed after the edge). | Executed in part. |
| Q12 | Not answerable (no reset in a trace). Reading: see Section 8.4. | - |
| Q13 | Not answerable (`replay.plan` issues one EN). | - |

## 8. Abstractions, bounds, start-up

### 8.1 Abstractions

| Item | Assessment |
|---|---|
| A1 streamed (rep, bit) comparison | Sound under A2 and A7. The one-bit corner (`cfg.length` = 0) is exact: `bc_r == reps+1` after one bit holds only for a product of 1 (S08a, S08c). The claim that an iteration cleared by `error_channel_process` is never published holds by reading except when `channel_done` rises and `error_injected` falls in one time step (`M`:68-70 against `M`:108); the sequences never set `channel_done` in the error flow. Not executed (Q10). |
| A2 static expectation | Sound for the scenario (configuration before enable, constant). It also removes the scoreboard effect of the CTRL configuration write (G3). |
| A3, A4, B1, B2 | Sound; one pattern yields at most one item and one expectation; overflow raises `cfg_oob`. |
| A5 zero-time compare path | Confirmed: item line and compare line coincide in every replay run. |
| A6 fixed order of sequence events in a step | Sound for single events; coincidences raise `scn_oob`. |
| Inputs `en_tl`, `dis_tl`, `cfg_upd`, `done_clr`, `err_inj` | Necessary and correctly attached. Not sufficient: a read returning 0 (D2) and the pin value before line 0 (D1) are missing. `done_seen` joins the scoreboard's read and the sequence's `channel_done = 1`; sound, because the compare waits for both operands. |
| A8 channel 0 only | Sound with channel 1 idle. The sequence assigns the whole `channel_done` and `error_injected` vectors; a two-channel scenario needs a new port. |
| A9, A10, A11 | Sound as scoped. |
| `cfg_oob`, `scn_oob` | Must be assumptions of any formal run (D2). |

### 8.2 Earlgrey against master

The statements of `process_tl_access`, the compare loop, `generate_exp_items`, `reset` and
`check_phase` are the same in both files (examiner's `diff`; differences: CSR lookup guard
`eS`:59-64 against `S`:102-106, unused `intr_exp_at_addr_phase`, end-of-test macro expansion,
`run_phase`). Executed: 320 random traces, 28 directed rows and the 964-line validation output
are identical between versions apart from source line numbers. The claim holds for the
single-reset scenario.

### 8.3 Start-up analysis (FIDELITY Section 7)

1. 7.1: consistent with execution as far as the replay reaches (Q9). The conclusion "all-zero
   state" omits the pin history: the monitor's edge wait starts from the level the pin has at
   release (D1).
2. 7.2: confirmed by execution.
3. 7.3: correct by reading; the replay always issues the writes, with the same scoreboard state.
4. H8 needs a correction. "Master: `cfg.length` is still 0 when the CTRL configuration write
   takes effect" is not always true: the pin changes three lines after the A-channel handshake
   (`pattgen_chan.sv`:61, 76-77; measured: handshake in cycle 10, `pcl` rises on line 13), and
   `csr_update` returns at the D-channel handshake, two lines after the A handshake at the
   earliest. With a `d_ready` delay of 0 the agent cfg is updated first; with a delay of 2 or
   more the pin edge comes first; 1 is a race. Executed for both placements: replay audit 5.1.

### 8.4 Statement to correct in FIDELITY 4.2 (reading only)

Row "`S`:62-71, 238-247: one `compare_trans` per channel, restarted on reset" is wrong for
master. `compare_trans` (`S`:238-247) runs once and returns after the first falling edge of
`rst_n`; `run_phase` (`S`:62-71) has no loop, contrary to the comment at `S`:34-36. Earlgrey
restarts (`eS`:32-46). HYPOTHESIS (not executable in the replay): in master, after a mid-test
reset no item is compared again, and later items and expectations remain for the end-of-test
checks. Outside scenario v1 (A9); relevant to Q12 and to any reset-capable v2 port.

## 9. Reproduction

| Check | Command | Result |
|---|---|---|
| `xcheck`, reduced | `xcheck.py --n 300 --seed 4242 --sim verilator` | 1000 traces, 10 instances each: 10000 of 10000 agree; 2700 ideal runs accepted with one compare; exit 0 |
| Directed scenarios | `xcheck/scenarios.py` | 15 of 15 predictions reproduced, 0 differing |
| Yosys 0.71 | `read_verilog -sv -formal; prep -top pattgen_checker_<v>; check -assert` | both files: 0 problems, 27 `$dff`, 1 `$mul`, no latch |

## 10. Verdict

**Deliverable A (formal port): fit with listed corrections.**

| # | Correction | Blocks formal use |
|---|---|---|
| 1 | D1: edge on line 0 (SV reset of `pcl_prev_v_q`, Python `pcl_prev`), with a pre-line-0 position for `cfg_upd` (G2) | yes, for any design that can drive `pcl` = 1 in the first cycle |
| 2 | D2: constrain `!scn_oob` and `!cfg_oob`; state in FIDELITY 6.2 that verdicts under `scn_oob` are outside the contract | yes |
| 3 | G1: align `expand()` defaults with `INTERFACE_CHECKER.md` (done lag at least 2, `done_clr` one line after the disable) or remove them | no |
| 4 | FIDELITY: Q1, Q5, Q6 settled; Q3 refuted; H8 timing (8.3 item 4); 4.2 row for master (8.4); record Q2, Q4, Q7 (in part), Q8, Q10, Q11 (in part), Q12, Q13 as open | no |

Apart from D1 and D2, the ports agreed with the original classes on every executed trace (per
version: 298 of 320 random, 23 of 28 directed; all misses are D1 or D2). The `error_injected`
logic of the ports has no execution evidence.
