# uvm-escape research record

This preserves the original README and its numbered sections. Status dates and
references to the old README describe the record at the time of writing. For
current evidence consult the individual result and audit files. Run `make demo`
for the tutorial replay; see [the full bench plan](docs/FULL_BENCH.md) for the
unvalidated directed sequence and [the review brief](docs/HUMAN_REVIEW.md).

**Active formal conformance checking of UVM scoreboards and monitors.**

A passing regression shows that a design agrees with its testbench. It does not show that the
testbench checks the specification. `uvm-escape` treats a production UVM checker (monitor plus
scoreboard) as the artifact under verification, compares its accept/reject decisions against an
independently formalised specification, and uses bounded model checking to search for traces on
which the two disagree.

Status as of 2026-11-24: research code. Four OpenTitan IPs (PWM, PATTGEN, SPI Host, CSRNG), each
at two pinned commits, have a documentation-only oracle, checker ports, a replay engine on the
real UVM classes and an RTL harness; every one of these twelve components has an independent
audit of its first revision (Section 4.1). Nine conformance results are recorded (E01 to E09);
E04 to E08 are at revision 2 after one adversarial audit each, and E09 (per-requirement
soundness matrix) is at revision 3 after two. No revision that follows an audit has itself been
examined. Two further lines of work have an audit: the extraction study with its synthesizable
back end (E10; no formal use established) and the pilot of a tool-labelled mutant corpus (scale
pilot; its revision after the second audit is unaudited; the 10^5-record stage not run).
Every statement about checker behaviour holds in a reduced replay environment and none is
reproduced in the full OpenTitan dvsim bench. No closure, no completeness of any class list and no first-of-kind claim
is made (Sections 4.6 and 8.4). The benchmark has failed three independent audits and no agent
has been evaluated on it (Section 10). The repository is private (Section 16). Section 4 gives
the full status.

The name, its alternatives and the collision check are recorded in
[docs/NAMING.md](docs/NAMING.md).

## Contents

