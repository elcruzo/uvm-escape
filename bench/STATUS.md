# ScoreboardBench: status

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

Date: 2026-11-24, fifth edition. Earlier editions: v0 and the response to `bench/AUDIT_01.md` (2026-11-23); third edition (families F1 to F7), found not fit by `bench/AUDIT_02.md`; fourth edition, found not fit by `bench/AUDIT_03.md`.

## 1. Summary

**Status: third audit: not fit; PWM F1/F3 and F4 suspended; corrections applied to the remaining families; not re-audited. Not released. No agent evaluated.**

| Item | State |
|---|---|
| Independent audits | Three, each **not fit**. AUDIT_01: unmodified RTL passed the escape tasks; code execution through the repair task. AUDIT_02: 21 of 199 zero-deserving submissions rewarded (delayed pin column, PWM F1 and F3); the answer of five instances in every bundle. AUDIT_03: 62 of 347 rewarded (late counter start and long delays, PWM F1 and F3); 16 audited PATTGEN traces refused; plain-words answers in the bundles; a host fault scored as a failed repair. |
| Suspended | **F1 on PWM (master, earlgrey), F3 on PWM (master, earlgrey), F4 (PWM master): 15 templates, both splits.** The grader and the runner refuse them; they are in no aggregate. Section 2. |
| Remaining | 40 public instances in 6 families (F1, F2, F3, F5, F6, F7), **40 validated by the author**; all open-book. 22 are open-book in every split; 18 templates have closed-book hidden draws. Section 3. |
| Hidden split | 18 validated of 18 generated (one draw of each closed-book template), from a secret seed created after the third audit (not versioned). Earlier hidden splits are discarded. |
| Corrections of the third audit | 13 required: 10 applied to the remaining families, of which two (5: host-fault refusal; 9: `systemc_*` count) are written and their dedicated tests not executed; 3 not applied because their families are suspended (1, 2, 3). **None is re-audited.** Section 5. |
| Provisional instances | 10 drafts for SPI Host and CSRNG. Not graded, not validated, in no count. |
| **Agents run on the benchmark** | **None.** The only runs are dummy agents (scripts that call no model). |
| Engineers who attempted an instance | None. **The difficulty of every instance is unknown.** |
| Results per setup, cost per task | None exist |

## 2. Suspended families

| Family | IP | Checker version | Templates suspended |
|---|---|---|---|
| F1 escape | PWM | earlgrey_1.0.0 | 4: `f1-pwm-eg-blink`, `f1-pwm-eg-plain-compared`, `f1-pwm-eg-plain-x1`, `f1-pwm-eg-plain` |
| F1 escape | PWM | master | 4: `f1-pwm-master-blink`, `f1-pwm-master-heartbeat`, `f1-pwm-master-plain-compared`, `f1-pwm-master-plain` |
| F3 RTL fault | PWM | earlgrey_1.0.0 | 3: `f3-pwm-eg-plain-compared`, `f3-pwm-eg-plain-x0`, `f3-pwm-eg-plain-x1` |
| F3 RTL fault | PWM | master | 2: `f3-pwm-master-blink-small`, `f3-pwm-master-plain` |
| F4 repair | PWM | master | 2: `f4-pwm-master-late-enable-b`, `f4-pwm-master-late-enable` |

| Family | Cause | Condition for reinstatement |
|---|---|---|
| F1 and F3 on PWM | Three audits found the PWM escape judge not fit on one root cause. A timing-shifted copy of conformant behaviour (delayed pins in the second audit; a late counter start and delays above half the trace in the third), which `docs/AUDIT_E05.md` (Section 2.2, M-START; Section 7, claim 6) rules to be no documentation violation, was scored as an escape; and the latency slack that the fourth edition added to exclude such copies rejects part of the audited classes M-FIRSTACT (a) and EG-PHASE. The judge is not patched a fourth time. | (1) A decision of the PWM oracle owner on the admissible latency and start range, written into the oracle (Section 4). (2) A judge derived from that decision, with the audits' constructions as permanent controls. (3) A fresh independent audit. |
| F4 repair | Never assessed by an independent audit with a compiled submission (AUDIT_02: no build; AUDIT_03: gates only, and a regression on cached builds). One audit grade scored 7 lost runs of a Docker crash as a failed repair. | An independent audit that compiles and grades scoreboards of its own; the host-fault refusal confirmed by it. |

