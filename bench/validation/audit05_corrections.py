#!/usr/bin/env python3
"""Regression cases for the corrections of bench/AUDIT_05.md that live in the benchmark (2 and 4; 1 is case c4 of
audit04_corrections.py; 3 and 5 are cases symlinked_submission and grader_environment of bench/runner/trial_tests.py).

  python3 bench/validation/audit05_corrections.py          record: bench/validation/outputs/AUDIT05_CORRECTIONS.json

c2  Every hidden instance builds into a bundle (the bundler used to refuse all 18: their TASK.md equals the stored hidden
    brief), and no bundle holds a hidden file other than that brief.
c4  No setup-only learner beats the prior-only policy on any F5 template, by the F5 setup-leak oracle on fresh draws of this
    tree's generator, and the oracle finds the leaks of the two earlier generators (bench/AUDIT_05.md correction 4,
    bench/AUDIT_05b.md, bench/AUDIT_05c.md: the lag, then inact_pcl with no disable on PATTGEN and the enable lead on PWM master,
    then the pass rate of whole instances). The earlier case here, a lookup table on REJECT items only, missed the last of these.
"""
from __future__ import annotations
import hashlib, json, pathlib, shutil, sys

HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE.parent
sys.path[:0] = [str(BENCH / "graders"), str(BENCH / "gen"), str(BENCH / "runner")]
import bundle as BU   # noqa: E402

RESULTS = []


def check(name, ok, **d):
    RESULTS.append(dict(case=name, ok=bool(ok), **d))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  " + json.dumps(d)[:300]), flush=True)


def c2():
    hid = BENCH / ".hidden"
    out = pathlib.Path.home() / "agent-work/sbb-run/a5-bundles"
    files = sorted((hid / "instances").glob("*.json"))
    check("c2 the hidden split has 18 instances", len(files) == 18, n=len(files))
    for f in files:
        inst = json.loads(f.read_text())
        try:
            BU.build_bundle(inst, out / "b"); built = True
        except Exception as e:                                       # noqa: BLE001
            built, why = False, str(e)[:120]
        if built:
            other = {hashlib.sha256(q.read_bytes()).hexdigest() for q in hid.rglob("*") if q.is_file() and q.name != f"{inst['id']}.md"}
            leak = sum(1 for p in (out / "b").rglob("*") if p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() in other)
        check(f"c2 hidden instance {len(RESULTS)}: bundle built, no other hidden file in it", built and leak == 0, built=built, leaked_files=leak if built else None)
        shutil.rmtree(out, ignore_errors=True)


def c4():
    """The F5 setup-leak oracle (bench/validation/f5_leak, bench/AUDIT_05c.md) on the generator in this tree: its reports must be
    of these templates.py bytes and every F5 template, the repository's generator must show no setup-only learner beating the
    prior-only policy, and both mutant generators (the leaking ones of 2e90318 and 8fc7a57) must show a leak. The reports are
    produced by f5_leak/run_tanuki.sh (simulations of fresh draws; too heavy to run here)."""
    sys.path.insert(0, str(HERE / "f5_leak"))
    import check as LK, templates as TP
    out = HERE / "outputs"
    prov = json.loads((out / "F5_LEAK_provenance.json").read_text())
    sha = hashlib.sha256((BENCH / "gen/templates.py").read_bytes()).hexdigest()
    check("c4 the leak reports are of this tree's bench/gen/templates.py", prov["templates_sha256"] == sha, report=prov["templates_sha256"][:12], tree=sha[:12])
    want = {f"{ip}-{v}-{slug}" for fam, ip, v, slug, _ in TP.templates() if fam == "F5"}
    for g, leak_expected in (("repo", False), ("m2e90318", True), ("m8fc7a57", True)):
        rep = json.loads((out / f"F5_LEAK_{g}.json").read_text())
        check(f"c4 {g}: the report covers every F5 template", set(rep) == want, missing=sorted(want - set(rep)), extra=sorted(set(rep) - want))
        found = LK.leaks(rep)
        check(f"c4 {g}: " + ("a setup-only learner beats chance (the mutant leaks, so the oracle can fail)" if leak_expected
                             else "no setup-only learner beats chance on any F5 template"), bool(found) == leak_expected, leaks=[x[:3] for x in found[:6]])
        if not leak_expected:
            skew = LK.unbalanced(rep)
            check(f"c4 {g}: each verdict's two classes are equally likely, as the generator states", not skew, unbalanced=[x[:3] for x in skew])


def main():
    c2(); c4()
    failed = [r for r in RESULTS if not r["ok"]]
    (HERE / "outputs/AUDIT05_CORRECTIONS.json").write_text(json.dumps(dict(n=len(RESULTS), failed=len(failed), cases=RESULTS), indent=1) + "\n")
    print(f"{len(RESULTS) - len(failed)} of {len(RESULTS)} cases hold")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
