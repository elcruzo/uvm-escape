#!/usr/bin/env bash
# Serve gpt-oss-20b (ggml-org/gpt-oss-20b-GGUF, MXFP4) with llama.cpp's llama-server for the setups bare/ and
# tapeout/gpt-oss-20b-local: reasoning effort high, 131072 tokens of context over 2 slots (65536 per trial), q8_0 KV cache.
# Listens on the host's loopback only; the organiser reaches it with  ssh -N -L 18080:127.0.0.1:18080 <host>
#   bench/runner/serve/gpt_oss.sh <tanuki|raijin> start | stop | status
# tanuki (RTX 5080, 16 GB, ours): every layer on the GPU. raijin (RTX 3090 shared with its owner, who caps us at 0.45 of its
# memory, about 11 GB): the 12.1 GB of weights do not fit, so the experts of the first CPU_MOE layers run on the CPU, with
# threads inside our 8-core quota.
set -euo pipefail
H=$1
D='~/agent-work/sbb-llm'
MODEL=/share/models/hub/models--ggml-org--gpt-oss-20b-GGUF/snapshots/41e8a94d15d62070b36cf4553a0250717ecf46b8/gpt-oss-20b-MXFP4.gguf
ARGS=(-m "$MODEL" --host 127.0.0.1 --port 18080 -ngl 999 -fa on -c 131072 --parallel 2 --cache-type-k q8_0 --cache-type-v q8_0
      --jinja --chat-template-kwargs '{"reasoning_effort":"high"}' --temp 1.0 --top-p 1.0 --metrics)
case $H in
  tanuki) ;;
  raijin) ARGS+=(--n-cpu-moe "${CPU_MOE:-8}" -t 6) ;;
  *) echo "unknown host $H" >&2; exit 2 ;;
esac
# The server's own command line starts with its binary path; the ssh shell's does not, so this pattern never matches the caller.
PAT='^llama.cpp/build/bin/llama-server '
case "${2:-status}" in
  start) ssh $H "cd $D || exit 1; pgrep -f '$PAT' > /dev/null && { echo already running; exit 1; }
                 setsid nohup llama.cpp/build/bin/llama-server $(printf '%q ' "${ARGS[@]}") > server.log 2>&1 < /dev/null &
                 echo started \$!" ;;
  stop)  ssh $H "pkill -f '$PAT' && echo stopped || echo not running" ;;
  # status: the server's pid, whether it holds the GPU (open /dev/nvidia* files, libcuda mapped), its health, and GPU memory in use
  status) ssh $H "p=\$(pgrep -f '$PAT'); if [ -z \"\$p\" ]; then echo not running; else echo pid \$p; \
                  echo gpu files open: \$(ls -l /proc/\$p/fd 2>/dev/null | grep -c '/dev/nvidia'); echo libcuda mapped: \$(grep -c libcuda /proc/\$p/maps); fi; \
                  curl -s 127.0.0.1:18080/health; echo; nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader" ;;
esac
