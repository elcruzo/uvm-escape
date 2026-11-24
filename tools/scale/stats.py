#!/usr/bin/env python3
"""ESCAPE corpus: manifest, summary statistics and committed sample (docs/SCALE_PLAN.md, items 5, 7).

  stats.py NAME [--sample 200] [--out results/scale_pilot]

Reads <data dir>/NAME/<campaign>/ and writes, under --out:
  MANIFEST_<NAME>.json   every data file with sha256 and size, tool versions, commit, seeds
  summary_<NAME>.json    the counts and rates below, each with its denominator
  tables_<NAME>.md       the same as tables
  sample_<NAME>/         a seeded random sample of run records with their traces and mutants
The manifest is also written to <data dir>/NAME/MANIFEST.json.

Rates. "Flagged valid run": label in {escape, accepted_uncompared, detected}. The three per-run
conditions hold for each: baseline specification-clean and accepted by the real classes; mutant
trace violates the specification layer under the default reading; replay through the real classes
with the bench timing of the configuration. Run-level intervals are 95 % percentile intervals of
a cluster bootstrap over mutants (2000 resamples, seed 1); mutant-level intervals are Wilson 95 %.
"""
from __future__ import annotations
import argparse, collections, gzip, json, math, pathlib, random, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scale_lib as SL  # noqa: E402

FLAGGED = ("escape", "accepted_uncompared", "detected")


def wilson(k, n, z=1.96):
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def cluster_boot(per_mutant, reps=2000, seed=1):
    """per_mutant: list of (numerator, denominator). 95 % percentile interval of sum(n)/sum(d)."""
    pm = [x for x in per_mutant if x[1] > 0]
    if not pm:
        return None
    rng = random.Random(seed)
    vals = []
    for _ in range(reps):
        s = [pm[rng.randrange(len(pm))] for _ in pm]
        d = sum(x[1] for x in s)
        vals.append(sum(x[0] for x in s) / d)
    vals.sort()
    return [round(vals[int(0.025 * reps)], 4), round(vals[int(0.975 * reps) - 1], 4)]


def rate(k, n):
    return dict(k=k, n=n, rate=round(k / n, 4) if n else None)


