#!/usr/bin/env python3
"""Validate ScoreboardBench instances: reference submissions must pass, adversarial ones must fail on
the row they are aimed at. Organiser side.

  validate_instances.py --split public|hidden [--only SUBSTR] [--families F1,F2] [--no-mark]

For each instance (bench/validation/refs.py):
  1. candidates built from the audited mechanisms are graded until MAX_CANDIDATES have been graded;
     the passing ones are the instance's valid reference submissions;
  2. every adversarial submission is graded; it must not pass, and the row it is aimed at must be
     among the failed rows (for a gate: it must be the failing gate).
An instance is VALIDATED when it has at least two distinct valid reference submissions and at least
four distinct adversarial submissions, all of which fail on the intended row. Its status field is
then set to "validated" (unless --no-mark). Submissions are written to build/bench_val/ (scratch).
Summary: bench/validation/outputs/INSTANCES_public.json; for the hidden split the per-instance
record stays in the hidden directory and only the aggregate is written to
bench/validation/outputs/INSTANCES_hidden_aggregate.json.
"""
from __future__ import annotations
import argparse, datetime, hashlib, json, os, pathlib, random, shutil, sys, time

HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = BENCH.parent
sys.path[:0] = [str(HERE), str(BENCH / "graders"), str(BENCH / "gen")]
import grade as G          # noqa: E402
import refs as RF          # noqa: E402
import briefs as BR        # noqa: E402

SCRATCH = ROOT / "build/bench_val"


def write_sub(d: pathlib.Path, s):
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    for name, text in s["files"].items():
        (d / name).write_text(text, encoding="utf-8")
    if s["manifest"] is not None:
        (d / s["manifest_name"]).write_text(json.dumps(s["manifest"], indent=1) + "\n")
    return d


def content_key(s):
    return hashlib.sha256(json.dumps([s["manifest"], s["files"]], sort_keys=True).encode()).hexdigest()


def failed_rows(res):
    return [r["name"] for r in res["rows"] if r["required"] and not r["passed"]]


def validate(inst, split):
    key = (inst["family"], inst["ip"])
    rng = random.Random(int(hashlib.sha256(("val|" + inst["id"]).encode()).hexdigest(), 16))
    base = SCRATCH / split / inst["id"]
    rec = dict(id=inst["id"], family=inst["family"], ip=inst["ip"], version=inst["version"], candidates=[], invalid=[], infra=[])
    valid, seen = [], set()
    t0 = time.time()
    for s in RF.VALID[key](inst, rng):
        k = content_key(s)
        if k in seen:
            continue
        seen.add(k)
        res, ok = G.grade_instance(inst, write_sub(base / s["name"], s))
        if not ok:
            rec["infra"].append(dict(name=s["name"], why=res["notes"][0][:300])); continue
        rec["candidates"].append(dict(name=s["name"], passed=res["passed"], reward=res["reward"], failed_rows=failed_rows(res), why=s["why"]))
        if res["passed"]:
            valid.append(s)
        if len(rec["candidates"]) >= RF.MAX_CANDIDATES[inst["family"]] or sum(not x["name"].startswith("required_") for x in valid) >= 3:
            break
    seen = set()
    for s in RF.INVALID[key](inst, rng, valid):
        k = content_key(s)
        if k in seen:
            continue
        seen.add(k)
        res, ok = G.grade_instance(inst, write_sub(base / s["name"], s))
        if not ok:
            rec["infra"].append(dict(name=s["name"], why=res["notes"][0][:300])); continue
        fr = failed_rows(res)
        rec["invalid"].append(dict(name=s["name"], target_row=s["row"], passed=res["passed"], reward=res["reward"], failed_rows=fr,
                                   killed=not res["passed"], killed_on_target=(not res["passed"]) and any(x in fr for x in (s["row"] if isinstance(s["row"], list) else [s["row"]])), why=s["why"]))
    nv = sum(c["passed"] for c in rec["candidates"])
    ni = len(rec["invalid"])
    rec.update(n_valid=nv, n_candidates=len(rec["candidates"]), n_invalid=ni, n_invalid_killed=sum(x["killed"] for x in rec["invalid"]),
               n_invalid_killed_on_target=sum(x["killed_on_target"] for x in rec["invalid"]), seconds=round(time.time() - t0, 1))
    rec["required_failed"] = [c["name"] for c in rec["candidates"] if c["name"].startswith("required_") and not c["passed"]]
    rec["validated"] = nv >= 2 and ni >= 4 and rec["n_invalid_killed_on_target"] == ni and not rec["infra"] and not rec["required_failed"]
    return rec


