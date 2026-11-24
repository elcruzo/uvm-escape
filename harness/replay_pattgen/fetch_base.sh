#!/usr/bin/env bash
# Recreates the OpenTitan base-class files that the PATTGEN replay engine compiles verbatim and
# that are not part of the sparse master checkout third_party/opentitan:
#   third_party/opentitan_eg_pattgen/     files at lowRISC/opentitan@5f6c2406 (earlgrey_1.0.0 branch)
#   third_party/opentitan_master_pattgen/ hw/top_earlgrey/rtl/top_pkg.sv at @d19cc6e4 (master)
# Objects are read from third_party/opentitan with `git show` / `git ls-tree`; that working tree
# is not modified. No file is edited after extraction.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
OT="$ROOT/third_party/opentitan"
EG=5f6c2406208a86f0c9e5b9fc4893ed08c0912d1f
MA=d19cc6e43ed1cd0756fa574c2fc1fa9259a2bdbd
D="$ROOT/third_party/opentitan_eg_pattgen"
for dir in hw/dv/sv/bus_params_pkg hw/dv/sv/common_ifs hw/dv/sv/dv_base_reg hw/dv/sv/dv_lib \
           hw/dv/sv/dv_utils hw/dv/sv/str_utils; do
  mkdir -p "$D/$dir"
  for f in $(git -C "$OT" ls-tree --name-only "${EG}:${dir}/"); do
    case "$f" in *.sv|*.svh) git -C "$OT" show "${EG}:${dir}/${f}" > "$D/$dir/$f" ;; esac
  done
done
mkdir -p "$D/hw/top_earlgrey/rtl" "$ROOT/third_party/opentitan_master_pattgen/hw/top_earlgrey/rtl"
git -C "$OT" show "${EG}:hw/top_earlgrey/rtl/top_pkg.sv" > "$D/hw/top_earlgrey/rtl/top_pkg.sv"
git -C "$OT" show "${MA}:hw/top_earlgrey/rtl/top_pkg.sv" \
  > "$ROOT/third_party/opentitan_master_pattgen/hw/top_earlgrey/rtl/top_pkg.sv"
bash "$ROOT/rtl_harness/pattgen/fetch_eg_prims.sh"
echo "done"
