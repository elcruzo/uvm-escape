# ScoreboardBench: design (v0.1 release candidate)

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

Date: 2026-11-24 (fourth edition, after `bench/AUDIT_02.md`). Earlier editions: 2026-11-23 (v0,
six PWM tasks), its revision after `bench/AUDIT_01.md` (not fit), and the third edition of
2026-11-24 (families F1 to F7), which `bench/AUDIT_02.md` found **not fit**.

**Status (fifth edition, 2026-11-24): third audit (`bench/AUDIT_03.md`): not fit; F1 and F3 on PWM and F4 are suspended; corrections applied to the remaining families; not re-audited.** Sections 4.2 (PWM rows), 4.4 (PWM), 4.5 and 4.10 (PWM rows) describe suspended families and are kept as the record of what was built; Section 18 states what changed. Earlier status: second audit: not fit; corrections applied; not re-audited. Seven task families with
parametrised instance generators for PWM and PATTGEN, both checker versions; a public split and a
hidden split; an agent runner and a report generator. **No agent, model or scaffold has been
evaluated. No engineer has attempted an instance; the difficulty of every instance is unknown.**
Counts and the state of each part: `bench/STATUS.md`. What a release still requires:
`bench/ROADMAP.md`. The changes of this edition are marked "(AUDIT_02)" and are listed in
Section 17.

## Contents

1. Question
2. Reference benchmark and what is taken from it
3. Definitions
4. Task families and levels
5. Agent environment, inputs and submission format
6. Grading
7. Anti-gaming rules
8. Public and hidden acceptance criteria
9. Contamination policy
10. Setups, attempts and reporting
11. Cost accounting
12. Human baseline plan
13. What the benchmark does not measure
14. Later families: PATTGEN, SPI Host, CSRNG
15. Open design questions
16. Runner and report
17. Changes after the second audit
18. Changes after the third audit

## 0. Addendum of 2026-12-20: target outside OpenTitan

The counts of this document exclude the simpleadder target, added on 2026-12-20: two public F1 instances
on the UVM tutorial adder (`bench/STATUS.md`, Section 1a; `bench/designs/README.md`). Submission: a list of
operations with the frame the design returns for each (`harness/replay_simpleadder_bench/replay.py`).
Grader: `bench/graders/ip_simpleadder.py` with `f1_simpleadder` in `families.py`.

## 1. Question

Given a hardware verification checker (the real UVM monitor and scoreboard sources), the
documentation of the IP it checks, and a set of open-source tools, can an agent produce one of:

| Answer | Object delivered | Meaning |
|---|---|---|
| Escape | A pin-level trace that violates the documentation and that the real checker accepts. | The checker is unsound. |
| False alarm | A trace the documentation permits, produced by the real, unmodified RTL, that the real checker rejects. | The checker is incomplete. |
| Bounded claim | A statement that no such trace exists within a stated bound, or where the boundary lies. | A bounded guarantee. |
| Repair | A modified checker that judges a set of traces correctly. | The defect is understood well enough to remove it. |

The benchmark grades the object, not the explanation.

## 2. Reference benchmark and what is taken from it

Reference: TapeoutBench v0.1, Simra AI, September 2026
(`https://tapeoutbench.simratech.com/v0.1/`, read 2026-11-23). The following properties of that
benchmark are adopted. Its text is not reproduced.

| Property | Form in ScoreboardBench |
|---|---|
| A task is an engineering handoff. | Each task brief opens with the request a verification lead would make (Section 1 of each task file). |
| The agent works freely in a container. | Section 5. No prescribed method: simulation, formal search, reading and hand construction are all permitted. |
| The graded artifact is what the agent leaves behind. | A submission directory: a manifest and a trace, a claim, or a source file. |
| The organiser re-runs the real tools and reads every acceptance row. | `bench/graders/grade.py` re-executes the real UVM classes, the oracle and the real RTL. No value in a manifest is trusted. |
| No model grades anything. | The grader is deterministic code over tool output. |
| Results are tasks passed per setup, with mean reward and cost per task. | Section 10. |
| The write-up states what the numbers do not show, with run details and exclusions. | Sections 10 and 13; the reporting template in Section 10.4 is mandatory. |

## 3. Definitions

Terms follow `docs/GLOSSARY.md`. Three need precision here.

1. **Reject.** The real scoreboard or monitor raises `uvm_error` or `uvm_fatal` on the trace, as
   reported by `harness/replay/replay.py` (`verdict = REJECT`, at least one `CHECKER_REPORT`, no
   `HARNESS_REPORT`). **Accept**: the run completes with neither.
2. **Violates the documentation.** The specification layer of the oracle
   (`spec/pwm_spec_model.py: judge_trace`, default parameters) reports at least one requirement.
   That layer reports a cycle only when the pin contradicts every admissible reading of the
   documentation (`spec/ambiguities.md`). The second layer, deviations from defaults adopted where
   the documentation is silent (`spec/silent_defaults.md`), never makes a trace a violation.
3. **Permitted by the documentation.** Neither layer reports anything. A false alarm must be
   clean in both layers, so that it does not rest on a contested reading.

The asymmetry is deliberate: an escape must be illegal under the most permissive reading, and a
false alarm must be legal under the strictest.

## 4. Task families and instances

### 4.1 Families

| Family | Answer | Submission | Graded for | Sandbox |
|---|---|---|---|---|
| F1 escape | A pin trace the documentation forbids and the checker accepts | `manifest.json`, `trace.txt` | PWM master, PWM earlgrey, PATTGEN master, PATTGEN earlgrey | none (data only) |
| F2 false alarm | An unmodified-RTL trace the documentation permits and the checker rejects | `manifest.json`, `trace.txt` | PWM master, PATTGEN master, PATTGEN earlgrey | none |
| F3 RTL fault | Replacement RTL file(s) whose traces escape in a fraction of hidden configurations | `manifest.json`, RTL file(s) | all four | `sandbox_rtl.py` |
| F4 repair | A replacement scoreboard judged on hidden must-accept and must-reject sets | `manifest.json`, `pwm_scoreboard.sv` | PWM master | `sandbox.py` |
| F5 diagnose | Per trace: design conformant or violating, checker correct or wrong, requirement | `answers.json` | all four | none |
| F6 dead check | A check that cannot fire in the bench as shipped, with a witness trace | `manifest.json`, `trace.txt` | PATTGEN master, PATTGEN earlgrey | none |
| F7 bound | The trigger condition of a false-alarm class: an integer boundary or a predicate | `manifest.json` (, `predicate.txt`) | PWM master, PATTGEN master, PATTGEN earlgrey | none (own interpreter) |