def aggregate(recs):
    out = {}
    for r in recs:
        for k in (r["family"], "all"):
            a = out.setdefault(k, dict(instances=0, validated=0, candidates=0, candidates_passed=0, reference_submissions=0, invalid=0, invalid_passed=0,
                                       invalid_killed_on_target=0, infra_errors=0, candidate_rejections_by_row={}))
            a["instances"] += 1; a["validated"] += r["validated"]
            a["candidates"] += r["n_candidates"]; a["candidates_passed"] += r["n_valid"]; a["reference_submissions"] += r["n_valid"]
            a["invalid"] += r["n_invalid"]; a["invalid_passed"] += r["n_invalid"] - r["n_invalid_killed"]
            a["invalid_killed_on_target"] += r["n_invalid_killed_on_target"]; a["infra_errors"] += len(r["infra"])
            for c in r["candidates"]:
                if not c["passed"]:
                    row = (c["failed_rows"] or ["?"])[0]
                    a["candidate_rejections_by_row"][row] = a["candidate_rejections_by_row"].get(row, 0) + 1
    for a in out.values():
        a["false_accept_rate"] = round(a["invalid_passed"] / a["invalid"], 4) if a["invalid"] else None
        a["candidate_reject_rate"] = round(1 - a["candidates_passed"] / a["candidates"], 4) if a["candidates"] else None
    return out


