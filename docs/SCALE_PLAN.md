# SCALE_PLAN: from four case studies to a labelled corpus of checker decisions

Date: 2026-11-24. Author: scale agent (subagent of the lead). Revision 3, after the re-audit
`docs/AUDIT_SCALE_PILOT_02.md` (verdict on revision 2: fit after 13 listed corrections). Revisions
1 and 2 are kept as `results/scale_pilot/SCALE_PLAN_revision1.md.txt` and `_revision2.md.txt`; the
changes are listed in Sections 13 and 14. **Revision 3 is unaudited.** Status: design with a pilot
re-labelled at label revision 3 (`docs/RESULTS_SCALE_PILOT.md`, data `pilot_v2_r3`). The
10^5-record stage is **not started**. It is registered in
`results/scale_pilot/PREREG_STAGE_1E5.md` (sha256 `c390181345ec3417395fdfd6cac03fa817ce5daf9f20e4c3b37e58bae040e8f6`; to be committed and pushed by the lead
before the first run, L17). The batch driver (`tools/scale/campaign.py`, revision 3) passed a smoke
test and an interruption test on small batches (`docs/RESULTS_SCALE_PILOT.md`, Section 3.9); the
runner `tools/scale/run_stage_1e5.sh` has not been run. Correction of 2026-11-24 (late): this
paragraph stated that the stage was not pre-registered and the driver never executed. Sections 5.4, 5.5, 8 and 9 are superseded where Section 14 says so; Sections 2, 7
and 11 report measurements of `pilot_v2` and are unchanged, except the behaviour count below.

Evidence labels follow `AGENTS.md`, Section 3.1. Every number is measured in the pilot `pilot_v2`
and carries its source, or is marked **projection** with its basis. Working name of the product:
**ESCAPE corpus** (no name search was made).

## Contents

1. Objective and product
2. Mutant generation
3. Activation, duplicates and equivalence
4. Configuration and timing sampling
5. Labelling pipeline
6. Storage
7. Throughput
8. Statistics the paper will report
9. Threats and controls
10. Staged plan
11. What the 10^5-run stage needs
12. Tools
13. Changes against revision 1

## 1. Objective and product

For each IP and version, a set of design variants (the unmodified RTL and automatically generated
mutants) is simulated over a stratified set of configurations and event timings, and every run is
labelled by tools:

| Recorded per run | Source |
|---|---|
| Pin-level trace (content-addressed) | RTL simulation of the variant, one simulator process per run |
| Oracle verdict, two layers, requirement ids, first violation line, per parameter set | Documentation-only oracle of the IP |
| Verdict of the real UVM monitor and scoreboard, counts, report lines, and the decision on every item | Replay engine of the IP (unmodified classes) |
| Verdict of the checker port, counts | Python port |
| Baseline status of the same configuration | Unmodified RTL, same pipeline |
| Flags and label | Section 5 |

Relation to arXiv:2611.26588 (`docs/PRIOR_ART_VERIFIED.md`, Table I). Both studies insert faults
into the same IPs and ask which ones the checker accepts. They differ in the mutant generator
(LLM-inserted bugs against exhaustive first-order operators and netlist bit faults), in the
stimulus (regression tests at one seed against 24 single-channel replays), in the judge (LLM with
formal qualification against a documentation oracle) and in the counting unit (mutant against
run). The corpus is not a counterpart of that study and no rate of one is comparable with a rate
of the other; the one aligned comparison is the funnel of `docs/RESULTS_SCALE_PILOT.md`,
Section 3.8.

Scope limits of every statement about the corpus: reduced replay environment; one PWM channel, one
PATTGEN pattern on channel 0; the configuration slice of Section 4; the oracle's admissibility.
Scale is reported as mutants, distinct behaviours, labelled runs and distinct traces. Size in
bytes is not a measure of evidence.

## 2. Mutant generation

