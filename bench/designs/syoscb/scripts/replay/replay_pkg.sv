// ScoreboardBench replay harness for the SyoSil UVM scoreboard (uvm_syoscb 1.0.3.0).
// Drives a list of timestamped producer items into ONE cl_syoscb instance through its public
// add_item() API, with the configuration taken from plusargs. The library classes are used as-is.
//
// Plusargs (all optional):
//   +EV=<file>     event file (see below). Required.
//   +CMP=ooo|io|io2hp|iop      compare type (default ooo)
//   +QT=std|md5                queue type   (default std)
//   +NQ=<n>                    number of queues Q1..Qn (default 2)
//   +PRIMARY=<Qk>|dynamic      static primary queue (default Q1)
//   +TG=0|1 +EG=0|1            trigger / end greediness (0 NOT_GREEDY, 1 GREEDY; lib defaults 0 / 1)
//   +MSW=<n>                   max_search_window on all queues (default 0 = unlimited)
//   +MAXQ=<n>                  max_queue_size on all queues (default 0 = unlimited)
//   +HCC=0..3                  hash_compare_check (lib default 0 = NO_VALIDATION)
//   +ON=0|1                    ordered_next (lib default 1)
//   +DCAE=1 +DCLONE=1 +DREPORT=1 +OAE=1 +NOINS=0|1 +MPO=<n>
//   +ITEM=plain|nocmp|nopack   item type (default plain)
// Event file: one event per line, '#' comments allowed:
//   <t_ns> add <queue> <producer> <addr_hex> <data_hex> <handle>   handle -1 = fresh object,
//                                                                   k>=0 = reuse object #k (mutated in place)
//   <t_ns> set <handle> <addr_hex> <data_hex>       mutate a previously added object in place (no add)
//   <t_ns> flush <queue|ALL>
//   <t_ns> cc <0|1>                                 compare_control
// At the end prints "RESULT uvm_error=<n> uvm_fatal=<n> uvm_warning=<n>" in final_phase.
package replay_pkg;
  import uvm_pkg::*;
  import pk_syoscb::*;
  `include "uvm_macros.svh"

  class rp_item extends uvm_sequence_item;
    bit [31:0] addr;
    bit [31:0] data;
    `uvm_object_utils_begin(rp_item)
      `uvm_field_int(addr, UVM_ALL_ON)
      `uvm_field_int(data, UVM_ALL_ON)
    `uvm_object_utils_end
    function new(string name = "rp_item"); super.new(name); endfunction
    virtual function string convert2string();
      return $sformatf("addr=%08h data=%08h", addr, data);
    endfunction
  endclass

  // data excluded from compare (e.g. a timestamp-like field) but still packed
  class rp_item_nocmp extends uvm_sequence_item;
    bit [31:0] addr;
    bit [31:0] data;
    `uvm_object_utils_begin(rp_item_nocmp)
      `uvm_field_int(addr, UVM_ALL_ON)
      `uvm_field_int(data, UVM_ALL_ON | UVM_NOCOMPARE)
    `uvm_object_utils_end
    function new(string name = "rp_item_nocmp"); super.new(name); endfunction
  endclass

  // data compared but not packed
  class rp_item_nopack extends uvm_sequence_item;
    bit [31:0] addr;
    bit [31:0] data;
    `uvm_object_utils_begin(rp_item_nopack)
      `uvm_field_int(addr, UVM_ALL_ON)
      `uvm_field_int(data, UVM_ALL_ON | UVM_NOPACK)
    `uvm_object_utils_end
    function new(string name = "rp_item_nopack"); super.new(name); endfunction
  endclass

  class replay_test extends uvm_test;
    `uvm_component_utils(replay_test)
    cl_syoscb     scb;
    cl_syoscb_cfg cfg;
    string        evfile, item_kind = "plain";
    uvm_sequence_item handles[int];

    function new(string name = "replay_test", uvm_component parent = null);
      super.new(name, parent);
    endfunction

    function void build_phase(uvm_phase phase);
      string s, qn[], prim;
      int n, nq = 2;
      super.build_phase(phase);
      cfg = cl_syoscb_cfg::type_id::create("cfg");
      void'($value$plusargs("NQ=%d", nq));
      qn = new[nq];
      foreach (qn[i]) qn[i] = $sformatf("Q%0d", i+1);
      cfg.set_queues(qn);
      if (!cfg.set_producer("P1", qn)) `uvm_fatal("RP", "set_producer P1")
      if (!cfg.set_producer("P2", qn)) `uvm_fatal("RP", "set_producer P2")
      prim = "Q1";
      void'($value$plusargs("PRIMARY=%s", prim));
      if (prim != "dynamic") if (!cfg.set_primary_queue(prim)) `uvm_fatal("RP", "set_primary_queue")
      s = "ooo"; void'($value$plusargs("CMP=%s", s));
      case (s)
        "ooo":   cfg.set_compare_type(pk_syoscb::SYOSCB_COMPARE_OOO);
        "io":    cfg.set_compare_type(pk_syoscb::SYOSCB_COMPARE_IO);
        "io2hp": cfg.set_compare_type(pk_syoscb::SYOSCB_COMPARE_IO2HP);
        "iop":   cfg.set_compare_type(pk_syoscb::SYOSCB_COMPARE_IOP);
        default: `uvm_fatal("RP", {"bad CMP ", s})
      endcase
      s = "std"; void'($value$plusargs("QT=%s", s));
      case (s)
        "std": cfg.set_queue_type(pk_syoscb::SYOSCB_QUEUE_STD);
        "md5": cfg.set_queue_type(pk_syoscb::SYOSCB_QUEUE_MD5);
        default: `uvm_fatal("RP", {"bad QT ", s})
      endcase
      if ($value$plusargs("TG=%d", n)) cfg.set_trigger_greediness(n ? pk_syoscb::SYOSCB_COMPARE_GREEDY : pk_syoscb::SYOSCB_COMPARE_NOT_GREEDY);
      if ($value$plusargs("EG=%d", n)) cfg.set_end_greediness(n ? pk_syoscb::SYOSCB_COMPARE_GREEDY : pk_syoscb::SYOSCB_COMPARE_NOT_GREEDY);
      if ($value$plusargs("MSW=%d", n)) cfg.set_max_search_window(n, qn);
      if ($value$plusargs("MAXQ=%d", n)) foreach (qn[i]) cfg.set_max_queue_size(qn[i], n);
      if ($value$plusargs("HCC=%d", n)) cfg.set_hash_compare_check(t_hash_compare_check'(n));
      if ($value$plusargs("ON=%d", n)) cfg.set_ordered_next(n);
      if ($value$plusargs("DCAE=%d", n)) cfg.set_disable_compare_after_error(n);
      if ($value$plusargs("DCLONE=%d", n)) cfg.set_disable_clone(n);
      if ($value$plusargs("DREPORT=%d", n)) cfg.set_disable_report(n);
      if ($value$plusargs("OAE=%d", n)) cfg.set_orphans_as_errors(n);
      if ($value$plusargs("NOINS=%d", n)) cfg.set_enable_no_insert_check(n);
      if ($value$plusargs("MPO=%d", n)) cfg.set_max_print_orphans(n);
      void'($value$plusargs("ITEM=%s", item_kind));
      if (!$value$plusargs("EV=%s", evfile)) `uvm_fatal("RP", "+EV=<file> required")
      uvm_config_db#(cl_syoscb_cfg)::set(this, "scb", "cfg", cfg);
      scb = cl_syoscb::type_id::create("scb", this);
    endfunction

    // +MAXQ_LATE=<n>: set max_queue_size after the scoreboard's build_phase (cl_syoscb_cfg::set_queue,
    // called from cl_syoscb::build_phase, resets max_queue_size to 0 for every queue).
    function void end_of_elaboration_phase(uvm_phase phase);
      int n; string qn[];
      if ($value$plusargs("MAXQ_LATE=%d", n)) begin
        cfg.get_queues(qn);
        foreach (qn[i]) cfg.set_max_queue_size(qn[i], n);
      end
    endfunction

    function uvm_sequence_item mk(bit [31:0] a, bit [31:0] d, uvm_sequence_item reuse);
      rp_item p; rp_item_nocmp c; rp_item_nopack np;
      case (item_kind)
        "nocmp":  begin if (reuse == null) c = new("it"); else void'($cast(c, reuse));  c.addr = a; c.data = d; return c;  end
        "nopack": begin if (reuse == null) np = new("it"); else void'($cast(np, reuse)); np.addr = a; np.data = d; return np; end
        default:  begin if (reuse == null) p = new("it"); else void'($cast(p, reuse));  p.addr = a; p.data = d; return p;  end
      endcase
    endfunction

    task run_phase(uvm_phase phase);
      int fd, t, h, rc, ln, cc;
      string op, q, prod, line;
      bit [31:0] a, d;
      uvm_sequence_item it;
      phase.raise_objection(this);
      `uvm_info("RP_CFG", $sformatf("cmp=%s qt=%s max_queue_size(Q1)=%0d msw(Q1)=%0d hcc=%s ordered_next=%0d disable_clone=%0d trig=%s end=%s",
                cfg.get_compare_type().name(), cfg.get_queue_type().name(), cfg.get_max_queue_size("Q1"),
                cfg.get_max_search_window("Q1"), cfg.get_hash_compare_check().name(), cfg.get_ordered_next(),
                cfg.get_disable_clone(), cfg.get_trigger_greediness().name(), cfg.get_end_greediness().name()), UVM_NONE)
      fd = $fopen(evfile, "r");
      if (fd == 0) `uvm_fatal("RP", {"cannot open ", evfile})
      while (!$feof(fd)) begin
        line = "";
        rc = $fgets(line, fd);
        ln++;
        if (rc <= 0) continue;
        if (line.len() == 0 || line[0] == "#" || line[0] == "\n") continue;
        rc = $sscanf(line, "%d %s", t, op);
        if (rc < 2) continue;
        if (t > $time) #(t - $time);
        case (op)
          "add": begin
            rc = $sscanf(line, "%d %s %s %s %h %h %d", t, op, q, prod, a, d, h);
            if (rc != 7) `uvm_fatal("RP", $sformatf("line %0d: bad add", ln))
            if (h >= 0 && handles.exists(h)) it = mk(a, d, handles[h]);
            else it = mk(a, d, null);
            if (h >= 0) handles[h] = it;
            `uvm_info("RP_ADD", $sformatf("t=%0d %s %s addr=%08h data=%08h h=%0d", t, q, prod, a, d, h), UVM_MEDIUM)
            scb.add_item(q, prod, it);
            `uvm_info("RP_SIZE", $sformatf("after add: size(%s)=%0d total=%0d", q, cfg.get_queue(q).get_size(), scb.get_total_queue_size()), UVM_MEDIUM)
            begin // observation only: key_queue length vs. size of every hash queue
              cl_syoscb_queue_hash#(pk_syoscb::MD5_HASH_DIGEST_WIDTH) hq;
              string qs[]; cfg.get_queues(qs);
              foreach (qs[k]) if ($cast(hq, cfg.get_queue(qs[k])))
                `uvm_info("RP_KQ", $sformatf("%s: get_size=%0d key_queue.size=%0d", qs[k], hq.get_size(), hq.get_key_queue().size()), UVM_MEDIUM)
            end
          end
          "set": begin
            rc = $sscanf(line, "%d %s %d %h %h", t, op, h, a, d);
            if (rc != 5 || !handles.exists(h)) `uvm_fatal("RP", $sformatf("line %0d: bad set", ln))
            void'(mk(a, d, handles[h]));
          end
          "flush": begin
            rc = $sscanf(line, "%d %s %s", t, op, q);
            if (q == "ALL") scb.flush_queues_all(); else scb.flush_queues(q);
          end
          "cc": begin
            rc = $sscanf(line, "%d %s %d", t, op, cc);
            scb.compare_control(cc);
          end
          default: `uvm_fatal("RP", $sformatf("line %0d: bad op %s", ln, op))
        endcase
      end
      $fclose(fd);
      #1;
      phase.drop_objection(this);
    endtask

    function void final_phase(uvm_phase phase);
      uvm_report_server rs = uvm_report_server::get_server();
      $display("RESULT uvm_error=%0d uvm_fatal=%0d uvm_warning=%0d",
               rs.get_severity_count(UVM_ERROR), rs.get_severity_count(UVM_FATAL),
               rs.get_severity_count(UVM_WARNING));
    endfunction
  endclass
endpackage
