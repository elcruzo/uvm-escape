#!/bin/bash
# Build the replay harness against the library sources (default: build/patched, whose src/ differs from the
# pinned archive only by the two LRM-equivalent associative-array loops in cl_syoscb_cfg.svh; see REPORT.md).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../.." && pwd)
U=${REPO:?set REPO to the repository root}/third_party/uvm/verilator-uvm/src
L=${LIB:-$ROOT/build/patched}
O=${OBJ:-$ROOT/build/obj_replay}
FLAGS="--binary --timing -j ${JOBS:-2} -Wno-fatal -Wno-lint -Wno-style -DUVM_NO_DPI --timescale 1ns/1ns ${DEFS--DSYOSIL_APPLY_TLM_GP_CMP_WORKAROUND=1}"
df -h "$HOME" | tail -1
/opt/homebrew/bin/verilator $FLAGS -Mdir "$O" -I"$U" -I"$L/src" -I"$L/lib" -I"$HERE" \
  "$U/uvm_pkg.sv" "$L/lib/pk_utils_uvm.sv" "$L/src/pk_syoscb.sv" "$HERE/replay_pkg.sv" "$HERE/replay_top.sv" --top top
