# Questions for counsel: consolidated and prioritised

Date: 2026-11-24. Prepared by: agent (subagent of the lead). Not audited.

**This document is not legal advice. It is a list of questions and of the facts behind each. It
answers none of them. It contains no opinion on patentability, validity, infringement,
inventorship, ownership or the effect of any disclosure.**

## Contents

1. Sources and conventions
2. Facts counsel needs before the first question
3. Priority 1: disclosure dates and further publication
4. Priority 2: inventorship, ownership, confidentiality
5. Priority 3: evidence, including the owner's question on scale
6. Priority 4: subject matter and form of protection
7. Priority 5: specific documents the search flagged
8. Priority 6: open-source material and licences
9. Priority 7: adequacy of the searches
10. Cross-reference to Section 5 of the patent search record

## 1. Sources and conventions

1. This list merges the 23 questions of `docs/PATENT_SEARCH.md` (revision 2), Section 5, with
   the questions that arise from `docs/patent/INVENTION_DISCLOSURE.md`,
   `docs/patent/DISCLOSURE_TIMELINE.md` and `docs/patent/EVIDENCE_INDEX.md`. Section 10 maps
   every one of the 23 to a question here. "PS n" denotes question n of that section.
2. The concept numbers 1 to 9 are those of the invention disclosure, Section 5.
3. Each question is followed by the facts of the record that bear on it. The facts carry the
   evidence labels of `AGENTS.md`, Section 3.1, through the documents cited.
4. The order is the order in which the facts raise the questions for the owner's scheduling. It
   is not an assessment of legal weight.
5. Where a sentence reports the owner's belief, it is marked as the owner's.

## 2. Facts counsel needs before the first question

| # | Fact | Where recorded |
|---|---|---|
| 1 | Public acts for the project: a gist at 2026-11-24T03:23:33Z, an issue at 03:23:51Z, a comment at 04:42:27Z; in US Eastern time 2026-11-23 22:23:33, 22:23:51, 23:42:27. Account `elcruzo`; named person Ayomide Caleb Adekoya. | Disclosure timeline, Sections 2 to 5 |
| 2 | The company site `https://tapeoutlabs.com` publicly serves general statements that touch Concepts 7 and 8; the text is in the site's repository since 2026-09-28; the first serving date is not established. | Disclosure timeline, Section 6 |
| 3 | The repository `elcruzo/uvm-escape` is private (verified 2026-11-24T12:21Z). Its `LICENSE` is Apache License 2.0. | Disclosure timeline, Section 7 |
| 4 | What the public texts contain per concept: parts of 1 and 4; a mention each for 2 and 3; observations and a statement of aim for 7; one sentence on AI assistance for 9; nothing for 5, 6 and 8. | Disclosure timeline, Section 9 |
| 5 | A third-party paper on the same four blocks, arXiv:2611.26588v1, was submitted on 2026-11-19 18:45:54 UTC. | `docs/PRIOR_ART_VERIFIED.md`, row C2 |
| 6 | The first commit of the repository is `751fe1b`, 2026-11-23 18:20:46 -0500. All implementation dates lie between that instant and 2026-11-24. No record of conception dates exists. | Evidence index, Section 8; invention disclosure, Section 1 |
| 7 | The implementation and the audits were carried out by AI agents directing tools under the owner's direction. The issue states AI assistance. The owner's instructions to the agents are not versioned. | Invention disclosure, Section 3 |
| 8 | Drafts intended for publication exist and are not public: a 45-page paper; two company-site pages. Both describe Concepts 1 to 4, 8 and 9. | Disclosure timeline, Sections 7 and 10 |
| 9 | Two searches exist, each with an independent audit. The patent search covers United States full text and 22 worldwide queries; no non-US database was reached; legal status was obtained for no document. Concepts 7 and 9 were not searched. | `docs/PATENT_SEARCH.md`, header; invention disclosure, Sections 12.7 and 14.7 |
| 10 | Every finding about a checker is from a reduced replay environment on an open-source simulator; none is reproduced in the full OpenTitan bench. | Invention disclosure, Section 15, item 6 |

## 3. Priority 1: disclosure dates and further publication

**Q1. Which date does each office of interest assign to the public acts, and what follows for
the filing calendar in each jurisdiction of interest?** (PS 1, PS 2)

1. The three GitHub instants fall on 2026-11-23 in US Eastern time, the zone of the publisher,
   and on 2026-11-24 in UTC.
