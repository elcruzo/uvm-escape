// Same spec-faithful behaviour as arbiter_spec.sv, but the priority encode is done inside the
// clocked block (no continuous-assign / always@* stage in front of the flops).
module arb_v2(input clk, input reset, input [7:0] req, input [7:0] priority_override,
    output reg [7:0] grant, output reg valid, output reg [2:0] grant_index);
  integer i; reg [7:0] src; reg [2:0] idx; reg found;
  always @(posedge clk or posedge reset) begin
    src = (priority_override != 8'd0) ? priority_override : req;
    found = 0; idx = 0;
    for (i = 7; i >= 0; i = i - 1) if (src[i]) begin found = 1; idx = i[2:0]; end
    if (reset) begin grant <= 0; valid <= 0; grant_index <= 0; end
    else begin grant <= found ? (8'd1 << idx) : 8'd0; valid <= found; grant_index <= idx; end
  end
endmodule
