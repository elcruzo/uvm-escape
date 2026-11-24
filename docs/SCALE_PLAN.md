# SCALE_PLAN: from four case studies to a labelled corpus of checker decisions

Date: 2026-11-24. Author: scale agent (subagent of the lead). Status: design with a completed pilot
(`docs/RESULTS_SCALE_PILOT.md`); stages 2 and 3 not started. Not audited.

Evidence labels follow `AGENTS.md`, Section 3.1. Every number in this document is measured in the
pilot and carries its source, or is marked **projection** with its basis. Working name of the
product: **ESCAPE corpus**. The name is a working name; no name search was made.

## Contents

1. Objective and product
2. Mutant generation (item 1)
3. Equivalence and activation filtering (item 2)
4. Configuration and timing sampling (item 3)
5. Labelling pipeline (item 4)
6. Storage (item 5)
7. Throughput (item 6)
8. Statistics the paper will report (item 7)
9. Threats and controls (item 8)
10. Staged plan
11. What the owner must provide
12. Tools

## 1. Objective and product

The four case studies (E04 to E08) establish mechanisms on hand-written or formally found
traces. Their stored evidence is of the order of 100 MB and a few thousand traces. The campaign
adds the mutant-based complement: for each of the four IPs (PWM, PATTGEN, SPI Host, CSRNG) and
two versions (`master`, `earlgrey_1.0.0`), a large set of design variants (the unmodified RTL
and automatically generated mutants) is simulated over a stratified set of configurations and
event timings, and every run is labelled by tools:

| Recorded per run | Source |
|---|---|
| Pin-level trace (content-addressed) | RTL simulation of the variant |
| Oracle verdict, two layers, requirement ids, first violation line, per parameter set | Documentation-only oracle of the IP (Python model) |
| Verdict of the real UVM monitor and scoreboard, item and comparison counts, report lines | Replay engine of the IP (unmodified classes) |
| Verdict of the checker port, item and comparison counts | Python port |
| Baseline status of the same configuration | Unmodified RTL, same pipeline |
| Flags: `cfg_oob`, `scn_oob`, `race`, `timeout`, `invalid` | Section 5.3 |
| Label | Section 5.4 |

The corpus is the direct counterpart of the 564-mutant study of arXiv:2611.26588
(`docs/PRIOR_ART_VERIFIED.md`, C4, Table I), with labels derived by tools instead of an LLM
judgement, several configurations per mutant instead of one seed per test, and both error
directions recorded.

Scope limits that every statement about the corpus carries: reduced replay environment; one
channel (PWM), one pattern on channel 0 (PATTGEN); the configuration slice of Section 4; the
oracle's admissibility bounds. They are listed as threats in Section 9.

## 2. Mutant generation (item 1)

### 2.1 Candidates evaluated

| Generator | What it mutates | Implementation | Status |
|---|---|---|---|
| G-SRC: source-level operators | One line of the original SystemVerilog of the IP's datapath files | `tools/scale/gen_src.py` | Implemented; piloted on PWM and PATTGEN, both versions |
| G-YOS: Yosys `mutate` | One cell port bit of the elaborated netlist of the sv2v translation (`inv`, `const0`, `const1`, `cnot0`, `cnot1`) | `tools/scale/gen_yosys.py` | Implemented; piloted on PWM and PATTGEN master |
| MCY (Mutation Cover with Yosys) | Same pass (`mutate -list`), plus a task database and scheduler | not used | Not on the host (`brew search mcy`: no formula). Present in the container image: `docker run --rm tapeout-toolchain:20261123 mcy --help` prints the usage text (verified, 2026-11-24). No MCY project was run. |

G-SRC operators (`gen_src.py`, header): AOR (`+` and `-` exchanged), ROR (relational operator
replaced), LOR (logical or bitwise operator replaced), NEG (condition of an `if` or of a
conditional expression negated), UOD (unary `~` or `!` deleted), CONST (constant perturbed by
one; `'0` and `'1` exchanged), MISS (right operand of a logical or bitwise operator deleted), OBO
(compared operand plus or minus one), STUCK (right-hand side of an assignment replaced by `'0`
or `'1`), DROP (non-blocking assignment deleted). Declarations, assertions, macros and comments
are never edited. The candidate list is a deterministic function of the source text; the sample
is `random.Random(f"{seed}/src").sample(candidates, n)`. No operator, weight or site was chosen
with knowledge of a checker; the operator set was fixed before the first labelled run and was
extended once (MISS, unsized constants) to enlarge the candidate set, before any label was seen.

