#!/usr/bin/env python3
"""E04: effect of the change suggested in lowRISC/opentitan#32615 on the E04 witnesses.

Private copy of the upstream/fix_eval method (nothing under upstream/ is read except the patched
scoreboard, which is copied): two replay binaries are built under build/e04_fix/,
  base : unmodified artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv
  fix  : the same file with the one added line `synchronized[ii] = 1'b0;` after line 167,
and every rejection witness of results/e04 plus fresh late-enable traces is replayed on both,
sequentially (one run at a time; each trace has its own file).

  python3 experiments/e04_fix_eval.py     -> results/e04/fix_eval.json, table on stdout
"""
import json, os, pathlib, shutil, subprocess, sys
sys.dont_write_bytecode = True
ROOT = pathlib.Path(__file__).resolve().parents[1]
W = ROOT / "build/e04_fix"
sys.path[:0] = [str(ROOT / "harness/replay"), str(ROOT / "tools"), str(ROOT / "rtl_harness"), str(ROOT / "spec")]
import replay as RP, trace as T, run_rtl as R, pwm_spec_model as S  # noqa: E402


def build(variant):
    mdir = W / variant
    exe = mdir / "replay_tb"
    if exe.exists():
        return exe
    defines, incdirs, files = RP.version_sources("master")
    if variant == "fix":
        pd = W / "patched"; pd.mkdir(parents=True, exist_ok=True)
        src = (ROOT / "artifacts/opentitan_pwm/master/dv/env/pwm_scoreboard.sv").read_text().splitlines(keepends=True)
        assert "int_dc[ii] = duty_cycle[ii].A;" in src[166], src[166]
        src.insert(167, "            synchronized[ii] = 1'b0;\n")
        (pd / "pwm_scoreboard.sv").write_text("".join(src))
        ref = ROOT / "upstream/fix_eval/patched/pwm_scoreboard.sv"
        assert not ref.exists() or ref.read_text() == "".join(src), "differs from upstream/fix_eval/patched"
        incdirs = [pd] + incdirs
    mdir.mkdir(parents=True, exist_ok=True)
    cmd = ["verilator", "--binary", "--timing", "-j", "3", "--timescale", "1ns/1ps", "-Wno-fatal", "-Wno-lint", "-Wno-style",
           "--top-module", "replay_tb", "-Mdir", str(mdir), "-o", "replay_tb", "-DUVM", "-DUVM_NO_DPI", "-CFLAGS", "-O1"]
    cmd += [f"+incdir+{d}" for d in incdirs] + [str(f) for f in files]
    r = subprocess.run(cmd, capture_output=True, text=True)
    (mdir / "build.log").write_text(r.stdout + r.stderr)
    if r.returncode != 0 or not exe.exists():
        raise SystemExit(f"build of {variant} failed, see {mdir}/build.log")
    dep = (mdir / "Vreplay_tb__ver.d").read_text().split()
    (mdir / "scoreboard_source.txt").write_text("\n".join(sorted({d for d in dep if d.endswith("pwm_scoreboard.sv")})) + "\n")
    for pat in ("*.o", "*.a", "*.cpp", "*.h", "*.d", "*.gch"):
        for f in mdir.glob(pat):
            f.unlink()
    return exe


def replay(exe, trace, pwm_en_at, cfg_at):
    RP.build = lambda version="master", force=False: exe
    j = RP.run(str(trace), "master", pwm_en_at, cfg_at)
    rep = (j.get("reports") or [""])[0]
    cyc = rep.split("cycle=")[1].split()[0] if "cycle=" in rep else None
    return dict(verdict=j["verdict"], n_items=j.get("n_items"), n_compared=j.get("n_compared"), fatal_cycle=int(cyc) if cyc else None)


