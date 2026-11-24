// Simulates pattgen_rtl_wrap (real pattgen_core) and writes one line per core-clock cycle after
// reset release: "<enable> <intr_done> <pcl> <pda>". Sampling convention of
// harness/pattgen/INTERFACE.md Section 3: line i holds the values during cycle i (sampled 8 ns into
// a 10 ns cycle, after the registers updated at the rising edge that starts the cycle).
// The key=value header is written by run_rtl.py through the trace module.
module trace_tb;
  logic clk = 0, rst_n = 0;
  int unsigned p_prediv = 0, p_len = 0, p_reps = 0, p_polarity = 0, p_inact_pcl = 0, p_inact_pda = 0;
  logic [63:0] p_data = 64'h0;
  int unsigned n_cycles = 200, en_at = 12, clr_lag = 0, dis_lag = 0;
  string out = "trace_body.txt";
  logic enable, intr_done, pcl, pda, intr_pin;

  pattgen_rtl_wrap dut (
    .clk, .rst_n,
    .prediv(p_prediv), .len(6'(p_len)), .reps(10'(p_reps)), .data(p_data),
    .polarity(p_polarity[0]), .inact_pcl(p_inact_pcl[0]), .inact_pda(p_inact_pda[0]),
    .en_at(16'(en_at)), .clr_lag(16'(clr_lag)), .dis_lag(16'(dis_lag)),
    .enable, .intr_done, .pcl, .pda, .intr_pin
  );

  always #5 clk = ~clk;
  int fd;
  initial begin
    void'($value$plusargs("prediv=%d", p_prediv));
    void'($value$plusargs("len=%d", p_len));
    void'($value$plusargs("reps=%d", p_reps));
    void'($value$plusargs("data=%h", p_data));
    void'($value$plusargs("polarity=%d", p_polarity));
    void'($value$plusargs("inact_pcl=%d", p_inact_pcl));
    void'($value$plusargs("inact_pda=%d", p_inact_pda));
    void'($value$plusargs("n_cycles=%d", n_cycles));
    void'($value$plusargs("en_at=%d", en_at));
    void'($value$plusargs("clr_lag=%d", clr_lag));
    void'($value$plusargs("dis_lag=%d", dis_lag));
    void'($value$plusargs("out=%s", out));
    fd = $fopen(out, "w");
    repeat (2) @(posedge clk);
    #1 rst_n = 1;
    for (int unsigned i = 0; i < n_cycles; i++) begin
      #8;
      $fdisplay(fd, "%0d %0d %0d %0d", enable, intr_done, pcl, pda);
      @(posedge clk); #1;
    end
    $fclose(fd);
    $finish;
  end
endmodule
