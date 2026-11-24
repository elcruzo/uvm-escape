# paper/: fourth draft of the project paper, revised after `AUDIT_03.md`

Date: 2026-11-24. Status: fourth draft. It applies the corrections of `paper/AUDIT_02.md` (audit
of the third draft: ready after listed corrections) and states E09 at the ceiling of
`docs/AUDIT_E09.md`. `paper/AUDIT_03.md` checked the fourth draft (84 of 92 rows fixed; 14 corrections
and findings N1 to N6 required); this revision applies them and is not itself checked. Not submitted anywhere. Author: Ayomide
Caleb Adekoya, Tapeout Labs.

## 1. Files

| File | Content |
|---|---|
| `main.tex`, `main.pdf` | The full paper: main text, bibliography, seven appendices. |
| `main_conf.tex`, `main_conf.pdf` | Conference-length version after the cut plan of `AUDIT_02.md`, Section 6.4. Its body is written separately; its appendices are the sections of `main.tex` (method, setup, results per target, audits, preliminary work, threats, related work, planned versus done) and the appendices of `main.tex`, copied by script. Every number of its body occurs in `main.tex` (checked mechanically on numeric tokens). After an edit of `main.tex` the appendix part must be regenerated. |
| `refs.bib` | Sixteen entries; unchanged in this draft. |
| `AUDIT_01.md`, `AUDIT_02.md`, `AUDIT_03.md` | Audits of the first and third drafts and the check of the fourth. Not edited here. |
| `check_quotes.py` | Checks every `\pquote` against `docs/PRIOR_ART_VERIFIED.md`, `docs/NOVELTY_SEARCH.md` and `docs/AUDIT_NOVELTY_SEARCH.md`; lists every marked gap; counts `\qual`. Changed in this draft: optional file argument; the docstring no longer announces a check the code does not make; for each quotation it prints the records that contain it and the citation keys near it, and it lists plain-quoted strings of four words or more found verbatim in no record of `docs/`, `upstream/`, `bench/` (aids for reading; the exit status depends on `\\pquote` only). |

## 2. Build

```
cd paper
tectonic main.tex && tectonic main_conf.tex
python3 check_quotes.py && python3 check_quotes.py main_conf.tex
```

Build status on 2026-11-24, tectonic 0.16.9, no undefined reference, no overfull box:

| File | Pages | Main text | References | Appendices | `check_quotes.py` |
|---|---|---|---|---|---|
| `main.pdf` | 72 | 1 to 32 | 33 | 34 to 72 (39 pages) | 17 of 17 quotations, exit 0; 38 marked gaps |
| `main_conf.pdf` | 75 | 1 to 11 (the body ends on page 11, where the references begin; about ten and a half pages) | 11 | 12 to 75 (64 pages) | 16 of 16 quotations, exit 0; 36 marked gaps |

Each numeric token of the conference body occurs in `main.tex` (script, 2026-11-24).

## 2b. Corrections of `paper/AUDIT_03.md`, Section 7: state

Applied: items 1 to 14 and N1 to N6. N1 was verified against `docs/AUDIT_E07.md` before writing
(confirmed rows K3 master, K8b master and the late launch are not escapes; D2, D3, D5 are
confirmed dead checks: six of nine). N2: the benchmark is stated as audited twice and not fit
(`bench/AUDIT_02.md`: 21 false accepts in 199 auditor submissions), with no instance count as a
result. E10: a committed, unaudited results document; no number. U1, U2, U3 and U5 are kept as
marked gaps (three `\todo` added). The measures are stated at commit `90c8c33`. Not done: the
remarks of `AUDIT_03.md`, Section 3.5, on never-referenced labels, on the definition given three
times and on the letter "R" in Appendix E; the title.

## 2a. Corrections of `paper/AUDIT_02.md`, Section 9: state

Applied: items 1 to 18, 20 to 34, 36 to 39, and of item 35 the reference targets, the empty
subsection, the heading and the CSRNG generator wording. Item 19 (benchmark instance counts):
the counts are omitted, since `bench/STATUS.md` (commit `2b183ec`) now states 55 of 55 validated
by the author and the audit is in progress. Item 15 (E10): stated as work in progress without
numbers. Item 40: partly (see `check_quotes.py` above). Not done: Section 5.3, item 3 of the
audit (labels and tables that are never referenced); the title (Section 6.5; the owner's
decision). The late-enable finding carries `\qualshort` or `\qual` in each sentence the audit
lists (D1 to D8); the five sentences the audit rules compliant by context are unchanged.

## 3. Structure

| Part | Content |
|---|---|
| 1 Introduction | Position against prior work; contribution list from the novelty record, Section 6.2; what is not claimed |
| 2 Background and definitions | Checker, trace, escape, false alarm, anchoring, problem statement |
| 3 Method | Two-layer oracle; port and differential replay; two searches; exclusion and unreached covers; replay as acceptance gate; calibration; the audit step |
| 4 Experimental setup | Four IPs at two commits; slices table; port validation; tools; scale; cost |
| 5 Results | Scope of every result (stated once); consolidated cross-target table; PWM; PATTGEN; SPI Host; CSRNG; upstream report |
| 6 What the audits changed | Verdict counts of the five audits; kinds of overstatement; what the step protects against and what it does not |
| 7 Preliminary work | Soundness matrix (E09, audited once; audit not reviewed); derived checker model; first mutant-corpus pilot; ScoreboardBench |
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

## 5. Scale

The paper states scale as targets, versions, mechanisms, mutants and stored trace files (1432 for
E02 to E08: 198, 3, 86, 93, 579, 174, 299; files with the `---` separator line under `results/`).
File counts and bytes of `results/` are no longer printed (`AUDIT_02.md`, Section 4.7, item 2).

## 6. Marked gaps

`python3 check_quotes.py`: 38 `\todo` entries in `main.tex` (36 in `main_conf.tex`). By subject:
full-bench (dvsim) reproduction; re-audit of second revisions and of the oracle revisions in
use; corrected E09 with a pre-registered grid; synthesizable back end (E10); rerun of the corpus
pilot; re-audit of the benchmark after its corrections; agent evaluation; human baseline; human expert review;
mutation baseline; large-scale campaign; maintainers' response upstream; PWM blink and heartbeat
queries over all gaps; E01 (stored triage output; rerun on oracle revision 2); records and
reproducibility (sv2v in the image; SymbiYosys commit for E03 and E08; cost and memory; setup
script; archived release; stored outputs of the sv2v check and of the branch check; comparison
of the stored upstream texts with the live issue and gist).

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
| 13 | E09: the by-requirement summary metric; a sound cell stated for the real classes, for a requirement as a whole or without "default waveform"; sub-spaces "fixed in advance"; any PWM statement | `docs/RESULTS_E09.md` | Only the justified sentences of `docs/AUDIT_E09.md`, Section 11.4 |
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
