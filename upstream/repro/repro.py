#!/usr/bin/env python3
"""Reproducer: the OpenTitan PWM DV scoreboard reports "did not MATCH" on a correct late enable.

Runs the unmodified pwm_monitor and pwm_scoreboard classes of lowRISC/opentitan at a pinned commit
under Verilator with the Accellera UVM library, in a reduced environment (see README.md), on a
pin-level trace of channel 0 produced by the unmodified pwm_core RTL.

  python3 repro.py                       # fetch, regenerate the trace from RTL, build, replay
  python3 repro.py --with-suggested-fix  # additionally replay with the one-line change applied
  python3 repro.py --skip-rtl            # do not regenerate the trace from the RTL

Requirements: git, Verilator >= 5.0 (with a C++ compiler and make), Python >= 3.8. Network access
to github.com is needed on the first run only. Everything is written under ./build (--workdir).
"""
import argparse, os, pathlib, re, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent


def loc(rel):
    """Locate a bundled file. The bundle is laid out in subdirectories (harness/, traces/) in the
    repository and flat when downloaded as a gist; both layouts are accepted."""
    p = HERE / rel
    return p if p.exists() else HERE / pathlib.Path(rel).name

OT_URL, OT_SHA = "https://github.com/lowRISC/opentitan.git", "d19cc6e43ed1cd0756fa574c2fc1fa9259a2bdbd"
UVM_URL, UVM_SHA = "https://github.com/verilator/uvm.git", "656f20d087370a7c742e00188d20bbf30fa95339"
OT_PATHS = ["/hw/dv/sv/dv_utils/", "/hw/dv/sv/dv_base_reg/", "/hw/dv/sv/dv_base_agent/", "/hw/dv/sv/dv_lib/",
            "/hw/dv/sv/common_ifs/", "/hw/dv/sv/str_utils/", "/hw/dv/sv/bus_params_pkg/", "/hw/dv/sv/pwm_monitor/",
            "/hw/ip/prim/rtl/", "/hw/ip_templates/pwm/dv/env/", "/hw/ip_templates/pwm/rtl/",
            "/hw/top_earlgrey/rtl/top_pkg.sv"]
UVM_PATHS = ["/src/"]

CFG_KEYS = ["clk_div", "dc_resn", "en", "invert", "phase_delay", "blink_en", "htbt_en",
            "dc_a", "dc_b", "blink_x", "blink_y"]
W_CHAN_CFG, W_EN = 1 | 2 | 4 | 8 | 32, 16   # replay_tb.sv: duty, blink, param, invert, cfg ; pwm_en

# name: (trace file, cycle of the scoreboard-side channel-register + CFG writes, cycle of the
#        scoreboard-side PWM_EN write, RTL regeneration parameters or None)
# In the RTL run the core-domain CFG.CNTR_EN update is at cycle 12 and the core-domain PWM_EN update at
# cycle 30; the scoreboard sees each write 3 core cycles earlier (register CDC latency).
CASES = {
    "late_enable_p2": ("traces/late_enable_p2.txt", 9, 27, dict(n_cycles=94, cntr_en_at=12, en_wr_at=30)),
    "formal_witness_p2": ("traces/formal_witness_p2.txt", 2, 19, None),
}
FIX_OLD = "            int_dc[ii] = duty_cycle[ii].A;\n          end\n"
FIX_NEW = "            int_dc[ii] = duty_cycle[ii].A;\n            synchronized[ii] = 1'b0;\n          end\n"


def sh(cmd, cwd=None, log=None):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True)
    if log:
        pathlib.Path(log).write_text(r.stdout + r.stderr)
    if r.returncode != 0:
        sys.exit("FAILED: %s\n%s" % (" ".join(str(c) for c in cmd), (r.stdout + r.stderr)[-4000:]))
    return r.stdout + r.stderr


def fetch(url, sha, paths, dest):
    if (dest / ".fetched").exists() and (dest / ".fetched").read_text().strip() == sha:
        return
    dest.mkdir(parents=True, exist_ok=True)
    sh(["git", "init", "-q"], cwd=dest)
    sh(["git", "config", "core.sparseCheckout", "true"], cwd=dest)
    sh(["git", "sparse-checkout", "set", "--no-cone"] + paths, cwd=dest)
    sh(["git", "fetch", "-q", "--depth", "1", "--filter=blob:none", url, sha], cwd=dest)
    sh(["git", "-c", "advice.detachedHead=false", "checkout", "-q", "FETCH_HEAD"], cwd=dest)
    head = sh(["git", "rev-parse", "HEAD"], cwd=dest).strip()
    if head != sha:
        sys.exit(f"{url}: expected {sha}, got {head}")
    (dest / ".fetched").write_text(sha + "\n")


def render(tpl, out):
    """ipgen rendering of these templates with module_instance_name=pwm is a plain substitution."""
    s = tpl.read_text()
    n = s.count("${module_instance_name}")
    s = s.replace("${module_instance_name}", "pwm")
    if "${" in s or "\n%" in s or "<%" in s:
        sys.exit(f"{tpl}: template constructs other than ${{module_instance_name}} present")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(s)
    return n


