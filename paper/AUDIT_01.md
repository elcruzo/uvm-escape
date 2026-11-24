# AUDIT 01: paper/main.tex against the repository evidence

Date: 2026-11-23. Subject: `paper/main.tex` (1022 lines, first draft) and `paper/refs.bib`
(five entries). Repository state examined: HEAD `ad7c690` plus the working tree (four modified
tracked files, eleven untracked paths including `results/e04/`, `results/e05/`, `spec_pattgen/`).
No file other than this one was written.

## 1. Scope and method

1. `main.tex` and `refs.bib` were read in full. Every number, date, version, quotation and
   factual claim was traced to the file named in its `% src:` comment, or to another repository
   file where the comment was absent or insufficient.
2. Recomputed from the JSON by script: all E01 table entries (`results/e01_master_v{1,2}.json`),
   all E02 totals and the governing-condition counts (`results/e02_late_enable.json`), the E03
   witness parameters (`results/e03/*.json`), and the data-scale figures (`git ls-tree -r -l`,
   line counts with `wc -l`).
3. `python3 paper/check_quotes.py` was run: 5 of 5 quotations found in
   `docs/PRIOR_ART_VERIFIED.md`, exit status 0, 25 `\todo` gaps listed, 6 uses of `\qual`/`\qualshort`.
4. `git log` is available (17 commits). The commit claims of lines 486 and 784 and of the
   comment at line 801 were checked against it.
5. Classification: SUPPORTED, UNSUPPORTED, OVERSTATED, STALE (newer evidence exists in the
   repository or working tree).

### 1.1 Not verified by this audit

| Item | Reason |
|---|---|
| The text of arXiv:2611.26588 | Not opened. Claims about it were checked against `docs/PRIOR_ART_VERIFIED.md` only. |
| The TapeoutBench v0.1 page (lines 845-851; `refs.bib` title and note) | External. Checked against `docs/LANDSCAPE.md` entry A01 only. |
| Solver wall times 3 min 55 s and 3 min 49 s (Table 6) | Stated in `docs/RESULTS_E03.md`; no solver log is stored under `results/e03/`. |
| The per-seed rate 5e-5 and the 24-cycle latency bound | Confirmed as the audit's statements (`harness/replay/AUDIT_01.md`, 4.3, 4.4); the derivation was not re-done. |
| `checker_models/FIDELITY.md` Sections 3 to 6, the 1-to-4 clock ratio (line 757), `docs/TARGET_SURVEY.md` effort estimates | Spot-checked by keyword only. |
| `main.pdf` page count and build status | Not rebuilt. |
| That the working-tree results of `results/e04/` and `results/e05/` are correct | They were read, not re-run. They are cited below only as evidence that newer material exists. |

## 2. Verdict

**Fit with listed corrections.** Every number in the paper that could be recomputed was
reproduced exactly, and the five quotations are verbatim. The draft is accurate as a description
of the tracked files at commit `9a26ebf`. It is not fit for circulation until the corrections of
Section 9 are made, for four reasons: (a) the audit's verdict is attached to a dataset the audit
did not examine; (b) the nature of the authors and auditors of the components is not disclosed;
(c) six statements of absence are contradicted or overtaken by material now in the working tree;
(d) the related-work section omits published work that the repository's own landscape record
identifies as overlapping, including the published two-direction framing.

## 3. Claim table

Line numbers refer to `paper/main.tex`.

### 3.1 Abstract, introduction, background (lines 49-182)

