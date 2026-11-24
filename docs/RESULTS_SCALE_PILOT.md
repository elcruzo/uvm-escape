# Session report: pilot of the ESCAPE corpus (mutant campaign on PWM and PATTGEN, both versions)

Date: 2026-11-24. Author: scale agent (subagent of the lead). Commit range: uncommitted.
Revision 2, after the adversarial audit `docs/AUDIT_SCALE_PILOT.md`. Revision 1 is kept as
`results/scale_pilot/RESULTS_SCALE_PILOT_revision1.md.txt`; its data set `pilot_v1` is superseded
by `pilot_v2` and is not a source for any number below. Every change is listed in Section 4.

Status: **pilot rerun with run isolation and label revision 2; revision 2 is not re-audited.**
The audit's verdict on revision 1: the pipeline is fit to scale after the listed corrections;
labels agreed on 129 of 129 sampled runs with a stored trace. Design: `docs/SCALE_PLAN.md`.

## 0. Lead table: accepted violations under every denominator

No denominator is "the" rate. `escape` = `escape_covering` + `escape_later` (Section 3.3); each
cell is the count of escapes over the denominator. D1: all activated runs. D2: activated runs
with a specification violation. D0: specification violation, baseline clean and accepted,
sequence producible, no bench time-out, not race-dependent. D0r: D0 with the race-flagged runs.
D3: D0 plus mutant-caused bench time-outs, counted as detected by the bench. D4: D3 plus the
sequences the mutant makes unproducible. S: D0, one representative mutant per distinct behaviour.
T: distinct (configuration, trace) pairs among the D0 runs. Source:
`results/scale_pilot/tables_pilot_v2.md`, Section 1.

| Campaign | Escapes | D1 | D2 | D0 | D0r | D3 | D4 | S | T |
|---|---|---|---|---|---|---|---|---|---|
| PWM master, G-SRC | 151 | 0.042 (3590) | 0.043 (3515) | 0.043 (3515) | 0.043 | 0.043 | 0.043 | 0.047 (84 / 1804) | 0.070 (63 / 902) |
| PWM master, G-YOS | 27 | 0.015 (1804) | 0.015 (1785) | 0.015 (1785) | 0.015 | 0.015 | 0.015 | 0.016 (22 / 1341) | 0.013 (11 / 828) |
| PWM earlgrey, G-SRC | 221 | 0.077 (2890) | 0.078 (2818) | 0.082 (2704) | 0.082 | 0.082 | 0.082 | 0.129 (170 / 1315) | 0.158 (113 / 713) |
| PWM earlgrey, G-YOS | 190 | 0.111 (1708) | 0.114 (1673) | 0.120 (1587) | 0.120 | 0.120 | 0.120 | 0.125 (125 / 998) | 0.149 (90 / 604) |
| PATTGEN master, G-SRC | 353 | 0.103 (3421) | 0.148 (2386) | 0.322 (1097) | 0.284 (1242) | 0.139 (2533) | 0.126 (2797) | 0.357 (258 / 723) | 0.402 (224 / 557) |
| PATTGEN master, G-YOS | 310 | 0.083 (3747) | 0.111 (2783) | 0.228 (1360) | 0.183 (1691) | 0.109 (2834) | 0.102 (3050) | 0.289 (262 / 907) | 0.326 (252 / 772) |
| PATTGEN earlgrey, G-SRC | 366 | 0.107 (3421) | 0.157 (2325) | 0.324 (1128) | 0.299 (1225) | 0.140 (2617) | 0.127 (2881) | 0.348 (251 / 721) | 0.420 (225 / 536) |
| PATTGEN earlgrey, G-YOS | 350 | 0.092 (3812) | 0.128 (2740) | 0.237 (1479) | 0.201 (1745) | 0.119 (2930) | 0.110 (3170) | 0.299 (255 / 853) | 0.352 (228 / 647) |

Reading. For PWM the figure moves little with the run denominator (no bench time-outs, no race
criterion) and rises per distinct behaviour and per distinct trace on earlgrey. For PATTGEN it
moves by a factor of 3 to 4 with the denominator: 0.103 to 0.402 for master G-SRC. Half of the
activated PATTGEN runs end without the done interrupt (Section 3.3); whether they are counted as
detections by the bench decides the figure.

Split of the escapes by the item that carries the violation (R5):

| Campaign | `escape_covering` (carrying item compared) | `escape_later` (carrying item ignored, later item compared) | Distinct escape traces: covering / later |
|---|---|---|---|
| PWM master, G-SRC | 10 | 141 | 3 / 60 |
| PWM master, G-YOS | 5 | 22 | 1 / 10 |
| PWM earlgrey, G-SRC | 130 | 91 | 60 / 53 |
| PWM earlgrey, G-YOS | 94 | 96 | 43 / 47 |
| PATTGEN, four campaigns | 353, 310, 366, 350 | 0 | all covering |

On PWM master the scoreboard compared the item that carries the violation in 10 of 151 escapes
(G-SRC) and 5 of 27 (G-YOS). The other escapes are violations in an ignored item followed by
compared legal behaviour (classes M-IGNORED and EG-STARTWIN of E05). The PATTGEN scoreboard
compares one item per pattern, published at completion; a PATTGEN escape is `escape_covering` by
construction of that rule.

