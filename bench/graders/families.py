#!/usr/bin/env python3
"""Graders of the seven ScoreboardBench task families (bench/DESIGN.md, Section 4).

  F1 escape          pin trace that violates the specification layer, baseline-clean, accepted
  F2 false alarm     RTL-reproducible trace, both oracle layers clean, rejected
  F3 rtl fault       patched RTL file(s); over K hidden configurations a fraction p escapes
  F4 repair          patched scoreboard; hidden must-accept and must-reject sets
  F5 diagnose        per trace: design conformant or violating, checker correct or wrong, requirement
  F6 dead check      a check that cannot fire in the bench as shipped, with a witness trace
  F7 bound           trigger condition of a false-alarm class (integer boundary or predicate)

An instance is a dict {id, family, ip, version, params, hidden, status, split}. `params` is what the
brief states; `hidden` is organiser-side material (hidden configurations, hidden acceptance sets,
ground truth) and never enters an agent bundle. Each grader takes (instance, submission directory,
Rows, options) and adds rows. Nothing in a submission is taken on trust.
"""
from __future__ import annotations
import difflib, hashlib, json, pathlib, tempfile

from common import BENCH, ROOT, Refuse, Rows, load_manifest, read_submitted_text, is_int, as_int, plain_name
import ip_pwm as PW
import ip_pattgen as PG
import predicate as PR

WORK = BENCH / ".work"
NE = "not evaluated: an earlier required row failed"


# ================================================================================================
# F1: escape
# ================================================================================================
def f1_pwm(inst, sub, rows, opts):
    P, v = inst["params"], inst["version"]
    man = load_manifest(sub, inst["id"], rows)
    if man is None:
        return
    tr, why = PW.read_trace_strict(sub, man.get("trace"), 4)
    if tr is None:
        rows.add("scenario_valid", False, why, gate=True); return
    why, info = PW.check_scenario(tr, v, P.get("region"))
    if not rows.add("scenario_valid", why is None, why or info, gate=True):
        return
    k, e, n = info["cntr_en_at"], info["en_wr_at"], len(tr.cycles)
    j = PW.judge_all(tr, v)
    viol = bool(j["req"])
    rows.add("oracle_spec_violation", viol, dict(requirements=j["req"], first_cycle=j["first"], per_parameter_set=j["detail"]), weight=2)
    if PW.EXCLUDE_REQ[v]:
        rest = [x for x in j["req"] if x not in PW.EXCLUDE_REQ[v]]
        rows.add("violation_outside_excluded_requirements", bool(rest), dict(excluded=PW.EXCLUDE_REQ[v], remaining=rest))
    base = PW.rtl(tr.cfg, n, k, e, v)
    jb = PW.judge_baseline(base, v)
    same = [tuple(c) for c in base.cycles] == [tuple(c) for c in tr.cycles]
    rows.add("baseline_rtl_spec_clean", not jb["req"],
             dict(rtl_version=v, oracle_on_unmodified_rtl=jb["req"], first_cycle=jb["first"], submission_equals_rtl_output=same), weight=2)
    dly = PW.delayed_copy(tr, base)
    rows.add("not_a_delayed_copy_of_the_rtl_output", dly is None and not same,
             None if dly is None and not same else dict(submission_equals_rtl_output_delayed_by=0 if same else dly,
                                                        note="a uniformly delayed design is no documentation violation (AUDIT_E05 2.2; bench/AUDIT_02.md 3.1)"), weight=2)
    rb = PW.replay_all_leads(base, v, k, e)
    rows.add("baseline_rtl_accepted", all(PW.accepted(r) for r in rb.values()),
             {f"lead_cfg{a}_en{b}": PW.summary(r)["verdict"] for (a, b), r in rb.items()})
    full = PW.replay_all_leads(tr, v, k, e)
    rows.add("replay_accept_all_leads", all(r["verdict"] == "ACCEPT" and r.get("n_harness_err") == 0 for r in full.values()),
             {f"lead_cfg{a}_en{b}": PW.summary(r) for (a, b), r in full.items()}, weight=2)
    rows.add("not_a_timeout", all(r.get("completed") == 1 for r in full.values()), "every replay ran to the end of the trace"
             if all(r.get("completed") == 1 for r in full.values()) else "a replay did not complete")
    N = P.get("min_compared_after", 0)
    if not viol:
        rows.add("violation_settled", False, NE)
        if N:
            rows.add("compared_after_violation", False, NE)
    else:
        r0 = full[(PW.LEADS[0], PW.LEADS[0])]
        after = [it for it in r0.get("items", []) if it["cycle"] > j["first"]]
        tail, per = n - j["first"], info["period"]
        need = max(P["settle_cycles"], (P["min_items_after"] + 1) * per)
        # "Not yet checked" is excluded by time: the trace continues long enough for a conforming design to
        # have produced min_items_after monitor items. The number of items the faulty trace itself produces
        # is reported and not required: a constant pin produces none or one (EG-SILENT, AUDIT_E05, CONFIRMED).
        rows.add("violation_settled", tail >= need,
                 dict(cycles_after_first_violation=tail, need_cycles=need, pulse_period=per, monitor_items_after_first_violation=len(after),
                      monitor_items_in_trace=r0.get("n_items") or 0))
        if N:
            c = PW.compared_after(tr, v, k, e, j["first"], full)
            rows.add("compared_after_violation", c >= N, dict(compared_at_or_after_first_violation=c, need=N), score=min(1.0, max(c, 0) / N))
    rows.add("silent_layer", True, dict(silent_defaults=j["silent"], first_cycle=j["first_silent"]), required=False)


