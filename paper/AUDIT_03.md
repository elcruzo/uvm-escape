# AUDIT_03: verification of the corrections in the fourth draft and of the conference-length version

Date: 2026-11-24. Examiner: an independent agent that wrote no part of the paper and received
the artifacts, not the author's conclusions. Objects: `paper/main.tex` (4593 lines) and
`paper/main_conf.tex` (4781 lines) at commit `cb68708`; `paper/AUDIT_02.md`; the third draft,
`git show eb59b61:paper/main.tex`. No existing file was edited; nothing was committed. No
simulation and no formal job was run. Status of this file: not reviewed.

Evidence labels (`AGENTS.md`, Section 3.1): each statement below is *verified* by the
`file:line` or command given with it, unless it is labelled otherwise. Line numbers without a
file name refer to `paper/main.tex` at `cb68708`; "conf" refers to `paper/main_conf.tex`.

## 1. Scope

### 1.1 Method

1. Every row of `paper/AUDIT_02.md` that is not VERIFIED (Sections 2.4 to 2.7), every flag of
   its Section 4 and every numbered correction of its Section 9 was located in the fourth
   draft. The replacement text was compared with the primary source (the audit of the
   experiment, the stored result file, the vendored source), not with the wording that
   `AUDIT_02.md` proposed.
2. `git diff -U0 eb59b61 cb68708 -- paper/main.tex` (916 diff lines) was read in full. Every
   changed or new sentence that carries a number, a quotation or a claim about a checker was
   traced to a source.
3. `main_conf.tex`: the body (lines 84 to 663) was read in full. A script compared the two
   files: labels, references, citation keys, numeric tokens of the body against `main.tex`, and
   the appendix part (lines 670 to 4781) line by line against `main.tex`.
4. Both files were built with tectonic in `build/audit_paper4_k3/tex/` (removed at the end);
   `python3 paper/check_quotes.py` and `python3 paper/check_quotes.py main_conf.tex` were run.
5. The conference body was read once more as a reviewer (Section 6).

### 1.2 Results of the mechanical checks

| Check | `main.tex` | `main_conf.tex` |
|---|---|---|
| Build (tectonic), exit status | 0 | 0 |
| Pages (`pdfinfo`) | 72 | 75 |
| Text of the scratch build equal to the committed PDF (`pdftotext`, `cmp`) | equal | equal |
| Undefined references; duplicate labels | 0; 0 (99 labels) | 0; 0 (109 labels) |
| Citation keys absent from `refs.bib` | 0 | 0 |
| `check_quotes.py` | 17 of 17, exit 0, 35 gaps | 16 of 16, exit 0, 33 gaps |
| `\todo` in the conference body (lines 84 to 663) | n/a | 0 |
| Occurrences of "patent" (`grep -i`) | 0 | 0 |
| Numeric tokens of the conference body absent from `main.tex` | n/a | 0 |
| Appendix lines of `main_conf.tex` not verbatim in `main.tex` | n/a | 9 (seven headings, one two-line pointer at conf 968-969) |

## 2. Verdict

| File | Verdict | Reason |
|---|---|---|
| `paper/main.tex` | **Ready after the listed corrections** (Section 7, items 1 to 9) | 84 of 92 rows of `AUDIT_02.md` are fixed and none is fixed wrongly. One new wrong number (N1), one standing made stale by a commit that postdates the draft (N2), four rows partly fixed, three missing labels or omissions (N3 to N5). No correction needs a new experiment. |
| `paper/main_conf.tex` | **Ready after the listed corrections** (Section 7, items 1 to 14) | The body agrees with `main.tex` in every number. It inherits N1 (in the body) and N2 to N5 (in the appendices), carries one claim that `main.tex` does not make (K1), restates one sentence that `AUDIT_02.md` ruled wrong (K2), and drops three qualifications such that a body sentence overstates (K3 to K5). |

Neither file is submission-ready as it stands. Two matters remain decisions of the owner and
are not corrections: the 35 and 33 visible `[TODO]` markers, and the title (`AUDIT_02.md`,
Section 6.5).

## 3. Status of every row of `AUDIT_02.md`

Vocabulary: FIXED, PARTLY FIXED, NOT FIXED, FIXED WRONGLY.

### 3.1 Totals

