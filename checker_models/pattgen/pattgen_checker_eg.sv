// Synthesizable single-channel port of the OpenTitan PATTGEN UVM checker, *earlgrey_1.0.0*
// version (lowRISC/opentitan 5f6c2406208a86f0c9e5b9fc4893ed08c0912d1f), channel 0:
//   artifacts/opentitan_pattgen/earlgrey_1.0.0/pattgen_agent/pattgen_monitor.sv     (monitor,    "M:")
//   artifacts/opentitan_pattgen/earlgrey_1.0.0/pattgen_agent/pattgen_item.sv        (item,       "I:")
//   artifacts/opentitan_pattgen/earlgrey_1.0.0/pattgen_agent/pattgen_agent_cfg.sv   (agent cfg,  "A:")
//   artifacts/opentitan_pattgen/earlgrey_1.0.0/dv/env/pattgen_scoreboard.sv         (scoreboard, "S:")
//   artifacts/opentitan_pattgen/earlgrey_1.0.0/dv/env/pattgen_channel_cfg.sv        (model cfg,  "C:")
//   artifacts/opentitan_pattgen/earlgrey_1.0.0/dv/env/seq_lib/pattgen_base_vseq.sv  (sequence,   "V:")
//
// Relation to pattgen_checker_master.sv: the state machine is identical.  The monitor, item,
// agent cfg and channel cfg files of the two versions differ only in one comment word; the
// scoreboard methods process_tl_access, compare_trans and generate_exp_items are statement-for-
// statement the same (FIDELITY.md Section 4.3).  The differences between the versions lie in
// the sequence (when cfg_upd occurs relative to the CTRL write: V:119-120 here, V:221-226 in
// master) and in mid-test reset handling (S:32-46 here), which is outside the scenario.  Only the
// citations differ between the two files.
//
// FIDELITY: the behaviour of the UVM code is reproduced as-is, including apparent defects.
// chk_err is sticky and becomes 1 in the step in which the scoreboard would execute `uvm_error
// (S:205-207) or, at the step with eot = 1, in which check_phase (S:246-252) would report a
// non-empty exp_item_q or item_fifo.  Mapping table, abstractions, start-up analysis and open
// questions: checker_models/pattgen/FIDELITY.md.
//
// Timing convention (harness/pattgen/INTERFACE.md Section 3): every always_ff fires on the posedge
// that ENDS the current step; the inputs of step i are trace line i.  All outputs are
// combinational "after processing this step" values.  A pcl edge "on line i" is
// pcl[i-1] != pcl[i], with pcl[-1] = 0 (binding: harness/replay_pattgen/SAMPLING.md Section 2).
// The monitor waits for an edge from the release of reset (M:26, M:176); a pin that is 1 on
// line 0 has risen.  At an edge on line i the monitor reads pda of line i (settled by execution).
//
// cfg_upd sampled while rst_n = 0 presets the agent cfg: update_pattgen_agent_cfg has run
// before line 0 (the default position of the replay plan).
//
// Inputs not read by the checker: prediv, inact_pcl, inact_pda, enable, intr_done.  They are
// ports only so that every model shares the INTERFACE.md port list.
//
// Bounds assumed by this port (cfg_oob flags a violation, sticky):
//   B1  at most 4 published-but-uncompared monitor items (1 held by compare_trans + 3 in the FIFO)
//   B2  at most 15 entries in exp_item_q
// No bound is assumed on len, reps or data: all counters have the full register widths and the
// compare path contains no multiplier or divider (the multiplier of exp_len is debug-only and is
// removed with DEBUG = 0).
`default_nettype none

module pattgen_checker_eg #(
  // cfg.en_scb.  0: the monitor is blocked at M:47 (cfg.en_monitor = cfg.en_scb, V:63) and
  // process_tl_access is never called (cip_base_scoreboard.sv:187,208 at 5f6c2406); the checker is inert.
  parameter bit EN_SCB    = 1'b1,
  // Q1 (FIDELITY.md Section 9), settled by execution: `bit_o = cfg.vif.pda_tx` (M:132) reads
  // line i at a pcl edge on line i.  0: line i (binding).  1: line i-1 (sensitivity runs only).
  parameter bit PDA_PREV  = 1'b0,
  // Open question Q2: order, within one step, of the monitor's pin-edge processing and of the
  // sequence-side events.  0: pin edge first (the convention of the replay engine and of
  // SAMPLING.md Section 2).  1: sequence-side events first (sensitivity runs only).
  parameter bit SEQ_FIRST = 1'b0,
  // 1: drive the debug-only outputs item_len/item_bits/exp_len/exp_pat; 0: tie them to 0.
  parameter bit DEBUG     = 1'b1
) (
  input  wire logic        clk,
  input  wire logic        rst_n,
  // static configuration (constant after reset; written while the channel is disabled)
  input  wire logic [31:0] prediv,       // not read: no period check is active (M:153, chk_prediv)
  input  wire logic [5:0]  len,          // SIZE.LEN_CH0
  input  wire logic [9:0]  reps,         // SIZE.REPS_CH0
  input  wire logic [63:0] data,         // {DATA_CH0_1, DATA_CH0_0}
  input  wire logic        polarity,     // CTRL.POLARITY_CH0
  input  wire logic        inact_pcl,    // not read
  input  wire logic        inact_pda,    // not read
  // dynamic
  input  wire logic        enable,       // not read (core-domain CTRL.ENABLE_CH0)
  input  wire logic        intr_done,    // not read (the checker uses the INTR_STATE read, done_seen)
  input  wire logic        pcl,
  input  wire logic        pda,
  // checker-side events (harness/pattgen/INTERFACE_CHECKER.md)
  input  wire logic        done_seen,    // INTR_STATE read returned done_ch0 = 1: scoreboard S:162-169,
                                         //   sequence sets cfg.channel_done (V:222)
  input  wire logic        eot,          // final step: check_phase (S:246-252)
  // TL-side / sequence-side events (FIDELITY.md Section 3)
  input  wire logic        en_tl,        // scoreboard processes a CTRL write with enable_ch0 = 1 (S:103-115)
  input  wire logic        dis_tl,       // scoreboard processes a CTRL write with enable_ch0 = 0 (S:116-122)
  input  wire logic        cfg_upd,      // sequence runs update_pattgen_agent_cfg (V:387-392)
  input  wire logic        done_clr,     // sequence writes cfg.channel_done = 0 (V:256)
  input  wire logic        err_inj,      // level of cfg.error_injected[0] (V:213, V:225)
  input  wire logic        rd0_seen,     // INTR_STATE read returned done_ch0 = 0: scoreboard S:163
                                         //   clears channel_cfg[0].stop

  output logic        chk_err,
  output logic [31:0] n_compared,   // executions of dut_item.compare(exp_item), S:205
  output logic [31:0] n_ignored,    // "drop exp_item" executions, S:231
  output logic        item_valid,   // the monitor executes item_port.write in this step, M:72
  // observed item (valid when item_valid)
  output logic [16:0] item_len,     // dut_item.data_q.size()                      (DEBUG)
  output logic [63:0] item_bits,    // dut_item.data_q[0..63], bit n at index n    (DEBUG)
  output logic        item_match,   // item equals the expectation exp_len/exp_pat
  // scoreboard expectation (static in this scenario)
  output logic [16:0] exp_len,      // (len+1)*(reps+1)                            (DEBUG)
  output logic [63:0] exp_pat,      // one repetition: data[len:0]                 (DEBUG)
  output logic        cmp_valid,    // compare() executes in this step, S:205
  output logic        cmp_match,    // its result
  // error causes (sticky)
  output logic        err_cmp,      // S:205-207 item mismatch
  output logic        err_eot_exp,  // S:249 exp_item_q not empty at end of test
  output logic        err_eot_fifo, // S:250 item_fifo not empty at end of test
  // state for debugging
  output logic [31:0] n_mon_dropped,// monitor iterations that ended without item_port.write
  output logic        mon_bit_valid,// the monitor pushes a bit in this step, M:63
  output logic        mon_bit,      // its value
  output logic        mon_wait_done,// monitor blocked in wait(cfg.channel_done), M:68
  output logic        sb_start,     // channel_cfg[0].start
  output logic        sb_stop,      // channel_cfg[0].stop
  output logic [3:0]  exp_q_cnt,    // exp_item_q[0].size()
  output logic [2:0]  dut_q_cnt,    // item_fifo[0].used() + (1 if compare_trans holds a dut_item)
  output logic        cfg_oob,      // bound B1 or B2 violated (sticky)
  output logic        scn_oob       // scenario assumption violated (sticky), FIDELITY.md Section 6
);

  // ------------------------------------------------------------------------------------------
  // State
  // ------------------------------------------------------------------------------------------
  logic        ended_q;                 // eot processed; the simulation is over
  logic        pcl_prev_q, pda_prev_q;     // pin values of the previous line; 0 before line 0
  // agent cfg written by the sequence (A:11-15)
  logic        cfg_len_set_q;           // cfg.length[0] == (len+1)*(reps+1); otherwise 0
  logic        cfg_pol_q;               // cfg.polarity[0]
  logic        chan_done_q;             // cfg.channel_done[0]
  logic        err_q;                   // cfg.error_injected[0]
  // monitor iteration (M:46-87)
  logic        mon_wait_q;              // blocked at M:68
  logic        errp_q;                  // error_channel_process is past M:104
  logic [10:0] bc_r_q;                  // bit_cnt = bc_r*(len+1) + bc_l
  logic [5:0]  bc_l_q;
  logic        bad_q;                   // a captured bit differs from data[n mod (len+1)]
  logic [16:0] qn_q;                    // data_q.size()            (DEBUG)
  logic [63:0] bits_q;                  // data_q[0..63]            (DEBUG)
  // scoreboard
  logic        start_q, stop_q;
  logic [3:0]  exp_cnt_q;
  logic [2:0]  dq_cnt_q;
  logic [3:0]  dq_match_q;              // match flag of each pending monitor item, head at [0]
  // verdict
  logic        err_cmp_q, err_eot_exp_q, err_eot_fifo_q, cfg_oob_q, scn_oob_q;
  logic [31:0] n_cmp_q, n_ign_q, n_drop_q;

  // next-state / working variables
  logic        ended_n;
  logic        cfg_len_set_n, cfg_pol_n, chan_done_n, err_n;
  logic        mon_wait_n, errp_n, bad_n;
  logic [10:0] bc_r_n;
  logic [5:0]  bc_l_n;
  logic [16:0] qn_n;
  logic [63:0] bits_n;
  logic        start_n, stop_n;
  logic [3:0]  exp_cnt_n;
  logic [2:0]  dq_cnt_n;
  logic [3:0]  dq_match_n;
  logic        err_cmp_n, err_eot_exp_n, err_eot_fifo_n, cfg_oob_n, scn_oob_n;
  logic [31:0] n_cmp_n, n_ign_n, n_drop_n;
  logic        sbit, edge_sel;

  wire  [10:0] reps_p1 = {1'b0, reps} + 11'd1;

  // M:68-77.  Executed whenever the monitor may be blocked at M:68 with cfg.channel_done set.
  // Publish: item_port.write (M:72), cfg.channel_done = 0 (M:76).  The loop body then ends, the
  // join_any at M:83 returns, and the forever loop creates a new item (M:46-49).
`define PG_RESOLVE \
    if (mon_wait_n && chan_done_n) begin \
      if (!err_n) begin \
        item_valid = 1'b1; \
        item_match = (bc_r_n == reps_p1) && !bad_n; \
        if (DEBUG) begin item_len = qn_n; item_bits = bits_n; end \
        if (dq_cnt_n == 3'd4) cfg_oob_n = 1'b1; \
        else begin \
          dq_match_n[dq_cnt_n[1:0]] = item_match; \
          dq_cnt_n = dq_cnt_n + 3'd1; \
        end \
        chan_done_n = 1'b0; \
      end else begin \
        n_drop_n = n_drop_n + 32'd1; \
      end \
      mon_wait_n = 1'b0; errp_n = 1'b0; bad_n = 1'b0; \
      bc_r_n = 11'd0; bc_l_n = 6'd0; qn_n = 17'd0; bits_n = 64'd0; \
    end

  // Monitor pin step: get_pcl_edge (M:172-178), sample (M:132), push (M:63-64), loop test (M:65).
