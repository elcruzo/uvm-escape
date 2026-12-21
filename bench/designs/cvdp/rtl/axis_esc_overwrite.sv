// ESCAPE CANDIDATE: s_axis_tready held high after reset; a beat accepted while the output is
// stalled AND the skid register is already full overwrites the skid register (data loss on a
// >=2-cycle back-pressure stall). Same bug class the CVDP problem asks to fix.
module axis_broadcast (
  input wire clk, input wire rst_n,
  input wire [7:0] s_axis_tdata, input wire s_axis_tvalid, output reg s_axis_tready,
  output wire [7:0] m_axis_tdata_1, output wire m_axis_tvalid_1, input wire m_axis_tready_1,
  output wire [7:0] m_axis_tdata_2, output wire m_axis_tvalid_2, input wire m_axis_tready_2,
  output wire [7:0] m_axis_tdata_3, output wire m_axis_tvalid_3, input wire m_axis_tready_3);
  reg [7:0] out_d, skid_d; reg out_v, skid_v;
  wire all_rdy = m_axis_tready_1 & m_axis_tready_2 & m_axis_tready_3;
  wire take = s_axis_tvalid & s_axis_tready;
  wire free = !out_v || all_rdy;
  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin out_d <= 0; out_v <= 0; skid_d <= 0; skid_v <= 0; s_axis_tready <= 0; end
    else begin
      s_axis_tready <= 1'b1;                               // BUG: never back-pressures upstream
      if (free) begin
        if (skid_v) begin out_d <= skid_d; out_v <= 1; skid_v <= take; if (take) skid_d <= s_axis_tdata; end
        else begin out_d <= take ? s_axis_tdata : out_d; out_v <= take; end
      end else if (take) begin skid_d <= s_axis_tdata; skid_v <= 1; end  // BUG: overwrites full skid
    end
  end
  assign m_axis_tdata_1 = out_d; assign m_axis_tvalid_1 = out_v;
  assign m_axis_tdata_2 = out_d; assign m_axis_tvalid_2 = out_v;
  assign m_axis_tdata_3 = out_d; assign m_axis_tvalid_3 = out_v;
endmodule
