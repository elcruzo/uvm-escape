# paper/: second draft of the project paper

Date: 2026-11-24. Status: second draft. The first draft was audited (`paper/AUDIT_01.md`, verdict:
fit with listed corrections) and revised once; this draft incorporates experiments E04, E05 and
E06 as corrected to their audits. The second draft has not been audited. Not submitted anywhere.
Author: Ayomide Caleb Adekoya, Tapeout Labs.

## 1. Files

| File | Content |
|---|---|
| `main.tex` | The paper. One file, standard `article` class. |
| `refs.bib` | Sixteen entries, unchanged in this draft. Five contain only fields read in a primary source or in `docs/PRIOR_ART_VERIFIED.md`; eleven contain only the fields that `docs/LANDSCAPE.md` records for an entry it marks VERIFIED. |
| `AUDIT_01.md` | Audit of the first draft by a separate agent. Not edited here. |
| `check_quotes.py` | Checks every quotation of arXiv:2611.26588 against `docs/PRIOR_ART_VERIFIED.md` and lists every marked gap. Unchanged. |
| `main.pdf` | Build output of 2026-11-24. Regenerate after any edit. |

## 2. Build

| Tool | Present on the reference workstation (`which`, 2026-11-24) |
|---|---|
| `pdflatex`, `latexmk`, `xelatex`, `lualatex` | No |
| `tectonic` | Yes: `/opt/homebrew/bin/tectonic`, version 0.16.9 |

```
cd paper
tectonic main.tex            # runs TeX, BibTeX and the reruns; writes main.pdf
python3 check_quotes.py      # exit 0: every quotation found; prints the marked gaps
```

With a TeX Live installation the equivalent is `pdflatex main && bibtex main && pdflatex main &&
pdflatex main`; this path was not tested.

Build status on 2026-11-24: succeeds, 45 pages (A4, 11 pt), no undefined reference, no overfull
box reported. `check_quotes.py`: 6 of 6 quotations found, exit 0; 29 marked gaps.

Packages used: `geometry`, `fontenc`, `amsmath`, `amssymb`, `booktabs`, `tabularx`, `array`,
`placeins`, `xcolor`, `url`, `hyperref`.

## 3. Rules of the draft

1. **Every number has a source.** Each number in `main.tex` is followed by a comment
   `% src: <file>` naming the repository file that backs it.
2. **Gaps are marked, not filled.** A result that does not exist is written `\todo{...}`, which
   prints in red. Section 5 lists the gaps.
3. **Quotations.** Every quotation of arXiv:2611.26588 is written with `\pquote{...}` and must
   occur verbatim in `docs/PRIOR_ART_VERIFIED.md`; `check_quotes.py` enforces this. No other paper
   is quoted. Statements about other work come from `docs/LANDSCAPE.md` entries marked VERIFIED
   there and are paraphrased.
4. **E02.** Every sentence that states the E02 finding with its run counts carries `\qual` or
   `\qualshort`: the audit examined the 640-run dataset (99 false alarms); the 990-run figures
   come from a later, unaudited run.
5. **Agents.** The components, experiments and audits were produced by AI agents (Claude models)
   under one human-directed lead. Section 3.9 defines "independent" accordingly; Section 6.1 and
   T0 state what that does and does not protect against.
6. **Audit status travels with the claim.** Every class from E04, E05 and E06 carries its
   verdict (confirmed / confirmed with qualification / refuted) in the same sentence or table
   row. The ceiling for a claim is the section "claims a paper may make" of the audit
   (`docs/AUDIT_E04.md` 6, `docs/AUDIT_E05.md` 7, `docs/AUDIT_E06.md` 8). Where a results
   document and its audit differ, the audit is followed.
7. **Second revisions are unaudited.** Material that exists only in a second revision (the C2
   trigger rule and its 3500 runs, the 12 traces at period 4, the run-2 reproduction of G1 to G5,
   the mutants `m_restart` and `pda_glitch`, the second-pattern experiment, the clock-ratio
   emulation on 20 configurations) is labelled "not audited" and is not used to raise a verdict.
8. **Rates are estimates.** Every regression rate is labelled an estimate from source reading,
   with the author's and the auditor's figures side by side (Table 9).
9. **In progress is not a result.** SPI Host and CSRNG are described in Section 10 by what
   exists; nothing about them appears in Section 5.
