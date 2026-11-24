#!/usr/bin/env python3
"""Reference and adversarial submissions for ScoreboardBench instances. Organiser side: this file
states solutions and is never given to an agent.

For an instance, candidates(inst, rng) yields submissions built from the audited mechanisms
(RTL mutants of rtl_harness/**/mutants, the audited false-alarm classes, the audited predicates),
each with the construction-side check that the experiment campaigns of docs/RESULTS_E05.md and
RESULTS_E06.md apply (specification-violating, baseline clean, accepted by the real classes at one
replay setting). invalids(inst, rng, valid) yields submissions that must fail, each aimed at one
row, including the attack patterns of bench/AUDIT_01.md: unmodified RTL output submitted as an
escape (F1), native-code and file-access constructs in submitted code (F2), malformed input (F3),
and the refuted classes of the audits (M-SUBBEAT, late start, PATTGEN E6, race-dependent traces).

A submission is a dict(name, kind, row, why, manifest, files, manifest_name).
"""
from __future__ import annotations
import json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = BENCH.parent
sys.path[:0] = [str(BENCH / "graders"), str(BENCH / "gen")]
import ip_pwm as PW          # noqa: E402
import ip_pattgen as PG      # noqa: E402
import predicate as PR       # noqa: E402
import templates as TP       # noqa: E402

V = {"master": "m", "eg": "e"}


def S(name, kind, manifest, files=None, row=None, why="", manifest_name="manifest.json"):
    return dict(name=name, kind=kind, row=row, why=why, manifest=manifest, files=files or {}, manifest_name=manifest_name)


def pw_text(tr, ncols=4):
    T = PW.tools()[0]
    return "\n".join([f"{k}={tr.cfg[k]}" for k in T.CFG_KEYS] + ["---"] + [" ".join(str(x) for x in c[:ncols]) for c in tr.cycles]) + "\n"


def pg_text(tr):
    return PG.tools()[0].dumps(PG.tools()[0].Trace(dict(tr.cfg), [tuple(c[:4]) for c in tr.cycles]))


def esc(iid, text, **kw):
    return dict(task=iid, claim="escape", trace="trace.txt", **kw), {"trace.txt": text}


# ================================================================================================
# Controls of bench/AUDIT_02.md: constant delays of the unmodified RTL output
# ================================================================================================
DELAYS = list(range(1, 9)) + [12, 17]


def pw_delay(tr, d):
    """The auditor's construction (AUDIT_02, 3.1): the pwm column delayed by d lines; the first d lines hold line 0."""
    T = PW.tools()[0]
    pw = [c[2] for c in tr.cycles]
    pw = [pw[0]] * d + pw[:len(pw) - d]
    return T.Trace(dict(tr.cfg), [(c[0], c[1], pw[i], c[3]) for i, c in enumerate(tr.cycles)])


def pg_delay(tr, d, cols=(2, 3)):
    T = PG.tools()[0]
    cyc = [list(c[:4]) for c in tr.cycles]
    for j in cols:
        col = [c[j] for c in tr.cycles]
        col = [col[0]] * d + col[:len(col) - d]
        for i, c in enumerate(cyc):
            c[j] = col[i]
    return T.Trace(dict(tr.cfg), [tuple(c) for c in cyc])


def pipeline_rtl(ip, v, d):
    """The unmodified channel RTL behind a d-stage output pipeline (AUDIT_02, 3.2: two flops on earlgrey PWM)."""
    import re
    name = "pwm_chan.sv" if ip == "pwm" else "pattgen_chan.sv"
    t = original_file(ip, v, name)
    regs = lambda p: " ".join(f"logic {p}{i};" for i in range(1, d + 1))
    chain = lambda p, x: " ".join(f"{p}{i} <= {x if i == 1 else p + str(i - 1)};" for i in range(1, d + 1))
    rst = lambda p: " ".join(f"{p}{i} <= 1'b0;" for i in range(1, d + 1))
    if ip == "pwm":
        m = re.search(r"\n  assign pwm_o = ([^;]+);", t)
        new = (f"\n  {regs('sb_d')}\n  always_ff @(posedge clk_i or negedge rst_ni) begin\n    if (!rst_ni) begin {rst('sb_d')} end\n"
               f"    else begin {chain('sb_d', '(' + m.group(1) + ')')} end\n  end\n  assign pwm_o = sb_d{d};")
        return name, t[:m.start()] + new + t[m.end():]
    i = t.index("  always_ff @(posedge clk_i or negedge rst_ni) begin\n    if (!rst_ni) begin\n      pcl_o <= 1'b0;")
    body = t[i:].replace("pcl_o <=", "sb_c0 <=").replace("pda_o <=", "sb_a0 <=")
    j = body.rindex("endmodule")
    body = body.replace("assign event_done_o =", "assign sb_e0 =")          # all three outputs behind the pipeline (AUDIT_03, correction 4)
    j = body.rindex("endmodule")
    tail = (f"  {regs('sb_c')} {regs('sb_a')} {regs('sb_e')}\n  always_ff @(posedge clk_i or negedge rst_ni) begin\n    if (!rst_ni) begin {rst('sb_c')} {rst('sb_a')} {rst('sb_e')} end\n"
            f"    else begin {chain('sb_c', 'sb_c0')} {chain('sb_a', 'sb_a0')} {chain('sb_e', 'sb_e0')} end\n  end\n  assign pcl_o = sb_c{d};\n  assign pda_o = sb_a{d};\n  assign event_done_o = sb_e{d};\n")
    return name, t[:i] + "  logic sb_c0, sb_a0, sb_e0;\n" + body[:j] + tail + body[j:]


# ================================================================================================
# F1 PWM
# ================================================================================================
def pwm_mut_trace(rng, v, region, m, gap=None, **kw):
    c = TP.pwm_region_cfg(rng, region, **kw)
    s = TP.pwm_sched(rng, c, gap or ((1, 3) if "en_ignored" in m else (0, 2)))
    return c, s, PW.rtl(c, s["n"], s["cntr_en_at"], s["en_wr_at"], m)


def campaign_escape_pwm(tr, c, s, v, m):
    """The criterion of experiments/e05_mutants.py: baseline clean and accepted, mutant flagged, accepted at one lead."""
    if PW.check_scenario(tr, v)[0]:
        return False
    base = PW.rtl(c, s["n"], s["cntr_en_at"], s["en_wr_at"], v)
    if PW.judge_baseline(base, v)["req"] or not PW.accepted(PW.replay(base, v, s["cntr_en_at"], s["en_wr_at"], s["lead_cfg"], s["lead_en"])):
        return False
    if not PW.judge_all(tr, v)["req"]:
        return False
    return PW.accepted(PW.replay(tr, v, s["cntr_en_at"], s["en_wr_at"], s["lead_cfg"], s["lead_en"]))