def summarise(d: pathlib.Path):
    meta = json.loads((d / "campaign.json").read_text())
    runs = SL.read_jsonl_gz(d / "runs.jsonl.gz")
    muts = [json.loads(l) for l in (d / "mutants.jsonl").read_text().splitlines() if l.strip()]
    base = [r for r in runs if r["design"] == "base"]
    mr = [r for r in runs if r["design"] != "base"]
    by_m = collections.defaultdict(list)
    for r in mr:
        by_m[r["design"]].append(r)
    lab = collections.Counter(r["label"] for r in mr)
    s = dict(campaign=d.name, ip=meta["ip"], version=meta["version"], generator=meta["generator"], seed=meta["seed"],
             n_configs=meta["n_configs"], strata=meta["strata"])
    # mutants
    real_m = [m for m in muts if m.get("operator") != "identity"]
    st = collections.Counter(m["build_status"] for m in real_m)
    compiled = [m for m in real_m if m["n_runs"] > 0]
    activated = [m for m in compiled if m["n_activated"] > 0]
    s["mutants"] = dict(generated=len(real_m), build_status=dict(st), compiled=len(compiled),
                        compile_rate=rate(len(compiled), len(real_m)),
                        activated=len(activated), activation_rate_of_compiled=rate(len(activated), len(compiled)),
                        not_activated=len(compiled) - len(activated),
                        candidates_available=meta.get("generator_info", {}).get("candidates"),
                        by_operator={op: dict(generated=sum(m["operator"] == op for m in real_m),
                                              compiled=sum(m["operator"] == op for m in compiled),
                                              activated=sum(m["operator"] == op for m in activated))
                                     for op in sorted({m["operator"] for m in real_m})})
    ident = [m for m in muts if m.get("operator") == "identity"]
    if ident:
        s["identity_round_trip"] = dict(runs=ident[0]["n_runs"], not_activated=ident[0]["labels"].get("not_activated", 0))
    # baseline
    s["baseline"] = dict(runs=len(base), labels=dict(collections.Counter(r["label"] for r in base)),
                         by_stratum={st_: dict(collections.Counter(r["label"] for r in base if r["stratum"] == st_))
                                     for st_ in meta["strata"]},
                         n_compared_zero=sum(1 for r in base if not (r["real"].get("n_compared") or 0)))
    # runs
    mr = [r for r in mr if not r["design"].startswith("y_identity")]
    lab = collections.Counter(r["label"] for r in mr)
    s["runs"] = dict(total=len(mr), labels=dict(sorted(lab.items())),
                     activated=sum(bool(r["activated"]) for r in mr),
                     run_activation_rate=rate(sum(bool(r["activated"]) for r in mr), sum(r["activated"] is not None for r in mr)))
    nf = sum(lab[x] for x in FLAGGED)
    pm = lambda key: [(sum(r["label"] == key for r in rs), sum(r["label"] in FLAGGED for r in rs)) for rs in by_m.values()]
    s["flagged_valid_runs"] = dict(
        n=nf,
        escape=dict(rate(lab["escape"], nf), ci95_cluster=cluster_boot(pm("escape"))),
        accepted_uncompared=dict(rate(lab["accepted_uncompared"], nf), ci95_cluster=cluster_boot(pm("accepted_uncompared"))),
        detected=dict(rate(lab["detected"], nf), ci95_cluster=cluster_boot(pm("detected"))))
    s["by_stratum"] = {}
    for st_ in meta["strata"]:
        l2 = collections.Counter(r["label"] for r in mr if r["stratum"] == st_)
        n2 = sum(l2[x] for x in FLAGGED)
        s["by_stratum"][st_] = dict(runs=sum(l2.values()), flagged_valid=n2, escape=rate(l2["escape"], n2),
                                    accepted_uncompared=rate(l2["accepted_uncompared"], n2), detected=rate(l2["detected"], n2),
                                    labels=dict(sorted(l2.items())))
    # mutant level
    fm = {m: rs for m, rs in by_m.items() if any(r["label"] in FLAGGED for r in rs) and not m.startswith("y_identity")}
    n_esc = sum(any(r["label"] == "escape" for r in rs) for rs in fm.values())
    n_unc = sum(any(r["label"] == "accepted_uncompared" for r in rs) and not any(r["label"] == "escape" for r in rs) for rs in fm.values())
    n_alldet = sum(all(r["label"] == "detected" for r in rs if r["label"] in FLAGGED) for rs in fm.values())
    n_nodet = sum(not any(r["label"] == "detected" for r in rs) for rs in fm.values())
    # over the configurations whose baseline is accepted (a rejected baseline says nothing about the mutant)
    okb = lambda r: r.get("baseline", {}).get("label") == "agreed_legal"
    never_rej = [m for m, rs in by_m.items() if not m.startswith("y_identity") and any(okb(r) and r["trace_sha256"] for r in rs) and
                 all(r["real"]["verdict"] != "REJECT" for r in rs if okb(r))]
    nr_act = [m for m in never_rej if any(r["activated"] for r in by_m[m])]
    nr_flag = [m for m in nr_act if any(r["label"] in ("escape", "accepted_uncompared") for r in by_m[m])]
    s["mutant_level"] = dict(
        mutants_with_flagged_valid_run=len(fm),
        with_at_least_one_escape=dict(rate(n_esc, len(fm)), ci95_wilson=wilson(n_esc, len(fm))),
        with_accepted_uncompared_and_no_escape=dict(rate(n_unc, len(fm)), ci95_wilson=wilson(n_unc, len(fm))),
        detected_in_every_flagged_run=dict(rate(n_alldet, len(fm)), ci95_wilson=wilson(n_alldet, len(fm))),
        detected_in_no_flagged_run=dict(rate(n_nodet, len(fm)), ci95_wilson=wilson(n_nodet, len(fm))),
        never_rejected_by_real_classes=dict(n=len(never_rej), of_compiled=len(compiled), activated=len(nr_act),
                                            activated_with_accepted_violation=len(nr_flag)))
    # requirements
    req = collections.defaultdict(collections.Counter)
    for r in mr:
        if r["label"] in FLAGGED:
            for q in r["oracle"]["req_ids"]:
                req[q][r["label"]] += 1
    s["by_requirement"] = {q: dict(flagged_valid=sum(c.values()), detected=rate(c["detected"], sum(c.values())),
                                   escape=c["escape"], accepted_uncompared=c["accepted_uncompared"]) for q, c in sorted(req.items())}
    # operators
    opof = {m["id"]: m["operator"] for m in muts}
    ops = collections.defaultdict(collections.Counter)
    for r in mr:
        ops[opof.get(r["design"], "?")][r["label"]] += 1
    s["by_operator_runs"] = {op: dict(runs=sum(c.values()), flagged_valid=sum(c[x] for x in FLAGGED), escape=c["escape"],
                                      accepted_uncompared=c["accepted_uncompared"], detected=c["detected"],
                                      not_activated=c["not_activated"]) for op, c in sorted(ops.items())}
    # port against real classes, distinct evaluations only
    ev = [r for r in runs if r["evaluated"] and r["real"]["verdict"] in ("ACCEPT", "REJECT") and r["port"]]
    agree = sum((r["real"]["verdict"] == "REJECT") == r["port"]["reject"] for r in ev)
    acc = [r for r in ev if r["real"]["verdict"] == "ACCEPT" and not r["port"]["reject"]]
    s["port_vs_real"] = dict(distinct_evaluations=len(ev), verdict_agreement=rate(agree, len(ev)),
                             ci95_wilson=wilson(agree, len(ev)),
                             real_reject_port_accept=sum(r["real"]["verdict"] == "REJECT" and not r["port"]["reject"] for r in ev),
                             real_accept_port_reject=sum(r["real"]["verdict"] == "ACCEPT" and r["port"]["reject"] for r in ev),
                             n_compared_equal_when_both_accept=rate(sum(r["real"].get("n_compared") == r["port"]["n_compared"] for r in acc), len(acc)),
                             port_oob=sum(bool(r["flags"].get("port_oob")) for r in ev))
    s["throughput"] = dict(wall_seconds=meta["wall_seconds"], jobs=meta["jobs"], runs=meta["n_runs"],
                           distinct_evaluations=meta["n_distinct_evaluations"],
                           labelled_runs_per_second=round(meta["n_runs"] / meta["wall_seconds"], 2),
                           load_average_end=meta["load_average_end"], stages=meta["timing"])
    s["storage_bytes"] = {k: v["bytes"] for k, v in meta["files"].items()}
    s["storage_bytes"]["total"] = sum(v["bytes"] for v in meta["files"].values())
    s["storage_bytes"]["per_run"] = round(s["storage_bytes"]["total"] / meta["n_runs"], 1)
    return s, runs, muts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name"); ap.add_argument("--sample", type=int, default=200)
    ap.add_argument("--out", default=str(SL.ROOT / "results/scale_pilot"))
    a = ap.parse_args()
    root = SL.data_dir() / a.name
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    summ, manifest_files, all_runs = {}, {}, []
    campaigns = {}
    for d in sorted(p for p in root.iterdir() if p.is_dir() and (p / "campaign.json").exists()):
        s, runs, muts = summarise(d)
        summ[d.name] = s
        meta = json.loads((d / "campaign.json").read_text())
        campaigns[d.name] = {k: meta[k] for k in ("ip", "version", "generator", "seed", "cfg_tag", "n_configs", "n_mutants", "n_runs",
                                                  "n_distinct_evaluations", "repo_commit", "tools", "replay_binary_sha256",
                                                  "source_sha256", "generator_info")}
        for f in sorted(d.iterdir()):
            manifest_files[f"{d.name}/{f.name}"] = dict(sha256=SL.sha256_file(f), bytes=f.stat().st_size)
        all_runs += [(d.name, r) for r in runs]
    manifest = dict(corpus="ESCAPE corpus (working name)", name=a.name, format_version=1,
                    layout="<campaign>/{runs.jsonl.gz,traces.jsonl.gz,mutants.jsonl,configs.json,campaign.json}",
                    trace_encoding="one hexadecimal digit per line, columns as bits 3..0; sha256 over the canonical trace text",
                    total_bytes=sum(v["bytes"] for v in manifest_files.values()), total_runs=len(all_runs),
                    campaigns=campaigns, files=manifest_files)
    (root / "MANIFEST.json").write_text(json.dumps(manifest, indent=1, sort_keys=True))
    (out / f"MANIFEST_{a.name}.json").write_text(json.dumps(manifest, indent=1, sort_keys=True))
    (out / f"summary_{a.name}.json").write_text(json.dumps(summ, indent=1, sort_keys=True))
    # committed sample
    rng = random.Random(f"sample/{a.name}")
    pick = rng.sample(all_runs, min(a.sample, len(all_runs)))
    sd = out / f"sample_{a.name}"; sd.mkdir(exist_ok=True)
    traces = {}
    for c in {c for c, _ in pick}:
        want = {r["trace_sha256"] for cc, r in pick if cc == c}
        for t in SL.read_jsonl_gz(root / c / "traces.jsonl.gz"):
            if t["sha256"] in want:
                traces[(c, t["sha256"], t["cfg_id"])] = t
    SL.write_jsonl_gz(sd / "runs.jsonl.gz", [dict(r, campaign=c) for c, r in pick])
    SL.write_jsonl_gz(sd / "traces.jsonl.gz", [dict(t, campaign=c) for (c, _, _), t in sorted(traces.items())])
    # tables
    L = [f"# ESCAPE corpus, {a.name}: summary tables", "",
         f"Generated by `tools/scale/stats.py {a.name}`. Every rate is `k / n`. Data: `MANIFEST_{a.name}.json`.", ""]
    L += ["## 1. Mutants", "", "| Campaign | Generated | Compiled | Compile rate | Activated | Activation rate (of compiled) | Not activated |", "|---|---|---|---|---|---|---|"]
    for c, s in summ.items():
        m = s["mutants"]
        L.append(f"| {c} | {m['generated']} | {m['compiled']} | {m['compile_rate']['rate']} | {m['activated']} | {m['activation_rate_of_compiled']['rate']} | {m['not_activated']} |")
    L += ["", "## 2. Run labels (mutant runs)", "", "| Campaign | Runs | " + " | ".join(["escape", "accepted_uncompared", "detected", "rejected_unflagged", "agreed_legal", "not_activated", "excluded (all reasons)"]) + " |", "|---|---|---|---|---|---|---|---|---|"]
    for c, s in summ.items():
        l = s["runs"]["labels"]
        L.append(f"| {c} | {s['runs']['total']} | " + " | ".join(str(l.get(k, 0)) for k in ["escape", "accepted_uncompared", "detected", "rejected_unflagged", "agreed_legal", "not_activated"]) +
                 f" | {sum(v for k, v in l.items() if k.startswith('excluded'))} |")
    L += ["", "Exclusions by reason:", "", "| Campaign | Reason | Runs |", "|---|---|---|"]
    for c, s in summ.items():
        for k, v in s["runs"]["labels"].items():
            if k.startswith("excluded"):
                L.append(f"| {c} | {k[9:]} | {v} |")
    L += ["", "## 3. Rates over flagged valid runs", "", "| Campaign | Flagged valid runs | Escape (k, rate, 95 % cluster interval) | Accepted, uncompared | Detected |", "|---|---|---|---|---|"]
    for c, s in summ.items():
        f = s["flagged_valid_runs"]
        g = lambda x: f"{f[x]['k']}, {f[x]['rate']}, {f[x]['ci95_cluster']}"
        L.append(f"| {c} | {f['n']} | {g('escape')} | {g('accepted_uncompared')} | {g('detected')} |")
    L += ["", "## 4. Mutant level", "", "| Campaign | Mutants with a flagged valid run | At least one escape (k, rate, Wilson 95 %) | Accepted-uncompared, no escape | Detected in every flagged run | Detected in no flagged run |", "|---|---|---|---|---|---|"]
    for c, s in summ.items():
        m = s["mutant_level"]
        g = lambda x: f"{m[x]['k']}, {m[x]['rate']}, {m[x]['ci95_wilson']}"
        L.append(f"| {c} | {m['mutants_with_flagged_valid_run']} | {g('with_at_least_one_escape')} | {g('with_accepted_uncompared_and_no_escape')} | {g('detected_in_every_flagged_run')} | {g('detected_in_no_flagged_run')} |")
    L += ["", "## 5. By stratum", "", "| Campaign | Stratum | Runs | Flagged valid | Escape | Accepted, uncompared | Detected |", "|---|---|---|---|---|---|---|"]
    for c, s in summ.items():
        for st, v in s["by_stratum"].items():
            L.append(f"| {c} | {st} | {v['runs']} | {v['flagged_valid']} | {v['escape']['k']} ({v['escape']['rate']}) | {v['accepted_uncompared']['k']} ({v['accepted_uncompared']['rate']}) | {v['detected']['k']} ({v['detected']['rate']}) |")
    L += ["", "## 6. By requirement (flagged valid runs; a run counts under each requirement it violates)", "", "| Campaign | Requirement | Flagged valid | Detected (k, rate) | Escape | Accepted, uncompared |", "|---|---|---|---|---|---|"]
    for c, s in summ.items():
        for q, v in s["by_requirement"].items():
            L.append(f"| {c} | {q} | {v['flagged_valid']} | {v['detected']['k']}, {v['detected']['rate']} | {v['escape']} | {v['accepted_uncompared']} |")
    L += ["", "## 7. By operator (runs)", "", "| Campaign | Operator | Mutants generated / compiled / activated | Runs | Flagged valid | Escape | Accepted, uncompared | Detected | Not activated |", "|---|---|---|---|---|---|---|---|---|"]
    for c, s in summ.items():
        for op, v in s["by_operator_runs"].items():
            mo = s["mutants"]["by_operator"].get(op, {})
            L.append(f"| {c} | {op} | {mo.get('generated')} / {mo.get('compiled')} / {mo.get('activated')} | {v['runs']} | {v['flagged_valid']} | {v['escape']} | {v['accepted_uncompared']} | {v['detected']} | {v['not_activated']} |")
    L += ["", "## 8. Checker port against the real classes (distinct evaluations)", "", "| Campaign | Evaluations | Verdict agreement (k, rate, Wilson 95 %) | Real REJECT, port ACCEPT | Real ACCEPT, port REJECT | n_compared equal when both accept |", "|---|---|---|---|---|---|"]
    for c, s in summ.items():
        p = s["port_vs_real"]
        L.append(f"| {c} | {p['distinct_evaluations']} | {p['verdict_agreement']['k']}, {p['verdict_agreement']['rate']}, {p['ci95_wilson']} | {p['real_reject_port_accept']} | {p['real_accept_port_reject']} | {p['n_compared_equal_when_both_accept']['k']} / {p['n_compared_equal_when_both_accept']['n']} |")
    L += ["", "## 9. Throughput and storage", "", "| Campaign | Runs | Distinct evaluations | Wall s | Labelled runs / s | Load average at end | Bytes | Bytes per run |", "|---|---|---|---|---|---|---|---|"]
    for c, s in summ.items():
        t = s["throughput"]
        L.append(f"| {c} | {t['runs']} | {t['distinct_evaluations']} | {t['wall_seconds']} | {t['labelled_runs_per_second']} | {t['load_average_end']} | {s['storage_bytes']['total']} | {s['storage_bytes']['per_run']} |")
    L += ["", "Stage timings (seconds summed over workers, count, per second):", "", "| Campaign | Stage | Seconds | Count | Per second |", "|---|---|---|---|---|"]
    for c, s in summ.items():
        for k, v in s["throughput"]["stages"].items():
            L.append(f"| {c} | {k} | {v['seconds']} | {v['count']} | {v['per_second']} |")
    L += ["", "## 10. Baseline (unmodified RTL)", "", "| Campaign | Runs | Labels | Runs with n_compared = 0 |", "|---|---|---|---|"]
    for c, s in summ.items():
        b = s["baseline"]
        L.append(f"| {c} | {b['runs']} | {b['labels']} | {b['n_compared_zero']} |")
    (out / f"tables_{a.name}.md").write_text("\n".join(L) + "\n")
    print(f"{len(summ)} campaigns, {len(all_runs)} runs, {manifest['total_bytes']} bytes; wrote {SL.rel(out)}")


if __name__ == "__main__":
    main()
