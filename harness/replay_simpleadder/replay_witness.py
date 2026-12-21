#!/usr/bin/env python3
"""Solve each formal/pairing/*.smt2, and replay every SAT witness through the real UVM env
(original classes + chosen variant), checking that the original-environment verdict
matches the model's prediction (spec violated, no UVM error)."""
import subprocess, re, json, glob, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = sys.argv[1]
os.makedirs(f"{OUT}/witnesses", exist_ok=True)
B = f"{ROOT}/build/replay_simpleadder/obj_instr/Vsimpleadder_tb_top"
out = []
for f in sorted(glob.glob(f"{ROOT}/build/formal_simpleadder/pairing/*.smt2")):
    name = os.path.basename(f)[:-5]
    z = subprocess.run(["z3", "-T:60", f], capture_output=True, text=True).stdout
    status = z.split()[0]
    rec = {"model": name, "solver": status}
    if status == "sat":
        vals = dict(re.findall(r"define-fun (\w+) \(\) \w+\s+(\w+)\)", z))
        n = sum(1 for k in vals if re.fullmatch(r"a\d+", k))
        ops = [(int(vals[f"a{k}"]), int(vals[f"b{k}"])) for k in range(n)]
        emit = [vals[f"e{k}"] == "true" for k in range(n)]
        ys = [int(vals[f"y{k}"]) for k in range(n)]
        drop = sum(1 << k for k in range(n) if not emit[k])
        pairing, verdict = name.split("_")[:2]
        sb = {"info": "instr", "sev": "sev", "eot": "fixed"}[verdict]
        mon = {"reuse": "orig", "fresh": "fixed"}[pairing]
        args = [B, "+UVM_TESTNAME=instr_test", f"+SB={sb}", f"+MON={mon}", "+SEQ=list", "+MUT=8",
                f"+NOPS={n}", f"+DROP={drop}", "+UVM_NO_RELNOTES"]
        args += [f"+A{k}={a}" for k, (a, b) in enumerate(ops)] + [f"+B{k}={b}" for k, (a, b) in enumerate(ops)]
        args += [f"+Y{k}={ys[k]}" for k in range(n) if emit[k]]
        log = subprocess.run(args, capture_output=True, text=True).stdout
        open(f"{OUT}/witnesses/{name}.log", "w").write(" ".join(args[1:]) + "\n" + log)
        res = dict(re.findall(r"(\w+)=(-?\d+)", [l for l in log.splitlines() if l.startswith("RESULT")][0]))
        rec.update(ops=ops, emit=emit, y=ys, sb=sb, mon=mon,
                   uvm_error=int(res["uvm_error"]), compares=int(res["compares"]),
                   spec_violation=int(res["spec_violation"]), test_passes=int(res["test_passes"]))
        rec["replay"] = "CONFIRMED" if (rec["test_passes"] == 1 and rec["spec_violation"] == 1) else "NOT_REPRODUCED"
    out.append(rec)
    print(f"{name:42s} {status:6s} {rec.get('replay','-'):15s} {('ops=%s emit=%s y=%s' % (rec['ops'], ''.join('1' if e else '0' for e in rec['emit']), rec['y'])) if status=='sat' else ''}")
json.dump(out, open(f"{OUT}/formal_replay.json", "w"), indent=1)
