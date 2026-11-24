#!/usr/bin/env python3
"""Ground-truth replay for OpenTitan CSRNG, scenario v1: run the ORIGINAL csrng_agent
(csrng_monitor, csrng_item, push_pull monitors), the ORIGINAL csrng_scoreboard and the ORIGINAL
AES reference model (DPI) under the real UVM library and Verilator on a canonical trace, and
report whether the checker raised uvm_error / uvm_fatal.

  replay.py <trace> [--version master|eg] [--at NAME=LINE ...] [--drive-mid] [--act-before]
            [--arb-same] [--concretise] [--items] [--verbose] [--rebuild]
  replay.py --label <trace> [--out FILE]        real data -> tags (real model)
  replay.py --concretise-only <trace> [--out FILE]   tags -> real data (real model)

Trace: harness/csrng/INTERFACE.md Section 6 (reader: ctrace.py in this directory). The replay
needs concrete data (gb_bus, es_bits after '|'). A tag-level trace is concretised first with
--concretise: the real scoreboard model computes the blocks (README.md Section 6).

Scoreboard-side register accesses are ACTIONS, each with its own line; line -1 = before line 0.
An action of line i executes 1 ns after the rising edge that ends cycle i (after the monitors
and the scoreboard have processed line i); with --act-before, 4 ns before that edge. Actions of
one line execute in the statement order of csrng_base_vseq::csrng_init (master :53-62,
earlgrey :56-65):

  name         action                                                      default line
  regwen       csr_wr(ral.regwen, 1)                                       -1
  fips_force   csr_wr(ral.fips_force, fips_force << inst)                  -1
  ctrl         csr_update(ral.ctrl): enable, sw_app_enable, read_int_state -1
               true, fips_force_enable from the header (skipped by the
               csr_update rule if the mirror already holds the value)
  isre_regwen  csr_wr(ral.int_state_read_enable_regwen, 1)                 -1
  isre         csr_update(ral.int_state_read_enable) (reset value: skipped) -1
  rsi          csr_wr(ral.reseed_interval, v): only if the header value    -1 (before ctrl)
               differs from the reset value; not part of csrng_init

Prints JSON: {"verdict": "ACCEPT"|"REJECT"|"TIMEOUT"|"INVALID", "would_timeout", "n_items", "n_compared",
"n_status_compared", "n_words_compared", "n_ignored", "n_checker_err", "n_harness_err",
"last_cycle", "completed", "reports", "version", "writes", "warnings", "sequence_order_ok",
"race", "race_reasons", "liveness", "scn_oob", "sva_err", "seq_err", "seq_pending", "model",
["items"]}.
  REJECT   at least one uvm_error / uvm_fatal raised by env.scoreboard or an agent of the env.
  TIMEOUT  no checker report, and the real bench could not end the test from the final state of
           the trace: a command without acknowledgement (test timeout, 200 ms), or the scoreboard
           still in its seed wait (uvm_fatal after 1 s). "would_timeout" lists reason and source.
           Never ACCEPT.
  INVALID  no verdict: harness error, simulator crash, or the monitor-liveness check failed (a
           monitor received no clocking event, wrote a number of items different from the number
           of handshakes of the trace, or the sampled clocking-block data differ from the trace:
           README.md Section 7). "invalid_reason" says which.
  A run with sequence_order_ok = false is NOT a checker verdict for the real bench.
What is compiled verbatim, patched and stubbed: README.md Sections 2 and 3.
"""
from __future__ import annotations
import argparse, fcntl, json, os, pathlib, re, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import ctrace as T  # noqa: E402

OT = ROOT / "third_party/opentitan"                   # master checkout (d19cc6e4), read-only
OT_MA = ROOT / "third_party/opentitan_master_csrng"   # files at d19cc6e4 (fetch_base.sh)
OT_EG = ROOT / "third_party/opentitan_eg_csrng"       # files at 5f6c2406 (fetch_base.sh)
UVM = ROOT / "third_party/uvm/verilator-uvm/src"
ART = ROOT / "artifacts/opentitan_csrng"
SSL = pathlib.Path("/opt/homebrew/opt/openssl@3")
BUILD_LOCK = ROOT / "build/csrng_build.lock"          # one CSRNG build at a time on the machine

CODE = dict(regwen=0, fips_force=1, ctrl=2, isre_regwen=3, isre=4, rsi=5)
ORDER = ["regwen", "fips_force", "rsi", "ctrl", "isre_regwen", "isre"]
INIT = ["regwen", "fips_force", "ctrl", "isre_regwen", "isre"]
PATCHES = ("push_pull_agent", "csrng_if", "csrng_scoreboard", "csrng_env_pkg")


def art_dir(version):
    return ART / ("master" if version == "master" else "earlgrey_1.0.0")


