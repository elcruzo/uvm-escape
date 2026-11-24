// ENVIRONMENT STUB (CSRNG replay harness): stand-in for OpenTitan's csr_utils_pkg.
//
// The real package (hw/dv/sv/csr_utils) does not elaborate under Verilator 5.050 and needs a TL
// agent and a DUT. The replay has neither. This stub provides the entry points that
// csrng_scoreboard.sv, csrng_env_cfg.sv and the dv_base classes reference:
//   reset bookkeeping            same bodies as the original
//   csr_rd (backdoor)            returns the UVM mirror of the register or field: there is no DUT
//   csr_spinwait (backdoor)      polls that mirror every 1 ns, the first poll 1 ns after the call,
//                                as the original does for backdoor = 1 with spinwait_delay_ns = 0
//                                (csr_utils_pkg.sv:573, :586-594 at d19cc6e4); returns at once
//                                when under_reset is set (:597). The timeout is not modelled.
//   csr_wr                       empty: no register write is issued through UVM register sequences
// Consequence (README Section 2.2): a "backdoor" value changes when the scoreboard predicts the
// write in the address phase, not when the DUT register changes.
package csr_utils_pkg;
  import uvm_pkg::*;
  import dv_utils_pkg::*;
  bit under_reset = 0;
  int outstanding_accesses = 0;
  function automatic void clear_outstanding_access(); outstanding_accesses = 0; endfunction
  function automatic void reset_asserted();   under_reset = 1; endfunction
  function automatic void reset_deasserted(); under_reset = 0; endfunction

  function automatic uvm_reg_data_t mirror_of(uvm_object ptr);
    uvm_reg r; uvm_reg_field f;
    if ($cast(r, ptr)) return r.get_mirrored_value();
    if ($cast(f, ptr)) return f.get_mirrored_value();
    return '0;
  endfunction

  task automatic csr_rd(input uvm_object ptr, output uvm_reg_data_t value,
                        input uvm_check_e check = UVM_CHECK, input uvm_path_e path = UVM_DEFAULT_PATH,
                        input bit blocking = 1, input bit backdoor = 0, input uint timeout_ns = 0,
                        input uvm_reg_map map = null);
    value = mirror_of(ptr);
  endtask
  task automatic csr_wr(input uvm_object ptr, input uvm_reg_data_t value,
                        input uvm_check_e check = UVM_CHECK, input uvm_path_e path = UVM_DEFAULT_PATH,
                        input bit blocking = 1, input bit backdoor = 0, input uint timeout_ns = 0,
                        input bit predict = 0, input uvm_reg_map map = null);
  endtask
  task automatic csr_spinwait(input uvm_object ptr, input uvm_reg_data_t exp_data,
                              input uvm_check_e check = UVM_CHECK, input uvm_path_e path = UVM_DEFAULT_PATH,
                              input uvm_reg_map map = null, input uint spinwait_delay_ns = 0,
                              input uint timeout_ns = 0, input compare_op_e compare_op = CompareOpEq,
                              input bit backdoor = 0, input uvm_verbosity verbosity = UVM_HIGH);
    forever begin
      uvm_reg_data_t v;
      #1ns;
      if (under_reset) break;
      v = mirror_of(ptr);
      if (compare_op == CompareOpEq && v == exp_data) break;
      if (compare_op == CompareOpNe && v != exp_data) break;
    end
  endtask
endpackage
