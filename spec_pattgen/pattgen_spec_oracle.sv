// pattgen_spec_oracle: documentation-derived specification oracle for OpenTitan PATTGEN channel 0.
//
// Sources: artifacts/opentitan_pattgen/{master,earlgrey_1.0.0}/{README.md, doc/*.md,
// data/pattgen.hjson} and harness/pattgen/INTERFACE.md (ports, scenario, sampling convention).
// Requirements: spec_pattgen/requirements.md (req_viol[i] <=> REQ-(i+1)); silent defaults:
// spec_pattgen/silent_defaults.md (silent_id[i] <=> S-(i+1)); readings: spec_pattgen/ambiguities.md.
//
// 1. Verdict layers.
//    1.1 spec_viol / req_viol: the observed pins or intr_done contradict EVERY admissible reading.
//        The start latency (enable -> first active cycle) is tracked as NH = LAT_MAX-LAT_MIN+1
//        parallel hypotheses; a hypothesis dies when a pin leaves its admissible set. Inactive
//        levels on which the documentation is inconsistent are value sets inside each hypothesis.
//        spec_viol is raised when no hypothesis is alive. Both outputs are sticky; req_viol is
//        latched in the first violating cycle.
//    1.2 silent_viol / silent_id: deviation from the default reading (latency LAT_DEF, register
//        inactive levels, disable latency DIS_DEF, done in the first END cycle) without a
//        specification violation. Sticky; silent_viol = |silent_id.
//    1.3 exp_pcl / exp_pda / exp_valid: combinational for the current cycle; exp_valid = both
//        pins are determined under all hypotheses still alive.
// 2. Sampling (INTERFACE.md section 3): inputs hold trace line t during cycle t; the verdict for
//    cycle t is registered at the rising edge that ends cycle t.
// 3. intr_done is never used as a time reference; it does not influence any hypothesis.
// 4. Constraints: 1 <= LAT_MAX, 0 <= LAT_MIN <= LAT_DEF <= LAT_MAX, 0 <= DIS_DEF <= DIS_MAX.
`default_nettype none

module pattgen_spec_oracle #(
  parameter int DOC_VERSION = 0,     // 0: master documentation; 1: earlgrey_1.0.0 documentation
  parameter int LAT_MIN     = 0,     // REQ-10: admissible start latency range (A-01)
  parameter int LAT_MAX     = 3,
  parameter int LAT_DEF     = 1,     // S-01: default start latency
  parameter int DIS_MAX     = 3,     // REQ-12: cycles after enable falls that are don't-care (A-08)
  parameter int DIS_DEF     = 1,     // S-05: default disable latency
  parameter int SETTLE      = 2,     // A-09: trace lines 0..SETTLE-1 are don't-care while inactive
  parameter bit DONE_EARLY  = 1'b1,  // A-10: intr_done admitted in the last active cycle
  parameter int DONE_MAX    = 8,     // REQ-14 deadline after the latest END start; 0: not checked
  parameter int PREDIV_W    = 8      // width of the divider model; larger prediv => no verdict
) (
  input  logic        clk,
  input  logic        rst_n,
  // static configuration
  input  logic [31:0] prediv,
  input  logic [5:0]  len,
  input  logic [9:0]  reps,
  input  logic [63:0] data,
  input  logic        polarity,
  input  logic        inact_pcl,
  input  logic        inact_pda,
  // dynamic
  input  logic        enable,
  input  logic        intr_done,
  input  logic        pcl,
  input  logic        pda,
  // oracle outputs
  output logic        spec_viol,
  output logic [13:0] req_viol,
  output logic        silent_viol,
  output logic [7:0]  silent_id,
  output logic        exp_pcl,
  output logic        exp_pda,
  output logic        exp_valid
);

  localparam int NR  = 14;
  localparam int NSI = 8;
  localparam int NH  = LAT_MAX - LAT_MIN + 1;
  localparam int JD  = LAT_DEF - LAT_MIN;
  localparam int TWD = 7;                         // tuple: {wrap, first, okd, pda, pcl, ph[1:0]}
  localparam bit EG  = (DOC_VERSION != 0);

  localparam logic [1:0] PH_IDLE = 2'd0, PH_ACT = 2'd1, PH_END = 2'd2;

  localparam logic [NR-1:0] R01 = 14'h0001, R02 = 14'h0002, R03 = 14'h0004, R04 = 14'h0008,
                            R05 = 14'h0010, R06 = 14'h0020, R07 = 14'h0040, R08 = 14'h0080,
                            R09 = 14'h0100, R10 = 14'h0200, R11 = 14'h0400, R12 = 14'h0800,
                            R13 = 14'h1000, R14 = 14'h2000;
  localparam logic [NSI-1:0] S01 = 8'h01, S02 = 8'h02, S03 = 8'h04, S04 = 8'h08,
                             S05 = 8'h10, S06 = 8'h20, S07 = 8'h40, S08 = 8'h80;

  localparam int TW = $clog2(SETTLE + 2);
  localparam int FW = $clog2(DIS_MAX + 2);
  localparam int DW = (DONE_MAX > 0) ? $clog2(DONE_MAX + 1) : 1;
  localparam logic [TW-1:0] SETTLE1_C = TW'(SETTLE + 1);
  localparam logic [FW-1:0] DISMAX1_C = FW'(DIS_MAX + 1);
  localparam logic [DW-1:0] DONEMAX_C = DW'(DONE_MAX);

  // =============================================================================================
  // 1. Enable events and windows
  // =============================================================================================
  logic          en_prev_q, en_seen_q, fell_q, excl_q;
  logic [FW-1:0] fa_q;       // cycles since enable fell, saturating at DIS_MAX+1
  logic [TW-1:0] t_q;        // trace line number, saturating at SETTLE+1
  logic          falling, fell_now, excl_now, en_seen_now;
  logic [FW-1:0] fa;
  logic          settled, settled2, in_win, post_stab, def_cont, unsupp;

  assign falling     = en_prev_q & ~enable;
  assign fell_now    = fell_q | falling;
  assign excl_now    = excl_q | (fell_q & enable);          // X-02: re-enable is outside the scenario
  assign en_seen_now = en_seen_q | enable;
  assign fa          = fell_q ? fa_q : '0;
  assign settled2    = (t_q == SETTLE1_C);
  assign post_stab   = fell_now & (fa == DISMAX1_C);

  if (SETTLE > 0) begin : g_settle
    assign settled = (t_q >= TW'(SETTLE));
  end else begin : g_nosettle
    assign settled = 1'b1;
  end
  if (DIS_MAX > 0) begin : g_win
    assign in_win = fell_now & (fa < FW'(DIS_MAX));
  end else begin : g_nowin
    assign in_win = 1'b0;
  end
  if (DIS_DEF > 0) begin : g_defc
    assign def_cont = (fa < FW'(DIS_DEF));
  end else begin : g_nodefc
    assign def_cont = 1'b0;
  end
  if (PREDIV_W < 32) begin : g_unsupp
    assign unsupp = |prediv[31:PREDIV_W];
  end else begin : g_supp
    assign unsupp = 1'b0;
  end

  // =============================================================================================
  // 2. Reference pattern at start latency 0 (REQ-01..REQ-07, REQ-11)
  //    The reference keeps running through the disable window so that a late-disable reading can
  //    complete the pattern (used for REQ-13 only; pins are don't-care in that window).
  // =============================================================================================
  logic [PREDIV_W-1:0] clk_q;     // position inside the half period
  logic                pint_q;    // internal clock (pcl before polarity)
  logic [5:0]          bit_q;
  logic [9:0]          rep_q;
  logic                fin_q;     // all repetitions sent
  logic                run, half_end, last_bit, last_rep, last_cyc;
  logic [1:0]          ph0;
  logic [TWD-1:0]      x0;

  assign run      = enable | in_win;
  assign half_end = (clk_q == prediv[PREDIV_W-1:0]);
  assign last_bit = (bit_q == len);
  assign last_rep = (rep_q == reps);
  assign last_cyc = run & ~fin_q & half_end & pint_q & last_bit & last_rep;
  assign ph0      = !run ? PH_IDLE : (fin_q ? PH_END : PH_ACT);
  assign x0 = {(ph0 == PH_ACT) & (bit_q == 6'd0) & (rep_q != 10'd0),   // wrap
               (ph0 == PH_ACT) & (bit_q == 6'd0) & (rep_q == 10'd0),   // first bit of the pattern
               (ph0 == PH_END) | (DONE_EARLY & last_cyc),              // done admitted
               data[bit_q],                                            // REQ-04
               pint_q ^ polarity,                                      // REQ-02
               ph0};

  always_ff @(posedge clk) begin
    if (!rst_n || !run) begin
      clk_q  <= '0;
      pint_q <= 1'b0;
      bit_q  <= 6'd0;
      rep_q  <= 10'd0;
      fin_q  <= 1'b0;
    end else if (!fin_q) begin
      if (half_end) begin
        clk_q  <= '0;                                // REQ-01
        pint_q <= ~pint_q;
        if (pint_q) begin                            // falling edge of the internal clock: REQ-03
          if (last_bit) begin
            bit_q <= 6'd0;                           // REQ-05
            if (last_rep) fin_q <= 1'b1;             // REQ-06, REQ-07
            else          rep_q <= rep_q + 10'd1;
          end else begin
            bit_q <= bit_q + 6'd1;
          end
        end
      end else begin
        clk_q <= clk_q + 1'b1;
      end
    end
  end

  // =============================================================================================
  // 3. Delay line: stage i holds the reference tuple of cycle t-i
  // =============================================================================================
  logic [TWD*LAT_MAX-1:0]     dly_q;
  logic [1:0]                 lastph_q;
  logic [TWD*(LAT_MAX+1)-1:0] stg;
  assign stg = {dly_q, x0};

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      dly_q    <= '0;
      lastph_q <= PH_IDLE;
    end else begin
      dly_q    <= stg[TWD*LAT_MAX-1:0];
      lastph_q <= stg[TWD*LAT_MAX +: 2];
    end
  end

  // =============================================================================================
  // 4. Admissible inactive levels (REQ-07, REQ-08; A-03, A-04, A-05)
  // =============================================================================================
  logic ip0, ip1, id0, id1, ep0, ep1;
  assign ip0 = ~inact_pcl | ~polarity;              // disabled pcl in {inact_pcl, polarity}
  assign ip1 =  inact_pcl |  polarity;
  assign id0 = ~inact_pda | EG;                     // inactive pda: inact_pda (earlgrey: or 0)
  assign id1 =  inact_pda;
  assign ep0 = ~inact_pcl | (EG & ~polarity);       // END pcl: inact_pcl (earlgrey: or polarity)
  assign ep1 =  inact_pcl | (EG &  polarity);

  logic pcl_prev_q, pda_prev_q;

  // returns {cause[NR-1:0], ok, d1, d0, p1, p0}
  function automatic logic [NR+4:0] hyp_eval(
      input logic [1:0] ph, input logic e_pcl, input logic e_pda, input logic first,
      input logic wrap, input logic [1:0] pph,
      input logic pcl_i, input logic pda_i, input logic pclp, input logic pdap,
      input logic ip0_i, input logic ip1_i, input logic id0_i, input logic id1_i,
      input logic ep0_i, input logic ep1_i,
      input logic settled_i, input logic settled2_i, input logic seen_i);
    logic p0, p1, d0, d1, ok, lvl, pm, dm;
    logic [NR-1:0] c;
    c = '0;
    if (ph == PH_ACT) begin
      p1 = e_pcl; p0 = ~e_pcl;
      d1 = e_pda; d0 = ~e_pda;
      lvl = 1'b1;
    end else if (ph == PH_END) begin
      p0 = ep0_i; p1 = ep1_i; d0 = id0_i; d1 = id1_i;
      lvl = (pcl_i ? ep1_i : ep0_i) & (pda_i ? id1_i : id0_i);
      if (pph == PH_END) begin                       // REQ-09
        p0 = p0 & ~pclp; p1 = p1 & pclp;
        d0 = d0 & ~pdap; d1 = d1 & pdap;
      end
    end else begin
      lvl = (pcl_i ? ip1_i : ip0_i) & (pda_i ? id1_i : id0_i);
      if (!settled_i) begin
        p0 = 1'b1; p1 = 1'b1; d0 = 1'b1; d1 = 1'b1;
      end else begin
        p0 = ip0_i; p1 = ip1_i; d0 = id0_i; d1 = id1_i;
        if ((pph == PH_IDLE) && settled2_i) begin    // REQ-09
          p0 = p0 & ~pclp; p1 = p1 & pclp;
          d0 = d0 & ~pdap; d1 = d1 & pdap;
        end
      end
    end
    ok = (pcl_i ? p1 : p0) & (pda_i ? d1 : d0);
    pm = (pcl_i != e_pcl);
    dm = (pda_i != e_pda);
    if (ph == PH_ACT) begin
      if (pm) c = c | R01 | R02 | (first ? R10 : '0);
      if (dm) c = c | (first ? (R04 | R10 | R11) : (wrap ? (R05 | R06) : (R03 | R04)));
    end else if (ph == PH_END) begin
      c = lvl ? R09 : R07;
    end else begin
      if (seen_i) c = R10 | (lvl ? R09 : '0);
      else        c = lvl ? R09 : R08;
    end
    hyp_eval = {c, ok, d1, d0, p1, p0};
  endfunction

  logic [NH-1:0]    h_ok, h_p0, h_p1, h_d0, h_d1, h_okd;
  logic [NH*NR-1:0] h_cause;

  for (genvar j = 0; j < NH; j++) begin : g_hyp
    localparam int ST = LAT_MIN + j;
    logic [TWD-1:0] tp;
    logic [1:0]     pph;
    logic [NR+4:0]  r;
    assign tp = stg[TWD*ST +: TWD];
    if (ST + 1 <= LAT_MAX) begin : g_pp
      assign pph = stg[TWD*(ST+1) +: 2];
    end else begin : g_pl
      assign pph = lastph_q;
    end
    assign r = hyp_eval(tp[1:0], tp[2], tp[3], tp[5], tp[6], pph, pcl, pda, pcl_prev_q, pda_prev_q, ip0, ip1, id0, id1, ep0, ep1,
                        settled, settled2, en_seen_now);
    assign h_p0[j]  = r[0];
    assign h_p1[j]  = r[1];
    assign h_d0[j]  = r[2];
    assign h_d1[j]  = r[3];
    assign h_ok[j]  = r[4];
    assign h_cause[NR*j +: NR] = r[NR+4:5];
    assign h_okd[j] = tp[4];
  end

  // =============================================================================================
  // 5. Specification layer
  // =============================================================================================
  logic [NH-1:0] alive_q, alive_n;
  logic          viol_q, allow_q, seen_q;
  logic [DW-1:0] dl_q;
  logic [NR-1:0] req_q, cause;
  logic [NSI-1:0] sid_q, sid_now;
  logic          active, pin_viol, up0, up1, ud0, ud1;
  logic          gp0, gp1, gd0, gd1, glvl;
  logic          allow_now, early, late, cnt_end, viol_now;
  logic [1:0]     t_last;
  logic [3:0]     t_def;

  assign active = ~viol_q & ~excl_now & ~unsupp;
  assign t_last = stg[TWD*LAT_MAX +: 2];
  assign t_def  = stg[TWD*LAT_DEF +: 4];

  always_comb begin
    alive_n  = alive_q;
    pin_viol = 1'b0;
    cause    = '0;
    gp0 = ip0; gp1 = ip1; gd0 = id0; gd1 = id1;
    if (post_stab) begin                              // REQ-09 after the disable window
      gp0 = gp0 & ~pcl_prev_q; gp1 = gp1 & pcl_prev_q;
      gd0 = gd0 & ~pda_prev_q; gd1 = gd1 & pda_prev_q;
    end
    glvl = (pcl ? ip1 : ip0) & (pda ? id1 : id0);
    up0 = 1'b1; up1 = 1'b1; ud0 = 1'b1; ud1 = 1'b1;
    if (!fell_now) begin
      alive_n  = alive_q & h_ok;
      pin_viol = (alive_n == '0);
      for (int j = 0; j < NH; j++) begin
        if (alive_q[j]) cause = cause | h_cause[NR*j +: NR];
      end
      up0 = |(alive_q & h_p0); up1 = |(alive_q & h_p1);
      ud0 = |(alive_q & h_d0); ud1 = |(alive_q & h_d1);
    end else if (!in_win) begin                       // REQ-12
      pin_viol = ~((pcl ? gp1 : gp0) & (pda ? gd1 : gd0));
      cause    = glvl ? R09 : R12;
      up0 = gp0; up1 = gp1; ud0 = gd0; ud1 = gd1;
    end
  end

  // intr_done (REQ-13, REQ-14)
  assign allow_now = allow_q | (|(alive_n & h_okd));
  assign early     = intr_done & ~allow_now;
  assign cnt_end   = (t_last == PH_END) & ~fell_now;
  if (DONE_MAX > 0) begin : g_late
    assign late = cnt_end & (dl_q == DONEMAX_C) & ~(seen_q | intr_done);
  end else begin : g_nolate
    assign late = 1'b0;
  end
  assign viol_now = active & (pin_viol | early | late);

  // =============================================================================================
  // 6. Silent layer: default reading
  // =============================================================================================
  logic [1:0] d_ph;
  logic       d_pcl, d_pda, pm_d, dm_d, def_alive, def_end;
  assign d_ph  = (!fell_now || def_cont) ? t_def[1:0] : PH_IDLE;
  assign d_pcl = (d_ph == PH_ACT) ? t_def[2] : inact_pcl;
  assign d_pda = (d_ph == PH_ACT) ? t_def[3] : inact_pda;
  assign def_alive = alive_n[JD];
  assign def_end   = (t_def[1:0] == PH_END);
  assign pm_d  = (pcl != d_pcl);
  assign dm_d  = (pda != d_pda);

  always_comb begin
    sid_now = '0;
    if (pm_d || dm_d) begin
      if (fell_now) begin
        if (in_win) sid_now = sid_now | S05;
        else        sid_now = sid_now | (pm_d ? S02 : '0) | (dm_d ? S03 : '0);
      end else if (!def_alive) begin
        sid_now = sid_now | S01;
      end else if (d_ph == PH_END) begin
        sid_now = sid_now | (pm_d ? S04 : '0) | (dm_d ? S03 : '0);
      end else if (!settled) begin
        sid_now = sid_now | S08;
      end else begin
        sid_now = sid_now | (pm_d ? S02 : '0) | (dm_d ? S03 : '0);
      end
    end
    if (!fell_now && (intr_done != def_end)) sid_now = sid_now | S06;
    if (seen_q && !intr_done) sid_now = sid_now | S07;
  end

  // =============================================================================================
  // 7. State
  // =============================================================================================
  always_ff @(posedge clk) begin
    if (!rst_n) begin
      en_prev_q  <= 1'b0;
      en_seen_q  <= 1'b0;
      fell_q     <= 1'b0;
      excl_q     <= 1'b0;
      fa_q       <= '0;
      t_q        <= '0;
      pcl_prev_q <= 1'b0;
      pda_prev_q <= 1'b0;
      alive_q    <= '1;
      viol_q     <= 1'b0;
      allow_q    <= 1'b0;
      seen_q     <= 1'b0;
      dl_q       <= '0;
      req_q      <= '0;
      sid_q      <= '0;
    end else begin
      en_prev_q  <= enable;
      en_seen_q  <= en_seen_now;
      fell_q     <= fell_now;
      excl_q     <= excl_now;
      if (fell_now && (fa != DISMAX1_C)) fa_q <= fa + 1'b1;
      if (t_q != SETTLE1_C) t_q <= t_q + 1'b1;
      pcl_prev_q <= pcl;
      pda_prev_q <= pda;
      if (active) begin
        alive_q <= alive_n;
        allow_q <= allow_now;
        seen_q  <= seen_q | intr_done;
        if (cnt_end && (dl_q != DONEMAX_C)) dl_q <= dl_q + 1'b1;
        if (viol_now) begin
          viol_q <= 1'b1;
          req_q  <= (pin_viol ? cause : '0) | (early ? R13 : '0) | (late ? R14 : '0);
        end else begin
          sid_q <= sid_q | sid_now;
        end
      end
    end
  end

  // =============================================================================================
  // 8. Outputs
  // =============================================================================================
  assign spec_viol   = viol_q;
  assign req_viol    = req_q;
  assign silent_id   = sid_q;
  assign silent_viol = |sid_q;
  assign exp_valid   = active & (up0 ^ up1) & (ud0 ^ ud1);
  assign exp_pcl     = active & up1 & ~up0;
  assign exp_pda     = active & ud1 & ~ud0;

endmodule

`default_nettype wire
