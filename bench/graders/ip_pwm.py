#!/usr/bin/env python3
"""PWM adapter of the ScoreboardBench graders: strict trace reader, scenario rules, calibrated
oracle parameter sets, unmodified-RTL baseline, replay on the real UVM classes.

Calibration and qualifications built in (sources: docs/RESULTS_E05.md, docs/AUDIT_E05.md,
docs/RESULTS_E04.md, docs/AUDIT_E04.md):

  ORACLE_SETS   A trace violates the specification only if the specification layer reports under
                EVERY parameter set of the version, and every set admits an output latency of the
                documented minimum plus 0 to LAT_SLACK (8) clocks:
                  eg      doc (LAT 2..10, EN_LAT=1) and impl (LAT 1..9, EN_LAT=0: the latencies of
                          the earlgrey implementation, RESULTS_E05 3.1, deviation D1).
                  master  doc (LAT 2..10).
                Reason (bench/AUDIT_02.md, Section 3.1; AUDIT_E05, Section 2.2 and Section 7,
                claim 6): the documentation states "a minimum two clock delay" "in addition to
                delay of the clock domain crossing"; a longer synchroniser is conformant; no
                statement about a late start or a uniform latency is supported as a violation.
                The first edition admitted one extra clock on master and none on earlgrey, and
                graded a uniformly delayed copy of the RTL output as an escape (21 false accepts).
                The range was chosen by the benchmark's author; the oracle owner has not decided
                the admissible latency range. For earlgrey the extension of the refutation is the
                second audit's reading of identical documentation text, not a verdict of AUDIT_E05.
  DELAYED COPY  Independently of the oracle: a trace whose pwm column equals the unmodified RTL's
                column delayed by any constant d >= 1 (the first d lines constant) is not a
                violation (delayed_copy()). This covers delays beyond LAT_SLACK.
  BASELINE      The unmodified RTL of the version must be clean under these parameters
                (eg: impl; master: defaults) and accepted by the real classes.
  EXCLUSIONS    DUTY_CYCLE.A = B = 0x7fff (start-up fidelity, checker_models/AUDIT_01.md D1;
                classes EG-RESETDC, C4); earlgrey configurations whose specified duty rounds to 0 %
                (EG-DC0: the earlgrey text admits a reading, "0<d<T", under which a one-beat pulse
                is no violation); heartbeat with A = B (S1: undefined by the documentation);
                a start pulse that is not the first enabled cycle (M-START: the surviving
                realisation is an injected glitch; the late-start realisation is refuted).
  LEADS         Scoreboard lead over the core-domain register update: 3 or 4 core cycles.
"""
from __future__ import annotations
import pathlib, re, sys, tempfile

from common import ROOT, Refuse, cached_exe, pin_build, MAX_FILE_BYTES, plain_name, load_module, scrub_path

MAX_CYCLES, MIN_CYCLES, MAX_CLK_DIV = 4096, 32, 3
LEADS = (3, 4)
LAT_SLACK = 8
ORACLE_SETS = {"master": [("doc", dict(LAT_MIN=2, LAT_MAX=2 + LAT_SLACK))],
               "eg": [("doc", dict(LAT_MIN=2, LAT_MAX=2 + LAT_SLACK)), ("impl", dict(LAT_MIN=1, LAT_MAX=1 + LAT_SLACK, EN_LAT=0))]}
BASELINE_PARAMS = {"master": {}, "eg": dict(LAT=1, EN_LAT=0)}
EXCLUDE_REQ = {"master": [], "eg": ["REQ-10"]}
CHECKER = {"master": "OpenTitan PWM pwm_monitor + pwm_scoreboard, master, lowRISC/opentitan@d19cc6e4",
           "eg": "OpenTitan PWM pwm_monitor + pwm_scoreboard, earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406"}
_T = None