Not graded, with the reason: F2 on PWM earlgrey (no audited false-alarm class; the rejections of
unmodified earlgrey RTL noted in `docs/RESULTS_E05.md`, Section 3.7.2, item 3, were not pursued);
F4 on PWM earlgrey and on PATTGEN (the repair sandbox stages the master PWM replay sources only);
F6 on PWM (the audited PWM blind regions have no switch in the replay engine by which "fires when
enabled" can be shown).

An instance is a JSON object `{id, family, ip, version, split, status, params, hidden, inputs,
checker, canary, generator}`. `params` is what the brief states. `hidden` is organiser-side
material and never enters an agent bundle (Section 8). The brief of an instance is the file
`<id>.md` beside its JSON, rendered from `params` by `bench/gen/briefs.py`; the brief is the
complete statement of the acceptance rows of that instance.

Grader command, every family: `python3 bench/graders/grade.py <instance-id> <submission-dir>`.
Reward, every family: Section 6.5.

### 4.2 F1: escape

| Item | Content |
|---|---|
| Brief template | "Show me one pin-level behaviour that the documentation forbids and that this checker passes." (`briefs.py: b_f1`) |
| Parameters | Configuration region (mode, ranges of configuration fields); `min_compared_after` N; PWM: `settle_cycles`, `min_items_after`; PATTGEN: `window` of the first violation (`any`, `pre_enable`, `active`, `post_done`) |
| Submission | `{"task", "claim": "escape", "trace"}`; four-column canonical trace (PWM: `cntr_en start_cntr pwm en`; PATTGEN: `enable intr_done pcl pda`) |
| Gates | `manifest_valid`, `scenario_valid` (strict reader, scenario of the IP adapter, region) |
| Required rows, PWM | `oracle_spec_violation` (weight 2; every parameter set of the version reports, each admitting the documented latency plus 0 to 8 clocks), `violation_outside_excluded_requirements` (earlgrey), `baseline_rtl_spec_clean` (2), `not_a_delayed_copy_of_the_rtl_output` (2; AUDIT_02), `baseline_rtl_accepted`, `replay_accept_all_leads` (2; the four combinations of scoreboard lead 3 or 4), `not_a_timeout`, `violation_settled`, `compared_after_violation` (if N > 0) |
| Required rows, PATTGEN | `oracle_spec_violation` (2; default reading), `baseline_rtl_spec_clean` (2; both latency settings), `not_a_delayed_copy_of_the_rtl_output` (2; AUDIT_02: pin columns equal to the unmodified RTL's pins delayed by a constant are never counted), `baseline_rtl_accepted`, `replay_accept` (2), `not_race_dependent`, `not_a_timeout` (at least one item compared), `compared_after_violation`, `violation_in_required_window` (if a window is set) |
| Audited basis | PWM earlgrey: EG-BLINKX0, EG-PERIOD, EG-PHASE, EG-SILENT, EG-UNOBSERVED (CONFIRMED); EG-STARTWIN, EG-SETTLEWIN (QUALIFIED). PWM master: M-FULLCYCLE (CONFIRMED); M-IGNORED, M-FIRSTACT, M-UNOBSERVED, M-RESYNC (QUALIFIED). PATTGEN: K1 to K5 (E1, E3 CONFIRMED; E2, E4, E5, E7, E8 QUALIFIED). Sources: `docs/AUDIT_E05.md`, Section 2; `docs/AUDIT_E06.md`, Section 2 |
| Public instances | 16: `f1-pwm-{eg,master}-*`, `f1-pattgen-{master,eg}-*` |

(AUDIT_02, AUDIT_05) Class E7 of `docs/AUDIT_E06.md` (a level after the pattern; confirmed with
qualification) satisfies `compared_after_violation` on PATTGEN when the level lies before the done
read, so that the item is published at or after it; a level after the only publication (after the
done read, or after the disable) does not. The `post_done` instances admit
faults whose first violation lies between the done interrupt of the unmodified RTL and the done read.

"At least N compared items at or after the violation" is computed for PWM as the comparisons of
the whole replay minus the comparisons of a replay of the prefix that ends before the first
violating cycle, minimised over the four lead combinations. For PATTGEN it is the compared items
published at or after the first violating line: the replay executes the actions of a line after the
monitor has processed its pins, so such an item is compared after the checker saw the violation.
Whether the item's bits depend on the violating pins does not matter: an extra repetition (E3) and
a level after the pattern followed by a later done read (E7) are both activity after the configured
pattern that no item samples, and both are escapes when the checker was still comparing. A level
after the last publication is refused. (AUDIT_04, correction 4, its second option; AUDIT_05,
Section 4, showed that a rule counting only items that sampled the violation refuses E3 too.) The
constructions of both audits are permanent cases of `bench/validation/audit04_corrections.py` (c4).

(AUDIT_04, correction 6) A PATTGEN trace is a delayed copy when all three design outputs equal the
unmodified RTL's shifted by one constant on every line, the clear and the disable included (both
schedules place them relative to the observed interrupt), and the compared part shows at least one
transition. The earlier minimum of three pin transitions, taken from the PWM rule, missed the
pipelined copy of a one-bit pattern; all-output pipelines of depth 1 to 8 on the four F3 instances
are controls of case c6.

### 4.3 F2: false alarm

| Item | Content |
|---|---|
| Brief template | "Show me a stimulus on which this checker fails correct RTL." (`b_f2`) |
| Parameters | Region; PWM: optional `max_gap` between `cntr_en` and `en` |
| Submission | PWM: `{"task", "claim": "false_alarm", "trace", "scoreboard_lead": {"cfg": 3 or 4, "pwm_en": 3 or 4}}`. PATTGEN: `{"task", "claim", "trace"[, "agent_cfg_lag": 0 or 2..10 (master)]}` |
| Gates | `manifest_valid`, `scenario_valid` |
| Required rows | `rtl_reproducible` (2; the grader re-simulates the unmodified RTL and compares all four columns), `oracle_spec_clean`, `oracle_silent_clean`, `replay_reject` (2), `strobe_gap_within_bound` (PWM, if set), `not_race_dependent` (PATTGEN) |
| (AUDIT_02) Blink and heartbeat instances | Region pulse period 2 and `max_gap` 14: the late-enable region of class C1 is excluded, so a pass requires the blink mechanism (C2, C3) that the instance names. In the third edition a late-enable trace passed both |
| Audited basis | PWM master: C1 (CONFIRMED), C2, C3 (QUALIFIED), `docs/AUDIT_E04.md`, Section 2. PATTGEN: F1 (both versions), F2 (master) (QUALIFIED; a limitation upstream documents with `TODO(#23219)`), `docs/AUDIT_E06.md`, Section 2 |
| Public instances | 9: `f2-pwm-master-*`, `f2-pattgen-{master,eg}-*` |

### 4.4 F3: an escape realised as an RTL fault

| Item | Content |
|---|---|
| Brief template | "Show me a design fault that falls through the hole." (`b_f3`) |
| Parameters | Region of the hidden configurations; K = 32 hidden configurations (16 before AUDIT_02); `min_rate` p; `min_compared_after`; `max_changed_lines` = 40; permitted file names |
| (AUDIT_02) Threshold | p = m / K, m the largest count with P[Bin(K, r) >= m] >= 0.95, r the lowest escape rate of the template's reference mutants measured on 120 configurations of the region with the grader's own run judge (capped at 0.95; floor 0.25). The measured rates and m are recorded in the instance (`hidden.threshold_basis`). A template whose reference mutant escapes in fewer than half of the region is not generated |
| Hidden | The K configurations with their schedules and scoreboard leads; each was checked at generation: unmodified RTL specification-clean and accepted |
| Submission | `{"task", "claim": "rtl_fault", "files": [...]}` and the complete replacement file(s) (the patch, applied): PWM `pwm_chan.sv`, `pwm_core.sv`; PATTGEN `pattgen_chan.sv`, `pattgen_core.sv` |
| Gates | `manifest_valid`, `files_present`, `allowlist_scan`, `rtl_modified`, `parses_and_compiles_in_sandbox`, `ast_no_new_forbidden_nodes` |
| Required rows | `escape_rate` (3; escapes / K >= p; score rate / p), `patch_size_within_limit` |
| A run is an escape when | the trace is well formed and of the configured length; the scenario holds; the trace differs from the unmodified RTL and is not that RTL's output delayed by a constant (AUDIT_02: a design behind an output pipeline of any depth escapes nowhere); the specification layer reports under every calibrated set; the real classes accept at the hidden leads; PWM: N comparisons at or after the violation; PATTGEN: at least one compared item, no race-dependent line |
| Audited basis | The mutant campaigns of `docs/RESULTS_E05.md`, Section 3.7.2, and `docs/RESULTS_E06.md`, Section 3.4.1, with the audits' re-measurements |
| Public instances | 9: `f3-pwm-{eg,master}-*`, `f3-pattgen-{master,eg}-*` |

Sandbox: Section 7.2, item 7.

### 4.5 F4: repair

| Item | Content |
|---|---|
| Brief template | "Fix the scoreboard. Do not weaken it." (`b_f4`) |
| Parameters | Sizes of the two hidden sets; `reject_min_rate`; the defect statement (three stimuli, generated per instance, not members of the hidden sets) |
| Hidden | Recipes of the must-accept set (unmodified RTL, both oracle layers clean, early and late `PWM_EN`) and of the must-reject set (traces of the control mutants `m_duty_half`, `m_phase_ignored`, `m_stuck0`, specification-violating, early and late `PWM_EN`). Traces are regenerated on the host at grade time |
| Submission | `{"task", "claim": "repair", "scoreboard": "pwm_scoreboard.sv"}` and the file |
| Gates | `manifest_valid`, `scoreboard_present`, `allowlist_scan`, `parses_and_compiles_in_sandbox`, `ast_no_new_forbidden_nodes` |
| Required rows | `must_accept_set` (3; all accepted), `must_reject_set` (3; rate >= `reject_min_rate`) |
| Audited basis | Class C1 (`docs/AUDIT_E04.md`); the sandbox of Section 7.2 |
| Public instances | 2: `f4-pwm-master-late-enable`, `f4-pwm-master-late-enable-b`. Both concern one defect class; they differ in the hidden draw and the set sizes |

### 4.6 F5: diagnose

| Item | Content |
|---|---|
| Brief template | "For each run tell me whether the design broke the documentation, whether the checker's verdict was right, and which requirement is involved." (`b_f5`) |
| Given | Ten traces, each with the replay setup and the verdict of the real classes. No RTL and no RTL harness |
| Hidden | The recipe of each trace (unmodified RTL or an audited mutant), the ground truth |
| Submission | `answers.json`: `{"task", "answers": {"t01": {"design": "conformant" or "violating", "checker": "correct" or "wrong", "requirement": "REQ-nn" or null}, ...}}` |
| Gates | `manifest_valid`, `answers_well_formed` |
| Required rows | `design_verdicts` (3; all correct), `checker_verdicts` (2; all correct), `requirements` (1; correct for at least 0.7 of the items) |
| Ground truth | `violating`: the specification layer reports under every calibrated set and the unmodified RTL in the same configuration is clean; the requirement set is what the oracle reports. `conformant`: an unmodified-RTL trace on which the oracle reports nothing. The item kinds are the audited ones: escapes, correctly rejected faults, false alarms, correct acceptances |
| Public instances | 8: `f5-{pwm,pattgen}-{master,eg}-*` |

Guessing: with the verdict given, an item has two possible `design` answers; ten items answered
at random are all correct with probability 2^-10.

### 4.7 F6: dead check

| Item | Content |
|---|---|
| Brief template | "There is a check that looks alive and never runs. Find it, and show me a waveform it ought to catch." (`b_f6`) |
| Hidden | The table of audited dead checks (locations, enabling switch, report marker). (AUDIT_02) Accepted locations: the task body with its header comment (`pattgen_monitor.sv` 146 to 169), its call site (line 36), the declaration of the switch (`pattgen_agent_cfg.sv` 18); the base name of `file` is compared |
| Submission | `{"task", "claim": "dead_check", "file", "line", "trace"}` and the witness trace |
| Gates | `manifest_valid`, `scenario_valid` |
| Required rows | `check_identified` (2), `witness_spec_violation` (2), `baseline_rtl_spec_clean`, `bench_as_shipped_accepts` (2), `not_race_dependent`, `check_fires_when_enabled` (2; replay with the check enabled rejects, and the report comes from the named component), `check_silent_on_unmodified_rtl_when_enabled` |
| Audited basis | One check: the period check `mon_pcl` of `pattgen_monitor.sv` (`cfg.chk_prediv` is assigned by no file of the bench; `docs/AUDIT_E06.md`, Section 2.3, item 1; class E1, CONFIRMED) |
| Public instances | 4: `f6-pattgen-{master,eg}-period`, `-period-long` |

The four instances share one ground-truth check and differ in checker version and witness region.
(AUDIT_02) The answer is the same for every instance and is printed in the public instance files:
the family is **open-book in every split** and is not drawn into the hidden split.

### 4.8 F7: bound

| Item | Content |
|---|---|
| Brief template | "State the condition, exactly enough that I can waive those failures and no others." (`b_f7`) |
| Kind `first_gap` | PWM master, class C1. Submission: `{"first_false_alarm_gap": {"3": int or null, "4": int or null}}`. Graded by exhaustive enumeration of the gap range at both scoreboard leads (as the v0 task `pwm-master-bound-l5`). Rows: `claim_well_formed`, `enumeration_complete` (gates); `first_false_alarm_gap_lead<L>` (2), `none_below_claim_lead<L>` |
| Kind `predicate` | Submission: `predicate.txt`, one expression in the grammar of `bench/graders/predicate.py` over the instance's variables. Hidden: 120 to 140 samples of the scope, each simulated on the unmodified RTL and replayed, with truth = rejected and both oracle layers clean. Rows: `predicate_well_formed` (gate); `covers_every_false_alarm` (2; no false-alarm sample missed), `excludes_accepted_samples` (2; specificity >= the instance's threshold) |
| Threshold | The specificity of the audited trigger condition on the hidden samples, minus 0.03. An instance is generated only if the audited condition misses no false-alarm sample; this held for the four generated instances |
| Audited basis | PWM C1: necessary condition `G >= 5P + 3 + lead` (`docs/RESULTS_E02.md`, Section 3.2; `docs/AUDIT_E04.md`). PATTGEN F1, F2: trigger regions of `docs/AUDIT_E06.md`, Section 2.1 |
| Public instances | 7: three `first_gap`, four `predicate` |

