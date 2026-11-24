#!/usr/bin/env python3
"""Build (cached) and run the real OpenTitan pattgen_core under Verilator; emit a canonical trace.

  run_rtl.py --out t.txt [--variant master|eg|<mutant>] [--n-cycles N] [--en-at C]
             [--clr-lag K] [--dis-lag K] key=value ...

Variants: "master", "eg" (earlgrey_1.0.0 RTL and prims), or a mutant registered in
rtl_harness/pattgen/mutants/<name>/ (replacement pattgen_chan.sv / pattgen_core.sv plus base.txt
containing "master" or "eg"). Keys: prediv len reps data polarity inact_pcl inact_pda.
--n-cycles 0 (default) selects enable-to-done duration plus a margin.
Columns: <enable> <intr_done> <pcl> <pda> (harness/pattgen/INTERFACE.md Section 4).
"""
import argparse, os, pathlib, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import ptrace as T  # noqa: E402

OT = ROOT / "third_party/opentitan"
OT_EG = ROOT / "third_party/opentitan_eg_pattgen"   # prims at 5f6c2406 (fetch_eg_prims.sh)
ART = ROOT / "artifacts/opentitan_pattgen"
RTL = {"master": ART / "master/rtl", "eg": ART / "earlgrey_1.0.0/rtl"}
PRIM = {"master": OT / "hw/ip/prim/rtl", "eg": OT_EG / "hw/ip/prim/rtl"}
# prim_assert.sv first: prim_intr_hw.sv at 5f6c2406 uses `ASSERT_INIT without including it.
PRIM_FILES = ["prim_assert.sv", "prim_mubi_pkg.sv", "prim_subreg_pkg.sv", "prim_subreg_arb.sv", "prim_subreg.sv", "prim_intr_hw.sv"]
IP_FILES = ["pattgen_reg_pkg.sv", "pattgen_ctrl_pkg.sv", "pattgen_chan.sv", "pattgen_core.sv"]
EN_AT_MIN = 12
EN_AT_DEFAULT = 16  # leaves three idle lines after the CTRL configuration write is visible


def base_of(variant):
    if variant in ("master", "eg"):
        return variant
    return (HERE / "mutants" / variant / "base.txt").read_text().strip()


def sources(variant):
    """Ordered source list (prims, IP, wrapper) and the defines for `variant`."""
    base = base_of(variant)
    srcs = {n: PRIM[base] / n for n in PRIM_FILES}
    srcs.update({n: RTL[base] / n for n in IP_FILES})
    if variant not in ("master", "eg"):
        for f in (HERE / "mutants" / variant).glob("*.sv"):
            srcs[f.name] = f
    return list(srcs.values()) + [HERE / "pattgen_rtl_wrap.sv"], (["PATTGEN_EG"] if base == "eg" else []), PRIM[base]


def build(variant="master", force=False) -> pathlib.Path:
    mdir = ROOT / f"build/pattgen_rtl_{variant}"
    exe = mdir / "trace_tb"
    srcs, defines, incdir = sources(variant)
    deps = srcs + [HERE / "trace_tb.sv"]
    if exe.exists() and not force and all(exe.stat().st_mtime > d.stat().st_mtime for d in deps):
        return exe
    mdir.mkdir(parents=True, exist_ok=True)
    cmd = ["verilator", "--binary", "--timing", "-Wno-fatal", "-Wno-WIDTH", "-Wno-UNOPTFLAT",
           "--top-module", "trace_tb", "-Mdir", str(mdir), "-o", "trace_tb", f"-I{incdir}"]
    cmd += [f"-D{d}" for d in defines] + [str(d) for d in deps]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("verilator build failed:\n" + r.stdout[-3000:] + r.stderr[-3000:])
    return exe


def duration(cfg):
    """Lines from the first enable line to the first intr_done line (checked by check_sv2v.py)."""
    return 2 * (cfg["prediv"] + 1) * (cfg["len"] + 1) * (cfg["reps"] + 1) + 1


def run(cfg: dict, n_cycles=0, en_at=EN_AT_DEFAULT, clr_lag=0, dis_lag=0, variant="master", out=None) -> T.Trace:
    if en_at < EN_AT_MIN:
        raise SystemExit(f"--en-at must be >= {EN_AT_MIN} (the configuration writes use cycles 0..10)")
    exe = build(variant)
    full = dict(T.CFG_DEFAULT); full.update(cfg)
    if not n_cycles:
        n_cycles = en_at + duration(full) + max(clr_lag, dis_lag) + 12
    body = pathlib.Path(out).resolve() if out else ROOT / f"build/pattgen_rtl_{variant}/last_trace.txt"
    body.parent.mkdir(parents=True, exist_ok=True)
    raw = body.with_suffix(body.suffix + f".raw{os.getpid()}")
    args = [str(exe)] + [f"+{k}={full[k]}" for k in T.CFG_KEYS if k != "data"] + [f"+data={full['data']:x}"] + \
           [f"+n_cycles={n_cycles}", f"+en_at={en_at}", f"+clr_lag={clr_lag}", f"+dis_lag={dis_lag}", f"+out={raw}"]
    subprocess.run(args, check=True, capture_output=True)
    cycles = [tuple(int(x) for x in l.split()) for l in raw.read_text().splitlines() if l.strip()]
    raw.unlink()
    tr = T.Trace(full, cycles)
    T.write(body, tr)
    return tr


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True); ap.add_argument("--variant", default="master")
    ap.add_argument("--n-cycles", type=int, default=0)
    ap.add_argument("--en-at", type=int, default=EN_AT_DEFAULT, help="first line with enable = 1 (>= 12)")
    ap.add_argument("--clr-lag", type=int, default=0,
                    help="INTR_STATE.done_ch0 is cleared (W1C) so that it reads 0 this many lines after it rose; 0 = never")
    ap.add_argument("--dis-lag", type=int, default=0,
                    help="CTRL.ENABLE_CH0 is 0 again this many lines after done rose; 0 = never")
    ap.add_argument("kv", nargs="*")
    a = ap.parse_args()
    cfg = {k: int(v, 0) for k, v in (x.split("=") for x in a.kv)}
    tr = run(cfg, a.n_cycles, a.en_at, a.clr_lag, a.dis_lag, a.variant, a.out)
    print(T.show(tr, 0, 160))
