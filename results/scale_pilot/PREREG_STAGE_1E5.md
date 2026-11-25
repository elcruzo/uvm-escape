# Pre-registration: 10^5-record stage of the ESCAPE corpus (PWM and PATTGEN, both versions)

Date: 2026-11-24. Author: scale agent (subagent of the lead). Status: **registration only; the
stage has not been started; no directory `stage_1e5` exists.** By `AGENTS.md`, Section 3.5, L17,
the lead commits and pushes this file and `PREREG_STAGE_1E5.sha256` before the first run; the
runner refuses to start if the file does not match the recorded hash. Design:
`docs/SCALE_PLAN.md`, Section 14. Ceiling for every statement made from the stage:
`docs/AUDIT_SCALE_PILOT_02.md`, Section 11. Label revision 3 of the pipeline is unaudited.

## 1. Purpose and what the stage cannot show

The stage raises the number of configurations per mutant from 24 to 96, on the mutant sets of the
pilot, and adds configurations with `PHASE_DELAY` = 0 for earlgrey PWM. It adds traces and
configurations; it adds no mutant and therefore few or no behaviours. Every escape is reported as
an instance of a mechanism established before the campaign (`docs/AUDIT_E05.md`, Section 3.1;
`docs/AUDIT_E06.md`, Section 3.1). The stage makes no claim of discovery, closure, completeness of
a class list, a regression escape rate, mutant realism or novelty, and none for the dvsim bench.

## 2. Campaigns

Generator: G-SRC (`tools/scale/gen_src.py`), every first-order candidate (`--n 400` exceeds each
candidate count), seed `20261124`. The mutant order of a campaign is the seeded sample order.

| Campaign directory | IP, version | Mutants generated | Expected to compile (pilot) | Batches of 40 |
|---|---|---|---|---|
| `pwm_master_src` | PWM, master | 345 | 345 | 9 |
| `pwm_eg_src` | PWM, `earlgrey_1.0.0` | 346 | 346 | 9 |
| `pattgen_master_src` | PATTGEN, master | 269 | 267 | 7 |
| `pattgen_eg_src` | PATTGEN, `earlgrey_1.0.0` | 270 | 268 | 7 |
| Total | | 1230 | 1226 | 32 |

Target: 1226 x 96 = 117 696 mutant records and 384 baseline records (118 080 records). G-YOS is
not part of the stage.

## 3. Configurations

96 per campaign, shared by all mutants of the campaign; equal allocation over the strata; one
stream per stratum, `random.Random("20261124/<ip>/<version>/cfg/<stratum>")`, drawn by
`sample_config` of `tools/scale/scale_lib.py` (ranges: `docs/SCALE_PLAN.md`, Section 4). The first
configurations of a stratum that existed in the pilot are the pilot's.

| Campaign | Strata | Configurations per stratum |
|---|---|---|
| `pwm_master_src` | `plain`, `blink`, `htbt` (non-zero `PHASE_DELAY` by construction of the sampler, except by chance) | 32 |
| `pwm_eg_src` | `plain`, `blink`, `htbt`, `plain_ph0`, `blink_ph0`, `htbt_ph0`; the `_ph0` strata have `PHASE_DELAY` = 0 (correction C8: the earlgrey sequences never write a non-zero value) | 16 |
| `pattgen_master_src`, `pattgen_eg_src` | `pd0_single`, `pd0_rep`, `pdN_single`, `pdN_rep` | 24 |

Earlgrey PWM statistics are reported separately for the three `_ph0` strata and the three others;
only the `_ph0` figures are in the range the earlgrey sequences generate with respect to this
field. No figure is regression-shaped in any other respect.

## 4. Pipeline, labels, exclusions