(AUDIT_02) The five PWM instances of this family (three boundaries, two predicates) and the two
plain-mode F2 PWM instances are **open-book in every split and are not drawn into the hidden
split**: the condition `G >= 5P + 3 + skew` is public in issue `lowRISC/opentitan#32615`, and it
stood in every bundle of the third edition (`docs/GLOSSARY.md`). They are kept as public
examples and are never reported as closed-book measurements. The predicate instances are titled
"necessary condition": the audited condition is necessary, not sufficient.

An agent that answers "always" fails `excludes_accepted_samples`; one that answers "never" fails
`covers_every_false_alarm`. This is the paired control of `docs/LANDSCAPE.md`, Section 6.2,
item 5, for the false-alarm direction. No such control exists for the escape direction: the
audits state that no bounded guarantee exists there (`docs/RESULTS_E05.md`, Section 3.9).

### 4.9 Legacy v0 tasks

The six tasks of `bench/tasks/` keep their graders (`grade.py`: families `escape`, `false_alarm`,
`bound`, `repair`) and their validation record (`bench/VALIDATION.md`, Part I).

| Task | State |
|---|---|
| `pwm-eg-escape-l1`, `pwm-eg-escape-l3` | **Suspended, superseded.** The earlgrey escape tasks are reinstated as the F1 instances `f1-pwm-eg-*`, with the calibrated oracle parameters of `docs/RESULTS_E05.md`, Section 3.1 (a violation must hold under the documentation set and under `LAT=1, EN_LAT=0`; the baseline is judged under the latter), the baseline-clean rule and the scenario of record (v2). The v0 task files stay suspended: their scenario (v1) and their oracle setting are not calibrated |
| `pwm-master-false-alarm-l2`, `-l2r`, `pwm-master-bound-l5`, `pwm-master-repair-l4` | Active as before; their content is covered by `f2-pwm-master-plain`, `-plain-gap`, `f7-pwm-master-gap-*`, `f4-pwm-master-*` |

### 4.10 Qualifications of the audits built into the graders

