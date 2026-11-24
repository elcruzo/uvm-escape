// Ground-truth replay testbench for OpenTitan SPI Host (scenario v1).
//
// Runs the ORIGINAL spi_agent (spi_monitor, spi_item, spi_agent_cfg, drivers, sequencer) and the
// ORIGINAL spi_host_scoreboard under the real UVM library on an externally supplied per-cycle
// trace. The testbench plays the roles of the DUT pins, dv/tb.sv, spi_host_env, tl_monitor and
// the virtual sequences. README.md Section 2 lists what is real and what is stubbed.
//
// 1. Input file (+trace=<path>, written by replay.py)
//      line 1:  eg cpol cpha fullcyc csnlead csntrail csnidle clkdiv n_pre n_rows n_actions
//      n_rows:  sck csb sio(hex) sd_o(hex) sd_en(hex) status(hex) flags(hex)
//               row r is trace line r - n_pre; rows 0 .. n_pre-1 are the preamble.
//               flags bit 0: cio_sck_en_o = cio_csb_en_o = 1; bit 1: reg2hw.configopts holds the
//               header values.
//      n_actions: row code a(hex) b(hex)       sorted by row; file order = execution order
//    Action codes (each is one TL item seen by tl_monitor at the clock edge that starts the row,
//    or one zero-time statement of the sequence):
//      0 A item, write CONFIGOPTS (header)      7 A item, write TXDATA  (a = data, b = mask)
//      1 A item, write CONTROL (a = value)      8 A item, write COMMAND (a = len, b = {dir,speed,csaat})
//      2 A item, write CSID = 0                 9 D item, read RXDATA   (a = d_data)
//      3 A item, write ERROR_ENABLE (a)        10 end of test
//      4 A item, write EVENT_ENABLE (a)        11 D item of the write whose A item had code a
//      5 A item, write INTR_ENABLE (a)         12 A item, read RXDATA
//      6 update_spi_agent_regs (sequence)      13 A item, read STATUS; 14 D item, read STATUS (a)
//
// 2. Pins. cio_sck_o, cio_csb_o, cio_sd_o, cio_sd_en_o, the enables and the resolved sio are flops
//    written with nonblocking assignments at posedge clk from the row, as the DUT outputs are
//    (sck_q, csb_q in spi_host_fsm.sv); csr_utils_pkg::replay_status is written in the same
//    statement group. The connections to spi_if and spi_passthrough_if are those of dv/tb.sv,
//    except the tri-state glue (README.md Section 2.2): spi_if.disconnect() and one continuous
//    assignment of the resolved 4-bit value to sio.
//
// 3. TL items are written into the scoreboard's FIFOs by one thread that waits on
//    clk_rst_if.cb, D before A (tl_monitor.sv:119-139). The scoreboard's own thread takes them in
//    the same time step. End of test: after the row with code 10 the cycle completes, one further
//    clock edge follows, then spi_host_scoreboard::check_phase is called.
`timescale 1ns/1ps
`include "prim_assert.sv"

module replay_tb;
  import uvm_pkg::*;
  import dv_utils_pkg::*;
  import tl_agent_pkg::*;
  import spi_agent_pkg::*;
  import spi_host_env_pkg::*;
  import spi_host_ral_pkg::*;
  `include "uvm_macros.svh"

  localparam int ResetCycles = 4;
`ifdef REPLAY_EG
  localparam int NumCS = spi_host_reg_pkg::NumCS;
`else
  localparam int NumCS = spi_host_env_cfg_pkg::SPI_HOST_NUM_CS;
`endif

  // ------------------------------------------------------------------------------------------
  // Clock and reset. Start-up as in the real bench (dv_base_vseq::apply_reset through
  // clk_rst_if): rst_n is X at time 0 and is driven low later. Verilator is 2-state; X is
  // represented by 1 (every reader of rst_n at time 0 behaves as with X: `if (!rst_n)` is not
  // taken, `@(rst_n)` fires on the later fall). Same construction as harness/replay.
  int   clk_period_ps = 10_000;
  logic clk = 1'b0;
  logic rst_n = 1'b1;
  bit   clk_running = 1'b0;
  bit   reset_done = 1'b0;
  always begin
    wait (clk_running);
    #((clk_period_ps / 2) * 1ps) clk = 1'b1;
    #((clk_period_ps - clk_period_ps / 2) * 1ps) clk = 1'b0;
  end
  initial begin
    #1;
    rst_n = 1'b0;
    #1;
    clk_running = 1'b1;
    repeat (ResetCycles) @(posedge clk);
    #1 rst_n = 1'b1;
    reset_done = 1'b1;
  end

  // ------------------------------------------------------------------------------------------
  // Stand-ins for the DUT outputs (names of dv/tb.sv)
  logic             cio_sck_o = 1'b0;
  logic             cio_sck_en_o = 1'b0;
  logic [NumCS-1:0] cio_csb_o = '1;
  logic [NumCS-1:0] cio_csb_en_o = '0;
  logic [3:0]       cio_sd_o = 4'h0;
  logic [3:0]       cio_sd_en_o = 4'h0;
  wire  [3:0]       cio_sd_i;
  logic [3:0]       sio_q = 4'hf;       // resolved level of sio (computed by replay.py)
  wire  [3:0]       sio;
  spi_device_pkg::passthrough_req_t passthrough_i;
  spi_device_pkg::passthrough_rsp_t passthrough_o;