1. [The problem](#1-the-problem)
2. [The idea](#2-the-idea)
3. [Targets](#3-targets)
4. [Status](#4-status)
5. [Quickstart](#5-quickstart)
6. [Repository map](#6-repository-map)
7. [Where to start reading](#7-where-to-start-reading)
8. [Prior art and positioning](#8-prior-art-and-positioning)
9. [Threats to validity](#9-threats-to-validity)
10. [Benchmark](#10-benchmark)
11. [Paper](#11-paper)
12. [For coding agents](#12-for-coding-agents)
13. [Contributing](#13-contributing)
14. [Licence and attribution](#14-licence-and-attribution)
15. [How to cite](#15-how-to-cite)
16. [Public record](#16-public-record)

## 1. The problem

1. A UVM regression passes when the scoreboard raises no error. That establishes agreement
   between the design and *what the scoreboard checks*, on *the traces the regression generates*.
2. A scoreboard is hand-written software. It can skip cases, filter items, or compute its
   expected value from the same source as the observed value; each of these lets
   specification-violating behaviour pass silently (a *scoreboard escape*).
3. Coverage metrics measure what the stimulus reached. They do not measure what the checker
   would have rejected.

## 2. The idea

The checker is ported, faithfully and with its defects intact, to synthesizable SystemVerilog.
A second model, the *spec oracle*, is written from the design documentation only. Both observe
the same free inputs in one product machine, and a bounded model checker (SymbiYosys, Yosys,
Z3 and other SMT solvers) searches for a trace on which they disagree:

```
            free inputs: static config, cntr_en rise time, start_cntr, pwm pin (per cycle)
                 │
     ┌───────────┴────────────┐
 spec oracle (docs only)   checker model (faithful port of monitor+scoreboard)
     │ spec_viol               │ chk_err
     └──────────┬──────────────┘
      unsound: spec_viol ∧ ¬chk_err    incomplete: chk_err ∧ ¬spec_viol
```

| Query | Meaning | Name of a witness |
|---|---|---|
| `spec_viol ∧ ¬chk_err` | The checker accepts a spec-violating trace: the checker is **unsound**. | Scoreboard escape |
| `chk_err ∧ ¬spec_viol` | The checker rejects a spec-legal trace: the checker is **incomplete**. | False alarm |

Terminology. "Unsound" and "incomplete" follow the usage of test-oracle assessment. Runtime
verification uses the two words the other way round, and CompMon (Section 8.1) calls the missed
violation an incompleteness bug and the false alarm an inconsistency bug
(`docs/NOVELTY_SEARCH.md`, Section 4.3).

Every oracle has two verdict layers. `spec_viol` is raised only when the pins contradict the
documentation under every admissible reading; `silent_viol` is raised on a deviation from a
default adopted where the documentation is silent (`spec*/silent_defaults.md`). A deviation in
the silent layer is never reported as a violation. A false alarm must be clean in both layers.

Product machines:

| Target | Top module | Pins driven by | Location | Use |
|---|---|---|---|---|
| PWM | `conf_top` | Solver (free), scenario v1 | `harness/formal/` | Frozen v1 models; retained for reference. |
| PWM | `conf_top2` | Solver (free), scenario v2 | `harness/formal/` | Unsound and incomplete queries over all pin behaviours. |
| PWM | `conf_rtl` | The unmodified master `pwm_core`, translated by sv2v | `harness/formal/` | Incomplete query restricted to behaviour of the real design. |
| PATTGEN | `pg_conf_free`, `pg_conf_rtl` | Solver; unmodified RTL of either version (sv2v) | `harness/formal_pattgen/` | E06. |
| SPI Host | `sp_conf_free`, `sp_conf_rtl` | Solver; unmodified RTL of either version (sv2v) with a device model | `harness/formal_spi_host/` | E07. |
| CSRNG | `cs_conf_free` | Solver. No CSRNG RTL is in any formal machine. | `harness/formal_csrng/` | E08. |
| PATTGEN, PWM | `pg_matrix`, `pg_grid`, `pwm_matrix` | Solver | `harness/formal_matrix/` | E09, per-requirement soundness matrix (PATTGEN: unrestricted space and the grid of 8 nodes; PWM: unregistered prototype). |

A counterexample from the formal tool is a candidate, not a result. It becomes a result after
each link of the fidelity chain has been established:

| # | Link | Established by | State on 2026-11-24 |
|---|---|---|---|
| 1 | The spec oracle is derived from documentation only. | Author access control ([AGENTS.md](AGENTS.md), Section 3.3); the `INDEPENDENCE_LOG.md` of each oracle. | Four oracles; each audited at revision 1 ("fit with listed corrections"); each revision 2 unaudited. |
| 2 | The spec oracle agrees with the unmodified RTL of the version, or each disagreement is triaged. | E01 (PWM master); E05, Section 3.1 (PWM earlgrey); E06, E07, E08, Experiment A of each. | PWM master (E01, not audited). PWM earlgrey (E05: 300 configurations per write order; deviations D1 to D3; six residual heartbeat configurations not triaged one by one), PATTGEN, CSRNG: done, examined by the audit of the experiment. SPI Host: done (E07; 1200 configurations of the slice, calibration confirmed by `docs/AUDIT_E07.md`, Section 10, S1). |
| 3 | The checker model agrees with the real, unmodified UVM classes. | `checker_models/*/xcheck/`, `FIDELITY.md`, `AUDIT_01.md` of each port. | Four ports audited: "fit with listed corrections"; corrections committed; no re-audit recorded. |
| 4 | Each counterexample is replayed through the real UVM classes and through the oracle. | The four replay engines; the witness validators of each formal directory. | Applied to every witness counted in E03 to E08, and to the witnesses of E09 by its validators (an independent audit re-replayed 32 escape witnesses and 52 vacuity witnesses of E09). Race-dependent witnesses are not counted. |
| 5 | Each escape is realised: an RTL mutant produces the trace and passes the real checker. | Mutants under `rtl_harness/mutants/` and `rtl_harness/<target>/mutants/`. | PWM 19, PATTGEN 24, SPI Host 27, CSRNG 19 mutant directories. The audits label part of the PWM mutants contrived (E05, Section 3.7.2). |

Terms are defined in [docs/GLOSSARY.md](docs/GLOSSARY.md). The original plan is
[docs/RESEARCH_PLAN.md](docs/RESEARCH_PLAN.md).

## 3. Targets

| Priority | Platform | Role | Status |
|---|---|---|---|
| 1 | OpenTitan PWM, two pinned versions | First IP | E01 to E05 recorded and audited (Section 4.2) |
| 2 | OpenTitan PATTGEN, two pinned versions | Second IP | E06 recorded and audited |
| 3 | OpenTitan SPI Host, two pinned versions | Third IP | Components delivered and audited; E07 recorded and audited (revision 2 not re-audited) |
| 4 | OpenTitan CSRNG, two pinned versions (control conformance; generated data abstracted to tags) | Fourth IP | E08 recorded and audited |
| 5 | [FeSens openTPU](https://github.com/FeSens/openTPU) | Secondary accelerator case study (`docs/TARGET_SURVEY.md`, Section 5.5) | Not started (survey only) |

The four OpenTitan IPs are the four studied by arXiv:2611.26588 (Section 8.2). The pinned
versions are the same for every IP:

| Version | Commit | Remark |
|---|---|---|
| `earlgrey_1.0.0` | `lowRISC/opentitan@5f6c2406` | On the `earlgrey_1.0.0` release *branch*; no tag of that name exists. Checked once against the network on 2026-11-23; the evidence is not stored in the repository (`docs/SELF_REVIEW_02.md`, Section 5, row 1). |
| `master` | `lowRISC/opentitan@d19cc6e4` (2026-11-23) | The PWM scoreboard was rewritten between the two; the dates December 2024 to January 2025 are *secondhand* (`upstream/CHECKLIST.md`, Section 2), not reproduced here. |

Exact provenance: `artifacts/opentitan_pwm/PROVENANCE.txt`,
`artifacts/opentitan_pattgen/PROVENANCE.txt`, `artifacts/opentitan_spi_host/PROVENANCE.txt`,
`artifacts/opentitan_csrng/PROVENANCE.txt`. Correction of 2026-11-24: six vendored PWM master
files were unrendered templates with placeholder-only differences and were replaced by the ipgen
output (`artifacts/opentitan_pwm/PROVENANCE.txt`, "Correction").

Scenario of each target (the slice inside which every statement holds):

| Target | Scenario | Defined in |
|---|---|---|
| PWM | One channel, static configuration, one rise of `CNTR_EN` and of `PWM_EN`; v2: free `PWM_EN` time and free scoreboard lead. | `harness/INTERFACE.md` |
| PATTGEN | Channel 0, one pattern that is the first after reset, no error injection. | `harness/pattgen/INTERFACE.md` |
| SPI Host | v1: Standard mode, one chip-select, one or two single-segment commands, `CSAAT` = 0. | `harness/spi_host/SCENARIO.md`, `INTERFACE.md` |
| CSRNG | v1: one hardware application interface, CSRNG enabled throughout, control conformance; the 128-bit generated word is replaced by a 3-bit block-index tag in every formal model; the replay runs the real scoreboard with the real AES reference model. | `harness/csrng/SCENARIO.md`, `INTERFACE.md` |

## 4. Status

Date of this section: 2026-11-24, second refresh of that date. Sources: the results documents,
their audits, `git log` up to commit `e616213`, and `docs/SELF_REVIEW_02.md`. The first refresh
of 2026-11-24 (commit `415358b`) covered `git log` up to `b57fa12`; the 28 commits after it are
reflected here. Statements of the first refresh that those commits made stale are corrected in
place and the correction is named where it occurs.

### 4.1 Components

| Component | PWM | PATTGEN | SPI Host | CSRNG |
|---|---|---|---|---|
| Vendored artifacts, two versions | `artifacts/opentitan_pwm/` | `artifacts/opentitan_pattgen/` | `artifacts/opentitan_spi_host/` | `artifacts/opentitan_csrng/` |
| Oracle (documentation only, two verdict layers), revision 2 | `spec/` | `spec_pattgen/` | `spec_spi_host/` | `spec_csrng/` |
| Audit of the oracle | `spec/AUDIT_01.md` | `spec_pattgen/AUDIT_01.md` | `spec_spi_host/AUDIT_01.md` | `spec_csrng/AUDIT_01.md` |
| Checker ports (SystemVerilog and Python, both versions) | `checker_models/` | `checker_models/pattgen/` | `checker_models/spi_host/` | `checker_models/csrng/` |
| Audit of the ports | `checker_models/AUDIT_01.md` | `checker_models/pattgen/AUDIT_01.md` | `checker_models/spi_host/AUDIT_01.md` | `checker_models/csrng/AUDIT_01.md` |
| Replay engine on the real UVM classes | `harness/replay/` | `harness/replay_pattgen/` | `harness/replay_spi_host/` | `harness/replay_csrng/` |
| Audit of the replay engine | `harness/replay/AUDIT_01.md` | `harness/replay_pattgen/AUDIT_01.md` | `harness/replay_spi_host/AUDIT_01.md` | `harness/replay_csrng/AUDIT_01.md` |
| Patches to the original classes for Verilator | none | one three-line monitor patch | recorded in `harness/replay_spi_host/patches/` | four patches (`harness/replay_csrng/README.md`, Section 3) |
| RTL harness | `rtl_harness/` (`pwm_core` without `pwm_reg_top`) | `rtl_harness/pattgen/` | `rtl_harness/spi_host/` (full top with the real register block) | `rtl_harness/csrng/` (full top) |
| Formal runner | `harness/formal/run_conf.sh` | `harness/formal_pattgen/run_pg.py` | `harness/formal_spi_host/run_sp.py` | `harness/formal_csrng/run_cs.py` |

Standing of the twelve audited components, which is the same in every column:

1. Every audit of an oracle examined revision 1 and returned "fit with listed corrections".
   Revision 2 of each oracle applies the corrections. No independent audit of any revision 2 is
   recorded.
2. Every audit of a checker port and of a replay engine returned "fit with listed corrections"
   (for PWM, the replay audit is the audit of E02 and returned CONFIRMED WITH QUALIFICATION).
   The corrections are committed (`39f946a`, `10e0894`, `c24acc9`, `0a87e6c`, `f4bd658`,
   `1980f3d`). No re-audit after the corrections is recorded.
3. "Fit with listed corrections" is a statement about sampled agreement between a port and the
   real classes inside the scenario of Section 3. It is not a proof of equivalence.

Other components:

| Component | Location | Status | Evidence |
|---|---|---|---|
| Reproducible setup | `scripts/setup.sh`, `make setup` | Done for the PWM RTL flow | [SELF_REVIEW_01](docs/SELF_REVIEW_01.md), U3. Not covered: `third_party/uvm/`, `third_party/regtool-venv/` and the sources fetched by `rtl_harness/*/fetch_*.sh` and `harness/replay_*/fetch_base.sh`. |
| Trace formats | `tools/trace.py`, `tools/pattgen_trace.py`, `tools/spi_host_trace.py`, `tools/csrng_trace.py` | Done | The `INTERFACE.md` of each target. |
| Container image `tapeout-toolchain:20261123` | `docker/` | Delivered, validated | `docker/VALIDATION.md`. `linux/arm64` only; 1.10 GB of unpacked layers, 1.49 GB in the image store (`docs/SELF_REVIEW_02.md`, Section 6, row 11); no sv2v in the image (`harness/formal/run_conf.sh`, header). |
| Upstream report on the E02 false alarm | `upstream/` | Filed; follow-up comment 1 and a correcting comment 2 posted | Section 16; `upstream/FILED.md`. |
| Benchmark | `bench/` | Three independent audits, each not fit; PWM families F1 and F3 and family F4 suspended; remaining families corrected and not re-audited; no agent evaluated | Section 10. |
| Paper | `paper/` | Full version and conference-length version, revised after `paper/AUDIT_03.md` (commit `23dd62b`); that revision has no independent check; not submission-ready; not submitted | Section 11. |
| Novelty search record, revision 2, with audit | `docs/NOVELTY_SEARCH.md`, `docs/AUDIT_NOVELTY_SEARCH.md` | Delivered; revision 1 audited ("accurate with listed corrections"); revision 2 unaudited | Section 8. |
| Patent-literature search record, revision 2, with audit | `docs/PATENT_SEARCH.md`, `docs/AUDIT_PATENT_SEARCH.md` | Delivered; revision 1 audited ("accurate with listed corrections"). Not legal advice; United States full text only; legal status of no document obtained. | The two files, Section 1 of each. |
| Repository-wide fact check | `docs/SELF_REVIEW_02.md`, `docs/FACT_CHECK_LEDGER.md` | Delivered on 2026-11-24: 712 claims checked; 493 verified, 46 wrong, 52 overstated, 40 unverified, 81 stale. The numeric content of every recomputed result table reproduces from the stored data. | Corrections for the top-level documents were applied in the first refresh of 2026-11-24. The correction of the public comment is posted (Section 16, row 5a). Not checked in this refresh: which of the remaining items of `docs/SELF_REVIEW_02.md`, Section 9, in result documents, `paper/` and `bench/` are closed. |
| Patent preparation package | `docs/patent/` | First edition, committed in `95ce25a`; not audited. Not legal advice. The disclosure timeline carries the public act of 2026-11-24T13:03:06Z as act 5. | `docs/patent/README.md`. |
| Path scrub for a later release | `tools/scrub_paths.py`, `docs/SCRUB_PENDING.md` | Applied to the files not under concurrent work on 2026-11-24 | `docs/SCRUB_PENDING.md`. |

### 4.2 Results

Each result is stated at the standing its audit gives it. The ceiling for every statement is
the section "claims a paper may make" of the audit named in the last column. Every statement
about what a checker accepts or rejects is for the unmodified UVM classes in the reduced replay
environment of the target; none is established in the dvsim bench.

| Id | Target | Result | Standing | Record |
|---|---|---|---|---|
| E01 | PWM master | Calibration of the oracle against the unmodified master RTL: 800 runs, 142 disagreements, all attributed to five documented ambiguities; no RTL defect indicated. The stored runs predate oracle revision 2; the attribution counts have no stored output (`docs/SELF_REVIEW_02.md`, Section 5, row 5). | Recorded; not audited | `docs/RESULTS_E01.md` |
| E02 | PWM master | False alarm of the master scoreboard on a late `PWM_EN`: the unmodified `pwm_scoreboard` and `pwm_monitor` classes raise `uvm_fatal` "did not MATCH" on traces of the unmodified `pwm_core` that the oracle judges legal in both layers (217 of 990 runs; 108 of 396 at the realistic scoreboard lead of 3 to 4 core cycles), which is confirmed on the unmodified classes in a reduced replay environment only, occurs only under the trigger condition `G >= 5P + 3 + skew` with an observable pulse, is nearly unreachable by the existing regression (pulse period 2 only, about 5e-5 per seed, an estimate from source reading), and has not been reproduced in the full dvsim bench. The audit examined the first dataset of 640 runs with 99 false alarms; the 990-run figures come from a later run that the audit did not examine (`paper/AUDIT_01.md`, Section 4.1). | CONFIRMED WITH QUALIFICATION | `docs/RESULTS_E02.md`; `harness/replay/AUDIT_01.md`, Section 6 |
| E03 | PWM master | Bounded model checking with the unmodified RTL in the loop (`conf_rtl`, plain mode, pulse period 2, depth 40) reaches the E02 class by a query that names no class-specific condition: `c_reject` at step 22, `c_reject_clean` at step 28; each witness passes four independent checks, including replay on the real classes. The class was known from E02 before the search, and it is the E02 false alarm with its qualification (confirmed on the unmodified classes in a reduced environment; trigger condition `G >= 5P + 3 + skew`; nearly unreachable by the regression; not reproduced in the full dvsim bench). | Recorded; not audited (`docs/SELF_REVIEW_02.md`, Section 2, row 1); numbers supported by `paper/AUDIT_01.md` | `docs/RESULTS_E03.md` |
| E04 | PWM master, incomplete direction | Five distinct triggers on which the unmodified master scoreboard and monitor, with a scoreboard lead of 3 to 4 core cycles and the bench start-up, raise `uvm_fatal` on the output of the unmodified RTL (C1 to C4 permitted by the documentation; S1 undefined by it). Two root causes account for C1 to C3; C4 is an initialisation defect conditional on a start-up reading. Bounded statements G1 to G5 hold for the port composed with the RTL under listed assumptions; G4 and G5 cover a `CNTR_EN`-to-`PWM_EN` gap of at most 5 core cycles. The suggested one-line change removes C1 and none of the others. | Revision 2; classes confirmed, four with qualification; "closure" refuted as worded | `docs/RESULTS_E04.md`, Sections 7 and 8; `docs/AUDIT_E04.md`, Section 6 |
| E05 | PWM, unsound direction | Calibration against the earlgrey RTL (deviations D2 and D3 of the earlgrey RTL from its documentation; D1 is prior art). Earlgrey checker: seven mechanisms in nine trigger regions by which documentation-violating pin behaviour is accepted (three stated by arXiv:2611.26588, four additional). Master checker: one class confirmed (M-FULLCYCLE), five confirmed with qualification, one refuted (M-SUBBEAT). No bounded guarantee exists for the escape direction. | Revision 2; earlgrey 5 confirmed and 4 with qualification; master 1 confirmed, 5 with qualification, 1 refuted | `docs/RESULTS_E05.md`, Section 5; `docs/AUDIT_E05.md`, Section 7 |
| E06 | PATTGEN, both versions | Baseline clean in 280 regression-range and 60 further configurations. Five escape mechanisms (not eight classes), among them a dead pre-divider check and pins read only at the selected `pcl` edge. Two false-alarm regions that upstream marks as unsupported (`TODO(#23219)`); they are not reachable by the regression and are not new defects. Bounded statements G1 to G5 for a corner of the regression range. | Revision 2; 2 confirmed, 7 with qualification, 1 refuted | `docs/RESULTS_E06.md`, Section 3.7; `docs/AUDIT_E06.md`, Section 8 |
| E07 | SPI Host, both versions (scenario v1) | Calibration: in 1200 configurations of the slice the unmodified RTL of both versions shows no oracle violation and the real classes reject none. No false alarm was found; one bounded statement holds for a corner of the slice and nothing bounded is established for the regression-exact sub-slice. Neither scoreboard bounds the lead or the trail time from below: a design that ignores `CSNLEAD` or `CSNTRAIL` is accepted in every configuration in which it violates the documented minimum. The earlgrey scoreboard does not check the idle time; the master scoreboard does. Neither checker reads the level of SCK while `csb` is high, and neither observes `sd_en[0]`. Master's lead comparison is vacuous at the bench time unit (secondhand) and the stability assertions are dead in both versions. The scoreboards capture `STATUS` and compare no field of it. Three entries of the first revision are refuted as escapes (SCK faster than `CLKDIV` and `sd[3:2]` driven are class-R findings; `STATUS.ACTIVE` never set is withdrawn); a late data launch is accepted only on race-dependent traces and is not an escape. The replay executes the scoreboard, the monitor, the interface check and the bound assertions; the pull-ups of `dv/tb.sv` are modelled, and the device agent and the sequences are not executed. | Revision 2; 27 ruled items: 9 confirmed, 15 with qualification, 3 refuted; revision 2 not re-audited | `docs/RESULTS_E07.md`, Section 3; `docs/AUDIT_E07.md`, Section 10 |
| E08 | CSRNG, both versions (control conformance) | The oracle reports no specification violation on the unmodified RTL (932 stored and 212 fresh runs). The monitor counts rising edges of `genbits_valid` inside a window and never reads `genbits_ready`: a transferred word beyond `glen` is accepted in every perturbed trace. A Generate acknowledged while its last word still waits, and with FIPS forcing a word sent with the flag 0 after waiting, are accepted. The scoreboard rejects documented behaviour of the unmodified RTL on streams with an erroneous command (35 and 40 of 66 per version), which the regression sends only with the scoreboard disconnected. Three bounded sentences about oracle and port. The only layers executed are the monitor and scoreboard classes: "bench-silent" is not established for any class, and "no false alarm" is not supported. No formal statement concerns the CSRNG design. | Revision 2; 8 verdicts confirmed, 9 with qualification, 4 refuted | `docs/RESULTS_E08.md`, Section 3.10; `docs/AUDIT_E08.md`, Section 8 |
| E09 | PATTGEN, both versions (per-requirement soundness matrix); PWM master (prototype) | Object: the SystemVerilog ports of the PATTGEN monitor and scoreboard composed with the documentation oracle; one pattern on channel 0; `PREDIV`, `LEN`, `REPS` <= 1; depth 36. For arbitrary violations of a requirement (tier A) no cell is sound: 0 of 13. In the grid of the three one-bit configuration fields (8 nodes; 864 node cells per version, each decided under the registered rule), 24 node cells per version are SOUND, confirmed with qualification: in six of the eight nodes the port reports an error when the pins carry exactly the documentation's default waveform of a configuration that differs from the programmed one in the data word alone, or has `LEN` 0 instead of 1, or `REPS` 0 instead of 1; for admitted readings of a changed data word the same holds in four nodes, and in two without a condition on the pins before the enable. Each of the 24 cells has a vacuity witness rejected by the real classes and a planted defect that opens it. On the real classes in the reduced replay environment, 513 (master) and 500 (earlgrey) traces of these cells were all rejected and 216 legal traces of the six nodes per version were all accepted. The cells of node `N010` (2 per version) and the earlgrey cells of node `N101` (3) are refuted as soundness statements: in `N010` the real classes also reject legal traces (22 of 32), and in earlgrey `N101` the oracle thins the class. Every other non-empty node cell has a free-pin witness accepted by the real classes (master 344, earlgrey 321). The registration of the grid is evidenced by local file time only and entered git in the commit that carries the results. PWM: on the real master classes 100 of 100 traces of the unmodified RTL configured with another phase delay, another duty cycle or `DC_RESN` 0 instead of 1, running 6 to 20 pulse cycles, were rejected, and the same traces cut at 3 pulse cycles were accepted with no item compared; no registration; the formal stage was not re-run by an audit. A breach of L13 (25 stored PWM files overwritten in place) is recorded and repaired in revision 3. NOT RUN: the `LAT0`, `LEN` <= 2 and wider-schedule ablations of the grid; the re-run of the earlgrey main stage by an audit. No SOUND statement holds for the real classes, for the dvsim bench or for a requirement as a whole. | Revision 3 after two audits (revision 1: four cells confirmed with qualification, summary metric refuted; revision 2: verdicts of `docs/AUDIT_E09_02.md`, Section 2); revision 3 has no independent check | `docs/RESULTS_E09.md`; `docs/AUDIT_E09.md`, Section 11.4; `docs/AUDIT_E09_02.md`, Section 11 |
| E11 | simpleadder tutorial testbench (outside OpenTitan; `sabhp143/uvm-testbench-tutorial-simple-adder@c2cc072`) | On the unmodified UVM classes under Verilator: the scoreboard reports a mismatch at `UVM_INFO`, so a DUT wrong on every operation passes (112 of 128 unit cases fail at info, 0 errors). Both monitors reuse one transaction object; with the original DUT no verdict changes, and when results are dropped the aliasing pairs each surviving result with its own prediction, so the drop is not detected even after the severity is raised to `UVM_ERROR` (the fix applied by the only fork of 88 that changed the scoreboard). No end-of-test accounting: a DUT that emits no result passes with 0 comparisons. A bounded QF_LIA model of pairing and accounting (N = 4) gives 7 escape witnesses, each replay-confirmed, and agrees with the real classes in 42 of 42 runs; with an end-of-test check no escape exists in the model. The oracle is not documentation-only. | Revision 2 after `docs/AUDIT_E11.md` (14 corrections, two of them errors); not re-audited | `docs/RESULTS_E11.md`; `docs/SELF_REVIEW_03.md` |
| E11 | simpleadder tutorial testbench (outside OpenTitan; `sabhp143/uvm-testbench-tutorial-simple-adder@c2cc072`) | On the unmodified UVM classes under Verilator: the scoreboard reports a mismatch at `UVM_INFO`, so a DUT wrong on every operation passes (112 of 128 unit cases fail at info, 0 errors). Both monitors reuse one transaction object; with the original DUT no verdict changes, and when results are dropped the aliasing pairs each surviving result with its own prediction, so the drop is not detected even after the severity is raised to `UVM_ERROR` (the fix applied by the only fork of 88 that changed the scoreboard). No end-of-test accounting: a DUT that emits no result passes with 0 comparisons. A bounded QF_LIA model of pairing and accounting (N = 4) gives 7 escape witnesses, each replay-confirmed, and agrees with the real classes in 42 of 42 runs; with an end-of-test check no escape exists in the model. The oracle is not documentation-only. | Revision 1; unaudited | `docs/RESULTS_E11.md`; `docs/SELF_REVIEW_03.md` |
| E12 | Checker mutation of the PWM scoreboards (both versions) on the scale pilot's revision 3 corpus | The real scoreboard and item classes mutated one site at a time (86 earlgrey, 79 master mutants), each replayed on every distinct pilot trace (1,149 and 1,403); controls killed; 43 and 44 survive, of which 26 and 16 scoreboard statements are executed by the corpus. Removing any one duty field from the item comparison changes no verdict on either version (the monitor and scoreboard each derive one count from the other two); master `FIELD-phase` is killed. Of 13 author-chosen heartbeat survivors, 8 are killed (stronger) on six long oracle-clean RTL traces and 2 more (weaker) on faulty long traces: not equivalent, and the corpus has no trace on which they matter; the cause is not established. The design-mutant view (Section 5) is recomputed and supports no claim. | Revision 2 after `docs/AUDIT_E12.md` (16 corrections; revision 1's cause and Section 5 headline withdrawn); not re-audited; the corpus revision is unaudited | `docs/RESULTS_E12.md`; `docs/AUDIT_E12.md`; `results/e12/`; `tools/checker_mut/` |

Further audited work. The two rows below are not conformance results about a checker. Each is
stated at the ceiling of its audit.

| Id | Subject | Statement | Standing | Record |
|---|---|---|---|---|
| E10 | Extraction: a checker model generated from the UVM source (PATTGEN, both versions) | A program translates the statements of the unmodified monitor, scoreboard, item and configuration classes (445 statements for master) and of the generated register model from Verilator's syntax tree into an executable model, and lowers it to a synthesizable single-clock SystemVerilog module with 621 state bits. A hand-written inventory remains: environment binding (507 lines), scheduler (372), stubs of the UVM library (299; they include the item comparison, the analysis FIFO and the register mirror) and a simulation testbench (168). In simulation the generated module agrees with the unmodified classes on every trace on which it raises no flag: 3,111 of 3,600 traces of the authors and 2,523 of 2,728 traces of the audit. A bounded equivalence check against the hand port did not complete beyond three trace lines in one hour. The generated module was used in no formal search: no formal use is established, and the wording "automatically extracted formal model" is not supported. The study's general agreement claim for the executable model was refuted by its own audit (25 of 900 fresh runs differ; cause in the hand-written binding, corrected since). | Stage 1 audited (`docs/AUDIT_E10.md`); the study audited (`docs/AUDIT_EXTRACTION.md`). Revision 2 of the results document is unaudited: of its eight registered stage-2 criteria two pass (S2, S5), one is incomplete (S1) and five are not run (S3, S4, S6, S7, S8) for lack of disk | `docs/EXTRACTION_STUDY.md`; `docs/RESULTS_E10.md`; `docs/AUDIT_E10.md`, Section 9; `docs/AUDIT_EXTRACTION.md`, Section 10 |
| Scale pilot | Tool-labelled mutant corpus, PWM and PATTGEN, both versions; 24 configurations per IP version, one fixed draw | 2426 compiled first-order source and netlist mutants; 1538 changed a sampled trace, with 703 distinct behaviours (835 when counted per generator); 888 changed none and are not shown to be equivalent. An independent agent re-derived the labels of 163 of 163 sampled runs with a stored trace, with a different simulator and front end, among them 64 of 64 escapes. Of the 151 PWM master source-level escapes with a comparison at or after the first violation, 35 are a one-clock delay of the pin at `CLK_DIV >= 1`, the class M-SUBBEAT that `docs/AUDIT_E05.md` refuted as a documentation violation; they are not escapes (37 with the two netlist-mutant runs). Every escape is an instance of a mechanism established before the campaign; the campaign found no mechanism. Every rate depends on its denominator and is stated with it. Every earlgrey PWM figure is for configurations with a non-zero `PHASE_DELAY`, which the earlgrey sequences do not write. | Revision 2 audited (`docs/AUDIT_SCALE_PILOT_02.md`: fit after 13 listed corrections). Revision 3 (commit `e616213`, which landed during this refresh) applies those corrections by re-labelling the stored traces and is unaudited; no number of revision 3 is carried here. The 10^5-record stage has not been run | `docs/SCALE_PLAN.md`; `docs/RESULTS_SCALE_PILOT.md`; `docs/AUDIT_SCALE_PILOT.md`; `docs/AUDIT_SCALE_PILOT_02.md`, Section 11 |

### 4.3 In progress and open

State on 2026-11-24, second refresh. The first refresh listed E07, E09, the extraction study and
the scale campaign here without a results document or an audit; each now has both and is stated
in Section 4.2. Ownership of the files: [AGENTS.md](AGENTS.md), Section 7.

| Work | Location | State |
|---|---|---|
| Scale campaign | `tools/scale/`, `docs/SCALE_PLAN.md`, `docs/RESULTS_SCALE_PILOT.md`, `results/scale_pilot/` | Revision 3 committed in `e616213` on 2026-11-24 at 17:02 -0500 and unaudited; the session was closed before all work items were done (`docs/RESULTS_SCALE_PILOT.md`, header and Section 2). The batch driver is untested. The 10^5-record stage is neither pre-registered nor started; it requires a registration committed and pushed before the first run (L17). |
| E09: open runs | `docs/RESULTS_E09.md`, Section 5 | NOT RUN: the `LAT0`, `LEN` <= 2 and wider-schedule ablations of the grid; a re-run of the earlgrey main stage by an audit; a registered PWM grid. Each requires a registration committed and pushed before the first run ([AGENTS.md](AGENTS.md), Section 3.5, L17). Revision 3 has no independent check. |
| E10: stage 2 | `docs/RESULTS_E10.md`, Sections 8 and 9 | Incomplete: S1 undecided for one variant; S3, S4, S6, S7 (the equivalence check on the phase-level model) and S8 (an escape cover on the generated model) NOT RUN for lack of disk. Revision 2 unaudited. |
| E07: open items | `docs/RESULTS_E07.md`, Section 5 | Revision 2 not re-audited; bounded statements beyond one corner, `CSAAT` = 1 and more than two commands not established. |
| Benchmark | `bench/` | Fifth edition. Suspended: F1 and F3 on PWM, F4. Open: the decisions of the PWM oracle owner requested in `bench/STATUS.md`, Section 4; a fourth independent audit; two tests written and not executed (container kill during grading; `systemc_*` payloads in layer B). |
| Paper | `paper/` | The revision after `paper/AUDIT_03.md` has no independent check. |
| Requested oracle corrections | `docs/RESULTS_E04.md`, Section 3.9, item 5 (S-03); `docs/RESULTS_E07.md`, Section 3.9; `docs/RESULTS_E09.md`, Section 9; `docs/AUDIT_E09_02.md`, Section 10, item 4; `bench/STATUS.md`, Section 4 | Not decided. Each is applied only by the oracle author ([AGENTS.md](AGENTS.md), Section 3.3, rule 3). |
| Open question: rejections of unmodified earlgrey PWM RTL in blink mode with non-zero `PHASE_DELAY` | `docs/AUDIT_SCALE_PILOT_02.md`, Section 8; [MEMORY.md](MEMORY.md), Q38 | Hypothesis; false-alarm candidates only; not a result. |
| Corrections of the fact check outside the top-level documents | `docs/SELF_REVIEW_02.md`, Section 9 | Not checked item by item in this refresh. |
| Correction of the public follow-up comment | `upstream/COMMENT_02_FILED.md`; `upstream/FILED.md` | Closed. The first refresh stated "Open; awaits the owner's decision"; the correcting comment was posted on the owner's instruction at 2026-11-24T13:03:06Z (Section 16, row 5a). |
| Argument handling of `scripts/setup.sh` | `docs/SELF_REVIEW_02.md`, Section 1.5 | Open: any invocation, including `--help`, runs the full setup. |
| Product options | `docs/PRODUCT_OPTIONS.md` | Analysis committed in `1a68923`; not audited; not a result. |
| E11 and self-review 03 | `docs/RESULTS_E11.md`, `docs/SELF_REVIEW_03.md`, `harness/replay_simpleadder/`, `harness/formal_simpleadder/`, `results/e11/` | Added on 2026-12-20 on branch `e11-simpleadder`; audited (`docs/AUDIT_E11.md`), revision 2 applies K1 to K14; not re-audited. Open: a re-audit of revision 2; the Sigasi fork run itself; a second simulator for the same-time-step race; the OpenTitan test of self-review 03, item 1; the proposed verdict and port-checklist changes (items 2 and 3), which touch closed directories. |
| E11 and self-review 03 | `docs/RESULTS_E11.md`, `docs/SELF_REVIEW_03.md`, `harness/replay_simpleadder/`, `harness/formal_simpleadder/`, `results/e11/` | Added on 2026-12-20 on branch `e11-simpleadder`; unaudited. Open: an independent audit; the OpenTitan test of self-review 03, item 1; the proposed verdict and port-checklist changes (items 2 and 3), which touch closed directories. |
| E12 | `docs/RESULTS_E12.md`, `docs/AUDIT_E12.md`, `tools/checker_mut/`, `results/e12/` | Added on 2026-12-20 on branch `checker-mutation`; audited; revision 2 applies the audit; not re-audited. Open: a re-audit; the cause of survival on the corpus; three unclassified heartbeat survivors; the 202 accepted earlgrey faulty traces (candidates, no oracle check); PATTGEN, SPI Host, CSRNG. |

### 4.4 Not started

1. FeSens openTPU (survey only).
2. Evaluation of any agent, and any human baseline, on the benchmark.
3. A run of any finding in the full OpenTitan dvsim bench; it requires a commercial simulator.
4. A mutation-qualification baseline (MCY) on the same scoreboards.
5. An independent audit of revision 2 of any oracle; a re-run of E01 on oracle revision 2.
6. The 10^5-record stage of the scale campaign and its stage 3.
7. An independent examination of any revision written after an audit (E04 to E10, the scale
   pilot, the benchmark, the paper).

### 4.5 Established and not yet established

Established (each in the reduced replay environment and the scenario of Section 3):

1. PWM master. The oracle and the unmodified RTL agree up to five documented ambiguities (E01).
2. PWM master. Five trigger classes of rejection of the unmodified RTL exist, with two root
   causes among C1 to C3 (E02, E04); the first of them (E02) is a false alarm that is confirmed
   on the unmodified classes in a reduced environment under the trigger condition
   `G >= 5P + 3 + skew`, is nearly unreachable by the regression and is not reproduced in the
   full dvsim bench.
3. PWM master. Bounded statements G1 to G5 of E04, as worded in `docs/RESULTS_E04.md`,
   Section 7, for the port composed with the RTL. G1 was reproduced by the audit.
4. PWM. Seven acceptance mechanisms of the earlgrey checker and six classes of the master
   checker, with the per-class verdicts of `docs/AUDIT_E05.md` (E05).
5. PATTGEN. Five acceptance mechanisms, two known false-alarm regions and the bounded
   statements of `docs/RESULTS_E06.md`, Section 3.2.3 (E06).
6. CSRNG. The claims of `docs/AUDIT_E08.md`, Section 8, for the monitor and scoreboard classes
   with four replay patches (E08).
7. Every checker port agrees with the real classes on the sampled sets of its audit.
8. The upstream report on E02 is public, with one follow-up comment and one correcting comment
   (Section 16).
9. SPI Host. The claims S1 to S13 of `docs/AUDIT_E07.md`, Section 10, in scenario v1 (E07).
10. PATTGEN. The sentences of `docs/AUDIT_E09_02.md`, Section 11, with sentences 1 to 6 of
    `docs/AUDIT_E09.md`, Section 11.4: bounded statements about the ports composed with the
    oracle for 24 node cells per version, and replay evidence on the real classes (E09).
11. Extraction. The sentences of `docs/AUDIT_E10.md`, Section 9: a generated synthesizable model
    with a hand-written inventory, and agreement in simulation on unflagged traces (E10).
12. Scale pilot. The sentences of `docs/AUDIT_SCALE_PILOT_02.md`, Section 11, each with its
    denominator.

Not yet established:

1. That any finding occurs in the full OpenTitan bench. No full-bench run exists.
2. That the upstream project regards the E02 behaviour as a defect. No maintainer response is
   recorded (`upstream/FILED.md`).
3. That any list of classes or mechanisms is complete, on any target, in either direction.
4. Any bounded guarantee in the escape direction for PWM (E05, Section 3.9).
5. Any bounded statement at the regression's typical timing in PWM blink or heartbeat mode,
   or over the regression range of PATTGEN.
6. Any regression rate as a measured quantity. Every rate is an estimate from source reading.
7. Any result on SPI Host in the dvsim bench, with `CSAAT` = 1, or with more than two commands;
   any bounded statement beyond one corner of the slice. (The first refresh of 2026-11-24 stated
   "Any audited result on SPI Host (E07 is a draft)"; E07 has been audited since.)
8. Any formal statement about the CSRNG design: no CSRNG RTL is in a formal machine. Any
   property of the CSRNG bench beyond its monitor and scoreboard classes ("bench-silent"); the
   absence of false alarms on CSRNG (`docs/AUDIT_E08.md`, Section 8).
9. Any SOUND statement of the per-requirement matrix for the real classes, for a requirement as
   a whole, or for arbitrary violations (tier A: 0 of 13); the grid ablations; a registered PWM
   matrix. Any formal use of a generated checker model: no formal query deeper than three trace
   lines was decided on it. (The first refresh stated "Any result of the per-requirement matrix
   (E09) or of automatic extraction"; both have results documents and audits since.)
10. An audit of revision 2 of any oracle; E01 on revision 2.
11. Any agent or human result on the benchmark; fitness of any benchmark grader in its present
    state (three audits, each not fit; the corrections are not re-audited).
12. Novelty of any contribution (Section 8.4).
13. Any measured rate at the 10^5-record scale; equivalence of the 888 never-activated mutants of
    the pilot; any corpus figure for SPI Host or CSRNG.
14. Whether the rejections of unmodified earlgrey PWM RTL in blink mode with a non-zero
    `PHASE_DELAY` are false alarms ([MEMORY.md](MEMORY.md), Q38).
15. An independent examination of any revision written after an audit.

### 4.6 Standing limitations

The adversarial audits of E04, E05 and E06 removed the same four kinds of statement from the
first revisions (`paper/main.tex`, subsection "Recurring overstatements found by audit";
`paper/README.md`, Section 6). The audit of E08 removed, in addition, the unqualified property
"bench-silent", the statement that no false alarm exists, and bounded statements beyond
`glen` = 1 (`docs/AUDIT_E08.md`, Section 8). The four kinds are recorded here as limitations of
the method as practised, and as rules ([AGENTS.md](AGENTS.md), Section 3.5).

| # | Overstatement refuted | What holds instead | Source |
|---|---|---|---|
| 1 | "Closure": every class of a direction has been found. | The covers are unreached under assumptions broader than the classes, or the partition is exhaustive by construction; an unreached terminal cover proves nothing about the checker. No list is complete. | `docs/AUDIT_E04.md`, Section 4; `docs/AUDIT_E05.md`, Section 3.2; `docs/AUDIT_E06.md`, Section 3.3 |
| 2 | "Found unguided", "rediscovered without guidance". | The classes were written hypotheses, known from prior art or named in the assignment, and the partitions were written from the same source lines. Only the query is free of a class-specific condition. | `docs/AUDIT_E05.md`, Section 5 (e); `docs/AUDIT_E06.md`, Section 7 |
| 3 | Regression reachability stated as fact; mutant acceptance rates read as regression escape rates. | Every reachability figure is an estimate from reading the sequences; one first-revision rate was wrong by about two orders of magnitude. A mutant rate is a single-scenario acceptance rate. | `docs/RESULTS_E04.md`, Section 3.8; `docs/AUDIT_E06.md`, Section 2.3 |
| 4 | Guarantees broader than the explored space. | A bounded statement is about the port composed with the translated RTL (or, for CSRNG, about oracle and port), in the exact space, depth and assumptions of its row, with its vacuity evidence and planted-defect control. It transfers to the real classes only through sampled port fidelity. | `docs/RESULTS_E04.md`, Section 7; `docs/RESULTS_E06.md`, Section 3.2.3; `docs/RESULTS_E08.md`, Section 3.4 |

The audits committed on 2026-11-24 after the first refresh add the following limitations.

| # | Statement refuted or bounded by an audit | What holds instead | Source |
|---|---|---|---|
| 5 | An unreached escape cover read as soundness of a cell. | A cell is SOUND only if legal traces of the same node are accepted by the real classes and the oracle judges the class a violation. Two cells per version (node `N010`) and three earlgrey cells (node `N101`) of E09 are unreached and are not soundness statements. A SOUND cell is a bounded property of the port composed with the oracle, most often over a finite list of default waveforms; none is a statement about the real classes or about a requirement as a whole. | `docs/AUDIT_E09_02.md`, Sections 5.5, 5.6 and 11 |
| 6 | "Pre-registered" without qualification. | The registration of the E09 grid precedes the runs by local file time only; it entered git in the commit that carries the results; the levels `PQ`, `PD` and the direction sub-cells came from earlier exploratory runs. The PWM matrix has no registration. | `docs/AUDIT_E09_02.md`, Section 3; [AGENTS.md](AGENTS.md), Section 3.5, L17 |
| 7 | "Automatically extracted formal model"; "none written by hand"; agreement beyond the stated traces. | The model is generated for one checker with a hand-written binding, scheduler, library stubs and testbench; it agrees in simulation on unflagged traces; no formal use is established. | `docs/AUDIT_E10.md`, Section 9; `docs/AUDIT_EXTRACTION.md`, Section 10 |
| 8 | An "escape rate" of a scoreboard without its denominator; an escape split read as "legal behaviour compared"; mutant-corpus escapes read as new mechanisms. | Every rate is stated with its denominator; the PWM master count is stated with the refuted one-clock shift class; never-activated mutants are not shown to be equivalent; the corpus found no mechanism. | `docs/AUDIT_SCALE_PILOT_02.md`, Section 11 |
| 9 | Escapes that rest on a class-R reading or on an unexecuted bench layer (SPI Host). | Class-R findings are stated with their class; the layers executed are named per mechanism; a regression sequence checks `STATUS.ACTIVE` directly, by reading. | `docs/AUDIT_E07.md`, Sections 10 and 11 |
| 10 | Counts of zero false accepts over the author's own adversarial submissions, read as grader soundness. | Three editions of the benchmark reported such counts; the two independent audits that followed found 21 of 199 and 62 of 347 false accepts. The counts are not rates of the benchmark. | `bench/STATUS.md`, Sections 6 and 7; `bench/AUDIT_02.md`; `bench/AUDIT_03.md` |

## 5. Quickstart

Every command of Sections 5.3 to 5.7 was run on the reference workstation on 2026-11-24, with
private output names, and exited 0. The machine was running other solver jobs (load average
about 20). Not run on 2026-11-24, and stated where they occur: `make setup` (Section 5.2), the
depth-40 formal job (Section 5.6), the long experiment scripts (Section 5.8) and `make clean`
(Section 5.9). No command that was run failed.

### 5.1 Requirements

| Tool | Version in use | Needed for |
|---|---|---|
| git, bash, make | any recent | setup |
| Python | 3.13 (3.10+ expected to work) | all scripts |
| Verilator | 5.050 (5.0 or later required) | RTL simulation, lint, replay engines |
| Yosys | 0.71 | formal flow |
| SymbiYosys (`sby`) | built from YosysHQ/sby HEAD | formal flow |
| Z3 | 4.16.0 | formal flow on the host |
| sv2v | 0.0.13 | product machines with RTL in the loop |
| Docker | optional | pinned toolchain image with yices, bitwuzla and boolector, [docker/README.md](docker/README.md) |

Developed on macOS (arm64). Sections 5.2 to 5.4 need git, Python, make and Verilator only. The
replay engines need `third_party/uvm/` and `third_party/regtool-venv/`, and the three newer
targets need sources fetched by `rtl_harness/<target>/fetch_*.sh` and
`harness/replay_<target>/fetch_base.sh`; `scripts/setup.sh` creates none of these. A clean clone
cannot yet rebuild a replay engine.

### 5.2 Set up

```sh
make setup            # equivalent: bash scripts/setup.sh
```

Sparse, blob-filtered clone of `lowRISC/opentitan` at the pinned master commit into
`third_party/opentitan`, fetch of the pinned `earlgrey_1.0.0` commit, creation of `.venv`,
rendering of the PWM template into `build/ipgen/pwm`, and a record of tool versions in
`build/TOOL_VERSIONS.txt`. Verified in an empty directory (`docs/SELF_REVIEW_01.md`, U3). It
re-renders `build/ipgen/pwm` in place and is not run while other jobs read that directory; for
that reason it was not run on 2026-11-24. `scripts/setup.sh` takes no arguments and ignores any
it is given: `bash scripts/setup.sh --help` runs the full setup (`docs/SELF_REVIEW_02.md`,
Section 1.5).

### 5.3 Simulate the real RTL and print a trace

```sh
make help
make rtl-trace                                   # PWM master, PWM_EN written after the counter starts
make rtl-trace VARIANT=eg EN_WR_AT=5 CFG="dc_resn=2 dc_a=0x4000 phase_delay=0x4000"
.venv/bin/python rtl_harness/run_rtl.py --out build/examples/master_trace.txt \
    --variant master --n-cycles 120 --cntr-en-at 8 --en-wr-at 12 dc_resn=3 dc_a=0x8000
```

`make rtl-trace` accepts `OUT=<path>`; use a private path when other jobs run. Output of the
first and of the last command (one character per core-clock cycle; the two traces are identical):

```
cntr_en 000000001111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111
start   000000001000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000
pwm     000000000000011111000000001111111100000000111111110000000011111111000000001111111100000000111111110000000011111111000000
en      000000000000111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111
```

The flags of `run_rtl.py` are tabulated in [AGENTS.md](AGENTS.md), Section 5. The other three
targets:

```sh
.venv/bin/python rtl_harness/pattgen/run_rtl.py --out build/pattgen_examples/h1.txt \
    --clr-lag 3 --dis-lag 5 prediv=0 len=3 reps=1 data=0xA
.venv/bin/python rtl_harness/spi_host/run_rtl.py --out build/spi_host_scratch/t.txt --variant master \
    cpol=1 cpha=1 clkdiv=1 csnlead=2 dir1=3 n_cmd=2 tx2_at=30
.venv/bin/python rtl_harness/csrng/run_rtl.py --variant master --scenario ins_gen1_gen2_uni \
    --out build/csrng_scratch_t.txt
```

Each accepts `--variant eg` and a mutant name. Each uses a cached Verilator binary under
`build/`; the first invocation of a variant builds it.

### 5.4 Lint the PWM harness

```sh
make lint             # verilator --lint-only -Wall on rtl_harness/, master RTL
make lint VARIANT=eg
```

Four known warnings in `rtl_harness/` (one `PROCASSINIT`, three `UNUSEDSIGNAL`); exit 0.
Verified on 2026-11-24: four warnings for each variant.

### 5.5 Replay a trace through the real UVM classes

```sh
python3 harness/replay/replay.py results/e02_traces/plain_50_period_2_idle8_k0.txt \
    --version master --pwm-en-at 27 --cfg-at 9
```

The smallest E02 example at a scoreboard lead of 3 cycles (`docs/RESULTS_E02.md`,
Section 3.6). On 2026-11-24 the command reported `"verdict": "REJECT"`, 7 items, 4 ignored,
3 compared, 2 matched, two skipped register writes (the bench start-up), and the report
`CHECKER_REPORT cycle=28 sev=FATAL ... did not MATCH`.

The other three engines, on the traces written in Section 5.3:

```sh
.venv/bin/python harness/replay_pattgen/replay.py  build/pattgen_examples/h1.txt --version master
.venv/bin/python harness/replay_spi_host/replay.py build/spi_host_scratch/t.txt
python3          harness/replay_csrng/replay.py    build/csrng_scratch_t.txt
```

Verified on 2026-11-24: `ACCEPT` with 1, 12 and 7 compared items respectively. Exit status of
each `replay.py`: 0 for a verdict, 2 for `HARNESS_ERROR`. The flags of each engine are in its
`README.md` and in [AGENTS.md](AGENTS.md), Section 5.

### 5.6 Run the formal search

PWM (from the header of `harness/formal/run_conf.sh`):

```
[TOP=conf_top|conf_top2|conf_rtl] [PARAMS="NAME=value ..."] [SOLVER=z3] [DOCKER=1] \
    harness/formal/run_conf.sh <name> <depth> <model-dir|live> <defines...>
```

`<name>` names the job under `build/formal/`. A job name is never shared, and `run_conf.sh` is
not edited while a job started from it is running. The script exits 2 and declares the result
void when the design contains an undriven or implicitly declared wire.

```sh
python3 rtl_harness/check_sv2v.py --n 5            # translation check; writes shared files under build/ (AGENTS.md, Section 5)
TOP=conf_rtl PARAMS="MAX_DC_RESN=0" harness/formal/run_conf.sh <name> 10 live CHECKER_MASTER PLAIN_ONLY
TOP=conf_rtl PARAMS="MAX_DC_RESN=0" harness/formal/run_conf.sh <name> 40 live CHECKER_MASTER PLAIN_ONLY
python3 harness/formal/validate_rtl_witness.py build/formal/<name> master
```

| Step | Outcome on 2026-11-24 |
|---|---|
| `check_sv2v.py --n 5` | 5 of 5 configurations identical on all four columns over 400 cycles; exit 0; 3 s. The fact check ran 25 of 25. The 200-configuration figure of E03 has no stored output. |
| Depth 10 | Both covers unreached, as expected at this depth; exit 0; 11 s. |
| Depth 40 | Not run on 2026-11-24. Recorded outcome (`docs/RESULTS_E03.md`, Section 3): `c_reject` at step 22, `c_reject_clean` at step 28; solver wall time 3 min 54 s (234 s; `docs/SELF_REVIEW_02.md`, Section 6, row 6, which corrects the 3 min 55 s of the results document). The log of the 22-minute run of 2026-11-23 is not stored. |
| `validate_rtl_witness.py` | Not run on 2026-11-24 (it needs the witnesses of the depth-40 job). |

The other three runners, each run on 2026-11-24 at a small depth as a check that the flow
completes (the runs are not results):

```sh
.venv/bin/python harness/formal_pattgen/run_pg.py  <name> 12 pg_conf_rtl --rtl master --solver z3
.venv/bin/python harness/formal_spi_host/run_sp.py <name> 8  sp_conf_free --solver z3
.venv/bin/python harness/formal_csrng/run_cs.py    <name> 8  --version master -D Q_ESC
```

| Runner | Outcome on 2026-11-24 |
|---|---|
| `run_pg.py` | Status `DONE`; exit 0; 25 s. |
| `run_sp.py` | Status `DONE`; exit 0; 11 s. |
| `run_cs.py` | Status `FAIL`, which for this runner means that a trace satisfying the query exists (a candidate, not a result); exit 0; 48 s. |

Each runner writes `build/formal_<target>/<name>.json`, declares a run with an undriven or
implicitly declared wire VOID and exits 2. The default solver of `run_pg.py` and `run_sp.py` is
yices, which runs in the container image.

### 5.7 Scan for machine-specific paths

```sh
python3 tools/scrub_paths.py            # dry run: per-file counts, nothing written
python3 tools/scrub_paths.py --check    # exit 1 if a replaceable occurrence remains
```

State on 2026-11-24: `docs/SCRUB_PENDING.md`.

### 5.8 Re-run an experiment

| Experiment | Command | Remark |
|---|---|---|
| E02 | `python3 experiments/e02_late_enable.py` | 990 replay runs; rewrites `results/e02_late_enable.json` and `results/e02_traces/`. |
| E04 | `python3 experiments/e04_closure.py --force` and the commands of `docs/RESULTS_E04.md`, Section 8 | Formal jobs of up to 2870 s each. |
| E05 | `docs/RESULTS_E05.md`, Section 3 | |
| E06 | `experiments/e06_pattgen.py`; `docs/RESULTS_E06.md`, Section 2 | |
| E08 | `experiments/e08_csrng.py`; `docs/RESULTS_E08.md`, Section 2 | `experiments/e08_csrng.py tables` regenerates `results/e08/tables.md` from the stored records. |

None was run on 2026-11-24: each takes more than two minutes and rewrites stored results.

### 5.9 Clean

```sh
make clean            # removes build/examples and Python caches only
```

Not run on 2026-11-24, because other jobs were using the build tree.

## 6. Repository map

| Path | Content | Status |
|---|---|---|
| `README.md` | This file. | n/a |
| `AGENTS.md`, `CLAUDE.md` | Operating manual for coding agents. | n/a |
| `MEMORY.md` | Dated decision log, pitfalls, open questions. | n/a |
| `CONTRIBUTING.md`, `CITATION.cff`, `LICENSE`, `NOTICE`, `llms.txt`, `Makefile` | Project metadata and entry points. | n/a |
| `artifacts/` | Vendored OpenTitan files of PWM, PATTGEN, SPI Host and CSRNG, two versions each, with `LICENSE` and `PROVENANCE.txt`. Never edited. | Pinned |
| `spec/`, `spec_pattgen/`, `spec_spi_host/`, `spec_csrng/` | The four documentation-only oracles: requirements, ambiguities, silent defaults, SystemVerilog and Python models, independence log, audit. | Delivered; revision 1 audited |
| `checker_models/` | Ports of the monitors and scoreboards: PWM at the top level, `pattgen/`, `spi_host/`, `csrng/`; each with `FIDELITY.md`, `xcheck/`, `AUDIT_01.md`. | Delivered, audited |
| `harness/INTERFACE.md`, `harness/pattgen/`, `harness/spi_host/`, `harness/csrng/` | Interface contracts. For the three newer targets: `INTERFACE.md` (readable by the oracle author) and the checker-side files `INTERFACE_CHECKER.md`, `SCENARIO.md`, `HYPOTHESES.md`, `EFFORT.md` (not readable by the oracle author). | Done |
| `harness/replay/`, `harness/replay_pattgen/`, `harness/replay_spi_host/`, `harness/replay_csrng/` | Replay of traces through the real UVM classes. | Delivered, audited |
| `harness/formal/`, `harness/formal_pattgen/`, `harness/formal_csrng/` | Product machines, runners and witness validators of PWM, PATTGEN and CSRNG. | Delivered |
| `harness/formal_spi_host/`, `harness/formal_matrix/` | Product machines of E07 and E09. | Delivered; back E07 (revision 2) and E09 (revision 3) |
| `rtl_harness/` | Verilator wrappers and testbenches for the real RTL: PWM at the top level, `pattgen/`, `spi_host/`, `csrng/`; `mutants/` in each. | Delivered |
| `experiments/` | Scripts `e01` to `e09`. | Each backs a results document |
| `results/` | Stored outputs: `e01_*.json`, `e02_*`, `e03/` to `e09/`, `extraction/`, `scale_pilot/`, `nightly/`. The data directory of the scale pilot lies outside the repository (`../uvm-escape-data/`). | See Section 4 |
| `docs/RESULTS_E01.md` to `RESULTS_E10.md`, `docs/RESULTS_SCALE_PILOT.md` | Result records. | Section 4.2 |
| `docs/AUDIT_E04.md` to `AUDIT_E08.md`, `AUDIT_E09.md`, `AUDIT_E09_02.md`, `AUDIT_E10.md`, `AUDIT_EXTRACTION.md`, `AUDIT_SCALE_PILOT.md`, `AUDIT_SCALE_PILOT_02.md` | Adversarial audits of E04 to E10 (two of E09), of the extraction study and of the scale pilot (two). | Done; none examined the revision that followed it |
| `docs/NOVELTY_SEARCH.md`, `AUDIT_NOVELTY_SEARCH.md`, `PATENT_SEARCH.md`, `AUDIT_PATENT_SEARCH.md` | Prior-work and patent-literature search records with their audits. | Revision 2 |
| `docs/PRIOR_ART_VERIFIED.md`, `PRIOR_ART_CORRECTIONS.md`, `LANDSCAPE.md`, `TARGET_SURVEY.md` | Record of arXiv:2611.26588; landscape of similar work (66 entries); target survey. | Done; `LANDSCAPE.md` not yet refreshed to the novelty record |
| `docs/EVIDENCE_NIGHTLY.md` | The one public OpenTitan nightly record for PWM (February 2025, older scoreboard). | Done |
| `docs/DESIGN_SOUNDNESS_MATRIX.md`, `docs/EXTRACTION_STUDY.md`, `docs/SCALE_PLAN.md` | Design of the per-requirement matrix; study of automatic extraction; plan of the mutant corpus. | Each examined by the audit of its experiment; corrected since; the corrections unaudited |
| `docs/SELF_REVIEW_02.md`, `docs/FACT_CHECK_LEDGER.md` | Repository-wide fact check of 2026-11-24 and its ledger of 712 claims. | Delivered |
| `docs/patent/` | Patent preparation package: invention disclosure, evidence index, disclosure timeline, questions for counsel. Not legal advice. | First edition; not audited |
| `docs/PRODUCT_OPTIONS.md` | Product options analysis. | Not audited; not a result |
| `docs/SCRUB_PENDING.md` | Machine-path occurrences that remain in files under concurrent work. | 2026-11-24 |
| `docs/RESEARCH_PLAN.md`, `SELF_REVIEW_01.md`, `GLOSSARY.md`, `NAMING.md`, `REPORT_TEMPLATE.md` | Original plan; audit of the first session; definitions; name decisions; report skeleton. | Done |
| `tools/` | Trace formats of the four targets, `vcd2trace.py`, `scrub_paths.py`, `landscape_queries.txt`; `extract/` (E10) and `scale/` (scale campaign; under edit on 2026-11-24). | Done, except `scale/` |
| `scripts/setup.sh` | Recreates `third_party/` and `build/` inputs of the PWM RTL flow. | Done |
| `docker/` | Pinned toolchain image and its validation record. | Delivered |
| `upstream/` | Issue as filed, follow-up comment 1 and correcting comment 2 as posted, filing record, drafts, checklist, reproducer, fix evaluation. | Filed |
| `bench/` | ScoreboardBench. | Section 10 |
| `paper/` | Paper draft. | Section 11 |
| `third_party/`, `build/`, `.venv/` | Generated; not committed. | n/a |

## 7. Where to start reading

1. [docs/RESULTS_E04.md](docs/RESULTS_E04.md) with [docs/AUDIT_E04.md](docs/AUDIT_E04.md): the
   false-alarm classes of the PWM master scoreboard, the bounded statements and what the audit
   refuted.
2. [docs/RESULTS_E05.md](docs/RESULTS_E05.md) with [docs/AUDIT_E05.md](docs/AUDIT_E05.md): the
   escape classes of both PWM scoreboards.
3. [docs/RESULTS_E06.md](docs/RESULTS_E06.md) with [docs/AUDIT_E06.md](docs/AUDIT_E06.md): PATTGEN.
   [docs/RESULTS_E07.md](docs/RESULTS_E07.md) with [docs/AUDIT_E07.md](docs/AUDIT_E07.md): SPI Host.
   [docs/RESULTS_E08.md](docs/RESULTS_E08.md) with [docs/AUDIT_E08.md](docs/AUDIT_E08.md): CSRNG.
   [docs/RESULTS_E09.md](docs/RESULTS_E09.md) with [docs/AUDIT_E09.md](docs/AUDIT_E09.md) and
   [docs/AUDIT_E09_02.md](docs/AUDIT_E09_02.md): the per-requirement soundness matrix and what
   the two audits refuted.
4. [docs/RESULTS_E02.md](docs/RESULTS_E02.md) with [harness/replay/AUDIT_01.md](harness/replay/AUDIT_01.md),
   and [docs/RESULTS_E03.md](docs/RESULTS_E03.md): the first false alarm and the formal search
   that reaches it.
5. [docs/NOVELTY_SEARCH.md](docs/NOVELTY_SEARCH.md) with
   [docs/AUDIT_NOVELTY_SEARCH.md](docs/AUDIT_NOVELTY_SEARCH.md): what prior work anticipates.
6. [harness/INTERFACE.md](harness/INTERFACE.md) and the `INTERFACE.md` of each newer target:
   the contracts every model obeys.
7. [docs/SELF_REVIEW_02.md](docs/SELF_REVIEW_02.md): the repository-wide fact check of
   2026-11-24; [docs/SELF_REVIEW_01.md](docs/SELF_REVIEW_01.md): what was wrong in the first
   session.
8. [MEMORY.md](MEMORY.md): decisions, pitfalls and open questions.

## 8. Prior art and positioning

Sources: `docs/NOVELTY_SEARCH.md` (revision 2, 2026-11-24; revision 2 is not itself audited)
and `docs/AUDIT_NOVELTY_SEARCH.md` (audit of revision 1: accurate with listed corrections; the
six verdicts stand). Statements about arXiv:2611.26588 are *verified* against
`docs/PRIOR_ART_VERIFIED.md`. Statements about every other work are *secondhand* at the reading
depth that the two records state for it.

### 8.1 Formal verification of a production checker in two directions is not new

| Work | What it does | Difference that the evidence supports |
|---|---|---|
| Adler, Krstić, Seligman, Yang, "CompMon", DVCon U.S. 2011 (read in full by the audit) | Formal verification of a deployed, synthesizable SVA compliance monitor, by itself, against assertions and cover points extracted independently from the specification. Escapes are checked universally per implied property; false alarms by reachability of listed legal scenarios. No mutants. | The checker there is a synthesizable rule monitor given to the tool directly. Here it is class-based UVM code with a predictor, reached through a hand-written port validated against the classes; the reference is one executable oracle that classifies every trace; each direction is one search over the bounded trace space. |
| Scaria, Sood, Seligman, DVCon U.S. 2018 (read in full) | Successor of CompMon for assertion-based VIPs: cover points for the false-alarm direction, fault injection into an RTL model for the escape direction. | As above. |
| Agarwal and Gupta, DVCon U.S. 2010; Chi and Chen, 2010 (read in full by the audit) | Simulation scoreboards executed on stimulus generated by hybrid formal engines on the real design. The testbench is hidden from the formal engines and runs in the simulator. | Here the checker is inside the formal model and its rejection is the search target; an oracle classifies the witness. |
| Jahangirova et al., ISSTA 2016 (pages 1 to 4 read) | Test-oracle assessment in software: search of the real implementation for inputs on which an existing oracle fails although the behaviour is correct, with a test generator and a human judgement. Source of the terms "unsound" and "incomplete" as used here. | Hardware testbench checker; model checker; oracle in place of the human judgement. |
| Barnett, Nachmanson, Schulte, MSR-TR-2001-56 (read in part) | Conformance to a non-deterministic specification: a violation only outside every permitted behaviour. | The same verdict rule applied to prose documentation of a hardware IP, with silence on a separate output. |
| Cerisier et al., DVCon Europe 2018 (read in full by the audit) | Qualification of a UVM VIP; both directions planned, findings in the escape direction only. | Formal search; both directions carried out. |

### 8.2 Verify the Verifier

*Verify the Verifier* (arXiv:2611.26588v1, 19 November 2026) uses an LLM to cross-check the
existing passing regression traces of four OpenTitan IPs (PWM, PATTGEN, SPI Host, CSRNG) and a
commercial formal tool (JasperGold) to qualify LLM-generated assertions. Each formal
counterexample is then replayed as a directed UVM test that the scoreboard passes.

| Aspect | Prior art (verified, `docs/PRIOR_ART_VERIFIED.md`) | This project |
|---|---|---|
| Artifact under verification | Design and testbench, through regression traces; the scoreboard is not a formal object | The checker itself, modelled formally |
| Stimulus | Existing passing regression traces for detection; a formal counterexample per failing assertion on a mutant, replayed as a directed UVM test | Searched by BMC within a stated bound and configuration space |
| Direction | Escapes | Escapes and false alarms |
| Reference | LLM-generated assertions qualified by a formal tool | Hand-formalised oracle derived from documentation only |
| Confirmation | Directed UVM test passing the scoreboard in the native bench (36 of 41) | Replay through the real UVM classes in a reduced environment; RTL mutants |
| Scale | Four IPs, 41 confirmed escapes of 68 candidates | The same four IPs; audited results on each of them, in a reduced replay environment (Section 4.2) |
| Checker version | `earlgrey_1.0.0` | `earlgrey_1.0.0` and current `master` |
| Bench | Native dvsim bench on a commercial simulator | Reduced replay environment on Verilator |
| Toolchain | Commercial | Open source (Yosys, SymbiYosys, SMT solvers, Verilator, sv2v) |

Not to be claimed as new (`docs/PRIOR_ART_VERIFIED.md`, Section 5.1): the term "scoreboard
escape"; the three gaps of the `earlgrey_1.0.0` PWM scoreboard; the two PATTGEN blind spots and
the SPI Host blind spot that the paper states; traces outside the regression on which the real
scoreboard passes; replay of formal traces on the real checker; realisation of an escape as an
RTL mutant. The quotation "cannot activate new behavior" does not occur in the paper and is
withdrawn.

### 8.3 Candidate contributions and their verdicts

Verdict vocabulary of the record: ANTICIPATED, PARTLY ANTICIPATED, NOT FOUND IN THIS SEARCH.
No candidate received ANTICIPATED as a whole, and none received NOT FOUND IN THIS SEARCH as a
whole (`docs/AUDIT_NOVELTY_SEARCH.md`, Section 8.3).

| Id | Candidate contribution | Verdict | Strongest prior work |
|---|---|---|---|
| C1 | False-alarm search with the real design in the loop | PARTLY ANTICIPATED | Agarwal and Gupta 2010; Chi and Chen 2010; Jahangirova et al. 2016 |
| C2 | Two verdict layers and admissible readings | PARTLY ANTICIPATED | Barnett et al. 2001 |
| C3 | Replay on the real classes as the acceptance gate; differential validation of the port | PARTLY ANTICIPATED; the replay half alone is ANTICIPATED | arXiv:2611.26588; Agarwal and Gupta 2010 |
| C4 | Formal conformance of a production UVM scoreboard to a documentation-derived oracle, both directions, without mutants | PARTLY ANTICIPATED | CompMon 2011; Scaria et al. 2018 |
| C5 | Automatic extraction of a formal model from class-based checker source | PARTLY ANTICIPATED for SystemC and behavioural testbenches; NOT FOUND IN THIS SEARCH for UVM classes. State here (E10): a generated synthesizable model with a hand-written inventory, agreeing in simulation on unflagged traces; no formal use established; no claim of an automatically extracted formal model. | Cimatti et al., FMCAD 2010 |
| C6 | Per-requirement soundness matrix | PARTLY ANTICIPATED. State here (E09): bounded statements about the PATTGEN ports for 24 node cells per version, at the ceiling of `docs/AUDIT_E09_02.md`, Section 11. | Basu et al., DATE 2004 |

The sentences that the evidence supports, and those it does not, are listed in
`docs/NOVELTY_SEARCH.md`, Sections 6.2 and 6.3. Sentences that are not supported include: any
use of "first" or "novel"; "formal verification of a production testbench checker against its
specification has not been done" (defeated by CompMon); oracle independence as a distinction;
replay as a distinction.

### 8.4 Novelty

No statement that this project is the first of its kind is made in this repository. The rule of
[AGENTS.md](AGENTS.md), Section 3.1, rule 7, remains in force:

1. One named work remains unread in full: *Beyond Mutation Coverage* (NeurIPS 2026 workshop
   poster; `docs/LANDSCAPE.md`, B03). Its full text was not obtained in two sets of attempts
   (`docs/NOVELTY_SEARCH.md`, Section 5, item 2). The other item named by the earlier rule, the
   MooresLab Verification Collateral Benchmark (A20), has been read
   (`docs/NOVELTY_SEARCH.md`, Section 2.1).
2. Not searched: the ACM Digital Library, Google Scholar and DBLP
   (`docs/NOVELTY_SEARCH.md`, Section 5, item 3).
3. The patent-literature record (`docs/PATENT_SEARCH.md`) covers United States full text only
   and is not legal advice.

Other neighbours are recorded in `docs/LANDSCAPE.md`, Section 4; each statement is *secondhand*
with the verification status that the entry carries there: mutation qualification with MCY and
Certitude (B06, B07), GateTruth (B02), CVDP (A03), *Beyond Mutation Coverage* (B03, abstract
only). An MCY run on the same scoreboards, as a baseline, is not done. Searched since the
landscape record: IEEE Xplore (metadata queries) and USPTO full text
(`docs/SELF_REVIEW_02.md`, Section 4, row 10).

## 9. Threats to validity

The audits are [docs/SELF_REVIEW_01.md](docs/SELF_REVIEW_01.md),
[docs/SELF_REVIEW_02.md](docs/SELF_REVIEW_02.md), the twelve component audits of
Section 4.1, `docs/AUDIT_E04.md` to `AUDIT_E08.md`, `AUDIT_E09.md`, `AUDIT_E09_02.md`,
`AUDIT_E10.md`, `AUDIT_EXTRACTION.md`, `AUDIT_SCALE_PILOT.md` and `AUDIT_SCALE_PILOT_02.md`. The
principal threats:

| # | Threat | Reference |
|---|---|---|
| T0 | Every component, experiment and audit was produced by AI agents under one human-directed lead. "Independent" means a separately instantiated agent that received the artifact and not the author's conclusion. No verification engineer has reviewed any of it. | `paper/README.md`, Section 3, rule 5; `bench/STATUS.md`, Section 6, item 4 |
| T1 | The oracles are independent of the checkers, not of the designs: the documentation was written by the RTL authors. A spec/RTL agreement is weak evidence; a spec/checker disagreement remains meaningful. | SELF_REVIEW_01, M1 |
| T2 | Reduced environments. The checker classes are real; the TL-UL agent, the sequences and `cip_base_scoreboard` (and for PWM further packages) are stubbed; PATTGEN, SPI Host and CSRNG classes carry documented patches for Verilator; the simulator is 2-state. Nothing is established in the dvsim bench. | RESULTS_E02, Sections 2.1, 2.2; the `README.md` of each replay engine |
| T3 | Timing of the real bench is derived from source reading, not simulated: the scoreboard lead of 3 to 4 core cycles and every regression rate. | RESULTS_E02, Section 5.3; RESULTS_E04, Section 3.8 |
| T4 | Revision 2 of each oracle has no recorded independent audit; the stored E01 runs predate PWM oracle revision 2. | Section 4.1 |
| T5 | The earlgrey PWM RTL departs from its documentation (D1 to D3); earlgrey verdicts require two oracle parameter sets and a clean baseline per witness. | RESULTS_E05, Section 3.1 |
| T6 | Narrow scenarios: one channel, static configuration (PWM); one pattern on channel 0 (PATTGEN); single-segment commands with `CSAAT` = 0 (SPI Host); one application interface and tag abstraction (CSRNG). The regressions exercise more. | Section 3 |
| T7 | A checker model is a port. A formal witness counts only after replay on the real classes; a bounded statement is about the port and transfers through sampled fidelity only. | AGENTS.md, Sections 3.1 and 3.5 |
| T8 | BMC results hold up to the stated depth, within the constrained space, under the listed assumptions (Section 4.6, row 4). | RESULTS_E04, Section 7 |
| T9 | Some replay verdicts depend on the order of same-time-step events (race-dependent witnesses); such a trace is not counted as an escape. | `harness/replay_spi_host/AUDIT_01.md`; `harness/replay_pattgen/SAMPLING.md` |
| T10 | The class lists are not complete and were not found unguided (Section 4.6). | AUDIT_E04, AUDIT_E05, AUDIT_E06, AUDIT_E07, AUDIT_E08 |
| T11 | Prior-art figures are verified against the paper text. The paper announces no artifact; its results cannot be re-run. The novelty record is a search with stated access limits, not a survey. | PRIOR_ART_VERIFIED, C23; NOVELTY_SEARCH, Section 1.6 |
| T12 | "Audited" names the revision the audit examined. Every later revision (E04 to E08 at revision 2, E09 at revision 3, E10 and the scale pilot after their audits, the oracles, the corrected ports and replay engines, the benchmark after its third audit, the paper after `paper/AUDIT_03.md`, the novelty and patent records) was corrected by its author after the audit and has had no further examination. Run logs under `build/` are not versioned, so several cited figures have no stored output. | SELF_REVIEW_02, Section 8, rows 8 and 9 |
| T13 | Every label of the mutant corpus and every cell of the soundness matrix depends on an oracle whose revision 2 has no audit; the oracle bounds what a cell contains. | AUDIT_SCALE_PILOT_02, Section 12, item 1; AUDIT_E09_02, Section 11, sentence 7 |

## 10. Benchmark

**ScoreboardBench**, by Tapeout Labs, is a benchmark design for coding agents: given a real UVM
checker, the IP documentation and open-source tools, produce an escape, a false alarm, a bounded
claim or a repair. Location: [bench/](bench/). The table states the committed state of
`bench/STATUS.md`, fifth edition, 2026-11-24 (commit `98e7ad4`). The first refresh of 2026-11-24
described the second edition (six PWM tasks, one audit); that description is superseded.

| Item | State | Source |
|---|---|---|
| Independent audits | Three, each **not fit**. First: unmodified RTL passed the escape tasks; code execution through the repair task. Second: 21 of 199 zero-deserving submissions rewarded (delayed pin column; F1 and F3 on PWM); the answer of five instances in every bundle. Third: 62 of 347 rewarded (late counter start and long delays; F1 and F3 on PWM); the PATTGEN F6 answer in the bundles; a host fault scored as a failed repair. | `bench/AUDIT_01.md`, `bench/AUDIT_02.md`, `bench/AUDIT_03.md`; `bench/STATUS.md`, Section 1 |
| Suspended | F1 and F3 on PWM (both versions) and F4 (PWM master): 15 templates in both splits. The grader and the runner refuse them. Reinstatement requires a decision of the PWM oracle owner on the admissible latency and start range, a judge derived from it, and a fresh independent audit. | `bench/STATUS.md`, Section 2 |
| Remaining | 40 public instances in six families (F1, F2, F3, F5, F6, F7), validated by the author only; 22 are open-book in every split; 18 closed-book templates with 18 hidden instances. | `bench/STATUS.md`, Section 3 |
| Corrections of the third audit | 13 required; 10 applied to the remaining families; 3 not applied because their families are suspended. None is re-audited. | `bench/STATUS.md`, Section 5 |
| Tests written and not executed | The test that kills the run container during grading (host-fault refusal) and the two `systemc_*` payloads of sandbox layer B. | `bench/STATUS.md`, Sections 5 and 7 |
| Author's own controls | 0 false accepts of 481 public and 195 hidden adversarial submissions. These are counts over the author's submissions and not rates of the benchmark: twice such counts were followed by an independent audit that found false accepts. | `bench/STATUS.md`, Sections 6 and 7 |
| Grader | One entry point, `bench/graders/grade.py`; runner `bench/runner/run.py`, verified with dummy agents only | `bench/STATUS.md`, Section 8 |
| Agents evaluated | None. The only runs are dummy agents that call no model. | `bench/STATUS.md`, Section 1 |
| Human baseline | None; the difficulty of every instance is unknown. | `bench/STATUS.md`, Section 1 |
| Release | None. Not release-ready. Requirements: `bench/ROADMAP.md`. | `bench/STATUS.md`, Section 10 |

Owner's decision of 2026-11-24: the benchmark is to be expanded and released through the
company landing site ([MEMORY.md](MEMORY.md), D40). No release exists. The files under `bench/`
and the environment variable prefix `EB_` still carry the former working title "EscapeBench"
(`bench/NAMING.md`).

## 11. Paper

The paper is in [paper/](paper/) in two versions: `main.tex` (`main.pdf`, 72 pages, main text
on pages 1 to 32) and the conference-length `main_conf.tex` (`main_conf.pdf`, 75 pages, body on
pages 1 to 11, the remainder appendices), with `refs.bib` (`paper/README.md`, Section 2). It is
not submitted anywhere.

| Draft | Commit | Examination | Verdict |
|---|---|---|---|
| First (15 pages) | `ad7c690` | `paper/AUDIT_01.md` (commit `3e9a8dc`) | Fit with listed corrections |
| Second (45 pages, 29 marked gaps) | `d6817b4` | None | Described by the first refresh of 2026-11-24; superseded |
| Third (71 pages, 36 marked gaps) | `afda2fe` | `paper/AUDIT_02.md` | Ready after listed corrections (13 wrong, 30 overstated, 21 unverified, 10 stale claims) |
| Fourth, with `main_conf.tex` | `cb68708` | `paper/AUDIT_03.md` | 84 of 92 rows fixed, none wrongly; six new findings; ready after 14 listed corrections; neither file submission-ready as it stands |
| Revision after `AUDIT_03.md` (named "fifth draft" in the commit message and "fourth draft, revised" in `paper/README.md`) | `23dd62b` | None | No independent check; not submission-ready |

The current revision carries 38 marked gaps in `main.tex` and 36 in `main_conf.tex`
(`paper/README.md`, Sections 2 and 6), among them the full-bench reproduction, the re-audit of
second revisions, the agent evaluation and the large-scale campaign. It states E09 at the ceiling
of the first E09 audit and carries no number of E10 (`paper/README.md`, header and Section 2b);
the standing of E09 after `docs/AUDIT_E09_02.md`, of the scale pilot after
`docs/AUDIT_SCALE_PILOT_02.md` and of the benchmark after `bench/AUDIT_03.md` postdates it.
Owner's decision of 2026-11-24: the paper is to be written to the standard of a full arXiv
submission with evidence at scale ([MEMORY.md](MEMORY.md), D41); the evidence at scale does not
exist (Section 4.3). Build and check: `paper/README.md`, Section 2.

## 12. For coding agents

| File | Purpose |
|---|---|
| [AGENTS.md](AGENTS.md) | Ground rules, lessons learned, oracle access lists, environment, canonical commands, directory ownership, writing standard. Read first. |
| [CLAUDE.md](CLAUDE.md) | Imports `AGENTS.md` for Claude Code. |
| [MEMORY.md](MEMORY.md) | Decisions and their reasons, known pitfalls, open questions. |
| [llms.txt](llms.txt) | Index of the key files. |
| [docs/REPORT_TEMPLATE.md](docs/REPORT_TEMPLATE.md) | Fixed form of a session report. |

## 13. Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). The repository is private; outside contributions are
not open. The rule that governs every contribution: a statement about checker behaviour is a
result only after it has been replayed through the real UVM classes; until then it is labelled
*hypothesis*.

## 14. Licence and attribution

Apache License 2.0 ([LICENSE](LICENSE), [NOTICE](NOTICE)). Copyright 2026 Ayomide Caleb Adekoya
(Tapeout Labs). The vendored OpenTitan sources under `artifacts/` are copyright lowRISC
contributors, also Apache-2.0; their provenance is recorded in the `PROVENANCE.txt` of each
directory. This project is not affiliated with or endorsed by lowRISC, the OpenTitan project, or
Accellera. The licence file states the terms under which the material would be released; it
does not make the private repository public.

## 15. How to cite

Citation metadata is in [CITATION.cff](CITATION.cff). Author: Ayomide Caleb Adekoya. There is no
publication. The field `date-released: "2026-11-23"` of `CITATION.cff` predates the decision of
Section 16 and does not record a release: the repository has not been released.

## 16. Public record

Dates of the events by which any part of this work became, or will become, public. A release
date is added to this table when a release occurs; no row is removed.

| # | Event | Date and time (UTC) | Date (US Eastern, UTC-05:00) | Evidence |
|---|---|---|---|---|
| 1 | First commit of the repository (`751fe1b`); private | 2026-11-23T23:20:46Z | 2026-11-23 18:20:46 | `git log --reverse --date=iso` |
| 2 | Public gist with the reproducer of the E02 false alarm, `gist.github.com/elcruzo/157f6af56a69a8cf09173caa1521e1f0` (18 files) | 2026-11-24T03:23:33Z | 2026-11-23 22:23:33 | `docs/PATENT_SEARCH.md`, Section 2.1; confirmed by `docs/AUDIT_PATENT_SEARCH.md`, Section 3.1 |
| 3 | Public issue `lowRISC/opentitan#32615`, "[pwm,dv] Scoreboard reports "did not MATCH" on correct output when PWM_EN is written after five idle pulse cycles" | 2026-11-24T03:23:51Z | 2026-11-23 22:23:51 | The same; `upstream/FILED.md`; text as filed: `upstream/ISSUE_FILED.md` |
| 4 | Follow-up comment 1 on the issue (`issuecomment-7122264256`) | 2026-11-24T04:42:27Z | 2026-11-23 23:42:27 | The same; text as posted: `upstream/COMMENT_01_FILED.md` |
| 5 | Maintainer response to the issue | None recorded as of 2026-11-24. The issue was open with two comments, both by `elcruzo`, at 2026-11-24T22:00Z (`command gh api`, read-only). | | `upstream/FILED.md`, "Follow-up" |
| 5a | Follow-up comment 2 on the issue (`issuecomment-7132279496`), which corrects five overstated or incomplete statements of follow-up comment 1; posted on the owner's instruction. The first refresh of 2026-11-24 recorded this row as "None posted. Open; owner's decision." | 2026-11-24T13:03:06Z | 2026-11-24 08:03:06 | `upstream/FILED.md`, "Follow-up comment 2"; text as posted: `upstream/COMMENT_02_FILED.md`; commit `4ee7f1b`; `docs/patent/DISCLOSURE_TIMELINE.md`, Section 6a; the facts corrected: `docs/SELF_REVIEW_02.md`, Section 7 |
| 5b | Company site: general statements that touch two of the concepts listed in the patent package (dead-check detection; an agent benchmark) | Served on 2026-11-24T12:33Z; date of first serving not established | | `docs/patent/DISCLOSURE_TIMELINE.md`, Section 6 (unaudited) |
| 6 | Repository release | Not released. The repository `elcruzo/uvm-escape` is private as of 2026-11-24. | | Owner's decision of 2026-11-24 ([MEMORY.md](MEMORY.md), D37); `docs/AUDIT_PATENT_SEARCH.md`, Section 3.1 (`private` = true) |
| 7 | Benchmark release | Not released | | `bench/STATUS.md` |
| 8 | Paper submission | Not submitted | | `paper/README.md` |

Remarks:

1. The issue, the gist and follow-up comment 1 carry the calendar date 2026-11-23 in US Eastern
   time, the zone of the workstation, and 2026-11-24 in UTC. `upstream/FILED.md` records
   2026-11-23. Follow-up comment 2 carries 2026-11-24 in both zones.
2. What the published text discloses, element by element, is recorded in
   `docs/PATENT_SEARCH.md`, Section 2.2.
3. The patent package records that drafted, undeployed pages of the company site would publish
   several further concepts if deployed (`docs/patent/DISCLOSURE_TIMELINE.md`, planned act A;
   unaudited). No such page is served.
4. The stored issue and comment-1 texts were compared with the live texts by
   `docs/AUDIT_PATENT_SEARCH.md`, Section 3.2 (identical except a trailing newline); the fact
   check made no request to an outside service. For follow-up comment 2 the creation time, the
   author and the length (2304 characters, equal to the byte count of
   `upstream/COMMENT_02_FILED.md`) were read from the GitHub API on 2026-11-24T22:00Z; the text
   was not compared character by character.
5. The commits of the repository record the author identity `elcruzo` with a personal e-mail
   address; it becomes public if the repository is opened with its history
   (`docs/SCRUB_PENDING.md`, Section 5).
6. Follow-up comment 2 states corrections of results and no method beyond the caveat of the
   reduced environment (`upstream/COMMENT_02_FILED.md`, lines 1 to 4).
