# Self-review 02: repository-wide fact check

Date: 2026-11-24. Examiner: an agent that produced none of the documents examined. Repository
state: commit `cfc6d83` plus the uncommitted working tree, 2026-11-24 07:18 to 07:45 EST.
Verdict vocabulary (`AGENTS.md`, Section 3.4): WRONG, OVERSTATED, UNVERIFIED, VERIFIED, OK; the
ledger adds STALE (true when written; superseded by a later result or audit).
The ledger is `docs/FACT_CHECK_LEDGER.md`; row identifiers below refer to it. This review edits
no other file. Corrections are recorded here; the lead applies them.

## 1. Scope and method

### 1.1 Method

1. Every load-bearing factual claim of the documents in scope was entered in the ledger with its
   location, the evidence opened, a verdict and, where needed, the replacement text.
2. Evidence is primary: stored result JSON, solver logs, vendored source lines, git history,
   and re-execution of the cited command where it takes a few minutes.
3. Four sub-examiners checked `paper/main.tex`, `bench/`, the provenance, container and
   prior-art records, and `docs/RESULTS_E06.md` with `docs/RESULTS_E08.md`. Each received the
   documents and the data, not a conclusion.

### 1.2 Claims checked, per document and verdict

| Part | Documents | Rows | VERIFIED | WRONG | OVERSTATED | UNVERIFIED | STALE |
|---|---|---|---|---|---|---|---|
| R | `README.md` | 38 | 16 | 1 | 2 | 3 | 16 |
| M | `MEMORY.md` | 17 | 3 | 0 | 0 | 4 | 10 |
| A | `AGENTS.md`, Sections 1, 4, 5, 7, 10 | 24 | 6 | 3 | 2 | 0 | 13 |
| E1 | `docs/RESULTS_E01.md` | 5 | 3 | 0 | 0 | 1 | 1 |
| E2 | `docs/RESULTS_E02.md` | 12 | 8 | 2 | 1 | 0 | 1 |
| E3 | `docs/RESULTS_E03.md` | 7 | 4 | 1 | 1 | 1 | 0 |
| E4 | `docs/RESULTS_E04.md` (revision 2) | 18 | 12 | 3 | 1 | 1 | 1 |
| E5 | `docs/RESULTS_E05.md` (revision 2) | 10 | 9 | 1 | 0 | 0 | 0 |
| U | `upstream/ISSUE_FILED.md`, `COMMENT_01_FILED.md`, `FILED.md` | 30 | 21 | 0 | 5 | 4 | 0 |
| RR | Re-runs | 13 | 12 | 0 | 0 | 1 | 0 |
| S | `docs/RESULTS_E06.md` (revision 2) | 78 | 64 | 5 | 6 | 2 | 1 |
| T | `docs/RESULTS_E08.md` (numbers against data) | 58 | 45 | 7 | 3 | 0 | 3 |
| P | `paper/main.tex`, `paper/README.md` | 138 | 102 | 7 | 19 | 1 | 9 |
| B | `bench/STATUS.md`, `VALIDATION.md`, `DESIGN.md`, `ROADMAP.md` | 102 | 72 | 8 | 4 | 9 | 9 |
| XA | `artifacts/*/PROVENANCE.txt`, hashes | 26 | 18 | 1 | 2 | 3 | 2 |
| XB | `docker/README.md`, `docker/VALIDATION.md`, host tools | 37 | 25 | 1 | 2 | 5 | 4 |
| XC | `docs/PRIOR_ART_VERIFIED.md` and its uses | 28 | 20 | 1 | 0 | 3 | 4 |
| XD | `docs/NOVELTY_SEARCH.md`, `docs/PATENT_SEARCH.md` and their audits | 71 | 53 | 5 | 4 | 2 | 7 |
| Total | | 712 | 493 | 46 | 52 | 40 | 81 |

Reading of the totals: the numeric content of the result tables reproduces from the stored data
(every table of E02, E04, E05, E06 and E08 that was recomputed has zero numeric mismatches).
The defects are in status statements, in prose sentences that summarise the tables, in
cross-references, and in documents that were not updated when later results arrived.

### 1.3 Re-runs (ledger Part 8)

| # | Re-run | Outcome |
|---|---|---|
| 1 | E02 replay: stored false-alarm trace at scoreboard lead 3 and 4; one accepted trace | REJECT (7 items, 3 compared, fatal at cycle 28); REJECT (6, 2, cycle 26); ACCEPT (30 items, 26 compared). Equal to the record. |
| 2 | Formal stage of E04 (`rtl_ctl_tight`, depth 25, Yices in the container) with witness validation | `c_reject` at step 22; CONFIRMED FALSE ALARM by the four checks; `uvm_fatal` at cycle 20. Equal to the record. |
| 3 | E05 mutant campaigns `eg_period`, `eg_ctl_duty`, `m_fullcycle` at 20 configurations | 20/20 accepted with 0 compares; 0/20; 20/20 with compares. Consistent with the record. |
| 4 | E06 stage `b1r_m` at depth 27 with witness validation | `c_reject` at step 20, `c_vac` at step 25; CONFIRMED FALSE ALARM on the real PATTGEN classes. Equal to the record. |
| 5 | E06 mutant measurement | Not run: `experiments/e06_pattgen.py mutants` writes to `results/e06/`. The stored table was recomputed from `results/e06/mutants.json` and the activation counts were regenerated from the seed (S-058). |
| 6 | PWM oracle self-test; PATTGEN oracle self-test and SystemVerilog/Python equivalence (20 configurations per set) | "SELFTEST OK"; "69/69 checks passed"; "EQUIV OK" on 1793 traces. |
| 7 | Port against real classes, PWM (60 fresh traces, seed 777) | 0 disagreements; trigger rule of E04 agrees on 60 of 60. |
| 8 | Port against real classes, PATTGEN (reduced) | In-scenario 126 of 126 per version; 24 disagreements, all in the declared out-of-scenario class. |
| 9 | Port against real classes, SPI Host (reduced) | In-scenario 381 of 381 (master) and 371 of 371 (earlgrey). |
| 10 | Port against real classes, CSRNG (reduced) | Not completed. `checker_models/csrng/xcheck/replay_diff.py --n-rtl 2 --n-rand 10 --jobs 1 --out <private>` produced no output in 9 min 50 s (85 s of processor time, no child process) and was stopped by the examiner. No statement about the CSRNG port is made by this review. |
| 11 | sv2v translation check, 25 configurations, private directory | 25 of 25 identical. |
| 12 | Quickstart commands of `README.md` Section 5 and `AGENTS.md` Section 5 | All that were run exit 0. No command fails. Two commands have side effects that the documents do not state (Section 1.5 and row A-12). |
| 13 | Benchmark grader on the stored validation submissions | 61 of 67 re-graded, equal to the stored outputs; `bench/VALIDATION.md` regenerates byte-identically (B-024). |

