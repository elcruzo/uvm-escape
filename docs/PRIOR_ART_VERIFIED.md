# Prior art, verified record: arXiv:2611.26588

Paper: *Verify the Verifier: Specification-Grounded LLM Cross-Checking for Bugs That Escape UVM
Scoreboards*, arXiv:2611.26588v1.

This record replaces the label *secondhand* for the statements listed in Section 2. Every number
and quotation below was read in the primary text. The edits that bring the other documents in
line are listed in `docs/PRIOR_ART_CORRECTIONS.md`; they have not been applied.

## 1. Source and access method

| Item | Value |
|---|---|
| Date accessed | 2026-11-23 |
| Method | `curl` with a browser User-Agent; all four requests returned HTTP 200 |
| Abstract page | `https://arxiv.org/abs/2611.26588v1` |
| PDF | `https://arxiv.org/pdf/2611.26588v1` (7 pages, 207479 bytes, SHA-256 `f05536c6…d83f486`) |
| HTML | `https://arxiv.org/html/2611.26588v1` (136310 bytes, SHA-256 `cb6ed220…ec9422`) |
| TeX source | `https://arxiv.org/e-print/2611.26588v1` (gzip tar, 139541 bytes, SHA-256 `e1e08495…258cdb`): `template-A4.tex` (327 lines), `refs.bib`, two figure PDFs, `IEEEtran.cls` |

Extent of reading:

* `template-A4.tex` was read in full, line by line (all 327 lines, comments included).
  `refs.bib` was read for the entries cited in this record.
* The PDF was converted with `pdftotext`. Each quotation in this record was then matched
  programmatically against the PDF text, which gives the page numbers, and against the HTML text.
  The PDF reference list (pages 6–7) was read in full. The PDF body was not read sequentially a
  second time; its agreement with the TeX source rests on those matches.
* The two figures (Fig. 1 overview, Fig. 2 anomaly breakdown) were not opened. Their captions and
  the prose that describes them were read.
* Locations use the PDF numbering: Sections I–VIII, Table I (benchmark funnel), Table II
  (end-to-end results), and PDF page numbers.

One item was checked outside the paper: `git ls-remote https://github.com/lowRISC/opentitan` on
2026-11-23 lists `refs/heads/earlgrey_1.0.0` and no `refs/tags/earlgrey_1.0.0`.

## 2. Claim-by-claim table

Verdicts: CONFIRMED; CORRECTED (the correct value is given); NOT FOUND IN TEXT; ESTABLISHED (the
repository recorded no value, and the text supplies one).

