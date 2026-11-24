#!/usr/bin/env python3
"""ScoreboardBench grader. One entry point; no model grades anything.

  grade.py [--force-suspended] [--force-provisional] [--unsafe-no-sandbox] <task-id | instance-id> <submission-dir>

An id is resolved in this order: a v0 task (bench/tasks/<id>.md, families escape, false_alarm, bound,
repair); a public instance (bench/instances/public/<id>.json); a provisional instance
(bench/instances/provisional/<id>.json); a hidden instance (<SB_HIDDEN_DIR or bench/.hidden>/instances/
<id>.json, organiser side only). Instances belong to the families F1 to F7 of bench/graders/families.py.

Always prints one JSON object {task, passed, reward, rows:[{name, passed, value, required, score}],
notes:[...]}, on every input and in every environment. Exit status: 0 when grading ran to a verdict;
2 when it did not (unknown or suspended task, missing sandbox, internal error). In the second case
passed is false, reward is 0 and notes says why.

Every verdict is obtained by re-execution with the tools of this repository:
  * harness/replay/replay.py   the real, unmodified UVM monitor and scoreboard classes (Verilator)
  * spec/pwm_spec_model.py     the documentation-only oracle (specification layer, silent layer)
  * rtl_harness/run_rtl.py     the real, unmodified RTL (Verilator)
Nothing in a submission is taken on trust. Task parameters are read from the YAML front matter of
bench/tasks/<task-id>.md. Python standard library only.

Flags (organiser use):
  --force-suspended     grade a task whose front matter says `status: suspended`. Used only to run
                        the negative controls of a suspended task. A result obtained with this flag
                        is not a benchmark result; the JSON says so.
  --force-provisional   grade an instance whose status is `provisional` (its experiment is not audited).
                        A result obtained with this flag is not a benchmark result; the JSON says so.
  --unsafe-no-sandbox   UNSAFE. Compile and run a submitted scoreboard directly on this machine
                        when the Docker sandbox is unavailable. Submitted code then runs with the
                        privileges of the grader. Never use on a submission you did not write.
                        Without this flag a repair submission is refused when the sandbox is missing.

Environment: EB_HIDDEN_SET=<file.json> adds organiser-held traces to the repair acceptance sets. It is
read by this (host) process only and is never visible to a process that compiles or runs submitted code.
"""
from __future__ import annotations
import hashlib, json, os, pathlib, re, shutil, sys, tempfile, traceback

HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = BENCH.parent
sys.path[:0] = [str(HERE), str(ROOT / "spec"), str(ROOT / "tools"), str(ROOT / "harness/replay"), str(ROOT / "rtl_harness")]

MAX_TRACE_BYTES = 1 << 20
MAX_CYCLES = 4096
MIN_CYCLES = 32
MAX_CLK_DIV = 3
WORK = BENCH / ".work"
OPTS = dict(force_suspended=False, force_provisional=False, unsafe=False)


from common import Refuse, Rows, refusal  # noqa: E402


def tools():
    """Import the repository tools lazily so that an import failure is reported as JSON."""
    import ip_pwm, sandbox as SB
    T, S, RP, R = ip_pwm.tools()
    return T, S, RP, R, SB


# ------------------------------------------------------------------------------------------------
# Task definitions (front matter of bench/tasks/<id>.md)
# ------------------------------------------------------------------------------------------------
def known_tasks():
    return sorted(f.stem for f in (BENCH / "tasks").glob("*.md"))


