// SPI Host RTL trace wrapper (scenario v1 of harness/spi_host/INTERFACE.md).
//
// 1. Design under simulation
//    The real, unmodified `spi_host` top of the selected version (artifacts/opentitan_spi_host/
//    <version>/rtl/spi_host.sv) with its real register block `spi_host_reg_top`, the TL-UL socket,
//    both window adapters, command queue, data FIFOs, core and FSM. NumCS = 1 (default),
//    ByteOrder = 1 (spi_host_reg_pkg). Register and window accesses are real TL-UL accesses; the
//    command integrity bits come from the upstream `tlul_cmd_intg_gen`. No write is emulated.
//
// 2. Preamble (before trace line 0), in the order of the real sequences
//      CONFIGOPTS    program_configopt_regs   master spi_host_base_vseq.sv:355,381-390; eg :223
//      CONTROL       program_control_reg      master :356,370-377; eg :224   (SPIEN=1, OUTPUT_EN=1)
//      CSID          program_csid_reg         master :357,365-368; eg :225   (= 0)
//      ERROR_ENABLE  csr_wr                   master :358; eg :226
//      EVENT_ENABLE  csr_wr                   master :359; eg :227
//      INTR_ENABLE   csr_wr                   master :360; eg :228
//    One A-channel handshake every 3 cycles (handshake, response, one idle cycle). After the
//    response of the last write the wrapper waits PostIdle cycles and raises `line_valid`; the
//    first cycle with line_valid = 1 is trace line 0. Not performed: the STATUS polls and the
//    STATUS read of step 6 of SCENARIO.md Section 3.1 (reads without effect on the design).
//
// 3. Requests after line 0
//    `req_tx`, `req_cmd`, `req_rx` are sampled in a cycle in which `bus_idle` = 1; the A-channel
//    handshake of the access occurs in that cycle (a_ready is 1 whenever no access is outstanding;
//    `a_stalled` is a sticky flag that this ever failed). TXDATA is written with
//    PutFullData for mask 1111 and PutPartialData otherwise; COMMAND with PutFullData; RXDATA is
//    read with Get. The response is taken in the first cycle with d_valid (d_ready = 1).
//    A request while `bus_idle` = 0 is not issued and sets the sticky flag `req_dropped`.
//
// 4. Event columns (INTERFACE.md Section 2; INTERFACE_CHECKER.md Section 7 item 3)
//    tx_wr / cmd_wr are 1 in the cycle after the A-channel handshake of the write; rx_rd is 1 in
//    the cycle after the D-channel handshake of the read and rx_rdata is the d_data of that
//    handshake. "The access has completed at the clock edge that starts line i."
//
// 5. Pins (INTERFACE_CHECKER.md Section 1.2)
//    sck = cio_sck_o, csb = cio_csb_o[0], sd_o = cio_sd_o, sd_en = cio_sd_en_o,
//    sd_i[k] = sd_en[k] ? sd_o[k] : (k == 1 ? dev_sd1 : 1)      (W1, W2, W3)
//    sck_en / csb_en export cio_sck_en_o / cio_csb_en_o[0] (W4 is checked by the testbench).
//
// 6. Design-internal signals
//    STATUS.TXSTALL, RXSTALL, ACTIVE, READY, RXQD are flops inside spi_host_reg_top with no path
//    to a port of spi_host. Two builds exist:
//      default                the unmodified spi_host; the five values are read through
//                             hierarchical references (u_dut.u_reg.status_*_qs);
//      SPI_HOST_WRAP_EXPORT   `spi_host_exp`: a copy of spi_host.sv to which run_rtl.py adds five
//                             output ports and five assign statements (patch recorded in
//                             README.md Section 5; no other line changes). This is the build the
//                             sv2v translation and the formal flow use, because Yosys does not
//                             resolve hierarchical references. check_sv2v.py compares it, column
//                             by column, with the default build.
//
// Macro SPI_HOST_EG selects the earlgrey_1.0.0 port list (no RACL ports, no lsio_trigger_o) and
// the earlgrey COMMAND layout (DIRECTION 13:12, SPEED 11:10, CSAAT 9, LEN 8:0; master: LEN 24:5,
// DIRECTION 4:3, SPEED 2:1, CSAAT 0).
`default_nettype none

module spi_host_rtl_wrap #(
  parameter int unsigned PostIdle = 4
) (
  input  wire         clk,
  input  wire         rst_n,
  // static configuration
  input  wire         cpol,
  input  wire         cpha,
  input  wire         fullcyc,
  input  wire [3:0]   csnlead,
  input  wire [3:0]   csntrail,
  input  wire [3:0]   csnidle,
  input  wire [15:0]  clkdiv,
  // values of the preamble registers that the scenario leaves arbitrary
  input  wire [7:0]   tx_watermark,
  input  wire [7:0]   rx_watermark,
  input  wire [4:0]   error_enable,
  input  wire [5:0]   event_enable,
  input  wire [1:0]   intr_enable,
  // requests of the environment (Section 3)
  input  wire         req_tx,
  input  wire [31:0]  req_tx_data,
  input  wire [3:0]   req_tx_be,
  input  wire         req_cmd,
  input  wire [19:0]  req_cmd_len,
  input  wire [1:0]   req_cmd_dir,
  input  wire [1:0]   req_cmd_speed,
  input  wire         req_cmd_csaat,
  input  wire         req_rx,
  // device side: level on SD[1] when the IP does not drive it
  input  wire         dev_sd1,
  // harness status
  output logic        line_valid,   // 1 from trace line 0 on
  output logic        bus_idle,     // a request is accepted in this cycle
  output logic        req_dropped,  // sticky: a request arrived while bus_idle = 0
  output logic        a_stalled,    // sticky: a_valid without a_ready
  output logic        d_error,      // sticky: a response carried d_error
  // INTERFACE.md columns
  output logic        tx_wr,
  output logic [31:0] tx_wdata,
  output logic [3:0]  tx_be,
  output logic        cmd_wr,
  output logic [19:0] cmd_len,
  output logic [1:0]  cmd_dir,
  output logic [1:0]  cmd_speed,
  output logic        cmd_csaat,
  output logic        rx_rd,
  output logic [31:0] rx_rdata,
  output wire         st_txstall,
  output wire         st_rxstall,
  output wire         st_active,
  output wire         sck,
  output wire         csb,
  output wire [3:0]   sd_o,
  output wire [3:0]   sd_en,
  output wire [3:0]   sd_i,
  // further design outputs
  output wire         st_ready,
  output wire [7:0]   st_rxqd,
  output wire         sck_en,
  output wire         csb_en,
  output wire         intr_error,
  output wire         intr_spi_event
);
  import tlul_pkg::*;

  // register offsets (spi_host_reg_pkg, equal in both versions)
  localparam logic [31:0] A_INTR_ENABLE  = 32'h04;
  localparam logic [31:0] A_CONTROL      = 32'h10;
  localparam logic [31:0] A_CONFIGOPTS   = 32'h18;
  localparam logic [31:0] A_CSID         = 32'h1c;
  localparam logic [31:0] A_COMMAND      = 32'h20;
  localparam logic [31:0] A_RXDATA       = 32'h24;
  localparam logic [31:0] A_TXDATA       = 32'h28;
  localparam logic [31:0] A_ERROR_ENABLE = 32'h2c;
  localparam logic [31:0] A_EVENT_ENABLE = 32'h34;

  wire [31:0] v_configopts = {cpol, cpha, fullcyc, 1'b0, csnlead, csntrail, csnidle, clkdiv};
  wire [31:0] v_control    = {1'b1, 1'b0, 1'b1, 13'h0, tx_watermark, rx_watermark};
`ifdef SPI_HOST_EG
  wire [31:0] v_command    = {18'h0, req_cmd_dir, req_cmd_speed, req_cmd_csaat, req_cmd_len[8:0]};
`else
  wire [31:0] v_command    = {7'h0, req_cmd_len, req_cmd_dir, req_cmd_speed, req_cmd_csaat};
`endif

  // ------------------------------------------------------------------------------------------
  // Preamble sequencer
  localparam int unsigned NPre = 6;
  logic [2:0] pre_idx;      // next preamble write
  logic [3:0] pre_cnt;      // idle cycles before the next step
  logic       outstanding;  // an access awaits its response
  logic       pre_done;

  logic [31:0] pre_addr, pre_data;
  always_comb begin
    unique case (pre_idx)
      3'd0:    begin pre_addr = A_CONFIGOPTS;   pre_data = v_configopts;           end
      3'd1:    begin pre_addr = A_CONTROL;      pre_data = v_control;              end
      3'd2:    begin pre_addr = A_CSID;         pre_data = 32'h0;                  end
      3'd3:    begin pre_addr = A_ERROR_ENABLE; pre_data = {27'h0, error_enable};  end
      3'd4:    begin pre_addr = A_EVENT_ENABLE; pre_data = {26'h0, event_enable};  end
      default: begin pre_addr = A_INTR_ENABLE;  pre_data = {30'h0, intr_enable};   end
    endcase
  end

  wire pre_a = !pre_done && !outstanding && (pre_cnt == 4'd0) && (pre_idx < NPre[2:0]);
  assign bus_idle = line_valid && !outstanding;

  // ------------------------------------------------------------------------------------------
  // TL-UL host
  wire do_tx  = bus_idle && req_tx;
  wire do_cmd = bus_idle && !req_tx && req_cmd;
  wire do_rx  = bus_idle && !req_tx && !req_cmd && req_rx;

  tl_h2d_t h2d_raw, h2d;
  tl_d2h_t d2h;
  always_comb begin
    h2d_raw           = '0;
    h2d_raw.a_valid   = pre_a | do_tx | do_cmd | do_rx;
    h2d_raw.a_opcode  = do_rx ? Get : ((do_tx && req_tx_be != 4'hf) ? PutPartialData : PutFullData);
    h2d_raw.a_param   = 3'h0;
    h2d_raw.a_size    = 2'h2;
    h2d_raw.a_source  = '0;
    h2d_raw.a_address = pre_a ? pre_addr : do_tx ? A_TXDATA : do_cmd ? A_COMMAND : A_RXDATA;
    h2d_raw.a_mask    = do_tx ? req_tx_be : 4'hf;
    h2d_raw.a_data    = pre_a ? pre_data : do_tx ? req_tx_data : do_cmd ? v_command : 32'h0;
    h2d_raw.a_user    = TL_A_USER_DEFAULT;
    h2d_raw.d_ready   = 1'b1;
  end

  tlul_cmd_intg_gen u_intg_gen (.tl_i(h2d_raw), .tl_o(h2d));

  wire a_hs = h2d.a_valid && d2h.a_ready;
  wire d_hs = d2h.d_valid && h2d.d_ready;

  logic rd_pending;
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      pre_idx     <= 3'd0;
      pre_cnt     <= 4'd2;
      outstanding <= 1'b0;
      pre_done    <= 1'b0;
      line_valid  <= 1'b0;
      req_dropped <= 1'b0;
      a_stalled   <= 1'b0;
      d_error     <= 1'b0;
      rd_pending  <= 1'b0;
      tx_wr       <= 1'b0;
      tx_wdata    <= 32'h0;
      tx_be       <= 4'h0;
      cmd_wr      <= 1'b0;
      cmd_len     <= 20'h0;
      cmd_dir     <= 2'h0;
      cmd_speed   <= 2'h0;
      cmd_csaat   <= 1'b0;
      rx_rd       <= 1'b0;
      rx_rdata    <= 32'h0;
    end else begin
      if (a_hs) outstanding <= 1'b1;
      else if (d_hs) outstanding <= 1'b0;
      if (h2d.a_valid && !d2h.a_ready) a_stalled <= 1'b1;
      if (d_hs && d2h.d_error) d_error <= 1'b1;
      if (line_valid && !bus_idle && (req_tx || req_cmd || req_rx)) req_dropped <= 1'b1;
      if ((req_tx && req_cmd) || (req_tx && req_rx) || (req_cmd && req_rx)) req_dropped <= 1'b1;

      // preamble
      if (!pre_done) begin
        if (pre_a && a_hs) begin
          pre_idx <= pre_idx + 3'd1;
        end else if (d_hs) begin
          pre_cnt <= (pre_idx == NPre[2:0]) ? PostIdle[3:0] : 4'd1;
          if (pre_idx == NPre[2:0]) pre_done <= 1'b1;
        end else if (pre_cnt != 4'd0 && !outstanding) begin
          pre_cnt <= pre_cnt - 4'd1;
        end
      end else if (!line_valid) begin
        // d_hs of the last write was in cycle r; pre_cnt = PostIdle in r+1 .. ; line 0 follows
        if (pre_cnt <= 4'd1) line_valid <= 1'b1;
        else pre_cnt <= pre_cnt - 4'd1;
      end

      // event columns
      tx_wr <= do_tx && a_hs;
      if (do_tx && a_hs) begin
        tx_wdata <= req_tx_data;
        tx_be    <= req_tx_be;
      end
      cmd_wr <= do_cmd && a_hs;
      if (do_cmd && a_hs) begin
        cmd_len   <= req_cmd_len;
        cmd_dir   <= req_cmd_dir;
        cmd_speed <= req_cmd_speed;
        cmd_csaat <= req_cmd_csaat;
      end
      if (do_rx && a_hs) rd_pending <= 1'b1;
      else if (d_hs) rd_pending <= 1'b0;
      rx_rd <= rd_pending && d_hs;
      if (rd_pending && d_hs) rx_rdata <= d2h.d_data;
    end
  end

  // ------------------------------------------------------------------------------------------
  // DUT
  wire       cio_sck_o, cio_sck_en_o;
  wire [0:0] cio_csb_o, cio_csb_en_o;
  wire [3:0] cio_sd_o, cio_sd_en_o;
  wire [3:0] cio_sd_i;
  prim_alert_pkg::alert_tx_t [0:0] alert_tx;
  spi_device_pkg::passthrough_rsp_t passthrough_rsp;

`ifdef SPI_HOST_WRAP_EXPORT
  spi_host_exp
`else
  spi_host
`endif
  u_dut (
    .clk_i            (clk),
    .rst_ni           (rst_n),
    .tl_i             (h2d),
    .tl_o             (d2h),
    .alert_rx_i       ({prim_alert_pkg::ALERT_RX_DEFAULT}),
    .alert_tx_o       (alert_tx),
`ifndef SPI_HOST_EG
    .racl_policies_i  (top_racl_pkg::RACL_POLICY_VEC_DEFAULT),
    .racl_error_o     (),
    .lsio_trigger_o   (),
`endif
    .cio_sck_o        (cio_sck_o),
    .cio_sck_en_o     (cio_sck_en_o),
    .cio_csb_o        (cio_csb_o),
    .cio_csb_en_o     (cio_csb_en_o),
    .cio_sd_o         (cio_sd_o),
    .cio_sd_en_o      (cio_sd_en_o),
    .cio_sd_i         (cio_sd_i),
    .passthrough_i    (spi_device_pkg::PASSTHROUGH_REQ_DEFAULT),
    .passthrough_o    (passthrough_rsp),
`ifdef SPI_HOST_WRAP_EXPORT
    .wrap_st_txstall_o (st_txstall),
    .wrap_st_rxstall_o (st_rxstall),
    .wrap_st_active_o  (st_active),
    .wrap_st_ready_o   (st_ready),
    .wrap_st_rxqd_o    (st_rxqd),
`endif
    .intr_error_o     (intr_error),
    .intr_spi_event_o (intr_spi_event)
  );

`ifndef SPI_HOST_WRAP_EXPORT
  assign st_txstall = u_dut.u_reg.status_txstall_qs;
  assign st_rxstall = u_dut.u_reg.status_rxstall_qs;
  assign st_active  = u_dut.u_reg.status_active_qs;
  assign st_ready   = u_dut.u_reg.status_ready_qs;
  assign st_rxqd    = u_dut.u_reg.status_rxqd_qs;
`endif

  // pins
  assign sck    = cio_sck_o;
  assign csb    = cio_csb_o[0];
  assign sd_o   = cio_sd_o;
  assign sd_en  = cio_sd_en_o;
  assign sck_en = cio_sck_en_o;
  assign csb_en = cio_csb_en_o[0];
  assign sd_i[0] = cio_sd_en_o[0] ? cio_sd_o[0] : 1'b1;
  assign sd_i[1] = cio_sd_en_o[1] ? cio_sd_o[1] : dev_sd1;
  assign sd_i[2] = cio_sd_en_o[2] ? cio_sd_o[2] : 1'b1;
  assign sd_i[3] = cio_sd_en_o[3] ? cio_sd_o[3] : 1'b1;
  assign cio_sd_i = sd_i;

  wire unused = ^{alert_tx, passthrough_rsp, d2h};
endmodule

`default_nettype wire