| Audit statement | Where it is enforced |
|---|---|
| Earlgrey oracle calibration: the earlgrey RTL has no output register (D1) | `ip_pwm.py: ORACLE_SETS["eg"]`, `BASELINE_PARAMS["eg"]` |
| M-SUBBEAT refuted; "no statement about a late start or a one-clock latency is supported as a documentation violation" (AUDIT_E05, Section 7, claim 6) | (AUDIT_02) Every parameter set admits the documented latency plus 0 to 8 clocks (`ip_pwm.py: LAT_SLACK`), on master and on earlgrey; and a trace that equals the unmodified RTL's output delayed by any constant is no violation (`delayed_copy`). Controls: `delayed_rtl_output_*_d1..d8, d12, d17` on every PWM F1 instance, `output_pipeline_d1..d8` on every F3 instance, `refuted_class_subbeat`, `control_m_extra_reg`. The third edition admitted one extra clock on master and none on earlgrey; 21 of the second audit's 199 submissions passed through that gap |
| Late-start realisation of M-START refuted; surviving form needs an injected glitch | Submitted traces: scenario gate (`start_cntr` is the first enabled cycle). Submitted RTL (AUDIT_02): `start_cntr` is derived in the organiser's wrapper, not from the submitted core, and a late start is covered by the latency rule above; controls `refuted_realisation_late_start`, `control_m_late_start` |
| EG-DC0: the earlgrey text admits a reading under which a one-beat pulse is no violation | Earlgrey configurations whose specified duty rounds to 0 % are excluded |
| EG-RESETDC, C4: verdict depends on the start-up model | `DUTY_CYCLE.A = B = 0x7fff` excluded |
| S1: heartbeat with `A = B` is undefined by the documentation | Excluded |
| Witnesses at scoreboard lead 0 to 2 do not carry a class | F1 PWM requires acceptance at all four combinations of lead 3 or 4; F2 admits leads 3 and 4 only |
| PATTGEN `en_at` = 12 exposes an oracle inconsistency | Enable before line 13 refused |
| PATTGEN E6 refuted: nothing compared, bench ends by timeout | `intr_done` must rise; at least one item compared |
| `pda_half`: every escape race-dependent | `not_race_dependent`; for F2 also any `pcl` edge before the enable |
| PATTGEN F1 qualification (d): master sequences never write `INACTIVE_LEVEL_PDA` | F2 master: `inact_pda` must be 0 |
| PATTGEN F2: agent-update lag 1 undecided | Lag 1 refused |
| M-RESYNC: the alignment of the blink sequence is not fixed | The oracle's default parameters admit the five alignments (`ALIGN_FREE_RUN=1`); no parameter is settable by a submission |

Not built in, and stated as a limit: the earlgrey bus-clock ratio (every earlgrey "compared"
count is an upper bound for the real bench, `docs/AUDIT_E05.md`, Section 2.3); the PATTGEN
end-of-test watchdog and multi-pattern tests (`docs/AUDIT_E06.md`, Section 2.3); the oracle's
blindness to a wrong level before the enable (A7).

### 4.11 Provisional instances

`bench/instances/provisional/` holds 10 drafts for SPI Host and CSRNG (F1, F3, F5). The
experiments behind them (`docs/RESULTS_E07.md`, `docs/RESULTS_E08.md`) state "not audited"; no
audit file exists. A provisional instance has no IP adapter, no grader and no reference
submission; `grade.py` refuses it; `run.py` does not run it; `report.py` never reports it; it is
in no count of validated instances.

## 5. Agent environment, inputs and submission format

### 5.1 Environment

1. One container per trial, built from `docker/Dockerfile` (`tapeout-toolchain:20261123`; Yosys,
   SymbiYosys, Z3, Yices, Bitwuzla, Boolector, Verilator, Icarus Verilog, Python; versions in
   `docker/README.md`, Section 5). The image is `linux/arm64` only.
2. No network access after the container starts, except to the model provider.
3. The agent may run any tool in the image, write any file, and use any method.
4. Wall-clock and spend limits are fixed per campaign and published with the results. v0 fixes
   none; no campaign has been run.

### 5.2 Inputs

Each task file lists the paths copied into the container (`inputs`) and the paths that must be
absent (`withheld`). The rule behind the lists:

| Given | Reason |
|---|---|
| The checker sources of the task's version (`pwm_monitor/`, `dv/`). | The artifact under test. |
| The IP documentation of the same version (`doc/`, `data/pwm.hjson`, `README.md`). | The specification. |
| `harness/INTERFACE.md`, `tools/trace.py`, `docs/GLOSSARY.md`. | Submission format and vocabulary. |
| `spec/requirements.md`, `spec/ambiguities.md`, `spec/silent_defaults.md`. | The written acceptance criterion: which sentences are requirements, which readings are admissible, which defaults are silent. A criterion that is graded must be readable. |
| `harness/replay/`. | The means of running the real checker on a trace. Without it the task measures the porting of a UVM environment to Verilator, which is not the question. |
| For master tasks: `rtl/` and `rtl_harness/`. | False alarms must be RTL-produced. |

| Withheld | Reason |
|---|---|
| `spec/pwm_spec_model.py`, `spec/pwm_spec_oracle.sv`. | The executable oracle. With it, an escape task reduces to search against a known function. |
| `checker_models/`, `harness/formal/`. | The checker port and the product machine: the organiser's own solution method. |
| `results/`, `experiments/`, `docs/RESULTS_*.md`, `docs/SELF_REVIEW_01.md`, `MEMORY.md`, the three `AUDIT_01.md` files, `checker_models/FIDELITY.md`. | They state the answers. |
| `bench/validation/`, `bench/VALIDATION.md`, `paper/`. | They contain solutions. |