def version_sources(version: str, pdir: pathlib.Path):
    """Return (defines, incdirs, sv files, c files, c include dirs). Order matters."""
    common = HERE / "common"
    art = art_dir(version)
    if version == "master":
        ot, extra, ver, defines = OT, OT_MA, HERE / "master", []
        dvb = ot / "hw/dv/sv"
        agent = [dvb / "dv_base_agent/dv_base_agent_pkg.sv", ver / "dv_lib_pkg.sv"]
        inc_ver = [dvb / "dv_base_agent", dvb / "dv_lib"]
    elif version == "eg":
        ot, extra, ver, defines = OT_EG, OT_EG, HERE / "eg", ["REPLAY_EG"]
        dvb = ot / "hw/dv/sv"
        agent = [ver / "dv_lib_pkg.sv"]
        inc_ver = [dvb / "dv_lib"]
    else:
        raise SystemExit(f"unknown version {version}")
    prim = ot / "hw/ip/prim/rtl"
    aes_m = extra / "hw/ip/aes/model"
    aes_d = extra / "hw/ip/aes/dv/aes_model_dpi"
    pp = pdir / "push_pull_agent"
    incdirs = [UVM, prim, dvb / "dv_utils", dvb / "dv_base_reg", dvb / "cip_lib"] + inc_ver + [
        pp, pp / "seq_lib", art / "csrng_agent", art / "csrng_agent/seq_lib", pdir / "env",
        art / "dv/env", ver, common]
    files = [UVM / "uvm_pkg.sv", common / "uvm12_compat.svh",
             extra / "hw/top_earlgrey/rtl/top_pkg.sv", dvb / "bus_params_pkg/bus_params_pkg.sv",
             prim / "prim_util_pkg.sv", prim / "prim_mubi_pkg.sv",
             dvb / "common_ifs/common_ifs_pkg.sv", dvb / "str_utils/str_utils_pkg.sv",
             dvb / "dv_utils/dv_test_status_pkg.sv", dvb / "dv_utils/dv_utils_pkg.sv",
             dvb / "common_ifs/pins_if.sv", common / "clk_rst_if.sv",
             dvb / "dv_base_reg/dv_base_reg_pkg.sv", common / "csr_utils_pkg.sv"] + agent + [
             common / "tl_agent_pkg.sv",
             extra / "hw/ip/lc_ctrl/rtl/lc_ctrl_state_pkg.sv", extra / "hw/ip/lc_ctrl/rtl/lc_ctrl_reg_pkg.sv",
             extra / "hw/ip/lc_ctrl/rtl/lc_ctrl_pkg.sv", ver / "cip_base_pkg.sv",
             art / "rtl/csrng_reg_pkg.sv", extra / "hw/ip/entropy_src/rtl/entropy_src_pkg.sv",
             art / "rtl/csrng_pkg.sv", extra / "hw/ip/aes/rtl/aes_reg_pkg.sv",
             extra / "hw/ip/aes/rtl/aes_pkg.sv", aes_d / "aes_model_dpi_pkg.sv",
             HERE / f"gen/{version}/csrng_ral_pkg.sv", pp / "push_pull_if.sv",
             pp / "push_pull_agent_pkg.sv", pdir / "csrng_if/csrng_if.sv",
             art / "csrng_agent/csrng_agent_pkg.sv", art / "dv/env/csrng_agents_if.sv",
             art / "dv/env/csrng_path_if.sv", pdir / "env/csrng_env_pkg.sv",
             common / "stub_ifs.sv", common / "replay_tb.sv"]
    cfiles = [aes_d / "aes_model_dpi.c", aes_m / "aes.c", aes_m / "crypto.c", common / "replay_hdl.c"]
    return defines, incdirs, files, cfiles, [aes_m, aes_d, SSL / "include"]


# ------------------------------------------------------------------------------------------------
# Patches (README.md Section 3). The artifacts are never edited: each patch is applied with
# `patch --fuzz=0` to a copy under build/csrng_replay_<version>/patched/, and the result is
# compared line by line with what the patch is allowed to change.
def _apply(patch_file, target_dir, strip=1):
    r = subprocess.run(["patch", "--quiet", "--fuzz=0", f"-p{strip}", "-d", str(target_dir),
                        "-i", str(patch_file)], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"{patch_file.name} does not apply exactly:\n{r.stdout}{r.stderr}")
    for junk in pathlib.Path(target_dir).rglob("*.orig"):
        junk.unlink()


def _delta(a: pathlib.Path, b: pathlib.Path):
    import difflib
    rem, add = [], []
    for l in difflib.unified_diff(a.read_text().splitlines(), b.read_text().splitlines(), lineterm="", n=0):
        if l.startswith("---") or l.startswith("+++") or l.startswith("@@"):
            continue
        (rem if l[0] == "-" else add).append(l[1:])
    return rem, add


SCB_REM = {"master": ["          disabled = 1;", "      csrng_cmd_fifo[app].get(cs_item[app]);"],
           "eg": ["          disabled = 1;"]}
SCB_ADD = {"master": ["    bit disabled_v;", "          disabled_v = 1;", "    disabled = disabled_v;",
                      "      csrng_item cs_item_v;", "      csrng_cmd_fifo[app].get(cs_item_v);",
                      "      cs_item[app] = cs_item_v;"],
           "eg": ["    bit disabled_v;", "          disabled_v = 1;", "    disabled = disabled_v;"]}
IF_ADD = ["    // REPLAY PATCH (Verilator 5.050): fork-free form of the original fork / join_any / disable fork.",
          "    do @(mon_cb); while (!mon_cb.cmd_rsp.csrng_rsp_ack && rst_n === 1'b1);"]
IF_REM = {"master": ["    // Otherwise wait for cmd_ack or negedge of reset, whichever comes first. The isolation fork",
                     "    // makes sure that `disable fork` doesn't kill other processes spawned by the caller.",
                     "    fork begin : isolation_fork", "      fork", "        wait_cmd_ack();",
                     "        do @(clk); while (rst_n === 1'b1); // @(negedge rst_n) does not trigger for some reason",
                     "      join_any", "      disable fork;", "    end join"],
          "eg": ["    fork", "      wait_cmd_ack();",
                 "      do @(clk); while (rst_n === 1'b1); // @(negedge rst_n) does not trigger for some reason",
                 "    join_any", "    disable fork;"]}
PKG_REM = ['  `include "csrng_virtual_sequencer.sv"', '  `include "csrng_env.sv"', '  `include "csrng_vseq_list.sv"']


