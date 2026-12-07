#!/usr/bin/env python3
"""Regression cases for the corrections of bench/AUDIT_05.md that live in the benchmark (2 and 4; 1 is case c4 of
audit04_corrections.py; 3 and 5 are cases symlinked_submission and grader_environment of bench/runner/trial_tests.py).

  python3 bench/validation/audit05_corrections.py          record: bench/validation/outputs/AUDIT05_CORRECTIONS.json

c2  Every hidden instance builds into a bundle (the bundler used to refuse all 18: their TASK.md equals the stored hidden
    brief), and no bundle holds a hidden file other than that brief.
c4  No agent-configuration lag singles out an item kind in an F5 PATTGEN instance: on master every instance has a non-zero
    lag on at least one item that is not a false alarm (the audit found the one lag-2 item to be the false alarm in every
    draw). Hidden instances are read organiser-side; only counts are written.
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
    files = sorted((BENCH / "instances/public").glob("f5-pattgen-master-*.json")) + sorted((BENCH / ".hidden/instances").glob("f5-pattgen-master-*.json"))
    check("c4 four master F5 PATTGEN instances (two public, two hidden)", len(files) == 4, n=len(files))
    for f in files:
        d = json.loads(f.read_text()); H = d["hidden"]
        nz_other = sum(1 for i, rc in H["recipes"].items() if rc.get("agent_cfg_lag", 0) and not (H["truth"][i]["design"] == "conformant" and H["truth"][i]["checker"] == "wrong"))
        check(f"c4 {d['split']} master F5 PATTGEN instance: a non-zero lag on an item that is not a false alarm", nz_other >= 1, items=nz_other)


def main():
    c2(); c4()
    failed = [r for r in RESULTS if not r["ok"]]
    (HERE / "outputs/AUDIT05_CORRECTIONS.json").write_text(json.dumps(dict(n=len(RESULTS), failed=len(failed), cases=RESULTS), indent=1) + "\n")
    print(f"{len(RESULTS) - len(failed)} of {len(RESULTS)} cases hold")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
