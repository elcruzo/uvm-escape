// Wraps the real OpenTitan pwm_core (master) behind the harness/INTERFACE.md scenario.
// Channel 0 only; channels 1..5 are left at reset values.
//
// Register-write emulation (core clock domain, i.e. after reg_top's CDC):
//   cycle W   : DUTY_CYCLE_0   (a.qe, b.qe)        W = chan_wr_at (>= 1; default 1)
//   cycle W+1 : BLINK_PARAM_0  (x.qe, y.qe)
//   cycle W+2 : PWM_PARAM_0    (phase_delay.qe, htbt_en.qe, blink_en.qe)
//   cycle W+3 : INVERT         (invert[*].qe)
//   cycle W+4 : PWM_EN         (pwm_en[*].qe)
// W may be before or after the cntr_en rise (the regression always enables the channel after
// the counter; see docs/SELF_REVIEW_01.md E2). Writes on consecutive cycles are faster than the
// real TL-UL + CDC path allows; only their order and the PWM_EN time matter to pwm_core.
//   cycle of cntr_en rise: CFG          (clk_div, dc_resn, cntr_en .qe)
// Before its write each field holds its reset value (taken from pwm.hjson / pwm_reg_top).
module pwm_rtl_wrap
  import pwm_reg_pkg::*;
(
  input  logic        clk,
  input  logic        rst_n,
  input  logic [15:0] clk_div,
  input  logic [3:0]  dc_resn,
  input  logic        en,
  input  logic        invert,
  input  logic [15:0] phase_delay,
  input  logic        blink_en,
  input  logic        htbt_en,
  input  logic [15:0] dc_a,
  input  logic [15:0] dc_b,
  input  logic [15:0] blink_x,
  input  logic [15:0] blink_y,
  input  logic        cntr_en,
  input  logic [15:0] chan_wr_at,
  output logic        en_q,       // PWM_EN.EN_0.q as seen by pwm_core
  output logic        start_cntr,
  output logic        pwm,
  output logic        cfg_done    // all channel registers have been written
);
  logic [3:0]  step;       // 0 = before the write burst; 1..5 = the five writes; >5 = done
  logic [15:0] cyc;        // index of the current cycle (0 = first cycle after reset release)
  logic        cntr_en_d;
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      step      <= '0;
      cyc       <= '0;
      cntr_en_d <= 1'b0;
    end else begin
      cyc <= cyc + 16'd1;
      if (step == 4'd0) begin
        if (cyc + 16'd1 == chan_wr_at) step <= 4'd1;
      end else if (step != 4'd15) step <= step + 4'd1;
      cntr_en_d <= cntr_en;
    end
  end
  assign cfg_done = (step > 4'd5);

  pwm_reg2hw_t reg2hw;
  always_comb begin
    reg2hw = '0;
    // Reset values per pwm.hjson: CFG.CLK_DIV=0x8000, DC_RESN=7, DUTY_CYCLE.A/B=0x7fff.
    reg2hw.cfg.clk_div.q = cntr_en ? 27'(clk_div) : 27'h8000;
    reg2hw.cfg.dc_resn.q = cntr_en ? dc_resn : 4'd7;
    reg2hw.cfg.cntr_en.q = cntr_en;
    reg2hw.cfg.clk_div.qe = cntr_en & ~cntr_en_d;
    reg2hw.cfg.dc_resn.qe = cntr_en & ~cntr_en_d;
    reg2hw.cfg.cntr_en.qe = cntr_en & ~cntr_en_d;

    reg2hw.duty_cycle[0].a.q  = (step >= 4'd1) ? dc_a : 16'h7fff;
    reg2hw.duty_cycle[0].b.q  = (step >= 4'd1) ? dc_b : 16'h7fff;
    reg2hw.duty_cycle[0].a.qe = (step == 4'd1);
    reg2hw.duty_cycle[0].b.qe = (step == 4'd1);
    for (int i = 1; i < 6; i++) begin
      reg2hw.duty_cycle[i].a.q = 16'h7fff;
      reg2hw.duty_cycle[i].b.q = 16'h7fff;
    end

    reg2hw.blink_param[0].x.q  = (step >= 4'd2) ? blink_x : 16'h0;
    reg2hw.blink_param[0].y.q  = (step >= 4'd2) ? blink_y : 16'h0;
    reg2hw.blink_param[0].x.qe = (step == 4'd2);
    reg2hw.blink_param[0].y.qe = (step == 4'd2);

    reg2hw.pwm_param[0].phase_delay.q  = (step >= 4'd3) ? phase_delay : 16'h0;
    reg2hw.pwm_param[0].htbt_en.q      = (step >= 4'd3) ? htbt_en : 1'b0;
    reg2hw.pwm_param[0].blink_en.q     = (step >= 4'd3) ? blink_en : 1'b0;
    reg2hw.pwm_param[0].phase_delay.qe = (step == 4'd3);
    reg2hw.pwm_param[0].htbt_en.qe     = (step == 4'd3);
    reg2hw.pwm_param[0].blink_en.qe    = (step == 4'd3);

    reg2hw.invert[0].q = (step >= 4'd4) ? invert : 1'b0;
    for (int i = 0; i < 6; i++) reg2hw.invert[i].qe = (step == 4'd4);

    reg2hw.pwm_en[0].q = (step >= 4'd5) ? en : 1'b0;
    for (int i = 0; i < 6; i++) reg2hw.pwm_en[i].qe = (step == 4'd5);
  end

  logic [5:0] pwm_o;
  pwm_core #(.NOutputs(6)) u_core (
    .clk_core_i (clk),
    .rst_core_ni(rst_n),
    .reg2hw     (reg2hw),
    .pwm_o      (pwm_o)
  );
  assign pwm        = pwm_o[0];
  assign en_q       = reg2hw.pwm_en[0].q;
`ifdef START_CNTR_PATH
  assign start_cntr = `START_CNTR_PATH;
`else
  assign start_cntr = u_core.clr_phase_cntr;
`endif
endmodule
