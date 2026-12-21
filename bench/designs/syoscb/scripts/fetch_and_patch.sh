#!/bin/bash
# Re-create src/ (pinned archive, sha256-checked) and build/patched/ (archive + patches_verilator_build.diff).
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd); cd "$ROOT"
SHA=c84b69f4317f68f13344de8c34a5e269ffb8ff8a
SUM=e84d2fd10b8490bad04227a972576bdaabf20d20d46ff109acd8f613252275e5
mkdir -p archives src
[ -f archives/yuravg_c84b69f.tar.gz ] || curl -sL -o archives/yuravg_c84b69f.tar.gz https://codeload.github.com/yuravg/uvm_syoscb/tar.gz/$SHA
echo "$SUM  archives/yuravg_c84b69f.tar.gz" | shasum -a 256 -c -
[ -d src/uvm_syoscb-$SHA ] || tar -xzf archives/yuravg_c84b69f.tar.gz -C src
rm -rf "${1:-build/patched}"; mkdir -p "${1:-build/patched}"
rsync -a --exclude docs src/uvm_syoscb-$SHA/ "${1:-build/patched}/"
patch -s -p2 -d "${1:-build/patched}" < patches_verilator_build.diff
echo "patched tree: ${1:-build/patched}"