def patched_tree(version, mdir, skip=()) -> pathlib.Path:
    art = art_dir(version)
    pdir = mdir / "patched"
    shutil.rmtree(pdir, ignore_errors=True)
    (pdir / "env").mkdir(parents=True)
    (pdir / "csrng_if").mkdir()
    # 1. push_pull_agent: type spelling
    shutil.copytree(art / "push_pull_agent", pdir / "push_pull_agent")
    if "push_pull_agent" not in skip:
        _apply(HERE / f"patches/push_pull_agent.{version}.patch", pdir)
        n = 0
        for f in sorted((art / "push_pull_agent").rglob("*")):
            if not f.is_file():
                continue
            g = pdir / "push_pull_agent" / f.relative_to(art / "push_pull_agent")
            want = f.read_text().replace("#(HostDataWidth, DeviceDataWidth)", "#(HostDataWidth)")
            if g.read_text() != want:
                raise SystemExit(f"patched {g} differs from the original in unexpected lines")
            n += f.read_text().count("#(HostDataWidth, DeviceDataWidth)")
        if n != 61:
            raise SystemExit(f"push_pull_agent patch: {n} substitutions, expected 61")
    # 2. csrng_if: fork-free wait_cmd_ack_or_rst_n
    shutil.copy(art / "csrng_agent/csrng_if.sv", pdir / "csrng_if/csrng_if.sv")
    if "csrng_if" not in skip:
        _apply(HERE / f"patches/csrng_if.{version}.patch", pdir / "csrng_if")
        rem, add = _delta(art / "csrng_agent/csrng_if.sv", pdir / "csrng_if/csrng_if.sv")
        want_add = IF_ADD if version == "master" else IF_ADD
        want_rem = IF_REM[version]
        if version == "master":
            want_add = ["    // Otherwise wait for cmd_ack or negedge of reset, whichever comes first."] + IF_ADD
        if rem != want_rem or add != want_add:
            raise SystemExit(f"patched csrng_if.sv differs in unexpected lines:\n-{rem}\n+{add}")
    # 3. csrng_scoreboard: output argument; (master) fifo get into an array element
    shutil.copy(art / "dv/env/csrng_scoreboard.sv", pdir / "env/csrng_scoreboard.sv")
    if "csrng_scoreboard" not in skip:
        _apply(HERE / f"patches/csrng_scoreboard.{version}.patch", pdir / "env")
        rem, add = _delta(art / "dv/env/csrng_scoreboard.sv", pdir / "env/csrng_scoreboard.sv")
        if rem != SCB_REM[version] or add != SCB_ADD[version]:
            raise SystemExit(f"patched csrng_scoreboard.sv differs in unexpected lines:\n-{rem}\n+{add}")
    elif isinstance(skip, dict) and skip.get("csrng_scoreboard"):
        _apply(pathlib.Path(skip["csrng_scoreboard"]), pdir / "env")
    # 4. csrng_env_pkg: environment reduction (not a checker file)
    shutil.copy(art / "dv/env/csrng_env_pkg.sv", pdir / "env/csrng_env_pkg.sv")
    _apply(HERE / f"patches/csrng_env_pkg.{version}.patch", pdir / "env")
    rem, add = _delta(art / "dv/env/csrng_env_pkg.sv", pdir / "env/csrng_env_pkg.sv")
    eg_rem = ['  parameter string   LIST_OF_ALERTS[]        = {"recov_alert","fatal_alert"};']
    eg_add = ['  parameter string   LIST_OF_ALERTS[2]       = {"recov_alert","fatal_alert"};']
    if rem != (eg_rem if version == "eg" else []) + PKG_REM or add != (eg_add if version == "eg" else []):
        raise SystemExit(f"reduced csrng_env_pkg.sv differs in unexpected lines:\n-{rem}\n+{add}")
    return pdir


def build(version="master", force=False, skip=(), defines_extra=(), tag="") -> pathlib.Path:
    """Build (or find cached) build/csrng_replay_<version><tag>/replay_tb. `skip`, `defines_extra`
    and `tag` exist for the patch-necessity and clocking-hazard experiments (README Sections 3, 7)."""
    mdir = ROOT / f"build/csrng_replay_{version}{tag}"
    exe = mdir / "replay_tb"
    defines, incdirs, files, cfiles, cinc = version_sources(version, mdir / "patched")
    static = [f for f in files + cfiles if (mdir / "patched") not in f.parents]
    missing = [f for f in static if not f.exists()]
    if missing:
        raise SystemExit("missing sources (run harness/replay_csrng/fetch_base.sh):\n" +
                         "\n".join(str(m) for m in missing))
    deps = static + [HERE / f"patches/{p}.{version}.patch" for p in PATCHES] + [pathlib.Path(__file__)]
    a = art_dir(version)
    for d in (a / "csrng_agent", a / "push_pull_agent", a / "dv/env", HERE / version, HERE / "common"):
        deps += list(d.glob("*.sv*"))

    def fresh():
        return exe.exists() and all(exe.stat().st_mtime > d.stat().st_mtime for d in deps
                                    if d != pathlib.Path(__file__))
    if fresh() and not force:
        return exe
    if exe.exists() and os.environ.get("CSRNG_REPLAY_NO_REBUILD"):
        return exe   # development aid: use a stale binary
    BUILD_LOCK.parent.mkdir(exist_ok=True)
    lock = open(BUILD_LOCK, "w")
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
        if fresh() and not force:
            return exe
        return _build_locked(version, mdir, exe, skip, list(defines) + list(defines_extra))
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()


