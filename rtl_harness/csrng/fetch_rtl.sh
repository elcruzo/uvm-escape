#!/usr/bin/env bash
# Recreates the RTL files the CSRNG RTL harness compiles and that are not in the sparse master
# checkout third_party/opentitan (or are needed at the earlgrey_1.0.0 commit):
#   third_party/opentitan_master_csrng/   files at lowRISC/opentitan@d19cc6e4 (master)
#   third_party/opentitan_eg_csrng/       files at lowRISC/opentitan@5f6c2406 (earlgrey_1.0.0)
# Objects are read with `git show` / `git ls-tree` (missing blobs are fetched from the promisor
# remote); the working tree of third_party/opentitan is never modified. No file is edited after
# extraction. Existing files are overwritten with identical content; nothing is deleted.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
OT="$ROOT/third_party/opentitan"
G=(git -C "$OT" -c http.curloptResolve=github.com:443:140.82.114.3)
MA=d19cc6e43ed1cd0756fa574c2fc1fa9259a2bdbd
EG=5f6c2406208a86f0c9e5b9fc4893ed08c0912d1f
fetch_dir() {  # commit dest dir
  mkdir -p "$2/$3"
  for f in $("${G[@]}" ls-tree --name-only "$1:$3/"); do
    case "$f" in *.sv|*.svh)
      for try in 1 2 3; do "${G[@]}" show "$1:$3/$f" > "$2/$3/$f.tmp" && break || sleep 2; done
      mv "$2/$3/$f.tmp" "$2/$3/$f" ;;
    esac
  done
}
fetch_file() {  # commit dest path
  mkdir -p "$2/$(dirname "$3")"
  for try in 1 2 3; do "${G[@]}" show "$1:$3" > "$2/$3.tmp" && break || sleep 2; done
  mv "$2/$3.tmp" "$2/$3"
}
D="$ROOT/third_party/opentitan_master_csrng"
fetch_dir "$MA" "$D" hw/ip/aes/rtl
for p in hw/ip/lc_ctrl/rtl/lc_ctrl_pkg.sv hw/ip/lc_ctrl/rtl/lc_ctrl_state_pkg.sv \
         hw/ip/lc_ctrl/rtl/lc_ctrl_reg_pkg.sv hw/ip/entropy_src/rtl/entropy_src_pkg.sv \
         hw/ip/edn/rtl/edn_pkg.sv \
         hw/top_earlgrey/rtl/top_pkg.sv; do
  fetch_file "$MA" "$D" "$p" || echo "absent at master: $p"
done
D="$ROOT/third_party/opentitan_eg_csrng"
for d in hw/ip/aes/rtl hw/ip/prim/rtl hw/ip/prim_generic/rtl hw/ip/tlul/rtl; do
  fetch_dir "$EG" "$D" "$d"
done
for p in hw/ip/lc_ctrl/rtl/lc_ctrl_pkg.sv hw/ip/lc_ctrl/rtl/lc_ctrl_state_pkg.sv \
         hw/ip/lc_ctrl/rtl/lc_ctrl_reg_pkg.sv hw/ip/entropy_src/rtl/entropy_src_pkg.sv \
         hw/ip/edn/rtl/edn_pkg.sv \
         hw/top_earlgrey/rtl/top_pkg.sv; do
  fetch_file "$EG" "$D" "$p" || echo "absent at eg: $p"
done
echo "done"
