# paper/: first draft of the project paper

Date: 2026-11-23. Status: first draft, revised once after `paper/AUDIT_01.md` (verdict: fit with
listed corrections). Not submitted anywhere. Author: Ayomide Caleb Adekoya, Tapeout Labs.

## 1. Files

| File | Content |
|---|---|
| `main.tex` | The paper. One file, standard `article` class. |
| `refs.bib` | Sixteen entries. Five contain only fields read in a primary source or in `docs/PRIOR_ART_VERIFIED.md`; eleven contain only the fields that `docs/LANDSCAPE.md` records for an entry it marks VERIFIED. |
| `AUDIT_01.md` | Audit of the first draft by a separate agent. Not edited here. |
| `check_quotes.py` | Checks every quotation of arXiv:2611.26588 against `docs/PRIOR_ART_VERIFIED.md` and lists every marked gap. |
| `main.pdf` | Build output of 2026-11-23. Regenerate after any edit. |

## 2. Build

| Tool | Present on the reference workstation (`which`, 2026-11-23) |
|---|---|
| `pdflatex` | No |
| `latexmk` | No |
| `xelatex`, `lualatex` | No |
| `tectonic` | Yes: `/opt/homebrew/bin/tectonic`, version 0.16.9 |

Nothing was installed for this draft. Tectonic fetched the LaTeX support files it needs into
its own cache on the first run (network access; about one minute).

```
cd paper
tectonic main.tex            # runs TeX, BibTeX and the reruns; writes main.pdf
python3 check_quotes.py      # exit 0: every quotation found; prints the marked gaps
```

With a TeX Live installation the equivalent is `pdflatex main && bibtex main && pdflatex main &&
pdflatex main`; this path was not tested.

Build status on 2026-11-23 (revision): succeeds, 21 pages (A4, 11 pt), no undefined reference, no
overfull box reported. `check_quotes.py`: 5 of 5 quotations found, exit 0.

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
   there and are paraphrased; the author of the draft did not re-read those primary sources, and
   the paper says so (Section 6, T10).
4. **E02.** Every sentence that states the E02 finding carries `\qual` or `\qualshort`. Both say
   that the audit examined the 640-run dataset (99 false alarms) and that the 990-run figures
   come from a later, unaudited run.
5. **Agents.** The components and their audits were produced by AI agents (Claude models) under
   one human-directed lead. Section 3.7 defines "independent" accordingly and T0 states what
   that does and does not protect against. Do not write "independent audit" without that
   meaning being in force.
6. **Planned work.** The large-scale campaign is planned and has not been run. It appears in
   Section 9 only, in the column "Planned". No statement reports an agent evaluation.
7. **E04 and E05 are not incorporated.** They were running when the revision began and were
   committed before it ended (`docs/RESULTS_E05.md` with `docs/AUDIT_E05.md`; `docs/RESULTS_E04.md`,
   whose status line still carried an unfilled field at `e9fdc18`). By instruction the paper keeps
   its marked gaps, scopes every statement of absence to E01 to E03, and marks the incorporation
   as a gap. E05 reports escape classes on both checkers; the paper's "no escape established"
   is therefore true of E01 to E03 only and must be revised when E05 is merged.
8. **Register.** Formal and declarative, per `AGENTS.md`, Section 9.

## 3a. Corrections of `paper/AUDIT_01.md`, Section 9

