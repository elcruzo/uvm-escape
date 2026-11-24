// ENVIRONMENT STUB (replay harness): passive stand-in for OpenTitan common_ifs/clk_rst_if.sv.
// The original has inout clk/rst_n with internal tri-state drivers; under Verilator 5.050 the
// resolved values did not propagate when the testbench drives them, so the replay uses this
// passive version exposing the members referenced by the scoreboard / dv_base classes.
interface clk_rst_if (
  input logic clk,
  input logic rst_n
);
  int  clk_freq_mhz = 100;
  bit  clk_gate = 1'b0;

  task automatic wait_clks(int num_clks);
    repeat (num_clks) @(posedge clk);
  endtask

  task automatic wait_n_clks(int num_clks);
    wait_clks(num_clks);
  endtask
endinterface
