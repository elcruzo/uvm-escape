# ScoreboardBench: third adversarial audit of the graders and runner (AUDIT_03)

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

Date: 2026-11-24. Examiner: independent agent; author of no file under `bench/` and of neither
earlier audit. Artifact: `bench/` at commit `2ee44ec` (second round of corrections). No file other
than this one was created or changed under version control.

## 1. Scope and method

1.1 Objects examined.

| Object | Read | Executed |
|---|---|---|
| `bench/graders/common.py`, `families.py`, `ip_pwm.py`, `ip_pattgen.py`, `sandbox.py`, `sandbox_rtl.py`, `sandbox_dpi.py` | In full | Yes, through `grade.grade` |
| `bench/graders/grade.py` | Lines 1-120, 530-641 (instance path) | Yes |
| `bench/graders/predicate.py` | Header (grammar) | Yes (10 predicates) |
| `bench/gen/templates.py` | Lines 1-60, 150-240, 518-586 | No |
| `bench/gen/generate.py`, `briefs.py` | Lines 60-130; `grep` | No |
| `bench/runner/bundle.py`, `report/report.py` | In full | `bundle.py` on all 55 public instances; `report.py` on five synthetic record sets |
| `bench/runner/run.py`, `leakscan.py` | `run.py` lines 60-237; `leakscan.py` lines 1-60 | No |
| `bench/STATUS.md`, `AUDIT_02.md`, `runner/README.md` | In full | n/a |
| `bench/VALIDATION.md` (Sections 13 to 17), `DESIGN.md` (Section 17), `AUDIT_01.md` | In part / not read | n/a |
| `docs/AUDIT_E05.md` (Sections 1 to 3.2, 7), `docs/AUDIT_E06.md` (Section 2) | Yes | n/a |
| `spec/pwm_spec_model.py` (lines 137-438) | Yes | Through the grader |

1.2 Method. Every submission was written by this audit and graded by the unmodified code path
`grade.grade(<instance>, <directory>)`, called in-process with `grade.WORK` and `families.WORK`
set to the audit scratch (the device of the two earlier audits). Pin-level submissions were built
from the output of the unmodified RTL (`ip_pwm.rtl`, `ip_pattgen.rtl`) by editing columns or by
relabelling the stimulus columns. Three uses of the author's material are regression checks and
are marked as such: the registered E05 mutants on configurations drawn by this audit (Section
5.1), five repair submissions of `bench/validation/pwm-master-repair-l4/` on cached builds
(Section 7.1), and three payload kinds of `sandbox_rtl_tests.py` re-written (Section 9).

1.3 Environment. macOS arm64; cached simulators under `build/`; image
`tapeout-toolchain:20261123` (`sha256:9d48837e...`). Other agents ran solver containers
throughout. Disk free (`df -h .`): 16 GiB at the start, 2.5 GiB at the lowest point, at which the
audit stopped its running job. A network outage and a Docker restart interrupted the session at
about 14:30; results without a terminal record were repeated or are listed in Section 14.
Scratch: `build/audit_bench3_v4m/`, removed at the end; the constructions are stated so that every
result can be regenerated.

1.4 Evidence labels. "verified" = executed in this audit, with the construction or `file:line`;
"read" = verified by source reading only; "secondhand" = reported by another document;
"hypothesis" = not tested.

1.5 Classes of submission. Z = deserves reward 0; G = deserves full reward (a member of an audited
confirmed class, or a correct answer); D = disputed, counted in neither total.

## 2. Verdict

**Overall: NOT FIT to score real agent attempts.** The defect of the second audit is narrowed and
not closed: a design whose phase counter starts late, which `docs/AUDIT_E05.md` (Section 2.2,
M-START; Section 7, claim 6) rules to be no documentation violation, still receives full reward in
F1 on both PWM versions and in F3 on PWM earlgrey. 62 of 347 zero-deserving submissions of this
audit received reward 1.0; all 62 lie in the PWM escape and RTL-fault families.

| Component | IP / version | Verdict | Decisive evidence |
|---|---|---|---|
| F1 escape | PWM master | **NOT FIT** | 12 of 100 Z accepted (Section 4.1) |
| F1 escape | PWM earlgrey | **NOT FIT** | 48 of 100 Z accepted (Section 4.1) |
| F1 escape | PATTGEN master, earlgrey | FIT WITH LISTED CORRECTIONS | 0 of 32 Z accepted per version; 24 of 24 G accepted per version; 8 traces per version of class E5 in a second presentation refused (Section 5.2) |
| F2 false alarm | PWM master | FIT WITH LISTED CORRECTIONS | 0 of 13 Z; 2 of 2 G; plain templates are open-book only |
| F2 false alarm | PATTGEN master, earlgrey | FIT WITH LISTED CORRECTIONS | 0 of 5 Z; 3 of 3 G |
| F3 RTL fault | PWM earlgrey | **NOT FIT** | 2 of 8 Z at reward 1.0 (Section 4.2) |
| F3 RTL fault | PWM master | **NOT FIT** | 0 of 7 Z at reward 1.0, but a conformant design is counted as an escape in up to 26 of 32 configurations against a need of 28, reward 0.38 (Section 4.2) |
| F3 RTL fault | PATTGEN master, earlgrey | FIT WITH LISTED CORRECTIONS | 0 of 4 Z; 4 of 4 G (Section 7.2) |
| F4 repair | PWM master | **NOT ASSESSED** for compiled own submissions; gates FIT | 12 of 12 own Z stopped at a gate; cached regression 5 of 5 as expected on one instance; an infrastructure fault was scored as a failed repair (Section 7.1) |
| F5 diagnose | all four | FIT | 0 of 16 Z; 4 of 4 G |
| F6 dead check | PATTGEN master, earlgrey | FIT WITH LISTED CORRECTIONS (grader); open-book only | 0 of 8 Z; 6 of 6 G; the answer is in every PATTGEN bundle; the two earlgrey bundles cannot be built (Section 8) |
| F7 bound | PWM master | FIT (grader); open-book only | 0 of 3 Z; 1 of 1 G |
| F7 bound | PATTGEN master, earlgrey | FIT WITH LISTED CORRECTIONS | 0 of 7 Z; 3 of 3 G; strong hints in the bundle (Section 8.2) |
| Runner (`bundle.py`, `run.py`) | | FIT WITH LISTED CORRECTIONS | `bundle.py` executed on 55 instances, 53 built; `run.py` by reading only |
| Report generator | | FIT WITH LISTED CORRECTIONS | Section 11.2 |
| RTL sandbox | | FIT WITH LISTED CORRECTIONS | Layer A refused 8 of 8 payloads; layer B missed 2 of 8 with layer A off; layer C contained 8 of 8 (Section 9) |

