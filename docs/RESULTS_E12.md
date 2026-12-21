# E12: checker mutation of the PWM scoreboards, and the scale-pilot corpus read as a design-mutation tool would read it

Date: 2026-12-20. **Revision 2, after `docs/AUDIT_E12.md`; not re-audited.** Revision 1 (commit
`865296f`) is superseded; every change is listed in Section 8. The corpus is the scale pilot's
revision 3 (`../uvm-escape-data/pilot_v2_r3`, commit `e616213`), which is itself unaudited
(`AGENTS.md`, Section 7.2). The ceiling for any statement is `docs/AUDIT_E12.md`, Section 11.

## 1. Objective

1. Measure which statements of the real PWM scoreboard and item classes no trace of a fixed
   corpus depends on (checker mutation: the checker is mutated, the design is not).
2. Separate, among the surviving mutants, statements the corpus never executes from statements it
   executes without any verdict depending on them, and test a sample of the latter on longer and on
   faulty traces.
3. Read the stored design-mutant corpus with the categories of a design-mutation tool (Certitude,
   MCY) beside the oracle's reading (open question Q20 of `MEMORY.md`).

## 2. Method

| Item | Content |
|---|---|
| Mutated sources | `artifacts/opentitan_pwm/<version>/dv/env/pwm_scoreboard.sv` from `compare_trans` to the end of the file; `pwm_monitor/pwm_item.sv` field macros. Copies under `build/cm/`; `artifacts/` is only read. |
| FIELD | Add `UVM_NOCOMPARE` to one `uvm_field_int(x, UVM_DEFAULT)`. |
| ROR | One operator per line, the first found in the fixed order of `cm.py`: `==` and `!=` are inverted; `<=`, `>=`, `<`, `>` are boundary-shifted (`<=` to `<`, and so on). Boundary shifts are often equivalent (`A > B` to `A >= B` differs only at `A = B`). Continuation lines of a `uvm_info` call are not filtered. |
| SDL | Delete one single-line statement ending in `;`. Multi-line assignments are never deleted. |
| Controls | `CTRL-allfields` (every field `UVM_NOCOMPARE`), `CTRL-noerror-<line>` (the mismatch report deleted), `FIELD-dutygroup` (duty cycle, active and inactive count together). |
| Corpus | Every distinct trace of the pilot's `pwm_<v>_{src,planted,yosys}` record directories, deduplicated by sha256 (no hash maps to two configurations): 1,149 (earlgrey), 1,403 (master). Unmutated verdicts: earlgrey 811 `ACCEPT`, 338 `REJECT`; master 494 `ACCEPT`, 909 `REJECT` (`results/e12/baseline_<v>.json`); they equal the pilot's stored real-class verdicts in every trace (`docs/AUDIT_E12.md`, Section 4). Not split in this revision: the `ACCEPT` count into replays with and without items (L16; audit correction 14, open). |
| Replay | `harness/replay/replay.py` sources and write plan (`version_sources`, `plan_writes`), built per mutant by Verilator 5.054. |
| Kill rule | KILLED when the verdict of some trace differs from the unmutated verdict. The direction recorded per mutant is that of the first differing trace observed: *weaker* (`REJECT` to `ACCEPT`) or *stronger* (`ACCEPT` to `REJECT`). A `TIMEOUT` or `HARNESS_ERROR` would count as a kill; none occurred, and no survivor is a failed build. Otherwise SURVIVED: no trace of this corpus depends on the statement. |
| Coverage | The unmutated replay built with `--coverage-line`, run on every trace (`cm.py cov`). A line counts as executed when it lies in the line span of a block point with a non-zero count; a ROR line holding an `if` therefore counts when the enclosing block runs, whichever branch is taken. |
| Builds | Revision 1 built every mutant in one fixed work directory per version; two callers of `cm.build` must not run at once (none overlapped in time in the stored runs). Revision 2 of `cm.py` uses one work directory per calling process (audit correction 13). |
| Long traces | Six RTL traces per version, 4,000 cycles, heartbeat mode, `X` in {4, 7}, three `(Y, A, B)` triples, scenario v2 schedule (`tools/checker_mut/deep_heartbeat.py`; traces regenerated in `build/cm_deep`). Oracle (`spec/pwm_spec_model.py`, audit Section 6.1): the master traces are clean under the default reading; the earlgrey traces are clean under `LAT=1, EN_LAT=0` and flagged under the documentation set alone, so all twelve are oracle-clean under the pilot's rule (a violation must hold under every parameter set). |
| Faulty long traces | From the same twelve RTL traces, one `pwm` pulse lengthened by one cycle at every fifth falling edge from the fourth: 296 traces per version (`tools/checker_mut/faulty_heartbeat.py`). Not judged by the oracle. |
| Sample | Executed survivors replayed on the long traces: earlgrey the eight survivors in `pwm_scoreboard.sv:333-375` (the heartbeat reversal block), master six chosen by the author in `:392-478`. The selection was not made by a stated rule. |

