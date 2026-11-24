// pwm_spec_oracle: documentation-derived specification oracle for ONE OpenTitan PWM channel.
//
// Sources: doc/theory_of_operation.md, doc/programmers_guide.md, README.md, data/pwm.hjson,
// harness/INTERFACE.md (ports, scenario, sampling convention). Requirement numbering:
// spec/requirements.md (req_viol[i] <=> REQ-(i+1)); silent defaults: spec/silent_defaults.md
// (silent_id[i] <=> S-(i+1)); readings: spec/ambiguities.md.
//
// 1. Two verdict layers.
//    1.1 spec_viol / req_viol: the pin contradicts EVERY admissible reading of the documentation.
//        Per-trace readings are tracked as hypotheses (NH = 10: five blink/heartbeat alignments x
//        two heartbeat return dwells) times latency candidates LAT_MIN..LAT_MAX. A hypothesis
//        dies when the pin contradicts one of its determined values; spec_viol is raised when all
//        are dead. Beat-local ambiguities are don't-care inside each hypothesis.
//    1.2 silent_viol / silent_id: the pin deviates from the oracle's default reading (hypothesis 0,
//        latency LAT_MIN, with defaults filling every don't-care that the documentation leaves
//        open) without a specification violation. silent_id names the defaults involved.
//    1.3 exp_valid / exp_pwm: the value determined under all hypotheses still alive.
// 2. STRICT = 1 collapses both layers to the default reading (single-reading behaviour).
// 3. Sampling (INTERFACE.md): inputs hold trace line t during cycle t; the verdict for cycle t is
//    registered at the rising edge ending cycle t.
// 4. start_cntr is never used for timing (REQ-25 optional consistency check only).
`default_nettype none

module pwm_spec_oracle #(
  parameter int LAT_MIN          = 2,  // REQ-04/05 latency range, cntr_en -> pin shows beat 0
  parameter int LAT_MAX          = 2,
  parameter int FALL_MODE        = 0,  // A-06: 0 fall at MSB(PD)+MSB(dc); 1 fall at MSB(PD+dc)
  parameter int EN_LAT           = 1,  // REQ-12b: PWM_EN.EN_0.q -> pin (0..8)
  parameter bit EN_CHANGE_DC     = 1,  // REQ-12b: excuse the pulse following an EN change
  parameter bit HB_DWELL2        = 1,  // admit the 2(X+1) return dwell hypotheses (REQ-20)
  parameter bit ALIGN_FREE_RUN   = 1,  // admit the free-running alignment hypotheses (REQ-12d)
  parameter bit CHECK_CFG_STABLE = 1,  // X-01..X-04: don't-care after a static input changes
  parameter bit CHECK_START_CNTR = 0,  // REQ-25
  parameter bit STRICT           = 0   // 1: single default reading for both layers
) (
  input  logic        clk,
  input  logic        rst_n,
  input  logic [15:0] clk_div,
  input  logic [3:0]  dc_resn,
  input  logic        en,           // PWM_EN.EN_0.q, per cycle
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
  output logic [25:0] req_viol,
  output logic        silent_viol,
  output logic [6:0]  silent_id,
  output logic        exp_pwm,
  output logic        exp_valid
);

  localparam int NR = 26;
  localparam int NS = 7;
  localparam int NH = 10;
  localparam int D  = LAT_MAX - LAT_MIN;
  localparam int NC = (D + 1) * NH;
  localparam logic [7:0] LMIN8 = 8'(LAT_MIN);
  localparam logic [7:0] LMAX8 = 8'(LAT_MAX);
  localparam logic [7:0] LMIN1 = 8'((LAT_MIN > 0) ? (LAT_MIN - 1) : 0);

  localparam int R01 = 0,  R03 = 2,  R04 = 3,  R05 = 4,  R06 = 5,  R07 = 6,  R08 = 7,
                 R09 = 8,  R10 = 9,  R11 = 10, R12 = 11, R13 = 12, R14 = 13, R15 = 14,
                 R16 = 15, R17 = 16, R18 = 17, R19 = 18, R20 = 19, R21 = 20, R22 = 21,
                 R23 = 22, R25 = 24, R26 = 25;
  localparam int S01 = 0, S02 = 1, S03 = 2, S04 = 3, S05 = 4, S06 = 5, S07 = 6;

  // hypothesis enable mask: h = 2*alignment + dwell; alignments 0 F0, 1 F1, 2 P0, 3 R0, 4 R1
  localparam logic [NH-1:0] HMASK = {ALIGN_FREE_RUN & HB_DWELL2, ALIGN_FREE_RUN,
                                     ALIGN_FREE_RUN & HB_DWELL2, ALIGN_FREE_RUN,
                                     HB_DWELL2, 1'b1, HB_DWELL2, 1'b1, HB_DWELL2, 1'b1};

  // =============================================================================================
  // 1. Counter enable tracking (synchronised cntr_en only)
  // =============================================================================================
  logic [7:0] cnt_q;       // earlier consecutive cycles with cntr_en == 1 (saturating)
  logic       ce_prev_q;
  logic       dropped_q;   // cntr_en has fallen at least once after being high
  logic [7:0] fall_q;      // cycles since the last fall (saturating)
  logic       run, ce_fall, recent_fall, cfg_eff;
  assign run         = cntr_en && (cnt_q >= LMIN8);
  assign ce_fall     = ce_prev_q && !cntr_en;
  assign recent_fall = !cntr_en && (ce_fall || (dropped_q && (fall_q < LMAX8)));
  assign cfg_eff     = dropped_q || (cntr_en && (cnt_q >= LMIN1));   // comparator time >= E

  // EN pipeline: en_p(t) = en(t - EN_LAT)
  logic [8:0] en_sr_q;
  logic       en_p, enp_prev_q, en_change;
  assign en_p      = (EN_LAT == 0) ? en : en_sr_q[EN_LAT-1];
  assign en_change = (en_p != enp_prev_q);

  // static-configuration stability (exclusions X-01..X-04)
  logic [102:0] cfg_now, cfg_prev_q;
  logic         cfg_bad_q, cfg_bad;
  assign cfg_now = {clk_div, dc_resn, invert, phase_delay, blink_en, htbt_en, dc_a, dc_b,
                    blink_x, blink_y};
  assign cfg_bad = CHECK_CFG_STABLE && (cfg_bad_q || (cntr_en && (cfg_now != cfg_prev_q)));

  // =============================================================================================
  // 2. Shared phase counter model (REQ-01..REQ-03)
  // =============================================================================================
  logic [3:0]  sh;
  logic [15:0] mask, r;
  assign sh   = 4'd15 - dc_resn;
  assign mask = 16'hFFFF >> sh;
  assign r    = phase_delay >> sh;

  logic [15:0] div_q, p_q;
  logic        n0_q;
  logic        beat_end, cyc_end, first_clk, cyc_start, rise_start, tail;
  assign beat_end   = (div_q == clk_div);
  assign cyc_end    = beat_end && (p_q == mask);
  assign first_clk  = (div_q == 16'd0);
  assign cyc_start  = first_clk && (p_q == 16'd0);
  assign rise_start = first_clk && (p_q == r);
  assign tail       = (p_q < r);

  function automatic logic [15:0] width_of(input logic [15:0] dty, input logic [15:0] pd,
                                           input logic [3:0] s, input logic [15:0] rr,
                                           input logic [15:0] m);
    logic [15:0] f;
    if (FALL_MODE == 0) begin
      width_of = dty >> s;
    end else begin
      f = (pd + dty) >> s;
      width_of = (f - rr) & m;
    end
  endfunction

  logic [15:0] rel, w_a;
  logic        d_a, lvl0;
  assign rel  = (p_q - r) & mask;
  assign w_a  = width_of(dc_a, phase_delay, sh, r, mask);
  assign d_a  = (rel < w_a);
  assign lvl0 = (((16'd0 - r) & mask) < w_a);       // level comparator at a held phase 0

  // EN-change window (REQ-12b): from the change to the second rise start after it
  logic win_q, rcnt_q, rcnt_cur, dc_win;
  assign rcnt_cur = en_change ? 1'b0 : rcnt_q;
  assign dc_win   = EN_CHANGE_DC && run && (win_q || en_change) && !(rise_start && rcnt_cur);

  // heartbeat arithmetic (shared)
  logic               up, hb, hb_eq;
  logic signed [17:0] a18, b18, s18, away18, tow18;
  assign up     = (dc_b >= dc_a);
  assign hb     = blink_en && htbt_en;
  assign hb_eq  = (dc_a == dc_b);
  assign a18    = $signed({2'b00, dc_a});
  assign b18    = $signed({2'b00, dc_b});
  assign s18    = $signed({1'b0, ({1'b0, blink_y} + 17'd1)});
  assign away18 = up ? s18 : -s18;
  assign tow18  = up ? -s18 : s18;

  // =============================================================================================
  // 3. Hypotheses (blink/heartbeat alignment x return dwell)
  // =============================================================================================
  logic [NH-1:0]    hy_ok, hy_val, hy_lost, hy_chg;
  logic [NH*NR-1:0] hy_rsn;

  for (genvar h = 0; h < NH; h++) begin : g_h
   if (!HMASK[h]) begin : g_off
    assign hy_ok[h]   = 1'b0;
    assign hy_val[h]  = 1'b0;
    assign hy_lost[h] = 1'b0;
    assign hy_chg[h]  = 1'b0;
    always_comb hy_rsn[h*NR +: NR] = '0;
   end else begin : g_on
    localparam int AL  = h / 2;
    localparam bit DW2 = (h % 2) == 1;
    localparam bit ENB = (AL < 3);           // alignment referenced to EN

    logic               st_q, pend_q, ph_q, tow_q, first_q, lost_q, chg_q;
    logic [16:0]        dw_q;
    logic signed [17:0] v_q;
    logic               st_set, pend_set, st_cur;

    always_comb begin
      st_set   = 1'b0;
      pend_set = 1'b0;
      case (AL)
        0: st_set = cyc_start && en_p;
        1: begin
             st_set   = cyc_start && en_p && pend_q;
             pend_set = cyc_start && en_p && !pend_q && !st_q;
           end
        2: st_set = en_p;
        3: st_set = cyc_start;
        default: begin
             st_set   = cyc_start && pend_q;
             pend_set = cyc_start && !pend_q && !st_q;
           end
      endcase
    end
    assign st_cur = st_q || st_set;

    logic [15:0] vsat, duty, w, fall_p;
    logic        v_neg, v_big, v_over, reached, lvl, d_full;
    logic [16:0] lim;
    assign v_neg   = (v_q < 18'sd0);
    assign v_big   = (v_q > 18'sd65535);
    assign vsat    = v_neg ? 16'h0000 : (v_big ? 16'hFFFF : v_q[15:0]);
    assign v_over  = up ? (v_q > b18) : (v_q < b18);
    assign reached = up ? (v_q >= b18) : (v_q <= b18);
    assign lim     = (DW2 && (v_q == a18) && !first_q) ? {blink_x, 1'b1} : {1'b0, blink_x};
    assign duty    = !blink_en ? dc_a : (!htbt_en ? (ph_q ? dc_b : dc_a) : vsat);
    assign w       = width_of(duty, phase_delay, sh, r, mask);
    assign lvl     = (rel < w);
    assign fall_p  = (r + w) & mask;
    assign d_full  = (((p_q << sh) - phase_delay) < duty);

    // envelope validity in the running & enabled case
    assign hy_ok[h]  = !(hb && hb_eq) && !(lost_q && blink_en) && !(blink_en && chg_q && tail);
    assign hy_val[h] = lvl ^ invert;
    assign hy_lost[h] = lost_q;
    assign hy_chg[h]  = chg_q;

    always_comb begin
      logic [NR-1:0] rs;
      rs = '0;
      if (invert) rs[R13] = 1'b1;
      if (n0_q && (p_q == 16'd0)) begin
        rs[R04] = 1'b1; rs[R05] = 1'b1;
        if (dropped_q) rs[R26] = 1'b1;
      end
      if (!n0_q && (p_q == 16'd0)) rs[R03] = 1'b1;
      if ((clk_div != 16'd0) && !first_clk) rs[R01] = 1'b1;
      if (!blink_en && htbt_en) rs[R15] = 1'b1;
      if (d_full != lvl) rs[R09] = 1'b1;
      if (lvl != d_a) begin
        if (!htbt_en) rs[R16] = 1'b1;
        else if (!hb_eq) begin
          if (!up) rs[R21] = 1'b1;
          if (v_neg || v_big)        rs[R23] = 1'b1;
          else if (v_over)           rs[R22] = 1'b1;
          else if (v_q == a18)       rs[first_q ? R17 : R20] = 1'b1;
          else if (!tow_q)           rs[R18] = 1'b1;
          else                       rs[R19] = 1'b1;
        end
      end else if (w == 16'd0)            rs[R10] = 1'b1;
      else if (lvl && (p_q == r))         rs[R06] = 1'b1;
      else if (!lvl && (p_q == fall_p))   rs[R07] = 1'b1;
      else if (lvl && tail)               rs[R11] = 1'b1;
      else                                rs[R08] = 1'b1;
      hy_rsn[h*NR +: NR] = rs;
    end

    always_ff @(posedge clk) begin
      if (!rst_n) begin
        lost_q <= 1'b0;
      end else if (ce_fall || (run && ENB && !en_p && (st_q || pend_q))) begin
        lost_q <= 1'b1;
      end
      if (!rst_n || !run || (ENB && !en_p)) begin
        st_q    <= 1'b0;
        pend_q  <= 1'b0;
        ph_q    <= 1'b0;
        tow_q   <= 1'b0;
        first_q <= 1'b1;
        chg_q   <= 1'b0;
        dw_q    <= 17'd0;
        v_q     <= a18;
      end else begin
        if (st_set)   st_q   <= 1'b1;
        if (pend_set) pend_q <= 1'b1;
        if (cyc_end) begin
          chg_q <= 1'b0;
          if (st_cur && blink_en) begin
            if (!htbt_en) begin
              if (dw_q == (ph_q ? {1'b0, blink_y} : {1'b0, blink_x})) begin
                dw_q  <= 17'd0;
                ph_q  <= !ph_q;
                chg_q <= 1'b1;
              end else begin
                dw_q <= dw_q + 17'd1;
              end
            end else begin
              if (dw_q == lim) begin
                dw_q    <= 17'd0;
                first_q <= 1'b0;
                chg_q   <= 1'b1;
                if (!tow_q) begin
                  if ((v_q != a18) && reached) begin
                    tow_q <= 1'b1;
                    v_q   <= v_q + tow18;
                  end else begin
                    v_q   <= v_q + away18;
                  end
                end else begin
                  if (v_q == a18) begin
                    tow_q <= 1'b0;
                    v_q   <= v_q + away18;
                  end else begin
                    v_q   <= v_q + tow18;
                  end
                end
              end else begin
                dw_q <= dw_q + 17'd1;
              end
            end
          end
        end
      end
    end
   end
  end

  // =============================================================================================
  // 4. Per-cycle stream (latency LAT_MIN): envelope per hypothesis, default reading
  // =============================================================================================
  logic          pre_ok, pre_val, pre_dok, pre_s01;
  logic [NR-1:0] base_rsn, pre_rsn;
  always_comb begin
    base_rsn = '0;
    if (invert) base_rsn[R13] = 1'b1;
    pre_rsn = base_rsn;
    pre_rsn[R14] = 1'b1;
    pre_val = invert;
    pre_s01 = 1'b0;
    if (recent_fall) begin
      pre_ok  = 1'b0;
      pre_dok = 1'b0;
    end else if (!en_p) begin
      pre_rsn[R12] = 1'b1;
      pre_ok  = !invert || cfg_eff;
      pre_dok = pre_ok;
    end else if (cfg_eff && !(dropped_q && blink_en) && !lvl0) begin
      pre_ok  = 1'b1;
      pre_dok = 1'b1;
    end else begin
      pre_ok  = 1'b0;
      pre_dok = !invert || cfg_eff;
      pre_s01 = 1'b1;
    end
  end

  logic [NH-1:0]    s_ok, s_val;
  logic [NH*NR-1:0] s_rsn;
  logic             d_ok, d_val;
  logic [NR-1:0]    d_rsn;
  logic [NS-1:0]    d_tag;
  always_comb begin
    d_tag = '0;
    for (int h = 0; h < NH; h++) begin
      if (cfg_bad) begin
        s_ok[h] = 1'b0; s_val[h] = invert; s_rsn[h*NR +: NR] = base_rsn;
      end else if (!run) begin
        s_ok[h] = pre_ok; s_val[h] = pre_val; s_rsn[h*NR +: NR] = pre_rsn;
      end else if (dc_win) begin
        s_ok[h] = 1'b0; s_val[h] = invert; s_rsn[h*NR +: NR] = base_rsn;
      end else if (!en_p) begin
        s_ok[h] = 1'b1; s_val[h] = invert;
        s_rsn[h*NR +: NR] = base_rsn | (NR'(1) << R12);
      end else begin
        s_ok[h] = hy_ok[h]; s_val[h] = hy_val[h]; s_rsn[h*NR +: NR] = hy_rsn[h*NR +: NR];
      end
    end
    // default reading = hypothesis 0 with silent defaults filling its don't-cares
    d_val = s_val[0];
    d_rsn = s_rsn[NR-1:0];
    if (cfg_bad)      d_ok = 1'b0;
    else if (!run)    begin d_ok = pre_dok; d_tag[S01] = pre_s01; end
    else if (dc_win)  d_ok = 1'b0;
    else if (!en_p)   d_ok = 1'b1;
    else begin
      d_ok = 1'b1;
      d_tag[S03] = hb && hb_eq;
      d_tag[S06] = hy_lost[0] && blink_en;
      d_tag[S02] = blink_en && hy_chg[0] && tail;
    end
  end

  // =============================================================================================
  // 5. Latency delay line and candidate elimination
  // =============================================================================================
  logic [NC-1:0]        okh_q, valh_q;
  logic [NC*NR-1:0]     rsnh_q;
  logic [NC+NH-1:0]     okcat, valcat;
  logic [(NC+NH)*NR-1:0] rsncat;
  assign okcat  = {okh_q, s_ok};
  assign valcat = {valh_q, s_val};
  assign rsncat = {rsnh_q, s_rsn};

  logic [NC-1:0] alive_q, surv;
  logic [NR-1:0] rsn;
  logic          all_dead, d_mism, spec_now, silent_now, have_ref, ref_v, agree;
  logic [NS-1:0] h_tag;
  always_comb begin
    surv     = '0;
    rsn      = '0;
    have_ref = 1'b0;
    ref_v    = 1'b0;
    agree    = 1'b1;
    for (int c = 0; c < NC; c++) begin
      if (alive_q[c]) begin
        if (okcat[c] && (pwm != valcat[c])) rsn = rsn | rsncat[c*NR +: NR];
        else                                 surv[c] = 1'b1;
        if (!okcat[c]) agree = 1'b0;
        else if (!have_ref) begin have_ref = 1'b1; ref_v = valcat[c]; end
        else if (valcat[c] != ref_v) agree = 1'b0;
      end
    end
    all_dead = (surv == '0);
    d_mism   = rst_n && d_ok && (pwm != d_val);
    spec_now = rst_n && (STRICT ? d_mism : all_dead);
    silent_now = !STRICT && d_mism && !spec_now;
    h_tag = '0;
    if (!surv[0]) begin
      for (int c = 0; c < NC; c++) begin
        if (surv[c]) begin
          if ((c % NH) % 2 == 1)  h_tag[S04] = 1'b1;
          if ((c % NH) / 2 != 0)  h_tag[S05] = 1'b1;
          if (c >= NH)            h_tag[S07] = 1'b1;
        end
      end
    end
    if (STRICT) begin
      exp_valid = rst_n && d_ok;
      exp_pwm   = exp_valid && d_val;
    end else begin
      exp_valid = rst_n && agree && have_ref;
      exp_pwm   = exp_valid && ref_v;
    end
  end

  // =============================================================================================
  // 6. Sequential logic (synchronous reset)
  // =============================================================================================
  always_ff @(posedge clk) begin
    if (!rst_n) begin
      cnt_q       <= 8'd0;
      ce_prev_q   <= 1'b0;
      dropped_q   <= 1'b0;
      fall_q      <= 8'hFF;
      en_sr_q     <= {9{en}};
      enp_prev_q  <= en;
      cfg_prev_q  <= cfg_now;
      cfg_bad_q   <= 1'b0;
      win_q       <= 1'b0;
      rcnt_q      <= 1'b0;
      okh_q       <= '0;
      valh_q      <= '0;
      rsnh_q      <= '0;
      alive_q     <= {(D+1){HMASK}};
      spec_viol   <= 1'b0;
      req_viol    <= '0;
      silent_viol <= 1'b0;
      silent_id   <= '0;
    end else begin
      if (cntr_en) begin
        if (cnt_q != 8'hFF) cnt_q <= cnt_q + 8'd1;
      end else begin
        cnt_q <= 8'd0;
      end
      ce_prev_q <= cntr_en;
      if (ce_fall) begin
        dropped_q <= 1'b1;
        fall_q    <= 8'd1;
      end else if (!cntr_en && (fall_q != 8'hFF)) begin
        fall_q <= fall_q + 8'd1;
      end
      en_sr_q    <= {en_sr_q[7:0], en};
      enp_prev_q <= en_p;
      cfg_prev_q <= cfg_now;
      cfg_bad_q  <= cfg_bad;
      win_q      <= dc_win;
      rcnt_q     <= dc_win && (rcnt_cur || rise_start);
      okh_q      <= okcat[NC-1:0];
      valh_q     <= valcat[NC-1:0];
      rsnh_q     <= rsncat[NC*NR-1:0];
      if (spec_now) begin
        spec_viol <= 1'b1;
        req_viol  <= req_viol | (STRICT ? d_rsn : rsn);
      end else if (!STRICT) begin
        alive_q <= surv;
      end
      if (silent_now) begin
        silent_viol <= 1'b1;
        silent_id   <= silent_id | d_tag | h_tag;
      end
      if (CHECK_START_CNTR && start_cntr && !cntr_en) begin
        spec_viol     <= 1'b1;
        req_viol[R25] <= 1'b1;
      end
    end
  end

  // shared counter state
  always_ff @(posedge clk) begin
    if (!rst_n || !run) begin
      div_q <= 16'd0;
      p_q   <= 16'd0;
      n0_q  <= 1'b1;
    end else if (!beat_end) begin
      div_q <= div_q + 16'd1;
    end else begin
      div_q <= 16'd0;
      p_q   <= (p_q + 16'd1) & mask;
      if (cyc_end) n0_q <= 1'b0;
    end
  end

endmodule

`default_nettype wire
