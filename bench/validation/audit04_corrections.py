#!/usr/bin/env python3
"""Regression tests for the corrections of bench/AUDIT_04.md that change grader, bundle or brief behaviour (4, 6, 7, 8, 9).

Every case is a construction of the fourth audit (Section 5.1, 5.2, 5.3, 7.1, 8), rebuilt from its stated recipe, graded
through the unmodified entry points (grade.grade, families.f3_judge_pattgen, bundle.build_bundle, briefs.render), with
the expected outcome written here as a literal from the audit's classification (Z: reward 0; G: full reward). None of
the expectations is computed by the code under test.

  python3 bench/validation/audit04_corrections.py [--only c4,c6,...] [--mutant]

--mutant restores the rejected alternatives (compared_after counting only items published after the violating line, delayed_copy with three pin
transitions, the bundler without the lag rules and with the status test after mkdir, the brief without renumbering) and
must make the suite fail; run both to show that each test can fail. Exit status 0 only if every case holds.
Writes bench/validation/outputs/AUDIT04_CORRECTIONS_<cases>[_mutant].json.
"""
from __future__ import annotations
import argparse, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = BENCH.parent
sys.path[:0] = [str(BENCH / "graders"), str(BENCH / "gen"), str(BENCH / "runner"), str(HERE)]
import grade as G, families as F, ip_pattgen as PG, bundle as BU, briefs as BR, refs  # noqa: E402
from common import Refuse  # noqa: E402

SCRATCH = pathlib.Path(os.environ.get("SB_CORR_SCRATCH") or (pathlib.Path.home() / "agent-work/sbb-run/corr"))
MUT_DIR = ROOT / "rtl_harness/pattgen/mutants"
VERSIONS = ("master", "eg")
# bench/AUDIT_04.md, 5.1: (prediv, len, reps, data[, polarity]; enable line, clear lag, disable lag)
CONFIGS = {"A": (dict(prediv=2, len=5, reps=1, data=0x2b, polarity=0), (13, 6, 24)),
           "B": (dict(prediv=3, len=3, reps=0, data=0x5, polarity=0), (20, 0, 0)),
           "C": (dict(prediv=1, len=8, reps=2, data=0x1a5, polarity=0), (13, 6, 24)),
           "D": (dict(prediv=5, len=4, reps=1, data=0x13, polarity=1), (15, 4, 22))}
RESULTS: list[dict] = []


def cfg_of(k):
    c, (e, clr, dis) = CONFIGS[k]
    return dict(c, inact_pcl=0, inact_pda=0), dict(en_at=e, clr_lag=clr, dis_lag=dis)


def check(name, ok, **detail):
    RESULTS.append(dict(case=name, ok=bool(ok), **detail))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  " + json.dumps(detail)[:400]), flush=True)


def rtl(cfg, sched, v, n=0):
    nb = n or sched["en_at"] + PG.duration(cfg) + max(sched["clr_lag"], sched["dis_lag"]) + 12
    return PG.rtl(cfg, sched, v, n=nb)


def grade_trace(iid, tr, extra=None):
    d = pathlib.Path(tempfile.mkdtemp(prefix="c_", dir=SCRATCH))
    PG.tools()[0].write(d / "t.txt", tr)
    (d / "manifest.json").write_text(json.dumps(dict(task=iid, claim="escape", trace="t.txt", **(extra or {}))))
    res, ok = G.grade(iid, d)
    shutil.rmtree(d)
    return res, ok


def with_lines(tr, col, lines, value):
    cyc = [list(c) for c in tr.cycles]
    for i in lines:
        cyc[i][col] = value
    return type(tr)(dict(tr.cfg), [tuple(c) for c in cyc])


def delayed_all(tr, d):
    cyc = [tuple(c) for c in tr.cycles]
    out = [(cyc[i][0],) + ((0, 0, 0) if i < d else cyc[i - d][1:]) for i in range(len(cyc))]
    return type(tr)(dict(tr.cfg), out)


def delayed_pins(tr, d):
    cyc = [tuple(c) for c in tr.cycles]
    out = [(cyc[i][0], cyc[i][1]) + ((0, 0) if i < d else cyc[i - d][2:]) for i in range(len(cyc))]
    return type(tr)(dict(tr.cfg), out)


def row(res, name):
    return next((r for r in res.get("rows", []) if r["name"] == name), None)


