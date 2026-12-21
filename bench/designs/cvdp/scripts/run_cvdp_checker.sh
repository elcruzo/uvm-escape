#!/bin/bash
# Run a CVDP problem's UNMODIFIED cocotb harness (harness/src/*) against a given RTL file,
# mimicking the docker-compose "direct" service (pytest /src/test_runner.py) without Docker.
# usage: run_cvdp_checker.sh <problem_dir> <rtl_file> <run_name>
# Writes logs/<run_name>.log ; prints VERDICT line. Harness files are copied, never edited.
set -u
ROOT=${WORK:?set WORK to the assessment work directory}
PROB=$(cd "$1" && pwd); RTL=$(cd "$(dirname "$2")" && pwd)/$(basename "$2"); NAME=$3
RUN=$ROOT/runs/$NAME; rm -rf "$RUN"; mkdir -p "$RUN/src"
cp -R "$PROB/harness/src/." "$RUN/src/"
# record harness hash so the log proves the checker is unmodified
( cd "$PROB/harness/src" && shasum -a 256 *.py ) > "$RUN/harness_sha256.txt"
# load .env (KEY = VALUE), then point VERILOG_SOURCES at the candidate RTL
while IFS= read -r line; do
  [[ "$line" =~ ^[[:space:]]*([A-Za-z_]+)[[:space:]]*=[[:space:]]*(.*)$ ]] || continue
  k=${BASH_REMATCH[1]}; v=$(echo "${BASH_REMATCH[2]}" | sed 's/[[:space:]]*$//')
  export "$k=$v"
done < "$PROB/harness/src/.env"
export VERILOG_SOURCES="$RTL" PYTHONPATH="$RUN/src" PATH="$ROOT/venv/bin:/opt/homebrew/bin:$PATH"
cd "$RUN"
{
  echo "# problem=$PROB rtl=$RTL"; echo "# rtl sha256: $(shasum -a 256 "$RTL" | cut -d' ' -f1)"
  echo "# harness sha256:"; cat harness_sha256.txt
  echo "# env: SIM=$SIM TOPLEVEL=$TOPLEVEL MODULE=$MODULE"
  pytest -s -p no:cacheprovider "$RUN/src/test_runner.py" -v 2>&1
  echo "# pytest exit=$?"
} > "$ROOT/logs/$NAME.log" 2>&1
rc=$(grep '^# pytest exit=' "$ROOT/logs/$NAME.log" | sed 's/.*=//')
summary=$(grep -E "TESTS=|FAIL=|PASS=" "$ROOT/logs/$NAME.log" | tail -1)
if [ "$rc" = 0 ]; then echo "VERDICT $NAME: PASS (checker accepts) | $summary"; else echo "VERDICT $NAME: FAIL (checker rejects, rc=$rc) | $summary"; fi
