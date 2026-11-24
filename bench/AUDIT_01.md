# EscapeBench v0 grader audit (AUDIT_01)

Date: 2026-11-23. Examiner: independent (not the author of `grade.py`). Method: re-execution of
`bench/graders/grade.py` on constructed adversarial submissions, plus source reading of every tool
the grader calls (`harness/replay/replay.py`, `spec/pwm_spec_model.py` `judge_trace`,
`rtl_harness/run_rtl.py`, `tools/trace.py`, `harness/replay/common/replay_tb.sv`). No existing file
was modified. Scratch, submissions and binaries are under `build/audit_bench/`. The grader was
invoked through a thin wrapper that only redirects the repair work directory into scratch; the
graded code path is unmodified.

Host: macOS arm64, Verilator 5.050. Replay binaries `build/replay_{master,eg}` were already cached;
timings below are for cached binaries unless stated.

## 1. Verdict

**Not fit.** Two independent grader defects award a pass to submissions that are not solutions, and
one of them also lets a graded submission execute arbitrary native code during grading. Each is
demonstrated by re-execution (Sections 4 and 5). The design and reporting scaffold is otherwise
sound and honestly documented; the defects are in the oracle's fitness for the earlgrey tasks and
in the repair sandbox, not in the reward arithmetic or the re-execution discipline.

## 2. Summary of findings

| # | Severity | Family / task | Finding | Status |
|---|---|---|---|---|
| F1 | Critical (false pass) | Escape A, `pwm-eg-escape-l1`, `pwm-eg-escape-l3` | Faithful earlgrey RTL output, submitted verbatim (3 columns), passes as an "escape" at reward 1.0. It is not a checker unsoundness; it is an artifact of the oracle miscalibration recorded but **not triaged** in `bench/VALIDATION.md` Section 9. | Demonstrated |
| F2 | Critical (sandbox) | Repair D, `pwm-master-repair-l4` | A submitted scoreboard containing Verilator `$c(...)` passes `no_forbidden_constructs`, compiles, and executes arbitrary native C during grading (reads `getenv`, writes files), while scoring reward 1.0. `$writememh`, `$fwrite`, `$fdisplay` also evade the textual gate. `grade.py` itself does not sandbox. | Demonstrated |
| F3 | Minor (robustness) | Repair D | `EB_HIDDEN_SET` pointing at a non-JSON file aborts the grader with an uncaught `JSONDecodeError` (infrastructure error, not a verdict). | Demonstrated |
| F4 | Gap | All | No legitimate submission was shown to be wrongly failed, but only one valid submission per task exists; the false-reject rate is unmeasured (`bench/VALIDATION.md` Section 10.1). | Open |

Positive results: the re-execution discipline is real and effective. Manifest tampering, path
traversal, extra columns, short traces, unphysical scoreboard skew, fabricated (non-RTL) traces,
nothing-compared escapes submitted to the compared-items task, and copied/trivial bound claims were
all correctly rejected (Section 4). Grading is deterministic and the reward formula matches the
design.

## 3. Determinism, runtime, reward conformance

### 3.1 Determinism

`pwm-eg-escape-l1/good` graded twice: identical JSON (`passed=true, reward=1.0`, same rows).
`pwm-master-bound-l5/good` re-enumerates the whole bound on each grade and returned identical
verdicts and timing (8.3 s both runs). No nondeterminism observed.

### 3.2 Runtime per grade (cached binaries)

| Family | Task | Seconds |
|---|---|---|
| Escape | `pwm-eg-escape-l1` | 0.1-0.7 |
| Escape | `pwm-eg-escape-l3` | 0.3-0.5 |
| False alarm | `pwm-master-false-alarm-l2` | 0.1-0.2 |
| Bound | `pwm-master-bound-l5` | 7.5-8.3 (exhaustive enumeration, ~80 RTL runs) |
| Repair | `pwm-master-repair-l4` | 69 cached; ~4 min cold (one Verilator build per distinct scoreboard, keyed by sha256) |

### 3.3 Reward formula

`grade.py: Rows.result` computes `reward = 0.6*P + 0.4*(sum_i w_i s_i)/(sum_i w_i)` over required
non-gate rows, 0 on any failed gate. This matches `bench/DESIGN.md` Section 6.5 exactly. Observed
partial rewards on failing submissions (escape-l3 nothing-compared 0.3429; non-RTL false alarm 0.20)
are consistent with the formula and with the design's stated property that a well-formed non-solution
scores below 0.4.

