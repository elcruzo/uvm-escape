// Copy of simpleadder_tb_top.sv (same interface, clock, resource_db, run_test) with the playback design
// and a pin log. The verdict is the UVM report server's error and fatal counts at the end of simulation.
`include "simpleadder_pkg.sv"
`include "bench_dut.v"
`include "simpleadder_if.sv"
`include "bench_pkg.sv"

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
	always @(negedge vif.sig_clock)
		$display("PIN t=%0t en_i=%0b ina=%0b inb=%0b en_o=%0b out=%0b", $time, vif.sig_en_i, vif.sig_ina, vif.sig_inb, vif.sig_en_o, vif.sig_out);
	final begin
		uvm_report_server srv = uvm_report_server::get_server();
		$display("RESULT uvm_error=%0d uvm_fatal=%0d compares=%0d", srv.get_severity_count(UVM_ERROR), srv.get_severity_count(UVM_FATAL), bench_pkg::n_cmp);
	end
endmodule
