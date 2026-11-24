# Session report: E05, escape classes of the OpenTitan PWM scoreboards

Date: 2026-11-23. Author: agent (experiment E05). Commit range: uncommitted.
Revision 2, after the adversarial audit `docs/AUDIT_E05.md`. Every correction required by
Section 8 of the audit is applied; Section 4 lists each change. Revision 1 is kept as
`build/formal/RESULTS_E05.rev1.md`.

Status: **earlgrey: nine trigger regions of seven mechanisms, five regions confirmed and four
confirmed with qualification. Master: one class confirmed, five confirmed with qualification,
one refuted (M-SUBBEAT, not counted). No completeness claim and no bounded guarantee exists for
the escape direction (Section 3.9).** All acceptance results are from the reduced replay
environment (`harness/replay`), not from the full OpenTitan bench.

## 1. Objective

Enumerate the escape classes of the OpenTitan PWM monitor and scoreboard at both pinned commits
(`earlgrey_1.0.0`, lowRISC/opentitan@5f6c2406, the version studied by arXiv:2611.26588; and
`master`, @d19cc6e4). An escape is a trace that violates the documentation under every
admissible reading and that the real checker accepts. Method: counterexample-guided exclusion on
the product machine `harness/formal/conf_top2.sv`; replay of every witness on the real,
unmodified UVM classes; realisation of each class as a fault of the real RTL where one exists.
Completion criterion: per version a class table with verdicts, the comparison with the three PWM
statements of the paper, the stage table, the controls, and a statement of what is not
established.

## 2. Work performed

1. Created `harness/formal/run_unsound.sh` (copy of `run_conf.sh`; solver in the Docker image,
   wall-clock limit, strict undriven/implicit-wire guard). `run_conf.sh` is unchanged.
2. Extended `harness/formal/conf_top2.sv`: `P_MIN_SKEW`; second oracle instance `ORACLE_EG`;
   covering-item bookkeeping; exclusion defines `X_*`; staging defines; control queries
   `REQ_PERIOD`, `REQ_IGNORED`. `c_incomplete` is unchanged. Pre-session file:
   `build/formal/conf_top2.orig.sv`.
3. Created `harness/formal/validate_escape_witness.py`.
4. Created `experiments/e05_eg_baseline.py` and ran the oracle calibration (Section 3.1).
5. Created `experiments/e05_escapes.py` (chains, controls, tables) and ran it.
6. Created 19 mutants under `rtl_harness/mutants/` and `experiments/e05_mutants.py`; 200 random
   configurations per campaign.
7. Created control copies of both checker ports under `build/formal/esc_control_models/` and ran
   the soundness controls.
8. Revision 2: read `docs/AUDIT_E05.md`; re-verified D2 against both RTL versions; created
   `experiments/e05_eg_clockratio.py` and reproduced the clock-ratio emulation; created the
   mutant `m_restart` and the campaign `m_start_restart`; widened the master small-blink region
   to `X, Y <= 3` and reran its two campaigns; corrected the header comments of
   `eg_first_pulse` and `m_first_pulse`; renamed the stale witness files of aborted runs to
   `results/e05/firstact_early_*` and re-validated them; added the witness lead to the stage
   table; rewrote this report.
9. Results are in `results/e05/`: `stages/*.json`, `summary.json`, `tables.md`,
   `<stage>_trace0.txt`, `<stage>_witnesses.json`, `firstact_early_*`, `mutants.json`,
   `mutants.log`, `mutant_<campaign>_ex*.txt`, `controls.json`, `controls_first_attempt.*`,
   `eg_baseline_*.json`, `master_baseline_*.json`, `eg_clockratio.json`, `escapes_run*.log`.

Files outside the assignment were not edited. `README.md` and `MEMORY.md` are not updated
(Section 6).

## 3. Results

### 3.1 Calibration of the oracle against the unmodified earlgrey RTL

The oracle was written from the master documentation and calibrated against master RTL only.
The unmodified earlgrey RTL was judged on 300 random configurations per write order.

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

Earlgrey RTL deviations from the documentation. All three are corrected on master.

| # | Deviation | Evidence | Status |
|---|---|---|---|
| D1 | No output register: the pin shows beat 0 one clock after `CNTR_EN` and follows `PWM_EN` in the same clock. | `earlgrey_1.0.0/rtl/pwm_chan.sv:186` is a continuous assignment; `theory_of_operation.md:143-144` (identical in both versions) states the register and a "minimum two clock delay". With `LAT=1 EN_LAT=0` the plain and blink disagreements vanish (0 of 228, 0 of 218). Master: `master/rtl/pwm_chan.sv:240-248`. | verified. **Not a finding of E05:** the prior art states it. `docs/PRIOR_ART_VERIFIED.md`, lines 279-281, records the verified quotation "the documentation describes an output register that delays the pin by one cycle; the RTL drives the output combinationally" (paper Sec. VI-D). |
| D2 | Heartbeat: after the duty cycle leaves the 16-bit range the sequence does not reverse; it restarts near the starting value. Both directions. Without saturation the reversal is correct. | High beats per pulse cycle, `DC_RESN=3`, `X=0`, `Y=0x1fff` (re-verified in revision 2): `A=0xffff, B=0`: earlgrey 15, 13, 11, 9, 7, 5, 3, 1, 0, 13, 11, ...; master 15, ..., 1, 0, 1, 3, 5, .... `A=0, B=0xffff`: earlgrey 0, 2, ..., 14, 15, 2, 4, ...; master 0, ..., 14, 15, 14, 12, .... `A=0xc000, B=0x4000` and the reverse: both RTL versions 12, 10, 8, 6, 4, 6, 8, ..., oracle-clean. Sentence violated: "the most extreme value in the duty_cycle sequence is truncated ... All other points in the heartbeat sequence are unaffected by this truncation" (audit: ToO:205-207). | verified for these four configurations. Revision 1 worded it as "heartbeat with `A > B`"; that wording is refuted (Section 4, C6). The six residual configurations of the table above all have `A = 0xffff` or a step that saturates; they were not triaged one by one. |
| D3 | Blink with `X + Y + 1 >= 2^16`: the B phase never occurs. | `earlgrey_1.0.0/rtl/pwm_chan.sv:42-45`: `blink_sum` is `X + Y + 1` truncated to 16 bits. `X=2, Y=0xffff`: constant duty A. Found by the baseline rule on a witness of run 1. Master: separate down-counter per phase. | verified; confirmed by the audit by reading and simulation. |

Oracle parameters for earlgrey, and the rules applied to every earlgrey result:

| Set | Parameters | Meaning |
|---|---|---|
| doc | defaults (`LAT_MIN=LAT_MAX=2`, `EN_LAT=1`) | the documentation |
| impl | `LAT_MIN=LAT_MAX=1`, `EN_LAT=0` | the latencies of the earlgrey implementation (D1) |

1. An earlgrey trace violates the specification only if it violates the specification layer
   under both sets (`ORACLE_EG` in the product machine; `judge_all()` in the validator).
2. Baseline rule: for every witness and every mutant trace the unmodified RTL of the same
   version, with the same configuration and write times, must be oracle-clean (`impl` set for
   earlgrey). Otherwise the trace is not counted.
3. The earlgrey blink search is restricted to `X, Y <= 7` (D3) and the heartbeat search to
   `B > A`, `X <= 3`. The restriction `B > A` does not delimit the region in which the earlgrey
   RTL is clean (D2 occurs in both directions); rule 2 is what excludes D2 and D3 per witness.

### 3.2 Query and classification

1. Query `c_unsound`: `spec_viol && !chk_err`, the violation at least `SETTLE` cycles old, at
   least `MIN_ITEMS` monitor items since (24/6 earlgrey plain; 32/8 otherwise).
2. The cover statement is clocked; the validator drops the one unconstrained last step.
3. Covering item: the first monitor item that can carry evidence of the first violation (the
   first item emitted after the violation cycle `v`, or emitted in `v` at a rising edge). The
   class of an escape is the scoreboard's handling of the covering item.
4. Validation of every witness: Python oracle (all parameter sets); Python checker port; the
   real UVM classes with the witness's write times; agreement of port and real classes on
   `n_items` and `n_compared`; baseline rule.
