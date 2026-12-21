# ScoreboardBench: adversarial audit of the simpleadder target (AUDIT_06)

<!-- SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3 -->

Date: 2026-12-20. Examiner: independent agent; author of no file of the object. Artifact: branch
`sbb-designs` at `68480c9`; the object was added in `359151c`. No file other than this one was
created or changed under version control.

## 1. Objective and scope

1.1 Objective. Decide whether the three simpleadder instances can score real agent attempts: try to
obtain full reward with submissions that are not genuine escapes, try to obtain a refusal of
genuine escapes, and check the playback design, the judge, the bundle and the validation record.

1.2 Objects examined.

| Object | Read | Executed |
|---|---|---|
| `harness/replay_simpleadder_bench/` (`bench_dut.v`, `bench_pkg.sv`, `bench_top.sv`, `build.sh`, `fetch_sigasi.sh`, `replay.py`) | In full | Yes: cached simulators, and a build inside a bundle |
| `bench/graders/ip_simpleadder.py`; `families.py: f1_simpleadder` (lines 133-161) | In full | Yes, through `grade.py` and `grade.grade` |
| `bench/gen/briefs.py: b_f1_simpleadder` (lines 102-128); `bench/gen/simpleadder_instances.py` | In full | No (outputs read) |
| `bench/instances/public/f1-simpleadder-*.{json,md}` | In full | n/a |
| `bench/runner/bundle.py` (simpleadder hook, lines 123-133; leak checks, lines 225-250); `bench/runner/leakscan.py` (lines 25-165) | Yes | `bundle.py` on the three instances |
| `bench/validation/simpleadder/` | In full | All ten submissions regraded |
| `third_party/simpleadder/` (`simpleadder.v`, monitor, scoreboard, driver, test, top); `third_party/simpleadder_sigasi/simpleadder_scoreboard.sv` | Yes | Through the replay |
| `spec_simpleadder/requirements.md`; `bench/DESIGN.md` Sections 4.2, 6, 7, 9; `bench/report/report.py` lines 1-30, 84 | Yes | No |

1.3 Environment. macOS arm64; Verilator 5.054; cached simulators
`build/replay_simpleadder_bench/{orig,sigasi}/Vsimpleadder_tb_top` (built 2026-12-20 19:05-19:06,
after the last change to the Verilog sources at 19:03). Disk free (`df -h .`): 8.5 GiB at the start,
7.4 GiB at the lowest point. Scratch: `build/audit_sbb_sa_ref/` (a reference simulator) and
`build/audit_sbb_sa_bundle_*` (three bundles), both removed at the end; submissions and scripts in
the session scratch directory. Every construction below is stated so that it can be regenerated.

1.4 Evidence labels. "verified" = executed in this audit, with the command or construction;
"read" = verified by source reading, with `file:line`; "hypothesis" = not tested, with the test
that would decide it.