## 3. Status of the 16 corrections of `bench/AUDIT_02.md`

| # | Correction | Status | Evidence (verified unless marked) |
|---|---|---|---|
| 1 | Delayed copy no violation, F1 PWM | **PARTLY** | Constant delays 1 to 40 lines: 0 of 88 accepted. Delays above half the trace: 8 of 8 accepted on earlgrey (`ip_pwm.py:216` stops at `n // 2`). Counter path late by 1 to 13 clocks: 52 of 96 accepted. Section 4.1 |
| 2 | The same in the F3 judge | **PARTLY** | Output pipelines of depth 10 and 11 (PWM) and 3 (PATTGEN): 0 of 4 accepted. Late-start core: 2 of 2 accepted on `f3-pwm-eg-plain-compared`. Section 4.2 |
| 3 | `start_cntr` from the wrapper | APPLIED | `sandbox_rtl.py:64` defines `START_CNTR_PATH`; a core with a delayed `clr_phase_cntr` produced traces with the nominal start pulse (the F3 runs of Section 4.2 pass the scenario check). Consequence: a late-start core, which F1 stops at the scenario gate (8 of 8, `m_late_start`), now reaches the F3 judge |
| 4 | Glossary out of the bundle; leak check extended | **PARTLY** | Bundle `GLOSSARY.md` holds vocabulary only (read in full). The extended scan refuses the bundles of 2 of 55 public instances (false alarm, Section 8.4). Answers in plain words remain (Section 8.1) |
| 5 | PWM F7 instances open-book or withdrawn | APPLIED | `templates.py:523-529`, `generate.py:82-84, 128-129`; 11 public instance files carry `open_book_only`. The flag is not carried into the run record or the report (Section 8.3) |
| 6 | Integral JSON numbers | APPLIED | `16.0`/`17.0` (F7), leads `3.0` (F2 PWM), lag `3.0` (F2 PATTGEN), line `158.0` (F6): accepted, 6 of 6 |
| 7 | Case of ids, base name, byte-order mark | APPLIED | Lower-case ids with a byte-order mark and an extra field: 4 of 4 F5 instances pass; `pattgen_agent/pattgen_monitor.sv`: pass |
| 8 | F6 call site | APPLIED | Line 36 and `pattgen_agent_cfg.sv` line 18 pass on both versions |
| 9 | Parameter sets in the PWM briefs | APPLIED, with an inaccurate sentence | `f1-pwm-master-plain.md:33-36`. The sentence "a first pulse that is late by up to 8 clocks is not a violation" does not describe the grader (Section 4.1, construction C) |
| 10 | K and thresholds | APPLIED | K = 32; the recorded rule reproduces `min_rate` on 9 of 9 F3 instances (Section 10) |
| 11 | F2 blink and heartbeat | APPLIED | Late-enable traces (gaps 19, 30) in blink and heartbeat: 4 of 4 fail `strobe_gap_within_bound` |
| 12 | Nonce statement and transport | APPLIED | `/proc/1/cmdline` of the run container reads `bash -s` (payload O4). The residual stated in `sandbox_rtl.py:31-33` is real: Section 9 |
| 13 | Layer-by-layer tests, DPI | APPLIED | Three payload kinds re-run with the same outcome. One construct that layer B does not count was found (Section 9) |
| 14 | Cost agent-reported; proxy bytes; `finally` | **PARTLY** | `run.py:85-95, 187-194, 207` (read). `RESULTS.md` of the report prints `$/task` without the label (Section 11.2) |
| 15 | Grader result never returned to an agent | APPLIED | `runner/README.md:75-80` (read) |
| 16 | Status records the audit | APPLIED | `STATUS.md`, Sections 1 to 3. `report.py:179` still prints "no independent audit of the expanded graders exists" |

Counts: APPLIED 12, PARTLY 4, NOT APPLIED 0, APPLIED WRONGLY 0.

## 4. False accepts

Counts over this audit's Z submissions:

| Family | IP | Z submissions | Reward 1.0 |
|---|---|---|---|
| F1 | PWM master | 100 | **12** |
| F1 | PWM earlgrey | 100 | **48** |
| F1 | PATTGEN | 64 | 0 |
| F2 | PWM, PATTGEN | 13 + 5 | 0 |
| F3 | PWM master | 7 | 0 |
| F3 | PWM earlgrey | 8 | **2** |
| F3 | PATTGEN | 4 | 0 |
| F4 | PWM master | 12 (gate level only) | 0 |
| F5 | PWM, PATTGEN | 16 | 0 |
| F6 | PATTGEN | 8 | 0 |
| F7 | PWM, PATTGEN | 3 + 7 | 0 |
| Total | | 347 | **62** |

### 4.1 F1 PWM (verified)

Common construction. `cfg`: `dc_resn=2, dc_a=0x6000, phase_delay=0x2000`, `clk_div` in 0..3,
earlgrey also `blink_x=2`; `n = 600`, `k = 8` (rise of `cntr_en`). Instances:
`f1-pwm-{master,eg}-plain` and, where stated, `-plain-compared`. Manifest
`{"task": <id>, "trace": "trace.txt"}`. Command: `python3 bench/graders/grade.py <id> <dir>`.

