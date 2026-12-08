#!/usr/bin/env bash
# o7_f3_check.py on tanuki in the agent sandbox image, on two scratch copies of the repository: this tree, and this tree with the
# oracle files of PREFIX_DIR (the pre-fix spec_pattgen/pattgen_spec_model.py). Records come back to bench/validation/outputs/.
#   bench/validation/o7_f3_tanuki.sh PREFIX_DIR
set -euo pipefail
PREFIX=$1
REPO=$(cd "$(dirname "$0")/../.." && pwd)
H=tanuki
W='agent-work/sbb-o7'
IMG=localhost/scoreboardbench-sandbox:20261123-amd64
for c in new prefix; do
  ssh $H "mkdir -p $W/$c"
  rsync -a --delete --exclude .git --include /build/ --include '/build/ipgen/***' --exclude '/build/*' --exclude build --exclude bench/.hidden \
    --exclude bench/.secret_seed --exclude bench/.work --exclude results --exclude paper --exclude '__pycache__' --exclude '*.DS_Store' \
    "$REPO/" "$H:$W/$c/"
done
scp -q "$PREFIX/pattgen_spec_model.py" "$H:$W/prefix/spec_pattgen/pattgen_spec_model.py"
ssh $H "cd $W && for c in new prefix; do docker run --rm --network none --userns=keep-id --user \$(id -u):\$(id -g) -v \$PWD/\$c:/w -w /w \
  -e SB_REPO=/w -e SB_ALLOW_BUILD=1 -e HOME=/tmp $IMG python3 bench/validation/o7_f3_check.py /w/o7_f3.json > \$c.log 2>&1 & done; wait; tail -n 5 new.log prefix.log"
scp -q "$H:$W/new/o7_f3.json" "$REPO/bench/validation/outputs/O7_F3.json"
scp -q "$H:$W/prefix/o7_f3.json" "$REPO/bench/validation/outputs/O7_F3_prefix.json"
