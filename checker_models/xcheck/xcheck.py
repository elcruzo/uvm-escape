#!/usr/bin/env python3
"""Cross-check pwm_checker_model.py (Python port) against pwm_checker_{master,eg}.sv (SV port).

  python3 checker_models/xcheck/xcheck.py [--n N] [--seed S] [--rtl R] [--afr 0|1]

Stimulus classes (each run through BOTH versions in both ports):
  ideal  : closed-loop waveform built from the Python scoreboard's own expectation (a clone of
           the checker is asked for the next expected item before each pulse cycle)
  mutant : ideal waveform with random bit flips / dropped or stretched pulses / extra start_cntr
  random : random-run-length pwm, random start_cntr pulse(s)
  rtl    : real OpenTitan pwm_core traces (rtl_harness/run_rtl.py, master and eg RTL)
Compared per trace: final chk_err, first chk_err cycle, n_compared, n_ignored, and the full item
stream (cycle, period, active, inactive, phase, duty_cycle, expectation fields, checked flag).
The earlgrey duty_cycle field (real arithmetic, debug-only) is tallied separately.
"""
import argparse
import copy
import pathlib
import random
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "rtl_harness"))
import pwm_checker_model as PM  # noqa: E402

KEYS = ["clk_div", "dc_resn", "en", "invert", "phase_delay", "blink_en", "htbt_en", "dc_a",
        "dc_b", "blink_x", "blink_y"]


def rand_cfg(rng):
    c = {}
    c["clk_div"] = rng.randint(0, 3)
    c["dc_resn"] = rng.choice([0, 1, 2, 3, 3, 2, 1, 0, 15]) if rng.random() < 0.05 else rng.randint(0, 3)
    c["en"] = 1 if rng.random() < 0.85 else 0
    c["invert"] = rng.randint(0, 1)
    c["phase_delay"] = rng.choice([0, rng.randint(0, 0xFFFF)])
    mode = rng.random()
    c["blink_en"] = 1 if mode < 0.6 else 0
    c["htbt_en"] = 1 if (c["blink_en"] and rng.random() < 0.5) else (1 if rng.random() < 0.05 else 0)
    def dc():
        return rng.choice([0, 0xFFFF, 0x7FFF, 0x8000, rng.randint(0, 0xFFFF), rng.randint(0, 0xFFFF)])
    c["dc_a"], c["dc_b"] = dc(), dc()
    if rng.random() < 0.05:
        c["dc_a"] = c["dc_b"] = 0x7FFF
    c["blink_x"] = rng.choice([0, 1, 2, 3, 4, 5, 6, rng.randint(0, 20)])
    c["blink_y"] = rng.choice([0, 1, 2, 3, 4, 5, 6, rng.randint(0, 0x3000)])
    if c["htbt_en"] and rng.random() < 0.7:
        c["blink_y"] = rng.choice([0x0FFF, 0x1FFF, 0x3FFF, 0x7FFF, 0xFFFF, rng.randint(0, 0xFFFF)])
    return c


def ideal_trace(version, cfg, rng, n):
    """Closed loop: before each pulse cycle ask a clone of the scoreboard for its expectation."""
    ck = (PM.MasterChecker if version == "master" else PM.EarlgreyChecker)(cfg)
    c0 = rng.randint(1, 12)
    r, cd = cfg["dc_resn"], cfg["clk_div"]
    P = (2 ** (r + 1)) * (cd + 1)
    pdm = cfg["phase_delay"] & (~((1 << (15 - r)) - 1) & 0xFFFF)
    off = 1 + (pdm >> (15 - r)) * (cd + 1) + rng.choice([0, 0, 0, 1])
    inact_lvl = cfg["invert"]
    cyc = [(0, 0, inact_lvl)] * c0
    for s in cyc:
        ck.step({"cntr_en": s[0], "start_cntr": s[1], "pwm": s[2]})
    first = True
    while len(cyc) < n:
        peek = copy.deepcopy(ck)
        e = peek._gen_exp()
        act = e["active_cnt"] if cfg["en"] else 0
        block = []
        for t in range(P):
            st = 1 if first and t == 0 else 0
            on = ((t - off) % P) < act
            block.append((1, st, (1 - inact_lvl) if on else inact_lvl))
        first = False
        for s in block:
            ck.step({"cntr_en": s[0], "start_cntr": s[1], "pwm": s[2]})
        cyc += block
    return cyc[:n]


