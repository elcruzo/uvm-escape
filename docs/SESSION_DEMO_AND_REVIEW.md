# Session report: simplify the entry point and prepare validation

Date: 2026-12-30. Author: Codex. Commit range: uncommitted.

## 1. Objective

Make the project approachable and reproducible, prepare a full bench experiment,
and provide a human review brief while preserving the research record.

## 2. Work performed

1. Moved the original README to `RESEARCH.md` and wrote a short entry point.
2. Added `scripts/demo.sh`, `scripts/demo_summary.py`, a Makefile target and
   `docs/DEMO.md`.
3. Prepared `experiments/full_bench/pwm-late-enable.patch` and
   `docs/FULL_BENCH.md` against the pinned OpenTitan template.
4. Added `docs/HUMAN_REVIEW.md` and updated `AGENTS.md` and `MEMORY.md` to
   reflect the documentation layout.

5. Added `scripts/analyze_uvm_log.py` and `docs/LOGS.md` for simulator logs.

## 3. Results

| # | Result | Label | Evidence |
|---|---|---|---|
| R1 | The demo produced the expected three verdicts on the local machine. | verified | `make demo`: baseline 16 comparisons and no violation; escape 16 mismatches and zero errors; severity control 16 errors. |
| R2 | A fresh source tree built and ran the demo. | verified | Exported HEAD with git archive, copied the changed Makefile and demo scripts, then ran `make demo`; Verilator build took 55 seconds on macOS arm64. |
| R3 | The proposed patch applies to the pinned template. | verified | `git apply --check` against the upstream template fetched at the pinned commit. |
| R4 | Stored E11 logs distinguish the escape from the severity control. | verified | Ran `python3 scripts/analyze_uvm_log.py` on the two stored mutant logs. The escape has 15 oracle mismatches and zero errors. The control has 15 errors. |
| R5 | The upgraded demo reconstructs all three runs from pins. | verified | `make demo` reports agreement on 16 operations per run. Saved E11 operation records also reproduce the 15 mismatches. |

## 4. Corrections to earlier claims

| # | Earlier claim (where it was made) | Correction | Evidence |
|---|---|---|---|
| C1 | The old entry README described the repository as private. | The linked repository was publicly readable during this session. Historical text remains in the research record. | Public clone succeeded. |

## 5. Open items

1. Not yet established: the directed sequence compiles or reproduces the finding
   in full dvsim. Required: run it with the licensed simulator and collect the
   evidence listed in `docs/FULL_BENCH.md`.
2. Not yet established: an engineer has reviewed the work. Required: obtain
   and record a human review using `docs/HUMAN_REVIEW.md`.
3. Not yet established: a fresh compilation on a second machine. Required:
   run `make demo` in a clean environment.

## 6. Next steps

1. Owner: arrange access to a supported OpenTitan simulator and run the
   directed sequence with a control; record the observed outcome.
2. Owner: ask a verification engineer to review the brief and record findings.