G-YOS flow: design modules of the sv2v translation; `hierarchy -top <dut> [-chparam ...]; proc;
opt_clean; mutate -list 4N -seed S`; commands in primitive modules are dropped; the first N of
the remainder are kept; each mutant is the same elaboration, one `mutate` command and
`write_verilog -noattr`. The identity netlist (no command) is simulated as a round-trip control.

Both generators end in the same simulation: Icarus Verilog on the (mutated) translation, with
the harness wrappers `rtl_harness/pwm_rtl_wrap.sv` and `rtl_harness/pattgen/pattgen_rtl_wrap.sv`
unchanged and the batch testbenches `tools/scale/tb/*.v`, which reproduce the stimulus and the
sampling convention of `rtl_harness/trace_tb.sv` and `rtl_harness/pattgen/trace_tb.sv`. PWM
`start_cntr` is the hierarchical reference `u_core.clr_phase_cntr`, as in the original harness.

### 2.2 Measurements (verified; `results/scale_pilot/summary_pilot_v1.json`, 24 configurations per mutant)

| Generator | IP (master) | Candidates available | Generated | Compile rate | Activation rate (mutants with a trace that differs from the baseline, of compiled) | Build time per mutant | Generation |
|---|---|---|---|---|---|---|---|
| G-SRC | PWM | 345 (all first-order candidates) | 345 | 345 / 345 | 261 / 345 = 0.757 | 1.44 s (sv2v and iverilog; 498 s / 345) | 0.22 s for 345 |
| G-SRC | PATTGEN | 269 (all) | 269 | 267 / 269 | 169 / 267 = 0.633 | 1.34 s (360 s / 269) | 0.09 s for 269 |
| G-YOS | PWM | raw database 17 505 (`mutate -list 400`, prototype run) | 300 | 300 / 300 | 160 / 300 = 0.533 | 0.16 s (yosys and iverilog; 48 s / 301) | 0.18 s for 300 |
| G-YOS | PATTGEN | not recorded | 300 | 300 / 300 | 193 / 300 = 0.643 | 0.10 s (31 s / 301) | 0.07 s for 300 |

The two PATTGEN mutants that do not compile set the parameter `Width` of `prim_intr_hw` to 0.
Non-equivalence is measured as activation (Section 3); no formal equivalence check was run.
The identity netlist of G-YOS is trace-identical to the baseline in 24 of 24 configurations for
each IP. Candidate counts for the IPs not piloted (verified by `gen_src.enumerate_file` on the
vendored RTL without `*_reg_top.sv` and `*_pkg.sv`; whether every file lies in the simulated
slice is not checked): SPI Host 1330 (master), 1369 (earlgrey); CSRNG 1642, 2269. PWM earlgrey
346, PATTGEN earlgrey 270. Total first-order G-SRC supply: 7840 mutants over eight IP versions.

### 2.3 Decision

| Role | Generator | Reasons |
|---|---|---|
| Primary | G-SRC | Each mutant is one edited source line with an operator class, so every label is attributable to a line and a fault kind, and the plausibility question raised by `docs/AUDIT_E05.md` (contrived state machines) does not arise: every mutant is a first-order edit. It is the like-for-like counterpart of the prior art's source-level bugs. Compile rate 612 / 614; activation 0.757 and 0.633. The candidate set is used exhaustively, which removes sampling of mutants as a source of variance. |
| Secondary | G-YOS | Supply (17 505 raw candidates for PWM against 345), build time lower by a factor of 9 to 13, and it is the engine of MCY, the baseline a reviewer will ask for (`docs/LANDSCAPE.md`, Section 4.3). Mutants are bit-level netlist faults: attribution is to a cell and a line of the translation, not to a designer error. |

Consequence for the pilot requirement "at least 300 mutants per IP with the primary generator":
met for PWM (345). The first-order candidate set of PATTGEN has 269 elements; all were used, and
300 G-YOS mutants were added. A larger G-SRC set for PATTGEN requires second-order mutants or
further operators; neither is adopted, because both weaken the "one plausible edit" property.

## 3. Equivalence and activation filtering (item 2)

1. **Mutant level.** A mutant none of whose traces differs from the baseline trace over the
   configuration sample is *not activated*. It is reported separately and enters no rate, as in
   the prior art (Table I, "Not activated"). Not activated is a statement about the sample: the
   mutant may be equivalent, may touch logic outside the observed slice (channels 1 to 5 of PWM,
   channel 1 of PATTGEN, register logic the wrapper bypasses), or may need another configuration.