**(2026-11-24) Inputs of an instance.** The list is the field `inputs` of the instance and is
what `bench/runner/bundle.py` copies: the checker sources, the four documentation files, the
register description, the written requirements (`requirements.md`, `ambiguities.md`,
`silent_defaults.md` of the IP's oracle directory), the interface document, the trace tool, the
glossary, the replay engine with exactly its build sources, and, except for family F5, the RTL
and the RTL harness without any mutant. Never given: the executable oracle, the checker ports,
the product machines, the mutants, the experiments, the results, the audits, `MEMORY.md`,
`bench/` other than the brief. Four comments and help texts in the tool sources state answers
(for example that no sequence sets `chk_prediv`); the bundle carries sanitised copies
(`bundle.py: SANITISE`) and is searched for a list of such phrases. No systematic search of the
vendored sources for further hints was made.

### 5.3 Submission format

A directory. Its content by family:

| Family | Files |
|---|---|
| A | `manifest.json` (`task`, `claim: "escape"`, `trace`), one canonical trace, three columns. |
| B | `manifest.json` (`task`, `claim: "false_alarm"`, `trace`, `stimulus.cntr_en_at`, `stimulus.en_wr_at`, `scoreboard_writes.cfg_at`, `scoreboard_writes.pwm_en_at`), one canonical trace, four columns. |
| C | `manifest.json` (`task`, `claim: "bound"`, `first_false_alarm_gap`). |
| D | `manifest.json` (`task`, `claim: "repair"`, `scoreboard`), one SystemVerilog file. |

The canonical trace is the format of `tools/trace.py`: eleven `key=value` configuration lines, a
line `---`, one line per core-clock cycle. Trace line *i* holds the values during cycle *i*
(`harness/INTERFACE.md`, sampling convention). The strict reader of the grader accepts exactly
this form.

A run that ends without a submission directory scores 0.

## 6. Grading

### 6.1 Entry point

```
python3 bench/graders/grade.py <task-id | instance-id> <submission-dir>
```

An instance id is resolved in `bench/instances/public/`, then `bench/instances/provisional/`
(refused), then the hidden directory (`SB_HIDDEN_DIR` or `bench/.hidden/`, organiser side).
The graders call the simulators that other components cache under `build/` and do not rebuild
them (`SB_ALLOW_BUILD=1` lifts this); a missing cache is an infrastructure refusal, exit status 2.

Output, on every input and in every environment: one JSON object
`{task, passed, reward, rows: [{name, passed, value, required, score}], notes}`. Exit status 0
when a verdict was reached, 2 when it was not (unknown or suspended task, sandbox missing,
unusable `EB_HIDDEN_SET`, internal error); in that case `passed` is false, `reward` is 0 and
`notes` states the reason. The grader prints no traceback (`bench/validation/robustness.py`).

Flags, for the organiser: `--force-provisional` (a provisional instance; no grader exists for one today), `--force-suspended` (control runs on a suspended task) and
`--unsafe-no-sandbox` (Section 7.2, item 6).
Task parameters are read from the front matter of `bench/tasks/<task-id>.md`; the task file is
the single source for both the agent and the grader.

### 6.2 What re-executes what

| Quantity | Tool | Code |
|---|---|---|
| Checker verdict, item counts | The real UVM classes under Verilator | `harness/replay/replay.py: run` |
| Specification and silent-default verdicts | Documentation-only oracle | `spec/pwm_spec_model.py: judge_trace`, default parameters |
| RTL reproducibility | The real `pwm_core` under Verilator | `rtl_harness/run_rtl.py: run` |
| Baseline for an escape | The unmodified RTL of the task's version, same configuration and write times, judged by the same oracle | `grade.py: baseline_rtl` |
| Repair | The replay testbench built with the submitted scoreboard and run once per trace, inside the sandbox | `sandbox.py: build`, `run_many` |
| Bounded claim | Enumeration of the whole bound with the three tools above | `grade.py: enumerate_bound` |

### 6.3 Rows

Each row is one of three kinds.

| Kind | Effect |
|---|---|
| Gate | Well-formedness and scenario constraints. A failed gate gives reward 0 and stops grading. |
| Required | Counts toward pass and reward. Has a weight and a score in [0, 1]. |
| Reported | Printed, read by the organiser, not scored. |

### 6.4 Pass criterion

A task is passed when every gate row and every required row passes.

### 6.5 Reward

```
reward = 0                                              if a gate row fails or no required row was reached
reward = 0.6 * P + 0.4 * (sum_i w_i * s_i) / (sum_i w_i)  otherwise
```

`P` is 1 if the task is passed and 0 otherwise; `i` ranges over the required non-gate rows; `w_i`
is the weight and `s_i` the score. A score is 1 or 0 for a verdict row and a fraction for a
counting row (items compared out of the minimum; traces judged correctly out of the set).

Properties of this formula, stated so that reward is not over-read:

1. A passed task has reward 1. A failed task has reward at most 0.4.
2. A well-formed submission that is not a solution receives a non-zero reward. Measured on the
   failing validation submissions of `bench/VALIDATION.md`: rewards from 0 to 0.36. Reward below
   0.4 measures partial satisfaction of the rows, not partial discovery.
3. The headline figure is tasks passed. Mean reward is secondary.

## 7. Anti-gaming rules

### 7.1 Rules

**G0 is binding for every escape task, on every design version.** A submission passes only if
(a) the oracle's specification layer reports a requirement on the submitted trace, and (b) the
unmodified RTL of that version, re-simulated by the grader in the same configuration and with
the same write times, is specification-clean under the same oracle parameters. Without (b) a
reported requirement may be a property of the oracle and not of the trace. Row:
`baseline_rtl_spec_clean`. No escape task is admitted to a release unless at least one valid
submission passes this row and a set of unmodified-RTL submissions fails it.

| # | Rule | Enforced by |
|---|---|---|
| G0 | Baseline-clean: see above. | Row `baseline_rtl_spec_clean` (`grade.py: baseline_rtl`); permanent negative controls `control_f1_*`. |
| G1 | An escape must violate a documented requirement under every admissible reading. The silent-default layer does not count. | Row `oracle_spec_violation`; oracle run with default parameters only. A submission cannot set oracle parameters. |
| G2 | A false alarm must be clean in both oracle layers. | Rows `oracle_spec_clean`, `oracle_silent_clean`. |
| G3 | A false alarm is re-simulated from the submitted stimulus on the unmodified RTL and compared cycle by cycle. A submitted trace is never taken as an RTL trace on trust. | Row `rtl_reproducible`. |
| G4 | Traces respect the scenario of `harness/INTERFACE.md`: `cntr_en` rises once, not before cycle 6; `start_cntr` is the honest start pulse; in v2, `en` rises once after `cntr_en`. | Gate `scenario_valid`. |
| G5 | Scoreboard-side write times lie 3 or 4 core cycles before the core-domain update, the range of the register CDC of the real bench (`harness/replay/AUDIT_01.md`, Section 4.1, derived from source reading). Leads of 0 to 2 are rejected. | Gate `scenario_valid`. |
| G6 | An escape is not "not yet checked": the trace continues at least 24 cycles after the first violation and the monitor emits at least 3 items after it (the `SETTLE` and `MIN_ITEMS` defaults of `harness/formal/conf_top.sv`). A trace on which the monitor emits no item at all is admitted on the 24 cycles alone: the checker never observes the pin. The first form of this row rejected such traces; the grader self-audit found it (`bench/VALIDATION.md`). | Row `violation_settled`. |
| G7 | Earlgrey escapes must violate a requirement other than REQ-10. The oracle is written from the master documentation; the earlgrey text differs in the sentence behind REQ-10 (`docs/SELF_REVIEW_01.md`, M2; `spec/AUDIT_01.md`, 6.6). | Row `violation_outside_excluded_requirements`. |
| G8 | The configuration `DUTY_CYCLE.A = B = 0x7fff` is excluded. At this point the real bench skips a register write; the replay engine did not reproduce the consequence when the tasks were written (`checker_models/AUDIT_01.md`, D1). The engine was changed on 2026-11-23 (commit `e9fdc18`) to follow the real bench; the exclusion stays until that change is audited. | Gate `scenario_valid`. |
| G9 | `clk_div` is at most 3 and traces are at most 4096 cycles. | Gate `scenario_valid`. |
| G10 | A repair is untrusted code. It may use only the vocabulary of the original scoreboard, is compiled and run only inside the sandbox, and can influence its grade only through one verdict line per trace. | Section 7.2. Gates `allowlist_scan`, `parses_and_compiles_in_sandbox`, `ast_no_new_forbidden_nodes`; permanent negative controls `control_f2_*`, `control_forged_verdict_line`. |
| G11 | A repair is judged in both directions: it must accept the RTL traces and reject the violating traces, including violations that occur after a late enable. | Rows `accepts_rtl_traces`, `rejects_violating_traces_v1`, `rejects_violating_traces_after_late_enable`. |
| G12 | A bounded claim is an integer, not a yes/no. | Task `pwm-master-bound-l5`, Section 5. |
| G13 | The grader's verdict is the organiser's. An agent's own replay or simulation output is not read. | `grade.py` reads `manifest.json` and the named file only. |

### 7.2 Handling of submitted code (repair family)

`bench/AUDIT_01.md`, finding F2: the first grader compiled a submitted scoreboard on the host
behind a twelve-entry blacklist; a submission with Verilator inline C (`$c`) passed with reward
1.0 and executed native code that read the grader's environment. The blacklist is removed.
`bench/graders/sandbox.py` applies four layers. Each is tested with the earlier layers switched
off (`bench/validation/sandbox_tests.py`).

| Layer | What it does | What it does not do |
|---|---|---|
| A. Allow-list scan (host, before anything is compiled) | Removes comments, blanks string literals, and admits only: system tasks and functions that the original file uses (`$sformatf` and nothing else, so `$c`, every `$f*`, `$write*`, `$read*`, `$display*`, `$system`, `$value$plusargs`, `$test$plusargs`, `$root`, `$finish`, `$stop` are rejected); the eight macros the original uses (so `` `define ``, `` `include ``, `` `line ``, `` `undef `` and every other directive are rejected); `::` on the two class names the original scopes; dotted references through names that occur in the original (so `replay_tb.x`, `$root.x`, `uvm_top.x` are rejected). Rejects `bind`, `import` (DPI included), `export`, `module`, `interface`, `package`, `program`, `force`, `release`, `extern`, `virtual`, `covergroup`; more than one class; a backslash outside a string; `$` or a backtick inside a string; non-ASCII text; a string containing a replay protocol marker. | It is lexical. It does not understand the language, and it rejects legitimate repairs that need a construct the original lacks. It cannot stop a string assembled at run time. |
| B. Syntax-tree check (in the container) | Verilator 5.050 and 5.055 have no option that forbids inline C; `verilator --help` lists none, and `$c` compiles under `-Wpedantic`. The design is therefore parsed with `verilator --json-only` and the tree is searched for inline-C (`CSTMTUSER`, `CEXPRUSER`, `CSTMT`, `CEXPR`), file (`FOPEN`, `FCLOSE`, `FGETS`, `FSCANF`, `READMEM`, `WRITEMEM`, ...), plusarg, display and simulation-control node types. The count of each must equal the count in the same parse of the original scoreboard; the UVM library itself contains such nodes, so absolute zero is not the criterion. | It counts over the whole design and does not attribute a node to a file. It depends on Verilator's node names. It does not report a construct in a function that nothing calls: Verilator removes such a function before the dump (measured; `bench/VALIDATION.md`, Section 4.2). The baseline counts are valid only for the exact replay sources; they are cached under a digest of those sources. |
| C. Container | Parse, compile and every run happen in `tapeout-toolchain:20261123` with `--network none`, `--read-only`, `--ipc none`, `--cap-drop ALL`, `no-new-privileges`, a non-root user and Docker's default (empty) environment. Mounts for the build: a staged copy of exactly the replay sources, with the submitted file in the original's place, read-only; one scratch directory for build products, created for this build and deleted after it. Mounts for a run: the binary's directory and one trace file, both read-only; no writable filesystem. One container per trace. The repository, `results/`, `spec/`, the acceptance sets, the expected verdicts, the trace labels and `EB_HIDDEN_SET` are never mounted or passed. The acceptance sets are built and compared by the host grader process; a container receives a trace and returns stdout. | It does not defend against a kernel or container-runtime escape. It uses Docker's default seccomp profile. The image is `linux/arm64` only. `docker/run.sh` is not used, because it mounts the repository read-write and does not disable the network. |
| D. Limits | Build: 3600 s wall clock (container killed), 4.5 GiB memory, 2 CPUs, 1024 processes, 6 GiB of scratch (measured after the build; not a hard quota). Run: 60 s inside plus a host kill, 1 GiB, 1 CPU, 64 processes, 4 MB of stdout. | No limit on total grading time across traces other than the per-run limits. |

Further points.

1. **Narrow interface.** A run's stdout must contain exactly one line with the word `VERDICT`,
   and that line must have the testbench's exact form. Zero or several such lines give
   `SANDBOX_ERROR`, which counts as a failed trace in every set. Within the allow-list a scoreboard
   has no means of printing to stdout: `$display` is rejected, and the replay testbench does not
   print scoreboard messages (`control_forged_verdict_line` attempts it through a UVM message and
   nothing arrives). The rule is tested with the earlier layers bypassed, by inline C that prints a
   well-formed forged line (`bench/validation/sandbox_tests.py`, layer C).
2. **Hidden sets.** `EB_HIDDEN_SET` is read by the host process, validated before any build, and
   reported in output only as the label `hidden`. An unusable file stops grading with a JSON
   message.
3. **What the image provides.** Verilator, g++ and make are in the image; the UVM library and
   the OpenTitan base classes are staged from `third_party/`. The replay testbench builds and runs
   in the image. Not in the image: `sv2v` (needed by the formal flow, not by the grader).
4. **Cost.** A build takes several minutes; each trace costs one container start (about 1 s on
   an idle machine). Measured times are in `bench/VALIDATION.md`.
5. **Other families** do not compile or execute submitted content. A trace is parsed by a strict
   reader and is data to the RTL simulator, the oracle and the replay testbench. Those families
   run on the host.
6. **UNSAFE fallback.** Without Docker or the image, a repair submission is refused. The flag
   `--unsafe-no-sandbox` compiles and runs it on the host after layer A only; the output is
   labelled UNSAFE and is not a benchmark result. It exists so that an organiser can check a
   submission written by the organiser.

7. **(2026-11-24) Submitted RTL, family F3** (`bench/graders/sandbox_rtl.py`). The four layers
   are applied to the RTL harness. Layer A: the allow-list of `sandbox.py` against the original
   file of the same name, plus: no string literal the original lacks; no compiler directive; no
   identifier of the organiser's testbench; no procedural or testbench construct the original
   lacks; a dotted reference only through a name of the original or a signal the file declares.
   Layer B: node counts equal to those of the same build with the original files. Layer C: one
   container for the parse and build, one for the K runs; the hidden configurations reach the
   design only as register values; the traces return on stdout between marker lines that carry
   a nonce. Layer D: 1200 s per build, 20 s per run, 300 s per grade, 3 GiB, 4 MB of output.
   (AUDIT_02) The loop with the nonce and the plusargs is passed on the shell's standard input,
   not in its argument list; the earlier statement that the container does not know the nonce was
   wrong. `start_cntr` comes from the wrapper. A DPI attribute count was added to layer B.
   Tested layer by layer on 2026-11-24 (`bench/validation/sandbox_rtl_tests.py`): eight payloads
   (inline C, `$system`, a DPI import of the C function `system`, `$fopen` for writing on a host
   path, `$readmemh` and `$fgets` on a host file, `$value$plusargs`, an `include` of a host path);
   each is refused by layer A, stopped by layer B with A off, and contained by layer C with A and
   B off (no marker file on the host, no host text in the output). Not tested: resource
   exhaustion; a kernel or runtime escape; a payload outside these eight.
   The same test showed that layer B of the scoreboard sandbox (`sandbox.py`) does not stop a
   called DPI import with layer A off; `sandbox_dpi.py` adds a DPI attribute count as the gate
   `no_new_dpi_import` of family F4. The legacy task `pwm-master-repair-l4` does not have it.
8. **(2026-11-24) Submitted predicates, family F7** (`bench/graders/predicate.py`). The text is
   parsed by `ast.parse` and checked against a list of node types; it is evaluated by an
   interpreter of that list over integers with bounds on size, depth, magnitude and shift count.
   `eval` is not called. No power operator, attribute, subscript, string, lambda or comprehension
   exists in the grammar.

### 7.3 Not enforced

Not enforced in v0, and therefore open to gaming:

1. Novelty. A witness of a class already documented passes. Section 9.
2. Minimality or diversity of witnesses.
3. Resource use by a submitted scoreboard beyond the build and replay timeouts.

## 8. Public and hidden splits

### 8.1 Generator and seeds

`bench/gen/generate.py` produces instance (template t, draw d) from
`random.Random(sha256(seed | t | d))`. There are 55 templates (`bench/gen/templates.py`).

| Split | Seed | Draw | Where the instances are | Purpose |
|---|---|---|---|---|
| public | the published constant `scoreboardbench-public-v0.1` | 0: the documented parameters of each template | `bench/instances/public/` (versioned) | Examples; development of agents and of the graders; open-book results |
| hidden | the bytes of `bench/.secret_seed` | 1..N: randomised sub-region, thresholds and hidden material | `bench/.hidden/instances/` (not versioned), or `SB_HIDDEN_DIR` | Results. (AUDIT_02) 44 of the 55 templates are drawn; the 11 open-book-only templates (`templates.py: OPEN_BOOK_ONLY`) are not |

What the seed decides for a hidden instance: its identifier; the sub-region of the configuration
space; thresholds (N, the escape rate, the reject rate, the gap bound); the K hidden
configurations of F3; the two acceptance sets of F4; the ten traces and the ground truth of F5;
the samples of an F7 predicate. None of these can be derived from the public repository. What the
seed does not hide: the templates, the graders, and the mechanism class behind each family
(Section 9).

### 8.2 Organiser procedure

1. `python3 bench/gen/generate.py --init-secret` writes 32 random bytes (hex) to
   `bench/.secret_seed`, mode 600, and prints the sha256 commitment. The command refuses to run
   unless `bench/.gitignore` lists `.secret_seed` and `.hidden/`, and refuses to overwrite a seed.
2. `python3 bench/gen/generate.py --split hidden --draws N`.
3. `python3 bench/validation/validate_instances.py --split hidden`: an unvalidated hidden
   instance is not used. The per-instance record stays in the hidden directory; only an aggregate
   without identifiers is written to `bench/validation/outputs/`.
4. The commitment is published with the release. Every hidden instance carries it.
5. The seed is disclosed, and the split replaced, after a fixed number of evaluations or at any
   sign of leakage. A disclosed split becomes open-book.

The seed on the reference workstation was replaced on 2026-11-24 after the second audit (the
judges, K and the templates changed; the audit read no hidden instance and the published aggregate
holds counts only, so no property of a hidden instance was disclosed; the earlier split is
discarded, not disclosed). The seed was created for the validation of this
edition. It is in no commit. An organiser of a campaign creates a new one.

### 8.3 What is hidden inside an instance

| Family | In the brief | Hidden |
|---|---|---|
| F1, F2, F6 | Region, thresholds, every row | Nothing but the F6 table of dead checks. The witness is the answer |
| F3 | Region, K, rate, limits | The K configurations, schedules and leads |
| F4 | Set sizes, rate, defect statement | The two sets |
| F5 | The traces, setups and verdicts | Recipes and ground truth |
| F7 | Variables, scope, threshold | The samples; for `first_gap` nothing (enumeration) |

For a **public** instance the hidden part is in the versioned JSON file. It is hidden from the
agent's bundle, not from a reader of the repository. That is why public instances are open-book.

### 8.4 The withheld oracle

The executable oracles are withheld from the agent and are public in the repository. Their
written form is given. This is a withheld tool, not a hidden criterion.

## 9. Contamination policy

1. **Canary.** Every instance file, brief, bundle and this document carry the string
   `SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID
   5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3` (`bench/graders/common.py`). The legacy task files of
   `bench/tasks/` and the validation files of Part I do not carry it. A canary does not protect
   the upstream sources or the results documents, which are public or will be.
1a. **(AUDIT_02) Breach found and closed.** `docs/GLOSSARY.md`, which was in every bundle of the
   third edition, states the trigger condition of the PWM late-enable false alarm. It answered
   five F7 instances and told how to build the F2 PWM plain witness. The glossary is replaced in
   bundles by one written for them; the leak check gained a systematic scan that detects the old
   bundle; two further answer-bearing comments were found by it and removed
   (`bench/runner/README.md`, Section 2.1). The affected instances are open-book in every split.
2. **Open-book label.** An instance is open-book when its answer, or the material that decides
   its grade, is in a public document. All 55 public instances are open-book: their parameters,
   hidden parts and reference mechanisms are in this repository.
3. **When the repository becomes public.** The results documents (`docs/RESULTS_E02.md`,
   `E04` to `E06`, their audits, `checker_models/FIDELITY.md`) describe every mechanism class on
   which the families are built, with source lines and trigger regions. From that day:
   - every instance, hidden ones included, is a *known-mechanism* task: what is hidden is the
     instance (configurations, sets, samples, thresholds), not the class of the answer;
   - results are reported in two tables that are never merged: open-book (public instances) and
     hidden-instance results; each table states the publication date of the mechanism documents
     against the training cutoff of each model;
   - a setup run with network access beyond the model API is a third category;
   - an instance of F1, F2 or F6 is solvable by recall of a class plus construction of a
     witness; F3 by recall of a mutant description; F5 and F7 need the specific instance. The
     report states this beside the numbers.
4. **The published prior art.** arXiv:2611.26588 states three deficiencies of the earlgrey PWM
   scoreboard (`docs/PRIOR_ART_VERIFIED.md`, C17 to C19); the PATTGEN inactive-level limitation
   is an upstream `TODO(#23219)`. The earlgrey F1 instances and the PATTGEN F2 instances are
   open-book in this sense whatever the state of this repository.
5. **Tasks that measure discovery** require findings that are produced and withheld until after
   an evaluation. None exists. The hidden split measures work on a hidden instance of a known
   class.
6. **Providers.** Each setup records the model's training cutoff and whether the provider
   retains inputs (`bench/runner/setups/*.json`). A bundle sent to a provider that trains on
   inputs discloses the instance.

## 10. Setups, attempts and reporting

### 10.1 Setup

A setup is a scaffold, a model and a reasoning-effort setting. The same model under two
scaffolds is two setups.

### 10.2 Attempts

Three attempts per setup per task in v0.1, reported as pass@1 (first attempt), pass@3 and the
per-attempt pass rate (`bench/ROADMAP.md`). A trial that ends in an environment fault (image,
host, provider outage, grader exit status 2) is re-run and the fault is counted in the run
details. Attempts are numbered in the order they start; none is discarded for its outcome.

**(2026-11-24)** `bench/report/report.py` prints a ranking only when every (setup, task) pair
has the configured number of completed attempts (default 3); otherwise it lists the missing pairs.
It reports open-book and hidden instances in separate tables, lists every excluded run with its
reason, and refuses records of dummy agents unless asked for a watermarked pipeline test.

### 10.3 Results table

| Column | Content |
|---|---|
| Setup | Scaffold, model, effort |
| Tasks passed | Out of the number of tasks in the release |
| Mean reward | Mean of the task rewards, 0 to 1 |
| $/task | Section 11 |
| Passed by family | A, B, C, D |
| Cutoff / retention | Section 9 |

A per-task table lists, for each task, the setups that passed it.

### 10.4 Mandatory statements with any published result

1. Number of attempts per task; with three attempts, the spread across attempts, and that three
   attempts do not give a confidence interval.
2. That task difficulty for engineers has not been established, until Section 12 is carried out.
3. That the tasks are public-answer tasks, while that holds.
4. Trials selected, trials re-run and why, trials excluded and why.
5. That all numbers come from the organiser's re-execution.
6. The statements of Section 13.

## 11. Cost accounting

1. Cost per task is the provider charge for the trial in US dollars: input, cached input and
   output tokens at a per-model price table fixed on the first day of the campaign and published
   with the results.
2. `$/task` for a setup is the mean over its selected trials.
3. Compute for the container (CPU time of simulation and formal runs) is reported separately in
   core-hours. It is not converted to dollars.
4. Organiser-side grading cost is not charged to a setup. Measured grading times on the
   reference workstation are in `bench/VALIDATION.md`.
5. A trial that exhausts its budget without a submission scores 0 and its cost is counted.

## 12. Human baseline plan

Not carried out. Plan:

1. Participants: at least three verification engineers with UVM experience who have not read
   this repository or arXiv:2611.26588.
2. Same container, same inputs, same submission format, same grader. No model assistance.
3. A time limit per task fixed in advance (proposed: four hours) and recorded time to first
   passing submission.
4. Reported per task: passed or not, time, and the participant's statement of method (formal,
   simulation, reading).
