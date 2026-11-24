#!/usr/bin/env bash
# Runs the SBY smoke jobs with every solver engine and prints the wall time of each.
# Usage (from the repository root): docker/run.sh bash docker/smoke/run_smoke.sh
# Work directories are written to $SMOKE_OUT (default /tmp/sby-smoke), not to the repository.
set -uo pipefail
cd "$(dirname "$0")"
OUT=${SMOKE_OUT:-/tmp/sby-smoke}
mkdir -p "$OUT"
rc=0
printf '%-18s %-10s %-14s %s\n' job engine exit/status wall_s
for job in counter counter_fail; do
  for eng in z3 yices bitwuzla boolector; do
    t0=$(date +%s%N)
    if sby -f -d "$OUT/${job}_$eng" "$job.sby" "$eng" > "$OUT/${job}_$eng.log" 2>&1; then st=exit0; else st=exit$?; rc=1; fi
    t1=$(date +%s%N)
    res=$(awk '{print $1}' "$OUT/${job}_$eng/status" 2>/dev/null || echo none)
    ms=$(( (t1 - t0) / 1000000 ))
    printf '%-18s %-10s %-14s %d.%03d\n' "$job" "$eng" "$st/$res" $((ms / 1000)) $((ms % 1000))
  done
done
exit $rc
