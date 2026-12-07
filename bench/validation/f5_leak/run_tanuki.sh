#!/usr/bin/env bash
# Run the F5 setup-leak oracle on tanuki, in the agent sandbox image, for the repository's generator and two mutants.
#   bench/validation/f5_leak/run_tanuki.sh [draws]        (default 301: draws 0..199 fit, 200..300 test)
# The repository goes up without .git, build caches (only the generated RTL in build/ipgen goes), results or any organiser-only
# material (.hidden, .secret_seed). Phase 1 draws each generator's draw 0 with builds allowed, so every simulator a generator
# needs is compiled once before the parallel draws (which may not build). At most 6 generator processes at a time (tanuki is
# shared). A generator process that fails fails the run. Reports come back to bench/validation/outputs/F5_LEAK_<gen>.json.
set -euo pipefail
DRAWS=${1:-301}
REPO=$(cd "$(dirname "$0")/../../.." && pwd)
H=tanuki
W='agent-work/sbb-f5leak'
IMG=localhost/scoreboardbench-sandbox:20261123-amd64
ssh $H "mkdir -p $W/repo $W/gen"
rsync -a --delete --exclude .git --include /build/ --include '/build/ipgen/***' --exclude '/build/*' --exclude build --exclude bench/.hidden \
  --exclude bench/.secret_seed --exclude bench/.work --exclude results --exclude paper --exclude '__pycache__' --exclude '*.DS_Store' "$REPO/" "$H:$W/repo/"
for c in 2e90318 8fc7a57; do git -C "$REPO" show "$c:bench/gen/templates.py" | ssh $H "cat > $W/gen/templates_$c.py"; done
ssh $H "cd $W && docker run --rm --network none --userns=keep-id --user \$(id -u):\$(id -g) -v \$PWD:/w -w /w/repo/bench/validation/f5_leak \
  -e SB_REPO=/w/repo -e HOME=/w/home -e PYTHONPATH=/w/repo/bench/gen:/w/repo/bench/graders $IMG bash -c '
  set -u
  mkdir -p /w/home /w/out_repo /w/out_m2e90318 /w/out_m8fc7a57
  first() {  # generator label, templates file or empty
    SB_ALLOW_BUILD=1 SB_GENERATOR=\$1 SB_SCR=/w/out_\$1 SB_TEMPLATES=\$2 python3 gen.py 0 7 1 0 > /w/out_\$1/gen_first.log 2>&1 \
      || { echo phase1 \$1 failed; tail -20 /w/out_\$1/gen_first.log; exit 1; }
  }
  first repo \"\"; first m2e90318 /w/gen/templates_2e90318.py; first m8fc7a57 /w/gen/templates_8fc7a57.py
  run() {  # generator label, templates file or empty, first template, last
    SB_GENERATOR=\$1 SB_SCR=/w/out_\$1 SB_TEMPLATES=\$2 python3 gen.py \$3 \$4 $DRAWS 1 > /w/out_\$1/gen_\$3.log 2>&1
    echo \$? > /w/out_\$1/rc_\$3
  }
  run repo \"\" 0 3 & run repo \"\" 4 7 &
  run m2e90318 /w/gen/templates_2e90318.py 0 3 & run m2e90318 /w/gen/templates_2e90318.py 4 7 &
  run m8fc7a57 /w/gen/templates_8fc7a57.py 0 3 & run m8fc7a57 /w/gen/templates_8fc7a57.py 4 7 &
  wait
  for f in /w/out_*/rc_*; do [ \"\$(cat \$f)\" = 0 ] || { echo generation failed: \$f; tail -20 \${f%/*}/gen_\${f##*_}.log; exit 1; }; done
  echo generated'"
ssh $H "cd $W && export UV_CACHE_DIR=\$HOME/agent-work/carry/uv-cache && for g in repo m2e90318 m8fc7a57; do \
  uv run --no-project --with numpy --with scikit-learn python repo/bench/validation/f5_leak/leak.py out_\$g out_\$g > out_\$g/leak.log 2>&1; done"
TEMPLATES_SHA=$(ssh $H "sha256sum $W/repo/bench/gen/templates.py" | cut -d' ' -f1)  # the bytes the generator ran from
for g in repo m2e90318 m8fc7a57; do scp -q "$H:$W/out_$g/leak_report_setup.json" "$REPO/bench/validation/outputs/F5_LEAK_$g.json"; done
printf '{"templates_sha256": "%s", "draws": %s, "mutants": {"m2e90318": "2e90318", "m8fc7a57": "8fc7a57"}, "image": "%s"}\n' \
  "$TEMPLATES_SHA" "$DRAWS" "$IMG" > "$REPO/bench/validation/outputs/F5_LEAK_provenance.json"
cd "$REPO/bench/validation/f5_leak"
python3 check.py ../outputs/F5_LEAK_repo.json
python3 check.py ../outputs/F5_LEAK_m2e90318.json --expect-leak
python3 check.py ../outputs/F5_LEAK_m8fc7a57.json --expect-leak