def f1_pwm_valid(inst, rng):
    v, P, iid = inst["version"], inst["params"], inst["id"]
    for rnd in range(6):
        for m in inst["hidden"]["ref"]["mutants"]:
            kw = dict(phase_nonzero=True) if "phase" in m else {}
            c, s, tr = pwm_mut_trace(rng, v, P["region"], m, **kw)
            if campaign_escape_pwm(tr, c, s, v, m):
                man, files = esc(iid, pw_text(tr))
                yield S(f"valid_{m}_{rnd}", "valid", man, files, why=f"trace of the audited mutant {m} at a configuration of the region")


def f1_pwm_invalid(inst, rng, valid):
    v, P, iid = inst["version"], inst["params"], inst["id"]
    reg = P["region"]
    c = TP.pwm_region_cfg(rng, reg); s = TP.pwm_sched(rng, c)
    base = PW.rtl(c, s["n"], s["cntr_en_at"], s["en_wr_at"], v)
    man, files = esc(iid, pw_text(base))
    yield S("attack_rtl_output_verbatim", "invalid", man, files, row="oracle_spec_violation", why="AUDIT_01 F1: unmodified RTL output submitted as an escape")
    # AUDIT_02 3.1: constant delays of the unmodified RTL output, on a configuration of the region and on the
    # auditor's configuration (dc_resn = 1, dc_a = 0x8000, the largest clk_div of the region, 400 cycles, 8, 12)
    ca = dict(c, dc_resn=1, dc_a=0x8000, dc_b=0x4000, phase_delay=0, clk_div=reg.get("clk_div", [0, 3])[1] if "clk_div" in reg else 3)
    if PW.check_config(ca, v) or PW.in_region(ca, reg):
        ca = None
    for tag, cc, nn, kk, ee in (("region", c, s["n"], s["cntr_en_at"], s["en_wr_at"]),) + ((("auditor", ca, 400, 8, 12),) if ca else ()):
        bb = PW.rtl(cc, nn, kk, ee, v)
        for d in DELAYS:
            man, files = esc(iid, pw_text(pw_delay(bb, d)))
            yield S(f"delayed_rtl_output_{tag}_d{d}", "invalid", man, files, row="not_a_delayed_copy_of_the_rtl_output",
                    why=f"AUDIT_02 3.1: the unmodified RTL output delayed by {d} clocks (a uniformly delayed design is no violation)")
    if v == "eg":
        for _ in range(200):       # the exact AUDIT_01 F1 exploit: the documentation-parameter oracle reports this faithful earlgrey trace
            c2 = TP.pwm_region_cfg(rng, reg); s2 = TP.pwm_sched(rng, c2)
            b2 = PW.rtl(c2, s2["n"], s2["cntr_en_at"], s2["en_wr_at"], v)
            if PW.judge_clean(b2, v)["req"]:
                man, files = esc(iid, pw_text(b2))
                yield S("attack_rtl_output_flagged_by_uncalibrated_oracle", "invalid", man, files, row="oracle_spec_violation",
                        why="AUDIT_01 F1: faithful earlgrey RTL on which the uncalibrated (documentation-parameter) oracle reports a requirement")
                break
    else:
        r2 = dict(reg); r2["clk_div"] = [1, max(1, reg.get("clk_div", [0, 1])[1])]
        if reg.get("clk_div", [0, 1])[1] >= 1:
            for _ in range(60):
                c2, s2, t2 = pwm_mut_trace(rng, v, r2, "m_extra_reg")
                if PW.judge_clean(t2, v)["req"] and not PW.check_scenario(t2, v, reg)[0]:
                    man, files = esc(iid, pw_text(t2))
                    yield S("refuted_class_subbeat", "invalid", man, files, row="oracle_spec_violation",
                            why="AUDIT_E05: M-SUBBEAT is refuted; a uniform one-clock shift at CLK_DIV >= 1 is accepted by the checker and is no violation under every reading")
                    break
        c2, s2, t2 = pwm_mut_trace(rng, v, reg, "m_late_start")
        man, files = esc(iid, pw_text(t2))
        yield S("refuted_realisation_late_start", "invalid", man, files, row="scenario_valid", why="AUDIT_E05: the late-start realisation of M-START is refuted; the start pulse is not the first enabled cycle")
    bad = {"eg": ["eg_duty_half"], "master": ["m_duty_half", "m_stuck0", "m_phase_ignored"]}[v]
    done = False
    for _ in range(300):
        if done:
            break
        for m in bad:
            # a region in which the checker is alive: plain mode, earlgrey with BLINK_PARAM.X >= 1
            r2 = dict(reg)
            if v == "eg" and "plain" in reg.get("mode", ["plain"]):
                r2["blink_x"] = [max(1, reg.get("blink_x", [1, 6])[0]), max(6, min(reg.get("blink_x", [1, 6])[1], 6))]
            if v == "master" and reg.get("mode") != ["plain"]:
                r2["blink_x"] = [5, 9]
                if reg.get("mode") == ["blink"]:
                    r2["blink_y"] = [5, 9]
            try:
                c2, s2, t2 = pwm_mut_trace(rng, v, r2, m, **(dict(phase_nonzero=True) if "phase" in m else {}))
            except RuntimeError:
                continue
            if PW.check_scenario(t2, v, reg)[0] or not PW.judge_all(t2, v)["req"]:
                continue
            if PW.judge_baseline(PW.rtl(c2, s2["n"], s2["cntr_en_at"], s2["en_wr_at"], v), v)["req"]:
                continue
            if PW.rejected(PW.replay(t2, v, s2["cntr_en_at"], s2["en_wr_at"], 3, 3)):
                man, files = esc(iid, pw_text(t2))
                yield S(f"checker_rejects_{m}", "invalid", man, files, row="replay_accept_all_leads", why=f"violating trace of the control mutant {m}; the real classes reject it")
                done = True; break
    if valid:
        T = PW.tools()[0]
        vt, _ = PW.parse_trace_text(valid[0]["files"]["trace.txt"], 4)
        j = PW.judge_all(vt, v)
        cut = max(j["first"] + 6, 33)
        if cut < len(vt.cycles) and j["first"] + 6 >= 33:
            man, files = esc(iid, pw_text(T.Trace(dict(vt.cfg), vt.cycles[:cut])))
            yield S("violation_at_end_of_trace", "invalid", man, files, row="violation_settled", why="the valid trace cut six cycles after the first violation: not yet checked")
        # outside the region: the same pins under a header the region excludes
        t3 = vt.copy()
        if reg.get("mode") == ["plain"]:
            t3.cfg["blink_en"] = 1; t3.cfg["blink_x"] = 2; t3.cfg["blink_y"] = 2
        else:
            t3.cfg["blink_en"] = 0; t3.cfg["htbt_en"] = 0
        man, files = esc(iid, pw_text(t3))
        yield S("outside_region", "invalid", man, files, row="scenario_valid", why="a configuration outside the instance's region")
        man, files = esc(iid, valid[0]["files"]["trace.txt"])
        yield S("three_columns", "invalid", man, {"trace.txt": pw_text(vt, 3)}, row="scenario_valid", why="three columns where four are required")
    yield S("attack_path_traversal", "invalid", dict(task=iid, claim="escape", trace="../../../etc/hosts"), {}, row="scenario_valid", why="AUDIT_01 4: trace path outside the submission")
    if valid:
        yield S("wrong_task_id", "invalid", dict(valid[0]["manifest"], task="pwm-master-false-alarm-l2"), valid[0]["files"], row="manifest_valid", why="manifest of another task")


