# Novelty search: prior work for the candidate contributions C1 to C6

Project: uvm-escape. Date of run: 2026-11-24. Status: revision 2 (2026-11-24). Author: a search
agent (subagent). Revision 1 was examined by an independent checker
(`docs/AUDIT_NOVELTY_SEARCH.md`; verdict: accurate with listed corrections K1 to K14; the six
verdicts stand). Revision 2 applies the fourteen corrections; they are recorded in Section 7.
Revision 2 is not itself audited.

## Contents

1. Purpose, method, date, queries and access limits
2. The previously unread items
3. Per-contribution analysis, C1 to C6
4. Works a reviewer will expect to be cited that the paper draft does not cite
5. What remains unsearched, and how to close it
6. Wording for the contribution statement that the evidence supports
7. Corrections (revision 2)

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
| C6 | A per-requirement soundness matrix: for each documented requirement, a bounded proof that the checker detects every first violation of it, or a witness that it does not. | Designed (`docs/DESIGN_SOUNDNESS_MATRIX.md`); prototype files exist (`harness/formal_matrix/`); no recorded result; not audited (Section 3.6; corrected in revision 2, K9). |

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
| FULL TEXT (in full) | Every page of the extracted text was read in sequence. Used for one work read for revision 2 (Scaria et al., 2018) and for readings by the audit, which are attributed to it. |
| CONFIRMED | Named from recall in revision 1; the audit confirmed the bibliographic record and, where available, read the abstract. Confirmation is at bibliographic and abstract level only. Not read in full; not to be quoted. |
| COMPLETED | As CONFIRMED, for a work that revision 1 named without title or venue; the audit supplied them. |
| RECALLED | Status of revision 1 for works named from background knowledge. No work carries it in revision 2 (Section 4.2). |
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
   non-result page. No citation-forward ("cited by") search was possible in this search. The
   audit later ran one through Semantic Scholar for seven works (Section 5, item 1; K14).
3. **DBLP, OpenAlex, Semantic Scholar: not searched.** DBLP returned a bot check on `dblp.org` and
   on `dblp.uni-trier.de`. OpenAlex returned "Rate limit exceeded" (daily keyless budget used).
   Semantic Scholar returned HTTP 429 to this search; it answered the audit after retries.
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
8. **Patents: not searched.** Three USPTO documents reached through web search were fetched; the
   PDFs are page images and yielded no text. None is cited in revision 2 (K10). No patent
   database was searched.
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

The audit repeated the attempts on 2026-11-24 (both OpenReview API hosts, the PDF URL, the
Wayback Machine, a Semantic Scholar title match) with the same result (audit, Section 7, row 5).
The work remains unread, and the repository's rule against a novelty claim remains in force
(Section 5).

To close: open the OpenReview forum in a browser.

### 2.4 Venues the first scan did not search

| Venue | Result of this run |
|---|---|
| DVCon U.S. 2026 index | Opened. 126 distinct title strings (papers, slides and posters counted separately). No title concerns scoreboard or checker quality, testbench qualification, or formal analysis of testbench code. Titles with "formal" concern design verification (network-on-chip, equivalence of sorting algorithms, connectivity, sign-off, debugging assistants). |
| DVCon archive, all years and regions | Searched by keyword. The relevant returns are used in Section 3: Chi and Chen (2010), Agarwal and Gupta (2010), Adler et al. (2011), Parizy and Iwashita (2011), van der Schoot et al. (2011), Busch (2013), Cerisier et al. (2018), and, by title only, Pardalos et al. (2024). The search terms "counterexample", "escape" and "oracle" returned no row. |
| IEEE Xplore | Searched (metadata). The relevant returns are used in Section 3. Queries on UVM with formal model, transition system or SMT; on verification environment with false alarm; and on scoreboard with escapes returned no relevant record. |
| ACM Digital Library | Not searched (Section 1.6, item 1). |

## 3. Per-contribution analysis

Format of each subsection: the closest prior works found (at most five rows), each with what
overlaps and what does not; the verdict; the scope of the verdict. "Audit" denotes
`docs/AUDIT_NOVELTY_SEARCH.md`. Where a row was changed in revision 2, the correction number of
Section 7 is given.

### 3.1 C1: completeness search with the real design in the loop

| # | Work | Status | What it does that overlaps | What it does not do |
|---|---|---|---|---|
| 1 | A. Agarwal (Texas Instruments), G. Gupta (Synopsys), "Combining Simulation with Formal Techniques to Reduce the Overall Verification Cycle", DVCon U.S. 2010. | FULL TEXT (passages); read in full by the audit (K1, K2) | A methodology report on design verification of a multi-channel DMA ("approximately half a million gates") with the Synopsys Magellan hybrid tool. The simulation testbench's monitors and scoreboard are co-executed with stimulus that the formal engines generate on the real DUT: "In one of our recent design, we reused monitors and scoreboard developed for simulation testbench in our formal verification environment." "Reference Model integrated into scoreboard is a non cycle accurate model mimicking complex DUT behavior." The stated purpose of the reuse is "validating Formal constraint model against passive testbench components"; a listed objective is to "Validate monitors and scoreboard against Formal verification environment." | The scoreboard is not seen by the formal engines: "add_env_inline command prevents the Magellan formal engines from seeing the testbench code that was encapsulated within Verilog file tb_inst_inline.v." It runs in the tool's simulator on engine-generated stimulus and on replayed formal traces. The engines target assertions and coverage of the design; a scoreboard mismatch is a by-product, not a search target. No error direction is defined for the scoreboard and no oracle classifies a mismatch. The whole paper reports no false alarm; it reports one unclassified mismatch: "Our initial runs have already shown us good promise as we were already able to identify a mismatch with reference model for the OCP Master Commands." |
| 2 | R. Chi (Entropic), X. Chen (Synopsys), "Reusing Testbench Components in a Hybrid Simulation-Formal Environment", DVCon U.S. 2010. | FULL TEXT (passages); read in full by the audit | Same tool and setting. Listed benefit: "Identify discrepancies between a reference model and the DUT behavior in formal environment." States the obstacle that C1 removes by a hand port: "Testbench components are excluded from the pure formal verification environment because they cannot be compiled into a formal model." | The same separation: "We had to make sure that the code only seen by the simulator in the hybrid-formal set up did not contain any logic feeding into the fan-in cone of an assertion targeted by formal engines or used as a constraint." No discrepancy is reported (audit, Section 2.1). |
| 3 | G. Jahangirova, D. Clark, M. Harman, P. Tonella, "Test Oracle Assessment and Improvement", ISSTA 2016 (K11). | FULL TEXT (passages) | The logical form of C1 in software testing: a search over executions of the real program for one on which an existing oracle raises an alarm although the behaviour is correct. "we detect its false positives by generating execution scenarios where the assertion fails when it should hold because the behaviour of the program is deemed correct". | A search-based test generator, not a model checker; a human, not an oracle, decides that the behaviour is correct; software assertions, not hardware checkers. |
| 4 | A. Kölbl, J. Kukula, R. Damiano, "Symbolic RTL simulation", DAC 2001; Z. Yang et al., "Forbench", arXiv:2608.01045, ICCAD 2026 (`docs/LANDSCAPE.md`, C02). | ABSTRACT; FULL TEXT (passages) | Symbolic analysis of the design together with the testbench and its checks. Kölbl et al.: "Simulation of systems composed of design, testbench and correctness checkers, however, requires the complete set of HDL constructs." Forbench proposes that a golden reference "can be symbolically simulated in parallel with the DUT, effectively enabling symbolic differential testing". | Behavioural Verilog testbenches of 2001; a Python testbench in Forbench, in whose text "UVM" and "scoreboard" do not occur. Neither treats a checker rejection of a correct design as the object. |
| 5 | M. Parizy, H. Iwashita (Fujitsu Laboratories), "Getting Rid of False Errors when Verifying LSI Designs Including Non-Determinism", DVCon U.S. 2011. | FULL TEXT (passages) | Names the phenomenon that C1 searches for: "False errors will be often reported i.e. the GRM will output something different from the Design Under Test(DUT) whereas when we look at the design specs, the DUT's output is also correct." | It avoids false errors by a monitor design; it does not search for them in an existing checker, and nothing is formal. |

