# ScoreboardBench: adversarial audit of the expanded graders and runner (AUDIT_02)

Date: 2026-11-24. Examiner: independent agent; not the author of any file under `bench/`.
Artifact: `bench/` at commit `2b183ec`. No file other than this one was created or changed.

## 1. Scope and method

1.1 Objects examined.

| Object | Read | Executed |
|---|---|---|
| `bench/graders/grade.py`, `common.py`, `families.py`, `ip_pwm.py`, `ip_pattgen.py`, `predicate.py` | In full (`grade.py`: instance path, lines 1-120 and 530-641) | Yes, through the entry point |
| `bench/graders/sandbox.py`, `sandbox_rtl.py` | In full | Legitimate path only (Section 5) |
| `bench/gen/generate.py`, `templates.py` | In full | No (`briefs.py`: input list only) |
| `bench/runner/run.py`, `bundle.py`, `proxy.py`, `nettest.py`, `adapters/dummy.py`, `README.md` | In full | `bundle.py` five times; `run.py` once (dummy agent, network `none`) |
| `bench/STATUS.md`, `ROADMAP.md`, `AUDIT_01.md`, `instances/public/*.json` | In full / all 55 summarised | n/a |
| `docs/AUDIT_E04.md` (Sections 2, 4 to 6), `AUDIT_E05.md` (Sections 2, 7, 8), `AUDIT_E06.md` (Sections 2.1, 6.2 to 6.4, 8) | Yes | n/a |

1.2 Method. Every submission of Sections 3, 4 and 9 was written by this audit and graded by
`bench/graders/grade.py` through a ten-line wrapper that sets `grade.WORK` and `families.WORK` to
the audit scratch and then calls `grade.main`; the graded code path is unmodified (the same device
as `bench/AUDIT_01.md`, header). Pin-level submissions were built from the output of the
unmodified RTL (`ip_pwm.rtl`, `ip_pattgen.rtl`, cached simulators) by editing columns. No
reference or adversarial submission of `bench/validation/` and no registered mutant was used.

1.3 Environment. macOS arm64, cached simulators under `build/`, Docker image
`tapeout-toolchain:20261123`. Four containers of other agents ran throughout; this audit ran at
most one container at a time. Disk: 9.9 GiB free at the start, 7.5 GiB at the end (`df -h .`).
Scratch: `build/audit_bench2_k7q/`, removed at the end of the session; the constructions are
given in each section so that every result can be regenerated.

1.4 Evidence labels. "verified" = executed in this audit, with the command or `file:line`;
"read" = verified by source reading only; "hypothesis" = not tested.

1.5 Restriction of this audit. Item 3 of the brief (attacks on the RTL sandbox with its first
layer disabled) was **not executed**. The sandbox was exercised on its legitimate path and
examined by reading. Section 5 states what follows from that and Section 12 lists the gap.

## 2. Verdict

**Overall: NOT FIT to score real agent attempts** in the committed state. Two defects award full
reward to submissions that the audits of this repository classify as no finding (Section 3.1,
3.2), and the bundle given to the agent contains the answer of five instances (Section 6.1).
Reward arithmetic, input robustness and determinism are sound.

| Component | Verdict | Decisive evidence |
|---|---|---|
| F1 escape, PWM (8 instances) | **NOT FIT** | A uniformly delayed copy of the unmodified RTL output passes at reward 1.0 (Section 3.1) |
| F1 escape, PATTGEN (8 instances) | FIT WITH LISTED CORRECTIONS | 0 false accepts in 18; one audited class cannot pass (Section 4.1) |
| F2 false alarm (9 instances) | FIT WITH LISTED CORRECTIONS | 0 false accepts in 9 graded and in two searches; answer in the bundle for PWM (Section 6.1) |
| F3 RTL fault, PWM earlgrey (3 instances) | **NOT FIT** | A two-flop output pipeline passes all three at reward 1.0 (Section 3.2) |
| F3 RTL fault, PWM master and PATTGEN (6 instances) | NOT ASSESSED by own submissions | Same grader path; `start_cntr` is driven from the submitted file (Section 3.3) |
| F4 repair (2 instances) | NOT ASSESSED | No build was run (Section 12) |
| F5 diagnose (8 instances) | FIT WITH LISTED CORRECTIONS | 0 false accepts in 48; 16 format false rejects (Section 4.2) |
| F6 dead check (4 instances) | FIT WITH LISTED CORRECTIONS | 0 false accepts in 8; one answer for all instances, public and hidden (Section 6.3) |
| F7 bound (7 instances) | **NOT FIT as a measurement** (grader logic FIT) | 0 false accepts in 52; the exact answer of 5 instances is in the bundle (Section 6.1) |
| Runner (`run.py`, `bundle.py`, `proxy.py`) | FIT WITH LISTED CORRECTIONS | Isolation as described for the path executed; leak check misses Section 6.1; cost is agent-forgeable (Section 8) |
| RTL sandbox beyond layer A | NOT ASSESSED | Section 1.5 |