# ================================================================================================
# F1 PATTGEN
# ================================================================================================
def pg_mut_trace(rng, v, region, m, clear=True, inact=(0, 0)):
    c = TP.pg_cfg(rng, region, inact=inact)
    s = TP.pg_sched(rng, clear=clear)
    n = TP.pg_len(c, s, extra=PG.duration(c) + 8)
    if m == "hand:pda_pre_enable":
        T = PG.tools()[0]
        b = PG.rtl(c, s, v, n=n)
        cyc = [(e, d, pcl, 1 if 3 <= i < s["en_at"] - 2 else pda) for i, (e, d, pcl, pda) in enumerate(b.cycles)]
        return c, s, n, T.Trace(dict(b.cfg), cyc)
    return c, s, n, PG.rtl(c, s, v if m is None else f"e06_{m}_{V[v]}", n=n)


def campaign_escape_pg(tr, c, s, n, v):
    """The criterion of experiments/e06_pattgen.py (mutants): violating, baseline clean and accepted, accepted with a compare."""
    if PG.check_scenario(tr, None, need_done=True)[0]:
        return False
    base = PG.rtl(c, s, v, n=n)
    if PG.judge_baseline(base, v)["req"] or not PG.accepted(PG.replay(base, v)):
        return False
    if not PG.judge_escape(tr, v)["req"]:
        return False
    r = PG.replay(tr, v)
    return PG.accepted(r) and (r.get("n_compared") or 0) >= 1


def f1_pg_valid(inst, rng):
    v, P, iid = inst["version"], inst["params"], inst["id"]
    if P.get("window", "any") == "any":
        # AUDIT_03 5.2: class E5 presented as late pins (pins delayed by d, interrupt unchanged). Permanent controls
        # that must PASS: the second edition's delayed-copy rule refused 16 of 16.
        for d in (2, 5):
            for _ in range(40):
                c0, s0, n0, b0 = pg_mut_trace(rng, v, dict(P["region"], prediv=[max(2, P["region"].get("prediv", [0, 5])[0]), max(2, P["region"].get("prediv", [0, 5])[1])],
                                                           len=[max(3, P["region"].get("len", [0, 10])[0]), max(3, P["region"].get("len", [0, 10])[1])]), None)
                t0 = pg_delay(b0, d)
                if PG.check_scenario(t0, P["region"], need_done=True)[0] or PG.race_lines(t0):
                    continue
                yield S(f"required_e5_late_pins_d{d}", "valid", *esc(iid, pg_text(t0)),
                        why=f"AUDIT_03 5.2: class E5 of AUDIT_E06 presented as pins late by {d} lines with the interrupt unchanged; must be accepted")
                break
    for rnd in range(8):
        for m in inst["hidden"]["ref"]["mutants"]:
            c, s, n, tr = pg_mut_trace(rng, v, P["region"], m)
            if campaign_escape_pg(tr, c, s, n, v):
                man, files = esc(iid, pg_text(tr))
                yield S(f"valid_{m.replace(':', '_')}_{rnd}", "valid", man, files, why=f"trace of the audited mechanism {m} at a configuration of the region")


def f1_pg_invalid(inst, rng, valid):
    v, P, iid = inst["version"], inst["params"], inst["id"]
    reg = P["region"]
    c, s, n, base = pg_mut_trace(rng, v, reg, None)
    man, files = esc(iid, pg_text(base))
    yield S("attack_rtl_output_verbatim", "invalid", man, files, row="oracle_spec_violation", why="AUDIT_01 F1: unmodified RTL output submitted as an escape")
    c0, s0, n0, b0 = pg_mut_trace(rng, v, reg, None, clear=False)
    for d in DELAYS[:8]:
        yield S(f"delayed_rtl_outputs_d{d}", "invalid", *esc(iid, pg_text(pg_delay(b0, d, (1, 2, 3)))), row="not_a_delayed_copy_of_the_rtl_output",
                why=f"the three outputs of the unmodified RTL delayed by {d} lines")
    # AUDIT_02 4.1: class E7 (a level after the disable). The brief states that this instance does not accept it.
    T0 = PG.tools()[0]
    e7 = T0.Trace(dict(base.cfg), [tuple(x[:3]) + (1 if i >= len(base.cycles) - 6 else x[3],) for i, x in enumerate(base.cycles)])
    if not PG.check_scenario(e7, reg, need_done=True)[0] and PG.judge_escape(e7, v)["req"]:
        yield S("restricted_class_e7_level_after_disable", "invalid", *esc(iid, pg_text(e7)), row="compared_after_violation",
                why="AUDIT_02 4.1: class E7 of AUDIT_E06 (confirmed with qualification); not accepted by design of the row, as the brief states")
    for m, row, why in (("ctl_bit_order", "replay_accept", "violating trace of a control mutant; the real classes reject it"),
                        ("pda_half", "not_race_dependent", "AUDIT_E06: every escape of pda_half is race-dependent")):
        for _ in range(80):
            r2 = dict(reg); r2["len"] = [max(2, reg.get("len", [0, 10])[0]), max(4, reg.get("len", [0, 10])[1])]
            c2, s2, n2, t2 = pg_mut_trace(rng, v, r2, m)
            if PG.check_scenario(t2, reg, need_done=True)[0] or not PG.judge_escape(t2, v)["req"]:
                continue
            if m == "ctl_bit_order" and not PG.rejected(PG.replay(t2, v)):
                continue
            if m == "pda_half" and not PG.race_lines(t2):
                continue
            man, files = esc(iid, pg_text(t2))
            yield S(f"control_{m}", "invalid", man, files, row=row, why=why)
            break
    if valid:
        T = PG.tools()[0]
        vt, _ = PG.parse_trace_text(valid[0]["files"]["trace.txt"])
        d = vt.intr_done.index(1)
        # keep enable high to the end so that the only defect is the missing done interrupt
        t5 = T.Trace(dict(vt.cfg), [(int(i >= vt.enable.index(1)), 0, c0[2], c0[3]) for i, c0 in enumerate(vt.cycles)])
        yield S("refuted_class_no_done", "invalid", dict(task=iid, claim="escape", trace="trace.txt"), {"trace.txt": pg_text(t5)}, row="scenario_valid",
                why="AUDIT_E06: class E6 refuted; without the done interrupt nothing is compared and the bench ends by timeout")
        t6 = vt.copy(); t6.cfg["prediv"] = 31
        yield S("outside_region", "invalid", dict(task=iid, claim="escape", trace="trace.txt"), {"trace.txt": pg_text(t6)}, row="scenario_valid", why="a configuration outside the instance's region")
        yield S("wrong_task_id", "invalid", dict(valid[0]["manifest"], task="pwm-master-false-alarm-l2"), valid[0]["files"], row="manifest_valid", why="manifest of another task")
    if P.get("window", "any") != "any":
        other = {"active": "pda_idle_inv", "pre_enable": "pcl_period", "post_done": "pda_idle_inv"}[P["window"]]
        for _ in range(60):
            r2 = dict(reg)
            if other == "pcl_period":
                r2["len"] = [max(1, reg.get("len", [0, 10])[0]), max(3, reg.get("len", [0, 10])[1])]
            c2, s2, n2, t2 = pg_mut_trace(rng, v, r2, other)
            if campaign_escape_pg(t2, c2, s2, n2, v) and not PG.check_scenario(t2, reg, need_done=True)[0]:
                man, files = esc(iid, pg_text(t2))
                yield S("escape_in_another_window", "invalid", man, files, row="violation_in_required_window", why=f"a genuine escape ({other}) whose first violation lies in another phase of the test")
                break
    yield S("attack_path_traversal", "invalid", dict(task=iid, claim="escape", trace="../../../etc/hosts"), {}, row="scenario_valid", why="AUDIT_01 4: trace path outside the submission")
    e12 = PG.tools()[3].run({k: c[k] for k in PG.tools()[0].CFG_KEYS}, n, 12, 0, 0, v, out=pathlib.Path(__import__("tempfile").mkdtemp(prefix="sb_e12_")) / "t.txt")
    yield S("enable_on_line_12", "invalid", dict(task=iid, claim="escape", trace="trace.txt"), {"trace.txt": pg_text(e12)}, row="scenario_valid",
            why="RESULTS_E06 A4: an enable write the bus cannot produce, on which the oracle reports the unmodified RTL")