def _build_locked(version, mdir, exe, skip, defines):
    shutil.rmtree(mdir, ignore_errors=True)
    mdir.mkdir(parents=True, exist_ok=True)
    pdir = patched_tree(version, mdir, skip)
    _, incdirs, files, cfiles, cinc = version_sources(version, pdir)
    cmd = ["verilator", "--binary", "--timing", "--assert", "-j", "2",
           "--timescale", "1ns/1ps", "-Wno-fatal", "-Wno-lint", "-Wno-style",
           "--top-module", "replay_tb", "-Mdir", str(mdir), "-o", "replay_tb", "-DUVM",
           # The HDL backdoor DPI of UVM is kept (csrng_scoreboard calls uvm_hdl_check_path and
           # uvm_hdl_read); its C side is common/replay_hdl.c. Regex and command-line DPI are off.
           "-DUVM_REGEX_NO_DPI", "-DUVM_CMDLINE_NO_DPI",
           "-CFLAGS", os.environ.get("CSRNG_REPLAY_OPT", "-O1") + " " + " ".join(f"-I{d}" for d in cinc),
           "-LDFLAGS", f"-L{SSL / 'lib'} -lcrypto"]
    cmd += [f"+define+{d}" for d in defines] + [f"+incdir+{d}" for d in incdirs]
    cmd += [str(f) for f in files + cfiles]
    r = subprocess.run(cmd, capture_output=True, text=True)
    (mdir / "build.log").write_text(" ".join(cmd) + "\n" + r.stdout + r.stderr)
    if r.returncode != 0 or not exe.exists():
        errs = [l for l in (r.stdout + r.stderr).splitlines() if "%Error" in l or "error:" in l]
        raise SystemExit("verilator build failed (see %s):\n%s" % (mdir / "build.log", "\n".join(errs[:40])))
    check_sources(version, mdir, skip)
    keep = ("replay_tb", "Vreplay_tb__ver.d", "build.log")
    for f in mdir.iterdir():
        if f.is_file() and f.name not in keep:
            f.unlink()
    return exe


VERBATIM = {  # file name -> artifact subdirectory it must be read from (and only from)
    "csrng_monitor.sv": "csrng_agent", "csrng_item.sv": "csrng_agent", "csrng_agent.sv": "csrng_agent",
    "csrng_agent_cfg.sv": "csrng_agent", "csrng_agent_cov.sv": "csrng_agent",
    "csrng_agent_pkg.sv": "csrng_agent", "csrng_sequencer.sv": "csrng_agent",
    "csrng_host_driver.sv": "csrng_agent", "csrng_device_driver.sv": "csrng_agent",
    "csrng_driver.sv": "csrng_agent", "csrng_env_cfg.sv": "dv/env", "csrng_env_cov.sv": "dv/env",
    "csrng_agents_if.sv": "dv/env", "csrng_path_if.sv": "dv/env", "csrng_pkg.sv": "rtl",
    "csrng_reg_pkg.sv": "rtl"}
PATCHED = {"csrng_scoreboard.sv": "env", "csrng_env_pkg.sv": "env", "csrng_if.sv": "csrng_if",
           "push_pull_monitor.sv": "push_pull_agent", "push_pull_item.sv": "push_pull_agent",
           "push_pull_if.sv": "push_pull_agent", "push_pull_agent.sv": "push_pull_agent",
           "push_pull_agent_cfg.sv": "push_pull_agent", "push_pull_driver_lib.sv": "push_pull_agent"}


def check_sources(version, mdir, skip=()):
    """Source integrity from the list of files Verilator read."""
    read = (mdir / "Vreplay_tb__ver.d").read_text().split()
    art = str(art_dir(version))
    for name, sub in VERBATIM.items():
        got = [f for f in read if f.endswith("/" + name)]
        if len(got) != 1 or got[0] != f"{art}/{sub}/{name}":
            raise SystemExit(f"{name} was not read (only) from {art}/{sub}: {got}")
    for name, sub in PATCHED.items():
        got = [f for f in read if f.endswith("/" + name)]
        if got != [str(mdir / "patched" / sub / name)]:
            raise SystemExit(f"unexpected source(s) for {name}: {got}")
    for name in ("aes.c", "aes_model_dpi.c", "crypto.c", "aes_model_dpi_pkg.sv"):
        got = [f for f in read if f.endswith("/" + name)]
        root = str(OT_MA if version == "master" else OT_EG)
        if name.endswith(".sv") and (len(got) != 1 or not got[0].startswith(root)):
            raise SystemExit(f"{name} was not read from {root}: {got}")


# ------------------------------------------------------------------------------------------------
# Real model: blocks of the reference history (model mode of the binary).
def model_blocks(version, ops, n_blocks=8, exe=None):
    """Run the real scoreboard CTR_DRBG functions and the real AES DPI model on `ops`
    (ctrace.reference_ops). Returns a list, per "G" op, of its first n_blocks blocks (ints)."""
    exe = exe or build(version)
    with tempfile.NamedTemporaryFile("w", suffix=".ops", delete=False) as f:
        f.write(T.ops_text(ops, n_blocks))
        path = f.name
    try:
        r = subprocess.run([str(exe), f"+ops={path}"], capture_output=True, text=True, timeout=600,
                           cwd=exe.parent)
    finally:
        os.unlink(path)
    out = r.stdout + r.stderr
    if "MODEL_DONE" not in out or "REPLAY_ERROR" in out or "UVM_FATAL @" in out:
        raise RuntimeError("model mode failed:\n" + out[-2000:])
    n_gen = sum(1 for o in ops if o[0] == "G")
    blocks = [[None] * n_blocks for _ in range(n_gen)]
    for m in re.finditer(r"^BLK (\d+) (\d+) ([0-9a-f]+)$", out, re.M):
        blocks[int(m.group(1))][int(m.group(2))] = int(m.group(3), 16)
    return blocks


def concretise(tr: T.Trace, version=None, exe=None, history="reference") -> T.Trace:
    """history = "reference": tag k is block k of the reference history (INTERFACE.md Section 5).
    history = "scoreboard": tag k is block k of the scoreboard's own history (README Section 6.6)."""
    version = version or tr.cfg["version"]
    return T.concretise(tr, lambda ops: model_blocks(version, ops, exe=exe), history=history)


def label(tr: T.Trace, version=None, exe=None) -> T.Trace:
    version = version or tr.cfg["version"]
    return T.label(tr, lambda ops: model_blocks(version, ops, exe=exe))