def tools():
    """(trace, oracle, replay, rtl) modules; cached binaries only."""
    global _T
    if _T is None:
        scrub_path("harness/replay_pattgen", "rtl_harness/pattgen")
        T = load_module("trace", ROOT / "tools/trace.py")            # shadows the stdlib module of that name, as every tool of this repository does
        S = load_module("pwm_spec_model", ROOT / "spec/pwm_spec_model.py")
        R = load_module("run_rtl", ROOT / "rtl_harness/run_rtl.py")
        RP = load_module("replay", ROOT / "harness/replay/replay.py")
        pin_build(R, lambda v: ROOT / f"build/rtl_{v}/trace_tb", "python3 rtl_harness/run_rtl.py --variant <v> --out /tmp/t.txt")
        pin_build(RP, lambda v: ROOT / f"build/replay_{v}/replay_tb", "python3 harness/replay/replay.py <trace> --version <v>")
        _T = (T, S, RP, R)
    return _T


# ------------------------------------------------------------------------------------------------
# Strict reader and scenario
# ------------------------------------------------------------------------------------------------
def parse_trace_text(text, ncols, name="trace"):
    """(Trace, None) or (None, reason). Canonical form of tools/trace.py, checked strictly."""
    T = tools()[0]
    cfg, keys, cycles, body = {}, [], [], False
    for ln, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        if line == "---":
            if body:
                return None, f"{name}:{ln}: second separator"
            body = True
        elif not body:
            m = re.fullmatch(r"([a-z_]+)=(0x[0-9a-fA-F]{1,8}|[0-9]{1,10})", line)
            if not m or m.group(1) not in T.CFG_KEYS:
                return None, f"{name}:{ln}: not a configuration line"
            keys.append(m.group(1)); cfg[m.group(1)] = int(m.group(2), 0)
        else:
            tok = line.split()
            if len(tok) != ncols or any(t not in ("0", "1") for t in tok):
                return None, f"{name}:{ln}: expected {ncols} columns of 0/1"
            cycles.append(tuple(int(t) for t in tok))
            if len(cycles) > MAX_CYCLES:
                return None, f"{name}: more than {MAX_CYCLES} cycles"
    if sorted(keys) != sorted(T.CFG_KEYS):
        return None, f"{name}: header must give each of {T.CFG_KEYS} exactly once"
    if len(cycles) < MIN_CYCLES:
        return None, f"{name}: {len(cycles)} cycles; allowed {MIN_CYCLES}..{MAX_CYCLES}"
    return T.Trace(cfg, cycles), None


def read_trace_strict(sub, name, ncols):
    if not plain_name(name):
        return None, "trace must be a plain file name inside the submission directory"
    p = sub / name
    if p.is_symlink() or not p.is_file():
        return None, f"{name}: not a regular file"
    if p.stat().st_size > MAX_FILE_BYTES:
        return None, f"{name}: larger than {MAX_FILE_BYTES} bytes"
    try:
        text = p.read_text(encoding="ascii")
    except (UnicodeDecodeError, OSError) as e:
        return None, f"{name}: not ASCII text ({type(e).__name__})"
    return parse_trace_text(text, ncols, name)


def msb(cfg, v):
    return v >> (15 - cfg["dc_resn"])


def period(cfg):
    return (cfg["clk_div"] + 1) << (cfg["dc_resn"] + 1)


def mode(cfg):
    return "plain" if not cfg["blink_en"] else ("heartbeat" if cfg["htbt_en"] else "blink")


