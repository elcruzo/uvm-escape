# Audit of `docs/PATENT_SEARCH.md`

Date: 2026-11-24. Author: independent examiner agent (did not produce the record). Commit range:
uncommitted. Artifact examined: `docs/PATENT_SEARCH.md` as on disk on 2026-11-24 (117063 bytes).
**This audit is a check of factual accuracy. It is not legal advice and contains no opinion on
patentability, validity, infringement or the effect of any disclosure.**

## 1. Scope, method, sources reached

### 1.1 Scope

1. Bibliographic data, claim quotations, characterisations and status entries of the documents
   of Section 3 of the record.
2. Section 2 of the record (the project's public disclosure), including the timestamps.
3. Coverage of T1 and T5 outside the record's own queries (15 independent queries).
4. Sentences that state or imply a legal conclusion.

Not examined: the non-patent literature; the record's Sections 1.6 and 1.7 query by query (two
queries were re-run, item 1.3.4); the project-side statements of Section 1.3 of the record
(how the repository practises T1 to T7) were taken as given.

### 1.2 Sources reached

| Source | Result on 2026-11-24 | Use in this audit |
|---|---|---|
| USPTO Patent Public Search, `ppubs.uspto.gov` (collections US-PGPUB, USPAT, USOCR) | Reached. The document endpoint requires the parameter `queryId`; the URL as written in the record, Section 1.5, returns HTTP 400 ("Required parameter 'queryId' is not present"). `GET /api/patents/highlight/<guid>?queryId=1&source=<USPAT or US-PGPUB>&includeSections=true&uniqueId=` returns the document. | Full-text record of 27 documents; 6 queries. |
| USPTO page images, `image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/<number>` | Reached (image-only PDF). | Second, independent source for the claims of D01, D02 and D14, read as page images. |
| GitHub REST API (authenticated, read-only, `command gh api`) | Reached. | Section 3. |
| Google Patents (`patents.google.com`) | Not reached: HTTP 503 to `curl` and to the fetch tool, document pages and `/xhr/query`. | None. The record's status entries taken from Google Patents (D01, D05, D08, D09) are not re-verified. |
| Espacenet, EPO OPS, EPO Register | Not reached: HTTP 403. | None. |
| WIPO Patentscope | Not reached: HTTP 403. | None. |
| Lens.org | Not reached: script-rendered shell; internal API HTTP 403; `api.lens.org` HTTP 401. | None. |
| DEPATISnet (DPMA) | Not reached: JavaScript challenge page. | None. |
| USPTO Patent Center | Not reached: HTTP 403 and 405 on the public retrieval paths tried. | None. Legal status was not obtained from any source. |
| General web search restricted to the host `patents.google.com` | Reached. It is a web index of Google Patents pages (all jurisdictions), not a patent database query interface; Boolean operators are not honoured; result summaries are produced by a tool. | 11 queries for Section 4. Every hit is a lead (secondhand) until opened in a primary source. |

### 1.3 Method

1. All 27 documents quoted in Section 3 of the record were fetched from the USPTO full-text
   record. A script compared each of the 31 block quotations of the record with the `claimsHtml`
   field (tags removed, white space normalised), over the full length of each quotation.
2. For D01, D02 and D14 the claims were also read in the USPTO page images (D01 pages 21 to 22
   of the PDF, D02 pages 1 and 16, D14 pages 15 to 16).
3. Description quotations of D01, D02, D12, D14 and D15 were searched in the full-text record.
4. Queries U5 and U38 of the record were re-run: 6 and 2 families, as recorded.
5. Disclosure: `upstream/ISSUE_FILED.md`, `upstream/COMMENT_01_FILED.md`, `upstream/FILED.md`
   and `upstream/repro/README.md` were read; the live issue body, comment body and gist
   `README.md` were fetched and compared with the local copies by `diff`.

## 2. Document checks

