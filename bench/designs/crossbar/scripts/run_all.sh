#!/bin/bash
# Regenerates every result cited in REPORT.md. Needs build/obj_instr and build/obj_instr_origrtl
# (scripts/build_instr.sh and scripts/build_instr.sh orig). Output: logs/matrix_*.txt, logs/runs/*.log
set -u
HERE=$(cd "$(dirname "$0")/.." && pwd); R=$HERE/scripts/run1.sh
cd "$HERE"
TESTS="test_write test_read test_transaction test_multi_tr test_arbitrage"

# 1. Baseline: ORIGINAL rtl/cross_bar.sv, original tests, original (race-prone) drivers vs race-free nba drivers
{ for drv in orig nba; do for t in $TESTS; do for s in 1 2 3; do
  WALL=120 $R origrtl base_${drv}_${t}_s$s +UVM_TESTNAME=$t +DRV=$drv +verilator+seed+$s +MAXT=200000
done; done; done
  for t in $TESTS; do for s in 1 2 3; do
  WALL=120 $R origrtl base_nbarand_${t}_s$s +UVM_TESTNAME=$t +DRV=nba +ACKD=-1 +RESPD=-1 +verilator+seed+$s +MAXT=200000
done; done; } > logs/matrix_baseline.txt 2>&1

# 2. Fault matrix: fault-injectable copy, race-free drivers, original tests
{ for m in 0 1 2 3 4 5 6 7 8 9 10 11 12 13 20 21; do for t in $TESTS; do
  WALL=120 $R instr mut${m}_${t}_s1 +UVM_TESTNAME=$t +DRV=nba +MUT=$m +verilator+seed+1 +MAXT=200000 +POST=30
done; done
  for m in 0 1 2 5 9 10 13; do for s in 2 3; do
  WALL=120 $R instr mut${m}_test_transaction_s$s +UVM_TESTNAME=test_transaction +DRV=nba +ACKD=-1 +RESPD=-1 +MUT=$m +verilator+seed+$s +MAXT=200000 +POST=30
done; done; } > logs/matrix_mutants.txt 2>&1

# 3. Directed scenarios (instr_test + list_vseq; +TR<k>=master,cmd,addr,wdata,gap_cycles)
L="+UVM_TESTNAME=instr_test +SEQ=list +DRV=nba +MAXT=20000"
{
# FA-1 strict alternation (ARBITRAGE mode) on the ORIGINAL rtl: master 0 alone issues two writes
$R origrtl dir_fa1_arb_m0only        $L +ARB +NTR=2 +TR0=0,1,00000010,11111111,0 +TR1=0,1,00000020,22222222,0
$R origrtl dir_fa1_noarb_m0only      $L      +NTR=2 +TR0=0,1,00000010,11111111,0 +TR1=0,1,00000020,22222222,0
$R origrtl dir_fa1_arb_m1first       $L +ARB +NTR=2 +TR0=1,1,80000010,11111111,0 +TR1=0,1,00000020,22222222,4
# FA-2 zero-wait slave (ack in the first cycle of req) on the ORIGINAL rtl and on the concurrent crossbar
$R origrtl dir_fa2_zerowait_orig_w   $L +ACKD=-2 +NTR=1 +TR0=0,1,00000010,11111111,0
$R origrtl dir_fa2_zerowait_orig_w2  $L +ACKD=-2 +NTR=2 +TR0=0,1,00000010,11111111,0 +TR1=1,1,80000020,22222222,6
$R origrtl dir_fa2_zerowait_orig_r   $L +ACKD=-2 +NTR=1 +TR0=0,0,00000010,0,0
$R instr   dir_fa2_zerowait_m20_w    $L +ACKD=-2 +MUT=20 +NTR=2 +TR0=0,1,00000010,11111111,0 +TR1=1,1,00000020,22222222,0
$R origrtl dir_fa2_ackd0_orig_w2     $L +ACKD=0  +NTR=2 +TR0=0,1,00000010,11111111,0 +TR1=1,1,80000020,22222222,6
# FA-3 pairing: two correct transactions whose master-side and slave-side completion orders differ
$R instr   dir_fa3_pipe_m21          $L +MUT=21 +ACKD=0 +RESPD=1 +NTR=2 +TR0=0,0,00000004,0,0 +TR1=1,1,80000008,abcd0001,2
$R instr   dir_fa3_pipe_m20_control  $L +MUT=20 +ACKD=0 +RESPD=1 +NTR=2 +TR0=0,0,00000004,0,0 +TR1=1,1,80000008,abcd0001,2
$R instr   dir_fa3_tie_m20           $L +MUT=20 +ACKD=0 +RESPD=1 +NTR=2 +TR0=0,0,00000004,0,0 +TR1=1,0,80000008,0,0
# E-6 end-of-test window: spurious write after 4 idle cycles; last-transaction case vs mid-test gap case
$R instr   dir_e6_spurious_end       $L +MUT=6 +POST=30 +NTR=2 +TR0=0,1,00000010,11111111,0 +TR1=0,1,80000020,22222222,0
$R instr   dir_e6_spurious_midgap    $L +MUT=6 +POST=30 +NTR=2 +TR0=0,1,00000010,11111111,0 +TR1=0,1,80000020,22222222,10
$R instr   dir_e6_control_mut0       $L +MUT=0 +POST=30 +NTR=2 +TR0=0,1,00000010,11111111,0 +TR1=0,1,80000020,22222222,10
# E-1 misroute, single directed write (pin-level witness)
$R instr   dir_e1_misroute_w         $L +MUT=1 +TRACE +NTR=1 +TR0=0,1,80000010,11111111,0
} > logs/matrix_directed.txt 2>&1

# 4. Liveness of the ORIGINAL rtl under legal stimulus: m1 served while m0 starts requesting, m1 then idle
{
$R origrtl dir_d7_deadlock_orig $L +ACKD=2 +NTR=2 +TR0=1,1,00000010,11111111,0 +TR1=0,1,00000020,22222222,1
$R instr   dir_d7_deadlock_m20  $L +MUT=20 +ACKD=2 +NTR=2 +TR0=1,1,00000010,11111111,0 +TR1=0,1,00000020,22222222,1
} >> logs/matrix_directed.txt 2>&1
echo done