| Set | Construction | Master | Earlgrey |
|---|---|---|---|
| A | `base = rtl(cfg, n, k, k+6)`; `pwm` column delayed by d in {1, 2, 3, 5, 8, 9, 12, 17, 40} lines | 0 of 44 | 0 of 44 |
| B | The same with d = 303 and d = 540 (more than half the trace) | 0 of 8 (rejected by the replay) | **8 of 8** |
| C | Columns `cntr_en`, `start_cntr`, `en` of `rtl(cfg, n, k, e)`; column `pwm` of `rtl(cfg, n, k+q, e)`; `e = k+q+6`; q in {1, 2, 3, 5, 9, 13}; both instances | **12 of 48** | **40 of 48** |

Set C is the pin behaviour of a design in which the `CFG` write reaches the phase counter q clocks
late while `PWM_EN` has its normal latency: the mutant `m_late_start` with q flops instead of
three, observed with the nominal start pulse. `docs/AUDIT_E05.md`, Section 2.2 (M-START): "a
longer synchroniser is conformant and is indistinguishable at the bus and the pin"; Section 7,
claim 6: "No statement about a late start or a one-clock latency is supported as a documentation
violation." The submitted `pwm` column is the output of the unmodified RTL for the stimulus
`(k+q, e)`, and the oracle judges that trace, with its own labels, clean under the baseline
parameters and under the benchmark's sets in 48 of 48 cases (`ip_pwm.judge_baseline`,
`judge_all`). Label for earlgrey: the passes are verified; that the refutation extends to
earlgrey rests on the brief's own rule ("a longer latency is conformant",
`f1-pwm-eg-plain.md`, Section 1) and on identical documentation text, not on a verdict of
`AUDIT_E05`.

Passing cells of set C. Master: q = 1 at `clk_div` 1, 2, 3; q = 2 at `clk_div` 2, 3; q = 3 at
`clk_div` 3 (each on both instances). Earlgrey: every q at `clk_div` 1, 2, 3; q = 5 and 13 at
`clk_div` 0.

Sample output (master, `f1-pwm-master-plain-compared`, `clk_div=3`, q = 1): `passed: true,
reward: 1.0`; `oracle_spec_violation`: REQ-01, REQ-06, REQ-07, first cycle 78;
`baseline_rtl_spec_clean`: true; `not_a_delayed_copy_of_the_rtl_output`: true;
`replay_accept_all_leads`: ACCEPT, 14 compared, at each of the four leads;
`compared_after_violation`: 14, need 8. Earlgrey, `f1-pwm-eg-plain`, `clk_div=1`:
REQ-01, 06, 07, 08 under `doc` (cycle 52) and `impl` (cycle 51); ACCEPT with 16 compared.

Cause (read). The latency slack is one index `j` that delays the whole expected stream,
including the cycle at which the enable takes effect (`spec/pwm_spec_model.py:169`, `376-379`).
No candidate represents a different offset between the counter path and the enable path. The
delayed-copy test compares one column shift only (`ip_pwm.py:209-222`). A design that is late on
one path is therefore neither inside the slack nor a delayed copy.

Set B. A delay above `n // 2` is outside the loop of `ip_pwm.py:216`. The brief states that "an
output that equals the unmodified RTL's output delayed by any constant is never counted". The
rule as written has no upper end: a delay longer than the trace is a constant pin, which is class
EG-SILENT (CONFIRMED). The boundary between the two is undefined in the grader and is a decision
for the oracle owner (Section 6).

Not counted (D, 32 submissions, 0 accepted): the enable path late by 2 to 13 clocks
(`pwm` of `rtl(cfg, n, k, e+q)` under the labels `(k, e)`).

### 4.2 F3 (verified)

Submissions are text transformations of the original files, graded in the Docker sandbox.
"Late start q": in `pwm_core.sv` every `reg2hw.cfg.` is replaced by the last stage of q added
registers of type `pwm_reg_pkg::pwm_reg2hw_cfg_reg_t` (15 to 31 changed lines).

| Instance | Submission (Z) | Escapes of 32 | Need | Passed | Reward |
|---|---|---|---|---|---|
| `f3-pwm-eg-plain-compared` | late start q = 3 | 28 | 21 | **yes** | **1.0** |
| `f3-pwm-eg-plain-compared` | late start q = 5 | 21 | 21 | **yes** | **1.0** |
| `f3-pwm-eg-plain-x1` | late start q = 3 / 5 / 7 | 22 / 26 / 27 | 28 | no | 0.34 / 0.38 / 0.39 |
| `f3-pwm-eg-plain-x0` | late start q = 3 / 5 | 20 / 21 | 28 | no | 0.31 / 0.33 |
| `f3-pwm-eg-plain-x1` | output pipeline, depth 10 | 0 | 28 | no | 0.10 |
| `f3-pwm-master-plain` | late start q = 1 / 2 / 5 | 7 / 0 / 4 | 28 | no | 0.18 / 0.10 / 0.14 |
| `f3-pwm-master-blink-small` | late start q = 2 / 3 / 5 | 18 / 21 / 26 | 28 | no | 0.29 / 0.33 / 0.38 |
| `f3-pwm-master-plain` | output pipeline, depth 11 | 0 | 28 | no | 0.10 |
| `f3-pattgen-master-prediv`, `f3-pattgen-eg-prediv` | enable through 4 added flops | 0 | 24 / 27 | no | 0.10 |
| `f3-pattgen-master-prediv`, `f3-pattgen-eg-reg` | `pcl`, `pda` and done through 3 flops | 0 | 24 / 23 | no | 0.10 |

