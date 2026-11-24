// Product machine for checker conformance, scenario v2 (harness/INTERFACE.md):
// static channel registers, CFG.CNTR_EN rises once, PWM_EN rises once at a free cycle before or
// after it, and the scoreboard observes each of the two register writes between 0 and MAX_SKEW
// cycles before the core-domain register changes.
//
//   free inputs ──► spec oracle (two layers) ──► spec_viol, silent_viol
//              └──► checker port             ──► chk_err
//
// Queries (SymbiYosys cover mode; a reached cover is a witness trace):
//   c_unsound    : spec_viol for at least SETTLE cycles with at least MIN_ITEMS monitor items
//                  since, and the checker has not rejected.                  (scoreboard escape)
//   c_incomplete : the checker rejected at least ERR_SETTLE cycles ago and the trace still shows
//                  neither a specification violation nor a silent-default deviation. (false alarm)
//
// Defines: CHECKER_EG | CHECKER_MASTER; HONEST_START (start_cntr = first cycle of cntr_en);
//          PLAIN_ONLY (blink_en = 0); EN_AFTER_CNTR (PWM_EN rises after CNTR_EN, as in every
//          regression sequence); exclusions X_* of classes already found (see below).
// Parameters are passed as defines P_<NAME> by run_conf.sh.
`default_nettype none
`ifndef P_MAX_CLK_DIV
 `define P_MAX_CLK_DIV 0
`endif
`ifndef P_MAX_DC_RESN
 `define P_MAX_DC_RESN 1
`endif
`ifndef P_MAX_SKEW
 `define P_MAX_SKEW 2
`endif
`ifndef P_SETTLE
 `define P_SETTLE 24
`endif
`ifndef P_MIN_ITEMS
 `define P_MIN_ITEMS 3
`endif
`ifndef P_ERR_SETTLE
 `define P_ERR_SETTLE 10
