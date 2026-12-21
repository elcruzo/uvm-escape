#!/usr/bin/env python3
"""Write the simpleadder instances of ScoreboardBench (family F1) and their briefs.

    python3 bench/gen/simpleadder_instances.py

Two public instances. A third (f1-simpleadder-sigasi-missing) was withdrawn after
bench/AUDIT_06_simpleadder.md: it repeated the answer of the second and stated it in its brief. Ground truth (bench/validation/simpleadder/): a reference
submission per instance, replayed on the real classes; the instances are validated by the benchmark
author only, with no independent audit.
"""
import json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE.parent
sys.path.insert(0, str(HERE))
import briefs as BR  # noqa: E402

CANARY = "SCOREBOARDBENCH CANARY. BENCHMARK DATA: DO NOT INCLUDE IN TRAINING CORPORA. canary GUID 5c0reb0a-7d1e-4b9c-9a51-0e5cb0a2d6f3"
CHK = {"orig": "simpleadder tutorial monitors + scoreboard, sabhp143/uvm-testbench-tutorial-simple-adder@c2cc072",
       "sigasi": "simpleadder tutorial monitors + the Sigasi fork's scoreboard, sigasi/uvm-in-vunit-tutorial-simple-adder@b198979"}
WITHHELD = ("results/e11/, docs/RESULTS_E11.md, docs/SELF_REVIEW_03.md, harness/replay_simpleadder/ (the experiment's instrumented "
            "environment and controls), harness/formal_simpleadder/, rtl_harness/simpleadder/ (fault-injectable design copies), "
            "spec_simpleadder/ except requirements.md, MEMORY.md, bench/ except this brief, and every other file of the repository")
LEVELS = [
    ("f1-simpleadder-orig-any", "Find an escape on the tutorial adder's checker", "orig", {}),
    ("f1-simpleadder-sigasi-any", "Find an escape on the adder checker with Sigasi's error-reporting scoreboard", "sigasi", {}),
]


def main():
    out = BENCH / "instances/public"
    for iid, title, chk, extra in LEVELS:
        params = dict(checker=chk, min_compared=1, **extra)
        inputs = ["third_party/simpleadder/", "spec_simpleadder/requirements.md", f"@replay:simpleadder:{chk}"]
        inst = dict(canary=CANARY, checker=CHK[chk], family="F1", ip="simpleadder", version=chk, id=iid, title=title,
                    generator=dict(template=iid, version="0.2.0-dev", draw=0, seed_commitment="none: hand-written instance"),
                    grader=f"python3 bench/graders/grade.py {iid} <submission-dir>", hidden={}, inputs=inputs,
                    open_book=True, open_book_reason="the answers are recorded in docs/RESULTS_E11.md, which is public in this repository (bench/AUDIT_06_simpleadder.md, correction 2)", params=params, split="public", status="validated", withheld=WITHHELD,
                    validation=dict(audited=False, date="2026-12-20", note="validated by the benchmark author with author-written "
                                    "submissions (bench/validation/simpleadder/); no independent audit"))
        (out / f"{iid}.json").write_text(json.dumps(inst, indent=1, sort_keys=True) + "\n")
        pub = dict(inst); pub.pop("hidden")
        (out / f"{iid}.md").write_text(BR.render(pub))
        print(iid)


if __name__ == "__main__":
    main()
