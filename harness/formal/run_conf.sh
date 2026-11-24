#!/usr/bin/env bash
# run_conf.sh <name> <depth> <model-dir> <defines...>
#   <model-dir> holds pwm_spec_oracle.sv, pwm_checker_eg.sv, pwm_checker_master.sv (a frozen snapshot).
#   Environment: SOLVER (default z3); PARAMS, e.g. "SETTLE=60 MIN_ITEMS=6 MAX_DC_RESN=2"
#   (each becomes the Verilog define P_<NAME>, read by conf_top.sv).
#   e.g. PARAMS="SETTLE=60" run_conf.sh eg_plain 110 build/proto CHECKER_EG PLAIN_ONLY HONEST_START
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
name=$1; depth=$2; mdir=$(cd "$3" && pwd); shift 3
defs=""; for d in "$@"; do defs="$defs -D$d"; done
for p in ${PARAMS:-}; do defs="$defs -DP_$p"; done
mkdir -p "$ROOT/build/formal"
cat > "$ROOT/build/formal/$name.sby" <<SBY
[options]
mode cover
depth $depth
[engines]
smtbmc ${SOLVER:-z3}
[script]
read_verilog -sv -formal $defs $mdir/pwm_spec_oracle.sv
read_verilog -sv -formal $defs $mdir/pwm_checker_eg.sv
read_verilog -sv -formal $defs $mdir/pwm_checker_master.sv
read_verilog -sv -formal $defs $ROOT/harness/formal/conf_top.sv
prep -top conf_top
SBY
cd "$ROOT/build/formal" && sby -f "$name.sby" 2>&1 \
  | grep -E 'summary:.*(reached|unreached|Elapsed clock)|ERROR|DONE' \
  | sed -E 's/^SBY [0-9:]+ //; s#at /.*conf_top.sv:[0-9.-]+##' || true
