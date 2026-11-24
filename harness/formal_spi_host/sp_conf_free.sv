// Soundness query for the SPI Host checker with free pins (experiment E07, stage family C; the
// SPI Host analogue of harness/formal_pattgen/pg_conf_free.sv).
//
//   free per line: sck, csb, sd_o, sd_en, device level on sd[1], STATUS.ACTIVE, the events
//        |--> checker port (checker_models/spi_host)  --> chk_err, n_compared, err_id
//        `--> spec oracle (spec_spi_host), three instances:
//             u_spec   default parameters (CMD_LAT_DEF = 1: silent layer only; the port's
//                      condition N3 excludes a fall of csb on the line of the COMMAND write)
//             u_s0     STRETCH = 0        u_k0   SD_SKEW = 0
//
// Wiring imposed here (INTERFACE_CHECKER.md 1.2): W1 sd_en[i] -> sd_i[i] = sd_o[i]; W2 pull-ups
// on lines 0, 2, 3; W3 line 1 takes the device level; with REG_ONLY the device is silent (1).
// Assumed on every line: !cfg_oob of the oracle (includes the device assumption O6), !cfg_oob and
// !scn_oob of the port, and (unless RACE_OK) race_id == 0 (checker_models/spi_host/AUDIT_01.md,
// correction P5).  Two stimuli that raise no flag of the port are constrained here
// (AUDIT_01.md, corrections P1 and P2):
//   st_txstall = st_rxstall = 0 on every line (one stalled line removes master's trail bound;
//     the unmodified RTL never sets the bits in the slice);
//   RXDATA reads: the r-th read only after the rising edge of csb that ends the transaction of
//     the r-th bidirectional command, and on the eot line as many reads as bidirectional
//     commands (exactly the reads the commands require).
// Trace line i is solver step i + 1; step 0 is the reset step.
//
// Covers (all evaluated on the eot line; esc = accepted, >= P_MINCMP bytes compared, spec_viol):
//   c_r01 .. c_r18  esc with REQ-nn among the requirements of the first violation
//   c_s0_only       accepted, compared, default clean, violating with STRETCH = 0
//   c_k0_only       accepted, compared, default clean, violating with SD_SKEW = 0
//   c_clean         accepted, compared, both layers of the default oracle clean (vacuity)
//   c_x00 .. c_x11  the port rejects (err_id bit) and no instance reports a violation
// With AS_ASSERT (bmc mode, abc bmc3) one cell per run is the negated assertion a_cell (P_TGT).
// Defines: CHECKER_EG, REG_ONLY, RACE_OK.
`default_nettype none
`ifndef P_MAX_CLKDIV
 `define P_MAX_CLKDIV 0
`endif
`ifndef P_MAX_CSN
 `define P_MAX_CSN 0
`endif
`ifndef P_MAX_NCMD
 `define P_MAX_NCMD 1
`endif
`ifndef P_LENMASK
 `define P_LENMASK 4'b0001
