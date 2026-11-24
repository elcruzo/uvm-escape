#!/usr/bin/env bash
# Recreates the OpenTitan files that the CSRNG replay engine compiles verbatim and that are not
# in the sparse master checkout third_party/opentitan:
#   third_party/opentitan_master_csrng/  files at lowRISC/opentitan@d19cc6e4 (master)
#   third_party/opentitan_eg_csrng/      files at lowRISC/opentitan@5f6c2406 (earlgrey_1.0.0)
# Objects are read from third_party/opentitan with `git show` / `git ls-tree`; that working tree
# is not modified. No file is edited after extraction. Existing files are kept (the RTL harness
# writes its own files into the same two directories: rtl_harness/csrng/fetch_rtl.sh).
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
OT="$ROOT/third_party/opentitan"
EG=5f6c2406208a86f0c9e5b9fc4893ed08c0912d1f
MA=d19cc6e43ed1cd0756fa574c2fc1fa9259a2bdbd
G() { git -C "$OT" -c http.curloptResolve=github.com:443:140.82.114.3 "$@"; }
one() {  # commit dest path
  local out="$2/$3"
  [ -s "$out" ] && return 0
  mkdir -p "$(dirname "$out")"
  for try in 1 2 3; do
    if G show "$1:$3" > "$out.tmp" 2>/dev/null; then mv "$out.tmp" "$out"; return 0; fi
    sleep 2
  done
  rm -f "$out.tmp"; echo "FAILED $1:$3" >&2; return 1
}
dir() {  # commit dest dir : every .sv/.svh/.c/.h file of one tree level
  for f in $(G ls-tree --name-only "$1:$3/"); do
    case "$f" in *.sv|*.svh|*.c|*.h) one "$1" "$2" "$3/$f" ;; esac
  done
}
for spec in "$MA $ROOT/third_party/opentitan_master_csrng" "$EG $ROOT/third_party/opentitan_eg_csrng"; do
  set -- $spec
  dir "$1" "$2" hw/ip/aes/model
  dir "$1" "$2" hw/ip/aes/dv/aes_model_dpi
  for f in hw/ip/aes/rtl/aes_pkg.sv hw/ip/aes/rtl/aes_reg_pkg.sv hw/ip/entropy_src/rtl/entropy_src_pkg.sv \
           hw/ip/lc_ctrl/rtl/lc_ctrl_pkg.sv hw/ip/lc_ctrl/rtl/lc_ctrl_state_pkg.sv \
           hw/ip/lc_ctrl/rtl/lc_ctrl_reg_pkg.sv hw/top_earlgrey/rtl/top_pkg.sv; do
    one "$1" "$2" "$f"
  done
done
D="$ROOT/third_party/opentitan_eg_csrng"
for d in hw/dv/sv/bus_params_pkg hw/dv/sv/common_ifs hw/dv/sv/dv_base_reg hw/dv/sv/dv_lib \
         hw/dv/sv/dv_utils hw/dv/sv/str_utils; do
  dir "$EG" "$D" "$d"
done
for f in prim_assert.sv prim_assert_dummy_macros.svh prim_assert_sec_cm.svh prim_assert_standard_macros.svh \
         prim_assert_yosys_macros.svh prim_flop_macros.sv prim_mubi_pkg.sv prim_util_pkg.sv \
         prim_cipher_pkg.sv prim_secded_pkg.sv; do
  one "$EG" "$D" "hw/ip/prim/rtl/$f"
done
one "$EG" "$D" hw/dv/sv/cip_lib/cip_macros.svh
echo "done"