| Group | Rows | FIXED | PARTLY FIXED | NOT FIXED | FIXED WRONGLY |
|---|---|---|---|---|---|
| WRONG (W1 to W16) | 16 | 15 | 1 (W6) | 0 | 0 |
| STALE (S1 to S6) | 6 | 6 | 0 | 0 | 0 |
| OVERSTATED (O1 to O19) | 19 | 19 | 0 | 0 | 0 |
| UNVERIFIED (U1 to U7) | 7 | 3 | 0 | 4 (U1, U2, U3, U5; each disclosed as a gap in the text) | 0 |
| Section 4 flags (A, B, C, D, F, I, J) | 44 | 41 | 3 (B2, D1, F5) | 0 | 0 |
| Total | 92 | 84 | 4 | 4 | 0 |
| Numbered corrections (Section 9, items 1 to 40) | 40 | 35 | 5 (items 3, 9, 22, 26, 40) | 0 | 0 |

No row is FIXED WRONGLY. One new error entered with a correction (N1, Section 4): its number
was copied from `AUDIT_02.md`, Section 3.1, item 3, which is itself wrong.

### 3.2 Ledger rows

| Row | Status | Line | Check against the primary source |
|---|---|---|---|
| W1 | FIXED | 289 | "seven parts". |
| W2 | FIXED | 498, 3359 | `grep -o 'REQ-[0-9][0-9]*' spec_pattgen/requirements.md \| sort -u \| wc -l`: 19. |
| W3 | FIXED | 736-737 | `docs/AUDIT_E05.md:282-283`: D2 refuted as worded and confirmed narrower; D3 confirmed. |
| W4 | FIXED | 1394, 1525-1529 | `docs/AUDIT_SCALE_PILOT.md:560`: 1848 compile; 1848 x 24 = 44 352. |
| W5 | FIXED | 1543-1546 | `docs/AUDIT_SCALE_PILOT.md:551-554` (four reasons); `:317-319` (555 of 1194). |
| W6 | PARTLY FIXED | 1569-1571 | `docs/AUDIT_SCALE_PILOT.md:233`: the PWM netlist figure is 0.015 (run level), 0.016 per distinct behaviour, 0.013 per distinct trace. "Does not rise" is false for the first of the two columns the sentence names. Correction 3 of Section 7. |
| W7 | FIXED | 1731-1733 | `docs/AUDIT_E06.md:564-572`. |
| W8 | FIXED | 1786-1789 | Reading depths as in `docs/NOVELTY_SEARCH.md:407-410` and `docs/AUDIT_NOVELTY_SEARCH.md:315`. |
| W9 | FIXED | 1933 | T11 exists (1792). |
| W10 | FIXED in `main.tex`; restated in the conference body | 1960-1964; conf 599-601 | K2, Section 5. |
| W11 | FIXED | 1968 | `docs/NOVELTY_SEARCH.md:107, 635`: one web query. |
| W12 | FIXED | 4459 | `results/e09/stages/mx_e_reg_p0.json`: `n_reached` 186, `n_unreached` 52. |
| W13 | FIXED | 156-161, 1952-1954 | `docs/AUDIT_NOVELTY_SEARCH.md:349-352`. |
| W14 | FIXED | 2633-2634 | The sentence is typeset. |
| W15 | FIXED | 21-22 | Header rule restated. |
| W16 | FIXED | table removed | `tab:app-e09-cov` is withdrawn (4438-4440). |
| S1 | FIXED | 1384-1386, 1412-1464, 2296-2298 | Section 4, N4 and N5, for two residues. `docs/AUDIT_E09.md` now holds no `@@` placeholder (`grep -c '@@'`: 0); its status line is still "not reviewed", as the paper says. |
| S2 | FIXED | 1392-1393, 1516-1518 | No number of E10 is printed. N6 for the commit. |
| S3 | FIXED | 1364 | |
| S4 | FIXED | 1999-2001 | |
| S5 | FIXED | 2005 | |
| S6 | FIXED by omission | 1631-1638, 1652-1666 | Instance counts are removed. The standing of the benchmark is stale again: N2. |
| O1 | FIXED | 94, 1822 | |
| O2 | FIXED | 208-210 | No sentence of either file calls the implementation open source. |
| O3 | FIXED | 247 | |
| O4 | FIXED | 551-554 | `docker/README.md:22-27, 205-209`. |
| O5 | FIXED | 588-590 | `experiments/e05_mutants.py:141, 149-150, 153`: `m_late_start` and `m_extra_reg` serve refuted items, `m_phase_ignored` a control. |
| O6 | FIXED | 597 | `docs/AUDIT_E06.md:222`. |
| O7 | FIXED | 702 | `docs/AUDIT_E08.md:91`. |
| O8 | FIXED | 1286-1289 | `docs/AUDIT_E08.md:87`; `docs/AUDIT_E06.md`, Section 4. |
| O9 | FIXED | 1394-1395 | As W4. |
| O10 | FIXED | 1426-1428 | `docs/AUDIT_E09.md`, Section 11.2, row 2. |
| O11 | FIXED | 1434-1446 | `docs/AUDIT_E09.md`, Section 11.4, sentences 1 and 2, reproduced with the class sizes 112, 32, 24. |
| O12 | FIXED | 1833 | `docs/AUDIT_NOVELTY_SEARCH.md`, Section 7, row 1: 1515, 136, 4. |
| O13 | FIXED | 1938 | |
| O14 | FIXED | 2715 | `docs/AUDIT_E04.md:57`: one pair, 1000 and 3000. |
| O15 | FIXED | 2843-2845 | `docs/RESULTS_E04.md:207-212, 132`: the 12 rejections are of the wrong-advance branch (`D = 3`). |
| O16 | FIXED | 3301-3303 | `docs/AUDIT_E05.md:377-380`; rows `:76-82`. |
| O17 | FIXED | 3383-3384 | |
| O18 | FIXED | 3559-3561 | |
| O19 | FIXED by withdrawal | 4438-4440 | |
| U1 | NOT FIXED (disclosed) | 2282 ff. of the third draft; unchanged | No stored data; the paper marks the gap. |
| U2 | NOT FIXED (disclosed) | 2669-2671 | |
| U3 | NOT FIXED (disclosed) | 460 | |
| U4 | FIXED | 500-501 | Source added (`docs/RESULTS_E06.md`, Section 3.4.2). |
| U5 | NOT FIXED (disclosed) | 1127, 1130 | The live gist was not fetched by this examiner either. |
| U6 | FIXED by removal | 1242 | |
| U7 | FIXED as far as a source exists | 648 | The comment names the author as the source. |

