// Fault-injectable copy of rtl/cross_bar.sv (uvm_tb_cross_bar @ c2a7f00, MIT, Yuriy Gritsenko).
// +MUT=0 (default) is the original FSM, request/enable logic and the original bus2bus_mux, with a
// transparent pass-through layer between the mux and the mbus/sbus pins (functionally identical; it
// changes Verilator's process order, which matters only with the original race-prone drivers). Fault number in +MUT=n:
//   1  misroute: every request goes to the slave NOT selected by addr[31]
//   2  misroute: master 1 -> slave 1 requests go to slave 0 (others correct)
//   3  fixed priority: master 0 always wins (round-robin enable ignored)
//   4  sbus wdata bit 0 flipped on writes (whole request)              [negative control]
//   5  sbus addr bit 0 flipped only while sbus ack is high (the cycle the slave latches)
//   6  idle spurious write: 4 idle cycles after a write, the last write is re-issued to its slave
//   7  rdata returned to the master is taken from the other slave       [negative control]
//   8  writes with addr[3:0]==4'hF are acked to the master but never reach a slave [negative control]
//   9  sbus req is a 1-cycle pulse (dropped before ack), addr/cmd/wdata held
//  10  sbus wdata bit 0 flipped only while sbus ack is high (writes)
//  11  writes are issued twice to the slave (duplicate)                 [negative control]
//  12  sbus cmd inverted only while sbus ack is high (the slave latches the wrong operation)
//  13  read response to the master held for 2 cycles (a second resp/rdata beat with no read outstanding)
//  20  NOT a fault: an independent spec-conforming concurrent crossbar (per-slave round-robin,
//      combinational grant, m0->s0 and m1->s1 in parallel). Used to probe false alarms.
//  21  NOT a fault: mut 20 with the read response (resp, rdata) to the master registered twice
//      (2-cycle read-return pipeline, e.g. for timing closure). Used to probe false alarms.
import bus_if_pkg::*;

module cross_bar(
	input         clk,
	input         reset,
	bus_if.master mbus[2],
	bus_if.slave  sbus[2]
);

int mut;
initial if (!$value$plusargs("MUT=%d", mut)) mut = 0;

enum int unsigned{
	IDLE,
	WRITE,
	READ
} state;

logic master;
logic target;
logic [0:0] enable;

logic spur_active;   // mut 6

// mux drives an internal copy of the slave buses; the fault layer copies it to the pins
bus_if sbus_i[2]();
bus_if mbus_i[2]();

always_ff @(posedge clk) begin
	if (reset) begin
		state  <= IDLE;
		master <= 1'b0;
		target <= 1'b0;
	end else begin
		case (state)
			IDLE: begin
				if (spur_active) begin
				end
				else if (mbus[0].req & (enable[0] | (mut == 3))) begin
					master <= 1'b0;
					target <= mbus[0].addr[AW-1] ^ (mut == 1);
					if (mbus[0].cmd) state <= WRITE; else state <= READ;
				end
				else if (mbus[1].req) begin
					target <= (mut == 2 && mbus[1].addr[AW-1]) ? 1'b0 : (mbus[1].addr[AW-1] ^ (mut == 1));
					master <= 1'b1;
					if (mbus[1].cmd) state <= WRITE; else state <= READ;
				end
			end
			WRITE: begin
				case (target)
					0: begin if (sbus_i[0].ack) state <= IDLE; end
					1: begin if (sbus_i[1].ack) state <= IDLE; end
				endcase
			end
			READ: begin
				case (target)
					0: begin if (sbus_i[0].resp) state <= IDLE; end
					1: begin if (sbus_i[1].resp) state <= IDLE; end
				endcase
			end
		endcase
	end
end

logic [1:0] request;
always_ff @(posedge clk) begin
	if (reset)
		request <= 1'b0;
	else begin
		if (state == IDLE) begin
			if (mbus[0].req) request[0] <= 1'b1;
		end
		else begin
			if ((target == 0) && sbus_i[0].ack) request[0] <= 1'b0;
			else if ((target == 1) && sbus_i[1].ack) request[0] <= 1'b0;
		end
		if (state == IDLE) begin
			if (mbus[1].req) request[1] <= 1'b1;
		end
		else begin
			if ((target == 0) && sbus_i[0].ack) request[1] <= 1'b0;
			else if ((target == 1) && sbus_i[1].ack) request[1] <= 1'b0;
		end
	end
end

always_ff @(posedge clk) begin
	if (reset) begin
		enable[0] <= 1'b1;
	end
	else begin
		if (state != IDLE) begin
			if (enable[0]) begin
				if (mbus[0].req & mbus[1].req)
					if ((target == 0) && sbus_i[0].ack) enable[0] <= 1'b0;
					else if ((target == 1) && sbus_i[1].ack) enable[0] <= 1'b0;
			end
			else begin
				if (mbus[1].req)
					if ((target == 0) && sbus_i[0].ack) enable[0] <= 1'b1;
					else if ((target == 1) && sbus_i[1].ack) enable[0] <= 1'b1;
			end
		end
	end
