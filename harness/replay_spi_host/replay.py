#!/usr/bin/env python3
"""Ground-truth replay for OpenTitan SPI Host: run the ORIGINAL spi_agent (spi_monitor, spi_item,
spi_agent_cfg, ...) and spi_host_scoreboard, plus the bench checks outside them (interface check,
bound SVA, dv/tb.sv assertions), under the real UVM library and Verilator, on a canonical trace
(harness/spi_host/INTERFACE.md Section 7), and report the verdict.

  replay.py <trace> [--version master|eg] [--items] [--verbose] [--rebuild]
            [--clk-period-ps P] [--en-scb 0|1] [--no-write-d] [--pin-order O] [--resolutions]
            [--continue-after-report]
            [--build-variant ps|nocb] [--status-read LINE ...]

The version defaults to the `version` key of the trace. Every scoreboard-side TL item and every
sequence-side statement is one ACTION placed on a trace line; an action of line i is issued in the
time step of the clock edge that starts cycle i, from a thread waiting on the bench clocking block
(as tl_monitor does). Actions of one line run in the order: D-channel items, A-channel items,
sequence statements, end of test.

  preamble (fixed, lines -20 .. -4; same spacing as rtl_harness/spi_host/spi_host_rtl_wrap.sv):
    CONFIGOPTS -20, CONTROL -17 (output enables rise on this line), CSID -14, ERROR_ENABLE -11,
    EVENT_ENABLE -8, INTR_ENABLE -5, each with its D item one line later; update_spi_agent_regs -4
  trace events:
    T on line i   A item (write TXDATA) on line i, D item on line i+1
    C on line i   A item (write COMMAND) on line i, D item on line i+1
    R on line i   A item (read RXDATA) on line i-1, D item with the data on line i
    E on line i   end of test: spi_host_scoreboard::check_phase after that line

Prints JSON: {"verdict": "ACCEPT"|"REJECT"|"HARNESS_ERROR", "components": {...}, "n_items",
"n_compared", "n_matched", "n_ignored", "n_tx_bytes", "n_rx_bytes", "n_checker_err",
"n_harness_err", "last_cycle", "completed", "reports", "version", "writes", "cfg_schedule",
"warnings", "sequence_order_ok", "race", "race_free", "wiring_ok", "regression_subslice", ["items",
"bytes"]}.
  REJECT      at least one uvm_error / uvm_fatal of a checker component (scb, agent, spi_if, sva,
              tb_assert), including the end-of-test checks. "components" gives the count each.
  n_compared  bytes taken from the monitor by compare_tx_trans and compared with the TXDATA
              prediction, plus bytes compared by compare_rx_trans (INTERFACE_CHECKER.md Section 2).
  n_ignored   samples the monitor pushed that no comparison consumed.
  warnings    departures of the events from what the sequences can produce (INTERFACE.md
              Section 6, O2-O5; INTERFACE_CHECKER.md Section 4.2, N2-N4). A run with
              sequence_order_ok = false is NOT a checker verdict for the real bench.
  race        lines on which the verdict depends on the order of same-time-step events in the
              real bench (SETTLED.md Q4): a data line that changes on the line of a sampling edge;
              an SCK edge on the line of a CSB edge.

What is compiled verbatim and what is stubbed: README.md Section 2.
"""
from __future__ import annotations
import argparse, fcntl, json, os, pathlib, re, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "rtl_harness/spi_host"))
import strace as T  # noqa: E402
sys.path.insert(0, str(HERE))
import gen_replicas  # noqa: E402

OT = ROOT / "third_party/opentitan"                     # master checkout (d19cc6e4), read-only
OT_EG = ROOT / "third_party/opentitan_eg_spi_host"      # files at 5f6c2406 (fetch_src.sh)
OT_MA = ROOT / "third_party/opentitan_master_spi_host"  # d19cc6e4 files outside the sparse cone
UVM = ROOT / "third_party/uvm/verilator-uvm/src"
ART = ROOT / "artifacts/opentitan_spi_host"
ARTV = {"master": ART / "master", "eg": ART / "earlgrey_1.0.0"}

N_PRE = 24
# line of the A item of each preamble write (the wrapper's A handshakes are one cycle earlier)
PRE = [(-20, 0, "configopts"), (-17, 1, "control"), (-14, 2, "csid"), (-11, 3, "error_enable"),
       (-8, 4, "event_enable"), (-5, 5, "intr_enable")]
