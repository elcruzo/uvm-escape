#!/usr/bin/env python3
"""ESCAPE corpus: manifest, summary statistics and committed sample. Revision 3
(docs/AUDIT_SCALE_PILOT_02.md, Section 10: C1, C4, C6, C7, C10, C11, C12, C13).

  stats.py NAME [--sample 200] [--out results/scale_pilot]

Output files carry NAME in their file name; a stored table of another NAME is never overwritten.

Denominators (no rate is singled out). Runs of the class M-SUBBEAT (label m_subbeat) are in D1 and
in no other denominator and in no numerator.
  D1  all activated runs
  D2  activated runs with a specification violation, whatever else holds (without m_subbeat)
  D0  specification violation, baseline clean and accepted, sequence producible, no bench
      time-out, not race-dependent, not M-SUBBEAT
  D0r D0 plus the race-flagged runs
  D3  D0 plus the mutant-caused bench time-outs, counted as detected by the bench
  D4  D3 plus the runs whose sequence the mutant makes unproducible
  S   D0 restricted to one representative mutant per distinct behaviour of the campaign
  T   distinct (configuration, trace) pairs among the D0 runs
Intervals (95 % percentile, two-level bootstrap over distinct behaviours and configurations, 1000
resamples, seed 1) are computed for two statistics and printed beside the statistic they belong
to: S (behaviours unweighted) and the pooled D0 ratio (behaviours weighted by the number of
mutants that share them). They are conditional on the operator set and candidate list, on the
configuration generator and slice, on the oracle and on the denominator.
"""
from __future__ import annotations
import argparse, collections, json, math, pathlib, random, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scale_lib as SL, label as LB  # noqa: E402

FLAGGED = LB.FLAGGED
ESC = LB.ESCAPES
NUMS = dict(escape=ESC, escape_matched=("escape_matched",), escape_unmatched=("escape_unmatched",),
            accepted_uncompared=("accepted_uncompared",), accepted_no_item=("accepted_no_item",), detected=("detected",))
DEN = ("D1", "D2", "D0", "D0r", "D3", "D4", "S", "T")


def wilson(k, n, z=1.96):
    if n == 0:
        return None
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 3), round(min(1.0, c + h), 3)]


def rate(k, n):
    return dict(k=k, n=n, rate=round(k / n, 3) if n else None)


def boot2(rows, weights, n_cfg, reps=1000, seed=1):
    keep = [i for i, r in enumerate(rows) if any(d for _, d in r)]
    if not keep:
        return None
    rng = random.Random(seed)
    vals = []
    for _ in range(reps):
        w = [0] * n_cfg
        for _ in range(n_cfg):
            w[rng.randrange(n_cfg)] += 1
        num = den = 0
        for _ in keep:
            i = keep[rng.randrange(len(keep))]
            m = weights[i]
            for (a, b), x in zip(rows[i], w):
                if x and b:
                    num += a * x * m; den += b * x * m
        if den:
            vals.append(num / den)
    vals.sort()
    return [round(vals[int(0.025 * len(vals))], 3), round(vals[int(0.975 * len(vals)) - 1], 3)] if vals else None


