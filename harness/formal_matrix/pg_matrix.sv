// Soundness matrix for the PATTGEN checker (experiment E09).  Design and definitions:
// docs/DESIGN_SOUNDNESS_MATRIX.md.  GENERATED from pg_matrix.sv.in by gen_pg_matrix.py; edit the
// template, not pg_matrix.sv.
//
//   free pcl, pda, intr_done (one value per line; 0 before line 0)
//        ├──► checker port (checker_models/pattgen, unmodified; or a COPY for a planted-defect control)
//        ├──► spec oracle u_spec  (spec_pattgen, real configuration, LAT_OPEN = 1: most permissive)
//        └──► spec oracle u_twin  (same module, configuration with ONE documented parameter
//                                  changed, selected by msel; LAT_OPEN = 0, or 1 with TWIN_OPEN)
//   sequence side: identical to harness/formal_pattgen/pg_conf_free.sv (one pattern, channel 0,
//   configuration before line 0): en_tl on line en_at, done read done_lag lines after the first
//   intr_done line, clear, disable (dis_gap), channel_done clear (cd0_lag), end of test (eot_lag).
//
// The partition is by the SPECIFICATION.  No cell condition reads a checker signal.
//   Tier A  cell A<R>   : the first specification violation is attributed to REQ-R
//                         (req_viol[R-1] at the first violation; attribution is a union, 9.1).
//           cell AN<R>  : the same with no silent-layer pin deviation before the violation.
//           cell AQ<R>  : the same as A<R> with both pins quiet before the enable.
//   Tier P  cell P_<X>  : the whole trace up to the end of test is specification-clean for the
//                         configuration in which parameter X alone has another value (twin oracle),
//                         and violates the specification for the real configuration.
//           cell PQ_<X> : the same and both pins at the changed configuration's inactive levels on
//                         every line before the enable (no settling transient).
//           cell PD_<X> : the same with the twin clean in the silent layer on every line (the default
//                         reading of the changed configuration with SETTLE = 0; S-06 and S-07, which
//                         concern the time of intr_done, excepted, as in E06).  PD is a subset of PQ.
//           sub-cells   : P_<X>_<sub> on the documented parameter (direction or value).
// Opportunity to object (opp): the test has ended through the sequence (eot applied, so
//   check_phase has run) and the violating line precedes the end-of-test line.
// Escape (esc): opp and the checker has not rejected after check_phase.
// For every cell:  e_<cell> = cover(esc && cell)   unreached => SOUND within the bounds
//                  v_<cell> = cover(opp && cell)   vacuity: must be reached for a SOUND cell
// Bound adequacy: intr_done first rises on a line <= P_DMAX (assumption, a bound of the space);
//   then eot <= P_DMAX + done_lag + dis_gap + cd0_lag + eot_lag, and c_long (some trace has not
//   ended at the last step) must be unreached.
// Standing rules: every register below is reset while rst_n = 0; covers are gated on rst_n;
//   cfg_oob / scn_oob of the port and cfg_oob of both oracles are assumed low; NORACE (default on;
//   define RACE to drop it) removes race-dependent traces.
`default_nettype none
`ifndef P_MAX_PREDIV
 `define P_MAX_PREDIV 1
`endif
`ifndef P_MAX_LEN
 `define P_MAX_LEN 1
`endif
`ifndef P_MIN_LEN
 `define P_MIN_LEN 0
`endif
`ifndef P_MAX_REPS
 `define P_MAX_REPS 1
`endif
`ifndef P_MIN_EN_AT
 `define P_MIN_EN_AT 1
`endif
`ifndef P_MAX_EN_AT
 `define P_MAX_EN_AT 2
`endif
`ifndef P_MAX_DONE_LAG
 `define P_MAX_DONE_LAG 3
`endif
`ifndef P_MAX_DIS_GAP
 `define P_MAX_DIS_GAP 4
`endif
`ifndef P_MAX_CD0
 `define P_MAX_CD0 2
`endif
`ifndef P_MAX_EOT
 `define P_MAX_EOT 2
`endif
`ifndef P_DMAX
 `define P_DMAX 22
`endif
`ifndef P_TEND
 `define P_TEND 36
`endif
`ifndef P_MSEL_MIN
 `define P_MSEL_MIN 0
`endif
`ifndef P_MSEL_MAX
 `define P_MSEL_MAX 10
