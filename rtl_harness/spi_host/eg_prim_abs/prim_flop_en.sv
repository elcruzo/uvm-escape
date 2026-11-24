// Stand-in for the abstract primitive that OpenTitan primgen generates at 5f6c2406
// (hw/ip/prim/util/primgen/abstract_prim.sv.tpl): same module name, parameters and ports as the
// generic implementation, which it instantiates with `.*` as the generated file does for the single
// technology library "generic". Written by hand because the generated file is not in the repository.
module prim_flop_en #(
  parameter int               Width      = 1,
  parameter bit               EnSecBuf   = 0,
  parameter logic [Width-1:0] ResetValue = 0
) (
  input                    clk_i,
  input                    rst_ni,
  input                    en_i,
  input        [Width-1:0] d_i,
  output logic [Width-1:0] q_o
);
  prim_generic_flop_en #(.Width(Width), .EnSecBuf(EnSecBuf), .ResetValue(ResetValue)) u_impl_generic (.*);
endmodule
