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
//          regression sequence); exclusions X_* of classes already found (Section "Exclusions"
//          below; experiment E05, docs/RESULTS_E05.md).
// Parameters are passed as defines P_<NAME> by run_conf.sh / run_unsound.sh.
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
`ifndef P_BLINK_MIN
 `define P_BLINK_MIN 4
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
    if (cntr_en && !cntr_en_q) assume (tl_lead_c >= `P_MIN_SKEW);        // ... and at least MIN_SKEW
    if (en && !en_q)           assume (tl_lead_e >= `P_MIN_SKEW);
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

  // Oracle. Default: the documentation parameters (LAT 2, EN_LAT 1; spec/requirements.md REQ-05,
  // REQ-12b). With ORACLE_EG a second instance uses the latencies of the earlgrey_1.0.0
  // implementation, which has no output register (LAT 1, EN_LAT 0; docs/RESULTS_E05.md,
  // Section 3.1), and spec_viol requires a violation under BOTH parameter sets: a trace counts
  // only if it is illegal as documented and illegal for the calibrated earlgrey design.
  wire        spec_viol_d, silent_viol;
  wire [25:0] req_viol;
  wire [6:0]  silent_id;
  pwm_spec_oracle u_spec (
    .clk, .rst_n, .clk_div, .dc_resn, .en, .invert, .phase_delay, .blink_en, .htbt_en,
    .dc_a, .dc_b, .blink_x, .blink_y, .cntr_en, .start_cntr, .pwm,
    .spec_viol(spec_viol_d), .req_viol, .silent_viol, .silent_id, .exp_pwm(), .exp_valid()
  );
`ifdef ORACLE_EG
  wire spec_viol_i;
  pwm_spec_oracle #(.LAT_MIN(1), .LAT_MAX(1), .EN_LAT(0)) u_spec_i (
    .clk, .rst_n, .clk_div, .dc_resn, .en, .invert, .phase_delay, .blink_en, .htbt_en,
    .dc_a, .dc_b, .blink_x, .blink_y, .cntr_en, .start_cntr, .pwm,
    .spec_viol(spec_viol_i), .req_viol(), .silent_viol(), .silent_id(), .exp_pwm(), .exp_valid()
  );
  wire spec_viol = spec_viol_d & spec_viol_i;
`else
  wire spec_viol = spec_viol_d;
`endif

  wire        chk_err, item_valid, cfg_oob, item_checked, item_match;
  wire        sb_synchronized;   // master: `synchronized` before the item of this step is processed
  wire        item_synced;   // master: synchronize_blink_state() ran for this item (pwm_scoreboard.sv:358-364)
  wire [31:0] item_period, exp_period, exp_active, exp_inactive;
`ifdef CHECKER_EG
  pwm_checker_eg #(.DEBUG_DC(0)) u_chk (
`else
  pwm_checker_master #(.DEBUG_DC(0)) u_chk (
`endif
    .clk, .rst_n, .clk_div, .dc_resn, .en, .invert, .phase_delay, .blink_en, .htbt_en,
    .dc_a, .dc_b, .blink_x, .blink_y, .cntr_en, .en_tl, .cntr_en_tl, .start_cntr, .pwm,
    .chk_err, .item_valid, .cfg_oob, .item_checked, .item_match,
`ifndef CHECKER_EG
    .item_synced, .sb_synchronized,
`endif
    .item_period, .exp_period, .exp_active, .exp_inactive
  );
