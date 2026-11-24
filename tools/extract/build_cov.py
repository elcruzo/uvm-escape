#!/usr/bin/env python3
"""Private coverage-instrumented copy of the PATTGEN replay build.

  .venv/bin/python tools/extract/build_cov.py [master|eg]

Same sources, include path, defines and patch as harness/replay_pattgen/replay.py; added:
--coverage-line and a Verilator configuration file that switches coverage off for every file
outside artifacts/opentitan_pattgen/ and the patched monitor copy. The replica package
harness/replay_pattgen/<version>/pattgen_env_pkg.sv stays on: it includes pattgen_scoreboard.sv,
and a coverage_off rule for the including file also silences the included file (first build of
2026-11-24: no coverage point in pattgen_scoreboard.sv). Output directory:
build/extract_cov/<version>/ (binary replay_tb; the generated C++ is kept for the inspection of
tools/extract/cxx_inventory.py). Nothing under harness/replay_pattgen/ or build/pattgen_replay_*
is written.
"""
import pathlib, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "harness/replay_pattgen"))
import replay  # noqa: E402


def main(version="master"):
    mdir = ROOT / "build/extract_cov" / version
    mdir.mkdir(parents=True, exist_ok=True)
    defines, incdirs, files = replay.version_sources(version)
    incdirs = [replay.patched_monitor(version, mdir)] + incdirs
    vlt = mdir / "cov.vlt"
    vlt.write_text('`verilator_config\n'
                   'coverage_off -file "*/third_party/*"\n'
                   'coverage_off -file "*/harness/replay_pattgen/common/*"\n'
                   'coverage_off -file "*/harness/replay_pattgen/gen/*"\n'
                   'coverage_off -file "*/harness/replay_pattgen/*/cip_base_pkg.sv"\n'
                   'coverage_off -file "*/harness/replay_pattgen/*/dv_lib_pkg.sv"\n')
    cmd = ["verilator", "--binary", "--timing", "-j", "2", "--coverage-line",
           "--timescale", "1ns/1ps", "-Wno-fatal", "-Wno-lint", "-Wno-style",
           "--top-module", "replay_tb", "-Mdir", str(mdir), "-o", "replay_tb", "-DUVM",
           "-DUVM_NO_DPI", "-CFLAGS", "-O1"]
    cmd += [f"+define+{d}" for d in defines] + [f"+incdir+{d}" for d in incdirs]
    cmd += [str(vlt)] + [str(f) for f in files]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    (mdir / "build.log").write_text(" ".join(cmd) + "\n" + r.stdout + r.stderr)
    print(f"exit {r.returncode} in {time.time() - t0:.0f} s; binary {(mdir / 'replay_tb').exists()}")
    return r.returncode


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
