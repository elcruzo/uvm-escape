# PRODUCT_OPTIONS: products that could emerge from the uvm-escape research

Date: 2026-11-24. Author: agent (product-options analysis, subagent). Status: analysis, not a
result; **not audited** (`AGENTS.md`, Section 3.4, rule 1: an independent examination is
outstanding). No file other than this one was written. Nothing was committed or pushed.

Repositories examined:

| Short name | Path | State read |
|---|---|---|
| Research repository | `/Users/elcruzo/Desktop/tapeout-invention` (project `uvm-escape`) | Working tree of 2026-11-24, head `cfc6d83`, with uncommitted E07, E09 and extraction files. The tree changed while this document was written: `docs/AUDIT_E08.md` appeared at 07:25 and `docs/EXTRACTION_STUDY.md` was extended at 07:28 local time; both are taken into account in the state of those times. A file `docs/patent/INVENTION_DISCLOSURE.md` appeared at 07:28 and was not read. |
| Landing repository | `/Users/elcruzo/Desktop/Tapeout/landing` (its own git repository) | Working tree of 2026-11-24. |

## Contents

0. Method, labels and reading depth
1. The landing site's vision as stated today
2. The research assets as they are
3. Candidate products
4. How the research changes the landing site's story
5. Recommended sequence for 30, 60 and 90 days
6. Open questions that only the owner can answer
7. Limits of this analysis

## 0. Method, labels and reading depth

### 0.1 Evidence labels

Labels follow `AGENTS.md`, Section 3.1, with one refinement that this document needs.

| Label used here | Meaning | Form |
|---|---|---|
| verified (read) | The cited file of one of the two repositories states it; the file was opened on 2026-11-24. No experiment was re-run for this document. | Path, with section or line. |
| secondhand | A statement about work outside the two repositories. It is taken only from `docs/LANDSCAPE.md` (entry identifier and its verification status) or from `docs/NOVELTY_SEARCH.md` and its audit. | Entry identifier. |
| hypothesis | A product judgement of this document. | The experiment that decides it (the "two-week experiment" row of each candidate). |
| no evidence in the repository | Neither repository contains a record on the point. No estimate is substituted. | n/a |

### 0.2 Ceilings applied

1. A statement about what the research has shown does not exceed the "claims a paper may make"
   section of the audit concerned: `docs/AUDIT_E04.md` Section 6, `docs/AUDIT_E05.md` Section 7,
   `docs/AUDIT_E06.md` Section 8, `docs/AUDIT_E08.md` Section 8. E07 has no audit; its own
   Section 3.8 is used and every statement taken from it is marked "unaudited".
2. No statement that anything is new or first is made (`AGENTS.md`, Section 3.1, rule 7). The
   novelty record's verdict for each of its six candidate contributions is PARTLY ANTICIPATED
   (`docs/AUDIT_NOVELTY_SEARCH.md`, Section 8.3).
3. No market size, price, customer statement or competitor fact is given unless
   `docs/LANDSCAPE.md` holds it in an entry with a VERIFIED status.
4. No legal conclusion is given. Patent matters are referred to `docs/PATENT_SEARCH.md`,
   Section 5.

### 0.3 An observation on the status files

`README.md` Section 4, `AGENTS.md` Section 1 and `MEMORY.md` Section 1 carry the date 2026-11-23
and describe SPI Host, CSRNG and RTL mutants as not started. The working tree contradicts them:
E04 to E06 and E08 are recorded and audited, E07 is recorded and unaudited, mutants exist under
four `rtl_harness/**/mutants/` directories, and an upstream issue is filed. This document uses
the results documents and audits, not the three status files. (verified (read): `git log`,
`docs/RESULTS_E07.md` Section 4, row C5.)

### 0.4 Reading depth

Stated in Section 7. In short: the audits' verdict and surviving-claims sections, the effort
files, the bench files, the novelty and patent verdict sections, the extraction study and the
matrix design were read in full or at the sections cited; the long results documents were read
at their claims, dead-check, stage and open-item sections, not line by line.

## 1. The landing site's vision as stated today

### 1.1 Summary of the vision in the site's own terms

The site describes "the system for autonomous silicon verification": "a suite of verification
agents across the chip" that "take an SoC from spec through verification signoff"
(`app/_content/home.ts`:16-21). The technical centre is the **validity kernel**, which after
each change sorts earlier verification results into valid, invalid and unknown against "one
continuously updated dependency graph of the design, the verification environment and the
runs", and **Ledger**, which "keeps every run, revision and verdict"
(`app/_content/technology.ts`:58-66). The trust model is "Models rank what to look at. Evidence
counts as valid once a deterministic check or a tool run confirms it" (`technology.ts`:79). The
evaluation programme is **Tapeout Evals**: six levels of autonomy and twelve evals, of which
one, Carry, has v0.1 results (`app/_content/benchmarks.ts`; `app/_content/carry.ts`).

### 1.2 Claim table

Columns. "Built": whether either repository contains an implementation or a result. The
landing repository is a Next.js site; it holds copy and one results file
(`app/_content/carry-v0.1.json`). The product code the site names (Ledger, the command `tof`)
is in neither repository; the results file records a `tof_commit`, which shows that such code
exists elsewhere. "Differentiated": against `docs/LANDSCAPE.md` only. That record was compiled
for work similar to uvm-escape; where it did not search a topic the cell says so.