| Lines | Claim | Evidence | Class |
|---|---|---|---|
| 52-53, 352-354 | Two pinned commits `d19cc6e4` (master, 2026-11-23), `5f6c2406` (branch `earlgrey_1.0.0`); no tag of that name; prior art calls it a tag | `artifacts/opentitan_pwm/PROVENANCE.txt`; `docs/PRIOR_ART_VERIFIED.md` C15, C16 | SUPPORTED |
| 59-60, 122, 306 | Oracle, ports and replay engine "each examined by an independent audit" | Three audit files exist. Auditors and authors are agents under one lead (`AGENTS.md` 3.4, 7), a fact the paper does not state; oracle revision 2, the v2 ports and the earlgrey replay are unaudited (the abstract says "first revisions"; lines 122 and 306 do not) | OVERSTATED (Section 4.2) |
| 61-63 | 800 configurations; 142 disagreements; each attributed to one of five documented ambiguities; no RTL defect | `results/e01_master_v{1,2}.json` (n=400 each, 61 + 81); `docs/RESULTS_E01.md` 3.2, 3.3; both `e01b_*_unexplained.json` are `[]` | SUPPORTED as to counts. OVERSTATED as to wording (Section 4.4) |
| 65-68 | `uvm_fatal` on legal RTL traces in 217 of 990 runs, 108 of 396 at physical skew; audit verdict "confirmed with qualification" | Recomputed: 990 / 247 rejected / 217 false alarms; 396 / 119 / 108. The audit examined 640 runs with 99 false alarms (`docs/RESULTS_E02.md` 6; `harness/replay/AUDIT_01.md` 6, row 5.1) | Numbers SUPPORTED; attachment of the verdict OVERSTATED (Section 4.1) |
| 70-72 | Formal search reaches the class in under four minutes of solver time; four witnesses each pass four checks | `docs/RESULTS_E03.md` 3, 3.1; `results/e03/*.json` (4 witnesses, all four flags true, `uvm_verdict` REJECT) | SUPPORTED (wall time from the document only) |
| 74-75, 407-410, 950 | 208 files, 666 402 bytes, 201 traces, 248 531 bytes, 28 203 cycles; 56 validation traces, 397 528 bytes | Recomputed with `git ls-tree` at `9a26ebf` and at HEAD: identical | SUPPORTED for tracked files. STALE for the working tree: `results/` now holds 236 files, 695 802 bytes |
| 77-80, 128-129 | Six tasks specified, graders validated on constructed submissions, no agent evaluated | `bench/STATUS.md` 1, 3 | SUPPORTED |
| 93-98 | Verify the Verifier: four IPs, 68 candidates, 41 confirmed | `docs/PRIOR_ART_VERIFIED.md` C3, C5, C6 | SUPPORTED |
| 114-116 | The search "addresses both directions" (presented among the distinguishing properties) | `docs/LANDSCAPE.md` 4.2: the two-direction framing is published (B03) and "is not a point of novelty by itself" | OVERSTATED by omission (Section 6) |
| 132-135 | No master escape established; no bounded proof recorded; nothing reproduced in the full bench | True of tracked files. `results/e05/m_s*_witnesses.json` and `results/e04/lead_rtl_m_excl.out` exist untracked | STALE (Section 5) |
| 154-157 | Quotation defining "scoreboard escape" | `check_quotes.py` OK | SUPPORTED |
| 165-172 | Earlgrey `phase` anchoring; master `clr_phase_cntr` hypothesis untested | `docs/SELF_REVIEW_01.md` E4, Section 5; `MEMORY.md` Q2 | SUPPORTED |

### 3.2 Method and setup (lines 185-416)

| Lines | Claim | Evidence | Class |
|---|---|---|---|
| 195-199 | 26 requirements; 511-line SV oracle; 596-line Python model | 26 distinct `REQ-nn` in `spec/requirements.md`; `wc -l` | SUPPORTED |
| 207-216 | Ten hypotheses; seven silent defaults S-01 to S-07 | `spec/pwm_spec_model.py:40` (`NH = 10`); `spec/silent_defaults.md` | SUPPORTED |
| 225-228 | 832 and 544 source lines; ports of 499, 367, 614 lines | `wc -l`: 222+610, 78+466; 499, 367, 614 | SUPPORTED |
| 235-239 | 39 604 of 39 604 trace-runs agree over 1 427 490 items | `checker_models/FIDELITY.md:469` | SUPPORTED. See Section 5, item S4, for a port/real-class divergence now recorded |
| 259-262 | v1 used by no regression sequence; v2 is the order of every sequence | `docs/SELF_REVIEW_01.md` E2 | SUPPORTED |
| 286-288, 769 | Six stubs; testbench replaces `pwm_env` | `harness/replay/AUDIT_01.md` 2 item 5; `docs/RESULTS_E02.md` 2.2 | SUPPORTED |
| 303 | No mutant registered | `README.md`; `AGENTS.md` 5 | SUPPORTED |
| 309-310 | Each deliverable examined by "a separate party" | `AGENTS.md` 3.4: "a separate agent" | OVERSTATED (Section 4.2) |
| 323-328 | Oracle audit: fit with listed corrections; six class-S items; nine corrections; independence impaired procedurally | `spec/AUDIT_01.md` 4 (4.1, 4.2, 4.3, 4.5, 4.6, 4.7), 5, 7 | SUPPORTED |
| 330-335 | Port audit: 21 constructs; D1 major, by reading; 16 master scenarios; earlgrey by hand tracing | `checker_models/AUDIT_01.md` 1, 2, 3.1, 6 | SUPPORTED |
| 337-341 | Replay audit: fifteen constructs, none creating or masking the mismatch; independent build | `harness/replay/AUDIT_01.md` 3 (15 rows), 5 | SUPPORTED |
| 360-361 | Five rendered files identical to the generator output | `PROVENANCE.txt` (which adds that the remaining files were not diffed) | SUPPORTED |
| 369-372 | Image pinned by digest and snapshot; twelve host traces reproduced byte for byte | `docker/VALIDATION.md` 4.4, 6; `docker/README.md` | SUPPORTED |
| 376-396 | Tool versions; 1.49 GB | `docker/README.md` lines 43, 132-175 | SUPPORTED |
| 400-402 | Formal defaults: 1 and 1 (v1); 0 and 1 (v2, real RTL) | `conf_top.sv:30-34`; `conf_top2.sv:21-25`; `conf_rtl.sv` | SUPPORTED. The three files after `conf_top.sv` are modified in the working tree; defaults unchanged |
| 412-413 | 800, 990 over 198 traces, four witnesses | Recomputed | SUPPORTED |
| 415-416 | "This is the whole of the evidence" | Untracked `results/e04`, `results/e05`, `upstream/fix_eval/fix_eval_results.json` (tracked, not cited) | STALE |

