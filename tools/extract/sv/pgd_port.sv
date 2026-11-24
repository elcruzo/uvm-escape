// Hand-written adapter (binding): the generated model pg_derived_<v> behind the port list of the
// hand port checker_models/pattgen/pattgen_checker_<v>.sv (harness/pattgen/INTERFACE.md plus the
// checker-side inputs of checker_models/pattgen/FIDELITY.md Section 3).
//
// Mapping of the hand port's inputs to actions of the generated model (bit positions: the
// statement order of pattgen_base_vseq, parameters A_* below; master and earlgrey differ in the
// position of the agent update):
//   while rst_n = 0   the six configuration writes (INTR_ENABLE, SIZE, PREDIV, DATA0, DATA1, CTRL)
//                     and, if cfg_upd = 1, update_pattgen_agent_cfg: "line -1" (static
//                     configuration, FIDELITY.md A2)
//   cfg_upd           update_pattgen_agent_cfg
//   en_tl             CTRL write with enable 1
//   rd0_seen          INTR_STATE read returning 0
//   done_seen         INTR_STATE read returning done, and cfg.channel_done = 2'b01
//   dis_tl            CTRL write with enable 0
//   done_clr          cfg.channel_done = 2'b00
//   eot               check_phase at the end of the same line (the replay runs one further clock
//                     edge with the pins held before check_phase; that edge is not modelled here)
// Not modelled by the generated model and reported in oos: err_inj (cfg.error_injected).
`default_nettype none
module pgd_port #(parameter REV = 0,
                  parameter A_IE = `A_IE_IDX, parameter A_SIZE = `A_SIZE_IDX, parameter A_PREDIV = `A_PREDIV_IDX, parameter A_DATA0 = `A_DATA0_IDX,
                  parameter A_DATA1 = `A_DATA1_IDX, parameter A_CTRL = `A_CTRL_IDX, parameter A_AGENT = `A_AGENT_IDX, parameter A_EN = `A_EN_IDX,
                  parameter A_RD0 = `A_RD0_IDX, parameter A_RD1 = `A_RD1_IDX, parameter A_CD1 = `A_CD1_IDX, parameter A_CLR = `A_CLR_IDX,
                  parameter A_DIS = `A_DIS_IDX, parameter A_CD0 = `A_CD0_IDX) (
  input  wire        clk,
  input  wire        rst_n,
  input  wire [31:0] prediv,
  input  wire [5:0]  len,
  input  wire [9:0]  reps,
  input  wire [63:0] data,
  input  wire        polarity,
  input  wire        inact_pcl,
  input  wire        inact_pda,
  input  wire        enable,       // not read
  input  wire        intr_done,    // not read
  input  wire        pcl,
  input  wire        pda,
  input  wire        done_seen,
  input  wire        eot,
  input  wire        en_tl,
  input  wire        dis_tl,
  input  wire        cfg_upd,
  input  wire        done_clr,
  input  wire        err_inj,
  input  wire        rd0_seen,
  output wire        chk_err,      // combinational, after the current line (as the hand port)
  output wire [7:0]  n_compared,
  output wire [7:0]  n_ignored,
  output wire        item_valid,
  output wire        oos           // the result is void: a flag of the model, or err_inj
);
  reg  [13:0] act;
  reg         q_inj;
  always @* begin
    act = 14'd0;
    if (!rst_n) begin
      act[A_IE] = 1'b1; act[A_SIZE] = 1'b1; act[A_PREDIV] = 1'b1; act[A_DATA0] = 1'b1; act[A_DATA1] = 1'b1;
      act[A_CTRL] = 1'b1; act[A_AGENT] = cfg_upd;
    end else begin
      act[A_AGENT] = cfg_upd; act[A_EN] = en_tl; act[A_RD0] = rd0_seen; act[A_RD1] = done_seen;
      act[A_CD1] = done_seen; act[A_DIS] = dis_tl; act[A_CD0] = done_clr;
    end
  end
  wire [1:0] cyc;
  wire       flag;
  `PGD_MODEL #(.REV(REV)) u_model (
    .clk(clk), .rst_n(rst_n), .prediv(prediv), .len(len), .reps(reps), .data(data), .polarity(polarity),
    .inact_pcl(inact_pcl), .inact_pda(inact_pda), .chk_prediv(1'b0), .pcl(rst_n & pcl), .pda(rst_n & pda),
    .act(act), .eot(rst_n & eot),
    .chk_err(), .err_early(), .n_items(), .n_compared(), .n_ignored(), .cyc_items(), .item_early(), .item_len(),
    .item_bits(), .flag_unmod(), .flag_ovf(), .flag_sched(), .flag_slot(),
    .chk_err_c(chk_err), .n_compared_c(n_compared), .n_ignored_c(n_ignored), .cyc_items_c(cyc), .flag_c(flag));
  always @(posedge clk) q_inj <= rst_n ? (q_inj | err_inj) : 1'b0;
  assign item_valid = |cyc;
  assign oos = flag | q_inj | (rst_n & err_inj);
endmodule
`default_nettype wire
