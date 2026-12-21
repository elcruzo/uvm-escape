// ScoreboardBench replay of the simpleadder checker. The monitors, agent, environment, driver and
// scoreboard are the target's own classes, unmodified. Added: a sequence that drives a given list of
// operations, and a scoreboard subclass that counts compare() calls and then calls the target's compare().
package bench_pkg;
  import uvm_pkg::*;
  import simpleadder_pkg::*;
  `include "uvm_macros.svh"
  int unsigned n_cmp;

  class counting_sb extends simpleadder_scoreboard;
    `uvm_component_utils(counting_sb)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    virtual function void compare(); n_cmp++; $display("CMP t=%0t", $time); super.compare(); endfunction
  endclass

  // +NOPS=n +A<k>=.. +B<k>=..
  class list_seq extends simpleadder_sequence;
    `uvm_object_utils(list_seq)
    function new(string name = ""); super.new(name); endfunction
    task body();
      simpleadder_transaction t; int n, a, b;
      if (!$value$plusargs("NOPS=%d", n)) n = 0;
      for (int k = 0; k < n; k++) begin
        a = 0; b = 0;
        void'($value$plusargs($sformatf("A%0d=%%d", k), a)); void'($value$plusargs($sformatf("B%0d=%%d", k), b));
        t = simpleadder_transaction::type_id::create(.name("sa_tx"), .contxt(get_full_name()));
        start_item(t); t.ina = a; t.inb = b; finish_item(t);
      end
    endtask
  endclass

  class bench_test extends simpleadder_test;
    `uvm_component_utils(bench_test)
    function new(string name, uvm_component parent); super.new(name, parent); endfunction
    function void build_phase(uvm_phase phase);
      simpleadder_scoreboard::type_id::set_type_override(counting_sb::get_type());
      simpleadder_sequence::type_id::set_type_override(list_seq::get_type());
      super.build_phase(phase);
    endfunction
  endclass
endpackage