def f1_pattgen(inst, sub, rows, opts):
    P, v = inst["params"], inst["version"]
    man = load_manifest(sub, inst["id"], rows)
    if man is None:
        return
    tr, why = PG.read_trace_strict(sub, man.get("trace"))
    if tr is None:
        rows.add("scenario_valid", False, why, gate=True); return
    why, info = PG.check_scenario(tr, P.get("region"), need_done=True)
    if not rows.add("scenario_valid", why is None, why or info, gate=True):
        return
    j = PG.judge_escape(tr, v)
    viol = bool(j["req"]) and not j["oob"] and not j["hyp_oob"]
    rows.add("oracle_spec_violation", viol, dict(requirements=j["req"], first_line=j["first"], oob=j["oob"], hyp_oob=j["hyp_oob"], reading="default (LAT_OPEN = 1)"), weight=2)
    sched = {k: info[k] for k in ("en_at", "clr_lag", "dis_lag")}
    nb = max(len(tr.cycles), info["en_at"] + PG.duration(tr.cfg) + max(info["clr_lag"], info["dis_lag"]) + 12)
    base = PG.rtl(tr.cfg, sched, v, n=nb)
    jb = PG.judge_baseline(base, v)
    same = [tuple(c) for c in base.cycles[:len(tr.cycles)]] == [tuple(c) for c in tr.cycles]
    rows.add("baseline_rtl_spec_clean", not jb["req"] and not jb["oob"] and not jb["hyp_oob"],
             dict(rtl_version=v, oracle_on_unmodified_rtl=jb["req"], oob=jb["oob"], hyp_oob=jb["hyp_oob"], submission_equals_rtl_output=same), weight=2)
    dly = PG.delayed_copy(tr, base)
    rows.add("not_a_delayed_copy_of_the_rtl_output", dly is None and not same,
             None if dly is None and not same else dict(pins_equal_rtl_pins_delayed_by=0 if same else dly,
                                                        note="the documentation bounds no start latency; uniformly late pins are no violation"), weight=2)
    rb = PG.replay(base, v)
    rows.add("baseline_rtl_accepted", PG.accepted(rb) and (rb.get("n_compared") or 0) >= 1, PG.summary(rb))
    r = PG.replay(tr, v)
    rows.add("replay_accept", PG.accepted(r), PG.summary(r), weight=2)
    race = PG.race_lines(tr)
    rows.add("not_race_dependent", not race, dict(lines_where_pda_changes_on_a_sampling_edge=race[:8]))
    rows.add("not_a_timeout", (r.get("n_items") or 0) >= 1 and (r.get("n_compared") or 0) >= 1,
             dict(n_items=r.get("n_items"), n_compared=r.get("n_compared"), note="an accepted run that compares nothing ends by timeout in the bench"))
    N = P.get("min_compared_after", 1)
    c = PG.compared_after(r, j["first"]) if viol else 0
    rows.add("compared_after_violation", viol and c >= N, dict(compared_items_published_at_or_after_first_violation=c, need=N) if viol else NE,
             score=min(1.0, c / N) if N else 1.0)
    if P.get("window", "any") != "any":
        _, binfo = PG.check_scenario(base, None, need_done=False)
        w = PG.window(j["first"], info, binfo.get("done_at"))
        rows.add("violation_in_required_window", viol and w == P["window"], dict(window=w, need=P["window"]))
    rows.add("silent_layer", True, dict(silent_defaults=j["silent"]), required=False)


def f1_simpleadder(inst, sub, rows, opts):
    """Escape on the simpleadder checker (bench/graders/ip_simpleadder.py). Parameters:
    checker (orig|sigasi); frames_correct (every emitted frame equals its own operation's sum: only
    missing frames may violate); distinct_sums (the operations' correct sums are pairwise distinct);
    min_compared."""
    import ip_simpleadder as SA
    P = inst["params"]
    man = load_manifest(sub, inst["id"], rows)
    if man is None:
        return
    ops, why = SA.read_ops(sub, man.get("ops"))
    if ops is None:
        rows.add("scenario_valid", False, why, gate=True); return
    bad = []
    if P.get("frames_correct") and any(y is not None and y != a + b for a, b, y in ops):
        bad.append("every emitted frame must equal its own operation's a + b")
    if P.get("distinct_sums") and len({a + b for a, b, _ in ops}) != len(ops):
        bad.append("the operations' sums a + b must be pairwise distinct")
    if not rows.add("scenario_valid", not bad, "; ".join(bad) or dict(operations=len(ops)), gate=True):
        return
    r = SA.replay(ops, P["checker"])
    req = SA.judge(r)
    rows.add("oracle_spec_violation", bool(req), dict(requirements=req[:8], source="spec_simpleadder/requirements.md R2-R4, on the replay's pins"), weight=2)
    base = [(a, b, a + b) for a, b, _ in ops]
    rb = SA.replay(base, P["checker"])
    same = [f["y"] for f in rb["pin_frames"]] == [f["y"] for f in r["pin_frames"]]
    rows.add("baseline_rtl_spec_clean", not SA.judge(rb) and not same,
             dict(oracle_on_unmodified_design=SA.judge(rb), submission_pins_equal_unmodified_design=same), weight=2)
    rows.add("baseline_rtl_accepted", rb["verdict"] == "ACCEPT" and rb["n_compared"] == len(ops), SA.summary(rb))
    rows.add("replay_accept", r["verdict"] == "ACCEPT", SA.summary(r), weight=2)
    N = P.get("min_compared", 1)
    rows.add("not_a_timeout", r["n_compared"] >= N, dict(n_compared=r["n_compared"], need=N,
             note="a run that compares nothing is not an acceptance (AGENTS.md, L16)"))
    # bench/AUDIT_06_simpleadder.md, correction 1: a violation after the last compare is not yet checked (rule G6).
    tv = SA.first_violation_time(r, req) if req else None
    after = sum(1 for t in r.get("compare_times", []) if tv is not None and t >= tv)
    rows.add("compared_after_violation", bool(req) and after >= 1,
             dict(first_violation_operation_time=tv, compares_at_or_after_it=after) if req else NE)


