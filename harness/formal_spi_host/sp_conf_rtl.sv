// Completeness query for the SPI Host checker with the real design in the loop (experiment E07,
// stage family B; the SPI Host analogue of harness/formal_pattgen/pg_conf_rtl.sv).
//
//   free configuration, command fields, TXDATA words, request times, device data
//        --> real spi_host top with its register block and TL-UL interface
//            (rtl_harness/spi_host/spi_host_rtl_wrap.sv, export build, sv2v translation validated
//             by rtl_harness/spi_host/check_sv2v.py) and spi_dev_model
//                 --> event columns, status columns, pins
//                        |--> checker port (checker_models/spi_host)   --> chk_err, n_compared
//                        `--> spec oracle (spec_spi_host), two instances:
//                             default parameters; STRETCH = 0, SD_SKEW = 0, RX_AMB = 0, EOT_CHECK = 1
//
// The environment below is the synthesizable form of rtl_harness/spi_host/trace_tb.sv (which
// plays spi_host_tx_rx_vseq after the preamble): per command one TXDATA write request and
// cmd_gap lines later one COMMAND write request; an RXDATA read request when STATUS.RXQD != 0,
// rx_lag lines after the most recent rising edge of csb and after RXQD became non-zero; end of
// test eot_gap lines after the last activity.  Every time is free within the P_* bounds.
//
// Solver step 0 is the reset step (rst_n = 0).  The wrapper then performs the preamble (six
// register writes); trace line 0 is the first step with line_valid = 1.  The checker port and
// the oracle are held in reset until line 0 (their line 0 is the first cycle with rst_n = 1).
// All bookkeeping registers are cleared while line_valid = 0.
//
// NO assumption is made on the flags of the port or of the oracle.  They are covers:
//   c_port_oob   the port raises cfg_oob or scn_oob          (expected unreached)
//   c_orc_oob    the oracle raises cfg_oob                    (expected unreached)
//   c_race       the port raises race_id                      (expected unreached)
//   c_harness    req_dropped, a_stalled, d_error, or an output enable of sck / csb low (W4)
// Result covers
//   c_reject     the checker port rejects the real design.
//   c_specviol   the oracle (default parameters) reports a specification violation of the RTL.
//   c_specviol_t the same for the instance with the four stricter settings.
//   c_silent_new a silent id outside {S-01, S-02, S-04, S-08, S-10} (the ids of the calibration).
//   c_stall      STATUS.TXSTALL or RXSTALL = 1 on a trace line.
//   c_vac        a trace ends accepted with the expected number of compared bytes and a verdict.
//   c_few        universal control: at step P_END some trace has not ended in that way.
//                UNREACHED together with unreached c_reject: every trace of the space ends by
//                step P_END - 1, accepted, with every expected byte compared.
// Defines: CHECKER_EG (earlgrey port, earlgrey documentation; the RTL is chosen by the runner),
//          REG_ONLY (regression sub-slice: LEN = 3, device silent, read lag >= 12; port
//          parameter REG_ONLY = 1), INTENDED_LEAD (control: port parameter INTENDED = 1).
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
`ifndef P_MAX_TX1
 `define P_MAX_TX1 2
`endif
`ifndef P_MAX_CMDGAP
 `define P_MAX_CMDGAP 3
`endif
`ifndef P_MIN_TX2GAP
 `define P_MIN_TX2GAP 2
`endif
`ifndef P_MAX_TX2GAP
 `define P_MAX_TX2GAP 3
`endif
`ifndef P_MIN_RXLAG
 `define P_MIN_RXLAG 8
`endif
`ifndef P_MAX_RXLAG
 `define P_MAX_RXLAG 9
`endif
`ifndef P_MAX_EOTGAP
 `define P_MAX_EOTGAP 17