2. The earliest public disclosure of the project recorded in the repository is the gist of
   2026-11-24T03:23:33Z. Whether an earlier one exists is not established
   (`docs/PATENT_SEARCH.md`, Section 2.3, item 4).
3. Requested from counsel: the grace-period position, if any, for the United States, the
   European Patent Office and each further jurisdiction the owner names; its length, conditions
   and procedural steps; and the last filing date counsel regards as available in each.
4. Not stated here: any rule. No statute, treaty or guideline was read by any agent
   (`docs/PATENT_SEARCH.md`, Section 2.4).

**Q2. Does the position differ per concept, given that the public texts contain different
amounts of each?** (PS 2, PS 3)

| Concept | Public content (summary) |
|---|---|
| 1 | Two sentences; one 22-cycle counterexample with its configuration and timing; the result. Not the machine, the queries, the tools or the port. |
| 2 | One sentence that a documentation-derived reference model exists. |
| 3 | One table row on behaviour "that the documentation leaves unspecified". |
| 4 | The replay and the complete reduced environment for one block and version, with commands; one formal counterexample replayed. Not the differential validation of the port, not the gate rule. |
| 5, 6 | Nothing. |
| 7 | Compared-item counts and one zero-comparison configuration in the issue; one start-up observation in the comment; a statement of aim on the company site. No procedure. |
| 8 | Nothing about this benchmark. General statements about an evaluation programme on the company site. |
| 9 | One sentence on AI assistance. |

Requested from counsel: for each concept, what the published content means in the jurisdictions
without a grace period; in particular for the single sentence on Concept 1 with a published
counterexample but without method, tools or model, and for the published replay environment
with respect to Concept 4.

**Q3. Does the company site's text bear on Concept 7 or 8, and from which date?** (new)

1. The FAQ sentence naming "scoreboards that compared nothing" and "assertions someone disabled
   while debugging", and the sentence naming "Implicit nets from a mistyped port name", are
   served publicly (verified 2026-11-24T12:33Z). They are in the site's repository since commit
   `16f75b9` of 2026-09-28. The date of first serving is not established.
2. The site states an aim and no procedure.
3. Requested from the owner before the meeting: the deployment history of the site.

**Q4. Should further public communication be held until a filing decision is made?** (PS 4)

Planned or possible acts and their content are listed in the disclosure timeline, Section 10:

| Act | Concepts it would make public |
|---|---|
| A. Deployment of the drafted company-site pages (benchmark page; technical report) | 1, 2, 3, 4, 8, 9; results E01 to E06 |
| B. arXiv preprint of the paper draft | 1, 2, 3, 4, 8, 9; results E01 to E06 |
| C. Open-sourcing the repository | All nine as far as committed; also the search records, the product analysis and this folder if committed |
| D. Further upstream reports | Results; method as far as the text describes it; findings of Concept 7 if the SPI Host checks are reported |
| E. Benchmark release | 8; with it the replay engine and the oracle source |

The follow-up comment of 2026-11-24T04:42Z has already been posted. `docs/PRODUCT_OPTIONS.md`
(Section 5.1, items 3 and 8; unaudited) places the conversation with counsel before any further
publication.

**Q5. Is a provisional or other first filing before further publication advisable, and what
must it contain to support each concept?** (PS 5)

1. Concepts with nothing public: 5 and 6. Concepts with a mention only: 2 and 3. Concepts
   public in part: 1, 4, 7. Concept 8: nothing about the benchmark itself. Concept 9: one
   sentence.
2. Material available for a description: the invention disclosure (technical description, block
   diagram and step list per concept); the source files and commits of the evidence index; the
   results documents and audits.
3. State of implementation that a description would rest on: Concepts 1 to 4 implemented and
   audited on at least two blocks; Concept 7 implemented, its main findings unaudited; Concept 8
   designed with a grader that failed its first audit and has an unaudited revision; Concept 9
   in use; Concept 5 with three unaudited stages and no SOUND cell; Concept 6 with an executable
   model only and no formal model.
4. Requested from counsel: whether Concepts 5 and 6, at that state, are to be included, held
   back or described as planned.

**Q6. How does the third-party paper arXiv:2611.26588v1 (2026-11-19) bear on Concepts 2, 4 and
5, and does a grace period have any effect on a third party's publication?** (PS 6)

1. Content as verified (`docs/PRIOR_ART_VERIFIED.md`): inserted design bugs; a language model
   cross-checks passing regression traces against the documentation; a commercial formal tool
   qualifies assertions; each formal counterexample is replayed as a directed test in the native
   bench; escape direction only.
