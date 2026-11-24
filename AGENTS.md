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

First target: OpenTitan PWM at two pinned commits (`master`, `earlgrey_1.0.0`). Second target,
in progress: OpenTitan PATTGEN. Later targets, not started: OpenTitan SPI Host and CSRNG; then
FeSens openTPU as a secondary case study.

Current state (2026-11-23): the oracle (revision 2, two verdict layers), the checker ports, the
replay engine on the real UVM classes, the container image and the product machines `conf_top2`
and `conf_rtl` are delivered. Three results are recorded: E01 (calibration of the oracle against
the master RTL), E02 (a false alarm of the master PWM scoreboard, confirmed with qualification)
and E03 (the formal search finds that class unguided). In progress: closure of the PWM
scoreboards in both directions (E04, E05), PATTGEN, and the audit of the benchmark grader. The
authoritative status is `README.md`, Section 4.

## 2. Reading order

| Order | File | Content |
|---|---|---|
| 1 | `README.md` | Overview, status table, quickstart. |
| 2 | `MEMORY.md` | Decisions with reasons, known pitfalls, open questions. |
| 3 | `docs/RESULTS_E01.md`, `docs/RESULTS_E02.md`, `docs/RESULTS_E03.md` | The recorded results, with scope and qualifications. |
| 4 | `harness/replay/AUDIT_01.md`, `spec/AUDIT_01.md`, `checker_models/AUDIT_01.md` | The independent audits. |
| 5 | `docs/RESEARCH_PLAN.md` | Question, method, fidelity chain, success criteria (original plan). |
| 6 | `docs/SELF_REVIEW_01.md` | Audit of the first session: errors, unverified assumptions, weaknesses. |
| 7 | `harness/INTERFACE.md` | Port list, scenario, queries, sampling convention. |
| 8 | `docs/GLOSSARY.md` | Definitions. |
| 9 | `docs/PRIOR_ART_VERIFIED.md`, `docs/LANDSCAPE.md` | Prior art: verified record of arXiv:2611.26588; search record of similar work. |
| 10 | `artifacts/opentitan_pwm/PROVENANCE.txt` | Commits and rendering of the vendored files. |

An agent assigned to a spec oracle (PWM or PATTGEN) reads Section 3.3 before opening any other
file and does not follow this reading order: items 2 to 6 and 9 are outside its access list.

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
   updates `README.md` Section 4 in the same commit.
6. **E02 is stated with its qualification.** Every sentence that states the E02 finding carries,
   in the same sentence, the audit's qualification: confirmed on the unmodified classes in a
   reduced environment; trigger condition `G >= 5P + 3 + skew`; nearly unreachable by the
   regression; not reproduced in the full dvsim bench (`harness/replay/AUDIT_01.md`, Section 6).
7. **No novelty claim.** No statement that this project is the first of its kind is written
   until the two unread items named in `README.md`, Section 8.3, have been read.

### 3.2 The checker port

1. The checker model reproduces the real checker, defects included. Behaviour is never
   "fixed", simplified or made more reasonable in `checker_models/`.
2. Each deviation forced by synthesizability is documented next to the code and is covered by a
   replay comparison against the real classes.
3. The vendored files under `artifacts/` are never edited.

### 3.3 The spec oracle: documentation only

The oracle author derives the oracle from design documentation and from nothing else. The
lists below are exact.

| The oracle author MAY read | Reason |
|---|---|
| `artifacts/opentitan_pwm/<version>/README.md` | IP specification overview. |
| `artifacts/opentitan_pwm/<version>/doc/theory_of_operation.md` | Functional specification. |
| `artifacts/opentitan_pwm/<version>/doc/programmers_guide.md` | Functional specification. |
| `artifacts/opentitan_pwm/<version>/doc/registers.md` | Register specification. |
| `artifacts/opentitan_pwm/<version>/doc/interfaces.md` | Interface specification. |
| `artifacts/opentitan_pwm/<version>/data/pwm.hjson` | Register description from which `registers.md` is generated. |
| `harness/INTERFACE.md` | Port list and sampling convention. |
| `docs/GLOSSARY.md`, `docs/REPORT_TEMPLATE.md`, this file | Process. |