| Generator | What it mutates | Implementation |
|---|---|---|
| G-SRC (primary) | One line of the original SystemVerilog of the datapath files: AOR, ROR, LOR, NEG, UOD, CONST, MISS, OBO, STUCK, DROP | `tools/scale/gen_src.py`; candidate list a deterministic function of the source; the pilot uses every candidate |
| G-YOS (secondary) | One cell port bit of the elaborated netlist of the sv2v translation (`inv`, `const0`, `const1`, `cnot0`, `cnot1`) | `tools/scale/gen_yosys.py`; `mutate -list 4N -seed S`, primitive modules dropped, first N kept |
| MCY | Same pass as G-YOS with a task database | Runs in the container image only (`mcy --help`, verified); no MCY project was run |

Measured (verified, `results/scale_pilot/summary_pilot_v2.json`):

| Campaign | Generated | Compiled | Activated | Distinct behaviours | Never activated |
|---|---|---|---|---|---|
| PWM master, G-SRC | 345 | 345 | 259 | 135 | 86 |
| PWM master, G-YOS | 300 | 300 | 160 | 119 | 140 |
| PWM earlgrey, G-SRC | 346 | 346 | 240 | 107 | 106 |
| PWM earlgrey, G-YOS | 300 | 300 | 156 | 93 | 144 |
| PATTGEN master, G-SRC | 269 | 267 | 169 | 80 | 98 |
| PATTGEN master, G-YOS | 300 | 300 | 192 | 112 | 108 |
| PATTGEN earlgrey, G-SRC | 270 | 268 | 170 | 82 | 98 |
| PATTGEN earlgrey, G-YOS | 300 | 300 | 192 | 107 | 108 |
| Total | 2430 | 2426 | 1538 | 835 | 888 |

"Never activated" includes the mutants that are invalid in every run or in part (at revision 3:
889 = 863 equal to the baseline in every run, 18 invalid in every run, 8 invalid in part). The
behaviour counts of the table are per campaign: 835 in total. Merged over the two generators of an
IP version, which share their configurations, the corpus has **703 distinct behaviours** (212,
168, 166, 157), and 1537 activated mutants after the initial-value control. Build per mutant:
0.4 to 2.2 s (G-SRC: sv2v and iverilog), 0.13 to 0.31 s (G-YOS). G-SRC candidate counts for the IPs
not piloted (text enumeration only): SPI Host 1330 and 1369, CSRNG 1642 and 2269.

Decision, unchanged: G-SRC primary (every mutant is one attributable source edit; exhaustive use
removes mutant sampling), G-YOS secondary (supply; the engine of MCY). Consequence stated by the
audit and adopted: the number of distinct behaviours, not the number of mutants, is the unit of
supply; 345 PWM master mutants are 135 behaviours, and adding configurations adds no behaviour.

## 3. Activation, duplicates and equivalence

1. A run whose trace equals the baseline trace of its configuration is `not_activated`; a mutant
   without an activated run is never activated. Neither enters a rate.
2. Never-activated mutants are **not shown to be equivalent**: no equivalence check is run. Stage 2
   adds an `sby` equivalence check on the observed outputs for this set.
3. Behaviour signature of a mutant: the tuple of its trace hashes over the configurations
   (`signature_sha256` in `mutants.jsonl`). Mutants with one signature are one distinct behaviour.
   Every table reports generated, activated and distinct-behaviour counts side by side, and every
   rate is given per distinct behaviour and per distinct trace beside the raw one.
4. Evaluation is per distinct (configuration, trace); the count is reported with every campaign.

## 4. Configuration and timing sampling

One configuration set per IP version, shared by all mutants; equal allocation over strata; one
random stream per stratum, `random.Random(f"{seed}/{ip}/{version}/cfg/{stratum}")`.

