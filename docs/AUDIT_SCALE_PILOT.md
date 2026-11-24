# AUDIT SCALE PILOT: adversarial audit of the pilot of the tool-labelled mutant corpus (PWM and PATTGEN, both versions)

Date: 2026-11-24. Subject: `tools/scale/`, `docs/SCALE_PLAN.md`, `docs/RESULTS_SCALE_PILOT.md`,
`results/scale_pilot/`, and the data directory `../uvm-escape-data/pilot_v1/` (read-only).
Auditor: independent agent; received the artifacts and the report under audit, not the author's
reasoning beyond it.

Verdict vocabulary: CONFIRMED, CONFIRMED WITH QUALIFICATION, REFUTED. Evidence labels: *executed*
(run by the auditor in this audit; script named), *read* (established by reading source or
documentation), *stored* (taken from the data directory or `results/scale_pilot/` and re-checked
only as stated). Auditor scripts and outputs: `build/audit_scale/` (scratch, not versioned):
`aud_rederive.py`, `aud_data.py`, `aud_port.py`, `aud_gen.py`, `aud_base.py`, `aud_order.py`,
`aud_cm.py`. This file is the only file the audit wrote into the versioned tree. Nothing was
committed or pushed.

Terms. "Run" = one (mutant, configuration) record. "Flagged valid run" = the pilot's denominator:
label `escape`, `accepted_uncompared` or `detected`. "Distinct evaluation" = one distinct
(configuration, trace) pair. "Signature" of a mutant = the tuple of its 24 trace hashes.
"Generated campaigns" = the six campaigns `pwm_master_src`, `pwm_master_yosys`, `pwm_eg_src`,
`pattgen_master_src`, `pattgen_master_yosys`, `pattgen_eg_src` (the four planted campaigns are
controls).

## 1. Scope and method

1. Read (*read*): `tools/scale/scale_lib.py`, `label.py`, `campaign.py`, `gen_src.py`,
   `gen_yosys.py`, `stats.py`, `rederive.py`, `tb/pwm_batch_tb.v`; `docs/RESULTS_SCALE_PILOT.md` in
   full; `docs/SCALE_PLAN.md` Sections 1, 3, 4, 6, 7, 8; the rule sections of `docs/RESULTS_E05.md`
   (3.1, 3.2, 3.7.2), `docs/AUDIT_E05.md` (Section 4), `docs/AUDIT_E06.md` (Sections 1, 2, 4);
   `rtl_harness/run_rtl.py`, `rtl_harness/pattgen/run_rtl.py`, `rtl_harness/trace_tb.sv`;
   `harness/replay/replay.py`, `harness/replay_pattgen/replay.py` and `batch.py`;
   `harness/formal_pattgen/e06lib.py`, `validate_pg.py` (`race_lines`);
   `harness/formal/validate_escape_witness.py` (parameter sets, `carries`);
   `docs/PRIOR_ART_VERIFIED.md` (Table I rows); the compare routine of both PWM scoreboards.
2. Executed (*executed*), all with private outputs under `build/audit_scale/`:
   * `aud_rederive.py --mode sample`: independent re-derivation of 144 sampled labels (Section 2).
   * `aud_rederive.py --mode planted`: every run of the 22 planted mutants (528 runs; Section 5).
   * `aud_rederive.py --mode identity`: the Yosys identity netlist, rebuilt, 24 configurations per
     IP.
   * `aud_rederive.py --mode reset` and `aud_order.py`: targeted tests of mutants on reset lines and
     of the order dependence of the pilot's batch simulation (Section 2.6).
   * `aud_data.py`: label counts, denominators, bootstrap intervals, signatures, manifests, grep.
   * `aud_port.py`: port against real classes on 300 sampled distinct evaluations; covering item of
     every distinct PWM escape trace (190 traces).
   * `aud_gen.py`: regeneration of every G-SRC mutant list (four campaigns) and both G-YOS lists.
   * `tools/scale/campaign.py --ip pattgen --version master --gen yosys --n 300 --configs 24
     --seed 20261124 --jobs 1` with `UVM_ESCAPE_DATA=build/audit_scale/data` and
     `--name audit_scale_repro`: reproduction of one whole campaign (Section 7.3).
3. Re-derivation path of `aud_rederive.py`. It shares no code with `tools/scale/` except
   `gen_yosys.strip_params` (a text helper, Yosys mutants only). Simulation: Verilator 5.050 on the
   original SystemVerilog with the stored edit applied to the stored line, through
   `rtl_harness/trace_tb.sv` and `rtl_harness/pattgen/trace_tb.sv` with the command line of the
   audited runners, one process per run (the pilot: sv2v translation, Icarus Verilog, one `vvp`
   process for 24 runs). Oracle: `spec/pwm_spec_model.py` and `spec_pattgen/pattgen_spec_model.py`
   called directly; earlgrey PWM under both parameter sets (documentation; `LAT=1, EN_LAT=0`),
   baseline under the calibrated set. Real classes: private copies of the owners' four replay
   binaries (sha256 equal to the values recorded in every `campaign.json`), driven with
   `replay.plan_writes` (PWM) and `replay.prepare` (PATTGEN). Compared-item positions for PWM: taken
   from the messages of the real scoreboard (`MATCHED`, `did not MATCH`, visible with
   `+replay_verbose`), not from the checker port. Rules (i) to (iii) of the assignment written out
   separately in `decide()`.
4. Not done: no run of the dvsim bench (no simulator); no SPI Host or CSRNG; no formal equivalence
   check; no re-implementation of the oracle, the port or the replay engine (used as delivered,
   under their own audits; no audit of oracle revision 2 of PWM is recorded); the author's
   `rederive.py` was not re-executed (superseded by Section 2); the two unread novelty items are
   outside this audit.
5. Machine: shared, load average 20 to 25 during the audit; at most two heavy processes of the
   audit at a time. Deviation from the scratch rule, recorded: `campaign.py` hard-codes its scratch
   directory as `build/scale_<name>/`, so the reproduction of item 2 wrote
   `build/scale_audit_scale_repro/` (816 kB, private name) beside `build/audit_scale/`. Removed at
   the end of the audit: that directory, the private copies of the replay binaries, the Verilator
   build directories and the reproduced data. Kept: the scripts, the logs and the per-run row
   files `rederive_*.jsonl` (1.1 MB).

## 2. Label re-derivation

### 2.1 Sample

Seed string `audit-scale-pilot-314159/<ip>/<version>`. Pool per IP version: every mutant run of
the generated campaigns (G-SRC and G-YOS pooled; baselines, identity and planted runs excluded).
Stratified by stored label, every label present, 5 runs per label (PWM) or 4 (PATTGEN), all runs
of a label when fewer exist.

| IP version | Runs sampled | Distinct mutants | From G-SRC / G-YOS | Labels covered |
|---|---|---|---|---|
| PWM master | 28 | 26 | 14 / 14 | 7 (`rejected_unflagged`: 1 run exists; `excluded:invalid`: 2 exist) |
| PWM earlgrey | 40 | 32 | 40 / 0 | 8 |
| PATTGEN master | 40 | 36 | 16 / 24 | 10 |
| PATTGEN earlgrey | 36 | 32 | 36 / 0 | 9 |
| Total | 144 | 126 | 106 / 38 | every label that occurs, including every exclusion reason |