| The oracle author MAY NOT read | Reason |
|---|---|
| `artifacts/opentitan_pwm/<version>/rtl/` | Design implementation. |
| `artifacts/opentitan_pwm/<version>/dv/` (all of it, including `dv/README.md` and `dv/tb.sv`) | Checker and testbench. |
| `artifacts/opentitan_pwm/<version>/pwm_monitor/` | Checker. |
| `artifacts/opentitan_pwm/<version>/data/pwm_testplan.hjson`, `pwm_sec_cm_testplan.hjson` | Describe what the testbench checks. |
| `artifacts/opentitan_pwm/<version>/doc/checklist.md` | Verification sign-off record. |
| `checker_models/`, `harness/replay/` | Checker port and replay of the checker. |
| `rtl_harness/`, `build/`, `third_party/` | RTL, RTL-derived traces, upstream sources. |
| `docs/RESEARCH_PLAN.md`, `docs/SELF_REVIEW_01.md`, `MEMORY.md` | Contain observations about the RTL and the scoreboards. |
| `README.md` Section 4, `docs/RESULTS_E*.md`, every `AUDIT_01.md` other than `spec/AUDIT_01.md`, `docs/TARGET_SURVEY.md`, `docs/PRIOR_ART_VERIFIED.md`, `docs/LANDSCAPE.md`, `harness/formal/`, `experiments/`, `results/`, `bench/`, `paper/`, `upstream/` | Contain or derive from RTL and checker behaviour. |

The same rule applies to PATTGEN with `artifacts/opentitan_pattgen/` in place of
`artifacts/opentitan_pwm/` and `pattgen` in place of `pwm` in the file names. The PATTGEN oracle
author may read `harness/pattgen/INTERFACE.md` and may not read
`harness/pattgen/INTERFACE_CHECKER.md`, `checker_models/pattgen/`, `rtl_harness/pattgen/` or
`harness/replay_pattgen/` (`harness/pattgen/INTERFACE.md`, header). Every exposure of an oracle
author to a forbidden source is recorded in the oracle's independence log
(`spec/INDEPENDENCE_LOG.md` for PWM).

Known weakness of this control, recorded as fact (SELF_REVIEW_01, M1): the documentation was
written by the RTL authors, and `harness/INTERFACE.md` names the DUT signal behind
`start_cntr`. The oracle is independent of the checker; it is not independent of the design.
An earlgrey verdict involving 0% or 100% duty is evaluated against the earlgrey documentation
(M2).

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

## 4. Environment

Reference workstation: macOS 26 on arm64, tools from Homebrew.

| Tool | Version | Notes |
|---|---|---|
| Yosys | 0.71 | |
| SymbiYosys (`sby`) | YosysHQ/sby HEAD | No release exists; record the commit when publishing results. |
| Z3 | 4.16.0 | |
| Verilator | 5.050 | 5.0 or later is required (`--binary --timing`). |
| Icarus Verilog | 13.0 | |
| sv2v | 0.0.13 | Required by `TOP=conf_rtl` in `harness/formal/run_conf.sh`. Not in the container image; the translation runs on the host. |
| Python | 3.13 | Virtual environment at `.venv`, created by `scripts/setup.sh`. |
| Docker | optional | Image `tapeout-toolchain:20261123`, `linux/arm64` only (`docker/README.md`). `DOCKER=1` runs `sby` in the image; it also provides the solvers yices, bitwuzla and boolector. |

`scripts/setup.sh` writes the versions found on the machine to `build/TOOL_VERSIONS.txt`.

Generated directories, never committed (`.gitignore`): `third_party/`, `build/`, `.venv/`,
`obj_dir/`, `__pycache__/`.

Not reproduced by `scripts/setup.sh`: `third_party/uvm/` and `third_party/regtool-venv/`, which
the replay engine needs, and the PATTGEN clones `third_party/opentitan_master_pattgen/` and
`third_party/opentitan_eg_pattgen/`. They are present on the reference workstation only.

## 5. Canonical commands

Run from the repository root. Each command below was executed on 2026-11-23 and exited 0, with
two exceptions. `make setup` was verified earlier (SELF_REVIEW_01, U3) and is not run while other
jobs read `build/ipgen`. The E03 instance of the formal search reached both covers and then
exited 2 because `run_conf.sh` was edited while the job was running (`README.md`, Section 5.6);
the same command at depth 10 exited 0.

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

`run_rtl.py` flags:

| Flag | Default | Meaning |
|---|---|---|
| `--out PATH` | required | Trace file. |
| `--variant` | `master` | `master`, `eg`, or a mutant directory name under `rtl_harness/mutants/` (contains replacement `pwm_core.sv` / `pwm_chan.sv` and `base.txt` = `master` or `eg`). No mutant is registered yet. |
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

## 6. Trace format and sampling convention

The binding definition is `harness/INTERFACE.md`; the reference implementation is
`tools/trace.py`. Summary:

1. A trace file has `key=value` configuration lines, a line `---`, then one line per core-clock
   cycle after reset release.
2. Each cycle line is `<cntr_en> <start_cntr> <pwm> [<en>]`. `rtl_harness/trace_tb.sv` writes
   all four columns. Scenario v2 adds `<en_tl>`, which marks the cycle at which the scoreboard
   observes the `PWM_EN` write (`harness/INTERFACE.md`, section "v2"). The PATTGEN trace format is
   separate: `harness/pattgen/INTERFACE.md` and `tools/pattgen_trace.py`.
3. Line *i* holds the values **during** core-clock cycle *i*. A synchronous model reads line *i*
   at the rising edge that ends cycle *i*. No component adds a delay register for `pwm` or
   `start_cntr`.

Every component that reads or writes traces uses `tools/trace.py` and is checked against this
convention (SELF_REVIEW_01, U5).

## 7. Directory ownership

Date of this table: 2026-11-23. "Delivered" means handed over and usable; "audited" names the
audit file.