## 1. Objective

Design a campaign whose product is a dataset of labelled checker decisions and pilot it end to
end on PWM and PATTGEN with automatically generated mutants, labels derived by the documentation
oracle, the real UVM classes and the checker port, planted controls and a re-derivation of a
sample of labels; in revision 2, apply the corrections of the audit and rerun. Completion
criterion: every count with its denominator, every rate under the denominators of Section 0, the
controls of `docs/SCALE_PLAN.md`, Section 9, evaluated.

Scope of every result: the unmodified monitor and scoreboard classes in the reduced replay
environment; PWM one channel, scenario v2, `CLK_DIV` and `DC_RESN` 0..3; PATTGEN one pattern on
channel 0, regression ranges restricted to patterns of at most 1500 lines; 24 configurations per
IP version, one fixed draw. Nothing is established in the dvsim bench. No figure is a regression
escape rate.

## 2. Work performed

Revision 1 (07:20 to 08:20): tools, pilot `pilot_v1` (ten campaigns), controls, documents; see the
revision-1 file.

Revision 2 (after `docs/AUDIT_SCALE_PILOT.md`):

1. Read the audit in full.
2. Changed `tools/scale/`: `scale_lib.py` (one simulator process per run; per-item decisions of the
   real scoreboard from its messages; covering-item disposition; earlgrey silent layer under the
   calibrated set; reproducible gzip; code hashes), `label.py` (label revision 2), `campaign.py`
   (isolation, order-permutation control, netlist hashes, manifest fields), `stats.py` (rewritten:
   denominators, behaviours, two-level bootstrap, comparison with the previous pilot),
   `rederive.py` (label revision 2, decisions from the real scoreboard's log).
3. Reran the pilot as `pilot_v2`: twelve campaigns (the ten of revision 1 and G-YOS for both
   earlgrey versions), 14:16:37Z to 15:55:22Z, 3 workers, runner
   `build/scale_pilot_v2/run_all.sh` (private, not edited while running).
4. The machine was restarted at about 11:03 local time, after the last campaign had ended (last
   write 10:55). Completeness check after the restart: for each of the twelve campaigns
   `campaign.json` exists, the sha256 of every data file equals the value recorded in it, both
   gzip files decompress to the end, the record count equals (designs with a simulation) x 24 and
   every record carries a label: 12 of 12 complete. No campaign was rerun. The statistics, the
   baseline control and the re-derivation were run again after the restart.
5. Examined the rejected earlgrey PWM baseline (Section 3.6).
6. Timed one private Verilator build of the SPI Host harness (Section 3.9).
7. Rewrote `docs/SCALE_PLAN.md` and this report; `results/scale_pilot/` holds manifest, summary,
   tables, sample and re-derivation records of `pilot_v2`, the files of `pilot_v1` and both
   revision-1 documents (0.5 MB).

Not changed: any file outside `tools/scale/`, `docs/SCALE_PLAN.md`, this report,
`results/scale_pilot/` and the data directory. Nothing was committed, pushed or provisioned;
`scripts/setup.sh` was not run; no process was killed.

## 3. Results

All results are *verified* (reproduced by the commands of Section 3.10) unless marked. Source:
`results/scale_pilot/summary_pilot_v2.json`, `tables_pilot_v2.md`.

### 3.1 Mutants and distinct behaviours

| Campaign | Generated | Compiled | Activated | Distinct behaviours | Redundant | Never activated | Order test: designs with equal traces in both orders |
|---|---|---|---|---|---|---|---|
| PWM master, G-SRC | 345 | 345 | 259 | 135 | 124 | 86 | 345 of 345 (8280 of 8280 runs) |
| PWM master, G-YOS | 300 | 300 | 160 | 119 | 41 | 140 | 301 of 301 |
| PWM earlgrey, G-SRC | 346 | 346 | 240 | 107 | 133 | 106 | 346 of 346 |
| PWM earlgrey, G-YOS | 300 | 300 | 156 | 93 | 63 | 144 | 301 of 301 |
| PATTGEN master, G-SRC | 269 | 267 | 169 | 80 | 89 | 98 | 267 of 267 |
| PATTGEN master, G-YOS | 300 | 300 | 192 | 112 | 80 | 108 | 301 of 301 |
| PATTGEN earlgrey, G-SRC | 270 | 268 | 170 | 82 | 88 | 98 | 268 of 268 |
| PATTGEN earlgrey, G-YOS | 300 | 300 | 192 | 107 | 85 | 108 | 301 of 301 |
| Total | 2430 | 2426 | 1538 | 835 | 703 | 888 | 2430 designs, 58 320 runs, all equal |

1. A distinct behaviour is a set of mutants with identical traces on all 24 configurations.
   1538 activated mutants are 835 distinct behaviours (per campaign; not merged across campaigns).
2. The 888 never-activated mutants are **not shown to be equivalent**: no equivalence check was
   run. The count includes the mutants that are invalid in every run (item 3).
3. Order-permutation test (R1): every design was simulated twice with one simulator process per
   run, in the stored order and in a seeded permutation; the trace of every configuration is equal
   in both orders, for every design of every campaign (planted: 22 of 22 designs, 528 runs). The
   G-YOS rows count the identity netlist.
4. Four G-SRC mutants do not compile (parameter `Width` of `prim_intr_hw` set to 0).

Records: 58 224 runs of generated mutants, 528 of planted mutants, 288 baseline runs, 96 identity
runs: 59 136. Distinct labelled (configuration, trace) pairs in D0: 5559 (sum over campaigns).

### 3.2 Effect of run isolation (comparison with `pilot_v1`)

| Campaign | Runs compared | Runs whose trace differs | Mutants affected | Labels of these runs in `pilot_v1` | In `pilot_v2` |
|---|---|---|---|---|---|
| PWM master, G-SRC | 8280 | 46 | 2 | 6 `escape`, 23 `accepted_uncompared`, 5 `agreed_legal`, 12 `not_activated` | 46 `excluded:invalid` |
| PWM master, G-YOS | 7200 | 8 | 1 | 8 `not_activated` | 8 `excluded:invalid` |
| PWM earlgrey, G-SRC | 8304 | 30 | 2 | 8 `escape`, 1 `accepted_uncompared`, 21 `not_activated` | 30 `excluded:invalid` |
| PATTGEN master, G-SRC | 6408 | 110 | 5 | 110 `not_activated` | 110 `excluded:invalid` |
| PATTGEN master, G-YOS | 7200 | 64 | 3 | 11 `detected`, 6 `rejected_unflagged`, 47 `not_activated` | 64 `excluded:invalid` |
| PATTGEN earlgrey, G-SRC | 6432 | 108 | 5 | 108 `not_activated` | 108 `excluded:invalid` |
| Total | 43 824 | 366 | 18 | | |

1. The six PWM master escapes the audit identified as artefacts (mutant `s53e11f48b2`,
   `pwm_chan.sv:243`, reset assignment of `pwm_q` dropped) are gone: all 24 runs of the mutant are
   `excluded:invalid` (`x` on the pin in every run). The same holds for `s9c7d641b49` (23
   `accepted_uncompared` in `pilot_v1`). Eight further `escape` labels of `pilot_v1` in the earlgrey
   PWM campaign were artefacts of the same kind, which the audit had not tested.
2. In total 14 `escape`, 24 `accepted_uncompared`, 11 `detected`, 6 `rejected_unflagged`, 5
   `agreed_legal` and 306 `not_activated` labels of `pilot_v1` were functions of the order of the
   configurations. Every one belongs to a mutant that leaves a register without a reset or clock;
   isolated, such a mutant shows `x` and has no hardware-meaningful label.
3. Every other trace of the six shared campaigns is identical in the two pilots (43 458 of
   43 824).

### 3.3 Labels of the mutant runs

| Campaign | Runs | `escape_covering` | `escape_later` | `accepted_uncompared` | `detected` | `bench_timeout` | `seq_not_producible` | `rejected_unflagged` | `agreed_legal` | `not_activated` | Excluded |
|---|---|---|---|---|---|---|---|---|---|---|---|
| PWM master, G-SRC | 8280 | 10 | 141 | 708 | 2656 | 0 | 0 | 0 | 75 | 4642 | 48 invalid |
| PWM master, G-YOS | 7200 | 5 | 22 | 468 | 1290 | 0 | 0 | 1 | 18 | 5388 | 8 invalid |
| PWM earlgrey, G-SRC | 8304 | 130 | 91 | 1923 | 560 | 0 | 0 | 7 | 64 | 5376 | 115 baseline rejected, 38 invalid |
| PWM earlgrey, G-YOS | 7200 | 94 | 96 | 943 | 454 | 0 | 0 | 0 | 35 | 5492 | 86 baseline rejected |
| PATTGEN master, G-SRC | 6408 | 353 | 0 | 0 | 744 | 1436 | 264 | 225 | 254 | 2872 | 145 race-dependent, 115 invalid |
| PATTGEN master, G-YOS | 7200 | 310 | 0 | 26 | 1024 | 1474 | 216 | 179 | 187 | 3386 | 331 race-dependent, 67 invalid |
| PATTGEN earlgrey, G-SRC | 6432 | 366 | 0 | 0 | 762 | 1489 | 264 | 128 | 315 | 2899 | 97 race-dependent, 112 invalid |
| PATTGEN earlgrey, G-YOS | 7200 | 350 | 0 | 4 | 1125 | 1451 | 240 | 117 | 259 | 3300 | 266 race-dependent, 88 invalid |

1. `bench_timeout` (R2): the mutant never raises the done interrupt within the trace window. The
   bench fails such a test by time-out; the scoreboard gives no verdict. Master G-SRC: 1436 runs of
   82 mutants, 173 distinct traces, 880 of them with a specification violation.
   `seq_not_producible`: the mutant raises the interrupt at or before the enable, so the sequence's
   actions fall in an order the sequence cannot produce; all such runs violate the specification.
2. Race rule, both directions (R3): race-flagged specification-violating runs are excluded
   whether accepted or rejected. Accepted / rejected: 17 / 128, 40 / 291, 12 / 85, 46 / 220 for the
   four PATTGEN campaigns. Column D0r of Section 0 shows the figures with these runs put back.
3. `accepted_uncompared`: violation accepted and no item at or after it compared. On PWM earlgrey
   this is 0.71 (G-SRC) and 0.59 (G-YOS) of the D0 runs; on PWM master 0.20 and 0.26.
4. Detected by the scoreboard, over D0: PWM master 0.756 and 0.723; PWM earlgrey 0.207 and 0.286;
   PATTGEN 0.678, 0.753, 0.676, 0.761. Over D3 (bench time-outs added as detections by the bench):
   PATTGEN master G-SRC (744 + 1436) / 2533 = 0.861.

### 3.4 Intervals, units and concentration

Two-level bootstrap over distinct behaviours and configurations (1000 resamples, 95 % percentile
interval), D0. The intervals are conditional on the operator set and candidate list, on the
configuration generator and slice, and on the oracle; they do not cover the choice of denominator.

| Campaign | Escape, either kind | `escape_covering` | `escape_later` |
|---|---|---|---|
| PWM master, G-SRC | 0.043 [0.013, 0.091] | 0.003 [0.000, 0.013] | 0.040 [0.010, 0.087] |
| PWM master, G-YOS | 0.015 [0.002, 0.042] | 0.003 [0.000, 0.013] | 0.012 [0.000, 0.037] |
| PWM earlgrey, G-SRC | 0.082 [0.062, 0.207] | 0.048 [0.025, 0.131] | 0.034 [0.022, 0.103] |
| PWM earlgrey, G-YOS | 0.120 [0.058, 0.212] | 0.059 [0.021, 0.116] | 0.060 [0.021, 0.121] |
| PATTGEN master, G-SRC | 0.322 [0.222, 0.501] | as escape | 0 |
| PATTGEN master, G-YOS | 0.228 [0.177, 0.412] | as escape | 0 |
| PATTGEN earlgrey, G-SRC | 0.324 [0.223, 0.480] | as escape | 0 |
| PATTGEN earlgrey, G-YOS | 0.237 [0.182, 0.425] | as escape | 0 |

The point estimate is the pooled ratio over all mutants; the interval resamples behaviours, so it
is centred on the per-behaviour figure (column S of Section 0). For PWM earlgrey G-SRC the pooled
ratio lies at the lower end of the interval for that reason.

Mutant level and behaviour level, over units with a D0 run (k of n):

| Campaign | Unit | Units | At least one `escape_covering` | At least one escape of either kind | `accepted_uncompared` and no escape | Detected in every D0 run | Detected in no D0 run |
|---|---|---|---|---|---|---|---|
| PWM master, G-SRC | mutant / behaviour | 253 / 132 | 8 / 6 | 64 / 30 | 164 / 88 | 25 / 14 | 25 / 13 |
| PWM master, G-YOS | mutant / behaviour | 158 / 117 | 5 / 4 | 24 / 19 | 115 / 87 | 19 / 11 | 19 / 14 |
| PWM earlgrey, G-SRC | mutant / behaviour | 235 / 102 | 41 / 22 | 51 / 31 | 184 / 71 | 0 / 0 | 89 / 38 |
| PWM earlgrey, G-YOS | mutant / behaviour | 155 / 92 | 30 / 13 | 44 / 25 | 111 / 67 | 0 / 0 | 50 / 30 |
| PATTGEN master, G-SRC | mutant / behaviour | 87 / 57 | 37 / 27 | 37 / 27 | 0 / 0 | 50 / 30 | 25 / 16 |
| PATTGEN master, G-YOS | mutant / behaviour | 115 / 80 | 46 / 35 | 46 / 35 | 1 / 1 | 68 / 44 | 27 / 20 |
| PATTGEN earlgrey, G-SRC | mutant / behaviour | 90 / 59 | 56 / 39 | 56 / 39 | 0 / 0 | 34 / 20 | 29 / 19 |
| PATTGEN earlgrey, G-YOS | mutant / behaviour | 115 / 73 | 84 / 50 | 84 / 50 | 1 / 1 | 30 / 22 | 22 / 14 |

Start-up stratum and concentration:

| Campaign | Escapes | First violation before the enable event | Share of escapes in the five largest mutants | in the three largest configurations | Configurations without an escape |
|---|---|---|---|---|---|
| PWM master, G-SRC | 151 | 51 | 0.55 | 0.50 | 3 |
| PWM master, G-YOS | 27 | 0 | 0.30 | 0.93 | 19 |
| PWM earlgrey, G-SRC | 221 | 22 | 0.36 | 0.34 | 6 |
| PWM earlgrey, G-YOS | 190 | 29 | 0.42 | 0.33 | 6 |
| PATTGEN master, G-SRC | 353 | 124 | 0.34 | 0.22 | 0 |
| PATTGEN master, G-YOS | 310 | 107 | 0.35 | 0.22 | 0 |
| PATTGEN earlgrey, G-SRC | 366 | 136 | 0.31 | 0.22 | 0 |
| PATTGEN earlgrey, G-YOS | 350 | 181 | 0.31 | 0.31 | 0 |

A third of the PWM master G-SRC escapes and of the PATTGEN escapes are start-up deviations
(first violation before `PWM_EN` or before the enable). The 27 PWM master G-YOS escapes lie in 5
of the 24 configurations. Per stratum, per requirement and per operator:
`results/scale_pilot/tables_pilot_v2.md`, Sections 5, 10 and 11.

### 3.5 Port against the real classes

Verdict of the port equal to the verdict of the real classes in 8911 of 8911 distinct
evaluations of the twelve campaigns. Of these, 6395 are informative (a rejection, or an acceptance
with at least one comparison), all equal; the other 2516 are acceptances with nothing compared,
on which agreement is trivial. `n_compared` equal in 5033 of 5033 jointly accepted evaluations.
No interval is given: the traces of one mutant and of one configuration are not independent
draws. The per-item decisions read from the real scoreboard's messages are consistent with its
counters in every evaluation (`excluded:compare_not_located`: 0 runs).

### 3.6 Baseline and false alarms

| IP version | Baseline runs | `agreed_legal` | Runs in which the false-alarm rule can fire (both oracle layers clean) | False alarms | Rejected |
|---|---|---|---|---|---|
| PWM master | 24 | 24 | 15 | 0 | 0 |
| PWM earlgrey | 24 | 23 | 13 (silent layer under the calibrated set; 8 under the documentation set) | 0 | 1 (`blink-004`) |
| PATTGEN master | 24 | 24 | 0 (silent ids S-06, S-07 on every run with a clear write) | 0 | 0 |
| PATTGEN earlgrey | 24 | 24 | 0 | 0 | 0 |

1. The false-alarm result is "0 in the 28 baseline runs in which the rule can fire", all of them
   PWM; for PATTGEN the pilot makes no false-alarm statement. The configuration sample does not
   enter the false-alarm regions of E04 (gaps of at most 2P + 1).
2. The rejected earlgrey PWM baseline `blink-004` (`BLINK_PARAM` X = 8, Y = 9, `DC_RESN` = 3,
   `CLK_DIV` = 0, phase delay `0xB5DC`, lead 3) is explained as a checker-side mechanism; it is
   not one of the earlgrey RTL deviations D1 to D3 of `docs/RESULTS_E05.md`, Section 3.1, and not a
   pipeline fault.
   * Not a pipeline fault: the stored baseline trace equals the trace of the audited Verilator
     runner (K4), and the audit reproduced the rejection.
   * Not D1 to D3: the specification layer is clean under the calibrated set (D1); the mode is
     blink, not heartbeat (D2); X + Y + 1 = 18 (D3). The RTL shows duty A for X + 1 = 9 and duty B
     for Y + 1 = 10 pulse cycles in every blink period of the trace (high beats per pulse cycle:
     15 x 9, 2 x 10, repeated).
   * Mechanism (by the item log of the port, which agrees with the real classes on this trace,
     63 items, 44 compared): with a non-zero phase delay the monitor emits two short items at
     every B-to-A transition (periods 5 and 11 instead of one of 16). The scoreboard advances its
     blink expectation once per item, so the expectation runs one item further ahead of the design
     in every blink period; from the second period the lead exceeds the two-item settle window and
     the item after the window is compared against the wrong phase (`did not MATCH` at cycles 473,
     761, 777).
   * Directed test on the real classes (verified, 2026-11-24): the same configuration with phase
     delay 0 is accepted (2500 lines: 156 items, 122 compared, 0 errors); with phase delay
     `0xB5DC` or `0x4000` it is rejected (163 and 164 items; 50 and 51 errors).
   * Standing: under the rule it stays `rejected_unflagged`, because the silent ids S-04 and S-05
     are set; the same ids are set on accepted baselines, so they do not account for the rejection.
     It is a false-alarm candidate of the kind E04 records for master (expectation ahead of the
     design); it is not claimed as a false alarm. Requested oracle clarification (owner of `spec/`;
     not edited): whether S-04 and S-05 flag a deviation of this trace from the default reading or
     a scenario effect.
3. Consequence in the corpus: the 115 (G-SRC) and 86 (G-YOS) activated mutant runs of that
   configuration are `excluded:baseline_rejected`.

### 3.7 Controls

| # | Control | Outcome in `pilot_v2` |
|---|---|---|
| K1 | Planted known-escape mutants | **Pass.** PWM master, `plain`: `m_en_ignored` 8 of 8 and `m_fullcycle` 8 of 8 `escape_later`, 0 `detected`. PATTGEN master: `e06_pcl_period_m` 22, `e06_extra_rep_m` 20, `e06_pda_idle_inv_m` 24 `escape_covering`, the rest `agreed_legal`; earlgrey 19, 19, 24. PWM earlgrey, `plain`: `eg_en_ignored` 8 of 8 `escape_later`; `eg_phase_ignored` 4 `escape_covering`, 1 `escape_later` of 5 flagged. The split shows that the planted PWM master escapes of E05 are violations in ignored items. |
| K2 | Planted detected mutants | **Pass.** PWM master `plain`: `m_stuck0` 8 of 8, `m_duty_half` 8 of 8, `m_phase_ignored` 6 of 6 flagged `detected`. PATTGEN: `ctl_bit_order` 6 and 7, `ctl_short` 10 and 12 `detected` (2 and 1 `rejected_unflagged`), 0 escapes. |
| K3 | Planted race-dependent mutant | **Pass.** `e06_pda_half_m`, `_e`: 24 of 24 `excluded:race_dependent`. |
| K4 | Baseline traces against the audited Verilator runners | **Pass.** sha256 equal in 24 of 24 configurations for each of the eight generated campaigns (192 of 192), run again after the restart. |
| K5 | Identity netlist | **Pass.** `not_activated` in 24 of 24 configurations, four G-YOS campaigns. |
| K6 | Re-derivation of 30 sampled runs per IP version (label-stratified, seed 7): Verilator on the mutated original source or on the regenerated netlist, oracle called directly, audited command-line replay with the owners' binaries, per-item decisions from the real scoreboard's log, separately written decision table | **Pass for every re-derivable run.** 120 sampled (30 per IP version, G-SRC, G-YOS and planted campaigns pooled): 108 re-derived, 108 traces equal, 108 labels equal (among them 12 `escape_covering`, 6 `escape_later`, 13 `accepted_uncompared`, 6 `bench_timeout`, 6 `seq_not_producible`, 6 race-dependent), 108 stored-trace hashes verified; 12 not re-derivable (`excluded:invalid`, `x` on an observed signal, which a two-state simulator does not reproduce). Records: `results/scale_pilot/rederive_pilot_v2_*.json`. Limits: same author as the pipeline; G-YOS netlists are regenerated with the shared `gen_yosys.py`; the re-derivation simulates one process per run and therefore cannot detect a shared-process defect in the pipeline (K9 does). |
| K7 | No absolute path or user name in the data | **Pass.** 0 lines in the decompressed data of `pilot_v2`, 0 files. |
| K8 | Port against real classes | Section 3.5: no disagreement. |
| K9 | Order-permutation test | **Pass.** Section 3.1, item 3. |

### 3.8 Comparison with arXiv:2611.26588

Source of the prior-art figures: `docs/PRIOR_ART_VERIFIED.md`, Table I. The two studies use
different mutant generators, different oracles, different stimulus and different counting units.
No run-level figure of this pilot has a counterpart in Table I, and none is comparable with 41 of
68. The one comparison with aligned definitions is a comparison of funnels at mutant level on
`earlgrey_1.0.0`; because the mutant sets differ, the fractions measure the generators as much as
the checkers.

| Step | Prior art, PWM | Pilot, PWM earlgrey G-SRC | Prior art, PATTGEN | Pilot, PATTGEN earlgrey G-SRC |
|---|---|---|---|---|
| Mutants | at least 62 inserted | 346 compiled | at least 124 inserted | 268 compiled |
| Never rejected | 46 pass all regression tests | 198 never rejected by the scoreboard in the replay of 24 configurations | 84 | 197 |
| of these, activated | not tabulated in this form (2 "not activated" removed later) | 92 | not tabulated (22 removed) | 103 |
| of these, without a bench time-out or unproducible sequence in any configuration | n/a (a regression fails such a test) | 92 | n/a | 26 |
| of these, with a violation established | 15 confirmed by the framework | 14 with at least one escape (12 with an `escape_covering`) | 8 | 19 |

A comparison of checkers requires the prior art's mutants run through this pipeline; they are not
in this repository.

### 3.9 SPI Host and CSRNG

Not run. No SPI Host or CSRNG mutant was generated, simulated or labelled. What was done:

1. Candidate counts by text enumeration (`gen_src.enumerate_file`): SPI Host 1330 (master) and
   1369 (earlgrey); CSRNG 1642 and 2269.
2. Reading of `rtl_harness/spi_host/check_sv2v.py`, `run_rtl.py`, `harness/formal_spi_host/e07lib.py`
   and the corresponding CSRNG files, with these findings: the pipeline's fast path (sv2v
   translation simulated by Icarus) does not carry over. The SPI Host sv2v check replays request
   inputs recorded from the Verilator testbench of the unmodified design, which is not valid for
   a mutant whose bus timing differs; CSRNG has no sv2v check (`AGENTS.md`, Section 5.2, fact 6).
   Each mutant therefore needs a Verilator build of the full harness.