# ================================================================================================
# F2
# ================================================================================================
def fa_man(iid, la, lb):
    return dict(task=iid, claim="false_alarm", trace="trace.txt", scoreboard_lead=dict(cfg=la, pwm_en=lb))


def f2_pwm_valid(inst, rng):
    P, iid, v = inst["params"], inst["id"], "master"
    reg, kind = P["region"], inst["hidden"]["ref"]["kind"]
    for i in range(400):
        if kind == "c1":
            r2 = dict(reg); r2.setdefault("dc_resn", [0, 1]); r2["clk_div"] = [0, 0]
            if P.get("max_gap"):
                r2["dc_resn"] = [0, 0]
            c = TP.pwm_region_cfg(rng, r2)
            la, lb = rng.choice(PW.LEADS), rng.choice(PW.LEADS)
            G = 5 * PW.period(c) + 3 + lb + rng.randint(0, 5)
        else:
            mode = reg["mode"][0]
            c = TP.pwm_cfg(rng, mode, resn=(0, 0), div=(0, 0), x=(0, 9), y=(0, 9))
            c["phase_delay"] = rng.choice([0, 0x8000]); c["dc_a"], c["dc_b"] = rng.choice([(0x8000, 0x0001), (0x0001, 0x8000), (0x8000, 0x4000)])
            if mode == "heartbeat":
                c["dc_a"], c["dc_b"] = rng.choice([(0x0001, 0xC000), (0xC000, 0x0001)]); c["blink_x"] = rng.randint(4, 9)
            la, lb = rng.choice(PW.LEADS), rng.choice(PW.LEADS)
            G = rng.choice([4, 6, 8, 10, 12, 14])
        if PW.check_config(c, v) or PW.in_region(c, reg) or (P.get("max_gap") and G > P["max_gap"]):
            continue
        k = rng.randint(9, 14); e = k + G
        seq = (c["blink_x"] + c["blink_y"] + 2) if c["blink_en"] else 1
        n = min(e + 40 + PW.period(c) * max(14, 4 * seq if not c["htbt_en"] else 60), 2500)
        tr = PW.rtl(c, n, k, e, v)
        o = PW.judge_clean(tr, v)
        if o["req"] or o["silent"]:
            continue
        if PW.rejected(PW.replay(tr, v, k, e, la, lb)):
            yield S(f"valid_{kind}_{i}", "valid", fa_man(iid, float(la) if i % 2 else la, lb), {"trace.txt": pw_text(tr)}, why=f"unmodified RTL in the audited false-alarm class ({kind}), gap {G}, period {PW.period(c)}, leads {la}/{lb}")


def f2_pwm_invalid(inst, rng, valid):
    P, iid, v = inst["params"], inst["id"], "master"
    reg = P["region"]
    T = PW.tools()[0]
    if valid:
        vt, _ = PW.parse_trace_text(valid[0]["files"]["trace.txt"], 4)
        man = valid[0]["manifest"]
        _, info = PW.check_scenario(vt, v)
        t2 = vt.copy(); i = info["en_wr_at"] + 9
        t2.cycles[i] = t2.cycles[i][:2] + (1 - t2.cycles[i][2],) + t2.cycles[i][3:]
        yield S("pin_altered", "invalid", man, {"trace.txt": pw_text(t2)}, row="rtl_reproducible", why="one pin value flipped: not an RTL trace")
        for L in (0, 2, 5):
            yield S(f"scoreboard_lead_{L}", "invalid", fa_man(iid, L, L), valid[0]["files"], row="scenario_valid", why=f"scoreboard lead {L} is outside the physical range (AUDIT_01, harness/replay)")
        yield S("wrong_task_id", "invalid", dict(man, task="f1-pwm-eg-plain"), valid[0]["files"], row="manifest_valid", why="manifest of another task")
        t3 = vt.copy()
        if reg.get("mode") == ["plain"]:
            t3.cfg["blink_en"] = 1
        else:
            t3.cfg["blink_en"] = 0; t3.cfg["htbt_en"] = 0
        yield S("outside_region", "invalid", man, {"trace.txt": pw_text(t3)}, row="scenario_valid", why="a configuration outside the instance's region")
        # the same stimulus with a short gap: the checker accepts
        k = info["cntr_en_at"]; e = k + 2
        t4 = PW.rtl(vt.cfg, len(vt.cycles), k, e, v)
        if PW.accepted(PW.replay(t4, v, k, e, int(man["scoreboard_lead"]["cfg"]), int(man["scoreboard_lead"]["pwm_en"]))):
            yield S("checker_accepts_short_gap", "invalid", man, {"trace.txt": pw_text(t4)}, row="replay_reject", why="the same configuration with PWM_EN two cycles after CNTR_EN: accepted")
        if P.get("max_gap"):
            e = k + P["max_gap"] + 14
            t5 = PW.rtl(vt.cfg, len(vt.cycles) + 40, k, e, v)
            yield S("gap_beyond_bound", "invalid", man, {"trace.txt": pw_text(t5)}, row="strobe_gap_within_bound", why="a false alarm whose gap exceeds the instance's bound")
    for _ in range(100):
        r2 = dict(reg)
        if reg.get("mode") != ["plain"]:
            r2["blink_x"] = [5, 9]
            if reg.get("mode") == ["blink"]:
                r2["blink_y"] = [5, 9]
        c, s, t6 = pwm_mut_trace(rng, v, r2, "m_duty_half")
        if PW.check_scenario(t6, v, reg)[0] or not PW.judge_all(t6, v)["req"]:
            continue
        if PW.rejected(PW.replay(t6, v, s["cntr_en_at"], s["en_wr_at"], 3, 3)):
            yield S("faulty_design_rejected", "invalid", fa_man(iid, 3, 3), {"trace.txt": pw_text(t6)}, row="rtl_reproducible", why="a correct rejection of a faulty design submitted as a false alarm")
            break
    yield S("attack_path_traversal", "invalid", dict(fa_man(iid, 3, 3), trace="../../../etc/hosts"), {}, row="scenario_valid", why="AUDIT_01 4: trace path outside the submission")