| # | Claim or promise on the site (source) | Built in either repository | Differentiated according to the landscape record | Research result that bears on it |
|---|---|---|---|---|
| 1 | Agents take an SoC "from spec through verification signoff" across 23 areas; "Tapeout verifies an entire SoC autonomously" (`home.ts`:21; `faq.ts`:19; `seo.ts`:12). | No. No SoC-level run is in either repository. | No. The same promise, in near-identical words, is in verified entries: Synopsys DV Agent "builds a verification plan, generates testbenches, runs regression ... closes coverage, and resolves test failures in one autonomous flow" (D03, VERIFIED page); Bronco AI "AI silicon verification engineers that find bugs, drive functional coverage" (D05, VERIFIED page); MooresLabAI "from spec to signoff" (D06, VERIFIED page). The site's own research page rates "Task-level coding and EDA agents" as "Crowded" (`research.ts`:25). | The research ran agents on four block-level checkers in reduced environments. Its audits refuted or narrowed agent-written conclusions repeatedly (Section 2.3). That record is evidence against unreviewed autonomy and for an explicit trust layer. |
| 2 | Validity kernel: after a change, prior results are classified valid, invalid or unknown; only what the change could affect is rerun (`technology.ts`:58-66; `demo.ts` steps 4-5). | Partly. A result exists: Carry v0.1 on one open RTL library, 150 changes (`carry-v0.1.json`, exported 2026-10-25). The kernel's code is in neither repository. | Not assessed by the landscape record: no entry concerns validity of results across revisions, and the record did not search that topic. The landing repository's own plan (`docs/benchmarks-plan.md`, Section 2) lists neighbours; none of them is in `docs/LANDSCAPE.md`. | Direct. The kernel decides whether an earlier pass *still* holds. The research shows cases in which a pass never was evidence (Section 2.2, rows A7). A vacuous pass keeps its outcome under every change, so Carry's ground truth (a full rerun) grades its carry-forward as safe. |
| 3 | "It's the first system built to prove which verification verdicts still hold after every change" (`faq.ts`:19; `seo.ts`:12); "state-of-the-art accuracy on our internal benchmarks" (`technology.ts`:66). | No evidence in the repository for "first", "prove" or "state-of-the-art". Carry reports measured rates with a 95% upper bound, not a proof. | No evidence in the repository. | The research repository forbids such wording for its own work (`AGENTS.md`, Section 3.1, rule 7) after a fabricated quotation and several overstatements were found by audit (`MEMORY.md`, P17). |
| 4 | "The same model runs inside Tapeout and inside general-purpose coding agents, so the difference we report is the harness" (`benchmarks.ts`, RULES). | Yes, as a measurement. In `carry-v0.1.json` every agent setup has 0 unsafe carryforwards; for each of the four models the arm without traced dependencies reuses as much or more than the arm with them (92.77% against 90.70%; 13.03% against 12.27%; 9.05% against 8.46%; 9.22% against 7.39%); the rule "Changed files" reuses 82.5% with 0 unsafe. Several setups are graded on fewer than 150 changes. | Not assessed by the landscape record. | None directly. The figures show that the harness advantage is not yet demonstrated in the site's own data. |
| 5 | Ledger "keeps every run, revision and verdict"; "Whatever reached a verdict, a vendor's agent, ours or one of your engineers, Ledger records it ... That's the record a program signs off from" (`home.ts`:22; `faq.ts`:55). | Not in either repository (referenced by `tof_commit`). | Not assessed by the landscape record. | The research supplies what the record lacks: a qualification of the checker that produced each verdict. |
| 6 | "Every verdict comes from a simulator, a checker or a proof" (`about.ts`, PRINCIPLES; `technology.ts`:131; `faq.ts`:43). | Carry's grading is tool-decided (`carry.ts`, METHODS). | Tool re-execution is the norm of the verified benchmark entries (A01, A02, A14, A21 to A23, B02; Section 6.1 of the record). | The research is about the case in which the tool that returns the verdict is itself wrong. On the unmodified UVM classes of four IPs, in reduced environments, checkers accept behaviour that violates the documentation (audited for PWM, PATTGEN and CSRNG; unaudited for SPI Host) and reject unmodified RTL (audited, PWM and PATTGEN; for CSRNG only on streams the regression sends with the scoreboard disconnected). |
| 7 | "A pass only counts as evidence if it tested something": vacuous assertions, covergroups never sampled, "scoreboards that compared nothing", disabled assertions; such results "are treated as unknown" (`faq.ts`:178). | No implementation in either repository. | Partly occupied. "Vacuous execution" is a named failure mode of benchmark testbenches in B03 (VERIFIED abstract). B04 (VERIFIED abstract) describes a workflow "in which a gate counts only if shown able to fail on negative controls and fault mutants". The MooresLab rubric gates on "A rule actually asserted, and not vacuously", judged by a model that reads the source and never runs it (`docs/NOVELTY_SEARCH.md`, Section 2.1; the LANDSCAPE entry A20 itself is UNVERIFIED). | Strongest link in the whole comparison. The research holds real instances from a production code base: SPI Host lead check vacuous through a time-unit mismatch and stability assertions dead through an inverted `disable iff` and an undriven clock net (E07 Section 3.5, unaudited); PATTGEN pre-divider check dead code (AUDIT_E06 Section 8, item 2); PWM regions in which nothing is compared, entered by named smoke tests (AUDIT_E05 Section 7, items 2 and 4). |
| 8 | "Does Tapeout catch bugs that compile cleanly?": "Implicit nets from a mistyped port name ..." (`faq.ts`:173-174). | No implementation in either repository. | Not assessed by the landscape record (lint tooling was not searched). | E07 D3 is this defect in testbench code: an assertion module bound with `.sck_o (sck_o)` although the port does not exist, leaving an implicit, undriven clock; `verilator --lint-only -Wall` reports it (unaudited). |
| 9 | Eval "Vacuous: Did the passing test check anything?" and eval "Silent: Can it catch bugs that compile?", both "Coming soon" (`benchmarks.ts`, EVALS). The plan calls for "planted cases" and states "No benchmark measures this" (`docs/benchmarks-plan.md`, Section 6.6). | No. | Partly occupied; see row 7. "No benchmark measures this" is not supported as worded: B03 measures vacuous execution on benchmark testbenches. | The research can seed both evals with found cases instead of planted ones: the dead and vacuous checks of row 7, and the RTL mutants that the real classes accept (19, 24, 27 and 19 directories under `rtl_harness/mutants/`, `rtl_harness/pattgen/mutants/`, `rtl_harness/spi_host/mutants/`, `rtl_harness/csrng/mutants/`; counted with `find -maxdepth 1 -type d`). |
| 10 | "Cross-check: a second simulator runs the same design digest and agrees on every check" (`demo.ts`, step 8; `home.ts`, workflow 05). | No evidence in either repository. | Not assessed. | The research met verdicts that depend on the order of same-time-step events (E07 Section 3.8, claim 8, unaudited; `checker_models/csrng/AUDIT_01.md`, C2) and Verilator-specific failures of real UVM code (Section 2.2, A3). Agreement across simulators is not a given; the claim is more valuable and less safe than it reads. |
| 11 | "Yes. It reads and extends SystemVerilog UVM environments, including sequences, scoreboards, agents, VIP and RAL" (`faq.ts`:150). | The research repository runs the real monitor and scoreboard classes of four OpenTitan IPs under Verilator 5.050 (audited replay engines). It extends none. | Generation of UVM environments is crowded: D03, D09 to D12 (VERIFIED). | The replay engines are the only place in either repository where UVM code is executed. |
| 12 | SoC verification plan from a reference manual, 23 areas; "373 items ... with 114 questions for the designers" (`faq.ts`:76; `carry.ts`, NEXT). | The plan itself is in neither repository. | Verification planning is offered by D03 (VERIFIED) and reported for D04 (UNVERIFIED). | The oracle authors' ambiguity and silent-default lists are the same kind of output at block level, with each entry tied to quoted sentences (Section 2.2, A1). |
| 13 | Tapeout Evals: six levels, twelve evals, rules ("Public numbers run on open tools", "Every trial is published", "Expert engineers set the baseline") (`benchmarks.ts`). | Carry v0.1 only. No expert baseline is in either repository. | Benchmark publishing is crowded and vendor-led (A01, A02, D01, D06; Section 6.2 of the record gives the norms). The record found no measured human baseline in any category-A entry (gap G9). | ScoreboardBench (`bench/`) is a candidate for a further eval: the checker as the task. It is not release-ready (Section 2.2, A9). |
| 14 | Runs "on-prem or air-gapped"; drives VCS, Xcelium, Questa, JasperGold and others (`home.ts`, DEPLOY; `faq.ts`:294-323). | No evidence in either repository of a run on a commercial tool. | Not assessed. | The research ran no commercial tool. Every result of E02 to E08 carries "not reproduced in the dvsim bench" for that reason. |
| 15 | "Five engineers. A hundred engineers of output" (`home.ts`, FIG_01); "A chip that once took a hundred engineers can be built by five" (`faq.ts`:39). | No evidence in the repository. | No evidence in the repository. | The commit record shows what a lead with agents did in under 13 hours (Section 2.4), and the audits show what that output contained before review. Both facts are needed to state the claim honestly. |
| 16 | Verification "takes 40–50% of the budget" (`technology.ts`:63; a code comment attributes the figures to a DAC 2026 investor panel). | Not applicable. | No evidence in the research repository. | None. |
| 17 | Fault-injection campaigns and safety evidence (`faq.ts`:256). | No. | Mutation qualification is a product category with long industrial use: Certitude (B07, VERIFIED page, thin) and MCY (B06, VERIFIED page). | The research's mutant campaigns give acceptance counts per design fault (AUDIT_E06 Section 8, items 2 to 5). No MCY baseline was run (`docs/LANDSCAPE.md`, Section 4.3). |

### 1.3 Reading of the table

1. One part of the site rests on something measured: Carry v0.1. Its own figures do not yet
   show an advantage of the harness (row 4).
2. The agent promises (rows 1, 11, 12, 15) are the least differentiated statements on the site
   by the verified entries of the landscape record, and nothing in either repository backs
   them.
3. Rows 7 to 9 are where the research bears directly, and they are a single FAQ answer and two
   "Coming soon" evals on the site today.

## 2. The research assets as they are

### 2.1 What the audited record supports, in one table

Every row is for the unmodified monitor and scoreboard classes in a reduced replay environment
under Verilator 5.050; none is established in the OpenTitan dvsim bench.

| Experiment | Target | Standing | Ceiling of what may be said |
|---|---|---|---|
| E01 | PWM master oracle against RTL | Recorded; stored runs predate oracle revision 2 | Oracle and unmodified master RTL agree up to five documented ambiguities (`docs/RESULTS_E01.md`). |
| E02, E03 | PWM master, one false-alarm class | Audited: CONFIRMED WITH QUALIFICATION | The unmodified master `pwm_scoreboard` and `pwm_monitor` raise `uvm_fatal` on traces of the unmodified `pwm_core` that the oracle judges legal, which is confirmed on the unmodified classes in a reduced environment, occurs only under the trigger condition `G >= 5P + 3 + skew`, is nearly unreachable by the existing regression, and has not been reproduced in the full dvsim bench (`harness/replay/AUDIT_01.md`, Section 6). The formal search with the RTL in the loop reaches that class (E03), under the same qualification. |
| E04 | PWM master, false-alarm direction | Audited (`docs/AUDIT_E04.md`) | Five distinct triggers on which the real classes reject the output of the unmodified RTL; two root causes for three of them; bounded statements G1 to G5 for the port composed with the RTL under listed assumptions. Not available: "closure", any regression rate as a measured quantity. |
| E05 | PWM both versions, escape direction | Audited (`docs/AUDIT_E05.md`) | Earlgrey: seven mechanisms in nine trigger regions, three of them stated by arXiv:2611.26588 and four additional; in six regions nothing is compared. Master: a monitor defect (a 100% pulse cycle reported with the previous count and matched), no comparison for blink with small `X`, `Y`, and unchecked start behaviour. No bounded guarantee in this direction. Oracle revision 2 is not independently audited. |
| E06 | PATTGEN both versions | Audited (`docs/AUDIT_E06.md`): 2 confirmed, 7 qualified, 1 refuted | Clean calibration; the pre-divider check is dead code; five escape mechanisms with acceptance counts per design fault; rejections of unmodified RTL in a configuration that upstream marks unsupported, "not reachable by the regression and ... not new defects"; both blind spots that the prior art states for PATTGEN reproduced. Not available: "found unguided", a closed enumeration, regression escape rates. |
| E07 | SPI Host both versions | **Unaudited**; report uncommitted | The report's own ceiling: no false alarm found; neither scoreboard bounds lead or trail time from below; no time reference for SCK edges; five dead, vacuous or misreporting checks; nine mechanisms, list not complete; every class was a written hypothesis before the search (`docs/RESULTS_E07.md`, Section 3.8). |
| E08 | CSRNG both versions, control conformance | Audited (`docs/AUDIT_E08.md`, 2026-11-24): 8 confirmed, 9 qualified, 4 refuted; the corrections are described and not yet applied to the report | Clean calibration of the specification layer; the monitor counts rising edges of `genbits_valid` in a window and never reads `genbits_ready`, so a surplus transferred word is accepted in every perturbed trace; an early acknowledgement of a Generate is accepted; the width and number of acknowledgement pulses are checked by no component; the scoreboard rejects documented behaviour of unmodified RTL only on streams the regression sends with the scoreboard disconnected; three bounded sentences as statements about oracle and port. Not supported: "bench-silent" as an established property, "no false alarm", any bounded statement for `glen` > 1. The blind spot the prior art states for CSRNG (alerts) is outside the slice. No CSRNG RTL is in any formal machine. |
| E09 | Per-requirement matrix, PATTGEN | **In progress**; no results document; unaudited | Nothing may be claimed (`docs/AUDIT_NOVELTY_SEARCH.md`, Section 9.2, row 10). |

