// ENVIRONMENT STUB (SPI Host replay): minimal stand-in for OpenTitan's csr_utils_pkg.
//
// The real package does not elaborate under Verilator 5.050 and needs DPI for backdoor access.
// Provided:
//   1. the three reset / outstanding-access bookkeeping functions (same bodies as the original),
//      used by dv_base_env_cfg and dv_base_scoreboard;
//   2. get_field_val (body verbatim, csr_utils_pkg.sv at d19cc6e4);
//   3. default_timeout_ns, default_spinwait_timeout_ns (same values);
//   4. csr_rd, same argument list as the original (csr_utils_pkg.sv:311-319). Only the backdoor
//      path exists: the scoreboard calls it with .backdoor(1) on ral.status (master :404, :434) and
//      on ral.status.active (master :609, eg :354). In the real bench the backdoor path reads
//      the register flops through uvm_hdl_read in zero time. Here the value is `replay_status`,
//      which the testbench writes with a nonblocking assignment at each clock edge from the status
//      columns of the trace line that starts at that edge -- the same update region as the flops
//      of STATUS in the DUT. A frontdoor call is a harness error.
package csr_utils_pkg;
  import uvm_pkg::*;
  import dv_utils_pkg::*;
  `include "uvm_macros.svh"

  bit under_reset = 0;
  int outstanding_accesses = 0;
  int unsigned default_timeout_ns          = 2_000_000;
  int unsigned default_spinwait_timeout_ns = 10_000_000;

  // STATUS register value of the current trace line (written by replay_tb)
  bit [31:0] replay_status = '0;
  int        replay_n_backdoor = 0;   // number of backdoor reads (reported, not a check)

  // $time in the time unit of a package without a `timescale directive or timeunit declaration
  // (the situation of spi_host_env_pkg; SETTLED.md Q9). Called by the testbench only.
  function automatic longint replay_time();
    return $time;
  endfunction

  function automatic void clear_outstanding_access();
    outstanding_accesses = 0;
  endfunction

  function automatic void reset_asserted();
    under_reset = 1;
  endfunction

  function automatic void reset_deasserted();
    under_reset = 0;
  endfunction

  // verbatim body
  function automatic uvm_reg_data_t get_field_val(uvm_reg_field   field,
                                                  uvm_reg_data_t  value);
    uvm_reg_data_t  mask = (1 << field.get_n_bits()) - 1;
    uint            shift = field.get_lsb_pos();
    get_field_val = (value >> shift) & mask;
  endfunction


  task automatic csr_rd(input  uvm_object         ptr, // accept reg or field
                        output uvm_reg_data_t     value,
                        input  uvm_check_e        check = UVM_CHECK,
                        input  uvm_path_e         path = UVM_DEFAULT_PATH,
                        input  bit                blocking = 1'b1,
                        input  bit                backdoor = 0,
                        input  uint               timeout_ns = default_timeout_ns,
                        input  uvm_reg_map        map = null,
                        input  uvm_reg_frontdoor  user_ftdr = null);
    uvm_reg       csr;
    uvm_reg_field fld;
    if (!backdoor) `uvm_fatal("replay_csr_utils", "frontdoor csr_rd is not modelled")
    replay_n_backdoor++;
    if ($cast(csr, ptr)) begin
      if (csr.get_name() != "status") `uvm_fatal("replay_csr_utils", {"backdoor read of ", csr.get_name()})
      value = replay_status;
    end else if ($cast(fld, ptr)) begin
      csr = fld.get_parent();
      if (csr.get_name() != "status") `uvm_fatal("replay_csr_utils", {"backdoor read of ", csr.get_name()})
      value = get_field_val(fld, replay_status);
    end else begin
      `uvm_fatal("replay_csr_utils", "csr_rd: ptr is neither a register nor a field")
    end
  endtask
endpackage