def verilate(mdir, top, incdirs, files, extra=()):
    exe = mdir / top
    if exe.exists():
        return exe
    mdir.mkdir(parents=True, exist_ok=True)
    cmd = ["verilator", "--binary", "--timing", "-j", str(os.cpu_count() or 4), "--timescale", "1ns/1ps",
           "-Wno-fatal", "-Wno-lint", "-Wno-style", "--top-module", top, "-Mdir", mdir, "-o", top,
           "-CFLAGS", "-O1", *extra] + [f"+incdir+{d}" for d in incdirs] + list(files)
    sh(cmd, log=mdir.parent / f"{mdir.name}.build.log")
    return exe


def read_trace(path):
    cfg, cycles, body = {}, [], False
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
            cycles.append([int(x) for x in line.split()])
    return cfg, cycles


def replay(exe, trace, cfg_at, pwm_en_at, log):
    cfg, cycles = read_trace(trace)
    masks = [0] * len(cycles)
    masks[cfg_at] |= W_CHAN_CFG
    masks[pwm_en_at] |= W_EN
    rtr = pathlib.Path(str(log) + ".rtr")
    rtr.write_text(" ".join(str(cfg[k]) for k in CFG_KEYS) + f" {len(cycles)} 0\n" +
                   "".join(f"{c[0]} {c[1]} {c[2]} {m}\n" for c, m in zip(cycles, masks)))
    r = subprocess.run([str(exe), f"+trace={rtr}", "+UVM_VERBOSITY=UVM_MEDIUM", "+UVM_NO_RELNOTES", "+replay_verbose"],
                       capture_output=True, text=True, cwd=exe.parent)
    out = r.stdout + r.stderr
    pathlib.Path(log).write_text(out)
    m = re.search(r"^VERDICT (\w+) (.*)$", out, re.M)
    if not m:
        sys.exit(f"replay produced no verdict, see {log}")
    events = [(cfg_at, "scoreboard: DUTY_CYCLE_0, BLINK_PARAM_0, PWM_PARAM_0, INVERT, CFG (CNTR_EN=1) writes"),
              (pwm_en_at, "scoreboard: PWM_EN write (EN_0=1)")]
    for l in out.splitlines():
        if l.startswith("ITEM "):
            d = dict(kv.split("=") for kv in l.split()[1:])
            events.append((int(d["cycle"]) + 0.5, "monitor item %s: period=%s active=%s inactive=%s duty_cycle=%s" %
                           (d["idx"], d["period"], d["active"], d["inactive"], d["duty"])))
        elif l.startswith("CHECKER_REPORT"):
            d = re.match(r"CHECKER_REPORT cycle=(\d+) sev=(\w+) id=(\S+) msg=(.*)", l)
            events.append((int(d.group(1)) + 0.6, f"UVM_{d.group(2)} [{d.group(3)}] {d.group(4)}"))
    events.sort(key=lambda x: x[0])
    i = 0
    while i < len(events):   # print the timeline; collapse runs of identical consecutive items
        t, e = events[i]
        j = i
        if e.startswith("monitor item"):
            while j + 1 < len(events) and events[j + 1][1].split(": ")[1:] == e.split(": ")[1:] and \
                    events[j + 1][1].startswith("monitor item"):
                j += 1
        if j - i >= 3:
            print(f"    cycle {int(t):3d}  {e}")
            print(f"       ...       ({j - i - 1} further identical items, one every {int(events[i + 1][0] - t)} cycles)")
            print(f"    cycle {int(events[j][0]):3d}  {events[j][1]}")
        else:
            for t2, e2 in events[i:j + 1]:
                print(f"    cycle {int(t2):3d}  {e2}")
        i = j + 1
    for l in out.splitlines():
        if re.match(r"UVM_(FATAL|ERROR) \S+\(\d+\)", l):
            print("    log: " + re.sub(r"\S*/(pwm_scoreboard\.sv)", r"\1", l).rstrip())
    print(f"    VERDICT {m.group(1)} {m.group(2)}")
    return m.group(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", default=str(HERE / "build"))
    ap.add_argument("--skip-rtl", action="store_true", help="do not regenerate the trace from the pwm_core RTL")
    ap.add_argument("--with-suggested-fix", action="store_true", help="also replay with the one-line change applied")
    a = ap.parse_args()
    W = pathlib.Path(a.workdir).resolve()
    OT, UVM = W / "opentitan", W / "uvm"
    H = HERE / "harness" if (HERE / "harness").is_dir() else HERE

    print("[1] fetch sources")
    fetch(OT_URL, OT_SHA, OT_PATHS, OT)
    fetch(UVM_URL, UVM_SHA, UVM_PATHS, UVM)
    print(f"    lowRISC/opentitan @ {OT_SHA}\n    verilator/uvm     @ {UVM_SHA}")
    print("    " + sh(["verilator", "--version"]).strip())

    print("[2] render templates (substitution of ${module_instance_name} by pwm only)")
    T = OT / "hw/ip_templates/pwm"
    for src, dst in [(T / "dv/env/pwm_scoreboard.sv.tpl", W / "rendered/env/pwm_scoreboard.sv"),
                     (T / "rtl/pwm_core.sv.tpl", W / "rendered/rtl/pwm_core.sv"),
                     (T / "rtl/pwm_chan.sv.tpl", W / "rendered/rtl/pwm_chan.sv")]:
        print(f"    {src.relative_to(OT)} -> {dst.relative_to(W)} ({render(src, dst)} substitutions)")

    if not a.skip_rtl:
        print("[3] regenerate the pin trace from the unmodified pwm_core RTL")
        exe = verilate(W / "rtl", "trace_tb", [OT / "hw/ip/prim/rtl"],
                       [H / "pwm_reg_pkg.sv", W / "rendered/rtl/pwm_chan.sv", W / "rendered/rtl/pwm_core.sv",
                        H / "pwm_rtl_wrap.sv", H / "trace_tb.sv"], extra=["-Wno-WIDTH", "-Wno-UNOPTFLAT"])
        for name, (trace, _, _, rtl) in CASES.items():
            if rtl is None:
                continue
            cfg, _ = read_trace(loc(trace))
            out = W / f"{name}.regenerated.txt"
            sh([exe] + [f"+{k}={v}" for k, v in {**cfg, **rtl}.items()] + [f"+out={out}"], cwd=W)
            same = out.read_text() == loc(trace).read_text()
            print(f"    {trace}: regenerated trace {'IDENTICAL to' if same else 'DIFFERS from'} the shipped file")
            if not same:
                sys.exit(1)
    else:
        print("[3] skipped (--skip-rtl)")

    dv = OT / "hw/dv/sv"
    def sources(env_dir):
        inc = [UVM / "src", OT / "hw/ip/prim/rtl", dv / "dv_utils", dv / "dv_base_reg", dv / "dv_base_agent",
               dv / "dv_lib", dv / "pwm_monitor", env_dir, H]
        files = [UVM / "src/uvm_pkg.sv", H / "uvm12_compat.svh", OT / "hw/top_earlgrey/rtl/top_pkg.sv",
                 dv / "bus_params_pkg/bus_params_pkg.sv", OT / "hw/ip/prim/rtl/prim_mubi_pkg.sv",
                 dv / "common_ifs/common_ifs_pkg.sv", dv / "str_utils/str_utils_pkg.sv",
                 dv / "dv_utils/dv_test_status_pkg.sv", dv / "dv_utils/dv_utils_pkg.sv", dv / "common_ifs/pins_if.sv",
                 H / "clk_rst_if.sv", dv / "dv_base_reg/dv_base_reg_pkg.sv", H / "csr_utils_pkg.sv",
                 dv / "dv_base_agent/dv_base_agent_pkg.sv", H / "dv_lib_pkg.sv", H / "tl_agent_pkg.sv",
                 H / "cip_base_pkg.sv", H / "pwm_reg_pkg.sv", H / "pwm_ral_pkg.sv", dv / "pwm_monitor/pwm_if.sv",
                 dv / "pwm_monitor/pwm_monitor_pkg.sv", H / "pwm_env_pkg.sv", H / "replay_tb.sv"]
        return inc, files

    print("[4] build the replay testbench (unmodified pwm_monitor, pwm_item, pwm_scoreboard; real UVM)")
    inc, files = sources(W / "rendered/env")
    exe = verilate(W / "replay", "replay_tb", inc, files, extra=["-DUVM", "-DUVM_NO_DPI"])
    print(f"    {exe.relative_to(W)}")

    print("[5] replay")
    verdicts = {}
    for name, (trace, cfg_at, en_at, _) in CASES.items():
        print(f"  {name} ({trace})")
        verdicts[name] = replay(exe, loc(trace), cfg_at, en_at, W / f"{name}.replay.log")

    if a.with_suggested_fix:
        print("[6] replay with the suggested one-line change (synchronized[ii] = 1'b0 when a channel becomes enabled)")
        s = (W / "rendered/env/pwm_scoreboard.sv").read_text()
        if s.count(FIX_OLD) != 1:
            sys.exit("scoreboard text to patch not found exactly once")
        (W / "rendered_fix").mkdir(exist_ok=True)
        (W / "rendered_fix/pwm_scoreboard.sv").write_text(s.replace(FIX_OLD, FIX_NEW))
        inc, files = sources(W / "rendered_fix")
        exe_fix = verilate(W / "replay_fix", "replay_tb", inc, files, extra=["-DUVM", "-DUVM_NO_DPI"])
        for name, (trace, cfg_at, en_at, _) in CASES.items():
            print(f"  {name} ({trace})")
            replay(exe_fix, loc(trace), cfg_at, en_at, W / f"{name}.replay_fix.log")

    ok = all(v == "REJECT" for v in verdicts.values())
    print("RESULT: " + ("reproduced (unmodified scoreboard raises uvm_fatal on every case)" if ok else
                        "NOT reproduced: " + str(verdicts)))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
