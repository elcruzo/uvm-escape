// spi_host_spec_oracle: documentation-derived specification oracle for the OpenTitan SPI Host,
// slice of harness/spi_host/INTERFACE.md (Standard mode, one chip-select, one or two
// single-segment commands, CSAAT = 0, TX-only or bidirectional, LEN in {0, 1, 3}).
//
// Sources: artifacts/opentitan_spi_host/{master,earlgrey_1.0.0}/{README.md, doc/*.md,
// data/spi_host.hjson} and harness/spi_host/INTERFACE.md. No RTL or DV source was read.
// Requirements: spec_spi_host/requirements.md   (req_viol[i]  <=> REQ-(i+1), i = 0..18)
// Silent defaults: spec_spi_host/silent_defaults.md (silent_id[i] <=> S-(i+1),  i = 0..13)
// Contract conditions: INTERFACE.md section 6       (oob_id[i]    <=> O(i+1),    i = 0..5)
// Reference model with identical per-line semantics: spec_spi_host/spi_host_spec_model.py.
//
// Revision 2 applies spec_spi_host/AUDIT_01.md section 4.
//
// 1. Layers.
//    1.1 spec_viol / req_viol: the trace contradicts the documentation under every admissible
//        reading. Timing parameters of the text that are stated as minima (CSNLEAD, CSNTRAIL,
//        CSNIDLE) are enforced as minima; the SCK half period is enforced as a minimum (stall
//        readings, STRETCH); the latency from a COMMAND write to the pins is unbounded; sd_o[0]
//        is judged on the line of each sampling edge and on the line before it only (SD_SKEW);
//        received data is judged against both sampling instants that FULLCYC = 1 admits
//        (RX_AMB); the end of the test is not a deadline (EOT_CHECK = 0).
//    1.2 silent_viol / silent_id: deviation from the default reading (silent_defaults.md)
//        without a specification violation.
//    1.3 STRICT = 1: the default reading is the only reading; every silent deviation sets
//        spec_viol (requirements.md 9.3) and the silent outputs stay 0.
//    1.4 After the first specification violation the verdict state is frozen. After cfg_oob no
//        verdict is produced. After the eot line all outputs are frozen (an event after eot
//        sets O4).
//    1.5 exp_csb / exp_sck / exp_sd0: prediction of the default reading for the current line
//        from the history and the events of the current line; exp_valid = {sd0, sck, csb}.
//    1.6 verdict_valid: an admissible eot line has been judged. While it is 0 the trace has no
//        clean verdict (a spec_viol already raised stands). open_id names what is still open:
//        a csb or st_active that never returns keeps eot inadmissible and is NOT a violation;
//        the harness must treat such a trace as unjudged (requirements.md 7a).
//    1.7 viol_prev: the check of the line before a sampling edge is made on the edge line; the
//        violation then concerns the previous line (requirements.md 9.2).
// 2. Sampling (INTERFACE.md section 4): the inputs hold trace line i during cycle i; the verdict
//    of line i is registered at the rising edge that ends cycle i.
// 3. st_txstall, st_rxstall, st_active never serve as a time reference.
// 4. Constraint: 0 <= CMD_LAT_DEF <= 14.
`default_nettype none

module spi_host_spec_oracle #(
  parameter int DOC_VERSION = 0,     // 0: master documentation; 1: earlgrey_1.0.0 documentation
  parameter bit STRICT      = 1'b0,  // 1: single default reading
  parameter bit STRETCH     = 1'b1,  // 1: lengthened SCK phases are specification-clean (A-04)
  parameter bit SD_SKEW     = 1'b1,  // 1: sd_o[0] forced on lines E-1 and E only (A-06)
  parameter bit RX_AMB      = 1'b1,  // 1: FULLCYC = 1 admits both sampling instants (A-08)
  parameter bit EOT_CHECK   = 1'b0,  // 1: REQ-08 / REQ-16 / REQ-18(b) in the specification layer at eot (A-10)
  parameter bit SD32_CHECK  = 1'b1,  // 1: REQ-12 (figures only) in the specification layer (A-09)
  parameter bit RX_CHECK    = 1'b1,  // 0: REQ-13 / REQ-14 not evaluated, RX storage removed
  parameter int CMD_LAT_DEF = 0      // S-01: default lines from a COMMAND write to the fall of csb
) (
  input  logic        clk,
  input  logic        rst_n,
  // static configuration (written before line 0; constant afterwards)
  input  logic        cpol,
  input  logic        cpha,
  input  logic        fullcyc,
  input  logic [3:0]  csnlead,
  input  logic [3:0]  csntrail,
  input  logic [3:0]  csnidle,
  input  logic [15:0] clkdiv,
  // register-side events
  input  logic        tx_wr,
  input  logic [31:0] tx_wdata,
  input  logic [3:0]  tx_be,
  input  logic        cmd_wr,
  input  logic [19:0] cmd_len,
  input  logic [1:0]  cmd_dir,
  input  logic [1:0]  cmd_speed,
  input  logic        cmd_csaat,
  input  logic        rx_rd,
  input  logic [31:0] rx_rdata,
  input  logic        eot,
  // design-reported status
  input  logic        st_txstall,
  input  logic        st_rxstall,
  input  logic        st_active,
  // pins
  input  logic        sck,
  input  logic        csb,
  input  logic [3:0]  sd_o,
  input  logic [3:0]  sd_en,
  input  logic [3:0]  sd_i,
  // oracle outputs
  output logic        spec_viol,
  output logic [18:0] req_viol,
  output logic        silent_viol,
  output logic [13:0] silent_id,
  output logic        cfg_oob,
  output logic [5:0]  oob_id,
  output logic [2:0]  exp_valid,   // {sd_o[0], sck, csb} determined by the default reading
  output logic        exp_csb,
  output logic        exp_sck,
  output logic        exp_sd0,
  output logic        viol_prev,   // the first violation was established for the line before the
                                   // one on which spec_viol rose (deferred check, REQ-10)
  output logic        verdict_valid, // the eot line has been judged and cfg_oob = 0
  output logic [2:0]  open_id      // obligations open after the last judged line: {st_active = 1,
                                   // a received word not read, a command not completed}
);

  localparam logic [1:0] LEAD = 2'd0, HI = 2'd1, LO = 2'd2, TRAIL = 2'd3;
  localparam logic [3:0] LAT  = CMD_LAT_DEF[3:0];
  localparam bit         SKEW_ON    = SD_SKEW & ~STRICT;
  localparam bit         STRETCH_ON = STRETCH & ~STRICT;

  // requirement and silent-default bit positions
  localparam int R01 = 0, R02 = 1, R03 = 2, R04 = 3, R05 = 4, R06 = 5, R07 = 6, R08 = 7, R09 = 8,
                 R10 = 9, R11 = 10, R12 = 11, R13 = 12, R14 = 13, R15 = 14, R16 = 15, R17 = 16,
                 R18 = 17;
  localparam int S01 = 0, S02 = 1, S03 = 2, S04 = 3, S05 = 4, S06 = 5, S07 = 6, S08 = 7, S09 = 8,
                 S10 = 9, S11 = 10, S12 = 11, S13 = 12, S14 = 13;

  function automatic logic txbit(input logic [31:0] w, input logic [4:0] k);
    // serial bit k of a data word, ByteOrder = 1: byte k/8 first, MSB of each byte first
    txbit = w[{k[4:3], ~k[2:0]}];
  endfunction

  function automatic logic [3:0] sat4(input logic [3:0] v);
    sat4 = (v == 4'd15) ? 4'd15 : (v + 4'd1);
  endfunction

  // ---------------------------------------------------------------------------------------
  // State
  // ---------------------------------------------------------------------------------------
  // contract bookkeeping (runs until eot)
  logic        first_q, done_q, p_csb_q, p_sck_q, p_sdi_q, p_act_q, fr_q;
  logic [1:0]  n_tx_q, n_cmd_q, n_rise_q, n_rd_q;   // n_rise, n_rd: saturating at 3
  logic [3:0]  be_q, r8_q;
  logic [31:0] w0_q, w1_q;
  logic [1:0]  len0_q, len1_q;
  logic        bid0_q, bid1_q;
  logic [4:0]  q_q;
  logic [5:0]  oob_q;
  // verdict state (frozen by a violation or by cfg_oob)
  logic [1:0]  n_fall_q, ph_q;
  logic [3:0]  c_q, ic_q, lc0_q, lc1_q, sc_q;
  logic [4:0]  k_q;
  logic        chg_q, seen0_q, seen1_q, b2b_q, rxd0_q, rxd1_q;
  logic [2:0]  fbad_q;   // deviations from the default reading on the previous line:
                         // {sd_en[3:2], sd_en[1:0], sd_o[0]}
  logic        vprev_q;
  logic [31:0] a0_q, a1_q, b0_q, b1_q;
  logic        spec_q;
  logic [18:0] req_q;
  logic [13:0] sil_q;

  // ---------------------------------------------------------------------------------------
  // Derived configuration and line decoding
  // ---------------------------------------------------------------------------------------
  logic [1:0] half;
  logic [3:0] leadmin, trailmin, idlemin;
  assign half     = clkdiv[0] ? 2'd2 : 2'd1;
  assign leadmin  = clkdiv[0] ? {({1'b0, csnlead[1:0]}  + 3'd1), 1'b0} : {1'b0, ({1'b0, csnlead[1:0]}  + 3'd1)};
  assign trailmin = clkdiv[0] ? {({1'b0, csntrail[1:0]} + 3'd1), 1'b0} : {1'b0, ({1'b0, csntrail[1:0]} + 3'd1)};
  assign idlemin  = clkdiv[0] ? {({1'b0, csnidle[1:0]}  + 3'd1), 1'b0} : {1'b0, ({1'b0, csnidle[1:0]}  + 3'd1)};

  logic       s_lead, s_half;
  assign s_lead = 1'b0;   // no-skew forced ranges (SD_SKEW = 0 or STRICT)
  assign s_half = 1'b0;

  logic       sd0, sdi, stall, psck;
  logic [2:0] nev;
  logic [1:0] ncmd;
  assign sd0   = sd_o[0];
  assign sdi   = sd_i[1];
  assign stall = st_txstall | st_rxstall;
  assign psck  = first_q ? sck : p_sck_q;
  assign nev   = {2'b00, tx_wr} + {2'b00, cmd_wr} + {2'b00, rx_rd} + {2'b00, eot};
  assign ncmd  = (n_cmd_q == 2'd2) ? 2'd2 : (n_cmd_q + {1'b0, cmd_wr});

  logic unused_inputs;
  assign unused_inputs = ^{sd_o[3:1], sd_i[3:2], sd_i[0], csnlead[3:2], csntrail[3:2],
                           csnidle[3:2], clkdiv[15:1], cmd_dir[0]};

  // ---------------------------------------------------------------------------------------
  // Out-of-contract conditions (INTERFACE.md section 6)
  // ---------------------------------------------------------------------------------------
  logic [5:0] oob_now;
  logic       be_ok, launch;
  logic [3:0] be_want;
  always_comb begin
    unique case (cmd_len[1:0])
      2'd0:    be_want = 4'b0001;
      2'd1:    be_want = 4'b0011;
      2'd2:    be_want = 4'b0111;
      default: be_want = 4'b1111;
    endcase
  end
  assign be_ok  = (cmd_len[19:2] == 18'd0) && (be_q == be_want);
  assign launch = cpha ? ((psck == cpol) && (sck != cpol)) : ((psck != cpol) && (sck == cpol));
  always_comb begin
    oob_now    = 6'd0;
    oob_now[0] = (csnlead > 4'd3) || (csntrail > 4'd3) || (csnidle > 4'd3) || (clkdiv > 16'd1);
    oob_now[1] = cmd_wr && ((cmd_speed != 2'd0) || cmd_csaat || !cmd_dir[1] ||
                            !((cmd_len == 20'd0) || (cmd_len == 20'd1) || (cmd_len == 20'd3)));
    oob_now[2] = (cmd_wr && ((n_cmd_q >= 2'd2) || (n_tx_q != n_cmd_q + 2'd1) || !be_ok)) ||
                 (tx_wr && ((n_tx_q > n_cmd_q) || (n_tx_q >= 2'd2))) ||
                 (eot && (n_tx_q > n_cmd_q));
    oob_now[3] = (nev > 3'd1) || (first_q && (nev != 3'd0)) ||
                 (eot && (!csb || st_active || (q_q < 5'd16)));
    oob_now[4] = rx_rd && (!fr_q || (r8_q < 4'd8));
    oob_now[5] = !first_q && (sdi != p_sdi_q) && !(csb || p_csb_q || launch);
  end

  logic halted, run;
  assign halted = spec_q | (|oob_q) | done_q;
  assign run    = !halted && (oob_now == 6'd0);

  // ---------------------------------------------------------------------------------------
  // Verdict logic for the current line
  // ---------------------------------------------------------------------------------------
  logic        j_idle, j_txn, pend, idle_ge, due;
  logic [3:0]  lce;
  logic [31:0] w_idle, w_txn;
  logic [1:0]  len_txn;
  logic [4:0]  klast;
  assign j_idle  = n_fall_q[0];
  assign j_txn   = n_fall_q[1];
  assign w_idle  = j_idle ? w1_q : w0_q;
  assign w_txn   = j_txn ? w1_q : w0_q;
  assign len_txn = j_txn ? len1_q : len0_q;
  assign klast   = {len_txn, 3'b111};
  assign pend    = n_fall_q < ncmd;
  assign lce     = (cmd_wr && (n_fall_q == n_cmd_q)) ? 4'd0 : (j_idle ? lc1_q : lc0_q);
  assign idle_ge = (n_rise_q == 2'd0) || (ic_q >= idlemin);
  logic lat_ge;
  if (CMD_LAT_DEF == 0) begin : g_lat0
    assign lat_ge = 1'b1;
  end else begin : g_latn
    assign lat_ge = (lce >= LAT);
  end
  assign due     = pend && lat_ge && idle_ge;

  logic [18:0] req, req_x, e_req;
  logic [13:0] sil;
  logic [1:0]  n_fall_d, ph_d, nbid;
  logic        samp, enk, sdc_f, prev_x;
  logic [1:0]  enc_f;
  logic [3:0]  c_d, ic_d, lc0_d, lc1_d, sc_d;
  logic [4:0]  k_d;
  logic        chg_d, seen0_d, seen1_d, b2b_d;
  logic [2:0]  fbad_d;
  logic        sdc_on, sdc_exp, sdc_forced;     // sd_o[0] comparison of this line
  logic [1:0]  enc;                             // 0: none, 1: silent, 2: forced
  logic        en31_sil;                        // sd_en[3:1] on a line with csb = 1
  logic        a_we, b_we, rxd_set;
  logic [4:0]  ab_k;
  logic        last;
  logic        rd_none, rd_j;
  logic [31:0] rd_a, rd_b, rd_mask, rd_da, rd_db;
  logic [1:0]  rd_len;
  logic        rd_done, seen_last;

  always_comb begin
    req      = 19'd0;
    sil      = 14'd0;
    e_req    = 19'd0;
    n_fall_d = n_fall_q;
    ph_d     = ph_q;
    c_d      = c_q;
    k_d      = k_q;
    ic_d     = sat4(ic_q);
    lc0_d    = sat4(lc0_q);
    lc1_d    = sat4(lc1_q);
    if (cmd_wr) begin
      if (n_cmd_q == 2'd0) lc0_d = 4'd1;
      else                 lc1_d = 4'd1;
    end
    chg_d      = chg_q;
    samp       = 1'b0;   // this line carries a sampling edge
    enk        = 1'b0;   // SD_SKEW = 1: the enables are forced on this line
    prev_x     = 1'b0;
    sc_d       = sat4(sc_q);
    sdc_on     = 1'b0;
    sdc_exp    = 1'b0;
    sdc_forced = 1'b0;
    enc        = 2'd0;
    en31_sil   = 1'b0;
    a_we       = 1'b0;
    b_we       = 1'b0;
    rxd_set    = 1'b0;
    ab_k       = k_q;
    last       = (k_q == klast);

    if (p_csb_q) begin
      if (csb) begin
        // ---- bus idle
        if (n_fall_q == 2'd0) begin
          if (!cpol) begin
            if (sck) req[R01] = 1'b1;
          end else begin
            if (psck && !sck) req[R01] = 1'b1;
            if (!sck) sil[S08] = 1'b1;
            if (!first_q && (psck != sck)) begin
              chg_d = 1'b1;
              sc_d  = 4'd1;
            end
          end
        end else if (sck != cpol) begin
          req[R01] = 1'b1;
        end
        if (due) begin
          if (lce == LAT) sil[S01] = 1'b1;
          if ((n_rise_q != 2'd0) && (ic_q == idlemin)) sil[S02] = 1'b1;
        end
        en31_sil = 1'b1;
      end else begin
        // ---- falling edge of csb
        if (!pend) begin
          req[R04] = 1'b1;
        end else begin
          if ((n_rise_q != 2'd0) && (ic_q < idlemin)) req[R07] = 1'b1;
          if (sck != cpol)       req[R01] = 1'b1;
          else if (psck != cpol) sil[S09] = 1'b1;
          if (!lat_ge) sil[S01] = 1'b1;
          if (chg_q && (sc_q < idlemin)) sil[S09] = 1'b1;
          if ((n_fall_q == 2'd1) && !(seen0_q || st_active)) req[R18] = 1'b1;
          if (!cpha) begin
            sdc_on     = 1'b1;
            sdc_exp    = txbit(w_idle, 5'd0);
            sdc_forced = !s_lead;
            enc        = s_lead ? 2'd1 : 2'd2;
          end else begin
            enc = 2'd1;
          end
        end
        n_fall_d = n_fall_q + 2'd1;
        ph_d     = LEAD;
        c_d      = 4'd1;
        k_d      = 5'd0;
      end
    end else begin
      unique case (ph_q)
        LEAD: begin
          if (csb) begin
            req[R03] = 1'b1;
          end else if (sck == cpol) begin
            if (c_q == leadmin) sil[S03] = 1'b1;
            if (!cpha) begin
              sdc_on     = 1'b1;
              sdc_exp    = txbit(w_txn, 5'd0);
              sdc_forced = (!s_lead || (c_q != 4'd0));
              enc        = sdc_forced ? 2'd2 : 2'd1;
            end else begin
              enc = 2'd1;
            end
            c_d = sat4(c_q);
          end else begin
            if (c_q < leadmin) req[R05] = 1'b1;
            samp       = !cpha;
            enk        = !cpha;
            sdc_on     = 1'b1;
            sdc_exp    = txbit(w_txn, 5'd0);
            sdc_forced = !cpha || !s_half;
            enc        = sdc_forced ? 2'd2 : 2'd1;
            if (!cpha) begin
              a_we = 1'b1;
              b_we = 1'b1;
              ab_k = 5'd0;
            end
            ph_d = HI;
            c_d  = 4'd1;
            k_d  = 5'd0;
          end
        end
        HI: begin
          if (csb) begin
            req[R03] = 1'b1;
          end else if (sck != cpol) begin
            if (c_q == {2'd0, half}) begin
              if (STRETCH_ON) sil[S05] = 1'b1;
              else            req[R02] = 1'b1;
            end
            sdc_on  = 1'b1;
            sdc_exp = txbit(w_txn, k_q);
            enk     = cpha ? (k_q != 5'd0) : !last;
            if (!cpha) begin
              sdc_forced = 1'b0;
              enc        = last ? 2'd1 : 2'd2;
            end else begin
              sdc_forced = (!s_half || (c_q != 4'd0));
              enc        = (sdc_forced || (k_q != 5'd0)) ? 2'd2 : 2'd1;
            end
            c_d = sat4(c_q);
          end else begin
            if (c_q < {2'd0, half}) req[R02] = 1'b1;
            sdc_on = 1'b1;
            samp   = cpha;
            enk    = cpha || !last;
            if (!cpha) begin
              sdc_exp    = txbit(w_txn, last ? k_q : (k_q + 5'd1));
              sdc_forced = !last && !s_half;
              enc        = last ? 2'd1 : 2'd2;
              b_we       = fullcyc;
            end else begin
              sdc_exp    = txbit(w_txn, k_q);
              sdc_forced = 1'b1;
              enc        = 2'd2;
              a_we       = 1'b1;
              b_we       = 1'b1;
              rxd_set    = last;
            end
            ph_d = last ? TRAIL : LO;
            c_d  = 4'd1;
            k_d  = last ? k_q : (k_q + 5'd1);
          end
        end
        LO: begin
          if (csb) begin
            req[R03] = 1'b1;
          end else if (sck == cpol) begin
            if (c_q == {2'd0, half}) begin
              if (STRETCH_ON) sil[S05] = 1'b1;
              else            req[R02] = 1'b1;
            end
            sdc_on = 1'b1;
            if (!cpha) begin
              sdc_exp    = txbit(w_txn, k_q);
              sdc_forced = (!s_half || (c_q != 4'd0));
            end else begin
              sdc_exp    = txbit(w_txn, k_q - 5'd1);
              sdc_forced = 1'b0;
            end
            enc = 2'd2;
            enk = 1'b1;
            c_d = sat4(c_q);
          end else begin
            if (c_q < {2'd0, half}) req[R02] = 1'b1;
            sdc_on     = 1'b1;
            sdc_exp    = txbit(w_txn, k_q);
            sdc_forced = !cpha || !s_half;
            enc        = 2'd2;
            samp       = !cpha;
            enk        = 1'b1;
            if (!cpha) begin
              a_we    = 1'b1;
              b_we    = 1'b1;
              rxd_set = last;
            end else if (fullcyc) begin
              b_we = 1'b1;
              ab_k = k_q - 5'd1;
            end
            ph_d = HI;
            c_d  = 4'd1;
          end
        end
        default: begin  // TRAIL
          if (cpha && fullcyc && (c_q == {2'd0, half})) begin
            b_we = 1'b1;
            ab_k = klast;
          end
          if (sck != cpol) begin
            req[R03] = 1'b1;
          end else if (csb) begin
            if (c_q < trailmin) req[R06] = 1'b1;
            en31_sil = 1'b1;
            ic_d     = 4'd1;
          end else begin
            if (c_q == trailmin) sil[S04] = 1'b1;
            sdc_on     = 1'b1;
            sdc_exp    = txbit(w_txn, klast);
            sdc_forced = 1'b0;
            enc        = 2'd1;
            c_d        = sat4(c_q);
          end
        end
      endcase
    end

    // ---- data line and output enables
    // SD_SKEW = 1: sd_o[0] is forced on the line of each sampling edge (here) and on the line
    // before it (deferred: fbad_q); the enables are forced from the first sampling edge to the
    // last (enk) and on the line before the first (deferred).
    sdc_f  = SKEW_ON ? samp : sdc_forced;
    enc_f  = (enc == 2'd0) ? 2'd0 : (SKEW_ON ? (enk ? 2'd2 : 2'd1) : enc);
    fbad_d = 3'd0;
    if (sdc_on && (sd0 != sdc_exp)) begin
      fbad_d[0] = 1'b1;
      if (sdc_f) begin
        req[R09] = 1'b1;
        req[R10] = 1'b1;
      end else begin
        sil[S06] = 1'b1;
      end
    end
    if (enc_f != 2'd0) begin
      if (sd_en[1:0] != 2'b01) begin
        fbad_d[1] = 1'b1;
        if (enc_f == 2'd2) req[R11] = 1'b1;
        else               sil[S07] = 1'b1;
      end
      if (sd_en[3:2] != 2'b00) begin
        fbad_d[2] = 1'b1;
        if ((enc_f == 2'd2) && SD32_CHECK) req[R12] = 1'b1;
        else                               sil[S07] = 1'b1;
      end
    end
    if (SKEW_ON && samp) begin
      if (fbad_q[0]) begin
        req[R09] = 1'b1;
        req[R10] = 1'b1;
        prev_x   = 1'b1;
      end
      if (fbad_q[1]) begin
        req[R11] = 1'b1;
        prev_x   = 1'b1;
      end
      if (fbad_q[2] && SD32_CHECK) begin
        req[R12] = 1'b1;
        prev_x   = 1'b1;
      end
    end
    if (en31_sil && (sd_en[3:1] != 3'd0)) sil[S07] = 1'b1;

    // ---- status
    if (!csb && !st_active) sil[S10] = 1'b1;
    if (ncmd == 2'd0) begin
      if (st_active || stall) req[R17] = 1'b1;
    end else if (stall) begin
      sil[S12] = 1'b1;
    end
    if ((DOC_VERSION == 0) && b2b_q && (n_fall_q < 2'd2) && p_act_q && !st_active)
      sil[S11] = 1'b1;
    seen0_d = seen0_q | (st_active && (ncmd >= 2'd1));
    seen1_d = seen1_q | (st_active && (ncmd >= 2'd2));
    b2b_d   = b2b_q | (cmd_wr && (n_cmd_q == 2'd1) && (n_rise_q == 2'd0) && !(!p_csb_q && csb));

    // ---- RXDATA read
    rd_none = 1'b1;
    rd_j    = 1'b0;
    if (n_rd_q == 2'd0) begin
      if ((n_cmd_q >= 2'd1) && bid0_q) begin
        rd_none = 1'b0;
        rd_j    = 1'b0;
      end else if ((n_cmd_q == 2'd2) && bid1_q) begin
        rd_none = 1'b0;
        rd_j    = 1'b1;
      end
    end else if (n_rd_q == 2'd1) begin
      if ((n_cmd_q == 2'd2) && bid0_q && bid1_q) begin
        rd_none = 1'b0;
        rd_j    = 1'b1;
      end
    end
    rd_a    = rd_j ? a1_q : a0_q;
    rd_b    = rd_j ? b1_q : b0_q;
    rd_len  = rd_j ? len1_q : len0_q;
    rd_done = rd_j ? rxd1_q : rxd0_q;
    unique case (rd_len)
      2'd0:    rd_mask = 32'h0000_00FF;
      2'd1:    rd_mask = 32'h0000_FFFF;
      2'd2:    rd_mask = 32'h00FF_FFFF;
      default: rd_mask = 32'hFFFF_FFFF;
    endcase
    rd_da = (rx_rdata ^ rd_a) & rd_mask;
    rd_db = (rx_rdata ^ rd_b) & rd_mask;
    if (rx_rd) begin
      if (rd_none || !rd_done) begin
        req[R15] = 1'b1;
      end else if (RX_CHECK) begin
        if ((rx_rdata & ~rd_mask) != 32'd0) req[R14] = 1'b1;
        if ((rd_da & rd_db) != 32'd0) begin
          req[R13] = 1'b1;
        end else if (rd_da != 32'd0) begin
          if (RX_AMB) sil[S13] = 1'b1;
          else        req[R13] = 1'b1;
        end
      end
    end

    // ---- end of test
    nbid      = {1'b0, (n_cmd_q >= 2'd1) && bid0_q} + {1'b0, (n_cmd_q == 2'd2) && bid1_q};
    seen_last = (ncmd == 2'd2) ? seen1_d : seen0_d;
    if (eot) begin
      if (n_rise_q < ncmd) e_req[R08] = 1'b1;
      if (n_rd_q < nbid)   e_req[R16] = 1'b1;
      if ((ncmd != 2'd0) && (n_rise_q >= ncmd) && !seen_last) e_req[R18] = 1'b1;
      if (EOT_CHECK || STRICT) req = req | e_req;
      else if (e_req != 19'd0) sil[S14] = 1'b1;
    end

    // ---- STRICT: the default reading is the only reading
    req_x = req;
    if (STRICT) begin
      if (sil[S01]) req_x[R04] = 1'b1;
      if (sil[S02]) req_x[R07] = 1'b1;
      if (sil[S03]) req_x[R05] = 1'b1;
      if (sil[S04]) req_x[R06] = 1'b1;
      if (sil[S05]) req_x[R02] = 1'b1;
      if (sil[S06]) begin
        req_x[R09] = 1'b1;
        req_x[R10] = 1'b1;
      end
      if (sil[S07]) req_x[R11] = 1'b1;
      if (sil[S08] || sil[S09]) req_x[R01] = 1'b1;
      if (sil[S10] || sil[S11]) req_x[R18] = 1'b1;
      if (sil[S12]) req_x[R17] = 1'b1;
      if (sil[S13]) req_x[R13] = 1'b1;
    end
  end

  // RX candidate words
  logic [31:0] a0_d, a1_d, b0_d, b1_d;
  logic [4:0]  ab_pos;
  assign ab_pos = {ab_k[4:3], ~ab_k[2:0]};
  always_comb begin
    a0_d = a0_q;
    a1_d = a1_q;
    b0_d = b0_q;
    b1_d = b1_q;
    if (RX_CHECK && !p_csb_q) begin
      if (a_we) begin
        if (j_txn) a1_d[ab_pos] = sdi;
        else       a0_d[ab_pos] = sdi;
      end
      if (b_we) begin
        if (j_txn) b1_d[ab_pos] = sdi;
        else       b0_d[ab_pos] = sdi;
      end
    end
  end

  // ---------------------------------------------------------------------------------------
  // Registers
  // ---------------------------------------------------------------------------------------
  always_ff @(posedge clk) begin
    if (!rst_n) begin
      first_q  <= 1'b1;
      done_q   <= 1'b0;
      p_csb_q  <= 1'b1;
      p_sck_q  <= 1'b0;
      p_sdi_q  <= 1'b0;
      p_act_q  <= 1'b0;
      fr_q     <= 1'b0;
      n_tx_q   <= 2'd0;
      n_cmd_q  <= 2'd0;
      be_q     <= 4'd0;
      r8_q     <= 4'd0;
      w0_q     <= 32'd0;
      w1_q     <= 32'd0;
      len0_q   <= 2'd0;
      len1_q   <= 2'd0;
      bid0_q   <= 1'b0;
      bid1_q   <= 1'b0;
      q_q      <= 5'd16;
      oob_q    <= 6'd0;
      n_fall_q <= 2'd0;
      n_rise_q <= 2'd0;
      n_rd_q   <= 2'd0;
      ph_q     <= LEAD;
      c_q      <= 4'd0;
      ic_q     <= 4'd0;
      lc0_q    <= 4'd0;
      lc1_q    <= 4'd0;
      sc_q     <= 4'd0;
      k_q      <= 5'd0;
      chg_q    <= 1'b0;
      fbad_q   <= 3'd0;
      vprev_q  <= 1'b0;
      seen0_q  <= 1'b0;
      seen1_q  <= 1'b0;
      b2b_q    <= 1'b0;
      rxd0_q   <= 1'b0;
      rxd1_q   <= 1'b0;
      a0_q     <= 32'd0;
      a1_q     <= 32'd0;
      b0_q     <= 32'd0;
      b1_q     <= 32'd0;
      spec_q   <= 1'b0;
      req_q    <= 19'd0;
      sil_q    <= 14'd0;
    end else if (done_q) begin
      if (nev != 3'd0) oob_q[3] <= 1'b1;
    end else begin
      // ---- verdict state
      if (run) begin
        if (req_x != 19'd0) begin
          spec_q  <= 1'b1;
          req_q   <= req_q | req_x;
          vprev_q <= prev_x;
        end else begin
          if (!STRICT) sil_q <= sil_q | sil;
          n_fall_q <= n_fall_d;
          ph_q     <= ph_d;
          c_q      <= c_d;
          k_q      <= k_d;
          ic_q     <= ic_d;
          lc0_q    <= lc0_d;
          lc1_q    <= lc1_d;
          chg_q    <= chg_d;
          fbad_q   <= fbad_d;
          sc_q     <= sc_d;
          seen0_q  <= seen0_d;
          seen1_q  <= seen1_d;
          b2b_q    <= b2b_d;
          a0_q     <= a0_d;
          a1_q     <= a1_d;
          b0_q     <= b0_d;
          b1_q     <= b1_d;
          if (rxd_set && !p_csb_q) begin
            if (j_txn) rxd1_q <= 1'b1;
            else       rxd0_q <= 1'b1;
          end
        end
      end
      // ---- contract bookkeeping
      oob_q <= oob_q | oob_now;
      if (tx_wr && (n_tx_q < 2'd2)) begin
        if (n_tx_q == 2'd0) w0_q <= tx_wdata;
        else                w1_q <= tx_wdata;
        be_q   <= tx_be;
        n_tx_q <= n_tx_q + 2'd1;
      end
      if (cmd_wr && (n_cmd_q < 2'd2)) begin
        if (n_cmd_q == 2'd0) begin
          len0_q <= cmd_len[1:0];
          bid0_q <= (cmd_dir == 2'd3);
        end else begin
          len1_q <= cmd_len[1:0];
          bid1_q <= (cmd_dir == 2'd3);
        end
        n_cmd_q <= n_cmd_q + 2'd1;
      end
      if (!csb || st_active || (nev != 3'd0)) q_q <= 5'd1;
      else if (q_q != 5'd16)                  q_q <= q_q + 5'd1;
      if (fr_q) begin
        if (r8_q != 4'd8) r8_q <= r8_q + 4'd1;
      end else if (!p_csb_q && csb) begin
        fr_q <= 1'b1;
        r8_q <= 4'd1;
      end
      if (!p_csb_q && csb && (n_rise_q != 2'd3)) n_rise_q <= n_rise_q + 2'd1;
      if (rx_rd && (n_rd_q != 2'd3))             n_rd_q   <= n_rd_q + 2'd1;
      p_csb_q <= csb;
      p_sck_q <= sck;
      p_sdi_q <= sdi;
      p_act_q <= st_active;
      first_q <= 1'b0;
      if (eot) done_q <= 1'b1;
    end
  end

  // ---------------------------------------------------------------------------------------
  // Outputs
  // ---------------------------------------------------------------------------------------
  assign spec_viol   = spec_q;
  assign req_viol    = req_q;
  assign silent_id   = sil_q;
  assign silent_viol = |sil_q;
  assign oob_id      = oob_q;
  assign cfg_oob     = |oob_q;
  assign viol_prev     = vprev_q;
  assign verdict_valid = done_q & ~(|oob_q);
  assign open_id       = {p_act_q, (n_rd_q < nbid), (n_rise_q < n_cmd_q) | ~p_csb_q};

  // default-reading prediction for the current line
  logic e_lead, e_half, e_trail;
  assign e_lead  = (c_q >= leadmin);
  assign e_half  = (c_q >= {2'd0, half});
  assign e_trail = (c_q >= trailmin);
  always_comb begin
    exp_valid = 3'b000;
    exp_csb   = 1'b0;
    exp_sck   = 1'b0;
    exp_sd0   = 1'b0;
    if (!halted) begin
      exp_valid = 3'b111;
      exp_sck   = cpol;
      if (p_csb_q) begin
        exp_csb = !due;
        if (due && !cpha) begin
          exp_sd0 = txbit(w_idle, 5'd0);
        end else begin
          exp_valid[2] = 1'b0;
        end
      end else begin
        unique case (ph_q)
          LEAD: begin
            exp_sck = cpol ^ e_lead;
            if (!cpha || e_lead) exp_sd0 = txbit(w_txn, 5'd0);
            else                 exp_valid[2] = 1'b0;
          end
          HI: begin
            exp_sck = cpol ^ !e_half;
            exp_sd0 = txbit(w_txn, (e_half && !cpha && !last) ? (k_q + 5'd1) : k_q);
          end
          LO: begin
            exp_sck = cpol ^ e_half;
            exp_sd0 = txbit(w_txn, (!cpha || e_half) ? k_q : (k_q - 5'd1));
          end
          default: begin
            exp_csb = e_trail;
            if (e_trail) exp_valid[2] = 1'b0;
            else         exp_sd0 = txbit(w_txn, klast);
          end
        endcase
      end
    end
  end

endmodule

`default_nettype wire
