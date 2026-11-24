# Session report: E05, escape classes of the OpenTitan PWM scoreboards

Date: 2026-11-23. Author: agent (experiment E05). Commit range: uncommitted.

Status: **every class listed as confirmed is replay-confirmed on the real, unmodified UVM
classes. The work is not independently audited.**

## 1. Objective

Enumerate the escape classes of the OpenTitan PWM monitor and scoreboard at both pinned commits
(`earlgrey_1.0.0`, lowRISC/opentitan@5f6c2406, the version studied by arXiv:2611.26588; and
`master`, @d19cc6e4). An escape is a trace that violates the specification layer of the oracle
and that the real checker accepts. The method is counterexample-guided exclusion on the product
machine `harness/formal/conf_top2.sv`: search, confirm the witness by replay, name its class,
exclude the class, search again. Each class is then realised as a fault of the real RTL where a
simple fault exists. Completion criterion: a class table per version with replay verdicts, a
comparison with the three PWM defects stated in the paper, a stage table, the controls, and a
statement of what is unexplored.

## 2. Work performed

1. Created `harness/formal/run_unsound.sh` (copy of `run_conf.sh`; solver in the Docker image,
   wall-clock limit, strict undriven/implicit-wire guard). `run_conf.sh` is unchanged.
2. Extended `harness/formal/conf_top2.sv`: `P_MIN_SKEW`; the second oracle instance `ORACLE_EG`;
   the covering-item bookkeeping; the exclusion defines `X_*`; the staging defines `HTBT_ONLY`,
   `BLINK_ONLY`, `HTBT_UP`, `P_MAX_BLINKX`, `P_MAX_BLINKY`; the control queries `REQ_PERIOD`,
   `REQ_IGNORED`. The `c_incomplete` query is unchanged. The pre-session file is kept as
   `build/formal/conf_top2.orig.sv`.
3. Created `harness/formal/validate_escape_witness.py` (adapted from `validate_witness.py`).
4. Created `experiments/e05_eg_baseline.py` (copy of `e01_rtl_vs_oracle.py` with a private trace
   file per process) and ran the oracle calibration of Section 3.1.
5. Created `experiments/e05_escapes.py` (driver: chains, controls, tables) and ran it.
6. Created 18 mutants under `rtl_harness/mutants/` and `experiments/e05_mutants.py`; ran
   200 random configurations per campaign.
7. Created control copies of both checker ports under `build/formal/esc_control_models/`
   (one filter removed in each) and ran the soundness controls.
8. Wrote results to `results/e05/`: `stages/*.json`, `summary.json`, `tables.md`,
   `<stage>_trace0.txt`, `<stage>_witnesses.json`, `mutants.json`, `mutants.log`,
   `mutant_<campaign>_ex*.txt`, `controls.json`, `controls_first_attempt.*`, `eg_baseline_*.json`,
   `master_baseline_*.json`, `escapes_run*.log`.

Files outside the assignment were not edited. `README.md` and `MEMORY.md` are not updated; the
entries they need are listed in Section 6.

## 3. Results

### 3.1 Prerequisite: calibration of the oracle against the unmodified earlgrey RTL

The oracle was written from the master documentation and calibrated against master RTL only
(`docs/RESULTS_E01.md`). Before any earlgrey escape is counted, the unmodified earlgrey RTL was
judged by the oracle on 300 random configurations per write order (plain, blink, heartbeat;
`DC_RESN` in {0,1,2,3,4,15}; `CLK_DIV` 0 to 3).

Commands (one per row; `v1`: registers and `PWM_EN` before `CNTR_EN`; `v2`: `PWM_EN` after):

```
.venv/bin/python experiments/e05_eg_baseline.py --variant eg --order v1 --n 300 --seed 11 --out results/e05/eg_baseline_v1_doc.json
.venv/bin/python experiments/e05_eg_baseline.py --variant eg --order v1 --n 300 --seed 11 --param LAT=1 --param EN_LAT=0 --out results/e05/eg_baseline_v1_impl.json
.venv/bin/python experiments/e05_eg_baseline.py --variant master --order v1 --n 300 --seed 11 --out results/e05/master_baseline_v1_doc.json
```

| RTL | Order | Oracle parameters | Configurations with a specification violation | By mode (violating / total) |
|---|---|---|---|---|
| earlgrey | v1 | documentation (`LAT=2`, `EN_LAT=1`) | 164 of 300 | plain 89/158, blink 39/70, heartbeat 36/72 |
| earlgrey | v2 | documentation | 172 of 300 | plain 81/149, blink 45/69, heartbeat 46/82 |
| earlgrey | v1 | `LAT=1`, `EN_LAT=0` | 2 of 300 | heartbeat 2/72 |
| earlgrey | v2 | `LAT=1`, `EN_LAT=0` | 4 of 300 | heartbeat 4/82 |
| master | v1 | documentation | 0 of 300 | none |
| master | v2 | documentation | 0 of 300 | none |