2. The novelty search's finding for the replay half of Concept 4: ANTICIPATED by this paper and
   by a 2010 paper (`docs/AUDIT_NOVELTY_SEARCH.md`, Section 8.3, row C3). That is the search
   record's literature verdict, reported as such.
3. The project's own experiments reproduce three of the paper's stated PWM blind spots and
   report further mechanisms (`docs/AUDIT_E05.md`, Section 7, item 1).

## 4. Priority 2: inventorship, ownership, confidentiality

**Q7. Who is to be named as inventor where AI systems performed the implementation work under a
person's direction?** (PS 7)

1. Facts: invention disclosure, Section 3. The repository attributes work to agent roles; the
   owner directed the lead; the issue states "this analysis was carried out with AI assistance
   (Claude)"; the paper draft states "Every component of this work, every experiment and every
   audit was produced by an AI agent" (`paper/main.tex`, subsection "Audits, and what
   "independent" means here").
2. No file records who conceived each concept.
3. No opinion is given here.

**Q8. Which records of the owner's own contribution should be assembled and preserved, and in
what form?** (PS 7)

1. Existing records: the git history (72 commits at `b57fa12`, all by the identity `elcruzo`);
   `MEMORY.md` (decisions with reasons); the session reports; the briefs embedded in documents
   ("as given in the task brief").
2. Not in the repository: the owner's instructions to the agents; any notes that predate the
   first commit; the origin memo that the patent search mentions and did not find
   (`docs/PATENT_SEARCH.md`, Section 1.4, item 2).
3. Requested from the owner before the meeting: session transcripts or prompts, dated notes,
   the origin memo.

**Q9. Who owns the work and who would be the applicant: the owner as a person, or Tapeout
Labs?** (PS 8)

1. `NOTICE`: "Copyright 2026 Ayomide Caleb Adekoya (Tapeout Labs)". The benchmark is "by Tapeout
   Labs". The legal form of Tapeout Labs and its relation to the owner are not recorded.
2. No employer, university or funder is named in any file read. Whether one has a claim is not
   established.
3. The company site names further persons (a CTO is mentioned in `docs/PRODUCT_OPTIONS.md`,
   Section 6, item 3). Whether any other person contributed to these concepts is not recorded.

**Q10. Does the use of a hosted AI service affect the confidentiality of the undisclosed
material?** (PS 9)

The service's terms were not read by any agent. Requested from the owner: the applicable terms
and account type.

**Q11. How should this folder and the search records be handled?** (new)

`docs/patent/`, `docs/PATENT_SEARCH.md`, `docs/NOVELTY_SEARCH.md` and their audits are in the
private repository or its working tree. Act C would publish whatever is committed. Requested
from counsel: whether these documents should stay out of the repository's history.

## 5. Priority 3: evidence, including the owner's question on scale