| # | Claim as recorded in this repository | Verbatim evidence and location | Verdict |
|---|---|---|---|
| C1 | Authors (no value recorded) | "Ana E. Sanchez Villalobos, Michael D. Quinn, Aakash Tyagi, Minh D. Luu, David Kebo Houngninou", "Texas A&M University, College Station, TX, USA" (author block, p. 1; same list on the abstract page) | ESTABLISHED |
| C2 | Submitted November 2026 | "[Submitted on 19 Nov 2026]"; "[v1] Thu, 19 Nov 2026 18:45:54 UTC" (abstract page). PDF margin stamp: "arXiv:2611.26588v1 [cs.SE] 19 Nov 2026" (p. 1) | CONFIRMED (19 November 2026) |
| C3 | Four OpenTitan IPs: PWM, PATTGEN, SPI Host, CSRNG | "four IPs from OpenTitan [13] (tag earlgrey_1.0.0): PWM (Pulse-Width Modulator), PATTGEN (Pattern Generator), SPI Host and CSRNG" (Sec. V-A, p. 4) | CONFIRMED |
| C4 | 564 inserted bugs | "Of 564 bugs inserted into four OpenTitan IPs" (abstract, p. 1); Table I row "Bugs inserted (at least)": 62, 124, 60, 318, total 564 (p. 4) | CONFIRMED; Table I qualifies the figure as "at least" |
| C5 | 68 candidate escapes | "68 are candidate scoreboard escapes: non-equivalent, exercised by the tests, yet passing" (abstract); Table I row "Evaluated (candidate escapes)": 24, 16, 16, 12, total 68 | CONFIRMED |
| C6 | 41 confirmed | "The framework confirmed 41 as scoreboard escapes with assertions failing on the buggy design and proven on the original" (abstract); Table I row "Confirmed by the framework": 15, 8, 14, 4, total 41 | CONFIRMED |
| C7 | PWM 15/24 | "15 of 24 in PWM, 8 of 16 in PATTGEN, 14 of 16 in SPI Host and 4 of 12 in CSRNG" (Sec. VI-A, p. 5); Table II | CONFIRMED |
| C8 | PATTGEN 8/16 | Same sentence; Table II | CONFIRMED |
| C9 | SPI Host 14/16 | Same sentence; Table II | CONFIRMED |
| C10 | CSRNG 4/12 | Same sentence; Table II | CONFIRMED |
| C11 | Simulator: Cadence Xcelium via dvsim | "Their regression tests run through OpenTitan's dvsim flow on Cadence Xcelium" (Sec. V-A, p. 4). No Xcelium version is given | CONFIRMED |
| C12 | Formal tool: JasperGold 2024.09 | "Formal verification uses Cadence JasperGold version 2024.09 with a 900 s proof time limit; an assertion not decided within that time is classified as undetermined" (Sec. V-C, p. 5) | CONFIRMED |
| C13 | 900 s limit | Same sentence | CONFIRMED |
| C14 | LLMs used (no value recorded) | Framework: "The three LLMs (Anomaly Cross-Checker, Generator and the Adversarial Challenger) use Claude Opus 5.5 with adaptive reasoning at high effort" (Sec. V-C, p. 4). Benchmark construction: "This tool inserts one LLM-written, single-line mutation per run into a functional region of the RTL, using GPT-4o-mini" (Sec. V-B, p. 4) | ESTABLISHED |
| C15 | OpenTitan version `earlgrey_1.0.0` | "(tag earlgrey_1.0.0)" (Sec. V-A, p. 4); reference [13]: "release tag earlgrey_1.0.0, commit 5f6c2406. Apache License 2.0" (p. 7) | CONFIRMED. The paper calls it a tag. Upstream it is a branch (Section 1) |
| C16 | Commit `5f6c2406` | Reference [13] only, as above (p. 7). The body text gives no commit. The paper gives the 8-digit abbreviation only | CONFIRMED |
| C17 | PWM scoreboard "never measures the phase delay" | "The scoreboard of the OpenTitan PWM controller, for example, never measures the phase delay, skips pulses with 0% and 100% duty cycles, and silently discards any pulse whose period differs from the expected one, so a bug that changes the period is never compared and the regression still reports a PASS" (Sec. I, p. 1) | CONFIRMED |
| C18 | "skips pulses with 0% and 100% duty cycles" | Same sentence | CONFIRMED |
| C19 | "silently discards any pulse whose period differs from the expected one" | Same sentence | CONFIRMED |
| C20 | Stated limitation, quoted as "the framework cannot activate new behavior" (also "cannot activate new behavior") | The string "cannot activate" occurs in none of the PDF, the HTML or the TeX source. The nearest statement is: "Activating a non-activated mutant would require new stimulus, which is outside the scope of this work: the framework inspects the regression tests the team already runs. Its reproduction step already writes directed tests (Section IV-E), so extending it to activate such mutants is a natural next step" (Sec. III, p. 2) | NOT FOUND IN TEXT. The quotation marks must be removed or the quotation replaced by the sentence above |
| C21 | First-of-kind claim wording (no value recorded) | "To our knowledge, this is the first framework to use an LLM to cross-check passing regression traces against the specification and formally qualify each scoreboard escape" (Sec. I, p. 1; bold in the source). Abstract: "to our knowledge the first framework whose LLM-based Anomaly Cross-Checker examines a passing regression's traces against the specification". Conclusion: "To our knowledge, Verify the Verifier is the first framework to do so" (Sec. VIII, p. 6) | ESTABLISHED |
| C22 | 86 of 167 generated assertions fail on the reference RTL | "86 of the 167 assertions failed on the reference RTL" (Sec. VII, p. 6); "Fewer than half of the assertions that reached formal verification qualified (71 of 167), and almost all others were false positives (86)" (Sec. VI-C, p. 5); Table II totals: Caught 71, Wrong 86, Other 10 | CONFIRMED |
| C23 | Whether an artifact or repository is released | No statement. The text contains no code, data or benchmark URL and no availability statement; the only repository URL is OpenTitan's (reference [13]). The abstract page shows no comments field | NOT FOUND IN TEXT (no release is announced) |
| C24 | `docs/RESEARCH_PLAN.md` line 56: the paper's "skips 0%/100%, discards period mismatches" (in quotation marks) | Not a verbatim string. The verbatim sentences are C17–C19 and "The PWM scoreboard compares only pulses whose period matches its prediction, silently skipping the rest, and never measures the phase delay" (Sec. V-A, p. 4) | CORRECTED: it is a paraphrase; quote C18 and C19 verbatim or drop the quotation marks |
| C25 | `README.md` Section 8 table, Stimulus: "Existing passing regression traces"; `docs/RESEARCH_PLAN.md`: cross-checks "existing passing regression traces" | True of the Anomaly Cross-Checker: "Each selected test is then re-run at its original seed with waveform dumping enabled for the target module, so that the ACC sees exactly the behavior the passing regression produced" (Sec. IV-B, p. 3). Incomplete for the framework: "For an assertion that fails, JasperGold produces a counterexample: a cycle-by-cycle trace of input values that drives the design from reset to a state that violates the assertion" (Sec. IV-D, p. 3), and "For each counterexample, the Adversarial Challenger writes a directed test with the testbench's own sequences" (Sec. IV-A, p. 3) | CORRECTED: observation uses existing passing regression traces; confirmation then produces a formal counterexample trace and a new directed UVM test, both outside the regression |
| C26 | `README.md` Section 8 table, Confirmation: "Formal proof of the assertion" | "We call an assertion qualified when three conditions hold: it has a cex on the mutant, it is proven on the reference RTL, and its precondition cover is reached on the reference RTL" (Sec. III, p. 2). "In 36 of the 41, the Adversarial Challenger's directed test fired the qualified assertion on the mutant, the same test left it silent on the reference, and OpenTitan's scoreboard reported a pass" (Sec. VI-A, p. 5) | CORRECTED: counterexample on the mutant, non-vacuous proof on the reference RTL, and, for 36 of 41, reproduction by a directed UVM test that the scoreboard passes |
| C27 | JasperGold confirms LLM-generated assertions (a commercial formal tool) | "formal verification either proves each assertion or falsifies it with a counterexample" (Sec. I, p. 1); C12 | CONFIRMED |
| C28 | `README.md` Section 8 table, Toolchain: "Commercial" | C11, C12, C14 | CONFIRMED |
| C29 | `docs/SELF_REVIEW_01.md` E1: the claim "The paper used *tag* `earlgrey_1.0.0` (commit 5f6c2406)" is marked INCORRECT | The paper does state both: "(tag earlgrey_1.0.0)" (Sec. V-A) and "release tag earlgrey_1.0.0, commit 5f6c2406" (reference [13]) | CORRECTED: as a report of the paper the claim is accurate; the inexact designation ("tag" for a branch) is the paper's own. The repository's finding that no such tag exists stands |