PRE_AGENT = -4
CONTROL_VALUE = (1 << 31) | (1 << 29)     # SPIEN, OUTPUT_EN; watermarks 0
ERROR_ENABLE, EVENT_ENABLE, INTR_ENABLE = 0x1f, 0, 0
ST_ACTIVE, ST_TXSTALL, ST_RXSTALL = 30, 27, 23
NAMES = {0: "configopts", 1: "control", 2: "csid", 3: "error_enable", 4: "event_enable", 5: "intr_enable",
         6: "agent", 7: "tx", 8: "cmd", 9: "rx_d", 10: "eot", 11: "wr_d", 12: "rx_a", 13: "st_a", 14: "st_d"}
RANK = {9: 0, 11: 0, 14: 0, 0: 1, 1: 1, 2: 1, 3: 1, 4: 1, 5: 1, 7: 1, 8: 1, 12: 1, 13: 1, 6: 2, 10: 3}
VERBATIM = {  # file name -> directory under the artifact of the version; each read exactly once
    "spi_host_scoreboard.sv": "dv/env", "spi_segment_item.sv": "dv/env", "spi_transaction_item.sv": "dv/env",
    "spi_host_env_cfg.sv": "dv/env", "spi_host_seq_cfg.sv": "dv/env", "spi_passthrough_if.sv": "dv/env",
    "spi_monitor.sv": "spi_agent", "spi_agent_cfg.sv": "spi_agent", "spi_item.sv": "spi_agent",
    "spi_agent_cov.sv": "spi_agent", "spi_flash_cmd_info.sv": "spi_agent", "spi_if.sv": "spi_agent",
    "spi_agent.sv": "spi_agent", "spi_driver.sv": "spi_agent",
    "spi_host_driver.sv": "spi_agent", "spi_device_driver.sv": "spi_agent", "spi_sequencer.sv": "spi_agent",
    "spi_host_reg_pkg.sv": "rtl", "spi_host_data_stable_sva.sv": "dv/sva"}


# Patches to original files (README.md Section 3). Each entry: file name -> list of (old, new); every
# `old` must occur exactly once. The patched copy is written to <build>/patched/, which precedes the
# artifact directories in the include search order; the artifact is not modified.
PATCHES = {
    # Verilator 5.050: "Illegal assignment: Array element types are not equivalent (IEEE 1800-2023
    # 6.22.2)" for the two whole-array assignments between `ref logic [7:0] data[$]` and
    # `bit [7:0] data_arr[]` in spi_agent_cfg::swap_byte_order. Element-wise copies replace them.
    # The function is called by spi_device_driver.sv only (master :76, :116; eg :84, :124), i.e. when
    # the device agent sends an item; no item is sent in the replay.
    "spi_agent_cfg.sv": [
        ("    data_arr = data;\n",
         "    data_arr = new[data.size()]; foreach (data[i]) data_arr[i] = data[i];\n"),
        ("    data = data_arr;\n",
         "    data.delete(); foreach (data_arr[i]) data.push_back(data_arr[i]);\n"),
    ],
}


def patched_sources(version, mdir) -> pathlib.Path:
    import difflib
    pdir = mdir / "patched"
    pdir.mkdir(parents=True, exist_ok=True)
    for name, subs in PATCHES.items():
        src = ARTV[version] / VERBATIM[name] / name
        a = src.read_text()
        b = a
        for old, new in subs:
            if b.count(old) != 1:
                raise SystemExit(f"patch of {name}: {old!r} occurs {b.count(old)} times")
            b = b.replace(old, new)
        if len(a.splitlines()) != len(b.splitlines()):
            raise SystemExit(f"patch of {name} changes the number of lines")
        (pdir / name).write_text(b)
        diff = "".join(difflib.unified_diff(a.splitlines(True), b.splitlines(True),
                                            f"a/{VERBATIM[name]}/{name}", f"b/{VERBATIM[name]}/{name}"))
        rec = HERE / f"patches/{name.replace('.sv', '')}.{version}.patch"
        if not rec.exists() or rec.read_text() != diff:
            raise SystemExit(f"{rec} does not record the patch that the build applies; expected:\n{diff}")
    return pdir


