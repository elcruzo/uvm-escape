# Evidence index: concepts, files, commits, commands, timeline

Date: 2026-11-24. Prepared by: agent (subagent of the lead). Repository state: commit `b57fa12`
(2026-11-24 07:38:09 -0500) plus the uncommitted working tree as read between 07:15 and 07:45 -0500.
The repository changed while this index was prepared (four commits and several working-tree
writes by other agents). Not audited.

**This document is not legal advice. It is an index of files, commits and commands. It contains
no opinion on patentability, validity, infringement or inventorship.**

## Contents

1. Conventions
2. Concept-to-evidence table
3. Commands that reproduce each key result
4. Timeline: experiments
5. Timeline: audits
6. Timeline: public acts
7. Timeline: uncommitted work
8. Timeline: complete commit history
9. Items not verified

## 1. Conventions

1. The concept numbers are those of `docs/patent/INVENTION_DISCLOSURE.md`, Section 5.
2. A commit is cited by its abbreviated hash and its author date in the zone of the workstation
   (-0500, US Eastern standard time). Section 8 gives every commit in both zones.
3. "First commit" of a file is the output of
   `git log --diff-filter=A --date=iso --format='%ad %h' -- <path> | tail -1`, run on 2026-11-24.
4. A commit date is the time of the commit by the lead. It is an upper bound on the time at
   which the file was written. It is not a conception date.
5. Hashes are abbreviated as `git log` prints them (7 characters). The full hash is obtained
   with `git rev-parse <hash>`.
6. The commands of Section 3 are copied from the cited documents, which label them verified on
   the dates given there. They were not re-run for this index, except the `git`, `stat`, `ls`
   and `gh` commands of Sections 6 to 8.
7. Paths under `build/` and `third_party/` are generated and not versioned (`AGENTS.md`,
   Section 4). Evidence that exists only there is marked.

## 2. Concept-to-evidence table

### 2.1 Concept 1: real-design-in-the-loop search for false failures

| Kind | Path | First commit (-0500) |
|---|---|---|
| Source | `harness/formal/conf_rtl.sv` | `a6036dc`, 2026-11-23 19:23:52 |
| Source | `harness/formal/run_conf.sh` (runner; abort on undriven or implicit wire) | `62bb678`, 2026-11-23 19:12:30 |
| Source | `rtl_harness/check_sv2v.py` (translation check) | `a6036dc`, 2026-11-23 19:23:52 |
| Source | `harness/formal/validate_rtl_witness.py` (four checks) | `29bcbf6`, 2026-11-23 19:28:29 |
| Source | `harness/formal_pattgen/pg_conf_rtl.sv`, `run_pg.py`, `validate_pg.py` | `c1ddf2c`, 2026-11-23 23:16:01 |
| Source | `harness/formal_spi_host/sp_conf_rtl.sv`, `run_sp.py` | `d41e9e3`, 2026-11-24 06:01:54 (work in progress; `run_sp.py` modified since) |
| Experiment scripts | `experiments/e04_closure.py`, `e04_scout.py`, `e04_c2_trigger.py`, `e04_c2_directed.py`, `e04_fix_eval.py`, `e04_s1_perf.py`, `e04_lead_law.py` | `c70016c` (22:35:59) and `7aefab9` (2026-11-24 00:06:12) |
| Experiment scripts | `experiments/e06_pattgen.py`; `experiments/e07_spi_host.py`, `e07_stages.py` | `c1ddf2c`; `d41e9e3` |
| Results documents | `docs/RESULTS_E03.md` | `29bcbf6`, 2026-11-23 19:28:29; extended `6e230b3`, 19:33:28 |
| Results documents | `docs/RESULTS_E04.md` (revision 2) | `c70016c`, 22:35:59; revision 2 `7aefab9`, 2026-11-24 00:06:12 |
| Results documents | `docs/RESULTS_E06.md`, Section 3.2 (revision 2) | `c1ddf2c`, 23:16:01; revision 2 `476a162`, 2026-11-24 00:11:54 |
| Results documents | `docs/RESULTS_E07.md`, Section 3.2 (draft; working copy differs from the commit) | `d41e9e3`, 2026-11-24 06:01:54 |
| Result files | `results/e03/rtl_m_witnesses.json`, `rtl_m_real_witnesses.json`, `rtl_m_trace0.txt`, `rtl_m_trace1.txt`, `rtl_m_real_trace0.txt` | with E03 |
| Result files | `results/e04/` (stage logs, witnesses, `fix_eval.json`, `c2_trigger_*.json`; `run1/RESULTS_E04_revision1.md.txt`) | with E04 |
| Result files | `results/e06/stages/`, `results/e06/witnesses/`, `results/e06/sv2v_check.json`, `calib_*.json` | with E06 |
| Result files | `results/e07/stages/`, `results/e07/witnesses/` (eight files modified, eight untracked on 2026-11-24) | with E07 |
| Audits | `docs/AUDIT_E04.md` | `d00e430`, 2026-11-23 23:07:32 |
| Audits | `docs/AUDIT_E06.md`, Section 5 | `072ab7a`, 2026-11-23 23:33:55 |
| Audits | None for E03 and E07 | - |

### 2.2 Concept 2: mutation-free escape search

| Kind | Path | First commit (-0500) |
|---|---|---|
| Source | `harness/formal/conf_top.sv` (queries `c_unsound`, `c_incomplete`) | `62bb678`, 2026-11-23 19:12:30 |
| Source | `harness/formal/conf_top2.sv` | `a6036dc`, 2026-11-23 19:23:52; extended for E05 in `3bb4ca7` |
| Source | `harness/formal/run_unsound.sh`, `validate_escape_witness.py` | `3bb4ca7`, 2026-11-23 21:33:19 |
| Source | `harness/formal_pattgen/pg_conf_free.sv`, `make_mutants.py`, `second_pattern.py` | `c1ddf2c`, 2026-11-23 23:16:01 (`second_pattern.py`: `476a162`) |
| Source | `harness/formal_spi_host/sp_conf_free.sv`; `harness/formal_csrng/cs_conf_free.sv`, `run_cs.py`, `validate_cs.py` | `d41e9e3`, 2026-11-24 06:01:54 |
| Source | RTL mutants: `rtl_harness/mutants/` (19 directories, PWM), `rtl_harness/pattgen/mutants/e06_*` (24), `rtl_harness/spi_host/mutants/e07_*`, `rtl_harness/csrng/mutants/e08_*` | `3bb4ca7`; `c1ddf2c`; `0a87e6c` and later |
| Experiment scripts | `experiments/e05_eg_baseline.py`, `e05_escapes.py`, `e05_mutants.py`, `e05_eg_clockratio.py` | `3bb4ca7`; `6c501b2` |
| Experiment scripts | `experiments/e06_pattgen.py`; `experiments/e07_spi_host.py`; `experiments/e08_csrng.py` | `c1ddf2c`; `d41e9e3` |
| Results documents | `docs/RESULTS_E05.md` (revision 2) | `3bb4ca7`, 21:33:19; revision 2 `6c501b2`, 21:57:20 |
| Results documents | `docs/RESULTS_E06.md`, Sections 3.3 and 3.4 | `c1ddf2c`; `476a162` |
| Results documents | `docs/RESULTS_E07.md`, Sections 3.3 and 3.4 (draft) | `d41e9e3` |
| Results documents | `docs/RESULTS_E08.md` (revision 2) | `d41e9e3`, 06:01:54; report `d1dc4a0`, 06:59:29; revision 2 `b57fa12`, 07:38:09 |
| Result files | `results/e05/` (witnesses, `controls.json`, `eg_baseline_*.json`, `eg_clockratio.json`, `mutants.json`) | with E05 |
| Result files | `results/e06/stages/`, `witnesses/`, `mutants/`, `mutants.json`, `second/` | with E06 |
| Result files | `results/e07/classes/`, `classes_*.json`, `mutants_*.json`, `races.json` (untracked) | with E07 |
| Result files | `results/e08/` (`calib_*.json`, `perturb_*.json`, `stages/`, `witnesses/`, `mutants.json`, `arb.json`, `tables.md`) | with E08 |
| Audits | `docs/AUDIT_E05.md` | `b7e3111`, 2026-11-23 21:48:14 |
| Audits | `docs/AUDIT_E06.md` | `072ab7a`, 2026-11-23 23:33:55 |
| Audits | `docs/AUDIT_E08.md` | `147fc46`, 2026-11-24 07:32:11 |
| Audits | None for E07 | - |

