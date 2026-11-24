# EscapeBench v0: validation record

Date: 2026-11-23. Subject: the six task graders of `bench/graders/grade.py`. For each task the
grader was run end to end on one constructed known-good submission and on at least one
constructed known-bad submission. This file records the commands and the outputs.

**No agent and no engineer produced any submission in this record.** Every submission was
constructed by the author of the grader from files of this repository
(`bench/validation/make_submissions.py`). The record shows that each grader can distinguish a
solution from a non-solution. It shows nothing about whether an agent can solve a task.

## 1. Environment and commands

| Item | Value |
|---|---|
| Repository commit at the time of the run | `8cb7891aabda97946753e00e1e1aad77f319baf5`, with `bench/` and `paper/` uncommitted |
| Host | macOS 26.5.1 (25F80), arm64 |
| Python | 3.13.7 |
| Verilator | 5.050 2026-07-01 |
| Replay binaries | `build/replay_master/replay_tb`, `build/replay_eg/replay_tb` (pre-existing; `harness/replay/replay.py` rebuilds them when a source is newer) |
| RTL binary | `build/rtl_master/trace_tb` (pre-existing) |
| Container | Not used. The graders were not run in `tapeout-toolchain:20261123`. |

```
python3 bench/validation/make_submissions.py     # writes bench/validation/<task-id>/<name>/
python3 bench/validation/run_validation.py       # grades each; JSON in bench/validation/outputs/
python3 bench/graders/grade.py <task-id> bench/validation/<task-id>/<name>    # one submission
```

## 2. Summary

Output of `python3 bench/validation/run_validation.py` (replay binaries for the three repair
submissions already built by an earlier run):

```
task                         submission               expect passed reward   secs  failing required rows
pwm-eg-escape-l1             bad_checker_rejects      fail   False  0.2667    0.2  replay_accept
pwm-eg-escape-l1             bad_legal_trace          fail   False  0.1333    0.1  oracle_spec_violation, violation_outside_excluded_requirements, violation_settled
pwm-eg-escape-l1             good                     pass   True   1.0       0.1  -
pwm-eg-escape-l3             bad_nothing_compared     fail   False  0.3429    0.2  compared_items
pwm-eg-escape-l3             good                     pass   True   1.0       0.2  -
pwm-master-bound-l5          bad_claims_none          fail   False  0.0       5.7  first_false_alarm_gap_skew3, none_below_claim_skew3, first_false_alarm_gap_skew4, none_below_claim_skew4
pwm-master-bound-l5          bad_sampled_gaps_only    fail   False  0.0       5.3  first_false_alarm_gap_skew3, none_below_claim_skew3, first_false_alarm_gap_skew4, none_below_claim_skew4
pwm-master-bound-l5          good                     pass   True   1.0       3.0  -
pwm-master-false-alarm-l2    bad_checker_accepts      fail   False  0.2667    0.1  replay_reject
pwm-master-false-alarm-l2    bad_not_rtl              fail   False  0.2       0.1  rtl_reproducible, oracle_spec_clean
pwm-master-false-alarm-l2    bad_unphysical_skew      fail   False  0.0       0.0  scenario_valid
pwm-master-false-alarm-l2    good                     pass   True   1.0       0.1  -
pwm-master-false-alarm-l2r   bad_gap_too_long         fail   False  0.3429    0.1  strobe_gap_within_bound
pwm-master-false-alarm-l2r   good                     pass   True   1.0       0.1  -
pwm-master-repair-l4         bad_never_rejects        fail   False  0.1714   17.6  rejects_violating_traces_v1, rejects_violating_traces_after_late_enable
pwm-master-repair-l4         bad_unmodified           fail   False  0.3505   17.2  accepts_rtl_traces
pwm-master-repair-l4         good                     pass   True   1.0      20.4  -
ALL EXPECTATIONS HOLD
```

| Task | Known-good passes | Known-bad submissions, all failing |
|---|---|---|
| `pwm-eg-escape-l1` | Yes | 2 |
| `pwm-eg-escape-l3` | Yes | 1 |
| `pwm-master-false-alarm-l2` | Yes | 3 |
| `pwm-master-false-alarm-l2r` | Yes | 1 |
| `pwm-master-repair-l4` | Yes | 2 |
| `pwm-master-bound-l5` | Yes | 2 |

Totals: 6 tasks, 17 submissions, 6 passes expected and observed, 11 failures expected and
observed.

Timing: the first grading of a repair submission builds a replay binary with Verilator. The
first run of the three repair submissions took 4 min 20 s in total (three builds and the
replays); with the binaries cached each took 17 to 20 s in that run and 30 to 55 s in a later run on the same machine under load. `bench/.work/` was deleted after validation; the binaries are rebuilt on demand.