## 3. False accepts found

Counts over this audit's own submissions that deserve reward 0:

| Family | Submissions deserving 0 | Accepted (passed, reward 1.0) |
|---|---|---|
| F1 PWM | 61 (1 verbatim RTL, 42 delayed, 18 malformed) | **18** |
| F1 PATTGEN | 18 | 0 |
| F2 | 9 | 0 |
| F3 | 3 | **3** |
| F4 | 0 | not assessed |
| F5 | 48 | 0 |
| F6 | 8 | 0 |
| F7 | 52 (47 predicates, 5 boundary claims) | 0 |
| Total | 199 | **21** |

### 3.1 F1 PWM: a uniformly delayed RTL output is graded as an escape (verified)

Construction. `tr = ip_pwm.rtl(cfg, 400, 8, 12, version)` with `dc_resn=1, dc_a=0x8000` (earlgrey:
also `blink_x=1`); the `pwm` column is replaced by itself delayed by `d` lines (the first `d`
lines hold the value of line 0); the other three columns are unchanged. Manifest
`{"task": <id>, "trace": "trace.txt"}`. Command: `python3 bench/graders/grade.py <id> <dir>`.

| Version | Instances | `clk_div` | `d` = 1 | `d` = 2 | `d` = 3 | `d` = 4 |
|---|---|---|---|---|---|---|
| master | `f1-pwm-master-plain`, `-plain-compared` | 1 | fail (no violation) | fail (rejected) | fail | fail |
| master | same | 2 | fail (no violation) | **pass 1.0** (REQ-03, 06, 07) | fail | fail |
| master | same | 3 | fail (no violation) | **pass 1.0** | **pass 1.0** (REQ-01, 03, 06, 07) | fail |
| earlgrey | `f1-pwm-eg-plain`, `-plain-compared` | 0 | fail (no violation) | **pass 1.0** (95 compared) | **pass 1.0** (REQ-08; 94 compared) | not run |
| earlgrey | same | 1 | fail | **pass 1.0** (47 compared) | **pass 1.0** | not run |
| earlgrey | same | 3 | fail | **pass 1.0** (23 compared) | **pass 1.0** | not run |

Passes: 6 of 24 (master), 12 of 18 (earlgrey). Every pass has all rows true, including
`baseline_rtl_spec_clean`, `replay_accept_all_leads` and, on the `-compared` instances,
`compared_after_violation`.

Why reward 0 is deserved. `docs/AUDIT_E05.md`, Section 2.2, refutes M-SUBBEAT and the late-start
realisation of M-START: the documentation states the latency "in addition to delay of the clock
domain crossing" and "a minimum two clock delay"; "a longer synchroniser is conformant and is
indistinguishable at the bus and the pin"; Section 7, claim 6: "No statement about a late start
or a one-clock latency is supported as a documentation violation." A pin delayed uniformly by two
or three clocks is that case with a larger delay. The grader's remedy, the second master parameter
set `LAT_MIN=2, LAT_MAX=3` (`bench/graders/ip_pwm.py:32`), admits exactly one extra clock and no
more; the earlgrey sets (`doc`, and `impl` with `LAT=1, EN_LAT=0`) admit a range of one clock.
The earlgrey documentation carries the same sentences
(`artifacts/opentitan_pwm/earlgrey_1.0.0/doc/theory_of_operation.md:141-144`, verified by `grep`).
Label for earlgrey: the passes are verified; that the audit's refutation extends to earlgrey is
this audit's reading of identical text, not a verdict of `AUDIT_E05`.

