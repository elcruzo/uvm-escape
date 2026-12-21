// pattgen_spec_oracle (revision 2): documentation-derived specification oracle for OpenTitan
// PATTGEN channel 0.
//
// Sources: artifacts/opentitan_pattgen/{master,earlgrey_1.0.0}/{README.md, doc/*.md,
// data/pattgen.hjson} and harness/pattgen/INTERFACE.md (ports, scenario, sampling convention).
// Requirements: spec_pattgen/requirements.md (req_viol[i] <=> REQ-(i+1)); silent defaults:
// spec_pattgen/silent_defaults.md (silent_id[i] <=> S-(i+1)); readings: spec_pattgen/ambiguities.md.
// Revision 2 applies spec_pattgen/AUDIT_01.md section 4: no undocumented bound reaches spec_viol.
//
// 1. Verdict layers.
//    1.1 spec_viol / req_viol: the observation contradicts EVERY admissible reading.
//        * Start latency L (enable -> first active cycle): NH = DEPTH - LAT_MIN + 1 slots, one
//          hypothesis each, starting as L = LAT_MIN..DEPTH (DEPTH = LAT_MAX + 2^PREDIV_W). With
//          LAT_OPEN, while the reading "not started yet" is alive (the pins in the REQ-08 sets in
//          every cycle since E), the start in a cycle after E+DEPTH takes the lowest dead slot, which
//          then follows its own reference generator (pattgen_spec_slot). A genuinely live start
//          (matching cycle t's pins) that finds no free slot is dropped; if every tracked slot then
//          dies (or intr_done rises while no tracked slot allows it), hyp_oob latches 1 and the
//          oracle stops judging (never silently accepts).
//        * Before enable: a pin may change once (configuration settling), must then be at an
//          admissible inactive level and stay there.
//        * Completion: END_MAX cycles after the last bit slot are don't-care; pda may lag the
//          pcl edge by PDA_LAG cycles.
//        * After a disable: don't-care until both pins are seen at an admissible inactive level,
//          then constant; a continued pattern followed by the inactive level is also admitted.
//        * intr_done: not before completion while enabled (REQ-13); no deadline unless
//          DONE_MAX > 0; persistence only if CHECK_STICKY.
//    1.2 silent_viol / silent_id: deviation from the default reading, without a specification
//        violation. Sticky; silent_viol = |silent_id.
//    1.3 STRICT = 1: the default reading is the only reading; its deviations set spec_viol.
//    1.4 exp_pcl / exp_pda / exp_valid: combinational for the current cycle; exp_valid = both
//        pins are determined under all readings still alive.
//    1.5 cfg_oob: prediv >= 2^PREDIV_W; no verdict is produced for this configuration.
//    1.6 hyp_oob: sticky; every tracked slot died (or intr_done rose early) after a genuinely live
//        start could not fit in NH slots; oracle freezes with exp_valid = 0 (never silently accepts).
// 2. Sampling (INTERFACE.md section 3): inputs hold trace line t during cycle t; the verdict for
//    cycle t is registered at the rising edge that ends cycle t. Verdicts are sticky.
// 3. intr_done is never used as a time reference; it does not influence any hypothesis.
// 4. Constraints: 0 <= LAT_MIN <= LAT_DEF <= LAT_MAX, LAT_MAX >= 1, 0 <= DIS_DEF <= DIS_MAX.
`default_nettype none

module pattgen_spec_oracle #(
  parameter int DOC_VERSION  = 0,     // 0: master documentation; 1: earlgrey_1.0.0 documentation
  parameter int LAT_MIN      = 0,     // smallest admissible start latency (A-01)
  parameter int LAT_MAX      = 3,     // S-09 bound: max(LAT_MAX, PREDIV+1); spec bound if !LAT_OPEN
  parameter int LAT_DEF      = 1,     // S-01: default start latency
  parameter bit LAT_OPEN     = 1'b1,  // 1: a latency above the bound is silent-layer only
  parameter int DIS_DEF      = 1,     // S-05: default disable latency
  parameter int DIS_MAX      = 3,     // S-12: silent bound on the disable latency
  parameter int SETTLE       = 2,     // S-08: silent bound on the post-reset settle time
  parameter int END_MAX      = 1,     // A-06: don't-care cycles after the last bit slot
  parameter bit PDA_LAG      = 1'b1,  // A-07: pda may change one cycle after the pcl edge
  parameter bit DONE_EARLY   = 1'b1,  // A-10: intr_done admitted in the last active cycle
  parameter int DONE_MAX     = 0,     // REQ-14 deadline in the specification layer; 0: none
  parameter bit CHECK_STICKY = 1'b0,  // REQ-15 in the specification layer (X-09)
  parameter int PREDIV_W     = 3,     // width of the divider model; larger prediv => cfg_oob
  parameter bit STRICT       = 1'b0   // 1: single default reading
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
  output logic [14:0] req_viol,
  output logic        silent_viol,
  output logic [11:0] silent_id,
  output logic        exp_pcl,
  output logic        exp_pda,
  output logic        exp_valid,
  output logic        cfg_oob,
  output logic        hyp_oob
);

  localparam int NR    = 15;
  localparam int NSI   = 12;
  localparam int DEPTH = LAT_MAX + (1 << PREDIV_W);   // deepest tracked latency
  localparam int NH    = DEPTH - LAT_MIN + 1;
  localparam int JD    = LAT_DEF - LAT_MIN;
  localparam int TWD   = 8;                // tuple: {pdap, lag, first, okd, pda, pcl, ph[1:0]}
  localparam bit EG    = (DOC_VERSION != 0);
  localparam int EWMAX = END_MAX + (PDA_LAG ? 1 : 0);

  localparam logic [1:0] PH_IDLE = 2'd0, PH_ACT = 2'd1, PH_ENDW = 2'd2, PH_END = 2'd3;

  localparam logic [NR-1:0] R01 = 15'h0001, R02 = 15'h0002, R03 = 15'h0004, R04 = 15'h0008,
                            R05 = 15'h0010, R06 = 15'h0020, R07 = 15'h0040, R08 = 15'h0080,
                            R09 = 15'h0100, R10 = 15'h0200, R11 = 15'h0400, R12 = 15'h0800,
                            R13 = 15'h1000, R14 = 15'h2000, R15 = 15'h4000;
  localparam logic [NSI-1:0] S01 = 12'h001, S02 = 12'h002, S03 = 12'h004, S04 = 12'h008,
                             S05 = 12'h010, S06 = 12'h020, S07 = 12'h040, S08 = 12'h080,
                             S09 = 12'h100, S10 = 12'h200, S11 = 12'h400, S12 = 12'h800;

  // =============================================================================================
  // 1. Enable events and silent-layer windows
  // =============================================================================================
  logic en_prev_q, en_seen_q, fell_q, excl_q, t0_q;
  logic falling, fell_now, excl_now, en_seen_now;
  logic settled, in_win, def_cont;

  assign falling     = en_prev_q & ~enable;
  assign fell_now    = fell_q | falling;
  assign excl_now    = excl_q | (fell_q & enable);          // X-02: re-enable is outside the scenario
  assign en_seen_now = en_seen_q | enable;

  if (PREDIV_W < 32) begin : g_oob
    assign cfg_oob = |prediv[31:PREDIV_W];
  end else begin : g_nooob
    assign cfg_oob = 1'b0;
  end

  if (SETTLE > 0) begin : g_settle
    localparam int TW = $clog2(SETTLE + 1);
    logic [TW-1:0] t_q;                                     // trace line, saturating at SETTLE
    always_ff @(posedge clk) begin
      if (!rst_n) t_q <= '0;
      else if (t_q != TW'(SETTLE)) t_q <= t_q + 1'b1;
    end
    assign settled = (t_q == TW'(SETTLE));
  end else begin : g_nosettle
    assign settled = 1'b1;
  end

  if (DIS_MAX > 0) begin : g_fa
    localparam int FW = $clog2(DIS_MAX + 1);
    logic [FW-1:0] fa_q, fa;                                // cycles since enable fell, saturating
    assign fa = fell_q ? fa_q : '0;
    always_ff @(posedge clk) begin
      if (!rst_n) fa_q <= '0;
      else if (fell_now && (fa != FW'(DIS_MAX))) fa_q <= fa + 1'b1;
    end
    assign in_win = (fa != FW'(DIS_MAX));
    if (DIS_DEF > 0) begin : g_defc
      assign def_cont = (fa < FW'(DIS_DEF));
    end else begin : g_nodefc
      assign def_cont = 1'b0;
    end
  end else begin : g_nofa
    assign in_win   = 1'b0;
    assign def_cont = 1'b0;
  end

  // =============================================================================================
  // 2. Reference pattern at start latency 0 (REQ-01..REQ-07, REQ-11). Runs from the first
  //    enabled cycle and keeps running after a disable (late-disable readings, REQ-12).
  // =============================================================================================
  logic [PREDIV_W-1:0] clk_q;     // position inside the half period
  logic                pint_q;    // internal clock (pcl before polarity)
  logic [5:0]          bit_q;
  logic [9:0]          rep_q;
  logic                fin_q;     // all repetitions sent
  logic                pdprev_q;  // data bit of the previous slot
  logic                run, half_end, last_bit, last_rep, last_cyc, in_endw, end_lag, lag0;
  logic [1:0]          ph0;
  logic [TWD-1:0]      x0;

  assign run      = en_seen_now;
  assign half_end = (clk_q == prediv[PREDIV_W-1:0]);
  assign last_bit = (bit_q == len);
  assign last_rep = (rep_q == reps);
  assign last_cyc = run & ~fin_q & half_end & pint_q & last_bit & last_rep;
  assign ph0      = !run ? PH_IDLE : (!fin_q ? PH_ACT : (in_endw ? PH_ENDW : PH_END));
  assign lag0     = PDA_LAG & (((ph0 == PH_ACT) & ~pint_q & (clk_q == '0)) |
                               ((ph0 == PH_END) & end_lag));
  assign x0 = {pdprev_q,
               lag0,
               (ph0 == PH_ACT) & (bit_q == 6'd0) & (rep_q == 10'd0),   // first bit slot
               run & (fin_q | (DONE_EARLY & last_cyc)),                // done admitted
               data[bit_q],                                            // REQ-04
               pint_q ^ polarity,                                      // REQ-02
               ph0};

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      clk_q    <= '0;
      pint_q   <= 1'b0;
      bit_q    <= 6'd0;
      rep_q    <= 10'd0;
      fin_q    <= 1'b0;
      pdprev_q <= 1'b0;
    end else if (run && !fin_q) begin
      if (half_end) begin
        clk_q  <= '0;                                // REQ-01
        pint_q <= ~pint_q;
        if (pint_q) begin                            // falling edge of the internal clock: REQ-03
          pdprev_q <= data[bit_q];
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

  if (EWMAX > 0) begin : g_ea
    localparam int EAW = $clog2(EWMAX + 1);
    logic [EAW-1:0] ea_q;                            // cycles since completion, saturating
    always_ff @(posedge clk) begin
      if (!rst_n) ea_q <= '0;
      else if (run && fin_q && (ea_q != EAW'(EWMAX))) ea_q <= ea_q + 1'b1;
    end
    if (END_MAX > 0) begin : g_endw
      assign in_endw = (ea_q < EAW'(END_MAX));
    end else begin : g_noendw
      assign in_endw = 1'b0;
    end
    assign end_lag = (ea_q != EAW'(EWMAX));
  end else begin : g_noea
    assign in_endw = 1'b0;
    assign end_lag = 1'b0;
  end

  // =============================================================================================
  // 3. Delay line: stage i holds the reference tuple of cycle t-i
  // =============================================================================================
  logic [TWD*DEPTH-1:0]     dly_q;
  logic [2:0]               last_q;      // {lag, ph} of stage DEPTH+1
  logic [TWD*(DEPTH+1)-1:0] stg;
  assign stg = {dly_q, x0};

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      dly_q  <= '0;
      last_q <= '0;
    end else begin
      dly_q  <= stg[TWD*DEPTH-1:0];
      last_q <= {stg[TWD*DEPTH + 6], stg[TWD*DEPTH +: 2]};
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
  logic idle_p, idle_d, idle_ok, const_p, const_d;
  assign idle_p  = pcl ? ip1 : ip0;
  assign idle_d  = pda ? id1 : id0;
  assign idle_ok = idle_p & idle_d;
  assign const_p = (pcl == pcl_prev_q);
  assign const_d = (pda == pda_prev_q);

  // returns {cause[NR-1:0], ok, d1, d0, p1, p0}
  function automatic logic [NR+4:0] hyp_eval(
      input logic [1:0] ph, input logic e_pcl, input logic e_pda, input logic first,
      input logic lag, input logic e_prev, input logic [1:0] pph, input logic plag,
      input logic pcl_i, input logic pda_i, input logic pclp, input logic pdap,
      input logic ip0_i, input logic ip1_i, input logic id0_i, input logic id1_i,
      input logic ep0_i, input logic ep1_i);
    logic p0, p1, d0, d1, okp, okd, lvl;
    logic [NR-1:0] c;
    c = '0;
    lvl = 1'b1;
    if (ph == PH_ACT) begin
      p1 = e_pcl; p0 = ~e_pcl;
      d1 = e_pda; d0 = ~e_pda;
      if (lag) begin                                 // A-07: previous value still admitted
        if (first) begin d0 = d0 | id0_i; d1 = d1 | id1_i; end
        else       begin d0 = d0 | ~e_prev; d1 = d1 | e_prev; end
      end
    end else if (ph == PH_ENDW) begin                // A-06
      p0 = 1'b1; p1 = 1'b1; d0 = 1'b1; d1 = 1'b1;
    end else if (ph == PH_END) begin
      p0 = ep0_i; p1 = ep1_i;
      lvl = (pcl_i ? ep1_i : ep0_i) & (lag | (pda_i ? id1_i : id0_i));
      if (pph == PH_END) begin p0 = p0 & ~pclp; p1 = p1 & pclp; end        // REQ-09
      if (lag) begin
        d0 = 1'b1; d1 = 1'b1;
      end else begin
        d0 = id0_i; d1 = id1_i;
        if ((pph == PH_END) && !plag) begin d0 = d0 & ~pdap; d1 = d1 & pdap; end
      end
    end else begin                                   // waiting: REQ-08 set, no constancy (A-13)
      p0 = ip0_i; p1 = ip1_i; d0 = id0_i; d1 = id1_i;
    end
    okp = pcl_i ? p1 : p0;
    okd = pda_i ? d1 : d0;
    if (ph == PH_ACT) begin
      if (!okp) c = c | R01 | R02 | (first ? R10 : '0);
      if (!okd) c = c | (first ? (R04 | R10 | R11) : (R03 | R04 | R05 | R06));
    end else if (ph == PH_END) begin
      c = lvl ? R09 : R07;
    end else if (ph == PH_IDLE) begin
      c = R10;
    end
    hyp_eval = {c, okp & okd, d1, d0, p1, p0};
  endfunction

  logic [NH-1:0]    h_ok, h_p0, h_p1, h_d0, h_d1, h_okd, h_mask, h_eff;
  logic [NH*NR-1:0] h_cause;

  logic [NH-1:0] sp_q, sp_now, spawn_vec, free;   // slot holds a start later than E+DEPTH; started in this cycle
  logic          spawn_ok, no_slot, data0, start_okp, start_okd, start_ok, wt_q, wt_n, dropped_q, dropped_now;

  for (genvar j = 0; j < NH; j++) begin : g_hyp
    localparam int ST = LAT_MIN + j;
    logic [TWD-1:0] tp, tp_d, tp_s;
    logic [2:0]     pp, pp_d, pp_s;
    logic [NR+4:0]  r;
    logic           eff_d;
    assign tp_d = stg[TWD*ST +: TWD];
    if (ST + 1 <= DEPTH) begin : g_pp
      assign pp_d = {stg[TWD*(ST+1) + 6], stg[TWD*(ST+1) +: 2]};
    end else begin : g_pl
      assign pp_d = last_q;
    end
    pattgen_spec_slot #(.PREDIV_W(PREDIV_W), .END_MAX(END_MAX), .PDA_LAG(PDA_LAG), .DONE_EARLY(DONE_EARLY)) u_slot (
      .clk, .rst_n, .start(spawn_vec[j]), .prediv(prediv[PREDIV_W-1:0]), .len, .reps, .data, .polarity, .tp(tp_s), .pp(pp_s));
    assign tp = sp_now[j] ? tp_s : tp_d;
    assign pp = sp_now[j] ? pp_s : pp_d;
    assign r = hyp_eval(tp[1:0], tp[2], tp[3], tp[5], tp[6], tp[7], pp[1:0], pp[2],
                        pcl, pda, pcl_prev_q, pda_prev_q, ip0, ip1, id0, id1, ep0, ep1);
    assign h_p0[j]  = r[0];
    assign h_p1[j]  = r[1];
    assign h_d0[j]  = r[2];
    assign h_d1[j]  = r[3];
    assign h_ok[j]  = r[4];
    assign h_cause[NR*j +: NR] = r[NR+4:5];
    assign h_okd[j] = tp[4];
    // S-09 bound: latency <= max(LAT_MAX, PREDIV+1)
    if (ST <= LAT_MAX) begin : g_e1
      assign eff_d = 1'b1;
    end else if (ST - 1 < (1 << PREDIV_W)) begin : g_e0
      assign eff_d = (prediv[PREDIV_W-1:0] >= PREDIV_W'(ST - 1));
    end else begin : g_e2
      assign eff_d = 1'b0;
    end
    assign h_eff[j] = eff_d & ~sp_now[j];          // a later start is above every S-09 bound
    assign h_mask[j] = LAT_OPEN | h_eff[j];
  end

  // =============================================================================================
  // 5. Specification layer
  // =============================================================================================
  logic [NH-1:0]  alive_q, alive_m, alive_n;
  logic           late_q, late_n;                    // every slot dead while a dropped start could explain the pins
  logic           chgp_q, chgd_q;                    // pre-enable: pin has changed once
  logic           asp_q, asd_q, adead_q;             // post-disable rule A, per pin
  logic           asp_n, asd_n, adead_n;
  logic           isw_q, isw_n;                      // post-disable: pattern, then inactive level
  logic           viol_q, allow_q, seen_q;
  logic [NR-1:0]  req_q, cause;
  logic [NSI-1:0] sid_q, sid_now;
  logic           active, pin_viol, up0, up1, ud0, ud1, any_q, any_n, w_win, w_open;
  logic           allow_now, early_raw, early, late_final, late_d, sticky, viol_spec, viol_now;

  assign active  = ~viol_q & ~excl_now & ~cfg_oob & ~late_q;
  assign w_win   = (last_q[1:0] == PH_IDLE);         // t <= E + DEPTH
  // a start after E + DEPTH takes the lowest dead slot (with LAT_OPEN every slot's mask is set, so dead = ~alive_q)
  assign spawn_ok    = active & ~STRICT & LAT_OPEN & wt_q & en_seen_now & ~fell_now & ~w_win;
  assign free        = ~alive_q;
  assign spawn_vec   = spawn_ok ? (free & (~free + 1'b1)) : '0;
  assign no_slot     = spawn_ok & ~(|free);
  assign data0       = data[0];
  assign start_okp   = (pcl == polarity);
  assign start_okd   = (pda == data0) | (PDA_LAG & idle_d);
  assign start_ok    = start_okp & start_okd;
  assign dropped_now = dropped_q | (no_slot & start_ok);
  assign sp_now      = sp_q | spawn_vec;
  assign alive_m = (alive_q | spawn_vec) & h_mask;
  assign any_q   = |alive_m;
  assign w_open  = LAT_OPEN & wt_q;                  // not started yet

  always_comb begin
    alive_n  = alive_q | spawn_vec;
    wt_n     = wt_q;
    late_n   = late_q;
    asp_n    = asp_q;
    asd_n    = asd_q;
    adead_n  = adead_q;
    isw_n    = isw_q;
    pin_viol = 1'b0;
    cause    = '0;
    any_n    = 1'b0;
    up0 = 1'b1; up1 = 1'b1; ud0 = 1'b1; ud1 = 1'b1;
    if (!en_seen_now) begin
      // before enable (REQ-08, REQ-09, A-09): one settling change per pin
      if (!t0_q) begin
        up0 = chgp_q ? ~pcl_prev_q : (~pcl_prev_q | ip0);
        up1 = chgp_q ?  pcl_prev_q : ( pcl_prev_q | ip1);
        ud0 = chgd_q ? ~pda_prev_q : (~pda_prev_q | id0);
        ud1 = chgd_q ?  pda_prev_q : ( pda_prev_q | id1);
        if (!(pcl ? up1 : up0)) begin pin_viol = 1'b1; cause = cause | (chgp_q ? R09 : R08); end
        if (!(pda ? ud1 : ud0)) begin pin_viol = 1'b1; cause = cause | (chgd_q ? R09 : R08); end
      end
    end else if (!fell_now) begin
      alive_n = alive_m & h_ok;
      any_n   = |alive_n;
      wt_n    = wt_q & idle_ok;
      for (int j = 0; j < NH; j++) begin
        if (alive_m[j]) cause = cause | h_cause[NR*j +: NR];
      end
      if (no_slot) begin
        if (!start_okp) cause = cause | R01 | R02 | R10;
        if (!start_okd) cause = cause | R04 | R10 | R11;
      end
      if (!any_n && !(LAT_OPEN && wt_n)) begin       // no start reading left, and the pattern did start
        late_n   = dropped_now;                      // a dropped start might explain the pins: hyp_oob
        pin_viol = ~dropped_now;
      end
      up0 = |(alive_m & h_p0) | (w_open & ip0) | (no_slot & ~polarity) | dropped_q;
      up1 = |(alive_m & h_p1) | (w_open & ip1) | (no_slot &  polarity) | dropped_q;
      ud0 = |(alive_m & h_d0) | (w_open & id0) | (no_slot & (~data0 | (PDA_LAG & id0))) | dropped_q;
      ud1 = |(alive_m & h_d1) | (w_open & id1) | (no_slot & ( data0 | (PDA_LAG & id1))) | dropped_q;
    end else begin
      // after a disable (REQ-12, A-08)
      alive_n = alive_m & h_ok;
      any_n   = |alive_n;
      isw_n   = (isw_q & const_p & const_d) | (any_q & idle_ok);
      if (!adead_q) begin
        if ((asp_q && !const_p) || (asd_q && !const_d)) adead_n = 1'b1;
        asp_n = asp_q | idle_p;
        asd_n = asd_q | idle_d;
      end
      pin_viol = ~any_n & ~isw_n & adead_n & ~w_open & ~dropped_q;
      late_n   = late_q | (~any_n & ~isw_n & adead_n & ~w_open & dropped_q);
      cause    = idle_ok ? R09 : R12;
      up0 = |(alive_m & h_p0) | w_open | dropped_q | (~adead_q & (~asp_q | ~pcl_prev_q))
            | (isw_q & ~pcl_prev_q) | (any_q & ip0);
      up1 = |(alive_m & h_p1) | w_open | dropped_q | (~adead_q & (~asp_q |  pcl_prev_q))
            | (isw_q &  pcl_prev_q) | (any_q & ip1);
      ud0 = |(alive_m & h_d0) | w_open | dropped_q | (~adead_q & (~asd_q | ~pda_prev_q))
            | (isw_q & ~pda_prev_q) | (any_q & id0);
      ud1 = |(alive_m & h_d1) | w_open | dropped_q | (~adead_q & (~asd_q |  pda_prev_q))
            | (isw_q &  pda_prev_q) | (any_q & id1);
    end
  end

  // intr_done (REQ-13, REQ-14, REQ-15)
  assign allow_now  = allow_q | (|(alive_n & h_okd));
  assign early_raw  = intr_done & ~allow_now & ~fell_now & ~late_n;
  assign early      = early_raw & ~dropped_now;
  assign late_final = ~STRICT & (late_n | (early_raw & dropped_now));
  assign sticky     = CHECK_STICKY & seen_q & ~intr_done;
  if (DONE_MAX > 0) begin : g_late
    localparam int DW = $clog2(DONE_MAX + 1);
    logic [DW-1:0] dl_q;
    logic          cnt_end;
    assign cnt_end = stg[TWD*DEPTH + 1] & ~fell_now;        // deepest stage has completed
    always_ff @(posedge clk) begin
      if (!rst_n) dl_q <= '0;
      else if (active && cnt_end && (dl_q != DW'(DONE_MAX))) dl_q <= dl_q + 1'b1;
    end
    assign late_d = cnt_end & (dl_q == DW'(DONE_MAX)) & ~(seen_q | intr_done);
  end else begin : g_nolate
    assign late_d = 1'b0;
  end
  // STRICT: the reading-set checks are replaced by the default reading (section 6)
  logic pin_v, early_v, late_v;
  assign pin_v     = pin_viol & ~STRICT;
  assign early_v   = early & ~STRICT;
  assign late_v    = late_d & ~STRICT;
  assign viol_spec = pin_v | early_v | late_v | sticky;

  // =============================================================================================
  // 6. Silent layer: default reading
  // =============================================================================================
  logic [1:0] d_ph;
  logic       d_pcl, d_pda, d_lag, pm_d, dm_d, def_alive, def_fin, ddone_q, ddone_now, d_live;
  logic [3:0] t_def;
  assign t_def     = stg[TWD*LAT_DEF +: 4];
  assign d_live    = ~fell_now | def_cont;
  assign d_ph      = d_live ? t_def[1:0] : PH_IDLE;
  assign d_lag     = stg[TWD*LAT_DEF + 6];
  assign d_pcl     = (d_ph == PH_ACT) ? t_def[2] : inact_pcl;
  assign d_pda     = (d_ph == PH_ACT) ? t_def[3] : inact_pda;
  assign pm_d      = (pcl != d_pcl);
  assign dm_d      = (pda != d_pda);
  assign def_alive = alive_n[JD] & ~sp_now[JD];               // the slot still holds L = LAT_DEF
  assign def_fin   = t_def[1];                                 // ENDW or END
  assign ddone_now = ddone_q | (d_live & def_fin);

  always_comb begin
    sid_now = '0;
    if (pm_d || dm_d) begin
      if (fell_now) begin
        if (in_win)       sid_now = sid_now | S05;
        else if (idle_ok) sid_now = sid_now | (pm_d ? S02 : '0) | (dm_d ? S03 : '0);
        else              sid_now = sid_now | S12;
      end else if (!en_seen_now) begin
        if (settled) begin
          if (pm_d) sid_now = sid_now | (idle_p ? S02 : S08);
          if (dm_d) sid_now = sid_now | (idle_d ? S03 : S08);
        end
      end else if (!def_alive) begin
        sid_now = sid_now | S01;
      end else if (d_ph == PH_ACT) begin
        sid_now = sid_now | S11;
      end else if (d_ph == PH_ENDW) begin
        if (pm_d) sid_now = sid_now | ((pcl ? ep1 : ep0) ? S04 : S10);
        if (dm_d) sid_now = sid_now | (idle_d ? S03 : S10);
      end else if (d_ph == PH_END) begin
        sid_now = sid_now | (pm_d ? S04 : '0) | (dm_d ? (d_lag ? S11 : S03) : '0);
      end else begin
        sid_now = sid_now | (pm_d ? S02 : '0) | (dm_d ? S03 : '0);
      end
    end
    if (intr_done != ddone_now) sid_now = sid_now | S06;
    if (seen_q && !intr_done)   sid_now = sid_now | S07;
    if (en_seen_now && !fell_now && !(|(alive_n & h_eff))) sid_now = sid_now | S09;
  end

  // STRICT: deviations of the default reading are violations (S-07 only with CHECK_STICKY)
  logic [NR-1:0]  strict_req;
  logic           strict_viol;
  logic [NSI-1:0] sid_esc;
  assign sid_esc     = sid_now & ~S07;
  assign strict_viol = STRICT & (|sid_esc);
  assign strict_req  = ((|(sid_esc & (S01 | S09))) ? R10 : '0)
                     | ((|(sid_esc & (S02 | S03 | S08))) ? R08 : '0)
                     | ((|(sid_esc & (S04 | S10))) ? R07 : '0)
                     | ((|(sid_esc & (S05 | S12))) ? R12 : '0)
                     | ((|(sid_esc & S11)) ? R03 : '0)
                     | ((|(sid_esc & S06)) ? (intr_done ? R13 : R14) : '0);
  assign viol_now = active & (viol_spec | strict_viol);

  // =============================================================================================
  // 7. State
  // =============================================================================================
  always_ff @(posedge clk) begin
    if (!rst_n) begin
      en_prev_q  <= 1'b0;
      en_seen_q  <= 1'b0;
      fell_q     <= 1'b0;
      excl_q     <= 1'b0;
      t0_q       <= 1'b1;
      pcl_prev_q <= 1'b0;
      pda_prev_q <= 1'b0;
      alive_q    <= '1;
      wt_q       <= 1'b1;
      sp_q       <= '0;
      dropped_q  <= 1'b0;
      late_q     <= 1'b0;
      chgp_q     <= 1'b0;
      chgd_q     <= 1'b0;
      asp_q      <= 1'b0;
      asd_q      <= 1'b0;
      adead_q    <= 1'b0;
      isw_q      <= 1'b0;
      viol_q     <= 1'b0;
      allow_q    <= 1'b0;
      seen_q     <= 1'b0;
      ddone_q    <= 1'b0;
      req_q      <= '0;
      sid_q      <= '0;
    end else begin
      en_prev_q  <= enable;
      en_seen_q  <= en_seen_now;
      fell_q     <= fell_now;
      excl_q     <= excl_now;
      t0_q       <= 1'b0;
      pcl_prev_q <= pcl;
      pda_prev_q <= pda;
      if (active) begin
        alive_q <= alive_n;
        wt_q    <= wt_n;
        sp_q    <= sp_now;
        dropped_q <= dropped_now;
        late_q  <= late_final & ~viol_now;
        asp_q   <= asp_n;
        asd_q   <= asd_n;
        adead_q <= adead_n;
        isw_q   <= isw_n;
        if (!en_seen_now && !t0_q) begin
          chgp_q <= chgp_q | ~const_p;
          chgd_q <= chgd_q | ~const_d;
        end
        allow_q <= allow_now;
        seen_q  <= seen_q | intr_done;
        ddone_q <= ddone_now;
        if (viol_now) begin
          viol_q <= 1'b1;
          req_q  <= (pin_v ? cause : '0) | (early_v ? R13 : '0) | (late_v ? R14 : '0)
                    | (sticky ? R15 : '0) | (strict_viol ? strict_req : '0);
        end else if (!STRICT) begin
          sid_q <= sid_q | sid_now;
        end
      end
    end
  end

  // =============================================================================================
  // 8. Outputs
  // =============================================================================================
  logic s_det;
  assign s_det       = en_seen_now | settled;                 // STRICT: default reading defined
  assign spec_viol   = viol_q;
  assign req_viol    = req_q;
  assign silent_id   = sid_q;
  assign silent_viol = |sid_q;
  assign exp_valid   = active & (STRICT ? s_det : ((up0 ^ up1) & (ud0 ^ ud1)));
  assign exp_pcl     = active & (STRICT ? (s_det & d_pcl) : (up1 & ~up0));
  assign exp_pda     = active & (STRICT ? (s_det & d_pda) : (ud1 & ~ud0));
  assign hyp_oob     = late_q;

endmodule


// Reference pattern of one start-latency slot that took a start later than E + DEPTH (section 5): active cycle 0 in the cycle
// `start` is high, then the same counters as section 2 of pattgen_spec_oracle, running on regardless of enable. `pp` is the
// slot's {lag, ph} of the previous cycle (idle in the start cycle).
/* verilator lint_off DECLFILENAME */
module pattgen_spec_slot #(
  parameter int PREDIV_W = 3, parameter int END_MAX = 1, parameter bit PDA_LAG = 1'b1, parameter bit DONE_EARLY = 1'b1
) (
  input  logic        clk, rst_n, start,
  input  logic [PREDIV_W-1:0] prediv,
  input  logic [5:0]  len,
  input  logic [9:0]  reps,
  input  logic [63:0] data,
  input  logic        polarity,
  output logic [7:0]  tp,        // {pdap, lag, first, okd, pda, pcl, ph[1:0]}
  output logic [2:0]  pp         // {lag, ph} of the previous cycle
);
  localparam logic [1:0] PH_IDLE = 2'd0, PH_ACT = 2'd1, PH_ENDW = 2'd2, PH_END = 2'd3;
  localparam int EWMAX = END_MAX + (PDA_LAG ? 1 : 0);
  localparam int EAW   = (EWMAX > 0) ? $clog2(EWMAX + 1) : 1;
  logic [PREDIV_W-1:0] clk_q, clk_c;
  logic                pint_q, pint_c, fin_q, fin_c, pdprev_q, pdprev_c, run_q, run;
  logic [5:0]          bit_q, bit_c;
  logic [9:0]          rep_q, rep_c;
  logic [EAW-1:0]      ea_q, ea_c;
  logic [2:0]          pp_q;
  logic                half_end, last_bit, last_rep, last_cyc, in_endw, end_lag, lag0;
  logic [1:0]          ph0;
  // the state of this cycle: the reset state in the start cycle
  assign clk_c = start ? '0 : clk_q;   assign pint_c = start ? 1'b0 : pint_q;   assign bit_c = start ? 6'd0 : bit_q;
  assign rep_c = start ? 10'd0 : rep_q; assign fin_c = start ? 1'b0 : fin_q;    assign pdprev_c = start ? 1'b0 : pdprev_q;
  assign ea_c  = start ? '0 : ea_q;     assign run = start | run_q;
  assign half_end = (clk_c == prediv);
  assign last_bit = (bit_c == len);
  assign last_rep = (rep_c == reps);
  assign last_cyc = run & ~fin_c & half_end & pint_c & last_bit & last_rep;
  assign in_endw  = (END_MAX > 0) && (ea_c < EAW'(END_MAX));
  assign end_lag  = (EWMAX > 0) && (ea_c != EAW'(EWMAX));
  assign ph0      = !run ? PH_IDLE : (!fin_c ? PH_ACT : (in_endw ? PH_ENDW : PH_END));
  assign lag0     = PDA_LAG & (((ph0 == PH_ACT) & ~pint_c & (clk_c == '0)) | ((ph0 == PH_END) & end_lag));
  assign tp = {pdprev_c, lag0, (ph0 == PH_ACT) & (bit_c == 6'd0) & (rep_c == 10'd0), run & (fin_c | (DONE_EARLY & last_cyc)),
               data[bit_c], pint_c ^ polarity, ph0};
  assign pp = start ? 3'b000 : pp_q;
  always_ff @(posedge clk) begin
    if (!rst_n) begin
      clk_q <= '0; pint_q <= 1'b0; bit_q <= 6'd0; rep_q <= 10'd0; fin_q <= 1'b0; pdprev_q <= 1'b0; ea_q <= '0; run_q <= 1'b0; pp_q <= 3'b000;
    end else begin
      pp_q <= {tp[6], tp[1:0]};
      run_q <= run;
      clk_q <= clk_c; pint_q <= pint_c; bit_q <= bit_c; rep_q <= rep_c; fin_q <= fin_c; pdprev_q <= pdprev_c; ea_q <= ea_c;
      if (run && !fin_c) begin
        if (half_end) begin
          clk_q  <= '0;
          pint_q <= ~pint_c;
          if (pint_c) begin
            pdprev_q <= data[bit_c];
            if (last_bit) begin
              bit_q <= 6'd0;
              if (last_rep) fin_q <= 1'b1;
              else          rep_q <= rep_c + 10'd1;
            end else begin
              bit_q <= bit_c + 6'd1;
            end
          end
        end else begin
          clk_q <= clk_c + 1'b1;
        end
      end
      if (run && fin_c && (EWMAX > 0) && (ea_c != EAW'(EWMAX))) ea_q <= ea_c + 1'b1;
    end
  end
endmodule
/* verilator lint_on DECLFILENAME */

`default_nettype wire
