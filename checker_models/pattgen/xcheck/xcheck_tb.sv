// Cross-check testbench for pattgen_checker_{master,eg}.sv (Icarus Verilog 12 or Verilator 5).
// Reads a stimulus file written by xcheck.py, drives ten checker instances with the same inputs
// and writes one line per instance for every step with an event.  See xcheck.py for the formats.
//
// Instances:  k = 0..3  pattgen_checker_master, PDA_PREV = k[0], SEQ_FIRST = k[1]
//             k = 4..7  pattgen_checker_eg,     PDA_PREV = k[0], SEQ_FIRST = k[1]
//             k = 8     pattgen_checker_master, EN_SCB = 0
//             k = 9     pattgen_checker_eg,     DEBUG = 0
`timescale 1ns/1ps
`default_nettype none

module xcheck_tb;
  localparam int N = 10;

  logic        clk = 1'b0;
  logic        rst_n = 1'b0;
  logic [5:0]  len;
  logic [9:0]  reps;
  logic [63:0] data;
  logic        polarity;
  logic [8:0]  v;   // {pcl, pda, done_seen, eot, en_tl, dis_tl, cfg_upd, done_clr, err_inj}

  wire         chk_err   [N];
  wire [31:0]  n_cmp     [N];
  wire [31:0]  n_ign     [N];
  wire [31:0]  n_drop    [N];
  wire         item_valid[N];
  wire [16:0]  item_len  [N];
  wire [63:0]  item_bits [N];
  wire         item_match[N];
  wire         cmp_valid [N];
  wire         cmp_match [N];
  wire         cfg_oob   [N];
  wire         scn_oob   [N];
  wire [16:0]  exp_len   [N];
  wire [63:0]  exp_pat   [N];

  `define PORTS(k) ( \
      .clk(clk), .rst_n(rst_n), .prediv(32'd0), .len(len), .reps(reps), .data(data), \
      .polarity(polarity), .inact_pcl(1'b0), .inact_pda(1'b0), .enable(1'b0), .intr_done(1'b0), \
      .pcl(v[8]), .pda(v[7]), .done_seen(v[6]), .eot(v[5]), .en_tl(v[4]), .dis_tl(v[3]), \
      .cfg_upd(v[2]), .done_clr(v[1]), .err_inj(v[0]), \
      .chk_err(chk_err[k]), .n_compared(n_cmp[k]), .n_ignored(n_ign[k]), \
      .item_valid(item_valid[k]), .item_len(item_len[k]), .item_bits(item_bits[k]), \
      .item_match(item_match[k]), .exp_len(exp_len[k]), .exp_pat(exp_pat[k]), \
      .cmp_valid(cmp_valid[k]), .cmp_match(cmp_match[k]), \
      .err_cmp(), .err_eot_exp(), .err_eot_fifo(), .n_mon_dropped(n_drop[k]), \
      .mon_bit_valid(), .mon_bit(), .mon_wait_done(), .sb_start(), .sb_stop(), \
      .exp_q_cnt(), .dut_q_cnt(), .cfg_oob(cfg_oob[k]), .scn_oob(scn_oob[k]))

  genvar g;
  generate
    for (g = 0; g < 4; g++) begin : g_m
      pattgen_checker_master #(.PDA_PREV(g[0]), .SEQ_FIRST(g[1])) u `PORTS(g);
    end
    for (g = 0; g < 4; g++) begin : g_e
      pattgen_checker_eg #(.PDA_PREV(g[0]), .SEQ_FIRST(g[1])) u `PORTS(g + 4);
    end
  endgenerate
  pattgen_checker_master #(.EN_SCB(1'b0)) u8 `PORTS(8);
  pattgen_checker_eg     #(.DEBUG(1'b0))  u9 `PORTS(9);

  always #5 clk = ~clk;

  integer fi, fo, r, id, ncyc, cyc, k;
  integer i_len, i_reps, i_pol;
  reg [63:0] i_data;
  reg [N-1:0] p_err, p_cfg, p_scn;
  string fin, fout;

  initial begin
    if (!$value$plusargs("stim=%s", fin))  fin  = "stim.txt";
    if (!$value$plusargs("out=%s",  fout)) fout = "out.txt";
    fi = $fopen(fin, "r");
    fo = $fopen(fout, "w");
    v = 9'd0; len = 0; reps = 0; data = 0; polarity = 0;
    while ($fscanf(fi, "T %d %d %d %h %d %d\n", id, i_len, i_reps, i_data, i_pol, ncyc) == 6) begin
      // reset for two clocks
      rst_n = 1'b0; v = 9'd0;
      len = i_len[5:0]; reps = i_reps[9:0]; data = i_data; polarity = i_pol[0];
      @(posedge clk); @(posedge clk); #1;
      rst_n = 1'b1;
      p_err = '0; p_cfg = '0; p_scn = '0;
      for (cyc = 0; cyc < ncyc; cyc = cyc + 1) begin
        r = $fscanf(fi, "%b\n", v);
        #8;  // just before the posedge that ends this step
        for (k = 0; k < N; k = k + 1) begin
          if (item_valid[k] || cmp_valid[k] || (chk_err[k] != p_err[k]) ||
              (cfg_oob[k] != p_cfg[k]) || (scn_oob[k] != p_scn[k]) || (cyc == ncyc - 1)) begin
            $fdisplay(fo, "%0d %0d %0d %b %b %0d %h %b %b %b %0d %0d %0d %b %b %0d %h",
                      id, k, cyc, chk_err[k], item_valid[k], item_len[k], item_bits[k],
                      item_match[k], cmp_valid[k], cmp_match[k], n_cmp[k], n_ign[k], n_drop[k],
                      cfg_oob[k], scn_oob[k], exp_len[k], exp_pat[k]);
          end
          p_err[k] = chk_err[k]; p_cfg[k] = cfg_oob[k]; p_scn[k] = scn_oob[k];
        end
        @(posedge clk); #1;
      end
    end
    $fclose(fo);
    $finish;
  end
endmodule

`default_nettype wire