Totals: 20 CONFIRMED, 4 CORRECTED, 2 NOT FOUND IN TEXT, 3 ESTABLISHED.

## 3. Definitions and method of the paper

### 3.1 Scoreboard escape

Two definitions are given.

* Introduction (Sec. I, p. 1): "We define a scoreboard escape as a bug that passes the full
  regression yet still violates a specification requirement."
* Problem formulation (Sec. III, p. 2): "We define a *scoreboard escape* as a bug for which every
  test in the regression passes, with no UVM_ERROR or UVM_FATAL reports, while the design still
  violates a specification requirement that the scoreboard does not check or checks incorrectly.
  Such escapes arise because the scoreboard checks only the behavior its monitors capture, and
  only under the conditions that the regression tests exercise."

The definition is relative to a bug in the design and to a given regression. It is not a property
of the checker over all traces.

A *candidate* escape and a *confirmed* escape are distinguished (Sec. V-B, p. 4): "We call these
68 mutants candidate escapes: they pass every test and change the design's behavior, but only a
qualified assertion establishes that the change violates a stated requirement. The 41 mutants the
framework detects (Table I) are therefore confirmed escapes. Some of the other 27 may violate no
stated requirement, so the true detection rate is at least 41 of 68."

### 3.2 Qualified detection

Sec. III, p. 2: "We call an assertion *qualified* when three conditions hold: it has a cex on the
mutant, it is proven on the reference RTL, and its precondition cover is reached on the reference
RTL. An assertion with a cex on the reference RTL is a *false positive*. Vacuous and undetermined
assertions are not qualified." The reference RTL is an evaluation instrument: "The reference RTL
is used only because the bugs are injected, as an evaluation instrument, not as a framework
requirement."

