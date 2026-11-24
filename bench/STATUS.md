# ScoreboardBench: status

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

Date: 2026-11-24, fourth edition. Earlier editions: 2026-11-23 (v0 and the response to `bench/AUDIT_01.md`);
2026-11-24, third edition (families F1 to F7), which `bench/AUDIT_02.md` found not fit.

## 1. Summary

**Second audit: not fit; corrections applied; not re-audited. Not released. No agent evaluated.**

| Item | State |
|---|---|
| Independent audits | Two. `bench/AUDIT_01.md` (2026-11-23, first graders): not fit. `bench/AUDIT_02.md` (2026-11-24, expanded graders and runner): **not fit overall**: 21 of 199 auditor submissions that deserved no reward received full reward (a uniformly delayed copy of the RTL output graded as an escape, F1 and F3 on PWM); the answer of five instances stood in every bundle (`docs/GLOSSARY.md`). |
| Corrections of the second audit | 16 required; 16 applied (Section 3); one has an open part (the oracle owner's decision on the admissible latency range). **None is re-audited.** |
| Not assessed by the second audit | **F4 (repair): no build was run. F3 on PWM master and F3 on PATTGEN: no auditor submission. The RTL sandbox beyond its first layer, the hidden split, network mode `proxy`, the Claude Code adapter, the report generator, the legacy v0 tasks.** These parts are unaudited in their present form. The sandbox layers were since tested by the author (Section 5), which is not an audit. |
| Task families | 7 (F1 escape, F2 false alarm, F3 RTL fault, F4 repair, F5 diagnose, F6 dead check, F7 bound) |
| Public instances | 55 generated, **55 validated by the author** (`bench/instances/public/`); all open-book |
| Open-book in every split | 11 of the public instances (five PWM F7, two plain F2 PWM, four F6): their answers are public; they are never a closed-book measurement and are not drawn into the hidden split |
| Hidden instances | 44 validated of 44 generated (44 templates, one draw each), with a secret seed created on 2026-11-24 after the audit (not versioned). The earlier hidden split is discarded. |
| Instances withdrawn | From the hidden split: the 11 draws of the open-book-only templates. From the public split: none; every public instance was regenerated and holds against the delay controls. |
| Provisional instances | 10 drafts for SPI Host and CSRNG. Not graded, not validated, in no count. |
| **Agents run on the benchmark** | **None.** The only runs are dummy agents (scripts that call no model). |
| Engineers who attempted an instance | None. **The difficulty of every instance is unknown.** |
| Results per setup, cost per task | None exist |

## 2. Corrections to earlier claims

The third edition of this file stated a false-accept rate of 0 / 484 on each split. **That figure
was over the author's adversarial submissions and did not include delayed copies of the baseline.**
The independent audit found 21 false accepts in 199 submissions of its own. The full list of
corrected statements is `bench/VALIDATION.md`, Section 11 (ten items: the false-accept figure; the
one-clock latency set; the start pulse taken from the submitted core; the glossary in every
bundle; the hidden split of answered templates; the nonce statement; the untested sandbox layers;
the F2 blink and heartbeat instances; agent-reported cost; two reference mutants).

## 3. The 16 corrections of `bench/AUDIT_02.md`

| # | Correction | State |
|---|---|---|
| 1 | Delayed copy of the RTL output is no violation (F1 PWM); permanent controls; owner decision on latency | Applied (latency slack 8 clocks in every parameter set; delayed-copy test for any constant delay; controls on every instance). **Open:** the oracle owner's decision. |
| 2 | The same in the F3 judge; two-flop pipeline as control | Applied; pipelines of depth 1 to 8 on every F3 instance |
| 3 | `start_cntr` from the wrapper, not the submitted core | Applied in the sandbox build through the wrapper's `START_CNTR_PATH` hook. `rtl_harness/pwm_rtl_wrap.sv` itself is not edited: it is not owned by the benchmark. |
| 4 | Glossary out of the bundle; leak check extended | Applied; bench-local glossary; systematic scan; the old bundle is detected |
| 5 | Five PWM F7 instances open-book or withdrawn | Applied: open-book in every split, withdrawn from the hidden split; also the two plain F2 PWM and the four F6 templates |
| 6 | Integral JSON numbers | Applied |
| 7 | Case of requirement ids; base name of `file`; byte-order mark | Applied |
| 8 | F6 call site | Applied; declaration of the switch also accepted |
| 9 | Parameter sets stated in the PWM briefs | Applied |
| 10 | Larger K or thresholds from a confidence bound | Applied: K = 32; threshold from the 95 % lower binomial bound at the lowest measured reference rate, recorded in each instance |
| 11 | F2 blink and heartbeat | Applied: late-enable region excluded (pulse period 2, gap at most 14) |
| 12 | Nonce statement and transport | Applied: standard input; statement corrected |
| 13 | Layer-by-layer sandbox tests, DPI | Applied and executed (Section 5). Finding: layer B of `sandbox.py` does not stop a DPI import; gate added to F4 |
| 14 | Cost agent-reported; proxy bytes; `finally` | Applied |
| 15 | Grader result never returned to an agent | Stated (`bench/runner/README.md`, Section 2; `bench/DESIGN.md`, Section 17) |
| 16 | Status records the audit | This file |

## 4. Validated instances by IP and version (public split)

Validated / generated. "Validated": at least two valid reference submissions pass and at least
four adversarial submissions fail on the intended row, all written by the benchmark's author, the
delay controls of Section 5 included.

| IP | Checker version | F1 | F2 | F3 | F4 | F5 | F6 | F7 | Total |
|---|---|---|---|---|---|---|---|---|---|
| PWM | master | 4 / 4 | 4 / 4 | 2 / 2 | 2 / 2 | 2 / 2 | - | 5 / 5 | 19 / 19 |
| PWM | earlgrey_1.0.0 | 4 / 4 | - | 3 / 3 | - | 2 / 2 | - | - | 9 / 9 |
| PATTGEN | master | 4 / 4 | 3 / 3 | 2 / 2 | - | 2 / 2 | 2 / 2 | 1 / 1 | 14 / 14 |
| PATTGEN | earlgrey_1.0.0 | 4 / 4 | 2 / 2 | 2 / 2 | - | 2 / 2 | 2 / 2 | 1 / 1 | 13 / 13 |
| All | | 16 / 16 | 9 / 9 | 9 / 9 | 2 / 2 | 8 / 8 | 4 / 4 | 7 / 7 | 55 / 55 |

Hidden split, validated / generated by IP and version: pattgen/eg: 11 / 11; pattgen/master: 12 / 12; pwm/eg: 9 / 9; pwm/master: 12 / 12.

Near-duplicates: the two F4 instances concern one defect class; the four F6 instances one dead
check; the three F7 boundary instances one class at three configurations.

## 5. Controls and self-audit figures

| Measure | Public | Hidden |
|---|---|---|
| Delay-control submissions (constant delays 1 to 8 and beyond of the unmodified output; pipelines of depth 1 to 8) that passed | 0 of 380 | 0 of 350 |
| All adversarial submissions that passed (false accepts) | 0 of 874 | 0 of 752 |
| Adversarial submissions failing on the intended row | 874 of 874 | 752 of 752 |
| Candidates (author's references) passed | 157 of 158 | 127 of 128 |

Sandbox for submitted RTL, tested layer by layer by the author: 8 payloads; layer A refuses
8; layer B stops 8 with A off; layer C contains 8 with A and B off
(`bench/VALIDATION.md`, Section 16).

These are counts over the author's submissions. The third edition's counts of the same kind were
followed by 21 false accepts of an independent auditor. They are not rates of the benchmark.

## 6. Runner and report

| Item | State |
|---|---|
| `bench/runner/run.py` | Audit: fit with listed corrections; corrections applied. Verified with dummy agents after the corrections: 26 runs on 9 public instances; reference agent passed 13 of 13; garbage agent scored 0 in 13 of 13. |
| Cost | Agent-reported; proxy byte counts recorded beside it. No cost exists: no model was called. |
| Claude Code adapter | Implemented; **never run against a model.** Agent image not built. |
| `bench/report/report.py` | Run on the dummy records (`bench/report/dummy_example/`, watermarked). Not assessed by the audit. |

## 7. Known defects and limits

1. Two audits, two verdicts of not fit. Nothing of the present state is re-audited.
2. The latency slack (8 clocks) and the delayed-copy rule are the author's reading of `docs/AUDIT_E05.md`; for earlgrey the extension rests on identical documentation text, not on a verdict of that audit. The oracle owner has not decided the range.
3. F4, F3 on PWM master and F3 on PATTGEN were not assessed by the second audit.
4. Every instance is a known-mechanism task; public instances are open-book; 11 templates are open-book in every split.
5. The hidden split is closed-book only while the repository is private: the templates, the reference builder and the public instance files name the mechanism behind each template.
6. The bundle scan finds formulas, names and citations; an answer stated in plain words is not found.
7. The graders call simulators cached by other components under `build/` and refuse to rebuild them; a rebuild of those changes verdicts without a change under `bench/`.
8. PATTGEN instances hold one pattern on channel 0; earlgrey PWM is replayed at clock ratio 1 (compared-item counts are upper bounds); class E7 is accepted by no PATTGEN F1 instance.
9. The legacy task `pwm-master-repair-l4` lacks the DPI gate; the legacy tasks were not assessed by the second audit.
10. Every component, grader and audit was produced by AI agents under one lead.

## 8. Requirements for a release

`bench/ROADMAP.md`, Section 1. The next step is a third independent audit.