### 2.2 Results (*executed*, `aud_rederive.py --mode sample`, `aud_cm.py sample`)

| Check | Result |
|---|---|
| Stored trace body reproduces its sha256 | 129 of 129 runs that have a stored trace |
| Mutated source file rebuilt from (file, line, mutated text) has the stored `source_sha256` | 106 of 106 G-SRC runs |
| Baseline trace, Verilator on SystemVerilog against the stored Icarus-on-sv2v trace | equal in 144 of 144 |
| Mutant pins, Verilator on mutated SystemVerilog (G-SRC) or on the regenerated netlist (G-YOS) against the stored trace | equal in 129 of 129 (G-YOS: 35 of 35) |
| Oracle first-violation line, pilot against auditor | equal in 129 of 129 |
| Verdict of the real classes | equal in 129 of 129 |
| Covering flag (`cmp_at_or_after_viol`), port-derived (pilot) against real-scoreboard-derived (auditor) | equal in 32 of 32 `escape` and `accepted_uncompared` runs |
| Label | equal in 129 of 144; equal in 129 of 129 runs for which the pilot stored a trace |

Confusion matrix (rows: pilot label; columns: auditor label).

| Pilot label | n | Same label | Other label |
|---|---|---|---|
| `escape` | 18 | 18 | 0 |
| `accepted_uncompared` | 14 | 14 | 0 |
| `detected` | 18 | 18 | 0 |
| `rejected_unflagged` | 14 | 14 | 0 |
| `agreed_legal` | 18 | 18 | 0 |
| `not_activated` | 18 | 18 | 0 |
| `excluded:timeout` | 8 | 8 | 0 |
| `excluded:scn_oob` | 8 | 8 | 0 |
| `excluded:race_dependent` | 8 | 8 | 0 |
| `excluded:baseline_rejected` | 5 | 5 | 0 |
| `excluded:invalid` | 15 | 0 | `not_activated` 14, `detected` 1 |
| Total | 144 | 129 | 15 |

### 2.3 The 15 disagreements

All 15 are `excluded:invalid` records (`x_on_observed_signal`, no stored trace). Cause, one for all:
the mutant removes or disables the initialisation or the clocking of a register (`DROP` of an
assignment in 12 runs of 8 G-SRC mutants, the two inspected being reset assignments;
`const0`/`const1` on the clock port of a flip-flop in 3 runs of 3 G-YOS mutants), the four-state
simulator shows `x` on an observed column, and the pilot discards the run. The two-state Verilator simulation starts the register at 0 and yields a definite trace:
equal to the baseline in 14 runs, rejected with a specification violation in 1
(`pattgen-master-ycc68074a71-pd0_single-000`). Neither value is the label of the hardware fault:
the register is uninitialised. The pilot's exclusion of these 22 records (2, 8, 5, 3, 4 per
campaign) is correct; their number is too small to move a rate. They are, however, the visible
part of the defect of Section 2.6.

### 2.4 Rule-by-rule findings (*read* unless marked)

| # | Question of the assignment | Finding |
|---|---|---|
| 1 | Baseline-clean rule per run, same configuration and same event timing | Yes. The baseline is simulated from the same input line (configuration and schedule, `campaign.py:70,95,167`) and replayed with the same lead (PWM) or agent line (PATTGEN). Baseline label recomputed per mutant run (`label.py:70-76`). *Executed*: 144 of 144 baselines equal. |
| 2 | "Comparison at or after the violation": computed or assumed | PATTGEN: computed from the replay's item positions (`scale_lib.py`, `PattgenIP.compared_at_or_after`). PWM: taken from the checker port's per-item actions, used only when the port and the real classes agree on `n_items` and `n_compared`; otherwise `excluded:compare_not_located` (0 runs). The item positions and decisions of the real classes are not stored (`campaign.py:252` drops `item_cycles`). *Executed*: the flag derived from the real scoreboard's own messages equals the port-derived flag on 32 of 32 sampled runs and on 190 of 190 distinct PWM escape traces. |
| 3 | What "comparison at or after" establishes | Less than the label suggests. E05 defines the covering item as the first item that can carry the first violation (`docs/RESULTS_E05.md`, 3.2 item 3). *Executed* (`aud_port.py`), distinct escape traces: PWM master G-SRC 63, covering item compared in 3, not compared in 60 (a later item is compared, two to five or more items later); PWM master G-YOS 11: 1 and 10; PWM earlgrey 116: 61 and 55. In 125 of 190 distinct PWM escape traces the scoreboard did not compare the item that carries the violation; the pilot label `escape` then means "violation in an ignored item, legal behaviour compared afterwards" (class M-IGNORED and EG-STARTWIN of E05). The pilot does not store the disposition of the covering item. |
| 4 | Earlgrey PWM oracle parameters | The calibrated ones: `ORACLE_SETS` and `BASELINE_PARAMS` of `scale_lib.py` equal `validate_escape_witness.py:40-41` and `docs/RESULTS_E05.md` 3.1 (violation under documentation and under `LAT=1, EN_LAT=0`; baseline clean under the latter). Deviation: the stored silent layer of earlgrey is that of the documentation set only (`scale_lib.py`, `det["doc"]["silent_ids"]`); 16 of 24 earlgrey baselines are silent-flagged under it, 11 of 24 under the calibrated set (*executed*, `aud_base.py`). |
| 5 | Oracle "no verdict" and `cfg_oob` | PATTGEN `cfg_oob` of the oracle sets the flag and gives `excluded:cfg_oob`; 0 runs (the slice has `PREDIV <= 20`). The PATTGEN oracle reports no violation on 556 of 1436 (master G-SRC), 598 of 1474 (G-YOS) and 653 of 1489 (earlgrey) traces in which `intr_done` never rises; they are removed by the time-out rule, which precedes the oracle test, and are not counted clean. The PWM oracle has no "no verdict" output. |
| 6 | Race rule | Same rule as E06 (`validate_pg.race_lines`): `pda` changes on the line of a sampling edge. *Executed*: 8 of 8 sampled, 48 of 48 planted `pda_half` runs. Asymmetry: the rule is applied to accepted violations only (`label.py:83-86`). Race-flagged runs that remain in the denominator as `detected`: 128 of 872 (PATTGEN master G-SRC), 291 of 1326 (G-YOS), 85 of 847 (earlgrey) (*stored*, `flags.race`). |
| 7 | Time-outs and out-of-order sequences produced by a mutant | Every one is produced by the mutant: all 96 baselines complete and are in sequence order. `excluded:timeout` is assigned when `intr_done` never rises in the mutant trace (0 replay time-outs occurred; the real classes ACCEPT with `n_compared` = 0 in 4399 of 4399 such runs). `excluded:scn_oob` (744 runs, all specification-violating, all ACCEPT with `n_compared` = 0) has one cause in the sample (8 of 8, and 10 of 10 in `aud_port.py`): `intr_done` is high at or before the enable, so the planner places the read before the enable. The pilot removes both classes from every rate. `docs/AUDIT_E06.md` (class E6) establishes that a bench in this state ends by the simulation time-out, "which is a failure": these runs are detections by the bench, not by the scoreboard, and not neutral. Effect on the rates: Section 3.3. |
| 8 | `detected` | Any REJECT of a flagged trace, wherever the error is raised relative to the violation. Not examined further. |