2. **Run level.** A run whose trace equals the baseline trace of its configuration is labelled
   `not_activated`; comparison covers all four trace columns.
3. **No formal equivalence check** is part of the pipeline. Planned for stage 2 on the
   not-activated set only: `sby` equivalence of mutant and reference on the observed outputs under
   the wrapper's input constraints, to split "equivalent in the slice" from "needs stimulus".
4. **Duplicates.** Mutants are not deduplicated at the source level beyond identical edited
   text. Traces are: evaluation is per distinct (configuration, trace), and the number of
   distinct evaluations is reported with every campaign (PWM G-SRC: 970 distinct among 8304 runs).
   Mutant-level statistics are therefore accompanied by the count of distinct trace signatures in
   stage 2 (not computed in the pilot).

## 4. Configuration and timing sampling (item 3)

One configuration set per IP version, shared by all mutants of that version, so that the
baseline is evaluated once per configuration and mutants are compared on identical stimulus.
Equal allocation over strata; one random stream per stratum,
`random.Random(f"{seed}/{ip}/{version}/cfg/{stratum}")`.

| IP | Strata | Ranges in the pilot | Regression range | Event timing |
|---|---|---|---|---|
| PWM | `plain`, `blink`, `htbt` (8 each) | `CLK_DIV` 0..3, `DC_RESN` 0..3, `INVERT` 1 in 3, 16-bit phase delay and duties with a non-zero MSB field of `A`, `BLINK_PARAM.X`, `Y` 0..9 (heartbeat: `Y` in {0x7ff, 0x1fff, 0x3fff}); trace length at most 2500 lines | `CLK_DIV` 0..`MAX_CLK_DIV`, `DC_RESN` 0..14 (`pwm_base_vseq.sv`:99-100) | `CNTR_EN` on line 9..14; `PWM_EN` 1 to 2P + 1 lines later (scenario v2); scoreboard lead 3 or 4 |
| PATTGEN | `pd0_single`, `pd0_rep`, `pdN_single`, `pdN_rep` (6 each): `PREDIV` = 0 or > 0, `REPS` = 0 or > 0 | `PREDIV` 0..20, `LEN` 0..10, `REPS` 0..30, both polarities, five data classes, inactive levels 0, restricted to `2 (PREDIV+1)(LEN+1)(REPS+1) <= 1500` lines | same ranges without the length restriction (`pattgen_env_pkg.sv`:42-47; maximum 14 322 lines) | enable line 15..29; clear lag 3..8; disable lag clear + 2..8; master: agent-configuration update on line 12 or 14 |
| SPI Host, CSRNG | not defined | not piloted | to be taken from `experiments/e07_*`, `e08_*` and their results documents | not defined |

Slice restrictions against the regression, stated as facts: PWM `DC_RESN` 4..14 and `CLK_DIV` > 3
are not sampled (trace length and the validated range of the ports); PATTGEN patterns longer
than 1500 lines are not sampled; non-zero inactive levels are not sampled (the regression does
not use them with the scoreboard enabled). Stage 2 raises the configuration count to at least
128 per IP version, adds the off-regression strata of E06 (space `off`) as separately reported
strata, and widens PWM to `DC_RESN` 0..6.

## 5. Labelling pipeline (item 4)

### 5.1 Stages

`tools/scale/campaign.py`, one invocation per IP version and generator:

1. Private, content-hashed copy of every RTL source, the wrapper and the testbench into
   `build/scale_<name>/<campaign>/src/`; nothing under `build/ipgen`, `artifacts/` or
   `rtl_harness/` is read afterwards (adopted on 2026-11-24 after the incident recorded in
   `docs/RESULTS_SCALE_PILOT.md`, Section 4; the hashes are in `campaign.json`).
2. Configurations (Section 4).
3. Baseline: sv2v translation and simulation of the unmodified sources.
4. Mutant generation and build; simulation of all configurations in one simulator process per
   mutant.
5. Oracle and checker port, once per distinct (configuration, trace).
6. Replay through the real, unmodified UVM classes, once per distinct (configuration, trace),
   with a private copy of the replay binary (`build/scale_bin/`, sha256 in `campaign.json`).
7. Label (`tools/scale/label.py`).
8. Storage (Section 6).

### 5.2 Verdict sources and settings