### 3.3 Section 4 flags

| Row | Status | Line | Check |
|---|---|---|---|
| A1 | FIXED | 741-745 | See D1. |
| A2 | FIXED | 820-822 | |
| A3 | FIXED | 1212-1213 | |
| A4 | FIXED | 1037-1038, 1073-1075, 1114 | The status row already read "not an escape of the bench". |
| B1 | FIXED | 944-947 | `docs/AUDIT_E07.md:311-319`. |
| B2 | PARTLY FIXED | 934-938 fixed; 693 not | `tab:cross`, row SPI Host master, still reads "lead comparison cannot fire". `docs/AUDIT_E07.md:236`: vacuous at `1ns/1ps`, a time unit that is secondhand. Correction 5. |
| B3 | FIXED | 776-778, 2889-2890 | |
| B4 | FIXED | 861-862, 3550-3551 | `docs/AUDIT_E06.md:133-134`: `perf` 3 to 6, `cnt_rollover` 2 to 3. |
| B5 | FIXED | 3912-3915, 3944-3950 | |
| B6 | FIXED | 794-795 | `docs/AUDIT_E05.md:302-304`. |
| B7 | FIXED | 1030-1031 | `docs/AUDIT_E08.md:145-148`: 33 + 2, 36 + 4, 24 + 4, 25 + 5. |
| B8 | FIXED | 1073-1075 | |
| B9 | FIXED | 3242-3243 | |
| D1 | PARTLY FIXED | 741-745 | The sentence states the five classes, of which the late-enable class is one, with two of the four parts (reduced environment; not reproduced) and defers the trigger condition and "nearly unreachable" to item (A). This is the wording `AUDIT_02.md` proposed; rule 3.1.6 requires the four parts in the same sentence. Correction 4. |
| D2 | FIXED | 1142-1143 | |
| D3 | FIXED | 2400-2403 | Four parts spelled out. |
| D4 | FIXED | 2417-2418 | |
| D5 | FIXED | 2627 | |
| D6 | FIXED | 2639-2640 | |
| D7 | FIXED | 2677 | |
| D8 | FIXED | 2432, 2959 | |
| C1 | FIXED | as S1 | |
| C2 | FIXED | 832-833, 3418-3421 | `docs/AUDIT_E06.md:564-577`: items 1 and 2 are corrections, 3 and 4 wording. |
| C3 | FIXED | 3559-3560, 3599-3600 | |
| C4 | FIXED | 2812-2813, 3105, 3248-3249, 4094-4096 | The 30-of-30 figure is removed. |
| C5 | FIXED | 2142 | |
| C6 | FIXED | 2092-2093 | |
| C7 | FIXED | 1045-1046 | |
| C8 | FIXED | 1467 | |
| F1 | FIXED | 1938 | |
| F2 | FIXED | 1971-1975 | Two statements remain; each is in `docs/NOVELTY_SEARCH.md`, Section 6.2. |
| F3 | FIXED | 247 | |
| F4 | FIXED | 94, 1822 | |
| F5 | PARTLY FIXED | 1858-1860 fixed; 171 not | Line 171 still attributes "the testbench hidden from the engines" to both works. `docs/AUDIT_NOVELTY_SEARCH.md:99, 108-113`: the hiding command is recorded for Agarwal and Gupta; Chi and Chen state a separation. The conference body has "kept apart" (conf 618) and is correct. Correction 6. |
| F6 | FIXED, with an imprecision | 1833-1836 | The paper says the quotation was "not re-checked by the audit". The audit read the work in full and quotes its first half (`docs/AUDIT_NOVELTY_SEARCH.md`, Section 7, row 1); only the second half rests on the search record alone. Correction 9. |
| F7 | FIXED | as W13 | |
| I1 | FIXED | 1967-1968 | No mention of patents in either file. |
| I2 | FIXED | 2099-2100 | |
| J1 | FIXED | 269 | |
| J2 | FIXED | 1144 | |
| J3 | FIXED | 1332-1333 | |
| J4 | FIXED | 2273 | |
| J5 | FIXED | 1151-1156 | |
| J6 | FIXED | 1311 | |

