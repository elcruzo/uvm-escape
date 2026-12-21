# E11 replay: simpleadder tutorial testbench

Date: 2026-12-20. Results document: `docs/RESULTS_E11.md` (revision 2). Standing: audited in
`docs/AUDIT_E11.md` (2026-12-20) together with revision 1 of the results document; this edition
applies correction K14 of that audit (Section 3) and is not re-audited. Correction of 2026-12-20:
the first edition stated "Standing: unaudited".

## 1. Files

| File | Content |
|---|---|
| `fetch_src.sh` | Fetches the target (`sabhp143/uvm-testbench-tutorial-simple-adder@c2cc072`, SHA-256 checked) to `third_party/simpleadder/` and `verilator/uvm@656f20d` to `third_party/uvm/verilator-uvm/` if absent. |
| `build.sh` | Verilator build of the instrumented replay (`build/replay_simpleadder/obj_instr`); `build.sh orig` builds the original `simpleadder_tb_top.sv` unchanged (`obj_orig`). `JOBS=n` sets parallel compile jobs. |
| `instr_pkg.sv` | Factory overrides on the original classes: logging scoreboard, controls `sev_sb`, `fixed_sb`, `fixed_mon_after`, `fixed_mon_before`; sequences `exh_seq` (16 operand pairs, `+GAP`), `list_seq` (`+NOPS`, `+A<k>`, `+B<k>`); tests `instr_test` (`+SB=instr|sev|fixed|orig`, `+MON=orig|fixed`, `+SEQ=orig|exh|list`) and `sb_unit_test` (128 cases). |
| `tb_instr_top.sv` | The original top's interface, clock and `run_test`, the fault-injectable DUT (`rtl_harness/simpleadder/mutants/simpleadder_mut.v`, `+MUT=n`) and the pin-level oracle; prints one `RESULT` line. |
| `run_matrix.sh <out>` | 144 environment runs and the 2 unit runs; writes `<out>/matrix.tsv` and `<out>/logs/`. |
| `run_seeds.sh <out> [n]` | Seed sweep of the original random sequence; writes `<out>/seed_sweep.tsv`. |
| `replay_witness.py <out>` | Solves `build/formal_simpleadder/pairing/*.smt2` and replays every sat witness. The models must exist first: `mkdir -p build/formal_simpleadder` and `gen_pairing.py 4` run in that directory (Section 3). |
| `cross_validate.py <out>` | Runs every witness under all six checker variants; compares with the model. |

Output directories are under `build/` (L13); `results/e11/` holds the stored run of 2026-12-20.

## 2. Verdict

A run passes when `UVM_ERROR + UVM_FATAL = 0`. `spec_violation` is the oracle's verdict over
the pins (missing, extra or wrong result frames).

## 3. Commands

Run from the repository root, in this order. The full list, with the stored outputs each command
reproduces, is `docs/RESULTS_E11.md`, Section 3.8.

```
bash harness/replay_simpleadder/fetch_src.sh
bash harness/replay_simpleadder/build.sh && bash harness/replay_simpleadder/build.sh orig
bash harness/replay_simpleadder/run_matrix.sh build/e11_run
bash harness/replay_simpleadder/run_seeds.sh build/e11_run 200
mkdir -p build/formal_simpleadder
(cd build/formal_simpleadder && python3 ../../harness/formal_simpleadder/gen_pairing.py 4)
(cd build/formal_simpleadder && for f in pairing/*.smt2; do printf '%-46s%s\n' "$(basename "$f" .smt2)" "$(z3 "$f" | head -1)"; done) > build/e11_run/pairing_results.txt
z3 harness/formal_simpleadder/severity.smt2 > build/e11_run/severity_z3.txt
python3 harness/replay_simpleadder/replay_witness.py build/e11_run
python3 harness/replay_simpleadder/cross_validate.py build/e11_run
python3 spec_simpleadder/arithmetic_oracle.py build/e11_run/logs/unit_sb-orig.log
iverilog -g2012 -o build/e11_run/fourstate.vvp rtl_harness/simpleadder/fourstate/fourstate.sv && vvp build/e11_run/fourstate.vvp
iverilog -g2012 -I third_party/simpleadder -o build/e11_run/dut_x.vvp rtl_harness/simpleadder/fourstate/dut_x.sv && vvp build/e11_run/dut_x.vvp
```

Build times on 2026-12-20: 34 s (`build.sh`) and 43 s (`build.sh orig`) wall
(`docs/AUDIT_E11.md`, Section 2, item 3).

Correction of 2026-12-20 (`docs/AUDIT_E11.md`, K14): the first edition of this file listed no
command sequence; the sequence of revision 1 of the results document lacked
`mkdir -p build/formal_simpleadder` (without it the `cd` fails in a fresh checkout), the commands
that write `pairing_results.txt` and `severity_z3.txt`, and the two Icarus benches.
`cross_validate.py` is the weak fidelity check described in `docs/RESULTS_E11.md`,
Section 3.7, item 2.1.
