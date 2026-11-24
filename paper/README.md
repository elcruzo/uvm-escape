# paper/: third draft of the project paper

Date: 2026-11-24. Status: third draft. It reports four targets (E04 to E08, each as corrected to
its audit), applies the items of `docs/SELF_REVIEW_02.md` and `docs/FACT_CHECK_LEDGER.md` that
concern `paper/`, and takes related work and the contribution statement from
`docs/NOVELTY_SEARCH.md` (revision 2) and `docs/AUDIT_NOVELTY_SEARCH.md`. The first draft was
audited (`paper/AUDIT_01.md`); the second was fact-checked; this draft is neither audited nor
fact-checked. Not submitted anywhere. Author: Ayomide Caleb Adekoya, Tapeout Labs.

## 1. Files

| File | Content |
|---|---|
| `main.tex` | The paper: main text, bibliography, seven appendices. |
| `refs.bib` | Sixteen entries. Only works whose existence and bibliographic data the novelty audit confirmed, with the fields the record holds; eleven entries of the previous draft that the audit did not examine were removed. |
| `AUDIT_01.md` | Audit of the first draft. Not edited here. |
| `check_quotes.py` | Checks every `\pquote` against `docs/PRIOR_ART_VERIFIED.md`, `docs/NOVELTY_SEARCH.md` and `docs/AUDIT_NOVELTY_SEARCH.md`; lists every marked gap. Changed in this draft: the two novelty files were added as admitted sources. It counts `\qual` occurrences and does not check that each stating sentence has one. |
| `main.pdf` | Build output of 2026-11-24. |

## 2. Build

```
cd paper
tectonic main.tex            # tectonic 0.16.9; the only TeX engine on the reference workstation
python3 check_quotes.py      # exit 0: every quotation found; prints the marked gaps
```

Build status on 2026-11-24: succeeds, 71 pages (A4, 11 pt): main text pages 1 to 31,
references pages 32 to 33, appendices pages 34 to 71 (38 pages). No undefined reference or
citation, no overfull box. `check_quotes.py`: 17 of 17 quotations found, exit 0; 36 marked gaps.

## 3. Structure

| Part | Content |
|---|---|
| 1 Introduction | Position against prior work; contribution list from the novelty record, Section 6.2; what is not claimed |
| 2 Background and definitions | Checker, trace, escape, false alarm, anchoring, problem statement |
| 3 Method | Two-layer oracle; port and differential replay; two searches; exclusion and unreached covers; replay as acceptance gate; calibration; the audit step |
| 4 Experimental setup | Four IPs at two commits; slices table; port validation; tools; scale; cost |
| 5 Results | Scope of every result (stated once); consolidated cross-target table; PWM; PATTGEN; SPI Host; CSRNG; upstream report |
| 6 What the audits changed | Verdict counts of the five audits; kinds of overstatement; what the step protects against and what it does not |
| 7 Preliminary work | Soundness matrix (E09, unaudited); derived checker model; mutant-corpus pilot; ScoreboardBench |
| 8 Threats to validity | T0 to T11 |
| 9 Related work | From the novelty record; terminology; limits of the search |
| 10 Planned versus done; 11 Conclusion; Artifact statement | |
| Appendices A to G | Audits; PWM false alarms in detail; PWM escapes; PATTGEN; SPI Host; CSRNG; preliminary work |

## 4. Rules of the draft

The rules are the header comment of `main.tex` (items 1 to 12). In short: every number has a
`% src:` comment and follows the stored data where a document is uncorrected; gaps are
`\todo{...}`; quotations only through `\pquote` from the three admitted records; each E02
statement carries the four-part qualification of `AGENTS.md` rule 3.1.6 with the trigger
condition `G >= 5P + 3 + skew`; each claim of E04 to E08 carries its audit verdict and is capped
by the audit's list of surviving claims; second-revision material is marked not audited; rates
are estimates; no claim of priority; preliminary work stays in Section 7.

