// Four-state check of the capture idiom used by simpleadder_monitor_before (bit[2:0] out; out[0] = vif.sig_out).
// Not the original class (no 4-state UVM simulator available here); same statement shapes, run on a 4-state simulator.
module fourstate;
  logic sig_out;            // interface signal type in simpleadder_if.sv
  bit [2:0] out_bit;        // transaction field type in simpleadder_sequencer.sv
  logic [2:0] out_logic;    // 4-state alternative
  bit [2:0] expected;
  initial begin
    expected = 3'd2;                               // e.g. a=1,b=1 -> 010
    out_bit = 0; out_logic = 0;
    // DUT drives X, 1, Z  (MSB first) instead of 0,1,0
    sig_out = 1'bx; out_bit = out_bit << 1; out_bit[0] = sig_out; out_logic = out_logic << 1; out_logic[0] = sig_out;
    sig_out = 1'b1; out_bit = out_bit << 1; out_bit[0] = sig_out; out_logic = out_logic << 1; out_logic[0] = sig_out;
    sig_out = 1'bz; out_bit = out_bit << 1; out_bit[0] = sig_out; out_logic = out_logic << 1; out_logic[0] = sig_out;
    $display("FOURSTATE pins=x1z captured_bit=%b captured_logic=%b expected=%b", out_bit, out_logic, expected);
    $display("FOURSTATE bit_compare_equal=%0d (original ==) logic_compare_==:%b logic_compare_===:%0d",
             out_bit == expected, out_logic == expected, out_logic === expected);
  end
endmodule