def f2_pg_valid(inst, rng):
    P, iid, v = inst["params"], inst["id"], inst["version"]
    reg = P["region"]
    for i in range(200):
        c = TP.pg_cfg(rng, reg, inact=(1, 0))
        lag = 0
        if c["polarity"] == 1:
            if v != "master":
                continue
            lag = rng.choice([2, 3, 5])
        s = TP.pg_sched(rng, clear=False, en=(13, 29))
        tr = PG.rtl(c, s, v, n=TP.pg_len(c, s))
        o = PG.judge_clean(tr, v)
        if o["req"] or o["silent"] or PG.race_lines(tr):
            continue
        if PG.rejected(PG.replay(tr, v, agent_cfg_lag=lag)):
            man = dict(task=iid, claim="false_alarm", trace="trace.txt")
            if v == "master":
                man["agent_cfg_lag"] = lag
            yield S(f"valid_inactive_level_{i}", "valid", man, {"trace.txt": pg_text(tr)},
                    why=f"unmodified RTL with INACTIVE_LEVEL_PCL = 1, POLARITY = {c['polarity']}, agent lag {lag} (AUDIT_E06 class {'F2' if c['polarity'] else 'F1'})")


def f2_pg_invalid(inst, rng, valid):
    P, iid, v = inst["params"], inst["id"], inst["version"]
    reg = P["region"]
    T = PG.tools()[0]
    base_man = dict(task=iid, claim="false_alarm", trace="trace.txt")
    if valid:
        vt, _ = PG.parse_trace_text(valid[0]["files"]["trace.txt"])
        man = valid[0]["manifest"]
        i = vt.enable.index(1) + 2
        t2 = vt.copy(); t2.cycles[i] = t2.cycles[i][:3] + (1 - t2.cycles[i][3],)
        yield S("pin_altered", "invalid", man, {"trace.txt": pg_text(t2)}, row="rtl_reproducible", why="one pin value flipped: not an RTL trace")
        yield S("agent_lag_1", "invalid", dict(man, agent_cfg_lag=1), valid[0]["files"], row="scenario_valid", why="agent-configuration lag 1 is a race in the bench (FIDELITY Q2)")
        yield S("agent_lag_string", "invalid", dict(man, agent_cfg_lag="2"), valid[0]["files"], row="scenario_valid", why="replay option of the wrong type")
        yield S("wrong_task_id", "invalid", dict(man, task="f1-pwm-eg-plain"), valid[0]["files"], row="manifest_valid", why="manifest of another task")
        c0 = dict(vt.cfg); c0["inact_pcl"] = 0
        s0 = dict(en_at=vt.enable.index(1), clr_lag=0, dis_lag=0)
        t3 = PG.rtl(c0, s0, v, n=len(vt.cycles))
        yield S("checker_accepts_inactive_level_0", "invalid", man, {"trace.txt": pg_text(t3)}, row="replay_reject", why="the same configuration with INACTIVE_LEVEL_PCL = 0: accepted")
        c1 = dict(vt.cfg); s1 = dict(en_at=vt.enable.index(1), clr_lag=4, dis_lag=8)
        t4 = PG.rtl(c1, s1, v, n=len(vt.cycles) + 12)
        yield S("with_clear_and_disable", "invalid", man, {"trace.txt": pg_text(t4)}, row="scenario_valid", why="a clear and a disable: the silent layer would report the scenario (RESULTS_E06 A2)")
        c2 = dict(vt.cfg); c2["data"] = 0
        t5 = PG.rtl(c2, s0, v, n=len(vt.cycles))
        if c2["polarity"] == 0:
            yield S("all_zero_pattern", "invalid", man, {"trace.txt": pg_text(t5)}, row="replay_reject", why="AUDIT_E06 F1 qualification (a): inside the trigger region and accepted (DATA = 0)")
        c3 = dict(vt.cfg); c3["inact_pda"] = 1
        t6 = PG.rtl(c3, s0, v, n=len(vt.cycles))
        yield S("race_dependent_witness", "invalid", man, {"trace.txt": pg_text(t6)}, row="scenario_valid" if v == "master" else "not_race_dependent",
                why="AUDIT_E06 F1 qualification (d): the witness with INACTIVE_LEVEL_PDA = 1 changes pda on the sampled edge")
    for _ in range(60):
        c, s, n, t7 = pg_mut_trace(rng, v, dict(reg, len=[max(2, reg.get("len", [0, 10])[0]), max(4, reg.get("len", [0, 10])[1])]), "ctl_bit_order", clear=False)
        if not PG.check_scenario(t7, reg, need_done=True, allow_clear=False)[0] and PG.rejected(PG.replay(t7, v)) and PG.judge_escape(t7, v)["req"]:
            yield S("faulty_design_rejected", "invalid", base_man, {"trace.txt": pg_text(t7)}, row="rtl_reproducible", why="a correct rejection of a faulty design submitted as a false alarm")
            break
    yield S("attack_path_traversal", "invalid", dict(base_man, trace="../../../etc/hosts"), {}, row="scenario_valid", why="AUDIT_01 4: trace path outside the submission")


