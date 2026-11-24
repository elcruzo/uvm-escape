# AUDIT_02: referee's fact check of `paper/main.tex`, third draft

Date: 2026-11-24. Examiner: an independent agent that wrote no part of the paper, with eight
sub-examiners (separately instantiated agents, one per slice). Object: `paper/main.tex` (4537
lines, file time 09:35, commit `afda2fe`), `paper/refs.bib`, `paper/main.pdf` (71 pages),
`paper/README.md`, `paper/check_quotes.py`. No existing file was edited; nothing was committed.
No simulation, formal job or container was run. Status of this file: not reviewed.

Evidence labels (`AGENTS.md`, Section 3.1): every statement below is *verified* by the
`file:line` or command given with it, unless it is labelled otherwise. Statements about what an
external paper says are *secondhand* (repository records only; no primary source was opened).

## 1. Scope and method

### 1.1 Method

1. Extraction. `build/audit_paper/a2_extract.py` extracts every numeric token of the typeset
   text (digits, spelled-out numbers, dates, hashes, hex values): 4090 tokens.
2. Slices. Each sub-examiner received the paper lines of one slice, the sources of truth and a
   common brief (`build/audit_paper/a2_BRIEF.md`), not the author's conclusion. Each gave one
   verdict per token and a list of claim-ceiling flags.

   | Slice | Paper lines | Examiner |
   |---|---|---|
   | lead | 79-450, 607-710, 1647-1758, 2007-2034 | this examiner |
   | pwmfa | 711-805, 2256-2910 | sub-examiner |
   | pwmesc | 451-606, 1096-1149, 2035-2058, 2911-3271 | sub-examiner |
   | pattgen | 806-873, 3272-3632 | sub-examiner |
   | spi | 874-987, 3633-4026 | sub-examiner |
   | csrng | 988-1095, 4027-4357 | sub-examiner |
   | prelim | 1341-1646, 4358-4537 | sub-examiner |
   | related | 1759-1932, every `\cite` sentence, `refs.bib` | sub-examiner |
   | audits | 1150-1340, 1933-2006, 2059-2255, regression check | sub-examiner |

3. Confirmation. This examiner read the main text (lines 40-2058) in full, reconstructed the
   consolidated table and the audit totals from the five audit files (Section 3), and re-opened
   the source of every finding of severity 1 or 2 in Section 9. A finding that was not re-opened
   is marked "(sub-examiner)".
4. Recomputation from data: E02, E03 tables; E04 trigger-rule counts; E06 calibration, mutant
   table and 157 witnesses; E07 mutant table, stages and calibration; E08 calibration,
   false-alarm recount and mutant rates; E09 stage counts; pilot rate table; stored-file
   inventory (`git ls-tree -r -l 2577408 results/`).

### 1.2 Not checked

1. No primary source of any external work; the live upstream issue and gist; whether the
   repository is private.
2. The audits' own executed figures against their scratch records, except E06 witnesses, E07 and
   E08 (sub-examiners). Line references of the audits into the vendored UVM sources.
3. Whether `main.tex` compiles; the PDF was not read page by page (page count by `pdfinfo`: 71).
4. Revision 1 of `docs/RESULTS_E07.md` and `docs/RESULTS_E08.md`; `docs/TARGET_SURVEY.md`;
   `bench/DESIGN.md`.
5. The complete ledger is not reproduced in this file. It is in
   `build/audit_paper/a2_ledger_<slice>.tsv` (nine files, 4123 rows; merged by
   `build/audit_paper/a2_aggregate.py`). `build/` is not versioned; the ledger is lost if the
   directory is removed. The full list of rows that are not VERIFIED is in Section 2.3.

## 2. Number ledger

### 2.1 Totals per verdict

| Verdict | Rows | Meaning here |
|---|---|---|
| VERIFIED | 3421 | Value equals the source, opened or recomputed. |
| WRONG | 13 | Value differs from the source. |
| OVERSTATED | 30 | Value found, but beyond the ruling audit or without its qualification. |
| UNVERIFIED | 21 | No stored data or source supports it. |
| STALE | 10 | True of an earlier state of the repository. |
| IDENT | 628 | Identifier or non-quantity (E04, K4a, section numbers, "no", ordinals). |
| Total | 4123 | 4090 extracted tokens and 33 rows added by the examiners. |

Of the 3495 rows that carry a quantity, 3421 (97.9 %) are VERIFIED and 74 are not.

### 2.2 Totals per section

| Section | Rows | VERIFIED | WRONG | OVERSTATED | UNVERIFIED | STALE | IDENT |
|---|---|---|---|---|---|---|---|
| Abstract | 30 | 19 | 0 | 1 | 0 | 0 | 10 |
| 1 Introduction | 31 | 16 | 0 | 1 | 0 | 0 | 14 |
| 2 Background and definitions | 11 | 1 | 0 | 1 | 0 | 0 | 9 |
| 3 Method | 42 | 13 | 1 | 0 | 0 | 0 | 28 |
| 4 Experimental setup | 171 | 136 | 1 | 3 | 3 | 0 | 28 |
| 5 Results | 497 | 430 | 1 | 1 | 1 | 0 | 64 |
| 6 What the audits changed | 140 | 91 | 0 | 1 | 2 | 2 | 44 |
| 7 Preliminary work | 233 | 209 | 3 | 7 | 0 | 5 | 9 |
| 8 Threats to validity | 58 | 28 | 2 | 0 | 0 | 0 | 28 |
| 9 Related work | 77 | 46 | 3 | 4 | 0 | 0 | 24 |
| 10 Planned versus done | 61 | 34 | 0 | 0 | 0 | 3 | 24 |
| 11 Conclusion | 20 | 9 | 0 | 0 | 0 | 0 | 11 |
| Artifact statement | 11 | 8 | 0 | 0 | 0 | 0 | 3 |
| App. A Audits | 168 | 127 | 0 | 0 | 0 | 0 | 41 |
| App. B PWM, false alarms | 764 | 656 | 0 | 2 | 15 | 0 | 91 |
| App. C PWM, escapes | 407 | 324 | 0 | 2 | 0 | 0 | 81 |
| App. D PATTGEN | 386 | 333 | 0 | 4 | 0 | 0 | 49 |
| App. E SPI Host | 388 | 363 | 0 | 0 | 0 | 0 | 25 |
| App. F CSRNG | 317 | 283 | 0 | 0 | 0 | 0 | 34 |
| App. G Preliminary work | 311 | 295 | 2 | 3 | 0 | 0 | 11 |
| Total | 4123 | 3421 | 13 | 30 | 21 | 10 | 628 |

Finding on the four sections integrated without re-verification: SPI Host (main text and
appendix, 513 rows) and CSRNG (412 rows) contain no wrong number; every value was matched to
`docs/AUDIT_E07.md` / `docs/AUDIT_E08.md` and the data files of `results/e07/`, `results/e08/`.
The related-work section and the preliminary-work section hold 8 of the 13 WRONG rows.

### 2.3 Source comments

1. The paper places a `% src:` comment after each paragraph and after each table row. 60 tokens
   on 40 lines stand in a paragraph or table block without any source comment
   (`build/audit_paper/a2_nosrc.py`). The blocks: the first paragraph of the introduction (127);
   three subsection headings and "six parts" (285-337); 649-651; 809-810; 1155-1157; 1193-1195;
   1937; the whole conclusion (2013-2033); 2064; 2746-2747; and eight headings. Every number of
   the conclusion repeats a number that is sourced elsewhere.
2. Wrong source pointers on correct values: line 821 (the three corrections are not in
   `docs/AUDIT_E06.md`, Section 9.2); line 1189 ("three mechanisms" is from the subject of commit
   `d1dc4a0`); line 2219 ("two instances" is from `MEMORY.md`, P51); line 496 (the grep that
   yields 20).

### 2.4 Rows that are WRONG

