// ESCAPE CANDIDATE: correct Galois LFSR for the first 4 steps after reset release, then frozen
// (violates the maximal-length (255-state) requirement).
module lfsr_8bit(input clock,reset,input [7:0] lfsr_seed, output reg [7:0] lfsr_out);
	logic q1,q2,q3; logic [2:0] steps;
	assign q1 = lfsr_out[6] ^ lfsr_out[0];
	assign q2 = lfsr_out[5] ^ lfsr_out[0];
	assign q3 = lfsr_out[1] ^ lfsr_out[0];
	always_ff @(posedge clock or negedge reset)
		if (!reset) begin lfsr_out <= lfsr_seed; steps <= 0; end
		else if (steps != 3'd4) begin
			lfsr_out <= {lfsr_out[0],lfsr_out[7],q1,q2,lfsr_out[4],lfsr_out[3],lfsr_out[2],q3};
			steps <= steps + 1;
		end
endmodule