FRESH = [  # (label, class expected to remain, cfg, c, e, k_c, k_e, cycles): late enable, G >= 5P + 3 + k_e
    ("plain 50%, P=2, G=18", "C1", dict(clk_div=0, dc_resn=0, dc_a=0x8000), 8, 26, 3, 3, 120),
    ("blink X=3 Y=3, A=50% B=25%, P=4, G=30 (the issue's blink configuration)", "C1", dict(clk_div=0, dc_resn=1, blink_en=1, dc_a=0x8000, dc_b=0x4000, blink_x=3, blink_y=3), 8, 38, 3, 3, 400),
    ("blink X=20 Y=30, phase delay 0, k_e=4, P=2, G=18", "C1", dict(clk_div=0, dc_resn=0, blink_en=1, dc_a=0x8000, dc_b=0, blink_x=20, blink_y=30), 8, 26, 4, 4, 220),
    ("blink X=20 Y=30, phase delay 0x8000, k_e=4, P=2, G=18", "C2", dict(clk_div=0, dc_resn=0, blink_en=1, dc_a=0x8000, dc_b=0, blink_x=20, blink_y=30, phase_delay=0x8000), 8, 26, 4, 4, 220),
    ("blink X=4 Y=5, phase delay 0x8000, k_e=4, P=2, G=18", "C2", dict(clk_div=0, dc_resn=0, blink_en=1, dc_a=0x8000, dc_b=0, blink_x=4, blink_y=5, phase_delay=0x8000), 8, 26, 4, 4, 160),
    ("blink X=0 Y=6, P=2, G=18", "C3", dict(clk_div=0, dc_resn=0, blink_en=1, dc_a=0x8000, dc_b=0, blink_x=0, blink_y=6), 8, 26, 3, 3, 160),
    ("heartbeat A=B=0x4000, X=4, Y=0x3fff, P=4, G=30", "S1", dict(clk_div=0, dc_resn=1, blink_en=1, htbt_en=1, dc_a=0x4000, dc_b=0x4000, blink_x=4, blink_y=0x3fff), 8, 38, 3, 3, 300),
    ("plain A=B=0x7fff, DC_RESN=1, G=30", "C4", dict(clk_div=0, dc_resn=1, dc_a=0x7fff, dc_b=0x7fff), 8, 38, 3, 3, 200),
]


def main():
    exes = {v: build(v) for v in ("base", "fix")}
    rows = []
    for f in sorted((ROOT / "results/e04").glob("rtl_*.json")):
        r = json.loads(f.read_text())
        if not isinstance(r, dict):
            continue
        for w in r.get("witnesses", []):
            if "c_reject" in w.get("covers", []) and r.get("model") == "live":
                t = ROOT / "results/e04" / w["trace_file"]
                rows.append(dict(kind="witness", label=w["trace_file"], trace=str(t.relative_to(ROOT)), en=w["en_wr_at"] - w["skew_en"], cfg=w["cntr_at"] - w["skew_cfg"]))
    rows.append(dict(kind="witness", label="results/e03/rtl_m_real_trace0.txt (C1, E03)", trace="results/e03/rtl_m_real_trace0.txt", en=19, cfg=2))
    d = W / "fresh"; d.mkdir(parents=True, exist_ok=True)
    for i, (label, cls, c, ca, ea, kc, ke, n) in enumerate(FRESH):
        cfg = dict(T.CFG_DEFAULT, **c)
        tr = R.run(cfg, n, ca, "master", out=d / f"fresh{i}.rtl", en_wr_at=ea)
        t = d / f"fresh{i}.txt"; T.write(t, tr)
        reqs, silent, _, _ = S.judge_trace(tr)
        rows.append(dict(kind="fresh late enable", label=label, expect=cls, trace=str(t.relative_to(ROOT)), en=ea - ke, cfg=ca - kc, oracle_spec=reqs, oracle_silent=silent))
    for r in rows:
        for v in exes:
            r[v] = replay(exes[v], ROOT / r["trace"], r["en"], r["cfg"])
    (ROOT / "results/e04/fix_eval.json").write_text(json.dumps(rows, indent=1))
    print("| Trace | Unmodified scoreboard | With the suggested change |\n|---|---|---|")
    fmt = lambda x: f"{x['verdict']} {x['n_items']} / {x['n_compared']}" + (f", cycle {x['fatal_cycle']}" if x["fatal_cycle"] is not None else "")
    for r in rows:
        print(f"| {r['kind']}: {r['label']} | {fmt(r['base'])} | {fmt(r['fix'])} |")


if __name__ == "__main__":
    main()
