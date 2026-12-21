// Controls layered on the ORIGINAL uvm_tb_cross_bar classes via the UVM factory and a report catcher.
// Nothing under src/ is modified. The checker classes (bus_monitor, bus2cross_bar_monitor,
// cross_bar_layering, env_scoreboard, cross_bar_seq_item, bus_seq_item) are used as-is.
package instr_pkg;
  import uvm_pkg::*;
  `include "uvm_macros.svh"
  import bus_agent_pkg::*;
  import cross_bar_agent_pkg::*;
  import cross_bar_vseqs_pkg::*;
  import env_pkg::*;
  import test_pkg::*;

  string sb_verdict = "none";
  string sb_summary = "";
  int n_verif_err = 0, n_miscmp = 0;

  // Passive: records the scoreboard's own verdict line; always THROWs (message printed unchanged).
  class verdict_catcher extends uvm_report_catcher;
    function new(string name = "verdict_catcher"); super.new(name); endfunction
    function action_e catch();
      string id = get_id();
      if (id == "** UVM TEST PASSED **") begin sb_verdict = "PASSED"; sb_summary = get_message(); end
      if (id == "!! UVM TEST FAILED !!") begin sb_verdict = "FAILED"; sb_summary = get_message(); end
      if (id == "cross_bar" && get_message() == "Verification ERROR!") n_verif_err++;
      if (id == "MISCMP") n_miscmp++;
      return THROW;
    endfunction
  endclass

  // Directed master stimulus: +NTR=n, +TR<k>=<master>,<cmd 0=R 1=W>,<addr hex>,<wdata hex>,<gap cycles before issue>
  // Requests of one master are issued in list order; the two masters run concurrently.
  class list_vseq extends cross_bar_base_vseq;
    `uvm_object_utils(list_vseq)
    function new(string name = ""); super.new(name); endfunction
    task issue(int m);
      int n, mm, c, gap; bit [31:0] a, d; string s;
      if (!$value$plusargs("NTR=%d", n)) n = 0;
      for (int k = 0; k < n; k++) begin
        if (!$value$plusargs($sformatf("TR%0d=%%s", k), s)) continue;
        void'($sscanf(s, "%d,%d,%h,%h,%d", mm, c, a, d, gap));
        if (mm != m) continue;
        #(gap * 8);
        begin
          req_t req = req_t::type_id::create("req");
          req.master = m; req.addr = a; req.wdata = d;
          req.operation = c ? bus_seq_item::WRITE : bus_seq_item::READ;
          send[m].req.do_copy(req);
          send[m].start(mseqr[m]);
        end
      end
    endtask
    task body();
      fork
        issue(0);
        issue(1);
      join
    endtask
  endclass

  // Race-free replacement driver (+DRV=nba). The original bus_driver drives the interface with blocking
  // assignments right after @(posedge clk), racing the DUT's always_ff and the posedge-sampling master
  // monitor; the outcome then depends on simulator process order. This driver applies every change with
  // a nonblocking assignment at the posedge, so the DUT and the original monitors see stable values.
  // Master side: req/addr/cmd/wdata held until a posedge where ack was high; read waits for resp.
  // Slave side: ack +ACKD cycles after req is first seen (default 0 = the cycle after; -1 = random 0..2;
  // -2 = zero-wait: ack in the first cycle of req), one cycle long;
  // for reads resp is asserted +RESPD cycles after the ack cycle (default 1 = next cycle; -1 = random 1..3), one cycle long,
  // with rdata = 32'hD0000000 | slave<<24 | running count. Gap/latency are fixed so a run is deterministic.
  class nba_driver extends bus_driver;
    `uvm_component_utils(nba_driver)
    int ackd, respd, cnt;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      bus_seq_item req;
      if (!$value$plusargs("ACKD=%d", ackd)) ackd = 0;
      if (!$value$plusargs("RESPD=%d", respd)) respd = 1;
      if (driver_mode == SEND) begin vif.req <= 0; vif.addr <= 0; vif.cmd <= 0; vif.wdata <= 0; end
      else begin vif.ack <= 0; vif.resp <= 0; vif.rdata <= 0; end
      @(posedge vif.clk);
      forever begin
        seq_item_port.get_next_item(req);
        case (req.operation)
          bus_seq_item::READ, bus_seq_item::WRITE : nba_master(req);
          bus_seq_item::ACK   : nba_slave(req);
          default : @(posedge vif.clk);
        endcase
        seq_item_port.item_done();
      end
    endtask
    task nba_master(bus_seq_item req);
      bit w = (req.operation == bus_seq_item::WRITE);
      vif.req <= 1; vif.addr <= req.addr; vif.cmd <= w; vif.wdata <= w ? req.wdata : 0;
      do @(posedge vif.clk); while (vif.ack !== 1'b1);
      vif.req <= 0; vif.addr <= 0; vif.cmd <= 0; vif.wdata <= 0;
      if (!w) begin
        while (vif.resp !== 1'b1) @(posedge vif.clk);
        req.rdata = vif.rdata;
      end
    endtask
    task nba_slave(bus_seq_item req);
      if (ackd == -2) begin
        // zero-wait slave: ack in the same cycle the request appears (combinational-style accept)
        #1; wait (vif.req === 1'b1);
        vif.ack = 1;
      end else begin
        do @(posedge vif.clk); while (vif.req !== 1'b1);
        repeat (ackd < 0 ? $urandom_range(2, 0) : ackd) @(posedge vif.clk);
        vif.ack <= 1;
      end
      @(posedge vif.clk);
      vif.ack <= 0;
      if (vif.cmd !== 1'b1) begin
        repeat ((respd < 0 ? $urandom_range(3, 1) : respd) - 1) @(posedge vif.clk);
        vif.resp <= 1; vif.rdata <= 32'hD0000000 | ((get_parent().get_name() == "sagt[1]") << 24) | cnt; cnt++;
        @(posedge vif.clk);
        vif.resp <= 0; vif.rdata <= 0;
      end
    endtask
  endclass

  // Wrapper test: +SEQ=list|write|read|multi|arb|any(default: base random)  +REP=n  +ARB=1 (scoreboard ARBITRAGE mode)
  // The run_phase mirrors the original tests. (+DRV=nba is applied in tb_instr_top for every test.)
  class instr_test extends base_test;
    `uvm_component_utils(instr_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      string seq;
      if (!$value$plusargs("SEQ=%s", seq)) seq = "list";
      case (seq)
        "list":  cross_bar_base_vseq::type_id::set_type_override(list_vseq::get_type());
        "write": cross_bar_base_vseq::type_id::set_type_override(cross_bar_write::get_type());
        "read":  cross_bar_base_vseq::type_id::set_type_override(cross_bar_read::get_type());
        "multi": cross_bar_base_vseq::type_id::set_type_override(cross_bar_multi_tr::get_type());
        "arb":   cross_bar_base_vseq::type_id::set_type_override(cross_bar_arbitrage::get_type());
        default: ;
      endcase
      $display("CONFIG seq=%s", seq);
      super.build_phase(phase);
    endfunction
    task run_phase(uvm_phase phase);
      int rep;
      super.run_phase(phase);
      if (!$value$plusargs("REP=%d", rep)) rep = 1;
      if ($test$plusargs("ARB")) scrb_cfg.test_name = ARBITRAGE;
      phase.raise_objection(this);
      repeat (rep) vseq.start(null);
      phase.drop_objection(this);
    endtask
  endclass
endpackage
