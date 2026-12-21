#!/bin/bash
# Build the library's own example testbench (tb/top.sv + tb/pk_tb.sv) under Verilator, unmodified sources.
# Usage: build_tb.sh [srcdir] [objdir]
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/.." && pwd)
U=${REPO:?set REPO to the repository root}/third_party/uvm/verilator-uvm/src
S=${1:-$ROOT/src/uvm_syoscb-c84b69f4317f68f13344de8c34a5e269ffb8ff8a}
O=${2:-$ROOT/build/obj_tb}
FLAGS="--binary --timing -j ${JOBS:-2} -Wno-fatal -Wno-lint -Wno-style -DUVM_NO_DPI --timescale 1ns/1ns ${DEFS--DSYOSIL_APPLY_TLM_GP_CMP_WORKAROUND=1}"
INC="-I$U -I$S/lib -I$S/src -I$S/tb -I$S/tb/test/scb -I$S/tb/test/scbs"
for d in $S/tb/test/scb/*/; do INC="$INC -I$d"; done
df -h "$HOME" | tail -1
/opt/homebrew/bin/verilator $FLAGS ${EXTRA:-} -Mdir "$O" $INC \
  "$U/uvm_pkg.sv" "$S/lib/pk_utils_uvm.sv" "$S/src/pk_syoscb.sv" "$S/tb/pk_tb.sv" "$S/tb/top.sv" --top top
