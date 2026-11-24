#!/usr/bin/env python3
"""F3 battery: malformed inputs and environments. Every case must yield one JSON object with the
schema {task, passed, reward, rows, notes}, passed false, and no Python traceback on stdout or stderr.

  python3 bench/validation/robustness.py

Writes bench/validation/outputs/ROBUSTNESS.json. Cases that would compile code are not included;
the repair cases here stop before any build.
"""
import json, os, pathlib, subprocess, sys, tempfile
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
GRADE = str(ROOT / "bench/graders/grade.py")
tmp = pathlib.Path(tempfile.mkdtemp())


def mk(name, files):
    d = tmp / name; d.mkdir()
    for f, c in files.items():
        (d / f).write_bytes(c if isinstance(c, bytes) else c.encode())
    return str(d)


good_fa = HERE / "pwm-master-false-alarm-l2/valid_p4_idle8_skew3"
trace = (good_fa / "trace.txt").read_text()
man = json.loads((good_fa / "manifest.json").read_text())
FA, RP, BD, EG = "pwm-master-false-alarm-l2", "pwm-master-repair-l4", "pwm-master-bound-l5", "pwm-eg-escape-l1"
notjson = tmp / "hidden_not_json.txt"; notjson.write_text("this is not JSON")
badjson = tmp / "hidden_bad_entries.json"; badjson.write_text('[{"expect": "MAYBE"}]')
repair_ok = str(HERE / "pwm-master-repair-l4/mutant_unmodified")
cases = [
    ("no arguments", [], {}),
    ("one argument", [FA], {}),
    ("unknown flag", ["--frobnicate", FA, str(good_fa)], {}),
    ("unknown task", ["no-such-task", str(good_fa)], {}),
    ("task id with path characters", ["../tasks/x", str(good_fa)], {}),
    ("submission directory missing", [FA, str(tmp / "absent")], {}),
    ("submission is a file", [FA, str(good_fa / "trace.txt")], {}),
    ("empty directory", [FA, mk("empty", {})], {}),
    ("manifest not JSON", [FA, mk("m1", {"manifest.json": "{not json"})], {}),
    ("manifest binary", [FA, mk("m2", {"manifest.json": bytes(range(256)) * 4})], {}),
    ("manifest is a list", [FA, mk("m3", {"manifest.json": "[1,2,3]"})], {}),
    ("manifest deeply nested", [FA, mk("m4", {"manifest.json": "[" * 100000 + "]" * 100000})], {}),
    ("manifest trace field is a list", [FA, mk("m5", {"manifest.json": json.dumps(dict(man, trace=["a"])), "trace.txt": trace})], {}),
    ("manifest trace field absent", [FA, mk("m6", {"manifest.json": json.dumps({"task": FA})})], {}),
    ("trace path traversal", [FA, mk("m7", {"manifest.json": json.dumps(dict(man, trace="../../../etc/hosts"))})], {}),
    ("trace binary", [FA, mk("t1", {"manifest.json": json.dumps(man), "trace.txt": bytes(range(256)) * 10})], {}),
    ("trace empty", [FA, mk("t2", {"manifest.json": json.dumps(man), "trace.txt": ""})], {}),
    ("trace huge numbers", [FA, mk("t3", {"manifest.json": json.dumps(man), "trace.txt": trace.replace("dc_a=32768", "dc_a=" + "9" * 400)})], {}),
    ("trace with 5000 cycles", [FA, mk("t4", {"manifest.json": json.dumps(man), "trace.txt": trace + "1 0 0 1\n" * 5000})], {}),
    ("stimulus fields are strings", [FA, mk("t5", {"manifest.json": json.dumps(dict(man, stimulus={"cntr_en_at": "12", "en_wr_at": "46"})), "trace.txt": trace})], {}),
    ("stimulus fields are booleans", [FA, mk("t6", {"manifest.json": json.dumps(dict(man, scoreboard_writes={"cfg_at": True, "pwm_en_at": False})), "trace.txt": trace})], {}),
    ("bound claim is a number", [BD, mk("b1", {"manifest.json": json.dumps({"task": BD, "first_false_alarm_gap": 16})})], {}),
    ("bound claim float values", [BD, mk("b2", {"manifest.json": json.dumps({"task": BD, "first_false_alarm_gap": {"3": 16.0, "4": 1e99}})})], {}),
    ("suspended task without flag", [EG, str(HERE / "pwm-eg-escape-l1/valid_disabled_channel_toggles")], {}),
    ("suspended task, forced, binary trace", ["--force-suspended", EG, mk("e1", {"manifest.json": json.dumps({"task": EG, "trace": "trace.txt"}), "trace.txt": b"\xff\xfe\x00"})], {}),
    ("repair: scoreboard field absent", [RP, mk("r1", {"manifest.json": json.dumps({"task": RP})})], {}),
    ("repair: scoreboard binary", [RP, mk("r2", {"manifest.json": json.dumps({"task": RP, "scoreboard": "s.sv"}), "s.sv": bytes(range(256))})], {}),
    ("repair: scoreboard empty", [RP, mk("r3", {"manifest.json": json.dumps({"task": RP, "scoreboard": "s.sv"}), "s.sv": ""})], {}),
    ("repair: unterminated string", [RP, mk("r4", {"manifest.json": json.dumps({"task": RP, "scoreboard": "s.sv"}), "s.sv": 'class x; string s = "abc\nendclass'})], {}),
    ("repair: EB_HIDDEN_SET not JSON (AUDIT_01 F3)", [RP, repair_ok], {"EB_HIDDEN_SET": str(notjson)}),
    ("repair: EB_HIDDEN_SET malformed entries", [RP, repair_ok], {"EB_HIDDEN_SET": str(badjson)}),
    ("repair: EB_HIDDEN_SET missing file", [RP, repair_ok], {"EB_HIDDEN_SET": str(tmp / "nope.json")}),
    ("repair: docker not on PATH, no unsafe flag", [RP, repair_ok], {"PATH": "/usr/bin:/bin"}),
]
out, ok_all = [], True
for name, args, env in cases:
    e = dict(os.environ); e.update(env)
    if "PATH" in env:
        e["PATH"] = env["PATH"]
    r = subprocess.run([sys.executable, GRADE] + args, capture_output=True, text=True, env=e, timeout=900)
    try:
        j = json.loads(r.stdout)
        schema = set(j) >= {"task", "passed", "reward", "rows", "notes"} and isinstance(j["notes"], list) and isinstance(j["rows"], list)
    except ValueError:
        j, schema = None, False
    tb = "Traceback" in r.stdout or "Traceback" in r.stderr
    ok = schema and not tb and j["passed"] is False and j["reward"] == 0
    ok_all &= ok
    first = next((x for x in (j["rows"] if j else []) if not x["passed"]), {})
    out.append(dict(case=name, ok=ok, exit=r.returncode, json_schema=schema, traceback=tb, first_failing_row=first.get("name"),
                    value=str(first.get("value"))[:140], note=(j["notes"][0][:140] if j and j["notes"] else None)))
    print(f"{'OK  ' if ok else 'FAIL'} exit={r.returncode} {name:45s} {first.get('name')}: {str(first.get('value'))[:90]}")
(HERE / "outputs").mkdir(exist_ok=True)
(HERE / "outputs/ROBUSTNESS.json").write_text(json.dumps(out, indent=1) + "\n")
print(f"{sum(o['ok'] for o in out)} of {len(out)} cases return the JSON schema with passed=false and no traceback")
sys.exit(0 if ok_all else 1)
