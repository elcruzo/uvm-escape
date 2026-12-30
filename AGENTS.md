# AGENTS.md: operating manual for coding agents

Project: **uvm-escape**, active formal conformance checking of UVM scoreboards and monitors.
This file is binding for every agent that reads or changes this repository. All paths are
relative to the repository root.

## Contents

1. Project summary
2. Reading order
3. Ground rules
4. Environment
5. Canonical commands
6. Trace format and sampling convention
7. Directory ownership
8. Commit and push conventions
9. Writing standard
10. Disk space
11. Session checklist

## 1. Project summary

A production UVM checker (monitor plus scoreboard) is the artifact under verification. Its
accept/reject decision on a trace is compared with the legal/illegal decision of a specification
oracle that was formalised independently, from documentation only. Both are synthesizable
SystemVerilog, composed in one product machine, and SymbiYosys bounded model checking searches
for a trace on which they disagree:

| Query | Meaning |
|---|---|
| `spec_viol ∧ ¬chk_err` | Unsound checker: a *scoreboard escape*. |
| `chk_err ∧ ¬spec_viol` | Incomplete checker: a *false alarm*. |

"Unsound" and "incomplete" follow the usage of test-oracle assessment. Runtime verification uses
the two words the other way round, and CompMon (DVCon U.S. 2011) calls the missed violation an
incompleteness bug and the false alarm an inconsistency bug (`docs/NOVELTY_SEARCH.md`,
Section 4.3).

Targets: OpenTitan PWM, PATTGEN, SPI Host and CSRNG, each at two pinned commits (`master` =
`lowRISC/opentitan@d19cc6e4`, `earlgrey_1.0.0` = `@5f6c2406`). FeSens openTPU is a secondary case
study, not started.

Current state (2026-11-24, second refresh; `git log` to `e616213`):

| Item | State |
|---|---|
| Components | For each of the four targets: documentation-only oracle (revision 2, two verdict layers), checker ports of both versions, replay engine on the real UVM classes, RTL harness, formal runner. Each oracle, port and replay engine has an independent audit of its first revision (`AUDIT_01.md` beside it); the corrections are committed; no re-audit is recorded. |
| Results at revision 2 or later after an adversarial audit | E04 (PWM master, false-alarm classes and bounded statements), E05 (PWM, escape classes of both scoreboards), E06 (PATTGEN, both versions), E07 (SPI Host, both versions, scenario v1; 27 ruled items: 9 confirmed, 15 with qualification, 3 refuted), E08 (CSRNG, control conformance), each at revision 2 after one audit; E09 (per-requirement soundness matrix, PATTGEN ports of both versions; revision 3 after two audits: 24 SOUND node cells per version in six of eight nodes, confirmed with qualification; the cells of node `N010` and the earlgrey cells of node `N101` refuted as soundness statements; tier A 0 of 13 SOUND; PWM an unregistered prototype with a replay-level statement only; the grid ablations and the earlgrey re-run NOT RUN). No revision that follows an audit has an independent check. |
| Results recorded earlier | E01 (calibration against the master PWM RTL; not audited), E02 (a false alarm of the master PWM scoreboard, confirmed on the unmodified classes in a reduced environment under the trigger condition `G >= 5P + 3 + skew`, nearly unreachable by the regression and not reproduced in the full dvsim bench), E03 (the formal search with the RTL in the loop reaches the class of E02, to which the same four-part qualification applies: reduced environment, trigger condition `G >= 5P + 3 + skew`, nearly unreachable by the regression, not reproduced in the full dvsim bench; not audited). |
| Audited, not conformance results | E10 (extraction: a generated synthesizable model of the PATTGEN checker with a hand-written inventory, agreeing in simulation on unflagged traces; no formal use established; the wording "automatically extracted formal model" is not supported; `docs/AUDIT_E10.md`, Section 9; revision 2 unaudited, with six of eight registered stage-2 criteria incomplete or not run for lack of disk). Scale pilot (tool-labelled mutant corpus on PWM and PATTGEN; second audit: labels re-derived 163 of 163, 703 distinct behaviours, 35 one-clock shifts are the refuted class M-SUBBEAT and are not escapes, every escape an instance of a known mechanism, fit after 13 listed corrections; `docs/AUDIT_SCALE_PILOT_02.md`, Section 11). |
| Open | The scale pilot's revision 3 (commit `e616213`, 2026-11-24 17:02 -0500) applies the corrections of the second audit by re-labelling the stored traces and is unaudited; its batch driver is untested; the 10^5-record stage is neither pre-registered nor started. Open and not started: the E09 ablations and a registered PWM grid; stage 2 of E10; the oracle decisions requested by E04, E07, E09 and the benchmark; a fourth audit of the benchmark; an independent check of the paper's last revision. |
| Public | Issue `lowRISC/opentitan#32615`, filed on 2026-11-23 US Eastern (2026-11-24T03:23Z) with a gist reproducer; follow-up comment 1 (2026-11-24T04:42:27Z); follow-up comment 2 (2026-11-24T13:03:06Z), which corrects five overstated or incomplete statements of comment 1 and was posted on the owner's instruction (`upstream/FILED.md`, `upstream/COMMENT_02_FILED.md`). No maintainer response is recorded. Correction of 2026-11-24: the first refresh of this date stated that the correction awaited the owner's decision; it is posted. The repository is private; it is not released. |
| Fact check | `docs/SELF_REVIEW_02.md` with `docs/FACT_CHECK_LEDGER.md` (2026-11-24): 712 claims; 493 verified, 46 wrong, 52 overstated, 40 unverified, 81 stale. Its corrections for the top-level documents are applied; those in result documents, `paper/`, `bench/` and `upstream/` are open. |
| Benchmark | Three independent audits, each not fit (`bench/AUDIT_01.md`, `AUDIT_02.md`, `AUDIT_03.md`). After the third, F1 and F3 on PWM and F4 are suspended; corrections are applied to the remaining families and are not re-audited; 40 public and 18 hidden instances remain; two tests are written and not executed; no agent is evaluated (`bench/STATUS.md`, fifth edition). |
| Paper | `paper/main.tex` and the conference-length `paper/main_conf.tex`, revised after `paper/AUDIT_03.md` (commit `23dd62b`, named the fifth draft there). Audits: `paper/AUDIT_01.md` (first draft), `AUDIT_02.md` (third), `AUDIT_03.md` (fourth). The last round of corrections has no independent check; not submission-ready; not submitted. |
| Standing limitations | No closure and no complete class list on any target; no class was found unguided; every regression rate is an estimate; every bounded statement is about a port in its exact space; a SOUND cell of E09 is a statement about a port and not about the real classes or a requirement as a whole; no formal use of a generated model; every corpus rate depends on its denominator; nothing is reproduced in the dvsim bench (`README.md`, Section 4.6). |

The authoritative historical research status is `RESEARCH.md`, Section 4. The short `README.md` links to it.

## 2. Reading order