5. What the cells are. The cells of the partition (not sampled, no item, ignored by a window,
   dropped by a filter, compared) were written by the author from the checker source and from
   prior knowledge (Section 3.4). The search establishes that a cell is non-empty and supplies a
   witness; it does not discover the cells.

### 3.3 Earlgrey: seven mechanisms, nine trigger regions

Citations: `eS` = `artifacts/opentitan_pwm/earlgrey_1.0.0/dv/env/pwm_scoreboard.sv`, `eM` =
`.../pwm_monitor/pwm_monitor.sv`, `eV` = `.../dv/env/seq_lib/pwm_base_vseq.sv`, `eT` =
`.../dv/tb.sv`. "Stage" is the first query that returned a witness of the region. Verdict and
qualification are those of `docs/AUDIT_E05.md`, Section 2.1. Mutant rates: Section 3.7.2.
Every `n_compared > 0` below is an upper bound for the real bench (Section 3.5).

| # | Mechanism | Region | Why the checker does not object | Stage; replay of the witness | Regression reaches it | Verdict | Qualification |
|---|---|---|---|---|---|---|---|
| 1 | Monitor gating (`eM:32-36`) | EG-UNOBSERVED: pin not idle before the `PWM_EN` write | The monitor samples only while `cfg.active`, set after the `PWM_EN` write (`eV:51-56`); the scoreboard acts only on items (`eS:239,242`). | `eg_plain_0`, `eg_real_0`; ACCEPT, n_compared 2 and 0 | yes: every sequence writes `PWM_EN` last | CONFIRMED | The compared items are the legal pulses after the enable; the violating interval is never sampled. |
| 2a | Settle counter, gate `eS:246`, decrement `eS:265` | EG-BLINKX0: `BLINK_PARAM.X = 0`, every mode | `subcycle_cnt` stays 1 outside heartbeat (`eS:37`); `eS:397-399` sets `ignore_state_change = 2` whenever it equals `X+1`, that is before every test at `eS:246`. Nothing is ever compared, at any trace length. | `eg_plain_1`, `eg_real_1`; ACCEPT, n_compared 0 | **yes:** `pwm_smoke_vseq.sv:33-35` (earlgrey) sets `blink.A = 0` (X) with `BlinkEn = 1`; `pwm_perf_vseq.sv:41-42,55-56` draws X from {0xFFFF, 1, 0} bitwise, that is 0 or 1 | CONFIRMED | None. The earlgrey smoke test runs with the output check disabled. |
| 2b | same gate; setters `eS:299,322,335,342,358,368,376` | EG-SETTLEWIN: the two items after each predicted blink or heartbeat state change | The window is set inside `generate_exp_item` and includes the item that triggers the change. | `eg_blink_0`, `eg_htbt_0`; ACCEPT, n_compared 0 | total blindness: no (`eV:77-81` draws X, Y from [1, 65535]). Two unchecked items per transition: yes | CONFIRMED WITH QUALIFICATION | A persistent fault escapes only for `X = 1, Y <= 1`; at `X = Y = 3` the audit's replay rejects. Elsewhere the region hides a deviation confined to two items per transition; no mutant realises that form. The later uncompared items of `eg_blink_0` are due to other filters. |
| 3 | Start window (`eS:35`, `eS:238-240`, `eS:267`) | EG-STARTWIN: deviation confined to the first two items | The first two items are not compared. | `eg_plain_2`, `eg_real_2`; ACCEPT, n_compared 2 and 3 | yes | CONFIRMED WITH QUALIFICATION | The realising mutant holds the pin active through three pulse-cycle boundaries; a constant pin produces no item, so it shows mechanism 7 together with the start window, not a deviation carried by items 0 and 1. The mutant is contrived. The pin-level witnesses carry the region. |
| 4 | Period filter (`eS:248-249`) | EG-PERIOD: an item past the start window with a period other than predicted | The item is dropped without a message. For a persistently wrong period nothing is compared at any length. | `eg_plain_3`, `eg_real_3`; ACCEPT, n_compared 5 and 0 | yes; the bench itself enters the region when the bus clock is faster than the core clock (Section 3.5) | CONFIRMED | Stated by the prior art (C19). |
| 5a | 0% filter (`eS:248`: prediction with `active_cnt = 0` or `inactive_cnt = 0` is not compared) | EG-DC0: the specified duty rounds to 0% and the pin pulses | No comparison while the prediction is 0%. | `eg_plain_6`, `eg_real_5`; ACCEPT, n_compared 0 | **yes:** `pwm_perf_vseq.sv:37-38,52-53` (earlgrey) sets A = B to 0 or 1 | CONFIRMED WITH QUALIFICATION | The earlgrey text also says "Since 0<d<T" (ToO:20; master "0≤d≤T"); under a reading that gives that sentence priority over the MSB formula and "rounded down" (ToO:43-46) a one-beat pulse is not a violation. Stated by the prior art (C18). |
| 5b | same filter; cause: the scoreboard's duty mirror is never written (`eS:41`, no initialiser) | EG-RESETDC: `DUTY_CYCLE.A = B = 0x7fff` | `csr_update` issues no bus write when the value equals the RAL mirror (`csr_utils_pkg.sv:135` at 5f6c2406; `eV:58-61`); the prediction is 0% (`eS:431`). | `eg_plain_5` (tags RESETDC, DC0); ACCEPT with the write omitted (n_compared 0) **and** with the write issued (n_compared 1) | no, except by a directed test: `eV:63-66` draws A and B from [1, 0xFFFF]; probability about 2^-32 per channel | CONFIRMED WITH QUALIFICATION | Not a mechanism of its own. The omission of the write is what the real bench does (audit 5a, by reading; the fields are non-volatile, the mirror after reset is 0x7fff7fff). The stored witness does not discriminate between the two replays; the mutant traces do (audit: REJECT with the write in 3 of 3, ACCEPT without in 87 of 87). The chain `eg_real` ends without `X_RESETDC`; the appearance of the region as a separate stage in `eg_plain` is an effect of the order of the exclusions. |
| 6 | Phase field computed from the period on both sides (`eM:59-61`, `eS:436,444`); `PhaseDelay` stored (`eS:149`), never read; no time reference (`eT:55`) | EG-PHASE: pulses of the specified shape at a wrong position | The covering item is compared and matches. | `eg_plain_4`, `eg_real_4` (tag COMPARED); ACCEPT, n_compared 1 and 2 | position shift: yes. Non-zero `PHASE_DELAY`: by the audit's reading no (`pwm_rand_output_vseq.sv:45` multiplies by the integer expression `2**(-16)`, which is 0); not simulated | CONFIRMED | The solver's witnesses are start-up position errors, not a wrong `PHASE_DELAY`; the attribution to `PHASE_DELAY` rests on the source argument and on the mutant `eg_phase_ignored`. Stated by the prior art (C17) and by `MEMORY.md` P6. |
| 7 | Items only at a transition to the active level (`eM:38-65`); no timeout in `eS` | EG-SILENT: pin constant at either level | No item is ever produced. | `eg_silent_0` (query with `MIN_ITEMS = 0`); ACCEPT, 1 item, n_compared 0 | yes | CONFIRMED | Needed a modified query. |

Totals: 5 CONFIRMED (regions 1, 2a, 4, 6, 7), 4 CONFIRMED WITH QUALIFICATION (2b, 3, 5a, 5b),
0 REFUTED. In six regions nothing is compared (2a; 4 for a persistent period error; 5a; 5b; 7;
2b restricted to `X = 1, Y <= 1`).

Exclusion defines (unchanged): `X_UNOBSERVED` (pin differs from `INVERT` while the monitor does
not sample), `X_BLINKX0` (`blink_x == 0`), `X_RESETDC` (`A = B = 0x7fff`), `X_STARTWIN` (covering
item index 0 or 1), `X_PERIOD` (index >= 2, period differs), `X_DC0` (index >= 2, prediction 0%
or 100%), `X_SETTLEWIN` (index >= 2, both filter conditions pass, not compared), `X_COMPARED`
(covering item compared). `X_UNOBSERVED` excludes a trace pattern; the others state the handling
of the covering item. None supports a completeness statement (Section 3.9).

