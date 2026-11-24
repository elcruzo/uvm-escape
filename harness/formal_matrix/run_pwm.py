#!/usr/bin/env python3
"""Runner entry for pwm_matrix (experiment E09, prototype).  Registers the PWM sources with
run_mx.py (not edited) and runs one stage.

  run_pwm.py NAME DEPTH [--checker-dir DIR] [--solver yices] [--timeout S] [-D ...] [-P NAME=VALUE ...]
"""
import argparse, json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_mx as RM  # noqa: E402
ROOT = RM.ROOT
RM.SOURCES["pwm_matrix"] = lambda cdir: [ROOT / "spec/pwm_spec_oracle.sv", cdir / "pwm_checker_master.sv",
                                          HERE / "pwm_matrix.sv"]
RM.CHECKER_DEFAULT["pwm_matrix"] = ROOT / "checker_models"

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("name"); ap.add_argument("depth", type=int)
    ap.add_argument("--checker-dir"); ap.add_argument("--solver", default="yices")
    ap.add_argument("--timeout", type=int); ap.add_argument("-D", action="append", default=[])
    ap.add_argument("-P", action="append", default=[])
    a = ap.parse_args()
    r = RM.run(a.name, a.depth, "pwm_matrix", a.checker_dir, a.solver, a.timeout, a.D, a.P)
    print(json.dumps(r, indent=1))
    sys.exit(2 if r["status"] == "VOID" else 0)
