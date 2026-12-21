// Soundness query for the PATTGEN checker with free pins (experiment E06, stage family C; the
// PATTGEN analogue of harness/formal/conf_top2.sv).
//
//   free pcl, pda, intr_done (one value per line; 0 before line 0)
//        ├──► checker port (checker_models/pattgen)  ──► chk_err, n_compared, monitor state
//        └──► spec oracle  (spec_pattgen; LAT_OPEN = 1, or 0 with the define LAT0)
//   sequence side, as pattgen_base_vseq produces it for one pattern:
//        cfg_upd   before line 0 (default; replay "cfg_schedule": "pre"), or on line agent_at
//                  (define CFG_INTRACE; the configuration writes then use lines 1..11)
//        en_tl     line en_at (enable rises; lead 0)
//        done_seen first intr_done line + done_lag (>= 2)
//        dis_tl    done_seen line + dis_gap (>= 3: clear write, then disable write); enable falls
//        done_clr  dis_tl line + cd0_lag (>= 1)
//        eot       done_clr line + eot_lag (>= 1)
//        rd0_seen  INTR_STATE polls returning 0 between the enable write and the done read
//   intr_done is INTR_STATE.done_ch0: once 1 it stays 1 until the clear write becomes visible
//   (done_seen line + clr_gap, 1 <= clr_gap <= dis_gap - 2).
//
// Escape: at the end of the test the checker has not rejected (chk_err = 0 after check_phase),
// it has compared at least one item, and the oracle has reported a specification violation on an
// earlier line.  Escapes are partitioned into cells = (requirement group of the violation,
// monitor state on the violation line); one cover statement per cell.  An unreached cell is
// empty within the bound.  P_XMASK removes cells from the residual cover c_esc_rest.  With the mask of
// the cells reached at the same bounds, c_esc_rest is the disjunction of the per-cell covers already
// reported unreached: its being unreached is true by construction and is not a closure result
// (docs/AUDIT_E06.md Section 3.3).  At least 24 of the 56 cells are empty by construction (PRECFG
// without CFG_INTRACE; group OTHER; DIS before the disable; CLK, DATA, START, END, DONE after it).
// The monitor-state axis was chosen before the search; a reached cell shows that the state is
// inhabited by an escape, not that a class was discovered.
//
//   group (from req_viol, priority order)          monitor state on the violation line
//   6 DONE   REQ-13                                0 PRECFG  before update_pattgen_agent_cfg
//   5 DIS    REQ-12                                1 PREEN   before the enable write
//   2 START  REQ-10 or REQ-11                      2 SAMPLED the monitor takes a bit on this line
//   3 END    REQ-07                                3 COLLECT collecting, no sample on this line
//   0 CLK    REQ-01 or REQ-02                      4 WAIT    all bits taken, waiting for done
//   1 DATA   REQ-03..REQ-06                        5 POST    item published (compare executed)
//   4 IDLE   REQ-08 or REQ-09                      6 AFTERDIS after the disable write
//   7 OTHER
// Cover n_<group>_<state>: the same cell restricted to traces without a silent-layer pin deviation
// before the violating line (clean witnesses).
// The single compare of a pattern executes when the item is published (at the done read), so the
// compare is at or after the violation exactly in the cells with monitor state 0..4.
//
// Defines: REST_ONLY (only the residual cover c_esc_rest and the controls); CHECKER_EG; LAT0; NORACE (pda constant on sampling-edge lines); CFG_INTRACE; NODONE (not an escape query: nothing is compared and the real sequence
// would not end the test, docs/AUDIT_E06.md class E6; the done interrupt never rises, the test ends
// at a free line: cover c_nodone); CTRL_ONLY (covers c_clean / c_few only).
`default_nettype none
`ifndef P_MAX_PREDIV
 `define P_MAX_PREDIV 1
`endif
`ifndef P_MAX_LEN
 `define P_MAX_LEN 1
`endif
`ifndef P_MIN_LEN
 `define P_MIN_LEN 0
`endif
`ifndef P_MAX_REPS
 `define P_MAX_REPS 1
