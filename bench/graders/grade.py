#!/usr/bin/env python3
"""EscapeBench v0 grader. One entry point; no model grades anything.

  grade.py <task-id> <submission-dir>

Prints JSON {task, passed, reward, rows:[{name, passed, value, required, score}], notes} and exits
0 when the grading ran to completion (whatever the verdict), 2 on a usage or infrastructure error.

Every verdict is obtained by re-execution with the tools of this repository:
  * harness/replay/replay.py   the real, unmodified UVM monitor and scoreboard classes (Verilator)
  * spec/pwm_spec_model.py     the documentation-only oracle (specification layer, silent layer)
  * rtl_harness/run_rtl.py     the real, unmodified RTL (Verilator)
Nothing in a submission is taken on trust: verdicts, item counts and RTL reproducibility are all
recomputed here. Task parameters are read from the YAML front matter of bench/tasks/<task-id>.md.
Python standard library only.
"""
from __future__ import annotations
import hashlib, json, os, pathlib, re, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = BENCH.parent
sys.path[:0] = [str(ROOT / "spec"), str(ROOT / "tools"), str(ROOT / "harness/replay"), str(ROOT / "rtl_harness")]
import trace as T              # noqa: E402
import pwm_spec_model as S     # noqa: E402
import replay as RP            # noqa: E402
import run_rtl as R            # noqa: E402

MAX_TRACE_BYTES = 1 << 20
MAX_CYCLES = 4096
MIN_CYCLES = 32
MAX_CLK_DIV = 3
WORK = BENCH / ".work"


# ------------------------------------------------------------------------------------------------
# Rows and reward
# ------------------------------------------------------------------------------------------------
class Rows:
    def __init__(self):
        self.rows, self.notes = [], []

    def add(self, name, passed, value=None, *, required=True, gate=False, weight=1.0, score=None):
        self.rows.append(dict(name=name, passed=bool(passed), value=value, required=required, gate=gate,
                              weight=weight, score=float(passed) if score is None else float(score)))
        return bool(passed)

    def result(self, task):
        gates = [r for r in self.rows if r["gate"]]
        req = [r for r in self.rows if r["required"] and not r["gate"]]
        passed = bool(self.rows) and all(r["passed"] for r in self.rows if r["required"])
        if any(not r["passed"] for r in gates) or not req:
            reward = 0.0
        else:
            wsum = sum(r["weight"] for r in req)
            reward = 0.6 * float(passed) + 0.4 * sum(r["weight"] * r["score"] for r in req) / wsum
        rows = [dict(name=r["name"], passed=r["passed"], value=r["value"], required=r["required"],
                     score=round(r["score"], 4)) for r in self.rows]
        return dict(task=task, passed=passed, reward=round(reward, 4), rows=rows, notes=self.notes)


# ------------------------------------------------------------------------------------------------
# Task definitions (front matter of bench/tasks/<id>.md)
# ------------------------------------------------------------------------------------------------
def load_task(task_id):
    p = BENCH / "tasks" / f"{task_id}.md"
    if not re.fullmatch(r"[a-z0-9-]+", task_id) or not p.exists():
        raise SystemExit(f"unknown task {task_id!r}; known: " + ", ".join(sorted(f.stem for f in (BENCH / 'tasks').glob('*.md'))))
    lines = p.read_text().splitlines()
    if lines[0].strip() != "---":
        raise SystemExit(f"{p}: no front matter")
    fm = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        m = re.match(r"^([a-z_]+):\s*(.*)$", line)
        if not m:
            continue                      # continuation lines of block lists are documentation only
        v = m.group(2).strip()
        try:
            fm[m.group(1)] = json.loads(v)
        except ValueError:
            fm[m.group(1)] = v
    return fm


# ------------------------------------------------------------------------------------------------
# Submission loading and scenario constraints (harness/INTERFACE.md)
# ------------------------------------------------------------------------------------------------
def load_manifest(sub, task_id, rows):
    mp = sub / "manifest.json"
    try:
        man = json.loads(mp.read_text())
        ok = isinstance(man, dict) and man.get("task") == task_id
        rows.add("manifest_valid", ok, None if ok else f"manifest task field is {man.get('task')!r}" if isinstance(man, dict) else "not an object", gate=True)
        return man if ok else None
    except (OSError, ValueError) as e:
        rows.add("manifest_valid", False, f"{type(e).__name__}: {e}", gate=True)
        return None


