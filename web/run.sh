#!/usr/bin/env bash
# Build the measurement program and start the web demo.
# Extra arguments go to the server, e.g. ./web/run.sh --port 9000
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release >/dev/null
cmake --build build --target aes_web_bench -j
exec python3 web/server.py "$@"