Triage. Each disagreement is an RTL-versus-documentation discrepancy of the earlgrey commit
(case (a) of the lead's instruction). None is an oracle defect, and none is covered by loosening
a parameter without contradicting the documentation text.

| # | Discrepancy | Earlgrey RTL | Documentation (both versions, identical text) | Label |
|---|---|---|---|---|
| D1 | No output register. The pin shows beat 0 one clock after `CNTR_EN`, and follows `PWM_EN` in the same clock. | `artifacts/opentitan_pwm/earlgrey_1.0.0/rtl/pwm_chan.sv:186`: `assign pwm_o = invert_i ? ~pwm_int : pwm_int;` (combinational). Master has the register: `master/rtl/pwm_chan.sv:240-248`. | `doc/theory_of_operation.md:143-144` in `earlgrey_1.0.0/` and in `master/`: "There is a register `pwm_out` at the output pin, which adds an additional delay cycle before the output pin. Thus ... there is in total a minimum two clock delay". | verified: table above; with `LAT=1 EN_LAT=0` the plain and blink disagreements vanish (0 of 228 and 0 of 218) |
| D2 | Heartbeat with `A > B`: after the duty cycle underflows, the sequence restarts from a high value and descends again (sawtooth) instead of reversing. | Configuration `dc_a=0xffff dc_b=0 blink_x=0 blink_y=0x1fff dc_resn=3`: high beats per pulse cycle 15, 13, 11, 9, 7, 5, 3, 1, 0, 13, 11, ... | REQ-19, REQ-21: "the cycle is reversed, decrementing with the same step-size and rate"; "similar but with all the signs reversed". Master RTL in the same configuration is oracle-clean. | verified for one configuration by waveform; the other five residual configurations are all heartbeat with `A > B` and were not triaged individually |
| D3 | Blink with `X + Y + 1 >= 2^16`: the B phase never occurs. | `earlgrey_1.0.0/rtl/pwm_chan.sv:42-45`: `blink_sum` is `X + Y + 1` truncated to 16 bits and is the wrap value of the blink counter. Configuration `blink_x=2 blink_y=0xffff`: the pin stays at duty A. | REQ-16: X+1 pulses at A, then Y+1 pulses at B. Master RTL in the same configuration is oracle-clean. | verified: found by the baseline rule on the witness of the first `eg_blink_0` run (`results/e05/escapes_run1.log`) |

D1 is a discrepancy between the earlgrey RTL and its own documentation. It is reported here as a
finding; the oracle is not loosened to hide it. (secondhand: `docs/PRIOR_ART_VERIFIED.md`
records that the paper mentions a documentation/RTL contradiction on the PWM output register.)

Oracle parameters fixed for earlgrey. Two parameter sets are used together:

| Set | Parameters | Meaning |
|---|---|---|
| doc | defaults (`LAT_MIN=LAT_MAX=2`, `EN_LAT=1`) | the documentation |
| impl | `LAT_MIN=LAT_MAX=1`, `EN_LAT=0` | the latencies of the earlgrey implementation (D1) |

Rules applied to every earlgrey result of this report:

1. An earlgrey trace violates the specification only if it violates the specification layer
   under **both** sets. In the product machine this is the define `ORACLE_EG` (two oracle
   instances, `spec_viol = spec_viol_doc & spec_viol_impl`); in Python it is `judge_all()` in
   `validate_escape_witness.py`. A trace that is merely the earlgrey design with its one-clock
   latency is therefore never an escape.
2. Baseline rule: for every witness and every mutant trace, the unmodified RTL of the same
   version is simulated with the same configuration and write times, and must be oracle-clean
   (`impl` set for earlgrey, documentation set for master). Otherwise the trace is not counted.
3. The earlgrey blink and heartbeat searches are restricted to the region where the baseline is
   clean: `X, Y <= 7` for blink (D3) and `B > A` for heartbeat (D2).

### 3.2 Query, covering item, and what the search can and cannot show

1. Query `c_unsound`: `spec_viol && !chk_err`, the violation at least `SETTLE` cycles old, and at
   least `MIN_ITEMS` monitor items since. `SETTLE`/`MIN_ITEMS` are 24/6 (earlgrey plain), 32/8
   (earlgrey blink, heartbeat; master). They exceed every window of the checker: earlgrey ignores
   2 items at start and 2 after a predicted state change (`pwm_scoreboard.sv:24,35`); master
   ignores `SettleTime = 4` (`pwm_scoreboard.sv:29`).
2. The cover statement is clocked, so the witness has one unconstrained step after the state
   that satisfies the query. `validate_escape_witness.py` drops that step.
3. Covering item: the first monitor item that can carry evidence of the first violation, that
   is the first item emitted after the violation cycle `v`, or emitted in `v` at a rising edge.
   (An item the master monitor emits in `v` through its idle branch describes the pulse cycle
   that ended at `v-1`.) The class of an escape is the scoreboard's disposition of the covering
   item. For earlgrey the violation cycle is the cycle from which the trace violates both
   parameter sets.
4. The dispositions form a partition: not sampled, no item, ignored by a window, dropped by a
   filter, compared. After all of them are excluded the query is unreachable by construction.
   The terminal "unreached" of a chain that ends with `X_COMPARED` is therefore a consistency
   check of the encoding and carries no information. The informative results are (a) each
   class is non-empty, with a witness confirmed on the real classes; (b) the subdivision of the
   "compared and matched" cell; (c) for master, chains that end unreached **without**
   `X_COMPARED`: these are bounded statements that no further compared-and-matched escape exists
   in the stated configuration space and depth.
5. Classification is by the first violation. The oracle is sticky; a second, independent
   violation later in the same trace is not classified.
6. Validation of every witness: (i) Python oracle, specification layer, all parameter sets of
   the version; (ii) Python checker port accepts; (iii) the real UVM classes accept
   (`harness/replay/replay.py`, channel registers and `CFG` written at the first line with
   `cntr_en_tl = 1`, `PWM_EN` at the first line with `en_tl = 1`); (iv) the port and the real
   classes agree on `n_items` and `n_compared`; (v) baseline rule. A witness failing any of
   these is not counted and its cause is reported (Section 3.8).

### 3.3 Earlgrey: class table

Citations: `eS` = `artifacts/opentitan_pwm/earlgrey_1.0.0/dv/env/pwm_scoreboard.sv`, `eM` =
`.../pwm_monitor/pwm_monitor.sv`, `eV` = `.../dv/env/seq_lib/pwm_base_vseq.sv`, `eT` =
`.../dv/tb.sv`. "Unguided" means that the solver returned a witness of the class with only the
classes found before it excluded. `n_compared` is from the replay of the stage witness.

| Class | Mechanism (why the checker never objects, however long the trace runs) | Trigger region | Found unguided (stage) | Replay verdict, n_compared | Realised by mutant, acceptance | Exclusion define |
|---|---|---|---|---|---|---|
| EG-UNOBSERVED | The monitor samples the pin only while `cfg.active` (`eM:32-36`), which the sequence sets after the `PWM_EN` write (`eV:52-55`). The scoreboard acts only on items (`eS:239,242`). The interval before the write is never revisited. | Pin not idle before the `PWM_EN` write. | yes (`eg_plain_0`, `eg_real_0`) | ACCEPT, 2 | `eg_en_ignored`: 179 of 185 (0.968) | `X_UNOBSERVED` |
| EG-BLINKX0 | `subcycle_cnt` starts at 1 (`eS:37`) and `eS:397-399` sets `ignore_state_change = SettleTime` whenever it equals `X+1`. With `BLINK_PARAM.X = 0` this is every item, in every mode including plain PWM; `eS:246` then skips the comparison. Nothing is ever compared. | `BLINK_PARAM.X = 0` (the reset value). | yes (`eg_plain_1`, `eg_real_1`) | ACCEPT, 0 (vacuous) | `eg_duty_half`: 200 of 200 (1.0) | `X_BLINKX0` |
| EG-STARTWIN | The first two items are not compared (`eS:35`, `eS:238-240`, `eS:267`). | Deviation confined to the first two items after the `PWM_EN` write, lasting beyond the pulse the documentation excuses (REQ-12b). | yes (`eg_plain_2`, `eg_real_2`) | ACCEPT, 2 | `eg_first_pulse`: 176 of 176 (1.0) | `X_STARTWIN` |
| EG-PERIOD | An item whose period differs from the predicted period is dropped without a message (`eS:248-249`). | Any item past the start window with a wrong period: wrong frequency, a missing, an extra or a merged pulse. | yes (`eg_plain_3`, `eg_real_3`) | ACCEPT, 5 | `eg_period`: 200 of 200 (1.0), n_compared 0 | `X_PERIOD` |
| EG-PHASE | The covering item is compared and matches. The monitor has no time reference (`eT:55`: the interface carries only the pin; `eM:39-65` measures edge-to-edge distances). The `phase` field is computed from the period on both sides (`eM:59-61`, `eS:436,444`); `channel_param.PhaseDelay` is stored (`eS:149`) and never read by `generate_exp_item` (`eS:271-446`). A pulse train of the right shape at any position matches. | Plain mode: pulses of the specified period and duty at a wrong position (wrong `PHASE_DELAY`, any time shift). | yes (`eg_plain_4`, `eg_real_4`) | ACCEPT, 1 | `eg_phase_ignored`: 179 of 179 (1.0), all with n_compared > 0 | `X_COMPARED` (see note 1) |
| EG-RESETDC | `duty_cycle` has no initialiser (`eS:41`), so it is 0 until a `DUTY_CYCLE` write is seen. `csr_update` issues no write when the value equals the RAL mirror, that is for `A = B = 0x7fff` (`csr_utils_pkg.sv:137`). The prediction then has `active_cnt = 0` (`eS:431`) and `eS:248` drops every item. | `DUTY_CYCLE.A = B = 0x7fff` (the reset value). | yes (`eg_plain_5`) | ACCEPT, 0 (vacuous); with the write issued the replay rejects (note 2) | `eg_duty_half`: 152 of 152 (1.0) | `X_RESETDC` |
| EG-DC0 | An item is compared only if the prediction has `active_cnt != 0` and `inactive_cnt != 0` (`eS:248`). | The specified duty rounds to 0% (`MSB(duty) = 0`) and the pin pulses. | yes (`eg_plain_6`, `eg_real_5`) | ACCEPT, 0 (vacuous) | `eg_min_pulse`: 200 of 200 (1.0) | `X_DC0` |
| EG-SETTLEWIN | After every predicted blink or heartbeat state change the next two items are not compared (`eS:299,322,335,342,358,368,376`, `eS:246`, `eS:265`). The window is set inside `generate_exp_item`, so it includes the item that triggered the change. With `X = 1` and `Y <= 1` every item lies in a window. | Blink and heartbeat: deviation in the two items after a predicted state change. | yes (`eg_blink_0`; chain started with the seven plain-mode exclusions) | ACCEPT, 0 | `eg_duty_half` with `X = 1, Y <= 1`: 200 of 200 (1.0) | `X_SETTLEWIN` |
| EG-SILENT | The monitor emits an item only at a transition to the active level (`eM:40-63`). A constant pin produces no item, and the scoreboard has no timeout. | Pin constant at either level (0% or 100% duty) while pulses are specified. | yes (`eg_silent_0`, query with `MIN_ITEMS = 0`) | ACCEPT, 0 (1 item, before the pin stops) | `eg_stuck0`: 200 of 200; `eg_stuck1`: 200 of 200 | none; excluded by `MIN_ITEMS >= 1` |

Notes.

1. In plain mode a compared-and-matched item has the specified period, active and inactive
   counts, so the only property it can violate is its position; `X_COMPARED` in plain mode
   removes exactly EG-PHASE. In blink and heartbeat modes the same cell can also contain
   differences between the scoreboard's duty model and the specification; that part is not
   separated (Section 5, item 2).
2. EG-RESETDC rests on one statement established by code reading only: that the sequence's
   `csr_update` issues no bus write for `A = B = 0x7fff`. `replay.py` always issues the six
   register writes; `validate_escape_witness.py: replay_skip_duty()` repeats the replay with the
   `DUTY_CYCLE` write omitted. The checker classes are the same unmodified binary in both runs.
3. Exclusion conditions and why each is not broader than its class:

| Define | Condition assumed false | Not broader because |
|---|---|---|
| `X_UNOBSERVED` | pin differs from `INVERT` while the monitor does not sample it | The removed traces differ from retained ones only in a window the checker cannot see; every other escape has a twin with an idle pin there. For `INVERT = 1` before the counter start the oracle leaves the pin undetermined, so some legal prefixes are removed as well; no class is lost. |
| `X_BLINKX0` | `blink_x == 0` | With `X = 0` no item is ever compared; every escape in the region is this class. |
| `X_RESETDC` | `dc_a == 0x7fff && dc_b == 0x7fff` | Same argument: nothing is compared in the region. |
| `X_STARTWIN` | covering item has index 0 or 1 | States the disposition of the covering item only. |
| `X_PERIOD` | covering item has index >= 2 and period different from the prediction | Such an item is dropped by `eS:249` whether or not a settle window is also open. |
| `X_DC0` | covering item has index >= 2 and the prediction has active or inactive count 0 | Dropped by `eS:248` whether or not a window is also open. |
| `X_SETTLEWIN` | covering item has index >= 2, passes both filter conditions and is not compared | The only remaining reason is `eS:246`. |
| `X_COMPARED` | covering item is compared | Blanket exclusion of the compared cell; see note 1. |

### 3.4 Comparison with the three PWM defects stated in arXiv:2611.26588

The paper's sentence (verified quotation, `docs/PRIOR_ART_VERIFIED.md` C17 to C19): the scoreboard
"never measures the phase delay, skips pulses with 0% and 100% duty cycles, and silently discards
any pulse whose period differs from the expected one".

| Paper statement | Class here | Found unguided | Stage | Replay | Realised |
|---|---|---|---|---|---|
| "never measures the phase delay" | EG-PHASE | yes | `eg_plain_4` (fifth query of the chain), `eg_real_4` | ACCEPT, n_compared 1 and 2 | yes, 1.0 |
| "skips pulses with 0% and 100% duty cycles" | EG-DC0 (prediction 0%: filter `eS:248`) and EG-SILENT (pin at 0% or 100%: no item) | yes | `eg_plain_6`, `eg_real_5`; `eg_silent_0` | ACCEPT, n_compared 0 | yes, 1.0 |
| "silently discards any pulse whose period differs from the expected one" | EG-PERIOD | yes | `eg_plain_3` (fourth query), `eg_real_3` | ACCEPT | yes, 1.0 |

All three are rediscovered without guidance. Classes in addition to the paper's list:
EG-UNOBSERVED, EG-BLINKX0, EG-STARTWIN, EG-RESETDC, EG-SETTLEWIN. Of these, EG-BLINKX0 has the
largest trigger region: with `BLINK_PARAM.X` at its reset value 0 the earlgrey scoreboard
compares nothing in any mode. Whether the earlgrey regression leaves `X = 0` was not examined
(Section 5, item 5).

The 100% half of the second statement has no filter of its own in the scoreboard: a prediction
with `inactive_cnt = 0` cannot occur, because the predicted active count is `MSB(duty)`, which is
below the number of beats. A pin stuck at 100% escapes through EG-SILENT.

### 3.5 Master: class table

Citations: `mS` = `artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv`, `mM` =
`.../pwm_monitor/pwm_monitor.sv`, `mT` = `.../dv/tb.sv`, `mV` =
`.../dv/env/seq_lib/pwm_base_vseq.sv`. All master chains carry `X_RESETDC` (Section 3.6, M11).

| Class | Mechanism | Trigger region | Found unguided (stage) | Replay verdict, n_compared | Realised by mutant, acceptance | Exclusion define |
|---|---|---|---|---|---|---|
| M-UNOBSERVED | The monitor starts at the first `start_cntr` with `cfg.active` (`mM:137-143`); before that it only copies the pin into `pwm_prev` (`mM:197-204`) and emits nothing. | Pin not idle before the counter start. | yes (`m_plain_0`, `m_real_0`) | ACCEPT, 2 | not attempted (Section 5, item 4) | `X_UNOBSERVED` |
| M-IGNORED | While `synchronized` is 0 an item is compared only if `ignore_state_change <= 0` (`mS:375`); otherwise the counter is decremented and no field is examined, not even the period (`mS:394-402`). The counter is 4 at start (`mS:46`), is set to 4 by every `PWM_EN` write (`mS:171`) and by every predicted blink transition (`mS:571`). In blink mode with small counts it is re-armed before it reaches 0 and `synchronized` is never set (hypothesis M1). | (a) The first four items after `CFG` and after the `PWM_EN` write, as long as fewer than five items precede the write. (b) Blink with `X` and `Y` at most 2 (the region tested): all items. | yes (`m_plain_1`, `m_real_1`) | ACCEPT, 0 (`m_plain_1`), 10 (`m_real_1`) | (a) `m_en_ignored`: 200 of 200 (1.0); `m_first_pulse`: 155 of 184 (0.842). (b) `m_duty_half`: 199 of 199; `m_stuck0`: 200 of 200, n_compared 0 | `X_IGNORED` |
| M-FULLCYCLE | `active_cycles` is written only at a falling edge (`mM:162`) and is not cleared at a rising edge (`mM:163-177`). When a pulse cycle elapses with no edge, the idle branch reports `pulse_cycle_clks - active_cycles` inactive and `active_cycles` active cycles (`mM:179-195`): the active count of the **previous** pulse, although the pin was active throughout. The item equals the prediction. | A pulse whose inactive part is driven active, so that it merges with the next pulse (one pulse cycle of 100% duty between normal ones). | yes (`m_plain_2`, `m_real_3`) | ACCEPT, 17 and 16 | `m_fullcycle`: 200 of 200 (1.0), all with n_compared > 0 | `X_FULLCYCLE` |
| M-FIRSTACT | The position of the first pulse relative to the enable is not checked. (a) The monitor swallows the interval before the first activation (`mM:165-168`), so the first pulse may come late by up to the ignore window plus one pulse cycle. (b) The scoreboard switches to the enabled prediction at the address phase of the `PWM_EN` write (`mS:158-175`); a pulse at the right phase before the core-domain enable is compared against the enabled prediction and matches. | First pulse after `PWM_EN` early (pin active while `en_p = 0`) or late. | yes (`m_plain_3`, late variant; `m_real_2`) | ACCEPT, 15 | late: `m_first_missing`: 192 of 200 (0.96), all with n_compared > 0; early: pin-level only | `X_FIRSTACT` |
| M-RESYNC | Blink and heartbeat. Until `synchronized` is set, an item that differs from the previous compared item is taken to be the DUT's blink transition and the prediction is moved to it (`mS:355-364`, `mS:307-330`). The time of the first transition is therefore not checked within the untrusted window (`mS:300-304`: `blink_cnt < SettleTime` or ignore counter above 0). | First blink or heartbeat transition up to four pulse cycles early. | yes (`m_blink_0`, `m_htbt_0`; chains started with the four plain-mode exclusions) | ACCEPT, 17 | `m_blink_short` (first A phase three pulse cycles short, `X, Y` in 5..9): 78 of 110 (0.709); the oracle does not flag the other 90 of 200 configurations | `X_RESYNC` |
| M-START | The monitor's time reference is the DUT-internal `clr_phase_cntr` (`mT:61`, `mM:137`); every pulse of it restarts the measurement (`mM:69-84`: `clk_elapsed = 0`, `first_activation = 1`), and the phase is measured from it (`mM:107`). A counter that starts late moves the reference with it. | Counter start and reported start pulse displaced together. | yes (`m_start_0`: query without `HONEST_START`, four plain-mode exclusions) | ACCEPT, 8 | `m_late_start`: 196 of 197 (0.995), 160 with n_compared > 0 | `HONEST_START` |
| M-SUBBEAT | The phase of an item is `((clk_elapsed - output_delay) / (1 + clk_div)) * 2^(15 - dc_resn)` with integer division (`mM:107`). A displacement of the whole pulse train by fewer clocks than one beat leaves every field of every item unchanged; the first, displaced interval is swallowed (`mM:165-168`). The deviation persists for the whole trace and every item is compared and matches. | `CLK_DIV >= 1`: every pin event late by 1 to `CLK_DIV` clocks. | **no: guided.** Derived from the source and tested by mutant. By the first-violation classification its traces fall under M-FIRSTACT or M-IGNORED, so the chains do not return it as a class of its own. | mutant traces: ACCEPT, n_compared > 0 in all 200 | `m_extra_reg` (one additional output register): 200 of 200 (1.0) for `CLK_DIV` in 1..3; control `CLK_DIV = 0`: 0 of 200 | none |

Exclusion conditions (master):

| Define | Condition assumed false | Not broader because |
|---|---|---|
| `X_UNOBSERVED` | pin differs from `INVERT` before the monitor's first `start_cntr` with `cfg.active` | As for earlgrey. |
| `X_IGNORED` | covering item is not compared | States the disposition only (`mS:375`). |
| `X_FULLCYCLE` | an item is emitted in a cycle without a rising edge while the pin is active in this and the previous cycle | This is exactly the idle branch `mM:179-196` firing on an active pin. A legal trace never has it: every pulse cycle has an inactive beat (REQ-10). |
| `X_FIRSTACT` | (a) covering item is compared and is the first item emitted at a rising edge; (b) pin active while `en(t-1) = 0` | (a) names the item after the swallowed interval. (b) is a violation type (REQ-12a); it is applied after `X_UNOBSERVED` and `X_IGNORED`, so what it removes is the compared remainder at the enable boundary. |
| `X_RESYNC` | blink enabled, covering item compared while `synchronized` was 0 before the item | Broader than the single statement `mS:358-364`: it removes every compared covering item of the unsynchronised phase in blink modes. |
| `HONEST_START` | `start_cntr` differs from the first cycle of `cntr_en` | Removes every trace with a displaced start pulse; with it the free input does not exist. |

Bounded statements for master (chains that end unreached without `X_COMPARED`; `DC_RESN <= 1`,
`CLK_DIV = 0`; these are statements about the checker port, by construction not replayable):

| Stage | Space | Exclusions | Unreached through step |
|---|---|---|---|
| `m_plain_4` | plain, honest start, lead 0 to 2, write order free (see Section 5, item 10) | `X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT` | 59 |
| `m_real_4` | plain, honest start, lead 3 to 4, `PWM_EN` after `CNTR_EN` | same | 59 |
| `m_blink_1` | blink, honest start | same and `X_RESYNC` | 55 |
| `m_htbt_1` | heartbeat, honest start | same and `X_RESYNC` | 55 |
| `m_silent_0` | plain, `MIN_ITEMS = 0` | the four plain-mode exclusions | 51 |

`m_silent_0` shows that master has no counterpart of EG-SILENT in this space: the master monitor
emits an item for every elapsed pulse cycle (`mM:179-196`), and a stuck output is rejected
(control `m_ctl_stuck0`: 0 of 200 accepted). Within these bounds, a plain-mode escape of the
master checker that is compared and matched is M-FULLCYCLE or M-FIRSTACT.

### 3.6 Hypotheses of `checker_models/FIDELITY.md`, Section 6

| Hypothesis | Verdict | Evidence |
|---|---|---|
| M1 never compares with small blink counts | **confirmed** (part (b) of M-IGNORED) | `m_blink_small`: 199 of 199 accepted, `m_blink_small_s0` (output stuck inactive): 200 of 200 accepted, n_compared 0 in every run. Control `m_ctl_blink_large` (`X, Y` in 5..9): 0 of 200 accepted. |
| M2 blind start | **confirmed** (M-IGNORED) | `m_plain_1`, `m_real_1`; mutants above. Late enable, `m_ctl_en_ignored_late` (`PWM_EN` 6 to 10 pulse periods after the counter start): the checker rejects the unmodified RTL in 158 of 200 configurations (the false alarm of `docs/RESULTS_E02.md`); of the 42 valid ones the mutant is accepted in 25. The window is therefore not bounded by four items in general: a pin that is already active when the counter starts delays the monitor's first item (`mM:197-204`, `mM:165-168`). |
| M3 resync absorbs deviations | **confirmed** (M-RESYNC) | `m_blink_0`, `m_htbt_0`. |
| M4 trusts the DUT's start pulse | **confirmed** (M-START) | `m_start_0`; `m_late_start` 196 of 197. |
| M11 `DUTY_CYCLE` left at reset | **not confirmable by replay; not counted** | The port predicts duty 0 for `A = B = 0x7fff` (declaration value, `mS:50`), on the reading that the reset branch `mS:410-431` never runs (`FIDELITY.md` 3.1). In the replay harness the real scoreboard accepts the unmodified RTL at `A = B = 0x7fff` with the `DUTY_CYCLE` write omitted (200 of 200 baselines) and rejects a stuck-inactive output (`m_resetdc`: 0 of 151 accepted). The real scoreboard in the replay therefore holds 0x7fff: the replay holds `rst_n` low from time 0, so the reset branch does run there. Port and replay disagree in this region; which of them matches the real bench is not established. The formal stage `m_resetdc_0` (no `X_RESETDC`) returned no witness within depth 52, so the disagreement is documented by the mutant replay only. |

### 3.7 Stage table, mutants, controls

Solver: Yices 2.8.0 through `smtbmc yices`, Yosys 0.71+77, SBY v0.71-7-gb21f778, in the image
`tapeout-toolchain:20261123`. Benchmark on the first earlgrey query (depth 50, witness at step
19): Yices 11 s, Bitwuzla 10 s, Z3 (host, 4.16.0) had not completed step 19 after 67 s and was stopped.
Yices was used throughout. Provenance of the stage records: `eg_plain`, `eg_real`, `eg_silent` from run 1
(`results/e05/escapes_run1.log`); `eg_blink` from run 2; all other chains from run 4. Runs 2 and 3
were stopped when the master classification was refined (covering item for idle-branch items,
M-RESYNC, M-FIRSTACT); their logs are kept as `escapes_run*_aborted.log`. The earlgrey queries
are not affected by those refinements. At most three solver processes ran at a time. Wall times were
measured on a shared machine (load average 15 to 32) and are not reproducible to better than a
factor of about three. Scoreboard lead: 0 to 2 cycles in the chains without `MIN_SKEW`; 3 to 4 in
`eg_real` and `m_real` (`EN_AFTER_CNTR`, the regression's write order). `CLK_DIV = 0` unless
`MAX_CLK_DIV` is given. Yosys warnings (undriven, implicit, any other): 0 in every stage
(`yosys_warnings` in `results/e05/stages/*.json`); the runner aborts on an undriven or
implicitly declared wire.

Commands:

```
.venv/bin/python experiments/e05_escapes.py --jobs 3 --timeout 900      # all chains
.venv/bin/python experiments/e05_escapes.py --controls
.venv/bin/python experiments/e05_mutants.py --n 200 --seed 5
.venv/bin/python experiments/e05_escapes.py --tables
```

#### 3.7.1 Stages

One row per query. "Baseline RTL clean" is the baseline rule of Section 3.1 applied to the witness.

| Stage | Defines (base; exclusions) | Parameters | Depth | Result | Wall s | Witness class (all tags) | Real UVM: verdict, n_items, n_compared | Baseline RTL clean |
|---|---|---|---|---|---|---|---|---|
| `eg_blink_0` | BLINK_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_BLINKX=7 MAX_BLINKY=7 | 52 | reached, step 43 | 47 | SETTLEWIN (SETTLEWIN) | ACCEPT, 14, 0 | True |
| `eg_blink_1` | BLINK_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 X_SETTLEWIN | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_BLINKX=7 MAX_BLINKY=7 | 52 | unreached, unreached through step 51 | 54 | none | n/a | n/a |
| `eg_blink_cmp_0` | BLINK_ONLY ORACLE_EG X_PHASE; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_RESETDC X_DC0 X_SETTLEWIN | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_BLINKX=7 MAX_BLINKY=7 | 48 | reached, step 43 | 272 | COMPARED (COMPARED) | ACCEPT, 10, 1 | True |
| `eg_div1_0` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_CLK_DIV=1 MAX_DC_RESN=0 | 56 | unreached, unreached through step 55 | 270 | none | n/a | n/a |
| `eg_htbt_0` | HTBT_ONLY HTBT_UP ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_BLINKX=3 | 52 | reached, step 43 | 69 | SETTLEWIN (SETTLEWIN) | ACCEPT, 14, 0 | True |
| `eg_htbt_1` | HTBT_ONLY HTBT_UP ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 X_SETTLEWIN | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_BLINKX=3 | 52 | unreached, unreached through step 51 | 88 | none | n/a | n/a |
| `eg_plain_0` | PLAIN_ONLY ORACLE_EG; none | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 27 | 45 | UNOBSERVED (UNOBSERVED, STARTWIN) | ACCEPT, 6, 2 | True |
| `eg_plain_1` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 32 | 46 | BLINKX0 (BLINKX0, STARTWIN) | ACCEPT, 6, 0 | True |
| `eg_plain_2` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 32 | 140 | STARTWIN (STARTWIN) | ACCEPT, 6, 2 | True |
| `eg_plain_3` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 35 | 147 | PERIOD (PERIOD) | ACCEPT, 8, 5 | True |
| `eg_plain_4` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 35 | 139 | COMPARED (COMPARED) | ACCEPT, 8, 1 | True |
| `eg_plain_5` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 35 | 115 | RESETDC (RESETDC, DC0) | ACCEPT, 8, 0 | True |
| `eg_plain_6` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 37 | 84 | DC0 (DC0) | ACCEPT, 9, 0 | True |
| `eg_plain_7` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | unreached, unreached through step 55 | 761 | none | n/a | n/a |
| `eg_real_0` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; none | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | reached, step 27 | 42 | UNOBSERVED (UNOBSERVED, BLINKX0, STARTWIN) | ACCEPT, 7, 0 | True |
| `eg_real_1` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; X_UNOBSERVED | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | reached, step 32 | 45 | BLINKX0 (BLINKX0, STARTWIN) | ACCEPT, 6, 0 | True |
| `eg_real_2` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; X_UNOBSERVED X_BLINKX0 | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | reached, step 32 | 131 | STARTWIN (STARTWIN) | ACCEPT, 6, 3 | True |
| `eg_real_3` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; X_UNOBSERVED X_BLINKX0 X_STARTWIN | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | reached, step 39 | 181 | PERIOD (PERIOD) | ACCEPT, 10, 0 | True |
| `eg_real_4` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | reached, step 39 | 146 | COMPARED (COMPARED) | ACCEPT, 9, 2 | True |
| `eg_real_5` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | reached, step 40 | 122 | DC0 (DC0) | ACCEPT, 12, 0 | True |
| `eg_real_6` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_DC0 | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | unreached, unreached through step 55 | 709 | none | n/a | n/a |
| `eg_silent_0` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 | SETTLE=24 MIN_ITEMS=0 MAX_DC_RESN=1 | 48 | reached, step 33 | 34 | SILENT (SILENT) | ACCEPT, 1, 0 | True |
| `m_blink_0` | BLINK_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 56 | reached, step 50 | 146 | RESYNC (RESYNC) | ACCEPT, 21, 17 | True |
| `m_blink_1` | BLINK_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT X_RESYNC | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 56 | unreached, unreached through step 55 | 368 | none | n/a | n/a |
| `m_div1_0` | PLAIN_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_CLK_DIV=1 MAX_DC_RESN=0 | 60 | unreached, unreached through step 59 | 472 | none | n/a | n/a |
| `m_htbt_0` | HTBT_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 56 | reached, step 50 | 131 | RESYNC (RESYNC) | ACCEPT, 21, 17 | True |
| `m_htbt_1` | HTBT_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT X_RESYNC | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 56 | unreached, unreached through step 55 | 253 | none | n/a | n/a |
| `m_plain_0` | PLAIN_ONLY HONEST_START X_RESETDC; none | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | reached, step 35 | 47 | UNOBSERVED (UNOBSERVED, IGNORED) | ACCEPT, 9, 2 | True |
| `m_plain_1` | PLAIN_ONLY HONEST_START X_RESETDC; X_UNOBSERVED | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | reached, step 40 | 56 | IGNORED (IGNORED) | ACCEPT, 8, 0 | True |
| `m_plain_2` | PLAIN_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | reached, step 49 | 109 | FULLCYCLE (FULLCYCLE) | ACCEPT, 21, 17 | True |
| `m_plain_3` | PLAIN_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | reached, step 50 | 128 | FIRSTACT (FIRSTACT) | ACCEPT, 19, 15 | True |
| `m_plain_4` | PLAIN_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | unreached, unreached through step 59 | 690 | none | n/a | n/a |
| `m_real_0` | PLAIN_ONLY HONEST_START X_RESETDC EN_AFTER_CNTR; none | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 60 | reached, step 35 | 43 | UNOBSERVED (UNOBSERVED, IGNORED) | ACCEPT, 11, 7 | True |
| `m_real_1` | PLAIN_ONLY HONEST_START X_RESETDC EN_AFTER_CNTR; X_UNOBSERVED | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 60 | reached, step 43 | 56 | IGNORED (IGNORED) | ACCEPT, 17, 10 | True |
| `m_real_2` | PLAIN_ONLY HONEST_START X_RESETDC EN_AFTER_CNTR; X_UNOBSERVED X_IGNORED | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 60 | reached, step 53 | 128 | FIRSTACT (FIRSTACT) | ACCEPT, 19, 15 | True |
| `m_real_3` | PLAIN_ONLY HONEST_START X_RESETDC EN_AFTER_CNTR; X_UNOBSERVED X_IGNORED X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 60 | reached, step 53 | 125 | FULLCYCLE (FULLCYCLE) | ACCEPT, 20, 16 | True |
| `m_real_4` | PLAIN_ONLY HONEST_START X_RESETDC EN_AFTER_CNTR; X_UNOBSERVED X_IGNORED X_FIRSTACT X_FULLCYCLE | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 60 | unreached, unreached through step 59 | 299 | none | n/a | n/a |
| `m_resetdc_0` | PLAIN_ONLY HONEST_START; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 52 | unreached, unreached through step 51 | 124 | none | n/a | n/a |
| `m_silent_0` | PLAIN_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=0 MAX_DC_RESN=1 | 52 | unreached, unreached through step 51 | 132 | none | n/a | n/a |
| `m_start_0` | PLAIN_ONLY X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | reached, step 48 | 98 | START (START, COMPARED) | ACCEPT, 12, 8 | True |
| `m_start_1` | PLAIN_ONLY X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT HONEST_START | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | unreached, unreached through step 59 | 667 | none | n/a | n/a |

#### 3.7.2 Mutant campaigns

200 random configurations per campaign in the class's trigger region; `PWM_EN` written after
`CNTR_EN`; scoreboard lead 3 or 4 cycles; `DC_RESN <= 2` or `<= 3`, `CLK_DIV <= 1` unless the
region says otherwise (`experiments/e05_mutants.py`). "Valid" = the unmodified RTL is oracle-clean
and accepted by the real classes in that configuration. Acceptance rate = accepted / flagged.
Campaigns of class "control" are expected to be rejected; `m_ctl_en_ignored_late` is a boundary
probe, not a control (Section 3.6, M2). The label M-BLINKSMALL in the table is part (b) of M-IGNORED;
M-RESETDC is hypothesis M11 (not confirmable, Section 3.6). Example traces: `results/e05/mutant_<campaign>_ex*.txt`.

| Campaign | Class | Mutant | Configurations | Baseline unclean (oracle) | Baseline rejected (checker) | Valid | Flagged by oracle | Accepted by real UVM | of these with n_compared > 0 | Acceptance rate |
|---|---|---|---|---|---|---|---|---|---|---|
| `eg_unobserved` | EG-UNOBSERVED | `eg_en_ignored` | 200 | 4 | 11 | 185 | 185 | 179 | 163 | 0.9676 |
| `eg_blinkx0` | EG-BLINKX0 | `eg_duty_half` | 200 | 0 | 0 | 200 | 200 | 200 | 0 | 1.0 |
| `eg_resetdc` | EG-RESETDC | `eg_duty_half` | 200 | 0 | 0 | 200 | 152 | 152 | 0 | 1.0 |
| `eg_startwin` | EG-STARTWIN | `eg_first_pulse` | 200 | 0 | 0 | 200 | 176 | 176 | 176 | 1.0 |
| `eg_period` | EG-PERIOD | `eg_period` | 200 | 0 | 0 | 200 | 200 | 200 | 0 | 1.0 |
| `eg_dc0` | EG-DC0 | `eg_min_pulse` | 200 | 0 | 0 | 200 | 200 | 200 | 0 | 1.0 |
| `eg_phase` | EG-PHASE | `eg_phase_ignored` | 200 | 0 | 0 | 200 | 179 | 179 | 179 | 1.0 |
| `eg_settlewin` | EG-SETTLEWIN | `eg_duty_half` | 200 | 0 | 0 | 200 | 200 | 200 | 0 | 1.0 |
| `eg_silent0` | EG-SILENT | `eg_stuck0` | 200 | 0 | 0 | 200 | 200 | 200 | 0 | 1.0 |
| `eg_silent1` | EG-SILENT | `eg_stuck1` | 200 | 0 | 0 | 200 | 200 | 200 | 0 | 1.0 |
| `eg_ctl_duty` | control | `eg_duty_half` | 200 | 0 | 0 | 200 | 200 | 0 | 0 | 0.0 |
| `m_blindstart_en` | M-IGNORED | `m_en_ignored` | 200 | 0 | 0 | 200 | 200 | 200 | 200 | 1.0 |
| `m_blindstart_fp` | M-IGNORED | `m_first_pulse` | 200 | 0 | 0 | 200 | 184 | 155 | 155 | 0.8424 |
| `m_fullcycle` | M-FULLCYCLE | `m_fullcycle` | 200 | 0 | 0 | 200 | 200 | 200 | 200 | 1.0 |
| `m_late_start` | M-START | `m_late_start` | 200 | 0 | 3 | 197 | 197 | 196 | 160 | 0.9949 |
| `m_resetdc` | M-RESETDC | `m_stuck0` | 200 | 0 | 0 | 200 | 151 | 0 | 0 | 0.0 |
| `m_blink_small` | M-BLINKSMALL | `m_duty_half` | 200 | 0 | 0 | 200 | 199 | 199 | 0 | 1.0 |
| `m_blink_small_s0` | M-BLINKSMALL | `m_stuck0` | 200 | 0 | 0 | 200 | 200 | 200 | 0 | 1.0 |
| `m_ctl_blink_large` | control | `m_duty_half` | 200 | 0 | 0 | 200 | 200 | 0 | 0 | 0.0 |
| `m_ctl_duty` | control | `m_duty_half` | 200 | 0 | 0 | 200 | 200 | 0 | 0 | 0.0 |
| `m_ctl_phase` | control | `m_phase_ignored` | 200 | 0 | 0 | 200 | 200 | 0 | 0 | 0.0 |
| `m_ctl_stuck0` | control | `m_stuck0` | 200 | 0 | 0 | 200 | 200 | 0 | 0 | 0.0 |
| `m_firstact_late` | M-FIRSTACT | `m_first_missing` | 200 | 0 | 0 | 200 | 200 | 192 | 192 | 0.96 |
| `m_resync` | M-RESYNC | `m_blink_short` | 200 | 0 | 0 | 200 | 110 | 78 | 78 | 0.7091 |
| `m_ctl_en_ignored_late` | control | `m_en_ignored` | 200 | 0 | 158 | 42 | 42 | 25 | 25 | 0.5952 |
| `m_subbeat` | M-SUBBEAT | `m_extra_reg` | 200 | 0 | 0 | 200 | 200 | 200 | 200 | 1.0 |
| `m_ctl_subbeat_div0` | control | `m_extra_reg` | 200 | 0 | 0 | 200 | 200 | 0 | 0 | 0.0 |

#### 3.7.3 Soundness controls

Each control restricts the query to one class (`REQ_PERIOD`: covering item past the start window,
unexpected period, 0%/100% filter not applicable; `REQ_IGNORED`: covering item not compared) and
runs it on the audited port ("live", must be reached) and on a COPY of the port from which the
corresponding filter is removed (`build/formal/esc_control_models/`, must be unreached). Copy 1:
`pwm_checker_eg.sv` without the term `i_per == e_per` of `eS:249`. Copy 2: `pwm_checker_master.sv`
with the condition of `mS:375` replaced by true. `checker_models/` is unchanged.

| Control | Checker models | Defines | Depth | Expected | Result | Wall s | OK |
|---|---|---|---|---|---|---|---|
| `ctl_eg_period_live` | live | PLAIN_ONLY ORACLE_EG X_UNOBSERVED X_BLINKX0 X_RESETDC REQ_PERIOD | 44 | reached | reached, step 35 | 120 | True |
| `ctl_eg_period_nofilter` | build/formal/esc_control_models | PLAIN_ONLY ORACLE_EG X_UNOBSERVED X_BLINKX0 X_RESETDC REQ_PERIOD | 44 | unreached | unreached, unreached through step 43 | 230 | True |
| `ctl_m_ignored_live` | live | PLAIN_ONLY HONEST_START X_RESETDC X_UNOBSERVED REQ_IGNORED | 48 | reached | reached, step 40 | 48 | True |
| `ctl_m_ignored_nowindow` | build/formal/esc_control_models | PLAIN_ONLY HONEST_START X_RESETDC X_UNOBSERVED REQ_IGNORED | 48 | unreached | unreached, unreached through step 47 | 35 | True |

A first attempt of the earlgrey control failed (`results/e05/controls_first_attempt.json`): the
restricted query was reached on the copy at step 36. Cause: `REQ_PERIOD` then admitted covering
items to which the 0%/100% filter (`eS:248`) also applies, and that filter was still present in
the copy. The query was narrowed to items the period filter alone hides; the table shows the
rerun.


### 3.8 Witness/replay disagreements and their causes

| # | Observation | Cause | Disposition |
|---|---|---|---|
| I1 | First master witness: the Python port and the real classes reject, the SV port in the solver accepts. | The cover statement is clocked; the VCD contains one step after the covered state, in which the pin is unconstrained. | Validator drops the last step. Not a port difference. |
| I2 | Earlgrey witness with `A = B = 0x7fff`: real classes reject. | `replay.py` issues the `DUTY_CYCLE` write; the port models `csr_update`'s skip. | Replay repeated with the write omitted: ACCEPT, n_compared 0 (EG-RESETDC, note 2 of Section 3.3). |
| I3 | Earlgrey "phase" witness of the first exploratory chain changed class under the calibrated oracle. | The witness exploited the latency difference D1. | All earlgrey chains were rerun with `ORACLE_EG`; exploratory witnesses were discarded. |
| I4 | `m_real_0` (first run): real classes reject. | The witness never writes `PWM_EN`; the validator let `replay.py` choose a default write time. | Validator places the write beyond the trace. ACCEPT. |
| I5 | `eg_blink_0` (first run): baseline not oracle-clean. | Earlgrey RTL discrepancy D3. | Search region restricted (`MAX_BLINKX`, `MAX_BLINKY`). |
| I6 | Master with `A = B = 0x7fff`. | Section 3.6, M11. | Region excluded (`X_RESETDC`); not counted. |
| I7 | A mutant campaign crashed on a truncated trace file. | `rtl_harness/run_rtl.py` writes `build/rtl_<variant>/last_trace.txt` by default; two processes shared it. | All E05 scripts pass a private output file. Campaigns and baselines were rerun from the start. |

### 3.9 Result list

| # | Result | Label | Evidence |
|---|---|---|---|
| R1 | The earlgrey RTL has no output register although both documentation versions state one (D1); two further earlgrey RTL deviations (D2, D3). | verified | Section 3.1 |
| R2 | Earlgrey checker: nine escape classes, each replay-confirmed and each realised by an RTL mutant with acceptance 0.97 to 1.0. | verified | Sections 3.3, 3.7 |
| R3 | The paper's three PWM statements are rediscovered unguided. | verified | Section 3.4 |
| R4 | Master checker: classes M-UNOBSERVED, M-IGNORED, M-FULLCYCLE, M-FIRSTACT, M-RESYNC, M-START found by the search and replay-confirmed; all but M-UNOBSERVED realised by a mutant (acceptance 0.71 to 1.0). | verified | Sections 3.5, 3.7 |
| R5 | M-FULLCYCLE is a monitor defect not listed in `FIDELITY.md`: a pulse cycle of 100% duty between normal pulses is reported with the previous pulse's active count. | verified | `m_plain_2`; `m_fullcycle` 200 of 200 accepted with comparisons |
| R8 | On master with `CLK_DIV >= 1` a design whose output is one clock later than documented, for the whole run, is accepted with every item compared (M-SUBBEAT). Guided finding, mutant-confirmed. | verified | campaigns `m_subbeat` (200 of 200 accepted), `m_ctl_subbeat_div0` (0 of 200) |
| R6 | The master checker rejects wrong duty, wrong phase delay and a stuck output outside the trigger regions. | verified | controls `m_ctl_duty`, `m_ctl_phase`, `m_ctl_stuck0`: 0 of 200 accepted each |
| R7 | M11 is not confirmable with the present replay harness. | verified (the disagreement); hypothesis (which side is right) | Section 3.6 |

## 4. Corrections to earlier claims

| # | Earlier claim (where it was made) | Correction | Evidence |
|---|---|---|---|
| C1 | `checker_models/FIDELITY.md` 6, M11: with `A = B = 0x7fff` "a stuck-inactive output is accepted" (hypothesis). | Not reproduced on the real classes in the replay harness: 0 of 151 accepted. The replay runs the reset branch that the hypothesis assumes never runs. | `results/e05/mutants.json`, campaign `m_resetdc` |
| C2 | `checker_models/FIDELITY.md` 6, M7 (idle path, phase drift only). | The idle path has a stronger defect: it reports a stale active count for a pulse cycle in which the pin is active throughout (M-FULLCYCLE). | Section 3.5 |
| C3 | `harness/INTERFACE.md`, "Queries": the unsound query holds "at the final step". | With a clocked cover statement the query holds at the step before the last step of the witness. | Section 3.8, I1 |
| C4 | `harness/formal/conf_top2.sv` before this session: `X_BLINKX0` and `X_RESETDC` existed without a recorded witness. | Both classes now have replay-confirmed witnesses (earlgrey). For master `X_RESETDC` marks a region where port and replay disagree. | Sections 3.3, 3.6 |
| C5 | `spec/requirements.md` and the oracle defaults applied to earlgrey without calibration (implicit in the experiment brief; `bench/VALIDATION.md` reports 13 of 14 unperturbed earlgrey traces flagged, secondhand). | The documentation parameters flag 164 and 172 of 300 unmodified earlgrey traces; the cause is D1. Earlgrey verdicts require both parameter sets. | Section 3.1 |

## 5. Open items

1. Not yet established: escape classes beyond the stated configuration space. All formal stages
   use `DC_RESN <= 1` and `CLK_DIV = 0` (two short chains use `CLK_DIV <= 1`, `DC_RESN = 0`),
   depth 48 to 60, one channel, static configuration, one rise of `CNTR_EN` and of `PWM_EN`.
   Required: wider stages; mid-run writes; `CNTR_EN` toggling.
2. Not yet established: the content of the compared-and-matched cell of the earlgrey checker in
   blink and heartbeat modes beyond position errors (differences between the scoreboard's duty
   model and the specification, `FIDELITY.md` E10). The chain `eg_blink_cmp` (with `X_PHASE`
   instead of `X_COMPARED`) returned one more position error on the covering item followed by
   deviations hidden by other filters; `X_PHASE` removes only traces that are legal as a whole
   for another `PHASE_DELAY` and does not separate the two. Required: an
   exclusion that separates position from duty-source violations.
3. Not yet established: a formal exclusion for M-SUBBEAT. The class is confirmed by mutant
   replay only; the chain `m_div1` (`CLK_DIV <= 1`, `DC_RESN = 0`) ends unreached through step 59
   because the first-violation classification assigns such traces to M-FIRSTACT and M-IGNORED.
   Required: a query that asks for persistence (for example a second oracle that is re-armed
   after the checker's windows have closed).
4. Not yet established: realisation of M-UNOBSERVED and of the early variant of M-FIRSTACT by an
   RTL fault. The early variant needs an output that anticipates the enable; no simple fault
   does that ("pin-level only" as far as examined).
5. Not yet established: which earlgrey and master regression sequences enter the trigger
   regions (for example whether any earlgrey sequence checked outputs with `BLINK_PARAM.X != 0`).
   Required: reading the sequence constraints.
6. Not yet established: M11 in the real bench. Required: a replay harness that leaves `rst_n`
   at X at time 0, or a run of the full bench.
7. Not checked: the earlgrey clock ratio. The earlgrey monitor runs on the bus clock (`eT:55`);
   the port and the replay model equal clocks (`FIDELITY.md` E8).
8. Not checked: the five untriaged D2 configurations (all heartbeat, `A > B`).
9. Not done: independent audit of this experiment (AGENTS.md 3.4).
10. Not covered: the order "`PWM_EN` written before `CFG`" in full. `conf_top2.sv` assumes that
    the scoreboard sees the `CFG` write no later than the `PWM_EN` write; in the chains without
    `EN_AFTER_CNTR` the two writes may coincide and the core-domain `PWM_EN` may precede
    `CNTR_EN` by at most the lead (two cycles). Required: a harness variant with the opposite
    bus order.

## 6. Next steps

1. Lead: assign an independent checker to this report, in particular to D1 (Section 3.1), to
   M-FULLCYCLE (R5) and to the partition argument of Section 3.2, item 4. Completion: a verdict
   per result in a `SELF_REVIEW` file.
2. Lead: update `README.md` Section 4 and `MEMORY.md` (pitfalls: D1 to D3; `run_rtl.py` shared
   default output file; clocked cover leaves one free step; replay runs the reset branch).
3. Replay-engine owner: add an option to omit skipped `csr_update` writes and to start with
   `rst_n` at X, so that EG-RESETDC and M11 are decided without the workaround. Completion:
   `m_resetdc` witness replays with a definite verdict.
4. E05 owner: widen the configuration space (items 1 to 3 of Section 5). Completion: stage
   table rows for `DC_RESN <= 2`, `CLK_DIV <= 1` in all three modes.
5. Bench owner: derive graded tasks from the witness traces in `results/e05/`. Completion: one
   task per class with a validated grader.