### 3.3 Mutant generation and filtering

* Generator: BugGen [6], used only to build the benchmark. "BugGen is not part of our framework;
  we use it only to build this benchmark" (Sec. II, p. 2). "This tool inserts one LLM-written,
  single-line mutation per run into a functional region of the RTL, using GPT-4o-mini. We invert
  its acceptance rule: a mutant that compiles and passes the complete regression is kept as an
  escape candidate, and one that fails any test is set aside, because the regression already
  detects it" (Sec. V-B, p. 4).
* Filter 1, deduplication: "identical mutants, and mutants that differ only by an operator
  equivalent at the given width (e.g., ~ vs. ! on a one-bit signal), are merged."
* Filter 2, equivalence, in JasperGold: "we place the reference and the mutant side by side in
  JasperGold, driven by the same clock, reset and inputs, and ask the tool to prove that their
  outputs are equal on every cycle, with the inputs unconstrained except for legal register
  writes in PWM and the design's own embedded assumptions in CSRNG." Undetermined mutants are
  excluded.
* Filter 3, activation: "simulates the reference and the mutant under the regression and compares
  their traces signal by signal. A real mutant whose outputs are identical to the reference's is
  never exercised by the regression, so no trace-based method can observe it."
* Further exclusions ("misc"): mutants that "do not elaborate in JasperGold, leave an output
  undriven, reside in a submodule the checker cannot be bound to, or produce traces that exceed
  the LLM's context window."

Table I (p. 4), verbatim figures:

| | PWM | PATTGEN | SPI Host | CSRNG | Total |
|---|---|---|---|---|---|
| Bugs inserted (at least) | 62 | 124 | 60 | 318 | 564 |
| Pass all regression tests | 46 | 84 | 50 | 61 | 241 |
| − Duplicate | 3 | 33 | 10 | 4 | 50 |
| − Equivalent | 4 | 7 | 14 | 9 | 34 |
| − Undetermined | 3 | 3 | 0 | 19 | 25 |
| − Not activated | 2 | 22 | 10 | 14 | 48 |
| − Misc | 10 | 3 | 0 | 3 | 16 |
| Evaluated (candidate escapes) | 24 | 16 | 16 | 12 | 68 |
| Confirmed by the framework | 15 | 8 | 14 | 4 | 41 |

Table II (p. 5), verbatim figures:

| | Tested | Confirmed | Reproduced | Caught | Wrong | Other |
|---|---|---|---|---|---|---|
| PWM | 24 | 15 | 15 | 28 | 27 | 6 |
| PATTGEN | 16 | 8 | 8 | 11 | 31 | 0 |
| SPI Host | 16 | 14 | 12 | 25 | 19 | 3 |
| CSRNG | 12 | 4 | 1 | 7 | 9 | 1 |
| Total | 68 | 41 | 36 | 71 | 86 | 10 |

