#!/usr/bin/env python3
"""A replay run that ends without a verdict says why. The regeneration on tanuki stopped on "replay engine returned
HARNESS_ERROR: " with nothing after the colon: the engine had printed nothing, and simulate() dropped its exit status, so a
process killed by the kernel (for example out of memory) left no trace. Drives replay.simulate with fake engines.

  python3 harness/replay_pattgen/test_simulate_exit.py
"""
import os
import pathlib
import stat
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "bench/graders"), str(HERE.parents[1] / "tools")]
import replay as RP   # noqa: E402

FAKES = {"killed": "#!/bin/sh\nkill -9 $$\n", "exits_3": "#!/bin/sh\necho 'UVM_FATAL nothing to replay' >&2\nexit 3\n",
         "verdict": "#!/bin/sh\necho 'VERDICT ACCEPT n_items=1 n_compared=1 n_matched=1'\n"}


def fake(d, name):
    p = pathlib.Path(d) / name
    p.write_text(FAKES[name])
    p.chmod(p.stat().st_mode | stat.S_IXUSR)
    return p


def main():
    fails = []
    with tempfile.TemporaryDirectory() as d:
        r = RP.simulate(fake(d, "killed"), "x\n", {})
        if not (r["verdict"] == "HARNESS_ERROR" and "REPLAY_EXIT -9 (signal 9)" in r["log_tail"]):
            fails.append(("a killed engine names the signal", r))
        r = RP.simulate(fake(d, "exits_3"), "x\n", {})
        if not (r["verdict"] == "HARNESS_ERROR" and "REPLAY_EXIT 3" in r["log_tail"] and "UVM_FATAL" in r["log_tail"]):
            fails.append(("a failing engine keeps its stderr and exit status", r))
        r = RP.simulate(fake(d, "verdict"), "x\n", {})
        if r["verdict"] != "ACCEPT" or "REPLAY_EXIT" in str(r):
            fails.append(("a verdict is parsed as before", r))
    for f in fails:
        print("FAIL", f)
    print(f"{3 - len(fails)} of 3 hold")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