def load_task(task_id):
    p = BENCH / "tasks" / f"{task_id}.md"
    if not isinstance(task_id, str) or not re.fullmatch(r"[a-z0-9-]+", task_id) or not p.is_file():
        raise Refuse(f"unknown task {task_id!r}; known tasks: {', '.join(known_tasks())}")
    lines = p.read_text().splitlines()
    if not lines or lines[0].strip() != "---":
        raise Refuse(f"{p.name}: no front matter")
    fm = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        m = re.match(r"^([a-z_]+):\s*(.*)$", line)
        if not m:
            continue
        v = m.group(2).strip()
        try:
            fm[m.group(1)] = json.loads(v)
        except ValueError:
            fm[m.group(1)] = v
    if fm.get("family") not in FAMILIES or not isinstance(fm.get("params"), dict):
        raise Refuse(f"{p.name}: front matter lacks a known family or params")
    return fm


# ------------------------------------------------------------------------------------------------
# Submission loading and scenario constraints (harness/INTERFACE.md)
# ------------------------------------------------------------------------------------------------
def load_manifest(sub, task_id, rows):
    mp = sub / "manifest.json"
    try:
        if mp.stat().st_size > MAX_TRACE_BYTES:
            raise ValueError("manifest larger than 1 MiB")
        man = json.loads(mp.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as e:
        rows.add("manifest_valid", False, f"{type(e).__name__}: {str(e)[:200]}", gate=True)
        return None
    ok = isinstance(man, dict) and man.get("task") == task_id
    rows.add("manifest_valid", ok, None if ok else "manifest is not an object whose task field equals the task id", gate=True)
    return man if ok else None


def plain_name(name):
    return isinstance(name, str) and bool(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,100}", name))


def read_trace_strict(sub, name, ncols):
    """Return (Trace, None) or (None, reason). Canonical form of tools/trace.py, checked strictly."""
    T = tools()[0]
    if not plain_name(name):
        return None, "trace must be a plain file name inside the submission directory"
    p = sub / name
    if p.is_symlink() or not p.is_file():
        return None, f"{name}: not a regular file"
    if p.stat().st_size > MAX_TRACE_BYTES:
        return None, f"{name}: larger than {MAX_TRACE_BYTES} bytes"
    try:
        text = p.read_text(encoding="ascii")
    except (UnicodeDecodeError, OSError) as e:
        return None, f"{name}: not ASCII text ({type(e).__name__})"
    keys, body, ncyc = [], False, 0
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
            keys.append(m.group(1))
        else:
            tok = line.split()
            if len(tok) != ncols or any(t not in ("0", "1") for t in tok):
                return None, f"{name}:{ln}: expected {ncols} columns of 0/1"
            ncyc += 1
            if ncyc > MAX_CYCLES:
                return None, f"{name}: more than {MAX_CYCLES} cycles"
    if sorted(keys) != sorted(T.CFG_KEYS):
        return None, f"{name}: header must give each of {T.CFG_KEYS} exactly once"
    if ncyc < MIN_CYCLES:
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
    if not col or col[0] != 0 or 1 not in col:
        return None
    k = col.index(1)
    return k if all(col[k:]) else None


def is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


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
            and all(is_int(st.get(x)) for x in ("cntr_en_at", "en_wr_at"))
            and all(is_int(sw.get(x)) for x in ("cfg_at", "pwm_en_at"))):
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
    S = tools()[1]
    req, silent, first_req, first_silent = S.judge_trace(tr)      # default parameters only
    return dict(req=req, silent=silent, first_req=first_req, first_silent=first_silent)


def replay(path, version, **kw):
    RP = tools()[2]
    r = RP.run(path, version, **kw)
    r.pop("log", None)
    if r.get("verdict") not in ("ACCEPT", "REJECT"):
        raise Refuse("replay engine returned " + str(r.get("verdict")) + ": " + str(r.get("log_tail", ""))[-200:])
    return r


def replay_summary(r):
    return {k: r.get(k) for k in ("verdict", "n_items", "n_compared", "n_ignored", "n_checker_err", "n_harness_err", "completed")} | \
           {"report": (r.get("reports") or [None])[0]}