10. **Planned work.** The large-scale campaign is planned and has not been run. No statement
    reports an agent evaluation.
11. **Register.** Formal and declarative, per `AGENTS.md`, Section 9.

## 3a. Corrections of `paper/AUDIT_01.md`, Section 9: state in the second draft

| # | Correction | State |
|---|---|---|
| 1 | Audit verdict attached to the 640-run dataset; 990-run dataset a later, unaudited run; 8 of 108 at the reachable period | Kept (`\qual`, `\qualshort`, Section 5.2.1, Table 7 caption, conclusion). The abstract no longer quotes the E02 run counts |
| 2 | Disclosure that authors and auditors are AI agents under one lead | Kept and extended (abstract, Sections 3.9, 6.1, T0, conclusion) |
| 3 | Reconcile with `results/e04/`, `results/e05/` | Applied: Sections 5.2 and 5.3 report E04 and E05 as corrected to `docs/AUDIT_E04.md` and `docs/AUDIT_E05.md`; no statement of absence scoped to E01 to E03 remains |
| 4 | Port/real-class divergence in the D1 configuration | Applied: class C4 (Section 5.2.3), conditional on the start-up reading; replay start-up correction in Section 3.6 |
| 5 | Two-direction framing is published; MCY, Certitude, GateTruth, CVDP; unread items; search limits | Kept (introduction, Section 8, T11, T12) |
| 6 | "Audited" only for first revisions | Kept and extended to the experiment audits (Section 3.9, T3, T5) |
| 7 | E01 wording | Kept (Section 5.1); E01 is no longer in the abstract |
| 8 | Fix evaluation | Kept and extended (Section 5.5): the change removes C1 only; the issue is filed |
| 9 | PATTGEN state; re-measured scale | Applied: PATTGEN results in Section 5.4; scale re-measured at `b5c917d` |
| 10 | Staggered-enable estimate; gaps 16 and 17; name collision; "independent code path" | Kept |

Hidden gaps of the audit: H3 (T12), H4 (T11), H5 (Section 8), H10 (Section 4), H11 (Section
5.2.1), H12 (Section 4) are kept.

## 4. Scale of the data, as measured

Measured on tracked files at commit `b5c917d` (the working tree of `results/` is identical):

```
$ git ls-tree -r -l b5c917d results/ | awk '{n++; s+=$4} END {print "files", n, "bytes", s}'
files 1232 bytes 8723718
$ find results -name '*.txt' -print0 | xargs -0 grep -l '^---' | wc -l          # trace files
959
$ find results -name '*.txt' -print0 | xargs -0 grep -L '^---' | wc -l          # other .txt records
23
$ find results -type f | sed 's/.*\.//' | sort | uniq -c
   1 html   224 json   6 log   2 md   17 out   982 txt
$ git ls-tree -r -l b5c917d harness/replay/validation/ | awk '$5 !~ /RESULTS/ && $5 ~ /\.txt$/ {n++; s+=$4} END {print n, s}'
56 397528
```

| Quantity | Value |
|---|---|
| Files under `results/` | 1232 |
| Bytes under `results/` | 8 723 718 (8.7 MB) |
| Trace files (a `.txt` file with a `---` separator line) | 959: E02 198, E03 3, E04 86, E05 93, E06 579 |
| Bytes of those traces | 2 430 572 (E02 247 314; E03 1 217; E04 1 613 979; E05 122 130; E06 445 932) |
| Trace cycles in those files (non-empty lines after the first `---`) | 222 142 (E02 28 131; E03 72; E04 133 654; E05 13 295; E06 46 990) |
| Other files | 224 JSON, 6 log, 17 out, 2 md, 1 html, 23 `.txt` records that are not traces |
| By directory (files, bytes) | top level 5, 415 196; `e02_traces` 198, 247 314; `e03` 5, 3 892; `e04` 199, 3 585 162; `e05` 155, 538 920; `e06` 669, 3 893 358; `nightly` 1, 39 876 |
| Replay validation traces (`harness/replay/validation/`) | 56 files, 397 528 bytes |
| Start-up fidelity record (`harness/replay/validation/startup_fidelity_compare.json`) | 1024 runs (E02 990, E03 4, E05 30); 0 verdict changes; 1 run with a changed compare count |

