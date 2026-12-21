# AUDIT_E12: adversarial audit of E12, checker mutation of the PWM scoreboards

Date: 2026-12-20. Examiner: an agent that did not produce the deliverable (`AGENTS.md`,
Section 3.4, rule 1). Artifact under audit, at commit `865296f` (branch `checker-mutation`):
`docs/RESULTS_E12.md` (revision 1), `tools/checker_mut/cm.py`, `deep_heartbeat.py`,
`design_mutation_view.py`, and `results/e12/`. Corpus: `../uvm-escape-data/pilot_v2_r3` (read
only). Evidence labels follow `AGENTS.md`, Section 3.1. Verdict vocabulary: VERIFIED, OVERSTATED,
WRONG, UNVERIFIED. Not audited by a second examiner.

Citations: `eS`, `mS` = `artifacts/opentitan_pwm/{earlgrey_1.0.0,master}/dv/env/pwm_scoreboard.sv`;
`eM`, `mM` = `.../pwm_monitor/pwm_monitor.sv`; `RTB` = `harness/replay/common/replay_tb.sv`.

## Contents

1. Scope and method
2. Verdict per claim
3. Mutation operators, kill rule and builds
4. Corpus, deduplication and baseline
5. Line coverage
6. The long-trace test
7. The design-mutant view (Section 5 of the results)
8. The E05 citations
9. Rules of `AGENTS.md`
10. Required corrections
11. Claims a paper may make
12. Not checked

## 1. Scope and method

### 1.1 Work performed

| # | Check | Means |
|---|---|---|
| 1 | Every number of Sections 3 to 6 against `results/e12/` | Python over `cm_<v>.jsonl`, `cov_<v>.json`, `baseline_<v>.json`, `deep_heartbeat.txt`, `design_mutation_view.json`. |
| 2 | Stored files against the commands of Section 2 | `cmp build/cm_out/<f> results/e12/<f>` for the six files: identical. `design_mutation_view.py` re-run to a private file: identical to `results/e12/design_mutation_view.json`. |
| 3 | Baseline verdicts against the pilot's stored real-class verdicts | Join of `baseline_<v>.json` with `runs.jsonl.gz` (`real.verdict`, `n_items`, `n_compared`) on `trace_sha256`. |
| 4 | Independent rebuilds | Private directory `build/audit_e12_b` (ccache disabled; Section 3.4): coverage builds of both versions, mutants `master:FIELD-phase` and `eg:SDL-333`. Removed after use. |
| 5 | Independent coverage recount | Every corpus trace (1,149 and 1,403) replayed on the auditor's coverage build; `coverage.dat` parsed by splitting key/value pairs, not by `cm.py`'s regex. |
| 6 | Long-trace test | The six traces of `deep_heartbeat.py` regenerated into `build/audit_e12_deep`; baseline, coverage of the sampled lines, oracle verdicts, `SDL-333` replayed. Removed after use. |
| 7 | Design-mutant view | Per-mutant label sets of the eight non-planted campaigns re-classified (Section 7). |
| 8 | Source reading | `cm.py`, the two scoreboards, both monitors, `RTB`, `harness/replay/replay.py`, the cited rows of `docs/RESULTS_E05.md` and `docs/AUDIT_E05.md`. |

Free disk stayed between 7.5 and 9.3 GiB (`df -h .`). Nothing was written into `results/`.

### 1.2 An event during the audit

At 20:39 local time an uncommitted script `tools/checker_mut/faulty_heartbeat.py` (`git status`:
untracked) was running and building in `build/cm/eg/work`, the fixed work path of `cm.build`. Its
output `build/cm_out/faulty_heartbeat.txt` is not part of the audited revision; it is reported in
Section 6.4 as an observation only.

## 2. Verdict per claim