**Verdict: PARTLY ANTICIPATED.** The setting is narrower than revision 1 stated (K1). What exists:
simulation scoreboards have been co-executed, in a simulator, with stimulus that a formal engine
generated on the real design (rows 1 and 2, 2010), with the testbench code hidden from the
engines; a mismatch is then observable, and it is not a state the engine targets or searches
for. A search of the real implementation for false alarms of an existing oracle exists in
software testing (row 3). Symbolic simulation of design and behavioural testbench together
exists (row 4). The false alarm as a phenomenon of reference models is described (row 5).

Not found in this search: (a) a formal model of a class-based UVM monitor and scoreboard inside
the model that the solver reasons about, composed with unmodified RTL; (b) a search whose target
is the checker's rejection of the real design, with an independent oracle classifying the
witness; (c) a reported false alarm of a production UVM scoreboard found by formal search.

What rows 1 and 2 defeat: any sentence that a production simulation scoreboard has not before
been exercised by stimulus that a formal tool generated on the real design. No such sentence is
to be written.

**Scope of the verdict.** Rows 1 and 2: passages read here; read in full by the audit. Row 3:
pages 1 to 4. Row 4: one abstract, one full text in passages. Row 5: passages. Citation-forward
search on rows 1 and 2 (audit, Section 7, through Semantic Scholar, whose coverage of DVCon is
partial): one citing work for row 1, none for row 2, neither bearing on C1. Not read:
hybrid-formal tool documentation.

### 3.2 C2: two verdict layers and admissible readings

| # | Work | Status | What it does that overlaps | What it does not do |
|---|---|---|---|---|
| 1 | M. Barnett, L. Nachmanson, W. Schulte, "Conformance Checking of Components Against Their Non-deterministic Specifications", Microsoft Research MSR-TR-2001-56, 2001. The same principle is stated in the documentation of Microsoft's Accordant tool (page "conformance-testing"; date not read; not re-checked by the audit). | FULL TEXT (first page) here; read in part by the audit, which confirms the characterisation | A specification that admits a set of behaviours; an implementation fails only when its behaviour is outside the set: "the specification may permit a set of possible behaviors". The Accordant documentation states the rule in the terms of C2: "As long as one interpretation explains the behavior, conformance holds." | The set comes from deliberate non-determinism of a formal model (AsmL), not from enumerated readings of ambiguous prose. No second layer for silence. Run-time conformance checking of software components. |
| 2 | ETSI ES 201 873-1 V4.15.1 (2023-04), TTCN-3 core language. | FULL TEXT (passages) | A standardised verdict set with a value between pass and fail: "pass, fail, inconc, none and error"; "NOTE 2: inconc means an inconclusive verdict." Table 30 gives the overwriting rules. | The inconclusive verdict is assigned by the test writer per test case; it is one ordered verdict, not two parallel layers. |
| 3 | A. Bauer, M. Leucker, C. Schallhart, "Runtime Verification for LTL and TLTL", ACM TOSEM 20(4), 2011. Related: G. Bruns, P. Godefroid, "Model Checking Partial State Spaces with 3-Valued Temporal Logics", CAV 1999 (ABSTRACT). | FULL TEXT (abstract and passages); ABSTRACT | A three-valued monitor verdict: "a three-valued semantics (with truth values true, false, inconclusive) as an adequate interpretation as to whether a partial observation of a running system meets an LTL or TLTL property." | The third value arises from an incomplete observation or model, not from an incomplete or ambiguous specification text. |
| 4 | K. Memarian et al., "Into the Depths of C: Elaborating the De Facto Standards", PLDI 2016. | FULL TEXT (passages) | A prose standard with several defensible readings, formalised with selectable candidate semantics: "Each of these de facto standards is itself unclear and they all differ, from each other and from the ISO standard". | A programming-language standard. A verdict quantified over all readings is not what the passages read describe. |
| 5 | Hardware checkers under a defective or non-deterministic specification: Adler et al., "CompMon", DVCon U.S. 2011 (Section 3.4, row 1; K12); Parizy and Iwashita, DVCon U.S. 2011; K. Shimizu, D. L. Dill, A. J. Hu, "Monitor-Based Formal Specification of PCI", FMCAD 2000 (ABSTRACT). | FULL TEXT (passages); FULL TEXT (passages); ABSTRACT | CompMon reports that its formal effort "also led to the discovery of several ambiguously stated clauses in the specification" and that "19 such improvements have been made to the specification". Parizy and Iwashita give "a margin parameter to control the degree of strictness of the verification". Shimizu et al. report "finding several bugs in the standard". | CompMon resolves each ambiguity to a single reading by changing the specification, which its authors own; that is the alternative to C2 and is not open for a third-party IP. None reports silence on a separate verdict channel or quantifies a violation over a set of readings. |

Nearest hardware-side neighbour for the separation of silence from content (K12): K. Claessen,
"A Coverage Analysis for Safety Property Lists", FMCAD 2007, pp. 139 to 145. Status: ABSTRACT
(IEEE Xplore abstract endpoint, read 2026-11-24). The abstract states that the analysis finds
"scenarios where the property list under analysis does not constrain a certain output at a
certain point in time", provides "means for the specificier to annotate properties in order to
control what cases are supposed to be underconstrained", and "makes an explicit distinction
between intentionally and unintentionally underspecified behavior". It concerns lists of formal
properties, not prose and not a verdict of a checker. The full text is to be read before the
paper uses it for C2.

From this project's own record: arXiv:2611.26588 keeps the documentation unamended ("where the
documentation and the RTL disagree, the documentation is kept as is") and reports assertions that
fail on the reference RTL because "they require tighter timing than the RTL implements, or they
encode a documented requirement that the RTL does not follow" (`docs/PRIOR_ART_VERIFIED.md`,
Sections 3.4 and 4, item 3). That is the problem C2 addresses, without verdict layers.

**Verdict: PARTLY ANTICIPATED** (confirmed by the audit). Setting: conformance checking against
non-deterministic specifications supplies the rule of the first layer (row 1);
conformance-testing and runtime-verification verdict sets supply a verdict that is neither pass
nor fail (rows 2 and 3); formalisation of an ambiguous prose standard with candidate readings
exists for C (row 4); intended versus unintended underspecification is distinguished for
property lists (Claessen).

Not found in this search: an oracle for a hardware IP's documentation that enumerates the
readings the prose admits as explicit hypotheses, raises a violation only when all surviving
hypotheses are contradicted, and reports deviation from a default reading, where the prose is
silent, on a second output that never sets the first. The term "admissible reading" was not
found in any source.

**Scope of the verdict.** Row 1: first page and one documentation page here; pages 1 to 3 and 17
and selected sentences by the audit. Rows 2 to 4: passages; not examined by the audit. Row 5:
passages and one abstract. Works named beside this verdict and not read beyond bibliographic and
abstract level (statuses in Section 4.2): Tretmans (2008) on ioco; Hierons (2009) on verdict
functions; Eisner et al. (2003) on truncated paths, whose abstract does not contain the weak and
strong views; Larsen and Thomsen (1988), a candidate origin of modal transition systems. The
analogy to certain answers over incomplete databases, made in revision 1, is withdrawn: no work
was read for it (audit, Section 5).

### 3.3 C3: replay on the real classes as the acceptance gate; differential validation of the port

