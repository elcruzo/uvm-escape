#!/usr/bin/env python3
"""Necessity of each patch, and the clocking hazard: builds with patches removed.

  patch_experiments.py master|eg [--only front,get,if,nostatic,bare] [--runs 20]

Each experiment builds into its own directory build/csrng_replay_<version>_x<name>/ (deleted
afterwards unless --keep), with CSRNG_REPLAY_OPT=-O0, under the shared build lock. Output:
validation/PATCH_EXPERIMENTS_<version>.txt.

  front     no patch at all, then the push_pull_agent patch only: Verilator front-end errors
  get       (master) scoreboard patch reduced to the `disabled` part: C++ compile error
  if        csrng_if.sv unpatched: the binary builds; a Generate trace is run --runs times
  nostatic  all patches, testbench compiled without its static readers of the clocking blocks
            (+define+REPLAY_NO_STATIC_CB); the probe processes remain
  bare      neither static readers nor probe processes (+define+REPLAY_NO_PROBES as well): the
            clocking hazard of SETTLED.md Section 6, and what the liveness check reports
"""
from __future__ import annotations
import argparse, collections, os, pathlib, re, shutil, subprocess, sys, tempfile
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import replay, tracegen as G  # noqa: E402
T = replay.T
OUT = []


def emit(s=""):
    print(s, flush=True)
    OUT.append(s)


def try_build(version, tag, **kw):
    try:
        return replay.build(version, tag=tag, **kw), ""
    except SystemExit as e:
        return None, str(e)


def errors(msg, n=6):
    out = []
    for l in msg.splitlines():
        if "%Error" in l or "error:" in l:
            l = re.sub(r"/\S*/(build|artifacts|third_party|harness)/", r"\1/", l)
            out.append(l[:230])
    return out[:n], len(out)


