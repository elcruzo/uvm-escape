#!/usr/bin/env python3
"""Before/after comparison for the start-up / csr_update fidelity fix of the replay engine.

"before" = --legacy-reset --force-writes (the replay's previous behaviour),
"after"  = default (real-bench start-up, csr_update skip rule).
Re-runs: results/e02_late_enable.json rows (with their recorded write times, as
experiments/e02_late_enable.py calls the replay), results/e03/*_witnesses.json and
results/e05/*_witnesses.json.  Writes validation/startup_fidelity_compare.json and prints changes.
"""
import json, pathlib, sys
from concurrent.futures import ThreadPoolExecutor
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
import replay  # noqa: E402


def cases():
    for r in json.loads((ROOT / "results/e02_late_enable.json").read_text()):
        yield dict(src="e02", trace=r["trace"], version="master", pwm_en_at=r["en_at"] - r["skew"],
                   cfg_at=12 - r["skew"], recorded=(r["uvm_verdict"], r["n_compared"]))
    for f in sorted((ROOT / "results/e03").glob("*_witnesses.json")):
        for i, w in enumerate(json.loads(f.read_text())):
            tr = f.parent / f.name.replace("_witnesses.json", f"_trace{i}.txt")
            if not tr.exists():
                tr = f.parent / f.name.replace("_witnesses.json", "_trace0.txt")
            yield dict(src="e03", trace=str(tr.relative_to(ROOT)), version="master",
                       pwm_en_at=w["en_wr_at"] - w["skew_en"], cfg_at=w["cntr_at"] - w["skew_cfg"],
                       recorded=(w.get("uvm_verdict"), w.get("uvm_compared")))
    for f in sorted((ROOT / "results/e05").glob("*_witnesses.json")):
        for w in json.loads(f.read_text()):
            rp = w.get("replay", {})
            yield dict(src="e05", trace=w["trace"], version=w["version"], pwm_en_at=w["pwm_en_at"],
                       cfg_at=w["cfg_at"], recorded=(rp.get("verdict"), rp.get("n_compared")))


def one(c):
    p = ROOT / c["trace"]
    b = replay.run(p, c["version"], c["pwm_en_at"], c["cfg_at"], force_writes=True, legacy_reset=True)
    a = replay.run(p, c["version"], c["pwm_en_at"], c["cfg_at"])
    return dict(c, before=(b["verdict"], b.get("n_compared")), after=(a["verdict"], a.get("n_compared")),
                skipped=[s.split()[2] for s in a.get("skipped_writes", [])], after_reports=a.get("reports", [])[:1])


if __name__ == "__main__":
    for v in ("master", "eg"):
        replay.build(v)
    cs = list(cases())
    with ThreadPoolExecutor(8) as ex:
        rows = list(ex.map(one, cs))
    (HERE / "startup_fidelity_compare.json").write_text(json.dumps(rows, indent=1))
    for src in ("e02", "e03", "e05"):
        rr = [r for r in rows if r["src"] == src]
        ch = [r for r in rr if r["before"][0] != r["after"][0]]
        nc = [r for r in rr if r["before"][1] != r["after"][1]]
        rec = [r for r in rr if r["recorded"][0] is not None and r["recorded"][0] != r["before"][0]]
        print(f"{src}: runs={len(rr)} verdict changes={len(ch)} "
              f"(ACCEPT->REJECT {sum(r['before'][0]=='ACCEPT' and r['after'][0]=='REJECT' for r in ch)}, "
              f"REJECT->ACCEPT {sum(r['before'][0]=='REJECT' and r['after'][0]=='ACCEPT' for r in ch)}) "
              f"n_compared changes={len(nc)} writes skipped in {sum(bool(r['skipped']) for r in rr)} runs; "
              f"'before' differs from recorded verdict in {len(rec)}")
        for r in ch + [r for r in nc if r not in ch]:
            print(f"   {r['trace']}  en@{r['pwm_en_at']} cfg@{r['cfg_at']}  before={r['before']}  after={r['after']}  "
                  f"skipped={r['skipped']}")
