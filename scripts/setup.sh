#!/usr/bin/env bash
# Recreates third_party/ and build/ inputs. Requires: git, python3, verilator>=5.0, yosys, sby, z3.
set -euo pipefail
cd "$(dirname "$0")/.."
OT_MASTER=d19cc6e43ed1cd0756fa574c2fc1fa9259a2bdbd
OT_EG=5f6c2406208a86f0c9e5b9fc4893ed08c0912d1f   # earlgrey_1.0.0 as cited by arXiv:2611.26588
if [ ! -d third_party/opentitan ]; then
  mkdir -p third_party
  git clone --filter=blob:none --sparse --no-checkout https://github.com/lowRISC/opentitan.git third_party/opentitan
  (cd third_party/opentitan && git sparse-checkout set hw/ip/prim hw/ip/prim_generic hw/ip/tlul hw/dv/sv \
      hw/ip/pattgen hw/ip/spi_host hw/ip_templates/pwm util && git checkout $OT_MASTER && git fetch --depth 1 origin $OT_EG)
fi
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip -q install hjson mako pyyaml semantic_version tabulate pycryptodome
mkdir -p build/ipgen
cat > build/ipgen/pwm_cfg.hjson <<'CFG'
{
  instance_name: "top_earlgrey_pwm"
  param_values: { topname: "earlgrey", module_instance_name: "pwm", uniquified_modules: {}, nr_output_channels: 6 }
}
CFG
(cd third_party/opentitan && ../../.venv/bin/python util/ipgen.py generate -C hw/ip_templates/pwm \
    -o ../../build/ipgen/pwm -f -c ../../build/ipgen/pwm_cfg.hjson)
# Record tool versions used for results (sby has no releases; pin by commit when publishing).
{ yosys -V; verilator --version; z3 --version; python3 --version; (sby --version 2>/dev/null || echo "sby: built from YosysHQ/sby HEAD"); } > build/TOOL_VERSIONS.txt 2>&1 || true
echo "setup done"