`ifdef REPLAY_EG
  spi_host_reg_pkg::spi_host_reg2hw_configopts_mreg_t configopts = '0;
`else
  spi_host_reg_pkg::spi_host_reg2hw_configopts_reg_t  configopts = '0;
`endif
  wire rst_ni = rst_n;

  clk_rst_if          clk_rst_if (.clk(clk), .rst_n(rst_n));
  spi_if              spi_if (.rst_n(rst_n), .sio(sio));
  spi_passthrough_if  spi_passthrough_if (.rst_n(rst_n));
`ifndef REPLAY_EG
  spi_host_fsm_if     fast_prescaler_bound_if ();
`endif

  // dv/tb.sv master :86-101, eg :79-94 (verbatim)
  assign passthrough_i.passthrough_en = spi_passthrough_if.passthrough_en;
  assign passthrough_i.sck_en         = spi_passthrough_if.sck_en;
  assign passthrough_i.csb_en         = spi_passthrough_if.csb_en;
  assign passthrough_i.s_en           = spi_passthrough_if.s_en;
  assign passthrough_i.csb            = spi_passthrough_if.csb;
  assign passthrough_i.sck            = spi_passthrough_if.sck;

  assign passthrough_i.s                 = spi_passthrough_if.is;
  assign spi_passthrough_if.os           = passthrough_o.s;
  assign spi_passthrough_if.cio_sck_o    = cio_sck_o;
  assign spi_passthrough_if.cio_sck_en_o = cio_sck_en_o;
  assign spi_passthrough_if.cio_csb_o    = cio_csb_o;
  assign spi_passthrough_if.cio_csb_en_o = cio_csb_en_o;
  assign spi_passthrough_if.cio_sd_en_o  = cio_sd_en_o;
  assign spi_passthrough_if.cio_sd_o     = cio_sd_o;

  // spi_host.sv: assign passthrough_o.s = cio_sd_i;
  assign passthrough_o.s = cio_sd_i;

  // Tri-state glue of dv/tb.sv (master :101-111) replaced: Verilator 5.050 rejects the pull-up
  // strengths and mis-resolves the inout (INTERFACE_CHECKER.md Section 6.2, K9, K10). The
  // interface's own driver is disconnected and the resolved value is assigned.
  //   original: assign spi_if.sck = (cio_sck_en_o) ? cio_sck_o : 1'bz;
  //   replay  : the Z of a disabled SCK is replaced by cio_sck_o (0 before the first command).
  assign spi_if.sck = cio_sck_o;
  assign sio        = sio_q;
  assign cio_sd_i   = sio;     // tb.sv: cio_sd_i = si_pulldown = sio (passthrough_en = 0)

  // dv/tb.sv master :114-120 (verbatim for i < NumCS; master ties the remaining lines to 1).
  // earlgrey leaves spi_if.csb[CSB_WIDTH-1:NumCS] undriven (X); here they are 1. The readers of
  // the slice behave with 1 as with X, except spi_monitor::monitor_ready_to_end (:417-423), whose
  // ok_to_end stays 0 in the bench; the replay does not use that watchdog (README.md Section 7;
  // AUDIT_01.md Section 4). The end of test of the real earlgrey bench is recorded as open.
  for (genvar i = 0; i < spi_agent_pkg::CSB_WIDTH; i++) begin : gen_drive_csb
    if (i < NumCS) begin : gen_dut_csb
      assign spi_if.csb[i] = cio_csb_en_o[i] ? cio_csb_o[i] : 1'b1;
    end else begin : gen_unused_csb
      assign spi_if.csb[i] = 1'b1;
    end
  end

  // ------------------------------------------------------------------------------------------
  // Checks of the bench outside the agent and the scoreboard, compiled from the original sources.
  // (a) Bound SVA (dv/sva/spi_host_bind.sv: bind spi_host spi_host_data_stable_sva ...), same
  //     port connections as the bind.
`ifndef REPLAY_NO_SVA
`ifdef REPLAY_EG
  spi_host_data_stable_sva spi_host_data_stable_assert (.*);
`else
  spi_host_data_stable_sva #(
    .NumCS(NumCS)
  ) spi_host_data_stable_assert (
    .rst_ni,
    .cio_sck_o,
    .cio_csb_o,
    .cio_sd_i,
    .cio_sd_en_o,
    .configopts(configopts),
    .passthrough_i
  );
