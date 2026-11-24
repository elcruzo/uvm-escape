// ENVIRONMENT STUB (SPI Host replay): passive stand-in for OpenTitan common_ifs/clk_rst_if.sv.
//
// The original drives clk and rst_n through inout ports. Here both are inputs driven by the
// testbench. The members read by the checker classes are kept WITH THEIR ORIGINAL DEFINITIONS:
//   clocking cb @(posedge clk);  clocking cbn @(negedge clk);        (clk_rst_if.sv:104-108)
//   wait_clks(n)   = repeat (n) @cb;                                 (:111-113)
//   wait_n_clks(n) = repeat (n) @cbn;                                (:116-118)
//   clk_period_ps, clk_freq_mhz                                      (:48, :65)
// The clocking block matters: a thread that reaches wait_clks(1) after being woken by a pin change
// in the time step of a clock edge returns in the same time step (SETTLED.md Q3). The stub of the
// PWM and PATTGEN engines (`repeat (n) @(posedge clk)`) answers that question differently and is
// not used here (INTERFACE_CHECKER.md Section 6.1). +define+REPLAY_CLK_NO_CB selects that other
// form for the Q3 control experiment only.
interface clk_rst_if (
  input logic clk,
  input logic rst_n
);
  bit  clk_gate = 1'b0;
  int  clk_period_ps = 20_000;
  real clk_freq_mhz = 50;

  clocking cb @(posedge clk);
  endclocking

  clocking cbn @(negedge clk);
  endclocking

  task automatic wait_clks(int num_clks);
`ifdef REPLAY_CLK_NO_CB
    repeat (num_clks) @(posedge clk);
`else
    repeat (num_clks) @cb;
`endif
  endtask

  task automatic wait_n_clks(int num_clks);
    repeat (num_clks) @cbn;
  endtask

  // set_freq_mhz of the original: clk_period_ps = 1000_000 / clk_freq_mhz (clk_rst_if.sv:154, 159)
  function automatic void set_freq_mhz(int freq_mhz);
    clk_freq_mhz = freq_mhz;
    clk_period_ps = 1000_000 / clk_freq_mhz;
  endfunction
endinterface
