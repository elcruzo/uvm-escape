// SymbiYosys smoke test of the checker ports with free pins: the assertion states that no trace
// is accepted in-grammar with three items and two word comparisons.  It is expected to FAIL; the
// counterexample is such a trace (non-vacuity of chk_err = 0).  Not a result of the project.
//
//   [options]  mode bmc / depth 30 / expect fail / aigsmt none
//   [engines]  abc bmc3
//   [script]   read_verilog -sv -formal [-DEG] csrng_checker_<master|eg>.sv formal_smoke.sv
//              prep -top smoke2
`default_nettype none
module smoke2 (input wire clk);
  (* anyseq *) wire        req_valid, req_ready, rsp_ack, gb_valid, gb_ready, gb_fips, es_req, es_ack, es_fips, eot;
  (* anyseq *) wire [31:0] req_bus;
  (* anyseq *) wire [2:0]  rsp_sts, gb_tag;
  (* anyseq *) wire [1:0]  arb_idx;
  (* anyconst *) wire      ffe, ff;
  reg [7:0] t = 0;
  always @(posedge clk) t <= t + 1'b1;
  wire rst_n = (t != 0);
  wire chk_err, item_valid, cfg_oob, blocked, gopen, b_oob, h_oob, inst, compl, heq;
  wire [31:0] n_cmp, n_wrd, n_ign, n_itm;
  wire [2:0] scn, ek, es;
  wire [15:0] el;
`ifdef EG
  csrng_checker_eg u (
`else
  csrng_checker_master u (
`endif
    .clk, .rst_n, .enable(1'b1), .fips_force_en(ffe), .fips_force(ff), .reseed_interval(32'hFFFF_FFFF),
    .req_valid, .req_bus, .gb_ready, .req_ready, .rsp_ack, .rsp_sts, .gb_valid, .gb_fips, .gb_tag,
    .es_req, .es_ack, .es_fips, .arb_idx, .eot,
    .chk_err(chk_err), .item_valid(item_valid), .n_compared(n_cmp), .n_words(n_wrd), .n_ignored(n_ign),
    .n_items(n_itm), .chk_blocked(blocked), .gen_open(gopen), .cfg_oob(cfg_oob), .scn_oob(scn),
    .bound_oob(b_oob), .hist_oob(h_oob), .err_kind(ek), .err_line(el), .exp_sts(es), .sb_inst(inst),
    .sb_compl(compl), .hist_eq(heq));
  always @(posedge clk) begin
    if (rst_n) begin
      // an accepted in-grammar trace with a seeded Instantiate, a Generate of two words and an Uninstantiate
      a_accept: assert (!(eot && !chk_err && !cfg_oob && scn == 3'b000 && n_wrd == 32'd2 && n_itm == 32'd3 && !inst));
      // a data mismatch
    end
  end
endmodule
`default_nettype wire
