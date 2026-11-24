# Audit of the novelty search record (`docs/NOVELTY_SEARCH.md`)

Project: uvm-escape. Date: 2026-11-24. Author: an examining agent (subagent) that did not write
the record under audit and received the record, not its author's conclusions
(`AGENTS.md`, Section 3.4, rule 1). Status: delivered; not itself audited. No file other than
this one was created or edited in the repository. Nothing was committed or pushed.

## Contents

1. Scope, method, sources obtained in full
2. C1 and Agarwal and Gupta (2010)
3. C4 and CompMon (2011)
4. C2, C5, C6 and the two-direction works
5. The recalled works
6. Terminology
7. Results of the additional searches
8. Verdict on the record and corrected per-contribution verdicts
9. Supported and unsupported contribution sentences

## 1. Scope, method, sources obtained in full

### 1.1 Scope

The object of this audit is `docs/NOVELTY_SEARCH.md` (first edition, 2026-11-24, 628 lines): its
six verdicts (C1 to C6), its characterisation of the prior works on which those verdicts turn,
its thirteen citations marked RECALLED, its terminology note, and its list of unsearched
sources. The project side was read in `docs/RESULTS_E03.md`, `docs/RESULTS_E04.md` (revision 2,
Sections 1 to 3), `docs/RESULTS_E06.md` (revision 2, Sections 1 to 3.1), `spec/silent_defaults.md`,
`docs/DESIGN_SOUNDNESS_MATRIX.md` (Sections 1 to 4) and the Introduction of `paper/main.tex`
(lines 146 to 200, 2466 to 2474).

### 1.2 Evidence labels

| Kind of statement in this document | Label (`AGENTS.md`, Section 3.1, rule 2) |
|---|---|
| What a fetch, an API call or a program check returned | verified; the command or endpoint is named in Section 1.3 or beside the statement |
| What an external work says or does | secondhand; the source is the work itself, read directly by this audit in the copy named in Section 1.4 |
| What an abstract says, where only the abstract was read | secondhand; the route (archived publisher page, or OpenAlex metadata) is named |
| Statements about this repository | verified; `file:line` or path |

Quotation rule (`AGENTS.md`, L1). Every passage in quotation marks was read by this audit in the
text extracted from the fetched primary PDF. Line-break hyphens of two-column PDFs are removed;
nothing else is changed. Abstracts obtained only through the OpenAlex metadata service are
paraphrased and not quoted. No output of a summarising tool is used anywhere in this document;
the WebFetch and WebSearch tools were not used.

Page numbers are PDF page indices of the copy fetched. The DVCon PDFs of 2010 and 2011 carry no
printed page numbers; the PDF of Cerisier et al. carries printed numbers equal to the PDF index.

### 1.3 Method

| Item | Value |
|---|---|
| Date | 2026-11-24 |
| Fetching | `curl` with a browser User-Agent into a new scratch directory `/tmp/nov_audit/` outside the repository |
| Text extraction | `pdftotext` (Poppler, Homebrew), one call per page, so that every passage has a page index |
| Reading | The extracted text was printed and read by the examining agent. "In full" below means every page of the extracted text was read in sequence |
| Bibliographic confirmation | Crossref REST API (`https://api.crossref.org/works?query.bibliographic=...`), 23 queries; OpenAlex API (`https://api.openalex.org/works`), 6 calls |
| Abstracts of Springer chapters | Archived publisher pages, `https://web.archive.org/web/2021id_/https://link.springer.com/chapter/<doi>` |
| Citation-forward search | Semantic Scholar Graph API (`/paper/search/match`, `/paper/<id>/citations`), keyless, with retries after HTTP 429 |
| DVCon archive | `https://dvcon-proceedings.org/?s=<term>`: five title look-ups and six topical terms |
| Quotation check of the record | The 171 quoted strings of 30 characters or more in the record were matched by program against the texts of nine works fetched here; every quotation the record attributes to those nine works matched (24 strings). No mismatch was found. Not re-checked: the record's quotations from works this audit did not fetch (Section 1.5) |
| Local copies | The scratch directory was removed at the end of the session (`AGENTS.md`, Section 10, rule 3). SHA-256 prefixes of the PDFs are in Section 1.4 |

### 1.4 Sources obtained, with reading depth