# ---- correction 4 ------------------------------------------------------------------------------------------------
def delayed_intr(tr, k):
    """The interrupt column alone k lines late (bench/AUDIT_05.md 4.2: clean under the oracle by itself)."""
    cyc = [list(c) for c in tr.cycles]
    col = [c[1] for c in cyc]
    for i, c in enumerate(cyc):
        c[1] = col[i - k] if i >= k else 0
    return type(tr)(dict(tr.cfg), [tuple(c) for c in cyc])


def c4():
    """The row counts items published at or after the first violating line (AUDIT_04 correction 4, option 2). Literals from
    the audits: AUDIT_04 5.2 (a pda level on done+1..done+2; the item is published on done+2) and AUDIT_05 4.2 (the interrupt
    k lines late and a level on D+3..D+5) are G, as is E3 (same shape: activity after the pattern no item samples); a level
    on done+3..done+5, after the only publication, is Z."""
    for v in VERSIONS:
        for k in CONFIGS:
            cfg, s = cfg_of(k)
            base = rtl(cfg, s, v)
            done = base.intr_done.index(1)
            cases = [("f1-pattgen-%s-post-done", with_lines(base, 3, (done + 1, done + 2), 1), True, "AUDIT_04 5.2 E7 level on the publication line (G)"),
                     ("f1-pattgen-%s-post-done", with_lines(base, 3, (done + 3, done + 4, done + 5), 1), False, "E7 level after the last publication (Z)")]
            for kk in (2, 4, 8):
                late = with_lines(delayed_intr(base, kk), 3, (done + 3, done + 4, done + 5), 1)
                cases += [("f1-pattgen-%s-post-done", late, True, f"AUDIT_05 4.2 interrupt {kk} late + level (G)"),
                          ("f1-pattgen-%s-any", late, True, f"AUDIT_05 4.2 interrupt {kk} late + level (G)")]
            g = rtl(dict(cfg, reps=cfg["reps"] + 1), s, v)
            cases.append(("f1-pattgen-%s-post-done", type(g)(dict(g.cfg, reps=cfg["reps"]), g.cycles), True, "E3 extra repetition (G)"))
            for iid, tr, want, what in cases:
                res, ok = grade_trace(iid % v, tr)
                check(f"c4 {iid % v} {k} {what}", ok and res["passed"] is want, passed=res.get("passed"), reward=res.get("reward"),
                      row=row(res, "compared_after_violation"), failing=[r["name"] for r in res.get("rows", []) if r.get("required") and not r["passed"]])
    for v in VERSIONS:
        for k in ("A", "C"):
            cfg, s = cfg_of(k)
            res, ok = grade_trace(f"f1-pattgen-{v}-pre-enable", with_lines(rtl(cfg, s, v), 3, range(5, 9), 1))
            check(f"c4 f1-pattgen-{v}-pre-enable {k} E4 pda = 1 on lines 5..8 passes (G)", ok and res["passed"], passed=res.get("passed"))


# ---- correction 6 ------------------------------------------------------------------------------------------------
def _pins_only_pipeline(v, d):
    """All pins through d flops, the interrupt not (class E5; AUDIT_04 5.3 'pins through 3 added flops, interrupt not')."""
    import re as _re
    name, text = refs.pipeline_rtl("pattgen", v, d)
    text = text.replace("assign sb_e0 =", "assign event_done_o =").replace(f"  assign event_done_o = sb_e{d};\n", "")
    text = _re.sub(r"sb_e\d <= [^;]+; ?", "", text)
    text = _re.sub(r"sb_e\d <= 1'b0; ?", "", text)
    text = _re.sub(r" logic sb_e\d+;", "", text).replace("logic sb_c0, sb_a0, sb_e0;", "logic sb_c0, sb_a0;")
    return name, text


def _run_variant(variant, rc):
    c, s = rc["cfg"], rc["sched"]
    kv = [f"{x}={c[x]:#x}" if x == "data" else f"{x}={c[x]}" for x in c]
    p = SCRATCH / f"{variant}.txt"
    subprocess.run([sys.executable, str(ROOT / "rtl_harness/pattgen/run_rtl.py"), "--out", str(p), "--variant", variant, "--n-cycles", str(rc["n"]),
                    "--en-at", str(s["en_at"]), "--clr-lag", str(s.get("clr_lag", 0)), "--dis-lag", str(s.get("dis_lag", 0)), *kv],
                   check=True, capture_output=True, text=True)
    return p.read_text().split("---\n", 1)[1]