| | PWM | PATTGEN |
|---|---|---|
| Oracle | `spec/pwm_spec_model.py`, `judge_trace`. Master: documentation parameters. Earlgrey: violation only if the trace violates under both parameter sets `doc` and `impl` (`LAT=1, EN_LAT=0`); baseline judged with the calibrated set (`docs/RESULTS_E05.md`, Section 3.1). | `spec_pattgen/pattgen_spec_model.py`, `judge`, documentation of the version, `PREDIV_W = 5`. Violation: default parameters (`LAT_OPEN = 1`). Baseline: clean under `LAT_OPEN = 0`, hence under both (`docs/RESULTS_E06.md`, Section 3.1). The `LAT_OPEN = 0` verdict of every run is stored. |
| Real classes | `harness/replay` binary; scoreboard-side writes `lead` lines before the core-domain events (`plan_writes`), default start-up mode | `harness/replay_pattgen` binary; `prepare` with the configuration's `agent_cfg_lag`; default plan (done read two lines after the first `intr_done` line) |
| Port | `checker_models/pwm_checker_model.py`, TL columns from the schedule | `checker_models/pattgen/pattgen_checker_model.py`, `cfg_upd_line` = the replay's agent line |

### 5.3 Per-run flags and how each is counted

| Flag | Condition | Counted as |
|---|---|---|
| `invalid` | `x` or `z` on an observed signal; the simulator did not produce the run (abort, time-out of a non-terminating mutant); the replay returned `HARNESS_ERROR` | `excluded:invalid`; never in a rate; reported per campaign |
| `timeout` | The replay timed out; or (PATTGEN) `intr_done` never rises within the trace window (enable-to-done duration of the unmodified design, doubled, plus a margin). In the bench the sequence waits for the interrupt and the test ends by time-out: the scoreboard issues no verdict. | `excluded:timeout`; reported separately as "bench time-out", not as detected and not as escape |
| `cfg_oob` | Configuration outside the slice of Section 4 or outside the oracle's range; PWM `DUTY_CYCLE.A = B = 0x7fff` (verdict depends on the start-up reading, `docs/RESULTS_E04.md`, C4) | `excluded:cfg_oob` |
| `scn_oob` | The replay planner reports `sequence_order_ok = false`: the sequence-side actions derived from the trace are in an order the sequence cannot produce | `excluded:scn_oob` |
| `race` | PATTGEN: `pda` changes on the line of a sampling edge of `pcl` (`harness/replay_pattgen/SAMPLING.md`, Section 5, item 4). PWM: no criterion defined (pin sampled through a clocking block) | An accepted violation with the flag is `excluded:race_dependent`; a rejected one stays `detected` |
| `port_oob` | The port raised `cfg_oob` or `scn_oob` | Recorded; affects the port-agreement statistic only |

### 5.4 Labels (first matching row decides; `tools/scale/label.py`)

| # | Design | Condition | Label |
|---|---|---|---|
| 1 | any | `invalid`, `cfg_oob`, `timeout`, replay verdict not ACCEPT or REJECT, `scn_oob` (mutants: after row 5) | `excluded:<reason>` |
| 2 | base | Specification violation under the calibrated setting | `excluded:rtl_spec_violation` (a calibration finding; reported, not hidden) |
| 3 | base | Real classes ACCEPT | `agreed_legal` |
| 4 | base | Real classes REJECT: both oracle layers clean / silent layer not clean | `false_alarm` / `rejected_unflagged` |
| 5 | mutant | Trace equals the baseline trace | `not_activated` |
| 6 | mutant | Baseline of the configuration is not `agreed_legal` | `excluded:baseline_unclean`, `excluded:baseline_rejected`, `excluded:baseline_excluded` |
| 7 | mutant | No specification violation: real ACCEPT / REJECT | `agreed_legal` / `rejected_unflagged` |
| 8 | mutant | Specification violation, real REJECT | `detected` |
| 9 | mutant | Specification violation, real ACCEPT, `race` | `excluded:race_dependent` |
| 10 | mutant | Specification violation, real ACCEPT, a compared item at or after the first violation | `escape` |
| 11 | mutant | As 10 with no compared item at or after the first violation | `accepted_uncompared` |
| 12 | mutant | As 10, comparison not locatable | `excluded:compare_not_located` |

Definitions behind rows 10 to 12. PWM: the real classes do not print the per-item decision; it
is taken from the port, and only when port and real classes agree on `n_items` and `n_compared`
for the run; an item covers the violation if it is emitted after the violation line, or on it by
a rising-edge item (`harness/formal/validate_escape_witness.py`, `carries`). PATTGEN: an item
published and compared on or after the violation line. An `escape` therefore satisfies the three
per-run conditions of the audits (baseline clean and accepted; violation under the default
reading; acceptance by the real classes with a comparison at or after the violation, not
race-dependent). `accepted_uncompared` is an unsound acceptance of the kind "the checker did not
look"; it is never added to `escape`. `rejected_unflagged` on a mutant is a rejection of a trace
the oracle admits (the oracle's admissibility is wider than the design's behaviour); it is not a
false alarm, because the trace is not an output of the real RTL.

