#!/usr/bin/env bash
# Serve gpt-oss-20b (ggml-org/gpt-oss-20b-GGUF, MXFP4) with llama.cpp's llama-server on tanuki's RTX 5080 for the setups
# bare/ and tapeout/gpt-oss-20b-local: reasoning effort high, 131072 tokens of context over 2 slots (65536 per trial), q8_0 KV
# cache, every layer on the GPU. Listens on tanuki's loopback only; the organiser reaches it with
#   ssh -N -L 18080:127.0.0.1:18080 tanuki
#   bench/runner/serve/gpt_oss_tanuki.sh start | stop | status
set -euo pipefail
H=tanuki
D='~/agent-work/sbb-llm'
MODEL=/share/models/hub/models--ggml-org--gpt-oss-20b-GGUF/snapshots/41e8a94d15d62070b36cf4553a0250717ecf46b8/gpt-oss-20b-MXFP4.gguf
ARGS=(-m "$MODEL" --host 127.0.0.1 --port 18080 -ngl 999 -fa on -c 131072 --parallel 2 --cache-type-k q8_0 --cache-type-v q8_0
      --jinja --chat-template-kwargs '{"reasoning_effort":"high"}' --temp 1.0 --top-p 1.0 --metrics)
case "${1:-status}" in
  start) ssh $H "cd $D && setsid nohup llama.cpp/build/bin/llama-server $(printf '%q ' "${ARGS[@]}") > server.log 2>&1 < /dev/null & echo \$! > server.pid; echo started \$(cat server.pid)" ;;
  stop)  ssh $H "cd $D && kill \$(cat server.pid) && rm server.pid && echo stopped" ;;
  status) ssh $H "cd $D && (test -f server.pid && ps -o pid,etime,cmd -p \$(cat server.pid) | cut -c1-120 || echo not running); curl -s 127.0.0.1:18080/health; echo; nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader" ;;
esac
