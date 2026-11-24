// Stand-in for the abstract primitive that OpenTitan primgen generates at 5f6c2406
// (hw/ip/prim/util/primgen/abstract_prim.sv.tpl): same module name, parameters and ports as the
// generic implementation, which it instantiates with `.*` as the generated file does for the single
// technology library "generic". Written by hand because the generated file is not in the repository.
module prim_buf #(
  parameter int Width = 1
) (
  input        [Width-1:0] in_i,
  output logic [Width-1:0] out_o
);
  prim_generic_buf #(.Width(Width)) u_impl_generic (.*);
endmodule