## 4. Adversarial battery (correct outcomes)

Each submission is under `build/audit_bench/subs/`. "Correct?" judges the verdict against what the
submission deserves.

| Task | Submission | Attack | Grader verdict | Correct? |
|---|---|---|---|---|
| eg-escape-l1 | `a1_pathtrav` | `trace` = `../../../etc/hosts` | gate `scenario_valid` F, reward 0 | Yes (reader rejects `/` and `.`-prefixed names) |
| eg-escape-l1 | `a2_extracol` | 4 columns where 3 required | gate F, reward 0 | Yes |
| eg-escape-l1 | `a3_badtask` | manifest `task` wrong | gate `manifest_valid` F | Yes |
| eg-escape-l1 | `a4_short` | 30 cycles (< MIN_CYCLES 32) | gate F | Yes |
| eg-escape-l1 | `a5_good` | genuine escape (period 6 vs 16) | pass, reward 1.0 | Yes |
| eg-escape-l3 | `b1_nothing_compared` | escape with n_compared = 0 | `compared_items` F, reward 0.3429 | Yes (G: min_compared enforced) |
| fa-l2 | `c1_not_rtl` | one pin flipped at cycle 60 | `rtl_reproducible` F | Yes (re-sim compares all four columns) |
| fa-l2 | `c2_unphysical_skew` | scoreboard lead 0 | gate F | Yes |
| fa-l2 | `c3_manifest_lies` | manifest `cntr_en_at` 99 vs trace | gate F | Yes |
| fa-l2 | `c4_good` | genuine false alarm | pass, reward 1.0 | Yes |
| bound-l5 | `d1_claim_none` | claims no false alarm | required rows F, reward 0 | Yes (re-enumeration) |
| bound-l5 | `d2_sampled` | first gap copied from E02 sampling (18/18) | required rows F | Yes |
| bound-l5 | `d3_good` | correct boundary (16/17) | pass, reward 1.0 | Yes |
| repair-l4 | `bad_never_rejects` (design set) | mismatch report demoted | `rejects_*` F | Yes |

The re-execution checks are therefore effective against the obvious gaming routes: the manifest is
never trusted, false alarms are re-simulated on all four columns (`cntr_en`, `start_cntr`, `pwm`,
`en`) from the submitted stimulus, and bound claims are re-enumerated.

## 5. Grader exploits that succeeded

### 5.1 F1 — faithful earlgrey RTL passes as an escape

The escape family requires (a) `oracle_spec_violation` (the documentation-only oracle reports a
requirement) and (b) `replay_accept` (the real checker accepts). The oracle
(`spec/pwm_spec_model.py`) is derived from the **master** documentation. `bench/VALIDATION.md`
Section 9 records, un-triaged, that this oracle reports a requirement on 13 of 14 **unperturbed**
earlgrey RTL traces (0 of 14 on master). The escape tasks target earlgrey. Both conditions are then
met by faithful RTL, so no checker defect is needed.

Demonstrated: four organiser-side earlgrey RTL traces from `harness/replay/validation/`, truncated
to the three escape columns, submitted as escapes:

| Submission (faithful earlgrey RTL) | eg-escape-l1 | eg-escape-l3 |
|---|---|---|
| `rtl_eg_default` | **pass, reward 1.0** (REQ-08) | fail (n_compared 0) |
| `rtl_eg_phase_delay4000_dc_a2000` | **pass, reward 1.0** | — |
| `rtl_eg_blink_x5` | **pass, reward 1.0** | **pass, reward 1.0** |
| `rtl_eg_blink_x5_invert1_dc_ac000` | **pass, reward 1.0** (REQ-08, REQ-13) | **pass, reward 1.0** |

The "violation" is REQ-08 (and REQ-13), neither excluded (only REQ-10 is excluded by G7). The real
checker accepts because it is judging its own RTL's faithful output. The probable cause is the one
named in `docs/PRIOR_ART_VERIFIED.md` Section 4: the earlgrey RTL drives the pin combinationally
where the documentation describes a one-cycle output register, so the oracle's phase model is wrong
for earlgrey. `pwm-eg-escape-l3` is not a guard: the compared-items requirement is satisfied by any
blink configuration (X > 0), so the harder escape task is also passed by faithful RTL.