| # | Claim (section) | Verdict | Evidence |
|---|---|---|---|
| 1 | Mutants, killed (weaker / stronger), survived: earlgrey 86, 43 (30 / 13), 43; master 79, 35 (22 / 13), 44 (3, table) | VERIFIED | Counts over `cm_<v>.jsonl`; every killer pair is `REJECT`/`ACCEPT` (30 and 22) or `ACCEPT`/`REJECT` (13 and 13). |
| 2 | Survivors never executed: "10 of 36 line-level, plus 7 FIELD" (earlgrey), "22 of 38, plus 6 FIELD" (master) (3, table) | WRONG | The line-level counts are right. The FIELD survivors are executed: `cov_eg.json` gives 555 traces for each `pwm_item.sv` field line, `cov_master.json` 1,307. They belong in neither coverage column as labelled. |
| 3 | Executed survivors 26 and 16 (3, table) | VERIFIED | Line-level survivors with coverage > 0. |
| 4 | Controls killed in the weaker direction (3.1) | VERIFIED | `CTRL-allfields`, `CTRL-noerror-251`, `CTRL-noerror-384` in `cm_<v>.jsonl`. |
| 5 | Every killed line-level mutant is executed: 40 of 40, 31 of 31 (3.2) | VERIFIED | `cm_<v>.jsonl` with `cov_<v>.json`. |
| 6 | "Every single-field FIELD mutant survives on both versions" (3.3) | WRONG | `FIELD-phase` is KILLED on master, weaker direction (`cm_master.jsonl`; killer `f1c94650...`, base `REJECT` 8/1, mutant `ACCEPT` 38/9). Reproduced by the auditor's rebuild: base `('REJECT', 8, 1)`, mutant `('ACCEPT', 38, 9)`. |
| 7 | `FIELD-dutygroup` KILLED on both (3.3) | VERIFIED | `cm_<v>.jsonl`. |
| 8 | Mechanism: comparison only at equal period (`eS:248-249`), so the three duty fields determine one another, "verified by the group mutant" (3.3) | OVERSTATED | `eS:248-249` is earlgrey only; master has no period gate (`mS:358-385`) and the same survivors. The version-independent reason is that both monitors set `period = active + inactive` (`eM:54`, `mM:96`) and both scoreboards set `inactive = period - active` (`eS:433`, `mS:585`); any one of the three count fields is then redundant, and `duty_cycle` is a function of them (`pwm_item.sv`, `get_duty_cycle`). The group kill shows that the three fields are jointly needed; it does not verify a mechanism. |
| 9 | `phase`, `invert`, `monitor_id` "also survive singly; their mechanism is not established" (3.3) | WRONG for `phase` on master (claim 6); OVERSTATED as an open item for the rest | By reading: `monitor_id` is `cfg.monitor_id` (`eM:51`, `mM:93`) and `channel` (`eS:438`, `mS:587`), and the replay drives channel 0 only (`RTB:4`, `RTB:147`); `invert` is written to the scoreboard and the monitor configuration from the same value (`RTB:247-249`); the earlgrey expected and observed `phase` are both functions of the period (`eS:436`, `eS:444`; `eM:59-61`) and are compared only at equal period. Each is a hypothesis of equivalence on this harness until a test decides it. |
| 10 | The earlgrey executed survivors "lie in the heartbeat branch of `generate_exp_item` (`:280-378`)" (3.4) | OVERSTATED | 4 of 26 do not: `ROR-280` (the `dc_mod` assignment before the mode case), `SDL-293` and `SDL-297` (standard blink, `HtbtEn = 0`, `eS:285-305`), `SDL-438` (`item.monitor_id`). The heartbeat branch is `eS:306-389`. |
| 11 | Master executed survivors: branch `:440-478`, reset `:412-429`, three count/log statements `:401`, `:405`, `:515` (3.4) | WRONG | Six of the 16 executed survivors are not named: `SDL-392`, `SDL-524`, `ROR-535`, `ROR-544`, `SDL-587`, `SDL-597`. The reset block `:412-429` is listed among executed survivors and has coverage 0. "Equivalent by construction" for `:401`, `:405`, `:515` is VERIFIED by reading (`mS:401-408`: the counters feed only a `uvm_info`; `mS:514-515` is a `uvm_info` argument). |
| 12 | Long traces: every unmutated replay `ACCEPT`, earlgrey 99 to 155 items compared, master 240 to 244 (4) | VERIFIED | `deep_heartbeat.txt`; reproduced on the auditor's coverage builds (identical tuples). |
| 13 | Long-trace table: earlgrey 3 of 8 killed, master 5 of 6 (4) | VERIFIED | `deep_heartbeat.txt`; `SDL-333` rebuilt and replayed by the auditor: `ACCEPT, REJECT, ACCEPT, ACCEPT, REJECT, ACCEPT`, and SURVIVED on all 1,149 corpus traces. |
| 14 | "Its heartbeat configurations draw small `X` and short traces, which fall in the settle-window regions already recorded by E05" (4.1) | WRONG | Section 6.2: 288 of 534 earlgrey and 370 of 624 master heartbeat traces have `X >= 4` (`X` in {7, 8, 9}); traces run to 2,500 cycles. |
| 15 | "Eight of the fourteen sampled survivors are therefore a property of the corpus, not of the checker" (4.1) | OVERSTATED | Section 6.3: a stronger-direction kill on oracle-clean traces shows that the statement is not equivalent and that the corpus lacks a trace on which it changes a verdict. It does not show that the statement contributes to detecting a fault, and the stated cause (claim 14) is wrong. The sample's selection rule is not stated. |
| 16 | The long-trace kills are all stronger; a weaker kill needs faulty traces (4.2) | VERIFIED | All six baselines are `ACCEPT`, so only a stronger kill is possible. |
| 17 | Six remaining survivors, with a hypothesis of equivalence on conforming traces (4.3) | OVERSTATED | `SDL-392` (`mS:392`, the non-blink branch of `compare_trans`) is executed by none of the six long traces (auditor's coverage, Section 6.1): its survival there is vacuous, and it is not a heartbeat statement. |
| 18 | "An unmutated `ACCEPT` of conforming RTL" (4.2) | UNVERIFIED in the document; VERIFIED by the auditor with a qualification | The document runs no oracle. Section 6.1: the six master traces are clean under the default reading; the six earlgrey traces are clean under the implementation-latency set and flagged under the documentation set alone, which is the pilot's rule for `spec_viol`. |
| 19 | Section 5 table (per-campaign counts) | VERIFIED as the output of `design_mutation_view.py` | Re-run identical. The category labels are wrong for three run labels (claims 20 to 22). |
| 20 | "On PATTGEN, 310 of the 391 non-detected mutants produce no spec-violating run" (5) | WRONG | Section 7: 263 of the 310 have at least one run the oracle marks `spec_viol`; 284 of the 310 have a `bench_timeout` or `seq_not_producible` run. 26 have only `agreed_legal` (and `not_activated`) runs. |
| 21 | "A design-mutation tool reports all 391 as testbench weaknesses" (5) | WRONG | 243 of the 310, and 18 of the 81 escape mutants, have a `bench_timeout` run, which the bench ends by time-out and fails (`docs/SCALE_PLAN.md:158`): a tool that runs the bench reports them detected. |
| 22 | "On PWM, 183 of 192 non-detected mutants have a spec-violating run" (5) | OVERSTATED | `accepted_no_item` is counted as an escape (`design_mutation_view.py:15`); L16 reads such a replay as `INVALID`. 19 of the 183 rest only on `accepted_no_item` runs; 151 rest only on `accepted_uncompared` or `accepted_no_item`. |
| 23 | Claimed: on this corpus the listed statements change no verdict; for 8 of 14 sampled executed survivors, six long traces "with `X >= 4`" change a verdict (6.1) | VERIFIED with a qualification | The counts hold. `X >= 4` is not shown to be the operative factor: the six traces differ from the pilot's `X >= 4` traces in length (249 items against 39 to 67), `Y`, `A` and `B` as well. |
| 24 | Not claimed: unguided discovery; any survivor a defect (6.2) | VERIFIED | Consistent with L10. |

Totals over 24 claims: VERIFIED 10 (1, 3, 4, 5, 7, 12, 13, 16, 19, 24); VERIFIED with a
qualification 1 (23); OVERSTATED 5 (8, 10, 15, 17, 22); WRONG 6 (2, 6, 11, 14, 20, 21); WRONG in
part and OVERSTATED in part 1 (9); UNVERIFIED in the document 1 (18, verified by the auditor with a
qualification).

## 3. Mutation operators, kill rule and builds

### 3.1 Operators

1. FIELD (`cm.py:41-44`) mutates only `uvm_field_int(x, UVM_DEFAULT)`; all seven fields of both
   items have that form (`pwm_item.sv:16-22` earlgrey, `:20-26` master). As described.
2. ROR (`cm.py:57-68`) is described as "invert one relational operator". Only `==`/`!=` are
   inverted. `<=` to `<`, `>=` to `>`, `<` to `<=` and `>` to `>=` are boundary shifts. One
   operator per line is mutated, the first found in the fixed order of `cm.py:57`; the test at
   `cm.py:64` is always true (dead code). Boundary shifts are frequently equivalent: `ROR-280`,
   `ROR-440` and `ROR-535` change `A > B` to `A >= B`, which differs only at `A = B`.
3. SDL (`cm.py:69-70`) deletes only single-line statements ending in `;`. Multi-line assignments
   are never deleted (`eS:301-302`, `:317-319`, `:354-356`, `:411-412`; `mS:446-448`, `:467-469`).
4. The `uvm_info` filter (`cm.py:60`) tests the line, not the statement; continuation lines of a
   `uvm_info` are mutated (`ROR-515`).
5. The mutated region is `compare_trans` to the end of the file (`cm.py:30-33`), as the
   document says; the docstring's "end of generate_exp_item" is inaccurate.

### 3.2 Kill rule

1. A mutant is KILLED on the first trace whose verdict string differs from the baseline
   (`cm.py:177`); the direction is that of this first trace (`cm.py:271-273`). Traces are
   submitted rejected first, with `2 x jobs` in flight, so the recorded direction is the first
   observed, not an exhaustive classification: a mutant labelled "stronger" is not shown to have no
   weaker kill.
2. A `TIMEOUT` or `HARNESS_ERROR` of a mutant would count as KILLED and receive a direction. In the
   stored data none occurred: the baseline contains only `ACCEPT` and `REJECT` (`baseline_<v>.json`,
   `counts`), and every killer pair is `ACCEPT`/`REJECT`.
3. A survivor cannot come from a build failure or a harness error in the stored data: a failed
   build is recorded as `STILLBORN` (`cm.py:267-268`; none recorded), and every survivor ran the
   whole corpus (`n_traces` 1,149 and 1,403 for all 43 and 44 survivors) with verdicts equal to a
   baseline that has no error verdict.
4. The mutation reaches the compiled classes: the edit is asserted against the original line
   (`cm.py:92`); `pwm_scoreboard.sv` is resolved through `+incdir` from the mutated copy, which
   precedes `harness/replay/<v>` in the include path (`replay.py:89-90`), and
   `harness/replay/<v>/` contains no copy of the scoreboard. The reproduced `FIELD-phase` kill and
   `SDL-333` kills confirm it for one item mutant and one scoreboard mutant.

### 3.3 Fixed work path (L13)

`cm.build` uses one work directory per version, `build/cm/<v>/work` (`cm.py:84-85`), for every
caller: `cm.py run`, `cm.py cov`, `deep_heartbeat.py` and the uncommitted `faulty_heartbeat.py`.
It is removed at the start of every build. Two concurrent callers on one version overwrite each
other's mutated source tree; a mutant could then be built from unmutated source and be recorded
as SURVIVED. The file times of `build/cm_out` (earlgrey run ended 18:03, master run 18:03 to
19:18, coverage 19:26 and 19:27, long traces 19:34 to 19:38) and `run_all.sh` (sequential) show no
overlap for the stored results, and the auditor's independent recount (Sections 4 and 5)
agrees with them. The risk is a property of the tool, demonstrated by the concurrent build of
Section 1.2. An existing binary under a mutant's tag is reused without a source check
(`cm.py:79-80`).

### 3.4 ccache and absolute paths

With `OBJCACHE=ccache` and the sloppiness of `cm.py:106`, the auditor's first build at a private
path failed: the precompiled header taken from the cache referenced
`build/cm/eg/work/obj/Vreplay_tb__pch.h` (`build.log`: "malformed or corrupted precompiled file").
The build is correct only at the fixed path, which strengthens Section 3.3. The auditor's builds
ran with ccache disabled.

## 4. Corpus, deduplication and baseline

1. Deduplication by `sha256` over `pwm_<v>_{src,planted,yosys}` gives 1,149 and 1,403 traces
   (`cov_<v>.json`, `n_traces`). No `sha256` maps to two different configurations or schedules
   (checked over all three directories): deduplication loses no configuration. VERIFIED.
2. The baseline agrees with the pilot's stored real-class verdicts in verdict, `n_items` and
   `n_compared` for 1,149 of 1,149 and 1,403 of 1,403 traces, and the auditor's independent
   coverage builds reproduce it in all 2,552 traces. VERIFIED.
3. The corpus includes 55 and 56 planted traces, 73 earlgrey traces labelled
   `excluded:baseline_rejected` and 17 master traces labelled `excluded:invalid` in the pilot. For a
   kill rule that compares verdicts this is admissible; the document does not state it.
4. Of the `ACCEPT` baselines, 72 (earlgrey) and 96 (master) have `n_items = 0`, and 594 and 338
   have `n_compared = 0`. Under L16 the first group are `INVALID`, not acceptances. The counts
   "811 `ACCEPT`" and "494 `ACCEPT`" are stated without this split.

## 5. Line coverage

1. Independent recount (Section 1.1, item 5): 0 differences in 86 earlgrey and 79 master mutant
   lines between the auditor's counts and `cov_<v>.json`. VERIFIED.
2. Hand check, earlgrey trace 0 (`plain-000`, stored `n_compared` 22): the point
   `f=.../pwm_scoreboard.sv l=250 o=else S=256-257,259,261` has count 22, one per matched
   comparison; the point `l=250 o=if S=250-251,253,255` has count 0 (no mismatch). Consistency
   checks over the whole corpus: the `uvm_error` line `eS:251` is executed by 338 traces and
   `mS:384` by 909, the numbers of `REJECT` baselines.
3. Semantics: a line counts as executed when it lies in the line span (`S`) of a block point with
   a non-zero count, or is the point's own line when it has no span (`cm.py:200-207`). A ROR line
   holding an `if` therefore counts as executed when the enclosing block runs, whatever branch is
   taken. The document does not state this reading.
4. Coverage was measured on a separate build with `--coverage-line`; its verdicts equal the
   baseline (item 1 of Section 4.2).

## 6. The long-trace test

### 6.1 What was reproduced

1. The six traces regenerated with the commands of `deep_heartbeat.py:15-20` give the stored
   baseline tuples on both versions.
2. Oracle (`spec/pwm_spec_model.py`, `judge_trace`): master traces 0 to 5 have no requirement
   violation under the default reading. Earlgrey traces 0 to 5 have none under `LAT=1, EN_LAT=0`
   and are flagged under the documentation set alone (`REQ-08`, `REQ-12` or `REQ-07/18/19` at
   cycles 20 to 46). Under the pilot's rule (`tools/scale/scale_lib.py:260, 366-376`: a violation
   must hold under every set) all twelve are oracle-clean. The document states "conforming RTL"
   without this check.
