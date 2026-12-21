#!/usr/bin/env python3
"""Ground-truth replay for OpenTitan PATTGEN: run the ORIGINAL pattgen_agent (pattgen_monitor,
pattgen_item, pattgen_agent_cfg) and pattgen_scoreboard, under the real UVM library and
Verilator, on a canonical trace, and report whether the checker raised uvm_error / uvm_fatal or
failed an end-of-test check.

  replay.py <trace> --version master|eg [--at NAME=LINE ...] [--cfg-at C] [--agent-cfg-lag N]
            [--en-lead N] [--done-lag N | --done-seen-at C] [--no-clear] [--no-disable]
            [--poll-at C ...] [--chk-prediv] [--items] [--verbose] [--rebuild]

Trace: harness/pattgen/INTERFACE.md Section 4: key=value lines, '---', then per cycle
'<enable> <intr_done> <pcl> <pda> [<done_seen> <eot>]'.

Every scoreboard-side register access and every sequence-side cfg update is one ACTION with its
own line. An action of line i executes 1 ns after the rising edge that starts cycle i (after the
monitor has processed the pins of line i); line -1 means before line 0. Actions of one line
execute in the statement order of pattgen_base_vseq.sv of the version (ORDER below).

  name    action                                         default line
  ie      write INTR_ENABLE                              1   } the lines at which the wrapper
  size    write SIZE                                     3   } rtl_harness/pattgen/pattgen_rtl_wrap.sv
  prediv  write PREDIV_CH0                               5   } makes the value visible to the core
  data0   write DATA_CH0_0                               7   } (we in cycles 0,2,..,10; lead 0)
  data1   write DATA_CH0_1                               9   }
  ctrl    write CTRL (polarity, inactive levels)         11  }
  agent   update_pattgen_agent_cfg (polarity, length)    eg: 10 (statement before the CTRL write,
                                                         after the DATA_CH0_1 response);
                                                         master: 12 + --agent-cfg-lag (statement
                                                         after the CTRL response; d_ready delay
                                                         0..10 in the real bench, default 0)
  en      write CTRL, enable_ch0 = 1                     first line with enable = 1, minus --en-lead
  rd1     read INTR_STATE returning done_ch0 = 1         each line with done_seen = 1; without that
                                                         column (first intr_done = 1 line) +
                                                         --done-lag (default and minimum 2)
  cd1     cfg.channel_done = 2'b01                       line of rd1
  clr     write INTR_STATE = 1 (W1C)                     first line on which intr_done has fallen
  dis     write CTRL, enable_ch0 = 0                     first line on which enable has fallen
  cd0     cfg.channel_done = 2'b00                       line of dis + 1
  rd0     read INTR_STATE returning 0                    --poll-at only

If enable rises before line 12 the wrapper's configuration schedule does not fit the trace; the
seven configuration actions are then placed before line 0 ("cfg_schedule": "pre"). --cfg-at C
moves the block so that ie is on line C (C = -1: all before line 0). --at NAME=LINE overrides any
single action (LINE = -1: before line 0; repeatable for rd1 / rd0). End of test: after the first
line with eot = 1, else after the last line; later lines are not driven.

Prints JSON: {"verdict": "ACCEPT"|"REJECT"|"HARNESS_ERROR", "n_items", "n_compared", "n_matched",
"n_ignored", "n_checker_err", "n_harness_err", "last_cycle", "completed", "reports", "version",
"writes", "cfg_schedule", "warnings", "sequence_order_ok", ["items"]}.
  REJECT     at least one uvm_error / uvm_fatal raised by env.scoreboard or env.m_pattgen_agent.*
             (including the end-of-test queue checks).
  n_ignored  expectations the scoreboard dropped in its error-injection branch
             (pattgen_scoreboard.sv master :158-164, :283-284: CTRL enable 0 while start && !stop).
  warnings   departures of the planned actions from the order the sequence can produce. A run
             with sequence_order_ok = false is NOT a checker verdict for the real bench.

What is compiled verbatim and what is stubbed: README.md Section 2.
"""
from __future__ import annotations
import argparse, fcntl, json, os, pathlib, re, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "rtl_harness/pattgen"))
import ptrace as T  # noqa: E402

