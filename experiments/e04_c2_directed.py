#!/usr/bin/env python3
"""E04: directed check of the re-derived C2/C3 trigger on the counterexamples of docs/AUDIT_E04.md
(Section 2.3) and on boundary pairs.  Original RTL, real UVM classes (default replay mode),
sequential, one private file per run.  Writes results/e04/c2_directed.json."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
import e04_c2_trigger as M
T = M.T
PH = dict(dc_a=0x4000, dc_b=0xC000, phase_delay=0xAAAA)          # pwm_phase_vseq channels 2 and 5
CASES = [  # label, cfg overrides, c, e, k_c, k_e
    ("pwm_phase-like X=7 Y=11, k_e=4, G=8", dict(PH, blink_x=7, blink_y=11), 8, 16, 4, 4),
    ("pwm_phase-like X=15 Y=23, k_e=4, G=10", dict(PH, blink_x=15, blink_y=23), 8, 18, 4, 4),
    ("pwm_phase-like X=11 Y=17, k_e=4, G=14", dict(PH, blink_x=11, blink_y=17), 8, 22, 3, 4),
    ("pwm_phase-like X=7 Y=11, k_e=4, G=9 (odd gap)", dict(PH, blink_x=7, blink_y=11), 8, 17, 4, 4),
    ("pwm_phase-like X=7 Y=11, k_e=3, G=8", dict(PH, blink_x=7, blink_y=11), 8, 16, 3, 3),
    ("pwm_phase-like X=7 Y=11, k_e=4, G=8, phase delay 0x5555 (channels 1, 4)", dict(PH, blink_x=7, blink_y=11, phase_delay=0x5555), 8, 16, 4, 4),
    ("X=1000 Y=3000, phase 0x8000, k_e=4, G=12", dict(dc_a=0x8000, dc_b=0, phase_delay=0x8000, blink_x=1000, blink_y=3000), 8, 20, 4, 4),
    ("X=4 Y=5, phase 0, k_e=3, G=7 (audit: L=3, accepted)", dict(dc_a=0x8000, dc_b=0, blink_x=4, blink_y=5), 8, 15, 3, 3),
    ("X=4 Y=5, phase 0, k_e=4, G=8", dict(dc_a=0x8000, dc_b=0, blink_x=4, blink_y=5), 8, 16, 4, 4),
    ("X=4 Y=5, phase 0x8000, k_e=3, G=6", dict(dc_a=0x8000, dc_b=0, phase_delay=0x8000, blink_x=4, blink_y=5), 8, 14, 3, 3),
    ("X=7 Y=7, phase 0, k_e=4, G=8 (lag 3, both phases >= 8)", dict(dc_a=0x8000, dc_b=0, blink_x=7, blink_y=7), 8, 16, 4, 4),
    ("X=7 Y=7, phase 0x8000, k_e=4, G=8 (lag 4)", dict(dc_a=0x8000, dc_b=0, phase_delay=0x8000, blink_x=7, blink_y=7), 8, 16, 4, 4),
    ("X=20 Y=30, phase 0x8000, k_e=4, G=5 (lag 2)", dict(dc_a=0x8000, dc_b=0, phase_delay=0x8000, blink_x=20, blink_y=30), 8, 13, 4, 4),
    ("X=0 Y=9, phase 0, k_e=3, G=4", dict(dc_a=0x8000, dc_b=0, blink_x=0, blink_y=9), 8, 12, 3, 3),
    ("X=7 Y=0, phase 0, k_e=3, G=4", dict(dc_a=0x8000, dc_b=0, blink_x=7, blink_y=0), 8, 12, 3, 3),
    ("X=7 Y=0, phase 0, k_e=3, G=3 (lag 0)", dict(dc_a=0x8000, dc_b=0, blink_x=7, blink_y=0), 8, 11, 3, 3),
]
rows = []
print("| Case | `L` | `phi` | Lag `D` (formula / measured) | Predicted | Real classes | Port |\n|---|---|---|---|---|---|---|")
for i, (label, o, ca, ea, kc, ke) in enumerate(CASES):
    c = dict(T.CFG_DEFAULT, clk_div=0, dc_resn=0, blink_en=1, **o)
    n = ea + (3 * (c["blink_x"] + c["blink_y"] + 2) + 12) * 2 + 8
    r = M.one((i, c, ca, ea, kc, ke, n, True))
    r["label"] = label; r["D_formula"] = M.lag_formula_p2(r["G"], ke, r["phi"]); r["predicted"] = M.rule(c["blink_x"], c["blink_y"], r["D_formula"])
    rows.append(r)
    print(f"| {label} | {r['L']} | {r['phi']} | {r['D_formula']} / {r['D']} | {r['predicted'] or 'accept'} | {r['uvm']} ({r['uvm_compared']} compared) | {r['port']} |")
(ROOT / "results/e04/c2_directed.json").write_text(json.dumps(rows, indent=1))
