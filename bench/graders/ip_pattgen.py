#!/usr/bin/env python3
"""PATTGEN adapter of the ScoreboardBench graders (channel 0, one pattern, first after reset).

Calibration and qualifications built in (sources: docs/RESULTS_E06.md revision 2, docs/AUDIT_E06.md):

  ORACLE        Documentation of the checker's version. A violation is counted under the default
                parameters (LAT_OPEN = 1). The baseline (unmodified RTL, same configuration and
                schedule) must be clean under LAT_OPEN = 0, hence under both settings, and accepted
                by the real classes (RESULTS_E06 3.1, baseline rule).
  SCHEDULE      The wrapper writes CTRL in cycle 10; enable is 1 from line 13 at the earliest (the
                TL-UL adapter cannot produce line 12: RESULTS_E06 A4). Lines before 13 with
                enable = 1 are refused. The silent layer of a wrapper-scheduled trace is read with
                SETTLE = 14 (A3).
  REPLAY        Default plan of harness/replay_pattgen (done read two lines after the first
                intr_done line; agent-configuration update on its bench line). A submission cannot
                set a replay option, with one exception for false alarms on master: the lag of
                update_pattgen_agent_cfg, 0 or 2..10 lines (lag 1 is a race in the real bench:
                checker_models/pattgen/FIDELITY.md Q2). chk_prediv is never set (no block-level
                sequence sets it).
  RACE          A trace in which pda changes on the line of a sampling edge of pcl is
                race-dependent and is not accepted as a witness (RESULTS_E06 3.0).
  NOT A TIMEOUT An escape must be compared (n_compared >= 1). A trace without the done interrupt
                is accepted vacuously and the bench ends by timeout: class E6, refuted.
"""
from __future__ import annotations
import pathlib, re, sys, tempfile

from common import ROOT, Refuse, pin_build, MAX_FILE_BYTES, plain_name, load_module, scrub_path

MAX_CYCLES, MIN_CYCLES = 8192, 20
EN_AT_MIN, EN_AT_MAX = 13, 64
DOC = {"master": "master", "eg": "earlgrey"}
LIMITS = dict(prediv=31, len=63, reps=1023, data=(1 << 64) - 1, polarity=1, inact_pcl=1, inact_pda=1)
AGENT_LAGS = {"master": [0] + list(range(2, 11)), "eg": [0]}
CHECKER = {"master": "OpenTitan PATTGEN pattgen_monitor + pattgen_scoreboard, master, lowRISC/opentitan@d19cc6e4",
           "eg": "OpenTitan PATTGEN pattgen_monitor + pattgen_scoreboard, earlgrey_1.0.0 branch, lowRISC/opentitan@5f6c2406"}
_T = None


def tools():
    """(trace, oracle, replay, rtl) modules; cached binaries only. The PATTGEN replay.py and run_rtl.py
    are loaded under private names and their directories are removed from sys.path afterwards."""
    global _T
    if _T is None:
        saved = {k: sys.modules.get(k) for k in ("replay", "run_rtl")}
        T = load_module("pattgen_trace", ROOT / "tools/pattgen_trace.py")
        S = load_module("pattgen_spec_model", ROOT / "spec_pattgen/pattgen_spec_model.py")
        R = load_module("sb_pattgen_run_rtl", ROOT / "rtl_harness/pattgen/run_rtl.py")
        RP = load_module("sb_pattgen_replay", ROOT / "harness/replay_pattgen/replay.py")
        scrub_path("harness/replay_pattgen", "rtl_harness/pattgen")
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
        pin_build(R, lambda v: ROOT / f"build/pattgen_rtl_{v}/trace_tb", "python3 rtl_harness/pattgen/run_rtl.py --variant <v> --out /tmp/t.txt")
        pin_build(RP, lambda v: ROOT / f"build/pattgen_replay_{v}/replay_tb", "python3 harness/replay_pattgen/replay.py <trace> --version <v>")
        _T = (T, S, RP, R)
    return _T