| # | Work | Status | What it does that overlaps | What it does not do |
|---|---|---|---|---|
| 1 | Sanchez Villalobos et al., "Verify the Verifier", arXiv:2611.26588 (`docs/PRIOR_ART_VERIFIED.md`). | FULL TEXT (line by line, in the repository's record) | Each formal counterexample is replayed as a directed UVM test in the native OpenTitan bench, and the scoreboard's verdict in that replay is the reported confirmation: "In 36 of the 41, the Adversarial Challenger's directed test fired the qualified assertion on the mutant, the same test left it silent on the reference, and OpenTitan's scoreboard reported a pass" (`docs/PRIOR_ART_VERIFIED.md`, row C26). The replay runs in the full bench on a commercial simulator, a higher fidelity than this project's reduced environment. | The counterexample is a counterexample to an RTL assertion, not a witness from a model of the scoreboard; the paper has no formal port of the checker. Replay is reported as a rate, not applied as a gate. |
| 2 | Agarwal and Gupta, DVCon U.S. 2010 (Section 3.1, row 1). | FULL TEXT (passages); in full by the audit | Formal traces are replayed into the simulator so that the real testbench classes judge them: "during replay of Formal traces into the Simulator to be passed to Monitors and Scoreboard". | The replay validates the formal constraint model, not a formal model of the checker. |
| 3 | E. Clarke, O. Grumberg, S. Jha, Y. Lu, H. Veith, "Counterexample-Guided Abstraction Refinement", CAV 2000, LNCS, pp. 154 to 169, doi 10.1007/10722167_15. | CONFIRMED (bibliographic and abstract level, by the audit; not read here) | The general principle: a counterexample found on an abstract model may be spurious and is examined against the concrete system. C3 is this check with a hand-written port as the abstract model and the UVM classes as the concrete system. | Not about testbenches. Not to be quoted until read. |
| 4 | F. Cerisier et al., DVCon Europe 2018 (Section 3.4, row 5). | FULL TEXT (passages); in full by the audit (K6) | The verdict of real UVM checker classes is recorded through an extension of the UVM report mechanism: "The class aed_report_catcher extends the UVM class uvm_report_catcher". This project's replay engine also observes verdicts through a report catcher (`harness/replay/AUDIT_01.md`, Section 3, first row). | No stored trace is replayed: the stimulus is a live simulation against "a small behavioral model of the protocol which has the ability to generate both valid and invalid frames". The catcher demotes expected errors; it is not observe-only. No formal witness, no formal port. |
| 5 | Jahangirova et al., ISSTA 2016. | FULL TEXT (passages) | Every reported oracle deficiency is delivered as an executable test on the real program and its real assertion. | Software; no intermediate model that needs validation. |

**Verdict: PARTLY ANTICIPATED** (unchanged by the audit). The two halves differ.

1. Replay of a formal counterexample or trace through the real UVM monitors and scoreboard, with
   their verdict as the confirmation: **ANTICIPATED** by row 1 for this very set of IPs, and
   practised in 2010 (row 2). This half is not a point of difference.
2. A hand-written formal port of a UVM checker, validated against the unmodified classes by
   differential replay, with the replay verdict as a gate on every formal witness: **NOT FOUND
   IN THIS SEARCH** as a described procedure for UVM checkers. Its general form is standard in
   model checking (row 3).

**Scope of the verdict.** Row 1 rests on the repository's record. Rows 2, 4, 5: passages. Row 3:
not read. The IEEE Xplore metadata query on counterexample replay with UVM or testbench returned
0 records; the DVCon archive term "counterexample" returned no row. Not read: vendor application
notes on exporting formal counterexamples to simulation.

### 3.4 C4: formal conformance of a production UVM scoreboard to a documentation-derived oracle, both directions, without mutants

| # | Work | Status | What it does that overlaps | What it does not do |
|---|---|---|---|---|
| 1 | R. Adler, S. Krstić, E. Seligman, J. Yang (Intel), "CompMon: Ensuring Rigorous Protocol Specification and IP Compliance", DVCon U.S. 2011. | FULL TEXT (passages; the passages quoted here were re-read on 2026-11-24 for revision 2); read in full by the audit (K3, K4) | Formal verification of a production checker, by itself, against its specification, in both error directions, without mutants. The checker is deployed code: "CompMon has been deployed to seven disjoint verification environments so far". Goal: "CompMon would raise a red flag when checking a waveform if and only if the waveform violates some of the rules in the specification." Both directions are named: "Any yellow-but-not-green behavior (bug) indicates an incompleteness bug, and any green-but-not-yellow behavior (ladybug) indicates an inconsistency bug." The reference is independent of the checker by the authors' statement: the formal checks "are an independent set from the set of compliance rules implemented in CompMon". The escape direction is checked universally per implied property: an assertion "passes the Inspect test if and only if it is implied by the assumptions", where "The assumption set consists of all the compliance rules that are implemented in CompMon." | See the list of differences below the table. In short: a synthesizable SVA rule monitor given to the tool directly; no RTL in the loop; the false-alarm direction checked only by reachability of listed legal scenarios; the reference is two property lists, not a total oracle. |
| 2 | S. Scaria, S. Sood, E. Seligman (Intel), "Let's be Formal While Talking About Verification Quality: A Novel Approach to Qualify Assertion Based VIPs", DVCon U.S. 2018 (year and region as the archive lists them). Found by the audit's citation-forward search on row 1 (K13). | FULL TEXT, read in full here on 2026-11-24 (6 pages, from `dvcon-proceedings.org`) | A successor of row 1 (it cites CompMon as [Sel11]) for assertion-based verification IPs. It poses three questions of a property set: "1) Consistency: Did I over constrain my design? 2) Completeness: Can my set of properties really be considered exhaustive, or are there cases where it may miss RTL bugs? 3) Correctness: Do our properties actually describe the intended protocol?" False-alarm direction ("consistency"): two instances of the VIP are connected back to back as initiator and target and run under a formal tool with cover properties; "If a cover point is missed, that usually indicates that our properties overconstrain the design, conflicting with each other and disallowing legal behaviors." Escape direction ("completeness"): "we combine fault injection with the exhaustiveness of formal verification"; the question per injected fault is "if there was actually a fault in the design, will any property catch it?" Reported: "Total Faults injected: 1515", "Total Faults Non-Activated: 136", "Total Faults Non-detected: 4"; and "two cases where the specification documents contained waveform diagrams (which we had converted to cover points) that were actually not possible under the rules of the protocol". | The checkers are synthesizable assertion sets: "We also need constant vigilance to ensure that our ABVIPs are implemented in synthesizable verilog". The escape direction uses mutants of an RTL model and needs one: "at least one mature RTL model, which implements the checked protocol, is needed". The false-alarm direction is again reachability of listed covers. The paper states the limit itself: "we have no formal proof that our Consistency covers are sufficient, or that our Completeness process injected sufficient faults". No oracle, no class-based code, no port, no replay. The third question (correctness against the intended protocol) is left to CompMon's approach. |
| 3 | C. Jard, T. Jéron, P. Morel, "Verification of Test Suites", TestCom 2000 (IFIP AICT 48, pp. 3 to 18). Earlier: K. Naik, B. Sarikaya, "Protocol Conformance Test Case Verification Using Timed-Transitions", PSTV XIV, 1995. | ABSTRACT (archived publisher pages) | Hand-written, industry-standard test collateral checked against a formal specification by a model-checking-like procedure: "We present a formal approach to check the correctness and to propose corrections of hand-written test suites with respect to a formal specification of the protocol implementations to test." Applied to "a significant part of the ATM Forum test suite for the SSCOP protocol". Naik and Sarikaya: "A few errors are detected in the design of the test case." | Protocol test scripts, not hardware checkers. The specification is formal from the start. Which error directions are checked is not stated in the abstracts. |
| 4 | Jahangirova et al., ISSTA 2016. | FULL TEXT (passages); pages 1 to 4 by the audit | The two-direction assessment of an existing oracle, with this project's two terms in this project's sense: "Completeness: All correct program states are accepted by the oracle, which raises an alarm only for faulty states, with no false alarms (no false positives). Soundness: All faulty program states are rejected by the oracle, so there are no missed faults (no false negatives)." | Software assertion oracles. The reference is a human judgement. False negatives by mutants; false positives by test generation; no model checking. |
| 5 | F. Cerisier, A. Carmagnat (AEDVICES), A. Basili, G. Curchod (Melexis), "Qualification of a Verification IP under Requirement Based Verification standards: An approach to the verification of the verification", DVCon Europe 2018. | FULL TEXT (passages); in full by the audit (K5, K6) | A UVM verification IP is the object under verification, against the protocol specification, without design mutants. Both directions are in the plan: "Ensure that no errors are reported under valid conditions" and "Ensure that errors are reported under invalid conditions". | The valid direction is set aside ("we could however claim that the use of the verification IP in the verification of a design validates its ability to generate the required stimulus"; "The protocol violation conditions, on their side, are really the key parts that are required to be properly qualified."), and the reported findings are escapes only: "Some assertions were missing"; "Some assertions were found to be not called in all the cases of the error they were checking." No false alarm is reported. Directed simulation, not formal search. Who wrote the VIP and its maturity are not stated in the paper. |

Also in this group, from the repository's own records: arXiv:2611.26588 (production UVM
scoreboards of the same IPs, documentation as specification, formal qualification of assertions
on mutants, escape direction only; the scoreboard is not a formal object) and "Beyond Mutation
Coverage" (both directions against a reference design for benchmark testbenches; abstract only).

