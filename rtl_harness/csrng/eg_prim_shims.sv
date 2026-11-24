// HARNESS FILE (earlgrey_1.0.0 only): the technology-abstraction wrappers prim_flop, prim_buf
// and prim_flop_2sync. At lowRISC/opentitan@5f6c2406 these three modules are not source files:
// the build system (primgen) generates them, each instantiating the prim_generic_* module of the
// same name for the generic technology library. The modules below do exactly that, with the
// parameter and port lists of the generic modules (third_party/opentitan_eg_csrng/
// hw/ip/prim_generic/rtl/prim_generic_{flop,buf,flop_2sync}.sv, compiled verbatim).
// At master the wrappers are source files and no shim is used.
module prim_flop #(
  parameter int               Width      = 1,
  parameter logic [Width-1:0] ResetValue = 0
) (
  input                    clk_i,
  input                    rst_ni,
  input        [Width-1:0] d_i,
  output logic [Width-1:0] q_o
);
  prim_generic_flop #(.Width(Width), .ResetValue(ResetValue)) u_impl_generic (.*);
endmodule

module prim_buf #(
  parameter int Width = 1
) (
  input        [Width-1:0] in_i,
  output logic [Width-1:0] out_o
);
  prim_generic_buf #(.Width(Width)) u_impl_generic (.*);
endmodule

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
