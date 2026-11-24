// ENVIRONMENT (CSRNG replay harness, earlgrey_1.0.0): reduced dv_lib_pkg at OpenTitan 5f6c2406.
//
// Same package name, imports and msg_id as the original hw/dv/sv/dv_lib/dv_lib_pkg.sv. The agent
// base classes used by csrng_agent_pkg / push_pull_agent_pkg and the env cfg / cov / scoreboard base classes used by
// csrng_env_cfg / csrng_env_cov / csrng_scoreboard are included VERBATIM from
// third_party/opentitan_eg_csrng/hw/dv/sv/dv_lib (extracted by fetch_base.sh). Omitted original
// `include lines: dv_base_virtual_sequencer.sv, dv_base_env.sv, dv_base_vseq.sv,
// dv_base_test.sv (they depend on the full csr_utils stack).
package dv_lib_pkg;
  import uvm_pkg::*;
  import bus_params_pkg::*;
  import dv_utils_pkg::*;
  import csr_utils_pkg::*;
  import dv_base_reg_pkg::*;

  `include "uvm_macros.svh"
  `include "dv_macros.svh"

  string msg_id = "dv_lib_pkg";

  `include "dv_base_agent_cfg.sv"
  `include "dv_base_agent_cov.sv"
  `include "dv_base_monitor.sv"
  `include "dv_base_sequencer.sv"
  `include "dv_base_driver.sv"
  `include "dv_base_agent.sv"

  `include "dv_base_seq.sv"

  `include "dv_base_env_cfg.sv"
  `include "dv_base_env_cov.sv"
  `include "dv_base_scoreboard.sv"
endpackage
