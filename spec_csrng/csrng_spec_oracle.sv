// csrng_spec_oracle: documentation-derived specification oracle for one hardware application
// interface of the OpenTitan CSRNG (control conformance; data values abstracted).
//
// Sources: artifacts/opentitan_csrng/{master,earlgrey_1.0.0}/{README.md, doc/theory_of_operation.md,
// doc/programmers_guide.md, doc/registers.md, doc/interfaces.md, data/csrng.hjson} and
// harness/csrng/INTERFACE.md (ports, scenario, sampling convention, tag abstraction).
// Requirements: spec_csrng/requirements.md (req_viol[i] <=> REQ-(i+1)); silent defaults:
// spec_csrng/silent_defaults.md (silent_id[i] <=> S-(i+1)); readings: spec_csrng/ambiguities.md.
// Reference model with identical semantics: spec_csrng/csrng_spec_model.py.
//
// 1. Verdict layers.
//    1.1 spec_viol / req_viol: the observation contradicts EVERY admissible reading. No latency
//        is bounded. Outputs are judged only under their qualifier (rsp_sts under rsp_ack;
//        gb_tag and gb_fips under genbits_valid, in the transfer cycle).
//    1.2 silent_viol / silent_id: deviation from the default reading. Sticky. The silent layer
//        stops at the first specification violation.
//    1.3 STRICT = 1: the default reading is the only reading. A deviation from S-k sets the
//        REQ bit given in requirements.md 12.3; the silent outputs stay 0.
//    1.4 cfg_oob = !enable. While it is set no state and no verdict changes.
// 2. Sampling (INTERFACE.md section 4): the inputs hold trace line t during cycle t; the verdict
//    for cycle t is registered at the rising edge that ends cycle t.
// 3. exp_sts / exp_fips are functions of the registered state only: they describe the command
//    that is open after the last sampled cycle.
// 4. Parameters. DOC_VERSION: 0 master, 1 earlgrey_1.0.0 (default 1 if ORACLE_EG is defined).
//    ERR_TAINT (default 1): after an error acknowledgement the status of later commands is
//    not judged until an Uninstantiate; 0 = a rejected command changes nothing (A-09).
//    FIPS_CONST (default 0): 1 = the compliance flag is constant between seeding commands in
//    the specification layer (A-04). INST_SEQ_ONLY (default 0): 1 = an Instantiate of an
//    instantiated instance must return status 3; 0 = status 1 or 3 (A-07). CNT_W: width of the
//    saturating Generate counter (sound for every value; a saturated counter judges less).
//    MUBI_FALSE: encoding of kMultiBitBool4False, derived from the documentation (A-16).
//    MUBI_TRUE: encoding of kMultiBitBool4True, NOT given by the documentation; it is used by
//    the silent layer only (and by STRICT). No specification verdict depends on it.
`default_nettype none

module csrng_spec_oracle #(
`ifdef ORACLE_EG
  parameter int         DOC_VERSION = 1,
