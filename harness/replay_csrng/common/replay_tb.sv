// Ground-truth replay testbench for OpenTitan CSRNG, scenario v1 (hardware application
// interface 0, CSRNG enabled throughout).
//
// Runs the ORIGINAL csrng_agent (csrng_monitor, csrng_item, two push_pull_agents), the ORIGINAL
// entropy push_pull_agent, the ORIGINAL csrng_scoreboard and csrng_env_cfg and the ORIGINAL AES
// reference model (DPI, aes.c) under the real UVM library, on an externally supplied per-cycle
// trace. The testbench plays the roles of dv/tb.sv, csrng_env, csrng_base_vseq / csrng_cmds_vseq
// and of the DUT. What is verbatim, patched and stubbed: README.md Sections 2 and 3.
//
// 1. Input file (+trace=<path>, written by replay.py from the canonical trace)
//      line 1:   n_lines n_actions fips_force_en fips_force reseed_interval(hex) lc_hw_debug_en inst
//      n lines:  rv rr bus(hex) ack sts gv gr gf er ea ef arb gb_bus(hex) es_bits(hex)
//      n_actions lines: line code      (sorted by line; line -1 = before line 0)
//    Action codes (statement order of csrng_base_vseq::csrng_init, master :53-62, earlgrey :56-65):
//      0 REGWEN      csr_wr(ral.regwen, 1)
//      1 FIPS_FORCE  csr_wr(ral.fips_force, fips_force << inst)
//      2 CTRL        csr_update(ral.ctrl): enable, sw_app_enable, read_int_state = MuBi4True,
//                    fips_force_enable from the header; skipped if equal to the mirror
//      3 ISRE_REGWEN csr_wr(ral.int_state_read_enable_regwen, 1)
//      4 ISRE        csr_update(ral.int_state_read_enable) with the reset value: always skipped
//      5 RESEED_INT  csr_wr(ral.reseed_interval, value)   (not part of csrng_init; only issued
//                    when the header value differs from the reset value: scn_oob[2])
//
// 2. Pins (binding description: SETTLED.md Section 2)
//    Line i is on the pins during clock cycle i. Default (+drive_mid absent = edge mode): every pin
//    is written by a nonblocking assignment at the rising edge that starts cycle i, as DUT flops
//    and the clocking-block drives of the agents are. +drive_mid: written at the falling edge
//    inside cycle i. In both modes every monitor samples line i through its clocking block at
//    the rising edge that ENDS cycle i.
//
// 3. Actions of line i execute 1 ns after the rising edge that ends cycle i (after the monitors
//    and the scoreboard have processed line i); with +act_before, 1 ns before that edge.
//
// 4. Model mode (+ops=<path>): no trace. The operations of the file are applied to the real
//    scoreboard's CTR_DRBG functions (instance 0) and the predicted blocks are printed. Used by
//    replay.py to concretise tags and to label real data (README.md Section 6).
//
// 5. Liveness (README.md Section 7): static readers of the clocking-block signals, probe
//    processes behind the monitors' own virtual-interface handles, item counters.
`timescale 1ns/1ps

module replay_tb;
  import uvm_pkg::*;
  import dv_utils_pkg::*;
  import csrng_pkg::*;
  import csrng_agent_pkg::*;
  import push_pull_agent_pkg::*;
  import csrng_env_pkg::*;
  import csrng_ral_pkg::*;
  import prim_mubi_pkg::*;
  `include "uvm_macros.svh"
  import "DPI-C" function void replay_set_arb_idx(int v);
  import "DPI-C" function int  replay_get_reads();

  localparam int ResetCycles   = 4;
  localparam int PostResetIdle = 4;
`ifdef REPLAY_EG
  localparam int NumHwApps = csrng_env_pkg::NUM_HW_APPS;
  localparam int CmdW      = csrng_pkg::CSRNG_CMD_WIDTH;
`else
  localparam int NumHwApps = 2;   // csrng_reg_pkg::NumApps - 1 (dv/tb.sv:27)
  localparam int CmdW      = csrng_pkg::CmdBusWidth;
