// ENVIRONMENT STUB (replay harness): reduced stand-in for OpenTitan's cip_base_pkg.
//
// The real cip_lib pulls in tl_agent, alert agents, push_pull agents, mem_model, sec_cm, etc., none
// of which participate in the PWM output check.  This stub keeps the same class names / parameter
// lists so that the ORIGINAL pwm_scoreboard.sv compiles unchanged, and it extends the ORIGINAL
// dv_base_env_cfg / dv_base_env_cov / dv_base_scoreboard (compiled verbatim).
//
// TL-UL traffic is not simulated: the replay testbench calls tl_write(), which builds a write
// tl_seq_item and pushes it through the same path cip_base_scoreboard uses for a legal access
// (process_tl_a_item -> process_tl_access(AddrChannel), then process_tl_d_item ->
// process_tl_access(DataChannel)).  TL protocol/integrity/alert checks are out of scope.
package cip_base_pkg;
  import uvm_pkg::*;
  import bus_params_pkg::*;
  import dv_utils_pkg::*;
  import csr_utils_pkg::*;
  import dv_lib_pkg::*;
  import dv_base_reg_pkg::*;
  import tl_agent_pkg::*;

  `include "uvm_macros.svh"
  `include "dv_macros.svh"

  class cip_base_env_cfg #(type RAL_T = dv_base_reg_block) extends dv_base_env_cfg #(RAL_T);
    string list_of_alerts[] = {};
    `uvm_object_param_utils(cip_base_env_cfg #(RAL_T))
    `uvm_object_new

    virtual function void initialize(bit inherit_ral_models = 1'b0);
      initialize_ral(bus_params_pkg::BUS_AW,
                     bus_params_pkg::BUS_DW,
                     bus_params_pkg::BUS_DBW,
                     inherit_ral_models);
    endfunction
  endclass

  class cip_base_env_cov #(type CFG_T = cip_base_env_cfg) extends dv_base_env_cov #(CFG_T);
    `uvm_component_param_utils(cip_base_env_cov #(CFG_T))
    `uvm_component_new
  endclass

  class cip_base_scoreboard #(type RAL_T = dv_base_reg_block,
                              type CFG_T = cip_base_env_cfg,
                              type COV_T = cip_base_env_cov)
                              extends dv_base_scoreboard #(RAL_T, CFG_T, COV_T);
    `uvm_component_param_utils(cip_base_scoreboard #(RAL_T, CFG_T, COV_T))
    `uvm_component_new

    // task to process tl access (overridden by pwm_scoreboard)
    virtual task process_tl_access(tl_seq_item item, tl_channels_e channel, string ral_name);
      `uvm_fatal(`gfn, "this method is not supposed to be called directly!")
    endtask

    // Same control flow as cip_base_scoreboard::process_tl_a_item/process_tl_d_item for a legal
    // (non-error, non-memory) CSR write.
    task process_tl_a_item(string ral_name, tl_seq_item item);
      if (!cfg.en_scb) return;
      process_tl_access(item, AddrChannel, ral_name);
    endtask

    task process_tl_d_item(string ral_name, tl_seq_item item);
      if (!cfg.en_scb) return;
      process_tl_access(item, DataChannel, ral_name);
    endtask

    // Replay helper: one full-word PutFullData write to `addr` (A channel then D channel).
    task tl_write(string ral_name, bit [BUS_AW-1:0] addr, bit [BUS_DW-1:0] data);
      tl_seq_item item = tl_seq_item::type_id::create("replay_tl_item");
      item.a_addr   = addr;
      item.a_data   = data;
      item.a_mask   = '1;
      item.a_opcode = PutFullData;
      item.d_data   = '0;
      process_tl_a_item(ral_name, item);
      process_tl_d_item(ral_name, item);
    endtask
  endclass
endpackage
