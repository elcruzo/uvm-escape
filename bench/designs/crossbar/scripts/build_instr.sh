#!/bin/bash
# Build the instrumented replay: ORIGINAL agents/env/tests/vseqs (src/, unmodified) + harness/instr_pkg.sv
# (factory overrides, report catcher) + harness/cross_bar_mut.sv (fault-injectable DUT copy, +MUT=0 == original)
# + harness/tb_instr_top.sv (original top + pin-level oracle).  -> build/obj_instr/Vcross_bar_tb
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)
S=$(ls -d $HERE/src/uvm_tb_cross_bar-*)
H=$HERE/harness
U=${REPO:?set REPO to the repository root}/third_party/uvm/verilator-uvm/src
# build_instr.sh        -> fault-injectable DUT copy (harness/cross_bar_mut.sv), build/obj_instr
# build_instr.sh orig   -> the ORIGINAL rtl/cross_bar.sv (no +MUT), build/obj_instr_origrtl
if [ "${1:-}" = orig ]; then O=$HERE/build/obj_instr_origrtl; DUTSRC="$S/rtl/cross_bar.sv"; else O=$HERE/build/obj_instr; DUTSRC="$H/cross_bar_mut.sv"; fi
FLAGS="--binary --timing -j 2 -Wno-fatal -Wno-lint -Wno-style -DUVM_NO_DPI --timescale 1ns/1ns"
df -h $HOME | tail -1
/opt/homebrew/bin/verilator $FLAGS -Mdir "$O" -I"$U" \
  -I"$S/agents/bus_uvc" -I"$S/agents/cross_bar_uvc" -I"$S/uvm_tb/env" -I"$S/uvm_tb/tests" -I"$S/uvm_tb/virtual_sequences" \
  "$U/uvm_pkg.sv" \
  "$S/rtl/bus_if_pkg.sv" "$S/rtl/bus_if.sv" "$S/rtl/bus2bus_mux.sv" "$DUTSRC" \
  "$S/agents/bus_uvc/bus_agent_pkg.sv" "$S/agents/cross_bar_uvc/cross_bar_agent_pkg.sv" \
  "$S/uvm_tb/virtual_sequences/cross_bar_vseqs_pkg.sv" "$S/uvm_tb/env/env_pkg.sv" "$S/uvm_tb/tests/test_pkg.sv" \
  "$H/instr_pkg.sv" "$H/tb_instr_top.sv" --top cross_bar_tb