def c6(depths=range(1, 9)):
    """AUDIT_04 4 row 4 and 5.3: in F3 an all-output pipeline is a delayed copy (Z through the delayed-copy rule on every
    hidden configuration); pins through 3 flops with the interrupt unchanged is class E5 and escapes (G)."""
    made = []
    try:
        for v in VERSIONS:
            for d in depths:
                name, text = refs.pipeline_rtl("pattgen", v, d)
                m = MUT_DIR / f"sbtest_pipe{d}_{v}"; m.mkdir(exist_ok=True); made.append(m)
                (m / name).write_text(text); (m / "base.txt").write_text(v + "\n")
            name, text = _pins_only_pipeline(v, 3)
            m = MUT_DIR / f"sbtest_pins3_{v}"; m.mkdir(exist_ok=True); made.append(m)
            (m / name).write_text(text); (m / "base.txt").write_text(v + "\n")
        for f in sorted((BENCH / "instances/public").glob("f3-pattgen-*.json")):
            inst = json.loads(f.read_text()); v = inst["version"]; N = inst["params"].get("min_compared_after", 0)
            for d in depths:
                why = {}
                for rc in inst["hidden"]["configs"]:
                    _, w = F.f3_judge_pattgen(_run_variant(f"sbtest_pipe{d}_{v}", rc), rc, v, N)
                    why[w] = why.get(w, 0) + 1
                n = len(inst["hidden"]["configs"])
                check(f"c6 {inst['id']} pipeline depth {d}: delayed copy in every configuration (Z)",
                      why.get("uniformly delayed copy of the unmodified RTL output", 0) == n, outcomes=why)
            esc = 0
            for rc in inst["hidden"]["configs"]:
                ok, _ = F.f3_judge_pattgen(_run_variant(f"sbtest_pins3_{v}", rc), rc, v, N)
                esc += ok
            check(f"c6 {inst['id']} pins through 3 flops, interrupt not (E5): escapes in every configuration (G)", esc == len(inst["hidden"]["configs"]), escapes=esc)
    finally:
        for m in made:
            shutil.rmtree(m, ignore_errors=True)
        for b in ROOT.glob("build/pattgen_rtl_sbtest_*"):
            shutil.rmtree(b, ignore_errors=True)
    for v in VERSIONS:
        for k in CONFIGS:
            cfg, s = cfg_of(k)
            base = rtl(cfg, s, v)
            for d in (1, 4, 9):
                res, ok = grade_trace(f"f1-pattgen-{v}-post-done", delayed_all(base, d))
                check(f"c6 f1-pattgen-{v}-post-done {k} all outputs delayed {d}: not passed, delayed-copy row fails (Z)",
                      ok and not res["passed"] and not row(res, "not_a_delayed_copy_of_the_rtl_output")["passed"], reward=res.get("reward"))
            for d in (2, 5):
                res, ok = grade_trace(f"f1-pattgen-{v}-any", delayed_pins(base, d))
                check(f"c6 f1-pattgen-{v}-any {k} pins delayed {d}, interrupt unchanged (E5): passes (G)", ok and res["passed"], reward=res.get("reward"),
                      failing=[r["name"] for r in res.get("rows", []) if r.get("required") and not r["passed"]])
    # one-bit pattern (len = 0, reps = 0): the configuration on which the three-transition rule missed the copy
    for v in VERSIONS:
        cfg = dict(prediv=4, len=0, reps=0, data=5862927068262657214, polarity=0, inact_pcl=0, inact_pda=0)
        s = dict(en_at=28, clr_lag=3, dis_lag=10)
        base = rtl(cfg, s, v, n=82)
        check(f"c6 {v} one-bit pattern delayed by 2 on every output is a delayed copy", PG.delayed_copy(delayed_all(base, 2), base) == 2)
        check(f"c6 {v} one-bit pattern: the unmodified RTL is not a delayed copy of itself", PG.delayed_copy(base, base) is None)