**Q12 (the owner's question). The owner believes that evidence at larger scale is needed before
filing. Is that so, and if so, what scale and what kind of evidence?**

Scale evidence that exists on 2026-11-24 (facts):

| Dimension | What exists | Source |
|---|---|---|
| Designs | Four OpenTitan blocks (PWM, PATTGEN, SPI Host, CSRNG), each at two pinned commits. All are block-level peripherals of one open-source project. | `AGENTS.md`, Section 1; `artifacts/` |
| Checker size | Original checker sources of 834 (PWM), 478 (PATTGEN), 1260 (SPI Host) and 1034 (CSRNG) lines. | `docs/EXTRACTION_STUDY.md`, Section 1.2 |
| Standing of the results | PWM and PATTGEN: both directions, audited, revised (E04, E05, E06). CSRNG: audited and revised on 2026-11-24, no RTL in any formal machine (E08). SPI Host: draft, unaudited (E07). | Evidence index, Sections 4 and 5 |
| Formal bounds | PWM: `CLK_DIV <= 1`, `DC_RESN <= 1`, depths 40 to 69. PATTGEN: `PREDIV <= 3`, `LEN <= 3`, `REPS <= 1`, depths 47 to 63. SPI Host: one stage pair at depth 94. Matrix: depth 36. Each is a corner of the range the regression uses. | `docs/RESULTS_E04.md`, Section 7; `docs/RESULTS_E06.md`, Section 3.2.3; `docs/RESULTS_E07.md`, Section 3.2.2; `results/e09/tables.md` |
| Solver time | 3 min 55 s (E03); up to 2870 s per PWM stage (E04); 353 to 591 s (E06 widened stages); 800 to 900 s per SPI Host universal run; 1210 to 1998 s per matrix stage. | the same documents |
| Replay volume | 990 runs (E02); 3500 fresh traces (E04); audits: 6672 sweep runs and 2832 cross-checks (E04), 154 re-executed witnesses (E06); 1720 SPI Host recordings (E07 draft). | results documents and audits |
| Stored data | 1932 tracked files under `results/` at `b57fa12`. | `git ls-files results \| wc -l` |
| RTL mutants | Mutant directories: 19 (PWM), 24 (PATTGEN), 27 (SPI Host), 19 (CSRNG). | `ls rtl_harness/*/mutants`, `ls rtl_harness/mutants` |
| Elapsed time | From the first commit (2026-11-23 18:20:46 -0500) to commit `b57fa12` (2026-11-24 07:38:09 -0500): 13 hours 17 minutes. | `git log` |
| Cost | No token, dollar or lead-hour figure is recorded. | `docs/PRODUCT_OPTIONS.md`, Section 2.4 (unaudited) |

Scale evidence that does not exist (facts):

1. No reproduction in the full OpenTitan dvsim bench; no run on a commercial simulator.
2. No design outside OpenTitan; no proprietary bench; no commercial verification IP.
3. No SoC-level or multi-block result; one channel, one pattern or one interface per block.
4. No block whose checker defects were not named beforehand by the third-party paper or by a
   written hypothesis list (E06, E07, E08 state that their classes were not found unguided).
5. No agent has attempted the benchmark.
6. No review by a verification engineer (`paper/main.tex`, subsection on audits).
7. No formal model derived automatically (Concept 6); no SOUND cell in the matrix (Concept 5).

Scale work that is planned or in progress (facts; none is a result):

| Item | State | Source |
|---|---|---|
| A corpus campaign tool ("ESCAPE corpus: one campaign = one IP, one version, one generator") | Untracked files `tools/scale/` written 2026-11-24 07:22 to 07:33; a data directory `../uvm-escape-data/pilot_v1/` created 07:37 with one entry and 0 bytes at 07:40. The tool cites `docs/SCALE_PLAN.md`, which does not exist. | `ls`, `stat`, header of `tools/scale/campaign.py` |
| "A corpus several orders of magnitude larger (the owner's stated target is tens of gigabytes of traces across many IPs). No part of it exists." | Statement of the paper draft | `paper/main.tex`, table "Done, in progress and planned" |
| Extraction stages 1 to 4, ending with a fifth block without a hand port | Planned; effort figures are hypotheses | `docs/EXTRACTION_STUDY.md`, Section 6.3 |
| One blind audit of a block outside the four, with cost recorded | Proposed | `docs/PRODUCT_OPTIONS.md`, Section 5.2 (unaudited) |
| A second target family (FeSens openTPU) | Not started | `AGENTS.md`, Section 1 |
| E09 results document and audit; E07 audit | Outstanding | evidence index, Section 5 |

Requested from counsel: whether the present evidence suffices for a first filing on any concept;
if not, which of the missing items above counsel would want first; and how waiting for that
evidence interacts with Q1 and Q4.

**Q13. What further technical evidence would counsel want for each concept?** (new)

Open items per concept, from the audits: invention disclosure, Sections 6.8, 7.8, 8.8, 9.8,
10.8, 11.7, 12.8, 13.8, 14.8. The items that recur: full-bench reproduction; audit of every
oracle revision 2; audit of E07; a results document for the matrix; a formal model from the
extraction route.

## 6. Priority 4: subject matter and form of protection

**Q14. Which of the nine concepts are of a kind that the offices of interest accept as subject
matter?** (PS 10)

Facts: Concepts 1 to 7 are software-implemented methods for verifying hardware verification
components. Concept 8 is a benchmark and grading procedure. Concept 9 is a working protocol for
AI agents with access rules and audits. No opinion is given.

**Q15. Which concepts are better kept unpublished, and which published without a filing?**
(PS 11)

Facts: `docs/PRODUCT_OPTIONS.md` (unaudited) judges the audit protocol to be "process, not
technology" as a product and recommends publishing its catch list; the paper draft already
describes Concepts 1 to 4, 8 and 9 for publication.

## 7. Priority 5: specific documents the search flagged

The patent search marked the entries below "possibly — an attorney must construe". The search
performed no claim construction; an entry compares the plain words of a claim with what the
repository does (`docs/PATENT_SEARCH.md`, Section 1.2, item 3). Legal status was obtained for
none of these documents.

**Q16. For each row: what is the status of the document, how are the named claims construed, and
does the project's practice named in the row fall under any claim in force?** (PS 12 to PS 18)

| Document | Holder as recorded | Claims named | Project practice concerned | Concept | PS |
|---|---|---|---|---|---|
| US 8,359,559 B2 (D02); granted 2013-01-22 | SpringSoft | 1, 13 ("calculating an overall sensitivity ... wherein the overall sensitivity is a probability ..."); dependent claim 6 noted by the audit, not analysed | Per-fault acceptance counts of a checker (`docs/RESULTS_E06.md`, Section 3.4.1) | 2, 5 | 12 |
| US 8,166,430 B2 and US 7,571,398 B2 (D03); priority 2005-09-15 | OneSpin Solutions | 3, 4 ("quality factor"; steps a) to c)) | Completeness measures of a checker | 2, 5 | 13 |
| US 2013/0024178 A1 (D14); published 2013-01-24; no granted US patent found | Kumaragurunathan (no assignee shown) | 1, 2, 16 (playback of recorded signals into a passive verification component); 14, 18 to 20 (synthesizable behavioural model of an active verification component) | The replay engines; the derivation of checker models | 4, 6 | 14, 17 |
| US 9,009,635 B1 (D15); granted 2015-04-14 | Cadence | 1 (requires a "user-supplied assertion" and an "assertion status difference engine" on the plain words) | Comparison of a checker port with the original checker across tools | 4 | 15 |
| US 2024/0419880 A1 (D01); filed 2023-06-19; "Pending" on a Google Patents page, not reproduced by the audit | IBM | 1 ("mutating one or more gates", "a mutation property ... introduced for each mutated gate", "proven unhittable") | Planted-defect controls in formal stages with one RTL mutant | 1, 2, 5 | 16 |
| US 10,592,624 B2 with US 11,010,522 B2 and US 2021/0216694 A1 (D07) | Synopsys | "a plurality of fault properties ... evaluated in a single run" | The same controls | 1, 2, 5 | 16 |
| US 2010/0057424 A1, US 2009/0222774 A1, US 9,342,645 B2 (D10; Certess family) | none shown; Synopsys for the last | claim 1 of the application; whether any claim of the family was granted and is in force is to be established first | The simulation mutant campaigns (one mutant at a time, the trace judged by the real checker, counts per mutant) | 2 | 16 |
| US 7,685,547 B1 (D21); granted 2010-03-23 | Cadence | 1 (a minimal incomplete deterministic finite automaton computed from two sets of behaviours and generalised) | The learning route of the extraction study (run; rejected by the study) | 6 | 17 |
| US 7,257,802 B2, US 7,260,798 B2 (D22); priority 2003-12-29 | Mentor Graphics | every independent claim requires a reconfigurable hardware platform | Derivation of checker models from testbench code | 6 | 17 |
| US 7,797,123 B2 (D12); granted 2010-09-14 | Synopsys | 1 (replacing a randomisation statement; generating an assume property) | The same | 6 | 17 |
| US 2023/0148108 A1 (D16); published 2023-05-11; a later application US 2025/0390661 A1 not opened | Graf Research | 1 | Producing an oracle from documentation | 3 | 18 |
| US 2026/0080137 A1 and US 2026/0080138 A1 (D17); published 2026-03-19 | ChipStack | claim 1 of the first ("... using one or more large language models (LLMs) to obtain a model of the circuit design"); claim 11 of the second (correction of verification code by an LLM) | AI agents write and correct the checker ports and propose a change to a scoreboard; any future step in which a language model reads RTL to produce a model | 4, 9 | 18 |

