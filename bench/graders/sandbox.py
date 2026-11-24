#!/usr/bin/env python3
"""Sandbox for grading submitted SystemVerilog (ScoreboardBench repair family). Standard library only.

A submitted scoreboard is untrusted code. It is handled in four layers; each is independent of the
others and each is tested by a negative control (bench/VALIDATION.md, Section 7).

  Layer A  allowlist_scan()   Lexical allow-list on the submitted text, on the host, before anything
                              is compiled. Nothing is executed.
  Layer B  ast_check()        Verilator has no option that forbids inline C ($c) (5.050 and 5.055:
                              `verilator --help` lists none; tested). Instead the design is parsed
                              with `verilator --json-only` inside the container and the syntax tree
                              is scanned for inline-C, file, plusarg and simulation-control nodes;
                              the count of each such node must equal the count in the same build of
                              the original scoreboard.
  Layer C  docker             Parse, compile and every simulation run inside the pinned image with
                              --network none, a read-only root filesystem, no capabilities, an
                              empty environment, and mounts limited to: a staged copy of exactly the
                              replay sources (read-only) and one scratch directory (build only).
                              Each simulation run is its own container that sees one trace file and
                              the compiled binary, both read-only, and has no writable filesystem.
                              Expected verdicts, labels, the acceptance sets, the oracle, results/
                              and the grader's environment are never inside a container. The only
                              channel back is the container's stdout, parsed by parse_verdict().
  Layer D  limits             Wall-clock timeouts (host-enforced, container killed), memory, CPU and
                              process-count limits (docker), output size cap, scratch size cap.

What is not provided: a hard quota on the scratch directory during a build (its size is checked
after the build and bounded by the timeout); protection against a kernel or container-runtime escape; an image for any
platform other than linux/arm64; a seccomp profile beyond Docker's default.
"""
from __future__ import annotations
import concurrent.futures, json, os, pathlib, re, shutil, subprocess, sys, uuid

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "harness/replay")]
import replay as RP  # noqa: E402   (source lists and write planning only; nothing is built through it here)

