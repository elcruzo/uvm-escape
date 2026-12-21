// Independent spec oracle for cvdp_agentic_axis_broadcaster_0001 (from the prompt):
// "takes a single AXI Stream input and distributes it to three output channels ... data is only forwarded
// when all receivers are ready ... handle back pressure" and the bug report "data ... is lost".
// Transfer definitions: input beat = s_tvalid & s_tready at posedge; output beat = m_tvalid & all three
// m_tready at posedge (synchronised broadcast). Inputs change at negedge only, random valid/ready.
//  R1 every accepted input beat appears exactly once, in order, on the outputs (no loss / dup / phantom)
//  R2 the three output channels carry identical tvalid/tdata
//  R3 liveness: with all readies high the pipeline drains (no stuck beats at end)
module axis_oracle; reg clk=0, rst_n=0; reg [7:0] sd=0; reg sv=0; wire sr;
  wire [7:0] d1,d2,d3; wire v1,v2,v3; reg r1=0,r2=0,r3=0;
  axis_broadcast dut(.clk(clk),.rst_n(rst_n),.s_axis_tdata(sd),.s_axis_tvalid(sv),.s_axis_tready(sr),
    .m_axis_tdata_1(d1),.m_axis_tvalid_1(v1),.m_axis_tready_1(r1),.m_axis_tdata_2(d2),.m_axis_tvalid_2(v2),.m_axis_tready_2(r2),
    .m_axis_tdata_3(d3),.m_axis_tvalid_3(v3),.m_axis_tready_3(r3));
  always #5 clk = ~clk;
  reg [7:0] q [0:65535]; integer wr=0, rd=0, e1=0, e2=0, n; reg [7:0] cnt=0;
  always @(posedge clk) if (rst_n) begin
    if (v1 && r1 && r2 && r3) begin
      if (rd >= wr) e1 = e1 + 1; else begin if (d1 !== q[rd]) e1 = e1 + 1; rd = rd + 1; end
    end
    if (sv && sr) begin q[wr] = sd; wr = wr + 1; end
    if (v1 !== v2 || v1 !== v3 || (v1 && (d1 !== d2 || d1 !== d3))) e2 = e2 + 1;
  end
  initial begin
    repeat (2) @(negedge clk); rst_n = 1;
    for (n=0; n<4000; n=n+1) begin
      @(negedge clk);
      if (!(sv && !sr)) begin sv = ($random % 3 != 0); if (sv) begin cnt = cnt + 1; sd = cnt; end end // hold beat while stalled
      r1 = ($random % 4 != 0); r2 = ($random % 4 != 0); r3 = ($random % 5 != 0);
    end
    @(negedge clk); r1 = 1; r2 = 1; r3 = 1; n = 0; while (sv && !sr && n < 50) begin @(negedge clk); n = n + 1; end sv = 0;
    repeat (10) @(negedge clk);
    $display("ORACLE axis: in_beats=%0d out_beats=%0d R1_order_loss_dup=%0d R2_channel_mismatch=%0d R3_undrained=%0d", wr, rd, e1, e2, wr-rd);
    $display("ORACLE VERDICT: %s", (e1+e2+(wr-rd))==0 ? "SPEC-CONFORMING" : "SPEC-VIOLATING");
    $finish;
  end
endmodule
