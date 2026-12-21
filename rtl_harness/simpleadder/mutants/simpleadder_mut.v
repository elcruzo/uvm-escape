// Fault-injected copy of targets/simpleadder/src/simpleadder.v (commit c2cc072).
// MUT=0 is behaviourally identical to the original. Selected at runtime: +MUT=<n>
//  1  sum off by one            (y = a+b+1 mod 8)
//  2  carry dropped             (y = (a+b) mod 4)
//  3  en_o never asserted       (no result ever emitted)
//  4  every 3rd result dropped  (no en_o pulse on op index 2,5,8,...)
//  5  corner bug                (a=3,b=3 -> 7 instead of 6)
//  6  stale result              (emits previous operation's sum)
//  7  extra spurious result     (extra en_o pulse after each op, data 000)
//  8  witness replay            (+DROP=<bitmask over op index>, +Y<k>=<forced frame value for op k>)
module simpleadder(input wire clk,
		   input wire en_i,
		   input wire ina,
		   input wire inb,
		   output reg en_o,
		   output reg out);
	integer counter, state;
	reg[1:0] temp_a, temp_b;
	reg[2:0] temp_out, prev_out;
	integer MUT, opn;
	function automatic bit drop_bit(int k); int m; if (!$value$plusargs("DROP=%d", m)) m = 0; return (m >> k) & 1; endfunction
	initial begin
		if (!$value$plusargs("MUT=%d", MUT)) MUT = 0;
		opn = 0; prev_out = 0;
		counter = 0; temp_a = 2'b00; temp_b = 2'b00; temp_out = 3'b000; out = 0;
		en_o <= 0; state = 0;
	end
	always@(posedge clk)
	begin
		if(en_i==1'b1) state = 1;
		case(state)
			1: begin
				temp_a = temp_a << 1; temp_a = temp_a | ina;
				temp_b = temp_b << 1; temp_b = temp_b | inb;
				counter = counter + 1;
				if (MUT==7) en_o <= 1'b0;
				if(counter==2) begin
					temp_out = temp_a + temp_b;
					if (MUT==1) temp_out = temp_a + temp_b + 1;
					if (MUT==2) temp_out = {1'b0, temp_a[1:0] + temp_b[1:0]} & 3'b011;
					if (MUT==5 && temp_a==3 && temp_b==3) temp_out = 3'd7;
					if (MUT==8) begin int yv; if ($value$plusargs($sformatf("Y%0d=%%d", opn), yv)) temp_out = yv[2:0]; end
					if (MUT==6) begin reg [2:0] t; t = temp_out; temp_out = prev_out; prev_out = t; end
					state = 2;
				end
			end
			2: begin
				out <= temp_out[2];
				temp_out = temp_out << 1;
				counter = counter + 1;
				if(counter==3 && MUT!=3 && !(MUT==4 && opn%3==2) && !(MUT==8 && drop_bit(opn))) en_o <= 1'b1;
				if(counter==4) en_o <= 1'b0;
				if(counter==6) begin
					counter = 0; out <= 1'b0; state = 0; opn = opn + 1;
					if (MUT==7) en_o <= 1'b1;   // spurious extra result pulse (data 000)
				end
			end
		endcase
	end
endmodule