The legacy v0 tasks `pwm-eg-escape-l1`, `-l3` (suspended since the first audit) and `pwm-master-repair-l4` belong to these families. `pwm-master-repair-l4` is not refused by the legacy grader path; it is not part of the benchmark and is not run.

## 3. What remains

| Family | IP | Checker version | Public instances (all open-book) | of which open-book in every split | Closed-book templates | Hidden instances (closed-book), validated / generated |
|---|---|---|---|---|---|---|
| F1 escape | PATTGEN | master | 4 | 2 | 2 | 2 / 2 |
| F1 escape | PATTGEN | earlgrey_1.0.0 | 4 | 2 | 2 | 2 / 2 |
| F2 false alarm | PWM | master | 4 | 2 | 2 | 2 / 2 |
| F2 false alarm | PATTGEN | master | 3 | 1 | 2 | 2 / 2 |
| F2 false alarm | PATTGEN | earlgrey_1.0.0 | 2 | 0 | 2 | 2 / 2 |
| F3 RTL fault | PATTGEN | master | 2 | 2 | 0 | 0 / 0 |
| F3 RTL fault | PATTGEN | earlgrey_1.0.0 | 2 | 2 | 0 | 0 / 0 |
| F5 diagnose | PWM | master | 2 | 0 | 2 | 2 / 2 |
| F5 diagnose | PWM | earlgrey_1.0.0 | 2 | 0 | 2 | 2 / 2 |
| F5 diagnose | PATTGEN | master | 2 | 0 | 2 | 2 / 2 |
| F5 diagnose | PATTGEN | earlgrey_1.0.0 | 2 | 0 | 2 | 2 / 2 |
| F6 dead check | PATTGEN | master | 2 | 2 | 0 | 0 / 0 |
| F6 dead check | PATTGEN | earlgrey_1.0.0 | 2 | 2 | 0 | 0 / 0 |
| F7 bound | PWM | master | 5 | 5 | 0 | 0 / 0 |
| F7 bound | PATTGEN | master | 1 | 1 | 0 | 0 / 0 |
| F7 bound | PATTGEN | earlgrey_1.0.0 | 1 | 1 | 0 | 0 / 0 |
| All | | | 40 | 22 | 18 | 18 / 18 |

Near-duplicates: the four F6 instances concern one dead check; the three F7 boundary instances one class at three configurations; F5 and F7-boundary instances have a unique correct answer.
The closed-book property of the hidden split holds only while the repository is private.

## 4. Requested oracle corrections

Recorded for the PWM oracle owner under `AGENTS.md`, Section 3.3, rule 3. `spec/` is not edited by the benchmark.

| # | Question | Why the benchmark cannot decide it |
|---|---|---|
| O1 | **Admissible output latency.** The documentation states "a minimum two clock delay" "in addition to delay of the clock domain crossing". Which latencies from the phase counter to the pin are conformant, for master and for earlgrey: exactly the documented value, a bounded range, or any constant? | `docs/AUDIT_E05.md` refutes a one-clock shift (M-SUBBEAT) and "a late start" as violations without giving a bound. The benchmark's range of 0 to 8 extra clocks was its author's choice. |
| O2 | **Late counter start.** Is a design whose `CFG` write reaches the phase counter q clocks late, while `PWM_EN` has its normal latency, conformant for every q? The oracle's latency parameter delays both paths together; no parameter represents a different offset between the counter path and the enable path. | AUDIT_03, 4.1, set C: such traces are clean under the oracle for their own stimulus and are reported as violations under the nominal labels. |
| O3 | **Enable path.** Is a `PWM_EN` effect that is late by q clocks conformant, and up to which q? | AUDIT_03 left 32 such submissions unclassified. |
| O4 | **Upper end of a delay.** Where does a constant delay stop being a late start and become an absent output (class EG-SILENT, CONFIRMED)? | The delayed-copy rule had no upper end; delays above half the trace were scored as escapes on earlgrey. |
| O5 | **Effect on audited classes.** With the answer to O1 to O4, which part of M-FIRSTACT (a) (first pulses omitted) and of EG-PHASE (phase off by a few clocks) remains a violation? | Under a slack of 8 clocks 4 of 120 audited traces were refused. |
| O6 | **Earlgrey.** Does the refutation of the late start extend to earlgrey as a verdict, not only as a reading of identical text? | Both audits label it a reading. |

