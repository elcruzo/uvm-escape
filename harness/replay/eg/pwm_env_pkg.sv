// ENVIRONMENT (replay harness, earlgrey_1.0.0): replica of
// artifacts/opentitan_pwm/earlgrey_1.0.0/dv/env/pwm_env_pkg.sv.
// Parameters, typedefs and functions are copied VERBATIM; pwm_scoreboard.sv is `included VERBATIM.
// pwm_env_cfg / pwm_env_cov are stubs; pwm_seq_cfg / pwm_env / vseqs are not compiled.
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
  parameter uint NUM_ALERTS = 1;
  // (original: `parameter string LIST_OF_ALERTS[] = ...` -- a dynamic-array parameter Verilator
  //  rejects; sized here, unused by the scoreboard)
  parameter string LIST_OF_ALERTS[NUM_ALERTS] = {"fatal_fault"};
  parameter bit [31:0] MAX_32 = 32'hFFFF_FFFF;
  parameter bit [15:0] MAX_16 = 16'hFFFF;
  parameter bit [26:0] MAX_27 = 27'h7FF_FFFF;
  parameter uint NUM_CYCLES = 'd1_049_000;
  parameter bit [26:0] MAX_CLK_DIV = 15;

  // datatype
  typedef enum bit [1:0] {
    Standard  = 2'b00,
    Blinking  = 2'b01,
    Heartbeat = 2'b11,
    Allmodes  = 2'b10
  } pwm_mode_e;

  typedef enum bit {
    Enable  = 1'b1,
    Disable = 1'b0
  } pwm_status_e;

  typedef struct packed {
    bit [26:0]   ClkDiv;
    bit [3:0]    DcResn;
    bit          CntrEn;
  } cfg_reg_t;

  typedef struct packed {
    bit          BlinkEn;
    bit          HtbtEn;
    bit [13:0]   RsvParam;
    bit [15:0]   PhaseDelay;
  } param_reg_t;

  typedef struct packed {
    bit [15:0]   B;
    bit [15:0]   A;
  } dc_blink_t;

  // function
  function automatic pwm_mode_e get_pwm_mode(bit [1:0] mode);
    return (mode == 2'b10) ? Blinking  :
           (mode == 2'b11) ? Heartbeat :
           (mode == 2'b00) ? Standard  :
                             Allmodes;
  endfunction : get_pwm_mode

  // the index of multi-reg is at the last char of the name
  function automatic int get_multireg_idx(string name);
    string s = name.getc(name.len - 1);
    return s.atoi();
  endfunction
  // ---- end verbatim -------------------------------------------------------------------------

  // STUB pwm_env_cfg (original initialize() configures TL/alert agents).
  class pwm_env_cfg extends cip_base_env_cfg #(.RAL_T(pwm_reg_block));
    `uvm_object_utils(pwm_env_cfg)
    `uvm_object_new

    pwm_monitor_cfg       m_pwm_monitor_cfg[PWM_NUM_CHANNELS];
    virtual clk_rst_if    clk_rst_core_vif;

    virtual function void initialize(bit [31:0] csr_base_addr = '1);
      list_of_alerts = pwm_env_pkg::LIST_OF_ALERTS;
      super.initialize(csr_base_addr);
      foreach (m_pwm_monitor_cfg[i]) begin
        m_pwm_monitor_cfg[i] = pwm_monitor_cfg::type_id::create($sformatf("m_pwm_monitor%0d_cfg", i));
        m_pwm_monitor_cfg[i].if_mode = Device;
        m_pwm_monitor_cfg[i].is_active = 0;
        m_pwm_monitor_cfg[i].monitor_id = i;
      end
    endfunction

    virtual function int get_clk_core_freq(uint en_random = 1);
      return 100;
    endfunction
  endclass

  `include "pwm_env_cov_stub.svh"  // original pwm_env_cov.sv: Verilator cannot parse it
  `include "pwm_scoreboard.sv"     // ORIGINAL

endpackage : pwm_env_pkg