def version_sources(version: str):
    """Return (defines, incdirs, files) for a build. Order matters (package dependencies)."""
    common = HERE / "common"
    art = ARTV[version]
    if version == "master":
        ot, x, ver, defines = OT, OT_MA, HERE / "master", []
        dvb = ot / "hw/dv/sv"
        agent = [dvb / "dv_base_agent/dv_base_agent_pkg.sv", ver / "dv_lib_pkg.sv"]
        incdirs = [dvb / "dv_base_agent", dvb / "dv_lib"]
        envpre = [art / "dv/env/spi_host_env_cfg_pkg.sv", art / "dv/env/spi_passthrough_if.sv",
                  common / "spi_host_fsm_if.sv"]
    elif version == "eg":
        ot, x, ver, defines = OT_EG, OT_EG, HERE / "eg", ["REPLAY_EG"]
        dvb = ot / "hw/dv/sv"
        agent = [ver / "dv_lib_pkg.sv"]
        incdirs = [dvb / "dv_lib"]
        envpre = [art / "dv/env/spi_passthrough_if.sv"]
    else:
        raise SystemExit(f"unknown version {version}")
    prim = ot / "hw/ip/prim/rtl"
    incdirs = [UVM, prim, dvb / "dv_utils", dvb / "dv_base_reg"] + incdirs + \
              [art / "spi_agent", art / "dv/env", ver, common]
    files = [UVM / "uvm_pkg.sv", common / "uvm12_compat.svh", x / "hw/top_earlgrey/rtl/top_pkg.sv",
             dvb / "bus_params_pkg/bus_params_pkg.sv", prim / "prim_mubi_pkg.sv",
             dvb / "common_ifs/common_ifs_pkg.sv", dvb / "str_utils/str_utils_pkg.sv",
             dvb / "dv_utils/dv_test_status_pkg.sv", dvb / "dv_utils/dv_utils_pkg.sv",
             dvb / "common_ifs/pins_if.sv", common / "clk_rst_if.sv",
             dvb / "dv_base_reg/dv_base_reg_pkg.sv", common / "csr_utils_pkg.sv"] + agent + [
             common / "tl_agent_pkg.sv", common / "cip_base_pkg.sv", art / "rtl/spi_host_reg_pkg.sv",
             HERE / f"gen/{version}/spi_host_ral_pkg.sv",
             x / "hw/ip/spi_device/rtl/spi_device_reg_pkg.sv", x / "hw/ip/spi_device/rtl/spi_device_pkg.sv",
             ver / "spi_agent_pkg.sv", art / "spi_agent/spi_if.sv"] + envpre + [
             ver / "spi_host_env_pkg.sv", art / "dv/sva/spi_host_data_stable_sva.sv", common / "replay_tb.sv"]
    return defines, incdirs, files


def build_dir(version, variant=""):
    return ROOT / f"build/spi_host_replay_{version}{'_' + variant if variant else ''}"


def build(version="master", force=False, variant="") -> pathlib.Path:
    """variant: "" (the engine), "ps" (time unit 1 ps; control of SETTLED.md Q9), "nocb"
    (wait_clks without the clocking block; control of Q3)."""
    mdir = build_dir(version, variant)
    exe = mdir / "replay_tb"
    defines, incdirs, files = version_sources(version)
    missing = [f for f in files if not f.exists()]
    if missing:
        raise SystemExit("missing sources (run rtl_harness/spi_host/fetch_src.sh):\n" + "\n".join(map(str, missing)))
    deps = list(files) + [HERE / "gen_replicas.py"]
    for d in incdirs:
        deps += [p for p in pathlib.Path(d).glob("*.sv*")] if pathlib.Path(d) != UVM else []

    def fresh():
        return exe.exists() and all(exe.stat().st_mtime > d.stat().st_mtime for d in deps)
    if fresh() and not force:
        return exe
    (ROOT / "build").mkdir(exist_ok=True)
    # One heavy build at a time on the shared machine (the RTL harness uses the same lock).
    lock = open(ROOT / "build/spi_host_build.lock", "w")
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
        if fresh() and not force:
            return exe
        return _build_locked(version, variant, mdir, exe, defines, incdirs, files)
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()


