#!/usr/bin/env python3
"""Generate harness/formal_matrix/pwm_matrix.sv, the product machine of the soundness matrix for
the PWM master scoreboard in plain mode (experiment E09, prototype; design:
docs/DESIGN_SOUNDNESS_MATRIX.md, Sections 5.3 and 12.2).

  gen_pwm_matrix.py            # rewrites pwm_matrix.sv next to this file
"""
import pathlib
HERE = pathlib.Path(__file__).resolve().parent
REQS = list(range(1, 27))
MUT = [(1, "RESN", "REQ-03, REQ-09"), (2, "PHASE", "REQ-06"), (3, "DUTY", "REQ-07, REQ-08, REQ-10"),
       (4, "INVERT", "REQ-13")]
SUB = {"RESN": [("lt", "dc_resn2 < dc_resn"), ("gt", "dc_resn2 > dc_resn")],
       "DUTY": [("lt", "dc_a2 < dc_a"), ("gt", "dc_a2 > dc_a")],
       "INVERT": [("to1", "!invert"), ("to0", "invert")]}


def cells():
    out = []
    for r in REQS:
        out.append((f"A{r:02d}", f"m0 && req_viol[{r - 1}]"))
    for k, name, _ in MUT:
        sel = f"msel == 3'd{k}"
        for tier, tw in (("P", "twc"), ("PD", "twd")):
            out.append((f"{tier}_{name}", f"{tw} && {sel}"))
            for suf, cond in SUB.get(name, []):
                out.append((f"{tier}_{name}_{suf}", f"{tw} && {sel} && ({cond})"))
    return out


def main():
    cov = []
    for name, cond in cells():
        cov.append(f"    e_{name}: cover (esc && {cond});")
        cov.append(f"    v_{name}: cover (opp && {cond});")
    txt = (HERE / "pwm_matrix.sv.in").read_text().replace("//@COVERS@", "\n".join(cov))
    (HERE / "pwm_matrix.sv").write_text(txt)
    print(f"{len(cov)} cover statements")


if __name__ == "__main__":
    main()