**What CompMon defeats, and what differs.** CompMon is closer to C4 than revision 1 stated (K3).
It defeats any claim of the first two-direction formal verification of a production checker
against its specification, and any claim that independence of the reference from the checker is
a distinction, unless the claim is restricted to class-based UVM scoreboards. The differences
that the texts support are exactly these four:

| # | This project (C4 as built) | CompMon 2011 (and Scaria et al. 2018) |
|---|---|---|
| 1 | The checker is class-based UVM testbench code, a monitor and a scoreboard with a predictor. | A synthesizable SVA rule monitor ("a standalone SV module ... written in the synthesizable subset of SV with SV Assertions (SVA)"); no reference model or predictor. |
| 2 | The formal object is a hand-written port, validated against the unmodified classes by differential replay; every witness passes a replay gate. | The deployed code is given to the formal tool directly; no port, no fidelity step, none needed. |
| 3 | The false-alarm direction is one search, with the real design in the loop, over all traces of the bounded space for a rejection that the oracle classifies as legal. | The false-alarm direction is reachability of listed legal scenarios: "A cover point passes the Inspect test when a waveform exists that complies to the assumptions and the cover point as well"; the cover points are "examples of expected protocol behavior". A passing cover shows that some waveform of the kind is accepted, not that every legal waveform is. No design is in the loop. |
| 4 | The reference is one executable oracle written from the documentation alone, total over traces, with two verdict layers (C2). | The reference is two lists of hand-written properties extracted from the specification; ambiguities found are removed by changing the specification. |

**Verdict: PARTLY ANTICIPATED** (unchanged; the distance to row 1 is smaller than revision 1
stated). Settings, each supplying the combination minus some elements:

1. Hardware, formal, production checker, mutant-free, reference independent of the checker,
   escapes universal and false alarms by scenario reachability, for a synthesizable SVA monitor
   verified alone (row 1, 2011); with fault injection for the escape direction (row 2, 2018).
2. Formal, hand-written production test collateral against a formal specification, in
   conformance testing (row 3, 1995 and 2000).
3. Both directions with the terms soundness and completeness, in software testing (row 4, 2016).
4. UVM checker classes as the object, per requirement, planned in both directions and carried
   out in the escape direction, by simulation (row 5, 2018).

Not found in this search: the combination applied to a class-based UVM monitor and scoreboard of
an existing IP, against a total oracle derived from the documentation alone, by one bounded
search per direction. The audit's citation-forward search found no work that applies row 1's
method to a class-based scoreboard (audit, Section 7, row 1; Semantic Scholar, partial coverage
of DVCon).

**Scope of the verdict.** Rows 1 and 5: passages here, in full by the audit. Row 2: in full
here. Row 3: abstracts only; the full text of Jard et al. was not obtained. Row 4: passages. Not
searched: the ACM Digital Library; Google Scholar "cited by" on rows 1 and 2.

### 3.5 C5 (planned, not built): automatic extraction of a formal model from class-based checker source

| # | Work | Status | What it does that overlaps | What it does not do |
|---|---|---|---|---|
| 1 | A. Cimatti, A. Micheli, I. Narasamdya, M. Roveri, "Verifying SystemC: a Software Model Checking Approach", FMCAD 2010. Related titles from IEEE Xplore (TITLE only): Y. Gao, X. Li, "An effective model extraction method with state space compression for model checking SystemC TLM designs", 2013; H. Garavel et al., "Verification of an industrial SystemC/TLM model using LOTOS and CADP", MEMOCODE 2009. | FULL TEXT (abstract, introduction, and the limitation sentences re-read for revision 2); in part by the audit (K7) | Automatic translation of class-based, event-driven SystemC into the input of a model checker, including a model of the scheduler: "we approach formal verification of SystemC by reduction to software model checking". | SystemC, not SystemVerilog classes or UVM. The translation excludes what a UVM scoreboard is made of: "we do not yet support rich C++ features like standard template library (STL) data structures and respective constructs, and we do not yet support pointers, arrays, and dynamic creation of objects"; "at the moment we do not support dynamic creation of threads, channels, and module instances". Queues, object handles, dynamic transaction items and analysis FIFOs are outside it. The anticipation is weaker than revision 1 stated. |
| 2 | M. R. Kakoee, M. Riazati, S. Mohammadi, "Generating RTL Synthesizable Code from Behavioral Testbenches for Hardware-Accelerated Verification", Euromicro DSD 2008. Also: H. Huang et al., "A new event driven testbench synthesis engine for FPGA emulation", ASICON 2011; R. Henftling et al., "Re-use-centric architecture for a fully accelerated testbench environment", DAC 2003. | ABSTRACT (all three) | Automatic conversion of a non-synthesizable testbench into synthesizable RTL: "we propose a method to convert an existing non-synthesizable testbench to a synthesizable one". | Behavioural Verilog or VHDL testbenches of 2003 to 2011. The abstracts do not mention classes, dynamic objects or UVM. The target is emulation speed. |
| 3 | H. van der Schoot, A. Saha, A. Garg, K. Suresh (Mentor Graphics), "Off To The Races With Your Accelerated SystemVerilog Testbench", DVCon U.S. 2011. | FULL TEXT (passages) | States where the emulation line stops: "other non-synthesizable testbench components – the higher transaction-level components like generators, scoreboards, coverage collectors etc. – remain in software running inside the simulator." "Classes and other dynamic or unpacked data types in SystemVerilog are generally not synthesizable". | Evidence against anticipation by this line as of 2011. No later vendor documentation was read. |
| 4 | Chi and Chen, DVCon U.S. 2010; Kölbl et al., DAC 2001. | FULL TEXT (passages); ABSTRACT | Chi and Chen state the problem ("cannot be compiled into a formal model") and work around it by simulation. Kölbl et al. simulate "the complete set of RT-level Verilog constructs" symbolically. | Neither extracts a model from class-based code. |
| 5 | Normal Computing, CIRCT-based verification stack (`docs/LANDSCAPE.md`, C03). | Page (opening sections), as recorded there | One tool chain that claims "UVM runtime support" and "bounded model checking". | Whether the bounded model checker accepts class-based code was not read. This item is the most likely to anticipate C5 and is open. |

**Verdict: PARTLY ANTICIPATED** for SystemC (statically elaborated modules with scalar state) and
for behavioural, non-class testbenches; **NOT FOUND IN THIS SEARCH** for UVM and SystemVerilog
class-based checkers (confirmed by the audit). The IEEE Xplore metadata query combining UVM or
class-based testbench with formal model, transition system, model checker or SMT returned 0
records.

C5 is not built. No contribution claim about it is available.

**Scope of the verdict.** Row 1: abstract, introduction, limitations. Row 2: abstracts. Row 3:
passages. Not read: emulator vendor documentation after 2011; the CIRCT fork of row 5; class
support of open-source SystemVerilog front ends; language-model-based translation of UVM checkers
to assertions (one web query, no direct result).

### 3.6 C6 (designed, prototype exists, no recorded result): per-requirement soundness matrix

State of C6 in this repository on 2026-11-24 (K9; verified: `ls docs harness/formal_matrix`): a
design document exists (`docs/DESIGN_SOUNDNESS_MATRIX.md`, status "Not audited") and prototype
files exist (`harness/formal_matrix/pg_matrix.sv` and generator and runner scripts beside it). No
results document exists and nothing is audited. Revision 1 stated "Planned. Not built."; that
was wrong on the date of writing.

