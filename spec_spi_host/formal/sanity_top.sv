// Formal sanity wrapper for spi_host_spec_oracle (not part of the oracle).
// bmc.sby:   output consistency assertions, all inputs free, bounded.
// reach.sby: with REACH defined, the assertion "no clean verdict" must FAIL: a trace exists with
//            one executed command, one RXDATA read, verdict_valid, no open obligation, no
//            spec_viol, no silent_viol.
`default_nettype none
module sanity_top (
  input wire clk, input wire cpol, cpha, fullcyc,
  input wire [3:0] csnlead, csntrail, csnidle, input wire [15:0] clkdiv,
  input wire tx_wr, input wire [31:0] tx_wdata, input wire [3:0] tx_be,
  input wire cmd_wr, input wire [19:0] cmd_len, input wire [1:0] cmd_dir, cmd_speed,
  input wire cmd_csaat, input wire rx_rd, input wire [31:0] rx_rdata, input wire eot,
  input wire st_txstall, st_rxstall, st_active, sck, csb,
  input wire [3:0] sd_o, sd_en, sd_i
);
  reg rst_n = 1'b0;
  always @(posedge clk) rst_n <= 1'b1;
  wire spec_viol, silent_viol, cfg_oob, exp_csb, exp_sck, exp_sd0, viol_prev, verdict_valid;
  wire [2:0]  open_id;
  wire [18:0] req_viol;
  wire [13:0] silent_id;
  wire [5:0]  oob_id;
  wire [2:0]  exp_valid;
  spi_host_spec_oracle dut (.*);

  reg [1:0] n_rd = 2'd0, n_rise = 2'd0;
  reg pc = 1'b1, seen_eot = 1'b0, init = 1'b1;
  reg [3:0] cfgq;
  always @(posedge clk) begin
    init <= 1'b0;
    cfgq <= {cpol, cpha, fullcyc, clkdiv[0]};
    if (rst_n) begin
      pc <= csb;
      if (rx_rd && n_rd != 2'd3) n_rd <= n_rd + 2'd1;
      if (!pc && csb && n_rise != 2'd3) n_rise <= n_rise + 2'd1;
      if (eot) seen_eot <= 1'b1;
    end
  end
  always @(posedge clk) begin
    if (!init) assume ({cpol, cpha, fullcyc, clkdiv[0]} == cfgq);   // static configuration
    if (rst_n) begin
      assert (spec_viol == (req_viol != 19'd0));
      assert (silent_viol == (silent_id != 14'd0));
      assert (cfg_oob == (oob_id != 6'd0));
      assert (!req_viol[18]);                                        // REQ-19 has no check
      if ($past(rst_n) && $past(spec_viol)) assert (spec_viol && req_viol == $past(req_viol));
      if ($past(rst_n) && $past(spec_viol)) assert (silent_id == $past(silent_id));
      if (spec_viol || cfg_oob) assert (exp_valid == 3'd0);
      if (viol_prev) assert (spec_viol);
      if (verdict_valid) assert (seen_eot && !cfg_oob);
      if (verdict_valid && !cfg_oob) assert (!open_id[2]);   // an admissible eot has st_active = 0
`ifdef REACH
      assume (csnlead == 4'd0 && csntrail == 4'd0 && csnidle == 4'd0 && clkdiv == 16'd0);
      assert (!(verdict_valid && !spec_viol && !silent_viol && open_id == 3'd0 && n_rd == 2'd1 && n_rise == 2'd1));
`endif
    end
  end
endmodule
`default_nettype wire
