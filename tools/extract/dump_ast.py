#!/usr/bin/env python3
"""Dump the Verilator AST of the PATTGEN replay build (original monitor and scoreboard classes
as elaborated with the real UVM library) to build/extract_ast/<version>.tree.json.

  .venv/bin/python tools/extract/dump_ast.py [master|eg|master@<variant of t6.py>]

The source list, include path and defines are those of harness/replay_pattgen/replay.py
(version_sources); the patched monitor copy is produced by replay.patched_monitor in the private
directory build/extract_ast/<version>/. Nothing under harness/replay_pattgen/ or
build/pattgen_replay_* is written.
"""
import pathlib, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "harness/replay_pattgen"))
import replay  # noqa: E402


def main(version="master"):
    out = ROOT / "build/extract_ast"
    name, version = version.replace("@", "_"), version.split("@")[0]
    mdir = out / name
    mdir.mkdir(parents=True, exist_ok=True)
    defines, incdirs, files = replay.version_sources(version)
    incdirs = [replay.patched_monitor(version, mdir)] + incdirs
    if name != version:      # changed sources of a T6 variant come first in the include path
        incdirs = [ROOT / "build/extract_t6" / name.split("_", 1)[1] / "src"] + incdirs
    version = name
    cmd = ["verilator", "--json-only", "--timing", "--timescale", "1ns/1ps", "-Wno-fatal", "-Wno-lint",
           "-Wno-style", "--top-module", "replay_tb", "-Mdir", str(mdir), "-DUVM", "-DUVM_NO_DPI",
           "--json-only-output", str(out / f"{version}.tree.json"),
           "--json-only-meta-output", str(out / f"{version}.tree.meta.json")]
    cmd += [f"+define+{d}" for d in defines] + [f"+incdir+{d}" for d in incdirs] + [str(f) for f in files]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    (out / f"{version}.dump.log").write_text(" ".join(cmd) + "\n" + r.stdout + r.stderr)
    print(f"exit {r.returncode} in {time.time() - t0:.1f} s; log {out / (version + '.dump.log')}")
    return r.returncode


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