3. Coverage of the sampled lines on the long traces (auditor's coverage builds): earlgrey `333`,
   `335`, `374`, `375` are executed in traces 1 and 4; `340`, `342`, `367`, `368` in traces 0, 2, 3
   and 5. Master `452`, `453`, `477`, `478` in traces 1 and 4; `467` in all six; **`392` in none**.

### 6.2 The stated cause

The document attributes survival to heartbeat configurations with small `X` and short traces in
the E05 settle-window regions. The corpus (via `cm.load_corpus`) shows:

| Version | Heartbeat traces | `X` values | `X >= 4` | Length (cycles) | Items per `X >= 4` trace |
|---|---|---|---|---|---|
| earlgrey | 534 | 2, 3, 7, 8, 9 | 288 | 135 to 2,500 | 39 to 67 |
| master | 624 | 0, 1, 3, 7, 8, 9 | 370 | 212 to 2,500 | 39 to 47 |

The reversal statement `SDL-333` is executed by 48 corpus traces (`cov_eg.json`), so reversals
occur in the corpus. Of the master `X >= 4` heartbeat traces, 244 are rejected after one compared
item (`baseline_master.json`), which leaves no compared item after a reversal. Hypotheses
consistent with these numbers: too few items after a reversal, and early rejection of mutant
traces. Neither is tested; the stated "small `X`" is contradicted.

### 6.3 What a stronger-direction kill shows

1. Shown: on an oracle-clean trace the deleted or altered statement changes the verdict from
   `ACCEPT` to `REJECT`. The statement is part of the prediction the checker needs in order not to
   raise a false alarm; the mutant is not equivalent; the pilot corpus contains no trace on which
   it changes a verdict.
2. Not shown: that the statement contributes to detecting any design fault (a weaker-direction
   kill), that the checker is adequate in the heartbeat region, or which property of the corpus
   hides it. "A property of the corpus, not of the checker" is supported only in the first sense.
3. The sample (8 of 26 earlgrey, 6 of 16 master executed survivors) has no stated selection rule;
   all earlgrey members lie in `eS:333-375`. No statement about the unsampled survivors follows.

### 6.4 Observation outside the audited revision

`build/cm_out/faulty_heartbeat.txt` (uncommitted, 2026-12-20 20:39): 296 faulty earlgrey traces;
`SDL-367` KILLED (weaker 38), `SDL-375` KILLED (weaker 20); `SDL-335`, `SDL-342`, `SDL-368`
SURVIVED; master `SDL-392` SURVIVED on 296 traces of which 290 are rejected by the baseline. If
committed, this refutes the hypothesis of Section 4, item 3, for `SDL-367` and `SDL-375`. Not
audited.

## 7. The design-mutant view (Section 5 of the results)

`design_mutation_view.py:15` counts `accepted_no_item` as an escape; `:32-37` sends every
non-excluded label other than `not_activated`, `detected`, `rejected_unflagged` and the four escape
labels to "no violation", which includes `bench_timeout` and `seq_not_producible`; the comment at
`:37` ("agreed_legal / m_subbeat only") is false for the data.

Re-classification of the non-detected mutants (auditor's script over `runs.jsonl.gz`; planted
campaigns excluded as in the document):

| Campaign | "No violation" (E12) | with a `bench_timeout` run | with a `seq_not_producible` run | `agreed_legal` only | with a `spec_viol` run | "Escape" (E12) | resting only on `accepted_no_item` |
|---|---|---|---|---|---|---|---|
| pattgen_eg_src | 78 | 60 | 11 | 7 | 67 | 25 | 0 |
| pattgen_eg_yosys | 76 | 61 | 10 | 5 | 65 | 18 | 0 |
| pattgen_master_src | 80 | 62 | 11 | 7 | 69 | 21 | 0 |
| pattgen_master_yosys | 76 | 60 | 9 | 7 | 62 | 17 | 0 |
| pwm_eg_src | 3 | 0 | 0 | 3 | 0 | 89 | 8 |
| pwm_eg_yosys | 0 | 0 | 0 | 0 | 0 | 50 | 2 |
| pwm_master_src | 5 | 0 | 0 | 5 | 0 | 25 | 4 |
| pwm_master_yosys | 1 | 0 | 0 | 1 | 0 | 19 | 5 |

Alternative reading, with `bench_timeout` as a detection by the bench and `accepted_no_item` not
an acceptance (L16): PATTGEN non-detected 130 (63 escape, 26 no violation, 41 sequence not
producible), detected 591; PWM non-detected 192 (164 escape, 10 no violation, 18 only
`accepted_no_item`; the nineteenth mutant of the last column above also has an `agreed_legal` run
and falls under "no violation"). The document's contrast "310 no violation against 81 escapes" becomes 26
against 63. The arithmetic of the document's table matches `design_mutation_view.json` in every
cell; its labels do not match the run labels they aggregate.

## 8. The E05 citations

| Citation | Says | Cited for | Verdict |
|---|---|---|---|
| `docs/RESULTS_E05.md`, Section 3.3, row 2a (EG-BLINKX0) | `X = 0`: nothing is compared, every mode | The earlgrey heartbeat corpus | The row is quoted correctly; no earlgrey heartbeat trace of the pilot has `X = 0`. Does not apply. |
| Row 2b (EG-SETTLEWIN) | Two unchecked items per transition; total blindness only at `X = 1, Y <= 1` | Same | Quoted correctly; no earlgrey heartbeat trace has `X = 1`. It explains two uncompared items per reversal, not a corpus with no verdict-relevant comparison. |
| Section 3.6, M-IGNORED (b) | Heartbeat with `X <= 3`: no item is ever compared | The master heartbeat corpus | Quoted correctly; applies to 254 of 624 master heartbeat traces, not to the 370 with `X >= 4`. |
| `docs/AUDIT_E05.md`, Section 2.4 | The boundary `X` 0..3 against 4..6 at 6,000 cycles, `Y = 0x7ff` | Same | Quoted correctly; the same limit. |

The citations say what they are quoted as saying; they do not support the use made of them.

## 9. Rules of `AGENTS.md`

| Rule | Finding |
|---|---|
| L8 | Section 5 calls a non-detected mutant with an `accepted_no_item` run an escape; such a replay is not an acceptance under L8 and L16. |
| L10 | Respected: Section 6.2 disclaims unguided discovery and states that the E05 mechanism was known to the author. |
| L13 | `cm.build` writes every build into the fixed `build/cm/<v>/work` (Section 3.3); concurrent use was observed during the audit. `deep_heartbeat.py` writes `build/cm_deep` and does not remove it. No write into `results/` by a validation run was found. |
| L14 | Respected: the corpus revision is named and recorded as unaudited (header). |
| L16 | Baseline counts include 72 and 96 no-item replays as `ACCEPT` (Section 4.4); Section 5 counts `accepted_no_item` as an escape. |
| 3.1, rule 2 | Section 3 and 4 numbers are labelled verified with commands; the explanation of Section 4, item 1, and `MEMORY.md` P82 ("verified (E12)") state an untested cause as verified. |
| 9.6 (completeness) | The copy of `build/cm_out` into `results/e12/` and the redirection of `deep_heartbeat.py` into `results/e12/deep_heartbeat.txt` are not stated; the sample rule of Section 4 is not stated. |

## 10. Required corrections

| # | Correction | Where |
|---|---|---|
| 1 | Move the FIELD survivors out of the column "never executes"; state that they are executed (555 and 1,307 traces). | Results 3, table |
| 2 | Replace "every single-field FIELD mutant survives on both versions" by: all seven survive on earlgrey; on master six survive and `FIELD-phase` is KILLED (weaker). | Results 3.3; `README.md` E12 row |
| 3 | Replace the mechanism by `period = active + inactive` in both monitors (`eM:54`, `mM:96`) and `inactive = period - active` in both scoreboards (`eS:433`, `mS:585`); keep `eS:248-249` as an additional earlgrey reason; drop "verified by the group mutant". | Results 3.3; `README.md` ("the period guard makes the three duty fields redundant") |
| 4 | State the reading-level mechanisms of `monitor_id`, `invert` and earlgrey `phase` as hypotheses with a deciding test. | Results 3.3, 7.3 |
| 5 | Correct the earlgrey location statement (4 of 26 outside the heartbeat branch) and list all 16 master executed survivors; remove `:412-429` from the executed list. | Results 3.4 |
| 6 | Describe ROR as inversion of `==`/`!=` and boundary shift of the four ordering operators, first operator per line; describe SDL as single-line statements only. | Results 2 |
| 7 | Withdraw "small `X` and short traces ... settle-window regions of E05" and the E05 citations as an explanation; give the corpus numbers of Section 6.2 and state the cause as a hypothesis with a test. | Results 4.1; `README.md` E12 row; `MEMORY.md` P82 |
| 8 | Replace "a property of the corpus, not of the checker" by the statement of Section 6.3, item 1, and state what is not shown (item 2). State the sample's selection rule. | Results 4.1, 6.1; `README.md`; `MEMORY.md` entry of 2026-12-20 and D50 |
| 9 | State the oracle verdicts of the six long traces (Section 6.1, item 2) and replace "conforming" by "oracle-clean under the pilot's rule". | Results 4.2 |
| 10 | Remove `SDL-392` from the long-trace sample or state that the long traces do not execute it. | Results 4 table and 4.3; `README.md` ("14 heartbeat statements") |
| 11 | Fix `design_mutation_view.py`: report `bench_timeout`, `seq_not_producible` and `accepted_no_item` as categories of their own; recompute Section 5; withdraw "310 of 391", "a design-mutation tool reports all 391" and "183 of 192". | Results 5; `README.md` E12 row; `MEMORY.md` Q20 |
| 12 | State the per-mutant direction as the first observed killer, and that a `TIMEOUT` or `HARNESS_ERROR` would count as a kill (none occurred). | Results 2 |
| 13 | Give each `cm.build` caller a private work directory, or a lock, and record it; until then state that no two `cm.build` callers may run at once. | `cm.py:84`; Results 2 |
| 14 | Split the baseline `ACCEPT` counts into replays with and without items (L16). | Results 2 |
| 15 | State the copy into `results/e12/` and the output path of `deep_heartbeat.py`. | Results 2 |
| 16 | Record the result of `faulty_heartbeat.py` in a revision, or state that it was run and not recorded. | Results 4.3, 7.2 |

## 11. Claims a paper may make

1. On the scale pilot's revision 3 corpus (unaudited; 1,149 earlgrey and 1,403 master distinct
   traces), single-site mutation of the real PWM scoreboard and item classes, replayed on the real
   classes, leaves 43 of 86 earlgrey and 44 of 79 master mutants with no verdict change; 26 and 16
   of the surviving scoreboard statements are executed by at least one trace. The controls are
   killed; the baseline equals the pilot's stored verdicts in every trace.
