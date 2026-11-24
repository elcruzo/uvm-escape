// Simulates spi_host_rtl_wrap (the real spi_host top) and writes the body of a canonical trace
// (harness/spi_host/INTERFACE.md Section 7), one line per core-clock cycle from line 0:
//   <sck> <csb> <sd_o> <sd_en> <sd_i> <st_txstall> <st_rxstall> <st_active> [<event>]
// Sampling convention (INTERFACE.md Section 4): line i holds the values during cycle i; they are
// read 8 ns into a 10 ns cycle, after the registers updated at the rising edge that starts it.
//
// The testbench plays the part of the sequence after the preamble (spi_host_tx_rx_vseq.sv
// master :84-110, eg :66-80; read thread master :46-70, eg :36-60):
//   command k (k = 1, 2): TXDATA write requested in cycle tx<k>_at, COMMAND write requested
//   cmd<k>_gap cycles later (TXDATA precedes COMMAND). The events appear one line later.
//   RXDATA: a read is requested when STATUS.RXQD != 0, the bus is idle, no COMMAND write is due,
//   at least rx_lag lines have passed since the most recent rising edge of csb and since the
//   line on which STATUS.RXQD became non-zero, and rx_gap lines since the previous read response.
//   End of test: E on the line eot_gap lines after the last line with csb = 0, st_active = 1, an
//   event or STATUS.RXQD != 0 (and after all commands have been issued).
// All line numbers are relative to line 0 (first cycle with line_valid = 1).
module trace_tb;
  logic clk = 0, rst_n = 0;
  int unsigned p_cpol = 0, p_cpha = 0, p_fullcyc = 0, p_csnlead = 0, p_csntrail = 0, p_csnidle = 0,
               p_clkdiv = 0;
  int unsigned p_txwm = 0, p_rxwm = 0, p_erren = 0, p_evten = 0, p_intren = 0;
  int n_cmd = 1;
  int tx_at[2], cmd_gap[2], c_len[2], c_dir[2], c_speed[2], c_csaat[2], c_be[2];
  logic [31:0] tx_data[2];
  // plusarg targets (scalars)
  int a_tx1 = 2, a_tx2 = 40, a_g1 = 3, a_g2 = 3, a_len1 = 3, a_len2 = 3, a_dir1 = 2, a_dir2 = 2,
               a_sp1 = 0, a_sp2 = 0, a_cs1 = 0, a_cs2 = 0, a_be1 = 15, a_be2 = 15;
  logic [31:0] a_d1 = 32'h0, a_d2 = 32'h0;
  int rx_lag = 12, rx_gap = 4, eot_gap = 20, max_lines = 4000, dev_mode = 0, do_rx = 1;
  logic [63:0] dev_bits = 64'hffff_ffff_ffff_ffff;
  string out = "trace_body.txt";
  string dump = "";   // +dump=<file>: every cycle from reset release, stimulus and all wrapper outputs
  int fdd = 0;

  logic        req_tx = 0, req_cmd = 0, req_rx = 0;
  logic [31:0] req_tx_data = 0;
  logic [3:0]  req_tx_be = 0;
  logic [19:0] req_cmd_len = 0;
  logic [1:0]  req_cmd_dir = 0, req_cmd_speed = 0;
  logic        req_cmd_csaat = 0;
  wire         dev_sd1;
  wire         line_valid, bus_idle, req_dropped, a_stalled, d_error;
  wire         tx_wr, cmd_wr, rx_rd, cmd_csaat;
  wire [31:0]  tx_wdata, rx_rdata;
  wire [3:0]   tx_be;
  wire [19:0]  cmd_len;
  wire [1:0]   cmd_dir, cmd_speed;
  wire         st_txstall, st_rxstall, st_active, st_ready, sck, csb, sck_en, csb_en;
  wire [3:0]   sd_o, sd_en, sd_i;
  wire [7:0]   st_rxqd;
  wire         intr_error, intr_spi_event;

  spi_host_rtl_wrap dut (
    .clk, .rst_n,
    .cpol(p_cpol[0]), .cpha(p_cpha[0]), .fullcyc(p_fullcyc[0]), .csnlead(p_csnlead[3:0]),
    .csntrail(p_csntrail[3:0]), .csnidle(p_csnidle[3:0]), .clkdiv(p_clkdiv[15:0]),
    .tx_watermark(p_txwm[7:0]), .rx_watermark(p_rxwm[7:0]), .error_enable(p_erren[4:0]),
    .event_enable(p_evten[5:0]), .intr_enable(p_intren[1:0]),
    .req_tx, .req_tx_data, .req_tx_be, .req_cmd, .req_cmd_len, .req_cmd_dir, .req_cmd_speed,
    .req_cmd_csaat, .req_rx, .dev_sd1,
    .line_valid, .bus_idle, .req_dropped, .a_stalled, .d_error,
    .tx_wr, .tx_wdata, .tx_be, .cmd_wr, .cmd_len, .cmd_dir, .cmd_speed, .cmd_csaat, .rx_rd,
    .rx_rdata, .st_txstall, .st_rxstall, .st_active, .sck, .csb, .sd_o, .sd_en, .sd_i,
    .st_ready, .st_rxqd, .sck_en, .csb_en, .intr_error, .intr_spi_event
  );

  spi_dev_model dev (
    .clk, .rst_n, .mode(dev_mode[0]), .cpol(p_cpol[0]), .cpha(p_cpha[0]), .bits(dev_bits),
    .sck, .csb, .dev_sd1
  );

  always #5 clk = ~clk;

  // One row per cycle: the nine request inputs, then every output of the wrapper (check_sv2v.py).
  task automatic dump_row();
    if (fdd != 0)
      $fdisplay(fdd, "%0d %08x %1x %0d %05x %0d %0d %0d %0d  %0d %0d %0d %0d %0d %0d %08x %1x %0d %05x %0d %0d %0d %0d %08x %0d %0d %0d %0d %0d %1x %1x %1x %0d %02x %0d %0d %0d %0d %0d",
                req_tx, req_tx_data, req_tx_be, req_cmd, req_cmd_len, req_cmd_dir, req_cmd_speed, req_cmd_csaat,
                req_rx,
                line_valid, bus_idle, req_dropped, a_stalled, d_error, tx_wr, tx_wdata, tx_be, cmd_wr, cmd_len,
                cmd_dir, cmd_speed, cmd_csaat, rx_rd, rx_rdata, st_txstall, st_rxstall, st_active, sck, csb,
                sd_o, sd_en, sd_i, st_ready, st_rxqd, sck_en, csb_en, intr_error, intr_spi_event, dev_sd1);
  endtask

  int fd;
  int line = 0;
  int last_act = 0, csb_rise = -1, last_rd = -1000, avail = -1;
  bit first_rise_seen = 0;
  int issued = 0;          // number of register writes issued (2 per command)
  int tx_line[2];
  int k;
  bit csb_prev = 1, done = 0, rd_out = 0;
  string ev;

  initial begin
    void'($value$plusargs("cpol=%d", p_cpol));         void'($value$plusargs("cpha=%d", p_cpha));
    void'($value$plusargs("fullcyc=%d", p_fullcyc));   void'($value$plusargs("csnlead=%d", p_csnlead));
    void'($value$plusargs("csntrail=%d", p_csntrail)); void'($value$plusargs("csnidle=%d", p_csnidle));
    void'($value$plusargs("clkdiv=%d", p_clkdiv));
    void'($value$plusargs("txwm=%d", p_txwm));         void'($value$plusargs("rxwm=%d", p_rxwm));
    void'($value$plusargs("erren=%d", p_erren));       void'($value$plusargs("evten=%d", p_evten));
    void'($value$plusargs("intren=%d", p_intren));
    void'($value$plusargs("n_cmd=%d", n_cmd));
    void'($value$plusargs("tx1_at=%d", a_tx1));     void'($value$plusargs("tx2_at=%d", a_tx2));
    void'($value$plusargs("cmd1_gap=%d", a_g1)); void'($value$plusargs("cmd2_gap=%d", a_g2));
    void'($value$plusargs("len1=%d", a_len1));       void'($value$plusargs("len2=%d", a_len2));
    void'($value$plusargs("dir1=%d", a_dir1));       void'($value$plusargs("dir2=%d", a_dir2));
    void'($value$plusargs("speed1=%d", a_sp1));   void'($value$plusargs("speed2=%d", a_sp2));
    void'($value$plusargs("csaat1=%d", a_cs1));   void'($value$plusargs("csaat2=%d", a_cs2));
    void'($value$plusargs("be1=%d", a_be1));         void'($value$plusargs("be2=%d", a_be2));
    void'($value$plusargs("data1=%h", a_d1));    void'($value$plusargs("data2=%h", a_d2));
    void'($value$plusargs("rx_lag=%d", rx_lag));       void'($value$plusargs("rx_gap=%d", rx_gap));
    void'($value$plusargs("do_rx=%d", do_rx));
    void'($value$plusargs("eot_gap=%d", eot_gap));     void'($value$plusargs("max_lines=%d", max_lines));
    void'($value$plusargs("dev_mode=%d", dev_mode));   void'($value$plusargs("dev_bits=%h", dev_bits));
    void'($value$plusargs("out=%s", out));
    void'($value$plusargs("dump=%s", dump));
    if (dump != "") fdd = $fopen(dump, "w");
    tx_at = '{a_tx1, a_tx2}; cmd_gap = '{a_g1, a_g2}; c_len = '{a_len1, a_len2}; c_dir = '{a_dir1, a_dir2};
    c_speed = '{a_sp1, a_sp2}; c_csaat = '{a_cs1, a_cs2}; c_be = '{a_be1, a_be2}; tx_data = '{a_d1, a_d2};
    fd = $fopen(out, "w");
    repeat (2) @(posedge clk);
    #1 rst_n = 1;
    while (!line_valid) begin #7; dump_row(); @(posedge clk); #1; end
    // now 1 ns into line 0
    tx_line[0] = tx_at[0];
    tx_line[1] = tx_at[1];
    while (!done && line < max_lines) begin
      // requests of this cycle
      req_tx = 0; req_cmd = 0; req_rx = 0;
      if (issued < 2 * n_cmd) begin
        k = issued / 2;
        if (issued % 2 == 0) begin
          if (line >= tx_line[k] && bus_idle) begin
            req_tx = 1; req_tx_data = tx_data[k]; req_tx_be = c_be[k][3:0];
            tx_line[k] = line; issued++;
          end
        end else if (line >= tx_line[k] + cmd_gap[k] && bus_idle) begin
          req_cmd = 1; req_cmd_len = c_len[k][19:0]; req_cmd_dir = c_dir[k][1:0];
          req_cmd_speed = c_speed[k][1:0]; req_cmd_csaat = c_csaat[k][0]; issued++;
        end
      end
      if (!req_tx && !req_cmd && do_rx != 0 && bus_idle && !rd_out && st_rxqd != 0 && csb_rise >= 0 &&
          avail >= 0 && line >= csb_rise + rx_lag && line >= avail + rx_lag && line >= last_rd + rx_gap &&
          !(issued < 2 * n_cmd && issued % 2 == 1)) begin
        req_rx = 1; rd_out = 1;
      end
      #7;  // 8 ns into the cycle
      dump_row();
      ev = "";
      if (tx_wr)  ev = $sformatf(" T:%08x:%1x", tx_wdata, tx_be);
      if (cmd_wr) ev = $sformatf(" C:%0d:%0d:%0d:%0d", cmd_len, cmd_dir, cmd_speed, cmd_csaat);
      if (rx_rd)  begin ev = $sformatf(" R:%08x", rx_rdata); rd_out = 0; last_rd = line; end
      // a word waiting in the RX FIFO is pending activity: the sequence ends only when
      // STATUS.RXQD = 0 (spi_host_smoke_vseq.sv master :35, eg :40)
      if (!csb || st_active || ev != "" || req_tx || req_cmd || req_rx || rd_out ||
          (do_rx != 0 && st_rxqd != 0)) last_act = line;
      if (csb && !csb_prev) csb_rise = line;        // most recent rising edge of csb
      if (st_rxqd != 0 && avail < 0) avail = line;  // first line on which STATUS.RXQD != 0
      if (st_rxqd == 0) avail = -1;
      csb_prev = csb;
      if (issued == 2 * n_cmd && line >= last_act + eot_gap) begin
        ev = " E"; done = 1;
      end
      $fdisplay(fd, "%0d %0d %1x %1x %1x %0d %0d %0d%s", sck, csb, sd_o, sd_en, sd_i, st_txstall,
                st_rxstall, st_active, ev);
      if (!sck_en || !csb_en) $fdisplay(fd, "# TB_ERROR output enable low on line %0d", line);
      line++;
      @(posedge clk); #1;
    end
    if (req_dropped || a_stalled || d_error)
      $fdisplay(fd, "# TB_ERROR req_dropped=%0d a_stalled=%0d d_error=%0d", req_dropped, a_stalled,
                d_error);
    if (!done) $fdisplay(fd, "# TB_ERROR no end of test within %0d lines", max_lines);
    $fclose(fd);
    if (fdd != 0) $fclose(fdd);
    $finish;
  end
endmodule
