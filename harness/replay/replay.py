#!/usr/bin/env python3
"""Ground-truth replay: run the ORIGINAL OpenTitan pwm_monitor + pwm_scoreboard (real UVM,
Verilator) on a canonical trace and report whether the scoreboard raised uvm_error/uvm_fatal.

  replay.py <trace-file> [--version master|eg] [--pwm-en-at C] [--cfg-at C] [--items] [--verbose]

Trace: canonical format of tools/trace.py (key=value lines, '---', then per cycle
'<cntr_en> <start_cntr> <pwm> [<en> [<en_tl>]]').

Scoreboard-side register writes (duty_cycle, blink_param, pwm_param, invert, pwm_en, cfg) are issued
at the START of a trace cycle (same slot the trace values are driven):
  * default (INTERFACE v1): all six, in that order, at cycle k-1 where k is the first line with
    cntr_en=1 (before line 0 if k == 0);
  * if an en_tl column (5th) is present: the pwm_en write moves to the first line with en_tl=1;
  * else if an en column (4th) is present and en rises after cycle k-1: pwm_en write at
    (first en=1 line) - 1;
  * --pwm-en-at / --cfg-at override the cycle of the pwm_en / (channel regs + cfg) writes.
Prints JSON: {"verdict": "ACCEPT"|"REJECT", "n_items", "n_compared", ...}.
"""
from __future__ import annotations
import argparse, json, os, pathlib, re, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OT = ROOT / "third_party/opentitan"
DV = OT / "hw/dv/sv"
UVM = ROOT / "third_party/uvm/verilator-uvm/src"
ART = ROOT / "artifacts/opentitan_pwm"

CFG_KEYS = ["clk_div", "dc_resn", "en", "invert", "phase_delay", "blink_en", "htbt_en",
            "dc_a", "dc_b", "blink_x", "blink_y"]
CFG_DEFAULT = dict(clk_div=0, dc_resn=3, en=1, invert=0, phase_delay=0, blink_en=0, htbt_en=0,
                   dc_a=0x8000, dc_b=0, blink_x=0, blink_y=0)

W_DUTY, W_BLINK, W_PARAM, W_INV, W_EN, W_CFG = 1, 2, 4, 8, 16, 32
W_CHAN_CFG = W_DUTY | W_BLINK | W_PARAM | W_INV | W_CFG


def version_sources(version: str):
    """Return (defines, incdirs, files) for a build. Order matters (package dependencies)."""
    if version == "master":
        art = ART / "master"
        dvbase = DV  # OpenTitan base libs at the master commit (sparse checkout)
        ver = HERE / "master"
        ral = HERE / "gen/master/pwm_ral_pkg.sv"
        reg_pkg = ROOT / "build/ipgen/pwm/rtl/pwm_reg_pkg.sv"
        if not reg_pkg.exists():
            reg_pkg = art / "rtl/pwm_reg_pkg.sv"
        defines = ["REPLAY_START_CNTR_PORT=.start_cntr(start_cntr),",
                   "REPLAY_SET_MONITOR_ACTIVE=env_cfg.m_pwm_monitor_cfg[0].active=1;"]
    elif version == "eg":
        art = ART / "earlgrey_1.0.0"
        dvbase = HERE / "gen/eg_dv"  # OpenTitan base libs at 5f6c2406 (git show)
        ver = HERE / "eg"
        ral = HERE / "gen/eg/pwm_ral_pkg.sv"
        reg_pkg = art / "rtl/pwm_reg_pkg.sv"
        defines = ["REPLAY_START_CNTR_PORT=",
                   "REPLAY_SET_MONITOR_ACTIVE=env_cfg.m_pwm_monitor_cfg[0].active=1;"]
    else:
        raise SystemExit(f"unknown version {version}")
    incdirs = [UVM, OT / "hw/ip/prim/rtl", dvbase / "dv_utils", dvbase / "dv_base_reg",
               dvbase / "dv_base_agent", dvbase / "dv_lib", art / "pwm_monitor", art / "dv/env",
               ver, HERE / "common"]
    files = [UVM / "uvm_pkg.sv", HERE / "common/uvm12_compat.svh", HERE / "gen/top_pkg.sv",
             dvbase / "bus_params_pkg/bus_params_pkg.sv", OT / "hw/ip/prim/rtl/prim_mubi_pkg.sv",
             dvbase / "common_ifs/common_ifs_pkg.sv", dvbase / "str_utils/str_utils_pkg.sv",
             dvbase / "dv_utils/dv_test_status_pkg.sv", dvbase / "dv_utils/dv_utils_pkg.sv",
             dvbase / "common_ifs/pins_if.sv", HERE / "common/clk_rst_if.sv", dvbase / "dv_base_reg/dv_base_reg_pkg.sv",
             HERE / "common/csr_utils_pkg.sv", dvbase / "dv_base_agent/dv_base_agent_pkg.sv",
             HERE / "common/dv_lib_pkg.sv", HERE / "common/tl_agent_pkg.sv",
             HERE / "common/cip_base_pkg.sv", reg_pkg, ral,
             art / "pwm_monitor/pwm_if.sv", art / "pwm_monitor/pwm_monitor_pkg.sv",
             ver / "pwm_env_pkg.sv", HERE / "common/replay_tb.sv"]
    return defines, incdirs, files


