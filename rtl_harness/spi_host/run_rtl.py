#!/usr/bin/env python3
"""Build (cached) and run the real OpenTitan spi_host top under Verilator; emit a canonical trace.

  run_rtl.py --out t.txt [--variant master|eg|<mutant>] key=value ...

Variants: "master", "eg" (earlgrey_1.0.0 RTL, prims and TL-UL), or a mutant registered in
rtl_harness/spi_host/mutants/<name>/ (replacement RTL files with the names of the originals, plus
base.txt containing "master" or "eg").

Keys (all decimal or 0x; defaults in DEFAULTS):
  cpol cpha fullcyc csnlead csntrail csnidle clkdiv        CONFIGOPTS
  n_cmd                                                    1 or 2
  len1 dir1 data1 be1 / len2 dir2 data2 be2                 COMMAND.LEN, DIRECTION, TXDATA word, byte
                                                           enables (default: low len+1 lanes)
  speed1 csaat1 speed2 csaat2                              0 in the slice
  tx1_at cmd1_gap tx2_at cmd2_gap                          request cycles (trace_tb.sv header)
  rx_lag rx_gap do_rx eot_gap                              RXDATA polling, end of test
  dev_mode dev_bits                                        spi_dev_model.sv
  txwm rxwm erren evten intren                             arbitrary preamble values
Trace format: harness/spi_host/INTERFACE.md Section 7 (rtl_harness/spi_host/strace.py).
"""
import argparse, fcntl, os, pathlib, re, shutil, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import strace as T  # noqa: E402

OT = ROOT / "third_party/opentitan"
OT_EG = ROOT / "third_party/opentitan_eg_spi_host"      # 5f6c2406 (fetch_src.sh)
OT_MA = ROOT / "third_party/opentitan_master_spi_host"  # d19cc6e4 files outside the sparse cone
ART = ROOT / "artifacts/opentitan_spi_host"
RTL = {"master": ART / "master/rtl", "eg": ART / "earlgrey_1.0.0/rtl"}
BASEDIR = {"master": OT, "eg": OT_EG}
EXTRA = {"master": OT_MA, "eg": OT_EG}
IP_FILES = ["spi_host_reg_pkg.sv", "spi_host_cmd_pkg.sv", "spi_host_reg_top.sv", "spi_host_window.sv",
            "spi_host_command_queue.sv", "spi_host_data_fifos.sv", "spi_host_byte_merge.sv",
            "spi_host_byte_select.sv", "spi_host_shift_register.sv", "spi_host_fsm.sv", "spi_host_core.sv",
            "spi_host.sv"]
DEFAULTS = dict(cpol=0, cpha=0, fullcyc=0, csnlead=0, csntrail=0, csnidle=0, clkdiv=0, n_cmd=1,
                len1=3, dir1=2, data1=0x12345678, speed1=0, csaat1=0, len2=3, dir2=2, data2=0x9abcdef0,
                speed2=0, csaat2=0, tx1_at=2, cmd1_gap=3, tx2_at=40, cmd2_gap=3, rx_lag=12, rx_gap=4,
                do_rx=1, eot_gap=20, dev_mode=0, dev_bits=0xffffffffffffffff, txwm=0, rxwm=0, erren=0x1f,
                evten=0, intren=0, max_lines=4000)
HEX_KEYS = ("data1", "data2", "dev_bits")


def base_of(variant):
    if variant in ("master", "eg"):
        return variant
    return (HERE / "mutants" / variant / "base.txt").read_text().strip()


def packages(base):
    """Packages in dependency order (compiled before everything else)."""
    b, x = BASEDIR[base], EXTRA[base]
    prim = b / "hw/ip/prim/rtl"
    p = [x / "hw/top_earlgrey/rtl/top_pkg.sv", prim / "prim_util_pkg.sv", prim / "prim_mubi_pkg.sv",
         prim / "prim_secded_pkg.sv", prim / "prim_alert_pkg.sv", prim / "prim_subreg_pkg.sv",
         prim / "prim_count_pkg.sv"]
    if base == "master":
        p += [x / "hw/top_earlgrey/rtl/autogen/top_racl_pkg.sv"]
    p += [b / "hw/ip/tlul/rtl/tlul_pkg.sv", x / "hw/ip/spi_device/rtl/spi_device_reg_pkg.sv",
          x / "hw/ip/spi_device/rtl/spi_device_pkg.sv"]
    return p


def libdirs(base):
    b = BASEDIR[base]
    d = [b / "hw/ip/prim/rtl", b / "hw/ip/prim_generic/rtl", b / "hw/ip/tlul/rtl"]
    if base == "eg":
        d.append(HERE / "eg_prim_abs")  # stand-ins for the primgen-generated abstract primitives
    return d


