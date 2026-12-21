#!/usr/bin/env bash
# Build llama.cpp's llama-server with CUDA on a GPU host, at the commit the gpt-oss setups were measured with.
#   bench/runner/serve/build_llamacpp.sh <host> <cuda arch> [jobs]     e.g. tanuki 120 24, raijin 86 6
# Source and build under ~/agent-work/sbb-llm/llama.cpp on that host; log in ~/agent-work/sbb-llm/build.log.
set -euo pipefail
H=$1 ARCH=$2 JOBS=${3:-6}
COMMIT=9ffa84fc8
ssh $H "mkdir -p ~/agent-work/sbb-llm && cd ~/agent-work/sbb-llm && setsid nohup bash -c '
  set -e
  test -d llama.cpp || git clone -q https://github.com/ggml-org/llama.cpp llama.cpp
  cd llama.cpp && git fetch -q origin && git checkout -q $COMMIT
  cmake -B build -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=$ARCH -DCMAKE_BUILD_TYPE=Release -DLLAMA_CURL=OFF
  cmake --build build --target llama-server -j $JOBS
  echo BUILD_EXIT=0' > build.log 2>&1 < /dev/null & echo started on $H"