### 2.5 State carried between the runs of a batch (*executed*; outside the random sample)

`tools/scale/tb/pwm_batch_tb.v` and `pattgen_batch_tb.v` simulate the 24 configurations of a mutant
in one `vvp` process and reset the design before each. A mutant that removes a reset assignment
keeps, in runs 2 to 24, the register value left by the previous configuration.

| Mutant (campaign `pwm_master_src`) | Edit | Pilot labels | Verilator, one process per run |
|---|---|---|---|
| `s53e11f48b2` | `pwm_chan.sv:243`, `pwm_q <= 1'b0;` dropped from the reset branch | 1 `excluded:invalid` (first run of the batch), 6 `escape`, 5 `agreed_legal`, 12 `not_activated` | 24 of 24 `not_activated`; the 11 `escape` and `agreed_legal` traces differ from the isolated simulation from line 0 |

The 6 `escape` labels of this mutant (6 of the 157 of `pwm_master_src`) are functions of the order
of the configurations, not of (mutant, configuration): the pin register starts each run with the
last pin value of the previous configuration.

| Test | Mutants | Result |
|---|---|---|
| `aud_rederive.py --mode reset`, PWM master: seeded choice among mutants with an `x` record or an edit on a line containing `rst`; Verilator, one process per run | 5 (120 runs) | 1 order-dependent (above); the 4 others equal to the stored traces in 96 of 96 runs |
| Same, PATTGEN master (G-SRC and G-YOS) | 7 (168 runs) | stored traces equal in 163 of 163; the 5 others are the `x` records |
| `aud_order.py`, PWM master G-SRC: the pilot's own flow (sv2v, Icarus, one `vvp` process), configurations in stored and in reversed order; all 22 mutants with an `x` record or an edit on a `rst` line | 22 (528 runs) | 2 order-dependent: `s53e11f48b2`, 15 of 24 traces change with the order (pilot labels of these runs: 4 `escape`, 3 `agreed_legal`, 7 `not_activated`, 1 `excluded:invalid`); `s9c7d641b49` (`pwm_core.sv:95`, `cntr_en_q <= '0;` dropped), 2 runs (the `x` moves to whichever configuration is first) |
| Same, 12 further G-SRC mutants drawn at random | 12 (288 runs) | 0 order-dependent |
| Same, PATTGEN master G-SRC, 21 mutants with an `x` record or an edit on a `rst` line | 21 (504 runs) | 5 order-dependent, all `DROP`: the `x` appears in whichever configuration is first; the 23 other runs of each (115 runs) carry `not_activated` on leftover state |
| Same, 60 further G-SRC mutants drawn at random | 60 (1440 runs) | 0 order-dependent |

By-product: in the stored order the pilot's flow reproduces the stored trace hash in 2753 of 2753
runs that have one (288 + 526 + 1440 + 499), on the auditor's rebuild of 115 mutants. Scope of the
defect as measured: `DROP` of a reset assignment, 7 of the 115 mutants tested, 6 `escape` labels
affected, all in `pwm_master_src`. Not tested: the other 311 G-SRC mutants of PWM master and 186
of PATTGEN master (a dropped reset assignment whose register is not observed as `x` in the first
run is not in the targeted set), the earlgrey campaigns, and the G-YOS campaigns beyond the 3
mutants above.

### 2.6 Verdict on the labels

The labelling rule is implemented as `docs/SCALE_PLAN.md` Section 5.4 states it, and the stored
labels are reproduced by an independent path wherever the pilot stored a trace (129 of 129 sampled,
528 of 528 planted). Three defects of substance: (a) the batch simulation is not isolated per run
(2.5); (b) mutant-caused bench time-outs and out-of-order sequences are treated as neutral
exclusions (2.4, row 7); (c) `escape` does not distinguish a compared covering item from an ignored
one (2.4, row 3).

## 3. Denominators and intervals

### 3.1 Reconstruction (*executed*, `aud_data.py`, from `runs.jsonl.gz`)

| Campaign | Mutant runs | `not_activated` | Activated | Excluded (reasons) | `agreed_legal` | `rejected_unflagged` | Flagged valid |
|---|---|---|---|---|---|---|---|
| `pwm_master_src` | 8280 | 4654 | 3624 | 2 (invalid 2) | 80 | 0 | 3544 |
| `pwm_master_yosys` | 7200 | 5396 | 1804 | 0 | 18 | 1 | 1785 |
| `pwm_eg_src` | 8304 | 5397 | 2899 | 123 (baseline rejected 115, invalid 8) | 64 | 7 | 2713 |
| `pattgen_master_src` | 6408 | 2982 | 3421 | 1722 (time-out 1436, `scn_oob` 264, race 17, invalid 5) | 254 | 225 | 1225 |
| `pattgen_master_yosys` | 7200 | 3433 | 3764 | 1733 (1474, 216, 40, 3) | 187 | 185 | 1662 |
| `pattgen_eg_src` | 6432 | 3007 | 3421 | 1769 (1489, 264, 12, 4) | 315 | 128 | 1213 |

Every denominator of `docs/RESULTS_SCALE_PILOT.md` Section 3.4 is reproduced. Over the whole pilot:
44 352 mutant runs, of which 24 940 (0.562) are not activated, 22 are invalid and 19 390 are
activated.

### 3.2 What the PATTGEN denominator is

| | `pattgen_master_src` | `pattgen_eg_src` | `pattgen_master_yosys` |
|---|---|---|---|
| Activated runs | 3421 | 3421 | 3764 |
| Excluded, of activated | 1717 (0.502) | 1765 (0.516) | 1730 (0.460) |
| Flagged valid, of activated | 1225 (0.358) | 1213 (0.355) | 1662 (0.442) |
| Activated mutants | 169 | 170 | 193 |
| Mutants with a flagged valid run | 87 | 90 | 120 |
| Activated mutants with a time-out and no flagged valid run | 62 | 60 | 60 |
| Mutants that time out in all 24 configurations | 38 | 38 | 38 |
| Time-out runs / distinct time-out traces | 1436 / 173 | 1489 / 170 | 1474 / 248 |

The rate "0.288" is a rate over 36 % of the activated runs, contributed by 87 of 169 activated
mutants. The subset is selected by the mutant's own behaviour (it must raise `intr_done` and must
not raise it early), not at random.

### 3.3 The escape rate under other denominators (*executed*)

Numerator: the pilot's `escape` count in every column. D0 = pilot. D1 = all activated runs. D2 =
all activated runs with a specification violation (excluded ones included). D3 = flagged valid
runs plus mutant-caused time-outs, counted as detected by the bench. D4 = D3 plus `scn_oob`. D5 =
D0 without the race-flagged `detected` runs (symmetric race rule). S = one representative mutant
per distinct signature (numerator and denominator recounted). T = distinct (configuration, trace)
pairs (numerator and denominator recounted).

| Campaign | `escape` | D0 | D1 | D2 | D3 | D4 | D5 | S | T |
|---|---|---|---|---|---|---|---|---|---|
| `pwm_master_src` | 157 | 0.044 (3544) | 0.043 (3624) | 0.044 (3544) | 0.044 | 0.044 | 0.044 | 0.049 (90 / 1833) | 0.070 (63 / 902) |
| `pwm_master_yosys` | 27 | 0.015 (1785) | 0.015 (1804) | 0.015 (1785) | 0.015 | 0.015 | 0.015 | 0.016 (22 / 1341) | 0.013 (11 / 828) |
| `pwm_eg_src` | 229 | 0.084 (2713) | 0.079 (2899) | 0.081 (2827) | 0.084 | 0.084 | 0.084 | 0.134 (178 / 1324) | 0.162 (116 / 717) |
| `pattgen_master_src` | 353 | 0.288 (1225) | 0.103 (3421) | 0.148 (2386) | 0.133 (2661) | 0.121 (2925) | 0.322 (1097) | 0.325 (258 / 795) | 0.366 (224 / 612) |
| `pattgen_master_yosys` | 310 | 0.187 (1662) | 0.082 (3764) | 0.111 (2794) | 0.099 (3136) | 0.092 (3352) | 0.226 (1371) | 0.251 (262 / 1042) | 0.290 (252 / 869) |
| `pattgen_eg_src` | 366 | 0.302 (1213) | 0.107 (3421) | 0.157 (2325) | 0.135 (2702) | 0.123 (2966) | 0.324 (1128) | 0.325 (251 / 772) | 0.389 (225 / 579) |

1. PWM master: the headline is stable under D1 to D5 (0.043 to 0.044) and rises to 0.049 and 0.070
   per distinct behaviour and per distinct trace.
2. PWM earlgrey: 0.079 to 0.084 over runs; 0.134 per distinct behaviour; 0.162 per distinct trace.
   The headline understates the rate per distinct behaviour by a factor of 1.6.
3. PATTGEN: the headline 0.288 (0.302) is the upper end over runs. With the bench time-outs
   counted as what `docs/AUDIT_E06.md` says they are, the rate is 0.133 (0.135); over all activated
   runs 0.103 (0.107). The headline moves by a factor of 2.2 to 2.8 with the denominator. Counting
   only the time-outs that also violate the specification (880, 836): 0.168, 0.179.
4. The PATTGEN time-out runs repeat few traces (173 distinct among 1436). Per distinct trace with
   the time-outs counted as detected: 224 / (612 + 173) = 0.285 (master G-SRC).
5. "Accepted violation" (escape plus `accepted_uncompared`) over D0: 0.251, 0.277, 0.794, 0.288,
   0.202, 0.302. For PWM earlgrey the split between the two labels (229 against 1924) carries the
   whole message; by Section 2.4 row 3 the split is not the split "compared / not compared at the
   violation".

### 3.4 Intervals

1. Construction (*read*, `stats.py:39-52`): percentile bootstrap over mutants of the ratio of sums,
   2000 resamples, seed 1. Runs within a mutant are kept together; clustering over mutants is
   respected.
2. Reproduction (*executed*, own implementation, 5000 resamples, seed 77): `pwm_master_src`
   [0.026, 0.067] against the reported [0.027, 0.067]; `pattgen_master_src` [0.191, 0.392] against
   [0.195, 0.396]; `pattgen_eg_src` [0.211, 0.397] against [0.211, 0.400]; `pwm_eg_src`
   [0.053, 0.118] against [0.053, 0.117]. Reproduced within resampling error. A binomial interval
   that ignores clustering would be [0.038, 0.051] and [0.263, 0.314]: the pilot did not make that
   error.
3. What the interval does not cover (*executed*, 3000 resamples each):

   | Campaign | Over mutants | Over distinct signatures | Over source lines | Over the 24 configurations | Mutants and configurations |
   |---|---|---|---|---|---|
   | `pwm_master_src` | [0.026, 0.066] | [0.021, 0.086] | [0.021, 0.075] | [0.025, 0.072] | [0.016, 0.080] |
   | `pwm_eg_src` | [0.054, 0.121] | [0.081, 0.192] | [0.038, 0.140] | [0.055, 0.123] | [0.043, 0.138] |
   | `pattgen_master_src` | [0.190, 0.391] | [0.203, 0.453] | [0.153, 0.451] | [0.246, 0.334] | [0.182, 0.397] |
   | `pattgen_eg_src` | [0.213, 0.396] | [0.214, 0.446] | [0.176, 0.456] | [0.258, 0.353] | [0.202, 0.416] |

   Mutants are not independent units: 261 activated PWM master mutants are 137 behaviours on 120
   source lines. The 24 configurations are one fixed draw shared by all mutants; the reported
   interval is conditional on it. Per-configuration escape rate, `pwm_master_src`: 0 to 0.304,
   three configurations without an escape, three configurations hold 0.49 of the escapes.
4. Concentration: five mutants hold 0.53 of the 157 escapes of `pwm_master_src` (0.34 for
   `pattgen_master_src`, 0.35 for `pwm_eg_src`).

## 4. Mutant quality

### 4.1 Operators

G-SRC (`gen_src.py`, one textual edit of one line): AOR, ROR, LOR, NEG, UOD, CONST, MISS, OBO,
STUCK, DROP. Candidates (*executed*, `aud_gen.py`): PWM master 345 (STUCK 117, NEG 42, LOR 39, CONST
34, DROP 29, UOD 23, MISS 22, OBO 22, ROR 9, AOR 8) on 120 lines; PWM earlgrey 346 on 95 lines;
PATTGEN master 269 (STUCK 113, CONST 50, DROP 30, NEG 29, UOD 20, OBO 10, LOR 7, ROR 5, AOR 3,
MISS 2) on 83 lines; PATTGEN earlgrey 270 on 78 lines. `--n 400` exceeds the candidate count: the
G-SRC sets are exhaustive, the seed fixes only the order. STUCK is 34 % (PWM) and 42 % (PATTGEN) of
the mutants and 38 % of the PATTGEN escapes (135 of 353); CONST another 36 %. G-YOS (Yosys `mutate`,
modes `inv`, `const0`, `const1`, `cnot0`, `cnot1` on a cell port bit): 300 per IP, the first 300
IP-module entries of `mutate -list 1200 -seed 261124`; 300 distinct cell port bits on 178 (PWM) and
185 (PATTGEN) distinct wire bits.

### 4.2 Determinism (*executed*, `aud_gen.py`, two generations each)

| Generator | Regenerated | Equal to `mutants.jsonl` (id, order, `source_sha256` or command) |
|---|---|---|
| G-SRC, four campaigns | 345, 346, 269, 270 | 345, 346, 269, 270 (the first 50 and all others) |
| G-YOS, PWM and PATTGEN master | 300, 300 | 300, 300 |

Generation is deterministic from the recorded seed, the sources and the tool versions. G-YOS
depends in addition on the sv2v output and on the Yosys version; neither the translated netlist
nor a mutated netlist is hashed in the records.

### 4.3 Duplicates and equivalents (*executed*, `aud_data.py`)

| Campaign | Compiled | Never activated | Activated | Distinct signatures among activated | Redundant mutants | Largest group |
|---|---|---|---|---|---|---|
| `pwm_master_src` | 345 | 84 | 261 | 137 | 124 | 15 |
| `pwm_master_yosys` | 300 | 140 | 160 | 119 | 41 | 8 |
| `pwm_eg_src` | 346 | 105 | 241 | 108 | 133 | 32 |
| `pattgen_master_src` | 267 | 98 | 169 | 80 | 89 | 15 |
| `pattgen_master_yosys` | 300 | 107 | 193 | 113 | 80 | 14 |
| `pattgen_eg_src` | 268 | 98 | 170 | 82 | 88 | 15 |
| Total | 1826 | 632 | 1194 | 639 | 555 | |

1. 555 of 1194 activated mutants (0.46) repeat the 24-trace behaviour of another mutant of the same
   campaign. The pilot's mutant-level table counts each of them.
2. The 632 never-activated mutants are not established as equivalent (no equivalence check; the
   report says so).
3. Distinct labelled (configuration, trace) pairs of activated mutant runs: 946, 837, 807, 1152,
   1411, 1099; G-SRC and G-YOS of one IP version share 460 (PWM) and 551 (PATTGEN) of them. Total
   distinct: 5241 (labels: Section 3.3, column T).
4. Mutant level per distinct signature, "at least one `escape`" over signatures with a flagged
   valid run: `pwm_master_src` 31 of 134 (0.23; pilot 65 of 255, 0.25); `pwm_eg_src` 32 of 103
   (0.31; pilot 0.22); `pattgen_master_src` 27 of 57 (0.47; pilot 0.43); `pattgen_eg_src` 39 of 59
   (0.66; pilot 0.62).

### 4.4 Where activated runs differ from the baseline (*executed*)

1. Before reset release: not observable; a trace starts at reset release.
2. `x`: 22 runs of 15 mutants, excluded (Section 2.3); the same mutants are order-dependent
   (Section 2.5).
3. Pins differ only on lines before the enable event (before `CNTR_EN` for PWM, before the enable
   for PATTGEN): `pwm_master_src` 59 runs, of which 34 `escape`; `pattgen_master_src` 192 runs (48
   `escape`, 48 `detected`, 48 `rejected_unflagged`, 48 `agreed_legal`); `pattgen_eg_src` 192 (56
   `escape`); none in `pwm_eg_src` and the G-YOS campaigns.
4. Pins identical to the baseline, only `start_cntr`, `en`, `enable` or `intr_done` differ:
   `pwm_master_src` 24 and `pwm_master_yosys` 1 (`agreed_legal`); `pattgen_master_src` 240 (96
   `agreed_legal`, 96 `scn_oob`, 48 time-out); `pattgen_master_yosys` 319; `pattgen_eg_src` 261, of which 2 `escape` with pins
   equal to those of the unmodified RTL.
5. First violation before the enable event: 50 of 157 escapes of `pwm_master_src` have their first
   violation on lines 0 to 3 (before `CNTR_EN`), 57 before `PWM_EN`; `pwm_eg_src` 13 and 22 of 229;
   `pattgen_master_src` 124 of 353 before the enable (96 on lines 0 to 3); `pattgen_eg_src` 136 of
   366. A third of the escapes are start-up deviations of the kind E05 names EG-UNOBSERVED and
   E06 names E4.

### 4.5 Fidelity of the Yosys netlist flow (*executed*)

Identity netlist rebuilt by the auditor (own Yosys script, no `mutate` command), simulated with
Verilator: pins equal to the baseline and to the stored identity traces in 24 of 24 configurations
(PWM master; the row file of this first run was not kept) and 24 of 24 (PATTGEN master). Mutated
netlists regenerated from the stored command
and simulated with Verilator: pins equal to the stored traces in 35 of 35 sampled runs (35
mutants). The assignment asked for 20.

### 4.6 Configurations (*executed*)

1. Every design of a campaign has the same 24 configurations (`cfg_id` sets equal for all 1860
   designs, baselines included); the G-SRC, G-YOS and planted campaigns of one IP version share
   one `configs.json`.
2. Allocation as the plan states: PWM 8 / 8 / 8 over `plain`, `blink`, `htbt`; PATTGEN 6 per
   stratum.
3. Coverage of the slice by one draw of 24: PWM master `CLK_DIV` = 3 in 12 configurations and
   `DC_RESN` = 2 in 2; scoreboard lead 4 in 17 of 24 (master) and 9 of 24 (earlgrey); PATTGEN master
   `PREDIV` = 20 in 6 of the 12 `pdN` configurations, `REPS` at most 10 (regression range 30),
   earlgrey `REPS` at most 7. The sample is a fair draw of the stated generator and is small:
   Section 3.4 item 3.

## 5. Controls and baseline

### 5.1 Planted mutants (*executed*, `aud_rederive.py --mode planted`; Verilator, one process per run)

Pins equal to the stored traces and labels equal to the pilot's in 528 of 528 runs (120, 120, 144,
144).

| Control | Mutant | Auditor's labels | Outcome |
|---|---|---|---|
| E05 escape, PWM master | `m_en_ignored` | `plain` 8 of 8 `escape`; `blink` 7 `escape`, 1 not activated; `htbt` 5 `escape`, 2 `accepted_uncompared`, 1 `agreed_legal` | pass |
| E05 escape, PWM master | `m_fullcycle` | `plain` 8 of 8 `escape`; `blink` 2 `escape`, 6 `detected`; `htbt` 3, 2 `accepted_uncompared`, 2 `detected`, 1 `agreed_legal` | pass in `plain`, the region E05 measured |
| Detected, PWM master | `m_duty_half`, `m_stuck0` | `plain` 8 of 8 and `blink` 8 of 8 `detected`; `htbt` 5 `detected`, 3 `accepted_uncompared` each | pass in `plain` and `blink`; 3 of 8 heartbeat runs are accepted without a comparison |
| Detected, PWM master | `m_phase_ignored` | `plain` 6 `detected`, 2 not activated; `blink` 4 and 4; `htbt` 4 `detected`, 3 `accepted_uncompared`, 1 not activated | pass in `plain` |
| E05 escape, PWM earlgrey | `eg_en_ignored`, `eg_phase_ignored` | `plain` 8 of 8 and 5 of 5 flagged `escape` | pass |
| E05 classes without comparison, earlgrey | `eg_stuck0`, `eg_period` | 23 of 23 valid runs `accepted_uncompared` each | consistent with E05 (accepted, `n_compared` = 0) |
| E06 escape, PATTGEN | `pcl_period`, `extra_rep`, `pda_idle_inv` (master; earlgrey) | `escape` 22, 20, 24; 19, 19, 24; the rest `agreed_legal`; 0 `detected` | pass |
| Detected, PATTGEN | `ctl_bit_order`, `ctl_short` (master; earlgrey) | `detected` 6 and 10 (2 `rejected_unflagged`); 7 (1 `rejected_unflagged`) and 12; the rest not activated; 0 `escape` | pass |
| Race-dependent, PATTGEN | `pda_half` (master; earlgrey) | 24 of 24 and 24 of 24 `excluded:race_dependent` | pass |

Limit of the controls: the bit-flip class is activated in 6 and 8 of 24 configurations only; the
controls test the rule on mutants whose behaviour the pipeline's author knew.

### 5.2 Baseline: "0 false alarms in 96 runs" (*executed*, `aud_base.py`)

1. The rule returns `false_alarm` only when both oracle layers are clean (`label.py:62`;
   `docs/GLOSSARY.md`, "False alarm"). Baselines with a silent-layer deviation: PWM master 9 of 24,
   PWM earlgrey 16 of 24, PATTGEN master 24 of 24 (S-06, S-07), PATTGEN earlgrey 24 of 24. The
   label `false_alarm` is therefore reachable in 23 of the 96 baseline runs (15 PWM master, 8 PWM
   earlgrey) and in no PATTGEN run. "0 false alarms in 96 runs" is "0 in 23 runs in which the rule
   can fire"; for PATTGEN the statement is empty.
2. The rejected earlgrey PWM baseline, `blink-004` (`BLINK_PARAM` X = 8, Y = 9, `DC_RESN` = 3,
   `CLK_DIV` = 0, lead 3): specification layer clean under the calibrated set (and violating under
   the documentation set, as all 24 earlgrey baselines are: D1 of E05); silent ids S-04 and S-05
   (blink dwell and alignment) from line 158 under both sets; the real earlgrey scoreboard reports
   `did not MATCH` at cycles 473, 761 and 777 with 44 items compared. By the project's definition
   it is not a false alarm: the rule discards it because the silent layer is not clean. It is of
   the kind E05 records and did not pursue (the earlgrey checker rejects the unmodified RTL in 11
   of 200 and 5 of 120 configurations, blink and heartbeat included); 1 of 24 is consistent with
   those frequencies. It is not explained: S-04 and S-05 are also set on 9 accepted master baselines
   and 13 accepted earlgrey baselines (10 under the calibrated set), so the flag does not by itself
   account for the rejection.
3. Consequence in the corpus: 115 mutant runs of that configuration are `excluded:baseline_rejected`
   (correct under rule (ii)).

## 6. Port agreement

1. *Stored*: 6934 distinct evaluations = 240 baseline and 6694 mutant evaluations; verdict of the
   port equal to that of the real classes in 6934; 3127 REJECT, 3807 ACCEPT; `n_compared` equal in
   3807 of 3807 jointly accepted (`aud_data.py`).
2. *Executed* (`aud_port.py`, seed `audit-port-2718`, 150 PWM and 150 PATTGEN evaluations drawn from
   all ten campaigns): port and real classes re-run by the auditor; verdicts equal in 300 of 300;
   `n_compared` equal in 159 of 159 jointly accepted; the auditor's replay equals the stored verdict
   and `n_compared` in 300 of 300.
3. What "distinct evaluation" is. Only 10 to 20 % of the runs carry a distinct trace (0.117, 0.119,
   0.100 for PWM; 0.183, 0.198, 0.174 for PATTGEN); the figure is a statement about 6934 traces, not
   about 44 640 runs. Out-of-scenario and excluded traces are included: 591 distinct time-out traces
   and 264 distinct `scn_oob` traces, all ACCEPT with nothing compared. Of the 6934 evaluations,
   5104 are informative (REJECT, or ACCEPT with at least one comparison) and 1830 are acceptances
   with `n_compared` = 0, on which agreement is trivial. In the auditor's sample: 225 of 300
   informative.
4. The Wilson bound "at least 0.9956 per campaign" treats the traces of one mutant and of one
   configuration as independent draws. They are not.

## 7. Corpus hygiene and reproducibility

### 7.1 Manifests (*executed*, `aud_data.py`)

| Item | Result |
|---|---|
| `MANIFEST.json` against the files | 50 of 50 sha256 and sizes equal; the copy under `results/scale_pilot/` is identical |
| `campaign.json` file hashes | 40 of 40 equal |
| Committed sample | 200 of 200 records equal to the data records; 157 traces |
| Record against file, per run | trace sha256 from the stored body: 129 of 129 (sample) and 528 of 528 (planted); mutated source sha256: 106 of 106 |
| RTL sources on disk against `source_sha256` | equal for every file recorded |
| Replay binaries against `replay_binary_sha256` | 4 of 4 equal |
| Seeds, tool versions (sv2v, iverilog, yosys, verilator, python) | present in every `campaign.json` |
| Absolute paths, user names, host names (`/Users/`, `/home/`, the account names, `/private/`, `/var/folders`, `/tmp/`) | 0 hits in the decompressed data, the manifest and `results/scale_pilot/` |

Defects:

1. `repo_commit` differs between campaigns of one pilot (`95ce25a`, `415358b`, `aa4f50b`,
   `91df755`: the lead committed while the pilot ran), and none of the four commits contains
   `tools/scale/` (added in `708816a`; `git ls-tree`). No hash of the pipeline code is recorded:
   the manifest does not identify the code that produced the labels.
2. The master campaigns record 3 (PWM) and 11 (PATTGEN) source hashes: the PWM wrapper and both
   batch testbenches are not hashed (the earlgrey campaigns record them).
3. The data file hashes are not reproducible: a regenerated campaign has identical content and
   different `.gz` bytes (gzip header time; Section 7.3).
4. Not stored: the item positions and per-item decisions of the real classes (the covering flag
   cannot be recomputed from the corpus; claim 1 of the report, "every label is recomputable from
   stored data", holds only given the stored flag); the oracle's `done_missing`; the distinction
   between a replay time-out and a missing `intr_done` (one flag); the G-YOS netlist hashes.

### 7.2 Record schema against the plan

Every item of `docs/SCALE_PLAN.md` Section 1 (table "Recorded per run") is present in the 44 640
records: two key sets only (262 baseline records without `baseline`; 44 378 with it). Deviations:
Section 7.1, defect 4.

### 7.3 Reproduction of one campaign from the manifest (*executed*)

`pattgen_master_yosys` regenerated from its recorded parameters (seed `20261124`, `--n 300`,
24 configurations) into a private data directory: 301 designs built, 7248 records; decompressed
`runs.jsonl` and `traces.jsonl` byte-identical to the stored files, `mutants.jsonl` and
`configs.json` identical: 7248 of 7248 records, labels and trace hashes equal. The assignment asked
for a slice of 20 mutants; the command line cannot select a slice (`random.sample` and `mutate
-list` depend on `--n`), so the whole campaign was run. Wall time 489 s with one worker (the pilot:
77 s with three).

## 8. Throughput, storage and projections

1. Throughput recomputed from `campaign.json` (`n_runs` / `wall_seconds`): 9.3, 33.3, 26.4, 93.9
   (master), 12.0, 33.2 (earlgrey) records per second. Reproduced. The runner's start and end
   stamps give 2426 s for 44 640 records: 18.4 per second over the pilot.
2. The unit. A "labelled run" includes the 56 % not-activated runs and every repetition of a
   trace. In distinct evaluations per second the same campaigns give 1.08, 3.95, 4.82, 18.6, 1.20,
   5.78. The audit's reproduction of the fastest campaign ran at 14.8 records per second (one
   worker, load 20 to 25) against 93.9: the figures are measurements of a shared machine at one
   moment.
3. The projections name the bottleneck (interpreted simulation; one sv2v translation per mutant)
   and the shared machine; both statements are correct (`rtl_sim` 0.69 of the worker-seconds of
   `pwm_master_src`; mutant build 0.51 of `pattgen_master_src`). Not stated: 10^6 PWM G-SRC runs are
   2900 configurations of the same 345 mutants, that is of 137 behaviours; the volume adds
   configurations, not faults.
4. Storage. 3 744 193 bytes for 44 640 records = 83.9 bytes per record. It is not the index only:
   index 2 423 030 bytes (54 per record), packed distinct traces 406 499, mutant records 805 229,
   configurations and campaign files 109 435. The figure is this small because a trace is stored
   once per distinct (configuration, trace).
5. Expanded form, measured (*executed*, `aud_port.py`, 300 distinct evaluations; `aud_data.py`):
   JSON record 1.14 to 1.31 kB; canonical trace text 5.0 kB (PWM master), 6.1 kB (PWM earlgrey),
   3.9 kB and 2.5 kB (PATTGEN) per run; replay log at the default verbosity 3.65 kB (PWM, mean of
   150) and 2.67 kB (PATTGEN, mean of 150). Sum: about 9.9 kB (PWM master) and 7.7 kB (PATTGEN
   master) per run, against the plan's 15 kB, which rests on one log of 8.8 kB. A replay log that
   shows the per-item decisions (`+replay_verbose`) is 60 kB (mean of 190 PWM escape traces) to
   85 kB (mean of 68 sampled PWM runs).
6. A "20 GB-class" corpus in expanded form is about 2 x 10^6 run copies at the default verbosity,
   or about 3 x 10^5 with verbose logs. At the pilot's repetition ratio 84 % of those bytes are
   verbatim copies of a trace and a log that occur elsewhere in the corpus. Size in bytes is not a
   measure of evidence. The evidence of the pilot is 5241 distinct labelled (configuration, trace)
   pairs from 639 distinct mutant behaviours on 96 configurations, in 3.7 MB.

## 9. Prior-art comparison

Source of every prior-art number: `docs/PRIOR_ART_VERIFIED.md` (C4 to C8, Table I: 564 inserted, 68
candidate escapes, 41 confirmed; PWM 62, 46, 24, 15; PATTGEN 124, 84, 16, 8).

1. `docs/RESULTS_SCALE_PILOT.md` Section 3.8 states that the comparison is across different mutant
   sets, stimulus and judges and is not a replication. It computes no ratio across the two. The
   table nevertheless aligns unlike quantities under one row label:
   * "Never rejected": prior art, "pass all regression tests" in the bench; pilot, "never rejected
     by the real classes" in the replay. Of the 103 activated never-rejected PATTGEN earlgrey
     mutants, 77 have a bench time-out or an out-of-order sequence in at least one configuration; a
     regression would fail them. The like-for-like count is 26, of which 19 have an `escape`.
   * "With a violation established": prior art, 15 and 8 mutants that pass every test; pilot, "52"
     and "56" mutants with at least one `escape`, of which only 15 (PWM earlgrey) and 25 (PATTGEN
     earlgrey; 19 without time-out) are never rejected. A mutant that is rejected in another
     configuration is not a candidate escape in the prior art's sense.
2. `docs/SCALE_PLAN.md` Section 1: "The corpus is the direct counterpart of the 564-mutant study".
   OVERSTATED. The generators differ (LLM-inserted bugs against exhaustive first-order operators),
   the unit differs (mutant against run), the stimulus differs (regression tests against 24
   single-channel replays) and the pilot covers two of four IPs.
3. The run-level rates of the pilot (0.044, 0.084, 0.288, 0.302) have no counterpart in the prior
   art and are not comparable with 41 / 68 or with any figure of Table I.
4. The legitimate comparison is at mutant level, on `earlgrey_1.0.0`, with the definitions aligned
   and stated as a comparison of funnels, not of rates: prior art, activated mutants that pass
   every regression test and have a confirmed violation, 15 of 62 inserted (PWM) and 8 of 124
   (PATTGEN); pilot, activated mutants never rejected in 24 configurations, without a bench
   time-out, with at least one strict escape, 15 of 346 (PWM) and 19 of 270 (PATTGEN). The mutant
   sets differ, so the two fractions measure the generators as much as the checkers. A comparison
   of checkers requires the prior art's mutants run through this pipeline; they are not in this
   repository.

## 10. Verdict

### 10.1 The pipeline

**Fit after the listed corrections** (Section 11). The mechanics are sound: generation is
deterministic, a whole campaign regenerates record for record, stored traces and labels are
reproduced by a different simulator, a different front end and separately written rules, the
planted controls pass, and port and real classes agree. It is not fit to scale as delivered: the
batch simulation leaks state between runs, the PATTGEN rates are quoted over a subset selected by
the mutant, nearly half of the activated mutants are behavioural duplicates, and the manifest does
not identify the pipeline code.

### 10.2 Headline numbers

| # | Claim | Verdict | Qualification |
|---|---|---|---|
| 1 | 1852 mutants, 24 configurations each, 44 352 mutant runs | CONFIRMED | 1848 compile; 24 940 runs are not activated; 19 390 activated; 5241 distinct labelled traces; 639 distinct behaviours among 1194 activated generated mutants. |
| 2 | Every run labelled by tools under the audited rules | CONFIRMED WITH QUALIFICATION | 129 of 129 sampled and 528 of 528 planted labels re-derived. Runs of a batch are not isolated (Section 2.5); `escape` does not record whether the covering item was compared (125 of 190 distinct PWM escape traces: not compared). |
| 3 | Two generators, compile and activation rates | CONFIRMED | Compile 1226 of 1230 and 600 of 600; the four failures are zero-width parameter edits. Activation counts duplicates (Section 4.3). |
| 4 | PWM master: 157 escapes of 3544, 0.044 [0.027, 0.067] | CONFIRMED WITH QUALIFICATION | Stable under D1 to D5; 0.049 per distinct behaviour, 0.070 per distinct trace. At least 6 of the 157 are artefacts of the batch order. 50 of 157 start before `CNTR_EN`. Five mutants hold 0.53 of the escapes; three configurations 0.49. Interval conditional on the 24 configurations. |
| 5 | PWM earlgrey: 229 of 2713 (0.084), 1924 accepted without a covering comparison | CONFIRMED WITH QUALIFICATION | 0.134 per distinct behaviour, 0.162 per distinct trace. Not sampled by the author's re-derivation; 40 of 40 by this audit (35 with a stored trace). |
| 6 | PATTGEN: 353 of 1225 (0.288) and 366 of 1213 (0.302) | CONFIRMED as arithmetic; REFUTED as an escape rate of activated or specification-violating mutant runs | The denominator is 36 % of the activated runs from 87 of 169 (90 of 170) activated mutants, selected by the mutant's behaviour. 0.103 and 0.107 over activated runs; 0.148 and 0.157 over specification-violating runs; 0.133 and 0.135 with bench time-outs as detections. |
| 7 | Exclusions (time-outs, out-of-order sequences, race-dependent acceptances) | Counts CONFIRMED; neutrality REFUTED | Every time-out and every out-of-order sequence is caused by the mutant; the bench fails such a test (`docs/AUDIT_E06.md`, E6). The race rule is applied to acceptances only; 128, 291 and 85 race-flagged detections stay in the denominators. |
| 8 | Baseline: 0 false alarms in 96 runs; one earlgrey rejection | CONFIRMED WITH QUALIFICATION | The rule can return `false_alarm` in 23 of the 96 runs and in no PATTGEN run. The rejection of `blink-004` is discarded by definition and is unexplained. |
| 9 | Port and real classes agree in 6934 of 6934 distinct evaluations | CONFIRMED WITH QUALIFICATION | 300 of 300 reproduced. 5104 evaluations are informative; 1830 are acceptances with nothing compared, 855 of them time-out and out-of-order traces. |
| 10 | Planted controls labelled correctly | CONFIRMED | 528 of 528, in the regions E05 and E06 measured. |
| 11 | 55 of 55 re-derivable sampled labels re-derived (same author) | CONFIRMED as stated (*stored*, not re-executed) | Superseded by Section 2. Its sample excluded the earlgrey campaigns. |
| 12 | 9.3 to 94 labelled runs per second; 84 bytes per run; projections | CONFIRMED WITH QUALIFICATION | 1.1 to 18.6 distinct evaluations per second. 84 bytes includes the packed distinct traces. Expanded form measured at 7.7 to 9.9 kB per run, not 15 kB. A projection in runs is a projection of repetitions. |

### 10.3 Sentences a paper can carry today, each with its denominator

1. "1848 compiled first-order source and netlist mutants of OpenTitan PWM and PATTGEN (two pinned
   versions each) were simulated in 24 configurations per IP version; 1194 of the 1826 generated
   ones changed a sampled trace, with 639 distinct behaviours." Denominators: mutants.
2. "On PWM master, of 3544 runs in which a mutant violates the documentation oracle while the
   unmodified RTL is clean and accepted, the real scoreboard rejects 2656 (0.75), accepts 731
   without any later comparison (0.21) and accepts 157 with a later comparison (0.044; 0.049 per
   distinct behaviour); in most of the latter the item that carries the violation is not compared."
   Scope: reduced replay environment, one channel, `CLK_DIV` and `DC_RESN` at most 3, 24
   configurations.
3. "On PWM `earlgrey_1.0.0`, 560 of 2713 such runs are rejected (0.21) and 2153 are accepted
   (0.79), 1924 of them without any comparison after the violation."
4. "On PATTGEN, of 3421 activated mutant runs (master; 3421 earlgrey), 1436 (1489) end without the
   done interrupt, which the bench would fail by time-out; of the 1225 (1213) remaining
   specification-violating runs whose sequence the bench can produce, the scoreboard rejects 872
   (847) and accepts 353 (366) with the pattern compared." Both numbers in one sentence.
5. "The checker ports and the real classes return the same verdict on 6934 distinct traces, 5104 of
   which exercise a comparison or a rejection."
6. "Labels of a stratified random sample of 144 runs were re-derived by an independent agent with a
   different simulator and front end: 129 of 129 runs with a stored trace agree; 15 runs excluded
   for `x` values have no hardware-meaningful label."

Not justified today: "an escape rate of 0.29 (0.30) for the PATTGEN scoreboard" without the
denominator of sentence 4; any rate quoted as "per mutant" without the distinct-behaviour count;
"0 false alarms in 96 runs" (23); "the scoreboard compared and passed the violation" for the label
`escape`; a comparison of any pilot rate with 41 of 68; "44 352 labelled runs" as a measure of
evidence; any projection of corpus size in bytes as a measure of content; any statement for the
dvsim bench, for SPI Host or CSRNG, or of novelty.

## 11. Required corrections before the 10^5-run stage

| # | Correction | Reason |
|---|---|---|
| R1 | Isolate every run: one simulator process per (mutant, configuration), or re-initialise all state between runs; then re-run the pilot and report the labels that change. Add an order-reversal control to the pipeline. | Section 2.5: labels that depend on the order of the configurations. |
| R2 | Replace `excluded:timeout` and `excluded:scn_oob` for mutant-caused cases by a label of their own ("bench time-out", "sequence not producible because of the mutant") and report every rate under at least D0, D1, D2 and D3 of Section 3.3, in the same table. | Section 2.4 row 7; Section 3. |
| R3 | Apply the race rule symmetrically (to `detected` as to accepted runs) or report both. | Section 2.4 row 6. |
| R4 | Compute and report signatures: distinct behaviours per campaign, every mutant-level and run-level rate per distinct behaviour and per distinct trace beside the raw one. | Section 4.3. |
| R5 | Store the item positions and per-item decisions of the real classes (from their messages, not from the port) and the disposition of the covering item; split `escape` into "covering item compared and matched" and "covering item ignored, later item compared". | Section 2.4 rows 2 and 3; Section 7.1 defect 4. |
| R6 | State the false-alarm result with the number of baselines in which the rule can fire; compute the earlgrey silent layer under the calibrated set; examine `blink-004`. | Section 5.2. |
| R7 | Manifest: one commit that contains `tools/scale/`, or the sha256 of every pipeline file; hashes of wrapper and testbench in every campaign; hash of the translated and of each mutated netlist for G-YOS; gzip written with a fixed time so that file hashes regenerate. | Section 7.1. |
| R8 | Intervals: resample mutants and configurations together, or state that the interval is conditional on the configuration sample; cluster on distinct behaviours. Raise the configuration count before the mutant count. | Section 3.4. |
| R9 | Report start-up deviations (first violation before the enable event) as a stratum of their own. | Section 4.4 item 5. |
| R10 | Correct `docs/SCALE_PLAN.md` Section 1 ("direct counterpart") and the row alignment of `docs/RESULTS_SCALE_PILOT.md` Section 3.8 as Section 9 states; in place, recorded as corrections. | Section 9. |
| R11 | Restate the projections in distinct evaluations and distinct behaviours; replace the 15 kB expanded-size figure by the measured one. | Section 8. |
| R12 | Extend the independent re-derivation to the Yosys earlgrey campaigns when they exist, and keep it by a different author. | Section 1 item 4. |

Not established by this audit: the correctness of the oracles (revision 2 of the PWM oracle has no
recorded audit; a change of an oracle changes labels); the behaviour of any label in the dvsim
bench; the number of labels affected by R1 beyond the mutants tested in Section 2.5.