### 2.3 Concept 3: two-layer oracle with admissible readings

| Kind | Path | First commit (-0500) |
|---|---|---|
| Source | `spec/requirements.md`, `spec/ambiguities.md`, `spec/pwm_spec_oracle.sv`, `spec/pwm_spec_model.py`, `spec/test_oracle_equiv.py` | `1cc546d`, 2026-11-23 18:50:41 |
| Source | `spec/silent_defaults.md` (two layers), `spec/INDEPENDENCE_LOG.md` | `62bb678`, 2026-11-23 19:12:30 |
| Source | `spec_pattgen/` (`requirements.md`, `ambiguities.md`, `silent_defaults.md`, `pattgen_spec_oracle.sv`, `pattgen_spec_model.py`, `SELFCHECK.md`, `INDEPENDENCE_LOG.md`) | `0907876`, 20:04:30; revision 2 `15b8e2c`, 20:41:29 |
| Source | `spec_spi_host/` | `b5c917d`, 2026-11-24 00:56:06; revision 2 `825faac`, 01:28:04 |
| Source | `spec_csrng/` | `43ad49c`, 2026-11-24 01:06:04; revision 2 `6c36c4f`, 01:36:25 |
| Shared contracts | `harness/INTERFACE.md`; `harness/pattgen/INTERFACE.md` | `40be019`, 18:27:56; `a713f93`, 19:39:19 |
| Experiment scripts | `experiments/e01_rtl_vs_oracle.py`, `e01b_triage_enable.py` | `1cc546d` |
| Results documents | `docs/RESULTS_E01.md` (calibration; Section 5 states the every-reading rule) | `1cc546d`, 18:50:41 |
| Result files | `results/e01_master_v1.json`, `e01_master_v2.json`, `e01b_master_v1_unexplained.json`, `e01b_master_v2_unexplained.json` | with E01 |
| Audits | `spec/AUDIT_01.md` | `1cc546d`, 18:50:41 |
| Audits | `spec_pattgen/AUDIT_01.md` | `15b8e2c`, 20:41:29 |
| Audits | `spec_spi_host/AUDIT_01.md`; `spec_csrng/AUDIT_01.md` | `25ec7b6`, 2026-11-24 01:05:41; `122a6b5`, 01:14:58 |
| Audits | None of any revision 2 | - |

### 2.4 Concept 4: differential-replay validation; replay gate

| Kind | Path | First commit (-0500) |
|---|---|---|
| Rule | `AGENTS.md`, Section 3.1, rule 1 ("No result without replay"); Section 3.5, L3 | `1cc546d`, 2026-11-23 18:50:41 |
| Source | `harness/replay/replay.py`, `common/replay_tb.sv`, stubs, generated RAL | `1cc546d`, 18:50:41 |
| Source | `harness/replay/validate.py`, `validation/` | `62bb678`, 19:12:30 |
| Source | `checker_models/pwm_checker_master.sv`, `pwm_checker_eg.sv`, `pwm_checker_model.py`, `FIDELITY.md`, `xcheck/` | `1cc546d`, 18:50:41 |
| Source | `checker_models/pattgen/` (ports, `FIDELITY.md`, `xcheck/xcheck.py`) | `3e5cf2c`, 20:02:47 |
| Source | `checker_models/pattgen/xcheck/replay_diff.py` (port against the original classes) | `39f946a`, 21:16:36 |
| Source | `harness/replay_pattgen/` (`README.md`, `replay.py`, `batch.py`, `validate.py`, `SAMPLING.md`, `patches/`) | `f4e916a`, 20:35:36; corrections `10e0894`, 21:11:05 |
| Source | `harness/replay_spi_host/`, `checker_models/spi_host/` | `593fd91`, 2026-11-24 01:37:04; `b2090aa`, 02:48:01 |
| Source | `harness/replay_csrng/`, `checker_models/csrng/` | `2446d6f`, 2026-11-24 01:56:41; `5e1aa79`, 03:09:31 |
| Experiment scripts | `experiments/e02_late_enable.py` (990 replay runs) | `62bb678`, 19:12:30 |
| Results documents | `docs/RESULTS_E02.md` | `62bb678`; rewritten to the audit `29bcbf6` |
| Result files | `results/e02_late_enable.json`, `results/e02_traces/`; `harness/replay/validation/RESULTS.txt`, `startup_fidelity_compare.json` | with E02; `e9fdc18` |
| Evidence not versioned | `build/pattgen_replay_diff/both.log`, `both.json` (raw PATTGEN differential) | - |
| Audits | `harness/replay/AUDIT_01.md` | `a6036dc`, 19:23:52 |
| Audits | `checker_models/AUDIT_01.md` | `62bb678`, 19:12:30 |
| Audits | `checker_models/pattgen/AUDIT_01.md`, `harness/replay_pattgen/AUDIT_01.md` | `550c2d4`, 20:53:30 |
| Audits | `checker_models/spi_host/AUDIT_01.md`, `harness/replay_spi_host/AUDIT_01.md` | `2e32138`, 2026-11-24 03:11:43 |
| Audits | `checker_models/csrng/AUDIT_01.md`, `harness/replay_csrng/AUDIT_01.md` | `8cd1698`, 2026-11-24 03:50:08 |

### 2.5 Concept 5: per-requirement soundness matrix (provisional; uncommitted)

