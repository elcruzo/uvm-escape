#!/usr/bin/env bash
# Runs a command inside the pinned toolchain image with the repository mounted at /work.
#
#   docker/run.sh <command> [args...]      e.g. docker/run.sh bash scripts/setup.sh
#   docker/run.sh                          interactive shell
#
# Mount layout (see docker/README.md, section 4):
#   <repo>                      -> /work         bind mount, read-write
#   volume tapeout-venv-<key>   -> /work/.venv   Linux virtualenv, hidden from the host
#   volume tapeout-build-<key>  -> /work/build   Linux build tree, hidden from the host
# <key> is the first 12 hex digits of sha256(absolute repository path).
#
# Environment:
#   TAPEOUT_IMAGE        image reference (default tapeout-toolchain:20261123)
#   TAPEOUT_DOCKER_ARGS  extra arguments for `docker run`, word-split (e.g. "-v /host/out:/out")
set -euo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO=$(cd "$HERE/.." && pwd)
IMAGE=${TAPEOUT_IMAGE:-tapeout-toolchain:20261123}
HOST_UID=$(id -u)
HOST_GID=$(id -g)

if command -v sha256sum >/dev/null 2>&1; then
  KEY=$(printf '%s' "$REPO" | sha256sum | cut -c1-12)
else
  KEY=$(printf '%s' "$REPO" | shasum -a 256 | cut -c1-12)
fi
VOL_VENV=tapeout-venv-$KEY
VOL_BUILD=tapeout-build-$KEY

if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
  echo "run.sh: image $IMAGE not found; build it with: docker build -t $IMAGE $HERE" >&2
  exit 125
fi

# A new named volume is owned by root. Create each volume once and hand its
# root directory to the calling UID/GID.
for vol in "$VOL_VENV" "$VOL_BUILD"; do
  if ! docker volume inspect "$vol" >/dev/null 2>&1; then
    docker volume create --label tapeout.repo="$REPO" "$vol" >/dev/null
    docker run --rm --user 0:0 -v "$vol":/v "$IMAGE" chown "$HOST_UID:$HOST_GID" /v
  fi
done

# Docker creates the mount points .venv/ and build/ in the bind-mounted repository
# when they are absent. An empty .venv/ on the host makes a later host-side
# scripts/setup.sh skip `python3 -m venv`. Remove mount points this invocation
# created; rmdir only removes empty directories, so host content is never deleted.
created=()
for d in .venv build; do
  [ -e "$REPO/$d" ] || created+=("$d")
done
cleanup() {
  for d in ${created[@]+"${created[@]}"}; do
    rmdir "$REPO/$d" 2>/dev/null || true
  done
}
trap cleanup EXIT

tty_args=()
if [ -t 0 ] && [ -t 1 ]; then tty_args=(-it); elif [ ! -t 0 ]; then tty_args=(-i); fi

[ $# -gt 0 ] || set -- bash

# scripts/setup.sh creates the virtualenv only when the directory .venv is absent.
# The volume mount makes /work/.venv exist (empty) on first use, so the virtualenv
# is created here with the same command setup.sh uses, then the requested command
# replaces the shell.
BOOTSTRAP='[ -x /work/.venv/bin/python ] || python3 -m venv /work/.venv; exec "$@"'

# shellcheck disable=SC2086
docker run --rm ${tty_args[@]+"${tty_args[@]}"} \
  --user "$HOST_UID:$HOST_GID" \
  -e HOME=/tmp \
  -v "$REPO":/work \
  -v "$VOL_VENV":/work/.venv \
  -v "$VOL_BUILD":/work/build \
  -w /work \
  ${TAPEOUT_DOCKER_ARGS:-} \
  "$IMAGE" bash -c "$BOOTSTRAP" run.sh "$@"