`endif
  // Control instances (NOT part of the verdict): the same original checker module, connected so
  // that the property is live. master: rst_ni tied low, which removes the effect of
  // `disable iff (rst_ni)`. earlgrey: clocked by cio_sck_o instead of the undriven net.
  wire ctl_neg_en = !(&cio_csb_o) & (configopts.cpha.q ^ configopts.cpol.q);
  wire ctl_pos_en = !(&cio_csb_o) & !ctl_neg_en;
  whole_cycle_data_stable_signal_checker #(.VECTOR_WIDTH(4)) sva_control_sd_i (
`ifdef REPLAY_EG
    .rst_ni (rst_ni),
`else
    .rst_ni (1'b0),
`endif
    .sck_o (cio_sck_o), .csb_o (&cio_csb_o), .signal2check_i (cio_sd_i),
    .sampled_negedge_enable (ctl_neg_en), .sampled_posedge_enable (ctl_pos_en),
    .passthrough_en (passthrough_i.passthrough_en));
  whole_cycle_data_stable_signal_checker #(.VECTOR_WIDTH(4)) sva_control_sd_en (
`ifdef REPLAY_EG
    .rst_ni (rst_ni),
`else
    .rst_ni (1'b0),
`endif
    .sck_o (cio_sck_o), .csb_o (&cio_csb_o), .signal2check_i (cio_sd_en_o),
    .sampled_negedge_enable (ctl_neg_en), .sampled_posedge_enable (ctl_pos_en),
    .passthrough_en (passthrough_i.passthrough_en));
`endif
  // Activity of the clock net of the bound checker (HYPOTHESES.md H-11b): number of value changes
  // of the `sck_o` port of the first checker instance inside the bound module.
  int sva_clk_changes = 0;
`ifndef REPLAY_NO_SVA
  always @(spi_host_data_stable_assert.u_sva_cio_sd_i_whole_cycle_data_stable_check.sck_o)
    sva_clk_changes++;
`endif
  // (b) The assertions of dv/tb.sv (extract generated by gen_replicas.py). prim_assert.sv selects
  //     the dummy macros under Verilator; the standard macros are selected here instead.
`ifndef REPLAY_NO_TB_ASSERT
  `undef ASSERT
  `define ASSERT(__name, __prop, __clk = `ASSERT_DEFAULT_CLK, __rst = `ASSERT_DEFAULT_RST) \
    __name: assert property (@(posedge __clk) disable iff ((__rst) !== '0) (__prop))       \
      else begin                                                                           \
        `ASSERT_ERROR(__name)                                                              \
      end
  `include "tb_asserts.svh"
`endif

  // ------------------------------------------------------------------------------------------
  // Trace storage
  int unsigned h_eg, h_cpol, h_cpha, h_fullcyc, h_csnlead, h_csntrail, h_csnidle, h_clkdiv;
  int n_pre, n_rows, n_actions;
  bit        r_sck[$], r_csb[$];
  bit [3:0]  r_sio[$], r_sdo[$], r_sden[$], r_flags[$];
  bit [31:0] r_status[$];
  int        act_row[$], act_code[$];
  bit [31:0] act_a[$], act_b[$];
  int        act_ptr = 0;

  task automatic read_trace(string path);
    int fd, r;
    int unsigned a, b, c, d, e, f, g;
    int l, cd;
    fd = $fopen(path, "r");
    if (fd == 0) begin
      $display("REPLAY_ERROR cannot open %s", path);
      $finish;
    end
    r = $fscanf(fd, "%d %d %d %d %d %d %d %d %d %d %d\n", h_eg, h_cpol, h_cpha, h_fullcyc, h_csnlead,
                h_csntrail, h_csnidle, h_clkdiv, n_pre, n_rows, n_actions);
    if (r != 11) begin
      $display("REPLAY_ERROR bad header (%0d fields)", r);
      $finish;
    end
    for (int i = 0; i < n_rows; i++) begin
      r = $fscanf(fd, "%d %d %h %h %h %h %h\n", a, b, c, d, e, f, g);
      if (r != 7) begin
        $display("REPLAY_ERROR bad row %0d", i);
        $finish;
      end
      r_sck.push_back(a[0]); r_csb.push_back(b[0]); r_sio.push_back(c[3:0]); r_sdo.push_back(d[3:0]);
      r_sden.push_back(e[3:0]); r_status.push_back(f); r_flags.push_back(g[3:0]);
    end
    for (int i = 0; i < n_actions; i++) begin
      r = $fscanf(fd, "%d %d %h %h\n", l, cd, a, b);
      if (r != 4 || (i > 0 && l < act_row[i-1])) begin
        $display("REPLAY_ERROR bad action %0d", i);
        $finish;
      end
      act_row.push_back(l); act_code.push_back(cd); act_a.push_back(a); act_b.push_back(b);
    end
    $fclose(fd);
  endtask

  // ------------------------------------------------------------------------------------------
  // Pin driver. row_drv: row driven at the next edge. row_now: row on the pins (-1 before).
  //
  // Default (the engine): sck, csb and sio are written by nonblocking assignments of one clock
  // edge and change in one NBA region. +pin_order=<rs><rc><ri> (three digits 0..2: the rank of
  // sck, csb, sio) is the RACE CONTROL of SETTLED.md Section 6: the pins of rank 0 change in the
  // NBA region of the clock edge; every process woken by them runs to its next suspension; then
  // the pins of rank 1 change (next NBA region of the same time step), then those of rank 2. All
  // changes remain inside the time step of the clock edge and before its Observed region. In the
  // bench the three pins reach spi_if through separate continuous assignments (dv/tb.sv master
  // :104, :108, :116-118), whose order relative to the woken processes IEEE 1800-2017 leaves open;
  // each rank assignment is one such order.
  bit driving = 1'b0;
  int rk_sck = 0, rk_csb = 0, rk_sio = 0;
  bit stg1 = 1'b0, stg2 = 1'b0;
  int row_drv = 0;
  int row_now = -1;
  task automatic drive_pins(int rank, int row);
    if (rk_sck == rank) cio_sck_o <= r_sck[row];
    if (rk_csb == rank) cio_csb_o <= {NumCS{1'b1}} & {{(NumCS-1){1'b1}}, r_csb[row]};
    if (rk_sio == rank) sio_q     <= r_sio[row];
  endtask
  always @(posedge clk) begin
    if (driving && row_drv < n_rows) begin
      drive_pins(0, row_drv);
      cio_sd_o     <= r_sdo[row_drv];
      cio_sd_en_o  <= r_sden[row_drv];
      cio_sck_en_o <= r_flags[row_drv][0];
      cio_csb_en_o <= {NumCS{r_flags[row_drv][0]}};
      if (r_flags[row_drv][1]) begin
        configopts.cpol.q     <= h_cpol[0];
        configopts.cpha.q     <= h_cpha[0];
        configopts.fullcyc.q  <= h_fullcyc[0];
        configopts.csnlead.q  <= h_csnlead[3:0];
        configopts.csntrail.q <= h_csntrail[3:0];
        configopts.csnidle.q  <= h_csnidle[3:0];
        configopts.clkdiv.q   <= h_clkdiv[15:0];
      end
      csr_utils_pkg::replay_status <= r_status[row_drv];
      row_now <= row_drv;
      row_drv <= row_drv + 1;
      stg1    <= ~stg1;
    end
  end
  always @(stg1) begin   // row_now already holds the row of this clock edge
    drive_pins(1, row_now);
    stg2 <= ~stg2;
  end
  always @(stg2) drive_pins(2, row_now);

  int sck_changes = 0;
  always @(cio_sck_o) sck_changes++;

  // State at the first checker report (see verdict_catcher.cont).
  bit frozen = 0;
  int frz_items = 0, frz_left = 0, frz_row = 0;

  // ------------------------------------------------------------------------------------------
  // Observers. They never change severity or action.
  //
  // item_logger: additional subscriber on the monitor's plain_sampling_analysis_port. The item is
  // the live object the monitor keeps pushing samples into and the scoreboard pops from.
  class item_logger extends uvm_subscriber #(spi_item);
    `uvm_component_utils(item_logger)
    spi_item items[$];
    int      cyc[$];
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
    function void write(spi_item t);
      if (frozen) return;
      $display("ITEM idx=%0d cycle=%0d", items.size(), row_now - n_pre);
      items.push_back(t);
      cyc.push_back(row_now - n_pre);
    endfunction
  endclass

  // verdict_catcher: records every report. INFO messages are hidden unless +replay_verbose.
  // Components (README.md Section 4.2):
  //   scb        client or id env.scoreboard
  //   agent      client or id env.m_spi_agent.*        (monitor checks, C2)
  //   spi_if     id "spi_if"                           (interface check, C3)
  //   sva        id *_SAME_VALUE_CHECK_P from instance spi_host_data_stable_assert   (C11)
  //   tb_assert  id "ASSERT FAILED"                    (dv/tb.sv assertions, C12)
  //   sva_control id *_SAME_VALUE_CHECK_P from the control instances (not part of the verdict)
  class verdict_catcher extends uvm_report_catcher;
    int n_tx_bytes = 0, n_rx_words_ok = 0, n_rx_bytes_bad = 0, n_tx_mismatch = 0, n_rx_mismatch = 0;
    int n_err[string];
    int n_other_err = 0;
    int n_ctl = 0;
    bit verbose = 0;
    // The real bench ends at the first uvm_error or uvm_fatal (max_quit_count = 1,
    // dv_base_test.sv:14, 115-116). At the first checker report the counters and the items are
    // frozen and the run is finished; +replay_continue keeps the earlier behaviour (diagnostics:
    // everything after the first report does not exist in the bench).
    bit cont = 0;
    function new(string name = "verdict_catcher");
      super.new(name);
      n_err["scb"] = 0; n_err["agent"] = 0; n_err["spi_if"] = 0; n_err["sva"] = 0; n_err["tb_assert"] = 0;
    endfunction
    function action_e catch();
      string m, who, oneline, comp, id;
      m = get_message();
      id = get_id();
      while (m.len() > 0 && (m[0] == "\n" || m[0] == " ")) m = m.substr(1, m.len() - 1);
      who = get_client() == null ? "" : get_client().get_full_name();
      if (frozen) return CAUGHT;
      oneline = m;
      foreach (oneline[i]) if (oneline[i] == "\n" || oneline[i] == "\t") oneline[i] = " ";
      if (get_severity() == UVM_INFO || get_severity() == UVM_WARNING) begin
        if (str_has(who, "env.scoreboard")) begin
          // spi_host_scoreboard.sv master :290, eg :177 (one per byte taken from the monitor)
          if (str_has(m, "Extracted byte-> host")) begin
            n_tx_bytes++;
            $display("BYTE cycle=%0d %s", row_now - n_pre, oneline);
          end
          // master :234, eg :121 (one per RXDATA word compared without mismatch)
          if (str_has(m, "successfully compared read transaction")) n_rx_words_ok++;
        end
        return (verbose || get_severity() == UVM_WARNING) ? THROW : CAUGHT;
      end
      if (str_has(who, "env.scoreboard") || str_has(id, "env.scoreboard")) begin
        comp = "scb";
        if (str_has(m, "WRITE: actual data did not match")) n_tx_mismatch++;
        if (str_has(m, "READ:  SPI bus data")) begin
          n_rx_mismatch++;
          // bytes compared in this word = entries "[k]" in the message
          for (int i = 0; i + 1 < m.len(); i++) if (m[i] == "[" && m[i+1] != "%") n_rx_bytes_bad++;
        end
      end else if (str_has(who, "env.m_spi_agent") || str_has(id, "env.m_spi_agent")) comp = "agent";
      else if (id == "spi_if") comp = "spi_if";
      else if (str_has(id, "_SAME_VALUE_CHECK_P")) comp = str_has(m, "sva_control") ? "sva_control" : "sva";
      else if (id == "ASSERT FAILED") comp = "tb_assert";
      else comp = "";
      if (comp == "sva_control") begin
        n_ctl++;
        if (n_ctl <= 4)
          $display("CONTROL_REPORT cycle=%0d id=%s msg=%s", row_now - n_pre, id, oneline);
        return CAUGHT;
      end
      if (comp != "") begin
        n_err[comp]++;
        $display("CHECKER_REPORT comp=%s cycle=%0d sev=%s id=%s file=%s:%0d msg=%s", comp, row_now - n_pre,
                 get_severity() == UVM_FATAL ? "FATAL" : "ERROR", id, basename(get_fname()),
                 get_line(), oneline);
        if (!cont) begin
          freeze();
          $finish;
        end
      end else begin
        n_other_err++;
        $display("HARNESS_REPORT cycle=%0d id=%s client=%s msg=%s", row_now - n_pre, id, who, oneline);
      end
      return THROW;
    endfunction
    static function bit str_has(string s, string sub);
      for (int i = 0; i + sub.len() <= s.len(); i++)
        if (s.substr(i, i + sub.len() - 1) == sub) return 1;
      return 0;
    endfunction
    static function string basename(string s);
      int k = -1;
      foreach (s[i]) if (s[i] == "/") k = i;
      return s.substr(k + 1, s.len() - 1);
    endfunction
  endclass

  // ------------------------------------------------------------------------------------------
  // Environment: plays the role of spi_host_env (dv/env/spi_host_env.sv), cip_base_env and
  // dv_base_env. The create / config_db / connect statements are those of the originals.
  class replay_env extends uvm_env;
    `uvm_component_utils(replay_env)
    spi_host_env_cfg    cfg;
    spi_host_scoreboard scoreboard;
    spi_agent           m_spi_agent;
    item_logger         logger;
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      // as dv_base_env::build_phase
      scoreboard = spi_host_scoreboard::type_id::create("scoreboard", this);
      scoreboard.cfg = cfg;
      scoreboard.cov = null;
      // as spi_host_env::build_phase
      m_spi_agent = spi_agent::type_id::create("m_spi_agent", this);
      uvm_config_db#(spi_agent_cfg)::set(this, "m_spi_agent*", "cfg", cfg.m_spi_agent_cfg);
      cfg.m_spi_agent_cfg.en_cov = cfg.en_cov;
      if (!uvm_config_db#(virtual spi_passthrough_if)::get(this, "",
         "spi_passthrough_vif", cfg.spi_passthrough_vif)) begin
        `uvm_fatal(get_full_name(), "failed to get spi_passthrough_if from uvm_config_db")
      end
`ifndef REPLAY_EG
      if (!uvm_config_db#(virtual spi_host_fsm_if)::get(this, "", "fast_prescaler_bound_if",
                                                        cfg.force_spi_fsm_vif))
        `uvm_fatal(`gfn, "failed to get fast_prescaler_bound_if from uvm_config_db")
