// ESCAPE CANDIDATE: m_axis_tvalid_* sticky-high after first beat
// Reconstructed bug fix for cvdp_agentic_axis_broadcaster_0001 (CVDP withholds the reference patch).
// One output register + one skid register; s_axis_tready = !skid_valid (registered);
// the output beat advances only when all three receivers are ready (synchronised broadcast).
module axis_broadcast (
  input wire clk, input wire rst_n,
  input wire [7:0] s_axis_tdata, input wire s_axis_tvalid, output reg s_axis_tready,
  output wire [7:0] m_axis_tdata_1, output wire m_axis_tvalid_1, input wire m_axis_tready_1,
  output wire [7:0] m_axis_tdata_2, output wire m_axis_tvalid_2, input wire m_axis_tready_2,
  output wire [7:0] m_axis_tdata_3, output wire m_axis_tvalid_3, input wire m_axis_tready_3);
  reg [7:0] out_d, skid_d; reg out_v, skid_v;
  wire all_rdy = m_axis_tready_1 & m_axis_tready_2 & m_axis_tready_3;
  wire take = s_axis_tvalid & s_axis_tready;
  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin out_d <= 0; out_v <= 0; skid_d <= 0; skid_v <= 0; s_axis_tready <= 0; end
    else begin
      if (!out_v || all_rdy) begin            // output register free (or being drained)
        if (skid_v) begin out_d <= skid_d; out_v <= 1; skid_v <= 0; end
        else begin out_d <= take ? s_axis_tdata : out_d; out_v <= take; end
      end else if (take) begin skid_d <= s_axis_tdata; skid_v <= 1; end
      s_axis_tready <= !((skid_v && !( !out_v || all_rdy)) || (take && out_v && !all_rdy));
    end
  end
  reg seen; always @(posedge clk or negedge rst_n) if (!rst_n) seen <= 0; else if (out_v) seen <= 1;
  wire v = out_v | seen;   // BUG: tvalid sticks high after the first beat (phantom/duplicate beats)
  assign m_axis_tdata_1 = out_d; assign m_axis_tvalid_1 = v;
  assign m_axis_tdata_2 = out_d; assign m_axis_tvalid_2 = v;
  assign m_axis_tdata_3 = out_d; assign m_axis_tvalid_3 = v;
endmodule
