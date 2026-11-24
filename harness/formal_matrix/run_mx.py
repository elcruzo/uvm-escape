#!/usr/bin/env python3
"""Runner for the soundness-matrix product machines (experiment E09).

  run_mx.py NAME DEPTH TOP [--checker-dir DIR] [--solver yices] [--timeout S]
            [-D DEFINE ...] [-P NAME=VALUE ...]

TOP is pg_matrix (PATTGEN).  The oracle is read from spec_pattgen/, the checker ports from
checker_models/pattgen/ or, for a planted-defect control, from --checker-dir (modified COPIES
under build/formal_matrix/).  Derived from harness/formal_pattgen/run_pg.py (read, not edited).
Solvers: z3 runs on the host; yices, bitwuzla and boolector run in the image
tapeout-toolchain:20261123.

Result (also written to build/formal_matrix/NAME.json): covers {name: step or None}, wall time,
status.  A run whose log contains "has no driver" or "implicitly declared" is VOID (exit 2).
A cover is "unreached" only if the run status is DONE; after a TIMEOUT an absent cover is undecided.
"""
from __future__ import annotations
import argparse, json, pathlib, re, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = ROOT / "harness/formal_matrix"
B = ROOT / "build/formal_matrix"
IMAGE = "tapeout-toolchain:20261123"

SOURCES = {
    "pg_matrix": lambda cdir: [ROOT / "spec_pattgen/pattgen_spec_oracle.sv", cdir / "pattgen_checker_master.sv",
                               cdir / "pattgen_checker_eg.sv", HERE / "pg_matrix.sv"],
}
SOURCES["pg_grid"] = lambda cdir: SOURCES["pg_matrix"](cdir)[:-1] + [HERE / "pg_grid.sv"]
CHECKER_DEFAULT = {"pg_matrix": ROOT / "checker_models/pattgen", "pg_grid": ROOT / "checker_models/pattgen"}


def run(name, depth, top, checker_dir=None, solver="yices", timeout=None, defines=(), params=()):
    B.mkdir(parents=True, exist_ok=True)
    docker = solver != "z3"
    P = (lambda p: "/work" + str(p)[len(str(ROOT)):]) if docker else str
    cdir = pathlib.Path(checker_dir).resolve() if checker_dir else CHECKER_DEFAULT[top]
    defs = " ".join([f"-D{d}" for d in defines] + [f"-DP_{p}" for p in params])
    script = [f"read_verilog -sv -formal {defs} {P(f)}" for f in SOURCES[top](cdir)] + [f"prep -top {top}"]
    sby = B / f"{name}.sby"
    sby.write_text("[options]\nmode cover\ndepth %d\n%s[engines]\nsmtbmc %s\n[script]\n%s\n" % (
        depth, f"timeout {timeout}\n" if timeout else "", solver, "\n".join(script)))
    out = B / f"{name}.out"
    t0 = time.time()
    if docker:
        cmd = ["docker", "run", "--rm", "--name", f"sby_mx_{name}", "-e", "HOME=/tmp", "-v", f"{ROOT}:/work",
               "-w", "/work/build/formal_matrix", IMAGE, "sby", "-f", f"{name}.sby"]
    else:
        cmd = ["sby", "-f", f"{name}.sby"]
    with open(out, "w") as fo:
        subprocess.run(cmd, stdout=fo, stderr=subprocess.STDOUT, cwd=B, stdin=subprocess.DEVNULL)
    wall = round(time.time() - t0, 1)
    log = out.read_text()
    res = dict(name=name, top=top, depth=depth, solver=solver, defines=list(defines), params=list(params),
               checker_dir=str(checker_dir) if checker_dir else "live", wall_s=wall, covers={})
    bad = sorted(set(re.findall(r"[^\n]*(?:has no driver|implicitly declared)[^\n]*", log)))
    if bad:
        res.update(status="VOID", void_reason=bad[:5])
    elif "DONE (TIMEOUT" in log:
        res["status"] = "TIMEOUT"
        st = re.findall(r"Checking cover reachability in step (\d+)", log)
        res["last_step_started"] = int(st[-1]) if st else None
    elif not re.search(r"DONE \((PASS|FAIL)", log):
        res.update(status="ERROR", tail=log[-1500:])
    else:
        res["status"] = "DONE"
    for m in re.finditer(r"Reached cover statement in step (\d+) at \S+: (\S+)", log):
        res["covers"].setdefault(m.group(2), int(m.group(1)))
    if res["status"] == "DONE":
        for m in re.finditer(r"Unreached cover statement at \S+: (\S+)", log):
            res["covers"].setdefault(m.group(1), None)
    res["n_reached"] = sum(v is not None for v in res["covers"].values())
    res["n_unreached"] = sum(v is None for v in res["covers"].values())
    (B / f"{name}.json").write_text(json.dumps(res, indent=1))
    return res


def covers_by_trace(d):
    """trace file name -> [(cover, step)] (a trace follows the covers it reaches in the smtbmc log)."""
    m, pend = {}, []
    log = pathlib.Path(d, "engine_0", "logfile.txt")
    for line in (log.read_text().splitlines() if log.exists() else []):
        r = re.search(r"Reached cover statement in step (\d+) at .*: (\S+)", line)
        if r:
            pend.append((r.group(2), int(r.group(1))))
        r = re.search(r"Writing trace to VCD file: engine_0/(trace\d*\.vcd)", line)
        if r:
            m[r.group(1)] = pend; pend = []
    return m


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("name"); ap.add_argument("depth", type=int); ap.add_argument("top")
    ap.add_argument("--checker-dir"); ap.add_argument("--solver", default="yices")
    ap.add_argument("--timeout", type=int); ap.add_argument("-D", action="append", default=[])
    ap.add_argument("-P", action="append", default=[])
    a = ap.parse_args()
    r = run(a.name, a.depth, a.top, a.checker_dir, a.solver, a.timeout, a.D, a.P)
    print(json.dumps(r, indent=1))
    sys.exit(2 if r["status"] == "VOID" else 0)
