#!/usr/bin/env python3
"""Consistency of the ports' scenario flags with the independent trace analysis of the replay
engine (harness/replay_spi_host/replay.py::analyse; no simulation).

  .venv/bin/python checker_models/spi_host/xcheck/flag_check.py [--n N] [--seed S]

For N synthetic traces (gen.ideal, unchanged and mutated) and the validation recordings with their
perturbations, compared per condition:
  replay warning "O2" .. "O5", "N2", "N3", "O4/N4"   against  oob_id bits O2 .. O5, N2, N3, N4
  replay off_regression "R1" .. "R4", "O1/B1"        against  oob_id bits R1 .. R4 (REG_ONLY = 1), B1
The two analyses were written by different authors from INTERFACE.md / INTERFACE_CHECKER.md.
Known, intended differences are listed in the output legend.
"""
from __future__ import annotations
import argparse, collections, pathlib, random, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(HERE.parent), str(ROOT / "harness/replay_spi_host"), str(ROOT / "rtl_harness/spi_host")]
import spi_host_checker_model as PM   # noqa: E402
import gen as G                       # noqa: E402
import replay as RP                   # noqa: E402
import perturb as PERT                # noqa: E402
import strace as T                    # noqa: E402

PAIRS = [("O2", PM.O_O2), ("O3", PM.O_O3), ("O4", PM.O_O4), ("O5", PM.O_O5), ("N2", PM.O_N2), ("N3", PM.O_N3),
         ("N4", PM.O_N4), ("R1", PM.O_R1), ("R2", PM.O_R2), ("R3", PM.O_R3), ("R4", PM.O_R4), ("B1", PM.O_B1)]


def replay_set(tr):
    w, race, wiring_ok, sub, n = RP.analyse(tr)
    s = set()
    for x in w:
        if x.startswith("O4/N4"):
            s.add("N4")
        elif x.startswith("O4"):
            s.add("O4")
        elif x[:2] in ("O2", "O3", "O5", "N2", "N3"):
            s.add(x[:2])
    for x in sub:
        if x.startswith("O1/B1"):
            s.add("B1")
        elif x[:2] in ("R1", "R2", "R3", "R4"):
            s.add(x[:2])
    return s


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=20261124)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    traces = []
    for ver in ("master", "eg"):
        for p in sorted((ROOT / "harness/replay_spi_host/validation/traces" / ver).glob("*.txt")):
            tr = T.read(p)
            traces.append(tr)
            for fn in PERT.CLASSES.values():
                t = fn(tr)
                if t is not None:
                    traces.append(T.Trace(t.cfg, G.rewire(t.lines)))
    for i in range(a.n):
        cfg, lines, info = G.ideal(rng, G.rand_cfg(rng, wide=rng.random() < 0.1))
        if i % 4:
            cfg, lines, _ = G.mutate(rng, cfg, lines, info, names=[k for k in G.MUTATIONS if k != "cfg"])
        c = dict(T.CFG_DEFAULT); c.update(cfg)
        traces.append(T.Trace(c, G.rewire([tuple(l) for l in lines])))
    stat = collections.Counter()
    ex = {}
    for tr in traces:
        if tr.eot is None:
            stat["skipped: no eot"] += 1
            continue
        if any(i > tr.eot for i, _ in tr.events()):
            stat["skipped: events after eot (the replay analyses up to eot only)"] += 1
            continue
        m = PM.run(tr, "master", reg_only=1, hold=0)
        stat[("N5", "raised" if m.oob_id >> PM.O_N5 & 1 else "not raised")] += 1
        rs = replay_set(tr)
        for name, bit in PAIRS:
            a_, b_ = name in rs, bool(m.oob_id >> bit & 1)
            key = (name, "both" if a_ and b_ else "neither" if not (a_ or b_) else "replay only" if a_ else "port only")
            stat[key] += 1
            ex.setdefault(key, [(i, e) for i, e in tr.events()][:8])
    print(f"# flag_check.py n={a.n} seed={a.seed}: {len(traces)} traces")
    for k in sorted(stat, key=str):
        if not isinstance(k, tuple):
            print(k, stat[k])
    print("condition   both  neither  replay-only  port-only")
    for name, _ in PAIRS:
        print(f"{name:9s} {stat[(name, 'both')]:6d} {stat[(name, 'neither')]:8d} {stat[(name, 'replay only')]:12d} "
              f"{stat[(name, 'port only')]:10d}")
    print(f"N5 (no counterpart in the replay analysis): raised {stat[('N5', 'raised')]}, not raised {stat[('N5', 'not raised')]}")
    for k in sorted(ex, key=str):
        if k[1] in ("replay only", "port only"):
            print("example", k, ex[k])
