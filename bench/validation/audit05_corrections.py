#!/usr/bin/env python3
"""Regression cases for the corrections of bench/AUDIT_05.md that live in the benchmark (2 and 4; 1 is case c4 of
audit04_corrections.py; 3 and 5 are cases symlinked_submission and grader_environment of bench/runner/trial_tests.py).

  python3 bench/validation/audit05_corrections.py          record: bench/validation/outputs/AUDIT05_CORRECTIONS.json

c2  Every hidden instance builds into a bundle (the bundler used to refuse all 18: their TASK.md equals the stored hidden
    brief), and no bundle holds a hidden file other than that brief.
c4  No setup-only learner beats chance (check.py's exact laws) on any F5 template, and the generator's classes are fair coins
    given the verdict (balance, composition, independence), by the F5 setup-leak oracle on fresh draws of this tree's generator;
    the oracle finds the leaks of the two earlier generators (bench/AUDIT_05.md correction 4, bench/AUDIT_05b.md,
    bench/AUDIT_05c.md: the lag, then inact_pcl with no disable on PATTGEN and the enable lead on PWM master, then the pass rate
    of whole instances). The reports must be of this tree's generator and oracle code, of the mutants' commits, of the image
    recorded for tanuki, with every template drawn as often as the provenance says (bench/AUDIT_05d.md corrections 2 and 5).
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
    """The F5 setup-leak oracle's receipts (bench/validation/f5_leak, produced by its run_tanuki.sh: simulations of fresh draws,
    too heavy to run here), judged by its check.py and bound to what they were made from."""
    import subprocess
    sys.path.insert(0, str(HERE / "f5_leak"))
    import check as LK, templates as TP
    out = HERE / "outputs"
    prov = json.loads((out / "F5_LEAK_provenance.json").read_text())
    _c4_provenance(prov, subprocess)
    want = {f"{ip}-{v}-{slug}" for fam, ip, v, slug, _ in TP.templates() if fam == "F5"}
    for g, leak_expected in (("repo", False), ("m2e90318", True), ("m8fc7a57", True)):
        rep = json.loads((out / f"F5_LEAK_{g}.json").read_text())
        check(f"c4 {g}: the report covers every F5 template", set(rep) == want, missing=sorted(want - set(rep)), extra=sorted(set(rep) - want))
        counts = {t: (r["n_draws"], r["test_draws"]) for t, r in rep.items()}
        check(f"c4 {g}: every template has {prov['draws']} draws, {prov['draws'] - 200} of them tested",
              all(c == (prov["draws"], prov["draws"] - 200) for c in counts.values()), counts=counts)
        found, skew = LK.judgement(rep)
        check(f"c4 {g}: " + ("a setup-only learner beats chance (the mutant leaks, so the oracle can fail)" if leak_expected
                             else "no setup-only learner beats chance on any F5 template"), bool(found) == leak_expected, leaks=[x[:3] for x in found[:6]])
        if not leak_expected:
            check(f"c4 {g}: the classes are fair coins given the verdict (balance, composition, independence)", not skew, rejected=[x[:3] for x in skew])


def _c4_provenance(prov, subprocess):
    """The receipts' code is this tree's, the mutants' templates are their commits', the image is the one recorded for tanuki."""
    # the oracles decide every item's class, so a receipt made with another oracle is stale
    files = {"bench/gen/templates.py": BENCH / "gen/templates.py", "spec_pattgen/pattgen_spec_model.py": BENCH.parent / "spec_pattgen/pattgen_spec_model.py",
             "spec/pwm_spec_model.py": BENCH.parent / "spec/pwm_spec_model.py",
             **{f"bench/validation/f5_leak/{n}.py": HERE / "f5_leak" / f"{n}.py" for n in ("feats", "gen", "leak", "check", "build_sims")}}
    for key, path in files.items():
        tree = hashlib.sha256(path.read_bytes()).hexdigest()
        check(f"c4 the receipts ran this tree's {key}", prov["sha256"].get(key) == tree, receipt=str(prov["sha256"].get(key))[:12], tree=tree[:12])
    for g, commit in prov["mutants"].items():
        src = subprocess.run(["git", "-C", str(BENCH.parent), "show", f"{commit}:bench/gen/templates.py"], capture_output=True, check=True).stdout
        key = f"mutant_templates_{commit}.py"
        check(f"c4 mutant {g} ran templates.py of {commit}", prov["sha256"].get(key) == hashlib.sha256(src).hexdigest(), receipt=str(prov["sha256"].get(key))[:12])
    image = json.loads((BENCH / "runner/hosts.json").read_text())["tanuki"]["image_id"]
    check("c4 the receipts ran tanuki's recorded sandbox image", prov["image"].removeprefix("sha256:") == image, receipt=prov["image"][:19], recorded=image[:12])

def main():
    c2(); c4()
    failed = [r for r in RESULTS if not r["ok"]]
    (HERE / "outputs/AUDIT05_CORRECTIONS.json").write_text(json.dumps(dict(n=len(RESULTS), failed=len(failed), cases=RESULTS), indent=1) + "\n")
    print(f"{len(RESULTS) - len(failed)} of {len(RESULTS)} cases hold")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