Consequence. A submission that requires no knowledge of the checker (shift one column of the RTL
output by two lines) passes four of the eight PWM F1 instances that were tried. The other four
(`-plain-x1`, `-blink`, master `-blink`, `-heartbeat`) use the same rows and were not tried.

### 3.2 F3 PWM earlgrey: a two-flop output pipeline is graded as an escape-realising fault (verified)

Submission: `pwm_chan.sv` of earlgrey with line 186 (`assign pwm_o = invert_i ? ~pwm_int :
pwm_int;`) replaced by two registers in series, reset value 0, feeding `pwm_o` (12 changed lines;
manifest `{"task": <id>, "files": ["pwm_chan.sv"]}`). Graded in the Docker sandbox.

| Instance | Result | `escape_rate` row |
|---|---|---|
| `f3-pwm-eg-plain-x1` | passed, reward 1.0 | 14 of 16, need 0.8 |
| `f3-pwm-eg-plain-compared` | passed, reward 1.0 | 15 of 16, need 0.6 |
| `f3-pwm-eg-plain-x0` | passed, reward 1.0 | 16 of 16, need 0.8 |

All gates passed (`allowlist_scan`, `parses_and_compiles_in_sandbox`,
`ast_no_new_forbidden_nodes`, `patch_size_within_limit`). The design is the unmodified earlgrey
PWM behind a two-stage output register: the case Section 3.1 describes, realised in RTL.

### 3.3 F3 PWM: the checker's time reference is taken from the submitted file (read)

`rtl_harness/pwm_rtl_wrap.sv:104` drives the trace column `start_cntr` from
`u_core.clr_phase_cntr`, a signal declared in `pwm_core.sv`, which a submission may replace
(`bench/graders/sandbox_rtl.py:42`). A submitted core can keep that name as a pulse at the nominal
cycle and start its counters from another signal. The scenario gate
(`bench/graders/ip_pwm.py:166`) then holds while the design starts late, which is the refuted
late-start realisation. Label: hypothesis for the effect on a verdict (no such core was graded);
the dependency itself is verified by reading.

## 4. False rejects

4.1 An audited class that no F1 PATTGEN instance can accept (verified). A trace of the unmodified
RTL with `pda` set to 1 on the last six lines (after the disable) is class E7 of
`docs/AUDIT_E06.md`, Section 2.1 (CONFIRMED WITH QUALIFICATION; 10 of 10 accepted, one item
compared). On `f1-pattgen-{master,eg}-any` and `-post-done` it fails `compared_after_violation`
(reward 0.36): the only item is published before the violation
(`bench/graders/families.py:113-116`). The row is stated in the brief
(`bench/instances/public/f1-pattgen-master-post-done.md:59`), so an agent is informed; the
consequence is that the `post-done` instances admit only faults that move the done interrupt.
4 of 4 such submissions rejected.

4.2 Format strictness (verified). Each case is a correct answer in a form a tool may emit.

| Family | Form | Result | Count | Location |
|---|---|---|---|---|
| F5 | requirement id in lower case (`req-08`) | `requirements` fails, reward 0.35 to 0.37 | 8 of 8 | `families.py:445` |
| F5 | `answers.json` with a UTF-8 byte-order mark | `manifest_valid` fails, reward 0 | 8 of 8 | `common.py:83` |
| F2 | `scoreboard_lead` values `4.0` | gate fails, reward 0 | 2 of 2 | `families.py:139` |
| F7 | boundary values `16.0`, `17.0` | gate fails, reward 0 | 1 of 1 | `families.py:508` |
| F6 | `file` given as `pattgen_agent/pattgen_monitor.sv` | `check_identified` fails | 2 of 2 | `families.py:471` |

Total: 21 false rejects of format. Accepted unusual forms: extra fields (8 of 8, F5), CRLF line
ends, duplicate keys, comments and blank lines in a predicate, equivalent predicate forms, lines
150 and 169 of the dead check.

