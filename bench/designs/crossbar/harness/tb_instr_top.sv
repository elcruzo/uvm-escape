// Copy of uvm_tb/tb/cross_bar_tb.sv (same interfaces, clock, reset, vif_handles, run_test) plus:
//  - the fault-injectable DUT copy harness/cross_bar_mut.sv (+MUT=0 == original behaviour)
//  - a passive report catcher that records the scoreboard's own verdict line (no message is changed)
//  - an independent pin-level specification oracle (no UVM classes involved), sampling at negedge
//  - a watchdog (+MAXT=<ns>, default 1000000 = the Makefile's "run 1ms") and +POST=<cycles> of
//    oracle-only observation after run_test() returns
// One RESULT line is printed at the end.
import uvm_pkg::*;
`include "uvm_macros.svh"
import test_pkg::*;
import bus_agent_pkg::bus_vif;
import bus_agent_pkg::bus_driver;
import instr_pkg::*;

`define CLK125 8ns

module cross_bar_tb();

  logic clk;
  logic reset;

  bus_if mbus[2]();
  bus_if sbus[2]();

  cross_bar DUT(
    .clk   (clk  ),
    .reset (reset),
    .mbus  (mbus ),
    .sbus  (sbus )
  );

  genvar i;
  for (i = 0; i < 2; i++) begin
    assign mbus[i].clk   = clk;
    assign mbus[i].reset = reset;
    assign sbus[i].clk   = clk;
    assign sbus[i].reset = reset;
  end

  initial begin
    clk <= 0;
    forever #(`CLK125/2) clk = ~clk;
  end

  initial begin
    reset <= 1;
    repeat (10) @(posedge clk);
    reset <= 0;
  end

  vif_handles vif_h;
  verdict_catcher vc;
  bit test_returned = 0;

  initial begin
    int post;
    vif_h = vif_handles::type_id::create("vif_h");
    vif_h.mbus[0] = mbus[0];
    vif_h.mbus[1] = mbus[1];
    vif_h.sbus[0] = sbus[0];
    vif_h.sbus[1] = sbus[1];
    vc = new("vc");
    uvm_report_cb::add(null, vc);
    uvm_config_db #(vif_handles)::set(null, "uvm_test_top", "vif_handles", vif_h);
    begin string drv; if ($value$plusargs("DRV=%s", drv) && drv == "nba") begin
      bus_driver::type_id::set_type_override(nba_driver::get_type()); $display("CONFIG drv=nba"); end end
    uvm_root::get().set_finish_on_completion(0);
    run_test();
    test_returned = 1;
    if (!$value$plusargs("POST=%d", post)) post = 0;
    repeat (post) @(posedge clk);
    $finish;
  end

  // Post-test slave stand-in: once run_test() has returned the UVM drivers are gone, but a real slave
  // still answers. During +POST cycles each sbus req is acked one cycle after it is seen (reads get resp
  // the cycle after the ack, rdata 32'hFEED0000). Used only to make post-test DUT activity observable.
  for (i = 0; i < 2; i++) begin : post_slave
    always @(posedge clk) if (test_returned) begin
      sbus[i].ack  <= sbus[i].req & ~sbus[i].ack;
      sbus[i].resp <= sbus[i].ack & ~sbus[i].cmd;
      sbus[i].rdata <= 32'hFEED0000;
    end
  end

  initial begin
    longint maxt;
    if (!$value$plusargs("MAXT=%d", maxt)) maxt = 1000000;
    #(maxt * 1ns);
    $display("WATCHDOG t=%0t: simulation stopped (no end of test)", $time);
    $finish;
  end

  // ---------------- independent specification oracle (pins only) ----------------
  // Spec ids refer to REPORT.md section 4.
  typedef struct { int port; bit [31:0] addr; bit cmd; bit [31:0] wdata; bit [31:0] rdata; bit has_rd; longint t; int match; } acc_t;
  acc_t macc[$], sacc[$];           // accepts (req & ack in a cycle), master side / slave side
  int   mrd_wait[2][$], srd_wait[2][$];  // indices into macc / sacc awaiting resp
  bit   mpend[2]; longint mpend_t[2];
  bit   mreq_q[2], mack_q[2], sreq_q[2], sack_q[2];
  int   last_grant_m[2] = '{-1, -1}; longint last_grant_t[2];
  int   v_misroute, v_req_withdrawn_s, v_resp_noread_m, v_resp_noread_s, v_ack_noreq_m, v_ack_noreq_s, v_rr;
  int   e_req_withdrawn_m, e_ack_noreq_s, e_resp_noread_s;  // environment (stimulus) legality
  bit   trace;
  longint cyc = 0;
  initial trace = $test$plusargs("TRACE");

  // pin copies (interface arrays need constant indices)
  logic m_req[2], m_cmd[2], m_ack[2], m_resp[2], s_req[2], s_cmd[2], s_ack[2], s_resp[2];
  logic [31:0] m_addr[2], m_wdata[2], m_rdata[2], s_addr[2], s_wdata[2], s_rdata[2];
  for (i = 0; i < 2; i++) begin : pincopy
    assign m_req[i] = mbus[i].req;  assign m_addr[i] = mbus[i].addr;  assign m_cmd[i] = mbus[i].cmd;  assign m_wdata[i] = mbus[i].wdata;
    assign m_ack[i] = mbus[i].ack;  assign m_rdata[i] = mbus[i].rdata; assign m_resp[i] = mbus[i].resp;
    assign s_req[i] = sbus[i].req;  assign s_addr[i] = sbus[i].addr;  assign s_cmd[i] = sbus[i].cmd;  assign s_wdata[i] = sbus[i].wdata;
    assign s_ack[i] = sbus[i].ack;  assign s_rdata[i] = sbus[i].rdata; assign s_resp[i] = sbus[i].resp;
  end

  always @(negedge clk) if (!reset) begin
    cyc++;
    if (trace)
      $display("PIN t=%0t m0[r%0b a%08h c%0b w%08h k%0b d%08h p%0b] m1[r%0b a%08h c%0b w%08h k%0b d%08h p%0b] s0[r%0b a%08h c%0b w%08h k%0b d%08h p%0b] s1[r%0b a%08h c%0b w%08h k%0b d%08h p%0b] st=%0d",
        $time,
        mbus[0].req, mbus[0].addr, mbus[0].cmd, mbus[0].wdata, mbus[0].ack, mbus[0].rdata, mbus[0].resp,
        mbus[1].req, mbus[1].addr, mbus[1].cmd, mbus[1].wdata, mbus[1].ack, mbus[1].rdata, mbus[1].resp,
        sbus[0].req, sbus[0].addr, sbus[0].cmd, sbus[0].wdata, sbus[0].ack, sbus[0].rdata, sbus[0].resp,
        sbus[1].req, sbus[1].addr, sbus[1].cmd, sbus[1].wdata, sbus[1].ack, sbus[1].rdata, sbus[1].resp, DUT.state);
    for (int m = 0; m < 2; m++) begin
      // master side
      if (m_req[m] === 1'b1 && !mpend[m]) begin mpend[m] = 1; mpend_t[m] = $time; end
      if (mreq_q[m] && !mack_q[m] && m_req[m] !== 1'b1) e_req_withdrawn_m++;           // E1
      if (m_ack[m] === 1'b1 && m_req[m] !== 1'b1) v_ack_noreq_m++;                   // R6
      if (m_req[m] === 1'b1 && m_ack[m] === 1'b1) begin
        automatic acc_t a; automatic int s, o;
        a.port = m; a.addr = m_addr[m]; a.cmd = m_cmd[m]; a.wdata = m_wdata[m]; a.t = $time; a.match = -1; a.has_rd = 0;
        // R5 round-robin per slave: m granted s again while the other master waited on s since before m's previous grant
        s = a.addr[31]; o = 1 - m;
        if (last_grant_m[s] == m && mpend[o] && m_addr[o][31] == s && mpend_t[o] < last_grant_t[s]) begin
          v_rr++; $display("ORACLE_RR t=%0t master %0d granted slave %0d again; master %0d waiting since %0t", $time, m, s, o, mpend_t[o]);
        end
        last_grant_m[s] = m; last_grant_t[s] = $time;
        macc.push_back(a); if (!a.cmd) mrd_wait[m].push_back(macc.size()-1);
        mpend[m] = 0;
      end
      if (m_resp[m] === 1'b1) begin
        if (mrd_wait[m].size() == 0) v_resp_noread_m++;                                     // R6
        else begin automatic int ix = mrd_wait[m].pop_front(); macc[ix].rdata = m_rdata[m]; macc[ix].has_rd = 1; end
      end
      mreq_q[m] = (m_req[m] === 1'b1); mack_q[m] = (m_ack[m] === 1'b1);
      // slave side (port m used as slave index)
      if (sreq_q[m] && !sack_q[m] && s_req[m] !== 1'b1) begin v_req_withdrawn_s++;      // R2
        $display("ORACLE_REQDROP t=%0t sbus[%0d] req dropped before ack", $time, m); end
      if (s_ack[m] === 1'b1 && s_req[m] !== 1'b1) e_ack_noreq_s++;                   // E2
      if (s_req[m] === 1'b1 && s_ack[m] === 1'b1) begin
        automatic acc_t a;
        a.port = m; a.addr = s_addr[m]; a.cmd = s_cmd[m]; a.wdata = s_wdata[m]; a.t = $time; a.match = -1; a.has_rd = 0;
        if (a.addr[31] != m) begin v_misroute++;                                            // R1
          $display("ORACLE_MISROUTE t=%0t addr=%08h delivered on sbus[%0d]", $time, a.addr, m); end
        sacc.push_back(a); if (!a.cmd) srd_wait[m].push_back(sacc.size()-1);
      end
      if (s_resp[m] === 1'b1) begin
        if (srd_wait[m].size() == 0) e_resp_noread_s++;                                     // E3
        else begin automatic int ix = srd_wait[m].pop_front(); sacc[ix].rdata = s_rdata[m]; sacc[ix].has_rd = 1; end
      end
      sreq_q[m] = (s_req[m] === 1'b1); sack_q[m] = (s_ack[m] === 1'b1);
    end
  end

  final begin
    uvm_report_server srv = uvm_report_server::get_server();
    int extra_s = 0, missing_s = 0, rd_mismatch = 0, rd_missing = 0, stall = 0, mut, viol;
    if (!$value$plusargs("MUT=%d", mut)) mut = 0;
    // R3: every slave-side accept must correspond to one master-side accept with the same addr/cmd(/wdata)
    foreach (sacc[j]) begin
      automatic int f = -1;
      foreach (macc[i]) if (f < 0 && macc[i].match < 0 && macc[i].t <= sacc[j].t &&
                            macc[i].addr == sacc[j].addr && macc[i].cmd == sacc[j].cmd &&
                            (!sacc[j].cmd || macc[i].wdata == sacc[j].wdata)) f = i;
      if (f < 0) begin extra_s++; $display("ORACLE_EXTRA t=%0t sbus[%0d] %s addr=%08h wdata=%08h matches no master request", sacc[j].t, sacc[j].port, sacc[j].cmd ? "W" : "R", sacc[j].addr, sacc[j].wdata); end
      else begin macc[f].match = j; sacc[j].match = f; end
    end
    foreach (macc[i]) begin
      if (macc[i].match < 0) begin missing_s++; $display("ORACLE_MISSING t=%0t mbus[%0d] %s addr=%08h wdata=%08h was acked but no slave accepted it", macc[i].t, macc[i].port, macc[i].cmd ? "W" : "R", macc[i].addr, macc[i].wdata); end
      else if (!macc[i].cmd && macc[i].has_rd) begin
        if (!sacc[macc[i].match].has_rd || macc[i].rdata != sacc[macc[i].match].rdata) begin rd_mismatch++;
          $display("ORACLE_RDATA mbus[%0d] addr=%08h got %08h slave returned %08h", macc[i].port, macc[i].addr, macc[i].rdata, sacc[macc[i].match].rdata); end
      end
    end
    for (int m = 0; m < 2; m++) begin
      rd_missing += mrd_wait[m].size();
      if (mpend[m] && ($time - mpend_t[m]) > 200 * 8) begin stall++; $display("ORACLE_STALL master %0d request pending since %0t", m, mpend_t[m]); end
    end
    viol = v_misroute + v_req_withdrawn_s + v_resp_noread_m + v_ack_noreq_m + v_rr + extra_s + missing_s + rd_mismatch;
    $display("RESULT mut=%0d t_end=%0t test_returned=%0d uvm_error=%0d uvm_fatal=%0d uvm_warning=%0d sb_verdict=%s sb_summary=\"%s\" sb_verif_error_msgs=%0d miscmp_msgs=%0d m_acc=%0d s_acc=%0d spec_misroute=%0d spec_extra=%0d spec_missing=%0d spec_rdata=%0d spec_rr=%0d spec_req_drop=%0d spec_ack_noreq_m=%0d spec_resp_noread_m=%0d liveness_stall=%0d rd_outstanding=%0d env_req_withdrawn_m=%0d env_ack_noreq_s=%0d env_resp_noread_s=%0d spec_violation=%0d",
      mut, $time, test_returned, srv.get_severity_count(UVM_ERROR), srv.get_severity_count(UVM_FATAL), srv.get_severity_count(UVM_WARNING),
      instr_pkg::sb_verdict, instr_pkg::sb_summary, instr_pkg::n_verif_err, instr_pkg::n_miscmp,
      macc.size(), sacc.size(), v_misroute, extra_s, missing_s, rd_mismatch, v_rr, v_req_withdrawn_s, v_ack_noreq_m, v_resp_noread_m,
      stall, rd_missing, e_req_withdrawn_m, e_ack_noreq_s, e_resp_noread_s, viol != 0);
  end

endmodule : cross_bar_tb