def _build_locked(version, variant, mdir, exe, defines, incdirs, files):
    if subprocess.run([sys.executable, str(HERE / "gen_replicas.py"), "--check"]).returncode != 0:
        raise SystemExit("a replica differs from the generator output (run gen_replicas.py and review)")
    shutil.rmtree(mdir, ignore_errors=True)   # stale dependency files break an incremental make
    mdir.mkdir(parents=True, exist_ok=True)
    incdirs = [patched_sources(version, mdir)] + incdirs
    defines = list(defines) + (["REPLAY_CLK_NO_CB"] if variant == "nocb" else [])
    cmd = ["verilator", "--binary", "--timing", "--assert", "-j", "2",
           "--timescale", "1ps/1ps" if variant == "ps" else "1ns/1ps",
           "-Wno-fatal", "-Wno-lint", "-Wno-style",
           "--top-module", "replay_tb", "-Mdir", str(mdir), "-o", "replay_tb", "-DUVM",
           # UVM DPI is not used (macOS libc regcomp rejects UVM's glob-to-regex output); config_db
           # glob matching uses UVM's SystemVerilog fallback.
           "-DUVM_NO_DPI", "-CFLAGS", "-O1"]
    cmd += [f"+define+{d}" for d in defines] + [f"+incdir+{d}" for d in incdirs]
    cmd += [str(f) for f in files]
    r = subprocess.run(cmd, capture_output=True, text=True)
    (mdir / "build.log").write_text(" ".join(cmd) + "\n" + r.stdout + r.stderr)
    if r.returncode != 0 or not exe.exists():
        errs = [l for l in (r.stdout + r.stderr).splitlines() if "%Error" in l or "error:" in l]
        raise SystemExit("verilator build failed (see %s):\n%s" % (mdir / "build.log", "\n".join(errs[:40])))
    # Source integrity: every checker file was read exactly once and from the artifact directory.
    read = (mdir / "Vreplay_tb__ver.d").read_text().split()
    art_dir = ARTV[version]
    for name, sub in VERBATIM.items():
        got = [f for f in read if f.endswith("/" + name)]
        want = str(mdir / "patched" / name) if name in PATCHES else str(art_dir / sub / name)
        if got != [want]:
            raise SystemExit(f"{name} was not read (only) from {want}: {got}")
    for f in read:   # no file of the checker may carry its own time unit (SETTLED.md Q9)
        if f.startswith(str(ART)) and re.search(r"`timescale|\btimeunit\b", pathlib.Path(f).read_text()):
            raise SystemExit(f"{f} declares a time unit")
    for f in mdir.iterdir():   # keep the binary, the list of files read and the log
        if f.is_file() and f.name not in ("replay_tb", "Vreplay_tb__ver.d", "build.log"):  # patched/ is kept
            f.unlink()
    return exe


# ---------------------------------------------------------------------------------------------
def resolve_sio(l):
    """Bench wiring (dv/tb.sv master :105-110): sio[i] = sd_en[i] ? sd_o[i] : pull-up; line 1 takes
    the device level (the trace's sd_i[1]) when the IP does not drive it."""
    v = 0
    for i in range(4):
        if (l[T.SD_EN] >> i) & 1:
            b = (l[T.SD_O] >> i) & 1
        elif i == 1:
            b = (l[T.SD_I] >> 1) & 1
        else:
            b = 1
        v |= b << i
    return v


def sampling_edge(cfg, prev_sck, sck):
    """spi_agent_cfg::wait_sck_edge(SamplingEdge): posedge for {cpol,cpha} in {00, 11}."""
    pos = cfg["cpol"] == cfg["cpha"]
    return (prev_sck, sck) == ((0, 1) if pos else (1, 0))


# Legal resolutions of a clock edge at which more than one of sck, csb, sio changes (replay_tb.sv,
# +pin_order): the six strict orders, as ranks of (sck, csb, sio). "" is the engine (one NBA region).
PIN_ORDERS = {"sck<csb<sio": "012", "sck<sio<csb": "021", "csb<sck<sio": "102", "sio<sck<csb": "120",
              "csb<sio<sck": "201", "sio<csb<sck": "210"}