Evidence label for this section: verified (USPTO full-text record, 2026-11-24; page images where
named). "Exact" means: the quotation is a substring of the USPTO claim text; for published
applications the only difference is a space in "1 ." after the claim number.

| Document | Bibliographic data | Claim quotation | Characterisation | Status found |
|---|---|---|---|---|
| D01, US 2024/0419880 A1 (IBM) | Matches: title, applicant, three inventors, filed 2023-06-19, published 2024-12-19. Independent claims 1, 8, 15: confirmed. | Claim 1 exact; confirmed in the page image. | Accurate. T1 "not met" and T2 "possibly" (planted-defect control only) are defensible on the claim text. The description quotations of [0002] and [0020] are present as quoted. Paragraph [0020] describes property failures that lead to "correcting testbench errors (e.g., incorrect drivers ... and/or incorrect properties)" in a formal testbench; the entry "No" under T1/description is terse but the paragraph above the table states this. | No granted US document with this title in USPAT (query re-run: 1 family, the application). "Pending" (Google Patents) not re-verified. |
| D02, US 8,359,559 B2 (SpringSoft) | Matches: title, both assignees, filed 2010-12-23, provisional 61/351,325 of 2010-06-04, granted 2013-01-22, 20 claims. Independent claims 1, 13, 18, 19, 20: confirmed. | Claims 1 and 13 exact; confirmed in the page image (page 16) and front page. | Accurate. "The independent claims do not say how the behaviours are produced" is correct. T6 "possibly" is defensible. The word "formal" does not occur in the abstract, summary or description (0 matches). Not mentioned by the record: dependent claim 6 recites "modifying the first design behaviors, and inputting the modified first design behaviors to the checker system"; the record analyses no dependent claim (its Section 6, item 6). | Granted. Front page: term adjusted by 78 days. In force or lapsed: not obtained. |
| D14, US 2013/0024178 A1 | Matches: title, applicant Kumaragurunathan, no assignee, filed 2011-07-20, published 2013-01-24. Independent claims 1, 9, 15: confirmed. | Claims 1 and 15 exact; confirmed in the page image. | T4 "possibly": defensible. **T5 entry understates.** The record states that dependent claims 5, 6, 16, 17 were read and that "none of those recites the behavioural model". Claims 14, 18, 19 and 20, which were not read, do: claim 14 "wherein the playing back includes generating a synthesizable behavioral model of the verification component, and wherein the verification component is an active verification component"; claim 18 "building a synthesizable behavioral model of the active verification component". On the plain words these claims are limited to an "active" component, and the document defines a checker as a passive component ([0022]). The claims exist and are not named in Section 3.14, Section 4 (T5) or question 17. Also not named: claims 2 and 16 recite playback "to a software simulation of the passive verification component", which is closer to the project's replay than claim 1. | Published application. No USPAT document by this inventor (query re-run: 1 family, the application). Granted elsewhere or abandoned: not obtained. |
| D12, US 7,797,123 B2 (Synopsys) | Matches: title, assignee, filed 2008-06-23, granted 2010-09-14, 18 claims; independent 1, 7, 13. | Claim 1 exact. | Accurate. The quotation of paragraph (35) is present word for word. "Scoreboard", "monitor" and "checker" do not occur in the description (0 matches). T5 and T1 "not met": defensible. | Granted. Term adjusted by 9 days. In force or lapsed: not obtained. |
| D15, US 9,009,635 B1 (Cadence) | Matches: title, assignee, provisional 2013-03-15, filed 2013-05-03, granted 2015-04-14; independent 1, 10, 19. | Claim 1 exact. | Accurate. Claims 10 and 19 recite the same steps as claim 1 (read here). T4 "possibly" is a conservative entry; on the plain words the claim requires a "user-supplied assertion" and an "assertion status difference engine". | Granted. Not obtained further. |
| D03, US 8,166,430 B2 and US 7,571,398 B2 (OneSpin) | Matches: both titles, assignee, inventors, priority 2005-09-15, filing and grant dates; four claims, all independent. | Claims 1 and 3 exact. | Accurate. T6 is entered "possibly" although the same cell states that the project does not perform step b) on the plain words; the entry is conservative, not overstated. | Granted. Term of US 8,166,430 B2 adjusted by 182 days. Not obtained further. |
| D16, US 2023/0148108 A1 (Graf Research) | Matches: title, applicant, provisional 2021-11-10, filed 2022-06-27, published 2023-05-11; independent 1, 20, 29, 30, 45, 52. | Claim 1 exact. | Accurate. T3 "possibly", limited to the production of the oracle: defensible. | Published application. Not obtained. |
| D08, US 8,689,155 B1 (Infineon) | Matches: title, assignee, filed 2012-09-25, granted 2014-04-01. **Independent-claim list incomplete:** the granted patent has independent claims 1, 13 and 18 (claim 18: "A processing unit configured to determine test coverage of a design ..."); the record attributes claim 18 to the application only. | Claims 1 and 13 exact. | T2, T4, T6 "not met": defensible for claims 1 and 13. Claim 18 of the patent was not compared by the record. | Granted. "Active" (Google Patents) not re-verified. |
| D18, US 11,526,643 B1 (Amazon) | Matches. Independent claims 1 and 13 (claim 13 is the storage-medium form of claim 1). | Claim 1 exact. | Accurate; the "one shared step" remark is supported by the claim text. | Granted. Not obtained. |
| D17, US 2026/0080137 A1 and US 2026/0080138 A1 (ChipStack) | Matches, including the word "Background" in the first title. | All three quotations exact. | Accurate. | Published applications. Not obtained. |
| D04, D05, D06, D07 (two documents quoted), D09, D10 (two quoted), D11, D13, D19, D20, D21 (three) | Titles, assignees, filing, priority and grant or publication dates match the USPTO record for every quoted document. D20: the USPTO record shows no priority or related application; the "earliest date 2012-07-30" is from a Google Patents result list and is not confirmed. D20 has a third independent claim (15), not named. | All 17 quotations exact. | Not examined beyond the claim text quoted. | Not obtained. |

