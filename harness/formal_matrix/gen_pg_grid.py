#!/usr/bin/env python3
"""Generate harness/formal_matrix/pg_grid.sv: the pre-registered grid of the PATTGEN soundness matrix
(experiment E09, revision 2; registration results/e09/PREREG_GRID.md).

Nodes: the 8 values of (POLARITY, INACTIVE_LEVEL_PCL, INACTIVE_LEVEL_PDA) of the programmed
configuration, named N<p><c><d>.  Cells per node: the tier P parameters of gen_pg_matrix.py at the
levels P, PQ, PD, with the direction sub-cells of PREDIV, LEN, REPS and EARLY.  The value sub-cells of
POL, IPCL and IPDA are omitted: inside a node the changed field has one value.

  gen_pg_grid.py            # rewrites pg_grid.sv next to this file
"""
import pathlib
HERE = pathlib.Path(__file__).resolve().parent
MUT = [(1, "PREDIV"), (2, "POL"), (3, "DATA"), (4, "LEN"), (5, "REPS"), (6, "IPCL"), (7, "IPDA"),
       (8, "EARLY"), (9, "DONE"), (10, "NODIS")]
SUB = {"PREDIV": [("lt", "prediv2 < prediv"), ("gt", "prediv2 > prediv")],
       "LEN":    [("lt", "len2 < len"), ("gt", "len2 > len")],
       "REPS":   [("lt", "reps2 < reps"), ("gt", "reps2 > reps")],
       "EARLY":  [("d1", "early_d == 2'd1"), ("d2", "early_d == 2'd2")]}
LEVELS = (("P", "twc"), ("PQ", "twq"), ("PD", "twd"))
NODES = [(p, c, d) for p in (0, 1) for c in (0, 1) for d in (0, 1)]


def node_name(n):
    return "N%d%d%d" % n


def node_cond(n):
    return "(polarity == 1'b%d && inact_pcl == 1'b%d && inact_pda == 1'b%d)" % n


def base_cells():
    """(cell name without node, msel, condition without node)"""
    out = []
    for k, name in MUT:
        for tier, tw in LEVELS:
            out.append((f"{tier}_{name}", k, f"{tw} && msel == 4'd{k}"))
            for suf, cond in SUB.get(name, []):
                out.append((f"{tier}_{name}_{suf}", k, f"{tw} && msel == 4'd{k} && ({cond})"))
    return out


def cells():
    return [(f"{node_name(n)}_{c}", k, f"{node_cond(n)} && {cond}") for n in NODES for c, k, cond in base_cells()]


def main():
    cov, ctl = [], []
    for name, _, cond in cells():
        cov.append(f"    e_{name}: cover (esc && {cond});")
        cov.append(f"    v_{name}: cover (opp && {cond});")
    for n in NODES:
        ctl.append(f"    c_max_{node_name(n)}: cover (fin && !sv_e && !spec_viol && {node_cond(n)} && "
                   "prediv == `P_MAX_PREDIV && len == `P_MAX_LEN && reps == `P_MAX_REPS && en_at == `P_MAX_EN_AT);")
    txt = (HERE / "pg_grid.sv.in").read_text().replace("//@COVERS@", "\n".join(cov)).replace("//@CONTROLS@", "\n".join(ctl))
    (HERE / "pg_grid.sv").write_text(txt)
    return len(cov) + len(ctl) + 2


if __name__ == "__main__":
    print(main(), "cover statements")