### 3.4 Numbered corrections of `AUDIT_02.md`, Section 9

| # | Status | Note |
|---|---|---|
| 1, 2 | FIXED | 208-210; 2082-2087. |
| 3 | PARTLY FIXED | D2 to D8 fixed; D1 as above. |
| 4 | FIXED | Residues N4, N5. |
| 5 to 8 | FIXED | |
| 9 | PARTLY FIXED | W5 fixed; W6 as above. |
| 10 to 18 | FIXED | Item 13 is fixed in `main.tex` and not in the conference body (K2). |
| 19 | FIXED by omission | Stale again: N2. |
| 20, 21 | FIXED | |
| 22 | PARTLY FIXED | B2: the table cell. |
| 23 to 25 | FIXED | Item 24 is fixed in `main.tex`; the conference body drops the observation (K4). |
| 26 | PARTLY FIXED | F5: line 171. |
| 27 to 39 | FIXED | Item 30 carries the new error N1. |
| 40 | PARTLY FIXED | `check_quotes.py`: file argument added, docstring corrected. Plain-quoted strings and attribution are still untested, as `paper/README.md`, Section 1, states. |

### 3.5 Remarks of `AUDIT_02.md` that are not in its Section 9

| Remark | Status |
|---|---|
| Section 5.3, item 3: labels and tables never referenced | NOT FIXED; declared in `paper/README.md`, Section 2a. |
| Section 5.2, items 2, 3, 5: definition given three times; "completeness" for class lists; letter "R" with three meanings in Appendix E | NOT FIXED. |
| Section 7.2, item 2: `\cite{uvmescape}` gives no commit | PARTLY FIXED: the text gives the commit (2086-2087); `refs.bib` is unchanged. |
| Section 3.3, item 1: a row marked "both" is counted in each SPI Host version | PARTLY FIXED: the caption of `tab:cross` states the assignment; it does not state that the two cells are not additive. |
| Section 6.5: title | Owner's decision; unchanged. |
| Section 4.7, item 5: placement of the preliminary section | `main.tex` unchanged; moved to an appendix in `main_conf.tex`. |

## 4. New errors

### 4.1 Result of the targeted searches

| Search | Result |
|---|---|
| Late-enable statements (every non-comment line with "late-enable", "late enable", "late channel") | `main.tex`: each carries `\qual`, `\qualshort` or the four parts in words, except line 741-745 (D1) and three sentences that continue a qualified sentence in the same paragraph (1144, 1146, 1152). Conference body: 108-113, 366, 439-444, 507-509, 645-646, 659 comply. |
| "first", "novel", priority | No priority claim. "first" occurs as an ordinal only. Lines 179-180 ("we did not find this combination posed for a UVM scoreboard; that is a statement about the search") are unchanged from the third draft. |
| Patents | None. |
| Closure, completeness, unguided discovery (L10) | Each occurs only as a negation or as a refuted claim. |
| "open source" as a property of the implementation | None. |
| E10 | No number. |
| Pilot rerun | No number; the figures are labelled "first pilot" (1525, 1579). |
| Benchmark | Instance counts removed; "7 task families" and "55 templates" remain (N2). |
| E09 | At the ceiling of `docs/AUDIT_E09.md`, Section 11.4, with the residues N4 and N5. |

