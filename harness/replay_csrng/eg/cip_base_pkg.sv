// ENVIRONMENT STUB (CSRNG replay harness, earlgrey_1.0.0): reduced stand-in for OpenTitan's cip_base_pkg
// (hw/dv/sv/cip_lib at 5f6c2406).
//
// The real cip_lib pulls in tl_agent, alert agents, mem_model and sec_cm; none of them takes part
// in the checks of scenario v1. This stub keeps the class names, parameter lists and the members
// that the ORIGINAL csrng_env_cfg.sv, csrng_env_cov.sv and csrng_scoreboard.sv reference, and it
// extends the ORIGINAL dv_base_env_cfg / dv_base_env_cov / dv_base_scoreboard (compiled verbatim).
//
// TL-UL traffic is not simulated. The replay testbench calls tl_write() / tl_read(); each builds
// a tl_seq_item and passes it through the same sequence of calls that
// cip_base_scoreboard::process_tl_a_item / process_tl_d_item perform for a legal CSR access
// (cip_base_scoreboard.sv at 5f6c2406; that version has no generic do_read_check and the signature
// initialize(csr_base_addr)). Not reproduced: predict_tl_err, TL integrity, memory checks, alert checks. A and D
// items of one access are processed in the same time step.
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
  `include "cip_macros.svh"

  class cip_base_env_cfg #(type RAL_T = dv_base_reg_block) extends dv_base_env_cfg #(RAL_T);
    // members of the original referenced by csrng_env_cfg / csrng_scoreboard
    intr_vif intr_vif;
    uint     num_interrupts;
    string   list_of_alerts[] = {};
    string   tl_intg_alert_name = "fatal_fault";
    bit      can_reset_with_csr_accesses = 1'b0;
    tl_agent_cfg m_tl_agent_cfg = new();
    `uvm_object_param_utils(cip_base_env_cfg #(RAL_T))
    `uvm_object_new

    virtual function void initialize(bit [BUS_AW-1:0] csr_base_addr = '1);
      super.initialize(csr_base_addr);
    endfunction
  endclass

  // Called only from csrng_env_cfg::post_randomize with use_invalid_mubi; the cfg object is never
  // randomised in a replay.
  function automatic prim_mubi_pkg::mubi4_t get_rand_mubi4_val(int t_weight = 2, int f_weight = 2,
                                                               int other_weight = 1);
    return prim_mubi_pkg::mubi4_t'(4'h3);
  endfunction

  // Same sample() signatures as the covergroups intr_cg / intr_test_cg / intr_pins_cg of
  // cip_base_env_cov.sv. Never called: cfg.en_cov = 0 and scoreboard.cov = null in replay.

  class cip_cov_sampler_stub;
    function void sample(input logic [63:0] a0 = 0, a1 = 0, a2 = 0, a3 = 0);
    endfunction
  endclass

  class cip_base_env_cov #(type CFG_T = cip_base_env_cfg) extends dv_base_env_cov #(CFG_T);
    `uvm_component_param_utils(cip_base_env_cov #(CFG_T))
    `uvm_component_new
    cip_cov_sampler_stub intr_cg, intr_test_cg, intr_pins_cg;
  endclass

  class cip_base_scoreboard #(type RAL_T = dv_base_reg_block,
                              type CFG_T = cip_base_env_cfg,
                              type COV_T = cip_base_env_cov)
                              extends dv_base_scoreboard #(RAL_T, CFG_T, COV_T);
    `uvm_component_param_utils(cip_base_scoreboard #(RAL_T, CFG_T, COV_T))
    `uvm_component_new

    // overridden by csrng_scoreboard
    virtual task process_tl_access(tl_seq_item item, tl_channels_e channel, string ral_name);
      `uvm_fatal(`gfn, "this method is not supposed to be called directly!")
    endtask

    task process_tl_a_item(string ral_name, tl_seq_item item);
      if (!cfg.en_scb) return;
      process_tl_access(item, AddrChannel, ral_name);
    endtask

    task process_tl_d_item(string ral_name, tl_seq_item item);
      if (!cfg.en_scb) return;
      process_tl_access(item, DataChannel, ral_name);
    endtask

    // Replay helper: one full-word PutFullData write (A channel item, then D channel item).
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

    // Replay helper: one Get whose response carries d_data (A channel item, then D channel item).
    task tl_read(string ral_name, bit [BUS_AW-1:0] addr, bit [BUS_DW-1:0] d_data);
      tl_seq_item item = tl_seq_item::type_id::create("replay_tl_item");
      item.a_addr   = addr;
      item.a_data   = '0;
      item.a_mask   = '1;
      item.a_opcode = Get;
      item.d_data   = d_data;
      process_tl_a_item(ral_name, item);
      process_tl_d_item(ral_name, item);
    endtask
  endclass
endpackage