### 3.4 Comparison with the three PWM statements of arXiv:2611.26588

The paper (verified quotation, `docs/PRIOR_ART_VERIFIED.md` C17 to C19): the scoreboard "never
measures the phase delay, skips pulses with 0% and 100% duty cycles, and silently discards any
pulse whose period differs from the expected one".

Exact account of what was known before the search and what the search contributed:

| Item | Fact |
|---|---|
| Prior knowledge of the author | All three statements were known before the first query: from the task brief and `docs/PRIOR_ART_VERIFIED.md` (C17 to C19), from `MEMORY.md` P6 and `checker_models/FIDELITY.md` E1 to E4 (phase, period filter, 0% filter, `X = 0`), and from the docstring of `harness/replay/replay.py` (period skip, `X = 0`). |
| Queries written without a class-specific term | `eg_plain_0` (the bare query) and every later query of the chains; each adds only exclusions. |
| Exclusion defines written with knowledge of specific source lines | `X_BLINKX0`, `X_RESETDC`: existed before the session. `X_PERIOD`, `X_DC0`: test the two conditions of `eS:248-249`, which the author had read. `X_STARTWIN`: `eS:35,238`. `X_SETTLEWIN`: `eS:246`. `X_COMPARED`: `eS:250`. `X_UNOBSERVED`: `eM:32-36`. All were drafted from the source before the corresponding witness was returned and were enabled one at a time, after the witness. |
| Order of discovery | UNOBSERVED, BLINKX0, STARTWIN, PERIOD (fourth query), COMPARED (fifth), RESETDC, DC0 (seventh). The order is the order in which the author enabled the exclusions; because the cells partition the space, every non-empty cell is returned eventually. |
| Phase | The solver returned a compared-and-matched start-up position error (`eg_plain_4`). The mapping to `PHASE_DELAY` is by argument and by mutant. |
| 0% and 100% | The 0% half is `eg_plain_6`. The 100% half is mapped by the author to EG-SILENT; that needed a different query (`MIN_ITEMS = 0`) and is a monitor property. The scoreboard's own 100% test (`inactive_cnt != 0`, `eS:248`) cannot fire: the predicted active count is `MSB(duty)`, below the number of beats. |
| Constraints of the search | plain mode, `DC_RESN <= 1`, `CLK_DIV = 0`, equal clocks, calibrated oracle. |

Statement that the evidence supports: the three statements of the paper correspond to non-empty
cells of a partition written from the checker source; a witness of each was produced by the
solver without a class-specific query and was accepted by the real classes; the 100% half needed
a modified query. The four mechanisms beyond the paper's sentence are 1 (monitor gating),
2 (settle counter, with its permanent form at `X = 0`), 3 (start window) and 7 (edge-only items).

### 3.5 Earlgrey bus-clock caveat

1. The earlgrey monitor is clocked by the bus clock (`eT:55`). By the audit's reading the bench
   draws the core clock between bus/4 and bus (`pwm_env_cfg.sv:24-25,46-59`, `pwm_env.sv:32-33`);
   the clocks are equal in about one seed in four. The checker port and the replay model the
   two clocks as equal.
2. With a faster bus clock the monitor counts bus cycles and the prediction counts core cycles
   (`eS:429-433`); the periods differ and `eS:249` drops every item.
3. Reproduced in revision 2 (`experiments/e05_eg_clockratio.py --n 20`; integer ratio k emulated
   by repeating every core-clock line k times; 20 configurations of the control region; data
   `results/e05/eg_clockratio.json`):

| Ratio k | Unmodified earlgrey RTL: accepted, n_compared | `eg_duty_half`: accepted, n_compared |
|---|---|---|
| 1 | 20 of 20, 13 to 23 | 0 of 20 |
| 2 | 20 of 20, 0 | 20 of 20, 0 |
| 3 | 20 of 20, 0 | 20 of 20, 0 |

   The audit measured the same on six configurations (n_compared 30 to 34 at ratio 1, 0 at
   ratios 2 and 3; mutant rejected 6 of 6 at ratio 1, accepted 6 of 6 at ratios 2 and 3).
4. Consequence. Every earlgrey "accepted and compared" count of this report is an upper bound on
   what the real bench compares. At unequal clocks no region is lost; regions 1, 3 and 6 lose
   their comparisons and collapse into region 4. The control `eg_ctl_duty` (0 of 200 accepted)
   holds at ratio 1 only. Label: verified in the replay for integer ratios; by reading for the
   real bench (fractional ratio; not simulated).

### 3.6 Master: class table

Citations: `mS` = `artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv`, `mM` =
`.../pwm_monitor/pwm_monitor.sv`, `mT` = `.../dv/tb.sv`, `mV` = `.../seq_lib/pwm_base_vseq.sv`.
Verdict and qualification: `docs/AUDIT_E05.md`, Section 2.2. All master chains carry `X_RESETDC`
(Section 3.8, M11).

| Class | Mechanism | Region | Stage; replay of the witness | Regression reaches it | Verdict | Qualification |
|---|---|---|---|---|---|---|
| M-FULLCYCLE | `active_cycles` is written only at a falling edge (`mM:162`) and not cleared at a rising edge (`mM:163-177`). When a pulse cycle elapses with no edge the idle branch reports `(pulse_cycle_clks - active_cycles, active_cycles)` (`mM:179-195`): the previous pulse's active count, although the pin was active throughout. Every field equals the prediction. | A pulse merged with the next one: one pulse cycle of 100% duty between legal pulses. | `m_plain_2`, `m_real_3`; ACCEPT, n_compared 17 and 16 | yes: any plain configuration | CONFIRMED | The 100% cycle is itself compared and matches (hand trace: audit 6.1; eight pin-level traces with one merged pulse, 8 of 8 accepted). The mutant (alternating merged pulses) is contrived; the pin-level traces carry the finding. A pin stuck active where 0% is specified is rejected (audit: 0 of 6): the defect is the stale count, not a general blindness to 100%. |
| M-UNOBSERVED | The monitor starts at the first `start_cntr` with `cfg.active` (`mM:137-143`); before it only `pwm_prev` is updated (`mM:197-204`). | Pin not idle before the counter start. | `m_plain_0`, `m_real_0`; ACCEPT, n_compared 2 and 7 | yes | CONFIRMED WITH QUALIFICATION | Pin level only; no RTL fault realises it. The compared items are the legal part. |
| M-IGNORED | Gate `mS:375`, `mS:394-402`: while `synchronized` is 0 an item is compared only if `ignore_state_change <= 0`. Armed at 4 by the declaration (`mS:46`), by every `PWM_EN` write (`mS:171`), by every predicted blink transition (`mS:571`). `prev_item` is assigned only after a comparison (`mS:390`), so with permanent re-arming `mS:358` never fires and `synchronized` is never set. | (a) The first four items after `CFG` and after the `PWM_EN` write. (b) Blink with `X <= 3` and `Y <= 3`; heartbeat with `X <= 3` (boundary measured by the audit, Section 2.4 there): no item is ever compared. | `m_plain_1`, `m_real_1`; ACCEPT, n_compared 0 and 10 | (a) yes. (b) **yes:** `pwm_smoke_vseq.sv:19,27` (master) sets `BlinkEn = 1` and `set_blink(.X(0), .Y(0))` | CONFIRMED WITH QUALIFICATION | Revision 1 understated region (b) as `X, Y <= 2`. `m_first_pulse` (a) is contrived. The master smoke test runs with the output check disabled. |
| M-FIRSTACT | (a) The monitor swallows the interval before the first activation (`mM:165-168`). (b) The scoreboard switches to the enabled prediction at the address phase of the `PWM_EN` write (`mS:158-175`). | First pulse after `PWM_EN` late (a) or early, while `en_p = 0` (b). | `m_plain_3` (late), `m_real_2`; ACCEPT, n_compared 15. Early: `results/e05/firstact_early_blink.txt`, `firstact_early_htbt.txt` (pin level, from an aborted run, re-validated: ACCEPT, n_compared 17) | yes | CONFIRMED WITH QUALIFICATION | The mutant `m_first_missing` suppresses pulses through three boundaries; the idle items of that interval fall in the four-item window of M-IGNORED (a), so it does not separate the two classes. The early variant has pin-level witnesses only. |
| M-RESYNC | Until `synchronized` is set, an item that differs from the previous compared item is taken as the DUT's blink transition and the prediction moves to it (`mS:355-364`, `mS:307-330`, window `mS:300-304`). | Blink with `X, Y >= 4`: first transition up to four pulse cycles early. | `m_blink_0`, `m_htbt_0`; ACCEPT, n_compared 17 | yes | CONFIRMED WITH QUALIFICATION | The documentation does not fix the alignment of the blink sequence to the enable (REQ-12d admits five alignments); 45% (report sample) and 40% (audit sample) of the configurations are not violations under every alignment. The mutant constant (3) is tuned to the window. |
| M-START | The checker's time reference is the DUT-reported start pulse `clr_phase_cntr` (`mT:61`, `mM:137-143`). Every pulse of it restarts the measurement (`mM:69-84`: `clk_elapsed = 0`, `first_activation = 1`) and the next rise is swallowed (`mM:165-168`). The scoreboard never sees the pulse; its time appears in no item (hand trace: audit 6.2). | A mid-run restart of the phase counter while `CNTR_EN` stays asserted, with the start pulse repeated: the pulse period is broken at the pin and the broken interval is not reported. | `m_start_0` (query without `HONEST_START`; start pulses at three cycles, one before `cntr_en`); ACCEPT, n_compared 8. Audit, pin level, restart ten pulse cycles into the run: 4 of 7 accepted (n_compared 26 to 34), 3 rejected | needs a design fault that pulses `clr_phase_cntr` | CONFIRMED WITH QUALIFICATION | Mechanism confirmed. **The realisation of revision 1 is refuted:** `m_late_start` delays `CFG` by three flops before the core; the documentation states the latency "in addition to delay of the clock domain crossing" (ToO:144), so a longer synchroniser is conformant and the "violation" exists only relative to the harness signal `cntr_en`. Surviving realisation: the mutant `m_restart` (one spurious clear of the phase counter through the design's own `clr_phase_cntr` net, 301 clocks after the start): 105 of 200 accepted (0.525), all with n_compared > 0; 95 rejected. The mutant is contrived (an injected one-time glitch). |
| M-SUBBEAT | The phase of an item uses an integer division by `CLK_DIV + 1` (`mM:107`). | Every pin event one clock late, `CLK_DIV >= 1`. | none (guided; mutant only) | not applicable | **REFUTED as an escape class; not counted** | The acceptance is reproduced (`m_extra_reg`: 200 of 200 here, 120 of 120 in the audit; 0 at `CLK_DIV = 0`). The violation rests on the oracle's choice `LAT_MAX = 2` (REQ-05). The passage reads "This delay is typical", "exactly one clock cycle", "an additional delay cycle", "in total a minimum two clock delay" (ToO:140-144); "minimum" admits three, and a uniform one-clock shift is unobservable at the documented interface because the CDC delay is unspecified. What survives is an observation about the checker: it enforces the two-clock latency at `CLK_DIV = 0` and not at `CLK_DIV >= 1`. |

