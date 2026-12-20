#!/bin/bash
# Build the E11 replay: the ORIGINAL simpleadder UVM classes (unmodified, from third_party/simpleadder)
# with instrumentation and controls layered on by factory override (instr_pkg.sv), the fault-injectable
# DUT copy and the pin-level specification oracle (tb_instr_top.sv).
#   build.sh            -> build/replay_simpleadder/obj_instr
#   build.sh orig       -> build/replay_simpleadder/obj_orig  (the original simpleadder_tb_top.sv, nothing added)
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../.." && pwd)
U=$ROOT/third_party/uvm/verilator-uvm/src; S=$ROOT/third_party/simpleadder
[ -f "$S/simpleadder_scoreboard.sv" ] || { echo "run harness/replay_simpleadder/fetch_src.sh first"; exit 2; }
O=$ROOT/build/replay_simpleadder; mkdir -p "$O"
FLAGS="--binary --timing -j ${JOBS:-4} -Wno-fatal -Wno-lint -Wno-style -DUVM_NO_DPI --timescale 1ns/1ns"
if [ "${1:-}" = orig ]; then
  verilator $FLAGS -Mdir "$O/obj_orig" -I"$U" -I"$S" "$U/uvm_pkg.sv" "$S/simpleadder_tb_top.sv" --top simpleadder_tb_top
else
  verilator $FLAGS -Mdir "$O/obj_instr" -I"$U" -I"$S" -I"$ROOT/rtl_harness/simpleadder/mutants" -I"$HERE" \
    "$U/uvm_pkg.sv" "$HERE/tb_instr_top.sv" --top simpleadder_tb_top
fi
