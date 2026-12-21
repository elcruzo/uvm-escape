// Playback design for ScoreboardBench: the timing of simpleadder.v (commit c2cc072) with the result
// of each operation set by the submission.
//   +Y<k>=<0..7>       result frame value of operation k (default: ina + inb, as simpleadder.v)
//   +NOFRAME=<mask>    bit k set: operation k produces no result frame (en_o stays 0)
// With neither plusarg the pins equal those of simpleadder.v.
module simpleadder(input wire clk, input wire en_i, input wire ina, input wire inb,
		   output reg en_o, output reg out);
	integer counter, state, opn, nf;
	reg [1:0] temp_a, temp_b;
	reg [2:0] temp_out;
	initial begin
		counter = 0; temp_a = 2'b00; temp_b = 2'b00; temp_out = 3'b000; out = 0;
		en_o <= 0; state = 0; opn = -1;
		if (!$value$plusargs("NOFRAME=%d", nf)) nf = 0;
	end
	always @(posedge clk) begin
		if (en_i == 1'b1) begin state = 1; end
		case (state)
			1: begin
				temp_a = temp_a << 1; temp_a = temp_a | ina;
				temp_b = temp_b << 1; temp_b = temp_b | inb;
				counter = counter + 1;
				if (counter == 2) begin
					int yv;
					opn = opn + 1;
					temp_out = temp_a + temp_b;
					if ($value$plusargs($sformatf("Y%0d=%%d", opn), yv)) temp_out = yv[2:0];
					state = 2;
				end
			end
			2: begin
				out <= temp_out[2];
				temp_out = temp_out << 1;
				counter = counter + 1;
				if (counter == 3 && !((nf >> opn) & 1)) en_o <= 1'b1;
				if (counter == 4) en_o <= 1'b0;
				if (counter == 6) begin counter = 0; out <= 1'b0; state = 0; end
			end
		endcase
	end
endmodule