Commands (repository root; outputs copied into `results/e12/` after each run):

```
python3 tools/checker_mut/cm.py run --version eg|master --corpus ../uvm-escape-data/pilot_v2_r3 --out build/cm_out
python3 tools/checker_mut/cm.py cov --version eg|master --corpus ../uvm-escape-data/pilot_v2_r3 --out build/cm_out
python3 tools/checker_mut/deep_heartbeat.py      > results/e12/deep_heartbeat.txt
python3 tools/checker_mut/faulty_heartbeat.py    > results/e12/faulty_heartbeat.txt
python3 tools/checker_mut/design_mutation_view.py ../uvm-escape-data/pilot_v2_r3 --out results/e12/design_mutation_view_rev2.json
```

## 3. Results: checker mutation on the corpus (verified)

| Version | Mutants | Killed (weaker / stronger) | Survived | FIELD survivors (executed by) | Line-level survivors never executed | Line-level survivors executed |
|---|---|---|---|---|---|---|
| earlgrey | 86 | 43 (30 / 13) | 43 | 7 (555 traces) | 10 of 36 | 26 |
| master | 79 | 35 (22 / 13) | 44 | 6 (1,307 traces) | 22 of 38 | 16 |

Files: `results/e12/cm_<v>.jsonl`, `results/e12/cov_<v>.json`.

1. **Controls.** `CTRL-allfields`, `CTRL-noerror-251` (earlgrey) and `CTRL-noerror-384` (master)
   are KILLED in the weaker direction.
2. **Coverage and kills.** Every killed line-level mutant is executed by at least one trace
   (earlgrey 40 of 40, master 31 of 31).
3. **Item fields.** On earlgrey all seven single-field mutants survive. On master six survive and
   `FIELD-phase` is KILLED in the weaker direction. Removing `period`, `duty_cycle`, `active_cnt`
   or `inactive_cnt` alone changes no verdict on either version; removing the three duty fields
   together does (`FIELD-dutygroup` KILLED on both). Mechanism, by reading: both monitors set
   `period = active + inactive` (earlgrey `pwm_monitor.sv:54`, master `:96`) and both scoreboards
   set `inactive = period - active` (earlgrey `pwm_scoreboard.sv:433`, master `:585`), so any one
   of the three counts is determined by the other two, and `duty_cycle` is a function of them;
   earlgrey in addition compares only at equal period (`:248-249`). Hypotheses of equivalence on
   this harness, by reading (`docs/AUDIT_E12.md`, claim 9): `monitor_id` is the channel on both
   sides and the replay drives channel 0 only; `invert` reaches the scoreboard and the monitor
   from the same write; the earlgrey expected and observed `phase` are both functions of the
   period. Test that decides each: a replay with a second channel, a mismatched `invert` write,
   and a phase-shifted trace at equal period.
4. **Executed survivors, earlgrey (26).** 22 lie in the heartbeat branch of `generate_exp_item`
   (`:306-389`). Four do not: `ROR-280` (the `dc_mod` assignment before the mode case),
   `SDL-293` and `SDL-297` (standard blink, `:285-305`), `SDL-438` (`item.monitor_id`).
5. **Executed survivors, master (16).** `SDL-392` (non-blink branch of `compare_trans`),
   `SDL-401`, `SDL-405`, `ROR-515` (counters and a `uvm_info` argument that feed only a log
   message: equivalent by construction, verified by reading `:401-408`, `:514-515`), `ROR-440`,
   `ROR-452`, `SDL-453`, `ROR-457`, `ROR-467`, `ROR-477`, `SDL-478` (heartbeat), `SDL-524`,
   `ROR-535`, `ROR-544`, `SDL-587`, `SDL-597`. The channel-reset block `:412-429` is never
   executed by the corpus.

## 4. Results: sampled survivors on long and on faulty traces (verified)