### 3.3 Results (lines 420-712)

| Lines | Claim | Evidence | Class |
|---|---|---|---|
| 433-448 | Table E01: 339/61, 197 of 197, 63 of 101, 79 of 102; 319/81, 186 of 205, 67 of 95, 66 of 100; 223/177 | JSON `summary.by_mode`; `docs/RESULTS_E01.md` 3.1 | SUPPORTED. Caption "default settings" is wrong for row 2 (`CHECK_IDLE=0`) |
| 457-474 | Attribution 40, 17, 1, 3, 0 / 0, 0, 47, 2, 32 | `docs/RESULTS_E01.md` 3.2 (sums 61 and 81) | SUPPORTED |
| 476-479 | 164 of 400 v1 runs report REQ-14 with the idle check on | `docs/RESULTS_E01.md` 3.3 item 5 | SUPPORTED |
| 484-486 | E01 result files predate oracle revision 2 | `git log`: `1cc546d` (18:50) and `62bb678` (19:12) | SUPPORTED |
| 487-489 | 990 E02 traces: no specification violation; 90, all blink, with a silent deviation | Recomputed: 0 and 90 (all in the blink configuration) | SUPPORTED |
| 505-510 | Counter enable at cycle 12; skew 0 to 4; physical skew 3 to 4 by source reading; six configurations | JSON (198 runs per skew, six configuration names); audit 4.1 | SUPPORTED |
| 520-530 | Table E02 | Recomputed exactly, including 30 and 11 | SUPPORTED |
| 533-543 | Condition `G >= 5P + 3 + skew`; 627 outside, none rejected; 363 inside, 116 accepted; 8 of 8 at period 2 and physical skew | Recomputed exactly (gaps 18, 19, 22, 23 at skews 3 and 4) | SUPPORTED |
| 546-556 | Mechanism | `docs/RESULTS_E02.md` 4; audit 6 headline row | SUPPORTED |
| 559-565 | Documentation status; one sentence self-referential | `docs/RESULTS_E02.md` 5.1 item 3; audit 6 row 5.2 | SUPPORTED |
| 567-575 | 24 core cycles; 16-17, 26-27, 46-47; 5e-5 per seed; 0.01 per nightly, 0.002 to 0.03 | Audit 4.3, 4.4 (lines 124, 160-161); arithmetic recomputed | SUPPORTED |
| 577-587 | Established / not established; 14 template substitutions; upstream comments | Audit 2 (line 37), 6; `docs/RESULTS_E02.md` 5.2 item 6, 5.3 | SUPPORTED |
| 599-623 | Table E03: depths 40 and 44; steps 22 and 28; leads 0 and 1, 4 and 4; gaps 14 and 17 | `results/e03/*.json`: `skew_cfg` 1 and 0, 4 and 4; `en_wr_at - cntr_at` 14 and 17 | SUPPORTED |
| 627-629 | 200 random configurations identical on four columns over 400 cycles | `docs/RESULTS_E03.md` 3 | SUPPORTED |
| 640-645 | Not recorded: the query with `X_LATE_EN`; wider modes; product-machine queries | `results/e04/lead_rtl_m_excl.out` (depth 44, `c_reject` and `c_reject_clean` unreached, 16 min 43 s); `results/e05/` (12 unsound-query witness files) | STALE |
| 652-655 | Quotation of the earlgrey deficiencies | `check_quotes.py` OK | SUPPORTED |
| 673-679 | 13 perturbed earlgrey traces: 9 accepted, 4 rejected | `harness/replay/validation/RESULTS.txt` lines 31-57 | SUPPORTED |
| 680-688 | Two constructed traces: 49 items, 0 compared; 15 compared; REQ-03, -06, -07, -08 | `bench/VALIDATION.md` 3, 4 | SUPPORTED |
| 690-700 | No earlgrey unsound-query witness recorded; first success criterion not met | `results/e05/eg_s0..s6`, `eg_b0`: eight witnesses, replay ACCEPT, status CONFIRMED, classes including PERIOD and DC0 | STALE |
| 706-711 | Container build 3 min 38 s; grading times given in Section 8 | `docker/README.md:42`. Section 8 of the paper gives no grading time | SUPPORTED / UNSUPPORTED (dangling reference; the times are in `bench/VALIDATION.md` 2) |