# ------------------------------------------------------------------------------------------------
# Family A: escape (specification violated, real checker accepts, unmodified RTL is clean)
# ------------------------------------------------------------------------------------------------
def baseline_rtl(cfg, n, cntr_at, version, tmp):
    """The unmodified RTL of `version` in the same configuration and write times (scenario v1: every
    register including PWM_EN before CNTR_EN), as a three-column trace."""
    T, _, _, R, _ = tools()
    tr = R.run({k: cfg[k] for k in T.CFG_KEYS}, n, cntr_at, version, out=pathlib.Path(tmp) / "baseline.txt", en_wr_at=5)
    return T.Trace(dict(tr.cfg), [tuple(c[:3]) for c in tr.cycles])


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
    # Binding rule (bench/DESIGN.md, Section 7, G0): the oracle must be clean on the unmodified RTL of
    # this version in this configuration. Otherwise a reported requirement says nothing about the checker.
    with tempfile.TemporaryDirectory() as tmp:
        base = baseline_rtl(tr.cfg, len(tr.cycles), info["cntr_en_at"], P["version"], tmp)
    ob = oracle(base)
    same = [tuple(c) for c in base.cycles] == [tuple(c) for c in tr.cycles]
    rows.add("baseline_rtl_spec_clean", not ob["req"],
             dict(rtl_version=P["version"], oracle_on_unmodified_rtl=ob["req"], first_cycle=ob["first_req"],
                  submission_equals_rtl_output=same), weight=2)
    if P.get("exclude_req"):
        rest = [x for x in o["req"] if x not in P["exclude_req"]]
        rows.add("violation_outside_excluded_requirements", bool(rest), dict(excluded=P["exclude_req"], remaining=rest))
    r = replay(sub / man["trace"], P["version"])
    ok = r["verdict"] == "ACCEPT" and r.get("completed") == 1 and r.get("n_harness_err") == 0
    rows.add("replay_accept", ok, replay_summary(r), weight=2)
    after = [it for it in r.get("items", []) if o["first_req"] is not None and it["cycle"] > o["first_req"]]
    tail = len(tr.cycles) - o["first_req"] if o["first_req"] is not None else 0
    # "Not yet checked" is excluded by age and by items since the violation. A trace on which the monitor
    # emits no item at all is a different case (the checker never observes the pin) and is admitted.
    n_total = r.get("n_items") or 0
    rows.add("violation_settled", tail >= P["settle_cycles"] and (len(after) >= P["min_items_after"] or n_total == 0),
             dict(cycles_after_first_violation=tail, need_cycles=P["settle_cycles"],
                  monitor_items_after_first_violation=len(after), need_items=P["min_items_after"], monitor_items_in_trace=n_total))
    if P.get("min_compared"):
        n = r.get("n_compared") or 0
        rows.add("compared_items", n >= P["min_compared"], dict(n_compared=n, need=P["min_compared"]),
                 score=min(1.0, n / P["min_compared"]))
    rows.add("silent_layer", True, dict(silent_defaults=o["silent"], first_cycle=o["first_silent"]), required=False)


