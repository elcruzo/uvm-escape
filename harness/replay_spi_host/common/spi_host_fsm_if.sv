// ENVIRONMENT STUB (SPI Host replay, master): stand-in for dv/spi_host_fsm_if.sv.
// The original is bound into dut.u_spi_core and forces u_fsm.clk_cntr_d when fast_mode = 1
// (dv/spi_host_fsm_if.sv:15-24). There is no DUT in the replay. The scoreboard reads the one
// member `fast_mode` (spi_host_scoreboard.sv:114, 147, 363); it is 0 except in
// spi_host_upper_range_clkdiv_vseq, which is outside scenario v1.
interface spi_host_fsm_if ();
  bit fast_mode;
endinterface