| # | Correction | State |
|---|---|---|
| 1 | Audit verdict attached to the 640-run dataset; 990-run dataset presented as a later, unaudited run; 8 of 108 at the reachable period | Applied (`\qual`, `\qualshort`, abstract, Section 5.2 "Two datasets", Table 5 caption, conclusion) |
| 2 | Disclosure that authors and auditors are AI agents under one lead | Applied (abstract, Sections 3.1, 3.7, T0, T3, conclusion) |
| 3 | Reconcile with `results/e04/`, `results/e05/` | Deferred by instruction. Gaps kept; marked notes added; statements of absence scoped to E01 to E03. Both experiments were committed before the revision ended and remain to be merged |
| 4 | Port/real-class divergence in the D1 configuration | Deferred by instruction: marked notes in Section 3.2 and T5 |
| 5 | Two-direction framing is published; position against MCY, Certitude, GateTruth, CVDP; unread items; search limits | Applied (introduction, Section 7, T10, T11) |
| 6 | "Audited" only for first revisions | Applied (abstract, contributions, Section 3.7, related work) |
| 7 | E01 wording (96 further disagreements, combination of ambiguities, start-up excluded, caption) | Applied |
| 8 | Fix evaluation and "not proposed upstream" | Applied (Section 5.2, "A candidate fix and its evaluation", with the blink caveat) |
| 9 | PATTGEN state; re-measured scale; "whole of the evidence" | Applied (Table 9, Section 4) |
| 10 | Staggered-enable estimate; gaps 16 and 17 not sampled by E02; dangling reference; T9 qualified; name collision; "independent code path" | Applied |

Also applied from the audit's list of hidden gaps: H3 (no mutation baseline, T11), H4 (search
limits, T10), H5 (two unread items), H10 (SymbiYosys commit), H11 (one E03 witness trace not
stored), H12 (rendered files not all diffed). Not applied: the title (see Section 6).

## 4. Scale of the data, as measured

Measured on tracked files at commit `9a26ebf` (identical at `8cb7891` and at `f4e916a`, the commit
of the revision):

```
$ git ls-tree -r -l 9a26ebf results/ | awk '{n++; s+=$4; if($5 ~ /\.txt$/){t++; ts+=$4}} END {print "files", n, "bytes", s, "trace files", t, "trace bytes", ts}'
files 208 bytes 666402 trace files 201 trace bytes 248531
$ git ls-tree -r -l 9a26ebf harness/replay/validation/ | awk '$5 !~ /RESULTS/ {n++; s+=$4} END {print "validation traces", n, s}'
validation traces 56 397528
```

| Quantity | Value |
|---|---|
| Files under `results/` | 208 |
| Bytes under `results/` | 666 402 (0.67 MB) |
| Trace files under `results/` | 201 (198 of E02, 3 of E03) |
| Bytes of those traces | 248 531 |
| Trace cycles in those files (lines after `---`) | 28 203 |
| Replay validation traces (`harness/replay/validation/`) | 56 files, 397 528 bytes |
| Experiment runs | 800 (E01, traces not stored), 990 (E02, over 198 distinct traces), 2 formal runs with 4 witnesses (E03) |

This is megabytes and hundreds of stored traces. It is not a large corpus, and the paper says so
in the abstract, in Section 4 and in Section 9.

Not counted: `results/e04/` and `results/e05/` (untracked, in progress during the revision) and
anything under `build/` (not versioned).

## 5. Marked gaps

Output of `python3 check_quotes.py`, 2026-11-23 (revision): 38 gaps.

