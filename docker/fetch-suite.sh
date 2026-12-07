#!/usr/bin/env bash
# Fetch the pinned OSS CAD Suite archive for docker/Dockerfile.sandbox into this directory and check its digest.
#   fetch-suite.sh arm64|x64
set -euo pipefail
cd "$(dirname "$0")"
case "${1:-}" in
  arm64) sha=f600855a01988dcba5add714e3afa8b3c4813dfa492b4e2e687739b1626c6f53 ;;
  x64)   sha=c01d93f2f9091ba7eeb18540334fa0aaefa843b343cbdd627fd7669391de47ba ;;
  *)     echo "usage: $0 arm64|x64" >&2; exit 2 ;;
esac
f=oss-cad-suite-linux-$1-20261123.tgz
[ -f "$f" ] || curl -fsSL -o "$f" "https://github.com/YosysHQ/oss-cad-suite-build/releases/download/2026-11-23/$f"
echo "$sha  $f" | sha256sum -c -