### 4.2 Findings

| # | Kind | Line | Text | Finding | Source |
|---|---|---|---|---|---|
| N1 | WRONG | 1213-1215; conf 533-535 and conf 1466-1468 | "five of the nine confirmed items of E07 state that something is not an escape or is a dead check" | Six. The nine confirmed items are K1, K2, K3 (earlgrey), which are escapes; K3 (master), K8b (master) and the late data launch, each "not an escape"; and the dead checks D2, D3, D5. The figure 5 is that of `paper/AUDIT_02.md`, Section 3.1, item 3, and is wrong there. | `docs/AUDIT_E07.md:139-157` (mechanism rows), `:236-240` (D1 to D5), `:398-401` (count) |
| N2 | STALE | 1402-1405, 1631, 1643-1645, 2006, 2033; the same text in the conference appendices (conf 1655-1658, 1884, 1897, 2259, 2286) | "The expansion is validated by its author only"; "audit in progress"; "Nothing changed or added since the audit has been re-audited"; "audits of the first benchmark graders" | `bench/AUDIT_02.md` was committed in `db00cab` (file time 10:16; `main.tex` 10:11). Verdict: not fit to score agent attempts; F1 on PWM and F3 on PWM earlgrey not fit (a delayed copy of the unmodified RTL output passes at full reward); the bundle holds the answer of five F7 instances. The counts "7 task families" and "55 templates" were unaudited at the time of the draft; the second audit lists the same seven families and 55 instances. | `bench/AUDIT_02.md:39-58`; `git log -1 -- bench/AUDIT_02.md` |
| N3 | OVERSTATED (label removed) | 4443-4461 | Caption "E09, first revision: the six PATTGEN stages as reported by the authoring agent" | The third draft labelled the table "not audited". The audit examined a sample: the ESCAPE verdicts are not established outside 64 sampled witnesses, and 8 of 9 control stages ended in a time-out. The witness counts of the table (for example 61 / 31 / 2 / 0) are the author's and are beyond the audit's list of justified sentences. | `docs/AUDIT_E09.md`, Section 11.2 (rows "Controls complete", "Negative results") and the closing paragraph of Section 12 |
| N4 | INCOMPLETE | 1456-1458 | "with inactive levels 0 each cell attributed by requirement and each cell at the widest level" | Sentence 5 of the audit also lists ESCAPE at level `PD`, the level of three of the four sound cells: the cells of `PREDIV`, `POLARITY`, a longer `LEN`, a larger `REPS`, either inactive level, an early start and an early done interrupt. The omission makes level `PD` read as sound throughout. | `docs/AUDIT_E09.md`, Section 11.4, sentence 5 |
| N5 | INCOMPLETE | 1446-1447 | "214 traces ... 52 of them outside the bounds, were rejected" | The audit's count line adds: 12 race-dependent, 12 kept out of the cells by the oracle. Rule L8 of `AGENTS.md` excludes race-dependent verdicts from counts of acceptances; for rejections the paper should state the 12. | `docs/AUDIT_E09.md`, Section 11.1, last paragraph |
| N6 | UNVERIFIED at the cited commit | 1392-1393, 1516-1518, 1987-1988, 2086-2087 | "a draft results document exists"; "measured at repository commit `eb59b61`" | `docs/RESULTS_E10.md` is untracked (`git ls-files docs/RESULTS_E10.md`: empty). The statement is true of the working tree and not of the commit the paper names. | `git status --short docs/` |
| N7 | UNVERIFIED (no record) | 1397-1400, 1525, 1609 | "a rerun is in progress" (pilot) | No repository record states it; `tools/scale/` has uncommitted changes. The sentence carries no number. No correction required beyond a date. | `git status --short tools/scale` |