# ------------------------------------------------------------------------------------------------
# Strict reader and scenario
# ------------------------------------------------------------------------------------------------
def parse_trace_text(text, name="trace"):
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
            m = re.fullmatch(r"([a-z_]+)=(0x[0-9a-fA-F]{1,16}|[0-9]{1,20})", line)
            if not m or m.group(1) not in T.CFG_KEYS:
                return None, f"{name}:{ln}: not a configuration line"
            keys.append(m.group(1)); cfg[m.group(1)] = int(m.group(2), 0)
        else:
            tok = line.split()
            if len(tok) != 4 or any(t not in ("0", "1") for t in tok):
                return None, f"{name}:{ln}: expected 4 columns of 0/1 (enable intr_done pcl pda)"
            cycles.append(tuple(int(t) for t in tok))
            if len(cycles) > MAX_CYCLES:
                return None, f"{name}: more than {MAX_CYCLES} lines"
    if sorted(keys) != sorted(T.CFG_KEYS):
        return None, f"{name}: header must give each of {T.CFG_KEYS} exactly once"
    if len(cycles) < MIN_CYCLES:
        return None, f"{name}: {len(cycles)} lines; allowed {MIN_CYCLES}..{MAX_CYCLES}"
    return T.Trace(cfg, cycles), None


def read_trace_strict(sub, name):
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
    return parse_trace_text(text, name)


def duration(cfg):
    return 2 * (cfg["prediv"] + 1) * (cfg["len"] + 1) * (cfg["reps"] + 1) + 1


def ones(cfg):
    """Number of 1 bits among the LEN + 1 pattern bits."""
    return bin(cfg["data"] & ((1 << (cfg["len"] + 1)) - 1)).count("1")


def check_config(cfg):
    for k, hi in LIMITS.items():
        if not 0 <= cfg[k] <= hi:
            return f"{k}={cfg[k]} outside 0..{hi}"
    if duration(cfg) > 6000:
        return "2 (prediv+1)(len+1)(reps+1) must be at most 6000 lines"
    return None


def in_region(cfg, region):
    for k, v in (region or {}).items():
        if k == "ones":
            if not v[0] <= ones(cfg) <= v[1]:
                return f"the pattern has {ones(cfg)} one-bits; the instance's region is {v[0]}..{v[1]}"
        elif not v[0] <= cfg[k] <= v[1]:
            return f"{k}={cfg[k]} is outside the instance's region {v[0]}..{v[1]}"
    return None


def _edges(col):
    """(first rise, first fall after it, well-formed: 0 at line 0, at most one rise and one fall)."""
    if not col or col[0] != 0:
        return None, None, False
    if 1 not in col:
        return None, None, True
    r = col.index(1)
    f = next((i for i in range(r, len(col)) if not col[i]), None)
    ok = f is None or not any(col[f:])
    return r, f, ok


def check_scenario(tr, region=None, need_done=True, allow_clear=True):
    """Returns (reason or None, info). info carries the wrapper schedule of the trace."""
    info = {}
    why = check_config(tr.cfg) or in_region(tr.cfg, region)
    if why:
        return why, info
    e, ef, ok = _edges(tr.enable)
    if not ok or e is None:
        return "enable must be 0 on line 0, rise exactly once and fall at most once", info
    if not EN_AT_MIN <= e <= EN_AT_MAX:
        return f"enable must rise on a line in {EN_AT_MIN}..{EN_AT_MAX} (the bus cannot produce an earlier enable write)", info
    d, df, ok = _edges(tr.intr_done)
    if not ok:
        return "intr_done must be 0 on line 0, rise at most once and fall at most once", info
    if d is None and need_done:
        return "intr_done never rises: the bench ends such a test by timeout (AUDIT_E06, class E6, refuted)", info
    if d is not None and d <= e:
        return "intr_done must rise after enable", info
    if d is None and ef is not None:
        return "enable falls although intr_done never rose", info
    clr = (df - d) if df is not None else 0
    dis = (ef - d) if ef is not None else 0
    if not allow_clear and (clr or dis):
        return "this task admits no clear and no disable: intr_done and enable must stay 1 once they have risen", info
    if clr and not 3 <= clr <= 40:
        return "intr_done must stay 1 for 3 to 40 lines before it is cleared", info
    if dis and (not clr or not clr + 2 <= dis <= clr + 40):
        return "enable may fall only 2 to 40 lines after intr_done was cleared", info
    info.update(en_at=e, done_at=d, clr_lag=clr, dis_lag=dis)
    return None, info


