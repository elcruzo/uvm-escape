// ENVIRONMENT STUB (SPI Host replay, both versions; +define+REPLAY_EG selects the 5f6c2406 differences): reduced stand-in for OpenTitan's cip_base_pkg
// (hw/dv/sv/cip_lib at d19cc6e4).
//
// The real cip_lib pulls in tl_agent, alert agents, push_pull agents, mem_model, sec_cm. This stub
// keeps the class names, parameter lists and the members that the ORIGINAL spi_host_env_cfg.sv and
// spi_host_scoreboard.sv reference, and it extends the ORIGINAL dv_base_env_cfg / dv_base_env_cov /
// dv_base_scoreboard (compiled verbatim).
//
// TL path. As in the original (cip_base_scoreboard.sv:12-14, 135-179), the scoreboard owns three
// analysis FIFOs (A items, D items, channel direction) and ONE thread per RAL model that takes a
// direction and then processes the item: process_tl_fifo and process_tl_a_item / process_tl_d_item
// below are the original bodies minus predict_tl_err (cfg.en_scb_tl_err_chk), the memory model
// (cfg.en_scb_mem_chk; SCENARIO.md Section 1.1: process_mem_read compares only RW memories, RXDATA
// is ro and TXDATA is wo) and the alert threads. do_read_check is verbatim. The single thread is
// kept because spi_host_scoreboard::update_configopts can block it (master :472-489).
// The testbench plays tl_monitor: it writes the items from a thread waiting on the clocking block
// of the bench clock, D before A, direction after item (tl_monitor.sv:119-139, 215).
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
    // members of the original referenced by spi_host_env_cfg / spi_host_scoreboard
    intr_vif intr_vif;
    uint     num_interrupts;
    string   list_of_alerts[] = {};
    `uvm_object_param_utils(cip_base_env_cfg #(RAL_T))
    `uvm_object_new

`ifdef REPLAY_EG
    virtual function void initialize(bit [BUS_AW-1:0] csr_base_addr = '1);
      super.initialize(csr_base_addr);
    endfunction
`else
    virtual function void initialize(bit inherit_ral_models = 1'b0);
      initialize_ral(bus_params_pkg::BUS_AW,
                     bus_params_pkg::BUS_DW,
                     bus_params_pkg::BUS_DBW,
                     inherit_ral_models);
    endfunction
`endif
  endclass

  // Never called: cfg.en_cov = 0 and scoreboard.cov = null in the replay.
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

    // one entry (the single RAL model), as tl_a_chan_fifos[ral_name] etc. of the original
    uvm_tlm_analysis_fifo #(tl_seq_item)   tl_a_chan_fifo;
    uvm_tlm_analysis_fifo #(tl_seq_item)   tl_d_chan_fifo;
    uvm_tlm_analysis_fifo #(tl_channels_e) tl_dir_fifo;

    `uvm_component_new

    virtual function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      tl_a_chan_fifo = new("tl_a_chan_fifo", this);
      tl_d_chan_fifo = new("tl_d_chan_fifo", this);
      tl_dir_fifo    = new("tl_dir_fifo", this);
    endfunction

    virtual task run_phase(uvm_phase phase);
      super.run_phase(phase);
      fork
        process_tl_fifo(RAL_T::type_name, tl_dir_fifo, tl_a_chan_fifo, tl_d_chan_fifo);
      join_none
    endtask

    // verbatim body of cip_base_scoreboard::process_tl_fifo (:152-179)
    task process_tl_fifo(string ral_name,
                         uvm_tlm_analysis_fifo #(tl_channels_e) dir_fifo,
                         uvm_tlm_analysis_fifo #(tl_seq_item) a_chan_fifo,
                         uvm_tlm_analysis_fifo #(tl_seq_item) d_chan_fifo);
      tl_channels_e dir;
      tl_seq_item   item;

      fork
        forever begin
          dir_fifo.get(dir);
          case (dir)
            AddrChannel: begin
              `DV_CHECK_FATAL(a_chan_fifo.try_get(item),
                              "dir_fifo pointed at A channel, but a_chan_fifo empty")
              process_tl_a_item(ral_name, item);
            end

            DataChannel: begin
              `DV_CHECK_FATAL(d_chan_fifo.try_get(item),
                              "dir_fifo pointed at D channel, but d_chan_fifo empty")
              process_tl_d_item(ral_name, item);
            end

            default: `uvm_fatal(`gfn, "Invalid entry in dir_fifo")
          endcase
        end
      join_none
    endtask

    // overridden by spi_host_scoreboard
    virtual task process_tl_access(tl_seq_item item, tl_channels_e channel, string ral_name);
      `uvm_fatal(`gfn, "this method is not supposed to be called directly!")
    endtask

    task process_tl_a_item(string ral_name, tl_seq_item item);
      if (!cfg.en_scb) return;
      process_tl_access(item, AddrChannel, ral_name);
    endtask

    task process_tl_d_item(string ral_name, tl_seq_item item);
      if (!cfg.en_scb) return;
`ifndef REPLAY_EG
      // generic read check, master only (cip_base_scoreboard.sv:213-222; absent at 5f6c2406)
      if (!item.is_write()) begin
        uvm_reg_map map = cfg.ral_models[ral_name].get_default_map().get_root_map();
        uvm_reg csr = map.get_reg_by_offset(item.a_addr);
        if (csr != null) begin
          dv_base_reg dv_reg;
          `downcast(dv_reg, csr)
          do_read_check(dv_reg, item);
        end
      end
`endif
      process_tl_access(item, DataChannel, ral_name);
    endtask

`ifndef REPLAY_EG
    // verbatim body of cip_base_scoreboard::do_read_check (:228-235)
    virtual function void do_read_check(dv_base_reg dv_reg, tl_seq_item item);
      uvm_reg_data_t pred_mask = dv_reg.get_predicted_mask();
      `DV_CHECK_EQ(dv_reg.get_mirrored_value() & pred_mask,
                   item.d_data & pred_mask,
                   $sformatf("Register read data for %0s (qualified by prediction mask %0h)",
                             dv_reg.get_full_name(),
                             pred_mask))
    endfunction
`endif
  endclass
endpackage
