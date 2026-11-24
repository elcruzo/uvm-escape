#!/usr/bin/env python3
"""Merge the per-run coverage files written by diff_derived.py --cov and report which coverage
points of the ORIGINAL PATTGEN classes were never executed.

  .venv/bin/python tools/extract/cov_report.py <tag> [--version master]

Reads build/extract_cov/<version>/dat_<tag>/*.dat; writes
build/extract_cov/<version>/merged_<tag>.dat, the annotated sources under
build/extract_cov/<version>/annot_<tag>/ and results/extraction/coverage_<version>_<tag>.json.
A coverage point is a Verilator --coverage-line point (a statement block or a branch arm).
Line numbers of pattgen_monitor.sv are those of the patched copy (lines after 123 are one
higher and lines after 143 two higher than in the artifact).
"""
import argparse, json, pathlib, re, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
FILES = ["pattgen_monitor.sv", "pattgen_scoreboard.sv", "pattgen_item.sv", "pattgen_agent_cfg.sv",
         "pattgen_channel_cfg.sv"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--version", default="master")
    a = ap.parse_args()
    base = ROOT / f"build/extract_cov/{a.version}"
    dats = sorted((base / f"dat_{a.tag}").glob("*.dat"))
    merged, annot = base / f"merged_{a.tag}.dat", base / f"annot_{a.tag}"
    for i in range(0, len(dats), 200):          # merge in chunks (argument-list length)
        chunk = [str(d) for d in dats[i:i + 200]] + ([str(merged)] if merged.exists() and i else [])
        subprocess.run(["verilator_coverage", "--write", str(merged)] + chunk, check=True, capture_output=True)
    subprocess.run(["verilator_coverage", "--annotate", str(annot), "--annotate-all", "--annotate-points",
                    "--annotate-min", "1", str(merged)], check=True, capture_output=True)
    out = dict(version=a.version, tag=a.tag, runs=len(dats), files={})
    for name in FILES:
        f = annot / name
        if not f.exists():
            out["files"][name] = None
            continue
        pts, cur_line, src = [], -1, {}     # the annotated file starts with one header line
        for raw in f.read_text().splitlines():
            m = re.match(r"^([ %~+-])(\d{6})\s+point:\s+(.*)$", raw)
            if m:
                pts.append(dict(line=cur_line, count=int(m.group(2)), desc=m.group(3)[:120]))
                continue
            cur_line += 1
            src[cur_line] = raw[8:] if len(raw) > 8 else raw
        # A point is annotated below the source line it belongs to.  Verilator increments the
        # counter of a block AFTER the block's last statement (generated C++ of
        # pattgen_monitor::reset_thread: "++(vlSymsp->__Vcoverage[..])" follows the last
        # assignment of the loop body).  Count 0 therefore means "never ran to completion":
        # a block that suspended in a timing control and never resumed has count 0 although
        # its first statements executed, and the block that contains a `forever` never counts.
        lines = {}
        for p in pts:
            d = lines.setdefault(p["line"], dict(line=p["line"], source=src.get(p["line"], "").strip()[:110],
                                                 points=0, zero=0))
            d["points"] += 1
            d["zero"] += p["count"] == 0
        for d in lines.values():
            t = d["source"]
            d["category"] = ("uvm_utility_macro" if re.match(r"^(`uvm_(object|component)_(utils|new)|`uvm_field_|class )", t)
                             else "report_or_check_macro" if ("`" in t or "UVM_" in t) else "statement")
        cats = {}
        for d in lines.values():
            c = cats.setdefault(d["category"], dict(points=0, zero=0))
            c["points"] += d["points"]
            c["zero"] += d["zero"]
        out["files"][name] = dict(points=len(pts), completed=sum(p["count"] > 0 for p in pts), by_category=cats,
                                  lines_with_uncompleted_points=[d for d in sorted(lines.values(), key=lambda d: d["line"])
                                                                 if d["zero"]])
    res = ROOT / f"results/extraction/coverage_{a.version}_{a.tag}.json"
    res.write_text(json.dumps(out, indent=1) + "\n")
    for name, d in out["files"].items():
        if d is None:
            print(f"{name}: no coverage points")
            continue
        print(f"{name}: {d['completed']} of {d['points']} points completed in {len(dats)} runs; {d['by_category']}")
        for u in d["lines_with_uncompleted_points"]:
            if u["category"] != "uvm_utility_macro":
                print(f"    :{u['line']:<4} {u['zero']}/{u['points']} not completed  [{u['category']}]  {u['source'][:80]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