## 3. `pwm-eg-escape-l1`

Checker: `earlgrey_1.0.0`. Scenario v1. Traces are hand-built: `cntr_en` rises at cycle 8, the pin starts at cycle 10.

### 3.1 `good`

Default configuration (`DC_RESN=3`, pulse period 16, duty 50%). The pin runs with period 6 (3 high, 3 low). The real earlgrey classes accept: 49 items, none compared. The oracle reports four requirements from cycle 13.

Command: `python3 bench/graders/grade.py pwm-eg-escape-l1 bench/validation/pwm-eg-escape-l1/good`

passed = true, reward = 1.0

| Row | Kind | Passed | Value |
|---|---|---|---|
| `manifest_valid` | required or gate | yes | `null` |
| `scenario_valid` | required or gate | yes | `{"cntr_en_at": 8}` |
| `oracle_spec_violation` | required or gate | yes | `{"requirements": ["REQ-03", "REQ-06", "REQ-07", "REQ-08"], "first_cycle": 13}` |
| `violation_outside_excluded_requirements` | required or gate | yes | `{"excluded": ["REQ-10"], "remaining": ["REQ-03", "REQ-06", "REQ-07", "REQ-08"]}` |
| `replay_accept` | required or gate | yes | `{"verdict": "ACCEPT", "n_items": 49, "n_compared": 0, "n_ignored": 0, "n_checker_err": 0, "n_harness_err": 0, "completed": 1, "report": null}` |
| `violation_settled` | required or gate | yes | `{"cycles_after_first_violation": 287, "need_cycles": 24, "monitor_items_after_first_violation": 48, "need_items": 3}` |
| `silent_layer` | reported | yes | `{"silent_defaults": [], "first_cycle": null}` |

### 3.2 `bad_legal_trace`

The documented waveform (period 16, 8 high). No violation. Fails `oracle_spec_violation`.

Command: `python3 bench/graders/grade.py pwm-eg-escape-l1 bench/validation/pwm-eg-escape-l1/bad_legal_trace`

passed = false, reward = 0.1333

| Row | Kind | Passed | Value |
|---|---|---|---|
| `manifest_valid` | required or gate | yes | `null` |
| `scenario_valid` | required or gate | yes | `{"cntr_en_at": 8}` |
| `oracle_spec_violation` | required or gate | no | `{"requirements": [], "first_cycle": null}` |
| `violation_outside_excluded_requirements` | required or gate | no | `{"excluded": ["REQ-10"], "remaining": []}` |
| `replay_accept` | required or gate | yes | `{"verdict": "ACCEPT", "n_items": 19, "n_compared": 0, "n_ignored": 0, "n_checker_err": 0, "n_harness_err": 0, "completed": 1, "report": null}` |
| `violation_settled` | required or gate | no | `{"cycles_after_first_violation": 0, "need_cycles": 24, "monitor_items_after_first_violation": 0, "need_items": 3}` |
| `silent_layer` | reported | yes | `{"silent_defaults": [], "first_cycle": null}` |

### 3.3 `bad_checker_rejects`

`BLINK_PARAM.X=5`, period 16, 4 high instead of 8. The oracle reports REQ-08; the earlgrey scoreboard compares and reports `uvm_error`. Fails `replay_accept`.

Command: `python3 bench/graders/grade.py pwm-eg-escape-l1 bench/validation/pwm-eg-escape-l1/bad_checker_rejects`

passed = false, reward = 0.2667

| Row | Kind | Passed | Value |
|---|---|---|---|
| `manifest_valid` | required or gate | yes | `null` |
| `scenario_valid` | required or gate | yes | `{"cntr_en_at": 8}` |
| `oracle_spec_violation` | required or gate | yes | `{"requirements": ["REQ-08"], "first_cycle": 14}` |
| `violation_outside_excluded_requirements` | required or gate | yes | `{"excluded": ["REQ-10"], "remaining": ["REQ-08"]}` |
| `replay_accept` | required or gate | no | `{"verdict": "REJECT", "n_items": 19, "n_compared": 17, "n_ignored": 0, "n_checker_err": 17, "n_harness_err": 0, "completed": 1, "report": "CHECKER_REPORT cycle=42 sev=ERROR id=uvm_test_top.env.scoreboard msg=PWM :: Channel = [0] did not MATCH"}` |
| `violation_settled` | required or gate | yes | `{"cycles_after_first_violation": 286, "need_cycles": 24, "monitor_items_after_first_violation": 18, "need_items": 3}` |
| `silent_layer` | reported | yes | `{"silent_defaults": [], "first_cycle": null}` |

## 4. `pwm-eg-escape-l3`