# ------------------------------------------------------------------------------------------------
def plan(tr: T.Trace, at=None):
    """Return (actions, warnings); actions = sorted list of (line, name)."""
    n = T.n_lines(tr)
    sched = {k: -1 for k in INIT}
    if tr.cfg["reseed_interval"] != 0xFFFFFFFF:
        sched["rsi"] = -1
    for k, v in (at or {}).items():
        if k not in CODE:
            raise SystemExit(f"unknown action {k!r}; names: {' '.join(CODE)}")
        sched[k] = v[0] if isinstance(v, (list, tuple)) else v
    rank = {k: i for i, k in enumerate(ORDER)}
    actions = sorted(((max(l, -1), k) for k, l in sched.items() if l < n), key=lambda x: (x[0], rank[x[1]]))
    w = []
    pos = {k: l for l, k in actions}
    for k in INIT:
        if k not in pos:
            w.append(f"{k} is never performed")
    present = [k for k in INIT if k in pos]
    for a, b in zip(present, present[1:]):
        if pos[a] > pos[b]:
            w.append(f"{a} (line {pos[a]}) is after {b} (line {pos[b]})")
    first_valid = next((i for i in range(n) if tr.lines[i].rv), None)
    late = [k for k in pos if pos[k] >= 0 and first_valid is not None and pos[k] >= first_valid]
    if late:
        w.append(f"{'+'.join(late)} at or after the first command (line {first_valid}): csrng_init completes "
                 "before any command is issued")
    return actions, w


def seq_acks(tr: T.Trace, cmds):
    """Per command: (line on which its header is first presented, line of the first
    acknowledgement at or after that line, or None). This is the acknowledgement the sequence
    takes for the command: send_cmd_req forks the command words and waits for csrng_rsp_ack at
    once (master csrng_base_vseq.sv:121-128, earlgrey :115-122)."""
    n = T.n_lines(tr)
    L = tr.lines
    out = []
    for c in cmds:
        start = c.hdr_line
        while start > 0 and L[start - 1].rv and not L[start - 1].rr:
            start -= 1
        out.append((start, next((i for i in range(start, n) if L[i].ack), None)))
    return out


def scn_oob(tr: T.Trace, cmds):
    """SCENARIO.md Section 6.3, from requester-side pins and the configuration only."""
    n = T.n_lines(tr)
    L = tr.lines
    b0 = b1 = False
    seen_uni = False
    for k, c in enumerate(cmds):
        if k == 0 and c.acmd != T.INS: b0 = True
        if k > 0 and c.acmd == T.INS: b0 = True
        if seen_uni: b0 = True
        if c.acmd not in (1, 2, 3, 4, 5): b0 = True
        if c.acmd == T.GEN and c.glen == 0: b0 = True
        if c.clen > 12: b0 = True
        if c.acmd == T.UNI and c.clen != 0: b0 = True
        if c.acmd == T.UNI: seen_uni = True
    for i in range(1, n):
        p, l = L[i - 1], L[i]
        if p.rv and not p.rr and (not l.rv or l.bus != p.bus): b1 = True     # E1
        if l.ea and not l.er: b1 = True                                       # E4
        if l.ea and p.ea: b1 = True
    if n and L[0].ea and not L[0].er: b1 = True
    # E2, as the sequence produces it (csrng_base_vseq::send_cmd_req): the next command is issued
    # after the first acknowledgement seen since the current one was issued.
    sa = seq_acks(tr, cmds)
    for k in range(len(cmds) - 1):
        if sa[k][1] is None or sa[k + 1][0] <= sa[k][1]:
            b1 = True
    b2 = tr.cfg["reseed_interval"] != 0xFFFFFFFF
    return [int(b0), int(b1), int(b2)]


def layer_l2(tr: T.Trace):
    """Hand-written equivalent of the push_pull_if assertions (L2); README Section 5.3."""
    n = T.n_lines(tr)
    L = tr.lines
    out = []
    for i in range(1, n):
        p, l = L[i - 1], L[i]
        if p.rv and not p.rr and not l.rv: out.append((i, "cmd ValidHighUntilReady_A"))
        if p.rv and not p.rr and l.rv and l.bus != p.bus: out.append((i, "cmd H_DataStableWhenValidAndNotReady_A"))
        if p.gv and not p.gr and not l.gv: out.append((i, "genbits ValidHighUntilReady_A"))
        if p.gv and not p.gr and l.gv and (l.gb != p.gb or l.tag != p.tag):
            out.append((i, "genbits H_DataStableWhenValidAndNotReady_A"))
        if p.er and not p.ea and not l.er: out.append((i, "entropy ReqHighUntilAck_A"))
    for i in range(n):
        if L[i].ea and not L[i].er: out.append((i, "entropy AckAssertedOnlyWhenReqAsserted_A"))
    return sorted(out)


def layer_l3(tr: T.Trace, cmds):
    """Hand-written equivalent of the sequence self-check (L3): csrng_base_vseq::send_cmd_req
    (master :121-131, earlgrey :115-125) forks the command words, waits for the first
    acknowledgement and checks csrng_rsp_sts == SUCCESS in that cycle; the next command follows."""
    L = tr.lines
    errs, pending = [], False
    for start, ack in seq_acks(tr, cmds):
        if ack is None:
            pending = True
            break
        if L[ack].sts != 0:
            errs.append((ack, f"csrng_rsp_sts = {L[ack].sts} at the acknowledgement the sequence waits for"))
    return errs, pending


def races(tr: T.Trace, cmds, actions):
    n = T.n_lines(tr)
    L = tr.lines
    r = []
    ev = set()
    for c in cmds:
        if c.last_line is not None:
            ev.add(c.last_line)
    for i in range(n):
        if (L[i].er and L[i].ea) or L[i].ack or (L[i].gv and (i == 0 or not L[i - 1].gv)):
            ev.add(i)
    for l, k in actions:
        if l >= 0 and l in ev:
            r.append(f"action {k} on line {l}, on which a monitor writes or samples: the order of the TL "
                     "monitor and the csrng monitors within one time step is not fixed")
    for c in cmds:
        if c.seeded and c.last_line is not None and c.seed_line == c.last_line:
            r.append(f"seed handshake and last command word on line {c.last_line}: two scoreboard threads "
                     "receive their items in the same time step")
    for i in T.twin(tr)["m11"]:
        r.append(f"acknowledgement and glen-th rising edge of genbits_valid on line {i}: the two fork branches "
                 "of csrng_monitor (master :76-85) are both runnable; the item carries glen or glen - 1 words "
                 "depending on the simulator's process order")
    for i in range(n - 1):
        if L[i].er and L[i].ea and L[i].arb != L[i + 1].arb:
            r.append(f"cmd_arb_idx_q changes at the edge that ends the seed-handshake line {i}: the value "
                     "uvm_hdl_read returns depends on the scheduling region of the read")
    return r