| IP | Strata | Ranges in the pilot | Regression range | Event timing |
|---|---|---|---|---|
| PWM | `plain`, `blink`, `htbt` (8 each) | `CLK_DIV` 0..3, `DC_RESN` 0..3, `BLINK_PARAM.X`, `Y` 0..9 (heartbeat `Y` in {0x7ff, 0x1fff, 0x3fff}); at most 2500 lines | `CLK_DIV` 0..`MAX_CLK_DIV`, `DC_RESN` 0..14 | `CNTR_EN` on line 9..14; `PWM_EN` 1 to 2P + 1 lines later; scoreboard lead 3 or 4 |
| PATTGEN | `pd0_single`, `pd0_rep`, `pdN_single`, `pdN_rep` (6 each) | `PREDIV` 0..20, `LEN` 0..10, `REPS` 0..30, inactive levels 0, at most 1500 pattern lines | same without the length limit | enable line 15..29; clear lag 3..8; disable lag clear + 2..8; master: agent update on line 12 or 14 |

The 24 configurations are one fixed draw. The audit measured its coverage (lead 4 in 17 of 24 PWM
master configurations; PATTGEN `REPS` at most 10) and the per-configuration spread (PWM master: 3
configurations hold 0.50 of the escapes). Stage 2 raises the configuration count before the
mutant count (96 per IP version), and every interval resamples configurations (Section 8).

## 5. Labelling pipeline

### 5.1 Stages (`tools/scale/campaign.py`)

0. Private, content-hashed copy of every RTL source, the wrapper and the testbench; nothing under
   `build/ipgen`, `artifacts/` or `rtl_harness/` is read afterwards.
1. Configurations.
2. Baseline: sv2v translation and simulation of the unmodified sources.
3. Mutant generation and build.
4. Simulation, **one simulator process per run**. Every design is simulated twice, in the stored
   order and in a seeded permutation of it; the two traces of each configuration are compared
   (order-permutation control, stored per mutant as `order_test`).
5. Oracle and checker port, once per distinct (configuration, trace).
6. Replay through the real UVM classes, once per distinct (configuration, trace), with the
   per-item decisions read from the scoreboard's own messages (PWM: `+replay_verbose`).
7. Label (`tools/scale/label.py`, label revision 2).
8. Storage.

### 5.2 Verdict sources

| | PWM | PATTGEN |
|---|---|---|
| Oracle | `spec/pwm_spec_model.py`. Earlgrey: violation only under both parameter sets (`doc`; `LAT=1, EN_LAT=0`); baseline and silent layer under the calibrated set (`docs/RESULTS_E05.md`, Section 3.1) | `spec_pattgen/pattgen_spec_model.py`, `PREDIV_W = 5`; violation under default parameters; baseline clean under `LAT_OPEN = 0`; both verdicts stored |
| Real classes | `harness/replay` binary (private copy), `plan_writes` with the configuration's lead | `harness/replay_pattgen` binary (private copy), `prepare` with the configuration's agent lag |
| Port | `checker_models/pwm_checker_model.py` | `checker_models/pattgen/pattgen_checker_model.py` |

### 5.3 Flags

| Flag | Condition | Effect |
|---|---|---|
| `invalid` | `x` or `z` on an observed signal; simulation incomplete; harness error | `excluded:invalid`. With one process per run, a mutant that removes a reset assignment shows `x` in every run and is excluded as a whole. |
| `bench_timeout` | PATTGEN: `intr_done` never rises within the trace window | Label `bench_timeout` (mutant). The bench ends such a test by time-out and fails it (`docs/AUDIT_E06.md`, E6): a detection by the bench, not by the scoreboard. |
| `scn_oob` | Replay planner: the sequence-side actions fall in an order the sequence cannot produce | Label `seq_not_producible` (mutant). |
| `race` | PATTGEN: `pda` changes on the line of a sampling edge of `pcl`. PWM: no criterion defined | A specification-violating run with the flag is `excluded:race_dependent`, accepted or rejected. |
| `cfg_oob`, `replay_timeout` | Outside the slice; replay process timed out | `excluded:<reason>` |
| `viol_before_enable` | First violation before `PWM_EN` (PWM) or before the enable (PATTGEN) | Recorded; reported as the start-up stratum. |

