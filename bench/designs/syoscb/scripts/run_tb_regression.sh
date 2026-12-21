#!/bin/bash
# Run the library's own regression list (Makefile UVM_TESTS + cl_scb_test_rnd) on the Verilator build.
# Pass rule copied from the library's regression.sh: UVM_ERROR count == 0 and UVM_FATAL count == 0.
# Usage: run_tb_regression.sh <Vtop> <outdir>
HERE=$(cd "$(dirname "$0")" && pwd)
BIN=$1; OUT=$2; mkdir -p "$OUT/logs"; cd "$OUT"
printf "test\tverdict\tuvm_error\tuvm_fatal\texit\tseconds\n" > summary.tsv
OPTS="+uvm_set_config_int=uvm_test_top,events,10 +uvm_set_config_int=uvm_test_top,size,0 +uvm_set_config_int=uvm_test_top,sc,0 +UVM_VERBOSITY=UVM_MEDIUM"
while read t; do
  log=logs/$t.log; s=$(date +%s)
  if grep -q "^cl_scbs_" <<<"$t"; then printf "%s\tNOT_BUILT\t-\t-\t-\t0\n" "$t" >> summary.tsv; continue; fi
  timeout ${TMO:-600} "$BIN" +UVM_TESTNAME=$t +verilator+seed+1 $OPTS > $log 2>&1; rc=$?
  e=$(grep -E "^UVM_ERROR *: *[0-9]+" $log | grep -oE "[0-9]+$" | tail -1); f=$(grep -E "^UVM_FATAL *: *[0-9]+" $log | grep -oE "[0-9]+$" | tail -1)
  if [ -z "$e" ]; then v=NO_SUMMARY; elif [ "$e" = 0 ] && [ "$f" = 0 ]; then v=PASS; else v=FAIL; fi
  [ $rc = 124 ] && v=TIMEOUT
  printf "%s\t%s\t%s\t%s\t%s\t%s\n" "$t" "$v" "${e:--}" "${f:--}" "$rc" $(( $(date +%s)-s )) >> summary.tsv
done < "$HERE/tests_regression.txt"
cut -f2 summary.tsv | sort | uniq -c
