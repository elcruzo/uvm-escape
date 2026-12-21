#!/bin/bash
# Build the ScoreboardBench replay of the simpleadder checker.
#   build.sh orig     the tutorial's classes (third_party/simpleadder, commit c2cc072)
#   build.sh sigasi   the same classes with the Sigasi fork's scoreboard (third_party/simpleadder_sigasi, b198979)
# Output: build/replay_simpleadder_bench/<checker>/Vsimpleadder_tb_top
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../.." && pwd)
V=${1:?orig or sigasi}; U=$ROOT/third_party/uvm/verilator-uvm/src; S=$ROOT/third_party/simpleadder
O=$ROOT/build/replay_simpleadder_bench/$V; mkdir -p "$O"
[ -f "$S/simpleadder_scoreboard.sv" ] || { echo "run harness/replay_simpleadder/fetch_src.sh first"; exit 2; }
STAGE=$O/src; rm -rf "$STAGE"; mkdir -p "$STAGE"; cp "$S"/*.sv "$S"/*.v "$STAGE"/
case $V in
  orig) ;;
  sigasi) G=$ROOT/third_party/simpleadder_sigasi
          [ -f "$G/simpleadder_scoreboard.sv" ] || { echo "run $HERE/fetch_sigasi.sh first"; exit 2; }
          cp "$G/simpleadder_scoreboard.sv" "$STAGE"/ ;;
  *) echo "unknown checker $V"; exit 2 ;;
esac
verilator --binary --timing -j ${JOBS:-4} -Wno-fatal -Wno-lint -Wno-style -DUVM_NO_DPI --timescale 1ns/1ns \
  -Mdir "$O/obj" -I"$U" -I"$HERE" -I"$STAGE" "$U/uvm_pkg.sv" "$HERE/bench_top.sv" --top simpleadder_tb_top >"$O/build.log" 2>&1 \
  || { tail -20 "$O/build.log"; exit 1; }
mv "$O/obj/Vsimpleadder_tb_top" "$O/"; rm -rf "$O/obj"
echo "$O/Vsimpleadder_tb_top"