| Kind | Path | Date |
|---|---|---|
| Design | `docs/DESIGN_SOUNDNESS_MATRIX.md` | not committed; file time 2026-11-24 07:15:21 -0500 |
| Source | `harness/formal_matrix/pg_matrix.sv.in`, `gen_pg_matrix.py`, `pg_matrix.sv`, `run_mx.py`, `validate_mx.py`, `make_controls.py` | not committed; file times 06:17:26 to 06:44:48 |
| Source | `harness/formal_matrix/pwm_matrix.sv.in`, `gen_pwm_matrix.py`, `pwm_matrix.sv`, `run_pwm.py`, `validate_pwm_mx.py` | not committed; 06:46:47 to 06:47:28 |
| Experiment scripts | `experiments/e09_matrix.py`, `e09_known.py`, `e09_pwm.py` | not committed; 06:37:14 to 06:49:29 |
| Result files | `results/e09/provenance.json` (SHA-256 of inputs; tools), `stages/mx_e_full.json`, `stages/mx_m_full.json`, `matrix.json`, `tables.md`, `witnesses/` (192 files) | not committed; 06:44 to 07:18:25 |
| Results document | `docs/RESULTS_E09.md` | Does not exist. |
| Audit | None | - |
| Committed predecessors | Vacuity and planted-defect controls: `docs/RESULTS_E04.md`, Section 7 (`c70016c`); 56-cell partition: `harness/formal_pattgen/pg_conf_free.sv`, `docs/RESULTS_E06.md`, Section 3.3.1 (`c1ddf2c`); the audit findings the design answers: `docs/AUDIT_E05.md`, Section 3.2, `docs/AUDIT_E06.md`, Sections 3.2 and 3.3 | 2026-11-23 21:48:14 to 23:33:55 |

### 2.6 Concept 6: derivation or learning of a checker model (provisional; unaudited)

| Kind | Path | First commit (-0500) |
|---|---|---|
| Study | `docs/EXTRACTION_STUDY.md` (825 lines) | `47d58d8`, 2026-11-24 07:29:29 |
| Source | `tools/extract/dump_ast.py`, `astlib.py`, `sv2py.py`, `rt.py`, `derived_pattgen.py`, `diff_derived.py` (translation route) | `47d58d8` |
| Source | `tools/extract/learn_pattgen.py`, `compare_models.py` (learning route) | `47d58d8` |
| Source | `tools/extract/enumerate_pattgen.py`, `cover_test.py` (state enumeration, transition cover) | `47d58d8` |
| Source | `tools/extract/build_cov.py`, `cov_report.py`, `inventory.py` (coverage route, construct inventory) | `47d58d8` |
| Result files | `results/extraction/translate_master.json`, `translate_eg.json`, `diff_master_fidelity_set.json`, `diff_master_fresh_4711001.json`, `diff_eg_fidelity_set.json`, `coverage_master_*.json`, `inventory.json` | `47d58d8` |
| Result files | `results/extraction/learned_*.json` (six), `conf_learned_*.json` (four), `enumerated_len1_data1_fifo2.json`, `cover_enumerated_*.json` (two) | `47d58d8` |
| Evidence not versioned | `build/extract_ast/gen_master.py` (the derived model itself), `build/extract_ast/master.tree.json`, `build/extract_venv/` (learner library) | - |
| Earlier file times, read before the commit | `tools/extract/dump_ast.py` 06:14:36; `docs/EXTRACTION_STUDY.md` 06:58:00 (an incomplete state) | `stat`, 2026-11-24 07:20 |
| Audit | None | - |

### 2.7 Concept 7: execution-based detection of dead or vacuous checks

| Kind | Path | First commit (-0500) |
|---|---|---|
| Source and record | `harness/replay_spi_host/SETTLED.md` (execution questions, Q9), `harness/replay_spi_host/README.md`, Section 6.5 | `593fd91`, 2026-11-24 01:37:04; corrections `0a87e6c`, 04:26:21 |
| Record | `harness/spi_host/INTERFACE_CHECKER.md`, last section (bench time unit `1ns/1ps`) | `a6ab1f3`, 2026-11-24 03:11:55 |
| Source | `checker_models/spi_host/` (port parameter `INTENDED` for the control) | `b2090aa`, 02:48:01; `c24acc9`, 05:11:45 |
| Experiment scripts | `experiments/e07_spi_host.py controls` | `d41e9e3`, 06:01:54 |
| Results documents | `docs/RESULTS_E07.md`, Section 3.5 (D1 to D5; draft) | `d41e9e3`, 06:01:54 |
| Results documents | `docs/RESULTS_E05.md`, Section 5, items 2 and 4 (nothing compared) | `3bb4ca7`, 2026-11-23 21:33:19 |
| Results documents | `docs/RESULTS_E06.md` (dead pre-divider check, `chk_prediv`) | `c1ddf2c`, 2026-11-23 23:16:01 |
| Result files | `results/e07/controls.json`; `results/e07/stages/b1i_m.json` (intended-form control stage; modified in the working tree) | `d41e9e3` |
| Audits | `harness/replay_spi_host/AUDIT_01.md`, Section 6 (instrumented quotient); `checker_models/spi_host/AUDIT_01.md` | `2e32138`, 2026-11-24 03:11:43 |
| Audits | `docs/AUDIT_E05.md`, Section 7, items 2 and 4; `docs/AUDIT_E06.md`, Section 8, item 2 | `b7e3111`; `072ab7a` |
| Audits | None for E07 | - |

### 2.8 Concept 8: tool-graded agent benchmark

| Kind | Path | First commit (-0500) |
|---|---|---|
| Design | `bench/DESIGN.md` (rule G0 in Section 7.1; sandbox in Section 7.2) | `ad7c690`, 2026-11-23 19:59:01; revised `550bd06`, 23:03:19 |
| Source | `bench/graders/grade.py` | `ad7c690`, 19:59:01 |
| Source | `bench/graders/sandbox.py` | `550bd06`, 23:03:19 |
| Tasks | `bench/tasks/pwm-eg-escape-l1.md`, `pwm-eg-escape-l3.md`, `pwm-master-false-alarm-l2.md`, `pwm-master-false-alarm-l2r.md`, `pwm-master-repair-l4.md`, `pwm-master-bound-l5.md` | `ad7c690` |
| Validation | `bench/VALIDATION.md`, `bench/validation/` (`sandbox_tests.py`, `outputs/SELF_AUDIT.json`, `ROBUSTNESS.json`, `SANDBOX_TESTS.json`) | `ad7c690`; `550bd06` |
| Status | `bench/STATUS.md`, `bench/ROADMAP.md`, `bench/NAMING.md` | `550bd06` |
| Audit | `bench/AUDIT_01.md` (verdict: not fit) | `3e9a8dc`, 2026-11-23 20:13:43 |
| Audit | None of the revision | - |
| Results | None. No agent has been run. | - |

### 2.9 Concept 9: author and independent-auditor protocol with reading rules