Self-check of 2026-11-24 (`grep` on non-comment lines): "first" occurs only as an ordinal
("first revision", "first after reset"); "novel" only in "novelty record"; "new" only inside a
verified quotation, in a paraphrase of the prior art ("new stimulus") and in "new-phase";
"unguided", "closure" and "bench-silent" only where a withdrawn or refuted claim is reported;
"complete" only in negations, in quoted or technical terms, or for a counted object ("complete
expected pattern"); "all", "every" and "never" where the source states the counted or bounded
universal, in method rules, or in quotations.

## 5. Scale of the stored data, as measured

Measured on tracked files at commit `2577408`. File counts and bytes are an inventory, not a
measure of evidence, and the paper says so.

```
$ git ls-tree -r -l 2577408 results/ | awk '{split($5,a,"/"); n[a[2]]++; s[a[2]]+=$4; N++; S+=$4} END {for (k in n) print k, n[k], s[k]; print "TOTAL", N, S}'
$ for d in e07 e08; do find results/$d -name '*.txt' -print0 | xargs -0 grep -l '^---' | wc -l; done
```

| Directory | Files | Bytes | Trace files (`.txt` with a `---` line) |
|---|---|---|---|
| E01 (four top-level files) | 4 | 58 459 | 0 |
| E02 (`e02_late_enable.json`, `e02_traces/`) | 199 | 604 051 | 198 |
| `e03` | 5 | 3 892 | 3 |
| `e04` | 199 | 3 585 039 | 86 |
| `e05` | 155 | 538 920 | 93 |
| `e06` | 669 | 3 893 276 | 579 |
| `e07` | 208 | 64 188 841 | 174 |
| `e08` | 491 | 16 251 419 | 299 |
| `e09` | 542 | 2 388 086 | not counted |
| `extraction` | 21 | 1 916 275 | 0 |
| `scale_pilot` | 7 | 210 050 | 0 |
| `nightly` | 1 | 39 876 | 0 |
| Total | 2501 | 93 678 184 | 1432 for E02 to E08 |
| Audited experiments (E04 to E08) | 1722 | 88 457 495 | |
| The rest | 779 | 5 220 689 | |

The trace counts of E02 to E06 were measured at `b5c917d` for the previous draft and those
directories hold the same number of files now; E07 and E08 were counted in the working tree.

## 6. Marked gaps

`python3 check_quotes.py`, 2026-11-24: 36 `\todo` entries. Several subjects appear in the text
and again in the table of Section 10 or in Section 7. By subject, 20 distinct gaps:

| Subject | Gaps |
|---|---|
| Full-bench reproduction (dvsim) | 19, 26 |
| Re-audit of second revisions and of the oracle revisions in use | 5, 20, 23 |
| Audit of E09 | 6, 12, 24 |
| Synthesizable back end of the derived model (E10) | 7, 13 |
| Corrected rerun of the corpus pilot | 8, 14, 25 |
| Audit of the expanded benchmark | 9, 15, 29 |
| Agent evaluation | 10, 16, 30 |
| Human baseline | 11, 17, 31 |
| Human expert review | 18, 28 (and part of 5) |
| Mutation baseline | 21, 27 |
| Large-scale campaign | 22 |
| Maintainers' response upstream | 4 |
| Blink and heartbeat queries over all gaps (PWM) | 36 |
| E01: stored triage output; rerun on oracle revision 2 | 34, 35 |
| Records and reproducibility | sv2v in the image (1); SymbiYosys commit (2); cost and memory (3); setup script (32); archived release (33) |

Stated in prose and not as a `\todo`: one work ("Beyond Mutation Coverage") read as an abstract
only; the ACM Digital Library, Google Scholar and DBLP not searched.

## 7. Claims of the results documents that the paper does not carry

| # | Claim | Where | Treatment |
|---|---|---|---|
| 1 | "Closure" of the PWM false-alarm direction | E04 rev. 1 | Reported as refuted |
| 2 | Bounded statements for the PWM escape direction | E05 rev. 1 | Reported as withdrawn |
| 3 | "Closure by exclusion"; guarantee "inside the regression range" | E06 rev. 1 | Reported as true by construction; a corner of the range |
| 4 | "Unguided", "without guidance" | E03 (withdrawn 2026-11-24), E05, E06 | Not carried; the audits' wording |
| 5 | M-SUBBEAT, the late-start realisation of M-START, PATTGEN class E6 as escapes | E05, E06 | Reported as refuted |
| 6 | SPI Host K4a, K6c, K7b as escapes | E07 rev. 1 | Reported as refuted (each rests on a reading that is not forced; K7b is covered by a sequence check, by reading) |
| 7 | CSRNG: "bench-silent"; "no false alarm"; sequence-producibility counts; K1' as a separate mechanism; K3 and K5 as escapes; any bounded statement beyond one generated word | E08 rev. 1 | Withdrawn label reported as such; false alarms recounted; the rest not carried |
| 8 | "C1 is the rarest reachable class" | E04 rev. 2 and its audit | Replaced: rarer than S1 and C2; C3 and C4 rarer still |
| 9 | The public nightly report "predates" the current scoreboard | `docs/EVIDENCE_NIGHTLY.md`, E04 rev. 2, upstream comment 1 | Replaced: produced with the earlier scoreboard; "predates" not established |
| 10 | Values that the fact check found wrong and that the documents still carry: 14 template substitutions (17), 154 re-executed witnesses (157), 3 min 55 s (3 min 54 s), E02 gaps "14, 15, 18, 19, 22, 23" (2 to 15, 18, 19, 22, 23) | E02, E03, audit of E02, audit of E06 | Corrected from the data |
| 11 | Second-revision material: C2 trigger rule and its 3500 runs; C2 at period 4; `m_restart`; `pda_glitch`; second-pattern survival; SPI Host and CSRNG follow-up measurements | E04 to E08 rev. 2 | Reported as not audited, or omitted; not used for a verdict |
| 12 | Mutant rates as regression escape rates | E06, E07, E08 | Not carried: single-pattern or single-stream acceptance rates |
| 13 | E09: any SOUND or ESCAPE cell as a result; any PWM statement | `docs/RESULTS_E09.md` | Reported as the authoring agent's unaudited report |
| 14 | Extraction: unrestricted agreement with the real classes; fault classes "eliminated"; effort per IP; "derived mechanically" without the hand-written line counts | `docs/EXTRACTION_STUDY.md` | Agreement stated as refuted in general; line counts in the same sentence |
| 15 | Corpus pilot: a single headline escape rate; "1,852 generated mutants" (1,830 generated and 22 planted); "0 false alarms in 96"; the comparison with the prior-art mutant study; throughput projections | `docs/RESULTS_SCALE_PILOT.md` | Rates only as a table under several denominators; the rest not carried |
| 16 | Pilot audit: "ten corrections" (commit subject) | git log | The audit file lists twelve; the file is followed |
| 17 | Novelty record, Section 6.3: priority; independence of the oracle or replay as a distinction; any contribution claim for extraction or the matrix | `docs/NOVELTY_SEARCH.md` | None made |

## 8. Observations that concern other files (not edited)

1. `docs/RESULTS_E02.md` (14 substitutions; the gap list), `docs/RESULTS_E03.md` (3 min 55 s),
   `docs/RESULTS_E04.md` and `docs/AUDIT_E04.md` ("rarest"), `docs/AUDIT_E06.md` and
   `docs/RESULTS_E06.md` (154), `docs/EVIDENCE_NIGHTLY.md` ("predates"), `docker/README.md`
   (1.49 GB unpacked) still carry values that the fact check found wrong.
2. The per-version counts of the SPI Host rows in the consolidated table are an assignment of
   the audit's rows to versions made for this paper; the audit prints totals only.
3. `bench/STATUS.md`, `bench/ROADMAP.md` and `docs/EXTRACTION_STUDY.md` have uncommitted
   changes; the paper's benchmark subsection follows the working-tree files, and the extraction
   subsection follows what the audit examined (commit `47d58d8`).
4. The image `tapeout-toolchain:20261123` lacks `sv2v`.