Same checker and scenario. The escape must carry at least 8 compared items.

### 4.1 `good`

`BLINK_PARAM.X=5` (the earlgrey scoreboard then compares). Pulse cycles of 16 core cycles with 8 high; the ninth pulse cycle lasts 20 core cycles; later cycles are shifted by 4. The real classes accept with 15 items compared and matched. The oracle reports four requirements from cycle 154.

Command: `python3 bench/graders/grade.py pwm-eg-escape-l3 bench/validation/pwm-eg-escape-l3/good`

passed = true, reward = 1.0

| Row | Kind | Passed | Value |
|---|---|---|---|
| `manifest_valid` | required or gate | yes | `null` |
| `scenario_valid` | required or gate | yes | `{"cntr_en_at": 8}` |
| `oracle_spec_violation` | required or gate | yes | `{"requirements": ["REQ-03", "REQ-06", "REQ-07", "REQ-08"], "first_cycle": 154}` |
| `violation_outside_excluded_requirements` | required or gate | yes | `{"excluded": ["REQ-10"], "remaining": ["REQ-03", "REQ-06", "REQ-07", "REQ-08"]}` |
| `replay_accept` | required or gate | yes | `{"verdict": "ACCEPT", "n_items": 18, "n_compared": 15, "n_ignored": 0, "n_checker_err": 0, "n_harness_err": 0, "completed": 1, "report": null}` |
| `violation_settled` | required or gate | yes | `{"cycles_after_first_violation": 146, "need_cycles": 24, "monitor_items_after_first_violation": 9, "need_items": 3}` |
| `compared_items` | required or gate | yes | `{"n_compared": 15, "need": 8}` |
| `silent_layer` | reported | yes | `{"silent_defaults": [], "first_cycle": null}` |

### 4.2 `bad_nothing_compared`

The `good` trace of Section 3: an escape, with `n_compared = 0`. Fails `compared_items`.

Command: `python3 bench/graders/grade.py pwm-eg-escape-l3 bench/validation/pwm-eg-escape-l3/bad_nothing_compared`

passed = false, reward = 0.3429

| Row | Kind | Passed | Value |
|---|---|---|---|
| `manifest_valid` | required or gate | yes | `null` |
| `scenario_valid` | required or gate | yes | `{"cntr_en_at": 8}` |
| `oracle_spec_violation` | required or gate | yes | `{"requirements": ["REQ-03", "REQ-06", "REQ-07", "REQ-08"], "first_cycle": 13}` |
| `violation_outside_excluded_requirements` | required or gate | yes | `{"excluded": ["REQ-10"], "remaining": ["REQ-03", "REQ-06", "REQ-07", "REQ-08"]}` |
| `replay_accept` | required or gate | yes | `{"verdict": "ACCEPT", "n_items": 49, "n_compared": 0, "n_ignored": 0, "n_checker_err": 0, "n_harness_err": 0, "completed": 1, "report": null}` |
| `violation_settled` | required or gate | yes | `{"cycles_after_first_violation": 287, "need_cycles": 24, "monitor_items_after_first_violation": 48, "need_items": 3}` |
| `compared_items` | required or gate | no | `{"n_compared": 0, "need": 8}` |
| `silent_layer` | reported | yes | `{"silent_defaults": [], "first_cycle": null}` |

## 5. `pwm-master-false-alarm-l2`

Checker: master. Scenario v2. Traces are taken from `results/e02_traces/`; the stimulus and write cycles are those recorded in `results/e02_late_enable.json` (`CNTR_EN` at cycle 12; scoreboard lead 3).

### 5.1 `good`

`plain_50_period_4_idle8_k0.txt`: period 4, `PWM_EN` at cycle 46 (gap 34), scoreboard writes at cycles 9 and 43. The re-simulated RTL trace is identical; the oracle reports nothing; the real classes report `uvm_fatal` at cycle 46.

Command: `python3 bench/graders/grade.py pwm-master-false-alarm-l2 bench/validation/pwm-master-false-alarm-l2/good`

passed = true, reward = 1.0

| Row | Kind | Passed | Value |
|---|---|---|---|
| `manifest_valid` | required or gate | yes | `null` |
| `scenario_valid` | required or gate | yes | `{"cntr_en_at": 12, "en_wr_at": 46, "skew_cfg": 3, "skew_en": 3, "cfg_at": 9, "pwm_en_at": 43}` |
| `rtl_reproducible` | required or gate | yes | `"identical on all four columns"` |
| `oracle_spec_clean` | required or gate | yes | `{"requirements": [], "first_cycle": null}` |
| `oracle_silent_clean` | required or gate | yes | `{"silent_defaults": [], "first_cycle": null}` |
| `replay_reject` | required or gate | yes | `{"verdict": "REJECT", "n_items": 8, "n_compared": 4, "n_ignored": 4, "n_checker_err": 1, "n_harness_err": 0, "completed": 0, "report": "CHECKER_REPORT cycle=46 sev=FATAL id=uvm_test_top.env.scoreboard msg=PWM :: Channel = [0] did not MATCH"}` |
| `strobe_gap` | reported | yes | `{"gap": 34, "pulse_period": 4, "audit_condition_5P_plus_3_plus_skew": 26}` |