| Kind | Path | First commit (-0500) |
|---|---|---|
| Rules | `AGENTS.md`, Sections 3.3 (access lists), 3.4 (review), 3.5 (lessons L1 to L7), 7 (ownership) | `1cc546d`, 2026-11-23 18:50:41 |
| Rules | `CLAUDE.md` (subagent briefs: access list, artifact not conclusion) | `1cc546d` |
| Records | `spec/INDEPENDENCE_LOG.md`; `spec_pattgen/INDEPENDENCE_LOG.md` | `62bb678`, 19:12:30; `0907876`, 20:04:30 |
| Records | `docs/SELF_REVIEW_01.md` | `e769300`, 18:34:28 |
| Records | `MEMORY.md` (decisions with reasons) | `1cc546d` |
| Records | `docs/REPORT_TEMPLATE.md` | `1cc546d` |
| Audit files (20) | Listed in Section 5 | 2026-11-23 18:50:41 to 2026-11-24 07:32:11 |
| Description in the paper draft | `paper/main.tex`, subsection "Audits, and what ``independent'' means here"; subsection "Recurring overstatements found by audit" | `ad7c690`; `d6817b4` |

### 2.10 Search and disclosure records (all concepts)

| Kind | Path | First commit (-0500) |
|---|---|---|
| Patent-literature search | `docs/PATENT_SEARCH.md` (revision 2) | `be716b4`, 2026-11-24 06:37:38; revision 2 `652cd0f`, 06:55:36 |
| Its audit | `docs/AUDIT_PATENT_SEARCH.md` | `c875bef`, 06:51:36 |
| Novelty search | `docs/NOVELTY_SEARCH.md` (revision 2) | `68c03fd`, 06:39:54; revision 2 `cfc6d83`, 07:02:08 |
| Its audit | `docs/AUDIT_NOVELTY_SEARCH.md` | `f6c4e59`, 06:56:17 |
| Verified record of arXiv:2611.26588 | `docs/PRIOR_ART_VERIFIED.md` (file name of the repository) | `62bb678`, 2026-11-23 19:12:30 |
| Landscape record, 66 entries | `docs/LANDSCAPE.md` | `8cb7891`, 19:41:23 |
| Filed texts | `upstream/ISSUE_FILED.md`, `upstream/FILED.md` | `80aa964`, 22:24:02 |
| Filed texts | `upstream/COMMENT_01_FILED.md` | `c334d16`, 23:43:10 |
| Published reproducer, local copy | `upstream/repro/` (`README.md`, `repro.py`, `harness/`, `traces/`, `sample_output/`) | `9a26ebf`, 19:50:56; flat layout `80aa964` |
| Draft and checklist | `upstream/ISSUE_DRAFT.md`, `upstream/CHECKLIST.md`, `upstream/fix_eval/` | `9a26ebf`, 19:50:56 |
| Paper draft | `paper/main.tex`, `paper/main.pdf`, `paper/README.md`, `paper/AUDIT_01.md` | `ad7c690`; `3e9a8dc`; `d6817b4` |

## 3. Commands that reproduce each key result

All commands are run from the repository root on the reference workstation (`AGENTS.md`,
Section 4). Formal jobs use a unique job name (`AGENTS.md`, Section 5, fact 5).

| Result | Command | Source of the command |
|---|---|---|
| E01, calibration of the PWM oracle | `python3 experiments/e01_rtl_vs_oracle.py --variant master --order v2 --n 400 --seed 1 --out results/e01_master_v2.json`; `python3 experiments/e01b_triage_enable.py --order v2` | `docs/RESULTS_E01.md`, Section 2. The script rewrites a stored result file. |
| E02, late-enable false alarm, 990 replay runs | `python3 experiments/e02_late_enable.py` | `docs/RESULTS_E02.md`, Section 2.3. Rewrites `results/e02_late_enable.json`; run only to regenerate E02 (`AGENTS.md`, Section 5, fact 7). |
| E03, translation check | `python3 rtl_harness/check_sv2v.py --n 200` | `docs/RESULTS_E03.md`, Section 2 |
| E03, formal search (Concept 1) | `TOP=conf_rtl PARAMS="MAX_DC_RESN=0" harness/formal/run_conf.sh rtl_m 40 live CHECKER_MASTER PLAIN_ONLY` | same |
| E03, witness validation (Concept 4 gate) | `python3 harness/formal/validate_rtl_witness.py build/formal/rtl_m master` | same |
| E03, realistic scoreboard lead | `TOP=conf_rtl PARAMS="MAX_DC_RESN=0 MIN_SKEW=3 MAX_SKEW=4" harness/formal/run_conf.sh rtl_m_real 44 live CHECKER_MASTER PLAIN_ONLY` | `docs/RESULTS_E03.md`, Section 3.1 |
| Replay of one trace on the real PWM classes | `python3 harness/replay/replay.py <trace> --version master\|eg [--pwm-en-at N] [--cfg-at N] [--items]` | `AGENTS.md`, Section 5 |
| E04, all formal jobs | `python3 experiments/e04_closure.py --force` | `docs/RESULTS_E04.md`, Section 8 |
| E04, trigger rule, directed cases, fix evaluation | `python3 experiments/e04_c2_trigger.py ... --replay`; `python3 experiments/e04_c2_directed.py`; `python3 experiments/e04_fix_eval.py`; `python3 experiments/e04_s1_perf.py` | same (the arguments of the first command are elided in the source) |
| E05, earlgrey oracle calibration | `.venv/bin/python experiments/e05_eg_baseline.py --variant eg --order v1 --n 300 --seed 11 --out results/e05/eg_baseline_v1_doc.json` | `docs/RESULTS_E05.md`, line 64 |
| E05, escape chains, controls, mutants, tables (Concept 2) | `.venv/bin/python experiments/e05_escapes.py --jobs 3 --timeout 900`; `... e05_escapes.py --controls`; `.venv/bin/python experiments/e05_mutants.py --n 200 --seed 5`; `.venv/bin/python experiments/e05_eg_clockratio.py --n 20`; `... e05_escapes.py --tables` | `docs/RESULTS_E05.md`, lines 239 to 243 |
| E06, calibration | `.venv/bin/python experiments/e06_pattgen.py calib --n 300 --seed 6` | `docs/RESULTS_E06.md`, Section 3.1 |
| E06, one formal stage | `.venv/bin/python experiments/e06_pattgen.py formal --only b4_m --force` | `docs/RESULTS_E06.md`, Section 3.2.1 |
| E06, mutant campaign | `.venv/bin/python experiments/e06_pattgen.py mutants --n 200 --seed 6` | `docs/RESULTS_E06.md`, Section 3.4.1 |
| PATTGEN port, SV against Python | `python3 checker_models/pattgen/xcheck/xcheck.py --n 3000 --seed 20261123 --sim verilator` | `checker_models/pattgen/FIDELITY.md`, Section 10.1 |
| PATTGEN port against the original classes (Concept 4) | `.venv/bin/python checker_models/pattgen/xcheck/replay_diff.py --jobs 2` | same, Section 10.2 |
| PATTGEN replay engine, validation | `.venv/bin/python harness/replay_pattgen/validate.py master` and `... validate.py eg` | `harness/replay_pattgen/README.md`, Section 8 |
| E07, calibration; one stage; directed classes; dead-check controls (Concept 7) | `.venv/bin/python experiments/e07_spi_host.py calib --n 300 --seed 7`; `... formal --only b1_m --force`; `... classes --n 150 --seed 7`; `... controls` | `docs/RESULTS_E07.md`, Sections 3.1, 3.2.2, 3.3.1, 3.5 (draft) |
| E08, calibration; perturbation; mutants | `.venv/bin/python experiments/e08_csrng.py calib --n 400 --seed 8 --noog 60`; `... perturb --n 120 --seed 8`; `... mutants --n 100 --seed 8` | `docs/RESULTS_E08.md`, Sections 3.1, 3.3.2, 3.5 |
| E09, matrix (Concept 5; provisional) | `e09_matrix.py run [--only PREFIX ...] [--force] [--jobs 2] [--solver yices]`; `e09_matrix.py report` | header of `experiments/e09_matrix.py`. Not verified by any results document. |
| Extraction spike (Concept 6; provisional) | `.venv/bin/python tools/extract/dump_ast.py master`; `.venv/bin/python tools/extract/sv2py.py master`; `.venv/bin/python tools/extract/diff_derived.py --cov --tag fidelity_set`; `... diff_derived.py --seed 4711001 --n-cfg 200 --cov --tag fresh_4711001` | `docs/EXTRACTION_STUDY.md`, Sections 5.2.1 and 5.2.5 |
| Benchmark grader (Concept 8) | `python3 bench/graders/grade.py <task-id> <submission-dir>` | `bench/DESIGN.md`, Section 6.1 |
| Published reproducer (public gist; local copy) | `python3 repro.py`; `python3 repro.py --with-suggested-fix`; `python3 repro.py --skip-rtl` (in `upstream/repro/`) | `upstream/repro/README.md`, lines 24 to 28 |
| Paper build and quotation check | `cd paper && tectonic main.tex && python3 check_quotes.py` | `paper/README.md`, Section 2 |
| Repository visibility | `GH_TOKEN=$(command gh auth token --hostname github.com --user elcruzo) command gh repo view elcruzo/uvm-escape --json visibility,createdAt,pushedAt` | run 2026-11-24T12:21Z: PRIVATE; 2026-11-23T21:15:08Z; 2026-11-24T12:02:10Z. Run again 12:42Z: PRIVATE; `pushedAt` 2026-11-24T12:38:13Z |

