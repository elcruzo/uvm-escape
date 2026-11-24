#!/usr/bin/env python3
"""E04: class S1 on configurations that pwm_perf_vseq generates (heartbeat, A = B = rand_dc,
X = Y = rand_blink).  Original RTL, real UVM classes (default replay mode), sequential, private
files under the system temp directory.  Writes results/e04/s1_perf_like.json."""
import json, pathlib, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "rtl_harness"), str(ROOT / "harness/replay"), str(ROOT / "spec")]
import trace as T, run_rtl as R, replay as RP
CASES = [  # label, clk_div, dc_resn, dc, blink, extra, cycles
    ("P=2", 0, 0, 0, 0xffff, {}, 2 * 65560),
    ("P=4 (CLK_DIV=1)", 1, 0, 0, 0xffff, {}, 4 * 65560),
    ("P=4 (DC_RESN=1), phase delay 0xFFFF", 0, 1, 0, 0xffff, dict(phase_delay=0xffff), 4 * 65560),
    ("P=6 (CLK_DIV=2)", 2, 0, 0, 0xffff, {}, 6 * 65560),
    ("P=2, A=B=0xFFFF", 0, 0, 0xffff, 0xffff, {}, 2 * 65560),
    ("P=2, X=Y=0", 0, 0, 0, 0, {}, 2 * 65560),
    ("P=2, blink without heartbeat", 0, 0, 0, 0xffff, dict(htbt_en=0), 2 * 65560),
]
rows = []
d = pathlib.Path(tempfile.mkdtemp(prefix="e04_s1_"))
print("| Configuration (heartbeat, `A = B = 0`, `X = Y = 0xFFFF` unless stated) | Verdict | `n_items / n_compared` | Fatal at cycle |\n|---|---|---|---|")
for i, (label, div, resn, dc, bl, extra, n) in enumerate(CASES):
    c = dict(T.CFG_DEFAULT, clk_div=div, dc_resn=resn, blink_en=1, htbt_en=1, dc_a=dc, dc_b=dc, blink_x=bl, blink_y=bl); c.update(extra)
    tr = R.run(c, n, 8, "master", out=d / f"s1_{i}.rtl", en_wr_at=15)
    f = d / f"s1_{i}.txt"; T.write(f, tr)
    j = RP.run(str(f), "master", 12, 5)
    rep = (j.get("reports") or [""])[0]; cyc = rep.split("cycle=")[1].split()[0] if "cycle=" in rep else "-"
    rows.append(dict(label=label, cfg=c, verdict=j["verdict"], n_items=j.get("n_items"), n_compared=j.get("n_compared"), fatal_cycle=cyc))
    print(f"| {label} | {j['verdict']} | {j.get('n_items')} / {j.get('n_compared')} | {cyc} |", flush=True)
    f.unlink(); (d / f"s1_{i}.rtl").unlink()
(ROOT / "results/e04/s1_perf_like.json").write_text(json.dumps(rows, indent=1))
