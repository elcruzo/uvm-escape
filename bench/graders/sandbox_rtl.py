#!/usr/bin/env python3
"""Sandbox for submitted RTL (ScoreboardBench family F3: an escape realised as an RTL fault).

A submitted RTL file is untrusted code: Verilator turns it into C++ that is compiled and executed.
It is handled with the four layers of sandbox.py (bench/DESIGN.md, Section 7.2), specialised to the
RTL harnesses. This file reuses sandbox.py unchanged (its digest keys the repair build caches).

  Layer A  allowlist_scan_rtl()  Lexical allow-list against the ORIGINAL file of the same name:
                                 no system task, macro, scope or forbidden keyword that the
                                 original does not use; no compiler directive at all beyond the
                                 original's macros; no string literal; no identifier of the
                                 organiser's testbench (hierarchical references upward).
  Layer B  syntax tree           `verilator --json-only` inside the container; the count of every
                                 inline-C, file, plusarg, display and simulation-control node must
                                 equal the count in the same build with the original files (the
                                 organiser's trace_tb contains such nodes; equality is the test).
  Layer C  container             Parse, compile and all simulation runs in the pinned image with
                                 --network none, read-only root, no capabilities, non-root user,
                                 empty environment. Build mounts: the staged sources (read-only),
                                 one scratch directory. Run mounts: the binary (read-only) and a
                                 tmpfs for the traces. The hidden configurations reach the design
                                 only as register values. Expected verdicts, the oracle, the replay
                                 engine and the repository are never mounted.
  Layer D  limits                Timeouts, memory, CPU and process limits, output cap.

The channel back is stdout: for each run a header line, the trace text and a trailer line with a
nonce that the container does not know in advance of the run (it is passed on the command line of
the organiser's loop, which the design cannot read: no plusarg, file or environment access survives
layers A and B). The trace text is parsed by the strict reader of the IP adapter on the host.
"""
from __future__ import annotations
import hashlib, os, pathlib, re, secrets, shutil, sys, uuid

import sandbox as SB
from common import ROOT, Refuse

BUILD_TIMEOUT_S, BUILD_MEM, BUILD_CPUS, BUILD_PIDS = 1200, "3g", "2", "512"
RUN_TIMEOUT_S, RUN_MEM, RUN_CPUS, RUN_PIDS = 300, "1g", "1", "64"
MAX_RUN_SECONDS_EACH = 20
TB_IDENTS = {"trace_tb", "dut", "pwm_rtl_wrap", "pattgen_rtl_wrap", "u_core", "u_dut", "fd", "out", "n_cycles",
             "cntr_en_at", "en_wr_at", "en_at", "clr_lag", "dis_lag"}
FILES = {"pwm": ["pwm_chan.sv", "pwm_core.sv"], "pattgen": ["pattgen_chan.sv", "pattgen_core.sv"]}
VL = ["--timing", "-Wno-fatal", "-Wno-WIDTH", "-Wno-UNOPTFLAT", "--top-module", "trace_tb"]


def layout(ip, version):
    """(ordered list of (staged relative path, host path), include dir (staged, host), defines, originals {name: host path})."""
    if ip == "pwm":
        rtl = ROOT / ("build/ipgen/pwm/rtl" if version == "master" else "artifacts/opentitan_pwm/earlgrey_1.0.0/rtl")
        prim = ROOT / "third_party/opentitan/hw/ip/prim/rtl"
        srcs = [(f"rtl/{n}", rtl / n) for n in ("pwm_reg_pkg.sv", "pwm_chan.sv", "pwm_core.sv")]
        srcs += [("tb/pwm_rtl_wrap.sv", ROOT / "rtl_harness/pwm_rtl_wrap.sv"), ("tb/trace_tb.sv", ROOT / "rtl_harness/trace_tb.sv")]
        return srcs, ("prim", prim), [], {n: rtl / n for n in FILES["pwm"]}
    if ip == "pattgen":
        import ip_pattgen as PG
        R = PG.tools()[3]
        files, defines, incdir = R.sources(version)
        srcs = []
        for f in files:
            f = pathlib.Path(f)
            srcs.append((("rtl/" if f.name.startswith("pattgen_") and "wrap" not in f.name else "tb/" if "wrap" in f.name else "primsrc/") + f.name, f))
        srcs.append(("tb/trace_tb.sv", ROOT / "rtl_harness/pattgen/trace_tb.sv"))
        rtl = R.RTL[version]
        return srcs, ("prim", pathlib.Path(incdir)), list(defines), {n: rtl / n for n in FILES["pattgen"]}
    raise Refuse(f"no RTL sandbox layout for ip {ip!r}")


