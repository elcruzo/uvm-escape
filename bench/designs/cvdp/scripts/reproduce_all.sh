#!/bin/bash
# Re-run every verdict cited in REPORT.md. Output: logs/summary.txt
cd ${WORK:?set WORK to the assessment work directory}
S=scripts/run_cvdp_checker.sh; O=scripts/run_oracle.sh
{
echo "## CVDP checker (unmodified cocotb harness, Icarus 13, cocotb 2.0.1)"
for v in arbiter_ref arbiter_neg_gross arbiter_esc_index arbiter_esc_valid arbiter_ref_syncreset arbiter_spec arbiter_spec_v2 arbiter_ref_combstage; do $S src/problems/fixed_arbiter_0001 rtl/$v.sv $v | cut -d'|' -f1; done
for v in lfsr_ref lfsr_neg_gross lfsr_esc_freeze lfsr_esc_syncreset; do $S src/problems/lfsr_0001 rtl/$v.sv $v | cut -d'|' -f1; done
for v in axis_buggy_cvdp axis_fix axis_esc_overwrite axis_esc_validstuck; do $S src/problems/axis_broadcaster_0001 rtl/$v.sv $v | cut -d'|' -f1; done
echo "## Independent spec oracle (scripts/oracles/*.sv, Icarus 13)"
for v in arbiter_ref arbiter_neg_gross arbiter_esc_index arbiter_esc_valid arbiter_ref_syncreset arbiter_spec arbiter_spec_v2; do $O arbiter rtl/$v.sv $v; done
for v in lfsr_ref lfsr_neg_gross lfsr_esc_freeze lfsr_esc_syncreset; do $O lfsr rtl/$v.sv $v; done
for v in axis_buggy_cvdp axis_fix axis_esc_overwrite axis_esc_validstuck; do timeout 60 $O axis rtl/$v.sv $v; done
} 2>&1 | tee logs/summary.txt