"Flagged valid run": label `escape`, `accepted_uncompared` or `detected`. Every mutant rate is
stated over flagged valid runs or over mutants with at least one flagged valid run.

## 6. Storage (item 5)

### 6.1 Format

`<data dir>/<name>/<ip>_<version>_<generator>/`:

| File | Content |
|---|---|
| `runs.jsonl.gz` | One JSON record per run (index). Configuration and trace by reference (`cfg_id`, `trace_sha256`). |
| `traces.jsonl.gz` | One record per distinct (configuration, trace): `sha256`, `cfg_id`, `n_lines`, `body`. The body is one hexadecimal digit per line (four columns as bits 3..0). The sha256 is that of the canonical trace text written by `tools/trace.py` or `tools/pattgen_trace.py`, so a reader can rebuild the text and verify it. |
| `mutants.jsonl` | One record per mutant: generator, operator, file, line, original and mutated line (G-SRC, with the sha256 of the mutated file) or the `mutate` command (G-YOS), build status, activation count, label counts. |
| `configs.json` | Configuration, schedule, trace length and stratum per `cfg_id`. |
| `campaign.json` | Seed, strata, counts, stage timings, repository commit, tool versions, sha256 of the replay binary, of every source and of every data file. |
| `<name>/MANIFEST.json` | All files with sha256 and size (`tools/scale/stats.py`). |

No record contains an absolute path or a user name (checked: Section 9.2, K7). Format decision:
JSON lines with gzip from the Python standard library, because `pyarrow` and `zstandard` are not
installed in `.venv` (verified by import). Stage 2 adds a Parquet export of `runs` (flat columns)
for analysis tools; the JSON lines stay the reference.

### 6.2 Size (verified on the pilot, master campaigns, 29 544 runs)

| Quantity | Bytes per run |
|---|---|
| Stored (gzip index, packed distinct traces, mutant and configuration files) | 81.9 (range 70.9 to 88.3 over the four generated campaigns) |
| JSON record, uncompressed | about 1270 |
| Canonical trace text, uncompressed, one file per run | 5115 (PWM, mean 623 lines), 4016 (PATTGEN, mean 486 lines) |
| Replay log of the real classes | 8838 for one PWM run of 400 lines (single measurement) |

| Corpus size | Stored form (**projection**: 82 bytes per run, PWM and PATTGEN slices) | Expanded form (**projection**: record + trace text + replay log, about 15 kB per run) |
|---|---|---|
| 10^6 runs | 82 MB | 15 GB |
| 10^7 runs | 0.8 GB | 150 GB |

A 20 GB-class release therefore corresponds to about 1.3 x 10^6 runs in expanded form with full
replay logs, or to 2.4 x 10^8 runs in stored form. The stored form is the release format;
dataset size in bytes is not a measure of content here, and the paper reports runs, distinct
traces, mutants and configurations. SPI Host and CSRNG traces are longer; their bytes per run
are not measured.

### 6.3 Location

Not in git. `$UVM_ESCAPE_DATA`, default `<repository>/../uvm-escape-data/`. Committed: manifests,
summaries, tables and a seeded sample of 200 runs under `results/scale_pilot/` (limit 20 MB).
Free disk on 2026-11-24: 11 GiB (`df -h .`; 98 % of the volume in use). In stored form the
machine holds every stage of Section 10; the expanded form of stage 3 does not fit and is not
produced here. Scratch use of a campaign is below 10 MB (mutant directories are deleted after
simulation); `build/scale_bin/` holds four replay binaries, 118 MB.

## 7. Throughput (item 6)

### 7.1 Measured (10-core machine shared with nine agents; load average 35 to 38; 3 workers)

| Campaign (master) | Runs | Distinct evaluations | Wall time | Labelled runs per second |
|---|---|---|---|---|
| PWM, G-SRC | 8304 | 970 | 895.7 s | 9.3 |
| PWM, G-YOS | 7248 | 861 | 217.7 s | 33.3 |
| PATTGEN, G-SRC | 6432 | 1176 | 243.9 s | 26.4 |
| PATTGEN, G-YOS | 7248 | 1435 | 77.2 s | 93.9 |

Per stage, single process (seconds summed over workers divided by count):