| # | Work | Status | What it does that overlaps | What it does not do |
|---|---|---|---|---|
| 1 | P. Basu, S. Das, P. Dasgupta, P. P. Chakrabarti, C. R. Mohan, L. Fix, "Formal Verification Coverage: Are the RTL-Properties Covering the Design's Architectural Intent?", DATE 2004, pp. 668 to 669 (two pages; K8); journal version "Design-Intent Coverage—A New Paradigm for Formal Property Verification", IEEE TCAD 25(10), 2006, pp. 1922 to 1934 (ABSTRACT). | FULL TEXT (page 1 here; both pages by the audit); ABSTRACT | For each higher-level requirement, a formal decision whether the lower-level checking collateral guarantees it, and a description of the gap: "(1) a method for checking whether the RTL-properties are covering the architectural-properties, that is, whether verifying the RTL-properties guarantee the correctness of the design's architectural intent, and (2) a method to identify the coverage holes in terms of the architectural-properties (or their sub-properties) that are not covered." | Both levels are formal temporal properties; neither is a scoreboard and the upper level is not prose. The result is implication between property sets, not a proof that a checker's error flag rises on every first violation. |
| 2 | Scaria, Sood, Seligman, DVCon U.S. 2018 (Section 3.4, row 2; K13). | FULL TEXT (in full) | A formal detection decision per injected fault, with the faults classified ("such as the ones on reset and clock paths, outputs, deep inside stuck at faults") so that missing properties are found by class: "at least one assertion in the suite should be failing ... for that particular fault. Otherwise, it's time to add a new property to the suite." | The rows are injected design faults, not documented requirements. Synthesizable assertion sets, not a scoreboard. |
| 3 | Cerisier et al., DVCon Europe 2018 (Section 3.4, row 5). | FULL TEXT (passages); in full by the audit | A requirement-indexed detection plan for a UVM checker: "each qualification test can be reported to a requirement of the protocol", with, per specification aspect, "the expected assertions to be fired under the invalid conditions and the related check (expected error)". It gives the reason mutants do not serve: "it is very difficult to map the result to a requirement-based approach". | Each cell is one or a few simulated tests, not a proof over all first violations and not a formal witness. |
| 4 | Completeness of property sets: S. Katz, O. Grumberg, D. Geist, CHARME 1999; A. Fedeli, F. Fummi, G. Pravadelli, IEEE Trans. Computers 2007; K. Claessen, FMCAD 2007; H. Busch (Infineon), DVCon U.S. 2013. | ABSTRACT; ABSTRACT; ABSTRACT; FULL TEXT (passages) | Completeness of a property set as a formally decided or fault-estimated question; Claessen's analysis is design-independent and finds outputs that the property list leaves unconstrained; Busch records in production which proven property detects which design mutation. | Measured against the implementation, a fault model or the property list itself, not against a list of documented requirements; not about simulation checkers. |
| 5 | Adler et al., DVCon U.S. 2011; MooresLab benchmark (Section 2.1). | FULL TEXT (passages); site text | CompMon: per implied property, "each failing assertion presents a completeness issue, and each failing cover point is a consistency issue". MooresLab: a gate criterion "A checker that can disagree with a wrong DUT", decided by model judgement. | CompMon reports per implied property, not per documented requirement with a detection proof. MooresLab proves nothing. |

**Verdict: PARTLY ANTICIPATED** (confirmed by the audit). Setting: formal property verification,
where coverage of a property set with respect to a higher-level specification is decided per
requirement by proof (row 1) and detection is decided formally per injected fault (row 2); and
safety-standard VIP qualification, where a requirement-indexed detection plan of a UVM checker
is carried out by directed simulation (row 3). Not found in this search: a matrix whose cell is,
for one documented requirement, either a bounded proof that a simulation checker flags every
first violation or a formal witness that it does not.

No contribution claim for C6 is available until a result exists and is audited.

**Scope of the verdict.** Row 1: page 1 here, both pages by the audit; TCAD abstract. Row 2: in
full. Row 3: passages. Row 4: three abstracts and passages. Works named beside this verdict and
confirmed at bibliographic and abstract level only (Section 4.2): Chockler, Kupferman and Vardi
(2001, 2003); Beer et al. (1997); Kupferman and Vardi (1999); Whalen et al. (2006), which
measures tests against requirements and not checkers; Schuler and Zeller (2011). The citation of
a completeness check attributed to J. Bormann, made in revision 1, is removed (K10).

### 3.7 Summary

| Id | Verdict (unchanged by the audit) | Strongest single prior work | Reading depth of that work |
|---|---|---|---|
| C1 | PARTLY ANTICIPATED (simulation scoreboards co-executed with formal-engine-generated stimulus on the real DUT, hidden from the engines) | Agarwal and Gupta, DVCon U.S. 2010 | Passages here; in full by the audit |
| C2 | PARTLY ANTICIPATED (conformance to non-deterministic specifications; inconclusive verdicts) | Barnett, Nachmanson, Schulte, MSR-TR-2001-56 | First page here; in part by the audit |
| C3 | PARTLY ANTICIPATED; the replay half alone is ANTICIPATED | Sanchez Villalobos et al., arXiv:2611.26588 | Full text (repository record) |
| C4 | PARTLY ANTICIPATED (formal two-direction verification of a production synthesizable SVA monitor) | Adler, Krstić, Seligman, Yang, "CompMon", DVCon U.S. 2011 | Passages here; in full by the audit |
| C5 | PARTLY ANTICIPATED for SystemC and behavioural testbenches; NOT FOUND IN THIS SEARCH for UVM classes | Cimatti et al., FMCAD 2010 | Abstract, introduction, limitations |
| C6 | PARTLY ANTICIPATED (design-intent coverage; fault-indexed and requirement-indexed qualification) | Basu et al., DATE 2004 | Page 1 here; both pages by the audit |

No candidate received the verdict ANTICIPATED as a whole, and none received NOT FOUND IN THIS
SEARCH as a whole.

## 4. Works a reviewer will expect to be cited that the paper draft does not cite

### 4.1 The list

The draft's bibliography (`paper/refs.bib`) has 16 entries. Its related-work section cites
nothing earlier than the Certitude paper of 2007, and nothing from conformance testing, runtime
verification or software-testing research.

| # | Work | Why a reviewer expects it | Status |
|---|---|---|---|
| 1 | Adler et al., "CompMon", DVCon U.S. 2011 | Formal verification of a production monitor against its specification, escapes universally and false alarms by scenario reachability. Nearest hardware precedent for C4. | FULL TEXT (passages); in full by the audit |
| 2 | Scaria, Sood, Seligman, DVCon U.S. 2018 | CompMon's successor for assertion-based VIPs: consistency by covers, completeness by fault injection under formal. | FULL TEXT (in full) |
| 3 | Agarwal and Gupta, DVCon U.S. 2010; Chi and Chen, DVCon U.S. 2010 | Simulation scoreboards and reference models co-executed with formal-engine stimulus on the real DUT; replay of formal traces through the scoreboard. | FULL TEXT (passages); in full by the audit |
| 4 | Cerisier et al., DVCon Europe 2018 | "Verification of the verification" for a UVM VIP, requirement-indexed; planned in both directions, findings in the escape direction. | FULL TEXT (passages); in full by the audit |
| 5 | Parizy and Iwashita, DVCon U.S. 2011 | False errors of a golden reference model under specification non-determinism. | FULL TEXT (passages) |
| 6 | Jard, Jéron, Morel, TestCom 2000; Naik and Sarikaya, PSTV 1995 | Verification of hand-written test suites against a formal specification. | ABSTRACT |
| 7 | Jahangirova, Clark, Harman, Tonella, ISSTA 2016; follow-ups by title only (audit, Section 7, row 8): "OASIs: oracle assessment and improvement tool" (ISSTA 2018), "An Empirical Validation of Oracle Improvement" (IEEE TSE) | Oracle assessment for false positives and false negatives, with soundness and completeness in this project's sense. | FULL TEXT (passages); TITLE |
| 8 | E. Barr, M. Harman, P. McMinn, M. Shahbaz, S. Yoo, "The Oracle Problem in Software Testing: A Survey", IEEE TSE 41(5), 2015, pp. 507 to 525 | The standard reference for the oracle problem. | CONFIRMED |
| 9 | A. Francalanza et al., "A Foundation for Runtime Monitoring", RV 2017; L. Aceto et al., "An Operational Guide to Monitorability", arXiv:1906.00766 | Definitions of monitor soundness and completeness (Section 4.3). | FULL TEXT (passages) |
| 10 | Bauer, Leucker, Schallhart, TOSEM 2011; ETSI ES 201 873-1; Barnett et al., MSR-TR-2001-56; J. Tretmans, "Model Based Testing with Labelled Transition Systems", LNCS, 2008, pp. 1 to 38; R. M. Hierons, "Verdict functions in testing with a fault domain or test hypotheses", ACM TOSEM 18(4), 2009 | Three-valued and inconclusive verdicts; conformance to a specification that admits several behaviours. Precedents for C2. | FULL TEXT (passages) for the first three; CONFIRMED for the last two |
| 11 | Basu et al., DATE 2004 and TCAD 2006; Katz, Grumberg, Geist, CHARME 1999; Fedeli et al., IEEE TC 2007; Claessen, FMCAD 2007; Busch, DVCon 2013 | Specification-grounded and mutation-based coverage of formal property sets. | Page 1 and ABSTRACT; ABSTRACT; ABSTRACT; ABSTRACT; passages |
| 12 | P. Lisherness, K.-T. Cheng, "Coverage discounting: A generalized approach for testbench qualification", HLDVT 2011; N. Bombieri et al., "Testbench Qualification of SystemC TLM Protocols through Mutation Analysis", IEEE TC 2014; D. Brownell, "Who's Watching the Watchmen?", DVCon | Testbench qualification beyond the single Certitude citation. | ABSTRACT; ABSTRACT; FULL TEXT (passages) |
| 13 | Kölbl, Kukula, Damiano, DAC 2001 | Symbolic analysis of design together with testbench and checkers, before Forbench. | ABSTRACT |
| 14 | Cimatti et al., FMCAD 2010; Kakoee et al., DSD 2008; van der Schoot et al., DVCon 2011 | Needed wherever C5 is mentioned as planned work. | As in Section 3.5 |
| 15 | A. Reid, "Who Guards the Guards? Formal Validation of the Arm v8-M Architecture Specification", OOPSLA 2017; Shimizu, Dill, Hu, FMCAD 2000 | Validation of the specification itself, including "How to avoid common-mode failures between the specifications". | FULL TEXT (abstract page); ABSTRACT |
| 16 | Memarian et al., PLDI 2016 | Formalising a prose standard whose readings differ. | FULL TEXT (passages) |
| 17 | Clarke et al., CAV 2000 | The replay gate is a check for spurious counterexamples. | CONFIRMED |
| 18 | M. Du et al., arXiv:2609.22220; Y. Zhu, R. Ranawat, arXiv:2610.28595 | Same-year audits of benchmark oracles, for the benchmark section. | FULL TEXT (abstract page) |