Summary of this section: 31 of 31 quotations are verbatim. No bibliographic error was found in
number, title, assignee or date. Three defects: D14 (T5 understated, claims 14 and 18 to 20
omitted), D08 (independent claim 18 of the patent omitted), D20 (independent claim 15 not named;
one date unconfirmed). Legal status could not be obtained for any document; the record's
statement that status is mostly unchecked is correct and remains so.

## 3. Disclosure section check

### 3.1 Timestamps

Verified with the commands of the assignment (`command gh api ...`, 2026-11-24):

| Object | Field | Value (UTC) | US Eastern (UTC-05:00) |
|---|---|---|---|
| Gist `157f6af56a69a8cf09173caa1521e1f0` | `created_at` | 2026-11-24T03:23:33Z | 2026-11-23 22:23:33 |
| Gist | `updated_at` | 2026-11-24T03:23:34Z | 2026-11-23 22:23:34 |
| Gist | history | one revision, 2026-11-24T03:23:33Z; `public` = true; 18 files | |
| Issue `lowRISC/opentitan#32615` | `created_at` | 2026-11-24T03:23:51Z | 2026-11-23 22:23:51 |
| Issue | `updated_at` | 2026-11-24T04:42:27Z (the comment); state `open`; author `elcruzo` | |
| Comment `7122264256` | `created_at` = `updated_at` | 2026-11-24T04:42:27Z | 2026-11-23 23:42:27 |

The record's timestamp statements (Section 2.1) are correct. `elcruzo/uvm-escape` is reported
by the authenticated API as `private` = true; the record's "secondhand" label for this can be
raised to verified.

### 3.2 Identity of the texts

