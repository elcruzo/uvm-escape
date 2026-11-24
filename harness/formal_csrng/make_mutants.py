#!/usr/bin/env python3
"""Generator of the RTL mutants of experiment E08.

  make_mutants.py            # write rtl_harness/csrng/mutants/e08_<name>_<m|e>/
  make_mutants.py --list

Each mutant is a copy of ONE artifact RTL file with the textual substitutions listed below (each
pattern must occur exactly once), plus base.txt, DESCRIPTION.txt and mutant.diff, in the layout
rtl_harness/csrng/README.md Section 7 prescribes.  The artifacts are not edited.

PLAUS: "plausible" = a single statement changed in a way a design error could produce (ack_twice
is an added assignment and is borderline: docs/AUDIT_E08.md Section 4.1);
"contrived" = constructed so that the deviation falls where the checker does not look.
"""
from __future__ import annotations
import difflib, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
ART = {"m": ROOT / "artifacts/opentitan_csrng/master/rtl", "e": ROOT / "artifacts/opentitan_csrng/earlgrey_1.0.0/rtl"}
OUT = ROOT / "rtl_harness/csrng/mutants"
ACK2 = ("endmodule", "  // MUTANT: second acknowledgement cycle\n  logic cmd_ack_q2;\n"
        "  always_ff @(posedge clk_i) cmd_ack_q2 <= cmd_ack_q;\nendmodule")
WAITF = ("endmodule", "  // MUTANT: word waited for ready in the previous cycle\n  logic gb_wait_q;\n"
         "  always_ff @(posedge clk_i) gb_wait_q <= genbits_vld_o && !genbits_rdy_i;\nendmodule")

