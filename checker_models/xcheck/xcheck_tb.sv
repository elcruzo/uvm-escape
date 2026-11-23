// Cross-check testbench: drives pwm_checker_master and pwm_checker_eg with the same stimulus
// and prints every emitted item plus end-of-trace verdicts.  Stimulus file format (written by
// xcheck.py):  "T <11 config ints>" starts a trace, then "<cntr_en> <start_cntr> <pwm>" lines,
// "E" ends the trace.
`default_nettype none
module xcheck_tb;
  logic clk = 0, rst_n = 0;
  logic [15:0] clk_div, phase_delay, dc_a, dc_b, blink_x, blink_y;
  logic [3:0] dc_resn;
  logic en, invert, blink_en, htbt_en, cntr_en, start_cntr, pwm;
  `define OUTS(p) \
    logic p``chk_err, p``iv, p``chkd; logic [31:0] p``ncmp, p``nign, p``per, p``act, p``inact, \
      p``ph, p``dc, p``eper, p``eact, p``einact, p``eph, p``edc;
  `OUTS(m_)
  `OUTS(g_)
  `define CONN(p) .clk, .rst_n, .clk_div, .dc_resn, .en, .invert, .phase_delay, .blink_en, \
    .htbt_en, .dc_a, .dc_b, .blink_x, .blink_y, .cntr_en, .start_cntr, .pwm, \
    .chk_err(p``chk_err), .n_compared(p``ncmp), .n_ignored(p``nign), .item_valid(p``iv), \
    .item_period(p``per), .item_active(p``act), .item_inactive(p``inact), .item_phase(p``ph), \
    .item_dc(p``dc), .exp_period(p``eper), .exp_active(p``eact), .exp_inactive(p``einact), \
    .exp_phase(p``eph), .exp_dc(p``edc), .item_checked(p``chkd), .item_match()
  pwm_checker_master #(.ACTIVE_FROM_RESET(`AFR), .SMALL_ARITH(1)) um (`CONN(m_),
    .item_synced(), .sb_synchronized(), .cfg_oob());
  pwm_checker_eg #(.ACTIVE_FROM_RESET(`AFR), .SMALL_ARITH(1)) ug (`CONN(g_), .cfg_oob());

  integer lm0, lm1, lm2, lg0, lg1, lg2;
  integer fd, rc, k, a0, a1, a2, a3, a4, a5, a6, a7, a8, a9, a10, merr, gerr;
  string tag;
  initial begin
    string fn;
    if (!$value$plusargs("stim=%s", fn)) $fatal(1, "need +stim=");
    fd = $fopen(fn, "r");
    while (!$feof(fd)) begin
      rc = $fscanf(fd, "%s", tag);
      if (rc != 1) break;
      if (tag == "T") begin
        rc = $fscanf(fd, "%d %d %d %d %d %d %d %d %d %d %d", a0, a1, a2, a3, a4, a5, a6, a7, a8,
                     a9, a10);
        clk_div = a0[15:0]; dc_resn = a1[3:0]; en = a2[0]; invert = a3[0];
        phase_delay = a4[15:0]; blink_en = a5[0]; htbt_en = a6[0]; dc_a = a7[15:0];
        dc_b = a8[15:0]; blink_x = a9[15:0]; blink_y = a10[15:0];
        cntr_en = 0; start_cntr = 0; pwm = 0; rst_n = 0;
        #1 clk = 1; #1 clk = 0; #1 clk = 1; #1 clk = 0;
        rst_n = 1; k = 0; merr = -1; gerr = -1;
        lm0 = 0; lm1 = 0; lm2 = 0; lg0 = 0; lg1 = 0; lg2 = 0;
        $display("T");
      end else if (tag == "E") begin
        // values sampled during the last step (outputs are combinational on the inputs)
        $display("END M %0d %0d %0d %0d", lm0, lm1, lm2, merr);
        $display("END G %0d %0d %0d %0d", lg0, lg1, lg2, gerr);
      end else begin
        a0 = tag.atoi();
        rc = $fscanf(fd, "%d %d", a1, a2);
        cntr_en = a0[0]; start_cntr = a1[0]; pwm = a2[0];
        #1;
        if (m_iv) $display("M %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d", k, m_per, m_act,
                           m_inact, m_ph, m_dc, m_eper, m_eact, m_einact, m_eph, m_edc, m_chkd);
        if (g_iv) $display("G %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d", k, g_per, g_act,
                           g_inact, g_ph, g_dc, g_eper, g_eact, g_einact, g_eph, g_edc, g_chkd);
        lm0 = m_chk_err; lm1 = m_ncmp; lm2 = m_nign;
        lg0 = g_chk_err; lg1 = g_ncmp; lg2 = g_nign;
        if (m_chk_err && merr < 0) merr = k;
        if (g_chk_err && gerr < 0) gerr = k;
        clk = 1; #1 clk = 0;
        k = k + 1;
      end
    end
    $finish;
  end
endmodule