def ip_sources(variant):
    base = base_of(variant)
    srcs = {n: RTL[base] / n for n in IP_FILES}
    if variant not in ("master", "eg"):
        for f in (HERE / "mutants" / variant).glob("*.sv"):
            srcs[f.name] = f
    return srcs


def export_copies(variant, gdir):
    """Write spi_host_reg_top_exp / spi_host_exp: copies of the two files with five added output
    ports (README.md Section 5). Each replacement must match exactly once."""
    srcs = ip_sources(variant)
    gdir.mkdir(parents=True, exist_ok=True)

    def sub1(s, a, b, name):
        if s.count(a) != 1:
            raise SystemExit(f"export patch: {a!r} occurs {s.count(a)} times in {name}")
        return s.replace(a, b)

    ports = ("  output logic       wrap_st_txstall_o,\n  output logic       wrap_st_rxstall_o,\n"
             "  output logic       wrap_st_active_o,\n  output logic       wrap_st_ready_o,\n"
             "  output logic [7:0] wrap_st_rxqd_o,\n")
    s = srcs["spi_host_reg_top.sv"].read_text()
    if s.count("module spi_host_reg_top\n") == 1:     # master: parameter list follows
        s = sub1(s, "module spi_host_reg_top\n", "module spi_host_reg_top_exp\n", "spi_host_reg_top.sv")
    else:                                             # earlgrey: no parameters
        s = sub1(s, "module spi_host_reg_top (\n", "module spi_host_reg_top_exp (\n", "spi_host_reg_top.sv")
    s = sub1(s, "  // To HW\n", ports + "  // To HW\n", "spi_host_reg_top.sv")
    k = s.rindex("endmodule")
    s = (s[:k] + "  assign wrap_st_txstall_o = status_txstall_qs;\n  assign wrap_st_rxstall_o = status_rxstall_qs;\n"
         "  assign wrap_st_active_o  = status_active_qs;\n  assign wrap_st_ready_o   = status_ready_qs;\n"
         "  assign wrap_st_rxqd_o    = status_rxqd_qs;\n" + s[k:])
    s = re.sub(r"endmodule\s*:\s*spi_host_reg_top\b", "endmodule : spi_host_reg_top_exp", s)
    (gdir / "spi_host_reg_top_exp.sv").write_text(s)
    s = srcs["spi_host.sv"].read_text()
    s = sub1(s, "module spi_host\n", "module spi_host_exp\n", "spi_host.sv")
    s = sub1(s, "  output logic             intr_error_o,\n", ports + "  output logic             intr_error_o,\n",
             "spi_host.sv")
    if s.count("  spi_host_reg_top #(") == 1:      # master
        s = sub1(s, "  spi_host_reg_top #(", "  spi_host_reg_top_exp #(", "spi_host.sv")
    else:                                         # earlgrey: no parameters
        s = sub1(s, "  spi_host_reg_top u_reg (", "  spi_host_reg_top_exp u_reg (", "spi_host.sv")
    s = sub1(s, "    .reg2hw,\n", "    .reg2hw,\n    .wrap_st_txstall_o, .wrap_st_rxstall_o, .wrap_st_active_o,\n"
             "    .wrap_st_ready_o, .wrap_st_rxqd_o,\n", "spi_host.sv")
    s = re.sub(r"endmodule\s*:\s*spi_host\b", "endmodule : spi_host_exp", s)
    (gdir / "spi_host_exp.sv").write_text(s)
    return [gdir / "spi_host_reg_top_exp.sv", gdir / "spi_host_exp.sv"]


def sources(variant, export=False, gdir=None):
    """(explicit files in order, library directories, defines, include dir)."""
    base = base_of(variant)
    srcs = ip_sources(variant)
    files = packages(base) + [srcs[n] for n in IP_FILES]
    if export:
        files += export_copies(variant, gdir)
    files += [HERE / "spi_host_rtl_wrap.sv", HERE / "spi_dev_model.sv"]
    defines = (["SPI_HOST_EG"] if base == "eg" else []) + (["SPI_HOST_WRAP_EXPORT"] if export else [])
    return files, libdirs(base), defines, BASEDIR[base] / "hw/ip/prim/rtl"


