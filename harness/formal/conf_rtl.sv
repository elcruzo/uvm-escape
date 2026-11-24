// Completeness query with the real design in the loop (scenario v2).
//
//   free configuration and write times ──► real pwm_core (via rtl_harness/pwm_rtl_wrap.sv) ──► pwm, start_cntr
//                                                                   │
//                                              checker port ◄───────┘──► chk_err
//                                              spec oracle  ◄───────┘──► spec_viol, silent_viol
//
// c_reject : the checker rejects the real design.  Every witness is a rejection of unmodified
//            RTL: a checker false alarm if the oracle is silent, an RTL/specification discrepancy
//            if the oracle also objects.
// c_reject_clean : as above, and the oracle reports neither layer for ERR_SETTLE further cycles.
// An unreached cover at depth N is a bounded guarantee: within the configuration space below,
// the checker accepts the real design for N cycles.
//
// Defines: CHECKER_EG | CHECKER_MASTER, PLAIN_ONLY, exclusions X_* (classes already found).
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
`ifndef P_MIN_SKEW
 `define P_MIN_SKEW 0
`endif
`ifndef P_ERR_SETTLE
 `define P_ERR_SETTLE 6
`endif
`ifndef P_MAX_IDLE
 `define P_MAX_IDLE 255
`endif
module conf_rtl (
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
  (* anyconst *) reg [7:0]  en_wr_at;      // cycle at which PWM_EN takes effect in the core domain
  (* anyconst *) reg [7:0]  cntr_at;       // cycle at which CFG.CNTR_EN takes effect
  (* anyconst *) reg [2:0]  skew_c;        // scoreboard sees the CFG write this many cycles earlier
  (* anyconst *) reg [2:0]  skew_e;        // scoreboard sees the PWM_EN write this many cycles earlier

  reg [7:0] t = 8'd0;                      // t = 0 is the reset cycle; trace cycle index = t - 1
  always @(posedge clk) if (t != 8'hff) t <= t + 8'd1;
  wire rst_n = (t != 8'd0);
  wire [7:0] cyc = t - 8'd1;

  always @(*) begin
    assume (clk_div <= `P_MAX_CLK_DIV);
    assume (dc_resn <= `P_MAX_DC_RESN);
    assume (!htbt_en || blink_en);
    assume (cntr_at >= 8'd6 && cntr_at <= 8'd12);
    assume (en_wr_at > cntr_at);                          // regression order: PWM_EN after CNTR_EN
    assume (skew_c <= `P_MAX_SKEW && skew_e <= `P_MAX_SKEW);
    assume (skew_c >= `P_MIN_SKEW && skew_e >= `P_MIN_SKEW);   // real register CDC: 3 to 4 (replay AUDIT_01)
    assume (en_wr_at - skew_e > cntr_at - skew_c);        // the scoreboard sees CFG before PWM_EN
    assume (en_wr_at - cntr_at <= `P_MAX_IDLE);
`ifdef PLAIN_ONLY
    assume (!blink_en);
`endif
`ifdef X_BLINKX0
    assume (blink_x != 16'd0);
`endif
`ifdef X_RESETDC
    assume (!(dc_a == 16'h7fff && dc_b == 16'h7fff));
`endif
`ifdef X_LATE_EN
    // Exclude the E02 class: PWM_EN lands within SettleTime (4) pulse cycles of the counter start.
    assume ({8'd0, en_wr_at} + 16'd2 - {8'd0, cntr_at} <= ((16'd4 * ({8'd0, clk_div[7:0]} + 16'd1)) << (dc_resn + 4'd1)));
`endif
  end

  wire cntr_en    = rst_n && (cyc >= cntr_at);
  wire cntr_en_tl = rst_n && (cyc >= cntr_at - {5'd0, skew_c});
  wire en_tl      = rst_n && (cyc >= en_wr_at - {5'd0, skew_e});

  wire start_cntr, pwm, en_q, cfg_done;
  pwm_rtl_wrap u_dut (
    .clk, .rst_n, .clk_div, .dc_resn, .en(1'b1), .invert, .phase_delay, .blink_en, .htbt_en,
    .dc_a, .dc_b, .blink_x, .blink_y, .cntr_en, .en_wr_at({8'd0, en_wr_at}),
    .en_q, .start_cntr, .pwm, .cfg_done
  );

  wire        spec_viol, silent_viol;
  wire [25:0] req_viol;
  wire [6:0]  silent_id;
  pwm_spec_oracle u_spec (
    .clk, .rst_n, .clk_div, .dc_resn, .en(en_q), .invert, .phase_delay, .blink_en, .htbt_en,
    .dc_a, .dc_b, .blink_x, .blink_y, .cntr_en, .start_cntr, .pwm,
    .spec_viol, .req_viol, .silent_viol, .silent_id, .exp_pwm(), .exp_valid()
  );

  wire chk_err, item_valid, cfg_oob;
`ifdef CHECKER_EG
  pwm_checker_eg #(.DEBUG_DC(0)) u_chk (
`else
  pwm_checker_master #(.DEBUG_DC(0)) u_chk (
`endif
    .clk, .rst_n, .clk_div, .dc_resn, .en(en_q), .invert, .phase_delay, .blink_en, .htbt_en,
    .dc_a, .dc_b, .blink_x, .blink_y, .cntr_en, .en_tl, .cntr_en_tl, .start_cntr, .pwm,
    .chk_err, .item_valid, .cfg_oob
  );

  reg [7:0] since_err = 8'd0;
  always @(posedge clk) begin
    if (!rst_n) since_err <= 8'd0;
    else if (chk_err && since_err != 8'hff) since_err <= since_err + 8'd1;
  end
  always @(posedge clk) begin
    if (rst_n) begin
      c_reject:       cover (chk_err);
      c_reject_clean: cover (chk_err && !spec_viol && !silent_viol && since_err >= `P_ERR_SETTLE);
    end
  end
endmodule
`default_nettype wire