| # | Work | Copy fetched | Pages | SHA-256 prefix | Depth of reading in this audit |
|---|---|---|---|---|---|
| 1 | A. Agarwal, G. Gupta, "Combining Simulation with Formal Techniques to Reduce the Overall Verification Cycle", DVCon U.S. 2010 | `dvcon-proceedings.org/wp-content/uploads/combining-simulation-with-formal-techniques-to-reduce-the-overall-verification-cycle.pdf` | 6 (page 6 empty) | `3d885637dd4b4363` | In full |
| 2 | R. Adler, S. Krstić, E. Seligman, J. Yang, "CompMon: Ensuring Rigorous Protocol Specification and IP Compliance", DVCon U.S. 2011 | `dvcon-proceedings.org/wp-content/uploads/compmon-ensuring-rigorous-protocol-specification-and-ip-compliance.pdf` | 8 | `651cc6736fd82554` | In full |
| 3 | R. Chi, X. Chen, "Reusing Testbench Components in a Hybrid Simulation-Formal Environment", DVCon U.S. 2010 | same archive | 6 | `5350a27868dbde08` | In full |
| 4 | F. Cerisier, A. Carmagnat, A. Basili, G. Curchod, "Qualification of a Verification IP under Requirement Based Verification standards", DVCon Europe 2018 | same archive | 8 | `c39448c7594e0daf` | In full |
| 5 | P. Basu et al., "Formal Verification Coverage: Are the RTL-Properties Covering the Design's Architectural Intent?", DATE 2004, pp. 668 to 669 | `past.date-conference.com/proceedings-archive/2004/DATE04/PDFFILES/IP1_03.PDF` | 2 | `16de84268b0948eb` | In full (the formulas are not legible in the extracted text) |
| 6 | S. Scaria, S. Sood, E. Seligman, "Let's be Formal While Talking About Verification Quality: A Novel Approach to Qualify Assertion Based VIPs", DVCon U.S. 2018 (year and region as the archive page states them; Semantic Scholar gives 2017) | same archive | 6 | `58ab06af5770050a` | In full. Found by this audit (Section 7); not in the record |
| 7 | A. Cimatti, A. Micheli, I. Narasamdya, M. Roveri, "Verifying SystemC: a Software Model Checking Approach", FMCAD 2010 | `es.fbk.eu/people/roveri/tests/fmcad2010/fmcad2010.pdf` (authors' copy) | 9 | `4802842d1e85cb8a` | In part: abstract, and every sentence on language coverage and limitations (pages 8 and 9), located by keyword |
| 8 | M. Barnett, L. Nachmanson, W. Schulte, MSR-TR-2001-56, June 2001 | `microsoft.com/en-us/research/wp-content/uploads/2001/06/tr-2001-56.pdf` | 18 | `292292b2763a6a73` | In part: pages 1 to 3 and 17 by sentence; pages 4 to 16 by the sentences on non-determinism and conformance failure |
| 9 | G. Jahangirova, D. Clark, M. Harman, P. Tonella, "Test Oracle Assessment and Improvement", ISSTA 2016 | `discovery.ucl.ac.uk/1493269/1/main.pdf` | 12 | `6876ab05596ee6f2` | In part: pages 1 to 4 (definitions and both detection procedures) |
| 10 | A. Francalanza et al., "A Foundation for Runtime Monitoring", RV 2017 | University of Malta repository, handle 123456789/23059 | 22 | `b8bf4a7c7a80a69b` | In part: page 3 and Definitions 1 to 3 (pages 10 to 12) |
| 11 | L. Aceto, A. Achilleos, A. Francalanza, A. Ingólfsdóttir, K. Lehtinen, "An Operational Guide to Monitorability", arXiv:1906.00766v1 | `arxiv.org/pdf/1906.00766` | 26 | `72a326ec85abbcac` | In part: pages 2 to 6 (Definitions 3 to 5) |

### 1.5 Not obtained

| Work | Attempt | Result |
|---|---|---|
| Basu et al., IEEE TCAD 25(10), 2006 (journal version) | Not attempted beyond Crossref | Bibliographic record only (doi 10.1109/tcad.2005.859490, pp. 1922 to 1934) |
| "Beyond Mutation Coverage" (OpenReview forum `Hbh2iIrUj6`) | Section 7, row 5 | HTTP 403 on every endpoint |
| The Accordant documentation page quoted in the record, Section 3.2, row 1 | Not attempted | The record's quotation from it is not re-checked |
| Memarian et al. (PLDI 2016), ETSI ES 201 873-1, Bauer et al. (TOSEM 2011), Parizy and Iwashita (DVCon 2011), van der Schoot et al. (DVCon 2011), Busch (DVCon 2013) | Not attempted (outside the tasks of this audit) | The record's characterisations of these stand unexamined |

## 2. C1 and Agarwal and Gupta (2010)

### 2.1 Exact account of the paper

| Question | Finding | Location |
|---|---|---|
| What artifact is verified | A design: a multi-channel DMA with an OCP master port, "approximately half a million gates". The paper is a methodology report on three uses of the Synopsys Magellan hybrid tool: dead-code detection, detection of over-constrained formal environments, and reuse of passive testbench components. | pp. 1 to 3 |
| Against what | Assertion IP for OCP and custom assertions (formal part); the simulation testbench's reference model inside the scoreboard (simulation part). | p. 3 |
| Technique | Hybrid formal: formal engines generate stimulus and coverage counterexamples; the tool's built-in simulator (VCS) executes them. | pp. 1, 4 |
| Is the scoreboard seen by the formal engines | No. The testbench file is added with a command that hides it from them: "add_env_inline command prevents the Magellan formal engines from seeing the testbench code that was encapsulated within Verilog file tb_inst_inline.v." | p. 3, step 3 |
| How the scoreboard receives traces | "This method allows exhaustive constraint random simulation, generated during random simulation phase (of Hybrid Formal Tool) and during replay of Formal traces into the Simulator to be passed to Monitors and Scoreboard." | p. 2 |
| Kind of checker | Production class-based testbench code (VMM, with a DesignWare OCP VIP and a RAL package): "Reference Model integrated into scoreboard is a non cycle accurate model mimicking complex DUT behavior." The code is used directly; no model of it is written. | p. 3 |
| Stated purpose of the reuse | To validate the formal constraint model: "validating Formal constraint model against passive testbench components". Section 4 is titled "VALIDATING FORMAL CONSTRAINTS MODEL AGAINST PASSIVE TESTBENCH'S COMPONENTS". The four listed objectives begin with "Validate monitors and scoreboard against Formal verification environment." | pp. 2, 3 |
| Error direction | None is defined for the scoreboard. A mismatch is treated as a discrepancy between two environments or between reference model and DUT; which side is at fault is not classified. | pp. 3, 5 |
| What is reported | Line coverage 53% to 73% after dead-code exclusion; one over-constraint found; for the reuse, one sentence: "Our initial runs have already shown us good promise as we were already able to identify a mismatch with reference model for the OCP Master Commands." The mismatch is not analysed. | pp. 2 to 4 |

Chi and Chen (2010), read in full, describe the same tool and setting and state the same
separation: "We had to make sure that the code only seen by the simulator in the hybrid-formal
set up did not contain any logic feeding into the fan-in cone of an assertion targeted by formal
engines or used as a constraint." (p. 3). Their reference model is SystemC and their response
checkers are VMM classes (p. 2). They report no discrepancy; the result is stated as "Initial
experiments at Entropic showed promise" (p. 1) and "Although we did not have the time to
reproduce test results on the entire block" (p. 4).

### 2.2 Comparison with C1

| Element of C1 (as built: `docs/RESULTS_E03.md`, Section 2) | Agarwal and Gupta 2010 |
|---|---|
| The unmodified RTL drives the checker | Present. The real DUT drives the real monitors and scoreboard. |
| The checker is inside the model the solver reasons about (`conf_rtl.sv`: RTL, checker port, oracle in one product machine) | Absent. The scoreboard is hidden from the formal engines and runs in the simulator. |
| The search target is a rejection by the checker (`c_reject`) | Absent. The engines target assertions and structural coverage goals of the DUT; a scoreboard mismatch is a by-product of simulating the resulting stimulus. |
| An independent oracle decides that the rejected behaviour is legal (`c_reject_clean`; four checks) | Absent. |
| A false alarm of the scoreboard is reported | Not reported. One unclassified mismatch is reported. |

### 2.3 Decision for C1

The record's verdict **PARTLY ANTICIPATED is right**. It is neither too weak nor too strong, with
two corrections to the record's text.

1. **OVERSTATED** (record, Section 3.1, verdict paragraph): "In that setting a rejection of the
   real design by the testbench's own checker is reachable by the engine". The engine does not
   see the checker in either 2010 paper (quotations in Section 2.1). A rejection is observable
   when a trace that the engine produced for another goal is simulated; it is not a state the
   engine can target or reach by search. The correct statement of the setting: simulation
   scoreboards have been co-executed with formal-engine-generated stimulus on the real design.
2. **Omission**: the paper reports one mismatch with the reference model and does not say whether
   the design or the reference model was wrong. The record's "no false alarm of the scoreboard
   is reported in the passages read" is confirmed for the whole paper.

The paper would defeat the sentence "a production simulation scoreboard has not before been
exercised by stimulus that a formal tool generated on the real design". The project's documents
do not contain that sentence and must not. The paper does not defeat C1 as the record words it
(record, Section 1.1, row C1), because that wording requires a formal model of the checker
composed with the RTL and a search for the rejection.

One adjacent anticipation is missing from the record's C1 table: Jahangirova et al. (2016),
Section 3.1, search the real program's reachable states for a state on which an existing
assertion oracle fails although the behaviour is correct (quotation in Section 4.4). That is the
logical form of C1 in software testing, with a search-based test generator in place of a model
checker and a human in place of the oracle.

## 3. C4 and CompMon (2011)

### 3.1 Exact account of the paper

| Question | Finding | Location |
|---|---|---|
| What artifact is verified | A compliance monitor for an Intel-internal interconnect fabric protocol, and with it the rule set of the specification: "We describe a rigorous approach to check that the monitor and the set of compliance rules it implements are complete, consistent and correct." | p. 1 |
| Kind of checker | A monitor IP in synthesizable assertion code, not class-based testbench code: "It is a standalone SV module and is written in the synthesizable subset of SV with SV Assertions (SVA)". It is a rule monitor; it has no reference model or predictor. | p. 2; repeated p. 4 |
| Is the checker production code | Yes: "CompMon has been deployed to seven disjoint verification environments so far, both SoftIP providers and CPU design teams." | p. 1 |
| Is a model of the checker written by hand | No. The monitor code is given to the formal tool directly. | p. 5 |
| Against what | Two hand-written property sets derived from the specification, which the authors state are independent of the monitor's rules: "The FV checks are based on a large number of checkable statements that we extracted from the specification (assertions and cover properties) and are an independent set from the set of compliance rules implemented in CompMon." The ideal reference is informal: the "green set consists of waveforms consistent with the intent of the specification---an ideal that represents the architects' notion of what behaviors on the interface should be considered legal." | pp. 2, 5 |
| Technique | Formal property verification with Intel's Inspect tool, the monitor verified by itself: "Assumptions: The assumption set consists of all the compliance rules that are implemented in CompMon." No design is in the loop for this step. Co-simulation with test collateral is the second means. | p. 5 |
| Goal, both directions | "CompMon would raise a red flag when checking a waveform if and only if the waveform violates some of the rules in the specification." "Any yellow-but-not-green behavior (bug) indicates an incompleteness bug, and any green-but-not-yellow behavior (ladybug) indicates an inconsistency bug." "Simulation exposes ladybugs; FV exposes both bugs and ladybugs." | pp. 4, 5 |
| How the escape direction is checked | Universally, per implied property: an assertion "passes the Inspect test if and only if it is implied by the assumptions"; "each failing assertion presents a completeness issue". The implied properties are "properties that are not stated as explicit rules, but that are expected to always be true on an interface that obeys the IO fabric specification". | p. 5 |
| How the false-alarm direction is checked | Existentially, per listed scenario: "A cover point passes the Inspect test when a waveform exists that complies to the assumptions and the cover point as well." The cover points are "examples of expected protocol behavior. These include reaching every defined state, carrying out each legal type of transaction, and mimicking every waveform given as illustration in the specification document." A passing cover shows that some waveform of the kind is accepted; it does not show that every legal waveform is accepted. | p. 5 |
| Mutants | None. | whole paper |
| Replay or a fidelity step | None; none is needed, because the code verified is the code deployed. | whole paper |
| What is reported | "The CompMon FV effort helped not only in the identification and fixing of several bugs in the monitor implementation, but it also led to the discovery of several ambiguously stated clauses in the specification." "19 such improvements have been made to the specification". Totals: "20 specification issues, 20 collateral issues, and 15 compliance violations in an initial SoC CPU project". Bound of the proofs with a design in the loop (a different use, Section 6 of the paper): "running initial proof-of-concept verification to bound 25". | pp. 5, 7 |

### 3.2 Comparison with C4

| Element of C4 | CompMon 2011 |
|---|---|
| A production checker is the artifact under formal verification | Present. |
| Against its specification | Present, through hand-written properties extracted from the specification. |
| Both error directions | Present, with unequal strength: universal for escapes relative to each implied property; existential for false alarms relative to each listed scenario. |
| Without mutants | Present. |
| The reference is independent of the checker | Present by the authors' statement (p. 2). The record's row says the reference is "not an independently derived oracle of the whole specification"; the accurate difference is narrower (Section 3.3, correction 1). |
| The reference is a total oracle that returns a legal/illegal verdict on every trace, so that a single query `chk_err ∧ ¬spec_viol` searches all legal traces | Absent. |
| The checker is class-based UVM code with a predictor, reached through a validated port and a replay gate | Absent. Synthesizable SVA rule monitor, used directly. |
| The false-alarm witness is a behaviour of the real design | Absent. No design is in the loop in the monitor verification. |
| Documentation written as prose by the design authors, with silence and ambiguity handled by verdict layers | Absent. The specification is annotated with explicit rules by the working group that owns the monitor; ambiguities found are removed by changing the specification (p. 5). |

### 3.3 Decision for C4

The record's verdict **PARTLY ANTICIPATED is right**. CompMon does not anticipate C4 as the record
words it, because C4 names a class-based UVM scoreboard and a documentation-derived oracle. Three
corrections apply to the record's row (record, Section 3.4, row 1).

1. **OVERSTATED difference.** The record lists as a difference that CompMon's reference is "not an
   independently derived oracle of the whole specification". The paper states that its check set
   is "an independent set from the set of compliance rules implemented in CompMon" (p. 2).
   Independence of the reference from the checker is therefore anticipated. What is not
   anticipated is the totality of the reference (one executable oracle, a verdict on every
   trace) and its derivation by a party barred from the checker and the RTL
   (`AGENTS.md`, Section 3.3).
2. **Missing qualification.** The record states "in both directions" without the asymmetry of
   Section 3.1: the formal check of the false-alarm direction is a set of reachability covers.
   A search for an arbitrary legal trace that the monitor rejects is not performed formally;
   the paper assigns that role to simulation.
3. **Missing successor.** Scaria, Sood and Seligman (DVCon U.S. 2018; Section 7, row 1) continue
   CompMon for assertion-based VIPs. They keep the cover-point check for the false-alarm
   direction and replace the implied assertions by fault injection into an RTL model for the
   escape direction. The record does not have this work.

Sentences that CompMon defeats, and their state in the project's documents:

| Sentence | State |
|---|---|
| "Formal verification of a production testbench checker against its specification has not been done." | Not written in the draft. The record lists it as unsupported (Section 6.2, item 2). Confirmed: it is defeated. |
| "The two-direction question (accepts illegal, rejects legal) is posed formally for a checker here for the first time." | Not written. Defeated. |
| `paper/main.tex`, lines 156 to 160: two-direction measurement "has been done for the testbenches of an RTL generation benchmark", followed by "What we did not find ... is the same question posed for a production UVM monitor and scoreboard, with the traces obtained by search and each finding replayed on the real classes." | Not defeated as worded, because of the words "UVM monitor and scoreboard". Incomplete: it presents a 2026 poster as the precedent and omits a 2011 formal precedent for a production monitor. To be amended (Section 9.3). |
| `paper/main.tex`, lines 2470 to 2471: "no formal model of a production UVM scoreboard or monitor used as the object of model checking was found" | Not defeated only if "UVM" is read as "class-based UVM". CompMon is a production monitor used as the object of model checking. The sentence needs that restriction and the citation. |

## 4. C2, C5, C6 and the two-direction works

### 4.1 C2: Barnett, Nachmanson, Schulte (MSR-TR-2001-56)

The record read the first page. The report has 18 pages; this audit read it in part
(Section 1.4, row 8).

| Record's characterisation | Finding | Verdict |
|---|---|---|
| A specification admits a set of behaviours; the implementation fails only outside the set. | Confirmed. "Such checking is complicated by the presence of non-determinism in the specification: the specification may permit a set of possible behaviors." (p. 1). The proxy component raises the failure exactly when the implementation's result is not in the specification's set: "let m = ND.minimized () let s = S .minimized () if s ∉ m then throw ConformanceException" (p. 10, Figure 9; the membership symbol is rendered here from the extracted glyphs). | VERIFIED |
| The set comes from deliberate non-determinism of a formal model, not from readings of prose. | Confirmed. "Non-determinism is one of the key features of AsmL, that allows designers to leave room for implementations decisions." (p. 4). | VERIFIED |
| No second layer for silence. Software components. | Confirmed in the pages read: no verdict other than conformance or `ConformanceException` occurs. The technique is run-time conformance checking of .NET components, not model checking. | VERIFIED (in the pages read) |

Two additions for C2 that the record lacks.

1. K. Claessen, "A Coverage Analysis for Safety Property Lists", FMCAD 2007 (bibliographic record
   confirmed, Section 5, row 6). Its abstract, as served by OpenAlex, states that the analysis is
   design-independent and makes an explicit distinction between intentionally and
   unintentionally underspecified behaviour, with annotations by which the specifier marks the
   cases that are meant to stay unconstrained. This is the nearest hardware-side neighbour found
   for the separation of specification silence from specification content. The record lists it
   only under C6 and only as RECALLED. Status: abstract only (secondary route); the full text is
   to be read before it is cited.
2. CompMon (p. 5) reports "several ambiguously stated clauses in the specification" and resolves
   each by tightening the language or by adding a parameter to the monitor. That is the
   single-reading treatment of ambiguity, the alternative to C2, in a hardware checker.

Verdict for C2: **PARTLY ANTICIPATED, confirmed.**

### 4.2 C5: Cimatti et al. (FMCAD 2010)

| Record's characterisation | Finding | Verdict |
|---|---|---|
| Automatic translation of class-based, event-driven SystemC into model-checker input, including the scheduler. | Confirmed from the abstract: "we approach formal verification of SystemC by reduction to software model checking", through "a translation from SystemC to a sequential C program" that encodes "relevant semantic aspects (e.g. of the SystemC kernel)" (p. 1). | VERIFIED |
| "SystemC, not SystemVerilog classes or UVM ... Models of designs, not checkers." | Confirmed, and incomplete. The translation excludes the constructs a UVM scoreboard is made of: "we do not yet support rich C++ features like standard template library (STL) data structures and respective constructs, and we do not yet support pointers, arrays, and dynamic creation of objects." (p. 9); and "at the moment we do not support dynamic creation of threads, channels, and module instances" (pp. 8 to 9). | VERIFIED, with an addition |

Consequence: the anticipation of C5 by this work is weaker than the record's row suggests. The
work translates statically elaborated modules with scalar state; queues, object handles, dynamic
transaction items and analysis FIFOs are outside it. The record's split verdict (partly
anticipated for SystemC and behavioural testbenches; not found in this search for UVM classes)
is **confirmed**. C5 is not built in this repository; no contribution sentence is available.

