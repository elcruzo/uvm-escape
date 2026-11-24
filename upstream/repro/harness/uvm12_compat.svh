// UVM-1.2 -> IEEE 1800.2-2020 macro shims needed by OpenTitan dv base libraries.
// (Environment only; not used by pwm_monitor/pwm_item/pwm_scoreboard.)
`ifndef REPLAY_UVM12_COMPAT_SVH
`define REPLAY_UVM12_COMPAT_SVH
`include "uvm_macros.svh"
`ifndef m_uvm_get_type_name_func
`define m_uvm_get_type_name_func(T) `uvm_type_name_decl(`"T`")
`endif
`endif