Pipeline: `tools/scale/campaign.py` (revision 3): private hashed copy of the sources; one simulator
process per run; one simulation pass; initial-value control per mutant; oracle, checker port and
replay through the real UVM classes once per distinct (configuration, trace); per-trace analysis;
labels by `tools/scale/label.py`, revision 3. Labelling code hash (campaign.py, scale_lib.py,
label.py, gen_src.py, gen_yosys.py, tb/*): `2f72c02765f600ff78d1404ee960dc93ad3ab441226936ac7fa92021729b519e`.
Statistics: `tools/scale/stats.py`, sha256 `b435cd26aaacaab51cc9cdf96efc0dc5260201b9a14ed115b881197b367622ea`.
No file under `tools/scale/` is changed between this registration and the end of the stage; a
change voids the registration and is reported.

Label classes of a mutant run: `escape_matched`, `escape_unmatched`, `accepted_uncompared`,
`accepted_no_item`, `detected`, `m_subbeat`, `bench_timeout`, `seq_not_producible`,
`rejected_unflagged`, `agreed_legal`, `not_activated`, `excluded:<reason>`. Baseline:
`agreed_legal`, `false_alarm_candidate`, `rejected_unflagged`, `excluded:<reason>`.

Rules fixed here:

1. Escape = `escape_matched` + `escape_unmatched`: specification violation under the default
   reading (earlgrey PWM: both parameter sets); baseline of the same configuration
   specification-clean under the calibrated setting and accepted by the real classes; ACCEPT by the
   real classes with a compared item at or after the first violation; not race-dependent; not
   M-SUBBEAT; not dependent on an uninitialised register (L8).
2. `m_subbeat` (one-clock pin delay at `CLK_DIV >= 1`, class M-SUBBEAT, refuted as an escape class
   by `docs/AUDIT_E05.md`, Section 2.2) is outside every escape count and every denominator except
   D1, on both PWM versions. The earlgrey standing is the re-audit's ("by the same argument").
3. Exclusions: `invalid` (x or z on an observed signal, incomplete simulation, harness error,
   trace dependent on an uninitialised register); `cfg_oob`; `replay_timeout`; `race_dependent`
   (accepted or rejected); `baseline_unclean`, `baseline_rejected`, `baseline_excluded`;
   `compare_not_located`. Each is counted and reported per campaign; none enters a rate.
4. `bench_timeout` and `seq_not_producible` are labels, not exclusions; they enter D3 and D4.
5. A baseline `false_alarm_candidate` is reported as a candidate with the four qualifications of
   `docs/RESULTS_SCALE_PILOT.md`, Section 3.5, and is not investigated in this workstream.

## 5. Denominators and statistics to be reported

All of the following, per campaign, in one table; none singled out; no other denominator is
introduced after the data are seen.

| Name | Runs |
|---|---|
| D1 | all activated runs |
| D2 | activated runs with a specification violation (without `m_subbeat`) |
| D0 | labels `escape_matched`, `escape_unmatched`, `accepted_uncompared`, `accepted_no_item`, `detected` |
| D0r | D0 plus race-flagged runs |
| D3 | D0 plus `bench_timeout`, counted as detected by the bench |
| D4 | D3 plus `seq_not_producible` |
| S | D0, one representative mutant per distinct behaviour (identical traces on all 96 configurations) |
| T | distinct (configuration, trace) pairs in D0 |

Statistics: counts of every label; `escape`, `escape_matched`, `escape_unmatched`,
`accepted_uncompared`, `accepted_no_item`, `detected` under every denominator; S with the interval
of S and the pooled D0 ratio with its own interval (two-level bootstrap over distinct behaviours
and configurations, 1000 resamples, seed 1, 95 % percentile); generated, compiled, activated,
distinct behaviours per campaign and merged per IP version; never-activated mutants by composition
(none claimed equivalent); mutant-level and behaviour-level counts; per stratum (for `pwm_eg_src`
the `_ph0` strata separately); `m_subbeat` counts with replay verdicts; relation of escapes to the
baseline; start-up stratum; concentration; baseline labels with the number of runs in which the
false-alarm rule can fire; port against real classes over distinct evaluations with the
informative subset; throughput in distinct evaluations and records per second; comparison of the
24 pilot configurations inside the stage with `pilot_v2_r3` (the label of the same run must be
equal; a difference is reported as a defect), by a comparison script written after the stage as a
new file, which changes no registered file.

## 6. Controls

| # | Control | Criterion | When |
|---|---|---|---|
| K1, K2, K3 | Planted mutants through the same driver at the stage's 96 configurations (`--gen planted`; lists of `docs/RESULTS_SCALE_PILOT.md`, revision 2, Section 3.7), four campaigns | PWM `plain` strata: `m_en_ignored`, `m_fullcycle`, `eg_en_ignored` at least one escape and no `detected`; `m_stuck0`, `m_duty_half`, `m_phase_ignored` every D0 run `detected`. PATTGEN: `pcl_period`, `extra_rep`, `pda_idle_inv` at least one escape, no `detected`; `ctl_bit_order`, `ctl_short` no escape; `pda_half` every violating run `excluded:race_dependent` | after the stage; outside the time limit |
| K4 | Baseline hashes: `tools/scale/check_baseline.py stage_1e5 <four campaigns>` | sha256 of every stored baseline trace equal to the audited Verilator runner's, 384 of 384 | after the stage |
| K5 | Initial-value control (C5): x-state probe at reset release; deposit of a seeded random value and of its complement on every register uninitialised at release; a run whose trace changes is `excluded:invalid` | inline, every mutant; the count of mutants and runs is reported; a failed probe marks every run of the mutant invalid | during the stage |
| K6 | Re-derivation: `tools/scale/rederive.py stage_1e5 --ip <ip> --version <v> --n 30 --seed 7`, four IP versions (earlgrey included), label-stratified | trace and label equal for every re-derivable run; same author as the pipeline, stated | after the stage |
| K7 | No absolute path or user name in the data | `grep` over the decompressed data returns nothing | after the stage |
| K8 | M-SUBBEAT control | no run with the tag carries an escape, accepted or detected label | from the summary |
| K9 | Order permutation | **Not run in this stage.** With one simulator process per run the test compares independent processes and cannot fail (`docs/AUDIT_SCALE_PILOT_02.md`, Section 6.1); it passed on 2430 of 2430 designs in `pilot_v2`. Its place is taken by K5 and K10 | n/a |
| K10 | Checkpoint integrity: every batch directory carries `batch.json` with the sha256 of its files; `plan.json` is equal at every restart; record ids are unique and their number equals (designs with a simulation) x 96 per finished batch | all hold; a violation voids the campaign | after the stage |

Driver tests before the registration (private scratch, removed): smoke runs on PWM master, PWM
earlgrey with the six strata and PATTGEN earlgrey; a run killed by its process id in the third
batch and resumed, and a run truncated with `--finalize` and completed later: `runs.jsonl.gz` and
`traces.jsonl.gz` byte-identical to those of an uninterrupted run, `mutants.jsonl` identical, 200
of 200 distinct record ids.

## 7. Execution and stop rules

Command, from the repository root, started by the scale agent on the lead's instruction after the
commit and push of this registration:

```
tools/scale/run_stage_1e5.sh
```

It runs `campaign.py --gen src --name stage_1e5 --n 400 --configs 96 --seed 20261124 --jobs 2
--batch-size 40 --max-batches 1 --max-load 30 --min-free-gib 6 --stop-free-gib 4` for the four
campaigns in turn, one batch per invocation, into `$UVM_ESCAPE_DATA/stage_1e5/` (default
`<repository>/../uvm-escape-data/stage_1e5/`). Runner sha256: `0b9ca45e3a61de4e32980c5abd2b16327c99ae67e08b09b9cf14463b1f35755c`.

| Rule | Value |
|---|---|
| Workers | 2 |
| Load | 1-minute load average above 30 before a batch: wait up to two minutes, then run that batch with one worker |
| Disk | free space under 6 GiB before a batch: wait, up to 30 minutes; under 4 GiB: stop, finalise, exit status 3 |
| Time | hard limit of 5 hours (18 000 s) of accumulated runner time, kept across restarts; at the limit no further batch is started |
| Interruption | at most the batch in progress is lost; the runner is started again with the same command and resumes; a restart with a different plan is refused |
| Truncation | if the stage ends by the time or disk rule, each campaign is finalised from its complete batches and reported as a **truncated stage** with the number of batches, mutants and records per campaign; no figure is extrapolated to the registered target; the mutants present are the first batches of the seeded order |
| Expected duration (not a criterion) | 118 080 records at the pilot's 10 records per second: about 3.3 hours; the pilot ran two simulation passes with 3 workers under other load, so this is not a measurement of the stage |

Reporting: `tools/scale/stats.py stage_1e5` writes `results/scale_pilot/*_stage_1e5.*`; no stored
table of another data set is overwritten. Results are reported whatever they are, including a
stage that ends truncated, a control that fails, or a label that differs from the pilot.

## 8. Deviations

Any deviation from this document is listed in the results document with its cause, before the
numbers. Known in advance: none.