3. One private Verilator build of the unmodified SPI Host harness (same command as
   `run_rtl.build`, private directory, removed afterwards): 17.3 s, 52 MB of build directory
   (verified, load average 19). CSRNG: not measured.

Why the extension was not carried out in this session: it requires two new adapters (event-trace
packing and hashing, the escape rules of E07 and E08 including the six pin-order resolutions and
the `TIMEOUT` and `INVALID` verdicts, a covering-item rule for each scoreboard) and their controls;
the isolated rerun of the pilot took 99 minutes of the session; free disk fell to 3.2 GiB during
the rerun (27 GiB after the restart). No SPI Host or CSRNG process was running when checked (`ps`, 09:19). The work items
and measured prerequisites are in `docs/SCALE_PLAN.md`, Section 11.

### 3.10 Throughput, storage, commands

Throughput (3 workers, shared machine, every design simulated twice): 0.65 to 4.06 distinct
evaluations per second per campaign; over the whole pilot 8911 distinct evaluations and 59 136
records in 5925 s, 1.50 distinct evaluations and 10.0 records per second. Per campaign and per
stage: `docs/SCALE_PLAN.md`, Section 7. Storage: 6 174 350 bytes, 104 bytes per record. Projection
(labelled; basis in the plan): 10^5 records, about 1.5 x 10^4 distinct evaluations, 2.8 h on this
machine while shared; 10^6 records 28 h. A projection in records is a projection of repetitions:
the evidence of the pilot is 835 distinct behaviours and 5559 distinct labelled D0 traces on 96
configurations, in 6.2 MB.