OT = ROOT / "third_party/opentitan"                    # master checkout (d19cc6e4), read-only
OT_EG = ROOT / "third_party/opentitan_eg_pattgen"      # files at 5f6c2406 (fetch_base.sh)
OT_MA = ROOT / "third_party/opentitan_master_pattgen"  # top_pkg.sv at d19cc6e4 (fetch_base.sh)
UVM = ROOT / "third_party/uvm/verilator-uvm/src"
ART = ROOT / "artifacts/opentitan_pattgen"

# Action codes of common/replay_tb.sv.
CODE = dict(ie=0, size=1, prediv=2, data0=3, data1=4, ctrl=5, agent=6, en=7, rd1=8, cd1=9, clr=10,
            dis=11, cd0=12, rd0=13)
# Statement order within one time step (pattgen_base_vseq.sv of each version):
#   master: ie :134; size :218; prediv :219; data0, data1 :220 (:190-196); ctrl :221-224;
#           agent :226; en :253 (:404); INTR_STATE read :269; cd1 :303; clr :304 (:414-417);
#           dis :306; cd0 :343.
#   eg:     ie :77; size :110-112; prediv :113; data0 :114; data1 :115; agent :119; ctrl :120;
#           en :175 (:314); INTR_STATE read :192 (:319); cd1 :222; clr :223 (:325-337); dis :224;
#           cd0 :256.
ORDER = {
    "master": ["ie", "size", "prediv", "data0", "data1", "ctrl", "agent", "en", "rd0", "rd1", "cd1",
               "clr", "dis", "cd0"],
    "eg":     ["ie", "size", "prediv", "data0", "data1", "agent", "ctrl", "en", "rd0", "rd1", "cd1",
               "clr", "dis", "cd0"],
}
# Lines at which pattgen_rtl_wrap.sv makes each configuration write visible to the core.
WRAP_LINES = dict(ie=1, size=3, prediv=5, data0=7, data1=9, ctrl=11)
WRAP_EN_MIN = 12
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
    def fresh():
        return exe.exists() and all(exe.stat().st_mtime > d.stat().st_mtime for d in deps)
    if fresh() and not force:
        return exe
    # One build at a time per version: a second caller (another agent, a batch worker) waits for
    # the lock and then finds the binary fresh instead of deleting a directory that is being built.
    lock = open(ROOT / f"build/pattgen_replay_{version}.lock", "w")
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
        if fresh() and not force:
            return exe
        return _build_locked(version, mdir, exe, defines, incdirs, files)
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()


def _build_locked(version, mdir, exe, defines, incdirs, files):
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


