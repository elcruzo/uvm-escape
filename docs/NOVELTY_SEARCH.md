# Novelty search: prior work for the candidate contributions C1 to C6

Project: uvm-escape. Date of run: 2026-11-24. Status: first edition. Author: a search agent
(subagent); not yet examined by an independent checker (`AGENTS.md`, Section 3.4, rule 1).

## Contents

1. Purpose, method, date, queries and access limits
2. The previously unread items
3. Per-contribution analysis, C1 to C6
4. Works a reviewer will expect to be cited that the paper draft does not cite
5. What remains unsearched, and how to close it
6. Wording for the contribution statement that the evidence supports

## 1. Purpose, method, date, queries and access limits

### 1.1 Purpose

This document records a search of the published literature for work that anticipates six
candidate contributions of this project. It continues `docs/LANDSCAPE.md` (first edition,
2026-11-23), which covered 2024-01 to 2026-11 and did not search IEEE Xplore, the ACM Digital
Library or the DVCon index (`docs/LANDSCAPE.md`, Section 1.5). The search here has no lower date
bound, because an anticipating source for a method can be decades old.

The six candidates, as given in the task brief:

| Id | Candidate contribution | State in this repository |
|---|---|---|
| C1 | Completeness ("false alarm") search with the real design in the loop: a formal model of a production UVM monitor and scoreboard is composed with the unmodified RTL, and a bounded model checker searches for a trace on which the checker rejects the real design. | Built (`docs/RESULTS_E03.md`, `docs/RESULTS_E04.md`, `docs/RESULTS_E06.md` Section 3.2). |
| C2 | A specification oracle with two verdict layers and admissible readings: `spec_viol` only when the behaviour contradicts the documentation under every admissible reading; documentation silence on a separate layer (`silent_viol`). | Built (`spec/silent_defaults.md`; `AGENTS.md`, L5). |
| C3 | Replay of every formal witness on the real, unmodified UVM classes as the acceptance gate, with the hand-written formal port of the checker validated against those classes by differential testing. | Built (`harness/replay/AUDIT_01.md`, Sections 1 to 3; `docs/RESULTS_E04.md`, Section 7, item 5). |
| C4 | The combination: formal conformance checking of a production UVM scoreboard against a documentation-derived oracle, in both error directions, without mutants. | Built for PWM and PATTGEN (`docs/RESULTS_E04.md` to `docs/RESULTS_E06.md`). |
| C5 | Automatic extraction of a formal transition-system model from UVM/SystemVerilog class-based checker source. | Planned. Not built. |
| C6 | A per-requirement soundness matrix: for each documented requirement, a bounded proof that the checker detects every first violation of it, or a witness that it does not. | Planned. Not built. |

### 1.2 Verdict vocabulary

| Verdict | Meaning |
|---|---|
| ANTICIPATED | A single source describes the same thing. |
| PARTLY ANTICIPATED | The idea exists in an adjacent setting. The setting is stated. |
| NOT FOUND IN THIS SEARCH | No source found. This is a statement about this search, with the limits of Section 1.6 and Section 5. It is not a statement about the literature. |

The words "novel" and "first" are not used of this project anywhere in this document
(`AGENTS.md`, Section 3.1, rule 7).

### 1.3 Evidence labels and reading status

Every statement in this document about work outside this repository carries the repository label
*secondhand* (`AGENTS.md`, Section 3.1, rule 2). Each source also carries a reading status:

| Status | Meaning |
|---|---|
| FULL TEXT (passages) | The full text was fetched with `curl` and converted with `pdftotext` or an HTML-to-text step. The passages quoted or cited were read directly. The text was searched by keyword and read in part, not sequentially from first to last page. |
| ABSTRACT | Only the publisher's abstract was read directly: from the IEEE Xplore abstract endpoint, from an archived copy of the publisher page (Wayback Machine), or from the arXiv record. |
| TITLE | Only the title and bibliographic record were seen. |
| RECALLED | Named from the search agent's background knowledge. Not fetched in this run. Bibliographic details and content are to be confirmed before citation. |
| NOT OBTAINED | Fetch attempted and failed. The attempts are listed. |

Quotation rule (`AGENTS.md`, L1): text in quotation marks was read directly in the fetched source.
Summaries returned by the WebSearch and WebFetch tools were used to locate sources and are never
quoted. Where a quotation spans a line break of a two-column PDF, the line-break hyphen is removed
and typographic ligatures are written as plain letters; nothing else is changed.

No statement in this document is *verified* in the repository's sense (reproduced in this
repository), except statements about this repository's own files, which cite the file.

### 1.4 Method

| Item | Value |
|---|---|
| Date of run | 2026-11-24 |
| Web search | The WebSearch tool, mode "standard" (35 queries) and "extended" (1 query). United States index. |
| IEEE Xplore | The site's own search service (`POST https://ieeexplore.ieee.org/rest/search`), 25 queries; abstracts through `https://ieeexplore.ieee.org/rest/document/<n>/abstract`. This service searches metadata (title, abstract, index terms), not full text. |
| DVCon | `https://dvcon-proceedings.org/event_year/y2026/` (index as served: 126 distinct title strings, all labelled DVCon U.S. 2026) and the archive's keyword search `https://dvcon-proceedings.org/?s=<term>` (15 topical terms and 3 title look-ups; the archive covers the United States, Europe, India, China, Japan and Taiwan editions, 2010 to 2026 in the rows returned). |
| arXiv | `https://export.arxiv.org/api/query` (three item-specific queries for Section 2; eight topical queries, see Section 1.6, item 7). |
| Primary-source access | `curl` with a browser User-Agent; `pdftotext`; archived publisher pages through `https://web.archive.org/web/2020/<url>`. |
| Local copies | Not kept. The sources were read from a scratch directory outside the repository, removed at the end of the run (`AGENTS.md`, Section 10, rule 3). Nothing was added to the repository except this file and the appended lines of `tools/landscape_queries.txt`. |
| Quotation check | Before the scratch directory was removed, every quoted passage of 30 characters or more was matched by program against the fetched texts: 107 passages matched. Not covered by that check: the quotations from IEEE Xplore abstracts (Kölbl et al., Kakoee et al., Huang et al., Henftling et al., Lisherness and Cheng), which were read in the endpoint's response and not stored. |

### 1.5 Queries

Every query is recorded verbatim in `tools/landscape_queries.txt`, appended after line 50 under
comment lines that name the engine of each block. Totals: WebSearch 36; IEEE Xplore 25; DVCon
archive 15 topical terms and 3 title look-ups; arXiv API 3 item-specific and 8 topical.

| Family (task brief) | Engines on which it was queried |
|---|---|
| The three unread items | WebSearch; arXiv API; direct fetches (Section 2) |
| Formal verification of testbench, scoreboard, checker, monitor code; "verifying the verification environment" | WebSearch; IEEE Xplore; DVCon archive; arXiv API |
| Testbench qualification; checker soundness and completeness; false failure, false alarm | WebSearch; IEEE Xplore; DVCon archive; arXiv API |
| UVM formal semantics; UVM to transition system; SystemVerilog class formal model | WebSearch; IEEE Xplore; arXiv API |
| Synthesizable testbench; testbench synthesis for emulation; testbench compilers | WebSearch; IEEE Xplore; DVCon archive |
| Reference model versus specification conformance | WebSearch; IEEE Xplore; DVCon archive; arXiv API |
| Specification ambiguity, multiple interpretations, under-specification, vacuity; three-valued and inconclusive verdicts | WebSearch; IEEE Xplore; arXiv API |
| Oracle problem; oracle assessment; pseudo-tested methods | WebSearch; IEEE Xplore; DVCon archive; arXiv API |
| Monitor correctness (runtime verification); verification of test suites (conformance testing); protocol VIP verification | WebSearch; IEEE Xplore; DVCon archive |
| Requirement coverage; property completeness; design-intent coverage; per-requirement checker matrix | WebSearch; IEEE Xplore |
| Formal counterexample replay in simulation | WebSearch; IEEE Xplore; DVCon archive |
| Dissertations; Verification Horizons | WebSearch (one query each) |

### 1.6 Access limits of this run

1. **ACM Digital Library: not searched.** `https://dl.acm.org/action/doSearch` returned HTTP 403.
2. **Google Scholar: not searched.** The search URL returned a redirect (HTTP 302) to a
   non-result page. No citation-forward ("cited by") search was possible.
3. **DBLP, OpenAlex, Semantic Scholar: not searched.** DBLP returned a bot check on `dblp.org` and
   on `dblp.uni-trier.de`. OpenAlex returned "Rate limit exceeded" (daily keyless budget used).
   Semantic Scholar returned HTTP 429.
