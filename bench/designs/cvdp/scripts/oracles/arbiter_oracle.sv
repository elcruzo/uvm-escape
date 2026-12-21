// Independent spec oracle for cvdp_agentic_fixed_arbiter_0001 (written from docs/specification.md).
// Inputs change at negedge only (race-free). Rules checked after every posedge:
//  R1 grant has at most one bit set ("single bit set")      R2 grant_index == index of grant bit
//  R3 valid == (grant != 0)                                 R4 next-state per spec: override!=0 -> its
//  lowest-index (highest-priority) bit; else lowest req bit; else zeros
//  R5 synchronous reset: asserting reset between edges must NOT change outputs before the next posedge
module arbiter_oracle; reg clk=0, reset=1; reg [7:0] req=0, po=0;
  wire [7:0] grant; wire valid; wire [2:0] gi;
  fixed_priority_arbiter dut(.clk(clk),.reset(reset),.req(req),.priority_override(po),.grant(grant),.valid(valid),.grant_index(gi));
  always #5 clk = ~clk;
  integer n, k, e1=0,e2=0,e3=0,e4=0,e5=0; reg [7:0] src, exp_g; reg [2:0] exp_i; reg [7:0] snap; reg exp_rst;
  function [3:0] low(input [7:0] x); integer j; begin low = 8; for (j=7;j>=0;j=j-1) if (x[j]) low=j; end endfunction
  initial begin
    @(negedge clk); @(negedge clk); reset = 0;
    for (n=0; n<5000; n=n+1) begin
      @(negedge clk);
      req = $random; po = ($random % 3 == 0) ? $random : 0; exp_rst = ($random % 40 == 0);
      if (exp_rst) begin snap = grant; #2 reset = 1; #1 if (grant !== snap) e5 = e5 + 1; end
      src = (po != 0) ? po : req; k = low(src);
      exp_g = exp_rst ? 0 : (k==8 ? 0 : (8'd1 << k)); exp_i = (exp_rst || k==8) ? 0 : k[2:0];
      @(posedge clk); #1;
      if (grant !== 0 && ((grant & (grant-1)) !== 0)) e1 = e1 + 1;
      if (grant !== 0 && (8'd1 << gi) !== grant) e2 = e2 + 1;
      if (valid !== (grant != 0)) e3 = e3 + 1;
      if (grant !== exp_g || (!exp_rst && k!=8 && gi !== exp_i)) e4 = e4 + 1;
      reset = 0;
    end
    $display("ORACLE arbiter: R1_multi_hot_grant=%0d R2_bad_index=%0d R3_bad_valid=%0d R4_wrong_grant=%0d R5_async_reset=%0d", e1,e2,e3,e4,e5);
    $display("ORACLE VERDICT: %s", (e1+e2+e3+e4+e5)==0 ? "SPEC-CONFORMING" : "SPEC-VIOLATING");
    $finish;
  end
endmodule