## 4. Timeline: experiments

| Id | Subject | First commit of the results document (-0500) | Revision after audit | State on 2026-11-24 |
|---|---|---|---|---|
| E01 | PWM master RTL against the documentation oracle | `1cc546d`, 2026-11-23 18:50:41 | - | Recorded; no experiment audit; measured before oracle revision 2 |
| E02 | PWM master scoreboard, late-enable false alarm (directed, 990 replays) | `62bb678`, 2026-11-23 19:12:30 | `29bcbf6`, 19:28:29 (rewritten to `harness/replay/AUDIT_01.md`) | Confirmed with qualification |
| E03 | Formal search with the real RTL in the loop finds the E02 class | `29bcbf6`, 2026-11-23 19:28:29; `6e230b3`, 19:33:28 | - | Recorded; no experiment audit |
| E05 | Escape classes of both PWM scoreboards | `3bb4ca7`, 2026-11-23 21:33:19 | `6c501b2`, 21:57:20 | Audited; revision 2 |
| E04 | False-alarm classes of the PWM master scoreboard; bounded statements | `c70016c`, 2026-11-23 22:35:59 | `7aefab9`, 2026-11-24 00:06:12 | Audited; revision 2 |
| E06 | PATTGEN, both directions, both versions | `c1ddf2c`, 2026-11-23 23:16:01 | `476a162`, 2026-11-24 00:11:54 | Audited; revision 2 (Section 3.4.2 and one mutant not audited) |
| E07 | SPI Host, both directions | `d41e9e3`, 2026-11-24 06:01:54 (work in progress) | - | Draft; not audited; working copy differs from the commit |
| E08 | CSRNG control conformance | `d41e9e3`, 06:01:54 (files); `d1dc4a0`, 06:59:29 (report) | `b57fa12`, 2026-11-24 07:38:09 | Audited (`147fc46`, 07:32:11); revision 2 |
| E09 | Soundness matrix, PATTGEN | not committed | - | In progress; no results document |
| - | Extraction study (no experiment number) | `47d58d8`, 2026-11-24 07:29:29 | - | Not audited |

## 5. Timeline: audits

| Audit file | Subject | Commit | Author date (-0500) | Verdict as stated in the commit message or file |
|---|---|---|---|---|
| `docs/SELF_REVIEW_01.md` | First session (self-review) | `e769300` | 2026-11-23 18:34:28 | Corrections listed |
| `spec/AUDIT_01.md` | PWM oracle, revision 1 | `1cc546d` | 2026-11-23 18:50:41 | Fit with listed corrections (`README.md`, Section 4.1) |
| `checker_models/AUDIT_01.md` | PWM checker ports | `62bb678` | 2026-11-23 19:12:30 | Fit with listed corrections (`README.md`, Section 4.1) |
| `harness/replay/AUDIT_01.md` | PWM replay engine and E02 | `a6036dc` | 2026-11-23 19:23:52 | Confirmed with qualification (E02) |
| `bench/AUDIT_01.md` | Benchmark graders | `3e9a8dc` | 2026-11-23 20:13:43 | Not fit (two critical exploits) |
| `paper/AUDIT_01.md` | Paper, first draft | `3e9a8dc` | 2026-11-23 20:13:43 | Fit with listed corrections |
| `spec_pattgen/AUDIT_01.md` | PATTGEN oracle, revision 1 | `15b8e2c` | 2026-11-23 20:41:29 | Corrections applied in revision 2 |
| `checker_models/pattgen/AUDIT_01.md` | PATTGEN checker ports | `550c2d4` | 2026-11-23 20:53:30 | Fit with listed corrections |
| `harness/replay_pattgen/AUDIT_01.md` | PATTGEN replay engine | `550c2d4` | 2026-11-23 20:53:30 | Fit with listed corrections |
| `docs/AUDIT_E05.md` | E05 | `b7e3111` | 2026-11-23 21:48:14 | Earlgrey 5 confirmed, 4 qualified; master 1 confirmed, 5 qualified, 1 refuted |
| `docs/AUDIT_E04.md` | E04 | `d00e430` | 2026-11-23 23:07:32 | Classes confirmed (four with qualification); "closure" refuted as worded |
| `docs/AUDIT_E06.md` | E06 | `072ab7a` | 2026-11-23 23:33:55 | 2 confirmed, 7 qualified, 1 refuted |
| `spec_spi_host/AUDIT_01.md` | SPI Host oracle, revision 1 | `25ec7b6` | 2026-11-24 01:05:41 | Fit with listed corrections |
| `spec_csrng/AUDIT_01.md` | CSRNG oracle, revision 1 | `122a6b5` | 2026-11-24 01:14:58 | Fit with listed corrections |
| `checker_models/spi_host/AUDIT_01.md`, `harness/replay_spi_host/AUDIT_01.md` | SPI Host ports and replay engine | `2e32138` | 2026-11-24 03:11:43 | Both fit with listed corrections |
| `checker_models/csrng/AUDIT_01.md`, `harness/replay_csrng/AUDIT_01.md` | CSRNG ports and replay engine | `8cd1698` | 2026-11-24 03:50:08 | Both fit with listed corrections |
| `docs/AUDIT_PATENT_SEARCH.md` | Patent search record | `c875bef` | 2026-11-24 06:51:36 | Accurate with listed corrections |
| `docs/AUDIT_NOVELTY_SEARCH.md` | Novelty search record | `f6c4e59` | 2026-11-24 06:56:17 | Accurate with listed corrections |
| `docs/AUDIT_E08.md` | E08 | `147fc46` | 2026-11-24 07:32:11 | 8 confirmed, 9 qualified, 4 refuted; "bench-silent" not established |

