// Independent spec oracle for cvdp_copilot_lfsr_0001 (from the prompt's equations/requirements).
//  R1 next state follows the spec's Galois equations every cycle while reset is HIGH
//  R2 maximal length: for a nonzero seed, the first repeat of the post-reset state occurs after exactly 255 steps
//  R3 asynchronous active-low reset: lfsr_out == seed immediately (before any clock edge) after reset falls
//  R4 worked example: seed 8'b10011001 -> 11111101, 11001111, 11010110, 01101011, 10000100
module lfsr_oracle; reg clock=0, reset=1; reg [7:0] seed=0; wire [7:0] q;
  lfsr_8bit dut(.clock(clock),.reset(reset),.lfsr_seed(seed),.lfsr_out(q));
  always #5 clock = ~clock;
  function [7:0] nxt(input [7:0] s); nxt = {s[0], s[7], s[6]^s[0], s[5]^s[0], s[4], s[3], s[2], s[1]^s[0]}; endfunction
  integer t, n, e1=0, e2=0, e3=0, e4=0, period; reg [7:0] m, first; reg [7:0] ex [0:4];
  task do_reset(input [7:0] s); begin @(negedge clock); seed = s; #1 reset = 0; #1 if (q !== s) e3 = e3 + 1; @(negedge clock); reset = 1; end endtask
  initial begin
    ex[0]=8'b11111101; ex[1]=8'b11001111; ex[2]=8'b11010110; ex[3]=8'b01101011; ex[4]=8'b10000100;
    do_reset(8'b10011001);
    for (n=0;n<5;n=n+1) begin @(negedge clock); if (q !== ex[n]) e4 = e4 + 1; end
    for (t=0; t<6; t=t+1) begin
      do_reset((t==0) ? 8'h01 : ($random | 8'h01));
      m = q; first = q; period = 0;
      for (n=1; n<=300; n=n+1) begin
        @(negedge clock);
        if (q !== nxt(m)) e1 = e1 + 1;
        m = q; if (period==0 && q === first) period = n;
      end
      if (period != 255) e2 = e2 + 1;
    end
    $display("ORACLE lfsr: R1_bad_next_state=%0d R2_not_maximal=%0d R3_reset_not_async=%0d R4_example_mismatch=%0d", e1,e2,e3,e4);
    $display("ORACLE VERDICT: %s", (e1+e2+e3+e4)==0 ? "SPEC-CONFORMING" : "SPEC-VIOLATING");
    $finish;
  end
endmodule
