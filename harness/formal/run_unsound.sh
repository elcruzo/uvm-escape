#!/usr/bin/env bash
# run_unsound.sh <name> <depth> <model-dir|live> <defines...>
#   Escape search (experiment E05): cover c_unsound of harness/formal/conf_top2.sv.
#   Copy of run_conf.sh with three changes: (1) the incomplete query is switched off (NO_INCOMPLETE),
#   (2) the solver may run inside the pinned Docker image, (3) the work directory is
#   build/formal/esc_<name>.
#   <model-dir> holds pwm_spec_oracle.sv, pwm_checker_eg.sv, pwm_checker_master.sv; "live" uses
#   spec/ and checker_models/ of the working tree. For a soundness control pass a directory with
#   a modified COPY of a checker (the oracle is taken from spec/ when the directory has none).
#   Environment:
#     SOLVER  z3 (host, default) | yices | bitwuzla | boolector (Docker image
#             tapeout-toolchain:20261123 unless the solver is on the host PATH)
#     TIMEOUT wall-clock limit in seconds for sby (optional). On a timeout the last step whose
#             check started is printed; the cover is unreached up to the step before it.
#     PARAMS  e.g. "SETTLE=40 MIN_ITEMS=6 MAX_DC_RESN=1"; each becomes the define P_<NAME>.
#   Output: one line per cover statement (reached step / unreached), elapsed time, and
#   build/formal/esc_<name>/engine_0/trace*.vcd for reached covers.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
name=esc_$1; depth=$2
if [ "$3" = live ]; then odir="$ROOT/spec"; cdir="$ROOT/checker_models"; else cdir=$(cd "$3" && pwd); odir=$cdir; fi
[ -f "$odir/pwm_spec_oracle.sv" ] || odir="$ROOT/spec"
shift 3
defs="-DNO_INCOMPLETE"; for d in "$@"; do defs="$defs -D$d"; done
for p in ${PARAMS:-}; do defs="$defs -DP_$p"; done
solver=${SOLVER:-z3}
mkdir -p "$ROOT/build/formal"
use_docker=0
if ! command -v "$solver" >/dev/null 2>&1 && ! command -v "$solver-smt2" >/dev/null 2>&1; then use_docker=1; fi
# Inside the container the repository is /work and build/formal is bind-mounted from the host.
if [ $use_docker = 1 ]; then P() { echo "/work${1#$ROOT}"; }; else P() { echo "$1"; }; fi
cat > "$ROOT/build/formal/$name.sby" <<SBY
[options]
mode cover
depth $depth
${TIMEOUT:+timeout $TIMEOUT}
[engines]
smtbmc $solver
[script]
read_verilog -sv -formal $defs $(P "$odir/pwm_spec_oracle.sv")
read_verilog -sv -formal $defs $(P "$cdir/pwm_checker_eg.sv")
read_verilog -sv -formal $defs $(P "$cdir/pwm_checker_master.sv")
read_verilog -sv -formal $defs $(P "$ROOT/harness/formal/conf_top2.sv")
prep -top conf_top2
SBY
cd "$ROOT/build/formal"
start=$(date +%s)
if [ $use_docker = 1 ]; then
  TAPEOUT_DOCKER_ARGS="-v $ROOT/build/formal:/work/build/formal" "$ROOT/docker/run.sh" \
    bash -c "cd /work/build/formal && sby -f $name.sby" > "$name.out" 2>&1 < /dev/null || true
else
  sby -f "$name.sby" > "$name.out" 2>&1 || true
fi
end=$(date +%s)
# Guard: an undriven or implicitly declared wire becomes a free solver input and voids the result.
if grep -E "has no driver|implicitly declared" "$name.out" | grep -q .; then
  echo "[$name] ABORT: undriven/implicit wire in the design (result void):"; grep -E "has no driver|implicitly declared" "$name.out" | sed -E 's/^SBY [0-9:]+ //' | sort -u | head -5; exit 2
fi
if ! grep -q "DONE" "$name.out"; then echo "[$name] ABORT: sby did not finish:"; tail -5 "$name.out"; exit 3; fi
if grep -q "DONE (TIMEOUT" "$name.out"; then
  echo "[$name] timeout; last step started: $(grep -o 'Checking cover reachability in step [0-9]*' "$name.out" | tail -1 | grep -o '[0-9]*$')"
fi
grep -E 'summary:.*(reached|unreached)|ERROR|DONE' "$name.out" \
  | sed -E 's/^SBY [0-9:]+ //; s#at /.*conf_[a-z0-9]+.sv:[0-9.-]+##' || true
echo "[$name] solver=$solver depth=$depth wall=$((end-start))s defines:$defs"