def raw_runs(exe, trace, runs, extra=()):
    text, meta = replay.prepare(trace)
    with tempfile.NamedTemporaryFile("w", suffix=".rtr", delete=False) as f:
        f.write(text)
        path = f.name
    res = []
    for _ in range(runs):
        r = subprocess.run([str(exe), f"+trace={path}", *extra], capture_output=True, text=True, cwd=exe.parent)
        out = r.stdout + r.stderr
        m = re.search(r"^COUNTERS (.*)$", out, re.M)
        c = {k: int(v) for k, v in (kv.split("=") for kv in m.group(1).split())} if m else None
        res.append((r.returncode, c))
    os.unlink(path)
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("version", choices=["master", "eg"])
    ap.add_argument("--only", default="front,get,if,nostatic,bare")
    ap.add_argument("--runs", type=int, default=20)
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    v = a.version
    os.environ["CSRNG_REPLAY_OPT"] = "-O0"
    only = a.only.split(",")
    base = replay.build(v)   # the regular engine, for concretisation
    legal = replay.concretise(G.legal_stream(v, glens=(1, 2)), v, base)
    emit(f"# CSRNG replay patch experiments, version={v} (Verilator 5.050)")
    if "front" in only:
        exe, msg = try_build(v, "_xfront", skip=("push_pull_agent", "csrng_if", "csrng_scoreboard"))
        e, n = errors(msg, 4)
        emit(f"FRONT     no patch: build {'succeeded' if exe else 'failed'}; {n} error lines; first:")
        for l in e: emit(f"FRONT       {l}")
        exe, msg = try_build(v, "_xfront", skip=("csrng_if", "csrng_scoreboard"))
        e, n = errors(msg, 4)
        emit(f"FRONT     push_pull_agent patch only: build {'succeeded' if exe else 'failed'}; {n} error lines; first:")
        for l in e: emit(f"FRONT       {l}")
        if not a.keep: shutil.rmtree(ROOT / f"build/csrng_replay_{v}_xfront", ignore_errors=True)
    if "get" in only and v == "master":
        full = (HERE / "patches/csrng_scoreboard.master.patch").read_text()
        hunks = re.split(r"(?m)^(?=@@ )", full)
        part = hunks[0] + "".join(h for h in hunks[1:] if "cs_item_v" not in h)
        pf = ROOT / "build/csrng_scoreboard.master.disabled_only.patch"
        pf.write_text(part)
        exe, msg = try_build(v, "_xget", skip={"csrng_scoreboard": str(pf)})
        log = (ROOT / f"build/csrng_replay_{v}_xget/build.log")
        txt = log.read_text() if log.exists() else msg
        e, n = errors(txt, 6)
        emit(f"GET       scoreboard patch without the fifo-get part: build {'succeeded' if exe else 'failed'}; {n} error lines; first:")
        for l in e: emit(f"GET         {l}")
        pf.unlink()
        if not a.keep: shutil.rmtree(ROOT / f"build/csrng_replay_{v}_xget", ignore_errors=True)
    if "if" in only:
        exe, msg = try_build(v, "_xif", skip=("csrng_if",))
        if exe is None:
            e, n = errors(msg, 6)
            emit(f"IF        csrng_if.sv unpatched: build failed; {n} error lines; first:")
            for l in e: emit(f"IF          {l}")
        else:
            rs = raw_runs(exe, legal, a.runs)
            c = collections.Counter("exit %d, %s" % (rc, "complete" if (cn and cn["finished"]) else "no COUNTERS line / incomplete")
                                    for rc, cn in rs)
            emit(f"IF        csrng_if.sv unpatched: build succeeded; legal stream (Instantiate, Generate 1, Generate 2, "
                 f"Uninstantiate) run {a.runs} times: {dict(c)}")
            rs2 = raw_runs(base, legal, a.runs)
            c2 = collections.Counter("exit %d, %s" % (rc, "complete" if (cn and cn["finished"]) else "incomplete") for rc, cn in rs2)
            emit(f"IF        patched engine, same trace, {a.runs} times: {dict(c2)}")
        if not a.keep: shutil.rmtree(ROOT / f"build/csrng_replay_{v}_xif", ignore_errors=True)
    if "nostatic" in only:
        exe, msg = try_build(v, "_nostatic", defines_extra=("REPLAY_NO_STATIC_CB",))
        if exe is None:
            emit("NOSTATIC  build failed: " + msg[:300])
        else:
            for extra, name in (((), "probe processes compiled in"),):
                rs = raw_runs(exe, legal, a.runs, extra)
                sig = collections.Counter()
                for rc, cn in rs:
                    if cn is None:
                        sig[f"exit {rc}, no COUNTERS line"] += 1
                    else:
                        sig[f"exit {rc} items={cn['n_items']} mon_cmd={cn['mon_cmd']}/{cn['pin_cmd']} mon_gb={cn['mon_gb']}/{cn['pin_gb']} "
                            f"mon_es={cn['mon_es']}/{cn['pin_es']} status_ok={cn['n_status_ok']} words_ok={cn['n_words_ok']} "
                            f"cb_cmd={cn['cb_cmd']} edges={cn['n_clk_edges']}"] += 1
                emit(f"NOSTATIC  no static clocking-block reference in the testbench, {name}, {a.runs} runs: {dict(sig)}")
        if not a.keep: shutil.rmtree(ROOT / f"build/csrng_replay_{v}_nostatic", ignore_errors=True)
    if "bare" in only:
        # neither the static readers nor the probe processes: only the monitors read the clocking blocks
        exe, msg = try_build(v, "_bare", defines_extra=("REPLAY_NO_STATIC_CB", "REPLAY_NO_PROBES"))
        if exe is None:
            emit("BARE      build failed: " + msg[:300])
        else:
            rs = raw_runs(exe, legal, a.runs)
            sig = collections.Counter()
            for rc, cn in rs:
                sig["no COUNTERS line" if cn is None else
                    f"exit {rc} items={cn['n_items']} mon_cmd={cn['mon_cmd']}/{cn['pin_cmd']} mon_gb={cn['mon_gb']}/{cn['pin_gb']} "
                    f"mon_es={cn['mon_es']}/{cn['pin_es']} status_ok={cn['n_status_ok']} words_ok={cn['n_words_ok']}"] += 1
            emit(f"BARE      no static reader and no probe process, {a.runs} runs (items written / handshakes on the pins): {dict(sig)}")
            import json
            text, meta = replay.prepare(legal)
            res = replay.simulate(exe, text, meta)
            emit(f"BARE      verdict of replay.py for that binary and trace: {res['verdict']}; invalid_reason: {res.get('invalid_reason')}")
            import glob
            hs = sorted(glob.glob(str(exe.parent / "Vreplay_tb_push_pull_if*__0.cpp")))
            emit(f"BARE      (object files are deleted after the build; generated-code evidence: build/csrng_hazard, SETTLED.md Section 6)")
        if not a.keep: shutil.rmtree(ROOT / f"build/csrng_replay_{v}_bare", ignore_errors=True)
    # A partial run (--only) replaces the lines of its own kinds and keeps the others.
    f = HERE / f"validation/PATCH_EXPERIMENTS_{v}.txt"
    kinds = {l.split()[0] for l in OUT if not l.startswith("#")}
    old = [l for l in (f.read_text().splitlines() if f.exists() else [])
           if not l.startswith("#") and l.split() and l.split()[0] not in kinds]
    f.write_text("\n".join([OUT[0]] + old + OUT[1:]) + "\n")