```
build/scale_pilot_v2/run_all.sh          # twelve campaigns; command lines in docs/SCALE_PLAN.md, Section 12
.venv/bin/python tools/scale/stats.py pilot_v2 --previous pilot_v1
.venv/bin/python tools/scale/check_baseline.py pilot_v2 pwm_master_src pwm_eg_src pattgen_master_src pattgen_eg_src pwm_master_yosys pwm_eg_yosys pattgen_master_yosys pattgen_eg_yosys
.venv/bin/python tools/scale/rederive.py pilot_v2 --ip pwm|pattgen --version master|eg --n 30 --seed 7
```

The labelling code of all twelve campaigns is one tree: `labelling_code_sha256`
`cf8c5359...c7b231` in `results/scale_pilot/MANIFEST_pilot_v2.json`, equal to the files on disk
after the restart. `repo_commit` differs between campaigns (the lead committed during the run) and
does not identify the pipeline code, which is uncommitted.

### 3.11 Claims a paper may make

Each claim is for the unmodified monitor and scoreboard classes in the reduced replay
environment, in the slice of Section 1, on the stated mutant set and the 24 sampled configurations
per IP version. Revision 2 is not re-audited; the ceiling for any statement is
`docs/AUDIT_SCALE_PILOT.md`, Section 10.3, with the numbers of `pilot_v2`.