4. **Springer: full texts not read.** `link.springer.com` returned a client challenge to `curl`
   for every chapter page and PDF. Seven abstracts were read from archived copies of the
   publisher pages.
5. **IEEE Xplore: abstracts only.** No IEEE full text was read. The search service matches
   metadata only; a conjunctive query that returns 0 records does not show that no full text
   contains the terms.
6. **OpenReview: blocked.** `openreview.net/pdf` and `api2.openreview.net` returned HTTP 403
   ("Challenge verification required"); the Wayback Machine holds no snapshot.
7. **arXiv topical queries: seven of eight answered, after rate limiting.** The arXiv API returned
   HTTP 429 to the first batch; a spaced retry obtained seven answers. Totals: scoreboard with UVM
   and formal, 1 record (arXiv:2609.13311, `docs/LANDSCAPE.md`, B08); testbench with false alarm
   and RTL, 0; test oracle with hardware and soundness or false positive, 2 (neither on hardware
   testbenches); checker with specification and underspecified or multiple interpretations, 0;
   "verify the verifier" and similar phrases with hardware, 7 (arXiv:2611.26588 and six unrelated);
   UVM with synthesizable or emulation and formal, 0; reference model with specification,
   conformance, RTL and model checking, 0. The query on UVM with formal semantics, transition
   system, formal model or symbolic execution failed four times with HTTP 429 and has no result.
   The API matches exact word forms: the first query did not return arXiv:2611.26588, whose title
   has the plural "Scoreboards". A count of 0 is therefore weak evidence.
8. **Patents: titles only.** Three USPTO documents were fetched (US 7571398, US 8359559,
   US 11941335); the PDFs are page images and yielded no text. No patent database was searched.
9. **Venue proceedings were not browsed issue by issue.** DAC, ICCAD, DATE, FMCAD, CAV, HVC,
   MEMOCODE and FDL were reached only through IEEE Xplore metadata queries and web search. The
   Verification Horizons journal archive was not browsed. DVCon Europe 2026 and DVCon India 2026
   do not appear in the 2026 index as served. The DAC 2026 and ICCAD 2026 programmes were not
   opened.
10. **Vendor documentation of emulation testbench compilers was not read** (Veloce TBX, ZeBu,
    Palladium). One vendor-authored methodology paper was read in passages (Section 3.5).
11. **`cadence.com`, `semiwiki.com`, `vmblog.com`, `doria.fi`** (blocked in the first scan) were
    not retried; the entries that depend on them (D02, D17 and one unopened article) do not bear
    on C1 to C6.
12. **Languages.** English only.
13. **Depth.** No source was read sequentially from first to last page. Statements of the form
    "the source does not do X" rest on keyword search of the fetched text and are marked as such.

## 2. The previously unread items

### 2.1 MooresLab Verification Collateral Benchmark (`docs/LANDSCAPE.md`, A20)

**Status after this run: read (site text), 2026-11-24.** Former status: UNVERIFIED.

**How it was read.** The site is a client-rendered application. Its complete English text is
served as one file, `https://benchmark.mooreslab.ai/locales/en-US/translation.json` (324,130
bytes), which was fetched and read for the sections `home`, `methodology` and `dimensions`.
`robots.txt` and the three sitemaps were fetched. Seven guessed paths under `/api/` were requested
before `robots.txt` was read; all returned HTTP 404; `robots.txt` disallows `/api`, and no further
request was made there. No accompanying paper, repository or arXiv record was found (WebSearch;
the site text names none). Quotations below are values of the named keys of `translation.json`.

**What it is.** A public contest in which a person or a tool submits verification collateral for
a supplied IP block and receives a rubric score.

| Aspect | Finding | Location (key) |
|---|---|---|
| Task | "Download a standard IP block with its specification and RTL, build the verification collateral you would ship, and enter it." | `home.lede` |
| Input bundle | "The micro-architecture specification"; "The supporting protocol documents"; "The full RTL, with a filelist" | `methodology.beats.bundle.bullets.*` |
| Submission | "SystemVerilog and UVM, packaged as one zip archive." | `home.questions.what.answer` |
| Samples | Five: `axi4lite-to-apb3-bridge`, `axi4-nic-fabric`, `multi-channel-dma-controller`, `serial-data-receiver`, `weighted-round-robin-arbiter`. | `sitemap-pages.xml` |
| Activity | 13 scorecard URLs and 2 contestant URLs on 2026-11-24. | `sitemap-scorecards.xml`, `sitemap-contestants.xml` |
| Dimensions | Six: test plan; drivers and monitors; scoreboard and predictor; assertions; functional coverage; test cases. | `methodology.beats.testplan` to `.testcases`; `dimensions.*` |

**How it grades.** By model judgement of the submitted source text. No tool executes the
submission.

| Aspect | Verbatim | Key |
|---|---|---|
| Graders | "Six raters read it." "Each dimension has its own rater, reading against its own criteria." | `methodology.beats.raters` |
| No execution | "They read. They never run." "No simulation, and not one edit to your collateral." | `methodology.beats.readOnly` |
| Graders are a pinned model | "Each entry is rated once under a pinned model and skills version, your scorecard names both, and two scores compare when their pins match." | `methodology.beats.pinned.body` |
| Origin of the raters | "These raters come out of the tooling MooresLab built for its own verification work. Every entry is read under one pinned model running one pinned version of them." | `methodology.reveals.origin` |
| Scale | Four bands per criterion (0%, 33.3%, 66.7%, 100%), weighted mean over criteria. | `methodology.beats.marks.bullets.*`, `.weighted`, `.mean` |
| Repeatability | "Enter the same archive twice and the two scores will not be identical, though the pin holds them close." | `methodology.beats.reading.body` |
| Gate | "Structure alone does not catch a bug, so efficacy criteria spanning the whole pipeline are checked beside the average as a gate." | `methodology.beats.gate.body` |
| Gate examples | "A checker that can disagree with a wrong DUT"; "A field the monitor can observe"; "A rule actually asserted, and not vacuously" | `methodology.reveals.efficacyExamples.*` |
| What reading cannot settle | "A criterion only a simulator could settle leaves both sums as well." | `methodology.beats.pending.body` |
| Coverage reports | "Coverage reports are never read." | `methodology.beats.coverageReports.title` |
| Seeded bugs | "Some samples carry bugs we know about. Write up the bugs you find in a report anywhere in your archive: your scorecard and the leaderboard show how many of our known bugs you found, and the rest stay secret so suites can't be tuned to them." | `home.questions.bugs.answer` |

Not determined: whether the rubric is published. The file holds both variants of the relevant
strings (for example "The rating skills that define the criteria are being prepared for
publication under a licence that requires citation.", key
`methodology.rubricSource.body_unpublished`, beside a `_published` variant); which one the live
page shows is decided by the application at run time. Also not determined: the repeatability
figure (the file holds a variant "Not measured yet: nothing has been rated here", key
`methodology.beats.spread.body_unmeasured`, beside a parameterised variant), the model used, and
the release date.

**Relation to C1 to C6.**

| Candidate | Relation |
|---|---|
| C1, C3, C5 | None. No formal model, no search, no execution of any checker. |
| C2 | None. The supplied specification "is not rated" (`methodology.beats.specification.title`); silence or ambiguity of the specification is not addressed in the text read. |
| C4 | Same question, different means. The dimension "Scoreboard and predictor" is described as "Whether the reference model matches the specification, checks everything the design promises, accounts for every transaction, and stays correct through reset." (`dimensions.sbPred.blurb`). That is the soundness question of C4 for a submitted scoreboard, answered by a language model reading the source. The false-alarm direction does not appear in the text read. |
| C6 | Nearest in intent. The efficacy gate lists, among its criteria, "A checker that can disagree with a wrong DUT". It is a rubric judgement per criterion, not a proof or a witness per documented requirement. |