| Version | Survivor | Long oracle-clean traces | Faulty long traces |
|---|---|---|---|
| earlgrey | `SDL-333` | KILLED (stronger) | not run |
| earlgrey | `ROR-340` | KILLED (stronger) | not run |
| earlgrey | `ROR-374` | KILLED (stronger) | not run |
| earlgrey | `SDL-367` | SURVIVED | KILLED, weaker (38 traces) |
| earlgrey | `SDL-375` | SURVIVED | KILLED, weaker (20 traces) |
| earlgrey | `SDL-335`, `SDL-342`, `SDL-368` | SURVIVED | SURVIVED |
| master | `SDL-453`, `ROR-452`, `SDL-478`, `ROR-477`, `ROR-467` | KILLED (stronger) | not run |
| master | `SDL-392` | not executed by the long traces | not executed by the heartbeat traces |

On the long traces every unmutated replay is `ACCEPT` (earlgrey 99 to 155 items compared, master
240 to 244). On the faulty traces the unmutated checker accepts 202 of 296 (earlgrey) and 6 of 296
(master). Files: `results/e12/deep_heartbeat.txt`, `results/e12/faulty_heartbeat.txt`.

Reading:

1. A stronger-direction kill on an oracle-clean trace shows that the statement is part of the
   prediction the checker needs in order not to raise a false alarm: the mutant is not equivalent,
   and the pilot corpus contains no trace on which it changes a verdict. Eight of the 13 sampled
   heartbeat survivors are in this case. It does not show that the statement contributes to
   detecting a design fault.
2. A weaker-direction kill on a faulty trace shows that the statement contributes to detecting a
   fault: `SDL-367` and `SDL-375` (earlgrey, the `blink_state = CycleA` assignments of the
   reversal) are in this case. Revision 1's hypothesis that the remaining survivors are equivalent
   is refuted for these two.
3. Cause of survival on the corpus: not established. Revision 1 attributed it to small `X` and
   short traces in the settle-window regions of E05; that is withdrawn. The corpus holds 288 of
   534 earlgrey and 370 of 624 master heartbeat traces with `X >= 4`, up to 2,500 cycles, and the
   reversal statement `SDL-333` is executed by 48 corpus traces (`docs/AUDIT_E12.md`, Section 6.2).
   Hypotheses: too few compared items after a reversal (the corpus traces compare 39 to 67 items
   against 99 to 244 on the long traces), and early rejection (244 master `X >= 4` heartbeat
   traces are rejected after one compared item). Test that decides it: replay the sampled mutants
   on corpus configurations lengthened to 4,000 cycles, with all other parameters unchanged.
4. `SDL-335`, `SDL-342`, `SDL-368` (the settle re-arm at a reversal) survive on both trace sets:
   unclassified. `SDL-392` is outside the heartbeat path; its survival on these traces says nothing.
5. The 202 earlgrey faulty traces the unmodified checker accepts are candidates only: no oracle
   verdict and no baseline-clean check (L8) were run on them.

## 5. Results: the design-mutant corpus as a mutation tool would read it (unaudited data)

Per mutant, over the non-excluded runs of `runs.jsonl.gz`, in this order of precedence
(`tools/checker_mut/design_mutation_view.py`, revision 2; `results/e12/design_mutation_view_rev2.json`):
not activated (every run equals the unmutated design); detected (some run rejected by the real
classes); bench time-out (the bench ends by time-out, which a tool running the bench reports as a
failing test); escape (a spec-violating run that is accepted with items); no item only (accepted
runs in which the monitor saw nothing, `INVALID` under L16); sequence not producible; no violation
(`agreed_legal` or `m_subbeat` only).

| Campaign | Mutants | Not activated | Detected | Bench time-out | Escape | No item only | Seq. not producible | No violation | Excluded |
|---|---|---|---|---|---|---|---|---|---|
| pattgen_eg_src | 268 | 93 | 67 | 66 | 19 | 0 | 11 | 7 | 5 |
| pattgen_eg_yosys | 301 | 107 | 97 | 63 | 16 | 0 | 10 | 5 | 3 |
| pattgen_master_src | 267 | 93 | 68 | 66 | 17 | 0 | 11 | 7 | 5 |
| pattgen_master_yosys | 301 | 108 | 98 | 66 | 11 | 0 | 9 | 7 | 2 |
| pwm_eg_src | 346 | 106 | 148 | 0 | 81 | 8 | 0 | 3 | 0 |
| pwm_eg_yosys | 301 | 146 | 105 | 0 | 48 | 2 | 0 | 0 | 0 |
| pwm_master_src | 345 | 85 | 228 | 0 | 21 | 4 | 0 | 5 | 2 |
| pwm_master_yosys | 301 | 140 | 140 | 0 | 14 | 5 | 0 | 1 | 1 |

