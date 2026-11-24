// Hand-written miter for test T3: the generated model (behind pgd_port) against the audited hand
// port, on free inputs, under the hand port's scenario constraints (cfg_oob and scn_oob low) and
// with the flags of the generated model low.  Compared after every line: chk_err, n_compared
// (8 bits), n_ignored (8 bits).
`default_nettype none
module pgd_miter (
  input wire clk,
  input wire [31:0] prediv, input wire [5:0] len, input wire [9:0] reps, input wire [63:0] data,
  input wire polarity, input wire pcl, input wire pda, input wire done_seen, input wire eot,
  input wire en_tl, input wire dis_tl, input wire cfg_upd, input wire done_clr, input wire rd0_seen
);
  reg        rst_n = 1'b0;
  reg        ended = 1'b0;
  (* anyconst *) reg [31:0] c_prediv;
  (* anyconst *) reg [5:0]  c_len;
  (* anyconst *) reg [9:0]  c_reps;
  (* anyconst *) reg [63:0] c_data;
  (* anyconst *) reg        c_pol;
  always @(posedge clk) begin
    rst_n <= 1'b1;
    if (rst_n && eot) ended <= 1'b1;
  end
  wire h_err, h_cfg_oob, h_scn_oob, d_err, d_oos;
  wire [31:0] h_ncmp, h_nign;
  wire [7:0]  d_ncmp, d_nign;
  `PGD_HAND #(.DEBUG(1'b0)) u_hand (
    .clk(clk), .rst_n(rst_n), .prediv(prediv), .len(len), .reps(reps), .data(data), .polarity(polarity),
    .inact_pcl(1'b0), .inact_pda(1'b0), .enable(1'b0), .intr_done(1'b0), .pcl(pcl), .pda(pda),
    .done_seen(done_seen), .eot(eot), .en_tl(en_tl), .dis_tl(dis_tl), .cfg_upd(cfg_upd), .done_clr(done_clr),
    .err_inj(1'b0), .rd0_seen(rd0_seen),
    .chk_err(h_err), .n_compared(h_ncmp), .n_ignored(h_nign), .cfg_oob(h_cfg_oob), .scn_oob(h_scn_oob));
  pgd_port u_derived (
    .clk(clk), .rst_n(rst_n), .prediv(prediv), .len(len), .reps(reps), .data(data), .polarity(polarity),
    .inact_pcl(1'b0), .inact_pda(1'b0), .enable(1'b0), .intr_done(1'b0), .pcl(pcl), .pda(pda),
    .done_seen(done_seen), .eot(eot), .en_tl(en_tl), .dis_tl(dis_tl), .cfg_upd(cfg_upd), .done_clr(done_clr),
    .err_inj(1'b0), .rd0_seen(rd0_seen),
    .chk_err(d_err), .n_compared(d_ncmp), .n_ignored(d_nign), .item_valid(), .oos(d_oos));
  always @* begin
    // static configuration
    assume (prediv == c_prediv && len == c_len && reps == c_reps && data == c_data && polarity == c_pol);
    if (rst_n) begin
      assume (!h_cfg_oob && !h_scn_oob);      // the hand port's contract
      assume (!d_oos);                        // the generated model's contract (bounds, flags)
      assume (!ended || !(eot | en_tl | dis_tl | cfg_upd | done_clr | rd0_seen | done_seen));
      if (!ended || eot) begin
        a_err:  assert (h_err == d_err);
        a_ncmp: assert (h_ncmp[7:0] == d_ncmp);
        a_nign: assert (h_nign[7:0] == d_nign);
      end
    end
  end
endmodule
`default_nettype wire
