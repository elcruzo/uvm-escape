// Ground-truth replay testbench.
//
// Runs the ORIGINAL OpenTitan pwm_monitor (+ pwm_item) and pwm_scoreboard classes, under the real
// UVM library, on an externally supplied per-cycle trace of channel 0.
//
// Input file (+trace=<path>, produced by replay.py from the canonical trace format):
//   line 1:  clk_div dc_resn en invert phase_delay blink_en htbt_en dc_a dc_b blink_x blink_y n
//   then n lines:  cntr_en start_cntr pwm wmask
// wmask = register writes the scoreboard observes at the START of that cycle (just after the
// rising edge that begins the cycle, i.e. in the same slot the trace values are driven), issued in
// the order duty_cycle(1) blink_param(2) pwm_param(4) invert(8) pwm_en(16) cfg/CNTR_EN=1(32).
// A wmask on the pseudo-line "pre" (header field `pre_wmask`, see below) is issued before line 0.
//
// Sampling convention (harness/INTERFACE.md): line i = values DURING cycle i; they are driven just
// after the posedge starting cycle i and the monitor's clocking block samples them at the posedge
// ending cycle i.
`timescale 1ns/1ps

module replay_tb;
  import uvm_pkg::*;
  import dv_utils_pkg::*;
  import pwm_monitor_pkg::*;
  import pwm_env_pkg::*;
  import pwm_ral_pkg::*;
  `include "uvm_macros.svh"

  localparam int ResetCycles = 4;
  localparam int PostResetIdle = 4;  // (legacy mode: >=2 so the scoreboard's reset branch has finished)

  logic clk = 1'b0;
  // Start-up reproduces the real bench (dv_base_vseq::apply_reset via clk_rst_if): rst_n is X at
  // time 0 and only later driven low, and the clock starts after reset assertion. Verilator is
  // 2-state, so "X" is represented by 1: every reader of rst_n at time 0 then behaves as with X
  // (`if (!rst_n)` is not taken, `@(rst_n)`/`@(negedge rst_n)` fire on the later fall). Hence
  // cfg.under_reset is still 0 when compare_trans first runs, it blocks in item_fifo.get() and its
  // reset branch never executes -- exactly as in a single-reset run of the real bench.
  // +replay_legacy_reset restores the previous behaviour (rst_n low and clock running from time 0).
  logic rst_n = 1'b1;
  logic start_cntr = 1'b0;
  logic pwm = 1'b0;
  bit   legacy_reset = 1'b0;
  bit   clk_running = 1'b0;
  bit   reset_done = 1'b0;

  always begin
    wait (clk_running);
    #5 clk = ~clk;
  end

  // reset sequence
  initial begin
    legacy_reset = $test$plusargs("replay_legacy_reset");
    if (legacy_reset) begin
      rst_n = 1'b0;
      clk_running = 1'b1;
    end else begin
      #1;            // apply_reset: assertion some time after the start of the run phase
      rst_n = 1'b0;
      #1;
      clk_running = 1'b1;
    end
    repeat (ResetCycles) @(posedge clk);
    #1 rst_n = 1'b1;
    reset_done = 1'b1;
  end

  clk_rst_if clk_rst_if (.clk(clk), .rst_n(rst_n));
  `ifdef REPLAY_EG
  pwm_if pwm_if (.clk(clk), .rst_n(rst_n), .pwm(pwm));  // eg pwm_if has no start_cntr
`else
  pwm_if pwm_if (.clk(clk), .rst_n(rst_n), .start_cntr(start_cntr), .pwm(pwm));
