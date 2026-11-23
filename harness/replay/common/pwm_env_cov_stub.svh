// ENVIRONMENT STUB (replay harness): stand-in for pwm_env_cov.sv.
// The original uses cross-bin `with` filters that Verilator 5.050 cannot parse.  Coverage is
// disabled in replay (cfg.en_cov = 0), so the scoreboard never calls these; they only need to type-
// check.  Each covergroup is replaced by an object with the same sample() signature (no-op).
class pwm_cov_sampler_stub;
  function void sample(input logic [63:0] a0 = 0, a1 = 0, a2 = 0, a3 = 0, a4 = 0, a5 = 0,
                       a6 = 0, a7 = 0, a8 = 0);
  endfunction
endclass

class pwm_env_cov extends cip_base_env_cov #(.CFG_T(pwm_env_cfg));
  `uvm_component_utils(pwm_env_cov)
  pwm_cov_sampler_stub cfg_cg, pwm_chan_en_inv_cg, pwm_per_channel_cg, lowpower_cg, clock_cg,
                       dc_uf_ovf_tb_cg;
  function new(string name, uvm_component parent);
    super.new(name, parent);
  endfunction
endclass
