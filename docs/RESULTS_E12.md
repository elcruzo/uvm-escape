# E12: checker mutation of the PWM scoreboards, and the scale-pilot corpus read as a design-mutation tool would read it

Date: 2026-12-20. Revision 1. **Unaudited.** The corpus is the scale pilot's revision 3
(`../uvm-escape-data/pilot_v2_r3`, commit `e616213`), which is itself unaudited
(`AGENTS.md`, Section 7.2): no number of Section 5 is a source for any claim until that
revision is audited.

## 1. Objective

1. Measure which statements of the real PWM scoreboard and item classes no trace of a fixed
   corpus depends on (checker mutation: the checker is mutated, the design is not).
2. Separate, among the surviving mutants, logic the corpus never executes from logic it executes
   without any verdict depending on it.
3. Read the stored design-mutant corpus as Certitude or MCY would (activated, detected,
   non-detected) and set the oracle's reading beside it (open question Q20 of `MEMORY.md`).

## 2. Method

| Item | Content |
|---|---|
| Mutated sources | `artifacts/opentitan_pwm/<version>/dv/env/pwm_scoreboard.sv` from `compare_trans` to the end of the file; `pwm_monitor/pwm_item.sv` field macros. Copies under `build/cm/`; `artifacts/` is only read. |
| Operators | FIELD: add `UVM_NOCOMPARE` to one `uvm_field_int`. ROR: invert one relational operator of an `if` or a conditional expression. SDL: delete one assignment. One site per mutant. |
| Controls | `CTRL-allfields` (every field `UVM_NOCOMPARE`), `CTRL-noerror-<line>` (the mismatch `uvm_error` deleted), `FIELD-dutygroup` (duty cycle, active and inactive count together). |
| Corpus | Every distinct trace of the pilot's `pwm_<v>_{src,planted,yosys}` record directories, deduplicated by sha256: 1,149 (earlgrey), 1,403 (master). Unmutated verdicts: earlgrey 811 `ACCEPT`, 338 `REJECT`; master 494 `ACCEPT`, 909 `REJECT` (`results/e12/baseline_<v>.json`). |
| Replay | `harness/replay/replay.py` sources and write plan (`version_sources`, `plan_writes`), built per mutant by Verilator 5.054. |
| Kill rule | A mutant is KILLED when the verdict of some trace differs from the unmutated verdict: *weaker* when an unmutated `REJECT` becomes `ACCEPT`, *stronger* in the converse. Otherwise SURVIVED. A survivor is a statement on which no trace of this corpus depends; it is not by itself a checker defect. |
| Coverage | The unmutated replay built with `--coverage-line`, run on every trace; for each mutant the number of traces that execute its line (`cm.py cov`). |
| Deciding test | Six RTL traces per version, 4,000 cycles, heartbeat mode, `X` in {4, 7}, three `(Y, A, B)` triples, scenario v2 schedule (`tools/checker_mut/deep_heartbeat.py`); a sample of executed survivors rebuilt and replayed on them. |

Commands (repository root):

```
python3 tools/checker_mut/cm.py run --version eg     --corpus ../uvm-escape-data/pilot_v2_r3 --out build/cm_out
python3 tools/checker_mut/cm.py run --version master --corpus ../uvm-escape-data/pilot_v2_r3 --out build/cm_out
python3 tools/checker_mut/cm.py cov --version eg|master --corpus ../uvm-escape-data/pilot_v2_r3 --out build/cm_out
python3 tools/checker_mut/deep_heartbeat.py
python3 tools/checker_mut/design_mutation_view.py ../uvm-escape-data/pilot_v2_r3 --out build/dmv.json
```

## 3. Results: checker mutation (verified)

| Version | Mutants | Killed (weaker / stronger) | Survived | Survivors the corpus never executes | Survivors executed by at least one trace |
|---|---|---|---|---|---|
| earlgrey | 86 | 43 (30 / 13) | 43 | 10 of 36 line-level, plus 7 FIELD | 26 |
| master | 79 | 35 (22 / 13) | 44 | 22 of 38 line-level, plus 6 FIELD | 16 |

Files: `results/e12/cm_<v>.jsonl` (one line per mutant), `results/e12/cov_<v>.json`.

1. **Controls.** `CTRL-allfields`, `CTRL-noerror-251` (earlgrey) and `CTRL-noerror-384` (master)
   are KILLED in the weaker direction: the harness measures the real classes.
2. **Consistency of coverage and kills.** Every killed line-level mutant is executed by at least
   one trace (earlgrey 40 of 40, master 31 of 31).
3. **Single fields.** Every single-field FIELD mutant survives on both versions; `FIELD-dutygroup`
   is KILLED on both. Mechanism for `period`, `duty_cycle`, `active_cnt`, `inactive_cnt`: a
   comparison is made only when the periods are equal (earlgrey `pwm_scoreboard.sv:248-249`), and
   at equal period the three duty fields determine one another, so removing one of them changes
   no verdict (verified by the group mutant). `phase`, `invert` and `monitor_id` also survive
   singly; their mechanism is not established.