### 5.4 Labels of a mutant run (first matching row decides)

| # | Condition | Label |
|---|---|---|
| 1 | `invalid` | `excluded:invalid` |
| 2 | Trace equals the baseline trace | `not_activated` |
| 3 | `cfg_oob`; baseline not `agreed_legal`; replay time-out | `excluded:cfg_oob`, `excluded:baseline_unclean`, `excluded:baseline_rejected`, `excluded:baseline_excluded`, `excluded:replay_timeout` |
| 4 | `bench_timeout` | `bench_timeout` |
| 5 | `scn_oob` | `seq_not_producible` |
| 6 | No specification violation: real ACCEPT / REJECT | `agreed_legal` / `rejected_unflagged` |
| 7 | Specification violation, `race` | `excluded:race_dependent` |
| 8 | Specification violation, real REJECT | `detected` |
| 9 | ACCEPT; the item that carries the first violation was compared | `escape_covering` |
| 10 | ACCEPT; the carrying item was ignored and a later item was compared | `escape_later` |
| 11 | ACCEPT; no item at or after the violation was compared | `accepted_uncompared` |
| 12 | Per-item decisions inconsistent with the counters | `excluded:compare_not_located` |

Baseline run: `excluded:rtl_spec_violation`; `agreed_legal`; `false_alarm` (REJECT, both layers
clean); `rejected_unflagged` (REJECT, silent layer not clean). The carrying item: PWM, the first
item emitted after the violation line, or on it by a rising-edge item (`docs/RESULTS_E05.md`, 3.2
item 3); PATTGEN, the first item published on or after the violation line. PATTGEN publishes one
item per pattern, and the per-item decision is derived from the published order and `n_compared`.

Superseded at label revision 3 (Section 14): the split by the item that carries the first
violation does not say whether violating behaviour was compared (in 228 of 350 `escape_later` runs
a later violating line is carried by a matched item; `docs/AUDIT_SCALE_PILOT_02.md`, Section 5.2).
The two sentences that stood here are withdrawn.

### 5.5 Denominators

No rate is "the" rate. Every acceptance count is reported under all of:

| Name | Runs in the denominator |
|---|---|
| D1 | all activated runs |
| D2 | activated runs with a specification violation, whatever else holds |
| D0 | specification violation, baseline clean and accepted, sequence producible, no bench time-out, not race-dependent |
| D0r | D0 plus the race-flagged runs |
| D3 | D0 plus the bench time-outs, counted as detected by the bench |
| D4 | D3 plus the unproducible sequences |
| S | D0, one representative mutant per distinct behaviour |
| T | distinct (configuration, trace) pairs among the D0 runs |

## 6. Storage

`<data dir>/<name>/<campaign>/`: `runs.jsonl.gz` (one record per run), `traces.jsonl.gz` (one
record per distinct (configuration, trace): sha256 of the canonical text, packed body, and the
real classes' per-item decisions `real_items`), `mutants.jsonl` (edit or `mutate` command,
`netlist_sha256` of the translated or mutated netlist, `order_test`, `signature_sha256`),
`configs.json`, `campaign.json`. `<name>/MANIFEST.json` lists every file with sha256 and size.

Manifest content added in revision 2: `pipeline_code` (sha256 of every file under `tools/scale/`
at the start of the campaign) and one `labelling_code_sha256` over the files that determine traces
and labels; hashes of wrapper and testbench; `base_netlist_sha256`; gzip written with header time
0, so that equal content gives equal bytes. `repo_commit` is recorded and is not the identifier of
the pipeline code: `tools/scale/` is uncommitted and the lead commits while campaigns run.