Totals: 1 CONFIRMED, 5 CONFIRMED WITH QUALIFICATION, 1 REFUTED. Six classes are counted; they
correspond to six mechanisms, of which the time-reference mechanism (M-START, M-FIRSTACT (a))
has one surviving form.

Exclusion defines (unchanged): `X_UNOBSERVED`, `X_IGNORED` (covering item not compared),
`X_FULLCYCLE` (an item emitted without a rising edge while the pin is active in this and the
previous cycle), `X_FIRSTACT` ((a) covering item compared and first item emitted at a rising
edge; (b) pin active while `en(t-1) = 0`), `X_RESYNC` (blink enabled, covering item compared
while `synchronized` was 0), `HONEST_START`. `X_UNOBSERVED`, `X_FULLCYCLE` and part (b) of
`X_FIRSTACT` exclude trace patterns, not checker decisions; `X_IGNORED` and `X_RESYNC` are
blanket exclusions.

### 3.7 Stage table, mutants, controls

Solver: Yices 2.8.0 (`smtbmc yices`), Yosys 0.71+77, SBY v0.71-7-gb21f778, image
`tapeout-toolchain:20261123`. Benchmark on the first earlgrey query (witness at step 19): Yices
11 s, Bitwuzla 10 s, Z3 4.16.0 (host) had not completed step 19 after 67 s and was stopped. At
most three solver processes ran at a time. Wall times were measured under load averages of 15
to 32. `CLK_DIV = 0` unless `MAX_CLK_DIV` is given. Yosys warnings: 0 in every stage. Provenance:
`eg_plain`, `eg_real`, `eg_silent` from run 1; `eg_blink` from run 2; all others from run 4;
runs 2 and 3 were stopped when the master classification was refined.

```
.venv/bin/python experiments/e05_escapes.py --jobs 3 --timeout 900
.venv/bin/python experiments/e05_escapes.py --controls
.venv/bin/python experiments/e05_mutants.py --n 200 --seed 5
.venv/bin/python experiments/e05_eg_clockratio.py --n 20
.venv/bin/python experiments/e05_escapes.py --tables
```

#### 3.7.1 Stages

"Lead" is the scoreboard lead of the witness in core cycles (`CFG`, `PWM_EN`; "-" = never
written). The realistic range is 3 to 4 (`harness/replay/AUDIT_01.md`). **Witnesses with a lead
of 0 to 2 are outside the realistic range** and do not carry a class by themselves; the evidence
at lead 3 to 4 is the witnesses of the chains `eg_real` and `m_real` and the mutant campaigns.
A terminal "unreached" row proves nothing about the checker (Section 3.9).