| Order | File | Content |
|---|---|---|
| 1 | `README.md`, `RESEARCH.md` | Entry point and demo; detailed research status, limitations and setup. |
| 2 | `MEMORY.md` | Decisions with reasons, known pitfalls, open questions. |
| 3 | `docs/RESULTS_E04.md`, `RESULTS_E05.md`, `RESULTS_E06.md`, `RESULTS_E07.md`, `RESULTS_E08.md`, each with `docs/AUDIT_E0n.md`; `docs/RESULTS_E09.md` with `docs/AUDIT_E09.md` and `docs/AUDIT_E09_02.md` | The results at revision 2 (E09: revision 3) and the adversarial audits; in each audit the section "claims a paper may make" (E07: Section 10, "What survives"; E09: Section 11 of the second audit with Section 11.4 of the first) is the ceiling for any statement. |
| 4 | `docs/RESULTS_E01.md`, `RESULTS_E02.md`, `RESULTS_E03.md`; `harness/replay/AUDIT_01.md` | The first results and the audit of E02. |
| 5 | The `AUDIT_01.md` of each oracle (`spec*/`), port (`checker_models/`, `checker_models/<target>/`) and replay engine (`harness/replay*/`) | The component audits. |
| 6 | `harness/INTERFACE.md`; `harness/<target>/INTERFACE.md`, `INTERFACE_CHECKER.md`, `SCENARIO.md` | Port lists, scenarios, queries, sampling conventions. |
| 7 | `docs/NOVELTY_SEARCH.md` with `docs/AUDIT_NOVELTY_SEARCH.md`; `docs/PRIOR_ART_VERIFIED.md`; `docs/LANDSCAPE.md` | Prior work: per-contribution verdicts; verified record of arXiv:2611.26588; search record of similar work. |
| 8 | `docs/PATENT_SEARCH.md` with `docs/AUDIT_PATENT_SEARCH.md`; `docs/patent/README.md` and the four files it lists | Patent-literature record and the public disclosure of 2026-11-23; the patent preparation package (invention disclosure, evidence index, disclosure timeline, questions for counsel; first edition, unaudited). Not legal advice. |
| 9 | `docs/SELF_REVIEW_02.md` with `docs/FACT_CHECK_LEDGER.md`; `docs/SELF_REVIEW_01.md`; `docs/RESEARCH_PLAN.md` | Repository-wide fact check of 2026-11-24 with its consolidated correction list (Section 9); audit of the first session; original plan. |
| 10 | `docs/GLOSSARY.md` | Definitions. |
| 11 | `artifacts/opentitan_<target>/PROVENANCE.txt` | Commits and rendering of the vendored files. |
| 12 | `docs/EXTRACTION_STUDY.md` with `docs/AUDIT_EXTRACTION.md`; `docs/RESULTS_E10.md` with `docs/AUDIT_E10.md`; `docs/SCALE_PLAN.md` and `docs/RESULTS_SCALE_PILOT.md` with `docs/AUDIT_SCALE_PILOT.md` and `docs/AUDIT_SCALE_PILOT_02.md`; `docs/DESIGN_SOUNDNESS_MATRIX.md` | Extraction and the scale pilot: audited work that is not a conformance result; the ceiling is `docs/AUDIT_E10.md`, Section 9, and `docs/AUDIT_SCALE_PILOT_02.md`, Section 11. The revisions written after these audits (E10 revision 2; scale pilot revision 3) are unaudited. The design of the matrix is unaudited at its present revision. |
| 13 | `bench/STATUS.md` with `bench/AUDIT_01.md`, `AUDIT_02.md`, `AUDIT_03.md`; `paper/README.md` with `paper/AUDIT_02.md`, `AUDIT_03.md` | The benchmark (three audits, each not fit) and the paper (last revision unchecked). Not a source for any claim about a checker. |

An agent assigned to a spec oracle (any target) reads Section 3.3 before opening any other file
and does not follow this reading order: of the items above its access list contains only
`harness/INTERFACE.md` or the `INTERFACE.md` of its target (item 6) and item 10.

## 3. Ground rules

### 3.1 Claims

1. **No result without replay.** A statement about what a checker accepts or rejects is a
   result only after the trace has been replayed through the real, unmodified UVM monitor and
   scoreboard classes. A counterexample from SBY on the checker model alone is a *candidate*.
2. **Three evidence labels.** Every factual statement written into this repository is one of:

   | Label | Meaning | Required with it |
   |---|---|---|
   | verified | Reproduced in this repository. | The command, or `file:line`. |
   | secondhand | Reported by another source; not confirmed here. | The source. |
   | hypothesis | Conjecture; not yet tested. | The test that would decide it. |

3. **Prior-art statements cite the verified record.** Every number and quotation attributed
   to arXiv:2611.26588 is taken from `docs/PRIOR_ART_VERIFIED.md`. Statements about any other
   external work are *secondhand* and cite `docs/LANDSCAPE.md` with the entry's verification
   status.
4. **Scenario scope is stated.** A v1 result is reported as a "config-before-enable" result.
   No claim about the master checker is made from v1 alone (SELF_REVIEW_01, E2).
5. **Status tables are kept true.** A change that completes, breaks or invalidates a component
   updates `RESEARCH.md` Section 4 in the same commit.
6. **E02 is stated with its qualification.** Every sentence that states the E02 finding carries,
   in the same sentence, the audit's qualification: confirmed on the unmodified classes in a
   reduced environment; trigger condition `G >= 5P + 3 + skew`; nearly unreachable by the
   regression; not reproduced in the full dvsim bench (`harness/replay/AUDIT_01.md`, Section 6).
7. **No novelty claim.** No statement that this project is the first of its kind is written
   while a named work remains unread or a named database unsearched (`README.md`, Section 8.4:
   on 2026-11-24, *Beyond Mutation Coverage* is unread in full, and the ACM Digital Library,
   Google Scholar and DBLP are unsearched). Every candidate contribution is "partly
   anticipated" (`docs/AUDIT_NOVELTY_SEARCH.md`, Section 8.3); a contribution sentence is taken
   from `docs/NOVELTY_SEARCH.md`, Section 6.2, and none from its Section 6.3.
8. **Audited standing.** A result that has an audit is stated at the standing the audit gives
   it. The ceiling is the audit's section "claims a paper may make"; where a results document
   and its audit differ, the audit is followed.

### 3.2 The checker port

1. The checker model reproduces the real checker, defects included. Behaviour is never
   "fixed", simplified or made more reasonable in `checker_models/`.
2. Each deviation forced by synthesizability is documented next to the code and is covered by a
   replay comparison against the real classes.
3. The vendored files under `artifacts/` are never edited.

### 3.3 The spec oracle: documentation only

The oracle author derives the oracle from design documentation and from nothing else. The rule
is the same for the four targets. In the lists below `<t>` is the target name (`pwm`, `pattgen`,
`spi_host`, `csrng`) and `<version>` is `master` or `earlgrey_1.0.0`. The lists are exact.

| Target | Oracle directory | Interface file the oracle author reads | Independence log |
|---|---|---|---|
| PWM | `spec/` | `harness/INTERFACE.md` | `spec/INDEPENDENCE_LOG.md` |
| PATTGEN | `spec_pattgen/` | `harness/pattgen/INTERFACE.md` | `spec_pattgen/INDEPENDENCE_LOG.md` |
| SPI Host | `spec_spi_host/` | `harness/spi_host/INTERFACE.md` | `spec_spi_host/INDEPENDENCE_LOG.md` |
| CSRNG | `spec_csrng/` | `harness/csrng/INTERFACE.md` | `spec_csrng/INDEPENDENCE_LOG.md` |