def summarise(d: pathlib.Path):
    meta = json.loads((d / "campaign.json").read_text())
    runs = SL.read_jsonl_gz(d / "runs.jsonl.gz")
    muts = [json.loads(l) for l in (d / "mutants.jsonl").read_text().splitlines() if l.strip()]
    cfg_ids = [c["id"] for c in json.loads((d / "configs.json").read_text())]
    n_cfg = len(cfg_ids)
    base = [r for r in runs if r["design"] == "base"]
    mr = [r for r in runs if r["design"] not in ("base", "y_identity")]
    by_m = collections.defaultdict(dict)
    for r in mr:
        by_m[r["design"]][r["cfg_id"]] = r
    s = dict(campaign=d.name, ip=meta["ip"], version=meta["version"], generator=meta["generator"], seed=meta["seed"],
             n_configs=meta["n_configs"], strata=meta["strata"], label_revision=meta.get("label_revision"),
             complete=meta.get("complete", True))
    real_m = [m for m in muts if m.get("operator") != "identity"]
    compiled = [m for m in real_m if m["n_runs"] > 0]
    is_act = lambda m: any(r["activated"] and not r["label"] == "excluded:invalid" for r in by_m[m["id"]].values())
    activated = [m for m in compiled if is_act(m)]
    na = [m for m in compiled if not is_act(m)]
    inv_all = sum(all(r["label"] == "excluded:invalid" for r in by_m[m["id"]].values()) for m in na)
    inv_part = sum(any(r["label"] == "excluded:invalid" for r in by_m[m["id"]].values()) for m in na) - inv_all
    sig = {m["id"]: SL.sha256_text("|".join(str(by_m[m["id"]][c]["trace_sha256"]) + ("!" if by_m[m["id"]][c]["label"] == "excluded:invalid" else "")
                                            for c in cfg_ids if c in by_m[m["id"]])) for m in compiled}
    groups = collections.defaultdict(list)
    for m in activated:
        groups[sig[m["id"]]].append(m["id"])
    reps_ = {g[0]: len(g) for g in groups.values()}
    s["mutants"] = dict(generated=len(real_m), build_status=dict(collections.Counter(m["build_status"] for m in real_m)),
                        compiled=len(compiled), activated=len(activated), distinct_behaviours=len(groups),
                        never_activated=dict(total=len(na), equal_to_baseline_in_every_run=len(na) - inv_all - inv_part,
                                             invalid_in_every_run=inv_all, invalid_in_part=inv_part, shown_equivalent=0),
                        largest_group=max((len(g) for g in groups.values()), default=0))
    s["_signatures"] = sorted(groups)
    ip_ = [m for m in compiled if m.get("init_probe")]
    dep_runs = [r for r in mr if r["flags"].get("init_dependent")]
    s["initial_value_control"] = dict(mutants_probed=len(ip_), probe_failed=sum(m["init_probe"].get("probe") != "ok" for m in ip_),
                                      mutants_with_uninitialised_registers=sum(bool(m["init_probe"].get("uninitialised_registers")) for m in ip_),
                                      mutants_with_a_dependent_run=len({r["design"] for r in dep_runs}), runs_dependent=len(dep_runs),
                                      previous_labels_of_dependent_runs=dict(collections.Counter(r.get("previous_label", "?") for r in dep_runs)))
    can_fire = [r for r in base if r["oracle"] and not r["oracle"]["silent_viol"] and not r["oracle"]["calibrated_req_ids"]]
    s["baseline"] = dict(runs=len(base), labels=dict(collections.Counter(r["label"] for r in base)),
                         rule_can_fire=len(can_fire), rule_can_fire_with_a_comparison=sum(bool(r["real"].get("n_compared")) for r in can_fire),
                         false_alarm_candidates=sum(r["label"] == "false_alarm_candidate" for r in base),
                         non_zero_phase_delay=sum(bool(c["cfg"].get("phase_delay")) for c in json.loads((d / "configs.json").read_text())) if meta["ip"] == "pwm" else None,
                         rejected=[dict(cfg_id=r["cfg_id"], label=r["label"], silent_ids=r["oracle"]["silent_ids"]) for r in base if r["real"]["verdict"] == "REJECT"])
    lab = collections.Counter(r["label"] for r in mr)
    s["runs"] = dict(total=len(mr), labels=dict(sorted(lab.items())))
    act = [r for r in mr if r["activated"] and r["label"] != "excluded:invalid"]
    sb = [r for r in mr if r["label"] == "m_subbeat"]
    viol = [r for r in act if r["oracle"]["spec_viol"] and r["label"] != "m_subbeat"]
    d0 = [r for r in mr if r["label"] in FLAGGED]
    race = [r for r in mr if r["label"] == "excluded:race_dependent"]
    bt = [r for r in mr if r["label"] == "bench_timeout"]
    snp = [r for r in mr if r["label"] == "seq_not_producible"]
    tagged = [r for r in mr if r["flags"].get("subbeat")]
    s["m_subbeat"] = dict(runs=len(sb), accepted=sum(r["real"]["verdict"] == "ACCEPT" for r in sb), rejected=sum(r["real"]["verdict"] == "REJECT" for r in sb),
                          mutants=len({r["design"] for r in sb}),
                          previous_labels=dict(collections.Counter(r.get("previous_label", "?") for r in sb)),
                          tagged_runs=len(tagged), tagged_labels=dict(collections.Counter(r["label"] for r in tagged)),
                          control_tagged_runs_in_escape_counts=sum(r["label"] in ESC + LB.ACCEPTED_OTHER + ("detected",) for r in tagged))
    s["race_dependent"] = dict(runs=len(race), accepted=sum(r["real"]["verdict"] == "ACCEPT" for r in race))
    s["bench_timeout"] = dict(runs=len(bt), with_spec_violation=sum(r["oracle"]["spec_viol"] for r in bt), mutants=len({r["design"] for r in bt}))
    s["seq_not_producible"] = dict(runs=len(snp))
    d0s = [r for r in d0 if r["design"] in reps_]
    tr_lab = {(r["cfg_id"], r["trace_sha256"]): r["label"] for r in d0}
    s["_d0_traces"] = sorted(tr_lab.items())
    den = dict(D1=len(act), D2=len(viol), D0=len(d0), D0r=len(d0) + len(race), D3=len(d0) + len(bt), D4=len(d0) + len(bt) + len(snp), S=len(d0s), T=len(tr_lab))
    s["denominators"] = den
    s["rates"] = {name: {x: rate(sum(r["label"] in labs for r in d0s) if x == "S" else sum(v in labs for v in tr_lab.values()) if x == "T"
                             else sum(lab[l] for l in labs), den[x]) for x in DEN} for name, labs in NUMS.items()}
    s["rates"]["detected_incl_bench"] = dict(D3=rate(lab["detected"] + len(bt), den["D3"]), D4=rate(lab["detected"] + len(bt) + len(snp), den["D4"]))
    rp = sorted(reps_)
    def rows(labs):
        return [[(int(by_m[m][c]["label"] in labs), int(by_m[m][c]["label"] in FLAGGED)) if c in by_m[m] else (0, 0) for c in cfg_ids] for m in rp]
    s["intervals_D0"] = {name: dict(S=boot2(rows(labs), [1] * len(rp), n_cfg), pooled=boot2(rows(labs), [reps_[m] for m in rp], n_cfg))
                         for name, labs in NUMS.items()}
    s["by_stratum"] = {}
    for st_ in meta["strata"]:
        l2 = collections.Counter(r["label"] for r in mr if r["stratum"] == st_)
        s["by_stratum"][st_] = dict(activated=sum(1 for r in act if r["stratum"] == st_), D0=sum(l2[x] for x in FLAGGED),
                                    **{x: l2[x] for x in FLAGGED + ("m_subbeat", "bench_timeout", "seq_not_producible")})
    esc = [r for r in mr if r["label"] in ESC]
    rel = collections.Counter()
    for r in esc:
        k = (r.get("relation") or {}).get("kind")
        rel[("shift by one clock" if r["relation"]["shift"] == 1 else "shift by another delay") if k == "shift" else (k or "none")] += 1
    cnt_m = collections.Counter(r["design"] for r in esc); cnt_c = collections.Counter(r["cfg_id"] for r in esc)
    s["escapes"] = dict(total=len(esc), relation_to_baseline=dict(rel),
                        first_violation_before_enable=sum(bool(r["flags"].get("viol_before_enable")) for r in esc),
                        share_in_top5_mutants=round(sum(v for _, v in cnt_m.most_common(5)) / len(esc), 3) if esc else None,
                        share_in_top3_configurations=round(sum(v for _, v in cnt_c.most_common(3)) / len(esc), 3) if esc else None,
                        configurations_without_escape=sum(1 for c in cfg_ids if not cnt_c[c]))
    def level(members):
        fm = [m for m in members if any(r["label"] in FLAGGED for r in by_m[m].values())]
        f = lambda pred: sum(1 for m in fm if pred([r["label"] for r in by_m[m].values() if r["label"] in FLAGGED]))
        g = lambda k: dict(rate(k, len(fm)), ci95_wilson=wilson(k, len(fm)))
        return dict(with_D0_run=len(fm), at_least_one_escape_matched=g(f(lambda L: "escape_matched" in L)),
                    at_least_one_escape=g(f(lambda L: any(x in ESC for x in L))),
                    accepted_only_without_escape=g(f(lambda L: any(x in LB.ACCEPTED_OTHER for x in L) and not any(x in ESC for x in L))),
                    detected_in_every_D0_run=g(f(lambda L: all(x == "detected" for x in L))),
                    detected_in_no_D0_run=g(f(lambda L: "detected" not in L)))
    s["mutant_level"] = level(sorted(by_m)); s["behaviour_level"] = level(rp)
    okb = lambda r: (r.get("baseline") or {}).get("label") == "agreed_legal"
    nr = [m for m in by_m if any(okb(r) and r["trace_sha256"] for r in by_m[m].values()) and all(r["real"]["verdict"] != "REJECT" for r in by_m[m].values() if okb(r))]
    nr_act = [m for m in nr if any(r["activated"] for r in by_m[m].values())]
    nr_clean = [m for m in nr_act if not any(r["label"] in ("bench_timeout", "seq_not_producible") for r in by_m[m].values())]
    s["funnel"] = dict(compiled=len(compiled), never_rejected_by_scoreboard=len(nr), of_these_activated=len(nr_act),
                       without_bench_timeout_or_unproducible_sequence=len(nr_clean),
                       of_these_with_at_least_one_escape=sum(any(r["label"] in ESC for r in by_m[m].values()) for m in nr_clean))
    req = collections.defaultdict(collections.Counter)
    for r in d0:
        for q in r["oracle"]["req_ids"]:
            req[q][r["label"]] += 1
    s["by_requirement"] = {q: dict(D0=sum(c.values()), **{x: c[x] for x in FLAGGED}) for q, c in sorted(req.items())}
    opof = {m["id"]: m["operator"] for m in muts}
    ops = collections.defaultdict(collections.Counter)
    for r in mr:
        ops[opof.get(r["design"], "?")][r["label"]] += 1
    s["by_operator_runs"] = {op: dict(runs=sum(c.values()), **{x: c[x] for x in FLAGGED + ("m_subbeat", "bench_timeout", "seq_not_producible", "not_activated")})
                             for op, c in sorted(ops.items())}
    seen, ev = set(), []
    for r in runs:
        k = (r["cfg_id"], r["trace_sha256"])
        if r["trace_sha256"] and k not in seen and r["real"]["verdict"] in ("ACCEPT", "REJECT") and r["port"]:
            seen.add(k); ev.append(r)
    inf = [r for r in ev if r["real"]["verdict"] == "REJECT" or (r["real"].get("n_compared") or 0) > 0]
    acc = [r for r in ev if r["real"]["verdict"] == "ACCEPT" and not r["port"]["reject"]]
    s["port_vs_real"] = dict(distinct_evaluations=len(ev), verdict_agreement=rate(sum((r["real"]["verdict"] == "REJECT") == r["port"]["reject"] for r in ev), len(ev)),
                             informative=len(inf), n_compared_equal_when_both_accept=rate(sum(r["real"].get("n_compared") == r["port"]["n_compared"] for r in acc), len(acc)))
    s["throughput"] = dict(wall_seconds=meta["wall_seconds"], jobs=meta["jobs"], records=meta["n_runs"], distinct_evaluations=meta["n_distinct_evaluations"],
                           records_per_second=round(meta["n_runs"] / meta["wall_seconds"], 2),
                           distinct_evaluations_per_second=round(meta["n_distinct_evaluations"] / meta["wall_seconds"], 2), stages=meta["timing"])
    s["storage_bytes"] = sum(v["bytes"] for v in meta["files"].values())
    ch = collections.Counter((r.get("previous_label"), r["label"]) for r in mr if "previous_label" in r and r["previous_label"] != r["label"])
    s["label_changes_against_previous_revision"] = {f"{a} -> {b}": n for (a, b), n in sorted(ch.items(), key=lambda x: -x[1])}
    return s, runs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name"); ap.add_argument("--sample", type=int, default=200)
    ap.add_argument("--out", default=str(SL.ROOT / "results/scale_pilot"))
    a = ap.parse_args()
    root = SL.data_dir() / a.name
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    summ, manifest_files, all_runs, campaigns = {}, {}, [], {}
    for d in sorted(p for p in root.iterdir() if p.is_dir() and (p / "campaign.json").exists()):
        s, runs = summarise(d)
        summ[d.name] = s
        meta = json.loads((d / "campaign.json").read_text())
        campaigns[d.name] = {k: meta.get(k) for k in ("ip", "version", "generator", "seed", "cfg_tag", "n_configs", "n_mutants", "n_runs", "complete",
                                                      "n_distinct_evaluations", "repo_commit", "pipeline_code", "tools", "replay_binary_sha256",
                                                      "base_netlist_sha256", "source_sha256", "generator_info", "isolation", "initial_value_control",
                                                      "label_revision", "relabelled_from", "relabel", "labelling_code_sha256")}
        for f in sorted(p for p in d.iterdir() if p.is_file()):
            manifest_files[f"{d.name}/{f.name}"] = dict(sha256=SL.sha256_file(f), bytes=f.stat().st_size)
        all_runs += [(d.name, r) for r in runs]
    # merged over the generators of one IP version (the configurations are shared): C7
    merged = {}
    for key in sorted({(s["ip"], s["version"]) for s in summ.values() if s["generator"] != "planted"}):
        cs = [s for s in summ.values() if (s["ip"], s["version"]) == key and s["generator"] != "planted"]
        sigs, trs = set(), set()
        for s in cs:
            sigs |= set(s["_signatures"]); trs |= {tuple(k) for k, _ in s["_d0_traces"]}
        merged[f"{key[0]}_{key[1]}"] = dict(campaigns=[s["campaign"] for s in cs], behaviours_per_campaign=[s["mutants"]["distinct_behaviours"] for s in cs],
                                            distinct_behaviours=len(sigs), d0_traces_per_campaign=[s["denominators"]["T"] for s in cs], distinct_d0_traces=len(trs))
    for s in summ.values():
        s.pop("_signatures"); s.pop("_d0_traces")
    gen = {c: s for c, s in summ.items() if s["generator"] != "planted"}
    totals = dict(generated=sum(s["mutants"]["generated"] for s in gen.values()), compiled=sum(s["mutants"]["compiled"] for s in gen.values()),
                  activated=sum(s["mutants"]["activated"] for s in gen.values()),
                  distinct_behaviours_counted_per_generator=sum(s["mutants"]["distinct_behaviours"] for s in gen.values()),
                  distinct_behaviours=sum(m["distinct_behaviours"] for m in merged.values()),
                  distinct_d0_traces=sum(m["distinct_d0_traces"] for m in merged.values()),
                  never_activated=sum(s["mutants"]["never_activated"]["total"] for s in gen.values()),
                  m_subbeat_runs=sum(s["m_subbeat"]["runs"] for s in gen.values()),
                  subbeat_control_violations=sum(s["m_subbeat"]["control_tagged_runs_in_escape_counts"] for s in summ.values()))
    stats_hash = SL.sha256_file(pathlib.Path(__file__))
    manifest = dict(corpus="ESCAPE corpus (working name)", name=a.name, format_version=3,
                    layout="<campaign>/{runs.jsonl.gz,traces.jsonl.gz,mutants.jsonl,configs.json,campaign.json}",
                    gzip="header time 0, no file name", statistics_code=dict(file="tools/scale/stats.py", sha256=stats_hash, label_py_sha256=SL.sha256_file(HERE / "label.py")),
                    total_bytes=sum(v["bytes"] for v in manifest_files.values()), total_records=len(all_runs), campaigns=campaigns, files=manifest_files)
    (root / "MANIFEST.json").write_text(json.dumps(manifest, indent=1, sort_keys=True))
    (out / f"MANIFEST_{a.name}.json").write_text(json.dumps(manifest, indent=1, sort_keys=True))
    (out / f"summary_{a.name}.json").write_text(json.dumps(dict(statistics_code_sha256=stats_hash, totals=totals, merged=merged, campaigns=summ), indent=1, sort_keys=True))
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

    f = lambda x: f"{x['k']} / {x['n']} = {x['rate']}"
    L = [f"# ESCAPE corpus, {a.name}: summary tables (label revision 3)", "",
         f"Generated by `tools/scale/stats.py {a.name}` (sha256 `{stats_hash}`). Every rate is `k / n`; no denominator is the rate.",
         "`escape` = `escape_matched` + `escape_unmatched`; runs of the class M-SUBBEAT are in D1 only and in no numerator.", "",
         "## 1. Accepted violations and detections under every denominator", "",
         "| Campaign | Numerator | " + " | ".join(DEN) + " |", "|---|---|" + "---|" * len(DEN)]
    for c, s in gen.items():
        for name in NUMS:
            L.append(f"| {c} | {name} | " + " | ".join(f(s["rates"][name][x]) for x in DEN) + " |")
    L += ["", "## 2. Intervals, each beside its statistic (D0)", "", "| Campaign | Numerator | S (per behaviour) | interval of S | Pooled D0 ratio | interval of the pooled ratio |", "|---|---|---|---|---|---|"]
    for c, s in gen.items():
        for name in ("escape", "escape_matched", "escape_unmatched", "accepted_uncompared", "detected"):
            L.append(f"| {c} | {name} | {s['rates'][name]['S']['rate']} | {s['intervals_D0'][name]['S']} | {s['rates'][name]['D0']['rate']} | {s['intervals_D0'][name]['pooled']} |")
    L += ["", "## 3. Mutants and behaviours", "", "| Campaign | Generated | Compiled | Activated | Distinct behaviours | Never activated: equal to the baseline in every run / invalid in every run / invalid in part |", "|---|---|---|---|---|---|"]
    for c, s in summ.items():
        m = s["mutants"]; n = m["never_activated"]
        L.append(f"| {c} | {m['generated']} | {m['compiled']} | {m['activated']} | {m['distinct_behaviours']} | {n['equal_to_baseline_in_every_run']} / {n['invalid_in_every_run']} / {n['invalid_in_part']} |")
    L += ["", f"Totals over the generated campaigns: {totals}", "", "Merged over the generators of an IP version:", "", "| IP version | Behaviours per campaign | Distinct behaviours | D0 traces per campaign | Distinct D0 traces |", "|---|---|---|---|---|"]
    for k, m in merged.items():
        L.append(f"| {k} | {m['behaviours_per_campaign']} | {m['distinct_behaviours']} | {m['d0_traces_per_campaign']} | {m['distinct_d0_traces']} |")
    L += ["", "## 4. Run labels", "", "| Campaign | Runs | Labels |", "|---|---|---|"]
    for c, s in summ.items():
        L.append(f"| {c} | {s['runs']['total']} | {s['runs']['labels']} |")
    L += ["", "## 5. Class M-SUBBEAT and the control", "", "| Campaign | `m_subbeat` runs | Accepted / rejected | Mutants | Labels at revision 2 | Tagged runs by label | Control: tagged runs inside an escape, accepted or detected count (must be 0) |", "|---|---|---|---|---|---|---|"]
    for c, s in summ.items():
        m = s["m_subbeat"]; L.append(f"| {c} | {m['runs']} | {m['accepted']} / {m['rejected']} | {m['mutants']} | {m['previous_labels']} | {m['tagged_labels']} | {m['control_tagged_runs_in_escape_counts']} |")
    L += ["", "## 6. Escapes: relation to the baseline, start-up, concentration", "", "| Campaign | Escapes | Relation of the pin to the baseline | First violation before the enable event | Share in the five largest mutants | in the three largest configurations | Configurations without an escape |", "|---|---|---|---|---|---|---|"]
    for c, s in gen.items():
        e = s["escapes"]; L.append(f"| {c} | {e['total']} | {e['relation_to_baseline']} | {e['first_violation_before_enable']} | {e['share_in_top5_mutants']} | {e['share_in_top3_configurations']} | {e['configurations_without_escape']} |")
    L += ["", "## 7. Mutant level and behaviour level (units with a D0 run)", "", "| Campaign | Unit | Units | At least one `escape_matched` | At least one escape | Accepted without escape | Detected in every D0 run | Detected in no D0 run |", "|---|---|---|---|---|---|---|---|"]
    g = lambda x: f"{x['k']}, {x['rate']}, {x['ci95_wilson']}"
    for c, s in gen.items():
        for u in ("mutant_level", "behaviour_level"):
            m = s[u]; L.append(f"| {c} | {u[:-6]} | {m['with_D0_run']} | {g(m['at_least_one_escape_matched'])} | {g(m['at_least_one_escape'])} | {g(m['accepted_only_without_escape'])} | {g(m['detected_in_every_D0_run'])} | {g(m['detected_in_no_D0_run'])} |")
    L += ["", "## 8. Initial-value control", "", "| Campaign | Mutants probed | Probe failed | With a register uninitialised at reset release | With a run whose trace depends on it | Runs | Labels of these runs at revision 2 |", "|---|---|---|---|---|---|---|"]
    for c, s in summ.items():
        i = s["initial_value_control"]; L.append(f"| {c} | {i['mutants_probed']} | {i['probe_failed']} | {i['mutants_with_uninitialised_registers']} | {i['mutants_with_a_dependent_run']} | {i['runs_dependent']} | {i['previous_labels_of_dependent_runs']} |")
    L += ["", "## 9. Baseline", "", "| Campaign | Runs | Labels | Rule can fire (both layers clean) | of these with a comparison | False-alarm candidates | Configurations with non-zero PHASE_DELAY | Rejected |", "|---|---|---|---|---|---|---|---|"]
    for c, s in summ.items():
        b = s["baseline"]; L.append(f"| {c} | {b['runs']} | {b['labels']} | {b['rule_can_fire']} | {b['rule_can_fire_with_a_comparison']} | {b['false_alarm_candidates']} | {b['non_zero_phase_delay']} | {b['rejected']} |")
    L += ["", "## 10. By stratum", "", "| Campaign | Stratum | Activated | D0 | " + " | ".join(FLAGGED + ("m_subbeat", "bench_timeout", "seq_not_producible")) + " |", "|---|---|---|---|" + "---|" * (len(FLAGGED) + 3)]
    for c, s in gen.items():
        for st, v in s["by_stratum"].items():
            L.append(f"| {c} | {st} | {v['activated']} | {v['D0']} | " + " | ".join(str(v[x]) for x in FLAGGED + ("m_subbeat", "bench_timeout", "seq_not_producible")) + " |")
    L += ["", "## 11. Port against real classes; throughput; storage", "", "| Campaign | Distinct evaluations | Verdict equal | Informative | n_compared equal when both accept | Wall s | Distinct evaluations / s | Records / s | Bytes |", "|---|---|---|---|---|---|---|---|---|"]
    for c, s in summ.items():
        p, t = s["port_vs_real"], s["throughput"]
        L.append(f"| {c} | {p['distinct_evaluations']} | {f(p['verdict_agreement'])} | {p['informative']} | {f(p['n_compared_equal_when_both_accept'])} | {t['wall_seconds']} | {t['distinct_evaluations_per_second']} | {t['records_per_second']} | {s['storage_bytes']} |")
    L += ["", "## 12. Label changes against the previous revision", "", "| Campaign | Changes |", "|---|---|"]
    for c, s in summ.items():
        L.append(f"| {c} | {s['label_changes_against_previous_revision']} |")
    L += ["", "## 13. By requirement and by operator (D0 runs; runs)", "", "| Campaign | Requirement | D0 | " + " | ".join(FLAGGED) + " |", "|---|---|---|" + "---|" * len(FLAGGED)]
    for c, s in gen.items():
        for q, v in s["by_requirement"].items():
            L.append(f"| {c} | {q} | {v['D0']} | " + " | ".join(str(v[x]) for x in FLAGGED) + " |")
    L += ["", "| Campaign | Operator | Runs | " + " | ".join(FLAGGED + ("m_subbeat", "bench_timeout", "seq_not_producible", "not_activated")) + " |", "|---|---|---|" + "---|" * (len(FLAGGED) + 4)]
    for c, s in gen.items():
        for op, v in s["by_operator_runs"].items():
            L.append(f"| {c} | {op} | {v['runs']} | " + " | ".join(str(v[x]) for x in FLAGGED + ("m_subbeat", "bench_timeout", "seq_not_producible", "not_activated")) + " |")
    (out / f"tables_{a.name}.md").write_text("\n".join(L) + "\n")
    print(json.dumps(dict(campaigns=len(summ), records=len(all_runs), totals=totals)))


if __name__ == "__main__":
    main()