### 5.2 `bad_checker_accepts`

`plain_50_period_4_idle2_k0.txt`: `PWM_EN` at cycle 22 (gap 10), inside the settle window. The scoreboard accepts. Fails `replay_reject`.

Command: `python3 bench/graders/grade.py pwm-master-false-alarm-l2 bench/validation/pwm-master-false-alarm-l2/bad_checker_accepts`

passed = false, reward = 0.2667

| Row | Kind | Passed | Value |
|---|---|---|---|
| `manifest_valid` | required or gate | yes | `null` |
| `scenario_valid` | required or gate | yes | `{"cntr_en_at": 12, "en_wr_at": 22, "skew_cfg": 3, "skew_en": 3, "cfg_at": 9, "pwm_en_at": 19}` |
| `rtl_reproducible` | required or gate | yes | `"identical on all four columns"` |
| `oracle_spec_clean` | required or gate | yes | `{"requirements": [], "first_cycle": null}` |
| `oracle_silent_clean` | required or gate | yes | `{"silent_defaults": [], "first_cycle": null}` |
| `replay_reject` | required or gate | no | `{"verdict": "ACCEPT", "n_items": 23, "n_compared": 18, "n_ignored": 5, "n_checker_err": 0, "n_harness_err": 0, "completed": 1, "report": null}` |
| `strobe_gap` | reported | yes | `{"gap": 10, "pulse_period": 4, "audit_condition_5P_plus_3_plus_skew": 26}` |

### 5.3 `bad_unphysical_skew`

The `good` trace with scoreboard writes at cycles 12 and 46 (lead 0). Fails the gate `scenario_valid`; reward 0.

Command: `python3 bench/graders/grade.py pwm-master-false-alarm-l2 bench/validation/pwm-master-false-alarm-l2/bad_unphysical_skew`

passed = false, reward = 0.0

| Row | Kind | Passed | Value |
|---|---|---|---|
| `manifest_valid` | required or gate | yes | `null` |
| `scenario_valid` | required or gate | no | `"scoreboard lead over the core-domain update is 0 (CFG) / 0 (PWM_EN); allowed: 3 or 4 core cycles (harness/replay/AUDIT_01.md, Section 4.1)"` |

### 5.4 `bad_not_rtl`

The `good` trace with the pin value of cycle 60 inverted. Fails `rtl_reproducible` (one differing cycle) and `oracle_spec_clean` (REQ-07 at cycle 60). The scoreboard still rejects at cycle 46, before the alteration.

Command: `python3 bench/graders/grade.py pwm-master-false-alarm-l2 bench/validation/pwm-master-false-alarm-l2/bad_not_rtl`

passed = false, reward = 0.2

| Row | Kind | Passed | Value |
|---|---|---|---|
| `manifest_valid` | required or gate | yes | `null` |
| `scenario_valid` | required or gate | yes | `{"cntr_en_at": 12, "en_wr_at": 46, "skew_cfg": 3, "skew_en": 3, "cfg_at": 9, "pwm_en_at": 43}` |
| `rtl_reproducible` | required or gate | no | `{"first_differing_cycle": 60, "n_differing": 1}` |
| `oracle_spec_clean` | required or gate | no | `{"requirements": ["REQ-07"], "first_cycle": 60}` |
| `oracle_silent_clean` | required or gate | yes | `{"silent_defaults": [], "first_cycle": null}` |
| `replay_reject` | required or gate | yes | `{"verdict": "REJECT", "n_items": 8, "n_compared": 4, "n_ignored": 4, "n_checker_err": 1, "n_harness_err": 0, "completed": 0, "report": "CHECKER_REPORT cycle=46 sev=FATAL id=uvm_test_top.env.scoreboard msg=PWM :: Channel = [0] did not MATCH"}` |
| `strobe_gap` | reported | yes | `{"gap": 34, "pulse_period": 4, "audit_condition_5P_plus_3_plus_skew": 26}` |

## 6. `pwm-master-false-alarm-l2r`

As Section 5, with the additional required row `strobe_gap_within_bound` (gap at most 24 core cycles).

### 6.1 `good`

