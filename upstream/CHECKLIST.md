# Checklist before filing

Status on 2026-11-23: nothing has been filed, posted, committed or pushed. The only network
accesses were read-only: the issue templates and issue/PR search of lowRISC/opentitan through
`gh`, the raw template file at the pinned commit, and the two source fetches of `repro/repro.py`
(lowRISC/opentitan and verilator/uvm, by commit hash).

## 1. Decisions for the owner

| # | Question | Notes |
|---|---|---|
| 1 | Is this repository public, or will the reproducer be published separately? | The issue draft contains the placeholder `REPRODUCER_LINK` in two places. `upstream/repro/` has no dependency outside its own directory (172 kB, 20 files) and can be published as a small repository. A gist is a poor fit because of the subdirectories. |
| 2 | Is the wording of `ISSUE_DRAFT.md` acceptable? | In particular: the title; the statement that the full bench was not run; the reachability estimate; the sentence in "Minor observation" that this may be a known limitation. |
| 3 | Which GitHub account files it? | The read-only queries used the token of the account `elcruzo`. The draft names Ayomide Caleb Adekoya as reporter. |
| 4 | Which template? | The repository offers "General Issue" (title `[component] Title`, one "Description" field), "Test Triage", "Chip-Level / SiVal Test" and "Darjeeling". The draft is written for "General Issue". "Test Triage" asks for a dvsim command with a failing seed, which does not exist. |
| 5 | Keep the suggested fix in the issue? | See Section 3. It removes every rejection in the dataset, and no accepted run becomes rejected, but in blink mode it does so without checking the late-enabled pulses. The draft states this. |
| 6 | Licence of the published reproducer. | The bundle states Apache-2.0 and contains two files generated from OpenTitan sources (`pwm_reg_pkg.sv`, `pwm_ral_pkg.sv`). Confirm the notice text in `repro/README.md`. |
| 7 | File an issue at all, or ask first? | See Section 4. An alternative is a question to the PWM DV maintainers on whether the behaviour is a known limitation. |

## 2. Search for existing issues (done 2026-11-23, read-only)

Queries, all with `--repo lowRISC/opentitan`:

- `gh search issues`: "pwm scoreboard", "pwm did not MATCH", "pwm synchronized", "pwm_scoreboard",
  "pwm dv late enable", "pwm SettleTime", "pwm ignore_state_change", "pwm_en scoreboard",
  "pwm dv in:title", "pwm test-triage", "pwm_rand_output", "pwm_phase", "pwm_smoke", "pwm monitor",
  "pwm false failure", "pwm mismatch", "pwm_stress_all", "pwm_perf", and "pwm in:title" restricted
  to open issues.
- `gh search prs`: "pwm scoreboard", "pwm_scoreboard synchronized", "pwm dv in:title".
- `gh issue list --search pwm --state open`.

**Result: no existing issue covers this finding.** No issue mentions `synchronized`,
`SettleTime`, `ignore_state_change`, "did not MATCH" or a late enable in the PWM bench.

Related items, none a duplicate:

| Number | Kind | State | Title | Relation |
|---|---|---|---|---|
| #13588 | issue | open | [dv/pwm] Post V2S TODO list | General PWM DV to-do list (coverage, UNR). Does not mention the scoreboard synchronisation. |
| #28311 | issue | open | RFC: Phase-Aligned PWM Disable | Design RFC on disabling a channel mid-pulse. Different subject; the DV skew on disable is related background only. |
| #22680, #22645 | issue | open | [pwm] V3 Signoff / D3 Signoff | Sign-off tracking. |
| #11279 | issue | closed (2022) | [pwm/dv] pwm failing V2 tests, potential corner case | Intermittent failure from an uncompared item in the TLM FIFO; a different scoreboard generation. |
| #13200, #13434, #6526, #9765, #10062, #12067 | issue | closed (2021-2022) | Duty-cycle and heartbeat questions | Predate the current scoreboard. |
| #25718 | PR | merged (2025-01) | [dv,pwm] DV improvements for PWM | Rewrote the monitoring and checking; its description says some sequences fail "on account of the initial pulse cycle being hard to predict because of the CDC and channel reprogramming/start up behavior". |
| #25815 | PR | closed (2025-01) | [dv,pwm] Synchronize to monitor pulses when blink state changes | Describes raising `SettleTime` because "one in 1500" seeds needed 4 pulse cycles at the fastest counter setting, and "Once synchronized, no further discrepancy ... is tolerated, until a further configuration change occurs". This is the origin of the mechanism in the draft. The PR shows as closed, not merged; the same logic is present at the pinned commit. By which route it arrived was not checked. |

Suggested before filing: repeat the first two queries, and look at who authored #25718 and
#25815, since that maintainer is the natural addressee. The draft does not @-mention anyone.

## 3. Evaluation of the suggested fix