`endif
`ifndef P_END
 `define P_END 1023
`endif
module sp_conf_rtl (
  input wire clk
);
  (* anyconst *) reg        cpol, cpha, fullcyc;
  (* anyconst *) reg [3:0]  csnlead, csntrail, csnidle;
  (* anyconst *) reg [15:0] clkdiv;
  (* anyconst *) reg [7:0]  txwm, rxwm;
  (* anyconst *) reg [4:0]  erren;
  (* anyconst *) reg [5:0]  evten;
  (* anyconst *) reg [1:0]  intren;
  (* anyconst *) reg [1:0]  n_cmd;
  (* anyconst *) reg [1:0]  len1, len2;
  (* anyconst *) reg [1:0]  dir1, dir2;
  (* anyconst *) reg [31:0] data1, data2;
  (* anyconst *) reg [7:0]  tx1_at, cmd1_gap, tx2_gap, cmd2_gap, rx_lag, rx_gap, eot_gap;
  (* anyconst *) reg        dev_mode;
  (* anyconst *) reg [63:0] dev_bits;

  reg [9:0] t = 10'd0;                  // t = 0: reset step
  always @(posedge clk) if (t != 10'h3ff) t <= t + 10'd1;
  wire rst_n = (t != 10'd0);

  wire [3:0] lenmask = `P_LENMASK;
  always @(*) begin
    assume (clkdiv <= `P_MAX_CLKDIV);
    assume (csnlead <= `P_MAX_CSN && csntrail <= `P_MAX_CSN && csnidle <= `P_MAX_CSN);
    assume (n_cmd >= 2'd1 && n_cmd <= `P_MAX_NCMD);
    assume (lenmask[len1] && lenmask[len2]);
    assume (dir1[1] && dir2[1]);                                  // DIRECTION in {2, 3}
    assume (tx1_at >= 8'd1 && tx1_at <= `P_MAX_TX1);
    assume (cmd1_gap >= 8'd2 && cmd1_gap <= `P_MAX_CMDGAP);       // two TL accesses: >= 2 cycles
    assume (cmd2_gap >= 8'd2 && cmd2_gap <= `P_MAX_CMDGAP);
    assume (tx2_gap >= `P_MIN_TX2GAP && tx2_gap <= `P_MAX_TX2GAP);
    assume (rx_lag >= `P_MIN_RXLAG && rx_lag <= `P_MAX_RXLAG);    // INTERFACE.md O5; R3 with REG_ONLY
    assume (rx_gap >= 8'd3 && rx_gap <= 8'd4);
    assume (eot_gap >= 8'd16 && eot_gap <= `P_MAX_EOTGAP);        // INTERFACE.md Section 1 item 6
`ifdef REG_ONLY
    assume (!dev_mode);
`endif
  end

  // ---------------------------------------------------------------------------------------
  // Design
  // ---------------------------------------------------------------------------------------
  wire        req_tx, req_cmd, req_rx;
  wire        dev_sd1, line_valid, bus_idle, req_dropped, a_stalled, d_error;
  wire        tx_wr, cmd_wr, cmd_csaat, rx_rd;
  wire [31:0] tx_wdata, rx_rdata;
  wire [3:0]  tx_be;
  wire [19:0] cmd_len;
  wire [1:0]  cmd_dir, cmd_speed;
  wire        st_txstall, st_rxstall, st_active, sck, csb, st_ready, sck_en, csb_en;
  wire        intr_error, intr_spi_event;
  wire [3:0]  sd_o, sd_en, sd_i;
  wire [7:0]  st_rxqd;

  reg  [2:0]  issued;                   // register writes requested (2 per command)
  wire        k2      = issued[1];      // current command is the second
  wire [1:0]  cur_len = k2 ? len2 : len1;
  wire [1:0]  cur_dir = k2 ? dir2 : dir1;
  wire [31:0] cur_dat = k2 ? data2 : data1;
  wire [3:0]  cur_be  = (cur_len == 2'd0) ? 4'b0001 : (cur_len == 2'd1) ? 4'b0011 :
                        (cur_len == 2'd2) ? 4'b0111 : 4'b1111;

  spi_host_rtl_wrap u_dut (
    .clk(clk), .rst_n(rst_n), .cpol(cpol), .cpha(cpha), .fullcyc(fullcyc),
    .csnlead(csnlead), .csntrail(csntrail), .csnidle(csnidle), .clkdiv(clkdiv),
    .tx_watermark(txwm), .rx_watermark(rxwm), .error_enable(erren), .event_enable(evten),
    .intr_enable(intren),
    .req_tx(req_tx), .req_tx_data(cur_dat), .req_tx_be(cur_be), .req_cmd(req_cmd),
    .req_cmd_len({18'd0, cur_len}), .req_cmd_dir(cur_dir), .req_cmd_speed(2'd0),
    .req_cmd_csaat(1'b0), .req_rx(req_rx), .dev_sd1(dev_sd1),
    .line_valid(line_valid), .bus_idle(bus_idle), .req_dropped(req_dropped), .a_stalled(a_stalled),
    .d_error(d_error), .tx_wr(tx_wr), .tx_wdata(tx_wdata), .tx_be(tx_be), .cmd_wr(cmd_wr),
    .cmd_len(cmd_len), .cmd_dir(cmd_dir), .cmd_speed(cmd_speed), .cmd_csaat(cmd_csaat),
    .rx_rd(rx_rd), .rx_rdata(rx_rdata), .st_txstall(st_txstall), .st_rxstall(st_rxstall),
    .st_active(st_active), .sck(sck), .csb(csb), .sd_o(sd_o), .sd_en(sd_en), .sd_i(sd_i),
    .st_ready(st_ready), .st_rxqd(st_rxqd), .sck_en(sck_en), .csb_en(csb_en),
    .intr_error(intr_error), .intr_spi_event(intr_spi_event)
  );
  spi_dev_model u_dev (
    .clk(clk), .rst_n(rst_n), .mode(dev_mode), .cpol(cpol), .cpha(cpha), .bits(dev_bits),
    .sck(sck), .csb(csb), .dev_sd1(dev_sd1)
  );

  // ---------------------------------------------------------------------------------------
  // Environment (trace_tb.sv in synthesizable form); all registers cleared before line 0
  // ---------------------------------------------------------------------------------------
  reg [9:0] line;                       // trace line of the current step
  reg [9:0] tx_line;                    // request line of the TXDATA write of the current command
  reg [9:0] c1_line;                    // request line of the first COMMAND write
  reg [9:0] csb_rise, avail, last_rd;   // lines; valid flags below
  reg       rise_v, avail_v, rd_v, rd_out, csb_prev, eot_done;
  reg [9:0] quiet;                      // line - last_act (trace_tb.sv), before this line
  wire      all_issued = (issued == {n_cmd, 1'b0});
  wire      tx_due  = !issued[0] && !all_issued &&
                      (k2 ? (line >= c1_line + {2'd0, tx2_gap}) : (line >= {2'd0, tx1_at}));
  wire      cmd_due = issued[0] && (line >= tx_line + {2'd0, k2 ? cmd2_gap : cmd1_gap});
  assign    req_tx  = line_valid && !eot_done && tx_due && bus_idle;
  assign    req_cmd = line_valid && !eot_done && cmd_due && bus_idle;
  assign    req_rx  = line_valid && !eot_done && !req_tx && !req_cmd && bus_idle && !rd_out &&
                      (st_rxqd != 8'd0) && rise_v && avail_v &&
                      (line >= csb_rise + {2'd0, rx_lag}) && (line >= avail + {2'd0, rx_lag}) &&
                      (!rd_v || line >= last_rd + {2'd0, rx_gap}) && !issued[0];
  wire [2:0] issued_n   = issued + {2'd0, (req_tx | req_cmd)};
  wire       rd_out_n   = rx_rd ? 1'b0 : (rd_out | req_rx);
  wire       act_now    = !csb || st_active || tx_wr || cmd_wr || rx_rd || req_tx || req_cmd ||
                          req_rx || rd_out_n || (st_rxqd != 8'd0);
  wire       eot        = line_valid && !eot_done && (issued_n == {n_cmd, 1'b0}) && !act_now &&
                          (quiet >= {2'd0, eot_gap});
  always @(posedge clk) begin
    if (!line_valid) begin
      line <= 10'd0; issued <= 3'd0; tx_line <= 10'd0; c1_line <= 10'd0; csb_rise <= 10'd0;
      avail <= 10'd0; last_rd <= 10'd0; rise_v <= 1'b0; avail_v <= 1'b0; rd_v <= 1'b0;
      rd_out <= 1'b0; csb_prev <= 1'b1; eot_done <= 1'b0; quiet <= 10'd0;
    end else begin
      if (line != 10'h3ff) line <= line + 10'd1;
      issued <= issued_n;
      if (req_tx) tx_line <= line;
      if (req_cmd && !k2) c1_line <= line;
      rd_out <= rd_out_n;
      if (rx_rd) begin last_rd <= line; rd_v <= 1'b1; end
      if (csb && !csb_prev) begin csb_rise <= line; rise_v <= 1'b1; end
      if (st_rxqd == 8'd0) avail_v <= 1'b0;
      else if (!avail_v) begin avail <= line; avail_v <= 1'b1; end
      csb_prev <= csb;
      quiet <= act_now ? 10'd1 : ((quiet != 10'h3ff) ? quiet + 10'd1 : quiet);
      if (eot) eot_done <= 1'b1;
    end
  end

  // ---------------------------------------------------------------------------------------
  // Checker port and oracle (line 0 = first cycle with line_valid = 1)
  // ---------------------------------------------------------------------------------------
  wire        chk_err, item_valid, c_cfg_oob, c_scn_oob, c_sim_ended, c_eot_done;
  wire [31:0] n_compared, n_ignored;
  wire [15:0] err_id;
  wire [18:0] c_oob_id;
  wire [1:0]  race_id;
`ifdef REG_ONLY
  localparam bit REGO = 1'b1;
`else
  localparam bit REGO = 1'b0;
`endif
`ifdef INTENDED_LEAD
  localparam bit [1:0] INT = 2'b01;
`else
  localparam bit [1:0] INT = 2'b00;
`endif
`ifdef CHECKER_EG
  spi_host_checker_eg #(.REG_ONLY(REGO), .INTENDED(INT)) u_chk (
`else
  spi_host_checker_master #(.REG_ONLY(REGO), .INTENDED(INT)) u_chk (
`endif
    .clk(clk), .rst_n(line_valid), .cpol(cpol), .cpha(cpha), .fullcyc(fullcyc),
    .csnlead(csnlead), .csntrail(csntrail), .csnidle(csnidle), .clkdiv(clkdiv),
    .tx_wr(tx_wr), .tx_wdata(tx_wdata), .tx_be(tx_be), .cmd_wr(cmd_wr), .cmd_len(cmd_len),
    .cmd_dir(cmd_dir), .cmd_speed(cmd_speed), .cmd_csaat(cmd_csaat), .rx_rd(rx_rd),
    .rx_rdata(rx_rdata), .eot(eot), .st_txstall(st_txstall), .st_rxstall(st_rxstall),
    .st_active(st_active), .sck(sck), .csb(csb), .sd_o(sd_o), .sd_en(sd_en), .sd_i(sd_i),
    .chk_err(chk_err), .n_compared(n_compared), .n_ignored(n_ignored), .item_valid(item_valid),
    .cfg_oob(c_cfg_oob), .scn_oob(c_scn_oob), .err_id(err_id), .oob_id(c_oob_id),
    .race_id(race_id), .n_items(), .tx_state(), .sq_cnt(), .rxq_cnt(), .wq_cnt(),
    .sim_ended(c_sim_ended), .eot_done(c_eot_done)
  );

`ifdef CHECKER_EG
  localparam int DOCV = 1;
`else
  localparam int DOCV = 0;
`endif
  wire        spec_viol, silent_viol, o_oob, vvalid, spec_viol_t, o_oob_t, vvalid_t;
  wire [18:0] req_viol, req_viol_t;
  wire [13:0] silent_id;
  wire [5:0]  o_oob_id;
  wire [2:0]  open_id;
  spi_host_spec_oracle #(.DOC_VERSION(DOCV)) u_spec (
    .clk(clk), .rst_n(line_valid), .cpol(cpol), .cpha(cpha), .fullcyc(fullcyc),
    .csnlead(csnlead), .csntrail(csntrail), .csnidle(csnidle), .clkdiv(clkdiv),
    .tx_wr(tx_wr), .tx_wdata(tx_wdata), .tx_be(tx_be), .cmd_wr(cmd_wr), .cmd_len(cmd_len),
    .cmd_dir(cmd_dir), .cmd_speed(cmd_speed), .cmd_csaat(cmd_csaat), .rx_rd(rx_rd),
    .rx_rdata(rx_rdata), .eot(eot), .st_txstall(st_txstall), .st_rxstall(st_rxstall),
    .st_active(st_active), .sck(sck), .csb(csb), .sd_o(sd_o), .sd_en(sd_en), .sd_i(sd_i),
    .spec_viol(spec_viol), .req_viol(req_viol), .silent_viol(silent_viol), .silent_id(silent_id),
    .cfg_oob(o_oob), .oob_id(o_oob_id), .exp_valid(), .exp_csb(), .exp_sck(), .exp_sd0(),
    .viol_prev(), .verdict_valid(vvalid), .open_id(open_id)
  );
  spi_host_spec_oracle #(.DOC_VERSION(DOCV), .STRETCH(1'b0), .SD_SKEW(1'b0), .RX_AMB(1'b0),
                         .EOT_CHECK(1'b1)) u_spec_t (
    .clk(clk), .rst_n(line_valid), .cpol(cpol), .cpha(cpha), .fullcyc(fullcyc),
    .csnlead(csnlead), .csntrail(csntrail), .csnidle(csnidle), .clkdiv(clkdiv),
    .tx_wr(tx_wr), .tx_wdata(tx_wdata), .tx_be(tx_be), .cmd_wr(cmd_wr), .cmd_len(cmd_len),
    .cmd_dir(cmd_dir), .cmd_speed(cmd_speed), .cmd_csaat(cmd_csaat), .rx_rd(rx_rd),
    .rx_rdata(rx_rdata), .eot(eot), .st_txstall(st_txstall), .st_rxstall(st_rxstall),
    .st_active(st_active), .sck(sck), .csb(csb), .sd_o(sd_o), .sd_en(sd_en), .sd_i(sd_i),
    .spec_viol(spec_viol_t), .req_viol(req_viol_t), .silent_viol(), .silent_id(),
    .cfg_oob(o_oob_t), .oob_id(), .exp_valid(), .exp_csb(), .exp_sck(), .exp_sd0(),
    .viol_prev(), .verdict_valid(vvalid_t), .open_id()
  );

  // expected number of compared bytes: LEN + 1 per command, plus 4 per bidirectional command
  wire [31:0] exp_cmp = {29'd0, {1'b0, len1} + 3'd1} + (dir1[0] ? 32'd4 : 32'd0) +
                        ((n_cmd == 2'd2) ? ({29'd0, {1'b0, len2} + 3'd1} + (dir2[0] ? 32'd4 : 32'd0)) : 32'd0);
  // verdict_valid rises after the eot line has been judged: the registered eot_done is used
  reg ended_ok_q;
  wire ended_now = eot && !chk_err && (n_compared == exp_cmp) && (n_ignored == 32'd0);
  always @(posedge clk) begin
    if (!line_valid) ended_ok_q <= 1'b0;
    else if (ended_now) ended_ok_q <= 1'b1;
  end
  wire ended_ok = (ended_now || ended_ok_q) && !chk_err;
  localparam [13:0] KNOWN_SILENT = 14'b00_0010_1000_1011;   // S-01, S-02, S-04, S-08, S-10

  // Properties.  Default: cover statements (SymbiYosys cover mode, smtbmc).  With the define
  // AS_ASSERT the same conditions are negated assertions for SymbiYosys bmc mode (abc bmc3):
  //   AS_ASSERT            every "expected unreached" condition and c_few; PASS at depth N is the
  //                        statement that none of them is reachable within N steps;
  //   AS_ASSERT + VAC      the single assertion !c_vac; the expected result is FAIL, and the
  //                        counterexample is the vacuity witness.
  wire p_reject     = line_valid && chk_err;
  wire p_specviol   = line_valid && spec_viol;
  wire p_specviol_t = line_valid && spec_viol_t;
  wire p_silent_new = line_valid && |(silent_id & ~KNOWN_SILENT);
  wire p_stall      = line_valid && (st_txstall || st_rxstall);
  wire p_port_oob   = line_valid && (c_cfg_oob || c_scn_oob);
  wire p_orc_oob    = line_valid && (o_oob || o_oob_t);
  wire p_race       = line_valid && |race_id;
  wire p_harness    = req_dropped || a_stalled || d_error || (line_valid && (!sck_en || !csb_en));
  wire p_vac        = line_valid && eot_done && ended_ok && vvalid && vvalid_t;
  wire p_few        = (t == `P_END) && !(eot_done && ended_ok && vvalid && vvalid_t);
  always @(posedge clk) begin
    if (rst_n) begin
`ifdef AS_ASSERT
 `ifdef VAC
      a_vac:        assert (!p_vac);
 `else
  `ifndef X_REJECT
      a_reject:     assert (!p_reject);
  `endif
  `ifndef X_SPECVIOL
      a_specviol:   assert (!p_specviol);
      a_specviol_t: assert (!p_specviol_t);
  `endif
  `ifndef X_SILENT
      a_silent_new: assert (!p_silent_new);
  `endif
      a_stall:      assert (!p_stall);
      a_port_oob:   assert (!p_port_oob);
      a_orc_oob:    assert (!p_orc_oob);
      a_race:       assert (!p_race);
      a_harness:    assert (!p_harness);
  `ifndef X_FEW
      a_few:        assert (!p_few);
  `endif
 `endif
`else
      c_reject:     cover (p_reject);
      c_specviol:   cover (p_specviol);
      c_specviol_t: cover (p_specviol_t);
      c_silent_new: cover (p_silent_new);
      c_stall:      cover (p_stall);
      c_port_oob:   cover (p_port_oob);
      c_orc_oob:    cover (p_orc_oob);
      c_race:       cover (p_race);
      c_harness:    cover (p_harness);
      c_vac:        cover (p_vac);
      c_few:        cover (p_few);
`endif
    end
  end
endmodule
`default_nettype wire
