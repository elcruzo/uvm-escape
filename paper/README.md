# paper/: first draft of the project paper

Date: 2026-11-23. Status: first draft. Not submitted anywhere. Author: Ayomide Caleb Adekoya,
Tapeout Labs.

## 1. Files

| File | Content |
|---|---|
| `main.tex` | The paper. One file, standard `article` class. |
| `refs.bib` | Five entries. An entry contains only fields read in a primary source or in `docs/PRIOR_ART_VERIFIED.md`. |
| `check_quotes.py` | Checks every quotation of arXiv:2611.26588 against `docs/PRIOR_ART_VERIFIED.md` and lists every marked gap. |
| `main.pdf` | Build output of 2026-11-23, 15 pages. Regenerate after any edit. |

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

Build status on 2026-11-23: succeeds, 15 pages (A4, 11 pt), no undefined reference, no overfull
box reported. `check_quotes.py`: 5 of 5 quotations found, exit 0.

Packages used: `geometry`, `fontenc`, `amsmath`, `amssymb`, `booktabs`, `tabularx`, `array`,
`placeins`, `xcolor`, `url`, `hyperref`.

## 3. Rules of the draft

1. **Every number has a source.** Each number in `main.tex` is followed by a comment
   `% src: <file>` naming the repository file that backs it. A number without such a comment is
   a defect of the draft.
2. **Gaps are marked, not filled.** A result that does not exist is written `\todo{...}`, which
   prints in red. Section 5 lists the gaps.
3. **Quotations.** Every quotation of arXiv:2611.26588 is written with `\pquote{...}` and must
   occur verbatim in `docs/PRIOR_ART_VERIFIED.md`. `check_quotes.py` enforces this. The draft
   contains no quotation of any other paper. Phrases quoted from the OpenTitan sources
   ("did not MATCH", "potential prediction mismatch") are taken from `docs/RESULTS_E02.md`.
4. **E02.** Every sentence that states the E02 finding carries the audit's qualification, through
   the macros `\qual` (abstract, Section 5.2, conclusion) and `\qualshort` (introduction,
   Section 8, Table 9). Do not state the finding without one of them.
5. **Planned work.** The large-scale campaign is planned and has not been run. It appears in
   Section 9 only, in the column "Planned" of the table "Planned versus done". No statement of
   the draft describes a dataset beyond the one measured in Section 4 below, and no statement
   reports an agent evaluation.
6. **Related work.** Only items verified in `docs/PRIOR_ART_VERIFIED.md` and TapeoutBench are
   cited. `main.tex` carries the comment `% TODO: merge docs/LANDSCAPE.md when available`.
   `docs/LANDSCAPE.md` was committed (8cb7891) while this draft was being written; its entries
   have not been verified against primary sources by the author of this draft and none is cited.
7. **Register.** Formal and declarative, per `AGENTS.md`, Section 9.

## 4. Scale of the data, as measured

Measured on tracked files at commit `9a26ebf` (identical at `8cb7891`):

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

Not counted: `results/e04/` (untracked, in progress by another party at the time of writing) and
anything under `build/` (not versioned).

## 5. Marked gaps

Output of `python3 check_quotes.py`, 2026-11-23: 25 gaps.

```
  1. run E01--E03 in `tapeout-toolchain:20261123` and record the outputs
  2. add sv2v to the image
  3. re-run E01 on oracle revision 2 and report both layers
  4. E01 on the earlgrey RTL against the earlgrey documentation
  5. run with `X_LATE_EN`; report a second class or a bounded guarantee with its bound
  6. widen the configuration space
  7. record the unsound and incomplete queries of `conf_top` and `conf_top2` in `results/`
  8. no witness of the unsound query on the earlgrey checker is recorded; run it, replay each witness, and report
  9. record wall time and memory for every experiment
 10. independent audit of oracle revision 2
 11. file the upstream report and record the response
 12. related work beyond the two items above, after verification of each entry of `docs/LANDSCAPE.md` against its primary source
 13. agent results: tasks passed, mean reward and cost per task, per setup
 14. human baseline on every task
 15. campaign size, to be fixed in a pre-registered plan
 16. number of confirmed classes per IP and per direction
 17. master escapes, or a bounded guarantee with its bound
 18. unreached covers with depth and configuration space
 19. mutant per escape class
 20. E02 in the OpenTitan bench at period 2 with a directed gap of 16 core cycles or more
 21. task count for v0.1
 22. setups, attempts per task, results
 23. engineers, time per task
 24. make the replay engine reproducible from `scripts/setup.sh`
 25. archive a tagged release and cite its identifier
```

Grouped by what fills them:

| Filled by | Gaps |
|---|---|
| The planned campaign (further IPs, formal runs, mutants) | campaign size; confirmed classes per IP and direction; master escapes or bounded guarantees; unreached covers; mutants; `X_LATE_EN` run; wider configuration space; product-machine queries recorded; earlgrey unsound query |
| Agent evaluation | agent results per setup; setups and attempts; task count for v0.1 |
| Human study | human baseline; engineers and time per task |
| Re-runs and audits of existing work | E01 on oracle revision 2; E01 on the earlgrey RTL; audit of oracle revision 2; E01 to E03 in the container; sv2v in the image; wall time and memory |
| External | upstream report and response; full-bench reproduction (commercial simulator); related work after verification of `docs/LANDSCAPE.md`; archived release; replay engine reproducible from `scripts/setup.sh` |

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

## 7. Observations made while drafting that concern other files

These files were not edited (outside the scope of this work).

1. `README.md`, Section 4, and `MEMORY.md`, Section 1, state that no conformance result exists
   and that the oracle, ports and replay engine are in progress. `docs/RESULTS_E02.md` and
   `docs/RESULTS_E03.md` supersede this.
2. `artifacts/opentitan_pwm/PROVENANCE.txt` states that the attribution of commit `5f6c2406` to
   the prior-art paper "has not been checked against the paper text"; `docs/PRIOR_ART_VERIFIED.md`
   (C15, C16) has since checked it.
3. `docs/GLOSSARY.md` labels all prior-art figures "secondhand"; they are verified.
4. The stored E01 result files predate oracle revision 2 (`main.tex`, Section 5.1).
5. The oracle reports specification-layer findings on 13 of 14 unperturbed earlgrey RTL traces
   (`bench/VALIDATION.md`, Section 9). Untriaged.
