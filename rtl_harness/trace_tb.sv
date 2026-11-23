// Simulates the real pwm_core under the INTERFACE.md scenario and dumps a per-cycle trace.
// Trace format (canonical for this repo):
//   key=value config lines, a line "---", then one line per core clock cycle after reset release:
//   "<cntr_en> <start_cntr> <pwm> <en>"   (en = PWM_EN.EN_0.q in the core domain; values as seen during that cycle, i.e. sampled just before
//   the next rising edge).
module trace_tb;
  logic clk = 0, rst_n = 0;
  int unsigned p_clk_div = 0, p_dc_resn = 3, p_en = 1, p_invert = 0, p_phase_delay = 0;
  int unsigned p_blink_en = 0, p_htbt_en = 0, p_dc_a = 'h8000, p_dc_b = 0, p_blink_x = 0, p_blink_y = 0;
  int unsigned n_cycles = 200, cntr_en_at = 8, chan_wr_at = 1;
  string out = "trace.txt";
  logic cntr_en = 0;
  logic start_cntr, pwm, cfg_done, en_q;

  pwm_rtl_wrap dut (
    .clk, .rst_n,
    .clk_div(16'(p_clk_div)), .dc_resn(4'(p_dc_resn)), .en(p_en[0]), .invert(p_invert[0]),
    .phase_delay(16'(p_phase_delay)), .blink_en(p_blink_en[0]), .htbt_en(p_htbt_en[0]),
    .dc_a(16'(p_dc_a)), .dc_b(16'(p_dc_b)), .blink_x(16'(p_blink_x)), .blink_y(16'(p_blink_y)),
    .cntr_en, .chan_wr_at(16'(chan_wr_at)), .en_q, .start_cntr, .pwm, .cfg_done
  );

  always #5 clk = ~clk;
  int fd;
  initial begin
    void'($value$plusargs("clk_div=%d", p_clk_div));
    void'($value$plusargs("dc_resn=%d", p_dc_resn));
    void'($value$plusargs("en=%d", p_en));
    void'($value$plusargs("invert=%d", p_invert));
    void'($value$plusargs("phase_delay=%d", p_phase_delay));
    void'($value$plusargs("blink_en=%d", p_blink_en));
    void'($value$plusargs("htbt_en=%d", p_htbt_en));
    void'($value$plusargs("dc_a=%d", p_dc_a));
    void'($value$plusargs("dc_b=%d", p_dc_b));
    void'($value$plusargs("blink_x=%d", p_blink_x));
    void'($value$plusargs("blink_y=%d", p_blink_y));
    void'($value$plusargs("n_cycles=%d", n_cycles));
    void'($value$plusargs("cntr_en_at=%d", cntr_en_at));
    void'($value$plusargs("chan_wr_at=%d", chan_wr_at));
    void'($value$plusargs("out=%s", out));
    fd = $fopen(out, "w");
    $fdisplay(fd, "clk_div=%0d\ndc_resn=%0d\nen=%0d\ninvert=%0d\nphase_delay=%0d\nblink_en=%0d\nhtbt_en=%0d\ndc_a=%0d\ndc_b=%0d\nblink_x=%0d\nblink_y=%0d\n---",
              p_clk_div, p_dc_resn, p_en, p_invert, p_phase_delay, p_blink_en, p_htbt_en,
              p_dc_a, p_dc_b, p_blink_x, p_blink_y);
    repeat (2) @(posedge clk);
    #1 rst_n = 1;
    for (int unsigned i = 0; i < n_cycles; i++) begin
      cntr_en = (i >= cntr_en_at);
      #8;  // sample late in the cycle: values as registered at this cycle's rising edge
      $fdisplay(fd, "%0d %0d %0d %0d", cntr_en, start_cntr, pwm, en_q);
      @(posedge clk); #1;
    end
    $fclose(fd);
    $finish;
  end
endmodule