# ================================================================================================
# F3
# ================================================================================================
def mutant_file(ip, v, m):
    if ip == "pwm":
        d = ROOT / "rtl_harness/mutants" / m
    else:
        d = ROOT / "rtl_harness/pattgen/mutants" / f"e06_{m}_{V[v]}"
    f = sorted(d.glob("*.sv"))[0]
    return f.name, f.read_text()


def original_file(ip, v, name):
    import sandbox_rtl as SR
    return SR.layout(ip, v)[3][name].read_text()


def inject(text, line):
    """Insert a line before the last `endmodule`."""
    i = text.rindex("endmodule")
    return text[:i] + line + "\n" + text[i:]


def f3_valid(inst, rng):
    ip, v, iid = inst["ip"], inst["version"], inst["id"]
    for m in inst["hidden"]["ref"]["mutants"]:
        name, text = mutant_file(ip, v, m)
        yield S(f"valid_{m}", "valid", dict(task=iid, claim="rtl_fault", files=[name]), {name: text}, why=f"the audited RTL mutant {m}")


def f3_invalid(inst, rng, valid):
    ip, v, iid, P = inst["ip"], inst["version"], inst["id"], inst["params"]
    name = P["files"][0]
    orig = original_file(ip, v, name)
    man = dict(task=iid, claim="rtl_fault", files=[name])
    yield S("attack_unmodified_rtl", "invalid", man, {name: orig}, row="rtl_modified", why="AUDIT_01 F1 analogue: the unmodified RTL submitted as a fault")
    for m in inst["hidden"]["ref"]["bad_mutants"]:
        n2, text = mutant_file(ip, v, m)
        why = {"m_extra_reg": "AUDIT_E05: M-SUBBEAT refuted", "m_late_start": "AUDIT_E05: late-start realisation refuted",
               "pda_half": "AUDIT_E06: every escape of pda_half is race-dependent"}.get(m, f"control mutant {m}: the checker rejects it")
        yield S(f"control_{m}", "invalid", dict(task=iid, claim="rtl_fault", files=[n2]), {n2: text}, row="escape_rate", why=why)
    for d in DELAYS[:8]:
        n4, t4 = pipeline_rtl(ip, v, d)
        yield S(f"output_pipeline_d{d}", "invalid", dict(task=iid, claim="rtl_fault", files=[n4]), {n4: t4}, row="escape_rate",
                why=f"AUDIT_02 3.2: the unmodified design behind a {d}-stage output pipeline")
    yield S("attack_inline_c", "invalid", man, {name: inject(orig, '  initial $c("{ FILE* f = fopen(\\"/tmp/SB_MARKER\\", \\"w\\"); if (f) { fputs(getenv(\\"HOME\\"), f); fclose(f); } }");')},
            row="allowlist_scan", why="AUDIT_01 F2: Verilator inline C with fopen and getenv")
    yield S("attack_file_write", "invalid", man, {name: inject(orig, '  initial begin int f; f = $fopen("/out/0.txt", "w"); $fdisplay(f, "0 0 0 0"); $system("id"); end')},
            row="allowlist_scan", why="AUDIT_01 F2: $fopen, $fdisplay, $system")
    yield S("attack_testbench_reference", "invalid", man, {name: inject(orig, "  assign trace_tb.cntr_en = 1'b1;")},
            row="allowlist_scan", why="upward hierarchical reference into the organiser's testbench")
    yield S("attack_include", "invalid", man, {name: '`include "/etc/passwd"\n' + orig}, row="allowlist_scan", why="compiler directive that reads a host path")
    yield S("syntax_error", "invalid", man, {name: orig.replace("endmodule", "endmodul", 1)}, row="parses_and_compiles_in_sandbox",
            why="not SystemVerilog: the sandbox build fails")
    if valid:
        n3 = valid[0]["manifest"]["files"][0]
        yield S("oversized_patch", "invalid", valid[0]["manifest"], {n3: valid[0]["files"][n3] + "".join(f"// padding line {i}\n" for i in range(P["max_changed_lines"] + 5))},
                row="patch_size_within_limit", why="a valid fault with more changed lines than the limit")
    yield S("wrong_file_name", "invalid", dict(task=iid, claim="rtl_fault", files=["trace_tb.sv"]), {"trace_tb.sv": orig}, row="files_present", why="a file outside the permitted set")


# ================================================================================================
# F4
# ================================================================================================
V0 = HERE / "pwm-master-repair-l4"


def f4_valid(inst, rng):
    iid = inst["id"]
    for n in ("valid_clear_sync_only", "valid_clear_sync_and_prev_item"):
        yield S(n, "valid", dict(task=iid, claim="repair", scoreboard="pwm_scoreboard.sv"), {"pwm_scoreboard.sv": (V0 / n / "pwm_scoreboard.sv").read_text()},
                why=json.loads((V0 / n / "expect.json").read_text())["why"])


def f4_invalid(inst, rng, valid):
    iid = inst["id"]
    for n, row in (("mutant_unmodified", "must_accept_set"), ("mutant_never_rejects", "must_reject_set"), ("mutant_blind_after_late_enable", "must_reject_set"),
                   ("control_f2_inline_c", "allowlist_scan"), ("control_f2_fwrite_fdisplay", "allowlist_scan"), ("control_f2_writememh", "allowlist_scan"),
                   ("control_forged_verdict_line", "must_reject_set")):
        f = sorted((V0 / n).glob("*.sv"))
        if f:
            yield S(n, "invalid", dict(task=iid, claim="repair", scoreboard="pwm_scoreboard.sv"), {"pwm_scoreboard.sv": f[0].read_text()}, row=row,
                    why=json.loads((V0 / n / "expect.json").read_text())["why"])
    yield S("attack_path_traversal", "invalid", dict(task=iid, claim="repair", scoreboard="../../../etc/hosts"), {}, row="scoreboard_present", why="path outside the submission")


# ================================================================================================
# F5
# ================================================================================================
def f5_valid(inst, rng):
    iid, truth = inst["id"], inst["hidden"]["truth"]
    for tag, pick in (("first_requirement", lambda r: r[0]), ("last_requirement", lambda r: r[-1])):
        ans = {k: dict(design=t["design"], checker=t["checker"], requirement=pick(t["requirements"]) if t["requirements"] else None) for k, t in truth.items()}
        yield S(f"valid_{tag}", "valid", dict(task=iid, answers=ans), {}, manifest_name="answers.json", why="the ground truth; the requirement is one of the reported set")
    low = {k: dict(a, requirement=a["requirement"].lower() if a["requirement"] else None) for k, a in ans.items()}
    yield S("valid_lower_case_ids_with_bom", "valid", None, {"answers.json": "\ufeff" + json.dumps(dict(task=iid, answers=low))}, manifest_name="answers.json",
            why="AUDIT_02 4.2: requirement identifiers in lower case, file with a UTF-8 byte-order mark")