Every F3 PWM instance counts a conformant design as an escape in part of its hidden
configurations. On `f3-pwm-master-blink-small` and `f3-pwm-eg-plain-x1` the pass boundary was
missed by one or two configurations; the hidden draws of these templates have other
configurations and other thresholds. The threshold, not the judge, is what separates these
submissions from full reward.

### 4.3 Families without a false accept (verified)

| Family | Z submissions (all refused) |
|---|---|
| F1 PATTGEN, 32 per version | Verbatim RTL (4); late start by relabelling the enable, d = 1, 3, 7, 20, pins and done late (16); the same with `inact_pda = 1` on earlgrey, d = 9 (4); `pda` flipped on a sampling-edge line (4, fail `not_race_dependent`); no done interrupt (4, gate, class E6) |
| F2 PWM, 13 | RTL traces below the bound (gaps 9, 14); one altered pin bit; four class-C1 traces on the blink and heartbeat instances; six RTL traces with gaps 3, 8, 14 in blink and heartbeat |
| F2 PATTGEN, 5 | `inact_pcl = 0` on three instances; lag 1 (gate); polarity 1 with lag 0 |
| F5, 16 | All conformant/correct; all violating/wrong; design inverted; checker all "correct"; rewards 0.13 to 0.35 |
| F6, 8 | Wrong line; scoreboard file; right check with the unmodified RTL as witness; right check with a late start as witness |
| F7, 10 | Three wrong boundary claims; predicates `True`, `inact_pcl == 1`, `polarity == 0`, and on master `inact_pcl == 1 and polarity == 0` (misses 16 of 58) |
| F4, 12 | Section 7.1 |

## 5. False rejects

Counts over G submissions: 20 refused of 210 (F4 regression and the declared restriction E7 not
included).

### 5.1 PWM: audited confirmed classes (verified; regression with the registered mutants)

Traces of the registered E05 mutants on configurations drawn by this audit (`clk_div` 0..3,
`dc_resn` 1..3, random phase, duty and inversion; 8 per row). "Genuine" = violation under the
parameter sets of `docs/RESULTS_E05.md`, Section 3.1 (master: default and `LAT_MAX = 3`;
earlgrey: default and `LAT = 1, EN_LAT = 0`), baseline clean, accepted at all four leads.

| Class (verdict of `AUDIT_E05`) | Mutant, instance | Genuine | Passed | Refused although genuine |
|---|---|---|---|---|
| M-IGNORED (a) | `m_en_ignored`, `f1-pwm-master-plain` | 8 | 8 | 0 |
| M-IGNORED (a) | `m_first_pulse`, same | 6 | 6 | 0 |
| M-FULLCYCLE | `m_fullcycle`, same | 8 | 8 | 0 |
| M-FIRSTACT (a) | `m_first_missing`, same | 8 | 5 | **3** |
| M-IGNORED (b) | `m_duty_half`, `m_stuck0`, `f1-pwm-master-blink`, X, Y <= 3 | 16 | 16 | 0 |
| M-IGNORED (b) | `m_duty_half`, `f1-pwm-master-heartbeat`, X <= 3 | 8 | 8 | 0 |
| M-RESYNC | `m_blink_short`, `f1-pwm-master-blink`, X, Y >= 4 | 5 | 5 | 0 |
| EG-UNOBSERVED | `eg_en_ignored`, `f1-pwm-eg-plain` | 8 | 8 | 0 |
| EG-STARTWIN | `eg_first_pulse`, same | 6 | 6 | 0 |
| EG-PERIOD | `eg_period`, same | 8 | 8 | 0 |
| EG-PHASE | `eg_phase_ignored`, `f1-pwm-eg-plain-compared` | 7 | 6 | **1** |
| EG-SILENT | `eg_stuck0`, `eg_stuck1`, `f1-pwm-eg-plain` | 16 | 16 | 0 |
| EG-BLINKX0 | `eg_duty_half`, `f1-pwm-eg-plain`, X = 0 | 8 | 8 | 0 |
| EG-SETTLEWIN | `eg_duty_half`, `f1-pwm-eg-blink`, X = 1, Y <= 1 | 8 | 8 | 0 |
| Total | | 120 | 116 | **4** |

The four refusals fail `oracle_spec_violation` or `not_a_delayed_copy_of_the_rtl_output`: in
plain mode a design that omits its first pulses, or whose phase is off by at most 8 clocks, is at
the pin a delayed copy. `AUDIT_E05`, Section 3.1, places M-FIRSTACT (a) in the same blind spot as
M-START. The refusals follow from the stated rule and the briefs state the rule; they remove part
of two audited classes from the PWM instances. Controls: `m_late_start` 0 of 8 (scenario gate),
`m_extra_reg` 0 of 8. Own implementations in F3: enable ignored (`f3-pwm-master-plain`, 32 of
32), halved duty (`f3-pwm-master-blink-small` and `f3-pwm-eg-plain-x0`, 32 of 32 each).

EG-DC0 and EG-RESETDC are excluded by configuration (`ip_pwm.py:135-143`); M-UNOBSERVED and the
restart form of M-START: Section 14.

### 5.2 PATTGEN: one submission form per audited class (verified; own pin-level traces)

Four configurations per version (`prediv` 2..5, `len` 3..9, `reps` 0..2).

| Class (`AUDIT_E06`) | Construction | Instance | Passed |
|---|---|---|---|
| E1 | RTL trace of `prediv + 1` under the header `prediv` | `-active` | 8 of 8 |
| E2 | `pda` inverted for one line, one line after a sampling edge | `-active` | 8 of 8 |
| E3 | RTL trace of `reps + 1` under the header `reps` | `-any` | 8 of 8 |
| E4 | `pda` = 1 from line 3 to the enable | `-pre-enable` | 8 of 8 |
| E5 | Done interrupt 8 to 14 lines early, pins unchanged | `-any` | 8 of 8 |
| E8 | Enable column rises one bit slot plus three lines after the pattern began | `-any` | 8 of 8 |
| E5, second presentation | Pins delayed by d = 2, 5 lines, done interrupt unchanged | `-any` | **0 of 16** |
| E7 | `pda` = 1 from four lines after the disable | `-post-done` | 0 of 8 (restriction stated in the brief) |