Not audited on 2026-11-24: E01, E03, E07, E09; every oracle revision 2; the benchmark revision;
the second paper draft; the extraction study; the soundness-matrix design;
`docs/PRODUCT_OPTIONS.md`; the five documents under `docs/patent/`.

## 6. Timeline: public acts

Full record with verbatim extracts: `docs/patent/DISCLOSURE_TIMELINE.md`.

| # | Act | UTC | US Eastern (-0500) | Recorded in the repository by |
|---|---|---|---|---|
| 1 | Public gist `157f6af56a69a8cf09173caa1521e1f0` created (18 files) | 2026-11-24T03:23:33Z | 2026-11-23 22:23:33 | `80aa964`, 2026-11-23 22:24:02 |
| 2 | Issue `lowRISC/opentitan#32615` created | 2026-11-24T03:23:51Z | 2026-11-23 22:23:51 | `80aa964` |
| 3 | Comment `7122264256` on that issue | 2026-11-24T04:42:27Z | 2026-11-23 23:42:27 | `c334d16`, 2026-11-23 23:43:10 |

| 4 | Company site `https://tapeoutlabs.com`: FAQ sentences on vacuous passes and implicit nets; evaluation "Vacuous" listed as "Coming soon" | Served on 2026-11-24T12:33Z; first serving date not established | Text in the company-site repository since its commit `16f75b9`, 2026-09-28 22:48:22 -0400 | Not recorded in this repository before this package |

Not public acts, recorded for the sequence: repository `elcruzo/uvm-escape` created as a private
repository 2026-11-23T21:15:08Z (16:15:08 -0500); last push 2026-11-24T12:38:13Z (07:38:13
-0500; read at 12:42Z). Third-party publication: arXiv:2611.26588v1, 2026-11-19T18:45:54Z
(`docs/PRIOR_ART_VERIFIED.md`, row C2).

## 7. Timeline: uncommitted work

Source: `git status --short` and `stat -f '%Sm'` on 2026-11-24, 07:15 to 07:45 -0500. The
extraction files listed as untracked at 07:20 were committed in `47d58d8` at 07:29:29. File times are those of the reference workstation and are weaker evidence than commits.

| Path | State | Earliest and latest file time read (-0500, 2026-11-24) |
|---|---|---|
| `docs/DESIGN_SOUNDNESS_MATRIX.md` | untracked | 07:15:21 |
| `harness/formal_matrix/` | untracked | 06:17:26 to 06:47:28 |
| `experiments/e09_known.py`, `e09_matrix.py`, `e09_pwm.py` | untracked | 06:37:14 to 06:49:29 |
| `results/e09/` | untracked | 06:44 to 07:18:25 |
| `tools/scale/` (`campaign.py`, `gen_src.py`, `gen_yosys.py`, `label.py`, `scale_lib.py`, `tb/`) | untracked | 07:22 to 07:33 |
| `bench/gen/`, `bench/graders/common.py`, `families.py`, `ip_pattgen.py`, `ip_pwm.py`, `predicate.py`, `sandbox_rtl.py`; `tools/scrub_paths.py`; `docs/FACT_CHECK_LEDGER.md`; `experiments/e09_summary.py` | untracked | not read |
| `docs/RESULTS_E07.md`, `experiments/e07_stages.py`, `experiments/e08_csrng.py`, `harness/formal_csrng/make_mutants.py`, `harness/formal_spi_host/run_sp.py`, files under `results/e04/`, `results/e06/stages/`, `results/e07/` | modified | not read |
| `harness/formal_spi_host/TWO_INSTANCES_NOTE.txt`, `results/e07/races.json`, `results/e07/sweep.json`, four stage files and one witness under `results/e07/` | untracked | not read |
| `docs/patent/` (this folder) | untracked | 2026-11-24 |

## 8. Timeline: complete commit history

Source: `git log --reverse --date=iso` and the same with `TZ=UTC`, run 2026-11-24. 72 commits.
First commit: `751fe1b`. Last commit: `b57fa12`. Author and committer of every commit: `elcruzo`.
The table is generated from the command output by a script and was not typed by hand.