| Stage | Defines (base; exclusions) | Parameters | Depth | Result | Wall s | Witness class (all tags) | Real UVM: verdict, n_items, n_compared | Baseline RTL clean | Lead (CFG, PWM_EN) |
|---|---|---|---|---|---|---|---|---|---|
| `eg_blink_0` | BLINK_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_BLINKX=7 MAX_BLINKY=7 | 52 | reached, step 43 | 47 | SETTLEWIN (SETTLEWIN) | ACCEPT, 14, 0 | True | 1, 0 |
| `eg_blink_1` | BLINK_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 X_SETTLEWIN | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_BLINKX=7 MAX_BLINKY=7 | 52 | unreached, unreached through step 51 | 54 | none | n/a | n/a | n/a |
| `eg_blink_cmp_0` | BLINK_ONLY ORACLE_EG X_PHASE; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_RESETDC X_DC0 X_SETTLEWIN | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_BLINKX=7 MAX_BLINKY=7 | 48 | reached, step 43 | 272 | COMPARED (COMPARED) | ACCEPT, 10, 1 | True | 2, 0 |
| `eg_div1_0` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_CLK_DIV=1 MAX_DC_RESN=0 | 56 | unreached, unreached through step 55 | 270 | none | n/a | n/a | n/a |
| `eg_htbt_0` | HTBT_ONLY HTBT_UP ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_BLINKX=3 | 52 | reached, step 43 | 69 | SETTLEWIN (SETTLEWIN) | ACCEPT, 14, 0 | True | 2, 0 |
| `eg_htbt_1` | HTBT_ONLY HTBT_UP ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 X_SETTLEWIN | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_BLINKX=3 | 52 | unreached, unreached through step 51 | 88 | none | n/a | n/a | n/a |
| `eg_plain_0` | PLAIN_ONLY ORACLE_EG; none | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 27 | 45 | UNOBSERVED (UNOBSERVED, STARTWIN) | ACCEPT, 6, 2 | True | 2, 2 |
| `eg_plain_1` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 32 | 46 | BLINKX0 (BLINKX0, STARTWIN) | ACCEPT, 6, 0 | True | 2, 2 |
| `eg_plain_2` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 32 | 140 | STARTWIN (STARTWIN) | ACCEPT, 6, 2 | True | 2, 2 |
| `eg_plain_3` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 35 | 147 | PERIOD (PERIOD) | ACCEPT, 8, 5 | True | 1, 0 |
| `eg_plain_4` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 35 | 139 | COMPARED (COMPARED) | ACCEPT, 8, 1 | True | 2, 0 |
| `eg_plain_5` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 35 | 115 | RESETDC (RESETDC, DC0) | ACCEPT, 8, 0 | True | 2, 0 |
| `eg_plain_6` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | reached, step 37 | 84 | DC0 (DC0) | ACCEPT, 9, 0 | True | 0, 1 |
| `eg_plain_7` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 | 56 | unreached, unreached through step 55 | 761 | none | n/a | n/a | n/a |
| `eg_real_0` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; none | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | reached, step 27 | 42 | UNOBSERVED (UNOBSERVED, BLINKX0, STARTWIN) | ACCEPT, 7, 0 | True | 3, 4 |
| `eg_real_1` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; X_UNOBSERVED | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | reached, step 32 | 45 | BLINKX0 (BLINKX0, STARTWIN) | ACCEPT, 6, 0 | True | 3, 4 |
| `eg_real_2` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; X_UNOBSERVED X_BLINKX0 | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | reached, step 32 | 131 | STARTWIN (STARTWIN) | ACCEPT, 6, 3 | True | 3, 4 |
| `eg_real_3` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; X_UNOBSERVED X_BLINKX0 X_STARTWIN | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | reached, step 39 | 181 | PERIOD (PERIOD) | ACCEPT, 10, 0 | True | 3, 3 |
| `eg_real_4` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | reached, step 39 | 146 | COMPARED (COMPARED) | ACCEPT, 9, 2 | True | 3, 3 |
| `eg_real_5` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | reached, step 40 | 122 | DC0 (DC0) | ACCEPT, 12, 0 | True | 3, 4 |
| `eg_real_6` | PLAIN_ONLY ORACLE_EG EN_AFTER_CNTR; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_DC0 | SETTLE=24 MIN_ITEMS=6 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 56 | unreached, unreached through step 55 | 709 | none | n/a | n/a | n/a |
| `eg_silent_0` | PLAIN_ONLY ORACLE_EG; X_UNOBSERVED X_BLINKX0 X_STARTWIN X_PERIOD X_COMPARED X_RESETDC X_DC0 | SETTLE=24 MIN_ITEMS=0 MAX_DC_RESN=1 | 48 | reached, step 33 | 34 | SILENT (SILENT) | ACCEPT, 1, 0 | True | 0, 0 |
| `m_blink_0` | BLINK_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 56 | reached, step 50 | 146 | RESYNC (RESYNC) | ACCEPT, 21, 17 | True | 1, 0 |
| `m_blink_1` | BLINK_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT X_RESYNC | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 56 | unreached, unreached through step 55 | 368 | none | n/a | n/a | n/a |
| `m_div1_0` | PLAIN_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MAX_CLK_DIV=1 MAX_DC_RESN=0 | 60 | unreached, unreached through step 59 | 472 | none | n/a | n/a | n/a |
| `m_htbt_0` | HTBT_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 56 | reached, step 50 | 131 | RESYNC (RESYNC) | ACCEPT, 21, 17 | True | 1, 0 |
| `m_htbt_1` | HTBT_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT X_RESYNC | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 56 | unreached, unreached through step 55 | 253 | none | n/a | n/a | n/a |
| `m_plain_0` | PLAIN_ONLY HONEST_START X_RESETDC; none | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | reached, step 35 | 47 | UNOBSERVED (UNOBSERVED, IGNORED) | ACCEPT, 9, 2 | True | 1, 2 |
| `m_plain_1` | PLAIN_ONLY HONEST_START X_RESETDC; X_UNOBSERVED | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | reached, step 40 | 56 | IGNORED (IGNORED) | ACCEPT, 8, 0 | True | 0, 0 |
| `m_plain_2` | PLAIN_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | reached, step 49 | 109 | FULLCYCLE (FULLCYCLE) | ACCEPT, 21, 17 | True | 1, 0 |
| `m_plain_3` | PLAIN_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | reached, step 50 | 128 | FIRSTACT (FIRSTACT) | ACCEPT, 19, 15 | True | 0, 2 |
| `m_plain_4` | PLAIN_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | unreached, unreached through step 59 | 690 | none | n/a | n/a | n/a |
| `m_real_0` | PLAIN_ONLY HONEST_START X_RESETDC EN_AFTER_CNTR; none | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 60 | reached, step 35 | 43 | UNOBSERVED (UNOBSERVED, IGNORED) | ACCEPT, 11, 7 | True | 3, - |
| `m_real_1` | PLAIN_ONLY HONEST_START X_RESETDC EN_AFTER_CNTR; X_UNOBSERVED | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 60 | reached, step 43 | 56 | IGNORED (IGNORED) | ACCEPT, 17, 10 | True | 3, 3 |
| `m_real_2` | PLAIN_ONLY HONEST_START X_RESETDC EN_AFTER_CNTR; X_UNOBSERVED X_IGNORED | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 60 | reached, step 53 | 128 | FIRSTACT (FIRSTACT) | ACCEPT, 19, 15 | True | 3, 4 |
| `m_real_3` | PLAIN_ONLY HONEST_START X_RESETDC EN_AFTER_CNTR; X_UNOBSERVED X_IGNORED X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 60 | reached, step 53 | 125 | FULLCYCLE (FULLCYCLE) | ACCEPT, 20, 16 | True | 3, 4 |
| `m_real_4` | PLAIN_ONLY HONEST_START X_RESETDC EN_AFTER_CNTR; X_UNOBSERVED X_IGNORED X_FIRSTACT X_FULLCYCLE | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 MIN_SKEW=3 MAX_SKEW=4 | 60 | unreached, unreached through step 59 | 299 | none | n/a | n/a | n/a |
| `m_resetdc_0` | PLAIN_ONLY HONEST_START; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 52 | unreached, unreached through step 51 | 124 | none | n/a | n/a | n/a |
| `m_silent_0` | PLAIN_ONLY HONEST_START X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=0 MAX_DC_RESN=1 | 52 | unreached, unreached through step 51 | 132 | none | n/a | n/a | n/a |
| `m_start_0` | PLAIN_ONLY X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | reached, step 48 | 98 | START (START, COMPARED) | ACCEPT, 12, 8 | True | 2, 0 |
| `m_start_1` | PLAIN_ONLY X_RESETDC; X_UNOBSERVED X_IGNORED X_FULLCYCLE X_FIRSTACT HONEST_START | SETTLE=32 MIN_ITEMS=8 MAX_DC_RESN=1 | 60 | unreached, unreached through step 59 | 667 | none | n/a | n/a | n/a |

#### 3.7.2 Mutants: plausibility and both measurements

Report: 200 random configurations per campaign (`e05_mutants.py`, seed 5). Audit: 120 fresh
configurations (`build/audit_e05/camp.py`, seed 905). Both enforce three conditions per run: the
unmodified RTL is oracle-clean and accepted by the real classes; the mutant violates the
specification layer under every parameter set ("flagged"); the real classes are replayed at lead
3 or 4 with `PWM_EN` after `CNTR_EN`. Rate = accepted / flagged.