4. **Executed survivors.** The earlgrey survivors executed by the corpus lie in the heartbeat
   branch of `generate_exp_item` (`pwm_scoreboard.sv:280-378`): direction reversal, settle
   re-arm, sub-cycle reset. The master survivors lie in the corresponding branch (`:440-478`), the
   reset of the channel state (`:412-429`, never executed) and three statements that only count or
   log (`:401`, `:405`, `:515`; equivalent by construction).

## 4. Results: the deciding test (verified)

On the six long heartbeat traces every unmutated replay is `ACCEPT` (earlgrey 99 to 155 items
compared, master 240 to 244). Rebuilt survivors (`results/e12/deep_heartbeat.txt`):

| Version | Sampled executed survivors | KILLED on the long traces | Still SURVIVED |
|---|---|---|---|
| earlgrey | 8 | 3: `SDL-333`, `ROR-340->=`, `ROR-374->=` | 5: `SDL-335`, `SDL-342`, `SDL-367`, `SDL-368`, `SDL-375` |
| master | 6 | 5: `SDL-453`, `ROR-452-<=`, `SDL-478`, `ROR-477->=`, `ROR-467-==` | 1: `SDL-392` |

Reading:

1. The heartbeat reversal logic is checked by the real classes when a trace compares items after
   a reversal. The pilot corpus does not: its heartbeat configurations draw small `X` and short
   traces, which fall in the settle-window regions already recorded by E05 (earlgrey
   EG-SETTLEWIN and EG-BLINKX0; master M-IGNORED, heartbeat `X <= 3`; `docs/RESULTS_E05.md`,
   class tables, rows 2a and 2b and row M-IGNORED; `docs/AUDIT_E05.md`, Section 2.4). Eight of the fourteen sampled survivors are
   therefore a property of the corpus, not of the checker.
2. The kills on the long traces are all in the stronger direction (an unmutated `ACCEPT` of
   conforming RTL becomes `REJECT`). A weaker-direction kill of the same lines needs faulty traces
   of the same depth; none were generated.
3. The six remaining survivors (`SDL-335`, `SDL-342`, `SDL-367`, `SDL-368`, `SDL-375`,
   `SDL-392`) are not classified. Hypothesis: each is equivalent on conforming traces, and the
   settle re-arm deletions (`SDL-335`, `SDL-342`, `SDL-368`) make the checker stronger only on
   traces that deviate within two items of a reversal. Test that decides it: the same replay on
   faulty long heartbeat traces with a deviation placed within two items after a reversal.

## 5. Results: the design-mutant corpus as a mutation tool would read it (unaudited data)

From `runs.jsonl.gz` of each campaign (`tools/checker_mut/design_mutation_view.py`,
`results/e12/design_mutation_view.json`). Per mutant: not activated (no run differs from the
unmutated design), detected (some run rejected by the real classes), non-detected with a
spec-violating run (an escape), non-detected with no violating run (behaviour the documentation
permits).

| Campaign | Mutants | Not activated | Detected | Non-detected, escape | Non-detected, no violation | Excluded |
|---|---|---|---|---|---|---|
| pattgen_eg_src | 268 | 93 | 67 | 25 | 78 | 5 |
| pattgen_eg_yosys | 301 | 107 | 97 | 18 | 76 | 3 |
| pattgen_master_src | 267 | 93 | 68 | 21 | 80 | 5 |
| pattgen_master_yosys | 301 | 108 | 98 | 17 | 76 | 2 |
| pwm_eg_src | 346 | 106 | 148 | 89 | 3 | 0 |
| pwm_eg_yosys | 301 | 146 | 105 | 50 | 0 | 0 |
| pwm_master_src | 345 | 85 | 228 | 25 | 5 | 2 |
| pwm_master_yosys | 301 | 140 | 140 | 19 | 1 | 1 |

On PATTGEN, 310 of the 391 non-detected mutants of the four campaigns produce no
spec-violating run: a design-mutation tool reports all 391 as testbench weaknesses, and the
oracle reads 81 of them as escapes. On PWM, 183 of 192 non-detected mutants have a
spec-violating run. These rates depend on the pilot's mutant sampling and on its revision 3
labels, both unaudited.

## 6. What is and is not claimed

1. Claimed (verified, Sections 3 and 4): on this corpus, the listed checker statements change no
   verdict; for eight of fourteen sampled executed survivors, six long heartbeat traces with
   `X >= 4` change a verdict.
2. Not claimed: that any survivor is a checker defect; that the method found a class not already
   recorded (the mechanism of Section 4 is that of E05, which the author of this document had
   read: no unguided discovery is claimed, `AGENTS.md`, L10); any rate of Section 5 beyond the
   unaudited corpus.

## 7. Open items

1. Independent audit of this document (`AGENTS.md`, L6).
2. Classification of the six unclassified survivors (Section 4, item 3) and of the unsampled
   executed survivors (earlgrey 18, master 10).
3. Mechanism of the surviving `phase`, `invert` and `monitor_id` FIELD mutants.
4. A corpus stratum of long heartbeat and blink traces with `X >= 4` for the scale campaign
   (a request to the scale agent; `tools/scale/` is closed to this author).
5. The same procedure on PATTGEN, SPI Host and CSRNG.
