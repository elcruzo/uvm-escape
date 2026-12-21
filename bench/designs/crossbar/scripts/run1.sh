#!/bin/bash
# run1.sh <instr|origrtl> <tag> [plusargs...]  -> logs/runs/<tag>.log ; prints "<tag> <RESULT fields>"
# Runs one simulation of the instrumented replay with a wall-clock limit; the sim's own watchdog is +MAXT (ns).
HERE=$(cd "$(dirname "$0")/.." && pwd)
case "$1" in instr) B=$HERE/build/obj_instr/Vcross_bar_tb;; origrtl) B=$HERE/build/obj_instr_origrtl/Vcross_bar_tb;; *) echo "bad build"; exit 2;; esac
TAG=$2; shift 2
mkdir -p "$HERE/logs/runs"
L=$HERE/logs/runs/$TAG.log
echo "CMD $(basename $(dirname $B)) +UVM_NO_RELNOTES $*" > "$L"
timeout ${WALL:-240} "$B" +UVM_NO_RELNOTES "$@" >> "$L" 2>&1
rc=$?
R=$(grep -E "^RESULT" "$L" | sed 's/uvm_warning=[0-9]* //')
W=$(grep -q WATCHDOG "$L" && echo " watchdog=1" || echo " watchdog=0")
[ -z "$R" ] && R="RESULT none rc=$rc"
echo "$TAG rc=$rc$W ${R#RESULT }"