| Stage | PWM | PATTGEN |
|---|---|---|
| Mutant build, G-SRC (sv2v, iverilog) | 1.44 s per mutant | 1.34 s per mutant |
| Mutant build, G-YOS (yosys, iverilog) | 0.16 s per mutant | 0.10 s per mutant |
| RTL simulation (vvp, per run) | 0.217 s (G-SRC), 0.065 s (G-YOS) | 0.021 s (G-SRC), 0.010 s (G-YOS) |
| Oracle (Python, per distinct trace) | 0.165 s | 0.078 s (two parameter sets) |
| Checker port (Python, per distinct trace) | 0.003 s | 0.003 s |
| Replay, real classes (per distinct trace) | 0.135 s | 0.096 s |

The bottleneck of the PWM G-SRC campaign is RTL simulation (1803 of about 2600 worker-seconds),
followed by the mutant build (498 s). Replay is not the bottleneck at this deduplication ratio
(0.12 distinct evaluations per run for PWM, 0.18 to 0.20 for PATTGEN).

### 7.2 Wall-clock projection on this machine, shared, 3 workers

**Projection**; basis: the labelled-runs-per-second figures of Section 7.1 with the pilot's
deduplication ratio and trace lengths. SPI Host and CSRNG are not measured and are not projected.

| Labelled runs | PWM G-SRC | PWM G-YOS | PATTGEN G-SRC | PATTGEN G-YOS |
|---|---|---|---|---|
| 10^4 | 18 min | 5 min | 6 min | 2 min |
| 10^5 | 3.0 h | 50 min | 63 min | 18 min |
| 10^6 | 30 h | 8.3 h | 10.5 h | 3.0 h |
| 10^7 | 12.5 d | 3.5 d | 4.4 d | 1.2 d |

G-SRC supplies at most 345 x C runs per PWM version for C configurations; 10^6 PWM G-SRC runs
need about 2900 configurations per mutant, so stages above 10^5 runs per IP version draw their
volume from more configurations and from G-YOS.

### 7.3 Removing the bottlenecks

| Measure | Effect expected (hypothesis; test: the pilot rerun with the measure) | Needs |
|---|---|---|
| Compile the mutant simulation with Verilator instead of interpreting it with vvp, with mutant schemata (`mutate -ctrl`: all G-YOS mutants in one netlist, selected by an input) so that one build serves all mutants | Removes most of the simulation time; a Verilator build per mutant costs more than it saves (tens of seconds per build at this load) | Implementation in `tools/scale`; equivalence control against the per-mutant netlists |
| Translate with sv2v once per file, not once per mutant (mutate the translation of the edited module only), or run sv2v on the single mutated file | Removes about 1 s of the 1.4 s build | Implementation |
| Run the oracle as compiled SystemVerilog (`spec/pwm_spec_oracle.sv`) | Removes the Python oracle time | Equivalence control against the Python model on the corpus traces; owner of `spec/` |
| Persistent replay process (many traces per UVM start) | Removes process start and UVM build phase from each replay | A change to `harness/replay*/common/replay_tb.sv` by its owner, with a new replay audit |
| More cores: the pipeline is parallel over mutants and over distinct traces | Linear until memory or I/O bind | An unshared machine, or the container image on a larger `linux/arm64` host (the image has no sv2v: translation on the host, or sv2v added under a new image tag and validation record), or a cloud sandbox with the repository and `third_party/` uploaded. Nothing was provisioned. |

## 8. Statistics the paper will report (item 7)

| # | Statistic | Unit and interval | Pilot status |
|---|---|---|---|
| S1 | Mutant accounting per IP and version: generated, compiled, activated, not activated, with a flagged valid run | counts | reported |
| S2 | Run-level rates over flagged valid runs: escape, accepted-uncompared, detected | cluster bootstrap over mutants, 2000 resamples, 95 % percentile interval | reported |
| S3 | Mutant-level rates over mutants with a flagged valid run: at least one escape; accepted-uncompared without escape; detected in every flagged run; detected in none | Wilson 95 % | reported |
| S4 | The same per stratum (mode) | as S2 | counts reported; intervals in stage 2 |
| S5 | Per-requirement detection rate: for each requirement id, detected / flagged valid runs that violate it | a run counts under each id it violates | reported |
| S6 | Per-mechanism attribution of escapes: operator class (reported); covering-item disposition and mechanism class of E05 and E06 (`validate_escape_witness.py` tags) | counts | operator reported; mechanism tags planned for stage 2 |
| S7 | Agreement of port and real classes over distinct evaluations: verdict, `n_compared` | Wilson 95 % | reported |
| S8 | Both-direction baseline: false alarms and silent-layer rejections of the unmodified RTL per stratum | counts | reported |
| S9 | Exclusions by reason | counts | reported |
| S10 | Comparison with arXiv:2611.26588, Table I, on PWM and PATTGEN: fraction of mutants never rejected, not activated, with an accepted violation | stated as a comparison of rates on different mutant sets, different stimulus (24 single-channel configurations in a reduced environment against the regression at one seed) and different judges (oracle against LLM with formal qualification) | reported with these qualifications |
| S11 | Generator comparison: the statistics above for G-SRC and G-YOS side by side | | reported |
| S12 | Sensitivity to the oracle setting (PATTGEN `LAT_OPEN = 0`), to the scoreboard lead (PWM), to the agent line (PATTGEN) | | stored per run; not tabulated in the pilot |