| The oracle author of target `<t>` MAY read | Reason |
|---|---|
| `artifacts/opentitan_<t>/<version>/README.md` | IP specification overview. |
| `artifacts/opentitan_<t>/<version>/doc/theory_of_operation.md` | Functional specification. |
| `artifacts/opentitan_<t>/<version>/doc/programmers_guide.md` | Functional specification. |
| `artifacts/opentitan_<t>/<version>/doc/registers.md` | Register specification. |
| `artifacts/opentitan_<t>/<version>/doc/interfaces.md` | Interface specification. |
| `artifacts/opentitan_<t>/<version>/data/<t>.hjson` | Register description from which `registers.md` is generated. |
| The interface file of the target (table above) | Port list and sampling convention. It contains nothing derived from the RTL or the DV code. |
| The oracle directory of the target, and `tools/trace.py` or `tools/<t>_trace.py` | The author's own deliverable and the trace format. |
| The oracle directory and the oracle audit of another target, as a worked example | Style reference; each such reading is recorded in the independence log. |
| `docs/GLOSSARY.md`, `docs/REPORT_TEMPLATE.md`, this file | Process. |

| The oracle author of target `<t>` MAY NOT read | Reason |
|---|---|
| `artifacts/opentitan_<t>/<version>/rtl/` | Design implementation. |
| `artifacts/opentitan_<t>/<version>/dv/` (all of it, including `dv/README.md` and `dv/tb.sv`) | Checker and testbench. |
| The agent directories under `artifacts/opentitan_<t>/<version>/`: `pwm_monitor/`, `pattgen_agent/`, `spi_agent/`, `csrng_agent/`, `push_pull_agent/` | Checker. |
| `artifacts/opentitan_<t>/<version>/data/<t>_testplan.hjson`, `<t>_sec_cm_testplan.hjson` | Describe what the testbench checks. |
| `artifacts/opentitan_<t>/<version>/doc/checklist.md` | Verification sign-off record. |
| `harness/<t>/INTERFACE_CHECKER.md`, `SCENARIO.md`, `HYPOTHESES.md`, `EFFORT.md` (PATTGEN: `INTERFACE_CHECKER.md`) | Derived from RTL and DV code; state hypotheses about the checker. |
| `checker_models/` (all targets), `harness/replay/`, `harness/replay_<t>/` | Checker ports and replay of the checker. |
| `rtl_harness/` (all targets), `build/`, `third_party/` | RTL, RTL-derived traces, upstream sources. |
| `harness/formal/`, `harness/formal_<t>/`, `harness/formal_matrix/`, `tools/extract/`, `experiments/`, `results/` | Contain or derive from RTL and checker behaviour. |
| `docs/RESEARCH_PLAN.md`, `docs/SELF_REVIEW_*.md`, `MEMORY.md` | Contain observations about the RTL and the scoreboards. |
| `README.md` Section 4, `docs/RESULTS_E*.md`, `docs/AUDIT_E*.md`, every `AUDIT_01.md` other than those of the oracle directories, `docs/TARGET_SURVEY.md`, `docs/PRIOR_ART_VERIFIED.md`, `docs/LANDSCAPE.md`, `docs/NOVELTY_SEARCH.md`, `docs/DESIGN_SOUNDNESS_MATRIX.md`, `docs/EXTRACTION_STUDY.md`, `docs/patent/`, `bench/`, `paper/`, `upstream/` | Contain or derive from RTL and checker behaviour. |

Rules that apply with the lists:

1. Every exposure of an oracle author to a forbidden source is recorded in the independence log
   of that oracle.
2. The second half of the SPI Host `theory_of_operation.md` (from "Design Details") describes the
   implementation. Use of it is logged; it is the main exposure risk of that target
   (`harness/spi_host/EFFORT.md`, Section 2.1, item 5).
3. A requested correction of an oracle is written by the experiment author as a description in
   the results document ("Requested oracle corrections") and is applied only by the oracle
   author under this section.

Known weakness of this control, recorded as fact (SELF_REVIEW_01, M1): the documentation was
written by the RTL authors, and `harness/INTERFACE.md` names the DUT signal behind
`start_cntr`. An oracle is independent of the checker; it is not independent of the design.
An earlgrey verdict is evaluated against the earlgrey documentation (M2); for PWM it also
requires the two oracle parameter sets of `docs/RESULTS_E05.md`, Section 3.1.

### 3.4 Review