Over the four PATTGEN campaigns a tool that runs the bench reports 130 mutants as not detected:
63 escapes, 41 whose sequence the bench cannot produce, and 26 whose every activated run is legal
under the oracle. Over the four PWM campaigns it reports 192: 164 escapes, 19 resting only on
replays in which the monitor saw nothing, and 9 legal. These counts agree with the auditor's
re-classification (`docs/AUDIT_E12.md`, Section 7). They depend on the pilot's mutant sampling and
its revision 3 labels, both unaudited; no claim is made from them (audit, Section 11, item 4).

## 6. What is and is not claimed

1. Claimed, within `docs/AUDIT_E12.md`, Section 11: the survival counts of Section 3 on this
   corpus; the redundancy of the single duty fields with the mechanism of Section 3, item 3; that 8
   of 13 author-chosen heartbeat survivors are not equivalent (stronger kills on oracle-clean long
   traces); that 2 further survivors contribute to fault detection (weaker kills on faulty traces;
   not audited).
2. Not claimed: that any survivor is a checker defect; a cause of survival on the corpus;
   unguided discovery (L10); any rate of Section 5.

## 7. Open items

1. A re-audit of this revision (L6), including Section 4, items 2 and 4, which no audit has seen.
2. The deciding test of Section 4, item 3 (cause of survival on the corpus).
3. The tests of Section 3, item 3 (`monitor_id`, `invert`, earlgrey `phase`).
4. `SDL-335`, `SDL-342`, `SDL-368`; the unsampled executed survivors (earlgrey 18, master 10).
5. The split of the baseline `ACCEPT` counts by items observed (audit correction 14).
6. Oracle and baseline checks of the 202 accepted earlgrey faulty traces (Section 4, item 5).
7. The same procedure on PATTGEN, SPI Host and CSRNG.

## 8. Corrections to revision 1

| # | Audit correction | Revision 1 | Revision 2 |
|---|---|---|---|
| 1 | 1 | FIELD survivors counted as "never executed" | Executed by 555 and 1,307 traces; own column (Section 3) |
| 2 | 2 | "Every single-field FIELD mutant survives on both versions" | Master `FIELD-phase` KILLED (Section 3, item 3) |
| 3 | 3 | Mechanism: the period guard `:248-249`, "verified by the group mutant" | `period = active + inactive` in the monitors and `inactive = period - active` in the scoreboards; the guard is an additional earlgrey reason |
| 4 | 4 | `phase`, `invert`, `monitor_id`: "mechanism not established" | Reading-level hypotheses with deciding tests |
| 5 | 5 | Earlgrey executed survivors "lie in the heartbeat branch `:280-378`"; master list incomplete and including `:412-429` | 22 of 26 in `:306-389`, four named outside; all 16 master survivors listed; `:412-429` never executed |
| 6 | 6 | ROR "inverts one relational operator"; SDL "deletes one assignment" | Operators as implemented (Section 2) |
| 7 | 7 | Cause: small `X`, short traces, E05 settle-window regions | Withdrawn; corpus numbers; hypotheses with a test (Section 4, item 3) |
| 8 | 8 | "A property of the corpus, not of the checker" | What a stronger kill shows and does not show; selection of the sample stated |
| 9 | 9 | "Conforming RTL" | Oracle-clean under the pilot's rule, with the per-set verdicts (Section 2) |
| 10 | 10 | `SDL-392` in the heartbeat sample | Not executed by the long traces; outside the heartbeat path |
| 11 | 11 | Section 5: "310 of 391 ... no spec-violating run"; "183 of 192" | Tool fixed; new categories; 26 against 63 (PATTGEN); no claim |
| 12 | 12 | Kill rule without direction semantics | Direction of the first differing trace; `TIMEOUT` and `HARNESS_ERROR` would count |
| 13 | 13 | One fixed build directory | One work directory per calling process |
| 14 | 14 | `ACCEPT` counts not split | Open (Section 7, item 5) |
| 15 | 15 | Output paths unstated | Stated (Section 2) |
| 16 | 16 | `faulty_heartbeat.py` run not recorded | Recorded (Section 4) |