| # | Hash | Author date, US Eastern (-0500) | Author date, UTC | Subject |
|---|---|---|---|---|
| 1 | `751fe1b` | 2026-11-23 18:20:46 | 2026-11-23T23:20:46Z | first commit |
| 2 | `ad5e316` | 2026-11-23 18:22:22 | 2026-11-23T23:22:22Z | Ignore third_party checkouts |
| 3 | `40be019` | 2026-11-23 18:27:56 | 2026-11-23T23:27:56Z | Pin OpenTitan PWM artifacts (master + earlgrey_1.0.0), research plan, RTL trace harness |
| 4 | `e769300` | 2026-11-23 18:34:28 | 2026-11-23T23:34:28Z | Self-review 01: correct provenance (branch not tag), flag scenario/write-order flaw, define sampling convention, add licence |
| 5 | `4d82262` | 2026-11-23 18:35:38 | 2026-11-23T23:35:38Z | RTL harness v2: channel registers/PWM_EN written at a chosen cycle (regression write order) |
| 6 | `0226d54` | 2026-11-23 18:42:21 | 2026-11-23T23:42:21Z | Self-review 01: restate in the project writing standard |
| 7 | `1cc546d` | 2026-11-23 18:50:41 | 2026-11-23T23:50:41Z | Add spec oracle, checker ports, project documentation set; E01: real RTL vs oracle, all disagreements attributed to documented ambiguities |
| 8 | `6880dab` | 2026-11-23 18:51:29 | 2026-11-23T23:51:29Z | Rename repository to uvm-escape |
| 9 | `62bb678` | 2026-11-23 19:12:30 | 2026-11-24T00:12:30Z | E02: master scoreboard rejects correct RTL on late PWM_EN (replay-confirmed, under audit); oracle v2 with two verdict layers; checker ports v2; Docker toolchain; product-machine harness; prior-art record verified from the paper text |
| 10 | `1f32e9e` | 2026-11-23 19:21:29 | 2026-11-24T00:21:29Z | Citation: author Ayomide Caleb Adekoya |
| 11 | `a6036dc` | 2026-11-23 19:23:52 | 2026-11-24T00:23:52Z | Real-RTL-in-the-loop completeness query (conf_rtl), sv2v translation check, undriven-wire guard, scenario-v2 product machine; scripts adapted to the two-layer oracle |
| 12 | `29bcbf6` | 2026-11-23 19:28:29 | 2026-11-24T00:28:29Z | E03: formal search with the real RTL in the loop finds the late-enable false alarm unguided (four independent checks); E02 record rewritten to the audit's corrections |
| 13 | `6e230b3` | 2026-11-23 19:33:28 | 2026-11-24T00:33:28Z | Apache-2.0 licence and NOTICE; E03: late-enable false alarm confirmed at the realistic scoreboard lead |
| 14 | `a713f93` | 2026-11-23 19:39:19 | 2026-11-24T00:39:19Z | Pin PATTGEN artifacts (master + earlgrey_1.0.0 commit) and define the PATTGEN conformance interface |
| 15 | `8cb7891` | 2026-11-23 19:41:23 | 2026-11-24T00:41:23Z | Landscape record: 66 entries on agent benchmarks, checker-quality research and verification-agent companies |
| 16 | `9a26ebf` | 2026-11-23 19:50:56 | 2026-11-24T00:50:56Z | Upstream issue draft, self-contained reproducer and fix evaluation for the late-enable false alarm (not filed) |
| 17 | `ad7c690` | 2026-11-23 19:59:01 | 2026-11-24T00:59:01Z | Benchmark design with six validated tasks and a single grader entry point; arXiv-style paper draft (15 pages, marked gaps) |
| 18 | `3e5cf2c` | 2026-11-23 20:02:47 | 2026-11-24T01:02:47Z | PATTGEN checker ports (master and earlgrey commit), SV and Python, with cross-check; unaudited, not yet replayed on the real classes |
| 19 | `0907876` | 2026-11-23 20:04:30 | 2026-11-24T01:04:30Z | PATTGEN documentation-only oracle (two verdict layers, both documentation versions); unaudited |
| 20 | `3e9a8dc` | 2026-11-23 20:13:43 | 2026-11-24T01:13:43Z | Independent audits: benchmark graders NOT FIT (two critical exploits), paper fit with listed corrections |
| 21 | `abfa32b` | 2026-11-23 20:24:45 | 2026-11-24T01:24:45Z | Refresh top-level documents to the current state: results E01-E03, audits, ScoreboardBench name, lessons learned |
| 22 | `f4e916a` | 2026-11-23 20:35:36 | 2026-11-24T01:35:36Z | PATTGEN RTL harness and replay engine on the real UVM classes (one three-line monitor patch for Verilator, documented); sampling convention settled by execution |
| 23 | `15b8e2c` | 2026-11-23 20:41:29 | 2026-11-24T01:41:29Z | PATTGEN oracle revision 2: audit corrections applied (documentation silence moved to the silent layer; parallel latency hypotheses) |
| 24 | `550c2d4` | 2026-11-23 20:53:30 | 2026-11-24T01:53:30Z | Independent audits of the PATTGEN checker port and replay engine: both fit with listed corrections |
| 25 | `10e0894` | 2026-11-23 21:11:05 | 2026-11-24T02:11:05Z | PATTGEN replay engine: audit corrections (per-event write timing, faithful ignored count, batch runner) |
| 26 | `39f946a` | 2026-11-23 21:16:36 | 2026-11-24T02:16:36Z | PATTGEN checker ports: audit corrections D1/D2; replay differential against the real classes 540/540 per version |
| 27 | `3bb4ca7` | 2026-11-23 21:33:19 | 2026-11-24T02:33:19Z | E05: escape classes of the PWM scoreboards (earlgrey: nine; master: six families), replay-confirmed and realised as RTL mutants; unaudited |
| 28 | `b7e3111` | 2026-11-23 21:48:14 | 2026-11-24T02:48:14Z | Adversarial audit of E05: per-class verdicts (earlgrey 5 confirmed, 4 qualified; master 1 confirmed, 5 qualified, 1 refuted) |
| 29 | `6c501b2` | 2026-11-23 21:57:20 | 2026-11-24T02:57:20Z | E05 revision 2: audit corrections applied (SUBBEAT refuted, duplicates merged, no bounded guarantee for the escape direction, START restated with a new mutant) |
| 30 | `e9fdc18` | 2026-11-23 22:03:18 | 2026-11-24T03:03:18Z | PWM replay engine: start-up now matches the real bench (reset branch never runs; unchanged register writes skipped); all stored E02/E03/E05 verdicts unchanged |
| 31 | `80aa964` | 2026-11-23 22:24:02 | 2026-11-24T03:24:02Z | Upstream: issue lowRISC/opentitan#32615 filed with a public gist reproducer; reproducer accepts a flat layout |
| 32 | `c70016c` | 2026-11-23 22:35:59 | 2026-11-24T03:35:59Z | E04: closure of the false-alarm direction on the PWM master scoreboard (four false-alarm classes, one silent-default class, bounded guarantees for the closed stages); unaudited |
| 33 | `550bd06` | 2026-11-23 23:03:19 | 2026-11-24T04:03:19Z | ScoreboardBench: audit fixes (earlgrey escape tasks suspended, baseline-clean rule, sandboxed repair task, grader self-audit, roadmap); paper revision (21 pages, 38 marked gaps) |
| 34 | `d00e430` | 2026-11-23 23:07:32 | 2026-11-24T04:07:32Z | Adversarial audit of E04: classes confirmed (four with qualification); 'closure' refuted as worded; guarantees narrowed |
| 35 | `f5d699e` | 2026-11-23 23:08:08 | 2026-11-24T04:08:08Z | Evidence note: public OpenTitan nightly record for PWM (Feb 2025, older scoreboard) |
| 36 | `c1ddf2c` | 2026-11-23 23:16:01 | 2026-11-24T04:16:01Z | E06: PATTGEN conformance, both versions (calibration clean; two false-alarm classes; eight escape classes, six realised as mutants; bounded guarantees for the completeness direction); unaudited |
| 37 | `072ab7a` | 2026-11-23 23:33:55 | 2026-11-24T04:33:55Z | Adversarial audit of E06 (PATTGEN): 2 confirmed, 7 qualified, 1 refuted; escape enumeration not closed; guarantees narrowed |
| 38 | `c334d16` | 2026-11-23 23:43:10 | 2026-11-24T04:43:10Z | Pin SPI Host and CSRNG artifacts (master + earlgrey_1.0.0 commit); upstream follow-up comment posted |
| 39 | `7aefab9` | 2026-11-24 00:06:12 | 2026-11-24T05:06:12Z | E04 revision 2: audit corrections applied ('closure' withdrawn; C2/C3 trigger re-derived and verified on 3500 runs; S1 reclassified; guarantees restated and reproduced; fix evaluation) |
| 40 | `476a162` | 2026-11-24 00:11:54 | 2026-11-24T05:11:54Z | E06 revision 2: audit corrections applied (five mechanisms, E6 refuted, pda_half reclassified, second-pattern test, guarantees restated) |
| 41 | `0b99286` | 2026-11-24 00:12:00 | 2026-11-24T05:12:00Z | SPI Host: scenario decision, interface documents, hypotheses and effort estimate (phase 1) |
| 42 | `f6749fe` | 2026-11-24 00:31:17 | 2026-11-24T05:31:17Z | CSRNG: scenario decision, interface documents, hypotheses and effort estimate (phase 1) |
| 43 | `b5c917d` | 2026-11-24 00:56:06 | 2026-11-24T05:56:06Z | SPI Host documentation-only oracle (19 requirements, two verdict layers); unaudited |
| 44 | `25ec7b6` | 2026-11-24 01:05:41 | 2026-11-24T06:05:41Z | Independent audit of the SPI Host oracle: fit with listed corrections |
| 45 | `43ad49c` | 2026-11-24 01:06:04 | 2026-11-24T06:06:04Z | CSRNG documentation-only oracle (control conformance; 26 requirements, two verdict layers); unaudited |
| 46 | `122a6b5` | 2026-11-24 01:14:58 | 2026-11-24T06:14:58Z | Independent audit of the CSRNG oracle: fit with listed corrections |
| 47 | `d6817b4` | 2026-11-24 01:19:32 | 2026-11-24T06:19:32Z | Paper: results E04-E06 merged at their audited standing (45 pages; 29 marked gaps); recurring-overstatements subsection |
| 48 | `825faac` | 2026-11-24 01:28:04 | 2026-11-24T06:28:04Z | SPI Host oracle revision 2: audit corrections applied (narrowed data window, no end-of-trace deadline, explicit no-verdict output) |
| 49 | `6c36c4f` | 2026-11-24 01:36:25 | 2026-11-24T06:36:25Z | CSRNG oracle revision 2: audit corrections applied (specification layer independent of the undocumented encoding; recalled-standard requirement moved to the silent layer) |
| 50 | `593fd91` | 2026-11-24 01:37:04 | 2026-11-24T06:37:04Z | SPI Host RTL harness (full top with real register block) and replay engine on the real UVM classes; execution questions settled; unaudited |
| 51 | `2446d6f` | 2026-11-24 01:56:41 | 2026-11-24T06:56:41Z | CSRNG RTL harness (full top) and replay engine on the real UVM classes with the real DPI reference model; four documented patches; liveness check; unaudited |
| 52 | `b2090aa` | 2026-11-24 02:48:01 | 2026-11-24T07:48:01Z | SPI Host checker ports (both versions), SV and Python; differential against the real classes: all in-scenario traces agree; unaudited |
| 53 | `5e1aa79` | 2026-11-24 03:09:31 | 2026-11-24T08:09:31Z | CSRNG checker ports (both versions), SV and Python, with tag abstraction; differential against the real classes: zero disagreements outside flagged runs; unaudited |
| 54 | `2e32138` | 2026-11-24 03:11:43 | 2026-11-24T08:11:43Z | Independent audits of the SPI Host checker port and replay engine: both fit with listed corrections |
| 55 | `a6ab1f3` | 2026-11-24 03:11:55 | 2026-11-24T08:11:55Z | SPI Host: real bench timescale verified as 1ns/1ps at both commits |
| 56 | `8cd1698` | 2026-11-24 03:50:08 | 2026-11-24T08:50:08Z | Independent audits of the CSRNG checker port and replay engine: both fit with listed corrections; all four patches judged behaviour-preserving in the slice |
| 57 | `0a87e6c` | 2026-11-24 04:26:21 | 2026-11-24T09:26:21Z | SPI Host replay engine: audit corrections (stop at first report, non-destructive validation, race-resolution control, provenance record) |
| 58 | `1980f3d` | 2026-11-24 04:52:30 | 2026-11-24T09:52:30Z | CSRNG replay engine: audit corrections (timeout verdict, liveness twin fix, starved-build test, AES model provenance) |
| 59 | `c24acc9` | 2026-11-24 05:11:45 | 2026-11-24T10:11:45Z | SPI Host checker ports: audit corrections (read-count flag, stall_seen output, range checks, race record); differential against the corrected replay engine clean |
| 60 | `f4bd658` | 2026-11-24 05:53:05 | 2026-11-24T10:53:05Z | CSRNG checker ports: audit corrections (tag_oob, order_dep and pending_eot outputs; queued-generate case modelled); both cross-checks pass |
| 61 | `d41e9e3` | 2026-11-24 06:01:54 | 2026-11-24T11:01:54Z | Work in progress, not final: SPI Host (E07) and CSRNG (E08) conformance searches as left on disk when the session was interrupted; unaudited |
| 62 | `be716b4` | 2026-11-24 06:37:38 | 2026-11-24T11:37:38Z | Patent-literature search record (US full text only; not legal advice; unaudited) |
| 63 | `68c03fd` | 2026-11-24 06:39:54 | 2026-11-24T11:39:54Z | Novelty search record: per-contribution verdicts against the literature (all six partly anticipated; unaudited) |
| 64 | `c875bef` | 2026-11-24 06:51:36 | 2026-11-24T11:51:36Z | Independent audit of the patent search record: accurate with listed corrections |
| 65 | `652cd0f` | 2026-11-24 06:55:36 | 2026-11-24T11:55:36Z | Patent search record revision 2: audit corrections applied (Mentor testbench-to-FSM family added; verified disclosure timestamps; legal-sounding wording removed) |
| 66 | `f6c4e59` | 2026-11-24 06:56:17 | 2026-11-24T11:56:17Z | Independent audit of the novelty search record: accurate with listed corrections; CompMon 2011 and Agarwal-Gupta 2010 read in full |
| 67 | `d1dc4a0` | 2026-11-24 06:59:29 | 2026-11-24T11:59:29Z | E08: CSRNG conformance, both versions (calibration clean; three bench-silent escape mechanisms; out-of-grammar rejections characterised; bounded statements at the smallest stage); unaudited |
| 68 | `cfc6d83` | 2026-11-24 07:02:08 | 2026-11-24T12:02:08Z | Novelty search record revision 2: fourteen audit corrections applied; 2018 CompMon successor read and added |
| 69 | `47d58d8` | 2026-11-24 07:29:29 | 2026-11-24T12:29:29Z | Extraction study: checker model derived mechanically from the Verilator syntax tree for PATTGEN agrees with the real classes on all differential runs (executable model, not yet a transition system); learning route rejected; unaudited |
| 70 | `1a68923` | 2026-11-24 07:30:16 | 2026-11-24T12:30:16Z | Product options analysis: landing-site vision against the research record; eleven candidates with verdicts; unaudited |
| 71 | `147fc46` | 2026-11-24 07:32:11 | 2026-11-24T12:32:11Z | Adversarial audit of E08 (CSRNG): 8 confirmed, 9 qualified, 4 refuted; 'bench-silent' not established; false alarms recounted with S-01 set aside |
| 72 | `b57fa12` | 2026-11-24 07:38:09 | 2026-11-24T12:38:09Z | E08 revision 2: audit corrections applied ('bench-silent' withdrawn; layers executed stated per mechanism; false alarms recounted; bounded statements restated) |

## 9. Items not verified

1. The experiments were not re-run. Counts are those of the cited documents.
2. The first-commit entries for directories (for example `harness/replay_spi_host/`) are the
   commits named in the commit messages; individual files inside were not each checked.
3. File times of uncommitted files can be changed by any later write; several directories were
   being written while this index was prepared.
4. The content of `build/` evidence named in Section 2 was not opened.
5. Whether the three public texts are unchanged since 2026-11-24T12:21Z was not re-checked after
   that instant.