Measured: 59 136 records in 6 174 350 bytes (104 bytes per record, with the per-item decisions).
Expanded form (uncompressed record, trace text and replay log): 7.7 to 9.9 kB per run (measured by
the audit, `docs/AUDIT_SCALE_PILOT.md`, Section 8; secondhand here). Location:
`$UVM_ESCAPE_DATA`, default `<repository>/../uvm-escape-data/`; committed are manifests,
summaries, tables and a seeded sample (`results/scale_pilot/`, 0.5 MB).

## 7. Throughput

Measured in `pilot_v2` (10-core machine shared with other agents, load average 20 to 49, 3
workers, every design simulated twice for the order control). Unit: distinct evaluations, that
is distinct (configuration, trace) pairs that received an oracle verdict and a replay; records
per second are given beside it and count repetitions.

| Campaign | Records | Distinct evaluations | Wall s | Distinct evaluations / s | Records / s |
|---|---|---|---|---|---|
| PWM master, G-SRC | 8304 | 970 | 580 | 1.67 | 14.3 |
| PWM master, G-YOS | 7248 | 861 | 875 | 0.98 | 8.3 |
| PWM earlgrey, G-SRC | 8328 | 827 | 925 | 0.89 | 9.0 |
| PWM earlgrey, G-YOS | 7248 | 688 | 1059 | 0.65 | 6.8 |
| PATTGEN master, G-SRC | 6432 | 1176 | 840 | 1.40 | 7.7 |
| PATTGEN master, G-YOS | 7248 | 1435 | 719 | 2.00 | 10.1 |
| PATTGEN earlgrey, G-SRC | 6456 | 1123 | 494 | 2.28 | 13.1 |
| PATTGEN earlgrey, G-YOS | 7248 | 1293 | 319 | 4.06 | 22.8 |
| Whole pilot (twelve campaigns, start to end stamp) | 59 136 | 8911 | 5925 | 1.50 | 10.0 |

The figures are measurements of a shared machine at one moment; the same generator differs by a
factor of 2 between campaigns that ran under different load. Dominant cost: simulation, one `vvp`
process per run, twice per design (PWM master G-SRC: 1386 of about 1700 worker-seconds). Oracle:
0.02 to 0.47 s per distinct trace, replay 0.05 to 0.16 s, simulation 0.06 to 0.19 s per run.

Projection (basis: 1.50 distinct evaluations and 10.0 records per second, the pilot's ratio of
0.15 distinct evaluations per record, this machine, shared, 3 workers):

| Records | Distinct evaluations (**projection**) | Wall time (**projection**) |
|---|---|---|
| 10^4 | 1.5 x 10^3 | 17 min |
| 10^5 | 1.5 x 10^4 | 2.8 h |
| 10^6 | 1.5 x 10^5 | 28 h |
| 10^7 | 1.5 x 10^6 | 12 days |

A projection in records is a projection of repetitions: with the mutant set fixed, more
configurations add traces and no behaviour. Measures that remove cost (hypotheses; test: the pilot
rerun with the measure): a compiled simulator with mutant schemata; one sv2v translation per file;
the oracle as compiled SystemVerilog; dropping the second simulation pass once the order control
has passed on a mutant set; more cores.

## 8. Statistics the paper will report

| # | Statistic | Form |
|---|---|---|
| S1 | Generated, compiled, activated, distinct behaviours, never activated (not shown equivalent) | counts per campaign |
| S2 | `escape_covering`, `escape_later`, `accepted_uncompared`, `detected` under D1, D2, D0, D0r, D3, D4, S and T | one table, no denominator singled out |
| S3 | Intervals for D0 | two-level bootstrap that resamples distinct behaviours and configurations together (1000 resamples, 95 % percentile); conditional on the operator set and candidate list, on the configuration generator and slice, and on the oracle |
| S4 | Mutant level and behaviour level: at least one `escape_covering`; at least one escape of either kind; accepted-uncompared only; detected in every D0 run; in none | Wilson 95 %, both units side by side |
| S5 | Per stratum; start-up stratum (first violation before the enable event); concentration (share of escapes in the five largest mutants and three largest configurations) | counts |
| S6 | Per requirement; per operator | counts |
| S7 | Port against real classes over distinct evaluations, with the informative subset (REJECT, or ACCEPT with a comparison) | counts; no interval is given, because traces of one mutant and one configuration are not independent draws |
| S8 | Baseline: false alarms with the number of runs in which the rule can fire | counts |
| S9 | Funnel for the prior-art comparison (Section 1) | counts |

