module eq; reg clk=0, reset=1; reg [7:0] req=0, po=0; wire [7:0] g1,g2; wire v1,v2; wire [2:0] i1,i2; integer n, bad=0;
arb_v1 a(clk,reset,req,po,g1,v1,i1); arb_v2 b(clk,reset,req,po,g2,v2,i2); always #5 clk=~clk;
initial begin #12 reset=0; for (n=0;n<20000;n=n+1) begin @(negedge clk); if ({g1,v1,i1}!=={g2,v2,i2}) begin bad=bad+1; $display("mismatch n=%0d t=%0t %b %b %b | %b %b %b",n,$time,g1,v1,i1,g2,v2,i2); end
 req=$random; po=($random%4==0)?$random:0; reset=($random%50==0); end $display("cycle-equivalence mismatches v1 vs v2 (async-reset forms): %0d / 20000",bad); $finish; end endmodule
