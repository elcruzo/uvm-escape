// Batch testbench for pwm_rtl_wrap (sv2v translation), Icarus Verilog.
// Input (+in=FILE): one run per line,
//   clk_div dc_resn invert phase_delay blink_en htbt_en dc_a dc_b blink_x blink_y en_wr_at cntr_en_at n_cycles
// Output (stdout): a line "#RUN <index>" per run, then one line per core-clock cycle after reset
// release, "<cntr_en> <start_cntr> <pwm> <en>", sampled 8 ns into a 10 ns cycle: the sampling
// convention of harness/INTERFACE.md and the stimulus of rtl_harness/trace_tb.sv. The design is
// reset before every run. A run that exceeds +max_ns of simulated time is cut by the caller.
`timescale 1ns/1ps
module tb;
  reg clk = 0, rst_n = 0, cntr_en = 0;
  reg [15:0] clk_div, phase_delay, dc_a, dc_b, blink_x, blink_y, en_wr_at; reg [3:0] dc_resn;
  reg invert, blink_en, htbt_en; integer n_cycles, cntr_at, i, fd, r, k; reg [2047:0] inpath; reg [2047:0] xpath;
  wire start_cntr, pwm, en_q, cfg_done;
  pwm_rtl_wrap dut(.clk(clk), .rst_n(rst_n), .clk_div(clk_div), .dc_resn(dc_resn), .en(1'b1), .invert(invert),
    .phase_delay(phase_delay), .blink_en(blink_en), .htbt_en(htbt_en), .dc_a(dc_a), .dc_b(dc_b),
    .blink_x(blink_x), .blink_y(blink_y), .cntr_en(cntr_en), .en_wr_at(en_wr_at), .en_q(en_q),
    .start_cntr(start_cntr), .pwm(pwm), .cfg_done(cfg_done));
  always #5 clk = ~clk;
  initial begin
    if (!$value$plusargs("in=%s", inpath)) $finish;
    // +xprobe=FILE: value-change dump of the design, used by the initial-value control
    // (tools/scale/scale_lib.py, x_state_at_release) to find registers that hold no defined
    // value when reset is released.
    if ($value$plusargs("xprobe=%s", xpath)) begin $dumpfile(xpath); $dumpvars(0, dut); end
    fd = $fopen(inpath, "r"); k = 0;
    r = $fscanf(fd, "%d %d %d %d %d %d %d %d %d %d %d %d %d", clk_div, dc_resn, invert, phase_delay, blink_en,
                htbt_en, dc_a, dc_b, blink_x, blink_y, en_wr_at, cntr_at, n_cycles);
    while (r == 13) begin
      $display("#RUN %0d", k);
      rst_n = 0; cntr_en = 0;
      @(negedge clk); // align
      repeat (2) @(posedge clk); #1 rst_n = 1;
      for (i = 0; i < n_cycles; i = i + 1) begin
        cntr_en = (i >= cntr_at); #8 $display("%b %b %b %b", cntr_en, start_cntr, pwm, en_q); @(posedge clk); #1;
      end
      k = k + 1;
      r = $fscanf(fd, "%d %d %d %d %d %d %d %d %d %d %d %d %d", clk_div, dc_resn, invert, phase_delay, blink_en,
                  htbt_en, dc_a, dc_b, blink_x, blink_y, en_wr_at, cntr_at, n_cycles);
    end
    $finish;
  end
endmodule