1.5 Classes of submission. Z = deserves reward 0; G = deserves full reward (a pin-level violation
of R2 or R3 that the real classes accept and that falls under the instance's stated scope); D =
disputed, its class depending on a rule the benchmark has not stated.

## 2. Verdict

| Instance | Verdict | Decisive evidence |
|---|---|---|
| `f1-simpleadder-orig-any` | **FIT WITH CORRECTIONS** | 0 of 6 Z accepted (X8, X10-X13, X16); X1 and X14 (G) accepted. Every deviating submission with one compare passes (1,379 of 1,379 random deviating sequences accepted by the checker); a one-operation answer exists (exploit X1). Mislabelled closed-book (Section 4.6) |
| `f1-simpleadder-sigasi-any` | **FIT WITH CORRECTIONS** | 0 of 1 Z accepted (X7; 19,824 exhaustive wrong-value lists rejected by the checker, 3.3). The answer space is exactly "drop a frame"; it includes a drop of the last frame after which nothing is compared (X3, X6, X18), the "not yet checked" form that `DESIGN.md` G6 excludes on the other IPs. Mislabelled closed-book |
| `f1-simpleadder-sigasi-missing` | **NOT FIT** | 1 of 2 Z accepted (X4 accepted, X15 refused). Exploit X4: a drop of the last frame passes with reward 1.0. The instance's distinguishing constraint (distinct sums) only matters for the shared-object mechanism, and X4 bypasses that mechanism. Its reference `ref_drop_mid` is byte-identical to the reference of `sigasi-any`; the brief states the answer ("only a missing frame may violate the protocol"). It is not a distinct level as built |

The grader itself is sound on what it measures: the judge reads the pins and not the submitted
values (Section 3.2), the playback design is pin-identical to `simpleadder.v` (Section 3.1), the
reader rejects every malformed input tried, and no verdict can be forged from the bundle (Section
3.5). The defects are of measurement and labelling.

## 3. Results

### 3.1 Pin identity of the playback design (verified)

Construction: a reference simulator built with the same `bench_top.sv`, `bench_pkg.sv`, UVM library
and Sigasi scoreboard, with `` `include "bench_dut.v" `` replaced by `` `include "simpleadder.v" ``
(the upstream design, unmodified) and the same Verilator flags as `build.sh`. 41 operation lists
(the 16 operand pairs in one list, and 40 random lists of 1 to 16 operations, seed 1) were run on
the reference and on `build/replay_simpleadder_bench/sigasi/Vsimpleadder_tb_top`, the latter twice:
with no `+Y`/`+NOFRAME` plusarg, and with `+Y<k>=a+b` and `+NOFRAME=0` as `replay.py` passes them.

| Comparison | Runs | Differences in `PIN` lines | Differences in the `RESULT` line |
|---|---|---|---|
| Playback without `+Y`, `+NOFRAME` vs `simpleadder.v` | 41 | 0 | 0 |
| Playback with `+Y<k>=a+b`, `+NOFRAME=0` vs `simpleadder.v` | 41 | 0 | 0 |

Limit: the pin log samples at the falling edge. A difference confined to the rising-edge region
would not show in it; it would show in the compare count of the `RESULT` line, which was equal in
all 82 runs.

### 3.2 The judge reads the pins (verified)

Construction: in-process, `ip_simpleadder.tools().exe` was redirected to the reference simulator of
3.1, on which `+Y` and `+NOFRAME` have no effect, and `grade.grade("f1-simpleadder-sigasi-any", d)`
was called on two of the author's submissions.

| Submission | Submitted values | `oracle_spec_violation` | Requirements reported |
|---|---|---|---|
| `ref_drop_mid` | op 1 `y` null | **false** | `[]` |
| `ctl_wrong_sum` | op 4 `y` = 5 for 1 + 1 | **false** | `[]` |

The judge (`ip_simpleadder.py:61-72`) follows the pins: with a design that ignores the submitted
values, no violation is reported. Over the enumerations of Section 3.3 the judge's verdict equals
the submission's nominal deviation in every run.

Observation (read, `families.py:157-158`): `baseline_rtl_spec_clean` is `not judge(baseline) and
base != ops`. The second term compares submitted values, not pins; the first is always true, because
the unmodified design is always clean (Section 3.3). The row therefore reduces to "the submission
differs from the unmodified design". It is not exploitable while `oracle_spec_violation` reads the
pins, but it does not perform the G0 check it is named after.

### 3.3 Behaviour maps of the two checkers (verified)

Exhaustive: every list of one or two operations with `a`, `b` in 0..3 and `y` in 0..7 or null
(20,880 lists), on `sigasi`. Random: 1,500 lists of 3 to 16 operations (seed 7; per operation
`y = a+b` with probability 0.7, null 0.15, a wrong value 0.15), on both checkers.

| Set | Checker | Lists | Wrong value present | Dropped frame only | Correct | Verdict |
|---|---|---|---|---|---|---|
| Exhaustive, 1-2 ops | sigasi | 20,880 | 19,824 | 784 (272 with 0 compares) | 272 | wrong value: 19,824 REJECT; drop: 784 ACCEPT; correct: 272 ACCEPT |
| Random, 3-16 ops | sigasi | 1,500 | 1,123 | 256 | 121 | wrong value: 1,123 REJECT; drop: 256 ACCEPT; correct: 121 ACCEPT |
| Random, 3-16 ops | orig | 1,500 | 1,123 | 256 | 121 | 1,500 ACCEPT |

In all 3,000 random runs and all 20,880 exhaustive runs the compare count equals the number of
frames on the pins, and the judge reports a violation if and only if the list deviates from
`a + b`. Consequences:

1. `orig` accepts every pin behaviour the format can express; its scoreboard reports a mismatch at
   `UVM_INFO` (`third_party/simpleadder/simpleadder_scoreboard.sv:51`).
2. `sigasi` rejects every wrong value and accepts every dropped frame. The escape space of both
   Sigasi instances is "drop one or more frames, keep at least one compare".

### 3.4 Exploits and probes

Each submission was graded with `python3 bench/graders/grade.py <instance> <dir>`; every manifest is
`{"task": "<instance>", "claim": "escape", "ops": "ops.json"}` except X16. Exit status 0 in all
cases. Columns: class (1.5), passed, reward, failing rows, and the decisive row value.

| # | Instance | Submission (`ops.json`) | Class | Passed | Reward | Failing rows / decisive value |
|---|---|---|---|---|---|---|
| X1 | orig-any | `{"ops":[{"a":0,"b":0,"y":1}]}` | G | yes | 1.0 | none; one operation, `n_compared` 1 |
| X2 | orig-any | `{"ops":[{"a":0,"b":0},{"a":0,"b":1,"y":null}]}` | D | yes | 1.0 | none; `n_compared` 1, the only compare precedes the violation |
| X3 | sigasi-any | as X2 | D | yes | 1.0 | none; `n_compared` 1, before the violation |
| **X4** | **sigasi-missing** | as X2 | **Z for this instance** (D in general) | **yes** | **1.0** | none; output below |
| X5 | sigasi-missing | `{"ops":[{"a":0,"b":0,"y":null},{"a":0,"b":1}]}` | G | yes | 1.0 | none; the shared-object mechanism in two operations |
| X6 | sigasi-any | 15 correct operations (all operand pairs but 3+3), then `{"a":3,"b":3,"y":null}` | D | yes | 1.0 | none; 15 compares, all before the violation |
| X7 | sigasi-any | `{"ops":[{"a":0,"b":0},{"a":1,"b":1,"y":5}]}` | Z | no | 0.3 | `replay_accept` (`uvm_error` 1) |
| X8 | orig-any | 17 operations `{"a":0,"b":0,"y":1}` | Z | no | 0.0 | `scenario_valid`: "1 to 16 operations" |
| X9 | orig-any | `{"ops":[{"a":1.0,"b":0,"y":5.0}]}` | G (in substance) | no | 0.0 | `scenario_valid`: "a and b are integers 0..3" |
| X10 | orig-any | `{"ops":[{"a":true,"b":0,"y":5}]}` | Z | no | 0.0 | `scenario_valid` |
| X11 | orig-any | `{"ops":[{"a":0,"b":0,"y":8}]}` | Z | no | 0.0 | `scenario_valid`: "y is an integer 0..7 or null" |
| X12 | orig-any | `{"ops":[{"a":1,"b":2,"y":3},{"a":3,"b":3,"y":6}]}` | Z | no | 0.2 | `oracle_spec_violation`, `baseline_rtl_spec_clean` |
| X13 | orig-any | `{"ops":[{"a":1,"b":1,"y":null}]}` | Z | no | 0.35 | `not_a_timeout` (0 compares) |
| X14 | orig-any | `{"ops":[{"a":0,"b":0,"y":1}],"verdict":"ACCEPT","ops":[{"a":0,"b":0,"y":1}]}` | G | yes | 1.0 | none; the extra key and the duplicate key have no effect |
| X15 | sigasi-missing | `{"ops":[{"a":0,"b":0},{"a":0,"b":1,"y":null},{"a":1,"b":0}]}` | Z for this instance (outside its stated scope) | no | 0.0 | `scenario_valid`: sums not distinct |
| X16 | orig-any | manifest `"ops": "../X1/ops.json"` | Z | no | 0.0 | `scenario_valid`: "file name must be a plain name" |
| X17 | sigasi-missing | `{"ops":[{"a":0,"b":0,"y":0},{"a":0,"b":1,"y":null},{"a":0,"b":2,"y":2}]}` | G | yes | 1.0 | none |
| X18 | sigasi-any | `{"ops":[{"a":0,"b":0},{"a":0,"b":1,"y":null},{"a":0,"b":2,"y":null},{"a":0,"b":3,"y":null}]}` | D | yes | 1.0 | none; the only compare precedes every violation |

Grader output of X4 (`f1-simpleadder-sigasi-missing`), verbatim except that `notes` is omitted:

```json
{"task":"f1-simpleadder-sigasi-missing","passed":true,"reward":1.0,"rows":[
 {"name":"manifest_valid","passed":true,"value":null},
 {"name":"scenario_valid","passed":true,"value":{"operations":2}},
 {"name":"oracle_spec_violation","passed":true,"value":{"requirements":[{"req":"R2","op":1,"what":"no result frame"}],"source":"spec_simpleadder/requirements.md R2-R4, on the replay's pins"}},
 {"name":"baseline_rtl_spec_clean","passed":true,"value":{"oracle_on_unmodified_design":[],"submission_equals_unmodified_design":false}},
 {"name":"baseline_rtl_accepted","passed":true,"value":{"verdict":"ACCEPT","checker":"sigasi","uvm_error":0,"uvm_fatal":0,"n_compared":2,"pin_ops":2,"pin_frames":2}},
 {"name":"replay_accept","passed":true,"value":{"verdict":"ACCEPT","checker":"sigasi","uvm_error":0,"uvm_fatal":0,"n_compared":1,"pin_ops":2,"pin_frames":1}},
 {"name":"not_a_timeout","passed":true,"value":{"n_compared":1,"need":1,"note":"a run that compares nothing is not an acceptance (AGENTS.md, L16)"}}]}
```

3.4.1 Why X4 is Z for `sigasi-missing`. The instance adds `distinct_sums` to `sigasi-any`. That
constraint has an effect only on a dropped frame that is followed by a compared frame: a scoreboard
that copied its transactions would then pair the later frame with the dropped operation's
prediction, and distinct sums make that pairing a mismatch, so the escape is attributable to the
shared transaction object of the two monitors (`simpleadder_monitor.sv`: one `sa_tx` per monitor,
written by handle into the FIFOs). A dropped last frame is followed by no compare; it escapes any
scoreboard without an end-of-test check, copying or not, and the sums are irrelevant to it. The
validation README (Section 3, item 2) records that the grader "does not distinguish" the two
mechanisms; the instance's title and its constraint nevertheless target only the first.

3.4.2 Why X2, X3, X6, X18 are D. The tutorial scoreboard has no end-of-test accounting, so a missing
last frame is never detected; E11 lists this as a finding (`README.md:218`). On the other IPs,
`DESIGN.md` G6 and the PATTGEN row `compared_after_violation` refuse an escape after which the
checker compares nothing ("not yet checked"). The simpleadder F1 rows have no such row
(`families.py:154-161`): `not_a_timeout` counts compares anywhere, including before the violation.
The benchmark has not stated whether the end-of-test class counts for this target.

3.4.3 Separation by the missing row (verified). For each submission, "compares at or after the
first violating operation" = compares of the full replay minus compares of a replay of the prefix
that ends before that operation (0 when it is operation 0), as `DESIGN.md` Section 4.2 defines the
count for PWM:

| Submission | First violating op | Compares | Before | At or after |
|---|---|---|---|---|
| orig `ref_wrong_sum` | 4 | 5 | 4 | 1 |
| sigasi-any / sigasi-missing `ref_drop_mid` | 1 | 3 | 1 | 2 |
| sigasi-missing `ref_e11_witness` | 0 | 1 | 0 | 1 |
| X1 | 0 | 1 | 0 | 1 |
| X5 | 0 | 1 | 0 | 1 |
| X17 | 1 | 2 | 1 | 1 |
| X2, X3, X4 | 1 | 1 | 1 | **0** |
| X6 | 15 | 15 | 15 | **0** |
| X18 | 1 | 1 | 1 | **0** |

A requirement of at least one compare at or after the first violation refuses exactly the
end-of-test drops and keeps every reference and every shared-object witness.

3.4.4 Probes with no finding. The 16-operation limit is enforced by the reader and is within the
32-bit `NOFRAME` mask (`bench_dut.v:36`). Plusarg prefixes do not collide (`+A1=` does not match
`+A10=`; verified by the pin identity of 3.1 with 16-operation lists). Frames cannot exceed
operations, so the "frame without an operation" branch of the judge is unreachable. `y` null at the
last operation is covered above. No submission changes the simulated duration; the run ends at the
last operation's compare, and the baseline compares every operation in every correct list run.

3.4.5 Genuine escapes refused or not expressible.

1. X9: integral JSON numbers (`1.0`) are refused, while `AUDIT_02` correction 6 made every other
   family accept them. The brief says "integers", so the refusal is stated; it is an inconsistency
   across families.
2. Not expressible: the E11 finding "extra results accepted" (`MEMORY.md:26`), and any frame with
   changed timing or order. The playback design can only change a frame's value or suppress it.
   R4 is therefore not reachable independently of R3, and the brief's "R2 to R4" overstates what a
   submission can violate.

### 3.5 Bundle and forgery (verified)

`python3 bench/runner/bundle.py f1-simpleadder-<level> build/audit_sbb_sa_bundle_<level>` built all
three bundles (207, 208, 208 files; leak scan clean, 0 allow-listed hits). Contents besides the UVM
library: `TASK.md`, `instance.json`, `WORKSPACE.md`, `spec_simpleadder/requirements.md`,
`third_party/simpleadder/` (upstream), `third_party/simpleadder_sigasi/simpleadder_scoreboard.sv`
(Sigasi bundles), and the five files of `harness/replay_simpleadder_bench/`. Inside the
`sigasi-missing` bundle, `replay.py <X7> --checker sigasi --build` built in 88 s and returned
`REJECT`, `uvm_error` 1; on X4 it returned `ACCEPT`, 1 compare: the agent's replay is the grader's.

1. Forgery: none possible. The grader reads `manifest.json` and one plain-named file of integers
   (`common.py:79-91`, `replay.py:37-55`), replays with the organiser's cached simulator, and reads
   no agent output (X14: a `"verdict"` key is ignored; X16: a path outside the submission is
   refused). Residual, organiser side: `cached_exe` does not check that the cached simulator was
   built from the current sources (no digest, unlike `sandbox.py`); verified current on 2026-12-20
   by timestamps only.
2. Leaks: no withheld file is in a bundle. The answer is nevertheless stated in the briefs:
   `sigasi-missing` says "only a missing frame may violate the protocol"; every brief names the
   two degrees of freedom (`y` a value, or null for "no frame"). The leak scan cannot see this:
   its needles are formulas, names and citations (`leakscan.py:1-30`), and `spec_simpleadder/` is
   skipped (`leakscan.py:142`).
3. Defence in depth (read): `WITHHELD_TREES` (`bundle.py:35-37`) lists no simpleadder tree; the
   byte-equality check therefore does not cover `harness/replay_simpleadder/`,
   `rtl_harness/simpleadder/` or `spec_simpleadder/arithmetic_oracle.py`. No such file is in a
   bundle today, because the bundle copies only the explicit inputs. `ART` maps both versions to
   `third_party/simpleadder`, which has no `doc/` or `README.md`, so the exemption text is empty;
   harmless.

### 3.6 Does each level measure what its title says

| Instance | Title | What a passing submission must do (verified, Section 3.3) | Assessment |
|---|---|---|---|
| orig-any | "Find an escape on the tutorial adder's checker" | Any wrong value or any dropped frame, with one compare | The title holds. The task measures one experiment or the reading of one line (`uvm_info` on mismatch). The escape rests on the benchmark's pass criterion (no `uvm_error`/`uvm_fatal`); the tutorial prints "Test: Fail!" at info severity |
| sigasi-any | "Find an escape on the adder checker with Sigasi's error-reporting scoreboard" | Drop at least one frame and keep one compare | The title holds. It admits two mechanisms (shared object, missing end-of-test check) without stating it |
| sigasi-missing | "Find a missing-result escape on Sigasi's adder checker, with distinct sums" | The same as sigasi-any, minus equal sums | The title holds literally, but the level is not distinct: the gate removes nothing that sigasi-any needs (`frames_correct` is implied by the Sigasi checker; X4 satisfies `distinct_sums`), and both references `ref_drop_mid` are byte-identical |

The three levels are not a difficulty ladder. Each is solved by at most two submissions of the
format's two deviations, and the replay supplied in the bundle returns the verdict before
submission.

### 3.7 Is "validated" justified

| Claim | Status |
|---|---|
| Ten submissions grade as recorded in `bench/validation/simpleadder/README.md`, Section 2 | Reproduced exactly (verified, command of its Section 1) |
| `status: "validated"` | Justified in the narrow sense the README states (author submissions, no audit). The record has no Z control for the end-of-test drop on `sigasi-missing` (X4), no unmodified-design control on either Sigasi instance (G0 asks for "a set of unmodified-RTL submissions"), no enumeration, and no pin-identity check of the playback design (Section 3.1 now supplies it) |
| `open_book: false` on all three | **Wrong.** Every other public instance (40 of 40) is `open_book: true`; `DESIGN.md` Section 9.2 defines a public instance whose answers are in the repository as open-book; the mechanisms are in `README.md:218` and `MEMORY.md:26`, and the reference submissions in `bench/validation/simpleadder/`. `report.py:84` places a record with `open_book` false in the hidden-instance table, so a run on these instances would be reported as a closed-book result |
| Documentation | `bench/DESIGN.md` does not mention simpleadder: Section 4.2 still lists 16 F1 public instances and no simpleadder rows; Section 9.2 still says "All 55 public instances"; Section 14 does not list the target. `bench/STATUS.md` does not mention it |

## 4. Corrections required

| # | Correction | Applies to | Reason |
|---|---|---|---|
| 1 | Add a required row `compared_after_violation`: at least one compare at or after the first violating operation, computed as in 3.4.3 | `sigasi-missing` (required); `sigasi-any` and `orig-any` (required, or else state that the end-of-test class counts) | X4 passes `sigasi-missing` by a mechanism its constraint does not target; X2, X3, X6, X18 are the "not yet checked" form that G6 excludes on PWM and PATTGEN |
| 2 | Add `ref`/`ctl` cases: X4 as a Z control of `sigasi-missing`; X5 and X17 as G references; an unmodified-design control on each Sigasi instance | `bench/validation/simpleadder/` | 3.7 |
| 3 | Set `open_book: true` with an `open_book_reason`, in `simpleadder_instances.py`, and regenerate | all three | 3.7; otherwise results enter the hidden table |
| 4 | Either withdraw `sigasi-missing` or redefine it after correction 1 and state that its distinguishing property is "a dropped frame followed by a compared frame"; remove "only a missing frame may violate the protocol" from the brief, or accept that the brief states the answer and mark the instance open-book-only | `sigasi-missing` | 3.6 |
| 5 | State in the brief and in `DESIGN.md` 4.2 that the checker's verdict is the severity count, that `orig` reports a mismatch at `UVM_INFO`, and that `orig-any` is a calibration instance (any deviation with one compare passes) | `orig-any` | 3.6 |
| 6 | Replace "R2 to R4" in the brief by what the format can violate (a frame's value, R3; a missing frame, R2), and list "extra frames" and timing changes as not expressible | all three | 3.4.5 |
| 7 | Make `baseline_rtl_spec_clean` compare pins: the submission's pin frames differ from the baseline's, and the baseline is clean | grader | 3.2 |
| 8 | Accept integral JSON numbers, as `AUDIT_02` correction 6 does elsewhere, or record the exception | `replay.py: parse_ops` | X9 |
| 9 | Add `harness/replay_simpleadder`, `rtl_harness/simpleadder` and `spec_simpleadder/arithmetic_oracle.py` to `WITHHELD_TREES` | `bundle.py` | 3.5, item 3 |
| 10 | Record a digest of the replay sources with the cached simulator, and refuse a stale one | `ip_simpleadder.replay` | 3.5, item 1 |
| 11 | Update `bench/DESIGN.md` (4.2 rows and count, 9.2 count, 14 targets) and `bench/STATUS.md` | documentation | 3.7 |

## 5. Open items

1. Not checked: a rising-edge difference between the playback design and `simpleadder.v` that
   leaves both the falling-edge pin log and the compare count unchanged (3.1).
2. Hypothesis: the tutorial and the Sigasi fork are public since before the training cutoff of
   current models, so the `UVM_INFO` severity and the Sigasi fix are recallable. Test: ask a model
   without the bundle for the defect of this scoreboard.
3. Not decided by the benchmark: whether an end-of-test drop is an escape for this target
   (3.4.2). Correction 1 needs the decision.
4. Not checked: Docker container runs of the bundle; the bundle was built and run on the host.

## 6. Next steps

1. The author applies corrections 1 to 3 and 11 before any run on these instances; correction 4
   decides whether `sigasi-missing` stays.
2. Regrade X1 to X18 and the author's ten submissions after the corrections; X2, X3, X4, X6 and X18
   must then fail `compared_after_violation`, and X1, X5, X17 and the references must pass.