end


bus2bus_mux bus2bus_mux_0 (
	.sel_in     (master ),
	.sel_out    (target ),
	.bus_enable (request),
	.bus_in     (mbus_i ),
	.bus_out    (sbus_i )
);

// ---------------- fault layer state ----------------
// mut 6: remember last write seen on a slave; after 4 idle cycles re-issue it once
logic [AW-1:0] last_wa; logic [DW-1:0] last_wd; logic last_ws; logic spur_armed; int idle_cnt;
// mut 9: first-cycle-of-request detector per slave
logic [1:0] req_q;

always_ff @(posedge clk) begin
	if (reset) begin
		spur_armed <= 0; spur_active <= 0; idle_cnt <= 0; req_q <= 0;
	end else begin
		req_q <= {sbus_i[1].req, sbus_i[0].req};
		if (mut == 6) begin
			if (!spur_active) begin
				if (sbus[0].req & sbus[0].ack & sbus[0].cmd) begin last_wa <= sbus[0].addr; last_wd <= sbus[0].wdata; last_ws <= 0; spur_armed <= 1; end
				if (sbus[1].req & sbus[1].ack & sbus[1].cmd) begin last_wa <= sbus[1].addr; last_wd <= sbus[1].wdata; last_ws <= 1; spur_armed <= 1; end
				if (state == IDLE && !mbus[0].req && !mbus[1].req) idle_cnt <= idle_cnt + 1; else idle_cnt <= 0;
				if (spur_armed && idle_cnt >= 3 && state == IDLE && !mbus[0].req && !mbus[1].req) begin spur_active <= 1; spur_armed <= 0; end
			end else begin
				idle_cnt <= 0;
				if (last_ws ? sbus[1].ack : sbus[0].ack) spur_active <= 0;
			end
		end
	end
end


// mut 11: duplicate writes: after the first ack, re-request the same write once more
logic [1:0] dup_phase;  // 1: second copy outstanding
logic [AW-1:0] dup_a [2]; logic [DW-1:0] dup_d [2];
genvar k;
for (k = 0; k < 2; k++) begin : dup
	always_ff @(posedge clk) begin
		if (reset) dup_phase[k] <= 0;
		else if (mut == 11) begin
			if (!dup_phase[k] && sbus_i[k].req && sbus_i[k].cmd && sbus[k].ack) dup_phase[k] <= 1;
			else if (dup_phase[k] && sbus[k].ack) dup_phase[k] <= 0;
		end
		if (sbus_i[k].req && sbus[k].ack) begin dup_a[k] <= sbus_i[k].addr; dup_d[k] <= sbus_i[k].wdata; end
	end
end

// ---------------- mut 20: concurrent spec-conforming crossbar ----------------
logic m_req[2], m_cmd[2], s_ack[2], s_resp[2];
logic [AW-1:0] m_addr[2]; logic [DW-1:0] m_wdata[2], s_rdata[2];
for (k = 0; k < 2; k++) begin : pins
	assign m_req[k] = mbus[k].req; assign m_cmd[k] = mbus[k].cmd; assign m_addr[k] = mbus[k].addr; assign m_wdata[k] = mbus[k].wdata;
	assign s_ack[k] = sbus[k].ack; assign s_resp[k] = sbus[k].resp; assign s_rdata[k] = sbus[k].rdata;
end
logic c_busy[2], c_acked[2], c_owner[2], c_rrlast[2], c_cur[2], c_valid[2], c_pickv[2], c_pick[2];
logic c_sreq[2], c_scmd[2]; logic [AW-1:0] c_saddr[2]; logic [DW-1:0] c_swdata[2];
logic c_mack[2], c_mresp[2]; logic [DW-1:0] c_mrdata[2];
always_comb begin
	for (int s = 0; s < 2; s++) begin
		automatic logic w0 = m_req[0] && (m_addr[0][AW-1] == s);
		automatic logic w1 = m_req[1] && (m_addr[1][AW-1] == s);
		c_pickv[s] = w0 || w1;
		c_pick[s]  = (w0 && w1) ? ~c_rrlast[s] : w1;
		c_valid[s] = c_busy[s] || c_pickv[s];
		c_cur[s]   = c_busy[s] ? c_owner[s] : c_pick[s];
		c_sreq[s]  = c_valid[s] && !(c_busy[s] && c_acked[s]) && m_req[c_cur[s]];
		c_saddr[s] = c_valid[s] ? m_addr[c_cur[s]] : '0;
		c_scmd[s]  = c_valid[s] ? m_cmd[c_cur[s]] : 1'b0;
		c_swdata[s]= c_valid[s] ? m_wdata[c_cur[s]] : '0;
	end
	for (int m = 0; m < 2; m++) begin
		c_mack[m] = 0; c_mresp[m] = 0; c_mrdata[m] = '0;
		for (int s = 0; s < 2; s++) begin
			if (c_sreq[s] && c_cur[s] == m && s_ack[s]) c_mack[m] = 1;
			if (c_busy[s] && c_acked[s] && c_owner[s] == m && s_resp[s]) begin c_mresp[m] = 1; c_mrdata[m] = s_rdata[s]; end
		end
	end