### 3.4 The framework (Sec. IV)

Five steps (Sec. IV-A, p. 2–3): Observation, Cross-checking, Assertion generation, Formal check,
Reproduction. "Three of them use an LLM (the Anomaly Cross-Checker, the Generator, and the
Adversarial Challenger); the other two are deterministic."

* Observation: selected regression tests are re-run with waveform dumping and each trace becomes a
  "signal digest" of "every signal of the target module, including internal ones, sampled at every
  rising clock edge" (Sec. IV-B). The target for PWM is `pwm_core` (Sec. V-A).
* Anomaly Cross-Checker (ACC): receives the specification and the digest. "The ACC never sees the
  RTL" (Sec. I). It reports behaviour that may contradict the specification.
* Generator: writes SystemVerilog assertions from the specification, the anomaly report, the RTL
  interface and an RTL excerpt.
* Specification: "OpenTitan's own documentation of each IP (overview, theory of operation,
  programmer's guide, register and interface descriptions), concatenated in a single file. PWM
  consisted of 655 lines ... We add no clauses, annotations nor corrections; where the
  documentation and the RTL disagree, the documentation is kept as is" (Sec. V-A, p. 4).

### 3.5 What the formal step does and does not do

It does the following.

* It checks the LLM-generated assertions on the design: "The checker module is checked with
  JasperGold on the DUT under a time limit on the proof run" (Sec. IV-D, p. 3). "Checker module"
  here means the bound assertion module, not the UVM scoreboard: "A binder then wraps all
  remaining assertions into a single checker module that is attached to the DUT with a
  SystemVerilog bind" (Sec. IV-C).
* It returns, per assertion, "proven, counterexample (cex), or undetermined", with a cover on the
  antecedent to detect vacuity.
* It produces an off-regression trace: "a cycle-by-cycle trace of input values that drives the
  design from reset to a state that violates the assertion. This trace is the input to the
  Adversarial Challenger."
* In benchmark construction it proves or refutes mutant/reference equivalence (Section 3.3).

It does not do the following, on the evidence of the text.

* The scoreboard, monitor and reference model are not formal objects anywhere in the paper.
  JasperGold is applied to the RTL with bound assertions and to the mutant/reference pair. That
  the scoreboard accepts a behaviour is established by simulation only: the directed test "runs
  in the native environment, to show the assertion firing while the scoreboard still reports a
  pass" (Sec. IV-A).
* The directed test replays the counterexample; it is not a search: "Its task is to reproduce the
  trace, not to search for a different attack" (Sec. IV-E, p. 4). It "drives only the inputs the
  testbench can drive, through the testbench's own UVM register-access tasks".
* The assertions checked are those derived from anomalies seen in regression traces. The
  specification-only variant (no trace) "detected 11 of the 68 candidate escapes, compared with
  41 for the full framework" (Sec. VI-B, p. 5).

### 3.6 The scoreboard blind spots stated for the four IPs

Sec. V-A, p. 4: "All four scoreboards have blind spots in their transaction-level checking. The
PWM scoreboard compares only pulses whose period matches its prediction, silently skipping the
rest, and never measures the phase delay. The PATTGEN scoreboard compares only the serialized
data bits and checks neither the clock divider's timing nor the idle output levels. The SPI Host
scoreboard compares only the transmitted and received bytes; chip-select timing parameters are
never checked. The CSRNG scoreboard compares the generated bits and the command status, but not
the alert outputs: its error test turns off the fatal-alert check, and only field-encoding errors
are tested to raise the recoverable alert."

These are statements in prose. The paper does not say how they were obtained and gives no file or
line references for them.

### 3.7 Tests and seeds

