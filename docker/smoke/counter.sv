// Smoke test: a 4-bit counter that wraps at 9. The assertion q <= LIMIT holds for
// LIMIT = 9 (counter.sby) and fails at step 9 for LIMIT = 8 (counter_fail.sby).
module counter #(parameter logic [3:0] LIMIT = 4'd9)
                (input logic clk, input logic rst, output logic [3:0] q);
  initial q = 4'd0;
  always_ff @(posedge clk) begin
    if (rst || q == 4'd9) q <= 4'd0;
    else                  q <= q + 4'd1;
  end
  always_comb assert (q <= LIMIT);
endmodule