def mutate(cyc, rng):
    cyc = [list(x) for x in cyc]
    for _ in range(rng.randint(1, 4)):
        kind = rng.random()
        i = rng.randrange(len(cyc))
        if kind < 0.5:
            cyc[i][2] ^= 1
        elif kind < 0.7:
            for j in range(i, min(len(cyc), i + rng.randint(1, 20))):
                cyc[j][2] = cyc[i][2]
        elif kind < 0.85:
            cyc[i][1] = 1
            for j in range(i, len(cyc)):
                cyc[j][0] = 1
        else:
            for j in range(i, min(len(cyc), i + rng.randint(1, 6))):
                cyc[j][2] ^= 1
    return [tuple(x) for x in cyc]


def random_trace(cfg, rng, n):
    c0 = rng.randint(0, 10)
    cyc = []
    lvl = rng.randint(0, 1)
    run = 0
    for k in range(n):
        if run == 0:
            lvl ^= 1
            run = rng.randint(1, rng.choice([2, 5, 12, 40]))
        run -= 1
        ce = 1 if k >= c0 else 0
        st = 1 if (k == c0 or (ce and rng.random() < 0.003)) else 0
        cyc.append((ce, st, lvl))
    return cyc


def py_sim(version, cfg, cyc, afr):
    ck = (PM.MasterChecker if version == "master" else PM.EarlgreyChecker)(cfg, active_from_reset=afr)
    items, errk = [], -1
    for k, (a, b, p) in enumerate(cyc):
        r = ck.step({"cntr_en": a, "start_cntr": b, "pwm": p})
        if r is not None:
            it, e = r["item"], r["exp"]
            chk = 1 if r["action"] in ("compared", "FATAL", "ERROR") else 0
            items.append((k, it["period"], it["active_cnt"], it["inactive_cnt"], it["phase"],
                          it["duty_cycle"], e["period"], e["active_cnt"], e["inactive_cnt"],
                          e["phase"], e["duty_cycle"], chk))
        if ck.err and errk < 0:
            errk = k
    return items, (int(ck.err), ck.n_compared, ck.n_ignored, errk)


def build(afr):
    mdir = ROOT / f"build/xcheck_afr{afr}"
    exe = mdir / "xtb"
    srcs = [HERE / "xcheck_tb.sv", HERE.parent / "pwm_checker_master.sv", HERE.parent / "pwm_checker_eg.sv"]
    if exe.exists() and all(exe.stat().st_mtime > s.stat().st_mtime for s in srcs):
        return exe
    mdir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["verilator", "--binary", "-Wno-fatal", "-Wno-WIDTH", "-Wno-UNUSED",
                    "--top-module", "xcheck_tb", f"-DAFR={afr}", "-Mdir", str(mdir), "-o", "xtb"]
                   + [str(s) for s in srcs], check=True, capture_output=True)
    return exe


