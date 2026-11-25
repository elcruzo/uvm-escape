# E09 revision 4: pre-registration of the ablations, the earlgrey re-run, the oracle's share and the baseline check

Date: 2026-11-24. Author: agent (experiment E09). Written before any run it registers. Its
SHA-256 is in `results/e09/PREREG_ABLATIONS.sha256` and in every stage record
(`results/e09/ablation_stages/*.json`, field `prereg_sha256`).

Standing of this registration (`AGENTS.md`, L17). **This file is uncommitted at run time**: a
subagent does not commit, and the runs start in the same session. Its precedence does not rest
on its file time. It rests on two committed documents that specify these runs before they were
made: `docs/AUDIT_E09.md` (commit `12884e9`; Section 12, items 7 and 11: the stages with `LAT0`,
`LEN` <= 2 and the wider schedule with the explicit order constraint) and `docs/AUDIT_E09_02.md`
(commit `67215d5`; Section 10, items 3, 6, 7; Section 12, item 1: the earlgrey main stage not
re-run to completion; the oracle's share; the baseline at the witness's enable line). The bounds
below are those of the first audit's ablations (its Section 4.3) applied to the registered grid
machine. `results/e09/PREREG_GRID.md` is not altered.

## 1. What is known before the run

1. The 24 SOUND node cells per version of `docs/RESULTS_E09.md`, revision 3, at `LEN` <= 1, the
   narrow schedule and the real oracle with `LAT_OPEN` = 1.
2. For master with both inactive-level fields 0 (nodes `N000`, `N100`) the first audit ran the
   three ablations on its own copy for the three `PD` cells: all unreached. Not known: the other
   four nodes, the cells `PQ_DATA` and `P_DATA`, and earlgrey.
3. The second audit re-ran the master main stage (26 of 26 unreached) and did not complete the
   earlgrey main stage.
4. The second audit found the baseline trimmed to the witness's enable line oracle-clean in 32
   of 32 sampled escape witnesses.

## 2. Cells

The 24 SOUND node cells of each version (`results/e09/grid.json`, verdict `SOUND`): `PD_DATA`,
`PD_LEN_lt`, `PD_REPS_lt` in the nodes `N000`, `N001`, `N100`, `N101`, `N110`, `N111`; `PQ_DATA`
in `N000`, `N001`, `N110`, `N111`; `P_DATA` in `N110`, `N111`. Versions: master, earlgrey. The
five cells that are SOUND by the grid's rule and are not soundness statements (`N010` `REPS_gt`;
earlgrey `N101` `PD_LEN`, `PD_LEN_gt`, `PD_REPS`) are not part of this registration; their covers
are listed in the stage tables for information and carry no verdict.

## 3. Machine and common settings

| Item | Value |
|---|---|
| Machine | `harness/formal_matrix/pg_grid.sv`, unchanged (SHA-256 `1e1067ee849778114c2a3c6711bb026753d983510a17ce2d9c238596e78b8cb5`); it contains the explicit order constraint "the done read follows the enable write" and the coincidence assumption on the sequence-side events |
| `msel` | 3..5 (`DATA`, `LEN`, `REPS`: the parameters of the 24 cells) |
| Assumptions | As the grid main stages: coincidence assumption on, `NORACE` on, `cfg_oob` of the port low |
| Oracles | Real: `LAT_OPEN` = 1 except in the `LAT0` stages. Twin: `LAT_OPEN` = 0, `SETTLE` = 0 |
| Solver | yices in `tapeout-toolchain:20261123`; one container at a time |
| Time | Limit per main stage 840 s, per control stage 300 s; total solver wall time of this registration at most 7200 s. A stage that ends by its limit, or is not started for lack of budget, decides nothing: its cells are NOT DECIDED, with the last step whose check started |
| Names | Jobs `ab4_<v>_<stage>` under `build/formal_matrix/`; records `results/e09/ablation_stages/`; witnesses `results/e09/ablation_witnesses/`; tables `results/e09/tables_ablations.md`, `ablations.json`. No stored file is overwritten |

## 4. Stages, in the order of execution

Depth is derived as in the grid: `DMAX = en_at_max + 3 + T_max - 1 + 2`,
`depth = DMAX + (sum of the largest lags) + 3`.

| # | Stage | Versions | Change against the grid main stage | `DMAX` | Depth |
|---|---|---|---|---|---|
| 1 | `rerun` | earlgrey | none (re-run of the registered grid bounds, `msel` 3..5) | 22 | 36 |
| 2 | `lat0` | master, earlgrey | real oracle with `LAT_OPEN` = 0 (define `LAT0`) | 22 | 36 |
| 3 | `len2` | master, earlgrey | `LEN` <= 2 (`T_max` = 24) | 30 | 44 |
| 4 | `wide` | master, earlgrey | `en_at` 1..4, `done_lag` 2..6, `dis_gap` 3..6, `cd0_lag` 1..4, `eot_lag` 1..3 (lag sum 19) | 24 | 46 |

