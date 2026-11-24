#!/usr/bin/env python3
"""Runner for the PATTGEN product machines (experiment E06).

  run_pg.py NAME DEPTH TOP [--rtl master|eg|<mutant>] [--checker-dir DIR] [--solver yices]
            [--timeout S] [-D DEFINE ...] [-P NAME=VALUE ...] [--inc FILE]

TOP is pg_conf_rtl (real RTL in the loop; --rtl required) or pg_conf_free (free pins).
The oracle is read from spec_pattgen/, the checker ports from checker_models/pattgen/ or, for a
planted-defect control, from --checker-dir (modified COPIES).  The RTL is the sv2v translation
produced by rtl_harness/pattgen/check_sv2v.py::translate (validated by that script).
Solvers: z3 runs on the host; yices, bitwuzla and boolector run in the image
tapeout-toolchain:20261123 (the flattened Verilog is generated on the host).

Result (also written to build/formal_pattgen/NAME.json): covers {name: step or None}, wall time,
status.  A run whose log contains "has no driver" or "implicitly declared" is VOID (exit 2).
"""
from __future__ import annotations
import argparse, json, pathlib, re, shutil, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = ROOT / "harness/formal_pattgen"
B = ROOT / "build/formal_pattgen"
sys.path.insert(0, str(ROOT / "rtl_harness/pattgen"))
IMAGE = "tapeout-toolchain:20261123"


def flat_rtl(variant: str) -> pathlib.Path:
    import check_sv2v as K
    d = B / "flat"; d.mkdir(parents=True, exist_ok=True)
    tmp = d / f"tmp_{variant}"; tmp.mkdir(exist_ok=True)
    f = K.translate(variant, tmp)
    out = d / f"pattgen_rtl_flat_{variant}.v"
    if not out.exists() or out.read_bytes() != f.read_bytes():
        shutil.copy(f, out)
    return out


def run(name, depth, top, rtl=None, checker_dir=None, solver="yices", timeout=None, defines=(), params=(),
        inc=None, append=0):
    B.mkdir(parents=True, exist_ok=True)
    docker = solver != "z3"
    P = (lambda p: "/work" + str(p)[len(str(ROOT)):]) if docker else str
    cdir = pathlib.Path(checker_dir).resolve() if checker_dir else ROOT / "checker_models/pattgen"
    defs = " ".join([f"-D{d}" for d in defines] + [f"-DP_{p}" for p in params])
    script = []
    if top == "pg_conf_rtl":
        script.append(f"read_verilog -formal {P(flat_rtl(rtl))}")
    script += [f"read_verilog -sv -formal {defs} {P(ROOT / 'spec_pattgen/pattgen_spec_oracle.sv')}",
               f"read_verilog -sv -formal {defs} {P(cdir / 'pattgen_checker_master.sv')}",
               f"read_verilog -sv -formal {defs} {P(cdir / 'pattgen_checker_eg.sv')}",
               f"read_verilog -sv -formal {defs} {'-I' + P(pathlib.Path(inc).resolve().parent) if inc else ''} {P(HERE / (top + '.sv'))}",
               f"prep -top {top}"]
    sby = B / f"{name}.sby"
    sby.write_text("[options]\nmode cover\ndepth %d\n%s%s[engines]\nsmtbmc %s\n[script]\n%s\n" % (
        depth, f"timeout {timeout}\n" if timeout else "", f"append {append}\n" if append else "",
        solver, "\n".join(script)))
    out = B / f"{name}.out"
    t0 = time.time()
    if docker:
        cmd = ["docker", "run", "--rm", "--name", f"sby_pg_{name}", "-e", "HOME=/tmp", "-v", f"{ROOT}:/work",
               "-w", "/work/build/formal_pattgen", IMAGE, "sby", "-f", f"{name}.sby"]
    else:
        cmd = ["sby", "-f", f"{name}.sby"]
    with open(out, "w") as fo:
        subprocess.run(cmd, stdout=fo, stderr=subprocess.STDOUT, cwd=B, stdin=subprocess.DEVNULL)
    wall = round(time.time() - t0, 1)
    log = out.read_text()
    res = dict(name=name, top=top, depth=depth, rtl=rtl, solver=solver, defines=list(defines), params=list(params),
               checker_dir=str(checker_dir) if checker_dir else "live", inc=str(inc) if inc else None, wall_s=wall, covers={})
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
    for m in re.finditer(r"summary: engine_0 \(.*?\) (reached|unreached) cover statement (\S+?)\.(\S+?) (?:at \S+ )?(?:in step (\d+))?", log):
        res["covers"][m.group(3)] = int(m.group(4)) if m.group(1) == "reached" and m.group(4) else None
    for m in re.finditer(r"Reached cover statement in step (\d+) at \S+: (\S+)", log):
        res["covers"].setdefault(m.group(2), int(m.group(1)))
        if res["covers"][m.group(2)] is None:
            res["covers"][m.group(2)] = int(m.group(1))
    for m in re.finditer(r"Unreached cover statement at \S+: (\S+)", log):
        res["covers"].setdefault(m.group(1), None)
    (B / f"{name}.json").write_text(json.dumps(res, indent=1))
    return res


def covers_by_trace(d):
    """trace file name -> cover names (a trace follows the covers it reaches in the smtbmc log)."""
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
    ap.add_argument("--rtl"); ap.add_argument("--checker-dir"); ap.add_argument("--solver", default="yices")
    ap.add_argument("--timeout", type=int); ap.add_argument("-D", action="append", default=[])
    ap.add_argument("-P", action="append", default=[]); ap.add_argument("--inc")
    a = ap.parse_args()
    r = run(a.name, a.depth, a.top, a.rtl, a.checker_dir, a.solver, a.timeout, a.D, a.P, a.inc)
    print(json.dumps(r, indent=1))
    sys.exit(2 if r["status"] == "VOID" else 0)