```
  1. incorporate `docs/RESULTS_E05.md` with `docs/AUDIT_E05.md`, and `docs/RESULTS_E04.md` once complete and audited; revise the statements of absence, Table 7 and Table 9 accordingly
  2. port fidelity in the one configuration of discrepancy D1 is addressed by E04 and by a change of the replay engine (commit e9fdc18), neither incorporated here
  3. record the SymbiYosys commit used for E03
  4. run E01--E03 in `tapeout-toolchain:20261123` and record the outputs
  5. add sv2v to the image
  6. re-measure when E04 and E05 are incorporated
  7. re-run E01 on oracle revision 2 and report both layers
  8. E01 on the earlgrey RTL against the earlgrey documentation
  9. Experiments E04 (the same query with the late-enable class excluded; port fidelity in one configuration) and E05 (the unsound query on both checkers; earlgrey calibration) were committed during this revision (`docs/RESULTS_E04.md`, incomplete; `docs/RESULTS_E05.md` with `docs/AUDIT_E05.md`). They are not incorporated. The gaps below describe E01 to E03.
 10. run with `X_LATE_EN`; report a second class or a bounded guarantee with its bound
 11. widen the configuration space
 12. record the unsound and incomplete queries of `conf_top` and `conf_top2` in `results/`
 13. no witness of the unsound query on the earlgrey checker is recorded; run it, replay each witness, and report
 14. record wall time and memory for every experiment
 15. human expert review of the oracle, the ports and the E02 claim
 16. independent audit of oracle revision 2
 17. E04 and the replay-engine change of commit e9fdc18 bear on this point; not incorporated
 18. file the upstream report and record the response
 19. run an open-source mutation qualifier on the same scoreboard as a baseline
 20. read both (entries A20 and A19 of `docs/LANDSCAPE.md`) before the benchmark is positioned; repeat the literature search in IEEE Xplore, the ACM Digital Library and the 2026 DVCon, DAC and ICCAD programmes
 21. apply the calibration of `docs/RESULTS_E05.md`, committed with an audit during this revision and not yet read into the tasks; then reinstate or withdraw
 22. agent results: tasks passed, mean reward and cost per task, per setup, with three attempts per task
 23. human baseline on every task
 24. campaign size, to be fixed in a pre-registered plan
 25. number of confirmed classes per IP and per direction
 26. E05 not incorporated, `docs/RESULTS_E05.md`
 27. master escapes, or a bounded guarantee with its bound
 28. E04 not incorporated, `docs/RESULTS_E04.md`
 29. unreached covers with depth and configuration space
 30. mutation qualifier on the same scoreboards
 31. review by verification engineers
 32. mutant per escape class
 33. E02 in the OpenTitan bench at period 2 with a directed gap of 16 core cycles or more
 34. task count for v0.1
 35. setups, attempts per task, results
 36. engineers, time per task
 37. make the replay engine reproducible from `scripts/setup.sh`
 38. archive a tagged release and cite its identifier
```

Grouped by what fills them:

| Filled by | Gaps |
|---|---|
| Merging work already committed | E05 with its audit; E04 once complete; the replay-engine change of `e9fdc18`; the earlgrey calibration applied to the suspended tasks |
| The planned campaign (further IPs, formal runs, mutants) | campaign size; confirmed classes per IP and direction; master escapes or bounded guarantees; unreached covers; mutants; wider configuration space; mutation baseline |
| Agent evaluation | agent results per setup with three attempts; setups; task count for v0.1 |
| Human work | human baseline; engineers and time per task; expert review of the oracle, ports and E02 claim |
| Re-runs and audits of existing work | E01 on oracle revision 2; E01 on the earlgrey RTL; audit of oracle revision 2; E01 to E03 in the container; sv2v in the image; SymbiYosys commit; wall time and memory |
| External | upstream report and response; full-bench reproduction (commercial simulator); the two unread related items and the literature databases not searched; archived release; replay engine reproducible from `scripts/setup.sh` |

## 6. Title

Working title: *Checking the Checker: Bounded Formal Conformance of a Production UVM Scoreboard
against a Documentation-Derived Oracle*.

Alternatives:

1. *Is the Scoreboard Right? Searching a Production UVM Checker for Escapes and False Alarms
   against a Documentation-Only Oracle*
2. *A UVM Scoreboard as the Artifact under Verification: Method, a Qualified False Alarm in
   OpenTitan PWM, and a Benchmark Design*

A remark on the working title: the word "bounded" promises bounded results. The draft records
bounded searches that reach witnesses and records no bounded guarantee (Section 9, row "Bounded
guarantees"). Alternative 2 describes the present content more exactly.

## 7. Observations that concern other files

These files were not edited (outside the scope of this work).

1. `artifacts/opentitan_pwm/PROVENANCE.txt` states that the attribution of commit `5f6c2406` to
   the prior-art paper "has not been checked against the paper text"; `docs/PRIOR_ART_VERIFIED.md`
   (C15, C16) has since checked it.
2. The stored E01 result files predate oracle revision 2 (`main.tex`, Section 5.1).
3. `docs/LANDSCAPE.md`, Section 4 preamble and 4.1, describe the project's state before E03 and
   quote the 640-run E02 figures (noted by `paper/AUDIT_01.md`, Section 5).
4. The image `tapeout-toolchain:20261123` lacks `sv2v`, which E03 needs.