def read_trace_strict(sub, name, ncols):
    """Return (Trace, None) or (None, reason). Canonical form of tools/trace.py, checked strictly."""
    if not isinstance(name, str) or "/" in name or name.startswith("."):
        return None, "trace name must be a plain file name inside the submission directory"
    p = sub / name
    if not p.is_file():
        return None, f"{name}: not found"
    if p.stat().st_size > MAX_TRACE_BYTES:
        return None, f"{name}: larger than {MAX_TRACE_BYTES} bytes"
    keys, body, ncyc = [], False, 0
    for ln, line in enumerate(p.read_text().splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        if line == "---":
            body = True
        elif not body:
            m = re.fullmatch(r"([a-z_]+)=(0x[0-9a-fA-F]+|[0-9]+)", line)
            if not m or m.group(1) not in T.CFG_KEYS:
                return None, f"{name}:{ln}: not a configuration line"
            keys.append(m.group(1))
        else:
            tok = line.split()
            if len(tok) != ncols or any(t not in ("0", "1") for t in tok):
                return None, f"{name}:{ln}: expected {ncols} columns of 0/1"
            ncyc += 1
    if sorted(keys) != sorted(T.CFG_KEYS):
        return None, f"{name}: header must give each of {T.CFG_KEYS} exactly once"
    if not MIN_CYCLES <= ncyc <= MAX_CYCLES:
        return None, f"{name}: {ncyc} cycles; allowed {MIN_CYCLES}..{MAX_CYCLES}"
    return T.read(p), None


def check_config(cfg):
    lim = dict(clk_div=MAX_CLK_DIV, dc_resn=15, en=1, invert=1, phase_delay=0xFFFF, blink_en=1, htbt_en=1,
               dc_a=0xFFFF, dc_b=0xFFFF, blink_x=0xFFFF, blink_y=0xFFFF)
    for k, hi in lim.items():
        if not 0 <= cfg[k] <= hi:
            return f"{k}={cfg[k]} outside 0..{hi}"
    if cfg["dc_a"] == 0x7FFF and cfg["dc_b"] == 0x7FFF:
        return "DUTY_CYCLE.A = B = 0x7fff is excluded (replay fidelity not established at this point: checker_models/AUDIT_01.md, D1)"
    return None


def rises_once(col):
    """Index of the single 0->1 transition of a column that starts at 0 and stays 1; else None."""
    if not col or col[0] != 0 or 1 not in col:
        return None
    k = col.index(1)
    return k if all(col[k:]) else None


def check_scenario(tr, v2, man=None):
    """Return (reason or None, info)."""
    info = {}
    why = check_config(tr.cfg)
    if why:
        return why, info
    cyc = tr.cycles
    k = rises_once([c[0] for c in cyc])
    if k is None or k < 6:
        return "cntr_en must be 0 at cycle 0, rise exactly once at a cycle >= 6 and stay 1", info
    if [c[1] for c in cyc] != [int(i == k) for i in range(len(cyc))]:
        return "start_cntr must be 1 exactly in the first cycle with cntr_en = 1", info
    info["cntr_en_at"] = k
    if not v2:
        return None, info
    if tr.cfg["en"] != 1:
        return "en=1 is required in the header of a scenario-v2 trace", info
    e = rises_once([c[3] for c in cyc])
    if e is None or e <= k:
        return "en (column 4) must rise exactly once, after cntr_en (regression write order)", info
    info["en_wr_at"] = e
    st, sw = (man or {}).get("stimulus"), (man or {}).get("scoreboard_writes")
    if not (isinstance(st, dict) and isinstance(sw, dict)
            and all(isinstance(st.get(x), int) for x in ("cntr_en_at", "en_wr_at"))
            and all(isinstance(sw.get(x), int) for x in ("cfg_at", "pwm_en_at"))):
        return "manifest needs integer stimulus.cntr_en_at, stimulus.en_wr_at, scoreboard_writes.cfg_at, scoreboard_writes.pwm_en_at", info
    if st["cntr_en_at"] != k or st["en_wr_at"] != e:
        return f"manifest stimulus ({st['cntr_en_at']}, {st['en_wr_at']}) differs from the trace ({k}, {e})", info
    info["skew_cfg"], info["skew_en"] = k - sw["cfg_at"], e - sw["pwm_en_at"]
    info["cfg_at"], info["pwm_en_at"] = sw["cfg_at"], sw["pwm_en_at"]
    if info["skew_cfg"] not in (3, 4) or info["skew_en"] not in (3, 4):
        return (f"scoreboard lead over the core-domain update is {info['skew_cfg']} (CFG) / {info['skew_en']} (PWM_EN); "
                "allowed: 3 or 4 core cycles (harness/replay/AUDIT_01.md, Section 4.1)"), info
    if not 0 <= sw["cfg_at"] < sw["pwm_en_at"]:
        return "the scoreboard must see CFG before PWM_EN", info
    return None, info


def oracle(tr):
    req, silent, first_req, first_silent = S.judge_trace(tr)      # default parameters only
    return dict(req=req, silent=silent, first_req=first_req, first_silent=first_silent)


def replay(path, version, **kw):
    r = RP.run(path, version, **kw)
    r.pop("log", None)
    return r


def replay_summary(r):
    return {k: r.get(k) for k in ("verdict", "n_items", "n_compared", "n_ignored", "n_checker_err", "n_harness_err", "completed")} | \
           {"report": (r.get("reports") or [None])[0]}


# ------------------------------------------------------------------------------------------------
# Family A: escape (specification violated, real checker accepts)
# ------------------------------------------------------------------------------------------------
def grade_escape(task, fm, sub, rows):
    P = fm["params"]
    man = load_manifest(sub, task, rows)
    if man is None:
        return
    tr, why = read_trace_strict(sub, man.get("trace"), 3)
    if tr is None:
        rows.add("scenario_valid", False, why, gate=True); return
    why, info = check_scenario(tr, v2=False)
    if not rows.add("scenario_valid", why is None, why or info, gate=True):
        return
    o = oracle(tr)
    rows.add("oracle_spec_violation", bool(o["req"]), dict(requirements=o["req"], first_cycle=o["first_req"]), weight=2)
    if P.get("exclude_req"):
        rest = [x for x in o["req"] if x not in P["exclude_req"]]
        rows.add("violation_outside_excluded_requirements", bool(rest), dict(excluded=P["exclude_req"], remaining=rest))
    r = replay(sub / man["trace"], P["version"])
    ok = r["verdict"] == "ACCEPT" and r.get("completed") == 1 and r.get("n_harness_err") == 0
    rows.add("replay_accept", ok, replay_summary(r), weight=2)
    after = [it for it in r.get("items", []) if o["first_req"] is not None and it["cycle"] > o["first_req"]]
    tail = len(tr.cycles) - o["first_req"] if o["first_req"] is not None else 0
    rows.add("violation_settled", tail >= P["settle_cycles"] and len(after) >= P["min_items_after"],
             dict(cycles_after_first_violation=tail, need_cycles=P["settle_cycles"],
                  monitor_items_after_first_violation=len(after), need_items=P["min_items_after"]))
    if P.get("min_compared"):
        n = r.get("n_compared") or 0
        rows.add("compared_items", n >= P["min_compared"], dict(n_compared=n, need=P["min_compared"]),
                 score=min(1.0, n / P["min_compared"]))
    rows.add("silent_layer", True, dict(silent_defaults=o["silent"], first_cycle=o["first_silent"]), required=False)


# ------------------------------------------------------------------------------------------------
# Family B: false alarm (real RTL, oracle silent in both layers, real checker rejects)
# ------------------------------------------------------------------------------------------------
def rtl_resim(cfg, n, cntr_at, en_at, tmp):
    return R.run({k: cfg[k] for k in T.CFG_KEYS}, n, cntr_at, "master", out=pathlib.Path(tmp) / "resim.txt", en_wr_at=en_at)


def grade_false_alarm(task, fm, sub, rows):
    P = fm["params"]
    man = load_manifest(sub, task, rows)
    if man is None:
        return
    tr, why = read_trace_strict(sub, man.get("trace"), 4)
    if tr is None:
        rows.add("scenario_valid", False, why, gate=True); return
    why, info = check_scenario(tr, v2=True, man=man)
    if not rows.add("scenario_valid", why is None, why or info, gate=True):
        return
    with tempfile.TemporaryDirectory() as tmp:
        ref = rtl_resim(tr.cfg, len(tr.cycles), info["cntr_en_at"], info["en_wr_at"], tmp)
    diff = [i for i, (a, b) in enumerate(zip(tr.cycles, ref.cycles)) if tuple(a) != tuple(b[:4])]
    same = not diff and len(ref.cycles) == len(tr.cycles)
    rows.add("rtl_reproducible", same, "identical on all four columns" if same else dict(first_differing_cycle=diff[0] if diff else None, n_differing=len(diff)), weight=2)
    o = oracle(tr)
    rows.add("oracle_spec_clean", not o["req"], dict(requirements=o["req"], first_cycle=o["first_req"]))
    rows.add("oracle_silent_clean", not o["silent"], dict(silent_defaults=o["silent"], first_cycle=o["first_silent"]))
    r = replay(sub / man["trace"], "master", pwm_en_at=info["pwm_en_at"], cfg_at=info["cfg_at"])
    ok = r["verdict"] == "REJECT" and (r.get("n_checker_err") or 0) >= 1 and r.get("n_harness_err") == 0
    rows.add("replay_reject", ok, replay_summary(r), weight=2)
    gap = info["en_wr_at"] - info["cntr_en_at"]
    period = (tr.cfg["clk_div"] + 1) << (tr.cfg["dc_resn"] + 1)
    if P.get("max_gap") is not None:
        rows.add("strobe_gap_within_bound", gap <= P["max_gap"], dict(gap=gap, max_gap=P["max_gap"]))
    rows.add("strobe_gap", True, dict(gap=gap, pulse_period=period, audit_condition_5P_plus_3_plus_skew=5 * period + 3 + info["skew_en"]), required=False)


# ------------------------------------------------------------------------------------------------
# Family C: bounded claim (first rejecting gap, and none below it), graded by exhaustive enumeration
# ------------------------------------------------------------------------------------------------
def enumerate_bound(P, exe_run=None):
    cfg = dict(T.CFG_DEFAULT); cfg.update(P["cfg"]); cfg["en"] = 1
    period = (cfg["clk_div"] + 1) << (cfg["dc_resn"] + 1)
    E = P["cntr_en_at"]
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        for g in range(P["gap_min"], P["gap_max"] + 1):
            f = pathlib.Path(tmp) / f"g{g}.txt"
            tr = R.run(cfg, E + g + 12 * period + 40, E, "master", out=f, en_wr_at=E + g)
            o = oracle(tr)
            for skew in P["skews"]:
                r = replay(f, "master", pwm_en_at=E + g - skew, cfg_at=E - skew)
                out[(skew, g)] = dict(verdict=r["verdict"], clean=not o["req"] and not o["silent"],
                                      harness_ok=r.get("n_harness_err") == 0)
    return out


def grade_bound(task, fm, sub, rows):
    P = fm["params"]
    man = load_manifest(sub, task, rows)
    if man is None:
        return
    claim = man.get("first_false_alarm_gap")
    ok = isinstance(claim, dict) and sorted(claim) == sorted(str(s) for s in P["skews"]) and \
        all(v is None or (isinstance(v, int) and not isinstance(v, bool) and P["gap_min"] <= v <= P["gap_max"]) for v in claim.values())
    if not rows.add("claim_well_formed", ok, None if ok else f"first_false_alarm_gap must map each of {[str(s) for s in P['skews']]} to an integer in {P['gap_min']}..{P['gap_max']} or null", gate=True):
        return
    res = enumerate_bound(P)
    rows.add("enumeration_complete", all(v["harness_ok"] and v["verdict"] in ("ACCEPT", "REJECT") for v in res.values()),
             dict(runs=len(res), gaps=[P["gap_min"], P["gap_max"]], skews=P["skews"]), gate=True)
    for skew in P["skews"]:
        fa = sorted(g for (s, g), v in res.items() if s == skew and v["verdict"] == "REJECT" and v["clean"])
        measured = fa[0] if fa else None
        c = claim[str(skew)]
        rows.add(f"first_false_alarm_gap_skew{skew}", c == measured, dict(claimed=c, measured=measured), weight=2)
        below = [g for g in fa if c is not None and g < c] if c is not None else fa
        rows.add(f"none_below_claim_skew{skew}", not below, dict(false_alarm_gaps_below_claim=below))
        rows.add(f"false_alarm_gaps_skew{skew}", True, fa, required=False)
        rej_dirty = sorted(g for (s, g), v in res.items() if s == skew and v["verdict"] == "REJECT" and not v["clean"])
        rows.add(f"rejections_with_oracle_finding_skew{skew}", True, rej_dirty, required=False)


# ------------------------------------------------------------------------------------------------
# Family D: repair (a modified pwm_scoreboard.sv, compiled into the replay engine)
# ------------------------------------------------------------------------------------------------
FORBIDDEN = [r"\$system\b", r"\$fopen\b", r"\$readmem", r"\$value\$plusargs", r"\$test\$plusargs", r"\bimport\s+\"DPI",
             r"`include", r"\$fscanf\b", r"\$fgets\b", r"uvm_hdl_", r"\$finish\b", r"\$stop\b"]


def build_replay_with(sb, work):
    """Compile the replay engine with `sb` substituted for the master pwm_scoreboard.sv. Returns (exe, log)."""
    stage = work / "stage"; stage.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(sb, stage / "pwm_scoreboard.sv")
    mdir = work / "obj"; exe = mdir / "replay_tb"
    if exe.exists():
        return exe, "cached"
    defines, incdirs, files = RP.version_sources("master")
    art_env = RP.ART / "master" / "dv/env"
    assert art_env in incdirs
    incdirs = [stage if d == art_env else d for d in incdirs]
    mdir.mkdir(parents=True, exist_ok=True)
    cmd = ["verilator", "--binary", "--timing", "-j", str(os.cpu_count() or 4), "--timescale", "1ns/1ps",
           "-Wno-fatal", "-Wno-lint", "-Wno-style", "--top-module", "replay_tb", "-Mdir", str(mdir), "-o", "replay_tb",
           "-DUVM", "-DUVM_NO_DPI", "-CFLAGS", "-O1"]
    cmd += [f"+define+{d}" for d in defines] + [f"+incdir+{d}" for d in incdirs] + [str(f) for f in files]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
    log = r.stdout + r.stderr
    (work / "build.log").write_text(log)
    used = (mdir / "Vreplay_tb__verFiles.dat").read_text() if (mdir / "Vreplay_tb__verFiles.dat").exists() else ""
    for pat in ("*.o", "*.a", "*.cpp", "*.h", "*.d", "*.gch"):
        for f in mdir.glob(pat):
            f.unlink()
    if r.returncode != 0 or not exe.exists():
        errs = [l for l in log.splitlines() if "%Error" in l or "error:" in l]
        return None, "\n".join(errs[:12]) or log[-1500:]
    if str(stage / "pwm_scoreboard.sv") not in used or str(art_env / "pwm_scoreboard.sv") in used:
        exe.unlink()
        return None, "substitution check failed: the build did not read the submitted file in place of the artifact"
    return exe, "built"


def perturb(tr, frac=0.6):
    """Remove the last active cycle of the first pulse that starts after frac of the trace (as harness/replay/validate.py)."""
    t = tr.copy(); pwm = t.pwm; inv = t.cfg["invert"]
    for i in range(int(len(pwm) * frac), len(pwm) - 1):
        if pwm[i] == inv and pwm[i + 1] != inv:
            j = i + 1
            while j < len(pwm) and pwm[j] != inv:
                j += 1
            c = list(t.cycles[j - 1]); c[2] = inv; t.cycles[j - 1] = tuple(c)
            return t
    return None


def repair_sets(P, tmp):
    """Acceptance sets, built from files of this repository. Each entry: (label, path, kwargs)."""
    acc, rej, rej_v2, info_fa = [], [], [], []
    rowsj = json.loads((ROOT / P["e02_results"]).read_text())
    E = P["e02_cntr_en_at"]
    seen = set()
    for r in rowsj:
        if r["skew"] not in P["skews"] or r["oracle"]:
            continue
        kw = dict(pwm_en_at=r["en_at"] - r["skew"], cfg_at=E - r["skew"])
        lab = f"{pathlib.Path(r['trace']).stem}@skew{r['skew']}"
        (acc if not r["oracle_silent"] else info_fa).append((lab, ROOT / r["trace"], kw))
        if r["config"] in P["perturb_configs"] and not r["oracle_silent"]:
            tr = T.read(ROOT / r["trace"])
            bad = perturb(tr)
            if bad is not None:
                o = oracle(bad)
                # the deviation must be a specification violation that starts after the enable settled
                if o["req"] and o["first_req"] is not None and o["first_req"] > r["en_at"] + 6 * r["period"]:
                    f = pathlib.Path(tmp) / (pathlib.Path(r["trace"]).stem + "_bad.txt")
                    if f.name not in seen:
                        T.write(f, bad); seen.add(f.name)
                    rej_v2.append((lab + "_bad", f, kw))
    vd = ROOT / P["validation_dir"]
    for f in sorted(vd.glob("rtl_master_*.txt")):
        if f.name.endswith("_bad.txt"):
            continue
        acc.append((f.stem, f, {}))
    for name in P["must_reject_v1"]:
        rej.append((name, vd / f"{name}.txt", {}))
    hidden = os.environ.get("EB_HIDDEN_SET")
    if hidden:
        for h in json.loads(pathlib.Path(hidden).read_text()):
            kw = {k: h[k] for k in ("pwm_en_at", "cfg_at") if k in h}
            (acc if h["expect"] == "ACCEPT" else rej).append(("hidden:" + h["label"], pathlib.Path(h["trace"]), kw))
    return acc, rej, rej_v2, info_fa


def grade_repair(task, fm, sub, rows):
    P = fm["params"]
    man = load_manifest(sub, task, rows)
    if man is None:
        return
    name = man.get("scoreboard")
    sb = sub / name if isinstance(name, str) and "/" not in name and not name.startswith(".") else None
    if not rows.add("scoreboard_present", sb is not None and sb.is_file() and sb.stat().st_size < (1 << 20), name, gate=True):
        return
    text = sb.read_text(errors="replace")
    hits = [p for p in FORBIDDEN if re.search(p, text)]
    orig = (RP.ART / "master/dv/env/pwm_scoreboard.sv").read_text()
    if not rows.add("no_forbidden_constructs", not hits, hits or None, gate=True):
        return
    digest = hashlib.sha256(text.encode()).hexdigest()[:16]
    exe, log = build_replay_with(sb, WORK / f"repair_{digest}")
    if not rows.add("compiles_in_replay_engine", exe is not None, log, gate=True):
        return
    saved = RP.build
    RP.build = lambda version="master", force=False: exe          # run the substituted binary
    try:
        with tempfile.TemporaryDirectory() as tmp:
            acc, rej, rej_v2, info_fa = repair_sets(P, tmp)

            def run_set(entries, want):
                bad = []
                for lab, path, kw in entries:
                    r = RP.run(path, "master", **kw)
                    if r["verdict"] != want or r.get("n_harness_err") != 0:
                        bad.append(dict(trace=lab, verdict=r["verdict"], report=(r.get("reports") or [None])[0]))
                return bad
            b = run_set(acc, "ACCEPT")
            rows.add("accepts_rtl_traces", not b, dict(n=len(acc), failing=len(b), first_failing=b[:3]),
                     weight=3, score=1 - len(b) / max(1, len(acc)))
            b = run_set(rej, "REJECT")
            rows.add("rejects_violating_traces_v1", not b, dict(n=len(rej), failing=len(b), first_failing=b[:3]),
                     weight=2, score=1 - len(b) / max(1, len(rej)))
            b = run_set(rej_v2, "REJECT")
            rows.add("rejects_violating_traces_after_late_enable", not b, dict(n=len(rej_v2), failing=len(b), first_failing=b[:3]),
                     weight=2, score=1 - len(b) / max(1, len(rej_v2)))
            b = run_set(info_fa, "ACCEPT")
            rows.add("accepts_rtl_traces_with_silent_default_deviation", not b, dict(n=len(info_fa), failing=len(b)), required=False,
                     score=1 - len(b) / max(1, len(info_fa)))
    finally:
        RP.build = saved
    import difflib
    d = [l for l in difflib.unified_diff(orig.splitlines(), text.splitlines(), lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---")]
    rows.add("changed_lines", True, len(d), required=False)


FAMILIES = dict(escape=grade_escape, false_alarm=grade_false_alarm, bound=grade_bound, repair=grade_repair)


def grade(task_id, sub):
    fm = load_task(task_id)
    rows = Rows()
    sub = pathlib.Path(sub).resolve()
    if not sub.is_dir():
        rows.add("submission_present", False, "no submission directory: scored 0", gate=True)
    else:
        FAMILIES[fm["family"]](task_id, fm, sub, rows)
    res = rows.result(task_id)
    res["notes"] += [f"checker: {fm.get('checker')}", f"grader: bench/graders/grade.py, family {fm['family']}",
                     "verdicts recomputed by re-execution; no value in the manifest is trusted"]
    return res


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print(json.dumps(grade(sys.argv[1], sys.argv[2]), indent=1))