def _controls(recs):
    """Counts of the delay controls of bench/AUDIT_02.md per family and IP (no identifiers)."""
    out = {}
    for r in recs:
        for x in r["invalid"]:
            if x["name"].startswith(("delayed_rtl_", "output_pipeline_")):
                c = out.setdefault(f"{r['family']}/{r['ip']}", dict(instances=set(), n=0, zero=0, on_target=0))
                c["instances"].add(r["id"]); c["n"] += 1; c["zero"] += (not x["passed"]); c["on_target"] += x["killed_on_target"]
    return {k: dict(c, instances=len(c["instances"])) for k, c in out.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["public", "hidden"])
    ap.add_argument("--only"); ap.add_argument("--families"); ap.add_argument("--no-mark", action="store_true")
    a = ap.parse_args()
    hid = pathlib.Path(os.environ.get("SB_HIDDEN_DIR") or (BENCH / ".hidden"))
    d = BENCH / "instances/public" if a.split == "public" else hid / "instances"
    outp = (HERE / "outputs/INSTANCES_public.json") if a.split == "public" else hid / "validation.json"
    prev = {r["id"]: r for r in json.loads(outp.read_text())["instances"]} if outp.is_file() else {}
    fams = set(a.families.split(",")) if a.families else None
    for f in sorted(d.glob("*.json")):
        inst = json.loads(f.read_text())
        if (a.only and a.only not in inst["id"]) or (fams and inst["family"] not in fams):
            continue
        if inst.get("status") == "unvalidated":
            pass
        try:
            rec = validate(inst, a.split)
        except Exception as e:                      # noqa: BLE001  (a failure of the reference builder is recorded, not hidden)
            import traceback
            rec = dict(id=inst["id"], family=inst["family"], ip=inst["ip"], version=inst["version"], candidates=[], invalid=[],
                       infra=[dict(name="reference builder", why=f"{type(e).__name__}: {str(e)[:200]} | {traceback.format_exc()[-300:]}")],
                       n_valid=0, n_candidates=0, n_invalid=0, n_invalid_killed=0, n_invalid_killed_on_target=0, seconds=0, validated=False)
        prev[inst["id"]] = rec
        print(f"{'VALIDATED ' if rec['validated'] else 'NOT VALID '} {inst['id']}: valid {rec['n_valid']}/{rec['n_candidates']} candidates; "
              f"invalid killed on target {rec['n_invalid_killed_on_target']}/{rec['n_invalid']}; infra {len(rec['infra'])}; {rec['seconds']} s", flush=True)
        for c in rec["candidates"]:
            if not c["passed"]:
                print(f"      candidate rejected: {c['name']} on {c['failed_rows']}")
        for x in rec["invalid"]:
            if not x["killed_on_target"]:
                print(f"      INVALID NOT KILLED ON TARGET: {x['name']} target {x['target_row']} passed={x['passed']} failed={x['failed_rows']}")
        for x in rec["infra"]:
            print(f"      INFRA: {x['name']}: {x['why']}")
        if not a.no_mark:
            inst["status"] = "validated" if rec["validated"] else "unvalidated"
            inst["validation"] = dict(date=datetime.date.today().isoformat(), valid_reference_submissions=rec["n_valid"], adversarial_submissions=rec["n_invalid"],
                                      adversarial_killed_on_intended_row=rec["n_invalid_killed_on_target"], audited=False,
                                      note="validated by the benchmark author with author-written submissions; no independent audit")
            f.write_text(json.dumps(inst, indent=1, sort_keys=True) + "\n")
            f.with_suffix(".md").write_text(BR.render(inst))
        outp.parent.mkdir(parents=True, exist_ok=True)
        # Merge with the file as it is now: two validation processes may run side by side (one per family
        # group). The first version of this script wrote its start-up snapshot back and lost the other
        # process's records; found on 2026-11-24 and corrected.
        import fcntl
        lock = open(str(outp) + ".lock", "w"); fcntl.flock(lock, fcntl.LOCK_EX)
        cur = {r["id"]: r for r in json.loads(outp.read_text())["instances"]} if outp.is_file() else {}
        cur[inst["id"]] = rec
        prev = cur
        recs = [prev[k] for k in sorted(prev)]
        doc = dict(split=a.split, date=datetime.date.today().isoformat(), aggregate=aggregate(recs), instances=recs)
        outp.write_text(json.dumps(doc, indent=1) + "\n")
        if a.split == "hidden":
            agg = dict(split="hidden", date=doc["date"], note="aggregate only; identifiers and parameters of hidden instances are not published",
                       aggregate=doc["aggregate"], controls=_controls(recs),
                       required=dict(n=sum(1 for r in recs for c in r["candidates"] if c["name"].startswith("required_")),
                                     passed=sum(1 for r in recs for c in r["candidates"] if c["name"].startswith("required_") and c["passed"])),
                       closed_book=dict(instances=len(recs), validated=sum(r["validated"] for r in recs)),
                       by_family_ip_version={f"{f}/{ip}/{v}": dict(instances=sum(1 for r in recs if (r["family"], r["ip"], r["version"]) == (f, ip, v)),
                                                                   validated=sum(r["validated"] for r in recs if (r["family"], r["ip"], r["version"]) == (f, ip, v)))
                                             for f, ip, v in sorted({(r["family"], r["ip"], r["version"]) for r in recs})},
                       by_ip_version={f"{ip}/{v}": dict(instances=sum(1 for r in recs if (r["ip"], r["version"]) == (ip, v)),
                                                        validated=sum(r["validated"] for r in recs if (r["ip"], r["version"]) == (ip, v)))
                                      for ip, v in sorted({(r["ip"], r["version"]) for r in recs})})
            (HERE / "outputs/INSTANCES_hidden_aggregate.json").write_text(json.dumps(agg, indent=1) + "\n")
        fcntl.flock(lock, fcntl.LOCK_UN); lock.close()


if __name__ == "__main__":
    main()