`endif
`ifndef P_MIN_EN_AT
 `ifdef CFG_INTRACE
  `define P_MIN_EN_AT 13
 `else
  `define P_MIN_EN_AT 1
 `endif
`endif
`ifndef P_MAX_EN_AT
 `ifdef CFG_INTRACE
  `define P_MAX_EN_AT 14
 `else
  `define P_MAX_EN_AT 2
 `endif
`endif
`ifndef P_MIN_AGENT
 `ifdef CHECKER_EG
  `define P_MIN_AGENT 10
 `else
  `define P_MIN_AGENT 12
 `endif
`endif
`ifndef P_MAX_AGENT
 `ifdef CHECKER_EG
  `define P_MAX_AGENT 10
 `else
  `define P_MAX_AGENT 12
 `endif
`endif
`ifndef P_MAX_DONE_LAG
 `define P_MAX_DONE_LAG 3
`endif
`ifndef P_MAX_DIS_GAP
 `define P_MAX_DIS_GAP 4
`endif
`ifndef P_MAX_CD0
 `define P_MAX_CD0 2
`endif
`ifndef P_MAX_EOT
 `define P_MAX_EOT 2
`endif
`ifndef P_XMASK
 `define P_XMASK 56'd0
`endif
`ifndef P_END
 `define P_END 255