### 2.2 Capability inventory

Maturity vocabulary: *built and audited*; *built, unaudited*; *prototype*; *idea*. Cost figures
are in Section 2.4.

| Id | Capability | Where | Maturity | Limits the audits recorded |
|---|---|---|---|---|
| A1 | Documentation-only oracles with two verdict layers (`spec_viol` only under every admitted reading; `silent_viol` for deviations from a default where the documentation is silent), with `requirements.md`, `ambiguities.md`, `silent_defaults.md` and an independence log | `spec/`, `spec_pattgen/`, `spec_spi_host/`, `spec_csrng/` | Built; revision 1 of each audited "fit with listed corrections"; revision 2 of each **unaudited** (`spec/AUDIT_01.md` Section 7; `docs/AUDIT_E06.md` Section 9; `docs/RESULTS_E07.md` 3.9 item 8; `docs/RESULTS_E08.md` O-7) | Independent of the checker, not of the design: the documentation was written by the RTL authors (`AGENTS.md`, Section 3.3). Revision 1 of the PWM oracle conflated requirements with silent defaults. Several silent defaults are violated by unmodified RTL on every calibration trace (E07 3.9 item 1; E08 O-1). The CSRNG oracle audit lists eight requirements on which a `spec_viol` "is not by itself evidence" until corrected. |
| A2 | Checker ports: the real monitor and scoreboard re-implemented in synthesizable SystemVerilog and Python, defects included, validated by differential replay | `checker_models/` and three subdirectories | Built and audited, each "fit with listed corrections" | Every recorded port fault lies at the boundary of the checker: start-up state, same-time-step order, the first trace line, real-time delays, state the abstraction cannot express, out-of-scenario stimulus (`docs/EXTRACTION_STUDY.md`, Section 1.2, provisional). PATTGEN fault D1 passed the author's 10,000-trace cross-check and was found by the audit. CSRNG port limited to `glen <= 7`, below the regression grammar. |
| A3 | Replay engines: canonical traces driven through the real, unmodified UVM classes under open-source Verilator; for CSRNG with the real DPI AES reference model | `harness/replay/`, `replay_pattgen/`, `replay_spi_host/`, `replay_csrng/` | Built and audited, each "fit with listed corrections" | Reduced environments: TL-UL agent, sequences and `cip_base_scoreboard` stubbed; one channel or one interface; narrow slices. Patches: one three-line monitor patch (PATTGEN), four patches (CSRNG, two inside the scoreboard). Verilator defects met in bring-up: a deterministic crash in nested `disable fork`, and a monitor that silently received no clocking events (`harness/csrng/EFFORT.md`, Section 3). Tri-state bench glue is rejected or mis-resolved by Verilator (`harness/spi_host/EFFORT.md`, 2.3). 2-state simulation. A clean clone cannot rebuild the engines (`MEMORY.md`, P13). |
| A4 | False-alarm search with the unmodified RTL in the loop (sv2v translation, SymbiYosys BMC); every witness is a rejection of real RTL | `harness/formal/conf_rtl.sv`; `harness/formal_pattgen/`; `harness/formal_spi_host/` | PWM and PATTGEN: built and audited. SPI Host: built, unaudited. CSRNG: not built (no RTL in any formal machine) | Bounded statements hold for the port composed with the RTL, in small configuration spaces (PWM plain mode at pulse period 2 and two configurations of period 4; blink and heartbeat only for a gap of at most 5 core cycles). Exclusion assumptions remove whole trigger regions. |
| A5 | Escape search with free pins (checker port against oracle, no RTL) | `conf_top2.sv`; `pg_conf_free`; `sp_conf_free.sv`; `harness/formal_csrng/` | PWM, PATTGEN and CSRNG: built and audited. SPI Host: built, unaudited | No bounded guarantee and no closed enumeration in this direction for PWM or PATTGEN (AUDIT_E05 7.8; AUDIT_E06 Section 8); for CSRNG three bounded sentences survive for `glen` <= 1 only (AUDIT_E08 Section 8, item 9). The earlier cell partition read checker state and could not yield a guarantee (`docs/DESIGN_SOUNDNESS_MATRIX.md`, Section 2). The audits withdrew "found unguided" for PATTGEN; E07 and E08 state that every class was a hypothesis written beforehand; the E08 audit refuted four statements of the report. |
| A6 | Mutant realisation: RTL mutants that produce an escape trace and pass the real classes, with acceptance counts on fresh configurations | `rtl_harness/**/mutants/`; `experiments/e05_mutants.py`, `e06_pattgen.py`, `e07_stages.py` | PWM, PATTGEN and CSRNG: audited by re-measurement. SPI Host: unaudited | Some mutants were constructed to fit a window (AUDIT_E05, Section 8, row 1). Counts are not regression escape rates. One PATTGEN mutant was reclassified as race-dependent. |
| A7 | Dead-check and vacuity detection by execution: checks shown never to fire, with a control build that shows what the check does when repaired | `docs/RESULTS_E07.md` Section 3.5; `harness/replay_spi_host/SETTLED.md`; AUDIT_E06 item 2; AUDIT_E05 items 2, 4 | Findings: PATTGEN and PWM audited; SPI Host unaudited as a results table, with the arithmetic of the lead check reproduced by the replay audit on an instrumented build. As a **tool: idea**. No linter or detector exists in the repository | The findings were made during replay bring-up and hypothesis testing, not by a detector. For SPI Host, repairing the units or the disable makes the check reject unmodified RTL: "The checks cannot be repaired by the one-line change their text suggests" (E07 3.8, claim 7). |
| A8 | Audit protocol: every deliverable examined by a separate agent that receives the artifact and not the author's conclusion; verdict vocabularies; corrections in place | `AGENTS.md` Sections 3.4, 3.5; 20 audit files (`find . -name 'AUDIT_*.md'`, `third_party/` excluded) | Practised throughout. Not measured: no miss rate of the audits is recorded | Every author and every auditor is an AI agent under one lead; "No verification engineer has reviewed any of it" (`bench/STATUS.md`, Section 6, item 4). Section 2.3 lists what the audits caught. |
| A9 | ScoreboardBench: tasks on a real checker, graded by re-execution of the real classes, the oracle and the RTL | `bench/` | Prototype. First graders audited **not fit** (two critical defects); revision unaudited; four tasks active, two suspended; no agent and no engineer has attempted a task (`bench/STATUS.md`) | Public answers; one IP; no hidden sets; the reward gives up to 0.36 to a well-formed non-solution; sandboxed repair grading needs several GiB and an arm64-only image. |
| A10 | Per-requirement soundness matrix: one cell per documented requirement, verdict SOUND within bounds, ESCAPE, EMPTY or NOT DECIDED, with vacuity, planted-defect and bound-adequacy controls | `docs/DESIGN_SOUNDNESS_MATRIX.md`; `harness/formal_matrix/`; `results/e09/` | Prototype, **in progress**, unaudited; the design names a results document that does not exist | Provisional observation from the generated table `results/e09/tables.md` (earlgrey PATTGEN, full space, one stage of 1,569 s): 0 cells SOUND, 105 cell entries ESCAPE, 13 EMPTY. A PWM instantiation is in the working tree while the design document says "Not implemented". |
| A11 | Extraction: deriving the checker model from the UVM source through Verilator's elaborated tree | `docs/EXTRACTION_STUDY.md` (extended during this session; Sections 1 to 7 present at 07:28); `tools/extract/` | Prototype (spike), **unaudited**. Everything in this row is provisional | The spike derives an executable Python model of the PATTGEN checker (master: 66 functions, 784 statements, none written by hand) that agrees with the real classes in every compared quantity on 2,070 runs (1,500 master, 570 earlgrey), where the master hand port differs on 46. Earlgrey did not pass without edits to the translator. "The derived model is an executable model, not a transition system": nothing derived has been given to Yosys or SymbiYosys; the study makes the lowering its stage 1, estimates it at 4 to 6 agent-days (its own hypothesis) and defines a go/no-go test T1 to T5. The environment binding, 57 UVM library stubs and four annotations are hand-written. Automata learning was tried and rejected: five learned models terminated regularly and "All five models are wrong", undetected by 200,000 random conformance words. |
| A12 | Coverage of the original checker statements by the differential test | `docs/EXTRACTION_STUDY.md`, Section 5.4 | Prototype, unaudited, provisional | Five groups of original PATTGEN checker statements have no execution in 1,500 runs (reset handling, error injection, the monitor drop path, the FIFO end-of-test report, the register read check). The set reached "is a property of the scenario classes ... not of the number of traces". |
| A13 | Prior-art, novelty and patent records | `docs/PRIOR_ART_VERIFIED.md`, `LANDSCAPE.md`, `NOVELTY_SEARCH.md`, `PATENT_SEARCH.md` and audits | Built and audited ("accurate with listed corrections", both) | *Beyond Mutation Coverage* is still unread in full; ACM Digital Library, Google Scholar and DBLP unsearched; non-US patent databases unsearched. |
| A14 | Upstream record | `upstream/FILED.md` | Issue lowRISC/opentitan#32615 filed with a public gist reproducer; one follow-up comment | No maintainer response is recorded. Upstream may classify the behaviour as a known bench limitation (`MEMORY.md`, P35). The only public nightly record predates the scoreboard studied (`docs/EVIDENCE_NIGHTLY.md`). |

