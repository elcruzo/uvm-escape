#!/usr/bin/env python3
"""Runner for the SPI Host product machines (experiment E07).

  run_sp.py NAME DEPTH TOP [--rtl master|eg|<mutant>] [--checker-dir DIR] [--solver yices]
            [--timeout S] [-D DEFINE ...] [-P NAME=VALUE ...]

TOP is sp_conf_rtl (real RTL in the loop; --rtl required) or sp_conf_free (free pins).
The oracle is read from spec_spi_host/, the checker ports from checker_models/spi_host/ or, for a
planted-defect control, from --checker-dir (modified COPIES).  The RTL is the sv2v translation
produced by rtl_harness/spi_host/check_sv2v.py::translate (validated by that script), written to
a private directory of this experiment (build/formal_spi_host/flat).
Solvers: z3 runs on the host; yices, bitwuzla and boolector run in the image
tapeout-toolchain:20261123 (the translation is generated on the host).

Result (also written to build/formal_spi_host/NAME.json): covers {name: step or None}, wall time,
status.  A run whose log contains "has no driver" or "implicitly declared" is VOID (exit 2).
"""
from __future__ import annotations
import argparse, contextlib, io, json, os, pathlib, re, shutil, subprocess, sys, threading, time
ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = ROOT / "harness/formal_spi_host"
B = ROOT / "build/formal_spi_host"
sys.path.insert(0, str(ROOT / "rtl_harness/spi_host"))
IMAGE = "tapeout-toolchain:20261123"


_FLAT_LOCK = threading.Lock()


def flat_rtl(variant: str) -> pathlib.Path:
    """sv2v translation of the variant, in a scratch directory private to this process and
    thread; one translation at a time inside a process (two threads of one driver translated the
    same variant into one directory on 2026-11-24 and one stage was lost)."""
    import check_sv2v as K
    d = B / "flat"; d.mkdir(parents=True, exist_ok=True)
    with _FLAT_LOCK:
        tmp = d / f"tmp_{variant}_{os.getpid()}_{threading.get_ident()}"; tmp.mkdir(exist_ok=True)
        f = K.translate(variant, tmp)
        out = d / f"spi_host_rtl_flat_{variant}.v"
        if not out.exists() or out.read_bytes() != f.read_bytes():
            t = d / f".{variant}_{os.getpid()}_{threading.get_ident()}.v"
            shutil.copy(f, t); os.replace(t, out)
        shutil.rmtree(tmp, ignore_errors=True)
    return out


GATE = ["flatten", "memory_map", "opt -fast", "techmap", "opt -fast", "setundef -anyseq", "opt_clean"]


