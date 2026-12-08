#!/usr/bin/env bash
# Regenerate the public instances whose template id contains SUBSTR on tanuki, in the agent sandbox image (builds allowed), from
# this tree (public seed only; no organiser material leaves this machine). The new files come back to STAGE, not into the
# repository, so they can be compared with the committed ones first.
#   bench/gen/regen_public_tanuki.sh SUBSTR STAGE
set -euo pipefail
SUB=$1 STAGE=$2
REPO=$(cd "$(dirname "$0")/../.." && pwd)
H=tanuki
W="agent-work/sbb-regen-$SUB"
IMG=localhost/scoreboardbench-sandbox:20261123-amd64
ssh $H "mkdir -p $W/repo"
rsync -a --delete --exclude .git --include /build/ --include '/build/ipgen/***' --exclude '/build/*' --exclude build --exclude bench/.hidden \
  --exclude bench/.secret_seed --exclude bench/.work --exclude results --exclude paper --exclude '__pycache__' --exclude '*.DS_Store' \
  "$REPO/" "$H:$W/repo/"
ssh $H "cd $W && docker run --rm --network none --userns=keep-id --user \$(id -u):\$(id -g) -v \$PWD/repo:/w -w /w -e SB_REPO=/w \
  -e SB_ALLOW_BUILD=1 -e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 $IMG python3 bench/gen/generate.py --split public --only $SUB > gen.log 2>&1; \
  rc=\$?; echo GEN_EXIT=\$rc; tail -n 20 gen.log; exit \$rc"   # a failed generator fails this script; nothing is staged
mkdir -p "$STAGE"
rsync -a "$H:$W/repo/bench/instances/public/" "$STAGE/"