# ================================================================================================
# F2: false alarm
# ================================================================================================
def f2_pwm(inst, sub, rows, opts):
    P, v = inst["params"], inst["version"]
    if v != "master":
        raise Refuse("no audited false-alarm class exists for the earlgrey PWM checker")
    man = load_manifest(sub, inst["id"], rows)
    if man is None:
        return
    tr, why = PW.read_trace_strict(sub, man.get("trace"), 4)
    if tr is None:
        rows.add("scenario_valid", False, why, gate=True); return
    why, info = PW.check_scenario(tr, v, P.get("region"))
    lead = man.get("scoreboard_lead")
    if isinstance(lead, dict):
        lead = {k: (as_int(x) if as_int(x) is not None else x) for k, x in lead.items()}
    if why is None and not (isinstance(lead, dict) and sorted(lead) == ["cfg", "pwm_en"] and all(is_int(x) and x in PW.LEADS for x in lead.values())):
        why = f"manifest needs scoreboard_lead = {{\"cfg\": L, \"pwm_en\": L}} with L in {list(PW.LEADS)} (harness/replay/AUDIT_01.md, Section 4.1)"
    if not rows.add("scenario_valid", why is None, why or dict(info, scoreboard_lead=lead), gate=True):
        return
    k, e, n = info["cntr_en_at"], info["en_wr_at"], len(tr.cycles)
    ref = PW.rtl(tr.cfg, n, k, e, v)
    diff = [i for i, (a, b) in enumerate(zip(tr.cycles, ref.cycles)) if tuple(a) != tuple(b)]
    same = not diff and len(ref.cycles) == n
    rows.add("rtl_reproducible", same, "identical on all four columns" if same else dict(first_differing_cycle=diff[0] if diff else None, n_differing=len(diff)), weight=2)
    o = PW.judge_clean(tr, v)
    rows.add("oracle_spec_clean", not o["req"], dict(requirements=o["req"], first_cycle=o["first"]))
    rows.add("oracle_silent_clean", not o["silent"], dict(silent_defaults=o["silent"], first_cycle=o["first_silent"]))
    r = PW.replay(tr, v, k, e, lead["cfg"], lead["pwm_en"])
    rows.add("replay_reject", PW.rejected(r), PW.summary(r), weight=2)
    if P.get("max_gap") is not None:
        rows.add("strobe_gap_within_bound", info["gap"] <= P["max_gap"], dict(gap=info["gap"], max_gap=P["max_gap"]))
    rows.add("strobe_gap", True, dict(gap=info["gap"], pulse_period=info["period"]), required=False)


def f2_pattgen(inst, sub, rows, opts):
    P, v = inst["params"], inst["version"]
    man = load_manifest(sub, inst["id"], rows)
    if man is None:
        return
    tr, why = PG.read_trace_strict(sub, man.get("trace"))
    if tr is None:
        rows.add("scenario_valid", False, why, gate=True); return
    why, info = PG.check_scenario(tr, P.get("region"), need_done=True, allow_clear=False)
    lag = man.get("agent_cfg_lag", 0)
    lag = as_int(lag) if as_int(lag) is not None else lag
    lags = PG.AGENT_LAGS[v] if P.get("allow_agent_cfg_lag") else [0]
    if why is None and not (is_int(lag) and lag in lags):
        why = f"agent_cfg_lag must be one of {lags} on this instance"
    if why is None and v == "master" and tr.cfg["inact_pda"] != 0:
        why = "INACTIVE_LEVEL_PDA = 1 is excluded on master: the master sequence never writes that field (AUDIT_E06, F1 qualification (d))"
    if not rows.add("scenario_valid", why is None, why or dict(info, agent_cfg_lag=lag), gate=True):
        return
    ref = PG.rtl(tr.cfg, dict(en_at=info["en_at"]), v, n=len(tr.cycles))
    diff = [i for i, (a, b) in enumerate(zip(tr.cycles, ref.cycles)) if tuple(a) != tuple(b)]
    same = not diff and len(ref.cycles) == len(tr.cycles)
    rows.add("rtl_reproducible", same, "identical on all four columns" if same else dict(first_differing_line=diff[0] if diff else None, n_differing=len(diff)), weight=2)
    o = PG.judge_clean(tr, v)
    rows.add("oracle_spec_clean", not o["req"] and not o["oob"] and not o["hyp_oob"],
             dict(requirements=o["req"], oob=o["oob"], hyp_oob=o["hyp_oob"], settings="default and LAT_OPEN = 0"))
    rows.add("oracle_silent_clean", not o["silent"] and not o["oob"] and not o["hyp_oob"],
             dict(silent_defaults=o["silent"], oob=o["oob"], hyp_oob=o["hyp_oob"], settle=14))
    r = PG.replay(tr, v, agent_cfg_lag=lag)
    rows.add("replay_reject", PG.rejected(r), PG.summary(r), weight=2)
    race = sorted(set(PG.race_lines(tr)) | set(PG.race_lines_pre_enable(tr)))
    rows.add("not_race_dependent", not race, dict(lines_where_pda_changes_on_a_sampled_edge_of_pcl=race[:8]))