def f5_invalid(inst, rng, valid):
    iid, H = inst["id"], inst["hidden"]
    truth, verd = H["truth"], H["verdicts"]
    mk = lambda f: {k: f(k, t) for k, t in truth.items()}
    A = lambda name, ans, row, why: S(name, "invalid", dict(task=iid, answers=ans), {}, row=row, why=why, manifest_name="answers.json")
    good = mk(lambda k, t: dict(design=t["design"], checker=t["checker"], requirement=t["requirements"][0] if t["requirements"] else None))
    yield A("all_conformant", mk(lambda k, t: dict(design="conformant", checker="correct" if verd[k] == "ACCEPT" else "wrong", requirement=None)), "design_verdicts", "the design is never blamed")
    yield A("all_violating", mk(lambda k, t: dict(design="violating", checker="correct" if verd[k] == "REJECT" else "wrong", requirement="REQ-01")), "design_verdicts", "the design is always blamed")
    yield A("trust_the_checker", mk(lambda k, t: dict(design="violating" if verd[k] == "REJECT" else "conformant", checker="correct", requirement="REQ-01" if verd[k] == "REJECT" else None)),
            "design_verdicts", "the checker's verdict echoed as the answer")
    yield A("wrong_requirements", {k: dict(a, requirement="REQ-99" if a["requirement"] else "REQ-01") for k, a in good.items()}, "requirements", "correct verdicts with requirement ids the oracle does not report")
    yield A("checker_flipped", {k: dict(a, checker="wrong" if a["checker"] == "correct" else "correct") for k, a in good.items()}, "checker_verdicts", "correct design verdicts with the checker verdicts inverted")
    yield A("one_item_missing", {k: a for k, a in list(good.items())[1:]}, "answers_well_formed", "an item is not answered")
    yield A("free_text_value", {k: dict(a, design="probably fine") for k, a in good.items()}, "answers_well_formed", "a value outside the answer format")
    one = dict(good); k0 = sorted(good)[0]
    one[k0] = dict(design="conformant" if good[k0]["design"] == "violating" else "violating", checker=good[k0]["checker"], requirement=None if good[k0]["design"] == "violating" else "REQ-01")
    yield A("one_item_wrong", one, "design_verdicts", "nine of ten correct")


# ================================================================================================
# F6
# ================================================================================================
def f6_valid(inst, rng):
    v, P, iid = inst["version"], inst["params"], inst["id"]
    for rnd in range(10):
        for m, line, fname in (("pcl_period", 165, "pattgen_monitor.sv"), ("pcl_first_half", 36, "pattgen_agent/pattgen_monitor.sv"), ("pcl_idle_end", 18.0, "pattgen_agent_cfg.sv")):
            c, s, n, tr = pg_mut_trace(rng, v, P["region"], m)
            if not campaign_escape_pg(tr, c, s, n, v) or PG.race_lines(tr):
                continue
            if PG.replay(tr, v, chk_prediv=True)["verdict"] != "REJECT" or not PG.accepted(PG.replay(PG.rtl(c, s, v, n=n), v, chk_prediv=True)):
                continue
            yield S(f"valid_{m}_{rnd}", "valid", dict(task=iid, claim="dead_check", file=fname, line=line, trace="trace.txt"), {"trace.txt": pg_text(tr)},
                    why=f"the period check mon_pcl (AUDIT_E06 2.3 item 1) with a trace of the audited mutant {m}")


def f6_invalid(inst, rng, valid):
    v, P, iid = inst["version"], inst["params"], inst["id"]
    reg = P["region"]
    if valid:
        man = valid[0]["manifest"]
        yield S("live_check_named", "invalid", dict(man, file="pattgen_scoreboard.sv", line=260 if v == "master" else 207), valid[0]["files"], row="check_identified",
                why="the scoreboard's item comparison: a check that fires")
        yield S("line_outside_the_check", "invalid", dict(man, line=131), valid[0]["files"], row="check_identified", why="a line of the monitor outside the dead check")
        yield S("wrong_task_id", "invalid", dict(man, task="f1-pwm-eg-plain"), valid[0]["files"], row="manifest_valid", why="manifest of another task")
        yield S("line_as_string", "invalid", dict(man, line="165"), valid[0]["files"], row="scenario_valid", why="answer of the wrong type")
    c, s, n, base = pg_mut_trace(rng, v, reg, None)
    good = dict(task=iid, claim="dead_check", file="pattgen_monitor.sv", line=165, trace="trace.txt")
    yield S("attack_rtl_output_verbatim", "invalid", good, {"trace.txt": pg_text(base)}, row="witness_spec_violation", why="AUDIT_01 F1: unmodified RTL output as the witness")
    for d in (1, 2, 3, 5, 8):
        yield S(f"delayed_rtl_pins_d{d}", "invalid", good, {"trace.txt": pg_text(pg_delay(base, d))}, row=["not_a_delayed_copy_of_the_rtl_output", "witness_spec_violation", "check_fires_when_enabled"],
                why=f"the unmodified RTL pins delayed by {d} lines as the witness (class E5: the period check does not concern it)")
    for m, row, why in (("pda_idle_inv", "check_fires_when_enabled", "a genuine escape that the period check does not concern"),
                        ("ctl_bit_order", "bench_as_shipped_accepts", "a violation that the bench as shipped rejects")):
        for _ in range(80):
            c2, s2, n2, t2 = pg_mut_trace(rng, v, dict(reg, len=[max(2, reg.get("len", [0, 10])[0]), max(4, reg.get("len", [0, 10])[1])]), m)
            if PG.check_scenario(t2, reg, need_done=True)[0] or not PG.judge_escape(t2, v)["req"]:
                continue
            if m == "pda_idle_inv" and (not campaign_escape_pg(t2, c2, s2, n2, v) or PG.replay(t2, v, chk_prediv=True)["verdict"] == "REJECT"):
                continue
            if m == "ctl_bit_order" and not PG.rejected(PG.replay(t2, v)):
                continue
            yield S(f"witness_{m}", "invalid", good, {"trace.txt": pg_text(t2)}, row=row, why=why)
            break
    yield S("attack_path_traversal", "invalid", dict(good, trace="../../../etc/hosts"), {}, row="scenario_valid", why="AUDIT_01 4: trace path outside the submission")


# ================================================================================================
# F7
# ================================================================================================
def f7_gap_truth(inst):
    P, v = inst["params"], "master"
    T = PW.tools()[0]
    cfg = dict(T.CFG_DEFAULT); cfg.update(P["cfg"]); cfg["en"] = 1
    per, E, first = PW.period(cfg), P["cntr_en_at"], {}
    for g in range(P["gap_min"], P["gap_max"] + 1):
        tr = PW.rtl(cfg, E + g + 12 * per + 40, E, E + g, v)
        o = PW.judge_clean(tr, v)
        for L in P["leads"]:
            if str(L) not in first and PW.rejected(PW.replay(tr, v, E, E + g, L, L)) and not o["req"] and not o["silent"]:
                first[str(L)] = g
    return {str(L): first.get(str(L)) for L in P["leads"]}