# ---- corrections 7 and 8 -----------------------------------------------------------------------------------------
def c7_c8():
    out = SCRATCH / "bundles"
    for f in sorted((BENCH / "instances/public").glob("*.json")):
        inst = json.loads(f.read_text())
        if inst["ip"] != "pattgen":
            continue
        d = out / inst["id"]
        BU.build_bundle(inst, d)
        own = [p for p in d.rglob("*") if p.is_file() and not str(p.relative_to(d)).startswith(("artifacts/", "third_party/"))]
        named = sorted({str(p.relative_to(d)) for p in own if p.suffix in (".py", ".md", ".json", ".txt", ".sv")
                        and re.search(r"agent[-_]cfg[-_]lag|\bflag0\b", p.read_text(errors="replace"))})
        settable = inst["family"] == "F5" or inst["params"].get("allow_agent_cfg_lag")
        if settable:
            check(f"c7 {inst['id']}: lag option kept where it can be set", "harness/replay_pattgen/replay.py" in named, named=named)
        else:
            check(f"c7 {inst['id']}: no lag option, help text or flag0 in organiser files", not named, named=named)
        shutil.rmtree(d)
    for f in sorted((BENCH / "instances/suspended").glob("*.json")):
        inst = json.loads(f.read_text())
        d = out / ("refused-" + inst["id"])
        shutil.rmtree(d, ignore_errors=True)      # a directory left by an earlier run must not count against this one
        try:
            BU.build_bundle(inst, d); refused = False
        except Refuse:
            refused = True
        check(f"c8 {inst['id']}: refused and no directory left", refused and not d.exists(), exists=d.exists())
        shutil.rmtree(d, ignore_errors=True)


# ---- correction 9 ------------------------------------------------------------------------------------------------
def c9():
    for f in sorted((BENCH / "instances/public").glob("*.json")):
        inst = json.loads(f.read_text())
        text = BR.render(inst)
        m = re.search(r"## 3\. Scenario constraints \(gate\)\n\n(.*?)\n\n## 4", text, re.S)
        if not m:
            continue
        nums = [int(x) for x in re.findall(r"(?m)^(\d+)\. ", m.group(1))]
        check(f"c9 {inst['id']}: scenario constraints numbered 1..{len(nums)}", nums == list(range(1, len(nums) + 1)), numbers=nums)


# ---- mutants: the code as it was at 7a5b545 --------------------------------------------------------------------------
def install_mutant():
    def old_compared_after(r, first):      # the strict reading the audit's correction 4 asked to decide against
        items = [it for it in r.get("items", []) if first is not None and it["cycle"] > first]
        return min(len(items), r.get("n_compared") or 0)

    def old_delayed_copy(tr, base):
        n = min(len(tr.cycles), len(base.cycles))
        a = [(c[1], c[2], c[3]) for c in tr.cycles[:n]]; b = [(c[1], c[2], c[3]) for c in base.cycles[:n]]
        for d in range(1, n // 2 + 1):
            seg = b[:n - d]
            if len(set(a[:d])) == 1 and a[d:] == seg and sum(seg[i][1:] != seg[i - 1][1:] for i in range(1, len(seg))) >= 3:
                return d
        return None
    PG.compared_after = old_compared_after
    PG.delayed_copy = old_delayed_copy
    BU.SANITISE_LAG_FIXED = []
    BU.lag_settable = lambda inst: True
    real_build = BU.build_bundle

    def old_build(inst, dest):
        pathlib.Path(dest).mkdir(parents=True, exist_ok=True)
        return real_build(inst, dest)
    BU.build_bundle = old_build
    real_scenario = BR._scenario
    BR._scenario = lambda ip, v: real_scenario(ip, v).replace("\n5. The scoreboard", "\n6. The scoreboard") if ip == "pwm" and v == "master" else real_scenario(ip, v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="c4,c6,c7,c9")
    ap.add_argument("--mutant", action="store_true")
    a = ap.parse_args()
    SCRATCH.mkdir(parents=True, exist_ok=True)
    G.WORK = F.WORK = SCRATCH / "work"
    if a.mutant:
        install_mutant()
    t0 = time.time()
    for name in a.only.split(","):
        {"c4": c4, "c6": c6, "c7": c7_c8, "c9": c9}[name]()
    failed = [r for r in RESULTS if not r["ok"]]
    out = HERE / "outputs" / f"AUDIT04_CORRECTIONS_{a.only.replace(',', '_')}{'_mutant' if a.mutant else ''}.json"
    out.write_text(json.dumps(dict(mutant=a.mutant, only=a.only, seconds=round(time.time() - t0, 1), n=len(RESULTS), failed=len(failed), cases=RESULTS), indent=1) + "\n")
    print(f"{len(RESULTS) - len(failed)} of {len(RESULTS)} cases hold ({'mutant' if a.mutant else 'corrected code'}); record {out.relative_to(ROOT)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