This is megabytes on two IPs. It is not a large corpus, and the paper says so in Section 4, in
T10 and in Section 10.

## 5. Marked gaps

Output of `python3 check_quotes.py`, 2026-11-24: 29 gaps.

```
  1. record the SymbiYosys commit used for E03
  2. add sv2v to the image
  3. run E01--E03 in `tapeout-toolchain:20261123` and record the outputs
  4. re-run E01 on oracle revision 2 and report both layers
  5. full-bench reproduction: run the current PWM tests at a few hundred seeds, or the directed S1 and late-enable configurations, in the dvsim bench; requires a simulator that runs it
  6. repeat the blink and heartbeat queries with the trigger rule of Section 5.2.2 as the assumption, over all gaps below the late-enable bound
  7. apply the three requested corrections to the PATTGEN oracle and obtain an independent audit of its second revision; rerun E06 where a verdict depends on them
  8. record the maintainers' response to issue 32615 and to the follow-up
  9. record elapsed cost per component and peak memory per run
 10. re-audit of the second revisions of E04, E05 and E06, and audit of the oracle revisions in use, by an agent that has seen neither the first audits nor the authors' responses; review by a verification engineer
 11. human expert review of the oracles, the ports, the replay engines and the claims of Section 5
 12. independent audit of PWM oracle revision 2 and of PATTGEN oracle revision 2
 13. run an open-source mutation qualifier on the same scoreboards as a baseline
 14. read both (entries A20 and A19 of `docs/LANDSCAPE.md`) before the benchmark is positioned; repeat the literature search in IEEE Xplore, the ACM Digital Library and the 2026 DVCon, DAC and ICCAD programmes
 15. apply the earlgrey calibration of Section 5.3.1 to the two suspended tasks; then reinstate or withdraw them
 16. agent results: tasks passed, mean reward and cost per task, per setup, with three attempts per task
 17. human baseline on every task
 18. SPI Host: checker ports, replay engine, calibration against the RTL of each version, product machines, component audits, experiment and experiment audit
 19. CSRNG: the same, with calibration by simulation only
 20. large-scale campaign: size, targets and stopping rule to be fixed in a pre-registered plan
 21. re-audit of the oracle revisions in use and of the second revisions of E04 to E06
 22. reproduce in the dvsim bench: C1 at period 2 with a directed gap of 16 core cycles or more; the S1 configuration; M-FULLCYCLE; one PATTGEN mutant
 23. mutation qualifier on the same scoreboards
 24. review by verification engineers
 25. task count for v0.1
 26. agent evaluation: setups, attempts per task, results
 27. human baseline: engineers, time per task
 28. make the replay engines reproducible from `scripts/setup.sh`
 29. archive a tagged release and cite its identifier
```

Several gaps appear twice, once in the text and once in the table of Section 10. Grouped by
subject, 21 distinct gaps remain:

| Subject | Gaps |
|---|---|
| Further IPs (in progress) | SPI Host (18); CSRNG (19) |
| Full-bench reproduction | 5, 22 |
| Re-audit of oracle revisions and of second revisions | 7, 10, 12, 21 |
| Human work | expert review (11, 24); human baseline (17, 27) |
| Agent evaluation | 16, 26; task count (25) |
| Large-scale campaign | 20 |
| Formal follow-up | blink and heartbeat queries over all gaps (6) |
| Baselines and literature | mutation baseline (13, 23); unread related items and unsearched databases (14) |
| Benchmark | earlgrey calibration applied to the suspended tasks (15) |
| Upstream | maintainers' response (8) |
| Reproducibility and records | SymbiYosys commit (1); sv2v in the image (2); E01 to E03 in the container (3); E01 on oracle revision 2 (4); cost and memory (9); setup script (28); archived release (29) |

Gaps of the first draft that are now filled and removed: incorporation of E04 and E05; port
fidelity in the D1 configuration; the query with the late-enable class excluded; the unsound
query on the earlgrey checker and its replay; the calibration against the earlgrey RTL; the
upstream filing; escapes of the current checker; bounded statements; mutants per escape class;
the re-measurement of the data scale.

## 6. Claims of the results documents that the paper does not carry

Each item below appears in a results document (first or second revision) and is absent from the
paper, or appears only as a withdrawn or unaudited statement, because the audit does not support
it.