def plan(tr: T.Trace, version="master", done_lag=DONE_LAG_MIN, done_seen_at=None, en_lead=0, cfg_at=None,
         agent_cfg_lag=0, clear=True, disable=True, poll_at=(), at=None):
    """Return (actions, n_lines_driven, cfg_schedule); actions = sorted list of (line, name)."""
    cyc = tr.cycles
    n = len(cyc)
    six = n > 0 and len(cyc[0]) == 6
    if six:
        e = first(cyc, lambda c: c[T.EOT])
        if e is not None:
            n = e + 1
    cyc = cyc[:n]
    sched = {}  # name -> list of lines
    en = first(cyc, lambda c: c[T.EN])
    if cfg_at is None:
        cfg_at = WRAP_LINES["ie"] if (en is None or en >= WRAP_EN_MIN) else -1
    if cfg_at < 0:
        cfg_schedule = "pre"
        for k in list(WRAP_LINES) + ["agent"]:
            sched[k] = [-1]
    else:
        cfg_schedule = "wrapper" if cfg_at == WRAP_LINES["ie"] else f"wrapper{cfg_at - WRAP_LINES['ie']:+d}"
        off = cfg_at - WRAP_LINES["ie"]
        for k, l in WRAP_LINES.items():
            sched[k] = [l + off]
        # eg: the statement precedes the CTRL write (sequence resumes after the DATA_CH0_1 response);
        # master: it follows the CTRL response (A handshake in cycle ctrl-1, D one cycle later).
        sched["agent"] = [sched["ctrl"][0] - 1] if version == "eg" else [sched["ctrl"][0] + 1 + agent_cfg_lag]
    if en is not None:
        sched["en"] = [en - en_lead]
    d = first(cyc, lambda c: c[T.INTR])
    if done_seen_at is not None:
        sched["rd1"] = [done_seen_at]
    elif six:
        sched["rd1"] = [i for i, c in enumerate(cyc) if c[T.DONE_SEEN]]
    elif d is not None:
        sched["rd1"] = [d + done_lag]
    if poll_at:
        sched["rd0"] = list(poll_at)
    if clear and d is not None:
        f = first(cyc, lambda c: not c[T.INTR], d)
        if f is not None:
            sched["clr"] = [f]
    if disable and en is not None:
        f = first(cyc, lambda c: not c[T.EN], en)
        if f is not None:
            sched["dis"] = [f]
    for k, v in (at or {}).items():
        if k not in CODE:
            raise SystemExit(f"unknown action {k!r}; names: {' '.join(CODE)}")
        sched[k] = list(v) if isinstance(v, (list, tuple)) else [v]
    if "cd1" not in (at or {}) and "rd1" in sched:
        sched["cd1"] = list(sched["rd1"])
    if "cd0" not in (at or {}) and "dis" in sched:
        sched["cd0"] = [sched["dis"][0] + 1]
    rank = {k: i for i, k in enumerate(ORDER[version])}
    actions = sorted(((max(l, -1), k) for k, ls in sched.items() for l in ls if l < n),
                     key=lambda x: (x[0], rank[x[1]]))
    return actions, n, cfg_schedule


def order_warnings(actions, version):
    """Departures from what pattgen_base_vseq can produce. The replay still runs the plan."""
    at = {}
    for l, k in actions:
        at.setdefault(k, l)
    w = []
    chain = [k for k in ORDER[version] if k != "rd0"]
    strict = {("ctrl", "en"), ("agent", "en"), ("en", "rd1"), ("cd1", "clr"), ("clr", "dis"), ("dis", "cd0")}
    present = [k for k in chain if k in at]
    for a, b in zip(present, present[1:]):
        bad = at[a] >= at[b] if ((a, b) in strict and at[b] >= 0) else at[a] > at[b]
        if bad:
            w.append(f"{a} (line {at[a]}) is not before {b} (line {at[b]})")
    for k in ("ie", "size", "prediv", "data0", "data1", "ctrl", "agent"):
        if k not in at:
            w.append(f"{k} is never performed")
    if "rd1" not in at and ("clr" in at or "dis" in at):
        w.append("clr or dis without rd1")
    if "rd1" in at and "dis" in at and at["dis"] <= at["rd1"]:
        w.append("dis at or before rd1: the scoreboard takes its error-injection branch and drops the expectation")
    if "en" in at and any(l > at["en"] for l, k in actions if k == "ctrl"):
        w.append("ctrl (enable 0) after en: the scoreboard takes its error-injection branch")
    return w


def describe(actions):
    out = {}
    for l, k in actions:
        key = "pre" if l < 0 else str(l)
        out[key] = (out[key] + "+" + k) if key in out else k
    return out