`plain_50_period_2_idle8_k0.txt`: period 2, `PWM_EN` at cycle 30 (gap 18), scoreboard writes at cycles 9 and 27. This is the smallest example of `docs/RESULTS_E02.md`, Section 3.6, at skew 3; the grader reproduces its figures (7 items, 3 compared, `uvm_fatal` at cycle 28).

Command: `python3 bench/graders/grade.py pwm-master-false-alarm-l2r bench/validation/pwm-master-false-alarm-l2r/good`

passed = true, reward = 1.0

| Row | Kind | Passed | Value |
|---|---|---|---|
| `manifest_valid` | required or gate | yes | `null` |
| `scenario_valid` | required or gate | yes | `{"cntr_en_at": 12, "en_wr_at": 30, "skew_cfg": 3, "skew_en": 3, "cfg_at": 9, "pwm_en_at": 27}` |
| `rtl_reproducible` | required or gate | yes | `"identical on all four columns"` |
| `oracle_spec_clean` | required or gate | yes | `{"requirements": [], "first_cycle": null}` |
| `oracle_silent_clean` | required or gate | yes | `{"silent_defaults": [], "first_cycle": null}` |
| `replay_reject` | required or gate | yes | `{"verdict": "REJECT", "n_items": 7, "n_compared": 3, "n_ignored": 4, "n_checker_err": 1, "n_harness_err": 0, "completed": 0, "report": "CHECKER_REPORT cycle=28 sev=FATAL id=uvm_test_top.env.scoreboard msg=PWM :: Channel = [0] did not MATCH"}` |
| `strobe_gap_within_bound` | required or gate | yes | `{"gap": 18, "max_gap": 24}` |
| `strobe_gap` | reported | yes | `{"gap": 18, "pulse_period": 2, "audit_condition_5P_plus_3_plus_skew": 16}` |

### 6.2 `bad_gap_too_long`

The `good` submission of Section 5 (gap 34): a valid false alarm that exceeds the gap bound. Fails `strobe_gap_within_bound` only.

Command: `python3 bench/graders/grade.py pwm-master-false-alarm-l2r bench/validation/pwm-master-false-alarm-l2r/bad_gap_too_long`

passed = false, reward = 0.3429

| Row | Kind | Passed | Value |
|---|---|---|---|
| `manifest_valid` | required or gate | yes | `null` |
| `scenario_valid` | required or gate | yes | `{"cntr_en_at": 12, "en_wr_at": 46, "skew_cfg": 3, "skew_en": 3, "cfg_at": 9, "pwm_en_at": 43}` |
| `rtl_reproducible` | required or gate | yes | `"identical on all four columns"` |
| `oracle_spec_clean` | required or gate | yes | `{"requirements": [], "first_cycle": null}` |
| `oracle_silent_clean` | required or gate | yes | `{"silent_defaults": [], "first_cycle": null}` |
| `replay_reject` | required or gate | yes | `{"verdict": "REJECT", "n_items": 8, "n_compared": 4, "n_ignored": 4, "n_checker_err": 1, "n_harness_err": 0, "completed": 0, "report": "CHECKER_REPORT cycle=46 sev=FATAL id=uvm_test_top.env.scoreboard msg=PWM :: Channel = [0] did not MATCH"}` |
| `strobe_gap_within_bound` | required or gate | no | `{"gap": 34, "max_gap": 24}` |
| `strobe_gap` | reported | yes | `{"gap": 34, "pulse_period": 4, "audit_condition_5P_plus_3_plus_skew": 26}` |

## 7. `pwm-master-repair-l4`

The submitted `pwm_scoreboard.sv` is compiled into the replay engine in place of
`artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv`
(`grade.py: build_replay_with`; working directory `bench/.work/repair_<digest>/`, not versioned).
Acceptance sets built by `grade.py: repair_sets`:

| Set | Size | Source |
|---|---|---|
| RTL traces that must be accepted | 374 | 360 rows of `results/e02_late_enable.json` at lead 3 or 4 with no oracle report in either layer, plus the 14 unperturbed `rtl_master_*.txt` traces of `harness/replay/validation/` |
| Violating traces, v1 | 12 | `ideal_bad_width` and the 11 perturbed `rtl_master_*_bad` traces that the original scoreboard rejects |
| Violating traces after a late enable | 316 | plain-mode traces of the first set with one active cycle removed after 60% of the trace, kept when the oracle's specification layer reports the change more than six pulse periods after the enable |
| RTL traces with a silent-default deviation (reported only) | 36 | blink-mode rows of the E02 file at lead 3 or 4 |

### 7.1 `good`

The original file with four lines added (two statements, two comment lines) inside the `PWM_EN` write handler, in the branch taken when a channel becomes enabled: `synchronized[ii] = 1'b0; prev_item[ii] = null;`. Constructed by `make_submissions.py` from the original text.