`endif

  // ------------------------------------------------------------------------------------------
  // Item observer: an extra subscriber on the monitor's analysis port (does not affect checking).
  class item_logger extends uvm_subscriber #(pwm_item);
    `uvm_component_utils(item_logger)
    static int n_items = 0;
    int cyc = 0;
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
    function void write(pwm_item t);
      $display("ITEM idx=%0d cycle=%0d period=%0d active=%0d inactive=%0d duty=%0d phase=%0d invert=%0d",
               n_items, cyc, t.period, t.active_cnt, t.inactive_cnt, t.duty_cycle, t.phase, t.invert);
      n_items++;
    endfunction
  endclass

  // Observes every report (observe-only: it never changes severity/action; INFO messages are only
  // hidden from the log unless +replay_verbose).  Records who raised each error/fatal, and counts
  // the scoreboard's per-item decisions from its own messages.
  class verdict_catcher extends uvm_report_catcher;
    int n_matched = 0, n_mismatch = 0, n_ignored = 0;
    int n_chk_err = 0, n_other_err = 0;
    bit verbose = 0;
    function new(string name = "verdict_catcher");
      super.new(name);
    endfunction
    function action_e catch();
      string m;
      string who;
      m = get_message();
      while (m.len() > 0 && (m[0] == "\n" || m[0] == " ")) m = m.substr(1, m.len() - 1);
      who = get_client() == null ? "" : get_client().get_full_name();
      if (get_severity() == UVM_INFO || get_severity() == UVM_WARNING) begin
        if (str_has(m, "] MATCHED")) n_matched++;
        else if (str_has(m, "IGNORED EXPECTATION")) n_ignored++;
        return (verbose || get_severity() == UVM_WARNING) ? THROW : CAUGHT;
      end
      if (str_has(m, "did not MATCH")) n_mismatch++;
      if (str_has(who, "env.scoreboard") || str_has(who, "env.m_pwm_monitor0") ||
          str_has(get_id(), "env.scoreboard") || str_has(get_id(), "env.m_pwm_monitor0")) begin
        n_chk_err++;
        $display("CHECKER_REPORT cycle=%0d sev=%s id=%s msg=%s", cur_cycle,
                 get_severity() == UVM_FATAL ? "FATAL" : "ERROR", get_id(), m);
      end else begin
        n_other_err++;
        $display("HARNESS_REPORT cycle=%0d id=%s client=%s msg=%s", cur_cycle, get_id(), who, m);
      end
      return THROW;
    endfunction
    static function bit str_has(string s, string sub);
      for (int i = 0; i + sub.len() <= s.len(); i++)
        if (s.substr(i, i + sub.len() - 1) == sub) return 1;
      return 0;
    endfunction
  endclass

  // ------------------------------------------------------------------------------------------
  // Environment: plays the role of pwm_env (monitor 0 + scoreboard + connection).
  class replay_env extends uvm_env;
    `uvm_component_utils(replay_env)
    pwm_env_cfg    cfg;
    pwm_scoreboard scoreboard;
    pwm_monitor    m_pwm_monitor0;
    item_logger    logger;
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      // as dv_base_env::build_phase
      scoreboard = pwm_scoreboard::type_id::create("scoreboard", this);
      scoreboard.cfg = cfg;
      scoreboard.cov = null;
      // as pwm_env::build_phase (channel 0 only)
      m_pwm_monitor0 = pwm_monitor::type_id::create("m_pwm_monitor0", this);
      uvm_config_db#(pwm_monitor_cfg)::set(this, "m_pwm_monitor0", "cfg", cfg.m_pwm_monitor_cfg[0]);
      cfg.m_pwm_monitor_cfg[0].ok_to_end_delay_ns = 2000;
      logger = item_logger::type_id::create("logger", this);
    endfunction
    function void connect_phase(uvm_phase phase);
      super.connect_phase(phase);
      // as pwm_env::connect_phase
      if (cfg.en_scb) m_pwm_monitor0.analysis_port.connect(scoreboard.item_fifo[0].analysis_export);
      m_pwm_monitor0.analysis_port.connect(logger.analysis_export);
    endfunction
  endclass

  // ------------------------------------------------------------------------------------------
  // Trace storage
  int unsigned h_clk_div, h_dc_resn, h_en, h_invert, h_phase_delay, h_blink_en, h_htbt_en;
  int unsigned h_dc_a, h_dc_b, h_blink_x, h_blink_y, n_lines, pre_wmask;
  bit tr_cntr_en[$], tr_start[$], tr_pwm[$];
  int unsigned tr_wmask[$];

  task automatic read_trace(string path);
    int fd, r;
    int unsigned a, b, c, d;
    fd = $fopen(path, "r");
    if (fd == 0) begin
      $display("REPLAY_ERROR cannot open %s", path);
      $finish;
    end
    r = $fscanf(fd, "%d %d %d %d %d %d %d %d %d %d %d %d %d\n", h_clk_div, h_dc_resn, h_en,
                h_invert, h_phase_delay, h_blink_en, h_htbt_en, h_dc_a, h_dc_b, h_blink_x,
                h_blink_y, n_lines, pre_wmask);
    if (r != 13) begin
      $display("REPLAY_ERROR bad header (%0d fields)", r);
      $finish;
    end
    for (int i = 0; i < n_lines; i++) begin
      r = $fscanf(fd, "%d %d %d %d\n", a, b, c, d);
      if (r != 4) begin
        $display("REPLAY_ERROR bad line %0d", i);
        $finish;
      end
      tr_cntr_en.push_back(a[0]); tr_start.push_back(b[0]); tr_pwm.push_back(c[0]);
      tr_wmask.push_back(d);
    end
    $fclose(fd);
  endtask

  pwm_env_cfg     env_cfg;
  replay_env      env;
  verdict_catcher catcher;
  int             cur_cycle = -1;
  bit             finished = 0;
  bit             start_driving = 0;

  initial begin
    wait (start_driving);
    drive_trace();
  end

  // Scoreboard-side register writes, in the same way the pwm_base_vseq tasks perform them
  // (monitor cfg fields are updated exactly where set_ch_invert / set_cfg_reg update them).
  // csr_utils_pkg::csr_update (master csr_utils_pkg.sv:137, earlgrey :135) returns without any bus
  // access when !csr.needs_update(), i.e. when every field's desired value (set by the vseq) equals
  // its mirrored value (reset value, or the last scoreboard-predicted write). The vseqs use
  // csr_update for CFG, DUTY_CYCLE, BLINK_PARAM, PWM_PARAM and csr_wr (always written) for INVERT and
  // PWM_EN. +replay_force_writes disables the skip rule.
  bit force_writes = 1'b0;
  int n_skipped_writes = 0;
  string skipped_regs = "";

  task automatic csr_update_like(uvm_reg csr, uvm_reg_data_t value);
    string rn = pwm_reg_block::type_name();
    if (force_writes) begin
      env.scoreboard.tl_write(rn, csr.get_address(), value);
      return;
    end
    csr.set(value);
    if (!csr.needs_update()) begin
      n_skipped_writes++;
      skipped_regs = {skipped_regs, (skipped_regs == "") ? "" : ",", csr.get_name()};
      $display("WRITE_SKIPPED cycle=%0d reg=%s value=0x%0h (equals mirrored value; csr_update skips it)",
               cur_cycle, csr.get_name(), value);
      return;
    end
    env.scoreboard.tl_write(rn, csr.get_address(), csr.get());
  endtask

  task automatic do_writes(int unsigned wmask);
    pwm_reg_block ral = env_cfg.ral;
    string rn = pwm_reg_block::type_name();
    if (wmask[0]) csr_update_like(ral.duty_cycle[0], {h_dc_b[15:0], h_dc_a[15:0]});
    if (wmask[1]) csr_update_like(ral.blink_param[0], {h_blink_y[15:0], h_blink_x[15:0]});
    if (wmask[2]) begin
      uvm_reg_data_t v = 0;
      v = v | (uvm_reg_data_t'(h_phase_delay[15:0]) << ral.pwm_param[0].phase_delay.get_lsb_pos());
      v = v | (uvm_reg_data_t'(h_htbt_en[0]) << ral.pwm_param[0].htbt_en.get_lsb_pos());
      v = v | (uvm_reg_data_t'(h_blink_en[0]) << ral.pwm_param[0].blink_en.get_lsb_pos());
      csr_update_like(ral.pwm_param[0], v);
    end
    if (wmask[3]) begin  // set_ch_invert: csr_wr then monitor cfg
      env.scoreboard.tl_write(rn, ral.invert[0].get_address(), h_invert[0]);
      env_cfg.m_pwm_monitor_cfg[0].invert = h_invert[0];
    end
    if (wmask[4]) begin  // set_ch_enables: csr_wr
      env.scoreboard.tl_write(rn, ral.pwm_en[0].get_address(), h_en[0]);
`ifdef REPLAY_EG
      env_cfg.m_pwm_monitor_cfg[0].active = h_en[0];  // eg: monitor active follows PWM_EN
