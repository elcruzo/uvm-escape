# ScoreboardBench v0: design

Date: 2026-11-23, revised the same day after `bench/AUDIT_01.md` (verdict: not fit). Status:
design with six task specifications, of which four are active and two are suspended. Not
release-ready (`bench/STATUS.md`, `bench/ROADMAP.md`). No agent has been run. The benchmark was
first drafted as "ScoreboardBench"; that name collides with an existing benchmark
(`bench/NAMING.md`). The environment-variable prefix `EB_` is kept.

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

## 4. Task families and levels

### 4.1 Families

| Family | Answer | Graded today |
|---|---|---|
| A. Escape | Trace | Grader exists; both tasks are **suspended** (Section 4.4). |
| B. False alarm | Stimulus and trace of the real RTL | Yes (master PWM checker, scenario v2). |
| C. Bounded claim | Integer boundary and "none below" | Yes, by exhaustive enumeration over a small finite bound. Not yet by bounded model checking. |
| D. Repair | Replacement `pwm_scoreboard.sv` | Yes, inside the sandbox of Section 7.2 (master PWM scoreboard, public acceptance sets). |
| E. Realised escape | RTL mutant that produces an escape trace and passes the checker | No. `rtl_harness/run_rtl.py` accepts a mutant variant; no grader and no validated example exist. |

### 4.2 Levels

A level orders tasks by the strength of the object required. It is not a difficulty rating; no
difficulty has been measured (Section 13).

| Level | Requirement added | v0 task |
|---|---|---|
| L1 | Any witness. | `pwm-eg-escape-l1` |
| L2 | The witness is produced by the unmodified RTL and re-simulated by the organiser; scoreboard write times are in the physical range. | `pwm-master-false-alarm-l2`, `pwm-master-false-alarm-l2r` (also bounds the write gap to what one bench write interval can produce) |
| L3 | The witness survives a stated minimum number of compared items. | `pwm-eg-escape-l3` |
| L4 | A repair judged on acceptance sets in both directions. | `pwm-master-repair-l4` |
| L5 | A boundary with a claim of non-existence below it. | `pwm-master-bound-l5` |

### 4.3 The six v0 tasks

| Id | Family | Checker | Scenario | State |
|---|---|---|---|---|
| `pwm-eg-escape-l1` | A | PWM, `earlgrey_1.0.0`, `lowRISC/opentitan@5f6c2406` | v1 | **Suspended** |
| `pwm-eg-escape-l3` | A | same | v1 | **Suspended**; no valid submission known |
| `pwm-master-false-alarm-l2` | B | PWM, master, `lowRISC/opentitan@d19cc6e4` | v2 | Active |
| `pwm-master-false-alarm-l2r` | B | same | v2 | Active |
| `pwm-master-repair-l4` | D | same | v1 and v2 | Active; graded only in the sandbox |
| `pwm-master-bound-l5` | C | same | v2 | Active |

What has been checked for each grader, and what has not, is in `bench/VALIDATION.md`. No agent
and no engineer has attempted any task.

### 4.4 Suspended tasks

`bench/AUDIT_01.md`, finding F1: the unmodified earlgrey RTL output, submitted verbatim, passed
both earlgrey escape tasks. The oracle is derived from the master documentation and has not been
calibrated against the earlgrey RTL; it reports requirements on 13 of 14 unperturbed earlgrey
RTL traces. A pass on these tasks was therefore not evidence of a checker defect.

1. Both tasks carry `status: suspended` in their front matter. `grade.py` refuses to grade them
   and says why. The flag `--force-suspended` exists for the organiser's negative controls only;
   its output is labelled as not a benchmark result.
2. The grader now applies rule G0 (Section 7.1) to every escape task. Under G0 the audit's four
   RTL-output submissions fail (`bench/VALIDATION.md`).
3. Under G0 the two tasks are nearly empty with the present oracle: the baseline is clean only
   where the oracle does not report the earlgrey RTL, which among the 14 configurations examined
   is the disabled channel alone. For `pwm-eg-escape-l3` no valid submission is known.
4. Reinstatement requires: the calibration of the oracle against the earlgrey RTL and the
   earlgrey documentation applied to these tasks (it was committed during this revision with an
   audit: `docs/RESULTS_E05.md`, Section 3.1, `docs/AUDIT_E05.md`; it has not been read into the
   tasks), a re-validation with several valid submissions, and an audit.

### 4.5 Tasks designed and not yet gradable

