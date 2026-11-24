#!/usr/bin/env python3
"""ESCAPE corpus: manifest, summary statistics and committed sample. Revision 2
(docs/AUDIT_SCALE_PILOT.md, Section 11: R2, R3, R4, R5, R6, R7, R8, R9, R11).

  stats.py NAME [--sample 200] [--out results/scale_pilot] [--previous OLDNAME]

No rate is singled out. Every acceptance count is reported under these denominators, side by side:
  D1  all activated runs (trace differs from the baseline; invalid runs excluded)
  D2  activated runs with a specification violation, whatever else holds
  D0  specification violation, baseline clean and accepted, sequence producible, no bench
      time-out, not race-dependent  ("flagged valid runs")
  D0r D0 plus the race-flagged runs (race rule not applied)
  D3  D0 plus the mutant-caused bench time-outs, counted as detected by the bench
  D4  D3 plus the runs whose sequence the mutant makes unproducible, counted as detected
  S   D0 restricted to one representative mutant per distinct behaviour (mutants whose traces are
      identical on all configurations are merged)
  T   distinct (configuration, trace) pairs among the D0 runs
Intervals: 95 % percentile intervals of a two-level bootstrap that resamples distinct behaviours
and configurations together (1000 resamples, seed 1). They are conditional on the operator set and
candidate list of the generator, on the configuration generator and slice, and on the oracle.
"""
from __future__ import annotations
import argparse, collections, json, math, pathlib, random, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scale_lib as SL  # noqa: E402

FLAGGED = ("escape_covering", "escape_later", "accepted_uncompared", "detected")
ESC = ("escape_covering", "escape_later")
NUMS = dict(escape=ESC, escape_covering=("escape_covering",), escape_later=("escape_later",),
            accepted_uncompared=("accepted_uncompared",))


def wilson(k, n, z=1.96):
    if n == 0:
        return None
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def rate(k, n):
    return dict(k=k, n=n, rate=round(k / n, 4) if n else None)


def boot2(rows, n_cfg, reps=1000, seed=1):
    """rows: one list per cluster (behaviour) of per-configuration (numerator, denominator).
    Resamples clusters and configurations with replacement. -> 95 % percentile interval."""
    rows = [r for r in rows if any(d for _, d in r)]
    if not rows:
        return None
    rng = random.Random(seed)
    vals = []
    for _ in range(reps):
        w = [0] * n_cfg
        for _ in range(n_cfg):
            w[rng.randrange(n_cfg)] += 1
        num = den = 0
        for _ in rows:
            r = rows[rng.randrange(len(rows))]
            for (a, b), x in zip(r, w):
                if x and b:
                    num += a * x; den += b * x
        if den:
            vals.append(num / den)
    vals.sort()
    return [round(vals[int(0.025 * len(vals))], 4), round(vals[int(0.975 * len(vals)) - 1], 4)] if vals else None