`endif
`ifndef P_MINCMP
 `define P_MINCMP 1
`endif
module sp_conf_free (
  input wire clk
);
  (* anyconst *) reg        cpol, cpha, fullcyc;
  (* anyconst *) reg [3:0]  csnlead, csntrail, csnidle;
  (* anyconst *) reg [15:0] clkdiv;
  (* anyseq *)   reg        f_sck, f_csb, f_dev, f_active, f_tx, f_cmd, f_rx, f_eot;
  (* anyseq *)   reg [3:0]  f_sdo, f_sden, f_be;
  (* anyseq *)   reg [31:0] f_txd, f_rxd;
  (* anyseq *)   reg [1:0]  f_len, f_dir;

  reg [9:0] t = 10'd0;
  always @(posedge clk) if (t != 10'h3ff) t <= t + 10'd1;
  wire rst_n = (t != 10'd0);

  wire        sck = f_sck, csb = f_csb, st_active = f_active;
  wire [3:0]  sd_o = f_sdo, sd_en = f_sden;
`ifdef REG_ONLY
  wire        dev = 1'b1;
`else
  wire        dev = f_dev;
`endif
  wire [3:0]  sd_i = {sd_en[3] ? sd_o[3] : 1'b1, sd_en[2] ? sd_o[2] : 1'b1,
                      sd_en[1] ? sd_o[1] : dev,  sd_en[0] ? sd_o[0] : 1'b1};
  wire        tx_wr = rst_n && f_tx, cmd_wr = rst_n && f_cmd, rx_rd = rst_n && f_rx, eot = rst_n && f_eot;
  wire [19:0] cmd_len = {18'd0, f_len};

  // bookkeeping of commands, transactions and reads
  reg [1:0] n_cw, n_rise, n_rd;
  reg       d1_bi, d2_bi, csb_prev;
  wire      rise = rst_n && csb && !csb_prev;
  wire [1:0] n_rise_n = n_rise + {1'b0, rise};
  wire [1:0] bi_done = ((n_rise_n >= 2'd1 && n_cw >= 2'd1 && d1_bi) ? 2'd1 : 2'd0) +
                       ((n_rise_n >= 2'd2 && n_cw >= 2'd2 && d2_bi) ? 2'd1 : 2'd0);
  wire [1:0] bi_all  = ((n_cw >= 2'd1 && d1_bi) ? 2'd1 : 2'd0) + ((n_cw >= 2'd2 && d2_bi) ? 2'd1 : 2'd0);
  always @(posedge clk) begin
    if (!rst_n) begin
      n_cw <= 2'd0; n_rise <= 2'd0; n_rd <= 2'd0; d1_bi <= 1'b0; d2_bi <= 1'b0; csb_prev <= 1'b1;
    end else begin
      csb_prev <= csb;
      if (rise && n_rise != 2'd3) n_rise <= n_rise + 2'd1;
      if (rx_rd && n_rd != 2'd3) n_rd <= n_rd + 2'd1;
      if (cmd_wr) begin
        if (n_cw != 2'd3) n_cw <= n_cw + 2'd1;
        if (n_cw == 2'd0) d1_bi <= f_dir[0];
        if (n_cw == 2'd1) d2_bi <= f_dir[0];
      end
    end
  end

  wire [3:0] lenmask = `P_LENMASK;
  always @(*) begin
    assume (clkdiv <= `P_MAX_CLKDIV);
    assume (csnlead <= `P_MAX_CSN && csntrail <= `P_MAX_CSN && csnidle <= `P_MAX_CSN);
    if (rst_n) begin
      assume (!cmd_wr || (lenmask[f_len] && n_cw < `P_MAX_NCMD));
      assume (!rx_rd || (n_rd < bi_done));                 // AUDIT_01 P2
      assume (!eot || (n_rd == bi_all));                   // AUDIT_01 P2 (reads precede eot)
    end
  end

  wire        chk_err, c_cfg_oob, c_scn_oob;
  wire [31:0] n_compared, n_ignored;
  wire [15:0] err_id;
  wire [1:0]  race_id;
`ifdef REG_ONLY
  localparam bit REGO = 1'b1;
`else
  localparam bit REGO = 1'b0;
`endif
`ifdef CHECKER_EG
  spi_host_checker_eg #(.REG_ONLY(REGO)) u_chk (
`else
  spi_host_checker_master #(.REG_ONLY(REGO)) u_chk (
`endif
    .clk(clk), .rst_n(rst_n), .cpol(cpol), .cpha(cpha), .fullcyc(fullcyc),
    .csnlead(csnlead), .csntrail(csntrail), .csnidle(csnidle), .clkdiv(clkdiv),
    .tx_wr(tx_wr), .tx_wdata(f_txd), .tx_be(f_be), .cmd_wr(cmd_wr), .cmd_len(cmd_len),
    .cmd_dir(f_dir), .cmd_speed(2'd0), .cmd_csaat(1'b0), .rx_rd(rx_rd), .rx_rdata(f_rxd),
    .eot(eot), .st_txstall(1'b0), .st_rxstall(1'b0), .st_active(st_active),
    .sck(sck), .csb(csb), .sd_o(sd_o), .sd_en(sd_en), .sd_i(sd_i),
    .chk_err(chk_err), .n_compared(n_compared), .n_ignored(n_ignored), .item_valid(),
    .cfg_oob(c_cfg_oob), .scn_oob(c_scn_oob), .err_id(err_id), .oob_id(), .race_id(race_id),
    .n_items(), .tx_state(), .sq_cnt(), .rxq_cnt(), .wq_cnt(), .sim_ended(), .eot_done()
  );

`ifdef CHECKER_EG
  localparam int DOCV = 1;
`else
  localparam int DOCV = 0;
`endif
  wire        spec_viol, silent_viol, o_oob, sv_s0, oob_s0, sv_k0, oob_k0;
  wire [18:0] req_viol;
`define ORC_PORTS \
    .clk(clk), .rst_n(rst_n), .cpol(cpol), .cpha(cpha), .fullcyc(fullcyc), \
    .csnlead(csnlead), .csntrail(csntrail), .csnidle(csnidle), .clkdiv(clkdiv), \
    .tx_wr(tx_wr), .tx_wdata(f_txd), .tx_be(f_be), .cmd_wr(cmd_wr), .cmd_len(cmd_len), \
    .cmd_dir(f_dir), .cmd_speed(2'd0), .cmd_csaat(1'b0), .rx_rd(rx_rd), .rx_rdata(f_rxd), \
    .eot(eot), .st_txstall(1'b0), .st_rxstall(1'b0), .st_active(st_active), \
    .sck(sck), .csb(csb), .sd_o(sd_o), .sd_en(sd_en), .sd_i(sd_i), \
    .exp_valid(), .exp_csb(), .exp_sck(), .exp_sd0(), .viol_prev(), .verdict_valid(), .open_id(), .oob_id()
  spi_host_spec_oracle #(.DOC_VERSION(DOCV), .CMD_LAT_DEF(1)) u_spec (`ORC_PORTS,
    .spec_viol(spec_viol), .req_viol(req_viol), .silent_viol(silent_viol), .silent_id(), .cfg_oob(o_oob));
  spi_host_spec_oracle #(.DOC_VERSION(DOCV), .STRETCH(1'b0)) u_s0 (`ORC_PORTS,
    .spec_viol(sv_s0), .req_viol(), .silent_viol(), .silent_id(), .cfg_oob(oob_s0));
  spi_host_spec_oracle #(.DOC_VERSION(DOCV), .SD_SKEW(1'b0)) u_k0 (`ORC_PORTS,
    .spec_viol(sv_k0), .req_viol(), .silent_viol(), .silent_id(), .cfg_oob(oob_k0));

  always @(*) if (rst_n) begin
    assume (!o_oob && !oob_s0 && !oob_k0);
    assume (!c_cfg_oob && !c_scn_oob);
`ifndef RACE_OK
    assume (race_id == 2'b00);
`endif
  end

  wire acc = eot && !chk_err && (n_compared >= `P_MINCMP);
  wire esc = acc && spec_viol;
  wire rej = eot && chk_err && !spec_viol && !sv_s0 && !sv_k0;
  // cell vector: 0..17 REQ-01..REQ-18; 18 s0_only; 19 k0_only; 20 clean; 21..30 the rejection
  // cells x00, x01, x02, x04, x06, x07, x08, x09, x10, x11
  wire [30:0] cell = {rej && err_id[11], rej && err_id[10], rej && err_id[9], rej && err_id[8],
                      rej && err_id[7], rej && err_id[6], rej && err_id[4], rej && err_id[2],
                      rej && err_id[1], rej && err_id[0],
                      acc && !spec_viol && !silent_viol, acc && !spec_viol && sv_k0,
                      acc && !spec_viol && sv_s0, {18{esc}} & req_viol[17:0]};
  always @(posedge clk) begin
    if (rst_n) begin
`ifdef AS_ASSERT
      // SymbiYosys bmc mode (abc bmc3): one cell per run, selected by P_TGT; FAIL = inhabited
      // (the counterexample is the witness), PASS at depth N = empty within N steps.
      a_cell: assert (!cell[`P_TGT]);
`else
      c_r01: cover (cell[0]);   c_r02: cover (cell[1]);   c_r03: cover (cell[2]);
      c_r04: cover (cell[3]);   c_r05: cover (cell[4]);   c_r06: cover (cell[5]);
      c_r07: cover (cell[6]);   c_r08: cover (cell[7]);   c_r09: cover (cell[8]);
      c_r10: cover (cell[9]);   c_r11: cover (cell[10]);  c_r12: cover (cell[11]);
      c_r13: cover (cell[12]);  c_r14: cover (cell[13]);  c_r15: cover (cell[14]);
      c_r16: cover (cell[15]);  c_r17: cover (cell[16]);  c_r18: cover (cell[17]);
      c_s0_only: cover (cell[18]);  c_k0_only: cover (cell[19]);  c_clean: cover (cell[20]);
      c_x00: cover (cell[21]);  c_x01: cover (cell[22]);  c_x02: cover (cell[23]);
      c_x04: cover (cell[24]);  c_x06: cover (cell[25]);  c_x07: cover (cell[26]);
      c_x08: cover (cell[27]);  c_x09: cover (cell[28]);  c_x10: cover (cell[29]);
      c_x11: cover (cell[30]);
`endif
    end
  end
endmodule
`default_nettype wire
