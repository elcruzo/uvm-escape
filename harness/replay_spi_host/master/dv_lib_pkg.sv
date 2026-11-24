// ENVIRONMENT (SPI Host replay, master): reduced dv_lib_pkg.
//
// Same package name, imports and msg_id as OpenTitan hw/dv/sv/dv_lib/dv_lib_pkg.sv at d19cc6e4.
// Only the classes that spi_host_env_cfg / spi_host_env_cov / spi_host_scoreboard inherit from are
// included, VERBATIM from third_party/opentitan/hw/dv/sv/dv_lib. Omitted `include lines:
// bit_toggle_cg_wrap.sv, dv_base_virtual_sequencer.sv, dv_base_env.sv, dv_base_vseq.sv,
// dv_base_test.sv (they depend on the full csr_utils / tl_agent stack).
package dv_lib_pkg;
  import uvm_pkg::*;
  import dv_utils_pkg::*;
  import csr_utils_pkg::*;
  import dv_base_reg_pkg::*;
  import dv_base_agent_pkg::*;

  `include "uvm_macros.svh"
  `include "dv_macros.svh"

  string msg_id = "dv_lib_pkg";

  `include "dv_base_env_cfg.sv"
  `include "dv_base_env_cov.sv"
  `include "dv_base_scoreboard.sv"
endpackage