def summarise(d: pathlib.Path, prev: pathlib.Path | None):
    meta = json.loads((d / "campaign.json").read_text())
    runs = SL.read_jsonl_gz(d / "runs.jsonl.gz")
    muts = [json.loads(l) for l in (d / "mutants.jsonl").read_text().splitlines() if l.strip()]
    cfg_ids = [c["id"] for c in json.loads((d / "configs.json").read_text())]
    base = [r for r in runs if r["design"] == "base"]
    mr = [r for r in runs if r["design"] not in ("base", "y_identity")]
    by_m = collections.defaultdict(dict)
    for r in mr:
        by_m[r["design"]][r["cfg_id"]] = r
    s = dict(campaign=d.name, ip=meta["ip"], version=meta["version"], generator=meta["generator"], seed=meta["seed"],
             n_configs=meta["n_configs"], strata=meta["strata"], label_revision=meta.get("label_revision"),
             isolation=meta.get("isolation"), order_permutation_test={k: v for k, v in meta["order_permutation_test"].items() if k != "order"})
    # ---- mutants, behaviours
    real_m = [m for m in muts if m.get("operator") != "identity"]
    compiled = [m for m in real_m if m["n_runs"] > 0]
    activated = [m for m in compiled if m["n_activated"] > 0]
    sig = {m["id"]: m["signature_sha256"] for m in compiled}
    groups = collections.defaultdict(list)
    for m in activated:
        groups[sig[m["id"]]].append(m["id"])
    reps_ = {g[0] for g in groups.values()}                # one representative per distinct behaviour
    s["mutants"] = dict(generated=len(real_m), build_status=dict(collections.Counter(m["build_status"] for m in real_m)),
                        compiled=len(compiled), activated=len(activated), never_activated=len(compiled) - len(activated),
                        never_activated_shown_equivalent=0, distinct_behaviours=len(groups),
                        redundant_activated=len(activated) - len(groups), largest_group=max((len(g) for g in groups.values()), default=0),
                        candidates_available=meta.get("generator_info", {}).get("candidates"),
                        by_operator={op: dict(generated=sum(m["operator"] == op for m in real_m),
                                              activated=sum(m["operator"] == op for m in activated))
                                     for op in sorted({m["operator"] for m in real_m})})
    ident = [m for m in muts if m.get("operator") == "identity"]
    if ident:
        s["identity_round_trip"] = dict(runs=ident[0]["n_runs"], not_activated=ident[0]["labels"].get("not_activated", 0))
    # ---- baseline
    can_fire = [r for r in base if r["oracle"] and not r["oracle"]["silent_viol"] and not r["oracle"]["calibrated_req_ids"]]
    s["baseline"] = dict(runs=len(base), labels=dict(collections.Counter(r["label"] for r in base)),
                         false_alarm_rule_can_fire=len(can_fire),
                         false_alarms=sum(r["label"] == "false_alarm" for r in base),
                         silent_layer_not_clean=sum(bool(r["oracle"]["silent_viol"]) for r in base),
                         n_compared_zero=sum(1 for r in base if not (r["real"].get("n_compared") or 0)),
                         rejected=[dict(cfg_id=r["cfg_id"], label=r["label"], silent_ids=r["oracle"]["silent_ids"]) for r in base if r["real"]["verdict"] == "REJECT"])
    # ---- labels
    lab = collections.Counter(r["label"] for r in mr)
    s["runs"] = dict(total=len(mr), labels=dict(sorted(lab.items())))
    act = [r for r in mr if r["activated"]]
    viol = [r for r in act if r["oracle"]["spec_viol"]]
    d0 = [r for r in mr if r["label"] in FLAGGED]
    race = [r for r in mr if r["label"] == "excluded:race_dependent"]
    bt = [r for r in mr if r["label"] == "bench_timeout"]
    snp = [r for r in mr if r["label"] == "seq_not_producible"]
    s["race_dependent"] = dict(runs=len(race), accepted=sum(r["real"]["verdict"] == "ACCEPT" for r in race),
                               rejected=sum(r["real"]["verdict"] == "REJECT" for r in race))
    s["bench_timeout"] = dict(runs=len(bt), with_spec_violation=sum(r["oracle"]["spec_viol"] for r in bt),
                              distinct_traces=len({(r["cfg_id"], r["trace_sha256"]) for r in bt}),
                              mutants=len({r["design"] for r in bt}))
    s["seq_not_producible"] = dict(runs=len(snp), with_spec_violation=sum(r["oracle"]["spec_viol"] for r in snp))
    d0s = [r for r in d0 if r["design"] in reps_]
    tr_lab = {}
    for r in d0:
        tr_lab[(r["cfg_id"], r["trace_sha256"])] = r["label"]
    den = dict(D1=len(act), D2=len(viol), D0=len(d0), D0r=len(d0) + len(race), D3=len(d0) + len(bt),
               D4=len(d0) + len(bt) + len(snp), S=len(d0s), T=len(tr_lab))
    tab = {}
    for name, labs in NUMS.items():
        k = sum(lab[x] for x in labs)
        ks = sum(r["label"] in labs for r in d0s)
        kt = sum(v in labs for v in tr_lab.values())
        tab[name] = {x: rate(ks if x == "S" else kt if x == "T" else k, den[x]) for x in den}
    det = lab["detected"]
    tab["detected_by_scoreboard"] = {x: rate(sum(r["label"] == "detected" for r in d0s) if x == "S" else
                                             sum(v == "detected" for v in tr_lab.values()) if x == "T" else det, den[x]) for x in den}
    tab["detected_incl_bench"] = dict(D3=rate(det + len(bt), den["D3"]), D4=rate(det + len(bt) + len(snp), den["D4"]))
    s["denominators"] = den
    s["rates"] = tab
    # two-level bootstrap over behaviours and configurations, D0
    def rows(labs, members):
        out = []
        for m in members:
            out.append([(int(by_m[m][c]["label"] in labs), int(by_m[m][c]["label"] in FLAGGED)) if c in by_m[m] else (0, 0) for c in cfg_ids])
        return out
    s["intervals_D0_two_level_behaviours_and_configurations"] = {
        name: boot2(rows(labs, sorted(reps_)), len(cfg_ids)) for name, labs in list(NUMS.items()) + [("detected", ("detected",))]}
    s["intervals_D0_two_level_mutants_and_configurations"] = {
        name: boot2(rows(labs, sorted(by_m)), len(cfg_ids)) for name, labs in [("escape", ESC)]}
    # ---- strata
    s["by_stratum"] = {}
    for st_ in meta["strata"]:
        l2 = collections.Counter(r["label"] for r in mr if r["stratum"] == st_)
        s["by_stratum"][st_] = dict(activated=sum(1 for r in act if r["stratum"] == st_), D0=sum(l2[x] for x in FLAGGED),
                                    **{x: l2[x] for x in FLAGGED + ("bench_timeout", "seq_not_producible")})
    esc = [r for r in mr if r["label"] in ESC]
    s["start_up"] = dict(escapes_with_first_violation_before_enable=sum(bool(r["flags"].get("viol_before_enable")) for r in esc),
                         escapes=len(esc),
                         D0_runs_with_first_violation_before_enable=sum(bool(r["flags"].get("viol_before_enable")) for r in d0))
    cnt_m = collections.Counter(r["design"] for r in esc)
    cnt_c = collections.Counter(r["cfg_id"] for r in esc)
    s["concentration"] = dict(share_of_escapes_in_top5_mutants=round(sum(v for _, v in cnt_m.most_common(5)) / len(esc), 3) if esc else None,
                              share_of_escapes_in_top3_configurations=round(sum(v for _, v in cnt_c.most_common(3)) / len(esc), 3) if esc else None,
                              configurations_without_escape=sum(1 for c in cfg_ids if not cnt_c[c]))
    # ---- mutant / behaviour level
    def level(members):
        fm = [m for m in members if any(r["label"] in FLAGGED for r in by_m[m].values())]
        f = lambda pred: sum(1 for m in fm if pred([r["label"] for r in by_m[m].values() if r["label"] in FLAGGED]))
        n = len(fm)
        g = lambda k: dict(rate(k, n), ci95_wilson=wilson(k, n))
        return dict(with_D0_run=n,
                    at_least_one_escape_covering=g(f(lambda L: "escape_covering" in L)),
                    at_least_one_escape_any=g(f(lambda L: any(x in ESC for x in L))),
                    accepted_uncompared_and_no_escape=g(f(lambda L: "accepted_uncompared" in L and not any(x in ESC for x in L))),
                    detected_in_every_D0_run=g(f(lambda L: all(x == "detected" for x in L))),
                    detected_in_no_D0_run=g(f(lambda L: "detected" not in L)))
    s["mutant_level"] = level(sorted(by_m))
    s["behaviour_level"] = level(sorted(reps_))
    # funnel (for the prior-art comparison): over the configurations with an accepted baseline
    okb = lambda r: r.get("baseline", {}).get("label") == "agreed_legal"
    nr = [m for m in by_m if any(okb(r) and r["trace_sha256"] for r in by_m[m].values()) and
          all(r["real"]["verdict"] != "REJECT" for r in by_m[m].values() if okb(r))]
    nr_act = [m for m in nr if any(r["activated"] for r in by_m[m].values())]
    nr_clean = [m for m in nr_act if not any(r["label"] in ("bench_timeout", "seq_not_producible") for r in by_m[m].values())]
    s["funnel"] = dict(compiled=len(compiled), never_rejected_by_scoreboard=len(nr), of_these_activated=len(nr_act),
                       activated_without_bench_timeout_or_unproducible_sequence=len(nr_clean),
                       of_these_with_at_least_one_escape=sum(any(r["label"] in ESC for r in by_m[m].values()) for m in nr_clean),
                       of_these_with_at_least_one_escape_covering=sum(any(r["label"] == "escape_covering" for r in by_m[m].values()) for m in nr_clean))
    # ---- requirements
    req = collections.defaultdict(collections.Counter)
    for r in d0:
        for q in r["oracle"]["req_ids"]:
            req[q][r["label"]] += 1
    s["by_requirement"] = {q: dict(D0=sum(c.values()), **{x: c[x] for x in FLAGGED}) for q, c in sorted(req.items())}
    opof = {m["id"]: m["operator"] for m in muts}
    ops = collections.defaultdict(collections.Counter)
    for r in mr:
        ops[opof.get(r["design"], "?")][r["label"]] += 1
    s["by_operator_runs"] = {op: dict(runs=sum(c.values()), **{x: c[x] for x in FLAGGED + ("bench_timeout", "seq_not_producible", "not_activated")})
                             for op, c in sorted(ops.items())}
    # ---- port against real classes
    ev = [r for r in runs if r["evaluated"] and r["real"]["verdict"] in ("ACCEPT", "REJECT") and r["port"]]
    agree = sum((r["real"]["verdict"] == "REJECT") == r["port"]["reject"] for r in ev)
    inf = [r for r in ev if r["real"]["verdict"] == "REJECT" or (r["real"].get("n_compared") or 0) > 0]
    acc = [r for r in ev if r["real"]["verdict"] == "ACCEPT" and not r["port"]["reject"]]
    s["port_vs_real"] = dict(distinct_evaluations=len(ev), verdict_agreement=rate(agree, len(ev)),
                             informative=len(inf), informative_agreement=rate(sum((r["real"]["verdict"] == "REJECT") == r["port"]["reject"] for r in inf), len(inf)),
                             n_compared_equal_when_both_accept=rate(sum(r["real"].get("n_compared") == r["port"]["n_compared"] for r in acc), len(acc)))
    # ---- throughput, storage
    t = meta["timing"]
    s["throughput"] = dict(wall_seconds=meta["wall_seconds"], jobs=meta["jobs"], records=meta["n_runs"],
                           distinct_evaluations=meta["n_distinct_evaluations"],
                           records_per_second=round(meta["n_runs"] / meta["wall_seconds"], 2),
                           distinct_evaluations_per_second=round(meta["n_distinct_evaluations"] / meta["wall_seconds"], 2),
                           load_average_end=meta["load_average_end"], stages=t)
    s["storage_bytes"] = {k: v["bytes"] for k, v in meta["files"].items()}
    s["storage_bytes"]["total"] = sum(v["bytes"] for v in meta["files"].values())
    # ---- change against the previous pilot (run isolation)
    if prev is not None and (prev / "runs.jsonl.gz").exists():
        old = {r["run_id"]: r for r in SL.read_jsonl_gz(prev / "runs.jsonl.gz")}
        ch = [r for r in mr if r["run_id"] in old and old[r["run_id"]]["trace_sha256"] != r["trace_sha256"]]
        s["against_previous"] = dict(runs_compared=sum(r["run_id"] in old for r in mr), runs_with_different_trace=len(ch),
                                     mutants_affected=len({r["design"] for r in ch}),
                                     previous_labels_of_changed_runs=dict(collections.Counter(old[r["run_id"]]["label"] for r in ch)),
                                     new_labels_of_changed_runs=dict(collections.Counter(r["label"] for r in ch)))
    return s, runs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name"); ap.add_argument("--sample", type=int, default=200)
    ap.add_argument("--out", default=str(SL.ROOT / "results/scale_pilot")); ap.add_argument("--previous")
    a = ap.parse_args()
    root = SL.data_dir() / a.name
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    summ, manifest_files, all_runs, campaigns = {}, {}, [], {}
    for d in sorted(p for p in root.iterdir() if p.is_dir() and (p / "campaign.json").exists()):
        s, runs = summarise(d, SL.data_dir() / a.previous / d.name if a.previous else None)
        summ[d.name] = s
        meta = json.loads((d / "campaign.json").read_text())
        campaigns[d.name] = {k: meta.get(k) for k in ("ip", "version", "generator", "seed", "cfg_tag", "n_configs", "n_mutants", "n_runs",
                                                      "n_distinct_evaluations", "repo_commit", "pipeline_code", "tools", "replay_binary_sha256",
                                                      "base_netlist_sha256", "source_sha256", "generator_info", "isolation",
                                                      "order_permutation_test", "label_revision")}
        for f in sorted(d.iterdir()):
            manifest_files[f"{d.name}/{f.name}"] = dict(sha256=SL.sha256_file(f), bytes=f.stat().st_size)
        all_runs += [(d.name, r) for r in runs]
    # hash of the files that determine traces and labels (post-processing scripts excluded)
    CORE = ("campaign.py", "scale_lib.py", "label.py", "gen_src.py", "gen_yosys.py")
    def core(c):
        fs = c["pipeline_code"]["files"]
        return SL.sha256_text("".join(f"{k}:{v}\n" for k, v in sorted(fs.items()) if k in CORE or k.startswith(("tb/", "ip_"))))
    trees = sorted({core(c) for c in campaigns.values() if c.get("pipeline_code")})
    manifest = dict(corpus="ESCAPE corpus (working name)", name=a.name, format_version=2,
                    layout="<campaign>/{runs.jsonl.gz,traces.jsonl.gz,mutants.jsonl,configs.json,campaign.json}",
                    trace_encoding="see docs/SCALE_PLAN.md, Section 6.1; sha256 over the canonical trace text",
                    gzip="header time 0, no file name: equal content gives equal bytes",
                    labelling_code_sha256=trees,
                    labelling_code_files="campaign.py scale_lib.py label.py gen_src.py gen_yosys.py tb/* ip_*; per-file hashes in campaigns[*].pipeline_code", total_bytes=sum(v["bytes"] for v in manifest_files.values()),
                    total_records=len(all_runs), campaigns=campaigns, files=manifest_files)
    (root / "MANIFEST.json").write_text(json.dumps(manifest, indent=1, sort_keys=True))
    (out / f"MANIFEST_{a.name}.json").write_text(json.dumps(manifest, indent=1, sort_keys=True))
    (out / f"summary_{a.name}.json").write_text(json.dumps(summ, indent=1, sort_keys=True))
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

    # ---- tables
    gen = {c: s for c, s in summ.items() if s["generator"] != "planted"}
    L = [f"# ESCAPE corpus, {a.name}: summary tables", "",
         f"Generated by `tools/scale/stats.py {a.name}`. Every rate is `k / n`. No denominator is the rate; read each row across.", ""]
    L += ["## 1. Accepted violations under every denominator (escape = escape_covering + escape_later)", "",
          "| Campaign | Numerator | D1 all activated | D2 spec-violating | D0 flagged valid | D0r (race rule off) | D3 (+ bench time-outs as detected) | D4 (+ unproducible sequences) | S per distinct behaviour | T per distinct trace |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    f = lambda x: f"{x['k']} / {x['n']} = {x['rate']}"
    for c, s in gen.items():
        for name in ("escape", "escape_covering", "escape_later", "accepted_uncompared", "detected_by_scoreboard"):
            r = s["rates"][name]
            L.append(f"| {c} | {name} | " + " | ".join(f(r[x]) for x in ("D1", "D2", "D0", "D0r", "D3", "D4", "S", "T")) + " |")
    L += ["", "Two-level bootstrap intervals (behaviours and configurations), D0:", "", "| Campaign | escape | escape_covering | escape_later | accepted_uncompared | detected |", "|---|---|---|---|---|---|"]
    for c, s in gen.items():
        i = s["intervals_D0_two_level_behaviours_and_configurations"]
        L.append(f"| {c} | {i['escape']} | {i['escape_covering']} | {i['escape_later']} | {i['accepted_uncompared']} | {i['detected']} |")
    L += ["", "## 2. Mutants and behaviours", "", "| Campaign | Generated | Compiled | Activated | Distinct behaviours | Redundant | Largest group | Never activated (none shown equivalent) | Order test: designs equal / tested |", "|---|---|---|---|---|---|---|---|---|"]
    for c, s in summ.items():
        m = s["mutants"]; o = s["order_permutation_test"]
        L.append(f"| {c} | {m['generated']} | {m['compiled']} | {m['activated']} | {m['distinct_behaviours']} | {m['redundant_activated']} | {m['largest_group']} | {m['never_activated']} | {o['designs_all_equal']} / {o['designs_tested']} ({o['runs_equal']} / {o['runs_compared']} runs) |")
    L += ["", "## 3. Run labels", "", "| Campaign | Runs | " + " | ".join(["escape_covering", "escape_later", "accepted_uncompared", "detected", "bench_timeout", "seq_not_producible", "rejected_unflagged", "agreed_legal", "not_activated", "excluded"]) + " |", "|---|" + "---|" * 11]
    for c, s in summ.items():
        l = s["runs"]["labels"]
        ex = {k[9:]: v for k, v in l.items() if k.startswith("excluded")}
        L.append(f"| {c} | {s['runs']['total']} | " + " | ".join(str(l.get(k, 0)) for k in ["escape_covering", "escape_later", "accepted_uncompared", "detected", "bench_timeout", "seq_not_producible", "rejected_unflagged", "agreed_legal", "not_activated"]) + f" | {ex} |")
    L += ["", "Race-flagged specification-violating runs (excluded in both directions): ", "", "| Campaign | Runs | Accepted | Rejected |", "|---|---|---|---|"]
    for c, s in gen.items():
        r = s["race_dependent"]; L.append(f"| {c} | {r['runs']} | {r['accepted']} | {r['rejected']} |")
    L += ["", "## 4. Mutant level and behaviour level (over units with a D0 run)", "", "| Campaign | Unit | Units | At least one escape_covering | At least one escape (either kind) | accepted_uncompared and no escape | Detected in every D0 run | Detected in no D0 run |", "|---|---|---|---|---|---|---|---|"]
    g = lambda x: f"{x['k']}, {x['rate']}, {x['ci95_wilson']}"
    for c, s in gen.items():
        for u in ("mutant_level", "behaviour_level"):
            m = s[u]
            L.append(f"| {c} | {u[:-6]} | {m['with_D0_run']} | {g(m['at_least_one_escape_covering'])} | {g(m['at_least_one_escape_any'])} | {g(m['accepted_uncompared_and_no_escape'])} | {g(m['detected_in_every_D0_run'])} | {g(m['detected_in_no_D0_run'])} |")
    L += ["", "## 5. By stratum (counts)", "", "| Campaign | Stratum | Activated | D0 | escape_covering | escape_later | accepted_uncompared | detected | bench_timeout | seq_not_producible |", "|---|---|---|---|---|---|---|---|---|---|"]
    for c, s in gen.items():
        for st, v in s["by_stratum"].items():
            L.append(f"| {c} | {st} | {v['activated']} | {v['D0']} | {v['escape_covering']} | {v['escape_later']} | {v['accepted_uncompared']} | {v['detected']} | {v['bench_timeout']} | {v['seq_not_producible']} |")
    L += ["", "## 6. Start-up deviations and concentration", "", "| Campaign | Escapes | First violation before the enable event | Share of escapes in the five largest mutants | in the three largest configurations | Configurations without an escape |", "|---|---|---|---|---|---|"]
    for c, s in gen.items():
        u, k = s["start_up"], s["concentration"]
        L.append(f"| {c} | {u['escapes']} | {u['escapes_with_first_violation_before_enable']} | {k['share_of_escapes_in_top5_mutants']} | {k['share_of_escapes_in_top3_configurations']} | {k['configurations_without_escape']} |")
    L += ["", "## 7. Baseline", "", "| Campaign | Runs | Labels | Runs in which the false-alarm rule can fire (both layers clean) | False alarms | Rejected baselines |", "|---|---|---|---|---|---|"]
    for c, s in summ.items():
        b = s["baseline"]; L.append(f"| {c} | {b['runs']} | {b['labels']} | {b['false_alarm_rule_can_fire']} | {b['false_alarms']} | {b['rejected']} |")
    L += ["", "## 8. Port against real classes (distinct evaluations)", "", "| Campaign | Evaluations | Verdict equal | Informative (REJECT, or ACCEPT with a comparison) | Equal among informative | n_compared equal when both accept |", "|---|---|---|---|---|---|"]
    for c, s in summ.items():
        p = s["port_vs_real"]; L.append(f"| {c} | {p['distinct_evaluations']} | {f(p['verdict_agreement'])} | {p['informative']} | {f(p['informative_agreement'])} | {f(p['n_compared_equal_when_both_accept'])} |")
    L += ["", "## 9. Throughput and storage", "", "| Campaign | Workers | Records | Distinct evaluations | Wall s | Distinct evaluations / s | Records / s | Load average | Bytes |", "|---|---|---|---|---|---|---|---|---|"]
    for c, s in summ.items():
        t = s["throughput"]; L.append(f"| {c} | {t['jobs']} | {t['records']} | {t['distinct_evaluations']} | {t['wall_seconds']} | {t['distinct_evaluations_per_second']} | {t['records_per_second']} | {t['load_average_end']} | {s['storage_bytes']['total']} |")
    L += ["", "## 10. By requirement (D0 runs; a run counts under each requirement it violates)", "", "| Campaign | Requirement | D0 | escape_covering | escape_later | accepted_uncompared | detected |", "|---|---|---|---|---|---|---|"]
    for c, s in gen.items():
        for q, v in s["by_requirement"].items():
            L.append(f"| {c} | {q} | {v['D0']} | {v['escape_covering']} | {v['escape_later']} | {v['accepted_uncompared']} | {v['detected']} |")
    L += ["", "## 11. By operator (runs)", "", "| Campaign | Operator | Runs | escape_covering | escape_later | accepted_uncompared | detected | bench_timeout | seq_not_producible | not_activated |", "|---|---|---|---|---|---|---|---|---|---|"]
    for c, s in gen.items():
        for op, v in s["by_operator_runs"].items():
            L.append(f"| {c} | {op} | {v['runs']} | {v['escape_covering']} | {v['escape_later']} | {v['accepted_uncompared']} | {v['detected']} | {v['bench_timeout']} | {v['seq_not_producible']} | {v['not_activated']} |")
    if a.previous:
        L += ["", f"## 12. Runs whose trace differs from `{a.previous}` (effect of run isolation)", "", "| Campaign | Runs compared | Runs with a different trace | Mutants affected | Previous labels of these runs | New labels |", "|---|---|---|---|---|---|"]
        for c, s in summ.items():
            if "against_previous" in s:
                p = s["against_previous"]; L.append(f"| {c} | {p['runs_compared']} | {p['runs_with_different_trace']} | {p['mutants_affected']} | {p['previous_labels_of_changed_runs']} | {p['new_labels_of_changed_runs']} |")
    (out / f"tables_{a.name}.md").write_text("\n".join(L) + "\n")
    print(f"{len(summ)} campaigns, {len(all_runs)} records, {manifest['total_bytes']} bytes; wrote {SL.rel(out)}")


if __name__ == "__main__":
    main()
