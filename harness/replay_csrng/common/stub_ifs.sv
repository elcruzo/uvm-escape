// ENVIRONMENT STUBS (CSRNG replay harness): coverage and assertion-control interfaces.
//
// csrng_cov_if: the original (dv/cov/csrng_cov_if.sv) contains covergroups that Verilator 5.050
// does not support and is bound into the DUT. This stand-in has the sample functions the
// scoreboard calls, with the same argument lists, and en_full_cov = 0. The functions do not
// sample coverage; three of them COUNT their calls. Because the scoreboard calls
//   cg_cmds_sample           directly after the status comparison of an item passed
//                            (master csrng_scoreboard.sv:649, earlgrey :634),
//   cg_csrng_genbits_sample  directly after both comparisons of one generated word passed
//                            (master :681, earlgrey :663),
//   cg_csrng_es_sample       once per seed attributed to an instance (master :623, earlgrey :612),
// the counters are exact counts of executed-and-passed checks, obtained without touching the
// scoreboard source. They have no effect on a verdict.
interface csrng_cov_if (input logic clk_i);
  import csrng_agent_pkg::*;
  import csrng_env_pkg::*;
  import prim_mubi_pkg::*;
  bit en_full_cov = 1'b0;
  bit frozen = 1'b0;   // set by the testbench at the first uvm_fatal: counting stops
  int n_status_ok[8];
  int n_words_ok[8];
  int n_seeds[8];
  int n_state_db;
  function automatic void cg_cfg_sample(csrng_env_cfg cfg); endfunction
  function automatic void cg_cmds_sample(bit [3:0] hwapp, csrng_item cs_item, mubi4_t f);
    if (!frozen) n_status_ok[hwapp[2:0]]++;
  endfunction
  function automatic void cg_err_code_sample(bit [31:0] err_code); endfunction
  function automatic void cg_err_test_sample(bit [4:0] err_test_code); endfunction
  function automatic void cg_recov_alert_sample(bit [31:0] recov_alert); endfunction
  function automatic void cg_csrng_sw_app_read_sample(bit read_int_state_val_reg, bit read_genbits_reg,
      bit [3:0] read_int_state, bit [3:0] sw_app_enable); endfunction
  // earlgrey_1.0.0 name of the previous function
  function automatic void cg_csrng_otp_en_sw_app_read_sample(bit read_int_state_val_reg,
      bit read_genbits_reg, bit [7:0] otp_en_cs_sw_app_read, bit [3:0] read_int_state,
      bit [3:0] sw_app_enable); endfunction
  function automatic void cg_csrng_genbits_sample(bit genbits_fips, bit genbits_fips_previous,
      int unsigned app, bit valid, bit record_transition);
    if (!frozen) n_words_ok[app & 7]++;
  endfunction
  function automatic void cg_csrng_state_db_sample(bit compliance, bit compliance_previous, int unsigned app);
    if (!frozen) n_state_db++;
  endfunction
  function automatic void cg_csrng_es_sample(bit fips, bit fips_previous, int unsigned app, bit record);
    if (!frozen) n_seeds[app & 7]++;
  endfunction
endinterface

// csrng_assert_if: the original controls assertions inside the DUT; there is no DUT.
interface csrng_assert_if;
  task automatic assert_off(); endtask
  task automatic assert_on(); endtask
  task automatic assert_off_alert(); endtask
  task automatic assert_on_alert(); endtask
endinterface
