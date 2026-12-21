#!/bin/bash
# usage: run_oracle.sh <oracle_name: arbiter|lfsr|axis> <rtl_file> <run_name>  -> logs/oracle_<run_name>.log
ROOT=${WORK:?set WORK to the assessment work directory}; O=$1; RTL=$2; N=$3; B=$ROOT/runs/oracle_$N; mkdir -p $B
/opt/homebrew/bin/iverilog -g2012 -o $B/sim $ROOT/scripts/oracles/${O}_oracle.sv "$RTL" > $ROOT/logs/oracle_$N.log 2>&1 && /opt/homebrew/bin/vvp -n $B/sim >> $ROOT/logs/oracle_$N.log 2>&1
echo "$N: $(grep -h 'ORACLE' $ROOT/logs/oracle_$N.log | tr '\n' ' ')"
