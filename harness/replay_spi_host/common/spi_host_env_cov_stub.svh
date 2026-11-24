// ENVIRONMENT STUB (SPI Host replay): stand-in for dv/env/spi_host_env_cov.sv.
// The simulator (Verilator 5.050) aborts on the original ("Internal Error: spi_host_env_cov.sv:166: Null item
// passed to setOp1p", a cross inside command_segment_cg). The class keeps the name, the base class
// and one member per covergroup of the original; each member is an object whose sample() has the
// argument list of the covergroup and an empty body. The scoreboard calls sample() only under
// `if (cfg.en_cov)`; the replay runs with cfg.en_cov = 0 and scoreboard.cov = null.
class cov_stub_status;   function void sample(spi_host_status_t spi_status_reg); endfunction endclass
class cov_stub_cfgopts;  function void sample(spi_host_configopts_t spi_configopts); endfunction endclass
class cov_stub_mask;     function void sample(bit [3:0] mask); endfunction endclass
class cov_stub_dir;      function void sample(spi_dir_e direction); endfunction endclass
class cov_stub_ctrl;     function void sample(spi_host_ctrl_t spi_ctrl_reg, bit active); endfunction endclass
`ifdef REPLAY_EG
class cov_stub_csid;     function void sample(spi_host_ctrl_t spi_ctrl_reg); endfunction endclass
`else
class cov_stub_csid;     function void sample(int unsigned csid); endfunction endclass
`endif
class cov_stub_cmd;      function void sample(spi_host_command_t spi_cmd_reg); endfunction endclass
class cov_stub_erren;    function void sample(spi_host_error_enable_t spi_error_enable_reg); endfunction endclass
class cov_stub_errst;
  function void sample(spi_host_error_status_t spi_error_status_reg,
                       spi_host_error_enable_t spi_error_enable_reg);
  endfunction
endclass
class cov_stub_evten;    function void sample(spi_host_event_enable_t spi_event_enable_reg); endfunction endclass

class spi_host_env_cov extends cip_base_env_cov #(.CFG_T(spi_host_env_cfg));
  `uvm_component_utils(spi_host_env_cov)
  cov_stub_status  tx_fifo_overflow_cg, rx_fifo_underflow_cg, status_cg;
  cov_stub_cfgopts config_opts_cg;
  cov_stub_mask    unaligned_data_cg;
  cov_stub_dir     duplex_cg;
  cov_stub_ctrl    control_cg;
  cov_stub_csid    csid_cg;
  cov_stub_cmd     command_cg, command_segment_cg;
  cov_stub_erren   error_en_cg;
  cov_stub_errst   error_status_cg;
  cov_stub_evten   event_en_cg;
  function new(string name, uvm_component parent);
    super.new(name, parent);
  endfunction
endclass