`endif
`ifndef P_MAX_IDLE
 `define P_MAX_IDLE 255
`endif
module conf_top2 (
  input wire clk
);
  (* anyconst *) reg [15:0] clk_div;
  (* anyconst *) reg [3:0]  dc_resn;
  (* anyconst *) reg        invert;
  (* anyconst *) reg [15:0] phase_delay;
  (* anyconst *) reg        blink_en;
  (* anyconst *) reg        htbt_en;
  (* anyconst *) reg [15:0] dc_a;
  (* anyconst *) reg [15:0] dc_b;
  (* anyconst *) reg [15:0] blink_x;
  (* anyconst *) reg [15:0] blink_y;
  (* anyseq *)   reg        cntr_en;
  (* anyseq *)   reg        en;
  (* anyseq *)   reg        cntr_en_tl;
  (* anyseq *)   reg        en_tl;
  (* anyseq *)   reg        start_free;
  (* anyseq *)   reg        pwm;

  reg [7:0] t = 8'd0;
  always @(posedge clk) if (t != 8'hff) t <= t + 8'd1;
  wire rst_n = (t != 8'd0);

  reg cntr_en_q = 1'b0, en_q = 1'b0, cntr_en_tl_q = 1'b0, en_tl_q = 1'b0;
  reg [7:0] tl_lead_c = 8'd0, tl_lead_e = 8'd0;   // cycles a TL-side signal has led its core-side twin
  reg [7:0] run_len = 8'd0;                       // cycles since cntr_en rose
  always @(posedge clk) begin
    cntr_en_q <= cntr_en; en_q <= en; cntr_en_tl_q <= cntr_en_tl; en_tl_q <= en_tl;
    tl_lead_c <= (cntr_en_tl && !cntr_en) ? tl_lead_c + 8'd1 : 8'd0;
    tl_lead_e <= (en_tl && !en)           ? tl_lead_e + 8'd1 : 8'd0;
    if (cntr_en && run_len != 8'hff) run_len <= run_len + 8'd1;
  end
  always @(*) begin
    assume (clk_div <= `P_MAX_CLK_DIV);
    assume (dc_resn <= `P_MAX_DC_RESN);
    assume (!htbt_en || blink_en);
    if (t <= 8'd5) assume (!cntr_en && !en && !cntr_en_tl && !en_tl);   // static registers: cycles 1..4
    if (cntr_en_q)    assume (cntr_en);                                  // each rises once
    if (en_q)         assume (en);
    if (cntr_en_tl_q) assume (cntr_en_tl);
    if (en_tl_q)      assume (en_tl);
    if (cntr_en) assume (cntr_en_tl);                                    // TL side never later
    if (en)      assume (en_tl);
    assume (tl_lead_c <= `P_MAX_SKEW);                                   // ... and at most MAX_SKEW earlier
    assume (tl_lead_e <= `P_MAX_SKEW);
    if (en_tl) assume (cntr_en_tl);                                      // write order: CFG, then PWM_EN
    if (t == 8'd0) assume (!pwm);
    if (!en) assume (run_len <= `P_MAX_IDLE);
`ifdef EN_AFTER_CNTR
    if (en) assume (cntr_en_q);
`endif
`ifdef PLAIN_ONLY
    assume (!blink_en);
`endif
`ifdef X_BLINKX0
    assume (blink_x != 16'd0);
`endif
`ifdef X_RESETDC
    assume (!(dc_a == 16'h7fff && dc_b == 16'h7fff));
`endif
  end
`ifdef HONEST_START
  wire start_cntr = cntr_en & ~cntr_en_q;
`else
  wire start_cntr = start_free;
`endif

  wire        spec_viol, silent_viol;
  wire [25:0] req_viol;
  wire [6:0]  silent_id;
  pwm_spec_oracle u_spec (
    .clk, .rst_n, .clk_div, .dc_resn, .en, .invert, .phase_delay, .blink_en, .htbt_en,
    .dc_a, .dc_b, .blink_x, .blink_y, .cntr_en, .start_cntr, .pwm,
    .spec_viol, .req_viol, .silent_viol, .silent_id, .exp_pwm(), .exp_valid()
  );

  wire        chk_err, item_valid, cfg_oob;
`ifdef CHECKER_EG
  pwm_checker_eg #(.DEBUG_DC(0)) u_chk (
`else
  pwm_checker_master #(.DEBUG_DC(0)) u_chk (
`endif
    .clk, .rst_n, .clk_div, .dc_resn, .en, .invert, .phase_delay, .blink_en, .htbt_en,
    .dc_a, .dc_b, .blink_x, .blink_y, .cntr_en, .en_tl, .cntr_en_tl, .start_cntr, .pwm,
    .chk_err, .item_valid, .cfg_oob
  );

  // Bookkeeping. Machine registers are arbitrary at solver step 0; count only after reset.
  reg [7:0] since_viol = 8'd0, items_since = 8'd0, since_err = 8'd0;
  always @(posedge clk) begin
    if (!rst_n) begin
      since_err <= 8'd0; since_viol <= 8'd0; items_since <= 8'd0;
    end else begin
      if (chk_err && since_err != 8'hff) since_err <= since_err + 8'd1;
      if (spec_viol && since_viol != 8'hff) since_viol <= since_viol + 8'd1;
      if (spec_viol && item_valid && items_since != 8'hff) items_since <= items_since + 8'd1;
    end
  end
  always @(posedge clk) begin
    if (rst_n) begin
`ifndef NO_UNSOUND
      c_unsound:    cover (spec_viol && !chk_err && since_viol >= `P_SETTLE && items_since >= `P_MIN_ITEMS);
`endif
`ifndef NO_INCOMPLETE
      c_incomplete: cover (chk_err && !spec_viol && !silent_viol && since_err >= `P_ERR_SETTLE);
`endif
    end
  end
endmodule
`default_nettype wire
