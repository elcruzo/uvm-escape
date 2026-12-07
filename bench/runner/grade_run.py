#!/usr/bin/env python3
"""Grade runs collected without grading (trial.py --no-grade, on a GPU host) on the organiser's machine, with the same grader
call trial.py makes, and update each run's record.

  grade_run.py RUN_DIR [RUN_DIR ...]
"""
import hashlib
import json
import pathlib
import sys

import trial


def main(dirs):
    rc = 0
    for d in map(pathlib.Path, dirs):
        rec = json.loads((d / "record.json").read_text())
        if rec.get("status") != "ungraded":
            print(f"{d.name}: status {rec.get('status')}, not graded here"); continue
        if hashlib.sha256((d / "transcript.jsonl").read_bytes()).hexdigest() != rec.get("transcript_sha256"):
            print(f"{d.name}: transcript differs from the one recorded; refused"); rc = 2; continue
        trial.grade_into(rec, d)
        rec["graded_on"] = "organiser's machine (grade_run.py)"
        (d / "record.json").write_text(json.dumps(rec, indent=1, default=str) + "\n")
        print(json.dumps({k: rec.get(k) for k in ("run_id", "status", "passed", "reward", "exclusion")}))
        rc = rc or (0 if rec["status"] == "completed" else 2)
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
