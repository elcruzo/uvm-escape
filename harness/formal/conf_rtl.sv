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
// Defines: CHECKER_EG | CHECKER_MASTER; mode PLAIN_ONLY | BLINK_ONLY | HTBT_ONLY (+ HTBT_COARSE); NO_ORACLE (the
// oracle is not instantiated and c_reject_clean is dropped: every c_reject witness is classified
// by harness/formal/validate_rtl_witness.py, which runs the oracle on the witness trace);
// exclusions X_* (classes already found, experiment E04, docs/RESULTS_E04.md).
// Parameters (run_conf.sh PARAMS="NAME=value", define P_NAME): MIN/MAX_CLK_DIV, MIN/MAX_DC_RESN,
// MIN/MAX_SKEW, MIN/MAX_CNTR_AT, MAX_IDLE, MIN/MAX_BLINK_X, MIN/MAX_BLINK_Y, ERR_SETTLE, VAC_N, END, LATE_SLACK.
// VAC_ONLY keeps the single cover c_few.
// Vacuity covers c_vac_* (E04 control): the checker compares items after its PWM_EN write in the
// explored space; an unreached c_vac_* cover makes an unreached c_reject meaningless.
`default_nettype none
`ifndef P_MAX_CLK_DIV
 `define P_MAX_CLK_DIV 0
`endif
`ifndef P_MIN_CLK_DIV
 `define P_MIN_CLK_DIV 0
`endif
`ifndef P_MIN_DC_RESN
 `define P_MIN_DC_RESN 0
`endif
`ifndef P_MIN_CNTR_AT
 `define P_MIN_CNTR_AT 6
`endif
`ifndef P_MAX_CNTR_AT
 `define P_MAX_CNTR_AT 12
`endif
`ifndef P_MIN_BLINK_X
 `define P_MIN_BLINK_X 0
`endif
`ifndef P_MAX_BLINK_X
 `define P_MAX_BLINK_X 65535
`endif
`ifndef P_MIN_BLINK_Y
 `define P_MIN_BLINK_Y 0
`endif
`ifndef P_MAX_BLINK_Y
 `define P_MAX_BLINK_Y 65535
`endif
`ifndef P_VAC_N
 `define P_VAC_N 3
