// pwm_spec_oracle: independent, documentation-derived specification oracle for ONE OpenTitan PWM
// channel (harness/INTERFACE.md, v1 scenario: static config, cntr_en rises once).
//
// Derived only from doc/theory_of_operation.md, doc/programmers_guide.md, README.md and
// data/pwm.hjson. Requirement numbering: spec/requirements.md (req_viol[i] <=> REQ-(i+1)).
// Every non-forced choice is listed in spec/ambiguities.md and, where cheap, is a parameter.
//
// Timing model (cycle t; E = first cycle with cntr_en == 1):
//   k = t - E - LAT                (LAT = 1 counter-start clock + 1 pwm_out register, REQ-04/05)
//   k <  0 : idle, pin == INVERT   (REQ-14)
//   k >= 0 : beat = k / (CLK_DIV+1); P = beat mod 2^(DC_RESN+1); n = beat / 2^(DC_RESN+1)
//            pin == INVERT ^ (EN & (((P - MSB(PD)) mod 2^(DC_RESN+1)) < MSB(duty(n))))
// A latency RANGE [LAT_MIN, LAT_MAX] is supported: the pin must match the model for at least one
// latency L in the range, the same L for the whole trace (candidate elimination).
//
// en is treated as a per-cycle input (PWM_EN.EN_0.q): en_p(t) = en(t-EN_LAT) gates the comparator;
// an en change while running opens a don't-care window until the next rise beat (EN_CHANGE_DC), and
// the blink/heartbeat sequence restarts at the first pulse cycle that begins enabled (A-21).
// Sampling (INTERFACE.md): inputs hold trace line t during cycle t; violations are registered at
// the rising edge ending cycle t, so spec_viol/req_viol become visible in cycle t+1.
// The DUT-reported start_cntr is NOT used to time the model (only optionally checked, REQ-25).
`default_nettype none

module pwm_spec_oracle #(
  parameter int LAT_MIN           = 2,  // A-03 min total latency cntr_en -> pin shows beat 0
  parameter int LAT_MAX           = 2,  // A-03 max total latency (LAT_MAX >= LAT_MIN, <= 250)
  parameter int FALL_MODE         = 0,  // A-06 0: fall at MSB(PD)+MSB(dc); 1: fall at MSB(PD+dc)
  parameter int WRAP_MODE         = 0,  // A-07 0: level semantics; 1: don't-care on disagreement
  parameter int HB_EQ_MODE        = 0,  // A-09 heartbeat A==B: 0 literal, 1 constant A, 2 don't care
  parameter int BLINK_START_DELAY = 0,  // A-08 extra pulse cycles at A before blink seq (0..255)
  parameter bit CHECK_IDLE        = 1,  // A-10 check pin==0 pre-start when INVERT==0
  parameter bit CHECK_IDLE_INV    = 1,  // A-10 check pin==1 in [E+1, E+LAT) when INVERT==1
  parameter bit CHECK_START_CNTR  = 0,  // A-12 REQ-25: start_cntr must imply cntr_en
  parameter int EN_LAT            = 1,  // A-19 cycles from PWM_EN.EN_0.q (en) to the pin (0..8)
  parameter bit EN_CHANGE_DC      = 1   // A-20 EN change while running: don't care until next rise
) (
  input  logic        clk,
  input  logic        rst_n,
  input  logic [15:0] clk_div,
  input  logic [3:0]  dc_resn,
  input  logic        en,           // per-cycle PWM_EN.EN_0.q (static in v1, may toggle in v2)
  input  logic        invert,
  input  logic [15:0] phase_delay,
  input  logic        blink_en,
  input  logic        htbt_en,
  input  logic [15:0] dc_a,
  input  logic [15:0] dc_b,
  input  logic [15:0] blink_x,
  input  logic [15:0] blink_y,
  input  logic        cntr_en,
  input  logic        start_cntr,
  input  logic        pwm,
  output logic        spec_viol,
  output logic [24:0] req_viol,
  output logic        exp_pwm,
  output logic        exp_valid
);

  localparam int NR = 25;
  localparam int D  = LAT_MAX - LAT_MIN;
  localparam logic [7:0] LMIN8 = 8'(LAT_MIN);
  localparam logic [7:0] BSD8  = 8'(BLINK_START_DELAY);

  // requirement bit indices (REQ-xx -> bit xx-1)
  localparam int R01 = 0,  R03 = 2,  R04 = 3,  R05 = 4,  R06 = 5,  R07 = 6,  R08 = 7,
                 R09 = 8,  R10 = 9,  R11 = 10, R12 = 11, R13 = 12, R14 = 13, R15 = 14,
                 R16 = 15, R17 = 16, R18 = 17, R19 = 18, R20 = 19, R21 = 20, R22 = 21,
                 R23 = 22, R25 = 24;

  // ---------------------------------------------------------------------------------------------
  // Start tracking (from synchronised cntr_en only)
  // ---------------------------------------------------------------------------------------------
  logic [7:0] cnt_q;  // number of earlier cycles with cntr_en == 1 (saturating)
  logic       run;    // model's k >= 0 for latency LAT_MIN
  assign run = cntr_en && (cnt_q >= LMIN8);

  // ---------------------------------------------------------------------------------------------
  // Derived configuration
  // ---------------------------------------------------------------------------------------------
  logic [3:0]  sh;     // 15 - DC_RESN
  logic [15:0] mask;   // 2^(DC_RESN+1) - 1  (beats per pulse cycle - 1)
  logic [15:0] r;      // MSB(PHASE_DELAY; DC_RESN+1)
  assign sh   = 4'd15 - dc_resn;
  assign mask = 16'hFFFF >> sh;
  assign r    = phase_delay >> sh;

  // ---------------------------------------------------------------------------------------------
  // Model state (held at its initial value while !run)
  // ---------------------------------------------------------------------------------------------
  logic [15:0]        div_q;     // clock index within the current beat (REQ-01)
  logic [15:0]        p_q;       // beat index within the pulse cycle == MSB(phase_ctr) (REQ-02/03)
  logic               n0_q;      // currently in pulse cycle 0
  logic [7:0]         bdel_q;    // remaining BLINK_START_DELAY pulse cycles
  logic [15:0]        dw_q;      // pulses already completed in the current dwell
  logic               bph_q;     // standard blink: 0 = A phase, 1 = B phase
  logic signed [19:0] v_q;       // heartbeat unsaturated duty (lattice A +/- k*s)
  logic               tow_q;     // heartbeat direction: 0 = away from A, 1 = toward A
  logic               hbfirst_q; // still in the very first heartbeat dwell
  logic [15:0]        wprev_q;   // comparator width of the previous pulse cycle (WRAP_MODE 1)
  logic               seq_on_q;  // blink/heartbeat sequence running (channel enabled at a cycle start)
  logic               en_lost_q; // en_p was 0 at some clock of the current pulse cycle
  logic               win_q;     // inside the EN-change don't-care window (A-20)
  logic               enp_prev_q;

  // en as seen by the comparator/pin pipeline (A-19): en_p(t) = en(t - EN_LAT)
  logic [8:0] en_sr_q;
  logic       en_p;
  assign en_p = (EN_LAT == 0) ? en : en_sr_q[EN_LAT-1];

  logic beat_end, cyc_end;
  assign beat_end = (div_q == clk_div);
  assign cyc_end  = beat_end && (p_q == mask);

  logic first_clk, cyc_start, en_lost_cur, seq_on_cur, adv_ok, rise_start, en_change, dc_win;
  assign first_clk   = (div_q == 16'd0);
  assign cyc_start   = first_clk && (p_q == 16'd0);
  assign en_lost_cur = (cyc_start ? 1'b0 : en_lost_q) || !en_p;
  assign seq_on_cur  = seq_on_q || (cyc_start && en_p);
  assign adv_ok      = seq_on_cur && !en_lost_cur;       // whole pulse cycle enabled
  assign en_change   = (en_p != enp_prev_q);
  assign rise_start  = first_clk && (p_q == r);
  assign dc_win      = EN_CHANGE_DC && run && (win_q || en_change) && !rise_start;

  // heartbeat arithmetic
  logic               up;
  logic signed [19:0] a20, b20, s20, away_step, tow_step;
  logic               reached, hb_eq;
  assign up        = (dc_b >= dc_a);
  assign a20       = $signed({4'b0000, dc_a});
  assign b20       = $signed({4'b0000, dc_b});
  assign s20       = $signed({3'b000, ({1'b0, blink_y} + 17'd1)});
  assign away_step = up ? s20 : -s20;
  assign tow_step  = up ? -s20 : s20;
  assign reached   = up ? (v_q >= b20) : (v_q <= b20);
  assign hb_eq     = (dc_a == dc_b);

  logic [15:0] v_sat, v_lo;
  logic        v_neg, v_big, v_is_sat, v_over;
  assign v_lo     = v_q[15:0];
  assign v_neg    = (v_q < 20'sd0);
  assign v_big    = (v_q > 20'sd65535);
  assign v_sat    = v_neg ? 16'h0000 : (v_big ? 16'hFFFF : v_lo);
  assign v_is_sat = v_neg || v_big;
  assign v_over   = up ? (v_q > b20) : (v_q < b20);

  // duty-cycle source (REQ-15..REQ-23)
  logic        hb, hb_dc;
  logic [15:0] duty;
  assign hb    = blink_en && htbt_en;
  assign hb_dc = hb && hb_eq && (HB_EQ_MODE == 2);
  always_comb begin
    if (!blink_en)                          duty = dc_a;
    else if (!htbt_en)                      duty = bph_q ? dc_b : dc_a;
    else if (hb_eq && (HB_EQ_MODE == 1))    duty = dc_a;
    else                                    duty = v_sat;
  end

  // comparator (REQ-06..REQ-11)
  function automatic logic [15:0] width_of(input logic [15:0] dty, input logic [15:0] pd,
                                           input logic [3:0] s, input logic [15:0] rr,
                                           input logic [15:0] m);
    logic [15:0] f;
    if (FALL_MODE == 0) begin
      width_of = dty >> s;
    end else begin
      f = (pd + dty) >> s;              // 16-bit wrap of PD+duty, then MSBs
      width_of = (f - rr) & m;
    end
  endfunction

  logic [15:0] w_cur, w_a, w_prev_eff, rel, fall_p;
  logic        d_lvl, d_a, tail, d_sr_tail, wrap_dc, d_full;
  logic [16:0] lhs17, rhs17;
  always_comb begin
    w_cur      = width_of(duty, phase_delay, sh, r, mask);
    w_a        = width_of(dc_a, phase_delay, sh, r, mask);
    w_prev_eff = n0_q ? w_cur : wprev_q;
    rel        = (p_q - r) & mask;
    d_lvl      = (rel < w_cur);
    d_a        = (rel < w_a);
    fall_p     = (r + w_cur) & mask;
    tail       = (p_q < r);
    lhs17      = {1'b0, p_q} + {1'b0, mask} + 17'd1;     // P + N
    rhs17      = {1'b0, r} + {1'b0, w_prev_eff};         // rise + width(prev)
    d_sr_tail  = (lhs17 < rhs17);
    wrap_dc    = (WRAP_MODE == 1) && tail && (d_sr_tail != d_lvl);
    d_full     = (((p_q << sh) - phase_delay) < duty);   // untruncated comparison (diagnostic)
  end

  // ---------------------------------------------------------------------------------------------
  // Per-cycle expectation for latency LAT_MIN: valid e0, value v0, requirement attribution r0
  // ---------------------------------------------------------------------------------------------
  logic          e0, v0;
  logic [NR-1:0] r0;
  always_comb begin
    r0 = '0;
    if (invert) r0[R13] = 1'b1;
    if (!run) begin
      v0 = invert;
      e0 = invert ? (CHECK_IDLE_INV && cntr_en && (cnt_q >= 8'd1)) : CHECK_IDLE;
      r0[R14] = 1'b1;
    end else if (dc_win) begin
      v0 = invert;
      e0 = 1'b0;
      r0[R12] = 1'b1;
    end else if (!en_p) begin
      v0 = invert;
      e0 = 1'b1;
      r0[R12] = 1'b1;
    end else begin
      v0 = d_lvl ^ invert;
      e0 = !(hb_dc || wrap_dc);
      if (n0_q && (p_q == 16'd0)) begin r0[R04] = 1'b1; r0[R05] = 1'b1; end
      if (!n0_q && (p_q == 16'd0)) r0[R03] = 1'b1;
      if ((clk_div != 16'd0) && (div_q != 16'd0)) r0[R01] = 1'b1;
      if (!blink_en && htbt_en) r0[R15] = 1'b1;
      if (d_full != d_lvl) r0[R09] = 1'b1;
      if (d_lvl != d_a) begin
        // the blink/heartbeat duty source determines the expected value
        if (!htbt_en) r0[R16] = 1'b1;
        else begin
          if (!up) r0[R21] = 1'b1;
          if (v_is_sat)                    r0[R23] = 1'b1;
          else if (v_over)                 r0[R22] = 1'b1;
          else if (v_q == a20)             r0[hbfirst_q ? R17 : R20] = 1'b1;
          else if (!tow_q)                 r0[R18] = 1'b1;
          else                             r0[R19] = 1'b1;
        end
      end else if (w_cur == 16'd0) r0[R10] = 1'b1;
      else if (d_lvl && (p_q == r))       r0[R06] = 1'b1;
      else if (!d_lvl && (p_q == fall_p)) r0[R07] = 1'b1;
      else if (d_lvl && tail)             r0[R11] = 1'b1;
      else                                r0[R08] = 1'b1;
    end
  end

  // ---------------------------------------------------------------------------------------------
  // Latency delay line + candidate elimination
  // ---------------------------------------------------------------------------------------------
  logic [D:0]          eh_q, vh_q;     // eh_q[j] = e0 from j+1 cycles ago
  logic [(D+1)*NR-1:0] rh_q;
  logic [D+1:0]        ecat, vcat;
  logic [(D+2)*NR-1:0] rcat;
  assign ecat = {eh_q, e0};
  assign vcat = {vh_q, v0};
  assign rcat = {rh_q, r0};

  logic [D:0]    alive_q, surv;
  logic [NR-1:0] rsn;
  logic          viol_now, have_ref, ref_v, all_valid;
  always_comb begin
    surv = '0;
    rsn  = '0;
    have_ref  = 1'b0;
    ref_v     = 1'b0;
    all_valid = 1'b1;
    for (int j = 0; j <= D; j++) begin
      if (alive_q[j]) begin
        if (ecat[j] && (pwm != vcat[j])) rsn = rsn | rcat[j*NR +: NR];
        else                              surv[j] = 1'b1;
        if (!ecat[j]) all_valid = 1'b0;
        else if (!have_ref) begin have_ref = 1'b1; ref_v = vcat[j]; end
        else if (vcat[j] != ref_v) all_valid = 1'b0;
      end
    end
    viol_now  = rst_n && (surv == '0);
    exp_valid = rst_n && all_valid && have_ref;
    exp_pwm   = exp_valid && ref_v;
  end

  // ---------------------------------------------------------------------------------------------
  // Sequential logic (synchronous reset)
  // ---------------------------------------------------------------------------------------------
  always_ff @(posedge clk) begin
    if (!rst_n) begin
      cnt_q     <= 8'd0;
      alive_q   <= '1;
      eh_q      <= '0;
      vh_q      <= '0;
      rh_q      <= '0;
      spec_viol <= 1'b0;
      req_viol  <= '0;
      en_sr_q    <= {9{en}};
      enp_prev_q <= en;
    end else begin
      en_sr_q    <= {en_sr_q[7:0], en};
      enp_prev_q <= en_p;
      if (cntr_en) begin
        if (cnt_q != 8'hFF) cnt_q <= cnt_q + 8'd1;
      end else begin
        cnt_q <= 8'd0;
      end
      eh_q <= ecat[D:0];                 // shift: {eh_q[D-1:0], e0}
      vh_q <= vcat[D:0];
      rh_q <= rcat[(D+1)*NR-1:0];
      if (viol_now) begin
        spec_viol <= 1'b1;
        req_viol  <= req_viol | rsn;
      end else begin
        alive_q <= surv;
      end
      if (CHECK_START_CNTR && start_cntr && !cntr_en) begin
        spec_viol     <= 1'b1;
        req_viol[R25] <= 1'b1;
      end
    end
  end

  // model state
  always_ff @(posedge clk) begin
    if (!rst_n || !run) begin
      div_q     <= 16'd0;
      p_q       <= 16'd0;
      n0_q      <= 1'b1;
      bdel_q    <= BSD8;
      dw_q      <= 16'd0;
      bph_q     <= 1'b0;
      v_q       <= a20;
      tow_q     <= 1'b0;
      hbfirst_q <= 1'b1;
      wprev_q   <= 16'd0;
      seq_on_q  <= 1'b0;
      en_lost_q <= 1'b0;
      win_q     <= 1'b0;
    end else begin
      win_q     <= dc_win;
      seq_on_q  <= seq_on_cur;
      en_lost_q <= en_lost_cur;
      if (!beat_end) begin
        div_q <= div_q + 16'd1;
      end else begin
        div_q <= 16'd0;
        p_q   <= (p_q + 16'd1) & mask;
        if (cyc_end) begin
          n0_q    <= 1'b0;
          wprev_q <= w_cur;
          if (!adv_ok) begin
            // channel not enabled for the whole pulse cycle: restart the sequence (A-21)
            seq_on_q  <= 1'b0;
            bdel_q    <= BSD8;
            dw_q      <= 16'd0;
            bph_q     <= 1'b0;
            v_q       <= a20;
            tow_q     <= 1'b0;
            hbfirst_q <= 1'b1;
          end else if (bdel_q != 8'd0) begin
            bdel_q <= bdel_q - 8'd1;
          end else if (blink_en && !htbt_en) begin
            if (dw_q == (bph_q ? blink_y : blink_x)) begin
              dw_q  <= 16'd0;
              bph_q <= !bph_q;
            end else begin
              dw_q <= dw_q + 16'd1;
            end
          end else if (blink_en && htbt_en) begin
            if (dw_q == blink_x) begin
              dw_q      <= 16'd0;
              hbfirst_q <= 1'b0;
              if (!tow_q) begin
                if ((v_q != a20) && reached) begin
                  tow_q <= 1'b1;
                  v_q   <= v_q + tow_step;
                end else begin
                  v_q   <= v_q + away_step;
                end
              end else begin
                if (v_q == a20) begin
                  tow_q <= 1'b0;
                  v_q   <= v_q + away_step;
                end else begin
                  v_q   <= v_q + tow_step;
                end
              end
            end else begin
              dw_q <= dw_q + 16'd1;
            end
          end
        end
      end
    end
  end

endmodule

`default_nettype wire