## 9. Threats and controls (item 8)

### 9.1 Threats

| # | Threat | Status |
|---|---|---|
| T1 | Mutant realism: first-order syntactic edits and bit-level netlist faults are not a sample of designer errors. Rates are rates over these mutant sets and nothing else. | Open by construction; operator class is reported so that a reader can reweight. |
| T2 | Slice restrictions: one PWM channel, one PATTGEN pattern on channel 0, configuration before enable, the ranges of Section 4. The regression sends several channels and 10 to 30 patterns per test; a rate here is not a regression escape rate. | Stated with every rate. |
| T3 | Reduced replay environment (stubbed TL-UL agent, sequences, `cip_base` classes; `docs/RESULTS_E02.md`, Section 2). No label is established in the dvsim bench. | Open; needs a commercial simulator. |
| T4 | Oracle admissibility: a mutant the oracle does not flag is not thereby correct (open-ended start latency, behaviour before the enable, `docs/AUDIT_E06.md`, Section 6.3); `agreed_legal` on a mutant means "not flagged and accepted". Escape counts are lower bounds in this respect. | Stated; the `LAT_OPEN = 0` verdict is stored. |
| T5 | Oracle revision 2 of PWM has no recorded independent audit (`MEMORY.md`, P30); the PATTGEN oracle has open corrections (`docs/RESULTS_E06.md`, Section 3.1). A change of an oracle changes labels; labels are recomputable from the stored traces without simulation. | Open. |
| T6 | Simulator: mutant traces come from Icarus on an sv2v translation. The translation is validated for the unmodified designs only. | Controls K4, K5. |
| T7 | Compare location for PWM is taken from the port. | Used only when port and real classes agree on both counts; K6. |
| T8 | The mutated files are the datapath files; faults in `*_reg_top.sv`, in the CDC and in primitives are not generated; the wrapper bypasses the register file. | Stated. |
| T9 | Single author: generator, pipeline, labeller and re-derivation script were written in one session by one agent. | Open: independent audit required before use (`AGENTS.md`, Section 3.4). |

### 9.2 Controls

| # | Control | Criterion (fixed before the run) |
|---|---|---|
| K1 | Planted known-escape mutants (PWM `m_en_ignored`, `m_fullcycle`; PATTGEN `e06_pcl_period_m`, `e06_extra_rep_m`, `e06_pda_idle_inv_m`) through the full pipeline | Each has at least one `escape` and no `detected` run in the region in which E05 and E06 measured it (PWM: stratum `plain`; PATTGEN: all strata) |
| K2 | Planted detected mutants (PWM `m_stuck0`, `m_phase_ignored`, `m_duty_half` in `plain`; PATTGEN `e06_ctl_bit_order_m`, `e06_ctl_short_m`) | Every flagged valid run is `detected`; no `escape`, no `accepted_uncompared` |
| K3 | Planted race-dependent mutant (PATTGEN `e06_pda_half_m`) | No `escape`; accepted violations are `excluded:race_dependent` |
| K4 | Baseline fidelity: every stored baseline trace against the audited Verilator runner on the original SystemVerilog (`tools/scale/check_baseline.py`) | sha256 equal for every configuration |
| K5 | Identity netlist of G-YOS | `not_activated` in every configuration |
| K6 | Independent re-derivation of a seeded, label-stratified sample of 30 runs per IP: Verilator on the mutated original source, oracle called directly, audited command-line replay with the owners' binaries, separately written decision table (`tools/scale/rederive.py`) | Trace and label equal for every re-derivable run |
| K7 | No absolute path or user name in any data file | `grep` for the home directory prefix over the decompressed data returns nothing |
| K8 | Port against real classes over all distinct evaluations | Disagreements are listed, not removed |