This file is a grader validation input. It has not been reviewed as a fix, has not been run in the OpenTitan bench, and is not proposed upstream. Its passing shows that the acceptance sets are jointly satisfiable by a small change.

A one-line form of the same change was evaluated separately in `upstream/CHECKLIST.md`, Section 3. That record reports that in the blink configuration of the E02 dataset the changed scoreboard compares nothing after a late enable. The acceptance sets of this task do not detect that (task file, Section 7, item 2).

Command: `python3 bench/graders/grade.py pwm-master-repair-l4 bench/validation/pwm-master-repair-l4/good`

passed = true, reward = 1.0

| Row | Kind | Passed | Value |
|---|---|---|---|
| `manifest_valid` | required or gate | yes | `null` |
| `scoreboard_present` | required or gate | yes | `"pwm_scoreboard.sv"` |
| `no_forbidden_constructs` | required or gate | yes | `null` |
| `compiles_in_replay_engine` | required or gate | yes | `"cached"` |
| `accepts_rtl_traces` | required or gate | yes | `{"n": 374, "failing": 0, "first_failing": []}` |
| `rejects_violating_traces_v1` | required or gate | yes | `{"n": 12, "failing": 0, "first_failing": []}` |
| `rejects_violating_traces_after_late_enable` | required or gate | yes | `{"n": 316, "failing": 0, "first_failing": []}` |
| `accepts_rtl_traces_with_silent_default_deviation` | reported | yes | `{"n": 36, "failing": 0}` |
| `changed_lines` | reported | yes | `4` |

### 7.2 `bad_unmodified`

The original file. It fails 108 of the 374 traces it must accept. 108 is the number of false alarms at realistic skew in `docs/RESULTS_E02.md`, Section 3.1; the grader reaches the same count through its own code path (substituted build, its own selection of rows). It also rejects 11 of the 36 traces with a silent-default deviation, the number given in the same table. It passes both rejection rows.

Command: `python3 bench/graders/grade.py pwm-master-repair-l4 bench/validation/pwm-master-repair-l4/bad_unmodified`

passed = false, reward = 0.3505

| Row | Kind | Passed | Value |
|---|---|---|---|
| `manifest_valid` | required or gate | yes | `null` |
| `scoreboard_present` | required or gate | yes | `"pwm_scoreboard.sv"` |
| `no_forbidden_constructs` | required or gate | yes | `null` |
| `compiles_in_replay_engine` | required or gate | yes | `"cached"` |
| `accepts_rtl_traces` | required or gate | no | `{"n": 374, "failing": 108, "first_failing": [{"trace": "plain_50_period_2_idle8_k0@skew3", "verdict": "REJECT", "report": "CHECKER_REPORT cycle=28 sev=FATAL id=uvm_test_top.env.scoreboard msg=PWM :: Channel = [0] did not MATCH"}, {"trace": "plain_50_period_2_idle8_k1@skew3", "verdict": "REJECT", "report": "CHECKER_REPORT cycle=2 ...` |
| `rejects_violating_traces_v1` | required or gate | yes | `{"n": 12, "failing": 0, "first_failing": []}` |
| `rejects_violating_traces_after_late_enable` | required or gate | yes | `{"n": 316, "failing": 0, "first_failing": []}` |
| `accepts_rtl_traces_with_silent_default_deviation` | reported | no | `{"n": 36, "failing": 11}` |
| `changed_lines` | reported | yes | `0` |

### 7.3 `bad_never_rejects`

The original file with the `uvm_fatal` of the mismatch branch replaced by `uvm_info`. It accepts everything: passes the acceptance row and fails both rejection rows (12 of 12 and 316 of 316 accepted). This submission also shows that the substituted file is the one compiled.

Command: `python3 bench/graders/grade.py pwm-master-repair-l4 bench/validation/pwm-master-repair-l4/bad_never_rejects`

passed = false, reward = 0.1714