1. Live issue body and `upstream/ISSUE_FILED.md`: identical except a trailing newline.
2. Live comment body and `upstream/COMMENT_01_FILED.md`: identical except a trailing newline.
3. Live gist `README.md` and `upstream/repro/README.md`: the gist has one added paragraph
   ("Layout note") and blank lines; otherwise identical. The other 17 files were not compared
   here.

### 3.3 Element by element

| Element | Record's statement | Finding |
|---|---|---|
| How the defect was found | One sentence, issue line 106. | Correct and quoted verbatim. A second sentence exists and is not cited: "This was found by analysis and confirmed by running the unmodified monitor and scoreboard classes in a reduced Verilator environment" (issue, line 7). It adds no method. |
| T1, product machine | Not disclosed. | Confirmed. No text describes the composition, the cover or assume statements, or the tools; `sby`, `symbiyosys`, `yosys`, `sv2v`, `conf_rtl`, `oracle`, `silent`, `matrix`, "product machine" occur in no gist file, in the issue or in the comment. |
| T1, free variables | Listed as not disclosed: "configuration, write times, the scoreboard's lead over the register update". | **Partly inaccurate.** The gist `README.md` states for the witness the configuration, the cycles of both register updates, the cycles at which the scoreboard is given `CFG` and `PWM_EN` ("cycle 2 / cycle 19"), and "The lead of the scoreboard over the core-domain update (3 to 4 core cycles) stands for the register CDC latency" (local lines 51 to 63). The witness file carries two further per-cycle columns. What is not disclosed is that these quantities are free in the search. |
| T2, T3 | Existence of a documentation-derived reference model (line 112); one table row on behaviour "that the documentation leaves unspecified" (line 153). Two-layer design not disclosed. | Confirmed. Two verdict layers, several hypotheses and the every-hypothesis rule appear nowhere in the public text. |
| T4 | Replay through the unmodified classes and the full reduced environment are disclosed; differential validation of the port and the gate rule are not. | Confirmed. The port's construction is not described; the only statement is "The port is our own re-implementation and is not part of the evidence below." |
| T5, T6, T7 | Nothing. | Confirmed. No per-requirement matrix, no extraction, no benchmark in any public text. |
| Follow-up comment | Further false-alarm cases; no method. | Confirmed. The comment adds results (blink and heartbeat cases, `A == B`, the uninitialised `duty_cycle`) and frequency estimates "from source reading". Its only method statement is the opening caveat. |

### 3.4 Minor defects of Section 2

1. Section 2.2 states that line numbers refer to the local copies; the cited "gist `README.md`,
   line 62" is line 59 of `upstream/repro/README.md` (line 62 of the gist version).
2. Section 5, question 2, states that T2 and T3 "are not" disclosed; Section 2.2 lists a partial
   disclosure for each. The two passages disagree.

## 4. Additional documents found

