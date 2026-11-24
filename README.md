# uvm-escape

**Active formal conformance checking of UVM scoreboards and monitors.**

A passing regression shows that a design agrees with its testbench. It does not show that the
testbench checks the specification. `uvm-escape` treats a production UVM checker (monitor plus
scoreboard) as the artifact under verification, compares its accept/reject decisions against an
independently formalised specification, and uses bounded model checking to search for traces on
which the two disagree.

Status as of 2026-11-23: research code with three recorded results on one IP (OpenTitan PWM).
The oracle, the checker ports, the replay engine on the real UVM classes, the container image and
the product machines are delivered. One false alarm of the current (master) PWM scoreboard is
confirmed, with the qualification stated in Section 4.2. Closure of the PWM scoreboards in both
directions and the second IP (PATTGEN) are in progress. No agent has been evaluated and no
large-scale campaign has been run. Section 4 gives the full status.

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

The oracle (revision 2) has two verdict layers. `spec_viol` is raised only when the pin
contradicts the documentation under every admissible reading; `silent_viol` is raised on a
deviation from a default adopted where the documentation is silent (`spec/silent_defaults.md`).
A deviation in the silent layer is never reported as a violation. A false alarm must be clean in
both layers.

Three product machines exist under `harness/formal/`:

| Top module | Scenario | Pin driven by | Use |
|---|---|---|---|
| `conf_top` | v1 (configuration and `PWM_EN` before `CNTR_EN`) | Solver (free) | Frozen v1 models; retained for reference. |
| `conf_top2` | v2 (free `PWM_EN` time, free scoreboard lead) | Solver (free) | Unsound and incomplete queries over all pin behaviours. |
| `conf_rtl` | v2 | The unmodified master `pwm_core`, translated by sv2v | Incomplete query restricted to behaviour of the real design: every witness is a rejection of unmodified RTL. |

A counterexample from the formal tool is a candidate, not a result. It becomes a result after
each link of the fidelity chain has been established:

| # | Link | Established by | State on 2026-11-23 |
|---|---|---|---|
| 1 | The spec oracle is derived from documentation only. | Author access control ([AGENTS.md](AGENTS.md), Section 3.3); `spec/INDEPENDENCE_LOG.md`. | Audited at revision 1: independence impaired procedurally, not substantively (`spec/AUDIT_01.md`, Section 5.7). |
| 2 | The spec oracle agrees with the real RTL, or each disagreement is triaged as RTL bug or spec ambiguity. | `experiments/e01_rtl_vs_oracle.py`. | Master RTL: done (E01). Earlgrey RTL: not done. |
| 3 | The checker model agrees with the real, unmodified UVM monitor and scoreboard classes. | `checker_models/xcheck/`, `harness/replay/validate.py`, `checker_models/AUDIT_01.md`. | Audited: fit with listed corrections. |
| 4 | Each counterexample is replayed through the real UVM classes and through the oracle. | `harness/replay/replay.py`, `harness/formal/validate_rtl_witness.py`. | Done for every witness of E03. |
| 5 | Each escape is realised: an RTL mutant produces the trace and passes the real checker. | Mutants under `rtl_harness/mutants/`. | Not started. No PWM mutant is registered. |

Terms are defined in [docs/GLOSSARY.md](docs/GLOSSARY.md). The original plan is
[docs/RESEARCH_PLAN.md](docs/RESEARCH_PLAN.md).

## 3. Targets