## 10. Staged plan

| Stage | Content | Go / no-go criterion to enter | Compute (**projection**, this machine, shared, 3 workers) | Storage (stored form) | Owner provides |
|---|---|---|---|---|---|
| 1. Pilot (done) | PWM and PATTGEN, G-SRC exhaustive and 300 G-YOS mutants each, 24 configurations; controls K1 to K8 | n/a | 25 min for the four master generated campaigns and controls (measured) | 2.4 MB (measured, master) | nothing |
| 2. 10^5 runs | Independent audit of `tools/scale` and of the pilot labels; PWM and PATTGEN, both versions, G-SRC exhaustive x 128 configurations (about 157 000 runs) plus 1000 G-YOS mutants x 32; SPI Host and CSRNG adapters with G-SRC x 24 configurations as their pilot; mechanism tags; equivalence check of the not-activated set; Parquet export | Controls K1 to K6 pass in the pilot; the audit finds no label error that changes a rate beyond its interval; SPI Host and CSRNG infrastructure idle and their replay engines audited | PWM and PATTGEN part (285 000 runs): about 4 h (from Section 7.1). SPI Host and CSRNG: not projected | about 25 MB for the PWM and PATTGEN part | Decision on the audit agent; a window in which the SPI Host and CSRNG harnesses are not in use |
| 3. 10^6 runs and above | All four IPs, both versions; G-SRC exhaustive (7840 mutants) x 128 configurations = 1.0 x 10^6 runs; G-YOS to the target volume; throughput measures of Section 7.3; public release package (data, manifest, datasheet, loader, licence) | Stage 2 controls pass on all four IPs; port and real classes agree, or the disagreements are explained; the release decision of `MEMORY.md`, Q21, is taken | 10^6 runs: 1 to 2 days on this machine if unshared and with the measures of Section 7.3 (**hypothesis**, not measured); 10^7 runs: a 32-to-64-core host for several days | 10^6: about 0.1 GB; 10^7: about 1 GB; expanded form with logs: 15 GB per 10^6 runs | An unshared machine or a cloud budget; the publication decision and hosting location (for example Zenodo or a dataset hub); confirmation of the licence for data derived from OpenTitan sources (Apache-2.0); optionally a commercial simulator for T3 |

## 11. What the owner must provide

1. An independent audit of `tools/scale/` and of the pilot before any number is used
   (`AGENTS.md`, Sections 3.4 and 3.5, L6).
2. A decision between running stage 3 on this machine after the other workstreams end, and a
   larger host or cloud sandbox; for the second, the budget and the place where `third_party/`
   (UVM, OpenTitan clones, regtool environment) may be uploaded.
3. The publication decision and hosting for the corpus, and the name.
4. Agreement of the owners of `spec/`, `spec_pattgen/` and the replay engines to the changes of
   Section 7.3 that touch their components, or the decision to scale by cores only.

## 12. Tools

| File | Purpose |
|---|---|
| `tools/scale/gen_src.py` | G-SRC |
| `tools/scale/gen_yosys.py` | G-YOS |
| `tools/scale/scale_lib.py` | Paths, hashing, trace packing, simulation, adapters for PWM and PATTGEN |
| `tools/scale/campaign.py` | The pipeline |
| `tools/scale/label.py` | The labelling rule |
| `tools/scale/stats.py` | Manifest, summary, tables, committed sample |
| `tools/scale/rederive.py` | Control K6 |
| `tools/scale/check_baseline.py` | Control K4 |
| `tools/scale/tb/pwm_batch_tb.v`, `pattgen_batch_tb.v` | Batch testbenches |

Commands (from the repository root):

```
.venv/bin/python tools/scale/campaign.py --ip pwm --version master --gen src --name pilot_v1 --n 400 --configs 24
.venv/bin/python tools/scale/campaign.py --ip pattgen --version master --gen yosys --name pilot_v1 --n 300 --configs 24
.venv/bin/python tools/scale/campaign.py --ip pwm --version master --gen planted --name pilot_v1 --configs 24 --planted m_en_ignored m_fullcycle m_stuck0 m_phase_ignored m_duty_half
.venv/bin/python tools/scale/stats.py pilot_v1
.venv/bin/python tools/scale/rederive.py pilot_v1 --ip pwm --n 30 --seed 7
.venv/bin/python tools/scale/check_baseline.py pilot_v1 pwm_master_src pattgen_master_src
```

Seed of the pilot: `20261124`. `--n 400` exceeds the candidate count and selects every candidate.
