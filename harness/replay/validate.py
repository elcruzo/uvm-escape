#!/usr/bin/env python3
"""Validation of the replay engine.

1. hand-crafted ideal waveform (clk_div=0, dc_resn=3, dc_a=0x8000) -> ACCEPT
2. same with one mid-trace pulse shortened by 2 cycles            -> REJECT
3. real master RTL traces (rtl_harness/run_rtl.py), several configs -> ACCEPT expected
4. each RTL trace with one mid-trace pulse width perturbed          -> REJECT expected
"""
import json, pathlib, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "tools"))
import replay  # noqa: E402
import trace as T  # noqa: E402

VD = HERE / "validation"
VD.mkdir(exist_ok=True)
HDR = dict(T.CFG_DEFAULT)


def ideal(k=8, n=200):
    cyc = []
    for i in range(n):
        p = 1 if i >= k + 2 and (i - k - 2) % 16 < 8 else 0
        cyc.append((int(i >= k), int(i == k), p))
    return T.Trace(dict(HDR), cyc)


def perturb(tr: T.Trace, frac=0.6):
    """Shorten the active run of pwm that starts after frac*len by 1 cycle (or lengthen if 1)."""
    t = tr.copy()
    pwm = t.pwm
    start = int(len(pwm) * frac)
    for i in range(start, len(pwm) - 1):
        if pwm[i] == 0 and pwm[i + 1] == 1:
            j = i + 1
            while j < len(pwm) and pwm[j] == 1:
                j += 1
            c = list(t.cycles[j - 1]); c[2] = 0; t.cycles[j - 1] = tuple(c)
            return t, j - 1
    return None, None


def run(name, tr, version="master", expect=None):
    p = VD / f"{name}.txt"
    T.write(p, tr) if len(tr.cycles[0]) == 3 else write_n(p, tr)
    r = replay.run(p, version)
    ok = expect is None or r["verdict"] == expect
    tag = ("PASS" if ok else "FAIL") if expect else ("ESCAPE" if name.endswith("_bad") and r["verdict"] == "ACCEPT" else "INFO")
    print(f"{tag:6s} {name:34s} {r['verdict']:7s} items={r.get('n_items')} "
          f"compared={r.get('n_compared')} ignored={r.get('n_ignored')} {r.get('reports', [])[:1]}")
    return ok


def write_n(p, tr):
    lines = [f"{k}={tr.cfg[k]}" for k in T.CFG_KEYS] + ["---"]
    lines += [" ".join(str(x) for x in c) for c in tr.cycles]
    pathlib.Path(p).write_text("\n".join(lines) + "\n")


def rtl(cfg, n=600, variant="master"):
    out = VD / ("rtl_" + variant + "_" + "_".join(f"{k}{v}" for k, v in cfg.items()) + ".src.txt")
    subprocess.run([sys.executable, str(ROOT / "rtl_harness/run_rtl.py"), "--variant", variant,
                    "--out", str(out), "--n-cycles", str(n)] + [f"{k}={v}" for k, v in cfg.items()],
                   check=True, capture_output=True)
    cfg_, cyc = replay.read_trace(out)
    out.unlink()
    return T.Trace(cfg_, cyc)


if __name__ == "__main__":
    version = sys.argv[1] if len(sys.argv) > 1 else "master"
    allok = True
    if version == "master":
        tr = ideal()
        allok &= run("ideal_ok", tr, version, "ACCEPT")
        bad, at = perturb(tr, 0.5)
        allok &= run("ideal_bad_width", bad, version, "REJECT")
    cfgs = [dict(), dict(clk_div=2, dc_resn=4, dc_a=0x3000), dict(invert=1, dc_a=0xc000),
            dict(phase_delay=0x4000, dc_a=0x2000), dict(dc_resn=2, dc_a=0x6000, phase_delay=0x9000),
            dict(blink_en=1, dc_a=0x2000, dc_b=0xa000, blink_x=3, blink_y=2),
            dict(blink_en=1, htbt_en=1, dc_a=0x1000, dc_b=0x8000, blink_x=1, blink_y=0x0fff),
            dict(blink_en=1, dc_a=0x2000, dc_b=0xa000, blink_x=9, blink_y=7),
            dict(blink_en=1, htbt_en=1, dc_a=0x1000, dc_b=0x8000, blink_x=7, blink_y=0x0fff),
            dict(en=0),
            # eg's checker never compares when BLINK_PARAM.X == 0 (see replay.py docstring); these keep the
            # non-blink waveform but make X != 0 so that eg actually checks.
            dict(blink_x=5), dict(blink_x=5, clk_div=2, dc_resn=4, dc_a=0x3000),
            dict(blink_x=5, invert=1, dc_a=0xc000), dict(blink_x=5, phase_delay=0x4000, dc_a=0x2000)]
    for c in cfgs:
        name = f"rtl_{version}_" + ("_".join(f"{k}{v:x}" for k, v in c.items()) or "default")
        tr = rtl(c, 900, version)
        allok &= run(name, tr, version, "ACCEPT")  # real RTL must be accepted
        bad, at = perturb(tr)
        if bad is not None:
            # In blink/heartbeat mode the checker may legitimately never compare (see replay.py docstring),
            # so a REJECT is only required when the clean trace had compared items.
            clean = replay.run(VD / f"{name}.txt", version)
            # For eg, the original checker also skips items whose period differs from the prediction
            # and items in its blink settle window, so a perturbation can legitimately escape;
            # those are reported (ESCAPE) rather than counted as harness failures.
            exp = "REJECT" if clean["n_compared"] and version == "master" else None
            allok &= run(name + "_bad", bad, version, exp)
    print("ALL OK" if allok else "SOME FAILED")
