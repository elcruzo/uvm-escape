// ENVIRONMENT (replay harness): reduced dv_lib_pkg.
//
// Same package name / imports as OpenTitan hw/dv/sv/dv_lib/dv_lib_pkg.sv, but only the classes the
// PWM scoreboard inherits from are included -- and those are included VERBATIM from the OpenTitan
// checkout (dv_base_env_cfg.sv, dv_base_env_cov.sv, dv_base_scoreboard.sv).  The env / vseq / test
// classes are omitted because they depend on the full csr_utils / tl_agent stack.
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