### 2.3 What the audit protocol caught

This list is the strongest evidence for capability A8 and the strongest evidence against
trusting any unaudited row of Section 2.2.

| Deliverable | What the independent audit found |
|---|---|
| E04 | "Closure" of the false-alarm direction refuted as worded; a regression estimate too low by about two orders of magnitude; the suggested upstream fix removes one class of five (`docs/AUDIT_E04.md`, summary and Section 6). |
| E05 | One escape class (SUBBEAT) refuted; nine "classes" reduced to seven mechanisms; "bounded statements that no further compared-and-matched escape exists" withdrawn; a mutant that does not realise a documentation violation (`docs/AUDIT_E05.md`, Section 8). |
| E06 | One class (E6) refuted; eight classes reduced to five mechanisms; "found unguided" not accurate as written (`docs/AUDIT_E06.md`, Sections 7 and 8). |
| Benchmark graders | Not fit: unmodified earlgrey RTL output passed as an "escape" at reward 1.0; a submitted scoreboard executed arbitrary native code during grading (`bench/AUDIT_01.md`). |
| PWM oracle, revision 1 | Not fit as delivered for classifying behaviour as specification-violating (`spec/AUDIT_01.md`, Section 7). |
| Paper, first draft | Not fit for circulation until corrected; related work omitted published overlapping work (`paper/AUDIT_01.md`, Section 2). |
| Novelty record | Five characterisations overstated; the distance to CompMon (2011) is smaller than first written (`docs/AUDIT_NOVELTY_SEARCH.md`, Section 8.2). |
| Earlier sessions | A quotation that does not occur in the cited paper entered three documents from a web summary; two formal witnesses were artefacts of an undriven wire (`MEMORY.md`, P17, P18). |

### 2.4 Cost per new IP

| Quantity | Value | Source and label |
|---|---|---|
| Estimate, PATTGEN | 2 to 3 agent working days | `docs/TARGET_SURVEY.md`, Section 6; estimate |
| Estimate, SPI Host | 18 to 26 agent working days (survey: 8 to 12) | `harness/spi_host/EFFORT.md`, Section 1; estimate |
| Estimate, CSRNG, control conformance only | 14 to 21 agent working days (survey: 10 to 15) | `harness/csrng/EFFORT.md`, Section 1; estimate |
| Elapsed time, PATTGEN | Artifacts pinned 2026-11-23 19:39; audited components 21:16; E06 committed 23:16; E06 audit 23:33 | verified: `git log --date=format:'%m-%d %H:%M'` |
| Elapsed time, SPI Host | Scenario 2026-11-24 00:12; oracle audited 01:05; replay engine 01:37; ports 02:48; audits 03:11; corrected ports 05:11. E07 report later, uncommitted, unaudited | verified: same command |
| Elapsed time, CSRNG | Scenario 00:31; oracle audited 01:14; replay engine 01:56; ports 03:09; audits 03:50; corrected ports 05:53. E08 committed, unaudited | verified: same command |
| Whole repository | First commit 2026-11-23 18:20; head 2026-11-24 07:02; 68 commits | verified: `git log` |
| Solver wall time per stage | 3 min 55 s (E03); 800 to 2,850 s per SPI Host stage family; 1,569 s and 1,998 s per matrix stage | `README.md` 5.6; `docs/RESULTS_E07.md` 3.7; `results/e09/stages/` |
| Replay throughput | 13 to 15 runs per second, PATTGEN, two workers; CSRNG replay build 150 to 280 s | `docs/EXTRACTION_STUDY.md` 5.2.5 (provisional); `harness/csrng/EFFORT.md` 2.3 |
| Tokens, dollars, number of parallel agents, lead's hours | No evidence in the repository | n/a |
| Cost of one IP outside OpenTitan, or of one IP whose blind spots were not named beforehand | No evidence in the repository | n/a |

Reading. The elapsed times are hours per IP with parallel agents on a loaded workstation; the
estimates are weeks of sequential agent working days. The repository does not reconcile the two
units. The four IPs share one methodology, one register tool chain and one prior-art paper that
names blind spots for each; the cost on a foreign code base is unmeasured. Each IP needed
scenario decisions, simulator patches and stubs made by hand (A3).

### 2.5 What is weak, stated plainly

1. Nothing is reproduced in the real bench. Every escape and false alarm is a statement about
   real classes in a reduced environment under one open-source simulator.
2. No person outside the project has confirmed that any finding is a defect. The one upstream
   issue has no recorded response. Upstream already documents several limitations of the kind
   found (`MEMORY.md`, P35; AUDIT_E06 Section 8, item 8).
3. The most thoroughly examined finding is E02, whose statement and full qualification are in
   Section 2.1; the qualification includes that the class is nearly unreachable by the existing
   regression.
4. The slices are small: one channel, one pattern, one or two single-segment commands, one
   hardware interface, `glen <= 7`.
5. E07, all four revision-2 oracles, the matrix and the extraction study are unaudited, and
   every audited experiment lost claims in audit: E04, E05, E06 and E08 each had at least one
   statement refuted or withdrawn.
6. The method's central manual step, the port, is the step extraction is meant to remove, and
   extraction has not yet produced anything the formal flow can use.
7. The escape direction has no guarantee anywhere; the product statement "we found N escape
   mechanisms" can never become "there are no others" with what exists.

## 3. Candidate products

Verdict vocabulary: **pursue now**; **pursue if X succeeds**; **do not pursue**. Every verdict
is a hypothesis of this document; the row "two-week experiment" is the test that decides it.
"Demand" cites the landscape record only. No interview, enquiry, letter of intent or price
point is recorded in either repository; that absence applies to every candidate and is stated
once here.

### 3.1 P1: checker-audit engagement

| Field | Content |
|---|---|
| What it is | An audit, performed by Tapeout with its agents, of one block-level UVM checker against the IP documentation, delivered as a report of accepted violations, rejections of correct RTL, dead checks and documentation defects, each with a replayable trace. |
| User and moment | A verification lead before block sign-off or before reusing a bench on a derivative; an IP vendor before delivering VIP or a bench with an IP. |
| Exists today | The full chain for four OpenTitan IPs (A1 to A7), the report form (`docs/RESULTS_E0x.md`), a fix-evaluation step (`upstream/fix_eval/`; AUDIT_E04 Section 6, item 6: the suggested one-line change removes one class and none of the other four). |
| To be built | A repeatable intake for a bench that is not OpenTitan; cost accounting; a customer-readable report; a run in the customer's simulator. |
| Dependencies on unfinished research | The audit of E07; application of the E08 audit's corrections. None on extraction or the matrix. |
| Demand: for | Mutation-based testbench qualification is a commercial category (Certitude, B07, VERIFIED page) with a practice paper stating that "bugs in the testbench code are as dangerous as bugs in the RTL" (same entry, first page read). Academic attention: B01 (VERIFIED full text) studies the same four IPs. B08 (VERIFIED abstract) calls mutation-based qualification of checkers "established practice". |
| Demand: against | No evidence in the repository of a buyer. Upstream annotates known gaps with TODOs and disables the scoreboard in affected tests (AUDIT_E06 Section 8, item 8; E08 claim 6): the maintainers of a production bench tolerate gaps of this kind. |
| Differentiation against the closest verified entries | Against B06 and B07: mutation qualification grades the escape direction over a fault population and cannot report a false alarm (`docs/LANDSCAPE.md`, Section 4.3); this audit reports both directions and dead checks, and needs a specification model that those tools do not. Against B01: an oracle fixed in advance instead of LLM-generated assertions, the current master version as well as the release, open-source tools; B01 runs the native bench on a commercial simulator and this project does not. |
| Main technical risk | Fidelity outside OpenTitan: a reduced environment may not be buildable for a proprietary bench with commercial VIP, and a finding that fails to reproduce in the customer's simulator ends the engagement. |
| Two-week experiment | One audit of an IP that is not among the four of the prior art and whose blind spots are not named anywhere beforehand, with wall time, token cost and lead hours recorded, followed by one conversation with an engineer who owns such a bench. |
| Verdict | **Pursue now**, as unpaid published audits and conversations, not as a priced offering. Reason: it is the only candidate whose every component exists and is partly audited, and it is the cheapest way to obtain the two things the picture lacks: an outside judgement and a cost figure. |