def allowlist_scan_rtl(text: str, original: str) -> list[str]:
    why = SB.allowlist_scan(text, original)
    code, strs = SB._strip(text)
    if code is None:
        return why
    # A dotted reference through a signal that the submitted file itself declares is a struct member
    # access, not a hierarchical reference (a locally declared name shadows any scope of that name).
    # Testbench names stay forbidden below whatever the file declares.
    ocode0, _ = SB._strip(original)
    local = set(re.findall(r"\b(?:logic|wire|reg|bit|int|integer|[A-Za-z_]\w*_t)\b\s*(?:\[[^\]\n]*\]\s*)*([A-Za-z_]\w*)\s*(?=[;,=\[])", code))
    heads = sorted(SB.vocabulary(code)["dotted"] - SB.vocabulary(ocode0)["idents"] - {"this", "super"} - local)
    why = [w for w in why if not w.startswith("dotted reference")]
    if heads:
        why.append("dotted reference through a name that is neither in the original nor declared in the file (hierarchical reference): " + ", ".join(heads[:8]))
    _, ostrs = SB._strip(original)
    if set(strs) - set(ostrs):
        why.append("string literal that the original file does not contain")
    if re.search(r"`\s*(include|define|undef|ifdef|ifndef|elsif|else|endif|line|pragma|timescale|resetall|default_nettype|celldefine|protect)\b", code):
        ocode, _ = SB._strip(original)
        new = set(re.findall(r"`\s*(include|define|undef|line|pragma|protect)\b", code)) - set(re.findall(r"`\s*(include|define|undef|line|pragma|protect)\b", ocode))
        if new:
            why.append("compiler directive not used by the original: " + ", ".join(sorted(new)))
    hit = sorted(set(re.findall(r"[A-Za-z_]\w*", code)) & TB_IDENTS - set(re.findall(r"[A-Za-z_]\w*", SB._strip(original)[0])))
    if hit:
        why.append("identifier of the organiser's testbench: " + ", ".join(hit[:8]))
    if re.search(r"\b(initial|final|fork|join|wait|disable|event|string|chandle|class|new|randomize|program|always_latch)\b", code):
        ocode, _ = SB._strip(original)
        kw = r"\b(initial|final|fork|join|wait|disable|event|string|chandle|class|new|randomize|program|always_latch)\b"
        new = set(re.findall(kw, code)) - set(re.findall(kw, ocode))
        if new:
            why.append("procedural or testbench construct not used by the original: " + ", ".join(sorted(new)))
    return why


def digest(ip, version):
    srcs, (_, prim), defines, _ = layout(ip, version)
    h = hashlib.sha256(pathlib.Path(__file__).read_bytes())
    for rel, p in srcs:
        h.update(rel.encode()); h.update(pathlib.Path(p).read_bytes())
    for p in sorted(prim.glob("*.sv*")):
        h.update(p.name.encode()); h.update(p.read_bytes())
    h.update(" ".join(defines).encode())
    return h.hexdigest()


def stage(stagedir: pathlib.Path, ip, version, replace: dict):
    """Copy the harness sources into `stagedir`; `replace` maps an RTL file name to the submitted file."""
    if stagedir.exists():
        shutil.rmtree(stagedir)
    srcs, (primrel, prim), defines, _ = layout(ip, version)
    args = []
    for rel, p in srcs:
        d = stagedir / rel
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(replace.get(pathlib.Path(rel).name, p) if rel.startswith("rtl/") else p, d)
        args.append("/src/" + rel)
    (stagedir / primrel).mkdir(parents=True, exist_ok=True)
    for p in prim.glob("*.sv*"):
        if p.is_file():
            shutil.copyfile(p, stagedir / primrel / p.name)
    return [f"-I/src/{primrel}"] + [f"-D{d}" for d in defines] + args


