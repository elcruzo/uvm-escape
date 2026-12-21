#!/bin/bash
# Fetch the Sigasi fork of the simpleadder tutorial (sigasi/uvm-in-vunit-tutorial-simple-adder@b198979)
# into third_party/simpleadder_sigasi (never committed). Only its scoreboard is used: it is the original
# scoreboard with the mismatch reported by uvm_error and run() renamed run_phase(). The repository has
# no licence file; the source is fetched, not redistributed.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../.." && pwd); T=$ROOT/third_party; mkdir -p "$T"
C=b198979
if [ ! -f "$T/simpleadder_sigasi/simpleadder_scoreboard.sv" ]; then
  curl -fsSL "https://codeload.github.com/sigasi/uvm-in-vunit-tutorial-simple-adder/zip/$C" -o "$T/sigasi.zip"
  echo "2727c25f96ad51cfb85df821a9ad967630caee3df5a717ccb55efc0851aba4be  $T/sigasi.zip" | shasum -a 256 -c -
  (cd "$T" && rm -rf sigasi_tmp && mkdir sigasi_tmp && cd sigasi_tmp && unzip -q ../sigasi.zip && mv uvm-in-vunit-tutorial-simple-adder-* ../simpleadder_sigasi && cd .. && rmdir sigasi_tmp && rm sigasi.zip)
fi
echo "sigasi: $T/simpleadder_sigasi"