`endif
module pg_matrix (
  input wire clk
);
  (* anyconst *) reg [31:0] prediv;
  (* anyconst *) reg [5:0]  len;
  (* anyconst *) reg [9:0]  reps;
  (* anyconst *) reg [63:0] data;
  (* anyconst *) reg        polarity;
  (* anyconst *) reg        inact_pcl;
  (* anyconst *) reg        inact_pda;
  (* anyconst *) reg [7:0]  en_at;
  (* anyconst *) reg [3:0]  done_lag;
  (* anyconst *) reg [3:0]  clr_gap;
  (* anyconst *) reg [3:0]  dis_gap;
  (* anyconst *) reg [3:0]  cd0_lag;
  (* anyconst *) reg [3:0]  eot_lag;
  // twin configuration: one documented parameter differs, selected by msel
  (* anyconst *) reg [3:0]  msel;
  (* anyconst *) reg [31:0] prediv_x;
  (* anyconst *) reg [5:0]  len_x;
  (* anyconst *) reg [9:0]  reps_x;
  (* anyconst *) reg [63:0] data_x;
  (* anyconst *) reg [1:0]  early_x;
  (* anyseq *)   reg        pcl_f, pda_f, done_f, poll;

  reg [8:0] t = 9'd0;
  always @(posedge clk) if (t != 9'h1ff) t <= t + 9'd1;
  wire       rst_n = (t != 9'd0);
  wire [8:0] line  = t - 9'd1;

  wire [31:0] prediv2    = (msel == 4'd1) ? prediv_x : prediv;
  wire        polarity2  = (msel == 4'd2) ? ~polarity : polarity;
  wire [63:0] data2      = (msel == 4'd3) ? data_x : data;
  wire [5:0]  len2       = (msel == 4'd4) ? len_x : len;
  wire [9:0]  reps2      = (msel == 4'd5) ? reps_x : reps;
  wire        inact_pcl2 = (msel == 4'd6) ? ~inact_pcl : inact_pcl;
  wire        inact_pda2 = (msel == 4'd7) ? ~inact_pda : inact_pda;
  wire [1:0]  early_d    = (msel == 4'd8) ? early_x : 2'd0;

  always @(*) begin
    assume (prediv <= `P_MAX_PREDIV);
    assume (len <= `P_MAX_LEN && len >= `P_MIN_LEN);
    assume (reps <= `P_MAX_REPS);
    assume (en_at >= `P_MIN_EN_AT && en_at <= `P_MAX_EN_AT);
    assume (done_lag >= 4'd2 && done_lag <= `P_MAX_DONE_LAG);
    assume (dis_gap >= 4'd3 && dis_gap <= `P_MAX_DIS_GAP);
    assume (clr_gap >= 4'd1 && clr_gap + 4'd2 <= dis_gap);
    assume (cd0_lag >= 4'd1 && cd0_lag <= `P_MAX_CD0);
    assume (eot_lag >= 4'd1 && eot_lag <= `P_MAX_EOT);
    assume (msel >= `P_MSEL_MIN && msel <= `P_MSEL_MAX);
    assume (prediv_x <= `P_MAX_PREDIV && prediv_x != prediv);
    assume (len_x <= `P_MAX_LEN && len_x >= `P_MIN_LEN && len_x != len);
    assume (reps_x <= `P_MAX_REPS && reps_x != reps);
    assume (data_x != data);
    assume (early_x >= 2'd1 && {6'd0, early_x} <= en_at);
`ifdef REG_RANGE
    assume (!inact_pcl && !inact_pda);
`endif
`ifdef POL0
    assume (!polarity);
`endif
`ifdef POL1
    assume (polarity);
`endif
  end

  // Pins and sequence-side state (as pg_conf_free)
  wire pcl = rst_n & pcl_f;
  wire pda = rst_n & pda_f;
  wire intr_done = rst_n & done_f;

  reg       en_prev, en_seen, done_any, done_prev, dis_seen, rd1_done, eot_done;
  reg [7:0] since_done, since_rd1, since_dis;
  wire done_now  = rst_n && (intr_done || done_any);
  wire done_seen = done_now && !rd1_done && (since_done == {4'd0, done_lag});
  wire rd1_now   = done_seen || rd1_done;
  wire dis_tl    = rd1_now && !dis_seen && (since_rd1 == {4'd0, dis_gap});
  wire dis_now   = dis_tl || dis_seen;
  wire enable    = rst_n && (line >= {1'b0, en_at}) && !dis_now;
  // twin enable: early_d lines earlier (msel 8); never falls (msel 10: the disable is ignored)
  wire enable2   = rst_n && (line + {7'd0, early_d} >= {1'b0, en_at}) && !(dis_now && (msel != 4'd10));
  wire en_tl     = enable && !en_prev;
  wire done_clr  = dis_now && (since_dis == {4'd0, cd0_lag});
  wire eot       = dis_now && !eot_done && (since_dis == {4'd0, cd0_lag} + {4'd0, eot_lag});
  wire cfg_upd   = !rst_n;                                     // before line 0 (FIDELITY.md 2.9)
  wire rd0_seen  = rst_n && poll;
  always @(posedge clk) begin
    if (!rst_n) begin
      en_prev <= 1'b0; en_seen <= 1'b0; done_any <= 1'b0; done_prev <= 1'b0; dis_seen <= 1'b0;
      rd1_done <= 1'b0; eot_done <= 1'b0; since_done <= 8'd0; since_rd1 <= 8'd0; since_dis <= 8'd0;
    end else begin
      en_prev <= enable;
      if (enable) en_seen <= 1'b1;
      if (intr_done) done_any <= 1'b1;
      done_prev <= intr_done;
      if (done_now && since_done != 8'hff) since_done <= since_done + 8'd1;
      if (done_seen) rd1_done <= 1'b1;
      if (rd1_now && since_rd1 != 8'hff) since_rd1 <= since_rd1 + 8'd1;
      if (dis_tl) dis_seen <= 1'b1;
      if (dis_now && since_dis != 8'hff) since_dis <= since_dis + 8'd1;
      if (eot) eot_done <= 1'b1;
    end
  end
  always @(*) if (rst_n) begin
    assume (!poll || ((en_seen && !en_tl) && !rd1_now && !dis_now));
    // INTR_STATE.done_ch0 (rw1c): falls only on the line on which the clear write is visible.
    assume (!(done_prev && !intr_done) || (rd1_done && since_rd1 == {4'd0, clr_gap}));
    // Bound of the space: the done interrupt has risen by line P_DMAX.
    assume ((line < `P_DMAX) || done_now);
  end

`ifndef RACE
  // No race-dependent trace (harness/replay_pattgen/SAMPLING.md Section 5 item 4).  The
  // configuration is written before line 0, so the monitor samples on the configured edge.
  reg  pcl_pr, pda_pr;
  wire samp_edge = polarity ? (pcl_pr & ~pcl) : (~pcl_pr & pcl);
  always @(posedge clk) begin
    if (!rst_n) begin pcl_pr <= 1'b0; pda_pr <= 1'b0; end
    else begin pcl_pr <= pcl; pda_pr <= pda; end
  end
  always @(*) if (rst_n) assume (!(samp_edge && (pda != pda_pr)));
`endif

  // Checker port (unmodified, or a control copy selected by the runner)
  wire        chk_err, c_cfg_oob, c_scn_oob;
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
    .chk_err(chk_err), .n_compared(n_compared), .n_ignored(n_ignored), .item_valid(),
    .item_len(), .item_bits(), .item_match(), .exp_len(), .exp_pat(),
    .cmp_valid(), .cmp_match(),
    .err_cmp(), .err_eot_exp(), .err_eot_fifo(), .n_mon_dropped(), .mon_bit_valid(),
    .mon_bit(), .mon_wait_done(), .sb_start(), .sb_stop(), .exp_q_cnt(), .dut_q_cnt(),
    .cfg_oob(c_cfg_oob), .scn_oob(c_scn_oob)
  );
  always @(*) if (rst_n) assume (!c_cfg_oob && !c_scn_oob);

  // Oracles
`ifdef CHECKER_EG
  localparam DOCV = 1;
`else
  localparam DOCV = 0;
`endif
`ifdef LAT0
  localparam LATO = 1'b0;
`else
  localparam LATO = 1'b1;
`endif
`ifdef TWIN_OPEN
  localparam TWLATO = 1'b1;
`else
  localparam TWLATO = 1'b0;
`endif
  wire        spec_viol, silent_viol, o_oob, o_hyp_oob;
  wire [14:0] req_viol;
  wire [11:0] silent_id;
  pattgen_spec_oracle #(.DOC_VERSION(DOCV), .LAT_OPEN(LATO)) u_spec (
    .clk(clk), .rst_n(rst_n), .prediv(prediv), .len(len), .reps(reps), .data(data),
    .polarity(polarity), .inact_pcl(inact_pcl), .inact_pda(inact_pda),
    .enable(enable), .intr_done(intr_done), .pcl(pcl), .pda(pda),
    .spec_viol(spec_viol), .req_viol(req_viol), .silent_viol(silent_viol), .silent_id(silent_id),
    .exp_pcl(), .exp_pda(), .exp_valid(), .cfg_oob(o_oob), .hyp_oob(o_hyp_oob)
  );
  wire        tw_viol, tw_silent, tw_oob, tw_hyp_oob;
  wire [14:0] tw_req;
  wire [11:0] tw_sid;
  wire        intr_done2 = (msel == 4'd9) ? 1'b0 : intr_done;
  pattgen_spec_oracle #(.DOC_VERSION(DOCV), .LAT_OPEN(TWLATO), .SETTLE(0)) u_twin (
    .clk(clk), .rst_n(rst_n), .prediv(prediv2), .len(len2), .reps(reps2), .data(data2),
    .polarity(polarity2), .inact_pcl(inact_pcl2), .inact_pda(inact_pda2),
    .enable(enable2), .intr_done(intr_done2), .pcl(pcl), .pda(pda),
    .spec_viol(tw_viol), .req_viol(tw_req), .silent_viol(tw_silent), .silent_id(tw_sid),
    .exp_pcl(), .exp_pda(), .exp_valid(), .cfg_oob(tw_oob), .hyp_oob(tw_hyp_oob)
  );
  always @(*) if (rst_n) assume (!o_oob && !o_hyp_oob && !tw_oob && !tw_hyp_oob);

  // Bookkeeping.  An oracle registers its verdict at the edge that ends the violating line, so on
  // the end-of-test step spec_viol covers the lines strictly before the eot line, and one step
  // later (fin) the twin's verdict covers every line of the trace including the eot line.
  reg        fin, sv_e, chk_e, nom_e, ncmp0_e;
  reg [14:0] req_e;
  always @(posedge clk) begin
    if (!rst_n) begin
      fin <= 1'b0; sv_e <= 1'b0; chk_e <= 1'b0; nom_e <= 1'b0; ncmp0_e <= 1'b0; req_e <= 15'd0;
    end else begin
      fin <= eot;
      if (eot) begin
        sv_e    <= spec_viol;
        req_e   <= req_viol;
        nom_e   <= ((silent_id & 12'hF9F) == 12'd0);   // silent layer stops at the violation
        chk_e   <= chk_err;                            // after check_phase
        ncmp0_e <= (n_compared == 32'd0);
      end
    end
  end
  // Quiet before the enable: on every line before the (twin's) enable both pins are at the
  // inactive levels the (twin's) configuration programs.  A predicate on the trace and the
  // documentation's default (S-02, S-03 with no settling time); it reads no checker signal.
  reg        quiet_q, en2_seen;
  wire       en2_now  = en2_seen | enable2;
  wire       quiet_n  = quiet_q & (en2_now | ((pcl == inact_pcl2) & (pda == inact_pda2)));
  always @(posedge clk) begin
    if (!rst_n) begin quiet_q <= 1'b1; en2_seen <= 1'b0; end
    else begin quiet_q <= quiet_n; en2_seen <= en2_now; end
  end
  wire twc = !tw_viol;                                 // twin clean on the whole trace
  wire twq = twc && quiet_q;                           // and quiet before the enable
  wire twd = twc && ((tw_sid & 12'hF9F) == 12'd0);     // and in its default reading on every line
  wire m0  = (msel == 4'd0);                           // tier A: the twin is the real configuration
  wire opp = fin && sv_e;
  wire esc = opp && !chk_e;

  always @(posedge clk) if (rst_n) begin
    e_A01: cover (esc && m0 && req_e[0]);
    v_A01: cover (opp && m0 && req_e[0]);
    e_AN01: cover (esc && m0 && req_e[0] && nom_e);
    v_AN01: cover (opp && m0 && req_e[0] && nom_e);
    e_AQ01: cover (esc && m0 && req_e[0] && quiet_q);
    v_AQ01: cover (opp && m0 && req_e[0] && quiet_q);
    e_A02: cover (esc && m0 && req_e[1]);
    v_A02: cover (opp && m0 && req_e[1]);
    e_AN02: cover (esc && m0 && req_e[1] && nom_e);
    v_AN02: cover (opp && m0 && req_e[1] && nom_e);
    e_AQ02: cover (esc && m0 && req_e[1] && quiet_q);
    v_AQ02: cover (opp && m0 && req_e[1] && quiet_q);
    e_A03: cover (esc && m0 && req_e[2]);
    v_A03: cover (opp && m0 && req_e[2]);
    e_AN03: cover (esc && m0 && req_e[2] && nom_e);
    v_AN03: cover (opp && m0 && req_e[2] && nom_e);
    e_AQ03: cover (esc && m0 && req_e[2] && quiet_q);
    v_AQ03: cover (opp && m0 && req_e[2] && quiet_q);
    e_A04: cover (esc && m0 && req_e[3]);
    v_A04: cover (opp && m0 && req_e[3]);
    e_AN04: cover (esc && m0 && req_e[3] && nom_e);
    v_AN04: cover (opp && m0 && req_e[3] && nom_e);
    e_AQ04: cover (esc && m0 && req_e[3] && quiet_q);
    v_AQ04: cover (opp && m0 && req_e[3] && quiet_q);
    e_A05: cover (esc && m0 && req_e[4]);
    v_A05: cover (opp && m0 && req_e[4]);
    e_AN05: cover (esc && m0 && req_e[4] && nom_e);
    v_AN05: cover (opp && m0 && req_e[4] && nom_e);
    e_AQ05: cover (esc && m0 && req_e[4] && quiet_q);
    v_AQ05: cover (opp && m0 && req_e[4] && quiet_q);
    e_A06: cover (esc && m0 && req_e[5]);
    v_A06: cover (opp && m0 && req_e[5]);
    e_AN06: cover (esc && m0 && req_e[5] && nom_e);
    v_AN06: cover (opp && m0 && req_e[5] && nom_e);
    e_AQ06: cover (esc && m0 && req_e[5] && quiet_q);
    v_AQ06: cover (opp && m0 && req_e[5] && quiet_q);
    e_A07: cover (esc && m0 && req_e[6]);
    v_A07: cover (opp && m0 && req_e[6]);
    e_AN07: cover (esc && m0 && req_e[6] && nom_e);
    v_AN07: cover (opp && m0 && req_e[6] && nom_e);
    e_AQ07: cover (esc && m0 && req_e[6] && quiet_q);
    v_AQ07: cover (opp && m0 && req_e[6] && quiet_q);
    e_A08: cover (esc && m0 && req_e[7]);
    v_A08: cover (opp && m0 && req_e[7]);
    e_AN08: cover (esc && m0 && req_e[7] && nom_e);
    v_AN08: cover (opp && m0 && req_e[7] && nom_e);
    e_AQ08: cover (esc && m0 && req_e[7] && quiet_q);
    v_AQ08: cover (opp && m0 && req_e[7] && quiet_q);
    e_A09: cover (esc && m0 && req_e[8]);
    v_A09: cover (opp && m0 && req_e[8]);
    e_AN09: cover (esc && m0 && req_e[8] && nom_e);
    v_AN09: cover (opp && m0 && req_e[8] && nom_e);
    e_AQ09: cover (esc && m0 && req_e[8] && quiet_q);
    v_AQ09: cover (opp && m0 && req_e[8] && quiet_q);
    e_A10: cover (esc && m0 && req_e[9]);
    v_A10: cover (opp && m0 && req_e[9]);
    e_AN10: cover (esc && m0 && req_e[9] && nom_e);
    v_AN10: cover (opp && m0 && req_e[9] && nom_e);
    e_AQ10: cover (esc && m0 && req_e[9] && quiet_q);
    v_AQ10: cover (opp && m0 && req_e[9] && quiet_q);
    e_A11: cover (esc && m0 && req_e[10]);
    v_A11: cover (opp && m0 && req_e[10]);
    e_AN11: cover (esc && m0 && req_e[10] && nom_e);
    v_AN11: cover (opp && m0 && req_e[10] && nom_e);
    e_AQ11: cover (esc && m0 && req_e[10] && quiet_q);
    v_AQ11: cover (opp && m0 && req_e[10] && quiet_q);
    e_A12: cover (esc && m0 && req_e[11]);
    v_A12: cover (opp && m0 && req_e[11]);
    e_AN12: cover (esc && m0 && req_e[11] && nom_e);
    v_AN12: cover (opp && m0 && req_e[11] && nom_e);
    e_AQ12: cover (esc && m0 && req_e[11] && quiet_q);
    v_AQ12: cover (opp && m0 && req_e[11] && quiet_q);
    e_A13: cover (esc && m0 && req_e[12]);
    v_A13: cover (opp && m0 && req_e[12]);
    e_AN13: cover (esc && m0 && req_e[12] && nom_e);
    v_AN13: cover (opp && m0 && req_e[12] && nom_e);
    e_AQ13: cover (esc && m0 && req_e[12] && quiet_q);
    v_AQ13: cover (opp && m0 && req_e[12] && quiet_q);
    e_A14: cover (esc && m0 && req_e[13]);
    v_A14: cover (opp && m0 && req_e[13]);
    e_AN14: cover (esc && m0 && req_e[13] && nom_e);
    v_AN14: cover (opp && m0 && req_e[13] && nom_e);
    e_AQ14: cover (esc && m0 && req_e[13] && quiet_q);
    v_AQ14: cover (opp && m0 && req_e[13] && quiet_q);
    e_A15: cover (esc && m0 && req_e[14]);
    v_A15: cover (opp && m0 && req_e[14]);
    e_AN15: cover (esc && m0 && req_e[14] && nom_e);
    v_AN15: cover (opp && m0 && req_e[14] && nom_e);
    e_AQ15: cover (esc && m0 && req_e[14] && quiet_q);
    v_AQ15: cover (opp && m0 && req_e[14] && quiet_q);
    e_P_PREDIV: cover (esc && twc && msel == 4'd1);
    v_P_PREDIV: cover (opp && twc && msel == 4'd1);
    e_P_PREDIV_lt: cover (esc && twc && msel == 4'd1 && (prediv2 < prediv));
    v_P_PREDIV_lt: cover (opp && twc && msel == 4'd1 && (prediv2 < prediv));
    e_P_PREDIV_gt: cover (esc && twc && msel == 4'd1 && (prediv2 > prediv));
    v_P_PREDIV_gt: cover (opp && twc && msel == 4'd1 && (prediv2 > prediv));
    e_PQ_PREDIV: cover (esc && twq && msel == 4'd1);
    v_PQ_PREDIV: cover (opp && twq && msel == 4'd1);
    e_PQ_PREDIV_lt: cover (esc && twq && msel == 4'd1 && (prediv2 < prediv));
    v_PQ_PREDIV_lt: cover (opp && twq && msel == 4'd1 && (prediv2 < prediv));
    e_PQ_PREDIV_gt: cover (esc && twq && msel == 4'd1 && (prediv2 > prediv));
    v_PQ_PREDIV_gt: cover (opp && twq && msel == 4'd1 && (prediv2 > prediv));
    e_PD_PREDIV: cover (esc && twd && msel == 4'd1);
    v_PD_PREDIV: cover (opp && twd && msel == 4'd1);
    e_PD_PREDIV_lt: cover (esc && twd && msel == 4'd1 && (prediv2 < prediv));
    v_PD_PREDIV_lt: cover (opp && twd && msel == 4'd1 && (prediv2 < prediv));
    e_PD_PREDIV_gt: cover (esc && twd && msel == 4'd1 && (prediv2 > prediv));
    v_PD_PREDIV_gt: cover (opp && twd && msel == 4'd1 && (prediv2 > prediv));
    e_P_POL: cover (esc && twc && msel == 4'd2);
    v_P_POL: cover (opp && twc && msel == 4'd2);
    e_P_POL_to1: cover (esc && twc && msel == 4'd2 && (!polarity));
    v_P_POL_to1: cover (opp && twc && msel == 4'd2 && (!polarity));
    e_P_POL_to0: cover (esc && twc && msel == 4'd2 && (polarity));
    v_P_POL_to0: cover (opp && twc && msel == 4'd2 && (polarity));
    e_PQ_POL: cover (esc && twq && msel == 4'd2);
    v_PQ_POL: cover (opp && twq && msel == 4'd2);
    e_PQ_POL_to1: cover (esc && twq && msel == 4'd2 && (!polarity));
    v_PQ_POL_to1: cover (opp && twq && msel == 4'd2 && (!polarity));
    e_PQ_POL_to0: cover (esc && twq && msel == 4'd2 && (polarity));
    v_PQ_POL_to0: cover (opp && twq && msel == 4'd2 && (polarity));
    e_PD_POL: cover (esc && twd && msel == 4'd2);
    v_PD_POL: cover (opp && twd && msel == 4'd2);
    e_PD_POL_to1: cover (esc && twd && msel == 4'd2 && (!polarity));
    v_PD_POL_to1: cover (opp && twd && msel == 4'd2 && (!polarity));
    e_PD_POL_to0: cover (esc && twd && msel == 4'd2 && (polarity));
    v_PD_POL_to0: cover (opp && twd && msel == 4'd2 && (polarity));
    e_P_DATA: cover (esc && twc && msel == 4'd3);
    v_P_DATA: cover (opp && twc && msel == 4'd3);
    e_PQ_DATA: cover (esc && twq && msel == 4'd3);
    v_PQ_DATA: cover (opp && twq && msel == 4'd3);
    e_PD_DATA: cover (esc && twd && msel == 4'd3);
    v_PD_DATA: cover (opp && twd && msel == 4'd3);
    e_P_LEN: cover (esc && twc && msel == 4'd4);
    v_P_LEN: cover (opp && twc && msel == 4'd4);
    e_P_LEN_lt: cover (esc && twc && msel == 4'd4 && (len2 < len));
    v_P_LEN_lt: cover (opp && twc && msel == 4'd4 && (len2 < len));
    e_P_LEN_gt: cover (esc && twc && msel == 4'd4 && (len2 > len));
    v_P_LEN_gt: cover (opp && twc && msel == 4'd4 && (len2 > len));
    e_PQ_LEN: cover (esc && twq && msel == 4'd4);
    v_PQ_LEN: cover (opp && twq && msel == 4'd4);
    e_PQ_LEN_lt: cover (esc && twq && msel == 4'd4 && (len2 < len));
    v_PQ_LEN_lt: cover (opp && twq && msel == 4'd4 && (len2 < len));
    e_PQ_LEN_gt: cover (esc && twq && msel == 4'd4 && (len2 > len));
    v_PQ_LEN_gt: cover (opp && twq && msel == 4'd4 && (len2 > len));
    e_PD_LEN: cover (esc && twd && msel == 4'd4);
    v_PD_LEN: cover (opp && twd && msel == 4'd4);
    e_PD_LEN_lt: cover (esc && twd && msel == 4'd4 && (len2 < len));
    v_PD_LEN_lt: cover (opp && twd && msel == 4'd4 && (len2 < len));
    e_PD_LEN_gt: cover (esc && twd && msel == 4'd4 && (len2 > len));
    v_PD_LEN_gt: cover (opp && twd && msel == 4'd4 && (len2 > len));
    e_P_REPS: cover (esc && twc && msel == 4'd5);
    v_P_REPS: cover (opp && twc && msel == 4'd5);
    e_P_REPS_lt: cover (esc && twc && msel == 4'd5 && (reps2 < reps));
    v_P_REPS_lt: cover (opp && twc && msel == 4'd5 && (reps2 < reps));
    e_P_REPS_gt: cover (esc && twc && msel == 4'd5 && (reps2 > reps));
    v_P_REPS_gt: cover (opp && twc && msel == 4'd5 && (reps2 > reps));
    e_PQ_REPS: cover (esc && twq && msel == 4'd5);
    v_PQ_REPS: cover (opp && twq && msel == 4'd5);
    e_PQ_REPS_lt: cover (esc && twq && msel == 4'd5 && (reps2 < reps));
    v_PQ_REPS_lt: cover (opp && twq && msel == 4'd5 && (reps2 < reps));
    e_PQ_REPS_gt: cover (esc && twq && msel == 4'd5 && (reps2 > reps));
    v_PQ_REPS_gt: cover (opp && twq && msel == 4'd5 && (reps2 > reps));
    e_PD_REPS: cover (esc && twd && msel == 4'd5);
    v_PD_REPS: cover (opp && twd && msel == 4'd5);
    e_PD_REPS_lt: cover (esc && twd && msel == 4'd5 && (reps2 < reps));
    v_PD_REPS_lt: cover (opp && twd && msel == 4'd5 && (reps2 < reps));
    e_PD_REPS_gt: cover (esc && twd && msel == 4'd5 && (reps2 > reps));
    v_PD_REPS_gt: cover (opp && twd && msel == 4'd5 && (reps2 > reps));
    e_P_IPCL: cover (esc && twc && msel == 4'd6);
    v_P_IPCL: cover (opp && twc && msel == 4'd6);
    e_P_IPCL_to1: cover (esc && twc && msel == 4'd6 && (!inact_pcl));
    v_P_IPCL_to1: cover (opp && twc && msel == 4'd6 && (!inact_pcl));
    e_P_IPCL_to0: cover (esc && twc && msel == 4'd6 && (inact_pcl));
    v_P_IPCL_to0: cover (opp && twc && msel == 4'd6 && (inact_pcl));
    e_PQ_IPCL: cover (esc && twq && msel == 4'd6);
    v_PQ_IPCL: cover (opp && twq && msel == 4'd6);
    e_PQ_IPCL_to1: cover (esc && twq && msel == 4'd6 && (!inact_pcl));
    v_PQ_IPCL_to1: cover (opp && twq && msel == 4'd6 && (!inact_pcl));
    e_PQ_IPCL_to0: cover (esc && twq && msel == 4'd6 && (inact_pcl));
    v_PQ_IPCL_to0: cover (opp && twq && msel == 4'd6 && (inact_pcl));
    e_PD_IPCL: cover (esc && twd && msel == 4'd6);
    v_PD_IPCL: cover (opp && twd && msel == 4'd6);
    e_PD_IPCL_to1: cover (esc && twd && msel == 4'd6 && (!inact_pcl));
    v_PD_IPCL_to1: cover (opp && twd && msel == 4'd6 && (!inact_pcl));
    e_PD_IPCL_to0: cover (esc && twd && msel == 4'd6 && (inact_pcl));
    v_PD_IPCL_to0: cover (opp && twd && msel == 4'd6 && (inact_pcl));
    e_P_IPDA: cover (esc && twc && msel == 4'd7);
    v_P_IPDA: cover (opp && twc && msel == 4'd7);
    e_P_IPDA_to1: cover (esc && twc && msel == 4'd7 && (!inact_pda));
    v_P_IPDA_to1: cover (opp && twc && msel == 4'd7 && (!inact_pda));
    e_P_IPDA_to0: cover (esc && twc && msel == 4'd7 && (inact_pda));
    v_P_IPDA_to0: cover (opp && twc && msel == 4'd7 && (inact_pda));
    e_PQ_IPDA: cover (esc && twq && msel == 4'd7);
    v_PQ_IPDA: cover (opp && twq && msel == 4'd7);
    e_PQ_IPDA_to1: cover (esc && twq && msel == 4'd7 && (!inact_pda));
    v_PQ_IPDA_to1: cover (opp && twq && msel == 4'd7 && (!inact_pda));
    e_PQ_IPDA_to0: cover (esc && twq && msel == 4'd7 && (inact_pda));
    v_PQ_IPDA_to0: cover (opp && twq && msel == 4'd7 && (inact_pda));
    e_PD_IPDA: cover (esc && twd && msel == 4'd7);
    v_PD_IPDA: cover (opp && twd && msel == 4'd7);
    e_PD_IPDA_to1: cover (esc && twd && msel == 4'd7 && (!inact_pda));
    v_PD_IPDA_to1: cover (opp && twd && msel == 4'd7 && (!inact_pda));
    e_PD_IPDA_to0: cover (esc && twd && msel == 4'd7 && (inact_pda));
    v_PD_IPDA_to0: cover (opp && twd && msel == 4'd7 && (inact_pda));
    e_P_EARLY: cover (esc && twc && msel == 4'd8);
    v_P_EARLY: cover (opp && twc && msel == 4'd8);
    e_P_EARLY_d1: cover (esc && twc && msel == 4'd8 && (early_d == 2'd1));
    v_P_EARLY_d1: cover (opp && twc && msel == 4'd8 && (early_d == 2'd1));
    e_P_EARLY_d2: cover (esc && twc && msel == 4'd8 && (early_d == 2'd2));
    v_P_EARLY_d2: cover (opp && twc && msel == 4'd8 && (early_d == 2'd2));
    e_PQ_EARLY: cover (esc && twq && msel == 4'd8);
    v_PQ_EARLY: cover (opp && twq && msel == 4'd8);
    e_PQ_EARLY_d1: cover (esc && twq && msel == 4'd8 && (early_d == 2'd1));
    v_PQ_EARLY_d1: cover (opp && twq && msel == 4'd8 && (early_d == 2'd1));
    e_PQ_EARLY_d2: cover (esc && twq && msel == 4'd8 && (early_d == 2'd2));
    v_PQ_EARLY_d2: cover (opp && twq && msel == 4'd8 && (early_d == 2'd2));
    e_PD_EARLY: cover (esc && twd && msel == 4'd8);
    v_PD_EARLY: cover (opp && twd && msel == 4'd8);
    e_PD_EARLY_d1: cover (esc && twd && msel == 4'd8 && (early_d == 2'd1));
    v_PD_EARLY_d1: cover (opp && twd && msel == 4'd8 && (early_d == 2'd1));
    e_PD_EARLY_d2: cover (esc && twd && msel == 4'd8 && (early_d == 2'd2));
    v_PD_EARLY_d2: cover (opp && twd && msel == 4'd8 && (early_d == 2'd2));
    e_P_DONE: cover (esc && twc && msel == 4'd9);
    v_P_DONE: cover (opp && twc && msel == 4'd9);
    e_PQ_DONE: cover (esc && twq && msel == 4'd9);
    v_PQ_DONE: cover (opp && twq && msel == 4'd9);
    e_PD_DONE: cover (esc && twd && msel == 4'd9);
    v_PD_DONE: cover (opp && twd && msel == 4'd9);
    e_P_NODIS: cover (esc && twc && msel == 4'd10);
    v_P_NODIS: cover (opp && twc && msel == 4'd10);
    e_PQ_NODIS: cover (esc && twq && msel == 4'd10);
    v_PQ_NODIS: cover (opp && twq && msel == 4'd10);
    e_PD_NODIS: cover (esc && twd && msel == 4'd10);
    v_PD_NODIS: cover (opp && twd && msel == 4'd10);
  end
  always @(posedge clk) if (rst_n) begin
    // Controls.
    c_clean:     cover (fin && !chk_e && !ncmp0_e && !sv_e && !spec_viol && ((silent_id & 12'hF9F) == 12'd0));
    c_clean_max: cover (fin && !chk_e && !ncmp0_e && !sv_e && !spec_viol && ((silent_id & 12'hF9F) == 12'd0) &&
                        prediv == `P_MAX_PREDIV && len == `P_MAX_LEN && reps == `P_MAX_REPS &&
                        en_at == `P_MAX_EN_AT);
    c_nocmp:     cover (esc && ncmp0_e);               // an escape without a compare
    c_long:      cover (t == `P_TEND && !eot_done);    // bound adequacy: must be unreached
  end
  wire unused = &{1'b0, n_ignored, tw_req, tw_silent, silent_viol};
endmodule
`default_nettype wire
