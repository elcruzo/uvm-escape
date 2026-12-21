#!/bin/bash
# Build the UNMODIFIED uvm_tb_cross_bar testbench (rtl + agents + env + tests + tb top) under Verilator.
# Usage: build_orig.sh [srcdir]   -> build/obj_orig/Vcross_bar_tb
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)
S=${1:-$(ls -d $HERE/src/uvm_tb_cross_bar-*)}
U=${REPO:?set REPO to the repository root}/third_party/uvm/verilator-uvm/src
O=$HERE/build/obj_orig
FLAGS="--binary --timing -j 2 -Wno-fatal -Wno-lint -Wno-style -DUVM_NO_DPI --timescale 1ns/1ns"
df -h $HOME | tail -1
/opt/homebrew/bin/verilator $FLAGS -Mdir "$O" -I"$U" \
  -I"$S/agents/bus_uvc" -I"$S/agents/cross_bar_uvc" -I"$S/uvm_tb/env" -I"$S/uvm_tb/tests" -I"$S/uvm_tb/virtual_sequences" \
  "$U/uvm_pkg.sv" \
  "$S/rtl/bus_if_pkg.sv" "$S/rtl/bus_if.sv" "$S/rtl/bus2bus_mux.sv" "$S/rtl/cross_bar.sv" \
  "$S/agents/bus_uvc/bus_agent_pkg.sv" "$S/agents/cross_bar_uvc/cross_bar_agent_pkg.sv" \
  "$S/uvm_tb/virtual_sequences/cross_bar_vseqs_pkg.sv" "$S/uvm_tb/env/env_pkg.sv" "$S/uvm_tb/tests/test_pkg.sv" \
  "$S/uvm_tb/tb/cross_bar_tb.sv" --top cross_bar_tb