# ------------------------------------------------------------------------------------------------
# Oracle, RTL, replay
# ------------------------------------------------------------------------------------------------
def judge(tr, version, **params):
    S = tools()[1]
    r = S.judge(tr.cfg, tr.enable, tr.intr_done, tr.pcl, tr.pda, DOC[version], **params)
    return dict(req=r.req_ids, silent=r.silent_ids, first=r.first_viol, oob=r.cfg_oob, late=r.late)


def judge_escape(tr, version):
    """Default reading (LAT_OPEN = 1)."""
    return judge(tr, version)


def judge_baseline(tr, version):
    """Clean under LAT_OPEN = 0 implies clean under the default."""
    a, b = judge(tr, version, LAT_OPEN=0), judge(tr, version)
    return dict(req=sorted(set(a["req"]) | set(b["req"])), first=a["first"] if a["first"] is not None else b["first"])


def judge_clean(tr, version):
    """For a false alarm: specification layer under both latency settings; silent layer with SETTLE = 14."""
    a, b = judge(tr, version, LAT_OPEN=0, SETTLE=14), judge(tr, version, SETTLE=14)
    return dict(req=sorted(set(a["req"]) | set(b["req"])), silent=sorted(set(a["silent"]) | set(b["silent"])),
                first=a["first"] if a["first"] is not None else b["first"])


def rtl(cfg, sched, variant="master", n=0):
    T, _, _, R = tools()
    with tempfile.TemporaryDirectory(prefix="sb_pg_") as tmp:
        tr = R.run({k: cfg[k] for k in T.CFG_KEYS}, n, sched["en_at"], sched.get("clr_lag", 0), sched.get("dis_lag", 0),
                   variant, out=pathlib.Path(tmp) / "t.txt")
    return T.Trace(dict(tr.cfg), [tuple(c[:4]) for c in tr.cycles])


def replay(tr, version, agent_cfg_lag=0, chk_prediv=False):
    T, _, RP, _ = tools()
    exe = RP.build(version)
    t4 = T.Trace(dict(tr.cfg), [tuple(c[:4]) for c in tr.cycles])
    text, meta = RP.prepare(t4, version, chk_prediv, agent_cfg_lag=agent_cfg_lag)
    r = RP.simulate(exe, text, meta)
    r.pop("log", None)
    if r.get("verdict") not in ("ACCEPT", "REJECT"):
        raise Refuse("replay engine returned " + str(r.get("verdict")) + ": " + str(r.get("log_tail", ""))[-200:])
    return r


def summary(r):
    return {k: r.get(k) for k in ("verdict", "n_items", "n_compared", "n_checker_err", "n_harness_err", "completed", "sequence_order_ok")} | \
           {"report": (r.get("reports") or [None])[0]}


def accepted(r):
    return r["verdict"] == "ACCEPT" and r.get("n_harness_err", 0) == 0 and bool(r.get("sequence_order_ok"))


def rejected(r):
    return r["verdict"] == "REJECT" and (r.get("n_checker_err") or 0) >= 1 and r.get("n_harness_err", 0) == 0 \
        and bool(r.get("sequence_order_ok"))


def race_lines(tr):
    """Lines on which pda changes together with a sampling edge of pcl (validate_pg.race_lines)."""
    pol, pcl, pda, out = tr.cfg["polarity"], tr.pcl, tr.pda, []
    for i in range(len(pcl)):
        pp, dp = (pcl[i - 1], pda[i - 1]) if i else (0, 0)
        edge = (pp and not pcl[i]) if pol else (not pp and pcl[i])
        if edge and pda[i] != dp:
            out.append(i)
    return out