def races(tr: T.Trace, version, n=None):
    """Lines on which the real races of AUDIT_01.md Section 8 occur (R1, R2, R3, R5; R4 is not a
    race). A list of strings "line <i>: R<k> ...". R3 exists on master only (check_csaat)."""
    L, cfg = tr.lines, tr.cfg
    n = len(L) if n is None else n
    out = []
    cmds = [e for i, e in tr.events("C") if i < n]
    k = -1          # index of the current transaction
    samp = []       # sampling edges the monitor takes in the current transaction
    edges_after = None   # SCK edges after the last sampling edge of the commanded bytes
    first_edge_skipped = False
    for i in range(1, n):
        l, p = L[i], L[i - 1]
        fall = l[T.CSB] == 0 and p[T.CSB] == 1
        rise = l[T.CSB] == 1 and p[T.CSB] == 0
        edge = l[T.SCK] != p[T.SCK]
        se = sampling_edge(cfg, p[T.SCK], l[T.SCK])
        if fall:
            k += 1; samp = []; edges_after = None; first_edge_skipped = False
            if edge:
                out.append(f"line {i}: R2 sck edge on the line of the falling edge of csb")
            continue
        if p[T.CSB] == 1:
            continue
        # csb was low on the previous line: line i is inside the transaction or its rising edge
        if edge:
            if rise and se:
                out.append(f"line {i}: R1 sampling edge on the line of the rising edge of csb")
            if edges_after is not None:
                edges_after += 1
                if rise and edges_after == 2 and version == "master":
                    out.append(f"line {i}: R3 second sck edge after the last sample on the line of the rising edge of csb")
            if se and not rise:
                samp.append(i)
                if resolve_sio(l) != resolve_sio(p):
                    out.append(f"line {i}: R5 sio changes ({resolve_sio(p):x} -> {resolve_sio(l):x}) on the line of a sampling edge")
                need = 8 * (cmds[k][1] + 1) if 0 <= k < len(cmds) else None
                if need is not None and len(samp) == need and edges_after is None:
                    edges_after = 0
    return out


def analyse(tr: T.Trace, version=None):
    """(warnings, race, wiring_ok, regression_subslice, n_lines)."""
    L, cfg = tr.lines, tr.cfg
    w, sub = [], []
    eot = tr.eot
    n = len(L) if eot is None else eot + 1
    if eot is None:
        w.append("no eot event: check_phase runs after the last line")
    ev = [(i, e) for i, e in tr.events() if i < n]
    if any(i >= n for i, _ in tr.events()):
        w.append("O4: event after eot (not replayed)")
    if L and (L[0][T.CSB] != 1 or L[0][T.EVENT] is not None):
        w.append("line 0: csb = 0 or an event (INTERFACE.md Section 4)")
    if cfg["clkdiv"] > 1 or max(cfg["csnlead"], cfg["csntrail"], cfg["csnidle"]) > 3:
        sub.append("O1/B1: configuration above the bounds of the checker ports (replayed as given)")
    tx = [i for i, e in ev if e[0] == "T"]; cm = [i for i, e in ev if e[0] == "C"]
    rx = [i for i, e in ev if e[0] == "R"]
    if len(cm) > 2 or len(tx) > 2:
        w.append("O3: more than two commands or TXDATA writes")
    pend_tx = None
    for i, e in ev:
        if e[0] == "T":
            if pend_tx is not None:
                w.append(f"O3: TXDATA write on line {i} before the COMMAND of the previous one")
            pend_tx = (i, e)
        elif e[0] == "C":
            if pend_tx is None:
                w.append(f"O3: COMMAND on line {i} without its own TXDATA write")
            else:
                if i - pend_tx[0] < 2:
                    w.append(f"N2: COMMAND on line {i} fewer than 2 lines after its TXDATA write")
                if pend_tx[1][2] != (1 << (e[1] + 1)) - 1:
                    w.append(f"O3: tx_be {pend_tx[1][2]:x} is not the low len+1 lanes (len {e[1]})")
            if e[3] != 0 or e[4] != 0 or e[2] not in (2, 3) or e[1] not in (0, 1, 3):
                w.append(f"O2: COMMAND on line {i} outside the slice")
            if e[1] != 3:
                sub.append(f"R1: LEN {e[1]} != 3")
            pend_tx = None
    if pend_tx is not None:
        w.append("O3: TXDATA write without COMMAND")
    for a, b in zip(cm, tx[1:]):
        if b - a < 2:
            w.append(f"N2: second TXDATA write on line {b} fewer than 2 lines after the first COMMAND")
    rises = [i for i in range(1, n) if L[i][T.CSB] == 1 and L[i - 1][T.CSB] == 0]
    falls = [i for i in range(1, n) if L[i][T.CSB] == 0 and L[i - 1][T.CSB] == 1]
    for i in rx:
        if not rises or i < rises[0] + 8:
            w.append(f"O5: RXDATA read on line {i} earlier than 8 lines after the first rising edge of csb")
        prev = [r for r in rises if r <= i]
        if prev and i - prev[-1] < 12:
            sub.append(f"R3: RXDATA read on line {i} fewer than 12 lines after the rising edge of csb")
    if cm and falls and falls[0] < cm[0] + 1:
        w.append("N3: csb low earlier than 1 line after the first COMMAND")
    if falls and not cm:
        w.append("N3: csb low without a COMMAND")
    if eot is not None:
        act = [i for i in range(n - 1) if L[i][T.CSB] == 0 or L[i][T.ACTIVE] or L[i][T.EVENT] is not None]
        if act and eot - act[-1] < 16:
            w.append(f"O4/N4: eot on line {eot} fewer than 16 lines after the last activity (line {act[-1]})")
    wiring_ok = True
    for i in range(n):
        l = L[i]
        if resolve_sio(l) != l[T.SD_I]:
            wiring_ok = False
        if l[T.CSB] == 0 and not (l[T.SD_I] >> 1) & 1:
            if not any(s.startswith("R2") for s in sub):
                sub.append("R2: sd_i[1] = 0 with csb = 0")
        if (l[T.TXSTALL] or l[T.RXSTALL]) and not any(s.startswith("R4") for s in sub):
            sub.append("R4: a stall bit is 1")
    race = races(tr, version or cfg["version"], n)
    if not wiring_ok:
        w.append("W1/W2: sd_i differs from the level the bench wiring produces from sd_o, sd_en and the pull-ups "
                 "(the replay drives the resolved level)")
    return w, race, wiring_ok, sub, n