def prepare(tr: T.Trace, version, chk_prediv=False, **plan_kw):
    """Return (simulator input text, meta) for one trace."""
    actions, n, cfg_schedule = plan(tr, version, **plan_kw)
    cfg = tr.cfg
    lines = [f"{cfg['prediv']} {cfg['len']} {cfg['reps']} {cfg['data']:x} {cfg['polarity']} "
             f"{cfg['inact_pcl']} {cfg['inact_pda']} {n} {len(actions)} {int(chk_prediv)}"]
    lines += [f"{c[T.PCL]} {c[T.PDA]}" for c in tr.cycles[:n]]
    lines += [f"{l} {CODE[k]}" for l, k in actions]
    w = order_warnings(actions, version)
    meta = {"version": version, "writes": describe(actions), "cfg_schedule": cfg_schedule,
            "warnings": w, "sequence_order_ok": not w}
    return "\n".join(lines) + "\n", meta


def parse_output(out, meta, verbose=False):
    m = re.search(r"VERDICT (\w+) (.*)", out)
    if not m or "REPLAY_ERROR" in out:
        return dict(meta, verdict="HARNESS_ERROR", log_tail=out[-3000:])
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
    res.update(meta)
    if verbose:
        res["log"] = out
    return res


def simulate(exe, text, meta, verbose=False, drv_pda_first=False, timeout=600):
    with tempfile.NamedTemporaryFile("w", suffix=".rtr", delete=False) as f:
        f.write(text)
        tpath = f.name
    args = [str(exe), f"+trace={tpath}", "+UVM_VERBOSITY=UVM_MEDIUM", "+UVM_NO_RELNOTES"]
    if verbose:
        args.append("+replay_verbose")
    if drv_pda_first:
        args.append("+drv_pda_first")
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=exe.parent)
        out = r.stdout + r.stderr
        if r.returncode:   # a run without a verdict must say why: -9 is a kill (an out-of-memory kill gives no output)
            out += f"\nREPLAY_EXIT {r.returncode}" + (f" (signal {-r.returncode})" if r.returncode < 0 else "")
    except subprocess.TimeoutExpired:
        out = "REPLAY_ERROR timeout"
    os.unlink(tpath)
    return parse_output(out, meta, verbose)


def run(trace_path, version="master", verbose=False, chk_prediv=False, timeout=600, drv_pda_first=False,
        **plan_kw):
    exe = build(version)
    text, meta = prepare(T.read(trace_path), version, chk_prediv, **plan_kw)
    return simulate(exe, text, meta, verbose, drv_pda_first, timeout)


def parse_at(items):
    at = {}
    for x in items or []:
        k, v = x.split("=")
        at.setdefault(k, []).append(int(v))
    return at


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("trace")
    ap.add_argument("--version", required=True, choices=["master", "eg"])
    ap.add_argument("--done-lag", type=int, default=DONE_LAG_MIN,
                    help="lines from the first intr_done = 1 line to the INTR_STATE read (no done_seen column)")
    ap.add_argument("--done-seen-at", type=int, help="line of the INTR_STATE read; overrides the trace")
    ap.add_argument("--en-lead", type=int, default=0, help="lines by which the CTRL enable write precedes enable")
    ap.add_argument("--cfg-at", type=int, help="line of the INTR_ENABLE write; the other configuration "
                    "actions keep the wrapper's spacing (default 1; -1: all before line 0)")
    ap.add_argument("--agent-cfg-lag", type=int, default=0,
                    help="master: extra lines between the CTRL response and update_pattgen_agent_cfg")
    ap.add_argument("--at", action="append", metavar="NAME=LINE",
                    help="place one action: " + " ".join(CODE))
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
              en_lead=a.en_lead, cfg_at=a.cfg_at, agent_cfg_lag=a.agent_cfg_lag, clear=not a.no_clear,
              disable=not a.no_disable, poll_at=a.poll_at, at=parse_at(a.at))
    if not a.items:
        res.pop("items", None)
    print(json.dumps(res, indent=1))
    sys.exit(0 if res["verdict"] in ("ACCEPT", "REJECT") else 2)