Change: one added line, `synchronized[ii] = 1'b0;`, in the block that detects a rising
`PWM_EN` bit (`upstream/fix_eval/suggested_fix.patch`, against the upstream template).
Method: `upstream/fix_eval/eval_fix.py` builds two replay binaries under
`upstream/fix_eval/build/`, one with the unmodified scoreboard and one with
`upstream/fix_eval/patched/pwm_scoreboard.sv` placed first on the include path, and replays the
990 runs of `results/e02_late_enable.json` and three formal witnesses of `results/e03/` with
both. `harness/replay` is imported read-only and was not edited. The Verilator dependency files
confirm which scoreboard each binary read (`build/*/scoreboard_source.txt`). Raw results:
`upstream/fix_eval/fix_eval_results.json`; summary: `upstream/fix_eval/summary.txt`.

The rebuilt unmodified binary reproduces the stored verdict and `n_compared` in 990 of 990 runs.

| Runs with the unmodified scoreboard | Count | With the change | `n_compared` |
|---|---|---|---|
| (a) False alarms (rejected, oracle reports nothing) | 217 | 217 accepted, 0 rejected | Total 877 -> 4025 (the runs now continue to the end) |
| of which at CDC-realistic lead (3 to 4 cycles) | 108 | 108 accepted | |
| Rejected with a silent-default deviation (blink) | 30 | 30 accepted | Total 133 -> 91 |
| (b) Accepted, trigger condition not met | 627 | 627 accepted | Identical in every run (total 8593 on both sides) |
| (b) Accepted, trigger condition met, plain mode | 96 | 96 accepted | Exactly 4 fewer per run (2148 -> 1764) |
| (b) Accepted, trigger condition met, blink `X=3, Y=3` | 20 | 20 accepted | 21 fewer per run (485 -> 65) |
| Formal witnesses (E03) | 3 | 3 accepted | 6 -> 3 (the traces end shortly after the enable) |

Totals for (b): 743 accepted before, 743 accepted after, none newly rejected; compared items
11226 -> 10422.

Checks lost:

1. Plain mode: the four items after a late enable are no longer compared. This is the settle
   window that already applies to a channel enabled early. Not regarded as a loss.
2. Blink mode (`X=3, Y=3`, the only blink configuration in the dataset): after a late enable the
   changed scoreboard compares nothing. The unmodified scoreboard compared the items after a
   late enable in these runs (and accepted 20, rejected 45). It compares nothing at all in the
   115 blink runs where the trigger condition is not met, with or without the change. So the
   change removes checking that existed only as a side effect of the stale flag, and for this
   configuration the 45 blink rejections disappear because nothing is compared, not because the
   late-enabled pulses were checked and found correct.
3. Spot check of detection after a late enable with the change (plain mode, one pulse corrupted
   well after the enable): removed pulse at period 2, detected; stretched pulse at period 4,
   detected; stretched pulse at period 8, detected; stretched pulse at period 2, **not detected**
   by either version, also not with an early enable (the monitor reports the merged pulse as a
   normal item). The last point is unrelated to the change, is unexamined, and is not in the
   draft beyond one sentence.

Verdict on the fix: adequate for plain mode in this dataset; for blink mode it is no worse than
the existing treatment of an early-enabled channel but adds no checking. It is kept in the draft
as a suggestion with these caveats. Not evaluated: several channels, several `PWM_EN` writes,
heartbeat mode, blink with large `X`/`Y`, the dvsim bench.

## 4. Points that weaken the case

1. The failure has not been reproduced in the dvsim bench. The directed sequence in the draft
   has never been compiled.
2. The estimated rate in the existing regression is about 5e-5 per seed, with every constant
   read from source. It could be zero.
3. Upstream comments (`pwm_scoreboard.sv.tpl` lines 25-28, `pwm_base_vseq.sv.tpl` lines 207-209)
   and PRs #25718 and #25815 show that the maintainers know the scoreboard and the DUT see enable
   changes at different times. They may classify this as a known limitation.
4. The lead of the scoreboard over the DUT (3 to 4 core cycles) and the write-to-write latency
   are derived from reading, not simulated.
5. The documentation sentence at `theory_of_operation.md` line 136 is self-referential as
   written; the draft relies on lines 135, 137 and 169-171 instead.
6. The suggested fix does not restore checking in blink mode (Section 3).

## 5. Facts to re-verify on the day of filing

| # | Item | How |
|---|---|---|
| 1 | The template on master still matches the pinned commit at the cited lines | Compare `hw/ip_templates/pwm/dv/env/pwm_scoreboard.sv.tpl` on master with `upstream/fix_eval/ref/pwm_scoreboard.sv.tpl` (sha256 `30d7412b...9387b`); if it moved, update line numbers and permalinks or keep the pinned permalinks only. |
| 2 | Line numbers | Verified today: the rendered `pwm_scoreboard.sv` equals the template after replacing `${module_instance_name}` by `pwm`; 17 occurrences on 17 lines, line count 610 in both. `AUDIT_01.md` and `RESULTS_E02.md` say 14; the count of 17 is the correct one and the draft uses it. |
| 3 | Reproducer runs from a clean directory | `cd upstream/repro && rm -rf build && python3 repro.py --with-suggested-fix`; last run 2026-11-23, exit status 0, output in `repro/sample_output/run.txt`. |
| 4 | Provenance of `repro/harness/pwm_ral_pkg.sv` | The command that generated it is not recorded in this repository. The README says so. |
| 5 | Line 384 of the fatal, 163 and 174 of the enable messages | Present in `repro/sample_output/late_enable_p2.replay.log`. |