| Path | Content | Owner | Status | Access for other agents |
|---|---|---|---|---|
| `spec/` | PWM spec oracle, revision 2: `requirements.md`, `ambiguities.md`, `silent_defaults.md`, `pwm_spec_oracle.sv`, `pwm_spec_model.py`, `INDEPENDENCE_LOG.md`. Outputs `spec_viol`, `req_viol`, `silent_viol`, `silent_id`, `exp_pwm`, `exp_valid`. | Oracle agent | Delivered. Revision 1 audited (`spec/AUDIT_01.md`); no audit of revision 2 is recorded. | Read. Edit only by the oracle agent under Section 3.3. |
| `checker_models/` (top level, `xcheck/`) | Ports of the `master` and `earlgrey_1.0.0` PWM monitors and scoreboards in SystemVerilog and Python; `FIDELITY.md`. Outputs `chk_err`, `n_compared`, `n_ignored`, `item_valid`. | Checker-port agent | Delivered, audited (`checker_models/AUDIT_01.md`). | Read, except oracle authors. Edit only with a replay comparison (Section 3.2). |
| `harness/replay/` | Replay of traces through the real, unmodified PWM UVM classes: `replay.py`, `validate.py`, `validation/`. | Replay agent | Delivered, audited (`harness/replay/AUDIT_01.md`). | Read and run, except oracle authors. Do not edit. |
| `harness/formal/` | Product machines `conf_top.sv` (v1), `conf_top2.sv` (v2, free pin), `conf_rtl.sv` (v2, real RTL in the loop); `run_conf.sh`, `run_unsound.sh`; witness validators. | Lead | Delivered; under change for E04 and E05. | Read and run with a unique job name. **Do not edit while E04 and E05 are in progress.** |
| `harness/INTERFACE.md` | Shared PWM contract. | Lead | Done. | Read. Change only with the lead's agreement; a change invalidates the oracle, the ports and the replay engine. |
| `experiments/` | `e01_rtl_vs_oracle.py`, `e01b_triage_enable.py`, `e02_late_enable.py`; `e04_scout.py`, `e05_eg_baseline.py` in progress. | Lead | E01, E02 done; E04, E05 in progress. | Read. Do not edit a script that backs a results document. |
| `results/` | Stored outputs: `e01_*.json`, `e02_late_enable.json`, `e02_traces/`, `e03/`; `e04/`, `e05/` in progress. | Lead | E01 to E03 recorded; `e04/`, `e05/` in progress. | Read. Never edit by hand; files are written by the experiment scripts. **Do not touch `e04/`, `e05/`.** |
| `rtl_harness/` (top level) | Verilator wrapper, testbench, `run_rtl.py`, `check_sv2v.py`, lint waivers. No PWM mutant is registered. | Lead | Done. | Read and edit; run `make lint` after any change. |
| `tools/` | `trace.py`, `vcd2trace.py`, `pattgen_trace.py`, `landscape_queries.txt`. | Lead | Done. | Read; edit only compatibly. |
| `scripts/` | `setup.sh`. | Lead | Done, verified. | Read and edit; re-verify in an empty directory after any change. |
| `docker/` | `Dockerfile`, `run.sh`, smoke jobs, `VALIDATION.md`. | Toolchain agent | Delivered, validated (`docker/VALIDATION.md`). | Read and run. A change to the Dockerfile requires a new image tag and a new validation record. |
| `upstream/` | `ISSUE_DRAFT.md`, `CHECKLIST.md`, `repro/`, `fix_eval/`. | Lead and owner | Drafted, not filed. | Read. Nothing is filed, posted or sent upstream by an agent. |
| `bench/` | ScoreboardBench: `DESIGN.md`, `STATUS.md`, `VALIDATION.md`, `NAMING.md`, `tasks/`, `graders/grade.py`, `validation/`. | Benchmark agent | Graders validated; independent audit in progress (`bench/AUDIT_01.md`, not yet delivered); no agent evaluated. | Read. **Do not edit during the audit.** |
| `paper/` | `main.tex`, `refs.bib`, `check_quotes.py`, `main.pdf`, `README.md`. | Paper agent | First draft with marked gaps. | Read. Edit only by the paper agent; rules in `paper/README.md`, Section 3. |
| `spec_pattgen/` | PATTGEN documentation-only oracle. | PATTGEN oracle agent | **In progress.** Not audited. | **Do not read. Do not edit.** |
| `checker_models/pattgen/` | PATTGEN checker ports. | PATTGEN checker-port agent | **In progress.** Not audited. | **Do not read. Do not edit.** |
| `rtl_harness/pattgen/` | PATTGEN RTL harness. | PATTGEN infrastructure agent | **In progress.** | **Do not read. Do not edit.** |
| `harness/replay_pattgen/` | Replay through the real PATTGEN UVM classes. | PATTGEN infrastructure agent | **In progress.** Not audited. | **Do not read. Do not edit.** |
| `harness/pattgen/` | `INTERFACE.md` (shared, readable by the oracle author), `INTERFACE_CHECKER.md` (checker side). | Lead | Done (v1). | Read, subject to Section 3.3. Change only with the lead's agreement. |
| `artifacts/` | Vendored OpenTitan PWM and PATTGEN files. | Upstream | Pinned. | Read only (subject to 3.3). Never edit source files. |
| `docs/` | Results, plan, self-review, prior-art records, landscape, target survey, glossary, naming, report template. | Lead | n/a | Add files; edit existing files only to correct them, recording the correction. |
| `third_party/`, `build/`, `.venv/` | Generated. | n/a | n/a | Never commit. `build/formal/` is shared: use unique job names. |

The restriction "do not read" that applied to `spec/`, `checker_models/` and `harness/replay/`
while they were being written was lifted when each was handed over for independent audit. It
remains in force for oracle authors (Section 3.3). The four PATTGEN directories are in progress
and carry the restriction until each is handed over for independent audit.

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
6. A commit that adds or changes a result also updates the `README.md` status table and
   `MEMORY.md`.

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

1. The reference workstation had 19 GiB free on 2026-11-23 (`df -h .`), 96% of the volume in use.
   Check `df -h .` before any clone, build or container pull.
2. Clone upstream repositories sparse and blob-filtered, as `scripts/setup.sh` does. A full
   OpenTitan clone is not made.
3. Remove temporary clones and scratch copies in the same session.
4. Sizes on the reference workstation on 2026-11-23 (`du -sh`): `build/` 388 MB, `third_party/`
   112 MB, `.venv/` 28 MB. The container image is 1.49 GB unpacked (`docker/README.md`, Section 3).

## 11. Session checklist

1. Read `MEMORY.md` and the `README.md` status table.
2. Confirm the directory assignment (Section 7) and, for oracle work, the access list
   (Section 3.3).
3. Do the work; label every statement (Section 3.1).
4. Run `make lint` after any change under `rtl_harness/`. Replay every formal witness before
   reporting it (Section 3.5, L3).
5. Update the `README.md` status table and `MEMORY.md`.
6. Return a report in the form of `docs/REPORT_TEMPLATE.md`.
