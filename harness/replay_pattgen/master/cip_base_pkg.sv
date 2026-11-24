// ENVIRONMENT STUB (PATTGEN replay harness, master): reduced stand-in for OpenTitan's
// cip_base_pkg (hw/dv/sv/cip_lib).
//
// The real cip_lib pulls in tl_agent, alert agents, push_pull agents, mem_model, sec_cm; none of
// them takes part in the pattern check. This stub keeps the class names, parameter lists and the
// members that the ORIGINAL pattgen_env_cfg.sv, pattgen_env_cov.sv and pattgen_scoreboard.sv
// reference, and it extends the ORIGINAL dv_base_env_cfg / dv_base_env_cov / dv_base_scoreboard
// (compiled verbatim).
//
// TL-UL traffic is not simulated. The replay testbench calls tl_write() / tl_read(); each builds
// a tl_seq_item and passes it through the same sequence of calls that
// cip_base_scoreboard::process_tl_a_item / process_tl_d_item perform for a legal CSR access
// (cip_base_scoreboard.sv:181-224 at d19cc6e4), including the generic do_read_check
// (:228-235, body copied verbatim). Not reproduced: predict_tl_err, TL integrity, memory checks,
// alert checks. A and D items are processed in the same time step.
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
    // members of the original referenced by pattgen_env_cfg / pattgen_scoreboard
    intr_vif intr_vif;
    uint     num_interrupts;
    string   list_of_alerts[] = {};
    `uvm_object_param_utils(cip_base_env_cfg #(RAL_T))
    `uvm_object_new

    virtual function void initialize(bit inherit_ral_models = 1'b0);
      initialize_ral(bus_params_pkg::BUS_AW,
                     bus_params_pkg::BUS_DW,
                     bus_params_pkg::BUS_DBW,
                     inherit_ral_models);
    endfunction
  endclass

  // Same sample() signatures as the covergroups intr_cg / intr_test_cg / intr_pins_cg of
  // cip_base_env_cov.sv:8-45. Never called: cfg.en_cov = 0 and scoreboard.cov = null in replay.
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

    // overridden by pattgen_scoreboard
    virtual task process_tl_access(tl_seq_item item, tl_channels_e channel, string ral_name);
      `uvm_fatal(`gfn, "this method is not supposed to be called directly!")
    endtask

    task process_tl_a_item(string ral_name, tl_seq_item item);
      if (!cfg.en_scb) return;
      process_tl_access(item, AddrChannel, ral_name);
    endtask

    task process_tl_d_item(string ral_name, tl_seq_item item);
      if (!cfg.en_scb) return;
      if (!item.is_write()) begin
        uvm_reg_map map = cfg.ral_models[ral_name].get_default_map().get_root_map();
        uvm_reg csr = map.get_reg_by_offset(item.a_addr);
        if (csr != null) begin
          dv_base_reg dv_reg;
          `downcast(dv_reg, csr)
          do_read_check(dv_reg, item);
        end
      end
      process_tl_access(item, DataChannel, ral_name);
    endtask

    // verbatim body of cip_base_scoreboard::do_read_check
    virtual function void do_read_check(dv_base_reg dv_reg, tl_seq_item item);
      uvm_reg_data_t pred_mask = dv_reg.get_predicted_mask();
      `DV_CHECK_EQ(dv_reg.get_mirrored_value() & pred_mask,
                   item.d_data & pred_mask,
                   $sformatf("Register read data for %0s (qualified by prediction mask %0h)",
                             dv_reg.get_full_name(),
                             pred_mask))
    endfunction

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