### 4.3 C6: Basu et al. (DATE 2004)

The record read "the first page". The paper has two pages (Crossref: pp. 668 to 669); this audit
read both.

| Record's characterisation | Finding | Verdict |
|---|---|---|
| For each higher-level requirement, a formal decision whether the lower-level property set guarantees it, and a description of the gap. | Confirmed. The record's quotation is on p. 1. The decision is a tautology check of an implication between the two property sets (Theorem 1, p. 2), and the gap is "the weakest ASpec property that suffices to close the coverage hole" (p. 2). | VERIFIED |
| Both levels are formal temporal properties; neither is a scoreboard nor prose. | Confirmed: "the architectural intent of a design ... is given as a set of high level temporal properties" (p. 1). The fragment is a restricted LTL (p. 2). | VERIFIED |

Correction to the record's statement of the project side. The record states C6 is "Planned. Not
built." (Section 1.1; Section 3.6). On the same date `docs/DESIGN_SOUNDNESS_MATRIX.md` (header)
states "one implemented instantiation (PATTGEN, `harness/formal_matrix/pg_matrix.sv`) whose
results are in `docs/RESULTS_E09.md`. Not audited." The file `harness/formal_matrix/pg_matrix.sv`
exists; `docs/RESULTS_E09.md` does not exist (verified: `ls`, 2026-11-24). The state of C6 is
therefore: designed, one instantiation in progress, no recorded result, not audited. The
record's conclusion that no contribution claim for C6 is available stands.

