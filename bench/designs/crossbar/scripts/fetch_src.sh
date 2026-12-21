#!/bin/bash
# Fetch the pinned target into src/ and verify the archive hash.
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)
SHA=c2a7f001eb3076d384a4fa4b3b9ca716fe2a70b8
WANT=28e5baafba06190baff79800c96c467c654a1d90a89e5fd8e941ce1c31758a05
A=$HERE/archive-$SHA.tar.gz
[ -f "$A" ] || curl -sSL -o "$A" "https://github.com/yuravg/uvm_tb_cross_bar/archive/$SHA.tar.gz"
GOT=$(shasum -a 256 "$A" | cut -d' ' -f1)
[ "$GOT" = "$WANT" ] || { echo "sha256 mismatch: $GOT"; exit 1; }
mkdir -p "$HERE/src" && tar -xzf "$A" -C "$HERE/src"
echo "ok: $HERE/src/uvm_tb_cross_bar-$SHA"
