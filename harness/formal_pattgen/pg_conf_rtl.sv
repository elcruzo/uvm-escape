// Completeness query for the PATTGEN checker with the real design in the loop (experiment E06,
// stage family B; the PATTGEN analogue of harness/formal/conf_rtl.sv).
//
//   free configuration, enable time, clear and disable lags
//        ──► real pattgen_core (rtl_harness/pattgen/pattgen_rtl_wrap.sv, sv2v translation)
//                 ──► enable, intr_done, pcl, pda
//                        ├──► checker port (checker_models/pattgen)  ──► chk_err, n_compared
//                        └──► spec oracle  (spec_pattgen), two instances: LAT_OPEN = 1 and 0
//   free checker-side event times within what pattgen_base_vseq can produce:
//        agent_at  line of update_pattgen_agent_cfg  (cfg_upd)
//        done_lag  INTR_STATE read returning 1, lines after the first intr_done line (>= 2)
//        cd0_lag   cfg.channel_done = 0, lines after the disable write (>= 1)
//        eot_lag   end of test, lines after cd0 (>= 1)
//        rd0_seen  INTR_STATE polls returning 0 between the enable write and the done read
//   en_tl / dis_tl are the first line with enable = 1 / the first line on which enable has
//   fallen (lead 0, harness/pattgen/INTERFACE_CHECKER.md, binding item 2).
//
// Trace line i is solver step i + 1; step 0 is the reset step.  All bookkeeping is gated on
// rst_n (machine registers are arbitrary at step 0).
//
// Covers
//   c_reject        the checker rejects the real design.
//   c_reject_clean  as above and neither oracle layer objects (candidate false alarm).
//   c_vac           a trace ends accepted with exactly one compare (vacuity witness).
//   c_few           universal vacuity control: at step P_END some trace has not ended accepted
//                   with one compare.  UNREACHED together with an unreached c_reject is the
//                   bounded guarantee: every trace of the space ends by line P_END - 1, accepted,
//                   with one item compared.
//   c_specviol      the oracle (LAT_OPEN = 1) reports a specification violation of the real RTL.
//   c_specviol_lb   the same with LAT_OPEN = 0.
// Defines: CHECKER_EG (earlgrey port, earlgrey documentation, earlgrey agent position);
//          X_IDLE_EDGE, X_AGENT_LATE (classes F1, F2 of docs/RESULTS_E06.md); PDA0; REG_RANGE
//          (inactive levels 0, the regression constraint pattgen_channel_cfg.sv:22-25).
// Parameters (define P_<NAME>): see the defaults below.
`default_nettype none
`ifndef P_MAX_PREDIV
 `define P_MAX_PREDIV 1
`endif
`ifndef P_MAX_LEN
 `define P_MAX_LEN 3
`endif
`ifndef P_MIN_LEN
 `define P_MIN_LEN 0
`endif
`ifndef P_MAX_REPS
 `define P_MAX_REPS 1
`endif
`ifndef P_MIN_EN_AT
 `define P_MIN_EN_AT 13
`endif
`ifndef P_MAX_EN_AT
 `define P_MAX_EN_AT 15
`endif
// update_pattgen_agent_cfg: earlgrey runs it before the CTRL write (line 10); master after the
// CTRL response, line 12 + d, d = d_ready delay (harness/replay_pattgen/README.md Section 5.4).
`ifndef P_MIN_AGENT
 `ifdef CHECKER_EG
  `define P_MIN_AGENT 10
 `else
  `define P_MIN_AGENT 12
 `endif
`endif
`ifndef P_MAX_AGENT
 `ifdef CHECKER_EG
  `define P_MAX_AGENT 10
 `else
  `define P_MAX_AGENT 14
 `endif
`endif
`ifndef P_MAX_DONE_LAG
 `define P_MAX_DONE_LAG 3
`endif
`ifndef P_MAX_CLR_GAP
 `define P_MAX_CLR_GAP 2
`endif
`ifndef P_MAX_DIS_GAP
 `define P_MAX_DIS_GAP 3
`endif
`ifndef P_MAX_CD0
 `define P_MAX_CD0 2
`endif
`ifndef P_MAX_EOT
 `define P_MAX_EOT 2
`endif
`ifndef P_END
 `define P_END 255
