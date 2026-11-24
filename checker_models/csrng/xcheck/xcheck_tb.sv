// Cross-check testbench for csrng_checker_{master,eg}.sv (Verilator 5 or Icarus Verilog 12).
// Reads a stimulus file written by xcheck.py, drives six checker instances with the same inputs
// and writes one line per instance for every line on which an output changes, and for the last
// line of each trace.  Formats: xcheck.py.
//
// Instances:  k = 0  csrng_checker_master, default bounds (NC 6, GL 4, NS 3)
//             k = 1  csrng_checker_eg,     default bounds
//             k = 2  csrng_checker_master, NC 3, GL 2, NS 1
//             k = 3  csrng_checker_eg,     NC 3, GL 2, NS 1
//             k = 4  csrng_checker_master, NC 9, GL 7, NS 4, DEBUG 0
//             k = 5  csrng_checker_eg,     NC 9, GL 7, NS 4, DEBUG 0
`timescale 1ns/1ps
`default_nettype none

module xcheck_tb;
  localparam int N = 6;

  logic        clk = 1'b0;
  logic        rst_n = 1'b0;
  logic        ffe, ff;
  logic [31:0] rsi;
  // {rv, rr, bus[31:0], ack, sts[2:0], gv, gr, gf, tag[2:0], er, ea, ef, arb[1:0], eot}
  logic [49:0] v;

  wire         chk_err [N];
  wire         item_valid [N];
  wire [31:0]  n_cmp [N];
  wire [31:0]  n_wrd [N];
  wire [31:0]  n_ign [N];
  wire [31:0]  n_itm [N];
  wire         blocked [N];
  wire         gen_open [N];
  wire         cfg_oob [N];
  wire [2:0]   scn_oob [N];
  wire         bound_oob [N];
  wire         hist_oob [N];
  wire [2:0]   err_kind [N];
  wire [15:0]  err_line [N];
  wire [2:0]   exp_sts [N];
  wire         sb_inst [N];
  wire         sb_compl [N];
  wire         hist_eq [N];
  wire         tag_oob [N];
  wire         order_dep [N];
  wire         pending_eot [N];

  `define PORTS(k) ( \
      .clk(clk), .rst_n(rst_n), .enable(1'b1), .fips_force_en(ffe), .fips_force(ff), \
      .reseed_interval(rsi), \
      .req_valid(v[49]), .req_ready(v[48]), .req_bus(v[47:16]), .rsp_ack(v[15]), .rsp_sts(v[14:12]), \
      .gb_valid(v[11]), .gb_ready(v[10]), .gb_fips(v[9]), .gb_tag(v[8:6]), \
      .es_req(v[5]), .es_ack(v[4]), .es_fips(v[3]), .arb_idx(v[2:1]), .eot(v[0]), \
      .chk_err(chk_err[k]), .item_valid(item_valid[k]), .n_compared(n_cmp[k]), .n_words(n_wrd[k]), \
      .n_ignored(n_ign[k]), .n_items(n_itm[k]), .chk_blocked(blocked[k]), .gen_open(gen_open[k]), \
      .cfg_oob(cfg_oob[k]), .scn_oob(scn_oob[k]), .bound_oob(bound_oob[k]), .hist_oob(hist_oob[k]), \
      .err_kind(err_kind[k]), .err_line(err_line[k]), .exp_sts(exp_sts[k]), .sb_inst(sb_inst[k]), \
      .sb_compl(sb_compl[k]), .hist_eq(hist_eq[k]), .tag_oob(tag_oob[k]), .order_dep(order_dep[k]), \
      .pending_eot(pending_eot[k]))

  csrng_checker_master u0 `PORTS(0);
  csrng_checker_eg     u1 `PORTS(1);
  csrng_checker_master #(.NC(3), .GL(2), .NS(1)) u2 `PORTS(2);
  csrng_checker_eg     #(.NC(3), .GL(2), .NS(1)) u3 `PORTS(3);
  csrng_checker_master #(.NC(9), .GL(7), .NS(4), .DEBUG(1'b0)) u4 `PORTS(4);
  csrng_checker_eg     #(.NC(9), .GL(7), .NS(4), .DEBUG(1'b0)) u5 `PORTS(5);

  always #5 clk = ~clk;

  integer fi, fo, r, id, ncyc, cyc, k;
  integer i_ffe, i_ff;
  reg [31:0] i_rsi;
  reg [127:0] cur, prev [N];
  string fin, fout;

  initial begin
    if (!$value$plusargs("stim=%s", fin))  fin  = "stim.txt";
    if (!$value$plusargs("out=%s",  fout)) fout = "out.txt";
    fi = $fopen(fin, "r");
    fo = $fopen(fout, "w");
    v = '0; ffe = 0; ff = 0; rsi = 32'hFFFF_FFFF;
    while ($fscanf(fi, "T %d %d %d %d %h\n", id, ncyc, i_ffe, i_ff, i_rsi) == 5) begin
      rst_n = 1'b0; v = '0;
      ffe = i_ffe[0]; ff = i_ff[0]; rsi = i_rsi;
      @(posedge clk); @(posedge clk); #1;
      rst_n = 1'b1;
      for (cyc = 0; cyc < ncyc; cyc = cyc + 1) begin
        r = $fscanf(fi, "%h\n", v);
        #8;  // just before the posedge that ends this line
        for (k = 0; k < N; k = k + 1) begin
          cur = {chk_err[k], item_valid[k], n_cmp[k][15:0], n_wrd[k][15:0], n_ign[k][15:0], n_itm[k][15:0],
                 blocked[k], gen_open[k], cfg_oob[k], scn_oob[k], bound_oob[k], hist_oob[k], err_kind[k],
                 err_line[k], exp_sts[k], sb_inst[k], sb_compl[k], hist_eq[k], tag_oob[k], order_dep[k],
                 pending_eot[k]};
          if ((cyc == 0) || (cur != prev[k]) || (cyc == ncyc - 1)) begin
            $fdisplay(fo, "%0d %0d %0d %b %b %0d %0d %0d %0d %b %b %b %0d %b %b %0d %0d %0d %b %b %b %b %b %b",
                      id, k, cyc, chk_err[k], item_valid[k], n_cmp[k], n_wrd[k], n_ign[k], n_itm[k],
                      blocked[k], gen_open[k], cfg_oob[k], scn_oob[k], bound_oob[k], hist_oob[k],
                      err_kind[k], err_line[k], exp_sts[k], sb_inst[k], sb_compl[k], hist_eq[k],
                      tag_oob[k], order_dep[k], pending_eot[k]);
          end
          prev[k] = cur;
        end
        @(posedge clk); #1;
      end
    end
    $fclose(fo);
    $finish;
  end
endmodule

`default_nettype wire