def build(version="master", force=False) -> pathlib.Path:
    mdir = ROOT / f"build/replay_{version}"
    exe = mdir / "replay_tb"
    defines, incdirs, files = version_sources(version)
    deps = [f for f in files if f.exists()] + [HERE / "replay.py"]
    for d in incdirs:
        deps += [p for p in pathlib.Path(d).glob("*.sv*")] if pathlib.Path(d) != UVM else []
    if exe.exists() and not force and all(exe.stat().st_mtime > d.stat().st_mtime for d in deps):
        return exe
    mdir.mkdir(parents=True, exist_ok=True)
    cmd = ["verilator", "--binary", "--timing", "-j", str(os.cpu_count() or 4),
           "--timescale", "1ns/1ps", "-Wno-fatal", "-Wno-lint", "-Wno-style",
           "--top-module", "replay_tb", "-Mdir", str(mdir), "-o", "replay_tb", "-DUVM",
           # UVM DPI (regex/hdl/cmdline) is not used: macOS libc regcomp rejects UVM's glob->regex
           # output. With UVM_NO_DPI, config_db glob matching uses UVM's SV fallback.
           "-DUVM_NO_DPI",
           "-CFLAGS", "-O1"]
    cmd += [f"+define+{d}" for d in defines] + [f"+incdir+{d}" for d in incdirs]
    cmd += [str(f) for f in files]
    r = subprocess.run(cmd, capture_output=True, text=True)
    (mdir / "build.log").write_text(r.stdout + r.stderr)
    if r.returncode != 0 or not exe.exists():
        errs = [l for l in (r.stdout + r.stderr).splitlines() if "%Error" in l or "error:" in l]
        raise SystemExit("verilator build failed (see %s):\n%s" % (mdir / "build.log", "\n".join(errs[:40])))
    return exe


def read_trace(path):
    cfg, cycles, body = dict(CFG_DEFAULT), [], False
    for line in pathlib.Path(path).read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line == "---":
            body = True
        elif not body:
            k, v = line.split("=")
            cfg[k.strip()] = int(v, 0)
        else:
            cycles.append(tuple(int(x) for x in line.split()))
    return cfg, cycles


def plan_writes(cfg, cycles, pwm_en_at=None, cfg_at=None):
    """Return (pre_wmask, per-line wmask list)."""
    n = len(cycles)
    k = next((i for i, c in enumerate(cycles) if c[0]), None)
    if cfg_at is None:
        cfg_at = -1 if k is None or k == 0 else k - 1
        if k is None:
            cfg_at = None  # counter never enabled: no writes at all (nothing would be checked)
    if pwm_en_at is None:
        if cycles and len(cycles[0]) >= 5 and any(c[4] for c in cycles):
            pwm_en_at = next(i for i, c in enumerate(cycles) if c[4])
        elif cycles and len(cycles[0]) >= 4 and any(c[3] for c in cycles) and cfg_at is not None:
            j = next(i for i, c in enumerate(cycles) if c[3])
            pwm_en_at = max(j - 1, cfg_at) if j - 1 > cfg_at else cfg_at
        else:
            pwm_en_at = cfg_at
    masks = [0] * n
    pre = 0

    def add(at, m):
        nonlocal pre
        if at is None:
            return
        if at < 0:
            pre |= m
        elif at < n:
            masks[at] |= m

    if pwm_en_at is not None and cfg_at is not None and pwm_en_at == cfg_at:
        add(cfg_at, W_CHAN_CFG | W_EN)   # v1 order: duty, blink, param, invert, pwm_en, cfg
    else:
        add(cfg_at, W_CHAN_CFG)
        add(pwm_en_at, W_EN)
    return pre, masks


def run(trace_path, version="master", pwm_en_at=None, cfg_at=None, verbose=False, timeout=600):
    exe = build(version)
    cfg, cycles = read_trace(trace_path)
    pre, masks = plan_writes(cfg, cycles, pwm_en_at, cfg_at)
    with tempfile.NamedTemporaryFile("w", suffix=".rtr", delete=False) as f:
        f.write(" ".join(str(cfg[k]) for k in CFG_KEYS) + f" {len(cycles)} {pre}\n")
        for c, m in zip(cycles, masks):
            f.write(f"{c[0]} {c[1]} {c[2]} {m}\n")
        tpath = f.name
    args = [str(exe), f"+trace={tpath}", "+UVM_VERBOSITY=UVM_MEDIUM", "+UVM_NO_RELNOTES"]
    if verbose:
        args.append("+replay_verbose")
    r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=exe.parent)
    os.unlink(tpath)
    out = r.stdout + r.stderr
    m = re.search(r"VERDICT (\w+) (.*)", out)
    if not m:
        return {"verdict": "HARNESS_ERROR", "log_tail": out[-3000:]}
    res = {"verdict": m.group(1)}
    for kv in m.group(2).split():
        k, v = kv.split("=")
        res[k] = int(v)
    res["items"] = [dict((kv.split("=")[0], int(kv.split("=")[1])) for kv in l.split()[1:])
                    for l in out.splitlines() if l.startswith("ITEM ")]
    res["reports"] = [l for l in out.splitlines() if l.startswith(("CHECKER_REPORT", "HARNESS_REPORT"))]
    res["version"] = version
    res["writes"] = {"pre": pre, "at": {i: m for i, m in enumerate(masks) if m}}
    if verbose:
        res["log"] = out
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("trace")
    ap.add_argument("--version", default="master", choices=["master", "eg"])
    ap.add_argument("--pwm-en-at", type=int)
    ap.add_argument("--cfg-at", type=int)
    ap.add_argument("--items", action="store_true", help="include monitor items in JSON")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--rebuild", action="store_true")
    a = ap.parse_args()
    if a.rebuild:
        build(a.version, force=True)
    res = run(a.trace, a.version, a.pwm_en_at, a.cfg_at, a.verbose)
    if not a.items:
        res.pop("items", None)
    print(json.dumps(res, indent=1))
    sys.exit(0 if res["verdict"] in ("ACCEPT", "REJECT") else 2)