Verdict for C6: **PARTLY ANTICIPATED, confirmed.** The neighbours of the matrix as designed
(cells defined on the specification side, a pair of covers per cell) are Basu et al. (proof per
requirement, property sets), Cerisier et al. (requirement-indexed detection plan for a UVM VIP,
by directed simulation; Section 4.5), Scaria et al. (formal detection per injected fault, with
fault classes; Section 7) and Claessen (Section 4.1).

### 4.4 Jahangirova et al. (ISSTA 2016)

| Record's characterisation | Finding | Verdict |
|---|---|---|
| Two-direction assessment of an existing oracle, with "soundness" and "completeness" in this project's sense. | Confirmed: "Completeness: All correct program states are accepted by the oracle, which raises an alarm only for faulty states, with no false alarms (no false positives). Soundness: All faulty program states are rejected by the oracle, so there are no missed faults (no false negatives)." (p. 1). | VERIFIED |
| False negatives by mutants; false positives by search-based test generation; no model checking. | Confirmed: "Our technique combines test case generation to reveal false positives and mutation testing to reveal false negatives." (p. 1); implementation on EvoSuite (p. 2). | VERIFIED |
| The reference is the developer's judgement. | Confirmed: "Our approach necessarily places the human tester in the loop" (p. 1); a generated failing test is a false positive when "the program behaviour under such an execution scenario has been deemed correct" (p. 3). | VERIFIED |
| Each deficiency is delivered as a test. | Confirmed: "Our tool generates counterexamples as test cases that demonstrate incompleteness and unsoundness" (p. 1). | VERIFIED |

