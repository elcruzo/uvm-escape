// cs_conf_free: product machine of experiment E08 (soundness direction, free pins).
//
//   oracle  spec_csrng/csrng_spec_oracle.sv            (documentation only; read unchanged)
//   port    checker_models/csrng/csrng_checker_<v>.sv  (monitor + scoreboard port; read unchanged,
//           or a modified COPY for the planted-defect control)
//
// There is no CSRNG RTL in this machine.  Every design-side pin is a free top-level input.
// Solver step 0 is the reset step (rst_n = 0); trace line i is solver step i + 1.  Every
// bookkeeping register below is cleared in the reset step.
//
// Timing.  The port's outputs are combinational "after line i" values in step i + 1; the oracle
// registers its verdict for line i at the edge that ends it, so it is visible in step i + 2.  The
// port outputs are registered once (suffix _q) so that both describe the same lines.  The query is
// evaluated in the step after the registered end-of-trace marker (eot_q).
//
// Defines (set by run_cs.py):
//   CHECKER_EG          earlgrey_1.0.0 port and DOC_VERSION = 1 (default: master, DOC_VERSION = 0)
//   Q_<NAME>            the one assertion of this run (see the end of the file)
//   A_ARB               arb_idx = 0 on every line
//   A_GRAM              scn_oob[0] = 0 (grammar of csrng_cmds_vseq) and RESEED_INTERVAL = 0xFFFFFFFF
//   A_RI_SMALL          (without A_GRAM) RESEED_INTERVAL in {1, 2, 0xFFFFFFFF}
//   A_SEQ               the requester is the regression sequence (see below)
//   A_DONE              on the eot line no command is incomplete or unacknowledged (sequence view)
//   A_ESLAT             es_ack only in a cycle after a cycle with es_req (pull device driver)
//   A_NOWAIT            genbits_ready = 1 on every line
//   A_NOFORCE / A_FORCE fips forcing off / on
//   A_L2 / A_L3         layers L2 (interface assertions) and L3 (sequence self-check) are silent
//   A_SEEDWIN           seed handshakes only inside the window of an Instantiate or Reseed, one each
//   A_NORACE            no acknowledgement on a line on which genbits_valid rises
//   A_NOB               no header with acmd bit 3 set
//   A_NOSTRAY           no acknowledgement on or before the last-word line of its command, none idle
//   A_STSREG            csrng_rsp_sts changes only on an acknowledgement line
//   A_GBLATE            genbits_valid low on every command-word line
//   A_GBGAP             genbits_valid low on the line after a genbits transfer
//   A_GBLATE2           genbits_valid low from a header up to and including the last word
//   A_HELD              genbits_valid, tag and flag are held while a word waits (silent defaults
//                       S-05..S-07 as assumptions)
// Parameters (macros V_<NAME>, e.g. -DV_NC=4) P_NC, P_GL, P_NS (port bounds B1..B3), P_CLEN (largest clen), P_STRICT, P_ERR_TAINT,
// P_FIPS_CONST, P_INST_SEQ_ONLY, P_REQ (REQ id selected by Q_REQ), P_MINCMP.
`default_nettype none
`ifndef V_NC
 `define V_NC 3
`endif
`ifndef V_GL
 `define V_GL 1
`endif
`ifndef V_NS
 `define V_NS 2
`endif
`ifndef V_CLEN
 `define V_CLEN 0
`endif
`ifndef V_STRICT
 `define V_STRICT 0
`endif
`ifndef V_ERR_TAINT
 `define V_ERR_TAINT 1
`endif
`ifndef V_FIPS_CONST
 `define V_FIPS_CONST 0
`endif
`ifndef V_INST_SEQ_ONLY
 `define V_INST_SEQ_ONLY 0
`endif
`ifndef V_REQ
 `define V_REQ 1
`endif
`ifndef V_MINCMP
 `define V_MINCMP 1