def prepare(tr: T.Trace, version=None, at=None):
    """Return (simulator input text, meta) for one concrete trace."""
    version = version or tr.cfg["version"]
    n = T.n_lines(tr)
    cmds = T.commands(tr)
    actions, w = plan(tr, at)
    cfg = tr.cfg
    if cfg["inst"] != 0:
        raise SystemExit("scenario v1 observes hardware interface 0")
    lines = [f"{n} {len(actions)} {cfg['fips_force_en']} {cfg['fips_force']} {cfg['reseed_interval']:x} "
             f"{cfg['lc_hw_debug_en']} {cfg['inst']}"]
    missing = 0
    for i in range(n):
        l = tr.lines[i]
        if l.gv and l.gb is None: missing += 1
        if l.ea and l.es is None: missing += 1
        lines.append(f"{l.rv} {l.rr} {l.bus:x} {l.ack} {l.sts} {l.gv} {l.gr} {l.gf} {l.er} {l.ea} {l.ef} "
                     f"{l.arb} {(l.gb or 0):x} {(l.es or 0):x}")
    if missing:
        raise SystemExit(f"{missing} lines lack concrete data (gb_bus / es_bits): concretise the trace first")
    lines += [f"{l} {CODE[k]}" for l, k in actions]
    oob = scn_oob(tr, cmds)
    if cfg["enable"] != 1:
        w.append("enable = 0 is outside scenario v1 (cfg_oob); the replay writes CTRL.ENABLE = true")
    l3, pend = layer_l3(tr, cmds)
    rc = races(tr, cmds, actions)
    writes = {}
    for l, k in actions:
        key = "pre" if l < 0 else str(l)
        writes[key] = (writes[key] + "+" + k) if key in writes else k
    meta = {"version": version, "writes": writes, "warnings": w,
            "sequence_order_ok": not w and not oob[1], "scn_oob": oob,
            "race": bool(rc), "race_reasons": rc,
            "sva_err": [f"line {i}: {m}" for i, m in layer_l2(tr)],
            "seq_err": [f"line {i}: {m}" for i, m in l3], "seq_pending": pend,
            "_expect": T.expected_counts(tr), "_n": n}
    return "\n".join(lines) + "\n", meta


_LINEMAP = {}


def orig_line(version, fname, line):
    """Line of the ORIGINAL file for a line of the patched copy the simulator reports."""
    sub = {"csrng_scoreboard.sv": "dv/env", "csrng_if.sv": "csrng_agent"}.get(fname)
    if sub is None:
        return line
    key = (version, fname)
    if key not in _LINEMAP:
        import difflib
        a = (art_dir(version) / sub / fname).read_text().splitlines()
        pd = ROOT / f"build/csrng_replay_{version}/patched" / ("env" if sub == "dv/env" else "csrng_if") / fname
        b = pd.read_text().splitlines()
        m = {}
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            for k in range(j2 - j1):
                m[j1 + k + 1] = (i1 + k + 1) if tag == "equal" else min(i1 + k, i2 - 1 if i2 > i1 else i1) + 1
        _LINEMAP[key] = m
    return _LINEMAP[key].get(line, line)


def _annotate(version, report):
    m = re.search(r"file=(\S+?):(\d+) ", report)
    if not m:
        return report
    o = orig_line(version, m.group(1), int(m.group(2)))
    return report if o == int(m.group(2)) else report.replace(m.group(0), f"file={m.group(1)}:{m.group(2)} orig_line={o} ", 1)