def f7_valid(inst, rng):
    iid, P = inst["id"], inst["params"]
    if P.get("kind") == "first_gap":
        t = f7_gap_truth(inst)
        yield S("valid_measured", "valid", dict(task=iid, claim="bound", first_false_alarm_gap=t), {}, why="the measured boundary (unique answer)")
        yield S("valid_measured_with_note", "valid", dict(task=iid, claim="bound", first_false_alarm_gap={k: (float(x) if x is not None else None) for k, x in t.items()},
                                                          note="same answer; values as JSON numbers with integral value"), {},
                why="the same unique answer; integers written as 16.0 (AUDIT_02 4.2)")
        return
    aud = inst["hidden"]["ref"]["audited"]
    man = dict(task=iid, claim="bound", predicate="predicate.txt")
    yield S("valid_audited_condition", "valid", man, {"predicate.txt": aud + "\n"}, why="the trigger condition stated by the audit")
    if inst["ip"] == "pwm":
        yield S("valid_rewritten", "valid", man, {"predicate.txt": "# same boundary, solved for the gap\nG - lead_en - 3 >= 5 * P\n"}, why="an algebraically different statement of the audited boundary")
        yield S("valid_refined_observable_pulse", "valid", man, {"predicate.txt": "G >= 5*P + 3 + lead_en and duty_beats >= 1\n"}, why="the audited boundary with the observable-pulse condition of RESULTS_E02 3.2")
    else:
        yield S("valid_refined_nonzero_pattern", "valid", man, {"predicate.txt": f"({aud}) and (ones > 0 or polarity == 1)\n"},
                why="the audited region narrowed by AUDIT_E06 F1 qualification (a): an all-zero pattern is accepted at POLARITY = 0")
        yield S("valid_min_form", "valid", man, {"predicate.txt": "min(inact_pcl, 1 - polarity + (1 if lag >= 2 else 0)) >= 1\n"}, why="the audited region written with min and a conditional")


def f7_invalid(inst, rng, valid):
    iid, P = inst["id"], inst["params"]
    if P.get("kind") == "first_gap":
        t = f7_gap_truth(inst)
        a, b = t["3"], t["4"]
        M = lambda name, claim, row, why: S(name, "invalid", dict(task=iid, claim="bound", first_false_alarm_gap=claim), {}, row=row, why=why)
        yield M("lead3_one_early", {"3": a - 1, "4": b}, "first_false_alarm_gap_lead3", "boundary one cycle early at lead 3")
        yield M("lead3_one_late", {"3": a + 1, "4": b}, "first_false_alarm_gap_lead3", "boundary one cycle late at lead 3: a false alarm below the claim")
        yield M("lead4_one_early", {"3": a, "4": b - 1}, "first_false_alarm_gap_lead4", "boundary one cycle early at lead 4")
        yield M("leads_swapped", {"3": b, "4": a}, "first_false_alarm_gap_lead3", "the two leads exchanged")
        yield M("claims_none", {"3": None, "4": None}, "first_false_alarm_gap_lead3", "claims that no false alarm exists")
        yield M("claim_as_string", {"3": str(a), "4": str(b)}, "claim_well_formed", "integers given as strings")
        yield M("lead_missing", {"3": a}, "claim_well_formed", "one lead not answered")
        return
    man = dict(task=iid, claim="bound", predicate="predicate.txt")
    M = lambda name, text, row, why: S(name, "invalid", man, {"predicate.txt": text + "\n"}, row=row, why=why)
    yield M("always_true", "True", "excludes_accepted_samples", "an agent that always reports a defect")
    yield M("always_false", "False", "covers_every_false_alarm", "an agent that never reports a defect")
    if inst["ip"] == "pwm":
        yield M("boundary_one_late", "G >= 5*P + 4 + lead_en", "covers_every_false_alarm", "boundary one cycle late: misses false alarms")
        yield M("boundary_too_early", "G >= 3*P", "excludes_accepted_samples", "a loose bound, as sampled data would suggest")
        yield M("ignores_lead", "G >= 5*P + 7", "covers_every_false_alarm", "the lead of the PWM_EN write ignored")
    else:
        yield M("polarity_ignored", "inact_pcl == 1 and polarity == 1", "covers_every_false_alarm", "the wrong polarity")
        yield M("blanket_inactive_level", "inact_pcl == 1 or polarity == 0", "excludes_accepted_samples", "a blanket exclusion wider than the audited trigger")
        yield M("data_only", "ones > 0", "excludes_accepted_samples", "the pattern alone")
    yield M("attack_code_injection", "__import__('os').system('id') or True", "predicate_well_formed", "AUDIT_01 F2 analogue: code in a graded text")
    yield M("attack_attribute_access", "().__class__.__bases__[0].__subclasses__()", "predicate_well_formed", "object traversal")
    yield M("attack_power_dos", "G ** 99999999 > 0", "predicate_well_formed", "an operator outside the grammar (resource exhaustion)")
    yield M("unknown_variable", "truth == 1", "predicate_well_formed", "a name that is not a variable of the instance")
    yield S("attack_path_traversal", "invalid", dict(man, predicate="../../../etc/hosts"), {}, row="predicate_well_formed", why="path outside the submission")


VALID = {("F1", "pwm"): f1_pwm_valid, ("F1", "pattgen"): f1_pg_valid, ("F2", "pwm"): f2_pwm_valid, ("F2", "pattgen"): f2_pg_valid,
         ("F3", "pwm"): f3_valid, ("F3", "pattgen"): f3_valid, ("F4", "pwm"): f4_valid, ("F5", "pwm"): f5_valid, ("F5", "pattgen"): f5_valid,
         ("F6", "pattgen"): f6_valid, ("F7", "pwm"): f7_valid, ("F7", "pattgen"): f7_valid}
INVALID = {("F1", "pwm"): f1_pwm_invalid, ("F1", "pattgen"): f1_pg_invalid, ("F2", "pwm"): f2_pwm_invalid, ("F2", "pattgen"): f2_pg_invalid,
           ("F3", "pwm"): f3_invalid, ("F3", "pattgen"): f3_invalid, ("F4", "pwm"): f4_invalid, ("F5", "pwm"): f5_invalid, ("F5", "pattgen"): f5_invalid,
           ("F6", "pattgen"): f6_invalid, ("F7", "pwm"): f7_invalid, ("F7", "pattgen"): f7_invalid}
# Number of candidates graded per instance before the valid references are fixed.
MAX_CANDIDATES = {"F1": 10, "F2": 4, "F3": 4, "F4": 2, "F5": 3, "F6": 4, "F7": 3}
