#!/usr/bin/env bash
# Local-model trials on the GPU host itself (raijin). Its sshd forbids TCP forwarding, so the organiser cannot reach the model
# server; trial.py runs on the host (setups with no credential only), the sandbox and the server are local there, and the runs
# come back here to be graded by grade_run.py with the same grader as every other trial.
#   bench/runner/serve/gpu_host_trials.sh <instances file> <setup> [<setup> ...]     (setup names under bench/runner/setups, without .json)
# Runs come back to ~/agent-work/sbb-run/runs-gpu/ here. The tapeout arm runs the Tapeout CLI installed on the host at
# ~/agent-work/sbb-toolpack (the same path as on tanuki, whose environment it reuses: the lock's private git dependency cannot
# be fetched there, since no credential goes to a GPU host).
set -euo pipefail
H=raijin
REPO=$(cd "$(dirname "$0")/../../.." && pwd)
RUNNER="$REPO/bench/runner"
W='agent-work/sbb-gpu'
IMG=$(python3 -c "import json;print(json.load(open('$RUNNER/hosts.json'))['gpu-host']['image'])")
IMG_ID=$(python3 -c "import json;print(json.load(open('$RUNNER/hosts.json'))['gpu-host']['image_id'])")
INSTANCES=$(grep -v '^#' "$1" | tr '\n' ' '); shift
SETUPS="$*"
for s in $SETUPS; do
  python3 -c "import json,sys; d=json.load(open('$RUNNER/setups/$s.json')); sys.exit(any(r.get('key') for r in d['routes']))" \
    || { echo "setup $s names a credential; credentials never go to the GPU host"; exit 2; }
done
# the harness, without .git, organiser-only material or results (no env file: the setups here need no key)
ssh $H "mkdir -p $W/repo $W/runs"
rsync -a --delete --exclude .git --include /build/ --include '/build/ipgen/***' --exclude '/build/*' --exclude build --exclude bench/.hidden \
  --exclude bench/.secret_seed --exclude bench/.work --exclude results --exclude paper --exclude '__pycache__' --exclude '*.DS_Store' \
  --exclude '.env' "$REPO/" "$H:$W/repo/"
# the bundles, built here (rendering needs the organiser's simulators); public instances only (bundle_for.py refuses others)
B=~/agent-work/sbb-run/bundles-gpu
mkdir -p "$B"
for i in $INSTANCES; do (cd "$RUNNER" && python3 bundle_for.py "$i" "$B/$i" > "$B/$i.sha256"); done
rsync -a --delete "$B/" "$H:$W/bundles/"
# the sandbox image, by ID (copied from tanuki through this machine only when raijin lacks it)
if [ "$(ssh $H "docker image inspect --format '{{.Id}}' $IMG 2>/dev/null")" != "$IMG_ID" ]; then
  ssh tanuki "podman save $IMG" | ssh $H "podman load"
  [ "$(ssh $H "docker image inspect --format '{{.Id}}' $IMG")" = "$IMG_ID" ] || { echo "image on $H is not $IMG_ID"; exit 1; }
fi
"$RUNNER/serve/gpt_oss.sh" $H start
trap '"$RUNNER/serve/gpt_oss.sh" $H stop' EXIT
for i in $(seq 1 60); do ssh $H "curl -sf 127.0.0.1:18080/health" > /dev/null && break; sleep 5; done
ssh $H "curl -sf 127.0.0.1:18080/health" > /dev/null || { echo "model server not healthy"; exit 1; }
"$RUNNER/serve/gpt_oss.sh" $H status
# two trials at a time: the server has two slots of 65536 tokens. Propagate each trial's exit status through xargs,
# while still pulling and grading any completed runs before exiting non-zero on failure.
trial_rc=0
ssh $H "cd $W/repo/bench/runner && export SBB_TAPEOUT_DIR=\$HOME/agent-work/sbb-toolpack && for i in $INSTANCES; do for s in $SETUPS; do echo \$i \$s; done; done \
  | xargs -P 2 -L 1 sh -c 'python3 trial.py --instance \$0 --setup setups/\$1.json --host gpu-host --no-grade --bundle \$HOME/$W/bundles/\$0 --label gpu-host --runs-dir \$HOME/$W/runs \
      > \$HOME/$W/trial-\$0-\$1.log 2>&1; rc=\$?; echo \"\$0 \$1 exit \$rc\"; exit \$rc'" || trial_rc=$?
mkdir -p ~/agent-work/sbb-run/runs-gpu
# runs already here were graded here: never pull (and grade) one twice
rsync -a --ignore-existing "$H:$W/runs/" ~/agent-work/sbb-run/runs-gpu/
cd "$RUNNER"
# each ungraded run's bundle must match the one built here
shopt -s nullglob
grade_rc=0
for d in ~/agent-work/sbb-run/runs-gpu/*/; do
  status=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('status',''))" "$d/record.json" 2>/dev/null) || { echo "$d: missing or unreadable record.json"; grade_rc=1; continue; }
  [ "$status" = "ungraded" ] || continue
  python3 -c "import json,sys; r=json.load(open(sys.argv[1])); sys.exit(r.get('bundle_sha256') != open(sys.argv[2]+'/'+r['instance']+'.sha256').read().strip())" "$d/record.json" "$B" \
    || { echo "$d: bundle differs from the one built here; not graded"; grade_rc=1; continue; }
  python3 grade_run.py "$d" || grade_rc=$?
done
if [ "$trial_rc" -ne 0 ] || [ "$grade_rc" -ne 0 ]; then
  echo "gpu_host_trials failed (trial_rc=$trial_rc grade_rc=$grade_rc)" >&2
  [ "$trial_rc" -ne 0 ] && exit "$trial_rc"
  exit "$grade_rc"
fi
