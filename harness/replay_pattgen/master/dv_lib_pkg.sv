// ENVIRONMENT (PATTGEN replay harness, master): reduced dv_lib_pkg.
//
// Same package name and imports as OpenTitan hw/dv/sv/dv_lib/dv_lib_pkg.sv at d19cc6e4. Only the
// classes that pattgen_env_cfg / pattgen_env_cov / pattgen_scoreboard inherit from are included,
// and those are included VERBATIM from third_party/opentitan/hw/dv/sv/dv_lib. The env, virtual
// sequence and test base classes are omitted: they depend on the full csr_utils / tl_agent stack.
package dv_lib_pkg;
  import uvm_pkg::*;
  import dv_utils_pkg::*;
  import csr_utils_pkg::*;
  import dv_base_reg_pkg::*;
  import dv_base_agent_pkg::*;

  `include "uvm_macros.svh"
  `include "dv_macros.svh"

  `include "dv_base_env_cfg.sv"
  `include "dv_base_env_cov.sv"
  `include "dv_base_scoreboard.sv"
endpackage
