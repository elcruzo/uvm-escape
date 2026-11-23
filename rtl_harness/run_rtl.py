#!/usr/bin/env python3
"""Build (cached) and run the real OpenTitan pwm_core under Verilator; emit a canonical trace.

  run_rtl.py --out t.txt [--variant master|<mutant-name>] [--n-cycles N] [--cntr-en-at C] key=val ...

Variants: "master", "eg" (earlgrey_1.0.0 RTL), or a mutant registered in
rtl_harness/mutants/<name>/ (replacement pwm_core.sv / pwm_chan.sv plus base.txt = master|eg).
"""
import argparse, pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import trace as T  # noqa: E402

OT = ROOT / "third_party/opentitan"
GEN = ROOT / "build/ipgen/pwm/rtl"
EG = ROOT / "artifacts/opentitan_pwm/earlgrey_1.0.0/rtl"


def build(variant="master", force=False) -> pathlib.Path:
    mdir = ROOT / f"build/rtl_{variant}"
    exe = mdir / "trace_tb"
    mut = ROOT / "rtl_harness/mutants" / variant
    base = variant if variant in ("master", "eg") else (mut / "base.txt").read_text().strip()
    rtl = GEN if base == "master" else EG
    srcs = {n: rtl / n for n in ["pwm_reg_pkg.sv", "pwm_chan.sv", "pwm_core.sv"]}
    if variant not in ("master", "eg"):
        for f in mut.glob("*.sv"):
            srcs[f.name] = f
    deps = list(srcs.values()) + [ROOT / "rtl_harness/pwm_rtl_wrap.sv", ROOT / "rtl_harness/trace_tb.sv"]
    if exe.exists() and not force and all(exe.stat().st_mtime > d.stat().st_mtime for d in deps):
        return exe
    mdir.mkdir(parents=True, exist_ok=True)
    cmd = ["verilator", "--binary", "--timing", "-Wno-fatal", "-Wno-WIDTH", "-Wno-UNOPTFLAT",
           "--top-module", "trace_tb", "-Mdir", str(mdir), "-o", "trace_tb",
           f"-I{OT}/hw/ip/prim/rtl"] + [str(d) for d in deps]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("verilator build failed:\n" + r.stdout[-3000:] + r.stderr[-3000:])
    return exe


def run(cfg: dict, n_cycles=400, cntr_en_at=8, variant="master", out=None, chan_wr_at=1) -> T.Trace:
    exe = build(variant)
    out = pathlib.Path(out or (ROOT / f"build/rtl_{variant}/last_trace.txt"))
    full = dict(T.CFG_DEFAULT); full.update(cfg)
    args = [str(exe)] + [f"+{k}={v}" for k, v in full.items()] + \
           [f"+n_cycles={n_cycles}", f"+cntr_en_at={cntr_en_at}", f"+chan_wr_at={chan_wr_at}", f"+out={out}"]
    subprocess.run(args, check=True, capture_output=True)
    return T.read(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True); ap.add_argument("--variant", default="master")
    ap.add_argument("--n-cycles", type=int, default=400); ap.add_argument("--cntr-en-at", type=int, default=8)
    ap.add_argument("--chan-wr-at", type=int, default=1,
                    help="cycle of the first channel-register write; PWM_EN lands 4 cycles later")
    ap.add_argument("kv", nargs="*")
    a = ap.parse_args()
    cfg = {k: int(v, 0) for k, v in (x.split("=") for x in a.kv)}
    tr = run(cfg, a.n_cycles, a.cntr_en_at, a.variant, a.out, a.chan_wr_at)
    print(T.show(tr, 0, 120))
