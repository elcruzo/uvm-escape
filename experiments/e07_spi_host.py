#!/usr/bin/env python3
"""Experiment E07: conformance of the OpenTitan SPI Host UVM checker with the documentation.

  e07_spi_host.py calib   [--n 300] [--seed 7]   oracle and real classes against the unmodified RTL
  e07_spi_host.py formal  [--only NAME ...]      product-machine stages (harness/formal_spi_host)
  e07_spi_host.py classes                        directed escape classes on RTL recordings (replay + oracle)
  e07_spi_host.py mutants [--n 200]              realisation of the mechanisms as RTL mutants
  e07_spi_host.py controls                       dead / vacuous checks: control experiments
  e07_spi_host.py report                         tables (results/e07/tables.md, summary.json)

Outputs: results/e07/. Report: docs/RESULTS_E07.md.
"""
from __future__ import annotations
import argparse, concurrent.futures as cf, json, pathlib, random, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness/formal_spi_host"))
import e07lib as L  # noqa: E402
OUT = ROOT / "results/e07"

# Oracle settings. "default" is the most permissive reading and the only one on which an escape
# is counted; every other entry is a labelled stricter reading or a calibration aid.
PARAM_SETS = {
    "default": {},
    "stretch0": {"STRETCH": 0},          # exact SCK phases (blind spot 11.3 of requirements.md)
    "skew0": {"SD_SKEW": 0},             # sd_o[0] forced on the whole default window
    "eot1": {"EOT_CHECK": 1},            # harness deadline imported (rule 11.4)
    "rxamb0": {"RX_AMB": 0},
    "strict": {"STRICT": 1},
}


def lat_first(cfg):
    """Lines from the first COMMAND write to the fall of csb on the unmodified RTL (SETTLED.md Q7)."""
    reset = all(cfg.get(k, 0) == 0 for k in ("cpol", "cpha", "fullcyc", "csnlead", "csntrail", "csnidle", "clkdiv"))
    return 1 if reset else 1 + (cfg["csnidle"] + 1) * (cfg["clkdiv"] + 1)


def _calib_one(job):
    variant, space, i, cfg = job
    tr = L.rtl(cfg, variant)
    f, r = L.falls_rises(tr)
    cm = [k for k, _ in tr.events("C")]
    rec = dict(i=i, cfg=cfg, lines=len(tr.lines), cmd=cm, fall=f, rise=r,
               lat=[a - b for a, b in zip(f, cm)],
               stall=int(any(l[5] or l[6] for l in tr.lines)))
    for name, p in PARAM_SETS.items():
        rec[name] = L.judge(tr, variant, **p)
    rec["other_doc"] = L.judge(tr, "eg" if variant == "master" else "master")
    rec["lat1"] = L.judge(tr, variant, CMD_LAT_DEF=1)
    rec["latcfg"] = L.judge(tr, variant, CMD_LAT_DEF=lat_first(cfg))
    rec["port"] = L.port(tr, variant)
    rec["port_reg"] = L.port(tr, variant, reg_only=1)
    rec["port_intended_lead"] = L.port(tr, variant, intended=1)["verdict"]
    rec["_tr"] = tr
    return rec


def calib(n, seed):
    summary = {}
    for variant in ("master", "eg"):
        L.R.build(variant)
        for space in ("reg", "rest"):
            rng = random.Random(f"{seed}/{variant}/{space}")
            jobs = [(variant, space, i, L.rand_cfg(rng, space)) for i in range(n)]
            t0 = time.time()
            with cf.ThreadPoolExecutor(3) as ex:
                recs = list(ex.map(_calib_one, jobs))
            rep = L.replay_many([r["_tr"] for r in recs], variant, jobs=2)
            for r, p in zip(recs, rep):
                r["replay"] = L.slim(p)
                del r["_tr"]
            key = f"{variant}_{space}"
            s = dict(n=n, seed=seed, wall_s=round(time.time() - t0, 1),
                     two_cmd=sum(len(r["cmd"]) == 2 for r in recs),
                     no_verdict=sum(not r["default"]["has_verdict"] for r in recs),
                     oracle_cfg_oob=sum(r["default"]["cfg_oob"] for r in recs),
                     stall=sum(r["stall"] for r in recs),
                     port_reject=sum(r["port"]["verdict"] != "ACCEPT" for r in recs),
                     port_oob=sum(bool(r["port"]["cfg_oob"] or r["port"]["scn_oob"]) for r in recs),
                     port_reg_oob=sum(bool(r["port_reg"]["scn_oob"]) for r in recs),
                     port_race=sum(bool(r["port"]["race_id"]) for r in recs),
                     port_intended_lead_reject=sum(r["port_intended_lead"] != "ACCEPT" for r in recs),
                     replay_reject=sum(r["replay"]["verdict"] != "ACCEPT" for r in recs),
                     replay_seq_ok=sum(bool(r["replay"]["sequence_order_ok"]) for r in recs),
                     replay_race_free=sum(bool(r["replay"]["race_free"]) for r in recs),
                     replay_regsub=sum(bool(r["replay"]["regression_subslice"]) for r in recs),
                     n_compared_min=min(r["replay"]["n_compared"] for r in recs),
                     n_compared_bad=sum(r["replay"]["n_compared"] != r["port"]["n_compared"] for r in recs),
                     n_ignored_max=max(r["replay"]["n_ignored"] for r in recs),
                     lat_first_ok=sum(r["lat"][0] == lat_first(r["cfg"]) for r in recs if r["lat"]),
                     lat_second=sorted({r["lat"][1] for r in recs if len(r["lat"]) == 2})[:12])
            for name in list(PARAM_SETS) + ["other_doc", "lat1", "latcfg"]:
                ids = sorted({x for r in recs for x in r[name]["silent"]})
                s[name] = dict(spec_viol=sum(bool(r[name]["spec"]) for r in recs),
                               spec_ids={x: sum(x in r[name]["spec"] for r in recs)
                                         for x in sorted({x for r in recs for x in r[name]["spec"]})},
                               silent_viol=sum(bool(r[name]["silent"]) for r in recs),
                               silent_ids={x: sum(x in r[name]["silent"] for r in recs) for x in ids})
            summary[key] = s
            (OUT / f"calib_{key}.json").write_text(json.dumps(dict(summary=s, records=recs), indent=1))
            print(key, json.dumps(s), flush=True)
    (OUT / "calib_summary.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--n", type=int, default=300); ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--only", nargs="*"); ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.cmd == "calib":
        calib(a.n, a.seed)
    else:
        import e07_stages
        getattr(e07_stages, a.cmd)(a)