def parse_output(out, meta, verbose=False):
    meta = dict(meta)
    exp = meta.pop("_expect", {})
    n = meta.pop("_n", 0)
    res = {"verdict": "INVALID"}
    m = re.search(r"^COUNTERS (.*)$", out, re.M)
    if not m or "REPLAY_ERROR" in out:
        res.update(meta, invalid_reason="harness error: " + (re.findall(r"REPLAY_ERROR.*", out) or ["no COUNTERS line"])[0],
                   log_tail=out[-3000:])
        return res
    c = {k: int(v) for k, v in (kv.split("=") for kv in m.group(1).split())}
    reports = [_annotate(meta.get("version"), l) for l in out.splitlines()
               if l.startswith(("CHECKER_REPORT", "HARNESS_REPORT", "SVA_REPORT"))]
    chk = [l for l in reports if l.startswith("CHECKER_REPORT")]
    st_fail = sum(1 for l in chk if ".status" in l and "cmd_sts" in l)
    wd_fail = sum(1 for l in chk if "genbits_q[i]" in l or "fips_q[i]" in l)
    res["n_items"] = c["n_items"]
    res["n_status_compared"] = c["n_status_ok"] + st_fail
    res["n_words_compared"] = c["n_words_ok"] + wd_fail
    res["n_compared"] = res["n_status_compared"] + res["n_words_compared"]
    res["n_ignored"] = c["n_items"] - res["n_status_compared"]
    res["n_checker_err"] = c["n_chk_err"]
    res["n_harness_err"] = c["n_harness_err"]
    res["n_sva_real"] = c["n_sva_err"]
    res["last_cycle"] = c["last_cycle"]
    res["completed"] = c["finished"]
    res["n_skipped_writes"] = c["n_skipped_writes"]
    res["hdl_reads"] = c["hdl_reads"]
    res["reports"] = reports
    res["model"] = [l[6:] for l in out.splitlines() if l.startswith("MODEL ") and "cycle=-1" not in l]
    res["seeds"] = [int(x) for x in re.findall(r"^SEED idx=\d+ cycle=(-?\d+)", out, re.M)]
    res["items"] = []
    for l in out.splitlines():
        if l.startswith("ITEM "):
            d = dict(re.findall(r"(\w+)=\s*(\S+)", l))
            res["items"].append({"idx": int(d["idx"]), "cycle": int(d["cycle"]), "acmd": int(d["acmd"]),
                                 "clen": int(d["clen"]), "flags": int(d["flags"]), "glen": int(d["glen"]),
                                 "status": int(d["status"]), "n_words": int(d["n_words"]),
                                 "fips": "" if d["fips"] == "-" else d["fips"],
                                 "words": [] if d["words"] == "-" else d["words"].split(",")})
    # Monitor liveness (README Section 7): clocking events delivered through each monitor's own
    # virtual interface, items each monitor wrote, handshakes on its pins.
    aborted = not c["finished"]
    live = {
        "cmd_monitor": {"clocking_events": c["cb_cmd"], "items": c["mon_cmd"], "handshakes_sampled": c["hs_cmd"],
                        "handshakes_on_pins": c["pin_cmd"], "expected": exp.get("cmd_words")},
        "genbits_monitor": {"clocking_events": c["cb_gb"], "items": c["mon_gb"], "handshakes_sampled": c["hs_gb"],
                            "handshakes_on_pins": c["pin_gb"], "expected": exp.get("gb_handshakes")},
        "entropy_monitor": {"clocking_events": c["cb_es"], "items": c["mon_es"], "handshakes_sampled": c["hs_es"],
                            "handshakes_on_pins": c["pin_es"], "expected": exp.get("seeds")},
        "csrng_monitor": {"clocking_events": c["cb_if"], "items": c["n_items"],
                          "expected_items": exp.get("csrng_items"),
                          "genbits_valid_rises": c["gv_rise"], "expected_rises": exp.get("gv_rises"),
                          "acks_sampled": c["ack_seen"], "expected_acks": exp.get("acks")},
        "clock_edges": c["n_clk_edges"], "static_refs": c["scb_cmd"] >= 0,
        # the testbench's static readers of the same sampled clocking-block variables
        "static": {k: c.get(k) for k in ("scb_cmd", "scb_gb", "scb_if", "scb_es", "shs_cmd", "shs_gb", "shs_es",
                                         "sack", "sgv", "h_cmd", "h_gb", "h_es", "h_gv", "h_sts")},
    }
    bad = []
    probes_off = c["cb_cmd"] == 0 and c["cb_gb"] == 0 and c["cb_if"] == 0 and c["cb_es"] == 0 and c["n_clk_edges"] > 0
    for name in ("cmd_monitor", "genbits_monitor", "entropy_monitor", "csrng_monitor"):
        e = live[name]
        if e["clocking_events"] == 0:
            bad.append(f"{name} received no clocking event")
        elif abs(e["clocking_events"] - c["n_clk_edges"]) > 1:
            bad.append(f"{name} received {e['clocking_events']} clocking events in {c['n_clk_edges']} clock cycles")
        if name == "csrng_monitor":
            # The csrng monitor waits on csrng_if.mon_cb for genbits_valid edges and for the
            # acknowledgement; its items are compared with the count the original source
            # prescribes for the trace (ctrace.monitor_twin).
            if not aborted and not probes_off:
                if e["genbits_valid_rises"] != e["expected_rises"]:
                    bad.append(f"csrng_if.mon_cb showed {e['genbits_valid_rises']} genbits_valid rises; the trace has {e['expected_rises']}")
                if e["acks_sampled"] != e["expected_acks"]:
                    bad.append(f"csrng_if.mon_cb showed {e['acks_sampled']} acknowledgement cycles; the trace has {e['expected_acks']}")
            if (not aborted and e["items"] != e["expected_items"]) or (aborted and e["items"] > e["expected_items"]):
                bad.append(f"csrng_monitor wrote {e['items']} items; the original source prescribes {e['expected_items']} for the trace")
            else:
                got = [(i["cycle"], i["status"], i["n_words"]) for i in res["items"]]
                want = [tuple(x) for x in (exp.get("items") or [])][:len(got)]
                if exp.get("items") is not None and got != want:
                    k = next(j for j in range(len(got)) if got[j] != want[j])
                    bad.append(f"csrng_monitor item {k} is (line, status, words) = {got[k]}; the original source "
                               f"prescribes {want[k]}")
            continue
        tol = 1 if aborted else 0
        if abs(e["items"] - e["handshakes_sampled"]) > tol:
            bad.append(f"{name} wrote {e['items']} items for {e['handshakes_sampled']} sampled handshakes")
        if not aborted and e["expected"] is not None and e["items"] != e["expected"]:
            bad.append(f"{name} wrote {e['items']} items; the trace has {e['expected']} handshakes")
        if aborted and e["items"] == 0 and e["handshakes_on_pins"] > 1:
            bad.append(f"{name} wrote no item for {e['handshakes_on_pins']} handshakes on the pins")
    if live["static_refs"] and not aborted:
        st = live["static"]
        for k, e in (("shs_cmd", "cmd_words"), ("shs_gb", "gb_handshakes"), ("shs_es", "seeds"), ("sack", "acks"),
                     ("sgv", "gv_rises"), ("h_cmd", "h_cmd"), ("h_gb", "h_gb"), ("h_es", "h_es"), ("h_gv", "h_gv"),
                     ("h_sts", "h_sts")):
            if exp.get(e) is not None and st[k] != exp[e]:
                bad.append(f"sampled clocking-block data: {k} = {st[k]}, the trace gives {exp[e]}")
    live["idle"] = [k for k in ("cmd_monitor", "genbits_monitor", "entropy_monitor") if live[k]["items"] == 0]
    res["liveness"] = live
    res.update(meta)
    if c["n_harness_err"] > 0:
        res["verdict"], res["invalid_reason"] = "INVALID", "harness error report"
    elif bad:
        res["verdict"], res["invalid_reason"] = "INVALID", "liveness: " + "; ".join(bad)
    elif c["n_chk_err"] > 0:
        res["verdict"] = "REJECT"
    elif not c["finished"]:
        res["verdict"], res["invalid_reason"] = "INVALID", "run did not complete"
    else:
        res["verdict"] = "ACCEPT"
    # Test-end semantics (README Section 5.5): what the real bench would do if the state at the
    # end of the trace persisted. Never reported as ACCEPT.
    wt = []
    ver = meta.get("version")
    if res.get("seq_pending"):
        wt.append({"reason": "a command has no acknowledgement: the sequence stays in wait_cmd_ack_or_rst_n and the "
                             "test ends in the test timeout (200 ms)",
                   "source": ("csrng_base_vseq.sv:127" if ver == "master" else "csrng_base_vseq.sv:121") +
                             "; dv_base_test.sv:15,117-118"})
    if c["finished"] and c["n_chk_err"] == 0:
        done = res["items"][:res["n_status_compared"]]
        n_seeded = sum(1 for i in done if i["acmd"] in (T.INS, T.RES))
        n_exec = sum(1 for m in res["model"] if ("Instantiate of app 0" in m or "Reseed of app 0" in m
                                                 or "entropy" in m))
        if n_seeded > n_exec:
            wt.append({"reason": "the scoreboard thread of the instance is still in its seed wait"
                                 + (f" and {res['n_ignored']} later item(s) were never processed" if res["n_ignored"] else "")
                                 + ": uvm_fatal after 1 s (DV_SPINWAIT), or the test timeout",
                       "source": "csrng_scoreboard.sv:142-159" if ver == "master" else "csrng_scoreboard.sv:109-123"})
    res["would_timeout"] = wt
    res["gen_open_at_end"] = bool(exp.get("gen_open"))
    if res["verdict"] == "ACCEPT" and wt:
        res["verdict"] = "TIMEOUT"
    if verbose:
        res["log"] = out
    return res