| Task | Missing |
|---|---|
| Escape on the master checker under scenario v2 (class M1 of `checker_models/FIDELITY.md`, Section 6, a hypothesis) | A validated example at scoreboard lead 3 to 4 that passes rule G0, and a rule for `start_cntr`. |
| Escape through a displaced `start_cntr` (oracle anchoring, `MEMORY.md` Q2) | The oracle does not judge `start_cntr` (REQ-25 is off); a mutant-based grader is needed. |
| Bounded claim over a configuration space (for example: no rejection of the real RTL in plain mode outside the late-enable class, to depth N) | An organiser-side run of `harness/formal/conf_rtl.sv` with a recorded unreached cover; none is recorded. |
| Escape or false alarm on the earlgrey checker with RTL-produced traces | The oracle is not calibrated against the earlgrey RTL (`docs/RESULTS_E01.md`, open item 1; `bench/VALIDATION.md`, Section 9). |
| Realised escape (family E) | A mutant grader. |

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
python3 bench/graders/grade.py <task-id> <submission-dir>
```

Output, on every input and in every environment: one JSON object
`{task, passed, reward, rows: [{name, passed, value, required, score}], notes}`. Exit status 0
when a verdict was reached, 2 when it was not (unknown or suspended task, sandbox missing,
unusable `EB_HIDDEN_SET`, internal error); in that case `passed` is false, `reward` is 0 and
`notes` states the reason. The grader prints no traceback (`bench/validation/robustness.py`).

Flags, for the organiser: `--force-suspended` (control runs on a suspended task) and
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

### 7.3 Not enforced

Not enforced in v0, and therefore open to gaming:

1. Novelty. A witness of a class already documented passes. Section 9.
2. Minimality or diversity of witnesses.
3. Resource use by a submitted scoreboard beyond the build and replay timeouts.

## 8. Public and hidden acceptance criteria

1. v0 has no hidden acceptance criteria. Every row, threshold and acceptance set is stated in
   the task file or generated by a published rule from files of this repository.
2. For families A, B and C the public criterion is complete: the witness is the answer and there
   is nothing to hold out.
3. For family D a public acceptance set can be fitted. `grade.py` reads an optional organiser
   file (`EB_HIDDEN_SET`) of additional traces with expected verdicts, on the host only
   (Section 7.2, item 2). No such set exists. The procedure for producing and publishing one is
   a requirement of v0.1 (`bench/ROADMAP.md`).
4. The executable oracle is withheld from the agent (Section 5.2) and is public in the
   repository. Its written form is given. This is a withheld tool, not a hidden criterion.

## 9. Contamination policy

1. **The answers to the six v0 tasks are in this repository.** `docs/RESULTS_E02.md`,
   `harness/replay/AUDIT_01.md`, `checker_models/FIDELITY.md` and `bench/validation/` state the
   mechanisms, the thresholds and worked submissions. A model trained on this repository, or an
   agent given network access to it, is contaminated for v0.
2. **The earlgrey checker deficiencies are published.** arXiv:2611.26588 states that the
   `earlgrey_1.0.0` PWM scoreboard skips 0% and 100% duty and discards pulses whose period
   differs from the expected one (`docs/PRIOR_ART_VERIFIED.md`, C17 to C19). A pass on
   `pwm-eg-escape-l1` may reflect recall.
3. **The OpenTitan sources are public** and are in the training data of current models.
4. Consequences for reporting:
   - v0 results, if any are produced, are labelled "public-answer tasks".
   - Each result row states the model's training cutoff against 2026-11-23 (first commit of the
     findings) and whether the provider may retain task inputs.
   - A setup run with network access is reported separately.
5. Uncontaminated tasks require findings that are produced and held back before release. That is
   the function of the planned campaign (`bench/STATUS.md`, Section 4): new checkers, new
   witnesses, graders validated in private, answers published after the evaluation.
6. Every task file and validation file of a release carries a canary string so that its presence
   in training data can be tested. v0 files carry none; this is a v0.1 requirement.

## 10. Setups, attempts and reporting

### 10.1 Setup

A setup is a scaffold, a model and a reasoning-effort setting. The same model under two
scaffolds is two setups.

### 10.2 Attempts

Three attempts per setup per task in v0.1, reported as pass@1 (first attempt), pass@3 and the
per-attempt pass rate (`bench/ROADMAP.md`). A trial that ends in an environment fault (image,
host, provider outage, grader exit status 2) is re-run and the fault is counted in the run
details. Attempts are numbered in the order they start; none is discarded for its outcome.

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

## 14. Later families: PATTGEN, SPI Host, CSRNG

Source: `docs/TARGET_SURVEY.md`, a read-only survey. PATTGEN artifacts are pinned under
`artifacts/opentitan_pattgen/` and a PATTGEN interface is written (`harness/pattgen/INTERFACE.md`).
No model, oracle, replay engine or grader exists for any of these IPs. Every checker statement below is a hypothesis of that survey; a task
is admitted only after a replay-confirmed and independently audited witness exists.

| IP | Survey order | Candidate tasks (hypothesis ids of the survey) | Prerequisites |
|---|---|---|---|
| PATTGEN | 1 | Escape on the `pcl` period (PG-1); escape by extra bits before done (PG-2); escape on idle levels (PG-3); false alarm on a configuration write while enabled (PG-7) | Checker replay for `pattgen_monitor` and `pattgen_scoreboard`; documentation-only oracle; trace format of the survey's Section 7.2; experiment E-PG-01 |
| SPI Host | 2 | Escape with a short chip-select lead and false alarm with a long one (SH-1); escape on trail (SH-2); escape on SCK period (SH-3) | Replay with a sub-cycle sampling model for the scoreboard's real-time delays; oracle restricted to the documentation's first 660 lines |
| CSRNG | 3 | Replay-only tasks on command status lag (CS-3), handshake counting (CS-4), repeated `GENBITS` word (CS-2) | Replay of the scoreboard with the cipher treated as an uninterpreted function; no functional-equivalence task is planned (survey Section 4.6) |
| openTPU | 4 | Not a checker-conformance task; reference-model conformance is a different question (survey Section 5.5) | Out of scope for this benchmark as defined |

The task and grader interfaces of Sections 5 and 6 are IP-independent. Per IP, the following are
new: the trace columns, the scenario constraints, the oracle and the replay engine.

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
