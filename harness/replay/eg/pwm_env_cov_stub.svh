// ENVIRONMENT STUB (replay harness, earlgrey_1.0.0): stand-in for pwm_env_cov.sv (coverage is
// disabled in replay; these only need to type-check).
class pwm_cov_sampler_stub;
  function void sample(input logic [63:0] a0 = 0, a1 = 0, a2 = 0, a3 = 0, a4 = 0, a5 = 0,
                       a6 = 0, a7 = 0, a8 = 0);
  endfunction
endclass
class pwm_cov_lowpower_stub;
  function void sample(bit a0, string a1);
  endfunction
endclass

class pwm_env_cov extends cip_base_env_cov #(.CFG_T(pwm_env_cfg));
  `uvm_component_utils(pwm_env_cov)
  pwm_cov_sampler_stub cfg_cg, pwm_chan_en_inv_cg, pwm_per_channel_cg, clock_cg, dc_uf_ovf_tb_cg;
  pwm_cov_lowpower_stub lowpower_cg;
  function new(string name, uvm_component parent);
    super.new(name, parent);
  endfunction
endclass
