#!/bin/bash
# summarize.sh <matrix.txt> : one compact line per run (key verdict fields + nonzero spec counters)
awk '{o=$1; for(i=2;i<=NF;i++){ if($i~/^(watchdog|uvm_error|uvm_fatal|sb_verdict|spec_violation)=/) o=o" "$i;
  else if($i~/^(spec_|liveness_|env_)/ && $i!~/=0$/ && $i!~/^spec_violation/) o=o" "$i;
  else if($i~/^sb_summary=/){s=$i; while($i!~/"$/ && i<NF){i++; s=s" "$i}; o=o" "s} } print o}' "$1"