# name -> dict(mech, plaus, what, m=(file, [(old, new), ...]), e=(...))
M = {
    "gen_extra": dict(
        mech="K1", plaus="plausible", what="A Generate produces glen + 1 blocks (count of remaining requests initialised one too high).",
        m=("csrng_ctr_drbg.sv", [("          core_data.gen_ctr = cmd_req_glen_i;", "          core_data.gen_ctr = cmd_req_glen_i + 1'b1;  // MUTANT")]),
        e=("csrng_cmd_stage.sv", [("    .set_cnt_i(sfifo_cmd_rdata[12+:GenBitsCntrWidth]),", "    .set_cnt_i(sfifo_cmd_rdata[12+:GenBitsCntrWidth] + 1'b1),  // MUTANT")])),
    "ack_early": dict(
        mech="K2", plaus="plausible", what="A Generate is acknowledged when its last block has been produced, without waiting for the genbits FIFO to drain.",
        m=("csrng_cmd_stage.sv", [("            if (!sfifo_genbits_rvld) begin", "            if (1'b1) begin  // MUTANT: was (!sfifo_genbits_rvld)")]),
        e=("csrng_cmd_stage.sv", [("            if (!sfifo_genbits_full) begin", "            if (!sfifo_genbits_full || cmd_gen_cnt == '0) begin  // MUTANT")])),
    "ack_twice": dict(
        mech="K2", plaus="plausible", what="A Generate is acknowledged when the state database acknowledges its last block and again when the genbits FIFO has drained.",
        m=("csrng_cmd_stage.sv", [("            if (gen_ongoing_q) begin\n              state_d = GenReq;\n            end else begin\n              // Ack for the non-gen request case.",
                                   "            if (gen_ongoing_q) begin\n              state_d = GenReq;\n              cmd_final_ack = (cmd_gen_cnt_i == GenBitsCtrWidth'(1));  // MUTANT\n            end else begin\n              // Ack for the non-gen request case.")]),
        e=("csrng_cmd_stage.sv", [("            // receiving the ACK from the state database (from csrng_ctr_drbg_gen).\n            state_d = GenReq;",
                                   "            // receiving the ACK from the state database (from csrng_ctr_drbg_gen).\n            state_d = GenReq;\n            cmd_final_ack = cmd_gen_flag_q && (cmd_gen_cnt == '0);  // MUTANT")])),
    "ack_wide": dict(
        mech="K2", plaus="contrived", what="The acknowledgement pulse is two cycles wide (one added flop, one changed assignment; the same footprint as fips_wait: docs/AUDIT_E08.md Section 4.1).",
        m=("csrng_cmd_stage.sv", [("  assign cmd_stage_ack_o = cmd_ack_q;", "  assign cmd_stage_ack_o = cmd_ack_q || cmd_ack_q2;  // MUTANT"), ACK2]),
        e=("csrng_cmd_stage.sv", [("  assign cmd_stage_ack_o = cmd_ack_q;", "  assign cmd_stage_ack_o = cmd_ack_q || cmd_ack_q2;  // MUTANT"), ACK2])),
    "ack_gated": dict(
        mech="K2", plaus="plausible", what="The acknowledgement is gated with genbits_ready: it is dropped when the requester is not ready on the genbits bus.",
        m=("csrng_cmd_stage.sv", [("  assign cmd_stage_ack_o = cmd_ack_q;", "  assign cmd_stage_ack_o = cmd_ack_q && genbits_rdy_i;  // MUTANT")]),
        e=("csrng_cmd_stage.sv", [("  assign cmd_stage_ack_o = cmd_ack_q;", "  assign cmd_stage_ack_o = cmd_ack_q && genbits_rdy_i;  // MUTANT")])),
    "sts_ack_only": dict(
        mech="K3", plaus="contrived", what="In the acknowledgement cycle the status output is taken from the combinational error-status mux (default INVALID_ACMD); in every other cycle from the status register.",
        m=("csrng_cmd_stage.sv", [("  assign cmd_stage_ack_sts_o = cmd_ack_sts_q;", "  assign cmd_stage_ack_sts_o = cmd_ack_q ? err_sts : cmd_ack_sts_q;  // MUTANT")]),
        e=("csrng_cmd_stage.sv", [("  assign cmd_stage_ack_sts_o = cmd_ack_sts_q;", "  assign cmd_stage_ack_sts_o = cmd_ack_q ? err_sts : cmd_ack_sts_q;  // MUTANT")])),
    "fips_wait": dict(
        mech="K4", plaus="contrived", what="genbits_fips is driven to 0 from the second cycle in which a word waits for genbits_ready (one added flop, one changed assignment).",
        m=("csrng_cmd_stage.sv", [("  assign {genbits_fips_o, genbits_bus_o} = sfifo_genbits_rdata;",
                                   "  assign genbits_bus_o  = sfifo_genbits_rdata[BlkLen-1:0];  // MUTANT\n  assign genbits_fips_o = sfifo_genbits_rdata[BlkLen] && !gb_wait_q;"), WAITF]),
        e=("csrng_cmd_stage.sv", [("  assign {genbits_fips_o, genbits_bus_o} = sfifo_genbits_rdata;",
                                   "  assign genbits_bus_o  = sfifo_genbits_rdata[127:0];  // MUTANT\n  assign genbits_fips_o = sfifo_genbits_rdata[128] && !gb_wait_q;"), WAITF])),
}


def names():
    return [f"e08_{n}_{v}" for n in M for v in ("m", "e")]


def make():
    made = []
    for n, d in M.items():
        for v in ("m", "e"):
            fname, subs = d[v]
            src = (ART[v] / fname).read_text()
            new = src
            for old, rep in subs:
                if old == "endmodule":
                    k = new.rindex("endmodule")
                    new = new[:k] + rep + new[k + len("endmodule"):]
                    continue
                if new.count(old) != 1:
                    raise SystemExit(f"{n}_{v}: pattern occurs {new.count(old)} times: {old[:60]!r}")
                new = new.replace(old, rep)
            o = OUT / f"e08_{n}_{v}"
            o.mkdir(parents=True, exist_ok=True)
            if not (o / fname).exists() or (o / fname).read_text() != new:   # keep the mtime of an unchanged file
                (o / fname).write_text(new)
            (o / "base.txt").write_text("master\n" if v == "m" else "eg\n")
            (o / "DESCRIPTION.txt").write_text(f"{fname} ({'master' if v == 'm' else 'earlgrey_1.0.0'}): {d['what']}\n"
                                               f"Mechanism: {d['mech']}. Plausibility: {d['plaus']}. Experiment E08 (docs/RESULTS_E08.md).\n")
            diff = "".join(difflib.unified_diff(src.splitlines(True), new.splitlines(True), f"a/{fname}", f"b/{fname}", n=0))
            (o / "mutant.diff").write_text(diff)
            made.append(o.name)
    return made


if __name__ == "__main__":
    if "--list" in sys.argv:
        print("\n".join(names()))
    else:
        print("\n".join(make()))