2. On both versions removing any one of `period`, `duty_cycle`, `active_cnt`, `inactive_cnt` from
   the item comparison changes no verdict, while removing the three duty fields together does; on
   earlgrey `phase`, `invert` and `monitor_id` also survive singly, on master `invert` and
   `monitor_id`. The mechanism is stated by reading (correction 3).
3. Of 14 executed survivors chosen by the author, 8 change the verdict from `ACCEPT` to `REJECT` on
   six 4,000-cycle heartbeat traces of the unmodified RTL that are oracle-clean under the pilot's
   rule: these statements are not equivalent, and the corpus contains no trace on which they
   matter. Nothing is claimed about their contribution to fault detection or about the cause.
4. No claim on the design-mutant view of Section 5 may be made until correction 11 is applied and
   the pilot's revision 3 is audited.
5. No claim of unguided discovery, of a checker defect, or of a rate beyond this corpus.

## 12. Not checked

1. The 165 mutants were not all rebuilt; two were (`master:FIELD-phase`, `eg:SDL-333`). The
   controls and the other kills and survivals rest on `cm_<v>.jsonl` and the checks of Section 3.2.
2. The pilot's run labels (revision 3) were not re-derived; Section 7 re-classifies them as stored.
3. The mechanisms of claim 9 were established by reading, not by a test.
4. `faulty_heartbeat.py` and its output were not audited.
5. The cause of the corpus's blindness to the reversal logic (Section 6.2) was not tested.