def check_config(cfg, version):
    lim = dict(clk_div=MAX_CLK_DIV, dc_resn=15, en=1, invert=1, phase_delay=0xFFFF, blink_en=1, htbt_en=1,
               dc_a=0xFFFF, dc_b=0xFFFF, blink_x=0xFFFF, blink_y=0xFFFF)
    for k, hi in lim.items():
        if not 0 <= cfg[k] <= hi:
            return f"{k}={cfg[k]} outside 0..{hi}"
    if cfg["dc_a"] == 0x7FFF and cfg["dc_b"] == 0x7FFF:
        return "DUTY_CYCLE.A = B = 0x7fff is excluded (start-up fidelity: checker_models/AUDIT_01.md D1; AUDIT_E04 C4; AUDIT_E05 EG-RESETDC)"
    if cfg["htbt_en"] and not cfg["blink_en"]:
        return "htbt_en = 1 requires blink_en = 1"
    if cfg["blink_en"] and cfg["htbt_en"] and cfg["dc_a"] == cfg["dc_b"]:
        return "heartbeat with DUTY_CYCLE.A = B is excluded (undefined by the documentation: AUDIT_E04, S1)"
    if version == "eg" and (msb(cfg, cfg["dc_a"]) == 0 or (cfg["blink_en"] and msb(cfg, cfg["dc_b"]) == 0)):
        return ("earlgrey configurations whose specified duty rounds to 0 % are excluded (AUDIT_E05, EG-DC0: "
                "the earlgrey text admits a reading under which a one-beat pulse is no violation)")
    return None


def in_region(cfg, region):
    """region: {"mode": [...], "<cfg key>": [lo, hi], ...}. Returns a reason or None."""
    for k, v in (region or {}).items():
        if k == "mode":
            if mode(cfg) not in v:
                return f"mode {mode(cfg)} is outside the instance's region {v}"
        elif k == "period":
            if not v[0] <= period(cfg) <= v[1]:
                return f"pulse period {period(cfg)} is outside the instance's region {v}"
        elif not v[0] <= cfg[k] <= v[1]:
            return f"{k}={cfg[k]} is outside the instance's region {v[0]}..{v[1]}"
    return None


def rises_once(col):
    if not col or col[0] != 0 or 1 not in col:
        return None
    k = col.index(1)
    return k if all(col[k:]) else None


def check_scenario(tr, version, region=None):
    """Scenario v2 (regression write order). Four columns. Returns (reason or None, info)."""
    info = {}
    why = check_config(tr.cfg, version) or in_region(tr.cfg, region)
    if why:
        return why, info
    cyc = tr.cycles
    k = rises_once([c[0] for c in cyc])
    if k is None or k < 6:
        return "cntr_en must be 0 at cycle 0, rise exactly once at a cycle >= 6 and stay 1", info
    if [c[1] for c in cyc] != [int(i == k) for i in range(len(cyc))]:
        return "start_cntr must be 1 exactly in the first cycle with cntr_en = 1", info
    if tr.cfg["en"] != 1:
        return "en=1 is required in the header", info
    e = rises_once([c[3] for c in cyc])
    if e is None or e <= k:
        return "en (column 4) must rise exactly once, after cntr_en (regression write order), and stay 1", info
    info.update(cntr_en_at=k, en_wr_at=e, gap=e - k, period=period(tr.cfg), mode=mode(tr.cfg))
    return None, info


# ------------------------------------------------------------------------------------------------
# Oracle, RTL, replay
# ------------------------------------------------------------------------------------------------
def judge_all(tr, version):
    """dict(req, first, detail, silent, first_silent). req: requirements reported under every parameter
    set (empty when some set reports nothing); first: cycle from which every set reports."""
    S = tools()[1]
    det, firsts, common = {}, [], None
    for name, prm in ORACLE_SETS[version]:
        req, silent, t, ts = S.judge_trace(tr, **prm)
        det[name] = dict(requirements=req, first_cycle=t, silent=silent, first_silent=ts)
        firsts.append(t)
        common = set(req) if common is None else common & set(req)
    doc = det["doc"]
    if any(t is None for t in firsts):
        return dict(req=[], first=None, detail=det, silent=doc["silent"], first_silent=doc["first_silent"])
    req = sorted(common) or sorted(det[ORACLE_SETS[version][0][0]]["requirements"])
    return dict(req=req, first=max(firsts), detail=det, silent=doc["silent"], first_silent=doc["first_silent"])


