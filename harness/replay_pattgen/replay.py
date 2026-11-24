#!/usr/bin/env python3
"""Ground-truth replay for OpenTitan PATTGEN: run the ORIGINAL pattgen_agent (pattgen_monitor,
pattgen_item, pattgen_agent_cfg) and pattgen_scoreboard, under the real UVM library and
Verilator, on a canonical trace, and report whether the checker raised uvm_error / uvm_fatal or
failed an end-of-test check.

  replay.py <trace> --version master|eg [--done-lag N | --done-seen-at C] [--en-lead N]
            [--cfg-at C] [--no-clear] [--no-disable] [--poll-at C ...] [--chk-prediv]
            [--items] [--verbose] [--rebuild]

Trace: harness/pattgen/INTERFACE.md Section 4: key=value lines, '---', then per cycle
'<enable> <intr_done> <pcl> <pda> [<done_seen> <eot>]'.

Checker-side actions derived from the trace (each is executed 1 ns after the rising edge that
starts the named line; see SAMPLING.md and README.md Section 4):
  CFG  INTR_ENABLE, SIZE, PREDIV_CH0, DATA_CH0_0, DATA_CH0_1, CTRL(enable 0) writes and the
       agent-cfg update: before line 0, or at line --cfg-at.
  EN   CTRL(enable 1) write: first line with enable = 1, minus --en-lead (default 0: PATTGEN has
       one clock and no register CDC, so the scoreboard's view leads the core by 0 cycles).
  RD1  INTR_STATE read returning done_ch0 = 1, then cfg.channel_done = 2'b01: every line with
       done_seen = 1 if the trace has that column; otherwise (first line with intr_done = 1) +
       --done-lag (default 2, the minimum the TL-UL read path allows); --done-seen-at overrides.
  CLR  INTR_STATE W1C write: first line on which intr_done has fallen (omitted with --no-clear).
  DIS  CTRL(enable 0) write: first line on which enable has fallen (omitted with --no-disable);
       cfg.channel_done = 2'b00 one line later (the sequence resumes after the D-channel response).
  EOT  end-of-test checks after the first line with eot = 1, or after the last line. Lines after
       the eot line are not driven.
Prints JSON: {"verdict": "ACCEPT"|"REJECT"|"HARNESS_ERROR", "n_items", "n_compared", "n_matched",
"n_ignored", "n_checker_err", "n_harness_err", "last_cycle", "completed", "reports", "version",
"writes", "warnings", ["items"]}. "warnings" lists departures of the planned actions from the
sequence order CFG < EN < RD1 < CLR < DIS < CD0. REJECT = at least one uvm_error / uvm_fatal raised by env.scoreboard or
env.m_pattgen_agent.* (including the end-of-test queue checks). n_ignored is always 0: the
PATTGEN scoreboard has no ignore path; the key is kept for shape compatibility with
harness/replay/replay.py.

What is compiled verbatim and what is stubbed: README.md Section 2.
"""
from __future__ import annotations
import argparse, json, os, pathlib, re, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "rtl_harness/pattgen"))
import ptrace as T  # noqa: E402

OT = ROOT / "third_party/opentitan"                    # master checkout (d19cc6e4), read-only
OT_EG = ROOT / "third_party/opentitan_eg_pattgen"      # files at 5f6c2406 (fetch_base.sh)
OT_MA = ROOT / "third_party/opentitan_master_pattgen"  # top_pkg.sv at d19cc6e4 (fetch_base.sh)
UVM = ROOT / "third_party/uvm/verilator-uvm/src"
ART = ROOT / "artifacts/opentitan_pattgen"

A_CFG, A_EN, A_RD1, A_CLR, A_DIS, A_CD0, A_RD0 = 1, 2, 4, 8, 16, 32, 64
ACTION_NAMES = {A_CFG: "CFG", A_EN: "EN", A_RD1: "RD1", A_CLR: "CLR", A_DIS: "DIS", A_CD0: "CD0", A_RD0: "RD0"}
DONE_LAG_MIN = 2