### 4.2 Status of the works named from recall in revision 1 (K10)

The audit checked each of the thirteen against Crossref and read an abstract where one was
available (audit, Section 5). **A work marked CONFIRMED is confirmed at bibliographic and
abstract level only. None was read in full, by this search or by the audit, and none may be
quoted** (`AGENTS.md`, L1). The bibliographic details below are the audit's.

| # | Work, with the record the audit found | Status | Note on use |
|---|---|---|---|
| 1 | E. Clarke, O. Grumberg, S. Jha, Y. Lu, H. Veith, "Counterexample-Guided Abstraction Refinement", CAV 2000, LNCS, pp. 154 to 169, doi 10.1007/10722167_15 | CONFIRMED | Abstract supports the use (spurious counterexamples). |
| 2 | E. Barr et al., "The Oracle Problem in Software Testing: A Survey", IEEE TSE 41(5), 2015, pp. 507 to 525, doi 10.1109/tse.2014.2372785 | CONFIRMED | Abstract supports the use. |
| 3 | K. Claessen, "A Coverage Analysis for Safety Property Lists", FMCAD 2007, pp. 139 to 145, doi 10.1109/famcad.2007.32 | CONFIRMED; abstract also read here (Section 3.2) | Bears on C6 and C2. |
| 4 | M. Whalen, A. Rajan, M. Heimdahl, S. Miller, "Coverage Metrics for Requirements-Based Testing", ISSTA 2006, pp. 25 to 36, doi 10.1145/1146238.1146242 | CONFIRMED, use corrected | It measures how well tests exercise requirements, not what a checker detects. A neighbour of "coverage indexed by requirement" only. |
| 5 | D. Schuler, A. Zeller, "Assessing Oracle Quality with Checked Coverage", ICST 2011, pp. 90 to 99, doi 10.1109/icst.2011.32 | CONFIRMED | Abstract supports the use. |
| 6 | R. M. Hierons, "Verdict functions in testing with a fault domain or test hypotheses", ACM TOSEM 18(4), 2009, doi 10.1145/1538942.1538944 | CONFIRMED | Relevant to C2. |
| 7 | C. Eisner, D. Fisman, J. Havlicek, Y. Lustig, A. McIsaac, D. Van Campenhout, "Reasoning with Temporal Logic on Truncated Paths", CAV 2003, LNCS, pp. 27 to 39, doi 10.1007/978-3-540-45069-6_3 | CONFIRMED | The weak and strong views are not in the abstract; not to be attributed until the body is read. |
| 8 | R. Niedermayr, E. Juergens, S. Wagner, "Will my tests tell me if I break this code?", International Workshop on Continuous Software Evolution and Delivery, 2016, pp. 23 to 29, doi 10.1145/2896941.2896944 | CONFIRMED | Pseudo-tested methods. |
| 9 | J. Tretmans, "Model Based Testing with Labelled Transition Systems", LNCS, 2008, pp. 1 to 38, doi 10.1007/978-3-540-78917-8_1 (earlier: "Test generation with inputs, outputs, and quiescence", TACAS 1996, pp. 127 to 146) | COMPLETED (title and venue supplied) | That an ioco specification may admit several outputs is not in the abstract. |
| 10 | H. Chockler, O. Kupferman, M. Vardi, "Coverage Metrics for Temporal Logic Model Checking", TACAS 2001, LNCS, pp. 528 to 542, doi 10.1007/3-540-45319-9_36; "Coverage Metrics for Formal Verification", CHARME 2003, LNCS, pp. 111 to 125, doi 10.1007/978-3-540-39724-3_11 | COMPLETED | Abstract (2001) supports the use. |
| 11 | I. Beer, S. Ben-David, C. Eisner, Y. Rodeh, "Efficient detection of vacuity in ACTL formulas", CAV 1997, LNCS, pp. 279 to 290, doi 10.1007/3-540-63166-6_28; O. Kupferman, M. Vardi, "Vacuity Detection in Temporal Model Checking", CHARME 1999, LNCS, pp. 82 to 98, doi 10.1007/3-540-48153-2_8 | COMPLETED | Kupferman and Vardi: abstract not read. |
| 12 | Modal transition systems. Candidate origin: K. Larsen, B. Thomsen, "A modal process logic", LICS 1988, pp. 203 to 210, doi 10.1109/lics.1988.5119 | COMPLETED (a work supplied) | The abstract does not use the term; not established. Do not cite until read. |
| 13 | A completeness check for property sets attributed in revision 1 to J. Bormann, with a patent number | **REMOVED.** No bibliographic record was found by the audit. | Not to appear in any project document. |

Totals: 8 confirmed, 4 completed, 1 removed.

### 4.3 Terminology: "sound" and "complete" (audit, Section 6)

The two words are used in four ways in the works this project must cite.

| Community and source (how read) | A checker that rejects a legal trace (false alarm) | A checker that accepts an illegal trace (escape) |
|---|---|---|
| This project (`docs/GLOSSARY.md`, entries "Incomplete checker", "Unsound checker"; `AGENTS.md`, Section 1) | incomplete | unsound |
| Software test oracles: Jahangirova et al. 2016, p. 1 (read here) | incomplete (false positive) | unsound (false negative) |
| Runtime verification: Francalanza et al. 2017, p. 3 (read here); Aceto et al., arXiv:1906.00766, Definitions 3 and 4 (definitions located here on 2026-11-24; read by the audit) | unsound | not violation-complete |
| Hardware compliance monitors: CompMon 2011 (read here); Scaria et al. 2018 (read here) | "inconsistency bug"; a failure of "Consistency" (over-constraint) | "incompleteness bug"; a failure of "Completeness" |
| Cerisier et al. 2018, p. 2 (read here) | the valid-behaviour analysis eliminates "false negative checkers" | the violation analysis eliminates "false positive checkers" |