def prepare(tr: T.Trace, version=None, write_d=True, status_read=(), eot_at=None):
    """Return (simulator input text, meta) for one trace."""
    version = version or tr.cfg["version"]
    w, race, wiring_ok, sub, n = analyse(tr, version)
    L, cfg = tr.lines[:n], tr.cfg
    acts = []   # (row, code, a, b)
    for line, code, _ in PRE:
        a = {1: CONTROL_VALUE, 3: ERROR_ENABLE, 4: EVENT_ENABLE, 5: INTR_ENABLE}.get(code, 0)
        acts.append((line + N_PRE, code, a, 0))
        if write_d:
            acts.append((line + 1 + N_PRE, 11, code, 0))
    acts.append((PRE_AGENT + N_PRE, 6, 0, 0))
    eot_seen = False
    for i, l in enumerate(L):
        e = l[T.EVENT]
        if e is None:
            continue
        r = i + N_PRE
        if e[0] == "T":
            acts.append((r, 7, e[1], e[2]))
            if write_d:
                acts.append((r + 1, 11, 7, 0))
        elif e[0] == "C":
            acts.append((r, 8, e[1], (e[2] << 3) | (e[3] << 1) | e[4]))
            if write_d:
                acts.append((r + 1, 11, 8, 0))
        elif e[0] == "R":
            acts.append((r - 1, 12, 0, 0))
            acts.append((r, 9, e[1], 0))
        elif e[0] == "E" and eot_at is None:
            acts.append((r, 10, 0, 0)); eot_seen = True
    for s in status_read:   # optional STATUS read (A on line s, D on line s+1); not issued by default
        st = L[s] if 0 <= s < n else None
        val = 0 if st is None else (st[T.ACTIVE] << ST_ACTIVE) | (st[T.TXSTALL] << ST_TXSTALL) | (st[T.RXSTALL] << ST_RXSTALL)
        acts += [(s + N_PRE, 13, 0, 0), (s + 1 + N_PRE, 14, val, 0)]
    if eot_at is not None:
        acts.append((eot_at + N_PRE, 10, 0, 0)); eot_seen = True
    n_rows = n + N_PRE
    acts = sorted((a for a in acts if 0 <= a[0] < n_rows), key=lambda a: (a[0], RANK[a[1]]))
    rows = []
    for r in range(N_PRE):
        line = r - N_PRE
        flags = (1 if line >= PRE[1][0] else 0) | (2 if line >= PRE[0][0] else 0)
        rows.append(f"0 1 f 0 0 0 {flags:x}")
    for l in L:
        st = (l[T.ACTIVE] << ST_ACTIVE) | (l[T.TXSTALL] << ST_TXSTALL) | (l[T.RXSTALL] << ST_RXSTALL)
        rows.append(f"{l[T.SCK]} {l[T.CSB]} {resolve_sio(l):x} {l[T.SD_O]:x} {l[T.SD_EN]:x} {st:x} 3")
    hdr = (f"{int(version == 'eg')} {cfg['cpol']} {cfg['cpha']} {cfg['fullcyc']} {cfg['csnlead']} {cfg['csntrail']} "
           f"{cfg['csnidle']} {cfg['clkdiv']} {N_PRE} {n_rows} {len(acts)}")
    text = "\n".join([hdr] + rows + [f"{r} {c} {a:x} {b:x}" for r, c, a, b in acts]) + "\n"
    writes = {}
    for r, c, a, b in acts:
        if c in (11,):
            continue
        writes.setdefault(str(r - N_PRE), []).append(NAMES[c])
    notes = [f"trace header says version={tr.cfg['version']}, replayed on {version}"] if version != tr.cfg["version"] else []
    meta = {"version": version, "writes": {k: "+".join(v) for k, v in writes.items()},
            "cfg_schedule": "preamble", "warnings": w, "sequence_order_ok": not w, "race": race,
            "race_free": not race, "wiring_ok": wiring_ok, "regression_subslice": not sub,
            "off_regression": sub, "notes": notes,
            # AUDIT_01 R5: one line with a stall bit disables the trail check (master :413-431), and
            # the unmodified RTL never sets the bits in the slice (SETTLED.md Q8).
            "stall_bit_set": any(x.startswith("R4") for x in sub),
            # AUDIT_01 R8: a trace is usable as a witness for the real bench only if all hold
            "witness_ok": (not w) and (not race) and wiring_ok and not any(x.startswith("R4") for x in sub)}
    return text, meta