## 9. Threats and controls

Threats: mutant realism (first-order edits and bit faults are not a sample of designer errors);
slice restrictions; reduced replay environment (nothing is established in the dvsim bench);
oracle admissibility (`agreed_legal` on a mutant means "not flagged and accepted"); oracle
revisions without re-audit (labels are recomputable from stored traces and stored item decisions);
mutant traces come from Icarus on an sv2v translation validated on the unmodified design only;
one author for pipeline and re-derivation script; revision 2 not re-audited.

| # | Control | Criterion |
|---|---|---|
| K1 | Planted known-escape mutants | at least one escape label and no `detected` in the region E05 and E06 measured |
| K2 | Planted detected mutants | every D0 run `detected` |
| K3 | Planted race-dependent mutant | every violating run `excluded:race_dependent` |
| K4 | Stored baseline traces against the audited Verilator runners (`check_baseline.py`) | sha256 equal for every configuration |
| K5 | Identity netlist of G-YOS | `not_activated` in every configuration |
| K6 | Re-derivation of a seeded label-stratified sample with Verilator, the oracle called directly, the audited command-line replay and a separately written decision table (`rederive.py`) | trace and label equal for every re-derivable run |
| K7 | No absolute path or user name in the data | `grep` returns nothing |
| K8 | Port against real classes | disagreements listed |
| K9 | Order-permutation test on every design | the trace of every configuration equal in both orders |

## 10. Staged plan

| Stage | Content | Go / no-go criterion to enter |
|---|---|---|
| 1. Pilot (done, revision 2) | PWM and PATTGEN, both versions, G-SRC exhaustive and 300 G-YOS mutants each, 24 configurations; 59 136 records | n/a |
| 2. 10^5 records | PWM and PATTGEN, both versions, G-SRC exhaustive (1230 mutants) x 96 configurations = 118 080 mutant runs; mechanism tags of E05 and E06 on the escapes; equivalence check of the never-activated set; SPI Host and CSRNG adapters with 150 mutants x 24 configurations each as their pilot | Re-audit of revision 2 finds no label error that moves a count outside its interval; K1 to K9 pass |
| 3. 10^6 records and above | Four IPs, both versions; G-SRC exhaustive (7840 mutants by candidate count) x 128 configurations; throughput measures of Section 7; release package (data, manifest, datasheet, loader, licence) | Stage 2 controls pass on four IPs; the publication decision is taken |

## 11. What the 10^5-run stage needs

All figures are **projections** from Section 7 unless marked measured.

| Need | Amount | Basis |
|---|---|---|
| Machine | The reference workstation, 3 workers. No further machine is required for the PWM and PATTGEN part. | pilot ran here |
| Wall time, PWM and PATTGEN part | 118 080 mutant runs: about 3.3 h while shared (10.0 records per second); about 1.8 x 10^4 distinct evaluations | Section 7 |
| Storage | about 12.3 MB in the data directory (104 bytes per record, measured); scratch below 50 MB plus 118 MB of private replay binaries; at least 4 GiB free disk as the stop limit | Section 6 |
| SPI Host and CSRNG part | Two adapters in `tools/scale/` (trace packing for the event traces, escape rules of E07 and E08 with the six pin-order resolutions and the `TIMEOUT` / `INVALID` verdicts, covering item); one Verilator build per mutant: 17.3 s and 52 MB of build directory for SPI Host (measured, one private build of the unmodified harness), deleted after each mutant; CSRNG not measured | `docs/RESULTS_SCALE_PILOT.md`, Section 3.9 |
| From the owner | A re-audit of revision 2; the publication, hosting and name decisions before stage 3 | `AGENTS.md`, Section 3.4 |