`ifdef CHECKER_EG
  assign item_synced = 1'b0;
  assign sb_synchronized = 1'b0;
`endif

  // Bookkeeping. Machine registers are arbitrary at solver step 0; count only after reset.
  //
  // Alignment: the oracle registers its verdict, so a violation in cycle v is visible as
  // spec_viol from step v+1; the checker's item_* outputs are combinational, so the item that
  // ends with the pin value of cycle v is visible in step v. The item stream is therefore delayed
  // by one step (suffix _d) before it is related to spec_viol.
  //
  // Covering item: the first monitor item that ends in or after the cycle of the first
  // specification violation. It is the first item that can carry evidence of the violation.
  // Its disposition by the scoreboard names the mechanism of an escape (classes of E05).
  reg [7:0] since_viol = 8'd0, items_since = 8'd0, since_err = 8'd0;
  reg [7:0] n_items = 8'd0;                 // items emitted before the current step
  reg       iv_d = 1'b0, chk_d = 1'b0, fper_d = 1'b0, fdc_d = 1'b0, cov_seen = 1'b0;
  reg [7:0] idx_d = 8'd0;                   // index (0-based) of the delayed item
  reg       pwm_q = 1'b0;                   // pin in the previous cycle
  reg       syn_d = 1'b0;                   // delayed item_synced
  reg       cov_per = 1'b0, cov_ign = 1'b0;  // disposition of the covering item (controls)
  reg       mon_on = 1'b0;                  // master monitor: `monitoring` (pwm_monitor.sv:143)
  // An item that the master monitor emits through its idle branch (no rising edge in the cycle,
  // pwm_monitor.sv:179-196) describes the pulse cycle that ended one cycle earlier; when it is
  // emitted in the violation cycle itself it carries no evidence and is not the covering item.
  reg       idle_d = 1'b0, viol_q = 1'b0;
  reg       sync_d = 1'b0;                  // scoreboard `synchronized` before the delayed item
  reg       edge_seen = 1'b0, first_edge_d = 1'b0;  // delayed item is the first edge-emitted item
  wire      cov_now = spec_viol && iv_d && !cov_seen && !(!viol_q && idle_d);
  always @(posedge clk) begin
    if (!rst_n) begin
      since_err <= 8'd0; since_viol <= 8'd0; items_since <= 8'd0; n_items <= 8'd0;
      iv_d <= 1'b0; chk_d <= 1'b0; fper_d <= 1'b0; fdc_d <= 1'b0; cov_seen <= 1'b0; idx_d <= 8'd0;
      mon_on <= 1'b0; pwm_q <= 1'b0; cov_per <= 1'b0; cov_ign <= 1'b0; syn_d <= 1'b0; idle_d <= 1'b0; viol_q <= 1'b0; sync_d <= 1'b0; edge_seen <= 1'b0; first_edge_d <= 1'b0;
    end else begin
      if (chk_err && since_err != 8'hff) since_err <= since_err + 8'd1;
      if (spec_viol && since_viol != 8'hff) since_viol <= since_viol + 8'd1;
      if (spec_viol && iv_d && items_since != 8'hff) items_since <= items_since + 8'd1;
      if (item_valid && n_items != 8'hff) n_items <= n_items + 8'd1;
      iv_d <= item_valid; chk_d <= item_checked; idx_d <= n_items;
      syn_d <= item_synced;
      idle_d <= item_valid && !((pwm != invert) && (pwm_q == invert));
      viol_q <= spec_viol;
      sync_d <= sb_synchronized;
      first_edge_d <= item_valid && ((pwm != invert) && (pwm_q == invert)) && !edge_seen;
      if (item_valid && ((pwm != invert) && (pwm_q == invert))) edge_seen <= 1'b1;
      fper_d <= (item_period != exp_period);
      fdc_d  <= (exp_active == 32'd0) || (exp_inactive == 32'd0);
      if (cov_now) cov_seen <= 1'b1;
      if (cov_now && cov_idx >= 8'd2 && fper_d && !fdc_d) cov_per <= 1'b1;
      if (cov_now && !chk_d) cov_ign <= 1'b1;
      if (cntr_en_tl && start_cntr) mon_on <= 1'b1;
      pwm_q <= pwm;
    end
  end
  wire [7:0] cov_idx = idx_d;               // index of the covering item (valid when cov_now)

  // ------------------------------------------------------------------------------------------
  // Exclusions (experiment E05). Each define removes one confirmed escape class; the condition
  // and the argument that it removes no other class are recorded in docs/RESULTS_E05.md.
  // ------------------------------------------------------------------------------------------
  // The monitor does not sample the pin: earlgrey before the PWM_EN write (cfg.active,
  // pwm_monitor.sv:32-36); master before the first start_cntr with cfg.active (pwm_monitor.sv:137-143).
`ifdef CHECKER_EG
  wire unobserved = !en_tl;
`else
  wire unobserved = !(mon_on || (cntr_en_tl && start_cntr));
`endif
  always @(*) begin
`ifdef X_UNOBSERVED
    assume (!(unobserved && (pwm != invert)));
`endif
`ifdef X_STARTWIN       // earlgrey: covering item is one of the first two (ignore_start_pulse)
    assume (!(cov_now && cov_idx < 8'd2));
`endif
`ifdef X_PERIOD         // earlgrey: covering item past the start window has an unexpected period
    assume (!(cov_now && cov_idx >= 8'd2 && fper_d));
`endif
`ifdef X_DC0            // earlgrey: covering item past the start window meets a 0% / 100% expectation
    assume (!(cov_now && cov_idx >= 8'd2 && fdc_d));
`endif
`ifdef X_SETTLEWIN      // earlgrey: covering item passes both filters and is still not compared
    assume (!(cov_now && cov_idx >= 8'd2 && !fper_d && !fdc_d && !chk_d));
`endif
`ifdef X_IGNORED        // master: covering item is not compared (pwm_scoreboard.sv:375,394-402)
    assume (!(cov_now && !chk_d));
`endif
`ifdef X_COMPARED       // covering item is compared (and, the checker not having rejected, matched)
    assume (!(cov_now && chk_d));
`endif
`ifdef X_FULLCYCLE      // master: an item is emitted by the monitor's idle branch while the pin is active
    assume (!(item_valid && (pwm != invert) && (pwm_q != invert)));
`endif
`ifdef X_RESYNC         // master, blink modes: covering item compared while the scoreboard is not yet synchronised
    assume (!(cov_now && chk_d && blink_en && !sync_d));
`endif
`ifdef X_FIRSTACT       // master: the position of the first pulse relative to PWM_EN is not checked.
    // (a) the covering item is the first item the monitor emits at a rising edge: the interval
    //     before the first activation is swallowed (pwm_monitor.sv:165-168);
    // (b) the pin is active while the channel is disabled at the pin (en_p(t) = en(t-1) = 0,
    //     REQ-12a): the scoreboard switches its expectation at the TL write (pwm_scoreboard.sv:158-175).
    assume (!(cov_now && chk_d && first_edge_d));
    assume (!(!en_q && (pwm != invert)));
`endif
`ifdef X_BLINK_SMALL    // master: blink counts below SettleTime
    assume (!(blink_en && (blink_x < `P_BLINK_MIN || blink_y < `P_BLINK_MIN)));
`endif
`ifdef X_NOSTART        // master: start_cntr is never reported while the monitor is configured
    assume (!(cntr_en && run_len >= 8'd1 && !mon_on && !(cntr_en_tl && start_cntr)));
`endif
`ifdef HTBT_ONLY
    assume (blink_en && htbt_en);
`endif
`ifdef HTBT_UP          // heartbeat with B > A only (the case the documentation describes in full)
    assume (dc_b > dc_a);
`endif
`ifdef P_MAX_BLINKX     // configuration staging: small blink counts
    assume (blink_x <= `P_MAX_BLINKX);
`endif
`ifdef P_MAX_BLINKY
    assume (blink_y <= `P_MAX_BLINKY);
`endif
`ifdef BLINK_ONLY
    assume (blink_en && !htbt_en);
`endif
  end

  // X_PHASE: the trace satisfies the specification for a different PHASE_DELAY value. One oracle
  // per value of the (DC_RESN+1) most significant bits (requires MAX_DC_RESN <= 1: four values).
`ifdef X_PHASE
  wire [3:0] alt_viol;
  genvar gi;
  generate for (gi = 0; gi < 4; gi = gi + 1) begin : g_alt
    wire [15:0] pd_alt = (16'd0 + gi) << (4'd15 - dc_resn);
`ifdef ORACLE_EG
    pwm_spec_oracle #(.LAT_MIN(1), .LAT_MAX(1), .EN_LAT(0)) u_alt (
`else
    pwm_spec_oracle u_alt (
`endif
      .clk, .rst_n, .clk_div, .dc_resn, .en, .invert, .phase_delay(pd_alt), .blink_en, .htbt_en,
      .dc_a, .dc_b, .blink_x, .blink_y, .cntr_en, .start_cntr, .pwm,
      .spec_viol(alt_viol[gi]), .req_viol(), .silent_viol(), .silent_id(), .exp_pwm(), .exp_valid()
    );
  end endgenerate
  wire x_phase_ok = &alt_viol;
`else
  wire x_phase_ok = 1'b1;
`endif
  // Soundness controls: restrict the query to ONE class. REQ_PERIOD: the covering item lies past
  // the earlgrey start window, has an unexpected period, and the 0% / 100% filter does not apply
  // to it (so that the period filter S:249 is the only reason it is not compared; the settle
  // window cannot be open in plain mode with X != 0). REQ_IGNORED: the covering item is not
  // compared. With a checker copy from which the corresponding filter is removed the restricted
  // query must be unreachable.
`ifdef REQ_PERIOD
  wire req_ok = cov_per;
`elsif REQ_IGNORED
  wire req_ok = cov_ign;
`else
  wire req_ok = 1'b1;
`endif

  always @(posedge clk) begin
    if (rst_n) begin
`ifndef NO_UNSOUND
      c_unsound:    cover (spec_viol && !chk_err && since_viol >= `P_SETTLE && items_since >= `P_MIN_ITEMS
                           && x_phase_ok && req_ok);
`endif
`ifndef NO_INCOMPLETE
      c_incomplete: cover (chk_err && !spec_viol && !silent_viol && since_err >= `P_ERR_SETTLE);
`endif
    end
  end
endmodule
`default_nettype wire