| Priority | Platform | Role | Status |
|---|---|---|---|
| 1 | OpenTitan PWM, two pinned versions | First IP | Three results recorded (Section 4.2); closure in progress |
| 2 | OpenTitan PATTGEN, two pinned versions | Second IP; first of the remaining IPs studied by the prior art (`docs/TARGET_SURVEY.md`, Section 6) | In progress; no result |
| 3 | OpenTitan SPI Host, CSRNG | The other two IPs studied by the prior art | Not started (survey only) |
| 4 | [FeSens openTPU](https://github.com/FeSens/openTPU) | Secondary accelerator case study; a different question (reference-model conformance, `docs/TARGET_SURVEY.md`, Section 5.5) | Not started (survey only) |

The two PWM versions form a natural experiment. The scoreboard was rewritten between them
(December 2024 to January 2025):

| Version | Commit | Checker |
|---|---|---|
| `earlgrey_1.0.0` | `lowRISC/opentitan@5f6c2406` (on the `earlgrey_1.0.0` release *branch*; no tag of that name exists) | Earlier scoreboard. |
| `master` | `lowRISC/opentitan@d19cc6e4` (2026-11-23) | Rewritten scoreboard. |

Exact provenance: [artifacts/opentitan_pwm/PROVENANCE.txt](artifacts/opentitan_pwm/PROVENANCE.txt)
and `artifacts/opentitan_pattgen/PROVENANCE.txt`.

## 4. Status

Date of this section: 2026-11-23.

### 4.1 Components

| Component | Location | Status | Evidence |
|---|---|---|---|
| OpenTitan PWM artifacts, two versions (RTL, DV environment, monitor, documentation) | `artifacts/opentitan_pwm/` | Done | `PROVENANCE.txt`; five rendered master files diffed against ipgen output, identical. The remaining rendered files were not individually diffed. |
| OpenTitan PATTGEN artifacts, two versions | `artifacts/opentitan_pattgen/` | Done | `artifacts/opentitan_pattgen/PROVENANCE.txt` (commit `a713f93`). |
| Reproducible setup | `scripts/setup.sh`, `make setup` | Done for the RTL flow | Run in an empty directory: exit 0, generated RTL byte-identical ([SELF_REVIEW_01](docs/SELF_REVIEW_01.md), U3). Not covered: `third_party/uvm/` and `third_party/regtool-venv/`, which the replay engine needs. |
| Real RTL simulation, both versions | `rtl_harness/`, `make rtl-trace` | Done | `pwm_core` runs under Verilator 5.050; period and duty checked by hand on two configurations per version. |
| Canonical trace format and sampling convention | `tools/trace.py`, `harness/INTERFACE.md` | Done | Defined after SELF_REVIEW_01, U5. `harness/INTERFACE.md` still labels scenario v2 "planned"; v2 is in use by `conf_top2` and `conf_rtl`. |
| Spec oracle, revision 2 (documentation only, two verdict layers) | `spec/` | Delivered | Independent audit of revision 1: "Fit with listed corrections" (`spec/AUDIT_01.md`). Revision 2 implements the corrections. No independent audit of revision 2 is recorded (`bench/STATUS.md`, Section 4, item 7). |
| Checker ports of both scoreboards and monitors (SystemVerilog and Python) | `checker_models/` | Delivered, audited | Independent audit: "Fit with listed corrections" (`checker_models/AUDIT_01.md`); cross-check 1390 of 1390 trace-runs agree (same file, Section 5); treatment of finding D1 in `checker_models/FIDELITY.md`, Section 3.1. |
| Replay engine on the real, unmodified UVM classes | `harness/replay/` | Delivered, audited | Checker-source integrity and stub fidelity established by the audit (`harness/replay/AUDIT_01.md`, Sections 2 and 3); `harness/replay/validation/RESULTS.txt`. One channel, one `PWM_EN` write, `pwm_core` without `pwm_reg_top`. |
| Container image `tapeout-toolchain:20261123` | `docker/` | Delivered, validated | `docker/VALIDATION.md`. `linux/arm64` only; the image has no sv2v (`docker/README.md`, Section 7; `harness/formal/run_conf.sh` header). |
| Product machines `conf_top2` (free pin) and `conf_rtl` (real RTL in the loop) | `harness/formal/` | Delivered | sv2v translation check 200 of 200 (`docs/RESULTS_E03.md`, Section 3); `run_conf.sh` aborts on an undriven or implicitly declared wire; each E03 witness passes four independent checks. |
| Upstream issue draft, self-contained reproducer, fix evaluation | `upstream/` | Drafted, not filed | `upstream/CHECKLIST.md`. Filing waits for a public reproducer. |
| Benchmark design, six tasks, grader | `bench/` | Graders validated; no agent evaluated | Section 10; `bench/STATUS.md`. |
| Paper draft | `paper/` | First draft with marked gaps | Section 11; `paper/README.md`. |

### 4.2 Results

| Id | Result | Record |
|---|---|---|
| E01 | Calibration of the oracle against the unmodified master RTL. 400 runs in the regression write order: 339 agree, 61 disagree; 400 runs in the v1 order with `CHECK_IDLE=0`: 319 agree, 81 disagree. All 142 disagreements are attributed to five documented ambiguities; none is unexplained and no RTL defect is indicated. The stored runs predate oracle revision 2. | `docs/RESULTS_E01.md` |
| E02 | False alarm on the master scoreboard. The unmodified `pwm_scoreboard` and `pwm_monitor` classes raise `uvm_fatal` "did not MATCH" on traces of the unmodified `pwm_core` that the oracle judges legal in both layers, in 217 of 990 runs (108 of 396 at the realistic scoreboard lead of 3 to 4 core cycles); this is confirmed on the unmodified classes in a reduced replay environment, occurs only under the trigger condition `G >= 5P + 3 + skew` with an observable pulse (0 rejections in 627 runs outside it), is nearly unreachable by the existing regression (pulse period 2 only, about 5e-5 per seed, an estimate from source reading), and has not been reproduced in the full dvsim bench. Audit verdict: CONFIRMED WITH QUALIFICATION. | `docs/RESULTS_E02.md`; `harness/replay/AUDIT_01.md` |
| E03 | The formal search finds the E02 class unguided. With the unmodified RTL in the loop (`conf_rtl`, plain mode, pulse period 2, depth 40), `c_reject` is reached at step 22 and `c_reject_clean` at step 28; both witnesses pass four independent checks, including replay on the real UVM classes. A second run restricted to the realistic scoreboard lead of 3 to 4 cycles reaches the same covers at the same steps. The qualification of E02 applies: reduced environment, no full-bench reproduction. | `docs/RESULTS_E03.md` |

### 4.3 In progress

| Work | Location | State |
|---|---|---|
| E04: closure of the master PWM scoreboard in the incomplete direction (exclude the late-enable class, search again; each further class replay-confirmed; an unreached cover is a bounded guarantee) | `experiments/e04_scout.py`, `harness/formal/`, `results/e04/` | In progress. No results document exists. |
| E05: escape search (unsound direction) on both PWM scoreboards, with the oracle calibrated against the earlgrey RTL first | `experiments/e05_eg_baseline.py`, `harness/formal/run_unsound.sh`, `results/e05/` | In progress. No results document exists. |
| PATTGEN: documentation-only oracle, checker port, RTL harness, replay engine | `spec_pattgen/`, `checker_models/pattgen/`, `rtl_harness/pattgen/`, `harness/replay_pattgen/`, `harness/pattgen/` | In progress. Not audited. No result. |
| Independent audit of the benchmark grader | `bench/` | In progress. |

### 4.4 Not started

1. SPI Host and CSRNG (survey only, `docs/TARGET_SURVEY.md`).
2. FeSens openTPU (survey only).
3. Evaluation of any agent on the benchmark.
4. A large-scale campaign across IPs.
5. RTL mutants that realise an escape (fidelity link 5).

### 4.5 Established and not yet established

Established:

1. The documentation-only oracle and the unmodified master RTL agree up to five documented
   ambiguities (E01, measured before oracle revision 2).
2. The checker ports agree with the real UVM classes on the cross-check set
   (`checker_models/AUDIT_01.md`, Section 5), with the corrections listed in that audit.
3. One false-alarm class of the master scoreboard, with the qualification of Section 4.2 (E02).
4. Bounded model checking with the real RTL in the loop reaches that class without guidance,
   including at the realistic scoreboard lead (E03).

Not yet established:

1. That the full OpenTitan regression exhibits the E02 failure. No full-bench run exists; it
   requires a commercial simulator (`docs/RESULTS_E02.md`, Section 8).
2. That the upstream project regards the E02 behaviour as a defect. Upstream comments point to
   a known bench limitation (`docs/RESULTS_E02.md`, Section 5.3).
3. Any scoreboard escape, on either checker version, as an audited result.
4. Any bounded guarantee. No unreached cover is recorded as a result.
5. A second false-alarm class on the master scoreboard.
6. Agreement of the oracle with the earlgrey RTL. The oracle reports specification-layer
   findings on 13 of 14 unperturbed earlgrey RTL traces; this is untriaged
   (`bench/VALIDATION.md`, Section 9).
7. An independent audit of oracle revision 2, and a re-run of E01 on revision 2.
8. Any result on PATTGEN, SPI Host, CSRNG or openTPU.
9. Any agent or human result on the benchmark.

## 5. Quickstart

Every command in this section was run on the reference workstation during the documentation
refresh of 2026-11-23 and exited 0, with three exceptions that are stated where they occur:
`make setup` (Section 5.2) and `experiments/e02_late_enable.py` (Section 5.7) were not run
during that refresh, and the long `run_conf.sh` job of Section 5.6 exited 2 after its solver had
finished.

### 5.1 Requirements

| Tool | Version in use | Needed for |
|---|---|---|
| git, bash, make | any recent | setup |
| Python | 3.13 (3.10+ expected to work) | all scripts |
| Verilator | 5.050 (5.0 or later required) | RTL simulation, lint, replay engine |
| Yosys | 0.71 | formal flow |
| SymbiYosys (`sby`) | built from YosysHQ/sby HEAD | formal flow |
| Z3 | 4.16.0 | formal flow |
| sv2v | 0.0.13 | `conf_rtl` (translation of the unmodified RTL for Yosys) |
| Docker | optional | pinned toolchain image, [docker/README.md](docker/README.md) |

Developed on macOS (arm64). Sections 5.2 to 5.4 need git, Python, make and Verilator only.
The replay engine (Section 5.5) additionally needs `third_party/uvm/` and
`third_party/regtool-venv/`, which `scripts/setup.sh` does not create; a clean clone cannot yet
rebuild it.

### 5.2 Set up

```sh
make setup            # equivalent: bash scripts/setup.sh
```

This performs a sparse, blob-filtered clone of `lowRISC/opentitan` at the pinned master commit
into `third_party/opentitan`, fetches the pinned `earlgrey_1.0.0` commit, creates `.venv`,
renders the PWM template with OpenTitan's own `util/ipgen.py` into `build/ipgen/pwm`, and
records tool versions in `build/TOOL_VERSIONS.txt`. It needs network access and about 150 MB of
disk. It was verified in an empty directory (`docs/SELF_REVIEW_01.md`, U3). It re-renders
`build/ipgen/pwm` in place and is not run while other jobs read that directory; for that reason
it was not run during the refresh.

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
pwm     000000000000011111000000001111111100000000111111110000000011111111000000001111111100000000111111110000000011111111000000
en      000000000000111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111
```

| Flag | Default | Meaning |
|---|---|---|
| `--out PATH` | required | Trace file to write. |
| `--variant master\|eg\|<mutant>` | `master` | RTL version: rendered master, `earlgrey_1.0.0`, or a mutant registered under `rtl_harness/mutants/<name>/`. No mutant is registered. |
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

### 5.5 Replay a trace through the real UVM classes

```sh
python3 harness/replay/replay.py results/e02_traces/plain_50_period_2_idle8_k0.txt \
    --version master --pwm-en-at 27 --cfg-at 9
```

This is the smallest E02 example at a scoreboard lead of 3 cycles (`docs/RESULTS_E02.md`,
Section 3.6). The command prints a JSON record; on 2026-11-23 it reported `"verdict": "REJECT"`,
7 items, 4 ignored, 3 compared, 2 matched, and one report
`CHECKER_REPORT cycle=28 sev=FATAL ... did not MATCH`, as the results document states.

| Flag | Meaning |
|---|---|
| `trace` | Trace file in the canonical format. |
| `--version master\|eg` | Checker version. |
| `--pwm-en-at N` | Cycle at which the scoreboard observes the `PWM_EN` write. |
| `--cfg-at N` | Cycle at which the scoreboard observes the channel registers and `CFG`. |
| `--items` | Include the monitor items in the JSON record. |
| `--verbose`, `--rebuild` | Print the simulator log; rebuild the replay binary. |

### 5.6 Run the formal search

Usage (from the header of `harness/formal/run_conf.sh`):

```
[TOP=conf_top|conf_top2|conf_rtl] [PARAMS="NAME=value ..."] [SOLVER=z3] [DOCKER=1] \
    harness/formal/run_conf.sh <name> <depth> <model-dir|live> <defines...>
```

`<name>` names the job under `build/formal/`. `live` selects `spec/` and `checker_models/` of
the working tree. The default top module is `conf_top2`. The script exits 2 and declares the
result void when the design contains an undriven or implicitly declared wire.

The E03 run:

```sh
python3 rtl_harness/check_sv2v.py --n 200          # translation check for conf_rtl
TOP=conf_rtl PARAMS="MAX_DC_RESN=0" harness/formal/run_conf.sh rtl_m 40 live CHECKER_MASTER PLAIN_ONLY
python3 harness/formal/validate_rtl_witness.py build/formal/rtl_m master
```

Recorded outcome (`docs/RESULTS_E03.md`, Section 3): `c_reject` reached at step 22,
`c_reject_clean` at step 28, solver wall time 3 min 55 s.

Outcome of the run made during the refresh of 2026-11-23, under the job name
`readme_check_rtl_m`:

| Step | Outcome |
|---|---|
| `check_sv2v.py` | Run with `--n 5`: 5 of 5 configurations identical; exit 0. The 200-configuration figure is that of `docs/RESULTS_E03.md`. |
| SymbiYosys | `c_reject` reached at step 22 and `c_reject_clean` at step 28, as recorded. Elapsed time 22 min 14 s, on a workstation running other solver jobs. No undriven or implicitly declared wire. |
| `run_conf.sh` | **Exit status 2**, with `line 65: syntax error near unexpected token`. The file `run_conf.sh` was modified by concurrent work while the 22-minute job was running, and bash reads a script as it executes it. The same command at depth 10 (`readme_check_d10`), run after the modification, printed its summary and exited 0. `run_conf.sh` and `conf_rtl.sv` in the working tree differ from commit `ad7c690` (work in progress for E04). |
| `validate_rtl_witness.py` | Two witnesses, both "CONFIRMED FALSE ALARM": RTL re-simulation identical, Python port rejects, oracle reports nothing in either layer, real UVM classes report `uvm_fatal` "did not MATCH" at cycle 20; exit 0. |

A job name is not reused while another job of that name runs, and `run_conf.sh` is not edited
while a job started from it is running.

### 5.7 Re-run experiment E02

```sh
python3 experiments/e02_late_enable.py
```

990 replay runs; writes `results/e02_late_enable.json` and `results/e02_traces/`. The script
exists at this path; it was not run during the refresh because of its duration.

### 5.8 Clean

```sh
make clean            # removes build/examples and Python caches only
```

## 6. Repository map

| Path | Content | Status |
|---|---|---|
| `README.md` | This file. | n/a |
| `AGENTS.md`, `CLAUDE.md` | Operating manual for coding agents. | n/a |
| `MEMORY.md` | Dated decision log, pitfalls, open questions. | n/a |
| `CONTRIBUTING.md`, `CITATION.cff`, `LICENSE`, `NOTICE`, `llms.txt`, `Makefile` | Project metadata and entry points. | n/a |
| `docs/RESULTS_E01.md`, `RESULTS_E02.md`, `RESULTS_E03.md` | Result records. | Done |
| `docs/RESEARCH_PLAN.md` | Research question, method, success criteria (original plan). | Done |
| `docs/SELF_REVIEW_01.md` | Audit of the first work session. | Done |
| `docs/PRIOR_ART_VERIFIED.md`, `docs/PRIOR_ART_CORRECTIONS.md` | Line-by-line record of arXiv:2611.26588 and the corrections it required. | Done |
| `docs/LANDSCAPE.md` | Search record of similar work, 66 entries. | First edition |
| `docs/TARGET_SURVEY.md` | Survey of PATTGEN, SPI Host, CSRNG and openTPU as next targets. | Done |
| `docs/GLOSSARY.md`, `docs/NAMING.md`, `docs/REPORT_TEMPLATE.md` | Definitions; name decisions; report skeleton. | Done |
| `artifacts/opentitan_pwm/`, `artifacts/opentitan_pattgen/` | Vendored OpenTitan files, two versions each, with `LICENSE` and `PROVENANCE.txt`. | Done |
| `scripts/setup.sh` | Recreates `third_party/` and `build/` inputs of the RTL flow. | Done |
| `rtl_harness/` | Wrapper and testbench that run the real `pwm_core` under Verilator; `run_rtl.py`; `check_sv2v.py`. | Done |
| `tools/` | `trace.py` (canonical trace), `vcd2trace.py` (formal witness to trace), `landscape_queries.txt`. | Done |
| `harness/INTERFACE.md` | Port list, scenarios, queries and sampling convention shared by all PWM models. | Done |
| `spec/` | Spec oracle, revision 2: `requirements.md`, `ambiguities.md`, `silent_defaults.md`, SystemVerilog and Python models, `AUDIT_01.md`. | Delivered |
| `checker_models/` | Ports of the monitors and scoreboards (SystemVerilog, Python), `FIDELITY.md`, `xcheck/`, `AUDIT_01.md`. | Delivered, audited |
| `harness/replay/` | Replay of traces through the real UVM classes; `AUDIT_01.md` (audit of E02). | Delivered, audited |
| `harness/formal/` | Product machines `conf_top`, `conf_top2`, `conf_rtl`; `run_conf.sh`; witness validators. | Delivered; extensions for E04 and E05 in progress |
| `experiments/` | Scripts of E01, E02; E04 and E05 scripts in progress. | See Section 4 |
| `results/` | Stored outputs of E01 to E03; `e04/`, `e05/` in progress. | See Section 4 |
| `docker/` | Pinned toolchain image and its validation record. | Delivered |
| `upstream/` | Issue draft, reproducer, fix evaluation, filing checklist. | Drafted, not filed |
| `bench/` | ScoreboardBench: design, tasks, grader, validation. | Section 10 |
| `paper/` | Paper draft. | Section 11 |
| `spec_pattgen/`, `checker_models/pattgen/`, `rtl_harness/pattgen/`, `harness/replay_pattgen/`, `harness/pattgen/`, `tools/pattgen_trace.py` | PATTGEN oracle, port and infrastructure. | In progress |
| `third_party/`, `build/`, `.venv/` | Generated; not committed. | n/a |

## 7. Where to start reading

1. [docs/RESULTS_E02.md](docs/RESULTS_E02.md) with [harness/replay/AUDIT_01.md](harness/replay/AUDIT_01.md):
   the false alarm, its qualification and the audit that attempted to refute it.
2. [docs/RESULTS_E03.md](docs/RESULTS_E03.md): the formal search and the four checks applied to
   each witness.
3. [docs/RESULTS_E01.md](docs/RESULTS_E01.md): calibration of the oracle against the RTL.
4. [harness/INTERFACE.md](harness/INTERFACE.md): the contract every model obeys.
5. `artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv` and
   `artifacts/opentitan_pwm/master/pwm_monitor/pwm_monitor.sv`: the checker under study.
6. [docs/SELF_REVIEW_01.md](docs/SELF_REVIEW_01.md): what was wrong in the first session.
7. [docs/PRIOR_ART_VERIFIED.md](docs/PRIOR_ART_VERIFIED.md) and
   [docs/LANDSCAPE.md](docs/LANDSCAPE.md): prior art.
8. [MEMORY.md](MEMORY.md): decisions, pitfalls and open questions.

## 8. Prior art and positioning

### 8.1 Verify the Verifier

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
| Artifact under verification | Design and testbench, through regression traces; the scoreboard is not a formal object | The checker itself, modelled formally |
| Stimulus | Existing passing regression traces for detection; a formal counterexample per failing assertion on a mutant, replayed as a directed UVM test | Searched by BMC within a stated bound and configuration space, without a supplied mutant |
| Direction | Escapes (the scoreboard accepts a faulty design) | Escapes and false alarms |
| Reference | LLM-generated assertions qualified by a formal tool | Hand-formalised oracle derived from documentation only, fixed in advance |
| Confirmation | Counterexample on the mutant and non-vacuous proof on the reference RTL; directed UVM test passing the scoreboard (36 of 41) | Replay through the real UVM classes; realisation by an RTL mutant (not started) |
| Scale | Four IPs, 41 confirmed escapes of 68 candidates | One IP, one qualified false-alarm class |
| Checker version | `earlgrey_1.0.0` | `earlgrey_1.0.0` and current `master` |
| Bench | Native dvsim bench on a commercial simulator | Reduced replay environment on Verilator |
| Toolchain | Commercial | Open source (Yosys, SymbiYosys, Z3, Verilator, sv2v) |

Not to be claimed as new (`docs/PRIOR_ART_VERIFIED.md`, Section 5.1): the term "scoreboard
escape"; the three gaps of the `earlgrey_1.0.0` PWM scoreboard; traces outside the regression on
which the real scoreboard passes; realisation of an escape as an RTL mutant.

One consequence verified in this repository: the `master` scoreboard no longer contains the
period filter or the active/inactive-count filter of the `earlgrey_1.0.0` scoreboard, so a PWM
ground truth drawn from the earlier commit does not describe current master (SELF_REVIEW_01,
Section 5).

### 8.2 Other neighbours

Source: `docs/LANDSCAPE.md`, Section 4, a search record of 2026-11-23 (48 queries, 66 entries).

| Item | Relation |
|---|---|
| *Beyond Mutation Coverage* (Huang, NeurIPS 2026 workshop poster; entry B03) | Frames checker error in both directions, wrongly accepted and wrongly rejected, against an independent oracle, for benchmark testbenches (RTLLM v2.0). The two-direction framing is therefore published for benchmark testbenches and is not a point of novelty by itself. Its checkers are not UVM scoreboards, its oracle is a reference design, and its traces come from LLM outputs. |
| MCY, Certitude (B06, B07) | Mutation qualification of testbenches. It grades the escape direction over a fault population and cannot report a false alarm. An MCY run on the same scoreboard, as a baseline, is not done. |
| GateTruth (B02) | Mutation audit of benchmark testbenches; escape direction only. |
| CVDP, categories cid12 to cid14 (A03) | Graded tasks that generate checkers, stimulus and assertions; they do not ask whether an existing checker is sound and complete. |

### 8.3 Novelty

Novelty claims are deferred. The landscape record lists what its search did not find
(`docs/LANDSCAPE.md`, Section 5); each such item is a statement about one search, not about the
literature. Two items have not been read in full: the paper of *Beyond Mutation Coverage* (B03;
abstract only, the paper and its artifacts were not located) and the MooresLab Verification
Collateral Benchmark (A20; page metadata only). No statement that this project is the first of
its kind is made in this repository until both have been read. Not searched: IEEE Xplore, the
ACM Digital Library, Google Scholar and patent databases (`docs/LANDSCAPE.md`, Section 1.5).

## 9. Threats to validity

The audits are [docs/SELF_REVIEW_01.md](docs/SELF_REVIEW_01.md), `spec/AUDIT_01.md`,
`checker_models/AUDIT_01.md` and `harness/replay/AUDIT_01.md`. The principal threats:

| # | Threat | Reference |
|---|---|---|
| T1 | The oracle is independent of the checker, not of the design: the documentation was written by the RTL authors, and the oracle author's brief was written by someone who had read the RTL. A spec/RTL agreement is weak evidence; a spec/checker disagreement remains meaningful. | SELF_REVIEW_01, M1 |
| T2 | Reduced environment. The checker classes are real and unmodified; `cip_base_pkg`, `tl_agent_pkg`, `csr_utils_pkg`, `clk_rst_if`, `pwm_env_cfg` and `pwm_env_cov` are stubs; the design is `pwm_core` driven at `reg2hw` without `pwm_reg_top`; one channel; one `PWM_EN` write. | RESULTS_E02, Sections 2.1, 2.2 |
| T3 | Timing of the real bench is derived from source reading, not simulated: the scoreboard lead of 3 to 4 core cycles, the write-to-write latency, and the rate of about 5e-5 per seed. | RESULTS_E02, Section 5.3 |
| T4 | Oracle revision 2 has no recorded independent audit, and the stored E01 runs predate it. | `bench/STATUS.md`, Section 4; `paper/README.md`, Section 7 |
| T5 | The oracle is written from the master documentation and is not calibrated against the earlgrey RTL. The two documentation versions differ in one semantic line (`0<d<T` against `0≤d≤T`). No escape or false alarm on the earlgrey checker is reported before that calibration. | SELF_REVIEW_01, M2; RESULTS_E01, Section 6 |
| T6 | Scenario v1 writes the channel registers and `PWM_EN` before the counter is enabled. No regression sequence does this. v1 results describe "config-before-enable" usage only. | SELF_REVIEW_01, E2 |
| T7 | Single channel, static configuration. Mid-run register writes and the staggered-enable path of `pwm_phase_vseq` are outside the scenarios. | SELF_REVIEW_01, M4; RESULTS_E02, Section 8 |
| T8 | The checker model is a port. A formal witness counts only after replay on the real classes. | AGENTS.md, Section 3.1 |
| T9 | BMC results hold up to the stated depth and within the constrained configuration space. E03 covers plain mode at pulse period 2 to depth 40. | RESULTS_E03, Section 5 |
| T10 | Prior-art figures are verified against the paper text. The paper announces no artifact; its results cannot be re-run. | PRIOR_ART_VERIFIED, C23 |

## 10. Benchmark

**ScoreboardBench**, by Tapeout Labs, is a benchmark design for coding agents: given a real UVM
checker, the IP documentation and open-source tools, produce an escape, a false alarm, a bounded
claim or a repair. Location: [bench/](bench/).

| Item | State on 2026-11-23 | Source |
|---|---|---|
| Tasks | Six, all on OpenTitan PWM | `bench/tasks/`, `bench/DESIGN.md`, Section 4.3 |
| Grader | One entry point, `bench/graders/grade.py <task-id> <submission-dir>`; re-executes the real UVM classes, the oracle and the real RTL | `bench/DESIGN.md`, Section 6 |
| Validation | Six of six tasks validated on constructed submissions: 6 known-good pass, 11 known-bad fail | `bench/VALIDATION.md`, `bench/STATUS.md` |
| Agents evaluated | None | `bench/STATUS.md` |
| Human baseline | None | `bench/STATUS.md` |
| Independent audit of the grader | In progress; `bench/AUDIT_01.md` is not yet delivered | n/a |
| Release | None. The six answers are public in this repository. | `bench/STATUS.md`, Section 4 |

The name decision is recorded in [bench/NAMING.md](bench/NAMING.md). The files under `bench/`
and the environment variable prefix `EB_` still carry the former working title "EscapeBench";
task identifiers do not contain it.

## 11. Paper

A first draft is in [paper/](paper/): `main.tex`, `main.pdf` (15 pages), `refs.bib`. It is not
submitted anywhere. Results that do not exist are marked in the text and print in red;
`paper/README.md`, Section 5, lists the 25 marked gaps. Every number in the draft names the
repository file that backs it. Build and check: `paper/README.md`, Section 2.

## 12. For coding agents

| File | Purpose |
|---|---|
| [AGENTS.md](AGENTS.md) | Ground rules, environment, canonical commands, directory ownership, writing standard. Read first. |
| [CLAUDE.md](CLAUDE.md) | Imports `AGENTS.md` for Claude Code. |
| [MEMORY.md](MEMORY.md) | Decisions and their reasons, known pitfalls, open questions. |
| [llms.txt](llms.txt) | Index of the key files. |
| [docs/REPORT_TEMPLATE.md](docs/REPORT_TEMPLATE.md) | Fixed form of a session report. |

## 13. Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). The rule that governs every contribution: a statement
about checker behaviour is a result only after it has been replayed through the real UVM
classes; until then it is labelled *hypothesis*.

## 14. Licence and attribution

Apache License 2.0 ([LICENSE](LICENSE), [NOTICE](NOTICE)). Copyright 2026 Ayomide Caleb Adekoya
(Tapeout Labs). The vendored OpenTitan sources under `artifacts/opentitan_pwm/` and
`artifacts/opentitan_pattgen/` are copyright lowRISC contributors, also Apache-2.0; their
provenance is recorded in the `PROVENANCE.txt` of each directory. This project is not affiliated
with or endorsed by lowRISC, the OpenTitan project, or Accellera.

## 15. How to cite

Citation metadata is in [CITATION.cff](CITATION.cff). Author: Ayomide Caleb Adekoya. There is no
publication; cite the repository and the commit hash.