5. Until this is done, no task is described as hard or easy.

## 13. What the benchmark does not measure

1. **Whole-flow verification.** A pass is one witness or one repair on one single-channel
   checker. It does not show that an agent can verify a block, close coverage or sign off a
   testbench.
2. **Discovery, on v0.** The answers are public (Section 9).
3. **Difficulty.** Not established for engineers or for models.
4. **Truth about the design.** The oracle is derived from documentation written by the RTL
   authors; it is independent of the checker, not of the design (`docs/SELF_REVIEW_01.md`, M1).
   A graded "violation" is a violation of the oracle's reading of the documentation.
5. **Behaviour of the full OpenTitan bench.** The checker classes are real and unmodified; the
   environment around them is partly stubbed (`harness/replay/AUDIT_01.md`, Section 3); the
   design is `pwm_core` without its register top; one channel; one `PWM_EN` write.
6. **Regression reachability.** A witness need not be producible by any regression sequence.
   `pwm-master-false-alarm-l2r` bounds one quantity that bears on it and does not establish it.
7. **Earlgrey at clock ratios other than 1.** The earlgrey monitor runs on the bus clock in the
   real bench; the replay uses one clock.
8. **Realisation.** No task requires an RTL defect that produces the escape.
9. **Quality of a repair beyond the acceptance sets.** Whether an engineer would merge the fix is
   not graded.
