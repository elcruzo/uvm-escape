`default_nettype none
// Formal sanity wrapper: environment obligations E1, E4 only; all design outputs free.
module wrap (
  input wire clk,
  input wire fips_force_en, fips_force, input wire [31:0] reseed_interval,
  input wire req_valid, input wire [31:0] req_bus, input wire gb_ready,
  input wire req_ready, rsp_ack, input wire [2:0] rsp_sts, input wire gb_valid, gb_fips,
  input wire [2:0] gb_tag, input wire es_req, es_ack, es_fips
);
  reg rst_n = 1'b0;
  always @(posedge clk) rst_n <= 1'b1;
  wire spec_viol, silent_viol, cfg_oob, exp_sts_valid, exp_fips, exp_fips_valid;
  wire [25:0] req_viol; wire [23:0] silent_id; wire [2:0] exp_sts;
  csrng_spec_oracle #(.CNT_W(3)) u (.enable(1'b1), .*);
  reg [3:0] n = 0;
  always @(posedge clk) if (rst_n && n != 4'd15) n <= n + 1;
  always @(posedge clk) begin
    assume (!es_ack || es_req);
    if (rst_n) begin
      assert (spec_viol == (req_viol != 0));
      assert (silent_viol == (silent_id != 0));
      assert (!cfg_oob);
      // reachability: a clean trace with an instantiate, a seeded flag and a judged word
      cover (!spec_viol && !silent_viol && exp_fips_valid && exp_fips && gb_valid && gb_ready);
      cover (req_viol[5] && $past(!spec_viol));     // REQ-06 as first violation
      cover (silent_id[8] && !spec_viol);
    end
  end
endmodule