`endif
module pg_conf_rtl (
  input wire clk
);
  (* anyconst *) reg [31:0] prediv;
  (* anyconst *) reg [5:0]  len;
  (* anyconst *) reg [9:0]  reps;
  (* anyconst *) reg [63:0] data;
  (* anyconst *) reg        polarity;
  (* anyconst *) reg        inact_pcl;
  (* anyconst *) reg        inact_pda;
  (* anyconst *) reg [7:0]  en_at;      // first line with enable = 1
  (* anyconst *) reg [3:0]  done_lag;   // done read: lines after the first intr_done line
  (* anyconst *) reg [3:0]  clr_gap;    // intr_done is 0 again: lines after the done read
  (* anyconst *) reg [3:0]  dis_gap;    // enable is 0 again: lines after the clear
  (* anyconst *) reg [7:0]  agent_at;   // line of update_pattgen_agent_cfg
  (* anyconst *) reg [3:0]  cd0_lag;
  (* anyconst *) reg [3:0]  eot_lag;
  (* anyseq *)   reg        poll;       // INTR_STATE read returning 0

  reg [8:0] t = 9'd0;                   // t = 0: reset step; trace line = t - 1
  always @(posedge clk) if (t != 9'h1ff) t <= t + 9'd1;
  wire       rst_n = (t != 9'd0);
  wire [8:0] line  = t - 9'd1;

  wire [15:0] clr_lag = {12'd0, done_lag} + {12'd0, clr_gap};
  wire [15:0] dis_lag = clr_lag + {12'd0, dis_gap};

  always @(*) begin
    assume (prediv <= `P_MAX_PREDIV);
    assume (len <= `P_MAX_LEN && len >= `P_MIN_LEN);
    assume (reps <= `P_MAX_REPS);
    assume (en_at >= `P_MIN_EN_AT && en_at <= `P_MAX_EN_AT);
    assume (agent_at >= `P_MIN_AGENT && agent_at <= `P_MAX_AGENT);
    assume (en_at > agent_at);                       // V:226 precedes V:253 (eV:119, eV:175)
    assume (done_lag >= 4'd2 && done_lag <= `P_MAX_DONE_LAG);   // INTERFACE_CHECKER.md item 3
    assume (clr_gap >= 4'd1 && clr_gap <= `P_MAX_CLR_GAP);      // replay README 5.2 item 5
    assume (dis_gap >= 4'd2 && dis_gap <= `P_MAX_DIS_GAP);
    assume (cd0_lag >= 4'd1 && cd0_lag <= `P_MAX_CD0);          // V:343 after the DIS response
    assume (eot_lag >= 4'd1 && eot_lag <= `P_MAX_EOT);
`ifdef REG_RANGE
    assume (!inact_pcl && !inact_pda);
`endif
`ifdef PDA0
    // Race-free witnesses of class F1: with INACTIVE_LEVEL_PDA = 0 pda does not change on the
    // line of the idle-level edge of pcl (SAMPLING.md Section 5 item 4).
    assume (!inact_pda);
`endif
`ifdef X_IDLE_EDGE
    // Class F1: polarity 0 with INACTIVE_LEVEL_PCL = 1.  The rise of pcl to its idle level is a
    // sampling edge of the monitor (M:172-178).
    assume (!(inact_pcl && !polarity));
`endif
`ifdef X_AGENT_LATE
    // Class F2: INACTIVE_LEVEL_PCL = 1 and update_pattgen_agent_cfg not before the line on which
    // the pin reacts to the CTRL write (line 13).  The monitor then takes the edge with
    // cfg.polarity = 0 and cfg.length = 0 (M:57-65).
    assume (!(inact_pcl && agent_at >= 8'd13));
`endif
  end

  wire enable, intr_done, pcl, pda, intr_pin;
  pattgen_rtl_wrap u_dut (
    .clk(clk), .rst_n(rst_n), .prediv(prediv), .len(len), .reps(reps), .data(data),
    .polarity(polarity), .inact_pcl(inact_pcl), .inact_pda(inact_pda),
    .en_at({8'd0, en_at}), .clr_lag(clr_lag), .dis_lag(dis_lag),
    .enable(enable), .intr_done(intr_done), .pcl(pcl), .pda(pda), .intr_pin(intr_pin)
  );

  // ---------------------------------------------------------------------------------------
  // Checker-side events
  // ---------------------------------------------------------------------------------------
  reg       en_prev, en_seen, done_any, dis_seen, rd1_done, eot_done;
  reg [7:0] since_done, since_dis;
  wire en_tl     = rst_n && enable && !en_prev;
  wire dis_tl    = rst_n && !enable && en_prev;
  wire done_now  = rst_n && (intr_done || done_any);           // first intr_done line: since_done = 0
  wire done_seen = done_now && !rd1_done && (since_done == {4'd0, done_lag});
  wire dis_now   = dis_tl || dis_seen;
  wire done_clr  = dis_now && (since_dis == {4'd0, cd0_lag});
  wire eot       = dis_now && !eot_done && (since_dis == {4'd0, cd0_lag} + {4'd0, eot_lag});
  wire cfg_upd   = rst_n && (line == {1'b0, agent_at});
  wire rd0_seen  = rst_n && poll;
  always @(posedge clk) begin
    if (!rst_n) begin
      en_prev <= 1'b0; en_seen <= 1'b0; done_any <= 1'b0; dis_seen <= 1'b0; rd1_done <= 1'b0;
      eot_done <= 1'b0; since_done <= 8'd0; since_dis <= 8'd0;
    end else begin
      en_prev <= enable;
      if (enable) en_seen <= 1'b1;
      if (intr_done) done_any <= 1'b1;
      if (done_now && since_done != 8'hff) since_done <= since_done + 8'd1;
      if (done_seen) rd1_done <= 1'b1;
      if (dis_tl) dis_seen <= 1'b1;
      if (dis_now && since_dis != 8'hff) since_dis <= since_dis + 8'd1;
      if (eot) eot_done <= 1'b1;
    end
  end
  // A poll returning 0 lies strictly between the enable write and the done read.
  always @(*) if (rst_n) assume (!poll || ((en_seen && !en_tl) && !rd1_done && !done_seen && !dis_now));

  // ---------------------------------------------------------------------------------------
  // Checker port and oracle
  // ---------------------------------------------------------------------------------------
  wire        chk_err, item_valid, c_cfg_oob, c_scn_oob, cmp_valid, cmp_match;
  wire [31:0] n_compared, n_ignored;
`ifdef CHECKER_EG
  pattgen_checker_eg #(.DEBUG(1'b0)) u_chk (
`else
  pattgen_checker_master #(.DEBUG(1'b0)) u_chk (
`endif
    .clk(clk), .rst_n(rst_n), .prediv(prediv), .len(len), .reps(reps), .data(data),
    .polarity(polarity), .inact_pcl(inact_pcl), .inact_pda(inact_pda),
    .enable(enable), .intr_done(intr_done), .pcl(pcl), .pda(pda),
    .done_seen(done_seen), .eot(eot), .en_tl(en_tl), .dis_tl(dis_tl), .cfg_upd(cfg_upd),
    .done_clr(done_clr), .err_inj(1'b0), .rd0_seen(rd0_seen),
    .chk_err(chk_err), .n_compared(n_compared), .n_ignored(n_ignored), .item_valid(item_valid),
    .item_len(), .item_bits(), .item_match(), .exp_len(), .exp_pat(),
    .cmp_valid(cmp_valid), .cmp_match(cmp_match),
    .err_cmp(), .err_eot_exp(), .err_eot_fifo(), .n_mon_dropped(), .mon_bit_valid(), .mon_bit(),
    .mon_wait_done(), .sb_start(), .sb_stop(), .exp_q_cnt(), .dut_q_cnt(),
    .cfg_oob(c_cfg_oob), .scn_oob(c_scn_oob)
  );
  always @(*) if (rst_n) assume (!c_cfg_oob && !c_scn_oob);   // FIDELITY.md Section 6

`ifdef CHECKER_EG
  localparam DOCV = 1;
`else
  localparam DOCV = 0;
`endif
  wire spec_viol, silent_viol, o_oob, o_hyp_oob, spec_viol_lb, silent_viol_lb, o_oob_lb, o_hyp_oob_lb;
  pattgen_spec_oracle #(.DOC_VERSION(DOCV)) u_spec (
    .clk(clk), .rst_n(rst_n), .prediv(prediv), .len(len), .reps(reps), .data(data),
    .polarity(polarity), .inact_pcl(inact_pcl), .inact_pda(inact_pda),
    .enable(enable), .intr_done(intr_done), .pcl(pcl), .pda(pda),
    .spec_viol(spec_viol), .req_viol(), .silent_viol(silent_viol), .silent_id(),
    .exp_pcl(), .exp_pda(), .exp_valid(), .cfg_oob(o_oob), .hyp_oob(o_hyp_oob)
  );
  pattgen_spec_oracle #(.DOC_VERSION(DOCV), .LAT_OPEN(1'b0)) u_spec_lb (
    .clk(clk), .rst_n(rst_n), .prediv(prediv), .len(len), .reps(reps), .data(data),
    .polarity(polarity), .inact_pcl(inact_pcl), .inact_pda(inact_pda),
    .enable(enable), .intr_done(intr_done), .pcl(pcl), .pda(pda),
    .spec_viol(spec_viol_lb), .req_viol(), .silent_viol(silent_viol_lb), .silent_id(),
    .exp_pcl(), .exp_pda(), .exp_valid(), .cfg_oob(o_oob_lb), .hyp_oob(o_hyp_oob_lb)
  );
  always @(*) if (rst_n) assume (!o_oob && !o_hyp_oob && !o_oob_lb && !o_hyp_oob_lb);

  wire ended_ok = (eot || eot_done) && !chk_err && (n_compared == 32'd1);
  always @(posedge clk) begin
    if (rst_n) begin
`ifndef VAC_ONLY
      c_reject:       cover (chk_err);
      c_reject_clean: cover (chk_err && (eot || eot_done) && !spec_viol && !silent_viol);
      c_specviol:     cover (spec_viol);
      c_specviol_lb:  cover (spec_viol_lb);
      c_vac:          cover (ended_ok);
`endif
      c_few:          cover (t == `P_END && !ended_ok && !chk_err);
    end
  end
endmodule
`default_nettype wire
