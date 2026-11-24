// Wraps the real, unmodified OpenTitan pattgen_core behind the harness/pattgen/INTERFACE.md
// scenario. Channel 0 only; every channel-1 register field is held at its reset value 0.
//
// 1. Structure
//    pattgen_core (with pattgen_chan x2 and prim_intr_hw x2) is instantiated unchanged. Every
//    channel-0 register field that pattgen_core reads is an instance of the real prim_subreg with
//    the parameters used by pattgen_reg_top.sv (line numbers: master file):
//      INTR_STATE.done_ch0  W1C :189-213 (de/d from hw2reg)   INTR_ENABLE.done_ch0 RW :247-271
//      CTRL.enable_ch0 :394, polarity_ch0 :450, inactive_level_pcl_ch0 :506,
//      inactive_level_pda_ch0 :534, PREDIV_CH0 :619, DATA_CH0_0 :678, DATA_CH0_1 :708,
//      SIZE.len_ch0 :798, SIZE.reps_ch0 :826   (all RW, RESVAL 0)
//    INTR_TEST is hwext (prim_subreg_ext, :308-321): q and qe are combinational during a write
//    cycle only; the scenario never writes it, so q = qe = 0.
//
// 2. Write timing (verified in pattgen_reg_top.sv, not assumed)
//    PATTGEN has one clock; pattgen_reg_top contains no prim_reg_cdc. A TL-UL write whose A-channel
//    handshake occurs in cycle t asserts reg_we (tlul_adapter_reg.sv:152-158) and <reg>_we
//    (pattgen_reg_top.sv:947-1002) combinationally in cycle t; prim_subreg.q is a flop
//    (prim_subreg.sv:58-65) and carries the new value from cycle t+1. pattgen_core reads only .q of
//    these fields; every .qe output is left unconnected in pattgen_reg_top (":208 .qe ()" etc.), so
//    no write strobe reaches the core. The wrapper therefore pulses prim_subreg.we for one cycle
//    (cycle t) and the value is visible to pattgen_core from line t+1.
//
// 3. Write order (pattgen_base_vseq.sv; M = master line, E = earlgrey_1.0.0 line)
//      we in cycle  register                               source
//      0            INTR_ENABLE = all ones                 body M:134, initialize_dut E:77
//      2            SIZE (len_ch0, reps_ch0)               setup_pattgen_channel M:218, E:110-112
//      4            PREDIV_CH0                             M:219, E:113
//      6            DATA_CH0_0                             M:220 (write_data_for_channel M:190-196), E:114
//      8            DATA_CH0_1                             M:220, E:115
//      10           CTRL (polarity, inactive levels; enable_ch0 still 0)   M:221-224, E:116-120
//      en_at-1      CTRL (enable_ch0 = 1), csr_update      start_pattgen_channels M:253, E:175
//      [read INTR_STATE until done_ch0 = 1: no state change in the design]    M:269, E:192
//      D+clr_lag-1  INTR_STATE (W1C done_ch0)              clear_interrupts M:304/414-417, E:223/325-337
//      D+dis_lag-1  CTRL (enable_ch0 = 0), csr_update      control_channels(Disable) M:306, E:224
//    D is the first line with INTR_STATE.done_ch0 = 1. clr_lag = 0 / dis_lag = 0 omit the write.
//    csr_update(ral.ctrl) writes the whole register, so all six channel-0 CTRL fields receive we
//    on each of the three CTRL writes; the polarity and inactive-level data are identical on all.
//    Consecutive writes are two cycles apart: tlul_adapter_reg holds a_ready low while a response
//    is outstanding (tlul_adapter_reg.sv:170-172, :231), so two is the minimum the bus allows.
//    The real bench is slower (random a_valid/d_ready delays, interleaved reads); only the order
//    and the three free times matter to pattgen_core, because the channel latches its
//    configuration on every cycle in which enable is 0 (pattgen_chan.sv:59-66).
//
// 4. Facts about the regression that this wrapper does not enforce
//    a. master update_ctrl_for_channel looks up "inactive_level_pcl_ch%0d" for both the pcl and
//       the pda field (pattgen_base_vseq.sv M:172-173): the master sequence never writes
//       INACTIVE_LEVEL_PDA and writes the pda argument into INACTIVE_LEVEL_PCL.
//    b. In both versions the inactive levels are constrained to 0 (pattgen_channel_cfg.sv:22-25)
//       except in pattgen_inactive_level_vseq, which sets cfg.en_scb = 0. A non-zero inactive
//       level with the scoreboard enabled is outside the regression.
//    c. Lower bounds from the bus protocol (by reading): clr_lag >= 3, dis_lag >= clr_lag + 2.
//
// 5. Observed signals. enable, intr_done, pcl, pda are wrapper outputs; no hierarchical reference
//    is used, so the sv2v translation exports the same four signals (check_sv2v.py).
`ifdef PATTGEN_EG
  `define PG_REINIT