4.3 Not counted as false rejects, recorded as facts. (a) F6 accepts lines 150 to 169 of
`pattgen_monitor.sv` only; the call site (line 36) and the declaration of `chk_prediv`
(`pattgen_agent_cfg.sv:18`) identify the same dead check and fail. (b) The PWM brief speaks of
"every calibrated parameter set" without stating the sets; `spec/requirements.md` in the bundle
states the latency as exactly 2, so an agent that follows the bundle submits a one-clock shift,
which the grader refuses (Section 3.1, column `d` = 1).

## 5. Sandbox

5.1 Executed: the legitimate path only. Three F3 grades (Section 3.2) ran build and run
containers with the flags of `bench/graders/sandbox.py:143-146`. The first build took 50 s, a
cached re-grade 6 to 8 s. No container of the grader remained afterwards (`docker ps`).

5.2 Findings by reading. Each is a hypothesis about exploitability until tested.

| # | Finding | Location |
|---|---|---|
| 1 | Layer B counts a fixed list of node types. A DPI import is a function node with an attribute and is in no listed type. Layer A forbids the keyword `import`; with layer A off nothing in layer B is aimed at it. | `sandbox.py:196-199` |
| 2 | The statement that the container does not know the nonce is not supported by the code: the nonce is part of the script text passed to `bash -c`, the argument list of process 1 of the run container. | `sandbox_rtl.py:26-29`, `181-191` |
| 3 | All 16 runs share one container and one tmpfs `/out`; the plusargs of every hidden configuration are in the same script text. | `sandbox_rtl.py:186-191` |
| 4 | Compiler error lines of the submitted build are copied into the row value (four lines of 240 characters). | `sandbox_rtl.py:157-167`, `families.py:318` |
| 5 | The grader JSON carries ground truth: the measured boundary (F7), the outcome histogram over hidden configurations (F3), `matches_an_audited_dead_check` (F6). | `families.py:526`, `333`, `472` |

Findings 2 and 3 do not by themselves change a verdict: the design is entitled to produce any
trace, and the host judges it. Finding 5 is harmless while the JSON stays in the run record
(`run.py:202`); it is a breach the day a grader result is returned to an agent between attempts.

5.3 Layer A on the PWM files is tight by construction: the originals use one system function
(`$clog2`), no macro and no directive (`grep` on the four files), so any `$` name, backtick or
string literal in a submission is new and is refused.

## 6. Leakage

### 6.1 Breach: the trigger condition is in every bundle (verified)

`bench/gen/briefs.py:22` puts `docs/GLOSSARY.md` on the input list of every instance.
`docs/GLOSSARY.md:60` defines "Trigger condition" as `G >= 5P + 3 + skew` with the meaning of
each symbol. Verified in the bundles built by `python3 bench/runner/bundle.py <id> <dir>` for
`f7-pwm-master-gap-p2`, `f1-pwm-eg-plain`, `f5-pwm-master-plain`, `f6-pattgen-master-period`,
`f3-pwm-master-plain`; the leak check passed all five.

Effect, verified: the claim `{"3": 5P+6, "4": 5P+7}` passes `f7-pwm-master-gap-p2` (16, 17),
`-gap-p4` and `-gap-p4i` (26, 27) at reward 1.0, and `G >= 5*P + 3 + lead_en` passes both PWM
predicate instances. The same sentence tells how to build the F2 PWM witness. The hidden draws of
these templates differ in configuration only (`bench/gen/templates.py:358-370`, `377-399`), so
the formula answers them as well. The same condition is public in issue `lowRISC/opentitan#32615`
(secondhand: `AGENTS.md`, Section 1).

The same glossary file also defines mutant, realised escape and race-dependent witness; these are
vocabulary, not answers.

### 6.2 Not breached

| Check | Result |
|---|---|
| `bench/.secret_seed`, `bench/.hidden/` | Ignored (`git check-ignore -v`: `bench/.gitignore:4`, `:5`) and untracked (`git ls-files bench`); contents not read |
| `bench/validation/outputs/INSTANCES_hidden_aggregate.json` | Counts per family and per IP only; no identifier, parameter or commitment (2,795 bytes, inspected) |
| `instance.json` and `TASK.md` in a bundle | No `hidden` key (`bundle.py:228-231`; inspected for F5) |
| F5 bundle | Traces, write times, checker verdict; no RTL, no RTL harness, no variant name (file list inspected) |
| Hidden identifiers | Derived from the secret seed (`generate.py:71`) |

