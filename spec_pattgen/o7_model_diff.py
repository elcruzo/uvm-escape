#!/usr/bin/env python3
"""Where the O7 fix changes a verdict: the pre-fix and the fixed Python model on test_oracle_equiv.py's trace families (every
parameter set, both documentation versions). Every change must be a trace the pre-fix model stopped judging (`late`) that the
fixed model reports, and a legal reading (ACCEPT) must stay clean.

  o7_model_diff.py PREFIX_MODEL_DIR [--n N] [--seed S]
"""
import argparse
import collections
import importlib.util
import random
import sys

import pattgen_spec_model as NEW
import test_oracle_equiv as EQ


def load_old(d):
    spec = importlib.util.spec_from_file_location("pattgen_spec_model_prefix", f"{d}/pattgen_spec_model.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m          # dataclasses look their module up while the class is built
    spec.loader.exec_module(m)
    return m


def traces(rng, ver, pset, n):
    p = NEW._params(pset)
    for _ in range(n):
        cfg = EQ.rand_cfg(rng, p["PREDIV_W"])
        en, E, F = EQ.rand_enable(rng, cfg, p)
        pc, pd, dn, kw = EQ.legal(rng, cfg, en, E, F, ver, p)
        yield "ACCEPT", cfg, en, dn, pc, pd, None
        yield "RANDOM", cfg, en, [int(rng.random() < 0.1) for _ in en], [rng.getrandbits(1) for _ in en], [rng.getrandbits(1) for _ in en], None
        pc2, pd2 = list(pc), list(pd)
        s = rng.randrange(len(en))
        for t in range(s, min(len(en), s + rng.randrange(1, 6))):
            pc2[t], pd2[t] = rng.getrandbits(1), rng.getrandbits(1)
        changed = [t for t in range(len(en)) if (pc2[t], pd2[t]) != (pc[t], pd[t])]
        yield "NOISE", cfg, en, dn, pc2, pd2, (changed, E, F)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prefix"); ap.add_argument("--n", type=int, default=300); ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    OLD, rng = load_old(a.prefix), random.Random(a.seed)
    tally, bad = collections.Counter(), []
    for pset in EQ.PARAM_SETS:
        for ver in ("master", "earlgrey"):
            for kind, cfg, en, dn, pc, pd, noise in traces(rng, ver, pset, a.n):
                o, nw = OLD.judge(cfg, en, dn, pc, pd, ver, **pset), NEW.judge(cfg, en, dn, pc, pd, ver, **pset)
                same = (o.spec == nw.spec and o.req == nw.req and o.sid == nw.sid)
                if same:
                    tally[(kind, "same")] += 1
                    continue
                if kind == "ACCEPT" and nw.first_viol is not None:
                    bad.append(("legal reading rejected", ver, pset, cfg, nw.req_ids, nw.first_viol))
                elif o.first_viol is None and nw.first_viol is not None:
                    tally[(kind, "now reported" + (" (pre-fix stopped judging)" if o.late else " (pre-fix judged it clean!)"))] += 1
                    if not o.late:
                        # accepted only if the report falls on a cycle the noise changed (the noise-free reading is legal)
                        hit = noise is not None and nw.first_viol in noise[0]
                        tally[(kind, "  of which reported on a noise-changed cycle")] += hit
                        if not hit:
                            bad.append(("newly reported, not on a noise-changed cycle", ver, pset, cfg, nw.req_ids, nw.first_viol, noise))
                elif o.first_viol is not None and nw.first_viol is None:
                    tally[(kind, "no longer reported")] += 1
                    bad.append(("violation lost", ver, pset, cfg, o.req_ids, o.first_viol))
                else:
                    tally[(kind, "other change (first cycle, ids or silent layer)")] += 1
    for k, v in sorted(tally.items()):
        print(f"{k[0]:7s} {k[1]:55s} {v}")
    for b in bad[:12]:
        print("CHECK", b)
    print(f"{len(bad)} changes to examine")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