| Campaign | Region or class | Mutant and fault | Kind | Report: flagged, accepted, with n_compared > 0, rate | Audit: flagged, accepted, rate |
|---|---|---|---|---|---|
| `eg_unobserved` | EG-UNOBSERVED | `eg_en_ignored`: enable no longer gates the comparator | plausible single fault | 185, 179, 163, 0.968 | 112, 110, 0.982 |
| `eg_blinkx0` | EG-BLINKX0 | `eg_duty_half`: duty shifted right by one | plausible single fault | 200, 200, 0, 1.0 | 120, 120, 1.0 |
| `eg_resetdc` | EG-RESETDC | `eg_duty_half` (write omitted) | plausible single fault | 152, 152, 0, 1.0 | 87, 87, 1.0 |
| `eg_startwin` | EG-STARTWIN | `eg_first_pulse`: state machine, pin active to the third boundary | **contrived (window-fitted state machine)** | 176, 176, 176, 1.0 | 109, 109, 1.0 |
| `eg_period` | EG-PERIOD | `eg_period`: beat one clock too long | plausible single fault | 200, 200, 0, 1.0 | 120, 120, 1.0 |
| `eg_dc0` | EG-DC0 | `eg_min_pulse`: 0% rounded up to one beat | plausible single fault | 200, 200, 0, 1.0 | 120, 120, 1.0 |
| `eg_phase` | EG-PHASE | `eg_phase_ignored`: phase delay forced to 0 | plausible single fault | 179, 179, 179, 1.0 | 112, 112, 1.0 |
| `eg_settlewin` | EG-SETTLEWIN, `X = 1, Y <= 1` | `eg_duty_half` | plausible single fault | 200, 200, 0, 1.0 | 120, 120, 1.0 |
| `eg_silent0`, `eg_silent1` | EG-SILENT | `eg_stuck0`, `eg_stuck1`: output stuck | plausible single fault | 200, 200, 0, 1.0 each | 120, 120, 1.0 each |
| `eg_ctl_duty` | control | `eg_duty_half`, `X != 0` | plausible single fault | 200, 0, 0, 0.0 | 120, 0, 0.0 |
| `m_blindstart_en` | M-IGNORED (a) | `m_en_ignored` | plausible single fault | 200, 200, 200, 1.0 | 120, 120, 1.0 |
| `m_blindstart_fp` | M-IGNORED (a) | `m_first_pulse`: state machine | **contrived (window-fitted state machine)** | 184, 155, 155, 0.842 | 108, 81, **0.750** |
| `m_firstact_late` | M-FIRSTACT (a) | `m_first_missing`: state machine | **contrived (window-fitted state machine)** | 200, 192, 192, 0.960 | 120, 117, 0.975 |
| `m_fullcycle` | M-FULLCYCLE | `m_fullcycle`: every second inactive interval driven active | **contrived (window-fitted state machine)** | 200, 200, 200, 1.0 | 120, 120, 1.0 |
| `m_resync` | M-RESYNC | `m_blink_short`: first A phase three pulse cycles short | **contrived (tuned constant)** | 110, 78, 78, 0.709 (90 of 200 not flagged) | 72, 50, **0.694** (48 of 120 not flagged) |
| `m_blink_small`, `m_blink_small_s0` | M-IGNORED (b), `X, Y <= 3` | `m_duty_half`, `m_stuck0` | plausible single fault | at `X, Y <= 3`: 198, 198, 0, 1.0 and 200, 200, 0, 1.0 | 119, 119 and 120, 120 at `X, Y <= 2`: 1.0; boundary sweep `X, Y <= 3`: accepted, baseline n_compared 0 |
| `m_start_restart` | M-START (restart) | `m_restart`: one spurious clear of the phase counter | **contrived (injected one-time glitch)** | 200, 105, 105, **0.525** | not measured (mutant added after the audit); pin level 4 of 7 |
| `m_late_start` | none (refuted realisation) | `m_late_start`: `CFG` delayed three flops | not a fault at the documented interface | 197, 196, 160, 0.995 | 116, 116, 1.0 |
| `m_subbeat` | none (refuted class) | `m_extra_reg`: second output register | plausible change; not a violation under every reading | 200, 200, 200, 1.0 | 120, 120, 1.0 |
| `m_ctl_subbeat_div0`, `m_ctl_blink_large`, `m_ctl_duty`, `m_ctl_phase`, `m_ctl_stuck0` | controls | as named | plausible single fault | 200, 0, 0, 0.0 each | 120, 0, 0.0 each |
| `m_resetdc` | M11 (not counted) | `m_stuck0` | plausible single fault | 151, 0, 0, 0.0 | 89, 0, 0.0 |
| `m_ctl_en_ignored_late` | boundary probe | `m_en_ignored`, `PWM_EN` 6 to 10 periods late | plausible single fault | 42 valid, 25 accepted | 19 valid, 6 accepted |

1. The four state machines (`eg_first_pulse`, `m_first_pulse`, `m_first_missing`, `m_fullcycle`),
   the tuned constant (`m_blink_short`) and the injected glitch (`m_restart`) demonstrate that
   some RTL reaches the region. They do not demonstrate that a natural fault escapes.
2. `m_ctl_en_ignored_late`: the checker rejects the unmodified RTL in 158 of 200 (report) and 101
   of 120 (audit) configurations, which is the false alarm of `docs/RESULTS_E02.md`. The sample
   of valid runs is too small for a rate.
3. Side observation, not pursued: the earlgrey checker rejects the unmodified earlgrey RTL in 11
   of 200 (report) and 5 of 120 (audit) configurations of `eg_unobserved`.

#### 3.7.3 Soundness controls

Each control restricts the query to one cell and runs it on the audited port ("live", must be
reached) and on a copy of the port with one filter removed (`build/formal/esc_control_models/`,
must be unreached). Copy 1: `pwm_checker_eg.sv` without the term `i_per == e_per` of `eS:249`.
Copy 2: `pwm_checker_master.sv` with the condition of `mS:375` replaced by true.

| Control | Checker models | Defines | Depth | Expected | Result | Wall s | OK |
|---|---|---|---|---|---|---|---|
| `ctl_eg_period_live` | live | PLAIN_ONLY ORACLE_EG X_UNOBSERVED X_BLINKX0 X_RESETDC REQ_PERIOD | 44 | reached | reached, step 35 | 120 | True |
| `ctl_eg_period_nofilter` | build/formal/esc_control_models | PLAIN_ONLY ORACLE_EG X_UNOBSERVED X_BLINKX0 X_RESETDC REQ_PERIOD | 44 | unreached | unreached, unreached through step 43 | 230 | True |
| `ctl_m_ignored_live` | live | PLAIN_ONLY HONEST_START X_RESETDC X_UNOBSERVED REQ_IGNORED | 48 | reached | reached, step 40 | 48 | True |
| `ctl_m_ignored_nowindow` | build/formal/esc_control_models | PLAIN_ONLY HONEST_START X_RESETDC X_UNOBSERVED REQ_IGNORED | 48 | unreached | unreached, unreached through step 47 | 35 | True |

The first attempt of the earlgrey control failed (`results/e05/controls_first_attempt.*`): the
query was reached on the copy at step 36, because `REQ_PERIOD` admitted covering items to which
the 0% filter also applies. The query was narrowed after the failure (`fper_d && !fdc_d`) and
applied to the live model and the copy alike. Limits: each control tests the sensitivity of the
encoding to one filter; it says nothing about completeness.

### 3.8 Hypotheses of `checker_models/FIDELITY.md`, and replay disagreements

| Hypothesis | Verdict | Evidence |
|---|---|---|
| M1 never compares with small blink counts | confirmed; region `X <= 3` and `Y <= 3` (heartbeat `X <= 3`) | M-IGNORED (b); the master smoke test lies in the region |
| M2 blind start | confirmed with qualification | M-IGNORED (a) |
| M3 resync absorbs deviations | confirmed with qualification | M-RESYNC |
| M4 trusts the DUT's start pulse | mechanism confirmed; late-start realisation refuted; restart form: Section 3.6 | M-START |
| M11 `DUTY_CYCLE` left at reset | not counted | The port accepts a stuck-inactive output; the replay rejects (0 of 151, audit 0 of 89). The replay holds `rst_n` low from time 0 and executes the reset branch `mS:410-431`. By the audit's reading (5b) the port is the faithful side for a single-reset run of the real bench: the branch does not execute there, the scoreboard predicts 0% against a DUT at 50%, correct RTL is rejected and a stuck-inactive output is accepted. Not executed on the real bench. Region probability about 2^-32. |

| # | Observation | Cause | Disposition |
|---|---|---|---|
| I1 | First master witness: Python port and real classes reject, SV port accepts. | Clocked cover; one unconstrained last step. | Validator drops the last step. |
| I2 | Earlgrey mutant traces with `A = B = 0x7fff` are rejected by the replay with the `DUTY_CYCLE` write issued and accepted with it omitted. The stored witness `eg_plain_5` is accepted both ways (n_compared 1 and 0). | `replay.py` always issues the write; the real bench does not (`csr_utils_pkg.sv:135`). | Replay with the write omitted is the faithful one. Revision 1 stated that the witness is rejected with the write; that is false (C5). |
| I3 | The "phase" witness of the first exploratory chain changed class under the calibrated oracle. | It exploited D1. | Earlgrey chains rerun with `ORACLE_EG`. |
| I4 | `m_real_0` (run 1): real classes reject. | Witness never writes `PWM_EN`; the validator let `replay.py` choose a write time. | Validator places the write beyond the trace. ACCEPT. |
| I5 | `eg_blink_0` (run 1): baseline not oracle-clean. | D3. | Region restricted. |
| I6 | A campaign crashed on a truncated trace file. | `run_rtl.py` default output file is shared between processes. | Private output files; campaigns rerun. |