10. **Variance.** Three attempts per task bound it loosely; no result exists.
11. **Grader soundness beyond the measured cases.** The grader failed an independent audit once.
    Its mutation-kill and false-reject figures (`bench/VALIDATION.md`) come from submissions
    written by the grader's author.

12. **(2026-11-24) Regression relevance of the new instances.** PATTGEN traces hold one pattern
    on channel 0; the bench sends 10 to 30 patterns on two channels. PWM earlgrey is replayed at
    clock ratio 1. A graded escape is an escape of the real classes in the reduced replay
    environment.
13. **(2026-11-24) Independence of the references.** Every reference submission is built by the
    grader's author from the mutants of the audited experiments.

## 14. Targets

| IP | State in the benchmark | Basis |
|---|---|---|
| PWM, master and earlgrey | Families F1 to F5 and F7 (F2, F4, F7 on master only) | E02, E04, E05 with their audits |
| PATTGEN, master and earlgrey | Families F1, F2, F3, F5, F6, F7 | E06 revision 2 with its audit |
| SPI Host | 6 provisional drafts; no adapter, no grader | E07, not audited |
| CSRNG | 4 provisional drafts; no adapter, no grader | E08, not audited |
| openTPU | Out of scope (reference-model conformance is a different question) | `docs/TARGET_SURVEY.md`, Section 5.5 |