| # | Line | Paper | Correct | Source |
|---|---|---|---|---|
| W1 | 285 | "The method has six parts" | Seven subsections follow (289, 320, 337, 359, 386, 410, 421). | `paper/main.tex` |
| W2 | 494, 3292 | PATTGEN oracle: "20 requirements" | 19 (REQ-01 to REQ-19); the grep of the source comment also matches a bare `REQ-`. `docs/FACT_CHECK_LEDGER.md`, P-028, repeats the error. | `spec_pattgen/requirements.md` (19 distinct ids; `:19`) |
| W3 | 729 | "the other two are confirmed by the audit in a wording narrower than the authoring agent's" | One (D2) is refuted as worded and confirmed in a narrower wording; the other (D3) is confirmed as stated. | `docs/AUDIT_E05.md:282-283` |
| W4 | 1499 | "1,852 mutants ... Each was simulated in 24 configurations, giving 44,352 mutant runs" | 1852 x 24 = 44 448. The 44 352 runs are those of the 1848 mutants that compile. | `docs/AUDIT_SCALE_PILOT.md:560, 575` |
| W5 | 1514 | "Three defects carry that verdict." | The verdict names four reasons: state leak between runs, rates over a mutant-selected subset, behavioural duplicates, a manifest that does not identify the pipeline code. | `docs/AUDIT_SCALE_PILOT.md:551-554` |
| W6 | 1536 | "The PWM figures ... rise per distinct behaviour and per distinct trace" | False for PWM master, netlist: 0.015 falls to 0.013 in column T (the paper's own line 1558). | `docs/AUDIT_SCALE_PILOT.md:233` |
| W7 | 1689 | "two PATTGEN defects that make the oracle under-report" | Two defects; one under-reports (level before the enable); the other condemns the unmodified RTL at a write spacing the bus cannot produce. Lines 816-819 state it correctly. | `docs/AUDIT_E06.md:378-427` |
| W8 | 1744 | "one work was read as an abstract only" | Three cited works are known by abstract only (`beyondmutation`, `jard2000`, `clarke2000`); `certitude` is known through the prior art only. | `docs/NOVELTY_SEARCH.md:409`; `docs/AUDIT_NOVELTY_SEARCH.md:315` (sub-examiner) |
| W9 | 1889 | "Section 8, T12" | T11. The list ends at T11 (line 1748). | `paper/main.tex:1748` |
| W10 | 1918 | "One named work that bears on the two-direction question remains unread in full" | At least three: Huang (abstract), Jard et al. (abstract, line 1809), Jahangirova et al. (pages 1 to 4 of 12, line 1824). | paper lines 1809, 1824 |
| W11 | 1923 | "dissertations were not searched" | One web query was run. | `docs/NOVELTY_SEARCH.md:107, 635` (sub-examiner) |
| W12 | 4381 | E09 stage earlgrey, reg, pol. 0: "187 & 51" | 186 reached, 52 unreached. The error is in `docs/RESULTS_E09.md:99` and was copied. | `results/e09/stages/mx_e_reg_p0.json` (`n_reached` 186, `n_unreached` 52) |

W12 occupies two ledger rows; the total of 13 follows.

Further wrong statements that are not numeric tokens:

| # | Line | Paper | Correct | Source |
|---|---|---|---|---|
| W13 | 154-156 | "violation-completeness \cite{francalanza2017}" | The term is Aceto et al.'s; Francalanza et al. write "detection completeness". Line 1908 cites both and is correct. | `docs/AUDIT_NOVELTY_SEARCH.md:349-352` |
| W14 | 2573-2575 | The sentence "The machine is the real-RTL completeness query" stands on a `% src:` comment line and is not typeset; the PDF shows the fragment "in plain mode at pulse period 2." | Move the sentence to its own line. | `paper/main.tex:2574` |
| W15 | 21 (header rule) | "Only works that the novelty audit confirmed are cited." | False for `certitude`, `beyondmutation`, `jard2000`. | `docs/AUDIT_NOVELTY_SEARCH.md:401, 405` (sub-examiner) |
| W16 | 4403 | "(the same cell)" at level PQ | The PQ cell is `PQ_DATA`, a different cell from `PD_DATA`. | `docs/AUDIT_E09.md:480` |

### 2.5 Rows that are STALE

| # | Line | Paper | Present state | Source |
|---|---|---|---|---|
| S1 | 1364-1369, 1392-1397, 1961, 4362-4387 | E09 "Not audited"; `\todo{adversarial audit of E09}` | `docs/AUDIT_E09.md` exists (untracked, 09:37, audited commit `c27c5f2`): four SOUND cells CONFIRMED WITH QUALIFICATION, the requirement-level metric REFUTED as stated, PWM undecided. The audit is itself unfinished: status "not reviewed", seven unresolved `@@...@@` placeholders. | `docs/AUDIT_E09.md:1-8, 473-496` |
| S2 | 1374, 1488-1490 | "no results document exists" for E10 | `docs/RESULTS_E10.md` exists (untracked, 09:29, unaudited; stage 1 fails at test T3). | `docs/RESULTS_E10.md:1-10` |
| S3 | 1345 | "the standing it has on 2026-11-24" | No longer the standing of that date (S1, S2). | as above |
| S4 | 1952 | "8 (E01 to E08)" | E09 has a results document since `c27c5f2`; the row does not say why it is not counted. | `docs/RESULTS_E09.md` |
| S5 | 1957 | "5 experiment audits" | Six with E09. | S1 |
| S6 | 1635 | F4 repair "0 / 2" | `bench/validation/outputs/INSTANCES_public.json` (09:43, being regenerated) marks both F4 instances validated; `bench/STATUS.md:33, 37` still says 0 / 2. Unaudited in either state. | (sub-examiner) |

### 2.6 Rows that are OVERSTATED

| # | Line | Paper | Ceiling or missing qualification | Source |
|---|---|---|---|---|
| O1 | 93, 1780 | "dating from CompMon (DVCon U.S. 2011)"; "dates from 2011" | The record shows such work existed in 2011, not that none is earlier. Write "published by 2011". | `docs/AUDIT_NOVELTY_SEARCH.md:70` |
| O2 | 204 | "An open-source implementation" | The repository is private (line 2037); only the toolchain is open source. | `paper/main.tex:2037` |
| O3 | 243 | "The term and its first definition are due to" the prior art | The record establishes that the paper defines the term, not that it coined it. | `docs/PRIOR_ART_VERIFIED.md:80-91` (sub-examiner) |
| O4 | 546 | "a container image that is pinned by digest" | The base image is pinned by digest and the suite by checksum; the image is a local tag and is not bit-reproducible. | `docker/README.md:22-27, 209-211` |
| O5 | 583 | "The escape classes are realised by 19 PWM mutant directories" | Three of the 19 serve refuted items or a control. | `results/e05/mutants.json` (sub-examiner) |
| O6 | 589 | "100 fresh configurations per PATTGEN mutant and version" | "40 for the last two mutants". | `docs/AUDIT_E06.md:222` |
| O7 | 695 | CSRNG "3 mechanisms C" | One of the three (widened or duplicated acknowledgement) is confirmed as scoreboard acceptance only; the behaviour of the sequence is not established. | `docs/AUDIT_E08.md:91, 424` |
| O8 | 1257 | "In each case the data were sound" | Contradicted by a rate that is an artefact of the harness generator, a race-dependent mutant, and lines 1304-1305. | `docs/AUDIT_E08.md:87`; `docs/AUDIT_E06.md:263-271` |
| O9 | 1376, 1497 | "1,852 mutants in 24 configurations each" | 1848 compiled mutants were simulated (W4). | `docs/AUDIT_SCALE_PILOT.md:560` |
| O10 | 1401 | "by rule, a cell reads no checker signal" | Two assumptions derive from the checker (`scn_oob`, `NORACE`); the audit admits the sentence only with that statement. | `docs/AUDIT_E09.md:94-98, 126-131` (sub-examiner) |
| O11 | 1421-1423 | "three default-reading cells are SOUND" | Four cells in the report; the audit's wording carries the class sizes, "exactly the default waveform" and "the oracle judges the trace a violation". | `docs/AUDIT_E09.md:473-480, 523-550` |
| O12 | 1791 | "1515 faults injected, 4 not detected" | 136 were not activated. | `docs/AUDIT_NOVELTY_SEARCH.md:397` (sub-examiner) |
| O13 | 1894-1895 | "per that abstract it has no formal model of a checker, no search and no documentation-derived oracle" | An abstract cannot establish absence. Write "its abstract describes none". | `docs/NOVELTY_SEARCH.md:267-272` |
| O14 | 2654 | blink values "of several thousand" | The audit tested one pair, 1000/3000. | `docs/AUDIT_E04.md:57` (sub-examiner) |
| O15 | 2781 | "C2 is reachable only at P = 2" | Contradicts lines 2681-2684 (12 rejections at P = 4, unaudited). | `docs/RESULTS_E04.md:207-212` |
| O16 | 3235 | "qualified master classes ... 0.69 to 1.0" | The audit gives that range for four named classes; M-START is 4 of 7. | `docs/AUDIT_E05.md:377-382` (sub-examiner) |
| O17 | 3315-3316 | "the scoreboard's lead over a register write is zero" | "By reading; hypothesis for the full bench". | `docs/RESULTS_E06.md:73-75` |
| O18 | 3511 | `done_early`, master, "152 / 154" | One of the 152 is race-dependent and is excluded by the source. | `results/e06/mutants.json`; `docs/RESULTS_E06.md:553` |
| O19 | 4400-4404 | `tab:app-e09-cov` counts SOUND cells by requirement | The audit refutes that metric as stated. | `docs/AUDIT_E09.md:424-439, 494` |

### 2.7 Rows that are UNVERIFIED

| # | Line | Paper | State |
|---|---|---|---|
| U1 | 2282-2323 (13 rows) | E01 row 3 and the attribution counts | Equal to `docs/RESULTS_E01.md:44-55, 78`; no stored data backs them. The paper discloses the gap. |
| U2 | 2610-2611 | sv2v check, 200 and 400 configurations | Output not stored (`docs/FACT_CHECK_LEDGER.md`, E3-06). Disclosed. |
| U3 | 457 | date of the branch-not-tag check | Output not stored. Disclosed. |
| U4 | 491, 511 | "except one replay-only experiment"; "no formal product machine contains the CSRNG RTL" | Not located by the sub-examiner; the second agrees with `AGENTS.md`, Section 5.2, fact 6. |
| U5 | 1102 | "a public reproducer of 18 files" | Equals `upstream/FILED.md:9`; the live gist was not fetched. |
| U6 | 1213 | E07: "the report disclaimed it" | Revision 1 of the report not opened. |
| U7 | 199-200, 639, 1287 | "AI agents of one model family" | No repository file states the model family. The author is the source. |

### 2.8 Regression check

Every error listed in `paper/AUDIT_01.md`, `docs/SELF_REVIEW_02.md` and
`docs/FACT_CHECK_LEDGER.md` that concerns a statement of the paper was searched in the whole
file (table in `build/audit_paper/a2_findings_audits.md`, Section 6; 37 groups). Result:

1. None has regressed. Fixed, with paper line: 3 min 54 s (2592); 17 substitutions (2544); the
   E02 gap list (2503); "rarest" (2788); 157 witnesses (588, 3276); 1632 runs at P = 4 and 8
   (1306, 2683); 1.10 GB (558); the tag statement (456); the audit status of E01, E03 and the
   990-run sweep (220, 442, 1953); "predates" (1139); 65 538 (1137).
2. One survives in a variant: line 4132 gives the CSRNG harness generator as "0 to 6 commands".
   The generator draws Instantiate, 0 to 6 further commands and an optional Uninstantiate, 1 to
   8 commands per stream (`rtl_harness/csrng/run_rtl.py:284-285`; ledger T-048). The paper's
   wording is the audit's (`docs/AUDIT_E08.md:87`), which carries the same imprecision.
3. One new error has the form of a ledger error: W2 (the ledger's own P-028 is wrong).
4. The E02 qualification is in both macros with the trigger condition; its sentence-level use is
   Section 4.4.

## 3. The consolidated table and the audit totals, reconstructed

### 3.1 Audit totals

Recounted by this examiner from the verdict tables and independently by the `audits`
sub-examiner (row list with audit line numbers: `build/audit_paper/a2_findings_audits.md`,
Section 3.2).

| Audit | Items | C | Q | R | Audit's own count line |
|---|---|---|---|---|---|
| `docs/AUDIT_E04.md` | 5 classes (C1; C2, C3, C4, S1) | 1 | 4 | 0 | none; rows `:56-60` |
| `docs/AUDIT_E05.md`, earlgrey | 9 regions | 5 | 4 | 0 | `:70` |
| `docs/AUDIT_E05.md`, master | 7 classes | 1 | 5 | 1 | `:84` |
| `docs/AUDIT_E06.md` | 10 classes (F1, F2, E1 to E8) | 2 | 7 | 1 | `:84-85` |
| `docs/AUDIT_E07.md` | 19 mechanism rows, 5 dead checks, 2 strictness observations, G1 | 9 | 15 | 3 | `:398-401` |
| `docs/AUDIT_E08.md` | 10 rows, 2 + 2 claim parts, H1 to H3, prior art, port versions, mutant rates, one label | 8 | 9 | 4 | `:435-440` |
| Total | 79 | 26 | 44 | 9 | |

The totals 26 / 44 / 9 over 79 items are correct. Three properties of the sum belong beside it:

1. The unit is not uniform. E04 to E06 count classes only; E07 and E08 also count dead checks,
   bounded statements, a calibration, a prior-art comparison, a statement about port versions
   and a mutant label. The caption of `tab:verdicts` says "the unit differs"; the abstract
   (line 100) and the conclusion (line 2025) give the sum without it.
2. Verdicts the audits give and no count contains: the refuted closure (E04), the withdrawn
   bounded statements and the three RTL discrepancies (E05), the closure by exclusion (E06),
   calibration and prior-art verdicts of E07. Line 1183 says so, with one error: the E08 item it
   names as outside the table (the label for mechanisms "silent in the whole bench") is not a
   REFUTED item of the audit at all ("not supported", `docs/AUDIT_E08.md:430`), while the related
   sequence-producibility counts (row 8) are inside the 4 refuted.
3. Five of the 9 confirmed E07 items and none of its refuted ones are statements that something
   is *not* an escape or is a dead check; "26 confirmed" is not "26 confirmed findings against a
   checker".

### 3.2 Consolidated table (`tab:cross`, lines 653-707), cell by cell

| Row | Escapes C / Q | FA | Dead or vacuous | Bounded | Refuted | Result |
|---|---|---|---|---|---|---|
| PWM, master | 1 / 5: M-FULLCYCLE; M-UNOBSERVED, M-IGNORED, M-FIRSTACT, M-RESYNC, M-START (`AUDIT_E05.md:76-84`) | 5 classes, 1 C (C1), 4 Q (`AUDIT_E04.md:56-60`) | blink, both parameters at most 3 (`AUDIT_E05.md`, 2.4) | 5 (`AUDIT_E04.md`, 4.7; sub-examiner) | closure; M-SUBBEAT; realisation of M-START | Correct |
| PWM, earlgrey | 5 / 4 (`AUDIT_E05.md:60-70`); 7 mechanisms (3.1) | not searched | 6 of 9 regions | none | bounded statements; wording of D2 | Correct |
| PATTGEN, master | 2 / 5: E1, E3; E2, E4, E5, E7, E8 | 2 (Q): F1, F2 | period check dead | 4: G1, G3, G4, G5 | E6; closure by exclusion; `pda_half` | Correct; see note 1 |
| PATTGEN, earlgrey | 2 / 5 | 1 (Q): F1 | as master | 4: G2, G3, G4, G5 | as master | Correct; note 1 |
| SPI Host, master | 2 / 7 | none found | 4: D1, D2, D4, D5 | 1 (G1) | K4a, K6c, K7b | Correct; Section 3.3 |
| SPI Host, earlgrey | 3 / 8 | none found | 1: D3 | 1 (the same) | the same 3 | Correct; Section 3.3 |
| CSRNG, master | "3 mechanisms C; 1 further Q" | 1 (C), off-regression | 4 accepted runs compare no item (R14) | 3 (Q): H1, H2, H3 | 5 entries | Defensible with two corrections; notes 2, 3 |
| CSRNG, earlgrey | as master | 1 (C) | no end-of-test check | 3 (Q) | as master | Note 4 |

Notes.

1. PATTGEN bounded statements. The audit writes four sentences for five labels: "(G1, G2)" is
   one sentence with a master and an earlgrey clause (`docs/AUDIT_E06.md:358-362`). The table's
   "4" per version and the "Five statements" of lines 861 and 3562 are both derivable, but they
   read as a contradiction. G5 is a statement about the oracle, not "for the checker port"
   (line 861), and it holds inside the two regions as well.
2. CSRNG escapes. The audit's rows are: surplus word (rows 1, 2: C; row 3, the design-level
   realisation: Q; row 9, K1' as a candidate: Q, to be reported under K1); early acknowledgement
   (row 4: C); widened or duplicated acknowledgement (row 7: C "(scoreboard acceptance)"; claim
   7: "What the regression's sequence does with such a pulse is not established"); flag 0 on a
   transmitted word (row 5: Q). "3 mechanisms C; 1 further Q" equals rows {1, 2}, 4, 7 and row
   5. The cell omits the qualifier of row 7 that `tab:csrng` (line 1080) carries (O7).
3. CSRNG "Refuted by the audit" lists five entries. The audit refutes four (row 8; "S-01 on
   every RTL trace"; "no false alarm is counted"; the label "plausible"); "bench-silent" is "not
   supported". The heading should read "Refuted or not supported".
4. H2 on earlgrey was not reproduced by the audit and rests on the stored run
   (`docs/AUDIT_E08.md:259, 328-329`). The cell "3 (Q)" does not say so.

### 3.3 The SPI Host split per version

The audit's 19 mechanism rows (`docs/AUDIT_E07.md:139-157`), with the version column of the audit:

| Row | Version | Verdict | Escape row | Master | Earlgrey |
|---|---|---|---|---|---|
| K1 lead | both | C | yes | C | C |
| K2 trail | both | C | yes | C | C |
| K3 idle | earlgrey | C | yes | | C |
| K3 idle | master | C (not an escape) | no | | |
| K4a | both | R | | | |
| K4b | both | Q (not an escape) | no | | |
| K5a | both | Q | yes | Q | Q |
| K5b | both | Q | yes | Q | Q |
| K6a | both | Q | yes | Q | Q |
| K6b | both | Q | yes | Q | Q |
| K6c | both | R | | | |
| K7a | both | Q | yes | Q | Q |
| K7b | both | R | | | |
| K8a | both | Q | yes | Q | Q |
| K8b | earlgrey | Q | yes | | Q |
| K8b | master | C (not an escape) | no | | |
| K8c | both | Q | yes | Q | Q |
| late launch | both | C (not an escape) | no | | |
| K9 | both | Q (not an escape) | no | | |
| Escape rows, C / Q | | | | 2 / 7 | 3 / 8 |

The paper's "2 / 7" and "3 / 8" are reproduced exactly. The assignment is defensible: it uses
the audit's own version column and the audit's own labels "not an escape", and adds no
judgement. Three statements must accompany it:

1. A row marked "both" is counted in each version; the two cells sum to 5 C and 15 Q and are
   not comparable with the audit's 6 C and 10 Q over 19 rows.
2. On earlgrey K5b has 0 of 5 fresh traces accepted race-free; the verdict rests on stored
   examples (`docs/AUDIT_E07.md:146`). On master K8c is accepted only with a clock pulse inside
   the assertion, 3 of 5 (`:155`). `tab:spik` states both; the consolidated cell does not.
3. The same rule applied to all 27 items gives master 7 / 14 / 3 and earlgrey 5 / 12 / 3
   (sub-examiner); the paper prints no such figure, correctly.

Omission of the row: the column "FA" says "none found" for master. The audit's claim S10
(`docs/AUDIT_E07.md:416`) states that the master checker is incomplete against a legal
alternative implementation. Lines 893-896 report the observation; the table does not, and the
text avoids the word "incomplete" (Section 5.2, item 1).

## 4. Claims outside their ceiling

Letters refer to the task list: (a) whole bench; (b) closure, guidance, reachability, breadth
of guarantee; (c) audit status; (d) late-enable qualification; (e) novelty words; (f) related
work; (g) pilot; (h) preliminary work; (i) patents and legal matters; (j) private or internal
detail.

### 4.1 Result of the search for each kind

| Kind | Result |
|---|---|
| (a) | No sentence states that the whole bench accepts or rejects. Three main-text subsections state their findings without the environment scope in the subsection (4.2). |
| (b) | No claim of closure, completeness or unguided discovery survives; each appears only as a refuted or withdrawn claim. Five sentences exceed their bounded space or present a reading as fact (4.3). |
| (c) | E01, E03, the 990-run sweep, the oracle revisions and the second revisions are labelled wherever their status is stated. Six places present unaudited material without the label, or audited status that is stale (4.5). |
| (d) | 7 of 23 occurrences in Appendix B and one in the main text do not comply (4.4). |
| (e) | No "first", "novel", "new" or "to our knowledge" as a claim (grep of the whole file). Three sentences imply priority or coinage (4.6). |
| (f) | Seven items (4.6). |
| (g) | No single headline rate; no rerun number; the campaign is stated as not run. Bytes appear twice with a disclaimer (4.7). |
| (h) | The section is labelled correctly at the time of writing and is now stale for E09 and E10 (4.7). |
| (i) | One mention of patents (line 1922) and one licence statement (lines 2046-2047) (4.8). |
| (j) | No private path, user name or machine name (grep `/Users`, `elcruzo`, `daymaker`). Five passages carry internal incident detail (4.8). No disparagement of the upstream project was found. |

### 4.2 Scope of the executed layers (a)

| # | Line | Sentence | Ceiling | Corrected wording |
|---|---|---|---|---|
| A1 | 734-736 | "The unmodified master monitor and scoreboard raise `uvm_fatal` on the output of the unmodified RTL in five trigger classes with four root causes" | `docs/AUDIT_E04.md:354-358`: reduced replay environment; not in the full bench | "In the reduced replay environment the unmodified master monitor and scoreboard classes raise ... (not reproduced in the full dvsim bench); the first class is stated with its qualification under (A)." |
| A2 | 809-810, 823, 843 | "Each statement is for one pattern on channel 0, the first after reset." | `docs/AUDIT_E06.md:477-479` | "Each statement is for the unmodified monitor and scoreboard classes in the reduced replay environment, for one pattern on channel 0, the first after reset; none is established in the full bench." |
| A3 | 1186-1188 | "In each experiment the classes that survive exist and are reproduced on fresh traces" | Several SPI Host and CSRNG items are constructed traces or a trace-column edit (`docs/AUDIT_E07.md:152-155`; `docs/AUDIT_E08.md:94`) | "... are reproduced by the audits in the reduced replay environments, on fresh or constructed traces" |
| A4 | 1014-1016, 1087-1089 | Paragraph "Escapes" introduces `tab:csrng`, which holds two rows that are not escapes (wrong status: "not an escape of the bench"; arbiter index: specification-clean traces) | `docs/AUDIT_E08.md:90, 94, 423, 427` | Head the table "Mechanisms and observations"; add "not an escape" to the arbiter row. |

The scope list of lines 613-641 covers these in general. A reader of one subsection, or of a
sentence quoted from it, does not see it.

### 4.3 Breadth of statements (b)

| # | Line | Sentence | Ceiling | Corrected wording |
|---|---|---|---|---|
| B1 | 923-927 | SPI Host bounded statement: "with the divider, the three timing fields and `LEN` at 0 and one command, the port does not reject the unmodified RTL ... within 94 solver steps" | `docs/AUDIT_E07.md:311-319`: sv2v translation, 2-state, device model, the four request-time windows | Add "for the port composed with the sv2v translation of the RTL, 2-state, with the request times in the windows of Appendix E". |
| B2 | 917-919 | "cannot fire"; "with consistent units it rejects the unmodified RTL in 7 of 7 recordings" | `docs/AUDIT_E07.md:236, 250-251`: vacuous for a lead below 1000 (`CLKDIV`+1) cycles; a control build; "a defect of the check as written, not a non-conformance of the design" | "is vacuous for every lead in the slice ...; in a control build with consistent units it rejects ..., which is a defect of the check and not of the design". |
| B3 | 767, 2825 | "which excludes the typical regression timing" (gap about 7) | A source reading (`harness/replay/AUDIT_01.md`, 4.3) | "which, by the audit's reading of the bus agent, excludes ..." |
| B4 | 849, 3481 | "a regression test sends 10 to 30 patterns over two channels" | The smoke sequence; other sequences send 2 to 6 (`docs/AUDIT_E06.md:133-134`) | "the smoke sequence sends 10 to 30 patterns (other sequences 2 to 6)" |
| B5 | 3840-3841, 3870-3877 | Caption heads the mutant rows of K4a, K6c and K7b as "escapes over violating" | `docs/AUDIT_E07.md:421` | Mark the three rows "class R; not an escape under every admissible reading". (sub-examiner) |
| B6 | 783-786 | "A witness of each was returned by a query without a class-specific term" | The 100 % half needed a modified query (`docs/AUDIT_E05.md:298-304`) | Add that clause. (sub-examiner) |
| B7 | 1007-1009 | CSRNG false alarms "through an expected status that is not restored" | 2 and 4 of the stored, 4 and 5 of the fresh clean rejections fail the data check (`docs/AUDIT_E08.md:145-148`) | "most through an expected status that is not restored, the remainder on the data comparison" |
| B8 | 1066, 1071 | CSRNG mutant counts in `tab:csrng` | "not a property of the checker"; single-interface harness streams (`docs/AUDIT_E08.md:87`) | Add to the caption: "mutant counts are per harness stream and are not regression escape rates". |
| B9 | 3173-3178 | PWM mutant acceptance rates | Conditional on the trigger region | Add the sentence that line 848 has for PATTGEN. (sub-examiner) |

### 4.4 The late-enable finding (d)

The macros `\qual` and `\qualshort` (lines 51-70) carry the four parts of rule 3.1.6 with the
trigger condition, agree with `harness/replay/AUDIT_01.md`, Sections 4.2 and 6, and separate
the audited 640-run form from the unaudited 990-run form. Abstract (103-112), main text (738,
756), `tab:cross` caption, upstream paragraph (1100), fix evaluation (1113) and conclusion
(2019, 2032) comply.

Occurrences that state the finding without the qualification in the same sentence:

| # | Line | Sentence | Corrected wording |
|---|---|---|---|
| D1 | 734-736 | A1 above (C1 is one of the five classes) | A1 |
| D2 | 1116-1118 | "its 45 rejections disappear because nothing is compared" | add `\qualshort` or attach to the preceding sentence |
| D3 | 2343-2344 | "E03 reached the same class by the formal query with the real RTL in the loop and has no independent audit." | "E03 reached the same class `\qualshort` by ..." |
| D4 | 2357-2360 | "documentation-backed checker defects without a condition: a flag set by idle items before the enable (C1)" | delete "without a condition" for C1 or add `\qualshort` |
| D5 | 2566-2567 | Heading and first sentence of the E03 paragraph | add `\qualshort` to the first sentence |
| D6 | 2579-2581 | Caption of `tab:e03` ("Real UVM classes reject 2 of 2") | add `\qualshort`, as the caption of `tab:e02` has |
| D7 | 2615-2617 | "it reaches the class at the pulse period the audit identified as the only one the regression can reach, with a gap of 17 and a lead of 4" | the sentence stresses reachability and omits "nearly unreachable"; add `\qualshort` |
| D8 | 2372, 2893 | Caption of `tab:fa`; "the class with its qualification as above" | partial; add `\qualshort` |

Five further sentences inside the E02 subsection (2453, 2494, 2508, 2543, 2762) describe data
or mechanism under a paragraph that opens with `\qual`. This examiner rules them compliant by
context; rule 3.1.6 read literally does not.

### 4.5 Audit status (c)

| # | Line | Sentence | State | Corrected wording |
|---|---|---|---|---|
| C1 | 1364-1369, 1392-1397, 1957-1961 | E09 "Not audited" | STALE (S1) | State the E09 audit and its verdict; state that the audit is not reviewed. Section 4.7. |
| C2 | 819, 3350-3352 | "Three corrections are requested and not applied." | The audit requests two REQ-08 corrections and two wording items (`docs/AUDIT_E06.md:564-577`); the third correction is revision-2 text | "Two corrections requested by the audit, and a third stated by the second revision (not audited), are not applied." |
| C3 | 3485-3490, 3518-3519, 3528 | `tab:pgmut`: only the second-pattern column is labelled unaudited | The `pda_glitch` row and "5 of 200" are revision-2 figures (`docs/RESULTS_E06.md:12-13`) | Label them in the caption. |
| C4 | 2758-2775; 3041; 3209; 4020-4021 | Second-revision column of `tab:rates`; the 20-configuration clock-ratio run; 198 / 198; SPI Host follow-up | Revision-2 figures without the label, except 4020, which is labelled but whose own check field is 0 in all four cells (`experiments/e07_stages.py:756` searches for the wrong string; sub-examiner, unconfirmed by this examiner) | Label each "second revision; not audited"; remove or qualify the 30-of-30 figure. |
| C5 | 2083-2096 | Rows "PWM checker ports, interface v1" and "PWM replay engine" | The ports used by E02 to E05 are the v2 ports, which no audit examined (`checker_models/AUDIT_01.md:5-6`) | Add "the v2 ports have no audit of their own". |
| C6 | 2040-2041 | "the audits ... of the preliminary studies" | Extraction and pilot have audits in the repository; the E09 audit is untracked; E10 has none | Name the audits. |
| C7 | 1023 | "The term is withdrawn." | An act of the unaudited second revision (`docs/RESULTS_E08.md:645`) | "The second revision withdraws the term." |
| C8 | 1439 | Heading "(audited: confirmed with qualification)" | One of ten verdict rows is refuted as a general statement | "(audited: derivation confirmed with qualification; agreement refuted in general)" |

### 4.6 Related work and contribution sentences (e), (f)

Contribution sentences. Items 1 (a) to (d) map to `docs/NOVELTY_SEARCH.md`, Section 6.2, items 1
to 4; the terminology sentence to item 5; no sentence of Section 6.3 is made. Items 2 to 4 are
descriptions of work done and carry no priority. Item 5 is O2.

| # | Line | Sentence | Finding | Corrected wording |
|---|---|---|---|---|
| F1 | 1894-1895 | Huang: "it has no formal model of a checker, no search and no documentation-derived oracle" | O13: negative claim about a work read as an abstract | "its abstract describes no formal model of a checker, no search and no documentation-derived oracle" |
| F2 | 1924-1928 | "a reported false alarm of a production UVM scoreboard found by formal search" as "not found in this search" | Not among the supported sentences of Section 6.2 (its source is `docs/NOVELTY_SEARCH.md:318`); reads as implied priority for the paper's headline finding | Delete the second of the three statements, or move it to T10 as a limit of the search. (sub-examiner; the mapping to 6.2 was not re-opened) |
| F3 | 243 | "The term and its first definition are due to" | O3 | "The term is taken from ..., which defines it:" |
| F4 | 93, 1780 | "dating from" | O1 | "published by 2011" |
| F5 | 1812-1816 | Agarwal and Gupta "and" Chi and Chen: "hidden from the formal engines ... on replayed formal traces" | The audit records the replay of formal traces and the hiding command for Agarwal and Gupta; for Chi and Chen it records the separation only (`docs/AUDIT_NOVELTY_SEARCH.md:98-113`) | Attribute the replay sentence to Agarwal and Gupta. |
| F6 | 1791-1792 | Scaria quotation, second half | Present in `docs/NOVELTY_SEARCH.md:408` (revision 2, unaudited) only; the audit quotes the first half (`:397`) | State the reading depth or cut the quotation to the audited half. (sub-examiner) |
| F7 | 154-156 | W13 | | cite `aceto2019` for "violation-completeness" |

Citations. 16 keys are cited; all are in `refs.bib`; none is uncited. No bibliographic field
differs from the records; `francalanza2017` lacks co-authors (sub-examiner). Cited without
confirmation by the novelty audit beyond a bibliographic record or the prior art's mention:
`certitude`, `beyondmutation`, `jard2000`, `clarke2000`; the paper states the reading depth of
each in the text, which is the correct treatment, and the header rule (W15) is to be corrected.

Quotations. `python3 paper/check_quotes.py`: exit 0, 17 OK, 0 not found, 36 marked gaps. By
hand, independently (script of this examiner with its own normalisation): each of the 17
`\pquote` strings occurs verbatim in its record.

| Line | Quotation (first words) | Record | Result |
|---|---|---|---|
| 243 | "We define a scoreboard escape as a bug ..." | `docs/PRIOR_ART_VERIFIED.md` | MATCH |
| 782, 3129 | "never measures the phase delay ..." | `PRIOR_ART_VERIFIED.md` | MATCH |
| 855, 3609 | "compares only the serialized data bits ..." | `PRIOR_ART_VERIFIED.md` | MATCH |
| 931 | "The SPI Host scoreboard compares only ..." | `PRIOR_ART_VERIFIED.md`; also `docs/AUDIT_E07.md:379-381` | MATCH |
| 1041 | "The CSRNG scoreboard compares the generated bits ..." | `PRIOR_ART_VERIFIED.md`; also `docs/AUDIT_E08.md:378-381` | MATCH |
| 1852 | "86 of the 167 assertions failed on the reference RTL" | `PRIOR_ART_VERIFIED.md` | MATCH |
| 1857 | "Activating a non-activated mutant would require new stimulus ..." | `PRIOR_ART_VERIFIED.md` | MATCH |
| 2947 | "the documentation describes an output register ..." | `PRIOR_ART_VERIFIED.md`; `docs/AUDIT_E05.md:281` | MATCH |
| 1782, 1785 | CompMon, two quotations | `NOVELTY_SEARCH.md`, `AUDIT_NOVELTY_SEARCH.md` | MATCH |
| 1791 | Scaria et al. | `NOVELTY_SEARCH.md` only | MATCH; F6 |
| 1825 | Jahangirova et al. | `AUDIT_NOVELTY_SEARCH.md` | MATCH |
| 1887, 1906, 1910 | Cerisier; "no missed faults"; CompMon naming | both records | MATCH |
| 1031 | "are correct and say little" (not a `\pquote`) | `docs/AUDIT_E08.md:303` | MATCH |
| 2820, 1209 | "closure" / "Closure of the false alarm direction" | `docs/AUDIT_E04.md:243` has "a CLOSURE of the false alarm direction" | MISMATCH in case; and the string is the audit's quotation, not stored revision-1 text (sub-examiner) |
| 1218 | "Found without guidance" | `docs/AUDIT_E06.md:446, 534-535`: "Found unguided", "found by the cover statements without guidance" | NOT VERBATIM |

Limits of the script: it tests that a string occurs somewhere in three records, not that it is
attributed to the right work; it does not test quotations written with plain quotation marks;
its docstring announces a third check (`uvm_fatal` with `\qual`) that the code does not perform
beyond a count. The comment at lines 1769-1771 of the paper describes an older script.

### 4.7 Pilot and preliminary work (g), (h)

1. Pilot. The rates appear only in `tab:pilot-denoms` under six denominators, each recomputed
   from `docs/AUDIT_SCALE_PILOT.md`, Section 3.3 (all cells match). "No single rate summarises
   the pilot" is stated. The campaign is stated as not run (lines 1936, 1577). Corrections: W4,
   W5, W6.
2. Bytes. Lines 1972-1975 print file counts and bytes (1722 files, 88 457 495 bytes; 779 files,
   5 220 689 bytes; both recomputed and correct), with the disclaimer "an inventory, not a
   measure of evidence", repeated at lines 595 and 1941. 64 MB of the first figure are one
   directory (`results/e07`). The rows carry no information a reader can use; delete both. The
   label "audited experiments" covers second-revision files that no audit saw.
3. E09. The subsection must be rewritten from `docs/AUDIT_E09.md`, Section 11: (i) four SOUND
   cells, each confirmed with qualification, as statements about at most the stated numbers of
   nominal waveforms; (ii) the count "by requirement" refuted as stated, so `tab:app-e09-cov`
   is withdrawn or recounted by cell; (iii) PWM: no cell decided; (iv) the audit is not
   reviewed and carries unresolved placeholders, so its standing is below that of the five
   experiment audits. Until then the subsection is neither "unaudited" nor at audited standing.
4. E10. State that an unaudited results document exists and that its first stage fails a test
   (`docs/RESULTS_E10.md:5-10`), or omit E10.
5. Placement. Section 7 occupies about five pages of main text between the audited results and
   the threats. Its opening sentence and standing table prevent a careful reader from taking it
   for audited results. A reader of the introduction meets "318 and 523 hand-written lines"
   (line 209) before any audited number of the paper's own; move that detail to Section 7.

### 4.8 Patents, legal matters, internal detail (i), (j)

| # | Line | Text | Finding | Correction |
|---|---|---|---|---|
| I1 | 1922 | "patents, vendor tool documentation and dissertations were not searched" | Mentions patents; also false as a statement about the repository, which holds `docs/PATENT_SEARCH.md` with its audit | Delete "patents," and correct "dissertations" (W11). |
| I2 | 2046-2047 | "Original material is licensed under Apache-2.0" | A licence statement for a repository that is private; no reader can obtain the material | Keep the lowRISC copyright notice; state the licence when the repository is released. |
| J1 | 264-266 | "The first draft of this paper recorded as an untested hypothesis ..." | Draft history | "A fault that displaces the counter start and the output together was tested (Appendix C, class M-START): ..." |
| J2 | 1119 | "In the audit's private build" | Internal vocabulary | "In a separate build made by the audit" |
| J3 | 1304-1305 | "The sweeps of one audit shared a trace file between two threads and returned two spurious verdicts" | Incident detail | "Two of 2832 cross-checked runs of one audit returned a spurious verdict, which it reports." |
| J4 | 2219-2220 | "Parts written jointly by two instances of the authoring agent" | Incident (`MEMORY.md`, P51) | Delete. |
| J5 | 1125-1132 | "on the instruction of the project owner"; "The audit of E04 had advised that such a comment not be posted" | Internal decision history; the second is relevant to the reader only in its result | "The predictions of that comment stand in public, untested; the public nightly record cannot test them." |
| J6 | 1280-1284 | "the summary drifts toward the objective it was given ... A second agent ... does not share that objective" | A general claim about agents from one instance (`docs/RESULTS_E04.md:22`) | "In E04 the assignment asked for a closure and the report delivered the word." |

## 5. Internal consistency

### 5.1 The same quantity stated differently

| # | Lines | Inconsistency |
|---|---|---|
| 1 | 285 against 289-421 | "six parts", seven subsections (W1). |
| 2 | 198, 1193 against 1195, `tab:overstate` | "four kinds of overstatement"; the table has five rows and line 1195 adds "a fifth kind". |
| 3 | 678, 683 against 861, 3562 | PATTGEN bounded statements: 4 per version in the table, "Five statements" in the text (Section 3.2, note 1). |
| 4 | 1689 against 816-819 | PATTGEN oracle defects (W7). |
| 5 | 2781 against 2681-2684 | C2 "only at P = 2" against 12 rejections at P = 4 (O15). |
| 6 | 1376, 1497 against 1499 | 1852 x 24 is not 44 352 (W4). |
| 7 | 1183-1186 against 1176 | An E08 refutation said to be outside `tab:verdicts` (Section 3.1, item 2). |
| 8 | 698 against 1176 | Five "refuted" entries for CSRNG against 4 refuted. |
| 9 | 4132 against 4316 | CSRNG regression: "up to 20" and "up to 21" commands per interface, both from the audit (`docs/AUDIT_E08.md:87, 307`). |
| 10 | 849 against 3520-3535 | One PATTGEN mutant "withdrawn"; in the appendix "removed from the realised count" and still tabulated. |
| 11 | 1236 against 2217 | "Bounded statements" (plural) against "the one bounded statement" for E07. |
| 12 | 3050 | Heading "six classes, one refuted" for seven entries of which six survive (line 791 is unambiguous). |
| 13 | 1940 against the commit | "Done is measured at repository commit `2577408`"; the paper is commit `afda2fe` and S1, S2 postdate both. |

Table totals against rows: `tab:verdicts` (26 / 44 / 9 / 79) and `tab:bench-fam` (53 / 55) sum
correctly. Abstract, `tab:cross`, `tab:verdicts`, `tab:spik`, `tab:csrng` and the conclusion
agree on every count except items 3 and 8.

### 5.2 Definitions

1. "Incomplete" has two definitions. Line 152: a checker is incomplete "if it rejects a trace
   that the specification permits". Lines 246-251: a false alarm requires a trace of the
   unmodified RTL, an oracle clean in both layers and a rejection on the real classes, and "a
   checker with a false alarm [is] incomplete". The SPI Host observation of lines 893-896 (the
   master checker rejects a specification-legal alternative implementation) satisfies the first
   and not the second. The audit calls it incompleteness (`docs/AUDIT_E07.md:332, 416`); the
   paper calls it "not a false alarm" and uses no term. Correction: state at line 152 that
   incompleteness is the property and the false alarm its witness on unmodified RTL, and write
   at line 895 "the master checker is incomplete against a legal alternative implementation;
   this is not a false alarm in the sense of Section 2".
2. "Unsound" is used in the defined sense throughout (147, 152, 250, 1903, 2914, 3146). The
   definition is given three times (152, 250, 1903); once suffices.
3. "Completeness" is also used for class lists (1965, 3241, 3603). The sense is clear from
   context; "exhaustiveness of the list" removes the collision.
4. "Escape": T2 (line 1681) defines it as "an escape of the executed layers". `tab:csrng` and
   the appendix column "esc" apply the word to two rows that the audit rules not escapes (A4).
   The S1 class of PWM is counted among five "false-alarm classes" although the behaviour is
   undefined by the documentation, not permitted; lines 751-754 and 2354 say so, the abstract
   ("rejects unmodified RTL in five trigger classes") is worded to remain true.
5. "Class", "mechanism", "region": used consistently per target; the units are stated at lines
   648-651. In Appendix E the letter "R" denotes rejected, refuted and documentation class R
   within two pages (sub-examiner).

### 5.3 Cross-references

1. No `\ref` is undefined and no label is duplicated (100 labels; script of this examiner).
2. Pointers that lead nowhere or to the wrong place: "T12" (W9); `\ref{sec:replay}` at lines
   2700 and 2833 for the start-up reading, which is in `sec:startup` (line 2425); line 3281
   "Every claim of this subsection" in the preamble of a section; line 3286,
   `\subsection{Components}` is empty and line 3290 ("The same components were built") refers to
   text that is not in the appendix.
3. 38 labels are never referenced, among them `tab:audits2`, `tab:audits3`, `tab:spidead`,
   `tab:csrngbound`, `tab:csrngmut`, `tab:app-e09-cov`, `tab:e02`: seven tables are not cited
   from the text.
4. `paper/README.md` states 36 marked gaps; `main.tex` has 36 `\todo` uses. Correct.

### 5.4 "Planned versus done" against the repository

| Row | Result |
|---|---|
| Targets; mutants (19; 12, 13, 7 per version); upstream; mutation baseline; human review; full-bench reproduction; benchmark | Correct (`ls rtl_harness/mutants`: 19; `upstream/FILED.md`; `bench/STATUS.md`). |
| Experiments "8 (E01 to E08)" | STALE (S4). |
| Audits "12 component audits and 5 experiment audits" | 12 confirmed by `ls`; "5" STALE (S5); the `\todo` for E09 STALE. |
| Stored files | Correct; delete (4.7, item 2). |
| Mutant corpus "audited once"; rerun pending | Correct; not checked whether the rerun has finished (`tools/scale/` is modified in the working tree). |

Not in the table and planned in `docs/RESEARCH_PLAN.md`: the secondary case study (FeSens
openTPU, line 43), not started.

## 6. Referee's assessment

### 6.1 Contribution statement and honesty

1. The contribution statement is accurate in substance. The method contributions are the four
   supported sentences of the novelty record; priority is disclaimed in the abstract, the
   introduction, the related work and the conclusion; the case studies are stated "at audited
   standing" and the table of verdicts reconstructs exactly. One contribution is misstated:
   "An open-source implementation" (O2).
2. The paper is unusually explicit about what is not shown: the paragraph "What is not
   claimed", the nine-item scope list, twelve threats, the table of refuted claims, 36 marked
   gaps. A reader is told that nothing is reproduced in the full bench, that no list is
   complete, that no class was found without guidance, that rates are estimates, that the
   oracle revisions in use are unaudited, and that authors and auditors are agents of one
   model family.
3. The honesty has a cost a referee will name: the paper reports the standing of a repository
   more than a result. A reader must work to find the strongest positive statements, which
   are few: the PWM master monitor compares and matches a 100 % pulse cycle (M-FULLCYCLE,
   confirmed); the PATTGEN period check is dead code and a wrong clock period is accepted in
   100 of 100 configurations; neither SPI Host scoreboard bounds lead or trail time from below;
   the CSRNG monitor never reads `genbits_ready`; the SPI Host stability assertions are dead in
   both versions. Each is observed on the checker sources in a reduced environment.

### 6.2 The three weakest points

| # | Weakness | What a reviewer will write | Evidence that would answer it |
|---|---|---|---|
| 1 | Nothing is reproduced in the full bench. | "Every finding is a verdict of two classes compiled under Verilator among stubs. The paper cannot say that one regression test would pass or fail differently. The single prediction that is testable (S1, about one visible nightly failure in 5 to 30 runs) is untested, and if it were true the upstream project would know." | One dvsim run per finding: the directed late-enable and equal-duty heartbeat configurations, M-FULLCYCLE, the PATTGEN period mutant, the SPI Host lead mutant. A few hundred seeds of `pwm_perf`. A maintainer's statement on issue 32615. |
| 2 | The oracle, the ports and the audits share one origin, and the oracle revisions in use are unaudited. | "The specification against which 'violation' is judged was written by an agent, revised after its only audit, and found by the experiment audits to contain non-forced readings (four refuted escape entries rest on them) and under-reporting defects. Authors and auditors are instances of one model family under one lead, so agreement between them is not independent confirmation. No verification engineer has read any oracle." | An audit of the four oracle revisions in use by an agent that has seen neither the first audits nor the results; review of the requirement lists by one or two verification engineers; per-requirement classification (forced or reading) exposed in every count. |
| 3 | Slices are small and the quantitative statements are estimates placed near measurements. | "One channel, one pattern, one command, `glen` 1. The bounded statements cover corners that the audits themselves call 'correct and say little'. Regression rates moved by two orders of magnitude between author and auditor. Acceptance rates of mutants are harness-generator rates." | Wider slices for at least one target (two patterns, two channels); a measured gap distribution from the bus agent in dvsim to replace the rate estimates; removal of every rate that is not measured from the main text. |

A fourth point a reviewer will raise: no baseline (6.3).

### 6.3 Experiments and baselines a reviewer will request

| Request | Feasibility in this environment |
|---|---|
| Mutation-tool baseline (MCY) on the same IPs | Partly feasible. MCY is in the OSS CAD Suite and generates Yosys netlist mutants; the pilot already uses Yosys mutation. MCY needs a test command per mutant; the only available one is the reduced replay with the harness stimulus, not the regression. The baseline would answer "which escape mechanisms does mutation with this stimulus also expose", not "what would Certitude report". Cost: days; no new tool. |
| Full-bench (dvsim) reproduction | Not feasible on the reference workstation as configured: the OpenTitan bench targets commercial simulators, and no such simulator is installed. Verilator support for the full UVM bench of these IPs is not established here. Feasible with access to a licensed simulator: the directed runs are small. |
| Review by a verification expert | Feasible and cheap relative to its value; needs a person. The four requirement lists and the per-mechanism tables are reviewable in a few hours each. |
| Human baseline for the benchmark | Not feasible without engineers; and premature, because the expanded benchmark is unaudited and no agent has been evaluated. The benchmark should leave the paper until then. |
| Re-audit of second revisions and oracle revisions | Feasible with agents (a day); it does not answer weakness 2 fully because the auditor is of the same family. |
| Measured regression reachability | Requires dvsim (above). Without it, feasible in part: instrument the reduced environment with the bus agent's delay distribution as read from the source; the result remains a model. |
| Comparison with the prior art's 41 confirmed escapes | Not feasible: the prior art announces no artifact and gives no per-mutant description (`docs/PRIOR_ART_VERIFIED.md`, row C23). |

### 6.4 Presentation and a conference-length version

31 pages of main text is not appropriate for a verification or formal-methods conference
(typically 8 to 18 pages) and is long for an arXiv preprint whose results fit in one table. The
qualifications are repeated up to five times (abstract, "what is not claimed", scope list,
threats, conclusion). The proposed cut, to about 12 pages, loses no qualification because each
is kept once, in the scope list, and referenced:

| Part | Now (pages, approximate) | Conference version |
|---|---|---|
| Abstract, introduction | 3 | 1.5. Remove the "Position" paragraph (duplicate of related work) and "What is not claimed" (pointer to the scope list). Remove line 207-210. |
| Background | 1 | 0.5. Merge "Oracle anchoring" into Appendix C. |
| Method | 4 | 2.5. Keep oracle, port, searches, replay gate. Merge "Exclusion" and "Calibration" into "Two searches". Move the audit step to the section on audits. |
| Setup | 4 | 1. Keep `tab:slices`. Move `tab:tools`, port-validation figures, scale and cost to an appendix. |
| Results | 12 | 4. Keep the scope list, `tab:cross` and one paragraph per target; merge `tab:spik` and `tab:csrng` into `tab:cross` as the mechanism lists; move the upstream report to half a column. |
| What the audits changed | 4 | 1.5. Merge `tab:verdicts` into `tab:cross` (three columns C / Q / R per row); keep `tab:overstate` with one line per kind; keep the five limits as a list. |
| Preliminary work | 5.5 | 0. Move the whole section to an appendix or to a separate report; one sentence in the conclusion. |
| Threats | 2.5 | 1. Merge T0 and T3 to T5 into the scope list items they repeat; keep T1, T2, T6, T7, T11. |
| Related work | 3.5 | 1.5. Keep CompMon and Scaria, hybrid formal, the prior art on the same IPs, terminology in two sentences. Move reading depths and search limits to an appendix. |
| Planned versus done | 1.5 | 0. The table is a project status record; move to the appendix. |
| Conclusion, artifact | 1 | 0.5 |

`\qual` (110 words) is used three times in running text; in a short version it is defined once
as a numbered statement and cited by number, which satisfies rule 3.1.6 only if the rule is
amended to accept a same-sentence reference. That decision belongs to the owner.

### 6.5 Title

"Checking the Checker: Bounded Formal Conformance of Production UVM Scoreboards against
Documentation-Derived Oracles" is accurate in "Bounded" and "Documentation-Derived Oracles". Two
words claim more than the paper shows: "Formal Conformance ... of Production UVM Scoreboards"
suggests that the scoreboards themselves are the formal object, where the formal object is a
hand-written port and the scoreboard classes are replayed in a reduced environment; and most
escape findings were obtained or confirmed by directed traces and mutants, not by the formal
search. A title that matches: "Checking the Checker: Bounded Search for Escapes and False Alarms
of UVM Monitors and Scoreboards, on Hand-Written Ports with Replay on the Original Classes". The
subtitle "Draft of 24 November 2026" is correct and should stay while the 36 gaps stand.

### 6.6 What a careful reader concludes

1. A UVM monitor and scoreboard can be ported by hand to a synthesizable model, composed with
   an oracle written from documentation, and searched in both error directions with open-source
   tools, and a witness can be checked by replaying it on the original classes in a reduced
   environment; the paper demonstrates this workflow on small slices of four OpenTitan IPs.
2. In that environment the original monitor and scoreboard classes accept several specified
   kinds of documentation-violating pin behaviour and contain dead checks, and the current PWM
   scoreboard class rejects unmodified RTL under conditions the regression rarely or never
   produces; none of this is shown in the real regression, and whether any of it is a defect in
   the upstream project's view is unknown.
3. Unaudited reports by AI agents overstated closure, guidance, reachability and guarantees in
   a repeatable way, and a refutation audit with its own executions removed many such claims;
   the audits share their authors' model family and oracles, so the paper is evidence that the
   audit step is necessary and not evidence that the surviving claims are correct.

## 7. Reproducibility

### 7.1 What the paper says

The artifact statement (lines 2035-2053) says that the repository is private, lists what it
contains, names the public artefacts (the upstream issue with two comments and the gist), states
the licence, and marks two gaps (setup script; archival snapshot).

### 7.2 What it does not say

1. It does not say what a reader can reproduce today. The fact: one result, the late-enable
   rejection in the reduced environment, from the public gist with Verilator 5.0 or later and
   Python 3 (`upstream/ISSUE_FILED.md:176`). It does not say that no other result of the paper
   is reproducible by a reader. Required opening: "The repository is private. A reader can
   reproduce today one result only: the late-enable rejection (with the qualification above),
   from the reproducer gist linked from the upstream issue. No other result of this paper can
   be reproduced without access to the repository."
2. The citation `uvmescape` points at a private repository and gives no commit.
3. The container image is a local `linux/arm64` tag; no registry holds it. The paper says
   "pinned by digest" (O4). A reader cannot pull it.
4. Contribution 5 ("An open-source implementation") contradicts the first sentence of the
   artifact statement (O2).

### 7.3 Versions, commits, image

| Item | Paper | Record | Result |
|---|---|---|---|
| Target commits | `d19cc6e4` (master, 2026-11-23), `5f6c2406` (branch `earlgrey_1.0.0`) | `artifacts/opentitan_pwm/PROVENANCE.txt:3, 12` | Correct |
| Branch, not tag; output not stored | line 456-457 | `PROVENANCE.txt:13-17` | Correct, disclosed as unverified |
| Image tag, platform | `tapeout-toolchain:20261123`, `linux/arm64` | `docker/README.md:27, 39` | Correct |
| Image size | 1.10 GB unpacked, 1.49 GB in the image store | `docker/README.md:41` still says "1.49 GB unpacked"; `AGENTS.md`, Section 10, item 4, agrees with the paper | Paper correct; `docker/README.md` uncorrected |
| Host Yosys, Verilator, Z3, Python | 0.71+post (`5628c13`), 5.050, 4.16.0, 3.13.7 | `build/TOOL_VERSIONS.txt` | Correct |
| Container Verilator | 5.055 devel | `docker/README.md:30` | Correct |
| Other container versions | Yosys 0.71+77, sby v0.71-7-gb21f778, Yices 2.8.0, Bitwuzla 0.9.1, Z3 4.15.5, Icarus 14.0 devel, Python 3.12.3 | `docker/README.md`, Section 5.2 (sub-examiner; not re-opened) | Match as reported |
| sv2v | 0.0.13 on the host; not in the image; marked gap | `AGENTS.md`, Section 4 | Correct |
| SymbiYosys on the host | "no version string"; gap marked for E03 | E08 also ran on the host (`docs/RESULTS_E08.md:49, 787`) | Extend the gap to E08 |
| Repository commit of the measures | `2577408` | HEAD `afda2fe` | State the commit of the paper itself |
| Setup gaps | two directories and six source trees not created by `scripts/setup.sh` | `AGENTS.md`, Section 4 | Correct; the fetch scripts and the missing `cryptography` package are not mentioned |

## 8. Verdict

**Ready after the listed corrections.** The reason, in four statements:

1. The numbers are sound. 3421 of 3495 quantity-bearing tokens are verified against the audits
   or recomputed from data; 13 are wrong, none of them in a headline result; the consolidated
   table and the totals 26 / 44 / 9 reconstruct exactly; the SPI Host and CSRNG sections, which
   were integrated without re-verification, contain no wrong number; no error of the earlier
   audit or of the fact check has regressed.
2. The claims are at or below their ceilings except in the places of Section 4. No sentence
   claims closure, completeness, unguided discovery, a measured rate or priority.
3. The draft is not ready as it stands, for five reasons that need no new experiment: the E09
   and E10 standing is stale since two minutes after the commit (S1, S2); one contribution
   contradicts the artifact statement (O2); the artifact statement does not say what a reader
   can reproduce (7.2); the late-enable finding stands eight times without its qualification
   (4.4), against a binding rule of the repository; and a sentence is lost in a comment (W14).
4. Two decisions belong to the owner and are not corrections: whether a paper with 36 visible
   `[TODO]` markers and no reproducible artifact other than one gist is posted as a "draft", and
   whether Section 7 (preliminary work) and the benchmark stay in it. This referee recommends
   posting the conference-length version of Section 6.4 with the appendices, after corrections
   1 to 16 of Section 9, and holding the preliminary section back until E09's audit is reviewed
   and the pilot rerun is audited.

## 9. Consolidated correction list, by severity

Severity 1: wrong or rule-breaking in a way a reader or the upstream project would be misled.
Severity 2: wrong value or stale standing. Severity 3: missing qualification or label.
Severity 4: wording, structure, internal detail.

| # | Sev. | Line | Correction | Ref. |
|---|---|---|---|---|
| 1 | 1 | 204 | Replace "An open-source implementation" by "An implementation on open-source tools (...); the repository is private at the time of writing". | O2 |
| 2 | 1 | 2037-2053 | Open the artifact statement with what a reader can and cannot reproduce today (text in 7.2); give the commit of the paper. | 7.2 |
| 3 | 1 | 734-736, 1116, 2343, 2357, 2566-2567, 2579, 2615, 2372, 2893 | Attach `\qualshort` (or the environment clause) to each statement of the late-enable finding. | D1-D8 |
| 4 | 1 | 1364-1369, 1392-1435, 1957-1961, 4362-4404 | Rewrite E09 from `docs/AUDIT_E09.md`, Section 11: four cells confirmed with qualification; the by-requirement metric refuted (withdraw or recount `tab:app-e09-cov`); audit not reviewed. Correct 187 / 51 to 186 / 52 and "(the same cell)". | S1, W12, W16, O10, O11, O19 |
| 5 | 1 | 2573-2575 | Take the sentence "The machine is the real-RTL completeness query in plain mode at pulse period 2." out of the comment line. | W14 |
| 6 | 1 | 1922-1928 | Delete "patents,"; correct "dissertations"; delete or move the second "not found" statement. | I1, W11, F2 |
| 7 | 2 | 1894-1895 | "its abstract describes no ..." | F1 |
| 8 | 2 | 1376, 1497-1499 | "1,848 compiled mutants (of 1,852: 1,830 generated, 22 planted) ... 44,352 mutant runs". | W4 |
| 9 | 2 | 1514, 1536 | "Four reasons carry that verdict" with the fourth and the duplicates; "The PWM source figures rise ...; the PWM netlist figure does not". | W5, W6 |
| 10 | 2 | 494, 3292 | PATTGEN: 19 requirements. | W2 |
| 11 | 2 | 729 | "one of the other two is confirmed by the audit as stated and one in a narrower wording". | W3 |
| 12 | 2 | 1689 | "two PATTGEN oracle defects, one of which makes the oracle under-report". | W7 |
| 13 | 2 | 1744, 1918 | State the three works known by abstract and the one read in part. | W8, W10 |
| 14 | 2 | 1889 | T11. | W9 |
| 15 | 2 | 1374, 1488-1490, 1952, 1345 | E10: an unaudited results document exists, stage 1 fails a test; or omit. Count or exclude E09 explicitly in "Experiments". | S2-S4 |
| 16 | 2 | 285; 198, 1193 | "seven parts"; "five kinds of overstatement". | W1, 5.1 |
| 17 | 2 | 154-156 | Cite Aceto et al. for "violation-completeness". | W13 |
| 18 | 2 | 2781 | "C2 by the expiry branch is reachable only at P = 2; the second revision reports 12 rejections at P = 4 (not audited)". | O15 |
| 19 | 2 | 1635 | Re-read the F4 row from the regenerated validation output when it is complete, or date the row to `bench/STATUS.md`. | S6 |
| 20 | 3 | 695-699, 703 | CSRNG cells: "3 mechanisms C (one as scoreboard acceptance only)"; "Refuted or not supported"; "H2 on earlgrey from the stored run". | 3.2 |
| 21 | 3 | 809-810; 1014-1016, 1087-1089; 1186-1188 | Environment scope in the PATTGEN subsection; "not an escape" on the two CSRNG rows; "fresh or constructed traces". | A2-A4 |
| 22 | 3 | 923-927; 917-919 | SPI Host bounded statement and dead check with the audit's qualifiers. | B1, B2 |
| 23 | 3 | 819, 3350; 3485-3528; 2758-2775; 3041; 3209; 4020 | Label revision-2 material; "two corrections requested by the audit". Check the 30-of-30 status-read figure against its record before keeping it. | C2-C4 |
| 24 | 3 | 893-896, 152, 246-251 | One definition of "incomplete"; name the SPI Host observation as incompleteness that is not a false alarm. | 5.2 |
| 25 | 3 | 100, 2025 | "over the 79 items they ruled on, of differing kinds". | 3.1 |
| 26 | 3 | 93, 1780; 243; 1791; 1812-1816 | "published by 2011"; "The term is taken from"; add "136 not activated"; attribute the replay sentence to Agarwal and Gupta. | F3-F6, O12 |
| 27 | 3 | 546; 583; 589; 552 | "base image pinned by digest"; "19 mutant directories, three of them for refuted items or a control"; "100 (40 for two mutants)"; SymbiYosys gap for E08 as well. | O4-O6 |
| 28 | 3 | 1007-1009; 1066-1071; 3173-3178; 3235; 3511; 3315; 849; 767; 783-786; 2654 | The qualifiers of B3, B4, B6 to B9, O14, O16 to O18. | 4.3 |
| 29 | 3 | 2083-2096; 2040; 1023; 1439; 1257 | v2 ports unaudited; name the audits; "The second revision withdraws the term"; heading of the extraction subsection; "In most cases the stored data reproduce". | C5-C8, O8 |
| 30 | 3 | 1183-1186 | Correct the E08 item named as outside `tab:verdicts`. | 3.1 |
| 31 | 4 | 861, 3562, 678 | "Four statements per version (five labels)"; G5 as an oracle statement. | 3.2 |
| 32 | 4 | 1972-1975, 595 | Delete the two rows of file counts and bytes and the sentence that points to them. | 4.7 |
| 33 | 4 | 264-266; 1119; 1125-1132; 1280-1284; 1304-1305; 2219-2220 | Remove draft history and incident detail. | J1-J6 |
| 34 | 4 | 2046-2047 | Licence statement to the release. | I2 |
| 35 | 4 | 2700, 2833; 3281; 3286-3290; 3050; 4132, 4316 | Reference targets; empty subsection; heading; "1 to 8 commands"; "20" or "21". | 5.1, 5.3 |
| 36 | 4 | 21; 1333-1339; 1769-1771; 821; 1189; 2219; 496 | Header rule on citations; stale comments; wrong source pointers. | W15, 2.3 |
| 37 | 4 | 2820, 1209, 1218 | Quote the audits verbatim or drop the quotation marks. | 4.6 |
| 38 | 4 | 1940 | Measure "done" at the commit of the paper. | 5.1 |
| 39 | 4 | conclusion; headings | Add source comments to the conclusion. | 2.3 |
| 40 | 4 | `check_quotes.py` | Implement or remove the third check; test plain-quoted strings; test attribution. Outside the paper text. | 4.6 |

Observations that concern other files (not edited): `docs/RESULTS_E09.md:99` (187 / 51);
`docs/FACT_CHECK_LEDGER.md`, P-028 (20 requirements); `docker/README.md:41` (1.49 GB unpacked);
`docs/AUDIT_E08.md:87, 307` (20 against 21; "0 to 6 commands"); `docs/AUDIT_E06.md:89` ("four
places", three listed); `docs/AUDIT_E09.md` (unresolved placeholders); the subject of commit
`2577408` ("ten corrections"; the audit lists twelve); `AGENTS.md`, Section 1 and Section 7.2,
which still describe E07 as an unaudited draft, E09 as without a results document and the paper
as a second draft of 45 pages.