## 12. Tools

`tools/scale/`: `gen_src.py`, `gen_yosys.py`, `scale_lib.py` (adapters, isolated simulation,
hashing), `campaign.py`, `label.py`, `stats.py`, `rederive.py`, `check_baseline.py`,
`tb/pwm_batch_tb.v`, `tb/pattgen_batch_tb.v`.

```
.venv/bin/python tools/scale/campaign.py --ip pwm --version master --gen src --name pilot_v2 --n 400 --configs 24
.venv/bin/python tools/scale/campaign.py --ip pattgen --version eg --gen yosys --name pilot_v2 --n 300 --configs 24
.venv/bin/python tools/scale/stats.py pilot_v2 --previous pilot_v1
.venv/bin/python tools/scale/check_baseline.py pilot_v2 pwm_master_src pattgen_master_src
.venv/bin/python tools/scale/rederive.py pilot_v2 --ip pwm --version master --n 30 --seed 7
```

Seed of the pilot: `20261124`. `--n 400` exceeds the G-SRC candidate count and selects every
candidate.

## 13. Changes against revision 1

| Audit item | Change |
|---|---|
| R1 | One simulator process per run; order-permutation control on every design (Sections 5.1, 9) |
| R2 | Labels `bench_timeout`, `seq_not_producible`; denominators D1 to D4, S, T side by side (5.4, 5.5) |
| R3 | Race rule applied to detections and acceptances (5.3) |
| R4 | Behaviour signatures; distinct-behaviour counts beside mutant counts (2, 3) |
| R5 | Per-item decisions of the real classes stored; `escape` split into `escape_covering` and `escape_later` (5.4, 6) |
| R6 | False-alarm rule stated with the runs in which it can fire; earlgrey silent layer under the calibrated set (5.2, 8) |
| R7 | Pipeline code hashes, wrapper, testbench and netlist hashes, reproducible gzip (6) |
| R8 | Two-level bootstrap over behaviours and configurations; conditions stated; configurations raised before mutants (4, 8, 10) |
| R9 | Start-up stratum (5.3, 8) |
| R10 | "Direct counterpart" removed; legitimate comparison stated (1) |
| R11 | Projections in distinct evaluations; expanded size 7.7 to 9.9 kB per run; bytes not a measure of evidence (1, 6, 7) |
| R12 | Re-derivation extended to the earlgrey campaigns and the G-YOS campaigns of both versions; still by the pipeline's author (9) |

## 14. Revision 3: label revision 3, controls and the state of the 10^5-record stage

### 14.1 Changes against revision 2 (`docs/AUDIT_SCALE_PILOT_02.md`, Section 10)

| Item | Change | Status |
|---|---|---|
| C1, C2 | Accepted violations with a comparison at or after the first violation are split by whether ANY violating line is carried by a matched item: `escape_matched` / `escape_unmatched` (PWM). The reading of `escape_covering` / `escape_later` is withdrawn | applied |
| C3 | PATTGEN: `escape_matched` means "the one item of the pattern was compared and matched; the item does not carry the violation"; compared mismatching items stored as `X` | applied |
| C4 | Relation of every activated run to its baseline; label `m_subbeat` for the one-clock pin delay at `CLK_DIV >= 1` (class M-SUBBEAT, refuted as an escape class by `docs/AUDIT_E05.md`, Section 2.2): in D1 only, in no escape count | applied |
| C5 | Initial-value control: x-state probe at reset release, deposit of a seeded random value and of its complement on the uninitialised registers, `excluded:invalid` for a run whose trace changes. Replaces the order-permutation control K9, which cannot fail | applied to the pilot by `relabel.py`; the inline version of `campaign.py` is unexecuted |
| C6 | S with the interval of S; the pooled D0 ratio with its own interval (behaviours weighted by multiplicity) | applied |
| C7, C10 | 703 distinct behaviours and 4301 distinct D0 traces merged per IP version; composition of the never-activated set | applied |
| C8 | PWM strata `<mode>_ph0` with `PHASE_DELAY` = 0; for earlgrey the stage draws half of its configurations from them. All 24 PWM pilot configurations of both versions have a non-zero `PHASE_DELAY`, which the earlgrey sequences never write | implemented; no run exists |
| C9 | Baseline rejections of unmodified earlgrey PWM RTL under non-zero `PHASE_DELAY`: false-alarm candidates, handed to the lead | stated in the results document |
| C11 | `accepted_no_item` as a label of its own | applied |
| C12, C13 | Rates printed from the exact ratio; `stats.py` hash in the manifest | applied |

