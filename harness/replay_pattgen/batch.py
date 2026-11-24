#!/usr/bin/env python3
"""Replay many PATTGEN traces in one invocation and return a JSON list.

  batch.py --version master|eg [--jobs N] [--items] [replay options] TRACE [TRACE ...]
  batch.py --version master|eg --spec FILE     # FILE: JSON list, or '-' for stdin

The binary is built (or found cached) once; the Python interpreter, the trace module and the
planner are loaded once; each trace is then one short run of the cached simulator binary
(build/pattgen_replay_<version>/replay_tb), dispatched from a thread pool of --jobs workers
(default 2; the machine rule is at most two heavy processes). Results keep the input order and
have the shape of replay.py's JSON, plus the key "trace".

Spec file entries: either a path string, or an object
  {"trace": PATH, "version": "master"|"eg", "chk_prediv": bool, "done_lag": N, "done_seen_at": C,
   "en_lead": N, "cfg_at": C, "agent_cfg_lag": N, "clear": bool, "disable": bool,
   "poll_at": [C, ...], "at": {"NAME": LINE or [LINE, ...]}}
Every key except "trace" is optional and overrides the command-line default for that entry.

Python API:
  import batch
  results = batch.run_many(specs, version="master", jobs=2, items=False, **default_options)
where a spec is a path, a ptrace.Trace object, or a dict as above ("trace" may be a Trace).
"""
from __future__ import annotations
import argparse, concurrent.futures as cf, json, pathlib, sys, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import replay  # noqa: E402
T = replay.T

PLAN_KEYS = ("done_lag", "done_seen_at", "en_lead", "cfg_at", "agent_cfg_lag", "clear", "disable", "poll_at", "at")


def run_many(specs, version="master", jobs=2, items=False, chk_prediv=False, timeout=600, **defaults):
    exes = {}

    def one(spec):
        if not isinstance(spec, dict):
            spec = {"trace": spec}
        opts = dict(defaults); opts.update({k: spec[k] for k in PLAN_KEYS if k in spec})
        ver = spec.get("version", version)
        tr = spec["trace"]
        name = None if isinstance(tr, T.Trace) else str(tr)
        try:
            trace = tr if isinstance(tr, T.Trace) else T.read(tr)
            text, meta = replay.prepare(trace, ver, spec.get("chk_prediv", chk_prediv), **opts)
            res = replay.simulate(exes[ver], text, meta, timeout=timeout)
        except Exception as e:  # a bad trace must not abort the batch
            res = {"verdict": "HARNESS_ERROR", "log_tail": f"{type(e).__name__}: {e}", "version": ver}
        if not items:
            res.pop("items", None)
        res["trace"] = name
        return res

    specs = list(specs)
    for s in specs:  # build each needed binary once, before the pool starts
        v = s.get("version", version) if isinstance(s, dict) else version
        if v not in exes:
            exes[v] = replay.build(v)
    with cf.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        return list(ex.map(one, specs))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("traces", nargs="*")
    ap.add_argument("--spec", help="JSON list of traces / per-trace option objects ('-' = stdin)")
    ap.add_argument("--version", default="master", choices=["master", "eg"])
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--items", action="store_true")
    ap.add_argument("--chk-prediv", action="store_true")
    ap.add_argument("--done-lag", type=int, default=replay.DONE_LAG_MIN)
    ap.add_argument("--en-lead", type=int, default=0)
    ap.add_argument("--cfg-at", type=int)
    ap.add_argument("--agent-cfg-lag", type=int, default=0)
    ap.add_argument("--at", action="append", metavar="NAME=LINE")
    ap.add_argument("--stats", action="store_true", help="print traces per second on stderr")
    a = ap.parse_args()
    specs = list(a.traces)
    if a.spec:
        specs += json.load(sys.stdin if a.spec == "-" else open(a.spec))
    t0 = time.time()
    res = run_many(specs, a.version, a.jobs, a.items, a.chk_prediv, done_lag=a.done_lag, en_lead=a.en_lead,
                   cfg_at=a.cfg_at, agent_cfg_lag=a.agent_cfg_lag, at=replay.parse_at(a.at))
    dt = time.time() - t0
    json.dump(res, sys.stdout, indent=1); print()
    if a.stats:
        print(f"{len(res)} traces in {dt:.2f} s = {len(res) / dt:.1f} traces/s (jobs={a.jobs}, "
              f"includes build check)", file=sys.stderr)
    sys.exit(0 if all(r["verdict"] in ("ACCEPT", "REJECT") for r in res) else 2)
