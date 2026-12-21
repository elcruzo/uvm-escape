// Copy of simpleadder_tb_top.sv (same interface, clock, resource_db, run_test) plus:
//  - fault-injectable DUT (controls/dut_mutants/simpleadder_mut.v, +MUT=0 == original)
//  - independent specification oracle sampling the pins at negedge (no UVM classes involved)
`include "simpleadder_pkg.sv"
`include "simpleadder_mut.v"
`include "simpleadder_if.sv"
`include "instr_pkg.sv"

module simpleadder_tb_top;
	import uvm_pkg::*;
	simpleadder_if vif();
	simpleadder dut(vif.sig_clock, vif.sig_en_i, vif.sig_ina, vif.sig_inb, vif.sig_en_o, vif.sig_out);
	initial begin
		uvm_resource_db#(virtual simpleadder_if)::set(.scope("ifs"), .name("simpleadder_if"), .val(vif));
		run_test();
	end
	initial vif.sig_clock <= 1'b1;
	always #5 vif.sig_clock = ~vif.sig_clock;

	// ---------------- independent spec oracle ----------------
	// Spec (from the tutorial protocol): en_i marks an operation; operands arrive MSB-first on
	// ina/inb in the en_i cycle and the next; every operation must produce exactly one result
	// frame: en_o high for a cycle, out carries the 3-bit result MSB-first starting that cycle.
	// Result must equal ina + inb (unsigned, 3 bits).
	int ops_a[$], ops_b[$], frames[$], frame_t[$], op_t[$];
	int in_phase = 0, fr_phase = 0; bit [1:0] a, b; bit [2:0] y; bit trace;
	initial trace = $test$plusargs("TRACE");
	always @(negedge vif.sig_clock) begin
		if (trace) $display("PIN t=%0t en_i=%0b ina=%0b inb=%0b en_o=%0b out=%0b", $time, vif.sig_en_i, vif.sig_ina, vif.sig_inb, vif.sig_en_o, vif.sig_out);
		if (vif.sig_en_i === 1'b1) begin a[1] = vif.sig_ina; b[1] = vif.sig_inb; in_phase = 1; end
		else if (in_phase == 1) begin a[0] = vif.sig_ina; b[0] = vif.sig_inb; in_phase = 0;
			ops_a.push_back(a); ops_b.push_back(b); op_t.push_back($time);
			$display("ORACLE_OP k=%0d t=%0t a=%0d b=%0d exp=%0d", ops_a.size()-1, $time, a, b, int'(a) + int'(b));
		end
		if (fr_phase == 0 && vif.sig_en_o === 1'b1) begin y[2] = vif.sig_out; fr_phase = 1; end
		else if (fr_phase == 1) begin y[1] = vif.sig_out; fr_phase = 2; end
		else if (fr_phase == 2) begin y[0] = vif.sig_out; fr_phase = 0; frames.push_back(y); frame_t.push_back($time);
			$display("ORACLE_FRAME k=%0d t=%0t y=%0d", frames.size()-1, $time, y);
		end
	end
	final begin
		uvm_report_server srv = uvm_report_server::get_server();
		int mism, n, mut;
		mism = 0; n = (ops_a.size() < frames.size()) ? ops_a.size() : frames.size();
		if (!$value$plusargs("MUT=%d", mut)) mut = 0;
		for (int k = 0; k < n; k++) if (frames[k] != ops_a[k] + ops_b[k]) mism++;
		$display("RESULT t_end=%0t last_frame_t=%0d mut=%0d uvm_error=%0d uvm_fatal=%0d test_passes=%0d compares=%0d sb_ok=%0d sb_fail=%0d spec_ops=%0d spec_frames=%0d spec_value_mismatch=%0d spec_missing=%0d spec_extra=%0d spec_violation=%0d",
			$time, (frame_t.size() ? frame_t[$] : -1), mut, srv.get_severity_count(UVM_ERROR), srv.get_severity_count(UVM_FATAL),
			(srv.get_severity_count(UVM_ERROR) + srv.get_severity_count(UVM_FATAL)) == 0,
			instr_pkg::n_cmp, instr_pkg::n_ok, instr_pkg::n_fail,
			ops_a.size(), frames.size(), mism,
			(ops_a.size() > frames.size()) ? ops_a.size() - frames.size() : 0,
			(frames.size() > ops_a.size()) ? frames.size() - ops_a.size() : 0,
			(mism != 0) || (ops_a.size() != frames.size()));
	end
endmodule