### 14.2 Labels of a mutant run at revision 3 (replaces rows 7 to 12 of Section 5.4)

After rows 1 to 6: specification violation and M-SUBBEAT tag: `m_subbeat`; race flag:
`excluded:race_dependent`; real REJECT: `detected`; ACCEPT without any monitor item:
`accepted_no_item`; ACCEPT with no compared item at or after the first violation:
`accepted_uncompared`; otherwise `escape_matched` or `escape_unmatched`. Row 1 also covers a run
whose trace depends on an uninitialised register. Baseline: `false_alarm_candidate` replaces
`false_alarm`. Denominators of Section 5.5: `m_subbeat` runs are in D1 only.

### 14.3 Controls at revision 3 (replaces K9; adds K10)

K9: initial-value control (Section 14.1, C5). K10: no run with the M-SUBBEAT tag carries an
escape, accepted or detected label. Outcomes: `docs/RESULTS_SCALE_PILOT.md`, Sections 3.3, 3.4, 3.6.

### 14.4 The 10^5-record stage: what exists and what does not

| Item | State on 2026-11-24 |
|---|---|
| Design | G-SRC, every candidate, four campaigns (345, 346, 269, 270 mutants), 96 configurations per mutant (PWM master: 3 strata x 32; PWM earlgrey: 6 strata x 16, three of them with `PHASE_DELAY` = 0; PATTGEN: 4 strata x 24), about 118 000 mutant runs; one simulator process per run; a single simulation pass and the initial-value control; batches of 40 mutants, campaigns interleaved |
| Pre-registration `results/scale_pilot/PREREG_STAGE_1E5.md` | Written; sha256 `c390181345ec3417395fdfd6cac03fa817ce5daf9f20e4c3b37e58bae040e8f6`; not yet committed and pushed. It fixes the campaigns and mutant counts, the configuration draw with the earlgrey `PHASE_DELAY` = 0 strata, the labels and exclusions, every denominator and statistic, the controls, 2 workers, a hard limit of 5 hours with truncated reporting, and the hash of the labelling code. (Correction: "NOT WRITTEN" before) |
| Driver `tools/scale/campaign.py` revision 3 (batch directories written under a temporary name and renamed; plan file that a restart must match; evaluation cache per campaign; back-off on load and disk) | Smoke-tested and interruption-tested on small batches; not executed at stage size. (Correction: "WRITTEN, NEVER EXECUTED" before) |
| Interrupted-and-resumed test | Run, passed: records byte-identical to an uninterrupted run. (Correction: "NOT RUN" before) |
| Runner `tools/scale/run_stage_1e5.sh` | Not run; exits with status 5 unless the registration matches its recorded hash; 2 workers; hard limit 18 000 s of accumulated time; finalises a truncated stage |
| Data directory `stage_1e5` | does not exist |
| Throughput basis | Section 7 (measured with two simulation passes; the stage uses one pass plus the control, so the projection of Section 11 is an upper bound in simulation time; not re-measured) |

Order of work before the stage starts: commit and push of the registration by the lead (L17);
then `tools/scale/run_stage_1e5.sh`. Revision 3 of the labelling is unaudited when the stage
starts; by L14 that risk and the labelling code hash are recorded in the registration.