Relation to the benchmark of `bench/`: a competing benchmark of verification collateral, graded
by model judgement, whose subject (an entrant's freshly written testbench) differs from this
project's (defects of an existing production checker). It grades without execution; this
project's grading replays on the real classes.

### 2.2 Kumar audit of 806 seeded bugs across 25 designs (`docs/LANDSCAPE.md`, A19)

**Status after this run: NOT OBTAINED. No primary report was located.** The entry stays
UNVERIFIED.

| Attempt | Result |
|---|---|
| arXiv API, author "Vikash Kumar" with verification, RTL or UVM | Two records: arXiv:2611.16202 (2026-11-12; `docs/LANDSCAPE.md`, D12) and arXiv:2611.23905 (2026-11-18), "Inference-Time Scaling in Agentic Hardware Verification Workflows: A Multi-Strategy Characterization Across Protocol Complexity". |
| Full text of both, searched for "806", "hand-seeded", "seeded", "25 designs", "sign-off" | arXiv:2611.23905: no occurrence. arXiv:2611.16202: one occurrence of "sign-off", in a related-work sentence; no occurrence of the others. Neither paper reports the audit. |
| arXiv API, "seeded bugs" with "sign-off" and verification | No record. |
| WebSearch, two queries (figures; author name with LinkedIn, Medium, GitHub) | Only the Semiconductor Engineering article. |
| The article, re-fetched (`https://semiengineering.com/putting-ai-to-the-test/`) and searched for links near the author's name | No link to a report, dataset or repository. |

What the article establishes about the source: the work reached the journalist as a private
communication ("I was delighted to receive communications from Vikash Kumar"), and it is
described as "his independent work on the quality of existing LLMs for the creation of
testbenches". The method is given in the author's words: "The setup was simple — hand AI a spec
and the RTL, tell it to verify and report back when it is confident the design is clean, and
check what it actually found. I hand-seeded realistic, design-representative functional bugs,
which keeps the ground truth clean. I know exactly which bugs were planted, so detection is
measured against a known set rather than an impression." The article names a book by the same
author ("AI-Assisted Hardware Verification: Cognitive Verification Architecture with the VEGA
Framework"); the book was not obtained.

How it grades, as far as the article states: detection of a hand-seeded bug set. The mechanism
that decides "detected" (a failing test, a written report, manual matching) is not stated.

**Relation to C1 to C6.** None overlaps. The object is the verification environment an agent
builds for a given RTL; the measure is seeded-bug detection. No checker is analysed against a
specification, no false alarm is measured, and nothing is formal. It remains complementary
evidence that agent-built environments miss defects.

### 2.3 "Beyond Mutation Coverage" (NeurIPS 2026 workshop; `docs/LANDSCAPE.md`, B03)

**Status after this run: full text NOT OBTAINED.** The entry stays VERIFIED (abstract).

| Attempt | Result |
|---|---|
| Conference page `https://neurips.cc/virtual/2026/161622`, re-fetched | Abstract as recorded in B03. One outgoing link, labelled "Project Page": `https://openreview.net/forum?id=Hbh2iIrUj6`. Newly established: the OpenReview forum identifier. |
| `https://openreview.net/pdf?id=Hbh2iIrUj6` | HTTP 403, challenge page. |
| `https://api2.openreview.net/notes?forum=Hbh2iIrUj6` | HTTP 403, "Challenge verification required". |
| WebFetch on the forum URL | Returned the browser-verification page. |
| Wayback Machine availability API, forum and PDF URLs | No snapshot. |
| arXiv API, title query | No record. |
| Semantic Scholar API | HTTP 429. |
| GitHub repository search (terms: verdict reliability, RTLLM, mutation, differential oracle); WebSearch for the author with "positional binding" or "vacuous execution" | No artifact repository found. |

Consequence: every statement about this work remains limited to its abstract. In particular it is
not known from the text how the "reference-differential oracle" is built, how a "correct
candidate" is decided, or whether specification silence is treated. Relation to C1 to C6,
unchanged from `docs/LANDSCAPE.md`, Section 4.2: it measures both verdict-error directions of
benchmark testbenches against a reference design, on model outputs; it has no formal model of a
checker, no search and no documentation-derived oracle.

To close: open the OpenReview forum in a browser.

### 2.4 Venues the first scan did not search

| Venue | Result of this run |
|---|---|
| DVCon U.S. 2026 index | Opened. 126 distinct title strings (papers, slides and posters counted separately). No title concerns scoreboard or checker quality, testbench qualification, or formal analysis of testbench code. Titles with "formal" concern design verification (network-on-chip, equivalence of sorting algorithms, connectivity, sign-off, debugging assistants). |
| DVCon archive, all years and regions | Searched by keyword. The relevant returns are used in Section 3: Chi and Chen (2010), Agarwal and Gupta (2010), Adler et al. (2011), Parizy and Iwashita (2011), van der Schoot et al. (2011), Busch (2013), Cerisier et al. (2018), and, by title only, Pardalos et al. (2024). The search terms "counterexample", "escape" and "oracle" returned no row. |
| IEEE Xplore | Searched (metadata). The relevant returns are used in Section 3. Queries on UVM with formal model, transition system or SMT; on verification environment with false alarm; and on scoreboard with escapes returned no relevant record. |
| ACM Digital Library | Not searched (Section 1.6, item 1). |

## 3. Per-contribution analysis

Format of each subsection: the closest prior works found (at most five), each with what overlaps
and what does not; the verdict; the scope of the verdict.

### 3.1 C1: completeness search with the real design in the loop

| # | Work | Status | What it does that overlaps | What it does not do |
|---|---|---|---|---|
| 1 | A. Agarwal (Texas Instruments), G. Gupta (Synopsys), "Combining Simulation with Formal Techniques to Reduce the Overall Verification Cycle", DVCon U.S. 2010. | FULL TEXT (passages) | Places the simulation testbench's monitors and scoreboard, with its reference model, in a hybrid formal environment around the real DUT: "In one of our recent design, we reused monitors and scoreboard developed for simulation testbench in our formal verification environment." A stated objective is to "Validate monitors and scoreboard against Formal verification environment." The stated benefit is "to validate traces generated during Formal verification through Monitors and Scoreboard of simulation environment, to identify discrepancies in the two environments that might be hiding errors." | The testbench components run in the tool's built-in simulator (VMM classes, Synopsys Magellan); they are not a formal model. Engine-generated stimulus and replayed formal traces are passed through them. No search targets a rejection by the scoreboard as its goal, no oracle independent of the scoreboard judges a rejection, and no false alarm of the scoreboard is reported in the passages read. |
| 2 | R. Chi (Entropic), X. Chen (Synopsys), "Reusing Testbench Components in a Hybrid Simulation-Formal Environment", DVCon U.S. 2010. | FULL TEXT (passages) | Same setting. Listed benefit: "Identify discrepancies between a reference model and the DUT behavior in formal environment." States the obstacle that C1 removes by a hand port: "Testbench components are excluded from the pure formal verification environment because they cannot be compiled into a formal model." Its Figure 7 is captioned "Transaction level scoreboard not reusable in hybrid-formal" and its Figure 8 "Signal-level scoreboard can be reused in hybrid-formal". | As for row 1. The purpose is design bugs and coverage closure. |
| 3 | A. Kölbl, J. Kukula, R. Damiano, "Symbolic RTL simulation", DAC 2001. | ABSTRACT | Symbolic simulation of the whole of design, testbench and checkers: "Simulation of systems composed of design, testbench and correctness checkers, however, requires the complete set of HDL constructs." | Verilog behavioural testbenches of 2001, not class-based UVM. The abstract does not treat a checker rejection of a correct design as the object. |
| 4 | Z. Yang et al., "Forbench: Symbolic Simulation Helps Make Your Testbench More Formal", arXiv:2608.01045, ICCAD 2026 (`docs/LANDSCAPE.md`, C02). | FULL TEXT (passages) | A procedural testbench (Python, in the manner of cocotb) is executed with solver-backed symbolic inputs against the real RTL; the text proposes that a golden reference "can be symbolically simulated in parallel with the DUT, effectively enabling symbolic differential testing". | "UVM" and "scoreboard" do not occur in the text. The reported experiments find injected design bugs. A mismatch caused by the reference is not studied. |
| 5 | M. Parizy, H. Iwashita (Fujitsu Laboratories), "Getting Rid of False Errors when Verifying LSI Designs Including Non-Determinism", DVCon U.S. 2011. | FULL TEXT (passages) | Names the phenomenon that C1 searches for: "False errors will be often reported i.e. the GRM will output something different from the Design Under Test(DUT) whereas when we look at the design specs, the DUT's output is also correct." | It avoids false errors by a monitor design (rule plugins, a "margin parameter"); it does not search for them in an existing checker, and nothing is formal. |

**Verdict: PARTLY ANTICIPATED.** Setting: reuse of simulation monitors, scoreboards and reference
models under hybrid formal engines against the real design (rows 1 and 2, 2010), and symbolic
simulation of design together with testbench and checkers (rows 3 and 4). In that setting a
rejection of the real design by the testbench's own checker is reachable by the engine, and
discrepancies between the reference model and the DUT are a stated output. The false alarm as a
phenomenon of reference models is described in the practitioner literature (row 5).

Not found in this search: (a) a formal (synthesizable or transition-system) model of a
class-based UVM monitor and scoreboard composed with unmodified RTL in a model checker; (b) a
search whose stated target is a rejection of correct RTL by a production checker, with an
independent oracle deciding that the rejected behaviour is legal; (c) a reported false alarm of a
production UVM scoreboard found by formal search.

**Scope of the verdict.** Rows 1, 2, 4, 5: full text fetched, read in passages. Row 3: abstract
only. Not read: commercial hybrid-formal tool documentation; any work that cites rows 1 to 3
(no citation-forward search, Section 1.6, item 2). IEEE Xplore metadata queries on scoreboard
with formal verification and testbench (4 records, none relevant) and on verification
environment with false alarm (0 records) were run. A statement stronger than "partly
anticipated" in either direction requires reading rows 1 to 3 in full and their citing papers.

### 3.2 C2: two verdict layers and admissible readings

| # | Work | Status | What it does that overlaps | What it does not do |
|---|---|---|---|---|
| 1 | M. Barnett, L. Nachmanson, W. Schulte, "Conformance Checking of Components Against Their Non-deterministic Specifications", Microsoft Research MSR-TR-2001-56, 2001. The same principle is stated in the documentation of Microsoft's Accordant tool (page "conformance-testing"; date not read). | FULL TEXT (first page) for the report; page read for the documentation | A specification that admits a set of behaviours; an implementation fails only when its behaviour is outside the set: "the specification may permit a set of possible behaviors". The documentation states the rule in the terms of C2: "As long as one interpretation explains the behavior, conformance holds." This is the logical form of "violation only if the behaviour contradicts every admissible reading". | The set of behaviours comes from deliberate non-determinism of a formal model, not from enumerated readings of ambiguous prose. No second layer for silence. Software components. |
| 2 | ETSI ES 201 873-1 V4.15.1 (2023-04), TTCN-3 core language. | FULL TEXT (passages) | A standardised verdict set with a value between pass and fail: the verdict type takes the values "pass, fail, inconc, none and error"; "NOTE 2: inconc means an inconclusive verdict." Table 30 gives the overwriting rules (fail dominates inconc, inconc dominates pass). | The inconclusive verdict is assigned by the test writer per test case. It is not derived from the silence of a specification, and it is one ordered verdict, not two parallel layers. |
| 3 | A. Bauer, M. Leucker, C. Schallhart, "Runtime Verification for LTL and TLTL", ACM TOSEM 20(4), 2011. Related: G. Bruns, P. Godefroid, "Model Checking Partial State Spaces with 3-Valued Temporal Logics", CAV 1999 (ABSTRACT). | FULL TEXT (abstract and passages); ABSTRACT | A three-valued monitor verdict: "a three-valued semantics (with truth values true, false, inconclusive) as an adequate interpretation as to whether a partial observation of a running system meets an LTL or TLTL property." Bruns and Godefroid give a third truth value for "unknown" when a partial model lacks the information. | The third value arises from an incomplete observation or an incomplete model, not from an incomplete or ambiguous specification text. |
| 4 | K. Memarian et al., "Into the Depths of C: Elaborating the De Facto Standards", PLDI 2016. | FULL TEXT (passages) | A prose standard with several defensible readings, formalised as a model with selectable candidate semantics: "Each of these de facto standards is itself unclear and they all differ, from each other and from the ISO standard". | A programming-language standard. The readings are alternatives to choose among; a verdict quantified over all of them is not what the passages read describe. |
| 5 | M. Parizy, H. Iwashita, DVCon U.S. 2011 (Section 3.1, row 5); K. Shimizu, D. L. Dill, A. J. Hu, "Monitor-Based Formal Specification of PCI", FMCAD 2000 (ABSTRACT). | FULL TEXT (passages); ABSTRACT | Hardware checkers under a non-deterministic or defective specification. Parizy and Iwashita: false errors "might actually be an early misunderstanding of the specs by the verification engineer or a failure to model the non-determinism in a Golden Reference Model", with "a margin parameter to control the degree of strictness of the verification". Shimizu et al. formalise a bus standard as a monitor and report "finding several bugs in the standard". | Neither reports specification silence on a separate verdict channel. Neither quantifies a violation over a set of readings. |

Also relevant, from this project's own prior-art record: arXiv:2611.26588 keeps the documentation
unamended ("where the documentation and the RTL disagree, the documentation is kept as is") and
reports that 86 of 167 generated assertions fail on the reference RTL because "they require
tighter timing than the RTL implements, or they encode a documented requirement that the RTL does
not follow" (`docs/PRIOR_ART_VERIFIED.md`, Sections 3.4 and 4, item 3). That is the problem C2
addresses; that paper does not address it with verdict layers.

**Verdict: PARTLY ANTICIPATED.** Setting: conformance testing against non-deterministic
specifications (row 1) supplies the rule of the first layer; conformance-testing and
runtime-verification verdict sets (rows 2 and 3) supply a verdict that is neither pass nor fail;
formalisation of ambiguous prose standards with several candidate readings exists for C (row 4).

Not found in this search: an oracle for a hardware IP's documentation that (a) enumerates the
readings the prose admits as explicit hypotheses, (b) raises a violation only when all surviving
hypotheses are contradicted, and (c) reports deviation from a default reading, where the prose
is silent, on a second output that never sets the first. The term "admissible reading" was not
found in any source.

**Scope of the verdict.** Row 1: the report's first page and the documentation page. Rows 2 to 4:
full texts fetched, passages read. Row 5 and Bruns and Godefroid: one full text in passages, two
abstracts. Not read: the ioco literature (J. Tretmans; RECALLED; the fetch of one survey returned
HTTP 403); R. Hierons' work on verdict functions (a Brunel repository PDF was located and the
fetch failed); C. Eisner et al., "Reasoning with Temporal Logic on Truncated Paths", CAV 2003
(ABSTRACT only; the weak and strong views are RECALLED, not read); the modal-transition-system
literature (RECALLED); the literature on certain answers over incomplete databases (RECALLED), in
which a statement holds only if it holds in every possible completion, the same quantifier as
C2. A reviewer from any of these communities will regard the first layer as a known semantics
applied to a new kind of specification.

### 3.3 C3: replay on the real classes as the acceptance gate; differential validation of the port

| # | Work | Status | What it does that overlaps | What it does not do |
|---|---|---|---|---|
| 1 | Sanchez Villalobos et al., "Verify the Verifier", arXiv:2611.26588 (`docs/PRIOR_ART_VERIFIED.md`). | FULL TEXT (line by line, in the repository's record) | Each formal counterexample is replayed as a directed UVM test in the native OpenTitan bench, and the scoreboard's verdict in that replay is the reported confirmation: "In 36 of the 41, the Adversarial Challenger's directed test fired the qualified assertion on the mutant, the same test left it silent on the reference, and OpenTitan's scoreboard reported a pass" (`docs/PRIOR_ART_VERIFIED.md`, row C26). The replay runs in the full bench on a commercial simulator, a higher fidelity than this project's reduced environment. | The counterexample is a counterexample to an RTL assertion, not a witness from a model of the scoreboard; the paper has no formal port of the checker, so there is nothing to validate differentially. Replay is reported as a rate (36 of 41), not applied as a gate that discards unreplayed candidates. |
| 2 | Agarwal and Gupta, DVCon U.S. 2010 (Section 3.1, row 1). | FULL TEXT (passages) | Formal traces are replayed into the simulator so that the real testbench classes judge them: "during replay of Formal traces into the Simulator to be passed to Monitors and Scoreboard". | The replay validates the formal constraint model, not a formal model of the checker. |
| 3 | E. Clarke, O. Grumberg, S. Jha, Y. Lu, H. Veith, "Counterexample-Guided Abstraction Refinement", CAV 2000. | RECALLED (the archived publisher page could not be fetched) | The general principle: a counterexample found on an abstract model is accepted only after it is reproduced on the concrete system; otherwise it is spurious. C3 is this check with a hand-written port as the abstract model and the UVM classes as the concrete system. | Not about testbenches. To be confirmed in the primary source before citation. |
| 4 | F. Cerisier et al., "Qualification of a Verification IP under Requirement Based Verification standards", DVCon Europe 2018 (Section 3.4, row 4). | FULL TEXT (passages) | Runs the real UVM checker classes on prepared traces and records the verdict through an extension of the UVM report mechanism (a report catcher that marks expected errors). This project's replay engine uses the same mechanism ("observe-only catcher", `harness/replay/AUDIT_01.md`, Section 3, first row). | The traces are hand-written qualification tests, not formal witnesses. No formal port. |
| 5 | Jahangirova et al., ISSTA 2016 (Section 3.4, row 3). | FULL TEXT (passages) | Every reported oracle deficiency is delivered as an executable test on the real program and its real assertion. | Software; no intermediate model that needs validation. |

**Verdict: PARTLY ANTICIPATED.** The two halves of C3 differ.

1. Replay of a formal counterexample in the real UVM bench, with the real scoreboard's verdict as
   the confirmation: **ANTICIPATED** by row 1 for this very set of IPs, and practised in 2010 in
   the setting of row 2. This half is not a point of difference; `paper/main.tex` already states
   this of the production of off-regression traces (Related work, first paragraph).
2. A hand-written formal port of a UVM checker, validated against the unmodified classes by
   differential replay on thousands of traces, with the replay verdict as a gate on every formal
   witness: **NOT FOUND IN THIS SEARCH** as a described procedure for UVM checkers. Its general
   form (accept an abstract counterexample only after concretisation; validate a model against
   its original by differential execution) is standard in model checking and compiler testing
   (row 3, recalled).

**Scope of the verdict.** Row 1 rests on the repository's line-by-line record. Rows 2, 4, 5: full
text in passages. Row 3: not read. The IEEE Xplore metadata query on counterexample replay with
UVM or testbench returned 0 records; the DVCon archive term "counterexample" returned no row;
one web query on formal counterexample replay returned a vendor product page and row 2. Not
read: vendor application notes on exporting formal counterexamples to simulation, which are the
likely place for a description of the first half as routine practice.

### 3.4 C4: formal conformance of a production UVM scoreboard to a documentation-derived oracle, both directions, without mutants

| # | Work | Status | What it does that overlaps | What it does not do |
|---|---|---|---|---|
| 1 | R. Adler, S. Krstić, E. Seligman, J. Yang (Intel), "CompMon: Ensuring Rigorous Protocol Specification and IP Compliance", DVCon U.S. 2011. | FULL TEXT (passages) | A production checker (a compliance monitor deployed "to seven disjoint verification environments") is itself the object of formal verification against the specification, in both directions, without mutants. Abstract: "We describe a rigorous approach to check that the monitor and the set of compliance rules it implements are complete, consistent and correct." Goal: "CompMon would raise a red flag when checking a waveform if and only if the waveform violates some of the rules in the specification." Both error directions are named: "Any yellow-but-not-green behavior (bug) indicates an incompleteness bug, and any green-but-not-yellow behavior (ladybug) indicates an inconsistency bug", where green is the set of waveforms the specification intends as legal and yellow the set the monitor passes. "Simulation exposes ladybugs; FV exposes both bugs and ladybugs." | The monitor is written "in the synthesizable subset of SV with SVA"; it needs no port. It is a protocol rule monitor, not a scoreboard with a reference model. The reference against which it is checked is a set of hand-written implied assertions and cover points, not an independently derived oracle of the whole specification. In the passages read the monitor is verified by itself, with its rules as assumptions; no RTL is in the loop. No replay step is needed or described. |
| 2 | C. Jard, T. Jéron, P. Morel, "Verification of Test Suites", TestCom 2000 (IFIP AICT 48, pp. 3 to 18). Earlier: K. Naik, B. Sarikaya, "Protocol Conformance Test Case Verification Using Timed-Transitions", PSTV XIV, 1995 (ABSTRACT). | ABSTRACT (archived publisher page) | Hand-written, industry-standard test collateral is checked against a formal specification by a model-checking-like procedure: "We present a formal approach to check the correctness and to propose corrections of hand-written test suites with respect to a formal specification of the protocol implementations to test. It is shown that this requires in general a complex algorithmic comparable to model-checking." Applied to "a significant part of the ATM Forum test suite for the SSCOP protocol". Naik and Sarikaya model-check a test case against a protocol specification and report: "A few errors are detected in the design of the test case." | Telecommunication protocol test cases (verdict-assigning test scripts), not hardware checkers. The specification is formal from the start. Which error directions are checked is not stated in the abstracts. |
| 3 | G. Jahangirova, D. Clark, M. Harman, P. Tonella, "Test Oracle Assessment and Improvement", ISSTA 2016. | FULL TEXT (passages) | The two-direction assessment of an existing oracle, with the same two terms this project uses and in the same sense: "Completeness: All correct program states are accepted by the oracle, which raises an alarm only for faulty states, with no false alarms (no false positives). Soundness: All faulty program states are rejected by the oracle, so there are no missed faults (no false negatives)." Each deficiency is reported as a counterexample test. | Software assertion oracles. The reference is the developer's judgement ("the human tester in the loop"), not a formal oracle. False negatives are found with mutants ("mutation testing to reveal false negatives"); false positives by search-based test generation, not by model checking. |
| 4 | F. Cerisier, A. Carmagnat (AEDVICES), A. Basili, G. Curchod (Melexis), "Qualification of a Verification IP under Requirement Based Verification standards: An approach to the verification of the verification", DVCon Europe 2018. | FULL TEXT (passages) | A UVM verification IP is the object under verification, against the protocol specification, in both directions, without design mutants: "The verification IPs (VIP) ... need to be qualified so that we ensure the VIPs are not letting protocol violations escaping the assertions nor protocol checkers." The analysis covers "The operational / functional mode of the protocol, in order to eliminate false negative checkers" and "The protocol violation conditions, in order to eliminate false positive checkers" (the naming of the two directions is the paper's). | Directed simulation with error injection, not formal search. The VIP is the authors' own, under development, for ISO 26262 qualification. |
| 5 | Sanchez Villalobos et al., arXiv:2611.26588; Y.-H. Huang, "Beyond Mutation Coverage" (`docs/LANDSCAPE.md`, B01, B03). | FULL TEXT (record); ABSTRACT | B01: production UVM scoreboards of the same IPs, documentation as the specification, formal qualification, escape direction. B03: both directions against an independent oracle, for benchmark testbenches. | B01: the scoreboard is not a formal object; mutants are required; no false-alarm direction. B03: no formal search; reference design, not documentation. |

**Verdict: PARTLY ANTICIPATED.** Settings, each of which supplies the combination minus one or
two elements:

1. Hardware, formal, both directions, mutant-free, production checker, but a synthesizable SVA
   monitor verified in isolation against hand-written implied properties (row 1, 2011).
2. Formal, hand-written production test collateral against a formal specification, in
   conformance testing of protocols (row 2, 1995 and 2000).
3. Both directions with the terms soundness and completeness, in software testing (row 3, 2016).
4. UVM checker classes as the object, both directions, per requirement, by simulation (row 4,
   2018).

Not found in this search: the combination applied to a class-based UVM monitor and scoreboard
(with a predictor) of an existing IP, against an oracle derived independently from the IP
documentation, by formal search in both directions.

Row 1 is the source a hardware reviewer is most likely to hold against C4. The draft's statement
that two-direction measurement "has been done for the testbenches of an RTL generation benchmark"
(`paper/main.tex`, Introduction) cites only a 2026 workshop poster for an idea that rows 1 to 4
document from 2000, 2011, 2016 and 2018.

**Scope of the verdict.** Rows 1, 3, 4: full text fetched, read in passages. Row 2: abstracts
only; the full text of Jard et al. was not obtained (Springer challenge; IRISA publication page
HTTP 403; HAL search returned no record). Row 5: as recorded in the repository. Not searched: the
ACM Digital Library, where the software-testing line (row 3 and its successors) is published;
citations of row 1 and row 2. Whether a later paper applies row 1's method to a UVM scoreboard
is the most direct open question, and a citation-forward search on row 1 decides it.

### 3.5 C5 (planned): automatic extraction of a formal model from class-based checker source

| # | Work | Status | What it does that overlaps | What it does not do |
|---|---|---|---|---|
| 1 | A. Cimatti, A. Micheli, I. Narasamdya, M. Roveri, "Verifying SystemC: a Software Model Checking Approach", FMCAD 2010. Related titles from IEEE Xplore (TITLE only): Y. Gao, X. Li, "An effective model extraction method with state space compression for model checking SystemC TLM designs", 2013; H. Garavel et al., "Verification of an industrial SystemC/TLM model using LOTOS and CADP", MEMOCODE 2009. | FULL TEXT (abstract and introduction); TITLE | Automatic translation of a class-based, event-driven verification and modelling language (C++ with the SystemC kernel) into the input of a model checker, including a model of the scheduler: "we approach formal verification of SystemC by reduction to software model checking". The abstract refers to earlier work: "Recent works translate SystemC into the input language of finite-state model checkers". | SystemC, not SystemVerilog classes or UVM (factory, phasing, TLM analysis ports, `uvm_tlm_analysis_fifo`, constraint solver). Models of designs, not checkers. |
| 2 | M. R. Kakoee, M. Riazati, S. Mohammadi, "Generating RTL Synthesizable Code from Behavioral Testbenches for Hardware-Accelerated Verification", Euromicro DSD 2008. Also: H. Huang et al., "A new event driven testbench synthesis engine for FPGA emulation", ASICON 2011; R. Henftling et al., "Re-use-centric architecture for a fully accelerated testbench environment", DAC 2003. | ABSTRACT (all three) | Automatic conversion of a non-synthesizable testbench into synthesizable RTL, which is a transition system: "we propose a method to convert an existing non-synthesizable testbench to a synthesizable one"; "to translate the behavioral testbench into synthesizable one for FPGA emulation"; "Starting with a behavioral testbench, we developed a seamless flow to generate a re-use-oriented architecture for a synthesizable testbench". | Behavioural Verilog or VHDL testbenches of 2003 to 2011. The abstracts do not mention classes, dynamic objects or UVM. The target is emulation speed, not model checking. |
| 3 | H. van der Schoot, A. Saha, A. Garg, K. Suresh (Mentor Graphics), "Off To The Races With Your Accelerated SystemVerilog Testbench", DVCon U.S. 2011. | FULL TEXT (passages) | States where the emulation line stops for UVM-style testbenches: the lower pin-level components are "synthesized into real hardware", "while other non-synthesizable testbench components – the higher transaction-level components like generators, scoreboards, coverage collectors etc. – remain in software running inside the simulator." And: "Classes and other dynamic or unpacked data types in SystemVerilog are generally not synthesizable". | It is evidence against anticipation by this line as of 2011: the scoreboard is the part that is not synthesized. No later vendor documentation was read. |
| 4 | Chi and Chen, DVCon U.S. 2010 (Section 3.1, row 2); Kölbl et al., DAC 2001 (Section 3.1, row 3). | FULL TEXT (passages); ABSTRACT | Chi and Chen state the problem C5 would solve ("cannot be compiled into a formal model") and work around it by simulation inside a hybrid tool. Kölbl et al. take the other route: a symbolic simulator for "the complete set of RT-level Verilog constructs", which makes extraction unnecessary for behavioural Verilog. | Neither extracts a model from class-based code. |
| 5 | Normal Computing, CIRCT-based verification stack (`docs/LANDSCAPE.md`, C03). | Page (opening sections), as recorded there | One tool chain that claims "UVM runtime support" and "bounded model checking". | Whether the bounded model checker accepts class-based code was not read. This is the item most likely to anticipate C5 and it is open. |

**Verdict: PARTLY ANTICIPATED.** Setting: automatic translation of class-based SystemC models to
model-checker input (row 1), and automatic synthesis of behavioural, non-class testbenches for
emulation (row 2). For UVM and SystemVerilog class-based checkers specifically: **NOT FOUND IN
THIS SEARCH**. The IEEE Xplore metadata query combining UVM or class-based testbench with formal
model, transition system, model checker or SMT returned 0 records; the query combining UVM with
formal semantics, model checking or symbolic execution returned 3 records, none relevant; two
web queries returned no such work.

C5 is not built. No claim about it is available to the paper beyond a statement of intent.

**Scope of the verdict.** Row 1: abstract and introduction read; rows 2: abstracts only; row 3:
passages. Not read: emulator vendor documentation after 2011 (Section 1.6, item 10); the CIRCT
fork of row 5; open-source front ends that parse SystemVerilog classes (slang, Surelog and UHDM,
Verilator's class support), any of which may already lower a subset of class code to a netlist;
commercial hybrid-formal tools; language-model-based translation of UVM checkers to assertions
(one web query, no direct result). The LLM-based route is a fast-moving area and the query should
be repeated.

### 3.6 C6 (planned): per-requirement soundness matrix

| # | Work | Status | What it does that overlaps | What it does not do |
|---|---|---|---|---|
| 1 | P. Basu, S. Das, P. Dasgupta, P. P. Chakrabarti, C. R. Mohan, L. Fix, "Formal Verification Coverage: Are the RTL-Properties Covering the Design's Architectural Intent?", DATE 2004; journal version "Design-Intent Coverage—A New Paradigm for Formal Property Verification", IEEE TCAD 25(10), 2006 (ABSTRACT). | FULL TEXT (first page) and ABSTRACT | For each higher-level requirement, a formal decision whether the lower-level checking collateral guarantees it, and a description of the gap when it does not: "(1) a method for checking whether the RTL-properties are covering the architectural-properties, that is, whether verifying the RTL-properties guarantee the correctness of the design's architectural intent, and (2) a method to identify the coverage holes in terms of the architectural-properties (or their sub-properties) that are not covered." This is a specification-grounded coverage measure of a checker set, per requirement, by proof. | The checker set is a set of temporal properties, not a scoreboard. Both levels are formal properties written by the design team; the upper level is not prose documentation. The result is logical implication between property sets, not a bounded proof that a checker's error flag rises on every first violation. |
| 2 | S. Katz, O. Grumberg, D. Geist, "'Have I Written Enough Properties?' A Method of Comparison Between Specification and Implementation", CHARME 1999. Also: A. Fedeli, F. Fummi, G. Pravadelli, "Properties Incompleteness Evaluation by Functional Verification", IEEE Trans. Computers, 2007. | ABSTRACT (both) | The completeness of a property set as a formally decided question (Katz et al., by simulation preorder between the implementation and the tableau of the specification), and as a fault-based estimate completed by model checking (Fedeli et al.). | Completeness is measured against the implementation or a fault model, not against a list of documented requirements. |
| 3 | H. Busch (Infineon), "Qualification of Formal Properties for Productive Automotive Microcontroller Verification", DVCon U.S. 2013. | FULL TEXT (passages) | Production use of a per-mutation record of which proven property detects which design mutation (OneSpin Quantify; Certitude for comparison). | The rows are code mutations, not requirements. |
| 4 | Cerisier et al., DVCon Europe 2018 (Section 3.4, row 4). | FULL TEXT (passages) | A requirement-indexed qualification of a UVM checker: the qualification is organised "so that each qualification test can be reported to a requirement of the protocol", with, per specification aspect, "the expected assertions to be fired under the invalid conditions and the related check (expected error)". It gives the reason mutants do not serve: "From the nature of automatic mutation testing, it is very difficult to map the result to a requirement-based approach". This is the matrix of C6, filled by directed tests. | Each cell is one or a few simulated tests, not a proof over all first violations and not a formal witness. |
| 5 | Adler et al., DVCon U.S. 2011 (Section 3.4, row 1); MooresLab benchmark (Section 2.1). | FULL TEXT (passages); site text | CompMon: rule-by-rule formal analysis of a monitor, where "each failing assertion presents a completeness issue, and each failing cover point is a consistency issue". MooresLab: a gate criterion "A checker that can disagree with a wrong DUT", decided by model judgement. | CompMon reports per implied property, not per documented requirement with a detection proof. MooresLab proves nothing. |

**Verdict: PARTLY ANTICIPATED.** Setting: formal property verification, where the coverage of a
set of properties with respect to a higher-level specification is decided per requirement by
proof (row 1), and safety-standard VIP qualification, where a requirement-indexed detection
matrix of a UVM checker is filled by directed simulation (row 4). Not found in this search: a
matrix whose cell is, for one documented requirement, either a bounded proof that a simulation
checker (monitor and scoreboard) flags every first violation or a formal witness that it does
not.

C6 is not built. No claim about it is available to the paper beyond a statement of intent.

**Scope of the verdict.** Row 1: first page of the DATE paper and the TCAD abstract. Row 2:
abstracts. Rows 3 to 5: passages. Not read: H. Chockler, O. Kupferman, M. Vardi on coverage
metrics for model checking; the vacuity literature (I. Beer et al.; O. Kupferman, M. Vardi); K.
Claessen, "A Coverage Analysis for Safety Property Lists", FMCAD 2007; J. Bormann's completeness
checking for property sets and US 7571398; M. Whalen et al., "Coverage Metrics for
Requirements-Based Testing", ISSTA 2006; D. Schuler, A. Zeller on checked coverage (all
RECALLED or seen in search summaries only). Each is a plausible closer neighbour than rows 2 and
3 and each is to be read before C6 is written up.

### 3.7 Summary

| Id | Verdict | Strongest single prior work | Reading status of that work |
|---|---|---|---|
| C1 | PARTLY ANTICIPATED (hybrid-formal reuse of scoreboards on the real DUT) | Agarwal and Gupta, DVCon U.S. 2010 | Full text, passages |
| C2 | PARTLY ANTICIPATED (conformance to non-deterministic specifications; inconclusive verdicts) | Barnett, Nachmanson, Schulte, MSR-TR-2001-56 | First page |
| C3 | PARTLY ANTICIPATED; the replay half alone is ANTICIPATED | Sanchez Villalobos et al., arXiv:2611.26588 | Full text (repository record) |
| C4 | PARTLY ANTICIPATED (formal two-direction verification of a synthesizable compliance monitor) | Adler, Krstić, Seligman, Yang, "CompMon", DVCon U.S. 2011 | Full text, passages |
| C5 | PARTLY ANTICIPATED for SystemC and for behavioural testbenches; NOT FOUND IN THIS SEARCH for UVM classes | Cimatti et al., FMCAD 2010 | Abstract and introduction |
| C6 | PARTLY ANTICIPATED (design-intent coverage of property sets; requirement-indexed VIP qualification by simulation) | Basu et al., DATE 2004 / TCAD 2006 | First page; abstract |

No candidate received the verdict ANTICIPATED as a whole, and none received NOT FOUND IN THIS
SEARCH as a whole.

## 4. Works a reviewer will expect to be cited that the paper draft does not cite

The draft's bibliography (`paper/refs.bib`) has 16 entries: arXiv:2611.26588, Certitude,
TapeoutBench, OpenTitan, this project, Beyond Mutation Coverage, MCY, GateTruth, BugGen, HierSVA,
CVDP, FVEval, the Verilator UVM post, Forbench, and two analog benchmarks. Its related-work
section (`paper/main.tex`, Section "Related work") cites nothing earlier than the Certitude paper
of 2007, and nothing from conformance testing, runtime verification or software-testing research.
The table lists what is missing, grouped by the reviewer community that will ask for it.

| # | Work | Why a reviewer expects it | Status here |
|---|---|---|---|
| 1 | Adler et al., "CompMon", DVCon U.S. 2011 | Formal verification of a production monitor against its specification in both directions. Nearest hardware precedent for C4. | FULL TEXT (passages) |
| 2 | Agarwal and Gupta, DVCon U.S. 2010; Chi and Chen, DVCon U.S. 2010 | Simulation scoreboards and reference models reused under formal engines on the real DUT; replay of formal traces through the scoreboard. Precedent for C1 and for the replay half of C3. | FULL TEXT (passages) |
| 3 | Cerisier et al., DVCon Europe 2018 | "Verification of the verification" for a UVM VIP, per requirement, both directions. Precedent for C4 and C6 in simulation. | FULL TEXT (passages) |
| 4 | Parizy and Iwashita, DVCon U.S. 2011 | Names and treats false errors of a golden reference model under specification non-determinism. Background for the false-alarm direction. | FULL TEXT (passages) |
| 5 | Jard, Jéron, Morel, TestCom 2000; Naik and Sarikaya, PSTV 1995 | Verification of hand-written test suites against a formal specification by model-checking techniques. The conformance-testing precedent for C4. | ABSTRACT |
| 6 | Jahangirova, Clark, Harman, Tonella, ISSTA 2016 (and the follow-up "An Empirical Validation of Oracle Improvement", IEEE TSE; fetched, not read) | Oracle assessment for false positives and false negatives, with the terms soundness and completeness in this project's sense. | FULL TEXT (passages) |
| 7 | E. Barr, M. Harman, P. McMinn, M. Shahbaz, S. Yoo, "The Oracle Problem in Software Testing: A Survey", IEEE TSE 2015 | The standard reference for the oracle problem. The draft uses the notion and cites nothing for it; arXiv:2611.26588 does not cite it either (`docs/PRIOR_ART_VERIFIED.md`, Section 3.8). | RECALLED |
| 8 | A. Francalanza et al., "A Foundation for Runtime Monitoring", RV 2017 | Defines monitor correctness: "detection soundness, whereby any rejections (resp. acceptances) flagged by the monitor imply that the system indeed violates (resp. satisfies) the property being monitored" and "detection completeness, by which all property violations (resp. satisfactions) are flagged accordingly". See the terminology note below. | FULL TEXT (passages) |
| 9 | Bauer, Leucker, Schallhart, TOSEM 2011; ETSI ES 201 873-1 (TTCN-3 verdicts); Barnett et al., MSR-TR-2001-56; J. Tretmans on ioco | Three-valued and inconclusive verdicts; conformance to a specification that admits several behaviours. Precedents for C2. | FULL TEXT (passages) for the first three; RECALLED for ioco |
| 10 | Basu et al., DATE 2004 and TCAD 2006; Katz, Grumberg, Geist, CHARME 1999; Fedeli et al., IEEE TC 2007; Busch, DVCon 2013 | Specification-grounded and mutation-based coverage of formal property sets. Precedents for C6 and for the planned bounded statements. | First page and ABSTRACT; ABSTRACT; ABSTRACT; passages |
| 11 | P. Lisherness, K.-T. Cheng, "Coverage discounting: A generalized approach for testbench qualification", HLDVT 2011; N. Bombieri et al., "Testbench Qualification of SystemC TLM Protocols through Mutation Analysis", IEEE TC 2014; D. Brownell, "Who's Watching the Watchmen?", DVCon (in `docs/LANDSCAPE.md`, B07, but not in `refs.bib`) | Academic and practitioner record of testbench qualification beyond the single Certitude citation. Lisherness and Cheng state that the technique can "expose checker insufficiencies". | ABSTRACT; ABSTRACT; FULL TEXT (passages) |
| 12 | Kölbl, Kukula, Damiano, "Symbolic RTL simulation", DAC 2001 | Symbolic analysis of design together with testbench and checkers, 25 years before Forbench, which the draft does cite. | ABSTRACT |
| 13 | Cimatti et al., FMCAD 2010; Kakoee et al., DSD 2008; van der Schoot et al., DVCon 2011 | Model extraction from class-based SystemC; testbench synthesis; the limit of UVM acceleration. Needed wherever C5 is mentioned as planned work. | Abstract and introduction; ABSTRACT; passages |
| 14 | A. Reid, "Who Guards the Guards? Formal Validation of the Arm v8-M Architecture Specification", OOPSLA 2017; Shimizu, Dill, Hu, FMCAD 2000 | Validation of the specification itself, including "How to avoid common-mode failures between the specifications". Bears on the oracle-independence argument (`AGENTS.md`, Section 3.3) and on the documentation defects this project reports. | FULL TEXT (abstract page); ABSTRACT |
| 15 | Memarian et al., PLDI 2016 | Formalising a prose standard whose readings differ. Precedent for the "admissible readings" of C2. | FULL TEXT (passages) |
| 16 | Clarke et al., CAV 2000 (counterexample-guided abstraction refinement) | The replay gate is a concretisation check for spurious counterexamples; the draft's "counterexample-guided exclusion" (its Method section) borrows the phrase. | RECALLED |
| 17 | Recent audits of graders in neighbouring fields, for the benchmark section: M. Du et al., "Measuring the Checker: Mutation Analysis for GPU-Kernel Benchmark Oracles", arXiv:2609.22220; Y. Zhu, R. Ranawat, "What Do RTL Repair Benchmarks Actually Measure?", arXiv:2610.28595 | Same-year work on the reliability of benchmark oracles. | FULL TEXT (abstract page) |

**Terminology note (affects the paper's first table).** This project calls a checker that
accepts an illegal trace *unsound* and one that rejects a legal trace *incomplete*
(`paper/main.tex`, Introduction; `AGENTS.md`, Section 1). Row 6 uses the two words in the same
sense. Row 8 uses them in the opposite sense: there a *sound* monitor is one whose rejections
are always justified, so a false alarm is a soundness failure. Row 1 uses a third naming
(an accepted illegal waveform is an "incompleteness bug", a rejected legal one an "inconsistency
bug"). A reader from runtime verification or conformance testing will read the draft's table
inverted unless the paper defines both terms where they first occur and names the convention it
follows.

## 5. What remains unsearched, and how to close it

| # | Open item | Why it matters | How to close it |
|---|---|---|---|
| 1 | Citation-forward search on CompMon (2011), Agarwal and Gupta (2010), Chi and Chen (2010), Jard et al. (2000), Jahangirova et al. (2016) and arXiv:2611.26588. | A later paper that applies one of these to a UVM scoreboard would anticipate C4 or C1 outright. This is the largest gap of this run. | Google Scholar "cited by" in a browser; Semantic Scholar with an API key. |
| 2 | ACM Digital Library. | The software-testing oracle literature and DAC papers before the IEEE co-listing. | Browser session with library access; repeat the IEEE queries of `tools/landscape_queries.txt`. |
| 3 | Full texts behind paywalls or challenges. To obtain: Jard, Jéron, Morel (TestCom 2000, doi 10.1007/978-0-387-35516-0_1); Naik and Sarikaya (1995, doi 10.1007/978-0-387-34867-4_7); Basu et al. (TCAD 2006, doi 10.1109/TCAD.2005.859490); Katz et al. (CHARME 1999, doi 10.1007/3-540-48153-2_21); Kölbl et al. (DAC 2001, doi 10.1145/378239.378278); Kakoee et al. (DSD 2008, doi 10.1109/DSD.2008.128); Huang et al. (ASICON 2011, doi 10.1109/ASICON.2011.6157199); Henftling et al. (DAC 2003, doi 10.1145/775832.775929); Fedeli et al. (IEEE TC 2007, doi 10.1109/TC.2007.1012). | Verdicts for C4, C5 and C6 rest on their abstracts. | Institutional access. For each: which error directions, which object, whether classes are handled. |
| 4 | Works named from recall and not fetched: Clarke et al. (CAV 2000); Barr et al. (TSE 2015); Tretmans (ioco); Chockler, Kupferman, Vardi (coverage metrics); Beer et al. (vacuity); Claessen (FMCAD 2007); Bormann (completeness of property sets); Whalen et al. (ISSTA 2006); Schuler and Zeller (checked coverage); Hierons (verdict functions); Eisner et al. (weak and strong views); modal transition systems; Niedermayr et al. (pseudo-tested methods; located by one web query, not read). | They are cited in Sections 3 and 4 as expected citations and may not be quoted or characterised in the paper until read. | Fetch and read; replace RECALLED by a reading status. |
| 5 | "Beyond Mutation Coverage", full text (Section 2.3). | Nearest two-direction work of 2026. | OpenReview forum `Hbh2iIrUj6` in a browser. |
| 6 | Kumar audit, primary report (Section 2.2). | Only a trade-press account exists. | Ask the author; search for the named book; re-run the arXiv author query monthly. |
| 7 | MooresLab rubric ("rating skills") and its publication state (Section 2.1). | Decides whether its scoreboard criteria can be compared with C6. | Load the methodology page in a browser; follow the link "Read the rating skills" if present. |
| 8 | arXiv topical queries (Section 1.6, item 7). | One query (UVM with formal semantics, transition system, formal model or symbolic execution) has no result; the API matches exact word forms only. | Re-run the arXiv block of `tools/landscape_queries.txt` with plural and hyphenated variants; use the arXiv listing search in a browser. |
| 9 | Proceedings not browsed: FMCAD, HVC, MEMOCODE, FDL, CAV (tool and hardware tracks), DVCon Europe and India 2026, DAC 2026, ICCAD 2026; the Verification Horizons archive. | Metadata search misses papers whose abstracts use other words (for example "predictor", "reference model", "checker IP"). | Browse the tables of contents 2018 to 2026; DBLP venue pages in a browser. |
| 10 | Emulator and hybrid-formal vendor documentation; the CIRCT fork of `docs/LANDSCAPE.md`, C03; class support of open-source SystemVerilog front ends. | The likely location of prior art for C5. | Read the tool documentation; test whether the CIRCT bounded model checker accepts a class-based monitor. |
| 11 | Patents (US 7571398, US 8359559, US 11941335 seen by title; no database searched). | "Checker completeness" and "checker quality" appear in patent titles; a patent can anticipate C6. | Google Patents full-text search; read the three documents with OCR. |
| 12 | Dissertations (one web query; ProQuest and national repositories not searched). | Theses on testbench qualification and on formal analysis of verification code. | ProQuest, DART-Europe, university repositories. |
| 13 | Independent check of this document. | `AGENTS.md`, Section 3.4, rule 1. The verdicts above are the search agent's own. | A separate agent receives this file, re-fetches the quoted sources, and matches each quotation. |

## 6. Wording for the contribution statement that the evidence supports

### 6.1 Statements the evidence supports

Each statement is qualified by the limits of Sections 1.6 and 5, and each is to be accompanied by
the citations named.

1. On the combination (C4):

   > We treat the UVM monitor and scoreboard of an existing open-source IP as the artifact under
   > verification and search, with a bounded model checker, for traces on which its verdict
   > differs from that of an oracle formalised independently from the IP documentation, in both
   > directions and without mutants. Each element has precedent: formal verification of a
   > production compliance monitor against its specification in both directions [CompMon];
   > verification of hand-written test suites against a formal specification [Jard et al.];
   > assessment of test oracles for false positives and false negatives [Jahangirova et al.];
   > requirement-based qualification of a UVM verification IP by simulation [Cerisier et al.];
   > and specification-grounded detection of scoreboard escapes on the same IPs with mutants
   > [Verify the Verifier]. In a search whose limits are stated in Section X, we did not find
   > these elements combined for a class-based UVM scoreboard.

2. On the false-alarm direction with the real design (C1):

   > For the false-alarm query the unmodified RTL drives the checker model, so that every witness
   > is a behaviour of the real design that the checker rejects. Simulation scoreboards have been
   > run under hybrid formal engines against the real design since at least 2010 [Agarwal and
   > Gupta; Chi and Chen], with the testbench executed by a simulator and with design bugs as the
   > target. Here the checker is a formal model, the target is the checker's rejection, and an
   > independent oracle decides whether the rejected behaviour is legal. We did not find a
   > reported false alarm of a production UVM scoreboard obtained by formal search.

3. On the oracle (C2):

   > The oracle reports a violation only when the observed behaviour is outside every reading of
   > the documentation that it admits, which is conformance to a non-deterministic specification
   > [Barnett et al.; ioco], and it reports deviation from a default reading, where the
   > documentation is silent, on a separate output, in the manner of an inconclusive verdict
   > [TTCN-3; Bauer et al.]. The application of these verdict semantics to the prose
   > documentation of a hardware IP, with the readings enumerated as explicit hypotheses, is what
   > we add.

4. On replay (C3):

   > Because the checker model is a hand-written port, a formal witness is a candidate until the
   > unmodified UVM classes return the same verdict on the same trace; the port is validated
   > against those classes by differential replay. Replay of formal counterexamples in the UVM
   > bench is established practice [Verify the Verifier; Agarwal and Gupta] and is not claimed.
   > What the fidelity chain adds is the validation of a formal model of the checker against the
   > classes it models.

### 6.2 Statements the evidence does not support

1. Any use of "first", "novel" or "to our knowledge the first" (`AGENTS.md`, Section 3.1, rule 7).
   The two unread items of `README.md`, Section 8.3, are now: one read (MooresLab, A20: no
   overlap with C1 to C5; Section 2.1), one still not read in full ("Beyond Mutation Coverage",
   B03; Section 2.3). The rule's condition is not met, and Section 5, items 1 and 2, are open
   independently of it.
2. "Formal verification of a checker against its specification has not been done": refuted by
   CompMon (2011) and, for test suites, by Jard et al. (2000).
3. "Two-direction measurement of checker error was introduced in 2026": refuted by Jahangirova
   et al. (2016), CompMon (2011) and Cerisier et al. (2018). The Introduction of
   `paper/main.tex` cites only the 2026 poster for it and should cite these.
4. "Replay on the real classes distinguishes this work": refuted for the replay itself by
   arXiv:2611.26588, whose replay runs in the full bench.
5. Any contribution claim for C5 or C6. Neither is built. Both may be stated as planned work,
   with Cimatti et al. and the testbench-synthesis papers beside C5 and with design-intent
   coverage and Cerisier et al. beside C6.
6. "No one has formalised UVM": this search found no such work (Section 3.5); the search did not
   reach vendor tools or the ACM Digital Library, and the statement stays in the form "not found
   in this search".

### 6.3 Corrections this search implies for existing documents

These are recommendations to the lead. No file other than this one and
`tools/landscape_queries.txt` was edited.

| Document | Location | Recommendation |
|---|---|---|
| `paper/main.tex` | Introduction, sentence beginning "Measuring a checker's errors in both directions is not new" | Add the citations of Section 6.2, item 3. |
| `paper/main.tex` | Introduction, table of the two queries; Background | Define "unsound" and "incomplete" at first use and name the convention (Section 4, terminology note). |
| `paper/main.tex` | Related work, paragraph "Formal and open-source execution of testbenches" | The sentence "no formal model of a production UVM scoreboard or monitor used as the object of model checking was found" stays true of UVM class-based checkers in this search; add that a synthesizable production monitor was verified formally against its specification in 2011 (CompMon) and that scoreboards were run under hybrid formal engines in 2010. |
| `paper/main.tex` | Related work, `\todo` on entries A20 and A19 | A20 is read (Section 2.1): model-judged, no execution. A19 remains unobtainable. The IEEE Xplore and DVCon parts of the `\todo` are done within the limits of Section 1.6; the ACM part is not. |
| `docs/LANDSCAPE.md` | Entries A20, A19, B03; Section 5, gaps G1, G2, G6 | At the next refresh: promote A20 to VERIFIED (page text); record the attempts for A19 and B03; qualify G1 (CompMon), G2 (hybrid-formal reuse; Parizy and Iwashita) and G6 (arXiv:2611.26588 replays in the native bench; Agarwal and Gupta replay formal traces through the scoreboard). Add the sources of Section 3 as entries. |
| `README.md` | Section 8.3 | Record that A20 is read (site text) and that the full text of B03 was not obtained (attempts in Section 2.3); IEEE Xplore is searched at metadata level, the ACM Digital Library, Google Scholar and patent databases are not. The novelty rule of `AGENTS.md`, Section 3.1, rule 7, stays in force. |
