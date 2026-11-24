// Synthesizable port of the OpenTitan CSRNG UVM checker (monitor + scoreboard), *earlgrey_1.0.0*
// version (lowRISC/opentitan 5f6c2406208a86f0c9e5b9fc4893ed08c0912d1f), scenario v1 of
// harness/csrng/SCENARIO.md Section 6: hardware application interface 0, CSRNG enabled throughout.
//   artifacts/opentitan_csrng/earlgrey_1.0.0/csrng_agent/csrng_monitor.sv           (monitor,    "E mon:")
//   artifacts/opentitan_csrng/earlgrey_1.0.0/csrng_agent/csrng_if.sv                (interface,  "E if:")
//   artifacts/opentitan_csrng/earlgrey_1.0.0/push_pull_agent/push_pull_monitor.sv   (bus monitor,"E ppm:")
//   artifacts/opentitan_csrng/earlgrey_1.0.0/dv/env/csrng_scoreboard.sv             (scoreboard, "E scb:")
// Citations of the master files ("M ...") are given beside them; the two ports differ in the
// module name and in the localparam IS_MASTER only (three statements of the Generate step:
// E scb:546-549 has no check of cfg.status and no early return for glen = 0; the status
// INVALID_CMD_SEQ is set by the ctr_drbg_update call at E scb:575 through E scb:458-460).
// The monitor of this version normalises flag0 to MuBi4True / MuBi4False (E mon:69-73); the
// scoreboard reads only flags != MuBi4True (E scb:640,681), so the port stores one bit.
//
// FIDELITY: the behaviour of the UVM code is reproduced as-is, including apparent defects.
// chk_err is sticky and becomes 1 when the scoreboard would execute `uvm_fatal: the status
// comparison (M scb:643, E scb:629), the data comparison (M scb:678, E scb:660), the FIPS
// comparison (M scb:680, E scb:662), or the arbiter-index check of collect_seeds (M scb:618-622,
// E scb:608-610).  check_phase contains no check (M scb:440-443, E scb:429-432): eot raises
// nothing.  Mapping table, abstractions, start-up state, hypotheses:
// checker_models/csrng/FIDELITY.md.  Binding timing: harness/replay_csrng/SETTLED.md.
//
// Timing convention (harness/csrng/INTERFACE.md Section 4): every always_ff fires on the posedge
// that ENDS the current line; the inputs of step i are trace line i.  All outputs are
// combinational "after processing this line" values.  No input has a delay register.
//
// Order inside one line ("canonical order"): (1) the entropy item of the line reaches
// collect_seeds, (2) csrng_monitor writes every item of the line, (3) process_csrng_cmd_fifo runs
// until it blocks.  The source does not order these processes.  The verdict (chk_err) and the
// line of the first report do not depend on the order, and without a fatal report no output
// does.  On the line of a fatal report the counters and err_kind are those of the canonical
// order; the order of the real classes under Verilator 5.050, which csrng_checker_model.py
// reproduces, can give other counter values there (FIDELITY.md Section 2.3).
//
// The arbiter index of a seed handshake on line i is the value of cmd_arb_idx_q on line i+1
// (SETTLED.md Section 5); on the eot line it is the value of that line.  A synchronous model does
// not have line i+1 at the edge that ends line i.  The port therefore attributes the seed of
// line i at the edge that ends line i+1 ("phase A") and only then processes line i+1 ("phase
// B").  Consequences, all stated in FIDELITY.md Section 2.4:
//   - on the eot line chk_err, err_line and the flags equal those of the real checker at the end
//     of the trace; so does every other output unless a fatal report occurred (see above);
//   - before eot, an effect of the seed of line i (model step, comparisons, chk_err) appears in
//     the outputs one line late; err_line carries the true line;
//   - if the index read is 3 the real run ends before the monitor writes the items of line i:
//     the counters are restored to their values before line i.
//
// Data abstraction: gb_tag instead of genbits_bus.  Word i of an item equals the scoreboard's
// prediction i iff its tag is i, the request the tag refers to is the Generate being collected,
// the reference history defines a stream for that Generate (t_ok), and the scoreboard model has
// the state of the reference history (hist_eq).  FIDELITY.md Section 5.
//
// Bounds (cfg_oob, sticky, flags a violation; no verdict is claimed after it):
//   B1  at most NC commands per trace (headers transferred)
//   B2  glen <= GL for every Generate (GL <= 7: tag range)
//   B3  at most NS seeds queued for the instance and not yet consumed
//   B4  hist_oob: an Instantiate re-keys the scoreboard model with the material of the
//       reference instance after the reference state has advanced; the 1-bit state comparison
//       is then not exact (FIDELITY.md Section 5.4)
//   B5  tag_oob: a data mismatch is reported for a captured word while the scoreboard's
//       prediction is not a block of the request the tag refers to (model state differs from the
//       reference state, no reference stream, or the tag belongs to a later request).  No tag
//       value says "equals the prediction": the port's REJECT is the verdict for the canonical
//       concretisation only; real data equal to the prediction passes (FIDELITY.md Section 5.7)
// SCOPE LIMIT: glen <= GL <= 7.  The regression draws glen from 1..4095, 75 % in 1..32
// (csrng_item.sv:35-44); 11 of 38 master and 8 of 38 earlgrey grammar RTL traces of the audit
// contain a Generate with glen > 7 and raise B2.  A formal search with these ports covers the
// regression's Generates of at most GL words only.
// Not in cfg_oob: order_dep (scheduling-dependent verdict, see the output) and pending_eot.
//   enable = 0 (INTERFACE.md Section 3.1)
// No bound is assumed on reseed_interval (the comparison is on all 32 bits; the counters cannot
// exceed NC), on clen (0..15), on the number of lines, or on any delay.
`default_nettype none

module csrng_checker_eg #(
  parameter int unsigned NC = 6,       // B1
  parameter int unsigned GL = 4,       // B2, 1..7
  parameter int unsigned NS = 3,       // B3
  // 1: drive err_line (needs a 16-bit line counter); 0: tie it to 0.
  parameter bit          DEBUG = 1'b1
) (
  input  wire logic        clk,
  input  wire logic        rst_n,
  // static configuration (constant after reset; written before line 0)
  input  wire logic        enable,          // CTRL.ENABLE holds kMultiBitBool4True (v1: constant 1)
  input  wire logic        fips_force_en,   // mirror of CTRL.FIPS_FORCE_ENABLE is MuBi4True
  input  wire logic        fips_force,      // mirror of FIPS_FORCE, bit of the observed instance
  input  wire logic [31:0] reseed_interval, // mirror of RESEED_INTERVAL
  // application interface: requester to CSRNG
  input  wire logic        req_valid,
  input  wire logic [31:0] req_bus,
  input  wire logic        gb_ready,        // not read: no checker component observes it
  // application interface: CSRNG to requester
  input  wire logic        req_ready,
  input  wire logic        rsp_ack,
  input  wire logic [2:0]  rsp_sts,
  input  wire logic        gb_valid,
  input  wire logic        gb_fips,
  input  wire logic [2:0]  gb_tag,
  // entropy source hardware interface
  input  wire logic        es_req,
  input  wire logic        es_ack,
  input  wire logic        es_fips,
  // checker side (harness/csrng/INTERFACE_CHECKER.md Section 1)
  input  wire logic [1:0]  arb_idx,         // c1: cmd_arb_idx_q during this line
  input  wire logic        eot,             // c2: last line of the trace

  output logic        chk_err,
  output logic        item_valid,   // csrng_monitor wrote at least one item at the edge ending this line
  output logic [31:0] n_compared,   // status comparisons + word comparisons executed
  output logic [31:0] n_words,      // word comparisons executed (M scb:678-680)
  output logic [31:0] n_ignored,    // items written and not taken by the scoreboard
  output logic [31:0] n_items,      // items written by csrng_monitor
  output logic        chk_blocked,  // process_csrng_cmd_fifo waits for a seed (M scb:658)
  output logic        gen_open,     // csrng_monitor is collecting a Generate (M mon:78-82)
  output logic        cfg_oob,
  output logic [2:0]  scn_oob,      // SCENARIO.md Section 6.3; the port stays faithful while it is set
  // debug
  output logic        bound_oob,    // B1, B2 or B3
  output logic        hist_oob,     // B4
  output logic        tag_oob,      // B5: a data mismatch was reported for a word whose prediction no
                                    //   tag can name; real data equal to the prediction passes
  output logic        order_dep,    // sticky; NOT part of cfg_oob: rsp_ack and the glen-th rising edge of
                                    //   gb_valid fell on one line.  The verdict from then on is that of
                                    //   one legal process order (word first) and is scheduling dependent
  output logic        pending_eot,  // eot line and after: no report, but the run is not complete (seed
                                    //   wait, open Generate, unprocessed item, command without
                                    //   acknowledgement): the real test ends in its timeout
  output logic [2:0]  err_kind,     // 0 none, 1 status, 2 data, 3 FIPS flag, 4 arbiter index
  output logic [15:0] err_line,     // line of the first report (DEBUG)
  output logic [2:0]  exp_sts,      // cmd_sts[0]
  output logic        sb_inst,      // cfg.status[0]
  output logic        sb_compl,     // cfg.compliance[0]
  output logic        hist_eq       // model state equals the state of the reference history
);

  localparam bit IS_MASTER = 1'b0;

  localparam int unsigned CW = $clog2(NC + 1);        // command index / count
  localparam int unsigned QW = $clog2(NS + 1);
  localparam int unsigned WW = $clog2(NC * GL + 1);   // word-comparison count

  localparam logic [2:0] INS = 3'd1, RES = 3'd2, GEN = 3'd3, UPD = 3'd4, UNI = 3'd5;
  localparam logic [3:0] MUBI4_TRUE = 4'h6;
  localparam logic [2:0] STS_INVALID_ACMD = 3'd1, STS_INVALID_GEN_CMD = 3'd2,
                         STS_INVALID_CMD_SEQ = 3'd3, STS_RESEED_CNT_EXCEEDED = 3'd4;
  localparam logic [2:0] E_STATUS = 3'd1, E_DATA = 3'd2, E_FIPS = 3'd3, E_ARB = 3'd4;

  // ------------------------------------------------------------------------------------------
  // State
  // ------------------------------------------------------------------------------------------
  logic            ended_q;                 // eot processed
  logic [15:0]     line_q;
  // previous line (scenario flags; rising edge of genbits_valid)
  logic            pv_rv_q, pv_rr_q, pv_ea_q, gv_prev_q;
  logic [31:0]     pv_bus_q;
  // command parser in pin time: header, then clen data words (M mon:62-74, E mon:63-79)
  logic            p_open_q;
  logic [3:0]      p_need_q, p_k_q;
  logic [3:0]      c_a4_q;
  logic            c_ft_q;                  // flag0 == MuBi4True
  logic [11:0]     c_glen_q;
  logic [383:0]    c_add_q;                 // cs_data (M scb:645-648, E scb:630-633)
  logic [CW-1:0]   n_hdr_q, n_cplt_q;
  // scenario flags
  logic            seen_uni_q, had_ack_q, ack_latch_q;
  logic [1:0]      scn_q;
  logic            bound_q, hist_q, tag_q, od_q, cur_acked_q, pend_q;
  // reference history (harness/replay_csrng/ctrace.py::reference_ops, synchronous form)
  logic            r_inst_q, r_dead_q, r_fresh_q, r_fsd_q;
  logic [CW-1:0]   r_rsd_q, r_fidx_q;
  logic [383:0]    r_fadd_q;
  logic            w_got_q, w_closed_q, w_need_q;
  logic            g_v_q;
  logic [CW-1:0]   g_idx_q;                 // request in progress (INTERFACE.md Section 5 item 2)
  // per command: fields read by monitor and scoreboard, reference attributes
  logic [NC*3-1:0]  t_a3_q;                 // acmd_e is 3 bits wide (M mon:66)
  logic [NC-1:0]    t_ft_q;
  logic [NC*3-1:0]  t_gl_q;
  logic [NC-1:0]    t_ok_q;
  logic [NC*CW-1:0] t_want_q;
  // per command: the monitor item
  logic [NC*3-1:0]  i_sts_q;
  logic [NC*3-1:0]  i_nw_q;                 // genbits_q.size()
  logic [NC*GL-1:0] i_wok_q;                // word j: tag j, of the request being collected
  logic [NC*GL-1:0] i_wf_q;                 // fips_q[j]
  logic [NC*GL-1:0] i_wat_q;                // word j was captured while this Generate was the request in progress
  // monitor
  logic [CW-1:0]   m_next_q;                // commands taken from csrng_monitor.csrng_cmd_fifo
  logic            gen_open_q;
  // es_item_q[0] (M scb:619, E scb:600), head at index 0
  logic [NS-1:0]    q_f_q, q_ov_q;
  logic [NS*CW-1:0] q_o_q;
  logic [QW-1:0]    q_cnt_q;
  // seed of the previous line, not yet attributed; counters before that line
  logic            pd_v_q, pd_f_q, pd_ov_q;
  logic [CW-1:0]   pd_o_q, sn_mnext_q, sn_snext_q;
  logic [WW-1:0]   sn_words_q;
  logic            sn_gen_q, sn_wait_q, sn_st_q, sn_compl_q, sn_eq_q;
  logic [2:0]      sn_sts_q;
  // scoreboard
  logic [CW-1:0]   s_next_q;                // items taken from csrng_cmd_fifo[0] = status comparisons
  logic            s_wait_q;                // item s_next-1 is in wait_es_item_or_disable
  logic [2:0]      cmd_sts_q;
  logic            st_q, compl_q, eq_q;
  logic [CW-1:0]   rc_q;                    // cfg.reseed_counter[0]
  logic [WW-1:0]   n_words_q;
  // verdict
  logic            err_q;
  logic [2:0]      err_kind_q;
  logic [15:0]     err_line_q;

  // next-state / working variables
  logic            ended_n;
  logic [15:0]     line_n;
  logic            p_open_n;
  logic [3:0]      p_need_n, p_k_n, c_a4_n;
  logic            c_ft_n;
  logic [11:0]     c_glen_n;
  logic [383:0]    c_add_n;
  logic [CW-1:0]   n_hdr_n, n_cplt_n;
  logic            seen_uni_n, had_ack_n, ack_latch_n;
  logic [1:0]      scn_n;
  logic            bound_n, hist_n, tag_n, od_n, cur_acked_n, pend_c;
  logic            r_inst_n, r_dead_n, r_fresh_n, r_fsd_n;
  logic [CW-1:0]   r_rsd_n, r_fidx_n;
  logic [383:0]    r_fadd_n;
  logic            w_got_n, w_closed_n, w_need_n;
  logic            g_v_n;
  logic [CW-1:0]   g_idx_n;
  logic [NC*3-1:0]  t_a3_n;
  logic [NC-1:0]    t_ft_n;
  logic [NC*3-1:0]  t_gl_n;
  logic [NC-1:0]    t_ok_n;
  logic [NC*CW-1:0] t_want_n;
  logic [NC*3-1:0]  i_sts_n;
  logic [NC*3-1:0]  i_nw_n;
  logic [NC*GL-1:0] i_wok_n;
  logic [NC*GL-1:0] i_wf_n;
  logic [NC*GL-1:0] i_wat_n;
  logic [CW-1:0]   m_next_n;
  logic            gen_open_n;
  logic [NS-1:0]    q_f_n, q_ov_n;
  logic [NS*CW-1:0] q_o_n;
  logic [QW-1:0]    q_cnt_n;
  logic            pd_v_n, pd_f_n, pd_ov_n;
  logic [CW-1:0]   pd_o_n, sn_mnext_n, sn_snext_n;
  logic [WW-1:0]   sn_words_n;
  logic            sn_gen_n, sn_wait_n, sn_st_n, sn_compl_n, sn_eq_n;
  logic [2:0]      sn_sts_n;
  logic [CW-1:0]   s_next_n;
  logic            s_wait_n;
  logic [2:0]      cmd_sts_n;
  logic            st_n, compl_n, eq_n;
  logic [CW-1:0]   rc_n;
  logic [WW-1:0]   n_words_n;
  logic            err_n;
  logic [2:0]      err_kind_n;
  logic [15:0]     err_line_n;
  logic            item_valid_c;

  // temporaries of the combinational step
  logic            live, live_b, bound_a, hist_a, ack_live, cplt, starts, run_drain, do_exec, skip, gate;
  logic            dead, inst, ref_exec, sdef, ok, seeded3, seeded4, ft;
  logic            own_v, sd, sf, sov, push_v, push_f, push_ov;
  logic [3:0]      a4;
  logic [2:0]      a3, nw;
  logic [3:0]      clen;
  logic [11:0]     glen12;
  logic [2:0]      gl3;
  logic [383:0]    add;
  logic [CW-1:0]   idx, want, own, so, push_o, c, lim;
  logic [15:0]     stamp;
  logic [GL-1:0]   wok, wfl, wat;
  wire             force_c = fips_force_en & fips_force;   // M scb:514-515, E scb:504-505

  // ------------------------------------------------------------------------------------------
  // Per-command tables: entry k of a flattened vector.  Written as comparator/multiplexer chains
  // over the constant index range (no multiplier, no variable shift, no out-of-range select).
  // ------------------------------------------------------------------------------------------
  function automatic logic [2:0] get3(input logic [NC*3-1:0] v, input logic [CW-1:0] i);
    get3 = 3'd0;
    for (int k = 0; k < NC; k++) if (i == CW'(k)) get3 = v[3*k +: 3];
  endfunction
  function automatic logic get1(input logic [NC-1:0] v, input logic [CW-1:0] i);
    get1 = 1'b0;
    for (int k = 0; k < NC; k++) if (i == CW'(k)) get1 = v[k];
  endfunction
  function automatic logic [CW-1:0] getc(input logic [NC*CW-1:0] v, input logic [CW-1:0] i);
    getc = '0;
    for (int k = 0; k < NC; k++) if (i == CW'(k)) getc = v[CW*k +: CW];
  endfunction
  function automatic logic [GL-1:0] getw(input logic [NC*GL-1:0] v, input logic [CW-1:0] i);
    getw = '0;
    for (int k = 0; k < NC; k++) if (i == CW'(k)) getw = v[GL*k +: GL];
  endfunction
`define SET1(vec, i, val) for (int kk = 0; kk < NC; kk++) if ((i) == CW'(kk)) vec[kk] = (val);
`define SET3(vec, i, val) for (int kk = 0; kk < NC; kk++) if ((i) == CW'(kk)) vec[3*kk +: 3] = (val);
`define SETC(vec, i, val) for (int kk = 0; kk < NC; kk++) if ((i) == CW'(kk)) vec[CW*kk +: CW] = (val);
`define SETW(vec, i, j, val) \
  for (int kk = 0; kk < NC; kk++) for (int ww = 0; ww < GL; ww++) \
    if (((i) == CW'(kk)) && ((j) == 3'(ww))) vec[GL*kk + ww] = (val);

  always_comb begin
    ended_n = ended_q;       line_n = line_q;
    p_open_n = p_open_q;     p_need_n = p_need_q;   p_k_n = p_k_q;
    c_a4_n = c_a4_q;         c_ft_n = c_ft_q;       c_glen_n = c_glen_q;   c_add_n = c_add_q;
    n_hdr_n = n_hdr_q;       n_cplt_n = n_cplt_q;
    seen_uni_n = seen_uni_q; had_ack_n = had_ack_q; ack_latch_n = ack_latch_q;
    scn_n = scn_q;           bound_n = bound_q;     hist_n = hist_q;
    tag_n = tag_q;           od_n = od_q;           cur_acked_n = cur_acked_q;
    r_inst_n = r_inst_q;     r_dead_n = r_dead_q;   r_fresh_n = r_fresh_q; r_fsd_n = r_fsd_q;
    r_rsd_n = r_rsd_q;       r_fidx_n = r_fidx_q;   r_fadd_n = r_fadd_q;
    w_got_n = w_got_q;       w_closed_n = w_closed_q; w_need_n = w_need_q;
    g_v_n = g_v_q;           g_idx_n = g_idx_q;
    t_a3_n = t_a3_q;         t_ft_n = t_ft_q;       t_gl_n = t_gl_q;       t_ok_n = t_ok_q;
    t_want_n = t_want_q;
    i_sts_n = i_sts_q;       i_nw_n = i_nw_q;       i_wok_n = i_wok_q;     i_wf_n = i_wf_q;
    i_wat_n = i_wat_q;
    m_next_n = m_next_q;     gen_open_n = gen_open_q;
    q_f_n = q_f_q;           q_ov_n = q_ov_q;       q_o_n = q_o_q;         q_cnt_n = q_cnt_q;
    pd_v_n = pd_v_q;         pd_f_n = pd_f_q;       pd_ov_n = pd_ov_q;     pd_o_n = pd_o_q;
    sn_mnext_n = sn_mnext_q; sn_snext_n = sn_snext_q; sn_words_n = sn_words_q;
    sn_gen_n = sn_gen_q;     sn_wait_n = sn_wait_q; sn_st_n = sn_st_q;     sn_compl_n = sn_compl_q;
    sn_eq_n = sn_eq_q;       sn_sts_n = sn_sts_q;
    s_next_n = s_next_q;     s_wait_n = s_wait_q;   cmd_sts_n = cmd_sts_q;
    st_n = st_q;             compl_n = compl_q;     eq_n = eq_q;           rc_n = rc_q;
    n_words_n = n_words_q;
    err_n = err_q;           err_kind_n = err_kind_q; err_line_n = err_line_q;
    item_valid_c = 1'b0;

    live = 1'b0; live_b = 1'b0; bound_a = 1'b0; hist_a = 1'b0; ack_live = 1'b0; cplt = 1'b0; starts = 1'b0; run_drain = 1'b0; do_exec = 1'b0; skip = 1'b0;
    gate = 1'b0; dead = 1'b0; inst = 1'b0; ref_exec = 1'b0; sdef = 1'b0; ok = 1'b0;
    seeded3 = 1'b0; seeded4 = 1'b0; ft = 1'b0; own_v = 1'b0; sd = 1'b0; sf = 1'b0; sov = 1'b0;
    push_v = 1'b0; push_f = 1'b0; push_ov = 1'b0;
    a4 = '0; a3 = '0; nw = '0; clen = '0; glen12 = '0; gl3 = '0; add = '0;
    idx = '0; want = '0; own = '0; so = '0; push_o = '0; c = '0; lim = '0; stamp = '0;
    wok = '0; wfl = '0; wat = '0;

    if (rst_n && !ended_q) begin
      live = !err_q;

      for (int ph = 0; ph < 2; ph++) begin
        run_drain = 1'b0;
        push_v    = 1'b0;
        if (ph == 0) begin
          // ----------------------------------------------------------------------------------
          // Phase A: the seed of the previous line (collect_seeds, M scb:609-629, E scb:588-618)
          // ----------------------------------------------------------------------------------
          stamp = line_q - 16'd1;
          lim   = m_next_q - CW'(gen_open_q);
          if (pd_v_q) begin
            pd_v_n = 1'b0;
            if (arb_idx == 2'd3) begin
              // `uvm_fatal "Invalid entropy source arb idx" (M scb:621, E scb:609).  It precedes
              // everything else of that line: restore the state the outputs are drawn from.
              err_n = 1'b1; err_kind_n = E_ARB; err_line_n = stamp;
              m_next_n = sn_mnext_q; gen_open_n = sn_gen_q; s_next_n = sn_snext_q; n_words_n = sn_words_q;
              s_wait_n = sn_wait_q;  cmd_sts_n = sn_sts_q;  st_n = sn_st_q;        compl_n = sn_compl_q;
              eq_n = sn_eq_q;        // tag_oob and order_dep are not retracted
              live = 1'b0;
            end else if (live) begin
              push_v = (arb_idx == 2'd0);   // 1, 2: another instance's queue, never read here
              push_f = pd_f_q; push_ov = pd_ov_q; push_o = pd_o_q;
              run_drain = 1'b1;
            end
          end
        end else begin
          // ----------------------------------------------------------------------------------
          // Phase B: the current line.  The command parser, the scenario flags and the
          // reference history read pins only and keep running after the fatal report; the
          // bounds are frozen with it.
          // ----------------------------------------------------------------------------------
          stamp   = line_q;
          live_b  = live;
          bound_a = bound_n;
          hist_a  = hist_n;
          // ---- scn_oob[1]: obligations E1, E2, E4 of INTERFACE.md Section 2.1
          //      (harness/replay_csrng/replay.py::scn_oob in synchronous form)
          if (pv_rv_q && !pv_rr_q && (!req_valid || (req_bus != pv_bus_q))) scn_n[1] = 1'b1;
          if (es_ack && pv_ea_q) scn_n[1] = 1'b1;
          if (es_ack && !es_req) scn_n[1] = 1'b1;
          starts = req_valid && !(pv_rv_q && !pv_rr_q);
          if (starts && !p_open_q) begin
            ack_latch_n = had_ack_q;
            had_ack_n   = 1'b0;
          end
          if (rsp_ack) begin
            had_ack_n = 1'b1; cur_acked_n = 1'b1;
          end

          // ---- command word (push_pull_monitor, M ppm:57-61, E ppm:56-60)
          cplt = 1'b0;
          if (req_valid && req_ready) begin
            if (!p_open_q) begin
              // header (M mon:65-70, E mon:66-75)
              a4     = req_bus[3:0];
              clen   = req_bus[7:4];
              glen12 = req_bus[23:12];
              // reference history: a seeded command without a seed in its window ends it
              if (w_need_q && !w_got_q) r_dead_n = 1'b1;
              if ((n_hdr_q != '0) && !ack_latch_n) scn_n[1] = 1'b1;
              cur_acked_n = had_ack_n;   // first acknowledgement at or after the presentation of this header
              if (n_hdr_q == CW'(NC)) bound_n = 1'b1;                       // B1
              // scn_oob[0]: grammar of csrng_cmds_vseq (SCENARIO.md Section 3.4)
              if ((n_hdr_q == '0) && (a4 != 4'd1)) scn_n[0] = 1'b1;
              if ((n_hdr_q != '0) && (a4 == 4'd1)) scn_n[0] = 1'b1;
              if (seen_uni_q) scn_n[0] = 1'b1;
              if ((a4 == 4'd0) || (a4 > 4'd5)) scn_n[0] = 1'b1;
              if ((a4 == 4'd3) && (glen12 == 12'd0)) scn_n[0] = 1'b1;
              if (clen > 4'd12) scn_n[0] = 1'b1;
              if ((a4 == 4'd5) && (clen != 4'd0)) scn_n[0] = 1'b1;
              if (a4 == 4'd5) seen_uni_n = 1'b1;
              c_a4_n = a4; c_ft_n = (req_bus[11:8] == MUBI4_TRUE); c_glen_n = glen12;
              c_add_n = '0; p_k_n = 4'd0;
              w_got_n = 1'b0; w_closed_n = 1'b0; w_need_n = 1'b0;
              if (a4 == 4'd3) begin
                g_v_n = 1'b1; g_idx_n = n_hdr_q;
              end
              if (n_hdr_q != CW'(NC)) n_hdr_n = n_hdr_q + CW'(1);   // saturates beyond B1
              if (clen == 4'd0) cplt = 1'b1;
              else begin
                p_open_n = 1'b1; p_need_n = clen;
              end
            end else begin
              // data word k at bits [32k+31:32k]; words 12..14 fall outside the 384-bit value
              for (int kk = 0; kk < 12; kk++) if (p_k_q == 4'(kk)) c_add_n[32*kk +: 32] = req_bus;
              p_k_n    = p_k_q + 4'd1;
              p_need_n = p_need_q - 4'd1;
              if (p_need_q == 4'd1) begin
                cplt = 1'b1; p_open_n = 1'b0;
              end
            end
          end

          // ---- last word of a command: reference attributes and reference step
          if (cplt) begin
            idx  = n_hdr_n - CW'(1);
            a4   = c_a4_n;
            a3   = c_a4_n[2:0];
            ft   = c_ft_n;
            add  = c_add_n;
            gl3  = c_glen_n[2:0];
            dead = r_dead_n;
            inst = r_inst_n;
            seeded3 = ((a3 == INS) || (a3 == RES)) && !ft;     // M scb:655, E scb:640,681
            seeded4 = ((a4 == 4'd1) || (a4 == 4'd2)) && !ft;
            ref_exec = 1'b0; sdef = 1'b0;
            if (!dead) begin
              if (a4 == 4'd1) ref_exec = !inst;
              else if ((a4 == 4'd2) || (a4 == 4'd4)) ref_exec = inst;
              else if (a4 == 4'd3) begin
                sdef = inst && (c_glen_n != 12'd0) && ({{(32-CW){1'b0}}, r_rsd_n} < reseed_interval);
                ref_exec = sdef;
              end
            end
            ok = 1'b0; want = idx;
            if (a3 == INS) begin
              if (ref_exec && (a4 == 4'd1)) ok = 1'b1;
              else if (!dead && inst && (r_fsd_n == seeded3) && (r_fadd_n == add)) begin
                // the reference keeps its state, the scoreboard re-keys (M scb:507-511, E scb:497-501)
                if (r_fresh_n) begin
                  ok = 1'b1; want = r_fidx_n;
                end else hist_n = 1'b1;                                       // B4
              end
            end else if (a3 == RES) ok = ref_exec && (a4 == 4'd2);
            else if (a3 == GEN) ok = sdef;
            else if (a3 == UPD) ok = ref_exec && (a4 == 4'd4);
            if ((a3 == GEN) && (c_glen_n > 12'(GL))) bound_n = 1'b1;          // B2
            if (!bound_n) begin
              // (no table entry exists beyond B1; nothing is claimed after a bound is exceeded)
              `SET3(t_a3_n, idx, a3)
              `SET1(t_ft_n, idx, ft)
              `SET3(t_gl_n, idx, gl3)
              `SET1(t_ok_n, idx, ok)
              `SETC(t_want_n, idx, want)
            end
            n_cplt_n = n_cplt_q + CW'(1);
            if (!dead) begin
              if ((a4 == 4'd1) && ref_exec) begin
                r_inst_n = 1'b1; r_rsd_n = '0;
                r_fresh_n = 1'b1; r_fidx_n = idx; r_fadd_n = add; r_fsd_n = seeded4;
                w_need_n = seeded4;
              end else if ((a4 == 4'd2) && ref_exec) begin
                r_rsd_n = '0; r_fresh_n = 1'b0;
                w_need_n = seeded4;
              end else if ((a4 == 4'd3) && ref_exec) begin
                r_rsd_n = r_rsd_n + CW'(1); r_fresh_n = 1'b0;
              end else if ((a4 == 4'd4) && ref_exec) begin
                r_fresh_n = 1'b0;
              end else if (a4 == 4'd5) begin
                r_inst_n = 1'b0; r_rsd_n = '0; r_fresh_n = 1'b0;
              end
            end
          end

          if (!live_b) begin
            bound_n = bound_a; hist_n = hist_a;
          end

          // ---- seed handshake (pull monitor, M ppm:65-68, E ppm:64-67): reference owner
          own_v = 1'b0; own = '0;
          if (es_req && es_ack) begin
            if ((n_hdr_n != '0) && !w_got_n && !w_closed_n) begin
              w_got_n = 1'b1;
              own_v   = 1'b1;
              own     = n_hdr_n - CW'(1);
            end
            if (!live) begin
              // the run is over
            end else if (eot) begin
              // last line: cmd_arb_idx_q of this line (SETTLED.md Section 5)
              if (arb_idx == 2'd3) begin
                err_n = 1'b1; err_kind_n = E_ARB; err_line_n = stamp;
                live = 1'b0;
              end else begin
                push_v = (arb_idx == 2'd0);
                push_f = es_fips; push_ov = own_v; push_o = own;
              end
            end else begin
              pd_v_n = 1'b1; pd_f_n = es_fips; pd_ov_n = own_v; pd_o_n = own;
              sn_mnext_n = m_next_n; sn_gen_n = gen_open_n; sn_snext_n = s_next_n; sn_words_n = n_words_n;
              sn_wait_n = s_wait_n;  sn_sts_n = cmd_sts_n;  sn_st_n = st_n;        sn_compl_n = compl_n;
              sn_eq_n = eq_n;
            end
          end
          // the window of a command closes after the first acknowledgement on a line after its
          // last word (ctrace.py::commands)
          if (rsp_ack && (n_hdr_n != '0) && !p_open_n && !cplt) w_closed_n = 1'b1;

          // ---- csrng_monitor::collect_valid_trans (M mon:55-101, E mon:56-102)
          if (live) begin
            if (gen_open_n) begin
              c  = m_next_n - CW'(1);
              nw = get3(i_nw_n, c);
              if (gb_valid && !gv_prev_q) begin            // @(posedge mon_cb...genbits_valid), M mon:79
                if (nw < 3'(GL)) begin
                  `SETW(i_wok_n, c, nw, (gb_tag == nw) && g_v_n && (g_idx_n == c))
                  `SETW(i_wf_n, c, nw, gb_fips)            // M mon:80-81; genbits_ready is not read
                  `SETW(i_wat_n, c, nw, g_v_n && (g_idx_n == c))
                end
                nw = nw + 3'd1;
                `SET3(i_nw_n, c, nw)
              end
              // Both fork branches end on this line: the source does not order them (word first,
              // as here and under Verilator: glen words; acknowledgement first: glen - 1 words).
              if ((nw == get3(t_gl_n, c)) && rsp_ack) begin
                od_n = 1'b1; ack_live = 1'b1;
              end
              if ((nw == get3(t_gl_n, c)) || rsp_ack) begin   // join_any, M mon:76-85; M if:68-71
                `SET3(i_sts_n, c, rsp_sts)                     // M mon:87
                gen_open_n   = 1'b0;                           // analysis_port.write, M mon:93
                item_valid_c = 1'b1;
              end
            end
            for (int k = 0; k < NC; k++) begin
              if (!gen_open_n && (m_next_n < n_cplt_n) && (m_next_n < CW'(NC))) begin
                c = m_next_n;
                m_next_n = m_next_n + CW'(1);
                // ack_live: under the word-first order the acknowledgement wait of a Generate
                // that was queued before this line and starts now returns on this same edge
                // (observed on the real classes; only with order_dep, FIDELITY.md Section 2.5).
                if ((get3(t_a3_n, c) == GEN) && (get3(t_gl_n, c) != 3'd0) &&
                    !(ack_live && (c < n_cplt_q))) begin
                  gen_open_n = 1'b1;                       // rising edges count from the next line
                  `SET3(i_nw_n, c, 3'd0)
                end else begin
                  `SET3(i_sts_n, c, rsp_sts)
                  `SET3(i_nw_n, c, 3'd0)
                  item_valid_c = 1'b1;
                end
              end
            end
            lim = m_next_n - CW'(gen_open_n);
            run_drain = 1'b1;
          end
        end

        // ------------------------------------------------------------------------------------
        // es_item_q[0].push_back (M scb:619, E scb:600)
        // ------------------------------------------------------------------------------------
        if (push_v) begin
          if (q_cnt_n == QW'(NS)) bound_n = 1'b1;                             // B3
          else begin
            for (int kk = 0; kk < NS; kk++) if (q_cnt_n == QW'(kk)) begin
              q_f_n[kk]  = push_f;
              q_ov_n[kk] = push_ov;
            end
            for (int kk = 0; kk < NS; kk++) if (q_cnt_n == QW'(kk)) q_o_n[CW*kk +: CW] = push_o;
            q_cnt_n = q_cnt_n + QW'(1);
          end
        end

        // ------------------------------------------------------------------------------------
        // process_csrng_cmd_fifo (M scb:632-706, E scb:621-706): until it blocks
        // ------------------------------------------------------------------------------------
        if (run_drain) begin
          for (int it = 0; it < NC; it++) begin
            do_exec = 1'b0; sd = 1'b0; sf = 1'b0; sov = 1'b0; so = '0; c = '0;
            if (!err_n) begin
              if (s_wait_n) begin
                c = s_next_n - CW'(1);
                if (q_cnt_n != '0) begin                   // wait_es_item_or_disable returns
                  do_exec = 1'b1; sd = 1'b1; s_wait_n = 1'b0;
                end
              end else if (s_next_n < lim) begin
                c = s_next_n;                              // csrng_cmd_fifo[app].get, M scb:634
                s_next_n = s_next_n + CW'(1);
                if (get3(i_sts_n, c) != cmd_sts_n) begin  // M scb:643, E scb:629
                  err_n = 1'b1; err_kind_n = E_STATUS; err_line_n = stamp;
                end else if (((get3(t_a3_n, c) == INS) || (get3(t_a3_n, c) == RES)) && !get1(t_ft_n, c)) begin
                  if (q_cnt_n != '0) begin
                    do_exec = 1'b1; sd = 1'b1;
                  end else s_wait_n = 1'b1;                // M scb:658, E scb:643,684
                end else do_exec = 1'b1;
              end
            end
            if (do_exec) begin
              if (sd) begin                                // es_item_q[app].pop_front, M scb:665-667
                sf = q_f_n[0]; sov = q_ov_n[0]; so = q_o_n[CW-1:0];
                q_f_n = q_f_n >> 1; q_ov_n = q_ov_n >> 1; q_o_n = q_o_n >> CW;
                q_cnt_n = q_cnt_n - QW'(1);
              end
              a3   = get3(t_a3_n, c);
              ok   = get1(t_ok_n, c);
              want = getc(t_want_n, c);
              gl3  = get3(t_gl_n, c);
              nw   = get3(i_nw_n, c);
              wok  = getw(i_wok_n, c);
              wfl  = getw(i_wf_n, c);
              wat  = getw(i_wat_n, c);
              case (a3)
                INS: begin                                 // ctr_drbg_instantiate, M scb:493-517, E scb:483-507
                  if (st_n) cmd_sts_n = STS_INVALID_CMD_SEQ;
                  st_n    = 1'b1;
                  rc_n    = '0;
                  compl_n = (sd & sf) | force_c;
                  eq_n    = ok && (!sd || (sov && (so == want)));
                end
                RES: begin                                 // ctr_drbg_reseed, M scb:519-540, E scb:509-526
                  if (!st_n) cmd_sts_n = STS_INVALID_CMD_SEQ;   // M scb:530-532, :468-470; E scb:458-460
                  rc_n    = '0;
                  compl_n = (sd & sf) | force_c;
                  eq_n    = eq_n && ok && (!sd || (sov && (so == want)));
                end
                GEN: begin                                 // ctr_drbg_generate, M scb:551-598, E scb:537-577
                  skip = 1'b0;
                  if (IS_MASTER) begin
                    if (!st_n) cmd_sts_n = STS_INVALID_CMD_SEQ;                 // M scb:563-564
                    else if (gl3 == 3'd0) begin                                 // M scb:565-568
                      cmd_sts_n = STS_INVALID_GEN_CMD; skip = 1'b1;
                    end else if ({{(32-CW){1'b0}}, rc_n} == reseed_interval)    // M scb:569-571
                      cmd_sts_n = STS_RESEED_CNT_EXCEEDED;
                  end else begin
                    if ({{(32-CW){1'b0}}, rc_n} == reseed_interval)             // E scb:547-549
                      cmd_sts_n = STS_RESEED_CNT_EXCEEDED;
                    if (!st_n) cmd_sts_n = STS_INVALID_CMD_SEQ;                 // E scb:575 -> :458-460
                  end
                  if (!skip) begin
                    gate = ok && eq_n;
                    rc_n = rc_n + CW'(1);                  // M scb:597, E scb:576
                    eq_n = eq_n && ok;
                    for (int w = 0; w < GL; w++) begin     // M scb:677-680, E scb:659-662
                      if ((3'(w) < gl3) && !err_n) begin
                        n_words_n = n_words_n + WW'(1);
                        if (!((3'(w) < nw) && wok[w] && gate)) begin
                          err_n = 1'b1; err_kind_n = E_DATA; err_line_n = stamp;   // a missing word reads 0
                          // B5: the prediction is not a block the tag can name (FIDELITY.md 5.7)
                          if ((3'(w) < nw) && !(gate && wat[w])) tag_n = 1'b1;
                        end else if (wfl[w] != compl_n) begin
                          err_n = 1'b1; err_kind_n = E_FIPS; err_line_n = stamp;
                        end
                      end
                    end
                  end
                end
                UPD: begin                                 // ctr_drbg_update, M scb:460-491, E scb:449-481
                  if (!st_n) cmd_sts_n = STS_INVALID_CMD_SEQ;
                  eq_n = eq_n && ok;
                end
                UNI: begin                                 // ctr_drbg_uninstantiate, M scb:542-549, E scb:528-535
                  st_n = 1'b0; rc_n = '0; compl_n = 1'b0; eq_n = 1'b0;
                end
                default: cmd_sts_n = STS_INVALID_ACMD;     // M scb:700-703, E scb:700-703
              endcase
            end
          end
        end
        if ((ph == 0) && err_n) live = 1'b0;
      end

      if (eot) ended_n = 1'b1;
      line_n = line_q + 16'd1;
    end
  end

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      // State on line 0 (SETTLED.md Section 4): expected status SUCCESS (M scb:58, E scb:27),
      // model uninstantiated, queues empty, no Generate open, genbits_valid history 0.
      ended_q <= 1'b0;    line_q <= 16'd0;
      pv_rv_q <= 1'b0;    pv_rr_q <= 1'b0;   pv_ea_q <= 1'b0;   gv_prev_q <= 1'b0;   pv_bus_q <= 32'd0;
      p_open_q <= 1'b0;   p_need_q <= 4'd0;  p_k_q <= 4'd0;
      c_a4_q <= 4'd0;     c_ft_q <= 1'b0;    c_glen_q <= 12'd0; c_add_q <= '0;
      n_hdr_q <= '0;      n_cplt_q <= '0;
      seen_uni_q <= 1'b0; had_ack_q <= 1'b0; ack_latch_q <= 1'b0;
      scn_q <= 2'b00;     bound_q <= 1'b0;   hist_q <= 1'b0;
      tag_q <= 1'b0;      od_q <= 1'b0;      cur_acked_q <= 1'b0; pend_q <= 1'b0;
      i_wat_q <= '0;
      r_inst_q <= 1'b0;   r_dead_q <= 1'b0;  r_fresh_q <= 1'b0; r_fsd_q <= 1'b0;
      r_rsd_q <= '0;      r_fidx_q <= '0;    r_fadd_q <= '0;
      w_got_q <= 1'b0;    w_closed_q <= 1'b0; w_need_q <= 1'b0;
      g_v_q <= 1'b0;      g_idx_q <= '0;
      t_a3_q <= '0;       t_ft_q <= '0;      t_gl_q <= '0;      t_ok_q <= '0;       t_want_q <= '0;
      i_sts_q <= '0;      i_nw_q <= '0;      i_wok_q <= '0;     i_wf_q <= '0;
      m_next_q <= '0;     gen_open_q <= 1'b0;
      q_f_q <= '0;        q_ov_q <= '0;      q_o_q <= '0;       q_cnt_q <= '0;
      pd_v_q <= 1'b0;     pd_f_q <= 1'b0;    pd_ov_q <= 1'b0;   pd_o_q <= '0;
      sn_mnext_q <= '0;   sn_snext_q <= '0;  sn_words_q <= '0;
      sn_gen_q <= 1'b0;   sn_wait_q <= 1'b0; sn_st_q <= 1'b0;   sn_compl_q <= 1'b0; sn_eq_q <= 1'b0;
      sn_sts_q <= 3'd0;
      s_next_q <= '0;     s_wait_q <= 1'b0;  cmd_sts_q <= 3'd0;
      st_q <= 1'b0;       compl_q <= 1'b0;   eq_q <= 1'b0;      rc_q <= '0;
      n_words_q <= '0;
      err_q <= 1'b0;      err_kind_q <= 3'd0; err_line_q <= 16'd0;
    end else begin
      ended_q <= ended_n; line_q <= DEBUG ? line_n : 16'd0;
      if (!ended_q) begin
        pv_rv_q <= req_valid; pv_rr_q <= req_ready; pv_ea_q <= es_ack; gv_prev_q <= gb_valid;
        pv_bus_q <= req_bus;
      end
      p_open_q <= p_open_n;     p_need_q <= p_need_n;   p_k_q <= p_k_n;
      c_a4_q <= c_a4_n;         c_ft_q <= c_ft_n;       c_glen_q <= c_glen_n;  c_add_q <= c_add_n;
      n_hdr_q <= n_hdr_n;       n_cplt_q <= n_cplt_n;
      seen_uni_q <= seen_uni_n; had_ack_q <= had_ack_n; ack_latch_q <= ack_latch_n;
      scn_q <= scn_n;           bound_q <= bound_n;     hist_q <= hist_n;
      tag_q <= tag_n;           od_q <= od_n;           cur_acked_q <= cur_acked_n; pend_q <= pend_c;
      i_wat_q <= i_wat_n;
      r_inst_q <= r_inst_n;     r_dead_q <= r_dead_n;   r_fresh_q <= r_fresh_n; r_fsd_q <= r_fsd_n;
      r_rsd_q <= r_rsd_n;       r_fidx_q <= r_fidx_n;   r_fadd_q <= r_fadd_n;
      w_got_q <= w_got_n;       w_closed_q <= w_closed_n; w_need_q <= w_need_n;
      g_v_q <= g_v_n;           g_idx_q <= g_idx_n;
      t_a3_q <= t_a3_n;         t_ft_q <= t_ft_n;       t_gl_q <= t_gl_n;      t_ok_q <= t_ok_n;
      t_want_q <= t_want_n;
      i_sts_q <= i_sts_n;       i_nw_q <= i_nw_n;       i_wok_q <= i_wok_n;    i_wf_q <= i_wf_n;
      m_next_q <= m_next_n;     gen_open_q <= gen_open_n;
      q_f_q <= q_f_n;           q_ov_q <= q_ov_n;       q_o_q <= q_o_n;        q_cnt_q <= q_cnt_n;
      pd_v_q <= pd_v_n;         pd_f_q <= pd_f_n;       pd_ov_q <= pd_ov_n;    pd_o_q <= pd_o_n;
      sn_mnext_q <= sn_mnext_n; sn_snext_q <= sn_snext_n; sn_words_q <= sn_words_n;
      sn_gen_q <= sn_gen_n;     sn_wait_q <= sn_wait_n; sn_st_q <= sn_st_n;    sn_compl_q <= sn_compl_n;
      sn_eq_q <= sn_eq_n;       sn_sts_q <= sn_sts_n;
      s_next_q <= s_next_n;     s_wait_q <= s_wait_n;   cmd_sts_q <= cmd_sts_n;
      st_q <= st_n;             compl_q <= compl_n;     eq_q <= eq_n;          rc_q <= rc_n;
      n_words_q <= n_words_n;
      err_q <= err_n;           err_kind_q <= err_kind_n; err_line_q <= DEBUG ? err_line_n : 16'd0;
    end
  end

  // ------------------------------------------------------------------------------------------
  // Outputs ("after processing this line")
  // ------------------------------------------------------------------------------------------
  wire [CW-1:0] n_items_c = m_next_n - CW'(gen_open_n);

  assign chk_err     = err_n;
  assign item_valid  = item_valid_c;
  assign n_items     = 32'(n_items_c);
  assign n_words     = 32'(n_words_n);
  assign n_compared  = 32'(s_next_n) + 32'(n_words_n);   // one status comparison per item taken
  assign n_ignored   = 32'(n_items_c) - 32'(s_next_n);
  assign chk_blocked = s_wait_n;
  assign gen_open    = gen_open_n;
  assign bound_oob   = bound_n;
  assign hist_oob    = hist_n;
  assign cfg_oob     = !enable | bound_n | hist_n | tag_n;
  assign tag_oob     = tag_n;
  assign order_dep   = od_n;
  // C3 of AUDIT_01.md: an end state from which the real test cannot complete (dv_base_test.sv:15:
  // 200 ms test timeout) is not an acceptance.
  assign pend_c      = ended_q ? pend_q :
                       (rst_n && eot && !err_n &&
                        (s_wait_n || gen_open_n || (n_items_c != s_next_n) || p_open_n ||
                         ((n_hdr_n != '0) && !cur_acked_n)));
  assign pending_eot = pend_c;
  assign scn_oob     = {reseed_interval != 32'hFFFF_FFFF, scn_n};
  assign err_kind    = err_kind_n;
  assign err_line    = DEBUG ? err_line_n : 16'd0;
  assign exp_sts     = cmd_sts_n;
  assign sb_inst     = st_n;
  assign sb_compl    = compl_n;
  assign hist_eq     = eq_n;

`undef SET1
`undef SET3
`undef SETC
`undef SETW

  // Inputs that no checker component reads.
  wire unused_inputs = &{1'b0, gb_ready, clk};

endmodule

`default_nettype wire
