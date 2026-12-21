// Original RTL (included unmodified) on a 4-state simulator: are outputs ever X/Z after time 0?
`include "simpleadder.v"
module dut_x;
  reg clk = 1, en_i = 0, ina = 0, inb = 0; wire en_o, out; integer xs = 0, k, a, b;
  simpleadder dut(clk, en_i, ina, inb, en_o, out);
  always #5 clk = ~clk;
  always @(negedge clk) if ((^{en_o, out}) === 1'bx) xs = xs + 1;
  initial begin
    for (k = 0; k < 16; k = k + 1) begin a = k / 4; b = k % 4;
      @(posedge clk); #1 en_i = 1; ina = a[1]; inb = b[1];
      @(posedge clk); #1 en_i = 0; ina = a[0]; inb = b[0];
      repeat (4) @(posedge clk); #1 ina = 0; inb = 0;
    end
    repeat (8) @(posedge clk);
    $display("DUT_X cycles_with_x_or_z_on_outputs=%0d", xs); $finish;
  end
endmodule
