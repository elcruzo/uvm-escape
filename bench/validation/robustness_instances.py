#!/usr/bin/env python3
"""Malformed submissions against one public instance of each family and IP. Each must yield the JSON
schema with passed = false, reward 0, exit status 0 or 2, and no traceback.

  python3 bench/validation/robustness_instances.py     -> bench/validation/outputs/ROBUSTNESS_INSTANCES.json
"""
import json, os, pathlib, subprocess, sys, tempfile
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
INST = ["f1-pattgen-master-any", "f1-pattgen-eg-pre-enable", "f2-pwm-master-plain", "f2-pwm-master-blink", "f2-pattgen-eg-any", "f3-pattgen-master-reg",
        "f5-pwm-master-plain", "f5-pattgen-eg-a", "f6-pattgen-master-deadcheck", "f7-pwm-master-gap-p2", "f7-pattgen-eg-pred-inactive"]
deep = "[" * 100000 + "]" * 100000
CASES = {"empty directory": {}, "manifest not JSON": {"manifest.json": "{nope", "answers.json": "{nope"},
         "manifest is a list": {"manifest.json": "[]", "answers.json": "[]"}, "manifest deeply nested": {"manifest.json": deep, "answers.json": deep},
         "manifest fields of wrong types": {"manifest.json": '{"task": "%s", "trace": 5, "files": {"a": 1}, "scoreboard": [], "predicate": null, "file": 7, "line": "x", "first_false_alarm_gap": [], "scoreboard_lead": "3"}',
                                            "answers.json": '{"task": "%s", "answers": 7}'},
         "binary trace": {"manifest.json": '{"task": "%s", "trace": "trace.txt", "files": ["pwm_chan.sv"], "scoreboard": "pwm_scoreboard.sv", "predicate": "trace.txt", "file": "pattgen_monitor.sv", "line": 160, "scoreboard_lead": {"cfg": 3, "pwm_en": 3}}',
                          "trace.txt": b"\x00\xff\xfe" * 500, "pwm_chan.sv": b"\x00\xff" * 100, "pwm_scoreboard.sv": b"\xff" * 50},
         "empty files": {"manifest.json": '{"task": "%s", "trace": "trace.txt", "files": ["pattgen_chan.sv"], "scoreboard": "pwm_scoreboard.sv", "predicate": "trace.txt", "file": "x", "line": 1, "scoreboard_lead": {"cfg": 3, "pwm_en": 3}}',
                         "trace.txt": "", "pattgen_chan.sv": "", "pwm_scoreboard.sv": ""},
         "header only trace": {"manifest.json": '{"task": "%s", "trace": "trace.txt", "predicate": "trace.txt", "file": "pattgen_monitor.sv", "line": 160, "scoreboard_lead": {"cfg": 3, "pwm_en": 3}}', "trace.txt": "clk_div=0\n---\n"}}
out, bad = [], 0
for iid in INST:
    for name, files in CASES.items():
        with tempfile.TemporaryDirectory() as d:
            for f, c in files.items():
                if isinstance(c, bytes):
                    (pathlib.Path(d) / f).write_bytes(c)
                else:
                    (pathlib.Path(d) / f).write_text(c % iid if "%s" in c else c)
            r = subprocess.run([sys.executable, str(ROOT / "bench/graders/grade.py"), iid, d], capture_output=True, text=True, timeout=900)
        try:
            j = json.loads(r.stdout); ok = j["passed"] is False and j["reward"] == 0 and "Traceback" not in r.stdout + r.stderr and r.returncode in (0, 2)
            row = j["rows"][-1]["name"] if j["rows"] else None
        except Exception:
            ok, row = False, None
        bad += not ok
        out.append(dict(instance=iid, case=name, ok=ok, exit=r.returncode, last_row=row))
        print("OK  " if ok else "BAD ", iid, "|", name, "|", r.returncode, row, flush=True)
(HERE / "outputs/ROBUSTNESS_INSTANCES.json").write_text(json.dumps(dict(cases=len(out), failures=bad, results=out), indent=1) + "\n")
print(f"{len(out) - bad} of {len(out)} cases return the JSON schema with passed=false, reward 0 and no traceback")