### 1.4 Sub-examiner rows re-opened by the examiner

P-005, P-057, P-072, P-083, P-109, P-119 to P-121 (`paper/main.tex` lines read); B-055, B-064
(lines read); XA-003 (`data/pwm.hjson:41,49` read); XD-016 (file read; modification times
compared); B-058 and P-057 (recomputed from `results/e02_late_enable.json`). All eleven hold.

### 1.5 Disturbance caused by this review

1. The assignment asked for "`scripts/setup.sh --help`-level sanity only". The examiner ran
   `bash scripts/setup.sh --help` at 07:23 without first reading the script. The script has no
   argument handling: it executed the whole setup.
2. Effect: `build/ipgen/pwm` was re-rendered in place (42 files rewritten), and
   `build/TOOL_VERSIONS.txt` was rewritten. `.venv` and `third_party/` were not changed. No
   tracked file changed (`git status`).
3. Content check after the event: the five RTL files and the scoreboard under `build/ipgen/pwm`
   are byte-identical to the vendored copies; the sv2v translation equals
   `build/formal/pwm_rtl_flat.v` with the hash recorded by E04.
4. Consequence observed: the new modification times made `run_rtl.py` consider
   `build/rtl_master/trace_tb` out of date; one rebuild of that binary by another process
   started at 07:24:23.
5. Repair made by the examiner: the modification times of the 42 rewritten files were set back
   to that of the untouched file `build/ipgen/pwm/lint/pwm.vlt` (2026-11-23 18:21:07), so that
   the 19 mutant binaries and the other caches are not rebuilt. List of the files:
   `build/factcheck/lead/ipgen_rerendered_files.txt`.
6. Not established: whether a job of another agent read `build/ipgen/pwm/rtl/` during the
   two seconds of the re-render (07:23:11 to 07:23:12). A job that failed with a Verilator or
   sv2v parse error at that time should be repeated. The earlier content of
   `build/TOOL_VERSIONS.txt` is lost; the new content agrees with the tool versions in use.
7. The corresponding ledger row is A-13; the correction is an argument check in the script.

### 1.6 Not checked, and why

| Item | Reason |
|---|---|
| `docs/RESULTS_E07.md` | Not checked: in progress. File time 06:31:56; uncommitted changes; the jobs `sby_sp_b2_m`, `sby_sp_b4_m`, `sby_sp_b4_e` of `experiments/e07_spi_host.py` were running and `results/e07/stages/` was being rewritten throughout the review. |
| `README.md` as modified in the working tree | Another agent began editing `README.md` during the review (uncommitted at 07:43). Part R describes the committed text of `abfa32b`. |
| `docs/AUDIT_E08.md` and the revision of E08 in progress | Appeared at 07:31 during the review; 55 files under `results/e08/` were relabelled at the same time. Part T describes commit `d1dc4a0`. |
| The live upstream issue, comment and gist | No request to an outside service was made. Whether the stored texts equal the posted texts is UNVERIFIED (U-30). |
| The text of arXiv:2611.26588 | No copy is in the repository. Every quotation was compared with `docs/PRIOR_ART_VERIFIED.md` only (XC-004). |
| Upstream git history | `third_party/opentitan` is a shallow clone. "Branch, not a tag", "424 commits behind" and the scoreboard rewrite dates are UNVERIFIED (XA-008, XA-009, R-08). |
| `make setup`, `experiments/e02_late_enable.py`, `make clean` | Long or destructive on shared directories. |
| Six repair-task submissions and sandbox layers B and C of the benchmark | Need a container build of several GiB while five other solver containers were running (B-037, B-045, B-047, B-048). |
| Image build, the 12 host/container trace comparisons, the 8 smoke jobs | Heavy; not re-run (XB-022, XB-023). |
| Audit columns of the E04, E05, E06 tables | Compared with the audit documents, not re-derived from the audits' scratch data. |
| `docs/LANDSCAPE.md`, `docs/TARGET_SURVEY.md`, `docs/DESIGN_SOUNDNESS_MATRIX.md`, `docs/EXTRACTION_STUDY.md`, `docs/PRODUCT_OPTIONS.md`, `docs/patent/` | Outside the assigned scope, or created during the review. |

## 2. Errors (WRONG)

46 rows. The table lists those that change what a reader concludes; the remainder are in the
ledger (P-057, P-067, P-070, B-041, B-100, XB-025, XD-018, XD-023, XD-062, S-015, S-017, S-066,
T-005, T-048, E5-05, R-30, E3-02).