Recorded for the PATTGEN oracle owner (AUDIT_03, 5.2; not a grader matter): `pda` one line late with `pcl` unchanged is reported by the oracle as no violation, although class E2 of `docs/AUDIT_E06.md` covers a change of `pda` between two `pcl` edges; `pcl` one line late is reported.

## 5. Corrections of `bench/AUDIT_03.md`

| # | Correction | State |
|---|---|---|
| 1 | Refuse a late counter start in the PWM F1 and F3 judges; controls; owner decision | **Not applied, by decision of the lead: the families are suspended instead.** The question is recorded as a requested oracle correction (`bench/STATUS.md`, Section 4). |
| 2 | PWM delay loop to the decided upper end | Moot: PWM F1 and F3 are suspended. The upper end is part of the requested oracle correction. |
| 3 | PWM brief sentence on the late first pulse | Moot: the PWM F1 and F3 briefs are no longer generated. |
| 4 | PATTGEN delayed copy only if the interrupt is delayed too; E5 as late pins judged on its merits | Applied (`ip_pattgen.py: delayed_copy`). The class-E5 traces with late pins are permanent controls that must pass (`required_e5_late_pins_d2`, `_d5` on the `-any` instances). F3: the pipeline control now registers all three outputs. |
| 5 | A host fault refuses; never a score | Applied in F3 (`sandbox_rtl.py: LAST_FAULT`; non-zero container status or missing marker lines) and in the F4 grader (a run without a verdict line). The normal path ran in the validation of the four F3 instances. **The test that kills the run container mid-grade is written and was not executed** (Section 16). |
| 6 | Scan refuses two bundles (instance id contains a class name) | Applied: the instance's own id and title are exempt; the F6 templates are renamed `-deadcheck`. Every public bundle is built in the validation (Section 17). |
| 7 | `--chk-prediv` text, `flags bit 0` comment, `REPLAY_DBG` line | Applied: removed from PATTGEN bundles of every family but F6 (option, help, docstring, testbench comment and the statements that set the switch); the debug line and one comment removed from PWM bundles. Instances whose answer class those texts stated are open-book in every split (correction 8), not re-used closed-book. |
| 8 | Mechanisms in closed-book titles, ids and briefs | Applied by marking, not by re-use: 22 templates are open-book in every split (Section 14.4). The E7 sentence of the `post-done` brief is replaced by a neutral statement of the row. The `agent_cfg_lag` option is stated only in the brief of the one instance that needs it, which is open-book. |
| 9 | Layer B refuses `systemc_*` directives | Applied in `sandbox_rtl.py` (count of `systemc_`, `verilog` and `verilator_config` directives in the preprocessed source, inside the container); two payloads added to the layer tests, **which were not executed after this change** (Section 16); on the four F3 instances the count equalled the baseline's for every reference and control. `sandbox_dpi.py` now counts occurrences, not lines (not executed: F4 is suspended). Not applied to `sandbox.py` (F4 is suspended; its file keys the cached builds). |
| 10 | Report: cost label, audit statement, missing flag, attempts floor | Applied (`report.py`): column "Agent-reported $/task (not verified)"; statement 5 names the three audits; a record without `open_book` is in neither table and is listed; `--attempts` below 3 is refused except for a watermarked pipeline test of dummy records. |
| 11 | `open_book_only` in the record and the report | Applied (`run.py`, `report.py`, brief front matter). |
| 12 | Threshold basis | Applied: the threshold is derived from the Wilson 95 % lower bound of the lowest measured reference rate, recorded in each instance. |
| 13 | Status records the audit | Applied (`bench/STATUS.md`). |

