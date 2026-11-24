// RTL trace testbench for OpenTitan CSRNG (scenario v1 of harness/csrng/SCENARIO.md Section 6).
//
// DUT: the full, unmodified `csrng` top (register block, core, AES cipher core) with the
// parameters of dv/tb.sv (master :70-71, earlgrey :51-52). Hardware application interface 0 is
// driven; interface 1 and the software port are idle.
//
// Every stimulus process is a synchronous state machine in one `always @(posedge clk)` block
// with nonblocking assignments: each reads the values of the cycle that ends at the edge, as the
// clocking blocks of push_pull_if do, and its outputs change after the edge.
//
//   TL-UL writer     start-up writes in the order of csrng_base_vseq::csrng_init
//                    (master :53-62, earlgrey :56-65), valid command and data integrity.
//   host driver      push_host_driver::drive_item (push_pull_driver_lib.sv:120-128): host_delay
//                    cycles, valid until ready; next command after csrng_rsp_ack
//                    (csrng_base_vseq.sv master :116-131).
//   genbits ready    push_device_driver::drive_item (:206-215): device_delay cycles, one-cycle
//                    pulse, independent of genbits_valid.
//   entropy source   pull_device_driver::drive_item (:247-261) behind the reactive monitor: a
//                    request seen in cycle R is acknowledged in cycle R + 1 + device_delay for one
//                    cycle.
//
// Scenario file (+scn=<path>, written by run_rtl.py):
//   n_words n_rdy n_es tail max_lines ctrl(hex) fips_force(hex) lc_on isre(hex) rsd_wr rsd(hex)
//   n_words lines:  <delay> <last> <word hex>
//   n_rdy lines:    <delay>                      (cyclic)
//   n_es lines:     <delay> <fips> <seed hex>    (cyclic)
// Output (+out=<path>): one line per cycle from line 0:
//   rv rr bus ack sts gv gr gf er ea ef arb gb_bus es_bits alert
// Line i holds the values during cycle i (sampled at the rising edge that ends cycle i).
`timescale 1ns/1ps
module trace_tb;
  import csrng_pkg::*;
  import csrng_reg_pkg::*;
  import tlul_pkg::*;

  logic clk = 1'b0, rst_n = 1'b0;
  always #5 clk = ~clk;

  // ---------------------------------------------------------------- scenario
  int unsigned n_words, n_rdy, n_es, tail, max_lines, lc_on, rsd_wr;
  logic [31:0] ctrl_v, ff_v, isre_v, rsd_v;
  int unsigned w_delay[$], r_delay[$], e_delay[$];
  bit          w_last[$], e_fips[$];
  logic [31:0] w_word[$];
  logic [383:0] e_seed[$];
  int fo;
  initial begin
    string p; int fd, r; int unsigned a, b; logic [31:0] w; logic [383:0] s;
    if (!$value$plusargs("scn=%s", p)) begin $display("TB_ERROR no +scn"); $finish; end
    fd = $fopen(p, "r");
    if (fd == 0) begin $display("TB_ERROR cannot open %s", p); $finish; end
    r = $fscanf(fd, "%d %d %d %d %d %h %h %d %h %d %h\n", n_words, n_rdy, n_es, tail, max_lines,
                ctrl_v, ff_v, lc_on, isre_v, rsd_wr, rsd_v);
    if (r != 11) begin $display("TB_ERROR bad header"); $finish; end
    for (int i = 0; i < n_words; i++) begin
      r = $fscanf(fd, "%d %d %h\n", a, b, w);
      w_delay.push_back(a); w_last.push_back(b[0]); w_word.push_back(w);
    end
    for (int i = 0; i < n_rdy; i++) begin r = $fscanf(fd, "%d\n", a); r_delay.push_back(a); end
    for (int i = 0; i < n_es; i++) begin
      r = $fscanf(fd, "%d %d %h\n", a, b, s);
      e_delay.push_back(a); e_fips.push_back(b[0]); e_seed.push_back(s);
    end
    $fclose(fd);
    if (!$value$plusargs("out=%s", p)) begin $display("TB_ERROR no +out"); $finish; end
    fo = $fopen(p, "w");
    repeat (5) @(posedge clk);
    #1 rst_n = 1'b1;
  end

  // ---------------------------------------------------------------- DUT
  tl_h2d_t tl_h2d;
  tl_d2h_t tl_d2h;
  csrng_req_t [1:0] cmd_req;
  csrng_rsp_t [1:0] cmd_rsp;
  entropy_src_pkg::entropy_src_hw_if_req_t es_req;
  entropy_src_pkg::entropy_src_hw_if_rsp_t es_rsp;
  prim_alert_pkg::alert_rx_t [NumAlerts-1:0] alert_rx;
  prim_alert_pkg::alert_tx_t [NumAlerts-1:0] alert_tx;
  logic intr0, intr1, intr2, intr3;
  logic es_ack = 1'b0, es_fips = 1'b0;
  logic [383:0] es_bits = '0;
  logic req_valid = 1'b0, gb_ready = 1'b0;
  logic [31:0] req_bus = '0;

  assign alert_rx = {NumAlerts{prim_alert_pkg::ALERT_RX_DEFAULT}};
  assign cmd_req[0] = '{csrng_req_valid: req_valid, csrng_req_bus: req_bus, genbits_ready: gb_ready};
  assign cmd_req[1] = '0;
  // dv/tb.sv master :82-84: {ack, d_data[383:0], d_data[384]}
  assign es_rsp = {es_ack, es_bits, es_fips};

  csrng #(
    .RndCnstCsKeymgrDivNonProduction(123456789),
    .RndCnstCsKeymgrDivProduction(987654321)
  ) dut (
    .clk_i(clk), .rst_ni(rst_n),
    .tl_i(tl_h2d), .tl_o(tl_d2h),
`ifdef CSRNG_EG
    .otp_en_csrng_sw_app_read_i(prim_mubi_pkg::MuBi8True),
    .cs_aes_halt_i('0), .cs_aes_halt_o(),
`endif
    .lc_hw_debug_en_i(lc_on != 0 ? lc_ctrl_pkg::On : lc_ctrl_pkg::Off),
    .entropy_src_hw_if_o(es_req), .entropy_src_hw_if_i(es_rsp),
    .csrng_cmd_i(cmd_req), .csrng_cmd_o(cmd_rsp),
    .alert_rx_i(alert_rx), .alert_tx_o(alert_tx),
    .intr_cs_cmd_req_done_o(intr0), .intr_cs_entropy_req_o(intr1),
    .intr_cs_hw_inst_exc_o(intr2), .intr_cs_fatal_err_o(intr3)
  );

  // ---------------------------------------------------------------- TL-UL writer
  localparam int NWR = 6;
  logic [31:0] wr_addr [NWR];
  logic [31:0] wr_data [NWR];
  bit          wr_en   [NWR];
  always_comb begin
    wr_addr[0] = 32'(CSRNG_REGWEN_OFFSET);                       wr_data[0] = 32'h1;   wr_en[0] = 1;
    wr_addr[1] = 32'(CSRNG_FIPS_FORCE_OFFSET);                   wr_data[1] = ff_v;    wr_en[1] = 1;
    wr_addr[2] = 32'(CSRNG_CTRL_OFFSET);                         wr_data[2] = ctrl_v;  wr_en[2] = 1;
    wr_addr[3] = 32'(CSRNG_INT_STATE_READ_ENABLE_REGWEN_OFFSET); wr_data[3] = 32'h1;   wr_en[3] = 1;
    wr_addr[4] = 32'(CSRNG_INT_STATE_READ_ENABLE_OFFSET);        wr_data[4] = isre_v;  wr_en[4] = 1;
    // Not part of csrng_init; issued (before CTRL in time: see wr_order) only when rsd_wr = 1.
    wr_addr[5] = 32'(CSRNG_RESEED_INTERVAL_OFFSET);              wr_data[5] = rsd_v;   wr_en[5] = rsd_wr != 0;
  end
  // Order of issue: REGWEN, FIPS_FORCE, [RESEED_INTERVAL], CTRL, ISRE_REGWEN, ISRE.
  localparam int wr_order [NWR] = '{0, 1, 5, 2, 3, 4};

  function automatic tl_h2d_t tl_put(logic [31:0] addr, logic [31:0] data);
    tl_h2d_t t;
    t = '0;
    t.a_valid   = 1'b1;
    t.a_opcode  = PutFullData;
    t.a_size    = 2;
    t.a_address = addr;
    t.a_mask    = '1;
    t.a_data    = data;
    t.a_user    = TL_A_USER_DEFAULT;
    t.a_user.instr_type = prim_mubi_pkg::MuBi4False;
    t.d_ready   = 1'b1;
    t.a_user.cmd_intg  = get_cmd_intg(t);
    t.a_user.data_intg = get_data_intg(data);
    return t;
  endfunction
  function automatic tl_h2d_t tl_idle();
    tl_h2d_t t;
    t = '0;
    t.a_user  = TL_A_USER_DEFAULT;
    t.d_ready = 1'b1;
    return t;
  endfunction

  typedef enum int {TlIdle, TlReq, TlRsp, TlGap, TlDone} tl_st_e;
  tl_st_e tl_st = TlIdle;
  int wr_i = 0;
  int gap = 0;
  bit started = 1'b0;
  int tl_err = 0;
  initial tl_h2d = tl_idle();

  // ---------------------------------------------------------------- stimulus machines
  typedef enum int {HDelay, HWait, HAck, HDone} h_st_e;
  h_st_e h_st = HDelay;
  int h_idx = 0, h_dly = 0;
  bit h_ack_seen = 0;
  int r_idx = 0, r_cnt = 0;
  typedef enum int {EIdle, EDly, EAck} e_st_e;
  e_st_e e_st = EIdle;
  int e_idx = 0, e_cnt = 0;
  int line = 0, tail_cnt = 0;
  bit any_alert;
  always_comb begin
    any_alert = 1'b0;
    for (int i = 0; i < NumAlerts; i++) any_alert |= (alert_tx[i].alert_p !== 1'b0);
  end

  task automatic h_present(int idx);
    req_valid <= 1'b1;
    req_bus   <= w_word[idx];
    h_st      <= HWait;
  endtask
  task automatic h_next(int idx);  // schedule word idx (exists)
    if (w_delay[idx] == 0) h_present(idx);
    else begin req_valid <= 1'b0; h_dly <= w_delay[idx] - 1; h_st <= HDelay; end
  endtask

  always @(posedge clk) if (rst_n) begin
    // ---- TL writer
    case (tl_st)
      TlIdle: begin
        if (wr_i == NWR) begin tl_st <= TlGap; gap <= 12; end
        else if (!wr_en[wr_order[wr_i]]) wr_i <= wr_i + 1;
        else begin tl_h2d <= tl_put(wr_addr[wr_order[wr_i]], wr_data[wr_order[wr_i]]); tl_st <= TlReq; end
      end
      TlReq: if (tl_d2h.a_ready) begin
        tl_h2d <= tl_idle();
        if (tl_d2h.d_valid) begin tl_err <= tl_err + tl_d2h.d_error; wr_i <= wr_i + 1; tl_st <= TlIdle; end
        else tl_st <= TlRsp;
      end
      TlRsp: if (tl_d2h.d_valid) begin
        tl_err <= tl_err + tl_d2h.d_error; wr_i <= wr_i + 1; tl_st <= TlIdle;
      end
      TlGap: begin
        if (gap == 0) begin
          tl_st <= TlDone; started <= 1'b1;
          if (n_rdy != 0) begin r_cnt <= r_delay[0]; r_idx <= 1 % n_rdy; end
          else gb_ready <= 1'b1;
        end
        gap <= gap - 1;
      end
      default: ;
    endcase

    if (started) begin
      // ---- trace line (values of the cycle that ends at this edge)
      $fwrite(fo, "%b %b %08h %b %0d %b %b %b %b %b %b %0d %032h %096h %b\n",
              req_valid, cmd_rsp[0].csrng_req_ready, req_bus, cmd_rsp[0].csrng_rsp_ack,
              cmd_rsp[0].csrng_rsp_sts, cmd_rsp[0].genbits_valid, gb_ready,
              cmd_rsp[0].genbits_fips, es_req.es_req, es_ack, es_fips,
              dut.u_csrng_core.cmd_arb_idx_q, cmd_rsp[0].genbits_bus, es_bits, any_alert);
      line <= line + 1;

      // ---- host driver
      if (h_st != HDone && h_idx > 0 && cmd_rsp[0].csrng_rsp_ack) h_ack_seen <= 1'b1;
      case (h_st)
        HDelay: begin
          if (n_words == 0) h_st <= HDone;
          else if (line == 0) h_next(0);
          else if (h_dly == 0) h_present(h_idx);
          else h_dly <= h_dly - 1;
        end
        HWait: if (cmd_rsp[0].csrng_req_ready) begin
          h_idx <= h_idx + 1;
          if (w_last[h_idx]) begin req_valid <= 1'b0; req_bus <= '0; h_st <= HAck; h_ack_seen <= 1'b0; end
          else begin
            if (w_delay[h_idx + 1] != 0) req_bus <= '0;
            h_next(h_idx + 1);
          end
        end
        HAck: if (cmd_rsp[0].csrng_rsp_ack || h_ack_seen) begin
          h_ack_seen <= 1'b0;
          if (h_idx == n_words) h_st <= HDone;
          else h_next(h_idx);
        end
        default: ;
      endcase

      // ---- genbits_ready pulse train
      if (n_rdy == 0) gb_ready <= 1'b1;
      else if (r_cnt == 0) begin
        gb_ready <= 1'b1;
        r_cnt    <= r_delay[r_idx];
        r_idx    <= (r_idx + 1) % n_rdy;
      end else begin
        gb_ready <= 1'b0;
        r_cnt    <= r_cnt - 1;
      end

      // ---- entropy source responder
      case (e_st)
        EIdle: if (es_req.es_req && n_es != 0) begin
          if (e_delay[e_idx] == 0) begin
            es_ack <= 1'b1; es_bits <= e_seed[e_idx]; es_fips <= e_fips[e_idx]; e_st <= EAck;
          end else begin e_cnt <= e_delay[e_idx] - 1; e_st <= EDly; end
        end
        EDly: if (e_cnt == 0) begin
          es_ack <= 1'b1; es_bits <= e_seed[e_idx]; es_fips <= e_fips[e_idx]; e_st <= EAck;
        end else e_cnt <= e_cnt - 1;
        EAck: begin
          es_ack <= 1'b0; es_bits <= '0; es_fips <= 1'b0; e_st <= EIdle;
          e_idx <= (e_idx + 1) % n_es;
        end
        default: ;
      endcase

      // ---- end of run
      if (h_st == HDone) tail_cnt <= tail_cnt + 1;
      if ((h_st == HDone && tail_cnt >= tail) || line + 1 >= max_lines) begin
        $fclose(fo);
        $display("TB_DONE lines=%0d words_sent=%0d of %0d completed=%0d tl_err=%0d",
                 line + 1, h_idx, n_words, h_st == HDone, tl_err);
        $finish;
      end
    end
  end

  initial begin
    #50_000_000 $display("TB_ERROR timeout"); $finish;
  end
endmodule