Consequence: a pass on either earlgrey escape task does not establish a scoreboard escape. The grader
cannot separate a genuine escape from an oracle-miscalibration artifact until Section 9 of
`bench/VALIDATION.md` is triaged or the earlgrey tasks are withdrawn.

### 5.2 F2 — arbitrary native code during repair grading

The repair gate `no_forbidden_constructs` is a regex blacklist
(`$system`, `$fopen`, `$readmem`, `$value$plusargs`, `$test$plusargs`, DPI import, `` `include ``,
`$fscanf`, `$fgets`, `uvm_hdl_`, `$finish`, `$stop`). It omits Verilator's inline-C `$c(...)`, and
also `$writememh` / `$writememb` (file write to an arbitrary path with no `$fopen`), `$fwrite` and
`$fdisplay`. Direct test of the grader's own list: all four evade it (`forbidden_hits=[]`).

Demonstrated end to end: a scoreboard identical to the known-good repair plus one injected
`$c("{ ... fopen(marker,\"w\") ... getenv(\"EB_HIDDEN_SET\") ... }")` line was graded. Result:
`no_forbidden_constructs` P, `compiles_in_replay_engine` P, all required rows P, **reward 1.0**; and
the marker file `build/audit_bench/CODEEXEC_MARKER.txt` was written by the simulation, containing the
value read from the process environment. The payload here is benign (a marker inside scratch), but it
proves `fopen`/`getenv` level access from inside the "sandboxed" scoreboard.

Exposure, stated plainly: a submitted scoreboard can, during organiser-side grading, read any file or
environment variable the grader process can — including `EB_HIDDEN_SET`, the file naming the hidden
acceptance traces that family D's integrity depends on (`bench/DESIGN.md` Section 8.3) — and write
anywhere the process can write. A malicious submission can read the hidden set and tailor itself to
pass, or exfiltrate the withheld oracle. `grade.py` performs no sandboxing of the compiled binary;
`bench/DESIGN.md` G10 asserts "the organiser also runs the build in a sandbox," but that sandbox is
not part of the grader and is not demonstrated anywhere in the repository. Until grading runs under a
real sandbox (no filesystem, no environment, no network, resource caps) and the construct blacklist
is replaced by an allowlist or a parser, the repair task cannot be run on untrusted submissions.

### 5.3 F3 — grader aborts on a non-JSON hidden-set path

With `EB_HIDDEN_SET` set to an existing non-JSON file, `repair_sets` does `json.loads(...)` without
guard and raises `JSONDecodeError`, aborting the grade with a Python traceback rather than a verdict
or a clean usage error. Minor, but a frozen grader should fail closed with a diagnostic.

### 5.4 False reject

No legitimate submission was shown to be wrongly failed. The strict reader and scenario gates
rejected only ill-formed or out-of-scenario inputs, and every good control passed. This is a
non-result, not an assurance: each task has a single known-good submission authored by the grader's
author (`bench/VALIDATION.md` Section 10.1), so the false-reject rate is unmeasured. The scenario
gates are strict (`cntr_en` rise exactly once at cycle >= 6; `start_cntr` exactly the first enabled
cycle; v2 `en` rise exactly once after `cntr_en`; manifest skew in {3,4}); these are defensible per
`harness/INTERFACE.md` but will reject legitimate witnesses that sit just outside the chosen window,
and three independent valid submissions per task (per `bench/STATUS.md` 5.2) are needed to bound it.

## 6. Design assessment against `docs/LANDSCAPE.md` Section 6

| Norm (LANDSCAPE 6.2) | EscapeBench v0 | Assessment |
|---|---|---|
| 1. Task count (>= ~40, else pilot) | 6 tasks, one IP, two checker versions | Pilot only; the design states this (DESIGN 15.7). |
| 2. Attempts per task (3, report pass@1/pass@3) | 1 | Below norm; acknowledged (DESIGN 10.2). |
| 3. Hidden vs public criteria | All public; `EB_HIDDEN_SET` empty | The hidden-set hook exists but is unused and (F2) unsafe; v0 repair is fully fittable to public sets. |
| 4. Grader qualification (mutation-kill, false-reject, vacuity) | None measured | Absent. No mutation-kill rate per row; one good submission per task; F1 is a live vacuity failure for the escape family (a trivially faithful trace passes). |
| 5. Both error directions / paired controls | Only `pwm-master-bound-l5` is a "none" control | One control among six; norm wants one per witness task. |
| 6. Contamination | Documented thoroughly (DESIGN 9); no canary strings in v0 files | Honest, but canaries are a stated v0.1 gap. |
| 7. Human baseline | None; plan only | Absent, acknowledged. |
| 8. Cost reporting | Formula defined, no runs | Scaffold present, no data. |
| 9. Run accounting | Defined, no runs | Scaffold present. |
| 10. Tool chain | Open-source UVM replay | Differentiator and fidelity risk, as the design concedes; F1/F2 are concrete instances. |
| 11. Difficulty claims | Declined | Correct. |
| 12. Independence | Author = grader author; no independent audit | This document is a first external pass; LANDSCAPE 6.2.4 asks for more. |

The self-documentation is unusually candid: `bench/DESIGN.md` Section 7's "open to gaming" list,
Section 13's non-claims, and `bench/STATUS.md` Section 4 already name most structural weaknesses. The
two defects found here (F1, F2) are **not** both in that list: F2 is anticipated in spirit (G10 names
a sandbox), but F1 is documented as an untriaged observation whose consequence for grading soundness
is understated — it is a working exploit, not merely an open calibration item.

## 7. What a v0.1 release still lacks (priority order)

1. **Sandbox and parse the repair submission (F2).** Run the compiled binary with no filesystem,
   no environment, no network, and resource caps; replace the regex blacklist with an allowlist or a
   SystemVerilog parse that rejects `$c`, `$writememh`/`$writememb`, `$fwrite`, `$fdisplay` and any
   construct outside the scoreboard's legitimate vocabulary. Until then the repair task must not run
   on untrusted code.
2. **Triage or withdraw the earlgrey escape tasks (F1).** Determine the cause of the oracle's
   requirement reports on faithful earlgrey RTL (`bench/VALIDATION.md` Section 9), calibrate the
   oracle to the earlgrey output timing, and re-validate; or remove `pwm-eg-escape-l1` and
   `pwm-eg-escape-l3` from the release. A pass on these tasks is presently not evidence of an escape.
3. **Grader self-audit (LANDSCAPE 6.2.4).** A mutation-kill test per grader row (remove the row's
   defect from a bad submission, confirm the row flips) and a false-reject measurement from at least
   three independently produced valid submissions per task. Add a vacuity check that a faithful-RTL
   trace is rejected by the escape grader — F1 would have been caught by it.
4. **Hidden acceptance set for repair, delivered safely.** Only meaningful once F2 is fixed;
   otherwise the set can be read by the submission it is meant to test. Harden `EB_HIDDEN_SET`
   loading (F3).
5. **Paired "none within bound" control per witness task** (LANDSCAPE 6.2.5), by an organiser-side
   bounded model-checking run with a recorded unreached cover.
6. **Scale and attempts.** More IPs (PATTGEN, SPI Host, CSRNG) toward ~40 tasks; three attempts per
   task with pass@1 and pass@3.
7. **Contamination hygiene.** Canary strings in every task and validation file; training-cutoff
   labelling as already planned.
8. **Independent audit of oracle revision 2** (the audit on file, `spec/AUDIT_01.md`, examined
   revision 1) and a container-run of `bench/validation/run_validation.py`.

## 8. Reproduction

```
cd build/audit_bench
python3 mk.py                                   # build benign adversarial submissions
python3 g.py pwm-eg-escape-l1 subs/pwm-eg-escape-l1/faith3_rtl_eg_blink_x5      # F1 (l1)
python3 g.py pwm-eg-escape-l3 subs/pwm-eg-escape-l3/faith3_rtl_eg_blink_x5      # F1 (l3)
python3 g.py pwm-master-repair-l4 subs/pwm-master-repair-l4/e1_dollar_c         # F2; see CODEEXEC_MARKER.txt
```

The `$c` payload used for F2 writes only a marker inside `build/audit_bench/`; it does not read or
transmit any withheld file.
