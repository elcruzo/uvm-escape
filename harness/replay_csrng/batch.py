#!/usr/bin/env python3
"""Replay many CSRNG traces in one invocation and return a JSON list.

  batch.py [--version master|eg] [--jobs N] [--items] [replay options] TRACE [TRACE ...]
  batch.py [--version master|eg] --spec FILE     # FILE: JSON list, or '-' for stdin

The binary is built (or found cached) once per version; each trace is then one short run of the
cached simulator binary (build/csrng_replay_<version>/replay_tb), dispatched from a thread pool
of --jobs workers (default 2; the machine rule is at most two heavy processes). Results keep the
input order and have the shape of replay.py's JSON, plus the key "trace". Verdicts: ACCEPT,
REJECT, TIMEOUT (no checker report, but the real bench could not end the test: "would_timeout"),
INVALID.

Spec file entries: either a path string, or an object
  {"trace": PATH, "version": "master"|"eg", "concretise": bool | "scoreboard", "drive_mid": bool,
   "act_before": bool, "arb_same": bool, "at": {"NAME": LINE}}
Every key except "trace" is optional and overrides the command-line default for that entry.
Without --version the version of each trace is its `version` header key.

Python API:
  import batch
  results = batch.run_many(specs, version=None, jobs=2, items=False, **default_options)
where a spec is a path, a ctrace.Trace object, or a dict as above ("trace" may be a Trace).
"""
from __future__ import annotations
import argparse, concurrent.futures as cf, json, pathlib, sys, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import replay  # noqa: E402
T = replay.T

OPT_KEYS = ("drive_mid", "act_before", "arb_same", "at")


def run_many(specs, version=None, jobs=2, items=False, concretise=False, timeout=600, **defaults):
    exes = {}
    specs = [s if isinstance(s, dict) else {"trace": s} for s in specs]
    loaded = []
    for s in specs:  # read every trace and build each needed binary once, before the pool starts
        try:
            tr = s["trace"] if isinstance(s["trace"], T.Trace) else T.read(s["trace"])
            ver = s.get("version", version) or tr.cfg["version"]
            if ver not in exes:
                exes[ver] = replay.build(ver)
            loaded.append((tr, ver, None))
        except Exception as e:  # a bad trace must not abort the batch
            loaded.append((None, s.get("version", version), f"{type(e).__name__}: {e}"))

    def one(job):
        spec, (tr, ver, err) = job
        name = None if isinstance(spec["trace"], T.Trace) else str(spec["trace"])
        if err is None:
            try:
                opts = dict(defaults); opts.update({k: spec[k] for k in OPT_KEYS if k in spec})
                cz = spec.get("concretise", concretise)
                if cz:
                    tr = replay.concretise(tr, ver, exes[ver], history="scoreboard" if cz == "scoreboard" else "reference")
                text, meta = replay.prepare(tr, ver, opts.pop("at", None))
                res = replay.simulate(exes[ver], text, meta, timeout=timeout, **opts)
            except (Exception, SystemExit) as e:
                err = f"{type(e).__name__}: {e}"
        if err is not None:
            res = {"verdict": "INVALID", "invalid_reason": "harness error: " + err, "version": ver}
        if not items:
            res.pop("items", None)
        res["trace"] = name
        return res

    with cf.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        return list(ex.map(one, zip(specs, loaded)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("traces", nargs="*")
    ap.add_argument("--spec", help="JSON list of traces / per-trace option objects ('-' = stdin)")
    ap.add_argument("--version", choices=["master", "eg"])
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--items", action="store_true")
    ap.add_argument("--concretise", action="store_true")
    ap.add_argument("--drive-mid", action="store_true")
    ap.add_argument("--act-before", action="store_true")
    ap.add_argument("--arb-same", action="store_true")
    ap.add_argument("--at", action="append", metavar="NAME=LINE")
    ap.add_argument("--stats", action="store_true", help="print traces per second on stderr")
    a = ap.parse_args()
    specs = list(a.traces)
    if a.spec:
        specs += json.load(sys.stdin if a.spec == "-" else open(a.spec))
    t0 = time.time()
    res = run_many(specs, a.version, a.jobs, a.items, a.concretise, drive_mid=a.drive_mid,
                   act_before=a.act_before, arb_same=a.arb_same, at=replay.parse_at(a.at))
    dt = time.time() - t0
    json.dump(res, sys.stdout, indent=1); print()
    if a.stats:
        print(f"{len(res)} traces in {dt:.2f} s = {len(res) / dt:.1f} traces/s (jobs={a.jobs}, "
              f"includes build check)", file=sys.stderr)
    sys.exit(0 if all(r["verdict"] in ("ACCEPT", "REJECT", "TIMEOUT") for r in res) else 2)