1. Every subagent deliverable is examined by an independent checker (a separate agent that did
   not produce it and receives the artifact, not the author's conclusion) before it is used.
2. Every work session ends with a report in the form of `docs/REPORT_TEMPLATE.md`.
3. A review of earlier work is committed as `docs/SELF_REVIEW_NN.md`, numbered consecutively
   (`01` exists). Verdict vocabulary: WRONG, OVERSTATED, UNVERIFIED, VERIFIED, OK.
4. Corrections are made in place and recorded; an earlier error is never silently removed.

### 3.5 Lessons learned

Each rule below was adopted after the event named as its source.

| # | Rule | Source |
|---|---|---|
| L1 | Text returned by a web-summary tool is never quoted as verbatim text; a quotation is written only from text read directly in the primary source. | `docs/PRIOR_ART_VERIFIED.md`, C20; `MEMORY.md`, P17 |
| L2 | A formal run in which any wire is undriven or implicitly declared is void, and `harness/formal/run_conf.sh` enforces this by aborting with exit status 2. | `docs/RESULTS_E03.md`, Section 4 |
| L3 | A formal witness counts as a result only after it has been replayed on the real, unmodified UVM classes. | `docs/RESULTS_E03.md`, Section 3; Section 3.1, rule 1 |
| L4 | An escape or a false alarm on a design version is reported only after the oracle has been calibrated against the unmodified RTL of that version. | `docs/RESULTS_E01.md`, Sections 1 and 6; `bench/VALIDATION.md`, Section 9 |
| L5 | Behaviour on which the specification is silent is never reported as a violation; it is reported in the silent layer (`silent_viol`), separately from `spec_viol`. | `spec/AUDIT_01.md`, Section 4; `docs/RESULTS_E01.md`, Section 5 |
| L6 | Every subagent deliverable receives an independent audit before it is used, and the audit file is committed beside the deliverable as `AUDIT_NN.md`. | `docs/SELF_REVIEW_01.md`, M7; `harness/replay/AUDIT_01.md` |
| L7 | Pushes use the GitHub account `elcruzo` through the repository-local credential helper, and the remote is `elcruzo/uvm-escape`. | Section 8, rule 4; `git remote -v`, 2026-11-23 |
| L8 | An escape counts only if the trace violates the oracle under its default reading, the unmodified RTL of the same version in the same configuration is oracle-clean (baseline-clean), and the replay verdict on the real classes is an acceptance: not a timeout, not `INVALID`, and not race-dependent. | `docs/RESULTS_E05.md`, Section 3.1, rule 2; `bench/STATUS.md`, Section 2 (rule G0); `docs/AUDIT_E08.md`, Section 2; `harness/replay_csrng/AUDIT_01.md`, R5; `harness/replay_spi_host/AUDIT_01.md` |
| L9 | A class is defined by its mechanism, cited with the lines of the original source, and a partition of the search space is written from the specification, never from checker state. | `docs/AUDIT_E05.md`, Section 3.1; `docs/AUDIT_E06.md`, Sections 3.1 and 3.2; `docs/DESIGN_SOUNDNESS_MATRIX.md`, Section 4.1 |
| L10 | No document claims closure, completeness of a class list, or unguided discovery. | `docs/AUDIT_E04.md`, Section 4; `docs/AUDIT_E05.md`, Sections 3.2 and 5 (e); `docs/AUDIT_E06.md`, Sections 3.3 and 7 |
| L11 | A bounded statement is written with its exact configuration space, its depth, its vacuity evidence and its planted-defect control, and names the object it is about (port and translated RTL, or oracle and port). | `docs/AUDIT_E04.md`, Section 4; `docs/RESULTS_E04.md`, Section 7; `docs/RESULTS_E06.md`, Section 3.2.3; `docs/AUDIT_E08.md`, Section 5 |
| L12 | A runner script is never edited while a job started from it is running. | `MEMORY.md`, P41; Section 5, fact 5 |
| L13 | Every tool call that writes scratch uses a private file or directory name, and a validation run never writes into a stored result. | `harness/replay_spi_host/AUDIT_01.md`, header (stored traces re-recorded in place); `harness/formal_spi_host/TWO_INSTANCES_NOTE.txt`; `MEMORY.md`, P38 |
| L14 | A search is not started before the audit of its components has finished, unless the results document records that risk and the component versions of the stored runs. | Commit `d41e9e3`; `docs/AUDIT_E08.md`, Section 7.3 |
| L15 | Text recalled from memory or returned by a summariser is never a citation; a work is cited only at the reading depth recorded for it. | `docs/AUDIT_NOVELTY_SEARCH.md`, Section 5 and correction K10; L1 |
| L16 | A replay run in which a monitor observed nothing is `INVALID`, not an acceptance. | `harness/replay_csrng/README.md`, Section 7 (liveness check); `MEMORY.md`, P28 |
| L17 | A pre-registration (cells, bounds, decision rule) is committed and pushed before the first run of the machine it registers; local file time is not evidence of precedence. | `docs/AUDIT_E09_02.md`, Sections 3.2 and 10 (item 5) |

## 4. Environment

Reference workstation: macOS 26 on arm64, tools from Homebrew.

| Tool | Version | Notes |
|---|---|---|
| Yosys | 0.71 | Host build 0.71+post; container build 0.71+77 (`docs/SELF_REVIEW_02.md`, Section 3, row 7). |
| SymbiYosys (`sby`) | YosysHQ/sby HEAD | No release exists; record the commit when publishing results. |
| Z3 | 4.16.0 | |
| Verilator | 5.050 | 5.0 or later is required (`--binary --timing`). |
| Icarus Verilog | 13.0 | |
| sv2v | 0.0.13 | Required by every product machine with RTL in the loop (`conf_rtl`, `pg_conf_rtl`, `sp_conf_rtl`). Not in the container image; the translation runs on the host. |
| Python | 3.13 | Virtual environment at `.venv`, created by `scripts/setup.sh`. |
| Docker | optional | Image `tapeout-toolchain:20261123`, `linux/arm64` only (`docker/README.md`). `DOCKER=1` runs `sby` in the image; it also provides the solvers yices, bitwuzla and boolector. The Docker VM is shared by all solver containers and its memory limit has killed builds (`bench/STATUS.md`, Section 6, item 6). |

`scripts/setup.sh` writes the versions found on the machine to `build/TOOL_VERSIONS.txt`.

Generated directories, never committed (`.gitignore`): `third_party/`, `build/`, `.venv/`,
`obj_dir/`, `__pycache__/`.

Not reproduced by `scripts/setup.sh`: `third_party/uvm/` and `third_party/regtool-venv/`, which
the replay engines need; the six extracted source trees without git metadata
`third_party/opentitan_{master,eg}_{pattgen,spi_host,csrng}/` (`ls third_party`, 2026-11-24);
and the sources fetched by `rtl_harness/pattgen/fetch_eg_prims.sh`,
`rtl_harness/spi_host/fetch_src.sh`, `rtl_harness/csrng/fetch_rtl.sh` and
`harness/replay_<target>/fetch_base.sh`. They are present on the reference workstation only.
`rtl_harness/csrng/check_drbg.py` needs the Python package `cryptography`, which `.venv` lacks
(`rtl_harness/csrng/README.md`, Section 1).

## 5. Canonical commands

Run from the repository root. Each command of Sections 5.1 and 5.2 was executed on 2026-11-24
with private output names and exited 0, with the exceptions marked "not run" in the last column
of Section 5.2 and four of Section 5.1: `make setup` (verified earlier, SELF_REVIEW_01, U3; not
run while other jobs read `build/ipgen`); `make clean` (not run while other jobs use `build/`);
the E03 instance at depth 40 (run on 2026-11-23, when it reached both covers and then exited 2
because `run_conf.sh` was edited while the job was running; on 2026-11-24 the same command was
run at depth 10 and exited 0); and `validate_rtl_witness.py` (it needs the witnesses of the
depth-40 job).

### 5.1 PWM

| Purpose | Command |
|---|---|
| List targets | `make help` |
| Recreate `third_party/`, `.venv`, `build/ipgen` | `make setup` (runs `bash scripts/setup.sh`) |
| Simulate master RTL, print and save a trace | `make rtl-trace` |
| Simulate earlgrey RTL | `make rtl-trace VARIANT=eg EN_WR_AT=5 CFG="dc_resn=2 dc_a=0x4000 phase_delay=0x4000"` |
| Same, directly | `.venv/bin/python rtl_harness/run_rtl.py --out build/examples/master_trace.txt --variant master --n-cycles 120 --cntr-en-at 8 --en-wr-at 12 dc_resn=3 dc_a=0x8000` |
| Lint the RTL harness | `make lint` and `make lint VARIANT=eg` |
| Replay a trace through the real UVM classes | `python3 harness/replay/replay.py <trace> --version master\|eg [--pwm-en-at N] [--cfg-at N] [--items]` |
| Check the sv2v translation used by `conf_rtl` | `python3 rtl_harness/check_sv2v.py --n 200` |
| Formal search | `[TOP=conf_top\|conf_top2\|conf_rtl] [PARAMS="NAME=value ..."] [SOLVER=z3] [DOCKER=1] harness/formal/run_conf.sh <name> <depth> <model-dir\|live> <defines...>` |
| Formal search, E03 instance | `TOP=conf_rtl PARAMS="MAX_DC_RESN=0" harness/formal/run_conf.sh rtl_m 40 live CHECKER_MASTER PLAIN_ONLY` |
| Validate the witnesses of a `conf_rtl` run | `python3 harness/formal/validate_rtl_witness.py build/formal/<name> master` |
| Remove example traces and Python caches | `make clean` |
| Scan tracked files for machine-specific paths | `python3 tools/scrub_paths.py` (dry run); `--apply`, `--check`, `--list`, `--untracked`, `--include-pending` |

`run_rtl.py` flags:

| Flag | Default | Meaning |
|---|---|---|
| `--out PATH` | required | Trace file. |
| `--variant` | `master` | `master`, `eg`, or a mutant directory name under `rtl_harness/mutants/` (contains replacement `pwm_core.sv` / `pwm_chan.sv` and `base.txt` = `master` or `eg`). 19 mutants are registered (`ls rtl_harness/mutants`, 2026-11-24). |
| `--n-cycles` | 400 | Cycles recorded after reset release. |
| `--cntr-en-at` | 8 | Cycle at which `CFG.CNTR_EN` rises. |
| `--en-wr-at` | 5 | Cycle at which `PWM_EN` takes effect in the core domain (minimum 5). `DUTY_CYCLE`, `BLINK_PARAM`, `PWM_PARAM` and `INVERT` are always written at cycles 1 to 4. A value greater than `--cntr-en-at` reproduces the regression's write order (scenario v2); the default 5 is scenario v1. |
| `key=value` | `tools/trace.py: CFG_DEFAULT` | `clk_div dc_resn en invert phase_delay blink_en htbt_en dc_a dc_b blink_x blink_y`; decimal or `0x` hex. |

Facts about these commands:

1. `make lint` reports four known warnings in `rtl_harness/` (one `PROCASSINIT`, three
   `UNUSEDSIGNAL`) and exits 0. A new warning is a regression.
2. `make clean` leaves `build/ipgen`, `build/rtl_*` and `third_party/` in place because other
   components read them.
3. `make setup` re-renders `build/ipgen/pwm` in place. It is not run while another agent is
   building against `build/ipgen`.
4. The regression's write order (channel enabled after the counter) is obtained with
   `--en-wr-at` greater than `--cntr-en-at`. The default `--en-wr-at 5` is the v1
   "config-before-enable" order.
5. `run_conf.sh` writes `build/formal/<name>.sby` and `build/formal/<name>.out`. Two agents never
   use the same `<name>`. The default top module is `conf_top2`.
   `run_conf.sh` is not edited while a job started from it is running: bash reads a script as it
   executes it, and a job of 2026-11-23 ended with a syntax error for this reason.
6. `run_conf.sh` exits 2 with the message "ABORT: undriven/implicit wire" when the design has an
   undriven or implicitly declared wire. Such a run has no result (Section 3.5, L2).
7. `experiments/e02_late_enable.py` performs 990 replay runs and rewrites
   `results/e02_late_enable.json` and `results/e02_traces/`. It is run only to regenerate E02.
8. `make rtl-trace` accepts `OUT=<path>`. A private path is used whenever other jobs run.
9. `scripts/setup.sh` takes no arguments and ignores any it is given: every invocation,
   including `bash scripts/setup.sh --help`, runs the full setup, re-renders `build/ipgen/pwm`
   and rewrites `build/TOOL_VERSIONS.txt`. It is not invoked in any form while a job reads
   `build/ipgen`. On 2026-11-24 an invocation with `--help` re-rendered 42 files and caused one
   rebuild in another process (`docs/SELF_REVIEW_02.md`, Section 1.5). Open for the lead: an
   argument check in the script.
10. `rtl_harness/check_sv2v.py` writes the shared files `build/sv2v_check/in.txt` and
    `build/rtl_master/last_trace.txt`. Two instances, or one instance beside another caller of
    `run_rtl.run` without `out`, corrupt each other (`docs/SELF_REVIEW_02.md`, Section 9.4,
    item 29; `docs/RESULTS_E05.md`, Section 3.8, I6). It is run alone.
11. `experiments/e05_mutants.py` writes to `results/e05/` whatever `--out` is given
    (`docs/SELF_REVIEW_02.md`, Section 8, row 10).

### 5.2 PATTGEN, SPI Host, CSRNG

Each command was run on 2026-11-24 in the short instance shown. The formal instances are flow
checks at a small depth; their outcomes are not results.

| Target | Purpose | Command | Outcome on 2026-11-24 |
|---|---|---|---|
| PATTGEN | Simulate the RTL, write a trace | `.venv/bin/python rtl_harness/pattgen/run_rtl.py --out <trace> [--variant master\|eg\|<mutant>] --clr-lag 3 --dis-lag 5 prediv=0 len=3 reps=1 data=0xA` | exit 0 |
| PATTGEN | Replay on the real classes | `.venv/bin/python harness/replay_pattgen/replay.py <trace> --version master\|eg [--items]` | `ACCEPT`, 1 item compared |
| PATTGEN | Replay many traces | `.venv/bin/python harness/replay_pattgen/batch.py --version master --jobs 2 --stats <trace> ...` | not run |
| PATTGEN | Check the sv2v translation | `.venv/bin/python rtl_harness/pattgen/check_sv2v.py --variant master\|eg --n 300` | not run |
| PATTGEN | Formal search | `.venv/bin/python harness/formal_pattgen/run_pg.py <name> <depth> pg_conf_rtl\|pg_conf_free [--rtl master\|eg\|<mutant>] [--solver z3\|yices] [-D DEFINE] [-P NAME=VALUE]` | `<name> 12 pg_conf_rtl --rtl master --solver z3`: status `DONE`, exit 0, 25 s |
| PATTGEN | Validate witnesses | `.venv/bin/python harness/formal_pattgen/validate_pg.py build/formal_pattgen/<name> master\|eg` | not run |
| SPI Host | Simulate the RTL, write a trace | `.venv/bin/python rtl_harness/spi_host/run_rtl.py --out <trace> [--variant master\|eg\|<mutant>] cpol=1 cpha=1 clkdiv=1 csnlead=2 dir1=3 n_cmd=2 tx2_at=30` | exit 0 |
| SPI Host | Replay on the real classes | `.venv/bin/python harness/replay_spi_host/replay.py <trace> [--version master\|eg] [--resolutions] [--items]` | `ACCEPT`, 12 items compared |
| SPI Host | Check the sv2v translation | `.venv/bin/python rtl_harness/spi_host/check_sv2v.py --variant master\|eg --n 300` (about 2 minutes) | not run |
| SPI Host | Validation, non-destructive | `.venv/bin/python harness/replay_spi_host/validate.py master\|eg [--limit 8 --no-controls]`; `--record` rewrites the stored traces and is not used outside a regeneration | not run |
| SPI Host | Formal search | `.venv/bin/python harness/formal_spi_host/run_sp.py <name> <depth> sp_conf_rtl\|sp_conf_free [--rtl master\|eg\|<mutant>] [--solver z3\|yices] [-D DEFINE] [-P NAME=VALUE]` | `<name> 8 sp_conf_free --solver z3`: status `DONE`, exit 0, 11 s |
| CSRNG | Simulate the RTL, write a trace | `.venv/bin/python rtl_harness/csrng/run_rtl.py --variant master\|eg\|<mutant> --scenario ins_gen1_gen2_uni\|reseed\|flags\|flags_noforce --out <trace>`; `--random SEED`; `--json <scenario>` | exit 0; 265 lines; `completed` true |
| CSRNG | Replay on the real classes | `python3 harness/replay_csrng/replay.py <trace> [--version master\|eg] [--concretise] [--items]` | `ACCEPT`, 7 items compared |
| CSRNG | Validation | `.venv/bin/python harness/replay_csrng/validate.py master\|eg --out <file>` | not run |
| CSRNG | Formal search (oracle and port, free pins; no RTL) | `.venv/bin/python harness/formal_csrng/run_cs.py <name> <depth> [--version master\|eg] -D Q_<QUERY> [-D A_<ASSUMPTION>] [-V NAME=VALUE]` | `<name> 8 --version master -D Q_ESC`: status `FAIL` (a trace satisfying the query exists; a candidate), exit 0, 48 s |

Facts about these commands:

1. Verdict vocabulary of the replay engines: `ACCEPT`, `REJECT`; in addition `HARNESS_ERROR`
   (PATTGEN, SPI Host) and `TIMEOUT`, `INVALID` (CSRNG). Exit status 0 for a verdict, 2 otherwise.
   Only `ACCEPT` is an acceptance (Section 3.5, L8 and L16).
2. Each runner writes `build/formal_<target>/<name>.json`, declares a run with an undriven or
   implicitly declared wire VOID and exits 2 (L2). `<name>` is unique per job (L13).
3. In `run_cs.py` the status `FAIL` means that the queried trace exists and `PASS` that none
   exists within the depth; one assertion per run.
4. The default solver of `run_pg.py` and `run_sp.py` is yices, which runs in the container image;
   `--solver z3` runs on the host.
5. Builds of one target are serialised by a lock file under `build/` (`pattgen_replay_<version>.lock`,
   `spi_host_build.lock`, `csrng_build.lock`). A rebuild takes about 4 minutes (PATTGEN replay),
   90 s (SPI Host replay) or 100 s to 9 minutes (CSRNG) on the reference workstation.
6. `rtl_harness/csrng/` has no sv2v check: the CSRNG RTL is in no formal machine.
7. The experiment scripts `experiments/e04_*.py` to `e09_*.py` rewrite stored results and are
   run only to regenerate a results document.

## 6. Trace format and sampling convention

The binding definition is `harness/INTERFACE.md`; the reference implementation is
`tools/trace.py`. Summary:

1. A trace file has `key=value` configuration lines, a line `---`, then one line per core-clock
   cycle after reset release.
2. Each cycle line is `<cntr_en> <start_cntr> <pwm> [<en>]`. `rtl_harness/trace_tb.sv` writes
   all four columns. Scenario v2 adds `<en_tl>`, which marks the cycle at which the scoreboard
   observes the `PWM_EN` write (`harness/INTERFACE.md`, section "v2"). The trace formats of the
   other targets are separate: `harness/pattgen/INTERFACE.md` with `tools/pattgen_trace.py`,
   `harness/spi_host/INTERFACE.md` with `tools/spi_host_trace.py`, and
   `harness/csrng/INTERFACE.md` with `tools/csrng_trace.py` (tag-level and concrete traces;
   `harness/replay_csrng/replay.py --concretise`, `--label`).
3. Line *i* holds the values **during** core-clock cycle *i*. A synchronous model reads line *i*
   at the rising edge that ends cycle *i*. No component adds a delay register for `pwm` or
   `start_cntr`.

Every PWM component that reads or writes traces uses `tools/trace.py` and is checked against
this convention (SELF_REVIEW_01, U5). The sampling convention of each other target was settled
by execution and is recorded in `harness/replay_pattgen/SAMPLING.md`,
`harness/replay_spi_host/SETTLED.md` and `harness/replay_csrng/SETTLED.md`. A trace whose
replay verdict depends on the order of same-time-step events is flagged race-dependent and is
not counted (Section 3.5, L8).

## 7. Directory ownership

Date of this table: 2026-11-24, second refresh (`git log` to `e616213`). "Delivered" means handed over and usable; "audited" names the
audit file. A path marked **in progress** is being written by another agent on this date: it is
not edited by anyone else, and a path marked "do not read" is not read either.

### 7.1 Delivered

| Path | Content | Owner | Status | Access for other agents |
|---|---|---|---|---|
| `spec/`, `spec_pattgen/`, `spec_spi_host/`, `spec_csrng/` | The four documentation-only oracles, revision 2: `requirements.md`, `ambiguities.md`, `silent_defaults.md`, SystemVerilog oracle, Python model, `INDEPENDENCE_LOG.md`, `AUDIT_01.md`. | Oracle agent of the target | Delivered. Revision 1 audited (`AUDIT_01.md` in each: fit with listed corrections); no audit of revision 2 is recorded. | Read. Edit only by the oracle agent under Section 3.3; an experiment author writes a requested correction into the results document. |
| `checker_models/` (top level, `xcheck/`), `checker_models/pattgen/`, `checker_models/spi_host/`, `checker_models/csrng/` | Ports of the monitors and scoreboards of both versions in SystemVerilog and Python; `FIDELITY.md`; `xcheck/`. | Checker-port agent of the target | Delivered, audited (`AUDIT_01.md` in each: fit with listed corrections); corrections committed. | Read, except oracle authors. Edit only with a replay comparison (Section 3.2). |
| `harness/replay/`, `harness/replay_pattgen/`, `harness/replay_spi_host/`, `harness/replay_csrng/` | Replay of traces through the real UVM classes: `replay.py`, `batch.py`, `validate.py`, `validation/`, `patches/`. | Replay agent of the target | Delivered, audited (`AUDIT_01.md` in each); corrections committed. | Read and run, except oracle authors. Do not edit. A validation run does not write into `validation/`. |
| `harness/INTERFACE.md`; `harness/pattgen/`, `harness/spi_host/`, `harness/csrng/` | Shared contracts: `INTERFACE.md` (readable by the oracle author); `INTERFACE_CHECKER.md`, `SCENARIO.md`, `HYPOTHESES.md`, `EFFORT.md` (checker side). | Lead | Done. | Read, subject to Section 3.3. Change only with the lead's agreement; a change invalidates the oracle, the ports and the replay engine. |
| `harness/formal/` | PWM product machines `conf_top.sv`, `conf_top2.sv`, `conf_rtl.sv`; `run_conf.sh`, `run_unsound.sh`; witness validators. | Lead | Delivered; backs E03, E04, E05. | Read and run with a unique job name. Do not edit: the scripts back results documents. |
| `harness/formal_pattgen/`, `harness/formal_csrng/` | Product machines, runners, mutant generators and witness validators of E06 and E08. | Experiment agent | Delivered; back E06 and E08 (revision 2). | Read and run with a unique job name. Do not edit. |
| `harness/formal_spi_host/`, `experiments/e07_*.py`, `results/e07/`, `rtl_harness/spi_host/mutants/e07_*`, `docs/RESULTS_E07.md`, `docs/AUDIT_E07.md` | E07: SPI Host product machines, runner, stages, mutants, results document and its audit. | E07 agent; E07 auditor | Delivered. Revision 1 audited (`docs/AUDIT_E07.md`: 9 confirmed, 15 with qualification, 3 refuted); revision 2 (commit `32fd231`) not re-audited. Moved here from Section 7.2 on 2026-11-24. | Read. `run_sp.py` may be run with a unique job name. Do not edit: the files back a results document. |
| `docs/RESULTS_E08.md`, `docs/AUDIT_E08.md` | E08 revision 2 and its audit (`147fc46`, `b57fa12`). | E08 agent; E08 auditor | Delivered; revision 2 unaudited. Moved here from Section 7.2 on 2026-11-24. | Read. Edit only to correct, recording the correction. |
| `harness/formal_matrix/`, `experiments/e09_*.py`, `results/e09/`, `docs/DESIGN_SOUNDNESS_MATRIX.md`, `docs/RESULTS_E09.md`, `docs/AUDIT_E09.md`, `docs/AUDIT_E09_02.md` | E09: per-requirement soundness matrix; machines `pg_matrix`, `pg_grid`, `pwm_matrix`; registration `results/e09/PREREG_GRID.md`; two audits. | E09 agent; E09 auditors | Revision 3 delivered (commit `1e5e43a`); audited at revisions 1 and 2; revision 3 has no independent check. Ablations and the earlgrey re-run NOT RUN. Moved here from Section 7.2 on 2026-11-24. | Read. Do not edit. A stage record or witness file is written under a revision-specific name and never over a stored one (L13); a further grid run needs a registration committed and pushed first (L17). |
| `tools/extract/`, `results/extraction/`, `docs/EXTRACTION_STUDY.md`, `docs/AUDIT_EXTRACTION.md`, `docs/RESULTS_E10.md`, `docs/AUDIT_E10.md` | Extraction study and E10: generator, lowering to SystemVerilog, differential tests; two audits. | Extraction agent; auditors | Study and stage 1 audited; revision 2 of `docs/RESULTS_E10.md` (commit `bfd9fb8`) unaudited; stage 2 incomplete (six of eight registered criteria incomplete or not run for lack of disk). Moved here from Section 7.2 on 2026-11-24. | Read. Do not edit. Not a source for any claim beyond `docs/AUDIT_E10.md`, Section 9. |
| `rtl_harness/` (top level), `rtl_harness/pattgen/`, `rtl_harness/spi_host/`, `rtl_harness/csrng/`; `mutants/` in each | Verilator wrappers, testbenches, `run_rtl.py`, `check_sv2v.py`, registered mutants. | Lead (PWM); infrastructure agent of the target | Delivered. | Read and run, except oracle authors. Run `make lint` after any change at the top level. A mutant that backs a results document is not edited. |
| `experiments/e01_*.py` to `e06_*.py`, `e08_csrng.py` | Scripts that back a results document. (`e07_*.py` and `e09_*.py`: rows above.) | Lead; experiment agent | Done. | Read. Do not edit. |
| `results/` except `results/scale_pilot/` (Section 7.2) | Stored outputs: `e01_*.json`, `e02_*`, `e03/` to `e09/`, `extraction/`, `nightly/`. | Lead | Recorded. | Read. Never edit by hand; files are written by the experiment scripts. A validation or re-validation run never writes into a stored result (L13; breached once in `results/e09/` and repaired, `docs/AUDIT_E09_02.md`, Section 8.3). Exception: `tools/scrub_paths.py`, which replaces path prefixes only and verifies the parsed content. |
| `tools/` except `tools/extract/` (row above), `tools/scale/` (Section 7.2) | `trace.py`, `pattgen_trace.py`, `spi_host_trace.py`, `csrng_trace.py`, `vcd2trace.py`, `scrub_paths.py`, `landscape_queries.txt`. | Lead | Done. | Read; edit only compatibly. |
| `scripts/` | `setup.sh`. | Lead | Done, verified. | Read and edit; re-verify in an empty directory after any change. |
| `docker/` | `Dockerfile`, `run.sh`, smoke jobs, `VALIDATION.md`. | Toolchain agent | Delivered, validated (`docker/VALIDATION.md`). | Read and run. A change to the Dockerfile requires a new image tag and a new validation record. |
| `upstream/` | `FILED.md`, `ISSUE_FILED.md`, `COMMENT_01_FILED.md`, `COMMENT_02_FILED.md` (records of text already published), `COMMENT_02_DRAFT_superseded.md`, `ISSUE_DRAFT.md`, `CHECKLIST.md`, `repro/`, `fix_eval/`. | Lead and owner | Filed on 2026-11-23 (US Eastern): issue `lowRISC/opentitan#32615` with a public gist; follow-up comment 1 the same day; follow-up comment 2, a correction of comment 1, posted on the owner's instruction at 2026-11-24T13:03:06Z; no maintainer response recorded. Correction of 2026-11-24: this row stated that the correction awaited the owner's decision. | Read. `ISSUE_FILED.md`, `COMMENT_01_FILED.md` and `COMMENT_02_FILED.md` are never edited. Nothing is filed, posted or sent upstream by an agent without the owner's instruction. |
| `artifacts/` | Vendored OpenTitan files of the four targets. | Upstream | Pinned. | Read only (subject to 3.3). Never edit. |
| `docs/patent/` (`README.md`, `INVENTION_DISCLOSURE.md`, `EVIDENCE_INDEX.md`, `DISCLOSURE_TIMELINE.md`, `QUESTIONS_FOR_COUNSEL.md`), `docs/PATENT_SEARCH.md`, `docs/AUDIT_PATENT_SEARCH.md` | Patent preparation package and the search record behind it. Not legal advice. The package records that the company site serves general statements touching the dead-check concept and that undeployed site pages would publish several concepts (`DISCLOSURE_TIMELINE.md`, Section 6 and planned act A), and the public act of 2026-11-24T13:03:06Z (its Section 6a). | Patent agent; owner | Package: first edition, committed in `95ce25a` (the first refresh of 2026-11-24 stated "uncommitted"), unaudited. Search record and its audit: delivered. Moved here from Section 7.2 on 2026-11-24. | Read. Do not edit; a new public act is added as a dated factual entry by an agent the lead assigns. Not readable by oracle authors. Nothing in it is published or deployed by an agent. |
| `docs/FACT_CHECK_LEDGER.md`, `docs/SELF_REVIEW_02.md`, `docs/PRODUCT_OPTIONS.md` | Repository-wide fact check with its ledger; product options analysis (`1a68923`; not audited; not a result). | Fact-check agent; product agent | Delivered on 2026-11-24. The correction list of the fact check (Section 9) is applied by the owner of each file; its state outside the top-level documents and `upstream/` is not checked. Moved here from Section 7.2 on 2026-11-24. | Read. Do not edit. |
| `docs/` except the rows above and the paths of Section 7.2 | Results E01 to E06 with their audits, plan, self-review, prior-art, novelty and patent-search records with their audits, landscape, target survey, evidence note, glossary, naming, report template, `SCRUB_PENDING.md`. | Lead | n/a | Add files; edit existing files only to correct them, recording the correction. |
| `third_party/`, `build/`, `.venv/` | Generated. | n/a | n/a | Never commit. `build/formal*/` are shared: use unique job names (L13). |

### 7.2 In progress on 2026-11-24: do not edit

State at the second refresh of 2026-11-24. The rows for E07, E08, E09, the extraction study, the
patent package, the fact check and the product options were moved to Section 7.1 when the work
was delivered; their paths remain closed to edits by other agents.

| Path | Work | Owner | Status | Access for other agents |
|---|---|---|---|---|
| `bench/` | ScoreboardBench. | Benchmark agent | Fifth edition (commit `98e7ad4`). Three independent audits, each not fit (`bench/AUDIT_01.md`, `AUDIT_02.md`, `AUDIT_03.md`). After the third: F1 and F3 on PWM and F4 suspended; corrections applied to the remaining families (40 public, 18 hidden instances), not re-audited; two tests written and not executed; no agent evaluated. Open: the oracle decisions of `bench/STATUS.md`, Section 4, and a fourth audit. | Read. **Do not edit.** |
| `tools/scale/`, `docs/SCALE_PLAN.md`, `docs/RESULTS_SCALE_PILOT.md`, `results/scale_pilot/`; audits `docs/AUDIT_SCALE_PILOT.md`, `docs/AUDIT_SCALE_PILOT_02.md`; data directory `../uvm-escape-data/` outside the repository | Scale campaign: pilot of a tool-labelled mutant corpus on PWM and PATTGEN. | Scale agent; auditors | Pilot audited at revisions 1 and 2; second audit: fit after 13 listed corrections. Revision 3 (commit `e616213`, 2026-11-24 17:02 -0500) applies them by re-labelling the stored traces and is unaudited; the batch driver `run_stage_1e5.sh` has never been run; the 10^5-record stage is neither pre-registered nor started. | Read. **Do not edit.** A number of revision 3 is not a source for any claim until it is audited; the ceiling is `docs/AUDIT_SCALE_PILOT_02.md`, Section 11. The audits are not edited by the scale agent. |
| `paper/` | `main.tex`, `main_conf.tex`, `refs.bib`, `check_quotes.py`, `main.pdf`, `main_conf.pdf`, `README.md`, `AUDIT_01.md`, `AUDIT_02.md`, `AUDIT_03.md`. | Paper agent; paper auditors | Revision after `paper/AUDIT_03.md` (commit `23dd62b`; full version 72 pages, conference-length version with an 11-page body); that round of corrections has no independent check; not submission-ready. Its standing of E09, the scale pilot and the benchmark predates their latest audits. | Read. Edit only by the paper agent; rules in `paper/README.md`. |
| `README.md`, `AGENTS.md`, `MEMORY.md`, `llms.txt`, `docs/GLOSSARY.md`, `CONTRIBUTING.md` | Top-level documents. | Lead | `README.md`, `AGENTS.md`, `MEMORY.md` and `llms.txt` refreshed twice on 2026-11-24 (second refresh: `git log` to `e616213`); `docs/GLOSSARY.md` and `CONTRIBUTING.md` at the first refresh. | Edit only by the lead or a documentation agent assigned by the lead. |

The restriction "do not read" that applied to each oracle, port and replay directory while it
was being written was lifted when the directory was handed over for independent audit. It
remains in force for oracle authors (Section 3.3).

## 8. Commit and push conventions

1. Subagents do not commit or push. The lead commits.
2. Commits are small, one logical change each, with an imperative subject that states what
   changed and, for corrections, what was wrong.
3. Never commit `third_party/`, `build/`, `.venv/`, `obj_dir/` or Python caches. Never commit
   credentials.
4. Pushes go to `origin`, which is `https://github.com/elcruzo/uvm-escape.git`, as the GitHub
   account `elcruzo`. The repository-local git
   configuration (`.git/config`, not versioned) sets `user.name=elcruzo` and a credential
   helper for `https://github.com` that obtains the token from
   `command gh auth token --hostname github.com --user elcruzo`. Use `command gh`: the
   interactive shell wraps `gh`.
5. No force-push to `main`. No history rewriting after a push.
6. A commit that adds or changes a result also updates the `RESEARCH.md` status table and
   `MEMORY.md`. Subagents do not edit these two files: a subagent's report states, under
   "Open items", the exact rows to change, and the lead applies them in the commit that carries
   the result. None of the seven result commits between `abfa32b` and `d1dc4a0` did so
   (`docs/SELF_REVIEW_02.md`, Section 8, row 1).

## 9. Writing standard

This standard applies to every document, report, commit message and code comment.

1. **Register.** Write as a university professor writes lecture notes: structured, declarative,
   complete.
2. **Structure.** Numbered sections, consistent heading levels, tables wherever the content is
   tabular, numbered lists for sequences and enumerations.
3. **Declarative statements.** State what is the case. No hedging preambles, apologies,
   self-justification or defensive qualification.
4. **Limitations as facts.** State limitations and open items plainly: "Not yet established:
   ...", "Status: in progress", "Not checked: ...". They are facts about the work, not
   disclaimers.
5. **Truthfulness.** Nothing unfinished is presented as finished. No invented numbers. No
   claimed findings without evidence (Section 3.1). No badges for things that do not exist.
6. **Completeness.** Document everything a reader needs to reproduce the statement: command,
   path, version, date.
7. **Vocabulary.** Use the terms of `docs/GLOSSARY.md`. No hype words, no profanity.
8. **Dates.** ISO format (YYYY-MM-DD).
9. **Reports.** Follow `docs/REPORT_TEMPLATE.md`: 1. Objective, 2. Work performed,
   3. Results (with evidence and commands), 4. Corrections to earlier claims, 5. Open items,
   6. Next steps.

## 10. Disk space

1. The reference workstation had 6.5 GiB free at 2026-11-24 17:00 local time (`df -h .`), 99% of
   the volume in use. At the first refresh of that date it had 7.5 GiB free, and the figure had
   moved between 7.5 and 11 GiB while formal jobs ran. During the day it fell below 4 GiB at
   about 10:55, stood at 28 GiB after the machine restart of about 11:03
   (`docs/AUDIT_E10.md`, Section 1.3), and fell to 1.5 GiB and then to 186 MiB between 14:40 and
   15:15 (`docs/RESULTS_E10.md`, Section 9). On 2026-11-23 it had 19 GiB free. Check `df -h .`
   before any clone, build or container pull, and again while a long job runs: the free figure
   falls without any file being written by the job when the system's swap grows under memory
   pressure (secondhand: the lead's account of the 186 MiB event; `MEMORY.md`, P69). The stop
   limit of a job is a figure of free disk measured with that growth included.
2. Clone upstream repositories sparse and blob-filtered, as `scripts/setup.sh` does. A full
   OpenTitan clone is not made.
3. Remove temporary clones and scratch copies in the same session.
4. Sizes on the reference workstation at 2026-11-24 17:00 (`du -sh build third_party .venv`):
   `build/` 3.1 GB, `third_party/` 119 MB, `.venv/` 28 MB; at the first refresh of that date
   `build/` was 3.3 GB. On 2026-11-23: `build/` 388 MB, `third_party/` 112 MB. The container
   image occupies 1.49 GB in the image store (`docker images`, 2026-11-24) and 1.10 GB as
   unpacked layers (`docs/SELF_REVIEW_02.md`, Section 6, row 11).
5. `build/` holds one Verilator build per RTL variant and per mutant, one per replay engine and
   version, the formal work directories and the scratch of each audit (`build/audit_*`). Remove
   the scratch of a finished job in the same session; do not remove a directory another job reads.

## 11. Session checklist

1. Read `MEMORY.md` and the `RESEARCH.md` status table.
2. Confirm the directory assignment (Section 7) and, for oracle work, the access list
   (Section 3.3).
3. Do the work; label every statement (Section 3.1).
4. Run `make lint` after any change under `rtl_harness/`. Replay every formal witness before
   reporting it (Section 3.5, L3), and apply L8 to L11 to every escape, class and bounded
   statement.
5. Use private names for every scratch file and job (L13); remove the scratch at the end.
6. Update the `RESEARCH.md` status table and `MEMORY.md`.
7. Return a report in the form of `docs/REPORT_TEMPLATE.md`.
