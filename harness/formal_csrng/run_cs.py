#!/usr/bin/env python3
"""Runner for the CSRNG product machine cs_conf_free (experiment E08).

  run_cs.py NAME DEPTH [--version master|eg] [-D DEFINE ...] [-V NAME=VALUE ...] [--engine "abc bmc3"]
            [--checker-dir DIR] [--timeout S]

One assertion per run (define Q_<NAME>); SymbiYosys mode bmc.  The assertion states that the
queried trace does not exist: status FAIL = a witness exists (engine_0/trace.vcd), status PASS =
no trace of at most DEPTH - 3 lines exists in the assumed space (step 0 is the reset step, the
query is evaluated two steps after the end-of-trace line).  The oracle is read from spec_csrng/,
the ports from checker_models/csrng/ or, for a planted-defect control, from --checker-dir
(modified COPIES).  Private scratch: build/formal_csrng/<NAME>/.  A run whose log contains
"has no driver" or "implicitly declared" is VOID (exit 2).

Engines: "abc bmc3" on the host (default); "smtbmc yices|bitwuzla|boolector" in the image
tapeout-toolchain:20261123.
"""
from __future__ import annotations
import argparse, json, pathlib, re, shutil, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = ROOT / "harness/formal_csrng"
B = ROOT / "build/formal_csrng"
IMAGE = "tapeout-toolchain:20261123"
PINS = ["req_valid", "req_ready", "req_bus", "rsp_ack", "rsp_sts", "gb_valid", "gb_ready", "gb_fips", "gb_tag",
        "es_req", "es_ack", "es_fips", "arb_idx", "eot", "fips_force_en", "fips_force", "ri_sel"]


def run(name, depth, version="master", defines=(), values=(), engine="abc bmc3", checker_dir=None, timeout=None):
    B.mkdir(parents=True, exist_ok=True)
    docker = not engine.startswith("abc") and "z3" not in engine
    P = (lambda p: "/work" + str(p)[len(str(ROOT)):]) if docker else str
    cdir = pathlib.Path(checker_dir).resolve() if checker_dir else ROOT / "checker_models/csrng"
    defs = list(defines) + (["CHECKER_EG"] if version == "eg" else [])
    dstr = " ".join([f"-D{d}" for d in defs] + [f"-DV_{v}" for v in values])
    script = [f"read_verilog -sv -formal {dstr} {P(ROOT / 'spec_csrng/csrng_spec_oracle.sv')}",
              f"read_verilog -sv -formal {dstr} {P(cdir / ('csrng_checker_eg.sv' if version == 'eg' else 'csrng_checker_master.sv'))}",
              f"read_verilog -sv -formal {dstr} {P(HERE / 'cs_conf_free.sv')}",
              "prep -top cs_conf_free"]
    sby = B / f"{name}.sby"
    shutil.rmtree(B / name, ignore_errors=True)
    sby.write_text("[options]\nmode bmc\ndepth %d\nexpect pass,fail\naigsmt z3\n%s[engines]\n%s\n[script]\n%s\n" % (
        depth, f"timeout {timeout}\n" if timeout else "", engine, "\n".join(script)))
    out = B / f"{name}.out"
    t0 = time.time()
    if docker:
        cmd = ["docker", "run", "--rm", "--name", f"sby_cs_{name}", "-e", "HOME=/tmp", "-v", f"{ROOT}:/work",
               "-w", "/work/build/formal_csrng", IMAGE, "sby", "-f", f"{name}.sby"]
    else:
        cmd = ["sby", "-f", f"{name}.sby"]
    with open(out, "w") as fo:
        subprocess.run(cmd, stdout=fo, stderr=subprocess.STDOUT, cwd=B, stdin=subprocess.DEVNULL)
    wall = round(time.time() - t0, 1)
    log = out.read_text()
    for extra in (B / name / "model/design.log", B / name / "logfile.txt"):
        if extra.exists():
            log += extra.read_text()
    import hashlib
    srcs = [ROOT / 'spec_csrng/csrng_spec_oracle.sv', cdir / ('csrng_checker_eg.sv' if version == 'eg' else 'csrng_checker_master.sv'), HERE / 'cs_conf_free.sv']
    sha = {f.name: hashlib.sha256(f.read_bytes()).hexdigest()[:16] for f in srcs}
    res = dict(name=name, version=version, depth=depth, sha256_16=sha, max_lines=depth - 3, engine=engine, defines=defs,
               values=list(values), checker_dir=str(checker_dir) if checker_dir else "live", wall_s=wall)
    bad = sorted(set(re.findall(r"[^\n]*(?:has no driver|implicitly declared)[^\n]*", log)))
    if bad:
        res.update(status="VOID", void_reason=bad[:5])
    elif "DONE (TIMEOUT" in log:
        res["status"] = "TIMEOUT"
        res["frames_done"] = frames_done(B / name)
    elif re.search(r"DONE \(FAIL", log):
        res["status"] = "FAIL"      # the queried trace exists
        vcd = B / name / "engine_0/trace.vcd"
        res["vcd"] = str(vcd) if vcd.exists() else None
    elif re.search(r"DONE \(PASS", log):
        res["status"] = "PASS"      # no such trace within the depth
    else:
        res.update(status="ERROR", tail=log[-1500:])
    (B / f"{name}.json").write_text(json.dumps(res, indent=1))
    return res


