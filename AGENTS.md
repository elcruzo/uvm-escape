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

First target: OpenTitan PWM at two pinned commits (`master`, `earlgrey_1.0.0`). Later targets:
OpenTitan SPI Host, PATTGEN, CSRNG; then FeSens openTPU as a secondary case study.

Current state (2026-11-23): artifacts pinned, real RTL simulating under Verilator, setup script
verified, first self-review complete. Spec oracle, checker models and UVM replay engine are in
progress. No conformance result exists. The authoritative status table is `README.md`,
Section 4.

## 2. Reading order

| Order | File | Content |
|---|---|---|
| 1 | `README.md` | Overview, status table, quickstart. |
| 2 | `MEMORY.md` | Decisions with reasons, known pitfalls, open questions. |
| 3 | `docs/RESEARCH_PLAN.md` | Question, method, fidelity chain, success criteria. |
| 4 | `docs/SELF_REVIEW_01.md` | Audit of the first session: errors, unverified assumptions, weaknesses. |
| 5 | `harness/INTERFACE.md` | Port list, scenario, queries, sampling convention. |
| 6 | `docs/GLOSSARY.md` | Definitions. |
| 7 | `artifacts/opentitan_pwm/PROVENANCE.txt` | Commits and rendering of the vendored files. |

An agent assigned to the spec oracle reads Section 3.3 before opening any other file.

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

3. **Prior-art figures are secondhand.** Every number and quotation attributed to
   arXiv:2611.26588 carries the label *secondhand* until the paper text has been read
   (SELF_REVIEW_01, U4).
4. **Scenario scope is stated.** A v1 result is reported as a "config-before-enable" result.
   No claim about the master checker is made from v1 alone (SELF_REVIEW_01, E2).
5. **Status tables are kept true.** A change that completes, breaks or invalidates a component
   updates `README.md` Section 4 in the same commit.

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

## 4. Environment

Reference workstation: macOS 26 on arm64, tools from Homebrew.

| Tool | Version | Notes |
|---|---|---|
| Yosys | 0.71 | |
| SymbiYosys (`sby`) | YosysHQ/sby HEAD | No release exists; record the commit when publishing results. |
| Z3 | 4.16.0 | |
| Verilator | 5.050 | 5.0 or later is required (`--binary --timing`). |
| Icarus Verilog | 13.0 | |
| Python | 3.13 | Virtual environment at `.venv`, created by `scripts/setup.sh`. |
| Docker | optional | No current command requires it. |

`scripts/setup.sh` writes the versions found on the machine to `build/TOOL_VERSIONS.txt`.

Generated directories, never committed (`.gitignore`): `third_party/`, `build/`, `.venv/`,
`obj_dir/`, `__pycache__/`.

Not yet reproduced by `scripts/setup.sh`: `third_party/uvm/` and `third_party/regtool-venv/`
are present on the reference workstation and belong to the replay-engine work in progress.

## 5. Canonical commands

Run from the repository root. Each command below has been executed and exits 0.

| Purpose | Command |
|---|---|
| List targets | `make help` |
| Recreate `third_party/`, `.venv`, `build/ipgen` | `make setup` (runs `bash scripts/setup.sh`) |
| Simulate master RTL, print and save a trace | `make rtl-trace` |
| Simulate earlgrey RTL | `make rtl-trace VARIANT=eg EN_WR_AT=5 CFG="dc_resn=2 dc_a=0x4000 phase_delay=0x4000"` |
| Same, directly | `.venv/bin/python rtl_harness/run_rtl.py --out build/examples/master_trace.txt --variant master --n-cycles 120 --cntr-en-at 8 --en-wr-at 12 dc_resn=3 dc_a=0x8000` |
| Lint the RTL harness | `make lint` and `make lint VARIANT=eg` |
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
5. No formal (SBY) command is canonical yet; the product machine is planned.

## 6. Trace format and sampling convention

The binding definition is `harness/INTERFACE.md`; the reference implementation is
`tools/trace.py`. Summary:

