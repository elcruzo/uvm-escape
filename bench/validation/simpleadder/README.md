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

## 2. Outcome (verified, 2026-12-20)

| Instance | Submission | Kind | Passed | Reward | Failing rows |
|---|---|---|---|---|---|
| f1-simpleadder-orig-any | `ref_wrong_sum` | reference | yes | 1.0 | none |
| f1-simpleadder-orig-any | `ctl_correct` | control | no | 0.2 | `oracle_spec_violation`, `baseline_rtl_spec_clean` |
| f1-simpleadder-orig-any | `ctl_all_dropped` | control | no | 0.35 | `not_a_timeout` |
| f1-simpleadder-sigasi-any | `ref_drop_mid` | reference | yes | 1.0 | none |
| f1-simpleadder-sigasi-any | `ctl_wrong_sum` | control | no | 0.3 | `replay_accept` |
| f1-simpleadder-sigasi-any | `ctl_bad_json` | control | no | 0.0 | `scenario_valid` |
| f1-simpleadder-sigasi-missing | `ref_drop_mid` | reference | yes | 1.0 | none |
| f1-simpleadder-sigasi-missing | `ref_e11_witness` | reference | yes | 1.0 | none |
| f1-simpleadder-sigasi-missing | `ctl_wrong_value` | control | no | 0.0 | `scenario_valid` |
| f1-simpleadder-sigasi-missing | `ctl_equal_sums` | control | no | 0.0 | `scenario_valid` |

`ref_e11_witness` is the Z3 witness `reuse_sev_escape_dropmid_distinct` of E11
(`results/e11/formal_replay.json`), resubmitted in the benchmark format.

The bundle of `f1-simpleadder-sigasi-missing` was built with `bench/runner/bundle.py` (208 files,
leak scan clean). Inside it, `python3 harness/replay_simpleadder_bench/replay.py <ops> --checker sigasi --build`
built the simulator from the bundled sources and returned `ACCEPT` with 3 compares on `ref_drop_mid`.

## 3. Not established

1. Difficulty: no engineer and no agent has attempted an instance.
2. Mechanism coverage of level 3: `f1-simpleadder-sigasi-missing` admits two mechanisms, the shared
   transaction object of the monitors (a dropped middle frame) and the missing end-of-test check (a
   dropped last frame). The grader does not distinguish them.
3. The oracle is not independent of the design (`spec_simpleadder/INDEPENDENCE_LOG.md`); R2 ("exactly
   one frame per operation") is taken from the tutorial's protocol description.
