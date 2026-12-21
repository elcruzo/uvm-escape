#!/usr/bin/env python3
"""The ScoreboardBench pilot: every (setup, instance) pair once, sandboxes on one host, at most N trials at a time.

  pilot.py --setups bench/runner/setups/{bare,tapeout}-*.json --instances ID ... --host tanuki --jobs 6 --out ~/agent-work/sbb-run/pilot

Each trial is `trial.py --label pilot`; its record is under <out>/runs/. A setup whose route cannot serve (no key, no credit, a
blocked route) ends as infra_fault at no cost and stays in the records. Summary: <out>/PILOT_SUMMARY.json and the console.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import pathlib
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent


def one(setup, iid, host, out):
    t0 = time.time()
    p = subprocess.run([sys.executable, str(HERE / "trial.py"), "--instance", iid, "--setup", setup, "--attempt", "1", "--host", host,
                        "--label", "pilot", "--runs-dir", str(out / "runs")], capture_output=True, text=True, timeout=3 * 3600)
    try:
        r = json.loads(p.stdout)
    except ValueError:
        r = {"status": "harness_error", "stderr": p.stderr[-600:]}
    r.update(setup=pathlib.Path(setup).stem, instance=iid, seconds=round(time.time() - t0, 1))
    (out / "pilot.log").open("a").write(json.dumps(r) + "\n")
    print(json.dumps({k: r.get(k) for k in ("setup", "instance", "status", "passed", "reward", "cost_usd", "route", "end", "seconds")}), flush=True)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--setups", nargs="+", required=True); ap.add_argument("--instances", nargs="+", required=True)
    ap.add_argument("--host", default="tanuki"); ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--out", default=str(pathlib.Path.home() / "agent-work/sbb-run/pilot"))
    a = ap.parse_args()
    out = pathlib.Path(a.out).expanduser(); out.mkdir(parents=True, exist_ok=True)
    pairs = [(s, i) for i in a.instances for s in a.setups]          # interleaved: setups alternate over time
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        res = list(ex.map(lambda p: one(p[0], p[1], a.host, out), pairs))
    (out / "PILOT_SUMMARY.json").write_text(json.dumps(res, indent=1))
    print(f"{len(res)} trials; " + ", ".join(f"{k}: {sum(1 for r in res if r.get('status') == k)}" for k in sorted({r.get('status') for r in res})))


if __name__ == "__main__":
    sys.exit(main())
