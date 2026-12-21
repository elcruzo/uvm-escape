#!/usr/bin/env python3
"""Randomized cross-validation of the E11 SMT pairing model against the real environment
(docs/AUDIT_E11.md, Appendix B; adopted in docs/RESULTS_E11.md revision 2, correction K4).
For M random 4-operation inputs (seed S) and each of the six (pairing, verdict) variants, the
environment's error verdict and pin-oracle verdict are compared with the values Z3 assigns to
checker_error and spec_viol in the model of gen_pairing.py with the inputs fixed.
    harness/replay_simpleadder/build.sh
    python3 harness/formal_simpleadder/random_check.py M S OUT.json
"""
import sys, random, subprocess, re, json
import os
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, R + "/harness/formal_simpleadder")
import gen_pairing as G
G.N = 4
B = R + "/build/replay_simpleadder/obj_instr/Vsimpleadder_tb_top"
rnd = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
M = int(sys.argv[1])
def smt_err(pairing, verdict, ops, emit, ys):
    txt = G.model(pairing, verdict, "escape")
    txt = "\n".join(l for l in txt.splitlines() if not l.startswith("(assert (and spec_viol") and not l.startswith("(get-model"))
    fx = "".join(f"(assert (= a{k} {a}))(assert (= b{k} {b}))(assert (= y{k} {ys[k]}))(assert (= e{k} {'true' if emit[k] else 'false'}))" for k,(a,b) in enumerate(ops))
    txt = txt.replace("(check-sat)", fx + "(check-sat)(get-value (checker_error spec_viol))")
    o = subprocess.run(["z3", "-in"], input=txt, capture_output=True, text=True).stdout
    assert o.startswith("sat"), o
    ce = re.search(r"\(checker_error (\w+)\)", o).group(1) == "true"
    sv = re.search(r"\(spec_viol (\w+)\)", o).group(1) == "true"
    return ce, sv
rows = []; agree = 0; disc = 0; disc_agree = 0
for i in range(M):
    ops = [(rnd.randrange(4), rnd.randrange(4)) for _ in range(4)]
    emit = [rnd.random() < 0.7 for _ in range(4)]
    ys = [(a + b) if rnd.random() < 0.7 else rnd.randrange(8) for a, b in ops]
    drop = sum(1 << k for k in range(4) if not emit[k])
    preds = {}
    for pairing, mon in [("reuse", "orig"), ("fresh", "fixed")]:
        for verdict, sb in [("info", "instr"), ("sev", "sev"), ("eot", "fixed")]:
            args = [B, "+UVM_TESTNAME=instr_test", f"+SB={sb}", f"+MON={mon}", "+SEQ=list", "+MUT=8", "+NOPS=4", f"+DROP={drop}", "+UVM_NO_RELNOTES"]
            args += [f"+A{k}={a}" for k, (a, b) in enumerate(ops)] + [f"+B{k}={b}" for k, (a, b) in enumerate(ops)]
            args += [f"+Y{k}={ys[k]}" for k in range(4) if emit[k]]
            log = subprocess.run(args, capture_output=True, text=True).stdout
            res = dict(re.findall(r"(\w+)=(-?\d+)", [l for l in log.splitlines() if l.startswith("RESULT")][0]))
            env_err = int(res["uvm_error"]) > 0
            m, sv = smt_err(pairing, verdict, ops, emit, ys)
            preds[(pairing, verdict)] = m
            ok = (env_err == m) and (sv == bool(int(res["spec_violation"])))
            agree += ok
            rows.append(dict(i=i, ops=ops, emit=emit, y=ys, pairing=pairing, verdict=verdict, model=m, env=env_err, spec_model=sv, spec_env=int(res["spec_violation"]), ok=ok))
    for v in ["info", "sev", "eot"]:
        if preds[("reuse", v)] != preds[("fresh", v)]:
            disc += 1
            disc_agree += all(r["ok"] for r in rows[-6:] if r["verdict"] == v)
print(f"samples={M} runs={len(rows)} agree(error and spec)={agree} pairing-discriminating (sample,verdict)={disc} of which agree={disc_agree}")
for r in rows:
    if not r["ok"]: print("DISAGREE", r)
json.dump(rows, open(sys.argv[3], "w"))