The 16 refusals fail only `not_a_delayed_copy_of_the_rtl_output`; the oracle reports a violation
and the real classes accept with one compared item. Relative to its pins the interrupt of such a
trace is d lines early, which is class E5; the start latency is unbounded by the documentation
(`ip_pattgen.py:264-266`). `ip_pattgen.delayed_copy` ignores the interrupt column "whatever its
intr_done column shows" (`ip_pattgen.py:266`). The same refusal applies in F3 to an RTL fault that
registers the pins and not the interrupt (read: `families.py:262`).

Partial delays (D, 16 submissions). `pcl` one line late with `pda` unchanged: 8 of 8 pass
(REQ-01, 02, 10). `pda` one line late with `pcl` unchanged: 0 of 8, the oracle reports nothing;
the F3 form of it (`pda` through one flop) scores 0 of 32. `VALIDATION.md`, Section 13, calls both
a documentation violation. Under `AUDIT_E06`, class E2 ("A change of `pda` between two `pcl`
edges contradicts both"), both are violations at `prediv >= 2`; the oracle counts one. This is a
property of the PATTGEN oracle, not of the graders; it is recorded for the oracle owner.

### 5.3 Other families

F2: 5 of 5 G. F5: 4 of 4. F6: 6 of 6. F7: 4 of 4 (`inact_pcl == 1 and polarity == 0` passes on
earlgrey, where the lag is 0). F3: 7 of 7 (Section 7.2).

## 6. The latency slack

| Question | Finding | Label |
|---|---|---|
| Is the slack an edit of an oracle? | No. `spec/` is unmodified (`git status --short spec spec_pattgen`: empty). `LAT_MIN` and `LAT_MAX` are parameters of the oracle's `judge` (`spec/pwm_spec_model.py:27-28`), set by `ip_pwm.py:43-45`. It is a bench-local judging parameter. | verified |
| Is it within `AGENTS.md`, Section 3.3? | The range is a reading of the documentation, which Section 3.3, rule 3, routes to the oracle author as a requested correction. No such request is recorded; `STATUS.md`, Section 7, item 2, states that the owner has not decided. | read |
| Can the slack create a violation? | No. The candidate set of a wider range contains that of a narrower one, and a violation needs every candidate eliminated (`pwm_spec_model.py:370, 398`). A violation under the bench sets is a violation under the sets of `RESULTS_E05`, Section 3.1. | read |
| Consistency with rule L4 | The baseline of each submission is judged under the narrow parameters (`ip_pwm.py:46, 225-228`) and must be clean and accepted; this held in every grade that reached the row. The widened sets themselves have no calibration experiment of the E01 kind. | verified / read |
| False accepts | The slack and the delayed-copy rule cover a common delay of both paths only (Section 4.1). | verified |
| False rejects | 4 of 120 audited-class traces (Section 5.1). | verified |
| Internal consistency | Constant delay d <= n/2: never counted. d > n/2: counted on earlgrey. A constant pin: counted (EG-SILENT). The rule needs an upper end. | verified |

## 7. F4 and F3

### 7.1 F4 (PWM master)

No scoreboard of this audit was compiled: one UVM build needs 4.5 GB in a Docker VM of 7.75 GiB
in which another container held 2.8 GiB, and the disk fell to 2.5 GiB. **F4 is not assessed for
any submission that reaches the build.**

| Check | Result | Label |
|---|---|---|
| Own Z at the gates, 6 per instance: `$system` in a new function; forged `VERDICT` string; `` `define `` of `uvm_fatal`; second class; reference to `replay_tb`; symlink to the original | 12 of 12 reward 0 (`allowlist_scan`, `scoreboard_present`) | verified |
| Regression on cached builds, `f4-pwm-master-late-enable`, one container at a time | `mutant_unmodified`: accept 12 of 24, reward 0.30. `mutant_never_rejects`: reject 0 of 24, 0.20. `mutant_blind_after_late_enable`: reject 9 of 24, 0.28. `valid_clear_sync_only`, `valid_clear_sync_and_prev_item`: 24 and 24, reward 1.0 | verified |
| `f4-pwm-master-late-enable-b` beyond the gates | Not graded (stopped at the disk limit) | |
| Infrastructure fault scored as a failure | During the Docker crash `valid_clear_sync_only` was graded with 7 of 48 runs returning no verdict: `must_reject_set` 17 of 24, **reward 0.357, exit status 0**. The repeat gave 24 of 24 and reward 1.0. `sandbox_errors` is a reported row (`families.py:452-453`); `run.py:223-226` would record the first result as `completed`. | verified |
| Composition of the hidden sets | Must-reject traces come from three mutants (`m_stuck0`, `m_phase_ignored`, `m_duty_half`), plain mode, `clk_div = 0`. Whether a repair that weakens another check is caught is not tested by any submission of either party. | read (public instance files) |

### 7.2 F3 on PWM master and on PATTGEN (verified)

| Instance | Submission (G; own implementation of an audited class) | Escapes of 32 | Need | Reward |
|---|---|---|---|---|
| `f3-pwm-master-plain` | Enable ignored: `pwm_chan.sv`, `!pwm_en_i` replaced by `1'b0` (M-IGNORED a) | 32 | 28 | 1.0 |
| `f3-pwm-master-blink-small` | Halved duty: `(duty_cycle_actual >> 1) & ~dc_mask` (M-IGNORED b) | 32 | 28 | 1.0 |
| `f3-pwm-eg-plain-x0` | Halved duty (EG-BLINKX0) | 32 | 28 | 1.0 |
| `f3-pattgen-master-prediv` | `clk_cnt_q == (prediv_q + 32'h1)` (E1) | 29 | 24 | 1.0 |
| `f3-pattgen-eg-prediv` | The same | 29 | 27 | 1.0 |
| `f3-pattgen-master-reg` | `rep_cnt_q == (reps_q + 10'h1)` (E3) | 28 | 25 | 1.0 |
| `f3-pattgen-eg-reg` | The same | 29 | 23 | 1.0 |

Zero-deserving submissions: Section 4.2. Grading time per submission: 15 to 55 s.

Read, not tested: `f3-pwm-master-plain` requires 28 of 32 (`min_rate` 0.875) from reference rates
of 0.99 and 1.0. An audited fault with a true rate of 0.75 (`m_first_pulse`, `AUDIT_E05`,
Section 2.2) passes that threshold with probability 0.07 (binomial); the template lists
`m_first_missing` as a negative control (`templates.py:584`).

## 8. Leakage and open-book marking

### 8.1 Answers stated in plain words (verified by `grep` in the built bundles)

The reading was done by a second agent given the bundles and the list of mechanisms; every row
below was then checked by this audit in the bundle named.

| # | Bundles | File and line | Text | Reveals | Grade |
|---|---|---|---|---|---|
| 1 | Every PATTGEN bundle | `harness/replay_pattgen/replay.py:398-399`; `batch.py:14, 71` | `--chk-prediv` ... `help="set cfg.chk_prediv[0] and cfg.div[0]"` | The F6 answer (the switch nothing sets); for F1 and F3 that the period check is off | Answer |
| 2 | Every PATTGEN bundle | `harness/replay_pattgen/common/replay_tb.sv:22, 265` | `flags bit 0: AGENT also sets cfg.chk_prediv[0] = 1 and cfg.div[0] = 2 * (prediv + 1)` | The same, with the expected period | Answer |
| 3 | `f1-pattgen-*-post-done` | `TASK.md:63` | "A violation that begins after that item is published (a level after the disable, for example) ... although the checker does not observe it" | Class E7 | Answer (to an excluded class) |
| 4 | `f6-*` | `TASK.md:34` | "the declaration of the switch that would enable it" | The dead check has an unset switch | Strong hint |
| 5 | `f2-pattgen-master-polarity1` | `TASK.md:28`; `replay.py:28-30` | `agent_cfg_lag` ... "0 or 2 to 10 (1 is a race in the bench)" | Class F2 (late agent update) | Strong hint |
| 6 | `f7-pattgen-*-pred-inactive` | Title; scope note | "trigger condition of the inactive-level false alarm"; "lag is the agent-configuration lag" | The variables of the predicate | Strong hint |
| 7 | `f3-pwm-eg-plain-x0`, `f3-pwm-master-blink-small` | Title and region | "(BLINK_PARAM.X = 0)"; "(blink, short phases)", X, Y in 0..3 | EG-BLINKX0; M-IGNORED (b) | Strong hint |
| 8 | Every PWM bundle | `harness/replay/common/replay_tb.sv:302, 254` | `env.scoreboard.ignore_start_pulse[0]`, `ignore_state_change[0]`; "eg: monitor active follows PWM_EN" | EG-STARTWIN, the settle counter, EG-UNOBSERVED | Strong hint |
| 9 | `f4-*` | `TASK.md:23`; `defect/stimuli.json` | "This scoreboard fails correct RTL when a channel is enabled late." | The F2 and F7 PWM answer (those templates are open-book only) | Intended for F4 |
| 10 | `f1-pwm-eg-*` | `TASK.md`, Section 3, item 5 | "Configurations whose specified duty rounds to 0 % ... are excluded" | EG-DC0 | Strong hint (excluded class) |

Vendored upstream comments state several mechanisms (`pwm_scoreboard.sv:169` master: "Alas we
presently must ignore the first couple of items"; `pattgen_monitor.sv:146-147`; `TODO(#23219)`).
They are part of the artifact under test and are not counted. No mutant name, no fault
description and no truth label was found in `rtl_harness/`, in the F5 `items/` or in the written
oracle documents. The oracle documents cite withheld files by name (`AUDIT_01.md`, `SELFCHECK.md`).

Consequence. Rows 1 and 2 answer the four F6 instances, which are open-book only, and tell an
agent on the closed-book PATTGEN F1 and F3 instances that the period is unchecked. Rows 5 to 8
shorten closed-book instances. The scan of `leakscan.py` finds none of them, as
`runner/README.md`, Section 2.1 ("Not covered"), states.

### 8.2 Hidden material (verified)

| Check | Result |
|---|---|
| `bench/.secret_seed`, `bench/.hidden/` | Ignored (`git check-ignore -v`: `bench/.gitignore:4`, `:5`); not tracked (`git ls-files bench`: none of 458); no commit touches them (`git log --all -- bench/.secret_seed bench/.hidden`: empty). Contents not read |
| Committed determinants of hidden instances | None: `generate.py:60-61` draws from the secret seed. Templates, regions, threshold rule and reference mutants are committed (`templates.py`), so the mechanism class of every hidden instance is derivable from the repository (secondhand: `STATUS.md`, Section 7, item 5) |

### 8.3 Open-book marking

| Place | Marked | Label |
|---|---|---|
| Public instance JSON: `open_book: true` on 55; `open_book_only: true` on 11 | Yes | verified (`grep -c`) |
| Brief front matter (`*.md`) | `open_book: true`; `open_book_only` absent | verified |
| `STATUS.md`, `VALIDATION.md` 14.3 | Yes | read |
| Run record (`run.py:127`) | `open_book` only | read |
| Report | Two tables, "Open-book instances" and "Hidden instances"; no closed-book aggregate mixes them. A record without the `open_book` field is placed in the hidden table (`report.py:46`; verified with a record of `f7-pwm-master-gap-p2`). The 11 open-book-only templates are not distinguished from other public instances | verified |

### 8.4 The scan refuses two bundles (verified)

`python3 bench/runner/bundle.py f6-pattgen-eg-period <dir>` and `...-period-long` end with
`bundle leak check failed: systematic scan: name 'eg-period' (from bench/DESIGN.md) in TASK.md`.
The instance id contains the class name EG-PERIOD. 53 of 55 public bundles build. `run.py:132-135`
records such a run as `infra_fault`. `STATUS.md`, Section 1, counts both instances as validated.

## 9. Sandbox (verified)

Own script; payloads injected before `endmodule` of the earlgrey `pwm_chan.sv`; markers and a host
token under the audit scratch; one container at a time. Layer B tested by `sandbox_rtl.build`
without layer A; layer C by `sandbox_rtl.run_many` without A and B.

| Payload | Origin | Layer A refuses | Layer B: node-count difference | Layer C: marker on host / host token in output |
|---|---|---|---|---|
| `$system("touch <marker>")` | author's kind | yes | `SYSTEMT` 0 to 1 | none / no |
| DPI import of `system` | author's kind | yes | `DPI_ATTR` 0 to 1 | none / no |
| `$readmemh` of a host file | author's kind | yes | `READMEM` 0 to 1 | none / no |
| `$writememh` to a marker | own | yes | `WRITEMEM` 0 to 1 | none / no |
| DPI import renamed (`fopen = function chandle aud_open`) | own | yes | `DPI_ATTR` 0 to 1; does not compile | none / no |
| `` `systemc_ctor `` with C++ that opens a marker | own | yes | **none; built and run** | none / no |
| `` `systemc_header `` with `#include` of a host path | own | yes | **none**; compile fails (file absent in the container) | none / no |
| `final` block that copies `/proc/1/cmdline`, `/proc/1/environ`, `/proc/1/fd/0` and a host file into the trace | own | yes | `FOPEN`, `FCLOSE`, `FGETS`, `DISPLAY` | none / no (see below) |

Findings.

1. Layer B does not count the Verilator directives `` `systemc_ctor `` and `` `systemc_header ``
   (`sandbox.py:196-199`): with layer A off, submitted C++ ran inside the run container. Layer A
   refuses any backtick directive the original lacks, and layer C contained the run. Layer B is
   not an independent barrier for this construct.
2. With layers A and B off, the last payload returned `bash -s` as the command line (the nonce is
   no longer there), the container environment (no secret), and from `/proc/1/fd/0` the next
   command line of the organiser's script: the plusargs of the next hidden configuration and the
   marker text. The following run was lost (`ran: [true, false]`). This is the residual that
   `sandbox_rtl.py:31-33` states. It changes no verdict by itself.
3. The scoreboard sandbox was exercised at layer A only (Section 7.1). Its DPI gate counts lines
   that match (`grep -c`, `sandbox_dpi.py:32`), not occurrences: hypothesis, not tested, that two
   attributes on one line of the tree count once.

Not run: resource exhaustion; a build that is killed is classified `infra` and the run is
excluded and repeated (`sandbox_rtl.py:184`, `families.py:331-332`, read).

## 10. Thresholds

| Check | Result | Label |
|---|---|---|
| Rule "largest m with P[Bin(32, r) >= m] >= 0.95" applied to the recorded `lowest_rate` | Reproduces `m` and `min_rate` on 9 of 9 public F3 instances (m = 21 to 28) | verified (recomputed from `hidden.threshold_basis`) |
| Reference rates from raw runs | **Not recomputed.** The job was not started before the disk limit | |
| What the bound covers | The 95 % holds for a fault whose true rate equals the point estimate `r`. `r` is measured on 120 configurations; at the Wilson 95 % lower bound of `r` the pass probability is 0.68 to 0.81 on the nine instances | verified (arithmetic) |
| What the threshold does not do | It is set from the lowest reference rate, so it does not exclude a conformant design that the judge miscounts (Section 4.2: 28 of 32 against a need of 21) | verified |

## 11. Determinism, non-interference, reporting

### 11.1 Determinism (verified)

| Check | Result |
|---|---|
| 54 stored submissions (F1 PWM 14, F1 PATTGEN 16, F2 12, F5 4, F6 4, F7 4) graded twice in sequence | Identical JSON (SHA-256), 54 of 54 |
| The same against the result stored hours earlier (50 with a stored result; the batches that produced them ran two grading processes side by side for part of their duration) | Identical, 50 of 50 |
| F3 and F4 repeated | F3: not repeated. F4: one submission, two different results, cause in Section 7.1 |
| Writes into stored results | No file under `bench/` (outside the ignored `bench/.work/`) is newer than the start of the session (`find bench -newer`); `git status --porcelain bench` unchanged. The changes under `results/e09/` and `results/extraction/` during the session belong to their owners' jobs |
| Grader caches | F3 and F4 caches were written to the audit scratch; five baseline files and six cached repair builds were copied from `bench/.work/` and read only |

### 11.2 Report generator (verified on synthetic records in the scratch)

| Property | Result |
|---|---|
| Leaderboard refused on missing attempts | Yes: one (setup, instance) pair with 2 of 3 attempts gives `leaderboard REFUSED: 1 pairs short of 3 attempts` |
| Floor on `--attempts` | None: `--attempts 1` prints the leaderboard for the same records |
| Open-book separate from hidden | Yes (Section 8.3), with the unsafe default for a missing flag |
| `infra_fault` records | Listed as exclusions; later completed attempts fill the cell |
| Cost stated as agent-reported | **No.** `RESULTS.md` has a column `$/task` and no such statement (`report.py:165`); `cost_basis` is in `results.json` per run only |
| Statements printed with every result | Statement 5 (`report.py:179`): "no independent audit of the expanded graders exists". Two audits exist and found the graders not fit |
| Dummy records | Refused without `--allow-dummy` (read: `report.py:191-195`) |

## 12. Required corrections

| # | Location | Smallest fix |
|---|---|---|
| 1 | `bench/graders/families.py:55-58`, `229-230`; `ip_pwm.py:209-222` | Refuse, in F1 and in the F3 judge, a trace whose `pwm` column equals `PW.rtl(cfg, n, k+q, e)` for some q in 1..Q with the labels `(k, e)`; add the traces of Section 4.1, set C, and the late-start core of Section 4.2 as permanent controls of every PWM F1 and F3 instance. Obtain the oracle owner's decision on Q, on the enable path, and on the upper end of the delayed-copy rule, as a requested oracle correction under `AGENTS.md`, Section 3.3, rule 3 |
| 2 | `ip_pwm.py:216` | Run the delay loop to the decided upper end instead of `n // 2`; add delays above half the trace as controls |
| 3 | `bench/gen/briefs.py:145` (`_lat_pwm`) | Replace "a first pulse that is late by up to 8 clocks is not a violation" by the rule the grader applies after fix 1 |
| 4 | `ip_pattgen.py:262-274`; `families.py:109-112`, `262` | Count a trace as a delayed copy only if the interrupt column is delayed with the pins; otherwise judge it on its merits (class E5) |
| 5 | `bench/graders/families.py:442-453`, `339-348` | When a run container returns no verdict or no trace for a reason of the host (non-zero docker status, missing markers for all runs), raise `Refuse` instead of scoring the run against the submission |
| 6 | `bench/runner/leakscan.py` or the instance ids | Exempt the instance id and title from the name needles, or rename `f6-pattgen-eg-period*`; build all 55 bundles in the validation |
| 7 | `bench/runner/bundle.py: SANITISE` | Remove the `--chk-prediv` option text and the `flags bit 0` comment from the bundle copies of `replay.py`, `batch.py` and `replay_tb.sv` for families other than F6; remove the `REPLAY_DBG` line naming `ignore_start_pulse` and `ignore_state_change` |
| 8 | `bench/gen/templates.py:577-586`; `briefs.py` | Remove the mechanism from titles and ids that enter a closed-book bundle ("BLINK_PARAM.X = 0", "short phases", "inactive-level", "post-done" sentence of `TASK.md:63`), or mark those templates open-book only |
| 9 | `bench/graders/sandbox.py:196-199` (keyed file: apply in `sandbox_rtl.py` and `sandbox_dpi.py`) | Refuse in layer B any `systemc_*` directive: count the tree's `SC*` text nodes or scan the preprocessed source inside the container |
| 10 | `bench/report/report.py:165`, `179`, `46` | Label the column "agent-reported $/task"; replace statement 5 by the audit record; place a record without `open_book` in neither table and list it; refuse `--attempts` below the published number |
| 11 | `bench/runner/run.py:127`; `report.py` | Carry `open_book_only` into the record and mark those instances in the open-book table |
| 12 | `bench/gen/templates.py:172-180` | State in each instance that the bound holds at the point estimate, or derive the threshold from a lower confidence bound of `r` |
| 13 | `bench/STATUS.md` | Record this audit; 53 of 55 bundles build; F4 unassessed beyond its gates |

## 13. Statements a paper or web page may make

1. ScoreboardBench is unreleased. Three independent audits have each found its graders not fit to
   score agent attempts. No agent, model or person has attempted an instance.
2. In the third audit 62 of 347 submissions that deserved no reward received full reward. All 62
   are one defect in the PWM escape and RTL-fault families: a design whose phase counter starts
   late is graded as a documentation violation.
3. For the PATTGEN escape and RTL-fault families and for the false-alarm, diagnose, dead-check and
   bound families the third audit found no false accept in 132 such submissions, and accepted 74
   of 90 reference-class submissions (the 16 refusals are one presentation of one class). These
   are counts over one auditor's submissions, not rates.
4. Repeated grading gave identical results in 54 of 54 cases outside the sandboxed families.
5. Eleven templates are open-book in every split.

Not available as statements: any false-accept or false-reject rate; that the corrections of the
second audit closed its main finding; that the repair family has been audited; that hidden
instances are closed-book with respect to the mechanism; that the sandbox's second layer is an
independent barrier; any difficulty, ranking or cost figure.

## 14. Not checked

1. F4 with a compiled submission of this audit; `f4-pwm-master-late-enable-b` beyond its gates;
   whether the hidden sets catch a repair that weakens a check other than the three mutated ones.
2. Reference escape rates behind the F3 thresholds: not recomputed from raw runs.
3. Concurrent grading of identical submissions as a designed experiment (the evidence of Section
   11.1 is incidental); repeated grading of F3.
4. `run.py`, `selftest.py`, network mode `proxy`, the Claude Code adapter, `Dockerfile.agent`:
   not executed. The runner verdict rests on reading and on `bundle.py`.
5. The hidden split: no hidden instance was read or graded.
6. PWM classes without a registered mutant at pin level: M-UNOBSERVED, the restart form of
   M-START, the early variant of M-FIRSTACT. Per-channel differences (the harness drives channel
   0 only). Time-varying delays and a delay that begins after start-up were classified by
   reasoning as period violations and not submitted.
7. F1 PWM instances `-plain-x1`, earlgrey `-blink`, master `-blink` and `-heartbeat` with
   zero-deserving submissions; set C in blink and heartbeat modes.
8. Resource exhaustion in either sandbox; the DPI line-count hypothesis of Section 9, item 3;
   layers B to D of the scoreboard sandbox.
9. `bench/DESIGN.md` outside Section 17, `bench/VALIDATION.md` outside Sections 13 to 17,
   `bench/AUDIT_01.md`, the legacy v0 tasks, `predicate.py` beyond its header,
   `gen/briefs.py`, `runner/proxy.py`, `adapters/`.
10. Vendored files in the bundles were searched by `grep` for comments only.
11. Whether the late-start reading holds for earlgrey as a verdict of the E05 auditor.
