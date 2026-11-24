#!/usr/bin/env python3
"""Generate harness/formal_matrix/pg_matrix.sv, the product machine of the requirement-by-requirement
soundness matrix for PATTGEN (experiment E09; design: docs/DESIGN_SOUNDNESS_MATRIX.md).

The cover statements are generated from the two tables below so that every cell has its escape
cover (e_<cell>) and its vacuity cover (v_<cell>) with the same antecedent.

  gen_pg_matrix.py            # rewrites pg_matrix.sv next to this file
"""
import pathlib
HERE = pathlib.Path(__file__).resolve().parent

# Tier A: attribution cells.  One per requirement bit of the specification layer.
REQS = list(range(1, 16))

# Tier P: single-parameter cells.  (msel value, name, requirement(s) that cite the parameter)
MUT = [(1, "PREDIV", "REQ-01"), (2, "POL", "REQ-02"), (3, "DATA", "REQ-03/04"), (4, "LEN", "REQ-05"),
       (5, "REPS", "REQ-06"), (6, "IPCL", "REQ-07/08 (pcl)"), (7, "IPDA", "REQ-07/08 (pda)"),
       (8, "EARLY", "REQ-10"), (9, "DONE", "REQ-13"), (10, "NODIS", "REQ-12")]
# Sub-cells on documented parameters: (suffix, condition)
SUB = {
    "PREDIV": [("lt", "prediv2 < prediv"), ("gt", "prediv2 > prediv")],
    "LEN":    [("lt", "len2 < len"), ("gt", "len2 > len")],
    "REPS":   [("lt", "reps2 < reps"), ("gt", "reps2 > reps")],
    "POL":    [("to1", "!polarity"), ("to0", "polarity")],
    "IPCL":   [("to1", "!inact_pcl"), ("to0", "inact_pcl")],
    "IPDA":   [("to1", "!inact_pda"), ("to0", "inact_pda")],
    "EARLY":  [("d1", "early_d == 2'd1"), ("d2", "early_d == 2'd2")],
}


def cells():
    out = []
    for r in REQS:
        out.append((f"A{r:02d}", f"m0 && req_e[{r - 1}]"))
        out.append((f"AN{r:02d}", f"m0 && req_e[{r - 1}] && nom_e"))
        out.append((f"AQ{r:02d}", f"m0 && req_e[{r - 1}] && quiet_q"))
    for k, name, _ in MUT:
        sel = f"msel == 4'd{k}"
        for tier, tw in (("P", "twc"), ("PQ", "twq"), ("PD", "twd")):
            out.append((f"{tier}_{name}", f"{tw} && {sel}"))
            for suf, cond in SUB.get(name, []):
                out.append((f"{tier}_{name}_{suf}", f"{tw} && {sel} && ({cond})"))
    return out


def main():
    cov = []
    for name, cond in cells():
        cov.append(f"    e_{name}: cover (esc && {cond});")
        cov.append(f"    v_{name}: cover (opp && {cond});")
    txt = (HERE / "pg_matrix.sv.in").read_text().replace("//@COVERS@", "\n".join(cov))
    (HERE / "pg_matrix.sv").write_text(txt)
    print(f"{len(cov)} cover statements")


if __name__ == "__main__":
    main()