**Q17. Should any of the pending applications (D01, D14, D16, D17) be monitored?** (PS 16, PS 18)

**Q18. Does research use, as opposed to commercial use, change any answer to Q16 in the
jurisdictions of interest?** (PS 19)

Fact: `docs/PRODUCT_OPTIONS.md` (unaudited) lists eleven candidate products derived from this
work; the use is therefore not planned to remain research only.

## 8. Priority 6: open-source material and licences

**Q19. Does the use of OpenTitan as the test subject matter for a filing or for the assertion of
a resulting patent?** (PS 20)

1. The vendored OpenTitan files under `artifacts/` are copyright lowRISC contributors and are
   under the Apache License, Version 2.0 (`NOTICE`; the `LICENSE` files in `artifacts/`).
2. The concepts were demonstrated on OpenTitan checkers. One false-alarm class of the PWM
   scoreboard and, in the follow-up comment, four further cases were reported publicly on the
   OpenTitan issue tracker.
3. Counsel reads the licence. No characterisation of its terms is given here.

**Q20. What rights, if any, did the public gist grant in the project's code, and does that
matter for a later filing?** (PS 21)

The gist republishes OpenTitan-derived files (`pwm_reg_pkg.sv`, a generated RAL package) and the
project's own replay harness. No licence statement in the gist is recorded.