`endif
`ifndef P_LATE_SLACK
 `define P_LATE_SLACK 0
`endif
`ifndef P_END
 `define P_END 255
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
    assume (clk_div <= `P_MAX_CLK_DIV && clk_div >= `P_MIN_CLK_DIV);
    assume (dc_resn <= `P_MAX_DC_RESN && dc_resn >= `P_MIN_DC_RESN);
    assume (!htbt_en || blink_en);
    assume (cntr_at >= `P_MIN_CNTR_AT && cntr_at <= `P_MAX_CNTR_AT);
    assume (blink_x >= `P_MIN_BLINK_X && blink_x <= `P_MAX_BLINK_X);
    assume (blink_y >= `P_MIN_BLINK_Y && blink_y <= `P_MAX_BLINK_Y);
    assume (en_wr_at > cntr_at);                          // regression order: PWM_EN after CNTR_EN
    assume (skew_c <= `P_MAX_SKEW && skew_e <= `P_MAX_SKEW);
    assume (skew_c >= `P_MIN_SKEW && skew_e >= `P_MIN_SKEW);   // real register CDC: 3 to 4 (replay AUDIT_01)
    assume (en_wr_at - skew_e > cntr_at - skew_c);        // the scoreboard sees CFG before PWM_EN
    assume (en_wr_at - cntr_at <= `P_MAX_IDLE);
`ifdef PLAIN_ONLY
    assume (!blink_en);
`endif
`ifdef BLINK_ONLY
    assume (blink_en && !htbt_en);
`endif
`ifdef HTBT_ONLY
    assume (blink_en && htbt_en);
`endif
`ifdef HTBT_COARSE
    // Reduced heartbeat space (E04 stage iii): duty cycles on the grid of 0x4000 and a step
    // Y + 1 of 0x4000 or 0x8000, so that the ramp crosses observable levels within the bound.
    assume (dc_a[13:0] == 14'd0 && dc_b[13:0] == 14'd0 && (blink_y == 16'h3fff || blink_y == 16'h7fff));
`endif
`ifdef X_BLINKX0
    assume (blink_x != 16'd0);
`endif
`ifdef X_RESETDC
    // Class C4 (FIDELITY M11 / D1).  pwm_base_vseq::set_duty_cycle uses csr_update, which issues no
    // write when the value equals the mirrored reset value 0x7fff_7fff (csr_utils_pkg.sv:137).
    // The scoreboard's duty_cycle then keeps its declaration value 0 (pwm_scoreboard.sv:50): the
    // only assignment of 0x7fff is in the reset branch :410-431 (:422-423), which does not execute
    // in a single-reset run (FIDELITY 3.1).  The design runs at 0x7fff, the scoreboard expects
    // duty 0.  Confirmed on the real classes in the replay's default mode (bench start-up and
    // csr_update rule, replay revision of 2026-11-23 21:57); accepted with --force-writes or
    // --legacy-reset.  The complementary run with CSR_SKIP0 covers the point under the
    // "write seen" semantics.
    assume (!(dc_a == 16'h7fff && dc_b == 16'h7fff));
`endif
`ifdef X_HTBT_EQ
    // Class S1 (FIDELITY M5; oracle silent default S-03).  Heartbeat with DUTY_CYCLE.A == B: the
    // scoreboard takes dc_mod = LargeB when A == B (pwm_scoreboard.sv:440, 535) and predicts the
    // ramp A, A+(Y+1), ... (:446-448); pwm_chan holds A (pattern_repeat, pwm_chan.sv:137, 170-171).
    assume (!(blink_en && htbt_en && dc_a == dc_b));
`endif
`ifdef X_SYNC_EXPIRED
    // Class C2 (blink and heartbeat): the scoreboard's lead reaches the settle window.
    // The scoreboard starts its blink sequence at its PWM_EN write (pwm_scoreboard.sv:165-167) and
    // counts one expected pulse cycle per monitor item, compared or ignored (:568-574); the design
    // starts at the core-domain write (pwm_chan.sv:92-102).  `sb_lead` (below) is the number of
    // items the scoreboard counts before the design's first blink pulse cycle.  When the
    // expectation changes blink phase it re-arms ignore_state_change = SettleTime = 4 (:571); the
    // item that triggers the change and the next three are ignored (:375, :400).
    //   (a) lead = 3: the design's first item of the new phase arrives with the counter at 0;
    //       synchronize_blink_state selects "advance" instead of "rewind" from
    //       ignore_state_change > 0 alone (:310, :322-324) and moves an expectation that is
    //       already ahead one phase further; uvm_fatal at :384 on the same item.
    //   (b) lead >= 4: the counter expires while the design is still in the old phase; that item
    //       equals prev_item (or prev_item is null), no synchronisation runs (:358), and it is
    //       compared against the new-phase expectation; uvm_fatal at :384.
    // Conservative exclusion (it also removes accepted traces): lead, plus one when the masked
    // phase delay is non-zero (the design then defers its duty update, pwm_chan.sv:58-63), is
    // below 3.
    assume (!blink_en || ({1'b0, sb_lead} + {4'd0, phase_nz} < 5'd3));
`endif
`ifdef X_SYNC_SHORT
    // Class C3 (blink and heartbeat).  Same lead as C2.  "Rewind" reloads the counter of the phase
    // the expectation is in (pwm_scoreboard.sv:314-321).  When a phase lasts S+1 <= lead pulse
    // cycles (S = X in heartbeat mode, min(X, Y) in blink mode) the expectation has already
    // passed through it, and the rewind lands in a phase the design has not entered.
    // Conservative exclusion: lead (plus one for a non-zero masked phase delay) is below S+1; blink
    // mode with X = 0 is removed entirely (its first phase is the partial pulse cycle alone).
    assume (!blink_en || (!(blink_x == 16'd0 && !htbt_en) && (short_s >= 16'd2 || {1'b0, sb_lead} + {4'd0, phase_nz} < short_s[4:0] + 5'd1)));
`endif
`ifdef ONLY_RESETDC
    assume (dc_a == 16'h7fff && dc_b == 16'h7fff);
`endif
`ifdef X_LATE_EN
    // Class C1 (E02/E03, FIDELITY M10).  While the channel is disabled the monitor emits one idle
    // item per pulse cycle (pwm_monitor.sv:135-136, 179-196), the first at the edge ending cycle
    // cntr_at + 2 + P.  The scoreboard ignores SettleTime = 4 of them (pwm_scoreboard.sv:29, 375,
    // 400), compares the fifth, and sets synchronized (:391-393).  The PWM_EN write re-arms
    // ignore_state_change (:171) but does not clear synchronized (only CFG does, :192), so the
    // settle window is void (:375).  Trigger: the scoreboard processes its PWM_EN write after the
    // fifth idle item, i.e. en_wr_at - skew_e >= cntr_at + 5P + 3.  The exclusion keeps exactly the
    // complement.  (The lead's first form of this exclusion, en_wr_at + 2 - cntr_at <= 4P, also
    // removed the legal gaps 4P-1 .. 5P+2+skew_e; it is replaced by the exact condition.)
    // P_LATE_SLACK (default 0) relaxes the bound by that many cycles: the tightness control of E04
    // runs with LATE_SLACK=1 and must reach c_reject.
    assume ({8'd0, en_wr_at} - {13'd0, skew_e} < {8'd0, cntr_at} + 16'd3 + `P_LATE_SLACK + ((16'd5 * ({8'd0, clk_div[7:0]} + 16'd1)) << (dc_resn + 4'd1)));
`endif
  end

  // Scoreboard lead in monitor items (classes C2, C3).  Before the channel is enabled the monitor
  // emits the idle item of pulse cycle j at cycle cntr_at + 2 + (j+1)P (pwm_monitor.sv:179-196); the
  // design counts the pulse cycles whose end, at cycle cntr_at + (j+1)P, is later than en_wr_at
  // (pwm_chan.sv:92-102).  The lead is the number of multiples m of P, m >= P, with
  // gap - skew_e - 2 <= m <= gap, gap = en_wr_at - cntr_at.  Sixteen multiples suffice under
  // X_LATE_EN (gap <= 5P + 2 + skew_e).
  wire [15:0] pper = ({8'd0, clk_div[7:0]} + 16'd1) << (dc_resn + 4'd1);
  wire [15:0] gap  = {8'd0, en_wr_at} - {8'd0, cntr_at};
  reg  [3:0]  sb_lead;
  integer     li;
  always @(*) begin
    sb_lead = 4'd0;
    for (li = 1; li <= 16; li = li + 1)
      if (li * pper <= gap && li * pper + {13'd0, skew_e} + 16'd2 >= gap && sb_lead != 4'hf) sb_lead = sb_lead + 4'd1;
  end
  wire        phase_nz = |(phase_delay & ~(16'h7fff >> dc_resn));
  wire [15:0] short_s  = htbt_en ? blink_x : ((blink_x < blink_y) ? blink_x : blink_y);

  wire cntr_en    = rst_n && (cyc >= cntr_at);
  wire cntr_en_tl = rst_n && (cyc >= cntr_at - {5'd0, skew_c});
  wire en_tl      = rst_n && (cyc >= en_wr_at - {5'd0, skew_e});

  wire start_cntr, pwm, en_q, cfg_done;
  pwm_rtl_wrap u_dut (
    .clk, .rst_n, .clk_div, .dc_resn, .en(1'b1), .invert, .phase_delay, .blink_en, .htbt_en,
    .dc_a, .dc_b, .blink_x, .blink_y, .cntr_en, .en_wr_at({8'd0, en_wr_at}),
    .en_q, .start_cntr, .pwm, .cfg_done
  );

`ifndef NO_ORACLE
  wire        spec_viol, silent_viol;
  wire [25:0] req_viol;
  wire [6:0]  silent_id;
  pwm_spec_oracle u_spec (
    .clk, .rst_n, .clk_div, .dc_resn, .en(en_q), .invert, .phase_delay, .blink_en, .htbt_en,
    .dc_a, .dc_b, .blink_x, .blink_y, .cntr_en, .start_cntr, .pwm,
    .spec_viol, .req_viol, .silent_viol, .silent_id, .exp_pwm(), .exp_valid()
  );
`endif

  wire chk_err, item_valid, cfg_oob, item_checked, item_match, sb_synchronized;
  wire [31:0] n_compared, item_active, item_phase;
`ifdef CHECKER_EG
  pwm_checker_eg #(.DEBUG_DC(0)) u_chk (
`else
  // CSR_SKIP0: the scoreboard sees the DUTY_CYCLE write even when it equals the reset value (the
  // semantics of harness/replay); default 1 = the csr_update skip of the regression (FIDELITY 3.1).
 `ifdef CSR_SKIP0
  pwm_checker_master #(.DEBUG_DC(0), .CSR_UPDATE_SKIP(1'b0)) u_chk (
 `else
  pwm_checker_master #(.DEBUG_DC(0)) u_chk (
 `endif
`endif
    .clk, .rst_n, .clk_div, .dc_resn, .en(en_q), .invert, .phase_delay, .blink_en, .htbt_en,
    .dc_a, .dc_b, .blink_x, .blink_y, .cntr_en, .en_tl, .cntr_en_tl, .start_cntr, .pwm,
    .chk_err, .item_valid, .cfg_oob,
    .n_compared, .item_checked, .item_match, .item_active, .item_phase, .sb_synchronized
  );

  reg [7:0] since_err = 8'd0;
  // Vacuity bookkeeping: items the scoreboard compared (pwm_scoreboard.sv:375 branch taken) and
  // matched after it processed the PWM_EN write, and how many of them carried a pulse.
  reg [7:0] cmp_en = 8'd0, cmp_pulse = 8'd0, cmp_phase = 8'd0;
  wire      cmp_now = item_valid && item_checked && item_match && en_tl && !chk_err;
  always @(posedge clk) begin
    if (!rst_n) begin
      since_err <= 8'd0; cmp_en <= 8'd0; cmp_pulse <= 8'd0; cmp_phase <= 8'd0;
    end else begin
      if (chk_err && since_err != 8'hff) since_err <= since_err + 8'd1;
      if (cmp_now && cmp_en != 8'hff) cmp_en <= cmp_en + 8'd1;
      if (cmp_now && item_active != 32'd0 && cmp_pulse != 8'hff) cmp_pulse <= cmp_pulse + 8'd1;
      if (cmp_now && item_active != 32'd0 && item_phase != 32'd0 && item_phase != 32'hffff_ffff && cmp_phase != 8'hff)
        cmp_phase <= cmp_phase + 8'd1;
    end
  end
  always @(posedge clk) begin
    if (rst_n) begin
`ifndef VAC_ONLY
      c_reject:       cover (chk_err);
`endif
`ifndef NO_ORACLE
      c_reject_clean: cover (chk_err && !spec_viol && !silent_viol && since_err >= `P_ERR_SETTLE);
`endif
`ifdef VAC_ONLY
      c_few:          cover (!chk_err && t == `P_END && cmp_en < `P_VAC_N);
`endif
`ifdef VACUITY
      c_vac_any:      cover (!chk_err && cmp_en    >= 8'd1);                  // at least one compared item
      c_vac_n:        cover (!chk_err && cmp_en    >= `P_VAC_N);              // N compared and matched items
      c_vac_pulse:    cover (!chk_err && cmp_pulse >= `P_VAC_N);              // N of them with a pulse
      c_vac_invert:   cover (!chk_err && cmp_pulse >= `P_VAC_N && invert);    // inverted polarity exercised
      c_vac_phase:    cover (!chk_err && cmp_phase >= `P_VAC_N);              // non-zero phase delay exercised
      // Universal form: REACHED means that some trace of the space arrives at step P_END with fewer
      // than N compared items, i.e. the search says nothing about that trace; UNREACHED means
      // every trace of the space had N items compared and matched.  A cover in a clocked block
      // reports the condition of the previous step, so the last evaluated step of a run of depth D
      // is D - 2 and the runner sets P_END = D - 2.  (The first E04 runs used D - 1; their c_few
      // is unreachable by construction and is not a result.  VAC_ONLY runs evaluate it alone.)
      c_few:          cover (!chk_err && t == `P_END && cmp_en < `P_VAC_N);
`endif
    end
  end
endmodule
`default_nettype wire