1. A trace file has `key=value` configuration lines, a line `---`, then one line per core-clock
   cycle after reset release.
2. Each cycle line is `<cntr_en> <start_cntr> <pwm> [<en>]`. `rtl_harness/trace_tb.sv` writes
   all four columns. Scenario v2 adds a fifth column, `<en_tl>` (planned).
3. Line *i* holds the values **during** core-clock cycle *i*. A synchronous model reads line *i*
   at the rising edge that ends cycle *i*. No component adds a delay register for `pwm` or
   `start_cntr`.

Every component that reads or writes traces uses `tools/trace.py` and is checked against this
convention (SELF_REVIEW_01, U5).

## 7. Directory ownership

| Path | Content | Owner | Status | Access for other agents |
|---|---|---|---|---|
| `spec/` | Spec oracle, synthesizable SV, outputs `spec_viol`, `req_viol`, `exp_pwm`, `exp_valid`; derived from documentation only. | Oracle agent | **In progress** | **Do not read. Do not edit.** |
| `checker_models/` | Synthesizable ports of the `master` and `earlgrey_1.0.0` monitors and scoreboards; outputs `chk_err`, `n_compared`, `n_ignored`, `item_valid`. | Checker-port agent | **In progress** | **Do not read. Do not edit.** |
| `harness/replay/` | Replay of traces through the real, unmodified UVM classes. | Replay agent | **In progress** | **Do not read. Do not edit.** |
| `harness/INTERFACE.md` | Shared contract. | Lead | Done (v1), v2 specified | Read. Change only with the lead's agreement; a change invalidates all three components above. |
| `harness/` (product machine, `.sby` files) | Composition and queries. | Lead | Planned | n/a |
| `rtl_harness/` | Verilator wrapper, testbench, `run_rtl.py`, lint waivers; `mutants/` planned. | Lead | Done | Read and edit. |
| `tools/` | `trace.py`. | Lead | Done | Read; edit only compatibly. |
| `scripts/` | `setup.sh`. | Lead | Done, verified | Read and edit; re-verify in an empty directory after any change. |
| `artifacts/` | Vendored OpenTitan files. | Upstream | Pinned | Read only (subject to 3.3). Never edit. |
| `docs/` | Plan, self-reviews, glossary, naming, report template. | Lead | n/a | Add files; edit existing files only to correct them, recording the correction. |
| `third_party/`, `build/`, `.venv/` | Generated. | n/a | n/a | Never commit. |

The descriptions of `spec/`, `checker_models/` and `harness/replay/` are taken from
`docs/RESEARCH_PLAN.md` and `harness/INTERFACE.md`; they describe the planned components, not
their current contents. The "do not read" restriction on these three directories is lifted by
the lead when each deliverable is handed over for independent checking.

## 8. Commit and push conventions

1. Subagents do not commit or push. The lead commits.
2. Commits are small, one logical change each, with an imperative subject that states what
   changed and, for corrections, what was wrong.
3. Never commit `third_party/`, `build/`, `.venv/`, `obj_dir/` or Python caches. Never commit
   credentials.
4. Pushes go to `origin` as the GitHub account `elcruzo`. The repository-local git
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

1. The reference workstation has about 5 GB free. Check `df -h .` before any clone, build or
   container pull.
2. Clone upstream repositories sparse and blob-filtered, as `scripts/setup.sh` does. A full
   OpenTitan clone is not made.
3. Remove temporary clones and scratch copies in the same session.
4. Current sizes on the reference workstation: `build/` about 300 MB, `third_party/` about
   110 MB, `.venv/` about 30 MB.

## 11. Session checklist

1. Read `MEMORY.md` and the `README.md` status table.
2. Confirm the directory assignment (Section 7) and, for oracle work, the access list
   (Section 3.3).
3. Do the work; label every statement (Section 3.1).
4. Run `make lint` after any change under `rtl_harness/`.
5. Update the `README.md` status table and `MEMORY.md`.
6. Return a report in the form of `docs/REPORT_TEMPLATE.md`.
