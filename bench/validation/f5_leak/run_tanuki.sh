#!/usr/bin/env bash
# Run the F5 setup-leak oracle on tanuki, in the agent sandbox image, for the repository's generator and two mutants.
#   bench/validation/f5_leak/run_tanuki.sh [draws]        (default 1001: draws 0..199 fit, 200..1000 test, 801 instances)
# 1001 draws, not 301: at 101 test instances the tests miss item lifts up to about 0.10 and pass-rate leaks of 3-5%; at 801
# they miss about 0.05 and 1% (bench/AUDIT_05d.md section 3).
# The repository goes up without .git, build caches (only the generated RTL in build/ipgen goes), results or organiser-only
# material (.hidden, .secret_seed). Each generator first builds every simulator its F5 kinds can evaluate (build_sims.py;
# draws may not build), then draws in four chunks of two templates. A failed process fails the run. Reports come back to
# bench/validation/outputs/F5_LEAK_<gen>.json, with F5_LEAK_provenance.json binding them to the code and image they ran on.
set -euo pipefail
DRAWS=${1:-1001}
REPO=$(cd "$(dirname "$0")/../../.." && pwd)
H=tanuki
W='agent-work/sbb-f5leak'
IMG=localhost/scoreboardbench-sandbox:20261123-amd64
GENS="repo m2e90318 m8fc7a57"
ssh $H "mkdir -p $W/repo $W/gen && rm -rf $W/out_*"
rsync -a --delete --exclude .git --include /build/ --include '/build/ipgen/***' --exclude '/build/*' --exclude build --exclude bench/.hidden \
  --exclude bench/.secret_seed --exclude bench/.work --exclude results --exclude paper --exclude '__pycache__' --exclude '*.DS_Store' "$REPO/" "$H:$W/repo/"
for c in 2e90318 8fc7a57; do git -C "$REPO" show "$c:bench/gen/templates.py" | ssh $H "cat > $W/gen/templates_$c.py"; done
ssh $H "cd $W && docker run --rm --network none --userns=keep-id --user \$(id -u):\$(id -g) -v \$PWD:/w -w /w/repo/bench/validation/f5_leak \
  -e SB_REPO=/w/repo -e HOME=/w/home -e PYTHONPATH=/w/repo/bench/gen:/w/repo/bench/graders -e PYTHONDONTWRITEBYTECODE=1 $IMG bash -c '
  set -u
  mkdir -p /w/home
  tpl() { case \$1 in repo) echo \"\";; *) echo /w/gen/templates_\${1#m}.py;; esac; }
  for g in $GENS; do
    mkdir -p /w/out_\$g
    SB_ALLOW_BUILD=1 SB_TEMPLATES=\$(tpl \$g) python3 build_sims.py > /w/out_\$g/build.log 2>&1 || { echo build \$g failed; tail -20 /w/out_\$g/build.log; exit 1; }
  done
  run() {  # generator, first template, last
    SB_GENERATOR=\$1 SB_SCR=/w/out_\$1 SB_TEMPLATES=\$(tpl \$1) python3 gen.py \$2 \$3 $DRAWS 0 > /w/out_\$1/gen_\$2.log 2>&1
    echo \$? > /w/out_\$1/rc_\$2
  }
  for g in $GENS; do run \$g 0 1 & run \$g 2 3 & run \$g 4 5 & run \$g 6 7 & done
  wait
  for f in /w/out_*/rc_*; do [ \"\$(cat \$f)\" = 0 ] || { echo generation failed: \$f; tail -20 \${f%/*}/gen_\${f##*_}.log; exit 1; }; done
  echo generated'"
ssh $H "cd $W && export UV_CACHE_DIR=\$HOME/agent-work/carry/uv-cache && for g in $GENS; do \
  uv run --no-project --with numpy --with scikit-learn python repo/bench/validation/f5_leak/leak.py out_\$g out_\$g > out_\$g/leak.log 2>&1; done"
for g in $GENS; do scp -q "$H:$W/out_$g/leak_report_setup.json" "$REPO/bench/validation/outputs/F5_LEAK_$g.json"; done
# what the run ran on: the bytes on tanuki, and the image by its ID (a tag can be moved)
ssh $H "cd $W && sha256sum repo/bench/gen/templates.py repo/bench/validation/f5_leak/{feats,gen,leak,check,build_sims}.py repo/spec_pattgen/pattgen_spec_model.py repo/spec/pwm_spec_model.py gen/templates_2e90318.py gen/templates_8fc7a57.py && docker image inspect --format '{{.Id}}' $IMG" \
  | DRAWS=$DRAWS IMG=$IMG OUT="$REPO/bench/validation/outputs/F5_LEAK_provenance.json" python3 -c '
import json, os, sys
lines = sys.stdin.read().split()
sha = {path.replace("repo/", "").replace("gen/templates_", "mutant_templates_"): h for h, path in zip(lines[0:-1:2], lines[1:-1:2])}
json.dump(dict(draws=int(os.environ["DRAWS"]), image=lines[-1], image_tag=os.environ["IMG"], mutants={"m2e90318": "2e90318", "m8fc7a57": "8fc7a57"},
               sha256=sha), open(os.environ["OUT"], "w"), indent=1)
print("provenance written")'
cd "$REPO/bench/validation/f5_leak"
python3 check.py ../outputs/F5_LEAK_repo.json
python3 check.py ../outputs/F5_LEAK_m2e90318.json --expect-leak
python3 check.py ../outputs/F5_LEAK_m8fc7a57.json --expect-leak