`endif
module pg_conf_free (
  input wire clk
);
  (* anyconst *) reg [31:0] prediv;
  (* anyconst *) reg [5:0]  len;
  (* anyconst *) reg [9:0]  reps;
  (* anyconst *) reg [63:0] data;
  (* anyconst *) reg        polarity;
  (* anyconst *) reg        inact_pcl;
  (* anyconst *) reg        inact_pda;
  (* anyconst *) reg [7:0]  en_at;
  (* anyconst *) reg [3:0]  done_lag;
  (* anyconst *) reg [3:0]  clr_gap;
  (* anyconst *) reg [3:0]  dis_gap;
  (* anyconst *) reg [7:0]  agent_at;
  (* anyconst *) reg [3:0]  cd0_lag;
  (* anyconst *) reg [3:0]  eot_lag;
  (* anyconst *) reg [7:0]  eot_at;     // NODONE only
  (* anyseq *)   reg        pcl_f, pda_f, done_f, poll;

  reg [8:0] t = 9'd0;
  always @(posedge clk) if (t != 9'h1ff) t <= t + 9'd1;
  wire       rst_n = (t != 9'd0);
  wire [8:0] line  = t - 9'd1;

  always @(*) begin
    assume (prediv <= `P_MAX_PREDIV);
    assume (len <= `P_MAX_LEN && len >= `P_MIN_LEN);
    assume (reps <= `P_MAX_REPS);
    assume (en_at >= `P_MIN_EN_AT && en_at <= `P_MAX_EN_AT);
    assume (done_lag >= 4'd2 && done_lag <= `P_MAX_DONE_LAG);
    assume (dis_gap >= 4'd3 && dis_gap <= `P_MAX_DIS_GAP);
    assume (clr_gap >= 4'd1 && clr_gap + 4'd2 <= dis_gap);
    assume (cd0_lag >= 4'd1 && cd0_lag <= `P_MAX_CD0);
    assume (eot_lag >= 4'd1 && eot_lag <= `P_MAX_EOT);
`ifdef CFG_INTRACE
    assume (agent_at >= `P_MIN_AGENT && agent_at <= `P_MAX_AGENT);
    assume (en_at > agent_at);
`endif
`ifdef REG_RANGE
    assume (!inact_pcl && !inact_pda);
`endif
  end

  // Pins and sequence-side state
  wire pcl = rst_n & pcl_f;
  wire pda = rst_n & pda_f;
  wire intr_done = rst_n & done_f;

  reg       en_prev, en_seen, done_any, done_prev, dis_seen, rd1_done, eot_done;
  reg [7:0] since_done, since_rd1, since_dis;
  wire done_now  = rst_n && (intr_done || done_any);
  wire done_seen = done_now && !rd1_done && (since_done == {4'd0, done_lag});
  wire rd1_now   = done_seen || rd1_done;                      // since_rd1 = 0 on the done-read line
  wire dis_tl    = rd1_now && !dis_seen && (since_rd1 == {4'd0, dis_gap});
  wire dis_now   = dis_tl || dis_seen;
  wire enable    = rst_n && (line >= {1'b0, en_at}) && !dis_now;
  wire en_tl     = enable && !en_prev;
  wire done_clr  = dis_now && (since_dis == {4'd0, cd0_lag});
`ifdef NODONE
  wire eot       = rst_n && !eot_done && (line == {1'b0, eot_at});
`else
  wire eot       = dis_now && !eot_done && (since_dis == {4'd0, cd0_lag} + {4'd0, eot_lag});
`endif
`ifdef CFG_INTRACE
  wire cfg_upd   = rst_n && (line == {1'b0, agent_at});
`else
  wire cfg_upd   = !rst_n;                                     // before line 0 (FIDELITY.md 2.9)
`endif
  wire rd0_seen  = rst_n && poll;
  always @(posedge clk) begin
    if (!rst_n) begin
      en_prev <= 1'b0; en_seen <= 1'b0; done_any <= 1'b0; done_prev <= 1'b0; dis_seen <= 1'b0;
      rd1_done <= 1'b0; eot_done <= 1'b0; since_done <= 8'd0; since_rd1 <= 8'd0; since_dis <= 8'd0;
    end else begin
      en_prev <= enable;
      if (enable) en_seen <= 1'b1;
      if (intr_done) done_any <= 1'b1;
      done_prev <= intr_done;
      if (done_now && since_done != 8'hff) since_done <= since_done + 8'd1;
      if (done_seen) rd1_done <= 1'b1;
      if (rd1_now && since_rd1 != 8'hff) since_rd1 <= since_rd1 + 8'd1;
      if (dis_tl) dis_seen <= 1'b1;
      if (dis_now && since_dis != 8'hff) since_dis <= since_dis + 8'd1;
      if (eot) eot_done <= 1'b1;
    end
  end
  always @(*) if (rst_n) begin
    assume (!poll || ((en_seen && !en_tl) && !rd1_now && !dis_now));
    // INTR_STATE.done_ch0 (rw1c): falls only on the line on which the clear write is visible.
    assume (!(done_prev && !intr_done) || (rd1_done && since_rd1 == {4'd0, clr_gap}));
`ifdef NODONE
    assume (!intr_done);
    assume (eot_at > en_at);
`endif
  end

`ifdef NORACE
  // No race-dependent trace: pda does not change on a line on which the monitor samples
  // (harness/replay_pattgen/SAMPLING.md Section 5 item 4).  Before update_pattgen_agent_cfg the
  // monitor samples on rising edges (cfg.polarity = 0), afterwards on the configured edge.
  reg  pcl_pr, pda_pr, cfgd;
  wire pol_eff   = cfgd & polarity;
  wire samp_edge = pol_eff ? (pcl_pr & ~pcl) : (~pcl_pr & pcl);
  always @(posedge clk) begin
    if (!rst_n) begin pcl_pr <= 1'b0; pda_pr <= 1'b0; cfgd <= cfg_upd; end
    else begin pcl_pr <= pcl; pda_pr <= pda; cfgd <= cfgd | cfg_upd; end
  end
  always @(*) if (rst_n) assume (!(samp_edge && (pda != pda_pr)));
`endif

  // Checker port
  wire        chk_err, item_valid, c_cfg_oob, c_scn_oob, mon_bit_valid, mon_wait_done;
  wire [31:0] n_compared, n_ignored;
`ifdef CHECKER_EG
  pattgen_checker_eg #(.DEBUG(1'b0)) u_chk (
`else
  pattgen_checker_master #(.DEBUG(1'b0)) u_chk (
`endif
    .clk(clk), .rst_n(rst_n), .prediv(prediv), .len(len), .reps(reps), .data(data),
    .polarity(polarity), .inact_pcl(inact_pcl), .inact_pda(inact_pda),
    .enable(enable), .intr_done(intr_done), .pcl(pcl), .pda(pda),
    .done_seen(done_seen), .eot(eot), .en_tl(en_tl), .dis_tl(dis_tl), .cfg_upd(cfg_upd),
    .done_clr(done_clr), .err_inj(1'b0), .rd0_seen(rd0_seen),
    .chk_err(chk_err), .n_compared(n_compared), .n_ignored(n_ignored), .item_valid(item_valid),
    .item_len(), .item_bits(), .item_match(), .exp_len(), .exp_pat(),
    .cmp_valid(), .cmp_match(),
    .err_cmp(), .err_eot_exp(), .err_eot_fifo(), .n_mon_dropped(), .mon_bit_valid(mon_bit_valid),
    .mon_bit(), .mon_wait_done(mon_wait_done), .sb_start(), .sb_stop(), .exp_q_cnt(), .dut_q_cnt(),
    .cfg_oob(c_cfg_oob), .scn_oob(c_scn_oob)
  );
  always @(*) if (rst_n) assume (!c_cfg_oob && !c_scn_oob);

  // Oracle
`ifdef CHECKER_EG
  localparam DOCV = 1;
`else
  localparam DOCV = 0;
`endif
`ifdef LAT0
  localparam LATO = 1'b0;
`else
  localparam LATO = 1'b1;
`endif
  wire        spec_viol, silent_viol, o_oob, o_hyp_oob;
  wire [14:0] req_viol;
  wire [11:0] silent_id;
  pattgen_spec_oracle #(.DOC_VERSION(DOCV), .LAT_OPEN(LATO)) u_spec (
    .clk(clk), .rst_n(rst_n), .prediv(prediv), .len(len), .reps(reps), .data(data),
    .polarity(polarity), .inact_pcl(inact_pcl), .inact_pda(inact_pda),
    .enable(enable), .intr_done(intr_done), .pcl(pcl), .pda(pda),
    .spec_viol(spec_viol), .req_viol(req_viol), .silent_viol(silent_viol), .silent_id(silent_id),
    .exp_pcl(), .exp_pda(), .exp_valid(), .cfg_oob(o_oob), .hyp_oob(o_hyp_oob)
  );
  always @(*) if (rst_n) assume (!o_oob && !o_hyp_oob);

  // The oracle registers its verdict at the edge that ends the violating line: spec_viol is 1
  // from the following step.  viol_step marks that first step; the violating line is the
  // previous one, and the monitor state of that line is kept in mst_prev.
  reg        sv_prev, cfg_set, item_pub;
  reg [2:0]  mst_prev, grp_q, mst_q;
  reg        viol_q, nom_q;
  reg [7:0]  age_q;
  wire       cfg_set_n  = cfg_set | cfg_upd;
  wire       item_pub_n = item_pub | item_valid;
  wire [2:0] mst_now = dis_now                        ? 3'd6 :
                       item_pub_n                     ? 3'd5 :
                       !cfg_set_n                     ? 3'd0 :
                       !(en_seen || enable)           ? 3'd1 :
                       mon_bit_valid                  ? 3'd2 :
                       mon_wait_done                  ? 3'd4 : 3'd3;
  wire [2:0] grp_now = req_viol[12]                   ? 3'd6 :
                       req_viol[11]                   ? 3'd5 :
                       (req_viol[9] | req_viol[10])   ? 3'd2 :
                       req_viol[6]                    ? 3'd3 :
                       (req_viol[0] | req_viol[1])    ? 3'd0 :
                       (|req_viol[5:2])               ? 3'd1 :
                       (req_viol[7] | req_viol[8])    ? 3'd4 : 3'd7;
  wire       viol_step = rst_n && spec_viol && !sv_prev;
  // Counted only if the violating line precedes the end-of-test line: the verdict of line i is
  // visible in step i + 2, so the step must not be later than the eot step.
  wire       viol_first = viol_step && !eot_done;
  always @(posedge clk) begin
    if (!rst_n) begin
      sv_prev <= 1'b0; cfg_set <= cfg_upd; item_pub <= 1'b0;
      mst_prev <= 3'd0; grp_q <= 3'd0; mst_q <= 3'd0; viol_q <= 1'b0; nom_q <= 1'b0; age_q <= 8'd0;
    end else begin
      sv_prev  <= spec_viol;
      cfg_set  <= cfg_set_n;
      item_pub <= item_pub_n;
      mst_prev <= mst_now;
      if (viol_first) begin viol_q <= 1'b1; grp_q <= grp_now; mst_q <= mst_prev; nom_q <= nom_now; end
      if ((viol_q || viol_first) && age_q != 8'hff) age_q <= age_q + 8'd1;
    end
  end
  // Nominal prefix: up to the violating line the trace shows no deviation from the default
  // reading of the pins (silent ids other than S-06 and S-07, which concern intr_done and are set
  // by the clear write of the sequence).  The silent layer stops at the violation.
  wire       nom_now = ((silent_id & 12'hF9F) == 12'd0);
  wire       nom     = viol_q ? nom_q : nom_now;
  wire       v_now   = viol_q || viol_first;
  wire [2:0] grp     = viol_q ? grp_q : grp_now;
  wire [2:0] mst     = viol_q ? mst_q : mst_prev;
  wire [5:0] cellidx = {3'd0, grp} * 6'd7 + {3'd0, mst};
  wire [55:0] xmask  = `P_XMASK;
  wire       ended   = eot || eot_done;
  wire       esc     = ended && !chk_err && v_now && (n_compared != 32'd0);

`ifndef CTRL_ONLY
 `ifndef NODONE
`ifndef REST_ONLY
  // One cover per cell; name c_<group>_<monitor state>; cell index = 7 * group + state.
  always @(posedge clk) if (rst_n) begin
    c_CLK_PRECFG: cover (esc && cellidx == 6'd0);
    c_CLK_PREEN: cover (esc && cellidx == 6'd1);
    c_CLK_SAMPLED: cover (esc && cellidx == 6'd2);
    c_CLK_COLLECT: cover (esc && cellidx == 6'd3);
    c_CLK_WAIT: cover (esc && cellidx == 6'd4);
    c_CLK_POST: cover (esc && cellidx == 6'd5);
    c_CLK_AFTERDIS: cover (esc && cellidx == 6'd6);
    c_DATA_PRECFG: cover (esc && cellidx == 6'd7);
    c_DATA_PREEN: cover (esc && cellidx == 6'd8);
    c_DATA_SAMPLED: cover (esc && cellidx == 6'd9);
    c_DATA_COLLECT: cover (esc && cellidx == 6'd10);
    c_DATA_WAIT: cover (esc && cellidx == 6'd11);
    c_DATA_POST: cover (esc && cellidx == 6'd12);
    c_DATA_AFTERDIS: cover (esc && cellidx == 6'd13);
    c_START_PRECFG: cover (esc && cellidx == 6'd14);
    c_START_PREEN: cover (esc && cellidx == 6'd15);
    c_START_SAMPLED: cover (esc && cellidx == 6'd16);
    c_START_COLLECT: cover (esc && cellidx == 6'd17);
    c_START_WAIT: cover (esc && cellidx == 6'd18);
    c_START_POST: cover (esc && cellidx == 6'd19);
    c_START_AFTERDIS: cover (esc && cellidx == 6'd20);
    c_END_PRECFG: cover (esc && cellidx == 6'd21);
    c_END_PREEN: cover (esc && cellidx == 6'd22);
    c_END_SAMPLED: cover (esc && cellidx == 6'd23);
    c_END_COLLECT: cover (esc && cellidx == 6'd24);
    c_END_WAIT: cover (esc && cellidx == 6'd25);
    c_END_POST: cover (esc && cellidx == 6'd26);
    c_END_AFTERDIS: cover (esc && cellidx == 6'd27);
    c_IDLE_PRECFG: cover (esc && cellidx == 6'd28);
    c_IDLE_PREEN: cover (esc && cellidx == 6'd29);
    c_IDLE_SAMPLED: cover (esc && cellidx == 6'd30);
    c_IDLE_COLLECT: cover (esc && cellidx == 6'd31);
    c_IDLE_WAIT: cover (esc && cellidx == 6'd32);
    c_IDLE_POST: cover (esc && cellidx == 6'd33);
    c_IDLE_AFTERDIS: cover (esc && cellidx == 6'd34);
    c_DIS_PRECFG: cover (esc && cellidx == 6'd35);
    c_DIS_PREEN: cover (esc && cellidx == 6'd36);
    c_DIS_SAMPLED: cover (esc && cellidx == 6'd37);
    c_DIS_COLLECT: cover (esc && cellidx == 6'd38);
    c_DIS_WAIT: cover (esc && cellidx == 6'd39);
    c_DIS_POST: cover (esc && cellidx == 6'd40);
    c_DIS_AFTERDIS: cover (esc && cellidx == 6'd41);
    c_DONE_PRECFG: cover (esc && cellidx == 6'd42);
    c_DONE_PREEN: cover (esc && cellidx == 6'd43);
    c_DONE_SAMPLED: cover (esc && cellidx == 6'd44);
    c_DONE_COLLECT: cover (esc && cellidx == 6'd45);
    c_DONE_WAIT: cover (esc && cellidx == 6'd46);
    c_DONE_POST: cover (esc && cellidx == 6'd47);
    c_DONE_AFTERDIS: cover (esc && cellidx == 6'd48);
    c_OTHER_PRECFG: cover (esc && cellidx == 6'd49);
    c_OTHER_PREEN: cover (esc && cellidx == 6'd50);
    c_OTHER_SAMPLED: cover (esc && cellidx == 6'd51);
    c_OTHER_COLLECT: cover (esc && cellidx == 6'd52);
    c_OTHER_WAIT: cover (esc && cellidx == 6'd53);
    c_OTHER_POST: cover (esc && cellidx == 6'd54);
    c_OTHER_AFTERDIS: cover (esc && cellidx == 6'd55);
  end
`ifndef NO_NOMINAL
  // The same cells restricted to escapes with a nominal prefix: n_<group>_<monitor state>.
  always @(posedge clk) if (rst_n) begin
    n_CLK_PRECFG: cover (esc && nom && cellidx == 6'd0);
    n_CLK_PREEN: cover (esc && nom && cellidx == 6'd1);
    n_CLK_SAMPLED: cover (esc && nom && cellidx == 6'd2);
    n_CLK_COLLECT: cover (esc && nom && cellidx == 6'd3);
    n_CLK_WAIT: cover (esc && nom && cellidx == 6'd4);
    n_CLK_POST: cover (esc && nom && cellidx == 6'd5);
    n_CLK_AFTERDIS: cover (esc && nom && cellidx == 6'd6);
    n_DATA_PRECFG: cover (esc && nom && cellidx == 6'd7);
    n_DATA_PREEN: cover (esc && nom && cellidx == 6'd8);
    n_DATA_SAMPLED: cover (esc && nom && cellidx == 6'd9);
    n_DATA_COLLECT: cover (esc && nom && cellidx == 6'd10);
    n_DATA_WAIT: cover (esc && nom && cellidx == 6'd11);
    n_DATA_POST: cover (esc && nom && cellidx == 6'd12);
    n_DATA_AFTERDIS: cover (esc && nom && cellidx == 6'd13);
    n_START_PRECFG: cover (esc && nom && cellidx == 6'd14);
    n_START_PREEN: cover (esc && nom && cellidx == 6'd15);
    n_START_SAMPLED: cover (esc && nom && cellidx == 6'd16);
    n_START_COLLECT: cover (esc && nom && cellidx == 6'd17);
    n_START_WAIT: cover (esc && nom && cellidx == 6'd18);
    n_START_POST: cover (esc && nom && cellidx == 6'd19);
    n_START_AFTERDIS: cover (esc && nom && cellidx == 6'd20);
    n_END_PRECFG: cover (esc && nom && cellidx == 6'd21);
    n_END_PREEN: cover (esc && nom && cellidx == 6'd22);
    n_END_SAMPLED: cover (esc && nom && cellidx == 6'd23);
    n_END_COLLECT: cover (esc && nom && cellidx == 6'd24);
    n_END_WAIT: cover (esc && nom && cellidx == 6'd25);
    n_END_POST: cover (esc && nom && cellidx == 6'd26);
    n_END_AFTERDIS: cover (esc && nom && cellidx == 6'd27);
    n_IDLE_PRECFG: cover (esc && nom && cellidx == 6'd28);
    n_IDLE_PREEN: cover (esc && nom && cellidx == 6'd29);
    n_IDLE_SAMPLED: cover (esc && nom && cellidx == 6'd30);
    n_IDLE_COLLECT: cover (esc && nom && cellidx == 6'd31);
    n_IDLE_WAIT: cover (esc && nom && cellidx == 6'd32);
    n_IDLE_POST: cover (esc && nom && cellidx == 6'd33);
    n_IDLE_AFTERDIS: cover (esc && nom && cellidx == 6'd34);
    n_DIS_PRECFG: cover (esc && nom && cellidx == 6'd35);
    n_DIS_PREEN: cover (esc && nom && cellidx == 6'd36);
    n_DIS_SAMPLED: cover (esc && nom && cellidx == 6'd37);
    n_DIS_COLLECT: cover (esc && nom && cellidx == 6'd38);
    n_DIS_WAIT: cover (esc && nom && cellidx == 6'd39);
    n_DIS_POST: cover (esc && nom && cellidx == 6'd40);
    n_DIS_AFTERDIS: cover (esc && nom && cellidx == 6'd41);
    n_DONE_PRECFG: cover (esc && nom && cellidx == 6'd42);
    n_DONE_PREEN: cover (esc && nom && cellidx == 6'd43);
    n_DONE_SAMPLED: cover (esc && nom && cellidx == 6'd44);
    n_DONE_COLLECT: cover (esc && nom && cellidx == 6'd45);
    n_DONE_WAIT: cover (esc && nom && cellidx == 6'd46);
    n_DONE_POST: cover (esc && nom && cellidx == 6'd47);
    n_DONE_AFTERDIS: cover (esc && nom && cellidx == 6'd48);
    n_OTHER_PRECFG: cover (esc && nom && cellidx == 6'd49);
    n_OTHER_PREEN: cover (esc && nom && cellidx == 6'd50);
    n_OTHER_SAMPLED: cover (esc && nom && cellidx == 6'd51);
    n_OTHER_COLLECT: cover (esc && nom && cellidx == 6'd52);
    n_OTHER_WAIT: cover (esc && nom && cellidx == 6'd53);
    n_OTHER_POST: cover (esc && nom && cellidx == 6'd54);
    n_OTHER_AFTERDIS: cover (esc && nom && cellidx == 6'd55);
  end
`endif
`endif
  always @(posedge clk) if (rst_n) begin
    c_esc_rest: cover (esc && !xmask[cellidx]);
  end
 `else
  always @(posedge clk) if (rst_n) begin
    c_nodone: cover (ended && !chk_err && v_now && (n_compared == 32'd0));
  end
 `endif
`endif
  always @(posedge clk) if (rst_n) begin
    // Controls: an accepted, compared trace that is clean in both oracle layers exists; and the
    // universal form (some trace has not ended by step P_END).
    c_clean: cover (eot_done && !chk_err && (n_compared == 32'd1) && !spec_viol && !silent_viol);
    c_few:   cover (t == `P_END && !ended);
  end
endmodule
`default_nettype wire
