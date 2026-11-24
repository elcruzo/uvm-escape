// Stand-in for the abstract primitive that OpenTitan primgen generates at 5f6c2406
// (hw/ip/prim/util/primgen/abstract_prim.sv.tpl): same module name, parameters and ports as the
// generic implementation, which it instantiates with `.*` as the generated file does for the single
// technology library "generic". Written by hand because the generated file is not in the repository.
module prim_flop_2sync #(
  parameter int               Width      = 16,
  parameter logic [Width-1:0] ResetValue = '0,
  parameter bit               EnablePrimCdcRand = 1
) (
  input                    clk_i,
  input                    rst_ni,
  input        [Width-1:0] d_i,
  output logic [Width-1:0] q_o
);
  prim_generic_flop_2sync #(.Width(Width), .ResetValue(ResetValue),
                            .EnablePrimCdcRand(EnablePrimCdcRand)) u_impl_generic (.*);
endmodule