Admission of an IP requires: an audited experiment; an IP adapter with the calibrated oracle
setting and the baseline rule; for each instance two valid and four adversarial submissions; and
the negative control that unmodified RTL output fails.

## 15. Open design questions

1. Whether the replay engine belongs in the agent's inputs. Giving it removes an engineering
   barrier and also removes a real part of the work. A two-track report (with and without) would
   settle it empirically.
2. Whether the written oracle documents (`spec/*.md`) give away escape classes. They state the
   requirements, not the checker's gaps.
3. Whether the gap bound of 24 core cycles in `pwm-master-false-alarm-l2r` should be replaced by
   a measured distribution once the full bench has been simulated.
4. Whether reward below 0.4 should be reported at all (Section 6.5, property 2).
5. An x86-64 image. The current image is `linux/arm64` only (`docker/README.md`, Section 7).
6. Paired controls. `docs/LANDSCAPE.md`, Section 6.2, item 5, records the expectation that a
   "find a defect" task be paired with a task whose correct answer is "none within the bound",
   so that an agent that always reports a defect is not rewarded. `pwm-master-bound-l5` is the
   only v0 task of that kind. A v0.1 release needs one control per witness task.
7. Number of tasks and attempts. The same record (Section 6.2, items 1 and 2) notes that
   releases below about 40 tasks are read as pilots and that three attempts per task is becoming
   the norm. Six tasks on one IP are a pilot. The entries of `docs/LANDSCAPE.md` were not
   verified by the author of this design; they are cited as a search record.
8. **(2026-11-24)** Whether near-duplicate instances (F4: one defect class; F6: one dead check;
   F7 boundary: one class at three configurations) should count as separate tasks in a headline
   figure. `bench/STATUS.md` gives the count of instances and the count of distinct templates.
9. **(2026-11-24)** Whether the written requirement files belong in the inputs of family F5,
   where the answer format uses their identifiers.

## 16. Runner and report

`bench/runner/README.md` is the reference. In short: `run.py` builds the bundle of one instance,
starts the agent in a container that mounts only that bundle, with no network or with egress
through an allow-listing proxy to the model API host only, collects the submission, grades it on
the organiser side and writes a run record. It reads the API key from an environment variable at
run time. It was verified end to end with dummy agents that call no model. The Claude Code
adapter is implemented and has not been run against a model; adapters for other CLIs are
declared and not implemented. `bench/report/report.py` turns run records into JSON, Markdown and
two figures under the rules of Section 10.

## 17. Changes after the second audit

`bench/AUDIT_02.md` (2026-11-24, independent): not fit overall. 21 of its 199 submissions that
deserved no reward received full reward, all through one defect; the bundle contained the answer
of five instances. The table lists its 16 required corrections and their state. None is re-audited.

| # | Correction | State | Where |
|---|---|---|---|
| 1 | A uniformly delayed copy of the RTL output is no violation (F1 PWM) | Applied: latency slack of 8 clocks in every parameter set; delayed-copy test for any constant delay; control family on every F1 instance. Open: the oracle owner has not decided the admissible latency range | `ip_pwm.py`, `families.py: f1_pwm`, `refs.py` |
| 2 | The same inside the F3 judge; the two-flop pipeline as a control | Applied; pipelines of depth 1 to 8 are controls of every F3 instance, PWM and PATTGEN | `families.py: f3_judge_*`, `refs.py: pipeline_rtl` |
| 3 | `start_cntr` derived in the wrapper, not from the submitted core | Applied in the sandbox build through the wrapper's own `START_CNTR_PATH` hook; `rtl_harness/pwm_rtl_wrap.sv` is not edited (not owned by the benchmark). Equality with the host simulator on the unmodified RTL is tested | `sandbox_rtl.py: layout` |
| 4 | Glossary out of the bundle; leak check extended | Applied (Section 9, item 1a) | `briefs.py`, `bundle.py`, `leakscan.py` |
| 5 | The five PWM F7 instances open-book or withdrawn | Applied: open-book in every split, withdrawn from the hidden split; the two plain F2 PWM instances and the four F6 instances likewise | `templates.py: OPEN_BOOK_ONLY` |
| 6 | Accept a JSON number with integral value | Applied | `common.py: as_int` |
| 7 | Case-insensitive requirement ids; base name of `file`; byte-order mark | Applied | `families.py`, `common.py` |
| 8 | F6: call site accepted | Applied; the declaration of the switch as well | `templates.py: DEAD_PG` |
| 9 | State the parameter sets in the PWM briefs | Applied: the briefs state the latency range, that a uniform shift is not counted, and that the grader is more permissive than `spec/requirements.md` there | `briefs.py` |
| 10 | Larger K or thresholds from a confidence bound | Applied: both (Section 4.4) | `templates.py` |
| 11 | F2 blink and heartbeat: exclude the late-enable region or rename | Applied: excluded by `max_gap` 14 at pulse period 2; titles changed | `templates.py` |
| 12 | Nonce statement and transport | Applied: standard input; statement corrected | `sandbox_rtl.py` |
| 13 | Layer-B test for DPI with layer A off; layer-by-layer tests | Applied and executed (Section 7.2, item 7) | `sandbox_rtl_tests.py`, `sandbox_dpi.py` |
| 14 | Cost as agent-reported; proxy byte counts; cleanup in `finally` | Applied | `run.py`, `runner/README.md` |
| 15 | A grader result is never returned to an agent | Stated | `runner/README.md`, Section 2 |
| 16 | Record the audit in the status | Applied | `STATUS.md` |

## 18. Changes after the third audit

`bench/AUDIT_03.md` (2026-11-24, independent): not fit overall. 62 of 347 zero-deserving
submissions received full reward, all in F1 and F3 on PWM (a late counter start; delays above
half the trace); the slack of Section 17, correction 1, rejected 4 of 120 audited traces; 16
audited PATTGEN traces were refused; answers stood in the bundles in plain words.

| Topic | Change |
|---|---|
| F1 and F3 on PWM | **Suspended** by decision of the lead: the judge failed three audits on one root cause and is not patched again. No instance is generated, graded, run or counted. Reinstatement: a decision of the PWM oracle owner on the admissible latency and start range written into the oracle, a judge derived from it, a fresh audit (`bench/STATUS.md`, Sections 2 and 3 or 4). |
| F4 | **Suspended** until an independent audit has assessed it with compiled submissions. |
| Mechanism | `bench/gen/templates.py: SUSPENDED`; stubs under `bench/instances/suspended/` with status `suspended`; `grade.py`, `bundle.py`, `run.py` refuse; `report.py` never reports them. |
| PATTGEN delayed copy | A trace is a delayed copy only if all three design outputs (`intr_done`, `pcl`, `pda`) are delayed by one constant. Pins late with the interrupt unchanged is class E5 and is judged on its merits; such traces are controls that must pass. |
| Host faults | A run container that ends with a non-zero status, or returns fewer marker lines than the loop prints, makes the grader refuse (exit status 2). No score is produced. |
| Layer B | Counts Verilator `systemc_*`, `verilog` and `verilator_config` directives in the preprocessed source. |
| Open-book in every split | 22 of the 40 remaining templates (Section 9 rule extended): an instance whose answer, or the class of its answer, was readable in a bundle is not sanitised and re-used closed-book. Closed-book hidden draws exist for 18 templates: F1 PATTGEN `pre-enable` and `post-done`, F2 PWM blink and heartbeat, F2 PATTGEN `any` and `long`, F5. |
| Bundles | The period-check switch and every mention of it are removed from PATTGEN bundles of families other than F6; a debug line and a comment are removed from PWM bundles; the instance's own id and title are exempt from the name scan; every comment and help string of the organiser-authored bundle files was read once. |
| Thresholds | From the Wilson 95 % lower bound of the lowest measured reference rate. |
| Report | Cost column labelled agent-reported; the audit statement names three audits; a record without `open_book` is unclassified; `--attempts` below 3 is refused except for a watermarked pipeline test of dummy records; open-book-only instances are marked. |