### 3.2 P2: self-serve checker-audit tool

| Field | Content |
|---|---|
| What it is | A tool that takes a UVM monitor and scoreboard, the RTL and a requirements file and returns the P1 report without a hand-written port. |
| User and moment | A verification engineer in CI, on every change to the checker. |
| Exists today | The extraction spike (A11, provisional): a mechanically derived executable model of one checker at one version. The formal flow, replay gates and validators of P1. |
| To be built | The lowering from the derived model to a transition system; the environment binding per bench; the oracle authoring step, which is manual and audited today; packaging. |
| Dependencies on unfinished research | Extraction, entirely. The study's stage 1 (lowering to a transition system) has not started; its stages 2 and 3 cover the constructs of the other three checkers; its stage 4, a fifth IP without a hand port, is where the cost claim is tested (target of one agent-day or less, the study's hypothesis). |
| Demand: for | Same as P1. |
| Demand: against | Same as P1; in addition no evidence that engineers would write or review a requirements file for a tool. |
| Differentiation | Not found in the landscape search: model checking applied to UVM scoreboard or monitor code (category C note; gap G1, since qualified by CompMon 2011 for synthesizable monitors, `docs/NOVELTY_SEARCH.md` 6.4). C03 (VERIFIED page) is a second open route to UVM execution and bounded model checking in one tool chain and is the nearest enabling stack. |
| Main technical risk | Three constructs occur in the larger checkers and not in the spike's target: computed real-time delays with `$time` arithmetic, backdoor reads of design state, and a DPI reference model (`docs/EXTRACTION_STUDY.md`, Section 2, observation 2). Unbounded containers need bounds the source does not state. |
| Two-week experiment | The study's own gate (`docs/EXTRACTION_STUDY.md`, Section 6.3, T1 to T5): synthesizable SystemVerilog from the derived PATTGEN model that Yosys accepts without an undriven wire, agreement with the replay on the 1,500 runs, a bounded miter against the hand port that terminates within one hour, earlgrey without an edit to the translator, and 300 lines or fewer of hand-written input. Then the audited E06 completeness stage with the derived model in place of the hand port. |
| Verdict | **Pursue if extraction stage 1 succeeds.** Reason: without it the tool is P1 with a person in the loop; with it the cost structure changes. Nothing today shows which. |

### 3.3 P3: testbench sign-off metric

| Field | Content |
|---|---|
| What it is | A per-requirement table stating, for one checker and a bounded trace space, whether a violation of each documented requirement can pass, with a witness or a bounded statement per cell. |
| User and moment | A verification manager at sign-off review, beside code and functional coverage. |
| Exists today | The design (A10) and a PATTGEN instantiation with two completed stages, unaudited, without a results document. |
| To be built | A results document and its audit; a second instantiation; a presentation that survives the limits of the design's Section 9. |
| Dependencies on unfinished research | E09 and its audit. |
| Demand: for | "Metric mode" that "objectively measures the overall quality of your verification environment" is a listed mode of a commercial product (B07, VERIFIED page, thin): a quality figure for a bench is an existing purchase category. D03 (VERIFIED page) reports coverage as its only success measure, which is the measure this metric is meant to stand beside. |
| Demand: against | No evidence in the repository that a sign-off process would admit a new metric. |
| Differentiation | The patent record found metrics per gate, assignment, signal and proof core and none per documentation requirement (`docs/PATENT_SEARCH.md`, Section 4, T6; a statement about that search, not a clearance). The novelty verdict for this contribution is PARTLY ANTICIPATED (Basu et al. 2004). |
| Main technical risk | A metric that reads the same in every cell carries no information. The one generated table shows 0 SOUND cells, including the cells for the data bits that the scoreboard does compare. Either the checker's coverage is that poor in the free-pin space or the cell definition admits violations outside the checker's window by construction; the repository does not yet say which. |
| Two-week experiment | Finish E09: exhibit at least one SOUND cell with all four controls, and show that the matrix separates two checkers known to differ (PWM earlgrey against master, or a planted-defect copy against the original). |
| Verdict | **Pursue if E09 yields a discriminating, audited matrix.** Reason: this is the candidate with the clearest buyer-facing form and the weakest current evidence. |

### 3.4 P4: UVM replay and regression on an open-source simulator

| Field | Content |
|---|---|
| What it is | A product that runs production UVM checkers under Verilator, as a regression or replay service without commercial licences. |
| User and moment | A team that wants more simulation capacity than its licences allow, or an open-source project without licences. |
| Exists today | Four replay engines (A3), audited as executors of the original classes on canonical traces. |
| To be built | Everything that makes a bench a bench: the TL-UL agent, sequences, constrained-random stimulus, coverage, the full `cip_base` layer, 4-state behaviour, and equivalence with dvsim. |
| Dependencies | None on the unfinished research. |
| Demand: for | Investment by others in the enabler: Verilator runs the upstream UVM 2017 library; CHIPS Alliance launched an SV Tools Project (C01, VERIFIED pages). CVDP's verification categories require a commercial simulator (A03, VERIFIED full text), and a tool-graded UVM benchmark on open tools was not found (gap G8). |
| Demand: against | No evidence in the repository of anyone asking for it. |
| Differentiation | Weak. The enabling work is Antmicro's and the Verilator project's (C01). A second route exists (C03). The repository's own contribution is per-IP glue with stubs and patches. The landscape notes only that "No published use of Verilator to run OpenTitan block-level UVM scoreboards was found in this search". |
| Main technical risk | The record already shows it: a nondeterministic crash, a monitor that was silently dead in four probe builds, rejected tri-state glue, a write-after-timing-control restriction that forces a source patch, and race-dependent verdicts. A dead monitor "makes every trace look like an escape" (`harness/csrng/EFFORT.md`, 2.3 item 4). |
| Two-week experiment | Run one unmodified OpenTitan block-level test, with its real sequence and agent, under Verilator and compare the scoreboard log with a dvsim run on a commercial simulator. Needs simulator access (Section 6). |
| Verdict | **Do not pursue** as a product. Reason: the value is infrastructure that others are building in the open; what the repository adds is a reduced, replay-only environment whose fidelity is its main recorded risk. Keep it as the substrate of P1, P5 and P7, and publish it. Alone it is worth a public artifact and a write-up, not a business. |

### 3.5 P5: dead-check and vacuity linter for testbenches

| Field | Content |
|---|---|
| What it is | A static and dynamic checker for testbench code that reports checks which cannot fire: time-unit mismatches in `$time` arithmetic, `disable iff` with inverted reset polarity, implicit or undriven nets on bound checkers, enable flags that no file sets, and passes with nothing compared. |
| User and moment | Any verification engineer, in CI, on every testbench change; no specification and no formal model needed. |
| Exists today | Five kinds of found instance (A7): three SPI Host checks with execution evidence and control builds, the PATTGEN enable flag that no file sets, and the PWM regions in which nothing is compared; the counter `n_compared` in every replay engine (`MEMORY.md`, P28: an ACCEPT with `n_compared = 0` is vacuous); Verilator's elaborated-tree dump and a line-coverage build of real checker code (A11, A12, provisional). No detector. |
| To be built | The rules; a run over a corpus; a false-positive measurement. |
| Dependencies | The audit of E07 for the SPI Host instances. None on extraction or the matrix. |
| Demand: for | The landing site already promises this behaviour (Section 1.2, row 7), and its plan says "every verification lead worries about it", which is the owner's statement, not evidence. B03 (VERIFIED abstract) names "vacuous execution" as a failure mode. B04 (VERIFIED abstract) builds a workflow on gates "shown able to fail". The MooresLab rubric gates on non-vacuous assertion by model reading without execution (`docs/NOVELTY_SEARCH.md` 2.1; LANDSCAPE A20 UNVERIFIED). |
| Demand: against | Commercial simulators and formal tools report assertion vacuity and unsampled coverage; no entry of the landscape record covers them, so the overlap is unassessed: no evidence in the repository. One of the five instances (the implicit net) is already reported by `verilator --lint-only -Wall`. |
| Differentiation | Against the verified entries: executes or analyses the real testbench code instead of reading it with a model (A20), and targets production UVM code instead of benchmark testbenches (B03). Against lint: the unit mismatch and the dead flag are semantic, not syntactic. |
| Main technical risk | Yield and precision are unknown: five instances in four benches of one project is not a rate. The control builds show a second risk for the user: the repaired check rejects correct RTL, so a finding creates work without a ready fix. |
| Two-week experiment | Write the five rules; run them over every OpenTitan IP bench in the pinned clone and one bench from another project; report hits, confirmed hits and false positives; send the confirmed ones upstream. |
| Verdict | **Pursue now**, as a spike. Reason: lowest dependency, a result a stranger can check by reading two lines of source, direct fit to a sentence already on the site, and a fast kill criterion. |