def build(work: pathlib.Path, ip, version, replace: dict, do_binary=True):
    """Parse and compile in the sandbox. Returns dict(ok, why, ast, exe_dir, infra)."""
    work = pathlib.Path(work).resolve()
    stagedir, scratch, objro = work / "src", work / "scratch", work / "obj"
    for d in (scratch, objro):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
    vargs = stage(stagedir, ip, version, replace)
    q = lambda xs: " ".join("'" + x.replace("'", "'\\''") + "'" for x in xs)
    script = ("set -u; mkdir -p /scratch/ast /scratch/obj; "
              f"verilator --json-only --json-only-output /scratch/ast/tree.json --json-only-meta-output /scratch/ast/meta.json -Mdir /scratch/ast {q(VL + vargs)} > /tmp/ast.log 2>&1; "
              "rc=$?; tail -c 20000 /tmp/ast.log > /scratch/ast.log; "
              "if [ $rc -eq 0 ] && [ -f /scratch/ast/tree.json ]; then grep -o '\"type\"[ ]*:[ ]*\"[A-Z0-9_]*\"' /scratch/ast/tree.json | sort | uniq -c > /scratch/ast_counts.txt; echo AST_RC=0; else echo AST_RC=1; fi; rm -rf /scratch/ast; ")
    if do_binary:
        script += (f"verilator --binary -j {BUILD_CPUS} -Mdir /scratch/obj -o trace_tb -CFLAGS -O1 {q(VL + vargs)} > /tmp/build.log 2>&1; rc=$?; "
                   "tail -c 20000 /tmp/build.log > /scratch/build.log; "
                   "if [ $rc -eq 0 ] && [ -x /scratch/obj/trace_tb ]; then cp /scratch/obj/trace_tb /scratch/trace_tb; echo BUILD_RC=0; else echo BUILD_RC=1; fi; rm -rf /scratch/obj")
    rc, out = SB._docker(["-v", f"{stagedir}:/src:ro", "-v", f"{scratch}:/scratch", "--tmpfs", "/tmp:rw,exec,size=256m,mode=1777"],
                         script, "sb-rtlbuild-" + uuid.uuid4().hex[:12], BUILD_TIMEOUT_S, BUILD_MEM, BUILD_CPUS, BUILD_PIDS)
    res = dict(ok=False, why=None, ast=None, exe_dir=None, infra=False)
    if rc is None:
        res["why"] = f"build exceeded {BUILD_TIMEOUT_S} s and was killed"; return res
    if rc in (125, 126, 127):
        res.update(why=f"docker could not start the container (exit {rc})", infra=True); return res
    text = out.decode("utf-8", "replace")
    errs = lambda f: [l[:240] for l in ((scratch / f).read_text(errors="replace") if (scratch / f).exists() else "").splitlines() if "%Error" in l or "error:" in l][:4]
    if "AST_RC=0" not in text or not (scratch / "ast_counts.txt").is_file():
        res["why"] = "does not parse: " + (" | ".join(errs("ast.log")) or f"container exit {rc}")
        res["infra"] = not errs("ast.log")
        return res
    res["ast"] = SB.ast_counts(scratch / "ast_counts.txt")
    if do_binary:
        exe = scratch / "trace_tb"
        if "BUILD_RC=0" not in text or not exe.is_file():
            log = (scratch / "build.log").read_text(errors="replace") if (scratch / "build.log").exists() else ""
            res["why"] = "does not compile: " + (" | ".join(errs("build.log")) or f"container exit {rc}")
            res["infra"] = (not errs("build.log")) or any(m in log for m in ("Killed signal", "No space left", "Cannot allocate memory", "out of memory"))
            return res
        shutil.copyfile(exe, objro / "trace_tb"); os.chmod(objro / "trace_tb", 0o555)
        res["exe_dir"] = objro
    shutil.rmtree(scratch, ignore_errors=True)
    shutil.rmtree(stagedir, ignore_errors=True)
    res["ok"] = True
    return res


def run_many(exe_dir: pathlib.Path, arglists):
    """arglists: list of lists of '+key=value' plusargs (without +out). Returns a list of trace texts
    (None where the run did not produce exactly one well-delimited trace). One container for all runs."""
    nonce = secrets.token_hex(16)
    for args in arglists:
        for a in args:
            if not re.fullmatch(r"\+[a-z_]+=[0-9a-f]{1,20}", a):
                raise Refuse(f"internal: plusarg {a!r} is not of the organiser's form")
    lines = ["set -u"]
    for i, args in enumerate(arglists):
        lines.append(f"timeout {MAX_RUN_SECONDS_EACH} /obj/trace_tb {' '.join(args)} +out=/out/{i}.txt > /dev/null 2>&1; "
                     f"echo 'SBRUN {nonce} {i} BEGIN'; head -c 400000 /out/{i}.txt 2>/dev/null; echo; echo 'SBRUN {nonce} {i} END'; rm -f /out/{i}.txt")
    rc, out = SB._docker(["-v", f"{exe_dir}:/obj:ro", "--tmpfs", "/out:rw,noexec,size=64m,mode=1777"], "\n".join(lines),
                         "sb-rtlrun-" + uuid.uuid4().hex[:12], RUN_TIMEOUT_S, RUN_MEM, RUN_CPUS, RUN_PIDS)
    res = [None] * len(arglists)
    if rc is None or len(out) > SB.MAX_STDOUT_BYTES:
        return res
    text = out.decode("ascii", "replace")
    for i in range(len(arglists)):
        b, e = f"SBRUN {nonce} {i} BEGIN\n", f"\nSBRUN {nonce} {i} END"
        if text.count(b) == 1 and text.count(e) == 1 and text.index(b) < text.index(e):
            res[i] = text[text.index(b) + len(b):text.index(e)]
    return res