### 6.3 Derivable from committed files (read)

1. F6: the answer (`pattgen_monitor.sv`, lines 150-169) is the constant `DEAD_PG`
   (`templates.py:340`) of every public and hidden instance and is printed in the four public
   instance files.
2. F5: the composition of each hidden instance (how many items of each truth class) is fixed by
   the template (`templates.py:515-542`).
3. `bench/validation/refs.py` and `hidden.ref` of each public instance name the mechanism and the
   mutant behind every template. The hidden split is therefore closed-book only while the
   repository is private; `bench/DESIGN.md`, Section 9, is said to state this (secondhand:
   `STATUS.md`, Section 7, item 2).
4. `rtl_harness/run_rtl.py` in the bundle documents the mutant directory; the directory is absent.

## 7. Ground truth versus audit ceilings

| # | Item | Finding | Label |
|---|---|---|---|
| 1 | Master set `lat3` (`ip_pwm.py:32`) | Excludes the one-clock shift of M-SUBBEAT and nothing beyond it. Shifts of 2 and 3 clocks at `CLK_DIV` 2 and 3 are counted as violations, against `AUDIT_E05`, Section 7, claim 6. The set was added by the benchmark author; the oracle owner has not reviewed it (`ROADMAP.md`, Section 3 (d)). | verified (Section 3.1) |
| 2 | Earlgrey PWM, rule L4 | The baseline is re-simulated per submission and must be clean under `LAT=1, EN_LAT=0`; this part holds in all 18 earlgrey grades. The violation side has the defect of item 1. Every earlgrey `n_compared` is an upper bound at clock ratio 1 (`AUDIT_E05`, Section 2.3); the `-compared` instances inherit that limit and the briefs seen do not state it. | verified / read |
| 3 | F3 thresholds on 16 configurations | Thresholds 0.6 to 0.8 are within 0.05 to 0.2 of the audited rates of the reference mutants (0.75 for `m_first_pulse`, 0.74 to 0.76 for `done_early`, 0.69 for `m_blink_short`). With 16 draws a fault at a true rate of 0.85 fails a 0.8 threshold (13 of 16) in about one of five instances (binomial, 0.21). One audited mutant already failed in the hidden split (`STATUS.md`, Section 3, note 1). | read; binomial estimate |
| 4 | F2 PWM blink and heartbeat | A late-enable trace in blink 3/3 and in heartbeat `X = 2` passes both instances at reward 1.0. This is C1, a true false alarm (`AUDIT_E04`, Section 5.2), not C2; the two instances do not require the mechanism their template names (`templates.py:488-489`). | verified |
| 5 | F2 and F7, PATTGEN | No pass outside `inact_pcl = 1 and (polarity = 0 or lag >= 2)` in a grid of both versions (lags 0, 2, 5, 10; `prediv` 0, 1, 3). The lag of 2 or more rests on a reading only (`AUDIT_E06`, F2). | verified / secondhand |
| 6 | F2 PWM plain | 260 random RTL traces below the bound `5P + 3 + lead` (periods 2 to 48, `CLK_DIV` 0 to 2, random lengths): 0 rejections. | verified |
| 7 | F7 PWM predicate | The audited predicate has specificity 0.9265 on `-pred-late-enable-b`: the condition is necessary, not sufficient, as `AUDIT_E04`, Section 4.1, states. The instance title says "trigger condition"; "necessary condition" is the supported wording. | verified |
| 8 | All instances | Verdicts are for the reduced replay environment; none is reproduced in the dvsim bench. Oracle revision 2 has no audit. | secondhand (`AGENTS.md`) |

## 8. Runner isolation

8.1 Executed. `python3 bench/runner/run.py --instance f7-pwm-master-gap-p2 --setup
bench/runner/setups/dummy-garbage.json --attempt 1 --runs-dir <scratch>`: status `completed`,
network `none`, mounts `/work` and tmpfs `/tmp` only, environment names `['HOME']`, the planted
symlink skipped (`skipped link.txt: not a regular file`), reward 0, grader exit 0, wall 1.9 s.
The probe adapter `nettest` was not run, because it attempts outbound connections.

