// ENVIRONMENT (replay harness, master): replica of
// artifacts/opentitan_pwm/master/dv/env/pwm_env_pkg.sv.
//
// Parameters, typedefs and get_multireg_idx() are copied VERBATIM from the original package.
// pwm_scoreboard.sv is `included VERBATIM from the artifacts directory (resolved
// through +incdir).  pwm_env_cfg is replaced by a stub (the original's initialize() configures TL /
// alert agents that do not exist here); pwm_env / virtual sequencer / vseqs are not compiled -- the
// replay testbench plays the role of pwm_env + pwm_base_vseq.
package pwm_env_pkg;
  import uvm_pkg::*;
  import top_pkg::*;
  import dv_utils_pkg::*;
  import dv_lib_pkg::*;
  import tl_agent_pkg::*;
  import cip_base_pkg::*;
  import dv_base_reg_pkg::*;
  import csr_utils_pkg::*;
  import pwm_monitor_pkg::*;
  import pwm_reg_pkg::*;
  import pwm_ral_pkg::*;

  parameter uint PWM_NUM_CHANNELS = pwm_reg_pkg::NOutputs;

  `include "uvm_macros.svh"
  `include "dv_macros.svh"

  // ---- verbatim from original pwm_env_pkg.sv -------------------------------------------------
  // The DUT has a single alert signal.
  parameter uint NUM_ALERTS = 1;
  parameter string LIST_OF_ALERTS[NUM_ALERTS] = {"fatal_fault"};

  // Constants.
  parameter bit [31:0] MAX_32 = 32'hFFFF_FFFF;
  parameter bit [15:0] MAX_16 = 16'hFFFF;
  parameter bit [26:0] MAX_27 = 27'h7FF_FFFF;

  // Duration of test in core clock cycles.
  parameter uint NUM_CYCLES = 'd1_049_000;

  // The DUT has a very flexible interface, clearly intended to support a wide range of bus and
  // core clock frequencies; however, large values of `CLK_DIV` are impractical in simulation.
  parameter bit [26:0] MAX_CLK_DIV = 15;

  // Phase counter configuration (CFG).
  typedef struct packed {
    bit [26:0]   ClkDiv;
    bit [3:0]    DcResn;
    bit          CntrEn;
  } cfg_reg_t;

  // Channel parameters (PWM_PARAM_i register).
  typedef struct packed {
    bit          BlinkEn;
    bit          HtbtEn;
    bit [15:0]   PhaseDelay;
  } param_reg_t;

  // Duty cycles (DUTY_CYCLE_i register).
  typedef struct packed {
    bit [15:0]   B;
    bit [15:0]   A;
  } duty_cycle_t;

  // Blink mode parameters (BLINK_PARAM_i register).
  typedef struct packed {
    bit [15:0]   Y;
    bit [15:0]   X;
  } blink_param_t;

  // The index of a multi-reg is given by the last character(s) of the name. The number of PWM
  // channels is parameterized.
  function automatic int unsigned get_multireg_idx(string name);
    int str_len = name.len();
    // Note: this extracts the final two characters which are either '_y' or 'xy',
    //       and because '_' is permitted in (System)Verilog numbers, it works for 0-99
    string index_str = name.substr(str_len-2, str_len-1);
    return index_str.atoi();
  endfunction
  // ---- end verbatim -------------------------------------------------------------------------

  // STUB pwm_env_cfg: same class name, base class, and the members the scoreboard / monitor use.
  typedef class pwm_env_cov;
  class pwm_env_cfg extends cip_base_env_cfg #(.RAL_T(pwm_reg_block));
    `uvm_object_utils(pwm_env_cfg)
    `uvm_object_new

    pwm_monitor_cfg    m_pwm_monitor_cfg[PWM_NUM_CHANNELS];
    virtual clk_rst_if clk_rst_core_vif;

    virtual function void initialize(bit inherit_ral_models = 1'b0);
      list_of_alerts = pwm_env_pkg::LIST_OF_ALERTS;
      super.initialize(inherit_ral_models);
      foreach (m_pwm_monitor_cfg[i]) begin
        m_pwm_monitor_cfg[i] = pwm_monitor_cfg::type_id::create($sformatf("m_pwm_monitor%0d_cfg", i));
        m_pwm_monitor_cfg[i].if_mode = Device;
        m_pwm_monitor_cfg[i].is_active = 0;
        m_pwm_monitor_cfg[i].monitor_id = i;
      end
    endfunction

    // Only referenced when en_cov=1 (never in replay).
    virtual function int get_clk_core_freq();
      return 100;
    endfunction
  endclass

  // ORIGINAL sources
  `include "pwm_env_cov_stub.svh"  // original pwm_env_cov.sv: Verilator cannot parse it
  `include "pwm_scoreboard.sv"

endpackage : pwm_env_pkg