**Q21. The project's own repository carries the Apache License 2.0. What does publishing the
repository under that licence (act C) mean for a patent application by the same owner on methods
the repository implements?** (new)

Facts: `LICENSE` and `NOTICE` were added in commit `6e230b3` (2026-11-23 19:33:28 -0500);
`CITATION.cff` states `license: Apache-2.0`; the paper draft states "Original material is
licensed under Apache-2.0". The repository is private, so no publication under the licence has
occurred through it.

**Q22. Do the open-source tools of the pipeline impose conditions relevant to a filing or to a
commercial tool?** (PS 22)

Tools: Yosys, SymbiYosys, Z3, Yices, sv2v, Verilator, Icarus Verilog, the Accellera UVM library
(`AGENTS.md`, Section 4); AALpy 2.0.0 in the extraction study. Their licences were not read.

## 9. Priority 7: adequacy of the searches

**Q23. Is a professional search warranted before a filing decision?** (PS 23)

Limits of the existing searches (facts):

1. No non-US patent database was reached by the search or its audit.
2. Legal status, assignments and continuations were obtained for no document.
3. Applications filed and not yet published are in no database; the record notes that this
   affects the benchmark and all language-model subject matter most.
4. No CPC class was enumerated; descriptions were searched by pattern, not read in full;
   dependent claims were not analysed except those of D14.
5. Concepts 7 and 9 were not the subject of any query in either search.
6. Concept 6 was searched before its implementation existed; the study's own list of related
   tools and literature (its Section 4) is in neither search record.
7. The novelty search has no entry for the benchmark (Concept 8) beyond two benchmarks read.
8. One non-patent work the novelty record regards as closest in framing ("Beyond Mutation
   Coverage") is known by its abstract only.

**Q24. Which of the novelty search's findings should counsel see in the original?** (new)

The works read in full by the audit: CompMon (DVCon U.S. 2011), its 2018 successor, Agarwal and
Gupta (DVCon U.S. 2010), Chi and Chen (DVCon U.S. 2010), Cerisier et al. (DVCon Europe 2018);
and arXiv:2611.26588v1. The per-contribution verdicts of that record are all PARTLY ANTICIPATED
(`docs/AUDIT_NOVELTY_SEARCH.md`, Section 8.3), with the residual technical differences listed
there. These are literature verdicts of an agent's search and are given to counsel as input.

## 10. Cross-reference to Section 5 of the patent search record

| PS | Topic | Question here |
|---|---|---|
| 1 | Date used by each office; latest filing date | Q1 |
| 2 | Grace-period position; per element | Q1, Q2 |
| 3 | Undisclosed elements where no grace period applies; the single sentence on T1; the replay environment and T4 | Q2 |
| 4 | Follow-up comment; hold further communication | Q4 |
| 5 | Provisional or first filing before further disclosure | Q5 |
| 6 | The third-party paper | Q6 |
| 7 | Inventors; records of human contribution | Q7, Q8 |
| 8 | Employer, university, funder | Q9 |
| 9 | Hosted AI service and confidentiality | Q10 |
| 10 | Subject matter | Q14 |
| 11 | Know-how or defensive publication | Q15 |
| 12 | US 8,359,559 B2 | Q16 |
| 13 | US 8,166,430 B2 | Q16 |
| 14 | US 2013/0024178 A1 | Q16, Q17 |
| 15 | US 9,009,635 B1 | Q16 |
| 16 | D01, D07, D10; monitoring of D01 | Q16, Q17 |
| 17 | Derivation of checker models: D22, D12, D21, D14 | Q16 |
| 18 | D16, D17; monitoring | Q16, Q17 |
| 19 | Research use | Q18 |
| 20 | OpenTitan and its licence | Q19 |
| 21 | The gist and rights in the project's code | Q20 |
| 22 | Open-source tools | Q22 |
| 23 | Professional search | Q23 |

Questions added by this package: Q3 (company site), Q11 (handling of this folder), Q12 (the
owner's question on scale), Q13 (further evidence per concept), Q21 (the project's own licence),
Q24 (literature for counsel).