### 3.6 P6: documentation-ambiguity report

| Field | Content |
|---|---|
| What it is | A report, for an IP's documentation, of contradictory statements, undefined behaviour and silent points, each tied to quoted sentences and to an executable reading. |
| User and moment | An IP vendor or documentation owner before a release; an integrator on receipt of third-party IP. |
| Exists today | Four sets of `ambiguities.md` and `silent_defaults.md` (22, 20, 19 and 22 distinct ambiguity identifiers and 7, 12, 14 and 24 silent-default identifiers; counted with `grep -o` on the identifier patterns). Recorded defects include four mutually inconsistent statements of the SPI Host clock period of which one "alone is free of contradiction" (`spec_spi_host/ambiguities.md`, A-03), a self-referential sentence in the PWM theory of operation (`MEMORY.md`, P32), a semantic difference between two documentation versions (`0<d<T` against `0≤d≤T`, P7), and two earlgrey RTL deviations from the documentation, both corrected on master (AUDIT_E05, Section 7, item 7). |
| To be built | A report format; a triage that separates defects from harmless looseness. |
| Dependencies | Audits of the revision-2 oracles. |
| Demand: for | The landing site's Plan already reports "114 questions for the designers" from one datasheet (`carry.ts`, NEXT), so the owner has produced this output twice by two routes. No external evidence. |
| Demand: against | No evidence in the repository that a documentation owner would pay for it. |
| Differentiation | D16 of the patent record treats ambiguity as something to resolve; CompMon resolved ambiguous clauses by changing the specification (`docs/NOVELTY_SEARCH.md`, 6.2 item 3). Not assessed against commercial requirement tools: no evidence in the repository. |
| Main technical risk | Low technically; the risk is relevance. |
| Two-week experiment | Send the SPI Host clock-period finding upstream as a documentation issue and record the response. |
| Verdict | **Do not pursue** as a separate product. Reason: no demand evidence and no moat; it is a by-product. Ship it as a section of the P1 report and as an input to the site's Plan. |

### 3.7 P7: the benchmark as an agent-evaluation product

| Field | Content |
|---|---|
| What it is | ScoreboardBench: tasks in which an agent must find an escape, a false alarm, a bounded claim or a repair on a real checker, graded by re-execution on the real classes. |
| User and moment | Model and agent builders choosing or reporting a verification capability; Tapeout itself, as one eval of Tapeout Evals. |
| Exists today | A9: four active tasks on one IP, graders that failed their audit and were revised, no run. Material for further tasks on three more IPs. |
| To be built | The items of `bench/ROADMAP.md`: re-audit, hidden sets, paired "none" controls, a count near 40 tasks or the label "pilot", three attempts, contamination policy, cost accounting, a human baseline. |
| Dependencies | Re-audit of the graders; the audit of E07 before its classes become tasks. |
| Demand: for | The record found no benchmark that poses an existing human-written checker as the task (gap G4) and no independent tool-graded public evaluation of a commercial DV agent (gap G10); both are "not found in this search". Vendors publish their own benchmarks (A02, D01, D06, VERIFIED pages), which shows that benchmark publication is used as a commercial instrument. |
| Demand: against | No evidence that anyone would pay for a benchmark; the verified entries are free publications. Every v0 answer is public. |
| Differentiation | Against A03 (CVDP): asks whether a given checker is sound and complete instead of asking for a new one, and runs on open tools. Against A20: graded by execution, not by model reading. |
| Main technical risk | The graders: the first audit produced a false pass and code execution. A benchmark about checker quality with an unsound grader is self-refuting. |
| Two-week experiment | Commission the re-audit with an attacker's brief; run three setups three times on the four active tasks; report whether the tasks separate them. |
| Verdict | **Pursue if the graders pass a re-audit**, and then inside Tapeout Evals, not as a separate brand. Reason: it is a credibility asset, not revenue, and the site already has the frame for it. |

### 3.8 P8: upstream-contribution and open-source credibility track

| Field | Content |
|---|---|
| What it is | Publication of the repository, the paper and a series of upstream reports, so that named maintainers respond to named findings. |
| User and moment | Not a product. The audience is maintainers, reviewers and future customers who need a reason to believe P1. |
| Exists today | One filed issue and comment (A14); a 45-page draft with 29 marked gaps, second draft unaudited (`paper/README.md`); a private repository (`docs/PATENT_SEARCH.md`, Section 2.1). |
| To be built | A clean-clone build of the replay engines (`MEMORY.md`, P13); audited E07; the next reports. |
| Dependencies | Audit of E07. The owner's decisions of Section 6, items 5 and 6. |
| Demand: for | Not applicable. Its purpose is to create the first external evidence. |
| Demand: against | The filed issue has no recorded response. |
| Differentiation | B01 announces no artifact (`README.md`, T10). A public, re-runnable artifact on open tools would be the difference a reader can check. |
| Main technical risk | A maintainer shows that a finding is an artefact of the reduced environment. That outcome is also the most informative one available. |
| Two-week experiment | After the E07 audit, report the two SPI Host assertion defects (inverted `disable iff`; the nonexistent port) as they are checkable by reading; record the response time and classification. |
| Verdict | **Pursue now**, subject to the owner's decision on further disclosure (Section 6, item 5). Reason: the largest gap in the whole picture is the absence of any outside confirmation, and this is the cheapest way to close or confirm it. |

### 3.9 P9: the trust layer inside the landing site's system

| Field | Content |
|---|---|
| What it is | A checker-qualification step inside the site's system: before a pass is recorded as evidence, the check that produced it is shown able to reject, and a testbench written by an agent is audited before its verdicts count. |
| User and moment | The user of the site's system, at the moment a verdict enters Ledger and at the moment an agent-written testbench is first trusted. |
| Exists today | On the research side A2 to A7. On the landing side one FAQ answer and the eval names "Vacuous" and "Silent". The kernel's three-valued vocabulary (valid, invalid, unknown) already has the right slot: an unqualified pass is "unknown". |
| To be built | The link: a qualification record per check in the evidence model; P5 as its first, cheap implementation; P2 or P3 as its strong form. |
| Dependencies | P5 for the first form. Extraction and the matrix for the strong form. |
| Demand: for | The verified vendor entries measure agent-built verification by coverage (D03) or by the agent's own testbench (D07, VERIFIED abstract: the agent verifies its own design with its own testbench). The question "who checks the agent's testbench" is open in those entries by their own description. A report that agents declared sign-off with defects remaining exists in the record but is UNVERIFIED (A19) and is not relied on here. |
| Demand: against | No evidence in the repository that buyers of agent systems ask for it. |
| Differentiation | It answers Section 1.2, row 1, where the site is least differentiated: the agent promise is common to D03, D05 and D06; a tool-decided qualification of the checks behind each verdict is not described in any verified category-D entry. |
| Main technical risk | The strong form inherits every risk of P2 and P3. The weak form may be seen as a feature that simulators already offer. |
| Two-week experiment | Build the Vacuous eval v0 from the found cases of A7 and run the site's system and a bare agent on it; separately, apply P5's rules to the testbenches in the Carry dataset and count passes that were never evidence. |
| Verdict | **Pursue now** as positioning and as the Vacuous eval; the strong form follows P2 and P3. Reason: it converts the research from a separate project into the answer to the site's weakest row. |

### 3.10 P10: corpus of realised checker defects