* Regression contents: "a set of functional tests from its test plan (4 for PWM, 5 for PATTGEN,
  12 for SPI Host and 5 for CSRNG). The shared register, alert and bus-integrity tests are
  excluded because they do not exercise the block's function. One SPI Host test (status_stall) is
  also excluded, because it fails on the unmodified reference at the fixed seed" (Sec. V-A, p. 4).
  The tests are not named, apart from `status_stall` and a mention of "PWM's smoke test" (Sec.
  IV-B).
* Seeds: "each regression test ran at one seed" (Sec. VII, p. 6). The seed values are not given.
  Selected tests are "re-run at its original seed" (Sec. IV-B).
* Test selection for the ACC: "A test is selected if it covers at least one coverage item that no
  other test covers, or if it exercises a region of the design whose coverage still has holes"
  (Sec. IV-B, p. 3).
* Runs: "We evaluate each mutant with one framework run (two Generator runs for PWM20 ...)" (Sec.
  V-C).

### 3.8 Related work cited

The reference list has 13 entries (p. 6–7).

* Testbench qualification and mutation: one entry, Certitude, cited as [8], M. Hampton and
  S. Petithomme, "Leveraging a commercial mutation analysis tool for research", TAIC
  PART-MUTATION 2007. Text: "Mutation-based testbench qualification, available commercially in
  Certitude [8], has long inspected passing regressions by injecting faults and checking whether
  any test detects them. It grades the testbench rather than repairing it, and it re-runs the
  regression for every fault" (Sec. II, p. 2). MCY is not cited; the string "MCY" does not occur.
* Bug insertion: BugGen [6] (MLCAD 2025).
* Oracle problem: nothing is cited. The word "oracle" does not occur in the paper.
* LLM debugging and repair: VCDiag [1], MEIC [2], UVLLM [3].
* LLM assertion generation: AssertLLM [7], Spec2Assertion [5], Radu et al. [10].
* LLM stimulus and testbench generation, benchmarks, survey: LLM4DV [4], Ye et al. [9], FIXME
  [11], Bennett and Eder [12].
* OpenTitan [13].

No work on formal verification of testbenches or checkers, and no work on formal test or trace
generation, is cited.

## 4. Stated limitations and future work

Limitations stated in the text:

1. Non-activated mutants are out of scope (Sec. III, p. 2; quoted in row C20). Table I removes 48
   such mutants.
2. A trace-based check detects only violations of stated requirements: "Only a mutant that
   violates a stated requirement can be detected by such a check, including ours" (Sec. III).
3. Assertion quality: "The weakest link is not finding the anomaly but writing the assertion that
   captures it" (Sec. VIII). "These assertions fail for two reasons: they require tighter timing
   than the RTL implements, or they encode a documented requirement that the RTL does not follow"
   (Sec. VII).
4. Without a bug-free reference a human decides: "each failing assertion goes to an engineer
   together with its anomaly and its counterexample, who decides whether it reveals a bug or is
   itself wrong" (Sec. VII).
5. ACC misses: "The ACC missed 13 candidate escapes, mostly where documented behaviors the RTL
   does not follow drew its attention or a trace exceeded the context window" (Sec. VII).
6. Reproduction: "The Challenger did not reproduce 5 of the 41 detections, mainly because the
   testbench's own sequences cannot produce the counterexample's stimulus" (Sec. VII).
7. Threats to validity (Sec. VII, p. 6): "Each mutant was evaluated with one framework run, and
   each regression test ran at one seed, since our goal was to demonstrate the framework rather
   than grade these testbenches. OpenTitan's own configuration runs these tests with more seeds,
   so some of the 68 escapes might be caught by other seeds; such escapes reveal a gap in the
   stimulus rather than in the scoreboard's checks, and the framework still finds them." Training
   exposure of the LLM to OpenTitan is also named.

Documentation/RTL contradictions reported on the unmodified designs (Sec. VI-D, p. 5–6): 9
anomalies (PWM 1, PATTGEN 6, SPI Host 1, CSRNG 1). For PWM: "the documentation describes an
output register that delays the pin by one cycle; the RTL drives the output combinationally."