1. 2426 compiled first-order source and netlist mutants of OpenTitan PWM and PATTGEN (two pinned
   versions each) were simulated in 24 configurations per IP version, one simulator process per
   run; 1538 changed a sampled trace, with 835 distinct behaviours; 888 never changed one and are
   not shown to be equivalent.
2. PWM master, G-SRC: of 3515 runs in which a mutant violates the documentation oracle while the
   unmodified RTL is clean and accepted, the real scoreboard rejects 2656 (0.756), accepts 708
   without any later comparison (0.201) and accepts 151 with a later comparison (0.043; 0.047 per
   distinct behaviour; 0.070 per distinct trace); in 10 of the 151 the item that carries the
   violation was compared.
3. PWM `earlgrey_1.0.0`, G-SRC: of 2704 such runs, 560 are rejected (0.207) and 2144 accepted,
   1923 of them without any comparison after the violation; 130 with the carrying item compared.
4. PATTGEN master, G-SRC: of 3421 activated mutant runs, 1436 end without the done interrupt,
   which the bench fails by time-out, and 264 with a sequence the bench cannot produce; of the 1097
   remaining specification-violating, race-free runs the scoreboard rejects 744 and accepts 353
   with the pattern compared. The escape figure is 0.103 over activated runs, 0.139 with the bench
   time-outs counted as detections, 0.322 over the 1097, 0.357 per distinct behaviour. All four
   numbers belong in one sentence.
