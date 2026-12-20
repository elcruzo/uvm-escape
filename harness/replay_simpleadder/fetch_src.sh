#!/bin/bash
# Fetch the E11 target and the UVM library into third_party/ (never committed).
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../.." && pwd); T=$ROOT/third_party; mkdir -p "$T"
C=c2cc0726eb0c7b8dc0918cae477f41011e8be063
if [ ! -d "$T/simpleadder" ]; then
  curl -fsSL "https://codeload.github.com/sabhp143/uvm-testbench-tutorial-simple-adder/zip/$C" -o "$T/simpleadder.zip"
  echo "e67ce5ee1c35cfed7f34827aa80d483b396537f36c950b949d40d00b8051f7d6  $T/simpleadder.zip" | shasum -a 256 -c -
  (cd "$T" && unzip -q simpleadder.zip && mv "uvm-testbench-tutorial-simple-adder-$C" simpleadder && rm simpleadder.zip)
fi
if [ ! -f "$T/uvm/verilator-uvm/src/uvm_pkg.sv" ]; then
  mkdir -p "$T/uvm"
  curl -fsSL https://codeload.github.com/verilator/uvm/zip/656f20d -o "$T/uvm/uvm.zip"
  (cd "$T/uvm" && unzip -q uvm.zip && mv uvm-656f20d* verilator-uvm && rm uvm.zip)
fi
echo "simpleadder: $T/simpleadder"; echo "uvm: $T/uvm/verilator-uvm/src"
