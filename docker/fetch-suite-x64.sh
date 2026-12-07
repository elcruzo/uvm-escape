#!/usr/bin/env bash
# Fetch the pinned x64 OSS CAD Suite archive into this directory for docker/Dockerfile.sandbox-amd64 and check its digest.
set -euo pipefail
cd "$(dirname "$0")"
f=oss-cad-suite-linux-x64-20261123.tgz
sha=c01d93f2f9091ba7eeb18540334fa0aaefa843b343cbdd627fd7669391de47ba
[ -f "$f" ] || curl -fsSL -o "$f" "https://github.com/YosysHQ/oss-cad-suite-build/releases/download/2026-11-23/$f"
echo "$sha  $f" | sha256sum -c -
