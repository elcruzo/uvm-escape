// arbiter_spec.sv with async reset (to isolate the Test Case 3 failure)
// Spec-faithful fixed_priority_arbiter written from docs/specification.md (not CVDP's reference):
// synchronous active-high reset; override grants its lowest-index (highest-priority) set bit; one-hot grant.
module fixed_priority_arbiter(input clk, input reset, input [7:0] req, input [7:0] priority_override,
    output reg [7:0] grant, output reg valid, output reg [2:0] grant_index);
  wire [7:0] src = (priority_override != 8'd0) ? priority_override : req;
  integer i; reg [2:0] idx; reg found;
  always @* begin found = 0; idx = 0;
    for (i = 7; i >= 0; i = i - 1) if (src[i]) begin found = 1; idx = i[2:0]; end end
  always @(posedge clk or posedge reset) begin
    if (reset) begin grant <= 0; valid <= 0; grant_index <= 0; end
    else begin grant <= found ? (8'd1 << idx) : 8'd0; valid <= found; grant_index <= idx; end
  end
endmodule
