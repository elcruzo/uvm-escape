#!/usr/bin/env python3
"""Generator of the RTL mutants of experiment E07 (rtl_harness/spi_host/mutants/e07_<name>_<m|e>/).

Each mutant is the unmodified RTL file of its version with the substitutions listed in MUTANTS
(each must match exactly once), written with base.txt and MUTATION.txt.  `plausible` states
whether the fault is a small slip a designer could make (True) or a constructed one (False).
"""
from __future__ import annotations
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
ART = {"m": ROOT / "artifacts/opentitan_spi_host/master/rtl", "e": ROOT / "artifacts/opentitan_spi_host/earlgrey_1.0.0/rtl"}
MUT = ROOT / "rtl_harness/spi_host/mutants"
FSM, TOP, SR = "spi_host_fsm.sv", "spi_host.sv", "spi_host_shift_register.sv"

# name: (file, [(old, new)], mechanism, plausible, description)
MUTANTS = {
    "lead_ignored": (FSM, [("WaitLead: begin\n           wait_cntr_d = csnlead;", "WaitLead: begin\n           wait_cntr_d = 4'h0;")],
                     "K1", True, "the lead counter ignores CONFIGOPTS.CSNLEAD (lead = one half period)"),
    "trail_ignored": (FSM, [("WaitTrail: begin\n           wait_cntr_d = csntrail;", "WaitTrail: begin\n           wait_cntr_d = 4'h0;")],
                      "K2", True, "the trail counter ignores CONFIGOPTS.CSNTRAIL"),
    "idle_ignored": (FSM, [("WaitIdle: begin\n           wait_cntr_d = csnidle;", "WaitIdle: begin\n           wait_cntr_d = 4'h0;")],
                     "K3", True, "the idle counter ignores CONFIGOPTS.CSNIDLE between commands"),
    "clkdiv_ignored": (FSM, [("(clk_cntr_q == 16'h0) ? clkdiv :", "(clk_cntr_q == 16'h0) ? 16'h0 :")],
                       "K4a (class-R finding, not an escape: docs/AUDIT_E07.md R1)", True, "the clock counter reloads 0 instead of CLKDIV: every half period after the first is one core cycle"),
    "clkdiv_plus1": (FSM, [("(clk_cntr_q == 16'h0) ? clkdiv :", "(clk_cntr_q == 16'h0) ? clkdiv + 16'h1 :")],
                     "K4b (stricter reading STRETCH = 0)", True, "the clock counter reloads CLKDIV + 1: every half period after the first is one core cycle longer"),
    "sck_idle_inv": (FSM, [("assign sck_d = cpol ? (state_d != InternalClkHigh) :\n                        (state_d == InternalClkHigh);",
                            "assign sck_d = (cpol ^ (state_d == Idle)) ? (state_d != InternalClkHigh) :\n                        (state_d == InternalClkHigh);")],
                     "K5a", False, "SCK takes the level opposite to CPOL while the FSM is in state Idle"),
    "sck_idle_csb": (FSM, [("assign sck_d = cpol ? (state_d != InternalClkHigh) :", "assign sck_d = (cpol & ~csb_single_d) ? (state_d != InternalClkHigh) :")],
                     "K5a (race-flagged only, not counted)", True, "CPOL is applied only while CSB is asserted: SCK idles low for CPOL = 1 (SCK edge on the lines of the CSB edges)"),
    "oe_open_drain": (TOP, [("assign sd_en     = output_en ? sd_en_core : 4'h0;", "assign sd_en     = output_en ? (sd_en_core & ~sd_out) : 4'h0;")],
                      "K6a (single line, shaped to the bench: the enable is removed where the pull-up restores the level)", True, "sd outputs are enabled only while they drive 0 (open-drain behaviour)"),
    "oe_sd32_on": (FSM, [("          sd_en_o[1]   = 1'b0;\n          sd_en_o[3:2] = 2'b00;", "          sd_en_o[1]   = 1'b0;\n          sd_en_o[3:2] = 2'b11;")],
                   "K6c (class-R finding, not an escape: docs/AUDIT_E07.md R2)", True, "sd[3:2] are driven in Standard mode"),
    "sd_o_late": (TOP, [("  assign cio_sd_o     = passthrough_en ? pt_sd_out : sd_out;",
                         "  logic sd0_dly_q;\n  always_ff @(posedge clk_i) sd0_dly_q <= sd_out[0];\n"
                         "  assign cio_sd_o     = passthrough_en ? pt_sd_out : {sd_out[3:1], sd0_dly_q};")],
                  "K9 (stricter reading SD_SKEW = 0; default-reading violations are race-dependent)", False, "sd[0] passes through one additional flop (launch one core cycle late)"),
    "active_stuck0": (FSM, [("assign active_o   = ~is_idle;", "assign active_o   = 1'b0;")],
                      "K7b (withdrawn as an escape: docs/AUDIT_E07.md R3; the regression checks the bit at spi_host_event_vseq.sv:43)", True, "STATUS.ACTIVE is never set"),
    "ctl_bit_order": (SR, [("(speed_i == Standard) ? {3'b000, sr_q[7]}   :", "(speed_i == Standard) ? {3'b000, sr_q[6]}   :")],
                      "control", True, "Standard mode transmits bit 6 of the shift register instead of bit 7"),
    "ctl_trail_long": (FSM, [("WaitTrail: begin\n           wait_cntr_d = csntrail;", "WaitTrail: begin\n           wait_cntr_d = csntrail + 4'h1;")],
                       "control (master)", True, "the trail is one half period longer than the unmodified design's"),
}


def make(names=None):
    made = []
    for name, (fn, subs, mech, plaus, desc) in MUTANTS.items():
        if names and name not in names:
            continue
        for v in ("m", "e"):
            src = (ART[v] / fn).read_text()
            out = src
            for old, new in subs:
                if out.count(old) != 1:
                    sys.exit(f"{name}_{v}: {old!r} occurs {out.count(old)} times in {fn}")
                out = out.replace(old, new)
            d = MUT / f"e07_{name}_{v}"
            d.mkdir(parents=True, exist_ok=True)
            if not (d / fn).exists() or (d / fn).read_text() != out:
                (d / fn).write_text(out)
            (d / "base.txt").write_text("master\n" if v == "m" else "eg\n")
            (d / "MUTATION.txt").write_text(
                f"E07 mutant {name} ({'master' if v == 'm' else 'earlgrey_1.0.0'}). Mechanism: {mech}. "
                f"Plausible single fault: {'yes' if plaus else 'no (contrived)'}.\nFile: {fn}. {desc}.\n" +
                "".join(f"  original: {o!r}\n  mutant:   {n!r}\n" for o, n in subs))
            made.append(d.name)
    return made


if __name__ == "__main__":
    print("\n".join(make(sys.argv[1:] or None)))
