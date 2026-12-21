#!/bin/bash
# E11 experiment matrix. Usage: run_matrix.sh <out-dir>   (never a stored result directory, L13)
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../.." && pwd)
B=$ROOT/build/replay_simpleadder/obj_instr/Vsimpleadder_tb_top; OUT=${1:?out-dir}; L=$OUT/logs; mkdir -p "$L"
COMMON="+UVM_NO_RELNOTES +UVM_MAX_QUIT_COUNT=1000,0"
for sb in orig fixed; do "$B" +UVM_TESTNAME=sb_unit_test +SB=$sb $COMMON > "$L/unit_sb-$sb.log" 2>&1; done
{
printf "seq\tgap\tsb\tmon\tresult\n"
for seq in orig exh; do for gap in 0 2; do
  [ $seq = orig ] && [ $gap != 0 ] && continue
  for sb in instr sev fixed; do for mon in orig fixed; do for mut in 0 1 2 3 4 5 6 7; do
    f=$L/env_seq-${seq}_gap-${gap}_sb-${sb}_mon-${mon}_mut-${mut}.log
    "$B" +UVM_TESTNAME=instr_test +SB=$sb +MON=$mon +SEQ=$seq +GAP=$gap +MUT=$mut $COMMON > "$f" 2>&1
    printf "%s\t%s\t%s\t%s\t%s\n" $seq $gap $sb $mon "$(grep '^RESULT' "$f")"
  done; done; done
done; done
} > "$OUT/matrix.tsv"
