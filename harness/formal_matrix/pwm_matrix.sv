// Soundness matrix for the PWM master scoreboard, plain mode (experiment E09, prototype).
// Design: docs/DESIGN_SOUNDNESS_MATRIX.md Sections 5.3 and 12.2.  GENERATED from pwm_matrix.sv.in by
// gen_pwm_matrix.py; edit the template.
//
// Scenario v2 as harness/formal/conf_top2.sv (copied, not edited): static channel registers,
// CFG.CNTR_EN rises once, PWM_EN rises once after it (EN_AFTER_CNTR), the scoreboard observes each
// write P_MIN_SKEW..P_MAX_SKEW cycles before the core-domain register changes, start_cntr is the
// first cycle of cntr_en (HONEST_START), blink off (PLAIN_ONLY), not (A = B = 0x7fff) (X_RESETDC:
// port fidelity limit, checker_models/FIDELITY.md Section 3.1).  The pin is free.
//
//   free pwm ──► checker port (checker_models/pwm_checker_master.sv, unmodified or a control COPY)
//           ├──► spec oracle u_spec (spec/pwm_spec_oracle.sv, real configuration)
//           └──► spec oracle u_twin (same module; ONE documented parameter changed, selected by msel)
//
// Cells (no cell condition reads a checker signal):
//   A<R>     first specification violation attributed to REQ-R (req_viol[R-1]; attribution, Section 7
//            of spec/requirements.md)
//   P_<X>    the trace is specification-clean for the configuration with parameter X changed (twin)
//            and violates the specification for the real configuration
//   PD_<X>   the same with the twin clean in the silent layer (default reading of the changed
//            configuration)
// Opportunity to object (opp): the channel is enabled in the core domain (PWM_EN.EN_0.q = 1; the
//   scoreboard observed the write 3..4 cycles earlier), the specification is violated, and exactly P_H complete pulse cycles of
//   2^(DC_RESN+1) (CLK_DIV+1) core cycles (the longer of the real and the twin pulse cycle) have
//   elapsed since the later of the two.  P_H = 7: 4 items of the ignore window armed by the PWM_EN
//   write (pwm_scoreboard.sv:171, :375), 1 for the interval before the first activation, which the
//   monitor swallows (pwm_monitor.sv:165-168), 1 for the item in progress, 1 for the compared item.
// Escape (esc): opp and chk_err = 0.
//   e_<cell> = cover(esc && cell)   unreached => every trace of the cell whose base step is at most
//                                    depth - 1 - P_H * pulse cycle is rejected within P_H pulse cycles
//   v_<cell> = cover(opp && cell)   vacuity
// Controls: c_clean (clean, compared, accepted trace at the horizon), c_cmp0 (an escape with no
//   item compared after the violation: reads the checker, control only).
`default_nettype none
`ifndef P_MAX_CLK_DIV
 `define P_MAX_CLK_DIV 0
`endif
`ifndef P_MAX_DC_RESN
 `define P_MAX_DC_RESN 1
`endif
`ifndef P_MAX_SKEW
 `define P_MAX_SKEW 4
`endif
`ifndef P_MIN_SKEW
 `define P_MIN_SKEW 3
`endif
`ifndef P_H
 `define P_H 7
`endif
`ifndef P_MAX_IDLE
 `define P_MAX_IDLE 255
