#!/usr/bin/env python3
"""ScoreboardBench results report: run records -> JSON for a website, a Markdown summary, two SVG figures.

  report.py --runs DIR [--runs DIR ...] --out DIR [--attempts 3] [--allow-dummy]

Rules implemented (bench/DESIGN.md, Section 10):
  1. A leaderboard (setups ranked by tasks passed) is printed only when every (setup, instance)
     pair of the report has at least --attempts completed attempts. Otherwise the report lists what
     is missing and prints the per-run accounting only.
  2. Attempts are counted in the order they started; none is dropped for its outcome. A run whose
     status is `infra_fault` is an exclusion: listed with its reason, not scored, to be re-run.
  3. Open-book instances (public examples, whose answers are in the repository) and hidden
     instances are reported in separate tables. Provisional instances are never included.
  4. Records of dummy agents are refused unless --allow-dummy is given; with it, every table, the
     JSON and both figures carry a watermark: DUMMY DATA, NOT RESULTS.
  5. Cost per task is the mean over attempts of the recorded cost; a record without a cost is
     counted under "cost not reported" and is not treated as zero. Cost is AGENT-REPORTED (read from
     the transcript the container printed) and every table says so.
  6. A record without the open_book field is placed in neither table and is listed as unclassified.
     Instances that are open-book in every split (open_book_only) are marked in the open-book table.
  7. --attempts below the published number (3) is refused. The one exception is a watermarked
     pipeline test of dummy records: --allow-dummy --pipeline-test.
  8. Records of suspended or provisional instances are never reported.
Standard library only.
"""
from __future__ import annotations
import argparse, datetime, html, json, pathlib, sys

PUBLISHED_ATTEMPTS = 3
WATERMARK = "DUMMY DATA. PIPELINE TEST WITH NO MODEL. NOT BENCHMARK RESULTS. DO NOT PUBLISH."
INK, INK2, SURFACE, GRID = "#0b0b0b", "#52514e", "#fcfcfb", "#e4e3df"
BAR = "#2a78d6"
RAMP = ["#f0efec", "#86b6ef", "#3987e5", "#184f95"]      # ordinal: 0 passes (neutral) .. all attempts passed


INST = pathlib.Path(__file__).resolve().parent.parent / "instances"


def _ids(sub, pred=lambda j: True):
    out = set()
    for f in sorted((INST / sub).glob("*.json")):
        try:
            j = json.loads(f.read_text())
        except ValueError:
            j = {}
        if pred(j):
            out |= {f.stem, j.get("id", f.stem)}
    return out


# The instance files decide, not the record (bench/AUDIT_04.md, corrections 2 and 3): a record of an
# instance that has a file under instances/suspended/ or instances/provisional/ is never reported,
# whatever status the record carries, and an instance whose public file says open_book_only is marked
# so even when the record lacks the field.
WITHDRAWN = {"suspended": _ids("suspended"), "provisional": _ids("provisional")}
OPEN_BOOK_ONLY_FILES = _ids("public", lambda j: bool(j.get("open_book_only")))


def withdrawn(r):
    """'suspended' or 'provisional' if the record may not be reported, else None."""
    for k in ("suspended", "provisional"):
        if r.get("instance") in WITHDRAWN[k] or r.get("instance_status") == k:
            return k
    return None


def load(dirs):
    recs = []
    for d in dirs:
        for f in sorted(pathlib.Path(d).glob("*/record.json")):
            try:
                r = json.loads(f.read_text())
            except ValueError:
                continue
            r["_path"] = str(f)
            recs.append(r)
    return sorted(recs, key=lambda r: (r.get("started") or "", r.get("run_id") or ""))