`endif
module cs_conf_free #(
  parameter int unsigned P_NC = `V_NC,
  parameter int unsigned P_GL = `V_GL,
  parameter int unsigned P_NS = `V_NS,
  parameter int unsigned P_CLEN = `V_CLEN,
  parameter bit          P_STRICT = `V_STRICT,
  parameter bit          P_ERR_TAINT = `V_ERR_TAINT,
  parameter bit          P_FIPS_CONST = `V_FIPS_CONST,
  parameter bit          P_INST_SEQ_ONLY = `V_INST_SEQ_ONLY,
  parameter int unsigned P_REQ = `V_REQ,
  parameter int unsigned P_MINCMP = `V_MINCMP
) (
  input wire        clk,
  // requester and entropy-source side
  input wire        req_valid,
  input wire [31:0] req_bus,
  input wire        gb_ready,
  input wire        es_ack,
  input wire        es_fips,
  // design side (free: no RTL)
  input wire        req_ready,
  input wire        rsp_ack,
  input wire [2:0]  rsp_sts,
  input wire        gb_valid,
  input wire        gb_fips,
  input wire [2:0]  gb_tag,
  input wire        es_req,
  // checker side
  input wire [1:0]  arb_idx,
  input wire        eot,
  // static configuration (assumed constant below)
  input wire        fips_force_en,
  input wire        fips_force,
  input wire [1:0]  ri_sel
);
  // ---------------------------------------------------------------- reset: step 0 only
  reg started = 1'b0;
  always @(posedge clk) started <= 1'b1;
  wire rst_n = started;

  wire [31:0] reseed_interval =
`ifdef A_GRAM
      32'hFFFF_FFFF;
`elsif A_RI_SMALL
      (ri_sel == 2'd1) ? 32'd1 : (ri_sel == 2'd2) ? 32'd2 : 32'hFFFF_FFFF;
`else
      32'hFFFF_FFFF;
`endif

  // ---------------------------------------------------------------- oracle
  wire        spec_viol, silent_viol, o_cfg_oob, exp_sts_valid, exp_fips, exp_fips_valid;
  wire [25:0] req_viol;
  wire [23:0] silent_id;
  wire [2:0]  o_exp_sts;
  csrng_spec_oracle #(
`ifdef CHECKER_EG
    .DOC_VERSION(1),
