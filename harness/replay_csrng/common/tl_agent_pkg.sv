// ENVIRONMENT STUB (CSRNG replay harness): minimal stand-in for OpenTitan's tl_agent_pkg.
//
// Only what csrng_scoreboard::process_tl_access and csrng_env_cfg touch: tl_channels_e (same
// enumerators as the original), a tl_seq_item with a_addr / a_data / a_mask / a_opcode / d_data
// and is_write() (same body as the original: a_opcode inside {PutFullData, PutPartialData}), and
// a tl_agent_cfg with max_outstanding_req. No TL-UL traffic is simulated; see cip_base_pkg.sv
// (tl_write / tl_read).
package tl_agent_pkg;
  import uvm_pkg::*;
  import bus_params_pkg::*;
  `include "uvm_macros.svh"

  parameter int AddrWidth   = bus_params_pkg::BUS_AW;
  parameter int DataWidth   = bus_params_pkg::BUS_DW;
  parameter int MaskWidth   = bus_params_pkg::BUS_DBW;
  parameter int OpcodeWidth = 3;

  // tlul_pkg::tl_a_op_e encodings
  localparam bit [2:0] PutFullData    = 3'h0;
  localparam bit [2:0] PutPartialData = 3'h1;
  localparam bit [2:0] Get            = 3'h4;

  typedef enum {
    AddrChannel,
    DataChannel
  } tl_channels_e;

  class tl_agent_cfg;
    int unsigned max_outstanding_req = 1;
  endclass

  class tl_seq_item extends uvm_sequence_item;
    bit [AddrWidth-1:0]   a_addr;
    bit [DataWidth-1:0]   a_data;
    bit [MaskWidth-1:0]   a_mask;
    bit [OpcodeWidth-1:0] a_opcode;
    bit [DataWidth-1:0]   d_data;

    `uvm_object_utils(tl_seq_item)
    function new(string name = "tl_seq_item");
      super.new(name);
    endfunction

    function bit is_write();
      return (a_opcode inside {PutFullData, PutPartialData});
    endfunction
  endclass
endpackage
