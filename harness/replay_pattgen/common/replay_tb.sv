// Ground-truth replay testbench for OpenTitan PATTGEN, channel 0.
//
// Runs the ORIGINAL pattgen_agent (pattgen_monitor, pattgen_item, pattgen_agent_cfg, pattgen_driver)
// and the ORIGINAL pattgen_scoreboard, under the real UVM library, on an externally supplied
// per-cycle trace. The testbench plays the roles of dv/tb.sv, pattgen_env and pattgen_base_vseq.
//
// 1. Input file (+trace=<path>, written by replay.py from the canonical trace format)
//      line 1:  prediv len reps data(hex) polarity inact_pcl inact_pda n n_actions flags
//      n lines: pcl pda
//      n_actions lines: line code      (sorted; line -1 = before line 0)
//    Each action is one statement group of pattgen_base_vseq, placed individually by replay.py.
//    Actions of one line execute in file order; replay.py writes them in the statement order of
//    the sequence of the version being replayed. Codes:
//      0 IE     write INTR_ENABLE = all ones          7 EN   write CTRL with enable_ch0 = 1
//      1 SIZE   write SIZE                            8 RD1  read INTR_STATE, done_ch0 = 1
//      2 PREDIV write PREDIV_CH0                      9 CD1  cfg.channel_done = 2'b01
//      3 DATA0  write DATA_CH0_0                     10 CLR  write INTR_STATE = 1 (W1C)
//      4 DATA1  write DATA_CH0_1                     11 DIS  write CTRL with enable_ch0 = 0
//      5 CTRL   write CTRL (polarity, inactive       12 CD0  cfg.channel_done = 2'b00
//               levels, enable 0)                    13 RD0  read INTR_STATE returning 0
//      6 AGENT  update_pattgen_agent_cfg (cfg.polarity[0], cfg.length[0])
//    flags bit 0: AGENT also sets cfg.chk_prediv[0] = 1 and cfg.div[0] = 2 * (prediv + 1)
//    (no block-level sequence sets chk_prediv). The last pin line is the end of test.
//
// 2. Pin driving (binding description: harness/replay_pattgen/SAMPLING.md)
//    pcl_tx_o[0] and pda_tx_o[0] are flops written with nonblocking assignments at posedge clk
//    from the trace, as pattgen_chan's pcl_o / pda_o are, and reach pattgen_if through the same
//    four continuous assignments as dv/tb.sv:60-63. Line i is driven at the rising edge that
//    starts cycle i and held for the cycle. Before line 0 both pins are 0 (the reset value of the
//    RTL flops). Channel 1 pins are 0.
//
// 3. Actions of line i are executed 1 ns after the rising edge that starts cycle i, i.e. after
//    the monitor has processed the pin values of line i.
`timescale 1ns/1ps

module replay_tb;
  import uvm_pkg::*;
  import dv_utils_pkg::*;
  import pattgen_agent_pkg::*;
  import pattgen_env_pkg::*;
  import pattgen_ral_pkg::*;
  `include "uvm_macros.svh"

  localparam int ResetCycles = 4;
  localparam int PostResetIdle = 4;  // >= 2 so that the scoreboard's reset handling has finished

  logic clk = 1'b0;
  logic rst_n = 1'b0;

  always #5 clk = ~clk;

  initial begin
    rst_n = 1'b0;
    repeat (ResetCycles) @(posedge clk);
    #1 rst_n = 1'b1;
  end

  // Stand-ins for the DUT outputs (dv/tb.sv:20-21).
  logic [NUM_PATTGEN_CHANNELS-1:0] pda_tx_o = '0;
  logic [NUM_PATTGEN_CHANNELS-1:0] pcl_tx_o = '0;

  clk_rst_if clk_rst_if (.clk(clk), .rst_n(rst_n));
  pattgen_if #(NUM_PATTGEN_CHANNELS) pattgen_if ();

  // verbatim from dv/tb.sv:60-63
  assign pattgen_if.rst_ni   = rst_n;
  assign pattgen_if.clk_i    = clk;
  assign pattgen_if.pda_tx   = pda_tx_o;
  assign pattgen_if.pcl_tx   = pcl_tx_o;

  // ------------------------------------------------------------------------------------------
  // Trace storage
  int unsigned h_prediv, h_len, h_reps, h_polarity, h_inact_pcl, h_inact_pda;
  logic [63:0] h_data;
  int unsigned n_lines, n_actions, h_flags;
  bit tr_pcl[$], tr_pda[$];
  int act_line[$], act_code[$];
  int act_ptr = 0;

  task automatic read_trace(string path);
    int fd, r;
    int unsigned a, b;
    int l, c;
    fd = $fopen(path, "r");
    if (fd == 0) begin
      $display("REPLAY_ERROR cannot open %s", path);
      $finish;
    end
    r = $fscanf(fd, "%d %d %d %h %d %d %d %d %d %d\n", h_prediv, h_len, h_reps, h_data, h_polarity,
                h_inact_pcl, h_inact_pda, n_lines, n_actions, h_flags);
    if (r != 10) begin
      $display("REPLAY_ERROR bad header (%0d fields)", r);
      $finish;
    end
    for (int i = 0; i < n_lines; i++) begin
      r = $fscanf(fd, "%d %d\n", a, b);
      if (r != 2) begin
        $display("REPLAY_ERROR bad line %0d", i);
        $finish;
      end
      tr_pcl.push_back(a[0]); tr_pda.push_back(b[0]);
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
  // Pin driver: the two flops. `line_drv` is the index of the line driven at the next edge.
  bit driving = 1'b0;
  bit drv_pda_first = 1'b0;
  int line_drv = 0;
  int line_now = -1;   // index of the line currently on the pins
  always @(posedge clk) begin
    if (driving && line_drv < n_lines) begin
      if (!drv_pda_first) begin
        pcl_tx_o[0] <= tr_pcl[line_drv];
        pda_tx_o[0] <= tr_pda[line_drv];
      end else begin  // +drv_pda_first: same flops, opposite statement order (SAMPLING.md Section 3)
        pda_tx_o[0] <= tr_pda[line_drv];
        pcl_tx_o[0] <= tr_pcl[line_drv];
      end
      line_now    <= line_drv;
      line_drv    <= line_drv + 1;
    end
  end

  // ------------------------------------------------------------------------------------------
  // Item observer: an additional subscriber on the monitor's channel-0 analysis port. It does not
  // affect checking.
  class item_logger extends uvm_subscriber #(pattgen_item);
    `uvm_component_utils(item_logger)
    static int n_items = 0;
    int cyc = -1;
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
    function void write(pattgen_item t);
      string bits = "";
      foreach (t.data_q[i]) bits = {bits, t.data_q[i] ? "1" : "0"};
      $display("ITEM idx=%0d cycle=%0d n_bits=%0d bits=%s", n_items, cyc, t.data_q.size(), bits);
      n_items++;
    endfunction
  endclass

  // Observes every report. It never changes severity or action; INFO messages are hidden from the
  // log unless +replay_verbose. Records the origin of each error/fatal and counts the scoreboard's
  // per-item decisions from the scoreboard's own messages (pattgen_scoreboard.sv "item match!",
  // "item mismatch!", "drop exp_item").
  class verdict_catcher extends uvm_report_catcher;
    int n_matched = 0, n_mismatch = 0, n_dropped = 0;
    int n_chk_err = 0, n_other_err = 0;
    bit verbose = 0;
    function new(string name = "verdict_catcher");
      super.new(name);
    endfunction
    function action_e catch();
      string m;
      string who;
      string oneline;
      m = get_message();
      while (m.len() > 0 && (m[0] == "\n" || m[0] == " ")) m = m.substr(1, m.len() - 1);
      who = get_client() == null ? "" : get_client().get_full_name();
      if (get_severity() == UVM_INFO || get_severity() == UVM_WARNING) begin
        if (str_has(who, "env.scoreboard") && str_has(m, "item match!")) n_matched++;
        // generate_exp_items, error_injected branch: "scb: drop exp_item for channel"
        if (str_has(who, "env.scoreboard") && str_has(m, "drop exp_item")) n_dropped++;
        return (verbose || get_severity() == UVM_WARNING) ? THROW : CAUGHT;
      end
      if (str_has(who, "env.scoreboard") && str_has(m, "item mismatch!")) n_mismatch++;
      oneline = m;
      foreach (oneline[i]) if (oneline[i] == "\n") oneline[i] = " ";
      if (str_has(who, "env.scoreboard") || str_has(who, "env.m_pattgen_agent") ||
          str_has(get_id(), "env.scoreboard") || str_has(get_id(), "env.m_pattgen_agent")) begin
        n_chk_err++;
        $display("CHECKER_REPORT cycle=%0d sev=%s id=%s file=%s:%0d msg=%s", cur_cycle,
                 get_severity() == UVM_FATAL ? "FATAL" : "ERROR", get_id(), basename(get_fname()),
                 get_line(), oneline);
      end else begin
        n_other_err++;
        $display("HARNESS_REPORT cycle=%0d id=%s client=%s msg=%s", cur_cycle, get_id(), who,
                 oneline);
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
  // Environment: plays the role of pattgen_env (dv/env/pattgen_env.sv) and of dv_base_env.
  class replay_env extends uvm_env;
    `uvm_component_utils(replay_env)
    pattgen_env_cfg    cfg;
    pattgen_scoreboard scoreboard;
    pattgen_agent      m_pattgen_agent;
    item_logger        logger;
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      // as dv_base_env::build_phase
      scoreboard = pattgen_scoreboard::type_id::create("scoreboard", this);
      scoreboard.cfg = cfg;
      scoreboard.cov = null;
      // as pattgen_env::build_phase
      m_pattgen_agent = pattgen_agent::type_id::create("m_pattgen_agent", this);
      uvm_config_db#(pattgen_agent_cfg)::set(this, "m_pattgen_agent*", "cfg",
                                             cfg.m_pattgen_agent_cfg);
      cfg.m_pattgen_agent_cfg.en_cov = cfg.en_cov;
      logger = item_logger::type_id::create("logger", this);
    endfunction
    function void connect_phase(uvm_phase phase);
      super.connect_phase(phase);
      // as pattgen_env::connect_phase
      if (cfg.en_scb) begin
        for (uint i = 0; i < NUM_PATTGEN_CHANNELS; i++) begin
          m_pattgen_agent.monitor.item_port[i].connect(scoreboard.item_fifo[i].analysis_export);
        end
      end
      m_pattgen_agent.monitor.item_port[0].connect(logger.analysis_export);
    endfunction
  endclass

  pattgen_env_cfg env_cfg;
  replay_env      env;
  verdict_catcher catcher;
  int             cur_cycle = -1;
  bit             finished = 0;
  bit             start_driving = 0;

  // ------------------------------------------------------------------------------------------
  // Register accesses and agent-cfg updates, as pattgen_base_vseq performs them.
  function automatic uvm_reg_data_t ctrl_value(bit enable);
    pattgen_reg_block ral = env_cfg.ral;
    uvm_reg_data_t v = 0;
    v = v | (uvm_reg_data_t'(enable) << ral.ctrl.enable_ch0.get_lsb_pos());
    v = v | (uvm_reg_data_t'(h_polarity[0]) << ral.ctrl.polarity_ch0.get_lsb_pos());
    v = v | (uvm_reg_data_t'(h_inact_pcl[0]) << ral.ctrl.inactive_level_pcl_ch0.get_lsb_pos());
    v = v | (uvm_reg_data_t'(h_inact_pda[0]) << ral.ctrl.inactive_level_pda_ch0.get_lsb_pos());
    return v;
  endfunction

  // pattgen_base_vseq::update_pattgen_agent_cfg (master :457-466, earlgrey :388-397)
  function automatic void update_pattgen_agent_cfg();
    env_cfg.m_pattgen_agent_cfg.polarity[0] = h_polarity[0];
    env_cfg.m_pattgen_agent_cfg.length[0]   = (h_len + 1) * (h_reps + 1);
    if (h_flags[0]) begin  // not done by any regression sequence
      env_cfg.m_pattgen_agent_cfg.div[0]        = 2 * (h_prediv + 1);
      env_cfg.m_pattgen_agent_cfg.chk_prediv[0] = 1'b1;
    end
  endfunction

  task automatic do_action(int code);
    pattgen_reg_block ral = env_cfg.ral;
    string rn = pattgen_reg_block::type_name();
    uvm_reg_data_t done_bit = uvm_reg_data_t'(1) << ral.intr_state.done_ch0.get_lsb_pos();
    case (code)
      0: env.scoreboard.tl_write(rn, ral.intr_enable.get_address(), '1);
      1: begin
        uvm_reg_data_t size_v = 0;
        size_v = size_v | (uvm_reg_data_t'(h_len[5:0]) << ral.size.len_ch0.get_lsb_pos());
        size_v = size_v | (uvm_reg_data_t'(h_reps[9:0]) << ral.size.reps_ch0.get_lsb_pos());
        env.scoreboard.tl_write(rn, ral.size.get_address(), size_v);
      end
      2: env.scoreboard.tl_write(rn, ral.prediv_ch0.get_address(), h_prediv);
      3: env.scoreboard.tl_write(rn, ral.data_ch0[0].get_address(), h_data[31:0]);
      4: env.scoreboard.tl_write(rn, ral.data_ch0[1].get_address(), h_data[63:32]);
      5: env.scoreboard.tl_write(rn, ral.ctrl.get_address(), ctrl_value(1'b0));
      6: update_pattgen_agent_cfg();
      7: env.scoreboard.tl_write(rn, ral.ctrl.get_address(), ctrl_value(1'b1));
      8: env.scoreboard.tl_read(rn, ral.intr_state.get_address(), done_bit);
      9: env_cfg.m_pattgen_agent_cfg.channel_done = 2'b01;
      10: env.scoreboard.tl_write(rn, ral.intr_state.get_address(), done_bit);
      11: env.scoreboard.tl_write(rn, ral.ctrl.get_address(), ctrl_value(1'b0));
      12: env_cfg.m_pattgen_agent_cfg.channel_done = 2'b00;
      13: env.scoreboard.tl_read(rn, ral.intr_state.get_address(), 32'h0);
      default: begin
        $display("REPLAY_ERROR unknown action code %0d", code);
        $finish;
      end
    endcase
  endtask

  task automatic do_actions_of(int line);
    while (act_ptr < act_line.size() && act_line[act_ptr] == line) begin
      do_action(act_code[act_ptr]);
      act_ptr++;
    end
  endtask

  initial begin
    wait (start_driving);
    drive_trace();
  end

  task automatic drive_trace();
    wait (rst_n === 1'b1);
    repeat (PostResetIdle) @(posedge clk);
    #1;
    do_actions_of(-1);
    driving = 1'b1;
    for (int i = 0; i < n_lines; i++) begin
      @(posedge clk);
      #1;  // 1 ns into cycle i; the pins carry line i
      if (line_now != i) begin
        $display("REPLAY_ERROR driver/sequencer misaligned: pins carry line %0d in cycle %0d",
                 line_now, i);
        $finish;
      end
      cur_cycle = i;
      env.logger.cyc = i;
      do_actions_of(i);
    end
    // The cycle of the last line completes; one further edge lets pending zero-delay activity of
    // the monitor and the scoreboard settle. The pins keep the last line's values.
    @(posedge clk);
    #1;
    finished = 1;
    end_of_replay();
  endtask

  function automatic void end_of_replay();
    // End-of-test checks of the real flow: pattgen_scoreboard::check_phase
    // (DV_EOT_PRINT_Q_CONTENTS on exp_item_q, DV_EOT_PRINT_TLM_FIFO_CONTENTS on item_fifo).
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
    $display("VERDICT %s n_items=%0d n_compared=%0d n_matched=%0d n_ignored=%0d n_checker_err=%0d n_harness_err=%0d last_cycle=%0d completed=%0d",
             v, n_items,
             catcher == null ? 0 : catcher.n_matched + catcher.n_mismatch,
             catcher == null ? 0 : catcher.n_matched, catcher == null ? 0 : catcher.n_dropped,
             catcher == null ? 0 : catcher.n_chk_err, catcher == null ? 0 : catcher.n_other_err,
             cur_cycle, finished);
  end

  // ------------------------------------------------------------------------------------------
  class replay_test extends uvm_test;
    `uvm_component_utils(replay_test)
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      env_cfg = pattgen_env_cfg::type_id::create("cfg");
      env_cfg.initialize();
      env_cfg.en_cov = 0;
      env_cfg.clk_rst_vif = clk_rst_if;
      // env_cfg.intr_vif stays null: it is dereferenced only when cfg.en_cov = 1
      // pattgen_base_vseq::pre_start: cfg.m_pattgen_agent_cfg.en_monitor = cfg.en_scb (= 1)
      env_cfg.m_pattgen_agent_cfg.en_monitor = env_cfg.en_scb;
      env = replay_env::type_id::create("env", this);
      env.cfg = env_cfg;
    endfunction
    function void end_of_elaboration_phase(uvm_phase phase);
      // The scoreboard's "item match!" message is UVM_DEBUG; raise its verbosity so that the
      // catcher can count compares. Verbosity does not affect checking.
      env.scoreboard.set_report_verbosity_level(UVM_DEBUG);
      if ($test$plusargs("replay_debug")) env.set_report_verbosity_level_hier(UVM_DEBUG);
    endfunction
    task run_phase(uvm_phase phase);
      phase.raise_objection(this);
      start_driving = 1'b1;
      wait (finished);
      phase.drop_objection(this);
    endtask
  endclass

  string trace_path;
  initial begin
    if (!$value$plusargs("trace=%s", trace_path)) begin
      $display("REPLAY_ERROR missing +trace=<file>");
      $finish;
    end
    read_trace(trace_path);
    drv_pda_first = $test$plusargs("drv_pda_first");
    catcher = new();
    catcher.verbose = $test$plusargs("replay_verbose");
    uvm_report_cb::add(null, catcher);
    // as dv/tb.sv:76
    uvm_config_db#(virtual pattgen_if)::set(null, "*.env.m_pattgen_agent*", "vif", pattgen_if);
    run_test("replay_test");
  end
endmodule