Each of the stages 2 to 4 is followed, per version, by its planted-defect control: the same
defines and bounds with the port copy from which both the per-bit comparison and the
end-of-test report of the expectation queue are removed (`make_controls.py`, defect `both`), at
depth 26. A cover reached within depth 26 is reached within the stage's depth; the control
decides only "reached". The per-defect attribution of the grid (bit comparison for the `DATA`
cells, end-of-test report for the shorter-pattern cells) is not repeated. Stage 1 uses the
completed control stages of the grid (`g_e_nocmp`, `g_e_noeot`), which have its bounds.

Order of execution: 1; then for each of `lat0`, `len2`, `wide`: master main, master control,
earlgrey main, earlgrey control.

## 5. Decision rule, per cell and stage

| Outcome | Condition |
|---|---|
| HOLDS | The main stage ended DONE with no undriven or implicitly declared wire; `e_C` unreached; `v_C` reached and its witness REJECTED by the real classes (replay) and judged a violation by the Python oracle with the stage's `LAT_OPEN` and clean for the Python twin at the level of the cell; `e_C` reached in the control; `c_long` unreached; `c_max_<node>` reached |
| CHANGED | `e_C` reached in the main stage and its witness confirmed: Python port accepts; Python oracle (the stage's `LAT_OPEN`) reports a violation before the end-of-test line; Python twin clean at the level of the cell; baseline RTL clean, also when trimmed to the witness's enable line; real classes ACCEPT with the sequence order check passed; not race-dependent. The cell is then ESCAPE in the ablated space and its witness is reported |
| EMPTY IN THE ABLATED SPACE | Main stage DONE; `e_C` and `v_C` unreached |
| NOT DECIDED | Anything else: TIMEOUT, no budget, a missing or failed control, an unconfirmed witness. Reported with the reason and the last step started |

A HOLDS outcome extends the bounded statement of the cell to the ablated space, for the port. It
is unaudited. It does not change the ceiling of `docs/AUDIT_E09_02.md`, Section 11.

For the `lat0` stages a witness is judged with the Python oracle at `LAT_OPEN` = 0, which is the
real oracle of the stage; rule L8 (`AGENTS.md`) speaks of the default reading, so a CHANGED
outcome of a `lat0` stage whose witness is no violation under `LAT_OPEN` = 1 is reported as
"violation under the bounded-latency reading only".

## 6. Oracle's share (no solver, no new machine)

For each version, each of the six SOUND nodes, each `PD` cell (`PD_DATA`, `PD_LEN_lt`,
`PD_REPS_lt`), each in-bounds programmed configuration (`PREDIV`, `LEN`, `REPS` <= 1; the
transmitted data bits; the node's three fields) and each twin of the cell (another transmitted
data word; `LEN` 0 for 1; `REPS` 0 for 1), and the enable on line 1 and on line 2: the default
waveform of the twin is taken from the unmodified RTL of the version simulated in the twin
configuration (`rtl_harness/pattgen/run_rtl.py`, clear lag 3, disable lag 5), trimmed so that the
enable lies on the chosen line. Share of the cell = number of these waveforms on which the Python
oracle with the programmed configuration reports a violation (`LAT_OPEN` = 1) / number of
waveforms. The count under `LAT_OPEN` = 0 is reported beside it. Waveforms whose RTL trace is not
clean for the Python twin (`LAT_OPEN` = 0) are counted separately and excluded from both numbers.
The cells `PQ_DATA` and `P_DATA` quantify over admitted readings and have no finite list: their
share is not computed. No replay is run for the share; the audit's replays stand.
Output: `results/e09/oracle_share.json`.

## 7. Validator baseline at the enable line (no solver)

`harness/formal_matrix/validate_mx.py` gains a second baseline check: the unmodified RTL of the
version in the witness's configuration, simulated as before and trimmed so that its enable lies
on the witness's enable line, is judged by the Python oracle (`LAT_OPEN` = 1 and 0); an escape
witness is confirmed only if this trace is clean as well. The check is applied (i) to every
escape witness of the stages of Section 4 and (ii), without replay, to the 441 escape witnesses
stored for the grid main stages (`results/e09/grid_stages/g_m_main.json`, `g_e_main.json`,
kind `CONFIRMED ESCAPE`). Reported: clean / not clean per version. An escape witness of the grid
whose trimmed baseline is not clean is reported by name; its node cell is then NOT DECIDED unless
another confirmed witness of the cell exists. Output: `results/e09/baseline_enable_line.json`.

## 8. Not covered

`LEN` > 2; `PREDIV` > 1; `REPS` > 1; the ablations without `NORACE` or without the coincidence
assumption; combinations of two ablations; tier A; PWM; any re-run of the master main stage or of
the grid's control and ablation stages; a per-defect control in the ablated spaces.