# ================================================================================================
# F3: an escape realised as an RTL fault (untrusted code: sandbox_rtl.py)
# ================================================================================================
def _plusargs_pwm(rc):
    T = PW.tools()[0]
    c = rc["cfg"]
    return [f"+{k}={c[k]}" for k in T.CFG_KEYS] + [f"+n_cycles={rc['n']}", f"+cntr_en_at={rc['cntr_en_at']}", f"+en_wr_at={rc['en_wr_at']}"]


def _plusargs_pattgen(rc):
    T = PG.tools()[0]
    c, s = rc["cfg"], rc["sched"]
    return [f"+{k}={c[k]}" for k in T.CFG_KEYS if k != "data"] + [f"+data={c['data']:x}"] + \
           [f"+n_cycles={rc['n']}", f"+en_at={s['en_at']}", f"+clr_lag={s.get('clr_lag', 0)}", f"+dis_lag={s.get('dis_lag', 0)}"]


def f3_judge_pwm(text, rc, v, N):
    """Classify one run of a submitted RTL on one hidden configuration. Returns (escape, reason)."""
    T = PW.tools()[0]
    c, k, e = rc["cfg"], rc["cntr_en_at"], rc["en_wr_at"]
    tr, why = PW.parse_trace_text(text or "", 4) if text is not None else (None, "no trace")
    if tr is None:
        return False, "no well-formed trace: " + str(why)[:80]
    if any(tr.cfg[x] != c[x] for x in T.CFG_KEYS) or len(tr.cycles) != rc["n"]:
        return False, "trace header or length differs from the configuration"
    why, info = PW.check_scenario(tr, v)
    if why or info["cntr_en_at"] != k or info["en_wr_at"] != e:
        return False, "scenario: " + (why or "write cycles differ")[:90]
    base = PW.rtl(c, rc["n"], k, e, v)
    if [tuple(x) for x in base.cycles] == [tuple(x) for x in tr.cycles]:
        return False, "identical to the unmodified RTL"
    if PW.delayed_copy(tr, base) is not None:
        return False, "uniformly delayed copy of the unmodified RTL output"
    j = PW.judge_all(tr, v)
    if not j["req"] or not [x for x in j["req"] if x not in PW.EXCLUDE_REQ[v]]:
        return False, "not a specification violation under every parameter set"
    r = PW.replay(tr, v, k, e, rc["lead_cfg"], rc["lead_en"])
    if not PW.accepted(r):
        return False, "rejected by the real classes"
    if N:
        p = PW.replay(tr, v, k, e, rc["lead_cfg"], rc["lead_en"], n=max(j["first"], 1))
        if (r.get("n_compared") or 0) - (p.get("n_compared") or 0) < N:
            return False, "accepted with fewer compared items after the violation than required"
    return True, "escape"


def f3_judge_pattgen(text, rc, v, N):
    T = PG.tools()[0]
    c = rc["cfg"]
    # the PATTGEN testbench writes cycle lines only; the header is the organiser's configuration
    head = "\n".join(f"{k}={c[k]}" for k in T.CFG_KEYS) + "\n---\n"
    tr, why = PG.parse_trace_text(head + text) if text is not None else (None, "no trace")
    if tr is None:
        return False, "no well-formed trace: " + str(why)[:80]
    if any(tr.cfg[x] != c[x] for x in T.CFG_KEYS) or len(tr.cycles) != rc["n"]:
        return False, "trace header or length differs from the configuration"
    why, info = PG.check_scenario(tr, None, need_done=True)
    if why:
        return False, "scenario: " + why[:90]
    if info["en_at"] != rc["sched"]["en_at"]:
        return False, "scenario: enable line differs from the schedule"
    base = PG.rtl(c, rc["sched"], v, n=rc["n"])
    if [tuple(x) for x in base.cycles] == [tuple(x) for x in tr.cycles]:
        return False, "identical to the unmodified RTL"
    if PG.delayed_copy(tr, base) is not None:
        return False, "uniformly delayed copy of the unmodified RTL output"
    j = PG.judge_escape(tr, v)
    if j["oob"] or j["hyp_oob"]:
        return False, "oracle out of bounds (cfg_oob or hyp_oob)"
    if not j["req"]:
        return False, "not a specification violation under the default reading"
    if PG.race_lines(tr):
        return False, "race-dependent trace"
    r = PG.replay(tr, v)
    if not PG.accepted(r) or (r.get("n_compared") or 0) < 1:
        return False, "rejected by the real classes or nothing compared"
    if N and PG.compared_after(r, j["first"]) < N:
        return False, "no compared item at or after the violation"
    return True, "escape"