Definitions, verbatim. Francalanza et al.: "detection soundness, whereby any rejections (resp.
acceptances) flagged by the monitor imply that the system indeed violates (resp. satisfies) the
property being monitored. Other settings may also stipulate detection completeness, by which all
property violations (resp. satisfactions) are flagged accordingly by the monitor". Aceto et al.,
Definition 4, in part: a monitor is "violation-complete for P if" every trace outside P is
rejected (the formula is paraphrased; its symbols do not survive text extraction). CompMon: "Any
yellow-but-not-green behavior (bug) indicates an incompleteness bug, and any green-but-not-yellow
behavior (ladybug) indicates an inconsistency bug."

Consequences. The word "incomplete" names opposite defects in this project and in CompMon. A
reader from runtime verification reads the project's "unsound checker" as a checker that raises
false alarms. Not verified: the usage of conformance-testing theory ("sound" and "exhaustive"
test suites).

Recommendation to the lead (the audit's, Section 6.3, adopted here):

1. Use the direction-explicit terms as the primary vocabulary: *scoreboard escape* and *false
   alarm*, both already in `docs/GLOSSARY.md`.
2. **Define "unsound" and "incomplete" at first use** in the paper and name the convention: the
   sense of test-oracle assessment (Jahangirova et al., 2016).
3. Add, where the two-query table stands in `paper/main.tex`, one sentence stating the
   runtime-verification usage and CompMon's naming; add the same note to the two glossary
   entries and to the query table of `AGENTS.md`, Section 1.

## 5. What remains unsearched, and how to close it

**The novelty rule remains in force.** "Beyond Mutation Coverage" is still not read in full.
OpenReview returned a challenge to this search and to the audit; DBLP, the ACM Digital Library
and Google Scholar were blocked for both (audit, Section 7, rows 5 to 7). The condition of
`AGENTS.md`, Section 3.1, rule 7, and of `README.md`, Section 8.3, is therefore not met, and no
statement that this project is the first of its kind may be written.

| # | Open item | State after the audit | How to close it |
|---|---|---|---|
| 1 | Citation-forward search on the key works. | Done in part by the audit through Semantic Scholar (K14): CompMon, 4 citing works, one relevant (Scaria et al., now Section 3.4, row 2); Agarwal and Gupta, 1, not relevant; Chi and Chen, 0; Cerisier et al., 0; arXiv:2611.26588, 0; Jahangirova et al., 74, titles only, none on hardware testbench checkers by title; Jard et al., 18, titles only. Semantic Scholar's coverage of DVCon papers is partial. | Google Scholar "cited by" in a browser on CompMon, Agarwal and Gupta, and Scaria et al.; repeat for arXiv:2611.26588 monthly. |
| 2 | "Beyond Mutation Coverage", full text (Section 2.3). | Not obtained, twice. | OpenReview forum `Hbh2iIrUj6` in a browser. Until then the rule above stands. |
| 3 | ACM Digital Library; Google Scholar; DBLP. | Not searched (HTTP 403; redirect; bot check), by this search and by the audit. | Browser session with library access. |
| 4 | Full texts not obtained: Jard, Jéron, Morel (doi 10.1007/978-0-387-35516-0_1); Naik and Sarikaya (doi 10.1007/978-0-387-34867-4_7); Basu et al., TCAD (doi 10.1109/TCAD.2005.859490); Katz et al. (doi 10.1007/3-540-48153-2_21); Claessen (doi 10.1109/famcad.2007.32); Kölbl et al. (doi 10.1145/378239.378278); Kakoee et al. (doi 10.1109/DSD.2008.128); Huang et al. (doi 10.1109/ASICON.2011.6157199); Henftling et al. (doi 10.1145/775832.775929); Fedeli et al. (doi 10.1109/TC.2007.1012). | Abstracts only. | Institutional access. |
| 5 | The twelve works of Section 4.2 that remain (8 confirmed, 4 completed). | Bibliographic and abstract level only. | Read each before it is characterised or quoted in the paper. |
| 6 | Works found by the audit and not read: "Test suite consistency verification" (IEEE East-West Design and Test, 2008); the oracle-assessment follow-ups of Section 4.1, row 7; DVCon papers on formal data-path scoreboards as verification components (the scoreboard as tool, not as object). | Titles only. | Read; state how a formal port of a UVM scoreboard differs from a "formal scoreboard" product (the port reproduces an existing class-based checker, defects included; `AGENTS.md`, Section 3.2). |
| 7 | Kumar audit, primary report (Section 2.2). | Not obtainable. | Ask the author. |
| 8 | MooresLab rubric and its publication state (Section 2.1). | Not determined. | Load the methodology page in a browser. |
| 9 | arXiv topical queries (Section 1.6, item 7). | One query without result; exact word forms only. | Re-run with variants. |
| 10 | Proceedings not browsed: FMCAD, HVC, MEMOCODE, FDL, CAV, DVCon Europe and India 2026, DAC 2026, ICCAD 2026; Verification Horizons. | Open. | Browse tables of contents 2018 to 2026. |
| 11 | Emulator and hybrid-formal vendor documentation; the CIRCT fork of `docs/LANDSCAPE.md`, C03; class support of open-source SystemVerilog front ends. | Open. Likely location of prior art for C5. | Read the tool documentation; test the CIRCT bounded model checker on a class-based monitor. |
| 12 | Patents. | No database searched; the patent documents fetched in revision 1 were page images without text and none is cited. | Google Patents full-text search for checker completeness and checker quality. |
| 13 | Dissertations. | One web query. | ProQuest, DART-Europe, university repositories. |
| 14 | Works the audit did not examine: Memarian et al., ETSI ES 201 873-1, Bauer et al., Parizy and Iwashita, van der Schoot et al., Busch, the Accordant page, the MooresLab site text. | This search's characterisations of them stand unexamined. | A second audit pass, or reading by the paper agent before citation. |

## 6. Wording for the contribution statement that the evidence supports

This section replaces Section 6 of revision 1 with the sentences of the audit (audit, Sections 9.1
and 9.2). Every sentence remains subject to `AGENTS.md`, Section 3.1 (scenario scope, the E02
qualification, replay in a reduced environment).

### 6.1 What the evidence supports, and against which prior work

| Element that may be stated | Distinguished from |
|---|---|
| The artifact under verification is a class-based UVM monitor and scoreboard, with a predictor, of an existing open-source IP. | CompMon 2011 and Scaria et al. 2018: synthesizable SVA rule monitors and assertion sets. |
| The reference is a total oracle written from the documentation alone: one executable model that classifies every trace, with a violation only outside every admitted reading and silence on a separate output. | CompMon: two lists of implied assertions and cover points. Barnett et al. 2001: the same verdict rule for a deliberately non-deterministic formal specification of a software component. |
| One bounded search per direction over the trace space. | CompMon and Scaria et al.: universal per implied property or per fault for escapes; reachability of listed legal scenarios for false alarms. |
| The checker is inside the formal model and its rejection is the search target; for the false-alarm query the unmodified RTL drives it. | Agarwal and Gupta 2010; Chi and Chen 2010: the testbench is hidden from the formal engines and runs in the simulator; the engines target the design. Jahangirova et al. 2016: the same search in software, by a test generator with a human judgement. |
| The formal checker is a hand-written port validated against the unmodified classes by differential replay. | CompMon: the deployed code is verified directly. arXiv:2611.26588: no formal model of the checker. |

### 6.2 Supported sentences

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

   Citations of TTCN-3, Bauer et al. and ioco beside this sentence were not examined by the
   audit and keep the reading statuses of Sections 3.2 and 4.2.

4. Fidelity chain (C3).

   > Because the checker model is a hand-written port, a formal witness is a candidate until the
   > unmodified UVM classes return the same verdict on the same trace, and the port is validated
   > against those classes by differential replay. Replay of formal traces through the real
   > monitors and scoreboard is established practice [Agarwal and Gupta, 2010; Verify the
   > Verifier, 2026] and is not claimed.

5. Terminology, at the first use of the two terms.

   > We call a checker unsound if it accepts a trace that violates the specification and
   > incomplete if it rejects a trace that the specification permits, following the usage of
   > test-oracle assessment [Jahangirova et al., 2016]. Runtime verification uses the terms
   > differently: there a false alarm is a soundness failure and a missed violation a failure
   > of violation-completeness [Francalanza et al., 2017]; CompMon calls the missed violation
   > an incompleteness bug and the false alarm an inconsistency bug.

### 6.3 Unsupported sentences

| # | Sentence or form | Reason |
|---|---|---|
| 1 | Any use of "first", "novel", "to our knowledge the first". | `AGENTS.md`, Section 3.1, rule 7: "Beyond Mutation Coverage" is not read in full; the ACM Digital Library, Google Scholar and DBLP are not searched. |
| 2 | "Formal verification of a production testbench checker against its specification has not been done." | Defeated by CompMon (2011). |
| 3 | The two-direction question posed formally for a checker as a point of priority, in any wording that does not restrict the checker to class-based UVM scoreboards. | Defeated by CompMon. |
| 4 | Oracle independence as a distinction ("the oracle is independent of the checker, unlike prior work"). | CompMon states that its check set is "an independent set from the set of compliance rules implemented in CompMon"; Cerisier et al. state that "a specification analysis should be performed from a different person than the VIP developers". |
| 5 | Replay as a distinction ("replay on the real classes distinguishes this work"). | Anticipated: arXiv:2611.26588 replays in the full bench; Agarwal and Gupta replay formal traces through monitors and scoreboard. |
| 6 | "Prior work ran scoreboards under formal engines but could not reach checker rejections", as a fact about the tool. | The papers say only that the testbench code was hidden from the engines. |
| 7 | "Agarwal and Gupta found a false alarm" or "found a design bug with the scoreboard". | The paper reports one unclassified mismatch. |
| 8 | "Cerisier et al. qualify a UVM VIP in both directions." | Planned in both; findings in the escape direction only. |
| 9 | Any contribution claim for C5. | Not built. |
| 10 | Any contribution claim for C6, including "a per-requirement soundness matrix is presented". | A design and prototype files exist; no result is recorded; nothing is audited. |
| 11 | Any sentence citing the removed item of Section 4.2, row 13. | No bibliographic record. |
| 12 | Any quotation from a work marked CONFIRMED or COMPLETED in Section 4.2. | Bibliographic and abstract level only. |
| 13 | "No one has formalised UVM." | Remains "not found in this search"; vendor tools, the ACM Digital Library and the CIRCT-based stack are unexamined. |

### 6.4 Recommendations to the lead

No file other than this one was edited in revision 2.

| Document | Location | Recommendation |
|---|---|---|
| `paper/main.tex` | Introduction, sentence beginning "Measuring a checker's errors in both directions is not new" | Cite, in order: CompMon (2011), Jahangirova et al. (2016), Cerisier et al. (2018, findings in the escape direction only), Scaria et al. (2018), then the 2026 poster. |
| `paper/main.tex` | Related work, sentence "no formal model of a production UVM scoreboard or monitor used as the object of model checking was found" | Restrict to class-based UVM code; add that a synthesizable production monitor was the object of model checking in CompMon. |
| `paper/main.tex` | Introduction, two-query table | Add the terminology sentence of Section 6.2, item 5. |
| `docs/GLOSSARY.md`; `AGENTS.md`, Section 1 | Entries "Unsound checker", "Incomplete checker"; query table | Add the note of Section 4.3. |
| `docs/LANDSCAPE.md` | Entries A20, A19, B03; Section 5, gaps G1, G2, G6 | At the next refresh: promote A20; record the attempts for A19 and B03; qualify G1 (CompMon), G2 (2010 hybrid-formal papers; Parizy and Iwashita) and G6 (arXiv:2611.26588; Agarwal and Gupta). Add the sources of Section 3. |
| `docs/DESIGN_SOUNDNESS_MATRIX.md` | Header | It names a results document that does not exist on 2026-11-24 (audit, Section 9.3). |
| `README.md` | Section 8.3 | A20 is read; B03 is still unread after two sets of attempts; the novelty rule stays in force. |

## 7. Corrections (revision 2, 2026-11-24)

Source: `docs/AUDIT_NOVELTY_SEARCH.md`, Section 8.2 (verdict on revision 1: accurate with listed
corrections; the six verdicts stand). The corrections were made in place; the earlier wording is
recorded here and not silently removed (`AGENTS.md`, Section 3.4, rule 4). For revision 2 the
search agent re-fetched CompMon, Agarwal and Gupta, Chi and Chen, Cimatti et al., Cerisier et
al., Jahangirova et al., Aceto et al. and Basu et al., and matched by program 27 passages that the
audit quotes from them (all found), so that every passage newly quoted in this revision was read
by the search agent in the source; it read Scaria et al. in full. The
scratch copies were removed.

| # | Audit's vocabulary | What revision 1 said | What was done |
|---|---|---|---|
| K1 | OVERSTATED | Section 3.1, verdict: a rejection of the real design by the testbench's checker "is reachable by the engine". | Withdrawn. Section 3.1, rows 1 and 2 and the verdict now state that the testbench is hidden from the formal engines and runs in the simulator on engine-generated stimulus, with the two papers' own sentences; the setting of the partial anticipation is narrowed accordingly; the sentence the 2010 papers defeat is stated. |
| K2 | UNVERIFIED, now VERIFIED with an addition | "No false alarm of the scoreboard is reported in the passages read." | Restated for the whole paper on the audit's full reading: design verification of a DMA; one unclassified mismatch with the reference model, quoted; no false alarm. |
| K3 | OVERSTATED | Section 3.4, row 1: CompMon's reference is "not an independently derived oracle of the whole specification". | Withdrawn. Row 1 now quotes the authors' statement of independence. A paragraph and a four-row table state what CompMon defeats and exactly what differs. C4 is stated to be closer to CompMon than revision 1 said. |
| K4 | OVERSTATED | "in both directions" of CompMon, unqualified (Sections 3.4, 4, 6.1). | Qualified everywhere: escapes universally per implied property; false alarms by reachability of listed legal scenarios, with the quotations. |
| K5 | OVERSTATED | Cerisier et al. "in both directions" (Sections 3.4, 3.6, 4). | Corrected: both directions planned; the valid direction set aside; findings in the escape direction only. |
| K6 | WRONG (detail); UNVERIFIED | Section 3.3, row 4: "Runs the real UVM checker classes on prepared traces"; Section 3.4: "The VIP is the authors' own, under development". | Corrected: live simulation against an error-injecting behavioural model; the catcher demotes expected errors. The statement on authorship and maturity is removed and replaced by "not stated in the paper". |
| K7 | OK, incomplete | Section 3.5, row 1, without the limits of the SystemC translation. | Added, with the two limitation sentences; the anticipation of C5 is stated as weaker. |
| K8 | OK, incomplete | "First page" of Basu et al., DATE 2004. | Stated: the paper has two pages (668 to 669); page 1 read here, both by the audit. |
| K9 | WRONG as of 2026-11-24 | C6 "Planned. Not built." (Sections 1.1, 3.6, 6.2). | Corrected in Sections 1.1, 3.6 and 6.3: designed, prototype files exist, no recorded result, not audited. C5 remains "planned, not built". No results document is cited. |
| K10 | UNVERIFIED, resolved per item | Thirteen works marked RECALLED. | Section 4.2: 8 marked CONFIRMED, with the statement that confirmation is at bibliographic and abstract level only; 4 completed with title and venue; 1 removed (the completeness check attributed to J. Bormann, with the patent number that accompanied it, deleted from Sections 1.6, 3.6 and 5). The unsourced analogy to certain answers over incomplete databases is withdrawn (Section 3.2). |
| K11 | Omission | Jahangirova et al. absent from the C1 table. | Added as Section 3.1, row 3. |
| K12 | Omission | Claessen (FMCAD 2007) and CompMon's treatment of ambiguity absent from C2. | Added: CompMon in Section 3.2, row 5; Claessen in a paragraph below the table, at abstract level (IEEE Xplore abstract read for this revision), with the note that the full text is to be read before use. |
| K13 | Omission | Scaria, Sood and Seligman (DVCon U.S. 2018) absent. | Read in full from the DVCon proceedings for this revision, not taken from the audit. Added as Section 3.4, row 2; Section 3.6, row 2; Section 4.1, row 2; and the terminology table. |
| K14 | Superseded in part | Sections 1.6 and 5: no citation-forward search was possible. | Sections 1.6 and 5, item 1, now record the audit's Semantic Scholar results and their partial coverage. |

Further changes of revision 2, requested with the corrections: the terminology note is expanded
into Section 4.3 with definitions and sources; Section 6 is replaced by the audit's supported and
unsupported sentences; Section 5 states that the no-novelty-claim rule remains in force.