`endif
  localparam int GbW = csrng_pkg::FIPS_GENBITS_BUS_WIDTH;
  localparam int EsW = entropy_src_pkg::FIPS_CSRNG_BUS_WIDTH;

  // ------------------------------------------------------------------------------------------
  // Clock and reset. Start-up as in the real bench: rst_n is high when the run phase starts,
  // dv_base_vseq::apply_reset asserts it afterwards, the clock runs, reset is released
  // synchronously. dv_base_scoreboard::monitor_reset therefore sees the falling edge (not a low
  // level at time 0) and the csrng monitors see the rising edge they wait for.
  logic clk = 1'b0;
  logic rst_n = 1'b1;
  bit   clk_running = 1'b0;
  bit   reset_done = 1'b0;
  always begin
    wait (clk_running);
    #5 clk = ~clk;
  end
  initial begin
    #1 rst_n = 1'b0;
    #1 clk_running = 1'b1;
    repeat (ResetCycles) @(posedge clk);
    #1 rst_n = 1'b1;
    reset_done = 1'b1;
  end

  // ------------------------------------------------------------------------------------------
  // Interfaces, as dv/tb.sv (master :51-59, earlgrey :30-41). edn_disable and entropy_src_disable
  // are never set in scenario v1, so the two derived resets equal rst_n.
  clk_rst_if clk_rst_if (.clk(clk), .rst_n(rst_n));
  pins_if #(NUM_MAX_INTERRUPTS) intr_if ();
  csrng_if csrng_if0 (.clk(clk), .rst_n(rst_n));
  csrng_if csrng_if1 (.clk(clk), .rst_n(rst_n));
  push_pull_if #(.HostDataWidth(entropy_src_pkg::FIPS_CSRNG_BUS_WIDTH)) entropy_src_if (.clk(clk), .rst_n(rst_n));
  csrng_cov_if cov_if (.clk_i(clk));
  csrng_assert_if assert_if ();
  csrng_agents_if agents_if ();
  csrng_path_if path_if (.csrng_cmd_i('0));

  // DUT stand-in: csrng_cmd_o[0] and entropy_src_hw_if_o.
  csrng_rsp_t rsp0 = '0;
  logic       es_req = 1'b0;
  assign csrng_if0.cmd_rsp = rsp0;   // dv/tb.sv master :100, earlgrey :80
  assign csrng_if1.cmd_rsp = '0;     // instance 1 idle
  assign entropy_src_if.req = es_req; // dv/tb.sv master :81

  // Static readers of every clocking-block signal a monitor reads (SETTLED.md Section 6: Verilator
  // 5.050 can drop the update of a clocking-block input whose only readers are class code behind
  // a virtual interface; the monitor then reads a constant). These blocks read the same sampled
  // variables the monitors read, count clocking events and handshakes, and hash the sampled data;
  // replay.py compares counts and hashes with the trace. +define+REPLAY_NO_STATIC_CB removes them
  // (experiment only).
  function automatic bit [31:0] mix(bit [31:0] h, bit [31:0] x);
    return h * 32'd1000003 + x;
  endfunction
  function automatic bit [31:0] fold(bit [415:0] v);
    bit [31:0] r = '0;
    for (int k = 0; k < 13; k++) r ^= v[32 * k +: 32];
    return r;
  endfunction
`ifndef REPLAY_NO_STATIC_CB
  int n_scb_cmd = 0, n_scb_gb = 0, n_scb_if = 0, n_scb_es = 0;
  int n_shs_cmd = 0, n_shs_gb = 0, n_shs_es = 0, n_sack = 0, n_sgv = 0;
  bit [31:0] h_cmd = '0, h_gb = '0, h_es = '0, h_gv = '0, h_sts = '0;
  bit gv_prev = 1'b0;
  always @(csrng_if0.cmd_push_if.mon_cb) begin
    n_scb_cmd++;
    if (csrng_if0.cmd_push_if.mon_cb.valid && csrng_if0.cmd_push_if.mon_cb.ready) begin
      n_shs_cmd++;
      h_cmd = mix(h_cmd, fold(416'(csrng_if0.cmd_push_if.mon_cb.h_data)));
    end
  end
  always @(csrng_if0.genbits_push_if.mon_cb) begin
    n_scb_gb++;
    if (csrng_if0.genbits_push_if.mon_cb.valid && csrng_if0.genbits_push_if.mon_cb.ready) begin
      n_shs_gb++;
      h_gb = mix(h_gb, fold(416'(csrng_if0.genbits_push_if.mon_cb.h_data)));
    end
  end
  always @(csrng_if0.mon_cb) begin
    n_scb_if++;
    if (csrng_if0.mon_cb.cmd_rsp.csrng_rsp_ack) n_sack++;
    if (csrng_if0.mon_cb.cmd_rsp.genbits_valid && !gv_prev) begin
      n_sgv++;
      h_gv = mix(h_gv, fold(416'({csrng_if0.mon_cb.cmd_rsp.genbits_fips, csrng_if0.mon_cb.cmd_rsp.genbits_bus})));
    end
    gv_prev = csrng_if0.mon_cb.cmd_rsp.genbits_valid;
    h_sts = mix(h_sts, 32'(csrng_if0.mon_cb.cmd_rsp.csrng_rsp_sts));
  end
  always @(entropy_src_if.mon_cb) begin
    n_scb_es++;
    if (entropy_src_if.mon_cb.req && entropy_src_if.mon_cb.ack) begin
      n_shs_es++;
      h_es = mix(h_es, fold(416'(entropy_src_if.mon_cb.d_data)));
    end
  end
  int n_scb1 = 0;
  always @(csrng_if1.cmd_push_if.mon_cb)     if (csrng_if1.cmd_push_if.mon_cb.valid || csrng_if1.cmd_push_if.mon_cb.ready) n_scb1++;
  always @(csrng_if1.genbits_push_if.mon_cb) if (csrng_if1.genbits_push_if.mon_cb.valid) n_scb1++;
  always @(csrng_if1.mon_cb)                 if (csrng_if1.mon_cb.cmd_rsp.csrng_rsp_ack) n_scb1++;
`else
  int n_scb_cmd = -1, n_scb_gb = -1, n_scb_if = -1, n_scb_es = -1;
  int n_shs_cmd = -1, n_shs_gb = -1, n_shs_es = -1, n_sack = -1, n_sgv = -1;
  bit [31:0] h_cmd = '0, h_gb = '0, h_es = '0, h_gv = '0, h_sts = '0;
`endif

  // ------------------------------------------------------------------------------------------
  bit fatal_seen = 1'b0;   // set by the report catcher at the first uvm_fatal

  // Trace storage
  int unsigned n_lines, n_actions, h_ffe, h_ff, h_lc, h_inst;
  logic [31:0] h_rsi;
  bit          t_rv[$], t_rr[$], t_ack[$], t_gv[$], t_gr[$], t_gf[$], t_er[$], t_ea[$], t_ef[$];
  bit [31:0]   t_bus[$];
  bit [2:0]    t_sts[$];
  bit [1:0]    t_arb[$];
  bit [127:0]  t_gb[$];
  bit [383:0]  t_es[$];
  int          act_line[$], act_code[$];
  int          act_ptr = 0;

  task automatic read_trace(string path);
    int fd, r;
    int unsigned a[12];
    logic [31:0] bus;
    logic [127:0] gb;
    logic [383:0] es;
    int l, c;
    fd = $fopen(path, "r");
    if (fd == 0) begin
      $display("REPLAY_ERROR cannot open %s", path);
      $finish;
    end
    r = $fscanf(fd, "%d %d %d %d %h %d %d\n", n_lines, n_actions, h_ffe, h_ff, h_rsi, h_lc, h_inst);
    if (r != 7) begin
      $display("REPLAY_ERROR bad header (%0d fields)", r);
      $finish;
    end
    for (int i = 0; i < n_lines; i++) begin
      r = $fscanf(fd, "%d %d %h %d %d %d %d %d %d %d %d %d %h %h\n", a[0], a[1], bus, a[2], a[3], a[4],
                  a[5], a[6], a[7], a[8], a[9], a[10], gb, es);
      if (r != 14) begin
        $display("REPLAY_ERROR bad line %0d (%0d fields)", i, r);
        $finish;
      end
      t_rv.push_back(a[0][0]); t_rr.push_back(a[1][0]); t_bus.push_back(bus); t_ack.push_back(a[2][0]);
      t_sts.push_back(a[3][2:0]); t_gv.push_back(a[4][0]); t_gr.push_back(a[5][0]); t_gf.push_back(a[6][0]);
      t_er.push_back(a[7][0]); t_ea.push_back(a[8][0]); t_ef.push_back(a[9][0]); t_arb.push_back(a[10][1:0]);
      t_gb.push_back(gb); t_es.push_back(es);
    end
    for (int i = 0; i < n_actions; i++) begin
      r = $fscanf(fd, "%d %d\n", l, c);
      if (r != 2 || (i > 0 && l < act_line[i-1])) begin
        $display("REPLAY_ERROR bad action %0d", i);
        $finish;
      end
      act_line.push_back(l); act_code.push_back(c);
    end
    $fclose(fd);
  endtask

  // ------------------------------------------------------------------------------------------
  // Pin driver. line_drv = index of the next line to put on the pins.
  bit driving = 1'b0;
  bit drive_mid = 1'b0;
  bit arb_same = 1'b0;
  int line_drv = 0;
  int line_now = -1;
  // Testbench-side handshake counts, from the values it put on the pins (liveness reference).
  int n_pin_cmd = 0, n_pin_gb = 0, n_pin_es = 0, n_pin_edges = 0;

  always @(clk) begin
    if (driving && line_drv < n_lines && (clk === (drive_mid ? 1'b0 : 1'b1))) begin
      // requester side: the variables the push_pull drivers write (push_pull_driver_lib.sv)
      csrng_if0.cmd_push_if.valid_int     <= t_rv[line_drv];
      csrng_if0.cmd_push_if.h_data_int    <= CmdW'(t_bus[line_drv]);
      csrng_if0.genbits_push_if.ready_int <= t_gr[line_drv];
      // DUT side
      rsp0.csrng_req_ready <= t_rr[line_drv];
      rsp0.csrng_rsp_ack   <= t_ack[line_drv];
      rsp0.csrng_rsp_sts   <= csrng_cmd_sts_e'(t_sts[line_drv]);
      rsp0.genbits_valid   <= t_gv[line_drv];
      rsp0.genbits_fips    <= t_gf[line_drv];
      rsp0.genbits_bus     <= t_gb[line_drv];
      es_req               <= t_er[line_drv];
      // entropy source side: the variables the pull device driver writes
      entropy_src_if.ack_int    <= t_ea[line_drv];
      entropy_src_if.d_data_int <= {t_ef[line_drv], t_es[line_drv]};
      if (t_rv[line_drv] && t_rr[line_drv]) n_pin_cmd++;
      if (t_gv[line_drv] && t_gr[line_drv]) n_pin_gb++;
      if (t_er[line_drv] && t_ea[line_drv]) n_pin_es++;
      line_now <= line_drv;
      line_drv <= line_drv + 1;
    end
  end
  always @(posedge clk) if (rst_n === 1'b1) n_pin_edges++;

  // tb.dut.u_csrng_core.cmd_arb_idx_q as uvm_hdl_read returns it at the rising edge that ends
  // line i: the register value of line i + 1 (the scoreboard reads after the flops have been
  // updated; SETTLED.md Section 5). Published at the falling edge inside cycle i, so that no
  // testbench process writes the value in the time step in which the scoreboard reads it.
  // +arb_same publishes the value of line i instead.
  always @(negedge clk) begin
    if (driving) begin
      int i;
      i = drive_mid ? line_drv : line_now;
      if (i >= 0 && i < n_lines)
        replay_set_arb_idx(int'((arb_same || i + 1 >= n_lines) ? t_arb[i] : t_arb[i + 1]));
    end
  end

  // ------------------------------------------------------------------------------------------
  // Observers: additional subscribers on the monitors' analysis ports. They do not affect checking.
  class item_logger extends uvm_subscriber #(csrng_item);
    `uvm_component_utils(item_logger)
    int n_items = 0;
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
    function void write(csrng_item t);
      string w = "";
      string d = "";
      string f = "";
      foreach (t.genbits_q[i]) begin
        if (i > 0) w = {w, ","};
        w = {w, $sformatf("%032x", t.genbits_q[i])};
      end
      foreach (t.fips_q[i]) f = {f, t.fips_q[i] ? "1" : "0"};
      foreach (t.cmd_data_q[i]) begin
        if (i > 0) d = {d, ","};
        d = {d, $sformatf("%08x", t.cmd_data_q[i])};
      end
      if (fatal_seen) return;
      $display("ITEM idx=%0d cycle=%0d acmd=%0d clen=%0d flags=%0d glen=%0d status=%0d n_words=%0d fips=%s words=%s data=%s",
               n_items, cur_cycle, t.acmd, t.clen, t.flags, t.glen, t.status, t.genbits_q.size(),
               f == "" ? "-" : f, w == "" ? "-" : w, d == "" ? "-" : d);
      n_items++;
    endfunction
  endclass

  class pp_counter #(int W = 32) extends uvm_subscriber #(push_pull_item #(.HostDataWidth(W)));
    int n = 0;
    string tag = "";
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
    function void write(push_pull_item #(.HostDataWidth(W)) t);
      if (fatal_seen) return;
      n++;
      if (tag != "") $display("%s idx=%0d cycle=%0d", tag, n - 1, cur_cycle);
    endfunction
  endclass

  // Observes every report; never changes severity or action. INFO messages are hidden unless
  // +replay_verbose. Scoreboard model messages (UVM_MEDIUM) are echoed with the cycle.
  class verdict_catcher extends uvm_report_catcher;
    int n_chk_err = 0, n_sva_err = 0, n_other_err = 0;
    bit verbose = 0;
    function new(string name = "verdict_catcher");
      super.new(name);
    endfunction
    function action_e catch();
      string m, who, oneline;
      m = get_message();
      while (m.len() > 0 && (m[0] == "\n" || m[0] == " ")) m = m.substr(1, m.len() - 1);
      who = get_client() == null ? "" : get_client().get_full_name();
      oneline = m;
      foreach (oneline[i]) if (oneline[i] == "\n") oneline[i] = " ";
      if (fatal_seen) begin
        // The simulator used here ends the simulation at the end of the time step in which $finish is called;
        // an event-driven simulator ends it at the uvm_fatal. Nothing after the first fatal is
        // part of the run (SETTLED.md Section 7).
        if (get_severity() != UVM_INFO && get_severity() != UVM_WARNING)
          $display("POST_FATAL_REPORT cycle=%0d id=%s file=%s:%0d msg=%s", cur_cycle, get_id(),
                   basename(get_fname()), get_line(), oneline);
        return CAUGHT;
      end
      if (get_severity() == UVM_INFO || get_severity() == UVM_WARNING) begin
        if (str_has(who, "env.scoreboard") && (str_has(m, " of app ") || str_has(m, "entropy") ||
                                               str_has(m, "clearing")))
          $display("MODEL cycle=%0d msg=%s", cur_cycle, oneline);
        // UVM warns once per volatile RAL field whose mirror is read (uvm_reg_field.svh:1310);
        // the real bench prints the same warnings. Hidden unless +replay_verbose.
        if (get_id() == "UVM/FLD/GET_MIRRORED_VAL/VOL") return verbose ? THROW : CAUGHT;
        return (verbose || get_severity() == UVM_WARNING) ? THROW : CAUGHT;
      end
      if (get_id() == "ASSERT FAILED") begin
        n_sva_err++;
        $display("SVA_REPORT cycle=%0d file=%s:%0d msg=%s", cur_cycle, basename(get_fname()), get_line(),
                 oneline);
        return CAUGHT;  // L2 is reported separately; it is not a verdict of monitor or scoreboard
      end
      if (str_has(who, "env.scoreboard") || str_has(who, "env.m_edn_agent") ||
          str_has(who, "env.m_entropy_src_agent") || str_has(get_id(), "env.scoreboard") ||
          str_has(get_id(), "env.m_edn_agent") || str_has(get_id(), "env.m_entropy_src_agent")) begin
        n_chk_err++;
        $display("CHECKER_REPORT cycle=%0d sev=%s id=%s file=%s:%0d msg=%s", cur_cycle,
                 get_severity() == UVM_FATAL ? "FATAL" : "ERROR", get_id(), basename(get_fname()),
                 get_line(), oneline);
        if (get_severity() == UVM_FATAL) begin
          fatal_seen = 1;
          cov_if.frozen = 1;
        end
      end else begin
        n_other_err++;
        $display("HARNESS_REPORT cycle=%0d id=%s client=%s msg=%s", cur_cycle, get_id(), who, oneline);
        if (get_severity() == UVM_FATAL) begin
          fatal_seen = 1;
          cov_if.frozen = 1;
        end
      end
      return THROW;
    endfunction
    static function bit str_has(string s, string sub);
      for (int i = 0; i + sub.len() <= s.len(); i++)
        if (s.substr(i, i + sub.len() - 1) == sub) return 1;
      return 0;
    endfunction
    static function string basename(string s);
      int k = -1;
      foreach (s[i]) if (s[i] == "/") k = i;
      return s.substr(k + 1, s.len() - 1);
    endfunction
  endclass

  // ------------------------------------------------------------------------------------------
  // Environment: the create / config_db / connect statements of csrng_env (master
  // dv/env/csrng_env.sv:21-86, earlgrey :22-98) and of dv_base_env for the scoreboard.
  class replay_env extends uvm_env;
    `uvm_component_utils(replay_env)
    csrng_env_cfg    cfg;
    csrng_scoreboard scoreboard;
    csrng_agent      m_edn_agent[$];
    push_pull_agent#(.HostDataWidth(entropy_src_pkg::FIPS_CSRNG_BUS_WIDTH)) m_entropy_src_agent;
    item_logger        logger;
    pp_counter #(CmdW) cnt_cmd;
    pp_counter #(GbW)  cnt_gb;
    pp_counter #(EsW)  cnt_es;
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      uvm_config_db#(csrng_env_cfg)::set(this, "*", "cfg", cfg);
      // as dv_base_env::build_phase
      scoreboard = csrng_scoreboard::type_id::create("scoreboard", this);
      scoreboard.cfg = cfg;
      scoreboard.cov = null;
      // as csrng_env::build_phase
      m_entropy_src_agent = push_pull_agent#(.HostDataWidth(entropy_src_pkg::FIPS_CSRNG_BUS_WIDTH))
                            ::type_id::create("m_entropy_src_agent", this);
      uvm_config_db#(push_pull_agent_cfg#(.HostDataWidth(entropy_src_pkg::FIPS_CSRNG_BUS_WIDTH)))
          ::set(this, "m_entropy_src_agent*", "cfg", cfg.m_entropy_src_agent_cfg);
      cfg.m_entropy_src_agent_cfg.agent_type = push_pull_agent_pkg::PullAgent;
      cfg.m_entropy_src_agent_cfg.if_mode    = dv_utils_pkg::Device;
      cfg.m_entropy_src_agent_cfg.en_cov     = cfg.en_cov;
      for (int i = 0; i < NumHwApps; i++) begin
        string edn_agent_name = $sformatf("m_edn_agent[%0d]", i);
        csrng_agent edn_agent = csrng_agent::type_id::create(edn_agent_name, this);
        m_edn_agent.push_back(edn_agent);
        cfg.m_edn_agent_cfg[i].if_mode = dv_utils_pkg::Host;
        cfg.m_edn_agent_cfg[i].en_cov  = cfg.en_cov;
        uvm_config_db#(csrng_agent_cfg)::set(this, $sformatf("%0s*", edn_agent_name), "cfg",
                                             cfg.m_edn_agent_cfg[i]);
      end
      logger  = item_logger::type_id::create("logger", this);
      cnt_cmd = new("cnt_cmd", this);
      cnt_gb  = new("cnt_gb", this);
      cnt_es  = new("cnt_es", this);
      cnt_es.tag = "SEED";
    endfunction
    function void end_of_elaboration_phase(uvm_phase phase);
      // The agents stay active (a passive push_pull_agent dereferences a null sequencer) and the
      // drivers idle: no default device sequence answers genbits or entropy requests.
      cfg.m_entropy_src_agent_cfg.start_default_device_seq = 0;
      foreach (cfg.m_edn_agent_cfg[i])
        cfg.m_edn_agent_cfg[i].m_genbits_push_agent_cfg.start_default_device_seq = 0;
    endfunction
    function void connect_phase(uvm_phase phase);
      super.connect_phase(phase);
      // as csrng_env::connect_phase
      if (cfg.en_scb) begin
        m_entropy_src_agent.monitor.analysis_port.connect(scoreboard.entropy_src_fifo.analysis_export);
        for (int i = 0; i < NumHwApps; i++) begin
          m_edn_agent[i].monitor.analysis_port.connect(scoreboard.csrng_cmd_fifo[i].analysis_export);
        end
      end
      // observers
      m_edn_agent[0].monitor.analysis_port.connect(logger.analysis_export);
      m_edn_agent[0].m_cmd_push_agent.monitor.analysis_port.connect(cnt_cmd.analysis_export);
      m_edn_agent[0].m_genbits_push_agent.monitor.analysis_port.connect(cnt_gb.analysis_export);
      m_entropy_src_agent.monitor.analysis_port.connect(cnt_es.analysis_export);
    endfunction
  endclass

  string          trace_path, ops_path;
  csrng_env_cfg   env_cfg;
  replay_env      env;
  verdict_catcher catcher;
  int             cur_cycle = -1;
  bit             finished = 0;
  bit             start_driving = 0;
  bit             act_before = 0;
  bit             model_mode = 0;
  int             n_skipped_writes = 0;
  string          skipped = "";

  // ------------------------------------------------------------------------------------------
  // Monitor liveness probes: processes that wait on the SAME expression each monitor waits on
  // (its own cfg.vif handle, its own clocking block) and count the clocking events delivered and
  // the handshakes visible in the sampled values.
  int n_cb_cmd = 0, n_cb_gb = 0, n_cb_if = 0, n_cb_es = 0;
  int n_hs_cmd = 0, n_hs_gb = 0, n_hs_es = 0, n_gv_rise = 0, n_ack_seen = 0;
  task automatic liveness_probes();
`ifndef REPLAY_NO_PROBES   // +define+REPLAY_NO_PROBES: clocking-hazard experiment only (README Section 7)
    fork
      forever begin
        @(env.m_edn_agent[0].m_cmd_push_agent.monitor.cfg.vif.mon_cb);
        n_cb_cmd++;
        if (env.m_edn_agent[0].m_cmd_push_agent.monitor.cfg.vif.mon_cb.ready &&
            env.m_edn_agent[0].m_cmd_push_agent.monitor.cfg.vif.mon_cb.valid) n_hs_cmd++;
      end
      forever begin
        @(env.m_edn_agent[0].m_genbits_push_agent.monitor.cfg.vif.mon_cb);
        n_cb_gb++;
        if (env.m_edn_agent[0].m_genbits_push_agent.monitor.cfg.vif.mon_cb.ready &&
            env.m_edn_agent[0].m_genbits_push_agent.monitor.cfg.vif.mon_cb.valid) n_hs_gb++;
      end
      forever begin
        @(env.m_edn_agent[0].monitor.cfg.vif.mon_cb);
        n_cb_if++;
        if (env.m_edn_agent[0].monitor.cfg.vif.mon_cb.cmd_rsp.csrng_rsp_ack) n_ack_seen++;
      end
      forever begin
        @(posedge env.m_edn_agent[0].monitor.cfg.vif.mon_cb.cmd_rsp.genbits_valid);
        n_gv_rise++;
      end
      forever begin
        @(env.m_entropy_src_agent.monitor.cfg.vif.mon_cb);
        n_cb_es++;
        if (env.m_entropy_src_agent.monitor.cfg.vif.mon_cb.req &&
            env.m_entropy_src_agent.monitor.cfg.vif.mon_cb.ack) n_hs_es++;
      end
    join_none
`endif
  endtask

  // ------------------------------------------------------------------------------------------
  // Register accesses of csrng_base_vseq::csrng_init.
  function automatic uvm_reg_data_t ctrl_value();
    csrng_reg_block ral = env_cfg.ral;
    uvm_reg_data_t v = 0;
    v = v | (uvm_reg_data_t'(MuBi4True) << ral.ctrl.enable.get_lsb_pos());
    v = v | (uvm_reg_data_t'(MuBi4True) << ral.ctrl.sw_app_enable.get_lsb_pos());
    v = v | (uvm_reg_data_t'(MuBi4True) << ral.ctrl.read_int_state.get_lsb_pos());
    v = v | (uvm_reg_data_t'(h_ffe[0] ? MuBi4True : MuBi4False) << ral.ctrl.fips_force_enable.get_lsb_pos());
    return v;
  endfunction

  task automatic update_or_skip(string rn, uvm_reg r, uvm_reg_data_t v, string name);
    // csr_update issues the write only if the desired value differs from the mirror
    // (csr_utils_pkg::csr_update -> uvm_reg::needs_update).
    if (r.get_mirrored_value() == v) begin
      n_skipped_writes++;
      skipped = {skipped, skipped == "" ? "" : ",", name};
    end else begin
      env.scoreboard.tl_write(rn, r.get_address(), v);
    end
  endtask

  task automatic do_action(int code);
    csrng_reg_block ral = env_cfg.ral;
    string rn = csrng_reg_block::type_name();
    case (code)
      0: env.scoreboard.tl_write(rn, ral.regwen.get_address(), 32'h1);
      1: env.scoreboard.tl_write(rn, ral.fips_force.get_address(), (32'(h_ff[0]) << h_inst));
      2: update_or_skip(rn, ral.ctrl, ctrl_value(), "ctrl");
      3: env.scoreboard.tl_write(rn, ral.int_state_read_enable_regwen.get_address(), 32'h1);
      4: update_or_skip(rn, ral.int_state_read_enable, ral.int_state_read_enable.get_reset(), "isre");
      5: env.scoreboard.tl_write(rn, ral.reseed_interval.get_address(), h_rsi);
      default: begin
        $display("REPLAY_ERROR unknown action code %0d", code);
        $finish;
      end
    endcase
    $display("ACTION cycle=%0d code=%0d", cur_cycle, code);
  endtask

  task automatic do_actions_of(int line);
    while (act_ptr < act_line.size() && act_line[act_ptr] == line) begin
      do_action(act_code[act_ptr]);
      act_ptr++;
    end
  endtask

  // Sequencer. N_i = the falling clock edge inside cycle i. Line i is on the pins from the rising
  // edge E_i (edge mode) or from N_i (+drive_mid) and is sampled by the monitors at E_{i+1}.
  task automatic drive_trace();
    wait (reset_done);
    repeat (PostResetIdle) @(posedge clk);
    #1;
    do_actions_of(-1);
    @(negedge clk);
    #1 driving = 1'b1;
    for (int i = 0; i < n_lines; i++) begin
      @(negedge clk);          // N_i
      #1;
      if (line_now != i) begin
        $display("REPLAY_ERROR driver misaligned: pins carry line %0d in cycle %0d", line_now, i);
        $finish;
      end
      cur_cycle = i;
      if (act_before) do_actions_of(i);   // 4 ns before E_{i+1}
      #5;                                  // 1 ns after E_{i+1}: line i has been processed
      if (!act_before) do_actions_of(i);
    end
    finished = 1;
    end_of_replay();
  endtask

  function automatic void end_of_replay();
    // End-of-test check of the real flow: csrng_scoreboard::check_phase (master :440-443,
    // earlgrey :429-432; the body is super.check_phase and a TODO).
    env.scoreboard.check_phase(uvm_check_phase::get());
    $finish;
  endfunction

  // ------------------------------------------------------------------------------------------
  // Model mode: the real CTR_DRBG functions of the scoreboard and the real AES DPI model.
`ifdef REPLAY_EG
  `define REPLAY_GEN(glen_, clen_, add_) env.scoreboard.ctr_drbg_generate(0, glen_, add_)
`else
  `define REPLAY_GEN(glen_, clen_, add_) env.scoreboard.ctr_drbg_generate(0, glen_, clen_, add_)
`endif
  task automatic run_ops(string path);
    int fd, r, n_ops, n_blk, n_gen;
    string op;
    logic [383:0] a, b;
    int unsigned fips;
    fd = $fopen(path, "r");
    if (fd == 0) begin
      $display("REPLAY_ERROR cannot open %s", path);
      $finish;
    end
    r = $fscanf(fd, "%d %d\n", n_ops, n_blk);
    wait (reset_done);
    repeat (PostResetIdle) @(posedge clk);
    #1;
    n_gen = 0;
    for (int i = 0; i < n_ops; i++) begin
      r = $fscanf(fd, "%s %h %h %d\n", op, a, b, fips);
      if (r != 4) begin
        $display("REPLAY_ERROR bad op %0d", i);
        $finish;
      end
      case (op)
        "I": env.scoreboard.ctr_drbg_instantiate(0, a, b, fips[0]);
        "R": env.scoreboard.ctr_drbg_reseed(0, a, b, fips[0]);
        "U": env.scoreboard.ctr_drbg_update(0, a);
        "X": env.scoreboard.ctr_drbg_uninstantiate(0);
        "G": begin
          bit [11:0] glen = b[15:4];
          bit [3:0]  clen = b[3:0];
          bit [11:0] glen_x = (glen > n_blk) ? glen : 12'(n_blk);
          bit [255:0] key_s = env_cfg.key[0];
          bit [127:0] v_s = env_cfg.v[0];
          bit [31:0]  rc_s = env_cfg.reseed_counter[0];
          // The first n_blk blocks of the counter stream of this request: generated with a
          // lengthened request on a saved state, which is then restored. Block k < glen of the
          // lengthened request is block k of the real request (same key, same counter values).
          `REPLAY_GEN(glen_x, clen, a);
          for (int k = 0; k < n_blk; k++)
            $display("BLK %0d %0d %032x", n_gen, k, env.scoreboard.prd_genbits_q[0][k]);
          env.scoreboard.prd_genbits_q[0].delete();
          env_cfg.key[0] = key_s; env_cfg.v[0] = v_s; env_cfg.reseed_counter[0] = rc_s;
          `REPLAY_GEN(glen, clen, a);
          env.scoreboard.prd_genbits_q[0].delete();
          n_gen++;
        end
        default: begin
          $display("REPLAY_ERROR unknown op %s", op);
          $finish;
        end
      endcase
    end
    $fclose(fd);
    $display("MODEL_STATE key=%064x v=%032x rc=%0d status=%0d compliance=%0d", env_cfg.key[0], env_cfg.v[0],
             env_cfg.reseed_counter[0], env_cfg.status[0], env_cfg.compliance[0]);
    $display("MODEL_DONE n_ops=%0d n_gen=%0d", n_ops, n_gen);
    finished = 1;
    $finish;
  endtask

  initial begin
    wait (start_driving);
    if (model_mode) run_ops(ops_path);
    else drive_trace();
  end

  int n_clk_edges = 0;
  always @(posedge clk) n_clk_edges++;

  final begin
    $display("REPLAY_MODE drive_mid=%0d act_before=%0d arb_same=%0d skipped=%s static_cb=%0d",
             drive_mid, act_before, arb_same, skipped == "" ? "-" : skipped, n_scb_cmd >= 0);
    if (catcher != null && env != null)
      $display("COUNTERS finished=%0d last_cycle=%0d n_chk_err=%0d n_sva_err=%0d n_harness_err=%0d n_items=%0d n_status_ok=%0d n_words_ok=%0d n_seeds_scb=%0d n_seeds_other=%0d hdl_reads=%0d n_skipped_writes=%0d n_clk_edges=%0d cb_cmd=%0d cb_gb=%0d cb_if=%0d cb_es=%0d scb_cmd=%0d scb_gb=%0d scb_if=%0d scb_es=%0d mon_cmd=%0d mon_gb=%0d mon_es=%0d hs_cmd=%0d hs_gb=%0d hs_es=%0d pin_cmd=%0d pin_gb=%0d pin_es=%0d gv_rise=%0d ack_seen=%0d shs_cmd=%0d shs_gb=%0d shs_es=%0d sack=%0d sgv=%0d h_cmd=%0d h_gb=%0d h_es=%0d h_gv=%0d h_sts=%0d",
               finished, cur_cycle, catcher.n_chk_err, catcher.n_sva_err, catcher.n_other_err,
               env.logger.n_items, cov_if.n_status_ok[0], cov_if.n_words_ok[0], cov_if.n_seeds[0],
               cov_if.n_seeds[1] + cov_if.n_seeds[2] + cov_if.n_seeds[3], replay_get_reads(),
               n_skipped_writes, n_clk_edges, n_cb_cmd, n_cb_gb, n_cb_if, n_cb_es, n_scb_cmd, n_scb_gb,
               n_scb_if, n_scb_es, env.cnt_cmd.n, env.cnt_gb.n, env.cnt_es.n, n_hs_cmd, n_hs_gb, n_hs_es,
               n_pin_cmd, n_pin_gb, n_pin_es, n_gv_rise, n_ack_seen, n_shs_cmd, n_shs_gb, n_shs_es, n_sack,
               n_sgv, h_cmd, h_gb, h_es, h_gv, h_sts);
    else $display("REPLAY_ERROR no environment");
  end

  // ------------------------------------------------------------------------------------------
  class replay_test extends uvm_test;
    `uvm_component_utils(replay_test)
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      env_cfg = csrng_env_cfg::type_id::create("cfg");
`ifndef REPLAY_EG
      // csrng_base_test::build_phase: number of hardware instances from dv/tb.sv:113
      env_cfg.set_num_hw_apps(NumHwApps);
`endif
      env_cfg.initialize();
      env_cfg.en_cov = 0;
      env_cfg.is_active = 1;
      env_cfg.clk_rst_vif = clk_rst_if;
      env_cfg.intr_vif = intr_if;
      // csrng_env_cfg.lc_hw_debug_en is a rand member (lc_hw_debug_en_pct); the scoreboard reads it
      // in collect_seeds. Static in a replay.
      env_cfg.lc_hw_debug_en = h_lc[0] ? lc_ctrl_pkg::On : lc_ctrl_pkg::Off;
      env_cfg.m_entropy_src_agent_cfg.is_active = 1;
      for (int i = 0; i < NumHwApps; i++) env_cfg.m_edn_agent_cfg[i].is_active = 1;
      env = replay_env::type_id::create("env", this);
      env.cfg = env_cfg;
    endfunction
    function void end_of_elaboration_phase(uvm_phase phase);
      if ($test$plusargs("replay_debug")) env.set_report_verbosity_level_hier(UVM_HIGH);
    endfunction
    task run_phase(uvm_phase phase);
      phase.raise_objection(this);
      liveness_probes();
      start_driving = 1'b1;
      wait (finished);
      phase.drop_objection(this);
    endtask
  endclass

  initial begin
    if ($value$plusargs("ops=%s", ops_path)) begin
      model_mode = 1;
      n_lines = 0;
    end else if ($value$plusargs("trace=%s", trace_path)) begin
      read_trace(trace_path);
    end else begin
      $display("REPLAY_ERROR missing +trace=<file> or +ops=<file>");
      $finish;
    end
    drive_mid  = $test$plusargs("drive_mid");
    act_before = $test$plusargs("act_before");
    arb_same   = $test$plusargs("arb_same");
    catcher = new();
    catcher.verbose = $test$plusargs("replay_verbose");
    uvm_report_cb::add(null, catcher);
    // as dv/tb.sv master :102-129
    uvm_config_db#(virtual csrng_if)::set(null, "*.env.m_edn_agent[0]*", "vif", csrng_if0);
    uvm_config_db#(virtual csrng_if)::set(null, "*.env.m_edn_agent[1]*", "vif", csrng_if1);
    uvm_config_db#(virtual push_pull_if#(.HostDataWidth(entropy_src_pkg::FIPS_CSRNG_BUS_WIDTH)))::
      set(null, "*.env.m_entropy_src_agent*", "vif", entropy_src_if);
    uvm_config_db#(virtual csrng_cov_if)::set(null, "*.env", "csrng_cov_if", cov_if);
    uvm_config_db#(virtual csrng_assert_if)::set(null, "*.env", "csrng_assert_vif", assert_if);
    run_test("replay_test");
  end
endmodule
