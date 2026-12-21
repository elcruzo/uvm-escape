#!/bin/bash
# Seed sweep: original random 15-item sequence, original monitors and scoreboard (instrumented).
# Usage: run_seeds.sh <out-dir> [n-seeds]
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../.." && pwd)
B=$ROOT/build/replay_simpleadder/obj_instr/Vsimpleadder_tb_top; OUT=${1:?out-dir}; N=${2:-200}; mkdir -p "$OUT"
{ printf "seed\tmut\tsb_fail\tdistinct_operand_pairs\n"
for mut in 0 5; do for s in $(seq 1 "$N"); do
  o=$("$B" +verilator+seed+$s +UVM_TESTNAME=instr_test +SB=instr +MUT=$mut +UVM_NO_RELNOTES 2>&1)
  p=$(echo "$o" | grep ORACLE_OP | sed -E 's/.*a=([0-9]) b=([0-9]).*/\1\2/' | sort -u | wc -l | tr -d ' ')
  e=$(echo "$o" | grep '^RESULT' | sed -E 's/.*sb_fail=([0-9]+).*/\1/')
  printf "%s\t%s\t%s\t%s\n" $s $mut $e $p
done; done; } > "$OUT/seed_sweep.tsv"
