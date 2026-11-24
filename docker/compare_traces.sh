#!/usr/bin/env bash
# Host/container simulation equivalence check (docker/VALIDATION.md, section 4).
# Runs rtl_harness/run_rtl.py for 3 configurations x {master, eg} x 2 write-time values
# on the host and in the container, then compares the 12 trace pairs byte for byte.
# The write-time option of run_rtl.py is selected by WR_FLAG (default --en-wr-at) and
# its two values by WR_VALUES (default "5 17").
# The host side reads the host build/ and .venv; it rebuilds build/rtl_<variant> only
# if run_rtl.py finds the cached simulator out of date.
# Usage (on the host, from any directory): docker/compare_traces.sh [output-dir]
set -uo pipefail
REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
OUT=${1:-$(mktemp -d /tmp/tapeout-traces.XXXXXX)}
mkdir -p "$OUT/host" "$OUT/container"
N=2000
WR_FLAG=${WR_FLAG:---en-wr-at}
read -r -a WR_VALUES <<< "${WR_VALUES:-5 17}"
names=(default blink heartbeat)
cfgs=(""
      "blink_en=1 dc_a=0x2000 dc_b=0xa000 blink_x=3 blink_y=2"
      "clk_div=1 dc_resn=2 invert=1 phase_delay=0x4000 blink_en=1 htbt_en=1 dc_a=0x1000 dc_b=0xc000 blink_x=1 blink_y=0x800")
cd "$REPO"
jobs=()
for i in 0 1 2; do for v in master eg; do for w in "${WR_VALUES[@]}"; do
  jobs+=("${names[$i]}_${v}_wr${w}|--variant $v --n-cycles $N $WR_FLAG $w ${cfgs[$i]}")
done; done; done

for j in "${jobs[@]}"; do
  # shellcheck disable=SC2086
  python3 rtl_harness/run_rtl.py --out "$OUT/host/${j%%|*}.txt" ${j#*|} > "$OUT/host/${j%%|*}.stdout" || echo "HOST RUN FAILED: ${j%%|*}"
done

script=""
for j in "${jobs[@]}"; do
  script+="python3 rtl_harness/run_rtl.py --out /out/${j%%|*}.txt ${j#*|} > /out/${j%%|*}.stdout || echo CONTAINER RUN FAILED: ${j%%|*}; "
done
TAPEOUT_DOCKER_ARGS="-v $OUT/container:/out" "$REPO/docker/run.sh" bash -c "$script"

echo "harness sources (sha256):"
shasum -a 256 rtl_harness/run_rtl.py rtl_harness/pwm_rtl_wrap.sv rtl_harness/trace_tb.sv tools/trace.py
rc=0
printf '%-22s %-9s %-6s %-6s %s\n' trace result lines stdout sha256
for j in "${jobs[@]}"; do
  n=${j%%|*}
  if cmp -s "$OUT/host/$n.txt" "$OUT/container/$n.txt"; then r=IDENTICAL; else r=DIFFERENT; rc=1; fi
  if cmp -s "$OUT/host/$n.stdout" "$OUT/container/$n.stdout"; then s=same; else s=DIFF; rc=1; fi
  [ -s "$OUT/host/$n.txt" ] && [ -s "$OUT/container/$n.txt" ] || { r=MISSING; rc=1; }
  printf '%-22s %-9s %-6s %-6s %s\n' "$n" "$r" "$(wc -l < "$OUT/host/$n.txt" 2>/dev/null | tr -d ' ')" "$s" \
    "$(shasum -a 256 "$OUT/container/$n.txt" 2>/dev/null | cut -d' ' -f1)"
done
echo "output directory: $OUT"
exit $rc
