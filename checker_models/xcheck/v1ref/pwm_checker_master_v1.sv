// Synthesizable single-channel port of the OpenTitan PWM UVM checker, *master* version
// (lowRISC/opentitan d19cc6e4):
//   artifacts/opentitan_pwm/master/pwm_monitor/pwm_monitor.sv   (monitor, "M:" below)
//   artifacts/opentitan_pwm/master/pwm_monitor/pwm_item.sv      (item / compare, "I:")
//   artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv     (scoreboard, "S:")
//
// FIDELITY: the behaviour of the UVM code is reproduced as-is, including apparent defects.
// chk_err is sticky and becomes 1 in the cycle where the scoreboard would execute `uvm_fatal
// (S:384).  See checker_models/FIDELITY.md for the mapping table and abstractions.
//
// Timing convention: every always_ff here fires on the posedge that ENDS the current step; the
// inputs (pwm, start_cntr, cntr_en) seen in this step are exactly the #1step-sampled clocking
// block values `cfg.vif.cb.*` of that posedge.  All outputs are combinational "after processing
// this step's sample" values (item_valid/item_* describe the item emitted at that posedge, and
// chk_err/n_* already include it).
//
// Scenario (harness/INTERFACE.md v1): channel 0, static configuration, TL writes in the order
// duty_cycle, blink_param, pwm_param, invert, pwm_en, cfg(CNTR_EN=1).  The effect of those writes
// on the scoreboard is folded into the reset values below (see FIDELITY.md section 3).
`default_nettype none

module pwm_checker_master_v1 #(
  // 1: the monitor's cfg.active (set by set_cfg_reg, base_vseq:88) is true from the first
  //    post-reset cycle.  0: it becomes true in the first cycle cntr_en is high (latest admissible
  //    point for a write that precedes the rise of cntr_en).
  parameter bit ACTIVE_FROM_RESET = 1'b1,
  // 1: arithmetic by (clk_div+1) is specialised for clk_div in 0..3 (harness constraint);
  //    cfg_oob flags violations.  0: generic 32-bit '/' and '*'.
  parameter bit SMALL_ARITH = 1'b1,
  // 1: compute the (compare-redundant) duty_cycle fields for debug; 0: tie them to 0.
  parameter bit DEBUG_DC = 1'b1
) (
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
  input  logic        start_cntr,
  input  logic        pwm,

  output logic        chk_err,
  output logic [31:0] n_compared,
  output logic [31:0] n_ignored,
  output logic        item_valid,
  // observed item (monitor -> scoreboard), valid when item_valid
  output logic [31:0] item_period,
  output logic [31:0] item_active,
  output logic [31:0] item_inactive,
  output logic [31:0] item_phase,
  output logic [31:0] item_dc,
  // scoreboard expectation for that item
  output logic [31:0] exp_period,
  output logic [31:0] exp_active,
  output logic [31:0] exp_inactive,
  output logic [31:0] exp_phase,
  output logic [31:0] exp_dc,
  output logic        item_checked,   // item went through the S:375 branch
  output logic        item_match,     // input_item.compare(compare_item)
  output logic        item_synced,    // synchronize_blink_state() ran for this item
  output logic        sb_synchronized,
  output logic        cfg_oob         // SMALL_ARITH assumption violated (clk_div > 3)
);

  localparam logic [31:0] SETTLE        = 32'd4;           // S:29
  localparam logic [31:0] PHASE_UNKNOWN = 32'hFFFF_FFFF;   // I:17 (-1)
  localparam logic [31:0] OUTPUT_DELAY  = 32'd2;           // M:17

  assign cfg_oob = SMALL_ARITH && (clk_div > 16'd3);

  // ------------------------------------------------------------------------------------------
  // Arithmetic helpers
  // ------------------------------------------------------------------------------------------
  function automatic logic [31:0] div_cdp1(input logic [31:0] x, input logic [15:0] cd);
    if (SMALL_ARITH) begin
      case (cd[1:0])
        2'd0: div_cdp1 = x;
        2'd1: div_cdp1 = x >> 1;
        2'd2: div_cdp1 = x / 32'd3;
        default: div_cdp1 = x >> 2;
      endcase
    end else begin
      div_cdp1 = x / ({16'd0, cd} + 32'd1);
    end
  endfunction

  function automatic logic [31:0] mul_cdp1(input logic [31:0] x, input logic [15:0] cd);
    if (SMALL_ARITH) begin
      case (cd[1:0])
        2'd0: mul_cdp1 = x;
        2'd1: mul_cdp1 = x << 1;
        2'd2: mul_cdp1 = (x << 1) + x;
        default: mul_cdp1 = x << 2;
      endcase
    end else begin
      mul_cdp1 = x * ({16'd0, cd} + 32'd1);
    end
  endfunction

  // pwm_item::get_duty_cycle (I:44-49): (active_cnt << 16) / period, signed 32-bit int.
  function automatic logic [31:0] get_dc(input logic [31:0] act, input logic [31:0] per);
    logic signed [31:0] num, den;
    num = $signed(act << 16);
    den = $signed(per);
    if (!DEBUG_DC || den == 0) get_dc = 32'd0;   // 2-state int: x -> 0
    else get_dc = num / den;
  endfunction

  // advance_blink_state (S:437-499); returns {blink_state, int_dc[16:0], blink_cnt[31:0]}
  function automatic logic [49:0] advance(input logic st, input logic [16:0] idc,
                                          input logic [31:0] bcnt);
    logic la;
    la = (dc_a > dc_b);  // LargeA
    if (htbt_en) begin
      if (!st) begin  // CycleA
        idc = la ? (idc - ({1'b0, blink_y} + 17'd1)) : (idc + ({1'b0, blink_y} + 17'd1));
        if (la) begin
          if (idc[16] || idc <= {1'b0, dc_b}) st = 1'b1;
        end else begin
          if (idc[16] || idc >= {1'b0, dc_b}) st = 1'b1;
        end
      end else begin  // CycleB
        idc = (!la) ? (idc - ({1'b0, blink_y} + 17'd1)) : (idc + ({1'b0, blink_y} + 17'd1));
        if (!la) begin
          if (idc[16] || idc <= {1'b0, dc_a}) st = 1'b0;
        end else begin
          if (idc[16] || idc >= {1'b0, dc_a}) st = 1'b0;
        end
      end
      bcnt = {16'd0, blink_x};
    end else begin
      if (st) begin
        st   = 1'b0;
        bcnt = {16'd0, blink_x};
      end else begin
        st   = 1'b1;
        bcnt = {16'd0, blink_y};
      end
    end
    advance = {st, idc, bcnt};
  endfunction

  // ------------------------------------------------------------------------------------------
  // State
  // ------------------------------------------------------------------------------------------
  // monitor (M:19-31, task locals M:118-119)
  logic [31:0] m_ce_q, m_pcs_q, m_pcc_q, m_cnt_q, m_act_q;
  logic [15:0] m_cd_q;
  logic [3:0]  m_res_q;
  logic        m_fa_q, m_mon_q, m_prev_q, cntr_en_seen_q;
  // scoreboard (S:31-51) -- channel 0 only
  logic        s_bst_q;          // blink_state (0 = CycleA)
  logic [31:0] s_bcnt_q;         // blink_cnt (never negative)
  logic [2:0]  s_ign_q;          // ignore_state_change (0..4)
  logic [16:0] s_idc_q;          // int_dc
  logic        s_sync_q;         // synchronized
  logic        s_fa_q;           // first_activation
  logic        s_prev_v_q;       // prev_item != null
  logic [31:0] s_prev_per_q, s_prev_act_q, s_prev_inact_q, s_prev_phase_q, s_prev_dc_q;
  logic        s_prev_inv_q;
  logic        s_chen_q;         // channel_en[0] as seen by the scoreboard (S:35)
  logic        en_wr_done_q;     // the PWM_EN TL write has been applied
  logic        err_q;
  logic [31:0] ncmp_q, nign_q;

  // next-state
  logic [31:0] m_ce_n, m_pcs_n, m_pcc_n, m_cnt_n, m_act_n;
  logic [15:0] m_cd_n;
  logic [3:0]  m_res_n;
  logic        m_fa_n, m_mon_n, m_prev_n, cntr_en_seen_n;
  logic        s_bst_n;
  logic [31:0] s_bcnt_n;
  logic [2:0]  s_ign_n;
  logic [16:0] s_idc_n;
  logic        s_sync_n, s_fa_n, s_prev_v_n;
  logic [31:0] s_prev_per_n, s_prev_act_n, s_prev_inact_n, s_prev_phase_n, s_prev_dc_n;
  logic        s_prev_inv_n;
  logic        s_chen_n, en_wr_done_n;
  logic        err_n;
  logic [31:0] ncmp_n, nign_n;

  // Reset/initial scoreboard state after the reset branch (S:410-431) followed by the TL writes
  // of INTERFACE.md, in order (S:223-228 duty_cycle, S:231-236 blink_param, S:210-220 pwm_param,
  // S:201-207 invert, S:158-175 pwm_en, S:177-199 cfg).  The configuration register values
  // themselves (dc_a, blink_x, ...) are read directly from the static inputs.
  //   pwm_en:  if en rises: blink_cnt = X, blink_state = CycleA, int_dc = A;  ignore = SettleTime
  //            -> kept as a SEPARATE step (tl_pwm_en_wr below), applied in the first post-reset
  //               cycle in v1, so that v2 can move it to a free cycle.  It touches only
  //               channel_en/blink_cnt/blink_state/int_dc/ignore_state_change, which the cfg
  //               write does not touch, so applying it after the (folded) cfg write is
  //               equivalent to the v1 order pwm_en -> cfg.
  //   cfg:     phase_cfg <- (clk_div, dc_resn) [CntrEn 0->1]; first_activation = 1;
  //            synchronized = 0; prev_item = null
  // (csr_update() skipping a write whose value equals the RAL mirror is irrelevant for master:
  //  the skipped values equal the reset-branch values.)

  // ------------------------------------------------------------------------------------------
  // Combinational step
  // ------------------------------------------------------------------------------------------
  logic        mon_active;
  logic        iv;
  logic [31:0] i_per, i_act, i_inact, i_phase, i_dc;
  logic [31:0] e_per, e_act, e_inact, e_phase, e_dc;
  logic        chk, mt, synced;
  logic        send_fa;
  logic [31:0] send_ce, ph_tmp, pd_tmp, mask_tmp;
  logic [16:0] dc17;
  logic        untrusted;
  logic        prev_eq;
  logic [49:0] adv;

  always_comb begin
    // defaults: hold
    m_ce_n = m_ce_q; m_pcs_n = m_pcs_q; m_pcc_n = m_pcc_q; m_cnt_n = m_cnt_q; m_act_n = m_act_q;
    m_cd_n = m_cd_q; m_res_n = m_res_q; m_fa_n = m_fa_q; m_mon_n = m_mon_q; m_prev_n = m_prev_q;
    cntr_en_seen_n = cntr_en_seen_q | cntr_en;
    s_bst_n = s_bst_q; s_bcnt_n = s_bcnt_q; s_ign_n = s_ign_q; s_idc_n = s_idc_q;
    s_sync_n = s_sync_q; s_fa_n = s_fa_q; s_prev_v_n = s_prev_v_q;
    s_prev_per_n = s_prev_per_q; s_prev_act_n = s_prev_act_q; s_prev_inact_n = s_prev_inact_q;
    s_prev_phase_n = s_prev_phase_q; s_prev_dc_n = s_prev_dc_q; s_prev_inv_n = s_prev_inv_q;
    err_n = err_q; ncmp_n = ncmp_q; nign_n = nign_q;
    s_chen_n = s_chen_q; en_wr_done_n = en_wr_done_q;
    iv = 1'b0; i_per = '0; i_act = '0; i_inact = '0; i_phase = '0; i_dc = '0;
    e_per = '0; e_act = '0; e_inact = '0; e_phase = '0; e_dc = '0;
    chk = 1'b0; mt = 1'b0; synced = 1'b0;
    send_fa = 1'b0; send_ce = '0; ph_tmp = '0; pd_tmp = '0; mask_tmp = '0; dc17 = '0;
    untrusted = 1'b0; prev_eq = 1'b0; adv = '0;

    mon_active = ACTIVE_FROM_RESET ? 1'b1 : (cntr_en | cntr_en_seen_q);

    if (rst_n) begin
      // ================= TL write PWM_EN (S:158-175), separable step =========================
      // v1: happens in the first post-reset cycle (no item can be produced in that cycle).
      if (!en_wr_done_q) begin
        if (en && !s_chen_n) begin                               // S:162
          s_bcnt_n = {16'd0, blink_x};                           // S:165
          s_bst_n  = 1'b0;                                       // S:166
          s_idc_n  = {1'b0, dc_a};                               // S:167
        end
        s_chen_n     = en;                                       // S:160
        s_ign_n      = SETTLE[2:0];                              // S:171
        en_wr_done_n = 1'b1;
      end

      // ================= monitor: one iteration of collect_trans (M:121-212) ================
      if (mon_active && start_cntr) begin                       // M:137
        m_cd_n  = clk_div;                                       // M:139
        m_res_n = dc_resn;                                       // M:140
        // phase_config_changed (M:69-84)
        m_ce_n  = 32'd0;
        m_fa_n  = 1'b1;
        m_pcc_n = ({16'd0, clk_div} + 32'd1) << ({28'd0, dc_resn} + 32'd1);
        m_pcs_n = OUTPUT_DELAY;
        m_mon_n = 1'b1;                                          // M:143
      end else begin
        m_ce_n = m_ce_q + 32'd1;                                 // M:148
      end

      if (m_mon_n) begin                                         // M:151
        m_cnt_n = m_cnt_n + 32'd1;                               // M:152
        if (pwm != m_prev_n) begin                               // M:154
          m_prev_n = pwm;
          if (pwm == invert) begin                               // M:159
            m_act_n = m_cnt_n;                                   // M:162
          end else begin
            if (m_fa_n) begin
              m_fa_n = 1'b0;                                     // M:168
            end else begin
              iv = 1'b1;                                         // M:171 send_item(count, act)
              i_inact = m_cnt_n;
              i_act   = m_act_n;
              send_fa = m_fa_n;
              send_ce = m_ce_n;
            end
            m_pcs_n = m_ce_n;                                    // M:176
          end
          m_cnt_n = 32'd0;                                       // M:178
        end else if (m_ce_n >= m_pcs_n + m_pcc_n) begin          // M:179
          iv = 1'b1;                                             // M:192
          i_inact = m_pcc_n - m_act_n;
          i_act   = m_act_n;
          send_fa = m_fa_n;
          send_ce = m_ce_n;
          m_pcs_n = m_ce_n;                                      // M:193
          m_act_n = 32'd0;
          m_cnt_n = 32'd0;
        end
      end else begin                                             // M:197-204
        m_cnt_n  = 32'd0;
        m_act_n  = 32'd0;
        m_prev_n = pwm;
        m_fa_n   = 1'b1;
      end
      if (!mon_active) m_mon_n = 1'b0;                           // M:209-211

      // send_item body (M:87-114)
      if (iv) begin
        i_per = i_inact + i_act;                                 // M:96
        i_dc  = get_dc(i_act, i_per);                            // M:97
        if (send_fa && (i_act == 32'd0)) begin                   // M:99
          i_phase = PHASE_UNKNOWN;
        end else begin                                           // M:107-108
          ph_tmp  = div_cdp1(send_ce - OUTPUT_DELAY, m_cd_n) << (4'd15 - m_res_n);
          i_phase = {16'd0, ph_tmp[15:0]};
        end
      end

      // ================= scoreboard: one iteration of compare_trans (S:340-409) ==============
      if (iv) begin
        // blink_state_untrusted (S:300-304)
        untrusted = !s_sync_n && ((s_bcnt_n < SETTLE) || (s_ign_n != 3'd0));
        prev_eq = (i_per == s_prev_per_q) && (i_dc == s_prev_dc_q) && (i_act == s_prev_act_q) &&
                  (i_inact == s_prev_inact_q) && (i_phase == s_prev_phase_q) &&
                  (invert == s_prev_inv_q);                      // monitor_id: 0 == 0
        if (untrusted && s_prev_v_q && !prev_eq) begin           // S:358
          // synchronize_blink_state (S:307-330)
          synced = 1'b1;
          if (s_ign_n != 3'd0) begin
            if (htbt_en) s_bcnt_n = {16'd0, blink_x};
            else         s_bcnt_n = s_bst_n ? {16'd0, blink_y} : {16'd0, blink_x};
          end else begin
            adv = advance(s_bst_n, s_idc_n, s_bcnt_n);
            s_bst_n = adv[49]; s_idc_n = adv[48:32]; s_bcnt_n = adv[31:0];
          end
          s_sync_n = 1'b1;
          s_ign_n  = 3'd0;
        end

        // generate_exp_item (S:501-610)
        pd_tmp = {16'd0, phase_delay};                           // S:519
        dc17   = 17'd0;                                          // S:508
        if (!s_chen_n) begin
          pd_tmp = 32'd0;                                        // S:524
        end else if (blink_en) begin
          if (!htbt_en) begin
            dc17 = s_bst_n ? {1'b0, dc_b} : {1'b0, dc_a};        // S:532
          end else begin
            dc17 = s_idc_n;                                      // S:542
            if (!(dc_a > dc_b)) begin                            // LargeB
              if (dc17[16]) dc17 = 17'h0ffff;                    // S:550
            end else begin
              if (dc17[16]) dc17 = 17'h00000;                    // S:558
            end
          end
          if (s_bcnt_n == 32'd0) begin                           // S:568
            adv = advance(s_bst_n, s_idc_n, s_bcnt_n);
            s_bst_n = adv[49]; s_idc_n = adv[48:32]; s_bcnt_n = adv[31:0];
            s_ign_n = SETTLE[2:0];                               // S:571
          end else begin
            s_bcnt_n = s_bcnt_n - 32'd1;                         // S:573
          end
        end else begin
          dc17 = {1'b0, dc_a};                                   // S:576
        end
        e_per   = mul_cdp1(32'd1 << ({28'd0, dc_resn} + 32'd1), clk_div);          // S:579-580
        e_act   = mul_cdp1({16'd0, dc17[15:0]} >> (5'd15 - {1'b0, dc_resn}), clk_div); // S:584
        e_inact = e_per - e_act;                                 // S:585
        e_dc    = get_dc(e_act, e_per);                          // S:592
        if (s_fa_n && (e_act == 32'd0)) begin                    // S:596
          e_phase = PHASE_UNKNOWN;
        end else begin
          s_fa_n   = 1'b0;                                       // S:599
          mask_tmp = ~((32'd1 << (4'd15 - dc_resn)) - 32'd1);    // S:603
          e_phase  = pd_tmp & mask_tmp;
        end

        // S:372 compare (all 7 UVM_DEFAULT fields; invert and monitor_id are always equal here)
        mt = (i_per == e_per) && (i_dc == e_dc) && (i_act == e_act) &&
             (i_inact == e_inact) && (i_phase == e_phase) && (invert == invert);

        if (s_sync_n || (s_ign_n == 3'd0)) begin                 // S:375
          chk    = 1'b1;
          ncmp_n = ncmp_n + 32'd1;
          if (!mt) err_n = 1'b1;                                 // S:384 uvm_fatal
          if (s_chen_n && blink_en) begin                        // S:387-390
            s_prev_v_n     = 1'b1;
            s_prev_per_n   = i_per;
            s_prev_act_n   = i_act;
            s_prev_inact_n = i_inact;
            s_prev_phase_n = i_phase;
            s_prev_dc_n    = i_dc;
            s_prev_inv_n   = invert;
          end else begin
            s_sync_n = 1'b1;                                     // S:392
          end
        end else begin
          s_ign_n = s_ign_n - 3'd1;                              // S:400
          nign_n  = nign_n + 32'd1;                              // S:401
        end
      end
    end
  end

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      // monitor post-reset (M:122-131 -> phase_config_changed with clk_div 'h8000, dc_resn 7)
      m_cd_q   <= 16'h8000;
      m_res_q  <= 4'd7;
      m_ce_q   <= 32'd0;
      m_fa_q   <= 1'b1;
      m_pcc_q  <= 32'h0080_0100;   // (1 + 'h8000) * 2**8
      m_pcs_q  <= OUTPUT_DELAY;
      m_mon_q  <= 1'b0;
      // task locals are not reset by the monitor; their time-0 values are 0 (M:118-119)
      m_cnt_q  <= 32'd0;
      m_act_q  <= 32'd0;
      m_prev_q <= 1'b0;
      cntr_en_seen_q <= 1'b0;
      // scoreboard after reset branch + TL writes
      s_bst_q  <= 1'b0;
      s_bcnt_q <= 32'd0;           // reset branch S:427 (PWM_EN write applied later)
      s_idc_q  <= 17'h07fff;       // S:424
      s_chen_q <= 1'b0;            // S:415
      en_wr_done_q <= 1'b0;
      s_ign_q  <= SETTLE[2:0];
      s_sync_q <= 1'b0;
      s_fa_q   <= 1'b1;
      s_prev_v_q <= 1'b0;
      s_prev_per_q <= '0; s_prev_act_q <= '0; s_prev_inact_q <= '0;
      s_prev_phase_q <= '0; s_prev_dc_q <= '0; s_prev_inv_q <= 1'b0;
      err_q  <= 1'b0;
      ncmp_q <= '0;
      nign_q <= '0;
    end else begin
      m_ce_q <= m_ce_n; m_pcs_q <= m_pcs_n; m_pcc_q <= m_pcc_n; m_cnt_q <= m_cnt_n;
      m_act_q <= m_act_n; m_cd_q <= m_cd_n; m_res_q <= m_res_n; m_fa_q <= m_fa_n;
      m_mon_q <= m_mon_n; m_prev_q <= m_prev_n; cntr_en_seen_q <= cntr_en_seen_n;
      s_bst_q <= s_bst_n; s_bcnt_q <= s_bcnt_n; s_ign_q <= s_ign_n; s_idc_q <= s_idc_n;
      s_sync_q <= s_sync_n; s_fa_q <= s_fa_n; s_prev_v_q <= s_prev_v_n;
      s_prev_per_q <= s_prev_per_n; s_prev_act_q <= s_prev_act_n;
      s_prev_inact_q <= s_prev_inact_n; s_prev_phase_q <= s_prev_phase_n;
      s_prev_dc_q <= s_prev_dc_n; s_prev_inv_q <= s_prev_inv_n;
      err_q <= err_n; ncmp_q <= ncmp_n; nign_q <= nign_n;
      s_chen_q <= s_chen_n; en_wr_done_q <= en_wr_done_n;
    end
  end

  // outputs
  assign chk_err         = rst_n ? err_n  : err_q;
  assign n_compared      = rst_n ? ncmp_n : ncmp_q;
  assign n_ignored       = rst_n ? nign_n : nign_q;
  assign item_valid      = iv;
  assign item_period     = i_per;
  assign item_active     = i_act;
  assign item_inactive   = i_inact;
  assign item_phase      = i_phase;
  assign item_dc         = i_dc;
  assign exp_period      = e_per;
  assign exp_active      = e_act;
  assign exp_inactive    = e_inact;
  assign exp_phase       = e_phase;
  assign exp_dc          = e_dc;
  assign item_checked    = chk;
  assign item_match      = mt;
  assign item_synced     = synced;
  assign sb_synchronized = s_sync_q;

endmodule

`default_nettype wire
