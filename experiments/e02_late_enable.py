#!/usr/bin/env python3
"""Experiment 02 — candidate false alarm of the master scoreboard on a late PWM_EN.

Stimulus: the real master RTL (Verilator), configured before the counter starts, with PWM_EN
taking effect `idle` whole pulse cycles plus `k` core cycles after the first pulse-cycle boundary
seen at the pin. Checker: the real, unmodified OpenTitan UVM pwm_monitor + pwm_scoreboard classes
(harness/replay), which observe the PWM_EN write `skew` core cycles before it takes effect in the
core domain (TL-UL address phase precedes the CDC'd register update) and the CFG write `skew`
cycles before CNTR_EN. Oracle: spec/pwm_spec_model.py.

A row is a FALSE ALARM when the oracle reports neither a specification violation nor a deviation
from a specification-silent default, and the real scoreboard rejects.

  e02_late_enable.py [--out results/e02_late_enable.json]
"""
import argparse, itertools, json, pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "rtl_harness"), str(ROOT / "spec"), str(ROOT / "checker_models")]
import run_rtl as R, pwm_spec_model as S  # noqa: E402

E = 12  # cycle at which CNTR_EN rises
# Scoreboard-side lead of each register write over the core-domain register update. The register
# CDC of the real bench gives 3 to 4 core cycles (harness/replay/AUDIT_01.md); 0 to 2 are kept
# as sensitivity points and are outside the physical range.
SKEWS = (0, 1, 2, 3, 4)
REALISTIC = (3, 4)
CONFIGS = {
    # The only pulse period short enough to be reachable by the regression's write-to-write latency
    # (harness/replay/AUDIT_01.md, Section 4): CLK_DIV=0, DC_RESN=0, DUTY_CYCLE.A >= 0x8000.
    "plain 50%, period 2":            dict(clk_div=0, dc_resn=0, dc_a=0x8000),
    "plain 50%, period 4":            dict(clk_div=0, dc_resn=1, dc_a=0x8000),
    "plain 25%, period 8":            dict(clk_div=0, dc_resn=2, dc_a=0x4000),
    "plain 50%, period 8, phase 1/4": dict(clk_div=1, dc_resn=1, dc_a=0x8000, phase_delay=0x4000),
    "plain 50%, period 4, inverted":  dict(clk_div=0, dc_resn=1, dc_a=0x8000, invert=1),
    "blink A=50% B=25% X=3 Y=3":      dict(clk_div=0, dc_resn=1, dc_a=0x8000, dc_b=0x4000, blink_en=1, blink_x=3, blink_y=3),
}


def replay(path, version, pwm_en_at, cfg_at):
    r = subprocess.run([sys.executable, str(ROOT / "harness/replay/replay.py"), str(path), "--version", version,
                        "--pwm-en-at", str(pwm_en_at), "--cfg-at", str(cfg_at)], capture_output=True, text=True)
    return json.loads(r.stdout[r.stdout.index("{"):])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=str(ROOT / "results/e02_late_enable.json"))
    a = ap.parse_args()
    tdir = ROOT / "results/e02_traces"; tdir.mkdir(parents=True, exist_ok=True)
    rows = []
    for (name, cfg), idle, skew in itertools.product(CONFIGS.items(), (0, 1, 2, 3, 4, 5, 6, 8, 10), SKEWS):
        P = (cfg["clk_div"] + 1) << (cfg["dc_resn"] + 1)
        for k in range(0, P, max(1, P // 4)):
            en_at = E + 2 + idle * P + k          # E+2: first pulse-cycle boundary at the pin
            f = tdir / f"{name.replace(' ', '_').replace('%', '').replace('/', '-').replace(',', '').replace('=', '')}_idle{idle}_k{k}.txt"
            tr = R.run(dict(cfg, en=1), en_at + 12 * P + 40, E, "master", out=f, en_wr_at=en_at)
            reqs, silent, _, _ = S.judge_trace(tr)
            j = replay(f, "master", en_at - skew, E - skew)
            rows.append(dict(config=name, period=P, idle_cycles=idle, k=k, skew=skew, en_at=en_at, trace=str(f.relative_to(ROOT)),
                             oracle=reqs, oracle_silent=silent, uvm_verdict=j["verdict"], n_items=j.get("n_items"), n_compared=j.get("n_compared"),
                             reports=j.get("reports", [])[:1], false_alarm=(not reqs and not silent and j["verdict"] == "REJECT")))
    pathlib.Path(a.out).write_text(json.dumps(rows, indent=1))
    print("runs", len(rows), "| oracle-legal", sum(not r["oracle"] for r in rows), "| silent-default deviations", sum(bool(r["oracle_silent"]) for r in rows), "| real-UVM REJECT", sum(r["uvm_verdict"] == "REJECT" for r in rows),
          "| FALSE ALARMS", sum(r["false_alarm"] for r in rows))
    real = [r for r in rows if r["skew"] in REALISTIC]
    print("realistic skew (3-4): runs", len(real), "| FALSE ALARMS", sum(r["false_alarm"] for r in real))
    print("\nfalse alarms / runs, by idle pulse cycles before PWM_EN (rows) and skew (columns %s):" % (SKEWS,))
    for idle in (0, 1, 2, 3, 4, 5, 6, 8, 10):
        print(f"  idle={idle:2d}: " + "  ".join(
            f"{sum(r['false_alarm'] for r in rows if r['idle_cycles']==idle and r['skew']==s):2d}/{sum(1 for r in rows if r['idle_cycles']==idle and r['skew']==s)}" for s in SKEWS))
    # Audit condition: five items processed before the scoreboard's PWM_EN write, G >= 5P + 3 + skew,
    # where G is the gap in core cycles between the CNTR_EN and PWM_EN register updates.
    def cond(r): return (r["en_at"] - E) >= 5 * r["period"] + 3 + r["skew"]
    print("\naudit condition G >= 5P+3+skew:  met -> false alarms %d/%d ; not met -> false alarms %d/%d" % (
        sum(r["false_alarm"] for r in rows if cond(r)), sum(1 for r in rows if cond(r)),
        sum(r["false_alarm"] for r in rows if not cond(r)), sum(1 for r in rows if not cond(r))))
    print("\nby configuration:")
    for name in CONFIGS:
        rr = [r for r in rows if r["config"] == name]
        rs = [r for r in rr if r["skew"] in REALISTIC]
        print(f"  {name:32s} false alarms {sum(r['false_alarm'] for r in rr):3d}/{len(rr)}   at realistic skew {sum(r['false_alarm'] for r in rs):3d}/{len(rs)}   oracle-illegal {sum(bool(r['oracle']) for r in rr)}")


if __name__ == "__main__":
    main()