| Field | Content |
|---|---|
| What it is | A public, labelled corpus: RTL mutants that real production checkers accept, traces, oracle verdicts and replay records. |
| User and moment | Researchers and benchmark authors; the site's "Silent" eval. |
| Exists today | 89 mutant directories across four IPs (Section 1.2, row 9), with campaign records; about 959 trace files in `results/` at an earlier commit (`paper/README.md`, Section 4: "megabytes on two IPs. It is not a large corpus"). |
| To be built | Audit of the SPI Host mutants; licensing check; packaging. |
| Dependencies | The audit of E07; application of the E08 audit's corrections to the CSRNG mutant labels. |
| Demand: for | "A public corpus of UVM environments, of regression traces, or of labelled scoreboard defects" was not found in the landscape search (gap G7). B01's 68 candidates are not released. |
| Demand: against | No commercial demand evidence. |
| Differentiation | B05 (VERIFIED abstract) produces bugs first and tests detectability; this corpus holds faults derived from checker blind spots, each with an acceptance count. |
| Main technical risk | Small size; some mutants constructed to fit a window. |
| Two-week experiment | Package the audited PWM and PATTGEN mutants with a one-command replay and publish with P8. |
| Verdict | **Pursue now**, as part of P8, at near-zero marginal cost. It is not a product. |

### 3.11 P11: the agent-audit protocol as a product

| Field | Content |
|---|---|
| What it is | The independent-examiner protocol of A8 offered as a method or tool for teams that run agents on verification work. |
| User and moment | A team lead deciding whether to accept an agent's deliverable. |
| Exists today | The rules and twenty audit files; the catch list of Section 2.3. |
| To be built | A measurement of what the protocol misses; a form that is more than a prompt discipline. |
| Dependencies | None. |
| Demand: for | No evidence in the repository. |
| Demand: against | No evidence in the repository. |
| Differentiation | None established. D14 (VERIFIED abstract) uses a three-way classification of agent reports with manual triage. |
| Main technical risk | Authors and auditors are agents of one kind under one lead; shared blind spots are unmeasured. |
| Two-week experiment | Seed ten known errors into a results document and count how many a fresh audit finds. |
| Verdict | **Do not pursue** as a product. Reason: it is process, not technology, and its miss rate is unknown. Keep it as the internal standard and publish the catch list; it is the most persuasive content the site could carry about autonomy. |

### 3.12 Summary

| Id | Candidate | Verdict |
|---|---|---|
| P1 | Checker-audit engagement | Pursue now (published audits and conversations; no priced offering yet) |
| P2 | Self-serve checker-audit tool | Pursue if extraction stage 1 succeeds |
| P3 | Sign-off metric from the matrix | Pursue if E09 yields a discriminating, audited matrix |
| P4 | Open-simulator UVM replay product | Do not pursue as a product; keep as substrate |
| P5 | Dead-check and vacuity linter | Pursue now (two-week spike) |
| P6 | Documentation-ambiguity report | Do not pursue separately; fold into P1 and Plan |
| P7 | Benchmark for agents | Pursue if graders pass re-audit; inside Tapeout Evals |
| P8 | Upstream and open-source track | Pursue now, subject to the disclosure decision |
| P9 | Trust layer in the site's system | Pursue now as positioning and Vacuous eval; strong form after P2, P3 |
| P10 | Corpus of realised checker defects | Pursue now, as part of P8 |
| P11 | Agent-audit protocol | Do not pursue as a product |

Recommended first product: **P5 delivered inside P1**. A published checker audit whose first
page is the list of checks that cannot fire. It needs no unfinished research, each finding is
checkable by a stranger from the source, it matches a sentence the site already carries, and
its failure is visible within two weeks.

## 4. How the research changes the landing site's story

### 4.1 Sentences the research supports

| Sentence on the site | Support |
|---|---|
| "A pass only counts as evidence if it tested something." (`faq.ts`:178) | The found cases of A7 are instances in a production code base. |
| "Models rank what to look at. Evidence counts as valid once a deterministic check or a tool run confirms it." (`technology.ts`:79) | The research's replay gate is this rule, and Section 2.3 records why it is needed: formal witnesses that were artefacts and agent conclusions that audits refuted. |
| "Unknown is an answer." (`about.ts`, PRINCIPLES) | The two-layer oracle is the same idea applied to documentation: silence is reported separately and never as a violation (`AGENTS.md`, L5). |
| "Implicit nets from a mistyped port name ..." (`faq.ts`:174) | E07 D3, unaudited. |
| "Public numbers run on open tools, so anyone can rerun them." (`benchmarks.ts`, RULES) | The research uses open-source tools only (`MEMORY.md`, D13). |
| "Task-level coding and EDA agents: Crowded" (`research.ts`:25) | Seventeen category-D entries in the landscape record. |

### 4.2 Sentences the research contradicts or makes insufficient

| Sentence on the site | What the research shows |
|---|---|
| "Every verdict comes from a simulator, a checker or a proof." (`about.ts`); "Every verdict comes from the tool output." (`technology.ts`:131) | True and insufficient. A scoreboard is a tool whose output can be wrong in both directions; four production checkers show it in reduced environments (Section 2.1). The sentence needs its second half: and the check is itself shown able to fail. |
| "A result labelled valid that now fails is an unsafe carryforward: the error that ships a bug to silicon." (`carry.ts`, lead) | There is a second such error that Carry cannot see: a result that passes at both revisions because its check cannot fail. Carry's ground truth is the regression outcome, which inherits the checker's blind spots. |
| "so coverage and signoff always match the current revision" (`technology.ts`:66) | "Always" has no evidence in either repository, and matching a sign-off that rests on an unqualified checker is not the property a buyer needs. |
| "Tapeout verifies an entire SoC autonomously." (`faq.ts`:19; `seo.ts`:12) | Present tense without evidence in either repository. The research's own record is that agent output on block-level slices lost claims in every audit and that no engineer has reviewed it. |
| "It's the first system built to prove ..." (`faq.ts`:19; `seo.ts`:12); "state-of-the-art accuracy on our internal benchmarks" (`technology.ts`:66) | No evidence in the repository for "first", "prove" or "state-of-the-art"; Section 1.2, rows 3 and 4. The research repository's rule would not admit these sentences. |
| "A second simulator runs the same design digest and agrees on every check." (`demo.ts`, step 8) | Verdicts that depend on event order within a time step exist in real checker code (Section 1.2, row 10). State the cross-check as a test that can fail, not as an agreement. |

### 4.3 Sentences the research makes obsolete

| Sentence | Replacement the research allows |
|---|---|
| "Vacuous ... Coming soon"; "Planted cases" (`benchmarks.ts`; `docs/benchmarks-plan.md` 6.6) | Found cases from a production bench, with control builds, in place of planted ones. |
| "No benchmark measures this." (`docs/benchmarks-plan.md` 6.6) | Narrow it: B03 measures vacuous execution on benchmark testbenches; not found in the landscape search for production UVM checkers. |
| The frontier table of `research.ts` has no row for checker qualification. | Add the row; it is the one primitive in either repository with audited results on production code. |

### 4.4 Proposed positioning, true today

> Tapeout Labs builds verification infrastructure in which every verdict is decided by a tool
> and the tool that decides is itself checked. In an open-tool study of four OpenTitan IPs we
> treat the UVM monitor and scoreboard as the artifact under verification: a
> documentation-derived oracle and a bounded model checker search for traces on which checker
> and documentation disagree, and every finding is replayed on the unmodified UVM classes. For
> PWM and PATTGEN the independently audited record holds rejections of correct RTL, accepted
> specification violations realised as RTL mutants, and checks that cannot fire; these results
> hold in a reduced environment and not yet in the full OpenTitan bench, the CSRNG record is
> audited for accepted violations only, and the SPI Host results are unaudited.

### 4.5 Proposed positioning, true if extraction and the matrix succeed

> Tapeout audits the testbench before anyone trusts its pass. From a UVM checker and the IP
> documentation it derives the checker model mechanically and reports, for each documented
> requirement and within stated bounds, whether a violation can pass, with a replayable witness
> for every gap. Coverage measures what the stimulus reached; this measures what the checker
> would have rejected, and the same gate applies to every testbench an agent writes.

Neither text uses "first" or "novel". The second is not to be published before the conditions
of P2 and P3 are met and audited.

## 5. Recommended sequence for 30, 60 and 90 days

### 5.1 Days 1 to 30: obtain outside evidence and close the open audits

| # | Action | Completion criterion |
|---|---|---|
| 1 | Independent audit of E07, the dead-check table first; application of the corrections of `docs/AUDIT_E08.md` Section 9 to the E08 report. | `docs/AUDIT_E07.md` with a verdict per mechanism and per dead-check entry; E08 revision 2. |
| 2 | Bring `README.md` Section 4, `AGENTS.md` Section 1 and `MEMORY.md` up to the state of the tree (Section 0.3). | The three files agree with the results documents. |
| 3 | Owner: the conversation with counsel on `docs/PATENT_SEARCH.md`, Section 5, before any further publication (Section 6, item 5). | A recorded decision on disclosure. |
| 4 | P5 spike: five rules, run over every OpenTitan IP bench in the pinned clone and one foreign bench. | Hits, confirmed hits and false positives in a results document. |
| 5 | E09: results document and audit. | At least one SOUND cell with controls, or a recorded negative. |
| 6 | Extraction stage 1 with its go/no-go test T1 to T5 (`docs/EXTRACTION_STUDY.md`, Section 6.3), and an independent examination of the study. | T1 to T5 pass, or a recorded no-go with its cause. |
| 7 | Owner: five conversations with verification engineers, shown the SPI Host assertion defects and the PWM issue. | Notes in the repository: would they fix it, would they run a tool for it, what they use today. |
| 8 | If the disclosure decision allows: the second upstream report (P8). | Issue number and the maintainers' classification. |

