// ENVIRONMENT STUB (replay harness): minimal stand-in for OpenTitan's csr_utils_pkg.
//
// The real csr_utils_pkg (hw/dv/sv/csr_utils) does not elaborate under Verilator 5.050
// (writes to automatic task outputs after timing controls inside fork).  The replay engine never
// issues CSR bus accesses, so only the three reset/outstanding bookkeeping functions referenced by
// dv_base_env_cfg / dv_base_scoreboard are provided, with the same bodies as the original.
package csr_utils_pkg;
  bit under_reset = 0;
  int outstanding_accesses = 0;

  function automatic void clear_outstanding_access();
    outstanding_accesses = 0;
  endfunction

  function automatic void reset_asserted();
    under_reset = 1;
  endfunction

  function automatic void reset_deasserted();
    under_reset = 0;
  endfunction
endpackage