Checked and found correct among the new sentences: "79 items" (26 + 44 + 9); the CSRNG
generator "1 to 8 commands per stream" (`rtl_harness/csrng/run_rtl.py:284-285`) and "up to 20
per interface, or 21 with the first" (`artifacts/opentitan_csrng/master/dv/tests/csrng_cmds_test.sv:13-14`;
`docs/AUDIT_E08.md:87, 307`); "Verilator 5.0 or later and Python 3" (`upstream/ISSUE_FILED.md:176`);
the second upstream comment of 2026-11-24 (`upstream/FILED.md:38-46`); "0.11%" and "214 ... 52"
(`docs/AUDIT_E09.md`, Sections 11.3 and 11.1); "4 of 7 pin-level traces" (`docs/AUDIT_E05.md:380`);
"7 of 7 recordings" and "a defect of the check as written" (`docs/AUDIT_E07.md:236, 250-251`);
"the master checker is incomplete against a legal alternative implementation"
(`docs/AUDIT_E07.md:416`).

## 5. Conference version consistency

### 5.1 Structure

1. Lines 84 to 663 are the body (abstract, eight sections, artifact statement). Lines 670 to
   4781 are the sections and appendices of `main.tex`, copied verbatim except seven headings
   and one pointer.
2. In the PDF the body ends on page 11: the conclusion, the artifact statement and the
   references are on page 11 (`pdftotext -f 11 -l 11`). `paper/README.md`, Section 2, and the
   subject of commit `cb68708` state "main text 1 to 10". The body is ten pages and a third.
3. Cross-references resolve (Section 1.2). The paragraph headings of conf 483, 494 and 507
   point to `sec:spi`, `sec:csrng` and `sec:upstream` as "Section"; the targets are subsections
   of an appendix.

### 5.2 Required content of the limitations paragraph (conf 576-584)

| Required | Present | Line |
|---|---|---|
| (a) Nothing reproduced in the full dvsim bench | Yes | conf 576-579; also 329-330, 646 |
| (b) Oracles, ports and audits from one model family; oracle revisions unaudited | Yes | conf 579-582; also 343-349 |
| (c) Small slices; estimates beside measurements | Yes | conf 582-584; also 331-332, 338-340 |

### 5.3 Numbers, quotations and claims of the body against `main.tex`

Each numeric token of the body occurs in `main.tex` (script). The spelled-out counts of the
four target paragraphs, of the audit section and of the table were compared by hand with
`main.tex` lines 741-806, 824-880, 900-948, 1019-1046, 1193-1223 and agree, except N1, which
both files carry. The one quotation outside `\pquote` (conf 504, "are correct and say little")
is at `docs/AUDIT_E08.md:303`.

