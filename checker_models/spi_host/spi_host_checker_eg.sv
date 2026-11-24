// Synthesizable port of the OpenTitan SPI Host UVM checker, *earlgrey_1.0.0* version
// (lowRISC/opentitan 5f6c2406208a86f0c9e5b9fc4893ed08c0912d1f), scenario v1
// (harness/spi_host/SCENARIO.md Section 5):
//   artifacts/opentitan_spi_host/earlgrey_1.0.0/dv/env/spi_host_scoreboard.sv      (scoreboard, "eS:")
//   artifacts/opentitan_spi_host/earlgrey_1.0.0/spi_agent/spi_monitor.sv           (monitor,    "M:")
//   artifacts/opentitan_spi_host/earlgrey_1.0.0/spi_agent/spi_agent_cfg.sv         (agent cfg,  "A:")
//   artifacts/opentitan_spi_host/earlgrey_1.0.0/dv/env/spi_host_env_pkg.sv         (package,    "eP:")
//   artifacts/opentitan_spi_host/earlgrey_1.0.0/dv/sva/spi_host_data_stable_sva.sv (bound SVA,  "eA:")
//
// FIDELITY: the behaviour of the UVM code is reproduced as it is, apparent defects included.
// The earlgrey scoreboard has NO chip-select timing check: its run_phase forks compare_tx_trans,
// compare_rx_trans and get_plain_txn only (eS:69-80). There is no counterpart of check_csn_idle,
// check_csn_lead, check_csaat or of the CSID check of the master scoreboard; the configuration
// inputs csnlead, csntrail, csnidle, clkdiv and the status inputs are not read by the checker.
// chk_err is sticky and becomes 1 on the line on which the bench would issue `uvm_fatal, or on
// the eot line if check_phase (eS:575-589) would report. A `uvm_fatal ends the simulation: from
// that line the checker state and the counters are frozen. Mapping table, abstractions, start-up
// analysis: checker_models/spi_host/FIDELITY.md.
//
// Timing convention (harness/spi_host/INTERFACE.md Section 4): every always_ff fires on the
// posedge that ENDS the current line; the inputs of line i are trace line i. All outputs are
// combinational "after processing this line" values. Line 0 is the first cycle with rst_n = 1.
// Before line 0 the pins are sck = 0, csb = 1 (reset values of the design; replay_tb.sv:91-93):
// a pin that differs on line 0 has an edge on line 0. Events on line 0 are processed.
//
// Order of processing inside one line (INTERFACE_CHECKER.md 1.3; SETTLED.md Q4):
//   P  pin phase    threads waiting on sck / csb: monitor, compare_tx_trans
//   C  clock phase  TL items in the order rx_rd, tx_wr, cmd_wr; compare_tx_trans woken by the
//                   COMMAND item
//   E  eot          check_phase
// The earlgrey checker contains no `#` delay and no time arithmetic: no conversion is needed.
//
// Inputs not read by the checker as it behaves: fullcyc, csnlead, csntrail, csnidle, clkdiv
// (bounds only), st_txstall, st_rxstall (R4 only), st_active, sd_o, sd_en, sd_i[3:2], cmd_speed
// and cmd_csaat (scn_oob only), T_PS.
//
// Bounds (cfg_oob, sticky; oob_id bit in brackets): the same list as the master port, so that the
// two ports accept the same formal assumptions:
//   B1 [0]  clkdiv > 1 or csnlead / csntrail / csnidle > 3
//   B2 [1]  COMMAND write with 2 entries in write_segment_q     [2] more than 8 bytes in rx_data_q
//   B3 [3]  more than 40 samples in one plain_item
//   B4 [4]  line index >= 1000
//   B5 [5]  cmd_len > 3
//   TPS [17] T_PS odd and below 5, or below 2 (kept for symmetry; T_PS is not read)
// Scenario flags (scn_oob, sticky): O2 [6], O3 [7], O4 [8], O5 [9], N2 [10], N3 [11], N4 [12], N5 [18],
//   and with REG_ONLY: R1 [13], R2 [14], R3 [15], R4 [16]. Definitions: FIDELITY.md Section 6.
// Outside the scenario and modelled as stated: cmd_speed != 0 is treated as Standard (raises O2).
`default_nettype none

module spi_host_checker_eg #(
  // cfg.en_scb. 0: process_tl_access is never called (cip_base_scoreboard.sv:187, 212), the
  // monitor pushes no sample (spi_host_env.sv:33-34) but still publishes one item per csb
  // assertion (M:50-62). The three threads run and stay blocked.
  parameter bit       EN_SCB   = 1'b1,
  // cfg.clk_rst_vif.clk_period_ps. Not read: the earlgrey checker has no time arithmetic.
  parameter int       T_PS     = 10000,
  // 1: adds the regression restrictions R1-R4 to scn_oob.
  parameter bit       REG_ONLY = 1'b0,
  // CONTROL EXPERIMENTS ONLY. 0 = the checker as it behaves (binding for every result).
  //   bit 0: no effect (the earlgrey scoreboard has no lead check)
  //   bit 1: bound stability checker clocked by cio_sck_o instead of the undriven implicit net
  //          sck_o (eA:43, 54 as apparently intended); reads sd_i and sd_en
  parameter bit [1:0] INTENDED = 2'b00
) (
  input  wire logic        clk,
  input  wire logic        rst_n,
  // static configuration (written before line 0; constant afterwards)
  input  wire logic        cpol,
  input  wire logic        cpha,
  input  wire logic        fullcyc,       // not read (stored for coverage only, eS:398-399)
  input  wire logic [3:0]  csnlead,       // not read (coverage only, eS:400-401); bound B1
  input  wire logic [3:0]  csntrail,      // not read; bound B1
  input  wire logic [3:0]  csnidle,       // not read; bound B1
  input  wire logic [15:0] clkdiv,        // not read (coverage only, eS:404-405); bound B1
  // register-side events
  input  wire logic        tx_wr,
  input  wire logic [31:0] tx_wdata,
  input  wire logic [3:0]  tx_be,
  input  wire logic        cmd_wr,
  input  wire logic [19:0] cmd_len,       // COMMAND.LEN has 9 bits at this version; upper bits 0
  input  wire logic [1:0]  cmd_dir,
  input  wire logic [1:0]  cmd_speed,
  input  wire logic        cmd_csaat,
  input  wire logic        rx_rd,
  input  wire logic [31:0] rx_rdata,
  input  wire logic        eot,
  // design-reported status
  input  wire logic        st_txstall,    // not read by the checker (R4 only)
  input  wire logic        st_rxstall,    // not read by the checker (R4 only)
  input  wire logic        st_active,     // not read by the checker (N4 only)
  // pins
  input  wire logic        sck,
  input  wire logic        csb,
  input  wire logic [3:0]  sd_o,          // not read
  input  wire logic [3:0]  sd_en,         // read with INTENDED[1] only
  input  wire logic [3:0]  sd_i,          // sio (dv/tb.sv:94, 101-103)

  output logic        chk_err,
  output logic [31:0] n_compared,    // bytes extracted by compare_tx_trans (eS:177) + bytes compared by compare_rx_trans (eS:110)
  output logic [31:0] n_ignored,     // samples pushed by the monitor and not consumed by a comparison
  output logic        item_valid,    // the monitor publishes a plain_item on this line (M:62)
  output logic        cfg_oob,
  output logic        scn_oob,
  // debug
  output logic [15:0] err_id,        // sticky, one bit per report site (FIDELITY.md Section 6.3)
  output logic [18:0] oob_id,        // sticky, one bit per bound / scenario condition
  output logic        stall_seen,    // sticky: st_txstall or st_rxstall was 1 on a line up to eot.
                                     // Not part of scn_oob (R4 with REG_ONLY is). master: one
                                     // stalled iteration of check_csaat removes the trail bound for
                                     // the rest of that fork (mS:397, 413-431); FIDELITY.md 3.3
  output logic [1:0]  race_id,       // sticky, informative: [0] sck edge on the line of a csb edge;
                                     // [1] sd_i changes on the line of a sampling edge with csb low
  output logic [15:0] n_items,       // items published by the monitor
  output logic [1:0]  tx_state,      // compare_tx_trans: 0 idle, 1 wait csb, 2 wait sampling edge, 3 wait samples
  output logic [5:0]  sq_cnt,        // plain_item.plain_data_q.size() of the scoreboard's plain_item
  output logic [3:0]  rxq_cnt,       // rx_data_q.size()
  output logic [1:0]  wq_cnt,        // write_segment_q.size()
  output logic        sim_ended,     // a report has ended the simulation
  output logic        eot_done       // check_phase has run
);

  localparam logic [1:0] TX_IDLE = 2'd0, TX_WCSB = 2'd1, TX_WEDGE = 2'd2, TX_WQ = 2'd3;
  localparam int SQ_DEPTH = 40;
  // err_id bits
  localparam int E_TX = 0, E_RX = 1, E_RXQ = 2, E_CSID = 3, E_IDLE = 4, E_LEADCNT = 5, E_LEADORD = 6,
                 E_TRAIL = 7, E_TICK = 8, E_EOTCNT = 9, E_EOTQ = 10, E_EOTRX = 11, E_NULL = 12, E_SVA = 13;
  // oob_id bits
  localparam int O_B1 = 0, O_B2W = 1, O_B2R = 2, O_B3 = 3, O_B4 = 4, O_B5 = 5, O_O2 = 6, O_O3 = 7, O_O4 = 8,
                 O_O5 = 9, O_N2 = 10, O_N3 = 11, O_N4 = 12, O_R1 = 13, O_R2 = 14, O_R3 = 15, O_R4 = 16,
                 O_TPS = 17, O_N5 = 18;
  localparam logic [18:0] CFG_MASK = 19'h2003F;
  localparam bit TPS_BAD = !((T_PS >= 5) || ((T_PS >= 2) && ((T_PS % 2) == 0)));

  // ------------------------------------------------------------------------------------------
  // State
  // ------------------------------------------------------------------------------------------
  logic        sck_p_q, csb_p_q;                 // pins of the previous line
  logic [3:0]  sdi_p_q, sden_p_q;                // INTENDED[1] only
  logic        chk_q, frozen_q, done_q;
  logic [15:0] err_q;
  logic [18:0] oob_q;
  logic        stall_seen_q;
  logic [1:0]  n_rxcmd_q, n_rd_q;
  logic [15:0] n_cmp_q, n_ign_q, n_items_q;
  // monitor (M:46-135)
  logic        mon_active_q, mon_lead_q, mon_first_q, plain_null_q;
  logic [1:0]  race_q;
  logic [SQ_DEPTH-1:0] sq_h_q, sq_v_q;           // sio[0] / sio[1] of each sample; sample 0 at bit 0
  logic [5:0]  sq_cnt_q;
  // scoreboard, TL side
  logic [31:0] hw_data_q;                        // host_wr_segment.spi_data[0..3]
  logic [2:0]  hw_n_q;                           // its size, saturating at 4
  logic [1:0]  wq_cnt_q;                         // write_segment_q
  logic [1:0]  wq0_len_q, wq1_len_q;
  logic [1:0]  wq0_dir_q, wq1_dir_q;
  logic [31:0] wq0_data_q, wq1_data_q;
  logic [2:0]  wq0_n_q, wq1_n_q;
  logic [63:0] rxq_q;                            // rx_data_q; byte 0 is the entry pop_back returns
  logic [3:0]  rxq_cnt_q;
  // compare_tx_trans (eS:187-247)
  logic [1:0]  tx_state_q;
  logic [1:0]  seg_len_q, seg_dir_q;
  logic [31:0] seg_data_q;
  logic [2:0]  seg_n_q;
  logic [1:0]  byte_idx_q;
  // stimulus trackers for the flags
  logic        eot_seen_q, prev_tx_q, prev_cmd_q, rise_seen_q;
  logic [1:0]  n_cmd_q, n_tx_q, pend_tx_q;
  logic [3:0]  pend_be_q, since_act_q, since_rise_q;
  logic [2:0]  since_rise1_q;
  logic [9:0]  lc_q;
  // INTENDED[1]
  logic [7:0]  sva_pos_q, sva_neg_q;             // pos_value / neg_value of the 8 checker bits
  logic [1:0]  sva_pend_q;                       // first block (eA:84-96) waiting for negedge (1) / posedge (2)

  logic        sck_p_d, csb_p_d;
  logic [3:0]  sdi_p_d, sden_p_d;
  logic        chk_d, frozen_d, done_d;
  logic [15:0] err_d;
  logic [18:0] oob_d;
  logic        stall_seen_d;
  logic [1:0]  n_rxcmd_d, n_rd_d;
  logic [15:0] n_cmp_d, n_ign_d, n_items_d;
  logic        mon_active_d, mon_lead_d, mon_first_d, plain_null_d;
  logic [1:0]  race_d;
  logic        mon_push;
  logic [SQ_DEPTH-1:0] sq_h_d, sq_v_d;
  logic [5:0]  sq_cnt_d;
  logic [31:0] hw_data_d;
  logic [2:0]  hw_n_d;
  logic [1:0]  wq_cnt_d;
  logic [1:0]  wq0_len_d, wq1_len_d;
  logic [1:0]  wq0_dir_d, wq1_dir_d;
  logic [31:0] wq0_data_d, wq1_data_d;
  logic [2:0]  wq0_n_d, wq1_n_d;
  logic [63:0] rxq_d;
  logic [3:0]  rxq_cnt_d;
  logic [1:0]  tx_state_d;
  logic [1:0]  seg_len_d, seg_dir_d;
  logic [31:0] seg_data_d;
  logic [2:0]  seg_n_d;
  logic [1:0]  byte_idx_d;
  logic        eot_seen_d, prev_tx_d, prev_cmd_d, rise_seen_d;
  logic [1:0]  n_cmd_d, n_tx_d, pend_tx_d;
  logic [3:0]  pend_be_d, since_act_d, since_rise_d;
  logic [2:0]  since_rise1_d;
  logic [9:0]  lc_d;
  logic [7:0]  sva_pos_d, sva_neg_d;
  logic [1:0]  sva_pend_d;

  // temporaries of the combinational process
  logic        fall, rise, edge_, pos, samp, leading, stall;
  logic [2:0]  n_ev;
  logic        stop;                  // the simulation has ended (before or on this line)
  logic [1:0]  st;
  logic [1:0]  pend_tx_v;
  logic [3:0]  pend_be_v;
  logic [4:0]  be_exp;
  logic [7:0]  host_b, dev_b, exp_b, got_b;
  logic        do_byte, seg_done, do_take;
  logic [1:0]  n_pad;
  logic [7:0]  sva_sig;
  logic        sva_pe, sva_ne, sva_chk;
  logic        tx_mask_ok;

  always_comb begin
    // ---------------------------------------------------------------- defaults
    sck_p_d = sck;           csb_p_d = csb;           sdi_p_d = sd_i;          sden_p_d = sd_en;
    chk_d = chk_q;           frozen_d = frozen_q;     done_d = done_q;         err_d = err_q;
    oob_d = oob_q;           n_cmp_d = n_cmp_q;       n_ign_d = n_ign_q;       n_items_d = n_items_q;
    mon_active_d = mon_active_q; mon_lead_d = mon_lead_q; plain_null_d = plain_null_q;
    mon_first_d = mon_first_q; race_d = race_q; mon_push = 1'b0;
    stall_seen_d = stall_seen_q; n_rxcmd_d = n_rxcmd_q; n_rd_d = n_rd_q;
    sq_h_d = sq_h_q;         sq_v_d = sq_v_q;         sq_cnt_d = sq_cnt_q;
    hw_data_d = hw_data_q;   hw_n_d = hw_n_q;         wq_cnt_d = wq_cnt_q;
    wq0_len_d = wq0_len_q;   wq0_dir_d = wq0_dir_q;   wq0_data_d = wq0_data_q; wq0_n_d = wq0_n_q;
    wq1_len_d = wq1_len_q;   wq1_dir_d = wq1_dir_q;   wq1_data_d = wq1_data_q; wq1_n_d = wq1_n_q;
    rxq_d = rxq_q;           rxq_cnt_d = rxq_cnt_q;
    tx_state_d = tx_state_q; seg_len_d = seg_len_q;   seg_dir_d = seg_dir_q;   seg_data_d = seg_data_q;
    seg_n_d = seg_n_q;       byte_idx_d = byte_idx_q;
    eot_seen_d = eot_seen_q; prev_tx_d = tx_wr;       prev_cmd_d = cmd_wr;     rise_seen_d = rise_seen_q;
    n_cmd_d = n_cmd_q;       n_tx_d = n_tx_q;         pend_tx_d = pend_tx_q;   pend_be_d = pend_be_q;
    since_act_d = since_act_q; since_rise_d = since_rise_q; since_rise1_d = since_rise1_q;
    lc_d = (lc_q == 10'd1000) ? lc_q : lc_q + 10'd1;
    sva_pos_d = sva_pos_q;   sva_neg_d = sva_neg_q;   sva_pend_d = sva_pend_q;
    item_valid = 1'b0;
    host_b = '0; dev_b = '0; exp_b = '0; got_b = '0; do_byte = 1'b0; seg_done = 1'b0; do_take = 1'b0;
    n_pad = '0; sva_sig = '0; sva_pe = 1'b0; sva_ne = 1'b0; sva_chk = 1'b0; st = tx_state_q;
    be_exp = '0; tx_mask_ok = 1'b0;

    // ---------------------------------------------------------------- pin edges
    fall    = csb_p_q & ~csb;
    rise    = ~csb_p_q & csb;
    edge_   = sck_p_q ^ sck;
    pos     = edge_ & sck;
    samp    = edge_ & (pos == (cpol == cpha));     // A:123, wait_sck_edge(SamplingEdge)
    leading = edge_ & (pos == ~cpol);              // A:119-121, LeadingEdge for cpha = 1
    stall   = st_txstall | st_rxstall;
    n_ev    = {2'b00, tx_wr} + {2'b00, cmd_wr} + {2'b00, rx_rd} + {2'b00, eot};

    // ---------------------------------------------------------------- flags (stimulus only)
    // race lines (informative): the result depends on the order of same-time-step events in the
    // real bench (SETTLED.md 3.3 item 4)
    if (!eot_seen_q) begin
      if (edge_ && (csb != csb_p_q)) race_d[0] = 1'b1;
      if (samp && !csb && !csb_p_q && sd_i != sdi_p_q) race_d[1] = 1'b1;
    end
    if (TPS_BAD) oob_d[O_TPS] = 1'b1;
    if (clkdiv > 16'd1 || csnlead > 4'd3 || csntrail > 4'd3 || csnidle > 4'd3) oob_d[O_B1] = 1'b1;
    if (lc_q == 10'd1000) oob_d[O_B4] = 1'b1;
    if (n_ev > 3'd1 || (eot_seen_q && n_ev != 3'd0)) oob_d[O_O4] = 1'b1;
    if (!csb && n_cmd_q == 2'd0 && !eot_seen_q) oob_d[O_N3] = 1'b1;
    if (REG_ONLY && !eot_seen_q) begin
      if (!csb && !sd_i[1]) oob_d[O_R2] = 1'b1;
      if (stall) oob_d[O_R4] = 1'b1;
    end
    if (stall && !eot_seen_q) stall_seen_d = 1'b1;
    // N5: number of RXDATA reads against the number of commands with an RX part (INTERFACE.md 1.4)
    if (cmd_wr && cmd_dir[0]) n_rxcmd_d = (n_rxcmd_q == 2'd3) ? 2'd3 : n_rxcmd_q + 2'd1;
    if (rx_rd)                n_rd_d    = (n_rd_q == 2'd3) ? 2'd3 : n_rd_q + 2'd1;
    if (rx_rd && n_rd_d > n_rxcmd_q) oob_d[O_N5] = 1'b1;
    if (eot && !eot_seen_q && n_rd_d != n_rxcmd_d) oob_d[O_N5] = 1'b1;
    if (rx_rd) begin
      if (!rise_seen_q || since_rise1_q < 3'd7) oob_d[O_O5] = 1'b1;
      if (REG_ONLY && (!rise_seen_q || rise || since_rise_q < 4'd11)) oob_d[O_R3] = 1'b1;
    end
    if (tx_wr) begin
      if (n_tx_q >= 2'd2 || pend_tx_q >= 2'd1) oob_d[O_O3] = 1'b1;
      if (n_cmd_q >= 2'd1 && (prev_cmd_q || cmd_wr)) oob_d[O_N2] = 1'b1;
    end
    pend_tx_v = tx_wr ? ((pend_tx_q == 2'd2) ? 2'd2 : pend_tx_q + 2'd1) : pend_tx_q;
    pend_be_v = tx_wr ? tx_be : pend_be_q;
    if (cmd_wr) begin
      if (cmd_speed != 2'd0 || cmd_csaat || !cmd_dir[1] ||
          !(cmd_len == 20'd0 || cmd_len == 20'd1 || cmd_len == 20'd3)) oob_d[O_O2] = 1'b1;
      if (cmd_len > 20'd3) oob_d[O_B5] = 1'b1;
      be_exp = (5'd1 << ({1'b0, cmd_len[1:0]} + 3'd1)) - 5'd1;
      if (n_cmd_q >= 2'd2 || pend_tx_v != 2'd1 || cmd_len > 20'd3 || pend_be_v != be_exp[3:0]) oob_d[O_O3] = 1'b1;
      if (pend_tx_v >= 2'd1 && (prev_tx_q || tx_wr)) oob_d[O_N2] = 1'b1;
      if (REG_ONLY && cmd_len != 20'd3) oob_d[O_R1] = 1'b1;
    end
    if (eot && !eot_seen_q) begin
      if (pend_tx_v != 2'd0 && !cmd_wr) oob_d[O_O3] = 1'b1;
      if (since_act_q < 4'd15 || !csb || st_active) oob_d[O_N4] = 1'b1;
    end
    since_act_d = (!csb || st_active || n_ev != 3'd0) ? 4'd0 :
                  ((since_act_q == 4'd15) ? 4'd15 : since_act_q + 4'd1);
    if (tx_wr) n_tx_d = (n_tx_q == 2'd3) ? 2'd3 : n_tx_q + 2'd1;
    pend_tx_d = cmd_wr ? 2'd0 : pend_tx_v;
    pend_be_d = pend_be_v;
    if (cmd_wr) n_cmd_d = (n_cmd_q == 2'd3) ? 2'd3 : n_cmd_q + 2'd1;
    if (rise && !rise_seen_q) begin
      rise_seen_d = 1'b1;
      since_rise1_d = 3'd0;
    end else if (rise_seen_q) begin
      since_rise1_d = (since_rise1_q == 3'd7) ? 3'd7 : since_rise1_q + 3'd1;
    end
    since_rise_d = rise ? 4'd0 : ((since_rise_q == 4'd11) ? 4'd11 : since_rise_q + 4'd1);
    if (eot) eot_seen_d = 1'b1;

    // ---------------------------------------------------------------- checker
    stop = done_q | frozen_q;

    // ---- P: monitor (M:46-135)
    if (!stop) begin
      if (fall) begin
        // wait (&csb === 0); new plain_item; plain_sampling_analysis_port.write (M:50-62). The
        // scoreboard replaces its plain_item (eS:86-91): samples left in the old item are lost.
        // An sck edge on this line is not seen: the threads are forked after the pins changed.
        n_items_d    = n_items_q + 16'd1;
        item_valid   = 1'b1;
        sq_cnt_d     = '0;
        sq_h_d       = '0;
        sq_v_d       = '0;
        plain_null_d = 1'b0;
        mon_active_d = 1'b1;
        mon_lead_d   = cpha;            // wait_sck_edge(LeadingEdge) blocks for cpha = 1 (M:128)
        mon_first_d  = ~cpha;           // plain_sampling is in the wait it entered at the fork
      end else if (rise) begin
        // csb_deassert_thread; disable fork (M:74-98). RACE (IEEE 1800 does not order the two
        // wake-ups; resolution of the replay engine, FIDELITY.md 3.5): a sampling edge on this
        // line is sampled only if plain_sampling is still in the wait it entered at the fork.
        mon_push     = mon_active_q & mon_first_q & samp;
        mon_active_d = 1'b0;
        mon_first_d  = 1'b0;
      end else if (mon_active_q && edge_) begin
        if (mon_lead_q) begin
          if (leading) mon_lead_d = 1'b0;
        end else if (samp) begin
          mon_push    = 1'b1;
          mon_first_d = 1'b0;
        end
      end
      if (mon_push && EN_SCB) begin
        // plain_item.plain_data_q.push_back(cfg.vif.sio[3:0]) (M:133): sio of THIS line
        if (sq_cnt_d >= 6'(SQ_DEPTH)) begin
          oob_d[O_B3] = 1'b1;
        end else begin
          sq_h_d[sq_cnt_d] = sd_i[0];
          sq_v_d[sq_cnt_d] = sd_i[1];
          sq_cnt_d = sq_cnt_d + 6'd1;
          n_ign_d  = n_ign_q + 16'd1;
        end
      end
    end

    if (EN_SCB) begin
      // ---- P: compare_tx_trans (eS:187-247)
      if (!stop) begin
        if (tx_state_q == TX_WCSB) begin
          // wait(&csb == 0) (eS:205); the thread then waits for a sampling edge of a LATER line
          if (!csb) tx_state_d = TX_WEDGE;
        end else begin
          st = tx_state_q;
          if (st == TX_WEDGE && samp) st = TX_WQ;     // wait_sck_edge(SamplingEdge) returns (eS:207)
          tx_state_d = st;
          if (st == TX_WQ) begin
            if (plain_null_d) begin
              chk_d = 1'b1; err_d[E_NULL] = 1'b1; frozen_d = 1'b1; stop = 1'b1;   // eS:131-132
            end else if (seg_dir_q == 2'd0) begin
              do_byte = (sq_cnt_d >= 6'd1);           // eS:136
            end else begin
              do_byte = (sq_cnt_d >= 6'd8);           // eS:152, Standard
            end
          end
        end
      end
      if (do_byte) begin
        if (seg_dir_q == 2'd0) begin
          // None: one sample popped, nothing compared (eS:135-142)
          sq_h_d   = sq_h_d >> 1;
          sq_v_d   = sq_v_d >> 1;
          sq_cnt_d = sq_cnt_d - 6'd1;
          n_ign_d  = n_ign_d - 16'd1;
        end else begin
          // host_data[7-i] = bus_cycle[0]; device_data[7-i] = bus_cycle[1] (eS:154-164)
          for (int k = 0; k < 8; k++) begin
            host_b[7-k] = sq_h_d[k];
            dev_b[7-k]  = sq_v_d[k];
          end
          sq_h_d   = sq_h_d >> 8;
          sq_v_d   = sq_v_d >> 8;
          sq_cnt_d = sq_cnt_d - 6'd8;
          n_ign_d  = n_ign_d - 16'd8;
          n_cmp_d  = n_cmp_d + 16'd1;
          if (seg_dir_q[1]) begin
            // TxOnly, Bidir (eS:213-224). spi_data[i] beyond the queue size reads 0.
            exp_b = ({1'b0, byte_idx_q} < seg_n_q) ? seg_data_q[8*byte_idx_q +: 8] : 8'h00;
            if (host_b != exp_b) begin
              chk_d = 1'b1; err_d[E_TX] = 1'b1; frozen_d = 1'b1; stop = 1'b1;     // eS:217-219
            end
          end
          if (!stop && seg_dir_q[0]) begin
            // RxOnly, Bidir: rx_data_q.push_front(device_data) (eS:228-230)
            if (rxq_cnt_d >= 4'd8) begin
              oob_d[O_B2R] = 1'b1;
            end else begin
              rxq_d[8*rxq_cnt_d[2:0] +: 8] = dev_b;
              rxq_cnt_d = rxq_cnt_d + 4'd1;
            end
          end
        end
        if (!stop) begin
          if (byte_idx_q < seg_len_q) begin
            byte_idx_d = byte_idx_q + 2'd1;
            tx_state_d = csb ? TX_WCSB : TX_WEDGE;    // next wait(&csb == 0) (eS:205)
          end else begin
            seg_done = 1'b1;
          end
        end
      end
      if (seg_done) begin
        // zero padding to a multiple of 4 bytes (eS:233-238)
        n_pad = seg_dir_q[0] ? (2'd3 - seg_len_q) : 2'd0;
        for (int k = 0; k < 3; k++) begin
          if (2'(k) < n_pad) begin
            if (rxq_cnt_d >= 4'd8) oob_d[O_B2R] = 1'b1;
            else                   rxq_cnt_d = rxq_cnt_d + 4'd1;     // bytes above the count are 0
          end
        end
        // prev_csaat is stored (eS:241) and never read: no trail check exists.
        tx_state_d = TX_IDLE;           // checked_tx_seg_cnt += 1 (eS:243)
        do_take    = (wq_cnt_d != 2'd0);
      end

      // ---- P: the next segment is already queued: pop_front in the same time step (eS:198-200)
      if (do_take) begin
        seg_len_d  = wq0_len_d;
        seg_dir_d  = wq0_dir_d;
        seg_data_d = wq0_data_d;
        seg_n_d    = wq0_n_d;
        wq0_len_d = wq1_len_d; wq0_dir_d = wq1_dir_d; wq0_data_d = wq1_data_d; wq0_n_d = wq1_n_d;
        wq1_len_d = '0;        wq1_dir_d = '0;        wq1_data_d = '0;         wq1_n_d = '0;
        wq_cnt_d   = wq_cnt_d - 2'd1;
        byte_idx_d = '0;
        tx_state_d = csb ? TX_WCSB : TX_WEDGE;
      end

      // ---- C: RXDATA read, D channel (eS:311-334), compare_rx_trans (eS:96-124)
      if (!stop && rx_rd) begin
        if (rxq_cnt_d == 4'd0) begin
          chk_d = 1'b1; err_d[E_RXQ] = 1'b1; frozen_d = 1'b1; stop = 1'b1;        // eS:106-107
        end else begin
          for (int k = 0; k < 4; k++) begin
            if (!stop) begin
              got_b = rxq_d[7:0];             // pop_back; an empty queue returns 0
              rxq_d = rxq_d >> 8;
              if (rxq_cnt_d != 4'd0) rxq_cnt_d = rxq_cnt_d - 4'd1;
              n_cmp_d = n_cmp_d + 16'd1;
              if (got_b != rx_rdata[8*k +: 8]) begin
                chk_d = 1'b1; err_d[E_RX] = 1'b1; frozen_d = 1'b1; stop = 1'b1;   // eS:113-115
              end
            end
          end
        end
      end
      // ---- C: TXDATA write, A channel (eS:265-289)
      if (!stop && tx_wr) begin
        tx_mask_ok = (tx_be == 4'b1000) || (tx_be == 4'b0100) || (tx_be == 4'b0010) || (tx_be == 4'b0001) ||
                     (tx_be == 4'b1100) || (tx_be == 4'b0110) || (tx_be == 4'b0011) || (tx_be == 4'b1111);   // eP:166-167
        if (tx_mask_ok) begin
          for (int k = 0; k < 4; k++) begin
            if (tx_be[k] && hw_n_d != 3'd4) begin
              hw_data_d[8*hw_n_d[1:0] +: 8] = tx_wdata[8*k +: 8];
              hw_n_d = hw_n_d + 3'd1;
            end
          end
        end
      end
      // ---- C: COMMAND write, A channel (eS:413-438)
      if (!stop && cmd_wr) begin
        if (cmd_len <= 20'd3) begin
          if (wq_cnt_d == 2'd2) begin
            oob_d[O_B2W] = 1'b1;
          end else begin
            if (wq_cnt_d[0]) begin
              wq1_len_d = cmd_len[1:0]; wq1_dir_d = cmd_dir; wq1_data_d = hw_data_d; wq1_n_d = hw_n_d;
            end else begin
              wq0_len_d = cmd_len[1:0]; wq0_dir_d = cmd_dir; wq0_data_d = hw_data_d; wq0_n_d = hw_n_d;
            end
            wq_cnt_d = wq_cnt_d + 2'd1;
          end
        end
        hw_data_d = '0;                       // new host_wr_segment (eS:437)
        hw_n_d    = '0;
      end
      // ---- C: compare_tx_trans woken by the COMMAND item: wait (write_segment_q.size > 0); pop_front (eS:198-200)
      if (!stop && tx_state_d == TX_IDLE && wq_cnt_d != 2'd0) begin
        seg_len_d  = wq0_len_d;
        seg_dir_d  = wq0_dir_d;
        seg_data_d = wq0_data_d;
        seg_n_d    = wq0_n_d;
        wq0_len_d = wq1_len_d; wq0_dir_d = wq1_dir_d; wq0_data_d = wq1_data_d; wq0_n_d = wq1_n_d;
        wq1_len_d = '0;        wq1_dir_d = '0;        wq1_data_d = '0;         wq1_n_d = '0;
        wq_cnt_d   = wq_cnt_d - 2'd1;
        byte_idx_d = '0;
        tx_state_d = csb ? TX_WCSB : TX_WEDGE;
      end
    end

    // ---- CONTROL ONLY: bound stability checker as apparently intended (eA:84-152 clocked by
    // cio_sck_o). An independent checker: it evaluates the line of a fatal report as well.
    if (INTENDED[1] && !(done_q | frozen_q)) begin
      sva_sig = {sd_i, sd_en};
      sva_pe  = !csb && (cpol == cpha);         // sampled_posedge_enable (eA:38)
      sva_ne  = !csb && (cpol != cpha);         // sampled_negedge_enable (eA:37)
      if (fall && sva_pend_q == 2'd0) begin     // eA:84-96
        sva_pos_d  = sva_sig;
        sva_neg_d  = sva_sig;
        sva_pend_d = sva_pe ? 2'd1 : 2'd2;
      end else if (sva_pend_q == 2'd1 && edge_ && !sck) begin
        sva_pos_d  = sva_sig;
        sva_pend_d = 2'd0;
      end else if (sva_pend_q == 2'd2 && edge_ && sck) begin
        sva_neg_d  = sva_sig;
        sva_pend_d = 2'd0;
      end
      if (edge_ && !sck && !csb) begin          // eA:99-113
        sva_neg_d = sva_sig;
        if (sva_ne) sva_chk = 1'b1;
      end
      if (edge_ && sck && !csb) begin           // eA:115-129
        sva_pos_d = sva_sig;
        if (sva_pe) sva_chk = 1'b1;
      end
      // eA:131-152: pos_value == neg_value with the values before the edge
      if (sva_chk && sva_pos_q != sva_neg_q) begin
        chk_d = 1'b1; err_d[E_SVA] = 1'b1;
      end
    end

    // ---- E: check_phase (eS:575-589)
    if (eot && !stop) begin
      if (EN_SCB) begin
        if (tx_state_d != TX_IDLE) begin
          // in_tx_seg_cnt != checked_tx_seg_cnt (eS:578): a segment was taken and not completed
          chk_d = 1'b1; err_d[E_EOTCNT] = 1'b1; frozen_d = 1'b1;
        end else begin
          if (wq_cnt_d != 2'd0) begin
            chk_d = 1'b1; err_d[E_EOTQ] = 1'b1;                                   // eS:582
          end
          if (rxq_cnt_d != 4'd0) begin
            chk_d = 1'b1; err_d[E_EOTRX] = 1'b1; frozen_d = 1'b1;                 // eS:585-588
          end
        end
      end
    end
    if (eot) done_d = 1'b1;
  end

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      sck_p_q <= 1'b0;  csb_p_q <= 1'b1;  sdi_p_q <= 4'hF;  sden_p_q <= '0;
      chk_q <= 1'b0;    frozen_q <= 1'b0; done_q <= 1'b0;   err_q <= '0;      oob_q <= '0;
      n_cmp_q <= '0;    n_ign_q <= '0;    n_items_q <= '0;
      mon_active_q <= 1'b0; mon_lead_q <= 1'b0; plain_null_q <= 1'b1;
      mon_first_q <= 1'b0; race_q <= '0;
      stall_seen_q <= 1'b0; n_rxcmd_q <= '0; n_rd_q <= '0;
      sq_h_q <= '0;     sq_v_q <= '0;     sq_cnt_q <= '0;
      hw_data_q <= '0;  hw_n_q <= '0;     wq_cnt_q <= '0;
      wq0_len_q <= '0;  wq0_dir_q <= '0;  wq0_data_q <= '0; wq0_n_q <= '0;
      wq1_len_q <= '0;  wq1_dir_q <= '0;  wq1_data_q <= '0; wq1_n_q <= '0;
      rxq_q <= '0;      rxq_cnt_q <= '0;
      tx_state_q <= TX_IDLE; seg_len_q <= '0; seg_dir_q <= '0; seg_data_q <= '0; seg_n_q <= '0;
      byte_idx_q <= '0;
      eot_seen_q <= 1'b0; prev_tx_q <= 1'b0; prev_cmd_q <= 1'b0; rise_seen_q <= 1'b0;
      n_cmd_q <= '0;    n_tx_q <= '0;     pend_tx_q <= '0;  pend_be_q <= '0;
      since_act_q <= 4'd15; since_rise_q <= '0; since_rise1_q <= '0;
      lc_q <= '0;
      sva_pos_q <= '0;  sva_neg_q <= '0;  sva_pend_q <= '0;
    end else begin
      sck_p_q <= sck_p_d;  csb_p_q <= csb_p_d;  sdi_p_q <= sdi_p_d;  sden_p_q <= sden_p_d;
      chk_q <= chk_d;      frozen_q <= frozen_d; done_q <= done_d;   err_q <= err_d;   oob_q <= oob_d;
      n_cmp_q <= n_cmp_d;  n_ign_q <= n_ign_d;  n_items_q <= n_items_d;
      mon_active_q <= mon_active_d; mon_lead_q <= mon_lead_d; plain_null_q <= plain_null_d;
      mon_first_q <= mon_first_d; race_q <= race_d;
      stall_seen_q <= stall_seen_d; n_rxcmd_q <= n_rxcmd_d; n_rd_q <= n_rd_d;
      sq_h_q <= sq_h_d;    sq_v_q <= sq_v_d;    sq_cnt_q <= sq_cnt_d;
      hw_data_q <= hw_data_d; hw_n_q <= hw_n_d; wq_cnt_q <= wq_cnt_d;
      wq0_len_q <= wq0_len_d; wq0_dir_q <= wq0_dir_d; wq0_data_q <= wq0_data_d; wq0_n_q <= wq0_n_d;
      wq1_len_q <= wq1_len_d; wq1_dir_q <= wq1_dir_d; wq1_data_q <= wq1_data_d; wq1_n_q <= wq1_n_d;
      rxq_q <= rxq_d;      rxq_cnt_q <= rxq_cnt_d;
      tx_state_q <= tx_state_d; seg_len_q <= seg_len_d; seg_dir_q <= seg_dir_d; seg_data_q <= seg_data_d;
      seg_n_q <= seg_n_d;  byte_idx_q <= byte_idx_d;
      eot_seen_q <= eot_seen_d; prev_tx_q <= prev_tx_d; prev_cmd_q <= prev_cmd_d; rise_seen_q <= rise_seen_d;
      n_cmd_q <= n_cmd_d;  n_tx_q <= n_tx_d;    pend_tx_q <= pend_tx_d; pend_be_q <= pend_be_d;
      since_act_q <= since_act_d; since_rise_q <= since_rise_d; since_rise1_q <= since_rise1_d;
      lc_q <= lc_d;
      sva_pos_q <= sva_pos_d; sva_neg_q <= sva_neg_d; sva_pend_q <= sva_pend_d;
    end
  end

  // ------------------------------------------------------------------------------------------
  // Outputs: values after processing the current line
  // ------------------------------------------------------------------------------------------
  assign chk_err    = chk_d;
  assign n_compared = {16'd0, n_cmp_d};
  assign n_ignored  = {16'd0, n_ign_d};
  assign cfg_oob    = |(oob_d & CFG_MASK);
  assign scn_oob    = |(oob_d & ~CFG_MASK);
  assign err_id     = err_d;
  assign oob_id     = oob_d;
  assign race_id    = race_d;
  assign stall_seen = stall_seen_d;
  assign n_items    = n_items_d;
  assign tx_state   = tx_state_d;
  assign sq_cnt     = sq_cnt_d;
  assign rxq_cnt    = rxq_cnt_d;
  assign wq_cnt     = wq_cnt_d;
  assign sim_ended  = frozen_d;
  assign eot_done   = done_d;

  // unused inputs (kept for the common port list)
  logic unused;
  assign unused = ^{fullcyc, sd_o, st_active, sdi_p_q, sden_p_q, INTENDED[0]};

endmodule

`default_nettype wire