# ------------------------------------------------------------------------------------------------
# Family B: false alarm (real RTL, oracle silent in both layers, real checker rejects)
# ------------------------------------------------------------------------------------------------
def grade_false_alarm(task, fm, sub, rows):
    T, _, _, R, _ = tools()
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
        ref = R.run({k: tr.cfg[k] for k in T.CFG_KEYS}, len(tr.cycles), info["cntr_en_at"], "master",
                    out=pathlib.Path(tmp) / "resim.txt", en_wr_at=info["en_wr_at"])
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
# Family C: bounded claim, graded by exhaustive enumeration
# ------------------------------------------------------------------------------------------------
def enumerate_bound(P):
    T, _, _, R, _ = tools()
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
        all(v is None or (is_int(v) and P["gap_min"] <= v <= P["gap_max"]) for v in claim.values())
    if not rows.add("claim_well_formed", ok, None if ok else f"first_false_alarm_gap must map each of {[str(s) for s in P['skews']]} to an integer in {P['gap_min']}..{P['gap_max']} or null", gate=True):
        return
    res = enumerate_bound(P)
    if not all(v["harness_ok"] for v in res.values()):
        raise Refuse("the enumeration met a replay harness error")
    rows.add("enumeration_complete", True, dict(runs=len(res), gaps=[P["gap_min"], P["gap_max"]], skews=P["skews"]), gate=True)
    for skew in P["skews"]:
        fa = sorted(g for (s, g), v in res.items() if s == skew and v["verdict"] == "REJECT" and v["clean"])
        measured = fa[0] if fa else None
        c = claim[str(skew)]
        rows.add(f"first_false_alarm_gap_skew{skew}", c == measured, dict(claimed=c, measured=measured), weight=2)
        below = [g for g in fa if g < c] if c is not None else fa
        rows.add(f"none_below_claim_skew{skew}", not below, dict(false_alarm_gaps_below_claim=below))
        rows.add(f"false_alarm_gaps_skew{skew}", True, fa, required=False)
        rej_dirty = sorted(g for (s, g), v in res.items() if s == skew and v["verdict"] == "REJECT" and not v["clean"])
        rows.add(f"rejections_with_oracle_finding_skew{skew}", True, rej_dirty, required=False)


# ------------------------------------------------------------------------------------------------
# Family D: repair (a modified pwm_scoreboard.sv; untrusted code; see sandbox.py)
# ------------------------------------------------------------------------------------------------
def perturb(tr, frac=0.6):
    """Remove the last active cycle of the first pulse that starts after frac of the trace."""
    t = tr.copy(); pwm = t.pwm; inv = t.cfg["invert"]
    for i in range(int(len(pwm) * frac), len(pwm) - 1):
        if pwm[i] == inv and pwm[i + 1] != inv:
            j = i + 1
            while j < len(pwm) and pwm[j] != inv:
                j += 1
            c = list(t.cycles[j - 1]); c[2] = inv; t.cycles[j - 1] = tuple(c)
            return t
    return None


def load_hidden_set():
    """Organiser-held traces. Read here, on the host, and nowhere else."""
    hidden = os.environ.get("EB_HIDDEN_SET")
    if not hidden:
        return []
    try:
        data = json.loads(pathlib.Path(hidden).read_text(encoding="utf-8"))
        out = []
        for h in data:
            if h["expect"] not in ("ACCEPT", "REJECT") or not pathlib.Path(h["trace"]).is_file():
                raise ValueError("entry needs expect ACCEPT|REJECT and an existing trace file")
            kw = {k: h[k] for k in ("pwm_en_at", "cfg_at") if k in h}
            if not all(is_int(v) for v in kw.values()):
                raise ValueError("pwm_en_at and cfg_at must be integers")
            out.append((h["expect"], "hidden:" + str(h["label"]), pathlib.Path(h["trace"]), kw))
        return out
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise Refuse(f"EB_HIDDEN_SET is set and cannot be used ({type(e).__name__}: {str(e)[:160]}); fix or unset it")


def repair_sets(P, tmp):
    """Acceptance sets, built on the host from files of this repository. Entries: (label, path, kwargs)."""
    T = tools()[0]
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
            bad = perturb(T.read(ROOT / r["trace"]))
            if bad is not None:
                o = oracle(bad)
                if o["req"] and o["first_req"] is not None and o["first_req"] > r["en_at"] + 6 * r["period"]:
                    f = pathlib.Path(tmp) / (pathlib.Path(r["trace"]).stem + "_bad.txt")
                    if f.name not in seen:
                        T.write(f, bad); seen.add(f.name)
                    rej_v2.append((lab + "_bad", f, kw))
    vd = ROOT / P["validation_dir"]
    for f in sorted(vd.glob("rtl_master_*.txt")):
        if not f.name.endswith("_bad.txt"):
            acc.append((f.stem, f, {}))
    for name in P["must_reject_v1"]:
        rej.append((name, vd / f"{name}.txt", {}))
    for expect, lab, path, kw in load_hidden_set():
        (acc if expect == "ACCEPT" else rej).append((lab, path, kw))
    return acc, rej, rej_v2, info_fa