end
logic resp_q13[2]; logic [DW-1:0] rdata_q13[2];
logic c_mresp_d1[2], c_mresp_d2[2]; logic [DW-1:0] c_mrdata_d1[2], c_mrdata_d2[2];
always_ff @(posedge clk) begin
	for (int m = 0; m < 2; m++) begin
		c_mresp_d1[m] <= reset ? 1'b0 : c_mresp[m]; c_mrdata_d1[m] <= c_mrdata[m];
		c_mresp_d2[m] <= reset ? 1'b0 : c_mresp_d1[m]; c_mrdata_d2[m] <= c_mrdata_d1[m];
		resp_q13[m] <= reset ? 1'b0 : (m == 0 ? mbus_i[0].resp : mbus_i[1].resp) & ~resp_q13[m];
		rdata_q13[m] <= (m == 0 ? mbus_i[0].rdata : mbus_i[1].rdata);
	end
end
always_ff @(posedge clk) begin
	for (int s = 0; s < 2; s++) begin
		if (reset) begin c_busy[s] <= 0; c_acked[s] <= 0; c_owner[s] <= 0; c_rrlast[s] <= 1; end
		else if (!c_busy[s]) begin
			if (c_pickv[s]) begin
				c_owner[s] <= c_pick[s]; c_rrlast[s] <= c_pick[s];
				if (s_ack[s]) begin if (!c_scmd[s]) begin c_busy[s] <= 1; c_acked[s] <= 1; end end
				else begin c_busy[s] <= 1; c_acked[s] <= 0; end
			end
		end
		else if (!c_acked[s]) begin
			if (s_ack[s] && c_sreq[s]) begin if (c_scmd[s]) c_busy[s] <= 0; else c_acked[s] <= 1; end
		end
		else if (s_resp[s]) begin c_busy[s] <= 0; c_acked[s] <= 0; end
	end
end

for (k = 0; k < 2; k++) begin : layer
	always_comb begin
		// default: transparent
		sbus[k].req   = sbus_i[k].req;
		sbus[k].addr  = sbus_i[k].addr;
		sbus[k].cmd   = sbus_i[k].cmd;
		sbus[k].wdata = sbus_i[k].wdata;
		sbus_i[k].ack   = sbus[k].ack;
		sbus_i[k].rdata = sbus[k].rdata;
		sbus_i[k].resp  = sbus[k].resp;
		mbus_i[k].req   = mbus[k].req;
		mbus_i[k].addr  = mbus[k].addr;
		mbus_i[k].cmd   = mbus[k].cmd;
		mbus_i[k].wdata = mbus[k].wdata;
		mbus[k].ack     = mbus_i[k].ack;
		mbus[k].rdata   = mbus_i[k].rdata;
		mbus[k].resp    = mbus_i[k].resp;

		if (mut == 4 && sbus_i[k].cmd)                  sbus[k].wdata = sbus_i[k].wdata ^ 1;
		if (mut == 5 && sbus[k].ack)                    sbus[k].addr  = sbus_i[k].addr ^ 1;
		if (mut == 10 && sbus[k].ack && sbus_i[k].cmd)  sbus[k].wdata = sbus_i[k].wdata ^ 1;
		if (mut == 7)                                   sbus_i[k].rdata = sbus[1-k].rdata;
		if (mut == 9)                                   sbus[k].req = sbus_i[k].req & ~req_q[k];
		if ((mut == 8) && sbus_i[k].req && sbus_i[k].cmd && (sbus_i[k].addr[3:0] == 4'hF)) begin sbus[k].req = 0; sbus_i[k].ack = 1; end
		if (mut == 6 && spur_active) begin
			sbus_i[k].ack = 0;
			if (k == last_ws) begin sbus[k].req = 1; sbus[k].addr = last_wa; sbus[k].cmd = 1; sbus[k].wdata = last_wd; end
		end
		if (mut == 12 && sbus[k].ack)                   sbus[k].cmd = ~sbus_i[k].cmd;
		if (mut == 20 || mut == 21) begin
			sbus[k].req = c_sreq[k]; sbus[k].addr = c_saddr[k]; sbus[k].cmd = c_scmd[k]; sbus[k].wdata = c_swdata[k];
			mbus[k].ack = c_mack[k]; mbus[k].rdata = c_mrdata[k]; mbus[k].resp = c_mresp[k];
		end
		if (mut == 13 && resp_q13[k]) begin mbus[k].resp = 1; mbus[k].rdata = rdata_q13[k]; end
		if (mut == 21) begin mbus[k].rdata = c_mrdata_d2[k]; mbus[k].resp = c_mresp_d2[k]; end
		if (mut == 11 && dup_phase[k]) begin
			sbus[k].req = 1; sbus[k].addr = dup_a[k]; sbus[k].cmd = 1; sbus[k].wdata = dup_d[k];
			sbus_i[k].ack = 0;
		end
	end
end

endmodule