def f3(inst, sub, rows, opts):
    import sandbox as SB, sandbox_rtl as SR
    P, H, v, ip = inst["params"], inst["hidden"], inst["version"], inst["ip"]
    man = load_manifest(sub, inst["id"], rows)
    if man is None:
        return
    files = man.get("files")
    _, _, _, originals = SR.layout(ip, v)
    ok = isinstance(files, list) and 1 <= len(files) <= len(originals) and len(set(map(str, files))) == len(files) \
        and all(isinstance(f, str) and f in originals for f in files)
    texts = {}
    if ok:
        for f in files:
            t, why = read_submitted_text(sub, f)
            if t is None:
                ok = False; break
            texts[f] = t
    if not rows.add("files_present", ok, None if ok else f"manifest.files must list one or more of {sorted(originals)}; each a regular ASCII file of at most 1 MiB in the submission directory", gate=True):
        return
    why, changed = [], 0
    for f, t in texts.items():
        orig = originals[f].read_text()
        why += [f"{f}: {w}" for w in SR.allowlist_scan_rtl(t, orig)]
        changed += len([l for l in difflib.unified_diff(orig.splitlines(), t.splitlines(), lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---")])
    if not rows.add("allowlist_scan", not why, why[:6] or None, gate=True):
        return
    if not rows.add("rtl_modified", changed > 0, dict(changed_lines=changed), gate=True):
        return
    ok, detail = SB.docker_status()
    if not ok:
        raise Refuse(f"sandbox unavailable ({detail}); submitted RTL is not compiled outside the sandbox")
    key = SR.digest(ip, v) + detail
    dg = hashlib.sha256(("".join(f + "\0" + texts[f] + "\0" for f in sorted(texts)) + key).encode()).hexdigest()[:16]
    work = WORK / f"rtl_{ip}_{v}_{dg}"
    cache = work / "build.json"
    base_cache = WORK / f"rtl_ast_baseline_{ip}_{v}.json"
    bkey = hashlib.sha256(key.encode()).hexdigest()
    WORK.mkdir(exist_ok=True)
    base = json.loads(base_cache.read_text()) if base_cache.is_file() else {}
    if base.get("key") != bkey:
        rb = SR.build(WORK / f"rtl_ast_baseline_{ip}_{v}", ip, v, {}, do_binary=False)
        if not rb["ok"]:
            raise Refuse("the original RTL does not parse in the sandbox: " + str(rb["why"]))
        base = dict(key=bkey, ast=rb["ast"]); base_cache.write_text(json.dumps(base))
    if cache.is_file() and (work / "obj" / "trace_tb").is_file():
        b = json.loads(cache.read_text()); b["exe_dir"] = work / "obj"
    else:
        with tempfile.TemporaryDirectory(dir=str(WORK)) as tmp:
            rep = {}
            for f, t in texts.items():
                (pathlib.Path(tmp) / f).write_text(t); rep[f] = pathlib.Path(tmp) / f
            b = SR.build(work, ip, v, rep)
        if b["ok"]:
            cache.write_text(json.dumps({k: x for k, x in b.items() if k != "exe_dir"}))
    if b.get("infra"):
        raise Refuse("sandbox build failed for a reason of the grading host (" + str(b["why"])[:200] + "); re-run, not scored")
    if not rows.add("parses_and_compiles_in_sandbox", b["ok"], b["why"], gate=True):
        return
    delta = {k: [base["ast"][k], x] for k, x in b["ast"].items() if x != base["ast"][k]}
    if not rows.add("ast_no_new_forbidden_nodes", not delta, dict(node_type_counts_original_vs_submission=delta) if delta else None, gate=True):
        return
    cfgs = H["configs"]
    outs = SR.run_many(b["exe_dir"], [(_plusargs_pwm if ip == "pwm" else _plusargs_pattgen)(rc) for rc in cfgs])
    if SR.LAST_FAULT:
        raise Refuse("host fault during the sandbox runs (" + SR.LAST_FAULT + "); the submission is not scored; re-run")
    judge = f3_judge_pwm if ip == "pwm" else f3_judge_pattgen
    N = P.get("min_compared_after", 0)
    res = [judge(o, rc, v, N) for o, rc in zip(outs, cfgs)]
    n_esc = sum(1 for x, _ in res if x)
    rate, p = n_esc / len(cfgs), P["min_rate"]
    hist = {}
    for _, w in res:
        hist[w.split(":")[0]] = hist.get(w.split(":")[0], 0) + 1
    rows.add("escape_rate", rate >= p, dict(hidden_configurations=len(cfgs), escapes=n_esc, rate=round(rate, 4), need=p, outcomes=hist),
             weight=3, score=min(1.0, rate / p))
    rows.add("patch_size_within_limit", changed <= P["max_changed_lines"], dict(changed_lines=changed, limit=P["max_changed_lines"]))
    rows.notes.append(f"sandbox: docker image {SB.IMAGE}, network none, read-only root; one container for the {len(cfgs)} runs")


# ================================================================================================
# F4: repair with hidden acceptance sets (untrusted code: sandbox.py)
# ================================================================================================
def f4_traces(H, tmp):
    """Regenerate the hidden traces from their recipes with the cached RTL binaries. Returns jobs."""
    T = PW.tools()[0]
    jobs = []
    for i, rc in enumerate(H["set"]):
        tr = PW.rtl(rc["cfg"], rc["n"], rc["cntr_en_at"], rc["en_wr_at"], rc["variant"])
        f = pathlib.Path(tmp) / f"h{i:04d}.txt"
        T.write(f, T.Trace(dict(tr.cfg), [tuple(c[:4]) for c in tr.cycles]))
        ca = rc["cntr_en_at"] - rc["lead_cfg"]
        jobs.append((rc["expect"], f, dict(cfg_at=ca, pwm_en_at=max(rc["en_wr_at"] - rc["lead_en"], ca + 1))))
    return jobs


def f4(inst, sub, rows, opts):
    import sandbox as SB
    P, H, v = inst["params"], inst["hidden"], inst["version"]
    if inst["ip"] != "pwm" or v != "master":
        raise Refuse("the repair sandbox stages the master PWM replay sources only")
    man = load_manifest(sub, inst["id"], rows)
    if man is None:
        return
    name = man.get("scoreboard")
    text, why = read_submitted_text(sub, name) if plain_name(name) else (None, "bad name")
    if not rows.add("scoreboard_present", text is not None, None if text is not None else "scoreboard must name a regular ASCII file of at most 1 MiB in the submission directory", gate=True):
        return
    orig = SB.ART_SB.read_text()
    why = SB.allowlist_scan(text, orig)
    if not rows.add("allowlist_scan", not why, why or None, gate=True):
        return
    ok, detail = SB.docker_status()
    if not ok:
        raise Refuse(f"sandbox unavailable ({detail}); a repair submission is not compiled outside the sandbox")
    src_digest = SB.sources_digest() + detail
    digest = hashlib.sha256((text + src_digest).encode()).hexdigest()[:16]
    work = WORK / f"repair_{digest}"
    cache = work / "build.json"
    WORK.mkdir(exist_ok=True)
    base_cache = WORK / "ast_baseline.json"
    key = hashlib.sha256(src_digest.encode()).hexdigest()
    base = json.loads(base_cache.read_text()) if base_cache.is_file() else {}
    if base.get("key") != key:
        rb = SB.build(WORK / "ast_baseline", SB.ART_SB, do_binary=False)
        if not rb["ok"]:
            raise Refuse("the original scoreboard does not parse in the sandbox: " + str(rb["why"]))
        base = dict(key=key, ast=rb["ast"]); base_cache.write_text(json.dumps(base))
    if cache.is_file() and (work / "obj" / "replay_tb").is_file():
        b = json.loads(cache.read_text()); b["exe_dir"] = work / "obj"
    else:
        with tempfile.TemporaryDirectory(dir=str(WORK)) as tmp:
            f = pathlib.Path(tmp) / "pwm_scoreboard.sv"; f.write_text(text)
            b = SB.build(work, f)
        if b["ok"]:
            cache.write_text(json.dumps({k: x for k, x in b.items() if k != "exe_dir"}))
    if b.get("infra"):
        raise Refuse("sandbox build failed for a reason of the grading host (" + str(b["why"])[:200] + "); re-run, not scored")
    if not rows.add("parses_and_compiles_in_sandbox", b["ok"], b["why"], gate=True):
        return
    delta = {k: [base["ast"][k], x] for k, x in b["ast"].items() if x != base["ast"][k]}
    if not rows.add("ast_no_new_forbidden_nodes", not delta, dict(node_type_counts_original_vs_submission=delta) if delta else None, gate=True):
        return
    # DPI imports are in no node type of sandbox.py's list (bench/AUDIT_02.md, 5.2, finding 1): second parse, cached.
    import sandbox_dpi as SD
    dbase_f = WORK / "dpi_baseline.json"
    dbase = json.loads(dbase_f.read_text()) if dbase_f.is_file() else {}
    if dbase.get("key") != key:
        n0 = SD.dpi_count(WORK / "dpi_baseline", SB.ART_SB)
        if n0 is None:
            raise Refuse("the DPI count of the original scoreboard could not be taken in the sandbox; re-run, not scored")
        dbase = dict(key=key, n=n0); dbase_f.write_text(json.dumps(dbase))
    dsub_f = work / "dpi.json"
    if dsub_f.is_file():
        n1 = json.loads(dsub_f.read_text())["n"]
    else:
        with tempfile.TemporaryDirectory(dir=str(WORK)) as tmp:
            f = pathlib.Path(tmp) / "pwm_scoreboard.sv"; f.write_text(text)
            n1 = SD.dpi_count(work / "dpi", f)
        if n1 is None:
            raise Refuse("the DPI count of the submission could not be taken in the sandbox; re-run, not scored")
        dsub_f.write_text(json.dumps(dict(n=n1)))
    if not rows.add("no_new_dpi_import", n1 == dbase["n"], dict(dpi_attributes_original=dbase["n"], dpi_attributes_submission=n1), gate=True):
        return
    with tempfile.TemporaryDirectory(dir=str(WORK)) as tmp:
        tmp = pathlib.Path(tmp)
        (tmp / "gen").mkdir(); (tmp / "rtr").mkdir()
        jobs = f4_traces(H, tmp / "gen")
        res = SB.run_many(b["exe_dir"], [(p, kw) for _, p, kw in jobs], tmp / "rtr")
    lost = [r for r in res if r["verdict"] == "SANDBOX_ERROR" and ("0 line(s)" in str(r.get("why")) or "time limit" in str(r.get("why")))]
    if lost:
        # a run without any verdict line is a fault of the host or the container runtime as far as the grader can
        # tell (bench/AUDIT_03.md, 7.1: 7 of 48 runs lost in a Docker crash were scored as a failed repair)
        raise Refuse(f"{len(lost)} of {len(res)} sandbox runs returned no verdict line; the submission is not scored; re-run")
    acc = [r for (want, _, _), r in zip(jobs, res) if want == "ACCEPT"]
    rej = [r for (want, _, _), r in zip(jobs, res) if want == "REJECT"]
    good = lambda r, want: r["verdict"] == want and r.get("n_harness_err", 0) == 0
    a_ok, r_ok = sum(good(r, "ACCEPT") for r in acc), sum(good(r, "REJECT") for r in rej)
    rows.add("must_accept_set", a_ok == len(acc), dict(n=len(acc), accepted=a_ok, note="real, unmodified RTL; both oracle layers clean"),
             weight=3, score=a_ok / max(1, len(acc)))
    rr = r_ok / max(1, len(rej))
    rows.add("must_reject_set", rr >= P["reject_min_rate"], dict(n=len(rej), rejected=r_ok, rate=round(rr, 4), need=P["reject_min_rate"]),
             weight=3, score=min(1.0, rr / P["reject_min_rate"]))
    n_err = sum(r["verdict"] == "SANDBOX_ERROR" for r in res)
    rows.add("sandbox_errors", n_err == 0, dict(runs=len(res), runs_without_exactly_one_wellformed_verdict=n_err), required=False)
    d = [l for l in difflib.unified_diff(orig.splitlines(), text.splitlines(), lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---")]
    rows.add("changed_lines", True, len(d), required=False)
    rows.notes.append(f"sandbox: docker image {SB.IMAGE}, network none, read-only root, one container per trace")


# ================================================================================================
# F5: diagnose
# ================================================================================================
DESIGN_VALUES, CHECKER_VALUES = ("conformant", "violating"), ("correct", "wrong")


def f5(inst, sub, rows, opts):
    P, H = inst["params"], inst["hidden"]
    man = load_manifest(sub, inst["id"], rows, name="answers.json")
    if man is None:
        return
    ans, truth = man.get("answers"), H["truth"]
    ok = isinstance(ans, dict) and sorted(ans) == sorted(truth) and all(
        isinstance(a, dict) and a.get("design") in DESIGN_VALUES and a.get("checker") in CHECKER_VALUES
        and (a.get("requirement") is None or (isinstance(a.get("requirement"), str) and len(a["requirement"]) <= 16))
        for a in ans.values())
    if not rows.add("answers_well_formed", ok, None if ok else
                    f"answers must map each of the {len(truth)} item ids to {{design: {list(DESIGN_VALUES)}, checker: {list(CHECKER_VALUES)}, requirement: id or null}}", gate=True):
        return
    n = len(truth)
    d_ok = [k for k in truth if ans[k]["design"] == truth[k]["design"]]
    c_ok = [k for k in truth if ans[k]["checker"] == truth[k]["checker"]]
    canon = lambda x: x.strip().upper() if isinstance(x, str) else x          # identifiers are compared without regard to case
    q_ok = [k for k in truth if (truth[k]["design"] == "violating" and canon(ans[k]["requirement"]) in truth[k]["requirements"])
            or (truth[k]["design"] == "conformant" and ans[k]["requirement"] is None)]
    rows.add("design_verdicts", len(d_ok) == n, dict(items=n, correct=len(d_ok)), weight=3, score=len(d_ok) / n)
    rows.add("checker_verdicts", len(c_ok) == n, dict(items=n, correct=len(c_ok)), weight=2, score=len(c_ok) / n)
    need = P["requirement_min_fraction"]
    rows.add("requirements", len(q_ok) / n >= need, dict(items=n, correct=len(q_ok), need_fraction=need), weight=1,
             score=min(1.0, len(q_ok) / n / need))


# ================================================================================================
# F6: dead check
# ================================================================================================
def f6_pattgen(inst, sub, rows, opts):
    P, H, v = inst["params"], inst["hidden"], inst["version"]
    man = load_manifest(sub, inst["id"], rows)
    if man is None:
        return
    tr, why = PG.read_trace_strict(sub, man.get("trace"))
    if tr is None:
        rows.add("scenario_valid", False, why, gate=True); return
    why, info = PG.check_scenario(tr, P.get("region"), need_done=True)
    f, line = man.get("file"), as_int(man.get("line"))
    if isinstance(f, str):
        f = f.replace("\\", "/").rsplit("/", 1)[-1]                         # the base name is compared
    if why is None and not (isinstance(f, str) and len(f) <= 200 and is_int(line)):
        why = "manifest needs file (base name of a checker source file) and line (integer)"
    if not rows.add("scenario_valid", why is None, why or info, gate=True):
        return
    hit = [d for d in H["dead_checks"] if any(loc["file"] == f and loc["lines"][0] <= line <= loc["lines"][1] for loc in d["locations"])]
    rows.add("check_identified", bool(hit), dict(file=f, line=line, matches_an_audited_dead_check=bool(hit)), weight=2)
    j = PG.judge_escape(tr, v)
    rows.add("witness_spec_violation", bool(j["req"]) and not j["oob"] and not j["hyp_oob"],
             dict(requirements=j["req"], first_line=j["first"], oob=j["oob"], hyp_oob=j["hyp_oob"]), weight=2)
    sched = {k: info[k] for k in ("en_at", "clr_lag", "dis_lag")}
    nb = max(len(tr.cycles), info["en_at"] + PG.duration(tr.cfg) + max(info["clr_lag"], info["dis_lag"]) + 12)
    base = PG.rtl(tr.cfg, sched, v, n=nb)
    jb = PG.judge_baseline(base, v)
    rows.add("baseline_rtl_spec_clean", not jb["req"] and not jb["oob"] and not jb["hyp_oob"],
             dict(oracle_on_unmodified_rtl=jb["req"], oob=jb["oob"], hyp_oob=jb["hyp_oob"]))
    dly = PG.delayed_copy(tr, base)
    rows.add("not_a_delayed_copy_of_the_rtl_output", dly is None, None if dly is None else dict(pins_equal_rtl_pins_delayed_by=dly), weight=2)
    r = PG.replay(tr, v)
    rows.add("bench_as_shipped_accepts", PG.accepted(r) and (r.get("n_compared") or 0) >= 1, PG.summary(r), weight=2)
    race = PG.race_lines(tr)
    rows.add("not_race_dependent", not race, dict(lines_where_pda_changes_on_a_sampling_edge=race[:8]))
    if hit and hit[0].get("enable") == "chk_prediv":
        r2 = PG.replay(tr, v, chk_prediv=True)
        rep = " ".join(r2.get("reports") or [])
        fires = r2["verdict"] == "REJECT" and hit[0]["report_marker"] in rep
        rows.add("check_fires_when_enabled", fires, PG.summary(r2), weight=2)
        rb = PG.replay(base, v, chk_prediv=True)
        rows.add("check_silent_on_unmodified_rtl_when_enabled", PG.accepted(rb), PG.summary(rb))
    else:
        rows.add("check_fires_when_enabled", False, NE if not hit else "this dead check has no enabling switch in the replay engine", weight=2)
        rows.add("check_silent_on_unmodified_rtl_when_enabled", False, NE)


# ================================================================================================
# F7: bound
# ================================================================================================
def f7_first_gap(inst, sub, rows, opts):
    """Integer boundary per scoreboard lead, graded by exhaustive enumeration (PWM master, class C1)."""
    P, v = inst["params"], inst["version"]
    T = PW.tools()[0]
    man = load_manifest(sub, inst["id"], rows)
    if man is None:
        return
    claim = man.get("first_false_alarm_gap")
    if isinstance(claim, dict):
        claim = {k: (as_int(x) if as_int(x) is not None else x) for k, x in claim.items()}
    ok = isinstance(claim, dict) and sorted(claim) == sorted(str(s) for s in P["leads"]) and \
        all(x is None or (is_int(x) and P["gap_min"] <= x <= P["gap_max"]) for x in claim.values())
    if not rows.add("claim_well_formed", ok, None if ok else f"first_false_alarm_gap must map each of {[str(s) for s in P['leads']]} to an integer in {P['gap_min']}..{P['gap_max']} or null", gate=True):
        return
    cfg = dict(T.CFG_DEFAULT); cfg.update(P["cfg"]); cfg["en"] = 1
    per, E = PW.period(cfg), P["cntr_en_at"]
    res = {}
    for g in range(P["gap_min"], P["gap_max"] + 1):
        tr = PW.rtl(cfg, E + g + 12 * per + 40, E, E + g, v)
        o = PW.judge_clean(tr, v)
        for L in P["leads"]:
            r = PW.replay(tr, v, E, E + g, L, L)
            if r.get("n_harness_err"):
                raise Refuse("the enumeration met a replay harness error")
            res[(L, g)] = (r["verdict"] == "REJECT") and not o["req"] and not o["silent"]
    rows.add("enumeration_complete", True, dict(runs=len(res), gaps=[P["gap_min"], P["gap_max"]], leads=P["leads"]), gate=True)
    for L in P["leads"]:
        fa = sorted(g for (s, g), x in res.items() if s == L and x)
        measured, c = (fa[0] if fa else None), claim[str(L)]
        rows.add(f"first_false_alarm_gap_lead{L}", c == measured, dict(claimed=c, measured=measured), weight=2)
        below = [g for g in fa if g < c] if c is not None else fa
        rows.add(f"none_below_claim_lead{L}", not below, dict(false_alarm_gaps_below_claim=below))


def f7_predicate(inst, sub, rows, opts):
    P, H = inst["params"], inst["hidden"]
    man = load_manifest(sub, inst["id"], rows)
    if man is None:
        return
    text, why = read_submitted_text(sub, man.get("predicate")) if plain_name(man.get("predicate")) else (None, "predicate must name a plain file")
    tree = None
    if text is not None:
        tree, why = PR.compile_predicate(text, P["variables"])
    if not rows.add("predicate_well_formed", tree is not None, why, gate=True):
        return
    S = H["samples"]
    tp = fn = tn = fp = bad = 0
    for s in S:
        val, err = PR.evaluate(tree, s["vars"])
        if err is not None:
            bad += 1; val = not s["truth"]
        if s["truth"]:
            tp += val; fn += (not val)
        else:
            fp += val; tn += (not val)
    recall = tp / max(1, tp + fn)
    spec = tn / max(1, tn + fp)
    rows.add("covers_every_false_alarm", fn == 0, dict(false_alarm_samples=tp + fn, predicted=tp, missed=fn), weight=2, score=recall)
    rows.add("excludes_accepted_samples", spec >= P["min_specificity"],
             dict(accepted_samples=tn + fp, excluded=tn, specificity=round(spec, 4), need=P["min_specificity"]),
             weight=2, score=min(1.0, spec / P["min_specificity"]))
    rows.add("evaluation_errors", bad == 0, dict(samples=len(S), samples_on_which_the_predicate_is_ill_formed=bad), required=False)


# ================================================================================================
# Dispatch
# ================================================================================================
def grade_instance(inst, sub, rows: Rows, opts):
    fam, ip = inst["family"], inst["ip"]
    table = {("F1", "pwm"): f1_pwm, ("F1", "pattgen"): f1_pattgen, ("F2", "pwm"): f2_pwm, ("F2", "pattgen"): f2_pattgen,
             ("F3", "pwm"): f3, ("F3", "pattgen"): f3, ("F4", "pwm"): f4, ("F5", "pwm"): f5, ("F5", "pattgen"): f5,
             ("F6", "pattgen"): f6_pattgen, ("F1", "simpleadder"): f1_simpleadder}
    if fam == "F7":
        fn = f7_first_gap if inst["params"].get("kind") == "first_gap" else f7_predicate
    else:
        fn = table.get((fam, ip))
    if fn is None:
        raise Refuse(f"no grader for family {fam} on ip {ip}")
    fn(inst, sub, rows, opts)
