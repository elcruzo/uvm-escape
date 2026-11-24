// Device-side model for SD[1] (data-in line of the IP in Standard mode), single clock, synthesizable.
//
// What the real bench does (SCENARIO.md Section 3.1 item 8): the device agent drives sio[1] on the
// DRIVING edge of SCK with a nonblocking assignment (spi_agent/spi_device_driver.sv master :81-90,
// 146-151; `cfg.wait_sck_edge(DrivingEdge, ...)`), i.e. in the time step of that edge, and releases
// it at the rising edge of CSB (:155-158); a released line reads 1 through the pull-up
// (dv/tb.sv master :106-110). It starts to drive only after spi_cmd_width = 4 command bytes
// (seq_lib/spi_device_cmd_rsp_seq.sv:71-77), so in a single 4-byte Command segment it never drives.
//
//   mode = 0  regression behaviour in the slice: SD[1] is never driven, dev_sd1 = 1.
//   mode = 1  free data under the device assumption of INTERFACE.md Section 5: one bit of `bits`
//             per driving edge while CSB is low, most significant bit first, in the line of the
//             edge; for CPHA = 0 the first bit is presented on the line on which CSB falls (the
//             driving edge of that bit precedes the first sampling edge and does not exist as an
//             SCK edge). Released (1) while CSB is high. The driver timing is that of the real
//             device driver; what it sends is not (the real agent sends nothing here).
// DrivingEdge of the agent (spi_agent_cfg.sv:126): posedge for {cpol,cpha} in {01, 10}, negedge
// otherwise.
`default_nettype none
module spi_dev_model (
  input  wire        clk,
  input  wire        rst_n,
  input  wire        mode,
  input  wire        cpol,
  input  wire        cpha,
  input  wire [63:0] bits,     // bit 63 is sent first; the count continues over CSB assertions
  input  wire        sck,
  input  wire        csb,
  output wire        dev_sd1
);
  reg       sck_q, csb_q, cur_q;
  reg [6:0] idx_q;
  wire drive_pos = cpol ^ cpha;
  wire drv_edge  = !csb && !csb_q && (drive_pos ? (sck && !sck_q) : (!sck && sck_q));
  wire first     = !csb && csb_q && !cpha;
  wire adv       = (drv_edge || first) && !idx_q[6];
  wire nxt       = bits[6'd63 - idx_q[5:0]];
  wire cur       = adv ? nxt : ((drv_edge || first) ? 1'b1 : cur_q);
  assign dev_sd1 = (mode && !csb) ? cur : 1'b1;
  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      sck_q <= 1'b0; csb_q <= 1'b1; cur_q <= 1'b1; idx_q <= 7'd0;
    end else begin
      sck_q <= sck; csb_q <= csb;
      cur_q <= csb ? 1'b1 : cur;
      if (adv) idx_q <= idx_q + 7'd1;
    end
  end
endmodule
`default_nettype wire