def run(name, depth, top, rtl=None, checker_dir=None, solver="yices", timeout=None, defines=(), params=(),
        mode="cover", expect="pass", keep_model=False):
    """mode = "cover": SymbiYosys cover mode, engine smtbmc <solver>.
    mode = "bmc":   SymbiYosys bmc mode, engine abc bmc3 (SAT), run in the image; the design is
                    lowered to gates in the script (GATE: x constants become $anyseq, i.e. free);
                    the counterexample is replayed by smtbmc yices (aigsmt).  `expect` is the
                    expected status ("pass" | "fail").  Result keys: status PASS / FAIL, failed
                    (assertion names), fail_step."""
    B.mkdir(parents=True, exist_ok=True)
    docker = solver != "z3" or mode == "bmc"
    P = (lambda p: "/work" + str(p)[len(str(ROOT)):]) if docker else str
    cdir = pathlib.Path(checker_dir).resolve() if checker_dir else ROOT / "checker_models/spi_host"
    defs = " ".join([f"-D{d}" for d in defines] + [f"-DP_{p}" for p in params])
    script = []
    unused_inst = None
    if top == "sp_conf_rtl":
        flat = flat_rtl(rtl)
        script.append(f"read_verilog -formal {P(flat)}")
        import run_rtl as R
        if R.base_of(rtl) == "eg":
            # prim_xnor2 stand-in for an unelaborated generate branch (eg_unused_prims.v); the
            # run is VOID if the elaborated design instantiates it.
            script.append(f"read_verilog {P(HERE / 'eg_unused_prims.v')}")
            st = subprocess.run(["yosys", "-q", "-p", f"read_verilog -formal {flat}; read_verilog {HERE / 'eg_unused_prims.v'}; "
                                 "hierarchy -top spi_host_rtl_wrap; tee -o /dev/stdout stat"],
                                capture_output=True, text=True).stdout
            unused_inst = "prim_xnor2" in st or "spi_host_rtl_wrap" not in st
    script += [f"read_verilog -sv -formal {defs} {P(ROOT / 'spec_spi_host/spi_host_spec_oracle.sv')}",
               f"read_verilog -sv -formal {defs} {P(cdir / 'spi_host_checker_master.sv')}",
               f"read_verilog -sv -formal {defs} {P(cdir / 'spi_host_checker_eg.sv')}",
               f"read_verilog -sv -formal {defs} {P(HERE / (top + '.sv'))}",
               f"prep -top {top}"]
    sby = B / f"{name}.sby"
    if mode == "bmc":
        script += GATE
        sby.write_text("[options]\nmode bmc\ndepth %d\nexpect %s\naigsmt yices\n%s[engines]\nabc bmc3\n[script]\n%s\n" % (
            depth, expect, f"timeout {timeout}\n" if timeout else "", "\n".join(script)))
    else:
        sby.write_text("[options]\nmode cover\ndepth %d\n%s[engines]\nsmtbmc %s\n[script]\n%s\n" % (
            depth, f"timeout {timeout}\n" if timeout else "", solver, "\n".join(script)))
    out = B / f"{name}.out"
    t0 = time.time()
    if docker:
        cmd = ["docker", "run", "--rm", "--name", f"sby_sp_{name}", "-e", "HOME=/tmp", "-v", f"{ROOT}:/work",
               "-w", "/work/build/formal_spi_host", IMAGE, "sby", "-f", f"{name}.sby"]
    else:
        cmd = ["sby", "-f", f"{name}.sby"]
    with open(out, "w") as fo:
        subprocess.run(cmd, stdout=fo, stderr=subprocess.STDOUT, cwd=B, stdin=subprocess.DEVNULL)
    wall = round(time.time() - t0, 1)
    log = out.read_text()
    res = dict(name=name, top=top, depth=depth, rtl=rtl, solver=solver, defines=list(defines), params=list(params),
               checker_dir=str(checker_dir) if checker_dir else "live", wall_s=wall, covers={})
    res.update(mode=mode, expect=expect)
    for f in sorted((B / name / "model").glob("*.log")) if (B / name / "model").is_dir() else []:
        log += "\n" + f.read_text(errors="replace")
    bad = sorted(set(re.findall(r"[^\n]*(?:has no driver|implicitly declared|[Uu]ndriven)[^\n]*", log)))
    # The aiger flow removes the global clock (formalff -clk2ff) and then reports the top-level
    # clock input, and only it, as an undriven bit.  Every other undriven bit voids the run.
    ok_clk = re.compile(r"Treating undriven bit %s\.\\clk like \$anyseq|Treating a total of 1 undriven bits in %s like" % (top, top))
    bad = [b for b in bad if not ok_clk.search(b)]
    res["undriven_clk_only"] = bool(re.search(r"undriven", log)) and not bad
    if unused_inst:
        bad.append("eg_unused_prims.v: prim_xnor2 is instantiated in the elaborated design (or the check failed)")
    if mode == "bmc":
        res["failed"] = sorted(set(re.findall(r"Assert failed in \S+: (\S+)", log)))
        m = re.search(r"asserted in frame (\d+)", log)
        res["fail_step"] = int(m.group(1)) if m else None
        fr = re.findall(r"engine_0: +(\d+) [+-] : Var =", log)
        res["last_frame"] = int(fr[-1]) if fr else None
        if not keep_model:
            shutil.rmtree(B / name / "model", ignore_errors=True)
        if bad:
            res.update(status="VOID", void_reason=bad[:5])
        elif "DONE (TIMEOUT" in log:
            res["status"] = "TIMEOUT"
        elif re.search(r"engine_0 \(abc bmc3\) returned (PASS|FAIL)", log):
            res["status"] = re.search(r"engine_0 \(abc bmc3\) returned (PASS|FAIL)", log).group(1)
        else:
            res.update(status="ERROR", tail=log[-1500:])
        (B / f"{name}.json").write_text(json.dumps(res, indent=1))
        return res
    st = re.findall(r"Checking cover reachability in step (\d+)", log)
    res["last_step_started"] = int(st[-1]) if st else None
    if bad:
        res.update(status="VOID", void_reason=bad[:5])
    elif "DONE (TIMEOUT" in log:
        res["status"] = "TIMEOUT"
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
    ap.add_argument("-P", action="append", default=[])
    ap.add_argument("--mode", default="cover"); ap.add_argument("--expect", default="pass")
    a = ap.parse_args()
    r = run(a.name, a.depth, a.top, a.rtl, a.checker_dir, a.solver, a.timeout, a.D, a.P, a.mode, a.expect)
    print(json.dumps(r, indent=1))
    sys.exit(2 if r["status"] == "VOID" else 0)