`endif
    end
    if (wmask[5]) begin  // set_cfg_reg(ClkDiv, DcResn, CntrEn=1): csr_update
      uvm_reg_data_t v = 0;
`ifndef REPLAY_EG
      // master set_cfg_reg: monitor cfg updated before the CSR write
      env_cfg.m_pwm_monitor_cfg[0].resolution = h_dc_resn;
      env_cfg.m_pwm_monitor_cfg[0].clk_div = h_clk_div;
      env_cfg.m_pwm_monitor_cfg[0].active = 1'b1;
`endif
      v = v | (uvm_reg_data_t'(h_clk_div) << ral.cfg.clk_div.get_lsb_pos());
      v = v | (uvm_reg_data_t'(h_dc_resn[3:0]) << ral.cfg.dc_resn.get_lsb_pos());
      v = v | (uvm_reg_data_t'(1) << ral.cfg.cntr_en.get_lsb_pos());
      csr_update_like(ral.cfg, v);
`ifdef REPLAY_EG
      env_cfg.m_pwm_monitor_cfg[0].resolution = h_dc_resn;  // eg set_cfg_reg: after the CSR write
`endif
    end
  endtask

  task automatic drive_trace();
    wait (reset_done);
    repeat (PostResetIdle) @(posedge clk);
    #1;
    pwm = n_lines > 0 ? tr_pwm[0] : 1'b0;
    start_cntr = 1'b0;
    if (pre_wmask != 0) do_writes(pre_wmask);
    for (int i = 0; i < n_lines; i++) begin
      @(posedge clk);
      #1;  // just after the rising edge that starts cycle i
      cur_cycle = i;
      env.logger.cyc = i;
      if (tr_wmask[i] != 0) do_writes(tr_wmask[i]);
      start_cntr = tr_start[i];
      pwm = tr_pwm[i];
    end
    // let the clocking block sample the last line and the monitor/scoreboard process it
    @(posedge clk);
    #1;
    finished = 1;
    end_of_replay();
  endtask

  function automatic void end_of_replay();
    // End-of-test checks the real flow would perform in check_phase (uncompared monitor items).
`ifdef REPLAY_EG
    if ($test$plusargs("replay_debug"))
      $display("REPLAY_DBG isp=%0d isc=%0d int_dc=%0h cfg=%p", env.scoreboard.ignore_start_pulse[0],
               env.scoreboard.ignore_state_change[0], env.scoreboard.int_dc[0], env.scoreboard.channel_cfg);