Future work stated in the text:

1. "Our main next step is to give the Generator the design's timing without exposing its logic"
   (Sec. VII).
2. "reading traces in parts addresses this" (ACC context limit).
3. "letting it write new sequences would close this gap" (Challenger).
4. "Finally, the whole flow can be executed as an autonomous agent that rewrites failing
   assertions and generates new stimulus, while the formal check keeps every report trustworthy."
5. Activation of non-activated mutants by directed tests: "a natural next step" (Sec. III).

Not announced: formal search, formal modelling of the scoreboard or monitor, and any analysis of
the checker as an object in itself. New stimulus is announced, by LLM-written tests and sequences
(items 3–5), not by formal search.

## 5. Implications for positioning

### 5.1 Done by the paper; not to be claimed as new

1. The term "scoreboard escape" and its definition (Section 3.1). This repository uses the term;
   it is theirs.
2. The three gaps of the `earlgrey_1.0.0` PWM scoreboard (no phase-delay measurement, 0%/100%
   duty skipped, period mismatches discarded) are stated in the paper (C17–C19, Section 3.6).
   Rediscovering them is a validation of a method, not a finding.
3. Corresponding blind spots are stated for PATTGEN, SPI Host and CSRNG (Section 3.6).
4. Traces outside the regression on which the real scoreboard passes while a
   specification-derived property fails. The paper obtains them per mutant: a JasperGold
   counterexample on the mutant RTL, replayed as a directed UVM test, with "OpenTitan's scoreboard
   reported a pass" for 36 of 41. A claim that the prior art is confined to regression traces is
   therefore inaccurate (C25); only its observation step is.
5. Realising an escape as an RTL mutant that passes the native UVM environment and violates the
   specification. All 41 confirmed escapes are such mutants.
6. Formal qualification of a specification-derived property against a reference RTL with a
   vacuity check (Section 3.2).
7. Documentation/RTL contradictions in these IPs, including the PWM output register (Section 4).
   An oracle derived from the PWM documentation alone will meet that contradiction.
8. The observation that mutation-based qualification (Certitude) grades a testbench by re-running
   the regression per fault.

### 5.2 Open after the paper, on the evidence of its text

1. The checker as the object of formal analysis. The paper has no formal model of a scoreboard,
   monitor or reference model, and does not announce one (Sections 3.5, 4).
2. Search over a checker's acceptance set. The paper's off-regression traces are counterexamples
   to assertions that originate in anomalies an LLM saw in regression traces of a given mutant.
   Nothing in the paper enumerates or bounds the behaviours a scoreboard accepts.
3. Escapes not tied to a supplied mutant. Every escape in the paper starts from a BugGen
   single-line mutation that passed a regression run at one seed; 48 non-activated mutants and
   25 undetermined ones were discarded.
4. Incompleteness of the checker (rejection of a specification-legal trace). The paper does not
   address false alarms by a scoreboard. Its "false positive" denotes an assertion that fails on
   the reference RTL.
5. A fixed, hand-formalised specification oracle. The paper's reference properties are
   LLM-generated per anomaly; 86 of 167 failed on the reference RTL.
6. Evidence for the stated blind spots. They are asserted in prose without derivation or source
   locations (Section 3.6).
7. The checker on current OpenTitan `master`. The paper studies `earlgrey_1.0.0` only.
8. An open-source toolchain and a released artifact. The paper uses Xcelium, JasperGold and a
   proprietary LLM, and announces no release (C23).

### 5.3 Limits of this section

The paper's stated future work includes new stimulus, new sequences written by the Challenger and
activation of non-activated mutants. Generation of off-regression stimulus as such is therefore
neither absent from the paper nor unannounced. The difference this project can support from the
text is narrower: the object searched (the checker's acceptance boundary against a fixed oracle)
and the means (bounded formal search without a supplied mutant). Whether other published work
covers that ground is not settled by this paper, which cites one mutation-analysis reference and
none on formal analysis of testbenches.