Addition: the false-positive procedure runs on the real program ("we detect its false positives
by generating execution scenarios where the assertion fails when it should hold because the
behaviour of the program is deemed correct", p. 2). It belongs in the record's C1 table as well
as in its C4 table (Section 2.3).

### 4.5 Cerisier et al. (DVCon Europe 2018)

| Record's characterisation | Finding | Verdict |
|---|---|---|
| A UVM VIP is the object under verification against the protocol specification. | Confirmed: "When we think of the qualification of a VIP, we can think of the VIP as our design-under-test (DUT)." (p. 2); "the starting point of this analysis should be the protocol specification itself" (p. 2). | VERIFIED |
| "in both directions" | OVERSTATED. Both directions are in the plan: "Ensure that no errors are reported under valid conditions" and "Ensure that errors are reported under invalid conditions" (p. 4). The paper then sets the valid direction aside: "we could however claim that the use of the verification IP in the verification of a design validates its ability to generate the required stimulus", and "The protocol violation conditions, on their side, are really the key parts that are required to be properly qualified." (p. 2). The reported findings are in the escape direction only: "Some assertions were missing" and "Some assertions were found to be not called in all the cases of the error they were checking." (p. 7). No false alarm is reported. | OVERSTATED |
| The paper's naming of the two directions | Confirmed, and it is the reverse of the common usage: "The operational / functional mode of the protocol, in order to eliminate false negative checkers" and "The protocol violation conditions, in order to eliminate false positive checkers" (p. 2). | VERIFIED |
| "Runs the real UVM checker classes on prepared traces" (record, Section 3.3, row 4) | WRONG in one detail. The stimulus is a live simulation against "a small behavioral model of the protocol which has the ability to generate both valid and invalid frames" (p. 5), driven by test sequences with error injection. No stored trace is replayed. | WRONG (detail) |
| The verdict is recorded through an extension of `uvm_report_catcher`. | Confirmed: "The class aed_report_catcher extends the UVM class uvm_report_catcher and in particular its catch() method" (p. 7). The catcher demotes expected errors; it is not observe-only. | VERIFIED |
| "The VIP is the authors' own, under development" | UNVERIFIED. The paper says the VIP is "a VIP for the automotive SENT protocol" with "original assertions" (pp. 1, 7); it does not state who wrote the VIP or its maturity. | UNVERIFIED |
| Requirement-indexed plan; mutation is hard to map to requirements. | Confirmed: "each qualification test can be reported to a requirement of the protocol" (p. 2); "it is very difficult to map the result to a requirement-based approach" (p. 2). Independence is listed as a limitation: "a specification analysis should be performed from a different person than the VIP developers" (p. 8). | VERIFIED |

## 5. The recalled works

Method: Crossref bibliographic query for each; abstract from the archived publisher page (Springer)
or from OpenAlex metadata (ACM, IEEE). DBLP could not be queried (Section 7, row 6). "Use" is the
use the record makes of the work.

| # | Record's citation | Bibliographic record found | Status | Does the abstract support the record's use |
|---|---|---|---|---|
| 1 | E. Clarke, O. Grumberg, S. Jha, Y. Lu, H. Veith, "Counterexample-Guided Abstraction Refinement", CAV 2000 | Same title and authors; Lecture Notes in Computer Science, 2000, pp. 154 to 169; doi 10.1007/10722167_15. Journal version: J. ACM 50(5), 2003, pp. 752 to 794. | CONFIRMED | Yes. Archived publisher abstract: "Abstract models may admit erroneous (or "spurious") counterexamples. We devise new symbolic techniques which analyze such counterexamples and refine the abstract model correspondingly." |
| 2 | E. Barr, M. Harman, P. McMinn, M. Shahbaz, S. Yoo, "The Oracle Problem in Software Testing: A Survey", IEEE TSE 2015 | IEEE TSE 41(5), May 2015, pp. 507 to 525; doi 10.1109/tse.2014.2372785. | CONFIRMED | Yes (OpenAlex abstract: defines the test oracle problem and surveys oracle automation). |
| 3 | J. Tretmans on ioco (no title given) | No single work is named. Two records: J. Tretmans, "Model Based Testing with Labelled Transition Systems", LNCS, 2008, pp. 1 to 38, doi 10.1007/978-3-540-78917-8_1; J. Tretmans, "Test generation with inputs, outputs, and quiescence", LNCS (TACAS), 1996, pp. 127 to 146, doi 10.1007/3-540-61042-1_42. | CORRECTED: cite the 2008 chapter | Partly. Archived abstract of the 2008 chapter: "compliance is defined with the 'ioco' implementation relation". That an ioco specification may admit several outputs is not in the abstract; the body is to be read. |
| 4 | H. Chockler, O. Kupferman, M. Vardi on coverage metrics for model checking (no title given) | "Coverage Metrics for Temporal Logic Model Checking", LNCS (TACAS), 2001, pp. 528 to 542, doi 10.1007/3-540-45319-9_36; "Coverage Metrics for Formal Verification", LNCS (CHARME), 2003, pp. 111 to 125, doi 10.1007/978-3-540-39724-3_11. | CORRECTED: titles and venues supplied | Yes. Archived abstract (2001): "there is still a question of how complete the specification is, and whether it really covers all the behaviors of the system"; the metrics rest on modifications of the system. |
| 5 | Vacuity: I. Beer et al.; O. Kupferman, M. Vardi (no titles given) | I. Beer, S. Ben-David, C. Eisner, Y. Rodeh, "Efficient detection of vacuity in ACTL formulas", LNCS (CAV), 1997, pp. 279 to 290, doi 10.1007/3-540-63166-6_28. O. Kupferman, M. Vardi, "Vacuity Detection in Temporal Model Checking", LNCS (CHARME), 1999, pp. 82 to 98, doi 10.1007/3-540-48153-2_8; STTT 4(2), 2003, pp. 224 to 233. | CORRECTED: titles and venues supplied | Beer et al.: yes ("We call this a vacuous pass"). Kupferman and Vardi: abstract not read. |
| 6 | K. Claessen, "A Coverage Analysis for Safety Property Lists", FMCAD 2007 | FMCAD 2007, pp. 139 to 145; doi 10.1109/famcad.2007.32. | CONFIRMED | Yes for C6, and it bears on C2 (Section 4.1). OpenAlex abstract only. |
| 7 | J. Bormann, completeness checking for property sets, and US 7571398 (no title given) | None. Crossref returned no matching record; the Google Patents record for US 7571398 returned HTTP 503. | NOT FOUND | Not assessed. Remove from any text that goes into the paper until a bibliographic record is confirmed. |
| 8 | M. Whalen et al., "Coverage Metrics for Requirements-Based Testing", ISSTA 2006 | M. Whalen, A. Rajan, M. Heimdahl, S. Miller; ISSTA 2006, pp. 25 to 36; doi 10.1145/1146238.1146242. | CONFIRMED, use CORRECTED | In part. The OpenAlex abstract describes structural coverage metrics defined on requirements formalised as LTL, measuring how well a black-box test suite exercises the requirements. It measures tests, not checkers. It is a neighbour of the idea "coverage indexed by requirement", not of a checker-detection matrix. |
| 9 | D. Schuler, A. Zeller on checked coverage | "Assessing Oracle Quality with Checked Coverage", ICST 2011, pp. 90 to 99, doi 10.1109/icst.2011.32; journal version STVR 23(7), 2013. | CONFIRMED | Yes (OpenAlex abstract: coverage restricted to statements that influence an oracle). |
| 10 | R. Hierons on verdict functions | R. M. Hierons, "Verdict functions in testing with a fault domain or test hypotheses", ACM TOSEM 18(4), 2009; doi 10.1145/1538942.1538944. | CONFIRMED | Yes (OpenAlex abstract: new verdicts beyond the current ones; verdict functions over a set of test runs; illustrated on non-deterministic finite state machines). Relevant to C2. |
| 11 | C. Eisner et al., "Reasoning with Temporal Logic on Truncated Paths", CAV 2003 | C. Eisner, D. Fisman, J. Havlicek, Y. Lustig, A. McIsaac, D. Van Campenhout; LNCS, 2003, pp. 27 to 39; doi 10.1007/978-3-540-45069-6_3. | CONFIRMED | In part. Archived abstract: "A truncated path is a path that is finite, but not necessarily maximal." The weak and strong views named in the record are not in the abstract. |
| 12 | The modal-transition-system literature (no work named) | Candidate origin: K. Larsen, B. Thomsen, "A modal process logic", LICS 1988, pp. 203 to 210; doi 10.1109/lics.1988.5119. | CORRECTED: a work supplied | Not established. The OpenAlex abstract does not use the term "modal transition system". The body is to be read before citation. |
| 13 | Niedermayr et al., pseudo-tested methods | R. Niedermayr, E. Juergens, S. Wagner, "Will my tests tell me if I break this code?", Proceedings of the International Workshop on Continuous Software Evolution and Delivery, 2016, pp. 23 to 29; doi 10.1145/2896941.2896944. | CONFIRMED | Yes (OpenAlex abstract: ratio of pseudo-tested methods by extreme mutation). |

One further item is named from recall in the record (Section 3.2, scope paragraph) and is outside
its list of thirteen: "the literature on certain answers over incomplete databases". No work is
named. Crossref returns T. Imieliński, W. Lipski, "Incomplete information and dependencies in
relational databases", SIGMOD 1983, and a 1989 reprint chapter "Incomplete Information in
Relational Databases". Status: NOT CONFIRMED as a citation; the analogy is the record author's
and is not to be written into the paper without a read source.

Totals: 8 confirmed (one with its use corrected), 4 corrected by supplying the missing title and
venue, 1 not found. A recalled work that is CONFIRMED here is confirmed bibliographically and at
abstract level only; none was read in full, and none may be quoted (`AGENTS.md`, L1).

## 6. Terminology

### 6.1 Verification of the record's point

The record states that runtime-verification literature uses "sound" and "complete" in the
opposite sense to this project. **VERIFIED**, with two primary sources.

| Source | Definition (read directly) | Location |
|---|---|---|
| Francalanza et al., RV 2017 | "one would expect detection soundness, whereby any rejections (resp. acceptances) flagged by the monitor imply that the system indeed violates (resp. satisfies) the property being monitored. Other settings may also stipulate detection completeness, by which all property violations (resp. satisfactions) are flagged accordingly by the monitor" | p. 3 |
| Francalanza et al., RV 2017 | "Definition 1 (Sound Monitoring). A monitor m monitors soundly for the property represented by the formula ϕ ... whenever for every system p ∈ Sys the following conditions hold: (i) acc(p, m) implies p ∈ ⟦ϕ⟧, (ii) rej(p, m) implies p ∉ ⟦ϕ⟧." | p. 10 |
| Aceto et al., arXiv:1906.00766 | "Monitor m is sound for property P when acc(m, f) implies f ∈ P, and rej(m, f) implies f ∉ P." | p. 5, Definition 3 |
| Aceto et al., arXiv:1906.00766 | "Monitor m is satisfaction-complete for P if f ∈ P implies acc(m, f) and violation-complete for P if f ∉ P implies rej(m, f)." | p. 6, Definition 4 |

(In the two definitions the set-membership and semantic-bracket symbols are rendered from the
extracted glyphs.)

### 6.2 The usages side by side

| Community and source | A checker that rejects a legal trace (false alarm) | A checker that accepts an illegal trace (escape) |
|---|---|---|
| This project (`docs/GLOSSARY.md`, lines 26 and 50; `paper/main.tex`, lines 148 to 149) | incomplete | unsound |
| Software test oracles: Jahangirova et al. 2016, p. 1 | incomplete (false positive) | unsound (false negative) |
| Runtime verification: Francalanza et al. 2017; Aceto et al. 2019 | unsound | not violation-complete |
| Hardware compliance monitors: CompMon 2011, pp. 4 to 5; Scaria et al. 2018, p. 1 | "inconsistency bug" (rules over-constrained) | "incompleteness bug" (rules insufficiently constrained) |
| Cerisier et al. 2018, p. 2 | the valid-behaviour analysis eliminates "false negative checkers" | the violation analysis eliminates "false positive checkers" |

Four namings exist in the works this project must cite, and the word "incomplete" names opposite
defects in the project and in CompMon. The record's note mentions the first four rows; the Cerisier row it flags only in passing ("the naming of the two directions is the
paper's").

Not verified here: the usage of conformance-testing theory (a "sound" test suite never fails a
conforming implementation; "exhaustive" for the converse). The archived abstract of Tretmans
(2008) uses the pair "soundness and exhaustiveness" of the test generation algorithm; the
definitions were not read.

### 6.3 What the project's documents should say

1. Use the direction-explicit terms as the primary vocabulary: *scoreboard escape* (the checker
   accepts a trace that violates the specification; a false negative of the checker) and *false
   alarm* (the checker rejects a trace that the specification permits; a false positive of the
   checker). Both are already defined in `docs/GLOSSARY.md`.
2. Where "unsound" and "incomplete" are kept, define them at first use and name the convention:
   "in the sense of test-oracle assessment (Jahangirova et al., 2016)".
3. Add one sentence where the two-query table of the paper stands (`paper/main.tex`, lines 146 to
   152): the runtime-verification literature calls a monitor whose rejections are always
   justified *sound*, so that the false alarm is there a soundness failure and the escape a
   failure of violation-completeness; CompMon calls the escape an incompleteness bug and the
   false alarm an inconsistency bug.
4. Add the same note to the entries "Incomplete checker" and "Unsound checker" of
   `docs/GLOSSARY.md`. `AGENTS.md`, Section 1, uses the two words in its query table; the note
   belongs there as well. These are recommendations to the lead; this audit edited no file.

## 7. Results of the additional searches

| # | Search | Result | What the record lacks | Status |
|---|---|---|---|---|
| 1 | Citation-forward on CompMon (Semantic Scholar paper `3ee3e20333da738851806e1e0e68a1bd50486143`) | 4 citing works: Kassem et al., "A novel approach for assertion based verification of DDR memory protocols", FDL 2013; Bustan, Korchemny, Seligman, Yang, "SystemVerilog Assertions: Past, Present, and Future SVA Standardization Experience", IEEE Design and Test 2012; Bisht, Korchemny, Seligman, "SystemVerilog Checkers: Key Building Blocks for Verification IP", 2012; Scaria, Sood (and Seligman), "Let's be Formal While Talking About Verification Quality: A Novel Approach to Qualify Assertion Based VIPs". | The last work. Read in full here. It qualifies synthesizable assertion-based VIPs: consistency by stand-alone formal runs with cover points ("If a cover point is missed, that usually indicates that our properties overconstrain the design", p. 3); completeness by fault injection into an RTL model under formal ("if there was actually a fault in the design, will any property catch it?", p. 3). Reported, on three lines of p. 5: "Total Faults injected: 1515", "Total Faults Non-Activated: 136", "Total Faults Non-detected: 4"; "two cases where the specification documents contained waveform diagrams ... that were actually not possible under the rules of the protocol" (p. 5). It names its own limit: "we have no formal proof that our Consistency covers are sufficient" (p. 5). It concerns synthesizable assertion IP, uses mutants for the escape direction, and requires "ABVIPs ... implemented in synthesizable verilog" (p. 5). No citing work applies CompMon's method to a class-based scoreboard. | Citing list: verified (API response, titles only for three). Scaria et al.: full text read |
| 2 | Citation-forward on Agarwal and Gupta 2010 (paper `8ed6bbc35e4839e04c61a0b104bad0a834dc3680`) | 1 citing work: Elsaid et al., "Bridging Formal and Dynamic Verification: A Unified Methodology for Design Verification", IEEE ICECS 2025, doi 10.1109/icecs66544.2025.11270540. OpenAlex abstract: a hybrid methodology that allocates blocks to formal or simulation; design verification; no scoreboard is the object. | Nothing bearing on C1. | Verified (API); abstract by secondary route |
| 3 | Citation-forward on Chi and Chen 2010 (paper `719ca2242cf3e00ee7094246b32f531d0b5a4135`) and Cerisier et al. 2018 (paper `7d6d4b53c6b85256cbbc9fddcd791a4f12d1e9b7`) | 0 citing works each. | Nothing. | Verified (API) |
| 4 | Citation-forward on arXiv:2611.26588 | Semantic Scholar holds the paper (`849c3f6901205948ce10c10452aa20a28e0725c3`, five authors) with `citationCount` 0 and an empty citation list. | Nothing. A paper of 2026-11 has no indexed citations yet; the query is to be repeated. | Verified (API) |
| 5 | "Beyond Mutation Coverage" (OpenReview forum `Hbh2iIrUj6`) | `https://api2.openreview.net/notes?forum=Hbh2iIrUj6` and `https://api.openreview.net/notes?forum=Hbh2iIrUj6`: HTTP 403, `ChallengeRequiredError`. `https://openreview.net/pdf?id=Hbh2iIrUj6`: HTTP 403. Wayback availability API: no snapshot. Semantic Scholar title match: "Title match not found". | Nothing new. The full text remains NOT OBTAINED. The condition of `AGENTS.md`, Section 3.1, rule 7, remains unmet. | Verified (the five responses) |
| 6 | DBLP | `https://dblp.org/search/publ/api` and `https://dblp.dagstuhl.de/search/publ/api`: a bot-check page ("Making sure you're not a bot!") for a browser User-Agent and for the default `curl` User-Agent. | Not searched. Crossref was used for bibliographic confirmation in its place. | Verified (responses) |
| 7 | Google Scholar; ACM Digital Library | Scholar: HTTP 302 to a sign-in synchronisation URL. `dl.acm.org/action/doSearch`: HTTP 403. | Not searched. | Verified (responses) |
| 8 | Citation-forward on Jahangirova et al. 2016 (Semantic Scholar, by DOI) | 74 citing works, titles and venues only. By title, none concerns hardware testbench checkers, scoreboards or UVM. Titles in hardware or near it: "TRAGIC: Test Oracle Generation for ISA Compliance Testing via Large Language Model" (IEEE TCAD, 2026); "CirFix: automatically repairing defects in hardware design code" (ASPLOS 2022). Follow-ups on oracle assessment: "OASIs: oracle assessment and improvement tool" (ISSTA 2018); "An Empirical Validation of Oracle Improvement" (IEEE TSE, 2021); "GAssert" (2021); "TORI: A Tool for Oracle Quality Assessment" (2026); "State Field Coverage: A Metric for Oracle Quality" (ASE 2025). | The follow-up line of oracle-assessment tools, which a software-testing reviewer will expect beside the 2016 paper. None read. | Verified (API); titles only |
| 9 | Citation-forward on Jard, Jéron, Morel (TestCom 2000), by DOI | 18 citing works, titles only: test generation (TGV), conformance testing of real-time systems, "Test suite consistency verification" (IEEE East-West Design and Test, 2008). None concerns hardware checkers by title. | "Test suite consistency verification" (2008), not read. | Verified (API); titles only |
| 10 | DVCon archive, six further terms ("formal verification of scoreboard", "formal scoreboard", "qualify VIP formal", "checker qualification", "predictor formal", "verification of the verification") | "formal scoreboard" returns papers on formal data-path scoreboards as verification components for a design ("Data Path Verification on Cross Domain with Formal Scoreboard"; an AXI bridge paper with "Formal Datapath Scoreboards"), in which the scoreboard is the tool, not the object. "qualify VIP formal" returns Scaria et al. "checker qualification" and "predictor formal" return no row. | The existence of synthesizable "formal scoreboards" as a product category. A reader will ask how a formal port of a UVM scoreboard differs from one; the difference is that the port reproduces an existing class-based checker, defects included (`AGENTS.md`, Section 3.2). Titles only. | Verified (archive responses); titles only |

Not done in this audit: the ACM Digital Library, Google Scholar, DBLP, patents, vendor
documentation, and issue-by-issue browsing of proceedings. The record's Section 5, items 2 and 8
to 12, remain open. Item 1 of that section is now done for six works through Semantic Scholar,
whose coverage of DVCon papers is partial (it attributes 4, 1, 0 and 0 citations to the four
DVCon papers).

## 8. Verdict on the record and corrected per-contribution verdicts

### 8.1 Verdict

**Accurate with listed corrections.** The six verdicts stand. Every quotation the record takes
from the nine works re-fetched here matches the source. The record's reading statuses are honest
and its limits are stated. The corrections concern five characterisations, one stale statement
about this repository, the incomplete citations among the recalled works, and three works the
record lacks.

### 8.2 Corrections

| # | Location in the record | Vocabulary (`AGENTS.md`, Section 3.4, rule 3) | Correction |
|---|---|---|---|
| K1 | Section 3.1, verdict paragraph: a rejection "is reachable by the engine" | OVERSTATED | In both 2010 papers the testbench is hidden from the formal engines and runs in the built-in simulator (Section 2.1). |
| K2 | Section 3.1, row 1 | UNVERIFIED, now VERIFIED with an addition | The whole paper reports no false alarm; it reports one unclassified "mismatch with reference model". |
| K3 | Section 3.4, row 1: reference "not an independently derived oracle" | OVERSTATED | CompMon's check set is stated by its authors to be independent of the monitor's rules. The differences that remain are totality of the oracle, the class-based checker with predictor, the design in the loop, and the port with its replay gate (Section 3.2). |
| K4 | Section 3.4, row 1 and Section 6.1, item 1: "in both directions" of CompMon | OVERSTATED | The formal false-alarm check is existential (cover points per listed scenario). |
| K5 | Section 3.4, row 4 and Section 4, row 3: Cerisier et al. "in both directions" | OVERSTATED | Both directions are planned; the valid direction is argued away and all reported findings are escapes (Section 4.5). |
| K6 | Section 3.3, row 4: "on prepared traces"; Section 3.4, row 4: "The VIP is the authors' own, under development" | WRONG (detail); UNVERIFIED | Live simulation against an error-injecting behavioural model; authorship and maturity of the VIP are not stated in the paper. |
| K7 | Section 3.5, row 1 | OK, incomplete | Add the limitations of the SystemC translation: no pointers, arrays, dynamic object creation or STL (Section 4.2). |
| K8 | Section 3.6, row 1; Section 3.7: "First page" | OK, incomplete | The DATE 2004 paper has two pages, pp. 668 to 669; both are read here. |
| K9 | Section 1.1, rows C5 and C6; Sections 3.6 and 6.2, item 5: C6 "Planned. Not built." | WRONG as of 2026-11-24 | A design document and one instantiation file exist; no results document exists; nothing is audited (Section 4.3). |
| K10 | Section 5, item 4; Sections 3.2, 3.6, 4 | UNVERIFIED, now resolved per item | Section 5 of this audit: 8 confirmed, 4 completed with title and venue, 1 not found (Bormann). |
| K11 | Section 3.1, table | Omission | Add Jahangirova et al. (2016), Section 3.1, as the software form of the false-alarm search on the real implementation. |
| K12 | Section 3.2, table | Omission | Add Claessen (FMCAD 2007) for the distinction between intended and unintended underspecification, after its full text is read; add CompMon's treatment of ambiguous clauses. |
| K13 | Sections 3.4 and 3.6 | Omission | Add Scaria, Sood and Seligman (DVCon U.S. 2018). |
| K14 | Section 1.6, items 2 and 3; Section 5, item 1 | Superseded in part | Semantic Scholar answered after retries; citation-forward results are in Section 7. |

### 8.3 Corrected per-contribution verdicts

| Id | Record's verdict | Verdict after this audit | Closest prior work, with the reading depth now reached | Residual difference that the evidence supports |
|---|---|---|---|---|
| C1 | PARTLY ANTICIPATED | **PARTLY ANTICIPATED** (unchanged; setting narrowed by K1) | Agarwal and Gupta 2010, in full; Chi and Chen 2010, in full; Jahangirova et al. 2016, pp. 1 to 4 | The checker is inside the formal model; the search target is its rejection; an independent oracle classifies the witness. |
| C2 | PARTLY ANTICIPATED | **PARTLY ANTICIPATED** (unchanged) | Barnett et al. 2001, in part; Claessen 2007, abstract | Readings of prose enumerated as hypotheses; silence on a second output that never sets the first; hardware IP documentation. |
| C3 | PARTLY ANTICIPATED; replay half ANTICIPATED | **Unchanged.** The replay half is ANTICIPATED (arXiv:2611.26588 per `docs/PRIOR_ART_VERIFIED.md`; Agarwal and Gupta 2010, p. 2, confirmed here). The validated-port half is NOT FOUND IN THIS SEARCH | Agarwal and Gupta 2010, in full | Differential validation of a hand-written formal port against the unmodified classes; replay as a gate on every witness. |
| C4 | PARTLY ANTICIPATED | **PARTLY ANTICIPATED** (unchanged; the distance to CompMon is smaller than the record states, K3) | CompMon 2011, in full; Scaria et al. 2018, in full; Cerisier et al. 2018, in full | Class-based UVM monitor and scoreboard with a predictor, of an existing IP; a total oracle from prose documentation; one search over all traces in each direction; the real design in the false-alarm direction. |
| C5 | PARTLY ANTICIPATED (SystemC, behavioural testbenches); NOT FOUND for UVM classes | **Unchanged**; the SystemC anticipation is weaker than stated (K7). Not built: no claim | Cimatti et al. 2010, in part | None claimable. |
| C6 | PARTLY ANTICIPATED | **PARTLY ANTICIPATED** (unchanged). State of the work corrected (K9): designed, one instantiation without a results document. No claim | Basu et al. 2004, in full; Cerisier et al. 2018, in full; Scaria et al. 2018, in full | None claimable until a result exists and is audited. |

No verdict becomes ANTICIPATED and none becomes NOT FOUND IN THIS SEARCH as a whole. This is a
statement about the works read, with the limits of Sections 1.5 and 7.

## 9. Supported and unsupported contribution sentences

### 9.1 Sentences the evidence supports

Each sentence is conservative, names the prior work it is distinguished from, and is limited to
what the works read here establish. Each remains subject to `AGENTS.md`, Section 3.1 (scenario
scope, the E02 qualification, replay in a reduced environment).

1. Object and combination (C4).

   > We take the class-based UVM monitor and scoreboard of an existing open-source IP as the
   > artifact under verification and search, with a bounded model checker, for traces on which
   > its verdict differs from that of an oracle written from the IP documentation alone, in both
   > directions and without mutants. Formal verification of a production checker against its
   > specification in both directions is not new: Adler et al. verify a synthesizable SVA
   > compliance monitor, by itself, against implied assertions and cover points extracted
   > independently from the specification [CompMon, 2011], and Scaria et al. extend this to
   > assertion-based VIPs with fault injection [2018]. Those checkers are synthesizable rule
   > monitors given to the tool directly; the false-alarm direction is checked there by
   > reachability of listed legal scenarios. Here the checker is class-based code with a
   > predictor, reached through a port validated against the classes; the reference is one
   > executable oracle that classifies every trace; and each direction is a single search over
   > the bounded trace space. In a search with the limits of Section X we did not find this
   > posed for a UVM scoreboard.

2. False-alarm direction with the design in the loop (C1).

   > For the false-alarm query the unmodified RTL drives the checker model inside the product
   > machine, so that every witness is a behaviour of the real design that the checker rejects
   > and the documentation permits. Simulation scoreboards have been run on stimulus generated
   > by hybrid formal engines on the real design since 2010 [Agarwal and Gupta; Chi and Chen];
   > in that setting the testbench is hidden from the formal engines and executes in the
   > simulator, the engines target the design's assertions and coverage, and a mismatch is not
   > classified as a design or a checker error. Searching the real implementation for inputs on
   > which an existing oracle fails although the behaviour is correct is established in software
   > testing, with a test generator and a human judgement [Jahangirova et al., 2016]. Here the
   > rejection is the target of a model checker and an oracle classifies the witness.

3. Oracle (C2).

   > The oracle reports a violation only when the behaviour is outside every reading of the
   > documentation that it admits, which is the rule of conformance to a non-deterministic
   > specification [Barnett et al., 2001], and reports a deviation from a default reading, where
   > the documentation is silent, on a separate output that never sets the first. We apply these
   > verdict semantics to the prose documentation of a hardware IP with the readings enumerated
   > as explicit hypotheses. A compliance monitor project resolved the ambiguous clauses it
   > found by changing the specification [CompMon, 2011]; that route is not open for a
   > third-party IP.

   The citations of TTCN-3, Bauer et al. and ioco that the record proposes beside this sentence
   were not examined by this audit and stay subject to the record's own reading statuses.

4. Fidelity chain (C3).

   > Because the checker model is a hand-written port, a formal witness is a candidate until the
   > unmodified UVM classes return the same verdict on the same trace, and the port is validated
   > against those classes by differential replay. Replay of formal traces through the real
   > monitors and scoreboard is established practice [Agarwal and Gupta, 2010; Verify the
   > Verifier, 2026] and is not claimed.

5. Terminology sentence, to stand at the first use of the two terms.

   > We call a checker unsound if it accepts a trace that violates the specification and
   > incomplete if it rejects a trace that the specification permits, following the usage of
   > test-oracle assessment [Jahangirova et al., 2016]. Runtime verification uses the terms
   > differently: there a false alarm is a soundness failure and a missed violation a failure
   > of violation-completeness [Francalanza et al., 2017]; CompMon calls the missed violation
   > an incompleteness bug and the false alarm an inconsistency bug.

### 9.2 Sentences the evidence does not support

| # | Sentence or form | Reason |
|---|---|---|
| 1 | Any use of "first", "novel", "to our knowledge the first". | `AGENTS.md`, Section 3.1, rule 7: "Beyond Mutation Coverage" is still not read in full (Section 7, row 5); the ACM Digital Library, Google Scholar and DBLP are not searched. |
| 2 | "Formal verification of a production testbench checker against its specification has not been done." | Defeated by CompMon (2011), read in full. |
| 3 | "We are the first to pose the two-direction question (escape and false alarm) formally for a checker", in any wording that does not restrict the checker to class-based UVM scoreboards. | Defeated by CompMon (pp. 4 to 5). |
| 4 | "The oracle is independent of the checker, unlike prior work." | CompMon states its check set is independent of the monitor's rules (p. 2); Cerisier et al. name independent specification analysis as a requirement (p. 8). |
| 5 | "Prior work ran scoreboards under formal engines but could not reach checker rejections" stated as a fact about the tool. | The papers do not say what the tool could reach; they say the testbench code was hidden from the engines. State only that. |
| 6 | "Agarwal and Gupta found a false alarm" or "found a design bug with the scoreboard". | The paper reports one unclassified mismatch. |
| 7 | "Cerisier et al. qualify a UVM VIP in both directions." | Planned in both; argued away for the valid direction; findings in the escape direction only (K5). |
| 8 | "Replay on the real classes distinguishes this work." | The replay itself is anticipated (C3, first half). |
| 9 | Any contribution claim for C5. | Not built. |
| 10 | Any contribution claim for C6, including "a per-requirement soundness matrix is presented". | A design and one instantiation file exist; `docs/RESULTS_E09.md` does not exist; nothing is audited. |
| 11 | Any sentence that cites J. Bormann's completeness checking or US 7571398. | No bibliographic record confirmed (Section 5, row 7). |
| 12 | Any quotation from a work marked CONFIRMED in Section 5. | Confirmed at bibliographic and abstract level only. |
| 13 | "No one has formalised UVM" or "no formal model of UVM class code exists". | Remains "not found in this search"; vendor tools, the ACM Digital Library and the CIRCT-based stack of `docs/LANDSCAPE.md`, C03, are unexamined. |

### 9.3 Recommendations to the lead

No file other than this one was edited.

| Document | Location | Recommendation |
|---|---|---|
| `paper/main.tex` | Lines 156 to 160 | Replace the single citation of the 2026 poster by the sequence CompMon (2011), Jahangirova et al. (2016), Cerisier et al. (2018, with the qualification of K5), Scaria et al. (2018), then the poster. |
| `paper/main.tex` | Lines 2470 to 2471 | Restrict "production UVM scoreboard or monitor" to class-based UVM code and add that a synthesizable production monitor was the object of model checking in CompMon. |
| `paper/main.tex` | Lines 146 to 152 | Add the terminology sentence of Section 9.1, item 5. |
| `docs/GLOSSARY.md`; `AGENTS.md`, Section 1 | Entries "Unsound checker", "Incomplete checker"; query table | Add the note of Section 6.3. |
| `docs/NOVELTY_SEARCH.md` | Sections 1.1, 3.1 to 3.6, 5 | Apply K1 to K14 in place and record the corrections (`AGENTS.md`, Section 3.4, rule 4). |
| `docs/DESIGN_SOUNDNESS_MATRIX.md` | Header | It cites `docs/RESULTS_E09.md`, which does not exist on 2026-11-24. |
| `README.md` | Section 8.3 | The second unread item ("Beyond Mutation Coverage") is still unread after a second set of attempts; the novelty rule stays in force. |

### 9.4 Open items of this audit

1. Not read in full: Cimatti et al., Barnett et al., Jahangirova et al. (pages 5 to 12),
   Francalanza et al., Aceto et al. The statements above are limited to the pages named in
   Section 1.4.
2. Not re-checked: the record's quotations from works not fetched here (Section 1.5), including
   the Accordant documentation, TTCN-3, Bauer et al., Memarian et al., Parizy and Iwashita, van
   der Schoot et al., Busch, and the MooresLab site text.
3. Semantic Scholar's citation coverage of DVCon papers is partial. A Google Scholar "cited by"
   check in a browser on CompMon and on Agarwal and Gupta remains the stronger test.
4. Claessen (FMCAD 2007) is to be read in full before it is used for C2.
5. This audit is itself unaudited.
