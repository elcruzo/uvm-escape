#!/usr/bin/env python3
"""Run one or more ScoreboardBench-style cases on the real uvm_syoscb classes and grade them.

A case is a JSON object:
  {"name": str, "args": {"CMP": "ooo", "QT": "md5", ...},   # plusargs for scripts/replay/replay_pkg.sv
   "events": [[t_ns, "add", queue, producer, addr, data, handle], ...],   # addr/data ints
   "note": str}
'set', 'flush' and 'cc' events are passed through to the replay but are outside the oracle (see REPORT.md),
so a case containing them is graded "oracle=n/a" unless it carries "spec" ("PASS"/"FAIL") explicitly.

Contract oracle (independent of the library; REPORT.md section 3):
  * an observed transaction is (producer, compared-fields) at the time add_item() is called;
  * ooo  : every queue holds the same multiset of observed transactions at end of test;
  * io / io2hp: every queue holds the same sequence;
  * iop  : for every producer, every queue holds the same sequence of that producer's transactions.
Checker verdict: reject iff UVM_ERROR + UVM_FATAL > 0 (the library's own regression.sh rule).

Usage: run_case.py <binary> <cases.json> <outdir>
"""
import json, os, subprocess, sys, collections

def key(ev, item):
    _, _, q, p, a, d, _ = ev
    if item == "nocmp":
        return (p, a)          # data is UVM_NOCOMPARE
    return (p, a, d)

def observed(case):
    item = case["args"].get("ITEM", "plain")
    nq = int(case["args"].get("NQ", 2))
    qs = {f"Q{i+1}": [] for i in range(nq)}
    for ev in case["events"]:
        if ev[1] == "add":
            qs[ev[2]].append(key(ev, item))
        elif ev[1] in ("set",):
            pass               # mutation after add: the observed value was fixed at add time
        else:
            return None        # flush / cc: out of oracle scope
    return qs

def oracle(case):
    if "spec" in case:
        return case["spec"]
    qs = observed(case)
    if qs is None:
        return "n/a"
    cmp = case["args"].get("CMP", "ooo")
    seqs = list(qs.values())
    if cmp == "ooo":
        ok = all(collections.Counter(s) == collections.Counter(seqs[0]) for s in seqs)
    elif cmp in ("io", "io2hp"):
        ok = all(s == seqs[0] for s in seqs)
    elif cmp == "iop":
        prods = {k[0] for s in seqs for k in s}
        ok = all([k for k in s if k[0] == p] == [k for k in seqs[0] if k[0] == p] for s in seqs for p in prods)
    else:
        raise ValueError(cmp)
    return "PASS" if ok else "FAIL"

def run(binary, case, outdir):
    evf = os.path.join(outdir, case["name"] + ".ev")
    with open(evf, "w") as f:
        for ev in case["events"]:
            if ev[1] == "add":
                t, op, q, p, a, d, h = ev
                f.write(f"{t} add {q} {p} {a:08x} {d:08x} {h}\n")
            elif ev[1] == "set":
                t, op, h, a, d = ev
                f.write(f"{t} set {h} {a:08x} {d:08x}\n")
            else:
                f.write(" ".join(str(x) for x in ev) + "\n")
    cmd = [binary, f"+EV={evf}", "+UVM_TESTNAME=replay_test"] + [f"+{k}={v}" for k, v in case["args"].items()]
    log = os.path.join(outdir, case["name"] + ".log")
    with open(log, "w") as lf:
        lf.write("# cmd: " + " ".join(cmd) + "\n"); lf.flush()
        try:
            rc = subprocess.run(cmd, stdout=lf, stderr=subprocess.STDOUT, timeout=120).returncode
        except subprocess.TimeoutExpired:
            rc = "timeout"
    text = open(log, errors="replace").read()
    err = fat = None
    for line in text.splitlines():
        if line.startswith("RESULT "):
            kv = dict(x.split("=") for x in line.split()[1:])
            err, fat = int(kv["uvm_error"]), int(kv["uvm_fatal"])
    if err is None:   # fatal aborts before final_phase; fall back to the UVM summary / crash
        import re
        m = re.findall(r"^UVM_ERROR :\s+(\d+)", text, re.M); n = re.findall(r"^UVM_FATAL :\s+(\d+)", text, re.M)
        if m and n:
            err, fat = int(m[-1]), int(n[-1])
    ids = collections.Counter()
    import re
    for m in re.finditer(r"^UVM_(ERROR|FATAL) \S+ @ \d+: \S+ \[([^\]]+)\]", text, re.M):
        ids[m.group(2)] += 1
    if err is None:
        checker = f"CRASH(rc={rc})"
    else:
        checker = "accept" if err + fat == 0 else "reject"
    spec = oracle(case)
    if spec == "n/a" or checker.startswith("CRASH"):
        cls = "-" if not checker.startswith("CRASH") else "CRASH"
    elif spec == "FAIL" and checker == "accept":
        cls = "ESCAPE"
    elif spec == "PASS" and checker == "reject":
        cls = "FALSE_ALARM"
    else:
        cls = "agree"
    return dict(name=case["name"], spec=spec, checker=checker, uvm_error=err, uvm_fatal=fat,
                ids=dict(ids), cls=cls, cmd=" ".join(cmd), note=case.get("note", ""))

def main():
    binary, cases_path, outdir = sys.argv[1:4]
    os.makedirs(outdir, exist_ok=True)
    cases = json.load(open(cases_path))
    rows = []
    for c in cases:
        r = run(binary, c, outdir)
        rows.append(r)
        print(f"{r['name']:<34} spec={r['spec']:<4} checker={r['checker']:<7} err={r['uvm_error']} fatal={r['uvm_fatal']} ids={r['ids']} => {r['cls']}")
    json.dump(rows, open(os.path.join(outdir, "results.json"), "w"), indent=1)

if __name__ == "__main__":
    main()
