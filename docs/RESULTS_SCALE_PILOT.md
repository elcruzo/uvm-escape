# Session report: pilot of the ESCAPE corpus (mutant campaign on PWM and PATTGEN, both versions)

Date: 2026-11-24. Author: scale agent (subagent of the lead). Commit range: uncommitted.
Revision 3, after the re-audit `docs/AUDIT_SCALE_PILOT_02.md` (verdict on revision 2: fit after 13
listed corrections; labels re-derived 163 of 163; "the corrections concern what the labels are
said to mean, not how they are computed"). **Revision 3 is unaudited.** Earlier revisions:
`results/scale_pilot/RESULTS_SCALE_PILOT_revision1.md.txt`, `_revision2.md.txt`. The session was
closed by the owner before all work items were done; Section 2 states what was not run.

Data of this revision: `../uvm-escape-data/pilot_v2_r3/`, the runs of `pilot_v2` re-labelled at
label revision 3 from their stored traces (`tools/scale/relabel.py`); no run of the pilot was
simulated again; the only new simulation is the initial-value control. `pilot_v2` and its tables
(`results/scale_pilot/*_pilot_v2.*`) are unchanged.

## 0. Lead table

No denominator is "the" rate. An escape here is an accepted trace that violates the documentation
oracle, with a clean and accepted baseline, with a compared item at or after the first violation;
every escape is an instance of a mechanism established before the campaign
(`docs/AUDIT_E05.md`, Section 3.1; `docs/AUDIT_E06.md`, Section 3.1). The campaign was not used to
find mechanisms, and no figure is a regression escape rate. Runs of the class M-SUBBEAT (Section
3.3) are in no escape count and in no denominator except D1.

D1: all activated runs. D2: activated runs with a specification violation. D0: specification
violation, baseline clean and accepted, sequence producible, no bench time-out, not
race-dependent. D3: D0 plus mutant-caused bench time-outs counted as detected by the bench. S: D0,
one representative mutant per distinct behaviour of the campaign. T: distinct (configuration,
trace) pairs in D0. D0r and D4: `results/scale_pilot/tables_pilot_v2_r3.md`, Section 1.

| Campaign | Escapes | D1 | D2 | D0 | D3 | S, with the interval of S | Pooled D0 ratio, with its interval | T | M-SUBBEAT runs (not escapes) |
|---|---|---|---|---|---|---|---|---|---|
| PWM master, G-SRC | 116 | 0.032 (3589) | 0.033 (3478) | 0.033 (3478) | 0.033 | 0.037 (66 / 1785) [0.008, 0.076] | 0.033 [0.007, 0.072] | 0.052 (46 / 884) | 37 |
| PWM master, G-YOS | 25 | 0.014 (1804) | 0.014 (1783) | 0.014 (1783) | 0.014 | 0.015 (20 / 1339) [0.002, 0.038] | 0.014 [0.002, 0.037] | 0.012 (10 / 827) | 2 |
| PWM earlgrey, G-SRC | 216 | 0.075 (2890) | 0.077 (2811) | 0.080 (2697) | 0.080 | 0.126 (165 / 1308) [0.060, 0.204] | 0.080 [0.034, 0.154] | 0.153 (108 / 706) | 7 |
| PWM earlgrey, G-YOS | 190 | 0.111 (1708) | 0.114 (1673) | 0.120 (1587) | 0.120 | 0.125 (125 / 998) [0.058, 0.212] | 0.120 [0.049, 0.220] | 0.149 (90 / 604) | 0 |
| PATTGEN master, G-SRC | 353 | 0.103 (3421) | 0.148 (2386) | 0.322 (1097) | 0.139 (2533) | 0.357 (258 / 723) [0.222, 0.501] | 0.322 [0.179, 0.480] | 0.402 (224 / 557) | n/a |
| PATTGEN master, G-YOS | 310 | 0.083 (3747) | 0.111 (2783) | 0.228 (1360) | 0.109 (2834) | 0.289 (262 / 907) [0.177, 0.412] | 0.228 [0.135, 0.343] | 0.326 (252 / 772) | n/a |
| PATTGEN earlgrey, G-SRC | 366 | 0.107 (3421) | 0.157 (2325) | 0.324 (1128) | 0.140 (2617) | 0.348 (251 / 721) [0.223, 0.480] | 0.324 [0.190, 0.476] | 0.420 (225 / 536) | n/a |
| PATTGEN earlgrey, G-YOS | 350 | 0.092 (3812) | 0.128 (2740) | 0.237 (1479) | 0.119 (2930) | 0.299 (255 / 853) [0.182, 0.425] | 0.237 [0.121, 0.369] | 0.352 (228 / 647) | n/a |

Intervals: two-level bootstrap over distinct behaviours and configurations (1000 resamples, 95 %
percentile); the first is the interval of S, the second that of the pooled ratio (behaviours
weighted by the number of mutants that share them). They are conditional on the operator set, the
configuration generator and slice, the oracle and the denominator. All 24 PWM configurations of
both versions have a non-zero `PHASE_DELAY`; the earlgrey sequences never write one
(`docs/AUDIT_SCALE_PILOT_02.md`, Section 8.3): no earlgrey PWM figure is regression-shaped.

Split of the PWM escapes by whether violating behaviour was compared and matched (C1). A violating
line is a line on which no admissible reading of the oracle survives; it is "under a matched item"
if the item that carries it was compared and matched by the real scoreboard.

| Campaign | Escapes | `escape_matched`: a violating line under a matched item | `escape_unmatched`: a compared item at or after the first violation, no violating line under a matched item |
|---|---|---|---|
| PWM master, G-SRC | 116 | 54 | 62 |
| PWM master, G-YOS | 25 | 18 | 7 |
| PWM earlgrey, G-SRC | 216 | 191 | 25 |
| PWM earlgrey, G-YOS | 190 | 163 | 27 |

Before the removal of M-SUBBEAT the counts are 89 / 62, 20 / 7, 191 / 30 and 163 / 27, equal to the
auditor's own computation (`docs/AUDIT_SCALE_PILOT_02.md`, C1). Revision 2 split the escapes by
the item that carries the first violation only and read the larger group as "violations in an
ignored item followed by compared legal behaviour"; that reading was false for 228 of 350 runs and
is withdrawn (Section 4, C1, C2).

PATTGEN: in every escape the one item of the pattern was compared and matched. The item does not
carry the violation: a matched item equals its expectation, and the violation lies in pin
behaviour the monitor does not sample (mechanisms K1, K2, K3, K5 of `docs/AUDIT_E06.md`; the
auditor's per-run grouping is in its Section 5.4). The label is `escape_matched` with this
meaning; revision 2's "carrying item compared ... by construction" is withdrawn.

## 1. Objective

Design a campaign whose product is a dataset of labelled checker decisions and pilot it on PWM and
PATTGEN; in revision 3, apply corrections C1 to C13 of the re-audit and prepare the 10^5-record
stage. Completion criterion: each correction applied with evidence or stated as not run.

Scope of every result: the unmodified monitor and scoreboard classes in the reduced replay
environment; one PWM channel (`CLK_DIV`, `DC_RESN` at most 3, non-zero `PHASE_DELAY`), one PATTGEN
pattern on channel 0; 24 configurations per IP version, one fixed draw; documentation oracle,
revision 2 (PWM: not audited). Nothing is established in the dvsim bench.

## 2. Work performed

1. Read `docs/AUDIT_SCALE_PILOT_02.md` in full.
2. `tools/scale/scale_lib.py`: per-line violation analysis and `matched_violation` (C1); relation
   of a trace to its baseline and the M-SUBBEAT tag (C4); PATTGEN item decisions from the counters
   (C3); x-state probe and random deposit (C5); `PHASE_DELAY` = 0 strata `<mode>_ph0` (C8).
   `label.py`: label revision 3. `relabel.py` (new). `stats.py` rewritten (C4, C6, C7, C10 to C13).
   `rederive.py` updated to label revision 3. `campaign.py` rewritten as a batch-wise, resumable
   driver with back-off. `run_stage_1e5.sh` (new; never run; it refuses to start without a
   pre-registration).
3. Re-labelled `pilot_v2` into `pilot_v2_r3` (twelve campaigns, 59 136 records) with the
   initial-value control on every compiled mutant; one process, about 37 minutes.
4. Statistics, tables, manifest and sample for `pilot_v2_r3`; re-derivation sample for the two
   master IP versions.

Not run or not written, stated plainly:

| Item | Status |
|---|---|
| Re-derivation sample on the earlgrey campaigns at revision 3 | RUN on 2026-11-24 (late), passed (Section 3.6). Correction: this row stated "NOT RUN" |
| Baseline-hash control by simulation on `pilot_v2_r3` | NOT RUN at revision 3; the 288 baseline trace hashes of `pilot_v2_r3` equal those of `pilot_v2` (compared without simulation), for which the control passed (192 of 192, revision 2) |
| `campaign.py` revision 3 (batches, checkpoint, resume, back-off, inline initial-value control) | Correction of 2026-11-24 (late): this row stated "WRITTEN, NEVER EXECUTED". Smoke-tested and interruption-tested on small batches (Section 3.9). Not executed at stage size; the back-off branches (load, disk) were not exercised |
| Interrupted-and-resumed batch test | RUN, passed (Section 3.9). Correction: this row stated "NOT RUN" |
| Pre-registration `results/scale_pilot/PREREG_STAGE_1E5.md` | WRITTEN; sha256 `c390181345ec3417395fdfd6cac03fa817ce5daf9f20e4c3b37e58bae040e8f6` in `PREREG_STAGE_1E5.sha256`. Not yet committed and pushed (L17: the lead does so before the first run). Correction: this row stated "NOT WRITTEN" |
| 10^5-record stage | NOT STARTED; no directory `stage_1e5` exists |
| SPI Host and CSRNG | NOT RUN (unchanged from revision 2, Section 3.9 of that file) |

Nothing was committed or pushed; `scripts/setup.sh` was not run; no process was killed.

## 3. Results

Source: `results/scale_pilot/summary_pilot_v2_r3.json`, `tables_pilot_v2_r3.md` (generated by
`tools/scale/stats.py`, sha256 `b435cd26...67622ea`, recorded in the manifest). All results are
*verified* by `tools/scale/relabel.py pilot_v2 pilot_v2_r3` and `tools/scale/stats.py
pilot_v2_r3` unless marked.

### 3.1 Mutants and distinct behaviours (C7, C10)

| Quantity | Value |
|---|---|
| Generated / compiled | 2430 / 2426 |
| Activated | 1537 |
| Distinct behaviours, merged over the two generators of an IP version | **703** (PWM master 212, PWM earlgrey 168, PATTGEN master 166, PATTGEN earlgrey 157) |
| The same counted per generator | 835 |
| Distinct D0 traces, merged per IP version | 4301 (1259, 965, 1104, 973); at revision 2, before M-SUBBEAT and the initial-value control, 4326 by the auditor's count |
| Never activated | 889: 863 equal to the baseline in every run, 18 invalid in every run, 8 invalid in part. None is shown to be equivalent; the initial-value control shows that mutants counted as equal to the baseline at revision 2 are not (Section 3.4) |

### 3.2 Labels (label revision 3)

| Campaign | `escape_matched` | `escape_unmatched` | `accepted_uncompared` | `accepted_no_item` | `detected` | `m_subbeat` | `bench_timeout` | `seq_not_producible` | Excluded: invalid / race-dependent / baseline rejected |
|---|---|---|---|---|---|---|---|---|---|
| PWM master, G-SRC | 54 | 62 | 610 | 96 | 2656 | 37 | 0 | 0 | 49 / 0 / 0 |
| PWM master, G-YOS | 18 | 7 | 342 | 126 | 1290 | 2 | 0 | 0 | 24 / 0 / 0 |
| PWM earlgrey, G-SRC | 191 | 25 | 1282 | 639 | 560 | 7 | 0 | 0 | 38 / 0 / 115 |
| PWM earlgrey, G-YOS | 163 | 27 | 695 | 248 | 454 | 0 | 0 | 0 | 0 / 0 / 86 |
| PATTGEN master, G-SRC | 353 | 0 | 0 | 0 | 744 | n/a | 1436 | 264 | 139 / 145 / 0 |
| PATTGEN master, G-YOS | 310 | 0 | 23 | 3 | 1024 | n/a | 1474 | 216 | 67 / 331 / 0 |
| PATTGEN earlgrey, G-SRC | 366 | 0 | 0 | 0 | 762 | n/a | 1489 | 264 | 136 / 97 / 0 |
| PATTGEN earlgrey, G-YOS | 350 | 0 | 0 | 4 | 1125 | n/a | 1451 | 240 | 88 / 266 / 0 |

`accepted_uncompared` and `accepted_no_item` (C11). Both are accepted violations of the
documentation oracle. For PWM, `docs/AUDIT_E05.md` confirms classes in which nothing is compared
(EG-BLINKX0, EG-PERIOD, EG-SILENT, M-IGNORED (b)); the sentence of revision 2 that such runs may
not be called "escapes in the audited sense" contradicted that audit for PWM and is withdrawn. They
are reported in their own columns and are not added to the escape counts of Section 0, which
require a comparison at or after the violation. `accepted_no_item` (1109 PWM runs: 96, 126, 639,
248) is read as class EG-SILENT, a pin that produces no monitor item, and not as an `INVALID`
replay under L16: the monitor produces at least one item on the baseline of every configuration,
so the harness observes. For PATTGEN (`docs/AUDIT_E06.md`, E6) an acceptance without a comparison
is not an escape.

### 3.3 Class M-SUBBEAT (C4) and its control

A run is tagged when the pin equals the baseline pin delayed by one clock (or, congruently, early
by one clock less than the pulse period) from one pulse period after `PWM_EN`, the counter-start,
`CNTR_EN` and enable columns are equal to the baseline, and `CLK_DIV >= 1`. `docs/AUDIT_E05.md`,
Section 2.2, refuted the class as an escape class: the violation rests on the oracle's choice
`LAT_MAX = 2`, and a uniform one-clock shift is unobservable at the documented interface. A tagged
run that the oracle flags is labelled `m_subbeat`; it is not an escape and not a detection.

| Campaign | `m_subbeat` runs | Mutants | Replay verdict | Labels of these runs at revision 2 |
|---|---|---|---|---|
| PWM master, G-SRC | 37 | 3 (`pwm_core.sv:100`, `:117`, `:142`) | 37 ACCEPT | 35 `escape_later`, 2 `accepted_uncompared` |
| PWM master, G-YOS | 2 | 2 | 2 ACCEPT | 2 `escape_later` |
| PWM earlgrey, G-SRC | 7 | 1 | 7 ACCEPT | 4 `escape_covering`, 1 `escape_later`, 2 `accepted_uncompared` |

Total 46. The PWM master escape counts fall from 151 to 116 and from 27 to 25, as the auditor
computed. Standing on earlgrey: `docs/AUDIT_E05.md` did not rule on the class for earlgrey; the
re-audit states that it has the standing of M-SUBBEAT by the same argument; the 7 runs are treated
alike and reported here separately. 11 further tagged earlgrey runs are not flagged by the oracle
and stay `agreed_legal`.

Control (new): no run with the tag carries an escape, accepted or detected label: 0 violations in
the twelve campaigns; 57 tagged runs in the generated campaigns (`summary_pilot_v2_r3.json`,
`totals.subbeat_control_violations`).

Relation of the remaining PWM escapes to the baseline pin: master G-SRC 49 start-up only, 67
other; master G-YOS 25 other; earlgrey G-SRC 17 start-up, 135 shifted pulse train (133 by a delay
other than one clock: class EG-PHASE of `docs/AUDIT_E05.md`, by the auditor's attribution), 64
other; earlgrey G-YOS 17, 120, 53. Mechanism attribution by source reading is not done.

### 3.4 Initial-value control (C5)

Method: one short run per mutant with a value-change dump; registers that contain `x` when reset
is released and do not in the unmodified design are uninitialised; a mutant with such registers
is simulated over its 24 configurations twice, one process per run, with a seeded random value
and with its bitwise complement deposited on them; a run whose trace differs from the stored
four-state trace in either pass is `excluded:invalid`. This is a deposit on the uninitialised
registers in the pilot's simulator, not a second two-state simulator.

| Result | Value |
|---|---|
| Mutants probed / probe failed | 2426 / 0 |
| Mutants with a register uninitialised at reset release | 98 |
| Mutants with a trace that depends on it, among runs that had a label | 4: `pattgen_master_src` and `pattgen_eg_src` (24 runs each, `not_activated`), `pwm_master_src` (1 run, `agreed_legal`), `pwm_master_yosys` (16 runs, `not_activated`) |
| Runs re-labelled `excluded:invalid` | 65 |

The first three are the mutants and the 49 runs the auditor found with Verilator; the fourth (16
runs) is additional. No escape, detection or bench time-out depends on an initial value. The
order-permutation test of revision 2 (K9) cannot fail for a deterministic simulator and is
replaced by this control.

### 3.5 Baseline; false-alarm candidates (C9)

1. In this configuration sample the false-alarm rule can fire in 28 baseline runs (15 PWM master,
   13 PWM earlgrey; none for PATTGEN), 26 of them with a comparison; it fires in none.
2. `blink-004` (earlgrey PWM) stays `rejected_unflagged` under the rule. The re-audit reproduced
   the rejection and its mechanism (two short monitor items at every B-to-A transition under a
   non-zero `PHASE_DELAY`) on the real classes.
3. Observation of the re-audit (*secondhand*: `docs/AUDIT_SCALE_PILOT_02.md`, Section 8.2; not
   reproduced by this workstream and not investigated further here): in 40 random blink
   configurations the unmodified earlgrey PWM monitor and scoreboard reject the unmodified earlgrey
   RTL in 8 with a random non-zero `PHASE_DELAY`, 4 of them with both oracle layers clean, and in 0
   of 40 with `PHASE_DELAY` = 0. These are **false-alarm candidates**, not results, with the
   auditor's four qualifications: (a) reduced replay environment, one channel; (b) nothing is
   reproduced in dvsim; (c) the earlgrey sequences never write a non-zero `PHASE_DELAY`, so the
   condition is not produced by the regression as written; (d) revision 2 of the PWM oracle is
   unaudited and whether the earlgrey text admits the pulse fragment is undecided: if it does not,
   the rejections are detections of an earlgrey RTL deviation, not false alarms. Handed to the
   lead (Section 5, item 1).

### 3.6 Controls

| Control | Outcome at revision 3 |
|---|---|
| Planted mutants (stored labels re-labelled) | PWM master: `m_en_ignored` 20 of 20 escapes `escape_unmatched`; `m_fullcycle` 13 of 13 `escape_matched` (the cycle is compared and matches, `docs/AUDIT_E05.md`, Section 6.1); the sentence of revision 2 that the planted PWM master escapes are violations in ignored items was false for `m_fullcycle` and is withdrawn. Detected controls and the PATTGEN controls unchanged (62 and 66 `escape_matched`; 24 of 24 race-excluded per version) |
| M-SUBBEAT excluded from every escape count | Pass: 0 violations; 57 tagged runs |
| Re-derivation, 30 runs per IP version, label-stratified, seed 7 (`rederive.py` at label revision 3; same author) | PWM master: 27 of 27 re-derivable runs, trace and label equal (3 each of `escape_matched`, `escape_unmatched`, `m_subbeat`, `accepted_no_item`); PATTGEN master: 28 of 28. Earlgrey, run on 2026-11-24 (late; correction: "NOT RUN" before): PWM earlgrey 27 of 27 (2 each of `escape_matched`, `escape_unmatched`, `m_subbeat`), PATTGEN earlgrey 27 of 27; in each, 3 sampled runs are `excluded:invalid` and not re-derivable. Records: `results/scale_pilot/rederive_pilot_v2_r3_*.json` |
| Independent re-derivation | The re-audit's: 163 of 163 at revision 2; its counts for C1 and C4 equal the counts of this revision |
| Baseline hashes | Section 2 |
| Port against real classes | unchanged: 8911 of 8911 distinct traces, 6395 informative |
| Path and user-name check on `pilot_v2_r3` | NOT RUN at revision 3 (the records are those of `pilot_v2`, which passed, with added fields computed from them) |

### 3.7 Status of each correction of `docs/AUDIT_SCALE_PILOT_02.md`, Section 10

| # | Status | Evidence |
|---|---|---|
| C1 | APPLIED | `scale_lib.py` (`violating_lines`, `matched_violation`), `label.py`; per-trace counts stored in `traces.jsonl.gz`; 89 / 62, 20 / 7, 191 / 30, 163 / 27 reproduced |
| C2 | APPLIED | Section 0; Section 3.6; `docs/SCALE_PLAN.md`, Section 5.4; forbidden-claim list of Section 3.8 |
| C3 | APPLIED | PATTGEN wording in Section 0; `X` stored for compared mismatching items and `items_consistent` from the counters (`relabel.py`, `scale_lib.py`). Not checked against the real log beyond the auditor's 10 of 10 |
| C4 | APPLIED | Section 3.3; relation and tag per run; control passes |
| C5 | PARTLY | Applied to all 2426 mutants of the pilot as a deposit control in Icarus (Section 3.4); not a second two-state simulator; K9 replaced. The inline version in `campaign.py` is unexecuted |
| C6 | APPLIED | Section 0: S with its interval, pooled ratio with its interval |
| C7 | APPLIED | Section 3.1: 703 and 4301 beside 835 |
| C8 | PARTLY | Stated (Section 0); strata `<mode>_ph0` implemented in `scale_lib.py`; no run with them exists (stage not started) |
| C9 | APPLIED | Section 3.5 |
| C10 | APPLIED | Section 3.1 |
| C11 | APPLIED | Section 3.2 |
| C12 | APPLIED | Rates are printed to three places from the exact ratio; PWM earlgrey G-SRC D1 is now 216 / 2890 = 0.075 |
| C13 | APPLIED | `MANIFEST_pilot_v2_r3.json`, `statistics_code` |

### 3.8 Claims a paper may make

Ceiling: `docs/AUDIT_SCALE_PILOT_02.md`, Section 11, whose eight sentences stand for revision 2.
Revision 3 changes their numbers as follows and is unaudited; until it is audited a paper uses the
audit's sentences, in which the shift class is stated inside the sentence.

1. Sentence 1 (mutants): 2426 compiled; 1537 changed a sampled trace after the initial-value
   control (1538 before); 703 distinct behaviours (835 per generator); 889 changed none and are
   not shown to be equivalent.
2. Sentence 2 (PWM master, G-SRC), restated with the class removed: of 3478 runs in which a mutant
   violates the documentation oracle while the unmodified RTL is clean and accepted, outside the
   one-clock-delay class the audit of that class rejects, the scoreboard rejects 2656 (0.764),
   accepts 706 without comparing any item at or after the first violation (96 of them without any
   monitor item) and accepts 116 with such a comparison (0.033; 0.037 per distinct behaviour); in
   54 of the 116 a matched item carries violating behaviour.
3. Sentences 3 to 8: as the audit writes them (PWM earlgrey with "configurations with a non-zero
   phase delay"; PATTGEN with the four denominators in one sentence and "the violation lies in pin
   behaviour the monitor does not sample"; port agreement; run isolation; the independent
   re-derivation; "the escapes are instances of mechanisms established before the campaign; the
   campaign was not used to find mechanisms").

A paper may not write: an escape rate without its denominator; any sentence that reads the
revision-2 label `escape_later` as "legal behaviour compared"; "the carrying item was compared"
for PATTGEN; a PWM master escape count that includes the shift class; 835 as the number of
distinct behaviours; an interval beside a ratio it was not computed for; that never-activated
mutants are equivalent; "0 false alarms" without the 28 runs and the configuration sample; that
`blink-004` or the configurations of Section 3.5, item 3, are false alarms of the earlgrey bench;
any earlgrey PWM figure as regression-shaped; that the corpus discovered, rediscovered or closed a
class list; a comparison of any rate with 41 of 68; records or bytes as a measure of evidence; any
statement for dvsim, SPI Host, CSRNG, regression escape rates, mutant realism or novelty
(`AGENTS.md`, Section 3.1, rules 7 and 8; L10).

### 3.9 Tests of the batch driver (added 2026-11-24, late)

Private scratch `build/scale_smoke3/` (removed); `UVM_ESCAPE_DATA` pointed into it; one worker.
All *verified* by the commands shown, with `C = tools/scale/campaign.py --jobs 1`.

| Test | Command | Outcome |
|---|---|---|
| Smoke, PWM master | `C --ip pwm --version master --gen src --name smokeA --n 9 --configs 6 --batch-size 3` | 3 of 3 batches; 60 records (6 baseline, 54 mutant) |
| Smoke, PATTGEN earlgrey | `C --ip pattgen --version eg --gen src --name smokeA --n 6 --configs 8 --batch-size 3` | 2 of 2 batches; 56 records |
| Smoke, PWM earlgrey with the six strata | `C --ip pwm --version eg ... --configs 12 --cfg-strata plain blink htbt plain_ph0 blink_ph0 htbt_ph0` | 84 records; `PHASE_DELAY` = 0 in the six `_ph0` configurations and non-zero in the six others |
| Reference | `C --ip pwm --version master --gen src --n 24 --configs 8 --batch-size 4 --name refA` | 6 batches, 200 records |
| Interruption | the same with `--name intB`, started in the background; killed by its process id (`kill <pid>`, exit status 143) one second after batch `b0001` was complete; then the same command again | after the kill: `base`, `b0000`, `b0001` on disk, no partial batch; the second invocation ran 4 batches; `runs.jsonl.gz` and `traces.jsonl.gz` byte-identical to `refA`, `mutants.jsonl` identical, 200 of 200 distinct record ids |
| Truncation | `--name truncC --max-batches 2`, then `--finalize`, then the command without either | finalised with `complete` = false, 2 of 6 batches, 72 records; completed later; `runs.jsonl.gz` byte-identical to `refA` |
| Statistics on driver output | `tools/scale/stats.py refA`, `stats.py smokeA` | ran; 0 M-SUBBEAT control violations |

No defect was found and no file was changed after these tests except `run_stage_1e5.sh` (worker
count 2, hard time limit, finalisation, registration check). Not tested: the runner script itself
(it would start the stage), the back-off branches, a kill during the write of a batch (the batch
directory is written under a temporary name and renamed; a leftover temporary directory is
removed at the next start), and a machine restart.

## 4. Corrections to earlier claims

| # | Earlier claim (revision 2) | Correction | Evidence |
|---|---|---|---|
| C1, C2 | Split `escape_covering` / `escape_later` (10 / 141 on PWM master G-SRC); "the other escapes are violations in an ignored item followed by compared legal behaviour"; "`escape_covering` is the only label that says the scoreboard compared the violating behaviour"; K1, "the planted PWM master escapes of E05 are violations in ignored items" | Split by any violating line under a matched item: 54 / 62 (89 / 62 before the shift class). The three sentences are withdrawn | Section 0; 3.6 |
| C3 | PATTGEN "`escape_covering` by construction"; `M` stored for 975 rejected traces | "The one item of the pattern was compared and matched; the item does not carry the violation"; `X` stored for compared mismatching items | Section 0; `traces.jsonl.gz` |
| C4 | 151 and 27 PWM master escapes | 116 and 25; 37 and 2 runs are class M-SUBBEAT, refuted as an escape class, and are in no escape count | Section 3.3 |
| C5 | K9 (order permutation) as the isolation control; 49 runs with a definite label on an uninitialised register | K9 replaced by the initial-value control; 65 runs of 4 mutants re-labelled `excluded:invalid` | Section 3.4 |
| C6 | Interval of S printed beside the pooled ratio | Each interval beside its statistic | Section 0 |
| C7 | "835 distinct behaviours", "5559 distinct D0 traces" | 703 and 4301 merged per IP version; 835 is a per-generator count | Section 3.1 |
| C8 | Earlgrey PWM figures without the statement on `PHASE_DELAY` | Stated; a `PHASE_DELAY` = 0 stratum is implemented and not yet run | Section 0 |
| C9 | "0 in the 28 runs in which the rule can fire"; `blink-004` as an isolated case | "0 in 28 runs of this configuration sample, 26 with a comparison"; the mechanism rejects unmodified earlgrey RTL with both layers clean in 4 of 22 sampled configurations of the re-audit: false-alarm candidates, handed to the lead | Section 3.5 |
| C10 | "888 never activated, including the mutants invalid in every run" | 889 at revision 3: 863 + 18 + 8 (revision 2: 865 + 15 + 8) | Section 3.1 |
| C11 | "`accepted_uncompared` runs are not escapes in the audited sense" | Withdrawn for PWM; runs without any item reported separately and read as class EG-SILENT | Section 3.2 |
| C12 | Lead table, PWM earlgrey G-SRC D1 0.077 | 221 / 2890 = 0.076 at revision 2; 216 / 2890 = 0.075 at revision 3 | Section 0 |
| C13 | `stats.py` pinned by no hash | Hash in the manifest | Section 3 |
| - | Revision 2, Section 3.4: "the 27 PWM master G-YOS escapes lie in 5 of the 24 configurations" | 25 escapes; 19 configurations without one | `tables_pilot_v2_r3.md`, Section 6 |

## 5. Open items

1. For the lead (PWM results documents are not owned by this workstream). Not yet established:
   whether the rejections of unmodified earlgrey PWM RTL in blink mode with a non-zero
   `PHASE_DELAY` (8 of 40 random configurations, 4 with both oracle layers clean, 0 of 40 at phase
   0; re-audit, Section 8.2) are false alarms or detections of an earlgrey RTL deviation. They are
   false-alarm candidates only, under the four qualifications of Section 3.5. Required: an
   experiment of its own with an oracle audit of REQ-11 and REQ-16 at a blink transition against
   the earlgrey text.
2. Not yet established: that revision 3 of the tools and labels is correct. Required: an audit.
   First targets: the M-SUBBEAT tag (the trace relation, its start line and the congruence rule);
   the per-line violation loop beyond the first violation, where the set of admissible readings
   is no longer reduced; the deposit control (it does not cover a register that is defined at
   reset release and never clocked); `campaign.py` revision 3, which has never been executed.
3. Not run: the 10^5-record stage (registered, not started); the baseline-hash control by
   simulation at revision 3. Correction of 2026-11-24 (late): the resume test and the
   pre-registration, listed here before, are done (Sections 2, 3.9); the earlgrey re-derivation:
   Section 3.6.
4. Not yet established: mechanism attribution by source reading (the auditor leaves 174 PWM and
   263 PATTGEN escapes unattributed); equivalence of the never-activated mutants; any result for
   SPI Host, CSRNG or the dvsim bench.
5. Rows for the lead (`AGENTS.md`, Section 8, rule 6). `README.md`, Section 4: "Scale campaign:
   pilot at revision 3 (unaudited), after `docs/AUDIT_SCALE_PILOT_02.md`; PWM master escapes 116
   and 25 with class M-SUBBEAT removed; 703 distinct behaviours; 10^5-record stage not started, not
   pre-registered". `MEMORY.md`, pitfalls: as the re-audit lists them, and "a batch driver that has
   not been executed is not a deliverable: `tools/scale/campaign.py` revision 3".

## 6. Next steps

1. Done on 2026-11-24 (late): smoke and interruption tests (Section 3.9); registration written,
   sha256 `c390181345ec3417395fdfd6cac03fa817ce5daf9f20e4c3b37e58bae040e8f6`. Lead: commit and push the registration before the first run (L17).
2. Lead: audit of revision 3; decision on open item 1. Completion: an audit file.
3. Coordinator: start of the stage when the disk has room, after items 1 and 2. Completion:
   `tools/scale/run_stage_1e5.sh` exits 0.
