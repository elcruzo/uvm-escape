// ENVIRONMENT STUB (SPI Host replay): minimal stand-in for OpenTitan's tl_agent_pkg.
//
// What spi_host_scoreboard::process_tl_access and the cip_base_scoreboard stub touch:
// tl_channels_e (same enumerators as the original) and a tl_seq_item with a_addr / a_data / a_mask /
// a_opcode / a_source / d_data / d_source and is_write() (same body as the original:
// a_opcode inside {PutFullData, PutPartialData}). No TL-UL pins are simulated; the testbench
// writes items into the scoreboard's FIFOs from a thread waiting on the bench clocking block
// (cip_base_pkg.sv, replay_tb.sv).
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

  class tl_seq_item extends uvm_sequence_item;
    bit [AddrWidth-1:0]   a_addr;
    bit [DataWidth-1:0]   a_data;
    bit [MaskWidth-1:0]   a_mask;
    bit [OpcodeWidth-1:0] a_opcode;
    bit [7:0]             a_source;
    bit [DataWidth-1:0]   d_data;
    bit [7:0]             d_source;

    `uvm_object_utils(tl_seq_item)
    function new(string name = "tl_seq_item");
      super.new(name);
    endfunction

    function bit is_write();
      return (a_opcode inside {PutFullData, PutPartialData});
    endfunction

    virtual function string convert2string();
      return $sformatf("a_addr=0x%0h a_data=0x%0h a_mask=0x%0h a_opcode=%0d d_data=0x%0h", a_addr, a_data,
                       a_mask, a_opcode, d_data);
    endfunction
  endclass
endpackage