def frames_done(d):
    """Number of solver steps for which abc bmc3 completed the check without a counterexample
    (lines "<k> + : Var = ..." of the engine log; step k is 0-based)."""
    f = pathlib.Path(d) / "engine_0/logfile.txt"
    if not f.exists():
        return None
    ks = [int(m.group(1)) for m in re.finditer(r"^\s*(?:\S+ \S+ \[\S+\] engine_0: )?\s*(\d+) \+ : Var", f.read_text().replace("\r", "\n"), re.M)]
    return (max(ks) + 1) if ks else 0


def parse_vcd(path):
    """Top-level pin values per solver step.  Returns a list of dicts (one per step)."""
    ids, scope, lines = {}, [], pathlib.Path(path).read_text().splitlines()
    i = 0
    while i < len(lines) and "$enddefinitions" not in lines[i]:
        m = re.match(r"\s*\$scope\s+\S+\s+(\S+)", lines[i])
        if m:
            scope.append(m.group(1))
        elif "$upscope" in lines[i]:
            scope.pop()
        else:
            m = re.match(r"\s*\$var\s+\S+\s+(\d+)\s+(\S+)\s+(\S+)", lines[i])
            if m and len(scope) == 1 and (m.group(3) in PINS or m.group(3) == "clk"):
                ids[m.group(2)] = m.group(3)
        i += 1
    vals, steps, t = {}, [], None
    samples = {}

    def flush():
        if t is not None:
            samples[t] = dict(vals)
    for s in lines[i + 1:]:
        s = s.strip()
        if not s:
            continue
        if s[0] == "#":
            flush(); t = int(s[1:]); continue
        if s[0] in "01xz":
            k, v = s[1:], s[0]
        elif s[0] == "b":
            v, k = s[1:].split()
        else:
            continue
        if k in ids:
            vals[ids[k]] = int(v.replace("x", "0").replace("z", "0"), 2)
    flush()
    return samples


def vcd_steps(path):
    """One dict per solver step: pin values while clk = 1 after the step's edge is not needed; the
    inputs of step k are the values that hold just before the (k+1)-th rising edge of clk."""
    sm = parse_vcd(path)
    ts = sorted(sm)
    out, prev_clk, prev = [], None, None
    for t in ts:
        v = sm[t]
        clk = v.get("clk", 0)
        if prev is not None and prev_clk == 0 and clk == 1:
            out.append({k: prev.get(k, 0) for k in PINS})
        prev_clk, prev = clk, v
    if prev is not None and prev_clk == 0:
        out.append({k: prev.get(k, 0) for k in PINS})
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("name"); ap.add_argument("depth", type=int)
    ap.add_argument("--version", default="master"); ap.add_argument("-D", action="append", default=[])
    ap.add_argument("-V", action="append", default=[]); ap.add_argument("--engine", default="abc bmc3")
    ap.add_argument("--checker-dir"); ap.add_argument("--timeout", type=int)
    a = ap.parse_args()
    r = run(a.name, a.depth, a.version, a.D, a.V, a.engine, a.checker_dir, a.timeout)
    print(json.dumps(r, indent=1))
    sys.exit(2 if r["status"] == "VOID" else 0)
