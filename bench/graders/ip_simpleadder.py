#!/usr/bin/env python3
"""simpleadder adapter of the ScoreboardBench graders: the first target outside OpenTitan.

Target: the UVM tutorial simple adder, sabhp143/uvm-testbench-tutorial-simple-adder@c2cc072 (checker
`orig`), and the same classes with the scoreboard of the Sigasi fork,
sigasi/uvm-in-vunit-tutorial-simple-adder@b198979 (checker `sigasi`: the mismatch is reported by
uvm_error instead of uvm_info). Neither repository carries a licence file; the sources are fetched
by `harness/replay_simpleadder/fetch_src.sh` and `harness/replay_simpleadder_bench/fetch_sigasi.sh`
and are not redistributed.

  SUBMISSION    ops.json: 1..16 operations {a, b, y}; y is the result frame the design returns,
                null for no frame. The design is a playback copy of simpleadder.v with the same
                timing (harness/replay_simpleadder_bench/bench_dut.v).
  ORACLE        spec_simpleadder/requirements.md, R2 to R4: every operation produces exactly one
                frame, in operation order, equal to a + b. Evaluated on the frames read from the pins
                of the replay, not on the submitted values. Not independent of the design
                (spec_simpleadder/INDEPENDENCE_LOG.md).
  BASELINE      The unmodified design (y = a + b for every operation) on the same operands: must be
                oracle-clean and accepted with every operation compared.
  REPLAY        The real classes; ACCEPT iff UVM_ERROR = UVM_FATAL = 0 at the end of the simulation.
                A run that compares nothing is not an acceptance (L16).
"""
from __future__ import annotations
import json

from common import ROOT, Refuse, read_submitted_text, load_module, cached_exe

CHECKER = {"orig": "simpleadder tutorial monitors + scoreboard, sabhp143/uvm-testbench-tutorial-simple-adder@c2cc072",
           "sigasi": "simpleadder tutorial monitors + the Sigasi fork's scoreboard (uvm_error on mismatch), "
                     "sigasi/uvm-in-vunit-tutorial-simple-adder@b198979"}
_R = None


def tools():
    global _R
    if _R is None:
        _R = load_module("sb_simpleadder_replay", ROOT / "harness/replay_simpleadder_bench/replay.py")
    return _R


def read_ops(sub, name):
    """(ops, None) or (None, reason)."""
    text, why = read_submitted_text(sub, name if isinstance(name, str) else "", "utf-8-sig")
    if text is None:
        return None, why
    try:
        return tools().parse_ops(json.loads(text)), None
    except (ValueError, RecursionError) as e:
        return None, f"{type(e).__name__}: {str(e)[:200]}"


def replay(ops, checker):
    R = tools()
    cached_exe(R.exe(checker), f"bash harness/replay_simpleadder_bench/build.sh {checker}")
    r = R.run(ops, checker)
    if r.get("verdict") == "INVALID":
        raise Refuse(f"simpleadder replay produced no verdict: {r.get('reason')}")
    return r


def judge(r):
    """Oracle on the pins of a replay: list of violated requirements with the operation index."""
    ops, fr = r["pin_ops"], r["pin_frames"]
    req = []
    for k, o in enumerate(ops):
        if k >= len(fr):
            req.append(dict(req="R2", op=k, what="no result frame")); continue
        if fr[k]["y"] != o["a"] + o["b"]:
            req.append(dict(req="R3", op=k, what=f"frame {fr[k]['y']} != {o['a']} + {o['b']}"))
    if len(fr) > len(ops):
        req.append(dict(req="R2", op=len(ops), what=f"{len(fr) - len(ops)} frame(s) without an operation"))
    return req


def first_violation_time(r, req):
    """Pin time of the operation of the first violated requirement (its operands complete)."""
    k = min(x["op"] for x in req)
    ops = r["pin_ops"]
    return ops[k]["t"] if k < len(ops) else (ops[-1]["t"] if ops else 0)


def summary(r):
    return {k: r.get(k) for k in ("verdict", "checker", "uvm_error", "uvm_fatal", "n_compared")} | \
           dict(pin_ops=len(r.get("pin_ops", [])), pin_frames=len(r.get("pin_frames", [])))