### 3.9 Completeness: no bounded guarantee

1. **No bounded guarantee exists for the escape direction.** The enumeration establishes that
   each listed cell is non-empty, with a witness accepted by the real classes in the reduced
   replay environment. It establishes neither that the list is complete, nor that it is complete
   within the stated depth and configuration space.
2. Reason 1: the partition is exhaustive by construction. The cells are the possible handlings
   of the covering item; a chain that excludes every cell ends unreached whatever the checker
   does. The terminal results `eg_plain_7`, `eg_real_6`, `eg_blink_1`, `eg_htbt_1` prove nothing.
3. Reason 2: the master chains that end unreached without `X_COMPARED` (`m_plain_4`, `m_real_4`,
   `m_blink_1`, `m_htbt_1`, `m_silent_0`, `m_div1_0`) were presented in revision 1 as bounded
   statements. That is withdrawn. The oracle is sticky and only the first violation is
   classified, so every exclusion removes all traces that begin with an excluded pattern,
   including traces with a later, independent, compared-and-matched violation. `X_IGNORED` and
   `X_RESYNC` are blanket exclusions; `X_UNOBSERVED`, `X_FULLCYCLE` and part (b) of `X_FIRSTACT`
   exclude trace patterns.
4. Direct evidence: `m_div1_0` is unreached through step 59 in the space `CLK_DIV <= 1`, in which
   the mutant `m_extra_reg` yields traces that the oracle (with `LAT_MAX = 2`) flags and the real
   classes accept in 200 of 200 configurations. On the oracle's own definition of a violation an
   unreached result of these chains does not imply the absence of escapes in the stated space.
5. Reason 3: the regions were sampled, not derived (M-IGNORED (b) was stated as `X, Y <= 2` and
   is `X, Y <= 3`), and the earlgrey clock ratio lies outside the model.
6. Query design that a bounded guarantee would need: (a) no exclusion by trace pattern or by
   first violation; instead a non-sticky oracle, or an oracle re-armed after each checker window
   closes, so that the query asks for a violation that the checker has had a full opportunity to
   compare; (b) exclusions expressed as proved properties of the checker (for example "every
   item past the windows whose fields differ from the prediction raises an error", proved by
   induction on the port) rather than as assumptions on the witness; (c) a liveness-style
   obligation in place of `SETTLE`/`MIN_ITEMS` (the checker compares within N items of any
   deviation), checked by k-induction; (d) the admissible readings of the latency and of the
   blink alignment as oracle parameters quantified in the query, so that an unreached result is
   not an artefact of one reading; (e) the bus-to-core clock ratio in the model for earlgrey.
   None of this exists.

### 3.10 Result list

| # | Result | Label | Evidence |
|---|---|---|---|
| R1 | Earlgrey RTL deviations D2 (heartbeat after saturation, both directions) and D3 (blink, `X+Y+1 >= 2^16`); both corrected on master. D1 (no output register) is confirmed and is prior art. | verified | Section 3.1 |
| R2 | Earlgrey checker: seven mechanisms, nine trigger regions; 5 confirmed, 4 confirmed with qualification. Each region has a witness accepted by the real classes. Eight of the nine campaigns use a plausible single-fault mutant; `eg_first_pulse` is contrived. | verified (replay); verdicts per audit | Sections 3.3, 3.7 |
| R3 | The paper's three statements correspond to non-empty cells of a partition written from the checker source; a witness of each was produced without a class-specific query and accepted by the real classes; the 100% half needed a modified query. | verified | Section 3.4 |
| R4 | Master checker: six classes counted; M-FULLCYCLE confirmed; M-UNOBSERVED, M-IGNORED, M-FIRSTACT, M-RESYNC, M-START confirmed with qualification. Mutants for M-FULLCYCLE, M-FIRSTACT, M-RESYNC, M-START and one of M-IGNORED (a) are contrived. | verified (replay); verdicts per audit | Sections 3.6, 3.7 |
| R5 | M-FULLCYCLE: a pulse cycle of 100% duty between legal pulses is reported with the previous pulse's active count and is compared and matched. | verified | `m_plain_2`, `m_real_3`; audit hand trace and 8 of 8 pin-level traces |
| R6 | Both smoke tests lie in regions where nothing is compared: earlgrey `X = 0` (`pwm_smoke_vseq.sv:33-35`), master blink `X = Y = 0` (`pwm_smoke_vseq.sv:19,27`). | verified by reading the sequences and by replay of the regions; the real bench was not run | Sections 3.3, 3.6 |
| R7 | With the bus clock 2 or 3 times the core clock the earlgrey scoreboard compares nothing; a halved duty is accepted 20 of 20. | verified in the replay (integer ratio) | Section 3.5 |
| R8 | M-SUBBEAT is refuted as an escape class. Observation retained: the master checker enforces the two-clock latency at `CLK_DIV = 0` and not at `CLK_DIV >= 1`. | verified (acceptance); refutation per audit | Section 3.6 |
| R9 | No bounded guarantee for the escape direction. | verified | Section 3.9 |

## 4. Corrections to earlier claims

Corrections to revision 1 of this report (all required by `docs/AUDIT_E05.md`, Section 8), then
corrections to other documents.

| # | Earlier claim | Correction | Evidence |
|---|---|---|---|
| C1 | Rev. 1 status, R2: "nine escape classes" (earlgrey). | Nine trigger regions of seven mechanisms; EG-RESETDC is the 0% filter with another trigger, EG-SETTLEWIN shares its gate with EG-BLINKX0. Per-region verdicts added. | Section 3.3; audit 3.1 |
| C2 | Rev. 1 R2, R4: every class "realised by an RTL mutant". | Four mutants are window-fitted state machines, one has a tuned constant, the new one is an injected glitch; labelled contrived. | Section 3.7.2 |
| C3 | Rev. 1 Section 3.4, R3: "All three are rediscovered without guidance." | Replaced by the exact account of prior knowledge and of which defines were written from which source lines. | Section 3.4 |
| C4 | Rev. 1 Section 3.1, R1: D1 presented as a finding, prior art labelled secondhand. | D1 is confirmed and is stated by the prior art as a verified quotation (`PRIOR_ART_VERIFIED.md:279-281`). | Section 3.1 |
| C5 | Rev. 1 Section 3.3 and I2: "with the write issued the replay rejects" (EG-RESETDC witness); citation `csr_utils_pkg.sv:137`. | False for the stored witness (accepted both ways); true for mutant traces. Line 135 at the earlgrey commit. Reachability about 2^-32. The omission matches the real bench. | `results/e05/eg_plain_5_witnesses.json` (`replay_with_duty_write: ACCEPT`); audit 5a |
| C6 | Rev. 1 D2: "heartbeat with `A > B` ... does not reverse"; rule 3 "`B > A` where the baseline is clean". | The deviation occurs after 16-bit saturation in both directions; without saturation the reversal is correct. `B > A` does not delimit the clean region. | Section 3.1 (re-verified) |
| C7 | Rev. 1 M-IGNORED (b): blink `X, Y <= 2`. | `X <= 3` and `Y <= 3`; heartbeat `X <= 3`. The master smoke test is inside. | audit 2.4; campaigns rerun at `X, Y <= 3` |
| C8 | Rev. 1 M-START: realised by `m_late_start`, 196 of 197. | `m_late_start` is not a documentation violation under every reading. The class is restated as the time-reference mechanism in the restart form; new mutant `m_restart`. | Section 3.6 |
| C9 | Rev. 1 M-SUBBEAT, R8: an escape class. | Refuted; withdrawn from the count; kept as an observation. | Section 3.6 |
| C10 | Rev. 1 Sections 3.2 and 3.5: "bounded statements that no further compared-and-matched escape exists". | Withdrawn. No bounded guarantee exists. | Section 3.9 |
| C11 | Rev. 1 mutant table: report rates only. | Both measurements; `m_blindstart_fp` is 0.75 on the audit sample; the boundary probe has no rate. | Section 3.7.2 |
| C12 | Rev. 1 open items 5 and 7 (regression reach; earlgrey clock ratio) "not established" / "not checked". | Resolved by reading (audit) and, for the ratio, reproduced in the replay. Every earlgrey `n_compared` is an upper bound. | Sections 3.3, 3.5, 3.6 |
| C13 | Rev. 1 M11: "which of them matches the real bench is not established". | By the audit's reading the port is the faithful side for a single-reset run. Still not counted. | Section 3.8 |
| C14 | `results/e05/m_blink_1_*`, `m_htbt_1_*`: witness files of aborted runs for stages reported as unreached. | Renamed `firstact_early_blink.txt`, `firstact_early_htbt.txt`; re-validated (`firstact_early_witnesses.json`): early variant of M-FIRSTACT. | Section 3.6 |
| C15 | Rev. 1 stage table: no lead. | Lead column added; witnesses at lead 0 to 2 marked as outside the realistic range. | Section 3.7.1 |
| C16 | Headers of `eg_first_pulse`, `m_first_pulse`: "first pulse-cycle boundary". | "third pulse-cycle boundary", as the code counts. | `rtl_harness/mutants/*/pwm_chan.sv`, line 1 |
| C17 | `checker_models/FIDELITY.md` 6, M7 (idle path: phase drift only). | The idle path reports a stale active count for a fully active pulse cycle (M-FULLCYCLE). | Section 3.6 |
| C18 | `harness/INTERFACE.md`, "Queries": the unsound query holds "at the final step". | With a clocked cover it holds at the step before the last step of the witness. | I1 |
| C19 | Oracle defaults applied to earlgrey without calibration. | The documentation parameters flag 164 and 172 of 300 unmodified earlgrey traces (D1). Earlgrey verdicts require both parameter sets. | Section 3.1 |