def summarise(recs, need):
    """Per split ('open-book', 'hidden'): setups, instances, cells, per-setup rows, completeness."""
    out = {}
    for split in ("open-book", "hidden"):
        rs = [r for r in recs if isinstance(r.get("open_book"), bool) and (("open-book" if r["open_book"] else "hidden") == split)
              and not withdrawn(r)]
        if not rs:
            continue
        setups = sorted({r["setup"]["name"] for r in rs})
        insts = sorted({r["instance"] for r in rs})
        cells, missing = {}, []
        for s in setups:
            for i in insts:
                done = [r for r in rs if r["setup"]["name"] == s and r["instance"] == i and str(r.get("status", "")).startswith("completed")]
                done = done[:need]                        # the first `need` completed attempts, in start order
                cells[(s, i)] = dict(attempts=len(done), passes=sum(bool(r.get("passed")) for r in done),
                                     pass_at_1=bool(done and done[0].get("passed")), pass_at_n=any(r.get("passed") for r in done),
                                     mean_reward=round(sum(r.get("reward") or 0 for r in done) / len(done), 4) if done else None,
                                     costs=[r.get("cost_usd") for r in done], wall=[r.get("wall_s") for r in done], family=done[0]["family"] if done else None)
                if len(done) < need:
                    missing.append(dict(setup=s, instance=i, completed_attempts=len(done), required=need))
        rows = []
        for s in setups:
            cs = [cells[(s, i)] for i in insts]
            costs = [c for x in cs for c in x["costs"] if c is not None]
            n_cost_missing = sum(1 for x in cs for c in x["costs"] if c is None)
            fams = sorted({x["family"] for x in cs if x["family"]})
            rows.append(dict(setup=s, tasks=len(insts), passed_at_1=sum(x["pass_at_1"] for x in cs), passed_at_n=sum(x["pass_at_n"] for x in cs),
                             per_attempt_pass_rate=round(sum(x["passes"] for x in cs) / max(1, sum(x["attempts"] for x in cs)), 4),
                             mean_reward=round(sum(x["mean_reward"] or 0 for x in cs) / len(cs), 4),
                             cost_per_task_usd=round(sum(costs) / len(costs), 4) if costs else None, attempts_without_reported_cost=n_cost_missing,
                             mean_wall_s=round(sum(w for x in cs for w in x["wall"] if w is not None) / max(1, sum(1 for x in cs for w in x["wall"] if w is not None)), 1),
                             passed_by_family={f: f"{sum(1 for i in insts if cells[(s, i)]['family'] == f and cells[(s, i)]['pass_at_n'])}/{sum(1 for i in insts if cells[(s, i)]['family'] == f)}" for f in fams}))
        rows.sort(key=lambda r: (-r["passed_at_n"], -r["mean_reward"], r["setup"]))
        obo = sorted({r["instance"] for r in rs if r.get("open_book_only") or r["instance"] in OPEN_BOOK_ONLY_FILES})
        out[split] = dict(setups=setups, instances=insts, open_book_only=obo, cells={f"{s}|{i}": c for (s, i), c in cells.items()}, rows=rows, missing=missing, complete=not missing)
    return out


def esc(s):
    return html.escape(str(s))


def svg_bars(rows, need, title, dummy):
    w, lh, left = 760, 30, 250
    h = 70 + lh * len(rows) + (26 if dummy else 0)
    mx = max([r["tasks"] for r in rows] + [1])
    sc = (w - left - 90) / mx
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}" font-family="system-ui, sans-serif">',
         f'<rect width="{w}" height="{h}" fill="{SURFACE}"/>', f'<text x="16" y="24" font-size="15" font-weight="600" fill="{INK}">{esc(title)}</text>',
         f'<text x="16" y="42" font-size="11" fill="{INK2}">Tasks passed in at least one of {need} attempts, out of the tasks of the split. Bars start at 0.</text>']
    for k, r in enumerate(rows):
        y = 56 + k * lh
        bw = max(0.0, r["passed_at_n"] * sc)
        o.append(f'<line x1="{left}" y1="{y + 21}" x2="{left + mx * sc}" y2="{y + 21}" stroke="{GRID}" stroke-width="1"/>')
        o.append(f'<text x="{left - 10}" y="{y + 15}" font-size="12" text-anchor="end" fill="{INK}">{esc(r["setup"])}</text>')
        o.append(f'<g><title>{esc(r["setup"])}: {r["passed_at_n"]} of {r["tasks"]} tasks passed; pass@1 {r["passed_at_1"]}; mean reward {r["mean_reward"]}</title>'
                 + (f'<path d="M{left},{y + 4} h{max(bw - 4, 0)} a4,4 0 0 1 4,4 v6 a4,4 0 0 1 -4,4 h-{max(bw - 4, 0)} z" fill="{BAR}"/>' if bw >= 4 else "") +
                 f''
                 f'<rect x="{left}" y="{y}" width="{mx * sc + 80}" height="{lh - 4}" fill="transparent"/></g>')
        o.append(f'<text x="{left + bw + 8}" y="{y + 15}" font-size="12" fill="{INK}">{r["passed_at_n"]} / {r["tasks"]}</text>')
    if dummy:
        o.append(f'<text x="16" y="{h - 10}" font-size="11" font-weight="700" fill="#d03b3b">{esc(WATERMARK)}</text>')
    return "\n".join(o + ["</svg>"])


