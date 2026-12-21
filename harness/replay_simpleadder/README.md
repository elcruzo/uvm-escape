# E11 replay: simpleadder tutorial testbench

Date: 2026-12-20. Results document: `docs/RESULTS_E11.md`. Standing: unaudited.

## 1. Files

| File | Content |
|---|---|
| `fetch_src.sh` | Fetches the target (`sabhp143/uvm-testbench-tutorial-simple-adder@c2cc072`, SHA-256 checked) to `third_party/simpleadder/` and `verilator/uvm@656f20d` to `third_party/uvm/verilator-uvm/` if absent. |
| `build.sh` | Verilator build of the instrumented replay (`build/replay_simpleadder/obj_instr`); `build.sh orig` builds the original `simpleadder_tb_top.sv` unchanged (`obj_orig`). `JOBS=n` sets parallel compile jobs. |
| `instr_pkg.sv` | Factory overrides on the original classes: logging scoreboard, controls `sev_sb`, `fixed_sb`, `fixed_mon_after`, `fixed_mon_before`; sequences `exh_seq` (16 operand pairs, `+GAP`), `list_seq` (`+NOPS`, `+A<k>`, `+B<k>`); tests `instr_test` (`+SB=instr|sev|fixed|orig`, `+MON=orig|fixed`, `+SEQ=orig|exh|list`) and `sb_unit_test` (128 cases). |
| `tb_instr_top.sv` | The original top's interface, clock and `run_test`, the fault-injectable DUT (`rtl_harness/simpleadder/mutants/simpleadder_mut.v`, `+MUT=n`) and the pin-level oracle; prints one `RESULT` line. |
| `run_matrix.sh <out>` | 144 environment runs and the 2 unit runs; writes `<out>/matrix.tsv` and `<out>/logs/`. |
| `run_seeds.sh <out> [n]` | Seed sweep of the original random sequence; writes `<out>/seed_sweep.tsv`. |
| `replay_witness.py <out>` | Solves `build/formal_simpleadder/pairing/*.smt2` and replays every sat witness. |
| `cross_validate.py <out>` | Runs every witness under all six checker variants; compares with the model. |

Output directories are under `build/` (L13); `results/e11/` holds the stored run of 2026-12-20.

## 2. Verdict

A run passes when `UVM_ERROR + UVM_FATAL = 0`. `spec_violation` is the oracle's verdict over
the pins (missing, extra or wrong result frames).