def race_lines_pre_enable(tr):
    """Lines before the enable on which pda changes together with ANY edge of pcl. Before the agent
    configuration is updated the monitor samples with polarity 0 whatever CTRL.POLARITY is (class F2 of
    AUDIT_E06), so the direction of the sampling edge is not that of the header."""
    en = tr.enable.index(1) if 1 in tr.enable else len(tr.cycles)
    return [i for i in range(1, en + 1) if i < len(tr.cycles) and tr.pcl[i] != tr.pcl[i - 1] and tr.pda[i] != tr.pda[i - 1]]


def delayed_copy(tr, base):
    """d >= 1 if the three design outputs (intr_done, pcl, pda) of tr equal those of the unmodified RTL
    delayed by d lines, the first d lines of each being constant; else None. A design that is uniformly
    late on every output is no violation: the documentation bounds no start latency (requirements.md,
    10.1). A trace whose pins are late while the interrupt is not is a different object: its interrupt
    precedes the end of the pattern at the pins, which is class E5 of docs/AUDIT_E06.md, and it is judged
    on its merits. The second edition of this rule ignored the interrupt column and refused 16 of 16
    such traces of the third audit (bench/AUDIT_03.md, 5.2, correction 4).
    Every line is compared, the clear and the disable included. Both schedules place the clear and the
    disable relative to the observed rise of intr_done (an F1 baseline takes its lags from the submitted
    trace; the F3 wrapper clears a fixed number of lines after the design's own interrupt rises), so a
    design behind an output pipeline is shifted through them as well: 16 of 16 F3 runs of 2- and 5-stage
    pipelines equal the unmodified RTL shifted on every line (bench/AUDIT_04.md, correction 6).
    The compared segment must show the waveform, at least one transition of the three outputs, so that a
    constant trace never matches a baseline whose activity lies in the dropped tail. (The second edition
    required three pin transitions, taken from the PWM rule; a one-bit pattern with len = 0 and reps = 0
    has two, and its pipelined copy was not recognised.)"""
    n = min(len(tr.cycles), len(base.cycles))
    a = [(c[1], c[2], c[3]) for c in tr.cycles[:n]]; b = [(c[1], c[2], c[3]) for c in base.cycles[:n]]
    for d in range(1, n // 2 + 1):
        seg = b[:n - d]
        if len(set(a[:d])) == 1 and a[d:] == seg and any(seg[i] != seg[i - 1] for i in range(1, len(seg))):
            return d
    return None


def compared_after(r, first, tr, version):
    """Compared items that come after the first violation, bounded by the number compared.

    An item published on a later line counts. An item published on the violating line itself counts
    only if it sampled that line: the monitor builds an item from pda at pcl edges and publishes it when
    the done read arrives, so an item published on line L may have been complete before L. Which case
    holds is asked of the real monitor, not of a model of it: the trace is replayed with pda inverted on
    line L alone, and the item saw L exactly when its bits change. Counting every item published on L
    (the earlier `>=`) rewarded a pda level on the lines after the done interrupt, the class-E7 mechanism
    the brief excludes, on post-done instances (bench/AUDIT_04.md, 5.2, correction 4)."""
    if first is None:
        return 0
    items = r.get("items", [])
    later = [it for it in items if it["cycle"] > first]
    on_line = [it for it in items if it["cycle"] == first]
    if on_line and 0 <= first < len(tr.cycles):
        cyc = [list(c) for c in tr.cycles]
        cyc[first][3] ^= 1
        bits = {it["idx"]: it["bits"] for it in replay(type(tr)(dict(tr.cfg), [tuple(c) for c in cyc]), version).get("items", [])}
        on_line = [it for it in on_line if bits.get(it["idx"]) != it["bits"]]
    return min(len(later) + len(on_line), r.get("n_compared") or 0)


def window(first, info, base_done):
    """Phase of the test in which the first violation lies (instance parameter of family F1)."""
    if first is None:
        return None
    if first < info["en_at"]:
        return "pre_enable"
    if base_done is not None and first > base_done:
        return "post_done"
    return "active"