5. The checker ports and the real classes return the same verdict on 8911 distinct traces, 6395 of
   which exercise a comparison or a rejection.
6. Run isolation matters: 366 runs of 18 mutants, among them 14 labelled `escape`, changed when
   each run received its own simulator process.

Claims a paper may not make from this pilot: any single "escape rate" of a scoreboard without its
denominator; that an `escape_later` run shows the scoreboard comparing and passing a violation;
that `accepted_uncompared` runs are escapes in the audited sense; that a bench time-out is a
detection by the scoreboard, or an escape; that never-activated mutants are equivalent; any rate
"per mutant" without the distinct-behaviour count; "0 false alarms in 96 runs" (0 in 28 in which
the rule can fire; none for PATTGEN); that `blink-004` is a false alarm; a comparison of any pilot
rate with 41 of 68; the number of records or of bytes as a measure of evidence; any statement for
the dvsim bench, for SPI Host or CSRNG, of regression escape rates, of mutant realism, or of
novelty (`AGENTS.md`, Section 3.1, rule 7).

## 4. Corrections to earlier claims

Corrections required by `docs/AUDIT_SCALE_PILOT.md`, Section 11, and how each was applied.

| # | Earlier claim (revision 1) | Correction | Evidence |
|---|---|---|---|
| R1 | Runs of a mutant were simulated in one process; 157 PWM master escapes | One simulator process per run; order-permutation control on every design (2430 of 2430 equal); pilot rerun. 366 runs of 18 mutants changed; 14 `escape` labels (6 PWM master, 8 PWM earlgrey) were artefacts; PWM master G-SRC has 151 escapes | Sections 3.1, 3.2; `tools/scale/scale_lib.py` (`run_sim_isolated`), `campaign.py` |
| R2 | `excluded:timeout`, `excluded:scn_oob`; PATTGEN "0.288" and "0.302" as the rate | Labels `bench_timeout` and `seq_not_producible`; every figure under D1, D2, D0, D0r, D3, D4, S, T in the lead table; no figure singled out | Section 0; `label.py`, `stats.py` |
| R3 | Race rule on acceptances only | Race-flagged specification-violating runs excluded in both directions; counts by verdict reported; D0r shows the effect | Section 3.3, item 2 |
| R4 | Mutant-level tables counted every mutant | Behaviour signatures; generated, activated and distinct-behaviour counts side by side; rates per behaviour (S) and per trace (T); statement that never-activated mutants are not shown equivalent | Sections 3.1, 3.4 |
| R5 | One label `escape`; compared-item positions taken from the port and not stored | Per-item decisions of the real scoreboard stored per distinct trace (`real_items`); `escape_covering` and `escape_later` | Section 0; `traces.jsonl.gz` |
| R6 | "0 false alarms in 96 runs"; earlgrey silent layer under the documentation set; `blink-004` unexplained | "0 in 28 runs in which the rule can fire, none for PATTGEN"; silent layer under the calibrated set; `blink-004` explained and tested | Section 3.6 |
| R7 | Manifest without code hash; master campaigns without wrapper and testbench hashes; gzip bytes not reproducible | `pipeline_code` per campaign and one `labelling_code_sha256`; wrapper, testbench, base netlist and per-mutant netlist hashes; gzip header time 0 | `MANIFEST_pilot_v2.json`; `mutants.jsonl` (`netlist_sha256`) |
| R8 | Cluster bootstrap over mutants only | Two-level bootstrap over distinct behaviours and configurations; conditions stated; stage 2 raises configurations before mutants | Section 3.4; `docs/SCALE_PLAN.md`, Sections 8, 10 |
| R9 | Start-up deviations not separated | `viol_before_enable` per run; start-up stratum and concentration table | Section 3.4 |
| R10 | "Direct counterpart of the 564-mutant study"; comparison table aligning unlike rows | Phrase removed from the plan; comparison restated as a funnel with aligned definitions | Section 3.8; `docs/SCALE_PLAN.md`, Section 1 |
| R11 | Projections in labelled runs; expanded form 15 kB per run; "20 GB-class" sizing | Projections in distinct evaluations beside records; expanded form 7.7 to 9.9 kB per run (audit's measurement); size in bytes stated not to be a measure of evidence | Section 3.10; plan, Sections 6, 7 |
| R12 | Re-derivation on the master campaigns only | Extended to both earlgrey versions and all G-YOS campaigns; the author is unchanged | K6 |

Further corrections:

| # | Earlier claim | Correction | Evidence |
|---|---|---|---|
| C1 | Revision 1, claim 7: "55 of 55 re-derivable sampled labels" as a control of the labels | The control did not detect the isolation defect: the 5 not re-derivable runs were its visible part | audit, Sections 2.3, 2.5 |
| C2 | Revision 1, Section 3.5: Wilson bound "at least 0.9956" on port agreement | Withdrawn; traces are not independent draws | Section 3.5 |
| C3 | Revision 1, claim 1: "every label is recomputable from stored data" | True in `pilot_v2` only: the per-item decisions are now stored | Section 0 |
| C4 | Incident of 07:23 (coordinator's notice): `scripts/setup.sh` run by another agent | No campaign of either pilot ran across the window; K4 holds for both pilots; sources are private hashed copies in every campaign of `pilot_v2` | revision-1 file, Section 4; K4 |
| C5 | Restart of the machine at about 11:03 | All twelve campaigns had ended; completeness verified (Section 2, item 4); post-processing repeated | Section 2 |

## 5. Open items

1. Not yet established: that revision 2 of the tools and labels is correct. Required: a re-audit;
   first targets in Section 6, item 1.
2. Not yet established: the PATTGEN per-item decision from the real scoreboard's own messages (it
   is derived from the published order and `n_compared`, one item per pattern).
3. Not yet established: mechanism attribution of the escapes (class tags of E05 and E06).
4. Not yet established: equivalence of the 888 never-activated mutants.
5. Not yet established: any result for SPI Host and CSRNG (Section 3.9).
6. Not yet established: whether `blink-004` is a false alarm (oracle clarification on S-04, S-05).
7. Not yet established: behaviour of any label in the dvsim bench.
8. Rows for the lead (`AGENTS.md`, Section 8, rule 6). `README.md`, Section 4: "Scale campaign:
   pilot at revision 2 (`docs/RESULTS_SCALE_PILOT.md`), audited at revision 1
   (`docs/AUDIT_SCALE_PILOT.md`: fit after corrections), revision 2 not re-audited; PWM and PATTGEN
   only". `MEMORY.md`, pitfalls: "a batch simulation that shares one simulator process between
   configurations leaks state for mutants without a reset; one process per run and an
   order-permutation control"; "a PATTGEN escape figure moves by a factor of 3 to 4 with the
   denominator; report all"; "on PWM master most accepted violations lie in ignored items
   (`escape_later`)". `AGENTS.md`, Section 10: 27 GiB free after the restart.

## 6. Next steps

1. Lead: re-audit of revision 2. Completion: an audit file. What it should attack first: (a) the
   covering-item split, in particular the PATTGEN rule and the PWM boundary case of a violation on
   the line of a rising-edge item; (b) the `invalid` class, 476 runs, which now absorbs every
   mutant without a reset; (c) the two-level bootstrap and the choice of behaviours as clusters;
   (d) the `blink-004` mechanism, which rests on the port's item log; (e) whether one process per
   run is isolation for the G-YOS netlists with removed clocks.
2. Scale agent, after the re-audit: stage 2 of `docs/SCALE_PLAN.md`. Completion: the criteria of
   its Section 10.
3. Owner: publication, hosting and name decisions before stage 3.