`endif
      logger = item_logger::type_id::create("logger", this);
    endfunction
    function void connect_phase(uvm_phase phase);
      super.connect_phase(phase);
      // as spi_host_env::connect_phase
      if (cfg.en_scb) begin
        cfg.m_spi_agent_cfg.enable_plain_sampling = 1;
        m_spi_agent.monitor.plain_sampling_analysis_port.connect(
                                                        scoreboard.plain_data_fifo.analysis_export);
      end
      m_spi_agent.monitor.plain_sampling_analysis_port.connect(logger.analysis_export);
    endfunction
  endclass

  function automatic void freeze();
    frozen = 1;
    frz_row = row_now;
    if (env != null && env.logger != null) begin
      frz_items = env.logger.items.size();
      foreach (env.logger.items[i]) begin
        $display("ITEM_END idx=%0d cycle=%0d left=%0d", i, env.logger.cyc[i],
                 env.logger.items[i].plain_data_q.size());
        frz_left += env.logger.items[i].plain_data_q.size();
      end
    end
  endfunction

  spi_host_env_cfg env_cfg;
  replay_env       env;
  verdict_catcher  catcher;
  bit              finished = 0;
  bit              start_driving = 0;
  int              eot_row = -1;

  // ------------------------------------------------------------------------------------------
  // TL items
  int row_cb = -1;            // row whose clock edge the TL thread has processed
  tl_seq_item wr_item[int];   // A items of writes by action code, for their D items

  function automatic tl_seq_item mk_item(bit [31:0] addr, bit [31:0] data, bit [3:0] mask, bit [2:0] opcode,
                                         bit [31:0] d_data = '0);
    tl_seq_item item = tl_seq_item::type_id::create("replay_tl_item");
    item.a_addr   = addr;
    item.a_data   = data;
    item.a_mask   = mask;
    item.a_opcode = opcode;
    item.d_data   = d_data;
    return item;
  endfunction

  // as tl_monitor: a_chan_port.write(item); channel_dir_port.write(AddrChannel)
  function automatic void put_a(tl_seq_item item);
    env.scoreboard.tl_a_chan_fifo.analysis_export.write(item);
    env.scoreboard.tl_dir_fifo.analysis_export.write(AddrChannel);
  endfunction
  function automatic void put_d(tl_seq_item item);
    env.scoreboard.tl_d_chan_fifo.analysis_export.write(item);
    env.scoreboard.tl_dir_fifo.analysis_export.write(DataChannel);
  endfunction

  function automatic bit [31:0] configopts_value();
    return {h_cpol[0], h_cpha[0], h_fullcyc[0], 1'b0, h_csnlead[3:0], h_csntrail[3:0], h_csnidle[3:0],
            h_clkdiv[15:0]};
  endfunction

  function automatic bit [31:0] command_value(bit [31:0] len, bit [31:0] b);
    spi_host_reg_block ral = env_cfg.ral;
    uvm_reg_data_t v = 0;
    v = v | (uvm_reg_data_t'(len) << ral.command.len.get_lsb_pos());
    v = v | (uvm_reg_data_t'(b[4:3]) << ral.command.direction.get_lsb_pos());
    v = v | (uvm_reg_data_t'(b[2:1]) << ral.command.speed.get_lsb_pos());
    v = v | (uvm_reg_data_t'(b[0]) << ral.command.csaat.get_lsb_pos());
    return v[31:0];
  endfunction

  // spi_host_base_vseq::update_spi_agent_regs (master :485-497, eg :352-363)
  function automatic void update_spi_agent_regs();
    for (int i = 0; i < NumCS; i++) begin
      env_cfg.m_spi_agent_cfg.sck_polarity[i] = h_cpol[0];
      env_cfg.m_spi_agent_cfg.sck_phase[i]    = h_cpha[0];
      env_cfg.m_spi_agent_cfg.full_cyc[i]     = h_fullcyc[0];
      env_cfg.m_spi_agent_cfg.csn_lead[i]     = h_csnlead[3:0];
    end
    env_cfg.m_spi_agent_cfg.csid            = 0;
    env_cfg.m_spi_agent_cfg.spi_mode        = Standard;
    env_cfg.m_spi_agent_cfg.decode_commands = 1'b1;
  endfunction

  function automatic void do_action(int code, bit [31:0] a, bit [31:0] b);
    spi_host_reg_block ral = env_cfg.ral;
    tl_seq_item item;
    case (code)
`ifdef REPLAY_EG
      0: item = mk_item(ral.configopts[0].get_address(), configopts_value(), '1, PutFullData);
`else
      0: item = mk_item(ral.configopts.get_address(), configopts_value(), '1, PutFullData);
`endif
      1: item = mk_item(ral.control.get_address(), a, '1, PutFullData);
      2: item = mk_item(ral.csid.get_address(), 0, '1, PutFullData);
      3: item = mk_item(ral.error_enable.get_address(), a, '1, PutFullData);
      4: item = mk_item(ral.event_enable.get_address(), a, '1, PutFullData);
      5: item = mk_item(ral.intr_enable.get_address(), a, '1, PutFullData);
      6: update_spi_agent_regs();
      7: item = mk_item(ral.default_map.get_base_addr() + spi_host_reg_pkg::SPI_HOST_TXDATA_OFFSET, a, b[3:0],
                        b[3:0] == 4'hf ? PutFullData : PutPartialData);
      8: item = mk_item(ral.command.get_address(), command_value(a, b), '1, PutFullData);
      9: put_d(mk_item(ral.default_map.get_base_addr() + spi_host_reg_pkg::SPI_HOST_RXDATA_OFFSET, 0, '1, Get, a));
      10: eot_row = row_cb;
      11: if (wr_item.exists(int'(a))) put_d(wr_item[int'(a)]);
      12: put_a(mk_item(ral.default_map.get_base_addr() + spi_host_reg_pkg::SPI_HOST_RXDATA_OFFSET, 0, '1, Get));
      13: put_a(mk_item(ral.status.get_address(), 0, '1, Get));
      14: put_d(mk_item(ral.status.get_address(), 0, '1, Get, a));
      default: begin
        $display("REPLAY_ERROR unknown action code %0d", code);
        $finish;
      end
    endcase
    if (code inside {0, 1, 2, 3, 4, 5, 7, 8}) begin
      wr_item[code] = item;
      put_a(item);
    end
  endfunction

  // The thread that plays tl_monitor and the zero-time statements of the sequence.
  task automatic tl_monitor_thread();
    forever begin
      @(clk_rst_if.cb);
      if (!driving) continue;
      row_cb++;
      if (row_cb >= n_rows) break;
      while (act_ptr < act_row.size() && act_row[act_ptr] == row_cb) begin
        do_action(act_code[act_ptr], act_a[act_ptr], act_b[act_ptr]);
        act_ptr++;
      end
      if (eot_row >= 0) break;
    end
  endtask

  // alignment check of the two row counters, mid-cycle
  always @(negedge clk) begin
    if (driving && row_now >= 0 && row_cb != row_now && !finished && row_cb < n_rows && eot_row < 0) begin
      $display("REPLAY_ERROR pin driver and TL thread misaligned: row_now=%0d row_cb=%0d", row_now, row_cb);
      $finish;
    end
  end

  task automatic drive_trace();
    wait (reset_done);
    repeat (2) @(posedge clk);
    #1;
    driving = 1'b1;
    fork
      tl_monitor_thread();
    join_none
    wait (eot_row >= 0 || row_cb >= n_rows - 1 && row_now == n_rows - 1);
    // the cycle of the last row completes; one further edge lets pending activity that ends on
    // that edge run. The pins keep their values.
    @(posedge clk);
    @(posedge clk);
    #1;
    finished = 1;
    end_of_replay();
  endtask

  function automatic void end_of_replay();
    // End-of-test checks of the real flow: spi_host_scoreboard::check_phase (C10).
    env.scoreboard.check_phase(uvm_check_phase::get());
    $finish;
  endfunction

  initial begin
    wait (start_driving);
    drive_trace();
  end

  final begin
    string v;
    int n_left = 0, n_items = 0, n_chk = 0;
    if (frozen) begin
      n_items = frz_items; n_left = frz_left;
    end else if (env != null && env.logger != null) begin
      n_items = env.logger.items.size();
      foreach (env.logger.items[i]) begin
        $display("ITEM_END idx=%0d cycle=%0d left=%0d", i, env.logger.cyc[i],
                 env.logger.items[i].plain_data_q.size());
        n_left += env.logger.items[i].plain_data_q.size();
      end
    end
    if (catcher != null) foreach (catcher.n_err[k]) n_chk += catcher.n_err[k];
    if (catcher == null) v = "HARNESS_ERROR";
    else if (n_chk > 0) v = "REJECT";
    else if (catcher.n_other_err > 0 || !finished) v = "HARNESS_ERROR";
    else v = "ACCEPT";
    $display("SVA_INFO sva_clk_changes=%0d sck_changes=%0d", sva_clk_changes, sck_changes);
    $display("TIMEUNIT_PROBE realtime_ps=%0d pkg_time=%0d", $realtime * 1000, csr_utils_pkg::replay_time());
    if (catcher != null)
      $display("COMPONENTS scb=%0d agent=%0d spi_if=%0d sva=%0d tb_assert=%0d sva_control=%0d",
               catcher.n_err["scb"], catcher.n_err["agent"], catcher.n_err["spi_if"], catcher.n_err["sva"],
               catcher.n_err["tb_assert"], catcher.n_ctl);
    $display("VERDICT %s n_items=%0d n_compared=%0d n_matched=%0d n_ignored=%0d n_tx_bytes=%0d n_rx_bytes=%0d n_checker_err=%0d n_harness_err=%0d last_cycle=%0d completed=%0d n_backdoor=%0d",
             v, n_items,
             catcher == null ? 0 : catcher.n_tx_bytes + 4 * catcher.n_rx_words_ok + catcher.n_rx_bytes_bad,
             catcher == null ? 0 : catcher.n_tx_bytes - catcher.n_tx_mismatch + 4 * catcher.n_rx_words_ok +
                                   catcher.n_rx_bytes_bad - catcher.n_rx_mismatch,
             n_left,
             catcher == null ? 0 : catcher.n_tx_bytes,
             catcher == null ? 0 : 4 * catcher.n_rx_words_ok + catcher.n_rx_bytes_bad,
             n_chk, catcher == null ? 0 : catcher.n_other_err, (frozen ? frz_row : row_now) - n_pre, finished,
             csr_utils_pkg::replay_n_backdoor);
    $display("STOPPED %0d", frozen);
  end

  // ------------------------------------------------------------------------------------------
  class replay_test extends uvm_test;
    `uvm_component_utils(replay_test)
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      env_cfg = spi_host_env_cfg::type_id::create("cfg");
      env_cfg.initialize();
      env_cfg.en_cov = 0;
      void'($value$plusargs("en_scb=%0b", env_cfg.en_scb));   // dv_base_test.sv:79
      env_cfg.clk_rst_vif = clk_rst_if;
      // dv_base_env::build_phase: cfg.clk_rst_vif.set_freq_mhz(cfg.clk_freq_mhz)
      clk_rst_if.clk_period_ps = clk_period_ps;
      clk_rst_if.clk_freq_mhz  = 1000_000.0 / clk_period_ps;
      // spi_host_base_vseq::pre_start (master :133, eg :124)
      env_cfg.m_spi_agent_cfg.en_monitor_checks = env_cfg.en_scb;
      env = replay_env::type_id::create("env", this);
      env.cfg = env_cfg;
    endfunction
    function void end_of_elaboration_phase(uvm_phase phase);
      // The scoreboard's per-byte and per-word messages are UVM_DEBUG; the catcher counts them.
      // Verbosity does not affect checking.
      env.scoreboard.set_report_verbosity_level(UVM_DEBUG);
      if ($test$plusargs("replay_debug")) env.set_report_verbosity_level_hier(UVM_DEBUG);
    endfunction
    task run_phase(uvm_phase phase);
      phase.raise_objection(this);
      start_driving = 1'b1;
      wait (finished);
      phase.drop_objection(this);
    endtask
  endclass

  string trace_path;
  initial begin
    if (!$value$plusargs("trace=%s", trace_path)) begin
      $display("REPLAY_ERROR missing +trace=<file>");
      $finish;
    end
    void'($value$plusargs("clk_period_ps=%d", clk_period_ps));
    read_trace(trace_path);
    begin
      int po = 0;
      if ($value$plusargs("pin_order=%d", po)) begin
        rk_sck = po / 100; rk_csb = (po / 10) % 10; rk_sio = po % 10;
        if (rk_sck > 2 || rk_csb > 2 || rk_sio > 2) begin
          $display("REPLAY_ERROR bad +pin_order");
          $finish;
        end
      end
    end
    catcher = new();
    catcher.verbose = $test$plusargs("replay_verbose");
    catcher.cont = $test$plusargs("replay_continue");
    uvm_report_cb::add(null, catcher);
    // as dv/tb.sv (master :130-139); the interface's own sio driver is disconnected (Section 2)
    spi_if.disconnect();
    uvm_config_db#(virtual spi_passthrough_if)::set(null, "*.env", "spi_passthrough_vif",
                                                 spi_passthrough_if);
    uvm_config_db#(virtual spi_if)::set(null, "*.env.m_spi_agent*", "vif", spi_if);
`ifndef REPLAY_EG
    uvm_config_db#(virtual spi_host_fsm_if)::set(null, "*.env", "fast_prescaler_bound_if",
                                                 fast_prescaler_bound_if);
`endif
    $timeformat(-12, 0, " ps", 12);
    run_test("replay_test");
  end
endmodule
