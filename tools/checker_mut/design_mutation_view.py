#!/usr/bin/env python3
"""MCY/Certitude-style reading of the stored scale-pilot corpus (design mutants, real-class replay
verdicts), set beside the oracle's reading. Per mutant:
  not activated  : no run's trace differs from the unmutated design      (Certitude: NOT ACTIVATED)
  detected       : some run is rejected by the real classes              (Certitude: DETECTED)
  non-detected   : activated, no run rejected                            (Certitude: NON-DETECTED,
                   reported to the user as a testbench weakness)
The oracle then splits the non-detected mutants: with a spec-violating run (an escape: a real
weakness) or with no violating run (behaviour the documentation permits; a mutation tool would
still report it as a weakness). Reads only; writes one JSON to --out.
Usage: design_mutation_view.py <pilot-data-dir> --out <file.json>
"""
import argparse, collections, gzip, json, pathlib

# Revision 2 (docs/AUDIT_E12.md, correction 11): bench time-outs, unproducible sequences and replays in
# which the monitor saw nothing (L16) are categories of their own, not "no violation" or "escape".
ESC = {"escape_matched", "escape_unmatched", "accepted_uncompared"}
EXCL = ("excluded:",)
ORDER = ["detected", "bench_timeout", "nondetected_with_escape", "nondetected_no_item_only",
         "nondetected_seq_not_producible", "nondetected_no_violation"]

def campaign(d):
    runs = [json.loads(l) for l in gzip.open(d / "runs.jsonl.gz", "rt")]
    per = collections.defaultdict(list)
    for r in runs:
        if r.get("design") in (None, "base"):
            continue
        per[r["design"]].append(r["label"])
    out = collections.Counter()
    for m, labels in per.items():
        ls = [l for l in labels if not l.startswith(EXCL)]
        if not ls:
            out["excluded_all_runs"] += 1; continue
        if all(l == "not_activated" for l in ls):
            out["not_activated"] += 1
        elif any(l in ("detected", "rejected_unflagged") for l in ls):
            out["detected"] += 1                       # Certitude: DETECTED
        elif "bench_timeout" in ls:
            out["bench_timeout"] += 1                  # a tool running the bench reports a failing test
        elif any(l in ESC for l in ls):
            out["nondetected_with_escape"] += 1
        elif "accepted_no_item" in ls:
            out["nondetected_no_item_only"] += 1       # L16: no observation, no verdict
        elif "seq_not_producible" in ls:
            out["nondetected_seq_not_producible"] += 1
        else:
            out["nondetected_no_violation"] += 1       # agreed_legal / m_subbeat only
    out["mutants"] = len(per)
    return dict(out)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("data"); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    res = {}
    for d in sorted(pathlib.Path(a.data).iterdir()):
        if d.is_dir() and (d / "runs.jsonl.gz").exists():
            res[d.name] = campaign(d)
    json.dump(res, open(a.out, "w"), indent=1)
    hdr = ["mutants", "not_activated"] + ORDER + ["excluded_all_runs"]
    print("campaign".ljust(24) + "".join(h[:14].rjust(16) for h in hdr))
    for k, v in res.items():
        print(k.ljust(24) + "".join(str(v.get(h, 0)).rjust(16) for h in hdr))