`else
    .DOC_VERSION(0),
`endif
    .STRICT(P_STRICT), .ERR_TAINT(P_ERR_TAINT), .FIPS_CONST(P_FIPS_CONST),
    .INST_SEQ_ONLY(P_INST_SEQ_ONLY), .CNT_W(4)
  ) u_oracle (
    .clk(clk), .rst_n(rst_n), .enable(1'b1), .fips_force_en(fips_force_en), .fips_force(fips_force),
    .reseed_interval(reseed_interval),
    .req_valid(req_valid), .req_bus(req_bus), .gb_ready(gb_ready),
    .req_ready(req_ready), .rsp_ack(rsp_ack), .rsp_sts(rsp_sts),
    .gb_valid(gb_valid), .gb_fips(gb_fips), .gb_tag(gb_tag),
    .es_req(es_req), .es_ack(es_ack), .es_fips(es_fips),
    .spec_viol(spec_viol), .req_viol(req_viol), .silent_viol(silent_viol), .silent_id(silent_id),
    .cfg_oob(o_cfg_oob), .exp_sts(o_exp_sts), .exp_sts_valid(exp_sts_valid),
    .exp_fips(exp_fips), .exp_fips_valid(exp_fips_valid));

  // ---------------------------------------------------------------- checker port
  wire        chk_err, item_valid, chk_blocked, gen_open, c_cfg_oob, bound_oob, hist_oob, sb_inst,
              sb_compl, hist_eq;
  wire [31:0] n_compared, n_words, n_ignored, n_items;
  wire [2:0]  scn_oob, err_kind, c_exp_sts;
  wire [15:0] err_line;
`ifdef CHECKER_EG
  csrng_checker_eg
`else
  csrng_checker_master
`endif
  #(.NC(P_NC), .GL(P_GL), .NS(P_NS), .DEBUG(1'b0)) u_chk (
    .clk(clk), .rst_n(rst_n), .enable(1'b1), .fips_force_en(fips_force_en), .fips_force(fips_force),
    .reseed_interval(reseed_interval),
    .req_valid(req_valid), .req_bus(req_bus), .gb_ready(gb_ready),
    .req_ready(req_ready), .rsp_ack(rsp_ack), .rsp_sts(rsp_sts),
    .gb_valid(gb_valid), .gb_fips(gb_fips), .gb_tag(gb_tag),
    .es_req(es_req), .es_ack(es_ack), .es_fips(es_fips), .arb_idx(arb_idx), .eot(eot),
    .chk_err(chk_err), .item_valid(item_valid), .n_compared(n_compared), .n_words(n_words),
    .n_ignored(n_ignored), .n_items(n_items), .chk_blocked(chk_blocked), .gen_open(gen_open),
    .cfg_oob(c_cfg_oob), .scn_oob(scn_oob), .bound_oob(bound_oob), .hist_oob(hist_oob),
    .err_kind(err_kind), .err_line(err_line), .exp_sts(c_exp_sts), .sb_inst(sb_inst),
    .sb_compl(sb_compl), .hist_eq(hist_eq));

  // ---------------------------------------------------------------- bookkeeping (cleared in reset)
  reg        eot_q, eot_seen_q, chk_err_q, sv_q, cmp_line_q, cmp_after_q, blocked_q, open_q;
  reg        cmp_strict_q;    // a comparison on a line strictly after the violation line (Q_REQS)
  reg [7:0]  ncmp_q, nitem_q, nign_q;
  reg [2:0]  ekind_q, scn_q;
  reg [25:0] first_req_q;
  reg        ffe_q, ff_q, cfg_init_q;
  reg [1:0]  ri_q;
  // requester-side command parser (same grammar as the port: header, then clen words)
  reg [3:0]  rx_left_q;
  reg        cplt_q;          // a complete command has been transferred and its acknowledgement
                              // has not been consumed by the sequence (A_SEQ view)
  reg        win_q;           // a header has been transferred and no acknowledgement has followed
  reg        win_seed_q;      // the command of the window is an Instantiate or Reseed
  reg        win_got_q;       // a seed handshake has occurred in the window
  reg        stray_q;         // an acknowledgement the sequence does not wait for has occurred
  reg        pv_gv_q, pv_gx_q, pv_gf_q, pv_esr_q, pv_esa_q;
  reg [2:0]  pv_tag_q, pv_sts_q;

  wire xfer   = req_valid && req_ready;
  wire is_hdr = xfer && (rx_left_q == 4'd0);
  wire last_w = xfer && ((rx_left_q == 4'd1) || (is_hdr && (req_bus[7:4] == 4'd0)));
  wire stray  = rsp_ack && !cplt_q;       // includes an acknowledgement on the last-word line

  always @(posedge clk) begin
    if (!rst_n) begin
      eot_q <= 1'b0; eot_seen_q <= 1'b0; chk_err_q <= 1'b0; sv_q <= 1'b0; cmp_line_q <= 1'b0;
      cmp_after_q <= 1'b0; blocked_q <= 1'b0; open_q <= 1'b0; cmp_strict_q <= 1'b0;
      ncmp_q <= 8'd0; nitem_q <= 8'd0; nign_q <= 8'd0; ekind_q <= 3'd0; scn_q <= 3'd0;
      first_req_q <= 26'd0; ffe_q <= 1'b0; ff_q <= 1'b0; ri_q <= 2'd0; cfg_init_q <= 1'b0;
      rx_left_q <= 4'd0; cplt_q <= 1'b0; stray_q <= 1'b0;
      win_q <= 1'b0; win_seed_q <= 1'b0; win_got_q <= 1'b0;
      pv_gv_q <= 1'b0; pv_gx_q <= 1'b0; pv_gf_q <= 1'b0; pv_tag_q <= 3'd0; pv_esr_q <= 1'b0;
      pv_esa_q <= 1'b0; pv_sts_q <= 3'd0;
    end else begin
      eot_q      <= eot;
      eot_seen_q <= eot_seen_q | eot;
      chk_err_q  <= chk_err;
      ncmp_q     <= n_compared[7:0];
      nitem_q    <= n_items[7:0];
      nign_q     <= n_ignored[7:0];
      ekind_q    <= err_kind;
      scn_q      <= scn_oob;
      blocked_q  <= chk_blocked;
      open_q     <= gen_open;
      cmp_line_q <= (n_compared[7:0] != ncmp_q);
      sv_q       <= spec_viol;
      if (spec_viol && !sv_q) first_req_q <= req_viol;
      // a comparison on line i is "at or after the violation" if the oracle has reported a
      // violation on a line <= i.  In this step spec_viol covers the lines up to the one whose
      // comparisons cmp_line_q reports.
      if (spec_viol && cmp_line_q) cmp_after_q <= 1'b1;
      // The SV port shows the comparisons that a seed handshake releases one line late
      // (FIDELITY.md 2.4), so cmp_after_q can count a comparison of the line before the violation.
      // cmp_strict_q requires the port's comparison one line later still: sv_q is the verdict up
      // to the line before the one cmp_line_q reports.
      if (sv_q && cmp_line_q) cmp_strict_q <= 1'b1;
      ffe_q <= fips_force_en; ff_q <= fips_force; ri_q <= ri_sel; cfg_init_q <= 1'b1;
      if (is_hdr)    rx_left_q <= req_bus[7:4];
      else if (xfer) rx_left_q <= rx_left_q - 4'd1;
      if (last_w)                   cplt_q <= 1'b1;
      else if (rsp_ack && cplt_q)   cplt_q <= 1'b0;
      if (stray) stray_q <= 1'b1;
      if (is_hdr) begin
        win_q <= !rsp_ack; win_seed_q <= (req_bus[3:0] == 4'd1) || (req_bus[3:0] == 4'd2); win_got_q <= es_req && es_ack;
      end else begin
        if (rsp_ack) win_q <= 1'b0;
        if (es_req && es_ack) win_got_q <= 1'b1;
      end
      pv_gv_q <= gb_valid; pv_gx_q <= gb_valid && gb_ready; pv_gf_q <= gb_fips; pv_tag_q <= gb_tag;
      pv_esr_q <= es_req; pv_esa_q <= es_ack; pv_sts_q <= rsp_sts;
    end
  end

  // ---------------------------------------------------------------- assumptions
  always @(posedge clk) begin
    if (rst_n) begin
      // port bounds B0..B4 and the oracle's configuration set
      assume (!c_cfg_oob);
      assume (!o_cfg_oob);
      // obligations E1, E2, E4 of the environment (INTERFACE.md 2.1): scn_oob[1]
      assume (!scn_oob[1]);
      // canonical trace conventions (INTERFACE.md Section 6)
      assume (req_valid || (req_bus == 32'd0));
      assume (req_bus[31:24] == 8'd0);
      assume (gb_valid || (gb_tag == 3'd0));
      assume (es_ack || !es_fips);
      // static configuration
      if (cfg_init_q) assume ((fips_force_en == ffe_q) && (fips_force == ff_q) && (ri_sel == ri_q));
      assume (ri_sel != 2'd3);
      // bound on clen
      if (req_valid && (rx_left_q == 4'd0)) assume (req_bus[7:4] <= P_CLEN);
      // one end-of-trace marker; nothing is presented after it
      assume (!(eot && eot_seen_q));
`ifdef A_ARB
      assume (arb_idx == 2'd0);
`endif
`ifdef A_GRAM
      assume (!scn_oob[0]);
`endif
`ifdef A_SEQ
      // The regression sequence (csrng_cmds_vseq.sv:127-139, csrng_base_vseq.sv:116-131) issues the
      // next command in the time step in which it sees an acknowledgement, and waits for the
      // next acknowledgement from then on.  An acknowledgement that arrives before the last word
      // of the command the sequence is sending (or with none sent) is taken for that command's.
      // Such a trace continues as written only if no further command follows.  "stray": an
      // acknowledgement on a line on which no completely transferred command awaits one.
      // No request-side activity follows it on a later line (restrictive: the traces admitted are a
      // subset of those the sequence produces).
      assume (!(stray_q && req_valid));
`endif
`ifdef A_DONE
      // at the end of the trace the sequence waits for nothing: every command is complete and its
      // acknowledgement has been taken (otherwise the real test does not end on this trace)
      if (eot) assume (!req_valid && (rx_left_q == 4'd0) && (!cplt_q || rsp_ack));
`endif
`ifdef A_ESLAT
      assume (!es_ack || pv_esr_q);
`endif
`ifdef A_NOWAIT
      assume (gb_ready);
`endif
`ifdef A_NOFORCE
      assume (!(fips_force_en && fips_force));
`endif
`ifdef A_FORCE
      assume (fips_force_en && fips_force);
`endif
`ifdef A_L2
      // the interface assertions of push_pull_if (L2) hold on the design-driven signals:
      // genbits valid held until ready with genbits_bus (tag) stable (push_pull_if.sv:120-125;
      // genbits_fips is not connected, csrng_if.sv:50); entropy request held until its
      // acknowledgement (push_pull_if.sv:157-166)
      if (pv_gv_q && !pv_gx_q) assume (gb_valid && (gb_tag == pv_tag_q));
      if (pv_esr_q && !pv_esa_q) assume (es_req);
`endif
`ifdef A_L3
      // the self-check of the sequence (csrng_base_vseq.sv:130, earlgrey :124) passes: status 0
      // at every acknowledgement the sequence takes
      assume (!(rsp_ack && cplt_q && (rsp_sts != 3'd0)));
`endif
`ifdef A_SEEDWIN
      // Port audit C1 (checker_models/csrng/AUDIT_01.md 5.2): the port is wrong, without a flag,
      // when the scoreboard consumes a seed that the reference history attributes to no command or
      // to another one.  Excluded here: a seed handshake outside the window of an Instantiate or
      // Reseed (header line to acknowledgement line), and a second handshake in one window.
      if (es_req && es_ack) begin
        if (is_hdr) assume ((req_bus[3:0] == 4'd1) || (req_bus[3:0] == 4'd2));
        else        assume (win_q && win_seed_q && !win_got_q);
      end
`endif
`ifdef A_NORACE
      // Port audit C2: an acknowledgement on a line on which genbits_valid rises makes the verdict
      // depend on the simulator's process order (M mon:76-93).  Excluded.
      assume (!(rsp_ack && gb_valid && !pv_gv_q));
`endif
`ifdef A_NOB
      // Replay audit R1: a header with acmd bit 3 set gives false INVALID replay runs.  Excluded.
      if (req_valid && (rx_left_q == 4'd0)) assume (!req_bus[3]);
`endif
`ifdef A_NOSTRAY
      // every acknowledgement answers a completely transferred command (no acknowledgement on or
      // before the line of a command's last word, none without a command)
      assume (!stray);
`endif
`ifdef A_STSREG
      // csrng_rsp_sts behaves like a register written by the acknowledgement: it changes only on
      // an acknowledgement line (both RTL versions: csrng_cmd_stage.sv master :563-570, earlgrey :534-540)
      assume (rsp_ack || (rsp_sts == pv_sts_q));
`endif
`ifdef A_GBLATE
      // genbits_valid is low on every line that transfers a command word (silent default S-03)
      assume (!(gb_valid && xfer));
`endif
`ifdef A_GBGAP
      // genbits_valid is low on the line after a genbits transfer (measured on the unmodified RTL of
      // both versions: rtl_harness/csrng/README.md Section 6; not a documented requirement)
      assume (!(gb_valid && pv_gx_q));
`endif
`ifdef A_GBLATE2
      // genbits_valid is low from the header of a command up to and including its last word
      // (silent default S-03); equal to A_GBLATE when no command has data words
      assume (!(gb_valid && (xfer || (rx_left_q != 4'd0))));
`endif
`ifdef A_HELD
      if (pv_gv_q && !pv_gx_q) assume (gb_valid && (gb_tag == pv_tag_q) && (gb_fips == pv_gf_q));
`endif
    end
  end

  // ---------------------------------------------------------------- queries (one per run)
  // Final step: the step after eot_q, i.e. two steps after the eot line; the oracle verdict of the
  // eot line is then visible and the registered port outputs are those of the eot line.
  reg fin_q;
  always @(posedge clk) fin_q <= rst_n ? eot_q : 1'b0;
  wire acc   = fin_q && !chk_err_q;
  wire esc   = acc && spec_viol && cmp_after_q;
  always @(posedge clk) begin
    if (rst_n) begin
`ifdef Q_ESC
      q_esc: assert (!esc);
`endif
`ifdef Q_REQ
      q_req: assert (!(esc && first_req_q[P_REQ - 1]));
`endif
`ifdef Q_REQS
      q_reqs: assert (!(acc && spec_viol && cmp_strict_q && first_req_q[P_REQ - 1]));
`endif
`ifdef Q_REQT
      // final form of the guarantee queries: no report, the scoreboard is not in the seed wait and
      // no collection is open on the eot line (the replay verdict would be ACCEPT, not TIMEOUT),
      // and an item is compared strictly after the violation line
      q_reqt: assert (!(acc && !blocked_q && !open_q && spec_viol && cmp_strict_q && first_req_q[P_REQ - 1]));
`endif
`ifdef Q_REQ_NOSIL
      // the same cell, without any silent-layer deviation before the violation
      q_req_nosil: assert (!(esc && first_req_q[P_REQ - 1] && !silent_viol));
`endif
`ifdef Q_REQ_ANYCMP
      // accepted with the violation, without the "compared at or after" requirement
      q_req_anycmp: assert (!(acc && spec_viol && first_req_q[P_REQ - 1] && (ncmp_q >= P_MINCMP)));
`endif
`ifdef Q_G
      // stronger form: accepted with the violation, every item processed, no collection open
      q_g: assert (!(acc && spec_viol && first_req_q[P_REQ - 1] && (nign_q == 8'd0) && !open_q && (ncmp_q >= P_MINCMP)));
`endif
`ifdef Q_REJ
      // non-vacuity of a guarantee: a REJECTED trace with this first violation exists in the space
      q_rej: assert (!(fin_q && chk_err_q && spec_viol && first_req_q[P_REQ - 1]));
`endif
`ifdef Q_CLEAN
      // vacuity: an accepted trace, clean on both layers, with P_MINCMP comparisons, exists
      q_clean: assert (!(acc && !spec_viol && !silent_viol && (ncmp_q >= P_MINCMP) && (nign_q == 8'd0)));
`endif
`ifdef Q_FA
      // completeness direction on free pins: rejected, clean on both layers (candidate only)
      q_fa: assert (!(fin_q && chk_err_q && !spec_viol && !silent_viol && (ekind_q == P_REQ)));
`endif
`ifdef Q_FA_SPEC
      q_fa_spec: assert (!(fin_q && chk_err_q && !spec_viol && (ekind_q == P_REQ)));
`endif
`ifdef Q_SILENT_ESC
      // silent-layer observation: accepted, compared, specification-clean, silent id P_REQ set
      q_silent: assert (!(acc && !spec_viol && silent_id[P_REQ - 1] && (ncmp_q >= P_MINCMP)));
`endif
    end
  end
endmodule
`default_nettype wire
