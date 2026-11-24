// Batch testbench for pattgen_rtl_wrap (sv2v translation), Icarus Verilog.
// Input (+in=FILE): one run per line,
//   prediv len reps data(hex) polarity inact_pcl inact_pda en_at clr_lag dis_lag n_cycles
// Output (stdout): "#RUN <index>" per run, then one line per core-clock cycle after reset release,
// "<enable> <intr_done> <pcl> <pda>", sampled 8 ns into a 10 ns cycle (harness/pattgen/INTERFACE.md,
// Section 3; stimulus of rtl_harness/pattgen/trace_tb.sv). The design is reset before every run.
`timescale 1ns/1ps
module tb;
  reg clk = 0, rst_n = 0;
  reg [31:0] prediv; reg [5:0] len; reg [9:0] reps; reg [63:0] data;
  reg polarity, inact_pcl, inact_pda; reg [15:0] en_at, clr_lag, dis_lag;
  integer n_cycles, i, fd, r, k; reg [2047:0] inpath; reg [2047:0] xpath;
  wire enable, intr_done, pcl, pda, intr_pin;
  pattgen_rtl_wrap dut(.clk(clk), .rst_n(rst_n), .prediv(prediv), .len(len), .reps(reps), .data(data),
    .polarity(polarity), .inact_pcl(inact_pcl), .inact_pda(inact_pda), .en_at(en_at), .clr_lag(clr_lag),
    .dis_lag(dis_lag), .enable(enable), .intr_done(intr_done), .pcl(pcl), .pda(pda), .intr_pin(intr_pin));
  always #5 clk = ~clk;
  initial begin
    if (!$value$plusargs("in=%s", inpath)) $finish;
    // +xprobe=FILE: value-change dump of the design, used by the initial-value control
    // (tools/scale/scale_lib.py, x_state_at_release) to find registers that hold no defined
    // value when reset is released.
    if ($value$plusargs("xprobe=%s", xpath)) begin $dumpfile(xpath); $dumpvars(0, dut); end
    fd = $fopen(inpath, "r"); k = 0;
    r = $fscanf(fd, "%d %d %d %h %d %d %d %d %d %d %d", prediv, len, reps, data, polarity, inact_pcl,
                inact_pda, en_at, clr_lag, dis_lag, n_cycles);
    while (r == 11) begin
      $display("#RUN %0d", k);
      rst_n = 0;
      @(negedge clk);
      repeat (2) @(posedge clk); #1 rst_n = 1;
      for (i = 0; i < n_cycles; i = i + 1) begin
        #8 $display("%b %b %b %b", enable, intr_done, pcl, pda); @(posedge clk); #1;
      end
      k = k + 1;
      r = $fscanf(fd, "%d %d %d %h %d %d %d %d %d %d %d", prediv, len, reps, data, polarity, inact_pcl,
                  inact_pda, en_at, clr_lag, dis_lag, n_cycles);
    end
    $finish;
  end
endmodule
