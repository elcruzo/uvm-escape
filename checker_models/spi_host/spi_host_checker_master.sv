// Synthesizable port of the OpenTitan SPI Host UVM checker, *master* version
// (lowRISC/opentitan d19cc6e43ed1cd0756fa574c2fc1fa9259a2bdbd), scenario v1
// (harness/spi_host/SCENARIO.md Section 5):
//   artifacts/opentitan_spi_host/master/dv/env/spi_host_scoreboard.sv      (scoreboard, "mS:")
//   artifacts/opentitan_spi_host/master/spi_agent/spi_monitor.sv           (monitor,    "M:")
//   artifacts/opentitan_spi_host/master/spi_agent/spi_agent_cfg.sv         (agent cfg,  "A:")
//   artifacts/opentitan_spi_host/master/spi_agent/spi_if.sv                (interface,  "I:")
//   artifacts/opentitan_spi_host/master/dv/env/spi_host_env_pkg.sv         (package,    "P:")
//   artifacts/opentitan_spi_host/master/dv/sva/spi_host_data_stable_sva.sv (bound SVA,  "mA:")
//
// FIDELITY: the behaviour of the UVM code is reproduced as it is, apparent defects included.
// chk_err is sticky and becomes 1 on the line on which the bench would issue `uvm_error or
// `uvm_fatal, or on the eot line if check_phase (mS:817-831) would report. The first report of
// either severity ends the simulation (max_quit_count = 1, dv_base_test.sv:14, 115-116): from
// that line the checker state and the counters are frozen. Mapping table,
// abstractions, time-to-cycle conversions, start-up analysis: checker_models/spi_host/FIDELITY.md.
//
// Timing convention (harness/spi_host/INTERFACE.md Section 4): every always_ff fires on the
// posedge that ENDS the current line; the inputs of line i are trace line i. All outputs are
// combinational "after processing this line" values. Line 0 is the first cycle with rst_n = 1.
// Before line 0 the pins are sck = 0, csb = 1 (reset values of the design; replay_tb.sv:91-93):
// a pin that differs on line 0 has an edge on line 0. Events on line 0 are processed.
//
// Order of processing inside one line (INTERFACE_CHECKER.md 1.3; SETTLED.md Q3, Q4, Q6):
//   P  pin phase    threads waiting on sck / csb: monitor, check_csn_lead, check_csaat threads 2
//                   and 3, check_csn_idle start, compare_tx_trans
//   C  clock phase  threads waiting on the clocking block: check_csaat loop, TL items in the
//                   order rx_rd, tx_wr, cmd_wr; compare_tx_trans woken by the COMMAND item
//   D  delay phase  `#` delays ending inside the line or on the edge that ends it:
//                   check_csn_idle samples, check_csn_lead end, check_csaat final check
//   E  eot          check_phase
//
// Time-to-cycle conversions (H = (clkdiv+1) * T_PS, Q = H/2; FIDELITY.md Section 3):
//   mS:117-126  2(csnidle+1) samples of csb, Q apart, after the rise on line r
//               -> csb is read on every line r .. r + (csnidle+1)(clkdiv+1) - 1
//   mS:153-163  end_time = time of the start edge + Q, in ns -> the comparison at mS:173-174
//               divides a ns difference by a ps half period: quotient 0 for every trace of at
//               most 1000 lines (B4). The check is vacuous; only the order test mS:182-183 is live.
//   mS:401-432  loop iteration n >= 1 runs on line s + n - 1 (s = line of the fork)
//   mS:434-448  final check reads csb of line s + (csntrail+2)(clkdiv+1)
// All four are independent of T_PS for clkdiv <= 1 and T_PS even or >= 5.
//
// Inputs not read by the checker as it behaves: fullcyc, st_active, sd_o, sd_en, sd_i[3:2],
// cmd_speed and cmd_csaat (used for scn_oob only), T_PS. They are ports so that every model
// shares the port list of INTERFACE.md Section 2.
//
// Bounds (cfg_oob, sticky; oob_id bit in brackets):
//   B1 [0]  clkdiv > 1 or csnlead / csntrail / csnidle > 3
//   B2 [1]  COMMAND write with 2 entries in write_segment_q     [2] more than 8 bytes in rx_data_q
//   B3 [3]  more than 40 samples in one plain_item
//   B4 [4]  line index >= 1000
//   B5 [5]  cmd_len > 3
//   TPS [17] T_PS odd and below 5, or below 2
// Scenario flags (scn_oob, sticky): O2 [6], O3 [7], O4 [8], O5 [9], N2 [10], N3 [11], N4 [12], N5 [18],
//   and with REG_ONLY: R1 [13], R2 [14], R3 [15], R4 [16]. Definitions: FIDELITY.md Section 6.
// Outside the scenario and modelled as stated: cmd_speed != 0 is treated as Standard; cmd_csaat = 1
// is treated as 0 (both raise O2).
`default_nettype none

module spi_host_checker_master #(
  // cfg.en_scb. 0: process_tl_access is never called (cip_base_scoreboard.sv:187, 212), run_phase
  // blocks at mS:82, the monitor pushes no sample (spi_host_env.sv:37-38) but still publishes one
  // item per csb assertion (M:50-62).
  parameter bit       EN_SCB   = 1'b1,
  // cfg.clk_rst_vif.clk_period_ps. Not read by the logic (see the conversions above).
  parameter int       T_PS     = 10000,
  // 1: adds the regression restrictions R1-R4 to scn_oob.
  parameter bit       REG_ONLY = 1'b0,
  // CONTROL EXPERIMENTS ONLY. 0 = the checker as it behaves (binding for every result).
  //   bit 0: check_csn_lead with consistent time units (mS:173-180 as apparently intended)
  //   bit 1: bound stability assertion without the inverted disable (mA:95, 100 as apparently
  //          intended); reads sd_i and sd_en
  parameter bit [1:0] INTENDED = 2'b00
) (
  input  wire logic        clk,
  input  wire logic        rst_n,
  // static configuration (written before line 0; constant afterwards)
  input  wire logic        cpol,
  input  wire logic        cpha,
  input  wire logic        fullcyc,       // not read (stored for coverage only, mS:645)
  input  wire logic [3:0]  csnlead,
  input  wire logic [3:0]  csntrail,
  input  wire logic [3:0]  csnidle,
  input  wire logic [15:0] clkdiv,
  // register-side events
  input  wire logic        tx_wr,
  input  wire logic [31:0] tx_wdata,
  input  wire logic [3:0]  tx_be,
  input  wire logic        cmd_wr,
  input  wire logic [19:0] cmd_len,
  input  wire logic [1:0]  cmd_dir,
  input  wire logic [1:0]  cmd_speed,
  input  wire logic        cmd_csaat,
  input  wire logic        rx_rd,
  input  wire logic [31:0] rx_rdata,
  input  wire logic        eot,
  // design-reported status
  input  wire logic        st_txstall,    // backdoor read of STATUS.TXSTALL (mS:404)
  input  wire logic        st_rxstall,    // backdoor read of STATUS.RXSTALL (mS:404)
  input  wire logic        st_active,     // not read by the checker (N4 only)
  // pins
  input  wire logic        sck,
  input  wire logic        csb,
  input  wire logic [3:0]  sd_o,          // not read (INTENDED[1] excepted: no)
  input  wire logic [3:0]  sd_en,         // read with INTENDED[1] only
  input  wire logic [3:0]  sd_i,          // sio (dv/tb.sv:101, 108-110)

  output logic        chk_err,
  output logic [31:0] n_compared,    // bytes extracted by compare_tx_trans (mS:290) + bytes compared by compare_rx_trans (mS:223)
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
  // compare_tx_trans (mS:300-377)
  logic [1:0]  tx_state_q;
  logic [1:0]  seg_len_q, seg_dir_q;
  logic [31:0] seg_data_q;
  logic [2:0]  seg_n_q;
  logic [1:0]  byte_idx_q;
  // timing threads
  logic [2:0]  idle_rem_q;                       // check_csn_idle: lines of the window that remain
  logic        lead_act_q;                       // check_csn_lead: between negedge csb and the start edge
  logic [3:0]  lead_cnt_q;                       // lines since the negedge of csb (INTENDED[0] only)
  logic        ca_act_q, ca_stall_q, ca_t1_q, ca_edges_q;   // check_csaat
  logic [3:0]  ca_rem_q;
  // stimulus trackers for the flags
  logic        eot_seen_q, prev_tx_q, prev_cmd_q, rise_seen_q;
  logic [1:0]  n_cmd_q, n_tx_q, pend_tx_q;
  logic [3:0]  pend_be_q, since_act_q, since_rise_q;
  logic [2:0]  since_rise1_q;
  logic [9:0]  lc_q;
  // INTENDED[1]
  logic [7:0]  sva_pos_q, sva_neg_q;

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
  logic [2:0]  idle_rem_d;
  logic        lead_act_d;
  logic [3:0]  lead_cnt_d;
  logic        ca_act_d, ca_stall_d, ca_t1_d, ca_edges_d;
  logic [3:0]  ca_rem_d;
  logic        eot_seen_d, prev_tx_d, prev_cmd_d, rise_seen_d;
  logic [1:0]  n_cmd_d, n_tx_d, pend_tx_d;
  logic [3:0]  pend_be_d, since_act_d, since_rise_d;
  logic [2:0]  since_rise1_d;
  logic [9:0]  lc_d;
  logic [7:0]  sva_pos_d, sva_neg_d;

  // temporaries of the combinational process
  logic        fall, rise, edge_, pos, samp, leading, start, stall;
  logic [2:0]  n_ev;
  logic        stop;                  // the simulation has ended (before or on this line)
  logic        lead_end, ca_final, idle_new, ca_new;
  logic [1:0]  st;
  logic [1:0]  pend_tx_v;
  logic [3:0]  pend_be_v;
  logic [4:0]  be_exp;
  logic [7:0]  host_b, dev_b, exp_b, got_b;
  logic        do_byte, seg_done, do_take;
  logic [1:0]  n_pad;
  logic [4:0]  lead_d;
  logic [4:0]  ticks;
  logic [7:0]  sva_cur, sva_past;
  logic        tx_mask_ok;
  logic [4:0]  win;                   // (csn + k)(clkdiv + 1), at most 10 within B1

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
    idle_rem_d = idle_rem_q; lead_act_d = lead_act_q; lead_cnt_d = lead_cnt_q;
    ca_act_d = ca_act_q;     ca_stall_d = ca_stall_q; ca_t1_d = ca_t1_q;       ca_edges_d = ca_edges_q;
    ca_rem_d = ca_rem_q;
    eot_seen_d = eot_seen_q; prev_tx_d = tx_wr;       prev_cmd_d = cmd_wr;     rise_seen_d = rise_seen_q;
    n_cmd_d = n_cmd_q;       n_tx_d = n_tx_q;         pend_tx_d = pend_tx_q;   pend_be_d = pend_be_q;
    since_act_d = since_act_q; since_rise_d = since_rise_q; since_rise1_d = since_rise1_q;
    lc_d = (lc_q == 10'd1000) ? lc_q : lc_q + 10'd1;
    sva_pos_d = sva_pos_q;   sva_neg_d = sva_neg_q;
    item_valid = 1'b0;
    lead_end = 1'b0; ca_final = 1'b0; idle_new = 1'b0; ca_new = 1'b0;
    host_b = '0; dev_b = '0; exp_b = '0; got_b = '0; do_byte = 1'b0; seg_done = 1'b0; do_take = 1'b0;
    n_pad = '0; lead_d = '0; ticks = '0; sva_cur = '0; sva_past = '0; st = tx_state_q; win = '0;
    be_exp = '0; tx_mask_ok = 1'b0;

    // ---------------------------------------------------------------- pin edges
    fall    = csb_p_q & ~csb;
    rise    = ~csb_p_q & csb;
    edge_   = sck_p_q ^ sck;
    pos     = edge_ & sck;
    samp    = edge_ & (pos == (cpol == cpha));     // A:123, wait_sck_edge(SamplingEdge)
    leading = edge_ & (pos == ~cpol);              // A:119-121, LeadingEdge for cpha = 1
    start   = edge_ & ~samp;                       // mS:190-195, wait_start_sck_edge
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
        // scoreboard replaces its plain_item (mS:199-205): samples left in the old item are lost.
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
      // ---- P: check_csn_lead (mS:133-186)
      if (!stop) begin
        if (lead_act_q) begin
          if (rise) begin
            // thread 1 (mS:155) ends the fork before end_time is written: end_time still holds the
            // value of an earlier iteration (0 in the first), end_time > start_time is false
            // (mS:172), `uvm_fatal at mS:183.
            lead_act_d = 1'b0;
            chk_d = 1'b1; err_d[E_LEADORD] = 1'b1; frozen_d = 1'b1; stop = 1'b1;
          end else if (start) begin
            lead_act_d = 1'b0;
            lead_end   = 1'b1;          // end_time = $time after the quarter period (mS:161-163)
          end else begin
            lead_cnt_d = (lead_cnt_q == 4'd15) ? 4'd15 : lead_cnt_q + 4'd1;
          end
        end else if (fall) begin
          lead_act_d = 1'b1;            // @(negedge (&csb)); start_time = $time (mS:145, 153)
          lead_cnt_d = '0;
        end
      end
      // ---- P: check_csaat thread 3 (mS:461) and thread 2 (mS:450-459)
      if (!stop && ca_act_q) begin
        if (csb) begin
          ca_act_d = 1'b0;
        end else if (edge_) begin
          if (ca_edges_q) begin
            ca_act_d = 1'b0;
            chk_d = 1'b1; err_d[E_TICK] = 1'b1; frozen_d = 1'b1; stop = 1'b1;   // mS:458
          end else begin
            ca_edges_d = 1'b1;
          end
        end
      end
      // ---- P: check_csn_idle, @(posedge (&csb)) (mS:112-118)
      if (!stop && idle_rem_q == 3'd0 && rise) begin
        win        = ({1'b0, csnidle} + 5'd1) << clkdiv[0];
        idle_rem_d = win[2:0] - 3'd1;
        idle_new   = 1'b1;
      end

      // ---- P: compare_tx_trans (mS:300-377)
      if (!stop) begin
        if (tx_state_q == TX_WCSB) begin
          // wait(&csb == 0) (mS:317); the thread then waits for a sampling edge of a LATER line
          if (!csb) tx_state_d = TX_WEDGE;
        end else begin
          st = tx_state_q;
          if (st == TX_WEDGE && samp) st = TX_WQ;     // wait_sck_edge(SamplingEdge) returns (mS:326)
          tx_state_d = st;
          if (st == TX_WQ) begin
            if (plain_null_d) begin
              chk_d = 1'b1; err_d[E_NULL] = 1'b1; frozen_d = 1'b1; stop = 1'b1;   // mS:244-245
            end else if (seg_dir_q == 2'd0) begin
              do_byte = (sq_cnt_d >= 6'd1);           // mS:249
            end else begin
              do_byte = (sq_cnt_d >= 6'd8);           // mS:265, Standard
            end
          end
        end
      end
      if (do_byte) begin
        if (seg_dir_q == 2'd0) begin
          // None: one sample popped, nothing compared (mS:248-255)
          sq_h_d   = sq_h_d >> 1;
          sq_v_d   = sq_v_d >> 1;
          sq_cnt_d = sq_cnt_d - 6'd1;
          n_ign_d  = n_ign_d - 16'd1;
        end else begin
          // host_data[7-i] = bus_cycle[0]; device_data[7-i] = bus_cycle[1] (mS:267-277)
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
            // TxOnly, Bidir (mS:332-343). spi_data[i] beyond the queue size reads 0.
            exp_b = ({1'b0, byte_idx_q} < seg_n_q) ? seg_data_q[8*byte_idx_q +: 8] : 8'h00;
            if (host_b != exp_b) begin
              chk_d = 1'b1; err_d[E_TX] = 1'b1; frozen_d = 1'b1; stop = 1'b1;     // mS:336-338
            end
          end
          if (!stop && seg_dir_q[0]) begin
            // RxOnly, Bidir: rx_data_q.push_front(device_data) (mS:347-349)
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
            tx_state_d = csb ? TX_WCSB : TX_WEDGE;    // next wait(&csb == 0) (mS:317)
          end else begin
            seg_done = 1'b1;
          end
        end
      end
      if (seg_done) begin
        // zero padding to a multiple of 4 bytes (mS:352-357)
        n_pad = seg_dir_q[0] ? (2'd3 - seg_len_q) : 2'd0;
        for (int k = 0; k < 3; k++) begin
          if (2'(k) < n_pad) begin
            if (rxq_cnt_d >= 4'd8) oob_d[O_B2R] = 1'b1;
            else                   rxq_cnt_d = rxq_cnt_d + 4'd1;     // bytes above the count are 0
          end
        end
        // fork check_csaat(csaat = 0) (mS:363-369). With csb = 1 thread 3 (mS:461) ends the fork
        // in the time step of the fork.
        if (!csb) begin
          win        = ({1'b0, csntrail} + 5'd2) << clkdiv[0];
          ca_act_d   = 1'b1;
          ca_t1_d    = 1'b1;
          ca_edges_d = 1'b0;
          ca_rem_d   = win[3:0];        // num_times - 1 (mS:389-390)
          ca_stall_d = stall;           // iterations 0 and 1 read STATUS of this line (mS:404)
          ca_new     = 1'b1;
        end
        tx_state_d = TX_IDLE;           // checked_tx_seg_cnt += 1 (mS:371)
        do_take    = (wq_cnt_d != 2'd0);
      end

      // ---- P: the next segment is already queued: pop_front in the same time step (mS:310-312)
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

      // ---- C: check_csaat thread 1, loop iteration of this line (mS:401-432)
      if (!stop && ca_act_d && !ca_new && ca_t1_d) begin
        ca_rem_d = ca_rem_d - 4'd1;
        if (ca_rem_d != 4'd0) begin
          if (stall) ca_stall_d = 1'b1;       // stall_flag is never cleared (mS:397, 413-431)
        end else if (ca_stall_d) begin
          ca_t1_d = 1'b0;                     // i-- in every iteration: the loop never ends
        end else begin
          ca_final = 1'b1;
        end
      end
      // ---- C: RXDATA read, D channel (mS:552-571), compare_rx_trans (mS:209-237)
      if (!stop && rx_rd) begin
        if (rxq_cnt_d == 4'd0) begin
          chk_d = 1'b1; err_d[E_RXQ] = 1'b1; frozen_d = 1'b1; stop = 1'b1;        // mS:219-220
        end else begin
          for (int k = 0; k < 4; k++) begin
            if (!stop) begin
              got_b = rxq_d[7:0];             // pop_back; an empty queue returns 0
              rxq_d = rxq_d >> 8;
              if (rxq_cnt_d != 4'd0) rxq_cnt_d = rxq_cnt_d - 4'd1;
              n_cmp_d = n_cmp_d + 16'd1;
              if (got_b != rx_rdata[8*k +: 8]) begin
                chk_d = 1'b1; err_d[E_RX] = 1'b1; frozen_d = 1'b1; stop = 1'b1;   // mS:226-228
              end
            end
          end
        end
      end
      // ---- C: TXDATA write, A channel (mS:505-529)
      if (!stop && tx_wr) begin
        tx_mask_ok = (tx_be == 4'b1000) || (tx_be == 4'b0100) || (tx_be == 4'b0010) || (tx_be == 4'b0001) ||
                     (tx_be == 4'b1100) || (tx_be == 4'b0110) || (tx_be == 4'b0011) || (tx_be == 4'b1111);   // P:182-183
        if (tx_mask_ok) begin
          for (int k = 0; k < 4; k++) begin
            if (tx_be[k] && hw_n_d != 3'd4) begin
              hw_data_d[8*hw_n_d[1:0] +: 8] = tx_wdata[8*k +: 8];
              hw_n_d = hw_n_d + 3'd1;
            end
          end
        end
      end
      // ---- C: COMMAND write, A channel (mS:656-684)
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
        hw_data_d = '0;                       // new host_wr_segment (mS:682)
        hw_n_d    = '0;
      end
      // ---- C: compare_tx_trans woken by the COMMAND item: wait (write_segment_q.size > 0); pop_front (mS:310-312)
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

      // ---- D: check_csn_idle samples (mS:120-127): `uvm_error. The bench ends at the first
      // uvm_error too (max_quit_count = 1, dv_base_test.sv:14, 115-116).
      if (!stop && idle_rem_q != 3'd0) begin
        if (!csb) begin
          chk_d = 1'b1; err_d[E_IDLE] = 1'b1; frozen_d = 1'b1; stop = 1'b1;       // mS:123-125
        end else begin
          idle_rem_d = idle_rem_q - 3'd1;
        end
      end
      // ---- D: check_csn_lead comparison (mS:172-181)
      if (!stop && lead_end && INTENDED[0]) begin
        // CONTROL ONLY: both operands in ps. ticks = floor((d * T_PS + Q) / H).
        lead_d = {1'b0, lead_cnt_q} + 5'd1;
        ticks  = clkdiv[0] ? ((lead_d + 5'd1) >> 1) : lead_d;
        if (ticks > {1'b0, csnlead} + 5'd1) begin
          chk_d = 1'b1; err_d[E_LEADCNT] = 1'b1; frozen_d = 1'b1; stop = 1'b1;    // mS:175-179
        end
      end
      // as it behaves: actual_clk_ticks = 0 for every trace within B4; no report.
      // ---- D: check_csaat final check (mS:434-448)
      if (!stop && ca_final) begin
        ca_t1_d = 1'b0;
        if (ca_act_d && !csb) begin
          ca_act_d = 1'b0;
          chk_d = 1'b1; err_d[E_TRAIL] = 1'b1; frozen_d = 1'b1; stop = 1'b1;      // mS:445-447
        end
      end
    end

    // ---- CONTROL ONLY: bound stability assertion as apparently intended (mA:94-120)
    // An independent checker: it evaluates the line of a fatal report as well.
    if (INTENDED[1] && !(done_q | frozen_q) && edge_) begin
      sva_cur  = {sdi_p_q, sden_p_q};
      sva_past = sck ? sva_pos_q : sva_neg_q;
      if (sck) sva_pos_d = sva_cur;
      else     sva_neg_d = sva_cur;
      if (!csb_p_q && (sck == (cpol == cpha)) && sva_cur != sva_past) begin
        chk_d = 1'b1; err_d[E_SVA] = 1'b1;
      end
    end

    // ---- E: check_phase (mS:817-831)
    if (eot && !stop) begin
      if (EN_SCB) begin
        if (tx_state_d != TX_IDLE) begin
          // in_tx_seg_cnt != checked_tx_seg_cnt (mS:820): a segment was taken and not completed
          chk_d = 1'b1; err_d[E_EOTCNT] = 1'b1; frozen_d = 1'b1;
        end else begin
          if (wq_cnt_d != 2'd0) begin
            chk_d = 1'b1; err_d[E_EOTQ] = 1'b1;                                   // mS:824
          end
          if (rxq_cnt_d != 4'd0) begin
            chk_d = 1'b1; err_d[E_EOTRX] = 1'b1; frozen_d = 1'b1;                 // mS:827-830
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
      idle_rem_q <= '0; lead_act_q <= 1'b0; lead_cnt_q <= '0;
      ca_act_q <= 1'b0; ca_stall_q <= 1'b0; ca_t1_q <= 1'b0; ca_edges_q <= 1'b0; ca_rem_q <= '0;
      eot_seen_q <= 1'b0; prev_tx_q <= 1'b0; prev_cmd_q <= 1'b0; rise_seen_q <= 1'b0;
      n_cmd_q <= '0;    n_tx_q <= '0;     pend_tx_q <= '0;  pend_be_q <= '0;
      since_act_q <= 4'd15; since_rise_q <= '0; since_rise1_q <= '0;
      lc_q <= '0;
      sva_pos_q <= '0;  sva_neg_q <= '0;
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
      idle_rem_q <= idle_rem_d; lead_act_q <= lead_act_d; lead_cnt_q <= lead_cnt_d;
      ca_act_q <= ca_act_d; ca_stall_q <= ca_stall_d; ca_t1_q <= ca_t1_d; ca_edges_q <= ca_edges_d;
      ca_rem_q <= ca_rem_d;
      eot_seen_q <= eot_seen_d; prev_tx_q <= prev_tx_d; prev_cmd_q <= prev_cmd_d; rise_seen_q <= rise_seen_d;
      n_cmd_q <= n_cmd_d;  n_tx_q <= n_tx_d;    pend_tx_q <= pend_tx_d; pend_be_q <= pend_be_d;
      since_act_q <= since_act_d; since_rise_q <= since_rise_d; since_rise1_q <= since_rise1_d;
      lc_q <= lc_d;
      sva_pos_q <= sva_pos_d; sva_neg_q <= sva_neg_d;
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
  assign unused = ^{fullcyc, sd_o, clkdiv[15:1]};

endmodule

`default_nettype wire