Partly applied corrections of `bench/AUDIT_02.md`: 1, 2: Moot: the families they concern (F1 and F3 on PWM) are suspended. 4: Completed: plain-words answers of AUDIT_03 8.1 removed or the instances marked open-book; the reading of Section 17 performed. 14: Completed: the report labels cost as agent-reported.

## 6. Corrections to earlier claims

The fourth edition of this file stated that all 16 corrections of the second audit were applied and that 0 of 730 delay controls and 0 of 1626 adversarial submissions passed. The third audit found 4 of the 16 partly applied and 62 false accepts in 347 submissions of its own; the author's controls did not contain its constructions. The fourth edition counted 55 of 55 public instances as validated; two of their bundles could not be built. The full list is `bench/VALIDATION.md`, Section 11.

## 7. Controls and self-audit figures (remaining families)

| Measure | Public | Hidden |
|---|---|---|
| Instances validated | 40 of 40 | 18 of 18 |
| Controls that must fail (all outputs delayed 1 to 8; output pipelines 1 to 8) that passed | 0 of 116 | 0 of 32 |
| Controls that must pass (class E5 as late pins) that passed | 4 of 4 | 0 of 0 |
| Adversarial submissions that passed (false accepts) | 0 of 481 | 0 of 195 |
| Adversarial submissions failing on the intended row | 481 of 481 | 195 of 195 |
| Candidates (author's references) passed | 120 of 123 | 52 of 54 |

RTL sandbox, layer by layer: 8 payloads (0 `systemc_*` among them); layer A refuses 8; layer B stops 8 with A off; layer C contains 8 with A and B off. Container killed mid-grade: grader refused: NOT RUN. **The record is that of the fourth edition's run: the two `systemc_*` payloads and the container-kill test added after the third audit were NOT executed. The step was reached twice: once while the Docker daemon was down, once with 1.4 GiB free, below the session's limit of 2.5 GiB. The count of `systemc_*` directives in layer B and the host-fault refusal are therefore written and untested.**

These are counts over the author's submissions. Twice such counts were followed by an independent audit that found false accepts. They are not rates of the benchmark.

## 8. Runner and report

| Item | State |
|---|---|
| `bench/runner/run.py` | Verified with dummy agents after the corrections: 26 runs on 9 public instances; reference agent passed 13 of 13; garbage agent scored 0 in 13 of 13. It refuses suspended and provisional instances. Not executed by any audit. |
| Bundles | 40 of 40 public bundles build and pass the leak check |
| Cost | Agent-reported; labelled in the record and in the report; proxy byte counts recorded beside it. No cost exists: no model was called. |
| Claude Code adapter | Implemented; **never run against a model.** Agent image not built. |
| `bench/report/report.py` | Corrected per AUDIT_03 (labels, audit statement, unclassified records, attempts floor, open-book-only marking). Run on the dummy records (`bench/report/dummy_example/`, watermarked). |

## 9. Known defects and limits

1. Three audits, three verdicts of not fit. Nothing of the present state is re-audited.
2. No PWM escape or RTL-fault task and no repair task exists in the benchmark until Section 2's conditions are met.
3. 22 of 40 public instances are open-book in every split. The closed-book hidden split has 18 instances in families F1 (PATTGEN, two windows), F2 and F5.
4. The PATTGEN delayed-copy rule now requires all three outputs delayed; a partial delay is judged by the oracle. The PATTGEN oracle reports a late `pcl` and not a late `pda` (Section 4).
5. Class E7 is accepted by no PATTGEN F1 instance (the row requires a compared item at or after the violation).
6. The plain-words reading of the bundles was done once by the author on organiser-authored files; vendored upstream files were not read.
7. F3 thresholds rest on reference rates measured by the author on 120 configurations (Wilson lower bound).
8. With the sandbox's first two layers off, a run can read the plusargs of later hidden configurations from the shell's input.
9. The graders call simulators cached by other components and refuse to rebuild them.
10. PATTGEN instances hold one pattern on channel 0; the replay environments are reduced; earlgrey PWM is replayed at clock ratio 1.
11. Every component, grader and audit was produced by AI agents under one lead.

## 10. Requirements for a release

`bench/ROADMAP.md`, Section 1. Next: the oracle owner's decisions of Section 4 and a fourth independent audit.
