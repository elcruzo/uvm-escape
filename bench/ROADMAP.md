# ScoreboardBench: what a v0.1 release requires

Date: 2026-11-24 (fourth edition, after `bench/AUDIT_03.md`). **Status (fifth edition, 2026-11-24): third audit (`bench/AUDIT_03.md`): not fit; F1 and F3 on PWM and F4 are suspended; corrections applied to the remaining families; not re-audited.** The first steps are now: the PWM oracle owner's decisions (`bench/STATUS.md`, requested oracle corrections); a fourth independent audit of the remaining families; an audit of F4 with compiled submissions. Steps 3 to 12 of Section 1 below are of the third edition and follow those.

Third edition: Status: **second audit: not fit;
corrections applied; not re-audited.** Two independent audits have each found the graders not fit
(`bench/AUDIT_01.md`, `bench/AUDIT_02.md`). **No agent has been evaluated.** Nothing here is a result.

Section 1 lists the steps that remain, in order. Sections 2 to 10 give, per topic, what is done,
what is open, and the criterion for closing it; each carries a line "After the second audit".
No date is attached to any item.

## 1. Steps remaining to a v0.1 release, in order

| # | Step | Who | State |
|---|---|---|---|
| 1 | Independent audit of the expansion with an attacker's brief. | A separate agent | **Done: `bench/AUDIT_02.md`, not fit.** |
| 2 | Correction of its 16 findings; regeneration and re-validation of both splits; permanent controls for each exploit. | Benchmark agent | **Done, not re-audited** (`bench/STATUS.md`, Section 3). |
| 3 | **Third independent audit.** Scope: the corrections; and what the second audit did not assess: F4, F3 on PWM master and on PATTGEN, the sandboxes beyond the first layer, the hidden split, network mode `proxy`, the report generator. First targets: `bench/STATUS.md` does not rank them; the final report of the correction session does. | A separate agent | Open |
| 4 | Decision of the PWM oracle owner on the admissible output latency range for both versions (the benchmark uses the documented minimum plus 0 to 8 clocks). | Oracle agent, lead | Open |
| 5 | Three valid submissions per family written by someone other than the grader's author. | Independent author | Open |
| 6 | Mutation of the grader's own code with the validation sets as test suite. | Benchmark agent | Open |
| 7 | Freeze: one tag over graders, sandboxes, adapters, generator, replay sources, oracles and public instances. | Lead | Open |
| 8 | Build of `bench/runner/Dockerfile.agent`; one smoke run of the Claude Code adapter on one public instance with a capped budget. First paid action; needs the owner's key and consent. | Owner | Open |
| 9 | Decision on the campaign: setups, attempts (3), limits, price table, whether open-book instances are run. | Owner | Open |
| 10 | New secret seed by the organiser; hidden split generated and validated; commitment published. | Organiser | Open |
| 11 | Campaign; every run record kept; exclusions listed; cost reported as agent-reported beside the proxy byte counts. | Organiser | Open |
| 12 | Report with the mandatory statements, the open-book separation, and review by a verification engineer. | Lead, owner | Open |

Admission of SPI Host and CSRNG instances is not on this path (Section 7).

After the second audit, per section: Section 2: the RTL sandbox was tested layer by layer (eight
payloads); layer B of the scoreboard sandbox was shown not to stop a DPI import and a gate was
added to F4; open items (b) and part of (a) are closed by the author, not by an audit. Section 3:
the latency rule replaces the one-clock set; open item (d) is superseded by step 4 above.
Section 4: the control family of constant delays is permanent; items (a) to (e) remain, (e) is
addressed by K = 32 and a stated confidence bound. Section 5: 11 templates are no longer drawn;
the seed was replaced. Section 8: the glossary breach is closed and a systematic scan exists;
item (c) is addressed by that scan with the limits stated in `bench/runner/README.md`, Section 2.1.
Section 9: cost is labelled agent-reported.

## 2. Sandbox and parsing of submitted code (audit F2)

| | |
|---|---|
| Done | Scoreboards (F4, legacy repair): four layers, each tested with the earlier ones off (`bench/VALIDATION.md`, Part I, Section 4). RTL (F3): the same four layers specialised to the RTL harness (`sandbox_rtl.py`); the audit's code-execution patterns, a testbench reference and an `include` are stopped by the lexical layer. Predicates (F7): an interpreter over a syntax whitelist; `eval` is not called. |
| Open | (a) Independent re-audit. (b) `sandbox_rtl.py` layers B to D with layer A off: not tested. (c) A parser-based replacement for the lexical scans, or a measurement of the legitimate submissions they reject (one such rejection was found and relaxed: a struct member access in a mutant). (d) A seccomp profile and a user namespace beyond Docker's defaults. (e) An x86-64 image. (f) Layer B does not see a construct in a function nothing calls. (g) The UVM build needs several GiB and was slow or killed on a shared Docker VM. (h) F4 exists for the master PWM scoreboard only. |
| Criterion | A second agent or person, given the sandbox code and one day, produces no submission that reads organiser material, writes outside the container, forges a verdict or a trace, or learns a hidden configuration beyond the register values its design is driven with. |

## 3. Escape tasks and oracle calibration (audit F1)