def version_sources(version: str):
    """Return (defines, incdirs, files) for a build. Order matters (package dependencies)."""
    common = HERE / "common"
    if version == "master":
        art, ot, ver, defines = ART / "master", OT, HERE / "master", []
        top = OT_MA / "hw/top_earlgrey/rtl/top_pkg.sv"
        dvb = ot / "hw/dv/sv"
        agent = [dvb / "dv_base_agent/dv_base_agent_pkg.sv", ver / "dv_lib_pkg.sv"]
        incdirs = [dvb / "dv_base_agent", dvb / "dv_lib"]
    elif version == "eg":
        art, ot, ver, defines = ART / "earlgrey_1.0.0", OT_EG, HERE / "eg", ["REPLAY_EG"]
        top = OT_EG / "hw/top_earlgrey/rtl/top_pkg.sv"
        dvb = ot / "hw/dv/sv"
        agent = [ver / "dv_lib_pkg.sv"]
        incdirs = [dvb / "dv_lib"]
    else:
        raise SystemExit(f"unknown version {version}")
    prim = ot / "hw/ip/prim/rtl"
    incdirs = [UVM, prim, dvb / "dv_utils", dvb / "dv_base_reg"] + incdirs + \
              [art / "pattgen_agent", art / "dv/env", ver, common]
    files = [UVM / "uvm_pkg.sv", common / "uvm12_compat.svh", top,
             dvb / "bus_params_pkg/bus_params_pkg.sv", prim / "prim_mubi_pkg.sv",
             dvb / "common_ifs/common_ifs_pkg.sv", dvb / "str_utils/str_utils_pkg.sv",
             dvb / "dv_utils/dv_test_status_pkg.sv", dvb / "dv_utils/dv_utils_pkg.sv",
             dvb / "common_ifs/pins_if.sv", common / "clk_rst_if.sv",
             dvb / "dv_base_reg/dv_base_reg_pkg.sv", common / "csr_utils_pkg.sv"] + agent + [
             common / "tl_agent_pkg.sv", ver / "cip_base_pkg.sv", art / "rtl/pattgen_reg_pkg.sv",
             HERE / f"gen/{version}/pattgen_ral_pkg.sv",
             art / "pattgen_agent/pattgen_if.sv", art / "pattgen_agent/pattgen_agent_pkg.sv",
             ver / "pattgen_env_pkg.sv", common / "replay_tb.sv"]
    return defines, incdirs, files


