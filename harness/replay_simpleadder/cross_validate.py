#!/usr/bin/env python3
"""Model-fidelity check: run every SAT witness against all 6 checker configurations in the real
env, and compare the env's error/no-error verdict with what the SMT checker model predicts."""
import json, subprocess, re, os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = sys.argv[1]
B = f"{ROOT}/build/replay_simpleadder/obj_instr/Vsimpleadder_tb_top"
W = [w for w in json.load(open(f"{OUT}/formal_replay.json")) if w["solver"] == "sat"]
def model_err(ops, emit, ys, pairing, verdict):
    s = [a + b for a, b in ops]; mism = False; c = 0
    for k in range(len(ops)):
        if emit[k]:
            p = s[k] if pairing == "reuse" else s[c]
            mism |= ys[k] != p; c += 1
    return {"info": False, "sev": mism, "eot": mism or not all(emit)}[verdict]
rows, agree = [], 0
for w in W:
    n = len(w["ops"]); drop = sum(1 << k for k in range(n) if not w["emit"][k])
    for pairing, mon in [("reuse", "orig"), ("fresh", "fixed")]:
        for verdict, sb in [("info", "instr"), ("sev", "sev"), ("eot", "fixed")]:
            args = [B, "+UVM_TESTNAME=instr_test", f"+SB={sb}", f"+MON={mon}", "+SEQ=list", "+MUT=8", f"+NOPS={n}", f"+DROP={drop}", "+UVM_NO_RELNOTES"]
            args += [f"+A{k}={a}" for k, (a, b) in enumerate(w["ops"])] + [f"+B{k}={b}" for k, (a, b) in enumerate(w["ops"])]
            args += [f"+Y{k}={w['y'][k]}" for k in range(n) if w["emit"][k]]
            log = subprocess.run(args, capture_output=True, text=True).stdout
            res = dict(re.findall(r"(\w+)=(-?\d+)", [l for l in log.splitlines() if l.startswith("RESULT")][0]))
            env_err = int(res["uvm_error"]) > 0; m = model_err(w["ops"], w["emit"], w["y"], pairing, verdict)
            agree += env_err == m
            rows.append(dict(witness=w["model"], pairing=pairing, verdict=verdict, model_error=m, env_error=env_err, match=env_err == m))
json.dump(rows, open(f"{OUT}/cross_validation.json", "w"), indent=1)
print(f"model/env verdict agreement: {agree}/{len(rows)}")
for r in rows:
    if not r["match"]: print("DISAGREE", r)
for r in rows:
    if r["witness"] == "reuse_sev_escape_dropmid_distinct": print(r)
