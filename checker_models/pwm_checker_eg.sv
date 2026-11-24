// Synthesizable single-channel port of the OpenTitan PWM UVM checker, *earlgrey_1.0.0* version
// (lowRISC/opentitan 5f6c2406, the version studied by arXiv:2611.26588):
//   artifacts/opentitan_pwm/earlgrey_1.0.0/pwm_monitor/pwm_monitor.sv  (monitor, "M:")
//   artifacts/opentitan_pwm/earlgrey_1.0.0/pwm_monitor/pwm_item.sv     (item / compare, "I:")
//   artifacts/opentitan_pwm/earlgrey_1.0.0/dv/env/pwm_scoreboard.sv    (scoreboard, "S:")
//   artifacts/opentitan_pwm/earlgrey_1.0.0/dv/env/seq_lib/pwm_base_vseq.sv (monitor cfg, "V:")
//
// FIDELITY: behaviour reproduced as-is, including apparent defects.  chk_err is sticky and
// becomes 1 in the cycle where the scoreboard executes `uvm_error (S:251).  The UVM test would
// continue after a uvm_error; so does this model.
//
// Timing convention: as in pwm_checker_master.sv (inputs of a step == clocking-block samples of
// the posedge ending that step; outputs are combinational post-sample values).  NOTE: in the
// earlgrey tb the monitor interface is clocked by the TL bus clock (tb.sv:55), not clk_core; the
// single-clock harness models the case clk == clk_core (see FIDELITY.md).
//
// Scenarios v1/v2: DUTY_CYCLE, BLINK_PARAM, PWM_PARAM, INVERT static (written before the counter);
// CFG write processed at the rise of cntr_en_tl, PWM_EN=1 write at the rise of en_tl.
`default_nettype none

module pwm_checker_eg #(
  // 1: csr_update() skips the DUTY_CYCLE write when {B,A} equals the RAL reset value
  //    0x7fff7fff (csr_utils_pkg.sv:137), leaving the scoreboard's duty_cycle at its
  //    uninitialised value 0.  0: write always seen.
  parameter bit CSR_UPDATE_SKIP = 1'b1,
  parameter bit SMALL_ARITH = 1'b1,  // see pwm_checker_master.sv
  parameter bit DEBUG_DC = 1'b1      // compute (compare-redundant) duty_cycle debug fields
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
  input  logic        en_tl,        // rise: scoreboard processes PWM_EN=1 write; the sequence
                                    //   then sets monitor cfg.active (V:51-56)
  input  logic        cntr_en_tl,   // rise: scoreboard processes CFG write; the sequence then
                                    //   sets monitor cfg.resolution (V:27-35)
  input  logic        start_cntr,   // unused: the earlgrey monitor has no start_cntr (pwm_if.sv)
  input  logic        pwm,

  output logic        chk_err,
  output logic [31:0] n_compared,
  output logic [31:0] n_ignored,
  output logic        item_valid,
  output logic [31:0] item_period,
  output logic [31:0] item_active,
  output logic [31:0] item_inactive,
  output logic [31:0] item_phase,
  output logic [31:0] item_dc,
  output logic [31:0] exp_period,
  output logic [31:0] exp_active,
  output logic [31:0] exp_inactive,
  output logic [31:0] exp_phase,
  output logic [31:0] exp_dc,
  output logic        item_checked,   // input_item.compare() actually executed (S:250)
  output logic        item_match,
  output logic        cfg_oob
);

  localparam logic [1:0] SETTLE = 2'd2;   // S:24

  assign cfg_oob = SMALL_ARITH && (clk_div > 16'd3);

  // Effective scoreboard copies of the registers (S:160-185); PWM_PARAM/BLINK_PARAM skipped
  // writes are equal to the scoreboard's zero initial values, DUTY_CYCLE is not.
  logic        dc_skip;
  logic [15:0] A, B, X, Y;
  assign dc_skip = CSR_UPDATE_SKIP && (dc_a == 16'h7fff) && (dc_b == 16'h7fff);
  assign A = dc_skip ? 16'h0 : dc_a;
  assign B = dc_skip ? 16'h0 : dc_b;
  assign X = blink_x;
  assign Y = blink_y;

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

  // pwm_item::get_duty_cycle (I:40-45): int'(real(n)/real(period)*100).  Approximated by exact
  // rational round-half-up (debug only: duty_cycle is a function of fields that are compared).
  function automatic logic [31:0] get_dc(input logic inv, input logic [31:0] act,
                                         input logic [31:0] inact, input logic [31:0] per);
    logic [47:0] num;
    if (!DEBUG_DC || per == 32'd0) get_dc = 32'd0;
    else begin
      num = {16'd0, (inv ? inact : act)} * 48'd200 + {16'd0, per};
      get_dc = 32'(num / ({16'd0, per} << 1));
    end
  endfunction

  // phase formula shared by M:59-61 and S:436,444:
  //   ((period / 2**(r+1)) * 2**(16-(r-1))) % 65536   (period >= 0 assumed for the monitor's int)
  function automatic logic [31:0] phase_of(input logic [31:0] per, input logic [3:0] r);
    logic [31:0] t;
    t = (per >> ({28'd0, r} + 32'd1)) << (32'd17 - {28'd0, r});
    phase_of = {16'd0, t[15:0]};
  endfunction

  // ---------------- state ----------------
  // monitor (M:27-28)
  logic [31:0] m_cnt_q, m_act_q;
  logic        m_prev_q, en_tl_q, cntr_en_tl_q;
  // scoreboard (S:28-43)
  logic        s_bst_q;
  logic [31:0] s_bcnt_q;
  logic [1:0]  s_isp_q;   // ignore_start_pulse, saturating at 0 (only ==1/==2 tested)
  logic [1:0]  s_isc_q;   // ignore_state_change, saturating at 0 (only ==1/==2 tested)
  logic [31:0] s_sub_q;   // subcycle_cnt
  logic        s_idcnz_q; // initial_dc != 0 (only its truth value is used, S:313)
  logic [16:0] s_idc_q;
  logic [15:0] sb_cd_q;    // channel_cfg.ClkDiv ('0 until the CFG write, S:29)
  logic [3:0]  sb_res_q;   // channel_cfg.DcResn
  logic [3:0]  mon_res_q;  // monitor cfg.resolution (0 until set_cfg_reg, eM cfg :11)
  logic        err_q;
  logic [31:0] ncmp_q, nign_q;

  logic [31:0] m_cnt_n, m_act_n;
  logic        m_prev_n, en_tl_n, cntr_en_tl_n;
  logic        s_bst_n;
  logic [31:0] s_bcnt_n;
  logic [1:0]  s_isp_n, s_isc_n;
  logic [31:0] s_sub_n;
  logic        s_idcnz_n;
  logic [16:0] s_idc_n;
  logic [15:0] sb_cd_n;
  logic [3:0]  sb_res_n, mon_res_n;
  logic        err_n;
  logic [31:0] ncmp_n, nign_n;

  logic        mon_active, iv, chk, mt, la;
  logic [31:0] i_per, i_act, i_inact, i_phase, i_dc;
  logic [31:0] e_per, e_act, e_inact, e_phase, e_dc;
  logic [31:0] xp1, ovf_tmp;

  always_comb begin
    m_cnt_n = m_cnt_q; m_act_n = m_act_q; m_prev_n = m_prev_q;
    en_tl_n = en_tl_q | en_tl; cntr_en_tl_n = cntr_en_tl_q | cntr_en_tl;
    s_bst_n = s_bst_q; s_bcnt_n = s_bcnt_q; s_isp_n = s_isp_q; s_isc_n = s_isc_q;
    s_sub_n = s_sub_q; s_idcnz_n = s_idcnz_q; s_idc_n = s_idc_q;
    err_n = err_q; ncmp_n = ncmp_q; nign_n = nign_q;
    sb_cd_n = sb_cd_q; sb_res_n = sb_res_q; mon_res_n = mon_res_q;
    iv = 1'b0; chk = 1'b0; mt = 1'b0;
    i_per = '0; i_act = '0; i_inact = '0; i_phase = '0; i_dc = '0;
    e_per = '0; e_act = '0; e_inact = '0; e_phase = '0; e_dc = '0;
    xp1 = {16'd0, X} + 32'd1;
    ovf_tmp = '0;
    la = (A > B);   // dc_mod == LargeA (S:280)

    mon_active = en_tl_n;   // cfg.active <- PWM_EN bit (V:54); the only use of PWM_EN besides S:110-113

    if (rst_n) begin
      // ================= TL writes (applied before this cycle's monitor sample) ============
      if (cntr_en_tl && !cntr_en_tl_q) begin                     // CFG write S:125-132
        sb_cd_n   = clk_div;
        sb_res_n  = dc_resn;
        mon_res_n = dc_resn;                                     // V:32-34
      end
      if (en_tl && !en_tl_q) begin                               // PWM_EN=1 write S:106-123
        s_bst_n = 1'b0;                                          // S:110-113 (channel_en is
      end                                                        //  never read by the predictor)

      // ================= monitor (M:31-66) =================
      if (!mon_active) begin                                     // M:32-36
        m_cnt_n = 32'd0;
        m_act_n = 32'd0;
      end else begin
        m_cnt_n = m_cnt_n + 32'd1;                               // M:39
        if (pwm != m_prev_n) begin                               // M:40
          m_prev_n = pwm;
          if (pwm == invert) begin
            m_act_n = m_cnt_n;                                   // M:46
          end else begin                                         // M:48-62
            iv      = 1'b1;
            i_act   = m_act_n;
            i_inact = m_cnt_n;
            i_per   = m_cnt_n + m_act_n;
            i_dc    = get_dc(invert, i_act, i_inact, i_per);
            i_phase = phase_of(i_per, mon_res_n);                // cfg.resolution (V:32-34)
          end
          m_cnt_n = 32'd0;                                       // M:64
        end
      end

      // ================= scoreboard (S:228-268) =================
      if (iv) begin
        // ---- generate_exp_item (S:271-446) ----
        if (blink_en) begin
          if (!htbt_en) begin
            if (s_bcnt_n == 32'd0) begin                         // S:289
              if (s_bst_n) begin
                s_bst_n = 1'b0; s_bcnt_n = {16'd0, X}; s_idc_n = {1'b0, A};
              end else begin
                s_bst_n = 1'b1; s_bcnt_n = {16'd0, Y}; s_idc_n = {1'b0, B};
              end
              s_isc_n = SETTLE;                                  // S:299
            end else begin
              s_idc_n  = s_bst_n ? {1'b0, B} : {1'b0, A};        // S:301
              s_bcnt_n = s_bcnt_n - 32'd1;                       // S:303
            end
          end else begin
            if (!s_bst_n) begin                                  // CycleA S:311-351
              s_idc_n = s_idcnz_n ? s_idc_n : {1'b0, A};         // S:313
              if (s_sub_n == xp1) begin                          // S:315
                s_idc_n = la ? (s_idc_n - ({1'b0, Y} + 17'd1)) : (s_idc_n + ({1'b0, Y} + 17'd1));
                s_sub_n = 32'd1;
                s_isc_n = SETTLE;
                s_idcnz_n = 1'b1;                                // initial_dc++
              end else begin
                s_sub_n = s_sub_n + 32'd1;
                s_idcnz_n = 1'b1;
              end
              if (la) begin
                if (s_idc_n <= {1'b0, B}) begin                  // S:332
                  s_bst_n = 1'b1; s_sub_n = 32'd1; s_isc_n = SETTLE; s_idcnz_n = 1'b0;
                end
              end else begin
                if (s_idc_n >= {1'b0, B}) begin                  // S:340
                  s_bst_n = 1'b1; s_isc_n = SETTLE; s_sub_n = 32'd1; s_idcnz_n = 1'b0;
                end
              end
            end else begin                                       // CycleB S:352-385
              if (s_sub_n == xp1) begin
                s_idc_n = (!la) ? (s_idc_n - ({1'b0, Y} + 17'd1)) : (s_idc_n + ({1'b0, Y} + 17'd1));
                s_sub_n = 32'd1;
                s_isc_n = SETTLE;
                s_idcnz_n = 1'b1;
              end else begin
                s_sub_n = s_sub_n + 32'd1;
                s_idcnz_n = 1'b1;
              end
              if (!la) begin
                if (s_idc_n <= {1'b0, A}) begin                  // S:366
                  s_bst_n = 1'b0; s_isc_n = SETTLE; s_sub_n = 32'd1; s_idcnz_n = 1'b0;
                end
              end else begin
                if (s_idc_n >= {1'b0, A}) begin                  // S:374
                  s_bst_n = 1'b0; s_isc_n = SETTLE; s_sub_n = 32'd1; s_idcnz_n = 1'b0;
                end
              end
            end
          end
        end else begin
          s_idc_n = {1'b0, A};                                   // S:396
        end
        if (s_sub_n == xp1) s_isc_n = SETTLE;                    // S:397-399

        if (s_idc_n[16] && (B > A)) begin                        // S:402-417 overflow
          s_idc_n[15:0] = 16'hFFFF;
          s_idcnz_n = 1'b1;                                      // initial_dc = LocalCount
          if (s_sub_n == xp1) begin
            ovf_tmp = {16'd0, A} + 32'd1 +
                      ((32'h0000_FFFF - {16'd0, A}) / ({16'd0, Y} + 32'd1)) * {16'd0, Y};
            s_idc_n[15:0] = ovf_tmp[15:0];
            s_idc_n[16]   = 1'b0;
            s_sub_n       = 32'd1;
          end
          s_bst_n = 1'b0;
        end
        if (s_idc_n[16] && (B < A)) begin                        // S:419-427 underflow
          s_idc_n     = s_idc_n + {1'b0, Y} + 17'd1;
          s_idc_n[16] = 1'b0;
          s_sub_n     = 32'd1;
          s_bst_n     = 1'b1;
        end

        e_per   = mul_cdp1(32'd1 << ({28'd0, sb_res_n} + 32'd1), sb_cd_n);           // S:429-430
        e_act   = mul_cdp1({16'd0, s_idc_n[15:0]} >> (5'd15 - {1'b0, sb_res_n}), sb_cd_n); // S:431
        e_inact = e_per - e_act;                                 // S:433
        e_dc    = get_dc(invert, e_act, e_inact, e_per);         // S:443
        e_phase = phase_of(e_per, sb_res_n);                     // S:436,444

        // compare: all 7 UVM_DEFAULT fields (I:15-23); monitor_id 0 == 0
        mt = (i_per == e_per) && (i_dc == e_dc) && (i_act == e_act) && (i_inact == e_inact) &&
             (i_phase == e_phase);

        // ---- compare_trans (S:238-267) ----
        if (s_isp_n == 2'd2 || s_isp_n == 2'd1) begin            // S:238-240
          nign_n = nign_n + 32'd1;
        end else begin
          if (!(s_isc_n == 2'd2 || s_isc_n == 2'd1)) begin       // S:246
            if ((e_act != 32'd0) && (e_inact != 32'd0) && (i_per == e_per)) begin  // S:248-249
              chk    = 1'b1;
              ncmp_n = ncmp_n + 32'd1;
              if (!mt) err_n = 1'b1;                             // S:251 uvm_error
            end else begin
              nign_n = nign_n + 32'd1;
            end
          end else begin
            nign_n = nign_n + 32'd1;
          end
          if (s_isc_n != 2'd0) s_isc_n = s_isc_n - 2'd1;        // S:265 (saturating)
        end
        if (s_isp_n != 2'd0) s_isp_n = s_isp_n - 2'd1;          // S:267 (saturating)
      end
    end
  end

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      m_cnt_q  <= 32'd0;
      m_act_q  <= 32'd0;
      m_prev_q <= 1'b0;                                          // M:28
      en_tl_q <= 1'b0; cntr_en_tl_q <= 1'b0;
      // scoreboard declaration values (S:28-43) + the static writes before the counter
      // (blink_param: blink_cnt = X, S:184; register copies are combinational above).  CFG and
      // PWM_EN writes are applied at the rise of cntr_en_tl / en_tl.
      s_bst_q   <= 1'b0;
      s_bcnt_q  <= {16'd0, blink_x};
      s_isp_q   <= 2'd2;
      s_isc_q   <= 2'd0;
      s_sub_q   <= 32'd1;
      s_idcnz_q <= 1'b0;
      s_idc_q   <= 17'd0;
      sb_cd_q <= 16'd0; sb_res_q <= 4'd0; mon_res_q <= 4'd0;
      err_q  <= 1'b0;
      ncmp_q <= '0;
      nign_q <= '0;
    end else begin
      m_cnt_q <= m_cnt_n; m_act_q <= m_act_n; m_prev_q <= m_prev_n;
      en_tl_q <= en_tl_n; cntr_en_tl_q <= cntr_en_tl_n;
      s_bst_q <= s_bst_n; s_bcnt_q <= s_bcnt_n; s_isp_q <= s_isp_n; s_isc_q <= s_isc_n;
      s_sub_q <= s_sub_n; s_idcnz_q <= s_idcnz_n; s_idc_q <= s_idc_n;
      err_q <= err_n; ncmp_q <= ncmp_n; nign_q <= nign_n;
      sb_cd_q <= sb_cd_n; sb_res_q <= sb_res_n; mon_res_q <= mon_res_n;
    end
  end

  assign chk_err       = rst_n ? err_n  : err_q;
  assign n_compared    = rst_n ? ncmp_n : ncmp_q;
  assign n_ignored     = rst_n ? nign_n : nign_q;
  assign item_valid    = iv;
  assign item_period   = i_per;
  assign item_active   = i_act;
  assign item_inactive = i_inact;
  assign item_phase    = i_phase;
  assign item_dc       = i_dc;
  assign exp_period    = e_per;
  assign exp_active    = e_act;
  assign exp_inactive  = e_inact;
  assign exp_phase     = e_phase;
  assign exp_dc        = e_dc;
  assign item_checked  = chk;
  assign item_match    = mt;

  logic unused;
  assign unused = ^{start_cntr, phase_delay, en, cntr_en};

endmodule

`default_nettype wire