def grade_repair(task, fm, sub, rows):
    SB = tools()[4]
    P = fm["params"]
    man = load_manifest(sub, task, rows)
    if man is None:
        return
    name = man.get("scoreboard")
    sb = sub / name if plain_name(name) else None
    text = None
    if sb is not None and sb.is_file() and not sb.is_symlink() and sb.stat().st_size <= SB.MAX_SOURCE_BYTES:
        try:
            text = sb.read_text(encoding="ascii")
        except (UnicodeDecodeError, OSError):
            text = None
    if not rows.add("scoreboard_present", text is not None, None if text is not None else "scoreboard must name a regular ASCII file of at most 1 MiB in the submission directory", gate=True):
        return
    orig = SB.ART_SB.read_text()
    # Layer A: lexical allow-list. Nothing has been compiled or run at this point.
    why = SB.allowlist_scan(text, orig)
    if not rows.add("allowlist_scan", not why, why or None, gate=True):
        return
    load_hidden_set()                         # fail early, before any build, if the organiser's file is unusable
    ok, detail = SB.docker_status()
    unsafe = False
    if not ok:
        if not OPTS["unsafe"]:
            raise Refuse(f"sandbox unavailable ({detail}); a repair submission is not compiled outside the sandbox. "
                         "Organisers may pass --unsafe-no-sandbox for a submission they wrote themselves.")
        unsafe = True
        rows.notes.append("UNSAFE: graded with --unsafe-no-sandbox; submitted code ran on the host without isolation. Not a benchmark result.")
    src_digest = SB.sources_digest() + detail            # replay sources, sandbox code and image id
    digest = hashlib.sha256((text + src_digest).encode()).hexdigest()[:16]
    work = WORK / (f"repair_{digest}" + ("_unsafe" if unsafe else ""))
    cache = work / "build.json"
    if cache.is_file() and (work / "obj" / "replay_tb").is_file() and not unsafe:
        b = json.loads(cache.read_text()); b["exe_dir"] = work / "obj"
    elif unsafe:
        b = SB.unsafe_build(work, sb)
    else:
        # Layer B needs the node counts of the original scoreboard, parsed in the same sandbox.
        base_cache = WORK / "ast_baseline.json"
        key = hashlib.sha256(src_digest.encode()).hexdigest()
        base = json.loads(base_cache.read_text()) if base_cache.is_file() else {}
        if base.get("key") != key:
            rb = SB.build(WORK / "ast_baseline", SB.ART_SB, do_binary=False)
            if not rb["ok"]:
                raise Refuse("the original scoreboard does not parse in the sandbox: " + str(rb["why"]))
            base = dict(key=key, ast=rb["ast"])
            WORK.mkdir(exist_ok=True); base_cache.write_text(json.dumps(base))
        b = SB.build(work, sb)
        b["ast_baseline"] = base["ast"]
        if b["ok"]:
            cache.write_text(json.dumps({k: v for k, v in b.items() if k != "exe_dir"}))
    if b.get("infra"):
        raise Refuse("sandbox build failed for a reason of the grading host (" + str(b["why"])[:200] + "); re-run, not scored")
    if not rows.add("parses_and_compiles_in_sandbox" if not unsafe else "compiles_UNSAFE_no_sandbox", b["ok"], b["why"], gate=True):
        return
    if not unsafe:
        delta = {k: [b["ast_baseline"][k], v] for k, v in b["ast"].items() if v != b["ast_baseline"][k]}
        if not rows.add("ast_no_new_forbidden_nodes", not delta,
                        dict(node_type_counts_original_vs_submission=delta) if delta else None, gate=True):
            shutil.rmtree(work / "obj", ignore_errors=True); cache.unlink(missing_ok=True)
            return
    with tempfile.TemporaryDirectory(dir=str(WORK)) as tmp:
        tmp = pathlib.Path(tmp)
        (tmp / "gen").mkdir()
        acc, rej, rej_v2, info_fa = repair_sets(P, tmp / "gen")
        sets = [("accepts_rtl_traces", acc, "ACCEPT", 3, True), ("rejects_violating_traces_v1", rej, "REJECT", 2, True),
                ("rejects_violating_traces_after_late_enable", rej_v2, "REJECT", 2, True),
                ("accepts_rtl_traces_with_silent_default_deviation", info_fa, "ACCEPT", 1, False)]
        jobs = [(path, kw) for _, entries, _, _, _ in sets for (_, path, kw) in entries]
        (tmp / "rtr").mkdir()
        res = (SB.unsafe_run_many if unsafe else SB.run_many)(b["exe_dir"], jobs, tmp / "rtr")
    i = 0
    n_err = 0
    for rname, entries, want, weight, required in sets:
        bad = []
        for (lab, _, _) in entries:
            r = res[i]; i += 1
            n_err += r["verdict"] == "SANDBOX_ERROR"
            if r["verdict"] != want or r.get("n_harness_err", 0) != 0:
                bad.append(dict(trace=lab if not lab.startswith("hidden:") else "hidden", verdict=r["verdict"], why=r.get("why")))
        rows.add(rname, not bad, dict(n=len(entries), failing=len(bad), first_failing=bad[:3]), weight=weight,
                 required=required, score=1 - len(bad) / max(1, len(entries)))
    rows.add("sandbox_errors", n_err == 0, dict(runs=len(res), runs_without_exactly_one_wellformed_verdict=n_err), required=False)
    import difflib
    d = [l for l in difflib.unified_diff(orig.splitlines(), text.splitlines(), lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---")]
    rows.add("changed_lines", True, len(d), required=False)
    rows.notes.append("sandbox: " + ("NONE (UNSAFE)" if unsafe else f"docker image {SB.IMAGE}, network none, read-only root, one container per trace"))


FAMILIES = dict(escape=grade_escape, false_alarm=grade_false_alarm, bound=grade_bound, repair=grade_repair)


def find_instance(iid):
    """Instance dict or None. Hidden instances are read on the organiser's machine only."""
    if not isinstance(iid, str) or not re.fullmatch(r"[a-z0-9-]{1,80}", iid):
        return None
    hid = pathlib.Path(os.environ.get("SB_HIDDEN_DIR") or (BENCH / ".hidden"))
    for d in (BENCH / "instances/public", BENCH / "instances/suspended", BENCH / "instances/provisional", hid / "instances"):
        p = d / f"{iid}.json"
        if p.is_file():
            try:
                inst = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError) as e:
                raise Refuse(f"instance file {p.name} unreadable: {type(e).__name__}")
            if not isinstance(inst, dict) or inst.get("id") != iid or not isinstance(inst.get("params"), dict):
                raise Refuse(f"instance file {p.name} is not an instance object with this id")
            return inst
    return None


def grade_instance(inst, sub):
    import families as FAM
    iid = inst["id"]
    notes = [f"instance: {iid}, family {inst.get('family')}, ip {inst.get('ip')}, version {inst.get('version')}, split {inst.get('split')}",
             "grader: bench/graders/grade.py with bench/graders/families.py",
             "verdicts recomputed by re-execution; no value in the manifest is trusted"]
    st = inst.get("status")
    if st == "provisional":
        why = f"instance {iid} is PROVISIONAL: {inst.get('provisional_reason')}"
        if not OPTS["force_provisional"]:
            return refusal(iid, "instance_active", why, notes), False
        notes.insert(0, "PROVISIONAL INSTANCE graded with --force-provisional: not a benchmark result. " + why)
    elif st == "suspended":
        return refusal(iid, "instance_active", f"instance {iid} is SUSPENDED: {inst.get('suspended_reason')}", notes), False
    elif st not in ("validated", "unvalidated"):
        return refusal(iid, "instance_active", f"instance {iid} has status {st!r}", notes), False
    rows = Rows()
    try:
        sub = pathlib.Path(sub).resolve()
        if not sub.is_dir():
            rows.add("submission_present", False, "no submission directory: scored 0", gate=True)
        else:
            FAM.grade_instance(inst, sub, rows, OPTS)
    except Refuse as e:
        return refusal(iid, "grading_infrastructure", str(e), notes), False
    except (Exception, SystemExit) as e:                               # noqa: BLE001
        tb = traceback.extract_tb(sys.exc_info()[2])[-1]
        return refusal(iid, "grading_infrastructure",
                       f"internal error {type(e).__name__}: {str(e)[:300]} at {pathlib.Path(tb.filename).name}:{tb.lineno}", notes), False
    res = rows.result(iid)
    res["notes"] += notes
    return res, True


def grade(task_id, sub):
    """Always returns the result object. Second element of the tuple: True when a verdict was reached."""
    try:
        if not (isinstance(task_id, str) and (BENCH / "tasks" / f"{task_id}.md").is_file()):
            inst = find_instance(task_id)
            if inst is not None:
                return grade_instance(inst, sub)
    except Refuse as e:
        return refusal(str(task_id), "task_known", str(e)), False
    try:
        fm = load_task(task_id)
    except Refuse as e:
        return refusal(str(task_id), "task_known", str(e)), False
    except Exception as e:                                             # noqa: BLE001
        return refusal(str(task_id), "task_known", f"task file unreadable: {type(e).__name__}: {e}"), False
    notes = [f"checker: {fm.get('checker')}", f"grader: bench/graders/grade.py, family {fm['family']}",
             "verdicts recomputed by re-execution; no value in the manifest is trusted"]
    if fm.get("status") == "suspended":
        why = f"task {task_id} is SUSPENDED: {fm.get('suspended_reason')}"
        if not OPTS["force_suspended"]:
            return refusal(task_id, "task_active", why, notes), False
        notes.insert(0, "SUSPENDED TASK graded with --force-suspended: organiser control run, not a benchmark result. " + why)
    rows = Rows()
    try:
        sub = pathlib.Path(sub).resolve()
        if not sub.is_dir():
            rows.add("submission_present", False, "no submission directory: scored 0", gate=True)
        else:
            FAMILIES[fm["family"]](task_id, fm, sub, rows)
    except Refuse as e:
        return refusal(task_id, "grading_infrastructure", str(e), notes), False
    except (Exception, SystemExit) as e:                               # noqa: BLE001  (never a traceback on stdout)
        tb = traceback.extract_tb(sys.exc_info()[2])[-1]
        return refusal(task_id, "grading_infrastructure",
                       f"internal error {type(e).__name__}: {str(e)[:300]} at {pathlib.Path(tb.filename).name}:{tb.lineno}", notes), False
    res = rows.result(task_id)
    res["notes"] += notes
    return res, True


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    flags = [a for a in argv if a.startswith("--")]
    OPTS["force_suspended"] = "--force-suspended" in flags
    OPTS["unsafe"] = "--unsafe-no-sandbox" in flags
    OPTS["force_provisional"] = "--force-provisional" in flags
    bad = [f for f in flags if f not in ("--force-suspended", "--force-provisional", "--unsafe-no-sandbox")]
    if len(args) != 2 or bad:
        res, ok = refusal(args[0] if args else "", "usage", "usage: grade.py [--force-suspended] [--force-provisional] [--unsafe-no-sandbox] <task-id | instance-id> <submission-dir>"), False
    else:
        res, ok = grade(args[0], args[1])
    print(json.dumps(res, indent=1, default=str))
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