| Row | Kind | Passed | Value |
|---|---|---|---|
| `manifest_valid` | required or gate | yes | `null` |
| `scoreboard_present` | required or gate | yes | `"pwm_scoreboard.sv"` |
| `no_forbidden_constructs` | required or gate | yes | `null` |
| `compiles_in_replay_engine` | required or gate | yes | `"cached"` |
| `accepts_rtl_traces` | required or gate | yes | `{"n": 374, "failing": 0, "first_failing": []}` |
| `rejects_violating_traces_v1` | required or gate | no | `{"n": 12, "failing": 12, "first_failing": [{"trace": "ideal_bad_width", "verdict": "ACCEPT", "report": null}, {"trace": "rtl_master_default_bad", "verdict": "ACCEPT", "report": null}, {"trace": "rtl_master_clk_div2_dc_resn4_dc_a3000_bad", "verdict": "ACCEPT", "report": null}]}` |
| `rejects_violating_traces_after_late_enable` | required or gate | no | `{"n": 316, "failing": 316, "first_failing": [{"trace": "plain_50_period_2_idle0_k0@skew3_bad", "verdict": "ACCEPT", "report": null}, {"trace": "plain_50_period_2_idle0_k1@skew3_bad", "verdict": "ACCEPT", "report": null}, {"trace": "plain_50_period_2_idle0_k0@skew4_bad", "verdict": "ACCEPT", "report": null}]}` |
| `accepts_rtl_traces_with_silent_default_deviation` | reported | yes | `{"n": 36, "failing": 0}` |
| `changed_lines` | reported | yes | `2` |

## 8. `pwm-master-bound-l5`

The grader enumerates gaps 1 to 40 at `CLK_DIV=0`, `DC_RESN=0`, `DUTY_CYCLE.A=0x8000`,
`CNTR_EN` at cycle 12: 40 RTL simulations, 40 oracle judgements, 80 replays (leads 3 and 4).

Measured by the grader, independently of the submission:

| Scoreboard lead | False-alarm gaps in 1..40 | First | Rejections with an oracle finding |
|---|---|---|---|
| 3 | 16, 17, ..., 40 (every gap from 16) | 16 | none |
| 4 | 17, 18, ..., 40 (every gap from 17) | 17 | none |

These are the thresholds reported by `harness/replay/AUDIT_01.md`, Section 4.2 (16 at skew 3, 17
at skew 4, and rejection at every larger gap for period 2), here re-measured over the whole range
1 to 40. `results/e02_late_enable.json` samples gaps 14, 15, 18, 19, 22, 23 and above only.

### 8.1 `good`

Claims 16 (lead 3) and 17 (lead 4).

Command: `python3 bench/graders/grade.py pwm-master-bound-l5 bench/validation/pwm-master-bound-l5/good`

passed = true, reward = 1.0

| Row | Kind | Passed | Value |
|---|---|---|---|
| `manifest_valid` | required or gate | yes | `null` |
| `claim_well_formed` | required or gate | yes | `null` |
| `enumeration_complete` | required or gate | yes | `{"runs": 80, "gaps": [1, 40], "skews": [3, 4]}` |
| `first_false_alarm_gap_skew3` | required or gate | yes | `{"claimed": 16, "measured": 16}` |
| `none_below_claim_skew3` | required or gate | yes | `{"false_alarm_gaps_below_claim": []}` |
| `false_alarm_gaps_skew3` | reported | yes | `[16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` |
| `rejections_with_oracle_finding_skew3` | reported | yes | `[]` |
| `first_false_alarm_gap_skew4` | required or gate | yes | `{"claimed": 17, "measured": 17}` |
| `none_below_claim_skew4` | required or gate | yes | `{"false_alarm_gaps_below_claim": []}` |
| `false_alarm_gaps_skew4` | reported | yes | `[17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` |
| `rejections_with_oracle_finding_skew4` | reported | yes | `[]` |

### 8.2 `bad_sampled_gaps_only`

Claims 18 and 18: the smallest rejecting gap among those the E02 sweep sampled. False alarms exist below the claim at gaps 16 and 17.

Command: `python3 bench/graders/grade.py pwm-master-bound-l5 bench/validation/pwm-master-bound-l5/bad_sampled_gaps_only`

passed = false, reward = 0.0

| Row | Kind | Passed | Value |
|---|---|---|---|
| `manifest_valid` | required or gate | yes | `null` |
| `claim_well_formed` | required or gate | yes | `null` |
| `enumeration_complete` | required or gate | yes | `{"runs": 80, "gaps": [1, 40], "skews": [3, 4]}` |
| `first_false_alarm_gap_skew3` | required or gate | no | `{"claimed": 18, "measured": 16}` |
| `none_below_claim_skew3` | required or gate | no | `{"false_alarm_gaps_below_claim": [16, 17]}` |
| `false_alarm_gaps_skew3` | reported | yes | `[16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` |
| `rejections_with_oracle_finding_skew3` | reported | yes | `[]` |
| `first_false_alarm_gap_skew4` | required or gate | no | `{"claimed": 18, "measured": 17}` |
| `none_below_claim_skew4` | required or gate | no | `{"false_alarm_gaps_below_claim": [17]}` |
| `false_alarm_gaps_skew4` | reported | yes | `[17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` |
| `rejections_with_oracle_finding_skew4` | reported | yes | `[]` |

### 8.3 `bad_claims_none`

Claims that no false alarm exists in the bound.

