#!/usr/bin/env bash
# Recreates the OpenTitan files that the SPI Host RTL harness and the SPI Host replay engine
# compile verbatim and that are not in the sparse master checkout third_party/opentitan:
#   third_party/opentitan_eg_spi_host/      files at lowRISC/opentitan@5f6c2406 (earlgrey_1.0.0)
#   third_party/opentitan_master_spi_host/  files at lowRISC/opentitan@d19cc6e4 (master) outside
#                                           the sparse cone
# Objects are read with `git show` / `git ls-tree` (fetched on demand from the promisor remote);
# the working tree of third_party/opentitan is not modified. No file is edited after extraction.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
OT="$ROOT/third_party/opentitan"
EG=5f6c2406208a86f0c9e5b9fc4893ed08c0912d1f
MA=d19cc6e43ed1cd0756fa574c2fc1fa9259a2bdbd
g() { git -C "$OT" -c http.curloptResolve=github.com:443:140.82.114.3 "$@"; }
getdir() { # commit destroot dir
  mkdir -p "$2/$3"
  for f in $(g ls-tree --name-only "${1}:${3}/"); do
    case "$f" in *.sv|*.svh) g show "${1}:${3}/${f}" > "$2/$3/$f" ;; esac
  done
}
getfile() { mkdir -p "$2/$(dirname "$3")"; g show "${1}:${3}" > "$2/$3"; }
D="$ROOT/third_party/opentitan_eg_spi_host"
for dir in hw/ip/prim/rtl hw/ip/prim_generic/rtl hw/ip/tlul/rtl hw/dv/sv/bus_params_pkg \
           hw/dv/sv/common_ifs hw/dv/sv/dv_base_reg hw/dv/sv/dv_lib hw/dv/sv/dv_utils \
           hw/dv/sv/str_utils hw/dv/sv/csr_utils hw/dv/sv/tl_agent hw/dv/sv/cip_lib; do
  getdir "$EG" "$D" "$dir"
done
getfile "$EG" "$D" hw/top_earlgrey/rtl/top_pkg.sv
getfile "$EG" "$D" hw/ip/spi_device/rtl/spi_device_pkg.sv
getfile "$EG" "$D" hw/ip/spi_device/rtl/spi_device_reg_pkg.sv
D="$ROOT/third_party/opentitan_master_spi_host"
getfile "$MA" "$D" hw/top_earlgrey/rtl/top_pkg.sv
getfile "$MA" "$D" hw/top_earlgrey/rtl/autogen/top_racl_pkg.sv
getfile "$MA" "$D" hw/ip/spi_device/rtl/spi_device_pkg.sv
getfile "$MA" "$D" hw/ip/spi_device/rtl/spi_device_reg_pkg.sv
echo "done"