def simulate(exe, text, meta, verbose=False, drive_mid=False, act_before=False, arb_same=False, timeout=600):
    with tempfile.NamedTemporaryFile("w", suffix=".rtr", delete=False) as f:
        f.write(text)
        tpath = f.name
    args = [str(exe), f"+trace={tpath}"]
    if verbose: args.append("+replay_verbose")
    if drive_mid: args.append("+drive_mid")
    if act_before: args.append("+act_before")
    if arb_same: args.append("+arb_same")
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=exe.parent)
        out = r.stdout + r.stderr
        if r.returncode < 0:
            out += f"\nREPLAY_ERROR simulator killed by signal {-r.returncode}"
    except subprocess.TimeoutExpired:
        out = "REPLAY_ERROR timeout"
    os.unlink(tpath)
    return parse_output(out, meta, verbose)


def run(trace, version=None, verbose=False, timeout=600, drive_mid=False, act_before=False, arb_same=False,
        at=None, do_concretise=False, exe=None):
    tr = trace if isinstance(trace, T.Trace) else T.read(trace)
    version = version or tr.cfg["version"]
    exe = exe or build(version)
    unreal = None
    if do_concretise:
        tr = concretise(tr, version, exe, history="scoreboard" if do_concretise == "scoreboard" else "reference")
        unreal = getattr(tr, "unrealised", [])
    text, meta = prepare(tr, version, at)
    if unreal is not None:
        meta["concretise_unrealised"] = unreal
    return simulate(exe, text, meta, verbose, drive_mid, act_before, arb_same, timeout)


def parse_at(items):
    at = {}
    for x in items or []:
        k, v = x.split("=")
        at[k] = int(v)
    return at


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("trace")
    ap.add_argument("--version", choices=["master", "eg"], help="default: the trace's version key")
    ap.add_argument("--at", action="append", metavar="NAME=LINE", help="place one action: " + " ".join(CODE))
    ap.add_argument("--drive-mid", action="store_true", help="write the pins in the middle of the cycle")
    ap.add_argument("--act-before", action="store_true",
                    help="execute the actions of line i before the monitors process line i")
    ap.add_argument("--arb-same", action="store_true",
                    help="uvm_hdl_read returns arb_idx of the seed line itself (default: next line)")
    ap.add_argument("--concretise", action="store_true", help="compute gb_bus from gb_tag with the real model")
    ap.add_argument("--concretise-scb", action="store_true",
                    help="as --concretise, with tag k = block k of the SCOREBOARD's own history (replay only)")
    ap.add_argument("--label", action="store_true", help="print the trace with gb_tag computed from gb_bus")
    ap.add_argument("--concretise-only", action="store_true", help="print the concretised trace")
    ap.add_argument("--out")
    ap.add_argument("--items", action="store_true", help="include monitor items in the JSON")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--rebuild", action="store_true")
    a = ap.parse_args()
    tr0 = T.read(a.trace)
    ver = a.version or tr0.cfg["version"]
    if a.rebuild:
        build(ver, force=True)
    if a.label or a.concretise_only:
        t2 = label(tr0, ver) if a.label else concretise(tr0, ver, history="scoreboard" if a.concretise_scb else "reference")
        txt = T.dumps(t2)
        pathlib.Path(a.out).write_text(txt) if a.out else sys.stdout.write(txt)
        sys.exit(0)
    res = run(tr0, ver, a.verbose, drive_mid=a.drive_mid, act_before=a.act_before, arb_same=a.arb_same,
              at=parse_at(a.at), do_concretise="scoreboard" if a.concretise_scb else a.concretise)
    if not a.items:
        res.pop("items", None)
    print(json.dumps(res, indent=1))
    sys.exit(0 if res["verdict"] in ("ACCEPT", "REJECT", "TIMEOUT") else 2)