### 3.4 Threats, related work, benchmark, plan, conclusion (lines 716-1017)

| Lines | Claim | Evidence | Class |
|---|---|---|---|
| 722-730 | T1; one out-of-scope file opened | `docs/SELF_REVIEW_01.md` M1; `spec/INDEPENDENCE_LOG.md` | SUPPORTED |
| 746-753 | 13 of 14 earlgrey traces with findings, 0 of 14 master; quotation | `bench/VALIDATION.md` 9; `check_quotes.py` OK | SUPPORTED |
| 764-766 | D1 "rests on code reading and has not been executed" | `results/e04/rtl_s1_d0r1_a_witnesses.json`, witness 1: `dc_a = dc_b = 32767` (0x7fff), Python port rejects, real classes ACCEPT, kind NOT CONFIRMED | STALE |
| 782-785 | Issue drafted and not filed | `upstream/CHECKLIST.md` status line | SUPPORTED |
| 787 | "one confirmed class in one direction" | True; stated without `\qualshort` | SUPPORTED, rule 4 not applied |
| 805-815 | Verify the Verifier figures: 564, 68, 41, 15/24, 8/16, 14/16, 4/12, 36 of 41, 86 of 167 | `docs/PRIOR_ART_VERIFIED.md` C4-C10, C22, C26 | SUPPORTED |
| 817-833 | Four differences; the non-claimed difference; commercial tools | `docs/PRIOR_ART_VERIFIED.md` 5.1 item 4, 5.2, 5.3 | SUPPORTED, except "(4) ... fixed in advance and audited": the oracle in use (revision 2) is unaudited (line 732) | 
| 836-843 | Certitude; no formal-testbench work in that paper's references; other work "not settled" | `docs/PRIOR_ART_VERIFIED.md` 3.8, 5.3 | SUPPORTED but STALE: `docs/LANDSCAPE.md` 4 and 5 settle part of it (Section 6) |
| 845-851 | TapeoutBench: 13 tasks, tool grading, cost per task, one attempt, no error bars | `docs/LANDSCAPE.md` A01 (secondhand) | SUPPORTED by the repository record; primary page not opened |
| 866-877 | Reward 0.6 + 0.4 x weighted mean, 0 on gate failure; leads 3 or 4; 24 cycles and 3 items | `bench/DESIGN.md:215, 239, 240`; `bench/graders/grade.py:56` | SUPPORTED |
| 880-899 | Six tasks; 1 good each; 2, 1, 3, 1, 2, 2 bad | `bench/STATUS.md` 3 (17 submissions) | SUPPORTED |
| 904-907 | Unmodified scoreboard fails 108 of 374, "through an independent code path" | `bench/VALIDATION.md` 7: 360 of the 374 traces are the oracle-clean lead-3/4 rows of `results/e02_late_enable.json`, replayed by the same engine | Number SUPPORTED; "independent" OVERSTATED (same traces, same replay engine, same oracle) |
| 907-910 | First false-alarm gap 16 and 17; every larger gap to 40 a false alarm | `bench/VALIDATION.md` 8 | SUPPORTED |
| 912-914 | Reference repair "has not been reviewed as a fix and is not proposed upstream" | `upstream/ISSUE_DRAFT.md:140-150` contains a "Suggested fix" (the first of the two statements); `upstream/fix_eval/summary.txt` evaluates it on 990 + 3 runs | STALE / inaccurate |
| 922-926 | v0 measures reproduction, not discovery | `bench/DESIGN.md` 9, 13; `bench/STATUS.md` 4 | SUPPORTED |
| 938-939 | "Done" measured at commit `9a26ebf` | HEAD is `ad7c690`; tracked `results/` identical | SUPPORTED, with a stale commit reference |
| 946-948 | PATTGEN: "no model, oracle or replay exists for it" | Untracked `spec_pattgen/` (oracle, model, requirements), `checker_models/pattgen/` (two ports, Python model, FIDELITY), `harness/replay_pattgen/`, `rtl_harness/pattgen/` | STALE |
| 958-961 | Escapes of a current checker 0; bounded guarantees 0 recorded | Section 5, items S1, S2 | STALE |
| 981-983 | CSRNG: equivalence oracle infeasible; uninterpreted function | `docs/TARGET_SURVEY.md` 4.6 (lines 313-320) | SUPPORTED |
| 993-1002 | Conclusion | As for the abstract | As for the abstract |
| 1013-1016 | Two directories not created by `scripts/setup.sh` | `AGENTS.md` 4 | SUPPORTED |

### 3.5 Bibliography