| # | Row | Location | Statement | Correct statement |
|---|---|---|---|---|
| 1 | P-005 | `paper/main.tex:83-84` (abstract) | "Each experiment was audited by an agent with a refutation brief" | E04, E05 and E06 were audited; E02 was audited in its 640-run form; E01 and E03 are unaudited (the paper's own Table 16 says so). |
| 2 | P-119, P-120 | `paper/main.tex:2661-2668` | SPI Host oracle "unaudited"; CSRNG oracle "uncommitted"; "no audit exists for either" | Both oracles were committed and audited before the paper commit (`25ec7b6`, `43ad49c`, `122a6b5` precede `d6817b4`). |
| 3 | E4-15 | `docs/RESULTS_E04.md:504-505`, `:563-564` | "Nothing has been posted. It should not be posted before the evidence of Section 3.9 is obtained." | The follow-up comment was posted on 2026-11-23, 23 minutes before this revision was committed. |
| 4 | E4-11, P-072 | `docs/RESULTS_E04.md:385`; `paper/main.tex:1213` | "C1, the class reported upstream, is the rarest reachable class" | The same table estimates C3 at about 1e-6 and C4 below 1e-9, against 5e-5 for C1. C1 is estimated rarer than S1 and C2 only. |
| 5 | E2-05, P-057, B-058 | `docs/RESULTS_E02.md:363-364`; `paper/main.tex:936`; `bench/VALIDATION.md:376-377` | "The sweep samples G = 14, 15, 18, 19, 22, 23" | Period-2 gaps sampled: 2 to 15, 18, 19, 22, 23. Gaps 16 and 17 are not sampled (that part is right). |
| 6 | E2-02 | `docs/RESULTS_E02.md:30`; `harness/replay/AUDIT_01.md:37`; `paper/main.tex:977-978` | "14 template substitutions" | 17. Recorded as pitfall P33 on 2026-11-23 and not corrected in place. |
| 7 | E4-06 | `docs/RESULTS_E04.md:179` | over-prediction at "`X = 5, Y = 0, D = 4`" | `X = 6, Y = 0, D = 4`. |
| 8 | B-064 | `bench/DESIGN.md:5-7` | "first drafted as 'ScoreboardBench'; that name collides with an existing benchmark" | First drafted as "EscapeBench"; that name collides. As written, the document says the name in use collides. |
| 9 | B-055 | `bench/VALIDATION.md:359-360` | "`upstream/ISSUE_DRAFT.md` (drafted, not filed)" | Filed 2026-11-23 as lowRISC/opentitan#32615, 38 minutes before the record was generated. |
| 10 | B-063 | `bench/VALIDATION.md:437-439` | The F2 exploit submissions "fail at the syntax-tree check" with the first gate bypassed | Section 4.2 of the same file: layer B does not reject them as submitted. |
| 11 | B-004 | `bench/STATUS.md:3` | "Repository commit at the time of writing: `f4e916a`" | `e9fdc18`. |
| 12 | B-023 | `bench/STATUS.md:92` | "no collision check of the name" | One GitHub repository search is recorded (`docs/NAMING.md`). |
| 13 | S-049 | `docs/RESULTS_E06.md:482` | "`c_clean` reached in every C stage, witness ACCEPT" | Unreached in `c4_m`, `c4_e`; the `cc_e` witness is rejected by the real classes. |
| 14 | S-052 | `docs/RESULTS_E06.md:486`; `docs/AUDIT_E06.md:39-42` | "154 stored witnesses of 16 stages" | 157. |
| 15 | T-016, T-023 | `docs/RESULTS_E08.md:148`, `:229-230`, `:753` | S-01 on "932 of 932" traces | 923 of 932; nine master out-of-grammar traces carry S-02 without S-01. The conclusion stands. |
| 16 | T-040, T-056 | `docs/RESULTS_E08.md:469`, `:710`, `:778-783` | "the port of 05:26" is the older port; 12 runs "on the current port" | The files stamped 05:26 are the current port; the older-port records date from 04:39 to 05:19; 0 of those 42 runs used the current port. |
| 17 | T-034 | `docs/RESULTS_E08.md:387-388` | out-of-grammar labels "state L2 only" | Three cells of its own table are labelled "L3 FLAGS". |
| 18 | XA-024, A-06 | `AGENTS.md` Section 4 | "the PATTGEN clones" | Extracted trees without git metadata; six exist (PATTGEN, SPI Host, CSRNG, two versions each). |
| 19 | XC-024 | `README.md:445-448` | Four statements about external work without the label or a verification status | Rule 3.1.3 requires "secondhand" and the status of the `docs/LANDSCAPE.md` entry. |
| 20 | XD-016 | `docs/NOVELTY_SEARCH.md:37`, `:453`, `:469`, `:729` | C5 "Planned. Not built." | `tools/extract/` and `docs/EXTRACTION_STUDY.md` hold a working spike (both uncommitted; the study file was last written at 07:29, after the record). |
| 21 | XD-037 | `docs/DESIGN_SOUNDNESS_MATRIX.md:3-5` | "results are in `docs/RESULTS_E09.md`" | The file does not exist. |
| 22 | A-24 | `AGENTS.md` rules 3.1.5 and 8.6 | Status tables are updated in the commit that changes a result | Not done by any of the seven result commits after `abfa32b`. |
| 23 | A-13 | `scripts/setup.sh` | (no statement) | Any invocation, including `--help`, runs the setup (Section 1.5). |

## 3. Overstatements

52 rows. Grouped by kind.

| # | Kind | Rows | Statement | What the evidence supports |
|---|---|---|---|---|
| 1 | E02 stated without its qualification (rule 3.1.6) | R-02, A-02, E2-10, E3-07, P-126 to P-138 | Seventeen sentences or table rows state the late-enable false alarm with part or none of the four-part qualification. The paper's macros `\qual` and `\qualshort` do not contain the trigger condition, so no sentence of the paper carries all four parts. | Each sentence needs: reduced environment; trigger condition `G >= 5P + 3 + skew`; nearly unreachable by the regression; not reproduced in the full dvsim bench. |
| 2 | Universals | P-011, P-012, P-017, R-36, XD-004 | "the audits caught each instance"; "an adversarial audit of each component and each experiment"; "Every number ... names the repository file that backs it"; "Qualified everywhere" | The audits caught the listed instances; E01 and E03 have no audit; 7 of 138 numbers are not supported by the named source; one unqualified sentence remains at `docs/NOVELTY_SEARCH.md:516`. |
| 3 | Positioning against prior work | P-111, XD-033, XD-034, P-083 | Replay on the real classes as a point of difference; the 2026 poster as the only two-direction precedent; "no formal model of a production UVM scoreboard or monitor used as the object of model checking was found"; "the confirmed new escape" | `docs/NOVELTY_SEARCH.md` revision 2 holds CompMon (DVCon 2011) as formal two-direction verification of a production monitor and marks replay as anticipated. "New" is a novelty word that rule 3.1.7 forbids. |
| 4 | Port agreement | E4-07 | "0 disagreements between the Python port and the real classes" | Verdict agreement on 3528 traces. The cycle of the first report was not compared in those sweeps. |
| 5 | "Audited" applied to revision 2 | S-005 | "the audited PATTGEN components (oracle ..., RTL harness ...)" | The oracle was audited at revision 1; the RTL harness has no audit of its own. |
| 6 | Provenance | XA-003, XA-017 | "Files here are the templates rendered with module_instance_name=pwm"; "verbatim" | Six master PWM files are not ipgen output and keep unrendered template syntax, among them `data/pwm.hjson` and `doc/registers.md`, which the oracle author may read. The other directories are subsets. |
| 7 | Sizes and versions | XB-004, XB-035, S-009, T-053 | "1.49 GB unpacked"; "Yosys 0.71" | Unpacked layers 1.10 GB (1.49 GB in the image store); container Yosys 0.71+77, host Yosys 0.71+post. |
| 8 | Benchmark sandbox | B-016, B-094, B-077, B-101 | "Each sandbox layer stops the inline-C submission"; "Docker's default (empty) environment"; earlgrey tasks "validated" | Layer B does not stop the submission as submitted; the environment is not empty; the two earlgrey tasks are suspended and not validated. |
| 9 | Public statements | U-18, U-19, U-23, U-25, U-27 | Section 7 | Section 7 |
| 10 | Other | A-12, S-012, S-016, S-029, S-061, T-010, T-042, P-103, XD-052 | Ledger | Ledger |

## 4. Stale statements

81 rows. `README.md`, `MEMORY.md`, `AGENTS.md`, `llms.txt` and `docs/GLOSSARY.md` were last
committed in `abfa32b` (2026-11-23 20:24); 49 commits follow. Each stale status line and its
current truth:

| # | Rows | Stale statement (documents) | Current truth (evidence) |
|---|---|---|---|
| 1 | R-01, A-01, M-01 | "three recorded results on one IP"; E04, E05, PATTGEN "in progress" | E01 to E06 recorded; E04, E05, E06 at revision 2 after adversarial audits; E08 recorded, audit delivered 2026-11-24; E07 in progress. |
| 2 | R-16, A-17, M-04, XA-025, B-055 | Upstream issue "Drafted, not filed" (`README.md:140`, `:383`; `AGENTS.md` Section 7; `MEMORY.md` D26, Q15, Q21; `llms.txt:110`) | Filed 2026-11-23 as lowRISC/opentitan#32615 with a public gist; one follow-up comment posted the same day; no response recorded. This is a public disclosure date on which `docs/PATENT_SEARCH.md` relies. |
| 3 | B-089 to B-091, R-38, A-18, M-15 | Benchmark: "Graders validated"; audit "in progress ... not yet delivered"; "Six of six tasks validated: 6 known-good pass, 11 known-bad fail" | Audit delivered 2026-11-23 (before the README refresh): NOT FIT, two critical defects. Two tasks suspended. Revision self-validated on 67 author-written submissions; unaudited. |
| 4 | R-06, R-22, A-08, A-16, R-33 | "No PWM mutant is registered"; fidelity link 5 "Not started" | 19 PWM mutants, 28 campaigns (E05); 24 PATTGEN mutant directories (E06); 14 CSRNG (E08). |
| 5 | R-04, R-24, M-11, B-068 | Oracle "not calibrated against the earlgrey RTL"; "13 of 14 ... untriaged" | Calibrated in E05, Section 3.1 (deviations D1 to D3). Not applied to the benchmark grader. |
| 6 | R-23 | "Not yet established": any audited escape; any bounded guarantee; a second false-alarm class | Escapes: audited (E05, E06), reduced environment. Bounded statements G1 to G5 of E04 for the port under listed assumptions. Classes C2, C3, C4, S1 (E04). No bounded guarantee for the escape direction. |
| 7 | R-07, R-25, A-03, XA-026, P-040, P-121, P-122, B-083 | SPI Host and CSRNG "Not started"; "No model, oracle, replay engine ... exists" | Oracles (audited at revision 1), ports and replay engines (audited) exist for both; E08 recorded; E07 in progress. |
| 8 | M-03 | D24: closure on one scoreboard | Not reached: "closure" withdrawn in E04 revision 2; no completeness claim in E05. `docs/GLOSSARY.md` still defines "Closure" without this outcome. |
| 9 | R-17, A-19 | Paper: "First draft", 15 pages, 25 gaps | Second draft, 45 pages, 29 marked gaps. |
| 10 | R-35, M-05, XD-030, XD-031, P-112, P-113, XD-035, XD-071 | Two unread items (B03, A20); "Not searched: IEEE Xplore ... patent databases" | A20 read as site text on 2026-11-24; B03 unread. IEEE Xplore (25 metadata queries) and USPTO full text (67 queries) searched. Not searched: ACM Digital Library, Google Scholar, non-US patent databases. Rule 3.1.7 still forbids a novelty claim. |
| 11 | A-14, A-15, A-20, A-21, A-04 | `AGENTS.md` Section 7: "Do not edit while E04 and E05 are in progress"; four PATTGEN rows "In progress ... Do not read"; no rows for SPI Host, CSRNG, mutants; Section 3.3 without SPI Host and CSRNG | Delivered and audited; rows and access lists missing. |
| 12 | M-14, A-23, XB-029 to XB-033 | Disk: 19 GiB free, 96%; `build/` 388 MB | 10 GiB free, 98%; `build/` 3.9 GB; `third_party/` 119 MB. |
| 13 | M-10 | P27: the replay testbench runs the scoreboard's reset branch | Default start-up changed in `e9fdc18`; 1024 stored runs re-checked, 0 verdict changes. |
| 14 | E1-05, E2-12, E4-17, S-001, T-001, XD-063 | "audit ... in progress"; "Commit range: uncommitted"; "Upstream position ... unknown" | Audit delivered; documents committed; issue filed. |
| 15 | XC-005 to XC-007 | `docs/PRIOR_ART_CORRECTIONS.md:4`: "None of the edits below has been applied." | All were applied on 2026-11-23. |
| 16 | P-109, P-110 | Related-work statements of the paper | Superseded by `docs/NOVELTY_SEARCH.md` revision 2 (Section 3, kind 3). |
| 17 | T-032, T-046 | Kind labels and `ack_wide` "plausible" in `docs/RESULTS_E08.md` | Relabelled in the working tree at 07:31 on 2026-11-24. |
| 18 | P-123 | "1232 files, 8 723 718 bytes" | Correct at `b5c917d`; at HEAD 1911 files, 89 090 401 bytes. |
| 19 | XD-017, XD-061, B-081, B-082, B-092, B-093, R-32, R-37, M-07, M-16 | Cross-references and lists | Ledger. |

## 5. Unverified statements

40 rows. What would verify each group:

| # | Rows | Statement | What would verify it |
|---|---|---|---|
| 1 | XA-008, XA-009, R-08, M-02, M-06, XA-020 | `earlgrey_1.0.0` is a branch and no tag exists; "424 commits behind"; scoreboard rewritten 2024-12 to 2025-01. `MEMORY.md` P1 labels these "verified". | `git ls-remote`, `git rev-list --count` and `git log -- <template>` against upstream. Nothing in the repository supports the label. |
| 2 | XC-004, XC-021 | The prior-art record equals the paper text | A stored copy of the paper with its SHA-256; re-run of the quotation match. |
| 3 | U-30, XD-067 | The stored issue and comment equal the posted texts; the gist holds 18 files of which 17 equal `upstream/repro/` | `command gh issue view 32615 -R lowRISC/opentitan --json body,comments`; a diff of the gist. |
| 4 | R-15, M-08, E3-06 | sv2v check "200 of 200" | A stored output of the 200-configuration run (25 of 25 today). |
| 5 | E1-03 | E01 attribution counts; 223/177; 164 of 400 | Stored output of `e01b_triage_enable.py` on the revision-1 oracle. |
| 6 | E4-04 | "All 84 witness traces of run 1" re-simulate | The run-1 witness records, which were overwritten. |
| 7 | R-31 | Refresh run `readme_check_rtl_m` (22 min 14 s, exit 2) | Its log; not stored. |
| 8 | U-09, U-10, U-15, XB-036, XB-037 | UVM kit version; list of real and stubbed sources; four spot checks of the fix; sby commit | Kit release notes; the replay build list; stored spot-check outputs; the sby commit. |
| 9 | B-007, B-021, B-027, B-030, B-037, B-045, B-047, B-048, B-084 | Benchmark timing and incident statements; repair-task and sandbox rows | Stored logs; the repair task on an idle Docker VM. |
| 10 | XB-021 to XB-023 | Container `.venv`; image build time; host/container comparison; smoke jobs | Re-run of `docker/compare_traces.sh` and `docker/smoke/run_smoke.sh`. |
| 11 | RR-13, S-055, S-063, XD-024, XC-027, P-043, M-17 | Ledger | Ledger |

## 6. Cross-document inconsistencies

| # | Quantity or statement | Document A | Document B | Which is right |
|---|---|---|---|---|
| 1 | Upstream issue state | `README.md:140`, `AGENTS.md` Section 7, `MEMORY.md` D26, `llms.txt:110`, `bench/VALIDATION.md:359`: not filed | `upstream/FILED.md`, `docs/PATENT_SEARCH.md:263-269`, `paper/main.tex:2024`: filed | Filed. |
| 2 | Follow-up comment | `docs/RESULTS_E04.md:504-505`, `docs/AUDIT_E04.md` Section 7.2: nothing posted; not to be posted before the nightly evidence | `upstream/FILED.md:31-37`: posted 2026-11-23 | Posted. |
| 3 | Template substitutions | `docs/RESULTS_E02.md:30`, `harness/replay/AUDIT_01.md:37`, `paper/main.tex:977`: 14 | `upstream/ISSUE_FILED.md:13`, `MEMORY.md` P33: 17 | 17. |
| 4 | Period-2 gaps sampled by E02 | `docs/RESULTS_E02.md:363`, `paper/main.tex:936`, `bench/VALIDATION.md:376`: 14, 15, 18, 19, 22, 23 | `results/e02_late_enable.json`: 2 to 15, 18, 19, 22, 23 | The data. |
| 5 | Rarest class | `docs/RESULTS_E04.md:385`, `paper/main.tex:1213`: C1 | `docs/RESULTS_E04.md:381-382`: C3, C4 rarer | The table. |
| 6 | E03 wall time | `docs/RESULTS_E03.md:44`, `README.md:326`, `paper/main.tex:2081`: 3 min 55 s | `build/formal/rtl_m.out:55`: 234 s | 3 min 54 s. |
| 7 | Benchmark state | `README.md` Sections 4, 10; `AGENTS.md` Section 7: validated, audit pending | `bench/STATUS.md`, `bench/AUDIT_01.md`: not fit; two tasks suspended | `bench/`. |
| 8 | Scoreboard rewrite and the nightly report | `README.md:111-112`, `upstream/CHECKLIST.md:44`: rewrite merged 2025-01 | `upstream/COMMENT_01_FILED.md:33`, `docs/EVIDENCE_NIGHTLY.md:16-18`: the report of 2025-02-08 "predates this scoreboard" | The report is of the earlier scoreboard version (line 251, `UVM_ERROR`); that it predates the rewrite is not established (U-25). |
| 9 | Two-direction precedent | `paper/main.tex:156-160`, `:2470-2474` | `docs/NOVELTY_SEARCH.md` Sections 3.7, 6.3, 6.4 | The novelty record. |
| 10 | Unread items | `README.md:455-457`, `MEMORY.md` D28, `docs/LANDSCAPE.md:518`, `paper/main.tex:2483`: A20 unread | `docs/NOVELTY_SEARCH.md:158`: read 2026-11-24 | The novelty record. |
| 11 | Image size | `docker/README.md:43`, `AGENTS.md` Section 10.4, `paper/main.tex:635`: 1.49 GB unpacked | `docker history`: 1.10 GB | 1.10 GB unpacked. |
| 12 | E06 witness count | `docs/RESULTS_E06.md:486`, `docs/AUDIT_E06.md:39-42`: 154 | `build/audit_e06/rewit.json`: 157 | 157. |
| 13 | S-01 coverage in E08 | `docs/RESULTS_E08.md:148`, `:753`: 932 of 932 | its own table, row `:138`: 51 of 60 for one row | 923 of 932. |
| 14 | Paper's audit coverage | `paper/main.tex:83-84`: each experiment audited | `paper/main.tex:2693-2694`: E01, E03 unaudited | The table. |
| 15 | "Closure" | `MEMORY.md` D24, `docs/GLOSSARY.md:18`, `llms.txt:118` ("E04, closure of ...") | `docs/RESULTS_E04.md:10-12`: not a closure | E04 revision 2. |
| 16 | E04 next step 4 | `docs/RESULTS_E04.md:570-571` asks the lead to update `README.md`, `MEMORY.md` and the GLOSSARY | None was updated | Open. |

## 7. Public statements

Texts examined: `upstream/ISSUE_FILED.md` (issue lowRISC/opentitan#32615, filed 2026-11-23) and
`upstream/COMMENT_01_FILED.md` (follow-up comment of the same day), as stored. Nothing was
posted, fetched or sent by this review.

### 7.1 The issue

1. No sentence of the issue is wrong against the repository evidence. Every line reference
   holds at the cited commit (U-03 to U-05, U-07, U-16, U-17): scoreboard lines 25-28, 29, 46,
   158-175, 160, 165-167, 171, 192, 375, 384, 387-393, 392, 400, 521-524, 571; monitor lines
   135-136 and 179-196; `pwm_base_vseq.sv.tpl` lines 86-88; `theory_of_operation.md` lines 135,
   137, 169-171. The count of 17 substitutions holds (U-02).
2. Every number holds against `results/e02_late_enable.json` and `upstream/fix_eval/`: 990 runs;
   247 rejections, all among the 363 runs that meet the condition; 0 in 627; 8 of 8 at `P = 2`
   and `L` of 3 or 4; the fix table 217 / 30 / 627 / 96 / 20; 4 and 21 fewer compared items; 115
   of 115; 65 = 15 + 30 + 20; all 990 verdicts unchanged under the bench start-up (U-11, U-12,
   U-14, U-16).
3. Now known to be incomplete (both points are stated in the follow-up comment):
   1. The suggested change removes the late-enable class only (U-18).
   2. The sentence on `PWM_EN` written before the fifth item (issue line 35) omits that the
      unmodified design is still rejected in blink and heartbeat mode in that regime (U-19).
4. Unverified in the issue: the UVM library version, the list of real and stand-in components,
   the four spot checks (U-09, U-10, U-15). The frequency estimates are labelled as estimates.

### 7.2 The follow-up comment

| # | Row | Sentence | Finding | Evidence |
|---|---|---|---|---|
| 1 | U-27 | Item 4: "A channel run at `A = B = 0x7fff` is then predicted with duty 0 ... the scoreboard rejects the correct output for that configuration." | OVERSTATED. The rejection requires `DC_RESN >= 1`. At `DC_RESN = 0` the configuration is accepted. | `docs/RESULTS_E04.md:104`, `:613` |
| 2 | U-23 | Item 2: "The mismatch is observable only for `A = B = 0`, `X = Y = 0xFFFF`" | OVERSTATED as a general statement. It holds among the four value pairs that `pwm_perf_vseq` draws. Other heartbeat configurations with `A = B` are rejected in the same environment. | `results/e04/rtl_s3_p2_a_trace2.txt`; `results/e04/fix_eval.json` (heartbeat `A = B = 0x4000`, `X = 4`, `Y = 0x3fff`) |
| 3 | U-23 | Item 2: "line 384 fires about 65545 pulse cycles after the enable" | Imprecise. Measured: 65538 pulse cycles after the enable (fatal at core cycle 131090, enable at cycle 15, 2 clocks per pulse cycle; 65540 items). 65545 is the compared count of a different, accepted run. | `build/e04_s1_perf.out`; `docs/RESULTS_E04.md:424-428` |
| 4 | U-25 | Item 3: the public report "is from February 2025 and predates this scoreboard" | OVERSTATED. Established: the report was produced with the earlier scoreboard (mismatch at line 251 with severity `UVM_ERROR`, which is line 251 of the `earlgrey_1.0.0` scoreboard). Not established: that it predates the rewrite; the repository's own record dates the merge of the rewrite to January 2025. | `results/nightly/opentitan_pwm_report_2025-02-08.html`; `artifacts/opentitan_pwm/earlgrey_1.0.0/dv/env/pwm_scoreboard.sv:251`; `upstream/CHECKLIST.md:44` |
| 5 | U-21 | Item 1, first case: restricted to `CLK_DIV=0, DC_RESN=0` and to an expectation "about four or more items ahead" | Incomplete against E04 revision 2, which was written after the comment. A lead of three items also rejects when the shorter blink parameter is 3 to 6, without the top phase-delay bit; and the same branch was observed at 4 core clocks per pulse cycle (12 runs). | `docs/RESULTS_E04.md:132`, `:207-212`; `results/e04/c2_directed.json`, `c2_p4_advance.json` |
| 6 | U-22 | Item 1, second case: "Blink with `BLINK_PARAM.X = 0` or `Y = 0`" | Incomplete. The rule rejects for a shorter parameter of 0, 1 or 2. One of the two stored witnesses fails through expiry of the window, not through the resynchronisation at lines 314-321. | `docs/RESULTS_E04.md:131`, `:136-137`, correction A8 |
| 7 | U-24 | Item 3: "1 in 10000 `pwm_rand_output` seeds" | Within the recorded range (1e-4 to 4e-4), at its lower end; the point estimate of revision 2 is 2.8e-4. The estimate for `pwm_heartbeat_wrap` (2e-4 to 7e-4) is absent from the comment. | `docs/RESULTS_E04.md:361-363` |

Every line reference of the comment holds (165-167, 568-574, 571, 384, 314-321, 440, 535, 50,
422-423). Item 3's rate for `pwm_perf` (about 3 in 1000) and for `pwm_phase` (about 1 in 1000)
agree with E04 revision 2. All rates are estimates from source reading, as the comment states.

Process fact: `docs/AUDIT_E04.md` Section 7.2 and `docs/RESULTS_E04.md` Section 3.10 state that
the follow-up should not be posted before the nightly evidence was obtained. It was posted with
item 3 amended to say that the public record cannot test the prediction. The prediction of
visible `pwm_perf` failures (about 3 % of regression runs) therefore stands in public,
untested.

### 7.3 What a correction comment would need to say

A factual list for the owner's decision. Nothing has been drafted for posting.

1. Start-up case (item 4): the rejection was observed only for `DC_RESN >= 1`; at `DC_RESN = 0`
   that configuration is accepted.
2. Heartbeat `A = B` (item 2): "observable only for `A = B = 0`, `X = Y = 0xFFFF`" refers to the
   value pairs `pwm_perf_vseq` generates; other `A = B` heartbeat configurations are also
   rejected in the reduced environment. The fatal occurs about 65538 pulse cycles after the
   enable, not 65545.
3. Blink and heartbeat (item 1): the first case also occurs with the expectation three items
   ahead when the shorter blink parameter is 3 to 6, and was observed at 4 core clocks per
   pulse cycle; the second case applies to a shorter parameter of 0, 1 or 2.
4. Nightly record (item 3): the February 2025 report was produced with the earlier scoreboard
   (line 251); whether it predates the rewrite was not established.
5. Optional: the `pwm_rand_output` estimate has a range of 1 to 4 in 10000; `pwm_heartbeat_wrap`
   is estimated at 2 to 7 in 10000.

Before any posting: compare the stored texts with the live issue (U-30).

## 8. Systemic observations

| # | Pattern | Kind | Instances | Source of the error |
|---|---|---|---|---|
| 1 | The top-level documents were not updated with the results. | STALE | 39 of the 79 rows of Parts R, M, A | Rules 3.1.5 and 8.6 of `AGENTS.md` were not followed by any result commit after `abfa32b`. Three result documents record the omission themselves (`RESULTS_E04.md:75`, `RESULTS_E05.md:53-54`, `RESULTS_E06.md:57`) and assign it to the lead. Subagents are barred from editing these files; no step transfers their request to the lead. |
| 2 | Status written at commit time was already false. | WRONG | P-119, P-120, B-055, B-090, E4-15 | Parallel agents wrote status from a snapshot taken minutes earlier. The README refresh of 20:24 says the bench audit is "not yet delivered"; it was committed at 20:13. |
| 3 | An error in one document is copied to others without re-derivation. | WRONG | Gap list (E02 to paper and bench); "14 substitutions" (audit to E02 to paper); "rarest class" (audit to E04 to paper); 154 witnesses (audit to E06); 3 min 55 s | Documents cite documents. A statement checked against a document, not against the data, inherits the error. |
| 4 | A known error is recorded and not corrected in place. | WRONG | P33 (17 against 14), recorded on 2026-11-23 | Rule 3.4.4 requires correction in place. |
| 5 | Tables are right; the prose summarising them is not. | WRONG, OVERSTATED | E4-06, E4-11, S-049, S-052, T-016, T-048, P-070, B-041 | Tables are generated from the data; summary sentences are written by hand. |
| 6 | Universal words. | OVERSTATED | "each", "every", "all", "none", "everywhere" in P-005, P-011, P-017, R-36, S-049, XD-004, B-016 | The audits removed "closure" and "every class"; the same form recurs at smaller scale. |
| 7 | The E02 qualification rule is not enforced. | OVERSTATED | 17 sentences; `AGENTS.md` itself (A-02) | `paper/check_quotes.py` counts macro occurrences; the macros lack the trigger condition. |
| 8 | "Audited" names a revision that the audit did not examine. | OVERSTATED | S-005; every revision-2 document (E04, E05, E06, five oracles, ports, replay engines, novelty and patent records) | Audit, then correction by the author, then no second look. The documents say "unaudited" in most places; the short forms drop it. |
| 9 | Run records are not stored. | UNVERIFIED | Section 5, groups 4 to 9 | Logs live under `build/`, which is not versioned and is overwritten. |
| 10 | Shared files under `build/` are written by canonical commands. | Process | A-12, A-13; `experiments/e05_mutants.py:205` writes to `results/e05/` whatever `--out` is; `docs/RESULTS_E05.md` I6; `docs/RESULTS_E04.md` K4 | Default output paths are shared; this review itself disturbed `build/ipgen` (Section 1.5). |
| 11 | Labels "verified" without evidence in the repository. | UNVERIFIED | `MEMORY.md` P1, P5, D5 | Verified once against the network; the evidence was not stored. |
| 12 | A public statement was made against the recorded advice of the audit that drafted it. | Process | E4-15, U-29 | Section 7.2. |

## 9. Consolidated correction list

Ordered by severity. Each item names file and line; the replacement text is in the ledger row.

### 9.1 Before the work is shown to an attorney or to reviewers

| # | File and line | Action | Row |
|---|---|---|---|
| 1 | `README.md:140`, `:383`; `AGENTS.md` Section 7 row `upstream/`; `MEMORY.md:46`, `:114`, `:120`; `llms.txt:110`; `bench/VALIDATION.md:359-360` | State that the issue was filed on 2026-11-23 and that a follow-up comment was posted. | R-16, A-17, M-04, B-055 |
| 2 | `upstream/COMMENT_01_FILED.md` (public) | Owner's decision on a correction comment; facts in Section 7.3. First compare the stored texts with the live issue. | U-21 to U-27, U-30 |
| 3 | `paper/main.tex:83-84`, `:113-115`, `:168-170`, `:2789-2790` | Remove "Each experiment was audited" and "caught each instance"; state which experiments were audited. | P-005, P-011, P-017 |
| 4 | `paper/main.tex:156-160`, `:2435-2447`, `:2470-2474`, `:2483-2491`, `:2373-2375`, `:1541`; `paper/refs.bib` | Align the related-work section with `docs/NOVELTY_SEARCH.md` revision 2; cite CompMon (2011) and the other precedents; delete "new". | P-083, P-109 to P-113, XD-033 to XD-035 |
| 5 | `paper/main.tex:603-604`, `:2655-2673`, `:2685-2697`, `:2717-2718`, `:2765`, `:2796`; `paper/README.md:67-68`, `:229-230` | Correct the SPI Host and CSRNG status. | P-040, P-119 to P-122, P-125 |
| 6 | `README.md:11-16`, `:93-97`, `:106-109`, `:156-167`, `:187-194`, `:425-426`, `:453-459`, `:472`, `:487-504`; `AGENTS.md` Sections 1, 7, 10; `MEMORY.md:8`, `:15`, Sections 3 and 4 | Refresh the status to 2026-11-24. | Parts R, M, A |
| 7 | `README.md:141`, `:159`, `:489`, `:492`; `AGENTS.md` Section 7 row `bench/` | Replace "Graders validated" by the audit verdict (not fit; revision unaudited; two tasks suspended). | B-089 to B-091 |
| 8 | `docs/RESULTS_E04.md:504-505`, `:563-564` | Record that the follow-up was posted. | E4-15 |
| 9 | `docs/NOVELTY_SEARCH.md:37`, `:453`, `:469`, `:729`, `:38`, `:478-482`, `:730`; `docs/DESIGN_SOUNDNESS_MATRIX.md:3-5` | Correct the state of contributions C5 and C6; remove the reference to a missing results file. | XD-016, XD-017, XD-037 |
| 10 | `artifacts/opentitan_pwm/PROVENANCE.txt:5-8` | State that six files are not ipgen output and keep template syntax; decide whether the oracle is affected by `data/pwm.hjson:41,49` and `doc/registers.md`. | XA-003 |

### 9.2 Errors of fact in result documents

| # | File and line | Action | Row |
|---|---|---|---|
| 11 | `docs/RESULTS_E04.md:385`, `:526`; `paper/main.tex:1213` | "C1 is rarer than S1 and C2; C3 and C4 are estimated rarer still." | E4-11, P-072 |
| 12 | `docs/RESULTS_E02.md:363-364`; `paper/main.tex:936`; `bench/VALIDATION.md:376-377` | Gaps sampled: 2 to 15, 18, 19, 22, 23. | E2-05, P-057, B-058 |
| 13 | `docs/RESULTS_E02.md:30`; `harness/replay/AUDIT_01.md:37`; `paper/main.tex:977-978` | 17 substitutions. | E2-02 |
| 14 | `docs/RESULTS_E04.md:179` | `X = 6, Y = 0, D = 4`. | E4-06 |
| 15 | `docs/RESULTS_E04.md:166-167`, `:343` | "0 verdict disagreements"; state that the report cycle was not compared. | E4-07 |
| 16 | `docs/RESULTS_E04.md:94-95` | "all 84 witness records now stored". | E4-04 |
| 17 | `docs/RESULTS_E03.md:44`; `README.md:326`; `paper/main.tex:2081` | 3 min 54 s. | E3-02, R-30 |
| 18 | `docs/RESULTS_E05.md:37` | 18 mutants in step 6; 19 after revision 2. | E5-05 |
| 19 | `docs/RESULTS_E06.md:482`, `:486`, `:626`, `:108`, `:109`, `:17-19`, `:204`, `:578-579`; `docs/AUDIT_E06.md:39-42` | Corrections of S-049, S-052, S-066, S-015, S-017, S-005, S-029, S-061. | Part S |
| 20 | `docs/RESULTS_E08.md:148`, `:229-230`, `:753`, `:469`, `:710`, `:778-783`, `:387-388`, `:593`, `:55-57`, `:520` | Corrections of T-016, T-023, T-040, T-056, T-034, T-048, T-005, T-042; to be merged with the audit `docs/AUDIT_E08.md`. | Part T |
| 21 | `paper/main.tex:1106-1108`, `:1161-1163`, `:2051` | P-067, P-070, P-103. | Part P |
| 22 | `bench/DESIGN.md:5-7`, `:141`, `:174`, `:299`, `:365`, `:459-461`; `bench/STATUS.md:3`, `:53`, `:92`; `bench/VALIDATION.md:161`, `:437-439`; `bench/ROADMAP.md:14`; `bench/graders/sandbox.py:5`; `bench/tasks/pwm-eg-escape-l{1,3}.md` front matter | Corrections of Part B. | B-004, B-016, B-023, B-041, B-063, B-064, B-068, B-077, B-081 to B-083, B-094, B-100, B-101 |

### 9.3 Rule compliance

| # | File and line | Action | Row |
|---|---|---|---|
| 23 | `paper/main.tex:43-57` and the twelve sentences of P-126 to P-137; `README.md:13-14`; `AGENTS.md` Section 1; `docs/RESULTS_E02.md:9-11`; `docs/RESULTS_E03.md:3` | Put the four-part E02 qualification, with the trigger condition, in each sentence. | R-02, A-02, E2-10, E3-07, P-126 to P-138 |
| 24 | `README.md:445-448` | Add the label "secondhand" and the verification status of each `docs/LANDSCAPE.md` entry. | XC-024 |
| 25 | `MEMORY.md:54` (P1), `:25` (D5); `README.md:111-112`, `:116` | Change the label to "secondhand" or store the evidence (`git ls-remote` output). | XA-008, XA-009, R-08 |
| 26 | `docs/PRIOR_ART_VERIFIED.md:7-8`; `docs/PRIOR_ART_CORRECTIONS.md:4`, `:186-188` | State that the corrections were applied. | XC-005 to XC-007 |
| 27 | `docs/GLOSSARY.md:18`; `MEMORY.md:44`; `llms.txt:118` | Record that E04 is not a closure. | M-03 |

### 9.4 Process and tooling

| # | File | Action | Row |
|---|---|---|---|
| 28 | `scripts/setup.sh` | Reject unknown arguments; print usage for `--help`; do not re-render when the output is current. | A-13 |
| 29 | `rtl_harness/check_sv2v.py`; `experiments/e05_mutants.py:205` | Private working directory per invocation; no write into `results/` outside `--out`. | A-12, RR-06 |
| 30 | `AGENTS.md` Section 8 | Add a step by which a subagent's request to update `README.md` and `MEMORY.md` reaches the lead in the same commit. | A-24 |
| 31 | `results/` | Store the logs that back a cited figure (sv2v 200-configuration run; E01 triage; refresh runs; benchmark timings). | Section 5 |
| 32 | `docker/README.md:43`; `AGENTS.md` Section 10.4; `paper/main.tex:635`; `README.md:138` | 1.10 GB unpacked; fix the cross-reference for "no sv2v". | XB-004, XB-025, XB-035 |
| 33 | `docs/PATENT_SEARCH.md:93-94`, `:1043`, `:1136-1137`, `:3-4`; `docs/NOVELTY_SEARCH.md:151-152`, `:516`; `docs/AUDIT_NOVELTY_SEARCH.md:410` | Corrections of XD-004, XD-018, XD-023, XD-052, XD-061 to XD-063. | Part XD |

Open after this review: an independent audit of every revision-2 document; the comparison of
the stored public texts with the live issue; `docs/RESULTS_E07.md`.