IMAGE = "tapeout-toolchain:20261123"
ART_SB = RP.ART / "master" / "dv/env/pwm_scoreboard.sv"
BUILD_TIMEOUT_S, BUILD_MEM, BUILD_CPUS, BUILD_PIDS = 3600, "4500m", "2", "1024"
RUN_TIMEOUT_S, RUN_MEM, RUN_CPUS, RUN_PIDS = 60, "1g", "1", "64"
MAX_STDOUT_BYTES = 4_000_000
MAX_SCRATCH_BYTES = 6 << 30
BUILD_TMPFS = "256m"
MAX_SOURCE_BYTES = 1 << 20
PARALLEL_RUNS = max(1, min(6, (os.cpu_count() or 2) // 2))

# ------------------------------------------------------------------------------------------------
# Layer A: lexical allow-list
# ------------------------------------------------------------------------------------------------
FORBIDDEN_KEYWORDS = ["bind", "import", "export", "module", "endmodule", "interface", "package", "program", "config",
                      "primitive", "checker", "force", "release", "assign", "deassign", "defparam", "specify",
                      "covergroup", "cross", "virtual", "extern", "pure", "context", "library", "include", "use"]
STRING_FORBIDDEN = ["VERDICT", "CHECKER_REPORT", "HARNESS_REPORT", "ITEM idx"]
_STR = r'"(?:[^"\\\n]|\\.)*"'


def _strip(text):
    """Return (code with comments removed and string literals blanked, list of string literals)."""
    out, strs, i, n = [], [], 0, len(text)
    while i < n:
        if text.startswith("//", i):
            j = text.find("\n", i); i = n if j < 0 else j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2); i = n if j < 0 else j + 2; out.append(" ")
        elif text[i] == '"':
            m = re.compile(_STR).match(text, i)
            if not m:
                return None, None
            strs.append(m.group(0)[1:-1]); out.append('""'); i = m.end()
        else:
            out.append(text[i]); i += 1
    return "".join(out), strs


def vocabulary(code):
    return dict(system=set(re.findall(r"\$[A-Za-z_][\w$]*", code)),
                macros=set(re.findall(r"`[A-Za-z_]\w*", code)),
                scope=set(re.findall(r"([A-Za-z_]\w*)\s*::", code)),
                dotted=set(re.findall(r"([A-Za-z_]\w*)\s*(?:\[[^\]\n]*\]\s*)*\.(?![0-9])", code)),
                idents=set(re.findall(r"[A-Za-z_]\w*", code)),
                keywords={k for k in FORBIDDEN_KEYWORDS if re.search(r"\b" + k + r"\b", code)},
                n_class=len(re.findall(r"\bclass\b", code)))


def allowlist_scan(text: str, original: str) -> list[str]:
    """Reasons for rejection; empty when the text stays inside the original file's vocabulary."""
    why = []
    if len(text.encode("utf-8", "replace")) > MAX_SOURCE_BYTES:
        return ["file larger than 1 MiB"]
    if re.search(r"[^\x09\x0a\x0d\x20-\x7e]", text):
        why.append("non-ASCII or control character")
    code, strs = _strip(text)
    if code is None:
        return why + ["unterminated or multi-line string literal"]
    ocode, _ = _strip(original)
    v, o = vocabulary(code), vocabulary(ocode)
    for name, label in (("system", "system task or function not used by the original scoreboard"),
                        ("macros", "compiler directive or macro not used by the original scoreboard"),
                        ("scope", "scope resolution (::) on a name the original does not scope"),
                        ("keywords", "forbidden keyword")):
        extra = sorted(v[name] - o[name])
        if extra:
            why.append(f"{label}: {', '.join(extra[:8])}")
    heads = sorted(v["dotted"] - o["idents"] - {"this", "super"})
    if heads:
        why.append("dotted reference through a name that does not occur in the original (hierarchical reference): " + ", ".join(heads[:8]))
    if "$" in re.sub(r"\$[A-Za-z_][\w$]*", "", code):
        why.append("'$' outside a system-task name")
    if re.search(r"`(?![A-Za-z_])", code):
        why.append("backtick not followed by a macro name (token pasting, `\", `\\)")
    if "\\" in code:
        why.append("backslash outside a string literal (escaped identifier or line continuation)")
    if v["n_class"] != o["n_class"]:
        why.append(f"{v['n_class']} class declarations; the original has {o['n_class']}")
    for s in strs:
        if re.search(r"[$`]", s) or re.search(r"\\[^nt\"\\]", s):
            why.append("string literal with '$', backtick or an escape other than \\n \\t \\\" \\\\"); break
    for s in strs:
        hit = [m for m in STRING_FORBIDDEN if m in s]
        if hit:
            why.append("string literal contains a replay protocol marker: " + ", ".join(hit)); break
    return why


# ------------------------------------------------------------------------------------------------
# Layer C: docker
# ------------------------------------------------------------------------------------------------
def docker_status():
    """(ok, detail). ok means: docker answers and the pinned image is present."""
    try:
        r = subprocess.run(["docker", "image", "inspect", "--format", "{{.Id}}", IMAGE], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, f"docker not usable: {type(e).__name__}: {e}"
    if r.returncode != 0:
        return False, f"image {IMAGE} not present (docker build -t {IMAGE} docker): {r.stderr.strip()[:200]}"
    return True, r.stdout.strip()


def _docker(args, script, name, timeout, mem, cpus, pids, extra=()):
    """Run `bash -c script` in a locked-down container. Returns (rc or None on timeout, stdout bytes)."""
    cmd = ["docker", "run", "--rm", "--name", name, "--network", "none", "--read-only", "--ipc", "none",
           "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--memory", mem, "--memory-swap", mem,
           "--cpus", cpus, "--pids-limit", pids, "--user", f"{os.getuid()}:{os.getgid()}",
           "--env", "HOME=/nonexistent", "--workdir", "/"] + list(extra) + list(args) + [IMAGE, "bash", "-c", script]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout, env={"PATH": os.environ.get("PATH", "/usr/bin:/bin:/usr/local/bin")})
        return r.returncode, r.stdout[:MAX_STDOUT_BYTES + 1]
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", name], capture_output=True)
        return None, b""


def sources_digest():
    """Hash of every replay source that goes into a sandbox build (the original scoreboard included) and of
    this file. A cached binary or node-count baseline is valid only for the digest it was built under."""
    import hashlib
    _, incdirs, files = RP.version_sources("master")
    paths = {pathlib.Path(f).resolve() for f in files}
    for d in incdirs:
        paths |= {p.resolve() for p in pathlib.Path(d).rglob("*") if p.is_file() and p.suffix in (".sv", ".svh", ".v", ".vh")}
    h = hashlib.sha256(pathlib.Path(__file__).read_bytes())
    for p in sorted(paths):
        h.update(str(p.relative_to(ROOT)).encode()); h.update(p.read_bytes())
    return h.hexdigest()


def stage_sources(stage: pathlib.Path, scoreboard: pathlib.Path):
    """Copy exactly the replay sources into `stage`, with `scoreboard` in the place of the artifact file.

    Returns the verilator argument list (paths as seen inside the container, under /src)."""
    if stage.exists():
        shutil.rmtree(stage)
    defines, incdirs, files = RP.version_sources("master")

    def put(p):
        p = pathlib.Path(p).resolve()
        d = stage / p.relative_to(ROOT)
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(scoreboard if p == ART_SB.resolve() else p, d)
    for f in files:
        put(f)
    for d in incdirs:
        for p in pathlib.Path(d).rglob("*"):
            if p.is_file() and p.suffix in (".sv", ".svh", ".v", ".vh"):
                put(p)
    assert (stage / ART_SB.resolve().relative_to(ROOT)).read_bytes() == scoreboard.read_bytes()
    rel = lambda p: "/src/" + str(pathlib.Path(p).resolve().relative_to(ROOT))
    return [f"+define+{d}" for d in defines] + [f"+incdir+{rel(d)}" for d in incdirs] + [rel(f) for f in files]


VL_COMMON = ["--timing", "--timescale", "1ns/1ps", "-Wno-fatal", "-Wno-lint", "-Wno-style", "--top-module", "replay_tb",
             "-DUVM", "-DUVM_NO_DPI"]
# Node types of the Verilator syntax tree that a scoreboard has no use for (Layer B).
AST_FORBIDDEN = ["CSTMTUSER", "CEXPRUSER", "CSTMT", "CEXPR", "UCSTMT", "UCFUNC", "SYSTEMT", "SYSTEMF", "FOPEN", "FOPENMCD", "FCLOSE",
                 "FFLUSH", "FGETC", "FGETS", "FREAD", "FSCANF", "SSCANF", "FSEEK", "FTELL", "FREWIND", "FERROR", "FEOF",
                 "FUNGETC", "READMEM", "WRITEMEM", "VALUEPLUSARGS", "TESTPLUSARGS", "DUMPCTL", "STOP", "FINISH",
                 "DISPLAY", "PRINTTIMESCALE", "TIMEFORMAT"]


def ast_counts(counts_txt: pathlib.Path):
    """Parse the output of `grep -o '"type":"X"' tree.json | sort | uniq -c` (produced in the container)."""
    counts = dict.fromkeys(AST_FORBIDDEN, 0)
    for line in counts_txt.read_text(errors="replace").splitlines():
        m = re.fullmatch(r'\s*(\d+)\s+"type"\s*:\s*"([A-Z0-9_]+)"', line)
        if m and m.group(2) in counts:
            counts[m.group(2)] = int(m.group(1))
    return counts


def build(work: pathlib.Path, scoreboard: pathlib.Path, do_binary=True):
    """Parse (and, if do_binary, compile) in the sandbox. Returns dict(ok, why, ast, exe_dir).

    Build products are written to the scratch mount, which is the only writable host directory; its
    size is measured before it is deleted and compared with MAX_SCRATCH_BYTES. A tmpfs for the build
    products was tried and abandoned: tmpfs pages count against the memory limit and the compiler was
    killed."""
    work = pathlib.Path(work).resolve()
    stage, scratch, objro = work / "src", work / "scratch", work / "obj"
    for d in (scratch, objro):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
    vargs = stage_sources(stage, scoreboard)
    q = lambda xs: " ".join("'" + x.replace("'", "'\\''") + "'" for x in xs)
    script = ("set -u; mkdir -p /scratch/ast /scratch/obj; "
              f"verilator --json-only --json-only-output /scratch/ast/tree.json --json-only-meta-output /scratch/ast/meta.json -Mdir /scratch/ast {q(VL_COMMON + vargs)} > /tmp/ast.log 2>&1; "
              "rc=$?; tail -c 20000 /tmp/ast.log > /scratch/ast.log; "
              "if [ $rc -eq 0 ] && [ -f /scratch/ast/tree.json ]; then grep -o '\"type\"[ ]*:[ ]*\"[A-Z0-9_]*\"' /scratch/ast/tree.json | sort | uniq -c > /scratch/ast_counts.txt; echo AST_RC=0; else echo AST_RC=1; fi; rm -rf /scratch/ast; ")
    if do_binary:
        script += (f"verilator --binary -j {BUILD_CPUS} -Mdir /scratch/obj -o replay_tb -CFLAGS -O0 -MAKEFLAGS OPT_FAST=-O0 -MAKEFLAGS OPT_SLOW=-O0 -MAKEFLAGS OPT_GLOBAL=-O0 "
                   f"{q(VL_COMMON + vargs)} > /tmp/build.log 2>&1; rc=$?; tail -c 20000 /tmp/build.log > /scratch/build.log; "
                   "if [ $rc -eq 0 ] && [ -x /scratch/obj/replay_tb ]; then cp /scratch/obj/replay_tb /scratch/replay_tb; echo BUILD_RC=0; else echo BUILD_RC=1; fi; du -sk /scratch/obj | cut -f1 > /scratch/obj_kb.txt; rm -rf /scratch/obj")
    rc, out = _docker(["-v", f"{stage}:/src:ro", "-v", f"{scratch}:/scratch", "--tmpfs", f"/tmp:rw,exec,size={BUILD_TMPFS},mode=1777"],
                      script, "eb-build-" + uuid.uuid4().hex[:12], BUILD_TIMEOUT_S, BUILD_MEM, BUILD_CPUS, BUILD_PIDS)
    res = dict(ok=False, why=None, ast=None, exe_dir=None)
    if rc is None:
        res["why"] = f"build exceeded {BUILD_TIMEOUT_S} s and was killed"; return res
    if rc in (125, 126, 127):
        res["why"] = f"docker could not start the container (exit {rc})"; res["infra"] = True; return res
    text = out.decode("utf-8", "replace")
    try:
        size = 1024 * int((scratch / "obj_kb.txt").read_text().strip())
    except (OSError, ValueError):
        size = 0
    if size > MAX_SCRATCH_BYTES:
        res["why"] = f"build wrote {size} bytes of scratch; limit {MAX_SCRATCH_BYTES}"; return res
    errs = lambda f: [l[:240] for l in ((scratch / f).read_text(errors="replace") if (scratch / f).exists() else "").splitlines() if "%Error" in l or "error:" in l][:4]
    if "AST_RC=0" not in text or not (scratch / "ast_counts.txt").is_file():
        res["why"] = "does not parse: " + (" | ".join(errs("ast.log")) or f"container exit {rc}"); return res
    res["ast"] = ast_counts(scratch / "ast_counts.txt")
    if do_binary:
        exe = scratch / "replay_tb"
        if "BUILD_RC=0" not in text or not exe.is_file():
            res["why"] = "does not compile: " + (" | ".join(errs("build.log")) or f"container exit {rc} (out of memory, tmpfs full, or timeout)")
            log = (scratch / "build.log").read_text(errors="replace") if (scratch / "build.log").exists() else ""
            # The compiler being killed or the tmpfs filling up is a fault of the grading host, not of the submission.
            res["infra"] = (not errs("build.log")) or any(m in log for m in ("Killed signal", "No space left", "Cannot allocate memory", "out of memory"))
            return res
        shutil.copyfile(exe, objro / "replay_tb"); os.chmod(objro / "replay_tb", 0o555)
        res["exe_dir"] = objro
    shutil.rmtree(scratch, ignore_errors=True)
    shutil.rmtree(stage, ignore_errors=True)
    res["ok"] = True
    return res


# ------------------------------------------------------------------------------------------------
# Narrow interface: one trace in, one verdict out
# ------------------------------------------------------------------------------------------------
VERDICT_RE = re.compile(r"VERDICT (ACCEPT|REJECT)((?: [a-z_]+=-?\d{1,10})+)")
VERDICT_KEYS = {"n_items", "n_compared", "n_matched", "n_ignored", "n_checker_err", "n_harness_err", "last_cycle", "completed"}


def parse_verdict(stdout: bytes):
    """Strict parse. Exactly one line containing VERDICT, of the testbench's form (ACCEPT or REJECT followed
    by key=integer fields that include VERDICT_KEYS; the testbench may add fields), else SANDBOX_ERROR."""
    if len(stdout) > MAX_STDOUT_BYTES:
        return dict(verdict="SANDBOX_ERROR", why="output larger than the cap")
    lines = [l for l in stdout.decode("utf-8", "replace").splitlines() if "VERDICT" in l]
    m = VERDICT_RE.fullmatch(lines[0].strip()) if len(lines) == 1 else None
    fields = dict(kv.split("=") for kv in m.group(2).split()) if m else {}
    if not m or not VERDICT_KEYS <= set(fields):
        return dict(verdict="SANDBOX_ERROR", why=f"{len(lines)} line(s) containing VERDICT; exactly one well-formed line is required")
    return dict(verdict=m.group(1), **{k: int(v) for k, v in fields.items()})


def write_rtr(trace_path, dest: pathlib.Path, pwm_en_at=None, cfg_at=None):
    """The replay testbench's input file for one trace (same content as harness/replay/replay.py: run)."""
    cfg, cycles = RP.read_trace(trace_path)
    pre, masks = RP.plan_writes(cfg, cycles, pwm_en_at, cfg_at)
    with open(dest, "w") as f:
        f.write(" ".join(str(cfg[k]) for k in RP.CFG_KEYS) + f" {len(cycles)} {pre}\n")
        for c, m in zip(cycles, masks):
            f.write(f"{c[0]} {c[1]} {c[2]} {m}\n")


def run_one(exe_dir: pathlib.Path, rtr: pathlib.Path):
    script = (f"timeout {RUN_TIMEOUT_S} /obj/replay_tb +trace=/in/t.rtr +UVM_VERBOSITY=UVM_MEDIUM +UVM_NO_RELNOTES 2>&1 "
              f"| head -c {MAX_STDOUT_BYTES + 1}")
    rc, out = _docker(["-v", f"{exe_dir}:/obj:ro", "-v", f"{rtr}:/in/t.rtr:ro"], script,
                      "eb-run-" + uuid.uuid4().hex[:12], RUN_TIMEOUT_S + 60, RUN_MEM, RUN_CPUS, RUN_PIDS)
    if rc is None:
        return dict(verdict="SANDBOX_ERROR", why="run exceeded the time limit and was killed")
    return parse_verdict(out)


def run_many(exe_dir, jobs, tmp: pathlib.Path):
    """jobs: list of (trace_path, kwargs). Returns verdict dicts in order. One container per trace."""
    rtrs = []
    for i, (path, kw) in enumerate(jobs):
        d = tmp / f"{i:05d}"; d.mkdir()
        write_rtr(path, d / "t.rtr", **kw); rtrs.append(d / "t.rtr")
    with concurrent.futures.ThreadPoolExecutor(PARALLEL_RUNS) as ex:
        return list(ex.map(lambda r: run_one(exe_dir, r), rtrs))


# ------------------------------------------------------------------------------------------------
# UNSAFE fallback (no container). Only on an explicit flag; see grade.py.
# ------------------------------------------------------------------------------------------------
def unsafe_build(work: pathlib.Path, scoreboard: pathlib.Path):
    stage, obj = work / "src", work / "obj_unsafe"
    vargs = [a.replace("/src/", str(stage) + "/") for a in stage_sources(stage, scoreboard)]
    obj.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["verilator", "--binary", "-j", str(os.cpu_count() or 4), "-Mdir", str(obj), "-o", "replay_tb", "-CFLAGS", "-O1"] + VL_COMMON + vargs,
                       capture_output=True, text=True, timeout=BUILD_TIMEOUT_S)
    if r.returncode != 0 or not (obj / "replay_tb").exists():
        return dict(ok=False, why="does not compile: " + " | ".join([l for l in (r.stdout + r.stderr).splitlines() if "%Error" in l][:4]), exe_dir=None, ast=None)
    return dict(ok=True, why=None, exe_dir=obj, ast=None)


def unsafe_run_many(exe_dir, jobs, tmp: pathlib.Path):
    out = []
    for i, (path, kw) in enumerate(jobs):
        rtr = tmp / f"{i:05d}.rtr"; write_rtr(path, rtr, **kw)
        try:
            r = subprocess.run([str(exe_dir / "replay_tb"), f"+trace={rtr}", "+UVM_VERBOSITY=UVM_MEDIUM", "+UVM_NO_RELNOTES"],
                               capture_output=True, timeout=RUN_TIMEOUT_S, cwd=tmp, env={})
            out.append(parse_verdict(r.stdout + r.stderr))
        except subprocess.TimeoutExpired:
            out.append(dict(verdict="SANDBOX_ERROR", why="timeout"))
    return out
