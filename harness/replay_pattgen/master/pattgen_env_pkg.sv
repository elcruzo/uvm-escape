// ENVIRONMENT (PATTGEN replay harness, master): replica of
// artifacts/opentitan_pattgen/master/dv/env/pattgen_env_pkg.sv.
//
// The import list, the typedefs and the parameters are copied VERBATIM from the original package.
// Five of the eight original `include lines are kept and resolve, through +incdir, to the
// ORIGINAL files: pattgen_seq_cfg.sv, pattgen_channel_cfg.sv, pattgen_env_cfg.sv,
// pattgen_env_cov.sv, pattgen_scoreboard.sv. Three `include lines are removed:
// pattgen_virtual_sequencer.sv, pattgen_env.sv, pattgen_vseq_list.sv (they need cip_base_env,
// cip_base_virtual_sequencer, cip_base_vseq and the real csr_utils). The replay testbench plays
// the role of pattgen_env and of pattgen_base_vseq.
package pattgen_env_pkg;
  // dep packages
  import uvm_pkg::*;
  import top_pkg::*;
  import dv_utils_pkg::*;
  import csr_utils_pkg::*;
  import dv_base_reg_pkg::*;
  import tl_agent_pkg::*;
  import pattgen_agent_pkg::*;
  import dv_lib_pkg::*;
  import cip_base_pkg::*;
  import pattgen_reg_pkg::*;
  import pattgen_ral_pkg::*;

  // macro includes
  `include "uvm_macros.svh"
  `include "dv_macros.svh"

  // parameters
  typedef enum int {
    DoneCh0        = 0,
    DoneCh1        = 1,
    NumPattgenIntr = 2
  } pattgen_intr_e;

  typedef enum bit {
    Enable      = 1'b1,
    Disable     = 1'b0
  } channel_status_e;

  // alerts
  parameter uint NUM_ALERTS = 1;
  parameter string LIST_OF_ALERTS[NUM_ALERTS] = {"fatal_fault"};
  //Due to simulation time limits, the range of constraints
  // is selected to be within such time limits
  parameter uint DataMax = 32'hffffffff;
  parameter uint DataMin = 0;
  parameter uint PredivMaxValue = 20;
  parameter uint PredivMinValue = 0;
  parameter uint RepsMaxValue = 30;
  parameter uint RepsMinValue = 0;
  parameter uint LenMaxValue = 10;
  parameter uint LenMinValue = 0;

  // package sources (ORIGINAL files)
  `include "pattgen_seq_cfg.sv"
  `include "pattgen_channel_cfg.sv"
  `include "pattgen_env_cfg.sv"
  `include "pattgen_env_cov.sv"
  `include "pattgen_scoreboard.sv"

endpackage : pattgen_env_pkg
