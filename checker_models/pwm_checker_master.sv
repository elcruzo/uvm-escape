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
// Scenarios (harness/INTERFACE.md v1 and v2): channel 0.  DUTY_CYCLE, BLINK_PARAM, PWM_PARAM and
// INVERT are static and written before the counter; the scoreboard sees the CFG(CNTR_EN=1) write
// when cntr_en_tl rises and the PWM_EN=1 write when en_tl rises.  The core-domain en/cntr_en are
// not read by the checker.  v1 tie-offs: see FIDELITY.md section 3.3.
`default_nettype none

module pwm_checker_master #(
  // 1: csr_update() skips the DUTY_CYCLE write when {B,A} equals the RAL reset value
  //    0x7fff7fff (csr_utils_pkg.sv:137); the scoreboard's duty_cycle then keeps its declaration
  //    value A = B = 0 because the reset branch S:410-431 never runs (FIDELITY.md 3.1).
  //    0: the write is always seen.
  parameter bit CSR_UPDATE_SKIP = 1'b1,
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
  input  logic        en,           // core-domain PWM_EN.EN_0.q (not read by the checker)
  input  logic        invert,
  input  logic [15:0] phase_delay,
  input  logic        blink_en,
  input  logic        htbt_en,
  input  logic [15:0] dc_a,
  input  logic [15:0] dc_b,
  input  logic [15:0] blink_x,
  input  logic [15:0] blink_y,
  input  logic        cntr_en,      // core-domain CFG.CNTR_EN.q (not read by the checker)
  input  logic        en_tl,        // rises in the cycle the scoreboard processes the PWM_EN=1 write
  input  logic        cntr_en_tl,   // rises in the cycle the scoreboard processes the CFG write
                                    //   (and the sequence sets monitor cfg clk_div/resolution/active)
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

  // Scoreboard copy of DUTY_CYCLE_0 (S:50 has no initialiser; S:223-228 write may be skipped).
  logic        dc_skip;
  logic [15:0] A, B;
  assign dc_skip = CSR_UPDATE_SKIP && (dc_a == 16'h7fff) && (dc_b == 16'h7fff);
  assign A = dc_skip ? 16'h0 : dc_a;
  assign B = dc_skip ? 16'h0 : dc_b;
  // BLINK_PARAM / PWM_PARAM skipped writes would store 0, equal to their declaration values.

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
    la = (A > B);  // LargeA
    if (htbt_en) begin
      if (!st) begin  // CycleA
        idc = la ? (idc - ({1'b0, blink_y} + 17'd1)) : (idc + ({1'b0, blink_y} + 17'd1));
        if (la) begin
          if (idc[16] || idc <= {1'b0, B}) st = 1'b1;
        end else begin
          if (idc[16] || idc >= {1'b0, B}) st = 1'b1;
        end
      end else begin  // CycleB
        idc = (!la) ? (idc - ({1'b0, blink_y} + 17'd1)) : (idc + ({1'b0, blink_y} + 17'd1));
        if (!la) begin
          if (idc[16] || idc <= {1'b0, A}) st = 1'b0;
        end else begin
          if (idc[16] || idc >= {1'b0, A}) st = 1'b0;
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
  logic        m_fa_q, m_mon_q, m_prev_q;
  logic        en_tl_q, cntr_en_tl_q;   // sticky: the TL write has been processed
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
  logic [15:0] pc_cd_q;          // phase_cfg.ClkDiv (S:34, '0 until the CFG write)
  logic [3:0]  pc_res_q;         // phase_cfg.DcResn
  logic        pc_en_q;          // phase_cfg.CntrEn
  logic        err_q;
  logic [31:0] ncmp_q, nign_q;

  // next-state
  logic [31:0] m_ce_n, m_pcs_n, m_pcc_n, m_cnt_n, m_act_n;
  logic [15:0] m_cd_n;
  logic [3:0]  m_res_n;
  logic        m_fa_n, m_mon_n, m_prev_n;
  logic        en_tl_n, cntr_en_tl_n;
  logic        s_bst_n;
  logic [31:0] s_bcnt_n;
  logic [2:0]  s_ign_n;
  logic [16:0] s_idc_n;
  logic        s_sync_n, s_fa_n, s_prev_v_n;
  logic [31:0] s_prev_per_n, s_prev_act_n, s_prev_inact_n, s_prev_phase_n, s_prev_dc_n;
  logic        s_prev_inv_n;
  logic        s_chen_n;
  logic [15:0] pc_cd_n;
  logic [3:0]  pc_res_n;
  logic        pc_en_n;
  logic        err_n;
  logic [31:0] ncmp_n, nign_n;

  // Initial scoreboard state = DECLARATION values (S:31-51): in a single-reset test the reset
  // branch S:410-431 never executes (FIDELITY.md 3.1).  The static writes made before the counter
  // (duty_cycle S:223-228, blink_param S:231-236, pwm_param S:210-220, invert S:201-207) are read
  // from the static inputs (A/B above model the skipped DUTY_CYCLE write).  The CFG write
  // (S:177-199) and the PWM_EN=1 write (S:158-175) are triggered by the rise of cntr_en_tl and
  // en_tl respectively (see the TL block below).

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
    en_tl_n = en_tl_q | en_tl; cntr_en_tl_n = cntr_en_tl_q | cntr_en_tl;
    s_bst_n = s_bst_q; s_bcnt_n = s_bcnt_q; s_ign_n = s_ign_q; s_idc_n = s_idc_q;
    s_sync_n = s_sync_q; s_fa_n = s_fa_q; s_prev_v_n = s_prev_v_q;
    s_prev_per_n = s_prev_per_q; s_prev_act_n = s_prev_act_q; s_prev_inact_n = s_prev_inact_q;
    s_prev_phase_n = s_prev_phase_q; s_prev_dc_n = s_prev_dc_q; s_prev_inv_n = s_prev_inv_q;
    err_n = err_q; ncmp_n = ncmp_q; nign_n = nign_q;
    s_chen_n = s_chen_q; pc_cd_n = pc_cd_q; pc_res_n = pc_res_q; pc_en_n = pc_en_q;
    iv = 1'b0; i_per = '0; i_act = '0; i_inact = '0; i_phase = '0; i_dc = '0;
    e_per = '0; e_act = '0; e_inact = '0; e_phase = '0; e_dc = '0;
    chk = 1'b0; mt = 1'b0; synced = 1'b0;
    send_fa = 1'b0; send_ce = '0; ph_tmp = '0; pd_tmp = '0; mask_tmp = '0; dc17 = '0;
    untrusted = 1'b0; prev_eq = 1'b0; adv = '0;

    // monitor cfg.active is set by set_cfg_reg just before the CFG csr_update (V:83-89)
    mon_active = cntr_en_tl_n;

    if (rst_n) begin
      // ================= TL writes seen by the scoreboard (address phase) ===================
      // Both are applied before this cycle's monitor sample.  They touch disjoint state, so
      // their relative order (v1: pwm_en first; v2: cfg first) does not matter.
      if (cntr_en_tl && !cntr_en_tl_q) begin                     // CFG write, S:177-199
        if (!pc_en_q) begin                                      // S:182
          pc_cd_n  = clk_div;                                    // S:183 (27-bit field)
          pc_res_n = dc_resn;                                    // S:184
        end
        pc_en_n    = 1'b1;                                       // S:188
        s_fa_n     = 1'b1;                                       // S:189
        s_sync_n   = 1'b0;                                       // S:192
        s_prev_v_n = 1'b0;                                       // S:193-195
      end
      if (en_tl && !en_tl_q) begin                               // PWM_EN=1 write, S:158-175
        if (!s_chen_n) begin                                     // S:162
          s_bcnt_n = {16'd0, blink_x};                           // S:165
          s_bst_n  = 1'b0;                                       // S:166
          s_idc_n  = {1'b0, A};                                  // S:167
        end
        s_chen_n = 1'b1;                                         // S:160
        s_ign_n  = SETTLE[2:0];                                  // S:171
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
            dc17 = s_bst_n ? {1'b0, B} : {1'b0, A};        // S:532
          end else begin
            dc17 = s_idc_n;                                      // S:542
            if (!(A > B)) begin                                  // LargeB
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
          dc17 = {1'b0, A};                                      // S:576
        end
        e_per   = mul_cdp1(32'd1 << ({28'd0, pc_res_n} + 32'd1), pc_cd_n);           // S:579-580
        e_act   = mul_cdp1({16'd0, dc17[15:0]} >> (5'd15 - {1'b0, pc_res_n}), pc_cd_n); // S:584
        e_inact = e_per - e_act;                                 // S:585
        e_dc    = get_dc(e_act, e_per);                          // S:592
        if (s_fa_n && (e_act == 32'd0)) begin                    // S:596
          e_phase = PHASE_UNKNOWN;
        end else begin
          s_fa_n   = 1'b0;                                       // S:599
          mask_tmp = ~((32'd1 << (4'd15 - pc_res_n)) - 32'd1);   // S:603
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
      en_tl_q        <= 1'b0;
      cntr_en_tl_q   <= 1'b0;
      // scoreboard after reset branch + TL writes
      s_bst_q  <= 1'b0;
      // scoreboard DECLARATION values (S:31-51); the reset branch S:410-431 never runs
      s_bcnt_q <= 32'd0;           // S:45
      s_idc_q  <= 17'd0;           // S:48
      s_chen_q <= 1'b0;            // S:35
      pc_cd_q  <= 16'd0;           // S:34 phase_cfg = '0
      pc_res_q <= 4'd0;
      pc_en_q  <= 1'b0;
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
      m_mon_q <= m_mon_n; m_prev_q <= m_prev_n;
      en_tl_q <= en_tl_n; cntr_en_tl_q <= cntr_en_tl_n;
      s_bst_q <= s_bst_n; s_bcnt_q <= s_bcnt_n; s_ign_q <= s_ign_n; s_idc_q <= s_idc_n;
      s_sync_q <= s_sync_n; s_fa_q <= s_fa_n; s_prev_v_q <= s_prev_v_n;
      s_prev_per_q <= s_prev_per_n; s_prev_act_q <= s_prev_act_n;
      s_prev_inact_q <= s_prev_inact_n; s_prev_phase_q <= s_prev_phase_n;
      s_prev_dc_q <= s_prev_dc_n; s_prev_inv_q <= s_prev_inv_n;
      err_q <= err_n; ncmp_q <= ncmp_n; nign_q <= nign_n;
      s_chen_q <= s_chen_n; pc_cd_q <= pc_cd_n; pc_res_q <= pc_res_n; pc_en_q <= pc_en_n;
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

  logic unused;
  assign unused = ^{en, cntr_en};

endmodule

`default_nettype wire