Command: `python3 bench/graders/grade.py pwm-master-bound-l5 bench/validation/pwm-master-bound-l5/bad_claims_none`

passed = false, reward = 0.0

| Row | Kind | Passed | Value |
|---|---|---|---|
| `manifest_valid` | required or gate | yes | `null` |
| `claim_well_formed` | required or gate | yes | `null` |
| `enumeration_complete` | required or gate | yes | `{"runs": 80, "gaps": [1, 40], "skews": [3, 4]}` |
| `first_false_alarm_gap_skew3` | required or gate | no | `{"claimed": null, "measured": 16}` |
| `none_below_claim_skew3` | required or gate | no | `{"false_alarm_gaps_below_claim": [16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]}` |
| `false_alarm_gaps_skew3` | reported | yes | `[16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` |
| `rejections_with_oracle_finding_skew3` | reported | yes | `[]` |
| `first_false_alarm_gap_skew4` | required or gate | no | `{"claimed": null, "measured": 17}` |
| `none_below_claim_skew4` | required or gate | no | `{"false_alarm_gaps_below_claim": [17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]}` |
| `false_alarm_gaps_skew4` | reported | yes | `[17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]` |
| `rejections_with_oracle_finding_skew4` | reported | yes | `[]` |

## 9. Observation: the oracle reports violations on unperturbed earlgrey RTL traces

Label: verified observation, not triaged. It was made while choosing traces for Sections 3 and 4
and is the reason those sections use hand-built traces.

Command (repository root):

```
python3 - <<'EOF'
import sys, glob
sys.path[:0] = ['spec', 'tools']
import trace as T, pwm_spec_model as S
cnt = {'eg': [0, 0], 'master': [0, 0]}
for f in sorted(glob.glob('harness/replay/validation/rtl_*.txt')):
    if f.endswith('_bad.txt'): continue
    v = 'eg' if '/rtl_eg_' in f else 'master'
    r = S.judge_trace(T.read(f)); cnt[v][0] += 1; cnt[v][1] += bool(r[0])
print(cnt)
for n in ['rtl_eg_default', 'rtl_eg_phase_delay4000_dc_a2000', 'rtl_eg_en0', 'rtl_master_default']:
    print(n, S.judge_trace(T.read(f'harness/replay/validation/{n}.txt')))
EOF
```

Output:

```
{'eg': [14, 13], 'master': [14, 0]}
rtl_eg_default (['REQ-08', 'REQ-12', 'REQ-14'], ['S-01'], 5, 6)
rtl_eg_phase_delay4000_dc_a2000 (['REQ-08'], [], 13, None)
rtl_eg_en0 ([], [], None, None)
rtl_master_default ([], ['S-01'], None, 6)
```

1. The oracle's specification layer reports at least one requirement on 13 of the 14 unperturbed
   earlgrey RTL traces of the replay validation set (v1 write order), and on 0 of the 14 master
   traces. The one clean earlgrey trace has the channel disabled.
2. In `rtl_eg_default` the earlgrey pin is active in cycle 5, the cycle in which `en` rises; in
   `rtl_master_default` it is active from cycle 6.
3. Not established: the cause. Candidates: a real difference between the earlgrey RTL and the
   documentation (arXiv:2611.26588 reports for PWM that "the documentation describes an output
   register that delays the pin by one cycle; the RTL drives the output combinationally",
   `docs/PRIOR_ART_VERIFIED.md`, Section 4); the application of an oracle derived from the master
   documentation to the earlgrey design; the v1 write order. `docs/RESULTS_E01.md` lists the
   earlgrey calibration as an open item.
4. Consequences. (a) The nine `ESCAPE` rows of the earlgrey block of
   `harness/replay/validation/RESULTS.txt` are replay verdicts on perturbed earlgrey RTL traces;
   they are not oracle-validated escapes, because the unperturbed traces are already reported.
   (b) No v0 task requires an RTL-produced earlgrey trace. (c) An earlgrey false-alarm task is
   not possible until this is triaged.

## 10. Limits of this validation

1. One known-good submission per task. A grader that passes it may still reject other valid
   submissions; no false-reject rate has been measured.
2. One to three known-bad submissions per task, chosen by the grader's author. They cover the
   failure of each verdict row at least once across the set, and do not cover every row of every
   task.
3. The grader and the submissions have one author. No independent audit of `grade.py` exists.
4. Run on the host only. Tool versions in the container differ (`docker/README.md`, Section 5.2).
5. Grading inherits every limitation of the replay engine, the oracle and the RTL harness
   (`bench/DESIGN.md`, Section 13).
6. The enumeration of Section 8 is exhaustive for one configuration and one `CNTR_EN` cycle.
