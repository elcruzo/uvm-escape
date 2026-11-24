// ENVIRONMENT (replay harness, earlgrey_1.0.0): reduced dv_lib_pkg at OpenTitan 5f6c2406.
// Same package name/imports as the original; includes VERBATIM (from gen/eg_dv/dv_lib, extracted
// with `git show 5f6c2406:hw/dv/sv/dv_lib/...`) the agent base classes used by pwm_monitor and the
// env cfg/cov/scoreboard base classes used by pwm_scoreboard. Env/vseq/test classes are omitted.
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

  `include "dv_base_env_cfg.sv"
  `include "dv_base_env_cov.sv"
  `include "dv_base_scoreboard.sv"
endpackage
