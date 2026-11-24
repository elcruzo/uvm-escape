# uvm-escape

**Active formal conformance checking of UVM scoreboards and monitors.**

A passing regression shows that a design agrees with its testbench. It does not show that the
testbench checks the specification. `uvm-escape` treats a production UVM checker (monitor plus
scoreboard) as the artifact under verification, compares its accept/reject decisions against an
independently formalised specification, and uses bounded model checking to search for traces on
which the two disagree.

Status as of 2026-11-23: early research code. The inputs are pinned and the real RTL simulates.
The spec oracle, the checker port and the UVM replay engine are in progress.
**No conformance result exists yet.** Section 4 gives the full status.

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
10. [For coding agents](#10-for-coding-agents)
11. [Contributing](#11-contributing)
12. [Licence and attribution](#12-licence-and-attribution)
13. [How to cite](#13-how-to-cite)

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
Z3) searches for a trace on which they disagree:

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

The search is not restricted to traces the regression produces, and it is not restricted to
mutants of the design.

A counterexample from the formal tool is a candidate, not a result. It becomes a result after
each link of the fidelity chain has been established:

| # | Link | Established by |
|---|---|---|
| 1 | The spec oracle is derived from documentation only. | Author access control ([AGENTS.md](AGENTS.md), Section 3). |
| 2 | The spec oracle agrees with the real RTL, or each disagreement is triaged as RTL bug or spec ambiguity. | Traces from `rtl_harness/` run through the oracle. |
| 3 | The checker model agrees with the real, unmodified UVM monitor and scoreboard classes. | Replay engine (`harness/replay/`). |
| 4 | Each counterexample is replayed through the real UVM classes and through the oracle. | Replay engine. |
| 5 | Each escape is realised: an RTL mutant produces the trace and passes the real checker. | Mutants under `rtl_harness/mutants/`. |

Terms are defined in [docs/GLOSSARY.md](docs/GLOSSARY.md). The full plan is
[docs/RESEARCH_PLAN.md](docs/RESEARCH_PLAN.md).

## 3. Targets

| Priority | Platform | Role | Status |
|---|---|---|---|
| 1 | OpenTitan PWM, two pinned versions | Primary benchmark | In progress |
| 2 | OpenTitan SPI Host, PATTGEN, CSRNG | Generalisation; the IPs studied by the prior art | Planned |
| 3 | [FeSens openTPU](https://github.com/FeSens/openTPU) | Secondary accelerator case study | Planned |

The two PWM versions form a natural experiment. The scoreboard was rewritten between them
(December 2024 to January 2025):

| Version | Commit | Checker |
|---|---|---|
| `earlgrey_1.0.0` | `lowRISC/opentitan@5f6c2406` (on the `earlgrey_1.0.0` release *branch*; no tag of that name exists) | Earlier scoreboard. |
| `master` | `lowRISC/opentitan@d19cc6e4` (2026-11-23) | Rewritten scoreboard. |

Exact provenance: [artifacts/opentitan_pwm/PROVENANCE.txt](artifacts/opentitan_pwm/PROVENANCE.txt).

## 4. Status

Date of this table: 2026-11-23.

| Component | Location | Status | Evidence |
|---|---|---|---|
| OpenTitan PWM artifacts, two versions (RTL, DV environment, monitor, documentation) | `artifacts/opentitan_pwm/` | Done | `PROVENANCE.txt`; five rendered master files diffed against ipgen output, identical. The remaining rendered files were not individually diffed. |
| Reproducible setup | `scripts/setup.sh`, `make setup` | Done, verified | Run in an empty directory: exit 0, generated RTL byte-identical ([SELF_REVIEW_01](docs/SELF_REVIEW_01.md), U3). |
| Real RTL simulation, both versions | `rtl_harness/`, `make rtl-trace` | Done | `pwm_core` runs under Verilator 5.050; period and duty checked by hand on two configurations per version. |
| Canonical trace format and sampling convention | `tools/trace.py`, `harness/INTERFACE.md` | Done (v1); v2 specified | Defined after SELF_REVIEW_01, U5. |
| First self-review | `docs/SELF_REVIEW_01.md` | Done | Four errors corrected, five assumptions re-tested, seven methodological weaknesses recorded. |
| Spec oracle (docs only) | `spec/` | **In progress** | Not yet reviewed. |
| Checker models (ports of both scoreboards and monitors) | `checker_models/` | **In progress** | Not yet reviewed. |
| UVM replay engine (real, unmodified UVM classes) | `harness/replay/` | **In progress** | Not yet reviewed. |
| Product machine and SBY queries | `harness/` | Planned | Interface defined in `harness/INTERFACE.md`. |
| RTL mutants realising escapes | `rtl_harness/mutants/` | Planned | `run_rtl.py` already accepts a mutant variant; no mutant is registered. |
| Scenario v2 (free `PWM_EN` time) | `harness/INTERFACE.md` | Planned | `rtl_harness` already supports `--en-wr-at`. |
| SPI Host, PATTGEN, CSRNG, openTPU | n/a | Planned | n/a |
| Conformance results | n/a | **None** | No escape, false alarm or bounded proof has been established. |

Not yet established:

1. Any counterexample, on either checker version.
2. Agreement between the checker models and the real UVM classes.
3. Agreement between the spec oracle and the real RTL.

## 5. Quickstart

### 5.1 Requirements

| Tool | Version in use | Needed for |
|---|---|---|
| git, bash, make | any recent | setup |
| Python | 3.13 (3.10+ expected to work) | `scripts/setup.sh`, `rtl_harness/run_rtl.py` |
| Verilator | 5.050 (5.0 or later required) | RTL simulation, lint |
| Yosys | 0.71 | formal flow (planned components) |
| SymbiYosys (`sby`) | built from YosysHQ/sby HEAD | formal flow (planned components) |
| Z3 | 4.16.0 | formal flow (planned components) |

Developed on macOS (arm64). The steps below need git, Python, make and Verilator only.

### 5.2 Set up

```sh
make setup            # equivalent: bash scripts/setup.sh
```

This performs a sparse, blob-filtered clone of `lowRISC/opentitan` at the pinned master commit
into `third_party/opentitan`, fetches the pinned `earlgrey_1.0.0` commit, creates `.venv`,
renders the PWM template with OpenTitan's own `util/ipgen.py` into `build/ipgen/pwm`, and
records tool versions in `build/TOOL_VERSIONS.txt`. It needs network access and about 150 MB of
disk.

### 5.3 Simulate the real RTL and print a trace

```sh
make rtl-trace                                   # master RTL, PWM_EN written after the counter starts
make rtl-trace VARIANT=eg EN_WR_AT=5 CFG="dc_resn=2 dc_a=0x4000 phase_delay=0x4000"
```

The same thing without make:

```sh
.venv/bin/python rtl_harness/run_rtl.py --out build/examples/master_trace.txt \
    --variant master --n-cycles 120 --cntr-en-at 8 --en-wr-at 12 dc_resn=3 dc_a=0x8000
```

Output (one character per core-clock cycle):

```
cntr_en 000000001111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111
start   000000001000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000
pwm     000000000000000001000000001111111100000000111111110000000011111111000000001111111100000000111111110000000011111111000000
en      000000000000000011111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111
```

| Flag | Default | Meaning |
|---|---|---|
| `--out PATH` | required | Trace file to write. |
| `--variant master\|eg\|<mutant>` | `master` | RTL version: rendered master, `earlgrey_1.0.0`, or a mutant registered under `rtl_harness/mutants/<name>/`. |
| `--n-cycles N` | 400 | Number of core-clock cycles recorded after reset release. |
| `--cntr-en-at C` | 8 | Cycle at which `CFG.CNTR_EN` rises. |
| `--en-wr-at W` | 5 | Cycle at which `PWM_EN` takes effect in the core domain (minimum 5). `DUTY_CYCLE`, `BLINK_PARAM`, `PWM_PARAM` and `INVERT` are always written at cycles 1 to 4. A value greater than `--cntr-en-at` reproduces the regression's write order (scenario v2); the default 5 is scenario v1. |
| `key=value ...` | see `tools/trace.py` | Configuration: `clk_div dc_resn en invert phase_delay blink_en htbt_en dc_a dc_b blink_x blink_y`. |

The first invocation of each variant builds a Verilator binary under `build/rtl_<variant>/`;
later invocations reuse it.

### 5.4 Lint the harness

```sh
make lint             # verilator --lint-only -Wall on rtl_harness/, master RTL
make lint VARIANT=eg
```

The target reports four known warnings in `rtl_harness/` (one `PROCASSINIT` on the testbench
clock, three `UNUSEDSIGNAL`) and exits 0. Warnings in the vendored OpenTitan sources are waived
in `rtl_harness/lint_waivers.vlt`.

### 5.5 Clean

```sh
make clean            # removes build/examples and Python caches only
```

## 6. Repository map

| Path | Content | Status |
|---|---|---|
| `README.md` | This file. | n/a |
| `AGENTS.md`, `CLAUDE.md` | Operating manual for coding agents. | n/a |
| `MEMORY.md` | Dated decision log, pitfalls, open questions. | n/a |
| `CONTRIBUTING.md`, `CITATION.cff`, `llms.txt`, `Makefile` | Project metadata and entry points. | n/a |
| `docs/RESEARCH_PLAN.md` | Research question, method, success criteria. | Done |
| `docs/SELF_REVIEW_01.md` | Audit of the first work session. | Done |
| `docs/GLOSSARY.md` | Definitions. | Done |
| `docs/NAMING.md` | Name candidates and collision check. | Done |
| `docs/REPORT_TEMPLATE.md` | Fixed skeleton for session reports. | Done |
| `artifacts/opentitan_pwm/` | Vendored OpenTitan PWM files, two versions, with `LICENSE` and `PROVENANCE.txt`. | Done |
| `scripts/setup.sh` | Recreates `third_party/` and `build/` inputs. | Done |
| `rtl_harness/` | Wrapper and testbench that run the real `pwm_core` under Verilator; `run_rtl.py`. | Done |
| `tools/trace.py` | Canonical trace reader, writer and printer. | Done |
| `harness/INTERFACE.md` | Port list, scenario, queries and sampling convention shared by all formal models. | Done (v1) |
| `spec/` | Spec oracle derived from documentation only. | In progress |
| `checker_models/` | Synthesizable ports of the monitors and scoreboards. | In progress |
| `harness/replay/` | Replay of traces through the real UVM classes. | In progress |
| `third_party/`, `build/`, `.venv/` | Generated; not committed. | n/a |

## 7. Where to start reading

1. [docs/RESEARCH_PLAN.md](docs/RESEARCH_PLAN.md): the question, the method and the success
   criteria.
2. [docs/SELF_REVIEW_01.md](docs/SELF_REVIEW_01.md): what was wrong in the first session and
   what survives.
3. [harness/INTERFACE.md](harness/INTERFACE.md): the contract every model obeys.
4. `artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv` and
   `artifacts/opentitan_pwm/master/pwm_monitor/pwm_monitor.sv`: the checker under study.
5. `rtl_harness/pwm_rtl_wrap.sv`: how the real RTL is driven.
6. [MEMORY.md](MEMORY.md): decisions, pitfalls and open questions.

## 8. Prior art and positioning

*Verify the Verifier* (arXiv:2611.26588v1, 19 November 2026) uses an LLM to cross-check the
existing passing regression traces of four OpenTitan IPs (PWM, PATTGEN, SPI Host, CSRNG) and a
commercial formal tool (JasperGold) to qualify LLM-generated assertions. Each formal
counterexample is then replayed as a directed UVM test that the scoreboard passes.

The statements in this repository about that paper have been checked against the paper text;
the record is `docs/PRIOR_ART_VERIFIED.md`. One earlier quotation, that the framework "cannot
activate new behavior", does not occur in the paper and has been withdrawn. The paper's own
wording is: "Activating a non-activated mutant would require new stimulus, which is outside the
scope of this work".

| Aspect | Prior art (verified, `docs/PRIOR_ART_VERIFIED.md`) | This project |
|---|---|---|
| Artifact under verification | Design and testbench, through regression traces | The checker itself |
| Stimulus | Existing passing regression traces for detection; a formal counterexample per failing assertion on a mutant, replayed as a directed UVM test | Searched by BMC within a stated bound and configuration space |
| Reference | LLM-generated assertions confirmed by a formal tool | Hand-formalised oracle derived from documentation only |
| Confirmation | Counterexample on the mutant and non-vacuous proof on the reference RTL; directed UVM test passing the scoreboard (36 of 41) | Replay through the real UVM classes, then realisation by an RTL mutant |
| Toolchain | Commercial | Open source (Yosys, SymbiYosys, Z3, Verilator) |

The two approaches are complementary. One consequence already verified in this repository: the
`master` scoreboard no longer contains the period filter or the active/inactive-count filter of
the `earlgrey_1.0.0` scoreboard, so a PWM ground truth drawn from the earlier commit does not
describe current master (SELF_REVIEW_01, "What survives").

## 9. Threats to validity

The complete audit is [docs/SELF_REVIEW_01.md](docs/SELF_REVIEW_01.md). The principal threats:

| # | Threat | Reference |
|---|---|---|
| T1 | The oracle is independent of the checker, not of the design: the documentation was written by the RTL authors, and the oracle author's brief was written by someone who had read the RTL. A spec/RTL agreement is weak evidence; a spec/checker disagreement remains meaningful. | M1 |
| T2 | Scenario v1 writes the channel registers and `PWM_EN` before the counter is enabled. No regression sequence does this. v1 results describe "config-before-enable" usage only; claims about master require scenario v2. | E2 |
| T3 | Master documentation applied to the earlgrey checker: the two documentation versions differ in one semantic line (`0<d<T` against `0≤d≤T`). Earlgrey verdicts involving 0% or 100% duty are evaluated against the earlgrey text. | M2 |
| T4 | Single channel, static configuration. Mid-run register writes and blink transitions, which drive the earlgrey filters and the master ignore windows, are outside v1. | M4 |
| T5 | The checker model is a port. Until link 3 of the fidelity chain is established, a counterexample may be an artifact of the port. | Fidelity chain |
| T6 | BMC results hold up to the stated depth and within the constrained configuration space (for example small `clk_div`). | INTERFACE.md |
| T7 | Prior-art figures are verified against the paper text (`docs/PRIOR_ART_VERIFIED.md`). The paper announces no artifact; its results cannot be re-run. | U4 |

## 10. For coding agents

| File | Purpose |
|---|---|
| [AGENTS.md](AGENTS.md) | Ground rules, environment, canonical commands, directory ownership, writing standard. Read first. |
| [CLAUDE.md](CLAUDE.md) | Imports `AGENTS.md` for Claude Code. |
| [MEMORY.md](MEMORY.md) | Decisions and their reasons, known pitfalls, open questions. |
| [llms.txt](llms.txt) | Index of the key files. |
| [docs/REPORT_TEMPLATE.md](docs/REPORT_TEMPLATE.md) | Fixed form of a session report. |

## 11. Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). The rule that governs every contribution: a statement
about checker behaviour is a result only after it has been replayed through the real UVM
classes; until then it is labelled *hypothesis*.

## 12. Licence and attribution

**Licence: to be decided by the owner.** Apache-2.0 is suggested, matching the vendored
OpenTitan sources. Until a top-level licence file is added, no licence is granted for the
original material in this repository.

The files under `artifacts/opentitan_pwm/` are copied from
[lowRISC/opentitan](https://github.com/lowRISC/opentitan), copyright lowRISC contributors,
licensed under Apache-2.0. The licence text is
[artifacts/opentitan_pwm/LICENSE](artifacts/opentitan_pwm/LICENSE) and the commits are recorded
in [artifacts/opentitan_pwm/PROVENANCE.txt](artifacts/opentitan_pwm/PROVENANCE.txt). The master
files are OpenTitan templates rendered with `module_instance_name=pwm`; they are otherwise
unmodified.

This project is not affiliated with or endorsed by lowRISC, the OpenTitan project, Accellera,
or the authors of openTPU. "UVM" refers to the Universal Verification Methodology
(IEEE 1800.2).

## 13. How to cite

Citation metadata is in [CITATION.cff](CITATION.cff). The author field is a placeholder to be
completed by the owner. There is no publication yet; cite the repository and the commit hash.
