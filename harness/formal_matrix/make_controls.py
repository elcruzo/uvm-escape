#!/usr/bin/env python3
"""Planted-defect control models for the soundness matrix (experiment E09).

Writes modified COPIES of the two PATTGEN checker ports to build/formal_matrix/ctl_<defect>/.
The files under checker_models/ are not changed.  Each defect removes exactly one statement.

  nocmp   the per-bit comparison of a sampled bit with the expectation
          (`if (sbit != data[bc_l_n]) bad_n = 1'b1;`; scoreboard compare, S:258-260 / eg S:205-207)
  noeot   the end-of-test report of a non-empty expectation queue
          (`if (exp_cnt_n != 4'd0) err_eot_exp_n = 1'b1;`; check_phase S:76 / eg S:249)
  both    nocmp and noeot
"""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / "checker_models/pattgen"
B = ROOT / "build/formal_matrix"
DEFECTS = {
    "nocmp": [("      if (sbit != data[bc_l_n]) bad_n = 1'b1; \\\n", "      /* planted defect: bit comparison removed */ \\\n")],
    "noeot": [("      if (exp_cnt_n != 4'd0) err_eot_exp_n  = 1'b1;\n", "      /* planted defect: exp_item_q report removed */\n")],
}
DEFECTS["both"] = DEFECTS["nocmp"] + DEFECTS["noeot"]


def make(defect):
    d = B / f"ctl_{defect}"; d.mkdir(parents=True, exist_ok=True)
    for f in ("pattgen_checker_master.sv", "pattgen_checker_eg.sv"):
        t = (SRC / f).read_text()
        for old, new in DEFECTS[defect]:
            assert t.count(old) == 1, (f, old)
            t = t.replace(old, new)
        (d / f).write_text(t)
    return d


if __name__ == "__main__":
    for k in (sys.argv[1:] or DEFECTS):
        print(make(k))
