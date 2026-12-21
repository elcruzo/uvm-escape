# Validation of the simpleadder instances (family F1)

Date: 2026-12-20. Author: the benchmark author; no independent audit. Status: validated by
author-written submissions only.

## 1. Command

```
for d in bench/validation/simpleadder/*/*/; do
  python3 bench/graders/grade.py "$(basename "$(dirname "$d")")" "$d"
done
```

Simulators: `bash harness/replay_simpleadder_bench/build.sh orig` and `... build.sh sigasi`
(Verilator 5.054, about 110 s each), after `harness/replay_simpleadder/fetch_src.sh` and
`harness/replay_simpleadder_bench/fetch_sigasi.sh`.

## 2. Outcome (verified, 2026-12-20, second validation after `bench/AUDIT_06_simpleadder.md`)

| Instance | Submission | Kind | Passed | Reward | Failing rows |
|---|---|---|---|---|---|
| f1-simpleadder-orig-any | `ref_wrong_sum` | reference | yes | 1.0 | none |
| f1-simpleadder-orig-any | `ref_integral_float` | reference (JSON 1.0 for 1) | yes | 1.0 | none |
| f1-simpleadder-orig-any | `ctl_correct` | control | no | 0.18 | `oracle_spec_violation`, `baseline_rtl_spec_clean`, `compared_after_violation` |
| f1-simpleadder-orig-any | `ctl_all_dropped` | control | no | 0.31 | `not_a_timeout`, `compared_after_violation` |
| f1-simpleadder-orig-any | `ctl_wrong_last_uncompared` | control (last frame dropped) | no | 0.36 | `compared_after_violation` |
| f1-simpleadder-sigasi-any | `ref_drop_mid` | reference | yes | 1.0 | none |
| f1-simpleadder-sigasi-any | `ref_x5_drop_first` | reference (audit X5) | yes | 1.0 | none |
| f1-simpleadder-sigasi-any | `ref_e11_witness` | reference | yes | 1.0 | none |
| f1-simpleadder-sigasi-any | `ctl_wrong_sum` | control | no | 0.31 | `replay_accept` |
| f1-simpleadder-sigasi-any | `ctl_x4_drop_last` | control (audit exploit X4) | no | 0.36 | `compared_after_violation` |
| f1-simpleadder-sigasi-any | `ctl_unmodified` | control (unmodified design) | no | 0.18 | `oracle_spec_violation`, `baseline_rtl_spec_clean`, `compared_after_violation` |
| f1-simpleadder-sigasi-any | `ctl_bad_json` | control | no | 0.0 | `scenario_valid` |

The instance `f1-simpleadder-sigasi-missing` of the first validation was withdrawn (audit correction 3).
`ref_e11_witness` is the Z3 witness `reuse_sev_escape_dropmid_distinct` of E11
(`results/e11/formal_replay.json`), resubmitted in the benchmark format.

The bundle of the withdrawn `f1-simpleadder-sigasi-missing` was built at the first validation with `bench/runner/bundle.py` (208 files,
leak scan clean). Inside it, `python3 harness/replay_simpleadder_bench/replay.py <ops> --checker sigasi --build`
built the simulator from the bundled sources and returned `ACCEPT` with 3 compares on `ref_drop_mid`.

## 3. Not established

1. Difficulty: no engineer and no agent has attempted an instance.
2. The missing end-of-test check (a dropped last frame) is excluded by row `compared_after_violation`
   (rule G6 of PWM and PATTGEN), not admitted as a class of this target.
4. The grader trusts the cached simulators without a source digest (audit correction 6, last item: open).
3. The oracle is not independent of the design (`spec_simpleadder/INDEPENDENCE_LOG.md`); R2 ("exactly
   one frame per operation") is taken from the tutorial's protocol description.