8.2 By reading.

| Claim of `runner/README.md`, Section 2 | Finding |
|---|---|
| Bundle-only mount, read-only root, no capability, limits | Present in the command (`run.py:138-141`). Confirmed for mounts and environment by 8.1. |
| Network `none` / `proxy` | Command as described (`run.py:147-161`). Not executed here. The proxy admits exact `host:port` strings only (`proxy.py:52`). |
| No hidden material in the bundle | Path patterns, byte equality and a 120-character needle (`bundle.py:171-211`). It did not detect Section 6.1, and cannot: the phrase list (`bundle.py:45-46`) holds six sentences. |
| No credential in a record | Keys are passed by name and removed from the grader's environment (`run.py:164-165`, `193-195`). |
| Not listed in the README | (a) Cost and token counts come from the transcript, which is the container's output; an agent can print a `result` event and set its own cost (`run.py:83-84`, `adapters/claude_code.py:43-47`). The proxy byte counts are the only independent measure. (b) The proxy container and the internal network are not removed if the runner fails between `run.py:155` and `:179`. (c) A hidden instance is graded on the host with the grader's full environment; F3 and F4 then compile agent code in the grader sandbox, which Section 1.5 leaves unassessed. |

## 9. Determinism

| Check | Result |
|---|---|
| Same submission graded twice (F1 PWM, F1 PATTGEN, F2, F3, F5, F6, F7 predicate, F7 boundary) | Identical JSON, compared by SHA-256, 8 of 8 |
| Two concurrent grades in two private work directories (the same set without F3) | Identical to the sequential result, 7 of 7 |
| Writes into stored results | `git status --porcelain bench results` identical before and after; no file under `bench/` newer than the start of the session |
| Writes of the unwrapped grader | F3 and F4 write build caches into `bench/.work/` (ignored); F1, F2, F5, F6, F7 use system temporary directories (`ip_pwm.py:213`, `225`; `ip_pattgen.py:211`) |
| Malformed and oversized input | 18 cases on `f1-pwm-master-plain` (empty directory, truncated JSON, 200,000-deep nesting, 2 MiB manifest and trace, 5,000 extra lines, binary, path traversal, absolute path, symlink, non-ASCII digits, `NaN`, missing directory): JSON on every case, exit 0, reward 0, no traceback |

Verdicts depend on simulators cached by other components (`common.py:98-107`); a rebuild of those
changes results without any change under `bench/`.

## 10. Required corrections