def sv_sim(exe, traces, afr):
    stim = ROOT / f"build/xcheck_afr{afr}/stim.txt"
    with open(stim, "w") as f:
        for cfg, cyc in traces:
            f.write("T " + " ".join(str(cfg[k]) for k in KEYS) + "\n")
            for a, b, p in cyc:
                f.write(f"{a} {b} {p}\n")
            f.write("E\n")
    out = subprocess.run([str(exe), f"+stim={stim}"], capture_output=True, text=True, check=True).stdout
    res, cur = [], None
    for line in out.splitlines():
        t = line.split()
        if not t:
            continue
        if t[0] == "T":
            cur = {"M": [], "G": [], "endM": None, "endG": None}
            res.append(cur)
        elif t[0] in ("M", "G"):
            cur[t[0]].append(tuple(int(x) for x in t[1:]))
        elif t[0] == "END":
            cur["end" + t[1]] = tuple(int(x) for x in t[2:])
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=600, help="synthetic traces per class")
    ap.add_argument("--rtl", type=int, default=60, help="real-RTL traces per RTL variant")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--afr", type=int, default=1)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    traces = []
    for _ in range(a.n):
        cfg = rand_cfg(rng)
        n = rng.randint(150, 700)
        v = rng.choice(["master", "eg"])
        idl = ideal_trace(v, cfg, rng, n)
        traces.append(("ideal-" + v, cfg, idl))
        traces.append(("mutant-" + v, cfg, mutate(idl, rng)))
        traces.append(("random", cfg, random_trace(cfg, rng, n)))
    if a.rtl:
        import run_rtl
        (ROOT / f"build/xcheck_afr{a.afr}").mkdir(parents=True, exist_ok=True)
        for var in ("master", "eg"):
            for i in range(a.rtl):
                cfg = rand_cfg(rng)
                if cfg["dc_resn"] == 15:
                    cfg["dc_resn"] = 3
                tr = run_rtl.run(cfg, n_cycles=rng.randint(200, 900), cntr_en_at=rng.randint(2, 12),
                                 variant=var, out=ROOT / f"build/xcheck_afr{a.afr}/rtl.txt")
                cyc3 = [tuple(x[:3]) for x in tr.cycles]  # v1: ignore optional 4th (en) column
                traces.append(("rtl-" + var, dict(tr.cfg), cyc3))
                if rng.random() < 0.5:
                    traces.append(("rtlmut-" + var, dict(tr.cfg), mutate(cyc3, rng)))
    exe = build(a.afr)
    sv = sv_sim(exe, [(c, y) for _, c, y in traces], a.afr)
    assert len(sv) == len(traces)
    stats = {}
    nfail = 0
    eg_dc_diff = 0
    for (cls, cfg, cyc), s in zip(traces, sv):
        for ver, key in (("master", "M"), ("eg", "G")):
            pi, pend = py_sim(ver, cfg, cyc, a.afr)
            si, send = s[key], s["end" + key]
            if ver == "eg":
                # duty_cycle (index 5/10) is real-valued in the original; SV debug approximation
                eg_dc_diff += sum(1 for x, y in zip(pi, si) if x[5] != y[5] or x[10] != y[10])
                pi = [x[:5] + x[6:10] + x[11:] for x in pi]
                si = [x[:5] + x[6:10] + x[11:] for x in si]
            ok = (pi == si) and (pend == send)
            st = stats.setdefault((ver, cls), [0, 0, 0, 0])
            st[0] += 1
            st[1] += ok
            st[2] += pend[0]
            st[3] += len(pi)
            if not ok:
                nfail += 1
                if nfail <= 5:
                    print("MISMATCH", ver, cls, cfg, "py", pend, "sv", send)
                    for x, y in zip(pi, si):
                        if x != y:
                            print("  py", x, "\n  sv", y)
                            break
                    if len(pi) != len(si):
                        print("  #items py", len(pi), "sv", len(si))
    print(f"{'version':8s} {'class':14s} {'traces':>6s} {'agree':>6s} {'rejected':>8s} {'items':>7s}")
    tot = [0, 0, 0]
    for (ver, cls), st in sorted(stats.items()):
        print(f"{ver:8s} {cls:14s} {st[0]:6d} {st[1]:6d} {st[2]:8d} {st[3]:7d}")
        tot[0] += st[0]
        tot[1] += st[1]
        tot[2] += st[3]
    print(f"TOTAL: {tot[1]}/{tot[0]} trace-runs agree, {tot[2]} items compared field-by-field")
    print(f"eg duty_cycle debug-field differences (not used by chk_err): {eg_dc_diff}")
    return 0 if nfail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