| Entry | Evidence | Class |
|---|---|---|
| `verifytheverifier` | `docs/PRIOR_ART_VERIFIED.md` C1, C2 | SUPPORTED |
| `certitude` | `docs/PRIOR_ART_VERIFIED.md` 3.8 (as listed in the prior art's references; the primary source was not read) | SUPPORTED secondhand |
| `tapeoutbench` | `docs/LANDSCAPE.md` A01 records "One attempt per setup per task"; the note says "One attempt per task"; title not checked | Not verified; note imprecise |
| `opentitan` | `PROVENANCE.txt` | SUPPORTED |
| `uvmescape` | `CITATION.cff` (not opened by this audit) | Not verified |

## 4. Overstatements

### 4.1 The audit's verdict is attached to numbers the audit did not examine

`harness/replay/AUDIT_01.md`, Section 6, row 5.1, confirms with qualification the statement "in
the 99 runs" of a 640-run dataset (skews 0, 1, 2, 4; five configurations). `docs/RESULTS_E02.md`,
Section 6, states this in terms: the audit "examined the previous revision of this document and
its 640-run dataset". The 990-run dataset, the figures 217 and 108, skew 3 and the period-2
configuration were produced after the audit and in response to it. The paper writes "in 217 of
990 directed runs and in 108 of the 396 runs ...; the independent audit's verdict is confirmed
with qualification" (lines 65-68, 499-502, 998). A reader concludes that the audit confirmed 217
of 990. It did not. The audit's own period-2 runs and its mechanism reproduction support the
class; the present dataset is unaudited.

The macro `\qual` also omits two of the audit's qualifications: (b) the governing condition with
phase dependence for P >= 4 (stated in Section 5.2 of the paper, absent from the abstract), and
the audit's statement that every configuration of the dataset it examined is unreachable by the
regression. The paper does not state that, of the 108 physical-skew false alarms, 8 are at the
reachable period 2 (recomputed; 22 of the 217 are in the period-2 configuration at any skew).

### 4.2 "Independent audit" and "separate party"

`AGENTS.md`, Section 3.4, defines the independent checker as "a separate agent that did not
produce it"; Section 7 names an "Oracle agent", a "Checker-port agent" and a "Replay agent"; the
lead commits. The paper contains no statement that the oracle, the ports, the replay engine and
the three audits were produced by software agents directed by one person. "Separate party"
(line 309), "independent audit" (lines 59, 122, 306, `\qual`), "the oracle author read ... and
nothing else" (line 191) and "six hand-computed waveforms" (line 739) read as statements about
independent human work. This is the most consequential undisclosed fact in the draft. It also
bears on T1 and T3: independence between instances of one model is weaker than independence
between parties.

### 4.3 "Audited" applied to unaudited revisions

| Line | Text | Fact |
|---|---|---|
| 122 | "an independent audit of each component" | Oracle revision 2, ports v2, earlgrey replay: no audit (lines 732, 761, 754 say so) |
| 306 | Heading "Independent audit of every component" | The same |
| 825 | "the oracle here is fixed in advance and audited" | Revision 1 audited; revision 2, used for E02 and E03, is not. "Fixed in advance" is also inexact: revision 2 was written after E01 and after the audit |

### 4.4 E01 summary

1. The 142 disagreements exclude 96 further v1 disagreements at default settings (177 - 81),
   removed by `CHECK_IDLE=0`. The body states this (lines 476-482); the abstract does not, and the
   caption of Table 3 says "default settings" for a row obtained with a non-default setting.
2. "One of five documented ambiguities": 17 runs need a combination (A-08, A-21, A-07).
3. The attribution judges each run "from two pulse periods after the enable" (line 452); start-up
   behaviour is excluded from the attribution, which the abstract does not state.

## 5. Stale statements: newer evidence in the working tree

`paper/README.md`, Section 4, declares `results/e04/` not counted. `results/e05/` is not
mentioned anywhere in `paper/`. Neither has a results document (`docs/RESULTS_E04.md` is
referenced by `harness/formal/conf_rtl.sv` and does not exist). None of this material is audited.
It nonetheless contradicts the paper's statements of absence as they will be read on any later
date.

| # | Paper statement | Lines | Newer evidence | Required action |
|---|---|---|---|---|
| S1 | No bounded guarantee recorded; the `X_LATE_EN` query not recorded | 132-133, 640-641, 960, 999 | `results/e04/lead_rtl_m_excl.out`: run `rtl_m_excl`, Z3, depth 44, `c_reject` and `c_reject_clean` unreached, elapsed 16 min 43 s. The defines of the run are not in the file | State that an exclusion run exists and is untriaged, or report it with its configuration space and vacuity control |
| S2 | No escape of the master checker established; escapes of a current checker: 0 | 132, 958, 999 | `results/e05/m_s0..m_s3_witnesses.json`: four unsound-query witnesses on the master checker, replay ACCEPT on the real classes, oracle specification-layer violations, status CONFIRMED; `m_s2`, `m_s3` with 17 compared items (class COMPARED) | Triage and audit before any claim; until then state that candidate witnesses exist and are unreviewed |
| S3 | No earlgrey unsound-query witness; first success criterion not met | 690-700, 1000 | `results/e05/eg_s0..s6`, `eg_b0`: eight witnesses, replay ACCEPT, classes UNOBSERVED, BLINKX0, STARTWIN, RESETDC, PERIOD, COMPARED, DC0, SETTLEWIN; five have `n_compared = 0` | As S2. T4 (uncalibrated earlgrey oracle) applies to every one |
| S4 | D1 not executed; the port agrees with the real classes on the replayed witnesses | 235-239, 764-766 | `results/e04/rtl_s1_d0r1_a_witnesses.json`, witness 1: `dc_a = dc_b = 0x7fff`, port rejects, real classes accept, NOT CONFIRMED. This is the D1 configuration of `checker_models/AUDIT_01.md` 3.1 | Report the divergence as an observed port infidelity |
| S5 | Reference repair not reviewed, not proposed upstream | 912-914 | `upstream/ISSUE_DRAFT.md` "Suggested fix"; `upstream/fix_eval/summary.txt`: 247 of 247 rejections removed, 743 of 743 acceptances kept, 115 blink runs with `n_compared = 0` before and after | Cite the fix evaluation with its blink caveat; correct the sentence |
| S6 | PATTGEN: no model, oracle or replay | 946-948 | Untracked `spec_pattgen/`, `checker_models/pattgen/`, `harness/replay_pattgen/`, `rtl_harness/pattgen/` | "In progress, unaudited, no result" |
| S7 | "This is the whole of the evidence"; commit `9a26ebf` | 407, 415-416, 938 | HEAD `ad7c690`; working-tree `results/`: 236 files, 695 802 bytes | Re-measure at the commit the paper is built from |
| S8 | Related work "not settled"; LANDSCAPE "when available" | 800-803, 841-843 | `docs/LANDSCAPE.md` committed in `8cb7891`, 60 of 66 entries verified at some depth | Section 6 |

`docs/RESULTS_E03.md` Section 3.1 (realistic lead) is correctly incorporated in Table 6; no
staleness was found there. One witness trace of that run (`rtl_m_real_trace1`) is not stored;
the paper's "201 stored traces" is consistent with this.

Observation outside the scope of this audit: `docs/LANDSCAPE.md`, Section 4 preamble and
Section 4.1, is itself stale ("no formal counterexample has been reported yet"; "99
replay-confirmed false alarms in 640 runs").

## 6. Novelty and related work against docs/LANDSCAPE.md

### 6.1 Consistency of the novelty statements

| Statement in the paper | LANDSCAPE finding | Assessment |
|---|---|---|
| The search "addresses both directions" (lines 105-116); difference (3) from Verify the Verifier (line 822) | 4.2: B03, "Beyond Mutation Coverage" (NeurIPS 2026 workshop poster), frames accepted-wrong and rejected-correct verdicts against an independent oracle for RTLLM testbenches. "The two-direction framing ... is not a point of novelty by itself." A12 (HierSVA) and A18 also score two directions | Inconsistent by omission. The defensible statement is narrower: both directions for a production UVM monitor and scoreboard, by search, with replay on the real classes (gaps G1, G2, G6) |
| The checker as the formal object (lines 97-100, 817) | 5, G1: not found in the search | Consistent, subject to LANDSCAPE 1.5: IEEE Xplore, ACM DL, Google Scholar, DVCon 2026, DAC 2026 and ICCAD 2026 were not searched. The paper must state that limit |
| A bounded guarantee as an outcome (line 115) | G3: not found. 4.3 lists it as a difference from MCY/Certitude | Consistent as a property of the method. No such guarantee is reported (S1) |
| The benchmark (Section 8) | G4: no entry poses an existing checker as the task. A20 (MooresLab Verification Collateral Benchmark) is marked "Competing" and UNVERIFIED: "must be read in full before a benchmark from this project is positioned". A19 (Kumar audit) is the "nearest item found" and UNVERIFIED. A15 (VerifLLMBench) was read on its first page only | The paper names neither A20 nor A19. The two unread possible competitors are a gap that the paper does not mark |
| No explicit "first" or "novel" claim | grep: none | Consistent |

### 6.2 Missing related work a reviewer will expect

| Priority | Entry | Why expected | LANDSCAPE status |
|---|---|---|---|
| 1 | B03 Beyond Mutation Coverage | Both error directions against an independent oracle | Verified (abstract) |
| 2 | B06 MCY; B07 Certitude / Synopsys TQA | Mutation qualification is the standard baseline; LANDSCAPE 4.3: "a reviewer will ask for an MCY run on the same scoreboard as a baseline. This is not done." Certitude is cited only through the prior art's reference list | Verified (page) |
| 3 | B02 GateTruth | Mutation-kill certificate per testbench; implies grader self-qualification for Section 8 | Verified |
| 4 | A03 CVDP cid12 to cid14 | Checker, stimulus and assertion generation as graded tasks | Verified |
| 5 | A20 MooresLab benchmark; A19 Kumar audit | Possible competitors; unread | UNVERIFIED |
| 6 | C01 UVM on Verilator; C02 Forbench; C03 CIRCT stack | Enabler of the replay; nearest formal-testbench work | Verified |
| 7 | A12 HierSVA; A10 FVEval; A15 VerifLLMBench; A16 UVM^2 | Two-direction scoring; UVM benchmarks | Mixed |
| 8 | B05 BugGen; B10, B11, B12 (surveys) | Source of the prior art's mutants; context | Verified (abstract) |
| 9 | A02 Build-A-Chip-Bench, A21, A23 | Benchmark-format norms (hidden criteria, three attempts, cost) that Section 8 is measured against | Verified |

The paper's rule (cite only what the draft's author verified) is sound. Its consequence is a
related-work section of two items, which is not submittable. The `\todo` at line 842 is a real
gap; its wording ("whether other published work covers the ground ... is not settled") understates
what the repository already records.

## 7. The specific checks

### 7.1 E02 always stated with the audit's qualification

| Location | Lines | Qualified | Note |
|---|---|---|---|
| Abstract (ii) | 65-68 | Yes (`\qual`) | Section 4.1 applies |
| Abstract (iii) | 70-72 | No | "reaches this class"; adjacent to (ii) |
| Contributions | 125-127 | Yes | |
| Table 1 audits | 337-341 | Yes | |
| Section 5.2 heading | 496 | No | Heading "a false alarm of the master scoreboard" |
| Section 5.2 statement | 499-502 | Yes | |
| Table 4 caption, "Governing condition" | 514-516, 543 | Partly | Caption states skew is derived, not simulated |
| Section 5.3 | 631-632 | Partly | Replay-environment qualification only; reachability omitted |
| T8, T9 | 782, 787 | No | "one confirmed class in one direction" |
| Section 8 | 904-907 | Yes | |
| Table 8 tasks | 893 | No | Task description, not a finding |
| Table 9 | 956 | Yes | |
| Conclusion | 993-999 | Yes | "confirmed by replay on its own unmodified classes" (995) and "The formal search reaches that class" (998-999) are unqualified but adjacent |

Result: the rule holds in every sentence that states the finding in full. Lines 496, 631 and 787
restate it without the macro. The defect of substance is Section 4.1, not placement.

### 7.2 No implied agent evaluation or large dataset

No sentence implies an agent result: lines 79-80, 128-129, 881-883, 917-919, 969, 1001 state the
absence. No sentence implies a large dataset: lines 74-75, 415-416, 933, 950-952 state the scale.
The phrase "the owner's stated target is tens of gigabytes" (line 951) is confined to the
"Planned" column with "No part of it exists". Two residual risks: (a) the paper does not state
that the project's own components were produced by agents (Section 4.2); (b) the title promises
"Bounded Formal Conformance" and the paper reports no bounded guarantee (`paper/README.md`,
Section 6, records this).

### 7.3 Every \todo is a real gap; hidden gaps

All 25 `\todo` items were checked. 22 are real and open. Three are overtaken in part:

| # | \todo | Lines | State |
|---|---|---|---|
| 5 | Run with `X_LATE_EN` | 641 | A run exists untracked (S1); not reported, not triaged |
| 7 | Record the unsound and incomplete queries | 644 | `results/e05/` exists untracked (S2, S3) |
| 8 | Earlgrey unsound query | 692 | `results/e05/eg_*` exists untracked (S3) |
| 12 | Related work after verification of LANDSCAPE | 842 | Real; understated (Section 6.2) |

Gaps present in the repository and not marked in the paper:

| # | Hidden gap | Evidence |
|---|---|---|
| H1 | The audit examined the 640-run dataset, not the 990-run one | `docs/RESULTS_E02.md` 6 |
| H2 | Authors and auditors of the components are agents under one lead | `AGENTS.md` 3.4, 7 |
| H3 | No mutation-analysis baseline (MCY) on the same scoreboard | `docs/LANDSCAPE.md` 4.3 |
| H4 | The literature search excluded IEEE Xplore, ACM DL, Google Scholar and the 2026 DVCon, DAC and ICCAD programmes | `docs/LANDSCAPE.md` 1.5 |
| H5 | Two possible competitors unread (A20, A19) | `docs/LANDSCAPE.md` A19, A20 |
| H6 | The staggered-enable path, audit estimate 2e-4 to 8e-4 per staggered seed, is the more exposed path and is untested | `docs/RESULTS_E02.md` 8 item 1. Line 583 names the path without the estimate |
| H7 | E02 sampled gaps 14, 15, 18, 19, 22, 23 at period 2; the thresholds 16 and 17 were measured by the audit and by the benchmark grader, not by E02 | `docs/RESULTS_E02.md` 8 item 4 |
| H8 | In the blink configuration 115 accepted runs have `n_compared = 0`; acceptance there is vacuous | `upstream/fix_eval/summary.txt` |
| H9 | Benchmark: no independent audit of the grader, no false-reject rate, no hidden sets, textual repair gate, name collision of "EscapeBench" | `bench/STATUS.md` 1, 4 items 8-10; `bench/NAMING.md`. Line 860 gives the working title without the collision |
| H10 | SymbiYosys has no version on the host ("no version string printed"); the commit is unrecorded | Table 2 states the symptom, not the gap |
| H11 | One E03 witness trace is not stored | `results/e03/` holds three trace files for four witnesses |
| H12 | The rendered master files other than five were not diffed against the generator | `PROVENANCE.txt` |

## 8. Dates, versions, quotations

| Item | Result |
|---|---|
| Draft date 2026-11-23; master commit date 2026-11-23; prior art submitted 19 November 2026 | SUPPORTED (`PROVENANCE.txt`; C2) |
| Earlgrey commit date | Not stated in the paper; `PROVENANCE.txt` gives 2026-10-01 |
| Tool versions, Table 2 | SUPPORTED (`docker/README.md`) |
| JasperGold, Xcelium, proprietary LLM | SUPPORTED (C11, C12, C14); the paper names none of the versions |
| Five `\pquote` quotations | Verbatim in `docs/PRIOR_ART_VERIFIED.md` (script, exit 0). Not compared with the arXiv text by this audit |
| "did not MATCH", "potential prediction mismatch" | `docs/RESULTS_E02.md` lines 10, 290; `results/e03/*.json` reports |
| Commit hashes `9a26ebf`, `8cb7891`, `1cc546d`, `62bb678` | Exist with the stated content (`git log`) |

## 9. The ten most important corrections, in priority order

| # | Location (main.tex) | Correction |
|---|---|---|
| 1 | Lines 29-37 (`\qual`, `\qualshort`), 65-68, 499-502, 998 | State that the audit examined the earlier 640-run dataset (99 false alarms, 33 at skew 4) and that the 990-run dataset with 217 and 108 was produced afterwards and is unaudited. Add that 8 of the 108 physical-skew false alarms are at the regression-reachable period 2. |
| 2 | Lines 59-60, 122, 191-194, 306-311, 739 | Disclose that the oracle, ports, replay engine and all three audits were produced by software agents under one lead (`AGENTS.md` 3.4, 7). Replace "separate party". State the consequence for T1 and T3. |
| 3 | Lines 132-133, 640-645, 690-700, 958-961, 999-1000 | Reconcile with `results/e04/` and `results/e05/`: either report the exclusion run and the twelve unsound-query witnesses after triage and audit, or state that they exist, are untracked and unreviewed, and are excluded. Do not leave "0" and "not recorded" standing. |
| 4 | Lines 235-239, 764-766 (T5) | Report the port/real-class divergence in the D1 configuration (`results/e04/rtl_s1_d0r1_a_witnesses.json`, witness 1). D1 is no longer "not executed". |
| 5 | Lines 105-116, 797-843 | Cite B03 and restrict the two-direction statement to production UVM checkers by search. Add MCY/Certitude (and state that no mutation baseline was run), GateTruth, CVDP cid12-14, UVM on Verilator, Forbench. Name A20 and A19 as unread possible competitors. State the limits of the search (LANDSCAPE 1.5). Remove the comment "when available" at line 800. |
| 6 | Lines 122, 306, 825 | Replace "audit of each/every component" and "fixed in advance and audited" by "audited in its first revision"; revision 2, the v2 ports and the earlgrey replay are unaudited. |
| 7 | Lines 61-63, 428, 434-435 | Abstract and Table 3 caption: the 142 exclude 96 v1 disagreements at default settings removed by `CHECK_IDLE=0`; row 2 is not "default settings"; 17 disagreements need a combination of ambiguities; attribution starts two pulse periods after the enable. |
| 8 | Lines 912-914 | Correct "not proposed upstream": `upstream/ISSUE_DRAFT.md` drafts a suggested fix (one of the two statements). Cite `upstream/fix_eval/` (247 rejections removed, 743 acceptances kept) with its blink caveat. |
| 9 | Lines 946-948, 407, 415-416, 938-939 | PATTGEN oracle, ports and replay now exist in the working tree, unaudited: change "no model, oracle or replay exists". Re-measure the "Done" column at the commit the paper is built from; delete or bound "This is the whole of the evidence". |
| 10 | Lines 567-587, 709, 787, 860, 904-907 | Add the audit's staggered-enable estimate (2e-4 to 8e-4 per staggered seed, by reading) and the fact that E02 did not sample gaps 16 and 17. Remove the dangling reference to grading times or give them. Qualify line 787. State the "EscapeBench" name collision. Replace "independent code path" by "a second run on the same traces and replay engine". |