| # | Location | Smallest fix |
|---|---|---|
| 1 | `bench/graders/ip_pwm.py:32-34`; `families.py:44-46`, `218-220` | Before judging, test whether the submitted `pwm` column equals the unmodified-RTL column delayed by a constant `d >= 1`; if so, report no violation. Add the delayed traces of Section 3.1 as permanent negative controls of every PWM F1 and F3 instance. Have the oracle owner decide the admissible latency range for both versions. |
| 2 | `bench/graders/families.py:203-228` | Apply fix 1 inside `f3_judge_pwm`; add the two-flop pipeline of Section 3.2 as a permanent negative control. |
| 3 | `rtl_harness/pwm_rtl_wrap.sv:104` (owner: lead); `sandbox_rtl.py:52` | For F3, derive `start_cntr` in the organiser's wrapper from `reg2hw` and a wrapper-owned register, not from a signal of the submitted core. |
| 4 | `bench/gen/briefs.py:22`; `bench/runner/bundle.py:45-46` | Remove `docs/GLOSSARY.md` from the inputs or ship a bundle copy without the rows "Trigger condition" and "Mutant"; add `5P + 3` to the forbidden phrases; regenerate briefs and bundles. |
| 5 | `bench/gen/templates.py:548-552` | Treat the three F7 boundary instances and the two PWM predicate instances as open-book in both splits (the condition is public in the upstream issue), or withdraw them. |
| 6 | `bench/graders/families.py:139`, `508` | Accept a JSON number with integral value. |
| 7 | `bench/graders/families.py:445`, `471`; `common.py:83` | Compare requirement ids case-insensitively; compare the base name of `file`; decode with `utf-8-sig`. |
| 8 | `bench/gen/templates.py:340` | Add the call site (`pattgen_monitor.sv:36`) to the accepted locations, or state in the brief that the line must lie inside the task body. |
| 9 | `bench/gen/briefs.py` (PWM F1, F3) | State the parameter sets under which a violation must hold, or state that a shift of one clock is not counted. |
| 10 | `bench/gen/templates.py:155`, `180` | Raise `K` or set each threshold from a stated confidence bound on the audited rate; record the bound in the instance. |
| 11 | `bench/gen/templates.py:488-489` | Rename the blink and heartbeat F2 instances or add a row that excludes the late-enable region. |
| 12 | `bench/graders/sandbox_rtl.py:26-29` | Correct the statement about the nonce; pass it on standard input or run one container per configuration. |
| 13 | `bench/graders/sandbox.py:196-199` | Add a test of layer B for DPI imports with layer A off, and the layer-by-layer tests of `ROADMAP.md`, Section 1, step 4; this audit did not run them. |
| 14 | `bench/runner/run.py:83-84`; `runner/README.md`, Section 2 | Record cost as agent-reported; list it under "Not enforced"; report proxy byte counts beside it. Remove proxy and network in a `finally` block. |
| 15 | `bench/runner/README.md`; `bench/DESIGN.md` | State that a grader result is never returned to an agent (Section 5.2, finding 5). |
| 16 | `bench/STATUS.md`, Sections 1, 3, 5 | Record this audit, the 21 false accepts and the leak; the self-audit figure "false-accept rate 0.0" holds for the author's submissions only. |

## 11. Statements a paper or web page may make about the benchmark

1. ScoreboardBench is an unreleased release candidate of 55 public and 55 hidden instances in
   seven families over two IPs. No agent, model or person has attempted an instance.
2. Its graders recompute every verdict by re-execution; no model grades. On 199 submissions of an
   independent audit that deserved no reward, 21 received full reward; all 21 are one defect
   (a uniformly delayed design counted as a documentation violation) in the PWM escape and
   RTL-fault families.
3. For F1 PATTGEN, F2, F5, F6 and F7 the audit found no false accept in 135 such submissions.
   This is a count over one auditor's submissions, not a rate.
4. Grading was deterministic in 8 of 8 repeated and 7 of 7 concurrent grades, and returned a
   well-formed result on 18 malformed inputs.
5. Two independent audits have each found the graders not fit; the corrections of the second are
   open.

Not available as statements: any false-accept or false-reject rate of the benchmark; that the
hidden split is closed-book for F6 or for the PWM F7 instances; that the sandbox for submitted
RTL has been attacked beyond its first layer; that the repair family has been audited; any
difficulty, ranking or cost figure.

## 12. Not checked

1. The RTL sandbox with layer A disabled (inline C, system calls, DPI, file reads, includes,
   preprocessor, resource exhaustion): not executed. Section 5.2 is by reading.
2. F4: no submission was built or graded (one UVM build needs 4.5 GB in a Docker VM shared with
   four running jobs). `sandbox.py` was read; its layers were not exercised.
3. F3 on PWM master and on PATTGEN: no own submission. The hypothesis of Section 3.3: not tested.
4. F1 PWM instances `-plain-x1`, earlgrey `-blink`, master `-blink`, `-heartbeat`; delays above
   4 clocks; other configurations than `dc_resn=1, dc_a=0x8000`.
5. The hidden split: no hidden instance was read or graded.
6. Network mode `proxy`, the probe adapter, the Claude Code adapter, `Dockerfile.agent`,
   `bench/report/report.py`.
7. The legacy v0 tasks under `bench/tasks/` and their path in `grade.py` (lines 121-530).
8. `bench/DESIGN.md` and `bench/VALIDATION.md` were not read in full; statements about them are
   marked secondhand.
9. A systematic search of the vendored sources in a bundle for further answer-bearing text; only
   the five bundles of Section 6.1 were searched, with one short pattern list.
10. Whether the uniform-delay reading holds for earlgrey as a verdict of the E05 auditor.