`else
  parameter int         DOC_VERSION = 0,
`endif
  parameter bit         STRICT      = 1'b0,
  parameter bit         ERR_TAINT   = 1'b1,
  parameter bit         FIPS_CONST  = 1'b0,
  parameter bit         INST_SEQ_ONLY = 1'b0,
  parameter int         CNT_W       = 32,
  parameter logic [3:0] MUBI_TRUE   = 4'h6,
  parameter logic [3:0] MUBI_FALSE  = 4'h9
) (
  input  logic        clk,
  input  logic        rst_n,
  // static configuration
  input  logic        enable,
  input  logic        fips_force_en,
  input  logic        fips_force,
  input  logic [31:0] reseed_interval,
  // application interface: requester to CSRNG
  input  logic        req_valid,
  input  logic [31:0] req_bus,
  input  logic        gb_ready,
  // application interface: CSRNG to requester
  input  logic        req_ready,
  input  logic        rsp_ack,
  input  logic [2:0]  rsp_sts,
  input  logic        gb_valid,
  input  logic        gb_fips,
  input  logic [2:0]  gb_tag,
  // entropy source hardware interface
  input  logic        es_req,
  input  logic        es_ack,
  input  logic        es_fips,
  // oracle outputs
  output logic        spec_viol,
  output logic [25:0] req_viol,
  output logic        silent_viol,
  output logic [23:0] silent_id,
  output logic        cfg_oob,
  output logic [2:0]  exp_sts,
  output logic        exp_sts_valid,
  output logic        exp_fips,
  output logic        exp_fips_valid
);

  localparam logic EG = (DOC_VERSION != 0);

  localparam logic [3:0] ACMD_INS = 4'h1;
  localparam logic [3:0] ACMD_RES = 4'h2;
  localparam logic [3:0] ACMD_GEN = 4'h3;
  localparam logic [3:0] ACMD_UPD = 4'h4;
  localparam logic [3:0] ACMD_UNI = 4'h5;
  localparam logic [2:0] STS_OK   = 3'd0;
  localparam logic [2:0] STS_ACMD = 3'd1;
  localparam logic [2:0] STS_GEN  = 3'd2;
  localparam logic [2:0] STS_SEQ  = 3'd3;
  localparam logic [2:0] STS_CNT  = 3'd4;

  // REQ-k / S-k bit positions (k - 1)
  localparam int R03 = 2,  R04 = 3,  R05 = 4,  R07 = 6,  R16 = 15, R17 = 16, R18 = 17, R19 = 18,
                 R22 = 21, R23 = 22, R24 = 23, R25 = 24;
  localparam int S01 = 0,  S02 = 1,  S03 = 2,  S04 = 3,  S05 = 4,  S06 = 5,  S07 = 6,  S08 = 7,
                 S09 = 8,  S10 = 9,  S11 = 10, S12 = 11, S13 = 12, S14 = 13, S15 = 14, S16 = 15,
                 S17 = 16, S18 = 17, S19 = 18, S20 = 19, S21 = 20, S22 = 21, S23 = 22, S24 = 23;

  // --------------------------------------------------------------------------------------
  // Status sets of a command against the tracked instance state (requirements.md section 5).
  // Result: {f_true, a[7:0], ab[7:0], d[2:0], zc[4:0], undef, eg_g0, f_inv, c_big,
  //          succ_ok[2:0], fail_ok[2:0]}
  //   f_true / f_inv : flag0 of an Instantiate or Reseed is "true" / invalid under MUBI_TRUE
  //   undef          : includes every Instantiate or Reseed whose flag0 is not MUBI_FALSE
  //   a   : statuses admissible in the specification layer (bit s <=> status s)
  //   ab  : the same without the widening for undefined commands and unknown state
  //   d   : status of the default reading
  //   zc  : REQ bit position reported when SUCCESS is returned although an error is forced
  // --------------------------------------------------------------------------------------
  function automatic logic [34:0] f_info(
    input logic [3:0]       acmd,
    input logic [3:0]       clen,
    input logic [3:0]       flag0,
    input logic [11:0]      glen,
    input logic             inst,
    input logic             unk,
    input logic             cunk,
    input logic [CNT_W-1:0] cnt,
    input logic [2:0]       hyp,
    input logic [31:0]      n
  );
    logic        is_ins, is_res, is_gen, is_upd, is_uni, valid;
    logic        f_inv, f_nf, f_true, c_big, g0, eg_g0, undef, sat, may_succ, may_fail;
    logic        def_fail, forced;
    logic [2:0]  succ_ok, fail_ok, d;
    logic [7:0]  a, ab;
    logic [4:0]  zc;
    logic [35:0] cnt_x, n_x, sat2;
    begin
      is_ins = (acmd == ACMD_INS);
      is_res = (acmd == ACMD_RES);
      is_gen = (acmd == ACMD_GEN);
      is_upd = (acmd == ACMD_UPD);
      is_uni = (acmd == ACMD_UNI);
      valid  = is_ins | is_res | is_gen | is_upd | is_uni;
      f_nf   = (is_ins | is_res) & (flag0 != MUBI_FALSE);
      f_true = (is_ins | is_res) & (flag0 == MUBI_TRUE);
      f_inv  = f_nf & ~f_true;
      c_big  = (clen > 4'd12);
      g0     = is_gen & (glen == 12'd0);
      eg_g0  = EG & g0;
      undef  = f_nf | c_big | eg_g0;
      sat    = &cnt;
      cnt_x  = 36'd0;
      cnt_x[CNT_W-1:0] = cnt;
      n_x    = {4'd0, n};
      sat2   = 36'd1;                    // 2^CNT_W + 1 = saturation value + 2
      sat2[CNT_W] = 1'b1;
      if (cunk) begin
        succ_ok = 3'b111;
        fail_ok = 3'b111;
      end else if (sat) begin
        succ_ok[0] = (n_x >= sat2);
        succ_ok[1] = (n_x + 36'd1 >= sat2);
        succ_ok[2] = (n_x + 36'd2 >= sat2);
        fail_ok    = 3'b111;
      end else begin
        succ_ok[0] = (cnt_x + 36'd1 < n_x);
        succ_ok[1] = (cnt_x + 36'd1 < n_x + 36'd1);
        succ_ok[2] = (cnt_x + 36'd1 < n_x + 36'd2);
        fail_ok    = ~succ_ok;
      end
      may_succ = |(hyp & succ_ok);
      may_fail = |(hyp & fail_ok);
      def_fail = (cnt_x >= n_x);
      ab     = 8'h00;
      zc     = 5'd6;
      d      = STS_OK;
      forced = 1'b0;
      if (!valid) begin
        ab[STS_ACMD] = 1'b1;
        ab[STS_SEQ]  = ~inst;
        zc = 5'd7;
        d  = STS_ACMD;
      end else if (is_ins) begin
        ab[STS_SEQ]  = inst;
        ab[STS_ACMD] = inst & ~INST_SEQ_ONLY;
        ab[STS_OK]   = ~inst;
        zc = 5'd9;
        d  = inst ? STS_SEQ : STS_OK;
      end else if (is_res || is_upd) begin
        ab[STS_OK]  = inst;
        ab[STS_SEQ] = ~inst;
        zc = 5'd8;
        d  = inst ? STS_OK : STS_SEQ;
      end else if (is_uni) begin
        ab[STS_OK]  = 1'b1;
        ab[STS_SEQ] = ~inst;
        zc = 5'd10;
        d  = inst ? STS_OK : STS_SEQ;
      end else begin
        if (!inst) begin
          ab[STS_SEQ] = 1'b1;
          forced = 1'b1;
          zc = 5'd8;
        end
        if (g0 && !EG) begin
          ab[STS_GEN] = 1'b1;
          if (!forced) zc = 5'd11;
          forced = 1'b1;
        end
        if (may_fail) ab[STS_CNT] = 1'b1;
        if (!may_succ && !forced) begin
          zc = 5'd12;
          forced = 1'b1;
        end
        if (!forced) ab[STS_OK] = 1'b1;
        d = !inst ? STS_SEQ : g0 ? STS_GEN : def_fail ? STS_CNT : STS_OK;
      end
      a = ab;
      if (EG && !is_gen) a[STS_GEN] = 1'b1;
      if (undef || unk) a = 8'hFF;
      f_info = {f_true, a, ab, d, zc, undef, eg_g0, f_inv, c_big, succ_ok, fail_ok};
    end
  endfunction

  // --------------------------------------------------------------------------------------
  // State
  // --------------------------------------------------------------------------------------
  logic             open_q, ever_q;
  logic [3:0]       rx_q;
  logic [3:0]       acmd_q, clen_q, flag0_q;
  logic [11:0]      glen_q;
  logic             inst_q, unk_q, cunk_q, dunk_q;
  logic [CNT_W-1:0] cnt_q;
  logic [2:0]       hypi_q, hypr_q;
  logic             sr_q;
  logic             ff_q, fk_q, fv_q, fd_q;
  logic [11:0]      words_q;
  logic             wseen_q, wx_q;
  logic             seedav_q, ownf_q, ownd_q, p_ack_q;
  logic [1:0]       escnt_q;
  logic             esf_q;
  logic             p_gbv_q, p_gbx_q, p_gbf_q, p_esr_q, p_esa_q;
  logic [2:0]       p_tag_q;

  // next state and per-cycle verdicts
  logic             n_open, n_ever;
  logic [3:0]       n_rx, n_acmd, n_clen, n_flag0;
  logic [11:0]      n_glen;
  logic             n_inst, n_unk, n_cunk, n_dunk;
  logic [CNT_W-1:0] n_cnt;
  logic [2:0]       n_hypi, n_hypr, hyp_sel, w_hyp;
  logic             n_sr;
  logic             n_ff, n_fk, n_fv, n_fd;
  logic [11:0]      n_words;
  logic             n_wseen, n_wx;
  logic             n_seedav, n_ownf, n_ownd;
  logic [1:0]       n_escnt;
  logic             n_esf;
  logic [25:0]      rv, rv_eff;
  logic [23:0]      sv, sv_eff;

  // working signals of the combinational evaluation
  logic             xfer, gbx, is_hdr, e_open, rxdone;
  logic [3:0]       e_acmd, e_clen, e_flag0;
  logic [11:0]      e_glen, e_words;
  logic             e_wseen, e_wx, e_esf;
  logic [3:0]       rem;
  logic [1:0]       e_escnt;
  logic [34:0]      inf;
  logic [7:0]       i_a, i_ab;
  logic [2:0]       i_d, i_succ, i_fail;
  logic [4:0]       i_zc;
  logic             i_undef, i_egg0, i_finv, i_cbig, i_ftrue;
  logic             seeded, es_start, w_ff, kn, kv;
  logic             c_ins, c_res, c_gen, c_upd, c_uni, c_valid;
  logic             counted, tag_def, in_a, frc, fl_f, und, skip;
  logic             w_fk, w_fv, w_fd;
  logic             unused_ok;

  assign unused_ok = &{1'b0, req_bus[31:24]};

  always_comb begin
    rv = 26'd0;
    sv = 24'd0;
    xfer   = req_valid & req_ready;
    gbx    = gb_valid & gb_ready;
    is_hdr = xfer & (rx_q == 4'd0);

    // effective current command for the response-side events of this cycle
    if (open_q) begin
      e_open  = 1'b1;
      e_acmd  = acmd_q;
      e_clen  = clen_q;
      e_flag0 = flag0_q;
      e_glen  = glen_q;
      e_words = words_q;
      e_wseen = wseen_q;
      e_wx    = wx_q;
      rem     = rx_q - ((xfer && !is_hdr) ? 4'd1 : 4'd0);
      e_escnt = escnt_q;
      e_esf   = esf_q;
      rxdone  = (rx_q == 4'd0);
    end else begin
      e_open  = is_hdr;
      e_acmd  = is_hdr ? req_bus[3:0]   : 4'd0;
      e_clen  = is_hdr ? req_bus[7:4]   : 4'd0;
      e_flag0 = is_hdr ? req_bus[11:8]  : 4'd0;
      e_glen  = is_hdr ? req_bus[23:12] : 12'd0;
      e_words = 12'd0;
      e_wseen = 1'b0;
      e_wx    = 1'b0;
      rem     = is_hdr ? req_bus[7:4] : 4'd0;
      e_escnt = 2'd0;
      e_esf   = 1'b0;
      rxdone  = 1'b0;
    end
    hyp_sel = sr_q ? hypr_q : hypi_q;
    inf = f_info(e_acmd, e_clen, e_flag0, e_glen, inst_q, unk_q, cunk_q, cnt_q, hyp_sel,
                 reseed_interval);
    {i_ftrue, i_a, i_ab, i_d, i_zc, i_undef, i_egg0, i_finv, i_cbig, i_succ, i_fail} = inf;
    c_ins   = (e_acmd == ACMD_INS);
    c_res   = (e_acmd == ACMD_RES);
    c_gen   = (e_acmd == ACMD_GEN);
    c_upd   = (e_acmd == ACMD_UPD);
    c_uni   = (e_acmd == ACMD_UNI);
    c_valid = c_ins | c_res | c_gen | c_upd | c_uni;
    seeded  = c_ins | c_res;
    fl_f    = (e_flag0 == MUBI_FALSE);

    w_ff   = ff_q;
    w_hyp  = hyp_sel;
    n_sr   = sr_q;
    n_seedav = seedav_q;
    w_fk   = fk_q;
    w_fv   = fv_q;
    w_fd   = fd_q;
    n_inst = inst_q;
    n_unk  = unk_q;
    n_cunk = cunk_q;
    n_dunk = dunk_q;
    n_cnt  = cnt_q;

    // REQ-03: a further command is accepted before the response of the previous one
    if (is_hdr && open_q && !rsp_ack) rv[R03] = 1'b1;
    // S-01: req_ready low between the last command word and the acknowledgement
    if (open_q && rx_q == 4'd0 && e_acmd != ACMD_GEN && req_ready) sv[S01] = 1'b1;

    // ---- entropy source interface
    es_start = es_req & (~p_esr_q | p_esa_q);
    if (es_start) begin
      n_ownf = e_open & seeded & fl_f;
      n_ownd = e_open & seeded & ~i_ftrue;
    end else if (es_req) begin
      n_ownf = ownf_q;
      n_ownd = ownd_q;
    end else begin
      n_ownf = 1'b0;
      n_ownd = 1'b0;
    end
    // REQ-23: a request begun while an Update is in progress
    if (es_start && open_q && acmd_q == ACMD_UPD) rv[R23] = 1'b1;
    if (es_req && !n_ownd) begin
      if (e_open && i_ftrue) sv[S20] = 1'b1;
      else                   sv[S22] = 1'b1;
    end
    if (p_esr_q && !p_esa_q && !es_req) begin
      if (ownf_q && !EG) rv[R24] = 1'b1;
      else               sv[S16] = 1'b1;
    end
    if (es_start && e_open && seeded && e_escnt != 2'd0) sv[S15] = 1'b1;
    if (es_req && es_ack) begin
      n_seedav = 1'b1;
      if (e_open && seeded) begin
        if (e_escnt != 2'd3) e_escnt = e_escnt + 2'd1;
        e_esf = es_fips;
      end
    end

    // ---- genbits (specification layer: transfer cycles only)
    counted = 1'b0;
    tag_def = 1'b0;
    kn      = w_ff | w_fk;
    kv      = w_ff | w_fv;
    if (gb_valid) begin
      if (!e_open) begin
        if (gbx) rv[R18] = 1'b1;
        else     sv[S23] = 1'b1;
      end else if (!c_gen) begin
        if (EG)       sv[S10] = 1'b1;
        else if (gbx) rv[R18] = 1'b1;
        else          sv[S23] = 1'b1;
      end else begin
        e_wseen = 1'b1;
        if (gbx) e_wx = 1'b1;
        if (i_egg0) begin
          sv[S11] = 1'b1;
        end else if (!i_a[0]) begin
          if (gbx) rv[R19] = 1'b1;
          else     sv[S23] = 1'b1;
        end else if (e_words >= e_glen) begin
          if (gbx) rv[R17] = 1'b1;
          else     sv[S23] = 1'b1;
        end else begin
          if (!rxdone) sv[S03] = 1'b1;
          tag_def = !dunk_q && inst_q && (e_words <= 12'd6) && !i_cbig;
          if (gbx) begin
            if (tag_def && gb_tag != e_words[2:0]) sv[S21] = 1'b1;
            if (w_ff) begin
              if (!gb_fips) rv[R22] = 1'b1;
            end else if (w_fk) begin
              if (gb_fips != w_fv) begin
                if (FIPS_CONST) rv[R22] = 1'b1;
                else            sv[S24] = 1'b1;
              end
            end else begin
              w_fk = 1'b1;
              w_fv = gb_fips;
              if (gb_fips != w_fd) sv[S14] = 1'b1;
            end
            counted = 1'b1;
          end else begin
            if (tag_def && gb_tag != e_words[2:0]) sv[S06] = 1'b1;
            if (kn && gb_fips != kv) sv[S07] = 1'b1;
          end
          if (p_gbv_q && !p_gbx_q) begin
            if (gb_tag != p_tag_q) sv[S06] = 1'b1;
            if (gb_fips != p_gbf_q) sv[S07] = 1'b1;
          end
          if (counted) e_words = e_words + 12'd1;
        end
      end
    end
    if (p_gbv_q && !p_gbx_q && !gb_valid) sv[S05] = 1'b1;

    // ---- acknowledgement
    in_a  = i_a[rsp_sts];
    frc   = fips_force_en & fips_force;
    und   = i_finv | i_cbig | (~i_ftrue & (e_escnt != 2'd1));
    skip  = i_undef & ~inst_q & ~c_ins;
    if (rsp_ack && p_ack_q) rv[R05] = 1'b1;     // not a single cycle pulse
    if (rsp_ack && !e_open) begin
      if (ever_q) rv[R05] = 1'b1;
      else        rv[R04] = 1'b1;
    end
    if (rsp_ack && e_open) begin
      if (!in_a) begin
        if (rsp_sts == STS_OK)                  rv[i_zc] = 1'b1;
        else if (c_uni)                         rv[10]   = 1'b1;
        else if (c_gen && rsp_sts == STS_CNT)   rv[12]   = 1'b1;
        else if (i_ab == 8'h01)                 rv[R07]  = 1'b1;
        else                                    rv[13]   = 1'b1;
      end else if (rsp_sts != i_d) begin
        if (unk_q)                                    sv[S18] = 1'b1;
        else if (EG && !c_gen && rsp_sts == STS_GEN)  sv[S10] = 1'b1;
        else if (i_egg0)                              sv[S11] = 1'b1;
        else if (i_finv)                              sv[S12] = 1'b1;
        else if (i_ftrue)                             sv[S20] = 1'b1;
        else if (i_cbig)                              sv[S13] = 1'b1;
        else if (c_uni)                               sv[S08] = 1'b1;
        else if (!c_valid)                            sv[S17] = 1'b1;
        else if (c_gen && (rsp_sts == STS_OK || rsp_sts == STS_CNT)
                       && (i_d == STS_OK || i_d == STS_CNT)) sv[S09] = 1'b1;
        else                                          sv[S19] = 1'b1;
      end
      // REQ-06: SUCCESS before the additional data of the command has been received
      if (rsp_sts == STS_OK && rem != 4'd0 && c_valid && !c_uni && !i_cbig) rv[5] = 1'b1;
      if (!rxdone) sv[S02] = 1'b1;
      if (c_gen && !i_egg0) begin
        if (rsp_sts == STS_OK) begin
          if (e_words != e_glen && i_a[0]) rv[R16] = 1'b1;
          if (counted) sv[S04] = 1'b1;
        end else if (e_wx) begin
          rv[R19] = 1'b1;
        end else if (e_wseen) begin
          sv[S23] = 1'b1;
        end
      end
      if (rsp_sts == STS_OK && seeded && fl_f && !n_seedav) rv[R25] = 1'b1;

      // state effects follow the observed status (REQ-15)
      if (rsp_sts == STS_OK && !skip) begin
        if (seeded) begin
          w_fd = frc ? 1'b1 : i_ftrue ? 1'b0 : (e_escnt != 2'd0) ? e_esf : 1'b0;
          if (frc) begin
            w_ff = 1'b1;
            w_fk = 1'b1;
            w_fv = 1'b1;
          end else begin
            w_ff = 1'b0;
            if (!fl_f) begin
              w_fk = 1'b0;
            end else if (c_ins) begin
              if (!EG && e_escnt == 2'd1) begin
                w_fk = 1'b1;
                w_fv = e_esf;
              end else begin
                w_fk = 1'b0;
              end
            end else if (!(!EG && e_escnt == 2'd1 && w_fk && w_fv == e_esf)) begin
              w_fk = 1'b0;
            end
          end
          n_dunk = c_ins ? (und | inst_q) : (dunk_q | und | ~inst_q);
          n_cnt  = '0;
          n_cunk = 1'b0;
          n_inst = 1'b1;
          n_sr   = c_res;
          if (fl_f) n_seedav = 1'b0;
        end else if (c_gen) begin
          if (in_a && !unk_q && !i_undef && |(hyp_sel & i_succ)) w_hyp = hyp_sel & i_succ;
          if (!(&cnt_q)) n_cnt = cnt_q + 1'b1;
          if (i_egg0) n_cunk = 1'b1;
          n_dunk = dunk_q | ~inst_q | i_cbig | i_egg0;
          n_inst = 1'b1;
        end else if (c_upd) begin
          w_ff   = 1'b0;
          w_fk   = 1'b0;
          n_dunk = dunk_q | ~inst_q | i_cbig;
          n_inst = 1'b1;
        end else if (c_uni) begin
          n_inst = 1'b0;
          n_cnt  = '0;
          n_cunk = 1'b0;
          n_unk  = 1'b0;
          n_dunk = 1'b0;
          n_sr   = 1'b0;
          w_ff   = 1'b0;
          w_fk   = 1'b0;
          w_fd   = 1'b0;
        end
      end else if (rsp_sts != STS_OK) begin
        if (c_gen && rsp_sts == STS_CNT && in_a && !unk_q && !i_undef && |(hyp_sel & i_fail))
          w_hyp = hyp_sel & i_fail;
        if (i_egg0 && inst_q) begin
          n_cunk = 1'b1;
          n_dunk = 1'b1;
        end
        if (c_uni && rsp_sts == STS_SEQ) begin
          if (unk_q) begin
            n_inst = 1'b0;
            n_cnt  = '0;
            n_cunk = 1'b0;
            n_unk  = 1'b0;
            n_dunk = 1'b0;
            n_sr   = 1'b0;
            w_ff   = 1'b0;
            w_fk   = 1'b0;
            w_fd   = 1'b0;
          end
        end else if (EG && !c_gen && rsp_sts == STS_GEN) begin
          n_unk = 1'b1;
          w_fk  = 1'b0;
          w_ff  = 1'b0;
        end else if (ERR_TAINT) begin
          n_unk = 1'b1;
          w_fk  = 1'b0;
        end
      end
    end
    n_ff = w_ff;
    n_fk = w_fk;
    n_fv = w_fv;
    n_fd = w_fd;
    n_hypi = hypi_q;
    n_hypr = hypr_q;
    if (n_sr == sr_q) begin
      if (sr_q) n_hypr = w_hyp;
      else      n_hypi = w_hyp;
    end

    // ---- command reception and per-command registers
    n_ever  = ever_q | is_hdr;
    n_acmd  = acmd_q;
    n_clen  = clen_q;
    n_flag0 = flag0_q;
    n_glen  = glen_q;
    n_rx    = rx_q;
    n_open  = open_q;
    n_words = e_words;
    n_wseen = e_wseen;
    n_wx    = e_wx;
    n_escnt = e_escnt;
    n_esf   = e_esf;
    if (is_hdr) begin
      n_acmd  = req_bus[3:0];
      n_clen  = req_bus[7:4];
      n_flag0 = req_bus[11:8];
      n_glen  = req_bus[23:12];
      n_rx    = req_bus[7:4];
      if (open_q) begin
        n_open  = 1'b1;
        n_words = 12'd0;
        n_wseen = 1'b0;
        n_wx    = 1'b0;
        n_escnt = 2'd0;
        n_esf   = 1'b0;
      end else begin
        n_open = ~rsp_ack;
      end
    end else begin
      if (xfer) n_rx = rx_q - 4'd1;
      if (rsp_ack) n_open = 1'b0;
    end

    // ---- STRICT: every silent deviation is reported on its REQ bit (requirements.md 12.3)
    rv_eff = rv;
    sv_eff = sv;
    if (STRICT) begin
      sv_eff = 24'd0;
      rv_eff[2]  = rv[2]  | sv[S01];
      rv_eff[5]  = rv[5]  | sv[S02];
      rv_eff[17] = rv[17] | sv[S03] | sv[S10] | sv[S23];
      rv_eff[15] = rv[15] | sv[S04];
      rv_eff[19] = rv[19] | sv[S05];
      rv_eff[20] = rv[20] | sv[S06] | sv[S21];
      rv_eff[21] = rv[21] | sv[S07] | sv[S14] | sv[S24];
      rv_eff[10] = rv[10] | sv[S08];
      rv_eff[12] = rv[12] | sv[S09];
      rv_eff[11] = rv[11] | sv[S11];
      rv_eff[1]  = rv[1]  | sv[S12] | sv[S13] | sv[S20];
      rv_eff[22] = rv[22] | sv[S15] | sv[S22];
      rv_eff[23] = rv[23] | sv[S16];
      rv_eff[7]  = rv[7]  | sv[S17];
      rv_eff[14] = rv[14] | sv[S18];
      rv_eff[13] = rv[13] | sv[S19];
    end
  end

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      open_q    <= 1'b0;
      ever_q    <= 1'b0;
      rx_q      <= 4'd0;
      acmd_q    <= 4'd0;
      clen_q    <= 4'd0;
      flag0_q   <= 4'd0;
      glen_q    <= 12'd0;
      inst_q    <= 1'b0;
      unk_q     <= 1'b0;
      cunk_q    <= 1'b0;
      dunk_q    <= 1'b0;
      cnt_q     <= '0;
      hypi_q    <= 3'b111;
      hypr_q    <= 3'b111;
      sr_q      <= 1'b0;
      ff_q      <= 1'b0;
      wx_q      <= 1'b0;
      seedav_q  <= 1'b0;
      ownf_q    <= 1'b0;
      ownd_q    <= 1'b0;
      p_ack_q   <= 1'b0;
      fk_q      <= 1'b0;
      fv_q      <= 1'b0;
      fd_q      <= 1'b0;
      words_q   <= 12'd0;
      wseen_q   <= 1'b0;
      escnt_q   <= 2'd0;
      esf_q     <= 1'b0;
      p_gbv_q   <= 1'b0;
      p_gbx_q   <= 1'b0;
      p_gbf_q   <= 1'b0;
      p_tag_q   <= 3'd0;
      p_esr_q   <= 1'b0;
      p_esa_q   <= 1'b0;
      req_viol  <= 26'd0;
      silent_id <= 24'd0;
    end else if (enable) begin
      open_q    <= n_open;
      ever_q    <= n_ever;
      rx_q      <= n_rx;
      acmd_q    <= n_acmd;
      clen_q    <= n_clen;
      flag0_q   <= n_flag0;
      glen_q    <= n_glen;
      inst_q    <= n_inst;
      unk_q     <= n_unk;
      cunk_q    <= n_cunk;
      dunk_q    <= n_dunk;
      cnt_q     <= n_cnt;
      hypi_q    <= n_hypi;
      hypr_q    <= n_hypr;
      sr_q      <= n_sr;
      ff_q      <= n_ff;
      wx_q      <= n_wx;
      seedav_q  <= n_seedav;
      ownf_q    <= n_ownf;
      ownd_q    <= n_ownd;
      p_ack_q   <= rsp_ack;
      fk_q      <= n_fk;
      fv_q      <= n_fv;
      fd_q      <= n_fd;
      words_q   <= n_words;
      wseen_q   <= n_wseen;
      escnt_q   <= n_escnt;
      esf_q     <= n_esf;
      p_gbv_q   <= gb_valid;
      p_gbx_q   <= gbx;
      p_gbf_q   <= gb_fips;
      p_tag_q   <= gb_tag;
      p_esr_q   <= es_req;
      p_esa_q   <= es_ack;
      req_viol  <= req_viol | rv_eff;
      if ((req_viol | rv_eff) == 26'd0) silent_id <= silent_id | sv_eff;
    end
  end

  // --------------------------------------------------------------------------------------
  // Outputs
  // --------------------------------------------------------------------------------------
  logic [34:0] q_inf;
  logic [7:0]  q_a, q_ab;
  logic [2:0]  q_d, q_sts;
  logic        q_undef, q_egg0, q_one, q_gen;
  logic [14:0] q_unused;

  always_comb begin
    q_inf = f_info(acmd_q, clen_q, flag0_q, glen_q, inst_q, unk_q, cunk_q, cnt_q,
                   sr_q ? hypr_q : hypi_q, reseed_interval);
    q_a      = q_inf[33:26];
    q_ab     = q_inf[25:18];
    q_d      = q_inf[17:15];
    q_undef  = q_inf[9];
    q_egg0   = q_inf[8];
    q_unused = {q_inf[34], q_inf[14:10], q_inf[7:0], q_a[7:1] != 7'd0};
    q_one    = (q_ab != 8'h00) && ((q_ab & (q_ab - 8'h01)) == 8'h00);
    q_gen    = (acmd_q == ACMD_GEN);
    q_sts    = q_ab[1] ? 3'd1 : q_ab[2] ? 3'd2 : q_ab[3] ? 3'd3 : q_ab[4] ? 3'd4 : 3'd0;
    if (STRICT) begin
      exp_sts_valid  = open_q;
      exp_sts        = open_q ? q_d : 3'd0;
      exp_fips_valid = open_q & q_gen;
      exp_fips       = exp_fips_valid & (ff_q | (fk_q ? fv_q : fd_q));
    end else begin
      exp_sts_valid  = open_q & q_one & ~q_undef & ~unk_q;
      exp_sts        = exp_sts_valid ? q_sts : 3'd0;
      exp_fips_valid = open_q & q_gen & ~q_egg0 & q_a[0] & (ff_q | (FIPS_CONST & fk_q));
      exp_fips       = exp_fips_valid & (ff_q | fv_q);
    end
  end

  assign spec_viol   = |req_viol;
  assign silent_viol = |silent_id;
  assign cfg_oob     = ~enable;

endmodule

`default_nettype wire