| # | Claim | Where | Treatment |
|---|---|---|---|
| 1 | "Closure" of the false-alarm direction; "every class" | E04, revision 1 | Reported as refuted (`docs/AUDIT_E04.md` 4.2) |
| 2 | Bounded statements that no further compared-and-matched escape exists | E05, revision 1 | Reported as withdrawn; no bounded guarantee (`docs/AUDIT_E05.md` 3.2) |
| 3 | "Closure by exclusion at the reference bounds" | E06, revision 1 | Reported as true by construction (`docs/AUDIT_E06.md` 3.3) |
| 4 | Found or rediscovered "without guidance" / "unguided" | E05, E06, revision 1; E03 | Replaced by the audits' wording; the E03 heading no longer uses the word |
| 5 | M-SUBBEAT and the late-start realisation of M-START as escapes; E6 (no done read) as an escape | E05, E06 | Reported as refuted |
| 6 | The C2 trigger rule in terms of the item lag, 3497 of 3500; C2 at period 4 (12 traces); `q = 0.21` point estimates | E04, revision 2 | Reported, marked not audited; not used for a verdict. The audit's regimes and ranges are the audited statement |
| 7 | `m_restart` at 105 of 200 as a realisation of M-START | E05, revision 2 | Reported as not measured by the audit; the audited evidence is 4 of 7 pin-level traces |
| 8 | `pda_half` as a realisation of the off-edge glitch; "each mutant is one textual substitution" | E06, revision 1 | Reported as withdrawn (race-dependent); labels from the audit |
| 9 | `pda_glitch`; the second-pattern survival figures | E06, revision 2 | Reported, marked replay-only and not audited |
| 10 | Mutant rates as regression escape rates; "with the regression's register sequence"; "bounded guarantee inside the regression range" | E06, revision 1 | Not carried; single-pattern acceptance rates; a corner of the regression range |
| 11 | D1 (missing output register) as a finding; D2 as "heartbeat with A > B does not reverse" | E05, revision 1 | D1 stated as prior art; D2 in the audit's narrowed wording |
| 12 | S1 as a checker defect of the standing of C1 to C3; any regression rate as a measured quantity; any statement about the upstream nightly on master | E04 | Not carried (`docs/AUDIT_E04.md` 6, "Not available as claims") |
| 13 | Remark A1 of E05 revision 2 (evidence at lead 3 to 4 also from the `eg_real` and `m_real` chains) | E05, revision 2 | Mentioned as a remark of the second revision, not audited |

## 7. Title

Working title: *Checking the Checker: Bounded Formal Conformance of Production UVM Scoreboards
against Documentation-Derived Oracles* (plural since PATTGEN was added).

A remark on the title: "bounded" promises bounded results. The draft now reports bounded
statements in the false-alarm direction only, for the checker ports, under listed assumptions,
and states that none exists in the escape direction. An alternative that describes the content
more exactly: *A UVM Scoreboard as the Artifact under Verification: Audited False Alarms and
Escapes in OpenTitan PWM and PATTGEN, and What the Audits Corrected*.

## 8. Observations that concern other files

These files were not edited (outside the scope of this work).

1. `artifacts/opentitan_pwm/PROVENANCE.txt` states that the attribution of commit `5f6c2406` to
   the prior-art paper "has not been checked against the paper text"; `docs/PRIOR_ART_VERIFIED.md`
   (C15, C16) has since checked it.
2. The stored E01 result files predate oracle revision 2 (`main.tex`, Section 5.1).
3. `docs/GLOSSARY.md`, entry "Closure", states that E04 and E05 pursue closure; after the audits
   neither is a closure. `bench/STATUS.md` and `bench/ROADMAP.md` still describe PATTGEN as having
   no result and the E05 calibration as not applied.
4. `docs/AUDIT_E06.md`, Section 2.2 item 1, counts four places of the upstream `TODO(#23219)`
   text per version; `grep` on the vendored files finds three lines per version. The paper gives
   no count.
5. `harness/csrng/SCENARIO.md` states that no CSRNG oracle exists; `spec_csrng/` now holds
   uncommitted oracle files. The paper describes them as in build.
6. The image `tapeout-toolchain:20261123` lacks `sv2v`, which every formal run with the RTL in
   the loop needs.
7. `paper/check_quotes.py`, docstring item 3, names "Section 5.2"; the E02 statement is now in
   Section 5.2.1.