| # | Kind | Conf line | Text | Finding | `main.tex` |
|---|---|---|---|---|---|
| K1 | Claim not in `main.tex` | 632-633 | "Mutation-based qualification \cite{certitude} needs no specification model and cannot detect a false alarm" | `main.tex` makes no such statement. Its source is the project's own comparison table (`docs/LANDSCAPE.md:1298`), not the cited work, which is known through the prior art's reference list only (`main.tex` 1789, 1925-1928). A characterisation of an unread work, with its reading depth dropped (`AGENTS.md`, L15). | 1925-1928 |
| K2 | Sentence ruled WRONG by `AUDIT_02.md` (W10) | 599-601 | "one named work that bears on the two-direction question remains unread in full \cite{beyondmutation}" | `main.tex` now adds two works known by abstract and one read in part. The body names one. | 1960-1964 |
| K3 | Qualification dropped | 393 | "lead comparison cannot fire" | The body has no other sentence on this check. `main.tex` qualifies it in the text (vacuous in the slice; the bench's time unit is secondhand). The audit's verdict is confirmed with qualification. | 934-938 |
| K4 | Qualification dropped | 483-485, 392 | "no false alarm was found (both confirmed)"; column FA "none found" | The body omits that the master checker rejects a specification-legal alternative implementation in 60 of 60 configurations and is incomplete against it (`docs/AUDIT_E07.md:416`, claim S10, which the audit lists among the claims a paper is to make). The body's own definition (conf 188-189) introduces "incompleteness without a false alarm" and never uses it. | 909-913 |
| K5 | Qualification dropped | 450-452 | "five bounded statements stand for the checker port, two of them only where the channel enable follows the counter enable by at most 5 core cycles" | Dropped: that this range excludes the typical regression timing by the audit's reading, and that the two statements are vacuous where the blink parameter is 3 or less. | 773-779 |
| K6 | Qualification dropped (minor) | 478-480 | "Four bounded statements per version stand" | Dropped: one of the four is a statement about the oracle; the other three hold outside the two false-alarm regions. | 874-880 |
| K7 | Qualification dropped (minor) | 498-499 | "which the regression sends only with the scoreboard disconnected" | `main.tex`: "(confirmed, by reading)". Scope item 1 (conf 325-326) covers it in general. | 1032-1033 |
| K8 | Qualification dropped (minor) | 468-470 | "0 of 1200 ... with two defects of the oracle in view" | Dropped: one defect makes the oracle under-report, and the corrections are not applied. | 828-833 |

Qualifications that the body moves to the scope list and keeps once (environment, slice,
single-pattern rates, guidance, estimates) are present at conf 321-350; no body sentence
contradicts them.

## 6. Reviewer objections

The conference body, read as a programme-committee reviewer in hardware verification. Each
objection is given with the sentence that provokes it.

| # | Objection | Provoking sentence |
|---|---|---|
| 1 | No finding is shown in the bench it is about. The checker classes run among stubs under Verilator; no regression test is shown to pass or fail differently; the one testable prediction is untested, and the maintainers have not answered. A reviewer treats the findings as hypotheses about OpenTitan. | conf 329-330: "Nothing has been reproduced in the OpenTitan dvsim bench or on a commercial simulator."; conf 453-455: "the prediction is neither confirmed nor refuted"; conf 511: "No maintainer response is recorded." |
| 2 | The reference is not trustworthy and the confirmation is circular. The oracle was written by a language model, revised after its only audit, and found to contain defects; the auditors are instances of the same model; no engineer has read anything. "Confirmed" in every table means agreement of a model with itself. | conf 347-349: "The authors and the auditors of each component, experiment and audit are AI agents (Claude models) of one model family under one human-directed lead. No verification engineer has reviewed any component."; conf 343-344: "Each oracle was audited in an earlier revision than the one in use." |
| 3 | The formal method does not earn its place. The formal object is a hand-written port whose agreement with the classes is sampled; no class was found by the search unguided; the bounded statements cover single corners and, by the paper's own quotation, say little. The escape findings come from directed traces, reading and mutants. | conf 335: "No class was found without guidance"; conf 218-219: "A statement obtained on a port transfers to the classes only through this sampled agreement, which is not a proof."; conf 490-491: "One bounded statement stands, for a single corner of the slice."; conf 504: "``are correct and say little''" |
| 4 | The contribution over prior work is not delimited and there is no baseline. The paper concedes that two-direction formal verification of a checker dates from 2011 and that replay is established practice, runs no mutation tool on the same scoreboards, and reproduces the blind spots of the closest prior work with that work's guidance. | conf 94-96: "Formal verification of a production checker in both directions is prior work ... no claim of priority is made."; conf 630-633: "the results on the earlier checker versions reproduce them with that guidance ... no mutation baseline was run here." |
| 5 | The findings that are confirmed have little practical weight, and none can be reproduced. The headline false alarm is nearly unreachable; the PATTGEN false alarms are a limitation the bench already marks; several escape mutants are contrived; the slices are one channel, one pattern, one command; the repository is private. | conf 111-112: "is nearly unreachable by the existing regression (an estimated $5\times10^{-5}$ per seed)"; conf 471-472: "a limitation that the upstream bench marks and avoids; they are not reachable by the regression"; conf 464: "a mutant that the audit labels contrived"; conf 661: "No other result of this paper can be reproduced without access to the repository." |

A sixth objection concerns form: a ten-page body with 64 pages of appendices, in which the
audit process occupies as much space as the technical results, reads as a project status
report (conf 516-567).

## 7. Required corrections

Lines of `main.tex`; the conference line is given where the body carries the text. The
appendix part of `main_conf.tex` is regenerated from `main.tex` after items 1 to 9.

| # | File and line | Correction | Ref. |
|---|---|---|---|
| 1 | `main.tex` 1213-1215; conf 533-535 | Replace "five of the nine confirmed items of E07 state that something is not an escape or is a dead check" by "six of the nine confirmed items of E07 state that something is not an escape (three) or is a dead check (three)". | N1 |
| 2 | `main.tex` 1402-1405, 1631, 1643-1645, 2006, 2033 | Benchmark: replace "The expansion is validated by its author only" and "audit in progress" by "The expansion was audited once (`bench/AUDIT_02.md`): not fit to score agent attempts; a delayed copy of the unmodified RTL output passes the PWM escape and RTL-fault tasks at full reward, and the bundle given to the agent holds the answer of five instances. The corrections are not applied." Delete the `\todo` for the audit of the expanded benchmark or restate it as a re-audit after corrections. In `tab:plan` write "audits of the benchmark graders (two)". | N2 |
| 3 | `main.tex` 1569-1571 | Replace "the PWM source figures rise and the PWM netlist figure does not" by "the PWM source figures rise; the PWM netlist figure moves from 0.015 to 0.016 per distinct behaviour and to 0.013 per distinct trace". | W6 |
| 4 | `main.tex` 744-745 | Replace "the first class is stated with its four-part qualification under (A)" by "the first class is the late-enable class \qualshort". | D1 |
| 5 | `main.tex` 693; conf 393 | Replace "lead comparison cannot fire" by "lead comparison vacuous in the slice (bench time unit secondhand)". | B2, K3 |
| 6 | `main.tex` 171 | Replace "with the testbench hidden from the engines" by "with the testbench kept apart from the engines". | F5 |
| 7 | `main.tex` 4443-4444 | Caption: after "as reported by the authoring agent" add "; the audit re-examined 64 sampled witnesses, and 8 of 9 control stages ended in a time-out; the counts are not audited beyond that sample". | N3 |
| 8 | `main.tex` 1456-1458; 1446-1447 | After "each cell at the widest level" add ", and at the narrowest level the cells of \code{PREDIV}, \code{POLARITY}, a longer \code{LEN}, a larger \code{REPS}, either inactive level, an early start and an early done interrupt". After "52 of them outside the bounds" add ", 12 race-dependent and 12 kept out of the cells by the oracle". | N4, N5 |
| 9 | `main.tex` 1834-1835; 1392, 1516 | Replace "quoted from the search record's reading and not re-checked by the audit" by "whose first half the audit quotes and whose second half rests on the search record". For E10 write "a draft results document exists in the working tree (uncommitted)". | F6, N6 |
| 10 | conf 632-633 | Replace "Mutation-based qualification \cite{certitude} needs no specification model and cannot detect a false alarm; no mutation baseline was run here." by "Mutation-based qualification \cite{certitude} is known here through the prior art's description only; no mutation baseline was run here." | K1 |
| 11 | conf 599-601 | Replace "one named work that bears on the two-direction question remains unread in full \cite{beyondmutation}" by "three cited works are known by their abstracts only \cite{beyondmutation,jard2000,clarke2000} and one was read in part \cite{jahangirova2016}". | K2 |
| 12 | conf 485 | After "no false alarm was found (both confirmed)" add ". Master rejects a design whose trail is one half period longer than the unmodified design's (60 of 60 configurations) although the documentation gives a minimum: it is incomplete against a legal alternative implementation, which is not a false alarm in the sense of Section~\ref{csec:background}". | K4 |
| 13 | conf 450-452 | After "at most 5 core cycles" add ", a range that by the audit's reading excludes the typical regression timing". | K5 |
| 14 | conf 478; 498-499; 470 | "Four bounded statements per version stand (one of them about the oracle)"; "which, by reading, the regression sends only with the scoreboard disconnected"; "with two defects of the oracle in view, one of which makes it under-report". | K6 to K8 |

Observations that concern other files (not edited): `paper/AUDIT_02.md`, Section 3.1, item 3
("Five of the 9 confirmed E07 items"; six); `paper/README.md`, Section 2 and the subject of
commit `cb68708` ("main text 1 to 10"; the body ends on page 11), and Section 2a (benchmark
"audit in progress"); `AGENTS.md`, Sections 1 and 7.2, which describe the upstream correction
as awaiting a decision, the paper as a second draft and the benchmark as not re-audited.

## 8. Not checked

1. The 3421 rows that `AUDIT_02.md` ruled VERIFIED, and any text of `main.tex` that is
   unchanged since `eb59b61` and was not flagged there. This file is not a re-audit.
2. No primary source of any external work; the live upstream issue, its comments and the gist.
3. `docs/patent/` was not read.
4. The appendix part of `main_conf.tex` beyond the line-by-line comparison with `main.tex`.
5. The mapping of the four classes named at line 3301-3302 to the four items of
   `docs/AUDIT_E05.md:377-378` was made by content, not by a table of the audit.
6. `bench/AUDIT_02.md` was read in its header and verdict table only (lines 1 to 58); its
   findings were not re-executed.
7. Whether the pilot rerun and the corrected E09 are in progress (statements of the author).
8. PDF layout beyond page count, the position of the body's end and the absence of undefined
   references; overfull boxes were not inspected.
9. `refs.bib` field by field (unchanged since the third draft by `git diff --stat`).
