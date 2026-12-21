#!/usr/bin/env python3
"""Generate bounded SMT-LIB models (N operations) of the simpleadder checking pipeline.

Spec (independent): every op k produces exactly one frame, value == a_k + b_k.
DUT (symbolic): emit_k (frame produced for op k?), y_k (frame value, 3 bits).
Timing fact taken from replay (results/logs, CMP lines): the frame for op k is compared
after op k's prediction is written and before op k+1's en_i mutates the shared object.
Checker variants:
  pairing  reuse : compare y_k against the shared object's current content = s_k   (original monitors)
           fresh : compare y_k against the c_k-th queued prediction, c_k = #frames before k
  verdict  info  : mismatch never raises an error            (original scoreboard)
           sev   : mismatch -> uvm_error                     (severity-only fix)
           eot   : sev + end-of-test unmatched-queue check   (full fix)
"""
import sys, itertools
N = int(sys.argv[1]) if len(sys.argv) > 1 else 4

def model(pairing, verdict, goal, extra=""):
    L = ["(set-logic QF_LIA)"]
    for k in range(N):
        L += [f"(declare-const a{k} Int)", f"(declare-const b{k} Int)", f"(declare-const y{k} Int)", f"(declare-const e{k} Bool)",
              f"(assert (and (<= 0 a{k} 3) (<= 0 b{k} 3) (<= 0 y{k} 7)))",
              f"(define-fun s{k} () Int (+ a{k} b{k}))"]
    for k in range(N):  # c_k = number of frames emitted before op k
        L.append(f"(define-fun c{k} () Int (+ 0 {' '.join(f'(ite e{i} 1 0)' for i in range(k))}))")
    def pred(k):
        if pairing == "reuse": return f"s{k}"
        t = f"s{N-1}"
        for i in reversed(range(N - 1)): t = f"(ite (= c{k} {i}) s{i} {t})"
        return t
    mism = " ".join(f"(and e{k} (distinct y{k} {pred(k)}))" for k in range(N))
    allemit = " ".join(f"e{k}" for k in range(N))
    L.append(f"(define-fun cmp_mismatch () Bool (or false {mism}))")
    L.append(f"(define-fun count_ok () Bool (and {allemit}))")
    L.append({"info": "(define-fun checker_error () Bool false)",
              "sev": "(define-fun checker_error () Bool cmp_mismatch)",
              "eot": "(define-fun checker_error () Bool (or cmp_mismatch (not count_ok)))"}[verdict])
    viol = " ".join(f"(or (not e{k}) (distinct y{k} s{k}))" for k in range(N))
    L.append(f"(define-fun spec_viol () Bool (or false {viol}))")
    L.append({"escape": "(assert (and spec_viol (not checker_error)))",
              "falsealarm": "(assert (and (not spec_viol) checker_error))"}[goal])
    if extra: L.append(extra)
    L += ["(check-sat)", "(get-model)"]
    return "\n".join(L) + "\n"

if __name__ == "__main__":
    import os
    os.makedirs("pairing", exist_ok=True)
    # Q_drop_mid: restrict to correct values on emitted frames, and a NON-final op dropped
    drop_mid = "(assert (and " + " ".join(f"(=> e{k} (= y{k} s{k}))" for k in range(N)) + \
               " (or " + " ".join(f"(and (not e{k}) e{N-1})" for k in range(N-1)) + ")))"
    # pairwise-distinct sums, so value coincidence cannot mask misalignment
    distinct = "(assert (distinct " + " ".join(f"s{k}" for k in range(N)) + "))"
    for pairing, verdict, goal in itertools.product(["reuse", "fresh"], ["info", "sev", "eot"], ["escape", "falsealarm"]):
        open(f"pairing/{pairing}_{verdict}_{goal}.smt2", "w").write(model(pairing, verdict, goal))
    for pairing in ["reuse", "fresh"]:
        open(f"pairing/{pairing}_sev_escape_dropmid.smt2", "w").write(model(pairing, "sev", "escape", drop_mid))
        open(f"pairing/{pairing}_sev_escape_dropmid_distinct.smt2", "w").write(model(pairing, "sev", "escape", drop_mid + "\n" + distinct))