def parse_output(out, meta, verbose=False):
    m = re.search(r"VERDICT (\w+) (.*)", out)
    if not m or "REPLAY_ERROR" in out:
        return dict(meta, verdict="HARNESS_ERROR", log_tail=out[-3000:])
    res = {"verdict": m.group(1)}
    for kv in m.group(2).split():
        k, v = kv.split("=")
        res[k] = int(v)
    c = re.search(r"COMPONENTS (.*)", out)
    comp = {k: int(v) for k, v in (kv.split("=") for kv in c.group(1).split())} if c else {}
    res["sva_control_reports"] = comp.pop("sva_control", 0)
    res["components"] = {k: ("REJECT" if v else "ACCEPT") for k, v in comp.items()}
    res["component_errors"] = comp
    for key, rx in (("sva_info", r"SVA_INFO (.*)"), ("timeunit_probe", r"TIMEUNIT_PROBE (.*)")):
        mm = re.search(rx, out)
        if mm:
            res[key] = {k: int(v) for k, v in (kv.split("=") for kv in mm.group(1).split())}
    items = {}
    res["bytes"] = []
    for l in out.splitlines():
        if l.startswith("ITEM "):
            d = dict(kv.split("=", 1) for kv in l.split()[1:])
            items[int(d["idx"])] = {"idx": int(d["idx"]), "cycle": int(d["cycle"])}
        elif l.startswith("ITEM_END "):
            d = dict(kv.split("=", 1) for kv in l.split()[1:])
            items.setdefault(int(d["idx"]), {"idx": int(d["idx"]), "cycle": int(d["cycle"])})["samples_left"] = int(d["left"])
        elif l.startswith("BYTE "):
            mm = re.search(r"cycle=(-?\d+).*host: 0x([0-9a-f]+) \| device: 0x([0-9a-f]+)", l)
            if mm:
                res["bytes"].append({"cycle": int(mm.group(1)), "host": int(mm.group(2), 16), "device": int(mm.group(3), 16)})
    res["items"] = [items[k] for k in sorted(items)]
    res["reports"] = [l for l in out.splitlines() if l.startswith(("CHECKER_REPORT", "HARNESS_REPORT"))]
    mm = re.search(r"STOPPED (\d)", out)
    res["stopped_at_first_report"] = bool(mm and mm.group(1) == "1")
    res["control_reports"] = [l for l in out.splitlines() if l.startswith("CONTROL_REPORT")]
    res.update(meta)
    if verbose:
        res["log"] = out
    return res