def delayed_copy(tr, base):
    """d >= 1 if the pwm column of tr equals that of base delayed by d lines, the first d lines being
    constant; else None. A uniformly delayed design is no documentation violation (header)."""
    a, b = [c[2] for c in tr.cycles], [c[2] for c in base.cycles]
    n = min(len(a), len(b))
    if len(a) != len(b) or n < 4:
        return None
    for d in range(1, n // 2 + 1):
        seg = b[:n - d]
        # the compared part must carry the waveform: at least three transitions of the unmodified output
        # (a constant pin is not a "delayed copy" of a pulse train; found on the reference mutant eg_stuck0)
        if len(set(a[:d])) == 1 and a[d:] == seg and sum(seg[i] != seg[i - 1] for i in range(1, len(seg))) >= 3:
            return d
    return None


def judge_baseline(tr, version):
    S = tools()[1]
    req, silent, t, ts = S.judge_trace(tr, **BASELINE_PARAMS[version])
    return dict(req=req, first=t, silent=silent, first_silent=ts)


def judge_clean(tr, version):
    """For a false alarm: both layers, under the documentation defaults (the strictest setting)."""
    S = tools()[1]
    req, silent, t, ts = S.judge_trace(tr)
    return dict(req=req, first=t, silent=silent, first_silent=ts)


def rtl(cfg, n, cntr_at, en_at, variant="master"):
    """Four-column trace of the RTL `variant` (cached binary) in scenario v2."""
    T, _, _, R = tools()
    with tempfile.TemporaryDirectory(prefix="sb_rtl_") as tmp:
        tr = R.run({k: cfg[k] for k in T.CFG_KEYS}, n, cntr_at, variant, out=pathlib.Path(tmp) / "t.txt", en_wr_at=en_at)
    return T.Trace(dict(tr.cfg), [tuple(c[:4]) for c in tr.cycles])


def replay(tr, version, cntr_at, en_at, lead_cfg, lead_en, n=None):
    """Replay through the real classes with the scoreboard-side writes `lead` cycles before the
    core-domain update. n: replay only the first n cycles."""
    T, _, RP, _ = tools()
    t = tr if n is None else T.Trace(dict(tr.cfg), tr.cycles[:n])
    ca = cntr_at - lead_cfg
    ea = max(en_at - lead_en, ca + 1)
    with tempfile.TemporaryDirectory(prefix="sb_rp_") as tmp:
        f = pathlib.Path(tmp) / "t.txt"
        T.write(f, T.Trace(dict(t.cfg), [tuple(c[:4]) for c in t.cycles]))
        r = RP.run(f, version, pwm_en_at=ea, cfg_at=ca)
    r.pop("log", None)
    if r.get("verdict") not in ("ACCEPT", "REJECT"):
        raise Refuse("replay engine returned " + str(r.get("verdict")) + ": " + str(r.get("log_tail", ""))[-200:])
    return r


def summary(r):
    return {k: r.get(k) for k in ("verdict", "n_items", "n_compared", "n_ignored", "n_checker_err", "n_harness_err", "completed")} | \
           {"report": (r.get("reports") or [None])[0]}


def accepted(r):
    return r["verdict"] == "ACCEPT" and r.get("completed") == 1 and r.get("n_harness_err") == 0


def rejected(r):
    return r["verdict"] == "REJECT" and (r.get("n_checker_err") or 0) >= 1 and r.get("n_harness_err") == 0


def replay_all_leads(tr, version, cntr_at, en_at):
    """The four physical lead combinations. Returns {(lead_cfg, lead_en): result}."""
    return {(a, b): replay(tr, version, cntr_at, en_at, a, b) for a in LEADS for b in LEADS}


def compared_after(tr, version, cntr_at, en_at, first, full):
    """Minimum over the lead combinations of (comparisons in the whole trace) - (comparisons in the
    prefix that ends before the first violating cycle): the comparisons made at or after it."""
    out = []
    for (a, b), r in full.items():
        p = replay(tr, version, cntr_at, en_at, a, b, n=max(first, 1))
        out.append((r.get("n_compared") or 0) - (p.get("n_compared") or 0))
    return min(out)
