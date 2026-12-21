// Instrumentation + controls layered on the ORIGINAL simpleadder classes via the UVM factory.
// Nothing in targets/simpleadder/src is modified. Original classes are reused as-is;
// instrumented subclasses only log and then call super.
package instr_pkg;
  import uvm_pkg::*;
  import simpleadder_pkg::*;
  `include "uvm_macros.svh"

  int unsigned n_cmp, n_ok, n_fail;

  // Passive probe on an analysis port: records value of the handle at write() time.
  class probe_sub extends uvm_subscriber #(simpleadder_transaction);
    `uvm_component_utils(probe_sub)
    string tag;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void write(simpleadder_transaction t);
      $display("WRITE %s t=%0t id=%0d ina=%0d inb=%0d out=%0d", tag, $time, t.get_inst_id(), t.ina, t.inb, t.out);
    endfunction
  endclass

  // Original scoreboard + logging. compare() logs the exact handles/values used, then runs the original compare().
  class instr_sb extends simpleadder_scoreboard;
    `uvm_component_utils(instr_sb)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    virtual function void compare();
      n_cmp++;
      if (transaction_before.out == transaction_after.out) n_ok++; else n_fail++;
      $display("CMP n=%0d t=%0t before_id=%0d before_out=%0d after_id=%0d after_ina=%0d after_inb=%0d after_out=%0d qb=%0d qa=%0d",
               n_cmp, $time, transaction_before.get_inst_id(), transaction_before.out,
               transaction_after.get_inst_id(), transaction_after.ina, transaction_after.inb, transaction_after.out,
               before_fifo.used(), after_fifo.used());
      super.compare();
    endfunction
    function void report_phase(uvm_phase phase);
      $display("SBEND compares=%0d ok=%0d fail=%0d before_fifo_left=%0d after_fifo_left=%0d",
               n_cmp, n_ok, n_fail, before_fifo.used(), after_fifo.used());
    endfunction
  endclass

  // CONTROL: corrected scoreboard. Mismatch -> uvm_error; end-of-test accounting in check_phase.
  class fixed_sb extends instr_sb;
    `uvm_component_utils(fixed_sb)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    virtual function void compare();
      n_cmp++;
      if (transaction_before.out == transaction_after.out) begin n_ok++; `uvm_info("compare", "Test: OK!", UVM_LOW) end
      else begin n_fail++; `uvm_error("compare", $sformatf("Test: Fail! dut=%0d exp=%0d", transaction_before.out, transaction_after.out)) end
    endfunction
    function void check_phase(uvm_phase phase);
      if (before_fifo.used() != 0 || after_fifo.used() != 0)
        `uvm_error("eot", $sformatf("unmatched transactions at end of test: dut=%0d predicted=%0d", before_fifo.used(), after_fifo.used()))
      if (n_cmp == 0) `uvm_error("eot", "no comparisons performed")
    endfunction
  endclass

  // CONTROL: severity-only fix (the obvious patch for Finding A): uvm_error on mismatch, no end-of-test accounting.
  class sev_sb extends instr_sb;
    `uvm_component_utils(sev_sb)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    virtual function void compare();
      n_cmp++;
      if (transaction_before.out == transaction_after.out) begin n_ok++; `uvm_info("compare", "Test: OK!", UVM_LOW) end
      else begin n_fail++; `uvm_error("compare", "Test: Fail!") end
    endfunction
  endclass

  // CONTROL: monitor_after that allocates a fresh transaction per operation (otherwise identical code).
  class fixed_mon_after extends simpleadder_monitor_after;
    `uvm_component_utils(fixed_mon_after)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      integer counter_mon = 0, state = 0;
      sa_tx = simpleadder_transaction::type_id::create(.name("sa_tx"), .contxt(get_full_name()));
      forever begin
        @(posedge vif.sig_clock) begin
          if (vif.sig_en_i == 1'b1) begin
            state = 1;
            sa_tx = simpleadder_transaction::type_id::create(.name("sa_tx"), .contxt(get_full_name())); // <-- only change
            sa_tx.ina = 2'b00; sa_tx.inb = 2'b00; sa_tx.out = 3'b000;
          end
          if (state == 1) begin
            sa_tx.ina = sa_tx.ina << 1; sa_tx.inb = sa_tx.inb << 1;
            sa_tx.ina[0] = vif.sig_ina; sa_tx.inb[0] = vif.sig_inb;
            counter_mon = counter_mon + 1;
            if (counter_mon == 2) begin
              state = 0; counter_mon = 0;
              predictor(); sa_tx_cg = sa_tx; simpleadder_cg.sample();
              mon_ap_after.write(sa_tx);
            end
          end
        end
      end
    endtask
  endclass

  // CONTROL: monitor_before with fresh object per frame.
  class fixed_mon_before extends simpleadder_monitor_before;
    `uvm_component_utils(fixed_mon_before)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    task run_phase(uvm_phase phase);
      integer counter_mon = 0, state = 0;
      simpleadder_transaction sa_tx;
      sa_tx = simpleadder_transaction::type_id::create(.name("sa_tx"), .contxt(get_full_name()));
      forever begin
        @(posedge vif.sig_clock) begin
          if (vif.sig_en_o == 1'b1) state = 3;
          if (state == 3) begin
            sa_tx.out = sa_tx.out << 1; sa_tx.out[0] = vif.sig_out;
            counter_mon = counter_mon + 1;
            if (counter_mon == 3) begin
              state = 0; counter_mon = 0;
              mon_ap_before.write(sa_tx);
              sa_tx = simpleadder_transaction::type_id::create(.name("sa_tx"), .contxt(get_full_name())); // <-- only change
            end
          end
        end
      end
    endtask
  endclass

  class instr_env extends simpleadder_env;
    `uvm_component_utils(instr_env)
    probe_sub pb, pa;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      pb = probe_sub::type_id::create("pb", this); pb.tag = "before(dut)";
      pa = probe_sub::type_id::create("pa", this); pa.tag = "after(pred)";
    endfunction
    function void connect_phase(uvm_phase phase);
      super.connect_phase(phase);
      sa_agent.agent_ap_before.connect(pb.analysis_export);
      sa_agent.agent_ap_after.connect(pa.analysis_export);
    endfunction
  endclass

  // Directed sequence: all 16 operand pairs, REPS times, optional idle gap between ops.
  class exh_seq extends simpleadder_sequence;
    `uvm_object_utils(exh_seq)
    function new(string name = ""); super.new(name); endfunction
    task body();
      simpleadder_transaction t; int reps, gap;
      if (!$value$plusargs("REPS=%d", reps)) reps = 1;
      if (!$value$plusargs("GAP=%d", gap)) gap = 0;   // idle clock cycles inserted before each op
      repeat (reps) for (int a = 0; a < 4; a++) for (int b = 0; b < 4; b++) begin
        t = simpleadder_transaction::type_id::create(.name("sa_tx"), .contxt(get_full_name()));
        if (gap > 0) #(gap * 10);
        start_item(t);
        t.ina = a; t.inb = b;
        finish_item(t);
      end
    endtask
  endclass

  // Witness sequence: +NOPS=n +A<k>=.. +B<k>=..
  class list_seq extends simpleadder_sequence;
    `uvm_object_utils(list_seq)
    function new(string name = ""); super.new(name); endfunction
    task body();
      simpleadder_transaction t; int n, a, b;
      if (!$value$plusargs("NOPS=%d", n)) n = 0;
      for (int k = 0; k < n; k++) begin
        void'($value$plusargs($sformatf("A%0d=%%d", k), a)); void'($value$plusargs($sformatf("B%0d=%%d", k), b));
        t = simpleadder_transaction::type_id::create(.name("sa_tx"), .contxt(get_full_name()));
        start_item(t); t.ina = a; t.inb = b; finish_item(t);
      end
    endtask
  endclass

  // Wrapper test: selects variants by plusarg, then runs the ORIGINAL simpleadder_test body.
  //   +SB=orig|instr|fixed  +MON=orig|fixed  +SEQ=orig|exh
  class instr_test extends simpleadder_test;
    `uvm_component_utils(instr_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      string sb, mon, seq;
      if (!$value$plusargs("SB=%s", sb)) sb = "instr";
      if (!$value$plusargs("MON=%s", mon)) mon = "orig";
      if (!$value$plusargs("SEQ=%s", seq)) seq = "orig";
      simpleadder_env::type_id::set_type_override(instr_env::get_type());
      if (sb == "instr") simpleadder_scoreboard::type_id::set_type_override(instr_sb::get_type());
      if (sb == "fixed") simpleadder_scoreboard::type_id::set_type_override(fixed_sb::get_type());
      if (sb == "sev") simpleadder_scoreboard::type_id::set_type_override(sev_sb::get_type());
      if (mon == "fixed") begin
        simpleadder_monitor_after::type_id::set_type_override(fixed_mon_after::get_type());
        simpleadder_monitor_before::type_id::set_type_override(fixed_mon_before::get_type());
      end
      if (seq == "exh") simpleadder_sequence::type_id::set_type_override(exh_seq::get_type());
      if (seq == "list") simpleadder_sequence::type_id::set_type_override(list_seq::get_type());
      $display("CONFIG sb=%s mon=%s seq=%s", sb, mon, seq);
      super.build_phase(phase);
    endfunction
  endclass

  // Finding A unit replay: drive the scoreboard's compare() over all 4*4*8 = 128 (a,b,y) combos.
  class sb_unit_test extends uvm_test;
    `uvm_component_utils(sb_unit_test)
    simpleadder_scoreboard sb;
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      string v;
      if (!$value$plusargs("SB=%s", v)) v = "orig";
      if (v == "fixed") simpleadder_scoreboard::type_id::set_type_override(fixed_sb::get_type());
      sb = simpleadder_scoreboard::type_id::create("sb", this);
      $display("CONFIG unit sb=%s", v);
    endfunction
    task run_phase(uvm_phase phase);
      uvm_report_server srv = uvm_report_server::get_server();
      int correct = 0, wrong = 0;
      phase.raise_objection(this);
      for (int a = 0; a < 4; a++) for (int b = 0; b < 4; b++) for (int y = 0; y < 8; y++) begin
        sb.transaction_before.out = y;               // DUT-observed
        sb.transaction_after.ina = a; sb.transaction_after.inb = b;
        sb.transaction_after.out = a + b;            // predicted
        if (y == a + b) correct++; else wrong++;
        $display("CASE a=%0d b=%0d y=%0d spec_ok=%0d", a, b, y, (y == a + b));
        sb.compare();
      end
      $display("UNIT cases=%0d spec_correct=%0d spec_wrong=%0d uvm_error=%0d uvm_fatal=%0d",
               correct + wrong, correct, wrong, srv.get_severity_count(UVM_ERROR), srv.get_severity_count(UVM_FATAL));
      phase.drop_objection(this);
    endtask
  endclass
endpackage
