// Cross-check testbench for spi_host_checker_{master,eg}.sv (Verilator 5, --binary --timing).
// Reads a stimulus file written by xcheck.py, drives eight checker instances with the same inputs
// and writes one line per (trace, instance): a hash over the outputs of every line, the final
// outputs, and the first line on which chk_err, scn_oob and cfg_oob are 1. With +dump=<id> the
// outputs of every line of that trace are written as well. Formats: xcheck.py.
//
// Instances:  0 master                 4 eg
//             1 master REG_ONLY = 1    5 eg REG_ONLY = 1
//             2 master INTENDED = 3    6 eg INTENDED = 3
//             3 master EN_SCB = 0      7 eg EN_SCB = 0
`timescale 1ns/1ps
`default_nettype none

module xcheck_tb;
  localparam int N = 8;

  logic        clk = 1'b0;
  logic        rst_n = 1'b0;
  logic        cpol, cpha, fullcyc;
  logic [3:0]  csnlead, csntrail, csnidle;
  logic [15:0] clkdiv;
  logic        sck, csb, st_txstall, st_rxstall, st_active, tx_wr, cmd_wr, cmd_csaat, rx_rd, eot;
  logic [3:0]  sd_o, sd_en, sd_i, tx_be;
  logic [31:0] tx_wdata, rx_rdata;
  logic [19:0] cmd_len;
  logic [1:0]  cmd_dir, cmd_speed;

  wire         chk_err   [N];
  wire [31:0]  n_cmp     [N];
  wire [31:0]  n_ign     [N];
  wire         item_valid[N];
  wire         cfg_oob   [N];
  wire         scn_oob   [N];
  wire [15:0]  err_id    [N];
  wire [18:0]  oob_id    [N];
  wire         stall_seen[N];
  wire [1:0]   race_id   [N];
  wire [15:0]  n_items   [N];
  wire [1:0]   tx_state  [N];
  wire [5:0]   sq_cnt    [N];
  wire [3:0]   rxq_cnt   [N];
  wire [1:0]   wq_cnt    [N];
  wire         sim_ended [N];
  wire         eot_done  [N];

  `define PORTS(k) ( \
      .clk, .rst_n, .cpol, .cpha, .fullcyc, .csnlead, .csntrail, .csnidle, .clkdiv, \
      .tx_wr, .tx_wdata, .tx_be, .cmd_wr, .cmd_len, .cmd_dir, .cmd_speed, .cmd_csaat, \
      .rx_rd, .rx_rdata, .eot, .st_txstall, .st_rxstall, .st_active, .sck, .csb, .sd_o, .sd_en, .sd_i, \
      .chk_err(chk_err[k]), .n_compared(n_cmp[k]), .n_ignored(n_ign[k]), .item_valid(item_valid[k]), \
      .cfg_oob(cfg_oob[k]), .scn_oob(scn_oob[k]), .err_id(err_id[k]), .oob_id(oob_id[k]), \
      .race_id(race_id[k]), .stall_seen(stall_seen[k]), .n_items(n_items[k]), .tx_state(tx_state[k]), .sq_cnt(sq_cnt[k]), \
      .rxq_cnt(rxq_cnt[k]), .wq_cnt(wq_cnt[k]), .sim_ended(sim_ended[k]), .eot_done(eot_done[k]))

  spi_host_checker_master                        u0 `PORTS(0);
  spi_host_checker_master #(.REG_ONLY(1'b1))     u1 `PORTS(1);
  spi_host_checker_master #(.INTENDED(2'b11))    u2 `PORTS(2);
  spi_host_checker_master #(.EN_SCB(1'b0))       u3 `PORTS(3);
  spi_host_checker_eg                            u4 `PORTS(4);
  spi_host_checker_eg     #(.REG_ONLY(1'b1))     u5 `PORTS(5);
  spi_host_checker_eg     #(.INTENDED(2'b11))    u6 `PORTS(6);
  spi_host_checker_eg     #(.EN_SCB(1'b0))       u7 `PORTS(7);

  always #5 clk = ~clk;

  localparam logic [18:0] STIM_OOB = 19'h7FFF1;   // oob_id bits that depend on the stimulus only

  integer fi, fo, r, id, ncyc, cyc, k, dump_id;
  integer i_cpol, i_cpha, i_full, i_lead, i_trail, i_idle, i_div;
  logic [63:0] h [N];
  integer first_err [N], first_scn [N], first_cfg [N];
  logic [31:0] w1;
  string fin, fout;

  initial begin
    if (!$value$plusargs("stim=%s", fin))  fin  = "stim.txt";
    if (!$value$plusargs("out=%s",  fout)) fout = "out.txt";
    if (!$value$plusargs("dump=%d", dump_id)) dump_id = -1;
    fi = $fopen(fin, "r");
    fo = $fopen(fout, "w");
    {sck, st_txstall, st_rxstall, st_active, tx_wr, cmd_wr, cmd_csaat, rx_rd, eot} = '0;
    csb = 1'b1; sd_o = '0; sd_en = '0; sd_i = 4'hF; tx_be = '0; tx_wdata = '0; rx_rdata = '0;
    cmd_len = '0; cmd_dir = '0; cmd_speed = '0;
    {cpol, cpha, fullcyc} = '0; csnlead = '0; csntrail = '0; csnidle = '0; clkdiv = '0;
    while ($fscanf(fi, "T %d %d %d %d %d %d %d %d %d\n", id, i_cpol, i_cpha, i_full, i_lead, i_trail,
                   i_idle, i_div, ncyc) == 9) begin
      rst_n = 1'b0;
      cpol = i_cpol[0]; cpha = i_cpha[0]; fullcyc = i_full[0];
      csnlead = i_lead[3:0]; csntrail = i_trail[3:0]; csnidle = i_idle[3:0]; clkdiv = i_div[15:0];
      @(posedge clk); @(posedge clk); #1;
      rst_n = 1'b1;
      for (k = 0; k < N; k = k + 1) begin
        h[k] = 64'd0; first_err[k] = -1; first_scn[k] = -1; first_cfg[k] = -1;
      end
      for (cyc = 0; cyc < ncyc; cyc = cyc + 1) begin
        r = $fscanf(fi, "%b %b %h %h %h %b %b %b %b %h %h %b %h %h %h %b %b %h %b\n",
                    sck, csb, sd_o, sd_en, sd_i, st_txstall, st_rxstall, st_active,
                    tx_wr, tx_wdata, tx_be, cmd_wr, cmd_len, cmd_dir, cmd_speed, cmd_csaat,
                    rx_rd, rx_rdata, eot);
        #8;  // just before the posedge that ends this line
        for (k = 0; k < N; k = k + 1) begin
          if (cfg_oob[k]) begin
            // bound exceeded: only the flags that depend on the stimulus alone are compared
            h[k] = h[k] * 64'd1000003 + {44'd0, 1'b1, oob_id[k] & STIM_OOB};
          end else begin
            w1 = {9'd0, stall_seen[k], chk_err[k], item_valid[k], cfg_oob[k], scn_oob[k], sim_ended[k], eot_done[k],
                  tx_state[k], wq_cnt[k], rxq_cnt[k], sq_cnt[k], race_id[k]};
            h[k] = h[k] * 64'd1000003 + {32'd0, w1};
            h[k] = h[k] * 64'd1000003 + {32'd0, err_id[k], n_items[k]};
            h[k] = h[k] * 64'd1000003 + {45'd0, oob_id[k]};
            h[k] = h[k] * 64'd1000003 + {32'd0, n_cmp[k]};
            h[k] = h[k] * 64'd1000003 + {32'd0, n_ign[k]};
          end
          if (chk_err[k] && first_err[k] < 0) first_err[k] = cyc;
          if (scn_oob[k] && first_scn[k] < 0) first_scn[k] = cyc;
          if (cfg_oob[k] && first_cfg[k] < 0) first_cfg[k] = cyc;
          if (cyc == ncyc - 1)
            $fdisplay(fo, "R %0d %0d %h %b %0d %0d %0d %h %h %0d %0d %0d", id, k, h[k], chk_err[k], n_cmp[k],
                      n_ign[k], n_items[k], err_id[k], oob_id[k], first_err[k], first_scn[k], first_cfg[k]);
          if (id == dump_id)
            $fdisplay(fo, "D %0d %0d %0d %b %b %b %b %b %b %0d %0d %0d %0d %0d %h %h %0d %0d %0d",
                      id, k, cyc, chk_err[k], item_valid[k], cfg_oob[k], scn_oob[k], sim_ended[k], eot_done[k],
                      tx_state[k], wq_cnt[k], rxq_cnt[k], sq_cnt[k], race_id[k], err_id[k], oob_id[k],
                      n_items[k], n_cmp[k], n_ign[k]);
        end
        @(posedge clk); #1;
      end
    end
    $fclose(fo);
    $finish;
  end
endmodule

`default_nettype wire