`else
  `define PG_REINIT .reinit_i(1'b0),
`endif
`define PG_SUBREG(NAME, W, ACC, WE, WD, DE, D, Q) \
  prim_subreg #(.DW(W), .SwAccess(prim_subreg_pkg::ACC), .RESVAL('0), .Mubi(1'b0)) NAME ( \
    .clk_i(clk), .rst_ni(rst_n), `PG_REINIT \
    .we(WE), .wd(WD), .de(DE), .d(D), .qe(), .q(Q), .ds(), .qs());

module pattgen_rtl_wrap
  import pattgen_reg_pkg::*;
(
  input  logic        clk,
  input  logic        rst_n,
  // static configuration (INTERFACE.md Section 2)
  input  logic [31:0] prediv,
  input  logic [5:0]  len,
  input  logic [9:0]  reps,
  input  logic [63:0] data,
  input  logic        polarity,
  input  logic        inact_pcl,
  input  logic        inact_pda,
  // schedule (harness only)
  input  logic [15:0] en_at,     // first line with CTRL.ENABLE_CH0 = 1 in the core (>= 12)
  input  logic [15:0] clr_lag,   // INTR_STATE.done_ch0 is 0 again clr_lag lines after it rose; 0 = never
  input  logic [15:0] dis_lag,   // enable is 0 again dis_lag lines after done rose; 0 = never
  // dynamic (trace columns)
  output logic        enable,    // reg2hw.ctrl.enable_ch0.q
  output logic        intr_done, // reg2hw.intr_state.done_ch0.q
  output logic        pcl,       // cio_pcl0_tx_o
  output logic        pda,       // cio_pda0_tx_o
  output logic        intr_pin   // intr_done_ch0_o (not a trace column)
);
  logic [15:0] cyc;         // index of the current cycle (0 = first cycle after reset release)
  logic [15:0] since_done;  // number of completed cycles since intr_done first rose (saturating)
  logic        done_sticky, intr_done_seen;
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      cyc        <= '0;
      since_done <= '0;
    end else begin
      if (cyc != 16'hffff) cyc <= cyc + 16'd1;
      if (intr_done_seen && since_done != 16'hffff) since_done <= since_done + 16'd1;
    end
  end
  // intr_done_seen: done has risen at some point (stays 1 after the W1C clear)
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) done_sticky <= 1'b0;
    else if (intr_done) done_sticky <= 1'b1;
  end
  assign intr_done_seen = intr_done | done_sticky;

  // one-cycle write enables; the value is visible to the core in the following cycle
  logic we_intr_enable, we_size, we_prediv, we_data0, we_data1, we_ctrl_cfg, we_ctrl_en;
  logic we_intr_clr, we_ctrl_dis, we_ctrl;
  assign we_intr_enable = (cyc == 16'd0);
  assign we_size        = (cyc == 16'd2);
  assign we_prediv      = (cyc == 16'd4);
  assign we_data0       = (cyc == 16'd6);
  assign we_data1       = (cyc == 16'd8);
  assign we_ctrl_cfg    = (cyc == 16'd10);
  assign we_ctrl_en     = (cyc + 16'd1 == en_at);
  // line D has since_done = 0; the write in line D+lag-1 makes the new value visible in D+lag
  assign we_intr_clr    = intr_done_seen && (clr_lag != 16'd0) && (since_done + 16'd1 == clr_lag);
  assign we_ctrl_dis    = intr_done_seen && (dis_lag != 16'd0) && (since_done + 16'd1 == dis_lag);
  assign we_ctrl        = we_ctrl_cfg | we_ctrl_en | we_ctrl_dis;

  pattgen_reg2hw_t reg2hw;
  pattgen_hw2reg_t hw2reg;
  logic        q_intr_state, q_intr_enable, q_enable, q_polarity, q_inact_pcl, q_inact_pda;
  logic [31:0] q_prediv, q_data0, q_data1;
  logic [5:0]  q_len;
  logic [9:0]  q_reps;

  `PG_SUBREG(u_intr_state_done_ch0, 1, SwAccessW1C, we_intr_clr, 1'b1,
             hw2reg.intr_state.done_ch0.de, hw2reg.intr_state.done_ch0.d, q_intr_state)
  `PG_SUBREG(u_intr_enable_done_ch0, 1, SwAccessRW, we_intr_enable, 1'b1, 1'b0, 1'b0, q_intr_enable)
  // CTRL: a write updates every field. enable_ch0 data is 1 only on the enabling write.
  `PG_SUBREG(u_ctrl_enable_ch0, 1, SwAccessRW, we_ctrl, we_ctrl_en, 1'b0, 1'b0, q_enable)
  `PG_SUBREG(u_ctrl_polarity_ch0, 1, SwAccessRW, we_ctrl, polarity, 1'b0, 1'b0, q_polarity)
  `PG_SUBREG(u_ctrl_inactive_level_pcl_ch0, 1, SwAccessRW, we_ctrl, inact_pcl, 1'b0, 1'b0, q_inact_pcl)
  `PG_SUBREG(u_ctrl_inactive_level_pda_ch0, 1, SwAccessRW, we_ctrl, inact_pda, 1'b0, 1'b0, q_inact_pda)
  `PG_SUBREG(u_prediv_ch0, 32, SwAccessRW, we_prediv, prediv, 1'b0, 32'h0, q_prediv)
  `PG_SUBREG(u_data_ch0_0, 32, SwAccessRW, we_data0, data[31:0], 1'b0, 32'h0, q_data0)
  `PG_SUBREG(u_data_ch0_1, 32, SwAccessRW, we_data1, data[63:32], 1'b0, 32'h0, q_data1)
  `PG_SUBREG(u_size_len_ch0, 6, SwAccessRW, we_size, len, 1'b0, 6'h0, q_len)
  `PG_SUBREG(u_size_reps_ch0, 10, SwAccessRW, we_size, reps, 1'b0, 10'h0, q_reps)

  always_comb begin
    reg2hw = '0;  // channel 1, INTR_TEST and ALERT_TEST: reset values, never written
    reg2hw.intr_state.done_ch0.q         = q_intr_state;
    reg2hw.intr_enable.done_ch0.q        = q_intr_enable;
    reg2hw.ctrl.enable_ch0.q             = q_enable;
    reg2hw.ctrl.polarity_ch0.q           = q_polarity;
    reg2hw.ctrl.inactive_level_pcl_ch0.q = q_inact_pcl;
    reg2hw.ctrl.inactive_level_pda_ch0.q = q_inact_pda;
    reg2hw.prediv_ch0.q                  = q_prediv;
    reg2hw.data_ch0[0].q                 = q_data0;
    reg2hw.data_ch0[1].q                 = q_data1;
    reg2hw.size.len_ch0.q                = q_len;
    reg2hw.size.reps_ch0.q               = q_reps;
  end

  logic pda1_unused, pcl1_unused, intr1_unused;
  pattgen_core u_core (
    .clk_i          (clk),
    .rst_ni         (rst_n),
    .reg2hw         (reg2hw),
    .hw2reg         (hw2reg),
    .pda0_tx_o      (pda),
    .pcl0_tx_o      (pcl),
    .pda1_tx_o      (pda1_unused),
    .pcl1_tx_o      (pcl1_unused),
    .intr_done_ch0_o(intr_pin),
    .intr_done_ch1_o(intr1_unused)
  );
  assign enable    = q_enable;
  assign intr_done = q_intr_state;
endmodule
