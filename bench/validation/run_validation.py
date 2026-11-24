#!/usr/bin/env python3
"""Run the grader on every validation submission and record the outcome.

  python3 bench/validation/run_validation.py

For each bench/validation/<task-id>/<name>/ runs `bench/graders/grade.py <task-id> <dir>`, stores the
JSON in bench/validation/outputs/<task-id>__<name>.json, and prints one summary line. A submission
named good* is expected to pass; one named bad* is expected to fail. Exit status 0 only if every
expectation holds.
"""
import json, pathlib, subprocess, sys, time
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "outputs"; OUT.mkdir(exist_ok=True)
ok_all = True
print(f"{'task':28s} {'submission':24s} {'expect':6s} {'passed':6s} {'reward':6s} {'secs':>6s}  failing required rows")
for d in sorted(p for p in HERE.glob("*/*") if p.is_dir() and p.parent.name != "outputs"):
    task, name = d.parent.name, d.name
    t0 = time.time()
    r = subprocess.run([sys.executable, str(ROOT / "bench/graders/grade.py"), task, str(d)], capture_output=True, text=True)
    dt = time.time() - t0
    if r.returncode != 0:
        print(f"{task:28s} {name:24s} GRADER ERROR rc={r.returncode}: {r.stderr[-300:]}"); ok_all = False; continue
    j = json.loads(r.stdout)
    (OUT / f"{task}__{name}.json").write_text(json.dumps(j, indent=1) + "\n")
    expect = name.startswith("good")
    ok = j["passed"] == expect
    ok_all &= ok
    failing = [x["name"] for x in j["rows"] if x["required"] and not x["passed"]]
    print(f"{task:28s} {name:24s} {'pass' if expect else 'fail':6s} {str(j['passed']):6s} {j['reward']:<6} {dt:6.1f}  {', '.join(failing) or '-'}{'' if ok else '   <-- UNEXPECTED'}")
print("ALL EXPECTATIONS HOLD" if ok_all else "SOME EXPECTATIONS FAILED")
sys.exit(0 if ok_all else 1)