`endif
`ifndef P_MSEL_MAX
 `define P_MSEL_MAX 4
`endif
module pwm_matrix (
  input wire clk
);
  (* anyconst *) reg [15:0] clk_div;
  (* anyconst *) reg [3:0]  dc_resn;
  (* anyconst *) reg        invert;
  (* anyconst *) reg [15:0] phase_delay;
  (* anyconst *) reg [15:0] dc_a;
  (* anyconst *) reg [15:0] dc_b;
  (* anyconst *) reg [2:0]  msel;
  (* anyconst *) reg [3:0]  dc_resn_x;
  (* anyconst *) reg [15:0] phase_x;
  (* anyconst *) reg [15:0] dc_a_x;
  (* anyseq *)   reg        cntr_en;
  (* anyseq *)   reg        en;
  (* anyseq *)   reg        cntr_en_tl;
  (* anyseq *)   reg        en_tl;
  (* anyseq *)   reg        pwm;
  wire        blink_en = 1'b0;
  wire        htbt_en  = 1'b0;
  wire [15:0] blink_x  = 16'd0;
  wire [15:0] blink_y  = 16'd0;

  reg [7:0] t = 8'd0;
  always @(posedge clk) if (t != 8'hff) t <= t + 8'd1;
  wire rst_n = (t != 8'd0);

  wire [3:0]  dc_resn2     = (msel == 3'd1) ? dc_resn_x : dc_resn;
  wire [15:0] phase_delay2 = (msel == 3'd2) ? phase_x : phase_delay;
  wire [15:0] dc_a2        = (msel == 3'd3) ? dc_a_x : dc_a;
  wire        invert2      = (msel == 3'd4) ? ~invert : invert;

  reg cntr_en_q = 1'b0, en_q = 1'b0, cntr_en_tl_q = 1'b0, en_tl_q = 1'b0;
  reg [7:0] tl_lead_c = 8'd0, tl_lead_e = 8'd0;
  reg [7:0] run_len = 8'd0;
  always @(posedge clk) begin
    cntr_en_q <= cntr_en; en_q <= en; cntr_en_tl_q <= cntr_en_tl; en_tl_q <= en_tl;
    tl_lead_c <= (cntr_en_tl && !cntr_en) ? tl_lead_c + 8'd1 : 8'd0;
    tl_lead_e <= (en_tl && !en)           ? tl_lead_e + 8'd1 : 8'd0;
    if (cntr_en && run_len != 8'hff) run_len <= run_len + 8'd1;
  end
  always @(*) begin
    assume (clk_div <= `P_MAX_CLK_DIV);
    assume (dc_resn <= `P_MAX_DC_RESN);
    assume (msel <= `P_MSEL_MAX);
    assume (dc_resn_x <= `P_MAX_DC_RESN && dc_resn_x != dc_resn);
    assume (phase_x != phase_delay);
    assume (dc_a_x != dc_a);
    if (t <= 8'd5) assume (!cntr_en && !en && !cntr_en_tl && !en_tl);   // static registers: cycles 1..4
    if (cntr_en_q)    assume (cntr_en);                                  // each rises once
    if (en_q)         assume (en);
    if (cntr_en_tl_q) assume (cntr_en_tl);
    if (en_tl_q)      assume (en_tl);
    if (cntr_en) assume (cntr_en_tl);                                    // TL side never later
    if (en)      assume (en_tl);
    assume (tl_lead_c <= `P_MAX_SKEW);
    assume (tl_lead_e <= `P_MAX_SKEW);
    if (cntr_en && !cntr_en_q) assume (tl_lead_c >= `P_MIN_SKEW);
    if (en && !en_q)           assume (tl_lead_e >= `P_MIN_SKEW);
    if (en_tl) assume (cntr_en_tl);                                      // write order: CFG, then PWM_EN
    if (t == 8'd0) assume (!pwm);
    if (!en) assume (run_len <= `P_MAX_IDLE);
    if (en) assume (cntr_en_q);                                          // EN_AFTER_CNTR
    assume (!(dc_a == 16'h7fff && dc_b == 16'h7fff));                    // X_RESETDC
  end
  wire start_cntr = cntr_en & ~cntr_en_q;                                // HONEST_START

  wire        spec_viol, silent_viol;
  wire [25:0] req_viol;
  wire [6:0]  silent_id;
  pwm_spec_oracle u_spec (
    .clk(clk), .rst_n(rst_n), .clk_div(clk_div), .dc_resn(dc_resn), .en(en), .invert(invert),
    .phase_delay(phase_delay), .blink_en(blink_en), .htbt_en(htbt_en), .dc_a(dc_a), .dc_b(dc_b),
    .blink_x(blink_x), .blink_y(blink_y), .cntr_en(cntr_en), .start_cntr(start_cntr), .pwm(pwm),
    .spec_viol(spec_viol), .req_viol(req_viol), .silent_viol(silent_viol), .silent_id(silent_id),
    .exp_pwm(), .exp_valid()
  );
  wire        tw_viol, tw_silent;
  wire [25:0] tw_req;
  wire [6:0]  tw_sid;
  pwm_spec_oracle u_twin (
    .clk(clk), .rst_n(rst_n), .clk_div(clk_div), .dc_resn(dc_resn2), .en(en), .invert(invert2),
    .phase_delay(phase_delay2), .blink_en(blink_en), .htbt_en(htbt_en), .dc_a(dc_a2), .dc_b(dc_b),
    .blink_x(blink_x), .blink_y(blink_y), .cntr_en(cntr_en), .start_cntr(start_cntr), .pwm(pwm),
    .spec_viol(tw_viol), .req_viol(tw_req), .silent_viol(tw_silent), .silent_id(tw_sid),
    .exp_pwm(), .exp_valid()
  );

  wire        chk_err, c_cfg_oob;
  wire [31:0] n_compared;
  pwm_checker_master #(.DEBUG_DC(0)) u_chk (
    .clk(clk), .rst_n(rst_n), .clk_div(clk_div), .dc_resn(dc_resn), .en(en), .invert(invert),
    .phase_delay(phase_delay), .blink_en(blink_en), .htbt_en(htbt_en), .dc_a(dc_a), .dc_b(dc_b),
    .blink_x(blink_x), .blink_y(blink_y), .cntr_en(cntr_en), .en_tl(en_tl), .cntr_en_tl(cntr_en_tl),
    .start_cntr(start_cntr), .pwm(pwm),
    .chk_err(chk_err), .n_compared(n_compared), .n_ignored(), .item_valid(),
    .item_period(), .item_active(), .item_inactive(), .item_phase(), .item_dc(),
    .exp_period(), .exp_active(), .exp_inactive(), .exp_phase(), .exp_dc(),
    .item_checked(), .item_match(), .item_synced(), .sb_synchronized(), .cfg_oob(c_cfg_oob)
  );
  always @(*) if (rst_n) assume (!c_cfg_oob);

  // Horizon.  base = spec_viol && en_tl; cnt counts the steps since base first held.
  wire [3:0]  resn_mx = (dc_resn2 > dc_resn) ? dc_resn2 : dc_resn;
  wire [15:0] pc      = ({15'd0, 1'b1} << (resn_mx + 4'd1)) * (clk_div + 16'd1);   // pulse cycle, core cycles
  wire [15:0] horizon = pc * 16'd`P_H;
  reg  [15:0] cnt;
  reg  [31:0] ncmp_base;
  reg         base_q;
  // Revision 3 (docs/AUDIT_E09.md Section 10 item 4; docs/RESULTS_E09.md Section 3.6): the base is the
  // later of the violation and the CORE-DOMAIN enable.  The scoreboard-side write en_tl leads en by
  // 3..4 cycles and may precede the counter start, so a horizon counted from it can end before the
  // monitor has formed the items of the ignore window (c_cmp0 was reachable in revision 2).
  wire        base = spec_viol && en;
  always @(posedge clk) begin
    if (!rst_n) begin cnt <= 16'd0; ncmp_base <= 32'd0; base_q <= 1'b0; end
    else begin
      base_q <= base;
      if (base && cnt != 16'hffff) cnt <= cnt + 16'd1;
      if (base && !base_q) ncmp_base <= n_compared;
    end
  end
  // The covers are evaluated one step after the horizon step, on registered values: every oracle
  // verdict then covers every line up to and including the horizon line, and chk_d is the checker's
  // verdict after it has processed that line.  The witness is cut at the horizon line.
  reg [15:0] cnt_en;
  always @(posedge clk) begin
    if (!rst_n) cnt_en <= 16'd0;
    else if (en && cnt_en != 16'hffff) cnt_en <= cnt_en + 16'd1;
  end
  wire opp_now = base && (cnt == horizon);
  reg  opp, chk_d, cmp0_d, clean_now_d;
  always @(posedge clk) begin
    if (!rst_n) begin opp <= 1'b0; chk_d <= 1'b0; cmp0_d <= 1'b0; clean_now_d <= 1'b0; end
    else begin
      opp <= opp_now; chk_d <= chk_err; cmp0_d <= (n_compared == ncmp_base);
      clean_now_d <= en && (cnt_en == horizon) && !chk_err && (n_compared != 32'd0);
    end
  end
  wire esc = opp && !chk_d;
  wire twc = !tw_viol;
  wire twd = twc && !tw_silent;
  wire m0  = (msel == 3'd0);

  // clean control: horizon after the PWM_EN write without a violation

  always @(posedge clk) if (rst_n) begin
    e_A01: cover (esc && m0 && req_viol[0]);
    v_A01: cover (opp && m0 && req_viol[0]);
    e_A02: cover (esc && m0 && req_viol[1]);
    v_A02: cover (opp && m0 && req_viol[1]);
    e_A03: cover (esc && m0 && req_viol[2]);
    v_A03: cover (opp && m0 && req_viol[2]);
    e_A04: cover (esc && m0 && req_viol[3]);
    v_A04: cover (opp && m0 && req_viol[3]);
    e_A05: cover (esc && m0 && req_viol[4]);
    v_A05: cover (opp && m0 && req_viol[4]);
    e_A06: cover (esc && m0 && req_viol[5]);
    v_A06: cover (opp && m0 && req_viol[5]);
    e_A07: cover (esc && m0 && req_viol[6]);
    v_A07: cover (opp && m0 && req_viol[6]);
    e_A08: cover (esc && m0 && req_viol[7]);
    v_A08: cover (opp && m0 && req_viol[7]);
    e_A09: cover (esc && m0 && req_viol[8]);
    v_A09: cover (opp && m0 && req_viol[8]);
    e_A10: cover (esc && m0 && req_viol[9]);
    v_A10: cover (opp && m0 && req_viol[9]);
    e_A11: cover (esc && m0 && req_viol[10]);
    v_A11: cover (opp && m0 && req_viol[10]);
    e_A12: cover (esc && m0 && req_viol[11]);
    v_A12: cover (opp && m0 && req_viol[11]);
    e_A13: cover (esc && m0 && req_viol[12]);
    v_A13: cover (opp && m0 && req_viol[12]);
    e_A14: cover (esc && m0 && req_viol[13]);
    v_A14: cover (opp && m0 && req_viol[13]);
    e_A15: cover (esc && m0 && req_viol[14]);
    v_A15: cover (opp && m0 && req_viol[14]);
    e_A16: cover (esc && m0 && req_viol[15]);
    v_A16: cover (opp && m0 && req_viol[15]);
    e_A17: cover (esc && m0 && req_viol[16]);
    v_A17: cover (opp && m0 && req_viol[16]);
    e_A18: cover (esc && m0 && req_viol[17]);
    v_A18: cover (opp && m0 && req_viol[17]);
    e_A19: cover (esc && m0 && req_viol[18]);
    v_A19: cover (opp && m0 && req_viol[18]);
    e_A20: cover (esc && m0 && req_viol[19]);
    v_A20: cover (opp && m0 && req_viol[19]);
    e_A21: cover (esc && m0 && req_viol[20]);
    v_A21: cover (opp && m0 && req_viol[20]);
    e_A22: cover (esc && m0 && req_viol[21]);
    v_A22: cover (opp && m0 && req_viol[21]);
    e_A23: cover (esc && m0 && req_viol[22]);
    v_A23: cover (opp && m0 && req_viol[22]);
    e_A24: cover (esc && m0 && req_viol[23]);
    v_A24: cover (opp && m0 && req_viol[23]);
    e_A25: cover (esc && m0 && req_viol[24]);
    v_A25: cover (opp && m0 && req_viol[24]);
    e_A26: cover (esc && m0 && req_viol[25]);
    v_A26: cover (opp && m0 && req_viol[25]);
    e_P_RESN: cover (esc && twc && msel == 3'd1);
    v_P_RESN: cover (opp && twc && msel == 3'd1);
    e_P_RESN_lt: cover (esc && twc && msel == 3'd1 && (dc_resn2 < dc_resn));
    v_P_RESN_lt: cover (opp && twc && msel == 3'd1 && (dc_resn2 < dc_resn));
    e_P_RESN_gt: cover (esc && twc && msel == 3'd1 && (dc_resn2 > dc_resn));
    v_P_RESN_gt: cover (opp && twc && msel == 3'd1 && (dc_resn2 > dc_resn));
    e_PD_RESN: cover (esc && twd && msel == 3'd1);
    v_PD_RESN: cover (opp && twd && msel == 3'd1);
    e_PD_RESN_lt: cover (esc && twd && msel == 3'd1 && (dc_resn2 < dc_resn));
    v_PD_RESN_lt: cover (opp && twd && msel == 3'd1 && (dc_resn2 < dc_resn));
    e_PD_RESN_gt: cover (esc && twd && msel == 3'd1 && (dc_resn2 > dc_resn));
    v_PD_RESN_gt: cover (opp && twd && msel == 3'd1 && (dc_resn2 > dc_resn));
    e_P_PHASE: cover (esc && twc && msel == 3'd2);
    v_P_PHASE: cover (opp && twc && msel == 3'd2);
    e_PD_PHASE: cover (esc && twd && msel == 3'd2);
    v_PD_PHASE: cover (opp && twd && msel == 3'd2);
    e_P_DUTY: cover (esc && twc && msel == 3'd3);
    v_P_DUTY: cover (opp && twc && msel == 3'd3);
    e_P_DUTY_lt: cover (esc && twc && msel == 3'd3 && (dc_a2 < dc_a));
    v_P_DUTY_lt: cover (opp && twc && msel == 3'd3 && (dc_a2 < dc_a));
    e_P_DUTY_gt: cover (esc && twc && msel == 3'd3 && (dc_a2 > dc_a));
    v_P_DUTY_gt: cover (opp && twc && msel == 3'd3 && (dc_a2 > dc_a));
    e_PD_DUTY: cover (esc && twd && msel == 3'd3);
    v_PD_DUTY: cover (opp && twd && msel == 3'd3);
    e_PD_DUTY_lt: cover (esc && twd && msel == 3'd3 && (dc_a2 < dc_a));
    v_PD_DUTY_lt: cover (opp && twd && msel == 3'd3 && (dc_a2 < dc_a));
    e_PD_DUTY_gt: cover (esc && twd && msel == 3'd3 && (dc_a2 > dc_a));
    v_PD_DUTY_gt: cover (opp && twd && msel == 3'd3 && (dc_a2 > dc_a));
    e_P_INVERT: cover (esc && twc && msel == 3'd4);
    v_P_INVERT: cover (opp && twc && msel == 3'd4);
    e_P_INVERT_to1: cover (esc && twc && msel == 3'd4 && (!invert));
    v_P_INVERT_to1: cover (opp && twc && msel == 3'd4 && (!invert));
    e_P_INVERT_to0: cover (esc && twc && msel == 3'd4 && (invert));
    v_P_INVERT_to0: cover (opp && twc && msel == 3'd4 && (invert));
    e_PD_INVERT: cover (esc && twd && msel == 3'd4);
    v_PD_INVERT: cover (opp && twd && msel == 3'd4);
    e_PD_INVERT_to1: cover (esc && twd && msel == 3'd4 && (!invert));
    v_PD_INVERT_to1: cover (opp && twd && msel == 3'd4 && (!invert));
    e_PD_INVERT_to0: cover (esc && twd && msel == 3'd4 && (invert));
    v_PD_INVERT_to0: cover (opp && twd && msel == 3'd4 && (invert));
  end
  always @(posedge clk) if (rst_n) begin
    c_clean: cover (m0 && clean_now_d && !spec_viol && !silent_viol);
    c_cmp0:  cover (esc && cmp0_d);
  end
  wire unused = &{1'b0, silent_id, tw_req, tw_sid};
endmodule
`default_nettype wire