| | |
|---|---|
| Done | Rule G0 is in every escape, RTL-fault and dead-check grader. The earlgrey oracle parameters of `docs/RESULTS_E05.md`, Section 3.1, are applied (`ip_pwm.py`): a violation must hold under the documentation set and under the implementation latencies. The PATTGEN baseline is judged under both latency settings (`docs/RESULTS_E06.md`, Section 3.1). The two suspended earlgrey tasks are superseded by the F1 instances `f1-pwm-eg-*`. Permanent controls: unmodified RTL output; a faithful earlgrey trace that the uncalibrated oracle reports; the refuted classes. All fail. |
| Open | (a) Re-audit. (b) The calibrations are those of E05 and E06 on sampled configurations (300 per order; 1200); a region of the configuration space in which the oracle reports the unmodified RTL costs the submitter a valid witness (the baseline row fails) and cannot produce a false pass. (c) The oracle revisions in use have no independent audit of their own (`MEMORY.md`, P30). (d) The master parameter set `LAT_MIN=2, LAT_MAX=3` was added by the benchmark's author from the audit's refutation of M-SUBBEAT; the oracle owner has not reviewed it. |
| Criterion | For each escape instance: a set of unmodified-RTL traces across its region on which the specification layer reports nothing, and that set fails the instance. |

## 4. Grader self-audit

| | |
|---|---|
| Done | Per instance: at least two valid references and at least four adversarial submissions, each aimed at one row; figures per family in `bench/VALIDATION.md`, Part II, Section 12. The validation found one false reject and one false accept of the new graders, both corrected (Section 13 there). |
| Open | (a) Valid submissions from independent authors. (b) Mutation of the grader's code. (c) Rows whose only adversarial test is a malformed manifest. (d) Unique-answer families (F5, F7 boundary) have one correct answer; their second reference is not independent. (e) Thresholds (escape rates, reject rate, specificity) are set from the author's measurements of the audited mutants and conditions; no sensitivity analysis. |
| Criterion | Published per family and per row: kill rate with the number of adversarial submissions, false-reject rate with the number of independent valid submissions, every surviving mutant of the grader listed. |

## 5. Hidden split

| | |
|---|---|
| Done | Deterministic generator with a secret seed that is not versioned; commitment in every hidden instance; hidden instances validated by the same procedure; aggregate published without identifiers (`bench/DESIGN.md`, Section 8). |
| Open | (a) The seed in use is the reference workstation's and was created by the benchmark's author; a campaign needs a seed the author of an evaluated agent has not seen. (b) Disclosure and replacement schedule. (c) One draw per template was generated and validated; the variance of difficulty across draws is unknown. (d) Hidden instances vary parameters of known templates; they are not new findings. |
| Criterion | A submission tuned to the public instance of a template fails the hidden instances of that template where the hidden material differs (F3 configurations, F4 sets, F5 traces, F7 samples), demonstrated by a control. Not demonstrated. |

## 6. Paired controls

| | |
|---|---|
| Done | False-alarm direction: F7 (`always true` and `always false` both fail; integer boundary with "none below"). F5 mixes the four ground-truth classes, so "always blame the checker" and "always blame the design" fail. |
| Open | Escape direction: no instance whose correct answer is "no escape exists within the bound". The audits state that no bounded guarantee exists in that direction. |
| Criterion | A setup that answers "defect found" on every task scores below a setup that answers correctly on the controls. |

## 7. Scale and attempts

| | |
|---|---|
| Done | 55 public instances from 55 templates over PWM and PATTGEN, both versions; the same number of hidden instances at one draw per template. Three attempts per (setup, task) is the rule; the report refuses a ranking below it. Counts: `bench/STATUS.md`. |
| Open | (a) Near-duplicate templates (F4: one defect class; F6: one dead check; F7 boundary: one class). (b) SPI Host and CSRNG: 10 provisional drafts; admission after the audits of E07 and E08, an adapter per IP, and validation. (c) Findings produced and withheld until after an evaluation. |
| Criterion | A results table in which the top setups are separable, or an explicit statement that they are not. |

## 8. Contamination

| | |
|---|---|
| Done | Canary in every instance, brief and bundle. Open-book label; separate reporting of open-book and hidden results; policy for the day the repository is public (`bench/DESIGN.md`, Section 9). Bundles are built from an allow-list, sanitised and leak-checked. |
| Open | (a) Canary in the legacy task files and Part I validation files. (b) Training-cutoff and retention fields per setup are free text to be filled by the owner. (c) No systematic search of the vendored sources and tool sources for answer-bearing comments. (d) Whether the written requirement files give away answers of F5. |
| Criterion | For each published result: the model's cutoff against the date each mechanism document became public. |

## 9. Runner, cost, image

| | |
|---|---|
| Done | `bench/runner/`: bundle, container, proxy, collection, grading, run record; dummy-agent verification; isolation probe. `bench/report/`: tables, JSON, figures, attempt rule, exclusions, dummy watermark. Price table with source and date for four Claude models. |
| Open | (a) The agent image is not built. (b) The Claude Code adapter has not been run against a model. (c) No adapter for another CLI. (d) Cost per attempt is an estimate from assumed turn counts. (e) Container compute in core-hours is not recorded. (f) The agent-side build of the UVM replay engine inside the container is not verified. |
| Criterion | `$/task` and `$/attempt` per setup from run records, with the price table and its date. |

## 10. Freeze, oracle, independence

| | |
|---|---|
| Open | (a) A freeze under one tag. The graders call simulators cached by other components and refuse to rebuild them; a change of those components changes verdicts silently until the instances are validated again. (b) An audit of oracle revision 2 (PWM) and of the PATTGEN oracle revision in use. (c) All families inside the container; F1, F2, F5, F6 and F7 run on the host. (d) The replay engines reproducible from `scripts/setup.sh`. (e) Review by a verification engineer: every component, audit and grader was produced by AI agents under one lead. (f) A human baseline. (g) A collision check of the name. |
