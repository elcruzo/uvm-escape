// Product machine for checker conformance (scenario v1: static configuration, PWM_EN before CNTR_EN).
//
//   free inputs ──► spec oracle  ──► spec_viol
//              └──► checker port ──► chk_err
//
// Queries (SymbiYosys cover mode; a reached cover is a witness trace):
//   c_unsound    : the specification has been violated for at least SETTLE cycles, the checker
//                  has processed at least MIN_ITEMS items since the violation, and the checker
//                  has not rejected.                                   (scoreboard escape)
//   c_incomplete : the checker has rejected and the specification is not violated. (false alarm)
//
// Two oracle instances are used so that neither query depends on a contested reading:
//   u_perm   (permissive: ambiguous and specification-silent behaviour is not a violation) decides
//            c_unsound  -- an escape must violate the documentation under the permissive reading;
//   u_strict (strict: every default enforced) decides c_incomplete -- a false alarm must be a
//            trace that is legal even under the strictest reading.
//
// Defines: CHECKER_EG | CHECKER_MASTER select the checker version.
//          HONEST_START   constrains start_cntr to the first cycle of cntr_en (as the real DUT
//                         produces it); without it start_cntr is a free input (a faulty DUT).
//          PLAIN_ONLY     restricts to blink_en = 0.
//          PRE_QUIET      the pin does not toggle before the counter starts (the strict oracle
//                         of this snapshot leaves that interval unchecked when INVERT = 1)
//          Exclusions of defect classes already found (counterexample-guided enumeration):
//          X_BLINKX0      assume blink_x != 0
//          X_RESETDC      assume not (dc_a == dc_b == 0x7fff)
//          X_DUTY0        assume the rounded duty is neither 0 nor would the pulse be absent
//          X_PERIOD       assume the pin repeats with the configured period after start-up
`default_nettype none
`ifndef P_MAX_CLK_DIV
 `define P_MAX_CLK_DIV 1
`endif
`ifndef P_MAX_DC_RESN
 `define P_MAX_DC_RESN 1
`endif
`ifndef P_SETTLE
 `define P_SETTLE 24
`endif
`ifndef P_ERR_SETTLE
 `define P_ERR_SETTLE 20
`endif
`ifndef P_MIN_ITEMS
 `define P_MIN_ITEMS 3
`endif
module conf_top #(
  parameter int MAX_CLK_DIV = `P_MAX_CLK_DIV,
  parameter int MAX_DC_RESN = `P_MAX_DC_RESN,
  parameter int SETTLE      = `P_SETTLE,
  parameter int MIN_ITEMS   = `P_MIN_ITEMS,
  parameter int ERR_SETTLE  = `P_ERR_SETTLE  // cycles the strict oracle must stay unviolated after chk_err
) (
  input wire clk
);
  // ---- free configuration (constant) and stimulus -------------------------------------------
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
  (* anyseq *)   reg        start_free;
  (* anyseq *)   reg        pwm;
  wire en = 1'b1;

  reg [7:0] t = 8'd0;
  always @(posedge clk) if (t != 8'hff) t <= t + 8'd1;
  wire rst_n = (t != 8'd0);

  reg cntr_en_q = 1'b0;
  reg pwm_q     = 1'b0;
  always @(posedge clk) begin
    cntr_en_q <= cntr_en;
    pwm_q     <= pwm;
  end
  always @(*) begin
    assume (clk_div <= MAX_CLK_DIV);
    assume (dc_resn <= MAX_DC_RESN);
    assume (!htbt_en || blink_en);
    if (t <= 8'd6) assume (!cntr_en);           // registers are written during cycles 1..5
    if (cntr_en_q) assume (cntr_en);            // CNTR_EN rises once and stays high
    if (t == 8'd0) assume (!pwm);               // reset value of the output flop
`ifdef PLAIN_ONLY
    assume (!blink_en);
`endif
`ifdef PRE_QUIET
    if (t >= 8'd2 && !cntr_en) assume (pwm == pwm_q);
`endif
`ifdef X_BLINKX0
    assume (blink_x != 16'd0);
`endif
`ifdef X_RESETDC
    assume (!(dc_a == 16'h7fff && dc_b == 16'h7fff));
`endif
`ifdef X_DUTY0
    assume ((dc_a >> (15 - dc_resn)) != 16'd0);
`endif
  end
`ifdef X_PERIOD
  // The pin is periodic with the configured pulse period from 2 periods after the counter start.
  wire [7:0] period = (8'(clk_div) + 8'd1) << (dc_resn + 4'd1);
  reg [63:0] pwm_hist = 64'd0;
  reg [7:0]  run_len  = 8'd0;
  always @(posedge clk) begin
    pwm_hist <= {pwm_hist[62:0], pwm};
    if (cntr_en && run_len != 8'hff) run_len <= run_len + 8'd1;
  end
  always @(*) if (run_len > (period << 1)) assume (pwm == pwm_hist[period - 8'd1]);
`endif
`ifdef HONEST_START
  wire start_cntr = cntr_en & ~cntr_en_q;
`else
  wire start_cntr = start_free;
`endif

  // ---- the two machines -------------------------------------------------------------------------
  wire        spec_viol, strict_viol;
  wire [24:0] req_viol, strict_req;
  pwm_spec_oracle #(
    .WRAP_MODE(1), .HB_EQ_MODE(2), .CHECK_IDLE(0), .CHECK_IDLE_INV(0)
  ) u_perm (
    .clk, .rst_n, .clk_div, .dc_resn, .en, .invert, .phase_delay, .blink_en, .htbt_en,
    .dc_a, .dc_b, .blink_x, .blink_y, .cntr_en, .start_cntr, .pwm,
    .spec_viol(spec_viol), .req_viol(req_viol), .exp_pwm(), .exp_valid()
  );
  pwm_spec_oracle u_strict (
    .clk, .rst_n, .clk_div, .dc_resn, .en, .invert, .phase_delay, .blink_en, .htbt_en,
    .dc_a, .dc_b, .blink_x, .blink_y, .cntr_en, .start_cntr, .pwm,
    .spec_viol(strict_viol), .req_viol(strict_req), .exp_pwm(), .exp_valid()
  );

  wire        chk_err, item_valid, cfg_oob;
  wire [31:0] n_compared, n_ignored;
`ifdef CHECKER_EG
  pwm_checker_eg #(.DEBUG_DC(0)) u_chk (
`else
  pwm_checker_master #(.DEBUG_DC(0)) u_chk (
`endif
    .clk, .rst_n, .clk_div, .dc_resn, .en, .invert, .phase_delay, .blink_en, .htbt_en,
    .dc_a, .dc_b, .blink_x, .blink_y, .cntr_en, .start_cntr, .pwm,
    .chk_err, .n_compared, .n_ignored, .item_valid, .cfg_oob
  );

  // ---- bookkeeping ------------------------------------------------------------------------------
  reg [7:0] since_viol  = 8'd0;   // cycles since the first specification violation
  reg [7:0] items_since = 8'd0;   // monitor items emitted since the first violation
  reg [7:0] since_err   = 8'd0;   // cycles since the checker rejected
  // Registers of the two machines hold arbitrary values at solver step 0 (before their
  // synchronous reset applies), so nothing is counted until reset has been released.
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
      c_unsound:    cover (spec_viol && !chk_err && since_viol >= SETTLE && items_since >= MIN_ITEMS);
      c_incomplete: cover (chk_err && !strict_viol && since_err >= ERR_SETTLE);
    end
  end
endmodule
`default_nettype wire