def svg_matrix(S, need, title, dummy):
    setups, insts = S["setups"], S["instances"]
    cw, ch, left, top = 34, 18, 250, 150
    w = max(800, left + cw * len(setups) + 190)
    h = top + ch * len(insts) + 30 + (26 if dummy else 0)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}" font-family="system-ui, sans-serif">',
         f'<rect width="{w}" height="{h}" fill="{SURFACE}"/>', f'<text x="16" y="24" font-size="15" font-weight="600" fill="{INK}">{esc(title)}</text>',
         f'<text x="16" y="42" font-size="11" fill="{INK2}">Each cell: attempts passed out of the attempts made (at most {need}). The number is printed in every cell.</text>']
    for j, s in enumerate(setups):
        x = left + j * cw + cw / 2
        o.append(f'<text transform="translate({x + 4},{top - 8}) rotate(-50)" font-size="11" fill="{INK}">{esc(s)}</text>')
    for k, i in enumerate(insts):
        y = top + k * ch
        o.append(f'<text x="{left - 8}" y="{y + 13}" font-size="11" text-anchor="end" fill="{INK}">{esc(i)}</text>')
        for j, s in enumerate(setups):
            c = S["cells"][f"{s}|{i}"]
            lvl = 0 if not c["attempts"] or not c["passes"] else max(1, round(3 * c["passes"] / max(need, 1)))
            x = left + j * cw
            txt = "-" if not c["attempts"] else f'{c["passes"]}/{c["attempts"]}'
            o.append(f'<g><title>{esc(s)} on {esc(i)}: {c["passes"]} of {c["attempts"]} attempts passed; mean reward {c["mean_reward"]}</title>'
                     f'<rect x="{x + 1}" y="{y + 1}" width="{cw - 2}" height="{ch - 2}" rx="3" fill="{RAMP[min(lvl, 3)]}"/>'
                     f'<text x="{x + cw / 2}" y="{y + 13}" font-size="10" text-anchor="middle" fill="{SURFACE if lvl >= 2 else INK}">{txt}</text></g>')
    lx, ly = left + cw * len(setups) + 24, top
    o.append(f'<text x="{lx}" y="{ly - 6}" font-size="11" fill="{INK2}">attempts passed</text>')
    for lvl, lab in enumerate(["none", "some", "most", "all"]):
        o.append(f'<rect x="{lx}" y="{ly + lvl * 20}" width="16" height="14" rx="3" fill="{RAMP[lvl]}"/><text x="{lx + 22}" y="{ly + lvl * 20 + 11}" font-size="11" fill="{INK}">{lab}</text>')
    if dummy:
        o.append(f'<text x="16" y="{h - 10}" font-size="11" font-weight="700" fill="#d03b3b">{esc(WATERMARK)}</text>')
    return "\n".join(o + ["</svg>"])


