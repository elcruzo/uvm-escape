#!/usr/bin/env python3
"""Generate the PATTGEN RTL mutants of experiment E06.

  make_mutants.py            writes rtl_harness/pattgen/mutants/e06_<name>_<m|e>/{pattgen_chan.sv,base.txt,MUTATION.txt}

Each mutant is the unmodified pattgen_chan.sv of one version (artifacts/opentitan_pattgen/<v>/rtl/)
with one textual substitution.  The artifact is not edited.  `_m` = base master, `_e` = base
earlgrey_1.0.0.  MUTANTS maps name -> (class of docs/RESULTS_E06.md, description, substitutions);
a substitution is (regular expression, replacement, expected number of matches per version).
"""
from __future__ import annotations
import pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
ART = {"m": ROOT / "artifacts/opentitan_pattgen/master/rtl/pattgen_chan.sv",
       "e": ROOT / "artifacts/opentitan_pattgen/earlgrey_1.0.0/rtl/pattgen_chan.sv"}
BASE = {"m": "master", "e": "eg"}
OUT = ROOT / "rtl_harness/pattgen/mutants"

ROLL = r"\(clk_cnt_q == prediv_q\)"
MUTANTS = {
    "pcl_period": ("E1, E2", "pcl half period is PREDIV+2 cycles instead of PREDIV+1",
                   [(ROLL, "(clk_cnt_q == prediv_q + 32'h1)", {"m": 1, "e": 3})]),
    "pcl_first_half": ("E1", "the first half period is one cycle short when PREDIV != 0 (divider starts at 1)",
                       [(r"assign clk_cnt_d = \(!enable\) \? 32'h0:",
                         "assign clk_cnt_d = (!enable) ? ((ctrl_i.prediv != 32'h0) ? 32'h1 : 32'h0) :", {"m": 1, "e": 1})]),
    "pda_half": ("E2", "pda is inverted during the half period before the sampling edge",
                 [(r"pda_o <= active \? data_q\[bit_cnt_q\]",
                   "pda_o <= active ? (pcl_int_q ? data_q[bit_cnt_q] : ~data_q[bit_cnt_q])", {"m": 1, "e": 1})]),
    "extra_rep": ("E3", "the pattern is sent REPS+2 times",
                  [(r"\(rep_cnt_q == reps_q\)", "(rep_cnt_q == reps_q + 10'h1)", {"m": 2, "e": 2})]),
    "pda_idle_inv": ("E4", "pda shows the inverted inactive level whenever the channel is not sending",
                     [(r": inactive_level_pda_q;", ": ~inactive_level_pda_q;", {"m": 1, "e": 1})]),
    "pcl_idle_end": ("E3", "pcl shows the inverted inactive level after completion",
                     [(r": inactive_level_pcl_q;", ": (complete_q ? ~inactive_level_pcl_q : inactive_level_pcl_q);",
                       {"m": 1, "e": 1})]),
    "pcl_idle_polarity": ("E3", "pcl idles at POLARITY instead of INACTIVE_LEVEL_PCL",
                          [(r": inactive_level_pcl_q;", ": polarity_q;", {"m": 1, "e": 1})]),
    "done_early": ("E5", "the done event is raised at the start of the last bit slot",
                   [(r"assign event_done_o = complete_q & ~complete_q2;",
                     "logic e06_lb, e06_lb_q;\n"
                     "  assign e06_lb = enable & active & ~complete_q & (rep_cnt_q == reps_q) & (bit_cnt_q == len_q);\n"
                     "  always_ff @(posedge clk_i or negedge rst_ni) begin\n"
                     "    if (!rst_ni) e06_lb_q <= 1'b0; else e06_lb_q <= e06_lb;\n"
                     "  end\n"
                     "  assign event_done_o = e06_lb & ~e06_lb_q;", {"m": 1, "e": 1})]),
    "pda_after_dis": ("E7", "pda shows the inverted inactive level after the channel has been disabled",
                      [(r"  logic        active, active_d, active_q;",
                        "  logic        active, active_d, active_q;\n"
                        "  logic        e06_seen_q;\n"
                        "  always_ff @(posedge clk_i or negedge rst_ni) begin\n"
                        "    if (!rst_ni) e06_seen_q <= 1'b0; else if (ctrl_i.enable) e06_seen_q <= 1'b1;\n"
                        "  end", {"m": 1, "e": 1}),
                       (r": inactive_level_pda_q;", ": (inactive_level_pda_q ^ (e06_seen_q & ~enable));", {"m": 1, "e": 1})]),
    # Controls: faults the checker must reject.
    "ctl_bit_order": ("control", "bits are sent from index LEN down to 0",
                      [(r"pda_o <= active \? data_q\[bit_cnt_q\]", "pda_o <= active ? data_q[len_q - bit_cnt_q]", {"m": 1, "e": 1})]),
    "ctl_short": ("control", "the pattern ends one repetition early when REPS != 0",
                  [(r"assign complete_en = \(rep_cnt_en & \(rep_cnt_q == reps_q\)\)",
                    "assign complete_en = (rep_cnt_en & (rep_cnt_q + 10'h1 >= reps_q))", {"m": 1, "e": 1})]),
}


def make(names=None):
    made = []
    for name, (cls, desc, subs) in MUTANTS.items():
        if names and name not in names:
            continue
        for v in ("m", "e"):
            src = ART[v].read_text()
            for pat, rep, cnt in subs:
                src, n = re.subn(pat, lambda m, rep=rep: rep, src)
                if n != cnt[v]:
                    sys.exit(f"{name}_{v}: pattern {pat!r} matched {n} times, expected {cnt[v]}")
            d = OUT / f"e06_{name}_{v}"
            d.mkdir(parents=True, exist_ok=True)
            f = d / "pattgen_chan.sv"
            if not f.exists() or f.read_text() != src:
                f.write_text(src)
            (d / "base.txt").write_text(BASE[v] + "\n")
            (d / "MUTATION.txt").write_text(f"class: {cls}\n{desc}\nbase: {ART[v].relative_to(ROOT)}\n" +
                                            "".join(f"s/{p}/{r}/\n" for p, r, _ in subs))
            made.append(d.name)
    return made


if __name__ == "__main__":
    print("\n".join(make(sys.argv[1:] or None)))