def build(variant="master", force=False) -> pathlib.Path:
    mdir = ROOT / f"build/spi_host_rtl_{variant}"
    exe = mdir / "trace_tb"
    files, libs, defines, incdir = sources(variant)
    deps = files + [HERE / "trace_tb.sv"]

    def fresh():
        return exe.exists() and all(exe.stat().st_mtime > d.stat().st_mtime for d in deps)
    if fresh() and not force:
        return exe
    (ROOT / "build").mkdir(exist_ok=True)
    lock = open(ROOT / "build/spi_host_build.lock", "w")   # one heavy build at a time (shared machine)
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
        if fresh() and not force:
            return exe
        shutil.rmtree(mdir, ignore_errors=True)
        mdir.mkdir(parents=True)
        cmd = ["verilator", "--binary", "--timing", "-j", "2", "-Wno-fatal", "-Wno-lint", "-Wno-style",
               "--timescale", "1ns/1ps", "--top-module", "trace_tb", "-Mdir", str(mdir), "-o", "trace_tb",
               f"-I{incdir}", "+libext+.sv", "-CFLAGS", "-O1"]
        cmd += [x for d in libs for x in ("-y", str(d))] + [f"-D{d}" for d in defines] + [str(d) for d in deps]
        r = subprocess.run(cmd, capture_output=True, text=True)
        (mdir / "build.log").write_text(" ".join(cmd) + "\n" + r.stdout + r.stderr)
        if r.returncode != 0 or not exe.exists():
            errs = [l for l in (r.stdout + r.stderr).splitlines() if "%Error" in l or "error:" in l]
            sys.exit(f"verilator build failed (see {mdir / 'build.log'}):\n" + "\n".join(errs[:40]))
        for f in mdir.iterdir():   # keep the binary, the list of files read and the log
            if f.is_file() and f.name not in ("trace_tb", "Vtrace_tb__ver.d", "build.log"):
                f.unlink()
        return exe
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()


def files_read(variant):
    """Design files Verilator read for the variant (from its dependency file)."""
    build(variant)
    d = (ROOT / f"build/spi_host_rtl_{variant}/Vtrace_tb__ver.d").read_text().split()
    return [pathlib.Path(f) for f in d if f.endswith((".sv", ".svh")) and "/verilator/" not in f]


def full_cfg(cfg):
    full = dict(DEFAULTS); full.update(cfg)
    for k in (1, 2):
        if f"be{k}" not in full:
            full[f"be{k}"] = (1 << (full[f"len{k}"] + 1)) - 1 if full[f"len{k}"] < 4 else 0xf
    return full


def plusargs(full):
    return [f"+{k}={full[k]:x}" if k in HEX_KEYS else f"+{k}={full[k]}" for k in full]


def run(cfg: dict, variant="master", out=None) -> T.Trace:
    unknown = set(cfg) - set(DEFAULTS) - {"be1", "be2"}
    if unknown:
        raise SystemExit(f"unknown keys {sorted(unknown)}")
    exe = build(variant)
    full = full_cfg(cfg)
    body = pathlib.Path(out).resolve() if out else ROOT / f"build/spi_host_scratch/last_trace_{variant}.txt"
    body.parent.mkdir(parents=True, exist_ok=True)
    raw = body.with_suffix(body.suffix + f".raw{os.getpid()}_{id(cfg)}")
    subprocess.run([str(exe)] + plusargs(full) + [f"+out={raw}"], check=True, capture_output=True)
    text = raw.read_text()
    raw.unlink()
    if "TB_ERROR" in text:
        raise SystemExit("testbench error:\n" + "\n".join(l for l in text.splitlines() if "TB_ERROR" in l))
    hdr = {k: full[k] for k in T.CFG_KEYS if k != "version"}
    hdr["version"] = base_of(variant)
    tr = T.Trace(hdr, [T.parse_line(l) for l in text.splitlines() if l.strip()])
    T.write(body, tr, comment=[f"rtl_harness/spi_host/run_rtl.py variant={variant} " +
                               " ".join(f"{k}={full[k]:#x}" if k in HEX_KEYS else f"{k}={full[k]}"
                                        for k in full if k not in T.CFG_KEYS)])
    return tr


def run_dump(cfg: dict, variant, dump_path):
    """Run and write the per-cycle stimulus/output dump (trace_tb.sv, dump_row). Testbench errors
    (for example a trace without end of test) are not fatal here. Returns the list of rows."""
    exe = build(variant)
    full = full_cfg(cfg)
    raw = pathlib.Path(str(dump_path) + ".body")
    subprocess.run([str(exe)] + plusargs(full) + [f"+out={raw}", f"+dump={dump_path}"], check=True, capture_output=True)
    raw.unlink()
    return [l.split() for l in pathlib.Path(dump_path).read_text().splitlines()], full


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True); ap.add_argument("--variant", default="master")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("kv", nargs="*")
    a = ap.parse_args()
    cfg = {k: int(v, 0) for k, v in (x.split("=") for x in a.kv)}
    tr = run(cfg, a.variant, a.out)
    if not a.quiet:
        print(T.show(tr, 0, 200))