`endif
    env.scoreboard.check_phase(uvm_check_phase::get());
    $finish;
  endfunction

  final begin
    int n_items;
    string v;
    n_items = item_logger::n_items;
    if (catcher == null) v = "HARNESS_ERROR";
    else if (catcher.n_chk_err > 0) v = "REJECT";
    else if (catcher.n_other_err > 0 || !finished) v = "HARNESS_ERROR";
    else v = "ACCEPT";
    $display("REPLAY_MODE legacy_reset=%0d force_writes=%0d skipped=%s", legacy_reset, force_writes,
             skipped_regs == "" ? "-" : skipped_regs);
    $display("VERDICT %s n_items=%0d n_compared=%0d n_matched=%0d n_ignored=%0d n_checker_err=%0d n_harness_err=%0d last_cycle=%0d completed=%0d n_skipped_writes=%0d",
             v, n_items,
             catcher == null ? 0 : catcher.n_matched + catcher.n_mismatch,
             catcher == null ? 0 : catcher.n_matched, catcher == null ? 0 : catcher.n_ignored,
             catcher == null ? 0 : catcher.n_chk_err, catcher == null ? 0 : catcher.n_other_err,
             cur_cycle, finished, n_skipped_writes);
  end

  // ------------------------------------------------------------------------------------------
  class replay_test extends uvm_test;
    `uvm_component_utils(replay_test)
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      env_cfg = pwm_env_cfg::type_id::create("cfg");
      env_cfg.initialize();
      env_cfg.en_cov = 0;
      env_cfg.clk_rst_vif = clk_rst_if;
      env_cfg.clk_rst_core_vif = clk_rst_if;
      env = replay_env::type_id::create("env", this);
      env.cfg = env_cfg;
    endfunction
    function void end_of_elaboration_phase(uvm_phase phase);
      // The scoreboard's per-item MATCHED / ignore messages are UVM_MEDIUM (master) or UVM_HIGH (eg);
      // raise its verbosity so the catcher can count them (verbosity does not affect checking).
      env.scoreboard.set_report_verbosity_level(UVM_HIGH);
      if ($test$plusargs("replay_debug")) env.set_report_verbosity_level_hier(UVM_HIGH);
    endfunction
    task run_phase(uvm_phase phase);
      phase.raise_objection(this);
      // The trace is driven by a module-level process (Verilator 5.050 did not propagate writes
      // to module signals made from a module task called out of class context into interface
      // ports); here we just start it and wait.
      start_driving = 1'b1;
      wait (finished);
      phase.drop_objection(this);
    endtask
  endclass

  initial if ($test$plusargs("replay_debug")) begin
    for (int t = 0; t < 30; t++) begin
      #10;
      $display("DBG t=%0t rst_n=%b crif=%b pwmif=%b start=%b pwm=%b mon=%0d el=%0d act=%0d",
               $time, rst_n, clk_rst_if.rst_n, pwm_if.rst_n, start_cntr, pwm_if.pwm,
               0, 0,
               env == null ? -1 : env_cfg.m_pwm_monitor_cfg[0].active);
    end
  end

  string trace_path;
  initial begin
    if (!$value$plusargs("trace=%s", trace_path)) begin
      $display("REPLAY_ERROR missing +trace=<file>");
      $finish;
    end
    read_trace(trace_path);
    force_writes = $test$plusargs("replay_force_writes");
    catcher = new();
    catcher.verbose = $test$plusargs("replay_verbose");
    uvm_report_cb::add(null, catcher);
    uvm_config_db#(virtual pwm_if)::set(null, "*.env.m_pwm_monitor0*", "vif", pwm_if);
    run_test("replay_test");
  end
endmodule
