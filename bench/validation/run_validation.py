#!/usr/bin/env python3
"""Run the grader on every validation submission and measure the grader itself.

  python3 bench/validation/run_validation.py [--only <task-id>] [--skip-repair]

For each bench/validation/<task-id>/<name>/ (with expect.json) runs bench/graders/grade.py, stores the
JSON in bench/validation/outputs/<task-id>__<name>.json, and prints one line. Suspended tasks are
first graded without a flag (must be refused) and then with --force-suspended (organiser control run).

Self-audit figures printed at the end and written to outputs/SELF_AUDIT.json, per task:
  false rejects      valid submissions the grader failed / valid submissions
  mutation kill      mutants the grader failed / mutants; and those failed on the targeted row
  controls           AUDIT_01 negative controls that failed / controls
Exit status 0 only if every valid submission passes and every other submission fails.
"""
import json, pathlib, subprocess, sys, time
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "bench/graders"))
import grade as G  # noqa: E402
OUT = HERE / "outputs"; OUT.mkdir(exist_ok=True)
only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
skip_repair = "--skip-repair" in sys.argv


def run(task, d, *flags):
    t0 = time.time()
    r = subprocess.run([sys.executable, str(ROOT / "bench/graders/grade.py"), *flags, task, str(d)], capture_output=True, text=True)
    try:
        return json.loads(r.stdout), r.returncode, time.time() - t0, r.stderr
    except ValueError:
        return None, r.returncode, time.time() - t0, r.stderr


stats, ok_all = {}, True
print(f"{'task':27s} {'submission':40s} {'kind':8s} {'passed':6s} {'reward':6s} {'secs':>6s}  failing rows (target row marked *)")
for d in sorted(p.parent for p in HERE.glob("*/*/expect.json")):
    task, name = d.parent.name, d.name
    if (only and task != only) or (skip_repair and "repair" in task):
        continue
    exp = json.loads((d / "expect.json").read_text())
    st = stats.setdefault(task, dict(suspended=False, valid=0, valid_passed=0, mutant=0, mutant_killed=0, mutant_killed_on_target=0,
                                     control=0, control_failed=0, bad=0, bad_failed=0, refused_without_flag=None))
    flags = []
    if G.load_task(task).get("status") == "suspended":
        st["suspended"] = True
        j0, rc0, _, _ = run(task, d)
        refused = bool(j0) and rc0 == 2 and not j0["passed"] and j0["rows"][0]["name"] == "task_active"
        st["refused_without_flag"] = refused if st["refused_without_flag"] is None else (st["refused_without_flag"] and refused)
        ok_all &= refused
        flags = ["--force-suspended"]
    j, rc, dt, err = run(task, d, *flags)
    if j is None or "Traceback" in err:
        print(f"{task:27s} {name:40s} NO JSON / TRACEBACK rc={rc}: {err[-200:]}"); ok_all = False; continue
    (OUT / f"{task}__{name}.json").write_text(json.dumps(j, indent=1) + "\n")
    failing = [x["name"] for x in j["rows"] if x["required"] and not x["passed"]]
    kind = exp["kind"]
    st[kind] += 1
    if kind == "valid":
        st["valid_passed"] += j["passed"]
    else:
        st[{"mutant": "mutant_killed", "control": "control_failed", "bad": "bad_failed"}[kind]] += (not j["passed"])
        if kind == "mutant" and exp["target_row"] in failing:
            st["mutant_killed_on_target"] += 1
    good = j["passed"] == exp["expect_pass"]
    ok_all &= good
    shown = ", ".join(("*" + f) if f == exp.get("target_row") else f for f in failing) or "-"
    print(f"{task:27s} {name:40s} {kind:8s} {str(j['passed']):6s} {j['reward']:<6} {dt:6.1f}  {shown}{'' if good else '   <-- UNEXPECTED'}")
print()
print(f"{'task':27s} {'state':10s} {'false rejects':14s} {'mutants killed':15s} {'on target row':14s} {'controls failed':15s}")
for task, s in stats.items():
    print(f"{task:27s} {'SUSPENDED' if s['suspended'] else 'active':10s} {s['valid'] - s['valid_passed']}/{s['valid']:<12} "
          f"{s['mutant_killed'] + s['bad_failed']}/{s['mutant'] + s['bad']:<13} {s['mutant_killed_on_target']}/{s['mutant']:<12} {s['control_failed']}/{s['control']}"
          + ("" if s["refused_without_flag"] is None else f"   refused without --force-suspended: {s['refused_without_flag']}"))
prev = json.loads((OUT / "SELF_AUDIT.json").read_text()) if (OUT / "SELF_AUDIT.json").exists() else {}
prev.update(stats)
(OUT / "SELF_AUDIT.json").write_text(json.dumps(prev, indent=1) + "\n")
print("ALL EXPECTATIONS HOLD" if ok_all else "SOME EXPECTATIONS FAILED")
sys.exit(0 if ok_all else 1)