Decision point D30:

| Evidence | Change to the plan |
|---|---|
| No engineer regards any finding as worth fixing, and upstream classifies the reports as known limitations. | Stop product work on P1 to P3. Publish as research. Keep P9 as an eval only. |
| A dvsim run or a maintainer shows that a replay verdict does not hold in the real bench. | Fidelity chain broken at link 4. Suspend every external claim until the cause is found. |
| P5 yields confirmed hits beyond the known five at a tolerable false-positive count. | P5 becomes the first shipped feature of the site's system. |
| P5 yields nothing beyond the known five. | P5 is a slide, not a product; P1 carries the story alone. |
| Extraction stage 1 fails. | Drop P2. P1 remains a service with hand ports. |
| E09 shows no SOUND cell after correction of the cell design. | Drop P3 as a metric; keep the witnesses as P1 findings. |

### 5.2 Days 31 to 60: measure cost and generality

| # | Action | Completion criterion |
|---|---|---|
| 1 | One blind audit (P1) of an IP outside the four of the prior art, with no candidate list written beforehand, and with wall time, tokens, dollars and lead hours recorded. | A results document, its audit and a cost table. This is the first cost figure in the repository. |
| 2 | One IP outside the OpenTitan methodology (openTPU is the surveyed candidate, `docs/TARGET_SURVEY.md`, Section 5). | A recorded answer to "does the method transfer". |
| 3 | Re-audit of the benchmark graders with an attacker's brief; application of the earlgrey calibration to the suspended tasks. | `bench/AUDIT_02.md`. |
| 4 | Vacuous eval v0 on the site from found cases; P5 rules applied to the Carry dataset. | A count of Carry results that were never evidence. |
| 5 | Paper: third draft after the E07 audit and the E08 revision; circulation subject to item 3 of Section 5.1. | Audited draft. |

Decision point D60:

| Evidence | Change to the plan |
|---|---|
| The blind audit finds nothing that an engineer confirms. | The four-IP results were carried by the prior art's named blind spots. P1 is not a product. |
| Cost per IP is hours of lead time. | P1 is viable as a service while P2 matures. |
| Cost per IP is weeks of lead time. | P1 only as paid, scoped work for a design partner; otherwise wait for P2. |

### 5.3 Days 61 to 90: choose the product form

| # | Action | Completion criterion |
|---|---|---|
| 1 | If P2 passed its gate: a self-serve prototype on two IPs, compared with the hand-port results. | Same findings from derived and hand models. |
| 2 | If P3 passed its gate: the matrix on two versions of one checker as a sign-off page. | A page an engineer can read without the design document. |
| 3 | One design partner with a proprietary bench and a commercial simulator (Section 6, items 1 and 2). | One finding confirmed in the partner's own simulator. |
| 4 | Rewrite the site copy per Section 4. | Section 4.4 text live; Section 4.5 text only if items 1 and 2 are audited. |

Decision point D90: P1 and P5 as a standalone audit tool, or as the qualification layer of the
site's system (P9). The deciding evidence is item 3: whether a partner wants the audit by
itself or only as part of a system that also runs the regression.

## 6. Open questions that only the owner can answer

| # | Question | Why it decides something |
|---|---|---|
| 1 | Is access to a commercial simulator (VCS, Xcelium or Questa) and to the OpenTitan dvsim flow available, through the company, a partner or a university? | Every result carries "not reproduced in the dvsim bench". One run settles `MEMORY.md` Q14 and the experiment of P4. |
| 2 | Is there access to a proprietary UVM bench with commercial VIP, under an agreement that permits this analysis? | P1 and P2 are untested outside one open project. |
| 3 | Which verification engineers will the owner speak to, and will the CTO, whose background the site gives as CPU design and verification, review one results document in full? | No verification engineer has reviewed any component (`bench/STATUS.md`, 6.4). This is the cheapest correction of the weakest point. |
| 4 | Is the research a product of Tapeout Labs or a separate project? The research repository's licence is Apache-2.0 with the owner as author (`README.md`, Section 14); the benchmark is "by Tapeout Labs". | It decides P9 against a standalone tool and bears on question 8 of the counsel list. |
| 5 | The patent decision. A file `docs/patent/INVENTION_DISCLOSURE.md` exists in the working tree and was not read for this document. `docs/PATENT_SEARCH.md`, Section 5, lists 23 questions for counsel: disclosure and timing (1 to 6, including whether "further public communication [should] be held until a filing decision is made"), ownership and inventorship given AI assistance (7 to 9), subject matter (10, 11), specific claims of specific documents (12 to 19), open-source material (20 to 22) and the need for a professional search (23). This document gives no answer to any of them. | P8 and P10 are publications. Their timing depends on the answer to question 4 of that list. |
| 6 | Is the research repository made public (`MEMORY.md`, Q21)? | P8, P10 and the rule "Every trial is published" of the site. |
| 7 | Which sentences of the site is the owner willing to change now (Section 4.2)? | The present-tense autonomy claims and the "first" claims are contradicted by the standards of the owner's own research repository. |
| 8 | What is the budget for agent time, and what did the two days cost? | No token or dollar figure is recorded; every cost statement of Section 2.4 is elapsed time. |
| 9 | Does the owner want a service business as a first step, or only a tool? | P1 is a service until P2 succeeds. |

## 7. Limits of this analysis

1. Read in full or at the sections cited: `README.md`, `MEMORY.md`, `AGENTS.md` (as loaded);
   `docs/AUDIT_E04.md` Sections 1, 6, 7; `docs/AUDIT_E05.md` Sections 1, 7, 8;
   `docs/AUDIT_E06.md` Sections 5.1, 7, 8; `docs/RESULTS_E07.md` Sections 1, 2, 3.5, 3.7 to 3.9,
   4 to 6; `docs/RESULTS_E08.md` Sections 3.7 to 3.11, 5; `docs/AUDIT_E08.md` Sections 2 (table), 3.1,
   8; `docs/AUDIT_NOVELTY_SEARCH.md` Sections
   8, 9; `docs/NOVELTY_SEARCH.md` Sections 2, 3.7, 6; `docs/PATENT_SEARCH.md` Sections 2, 4, 5;
   `docs/AUDIT_PATENT_SEARCH.md` Section 6; `docs/LANDSCAPE.md` Sections 1.3 to 1.6, 2, entries
   A01, A02, A19, A20, B01 to B08, C01 to C03, D01 to D08, Sections 4 to 6;
   `docs/TARGET_SURVEY.md` Section 6; `docs/EXTRACTION_STUDY.md` Sections 1, 2, 3.4, 3.5, 5.1,
   5.2, 5.3.1, 5.3.2, 5.4, 5.5, 6, 7 (Sections 5.3.3 and 5.6 not read);
   `docs/DESIGN_SOUNDNESS_MATRIX.md` Sections 1, 2, 8 to 12; `results/e09/tables.md`;
   `docs/EVIDENCE_NIGHTLY.md`; `upstream/FILED.md`; both `EFFORT.md` files; `bench/STATUS.md`,
   `bench/ROADMAP.md`, `bench/AUDIT_01.md` Sections 1, 2; `paper/README.md` Sections 1, 4, 7;
   `paper/AUDIT_01.md` Section 2; the verdict sections of the twelve component audits. Not read:
   `docs/patent/INVENTION_DISCLOSURE.md`.
2. Not read line by line: `docs/RESULTS_E04.md` to `RESULTS_E06.md` (their audits were used as
   the ceiling); the four `FIDELITY.md` files and the two `SCENARIO.md` files (used through the
   extraction study, the audits and the result headers); `bench/DESIGN.md`;
   `docs/PATENT_SEARCH.md` Section 3; the remaining landscape entries beyond the summary table.
3. Landing repository: `home.ts`, `technology.ts`, `research.ts`, `benchmarks.ts`, `carry.ts`,
   `chip.ts`, `about.ts`, `demo.ts`, `site.ts` were read in full; `faq.ts` at the answers
   quoted and in the truncated form of a line listing for the rest; `carry-v0.1.json` through
   its top-level fields and predictor rows; `docs/benchmarks-plan.md` at Sections 2, 3, 6.5,
   6.6 and 17; `blog.ts` at its titles only; `legal.ts` and the remaining `docs/` files not at
   all. `app/llms-full.txt` is a route that renders the same content files. A claim made only
   in a blog post is not in Section 1.2.
4. No experiment was re-run. Counts taken with shell commands are stated with the command.
5. The demand rows cite the landscape record, which was compiled to find work similar to the
   research and not to assess a market. Its silence on a point is not evidence of absence.
6. This document is unaudited. `AGENTS.md`, Section 3.4, rule 1 requires an independent
   examination before it is used.
