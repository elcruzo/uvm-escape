#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for tool in git bash curl unzip shasum python3 verilator make; do
  command -v "$tool" >/dev/null || { echo "Missing prerequisite: $tool" >&2; exit 2; }
done
bash harness/replay_simpleadder/fetch_src.sh
bash harness/replay_simpleadder/build.sh
mkdir -p build/demo
bin=build/replay_simpleadder/obj_instr/Vsimpleadder_tb_top
run_case() {
  local name=$1 sb=$2 mut=$3
  "$bin" +UVM_TESTNAME=instr_test "+SB=$sb" +MON=orig +SEQ=exh "+MUT=$mut" +TRACE +UVM_NO_RELNOTES >"build/demo/$name.log" 2>&1
}
run_case baseline instr 0
run_case escape instr 1
run_case severity_control sev 1
python3 scripts/demo_summary.py
