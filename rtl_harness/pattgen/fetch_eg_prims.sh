#!/usr/bin/env bash
# Recreates third_party/opentitan_eg_pattgen/hw/ip/prim/rtl: the prim files that pattgen_core and
# the wrapper need, verbatim at lowRISC/opentitan@5f6c2406 (earlgrey_1.0.0 branch commit).
# Reads objects from third_party/opentitan with `git show`; does not touch that working tree.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
C=5f6c2406208a86f0c9e5b9fc4893ed08c0912d1f
D="$ROOT/third_party/opentitan_eg_pattgen/hw/ip/prim/rtl"
mkdir -p "$D"
for f in prim_intr_hw.sv prim_subreg.sv prim_subreg_arb.sv prim_subreg_pkg.sv prim_mubi_pkg.sv \
         prim_assert.sv prim_assert_dummy_macros.svh prim_assert_standard_macros.svh \
         prim_assert_yosys_macros.svh prim_assert_sec_cm.svh prim_flop_macros.sv; do
  git -C "$ROOT/third_party/opentitan" show "${C}:hw/ip/prim/rtl/$f" > "$D/$f"
done
echo "wrote $D"