def patched_monitor(version, mdir) -> pathlib.Path:
    """Apply patches/pattgen_monitor.<version>.patch to the ORIGINAL monitor; write the result to
    <mdir>/patched/pattgen_monitor.sv. The artifact is not modified. README.md Section 3."""
    art = ART / ("master" if version == "master" else "earlgrey_1.0.0") / "pattgen_agent/pattgen_monitor.sv"
    pdir = mdir / "patched"
    pdir.mkdir(parents=True, exist_ok=True)
    out = pdir / "pattgen_monitor.sv"
    r = subprocess.run(["patch", "--quiet", "--fuzz=0", "-o", str(out), str(art),
                        str(HERE / f"patches/pattgen_monitor.{version}.patch")], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("monitor patch does not apply exactly:\n" + r.stdout + r.stderr)
    a, b = art.read_text().splitlines(), out.read_text().splitlines()
    removed = [l for l in a if l not in b]
    added = [l for l in b if l not in a]
    if removed != ["              bit_o = cfg.vif.pda_tx[channel];"] or \
       added != ["    bit bit_v;", "              bit_v = cfg.vif.pda_tx[channel];", "    bit_o = bit_v;"] or \
       len(b) != len(a) + 2:
        raise SystemExit("patched monitor differs from the original in unexpected lines")
    return pdir


def build(version="master", force=False) -> pathlib.Path:
    mdir = ROOT / f"build/pattgen_replay_{version}"
    exe = mdir / "replay_tb"
    defines, incdirs, files = version_sources(version)
    missing = [f for f in files if not f.exists()]
    if missing:
        raise SystemExit("missing sources (run harness/replay_pattgen/fetch_base.sh):\n" +
                         "\n".join(str(m) for m in missing))
    deps = list(files) + [HERE / f"patches/pattgen_monitor.{version}.patch"]
    for d in incdirs:
        deps += [p for p in pathlib.Path(d).glob("*.sv*")] if pathlib.Path(d) != UVM else []
    if exe.exists() and not force and all(exe.stat().st_mtime > d.stat().st_mtime for d in deps):
        return exe
    # Start from an empty directory: stale Verilator dependency files break an incremental make.
    shutil.rmtree(mdir, ignore_errors=True)
    mdir.mkdir(parents=True, exist_ok=True)
    # The patched monitor copy must precede the artifact directory in the include search order.
    incdirs = [patched_monitor(version, mdir)] + incdirs
    cmd = ["verilator", "--binary", "--timing", "-j", "2",
           "--timescale", "1ns/1ps", "-Wno-fatal", "-Wno-lint", "-Wno-style",
           "--top-module", "replay_tb", "-Mdir", str(mdir), "-o", "replay_tb", "-DUVM",
           # UVM DPI is not used: macOS libc regcomp rejects UVM's glob-to-regex output. With
           # UVM_NO_DPI, config_db glob matching uses UVM's SystemVerilog fallback.
           "-DUVM_NO_DPI", "-CFLAGS", "-O1"]
    cmd += [f"+define+{d}" for d in defines] + [f"+incdir+{d}" for d in incdirs]
    cmd += [str(f) for f in files]
    r = subprocess.run(cmd, capture_output=True, text=True)
    (mdir / "build.log").write_text(" ".join(cmd) + "\n" + r.stdout + r.stderr)
    if r.returncode != 0 or not exe.exists():
        errs = [l for l in (r.stdout + r.stderr).splitlines() if "%Error" in l or "error:" in l]
        raise SystemExit("verilator build failed (see %s):\n%s" % (mdir / "build.log", "\n".join(errs[:40])))
    # Source integrity: exactly one pattgen_monitor.sv was read (the patched copy), and every other
    # pattgen_agent / dv/env file was read from the artifact directory.
    read = (mdir / "Vreplay_tb__ver.d").read_text().split()
    mons = [f for f in read if f.endswith("/pattgen_monitor.sv")]
    if mons != [str(mdir / "patched/pattgen_monitor.sv")]:
        raise SystemExit(f"unexpected monitor source(s): {mons}")
    art_dir = str(ART / ("master" if version == "master" else "earlgrey_1.0.0"))
    for name in ("pattgen_item.sv", "pattgen_agent_cfg.sv", "pattgen_agent.sv", "pattgen_driver.sv",
                 "pattgen_agent_cov.sv", "pattgen_agent_pkg.sv", "pattgen_if.sv", "pattgen_scoreboard.sv",
                 "pattgen_env_cfg.sv", "pattgen_env_cov.sv", "pattgen_channel_cfg.sv", "pattgen_seq_cfg.sv",
                 "pattgen_reg_pkg.sv"):
        got = [f for f in read if f.endswith("/" + name)]
        if len(got) != 1 or not got[0].startswith(art_dir):
            raise SystemExit(f"{name} was not read (only) from {art_dir}: {got}")
    # Keep the binary, the list of files read (Vreplay_tb__ver.d), the patched monitor and the log.
    for f in mdir.iterdir():
        if f.is_file() and f.name not in ("replay_tb", "Vreplay_tb__ver.d", "build.log"):
            f.unlink()
    return exe


def first(seq, pred, start=0):
    return next((i for i in range(start, len(seq)) if pred(seq[i])), None)


def plan(tr: T.Trace, done_lag=DONE_LAG_MIN, done_seen_at=None, en_lead=0, cfg_at=None,
         clear=True, disable=True, poll_at=()):
    """Return (pre_mask, per-line masks, n_lines_driven)."""
    cyc = tr.cycles
    n = len(cyc)
    six = n > 0 and len(cyc[0]) == 6
    if six:
        e = first(cyc, lambda c: c[T.EOT])
        if e is not None:
            n = e + 1
    cyc = cyc[:n]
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

    add(-1 if cfg_at is None else cfg_at, A_CFG)
    en = first(cyc, lambda c: c[T.EN])
    if en is not None:
        add(en - en_lead, A_EN)
    d = first(cyc, lambda c: c[T.INTR])
    if done_seen_at is not None:
        add(done_seen_at, A_RD1)
    elif six:
        for i, c in enumerate(cyc):
            if c[T.DONE_SEEN]:
                add(i, A_RD1)
    elif d is not None:
        add(d + done_lag, A_RD1)
    for p in poll_at:
        add(p, A_RD0)
    if clear and d is not None:
        add(first(cyc, lambda c: not c[T.INTR], d), A_CLR)
    if disable and en is not None:
        f = first(cyc, lambda c: not c[T.EN], en)
        if f is not None:
            add(f, A_DIS)
            add(f + 1, A_CD0)
    return pre, masks, n


def order_warnings(pre, masks):
    """The sequence performs CFG < EN < RD1 < CLR < DIS < CD0 (pattgen_base_vseq). Report any
    departure; the replay still runs the trace as planned."""
    at = {}
    for i, m in enumerate([pre] + masks):
        for bit in (A_CFG, A_EN, A_RD1, A_CLR, A_DIS, A_CD0):
            if m & bit:
                at.setdefault(bit, i - 1)  # -1 = before line 0
    w = []
    seq = [A_CFG, A_EN, A_RD1, A_CLR, A_DIS, A_CD0]
    for a, b in zip(seq, seq[1:]):
        if a in at and b in at and not at[a] < at[b] and not (a == A_CFG and at[a] == at[b] == -1):
            w.append(f"{ACTION_NAMES[a]} (line {at[a]}) is not before {ACTION_NAMES[b]} (line {at[b]})")
    if A_RD1 not in at and (A_CLR in at or A_DIS in at):
        w.append("CLR or DIS without RD1")
    if A_RD1 in at and A_DIS in at and at[A_DIS] <= at[A_RD1]:
        w.append("DIS at or before RD1: the scoreboard takes its error-injection branch and drops the expectation")
    return w


def describe(pre, masks):
    def names(m):
        return "+".join(v for k, v in ACTION_NAMES.items() if m & k)
    out = {}
    if pre:
        out["pre"] = names(pre)
    out.update({str(i): names(m) for i, m in enumerate(masks) if m})
    return out


def run(trace_path, version="master", verbose=False, chk_prediv=False, timeout=600, drv_pda_first=False,
        **plan_kw):
    exe = build(version)
    tr = T.read(trace_path)
    pre, masks, n = plan(tr, **plan_kw)
    cfg = tr.cfg
    with tempfile.NamedTemporaryFile("w", suffix=".rtr", delete=False) as f:
        f.write(f"{cfg['prediv']} {cfg['len']} {cfg['reps']} {cfg['data']:x} {cfg['polarity']} "
                f"{cfg['inact_pcl']} {cfg['inact_pda']} {n} {pre} {int(chk_prediv)}\n")
        for c, m in zip(tr.cycles[:n], masks):
            f.write(f"{c[T.PCL]} {c[T.PDA]} {m}\n")
        tpath = f.name
    args = [str(exe), f"+trace={tpath}", "+UVM_VERBOSITY=UVM_MEDIUM", "+UVM_NO_RELNOTES"]
    if verbose:
        args.append("+replay_verbose")
    if drv_pda_first:
        args.append("+drv_pda_first")
    r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=exe.parent)
    os.unlink(tpath)
    out = r.stdout + r.stderr
    m = re.search(r"VERDICT (\w+) (.*)", out)
    if not m or "REPLAY_ERROR" in out:
        return {"verdict": "HARNESS_ERROR", "log_tail": out[-3000:]}
    res = {"verdict": m.group(1)}
    for kv in m.group(2).split():
        k, v = kv.split("=")
        res[k] = int(v)
    res["items"] = []
    for l in out.splitlines():
        if l.startswith("ITEM "):
            d = dict(kv.split("=", 1) for kv in l.split()[1:])
            res["items"].append({"idx": int(d["idx"]), "cycle": int(d["cycle"]),
                                 "n_bits": int(d["n_bits"]), "bits": d.get("bits", "")})
    res["reports"] = [l for l in out.splitlines() if l.startswith(("CHECKER_REPORT", "HARNESS_REPORT"))]
    res["version"] = version
    res["writes"] = describe(pre, masks)
    res["warnings"] = order_warnings(pre, masks)
    if verbose:
        res["log"] = out
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("trace")
    ap.add_argument("--version", required=True, choices=["master", "eg"])
    ap.add_argument("--done-lag", type=int, default=DONE_LAG_MIN,
                    help="lines from the first intr_done = 1 line to the INTR_STATE read (no done_seen column)")
    ap.add_argument("--done-seen-at", type=int, help="line of the INTR_STATE read; overrides the trace")
    ap.add_argument("--en-lead", type=int, default=0, help="lines by which the CTRL enable write precedes enable")
    ap.add_argument("--cfg-at", type=int, help="line of the configuration writes (default: before line 0)")
    ap.add_argument("--no-clear", action="store_true"); ap.add_argument("--no-disable", action="store_true")
    ap.add_argument("--poll-at", type=int, action="append", default=[], help="INTR_STATE read returning 0")
    ap.add_argument("--chk-prediv", action="store_true",
                    help="set cfg.chk_prediv[0] and cfg.div[0] (no regression sequence does)")
    ap.add_argument("--drv-pda-first", action="store_true",
                    help="order the two pin-flop assignments pda, pcl (sampling experiment only)")
    ap.add_argument("--items", action="store_true", help="include monitor items in the JSON")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--rebuild", action="store_true")
    a = ap.parse_args()
    if a.rebuild:
        build(a.version, force=True)
    res = run(a.trace, a.version, a.verbose, a.chk_prediv, drv_pda_first=a.drv_pda_first, done_lag=a.done_lag, done_seen_at=a.done_seen_at,
              en_lead=a.en_lead, cfg_at=a.cfg_at, clear=not a.no_clear, disable=not a.no_disable,
              poll_at=a.poll_at)
    if not a.items:
        res.pop("items", None)
    print(json.dumps(res, indent=1))
    sys.exit(0 if res["verdict"] in ("ACCEPT", "REJECT") else 2)