def simulate(exe, text, meta, verbose=False, pin_order="", clk_period_ps=10000, en_scb=1, timeout=600,
             cont=False):
    with tempfile.NamedTemporaryFile("w", suffix=".rtr", delete=False) as f:
        f.write(text)
        tpath = f.name
    args = [str(exe), f"+trace={tpath}", "+UVM_VERBOSITY=UVM_MEDIUM", "+UVM_NO_RELNOTES",
            f"+clk_period_ps={clk_period_ps}", f"+en_scb={en_scb}"]
    if verbose:
        args.append("+replay_verbose")
    if pin_order:
        args.append(f"+pin_order={PIN_ORDERS.get(pin_order, pin_order)}")
    if cont:
        args.append("+replay_continue")
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=exe.parent)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        out = "REPLAY_ERROR timeout"
    os.unlink(tpath)
    res = parse_output(out, meta, verbose)
    res["clk_period_ps"] = clk_period_ps
    res["pin_order"] = pin_order or "engine"
    return res


def run(trace, version=None, verbose=False, pin_order="", clk_period_ps=10000, en_scb=1,
        build_variant="", timeout=600, cont=False, **prep_kw):
    tr = trace if isinstance(trace, T.Trace) else T.read(trace)
    version = version or tr.cfg["version"]
    exe = build(version, variant=build_variant)
    text, meta = prepare(tr, version, **prep_kw)
    return simulate(exe, text, meta, verbose, pin_order, clk_period_ps, en_scb, timeout, cont)


def signature(res):
    """What must be equal for two resolutions to agree: verdict, compared bytes, first report."""
    m = re.search(r"file=([\w.]+:\d+)", res["reports"][0]) if res.get("reports") else None
    return (res["verdict"], res.get("n_compared"), m.group(1) if m else "-")


def resolutions(trace, version=None, **kw):
    """Replay under the engine order and the six strict pin orders. Returns
    (dependent, {order: signature}): dependent is True when a legal order changes the result."""
    tr = trace if isinstance(trace, T.Trace) else T.read(trace)
    out = {"engine": signature(run(tr, version, **kw))}
    for name in PIN_ORDERS:
        out[name] = signature(run(tr, version, pin_order=name, **kw))
    return len(set(out.values())) > 1, out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("trace")
    ap.add_argument("--version", choices=["master", "eg"], help="default: the trace header")
    ap.add_argument("--clk-period-ps", type=int, default=10000, help="cfg.clk_rst_vif.clk_period_ps (T_PS)")
    ap.add_argument("--en-scb", type=int, default=1, choices=[0, 1])
    ap.add_argument("--no-write-d", action="store_true", help="omit the D-channel items of writes")
    ap.add_argument("--status-read", type=int, action="append", default=[], metavar="LINE",
                    help="add a STATUS read (A item on LINE, D item on LINE+1)")
    ap.add_argument("--eot-at", type=int, help="end of test on this line; overrides the trace")
    ap.add_argument("--pin-order", default="", choices=[""] + list(PIN_ORDERS),
                    help="race control: order in which sck, csb, sio change inside the time step of a clock "
                         "edge (default: together, the engine)")
    ap.add_argument("--resolutions", action="store_true",
                    help="replay under the engine order and the six pin orders; adds resolution_dependent")
    ap.add_argument("--continue-after-report", action="store_true",
                    help="do not stop at the first checker report (diagnostics; not what the bench does)")
    ap.add_argument("--build-variant", default="", choices=["", "ps", "nocb"],
                    help="control builds of SETTLED.md (Q9, Q3); not the engine")
    ap.add_argument("--items", action="store_true", help="include monitor items and extracted bytes")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--rebuild", action="store_true")
    a = ap.parse_args()
    tr = T.read(a.trace)
    ver = a.version or tr.cfg["version"]
    if a.rebuild:
        build(ver, force=True, variant=a.build_variant)
    kw = dict(write_d=not a.no_write_d, status_read=a.status_read, eot_at=a.eot_at)
    res = run(tr, ver, a.verbose, a.pin_order, a.clk_period_ps, a.en_scb, a.build_variant,
              cont=a.continue_after_report, **kw)
    if a.resolutions:
        dep, sig = resolutions(tr, ver, clk_period_ps=a.clk_period_ps, en_scb=a.en_scb,
                               build_variant=a.build_variant, **kw)
        res["resolution_dependent"] = dep
        res["resolutions"] = {k: list(v) for k, v in sig.items()}
    if not a.items:
        res.pop("items", None); res.pop("bytes", None)
    print(json.dumps(res, indent=1))
    sys.exit(0 if res["verdict"] in ("ACCEPT", "REJECT") else 2)