`define PG_PIN_STEP \
    edge_sel = cfg_pol_n ? (pcl_prev_q && !pcl) : (!pcl_prev_q && pcl); \
    if (edge_sel && !mon_wait_n) begin \
      sbit = PDA_PREV ? pda_prev_q : pda; \
      mon_bit_valid = 1'b1; \
      mon_bit = sbit; \
      if (sbit != data[bc_l_n]) bad_n = 1'b1; \
      if (DEBUG) begin \
        if (qn_n < 17'd64) bits_n[qn_n[5:0]] = sbit; \
        qn_n = qn_n + 17'd1; \
      end \
      if (bc_l_n == len) begin bc_l_n = 6'd0; bc_r_n = bc_r_n + 11'd1; end \
      else bc_l_n = bc_l_n + 6'd1; \
      if (!cfg_len_set_n || (bc_r_n == reps_p1)) mon_wait_n = 1'b1; \
    end \
    `PG_RESOLVE

  // Sequence-side and TL-side events of this step, in the fixed order of the sequence:
  // cfg_upd, err_inj edge, en_tl, rd0_seen, done_seen, dis_tl, done_clr.
`define PG_SEQ_STEP \
    if (cfg_upd) begin cfg_len_set_n = 1'b1; cfg_pol_n = polarity; end   /* V:387-392 */ \
    if (err_inj && !err_n) begin                                          /* V:213 -> M:104-105 */ \
      if (!errp_n) begin errp_n = 1'b1; bc_r_n = 11'd0; bc_l_n = 6'd0; end \
    end else if (!err_inj && err_n) begin                                 /* V:225 -> M:108, M:83-84 */ \
      if (errp_n) begin \
        n_drop_n = n_drop_n + 32'd1; \
        mon_wait_n = 1'b0; errp_n = 1'b0; bad_n = 1'b0; \
        bc_r_n = 11'd0; bc_l_n = 6'd0; qn_n = 17'd0; bits_n = 64'd0; \
      end \
    end \
    err_n = err_inj; \
    if ((done_seen && en_tl) || (done_seen && dis_tl) || (en_tl && dis_tl) || \
        (rd0_seen && (done_seen || en_tl || dis_tl)) || \
        (done_seen && done_clr)) scn_oob_n = 1'b1; \
    if (en_tl && !start_n && !stop_n) start_n = 1'b1;                     /* S:112-113 */ \
    if (rd0_seen) stop_n = 1'b0;                                          /* S:163, done_ch0 = 0 */ \
    if (done_seen) begin \
      chan_done_n = 1'b1;                                                 /* V:222 */ \
      stop_n = 1'b1;                                                      /* S:163 */ \
      if (start_n) begin                                                  /* S:216-234 */ \
        if (exp_cnt_n == 4'd15) cfg_oob_n = 1'b1; \
        else exp_cnt_n = exp_cnt_n + 4'd1; \
        start_n = 1'b0; stop_n = 1'b0;                                    /* S:233, C:27-30 */ \
      end \
    end \
    `PG_RESOLVE \
    if (dis_tl && start_n && !stop_n) begin                               /* S:117-121, S:230-233 */ \
      n_ign_n = n_ign_n + 32'd1; \
      start_n = 1'b0; stop_n = 1'b0; \
    end \
    if (done_clr) chan_done_n = 1'b0;                                     /* V:256 */

  always_comb begin
    ended_n       = ended_q;
    cfg_len_set_n = cfg_len_set_q;  cfg_pol_n = cfg_pol_q;
    chan_done_n   = chan_done_q;    err_n     = err_q;
    mon_wait_n    = mon_wait_q;     errp_n    = errp_q;      bad_n = bad_q;
    bc_r_n        = bc_r_q;         bc_l_n    = bc_l_q;
    qn_n          = qn_q;           bits_n    = bits_q;
    start_n       = start_q;        stop_n    = stop_q;
    exp_cnt_n     = exp_cnt_q;      dq_cnt_n  = dq_cnt_q;    dq_match_n = dq_match_q;
    err_cmp_n     = err_cmp_q;      err_eot_exp_n = err_eot_exp_q;
    err_eot_fifo_n = err_eot_fifo_q;
    cfg_oob_n     = cfg_oob_q;      scn_oob_n = scn_oob_q;
    n_cmp_n       = n_cmp_q;        n_ign_n   = n_ign_q;     n_drop_n = n_drop_q;

    item_valid    = 1'b0;
    item_match    = 1'b0;
    item_len      = 17'd0;
    item_bits     = 64'd0;
    cmp_valid     = 1'b0;
    cmp_match     = 1'b0;
    mon_bit_valid = 1'b0;
    mon_bit       = 1'b0;
    sbit          = 1'b0;
    edge_sel      = 1'b0;

    if (rst_n && !ended_q && EN_SCB) begin
      if (SEQ_FIRST) begin
        `PG_SEQ_STEP
        `PG_PIN_STEP
      end else begin
        `PG_PIN_STEP
        `PG_SEQ_STEP
      end

      // compare_trans (S:200-212): item_fifo.get, wait for exp_item_q, pop_front, compare.
      if ((dq_cnt_n != 3'd0) && (exp_cnt_n != 4'd0)) begin
        cmp_valid  = 1'b1;
        cmp_match  = dq_match_n[0];
        n_cmp_n    = n_cmp_n + 32'd1;
        if (!cmp_match) err_cmp_n = 1'b1;
        dq_match_n = {1'b0, dq_match_n[3:1]};
        dq_cnt_n   = dq_cnt_n - 3'd1;
        exp_cnt_n  = exp_cnt_n - 4'd1;
      end
    end

    // check_phase (S:246-252).  One monitor item taken by item_fifo.get (S:201) and still waiting
    // at S:202 is in neither container and is not reported.
    if (rst_n && !ended_q && eot) begin
      if (exp_cnt_n != 4'd0) err_eot_exp_n  = 1'b1;
      if (dq_cnt_n > 3'd1)   err_eot_fifo_n = 1'b1;
      ended_n = 1'b1;
    end
  end

`undef PG_RESOLVE
`undef PG_PIN_STEP
`undef PG_SEQ_STEP

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      // Time-0 state.  Declaration values: A:11-15 (agent cfg), C:9-11 (start/stop), M:49.
      ended_q        <= 1'b0;
      // Pins before line 0: reset value of the output flops (SAMPLING.md Section 2).
      pcl_prev_q     <= 1'b0;
      pda_prev_q     <= 1'b0;
      // cfg_upd during reset: update_pattgen_agent_cfg before line 0.
      cfg_len_set_q  <= EN_SCB & cfg_upd;
      cfg_pol_q      <= EN_SCB & cfg_upd & polarity;
      chan_done_q    <= 1'b0;
      err_q          <= 1'b0;
      mon_wait_q     <= 1'b0;
      errp_q         <= 1'b0;
      bad_q          <= 1'b0;
      bc_r_q         <= 11'd0;
      bc_l_q         <= 6'd0;
      qn_q           <= 17'd0;
      bits_q         <= 64'd0;
      start_q        <= 1'b0;
      stop_q         <= 1'b0;
      exp_cnt_q      <= 4'd0;
      dq_cnt_q       <= 3'd0;
      dq_match_q     <= 4'd0;
      err_cmp_q      <= 1'b0;
      err_eot_exp_q  <= 1'b0;
      err_eot_fifo_q <= 1'b0;
      cfg_oob_q      <= 1'b0;
      scn_oob_q      <= 1'b0;
      n_cmp_q        <= 32'd0;
      n_ign_q        <= 32'd0;
      n_drop_q       <= 32'd0;
    end else begin
      ended_q        <= ended_n;
      if (!ended_q) begin
        pcl_prev_q   <= pcl;
        pda_prev_q   <= pda;
      end
      cfg_len_set_q  <= cfg_len_set_n;
      cfg_pol_q      <= cfg_pol_n;
      chan_done_q    <= chan_done_n;
      err_q          <= err_n;
      mon_wait_q     <= mon_wait_n;
      errp_q         <= errp_n;
      bad_q          <= bad_n;
      bc_r_q         <= bc_r_n;
      bc_l_q         <= bc_l_n;
      qn_q           <= qn_n;
      bits_q         <= bits_n;
      start_q        <= start_n;
      stop_q         <= stop_n;
      exp_cnt_q      <= exp_cnt_n;
      dq_cnt_q       <= dq_cnt_n;
      dq_match_q     <= dq_match_n;
      err_cmp_q      <= err_cmp_n;
      err_eot_exp_q  <= err_eot_exp_n;
      err_eot_fifo_q <= err_eot_fifo_n;
      cfg_oob_q      <= cfg_oob_n;
      scn_oob_q      <= scn_oob_n;
      n_cmp_q        <= n_cmp_n;
      n_ign_q        <= n_ign_n;
      n_drop_q       <= n_drop_n;
    end
  end

  // ------------------------------------------------------------------------------------------
  // Outputs ("after processing this step")
  // ------------------------------------------------------------------------------------------
  assign err_cmp       = err_cmp_n;
  assign err_eot_exp   = err_eot_exp_n;
  assign err_eot_fifo  = err_eot_fifo_n;
  assign chk_err       = err_cmp_n | err_eot_exp_n | err_eot_fifo_n;
  assign n_compared    = n_cmp_n;
  assign n_ignored     = n_ign_n;
  assign n_mon_dropped = n_drop_n;
  assign mon_wait_done = mon_wait_n;
  assign sb_start      = start_n;
  assign sb_stop       = stop_n;
  assign exp_q_cnt     = exp_cnt_n;
  assign dut_q_cnt     = dq_cnt_n;
  assign cfg_oob       = cfg_oob_n;
  assign scn_oob       = scn_oob_n;

  // Debug view of the expectation built by generate_exp_items (S:222-226):
  // data_q = { data[0..len] } repeated reps+1 times.
  generate
    if (DEBUG) begin : g_dbg
      wire [6:0]  len_p1 = {1'b0, len} + 7'd1;
      assign exp_len = len_p1 * reps_p1;
      assign exp_pat = data & ~(64'hFFFF_FFFF_FFFF_FFFE << len);
    end else begin : g_nodbg
      assign exp_len = 17'd0;
      assign exp_pat = 64'd0;
    end
  endgenerate

  // Inputs that the checker does not read.
  wire unused_inputs = &{1'b0, prediv, inact_pcl, inact_pda, enable, intr_done, clk};

endmodule

`default_nettype wire
