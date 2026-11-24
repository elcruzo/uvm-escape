#!/usr/bin/env bash
# run_conf.sh <name> <depth> <model-dir> <defines...>
#   <model-dir> holds pwm_spec_oracle.sv, pwm_checker_eg.sv, pwm_checker_master.sv (a frozen snapshot);
#   pass "live" to use spec/ and checker_models/ of the working tree.
#   Environment: DOCKER=1 runs sby inside the pinned image (docker/README.md; the host build/ tree is
#   mounted, the flattened RTL is generated on the host because the image has no sv2v); SOLVER names
#   any smtbmc solver (z3 on the host; yices, bitwuzla, boolector, z3 in the image);
#   TOP (conf_top = scenario v1 with the frozen v1 models; conf_top2 = scenario v2,
#   default; conf_rtl = scenario v2 with the real master RTL driving the pin); SOLVER (default z3); PARAMS, e.g. "SETTLE=60 MIN_ITEMS=6 MAX_DC_RESN=2"
#   (each becomes the Verilog define P_<NAME>, read by conf_top.sv).
#   e.g. PARAMS="SETTLE=60" run_conf.sh eg_plain 110 build/proto CHECKER_EG PLAIN_ONLY HONEST_START
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
name=$1; depth=$2
if [ "$3" = live ]; then odir="$ROOT/spec"; cdir="$ROOT/checker_models"; else odir=$(cd "$3" && pwd); cdir=$odir; fi
shift 3
defs=""; for d in "$@"; do defs="$defs -D$d"; done
for p in ${PARAMS:-}; do defs="$defs -DP_$p"; done
mkdir -p "$ROOT/build/formal"
rtl=""
if [ "${TOP:-conf_top2}" = conf_rtl ]; then
  # Yosys' built-in SystemVerilog front end does not accept the packed-struct register interface
  # of pwm_core, so the unmodified RTL is translated to plain Verilog with sv2v. The translation
  # is validated by rtl_harness/check_sv2v.py (trace equality against the Verilator simulation of
  # the original sources). start_cntr is the hierarchical reference u_core.clr_phase_cntr in
  # simulation; Yosys does not resolve hierarchical references, so for formal use it is the
  # equivalent expression at the wrapper boundary (also covered by check_sv2v.py).
  G="$ROOT/build/ipgen/pwm/rtl"; mkdir -p "$ROOT/build/formal"
  # Written to a private file and moved into place only when it differs, so that concurrent runs
  # never read a partially written translation.
  sv2v -DSYNTHESIS -DSTART_CNTR_PATH="(cntr_en & ~cntr_en_d)" -I"$ROOT/third_party/opentitan/hw/ip/prim/rtl" "$G/pwm_reg_pkg.sv" "$G/pwm_chan.sv" \
       "$G/pwm_core.sv" "$ROOT/rtl_harness/pwm_rtl_wrap.sv" --top pwm_rtl_wrap > "$ROOT/build/formal/pwm_rtl_flat.v.$$"
  if cmp -s "$ROOT/build/formal/pwm_rtl_flat.v.$$" "$ROOT/build/formal/pwm_rtl_flat.v"; then rm -f "$ROOT/build/formal/pwm_rtl_flat.v.$$"
  else mv "$ROOT/build/formal/pwm_rtl_flat.v.$$" "$ROOT/build/formal/pwm_rtl_flat.v"; fi
  rtl="read_verilog -formal @R@/build/formal/pwm_rtl_flat.v"
fi
# Paths inside the .sby file: the host root, or /work when sby runs in the container.
if [ "${DOCKER:-0}" = 1 ]; then R=/work; odir="/work${odir#$ROOT}"; cdir="/work${cdir#$ROOT}"; else R="$ROOT"; fi
rtl="${rtl//@R@/$R}"
cat > "$ROOT/build/formal/$name.sby" <<SBY
[options]
mode cover
depth $depth
[engines]
smtbmc ${SOLVER:-z3}
[script]
$rtl
read_verilog -sv -formal $defs $odir/pwm_spec_oracle.sv
read_verilog -sv -formal $defs $cdir/pwm_checker_eg.sv
read_verilog -sv -formal $defs $cdir/pwm_checker_master.sv
read_verilog -sv -formal $defs $R/harness/formal/${TOP:-conf_top2}.sv
prep -top ${TOP:-conf_top2}
SBY
cd "$ROOT/build/formal"
if [ "${DOCKER:-0}" = 1 ]; then
  docker run --rm --name "sby_${name}_$$" --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$ROOT":/work -w /work/build/formal \
    "${TAPEOUT_IMAGE:-tapeout-toolchain:20261123}" sby -f "$name.sby" > "$name.out" 2>&1 || true
else
  sby -f "$name.sby" > "$name.out" 2>&1 || true
fi
# Guard: an undriven or implicitly declared wire becomes a free solver input and voids the result.
if grep -E "has no driver|implicitly declared" "$name.out" | grep -v "u_perm\|u_strict" | grep -q .; then
  echo "[$name] ABORT: undriven/implicit wire in the design (result void):"; grep -E "has no driver|implicitly declared" "$name.out" | sed -E 's/^SBY [0-9:]+ //' | sort -u | head -5; exit 2
fi
cat "$name.out" \
  | grep -E 'summary:.*(reached|unreached|Elapsed clock|conf_[a-z0-9]+\.c_)|ERROR|DONE' \
  | sed -E 's/^SBY [0-9:]+ //; s# at /.*conf_[a-z0-9]+.sv:[0-9.-]+##' || true
