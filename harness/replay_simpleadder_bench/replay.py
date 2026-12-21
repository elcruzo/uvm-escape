#!/usr/bin/env python3
"""Replay a list of simpleadder operations through the real, unmodified simpleadder UVM classes.

Input (JSON):  {"ops": [{"a": 0..3, "b": 0..3, "y": 0..7 or null}, ...]}   1 to 16 operations
  a, b   operands the tutorial's driver applies (its own driver class, unmodified)
  y      the result frame the design returns for this operation; null: the design returns no frame
         for this operation (en_o stays 0). A missing "y" means the correct sum a + b.

The design is a playback copy of simpleadder.v (bench_dut.v): same timing, result set by "y".
Output (JSON on stdout): the verdict of the real checker (UVM_ERROR and UVM_FATAL counts at the end of
the simulation), the number of compare() calls, and the frames seen on the pins.

    python3 harness/replay_simpleadder_bench/replay.py ops.json --checker orig|sigasi [--build]
"""
from __future__ import annotations
import argparse, json, pathlib, re, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
CHECKERS = ("orig", "sigasi")
MAX_OPS = 16


def exe(checker):
    return ROOT / "build/replay_simpleadder_bench" / checker / "Vsimpleadder_tb_top"


def build(checker):
    subprocess.run(["bash", str(HERE / "build.sh"), checker], check=True, stdout=subprocess.DEVNULL)
    return exe(checker)


def _int(x):
    """An int for a JSON integer or an integral JSON number (1.0); else None. Booleans are refused."""
    if isinstance(x, bool):
        return None
    if isinstance(x, int):
        return x
    if isinstance(x, float) and x.is_integer():
        return int(x)
    return None


def parse_ops(obj):
    """List of (a, b, y or None) or raise ValueError with the reason."""
    if not isinstance(obj, dict) or not isinstance(obj.get("ops"), list):
        raise ValueError('expected an object {"ops": [...]}')
    ops = obj["ops"]
    if not 1 <= len(ops) <= MAX_OPS:
        raise ValueError(f"1 to {MAX_OPS} operations")
    out = []
    for k, o in enumerate(ops):
        if not isinstance(o, dict) or set(o) - {"a", "b", "y"}:
            raise ValueError(f"op {k}: an object with keys a, b and optionally y")
        a, b = _int(o.get("a")), _int(o.get("b"))
        if not (type(a) is int and type(b) is int and 0 <= a <= 3 and 0 <= b <= 3):
            raise ValueError(f"op {k}: a and b are integers 0..3")
        y = (_int(o["y"]) if o["y"] is not None else None) if "y" in o else a + b
        if "y" in o and o["y"] is not None and y is None:
            raise ValueError(f"op {k}: y is an integer 0..7 or null")
        if y is not None and not (type(y) is int and 0 <= y <= 7):
            raise ValueError(f"op {k}: y is an integer 0..7 or null")
        out.append((a, b, y))
    return out


def plusargs(ops):
    args = [f"+NOPS={len(ops)}"]
    nf = 0
    for k, (a, b, y) in enumerate(ops):
        args += [f"+A{k}={a}", f"+B{k}={b}"]
        if y is None:
            nf |= 1 << k
        else:
            args.append(f"+Y{k}={y}")
    return args + [f"+NOFRAME={nf}"]


def pin_frames(log):
    """Operations and result frames read from the pin log (negedge samples), independent of the UVM classes."""
    ops, frames, ip, fp, a, b, y = [], [], 0, 0, 0, 0, 0
    for m in re.finditer(r"^PIN t=(\d+) en_i=(\w) ina=(\w) inb=(\w) en_o=(\w) out=(\w)$", log, re.M):
        t, en_i, ina, inb, en_o, out = int(m[1]), m[2], m[3], m[4], m[5], m[6]
        if en_i == "1":
            a, b, ip = int(ina == "1") << 1, int(inb == "1") << 1, 1
        elif ip == 1:
            a |= int(ina == "1"); b |= int(inb == "1"); ip = 0; ops.append(dict(t=t, a=a, b=b))
        if fp == 0 and en_o == "1":
            y, fp = int(out == "1") << 2, 1
        elif fp == 1:
            y |= int(out == "1") << 1; fp = 2
        elif fp == 2:
            y |= int(out == "1"); fp = 0; frames.append(dict(t=t, y=y))
    return ops, frames


def run(ops, checker, timeout=60):
    if checker not in CHECKERS:
        raise ValueError(f"checker is one of {CHECKERS}")
    x = exe(checker)
    if not x.is_file():
        raise FileNotFoundError(f"{x} is absent: run harness/replay_simpleadder_bench/build.sh {checker}")
    p = subprocess.run([str(x), "+UVM_TESTNAME=bench_test", "+UVM_NO_RELNOTES", *plusargs(ops)],
                       capture_output=True, text=True, timeout=timeout)
    res = [l for l in p.stdout.splitlines() if l.startswith("RESULT ")]
    if not res:
        return dict(verdict="INVALID", reason="no RESULT line", returncode=p.returncode, tail=p.stdout[-800:])
    r = {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", res[-1])}
    pops, frames = pin_frames(p.stdout)
    cmp_t = [int(t) for t in re.findall(r"^CMP t=(\d+)$", p.stdout, re.M)]
    ok = r["uvm_error"] == 0 and r["uvm_fatal"] == 0
    return dict(verdict="ACCEPT" if ok else "REJECT", checker=checker, uvm_error=r["uvm_error"], uvm_fatal=r["uvm_fatal"],
                n_compared=r["compares"], compare_times=cmp_t, pin_ops=pops, pin_frames=frames, returncode=p.returncode)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ops"); ap.add_argument("--checker", required=True, choices=CHECKERS)
    ap.add_argument("--build", action="store_true", help="build the simulator first (needs Verilator)")
    a = ap.parse_args(argv)
    if a.build or not exe(a.checker).is_file():
        build(a.checker)
    ops = parse_ops(json.loads(pathlib.Path(a.ops).read_text()))
    print(json.dumps(run(ops, a.checker), indent=1))


if __name__ == "__main__":
    sys.exit(main())