Queries: 11 on the web index of `patents.google.com` (English and Chinese terms; T1: 6, T5: 5)
and 4 new queries on USPTO Patent Public Search (class or HVL testbench code with synthesis or
symbolic transformation; checker error against a correct design in a formal setting; "formal
scoreboard" / "formal testbench" with reuse of simulation checkers; one lookup). No non-US patent
database was reached; non-US coverage remains as open as the record states.

| Document | Data (verified, USPTO record) | Relevance | Passage (read in the USPTO record) |
|---|---|---|---|
| US 7,257,802 B2, publication US 2005/0144585 A1; sibling US 7,260,798 B2 | "Method and system for hardware accelerated verification of digital circuit design and its testbench"; Mentor Graphics Corporation; inventors Daw, Gupta, Krishnamurthy; priority 2003-12-29; filed 2004-10-26; granted 2007-08-14; 22 claims. Sibling: "Compilation of remote procedure calls between a timed HDL model on a reconfigurable hardware platform and an untimed model on a sequential computing platform", filed 2004-12-29, granted 2007-08-21. Status: not obtained. | T5. Automatic transformation of behavioural testbench code, including a checker (FIG. 14: "a stimulus generator 1401, a checker 1402, and the DUT 1403 are all implemented on a reconfigurable hardware platform"), into synthesizable finite state machines. The description contains neither "class" nor "object-oriented" nor "formal" (0 matches each): the source is behavioural Verilog, the target an emulator. Not in the record; its query U54 (11 families) lists no result. | Claim 1: "... transforming a behavioral model of a testbench into a structural model maintaining exact simulation semantics of the behavioral model, said structural model including a plurality of finite state machines (FSMs) corresponding to each time advancing and time non-advancing block of code in said behavioral model; mapping and executing said finite state machines onto the reconfigurable hardware platform ..." |
| US 2013/0024178 A1 (D14), claims 14, 18 to 20 | As in Section 2. | T5. Claims to a synthesizable behavioural model of a verification component, omitted by the record. | Quoted in Section 2. |
| US 8,443,316 B1, publication US 2013/0117722 A1 | "Accelerating coverage convergence and debug using symbolic properties and local multi-path analysis"; Synopsys, Inc.; filed 2011-11-09; granted 2013-05-14. The record lists the publication under "not opened". | T5, marginal. Symbolic variables and expressions are generated for testbench code, HVL code included, during simulation; no model of a checker is derived. | Claim 1: "generating symbolic variables and symbolic expressions for variables and variable expressions, respectively, in hardware code of the design and a test bench". Description: "Exemplary hardware code can include hardware description language (HDL) code and/or hardware verification language (HVL) code." |

Leads from the web index, not opened in a primary source (secondhand; titles as returned by the
search tool): CN 114741123 A (formal verification of airborne software with a model extractor
from source code; software, not a testbench); US 8,612,905 B1 (vacuity detection for
over-constrained formal environments); US 7,661,050 B2 (formal check of a testbench driver
against a netlist, IBM). None was reported by the tool as modelling a simulation scoreboard or
monitor.

Result for T1: no document found that discloses or claims model checking a formal model of a
simulation checker against the unmodified design to find a false failure. This agrees with the
record. It is a statement about 15 queries on the sources of Section 1.2, not about the
literature.

Result for T5: the record's statement "Nothing found discloses translating scoreboard or monitor
classes into a formal model" stands for class-based code. The record omits the testbench-synthesis
family for emulation (US 7,257,802 B2), which discloses automatic derivation of a synthesizable
state-machine model from behavioural testbench code including a checker, and omits claims 14 and
18 to 20 of D14.

## 5. Sentences that read as legal conclusions

The record's Section 1.2 disclaims legal advice. The following sentences nevertheless state or
imply a legal characterisation.

| # | Location | Sentence | Kind |
|---|---|---|---|
| 1 | 2.2, row T4 | "The complete source of that reduced replay environment ..., enabling in the ordinary sense." | Enablement of the disclosure. |
| 2 | 3.14, T4 | "This is prior art, in the ordinary sense, to the replay mechanism taken alone." | Prior-art status. |
| 3 | 3.14, T5 | "This is prior art in the ordinary sense to the general idea of the learning route of T5 ..." | Prior-art status. |
| 4 | 3.10 | "This is the classical prior art for 'does the testbench detect a changed design'." | Prior-art status. |
| 5 | 2.4, item 1 | "A publication by the applicant can therefore count against the applicant's own later application." | Effect of a disclosure (general; labelled secondhand). |
| 6 | 2.4, items 2 and 3 | The grace-period descriptions for the United States, the EPC, Japan, Korea and China, and "It is generally described as not removing third-party publications from the prior art". | Statements of law by jurisdiction (labelled secondhand; no source read). |
| 7 | 5, question 1 | "The first public disclosure is 2026-11-24T03:23Z" | Asserts as fact that no earlier disclosure exists; Section 2.3, item 4, records this as "Not established by this search". |
| 8 | 6, item 9 | "Non-patent literature is prior art in the same way as patents and must be part of any assessment by counsel." | Statement of law. |
| 9 | 6, item 2 | "Applications are published about 18 months after their earliest date." | Statement of law, general. |
| 10 | 3.3 and 3.21, status | "The priority date is more than 21 years before this search; expiry is to be checked." / "more than 27 years before this search." | Implies expiry without stating it. |
| 11 | 4, column head | "Does anything found appear to claim it as the project practises it?" with entries "Nothing found". | Reads as a clearance result; qualified by Section 1.2, item 3, and by the first sentence of Section 4. |
| 12 | 5, question 20 | "it is generally described as Apache-2.0, which contains a patent licence and a termination clause" | Characterisation of a licence (labelled secondhand). |

No sentence of the record states that any element is patentable, that any claim is valid or
invalid, or that the project infringes or does not infringe a claim.

## 6. Verdict

**Accurate with listed corrections.**

1. Bibliographic data and all 31 claim quotations are correct against the USPTO record; three
   documents were confirmed a second time against page images.
2. The timestamps and the element-by-element account of the disclosure are correct, with one
   overstatement of what is undisclosed (Section 3.3, row "T1, free variables").
3. One characterisation understates a document (D14, T5). Two independent-claim lists are
   incomplete (D08, D20). One relevant US family for T5 is missing (US 7,257,802 B2).
4. Not established by this audit: legal status of every document; anything in non-US patent
   databases; the record's Google Patents entries.

## 7. Required corrections

| # | Location in the record | Correction |
|---|---|---|
| 1 | 3.14 (D14), row T5; 4, row T5; 5, question 17 | Name dependent claims 14, 18, 19 and 20 (synthesizable behavioural model of an active verification component) and enter them for T5 with the limitation "active verification component"; name claims 2 and 16 for T4. |
| 2 | 3.8 (D08) | State that the granted patent has independent claims 1, 13 and 18, and compare claim 18. |
| 3 | 3.20 (D20) | Name independent claim 15; mark the date 2012-07-30 as unconfirmed in the USPTO record. |
| 4 | 3 and 4 (T5) | Add US 7,257,802 B2 / US 2005/0144585 A1 and US 7,260,798 B2 (Mentor Graphics) with claim 1 quoted from the USPTO record; move US 2013/0117722 A1 / US 8,443,316 B1 from "not opened" to "opened". |
| 5 | 2.2, row T1, right column | Replace "the free variables (configuration, write times, the scoreboard's lead ...)" by a statement that the witness's configuration, write times and the 3 to 4 cycle lead are published in the gist `README.md`, and that only their role as free variables of the search is undisclosed. |
| 6 | 2.2, row T1, left column | Add the sentence of issue line 7 ("This was found by analysis and confirmed by ..."). |
| 7 | 2.2 | Correct the line reference of the gist `README.md` quotation (line 59 of the local copy). |
| 8 | 5, question 1 | Replace "The first public disclosure is" by "The earliest public disclosure recorded in the repository is", consistent with Section 2.3, item 4. |
| 9 | 5, question 2 | Align with Section 2.2: T2 and T3 are disclosed in part (existence of a documentation-derived reference model; one mention of unspecified behaviour). |
| 10 | 2.2 row T4; 3.10; 3.14 | Remove "enabling in the ordinary sense" and "prior art" as characterisations, or replace them by the dated fact (publication date and content). |
| 11 | 1.5 | Add `queryId=1` to the document endpoint; without it the request returns HTTP 400. |
| 12 | 2.1, last row | The repository is private: verified (`gh api repos/elcruzo/uvm-escape --jq .private` returns `true`, 2026-11-24). |
| 13 | 1.2, item 4; 6, item 3 | Unchanged, and still open: legal status of every document is to be checked in USPTO Patent Center; the four Google Patents status lines were not reproducible on 2026-11-24. |
