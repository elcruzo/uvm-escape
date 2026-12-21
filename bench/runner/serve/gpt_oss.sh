#!/usr/bin/env bash
# Serve gpt-oss-20b (ggml-org/gpt-oss-20b-GGUF, MXFP4) with llama.cpp's llama-server for the setups bare/ and
# tapeout/gpt-oss-20b-local: reasoning effort high, 131072 tokens of context over 2 slots (65536 per trial), q8_0 KV cache.
# Listens on the host's loopback only (both GPU hosts' sshd sets AllowTcpForwarding no, so trials run on the host itself
# through bench/runner/serve/gpu_host_trials.sh, not over an SSH tunnel).
#   bench/runner/serve/gpt_oss.sh <tanuki|raijin> start | stop | status
# tanuki (RTX 5080, 16 GB, ours): every layer on the GPU. raijin (RTX 3090 shared with its owner, who caps us at 0.45 of its
# memory, about 11 GB): the 12.1 GB of weights do not fit, so the experts of the first CPU_MOE layers run on the CPU, with
# threads inside our 8-core quota.
set -euo pipefail
H=${1:-}
ACTION=${2:-status}
D='~/agent-work/sbb-llm'
MODEL=/share/models/hub/models--ggml-org--gpt-oss-20b-GGUF/snapshots/41e8a94d15d62070b36cf4553a0250717ecf46b8/gpt-oss-20b-MXFP4.gguf
ARGS=(-m "$MODEL" --host 127.0.0.1 --port 18080 -ngl 999 -fa on -c 131072 --parallel 2 --cache-type-k q8_0 --cache-type-v q8_0
      --jinja --chat-template-kwargs '{"reasoning_effort":"high"}' --temp 1.0 --top-p 1.0 --metrics)
case "$H" in
  tanuki) ;;
  raijin) ARGS+=(--n-cpu-moe "${CPU_MOE:-8}" -t 6) ;;
  *) echo "usage: $0 <tanuki|raijin> [start|stop|status]" >&2; exit 2 ;;
esac
# Anchored at the binary path and port: matches only this llama-server instance, never the ssh shell or another port's server.
PAT='^llama\.cpp/build/bin/llama-server .*--port 18080'
case "$ACTION" in
  start) ssh "$H" "cd $D || exit 1; test -x llama.cpp/build/bin/llama-server || { echo 'missing llama.cpp/build/bin/llama-server' >&2; exit 1; }; \
                   pgrep -f '$PAT' > /dev/null && { echo already running; exit 1; }; \
                   setsid nohup llama.cpp/build/bin/llama-server $(printf '%q ' "${ARGS[@]}") > server.log 2>&1 < /dev/null & \
                   echo started \$!" ;;
  stop)  ssh "$H" "if ! pkill -f '$PAT'; then echo not running; exit 0; fi; \
                   for _ in \$(seq 1 30); do pgrep -f '$PAT' > /dev/null || { echo stopped; exit 0; }; sleep 0.5; done; \
                   echo 'still running after SIGTERM' >&2; exit 1" ;;
  # status: the server's pid(s), whether each holds the GPU (open /dev/nvidia* files, libcuda mapped), its health, and GPU memory in use
  status) ssh "$H" "p=\$(pgrep -f '$PAT' || true); if [ -z \"\$p\" ]; then echo not running; else \
                    for pid in \$p; do echo pid \$pid; \
                      echo gpu files open: \$(ls -l /proc/\$pid/fd 2>/dev/null | grep -c '/dev/nvidia' || true); \
                      echo libcuda mapped: \$(grep -c libcuda /proc/\$pid/maps 2>/dev/null || true); \
                    done; fi; \
                    curl -s 127.0.0.1:18080/health || true; echo; nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader" ;;
  *) echo "usage: $0 <tanuki|raijin> [start|stop|status]" >&2; exit 2 ;;
esac