def markdown(doc, need):
    L = ["# ScoreboardBench: results report", ""]
    if doc["dummy"]:
        L += [f"> **{WATERMARK}**", ">", "> Every record below comes from a dummy agent (a script). No model, scaffold or agent was evaluated.", ""]
    L += [f"Generated {doc['generated']} by `bench/report/report.py` from {doc['n_records']} run records. Attempts required per (setup, task): {need}.", "",
          "## 1. Run accounting", "", "| Quantity | Count |", "|---|---|"]
    for k, v in doc["accounting"].items():
        L.append(f"| {k} | {v} |")
    L += ["", "## 2. Exclusions and re-runs", ""]
    if doc["exclusions"]:
        L += ["| Run | Setup | Instance | Attempt | Reason |", "|---|---|---|---|---|"] + \
             [f"| `{e['run_id']}` | {e['setup']} | `{e['instance']}` | {e['attempt']} | {e['reason']} |" for e in doc["exclusions"]]
    else:
        L.append("None.")
    n = 3
    for split, S in doc["splits"].items():
        label = "Open-book instances (public examples; answers are in the repository)" if split == "open-book" else "Hidden instances (drawn from the secret seed)"
        L += ["", f"## {n}. {label}", ""]; n += 1
        if doc["dummy"]:
            L += [f"> **{WATERMARK}**", ""]
        if not S["complete"]:
            L += [f"**No leaderboard is printed.** {len(S['missing'])} (setup, task) pairs have fewer than {need} completed attempts. A ranking from incomplete attempts is not a result.", "",
                  "| Setup | Instance | Completed attempts | Required |", "|---|---|---|---|"] + \
                 [f"| {m['setup']} | `{m['instance']}`{' (open-book in every split)' if m['instance'] in S.get('open_book_only', []) else ''} | {m['completed_attempts']} | {m['required']} |" for m in S["missing"][:40]]
            if len(S["missing"]) > 40:
                L.append(f"| ... | {len(S['missing']) - 40} further pairs | | |")
        else:
            L += [f"### Tasks passed per setup ({len(S['instances'])} tasks, {need} attempts each)", "",
                  f"| Setup | Tasks passed (pass@{need}) | pass@1 | Per-attempt pass rate | Mean reward | Agent-reported $/task (not verified) | Attempts without a reported cost | Mean wall s | Passed by family |", "|---|---|---|---|---|---|---|---|---|"]
            for r in S["rows"]:
                fam = ", ".join(f"{k} {v}" for k, v in r["passed_by_family"].items())
                L.append(f"| {r['setup']} | {r['passed_at_n']} / {r['tasks']} | {r['passed_at_1']} / {r['tasks']} | {r['per_attempt_pass_rate']} | {r['mean_reward']} | "
                         f"{'not reported' if r['cost_per_task_usd'] is None else r['cost_per_task_usd']} | {r['attempts_without_reported_cost']} | {r['mean_wall_s']} | {fam} |")
            L += ["", f"Figures: `{split}_tasks_passed.svg`, `{split}_matrix.svg`.", "", "### Per-task matrix (attempts passed / attempts made)", "",
                  "| Instance | " + " | ".join(S["setups"]) + " |", "|---|" + "---|" * len(S["setups"])]
            for i in S["instances"]:
                L.append(f"| `{i}`{' (open-book in every split)' if i in S.get('open_book_only', []) else ''} | " + " | ".join(f"{S['cells'][f'{s}|{i}']['passes']}/{S['cells'][f'{s}|{i}']['attempts']}" for s in S["setups"]) + " |")
    L += ["", f"## {n}. Statements that accompany any result", "",
          f"1. {need} attempts per task do not give a confidence interval; the spread across attempts is in the matrix.",
          "2. The difficulty of the tasks is not established: no engineer has attempted them.",
          "3. Open-book and hidden instances are reported separately. Every mechanism class is described in public documents of the repository.",
          "4. All numbers come from the organiser's re-execution with `bench/graders/grade.py`.",
          "5. Three independent audits (`bench/AUDIT_01.md`, `AUDIT_02.md`, `AUDIT_03.md`) each found the graders not fit; the families F1 and F3 on PWM and F4 are suspended. A fourth (`bench/AUDIT_04.md`) found the reduced benchmark fit with nine listed corrections; they are applied and not re-audited. The fourth audit did not examine F6, F7, F2 on PWM plain, or the hidden split.",
          "6. Cost and token counts are agent-reported: they are read from the transcript the agent's container printed and are not verified by the organiser.",
          "7. Instances marked open-book in every split are never a closed-book measurement.", ""]
    if doc.get("unclassified"):
        L += ["## Unclassified records", "", "Records without the `open_book` field; placed in neither table.", ""] + [f"- `{x}`" for x in doc["unclassified"]] + [""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", action="append", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--attempts", type=int, default=PUBLISHED_ATTEMPTS); ap.add_argument("--allow-dummy", action="store_true")
    ap.add_argument("--pipeline-test", action="store_true", help="with --allow-dummy: permit --attempts below the published number for a watermarked test")
    a = ap.parse_args()
    if a.attempts < PUBLISHED_ATTEMPTS and not (a.allow_dummy and a.pipeline_test):
        sys.exit(f"--attempts {a.attempts} is below the published number of attempts ({PUBLISHED_ATTEMPTS}); refused")
    recs = load(a.runs)
    if not recs:
        sys.exit("no run records found")
    dummy = [r for r in recs if r.get("dummy")]
    if dummy and not a.allow_dummy:
        sys.exit(f"{len(dummy)} of {len(recs)} records come from dummy agents. They are not results. Pass --allow-dummy to render a watermarked pipeline test.")
    if dummy and len(dummy) != len(recs):
        sys.exit("dummy and real records are mixed in one report; this is refused")
    if a.attempts < PUBLISHED_ATTEMPTS and not dummy:
        sys.exit("--pipeline-test applies to dummy records only")
    recs = [r for r in recs if r["setup"]["scaffold"] != "nettest"]
    n_read = len(recs)
    wd = [(withdrawn(r), r) for r in recs]
    n_susp, n_prov = sum(k == "suspended" for k, _ in wd), sum(k == "provisional" for k, _ in wd)
    recs = [r for k, r in wd if k is None]          # removed from every table and from `runs`; counted below
    dummy = [r for r in recs if r.get("dummy")]
    excl = [dict(run_id=r["run_id"], setup=r["setup"]["name"], instance=r["instance"], attempt=r.get("attempt"), reason=r.get("exclusion") or r.get("status"))
            for r in recs if not str(r.get("status", "")).startswith("completed")]
    splits = summarise(recs, a.attempts)
    doc = dict(benchmark="ScoreboardBench", generated=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), dummy=bool(dummy),
               watermark=WATERMARK if dummy else None, attempts_required=a.attempts, n_records=len(recs),
               accounting={"run records read": n_read, "records reported": len(recs), "completed": sum(str(r.get("status", "")).startswith("completed") for r in recs),
                           "completed with agent timeout (scored as submitted)": sum(r.get("status") == "completed_agent_timeout" for r in recs),
                           "excluded as environment faults (to be re-run)": len(excl), "records from dummy agents": len(dummy),
                           "suspended-instance records (removed; never reported)": n_susp,
                           "provisional-instance records (removed; never reported)": n_prov},
               exclusions=excl, splits=splits, cost_source="agent-reported (transcript); not verified by the organiser",
               unclassified=[r["run_id"] for r in recs if not isinstance(r.get("open_book"), bool)], leaderboard_printed={k: v["complete"] for k, v in splits.items()},
               runs=[{k: r.get(k) for k in ("run_id", "instance", "family", "ip", "version", "split", "open_book", "setup", "attempt", "status", "passed", "reward", "wall_s",
                                            "cost_usd", "cost_basis", "usage", "usage_source", "proxy_bytes", "open_book_only", "bundle", "image_id", "network", "transcript", "exclusion", "dummy")} for r in recs])
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(doc, indent=1, default=str) + "\n")
    (out / "RESULTS.md").write_text(markdown(doc, a.attempts))
    for split, S in splits.items():
        if S["complete"]:
            (out / f"{split}_tasks_passed.svg").write_text(svg_bars(S["rows"], a.attempts, f"Tasks passed per setup ({split} instances)", bool(dummy)))
            (out / f"{split}_matrix.svg").write_text(svg_matrix(S, a.attempts, f"Attempts passed per task and setup ({split} instances)", bool(dummy)))
    for split, S in splits.items():
        print(f"{split}: {len(S['setups'])} setups, {len(S['instances'])} instances, leaderboard {'printed' if S['complete'] else 'REFUSED: ' + str(len(S['missing'])) + ' pairs short of ' + str(a.attempts) + ' attempts'}")
    print("wrote", out)


if __name__ == "__main__":
    main()