Points of the audit examined and not adopted without remark:

| # | Audit statement | Remark | Evidence |
|---|---|---|---|
| A1 | Section 8, item 14: "the class evidence at lead 3 to 4 is the mutant campaigns". | Incomplete: the chains `eg_real` and `m_real` were run with `MIN_SKEW=3 MAX_SKEW=4`, and their witnesses have lead 3 to 4 (earlgrey: UNOBSERVED, BLINKX0, STARTWIN, PERIOD, COMPARED, DC0; master: UNOBSERVED, IGNORED, FIRSTACT, FULLCYCLE). The remark of the audit holds for SETTLEWIN, SILENT, RESYNC and START. | lead column of Section 3.7.1 |

No other statement of the audit is disputed. D2, the clock-ratio emulation and the stored-witness
replay of EG-RESETDC were re-checked here and agree with the audit.

## 5. Claims a paper may make

Copied in substance from `docs/AUDIT_E05.md`, Section 7, with the measurements of revision 2.

1. Earlgrey PWM checker (5f6c2406), reduced replay environment, equal clocks: seven distinct
   mechanisms (nine trigger regions) by which pin behaviour that violates the documentation is
   accepted by the unmodified monitor and scoreboard. Three are stated by arXiv:2611.26588
   (period filter, 0% filter, phase); four are additional (monitor gating before the enable,
   edge-only item generation, start window, settle counter with its permanent form at `X = 0`).
2. In six of the nine regions nothing is compared, and by source reading nothing is compared at
   any trace length (EG-BLINKX0; EG-PERIOD for a persistent period error; EG-DC0; EG-RESETDC;
   EG-SILENT; EG-SETTLEWIN restricted to `X = 1`, `Y <= 1`). Two regions are entered by named
   regression sequences: `pwm_smoke_vseq` (`X = 0`) and `pwm_perf_vseq` (duty 0 or 1). By source
   reading, with the bus clock faster than the core clock (about three seeds in four) the
   earlgrey scoreboard compares nothing in any sequence; reproduced in the replay with integer
   ratios 2 and 3 (20 of 20 configurations here, 6 of 6 in the audit); not run on the real bench.
3. Master PWM checker (d19cc6e4): a monitor defect by which a pulse cycle of 100% duty between
   legal pulses is reported with the previous pulse's active count and is compared and matched
   (M-FULLCYCLE); confirmed by hand trace, by eight pin-level traces and by an RTL mutant.
4. Master: with blink enabled and `X <= 3`, `Y <= 3` (heartbeat: `X <= 3`) no item is compared;
   a halved duty and a stuck output are accepted; `pwm_smoke_vseq` is in the region.
5. Master: the start window (four items), the unsampled interval before the counter start, the
   position of the first pulse after the enable and the first blink transition are unchecked,
   each with the qualification of Section 3.6; acceptance rates 0.69 to 1.0 on fresh samples.
6. Master: the checker's time reference is a DUT-internal pulse; a mid-run counter restart that
   repeats the pulse is accepted in part of the cases (pin level: 4 of 7 in the audit; mutant
   `m_restart`: 105 of 200). No statement about a late start or a one-clock latency is supported
   as a documentation violation.
7. Earlgrey RTL against documentation: D3 (blink, `X + Y + 1 >= 2^16`) and the narrowed D2
   (heartbeat reversal after 16-bit saturation, both directions); both are corrected on master.
   D1 is prior art.
8. No completeness claim and no bounded guarantee for the escape direction.
9. Every claim carries: reduced replay environment; one channel; static configuration; one rise
   of `CNTR_EN` and of `PWM_EN`; the oracle (revision 2) is not independently audited, and the
   violated sentence was checked by the audit for the classes of its Section 2 only.

## 6. Open items

1. Not yet established: any completeness statement. Required: the query design of Section 3.9,
   item 6.
2. Not yet established: acceptance on the full OpenTitan bench for any class. Required: a run
   with a commercial simulator, or a replay environment with `pwm_reg_top`, both clocks and the
   real reset sequence.
3. Not yet established: escapes beyond `DC_RESN <= 1`, `CLK_DIV <= 1`, depth 48 to 60, one
   channel, static configuration, one rise of `CNTR_EN` and `PWM_EN`.
4. Not yet established: the content of the compared-and-matched cell of the earlgrey checker in
   blink and heartbeat modes beyond position errors (`eg_blink_cmp_0` returned one more position
   error; `X_PHASE` does not separate the two).
5. Not yet established: a realisation of M-UNOBSERVED, of the early variant of M-FIRSTACT and of
   the two-items-per-transition form of EG-SETTLEWIN by an RTL fault; a natural single fault for
   M-FULLCYCLE, M-RESYNC and M-START.
6. Not yet established: EG-PHASE with a non-zero `PHASE_DELAY` in the regression (by the audit's
   reading the random sequence writes 0; not simulated).
7. Not checked: the six residual D2 configurations one by one; the "`PWM_EN` written before
   `CFG`" bus order (the harness assumes `CFG` first; the core-domain `PWM_EN` may precede
   `CNTR_EN` by at most the lead).
8. Not done: independent audit of the oracle's reading of ToO:140-144 (`LAT_MAX`), on which
   M-SUBBEAT and the late-start question depend.

## 7. Next steps

1. Lead: decide the oracle's latency reading (`LAT_MAX`) and the blink-alignment set, record the
   decision in `spec/`, and rerun E01 and the affected E05 campaigns. Completion: the decision
   and its documentary basis in `spec/ambiguities.md`.
2. Lead: update `README.md` Section 4 and `MEMORY.md` (pitfalls: D1 to D3; shared default output
   of `run_rtl.py`; clocked cover leaves one free step; replay executes the reset branch;
   earlgrey monitor on the bus clock; both smoke tests in blind regions).
3. Replay-engine owner: options to omit skipped `csr_update` writes, to start with `rst_n` at X,
   and to clock the earlgrey monitor at a ratio. Completion: EG-RESETDC, M11 and Section 3.5
   decided without workarounds.
4. E05 owner: implement the query design of Section 3.9, item 6, starting with the non-sticky
   oracle. Completion: one master chain that ends unreached without any trace-pattern exclusion,
   or a counterexample.
5. Bench owner: derive graded tasks from the witnesses of the five confirmed earlgrey regions and
   of M-FULLCYCLE. Completion: one validated task per region.
