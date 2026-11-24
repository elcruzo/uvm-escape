#!/usr/bin/env python3
"""Replay many SPI Host traces in one invocation and return a JSON list.

  batch.py [--version master|eg] [--jobs N] [--items] [replay options] TRACE [TRACE ...]
  batch.py [--version master|eg] --spec FILE     # FILE: JSON list, or '-' for stdin

The binary is built (or found cached) once per version; each trace is then one short run of the
cached simulator binary (build/spi_host_replay_<version>/replay_tb), dispatched from a thread pool
of --jobs workers (default 2; the machine rule is at most two heavy processes). Results keep the
input order and have the shape of replay.py's JSON, plus the key "trace". Without --version each
trace is replayed on the version named in its header.

Spec file entries: either a path string, or an object
  {"trace": PATH, "version": "master"|"eg", "clk_period_ps": P, "en_scb": 0|1, "write_d": bool,
   "status_read": [LINE, ...], "eot_at": LINE, "pin_order": ORDER, "cont": bool,
   "build_variant": "ps"|"nocb"}
Every key except "trace" is optional and overrides the command-line default for that entry.

Python API:
  import batch
  results = batch.run_many(specs, version=None, jobs=2, items=False, **default_options)
where a spec is a path, a strace.Trace object, or a dict as above ("trace" may be a Trace).
"""
from __future__ import annotations
import argparse, concurrent.futures as cf, json, pathlib, sys, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import replay  # noqa: E402
T = replay.T

PREP_KEYS = ("write_d", "status_read", "eot_at")
SIM_KEYS = ("clk_period_ps", "en_scb", "pin_order", "cont")


def run_many(specs, version=None, jobs=2, items=False, timeout=600, **defaults):
    exes = {}
    norm = []
    for s in specs:
        s = dict(s) if isinstance(s, dict) else {"trace": s}
        tr = s["trace"]
        s["_name"] = None if isinstance(tr, T.Trace) else str(tr)
        try:
            s["_tr"] = tr if isinstance(tr, T.Trace) else T.read(tr)
            s["_ver"] = s.get("version") or version or s["_tr"].cfg["version"]
            s["_var"] = s.get("build_variant", defaults.get("build_variant", ""))
        except Exception as e:   # a bad trace must not abort the batch
            s["_err"] = f"{type(e).__name__}: {e}"
        norm.append(s)
    for s in norm:   # build each needed binary once, before the pool starts
        if "_err" not in s and (s["_ver"], s["_var"]) not in exes:
            exes[(s["_ver"], s["_var"])] = replay.build(s["_ver"], variant=s["_var"])

    def one(s):
        if "_err" in s:
            res = {"verdict": "HARNESS_ERROR", "log_tail": s["_err"]}
        else:
            try:
                prep = {k: (s[k] if k in s else defaults[k]) for k in PREP_KEYS if k in s or k in defaults}
                sim = {k: (s[k] if k in s else defaults[k]) for k in SIM_KEYS if k in s or k in defaults}
                text, meta = replay.prepare(s["_tr"], s["_ver"], **prep)
                res = replay.simulate(exes[(s["_ver"], s["_var"])], text, meta, timeout=timeout, **sim)
            except Exception as e:
                res = {"verdict": "HARNESS_ERROR", "log_tail": f"{type(e).__name__}: {e}", "version": s.get("_ver")}
        if not items:
            res.pop("items", None); res.pop("bytes", None)
        res["trace"] = s["_name"]
        return res

    with cf.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        return list(ex.map(one, norm))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("traces", nargs="*")
    ap.add_argument("--spec", help="JSON list of traces / per-trace option objects ('-' = stdin)")
    ap.add_argument("--version", choices=["master", "eg"])
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--items", action="store_true")
    ap.add_argument("--clk-period-ps", type=int, default=10000)
    ap.add_argument("--en-scb", type=int, default=1, choices=[0, 1])
    ap.add_argument("--no-write-d", action="store_true")
    ap.add_argument("--stats", action="store_true", help="print traces per second on stderr")
    a = ap.parse_args()
    specs = list(a.traces)
    if a.spec:
        specs += json.load(sys.stdin if a.spec == "-" else open(a.spec))
    t0 = time.time()
    res = run_many(specs, a.version, a.jobs, a.items, clk_period_ps=a.clk_period_ps, en_scb=a.en_scb,
                   write_d=not a.no_write_d)
    dt = time.time() - t0
    json.dump(res, sys.stdout, indent=1); print()
    if a.stats:
        print(f"{len(res)} traces in {dt:.2f} s = {len(res) / dt:.1f} traces/s (jobs={a.jobs}, includes build check)",
              file=sys.stderr)
    sys.exit(0 if all(r["verdict"] in ("ACCEPT", "REJECT") for r in res) else 2)
